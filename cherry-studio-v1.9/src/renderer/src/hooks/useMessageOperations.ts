import { loggerService } from '@logger'
import { createSelector } from '@reduxjs/toolkit'
import {
  clearPersistedTopicState,
  EUREKA_TOPIC_STATE_META_KEY,
  type TopicSessionState,
  writePersistedTopicState
} from '@renderer/hooks/useTopicState'
import { EVENT_NAMES, EventEmitter } from '@renderer/services/EventService'
import { appendMessageTrace, pauseTrace, restartTrace } from '@renderer/services/SpanManagerService'
import { estimateUserPromptUsage } from '@renderer/services/TokenService'
import store, { type RootState, useAppDispatch, useAppSelector } from '@renderer/store'
import { updateOneBlock } from '@renderer/store/messageBlock'
import { newMessagesActions, selectMessagesForTopic } from '@renderer/store/newMessage'
// 2026-12-08 叶 R：agent 会话走统一 stop 通道（与输入栏停止键同源，不寄生本地 abort）。
import { markSubagentStopIntents } from '@renderer/store/subagentStopIntent'
import {
  appendAssistantResponseThunk,
  clearTopicMessagesThunk,
  cloneMessagesToNewTopicThunk,
  deleteMessageGroupThunk,
  deleteSingleMessageThunk,
  initiateTranslationThunk,
  loadAgentSessionMessagesThunk,
  regenerateAssistantResponseThunk,
  removeBlocksThunk,
  resendMessageThunk,
  resendUserMessageWithEditThunk,
  updateMessageAndBlocksThunk,
  updateTranslationBlockThunk
} from '@renderer/store/thunk/messageThunk'
// 2026-12-10（压缩中状态跨会话感知修复）：topicId → 核 id 解析上提为反应式 hook
// （订阅核 id 提示缓存版本；hint 后置到达即重算），此处再导出以保持既有 import 面。
import { resolveEurekaSessionId, useEurekaSessionId } from '@renderer/hooks/useEurekaSessionId'
import { type Assistant, type Model, objectKeys, type Topic, type TranslateLanguageCode } from '@renderer/types'
import type { Message, MessageBlock } from '@renderer/types/newMessage'
import { MessageBlockStatus, MessageBlockType } from '@renderer/types/newMessage'
import { abortCompletion } from '@renderer/utils/abortController'
import { extractAgentSessionIdFromTopicId, isAgentSessionTopicId } from '@renderer/utils/agentSession'
import {
  dispatchEurekaForkSessionCreated,
  EUREKA_FORK_SESSION_CREATED_EVENT,
  subscribeEurekaForkSessionCreated,
  type EurekaForkSessionCreatedDetail
} from '@renderer/utils/eurekaForkSession'
import { extractForkChildId } from '@renderer/utils/forkAccessibility'
import { difference, throttle } from 'lodash'
import { useCallback, useMemo, useState } from 'react'

// 2026-12-10：fork 成功事件契约从轻量 wiring 模块转出，供 Sessions 监听与测试共用（防字符串漂移）。
export { EUREKA_FORK_SESSION_CREATED_EVENT, subscribeEurekaForkSessionCreated }
export type { EurekaForkSessionCreatedDetail }

const logger = loggerService.withContext('UseMessageOperations')

const selectMessagesState = (state: RootState) => state.messages

export const selectNewTopicLoading = createSelector(
  [selectMessagesState, (_, topicId: string) => topicId],
  (messagesState, topicId) => messagesState.loadingByTopic[topicId] || false
)

export const selectNewDisplayCount = createSelector(
  [selectMessagesState],
  (messagesState) => messagesState.displayCount
)

/**
 * Hook 提供针对特定主题的消息操作方法。 / Hook providing various operations for messages within a specific topic.
 * @param topic 当前主题对象。 / The current topic object.
 * @returns 包含消息操作函数的对象。 / An object containing message operation functions.
 */
