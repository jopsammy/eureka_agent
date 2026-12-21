/**
 * @deprecated Scheduled for removal in v2.0.0
 * --------------------------------------------------------------------------
 * ⚠️ NOTICE: V2 DATA&UI REFACTORING (by 0xfullex)
 * --------------------------------------------------------------------------
 * STOP: Feature PRs affecting this file are currently BLOCKED.
 * Only critical bug fixes are accepted during this migration phase.
 *
 * This file is being refactored to v2 standards.
 * Any non-critical changes will conflict with the ongoing work.
 *
 * 🔗 Context & Status:
 * - Contribution Hold: https://github.com/CherryHQ/cherry-studio/issues/10954
 * - v2 Refactor PR   : https://github.com/CherryHQ/cherry-studio/pull/10162
 * --------------------------------------------------------------------------
 */
import { loggerService } from '@logger'
import type { EntityState, PayloadAction } from '@reduxjs/toolkit'
import { createEntityAdapter, createSlice } from '@reduxjs/toolkit'
// Separate type-only imports from value imports
import type { Message } from '@renderer/types/newMessage'
import { AssistantMessageStatus, MessageBlockStatus, MessageBlockType } from '@renderer/types/newMessage'

import { mergeOrderedIds, mergeUsagePreserving, shouldUpsertMessage } from '@renderer/services/messageStreaming/projectionReducer'

const logger = loggerService.withContext('newMessage')

// 1. Create the Adapter
const messagesAdapter = createEntityAdapter<Message>()

// 2. Define the State Interface
export interface MessagesState extends EntityState<Message, string> {
  messageIdsByTopic: Record<string, string[]> // Map: topicId -> ordered message IDs
  currentTopicId: string | null
  loadingByTopic: Record<string, boolean>
  fulfilledByTopic: Record<string, boolean>
  displayCount: number
  // E3 止血（2026-09-27，T9-B.2）：topic 级「历史暂不可用」显式标记——
  // 取数失败时只置此标记，messages/messageIdsByTopic 逐字节不动（物理禁 REPLACE）。
  // 与 AgentMessageDataSource.HistoryUnavailableReason 结构同构（跨层类型镜像）。
  historyStateByTopic: Record<string, TopicHistoryState>
  // P2 投影鲁棒化（2026-12-10，INV-2）：topic 级「已应用投影版本水位」——核 per-aggregate
  // seq（快照的 projectionSeq）。旧快照（< applied）丢弃；同版本差集归约；新版本应用并前移。
  appliedSeqByTopic: Record<string, number>
  // 2026-12-11 上下文小水杯：topic → 核会话 id（history 信封下发，供实时压缩状态订阅）。
  kernelSessionIdByTopic: Record<string, string>
  // 2026-12-11 上下文小水杯：topic → 最近一次压缩纪元（history 信封下发，持久/跨重启）。
  compactionByTopic: Record<string, TopicCompactionState>
}

/** 上下文小水杯：topic 级压缩纪元（= 桥 `/compaction` 只读投影）。 */
export interface TopicCompactionState {
  lastCompactedSeq: number | null
  lastCompactedAt: number | null
  hasAppliedCompaction: boolean
  updatedAt: number
}

/** E3 止血：历史召回不可用原因（类型源 = AgentMessageDataSource.HistoryUnavailableReason） */
export type HistoryUnavailableReason =
  | 'mapping-missing'
  | 'kernel-unreachable'
  | 'fetch-error'
  | 'ipc-error'
  | 'session-gone'

export interface TopicHistoryState {
  status: 'unavailable'
  reason: HistoryUnavailableReason
  since: number
}

// 3. Define the Initial State
const initialState: MessagesState = messagesAdapter.getInitialState({
  messageIdsByTopic: {},
  currentTopicId: null,
  loadingByTopic: {},
  fulfilledByTopic: {},
  displayCount: 10,
  historyStateByTopic: {},
  appliedSeqByTopic: {},
  kernelSessionIdByTopic: {},
  compactionByTopic: {}
})

