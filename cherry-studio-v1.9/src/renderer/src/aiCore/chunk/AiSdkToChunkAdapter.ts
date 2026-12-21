/**
 * AI SDK 到 Cherry Studio Chunk 适配器
 * 用于将 AI SDK 的 fullStream 转换为 Cherry Studio 的 chunk 格式
 */

import { loggerService } from '@logger'
import type { AISDKWebSearchResult, MCPTool, WebSearchResults, WebSearchSource } from '@renderer/types'
import { WEB_SEARCH_SOURCE } from '@renderer/types'
import type { Chunk, ProviderMetadata } from '@renderer/types/chunk'
import { ChunkType } from '@renderer/types/chunk'
import { FinishReasonError } from '@renderer/types/finish-reason-error'
import { ProviderSpecificError } from '@renderer/types/provider-specific-error'
import { formatErrorMessage, isAbortError } from '@renderer/utils/error'
import type { IdleTimeoutHandle } from '@renderer/utils/IdleTimeoutController'
import { convertLinks, flushLinkConverterBuffer } from '@renderer/utils/linkConverter'
import type { AgentRawValue } from '@shared/agents/types'
import { AISDKError, type FinishReason, type TextStreamPart, type ToolSet } from 'ai'

import {
  clearAgentRuntimePhase,
  setAgentRuntimePhase
} from '@renderer/services/subagent/agentRuntimePhase'

import { ToolCallChunkHandler } from './handleToolCallChunk'

const logger = loggerService.withContext('AiSdkToChunkAdapter')

/**
 * Finish reasons that represent a clean completion: the model finished on its own
 * ('stop') or stopped to call tools ('tool-calls'). Any other reason means the
 * response was cut short and is surfaced as an error chunk. See #16072.
 */
const NORMAL_FINISH_REASONS = new Set<FinishReason>(['stop', 'tool-calls'])

/**
 * 核 opencode 在 `finish-step` 的 `providerMetadata.opencode.tokens` 中携带的
 * token 统计形态（`session.next.step.ended` 经主进程 mapStepEnded 映射而来）。
 * `finish` 事件在新核链路上可能缺 `totalUsage`，此时以此为 usage 回退来源。
 */
interface OpencodeTokenUsage {
  input?: number
  output?: number
  reasoning?: number
  cache?: { read?: number; write?: number }
}

/**
 * AI SDK 到 Cherry Studio Chunk 适配器类
 * 处理 fullStream 到 Cherry Studio chunk 的转换
 */
export class AiSdkToChunkAdapter {
  toolCallHandler: ToolCallChunkHandler
  private accumulate: boolean | undefined
  private isFirstChunk = true
  private enableWebSearch: boolean = false
  private onSessionUpdate?: (sessionId: string) => void
  private responseStartTimestamp: number | null = null
  private firstTokenTimestamp: number | null = null
  private hasTextContent = false
  // Guards against emitting two error chunks when an 'error'/'abort' stream part is
  // followed by a 'finish' carrying an abnormal finishReason (e.g. finishReason: 'error').
  private hasEmittedError = false
  private getSessionWasCleared?: () => boolean
  private providerId?: string
  private idleTimeout?: IdleTimeoutHandle
  /** C3（2026-12-09）：当前 chatbox 流的 kernel 会话 id（来自 raw init；作相位 store key）。 */
  private currentSessionId?: string

  /** C3：可见输出 / 终态帧类型——到达即结束「工具调用生成相位」。 */
  private static readonly PHASE_CLEARING_TYPES: ReadonlySet<string> = new Set([
    'text-start',
    'text-delta',
    'text-end',
    'reasoning-start',
    'reasoning-delta',
    'reasoning-end',
    'tool-input-start',
    'tool-input-delta',
    'tool-input-end',
    'tool-call',
    'tool-result',
    'tool-error',
    'finish',
    'abort',
    'error'
  ])

