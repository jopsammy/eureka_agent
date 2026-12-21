/**
 * f43 P2a · KernelRuntimeProvider —— kernel 物理进程 attach / 冷启动 provider。
 *
 * 语义（EXECUTION_GUIDE §6.1）：
 * - 显式 `EUREKA_KERNEL_BASE_URL` 健康 → attach，不 spawn。
 * - 无显式 base：读 lease（kernel_instance.json）ready + pid 存活 + 健康 → attach。
 * - 不健康且允许冷启动：经与 `u0_kernel_standalone` 同源的模块入口真启动
 *   （hidden、代码级 deadline、等待 lease + 健康、写 provider sidecar）。
 * - packaged 运行时缺失 → `packaged_runtime_missing`（P1 manager 映射为 blocked）。
 * - 失败 fail-closed：**不回落 4096**；dispose 不杀共享核。
 *
 * 写面：本文件为 P2a 新 provider；不改 OpenCodeKernelManager 默认 prokaryon 路径。
 * 变更档：.trae/documents/20261203_模块0_f43P2ab运行时provider.md
 */
import { spawn as nodeSpawn } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { loggerService } from '@logger'
import type { KernelRuntimeProvider, StepContext, StepOutcome } from './EurekaRuntimeManager'
import { eurekaLocalFetch } from './eurekaLocalFetch'
import {
  buildSubprocessRuntimeEnv,
  resolveEffectiveRuntimeMode,
  resolveToolPaths,
  type ToolSource
} from './runtime/runtimePaths'

const logger = loggerService.withContext('KernelRuntimeProvider')

export const KERNEL_PROVIDER_SIDECAR_SCHEMA = 'eureka-kernel-provider-sidecar/v1'
export const KERNEL_HEALTH_PATHS = ['/healthz', '/api/health'] as const
export const KERNEL_COLD_START_MODULE = '模块0_核适配层.u0_kernel_standalone'
/**
 * 默认暖机 deadline：AEP 7-shard 自适应池冷启可 >30s（实测），故默认放宽到 120s；
 * 轮询会提前成功，不会盲目死等。env 可覆盖。
 */
export const DEFAULT_KERNEL_DEADLINE_MS = 120_000
export const DEFAULT_KERNEL_POLL_MS = 500
const DEFAULT_HEALTH_TIMEOUT_MS = 2_000
const MIN_DEADLINE_MS = 1_000
const MIN_POLL_MS = 50

function resolveEnvPositiveInt(raw: string | undefined, fallback: number, min: number): number {
  const parsed = Number.parseInt((raw ?? '').trim(), 10)
  return Number.isFinite(parsed) && parsed >= min ? parsed : fallback
}

/** `EUREKA_RUNTIME_KERNEL_DEADLINE_MS`（默认 120s）。 */
export function resolveKernelDeadlineMs(env: Record<string, string | undefined>): number {
  return resolveEnvPositiveInt(env.EUREKA_RUNTIME_KERNEL_DEADLINE_MS, DEFAULT_KERNEL_DEADLINE_MS, MIN_DEADLINE_MS)
}

/** `EUREKA_RUNTIME_KERNEL_POLL_MS`（默认 500ms）。 */
export function resolveKernelPollMs(env: Record<string, string | undefined>): number {
  return resolveEnvPositiveInt(env.EUREKA_RUNTIME_KERNEL_POLL_MS, DEFAULT_KERNEL_POLL_MS, MIN_POLL_MS)
}

export interface KernelProviderFetchResponse {
  status: number
  json?: () => Promise<unknown>
}

export type KernelProviderFetch = (
  url: string,
  init?: { signal?: AbortSignal }
) => Promise<KernelProviderFetchResponse>

export type KernelProviderSpawn = (
  command: string,
  args: string[],
  options: Record<string, unknown>
) => unknown

export interface KernelLeaseLike {
  kind?: string
  state?: string
  pid?: number
  kernelPid?: number
  actualPort?: number
}

export interface KernelHealthPool {
  n_current?: number
  n_target?: number
  [extra: string]: unknown
}

export interface KernelHealthResult {
  ok: boolean
  /** 端口有 HTTP 响应（即便 503 / 非 200）。用于区分"进程未起"与"暖机中"。 */
  reachable: boolean
  /** 核已监听且返回暖机信号（503 EUREKA_NOT_READY / ready=false / pool 未就绪）。 */
  warming: boolean
  port: number
  path?: string
  detail?: string
  ready?: boolean
  pool?: KernelHealthPool
  code?: string
  reason?: string
}

