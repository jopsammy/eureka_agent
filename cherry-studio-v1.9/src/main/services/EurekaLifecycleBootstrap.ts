/**
 * EurekaLifecycleBootstrap —— f48 W4 / C4：eureka 生命周期可注入装配单元。
 *
 * `index.ts` 是重副作用入口（不能直接单测），故把「health/control/tray/IPC/before-quit/will-quit」
 * 的装配与退出编排调度收敛到本模块，`index.ts` 只做薄调用。所有副作用（electron / 具体服务 /
 * 真实 kill runner）经依赖注入；核心 `bootstrap` / `requestExit` / `shutdown` / `handleBeforeQuit`
 * 为可单测纯逻辑（测试注入 fake census + 记录 runner，绝不真杀）。
 *
 * 硬约束：
 * - eureka 模式（`isEurekaMode`）关闭时 `bootstrap` 直接返回（chatbox 零行为变化）。
 * - `requestExit` 防重入（`exitStarted`），census → buildExitPlan → executeExitPlan；绝不按名 kill
 *   （runner 只消费 ExitPlan 的精确 entry/args；测试用记录 runner）。
 * - `shutdown` 幂等停止 health + control endpoint 各一次。
 * - 测试自省 handler 仅 `EUREKA_TEST_HOOKS === '1'` 时注册（生产不注册，FC13）。
 *
 * 证据：`test_reports/gui-tray-lifecycle/fc6-8/c4/`、`.../fc13/c4/`。
 */
import { spawn } from 'node:child_process'
import path from 'node:path'

import { IpcChannel } from '@shared/IpcChannel'

import type { EurekaExitChoice } from './EurekaExitConfirmService'
import type { CensusResult } from './EurekaInstanceCensus'
import {
  EXIT_ENTRY,
  buildExitPlan,
  executeExitPlan,
  formatExecutionLog,
  formatExitPlanLog,
  type ExitExecutionResult,
  type ExitPlan,
  type ExitScope,
  type ExitSurfacesInput,
  type ExitTarget,
  type StartDevEntry,
  type TargetRunResult
} from './EurekaExitOrchestrator'

export type EurekaTrayHealthState = 'orange' | 'gray'

/** 控制端点对 TUI 的注入面（结构投影，与 `EurekaControlEndpoint.getControlEnv()` 同形）。 */
export interface EurekaControlEnvLike {
  baseUrl: string
  token: string
  instanceTag: string
}

/**
 * f48 W4.1（C4/E3 收尾）：控制端点 → TUI 注入源的共享注册表。
 *
 * `index.ts` 里 bootstrap 用 `new EurekaControlEndpoint(...)` 建实例，而 `EurekaTuiLauncher`
 * 缺省读模块级单例 → TUI 拿不到 descriptor/env。bootstrap 启动端点后把**该实例**注册到本
 * 注册表，launcher 从同一实例读 base/token/tag/descriptor（同源）；shutdown 时清空。
 */
export interface EurekaControlEnvSource {
  getControlEnv(): EurekaControlEnvLike | null
  getState?(): { descriptorPath?: string | null } | null
}

let controlEnvSource: EurekaControlEnvSource | null = null

export function setEurekaControlEnvSource(source: EurekaControlEnvSource | null): void {
  controlEnvSource = source
}

export function getEurekaControlEnvSource(): EurekaControlEnvSource | null {
  return controlEnvSource
}

export interface EurekaHealthLike {
  start(): void
  stop(): void
  getState(): EurekaTrayHealthState
  getSnapshot?(): unknown
  on?(event: 'health', listener: (state: EurekaTrayHealthState) => void): () => void
  onHealthChange(listener: (state: EurekaTrayHealthState, snapshot: unknown) => void): () => void
}

export interface EurekaControlEndpointLike extends EurekaControlEnvSource {
  start(): Promise<unknown>
  stop(): Promise<void>
}

export interface EurekaTrayEnableLikeOptions {
  healthService?: EurekaHealthLike | null
  instanceTag?: string
  hideAll?: () => void | Promise<void>
  showAll?: () => void | Promise<void>
  onConfirmedQuit?: () => void | Promise<void>
}

export interface EurekaTrayLike {
  enableEurekaTray(options: EurekaTrayEnableLikeOptions): void
  getEurekaState?(): unknown
  setEurekaHidden?(hidden: boolean): void
}

