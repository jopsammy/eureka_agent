/**
 * f43 P2b · BridgeRuntimeProvider —— bridge 物理进程 attach / on-demand spawn provider。
 *
 * 语义（EXECUTION_GUIDE §6.2）：
 * - sidecar ready + `/healthz` 200 + pid 与 sidecar 一致 → attach（不 spawn）。
 * - `EUREKA_BRIDGE_EXTERNAL=1` 且外部健康 → attach（仅显式外部编排）。
 * - 否则经 `BridgeProcessManager.spawn()`（dev 本仓 python -m；packaged 随包 runtime）启动，
 *   等 sidecar 后返回实际口。
 * - 共享桥只 attach；只有 provider 实际 spawn 的才在 disposeOwned 时按 owned PID 清理。
 * - 防双起：provider 单飞 + sidecar/PID + configHash（provider sidecar）+ 不重复 spawn。
 * - packaged 运行时缺失 → `packaged_runtime_missing`（P1 manager 映射为 blocked）。
 *
 * 写面：本文件为 P2b 新 provider；BridgeProcessManager 仅最小扩展。
 * 变更档：.trae/documents/20261203_模块0_f43P2ab运行时provider.md
 */
import { createHash } from 'node:crypto'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { loggerService } from '@logger'
import { readBridgeSidecar, resolveBridgeSidecarPath } from '@main/apiServer/portSpectrum'
import { bridgeProcessManager, resolveBridgeLaunchSpec } from './BridgeProcessManager'
import type { BridgeRuntimeProvider, StepContext, StepOutcome } from './EurekaRuntimeManager'
import { eurekaLocalFetch } from './eurekaLocalFetch'

const logger = loggerService.withContext('BridgeRuntimeProvider')

export const BRIDGE_PROVIDER_SIDECAR_SCHEMA = 'eureka-bridge-provider-sidecar/v1'
export const BRIDGE_HEALTH_PATH = '/healthz'
/** 默认暖机 deadline：桥冷启快，但给足 supervisor 有界重启窗口；轮询提前成功。env 可覆盖。 */
export const DEFAULT_BRIDGE_DEADLINE_MS = 120_000
export const DEFAULT_BRIDGE_POLL_MS = 500
const DEFAULT_HEALTH_TIMEOUT_MS = 2_000
const MIN_DEADLINE_MS = 1_000
const MIN_POLL_MS = 50

function resolveEnvPositiveInt(raw: string | undefined, fallback: number, min: number): number {
  const parsed = Number.parseInt((raw ?? '').trim(), 10)
  return Number.isFinite(parsed) && parsed >= min ? parsed : fallback
}

/** `EUREKA_RUNTIME_BRIDGE_DEADLINE_MS`（默认 120s）。 */
export function resolveBridgeDeadlineMs(env: Record<string, string | undefined>): number {
  return resolveEnvPositiveInt(env.EUREKA_RUNTIME_BRIDGE_DEADLINE_MS, DEFAULT_BRIDGE_DEADLINE_MS, MIN_DEADLINE_MS)
}

/** `EUREKA_RUNTIME_BRIDGE_POLL_MS`（默认 500ms）。 */
export function resolveBridgePollMs(env: Record<string, string | undefined>): number {
  return resolveEnvPositiveInt(env.EUREKA_RUNTIME_BRIDGE_POLL_MS, DEFAULT_BRIDGE_POLL_MS, MIN_POLL_MS)
}

export interface BridgeProviderFetchResponse {
  status: number
  json?: () => Promise<unknown>
}

export type BridgeProviderFetch = (
  url: string,
  init?: { signal?: AbortSignal }
) => Promise<BridgeProviderFetchResponse>

export interface BridgeSidecarLike {
  schemaVersion?: string
  ready?: boolean
  pid?: number
  bridgeHost?: string
  bridgePort?: number
  [key: string]: unknown
}

