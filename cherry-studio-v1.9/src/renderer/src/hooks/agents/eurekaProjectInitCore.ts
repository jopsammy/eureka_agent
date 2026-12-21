/**
 * eurekaProjectInitCore — W6-C（f29 追加波）工程仓检测/初始化的纯逻辑核心。
 *
 * 定位：把「何时探测 / 何时弹初始化 / 初始化演出时序 / 决策记忆」从 React 中剥离为
 * **框架无关的控制器**，便于 jsdom 纯逻辑单测（§4.8：jsdom project 不挂载 React 树，
 * 规避 React 19 双实例）。React 接线见 `useEurekaProjectInit.ts`。
 *
 * API 契约（W6-B 冻结，渲染层只按此调用，不等待 W6-B 落地）：
 *   window.api.eurekaProject.probe/init/getDecision/setDecision/clearDecision/defaultRoot
 *
 * 设计口径：
 * - 触发时机（由 updateContext 表示）：① enabled 从 false→true（含持久 ON 首挂载）；
 *   ② enabled 为 true 时 root 变化（切仓）。两者都探测。
 * - `degraded`（timeout/permission）一律按「不可判定」处理，**不得当缺失**，也**不弹**。
 * - 「初始化完成」判据 = 六对标物齐全且无 degraded（`isProjectInitialized`）；仅 `.eureka`
 *   空壳（如只有 sessions.index.db）仍视为缺失。
 * - `getDecision(root) === 'agent-only'` 时不再提醒（即使 .eureka 缺失）。
 * - forceInit 不因 .eureka 已存在而跳过（显式 force:true）。
 *
 * 机判衔接：组件侧锚点见 EurekaProjectInitDialog / EurekaProjectInitPerformance /
 * EurekaForceInitButton；本文件只导出可测逻辑与状态机。
 */

export const EUREKA_PROJECT_PAIR_KEYS = ['rules', 'skills', 'agents', 'specs', 'config', 'documents'] as const

export type EurekaProjectPairKey = (typeof EUREKA_PROJECT_PAIR_KEYS)[number]

export interface EurekaProjectProbePairs {
  rules: boolean
  skills: boolean
  agents: boolean
  specs: boolean
  config: boolean
  documents: boolean
}

export interface EurekaProjectProbeLegacy {
  trae: boolean
  opencode: boolean
}

export interface EurekaProjectProbe {
  root: string
  exists: boolean
  /** 主进程新契约字段（可选，兼容旧载荷/测试 mock）：六对标物齐全且无 degraded。 */
  initialized?: boolean
  pairs: EurekaProjectProbePairs
  legacy: EurekaProjectProbeLegacy
  degraded?: 'timeout' | 'permission'
  elapsedMs: number
}

export type EurekaProjectDecisionValue = 'agent-only' | 'initialized'
export type EurekaProjectDecision = EurekaProjectDecisionValue | null

export interface EurekaProjectInitFailedItem {
  path: string
  reason: string
}

export interface EurekaProjectInitFilesCount {
  created: number
  refreshed: number
  skipped: number
  failed: number
}

export interface EurekaProjectInitStep {
  step: EurekaProjectPairKey
  outcome: 'created' | 'present' | 'failed'
  durationMs: number
  elapsedMs: number
  files?: EurekaProjectInitFilesCount
  reason?: string
}

export interface EurekaProjectInitProgressEvent {
  root: string
  kind: 'step' | 'done'
  step?: EurekaProjectInitStep
  elapsedMs: number
}

export interface EurekaProjectInitOutcome {
  ok: boolean
  root: string
  created: string[]
  refreshed: string[]
  skipped: string[]
  failed: EurekaProjectInitFailedItem[]
  degraded?: string
  steps?: EurekaProjectInitStep[]
  elapsedMs?: number
}