export function useMessageOperations(topic: Topic) {
  const dispatch = useAppDispatch()

  /**
   * 删除单个消息。 / Deletes a single message.
   * Dispatches deleteSingleMessageThunk.
   */
  const deleteMessage = useCallback(
    async (id: string, traceId?: string, modelName?: string) => {
      await dispatch(deleteSingleMessageThunk(topic.id, id))
      void window.api.trace.cleanHistory(topic.id, traceId || '', modelName)
    },
    [dispatch, topic.id]
  )

  /**
   * 删除一组消息（基于 askId）。 / Deletes a group of messages (based on askId).
   * Dispatches deleteMessageGroupThunk.
   */
  const deleteGroupMessages = useCallback(
    async (askId: string) => {
      await dispatch(deleteMessageGroupThunk(topic.id, askId))
    },
    [dispatch, topic.id]
  )

  /**
   * 编辑消息。 / Edits a message.
   * 使用 newMessagesActions.updateMessage.
   */
  const editMessage = useCallback(
    async (messageId: string, updates: Partial<Omit<Message, 'id' | 'topicId' | 'blocks'>>) => {
      if (!topic?.id) {
        logger.error('[editMessage] Topic prop is not valid.')
        return
      }
      const uiStates = ['multiModelMessageStyle', 'foldSelected'] as const satisfies (keyof Message)[]
      const extraUpdate = difference(objectKeys(updates), uiStates)
      const isUiUpdateOnly = extraUpdate.length === 0
      const messageUpdates: Partial<Message> & Pick<Message, 'id'> = {
        id: messageId,
        updatedAt: isUiUpdateOnly ? undefined : new Date().toISOString(),
        ...updates
      }

      // Call the thunk with topic.id and only message updates
      await dispatch(updateMessageAndBlocksThunk(topic.id, messageUpdates, []))
    },
    [dispatch, topic.id]
  )

  /**
   * 重新发送用户消息，触发其所有助手回复的重新生成。 / Resends a user message, triggering regeneration of all its assistant responses.
   * Dispatches resendMessageThunk.
   */
  const resendMessage = useCallback(
    async (message: Message, assistant: Assistant) => {
      await restartTrace(message)
      await dispatch(resendMessageThunk(topic.id, message, assistant))
    },
    [dispatch, topic.id]
  )

  /**
   * 清除当前或指定主题的所有消息。 / Clears all messages for the current or specified topic.
   * Dispatches clearTopicMessagesThunk.
   */
  const clearTopicMessages = useCallback(
    async (_topicId?: string) => {
      const topicIdToClear = _topicId || topic.id
      await dispatch(clearTopicMessagesThunk(topicIdToClear))
    },
    [dispatch, topic.id]
  )

  /**
   * 发出事件以表示创建新上下文（清空消息 UI）。 / Emits an event to signal creating a new context (clearing messages UI).
   */
  const createNewContext = useCallback(async () => {
    void EventEmitter.emit(EVENT_NAMES.NEW_CONTEXT)
  }, [])

  const displayCount = useAppSelector(selectNewDisplayCount)

  /**
   * 暂停当前主题正在进行的消息生成。 / Pauses ongoing message generation for the current topic.
   */
  const pauseMessages = useCallback(async () => {
    // 2026-12-08 叶 R（Fork4(b)）：eureka agent 会话走**统一 stop**通道（IPC abort + stop intent），
    // 与输入栏停止键同源；runIntent 收回由 run 匹配终态 fact / authority 接管（不在此提前清）。
    // 非 agent topic 保持原「本地 abortCompletion」行为（避免误伤 home 普通会话）。
    if (isAgentSessionTopicId(topic.id)) {
      const sessionId = extractAgentSessionIdFromTopicId(topic.id)
      void window.api.agentSessionStream.abort(sessionId).catch(() => {
        logger.warn('pauseMessages: agent session abort cascade request failed', { sessionId })
      })
      markSubagentStopIntents([sessionId])
      void pauseTrace(topic.id)
      dispatch(newMessagesActions.setTopicLoading({ topicId: topic.id, loading: false }))
      return
    }

    const state = store.getState()
    const topicMessages = selectMessagesForTopic(state, topic.id)
    if (!topicMessages) return

    const streamingMessages = topicMessages.filter((m) => m.status === 'processing' || m.status === 'pending')
    const askIds = [...new Set(streamingMessages?.map((m) => m.askId).filter((id) => !!id) as string[])]

    for (const askId of askIds) {
      abortCompletion(askId)
    }
    void pauseTrace(topic.id)
    dispatch(newMessagesActions.setTopicLoading({ topicId: topic.id, loading: false }))
  }, [topic.id, dispatch])

  /**
   * 恢复/重发用户消息（目前复用 resendMessage 逻辑）。 / Resumes/Resends a user message (currently reuses resendMessage logic).
   */
  const resumeMessage = useCallback(
    async (message: Message, assistant: Assistant) => {
      return resendMessage(message, assistant)
    },
    [resendMessage]
  )

  /**
   * 重新生成指定的助手消息回复。 / Regenerates a specific assistant message response.
   * Dispatches regenerateAssistantResponseThunk.
   */
  const regenerateAssistantMessage = useCallback(
    async (message: Message, assistant: Assistant) => {
      await restartTrace(message)
      if (message.role !== 'assistant') {
        logger.warn('regenerateAssistantMessage should only be called for assistant messages.')
        return
      }
      await dispatch(regenerateAssistantResponseThunk(topic.id, message, assistant))
    },
    [dispatch, topic.id]
  )

  /**
   * 使用指定模型追加一个新的助手回复，回复与现有助手消息相同的用户查询。 / Appends a new assistant response using a specified model, replying to the same user query as an existing assistant message.
   * Dispatches appendAssistantResponseThunk.
   */
  const appendAssistantResponse = useCallback(
    async (existingAssistantMessage: Message, newModel: Model, assistant: Assistant) => {
      await appendMessageTrace(existingAssistantMessage, newModel)
      if (existingAssistantMessage.role !== 'assistant') {
        logger.error('appendAssistantResponse should only be called for an existing assistant message.')
        return
      }
      if (!existingAssistantMessage.askId) {
        logger.error('Cannot append response: The existing assistant message is missing its askId.')
        return
      }
      await dispatch(
        appendAssistantResponseThunk(
          topic.id,
          existingAssistantMessage.id,
          newModel,
          assistant,
          existingAssistantMessage.traceId
        )
      )
    },
    [dispatch, topic.id]
  )

  /**
   * 初始化翻译块并返回一个更新函数。 / Initiates a translation block and returns an updater function.
   * @param messageId 要翻译的消息 ID。 / The ID of the message to translate.
   * @param targetLanguage 目标语言代码。 / The target language code.
   * @param sourceBlockId (可选) 源块的 ID。 / (Optional) The ID of the source block.
   * @param sourceLanguage (可选) 源语言代码。 / (Optional) The source language code.
   * @returns 用于更新翻译块的异步函数，如果初始化失败则返回 null。 / An async function to update the translation block, or null if initiation fails.
   */
  const getTranslationUpdater = useCallback(
    async (
      messageId: string,
      targetLanguage: TranslateLanguageCode,
      sourceBlockId?: string,
      sourceLanguage?: TranslateLanguageCode
    ): Promise<((accumulatedText: string, isComplete?: boolean) => void) | null> => {
      if (!topic.id) return null

      const state = store.getState()
      const message = state.messages.entities[messageId]
      if (!message) {
        logger.error(`[getTranslationUpdater] cannot find message: ${messageId}`)
        return null
      }

      let existingTranslationBlockId: string | undefined
      if (message.blocks && message.blocks.length > 0) {
        for (const blockId of message.blocks) {
          const block = state.messageBlocks.entities[blockId]
          if (block && block.type === MessageBlockType.TRANSLATION) {
            existingTranslationBlockId = blockId
            break
          }
        }
      }

      let blockId: string | undefined
      if (existingTranslationBlockId) {
        blockId = existingTranslationBlockId
        const changes: Partial<MessageBlock> = {
          content: '',
          status: MessageBlockStatus.STREAMING,
          metadata: {
            targetLanguage,
            sourceBlockId,
            sourceLanguage
          }
        }
        dispatch(updateOneBlock({ id: blockId, changes }))
        await dispatch(updateTranslationBlockThunk(blockId, '', false))
      } else {
        blockId = await dispatch(
          initiateTranslationThunk(messageId, topic.id, targetLanguage, sourceBlockId, sourceLanguage)
        )
      }

      if (!blockId) {
        logger.error('[getTranslationUpdater] Failed to create translation block.')
        return null
      }

      return throttle(
        (accumulatedText: string, isComplete: boolean = false) => {
          void dispatch(updateTranslationBlockThunk(blockId, accumulatedText, isComplete))
        },
        200,
        { leading: true, trailing: true }
      )
    },
    [dispatch, topic.id]
  )

  /**
   * 创建一个主题分支，克隆消息到新主题。
   * Creates a topic branch by cloning messages to a new topic.
   * @param sourceTopicId 源主题ID / Source topic ID
   * @param branchPointIndex 分支点索引，此索引之前的消息将被克隆 / Branch point index, messages before this index will be cloned
   * @param newTopic 新的主题对象，必须已经创建并添加到Redux store中 / New topic object, must be already created and added to Redux store
   * @returns 操作是否成功 / Whether the operation was successful
   */
  const createTopicBranch = useCallback(
    (sourceTopicId: string, branchPointIndex: number, newTopic: Topic) => {
      logger.info(`Cloning messages from topic ${sourceTopicId} to new topic ${newTopic.id}`)
      return dispatch(cloneMessagesToNewTopicThunk(sourceTopicId, branchPointIndex, newTopic))
    },
    [dispatch]
  )

  /**
   * Updates message blocks by comparing original and edited blocks.
   * Handles adding, updating, and removing blocks in a single operation.
   * @param messageId The ID of the message to update
   * @param editedBlocks The complete set of blocks after editing
   */
  const editMessageBlocks = useCallback(
    async (messageId: string, editedBlocks: MessageBlock[]) => {
      if (!topic?.id) {
        logger.error('[editMessageBlocks] Topic prop is not valid.')
        return
      }

      try {
        // 1. Get the current state of the message and its blocks
        const state = store.getState()
        const message = state.messages.entities[messageId]
        if (!message) {
          logger.error(`[editMessageBlocks] Message not found: ${messageId}`)
          return
        }

        // 2. Get all original blocks
        const originalBlocks = message.blocks
          ? message.blocks
              .map((blockId) => state.messageBlocks.entities[blockId])
              .filter((block) => block !== undefined)
          : []

        // 3. Create sets for efficient comparison
        const originalBlockIds = new Set(originalBlocks.map((block) => block.id))
        const editedBlockIds = new Set(editedBlocks.map((block) => block.id))

        // 4. Identify blocks to remove, update, and add
        const blockIdsToRemove = originalBlocks
          .filter((block) => !editedBlockIds.has(block.id))
          .map((block) => block.id)

        const blocksToUpdate = editedBlocks
          .filter((block) => originalBlockIds.has(block.id))
          .map((block) => ({
            ...block,
            updatedAt: new Date().toISOString()
          }))

        const blocksToAdd = editedBlocks
          .filter((block) => !originalBlockIds.has(block.id))
          .map((block) => ({
            ...block,
            updatedAt: new Date().toISOString()
          }))

        // 5. Prepare message update with new block IDs
        const updatedBlockIds = editedBlocks.map((block) => block.id)
        const messageUpdates: Partial<Message> & Pick<Message, 'id'> = {
          id: messageId,
          updatedAt: new Date().toISOString(),
          blocks: updatedBlockIds
        }

        // 6. Log operations for debugging
        // console.log('[editMessageBlocks] Operations:', {
        //   blocksToRemove: blockIdsToRemove.length,
        //   blocksToUpdate: blocksToUpdate.length,
        //   blocksToAdd: blocksToAdd.length
        // })

        // 7. Update Redux state and database
        // First update message and add/update blocks
        if (blocksToAdd.length > 0) {
          await dispatch(updateMessageAndBlocksThunk(topic.id, messageUpdates, blocksToAdd))
        }

        if (blocksToUpdate.length > 0) {
          await dispatch(updateMessageAndBlocksThunk(topic.id, messageUpdates, blocksToUpdate))
        }

        // Then remove blocks if needed
        if (blockIdsToRemove.length > 0) {
          await dispatch(removeBlocksThunk(topic.id, messageId, blockIdsToRemove))
        }
      } catch (error) {
        logger.error('[editMessageBlocks] Failed to update message blocks:', error as Error)
      }
    },
    [dispatch, topic?.id]
  )

  /**
   * 在用户消息的主文本块被编辑后重新发送该消息。 / Resends a user message after its main text block has been edited.
   * Dispatches resendUserMessageWithEditThunk.
   */
  const resendUserMessageWithEdit = useCallback(
    async (message: Message, editedBlocks: MessageBlock[], assistant: Assistant) => {
      await editMessageBlocks(message.id, editedBlocks)

      const mainTextBlock = editedBlocks.find((block) => block.type === MessageBlockType.MAIN_TEXT)
      if (!mainTextBlock) {
        logger.error('[resendUserMessageWithEdit] Main text block not found in edited blocks')
        return
      }

      await restartTrace(message, mainTextBlock.content)

      const fileBlocks = editedBlocks.filter(
        (block) => block.type === MessageBlockType.FILE || block.type === MessageBlockType.IMAGE
      )

      const files = fileBlocks.map((block) => block.file).filter((file) => file !== undefined)

      const usage = await estimateUserPromptUsage({ content: mainTextBlock.content, files })
      const messageUpdates: Partial<Message> & Pick<Message, 'id'> = {
        id: message.id,
        updatedAt: new Date().toISOString(),
        usage
      }

      dispatch(newMessagesActions.updateMessage({ topicId: topic.id, messageId: message.id, updates: messageUpdates }))
      // 对于message的修改会在下面的thunk中保存
      await dispatch(resendUserMessageWithEditThunk(topic.id, message, assistant))
    },
    [dispatch, editMessageBlocks, topic.id]
  )

  /**
   * Removes a specific block from a message.
   */
  const removeMessageBlock = useCallback(
    async (messageId: string, blockIdToRemove: string) => {
      if (!topic?.id) {
        logger.error('[removeMessageBlock] Topic prop is not valid.')
        return
      }

      const state = store.getState()
      const message = state.messages.entities[messageId]
      if (!message || !message.blocks) {
        logger.error(`[removeMessageBlock] Message not found or has no blocks: ${messageId}`)
        return
      }

      const updatedBlocks = message.blocks.filter((blockId) => blockId !== blockIdToRemove)

      const messageUpdates: Partial<Message> & Pick<Message, 'id'> = {
        id: messageId,
        updatedAt: new Date().toISOString(),
        blocks: updatedBlocks
      }

      await dispatch(updateMessageAndBlocksThunk(topic.id, messageUpdates, []))
    },
    [dispatch, topic?.id]
  )

  return {
    displayCount,
    deleteMessage,
    deleteGroupMessages,
    editMessage,
    resendMessage,
    regenerateAssistantMessage,
    resendUserMessageWithEdit,
    appendAssistantResponse,
    createNewContext,
    clearTopicMessages,
    pauseMessages,
    resumeMessage,
    getTranslationUpdater,
    createTopicBranch,
    editMessageBlocks,
    removeMessageBlock
  }
}