export interface EurekaRegistryLike {
  hideAll(): number
  showAll(): number
  isHidden?(): boolean
  describe?(): unknown[]
}

export interface EurekaIpcHandler {
  (event: unknown, ...args: any[]): unknown
}

export interface EurekaIpcAdapter {
  handle(channel: string, listener: EurekaIpcHandler): void
  removeHandler(channel: string): void
  broadcast(channel: string, payload: unknown): void
}

export interface EurekaLoggerLike {
  info(message: string, meta?: unknown): void
  warn(message: string, meta?: unknown): void
  error(message: string, meta?: unknown): void
}

export interface EurekaLifecycleDeps {
  isEurekaMode: () => boolean
  resolveHandles: () => { kernelBaseUrl?: string; bridgeBaseUrl?: string }
  selfPid: () => number
  selfTag: string
  envIsolation?: string
  offset?: number
  createHealthService: (options: {
    resolveHandles: () => { kernelBaseUrl?: string; bridgeBaseUrl?: string }
  }) => EurekaHealthLike
  createControlEndpoint: (options: {
    onSystemQuit: () => void | Promise<void>
  }) => EurekaControlEndpointLike
  tray?: EurekaTrayLike | null
  registry?: EurekaRegistryLike | null
  census: () => Promise<CensusResult> | CensusResult
  runner: (target: ExitTarget) => Promise<TargetRunResult>
  buildExitPlan?: typeof buildExitPlan
  executeExitPlan?: typeof executeExitPlan
  startDev?: StartDevEntry
  surfaces?: ExitSurfacesInput
  /**
   * f48 W5（L1）：退出一刻按 census + runtime 动态派生 surfaces（优先于静态 `surfaces`）。
   * 生产由 `index.ts` 注入 `deriveExitSurfaces(...)`；测试可注入夹具。
   */
  resolveSurfaces?: (census: CensusResult) => ExitSurfacesInput
  /**
   * f48 W5（L2）：托盘 / 控制端点确认「彻底退出」后触发 Electron 退出，与 X 同构。
   * 生产 = `() => { app.isQuitting = true; app.quit() }`；测试注入 spy。
   */
  requestAppQuit?: () => void | Promise<void>
  logger?: EurekaLoggerLike
  ipc?: EurekaIpcAdapter | null
  testHooksEnabled?: () => boolean
  closeWindow?: (windowId?: number) => void
  requestTrayExit?: () => Promise<unknown>
  /**
   * f48 W4.1（C4/E3）：把已启动的控制端点注册为 TUI 注入源（缺省 = 模块注册表）。
   * 测试可注入 spy；生产 = `setEurekaControlEnvSource`（launcher 从同一实例读 env/descriptor）。
   */
  registerControlSource?: (source: EurekaControlEnvSource | null) => void
  /**
   * H1：打包态识别（默认 env EUREKA_IS_PACKAGED/EUREKA_PACKAGED=1）。
   * 打包态退出不走 start_dev.py / 系统 python / 裸 PY 模块名，改走托管 JS 资源关闭。
   */
  isPackaged?: () => boolean
  /** H1：打包态托管资源关闭（bridge/runtimeManager/aux/localModel/TUI；精确 owned PID，不按名杀）。 */
  shutdownManaged?: () => void | Promise<void>
}

export interface EurekaLifecycleState {
  mode: boolean
  bootstrapped: boolean
  exitStarted: boolean
  exitCompleted: boolean
  health: EurekaTrayHealthState | null
  controlStarted: boolean
  lastExitReason: string | null
  lastExitOk: boolean | null
  error: string | null
}

export interface EurekaLifecycle {
  bootstrap(): Promise<void>
  requestExit(reason?: string): Promise<ExitExecutionResult | null>
  shutdown(): Promise<void>
  handleBeforeQuit(reason?: string): Promise<ExitExecutionResult | null>
  registerIpc(): void
  getState(): EurekaLifecycleState
}

const silentLogger: EurekaLoggerLike = {
  info: () => {},
  warn: () => {},
  error: () => {}
}

function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : String(error)
}

