/**
 * R9 T1 · P-1（2026-10-27）：预委派 intent ghost overlay 状态机。
 *
 * 语义（CP-V §5.1–§5.7）：
 * - ghost 是 **overlay**，不是 VM 节点：不进 `vm.nodes/order/stats`，不写
 *   registry / SUBAGENT block / Dexie / terminalFacts；
 * - 配对只看 `childKernelSessionId`（冗余在 `intentKey` 内）；
 * - 快速路径（start − intent < 150ms）⇒ ghost **从不挂载**；
 * - 已显形 ghost 的撤消 / 超时走「最小驻留 + 120ms 淡出」，替换 / restored 立即删除；
 * - 纯函数：零计时器、零 I/O、同输入同输出、不改输入。
 *
 * 本文件只做**本地结构镜像类型**（module12 不得 import cherry）；单一类型源仍是
 * `cherry-studio-v1.9/src/renderer/src/types/subagentIntent.ts`（P-3 落地）。
 */

/** 渲染层收到 intent 后多久才允许显形（< 该值内 start 到达 ⇒ 从不挂载）。 */
export const GHOST_REVEAL_DELAY_MS = 150
/** 显形且无后继时的最小驻留（仅 cancel / timeout；替换不等）。 */
export const GHOST_MIN_DWELL_MS = 220
/**
 * R15 W2-E2：ghost 的**四态主状态 = preparing**（已委派、真实 childSessionId 未到达）。
 * ghost 不是 VM 节点；不得点击 / 不得停 / 不得导航（真实 id 到达后由 `ingestStart` 同帧替换）。
 */
export const GHOST_LIFECYCLE = 'preparing' as const
/** 从收到 intent 起算的兜底删除时限（含 150ms 隐藏期）。 */
export const GHOST_TIMEOUT_MS = 3000
/** 无后继消失的淡出时长；替换 / restored 不走淡出。 */
export const GHOST_FADE_MS = 120
/** 同 intentKey 的 ghost/real 同现观测窗口（仅供判据使用，状态机不做互斥）。 */
export const SAME_INTENT_COEXIST_WINDOW_MS = 120
/**
 * ghost hover 轮播周期（ms）：CP-V P-5 时序参数；`ClusterIntentGhost` 可经
 * `copyCycleMs` 覆盖（仅测试/标定用，不改变默认值）。
 */
export const GHOST_HOVER_COPY_CYCLE_MS = 2600
/**
 * hover 轮播文案集（5–6 条）。**人类语义一致**：主句「正在链接集群拟态神经…」，
 * 其余为 CP-V P-3 允许的「等待子会话接入 / 接入中」短句；不得出现失败/出错/完成语义。
 */
export const GHOST_HOVER_COPY: readonly string[] = [
  '正在链接集群拟态神经…',
  '等待子会话接入',
  '正在接入子会话',
  '正在链接集群拟态神经… 等待子会话接入',
  '正在链接集群拟态神经… 正在建立接入通道',
  '等待子会话接入… 正在准备接入'
]
/**
 * ghost slot 固定横向步进（世界坐标 px）；按 slot 单调递增，生命周期内不变。
 * P2-4：必须大于立方体投影宽（edge 26 ⇒ `2·0.866·edge ≈ 45px`），48px 留 3px 间隙。
 */
export const GHOST_SLOT_STEP_X = 48

/** 固定槽偏移：`slot` 越大越向右；同一 ghost 生命周期内 x/y 恒定（无位移动画）。 */
export const ghostSlotDx = (slot: number): number => {
  const normalized = Number.isFinite(slot) ? Math.max(0, Math.trunc(slot)) : 0
  return (normalized + 1) * GHOST_SLOT_STEP_X
}

export interface GhostSlotAnchor {
  x: number
  y: number
}

