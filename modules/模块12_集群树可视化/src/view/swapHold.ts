/**
 * f27 · W1-INFRA · r8（2026-11-03）：ghost→real **同帧收口**（空窗=0 + 同现=0）。
 *
 * r7 live 事实（GN-004 `ses_e61d76c4effepumx3uPsljRIVp`）：ghost 止于 422、real 首现 427
 * ⇒ 423–426 共 4 帧仅 root（空窗），gap 75.0ms；根因 = `ingestStart` 在 start 即删 ghost，
 * r7 planner 只在 real 已存在时抑制，**缺少「start 后到 real 渲染前保持 ghost」**。
 *
 * 人类裁决：**A = 真无 overlap**（`CP_V_DESIGN.md:267-268`）；本文件补齐 render-layer carry：
 * - `suppressed`：real 已在 VM ⇒ 本 commit 必须撤下 ghost（含 ghost 仍在 `intentGhosts` 的竞态）；
 * - `carried`：上一 commit 实际渲染、本 commit 已离开 `intentGhosts`、real 未到的 ghost
 *   ⇒ 按快照坐标继续渲染（空窗=0）；real 出现的同一 commit 由 `suppressed` 撤下（同现=0）；
 * - `expired`：carry 有界（`SWAP_CARRY_MAX_MS`）超界 fail-closed，回落 r7 既有行为；
 * - `marks`：真实节点首次出现 commit 的替换标记；`gapFrames/gapMs` **由 frame /
 *   `performance.now()` 差复算**，不是常量。
 *
 * 纪律：纯函数、零 I/O、零计时器；不改 `intentGhosts` 状态机 / 6 桶 / VM 语义。
 */
import type { IntentGhostVM, KernelToCherryIdMap } from './intentGhosts'

/** @deprecated r7：hold 已移除；保留导出仅为历史调用兼容。 */
export const SWAP_HOLD_MAX_MS = 3000

/**
 * r8：render-layer carry 的有界上限（ms，按「上一 commit 实际渲染时刻」起算）。
 * 超界 ⇒ fail-closed（不 carry），避免 real 永不到时长留幻影。
 */
export const SWAP_CARRY_MAX_MS = 1000

/** 一帧预算（ms）：仅作判据换算口径，不参与 gap 计算。 */
export const SWAP_FRAME_BUDGET_MS = 1000 / 60


/** 上一 commit 实际渲染的 ghost（含 frame / performance.now 采样，供下一 commit 复算 gap）。 */
export interface GhostRecord {
  ghost: IntentGhostVM
  x: number
  y: number
  baseL: number
  /** 该 ghost 最后被实际渲染的 commit 帧号。 */
  frame: number
  /** 该 ghost 最后被实际渲染时的 `performance.now()`（ms）。 */
  nowMs: number
}

/** 真实节点接管时的可机判标记（只在首次出现 commit 输出）。 */
export interface ReplacementMark {
  intentKey: string
  childSessionId: string
  /** ghost 最后可见帧（若 ghost 从未渲染，则 = 本 commit）。 */
  ghostFrame: number
  /** 真实节点首帧 = 本 commit。 */
  resolveFrame: number
  /** 实测：`resolveFrame - ghostFrame`（0 = 同一 commit 首次同现；1 = 相邻 commit）。 */
  gapFrames: number
  /** 实测：`nowMs - ghostLastRenderedNowMs`（同一 commit ⇒ 0）。 */
  gapMs: number
}

