import { loggerService } from '@logger'
import { autoRenameTopic } from '@renderer/hooks/useTopic'
import i18n from '@renderer/i18n'
import { EVENT_NAMES, EventEmitter } from '@renderer/services/EventService'
import { NotificationService } from '@renderer/services/NotificationService'
import { estimateMessagesUsage } from '@renderer/services/TokenService'
import { isTodoWriteBlock, updateOneBlock } from '@renderer/store/messageBlock'
import { selectMessagesForTopic } from '@renderer/store/newMessage'
import { newMessagesActions } from '@renderer/store/newMessage'
import { toolPermissionsActions } from '@renderer/store/toolPermissions'
import type { Assistant } from '@renderer/types'
import { ERROR_I18N_KEY_REQUEST_TIMEOUT, ERROR_I18N_KEY_STREAM_PAUSED } from '@renderer/types/error'
import type {
  MessageBlock,
  PlaceholderMessageBlock,
  Response,
  ThinkingMessageBlock,
  ToolMessageBlock
} from '@renderer/types/newMessage'
import { AssistantMessageStatus, MessageBlockStatus, MessageBlockType } from '@renderer/types/newMessage'
import { uuid } from '@renderer/utils'
import { isAgentSessionTopicId } from '@renderer/utils/agentSession'
import { trackTokenUsage } from '@renderer/utils/analytics'
import { isAbortError, isTimeoutError, serializeError } from '@renderer/utils/error'
import { createBaseMessageBlock, createErrorBlock } from '@renderer/utils/messageUtils/create'
import { findAllBlocks, getMainTextContent } from '@renderer/utils/messageUtils/find'
import { isFocused, isOnHomePage } from '@renderer/utils/window'
import type { AISDKError } from 'ai'
import { NoOutputGeneratedError } from 'ai'

import type { BlockManager } from '../BlockManager'

const logger = loggerService.withContext('BaseCallbacks')
interface BaseCallbacksDependencies {
  blockManager: BlockManager
  dispatch: any
  getState: any
  topicId: string
  assistantMsgId: string
  saveUpdatesToDB: any
  assistant: Assistant
  getCurrentThinkingInfo?: () => { blockId: string | null; millsec: number }
  flushPendingText?: () => Promise<void>
}