export type KernelAttachSource = 'attached-external' | 'attached-lease' | 'cold-start'

export interface KernelProviderSidecar {
  schema: typeof KERNEL_PROVIDER_SIDECAR_SCHEMA
  baseUrl: string
  port: number
  source: KernelAttachSource
  pid?: number
  healthPath?: string
  updatedAt: string
}

export interface KernelRuntimeProviderDeps {
  env?: () => Record<string, string | undefined>
  now?: () => number
  sleep?: (ms: number) => Promise<void>
  fetch?: KernelProviderFetch
  spawn?: KernelProviderSpawn
  exists?: (filePath: string) => boolean
  isPidAlive?: (pid: number) => boolean
  readLease?: (leasePath: string) => KernelLeaseLike | null
  writeSidecar?: (sidecarPath: string, payload: KernelProviderSidecar) => void
  /** f43 robustness3：owned 冷启核的精确停止钩子（默认经 u0_kernel_standalone --stop）。 */
  stopOwned?: () => void
  /** 读取 standalone guard pidfile 的 pid（用于 owned 匹配，防误杀替换后的他核）。 */
  readGuardPid?: () => number | null
  guardRecordPath?: string
  sidecarPath?: string
  projectRoot?: string
  modulesRoot?: string
  isPackaged?: () => boolean
  allowColdStart?: () => boolean | undefined
  deadlineMs?: number
  healthTimeoutMs?: number
  pollMs?: number
  logger?: {
    info: (msg: string, meta?: Record<string, unknown>) => void
    warn: (msg: string, meta?: Record<string, unknown>) => void
    error: (msg: string, meta?: Record<string, unknown>) => void
  }
}

interface ResolvedLaunchSpec {
  python: string
  modulesRoot: string
  projectRoot: string
  runtimeRoot: string
  packaged: boolean
}

function errMsg(error: unknown): string {
  return error instanceof Error ? error.message : String(error)
}

function trim(value: string | undefined): string {
  return (value ?? '').trim()
}

function stripSlash(value: string): string {
  return value.replace(/\/+$/, '')
}

function defaultReadLease(leasePath: string): KernelLeaseLike | null {
  try {
    const raw = fs.readFileSync(leasePath, 'utf8')
    const parsed: unknown = JSON.parse(raw)
    if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) return null
    return parsed as KernelLeaseLike
  } catch {
    return null
  }
}

function defaultWriteSidecar(sidecarPath: string, payload: KernelProviderSidecar): void {
  const dir = path.dirname(sidecarPath)
  fs.mkdirSync(dir, { recursive: true })
  const tmp = `${sidecarPath}.tmp`
  fs.writeFileSync(tmp, JSON.stringify(payload, null, 2), 'utf8')
  fs.renameSync(tmp, sidecarPath)
}

function defaultIsPidAlive(pid: number): boolean {
  if (!Number.isInteger(pid) || pid <= 0) return false
  try {
    process.kill(pid, 0)
    return true
  } catch (error) {
    return (error as NodeJS.ErrnoException).code === 'EPERM'
  }
}

function defaultSidecarPath(env: Record<string, string | undefined>): string {
  const tmp =
    typeof os.tmpdir === 'function' ? os.tmpdir() : trim(env.TEMP) || trim(env.TMP) || '/tmp'
  return (
    trim(env.EUREKA_KERNEL_PROVIDER_SIDECAR) ||
    path.join(tmp, 'eureka-runtime-provider', 'kernel_provider.json')
  )
}

function extractPid(lease: KernelLeaseLike): number | null {
  const pid = typeof lease.pid === 'number' ? lease.pid : lease.kernelPid
  return typeof pid === 'number' && Number.isInteger(pid) && pid > 0 ? pid : null
}

export class KernelRuntimeProviderImpl implements KernelRuntimeProvider {
  readonly kind = 'kernel' as const
  readonly id = 'kernel:opencode-runtime'

