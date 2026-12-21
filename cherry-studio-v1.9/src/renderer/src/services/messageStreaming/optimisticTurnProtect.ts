/**
 * 回合中「乐观回合」保护（2026-12-10，独立复核 M1；变更档 20261210_模块8_回合重放与重复渲染修复.md §6.1）。
 *
 * 动机：核快照 REPLACE（`loadAgentSessionMessagesThunk` → `messagesReceived`）以快照 id 整体替换
 * `messageIdsByTopic[topicId]`。若快照尚不含「本回合乐观 user/assistant」（重启首挂载 / 在途
 * 首次 REPLACE 在回合发起后落定），它们会被踢出 topic 序 ⇒ 后续 `coalesceTurnFragments` 折叠
 * 旧内容（旧内容闪入新对话）。本纯函数在应用层判定是否应「合并/保留」而非整体 REPLACE。
 *
 * 判据（三选一不变量 (a)：重放后唯一正确投影）：
 * - 取「当前 topic 序中最后一个仍在快照内的 id」之后的**尾段**（本地位、快照未含）；
 * - `turnActive ∧ 尾段非空 ∧ 尾段首元素为 user` ⇒ 保护（保留尾段，合并到快照序之后）；
 * - 否则不保护（空 store 冷启动 / 恢复回合 / 无活跃回合 / 已含本回合 ⇒ 放行既有 REPLACE，D2 保留）。
 *
 * 纯函数、无 I/O、无 React（jsdom `renderer` project 红先证）。
 */
import type { Message } from '@renderer/types/newMessage'

export interface OptimisticTurnProtectionInput {
  /** 核快照消息 id（有序）。 */
  snapshotIds: string[]
  /** 当前 topic 本地消息 id（有序）。 */
  currentIds: string[]
  /** 按 id 解析本地消息角色（缺实体 ⇒ undefined）。 */
  roleOf: (id: string) => Message['role'] | undefined
  /** 本回合是否进行中（`isAgentTurnInProgress(current, isRunIntentActive(topicId))`）。 */
  turnActive: boolean
}

export interface OptimisticTurnProtectionResult {
  /** 是否需要保护（true ⇒ 调用方应合并/保留，不得整体 REPLACE 丢尾段）。 */
  protect: boolean
  /** 需保留的本地位 id（按本地序；仅 protect 时非空）。 */
  preservedIds: string[]
  /** 建议的合并后 id 序（快照序 + 保留尾段）；protect=false 时即快照序。 */
  mergedIds: string[]
}

/**
 * 应用层判定：是否应保护「本回合乐观回合」（true ⇒ 调用方合并/保留，不得整体 REPLACE 丢尾段）。
 *
 * 尾段 = 当前 topic 序中，最后一个「仍在快照内」的 id 之后的全部本地位 id。仅当
 * `turnActive ∧ 尾段非空 ∧ 尾段首元素为 user`（本回合乐观 user 且快照未含）时才保护；
 * 其余（空 store 冷启动 / 恢复回合首为 assistant / 非进行中 / 快照已含本回合）一律不保护。
 */
export function computeOptimisticTurnProtection(input: OptimisticTurnProtectionInput): OptimisticTurnProtectionResult {
  const snapSet = new Set(input.snapshotIds)
  let lastSnapIndex = -1
  for (let i = 0; i < input.currentIds.length; i++) {
    if (snapSet.has(input.currentIds[i])) lastSnapIndex = i
  }
  const tail = lastSnapIndex + 1 < input.currentIds.length ? input.currentIds.slice(lastSnapIndex + 1) : []
  const protect = input.turnActive && tail.length > 0 && input.roleOf(tail[0]) === 'user'
  if (!protect) {
    return { protect: false, preservedIds: [], mergedIds: [...input.snapshotIds] }
  }
  const preservedIds = tail.filter((id) => !snapSet.has(id))
  return { protect: true, preservedIds, mergedIds: [...input.snapshotIds, ...preservedIds] }
}
