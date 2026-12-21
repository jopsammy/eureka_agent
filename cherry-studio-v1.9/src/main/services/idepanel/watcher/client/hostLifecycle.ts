/**
 * hostLifecycle.ts——监视宿主子进程生命周期管理（cherry 主进程侧，G-2）。
 *
 * 职责（v3 §一 hostLifecycle 行 + 增强B B2.3-R2③ / B3.1）：
 * - 双形态 fork 路径解析（B0 扩面 + R8-6 dev 候选扩展）：env override（EUREKA_WATCHER_HOST_ENTRY）→
 *   生产 resourcesPath/watcher-host/watcherHost.js → dev（EUREKA_PROJECT_ROOT 派生 → appPath
 *   `..` 既有派生 → appPath 逐级上溯兜底——offset 实例 appPath=out-offset-N/main 漂移形态），
 *   两形态均 .cjs 兜底；全不存在 → 显式 throw（fail-visible，不假就绪）；
 * - 非预期退出处置：退避重启 BASE×2^(n-1) cap MAX；崩溃签名 3221226505 连发
 *   CRASH_SIGNATURE_SWITCH_THRESHOLD 次 → onCrashSignatureSwitch（切 js-early-exit
 *   由 client 装配层执行）；连续失败 QUIESCED 阈值次 → 熔断停自动重启（显式态）；
 * - stop：stopping 标记 + shutdown 宽限后 kill 兜底（宽限期自 clocks 投影）。
 *
 * 常量零本地复制：全部 import 自 '@watcher-host'（模块9 clocks.ts/protocol.ts 投影）。
 * fork 实现可注入（测试假身 = 假进程句柄，协议/时序逻辑仍真跑；真实 fork 由
 * sandbox Electron 探针覆盖，两层分工见变更文档 §1.3）。
 */
import { app, utilityProcess } from 'electron'
import { existsSync } from 'node:fs'
import { join } from 'node:path'

import {
  CRASH_SIGNATURE_EXIT_CODE,
  CRASH_SIGNATURE_SWITCH_THRESHOLD,
  SHUTDOWN_GRACE_MS,
  WATCHDOG_QUIESCE_AFTER_CONSECUTIVE_FAILURES,
  WATCHDOG_RESTART_BACKOFF_BASE_MS,
  WATCHDOG_RESTART_BACKOFF_MAX_MS
} from '@watcher-host'

/** utilityProcess 子进程句柄最小结构面。 */
export interface HostChildHandle {
  readonly pid?: number
  postMessage(message: unknown): void
  kill(): void
  on(event: 'spawn' | 'exit' | 'message', listener: (arg?: unknown) => void): void
}

export type ForkImpl = (
  entryPath: string,
  args: string[],
  options: { env: NodeJS.ProcessEnv; stdio: 'pipe' }
) => HostChildHandle

export type HostLifecycleState = 'STOPPED' | 'RUNNING' | 'BACKOFF' | 'QUIESCED'

export interface HostLifecycleEvents {
  /** 子进程 spawn 成功（generation 单调增——client 据此装配消息监听 + 下发 config）。 */
  onChildSpawn(child: HostChildHandle, generation: number): void
  /** 子进程退出（含预期路径；stopping 中的退出同样回报，state 已置 STOPPED）。 */
  onChildExit(code: number | null, generation: number): void
  onStateChange(state: HostLifecycleState): void
  /** 崩溃签名连发达阈值（client 装配层据此切 ignoreMode=js-early-exit，B2.3-R2③）。 */
  onCrashSignatureSwitch?(consecutiveCount: number): void
  /** 时间线日志（[host-lc] 前缀单行，机器可复算）。 */
  onTimeline?(line: string): void
}

export interface HostLifecycleOptions {
  resolveEntry?: () => string
  forkImpl?: ForkImpl
  /** 追加注入子进程 env（探针档位；叠加在 process.env 之上）。 */
  env?: NodeJS.ProcessEnv
  now?: () => number
}

// ---------------------------------------------------------------------------
// 双形态 fork 路径解析（纯函数，可注入 exists 直测）
// ---------------------------------------------------------------------------

export interface EntryPathInput {
  envOverride?: string
  isPackaged: boolean
  resourcesPath?: string
  /** dev 形态 cherry 仓根（app.getAppPath()）。 */
  appPath: string
  /**
   * dev 形态工程根（EUREKA_PROJECT_ROOT；start_dev.py/launcher 注入）。
   * offset 实例 appPath 漂移为 out-offset-N/main（K5 构建面隔离）时经此派生命中真入口（R8-6）。
   */
  projectRoot?: string
  exists: (p: string) => boolean
}