// ===== f28 WP3（2026-11-02）：eureka 能力 → U0 桥端点接线 =====
// 口径（f28 I5 三处同源）：渲染层只做「能力 id → 桥端点」接线，不得自造回滚/压缩/分叉业务逻辑。
// 桥端点形状来自 modules/模块0_核适配层/u0_http_bridge.py 尾部新增路由：
//   POST /api/session/:sid/{revert|unrevert|summarize|fork}（compact 的核路由名 = summarize、对外能力 id = compact）
export type EurekaCapability = 'revert' | 'unrevert' | 'compact' | 'fork'

export type EurekaCapabilityTarget = {
  messageId?: string
  /**
   * fork 显式请求 id（「再次分叉」新 nonce 用）。缺省 = `ui-<messageId>` 确定性幂等；
   * 提供时 `X-Eureka-Request-Id` 与 `X-Eureka-Idempotency-Key` 必须同源（否则桥拒绝）。
   */
  requestId?: string
  /**
   * fork full 模式（无 messageID，body `{}`）：用于 legacy applied compaction（operation_id=null）
   * 的摘要入口。仅 fork 支持，且只在 messageId 缺省时显式生效；普通 fork 仍必须 messageId。
   */
  full?: boolean
}

export type EurekaCapabilityResult = { ok: boolean; status: number; data?: unknown }

