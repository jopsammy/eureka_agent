import { loggerService } from '@logger'
import i18n from '@renderer/i18n'
import { WEB_SEARCH_SOURCE } from '@renderer/types'
import type { ProviderMetadata } from '@renderer/types/chunk'
import type { CitationMessageBlock, MessageBlock } from '@renderer/types/newMessage'
import { MessageBlockStatus, MessageBlockType } from '@renderer/types/newMessage'
import { isFastLaneEnabled } from '@renderer/utils/featureFlags'
import { createMainTextBlock } from '@renderer/utils/messageUtils/create'

import type { BlockManager } from '../BlockManager'
import { fastLane } from '../fastLane'
import { createStreamingTextProjection } from '../streamingTextProjection'

const logger = loggerService.withContext('TextCallbacks')

interface TextCallbacksDependencies {
  blockManager: BlockManager
  getState: any
  assistantMsgId: string
  getCitationBlockId: () => string | null
  getCitationBlockIdFromTool: () => string | null
  handleCompactTextComplete?: (text: string, mainTextBlockId: string | null) => Promise<boolean>
}

export const createTextCallbacks = (deps: TextCallbacksDependencies) => {
  const {
    blockManager,
    getState,
    assistantMsgId,
    getCitationBlockId,
    getCitationBlockIdFromTool,
    handleCompactTextComplete
  } = deps

  // 内部维护的状态
  let mainTextBlockId: string | null = null
  let lastFullText = ''
  // Track thoughtSignature for Gemini thought signature persistence
  let currentThoughtSignature: string | undefined
  // 建块进行中的共享 Promise：并发 chunk 复用同一次异步建块。
  let mainTextEstablish: Promise<string | null> | null = null
  // 无活跃块期间到达的最新段局部文本（adapter 的 text delta 为累积全文，只保留最新）。
  let pendingMainText = ''
  let pendingMainTextSeq = 0
  // 建块悬挂期间到达的完成事件：延后到在途 chunk 落地后再收口（防丢字/防回退）。
  let pendingTextComplete: { finalText: string; providerMetadata?: ProviderMetadata } | null = null
  // chunk 序：防止先到的异步 chunk 在后续 chunk 已写入后回退覆盖。
  let mainTextChunkSeq = 0
  let lastAppliedMainTextSeq = 0
  // T9-B.5 E6：段切片基线。AiSdkToChunkAdapter（不在本批白名单）的 final.text 为
  // 全局累积器（text-start 不重置，仅 text-end 重置）——交错序列（无 text.ended A）
  // 中段 B 的 TEXT_DELTA text = A+B 混合累积文本。开新块时把旧段局部长度累加进基线，
  // 段局部内容 = 全局累积文本.slice(partContentBaseLength)。
  let partContentBaseLength = 0

  /**
   * T9-B.5：全局累积文本 → 段局部文本。长度守卫：累积文本短于基线 = adapter 累积器
   * 已重置（如 text-end 后新段）而基线未同步——归零降级为全文（旧语义），warn 登记，
   * 绝不错写。
   */
  const slicePartText = (accumulatedText: string): string => {
    if (partContentBaseLength === 0) return accumulatedText
    if (accumulatedText.length < partContentBaseLength) {
      logger.warn(
        `[BlockOrder] accumulated_text_shorter_than_base: adapter accumulator likely reset (base=${partContentBaseLength}, len=${accumulatedText.length}); fallback to full text (legacy semantics).`
      )
      partContentBaseLength = 0
      return accumulatedText
    }
    return accumulatedText.slice(partContentBaseLength)
  }

  /**
   * 写 chunk 正文到指定块（与 onTextChunk 原内联写入同源，含 citation / 投影 / 快车道投递）。
   */
  const writeMainTextChunk = (blockId: string, partText: string) => {
    const citationBlockId = getCitationBlockId() || getCitationBlockIdFromTool()
    const citationBlockSource = citationBlockId
      ? (getState().messageBlocks.entities[citationBlockId] as CitationMessageBlock).response?.source
      : WEB_SEARCH_SOURCE.WEBSEARCH
    const blockChanges: Partial<MessageBlock> = {
      content: createStreamingTextProjection(partText, ({ language, lineCount, charCount }) => {
        return i18n.t('html_artifacts.code_block_progress', {
          language,
          lines: lineCount.toLocaleString(),
          characters: charCount.toLocaleString()
        })
      }),
      status: MessageBlockStatus.STREAMING,
      citationReferences: citationBlockId ? [{ citationBlockId, citationBlockSource }] : []
    }
    blockManager.smartBlockUpdate(blockId, blockChanges, MessageBlockType.MAIN_TEXT)
    // F17 R6-B2-P1（2026-10-07）：快车道投递（"块内容已确定"点；flag off ⇒ 恒等旁路）。
    const laneContent = (blockChanges as { content?: unknown }).content
    if (isFastLaneEnabled() && typeof laneContent === 'string') {
      fastLane.publish(blockManager.resolveBlockId(blockId), laneContent)
    }
  }

  /**
   * 状态机守卫 · 显式纠正：确保存在一个可承载文本的 MAIN_TEXT 块（幂等）。
   *
   * 原实现用 `blockManager.initialPlaceholderBlockId!` 非空断言：当 hasInitialPlaceholder
   * 为真但占位块 id 为空时，会把 null 写进 mainTextBlockId；随后 onTextChunk 再以
   * `mainTextBlockId!` 把 null 透传给持久化层（缺陷链见变更文档
   * 20260914_模块8_块状态机null守卫.md §1.3）。此处去掉断言：占位块不可用时回退新建块，
   * 绝不让 null 成为「当前块」。mainTextBlockId 在首个 await 之前同步赋值 ⇒ 并发调用不会重复建块。
   *
   * 返回值 = 建块前同步捕获的块 id：即便收口事件在 `handleBlockTransition` 的 await 期间
   * 把 `mainTextBlockId` 置空，本 chunk 仍能落到自己建立的块上（竞态窗口不丢文本）。
   */
  const startMainTextBlock = async (): Promise<string | null> => {
    if (mainTextBlockId) {
      const incomingBlockId = blockManager.peekIncomingTextBlockId()
      if (!incomingBlockId || blockManager.resolveBlockId(mainTextBlockId) === incomingBlockId) return mainTextBlockId
      // 段交错边界：旧段按现状收口，切片基线累加，随后落入下方建块路径
      const previousBlockId = mainTextBlockId
      const previousText = lastFullText
      partContentBaseLength += lastFullText.length
      lastFullText = ''
      mainTextBlockId = null
      blockManager.smartBlockUpdate(
        previousBlockId,
        { content: previousText, status: MessageBlockStatus.SUCCESS },
        MessageBlockType.MAIN_TEXT,
        true
      )
    }
    const placeholderId = blockManager.initialPlaceholderBlockId
    if (blockManager.hasInitialPlaceholder && placeholderId) {
      mainTextBlockId = placeholderId
      const changes = {
        type: MessageBlockType.MAIN_TEXT,
        content: '',
        status: MessageBlockStatus.STREAMING
      }
      blockManager.smartBlockUpdate(mainTextBlockId, changes, MessageBlockType.MAIN_TEXT, true)
      return mainTextBlockId
    }
    const newBlock = createMainTextBlock(assistantMsgId, '', {
      status: MessageBlockStatus.STREAMING
    })
    mainTextBlockId = newBlock.id
    await blockManager.handleBlockTransition(newBlock, MessageBlockType.MAIN_TEXT)
    return newBlock.id
  }

  const ensureMainTextBlock = (): Promise<string | null> => {
    if (mainTextEstablish) return mainTextEstablish
    mainTextEstablish = startMainTextBlock().finally(() => {
      mainTextEstablish = null
    })
    return mainTextEstablish
  }

  /**
   * 收口当前块。空 finalText（或段切片为空）且块已有正文时只更新状态，不清空内容。
   */
  const finalizeMainText = async (
    blockId: string,
    finalText: string,
    providerMetadata?: ProviderMetadata
  ): Promise<void> => {
    // 2026-12-08 最终回复漏吐修复（C，变更档 20261208_模块8_最终回复漏吐修复.md）：
    // 优先使用非空 `providerMetadata.text.value` 作该 part 的**权威全文**——它由 A3 ended
    // 全文经主进程 mapTextEnd → AiSdkToChunkAdapter 写入，是 part-local 的完整文本，不受
    // adapter 全局累积基线（partContentBaseLength）影响，故跳过 slicePartText 以免多段误切。
    // 缺失（非空字符串不成立）时保持现有 slicePartText(finalText) 行为逐字不变。
    const authoritativeRaw = (providerMetadata?.text as { value?: unknown } | undefined)?.value
    const authoritativeText =
      typeof authoritativeRaw === 'string' && authoritativeRaw.length > 0 ? authoritativeRaw : ''
    // T9-B.5：finalText 同为 adapter 全局累积文本（迟到 text-end 场景 = A+B 混合），
    // 切段后写当前块；完成后基线归零（adapter 在 text-end 同步重置累积器，两侧对齐）
    const partText = authoritativeText || slicePartText(finalText)
    // Use thoughtSignature from providerMetadata if available, otherwise use collected one
    const thoughtSignature = providerMetadata?.google?.thoughtSignature || currentThoughtSignature
    const existingContentRaw = getState()?.messageBlocks?.entities?.[blockId]?.content
    const existingContent = typeof existingContentRaw === 'string' ? existingContentRaw : ''
    const changes: Partial<MessageBlock> & { content?: string } = {
      status: MessageBlockStatus.SUCCESS,
      // Store thoughtSignature in metadata for persistence
      metadata: thoughtSignature ? { thoughtSignature } : undefined
    }
    // 空 finalText 且现有块有内容时：只更新状态，不清空内容（防覆盖已显示正文）。
    if (partText) {
      changes.content = partText
    } else if (!existingContent) {
      changes.content = ''
    }
    blockManager.smartBlockUpdate(blockId, changes, MessageBlockType.MAIN_TEXT, true)
    const finalContent = typeof changes.content === 'string' ? changes.content : existingContent
    // F17 R6-B2-P1（2026-10-07）：终态内容同源投递（显示道收尾节拍；收敛由对账 #1 兜底）
    if (isFastLaneEnabled()) {
      fastLane.publish(blockManager.resolveBlockId(blockId), finalContent)
    }
    if (handleCompactTextComplete) {
      await handleCompactTextComplete(finalContent, blockId)
    }
    lastFullText = ''
    partContentBaseLength = 0
    // Clear thoughtSignature after block is complete
    currentThoughtSignature = undefined
    // identity guard：仅当当前活跃块仍是本次收口的块时才复位，绝不把更新的块 id 置空。
    if (mainTextBlockId === blockId) mainTextBlockId = null
  }

  /**
   * 建块/收口已就绪：把挂起的 chunk 文本与挂起的完成事件按到达序落地
   * （先写正文再收口）。seq 守卫保证已被更晚 chunk 写入时不回退。
   */
  const settleMainText = async (blockId: string): Promise<void> => {
    if (pendingMainText && pendingMainTextSeq >= lastAppliedMainTextSeq) {
      const toWrite = pendingMainText
      pendingMainText = ''
      lastAppliedMainTextSeq = pendingMainTextSeq
      writeMainTextChunk(blockId, toWrite)
    }
    if (pendingTextComplete) {
      const { finalText, providerMetadata } = pendingTextComplete
      pendingTextComplete = null
      await finalizeMainText(blockId, finalText, providerMetadata)
    }
  }

  return {
    getCurrentMainTextBlockId: () => mainTextBlockId,
    flushPendingText: async () => {
      if (!mainTextBlockId || !lastFullText) return

      blockManager.smartBlockUpdate(mainTextBlockId, { content: lastFullText }, MessageBlockType.MAIN_TEXT, true)
    },
    onTextStart: async () => {
      const blockId = await ensureMainTextBlock()
      // 建块悬挂期间可能已有 chunk/complete 到达；由发起建块者负责收口。
      if (blockId && (pendingMainText || pendingTextComplete)) await settleMainText(blockId)
    },

    onTextChunk: async (text: string, providerMetadata?: ProviderMetadata) => {
      if (text) {
        const seq = ++mainTextChunkSeq
        // T9-B.5：text 为 adapter 全局累积文本，切段为当前 part 局部内容
        const partText = slicePartText(text)
        lastFullText = partText
        const currentBlockId = mainTextBlockId
        // 状态机守卫：完成事件已复位（onTextComplete 清空）或 text-start 缺失时，
        // 当前块为 null。原 `mainTextBlockId!` 非空断言会把 null 当 blockId 透传，
        // 命中 BlockManager/Dexie 的 null 写入告警并丢失内容。此处显式纠正：先重建块。
        if (!currentBlockId) {
          logger.warn(
            `[BlockStateGuard] text_chunk_without_block: text.delta arrived with no active MAIN_TEXT block (lastBlockType=${blockManager.lastBlockType}); recovering by creating one.`
          )
          // 暂存本 chunk 局部文本；建块后立即写入（不丢文本）。
          pendingMainText = partText
          pendingMainTextSeq = seq
          const blockId = await ensureMainTextBlock()
          if (!blockId) {
            logger.error(
              '[BlockStateGuard] text_chunk_dropped: failed to establish a MAIN_TEXT block for text.delta; chunk not persisted (no null blockId written).'
            )
            return
          }
          await settleMainText(blockId)
        } else if (seq > lastAppliedMainTextSeq) {
          lastAppliedMainTextSeq = seq
          writeMainTextChunk(currentBlockId, partText)
        }
      }
      // Collect thoughtSignature from providerMetadata for Gemini
      if (providerMetadata?.google?.thoughtSignature) {
        currentThoughtSignature = providerMetadata.google.thoughtSignature
      }
    },

    onTextComplete: async (finalText: string, providerMetadata?: ProviderMetadata) => {
      // 建块悬挂或有在途 chunk：延后收口，等其在途 chunk 落地后再收口（不丢字/不回退）。
      if (mainTextEstablish || pendingMainText) {
        pendingTextComplete = { finalText, providerMetadata }
        return
      }
      const blockId = mainTextBlockId
      if (!blockId) {
        // 状态机守卫：原实现仅 warn 丢弃 finalText。显式纠正：新建 MAIN_TEXT 并写入 finalText。
        logger.warn(
          `[BlockStateGuard] text_complete_without_block: received text.complete but there is no active MAIN_TEXT block (lastBlockType=${blockManager.lastBlockType}); recovering by creating one.`
        )
        const created = await ensureMainTextBlock()
        if (!created) {
          logger.error(
            '[BlockStateGuard] text_complete_dropped: failed to establish a MAIN_TEXT block for text.complete; completion not persisted (no null blockId written).'
          )
          return
        }
        await finalizeMainText(created, finalText, providerMetadata)
        return
      }
      await finalizeMainText(blockId, finalText, providerMetadata)
    }
  }
}