export type BridgeAttachSource = 'spawned' | 'attached-sidecar' | 'attached-external' | 'attached-shared'

export interface BridgeProviderSidecar {
  schema: typeof BRIDGE_PROVIDER_SIDECAR_SCHEMA
  baseUrl: string
  bridgePort: number
  source: BridgeAttachSource
  pid?: number
  configHash?: string
  updatedAt: string
}

export interface PackagedRuntimeCheck {
  available: boolean
  detail?: string
}

export interface BridgeRuntimeProviderDeps {
  env?: () => Record<string, string | undefined>
  now?: () => number
  sleep?: (ms: number) => Promise<void>
  fetch?: BridgeProviderFetch
  readSidecar?: () => BridgeSidecarLike | null
  isPidAlive?: (pid: number) => boolean
  spawn?: () => boolean
  /** 可接收剩余预算（ms）；不传时由 BridgeProcessManager 用默认窗口。 */
  waitSidecarPort?: (timeoutMs?: number) => Promise<number | null>
  stopOwned?: () => void
  getOwnedPid?: () => number | null
  writeSidecar?: (sidecarPath: string, payload: BridgeProviderSidecar) => void
  readProviderSidecar?: () => BridgeProviderSidecar | null
  /** f43 robustness4：owned 桥停止后失效 module sidecar（防陈旧死 pid 残留被下次冷启读到）。 */
  invalidateModuleSidecar?: (ownedPid: number, sidecar: Record<string, unknown>) => void
  /** 诊断：最近一次 spawn 的桥 stdout/stderr 日志路径（默认取 BridgeProcessManager）。 */
  getStderrLogPath?: () => string | null
  sidecarPath?: string
  isPackaged?: () => boolean
  packagedRuntimeCheck?: () => PackagedRuntimeCheck
  exists?: (filePath: string) => boolean
  /** f43 robustness3：未显式透传时的冷启兜底；ctx.allowColdStart / env 优先。 */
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

function errMsg(error: unknown): string {
  return error instanceof Error ? error.message : String(error)
}

function trim(value: string | undefined): string {
  return (value ?? '').trim()
}

function stripSlash(value: string): string {
  return value.replace(/\/+$/, '')
}

function asPid(value: unknown): number | null {
  return typeof value === 'number' && Number.isInteger(value) && value > 0 ? value : null
}

/**
 * 桥 `/healthz` pid 解析（f43 P5 契约修复）。
 *
 * 真实桥使用 opencode 风格信封 `{"data": {pid, uptimeMs, ...}, "b7": {...}, ...}`
 * （u0_http_bridge._send_success → `{"data": result}`）；因此 pid 在 `body.data.pid`。
 * 旧/其他实现可能是顶层 `body.pid`，保留为回退。两者皆无 → null（fail-closed）。
 *
 * 注意：`data.b7.pid` 是 b7 worker pid，**不是**桥进程 pid，不得误采。
 */
function resolveHealthPid(body: Record<string, unknown>): number | null {
  const data = body.data
  if (data && typeof data === 'object' && !Array.isArray(data)) {
    const envelopePid = asPid((data as Record<string, unknown>).pid)
    if (envelopePid !== null) return envelopePid
  }
  return asPid(body.pid)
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

function defaultProviderSidecarPath(env: Record<string, string | undefined>): string {
  const tmp =
    typeof os.tmpdir === 'function' ? os.tmpdir() : trim(env.TEMP) || trim(env.TMP) || '/tmp'
  return (
    trim(env.EUREKA_BRIDGE_PROVIDER_SIDECAR) ||
    path.join(tmp, 'eureka-runtime-provider', 'bridge_provider.json')
  )
}

function defaultWriteSidecar(sidecarPath: string, payload: BridgeProviderSidecar): void {
  const dir = path.dirname(sidecarPath)
  fs.mkdirSync(dir, { recursive: true })
  const tmp = `${sidecarPath}.tmp`
  fs.writeFileSync(tmp, JSON.stringify(payload, null, 2), 'utf8')
  fs.renameSync(tmp, sidecarPath)
}

function defaultReadProviderSidecar(sidecarPath: string): BridgeProviderSidecar | null {
  try {
    const raw = fs.readFileSync(sidecarPath, 'utf8')
    const parsed: unknown = JSON.parse(raw)
    if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) return null
    return parsed as BridgeProviderSidecar
  } catch {
    return null
  }
}

/**
 * f43 robustness4：owned 桥停止后把 module sidecar 原子改写为失效（ready=false），
 * 防陈旧死 pid 残留被下次冷启当作活桥。best-effort：失败不阻塞退出（stale 判定仍兜底）。
 */
function defaultInvalidateModuleSidecar(ownedPid: number, sidecar: Record<string, unknown>): void {
  try {
    const sidecarPath = resolveBridgeSidecarPath()
    const next: Record<string, unknown> = {
      ...sidecar,
      ready: false,
      stale: true,
      invalidatedBy: 'bridge-provider-dispose',
      invalidatedAtMs: Date.now(),
      previousPid: typeof sidecar.pid === 'number' ? sidecar.pid : ownedPid
    }
    const tmp = `${sidecarPath}.tmp`
    fs.writeFileSync(tmp, JSON.stringify(next, null, 2), 'utf8')
    fs.renameSync(tmp, sidecarPath)
  } catch {
    /* best-effort */
  }
}

function resolveBase(host: string | undefined, port: number): string {
  return `http://${host && host.trim() ? host.trim() : '127.0.0.1'}:${port}`
}

export class BridgeRuntimeProviderImpl implements BridgeRuntimeProvider {
  readonly kind = 'bridge' as const
  readonly id = 'bridge:u0-http-runtime'

