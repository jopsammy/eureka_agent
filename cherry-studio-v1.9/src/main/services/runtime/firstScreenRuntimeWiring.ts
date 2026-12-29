/**
 * firstScreenRuntimeWiring.ts — 首屏 ready / timeout 的 runtime provider 注入与 prewarm 编排（H4）
 *
 * 修复点：
 * - EUREKA_PREWARM=0 或首屏 timeout-fallback 时也必须 `setProviders`（否则 engage 可能
 *   `provider_not_implemented`）；provider 注入抽成可测函数；
 * - 只有 prewarm=true 且首屏 ready 才做后台 `ensureEurekaRuntime({trigger:'prewarm'})`；
 * - timeout 仅记录 WARN + 起 deferred services + 注入 provider，**不伪造** chatbox_ready /
 *   window_visible。
 */
import path from 'node:path'

import { isPrewarmFirstScreenReady } from './firstScreenGate'
import {
  createActivationRuntimeProvider,
  createGovernanceRuntimeProvider,
  detectBundledRuntime,
  resolveAllowColdStart,
  resolveRuntimeFlags,
  type EnsureEurekaRuntimeOptions,
  type RuntimeFlags,
  type RuntimeHandle,
  type RuntimeIdentity,
  type RuntimeProviders,
  type RuntimeStepProvider
} from '../EurekaRuntimeManager'
import { createKernelRuntimeProvider } from '../KernelRuntimeProvider'
import { createBridgeRuntimeProvider } from '../BridgeRuntimeProvider'

export type ProviderWiringReason = 'chatbox-ready' | 'timeout-fallback'

export interface EurekaProviderWiringDeps {
  env?: Record<string, string | undefined>
  isPackaged: boolean
  getProjectRoot: () => string
  runtimeManager: { setProviders(providers: Partial<RuntimeProviders>): void }
  deferredServiceProvider: (
    id: string,
    inspect: () => Promise<{
      status: 'ok' | 'skipped' | 'degraded' | 'failed'
      detail?: string
      errorCode?: string
    }>
  ) => RuntimeStepProvider
  apiServerRunning: () => boolean
  agentsTotal: () => Promise<number>
  probe: {
    probeGovernanceHandshake: (opts?: { signal?: AbortSignal }) => Promise<{ ok: boolean; detail?: string }>
    probeFirstPrompt: (opts?: { signal?: AbortSignal }) => Promise<{ accepted: boolean; detail?: string }>
  }
  ensureEurekaAux: (trigger: string) => void
  resolveEurekaAgentForActivation: () => Promise<{ agentId?: string; detail?: string }>
  runDeferredRuntimeServices: (reason: string) => Promise<void>
  exists: (filePath: string) => boolean
  logger: { info: (message: string, meta?: unknown) => void; warn: (message: string, meta?: unknown) => void }
  flags?: RuntimeFlags
  platform?: NodeJS.Platform
}

export interface EurekaProviderWiringResult {
  installed: boolean
  injected: string[]
}

/**
 * 构造并注入 runtime providers（api/models/agent/activation/governance + 按需 kernel/bridge）。
 * 任何分支（首屏 ready / timeout / prewarm 开关）都调用本函数；失败返回 installed=false（不假绿）。
 */
export function installEurekaRuntimeProviders(deps: EurekaProviderWiringDeps): EurekaProviderWiringResult {
  const env = deps.env ?? process.env
  const flags = deps.flags ?? resolveRuntimeFlags(env)
  try {
    const injections: Partial<RuntimeProviders> = {
      api: deps.deferredServiceProvider('api', async () =>
        deps.apiServerRunning()
          ? { status: 'ok', detail: 'api server running' }
          : { status: 'skipped', detail: 'api server not running (disabled/absent)' }
      ),
      models: deps.deferredServiceProvider('models', async () => ({
        status: 'ok',
        detail: 'models/provider config resolved by deferred bootstrap'
      })),
      agent: deps.deferredServiceProvider('agent', async () => {
        const total = await deps.agentsTotal()
        return total > 0
          ? { status: 'ok', detail: `agents=${total}` }
          : { status: 'degraded', errorCode: 'no_agents', detail: 'no agents after bootstrap' }
      })
    }

    injections.activation = createActivationRuntimeProvider({
      awaitReady: () => deps.runDeferredRuntimeServices('engage-activation'),
      resolveAgent: deps.resolveEurekaAgentForActivation
    })
    injections.governance = createGovernanceRuntimeProvider({
      handshake: (signal) => deps.probe.probeGovernanceHandshake({ signal }),
      firstPrompt: async (signal) => {
        const result = await deps.probe.probeFirstPrompt({ signal })
        if (result.accepted) deps.ensureEurekaAux('engage')
        return result
      }
    })

    // §12 回退：显式 =0 时不注入对应 on-demand provider（kernel/bridge 步骤保持 unavailable，
    // 预热带 blocked，不假绿）；`EUREKA_LAZY_RUNTIME=0` 为整体回退到一步全栈。
    const projectRoot = deps.getProjectRoot()
    const bundledRuntime = detectBundledRuntime(env, deps.exists, deps.platform ?? process.platform)
    const allowColdStart = () =>
      resolveAllowColdStart({ isPackaged: deps.isPackaged, bundledRuntimeAvailable: bundledRuntime.available })
    const runtimeRoot = (env.EUREKA_RUNTIME_ROOT ?? '').trim()
    const modulesRoot = runtimeRoot ? path.join(runtimeRoot, 'modules') : path.join(projectRoot, 'modules')
    if (deps.isPackaged && !bundledRuntime.available) {
      deps.logger.warn('[f43] bundled runtime unavailable in packaged mode; cold start disabled', {
        detail: bundledRuntime.detail,
        runtimeRoot
      })
    }
    if (flags.kernelOnDemand) {
      injections.kernel = createKernelRuntimeProvider({
        projectRoot,
        modulesRoot,
        isPackaged: () => deps.isPackaged,
        allowColdStart
      })
    }
    if (flags.bridgeOnDemand) {
      injections.bridge = createBridgeRuntimeProvider({
        isPackaged: () => deps.isPackaged,
        allowColdStart
      })
    }
    deps.runtimeManager.setProviders(injections)
    return { installed: true, injected: Object.keys(injections) }
  } catch (error) {
    deps.logger.warn('[f43] provider wiring failed', {
      error: error instanceof Error ? error.message : String(error)
    })
    return { installed: false, injected: [] }
  }
}

