/**
 * R5-01 / R5-02（2026-10-25，功能组 A）：回合时间线重算（history from messages +
 * `sessions.created_at`，**不依赖内存 Map**）。
 *
 * 人类要求（FIX_SPEC3）：
 * - R5-01：历史从「消息回合边界」+「`sessions.created_at`」重算；启动/重载幂等；
 *   当前树只含当前回合子节点；历史按 `created_at` 落回合；无 `created_at` 显式 unassigned，不伪造。
 * - R5-22：`[治理回传]` user 消息与治理族 subagent 一律同回合续接，不产生新回合。
 *
 * 语义口径（可复算）：
 * - **回合边界** = 根会话中所有「非续接」user 消息（消息顺序即时间顺序；同 id 去重）；
 *   每条边界携带 `originInputId` / `startedAt`（消息时间，缺失时用块时间兜底）/ `summary`。
 * - **当前回合** = 最后一条边界；历史回合 = 其余边界。
 * - **子会话落回合**：`sessions.created_at` 落在 `[边界.startedAt, 下一边界.startedAt)` 区间；
 *   最后一条边界（当前回合）吸收其之后创建的子会话。
 * - `created_at` 缺失/非法、早于首条有效边界、或落在「起点时间缺失的边界」之后无法消歧
 *   ⇒ 显式 `unassignedChildIds`（**不估算、不猜测**）。
 * - `currentWindowKnown=false`（当前边界起点缺失）时调用方不得按时间过滤当前树。
 *
 * 纯函数：零 I/O、同输入同输出、不改输入、不存 `turnKey` / `turn_key` / `round_*`。
 */
import { isGovernanceContinuationMessage } from './turnContinuation'

export interface TurnMessageLike {
  id?: unknown
  role?: unknown
  createdAt?: unknown
  updatedAt?: unknown
  blocks?: readonly unknown[]
}

export interface TurnBlockLike {
  type?: unknown
  content?: unknown
  createdAt?: unknown
  updatedAt?: unknown
}

export type TurnBlockLookup = (blockId: unknown) => TurnBlockLike | null | undefined

export interface RootTurnBoundary {
  /** 根 user 消息 id（因果原点）。 */
  originInputId: string
  /** 回合起点（消息 createdAt；缺失时取块最早时间；仍缺失 → null）。 */
  startedAt: string | null
  /** 该 user 消息 MAIN_TEXT 拼接（无文本 → null）。 */
  summary: string | null
}

export interface TurnChildInput {
  id: string
  /** `sessions.created_at`（**唯一**落回合时间源；缺失/非法 → unassigned）。 */
  createdAt?: string | null
}

export interface TurnHistoryPlan {
  originInputId: string
  startedAt: string | null
  summary: string | null
  childIds: string[]
}

export interface TurnTimelinePlan {
  boundaries: readonly RootTurnBoundary[]
  currentOrigin: string | null
  currentStartedAt: string | null
  currentSummary: string | null
  /** 当前回合子会话（按 created_at 归入）；`currentWindowKnown=false` 时恒空。 */
  currentChildIds: string[]
  /** 当前回合时间窗是否可判定（当前边界起点有效）。 */
  currentWindowKnown: boolean
  /** 历史回合（消息顺序 = 旧→新；每回合 childIds 已按 created_at 落位）。 */
  history: TurnHistoryPlan[]
  /**
   * 无法归入任何回合的子会话（无 `created_at` / 起点缺失边界造成歧义）；
   * 显式 unassigned，**不伪造**归属。当前树可保留并标记（见 `currentTreeChildIdSet`）。
   */
  unassignedChildIds: string[]
  /**
   * `created_at` 有效但早于首条已知回合边界的子会话（典型：消息历史分页未加载更早回合）。
   * **不进入当前树**（属于更早历史，不可判定具体回合；也不伪造 unassigned 归属）。
   */
  beforeFirstBoundaryIds: string[]
}