  private readonly env: () => Record<string, string | undefined>
  private readonly nowFn: () => number
  private readonly sleepFn: (ms: number) => Promise<void>
  private readonly fetchFn: BridgeProviderFetch
  private readonly readSidecarFn: () => BridgeSidecarLike | null
  private readonly isPidAlive: (pid: number) => boolean
  private readonly spawnFn: () => boolean
  private readonly waitSidecarPort: (timeoutMs?: number) => Promise<number | null>
  private readonly stopOwnedFn: () => void
  private readonly getOwnedPidFn: () => number | null
  private readonly writeSidecar: (sidecarPath: string, payload: BridgeProviderSidecar) => void
  private readonly readProviderSidecarFn: () => BridgeProviderSidecar | null
  private readonly invalidateModuleSidecarFn: (ownedPid: number, sidecar: Record<string, unknown>) => void
  private readonly getStderrLogPathFn: () => string | null
  private readonly sidecarPath: string
  private readonly isPackaged: () => boolean
  private readonly packagedRuntimeCheckFn: () => PackagedRuntimeCheck
  private readonly allowColdStart: () => boolean | undefined
  private readonly deadlineMs: number
  private readonly healthTimeoutMs: number
  private readonly pollMs: number
  private readonly log: NonNullable<BridgeRuntimeProviderDeps['logger']>

  private inflight: Promise<StepOutcome> | null = null
  private ownsProcess = false
  private configHash: string | null = null