export interface FirstScreenSnapshotLike {
  ready?: boolean
  reason?: string
  hasInput?: boolean
}

export interface FirstScreenWindowLike {
  isDestroyed?: () => boolean
  show?: () => void
  focus?: () => void
  webContents: {
    executeJavaScript: (code: string) => Promise<FirstScreenSnapshotLike | null>
  }
}

export interface FirstScreenRuntimeManagerLike {
  setProviders(providers: Partial<RuntimeProviders>): void
  ensureEurekaRuntime(opts: EnsureEurekaRuntimeOptions): Promise<RuntimeHandle>
  identity(): RuntimeIdentity
  recordChatboxReady(input?: { tsRenderer?: string; elapsedMs?: number }): void
  recordWindowVisible(input?: { detail?: string }): void
}

export interface FirstScreenWatcherDeps {
  isPackaged: boolean
  flags: RuntimeFlags
  runtimeManager: FirstScreenRuntimeManagerLike
  window: FirstScreenWindowLike | null
  /** 注入 providers（无论 ready/timeout/prewarm 开关都必须调用）。 */
  wireProviders: (reason: ProviderWiringReason) => void
  runDeferredRuntimeServices: (reason: string) => void
  logger: {
    info: (message: string, meta?: unknown) => void
    warn: (message: string, meta?: unknown) => void
  }
  onPrewarmSettled?: (handle: RuntimeHandle) => void
  /**
   * prewarm settled 后补一次 aux（HSG 星轨 / 崔判官 CUI）ensure。
   * 打包态 `EUREKA_LAZY_RUNTIME=1` 时 index.ts 的「桥就绪 → ensureEurekaAux('packaged-bridge')」分支不走，
   * aux 只会在 engage 探针通过后被拉起 ⇒ 未 engage（只聊天/不点 engage）时 HSG 永不 spawn，
   * 星轨页显示「星轨页未启动：请运行 serve.py」。prewarm 把桥带起来后即补一次 best-effort ensure
   * （服务内部 isMadokaEnabled 门控；chatbox 目标由 index.ts 门控跳过，不拉 CUI）。
   */
  ensureEurekaAux?: (trigger: string) => void
  pollMs?: number
  timeoutMs?: number
  now?: () => number
  setIntervalFn?: (callback: () => void, ms: number) => unknown
  clearIntervalFn?: (handle: unknown) => void
}

export const FIRST_SCREEN_POLL_MS = 250
export const FIRST_SCREEN_TIMEOUT_MS = 60_000
export const FIRST_SCREEN_SNAPSHOT_SCRIPT =
  "(()=>{const s=window.__EUREKA_FIRST_SCREEN__;return s?{ready:!!s.ready,reason:String(s.reason||''),hasInput:!!s.hasInput}:null})()"

/**
 * 观察 renderer 自己发布的 strict 首屏门（同一 `window.__EUREKA_FIRST_SCREEN__`）：
 * - 命中 → recordChatboxReady + show/focus + recordWindowVisible + 永远 wireProviders；
 *   仅 flags.prewarm=true 才后台 prewarm ensureEurekaRuntime；
 * - 60s 超时 → WARN + deferred services + wireProviders（不伪造 chatbox_ready/window_visible）。
 */