export interface PlanReplacementInput {
  /** 上一 commit 实际渲染的 ghost（key = intentKey）。 */
  prevRendered: ReadonlyMap<string, GhostRecord>
  /** 当前 commit 的 intentGhosts（visible / removing；hidden 不渲染）。 */
  nextGhosts: readonly IntentGhostVM[]
  /** intentKey → 子会话 id（经 kernel→cherry 映射；解析不到 = null）。 */
  resolveChild: (intentKey: string) => string | null
  /** 当前 VM 中的真实节点 id 集合（含根）。 */
  realNodeIds: ReadonlySet<string>
  /** 上一 commit 的真实节点 id 集合（判定「real 是否本 commit 才出现」；缺省 = 未知）。 */
  prevRealNodeIds?: ReadonlySet<string>
  /** 当前 commit 帧号（单调递增）。 */
  frame: number
  /** 当前 commit 的 `performance.now()`（ms）。 */
  nowMs: number
  /** 已输出过替换标记的 childSessionId（防重复标记）。 */
  markedChildren?: ReadonlySet<string>
  /** r8：carry 有界上限（ms）；缺省 = `SWAP_CARRY_MAX_MS`。 */
  carryMaxMs?: number
  /** r8：是否允许 carry（缺省 true；archive 场景应关，防切场景复活幻影）。 */
  carryEnabled?: boolean
  /** @deprecated r7：忽略（hold 已移除）。 */
  prevOverlapped?: ReadonlySet<string>
  /** @deprecated r7：忽略（hold 已移除）。 */
  holdSince?: ReadonlyMap<string, number>
  /** @deprecated r7：忽略（hold 已移除）。 */
  holdMaxMs?: number
  /** @deprecated r7：忽略（hold 已移除）。 */
  holdEnabled?: boolean
}

export interface PlanReplacementResult {
  /** 本 commit 必须撤下的 ghost（real 已在 VM）。 */
  suppressed: ReadonlySet<string>
  /** 本 commit 需要由渲染层继续渲染的快照（已离开 intentGhosts、real 未到、未超界）。 */
  carried: GhostRecord[]
  /** carry 超界被 fail-closed 丢弃的 intentKey（三值/取证登记用）。 */
  expired: string[]
  /** 本 commit 的真实节点替换标记（只在该 child 首次出现 commit 输出）。 */
  marks: ReplacementMark[]
  /** 下一 commit 的「已标记 child」集合（防重复标记）。 */
  nextMarkedChildren: ReadonlySet<string>
}

/** 渲染层最小放置形状（与 `IntentGhostPlacement` 结构一致；避免循环依赖）。 */
export interface GhostPlacementLike {
  ghost: IntentGhostVM
  x: number
  y: number
  baseL: number
}

/**
 * r8：合成「本 commit 实际渲染的 ghost」= 状态机可见 ghost + 快照 carry，统一按
 * `suppressed` 过滤（real 已在 VM 的同一 commit 一律不渲染）。
 */
export const composeRenderedPlacements = (
  placements: readonly GhostPlacementLike[],
  plan: PlanReplacementResult
): GhostPlacementLike[] => {
  const out: GhostPlacementLike[] = []
  for (const placement of placements) {
    if (plan.suppressed.has(placement.ghost.intentKey)) continue
    out.push(placement)
  }
  for (const record of plan.carried) {
    const key = record.ghost.intentKey
    if (plan.suppressed.has(key)) continue
    if (out.some((placement) => placement.ghost.intentKey === key)) continue
    out.push({ ghost: record.ghost, x: record.x, y: record.y, baseL: record.baseL })
  }
  return out
}

/** intentKey 格式 = `parentKernelSessionId:childKernelSessionId`（见 `intentGhosts`）。 */
export const childKernelOfIntentKey = (intentKey: string): string | null => {
  const index = intentKey.indexOf(':')
  if (index < 0 || index === intentKey.length - 1) return null
  const child = intentKey.slice(index + 1)
  return child.trim() === '' ? null : child
}

const lookup = (map: KernelToCherryIdMap | undefined, key: string): string | null => {
  if (!map) return null
  const value = map instanceof Map ? map.get(key) : (map as Readonly<Record<string, string>>)[key]
  return typeof value === 'string' && value.trim() !== '' ? value : null
}

/** intentKey → 真实子会话 id（缺映射 ⇒ null；不猜）。 */
export const childSessionOfIntentKey = (
  intentKey: string,
  kernelToCherryId?: KernelToCherryIdMap
): string | null => {
  const child = childKernelOfIntentKey(intentKey)
  if (!child) return null
  return lookup(kernelToCherryId, child)
}

const finiteNonNegative = (value: unknown): number | null =>
  typeof value === 'number' && Number.isFinite(value) && value >= 0 ? value : null