/** 渲染层消费方契约（W6-B 实现）。测试以同形 mock 注入。 */
export interface EurekaProjectApi {
  probe(root: string): Promise<EurekaProjectProbe>
  init(root: string, options?: { force?: boolean }): Promise<EurekaProjectInitOutcome>
  getDecision(root: string): Promise<EurekaProjectDecision>
  setDecision(root: string, value: EurekaProjectDecisionValue): Promise<void>
  clearDecision(root: string): Promise<void>
  defaultRoot(): Promise<string>
  onInitProgress?(listener: (event: EurekaProjectInitProgressEvent) => void): () => void
}

export type EurekaProjectInitState =
  | 'idle'
  | 'probing'
  | 'ready'
  | 'missing'
  | 'initializing'
  | 'done'
  | 'error'
  | 'declined'

export type EurekaInitPerformancePhase = 'idle' | 'scanning' | 'lighting' | 'assembling' | 'done' | 'error'

export interface EurekaProjectInitSnapshot {
  /** 显式状态机（契约值）。 */
  state: EurekaProjectInitState
  /** 演出相位（与 state 正交；idle = 不显示演出）。 */
  performance: EurekaInitPerformancePhase
  /** 当前工程根（探测目标；未解析时为 null）。 */
  root: string | null
  probeResult: EurekaProjectProbe | null
  initResult: EurekaProjectInitOutcome | null
  decision: EurekaProjectDecision
  /** 初始化对话框是否打开（仅在 eureka 启用时可能为 true）。 */
  open: boolean
  error: string | null
  enabled: boolean
  /** 真实已落定步骤（按空间序）。 */
  initSteps: EurekaProjectInitStep[]
  /** 按逐项低保游标已揭示的步骤数。 */
  revealedStepCount: number
  /** 真实累计耗时（ms）；尚未落定为 null。 */
  initElapsedMs: number | null
  /** 用户是否已跳过演出（只缩短演出，不隐藏真相）。 */
  initSkipped: boolean
}

export type EurekaInitPromptAction = 'prompt' | 'noop' | 'degraded'

/**
 * 纯判据：工程仓是否已初始化（六对标物齐全且无 degraded）。fail-closed。
 * - probe 为 null 或存在 degraded → false。
 * - 若主进程显式给出 `initialized`（boolean）→ 取之。
 * - 否则按 `pairs` 六键全 true 回退推导（兼容未带 initialized 的旧载荷）。
 */
export function isProjectInitialized(probe: EurekaProjectProbe | null): boolean {
  if (!probe) return false
  if (probe.degraded) return false
  if (typeof probe.initialized === 'boolean') return probe.initialized
  return EUREKA_PROJECT_PAIR_KEYS.every((key) => probe.pairs?.[key] === true)
}

/**
 * 纯判据：探测结果 + 决策记忆 → 是否应弹初始化对话框。
 * - degraded 优先：不可判定，不弹（也不得视为缺失）。
 * - 六对标物齐全（已初始化）：不弹；仅 `.eureka` 空壳（如只有 sessions.index.db）仍视为缺失。
 * - 已记忆 agent-only：不弹。
 * - 其余「权威缺失」：弹。
 */
export function decideInitPrompt(probe: EurekaProjectProbe | null, decision: EurekaProjectDecision): EurekaInitPromptAction {
  if (!probe) return 'noop'
  if (probe.degraded) return 'degraded'
  if (isProjectInitialized(probe)) return 'noop'
  if (decision === 'agent-only') return 'noop'
  return 'prompt'
}

/** 从会话实体解析工程根（accessible_paths[0]）。纯函数，便于测试。 */
export function resolveProjectRootFromSession(session: { accessible_paths?: string[] } | null | undefined): string | null {
  const first = session?.accessible_paths?.[0]
  return typeof first === 'string' && first.length > 0 ? first : null
}

export interface EurekaInitTimings {
  stepBeatMs: number
  assemblyMs: number
  doneHoldMs: number
  errorHoldMs: number
}