  constructor(deps: BridgeRuntimeProviderDeps = {}) {
    this.env = deps.env ?? (() => process.env)
    this.nowFn = deps.now ?? (() => Date.now())
    this.sleepFn = deps.sleep ?? ((ms) => new Promise((resolve) => setTimeout(resolve, ms)))
    this.fetchFn = deps.fetch ?? ((url, init) => eurekaLocalFetch(url, init as RequestInit))
    this.readSidecarFn = deps.readSidecar ?? (() => readBridgeSidecar() as BridgeSidecarLike | null)
    this.isPidAlive = deps.isPidAlive ?? defaultIsPidAlive
    this.spawnFn = deps.spawn ?? (() => bridgeProcessManager.spawn())
    this.waitSidecarPort =
      deps.waitSidecarPort ??
      ((timeoutMs?: number) => bridgeProcessManager.waitReady(bridgeProcessManager.getOwnedPid(), timeoutMs))
    this.stopOwnedFn = deps.stopOwned ?? (() => bridgeProcessManager.stop())
    this.getOwnedPidFn = deps.getOwnedPid ?? (() => bridgeProcessManager.getOwnedPid())
    this.writeSidecar = deps.writeSidecar ?? defaultWriteSidecar
    this.sidecarPath = deps.sidecarPath ?? defaultProviderSidecarPath(this.env())
    this.readProviderSidecarFn =
      deps.readProviderSidecar ?? (() => defaultReadProviderSidecar(this.sidecarPath))
    this.invalidateModuleSidecarFn = deps.invalidateModuleSidecar ?? defaultInvalidateModuleSidecar
    this.getStderrLogPathFn =
      deps.getStderrLogPath ??
      (() => {
        try {
          return bridgeProcessManager.getStderrLogPath?.() ?? null
        } catch {
          return null
        }
      })
    this.isPackaged =
      deps.isPackaged ??
      (() =>
        trim(this.env().EUREKA_IS_PACKAGED) === '1' || trim(this.env().EUREKA_PACKAGED) === '1')
    this.packagedRuntimeCheckFn = deps.packagedRuntimeCheck ?? (() => this.defaultPackagedRuntimeCheck())
    this.allowColdStart = deps.allowColdStart ?? (() => undefined)
    const envNow = this.env()
    this.deadlineMs = deps.deadlineMs ?? resolveBridgeDeadlineMs(envNow)
    this.healthTimeoutMs = deps.healthTimeoutMs ?? DEFAULT_HEALTH_TIMEOUT_MS
    this.pollMs = deps.pollMs ?? resolveBridgePollMs(envNow)
    this.log = deps.logger ?? (logger as unknown as NonNullable<BridgeRuntimeProviderDeps['logger']>)
  }

  ensure(ctx: StepContext): Promise<StepOutcome> {
    if (this.inflight) return this.inflight
    this.inflight = this.ensureInternal(ctx).finally(() => {
      this.inflight = null
    })
    return this.inflight
  }

  /** 只清 provider 实际 spawn 的 owned PID；shared / external attach 一律 no-op。 */
  disposeOwned(): void {
    if (!this.ownsProcess) return
    this.ownsProcess = false
    const ownedPid = this.getOwnedPidFn()
    if (ownedPid === null) return

    const local = this.readProviderSidecarFn()
    if (local) {
      const sidecarPid = typeof local.pid === 'number' ? local.pid : null
      if (sidecarPid !== null && sidecarPid !== ownedPid) {
        this.log.warn('bridge dispose skipped (provider sidecar pid != owned pid; not killing)', {
          sidecarPid,
          ownedPid
        })
        return
      }
      if (local.configHash && this.configHash && local.configHash !== this.configHash) {
        this.log.warn('bridge dispose skipped (configHash mismatch; not killing)', {
          sidecarHash: local.configHash,
          currentHash: this.configHash
        })
        return
      }
      if (sidecarPid !== null && !this.isPidAlive(sidecarPid)) return
    }

    try {
      this.stopOwnedFn()
      // f43 robustness4：owned 桥停止后失效 module sidecar，防陈旧死 pid 被下次冷启读到。
      this.invalidateModuleSidecarIfOwned(ownedPid)
      this.log.info('bridge owned process stopped', { pid: ownedPid })
    } catch (error) {
      this.log.warn('bridge owned process stop failed', { error: errMsg(error) })
    }
  }