// Payload for receiving messages (used by loadTopicMessagesThunk)
interface MessagesReceivedPayload {
  topicId: string
  messages: Message[]
  /**
   * E3 止血（2026-09-27）：payload 权威源标记。
   * - 'history-snapshot' / 'history-confirmed-empty'：权威历史源，允许 REPLACE 并清除
   *   「历史暂不可用」标记；
   * - 'history-unavailable'：非权威（取数失败）——reducer 物理拒绝 REPLACE（守卫）；
   * - 缺省：既有调用方行为不变（非 agent 会话路径不受影响）。
   */
  source?: 'history-snapshot' | 'history-confirmed-empty' | 'history-unavailable'
  /**
   * P2 投影鲁棒化（2026-12-10，INV-2）：本次快照的权威投影版本（核 per-aggregate seq）。
   * 缺省 = legacy（P1 未落地/旧载荷）⇒ 版本门降级为不阻断，但差集归约/非盲 REPLACE 仍生效。
   */
  projectionSeq?: number
  /**
   * SR3 单一归约器（2026-12-10，INV-3/INV-6）：回合是否进行中。true ⇒ reducer 用
   * `computeOptimisticTail` 保留本回合乐观尾段（下沉自 optimisticTurnProtect 应用层启发式）。
   */
  turnActive?: boolean
  /**
   * 2026-12-11 上下文小水杯：history 信封下发的核会话 id（additive optional）。
   */
  kernelSessionId?: string
  /**
   * 2026-12-11 上下文小水杯：history 信封下发的压缩纪元（additive optional）。
   */
  compaction?: TopicCompactionState
}

// Payload for setting topic loading state
interface SetTopicLoadingPayload {
  topicId: string
  loading: boolean
}

// Payload for setting topic loading state
interface SetTopicFulfilledPayload {
  topicId: string
  fulfilled: boolean
}

// Payload for upserting a block reference
interface UpsertBlockReferencePayload {
  messageId: string
  blockId: string
  status?: MessageBlockStatus
  blockType?: MessageBlockType
}

// Payload for removing a single message
interface RemoveMessagePayload {
  topicId: string
  messageId: string
}

// Payload for removing messages by askId
interface RemoveMessagesByAskIdPayload {
  topicId: string
  askId: string
}

// Payload for removing multiple messages by ID
interface RemoveMessagesPayload {
  topicId: string
  messageIds: string[]
}

// Payload for inserting a message at a specific index
interface InsertMessageAtIndexPayload {
  topicId: string
  message: Message
  index: number
}

// ===== P2 投影鲁棒化（2026-12-10，INV-1/INV-2/INV-3）=============================
// 变更档：.trae/documents/20261210_模块0_P2投影鲁棒化实现.md
// 基线：.trae/documents/20261210_模块0_投影鲁棒性基线.md（INV-1..INV-8）。
// 消息级可选字段（不新增类型文件改动——沿用既有 askId 的 cast 读取口径）：
// - `seq`：核 per-aggregate 单调序（桥 BP-2 单页 additive 补）；缺失 ⇒ legacy 无单调比较；
// - `turnId`：回合开跑 user 的 message_id（主进程 kernelMessagesToPersisted 注入）。
type MessageWithSeq = Message & { seq?: number; turnId?: string }

// 消息级单调归约 + id 序归并统一由 `projectionReducer` 提供（单一真相源，INV-6）。
// 本地仅保留 `MessageWithSeq` 读取口径（seq/turnId 为桥/主进程 additive 字段）。