  private readonly env: () => Record<string, string | undefined>
  private readonly nowFn: () => number
  private readonly sleepFn: (ms: number) => Promise<void>
  private readonly fetchFn: KernelProviderFetch
  private readonly spawnFn: KernelProviderSpawn
  private readonly exists: (filePath: string) => boolean
  private readonly isPidAlive: (pid: number) => boolean
  private readonly readLease: (leasePath: string) => KernelLeaseLike | null
  private readonly writeSidecar: (sidecarPath: string, payload: KernelProviderSidecar) => void
  private readonly stopOwnedFn: (() => void) | undefined
  private readonly readGuardPidFn: (() => number | null) | undefined
  private readonly guardRecordPath: string
  private readonly sidecarPath: string
  private readonly projectRoot: string | undefined
  private readonly modulesRoot: string | undefined
  private readonly isPackaged: () => boolean
  private readonly allowColdStart: () => boolean | undefined
  private readonly deadlineMs: number
  private readonly healthTimeoutMs: number
  private readonly pollMs: number
  private readonly log: NonNullable<KernelRuntimeProviderDeps['logger']>

  private inflight: Promise<StepOutcome> | null = null
  private ownsColdStart = false
  private ownedGuardPid: number | null = null

  constructor(deps: KernelRuntimeProviderDeps = {}) {
    this.env = deps.env ?? (() => process.env)
    this.nowFn = deps.now ?? (() => Date.now())
    this.sleepFn = deps.sleep ?? ((ms) => new Promise((resolve) => setTimeout(resolve, ms)))
    this.fetchFn = deps.fetch ?? ((url, init) => eurekaLocalFetch(url, init as RequestInit))
    this.spawnFn = deps.spawn ?? ((command, args, options) => nodeSpawn(command, args, options as never))
    this.exists = deps.exists ?? ((filePath) => fs.existsSync(filePath))
    this.isPidAlive = deps.isPidAlive ?? defaultIsPidAlive
    this.readLease = deps.readLease ?? defaultReadLease
    this.writeSidecar = deps.writeSidecar ?? defaultWriteSidecar
    this.guardRecordPath =
      deps.guardRecordPath ??
      (trim(this.env().EUREKA_KERNEL_STANDALONE_GUARD_PATH) ||
        path.join(
          deps.projectRoot || trim(this.env().EUREKA_PROJECT_ROOT) || process.cwd(),
          'runtime',
          'kernel_standalone_guard.json'
        ))
    this.readGuardPidFn = deps.readGuardPid ?? (() => this.defaultReadGuardPid())
    this.stopOwnedFn = deps.stopOwned ?? (() => this.defaultStopOwned())
    this.sidecarPath = deps.sidecarPath ?? defaultSidecarPath(this.env())
    this.projectRoot = deps.projectRoot
    this.modulesRoot = deps.modulesRoot
    this.isPackaged =
      deps.isPackaged ??
      (() =>
        trim(this.env().EUREKA_IS_PACKAGED) === '1' || trim(this.env().EUREKA_PACKAGED) === '1')
    this.allowColdStart = deps.allowColdStart ?? (() => undefined)
    const envNow = this.env()
    this.deadlineMs = deps.deadlineMs ?? resolveKernelDeadlineMs(envNow)
    this.healthTimeoutMs = deps.healthTimeoutMs ?? DEFAULT_HEALTH_TIMEOUT_MS
    this.pollMs = deps.pollMs ?? resolveKernelPollMs(envNow)
    this.log = deps.logger ?? (logger as unknown as NonNullable<KernelRuntimeProviderDeps['logger']>)
  }

  ensure(ctx: StepContext): Promise<StepOutcome> {
    if (this.inflight) return this.inflight
    this.inflight = this.ensureInternal(ctx).finally(() => {
      this.inflight = null
    })
    return this.inflight
  }

  /**
   * f43 robustness3：只清**本 provider 冷启的**核 guard；attach（lease / explicit base）一律不动。
   * 精确性：若 guard pidfile 的 pid 已不是冷启时记录的那个（被替换 / 他实例重启），跳过不杀，
   * 避免误杀他实例的核（§4.15 跨线纪律）。停止走同源 `u0_kernel_standalone --stop`（单 PID）。
   */
  disposeOwned(): void {
    if (!this.ownsColdStart) return
    this.ownsColdStart = false
    const expected = this.ownedGuardPid
    this.ownedGuardPid = null
    let current: number | null = null
    try {
      current = this.readGuardPidFn ? this.readGuardPidFn() : null
    } catch {
      current = null
    }
    if (expected !== null && current !== null && expected !== current) {
      this.log.warn('kernel owned stop skipped (guard pid changed; not killing)', { expected, current })
      return
    }
    if (expected !== null && current === null) return
    try {
      this.stopOwnedFn?.()
      this.log.info('kernel owned cold-start stopped (u0_kernel_standalone --stop)', { pid: expected })
    } catch (error) {
      this.log.warn('kernel owned stop failed', { error: errMsg(error) })
    }
  }