const EUREKA_CAPABILITY_ENDPOINT: Record<EurekaCapability, string> = {
  revert: 'revert',
  unrevert: 'unrevert',
  compact: 'summarize',
  fork: 'fork'
}

const REQUIRES_MESSAGE_ID: ReadonlySet<EurekaCapability> = new Set(['revert', 'fork'])

/** UPC 回合键前缀（`round_<核 record.id>`，见 store/newMessage.ts rekeyMessage）。 */
const ROUND_MESSAGE_ID_PREFIX = 'round_'

/**
 * 渲染层消息 id → 核消息 id 归一（f28 C4-b/C4-c，2026-11-03 变更档
 * `20261103_模块8_f28回滚分叉id归一修复.md`）。
 * 回合键公式 = `round_<核 record.id>`，核 revert/fork 只接受 `msg*`；此处只剥前缀，
 * UI state / 展示 id 不变，其余形式原样透传。
 */
export function toKernelMessageId(messageId: string): string {
  const id = String(messageId ?? '')
  return id.startsWith(ROUND_MESSAGE_ID_PREFIX) ? id.slice(ROUND_MESSAGE_ID_PREFIX.length) : id
}

/** 桥 base 归一：去首尾空白与尾部斜杠（`http://x:8770///` → `http://x:8770`）。 */
export function normalizeEurekaBridgeBaseUrl(baseUrl: string | null | undefined): string {
  return String(baseUrl ?? '')
    .trim()
    .replace(/\/+$/, '')
}

/** 能力 id → 桥端点路径（不含 base）。revert/fork 必须提供 messageId。 */
export function capabilityPath(
  capability: EurekaCapability,
  sessionId: string,
  target?: EurekaCapabilityTarget
): string {
  if (!sessionId) {
    throw new Error(`[capabilityPath] sessionId 不得为空（capability=${capability}）`)
  }
  const endpoint = EUREKA_CAPABILITY_ENDPOINT[capability]
  if (!endpoint) {
    throw new Error(`[capabilityPath] 未登记能力 id: ${String(capability)}`)
  }
  // fork 允许显式 full（无 messageID）绕过；revert / 普通 fork 仍必须 messageId。
  const fullFork = capability === 'fork' && target?.full === true && !target?.messageId
  if (REQUIRES_MESSAGE_ID.has(capability) && !target?.messageId && !fullFork) {
    throw new Error(`[capabilityPath] 能力 ${capability} 必须提供 messageId`)
  }
  return `/api/session/${encodeURIComponent(sessionId)}/${endpoint}`
}

/**
 * f28 C6：fork 的稳定请求 id（同一消息重复点击收敛到同一子会话）。
 * 2026-12-11：可选 nonce —— 提供时返回 `ui-<messageId>-<nonce>` 作为「再次分叉」显式新建请求 id。
 */
export function eurekaForkRequestId(messageId: string, nonce?: string): string {
  return nonce ? `ui-${messageId}-${nonce}` : `ui-${messageId}`
}

/** f28 C6：fork 的 canonical 幂等键（格式与模块3.capability_keys 同源；尾段 = 同源 request id）。 */
export function eurekaForkIdempotencyKey(sessionId: string, messageId: string, nonce?: string): string {
  return `cap.fork:${sessionId}:${messageId}:${eurekaForkRequestId(messageId, nonce)}`
}

/**
 * full fork（无 messageID，body `{}`）的确定性请求 id。
 * bridge-safe：模块3 `capability_keys._segment` **禁止 request_id 含 ':'**，故用 `-` 分隔；
 * 默认确定性幂等，nonce → 新 request id（「再次分叉」显式新建）。
 */
export function eurekaForkFullRequestId(sessionId: string, nonce?: string): string {
  return nonce ? `ui-fork-full-${sessionId}-${nonce}` : `ui-fork-full-${sessionId}-default`
}

/**
 * full fork 的 canonical 幂等键：target 段固定 `session`（与桥 `_targets_for` 对无 messageID
 * fork 的既有规则一致），尾段 = **同源** request id（否则桥同源校验拒绝）。
 */
export function eurekaForkFullIdempotencyKey(sessionId: string, requestId: string): string {
  return `cap.fork:${sessionId}:session:${requestId}`
}

/**
 * 调用 U0 桥能力端点。失败不抛：HTTP 非 2xx / 网络错 / base 缺失 / 目标非法一律返回 `ok=false`。
 */
export async function callEurekaCapability(
  baseUrl: string,
  capability: EurekaCapability,
  sessionId: string,
  target: EurekaCapabilityTarget = {},
  fetchImpl: typeof fetch = fetch
): Promise<EurekaCapabilityResult> {
  const base = normalizeEurekaBridgeBaseUrl(baseUrl)
  if (!base) return { ok: false, status: 0 }

  const fullFork = capability === 'fork' && target.full === true && !target.messageId
  let path: string
  let body: Record<string, unknown> | undefined
  try {
    path = capabilityPath(capability, sessionId, target)
    if (fullFork) {
      // body 必须为 {}（不得带 messageID: null，避免服务端语义歧义）。
      body = {}
    } else if (REQUIRES_MESSAGE_ID.has(capability)) {
      body = { messageID: target.messageId }
    }
  } catch {
    return { ok: false, status: 0 }
  }

  const headers: Record<string, string> = {}
  if (body) headers['Content-Type'] = 'application/json'
  if (capability === 'fork') {
    if (fullFork) {
      // full fork：target 段固定 session（桥 _targets_for），request-id 与 idempotency key 同源。
      const requestId = target.requestId ?? eurekaForkFullRequestId(sessionId)
      headers['X-Eureka-Request-Id'] = requestId
      headers['X-Eureka-Idempotency-Key'] = eurekaForkFullIdempotencyKey(sessionId, requestId)
    } else if (target.messageId) {
      // 显式 requestId（再次分叉）优先；否则确定性默认。idempotency key 必须与该 request id 同源。
      const requestId = target.requestId ?? eurekaForkRequestId(target.messageId)
      headers['X-Eureka-Request-Id'] = requestId
      headers['X-Eureka-Idempotency-Key'] = `cap.fork:${sessionId}:${target.messageId}:${requestId}`
    }
  }

  try {
    const response = await fetchImpl(`${base}${path}`, {
      method: 'POST',
      headers: Object.keys(headers).length > 0 ? headers : undefined,
      body: body ? JSON.stringify(body) : undefined
    })
    let data: unknown
    try {
      const maybeJson = (response as { json?: () => Promise<unknown> }).json
      data = typeof maybeJson === 'function' ? await maybeJson.call(response) : undefined
    } catch {
      data = undefined
    }
    const status = Number(response.status) || 0
    return data === undefined ? { ok: Boolean(response.ok), status } : { ok: Boolean(response.ok), status, data }
  } catch {
    return { ok: false, status: 0 }
  }
}