  private invalidateModuleSidecarIfOwned(ownedPid: number): void {
    try {
      const sc = this.readSidecarFn()
      const scPid = sc && typeof sc.pid === 'number' ? sc.pid : null
      if (scPid === null || scPid !== ownedPid) return
      this.invalidateModuleSidecarFn(ownedPid, sc as Record<string, unknown>)
      this.log.info('bridge module sidecar invalidated (owned pid)', { pid: ownedPid })
    } catch (error) {
      this.log.warn('bridge module sidecar invalidate failed', { error: errMsg(error) })
    }
  }

  private async ensureInternal(ctx: StepContext): Promise<StepOutcome> {
    const env = this.env()
    const external = trim(env.EUREKA_BRIDGE_EXTERNAL) === '1'
    const envBase = stripSlash(trim(env.EUREKA_BRIDGE_BASE_URL))

    const sidecar = this.readSidecarFn()
    const sidecarPort = sidecar && sidecar.ready === true && typeof sidecar.bridgePort === 'number' ? sidecar.bridgePort : null
    if (sidecarPort !== null) {
      const base = resolveBase(typeof sidecar?.bridgeHost === 'string' ? sidecar.bridgeHost : undefined, sidecarPort)
      const expectedPid = typeof sidecar?.pid === 'number' ? sidecar.pid : undefined
      const health = await this.checkHealth(base, expectedPid)
      if (health.ok) {
        this.writeSidecar(this.sidecarPath, this.sidecarPayload(base, sidecarPort, 'attached-sidecar', health.pid))
        this.log.info('bridge attach (sidecar healthy)', { base, pid: health.pid })
        return {
          status: 'ok',
          detail: `bridge attach ${base} (sidecar)`,
          handles: { bridgeBaseUrl: base },
          evidenceRef: `bridge:attach:${sidecarPort}`
        }
      }
      if (expectedPid !== undefined && this.isPidAlive(expectedPid)) {
        // sidecar 自称 ready / 端口在监听，但 /healthz 不健康或身份不符：拒绝 attach 且不 spawn，防双起。
        return {
          status: 'failed',
          errorCode: 'bridge_unhealthy',
          detail: `bridge sidecar ready but health check failed (${health.detail}); pid ${expectedPid} still alive, refuse spawn to avoid double-start`,
          retryable: true
        }
      }
      this.log.warn('bridge sidecar stale (pid dead + health failed) -> consider spawn', {
        base,
        pid: expectedPid,
        detail: health.detail
      })
    }

    if (external) {
      if (envBase) {
        const health = await this.checkHealth(envBase)
        if (health.ok) {
          this.writeSidecar(this.sidecarPath, this.sidecarPayload(envBase, health.port, 'attached-external', health.pid))
          return {
            status: 'ok',
            detail: `bridge attach ${envBase} (external)`,
            handles: { bridgeBaseUrl: envBase },
            evidenceRef: `bridge:external:${health.port}`
          }
        }
        return {
          status: 'failed',
          errorCode: 'bridge_external_unhealthy',
          detail: `EUREKA_BRIDGE_EXTERNAL=1 but external bridge unhealthy: ${envBase} (${health.detail}); will not spawn`,
          retryable: true
        }
      }
      return {
        status: 'failed',
        errorCode: 'bridge_external_unavailable',
        detail: 'EUREKA_BRIDGE_EXTERNAL=1 but EUREKA_BRIDGE_BASE_URL missing; will not spawn',
        retryable: true
      }
    }

    if (envBase) {
      const health = await this.checkHealth(envBase)
      if (health.ok) {
        this.writeSidecar(this.sidecarPath, this.sidecarPayload(envBase, health.port, 'attached-shared', health.pid))
        this.log.info('bridge attach (shared env base healthy)', { base: envBase, pid: health.pid })
        return {
          status: 'ok',
          detail: `bridge attach ${envBase} (shared)`,
          handles: { bridgeBaseUrl: envBase },
          evidenceRef: `bridge:shared:${health.port}`
        }
      }
    }

    if (this.isPackaged()) {
      const runtime = this.packagedRuntimeCheckFn()
      if (!runtime.available) {
        return {
          status: 'failed',
          errorCode: 'packaged_runtime_missing',
          detail: runtime.detail ?? 'packaged bridge runtime missing (python/modules)',
          retryable: false
        }
      }
    }

    // f43 robustness3：未 attach 到健康桥（sidecar / env base / external）时，只有允许冷启才 spawn；
    // 禁止冷启 → fail-closed（不假绿、不重复起）。
    if (!this.isColdStartAllowed(ctx)) {
      return {
        status: 'failed',
        errorCode: 'provider_unavailable',
        detail: 'bridge unavailable: no healthy sidecar/env base and allowColdStart=false (fail-closed)',
        retryable: true
      }
    }

    let spawned = false
    try {
      spawned = this.spawnFn()
    } catch (error) {
      return {
        status: 'failed',
        errorCode: 'bridge_spawn_failed',
        detail: `bridge spawn threw: ${errMsg(error)}`,
        retryable: true
      }
    }
    if (!spawned) {
      return {
        status: 'failed',
        errorCode: 'bridge_spawn_failed',
        detail: 'BridgeProcessManager.spawn() returned false (runtime missing or spawn error)',
        retryable: true
      }
    }
    this.ownsProcess = true

    const deadlineAt = this.nowFn() + this.deadlineMs
    const port = await this.waitPortWithDeadline(deadlineAt, ctx.signal)
    if (port === null) {
      const stderr = this.stderrHint()
      this.releaseOwnedOnFailure()
      return {
        status: 'failed',
        errorCode: 'bridge_sidecar_timeout',
        detail: `bridge sidecar not ready within ${this.deadlineMs}ms${stderr}`,
        retryable: true
      }
    }

    const ownedPid = this.getOwnedPidFn()
    const after = this.readSidecarFn()
    const afterPid = after && typeof after.pid === 'number' ? after.pid : null
    const afterPort = after && typeof after.bridgePort === 'number' ? after.bridgePort : null
    const afterPidAlive = afterPid !== null && this.isPidAlive(afterPid)
    // f43 robustness4：sidecar 指向**死 pid** 即 stale——即便其记录口与新桥口相同，也不能作为所有权主张。
    // 旧实现在此把死 pid 26840 当作「活的不同进程占口」，误报 bridge_pid_mismatch 并杀掉刚 spawn 的新桥。
    if (afterPid !== null && !afterPidAlive) {
      this.log.warn('bridge post-spawn sidecar stale (dead pid) -> refresh with owned pid', {
        stalePid: afterPid,
        ownedPid,
        afterPort,
        port
      })
    }
    const sidecarPid = afterPort === port && afterPid !== null && afterPidAlive ? afterPid : null
    if (ownedPid !== null && sidecarPid !== null && ownedPid !== sidecarPid) {
      // 真冲突：**活的**不同进程占口 → 拒绝并清理自有 spawn，不杀共享桥。
      this.releaseOwnedOnFailure()
      return {
        status: 'failed',
        errorCode: 'bridge_pid_mismatch',
        detail: `sidecar pid ${sidecarPid} (live) != owned pid ${ownedPid}; refusing to kill shared bridge`,
        retryable: true
      }
    }

    // 握手修复：每轮重解析 sidecar **实际口**并按 owned pid 跟随 supervisor 有界重启，
    // 不再对首次拿到的（可能已死）端口盲等整个 deadline。
    const health = await this.waitForSpawnedHealth(ctx, deadlineAt, port)
    if (!health.ok) {
      const stderr = this.stderrHint()
      this.releaseOwnedOnFailure()
      return {
        status: 'failed',
        errorCode: 'bridge_unhealthy',
        detail: `bridge spawned but /healthz not healthy within ${this.deadlineMs}ms (${health.detail}${stderr})`,
        retryable: true
      }
    }

    const finalPort = health.port ?? port
    const base = resolveBase(undefined, finalPort)
    const finalPid = health.pid ?? this.getOwnedPidFn() ?? undefined
    this.configHash = this.computeConfigHash(ctx.configFingerprint, base, finalPort)
    this.writeSidecar(this.sidecarPath, this.sidecarPayload(base, finalPort, 'spawned', finalPid))
    this.log.info('bridge spawned and healthy', { base, pid: finalPid })
    return {
      status: 'ok',
      detail: `bridge ready ${base} (spawned)`,
      handles: { bridgeBaseUrl: base },
      evidenceRef: `bridge:spawn:${finalPort}`
    }
  }