export function createEurekaLifecycle(deps: EurekaLifecycleDeps): EurekaLifecycle {
  const logger = deps.logger ?? silentLogger
  const buildPlan = deps.buildExitPlan ?? buildExitPlan
  const runPlan = deps.executeExitPlan ?? executeExitPlan
  const testHooksEnabled = deps.testHooksEnabled ?? (() => process.env.EUREKA_TEST_HOOKS === '1')
  const registerControlSource = deps.registerControlSource ?? setEurekaControlEnvSource
  const isPackagedMode =
    deps.isPackaged ??
    (() => {
      const env = process.env
      return (env.EUREKA_IS_PACKAGED ?? '').trim() === '1' || (env.EUREKA_PACKAGED ?? '').trim() === '1'
    })

  /** 只把「可提供 getControlEnv」的端点注册为 TUI 注入源；否则清空（不伪造可用端点）。 */
  function applyControlSource(endpoint: EurekaControlEndpointLike | null): void {
    registerControlSource(endpoint && typeof endpoint.getControlEnv === 'function' ? endpoint : null)
  }

  let bootstrapped = false
  let bootstrapping: Promise<void> | null = null
  let exitStarted = false
  let exitCompleted = false
  let shuttingDown: Promise<void> | null = null

  let health: EurekaHealthLike | null = null
  let control: EurekaControlEndpointLike | null = null
  let unsubscribeHealth: (() => void) | null = null
  let lastResult: ExitExecutionResult | null = null
  let lastPlan: ExitPlan | null = null
  let lastExitReason: string | null = null
  let lastError: string | null = null

  async function hideAll(): Promise<void> {
    deps.registry?.hideAll()
    deps.tray?.setEurekaHidden?.(true)
  }

  async function showAll(): Promise<void> {
    deps.registry?.showAll()
    deps.tray?.setEurekaHidden?.(false)
  }

  async function requestExit(reason = 'requested'): Promise<ExitExecutionResult | null> {
    if (!deps.isEurekaMode()) return null
    if (exitStarted) {
      logger.info('exit orchestration already started; ignoring duplicate request', { reason })
      return lastResult
    }
    exitStarted = true
    lastExitReason = reason
    try {
      // H1：打包态退出绝不 spawn start_dev.py / 系统 python / 裸 PY 模块名（缺脚本 ENOENT），
      // 改走托管 JS 资源关闭（bridge/runtimeManager provider/aux/localModel/TUI 精确 owned PID）。
      if (isPackagedMode()) {
        const blockedReasons: string[] = []
        let ok = true
        if (!deps.shutdownManaged) {
          ok = false
          blockedReasons.push(
            'packaged 退出：shutdownManaged 未注入（禁止回落 start_dev.py / 系统 python / 裸模块名）'
          )
        } else {
          try {
            await deps.shutdownManaged()
          } catch (error) {
            ok = false
            blockedReasons.push(`packaged 托管资源关闭失败: ${errorMessage(error)}`)
          }
        }
        const result: ExitExecutionResult = {
          executed: [],
          skippedShared: false,
          blockedReasons,
          toctou: { required: false, rechecked: false, aborted: false },
          ok,
          complete: ok
        }
        lastResult = result
        exitCompleted = true
        logger.info('packaged exit via managed shutdown (no start_dev.py / python / naked module spawn)', {
          ok,
          reason
        })
        logger.info(formatExecutionLog(result))
        return result
      }
      const censusResult = await deps.census()
      // f48 W5（L1）：优先用「退出一刻」的 census 动态派生 surfaces（生产接线），回退静态 surfaces。
      const surfaces = deps.resolveSurfaces ? deps.resolveSurfaces(censusResult) : deps.surfaces
      const plan = buildPlan({
        census: censusResult,
        selfPid: deps.selfPid(),
        startDev: deps.startDev,
        surfaces
      })
      lastPlan = plan
      logger.info(formatExitPlanLog(plan))
      const result = await runPlan(plan, {
        run: deps.runner,
        rerunCensus: () => deps.census()
      })
      lastResult = result
      exitCompleted = true
      logger.info(formatExecutionLog(result))
      return result
    } catch (error) {
      lastError = errorMessage(error)
      logger.error('exit orchestration failed', { error: lastError })
      return null
    }
  }

  async function bootstrap(): Promise<void> {
    if (!deps.isEurekaMode()) {
      logger.info('eureka lifecycle skipped (chatbox mode)')
      return
    }
    if (bootstrapped) return
    if (bootstrapping) return bootstrapping
    bootstrapping = (async () => {
      health = deps.createHealthService({ resolveHandles: deps.resolveHandles })
      health.start()
      unsubscribeHealth = health.onHealthChange((state) => {
        deps.ipc?.broadcast(IpcChannel.EurekaTray_HealthChanged, { state })
      })

      control = deps.createControlEndpoint({
        onSystemQuit: async () => {
          // f48 W5（L2）：先编排停自有栈，再与 X 同构触发 Electron 退出（否则壳/托盘/窗口残留）。
          await requestExit('control-endpoint')
          await deps.requestAppQuit?.()
        }
      })
      try {
        await control.start()
      } catch (error) {
        lastError = errorMessage(error)
        logger.error('eureka control endpoint start failed', { error: lastError })
      }
      // f48 W4.1：把实际启动的端点注册为 TUI 注入源（同一实例 → 同源 base/token/descriptor）。
      applyControlSource(control)

      deps.tray?.enableEurekaTray({
        healthService: health,
        instanceTag: deps.selfTag,
        hideAll,
        showAll,
        onConfirmedQuit: async () => {
          // f48 W5（L2）：托盘「彻底退出」与 X 同构——先编排停自有栈，再触发 app.quit。
          await requestExit('tray-confirm')
          await deps.requestAppQuit?.()
        }
      })

      bootstrapped = true
      registerIpc()
    })()
    try {
      await bootstrapping
    } finally {
      bootstrapping = null
    }
  }

  async function shutdown(): Promise<void> {
    if (shuttingDown) return shuttingDown
    shuttingDown = (async () => {
      try {
        unsubscribeHealth?.()
      } catch {
        /* 退订失败不阻断清理 */
      } finally {
        unsubscribeHealth = null
      }
      try {
        health?.stop()
      } catch (error) {
        logger.warn('health service stop failed', { error: errorMessage(error) })
      }
      try {
        await control?.stop()
      } catch (error) {
        logger.warn('control endpoint stop failed', { error: errorMessage(error) })
      } finally {
        // 端点已停 → 撤销 TUI 注入源（避免 TUI 注入已失效端点）。
        applyControlSource(null)
      }
    })()
    return shuttingDown
  }

  async function handleBeforeQuit(reason = 'before-quit'): Promise<ExitExecutionResult | null> {
    if (!deps.isEurekaMode()) return null
    return requestExit(reason)
  }

  function describeExit(): Record<string, unknown> | null {
    if (!lastResult) return null
    return {
      reason: lastExitReason,
      ok: lastResult.ok,
      complete: lastResult.complete,
      skippedShared: lastResult.skippedShared,
      blockedReasons: lastResult.blockedReasons,
      toctou: lastResult.toctou
    }
  }

  function registerIpc(): void {
    const ipc = deps.ipc
    if (!ipc) return

    ipc.handle(IpcChannel.EurekaTray_GetHealth, () => ({
      state: health?.getState() ?? 'gray',
      snapshot: health?.getSnapshot?.() ?? null
    }))
    ipc.handle(IpcChannel.EurekaTray_HideAll, async () => {
      await hideAll()
      return { hidden: true }
    })
    ipc.handle(IpcChannel.EurekaTray_ShowAll, async () => {
      await showAll()
      return { hidden: false }
    })

    if (!testHooksEnabled()) return

    ipc.handle(IpcChannel.EurekaTest_RequestClose, (_event, windowId) => {
      deps.closeWindow?.(typeof windowId === 'number' ? windowId : undefined)
      return { ok: true }
    })
    ipc.handle(IpcChannel.EurekaTest_TrayInvoke, async (_event, action) => {
      if (action === 'quit') {
        if (deps.requestTrayExit) return deps.requestTrayExit()
        return requestExit('tray-invoke')
      }
      return { ok: false, error: 'unsupported_action' }
    })
    ipc.handle(IpcChannel.EurekaTest_ExitRequest, async (_event, scope) =>
      requestExit(`test-exit:${String(scope ?? 'unspecified')}`)
    )
    ipc.handle(IpcChannel.EurekaTest_TrayDescribe, () => {
      const state = deps.tray?.getEurekaState?.() ?? null
      return { state, registry: deps.registry?.describe?.() ?? [] }
    })
    ipc.handle(IpcChannel.EurekaTest_WindowDescribe, () => deps.registry?.describe?.() ?? [])
    ipc.handle(IpcChannel.EurekaTest_Describe, () => ({
      ...getState(),
      tray: deps.tray?.getEurekaState?.() ?? null,
      windows: deps.registry?.describe?.() ?? [],
      exit: describeExit(),
      plan: lastPlan
        ? {
            scope: lastPlan.scope,
            isolation: lastPlan.isolation,
            killShared: lastPlan.killShared,
            failSafe: lastPlan.failSafe,
            targets: lastPlan.targets
          }
        : null
    }))
  }

  function getState(): EurekaLifecycleState {
    return {
      mode: deps.isEurekaMode(),
      bootstrapped,
      exitStarted,
      exitCompleted,
      health: health?.getState() ?? null,
      controlStarted: control !== null,
      lastExitReason,
      lastExitOk: lastResult ? lastResult.ok : null,
      error: lastError
    }
  }

  return { bootstrap, requestExit, shutdown, handleBeforeQuit, registerIpc, getState }
}