const toMs = (value: unknown): number | null => {
  if (typeof value !== 'string' || value.trim() === '') return null
  const parsed = Date.parse(value)
  return Number.isFinite(parsed) ? parsed : null
}

const nonEmptyId = (value: unknown): string | null =>
  typeof value === 'string' && value.trim() !== '' ? value : null

/**
 * 回合起点时间：消息 createdAt 优先；缺失/非法时取该消息块的**最早**有效 createdAt（兜底，不猜）。
 */
export const messageStartTimeOf = (
  message: TurnMessageLike | null | undefined,
  blockOf?: TurnBlockLookup
): string | null => {
  if (!message) return null
  if (toMs(message.createdAt) !== null) return message.createdAt as string
  if (!blockOf) return null
  let earliestMs = Infinity
  let earliestIso: string | null = null
  for (const blockId of message.blocks ?? []) {
    const block = blockOf(blockId)
    if (!block) continue
    const ms = toMs(block.createdAt)
    if (ms === null || ms >= earliestMs) continue
    earliestMs = ms
    earliestIso = block.createdAt as string
  }
  return earliestIso
}

/** 消息 MAIN_TEXT 拼接（按块序 `\n`）；无文本 → null。 */
const summaryOf = (
  message: TurnMessageLike | null | undefined,
  blockOf?: TurnBlockLookup
): string | null => {
  if (!message || !blockOf) return null
  const parts: string[] = []
  for (const blockId of message.blocks ?? []) {
    const block = blockOf(blockId)
    if (!block || block.type !== 'main_text') continue
    const content = block.content
    if (typeof content === 'string' && content !== '') parts.push(content)
  }
  return parts.length > 0 ? parts.join('\n') : null
}

/**
 * 从根会话消息序列选出回合边界（跳过 `[治理回传]` 续接消息；同 id 去重；坏 id 跳过）。
 * 消息顺序被当作权威时序（不重排）。
 */
export const selectRootTurnBoundaries = (
  messages: readonly TurnMessageLike[] | null | undefined,
  blockOf?: TurnBlockLookup
): RootTurnBoundary[] => {
  const list = Array.isArray(messages) ? messages : []
  const boundaries: RootTurnBoundary[] = []
  const seen = new Set<string>()
  for (const message of list) {
    if (!message || message.role !== 'user') continue
    if (isGovernanceContinuationMessage(message, blockOf)) continue
    const id = nonEmptyId(message.id)
    if (id === null || seen.has(id)) continue
    seen.add(id)
    boundaries.push({
      originInputId: id,
      startedAt: messageStartTimeOf(message, blockOf),
      summary: summaryOf(message, blockOf)
    })
  }
  return boundaries
}

/**
 * 回合时间线计划：把子会话按 `sessions.created_at` 落到当前回合 / 历史回合 / unassigned。
 *
 * 判据：
 * - 子会话 `created_at` 落在某边界起点之后、下一条边界起点之前 → 该回合；
 * - 最后一条边界（当前回合）吸收其后所有子会话；
 * - 早于首条有效边界 / `created_at` 缺失 / 起点时间缺失的中间边界造成歧义 → `unassigned`。
 *
 * 幂等：同输入同输出；不依赖任何内存状态。
 */