/**
 * fork 可用性的纯逻辑 helper（禁用判据 / 错误透传 / child 解析 / nonce）已外移至
 * `@renderer/utils/forkAccessibility`（2026-12-11 叶 G）——组件与纯逻辑测试直接从该轻量
 * 模块 import，避免 renderer-browser 既有 `vi.mock` 面被迫扩名（AGENTS §4.8）。
 * 此处仅 re-export `extractForkChildId` 兼容既有调用方（如 useMessageOperations.f28 测试）。
 */
export { extractForkChildId } from '@renderer/utils/forkAccessibility'

/**
 * f28 C5（2026-11-03；2026-11-04 补 reload 持久化）：把桥能力**成功**结果投影为话题消息 metadata 标记，
 * 供 `useTopicState` 只读消费（agents 页回滚/分叉态的真实数据链）。
 * 只写既有 `messages` store（`updateMessage`）+ **UI 投影缓存**（localStorage），不新增 slice；失败不写。
 * 标记键 = `metadata.eurekaTopicState` + `eureka:topic-state:<topicId>`（见 `hooks/useTopicState.ts`）。
 */
export function writeTopicStateMarker(topicId: string | undefined, messageId: string, state: TopicSessionState): void {
  const message = store.getState().messages.entities[messageId]
  const resolvedTopicId = message?.topicId ?? topicId
  if (message) {
    const metadata = { ...(message.metadata ?? {}), [EUREKA_TOPIC_STATE_META_KEY]: state }
    store.dispatch(
      newMessagesActions.updateMessage({
        topicId: message.topicId,
        messageId,
        updates: { metadata }
      })
    )
  }
  // reload 后 messages store 未回填时，徽标由 localStorage 投影恢复（UI 投影缓存，非能力主存储）。
  // f28 W4-M2 Q5：按 topic 类型标注 scope——home 话题可在删除时回收，agent 会话只按 TTL 回收。
  writePersistedTopicState(resolvedTopicId, state, isAgentSessionTopicId(resolvedTopicId) ? 'agent' : 'home')
}

/** `unrevert` 成功：清除本话题全部 `metadata.eurekaTopicState` 标记 + UI 投影缓存。 */
export function clearTopicStateMarkers(topicId: string | undefined): void {
  if (!topicId) return
  const state = store.getState()
  for (const messageId of state.messages.messageIdsByTopic[topicId] ?? []) {
    const metadata = state.messages.entities[messageId]?.metadata
    if (!metadata?.[EUREKA_TOPIC_STATE_META_KEY]) continue
    const next = { ...metadata }
    delete next[EUREKA_TOPIC_STATE_META_KEY]
    store.dispatch(newMessagesActions.updateMessage({ topicId, messageId, updates: { metadata: next } }))
  }
  clearPersistedTopicState(topicId)
}

/**
 * topicId → 核 `ses_*` 会话 id 归一（与 loading 守卫 / eureka 能力同源）。
 * 实现已移至 `@renderer/hooks/useEurekaSessionId`（反应式）；此处再导出兼容既有调用方。
 */
export { resolveEurekaSessionId, useEurekaSessionId }

/**
 * eureka 能力动作 hook（f28 WP3）。
 * - base 取 `runtime.bridgeBaseURL`（无 base → 返回 `{ok:false}` 且不抛）。
 * - sessionId：`topicId` 为 agent-session topic 时取核 id 提示缓存（与 loading 守卫同源），否则按 `topicId` 直用。
 */
export function useEurekaCapabilityActions(topicId?: string) {
  const bridgeBaseUrl = useAppSelector((state) => state.runtime?.bridgeBaseURL ?? null)

  // 2026-12-10：改用反应式 sessionId（订阅 hint 版本，hint 后置到达即重算；首渲染不再冻结 ''）。
  const sessionId = useEurekaSessionId(topicId)

  const run = useCallback(
    async (capability: EurekaCapability, target?: EurekaCapabilityTarget): Promise<EurekaCapabilityResult> => {
      const base = normalizeEurekaBridgeBaseUrl(bridgeBaseUrl)
      if (!base || !sessionId) return { ok: false, status: 0 }
      return callEurekaCapability(base, capability, sessionId, target)
    },
    [bridgeBaseUrl, sessionId]
  )

  const revert = useCallback(
    async (messageId: string) => {
      const result = await run('revert', { messageId: toKernelMessageId(messageId) })
      if (result.ok) writeTopicStateMarker(topicId, messageId, 'revert')
      return result
    },
    [run, topicId]
  )
  const unrevert = useCallback(async () => {
    const result = await run('unrevert')
    if (result.ok) clearTopicStateMarkers(topicId)
    return result
  }, [run, topicId])
  const compact = useCallback(() => run('compact'), [run])
  const fork = useCallback(
    async (messageId: string, options?: { nonce?: string }) => {
      const kernelId = toKernelMessageId(messageId)
      // 默认 request id 保持确定性幂等（ui-<id>）；「再次分叉」传新 nonce → 新 request id → 新 child。
      const requestId = options?.nonce ? eurekaForkRequestId(kernelId, options.nonce) : undefined
      const result = await run('fork', { messageId: kernelId, requestId })
      if (result.ok) {
        writeTopicStateMarker(topicId, messageId, 'fork')
        // 2026-12-10：fork 成功 → 派发事件，左侧会话列表监听后 reload（不再「核有、列表无」）。
        // 解析不到 child id 时仍写 topic 标记但不派发（无法定位新会话，刷新无意义）。
        const childId = extractForkChildId(result.data)
        if (childId) {
          dispatchEurekaForkSessionCreated({ childId, sessionId: childId })
        }
      }
      return result
    },
    [run, topicId]
  )
  // 2026-12-11（叶 G）：full fork（无 messageID，body {}）——legacy applied compaction
  // （operation_id=null）摘要入口。默认确定性 request id 幂等；nonce → 新 child（再次分叉）。
  const forkFull = useCallback(
    async (options?: { nonce?: string }) => {
      const requestId = options?.nonce ? eurekaForkFullRequestId(sessionId, options.nonce) : undefined
      const result = await run('fork', { full: true, requestId })
      if (result.ok) {
        const childId = extractForkChildId(result.data)
        if (childId) {
          dispatchEurekaForkSessionCreated({ childId, sessionId: childId })
        }
      }
      return result
    },
    [run, sessionId]
  )

  return useMemo(() => ({ revert, unrevert, compact, fork, forkFull }), [compact, fork, forkFull, revert, unrevert])
}

export type UrslScopeKind = 'action' | 'turn' | 'checkpoint' | 'selection'
export type UrslPriority = 'normal' | 'preempt'
export type UrslUndoKind = 'action' | 'cognitive' | 'redo' | 'sparse' | 'terminal'
export type UrslPolicyMode = 'in_place' | 'branch'
export type UrslConfirmation = 'none' | 'on_anchor' | 'on_public'