/** 演出时序（真实步骤逐项低保节拍 + 收束/停留；不再有假相位时长）。 */
export const EUREKA_INIT_TIMINGS: Readonly<EurekaInitTimings> = Object.freeze({
  stepBeatMs: 180,
  assemblyMs: 220,
  doneHoldMs: 700,
  errorHoldMs: 1400
})

/**
 * 揭示游标（纯函数）：只揭示已落定步骤；真实过快时每步至少占一个 stepBeatMs 节拍
 * （max(真实完成, 低保节拍)）；真实慢时跟随真实落定数（不超过 settled）。
 */
export function computeRevealedStepCount(
  settledCount: number,
  firstSettledAtMs: number | null,
  nowMs: number,
  stepBeatMs: number,
  skipped: boolean
): number {
  const settled = Math.max(0, settledCount)
  if (skipped) return settled
  if (settled === 0 || firstSettledAtMs === null) return 0
  if (!(stepBeatMs > 0)) return settled
  const elapsed = Math.max(0, nowMs - firstSettledAtMs)
  return Math.min(settled, 1 + Math.floor(elapsed / stepBeatMs))
}

export interface EurekaProjectInitControllerOptions {
  api: EurekaProjectApi | null
  timings?: Partial<EurekaInitTimings>
  now?: () => number
  onChange?: (snapshot: EurekaProjectInitSnapshot) => void
  /** 非致命错误回调（决策写入失败 / 定时器清理等）。 */
  onError?: (error: unknown) => void
}

export interface EurekaProjectInitController {
  getSnapshot(): EurekaProjectInitSnapshot
  updateContext(next: { enabled: boolean; root: string | null }): Promise<void>
  approveInit(): Promise<void>
  declineInit(options: { remember: boolean }): Promise<void>
  forceInit(): Promise<void>
  skipReveal(): void
  close(): void
  dispose(): void
}

const emptySnapshot = (): EurekaProjectInitSnapshot => ({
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
})

const toMessage = (error: unknown): string => {
  if (error instanceof Error) return error.message
  return typeof error === 'string' ? error : 'unknown error'
}

/**
 * 事件 root 匹配归一化（与主进程 normalizeRootKey 对齐）：
 * 反斜杠→正斜杠、盘符大写、重复斜杠折叠、去尾斜杠（根 `/` 保留）。
 */
export function normalizeRootKey(root: string | null | undefined): string {
  if (typeof root !== 'string') return ''
  let normalized = root.replace(/\\/g, '/')
  normalized = normalized.replace(/^([a-zA-Z]):/, (_match, drive: string) => `${drive.toUpperCase()}:`)
  normalized = normalized.replace(/\/{2,}/g, '/')
  if (normalized.length > 1) normalized = normalized.replace(/\/+$/, '')
  return normalized
}