/** before-quit 调度：fire-and-forget 调用 `handleBeforeQuit`（重入由 requestExit 守卫）。 */
export function createBeforeQuitHandler(
  lifecycle: Pick<EurekaLifecycle, 'handleBeforeQuit'>
): (reason?: string) => void {
  return (reason = 'before-quit') => {
    void lifecycle.handleBeforeQuit(reason)
  }
}

// ---------------------------------------------------------------------------
// f48 W5（L3/L5）：before-quit 阻塞至编排完成（preventDefault + await + requestAppQuit）
// ---------------------------------------------------------------------------

const DEFAULT_BEFORE_QUIT_TIMEOUT_MS = 20000

function withTimeout<T>(promise: Promise<T>, ms: number): Promise<T | undefined> {
  return new Promise<T | undefined>((resolve, reject) => {
    const timer = setTimeout(() => resolve(undefined), ms)
    promise.then(
      (value) => {
        clearTimeout(timer)
        resolve(value)
      },
      (error) => {
        clearTimeout(timer)
        reject(error)
      }
    )
  })
}

export interface BlockingBeforeQuitDeps {
  /** 退出编排（census → 计划 → 精确 stop）；生产 = `lifecycle.handleBeforeQuit`。 */
  handleBeforeQuit: (reason?: string) => Promise<unknown>
  /** 仅 eureka 模式拦截；chatbox 保持原 Electron 行为（零变化）。 */
  isEurekaMode: () => boolean
  /** 编排完成（或有界超时）后触发 Electron 退出（生产 = app.isQuitting=true; app.quit()）。 */
  requestAppQuit: () => void | Promise<void>
  /** 整体有界超时（缺省 20s）。 */
  timeoutMs?: number
}