// 4. Create the Slice with Refactored Reducers
export const messagesSlice = createSlice({
  name: 'newMessages',
  initialState,
  reducers: {
    setCurrentTopicId(state, action: PayloadAction<string | null>) {
      state.currentTopicId = action.payload
      if (action.payload && !(action.payload in state.messageIdsByTopic)) {
        state.messageIdsByTopic[action.payload] = []
        state.loadingByTopic[action.payload] = false
      }
    },
    setTopicLoading(state, action: PayloadAction<SetTopicLoadingPayload>) {
      const { topicId, loading } = action.payload
      state.loadingByTopic[topicId] = loading
    },
    setTopicFulfilled(state, action: PayloadAction<SetTopicFulfilledPayload>) {
      const { topicId, fulfilled } = action.payload
      state.fulfilledByTopic[topicId] = fulfilled
    },
    setDisplayCount(state, action: PayloadAction<number>) {
      state.displayCount = action.payload
    },
    messagesReceived(state, action: PayloadAction<MessagesReceivedPayload>) {
      const { topicId, messages, source, projectionSeq, turnActive, kernelSessionId, compaction } = action.payload
      // E3 止血守卫（2026-09-27）：非权威 payload 物理拒绝 REPLACE——「取不到」
      // 绝不允许清空本地消息（断点 B-7：空数组 REPLACE 曾清空 live 消息）
      if (source === 'history-unavailable') {
        logger.warn(`messagesReceived rejected: non-authoritative payload for topic ${topicId}`)
        return
      }
      const isAuthoritative = source === 'history-snapshot' || source === 'history-confirmed-empty'
      // 防御：旧持久化/预置 state 可能缺该字段（redux-persist / 迁移窗）——惰性补空表。
      if (!state.appliedSeqByTopic) state.appliedSeqByTopic = {}
      if (!state.kernelSessionIdByTopic) state.kernelSessionIdByTopic = {}
      if (!state.compactionByTopic) state.compactionByTopic = {}
      const applied = state.appliedSeqByTopic[topicId]

      // INV-2：旧快照（版本低于已应用水位）一律丢弃——旧快照晚到绝不覆盖新内容。
      if (typeof projectionSeq === 'number' && typeof applied === 'number' && projectionSeq < applied) {
        logger.warn(
          `messagesReceived dropped: stale projectionSeq ${projectionSeq} < applied ${applied} for topic ${topicId}`
        )
        return
      }

      // 2026-12-11 上下文小水杯：核会话 id / 压缩纪元为「快照元信息」，空快照也要落定
      // （新会话/压缩后首批快照同样需要），故置于空消息早退之前。
      if (typeof kernelSessionId === 'string' && kernelSessionId) {
        state.kernelSessionIdByTopic[topicId] = kernelSessionId
      }
      if (compaction) {
        state.compactionByTopic[topicId] = compaction
      }

      // 权威真空（confirmed-empty / 空快照）：带版本且在版本门内才清空（INV-2：旧真空不清新内容）。
      if (messages.length === 0) {
        state.messageIdsByTopic[topicId] = []
        state.currentTopicId = topicId
        if (isAuthoritative) {
          delete state.historyStateByTopic[topicId]
        }
        if (typeof projectionSeq === 'number') {
          state.appliedSeqByTopic[topicId] = typeof applied === 'number' ? Math.max(applied, projectionSeq) : projectionSeq
        }
        return
      }

      // INV-3：绝不盲 REPLACE——差集 upsert（仅写变更实体、复用未变引用；非整体覆盖）。
      for (const m of messages) {
        const prev = state.entities[m.id]
        // 2026-12-11 小水杯 P0-2：无 usage 的 incoming 不得覆盖已有 usage（同 id 单调保护）。
        const merged = mergeUsagePreserving(prev, m)
        if (prev === undefined || shouldUpsertMessage(prev, merged)) {
          messagesAdapter.upsertOne(state, merged)
        }
      }

      // SR3（INV-3/INV-6）：id 序归并单点化——权威快照序 + 乐观尾/user 保留 + 引用稳定。
      const ordered = mergeOrderedIds({
        incomingIds: messages.map((m) => m.id),
        prevIds: state.messageIdsByTopic[topicId],
        roleOf: (id) => state.entities[id]?.role,
        seqOf: (id) => (state.entities[id] as MessageWithSeq | undefined)?.seq,
        preserveOptimisticTail: turnActive === true,
        turnActive: turnActive === true
      })
      state.messageIdsByTopic[topicId] = ordered.ids
      state.currentTopicId = topicId
      // 权威源落定 → 清除「历史暂不可用」标记（召回恢复 = 自愈）
      if (isAuthoritative) {
        delete state.historyStateByTopic[topicId]
      }
      // 版本前移（同/新版本应用后推进水位；缺省 = legacy 不写）
      if (typeof projectionSeq === 'number') {
        state.appliedSeqByTopic[topicId] = typeof applied === 'number' ? Math.max(applied, projectionSeq) : projectionSeq
      }
    },
    /**
     * E3 止血（2026-09-27，T9-B.2）：置 topic 级「历史暂不可用」显式标记。
     * 只写 historyStateByTopic——messages/messageIdsByTopic 逐字节不动（物理禁 REPLACE）。
     */
    markHistoryUnavailable(state, action: PayloadAction<{ topicId: string; reason: HistoryUnavailableReason }>) {
      const { topicId, reason } = action.payload
      state.historyStateByTopic[topicId] = { status: 'unavailable', reason, since: Date.now() }
    },
    addMessage(state, action: PayloadAction<{ topicId: string; message: Message }>) {
      const { topicId, message } = action.payload
      messagesAdapter.addOne(state, message)
      if (!state.messageIdsByTopic[topicId]) {
        state.messageIdsByTopic[topicId] = []
      }
      state.messageIdsByTopic[topicId].push(message.id)
      if (!(topicId in state.loadingByTopic)) {
        state.loadingByTopic[topicId] = false
      }
      if (!(topicId in state.fulfilledByTopic)) {
        state.fulfilledByTopic[topicId] = false
      }
    },
    insertMessageAtIndex(state, action: PayloadAction<InsertMessageAtIndexPayload>) {
      const { topicId, message, index } = action.payload
      messagesAdapter.addOne(state, message) // Add message to entities
      if (!state.messageIdsByTopic[topicId]) {
        state.messageIdsByTopic[topicId] = []
      }
      // Ensure index is within bounds
      const safeIndex = Math.max(0, Math.min(index, state.messageIdsByTopic[topicId].length))
      state.messageIdsByTopic[topicId].splice(safeIndex, 0, message.id) // Insert ID at specified index

      if (!(topicId in state.loadingByTopic)) {
        state.loadingByTopic[topicId] = false
      }
      if (!(topicId in state.fulfilledByTopic)) {
        state.fulfilledByTopic[topicId] = false
      }
    },
    updateMessage(
      state,
      action: PayloadAction<{
        topicId: string
        messageId: string
        updates: Partial<Message> & { blockInstruction?: { id: string; position?: number } }
      }>
    ) {
      const { messageId, updates } = action.payload
      const { blockInstruction, ...otherUpdates } = updates

      if (blockInstruction) {
        const messageToUpdate = state.entities[messageId]
        if (messageToUpdate) {
          const { id: blockIdToAdd, position } = blockInstruction
          const currentBlocks = [...(messageToUpdate.blocks || [])]
          if (!currentBlocks.includes(blockIdToAdd)) {
            if (typeof position === 'number' && position >= 0 && position <= currentBlocks.length) {
              currentBlocks.splice(position, 0, blockIdToAdd)
            } else {
              currentBlocks.push(blockIdToAdd)
            }
            messagesAdapter.updateOne(state, { id: messageId, changes: { ...otherUpdates, blocks: currentBlocks } })
          } else {
            if (Object.keys(otherUpdates).length > 0) {
              messagesAdapter.updateOne(state, { id: messageId, changes: otherUpdates })
            }
          }
        } else {
          logger.warn(`[updateMessage] Message ${messageId} not found in entities.`)
        }
      } else {
        messagesAdapter.updateOne(state, { id: messageId, changes: otherUpdates })
      }
    },
    clearTopicMessages(state, action: PayloadAction<string>) {
      const topicId = action.payload
      const idsToRemove = state.messageIdsByTopic[topicId] || []
      if (idsToRemove.length > 0) {
        messagesAdapter.removeMany(state, idsToRemove)
      }
      delete state.messageIdsByTopic[topicId]
      state.loadingByTopic[topicId] = false
      state.fulfilledByTopic[topicId] = false
    },
    removeMessage(state, action: PayloadAction<RemoveMessagePayload>) {
      const { topicId, messageId } = action.payload
      const currentTopicIds = state.messageIdsByTopic[topicId]
      if (currentTopicIds) {
        state.messageIdsByTopic[topicId] = currentTopicIds.filter((id) => id !== messageId)
      }
      messagesAdapter.removeOne(state, messageId)
    },
    removeMessagesByAskId(state, action: PayloadAction<RemoveMessagesByAskIdPayload>) {
      const { topicId, askId } = action.payload
      const currentTopicIds = state.messageIdsByTopic[topicId] || []
      const idsToRemove: string[] = []

      currentTopicIds.forEach((id) => {
        const message = state.entities[id]
        if (message && message.askId === askId) {
          idsToRemove.push(id)
        }
      })

      if (idsToRemove.length > 0) {
        messagesAdapter.removeMany(state, idsToRemove)
        state.messageIdsByTopic[topicId] = currentTopicIds.filter((id) => !idsToRemove.includes(id))
      }
    },
    removeMessages(state, action: PayloadAction<RemoveMessagesPayload>) {
      const { topicId, messageIds } = action.payload
      const currentTopicIds = state.messageIdsByTopic[topicId]
      const idsToRemoveSet = new Set(messageIds)
      if (currentTopicIds) {
        state.messageIdsByTopic[topicId] = currentTopicIds.filter((id) => !idsToRemoveSet.has(id))
      }
      messagesAdapter.removeMany(state, messageIds)
    },
    /**
     * T9-B.4 UPC ③ rekey-on-bind store 原语（变更档 20260927_模块0_UPC双路接入与rekey.md §二-③）：
     * live stub（uuid）绑定核 record.id 后派生 round_<id>——entities 键替换（live stub
     * 优先）+ messageIdsByTopic 元素保位替换。oldId 缺席 → no-op + warn；newId 已在场
     * → 以 stub 覆盖并 warn（语义由 upcLiveProjection 测试钉定）。
     */
    rekeyMessage(state, action: PayloadAction<{ topicId: string; oldId: string; newId: string }>) {
      const { topicId, oldId, newId } = action.payload
      if (!oldId || !newId || oldId === newId) return
      const stub = state.entities[oldId]
      if (!stub) {
        logger.warn(`[rekeyMessage] oldId ${oldId} not found in entities (topic ${topicId}); no-op`)
        return
      }
      if (state.entities[newId]) {
        logger.warn(`[rekeyMessage] newId ${newId} already present (topic ${topicId}); live stub overrides`)
        messagesAdapter.removeOne(state, newId)
      }
      messagesAdapter.removeOne(state, oldId)
      messagesAdapter.upsertOne(state, { ...stub, id: newId })
      const ids = state.messageIdsByTopic[topicId]
      if (ids) {
        const idx = ids.indexOf(oldId)
        if (idx >= 0) {
          ids.splice(idx, 1, newId)
        } else if (!ids.includes(newId)) {
          logger.warn(`[rekeyMessage] oldId ${oldId} not in messageIdsByTopic[${topicId}]; appending newId`)
          ids.push(newId)
        }
      }
    },
    upsertBlockReference(state, action: PayloadAction<UpsertBlockReferencePayload>) {
      const { messageId, blockId, status, blockType } = action.payload

      const messageToUpdate = state.entities[messageId]
      if (!messageToUpdate) {
        logger.error(`[upsertBlockReference] Message ${messageId} not found.`)
        return
      }

      const changes: Partial<Message> = {}

      // Update Block ID
      const currentBlocks = messageToUpdate.blocks || []
      if (!currentBlocks.includes(blockId)) {
        if (blockType === MessageBlockType.THINKING) {
          changes.blocks = [blockId, ...currentBlocks]
        } else {
          changes.blocks = [...currentBlocks, blockId]
        }
      }

      // Update Message Status based on Block Status
      if (status) {
        if (
          (status === MessageBlockStatus.PROCESSING || status === MessageBlockStatus.STREAMING) &&
          messageToUpdate.status !== AssistantMessageStatus.PROCESSING &&
          messageToUpdate.status !== AssistantMessageStatus.SUCCESS &&
          messageToUpdate.status !== AssistantMessageStatus.ERROR
        ) {
          changes.status = AssistantMessageStatus.PROCESSING
        } else if (status === MessageBlockStatus.ERROR) {
          changes.status = AssistantMessageStatus.ERROR
        } else if (
          status === MessageBlockStatus.SUCCESS &&
          messageToUpdate.status === AssistantMessageStatus.PROCESSING
        ) {
          // Tentative success - may need refinement
          // changes.status = AssistantMessageStatus.SUCCESS
        }
      }

      // Apply updates if any changes were made
      if (Object.keys(changes).length > 0) {
        messagesAdapter.updateOne(state, { id: messageId, changes })
      }
    }
  }
})

