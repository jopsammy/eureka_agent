/**
 * useEurekaProjectInit — W6-C（f29 追加波）工程仓检测/初始化 Renderer 接线。
 *
 * 解析工程根：`activeSession.accessible_paths[0]` → 缺省回落 `window.api.eurekaProject.defaultRoot()`。
 * 触发时机（由控制器 updateContext 表达）：
 *   ① eureka 从 off→on（含持久 ON 首挂载）；
 *   ② eureka 已启用时当前工程根变化（切仓）。
 * 两时机都 probe。行为语义/时序/状态机全部在 `eurekaProjectInitCore.ts`（纯逻辑，便于 jsdom 单测）；
 * 本文件只做 React 接线（读会话根 + 把控制器快照映射为 hook 返回值）。
 *
 * 契约来源：W6-B 冻结的 `window.api.eurekaProject`（probe/init/getDecision/setDecision/
 * clearDecision/defaultRoot），渲染层按契约调用、不等待 W6-B 落地（缺失时按不可判定处理）。
 */
import { useCallback, useEffect, useMemo, useState } from 'react'

import type {
  EurekaInitPerformancePhase,
  EurekaProjectApi,
  EurekaProjectDecision,
  EurekaProjectInitOutcome,
  EurekaProjectInitSnapshot,
  EurekaProjectInitState,
  EurekaProjectInitStep,
  EurekaProjectProbe
} from './eurekaProjectInitCore'
import {
  createEurekaProjectInitController,
  getWindowEurekaProjectApi,
  resolveProjectRootFromSession
} from './eurekaProjectInitCore'
import { useActiveSession } from './useActiveSession'

export type {
  EurekaInitPerformancePhase,
  EurekaInitTimings,
  EurekaProjectApi,
  EurekaProjectDecision,
  EurekaProjectDecisionValue,
  EurekaProjectInitFilesCount,
  EurekaProjectInitOutcome,
  EurekaProjectInitProgressEvent,
  EurekaProjectInitSnapshot,
  EurekaProjectInitState,
  EurekaProjectInitStep,
  EurekaProjectPairKey,
  EurekaProjectProbe,
  EurekaProjectProbePairs
} from './eurekaProjectInitCore'
export {
  computeRevealedStepCount,
  decideInitPrompt,
  EUREKA_INIT_TIMINGS,
  EUREKA_PROJECT_PAIR_KEYS,
  isProjectInitialized,
  normalizeRootKey,
  resolveProjectRootFromSession
} from './eurekaProjectInitCore'

export interface UseEurekaProjectInitOptions {
  /** eureka 是否启用（chatbox 模式下不探测、不弹窗）。 */
  enabled: boolean
  /** 测试注入；缺省读 window.api.eurekaProject。 */
  api?: EurekaProjectApi | null
}

export interface UseEurekaProjectInitReturn {
  state: EurekaProjectInitState
  performance: EurekaInitPerformancePhase
  root: string | null
  probeResult: EurekaProjectProbe | null
  initResult: EurekaProjectInitOutcome | null
  decision: EurekaProjectDecision
  open: boolean
  error: string | null
  /** 已揭示的真实步骤切片（按空间序）。 */
  initSteps: EurekaProjectInitStep[]
  initElapsedMs: number | null
  initSkipped: boolean
  forceInit: () => Promise<void>
  approveInit: () => Promise<void>
  declineInit: (options: { remember: boolean }) => Promise<void>
  skipReveal: () => void
  close: () => void
}

const INITIAL_SNAPSHOT: EurekaProjectInitSnapshot = {
  state: 'idle',
  performance: 'idle',
  root: null,
  probeResult: null,
  initResult: null,
  decision: null,
  open: false,
  error: null,
  enabled: false,
  initSteps: [],
  revealedStepCount: 0,
  initElapsedMs: null,
  initSkipped: false
}

export function useEurekaProjectInit(options: UseEurekaProjectInitOptions): UseEurekaProjectInitReturn {
  const { enabled } = options
  const session = useActiveSession()
  const sessionRoot = resolveProjectRootFromSession(session.session)

  const api = useMemo<EurekaProjectApi | null>(
    () => (options.api === undefined ? getWindowEurekaProjectApi() : options.api),
    [options.api]
  )

  const [snapshot, setSnapshot] = useState<EurekaProjectInitSnapshot>(INITIAL_SNAPSHOT)
  const [fallbackRoot, setFallbackRoot] = useState<string | null>(null)

  const controller = useMemo(
    () =>
      createEurekaProjectInitController({
        api,
        onChange: setSnapshot
      }),
    [api]
  )

  useEffect(() => () => controller.dispose(), [controller])

  // 解析缺省工程根（仅当会话无可访问路径时）。
  useEffect(() => {
    if (sessionRoot) {
      setFallbackRoot(null)
      return
    }
    if (!api) return
    let cancelled = false
    api
      .defaultRoot()
      .then((root) => {
        if (!cancelled) setFallbackRoot(root)
      })
      .catch(() => {
        if (!cancelled) setFallbackRoot(null)
      })
    return () => {
      cancelled = true
    }
  }, [sessionRoot, api])

  const resolvedRoot = sessionRoot ?? fallbackRoot

  // 触发时机：enabled off→on（含首挂载）/ 启用态下 root 变化。
  useEffect(() => {
    void controller.updateContext({ enabled, root: resolvedRoot })
  }, [controller, enabled, resolvedRoot])

  const approveInit = useCallback(() => controller.approveInit(), [controller])
  const declineInit = useCallback((opts: { remember: boolean }) => controller.declineInit(opts), [controller])
  const forceInit = useCallback(() => controller.forceInit(), [controller])
  const skipReveal = useCallback(() => controller.skipReveal(), [controller])
  const close = useCallback(() => controller.close(), [controller])

  return {
    state: snapshot.state,
    performance: snapshot.performance,
    root: snapshot.root ?? resolvedRoot,
    probeResult: snapshot.probeResult,
    initResult: snapshot.initResult,
    decision: snapshot.decision,
    open: snapshot.open,
    error: snapshot.error,
    initSteps: snapshot.initSteps.slice(0, snapshot.revealedStepCount),
    initElapsedMs: snapshot.initElapsedMs,
    initSkipped: snapshot.initSkipped,
    forceInit,
    approveInit,
    declineInit,
    skipReveal,
    close
  }
}

export default useEurekaProjectInit