export const planTurnTimeline = (
  boundaries: readonly RootTurnBoundary[],
  children: readonly TurnChildInput[]
): TurnTimelinePlan => {
  const list = Array.isArray(boundaries) ? boundaries.filter((item) => nonEmptyId(item.originInputId) !== null) : []
  const lastIndex = list.length - 1
  const starts = list.map((boundary) => toMs(boundary.startedAt))
  const currentStartMs = lastIndex >= 0 ? starts[lastIndex] : null
  const currentWindowKnown = currentStartMs !== null

  const historyChildIds: string[][] = list.slice(0, Math.max(0, lastIndex)).map(() => [])
  const currentChildIds: string[] = []
  const unassignedChildIds: string[] = []
  const beforeFirstBoundaryIds: string[] = []
  const seenChildren = new Set<string>()

  for (const child of Array.isArray(children) ? children : []) {
    const id = nonEmptyId(child.id)
    if (id === null || seenChildren.has(id)) continue
    seenChildren.add(id)
    const createdMs = toMs(child.createdAt)
    if (createdMs === null || lastIndex < 0) {
      unassignedChildIds.push(id)
      continue
    }

    // 最后一条有效起点 <= created_at 的边界。
    let index = -1
    for (let i = 0; i <= lastIndex; i += 1) {
      const start = starts[i]
      if (start !== null && start <= createdMs) index = i
    }
    if (index === -1) {
      // 早于首条已知边界：属于未加载的更早历史，**不进当前树**（不冒充当前回合）。
      beforeFirstBoundaryIds.push(id)
      continue
    }

    // 之后存在「起点缺失」的边界 ⇒ 无法消歧（不猜测归属）。
    let ambiguous = false
    for (let i = index + 1; i <= lastIndex; i += 1) {
      if (starts[i] === null) {
        ambiguous = true
        break
      }
    }
    if (ambiguous) {
      unassignedChildIds.push(id)
      continue
    }

    if (index === lastIndex) currentChildIds.push(id)
    else historyChildIds[index].push(id)
  }

  const history: TurnHistoryPlan[] = list.slice(0, Math.max(0, lastIndex)).map((boundary, index) => ({
    originInputId: boundary.originInputId,
    startedAt: boundary.startedAt,
    summary: boundary.summary,
    childIds: historyChildIds[index]
  }))

  const current = lastIndex >= 0 ? list[lastIndex] : null

  return {
    boundaries: list,
    currentOrigin: current?.originInputId ?? null,
    currentStartedAt: current?.startedAt ?? null,
    currentSummary: current?.summary ?? null,
    currentChildIds: currentWindowKnown ? currentChildIds : [],
    currentWindowKnown,
    history,
    unassignedChildIds,
    beforeFirstBoundaryIds
  }
}

/** 便捷：直接从消息 + 子会话算出完整计划（调用方 = 集成测试 / 宿主）。 */
export const buildTurnTimeline = (
  messages: readonly TurnMessageLike[] | null | undefined,
  children: readonly TurnChildInput[],
  blockOf?: TurnBlockLookup
): TurnTimelinePlan => planTurnTimeline(selectRootTurnBoundaries(messages, blockOf), children)

/**
 * 当前树应保留的子会话 id 集合 = **仅当前回合**已落位子会话。
 * 无法落位的子会话（`unassignedChildIds` / 更早历史 `beforeFirstBoundaryIds`）**不进当前树**；
 * 其显式计数由宿主以 machine anchor 暴露（不伪造归属）。
 */
export const currentTreeChildIdSet = (plan: TurnTimelinePlan): Set<string> => new Set(plan.currentChildIds)

/** 供外部复算：某回合计划对应的快照子会话 id。 */
export const childIdsOfTurn = (turn: TurnHistoryPlan): readonly string[] => turn.childIds

/** 历史回合按 createdAt 降序（null 最后；同值保持原序）——与 turnArchive 排序口径一致。 */
export const sortTurnPlansDesc = (turns: readonly TurnHistoryPlan[]): TurnHistoryPlan[] =>
  turns
    .map((turn, index) => ({ turn, index }))
    .sort((a, b) => {
      const ca = toMs(a.turn.startedAt)
      const cb = toMs(b.turn.startedAt)
      if (ca === null && cb === null) return a.index - b.index
      if (ca === null) return 1
      if (cb === null) return -1
      if (ca === cb) return a.index - b.index
      return ca < cb ? 1 : -1
    })
    .map((entry) => entry.turn)