/**
 * f48 W5（L3）：before-quit **阻塞式**处理器。
 *
 * - eureka 模式首个 `before-quit` → `event.preventDefault()`，`await handleBeforeQuit`（有界超时）
 *   **完成/有界超时后**再 `requestAppQuit()`；重入守卫（二次触发直接放行 → 真正退出）。
 * - chatbox 模式不拦截（返回 resolved，不 preventDefault）。
 *
 * **红线**：不得在编排完成前 quit（否则异步 census+kill 未发起即退出）。
 */
export function createBlockingBeforeQuitHandler(
  deps: BlockingBeforeQuitDeps
): (event: { preventDefault: () => void }) => Promise<void> {
  const timeoutMs =
    typeof deps.timeoutMs === 'number' && deps.timeoutMs > 0 ? deps.timeoutMs : DEFAULT_BEFORE_QUIT_TIMEOUT_MS
  let handled = false
  return async (event: { preventDefault: () => void }): Promise<void> => {
    if (!deps.isEurekaMode()) return
    if (handled) return
    handled = true
    event.preventDefault()
    try {
      await withTimeout(Promise.resolve(deps.handleBeforeQuit('before-quit')), timeoutMs)
    } catch {
      /* 编排异常不阻断退出；有界超时兜底 */
    }
    try {
      await deps.requestAppQuit()
    } catch {
      /* 退出触发 best-effort */
    }
  }
}