  private stderrHint(): string {
    try {
      const path = this.getStderrLogPathFn()
      return path ? `; stderr=${path}` : ''
    } catch {
      return ''
    }
  }

  /**
   * spawn 后健康轮询（每轮重解析实际口）：
   * - sidecar 的 pid 与当前 owned pid 一致且存活 → 以该 bridgePort 为准；
   * - owned 进程退出（supervisor 有界重启窗口内）→ 保持 warming，等待新 sidecar；
   * - 仅在 deadline 到点仍不健康才返回 failed。
   */
  private async waitForSpawnedHealth(
    ctx: StepContext,
    deadlineAt: number,
    initialPort: number
  ): Promise<{ ok: boolean; pid?: number; port?: number; detail?: string }> {
    let lastPort: number = initialPort
    let lastDetail = 'not probed'
    let everReachable = false
    while (this.nowFn() < deadlineAt) {
      if (ctx.signal.aborted) return { ok: false, port: lastPort, detail: 'aborted' }
      const ownedPid = this.getOwnedPidFn()
      const sc = this.readSidecarFn()
      const scPid = sc && typeof sc.pid === 'number' ? sc.pid : null
      const scPort = sc && sc.ready === true && typeof sc.bridgePort === 'number' ? sc.bridgePort : null
      const scPidAlive = scPid !== null && this.isPidAlive(scPid)
      const ownedMatches = scPid !== null && (ownedPid === null || scPid === ownedPid)

      let basePort = lastPort
      let expectedPid: number | undefined = ownedPid ?? undefined
      if (scPort !== null && scPid !== null && scPidAlive && ownedMatches) {
        basePort = scPort
        expectedPid = scPid
      }

      const base = resolveBase(undefined, basePort)
      const health = await this.checkHealth(base, expectedPid)
      if (health.ok) return { ok: true, pid: health.pid, port: basePort }
      if (health.reachable) everReachable = true
      lastPort = basePort
      lastDetail = `${base}: ${health.detail ?? 'unhealthy'}${
        scPid !== null && !scPidAlive ? ' (bridge pid exited; awaiting supervisor restart)' : ''
      }`
      this.reportProgress(ctx, lastDetail, basePort, everReachable)
      await this.sleepFn(this.pollMs)
    }
    return { ok: false, port: lastPort, detail: `${lastDetail}; reachable=${everReachable}` }
  }

