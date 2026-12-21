/**
 * R9 T2 · P-4（2026-10-27）：预委派 intent 帧的宿主旁听桥。
 *
 * 职责：
 * - 旁听父会话的 raw chunk（`window.api.agentSessionStream.onChunk`），**不** subscribe /
 *   unsubscribe——父会话订阅由 `AgentSessionMessages` 持有，本 hook 只读同一事件流；
 * - 把 `subagent-intent` / `subagent-start` / `subagent-intent-cancelled` 喂给 module12
 *   view 的 ghost 状态机（P-1），并维护 `kernelSessionId → cherrySessionId` 映射
 *   （ghost 的父锚点解析用；root 也经 intent 帧的 `parentSessionId` 入表）；
 * - rAF 推进 ghost 生命周期（reveal 150ms / 超时 3000ms / 淡出 120ms）；**无 ghost 即停**，
 *   不用 setInterval 长循环；卸载取消。
 *
 * 纪律：ghost 只进 overlay，不写 registry / SUBAGENT block / Dexie / terminalFacts。
 * 非法帧由 P-1 guard no-op（不抛、不建 ghost、不误删既有 ghost、不入映射）。
 */
import {
  createGhostState,
  ingestCancelled,
  ingestIntent,
  ingestStart,
  isIntentCancelledLike,
  isIntentFrameLike,
  isStartFrameLike,
  mountedGhosts,
  pendingIntentCount,
  tickGhosts,
  type IntentGhostState,
  type IntentGhostVM,
  type KernelToCherryIdMap
} from '@eureka/cluster-tree'
import { useEffect, useMemo, useRef, useState } from 'react'

export interface ClusterIntentBridgeState {
  state: IntentGhostState
  kernelToCherryId: ReadonlyMap<string, string>
}

export interface ClusterIntentBridgeResult {
  ghosts: IntentGhostVM[]
  pendingIntents: number
  kernelToCherryId: ReadonlyMap<string, string>
  /**
   * R9：本**会话**已出现真实进展帧（文本/推理/工具）。
   * @deprecated 会话级信号（跨回合不复位）；根相位请用 `lastProgressAt` 做回合内比较。
   */
  rootActivity: boolean
  /** R9：最近一次真实进展帧时间（ms，会话级时间戳；宿主按「≥本回合起点」判定回合内进展）。 */
  lastProgressAt: number | null
}

/** 诊断环（探针只读；产品不消费）：最多 50 条 FIFO，`Date.now()` 毫秒。 */
export const R9_INTENT_TIMINGS_KEY = '__R9_INTENT_TIMINGS__'
export const R9_INTENT_TIMINGS_MAX = 50

export interface IntentTimingRecord {
  intentKey: string
  parentKernelSessionId: string
  childKernelSessionId?: string
  /** 真实 cherry 子会话 id（start 帧携带；仅供配对/取证）。 */
  childSessionId?: string
  /** intent 到达时刻；start-only（无 intent 观测）时不写，避免伪造差值。 */
  intentAt?: number
  startAt?: number
  revealedAt?: number
  restored?: boolean
}

const readTimingRing = (): IntentTimingRecord[] => {
  const g = globalThis as unknown as Record<string, unknown>
  const raw = g[R9_INTENT_TIMINGS_KEY]
  return Array.isArray(raw) ? (raw as IntentTimingRecord[]) : []
}

const writeTimingRing = (next: IntentTimingRecord[]): void => {
  const g = globalThis as unknown as Record<string, unknown>
  g[R9_INTENT_TIMINGS_KEY] = next.slice(-R9_INTENT_TIMINGS_MAX)
}

/** 追加 / 合并一条 intent 时序（诊断用；有界 FIFO，不抛）。 */
export const recordIntentTiming = (
  patch: Partial<IntentTimingRecord> & { intentKey: string }
): void => {
  if (typeof patch.intentKey !== 'string' || patch.intentKey === '') return
  const ring = readTimingRing()
  const index = ring.findIndex((entry) => entry && entry.intentKey === patch.intentKey)
  if (index >= 0) {
    // 既有 intent 时间不被 start 帧的兜底值覆盖（诊断口径：intentAt 只写一次）。
    const { intentAt: _ignored, ...rest } = patch
    ring[index] = { ...ring[index], ...rest }
    writeTimingRing(ring)
    return
  }
  if (typeof patch.intentAt !== 'number') return
  writeTimingRing([
    ...ring,
    {
      intentKey: patch.intentKey,
      parentKernelSessionId: patch.parentKernelSessionId ?? '',
      childKernelSessionId: patch.childKernelSessionId,
      intentAt: patch.intentAt,
      startAt: patch.startAt,
      revealedAt: patch.revealedAt,
      restored: patch.restored
    }
  ])
}