// 5. Export Actions and Reducer
export const newMessagesActions = messagesSlice.actions
export default messagesSlice.reducer

// --- Selectors ---
import { createSelector } from '@reduxjs/toolkit'

import type { RootState } from './index' // Adjust path if necessary

// Base selector for the messages slice state
export const selectMessagesState = (state: RootState) => state.messages

// Selectors generated by createEntityAdapter
export const {
  selectAll: selectAllMessages, // Selects all messages as an array
  selectById: selectMessageById, // Selects a single message by ID
  selectIds: selectAllMessageIds, // Selects all message IDs as an array
  selectEntities: selectMessageEntities // Selects the entity dictionary { id: message }
} = messagesAdapter.getSelectors(selectMessagesState)

// Custom Selector: Selects messages for a specific topic in order
export const selectMessagesForTopic = createSelector(
  [
    selectMessageEntities, // Input 1: Get the dictionary of all messages { id: message }
    (state: RootState, topicId: string) => state.messages.messageIdsByTopic[topicId] // Input 2: Get the ordered IDs for the specific topic
  ],
  (messageEntities, topicMessageIds) => {
    // Logger.log(`[Selector selectMessagesForTopic] Running for topicId: ${topicId}`); // Uncomment for debugging selector runs
    if (!topicMessageIds) {
      return [] // Return an empty array if the topic or its IDs don't exist
    }
    // Map the ordered IDs to the actual message objects from the dictionary
    return topicMessageIds.map((id) => messageEntities[id]).filter((m): m is Message => !!m) // Filter out undefined/null in case of inconsistencies
  }
)
