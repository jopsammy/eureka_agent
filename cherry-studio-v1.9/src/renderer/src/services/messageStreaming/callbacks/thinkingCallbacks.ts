import { loggerService } from '@logger'
import type { MessageBlock } from '@renderer/types/newMessage'
import { MessageBlockStatus, MessageBlockType } from '@renderer/types/newMessage'
import { createThinkingBlock } from '@renderer/utils/messageUtils/create'

import type { BlockManager } from '../BlockManager'

const logger = loggerService.withContext('ThinkingCallbacks')
interface ThinkingCallbacksDependencies {
  blockManager: BlockManager
  assistantMsgId: string
}

export const createThinkingCallbacks = (deps: ThinkingCallbacksDependencies) => {
  const { blockManager, assistantMsgId } = deps

  // 内部维护的状态
  let thinkingBlockId: string | null = null
  let thinking_millsec_now: number = 0
  // 建块进行中的共享 Promise：并发 chunk 复用同一次异步建块，避免重复建块。
  let thinkingEstablish: Promise<string | null> | null = null
  // 无活跃块期间到达的最新 chunk 全文（adapter 的 reasoning delta 为累积全文，只保留最新）。
  let pendingThinkingText = ''
  let pendingTextSeq = 0
  // 建块/写块悬挂期间到达的完成事件：延后到在途 chunk 落地后再收口（防丢字/防回退）。
  let pendingThinkingComplete: string | null = null
  // chunk 序：防止先到的异步 chunk 在后续 chunk 已写入后回退覆盖。
  let thinkingChunkSeq = 0
  let lastAppliedChunkSeq = 0
  // 思考链尾部乱序纵深防御（2026-12-04）：核侧 delta_sink 会把同一 step 的 reasoning
  // 尾部推迟到 text 之后。text-start 已收口当前思考块并清零活跃 id 后，迟到的
  // reasoning-delta 不应新建块尾插到正文后，而应并入「最近收口的 THINKING 块」。
  // 以下闭包状态记录该收口块及并入基线。
  let lastFinalizedThinkingBlockId: string | null = null
  let lastFinalizedThinkingContent = ''
  let lastAppliedThinkingText = ''
  let mergeTail: { blockId: string; base: string } | null = null

  /**
   * 状态机守卫 · 显式纠正：确保存在一个可承载思考的 THINKING 块（幂等）。
   *
   * 必须在首个 await 之前同步确定 `thinking_millsec_now`：否则 onThinkingChunk 会把
   * 思考耗时算成 `performance.now() - 0`（巨值）——即原 onThinkingStart 注释记载的竞态。
   * 去掉 `initialPlaceholderBlockId!` 非空断言：占位块不可用时回退新建块，绝不让 null 成为「当前块」。
   *
   * 返回值 = 建块前同步捕获的块 id：即便收口事件在 `handleBlockTransition` 的 await 期间
   * 把 `thinkingBlockId` 置空，本 chunk 仍能落到自己建立的块上（竞态窗口不丢文本）。
   */
  const startThinkingBlock = (): Promise<string | null> => {
    if (thinkingBlockId) return Promise.resolve(thinkingBlockId)
    if (thinkingEstablish) return thinkingEstablish
    if (thinking_millsec_now === 0) thinking_millsec_now = performance.now()

    thinkingEstablish = (async (): Promise<string | null> => {
      const placeholderId = blockManager.initialPlaceholderBlockId
      if (blockManager.hasInitialPlaceholder && placeholderId) {
        thinkingBlockId = placeholderId
        const changes: Partial<MessageBlock> = {
          type: MessageBlockType.THINKING,
          content: '',
          status: MessageBlockStatus.STREAMING,
          thinking_millsec: 0
        }
        blockManager.smartBlockUpdate(thinkingBlockId, changes, MessageBlockType.THINKING, true)
        return thinkingBlockId
      }
      const newBlock = createThinkingBlock(assistantMsgId, '', {
        status: MessageBlockStatus.STREAMING,
        thinking_millsec: 0
      })
      // 新建块（新 step）：清空「最近收口思考」并入状态，避免把新 step 的思考并进旧块。
      lastFinalizedThinkingBlockId = null
      lastFinalizedThinkingContent = ''
      lastAppliedThinkingText = ''
      mergeTail = null
      thinkingBlockId = newBlock.id
      await blockManager.handleBlockTransition(newBlock, MessageBlockType.THINKING)
      return newBlock.id
    })().finally(() => {
      thinkingEstablish = null
    })
    return thinkingEstablish
  }

  const applyThinkingChunk = (blockId: string, text: string) => {
    lastAppliedThinkingText = text
    const blockChanges: Partial<MessageBlock> = {
      content: text,
      status: MessageBlockStatus.STREAMING,
      thinking_millsec: thinking_millsec_now > 0 ? performance.now() - thinking_millsec_now : 0
    }
    blockManager.smartBlockUpdate(blockId, blockChanges, MessageBlockType.THINKING)
  }

  const finalizeThinking = (blockId: string, finalText: string) => {
    const now = performance.now()
    const changes: Partial<MessageBlock> = {
      status: MessageBlockStatus.SUCCESS,
      thinking_millsec: thinking_millsec_now > 0 ? now - thinking_millsec_now : 0
    }
    // 空 complete 不清空 chunk 已写入的正文（避免把已有内容抹掉）。
    if (finalText) changes.content = finalText
    blockManager.smartBlockUpdate(blockId, changes, MessageBlockType.THINKING, true)
    // identity guard：仅当当前活跃块仍是本次收口的块时才复位，绝不把更新的块 id 置空。
    if (thinkingBlockId === blockId) {
      thinkingBlockId = null
      thinking_millsec_now = 0
    }
    // 记录「最近收口的思考块」：供迟到的 reasoning 尾部并入（不新建块 / 不尾插到正文后）。
    // finalText 为空时保留已写入内容（与上「空 complete 不清空正文」同口径）。
    lastFinalizedThinkingBlockId = blockId
    lastFinalizedThinkingContent = finalText || lastAppliedThinkingText
  }

  const flushPendingCompletion = (blockId: string) => {
    if (pendingThinkingComplete === null) return
    const finalText = pendingThinkingComplete
    pendingThinkingComplete = null
    finalizeThinking(blockId, finalText)
  }

  /**
   * 建块/收口已就绪：把挂起的 chunk 文本与挂起的完成事件按到达序落地
   * （先写正文再收口）。seq 守卫保证已被更晚 chunk 写入时不回退。
   */
  const settleThinking = (blockId: string) => {
    if (pendingThinkingText && pendingTextSeq >= lastAppliedChunkSeq) {
      const toWrite = pendingThinkingText
      pendingThinkingText = ''
      lastAppliedChunkSeq = pendingTextSeq
      applyThinkingChunk(blockId, toWrite)
    }
    flushPendingCompletion(blockId)
  }

  return {
    // 获取当前思考时间（用于停止回复时保留思考时间）
    getCurrentThinkingInfo: () => ({
      blockId: thinkingBlockId,
      millsec: thinking_millsec_now > 0 ? performance.now() - thinking_millsec_now : 0
    }),

    onThinkingStart: async () => {
      // 合法新 step 的 thinking-start 到达 ⇒ 退出尾部并入模式（新块走新建建块路径）。
      if (mergeTail) mergeTail = null
      // Set the start time immediately before any async operations to prevent a race condition
      // where onThinkingChunk fires while handleBlockTransition is still awaiting, causing
      // thinking_millsec to be computed as `performance.now() - 0` (a huge value).
      thinking_millsec_now = performance.now()
      const blockId = await startThinkingBlock()
      // 建块悬挂期间可能已有 chunk/complete 到达；由发起建块者负责收口。
      if (blockId && (pendingThinkingText || pendingThinkingComplete !== null)) settleThinking(blockId)
    },

    onThinkingChunk: async (text: string) => {
      const seq = ++thinkingChunkSeq
      const currentBlockId = thinkingBlockId
      if (!currentBlockId) {
        // 迟到 reasoning 尾部并入最近收口的 THINKING 块（思考链尾部乱序纵深防御）：
        // 仅当正文已开始（lastBlockType=MAIN_TEXT）或已处于并入模式时。不新建块、不设
        // thinkingBlockId、不尾插到正文后；保持收口语义（SUCCESS），保留 thinking_millsec。
        const isLateTailAfterText =
          lastFinalizedThinkingBlockId !== null && blockManager.lastBlockType === MessageBlockType.MAIN_TEXT
        if (mergeTail || isLateTailAfterText) {
          if (!mergeTail) {
            mergeTail = {
              blockId: lastFinalizedThinkingBlockId as string,
              base: lastFinalizedThinkingContent
            }
          }
          blockManager.smartBlockUpdate(
            mergeTail.blockId,
            {
              content: mergeTail.base + text,
              status: MessageBlockStatus.SUCCESS
            },
            MessageBlockType.THINKING,
            true
          )
          return
        }
        // 状态机守卫：thinking.delta 无活跃块时原实现静默 return（丢弃）。改为显式纠正 + 记账。
        logger.warn(
          `[BlockStateGuard] thinking_chunk_without_block: thinking.delta arrived with no active THINKING block (lastBlockType=${blockManager.lastBlockType}); recovering by creating one.`
        )
        // 暂存本 chunk 全文；建块后立即写入（不丢文本）。
        pendingThinkingText = text
        pendingTextSeq = seq
        const blockId = await startThinkingBlock()
        if (!blockId) {
          logger.error(
            '[BlockStateGuard] thinking_chunk_dropped: failed to establish a THINKING block for thinking.delta; chunk not persisted.'
          )
          return
        }
        settleThinking(blockId)
        return
      }
      if (seq > lastAppliedChunkSeq) {
        lastAppliedChunkSeq = seq
        applyThinkingChunk(currentBlockId, text)
      }
    },

    onThinkingComplete: (finalText: string) => {
      // 尾部并入模式收口：把最终文本写回最近收口的思考块（finalText 为空时保留 base），
      // 状态 SUCCESS；清空并入 / 最近收口状态，不再 warn。
      if (mergeTail) {
        const { blockId: mergeBlockId, base } = mergeTail
        blockManager.smartBlockUpdate(
          mergeBlockId,
          { content: base + (finalText || ''), status: MessageBlockStatus.SUCCESS },
          MessageBlockType.THINKING,
          true
        )
        mergeTail = null
        lastFinalizedThinkingBlockId = null
        lastFinalizedThinkingContent = ''
        return
      }
      const blockId = thinkingBlockId
      if (blockId === null) {
        if (thinkingEstablish || pendingThinkingText) {
          // 建块悬挂中：延后收口，等在途 chunk 落地后再收口（不丢字）。
          pendingThinkingComplete = finalText
          return
        }
        logger.warn(
          `[BlockStateGuard] thinking_complete_without_block: received thinking.complete but there is no active THINKING block (lastBlockType=${blockManager.lastBlockType}); completion not persisted.`
        )
        return
      }
      if (thinkingEstablish || pendingThinkingText) {
        // 有在途 chunk：延后收口，避免先收口后 chunk 把终态回退成 STREAMING。
        pendingThinkingComplete = finalText
        return
      }
      finalizeThinking(blockId, finalText)
    }
  }
}