export function createEurekaProjectInitController(
  options: EurekaProjectInitControllerOptions
): EurekaProjectInitController {
  const timings: EurekaInitTimings = { ...EUREKA_INIT_TIMINGS, ...(options.timings ?? {}) }
  const now = options.now ?? (() => Date.now())
  const api = options.api

  let snapshot = emptySnapshot()
  let context: { enabled: boolean; root: string | null } | null = null
  let generation = 0
  let disposed = false
  const timers = new Set<ReturnType<typeof setTimeout>>()

  // 真实进度运行态
  let initSteps: EurekaProjectInitStep[] = []
  let firstSettledAtMs: number | null = null
  let latestElapsedMs: number | null = null
  let initResolved = false
  let initFailed = false
  let initError: string | null = null
  let unsubscribeProgress: (() => void) | null = null
  let beatTimer: ReturnType<typeof setTimeout> | null = null
  let assemblyTimer: ReturnType<typeof setTimeout> | null = null
  let doneTimer: ReturnType<typeof setTimeout> | null = null
  let errorTimer: ReturnType<typeof setTimeout> | null = null

  const emit = (): void => {
    options.onChange?.({ ...snapshot })
  }

  const patch = (next: Partial<EurekaProjectInitSnapshot>): void => {
    snapshot = { ...snapshot, ...next }
    emit()
  }

  const schedule = (ms: number, fn: () => void): ReturnType<typeof setTimeout> | null => {
    if (disposed) return null
    const id = setTimeout(() => {
      timers.delete(id)
      if (!disposed) fn()
    }, ms)
    timers.add(id)
    return id
  }

  const cancel = (id: ReturnType<typeof setTimeout> | null): void => {
    if (id === null) return
    clearTimeout(id)
    timers.delete(id)
  }

  const clearTimers = (): void => {
    for (const id of timers) clearTimeout(id)
    timers.clear()
    beatTimer = null
    assemblyTimer = null
    doneTimer = null
    errorTimer = null
  }

  const cleanupSubscription = (): void => {
    if (!unsubscribeProgress) return
    const off = unsubscribeProgress
    unsubscribeProgress = null
    try {
      off()
    } catch (error) {
      options.onError?.(error)
    }
  }

  const resetRunState = (): void => {
    cleanupSubscription()
    clearTimers()
    initSteps = []
    firstSettledAtMs = null
    latestElapsedMs = null
    initResolved = false
    initFailed = false
    initError = null
  }

  const resetIdle = (): void => {
    resetRunState()
    generation += 1
    patch({
      state: 'idle',
      performance: 'idle',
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
    })
  }

  const readDecision = async (root: string): Promise<EurekaProjectDecision> => {
    if (!api) return null
    try {
      return await api.getDecision(root)
    } catch (error) {
      options.onError?.(error)
      return null
    }
  }

  const runProbe = async (root: string): Promise<void> => {
    resetRunState()
    const gen = ++generation
    patch({
      state: 'probing',
      performance: 'idle',
      root,
      open: false,
      error: null,
      probeResult: null,
      initResult: null,
      initSteps: [],
      revealedStepCount: 0,
      initElapsedMs: null,
      initSkipped: false
    })

    if (!api) {
      patch({ state: 'error', error: 'eurekaProject API unavailable (undecidable)' })
      return
    }

    let probeResult: EurekaProjectProbe
    try {
      probeResult = await api.probe(root)
    } catch (error) {
      if (gen !== generation) return
      patch({ state: 'error', error: `probe failed: ${toMessage(error)}` })
      return
    }
    if (gen !== generation) return

    const decision = await readDecision(root)
    if (gen !== generation) return

    const action = decideInitPrompt(probeResult, decision)
    if (action === 'degraded') {
      patch({
        probeResult,
        decision,
        state: 'error',
        open: false,
        error: `probe degraded: ${probeResult.degraded}`
      })
      return
    }
    if (action === 'prompt') {
      patch({ probeResult, decision, state: 'missing', open: true })
      return
    }
    patch({ probeResult, decision, state: 'ready', open: false })
  }

  const persistInitialized = (root: string): void => {
    if (!api) return
    void (async () => {
      try {
        await api.setDecision(root, 'initialized')
      } catch (error) {
        options.onError?.(error)
      }
    })()
  }

  const mergeSteps = (incoming: EurekaProjectInitStep[], markFirstSettled: boolean): void => {
    const byKey = new Map<EurekaProjectPairKey, EurekaProjectInitStep>()
    for (const existing of initSteps) byKey.set(existing.step, existing)
    for (const next of incoming) {
      if (!next || !EUREKA_PROJECT_PAIR_KEYS.includes(next.step)) continue
      byKey.set(next.step, next)
    }
    const ordered = EUREKA_PROJECT_PAIR_KEYS.map((key) => byKey.get(key)).filter(
      (item): item is EurekaProjectInitStep => Boolean(item)
    )
    const grew = ordered.length > initSteps.length
    initSteps = ordered
    if (markFirstSettled && firstSettledAtMs === null && ordered.length > 0 && grew) {
      firstSettledAtMs = now()
    }
  }

  const scheduleBeat = (gen: number, revealed: number, nowMs: number): void => {
    if (beatTimer !== null) return
    if (firstSettledAtMs === null) return
    if (initSteps.length <= revealed) return
    const nextAt = firstSettledAtMs + revealed * timings.stepBeatMs
    const delay = Math.max(1, nextAt - nowMs)
    beatTimer = schedule(delay, () => {
      beatTimer = null
      if (gen !== generation) return
      advanceReveal(gen)
    })
  }

  const enterDone = (gen: number): void => {
    if (disposed || gen !== generation) return
    if (!initResolved || initFailed) return
    if (snapshot.revealedStepCount < initSteps.length) return
    patch({
      state: 'done',
      performance: 'done',
      initSteps: [...initSteps],
      revealedStepCount: initSteps.length,
      initElapsedMs: latestElapsedMs,
      open: false
    })
    if (doneTimer === null) {
      doneTimer = schedule(timings.doneHoldMs, () => {
        doneTimer = null
        if (gen !== generation) return
        patch({ state: 'ready', performance: 'idle', open: false, initSkipped: false })
      })
    }
  }

  const advanceReveal = (gen: number): void => {
    if (disposed || gen !== generation) return
    const settled = initSteps.length
    const nowMs = now()
    const revealed = Math.min(
      settled,
      computeRevealedStepCount(
        settled,
        firstSettledAtMs,
        nowMs,
        timings.stepBeatMs,
        snapshot.initSkipped
      )
    )
    const basePatch = (): Partial<EurekaProjectInitSnapshot> => ({
      initSteps: [...initSteps],
      revealedStepCount: revealed,
      initElapsedMs: latestElapsedMs
    })

    if (initFailed) {
      cancel(beatTimer)
      beatTimer = null
      cancel(assemblyTimer)
      assemblyTimer = null
      cancel(doneTimer)
      doneTimer = null
      patch({
        ...basePatch(),
        revealedStepCount: settled,
        state: 'error',
        performance: 'error',
        error: initError ?? snapshot.error ?? 'init failed',
        open: false
      })
      if (errorTimer === null) {
        errorTimer = schedule(timings.errorHoldMs, () => {
          errorTimer = null
          if (gen !== generation) return
          const canRetry =
            snapshot.decision !== 'agent-only' && !isProjectInitialized(snapshot.probeResult)
          patch({
            state: canRetry ? 'missing' : 'ready',
            performance: 'idle',
            open: canRetry,
            initSkipped: false
          })
        })
      }
      return
    }

    const phase = snapshot.performance
    const lateSteps = (phase === 'assembling' || phase === 'done') && settled > snapshot.initSteps.length
    if ((phase === 'assembling' || phase === 'done') && (revealed < settled || lateSteps)) {
      cancel(assemblyTimer)
      assemblyTimer = null
      cancel(doneTimer)
      doneTimer = null
      if (lateSteps) {
        patch({
          ...basePatch(),
          state: 'initializing',
          performance: revealed === 0 ? 'scanning' : 'lighting',
          open: false
        })
      }
    }

    if (!initResolved) {
      patch({
        ...basePatch(),
        state: 'initializing',
        performance: revealed === 0 ? 'scanning' : 'lighting',
        open: false
      })
      if (revealed < settled) scheduleBeat(gen, revealed, nowMs)
      return
    }

    if (revealed < settled) {
      patch({
        ...basePatch(),
        state: 'initializing',
        performance: 'lighting',
        open: false
      })
      scheduleBeat(gen, revealed, nowMs)
      return
    }

    cancel(beatTimer)
    beatTimer = null

    if (snapshot.performance === 'done' || snapshot.state === 'done') {
      if (doneTimer === null && snapshot.state === 'done') {
        doneTimer = schedule(timings.doneHoldMs, () => {
          doneTimer = null
          if (gen !== generation) return
          patch({ state: 'ready', performance: 'idle', open: false, initSkipped: false })
        })
      }
      return
    }

    if (snapshot.performance === 'assembling' && assemblyTimer !== null) {
      return
    }

    patch({
      ...basePatch(),
      state: 'initializing',
      performance: 'assembling',
      open: false
    })
    if (snapshot.initSkipped) {
      enterDone(gen)
      return
    }
    if (assemblyTimer === null) {
      assemblyTimer = schedule(timings.assemblyMs, () => {
        assemblyTimer = null
        if (gen !== generation) return
        const settledNow = initSteps.length
        const revealedNow = Math.min(
          settledNow,
          computeRevealedStepCount(
            settledNow,
            firstSettledAtMs,
            now(),
            timings.stepBeatMs,
            snapshot.initSkipped
          )
        )
        if (revealedNow < settledNow) {
          advanceReveal(gen)
          return
        }
        enterDone(gen)
      })
    }
  }

  const subscribeProgress = (root: string, gen: number): (() => void) => {
    if (!api || typeof api.onInitProgress !== 'function') return () => undefined
    try {
      const off = api.onInitProgress((event) => {
        if (disposed || gen !== generation) return
        if (!event || typeof event !== 'object') return
        if (normalizeRootKey(event.root) !== normalizeRootKey(root)) return
        if (typeof event.elapsedMs === 'number' && Number.isFinite(event.elapsedMs)) {
          const value = Math.max(0, event.elapsedMs)
          latestElapsedMs = latestElapsedMs === null ? value : Math.max(latestElapsedMs, value)
        }
        if (
          event.kind === 'step' &&
          event.step &&
          EUREKA_PROJECT_PAIR_KEYS.includes(event.step.step)
        ) {
          mergeSteps([event.step], true)
        }
        advanceReveal(gen)
      })
      if (typeof off !== 'function') return () => undefined
      unsubscribeProgress = off
      return () => {
        if (unsubscribeProgress === off) unsubscribeProgress = null
        try {
          off()
        } catch (error) {
          options.onError?.(error)
        }
      }
    } catch (error) {
      options.onError?.(error)
      return () => undefined
    }
  }

  const runInit = async (root: string, force: boolean): Promise<void> => {
    if (!api) {
      patch({ state: 'error', error: 'eurekaProject API unavailable (undecidable)' })
      return
    }
    const gen = ++generation
    resetRunState()
    patch({
      state: 'initializing',
      performance: 'scanning',
      open: false,
      initResult: null,
      error: null,
      initSteps: [],
      revealedStepCount: 0,
      initElapsedMs: null,
      initSkipped: false
    })
    const offProgress = subscribeProgress(root, gen)

    let outcome: EurekaProjectInitOutcome
    try {
      outcome = await api.init(root, { force })
    } catch (error) {
      offProgress()
      if (gen !== generation) return
      initResolved = true
      initFailed = true
      initError = toMessage(error)
      advanceReveal(gen)
      return
    }
    offProgress()
    if (gen !== generation) return
    if (!outcome || typeof outcome !== 'object') {
      initResolved = true
      initFailed = true
      initError = 'init failed'
      advanceReveal(gen)
      return
    }

    if (Array.isArray(outcome.steps)) {
      const incoming = outcome.steps.filter(
        (item): item is EurekaProjectInitStep =>
          Boolean(item) && EUREKA_PROJECT_PAIR_KEYS.includes(item.step)
      )
      if (firstSettledAtMs === null) {
        mergeSteps(incoming, true)
      } else {
        mergeSteps(incoming, false)
      }
    }

    const computedElapsed =
      typeof outcome.elapsedMs === 'number' && Number.isFinite(outcome.elapsedMs)
        ? Math.max(0, outcome.elapsedMs)
        : initSteps.length > 0
          ? Math.max(
              0,
              ...initSteps.map((item) =>
                typeof item.elapsedMs === 'number' && Number.isFinite(item.elapsedMs)
                  ? item.elapsedMs
                  : 0
              )
            )
          : null
    if (computedElapsed !== null) latestElapsedMs = computedElapsed
    initResolved = true

    if (outcome.ok !== true) {
      initFailed = true
      const failedStep = initSteps.find((item) => item.outcome === 'failed')
      initError =
        (typeof outcome.degraded === 'string' && outcome.degraded) ||
        failedStep?.reason ||
        'init failed'
      patch({ initResult: outcome })
      advanceReveal(gen)
      return
    }

    patch({ initResult: outcome, error: null })
    persistInitialized(root)
    advanceReveal(gen)
  }

  const controller: EurekaProjectInitController = {
    getSnapshot: () => ({ ...snapshot }),

    async updateContext(next) {
      const previous = context
      context = { enabled: next.enabled, root: next.root }
      snapshot = { ...snapshot, enabled: next.enabled }
      emit()

      if (!next.enabled) {
        if (previous?.enabled) resetIdle()
        return
      }
      if (!next.root) return

      const turnedOn = previous?.enabled !== true
      const rootChanged = previous?.root !== next.root
      if (!turnedOn && !rootChanged) return

      await runProbe(next.root)
    },

    async approveInit() {
      if (snapshot.state === 'initializing') return
      const root = snapshot.root
      if (!root) return
      if (snapshot.probeResult?.degraded) return
      if (isProjectInitialized(snapshot.probeResult)) return
      await runInit(root, false)
    },

    async declineInit({ remember }) {
      const root = snapshot.root
      if (remember && root && api) {
        try {
          await api.setDecision(root, 'agent-only')
        } catch (error) {
          options.onError?.(error)
        }
      }
      generation += 1
      patch({ state: 'declined', performance: 'idle', open: false })
    },

    async forceInit() {
      let root = snapshot.root
      if (!root && api) {
        try {
          root = await api.defaultRoot()
        } catch (error) {
          options.onError?.(error)
          return
        }
        if (!root) return
        patch({ root })
      }
      if (!root) return
      await runInit(root, true)
    },

    skipReveal() {
      if (disposed) return
      if (snapshot.state !== 'initializing' && snapshot.state !== 'done') return
      const gen = generation
      cancel(beatTimer)
      beatTimer = null
      if (snapshot.state === 'done' || snapshot.performance === 'done') {
        cancel(assemblyTimer)
        assemblyTimer = null
        cancel(doneTimer)
        doneTimer = null
        patch({
          initSkipped: false,
          initSteps: [...initSteps],
          revealedStepCount: initSteps.length,
          state: 'ready',
          performance: 'idle',
          open: false
        })
        return
      }
      patch({
        initSkipped: true,
        initSteps: [...initSteps],
        revealedStepCount: initSteps.length,
        initElapsedMs: latestElapsedMs
      })
      if (initResolved) {
        cancel(assemblyTimer)
        assemblyTimer = null
      }
      advanceReveal(gen)
    },

    close() {
      if (snapshot.state === 'missing') {
        patch({ state: 'declined', open: false })
      } else {
        patch({ open: false })
      }
    },

    dispose() {
      disposed = true
      resetRunState()
      generation += 1
    }
  }

  return controller
}

interface EurekaWindowWithApi {
  api?: { eurekaProject?: EurekaProjectApi }
}

/**
 * 从 window.api 取 W6-B 的 eurekaProject 面。
 * W6-B 未落地（或非 Electron 环境）时返回 null——调用方必须按「不可判定」处理。
 */
export function getWindowEurekaProjectApi(): EurekaProjectApi | null {
  if (typeof window === 'undefined') return null
  const api = (window as unknown as EurekaWindowWithApi).api
  return api?.eurekaProject ?? null
}