  constructor(
    private onChunk: (chunk: Chunk) => void,
    mcpTools: MCPTool[] = [],
    accumulate?: boolean,
    enableWebSearch?: boolean,
    onSessionUpdate?: (sessionId: string) => void,
    getSessionWasCleared?: () => boolean,
    providerId?: string,
    idleTimeout?: IdleTimeoutHandle
  ) {
    this.toolCallHandler = new ToolCallChunkHandler(onChunk, mcpTools)
    this.accumulate = accumulate
    this.enableWebSearch = enableWebSearch || false
    this.onSessionUpdate = onSessionUpdate
    this.getSessionWasCleared = getSessionWasCleared
    this.providerId = providerId
    this.idleTimeout = idleTimeout
  }

  private markFirstTokenIfNeeded() {
    if (this.firstTokenTimestamp === null && this.responseStartTimestamp !== null) {
      this.firstTokenTimestamp = Date.now()
    }
  }

  private resetTimingState() {
    this.responseStartTimestamp = null
    this.firstTokenTimestamp = null
  }

  /**
   * 处理 AI SDK 流结果
   * @param aiSdkResult AI SDK 的流结果对象
   * @returns 最终的文本内容
   */
  async processStream(aiSdkResult: any): Promise<string> {
    // The stream is the single source of truth for abort handling.
    // Both AI SDK (resilient stream) and the agent pipeline (withAbortStreamPart)
    // guarantee: abort → enqueue { type: 'abort' } → close gracefully.
    // convertAndEmitChunk processes the abort part and emits ChunkType.ERROR → onError.
    if (aiSdkResult.fullStream) {
      await this.readFullStream(aiSdkResult.fullStream)
    }

    try {
      return await aiSdkResult.text
    } catch (error: any) {
      // The text promise rejects when no steps completed (e.g. abort during thinking).
      // The abort was already handled via the 'abort' stream part above.
      if (isAbortError(error)) {
        return ''
      }
      throw error
    }
  }

  /**
   * 读取 fullStream 并转换为 Cherry Studio chunks
   * @param fullStream AI SDK 的 fullStream (ReadableStream)
   */
  private async readFullStream(fullStream: ReadableStream<TextStreamPart<ToolSet>>) {
    const reader = fullStream.getReader()
    const final = {
      text: '',
      reasoningContent: '',
      webSearchResults: [],
      reasoningId: '',
      providerMetadata: undefined as ProviderMetadata | undefined,
      // 核 opencode finish-step 携带的 token/cost 暂存（每流重建，finish 消费后清理）
      tokens: undefined as OpencodeTokenUsage | undefined,
      cost: undefined as number | undefined
    }
    this.resetTimingState()
    this.responseStartTimestamp = Date.now()
    // Reset state at the start of stream
    this.isFirstChunk = true
    this.hasTextContent = false
    this.hasEmittedError = false

    try {
      while (true) {
        const { done, value } = await reader.read()

        // Reset idle timeout on every chunk received from the stream
        this.idleTimeout?.reset()

        if (done) {
          // Flush any remaining content from link converter buffer if web search is enabled
          if (this.enableWebSearch) {
            const remainingText = flushLinkConverterBuffer()
            if (remainingText) {
              this.markFirstTokenIfNeeded()
              this.onChunk({
                type: ChunkType.TEXT_DELTA,
                text: remainingText
              })
            }
          }
          break
        }

        // 转换并发送 chunk
        this.convertAndEmitChunk(value, final)
      }
    } finally {
      reader.releaseLock()
      this.resetTimingState()
      // Clean up the idle timeout timer when the stream ends
      this.idleTimeout?.cleanup()
    }
  }

  /**
   * 如果有累积的思考内容，发送 THINKING_COMPLETE chunk 并清空
   * @param final 包含 reasoningContent 的状态对象
   * @returns 是否发送了 THINKING_COMPLETE chunk
   */
  private emitThinkingCompleteIfNeeded(final: { reasoningContent: string; [key: string]: any }) {
    if (final.reasoningContent) {
      this.onChunk({
        type: ChunkType.THINKING_COMPLETE,
        text: final.reasoningContent
      })
      final.reasoningContent = ''
    }
  }