const removalOf = (ghost: IntentGhostVM): IntentGhostVM['removal'] => ghost.removal

/**
 * 计算本 commit 必须撤下的 ghost、需要 carry 的快照与真实节点替换标记。
 *
 * 顺序：
 * 1. 当前仍在 `nextGhosts` 的 ghost：若 real 已在 VM ⇒ **本 commit 撤下**（suppressed）；
 *    否则正常渲染（由调用方放置）。
 * 2. 上一 commit 渲染、本 commit 不在 `nextGhosts` 的 ghost：若 real 已在 VM ⇒ 撤下 + 标记；
 *    否则在 `SWAP_CARRY_MAX_MS` 内 **carry**（渲染层快照，空窗=0）；超界 ⇒ expired（fail-closed）。
 * 3. cancel / timeout：real 在也撤下，但不产生替换标记；不 carry（既有 removing 语义）。
 * 4. restored：与 start 同路径；real 在则撤下 + 标记；real 未到 ⇒ **不 carry**（不留幻影）。
 */
export const planReplacement = (input: PlanReplacementInput): PlanReplacementResult => {
  const suppressed = new Set<string>()
  const carried: GhostRecord[] = []
  const expired: string[] = []
  const marks: ReplacementMark[] = []
  const marked = new Set<string>(input.markedChildren ?? [])
  const carryMaxMs = finiteNonNegative(input.carryMaxMs) ?? SWAP_CARRY_MAX_MS
  const carryEnabled = input.carryEnabled !== false

  const nextGhostKeys = new Set<string>()
  for (const ghost of input.nextGhosts) {
    if (ghost.visibility !== 'hidden') nextGhostKeys.add(ghost.intentKey)
  }
  const nextGhostByKey = new Map<string, IntentGhostVM>()
  for (const ghost of input.nextGhosts) {
    if (ghost.visibility !== 'hidden') nextGhostByKey.set(ghost.intentKey, ghost)
  }

  const keys = new Set<string>([...input.prevRendered.keys(), ...nextGhostKeys])
  for (const intentKey of keys) {
    const child = input.resolveChild(intentKey)
    const realPresent = child !== null && input.realNodeIds.has(child)

    if (realPresent) {
      // real 已在 VM：无论 ghost 是否仍在 intentGhosts，本 commit 都必须撤下。
      suppressed.add(intentKey)

      const record = input.prevRendered.get(intentKey)
      const ghost = record?.ghost ?? nextGhostByKey.get(intentKey)
      if (!ghost) continue
      const removal = removalOf(ghost)
      if (removal === 'cancelled' || removal === 'timeout') continue
      if (child === null || marked.has(child)) continue
      // real 在 ghost 出现前就已存在 ⇒ 不是「替换」，不产生标记（避免伪造替换）。
      const wasReal = input.prevRealNodeIds?.has(child) ?? false
      if (!record && wasReal) continue

      const ghostFrame = record?.frame ?? input.frame
      const ghostNowMs = record?.nowMs ?? input.nowMs
      const gapFrames = Math.max(0, input.frame - ghostFrame)
      const gapMs = Math.max(0, input.nowMs - ghostNowMs)
      marks.push({
        intentKey,
        childSessionId: child,
        ghostFrame,
        resolveFrame: input.frame,
        gapFrames,
        gapMs
      })
      marked.add(child)
      continue
    }

    // real 未到：仍在状态机的 ghost 由调用方正常渲染；已离开的走有界 carry。
    if (nextGhostKeys.has(intentKey)) continue
    const record = input.prevRendered.get(intentKey)
    if (!record) continue
    if (!carryEnabled) continue
    const removal = removalOf(record.ghost)
    // cancel / timeout / restored 都是「有意消失」，不得 carry 成幻影。
    if (removal === 'cancelled' || removal === 'timeout' || removal === 'restored') continue
    const ageMs = input.nowMs - record.nowMs
    if (!Number.isFinite(ageMs) || ageMs <= carryMaxMs) {
      carried.push(record)
    } else {
      expired.push(intentKey)
    }
  }

  return { suppressed, carried, expired, marks, nextMarkedChildren: marked }
}

export { finiteNonNegative }