export interface EntryPathResolution {
  entryPath: string
  form: 'env-override' | 'prod' | 'dev'
  tried: string[]
}

/** 双形态解析（v3 §2.9 B0 扩面 + R8-6 dev 候选扩展）；全候选缺失 → throw（fail-visible）。 */
export function resolveHostEntryPath(input: EntryPathInput): EntryPathResolution {
  const candidates: Array<{ path: string | undefined; form: EntryPathResolution['form'] }> = [
    { path: input.envOverride, form: 'env-override' }
  ]
  if (input.isPackaged) {
    candidates.push(
      { path: input.resourcesPath ? join(input.resourcesPath, 'watcher-host', 'watcherHost.js') : undefined, form: 'prod' },
      { path: input.resourcesPath ? join(input.resourcesPath, 'watcher-host', 'watcherHost.cjs') : undefined, form: 'prod' }
    )
  } else {
    // dev 候选基座（按序求值；R8-6 扩展——offset 实例 appPath=out-offset-N/main 时，既有
    // `..` 解析到 out-offset-N/modules/…（不存在；start_dev_dev-100.log 01:21 tried 路径实证））：
    //   ② EUREKA_PROJECT_ROOT 派生（start_dev.py 注入；offset 形态主通路）
    //   ③ 既有 appPath `..`（基线形态：appPath=cherry 仓根 → 工程根，逐字节保留）
    //   ④ appPath 逐级上溯兜底（`../..` 与 `../../..`）：覆盖 out-*/main 形态——磁盘实证
    //      cherry/modules 不存在，out-*/main 达工程根需 3 级（main→out-*→cherry→根）。
    const devBases: Array<string | undefined> = [
      input.projectRoot,
      join(input.appPath, '..'),
      join(input.appPath, '..', '..'),
      join(input.appPath, '..', '..', '..')
    ]
    for (const base of devBases) {
      if (!base) continue
      candidates.push(
        { path: join(base, 'modules', '模块9_IDE监视宿主', 'dist', 'host', 'watcherHost.js'), form: 'dev' },
        { path: join(base, 'modules', '模块9_IDE监视宿主', 'dist', 'host', 'watcherHost.cjs'), form: 'dev' }
      )
    }
  }
  const tried: string[] = []
  for (const c of candidates) {
    if (!c.path) continue
    tried.push(c.path)
    if (input.exists(c.path)) return { entryPath: c.path, form: c.form, tried }
  }
  throw new Error(`[watcherHost] fork 入口缺失（tried: ${tried.join(' | ')}）——G-1b R-A 红锚形态，禁止假就绪`)
}

/** 生产默认解析器（electron app 值注入；测试经 EntryPathInput 直测纯函数）。 */
export function defaultResolveEntry(): string {
  return resolveHostEntryPath({
    envOverride: process.env.EUREKA_WATCHER_HOST_ENTRY,
    isPackaged: app.isPackaged,
    resourcesPath: process.resourcesPath,
    appPath: app.getAppPath(),
    // R8-6：offset 实例 appPath 漂移时经工程根派生命中真入口（start_dev.py 恒注入该键）。
    projectRoot: process.env.EUREKA_PROJECT_ROOT,
    exists: (p) => existsSync(p)
  }).entryPath
}

const defaultFork: ForkImpl = (entryPath, args, options) =>
  utilityProcess.fork(entryPath, args, options) as unknown as HostChildHandle

// ---------------------------------------------------------------------------
// HostLifecycle
// ---------------------------------------------------------------------------

export class HostLifecycle {
  private child: HostChildHandle | null = null
  private generation = 0
  private consecutiveFailures = 0
  private crashSignatureCount = 0
  private state: HostLifecycleState = 'STOPPED'
  private stopping = false
  private backoffTimer: ReturnType<typeof setTimeout> | null = null
  private killTimer: ReturnType<typeof setTimeout> | null = null
  private readonly now: () => number

  constructor(
    private readonly events: HostLifecycleEvents,
    private readonly opts: HostLifecycleOptions = {}
  ) {
    this.now = opts.now ?? (() => Date.now())
  }

  get currentState(): HostLifecycleState {
    return this.state
  }

  get currentChild(): HostChildHandle | null {
    return this.child
  }