/** 只读快照（探针 / 测试用；返回副本）。 */
export const readIntentTimings = (): IntentTimingRecord[] => readTimingRing().map((entry) => ({ ...entry }))

/** 清空诊断环（测试隔离）。 */
export const resetIntentTimings = (): void => {
  const g = globalThis as unknown as Record<string, unknown>
  g[R9_INTENT_TIMINGS_KEY] = []
}

const intentKeyOf = (raw: Record<string, unknown>): string | null => {
  if (typeof raw.intentKey === 'string' && raw.intentKey !== '') return raw.intentKey
  const parent = raw.parentKernelSessionId
  const child = raw.childKernelSessionId
  if (typeof parent === 'string' && child !== undefined && typeof child === 'string') return `${parent}:${child}`
  return null
}

const appendTiming = (record: IntentTimingRecord): void => {
  writeTimingRing([...readTimingRing(), record])
}

/**
 * 帧到达时记录时序（在事件回调里调用一次；不进 `applyClusterIntentChunk` 纯函数）。
 *
 * **P0 修正（G-T2b）**：真实 `subagent-start` 帧**不含** `intentKey` / `parentKernelSessionId`
 * （`EurekaAgentService` 仅发 `childSessionId/childKernelSessionId/parentSessionId/task[/restored]`），
 * 因此 start 侧必须按 `childKernelSessionId` 关联既有 intent 记录；关联不到时记 start-only
 * （不写 `intentAt`，避免伪造 intent→start 差值）。
 *
 * 且只在 guard 通过后记录（非法/缺字段帧不入环）。
 */
export const recordIntentFrameTiming = (raw: unknown, now: number): void => {
  if (raw === null || typeof raw !== 'object') return
  const frame = raw as Record<string, unknown>

  if (frame.type === 'subagent-intent') {
    if (!isIntentFrameLike(frame)) return
    const intentKey = intentKeyOf(frame)
    if (intentKey === null) return
    recordIntentTiming({
      intentKey,
      parentKernelSessionId: frame.parentKernelSessionId,
      childKernelSessionId: frame.childKernelSessionId,
      intentAt: now
    })
    // 多实例乱序残留修复（G-T2b r4 §2）：若已有同 child 的 start-only 记录，
    // 立刻把其 startAt/childSessionId 并进本条并删除冗余 ⇒ 不再依赖「后续 start」。
    const startOnly = readTimingRing().find(
      (entry) =>
        entry && entry.childKernelSessionId === frame.childKernelSessionId && typeof entry.intentAt !== 'number'
    )
    if (startOnly) {
      recordIntentTiming({
        intentKey,
        parentKernelSessionId: frame.parentKernelSessionId,
        childKernelSessionId: frame.childKernelSessionId,
        childSessionId: startOnly.childSessionId,
        startAt: startOnly.startAt,
        restored: startOnly.restored
      })
      writeTimingRing(
        readTimingRing().filter(
          (entry) =>
            !(entry && entry.childKernelSessionId === frame.childKernelSessionId && typeof entry.intentAt !== 'number')
        )
      )
    }
    return
  }

  if (frame.type === 'subagent-start') {
    if (!isStartFrameLike(frame)) return
    const childKernel = frame.childKernelSessionId
    const ring = readTimingRing()
    // 优先合并到「已有 intentAt」的记录（真正的 intent→start 配对）。
    const matched = ring.find(
      (entry) => entry && entry.childKernelSessionId === childKernel && typeof entry.intentAt === 'number'
    )
    if (matched) {
      recordIntentTiming({
        intentKey: matched.intentKey,
        parentKernelSessionId: matched.parentKernelSessionId,
        childKernelSessionId: childKernel,
        childSessionId: frame.childSessionId,
        startAt: now,
        restored: frame.restored === true
      })
      // live 实证（2026-10-27）：同一窗口可能有多个 Entry 实例，其中一个晚挂载只看到 start，
      // 会先写一条 start-only 记录；配对成功后清除同 child 的 start-only 冗余，避免
      // 「一次委派两个 start」污染 V2b 计数。
      const deduped = readTimingRing().filter(
        (entry) => !(entry && entry.childKernelSessionId === childKernel && typeof entry.intentAt !== 'number')
      )
      writeTimingRing(deduped)
      return
    }
    const startOnly = ring.find((entry) => entry && entry.childKernelSessionId === childKernel)
    if (startOnly) {
      // 已是 start-only（多实例重复投递）：就地更新，不新增条目。
      recordIntentTiming({
        intentKey: startOnly.intentKey,
        parentKernelSessionId: startOnly.parentKernelSessionId,
        childKernelSessionId: childKernel,
        childSessionId: frame.childSessionId,
        startAt: now,
        restored: frame.restored === true
      })
      return
    }
    appendTiming({
      intentKey: `unknown:${childKernel}`,
      parentKernelSessionId:
        typeof frame.parentSessionId === 'string' ? frame.parentSessionId : '',
      childKernelSessionId: childKernel,
      childSessionId: frame.childSessionId,
      startAt: now,
      restored: frame.restored === true
    })
  }
}