export const createBaseCallbacks = (deps: BaseCallbacksDependencies) => {
  const {
    blockManager,
    dispatch,
    getState,
    topicId,
    assistantMsgId,
    saveUpdatesToDB,
    assistant,
    getCurrentThinkingInfo,
    flushPendingText
  } = deps

  const startTime = Date.now()
  const notificationService = NotificationService.getInstance()

  // T9-I.2 E18 R2：rekey 后消息 id 活引用化——解构捕获的 assistantMsgId 是字符串
  // 拷贝（callbacks/index.ts:25），rekey 发生在工厂调用之后（流中），工厂级一次性
  // 解析无法覆盖；所有消费位点在每次回调触发时经 blockManager.resolveMessageId
  // 解析（与块级 resolveBlockId 对称；i1_recon §四 R2）。
  const resolveMsgId = (): string => blockManager.resolveMessageId(assistantMsgId)

  // 通用的 block 查找函数
  const findBlockIdForCompletion = (message?: any) => {
    // 优先使用 BlockManager 中的 activeBlockInfo
    const activeBlockInfo = blockManager.activeBlockInfo

    if (activeBlockInfo) {
      return activeBlockInfo.id
    }

    // 如果没有活跃的block，从message中查找最新的block作为备选
    const targetMessage = message || getState().messages.entities[resolveMsgId()]
    if (targetMessage) {
      const allBlocks = findAllBlocks(targetMessage)
      if (allBlocks.length > 0) {
        return allBlocks[allBlocks.length - 1].id // 返回最新的block
      }
    }

    // 最后的备选方案：从 blockManager 获取占位符块ID
    return blockManager.initialPlaceholderBlockId
  }

  /**
   * Mark all remaining non-completed todos as completed when stream ends,
   * since the model will no longer update them.
   */
  const cleanupInProgressTodos = (): string[] => {
    const currentMessage = getState().messages.entities[resolveMsgId()]
    if (!currentMessage) return []

    const allBlockRefs = findAllBlocks(currentMessage)
    const blockState = getState().messageBlocks
    const cleanedBlockIds: string[] = []

    for (const blockRef of allBlockRefs) {
      const block = blockState.entities[blockRef.id]
      if (!isTodoWriteBlock(block)) continue

      const toolResponse = block.metadata.rawMcpToolResponse
      const todos = toolResponse.arguments.todos
      if (!todos.some((todo) => todo.status !== 'completed')) continue

      const updatedTodos = todos.map((todo) =>
        todo.status !== 'completed' ? { ...todo, status: 'completed' as const } : todo
      )

      dispatch(
        updateOneBlock({
          id: block.id,
          changes: {
            metadata: {
              ...block.metadata,
              rawMcpToolResponse: {
                ...toolResponse,
                arguments: { todos: updatedTodos }
              }
            }
          }
        })
      )
      cleanedBlockIds.push(block.id)
    }

    return cleanedBlockIds
  }

  return {
    onLLMResponseCreated: async () => {
      const baseBlock = createBaseMessageBlock(resolveMsgId(), MessageBlockType.UNKNOWN, {
        status: MessageBlockStatus.PROCESSING
      })
      await blockManager.handleBlockTransition(baseBlock as PlaceholderMessageBlock, MessageBlockType.UNKNOWN)
    },

    onError: async (error: AISDKError) => {
      logger.debug('onError', error)
      if (NoOutputGeneratedError.isInstance(error)) {
        return
      }
      const isErrorTypeAbort = isAbortError(error)
      const isErrorTypeTimeout = isTimeoutError(error)
      const serializableError = serializeError(error)
      if (isErrorTypeAbort) {
        serializableError.i18nKey = ERROR_I18N_KEY_STREAM_PAUSED
      } else if (isErrorTypeTimeout) {
        serializableError.i18nKey = ERROR_I18N_KEY_REQUEST_TIMEOUT
      }

      const duration = Date.now() - startTime
      // 发送错误通知（除了中止错误）
      if (!isErrorTypeAbort) {
        const timeOut = duration > 30 * 1000
        if ((!isOnHomePage() && timeOut) || (!isFocused() && timeOut)) {
          await notificationService.send({
            id: uuid(),
            type: 'error',
            title: i18n.t('notification.assistant'),
            message: serializableError.message ?? '',
            silent: false,
            timestamp: Date.now(),
            source: 'assistant'
          })
        }
      }

      const possibleBlockId = findBlockIdForCompletion()

      // F20 B6-3d F-1（error 归属类型守卫，2026-10-07，变更档 20261007_模块8_F20B63d渲染回调修复.md）：
      // 目标块为 SUBAGENT 委派块时跳过终态化——委派块生命周期归 subagentCallbacks /
      // delegationAbort / E2 写者分权表管辖，D_div 误收敛（turnConvergenceSentinel 15s
      // 静默+父 idle）或频道 error 事件不得把活体委派块翻 error（B6-3c §二确证：
      // SUBAGENT 块唯一 error 写者 = 本腿无类型守卫，store-only 写致 WAL 仅 writing 版）。
      // 守卫最小化：仅拦 SUBAGENT 类型；不动哨兵（F-2 另批）；STREAMING 批量腿（块状态
      // 恒不命中）与 TOOL 腿（类型限定）零变化；onError 其余面（消息级 error / error 块）不变。
      let errorTargetBlockId: string | null = null
      if (possibleBlockId) {
        const targetBlock = getState().messageBlocks.entities[possibleBlockId] as MessageBlock | undefined
        if (targetBlock?.type === MessageBlockType.SUBAGENT) {
          logger.info('F20 B6-3d F-1: onError skipped SUBAGENT delegation block (delegation writers own lifecycle)', {
            blockId: possibleBlockId,
            topicId,
            abort: isErrorTypeAbort
          })
        } else {
          errorTargetBlockId = possibleBlockId
        }
      }

      if (errorTargetBlockId) {
        await flushPendingText?.()
        // 更改上一个block的状态为ERROR/PAUSED
        const changes: Partial<ThinkingMessageBlock> = {
          status: isErrorTypeAbort ? MessageBlockStatus.PAUSED : MessageBlockStatus.ERROR
        }
        // 如果是 thinking block，保留实际思考时间
        if (blockManager.lastBlockType === MessageBlockType.THINKING) {
          const thinkingInfo = getCurrentThinkingInfo?.()
          if (thinkingInfo?.blockId === errorTargetBlockId && thinkingInfo?.millsec && thinkingInfo.millsec > 0) {
            changes.thinking_millsec = thinkingInfo.millsec
          }
        }
        blockManager.smartBlockUpdate(errorTargetBlockId, changes, blockManager.lastBlockType!, true)
      }

      // Fix: 更新所有仍处于 STREAMING 状态的 blocks 为 PAUSED/ERROR
      // 这修复了停止回复时思考计时器继续运行的问题
      const currentMessage = getState().messages.entities[resolveMsgId()]
      const updatedBlockIds: string[] = []
      if (currentMessage) {
        const allBlockRefs = findAllBlocks(currentMessage)
        const blockState = getState().messageBlocks
        // 获取当前思考信息（如果有），用于保留实际思考时间
        const thinkingInfo = getCurrentThinkingInfo?.()
        for (const blockRef of allBlockRefs) {
          const block = blockState.entities[blockRef.id]
          if (!block) continue

          // 更新非 possibleBlockId 的 STREAMING blocks（possibleBlockId 已在上面处理）
          // 跳过 TOOL 类型 blocks，它们在下面的 tool block 分支中统一处理
          if (
            block.id !== possibleBlockId &&
            block.status === MessageBlockStatus.STREAMING &&
            block.type !== MessageBlockType.TOOL
          ) {
            const changes: Partial<ThinkingMessageBlock> = {
              status: isErrorTypeAbort ? MessageBlockStatus.PAUSED : MessageBlockStatus.ERROR
            }
            if (
              block.type === MessageBlockType.THINKING &&
              thinkingInfo?.blockId === block.id &&
              thinkingInfo?.millsec &&
              thinkingInfo.millsec > 0
            ) {
              changes.thinking_millsec = thinkingInfo.millsec
            }
            dispatch(updateOneBlock({ id: block.id, changes }))
            updatedBlockIds.push(block.id)
          }

          // Fix: 更新所有仍处于非完成状态的 tool blocks 的 rawMcpToolResponse.status
          // 当用户点击停止时，tool blocks 的 UI 状态依赖 rawMcpToolResponse.status，
          // 而不是 MessageBlockStatus，所以需要单独更新
          if (block.type === MessageBlockType.TOOL) {
            const toolBlock = block as ToolMessageBlock
            const toolResponse = toolBlock.metadata?.rawMcpToolResponse
            const toolStatus = toolResponse?.status
            if (
              toolResponse &&
              toolStatus &&
              toolStatus !== 'done' &&
              toolStatus !== 'error' &&
              toolStatus !== 'cancelled'
            ) {
              dispatch(
                updateOneBlock({
                  id: block.id,
                  changes: {
                    status: isErrorTypeAbort ? MessageBlockStatus.PAUSED : MessageBlockStatus.ERROR,
                    metadata: {
                      ...toolBlock.metadata,
                      rawMcpToolResponse: {
                        ...toolResponse,
                        status: isErrorTypeAbort ? 'cancelled' : 'error'
                      }
                    }
                  }
                })
              )
              updatedBlockIds.push(block.id)
            }
          }
        }
      }

      // Clean up pending/submitting tool permission requests from this stream.
      // Preserve 'invoking' entries as they may belong to concurrent streams.
      dispatch(toolPermissionsActions.clearPending())

      // Mark in_progress todos as completed since stream ended
      const todoCleanupIds = cleanupInProgressTodos()
      updatedBlockIds.push(...todoCleanupIds)

      // 用户主动停止（abort）是正常操作：仅呈现 PAUSED 状态，不渲染错误块，
      // 避免弹出 "Request was aborted" 惊悚错误信息。
      if (!isErrorTypeAbort) {
        const errorBlock = createErrorBlock(resolveMsgId(), serializableError, { status: MessageBlockStatus.SUCCESS })
        await blockManager.handleBlockTransition(errorBlock, MessageBlockType.ERROR)
      }
      const messageErrorUpdate = {
        status: isErrorTypeAbort ? AssistantMessageStatus.SUCCESS : AssistantMessageStatus.ERROR
      }
      dispatch(
        newMessagesActions.updateMessage({
          topicId,
          messageId: resolveMsgId(),
          updates: messageErrorUpdate
        })
      )

      // 从更新后的 state 中获取需要持久化的 blocks
      const blocksToSave = updatedBlockIds
        .map((id) => getState().messageBlocks.entities[id])
        .filter(Boolean) as MessageBlock[]
      await saveUpdatesToDB(resolveMsgId(), topicId, messageErrorUpdate, blocksToSave)

      void EventEmitter.emit(EVENT_NAMES.MESSAGE_COMPLETE, {
        id: resolveMsgId(),
        topicId,
        status: isErrorTypeAbort ? 'pause' : 'error',
        error: error.message
      })
    },

    onComplete: async (status: AssistantMessageStatus, response?: Response) => {
      if (status === 'success') {
        await flushPendingText?.()
      }

      const finalStateOnComplete = getState()
      const finalAssistantMsg = finalStateOnComplete.messages.entities[resolveMsgId()]

      if (status === 'success' && finalAssistantMsg) {
        const userMsgId = finalAssistantMsg.askId
        const orderedMsgs = selectMessagesForTopic(finalStateOnComplete, topicId)
        const userMsgIndex = orderedMsgs.findIndex((m) => m.id === userMsgId)
        const contextForUsage = userMsgIndex !== -1 ? orderedMsgs.slice(0, userMsgIndex + 1) : []
        const finalContextWithAssistant = [...contextForUsage, finalAssistantMsg]

        const possibleBlockId = findBlockIdForCompletion(finalAssistantMsg)

        // R12 案2 (a) 承 F20 B6-3d F-1（2026-10-11）：目标块为 SUBAGENT 委派块时跳过
        // legacy 'success' finalize——委派块生命周期归 subagentCallbacks / delegationAbort /
        // E2 写者分权表管辖（与 onError 侧同款类型守卫；F19 R2 :492-497 已知污染面：
        // 「stream 收尾 findBlockIdForCompletion 命中 activeBlockInfo / 末块时以 legacy
        // 'success' finalize」污染第三态）。补产展示流自收口（R12 案2 a）经本路径收尾，
        // 末块即 restored 委派卡 ⇒ 无守卫时第三态被写 success。
        const completionTargetBlock = possibleBlockId
          ? (getState().messageBlocks.entities[possibleBlockId] as MessageBlock | undefined)
          : undefined
        if (possibleBlockId && completionTargetBlock?.type === MessageBlockType.SUBAGENT) {
          logger.info('R12 案2: onComplete skipped SUBAGENT delegation block (delegation writers own lifecycle)', {
            blockId: possibleBlockId,
            topicId
          })
        } else if (possibleBlockId) {
          const changes = {
            status: MessageBlockStatus.SUCCESS
          }
          blockManager.smartBlockUpdate(possibleBlockId, changes, blockManager.lastBlockType!, true)
        }

        const duration = Date.now() - startTime
        const content = getMainTextContent(finalAssistantMsg)

        const timeOut = duration > 30 * 1000
        // 发送长时间运行消息的成功通知
        if ((!isOnHomePage() && timeOut) || (!isFocused() && timeOut)) {
          await notificationService.send({
            id: uuid(),
            type: 'success',
            title: i18n.t('notification.assistant'),
            message: content.length > 50 ? content.slice(0, 47) + '...' : content,
            silent: false,
            timestamp: Date.now(),
            source: 'assistant',
            channel: 'system'
          })
        }

        // 更新topic的name
        void autoRenameTopic(assistant, topicId)

        // 处理usage估算
        // For OpenRouter, always use the accurate usage data from API, don't estimate
        const isOpenRouter = assistant.model?.provider === 'openrouter'
        if (
          !isOpenRouter &&
          response &&
          (response.usage?.total_tokens === 0 ||
            response?.usage?.prompt_tokens === 0 ||
            response?.usage?.completion_tokens === 0)
        ) {
          const usage = await estimateMessagesUsage({ assistant, messages: finalContextWithAssistant })
          response.usage = usage
        }
      }

      if (response && response.metrics) {
        if (response.metrics.completion_tokens === 0 && response.usage?.completion_tokens) {
          response = {
            ...response,
            metrics: {
              ...response.metrics,
              completion_tokens: response.usage.completion_tokens
            }
          }
        }
      }

      // Mark in_progress todos as completed since stream ended
      const todoCleanupIds = cleanupInProgressTodos()
      const todoBlocksToSave = todoCleanupIds
        .map((id) => getState().messageBlocks.entities[id])
        .filter(Boolean) as MessageBlock[]

      const messageUpdates = { status, metrics: response?.metrics, usage: response?.usage }
      dispatch(
        newMessagesActions.updateMessage({
          topicId,
          messageId: resolveMsgId(),
          updates: messageUpdates
        })
      )
      await saveUpdatesToDB(resolveMsgId(), topicId, messageUpdates, todoBlocksToSave)

      // Track token usage for agent sessions (chat sessions are tracked in fetchChatCompletion)
      if (status === 'success' && isAgentSessionTopicId(topicId)) {
        trackTokenUsage({ usage: response?.usage, model: assistant?.model, source: 'agent' })
      }

      void EventEmitter.emit(EVENT_NAMES.MESSAGE_COMPLETE, { id: resolveMsgId(), topicId, status })
      logger.debug('onComplete finished')
    }
  }
}