  /**
   * 转换 AI SDK chunk 为 Cherry Studio chunk 并调用回调
   * @param chunk AI SDK 的 chunk 数据
   */
  private convertAndEmitChunk(
    chunk: TextStreamPart<any>,
    final: {
      text: string
      reasoningContent: string
      webSearchResults: AISDKWebSearchResult[]
      reasoningId: string
      providerMetadata: ProviderMetadata | undefined
      tokens: OpencodeTokenUsage | undefined
      cost: number | undefined
    }
  ) {
    logger.silly(`AI SDK chunk type: ${chunk.type}`, chunk)
    // C3（2026-12-09）：运行相位帧——只更新轻量相位 store（不产生文本 chunk、不物化 assistant）。
    // key 优先取 raw init 记录的 kernel 会话 id（与 message.agentSessionId 对齐），回退帧内字段。
    const rawChunkType = (chunk as { type?: string }).type
    if (rawChunkType === 'eureka-agent-phase') {
      const p = chunk as unknown as {
        phase?: unknown
        tools?: unknown
        atMs?: unknown
        kernelSessionId?: unknown
        sessionId?: unknown
      }
      const key =
        this.currentSessionId ||
        (typeof p.kernelSessionId === 'string' ? p.kernelSessionId : undefined) ||
        (typeof p.sessionId === 'string' ? p.sessionId : undefined)
      if (key) {
        setAgentRuntimePhase(key, {
          phase: typeof p.phase === 'string' ? p.phase : '',
          tools: Array.isArray(p.tools) ? p.tools.map((t) => String(t)) : [],
          atMs: typeof p.atMs === 'number' && Number.isFinite(p.atMs) ? p.atMs : Date.now()
        })
      }
      return
    }
    // 可见输出 / 终态帧到达 ⇒ 结束相位（三点不再作唯一信号）。
    if (rawChunkType && AiSdkToChunkAdapter.PHASE_CLEARING_TYPES.has(rawChunkType) && this.currentSessionId) {
      clearAgentRuntimePhase(this.currentSessionId)
    }
    switch (chunk.type) {
      case 'raw': {
        const agentRawMessage = chunk.rawValue as AgentRawValue
        if (agentRawMessage.type === 'init' && agentRawMessage.session_id) {
          // C3：记录 kernel 会话 id（相位 store key；与持久化 message.agentSessionId 同源）。
          this.currentSessionId = agentRawMessage.session_id
          this.onSessionUpdate?.(agentRawMessage.session_id)
        } else if (agentRawMessage.type === 'compact' && agentRawMessage.session_id) {
          this.onSessionUpdate?.(agentRawMessage.session_id)
        }
        this.onChunk({
          type: ChunkType.RAW,
          content: agentRawMessage
        })
        break
      }
      // === 文本相关事件 ===
      case 'text-start':
        // 如果有未完成的思考内容，先生成 THINKING_COMPLETE
        // 这处理了某些提供商不发送 reasoning-end 事件的情况
        this.emitThinkingCompleteIfNeeded(final)
        this.onChunk({
          type: ChunkType.TEXT_START
        })
        break
      case 'text-delta': {
        this.hasTextContent = true
        const processedText = chunk.text || ''
        let finalText: string

        // Only apply link conversion if web search is enabled
        if (this.enableWebSearch) {
          const result = convertLinks(processedText, this.isFirstChunk)

          if (this.isFirstChunk) {
            this.isFirstChunk = false
          }

          // Handle buffered content
          if (result.hasBufferedContent) {
            finalText = result.text
          } else {
            finalText = result.text || processedText
          }
        } else {
          // Without web search, just use the original text
          finalText = processedText
        }

        if (this.accumulate) {
          final.text += finalText
        } else {
          final.text = finalText
        }

        // Extract thoughtSignature from providerMetadata.google and preserve it
        const newSignature = chunk.providerMetadata?.google?.thoughtSignature as string | undefined
        if (newSignature) {
          final.providerMetadata = {
            ...final.providerMetadata,
            google: {
              ...final.providerMetadata?.google,
              thoughtSignature: newSignature
            }
          }
        }

        // Only emit chunk if there's text to send
        if (finalText) {
          this.markFirstTokenIfNeeded()
          this.onChunk({
            type: ChunkType.TEXT_DELTA,
            text: this.accumulate ? final.text : finalText,
            providerMetadata: final.providerMetadata
          })
        }
        break
      }
      case 'text-end': {
        // 2026-12-08 最终回复漏吐修复（B，变更档 20261208_模块8_最终回复漏吐修复.md）：
        // 主进程 mapTextEnd 现把 A3 `session.next.text.ended` 全文透传为 chunk.text。
        // 若 delta 丢失/未到（迟到 text-end / dropped delta），final.text 为空——把非空
        // chunk.text 写入 providerMetadata.text.value（既有全文约定，SessionMessageService
        // 的 TextStreamAccumulator 已按此消费），供 textCallbacks.finalizeMainText 作该
        // part 权威全文。TEXT_COMPLETE.text 仍保留 final.text（兼容旧路径）。
        // 注：ai `text-end` 分区类型不含 `text`，eureka 链路经 mapTextEnd 附加该字段，
        // 故以宽松读取避免分区类型收窄（运行时 additive 字段）。
        const rawEndText = (chunk as unknown as { text?: unknown }).text
        const endText = typeof rawEndText === 'string' && rawEndText.length > 0 ? rawEndText : undefined
        const providerMetadata: ProviderMetadata | undefined = endText
          ? {
              ...final.providerMetadata,
              text: {
                ...((final.providerMetadata?.text as Record<string, unknown> | undefined) ?? {}),
                value: endText
              }
            }
          : final.providerMetadata
        this.onChunk({
          type: ChunkType.TEXT_COMPLETE,
          text: final.text ?? '',
          providerMetadata
        })
        final.text = ''
        // Clear providerMetadata for next text block
        final.providerMetadata = undefined
        break
      }
      case 'reasoning-start':
        // 分段复位（2026-12-04 思考链尾部乱序纵深防御）：新 reasoning 段开始前，若上一段
        // 仍攒有未冲刷内容（缺 reasoning-end / text-start 的跨段），先收口清零，防止
        // reasoningContent 跨段累计污染（第二段 delta.text 混入第一段）。
        this.emitThinkingCompleteIfNeeded(final)
        final.reasoningId = chunk.id
        this.onChunk({
          type: ChunkType.THINKING_START
        })
        break
      case 'reasoning-delta':
        final.reasoningContent += chunk.text || ''
        if (chunk.text) {
          this.markFirstTokenIfNeeded()
        }
        this.onChunk({
          type: ChunkType.THINKING_DELTA,
          text: final.reasoningContent || ''
        })
        break
      case 'reasoning-end':
        this.emitThinkingCompleteIfNeeded(final)
        break

      // === 工具调用相关事件（原始 AI SDK 事件，如果没有被中间件处理） ===

      case 'tool-input-start':
        this.toolCallHandler.handleToolInputStart(chunk)
        break
      case 'tool-input-delta':
        this.toolCallHandler.handleToolInputDelta(chunk)
        break
      case 'tool-input-end':
        this.toolCallHandler.handleToolInputEnd(chunk)
        break

      case 'tool-call':
        this.toolCallHandler.handleToolCall(chunk)
        break

      case 'tool-error':
        this.toolCallHandler.handleToolError(chunk)
        break

      case 'tool-result':
        this.toolCallHandler.handleToolResult(chunk)
        break

      case 'finish-step': {
        const { providerMetadata, finishReason } = chunk
        // 暂存核 opencode token/cost（覆盖式：多 step 取最后一次，避免重复累加）；
        // finish 缺 totalUsage 时据此回填 usage（GUI token 计量）。
        const opencodeMeta = (
          providerMetadata as { opencode?: { tokens?: OpencodeTokenUsage; cost?: unknown } } | undefined
        )?.opencode
        if (opencodeMeta?.tokens && typeof opencodeMeta.tokens === 'object') {
          final.tokens = opencodeMeta.tokens
        }
        if (typeof opencodeMeta?.cost === 'number') {
          final.cost = opencodeMeta.cost
        }
        // googel web search
        if (providerMetadata?.google?.groundingMetadata) {
          this.onChunk({
            type: ChunkType.LLM_WEB_SEARCH_COMPLETE,
            llm_web_search: {
              results: providerMetadata.google?.groundingMetadata as WebSearchResults,
              source: WEB_SEARCH_SOURCE.GEMINI
            }
          })
        } else if (final.webSearchResults.length) {
          const providerName: string | undefined = Object.keys(providerMetadata || {})[0] || this.providerId
          const sourceMap: Record<string, WebSearchSource> = {
            [WEB_SEARCH_SOURCE.OPENAI]: WEB_SEARCH_SOURCE.OPENAI_RESPONSE,
            [WEB_SEARCH_SOURCE.ANTHROPIC]: WEB_SEARCH_SOURCE.ANTHROPIC,
            [WEB_SEARCH_SOURCE.OPENROUTER]: WEB_SEARCH_SOURCE.OPENROUTER,
            [WEB_SEARCH_SOURCE.GEMINI]: WEB_SEARCH_SOURCE.GEMINI,
            // [WebSearchSource.PERPLEXITY]: WebSearchSource.PERPLEXITY,
            [WEB_SEARCH_SOURCE.QWEN]: WEB_SEARCH_SOURCE.QWEN,
            [WEB_SEARCH_SOURCE.HUNYUAN]: WEB_SEARCH_SOURCE.HUNYUAN,
            [WEB_SEARCH_SOURCE.ZHIPU]: WEB_SEARCH_SOURCE.ZHIPU,
            [WEB_SEARCH_SOURCE.GROK]: WEB_SEARCH_SOURCE.GROK,
            xai: WEB_SEARCH_SOURCE.GROK,
            [WEB_SEARCH_SOURCE.WEBSEARCH]: WEB_SEARCH_SOURCE.WEBSEARCH
          }
          const source = (providerName && sourceMap[providerName]) || WEB_SEARCH_SOURCE.AISDK

          this.onChunk({
            type: ChunkType.LLM_WEB_SEARCH_COMPLETE,
            llm_web_search: {
              results: final.webSearchResults,
              source
            }
          })
        }
        if (finishReason === 'tool-calls') {
          this.onChunk({ type: ChunkType.LLM_RESPONSE_CREATED })
        }

        final.webSearchResults = []
        // final.reasoningId = ''
        break
      }

      case 'finish': {
        const { finishReason, rawFinishReason } = chunk

        // An 'error'/'abort' stream part already terminated this response; don't emit a
        // success completion on top of it (and don't duplicate the error).
        if (this.hasEmittedError) {
          this.resetTimingState()
          break
        }

        // Surface abnormal finish reasons (content moderation, provider error, max-length
        // truncation, or other unmapped reasons) as an error chunk instead of a silent
        // success. 'finish' is the single terminal event carrying the overall finishReason,
        // so we decide here, and skip the normal completion below to avoid a dual
        // "errored + completed" outcome — mirroring how the 'abort'/'error' stream parts are
        // handled. Clean completions are 'stop' and 'tool-calls'. See #16072.
        if (finishReason && !NORMAL_FINISH_REASONS.has(finishReason)) {
          this.hasEmittedError = true
          this.onChunk({
            type: ChunkType.ERROR,
            error: new FinishReasonError(finishReason, rawFinishReason)
          })
          this.resetTimingState()
          break
        }

        // Check if session was cleared (e.g., /clear command) and no text was output
        const sessionCleared = this.getSessionWasCleared?.() ?? false
        if (sessionCleared && !this.hasTextContent) {
          // Inject a "context cleared" message for the user
          const clearMessage = '✨ Context cleared. Starting fresh conversation.'
          this.onChunk({
            type: ChunkType.TEXT_START
          })
          this.onChunk({
            type: ChunkType.TEXT_DELTA,
            text: clearMessage
          })
          this.onChunk({
            type: ChunkType.TEXT_COMPLETE,
            text: clearMessage
          })
          final.text = clearMessage
        }

        // usage 取值优先级：chunk.totalUsage 有任一正数 → 以它为准（既有路径）；
        // 否则回退到 finish-step 暂存的核 opencode tokens（新核链路 finish 常缺 totalUsage）；
        // 两者皆无 → 维持原 0 行为。
        const totalUsage = chunk.totalUsage
        const hasTotalUsage =
          !!totalUsage &&
          [totalUsage.inputTokens, totalUsage.outputTokens, totalUsage.totalTokens].some(
            (value) => typeof value === 'number' && value > 0
          )
        let promptTokens: number
        let completionTokens: number
        let totalTokens: number
        if (hasTotalUsage) {
          promptTokens = totalUsage?.inputTokens || 0
          completionTokens = totalUsage?.outputTokens || 0
          totalTokens = totalUsage?.totalTokens || 0
        } else if (final.tokens) {
          promptTokens = final.tokens.input ?? 0
          completionTokens = final.tokens.output ?? 0
          totalTokens = promptTokens + completionTokens
        } else {
          promptTokens = totalUsage?.inputTokens || 0
          completionTokens = totalUsage?.outputTokens || 0
          totalTokens = totalUsage?.totalTokens || 0
        }
        const usage = {
          completion_tokens: completionTokens,
          prompt_tokens: promptTokens,
          total_tokens: totalTokens
        }
        const metrics = this.buildMetrics(chunk.totalUsage)
        const baseResponse = {
          text: final.text || '',
          reasoning_content: final.reasoningContent || ''
        }

        this.onChunk({
          type: ChunkType.BLOCK_COMPLETE,
          response: {
            ...baseResponse,
            usage: { ...usage },
            metrics: metrics ? { ...metrics } : undefined
          }
        })
        this.onChunk({
          type: ChunkType.LLM_RESPONSE_COMPLETE,
          response: {
            ...baseResponse,
            usage: { ...usage },
            metrics: metrics ? { ...metrics } : undefined
          }
        })
        final.tokens = undefined
        final.cost = undefined
        this.resetTimingState()
        break
      }

      // === 源和文件相关事件 ===
      case 'source':
        if (chunk.sourceType === 'url') {
          // oxlint-disable-next-line @typescript-eslint/no-unused-vars
          const { sourceType: _, ...rest } = chunk
          final.webSearchResults.push(rest)
        }
        break
      case 'file':
        // 文件相关事件，可能是图片生成
        this.onChunk({
          type: ChunkType.IMAGE_COMPLETE,
          image: {
            type: 'base64',
            images: [`data:${chunk.file.mediaType};base64,${chunk.file.base64}`]
          }
        })
        break
      case 'abort':
        this.hasEmittedError = true
        this.onChunk({
          type: ChunkType.ERROR,
          error: new DOMException('Request was aborted', 'AbortError')
        })
        break
      case 'error':
        this.hasEmittedError = true
        this.onChunk({
          type: ChunkType.ERROR,
          error: AISDKError.isInstance(chunk.error)
            ? chunk.error
            : new ProviderSpecificError({
                message: formatErrorMessage(chunk.error),
                provider: 'unknown',
                cause: chunk.error
              })
        })
        break

      default:
    }
  }

  private buildMetrics(totalUsage?: {
    inputTokens?: number | null
    outputTokens?: number | null
    totalTokens?: number | null
  }) {
    if (!totalUsage) {
      return undefined
    }

    const completionTokens = totalUsage.outputTokens ?? 0
    const now = Date.now()
    const start = this.responseStartTimestamp ?? now
    const firstToken = this.firstTokenTimestamp
    const timeFirstToken = Math.max(firstToken != null ? firstToken - start : 0, 0)
    const baseForCompletion = firstToken ?? start
    let timeCompletion = Math.max(now - baseForCompletion, 0)

    if (timeCompletion === 0 && completionTokens > 0) {
      timeCompletion = 1
    }

    return {
      completion_tokens: completionTokens,
      time_first_token_millsec: timeFirstToken,
      time_completion_millsec: timeCompletion
    }
  }
}

export default AiSdkToChunkAdapter