  private defaultReadGuardPid(): number | null {
    try {
      const raw = fs.readFileSync(this.guardRecordPath, 'utf8')
      const parsed: unknown = JSON.parse(raw)
      if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) return null
      const pid = (parsed as { pid?: unknown }).pid
      return typeof pid === 'number' && Number.isInteger(pid) && pid > 0 ? pid : null
    } catch {
      return null
    }
  }

  private defaultStopOwned(): void {
    const env = this.env()
    const spec = this.resolveLaunchSpec(env)
    if (!spec.ok) return
    const args = ['-m', KERNEL_COLD_START_MODULE, '--stop']
    const guardPath = trim(env.EUREKA_KERNEL_STANDALONE_GUARD_PATH)
    if (guardPath) args.push('--guard-path', guardPath)
    const leasePath = trim(env.EUREKA_KERNEL_LEASE_PATH)
    if (leasePath) args.push('--lease', leasePath)
    this.spawnFn(spec.spec.python, args, {
      cwd: spec.spec.projectRoot,
      env: this.buildSpawnEnv(env, spec.spec),
      windowsHide: true,
      stdio: 'ignore'
    })
  }

  private async ensureInternal(ctx: StepContext): Promise<StepOutcome> {
    const env = this.env()
    const explicitBaseRaw = stripSlash(trim(env.EUREKA_KERNEL_BASE_URL))
    const leasePath = this.resolveLeasePath(env)

    if (explicitBaseRaw) {
      const health = await this.checkHealth(explicitBaseRaw)
      if (health.ok) {
        this.writeSidecar(this.sidecarPath, this.sidecarPayload(explicitBaseRaw, health.port, 'attached-external'))
        this.log.info('kernel attach (explicit base healthy)', { baseUrl: explicitBaseRaw })
        return { status: 'ok', detail: `kernel attach ${explicitBaseRaw}`, handles: { kernelBaseUrl: explicitBaseRaw }, evidenceRef: `kernel:attach:${health.port}` }
      }
      // f43 robustness3：显式 base 是启动器期望口（chatbox 冷机 = 23336）。它不健康且允许冷启时，
      // 定向在**同一口**真启动 prokaryon（同源 u0_kernel_standalone），而不是把期望口当外部权威直接失败。
      // 注意：冷启仍 fail-closed（不回落 4096），且冷启前会再探测 lease（若已有他实例健康核，走 attach）。
      // 单次读 lease 同时用于 attach 与暖机判定（避免两次读之间的时序漂移造成误 spawn）。
      const lease = this.readLease(leasePath)
      const healthyLease = await this.tryAttachLease(lease)
      if (healthyLease) return healthyLease

      // 暖机中（/healthz 503 + EUREKA_NOT_READY / ready=false / pool 未就绪）：等待，**不重复 spawn**。
      // 注意：仅"端口可达"不足以判定暖机——裸 503/他服务占口仍应按冷启处理，避免盲等。
      if (health.warming) {
        this.log.info('kernel explicit base warming; wait without spawn', {
          baseUrl: explicitBaseRaw,
          detail: health.detail
        })
        return this.waitForReady(ctx, leasePath, { baseUrl: explicitBaseRaw, port: health.port }, {
          spawned: false,
          source: 'attached-external'
        })
      }
      if (!this.isColdStartAllowed(ctx)) {
        return {
          status: 'failed',
          errorCode: 'provider_unavailable',
          detail: `kernel explicit base unhealthy: ${explicitBaseRaw} (${health.detail}); allowColdStart=false (fail-closed; no 4096 fallback)`,
          retryable: true
        }
      }
      const leaseWarming = this.leaseWarmingTarget(lease)
      if (leaseWarming) {
        return this.waitForReady(ctx, leasePath, leaseWarming, { spawned: false, source: 'attached-lease' })
      }
      return this.coldStart(ctx, env, leasePath, { baseUrl: explicitBaseRaw, port: health.port })
    }

    const lease = this.readLease(leasePath)
    const healthyLease = await this.tryAttachLease(lease)
    if (healthyLease) return healthyLease

    const coldAllowed = this.isColdStartAllowed(ctx)
    if (!coldAllowed) {
      return {
        status: 'failed',
        errorCode: 'provider_unavailable',
        detail: 'kernel unavailable: no healthy lease/explicit base and allowColdStart=false (fail-closed; no 4096 fallback)',
        retryable: true
      }
    }

    // lease 已有存活进程但尚未健康（暖机）→ 等待，不重复 spawn。
    const leaseWarming = this.leaseWarmingTarget(lease)
    if (leaseWarming) {
      return this.waitForReady(ctx, leasePath, leaseWarming, { spawned: false, source: 'attached-lease' })
    }

    return this.coldStart(ctx, env, leasePath)
  }

  /** 纯判定：lease 有存活 pid + 实际口 → 视为暖机目标（不 spawn）；健康与否由 waitForReady 轮询。 */
  private leaseWarmingTarget(lease: KernelLeaseLike | null): { baseUrl: string; port: number } | null {
    if (!lease) return null
    const pid = extractPid(lease)
    const port = typeof lease.actualPort === 'number' ? lease.actualPort : null
    if (pid === null || port === null || !this.isPidAlive(pid)) return null
    return { baseUrl: `http://127.0.0.1:${port}`, port }
  }

  private isColdStartAllowed(ctx: StepContext): boolean {
    const fromCtx = (ctx as StepContext & { allowColdStart?: boolean }).allowColdStart
    if (typeof fromCtx === 'boolean') return fromCtx
    const fromDeps = this.allowColdStart()
    if (typeof fromDeps === 'boolean') return fromDeps
    const envValue = trim(this.env().EUREKA_KERNEL_ALLOW_COLD_START).toLowerCase()
    if (envValue === '0' || envValue === 'false' || envValue === 'off' || envValue === 'no') return false
    return true
  }

  private resolveLeasePath(env: Record<string, string | undefined>): string {
    const explicit = trim(env.EUREKA_KERNEL_LEASE_PATH)
    if (explicit) return explicit
    const root = this.resolveProjectRoot(env)
    return path.join(root, 'modules', '模块0_核适配层', 'data', 'logs', 'kernel_instance.json')
  }

  private resolveProjectRoot(env: Record<string, string | undefined>): string {
    return trim(env.EUREKA_PROJECT_ROOT) || this.projectRoot || process.cwd()
  }

  private async tryAttachLease(lease: KernelLeaseLike | null): Promise<StepOutcome | null> {
    if (!lease || lease.state !== 'ready') return null
    const pid = extractPid(lease)
    const port = typeof lease.actualPort === 'number' ? lease.actualPort : null
    if (pid === null || port === null || !this.isPidAlive(pid)) return null
    const baseUrl = `http://127.0.0.1:${port}`
    const health = await this.checkHealth(baseUrl)
    if (!health.ok) return null
    this.writeSidecar(this.sidecarPath, this.sidecarPayload(baseUrl, port, 'attached-lease', pid, health.path))
    this.log.info('kernel attach (lease healthy)', { baseUrl, pid })
    return {
      status: 'ok',
      detail: `kernel attach ${baseUrl} (lease pid=${pid})`,
      handles: { kernelBaseUrl: baseUrl },
      evidenceRef: `kernel:attach:${port}`
    }
  }

  private async coldStart(
    ctx: StepContext,
    env: Record<string, string | undefined>,
    leasePath: string,
    target?: { baseUrl: string; port: number }
  ): Promise<StepOutcome> {
    const spec = this.resolveLaunchSpec(env)
    if (!spec.ok) {
      return {
        status: 'failed',
        errorCode: spec.code,
        detail: spec.detail,
        retryable: false
      }
    }

    const args = this.buildColdStartArgs(env, leasePath, target)
    try {
      this.spawnFn(spec.spec.python, args, {
        cwd: spec.spec.projectRoot,
        env: this.buildSpawnEnv(env, spec.spec),
        windowsHide: true,
        stdio: 'ignore'
      })
      this.log.info('kernel cold start helper spawned (u0_kernel_standalone)', { python: spec.spec.python })
    } catch (error) {
      return {
        status: 'failed',
        errorCode: 'provider_unavailable',
        detail: `kernel cold start spawn failed: ${errMsg(error)} (fail-closed; no 4096 fallback)`,
        retryable: true
      }
    }

    return this.waitForReady(ctx, leasePath, target, { spawned: true, source: 'cold-start' })
  }

  /**
   * 在 deadline 内轮询核健康：
   * - 每次轮询重解析目标口（显式 base 固定；否则读 lease actualPort，跟随重启/换口）；
   * - 不健康且可达（503 / pool 未就绪）→ 上报 warming 进度（ready / pool.n_current/n_target）；
   * - 提前 200 即成功；只有明确超 deadline 才 failed（区分"见过暖机"与"从未见进程"）。
   */
  private async waitForReady(
    ctx: StepContext,
    leasePath: string,
    target: { baseUrl: string; port: number } | undefined,
    opts: { spawned: boolean; source: KernelAttachSource }
  ): Promise<StepOutcome> {
    const deadlineAt = this.nowFn() + this.deadlineMs
    let sawWarm = false
    let lastDetail = 'waiting for kernel process/lease'

    while (this.nowFn() < deadlineAt) {
      if (ctx.signal.aborted) {
        return { status: 'failed', errorCode: 'aborted', detail: 'kernel warmup aborted by caller', retryable: true }
      }

      let resolved = target
      if (!resolved) {
        const lease = this.readLease(leasePath)
        const pid = lease ? extractPid(lease) : null
        const port = lease && typeof lease.actualPort === 'number' ? lease.actualPort : null
        if (pid !== null && port !== null && this.isPidAlive(pid)) {
          resolved = { baseUrl: `http://127.0.0.1:${port}`, port }
        }
      }

      if (resolved) {
        const health = await this.checkHealth(resolved.baseUrl)
        if (health.ok) {
          const lease = this.readLease(leasePath)
          const pid = lease ? extractPid(lease) : null
          if (opts.spawned) {
            this.ownsColdStart = true
            this.ownedGuardPid = this.readGuardPidFn ? this.readGuardPidFn() : null
          }
          this.writeSidecar(
            this.sidecarPath,
            this.sidecarPayload(resolved.baseUrl, resolved.port, opts.source, pid ?? undefined, health.path)
          )
          this.log.info('kernel ready', {
            baseUrl: resolved.baseUrl,
            pid,
            source: opts.source,
            pool: health.pool ? { n_current: health.pool.n_current, n_target: health.pool.n_target } : undefined
          })
          return {
            status: 'ok',
            detail: `kernel ready ${resolved.baseUrl}${pid !== null ? ` (pid=${pid})` : ''}${opts.source === 'cold-start' ? ' (cold-start)' : ''}`,
            handles: { kernelBaseUrl: resolved.baseUrl },
            evidenceRef: `kernel:${opts.source}:${resolved.port}`
          }
        }
        if (health.reachable || health.warming) sawWarm = true
        lastDetail = `${resolved.baseUrl}: ${this.describeHealth(health)}`
        this.reportProgress(ctx, lastDetail, resolved, opts.spawned, health)
      } else {
        lastDetail = `lease/process not ready (lease=${leasePath})`
        this.reportProgress(ctx, lastDetail, undefined, opts.spawned)
      }

      await this.sleepFn(this.pollMs)
    }

    const errorCode = sawWarm ? 'kernel_warming_timeout' : 'kernel_start_timeout'
    return {
      status: 'failed',
      errorCode,
      detail: `kernel not healthy within ${this.deadlineMs}ms (${lastDetail}; ${target ? `base=${target.baseUrl}; ` : ''}lease=${leasePath}; fail-closed; no 4096 fallback)`,
      retryable: true
    }
  }

  private describeHealth(health: KernelHealthResult): string {
    const bits: string[] = []
    if (health.ok) bits.push('200')
    else if (health.reachable) bits.push('reachable')
    else bits.push('unreachable')
    if (health.ready !== undefined) bits.push(`ready=${health.ready}`)
    if (health.pool) {
      bits.push(`pool=${String(health.pool.n_current ?? '?')}/${String(health.pool.n_target ?? '?')}`)
    }
    if (health.code) bits.push(`code=${health.code}`)
    if (health.detail) bits.push(health.detail)
    return bits.join(', ')
  }

  private reportProgress(
    ctx: StepContext,
    detail: string,
    resolved: { baseUrl: string; port: number } | undefined,
    spawned: boolean,
    health?: KernelHealthResult
  ): void {
    try {
      ctx.onProgress?.({
        phase: 'warming',
        detail,
        warming: true,
        info: {
          spawned,
          baseUrl: resolved?.baseUrl,
          port: resolved?.port,
          ready: health?.ready,
          pool: health?.pool
        },
        handles: resolved ? { kernelBaseUrl: resolved.baseUrl } : undefined
      })
    } catch {
      /* progress must never break the step */
    }
  }

  /**
   * 冷启 argv（同源 u0_kernel_standalone）：
   * - 无显式 base：保持最小 argv（`-m <module>`），由 guard 读 env/默认后端（向后兼容既有测试）。
   * - 定向期望口：显式 `--backend/--port`，并透传 truth DB / provider contract / model ref（若 env 有）。
   *
   * W3 guardian 泄漏修复：显式下发 `--guard-path`（== 本 provider `guardRecordPath`）与
   * `--lease`（== `resolveLeasePath`）。原因：`u0_kernel_standalone.sanitize_guard_env` 会把
   * `EUREKA_KERNEL_STANDALONE_GUARD_PATH` / `EUREKA_KERNEL_LEASE_PATH` 从 guard 子进程 env 剔除；
   * 若只靠 env，guard 子进程回退 DEFAULT **root** guard/lease 路径 → 全隔离实例把 guard 记录写到
   * root，`start_dev --stop` 读实例路径（不存在）清不到 → guardian 存活并 respawn（污染测量）。
   * 显式 argv 与 provider `guardRecordPath` / `defaultStopOwned` 的 `--guard-path`/`--lease` 同源，
   * 保证 `disposeOwned` 的 expected/current 比对仍成立。
   *
   * 旧看护替换（2026-12-19）：打包态冷启额外追加 `--replace-stale-policy`——kernel guardian
   * 是独立进程、跨 app 重启存活（旧 1.0.0-c 的 6144MB 硬门会挡住新版本）；由 launcher 在旧
   * 记录 `resourcePolicyVersion` 落后时精确停止后重拉。非打包态（dev 共享核多实例）不追加，
   * 保持既有语义。
   */
  private buildColdStartArgs(
    env: Record<string, string | undefined>,
    leasePath: string,
    target?: { baseUrl: string; port: number }
  ): string[] {
    const args = ['-m', KERNEL_COLD_START_MODULE]
    if (this.isPackaged()) args.push('--replace-stale-policy')
    if (!target) return args
    const backend = trim(env.EUREKA_KERNEL_BACKEND) || 'opencode'
    args.push('--backend', backend, '--port', String(target.port))
    const truthDb = trim(env.EUREKA_TRUTH_DB)
    if (truthDb) args.push('--truth-db', truthDb)
    const providerContract = trim(env.EUREKA_PROVIDER_CONTRACT)
    if (providerContract) args.push('--provider-contract', providerContract)
    const modelRef = trim(env.EUREKA_MODEL_REF)
    if (modelRef) args.push('--model-ref', modelRef)
    if (this.guardRecordPath) args.push('--guard-path', this.guardRecordPath)
    if (leasePath) args.push('--lease', leasePath)
    return args
  }

  private resolveLaunchSpec(
    env: Record<string, string | undefined>
  ): { ok: true; spec: ResolvedLaunchSpec } | { ok: false; code: string; detail: string } {
    const packaged = this.isPackaged()
    const projectRoot = this.ensureProjectRootDir(this.resolveProjectRoot(env), env)
    const runtimeRoot =
      trim(env.EUREKA_RUNTIME_ROOT) || (packaged ? '' : path.join(projectRoot, 'resources', 'runtime'))
    const modulesRoot =
      this.modulesRoot ||
      trim(env.EUREKA_MODULES_DIR) ||
      (packaged && runtimeRoot ? path.join(runtimeRoot, 'modules') : path.join(projectRoot, 'modules'))
    const moduleDir = path.join(modulesRoot, '模块0_核适配层')

    const explicitPython =
      trim(env.EUREKA_KERNEL_PYTHON) || trim(env.PYTHON) || trim(env.EUREKA_PYTHON)
    let python = 'python'
    let pythonSource: ToolSource = 'system'
    if (explicitPython) {
      python = explicitPython
      pythonSource = 'env'
    } else if (runtimeRoot) {
      const mode = resolveEffectiveRuntimeMode({
        env,
        isPackaged: packaged,
        runtimeRoot,
        platform: process.platform,
        isAvailable: this.exists
      })
      const toolPaths = resolveToolPaths({
        runtimeRoot,
        mode,
        env,
        platform: process.platform,
        isAvailable: this.exists
      })
      python = toolPaths.python.path
      pythonSource = toolPaths.python.source
    }

    if (packaged) {
      if (!runtimeRoot && !this.modulesRoot) {
        return { ok: false, code: 'packaged_runtime_missing', detail: 'EUREKA_RUNTIME_ROOT missing in packaged mode' }
      }
      if (pythonSource !== 'system' && path.isAbsolute(python) && !this.exists(python)) {
        return { ok: false, code: 'packaged_runtime_missing', detail: `packaged python missing: ${python}` }
      }
      if (!this.exists(moduleDir)) {
        return { ok: false, code: 'packaged_runtime_missing', detail: `packaged kernel modules missing: ${moduleDir}` }
      }
    } else if (!this.exists(moduleDir)) {
      return { ok: false, code: 'provider_unavailable', detail: `kernel module dir missing: ${moduleDir}` }
    }

    return { ok: true, spec: { python, modulesRoot, projectRoot, runtimeRoot, packaged } }
  }

  /** spawn cwd 有效性：目录不存在时尝试创建；仍不可用则回退 userData / 原值（不阻塞只为可诊断）。 */
  private ensureProjectRootDir(projectRoot: string, env: Record<string, string | undefined>): string {
    const candidate = trim(projectRoot)
    if (candidate && this.exists(candidate)) return candidate
    if (candidate) {
      try {
        fs.mkdirSync(candidate, { recursive: true })
      } catch {
        /* fallthrough */
      }
      if (this.exists(candidate)) return candidate
    }
    const fallback = trim(env.EUREKA_USER_DATA_DIR) || trim(env.EUREKA_PROJECT_ROOT)
    if (fallback && this.exists(fallback)) return fallback
    return candidate || fallback || process.cwd()
  }

  private buildSpawnEnv(
    env: Record<string, string | undefined>,
    spec: ResolvedLaunchSpec
  ): Record<string, string> {
    const runtimeRoot = spec.runtimeRoot || (spec.packaged ? spec.projectRoot : path.join(spec.projectRoot, 'resources', 'runtime'))
    return buildSubprocessRuntimeEnv({
      env,
      isPackaged: spec.packaged,
      runtimeRoot,
      modulesDir: spec.modulesRoot,
      platform: process.platform,
      isAvailable: this.exists,
      extraEnv: {
        PYTHONUTF8: '1',
        PYTHONIOENCODING: 'utf-8',
        EUREKA_PROJECT_ROOT: spec.projectRoot
      }
    })
  }

  private async checkHealth(baseUrl: string): Promise<KernelHealthResult> {
    const port = Number(baseUrl.split(':').pop())
    let lastDetail = 'no health endpoint responded'
    let reachable = false
    let warming = false
    let ready: boolean | undefined
    let pool: KernelHealthPool | undefined
    let code: string | undefined
    let reason: string | undefined
    for (const healthPath of KERNEL_HEALTH_PATHS) {
      try {
        const response = await this.fetchFn(`${baseUrl}${healthPath}`, { signal: this.timeoutSignal() })
        reachable = true
        let body: unknown
        try {
          body = response.json ? await response.json() : undefined
        } catch {
          body = undefined
        }
        if (body && typeof body === 'object' && !Array.isArray(body)) {
          const b = body as Record<string, unknown>
          if (typeof b.ready === 'boolean') ready = b.ready
          if (b.pool && typeof b.pool === 'object' && !Array.isArray(b.pool)) pool = b.pool as KernelHealthPool
          if (typeof b.code === 'string') code = b.code
          if (typeof b.reason === 'string') reason = b.reason
        }
        if (response.status === 200) {
          return {
            ok: true,
            reachable: true,
            warming: false,
            path: healthPath,
            port,
            ready: ready ?? true,
            pool,
            code,
            reason,
            detail: `${healthPath} -> 200`
          }
        }
        lastDetail = `${healthPath} -> ${response.status}`
        // 暖机证据：核已监听但执行面未就绪（503 EUREKA_NOT_READY / ready=false / pool 未就绪）。
        if (response.status === 503 && (code === 'EUREKA_NOT_READY' || ready === false || pool !== undefined)) {
          warming = true
        }
      } catch (error) {
        lastDetail = `${healthPath} -> ${errMsg(error)}`
      }
    }
    return { ok: false, reachable, warming, port, ready, pool, code, reason, detail: lastDetail }
  }

  private timeoutSignal(): AbortSignal | undefined {
    try {
      return AbortSignal.timeout(this.healthTimeoutMs)
    } catch {
      return undefined
    }
  }

  private sidecarPayload(
    baseUrl: string,
    port: number,
    source: KernelAttachSource,
    pid?: number,
    healthPath?: string
  ): KernelProviderSidecar {
    return {
      schema: KERNEL_PROVIDER_SIDECAR_SCHEMA,
      baseUrl,
      port,
      source,
      pid,
      healthPath,
      updatedAt: new Date(this.nowFn()).toISOString()
    }
  }
}

export function createKernelRuntimeProvider(deps: KernelRuntimeProviderDeps = {}): KernelRuntimeProvider {
  return new KernelRuntimeProviderImpl(deps)
}