/** 父锚点 + slot ⇒ 固定世界坐标（纯函数；同输入同输出）。 */
export const ghostSlotPlacement = (anchor: GhostSlotAnchor, slot: number): GhostSlotAnchor => ({
  x: anchor.x + ghostSlotDx(slot),
  y: anchor.y
})

/** intent 帧的结构镜像（P-3 `SubagentIntentRawValue`；字段逐一对应）。 */
export interface IntentFrameLike {
  type: 'subagent-intent'
  childKernelSessionId: string
  parentKernelSessionId: string
  parentSessionId: string
  ref: string
  intentKey: string
  task: string
  subagent: { name: string; kind: string }
  atMs: number
  source: 'main-subagent-start'
  restored: 'unknown'
}

/** 撤消帧的结构镜像（P-3 `SubagentIntentCancelledRawValue`）。 */
export interface IntentCancelledLike {
  type: 'subagent-intent-cancelled'
  childKernelSessionId: string
  intentKey: string
  atMs: number
  reason: 'register-failed' | 'register-null'
}

/** start 帧的消费侧最小形状（ghost → real 配对）。 */
export interface StartFrameLike {
  childKernelSessionId: string
  childSessionId: string
  restored?: boolean
}

/** ghost 呈现模型（CP-V §5.2 字段逐一对应）。 */
export interface IntentGhostVM {
  intentKey: string
  /**
   * 父定位键。intent 帧不携带 cherry id，故此处先存**父核会话 id**；
   * 由 `anchorOf` 经 `kernelToCherryId` 解析为 cherry 节点 id（不猜）。
   */
  parentNodeId: string | null
  label: string
  /**
   * 固定呈现槽（ingest 时由状态内单调计数器分配）。
   * 同 intentKey 去重不变；同一 ghost 生命周期内 slot 不变 ⇒ 位置不移动。
   */
  slot: number
  visibility: 'hidden' | 'visible' | 'removing'
  receivedAtMs: number
  revealAtMs: number | null
  removeAtMs: number | null
  removal: 'replaced' | 'restored' | 'cancelled' | 'timeout' | null
}

/** 内部状态（不可变；Map 在每次变更时复制）。 */
export interface IntentGhostState {
  readonly ghosts: ReadonlyMap<string, IntentGhostVM>
  /** intentKey → 超时时刻（内部字段，不进入 VM）。 */
  readonly timeoutAtMs: ReadonlyMap<string, number>
  /** childKernelSessionId → intentKey（start 配对索引）。 */
  readonly intentKeyByChild: ReadonlyMap<string, string>
  /** 下一个可分配的 ghost slot（单调递增；删除不回退）。 */
  readonly nextSlot: number
}

export interface StartIngestResult {
  state: IntentGhostState
  /** 被替换 / 被 restored 删除的 intentKey；无对应 ghost = null。 */
  replacedIntentKey: string | null
  restored: boolean
  childSessionId: string | null
}

/** R9 V2b：测试/标定用时序覆盖（不改变默认值；由 P-4 从全局钩子注入）。 */
export interface GhostTimingOptions {
  revealDelayMs?: number
  timeoutMs?: number
  minDwellMs?: number
}

const positiveFinite = (value: unknown): number | null =>
  typeof value === 'number' && Number.isFinite(value) && value > 0 ? value : null

/** kernel session id → cherry session id（宿主注入；root 也应在表中）。 */
export type KernelToCherryIdMap =
  | ReadonlyMap<string, string>
  | Readonly<Record<string, string>>

const isObject = (value: unknown): value is Record<string, unknown> =>
  value !== null && typeof value === 'object'

const isNonEmptyString = (value: unknown): value is string =>
  typeof value === 'string' && value.trim() !== ''

const isFiniteNumber = (value: unknown): value is number =>
  typeof value === 'number' && Number.isFinite(value)