/** 测试/标定用：全局时序覆盖（V2b delay_injection 读同一键）。 */
export interface GhostTimingHook {
  revealDelayMs?: number
  timeoutMs?: number
  minDwellMs?: number
}

const readGhostTiming = (): GhostTimingHook => {
  const g = globalThis as unknown as Record<string, unknown>
  const positive = (value: unknown): number | undefined =>
    typeof value === 'number' && Number.isFinite(value) && value > 0 ? value : undefined
  return {
    revealDelayMs: positive(g.__R9_GHOST_REVEAL_DELAY_MS__),
    timeoutMs: positive(g.__R9_GHOST_TIMEOUT_MS__),
    minDwellMs: positive(g.__R9_GHOST_MIN_DWELL_MS__)
  }
}

/** 注入式 start 延迟（**仅测试/标定**，与 reveal/timeout 同一组 `__R9_GHOST_*` seam）。 */
export const readStartHoldMs = (): number => {
  const g = globalThis as unknown as Record<string, unknown>
  const value = g.__R9_GHOST_START_HOLD_MS__
  return typeof value === 'number' && Number.isFinite(value) && value > 0 ? value : 0
}

interface StreamChunkEvent {
  sessionId?: string
  type?: string
  chunk?: { type?: string; rawValue?: unknown } | null
}

interface AgentStreamApi {
  onChunk?: (callback: (event: StreamChunkEvent) => void) => (() => void) | void
}

const isObject = (value: unknown): value is Record<string, unknown> =>
  value !== null && typeof value === 'object'

const rememberKernelToCherry = (
  map: ReadonlyMap<string, string>,
  kernelSessionId: string,
  cherrySessionId: string
): ReadonlyMap<string, string> => {
  if (map.get(kernelSessionId) === cherrySessionId) return map
  const next = new Map(map)
  next.set(kernelSessionId, cherrySessionId)
  return next
}

/**
 * 单帧纯处理（可独立单测）：intent / start / cancelled / 非法帧。
 * 同输入同输出；非法帧原样返回（state 与映射均不变）。
 */
export const applyClusterIntentChunk = (
  state: IntentGhostState,
  kernelToCherryId: ReadonlyMap<string, string>,
  raw: unknown,
  now: number,
  timing: GhostTimingHook = {}
): ClusterIntentBridgeState => {
  if (!isObject(raw)) return { state, kernelToCherryId }

  if (raw.type === 'subagent-intent') {
    if (!isIntentFrameLike(raw)) return { state, kernelToCherryId }
    return {
      state: ingestIntent(state, raw, now, timing),
      kernelToCherryId: rememberKernelToCherry(
        kernelToCherryId,
        raw.parentKernelSessionId,
        raw.parentSessionId
      )
    }
  }

  if (raw.type === 'subagent-start') {
    if (!isStartFrameLike(raw)) return { state, kernelToCherryId }
    const ingested = ingestStart(state, raw, now)
    return {
      state: ingested.state,
      kernelToCherryId: rememberKernelToCherry(kernelToCherryId, raw.childKernelSessionId, raw.childSessionId)
    }
  }

  if (raw.type === 'subagent-intent-cancelled') {
    if (!isIntentCancelledLike(raw)) return { state, kernelToCherryId }
    return { state: ingestCancelled(state, raw, now, timing), kernelToCherryId }
  }

  return { state, kernelToCherryId }
}

const PROGRESS_CHUNK_TYPES = new Set([
  'text-start',
  'text-delta',
  'reasoning-start',
  'reasoning-delta',
  'tool-input-start',
  'tool-input-delta',
  'tool-call'
])

const isProgressChunkType = (type: string | undefined): boolean =>
  typeof type === 'string' && PROGRESS_CHUNK_TYPES.has(type)

const getAgentStreamApi = (): AgentStreamApi | undefined =>
  (window as unknown as { api?: { agentSessionStream?: AgentStreamApi } }).api?.agentSessionStream

const EMPTY_KERNEL_TO_CHERRY: ReadonlyMap<string, string> = new Map()

const nextFrame = (callback: () => void): number => requestAnimationFrame(callback)

const stopFrame = (handle: number): void => cancelAnimationFrame(handle)