// ---------------------------------------------------------------------------
// f48 W5（L1）：从 census + runtime 派生 ExitSurfacesInput / StartDevEntry（纯，可夹具复算）
// ---------------------------------------------------------------------------

export interface DeriveExitSurfacesInput {
  /** 退出一刻的 census（scope/isolation/ownership 唯一依据）。 */
  census: CensusResult
  /** 运行期解析后的 kernel/bridge baseUrl（`EurekaRuntimeManager.resolvedUrl()`）。 */
  runtime: { kernelBaseUrl?: string; bridgeBaseUrl?: string }
  /** `EUREKA_KERNEL_BACKEND`（缺省按端口推断：4096=opencode / 23336=prokaryon）。 */
  kernelBackendEnv?: string
  /** opencode 4096 精确停止能力（provider disposeOwned）；缺省 false → 4096 BLOCKED（不按名兜底）。 */
  opencodeDisposeOwnedAvailable?: boolean
  /** 共享核 guard-path（`EUREKA_KERNEL_STANDALONE_GUARD_PATH`；prokaryon 可仅靠 env，可选）。 */
  kernelGuardPath?: string | null
  /** 共享桥 guard-path（`EUREKA_BRIDGE_STANDALONE_GUARD_PATH`）；缺失 → BLOCKED（不杀）。 */
  bridgeGuardPath?: string | null
  /** f34 guardian pidfile（`EUREKA_F34_GUARD_PIDFILE_PATH`）；缺失 → BLOCKED（不杀）。 */
  guardianPidfile?: string | null
  /** `start_dev` 入口（缺省 `start_dev.py`）。 */
  startDev?: StartDevEntry
}

export interface DeriveExitSurfacesResult {
  surfaces: ExitSurfacesInput
  startDev: StartDevEntry
  warnings: string[]
}

function parseUrlPort(url?: string): number | null {
  if (typeof url !== 'string' || url.trim() === '') return null
  try {
    const parsed = new URL(url)
    const port = parsed.port ? Number(parsed.port) : null
    return port !== null && Number.isInteger(port) ? port : null
  } catch {
    return null
  }
}

function inferKernelBackend(
  kernelBaseUrl: string | undefined,
  backendEnv: string | undefined
): 'prokaryon' | 'opencode' {
  const explicit = (backendEnv ?? '').trim().toLowerCase()
  if (explicit === 'opencode' || explicit === 'prokaryon') return explicit
  const port = parseUrlPort(kernelBaseUrl)
  if (port === 4096) return 'opencode'
  return 'prokaryon'
}

/**
 * 从 census + runtime 派生退出 surfaces（J2/J4/H1/FC6「实际使用」口径）：
 * - `used` = 运行期 handles 可达 或 census ownership=owned；**未使用不入停止集**。
 * - 共享面停止只在 `single && !failSafe` 生效（门在 `buildExitPlan`，此处只描述 used/入口）。
 * - kernel：prokaryon 走 `--stop`（env 继承）；opencode 需 disposeOwned，缺则由编排记 4096 BLOCKED。
 * - bridge/guardian：guard-path/pidfile 可核实才给 stopArgs；不可核实 → `stopUnavailable`（BLOCKED、不杀）。
 */