/** fail-closed 校验（与 P-3 guard 同口径；非法载荷消费侧丢弃且不抛）。 */
export const isIntentFrameLike = (raw: unknown): raw is IntentFrameLike => {
  if (!isObject(raw)) return false
  if (raw.type !== 'subagent-intent') return false
  if (!isNonEmptyString(raw.childKernelSessionId)) return false
  if (!isNonEmptyString(raw.parentKernelSessionId)) return false
  if (!isNonEmptyString(raw.parentSessionId)) return false
  if (typeof raw.ref !== 'string') return false
  if (!isNonEmptyString(raw.intentKey)) return false
  if (typeof raw.task !== 'string') return false
  if (!isFiniteNumber(raw.atMs)) return false
  if (raw.source !== 'main-subagent-start') return false
  if (raw.restored !== 'unknown') return false
  if (!isObject(raw.subagent)) return false
  if (typeof raw.subagent.name !== 'string') return false
  if (typeof raw.subagent.kind !== 'string') return false
  return true
}

/** fail-closed 校验：`reason` 必须为冻结枚举（非法帧不得误删既有 ghost）。 */
export const isIntentCancelledLike = (raw: unknown): raw is IntentCancelledLike => {
  if (!isObject(raw)) return false
  if (raw.type !== 'subagent-intent-cancelled') return false
  if (!isNonEmptyString(raw.childKernelSessionId)) return false
  if (!isNonEmptyString(raw.intentKey)) return false
  if (!isFiniteNumber(raw.atMs)) return false
  if (raw.reason !== 'register-failed' && raw.reason !== 'register-null') return false
  return true
}

export const isStartFrameLike = (raw: unknown): raw is StartFrameLike => {
  if (!isObject(raw)) return false
  if (!isNonEmptyString(raw.childKernelSessionId)) return false
  if (!isNonEmptyString(raw.childSessionId)) return false
  if (raw.restored !== undefined && typeof raw.restored !== 'boolean') return false
  return true
}

export const createGhostState = (): IntentGhostState => ({
  ghosts: new Map(),
  timeoutAtMs: new Map(),
  intentKeyByChild: new Map(),
  nextSlot: 0
})

const cloneMaps = (
  state: IntentGhostState
): {
  ghosts: Map<string, IntentGhostVM>
  timeoutAtMs: Map<string, number>
  intentKeyByChild: Map<string, string>
  nextSlot: number
} => ({
  ghosts: new Map(state.ghosts),
  timeoutAtMs: new Map(state.timeoutAtMs),
  intentKeyByChild: new Map(state.intentKeyByChild),
  nextSlot: state.nextSlot
})

const removeGhost = (
  maps: {
    ghosts: Map<string, IntentGhostVM>
    timeoutAtMs: Map<string, number>
    intentKeyByChild: Map<string, string>
    nextSlot: number
  },
  intentKey: string
): void => {
  maps.ghosts.delete(intentKey)
  maps.timeoutAtMs.delete(intentKey)
  for (const [child, key] of maps.intentKeyByChild) {
    if (key === intentKey) maps.intentKeyByChild.delete(child)
  }
}

/**
 * 收到 intent：按 `intentKey` 去重（已存在 ⇒ no-op），新建 hidden ghost。
 * 非法帧 ⇒ 原 state 原样返回（不抛、不建 ghost、不改既有）。
 */
export const ingestIntent = (
  state: IntentGhostState,
  frame: IntentFrameLike,
  now: number,
  options: GhostTimingOptions = {}
): IntentGhostState => {
  if (!isIntentFrameLike(frame) || !isFiniteNumber(now)) return state
  if (state.ghosts.has(frame.intentKey)) return state

  const revealDelay = positiveFinite(options.revealDelayMs) ?? GHOST_REVEAL_DELAY_MS
  const timeoutMs = positiveFinite(options.timeoutMs) ?? GHOST_TIMEOUT_MS
  const maps = cloneMaps(state)
  maps.ghosts.set(frame.intentKey, {
    intentKey: frame.intentKey,
    parentNodeId: frame.parentKernelSessionId,
    label: frame.task,
    slot: state.nextSlot,
    visibility: 'hidden',
    receivedAtMs: now,
    revealAtMs: now + revealDelay,
    removeAtMs: null,
    removal: null
  })
  maps.nextSlot = state.nextSlot + 1
  maps.timeoutAtMs.set(frame.intentKey, now + timeoutMs)
  maps.intentKeyByChild.set(frame.childKernelSessionId, frame.intentKey)
  return maps
}