export interface UrslCheckpointRef {
  seq: number
  root: string
}

export interface UrslUndoOptions {
  kind?: UrslUndoKind
  scope?: {
    kind: UrslScopeKind
    ref?: string | UrslCheckpointRef | null
    paths?: string[] | null
  }
  priority?: UrslPriority
  mode?: UrslPolicyMode
  allowPartial?: boolean
  confirmation?: UrslConfirmation
  policyVersion?: string
  requestId?: string
}

export interface UrslRecoveryOptions {
  reason?: 'health' | 'invariant' | 'incident' | 'operator'
  authority?: 'guard' | 'operator' | 'agent' | 'human'
  target?: 'last_safe' | UrslCheckpointRef
  quarantine?: boolean
  allowPartial?: boolean
  rtoTargetMs?: number | null
  policyVersion?: string
  requestId?: string
}

export interface UrslResidualView {
  kind: string
  disposition: string
  ref: string
  description: string
  compensable: boolean
}

export interface UrslQuarantineView {
  applied: boolean
  branchId: string
  checkpoints: string[]
}

export interface UrslReceiptView {
  version: string
  profile: 'undo' | 'recovery'
  receiptId: string | null
  verdict: string | null
  status: string | null
  coverage: string | null
  cancelled: boolean
  preempted: boolean
  applied: string[]
  conflict: unknown[]
  skipped: unknown[]
  residuals: UrslResidualView[]
  outOfScope: UrslResidualView[]
  undecidable: string[]
  target: { seq: number; root: string; coverage: string | null } | null
  quarantine: UrslQuarantineView | null
  rtoMs: number | null
  sa: number | null
}

export interface UrslBlockedView {
  reason: string
  evidence?: unknown
  requestId: string | null
}

export interface UrslActionResult {
  ok: boolean
  status: number
  view: UrslReceiptView | null
  blocked: UrslBlockedView | null
  error?: 'no_bridge' | 'no_session' | 'invalid_intent' | 'network' | 'http' | 'invalid_response'
}

interface UrslHttpResult {
  ok: boolean
  status: number
  data?: unknown
}

export const URSL_POLICY_VERSION = 'ursl.ui/1'

const UNDO_RECEIPT_VERSION = 'eureka.undo.receipt/1'
const RECOVERY_RECEIPT_VERSION = 'eureka.recovery.receipt/1'
const BLOCKED_VERSION = 'eureka.undo.blocked/1'

const URSL_RECEIPT_VERSIONS = new Set([UNDO_RECEIPT_VERSION, RECOVERY_RECEIPT_VERSION])
const URSL_ALL_VERSIONS = new Set([...URSL_RECEIPT_VERSIONS, BLOCKED_VERSION])

function asRecord(value: unknown): Record<string, unknown> | null {
  return value !== null && typeof value === 'object' && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null
}

function asString(value: unknown): string | null {
  return typeof value === 'string' && value.length > 0 ? value : null
}

function asStringList(value: unknown): string[] {
  return Array.isArray(value) ? value.filter((item): item is string => typeof item === 'string') : []
}

function asUnknownList(value: unknown): unknown[] {
  return Array.isArray(value) ? value : []
}

function asFiniteNumber(value: unknown): number | null {
  return typeof value === 'number' && Number.isFinite(value) ? value : null
}

export function newUrslRequestId(): string {
  const cryptoApi = globalThis.crypto
  if (cryptoApi && typeof cryptoApi.randomUUID === 'function') {
    return `ui-${cryptoApi.randomUUID()}`
  }
  return `ui-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`
}

function defaultModeForKind(kind: UrslUndoKind): UrslPolicyMode {
  if (kind === 'cognitive' || kind === 'redo') return 'branch'
  return 'in_place'
}

export function buildUrslUndoIntent(sessionId: string, options: UrslUndoOptions = {}): Record<string, unknown> {
  if (!sessionId) throw new Error('buildUrslUndoIntent: sessionId 不得为空')
  const scope = options.scope ?? { kind: 'turn' as const, ref: null, paths: null }
  const kind = options.kind ?? (scope.kind === 'selection' ? 'sparse' : 'action')

  if (scope.kind === 'selection') {
    if (!Array.isArray(scope.paths) || scope.paths.length === 0) {
      throw new Error('buildUrslUndoIntent: selection 必须提供非空 paths')
    }
  }
  if (scope.kind === 'checkpoint') {
    const ref = asRecord(scope.ref)
    if (!ref || !Number.isInteger(ref.seq) || !asString(ref.root)) {
      throw new Error('buildUrslUndoIntent: checkpoint.ref 必须是 {seq, root}')
    }
  }
  if ((scope.kind === 'action' || kind === 'redo' || kind === 'terminal') && !asString(scope.ref)) {
    throw new Error('buildUrslUndoIntent: action/redo/terminal 必须提供 scope.ref')
  }
  if ((kind === 'redo' || kind === 'terminal') && scope.kind !== 'action') {
    throw new Error(`buildUrslUndoIntent: kind=${kind} 必须使用 scope.kind=action`)
  }

  return {
    v: 'eureka.undo.intent/1',
    request_id: options.requestId ?? newUrslRequestId(),
    actor: 'human',
    session_id: sessionId,
    kind,
    scope: {
      kind: scope.kind,
      ref: scope.ref ?? null,
      paths: scope.paths ?? null
    },
    policy: {
      version: options.policyVersion ?? URSL_POLICY_VERSION,
      mode: options.mode ?? defaultModeForKind(kind),
      allow_partial: Boolean(options.allowPartial),
      confirmation: options.confirmation ?? 'none',
      priority: options.priority ?? 'normal',
      max_latency_ms: 0
    }
  }
}

// W91 补丁 A（2026-12-02）：人类手动撤销携带 allow_partial。
// 仅限 UI 人类点击路径使用——自动化/agent 路径仍走 buildUrslUndoIntent 默认
// （allow_partial=false），不得复用本 helper。actor 恒为 'human'（buildUrslUndoIntent 已固定），
// 满足 compiler `_safe` 的 `partial ∧ allow_partial ∧ actor=human` 放行条件（compiler.py:411-417）。
// scope 与 allow_partial 在此强制，extra 仅可补充 priority/mode 等非安全项。
export function humanTurnUndoOptions(extra?: Partial<UrslUndoOptions>): UrslUndoOptions {
  return {
    ...extra,
    scope: { kind: 'turn', ref: null, paths: null },
    allowPartial: true
  }
}

export function humanCheckpointUndoOptions(
  ref: UrslCheckpointRef,
  extra?: Partial<UrslUndoOptions>
): UrslUndoOptions {
  return {
    ...extra,
    scope: { kind: 'checkpoint', ref, paths: null },
    allowPartial: true
  }
}

