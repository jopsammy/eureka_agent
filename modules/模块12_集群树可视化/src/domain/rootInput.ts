/**
 * R3-1 接线（W1-β / G3）：根用户输入 id 的真实来源解析（H3=D 因果原点）。
 *
 * 契约真相源：
 * - `test_reports/f27/v10_3_contract/m13/contract.md` §2.1（H3=D：originInputId = 根用户输入消息 id；
 *   缺失显式 null + unassigned，**禁止伪造**）。
 * - `.trae/documents/20261024_模块0_R2R3终止与回合治理批.md` §2.1 R3-1（Trigger 注入真实来源）。
 * - `test_reports/f27/r5/FIX_SPEC3.md` R5-22（治理回传一律同回合续接，不产生新 origin）。
 *
 * 真实来源（只读消费，不新增状态源）：
 * - `store/newMessage.ts` `selectMessagesForTopic`：`state.messages.messageIdsByTopic[topicId]`
 *   （有序消息 id）+ `state.messages.entities[id]`；块内容取 `state.messageBlocks.entities`；
 * - `types/newMessage.ts` `Message.id` / `Message.role`；
 *   ⇒ 当前回合根用户输入 id = **最后一条非续接 `role='user'` 消息的 `Message.id`**。
 *
 * 纪律：
 * - 纯函数、零 I/O；取不到 ⇒ `null`（上游 `buildClusterTree` 必落 `unassigned`，不得造 id）；
 * - `[治理回传]` user 消息（R5-22 共享判据）**跳过**（同回合续接，不产生新 origin）；
 * - 若最后一条非续接 user 消息 id 畸形，**不回退更早 user 消息**（避免把上一回合的原点错挂到当前回合）；
 * - 不存 `turnKey` / `turn_key` / `round_*`。
 */
import { isGovernanceContinuationMessage } from './turnContinuation'
import type { ContinuationBlockLike, ContinuationBlockLookup } from './turnContinuation'

/** 只读消费的消息形状（store entity 子集）。 */
export interface RootInputMessageLike {
  id?: unknown
  role?: unknown
  blocks?: readonly unknown[]
}

/** 只读消费的 message store 形状（`state.messages` 子集）。 */
export interface RootInputMessagesStateLike {
  messageIdsByTopic?: Record<string, readonly string[] | undefined>
  entities?: Record<string, RootInputMessageLike | undefined>
  blockEntities?: Record<string, ContinuationBlockLike | undefined> | null
}

const blockLookupOf = (
  blockEntities: Record<string, ContinuationBlockLike | undefined> | null | undefined
): ContinuationBlockLookup | undefined =>
  blockEntities
    ? (blockId: unknown) => (typeof blockId === 'string' ? blockEntities[blockId] : undefined)
    : undefined

/**
 * 从有序消息数组取当前回合根用户输入 id。
 *
 * R5-22：`[治理回传]` user 消息一律视为同回合续接——跳过，不作为 origin/新回合起点。
 * 跳过后续接消息仍按「最后一条 user」口径：其 id 畸形 ⇒ null（不回溯更早回合）。
 */
export const resolveRootInputIdFromMessages = (
  messages: readonly RootInputMessageLike[] | null | undefined,
  blockOf?: ContinuationBlockLookup
): string | null => {
  if (!Array.isArray(messages) || messages.length === 0) return null
  for (let i = messages.length - 1; i >= 0; i -= 1) {
    const message = messages[i]
    if (!message || typeof message !== 'object') continue
    if (message.role !== 'user') continue
    // R5-22：治理回传 = 同一回合续接，继续向更早的 user 找本回合真实起点。
    if (isGovernanceContinuationMessage(message, blockOf)) continue
    // 当前回合的根用户输入 = 最后一条非续接 user 消息；其 id 无效时显式 null（禁止伪造/错归因）。
    return typeof message.id === 'string' && message.id.trim() !== '' ? message.id : null
  }
  return null
}

/**
 * 从消息 store 形状取根用户输入 id（纯函数）。
 * `topicId` = `buildAgentSessionTopicId(sessionId)`（`utils/agentSession.ts:5`）。
 */
export const selectRootInputIdFromState = (
  state: RootInputMessagesStateLike | null | undefined,
  topicId: string,
  blockEntities?: Record<string, ContinuationBlockLike | undefined> | null
): string | null => {
  if (!state || typeof topicId !== 'string' || topicId === '') return null
  const ids = state.messageIdsByTopic?.[topicId]
  if (!Array.isArray(ids) || ids.length === 0) return null
  const entities = state.entities ?? {}
  const messages: RootInputMessageLike[] = []
  for (const id of ids) {
    const message = entities[id]
    if (message) messages.push(message)
  }
  return resolveRootInputIdFromMessages(messages, blockLookupOf(blockEntities ?? state.blockEntities))
}