  private reportProgress(ctx: StepContext, detail: string, port: number | null, warming: boolean): void {
    try {
      ctx.onProgress?.({
        phase: 'warming',
        detail,
        warming,
        info: { bridgePort: port },
        handles: port !== null ? { bridgeBaseUrl: resolveBase(undefined, port) } : undefined
      })
    } catch {
      /* progress must never break the step */
    }
  }

  private async checkHealth(
    base: string,
    expectedPid?: number
  ): Promise<{ ok: boolean; reachable: boolean; pid?: number; port: number; detail?: string }> {
    const port = Number(base.split(':').pop())
    try {
      const response = await this.fetchFn(`${base}${BRIDGE_HEALTH_PATH}`, { signal: this.timeoutSignal() })
      if (response.status !== 200) {
        return { ok: false, reachable: true, port, detail: `${BRIDGE_HEALTH_PATH} -> ${response.status}` }
      }
      let body: unknown
      try {
        body = response.json ? await response.json() : undefined
      } catch {
        body = undefined
      }
      if (!body || typeof body !== 'object' || Array.isArray(body)) {
        return { ok: false, reachable: true, port, detail: 'health body not an object' }
      }
      const pid = resolveHealthPid(body as Record<string, unknown>)
      if (pid === null) {
        return { ok: false, reachable: true, port, detail: 'health body missing numeric pid' }
      }
      if (expectedPid !== undefined && pid !== expectedPid) {
        return { ok: false, reachable: true, port, detail: `health pid ${pid} != expected ${expectedPid}` }
      }
      return { ok: true, reachable: true, port, pid }
    } catch (error) {
      return { ok: false, reachable: false, port, detail: errMsg(error) }
    }
  }