/**
 * 宿主旁听桥（`ClusterTreeEntry` 持有，面板开关不影响其生命周期）。
 */
export function useClusterIntentBridge(rootSessionId: string | null): ClusterIntentBridgeResult {
  const [bridge, setBridge] = useState<ClusterIntentBridgeState>(() => ({
    state: createGhostState(),
    kernelToCherryId: EMPTY_KERNEL_TO_CHERRY
  }))
  const [rootActivity, setRootActivity] = useState(false)
  const [lastProgressAt, setLastProgressAt] = useState<number | null>(null)
  const bridgeRef = useRef(bridge)
  bridgeRef.current = bridge
  const startHoldTimers = useRef<Set<ReturnType<typeof setTimeout>>>(new Set())

  useEffect(() => {
    // 会话切换 = 旧会话的 ghost / 映射 / 进展作废（只属于当前回合）。
    setBridge({ state: createGhostState(), kernelToCherryId: new Map() })
    setRootActivity(false)
    setLastProgressAt(null)
    if (!rootSessionId) return undefined

    const stream = getAgentStreamApi()
    if (!stream?.onChunk) return undefined

    const off = stream.onChunk((event) => {
      if (!event || event.sessionId !== rootSessionId || event.type !== 'chunk') return
      const chunk = event.chunk
      if (!chunk) return
      if (chunk.type !== 'raw') {
        if (isProgressChunkType(chunk.type)) {
          setRootActivity(true)
          setLastProgressAt(Date.now())
        }
        return
      }
      const rawValue = chunk.rawValue
      const holdMs = readStartHoldMs()
      const isStartFrame =
        rawValue !== null && typeof rawValue === 'object' && (rawValue as { type?: unknown }).type === 'subagent-start'
      if (isStartFrame && holdMs > 0) {
        // 测试 seam：把 start 的**消费**延后（核/主进程行为不变），用于 V2b 观测
        // ghost→real 替换/超时/并发；证据必须标注 injected。
        const timer = setTimeout(() => {
          startHoldTimers.current.delete(timer)
          recordIntentFrameTiming(rawValue, Date.now())
          setBridge((prev) => {
            const next = applyClusterIntentChunk(
              prev.state,
              prev.kernelToCherryId,
              rawValue,
              Date.now(),
              readGhostTiming()
            )
            if (next.state === prev.state && next.kernelToCherryId === prev.kernelToCherryId) return prev
            return next
          })
        }, holdMs)
        startHoldTimers.current.add(timer)
        return
      }
      recordIntentFrameTiming(rawValue, Date.now())
      setBridge((prev) => {
        const next = applyClusterIntentChunk(
          prev.state,
          prev.kernelToCherryId,
          rawValue,
          Date.now(),
          readGhostTiming()
        )
        if (next.state === prev.state && next.kernelToCherryId === prev.kernelToCherryId) return prev
        return next
      })
    })

    return () => {
      if (typeof off === 'function') off()
      for (const timer of startHoldTimers.current) clearTimeout(timer)
      startHoldTimers.current.clear()
    }
  }, [rootSessionId])

  const hasGhosts = bridge.state.ghosts.size > 0

  useEffect(() => {
    if (!hasGhosts) return undefined
    let handle: number | null = null

    const step = (): void => {
      setBridge((prev) => {
        const next = tickGhosts(prev.state, Date.now())
        if (next === prev.state) return prev
        return { state: next, kernelToCherryId: prev.kernelToCherryId }
      })
      // 引用在 render 时刷新；removing → 删除后下一轮 render 会停止本循环。
      if (bridgeRef.current.state.ghosts.size > 0) {
        handle = nextFrame(step)
      } else {
        handle = null
      }
    }

    handle = nextFrame(step)
    return () => {
      if (handle !== null) stopFrame(handle)
    }
  }, [hasGhosts])

  const ghosts = useMemo(() => mountedGhosts(bridge.state), [bridge.state])
  const pendingIntents = useMemo(() => pendingIntentCount(bridge.state), [bridge.state])

  // 诊断环：已显形 ghost 的首次可见时间（每 ghost 只写一次；与 DOM 首现误差 = 一个 commit）。
  useEffect(() => {
    for (const ghost of ghosts) {
      if (ghost.visibility !== 'visible') continue
      const existing = readTimingRing().find((entry) => entry && entry.intentKey === ghost.intentKey)
      if (existing && typeof existing.revealedAt === 'number') continue
      recordIntentTiming({ intentKey: ghost.intentKey, revealedAt: Date.now() })
    }
  }, [ghosts])

  return {
    ghosts,
    pendingIntents,
    kernelToCherryId: bridge.kernelToCherryId,
    rootActivity,
    lastProgressAt
  }
}

export type { KernelToCherryIdMap }