export function buildUrslRecoveryIntent(sessionId: string, options: UrslRecoveryOptions = {}): Record<string, unknown> {
  if (!sessionId) throw new Error('buildUrslRecoveryIntent: sessionId 不得为空')
  const target = options.target ?? 'last_safe'
  if (target !== 'last_safe') {
    const ref = asRecord(target)
    if (!ref || !Number.isInteger(ref.seq) || !asString(ref.root)) {
      throw new Error('buildUrslRecoveryIntent: target 必须是 last_safe 或 {seq, root}')
    }
  }
  return {
    v: 'eureka.recovery.intent/1',
    request_id: options.requestId ?? newUrslRequestId(),
    actor: 'human',
    session_id: sessionId,
    reason: options.reason ?? 'operator',
    authority: options.authority ?? 'human',
    target,
    quarantine: Boolean(options.quarantine),
    policy: {
      version: options.policyVersion ?? URSL_POLICY_VERSION,
      allow_partial: Boolean(options.allowPartial),
      rto_target_ms: options.rtoTargetMs ?? null
    }
  }
}

export function urslUndoPath(sessionId: string): string {
  if (!sessionId) throw new Error('urslUndoPath: sessionId 不得为空')
  return `/api/session/${encodeURIComponent(sessionId)}/undo`
}

export function urslRecoveryPath(sessionId: string): string {
  if (!sessionId) throw new Error('urslRecoveryPath: sessionId 不得为空')
  return `/api/session/${encodeURIComponent(sessionId)}/recovery`
}

/** 用户消息撤回端点（撤回该用户消息及其后全部）；bridge 组合内核会话截断 + 可选 artifact 腿。 */
export function urslRewindPath(sessionId: string): string {
  if (!sessionId) throw new Error('urslRewindPath: sessionId 不得为空')
  return `/api/session/${encodeURIComponent(sessionId)}/rewind`
}

/**
 * 撤销用内核 sessionId（`ses_*`），刷新历史用 cherry sessionId（`agent-session:<cherry>` 去前缀）。
 * 二者不可混用：rewind 走内核 id，`clearSessionDirty` / `loadAgentSessionMessagesThunk` 走 cherry id。
 */
export function resolveAgentCherrySessionIdFromTopic(topicId: string | undefined): string | null {
  if (!topicId || !isAgentSessionTopicId(topicId)) return null
  return extractAgentSessionIdFromTopicId(topicId) || null
}

export function extractUrslPayload(data: unknown): Record<string, unknown> | null {
  const record = asRecord(data)
  if (!record) return null
  if (asString(record.v) && URSL_ALL_VERSIONS.has(String(record.v))) return record
  for (const key of ['data', 'result', 'receipt', 'recovery_receipt', 'blocked'] as const) {
    const nested = asRecord(record[key])
    if (nested && asString(nested.v) && URSL_ALL_VERSIONS.has(String(nested.v))) return nested
  }
  return null
}

function toResidualView(value: unknown): UrslResidualView | null {
  const record = asRecord(value)
  if (!record) return null
  return {
    kind: asString(record.kind) ?? 'COG',
    disposition: asString(record.disposition) ?? 'IN_SCOPE_UNRESOLVED',
    ref: asString(record.ref) ?? '',
    description: asString(record.description) ?? '',
    compensable: record.compensable === true
  }
}

function toResidualList(value: unknown): UrslResidualView[] {
  return asUnknownList(value)
    .map(toResidualView)
    .filter((item): item is UrslResidualView => item !== null)
}

export function extractUrslBlocked(data: unknown): UrslBlockedView | null {
  const payload = extractUrslPayload(data)
  if (!payload || payload.v !== BLOCKED_VERSION) return null
  return {
    reason: asString(payload.reason) ?? 'unknown',
    evidence: payload.evidence,
    requestId: asString(payload.request_id)
  }
}

export function toUrslReceiptView(data: unknown): UrslReceiptView | null {
  const payload = extractUrslPayload(data)
  if (!payload) return null
  const version = String(payload.v)
  if (!URSL_RECEIPT_VERSIONS.has(version)) return null
  const profile: 'undo' | 'recovery' = version === RECOVERY_RECEIPT_VERSION ? 'recovery' : 'undo'
  const targetRecord = asRecord(payload.target)
  const quarantineRecord = asRecord(payload.quarantine)
  const target =
    targetRecord && Number.isInteger(targetRecord.seq) && asString(targetRecord.root)
      ? {
          seq: Number(targetRecord.seq),
          root: String(targetRecord.root),
          coverage: asString(targetRecord.coverage)
        }
      : null
  const quarantine =
    quarantineRecord && typeof quarantineRecord.applied === 'boolean'
      ? {
          applied: quarantineRecord.applied,
          branchId: asString(quarantineRecord.branch_id) ?? '',
          checkpoints: asStringList(quarantineRecord.checkpoints)
        }
      : null
  return {
    version,
    profile,
    receiptId: asString(payload.receipt_id),
    verdict: asString(payload.verdict),
    status: asString(payload.status),
    coverage: asString(payload.coverage),
    cancelled: payload.cancelled === true,
    preempted: payload.preempted === true,
    applied: asStringList(payload.applied),
    conflict: asUnknownList(payload.conflict),
    skipped: asUnknownList(payload.skipped),
    residuals: toResidualList(payload.residuals),
    outOfScope: toResidualList(payload.out_of_scope),
    undecidable: asStringList(payload.undecidable),
    target,
    quarantine,
    rtoMs: profile === 'recovery' ? asFiniteNumber(payload.rto_ms) : null,
    sa: profile === 'recovery' ? asFiniteNumber(payload.sa) : null
  }
}

export function interpretUrslResponse(response: UrslHttpResult): UrslActionResult {
  const blocked = extractUrslBlocked(response.data)
  if (blocked) {
    return { ok: true, status: response.status, view: null, blocked }
  }
  const view = toUrslReceiptView(response.data)
  if (view) {
    return { ok: true, status: response.status, view, blocked: null }
  }
  return {
    ok: false,
    status: response.status,
    view: null,
    blocked: null,
    error: response.ok ? 'invalid_response' : 'http'
  }
}