export function deriveExitSurfaces(input: DeriveExitSurfacesInput): DeriveExitSurfacesResult {
  const { census, runtime } = input
  const warnings: string[] = []
  const startDev: StartDevEntry = input.startDev ?? { entry: EXIT_ENTRY.startDev }
  const surfaces: ExitSurfacesInput = {}

  const kernelOwned = census.ownership.kernel === 'owned'
  const kernelUsed = !!runtime.kernelBaseUrl || kernelOwned
  if (kernelUsed) {
    const backend = inferKernelBackend(runtime.kernelBaseUrl, input.kernelBackendEnv)
    if (backend === 'opencode') {
      surfaces.kernel = {
        used: true,
        backend: 'opencode',
        disposeOwnedAvailable: input.opencodeDisposeOwnedAvailable === true
      }
      if (input.opencodeDisposeOwnedAvailable !== true) {
        warnings.push('共享核 opencode(4096) 无 disposeOwned 精确停止能力 → 由编排记 BLOCKED（不按名兜底）')
      }
    } else {
      const stopArgs = input.kernelGuardPath ? ['--stop', '--guard-path', input.kernelGuardPath] : ['--stop']
      surfaces.kernel = { used: true, backend: 'prokaryon', stopArgs }
    }
  }

  const bridgeOwned = census.ownership.bridge === 'owned'
  const bridgeUsed = !!runtime.bridgeBaseUrl || bridgeOwned
  if (bridgeUsed) {
    if (input.bridgeGuardPath) {
      surfaces.bridge = { used: true, stopArgs: ['--stop', '--guard-path', input.bridgeGuardPath] }
    } else {
      surfaces.bridge = {
        used: true,
        stopUnavailable: true,
        blockedReason: '共享桥(8770) guard-path 不可核实 → BLOCKED（不杀、不按名兜底；禁静默留孤儿）'
      }
      warnings.push('共享桥 guard-path 不可核实 → 停止入口 BLOCKED（fail-safe 不杀）')
    }
  }

  const hsgOwned = census.ownership.hsg === 'owned'
  const guardianUsed = hsgOwned || kernelUsed || bridgeUsed
  if (guardianUsed) {
    if (input.guardianPidfile) {
      surfaces.guardian = { used: true, stopArgs: ['--stop', '--pidfile', input.guardianPidfile] }
    } else {
      surfaces.guardian = {
        used: true,
        stopUnavailable: true,
        blockedReason: 'f34 guardian/HSG/AEP pidfile 不可核实 → BLOCKED（不杀、不按名兜底；禁静默留孤儿）'
      }
      warnings.push('f34 guardian pidfile 不可核实 → 停止入口 BLOCKED（fail-safe 不杀）')
    }
  }

  return { surfaces, startDev, warnings }
}


// ---------------------------------------------------------------------------
// f48 W4.1（B1/B2 收尾）：主窗口 X 关闭 → eureka 统一确认路由（纯逻辑，可夹具复算）
// ---------------------------------------------------------------------------

export interface EurekaWindowCloseRoutingDeps {
  isEurekaMode: () => boolean
  isQuitting: () => boolean
  /** 统一三选项确认（隐藏 / 彻底退出 / 取消）。 */
  confirm: () => Promise<EurekaExitChoice>
  /** 选「隐藏到托盘」→ 收敛全部已登记窗口（不杀进程）。 */
  hideAll: () => void | Promise<void>
  /** 选「彻底退出 Eureka」→ 触发退出编排。 */
  requestQuit: () => void | Promise<void>
}

export interface EurekaWindowCloseRouting {
  /** true = 本次 close 由 eureka 路径接管（调用方须 `event.preventDefault()`）。 */
  intercepted: boolean
  /** 确认 → 动作 的异步完成（`intercepted=false` 时为 null）。 */
  settled: Promise<EurekaExitChoice> | null
}

/**
 * eureka 模式 X 关闭路由：
 * - 非 eureka / 已退出中 → 不接管（返回 `intercepted=false`，走既有 chatbox 路径）。
 * - eureka 且非退出中 → 接管；**先弹统一确认**，`hide` → hideAll、`quit` → requestQuit、`cancel` → 无动作。
 * **红线**：绝不在未确认时静默 hide（隐藏必须经人类在三选项里选择）。
 */
export function routeEurekaWindowClose(deps: EurekaWindowCloseRoutingDeps): EurekaWindowCloseRouting {
  if (!deps.isEurekaMode() || deps.isQuitting()) {
    return { intercepted: false, settled: null }
  }
  const settled = (async (): Promise<EurekaExitChoice> => {
    const choice = await deps.confirm()
    if (choice === 'hide') {
      await deps.hideAll()
    } else if (choice === 'quit') {
      await deps.requestQuit()
    }
    return choice
  })()
  return { intercepted: true, settled }
}

export interface SpawnExitRunnerOptions {
  resolveCommand?: (target: ExitTarget) => { command: string; args: string[] }
  timeoutMs?: number
  cwd?: string
  projectRoot?: string
  env?: NodeJS.ProcessEnv
  spawnImpl?: typeof spawn
}

const DEFAULT_EXIT_TIMEOUT_MS = 15000

/**
 * 缺省入口解析：`.py` 入口以 Python 解释器执行（项目根补全裸文件名）；
 * 其余入口按精确命令名执行（如 standalone）。**不做任何按名 kill**。
 */