  get currentGeneration(): number {
    return this.generation
  }

  /** 崩溃签名连发计数（观测面）。 */
  get crashSignatureStreak(): number {
    return this.crashSignatureCount
  }

  start(): void {
    if (this.state === 'RUNNING' || this.state === 'BACKOFF') return
    this.stopping = false
    this.spawnChild()
  }

  /** 健康确认（首心跳到达时由 client 调用）：复位连续失败与崩溃签名连发计数。 */
  noteHealthy(): void {
    this.consecutiveFailures = 0
    this.crashSignatureCount = 0
  }

  /** 看门狗判挂处置：杀当前子进程——其 'exit' 走统一非预期退出路径（退避重启）。 */
  requestRestart(reason: string): void {
    this.timeline(`restart-request reason=${reason}`)
    if (this.child) this.child.kill()
    else if (this.state !== 'QUIESCED') this.spawnChild()
  }

  /** 停机：stopping 标记（退出不再触发重启）+ 宽限后 kill 兜底。 */
  stop(graceMs: number = SHUTDOWN_GRACE_MS): void {
    this.stopping = true
    if (this.backoffTimer !== null) clearTimeout(this.backoffTimer)
    this.backoffTimer = null
    const child = this.child
    if (!child) {
      this.setState('STOPPED')
      return
    }
    this.killTimer = setTimeout(() => {
      this.timeline(`kill-after-grace graceMs=${graceMs}`)
      child.kill()
    }, graceMs)
  }

  private spawnChild(): void {
    const entry = (this.opts.resolveEntry ?? defaultResolveEntry)()
    const fork = this.opts.forkImpl ?? defaultFork
    const child = fork(entry, [], { env: { ...process.env, ...this.opts.env }, stdio: 'pipe' })
    this.child = child
    const gen = ++this.generation
    this.timeline(`fork gen=${gen} pid=${child.pid ?? '?'} entry=${entry}`)
    child.on('spawn', () => {
      if (gen !== this.generation) return
      // 注意：spawn 成功 ≠ 健康（#250 形态 = spawn 成功、订阅时崩溃）——
      // consecutiveFailures 只在 noteHealthy（首心跳到达）时复位。
      this.setState('RUNNING')
      this.events.onChildSpawn(child, gen)
    })
    child.on('exit', (code) => {
      if (gen !== this.generation) return
      this.child = null
      if (this.killTimer !== null) clearTimeout(this.killTimer)
      this.killTimer = null
      this.events.onChildExit(typeof code === 'number' ? code : null, gen)
      if (this.stopping) {
        this.setState('STOPPED')
        return
      }
      this.handleUnexpectedExit(typeof code === 'number' ? code : null)
    })
  }

  private handleUnexpectedExit(code: number | null): void {
    this.consecutiveFailures++
    this.timeline(`unexpected-exit gen=${this.generation} code=${code ?? 'null'} streak=${this.consecutiveFailures}`)
    if (code === CRASH_SIGNATURE_EXIT_CODE) {
      this.crashSignatureCount++
      this.timeline(`crash-signature count=${this.crashSignatureCount} code=${code}`)
      if (this.crashSignatureCount >= CRASH_SIGNATURE_SWITCH_THRESHOLD) {
        this.events.onCrashSignatureSwitch?.(this.crashSignatureCount)
      }
    }
    if (this.consecutiveFailures >= WATCHDOG_QUIESCE_AFTER_CONSECUTIVE_FAILURES) {
      this.setState('QUIESCED')
      this.timeline(`QUIESCED after=${this.consecutiveFailures} consecutive failures`)
      return
    }
    // 退避：BASE × 2^(n-1)，capped MAX（clocks.ts 标定依据注释）。
    const delay = Math.min(
      WATCHDOG_RESTART_BACKOFF_BASE_MS * 2 ** (this.consecutiveFailures - 1),
      WATCHDOG_RESTART_BACKOFF_MAX_MS
    )
    this.setState('BACKOFF')
    this.timeline(`backoff delayMs=${delay}`)
    this.backoffTimer = setTimeout(() => {
      this.backoffTimer = null
      if (!this.stopping) this.spawnChild()
    }, delay)
  }

  private setState(state: HostLifecycleState): void {
    if (this.state === state) return
    this.state = state
    this.events.onStateChange(state)
  }

  private timeline(detail: string): void {
    this.events.onTimeline?.(`[host-lc] ts=${new Date(this.now()).toISOString()} ${detail}`)
  }
}