async function callUrslHttp(
  baseUrl: string | null | undefined,
  path: string,
  payload: Record<string, unknown>,
  fetchImpl: typeof fetch
): Promise<UrslHttpResult> {
  const base = normalizeEurekaBridgeBaseUrl(baseUrl)
  if (!base) return { ok: false, status: 0, data: undefined }
  try {
    const response = await fetchImpl(`${base}${path}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    })
    let data: unknown
    try {
      const maybeJson = (response as { json?: () => Promise<unknown> }).json
      data = typeof maybeJson === 'function' ? await maybeJson.call(response) : undefined
    } catch {
      data = undefined
    }
    const status = Number(response.status) || 0
    return data === undefined ? { ok: Boolean(response.ok), status } : { ok: Boolean(response.ok), status, data }
  } catch {
    return { ok: false, status: 0, data: undefined }
  }
}

export async function callUrslUndo(
  baseUrl: string | null | undefined,
  sessionId: string,
  options: UrslUndoOptions = {},
  fetchImpl: typeof fetch = fetch
): Promise<UrslActionResult> {
  if (!normalizeEurekaBridgeBaseUrl(baseUrl)) {
    return { ok: false, status: 0, view: null, blocked: null, error: 'no_bridge' }
  }
  if (!sessionId) {
    return { ok: false, status: 0, view: null, blocked: null, error: 'no_session' }
  }
  let intent: Record<string, unknown>
  try {
    intent = buildUrslUndoIntent(sessionId, options)
  } catch {
    return { ok: false, status: 0, view: null, blocked: null, error: 'invalid_intent' }
  }
  const response = await callUrslHttp(baseUrl, urslUndoPath(sessionId), intent, fetchImpl)
  if (!response.ok && response.status === 0) {
    return { ok: false, status: 0, view: null, blocked: null, error: 'network' }
  }
  return interpretUrslResponse(response)
}

export async function callUrslRecovery(
  baseUrl: string | null | undefined,
  sessionId: string,
  options: UrslRecoveryOptions = {},
  fetchImpl: typeof fetch = fetch
): Promise<UrslActionResult> {
  if (!normalizeEurekaBridgeBaseUrl(baseUrl)) {
    return { ok: false, status: 0, view: null, blocked: null, error: 'no_bridge' }
  }
  if (!sessionId) {
    return { ok: false, status: 0, view: null, blocked: null, error: 'no_session' }
  }
  let intent: Record<string, unknown>
  try {
    intent = buildUrslRecoveryIntent(sessionId, options)
  } catch {
    return { ok: false, status: 0, view: null, blocked: null, error: 'invalid_intent' }
  }
  const response = await callUrslHttp(baseUrl, urslRecoveryPath(sessionId), intent, fetchImpl)
  if (!response.ok && response.status === 0) {
    return { ok: false, status: 0, view: null, blocked: null, error: 'network' }
  }
  return interpretUrslResponse(response)
}

/**
 * 用户消息撤回（AM）：POST /api/session/:sid/rewind {request_id, before_message_id}。
 * 桥返回 `eureka.undo.receipt/1`（或 `eureka.undo.blocked/1`）——复用 `interpretUrslResponse`
 * 解析，与既有收据/blocked 面板兼容。失败不抛，返回 ok=false 三态。
 */
export async function callUrslRewind(
  baseUrl: string | null | undefined,
  sessionId: string,
  beforeMessageId: string,
  fetchImpl: typeof fetch = fetch
): Promise<UrslActionResult> {
  if (!normalizeEurekaBridgeBaseUrl(baseUrl)) {
    return { ok: false, status: 0, view: null, blocked: null, error: 'no_bridge' }
  }
  if (!sessionId) {
    return { ok: false, status: 0, view: null, blocked: null, error: 'no_session' }
  }
  const before = String(beforeMessageId ?? '').trim()
  if (!before) {
    return { ok: false, status: 0, view: null, blocked: null, error: 'invalid_intent' }
  }
  const payload = { request_id: newUrslRequestId(), before_message_id: before }
  const response = await callUrslHttp(baseUrl, urslRewindPath(sessionId), payload, fetchImpl)
  if (!response.ok && response.status === 0) {
    return { ok: false, status: 0, view: null, blocked: null, error: 'network' }
  }
  return interpretUrslResponse(response)
}

export function useUrslUndoActions(topicId?: string) {
  const dispatch = useAppDispatch()
  const bridgeBaseUrl = useAppSelector((state) => state.runtime?.bridgeBaseURL ?? null)
  // 2026-12-10：改用反应式 sessionId（同 useEurekaSessionId；hint 后置到达即重算）。
  const sessionId = useEurekaSessionId(topicId)

  const [lastReceipt, setLastReceipt] = useState<UrslReceiptView | null>(null)
  const [lastBlocked, setLastBlocked] = useState<UrslBlockedView | null>(null)

  const applyResult = useCallback((result: UrslActionResult) => {
    if (result.view) {
      setLastReceipt(result.view)
      setLastBlocked(null)
    } else if (result.blocked) {
      setLastBlocked(result.blocked)
      setLastReceipt(null)
    }
    return result
  }, [])

  const undo = useCallback(
    async (options: UrslUndoOptions = {}) => {
      const result = await callUrslUndo(bridgeBaseUrl, sessionId, options)
      return applyResult(result)
    },
    [applyResult, bridgeBaseUrl, sessionId]
  )

  const redo = useCallback(
    async (receiptId: string) => {
      if (!receiptId) {
        return { ok: false, status: 0, view: null, blocked: null, error: 'invalid_intent' } as UrslActionResult
      }
      return undo({ kind: 'redo', scope: { kind: 'action', ref: receiptId, paths: null }, mode: 'branch' })
    },
    [undo]
  )

  const recovery = useCallback(
    async (options: UrslRecoveryOptions = {}) => {
      const result = await callUrslRecovery(bridgeBaseUrl, sessionId, options)
      return applyResult(result)
    },
    [applyResult, bridgeBaseUrl, sessionId]
  )

  const reset = useCallback(() => {
    setLastReceipt(null)
    setLastBlocked(null)
  }, [])

  // AM 用户消息撤回：成功后按 cherry id 刷新历史（undo 走内核 ses_*，刷新走 cherry id，不可混用）。
  const refreshHistoryAfterRewind = useCallback(async () => {
    const cherrySessionId = resolveAgentCherrySessionIdFromTopic(topicId)
    if (!cherrySessionId) return
    try {
      await window.api.agentSessionStream.clearSessionDirty(cherrySessionId)
      await dispatch(loadAgentSessionMessagesThunk(cherrySessionId))
    } catch (error) {
      logger.warn('useUrslUndoActions: refresh history after rewind failed', {
        cherrySessionId,
        error: String(error)
      })
    }
  }, [dispatch, topicId])

  const rewind = useCallback(
    async (beforeMessageId: string) => {
      const result = await callUrslRewind(bridgeBaseUrl, sessionId, beforeMessageId)
      const applied = applyResult(result)
      if (result.ok && result.view) {
        await refreshHistoryAfterRewind()
      }
      return applied
    },
    [applyResult, bridgeBaseUrl, refreshHistoryAfterRewind, sessionId]
  )

  return useMemo(
    () => ({ undo, redo, recovery, rewind, reset, lastReceipt, lastBlocked }),
    [lastBlocked, lastReceipt, recovery, redo, reset, rewind, undo]
  )
}

export const useTopicMessages = (topicId: string) => {
  return useAppSelector((state) => selectMessagesForTopic(state, topicId))
}

export const useTopicLoading = (topic: Topic) => {
  return useAppSelector((state) => selectNewTopicLoading(state, topic.id))
}