export function startFirstScreenWatcher(deps: FirstScreenWatcherDeps): { stop: () => void } {
  const pollMs = deps.pollMs ?? FIRST_SCREEN_POLL_MS
  const timeoutMs = deps.timeoutMs ?? FIRST_SCREEN_TIMEOUT_MS
  const now = deps.now ?? (() => Date.now())
  const setIntervalFn = deps.setIntervalFn ?? ((cb: () => void, ms: number) => setInterval(cb, ms))
  const clearIntervalFn = deps.clearIntervalFn ?? ((handle: unknown) => clearInterval(handle as NodeJS.Timeout))
  const armedAt = now()
  let done = false
  let timer: unknown = null

  const stop = (): void => {
    if (timer !== null) {
      clearIntervalFn(timer)
      timer = null
    }
  }

  const onReady = (snap: FirstScreenSnapshotLike): void => {
    if (done) return
    done = true
    stop()
    deps.logger.info('[f43] chatbox_ready observed (renderer strict first-screen gate)', { reason: snap.reason })
    deps.runDeferredRuntimeServices('chatbox-ready')
    try {
      deps.runtimeManager.recordChatboxReady({ elapsedMs: Math.round(now() - armedAt) })
    } catch (error) {
      deps.logger.warn('[f43] recordChatboxReady failed', { error })
    }
    // f43 无缝交接：chatbox_ready 后立即真实显示并聚焦主窗口，再发 window_visible 事件。
    // 放在 prewarm 开关判定之前（prewarm 关闭时也要发）。
    const win = deps.window
    if (win && !win.isDestroyed?.()) {
      try {
        win.show?.()
        win.focus?.()
      } catch (error) {
        deps.logger.warn('[f43] window show/focus failed', { error })
      }
    }
    try {
      deps.runtimeManager.recordWindowVisible({ detail: '主窗口已显示并聚焦（chatbox_ready 后）' })
    } catch (error) {
      deps.logger.warn('[f43] recordWindowVisible failed', { error })
    }
    // H4：无论 EUREKA_PREWARM 开关，provider 都必须注入（防 engage provider_not_implemented）。
    deps.wireProviders('chatbox-ready')
    if (!deps.flags.prewarm) {
      deps.logger.info('[f43] EUREKA_PREWARM=0 → skip background prewarm (providers still installed)')
      return
    }
    let identity: RuntimeIdentity
    try {
      identity = deps.runtimeManager.identity()
    } catch (error) {
      deps.logger.warn('[f43] prewarm identity failed', { error })
      return
    }
    void deps.runtimeManager
      .ensureEurekaRuntime({
        trigger: 'prewarm',
        requestId: `prewarm-${now()}`,
        appInstanceId: identity.appInstanceId,
        configFingerprint: identity.configFingerprint,
        priority: 'background',
        deadlineMs: 60000,
        allowColdStart: true
      })
      .then((handle) => {
        deps.logger.info('[f43] prewarm settled', {
          state: handle.state,
          operationId: handle.operationId,
          error: handle.error?.code
        })
        // 各自包 try/catch：同步抛错不得让外层 .catch 记成「prewarm failed」（prewarm 实际成功）。
        try {
          deps.onPrewarmSettled?.(handle)
        } catch (error) {
          deps.logger.warn('[f43] prewarm onPrewarmSettled hook failed', { error })
        }
        // lazy 打包路径：prewarm settled 后补一次 aux ensure，否则未 engage 时 HSG（星轨）永不启动。
        // 2026-12-29 评审收紧：不再只看 state 白名单 —— prewarm 的 `blocked` 可来自 kernel 单边
        // 硬阻断 / 资源门 / 外部共享桥已活（Promise.allSettled 归并），此时 bridge 步骤可能已
        // `ok`；`failed` 也可能留桥存活。改为看 `steps.bridge.status === 'ok'`；若 steps 缺失
        // （测试 mock / 旧形状）则回退到 state 白名单。是否真的起 aux 由服务内 madoka 门控 +
        // `/api/summary` 探活 fail-closed 决定。
        const bridgeStep = (handle as { steps?: Record<string, { status?: string } | undefined> }).steps?.bridge
        const bridgeOk =
          bridgeStep !== undefined
            ? bridgeStep.status === 'ok'
            : handle.state === 'prewarmed' || handle.state === 'degraded' || handle.state === 'ready'
        if (bridgeOk) {
          try {
            deps.ensureEurekaAux?.('prewarm-settled')
          } catch (error) {
            deps.logger.warn('[f43] prewarm ensureEurekaAux hook failed', { error })
          }
        }
      })
      .catch((error) => deps.logger.warn('[f43] prewarm failed', { error }))
  }

  const tick = (): void => {
    if (done) {
      stop()
      return
    }
    if (now() - armedAt > timeoutMs) {
      stop()
      done = true
      deps.logger.warn(
        '[f43] chatbox first-screen not observed in 60s; starting deferred services + providers without prewarm (no fake chatbox_ready)'
      )
      deps.runDeferredRuntimeServices('timeout-fallback')
      // H4：timeout 也要注入 providers（仍不伪造 chatbox_ready / window_visible）。
      deps.wireProviders('timeout-fallback')
      return
    }
    const win = deps.window
    if (!win) return
    void win.webContents
      .executeJavaScript(FIRST_SCREEN_SNAPSHOT_SCRIPT)
      .then((snap) => {
        if (isPrewarmFirstScreenReady(snap, { isPackaged: deps.isPackaged })) {
          onReady(snap!)
        }
      })
      .catch(() => {
        /* page loading/reload → next tick retries; never fake ready */
      })
  }

  timer = setIntervalFn(tick, pollMs)
  return { stop }
}