export function resolveExitCommand(
  target: Pick<ExitTarget, 'entry' | 'args'>,
  projectRoot?: string
): { command: string; args: string[] } {
  const entry = target.entry
  if (entry.toLowerCase().endsWith('.py')) {
    const hasSeparator = entry.includes('/') || entry.includes('\\')
    const file = hasSeparator || !projectRoot ? entry : path.join(projectRoot, entry)
    const interpreter = process.env.EUREKA_PYTHON || (process.platform === 'win32' ? 'python' : 'python3')
    return { command: interpreter, args: [file, ...(target.args ?? [])] }
  }
  return { command: entry, args: [...(target.args ?? [])] }
}

/**
 * 生产 runner：`child_process.spawn`，`shell:false` / `windowsHide:true` / detached；
 * entry/args 全部来自 `ExitPlan`（精确入口，绝不按名 kill）。超时只 kill 精确子 PID。
 */
export function createSpawnExitRunner(options: SpawnExitRunnerOptions = {}) {
  const timeoutMs =
    typeof options.timeoutMs === 'number' && options.timeoutMs > 0 ? options.timeoutMs : DEFAULT_EXIT_TIMEOUT_MS
  const resolver = options.resolveCommand ?? ((target: ExitTarget) => resolveExitCommand(target, options.projectRoot))
  const spawnImpl = options.spawnImpl ?? spawn

  return async (target: ExitTarget): Promise<TargetRunResult> => {
    const resolved = resolver(target)
    return await new Promise<TargetRunResult>((resolve) => {
      let settled = false
      let timer: ReturnType<typeof setTimeout> | null = null
      const finish = (result: TargetRunResult): void => {
        if (settled) return
        settled = true
        if (timer !== null) clearTimeout(timer)
        resolve(result)
      }
      let child: ReturnType<typeof spawn>
      try {
        child = spawnImpl(resolved.command, resolved.args, {
          shell: false,
          windowsHide: true,
          detached: true,
          stdio: 'ignore',
          cwd: options.cwd,
          env: options.env ?? process.env
        })
      } catch (error) {
        finish({ ok: false, detail: `spawn failed: ${errorMessage(error)}` })
        return
      }
      timer = setTimeout(() => {
        try {
          child.kill()
        } catch {
          /* 子进程已退出 */
        }
        finish({ ok: false, detail: `timeout ${timeoutMs}ms` })
      }, timeoutMs)
      child.once('error', (error) => finish({ ok: false, detail: `child error: ${errorMessage(error)}` }))
      child.once('exit', (code) => finish({ ok: code === 0, exitCode: code }))
      try {
        child.unref()
      } catch {
        /* unref 失败不影响结果 */
      }
    })
  }
}

// ---------------------------------------------------------------------------
// H1：打包态托管 JS 资源关闭（bridge / runtimeManager providers / aux / localModel / TUI）
// ---------------------------------------------------------------------------

export interface ManagedRuntimeCleanupDeps {
  bridgeStop: () => void
  runtimeShutdown: () => void | Promise<void>
  auxDispose: () => void
  localModelStop: () => void | Promise<void>
  tuiKill: () => unknown
}

export interface ManagedRuntimeCleanupResult {
  ok: boolean
  errors: string[]
}

/**
 * 打包态退出：逐个 best-effort 精确关闭已管理 JS 资源（只杀各自 owned PID / 清状态，
 * 不调用 start_dev.py / 系统 python / 裸模块名，不按进程名泛杀）。任一失败记入 errors，
 * 其余步骤继续执行；全成功 ok=true。
 */
export async function shutdownManagedRuntimeResources(
  deps: ManagedRuntimeCleanupDeps
): Promise<ManagedRuntimeCleanupResult> {
  const errors: string[] = []
  const steps: Array<[string, () => unknown]> = [
    ['runtime', deps.runtimeShutdown],
    ['bridge', deps.bridgeStop],
    ['aux', deps.auxDispose],
    ['localModel', deps.localModelStop],
    ['tui', deps.tuiKill]
  ]
  for (const [name, action] of steps) {
    try {
      await action()
    } catch (error) {
      errors.push(`${name}: ${errorMessage(error)}`)
    }
  }
  return { ok: errors.length === 0, errors }
}

export type { ExitScope }