/**
 * 收到 start：按 `childKernelSessionId` 配对。
 * - 无对应 ghost ⇒ no-op（仍回传 `childSessionId`，真实节点照建）；
 * - `restored=true` ⇒ 立即删除（不淡出，历史重放不是「正在发出」）；
 * - 否则 ⇒ 同帧删除 ghost（替换），返回值供 P-4 建真实节点。
 */
export const ingestStart = (
  state: IntentGhostState,
  frame: StartFrameLike,
  _now: number
): StartIngestResult => {
  if (!isStartFrameLike(frame)) {
    return { state, replacedIntentKey: null, restored: false, childSessionId: null }
  }
  const restored = frame.restored === true
  const intentKey = state.intentKeyByChild.get(frame.childKernelSessionId)
  if (!intentKey || !state.ghosts.has(intentKey)) {
    return { state, replacedIntentKey: null, restored, childSessionId: frame.childSessionId }
  }

  const maps = cloneMaps(state)
  removeGhost(maps, intentKey)
  return {
    state: maps,
    replacedIntentKey: intentKey,
    restored,
    childSessionId: frame.childSessionId
  }
}

/**
 * 收到撤消：`reason` 非法 ⇒ no-op（不得误删既有 ghost）。
 * - 未显形 ⇒ 直接删除；
 * - 已显形 ⇒ 驻留到 `max(now, revealAt + 220)`，再淡出 120ms。
 */
export const ingestCancelled = (
  state: IntentGhostState,
  frame: IntentCancelledLike,
  now: number,
  options: GhostTimingOptions = {}
): IntentGhostState => {
  if (!isIntentCancelledLike(frame) || !isFiniteNumber(now)) return state
  const minDwellMs = positiveFinite(options.minDwellMs) ?? GHOST_MIN_DWELL_MS

  const key =
    state.ghosts.has(frame.intentKey) ? frame.intentKey : state.intentKeyByChild.get(frame.childKernelSessionId)
  if (!key) return state
  const ghost = state.ghosts.get(key)
  if (!ghost) return state
  // 已在消失中：不延长 / 不改写既有移除原因。
  if (ghost.visibility === 'removing') return state

  const maps = cloneMaps(state)
  if (ghost.visibility === 'hidden') {
    removeGhost(maps, key)
    return maps
  }

  const revealAt = ghost.revealAtMs ?? now
  maps.ghosts.set(key, {
    ...ghost,
    visibility: 'removing',
    removeAtMs: Math.max(now, revealAt + minDwellMs),
    removal: 'cancelled'
  })
  return maps
}

/**
 * 时间推进（宿主 rAF / 短周期调用）：
 * - hidden 到 `revealAt` ⇒ visible；
 * - 超时 ⇒ removing(timeout)，120ms 后删除；
 * - removing 到 `removeAt + 120` ⇒ 删除。
 */