  private waitPortWithDeadline(deadlineAt: number, signal: AbortSignal): Promise<number | null> {
    const remaining = Math.max(0, deadlineAt - this.nowFn())
    return new Promise<number | null>((resolve) => {
      let settled = false
      const finish = (value: number | null): void => {
        if (settled) return
        settled = true
        clearTimeout(timer)
        signal.removeEventListener('abort', onAbort)
        resolve(value)
      }
      const onAbort = (): void => finish(null)
      const timer = setTimeout(() => finish(null), remaining)
      if (signal.aborted) finish(null)
      else signal.addEventListener('abort', onAbort, { once: true })
      // 把剩余预算交给 sidecar 等待（默认实现会传给 BridgeProcessManager.waitReady）。
      this.waitSidecarPort(remaining)
        .then((port) => finish(port))
        .catch(() => finish(null))
    })
  }

  private isColdStartAllowed(ctx: StepContext): boolean {
    if (typeof ctx.allowColdStart === 'boolean') return ctx.allowColdStart
    const fromDeps = this.allowColdStart()
    if (typeof fromDeps === 'boolean') return fromDeps
    const envValue = trim(this.env().EUREKA_BRIDGE_ALLOW_COLD_START).toLowerCase()
    if (envValue === '0' || envValue === 'false' || envValue === 'off' || envValue === 'no') return false
    return true
  }

  private releaseOwnedOnFailure(): void {
    if (!this.ownsProcess) return
    this.ownsProcess = false
    try {
      this.stopOwnedFn()
    } catch (error) {
      this.log.warn('bridge owned failure cleanup failed', { error: errMsg(error) })
    }
  }

  private defaultPackagedRuntimeCheck(): PackagedRuntimeCheck {
    if (!this.isPackaged()) return { available: true }
    const spec = resolveBridgeLaunchSpec(this.env() as NodeJS.ProcessEnv, (filePath) => {
      try {
        return fs.existsSync(filePath)
      } catch {
        return false
      }
    })
    if (!spec) return { available: false, detail: 'packaged bridge runtime missing (python/modules)' }
    return { available: true }
  }

  private timeoutSignal(): AbortSignal | undefined {
    try {
      return AbortSignal.timeout(this.healthTimeoutMs)
    } catch {
      return undefined
    }
  }

  private computeConfigHash(configFingerprint: string, base: string, port: number): string {
    return createHash('sha256').update(`${configFingerprint}|${base}|${port}|${this.isPackaged() ? 'packaged' : 'dev'}`).digest('hex')
  }

  private sidecarPayload(
    baseUrl: string,
    bridgePort: number,
    source: BridgeAttachSource,
    pid?: number
  ): BridgeProviderSidecar {
    return {
      schema: BRIDGE_PROVIDER_SIDECAR_SCHEMA,
      baseUrl,
      bridgePort,
      source,
      pid,
      configHash: this.configHash ?? undefined,
      updatedAt: new Date(this.nowFn()).toISOString()
    }
  }
}

export function createBridgeRuntimeProvider(deps: BridgeRuntimeProviderDeps = {}): BridgeRuntimeProvider {
  return new BridgeRuntimeProviderImpl(deps)
}