export const tickGhosts = (state: IntentGhostState, now: number): IntentGhostState => {
  if (!isFiniteNumber(now)) return state
  let maps: ReturnType<typeof cloneMaps> | null = null
  const ensure = (): ReturnType<typeof cloneMaps> => {
    if (!maps) maps = cloneMaps(state)
    return maps
  }

  for (const [intentKey, ghost] of state.ghosts) {
    const timeoutAt = state.timeoutAtMs.get(intentKey)

    if (ghost.visibility === 'removing') {
      if (ghost.removeAtMs !== null && now >= ghost.removeAtMs + GHOST_FADE_MS) {
        removeGhost(ensure(), intentKey)
      }
      continue
    }

    if (timeoutAt !== undefined && now >= timeoutAt) {
      const out = ensure()
      out.ghosts.set(intentKey, {
        ...ghost,
        visibility: 'removing',
        removeAtMs: Math.max(now, (ghost.revealAtMs ?? now) + GHOST_MIN_DWELL_MS),
        removal: 'timeout'
      })
      continue
    }

    if (ghost.visibility === 'hidden' && ghost.revealAtMs !== null && now >= ghost.revealAtMs) {
      ensure().ghosts.set(intentKey, { ...ghost, visibility: 'visible' })
    }
  }

  return maps ?? state
}

/** 已揭示 / 正在消失的 ghost（hidden 不计；与 DOM `[data-r9-ghost]` 数一致）。 */
export const mountedGhosts = (state: IntentGhostState): IntentGhostVM[] => {
  const out: IntentGhostVM[] = []
  for (const ghost of state.ghosts.values()) {
    if (ghost.visibility !== 'hidden') out.push(ghost)
  }
  return out
}

/** `pendingIntents` = mountedGhosts 数（hidden 不计；不进六桶 / total / vm.stats）。 */
export const pendingIntentCount = (state: IntentGhostState): number => mountedGhosts(state).length

// ============ R15 W2-E2：ghost = preparing（不可点/不可导航；真实 id 到达原子替换） ============

/** ghost 的四态主状态恒为 `preparing`（hidden / visible / removing 均是占位阶段）。 */
export const ghostLifecycleOf = (_ghost: IntentGhostVM): typeof GHOST_LIFECYCLE => GHOST_LIFECYCLE

/** ghost 无点击 handler；命中区只承担 hover（不可交互 = 不可触发导航/终止）。 */
export const ghostIsInteractive = (_ghost?: IntentGhostVM | null): false => false

/**
 * ghost 的导航目标恒为 `null`：ghost VM 只有 kernel/intent 键，**没有真实 `childSessionId`**；
 * 点击导航必须等待 start 帧给出的真实 child（`ingestStart().childSessionId`）。
 */
export const ghostNavigationTargetOf = (_ghost?: IntentGhostVM | null): string | null => null

/**
 * 查找某 child kernel id 当前挂载的 ghost（无 ⇒ null）。
 * 用途：start 到达后断言「同帧 ghost 已不存在」，供宿主导航/渲染避免 ghost+real 并存。
 */
export const ghostForChildKernel = (
  state: IntentGhostState,
  childKernelSessionId: string
): IntentGhostVM | null => {
  if (!isNonEmptyString(childKernelSessionId)) return null
  const intentKey = state.intentKeyByChild.get(childKernelSessionId)
  if (!intentKey) return null
  return state.ghosts.get(intentKey) ?? null
}

const lookupKernelToCherry = (map: KernelToCherryIdMap, key: string): string | undefined => {
  if (map instanceof Map) return map.get(key)
  const record = map as Readonly<Record<string, string>>
  return Object.prototype.hasOwnProperty.call(record, key) ? record[key] : undefined
}

/**
 * 父锚点解析（CP-V §5.3）：
 * 1. `parentNodeId === vmRootId` ⇒ rootId；
 * 2. 经 kernel→cherry 映射命中 ⇒ 该 cherry 节点 id；
 * 3. 否则 ⇒ null（**不猜位置**；调用方不挂载 DOM，只保留内部条目到超时）。
 */
export const anchorOf = (
  ghost: IntentGhostVM,
  vmRootId: string,
  kernelToCherryId: KernelToCherryIdMap
): string | null => {
  const parent = ghost.parentNodeId
  if (parent === null) return null
  if (parent === vmRootId) return vmRootId
  const mapped = lookupKernelToCherry(kernelToCherryId, parent)
  if (mapped === undefined || mapped === null || mapped.trim() === '') return null
  return mapped
}
