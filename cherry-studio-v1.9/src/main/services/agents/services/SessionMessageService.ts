import { randomUUID } from 'node:crypto'

import { loggerService } from '@logger'
import type {
  AgentPersistedMessage,
  AgentSessionMessageEntity,
  CreateSessionMessageRequest,
  GetAgentSessionResponse,
  ListOptions
} from '@types'
import type { TextStreamPart } from 'ai'
import { and, eq } from 'drizzle-orm'

import { BaseService } from '../BaseService'
import { sessionMessagesTable, sessionsTable } from '../database/schema'
import { agentMessageRepository } from '../database/sessionMessageRepository'
import type { AgentServiceInterface, AgentStreamEvent } from '../interfaces/AgentStreamInterface'
// All agent runtimes are provided by the opencode core (EurekaAgentService).
import { assertMadokaEnabled } from '../../madokaActivity'
import EurekaAgentService, { type EurekaAgentServiceOptions } from './EurekaAgentService'
import { sessionService } from './SessionService'
import { workspaceKeyFromPaths } from './workspaceKey'

/**
 * Registry mapping agent types to their streaming service constructors.
 * New agent runtimes must register here so session messages are routed to the
 * correct service. Unknown types fall back to the opencode core runtime.
 */
const SERVICE_REGISTRY: Record<string, new (options?: EurekaAgentServiceOptions) => AgentServiceInterface> = {
  'code-agent': EurekaAgentService,
  'eureka': EurekaAgentService
}

/** Fallback service constructor for agent types not present in SERVICE_REGISTRY. */
const DEFAULT_SERVICE_CTOR: new (options?: EurekaAgentServiceOptions) => AgentServiceInterface = EurekaAgentService

const logger = loggerService.withContext('SessionMessageService')

/**
 * 统一思考档位 → 会话 variant（2026-12-10，reasoning-level-control）。
 * 显式 `auto` → 字面 `'auto'`（核短路为空 options，重置残留档位）；`off|low|medium|high|max`
 * → 同名 variant；缺省/非法 → `undefined`（不携带字段 = 从未设置，沿用 provider 默认）。
 * 注：canonical 档位集合与 renderer `agentReasoningLevel` 同源；此处仅做字符串归一，
 * **不复制任何 provider 方言 / options 值**（方言唯一真源 = 模块i Python）。
 */
function resolveReasoningVariant(level: unknown): string | undefined {
  if (typeof level !== 'string') return undefined
  const normalized = level.trim().toLowerCase()
  if (!normalized) return undefined
  if (normalized === 'auto') return 'auto'
  return ['off', 'low', 'medium', 'high', 'max'].includes(normalized) ? normalized : undefined
}

type SessionStreamResult = {
  stream: ReadableStream<TextStreamPart<Record<string, any>>>
  completion: Promise<{
    userMessage?: AgentSessionMessageEntity
    assistantMessage?: AgentSessionMessageEntity
  }>
}

/** 2026-12-17：由 accessible_paths 同源派生 workspace_key（支持数组或 JSON 字符串形态）。 */
function workspaceKeyFromSessionPaths(rawPaths: unknown): string | null {
  if (Array.isArray(rawPaths)) {
    return workspaceKeyFromPaths(rawPaths.filter((item): item is string => typeof item === 'string'))
  }
  if (typeof rawPaths === 'string' && rawPaths !== '') {
    try {
      const parsed = JSON.parse(rawPaths) as unknown
      if (Array.isArray(parsed)) {
        return workspaceKeyFromPaths(parsed.filter((item): item is string => typeof item === 'string'))
      }
    } catch {
      return null
    }
  }
  return null
}

export type CreateMessageOptions = {
  /** When true, persist user+assistant messages to DB on stream complete. Use for headless callers (channels, scheduler) where no UI handles persistence. */
  persist?: boolean
  /** Optional display-safe user content for persistence. When set, this is stored instead of req.content (which may contain security wrappers not meant for display). */
  displayContent?: string
  /** Images to persist in the user message for UI display (not sent to AI model). */
  images?: Array<{ data: string; media_type: string }>
}

// Ensure errors emitted through SSE are serializable
function serializeError(error: unknown): { message: string; name?: string; stack?: string } {
  if (error instanceof Error) {
    return {
      message: error.message,
      name: error.name,
      stack: error.stack
    }
  }

  if (typeof error === 'string') {
    return { message: error }
  }

  return {
    message: 'Unknown error'
  }
}

class TextStreamAccumulator {
  private textBuffer = ''
  private totalText = ''
  private readonly toolCalls = new Map<string, { toolName?: string; input?: unknown }>()
  private readonly toolResults = new Map<string, unknown>()

  add(part: TextStreamPart<Record<string, any>>): void {
    switch (part.type) {
      case 'text-start':
        this.textBuffer = ''
        break
      case 'text-delta':
        if (part.text) {
          this.textBuffer = part.text
        }
        break
      case 'text-end': {
        const blockText = (part.providerMetadata?.text?.value as string | undefined) ?? this.textBuffer
        if (blockText) {
          this.totalText += blockText
        }
        this.textBuffer = ''
        break
      }
      case 'tool-call':
        if (part.toolCallId) {
          const legacyPart = part as typeof part & {
            args?: unknown
            providerMetadata?: { raw?: { input?: unknown } }
          }
          this.toolCalls.set(part.toolCallId, {
            toolName: part.toolName,
            input: part.input ?? legacyPart.args ?? legacyPart.providerMetadata?.raw?.input
          })
        }
        break
      case 'tool-result':
        if (part.toolCallId) {
          const legacyPart = part as typeof part & {
            result?: unknown
            providerMetadata?: { raw?: unknown }
          }
          this.toolResults.set(part.toolCallId, part.output ?? legacyPart.result ?? legacyPart.providerMetadata?.raw)
        }
        break
      default:
        break
    }
  }

  getText(): string {
    return (this.totalText + this.textBuffer).replace(/\n+$/, '')
  }
}

export class SessionMessageService extends BaseService {
  private static instance: SessionMessageService | null = null

  static getInstance(): SessionMessageService {
    if (!SessionMessageService.instance) {
      SessionMessageService.instance = new SessionMessageService()
    }
    return SessionMessageService.instance
  }

  async sessionMessageExists(id: number): Promise<boolean> {
    const database = await this.getDatabase()
    const result = await database
      .select({ id: sessionMessagesTable.id })
      .from(sessionMessagesTable)
      .where(eq(sessionMessagesTable.id, id))
      .limit(1)

    return result.length > 0
  }

  async listSessionMessages(
    sessionId: string,
    options: ListOptions = {}
  ): Promise<{ messages: AgentSessionMessageEntity[] }> {
    // Get messages with pagination
    const database = await this.getDatabase()
    const baseQuery = database
      .select()
      .from(sessionMessagesTable)
      .where(eq(sessionMessagesTable.session_id, sessionId))
      .orderBy(sessionMessagesTable.created_at)

    const result =
      options.limit !== undefined
        ? options.offset !== undefined
          ? await baseQuery.limit(options.limit).offset(options.offset)
          : await baseQuery.limit(options.limit)
        : await baseQuery

    const messages = result.map((row) => this.deserializeSessionMessage(row))

    return { messages }
  }

  async deleteSessionMessage(sessionId: string, messageId: number): Promise<boolean> {
    const database = await this.getDatabase()
    const result = await database
      .delete(sessionMessagesTable)
      .where(and(eq(sessionMessagesTable.id, messageId), eq(sessionMessagesTable.session_id, sessionId)))

    return result.rowsAffected > 0
  }

  async createSessionMessage(
    session: GetAgentSessionResponse,
    messageData: CreateSessionMessageRequest,
    abortController: AbortController,
    options?: CreateMessageOptions
  ): Promise<SessionStreamResult> {
    return await this.startSessionMessageStream(session, messageData, abortController, options)
  }

  private async startSessionMessageStream(
    session: GetAgentSessionResponse,
    req: CreateSessionMessageRequest,
    abortController: AbortController,
    options?: CreateMessageOptions
  ): Promise<SessionStreamResult> {
    // f26 W4-M1c（C5）：eureka agent 类型在 madoka 关闭（chatbox）时不可路由。
    // `code-agent`（纯 chatbox 运行面）不受影响；eureka 特有面（服务/U6 part/镜像会话/委派森林/
    // A3/prompt）都由该路由入口进入，故此项为 eureka 特有面的主门控点之一。
    if (session.agent_type === 'eureka') {
      assertMadokaEnabled('eureka-agent-routing')
    }
    const agentSessionId = await this.getLastAgentSessionId(session.id)
    logger.debug('Session Message stream message data:', { message: req, session_id: agentSessionId })

    // Route to the streaming service registered for the session's agent type.
    // Both 'code-agent' and 'eureka' are driven by the opencode core.
    // publishToBus=false：本桥接经 ReadableStream 走 HTTP SSE 返回给 renderer，
    // 若同时经 SessionStreamBus 发射会造成 GUI 会话双渲染（两条回复）。
    const ServiceCtor = SERVICE_REGISTRY[session.agent_type] ?? DEFAULT_SERVICE_CTOR
    const agentService = new ServiceCtor({ publishToBus: false })

    // 思考档位（2026-12-10）：请求携带的统一档位经 helper 映射为会话 variant 并透传 invoke；
    // 缺省（从未设置）不携带，`auto` 显式发送（核短路空 options，重置残留档位）。
    const reasoningVariant = resolveReasoningVariant((req as { reasoningLevel?: unknown }).reasoningLevel)
    const thinkingOptions = {
      effort: req.effort,
      thinking: req.thinking,
      // f45 B7e：本回合所选自定义 agent（缺省 = eureka，主进程回退旧行为）。
      agent: req.agent,
      ...(reasoningVariant ? { variant: reasoningVariant } : {})
    } as { effort?: typeof req.effort; thinking?: typeof req.thinking; agent?: string; variant?: string }

    const agentStream = await agentService.invoke(
      req.content,
      session,
      abortController,
      agentSessionId,
      thinkingOptions,
      undefined
    )
    const accumulator = new TextStreamAccumulator()

    let resolveCompletion!: (value: {
      userMessage?: AgentSessionMessageEntity
      assistantMessage?: AgentSessionMessageEntity
    }) => void
    let rejectCompletion!: (reason?: unknown) => void

    const completion = new Promise<{
      userMessage?: AgentSessionMessageEntity
      assistantMessage?: AgentSessionMessageEntity
    }>((resolve, reject) => {
      resolveCompletion = resolve
      rejectCompletion = reject
    })

    let finished = false
    // F17 R5 M7（2026-10-06，变更档 20261006_模块0_F17R5B1终态合成修复.md）：本流是否
    // 已发出过终态 chunk（finish/abort/error）——complete/cancelled 收口补帧的幂等前置。
    let terminalChunkSent = false

    const cleanup = () => {
      if (finished) return
      finished = true
      agentStream.removeAllListeners()
    }

    const stream = new ReadableStream<TextStreamPart<Record<string, any>>>({
      start: (controller) => {
        agentStream.on('data', async (event: AgentStreamEvent) => {
          if (finished) return
          try {
            switch (event.type) {
              case 'chunk': {
                const chunk = event.chunk as TextStreamPart<Record<string, any>> | undefined
                if (!chunk) {
                  logger.warn('Received agent chunk event without chunk payload')
                  return
                }

                accumulator.add(chunk)
                controller.enqueue(chunk)
                // F17 R5 M7：终态 chunk 标记（幂等前置；正常回合由 step.ended 先发 finish）。
                if (chunk.type === 'finish' || chunk.type === 'abort' || chunk.type === 'error') {
                  terminalChunkSent = true
                }
                break
              }

              case 'error': {
                const stderrMessage = (event as any)?.data?.stderr as string | undefined
                const underlyingError = event.error ?? (stderrMessage ? new Error(stderrMessage) : undefined)
                cleanup()
                const streamError = underlyingError ?? new Error('Stream error')
                controller.error(streamError)
                rejectCompletion(serializeError(streamError))
                break
              }

              case 'complete': {
                cleanup()
                // F17 R5 M7（2026-10-06，变更档 20261006_模块0_F17R5B1终态合成修复.md）：
                // 流正常收口而本流此前未发出终态 chunk 时，close 前合成 finish——否则渲染层
                // 收 [DONE] 关流而适配器 done→break 不触 onComplete，消息永久悬挂在 processing
                // （「永久转圈」根因；R4C C6 定谳。断桥跨过 step.ended 终态事件时必现：
                // 正常回合的 finish 由 subscribeTurn 收到 step.ended 时先发，此路径为收口兜底）。
                // 幂等：已发过终态（finish/abort/error）不重复合成。
                if (!terminalChunkSent) {
                  try {
                    terminalChunkSent = true
                    controller.enqueue({
                      type: 'finish',
                      finishReason: 'stop'
                    } as unknown as TextStreamPart<Record<string, any>>)
                    logger.info('F17 R5 M7 terminal synthesis', {
                      type: 'finish',
                      sessionId: session.id,
                      reason: 'complete-without-terminal-chunk'
                    })
                  } catch (error) {
                    logger.warn('F17 R5 M7 terminal synthesis enqueue failed (non-fatal)', {
                      sessionId: session.id,
                      error: error instanceof Error ? error.message : String(error)
                    })
                  }
                }
                controller.close()
                // 写回内核会话映射（供下一轮复用同一 opencode 会话；无论是否 persist）
                const resolvedSessionId = agentStream.sdkSessionId || agentSessionId
                await this.persistAgentSessionId(session.id, resolvedSessionId)
                if (options?.persist) {
                  // Read SDK session_id from the stream object (set by the agent service on init)
                  logger.debug('Persisting headless exchange with agent session ID', {
                    sdkSessionId: agentStream.sdkSessionId,
                    fallback: agentSessionId,
                    resolved: resolvedSessionId
                  })
                  this.persistHeadlessExchange(
                    session,
                    options?.displayContent ?? req.content,
                    accumulator.getText(),
                    resolvedSessionId,
                    options?.images
                  )
                    .then(resolveCompletion)
                    .catch((err) => {
                      logger.error('Failed to persist headless exchange', err as Error)
                      resolveCompletion({})
                    })
                } else {
                  resolveCompletion({})
                }
                break
              }

              case 'cancelled': {
                cleanup()
                // F17 R5 M7（2026-10-06）：中止路径（用户停止/断连取消后的 cancelled 事件）
                // 同样在 close 前补终态 abort——渲染层经适配器 abort 分支（ERROR chunk
                // AbortError → baseCallbacks 中止语义）收口，不得静默 close（同根因，
                // complete/cancelled 两条收口路径同构修复）。
                if (!terminalChunkSent) {
                  try {
                    terminalChunkSent = true
                    controller.enqueue({ type: 'abort' } as unknown as TextStreamPart<Record<string, any>>)
                    logger.info('F17 R5 M7 terminal synthesis', {
                      type: 'abort',
                      sessionId: session.id,
                      reason: 'cancelled-without-terminal-chunk'
                    })
                  } catch (error) {
                    logger.warn('F17 R5 M7 terminal synthesis enqueue failed (non-fatal)', {
                      sessionId: session.id,
                      error: error instanceof Error ? error.message : String(error)
                    })
                  }
                }
                controller.close()
                // 部分回复后中断：也写回映射，下一轮续用同一 opencode 会话
                const resolvedCancelledSessionId = agentStream.sdkSessionId || agentSessionId
                // F20 R1-F1（2026-10-06）：cancelled 状态也登记——sessions 行缺失
                //（出生-登记分叉活体，R1 实测中止回合 agents.db 零行）时先补登记，
                // 映射 UPDATE 才有落点；结果 info 落盘（活测 L-5 观测面）。
                const rowRegistered = await this.ensureSessionRowForAbortPersistence(session)
                await this.persistAgentSessionId(session.id, resolvedCancelledSessionId)
                logger.info('F20 R1-F1 cancelled-turn mapping persisted', {
                  sessionId: session.id,
                  kernelSessionId: resolvedCancelledSessionId,
                  rowRegistered
                })
                if (options?.persist) {
                  const partialText = accumulator.getText()
                  if (partialText) {
                    this.persistHeadlessExchange(
                      session,
                      options?.displayContent ?? req.content,
                      partialText,
                      resolvedCancelledSessionId,
                      options?.images
                    )
                      .then(resolveCompletion)
                      .catch((err) => {
                        logger.error('Failed to persist cancelled exchange', err as Error)
                        resolveCompletion({})
                      })
                  } else {
                    resolveCompletion({})
                  }
                } else {
                  resolveCompletion({})
                }
                break
              }

              default:
                logger.warn('Unknown event type from agent service:', {
                  type: event.type
                })
                break
            }
          } catch (error) {
            cleanup()
            controller.error(error)
            rejectCompletion(serializeError(error))
          }
        })
      },
      cancel: (reason) => {
        // S3a 修复（2026-08-14）：流被取消（客户端断开/API server reader.cancel）时，
        // 必须先持久化内核会话映射，再 abort + 移除监听器。此前顺序是先 cleanup()
        // 移除 agentStream 所有监听器再 abort——EurekaAgentService 随后 emit 的
        // cancelled 事件无人处理，persistAgentSessionId 永不执行，agent_session_id
        // 丢失 → 重启后 GetHistory 无映射返回空历史（白板）。实测证据：16:18/16:49
        // 正常完成会话有 Persisted 日志，17:02/17:05 中止会话无。
        const cancelledSdkSessionId = agentStream.sdkSessionId
        if (cancelledSdkSessionId) {
          // F20 R1-F1（2026-10-06）：cancel 回调路径与 cancelled 事件路径同构——
          // 先保障 sessions 行在场（缺失即补登记），persist 结果 info 落盘（L-5）。
          void (async () => {
            const rowRegistered = await this.ensureSessionRowForAbortPersistence(session)
            await this.persistAgentSessionId(session.id, cancelledSdkSessionId)
            logger.info('F20 R1-F1 cancelled-turn mapping persisted', {
              sessionId: session.id,
              kernelSessionId: cancelledSdkSessionId,
              rowRegistered
            })
          })().catch((error) => {
            logger.error('F20 R1-F1 cancel-path mapping persistence failed', {
              sessionId: session.id,
              kernelSessionId: cancelledSdkSessionId,
              error
            })
          })
        }
        cleanup()
        abortController.abort(typeof reason === 'string' ? reason : 'stream cancelled')
        resolveCompletion({})
      }
    })

    return { stream, completion }
  }

  /**
   * Persist user + assistant messages for headless callers (channels, scheduler)
   * that have no UI to handle persistence via IPC.
   */
  private async persistHeadlessExchange(
    session: GetAgentSessionResponse,
    userContent: string,
    assistantContent: string,
    agentSessionId: string,
    images?: Array<{ data: string; media_type: string }>
  ): Promise<{ userMessage?: AgentSessionMessageEntity; assistantMessage?: AgentSessionMessageEntity }> {
    const now = new Date().toISOString()
    const userMsgId = randomUUID()
    const assistantMsgId = randomUUID()
    const userBlockId = randomUUID()
    const assistantBlockId = randomUUID()
    const topicId = `agent-session:${session.id}`

    // Build image blocks for user message
    const imageBlocks: Array<{
      id: string
      messageId: string
      type: string
      createdAt: string
      status: string
      url: string
    }> = []
    if (images && images.length > 0) {
      for (const img of images) {
        imageBlocks.push({
          id: randomUUID(),
          messageId: userMsgId,
          type: 'image',
          createdAt: now,
          status: 'success',
          url: `data:${img.media_type};base64,${img.data}`
        })
      }
    }

    const userPayload = {
      message: {
        id: userMsgId,
        role: 'user' as const,
        assistantId: session.agent_id,
        topicId,
        createdAt: now,
        status: 'success',
        blocks: [userBlockId, ...imageBlocks.map((b) => b.id)]
      },
      blocks: [
        {
          id: userBlockId,
          messageId: userMsgId,
          type: 'main_text',
          createdAt: now,
          status: 'success',
          content: userContent
        },
        ...imageBlocks
      ]
    } as AgentPersistedMessage

    const assistantPayload = {
      message: {
        id: assistantMsgId,
        role: 'assistant' as const,
        assistantId: session.agent_id,
        topicId,
        createdAt: now,
        status: 'success',
        blocks: [assistantBlockId],
        modelId: session.model
      },
      blocks: [
        {
          id: assistantBlockId,
          messageId: assistantMsgId,
          type: 'main_text',
          createdAt: now,
          status: 'success',
          content: assistantContent
        }
      ]
    } as AgentPersistedMessage

    const result = await agentMessageRepository.persistExchange({
      sessionId: session.id,
      agentSessionId,
      user: { payload: userPayload, createdAt: now },
      assistant: { payload: assistantPayload, createdAt: now }
    })

    logger.info('Persisted headless exchange', {
      sessionId: session.id,
      userMessageId: userMsgId,
      assistantMessageId: assistantMsgId
    })

    return result
  }

  private async getLastAgentSessionId(sessionId: string): Promise<string> {
    try {
      const database = await this.getDatabase()
      // 映射已收敛到 sessions 表（cherry session ↔ opencode session 指针），
      // 不再依赖 session_messages（该表已不再存 GUI 消息副本）。
      const result = await database
        .select({ agent_session_id: sessionsTable.agent_session_id })
        .from(sessionsTable)
        .where(eq(sessionsTable.id, sessionId))
        .limit(1)

      logger.silly('Last agent session ID result:', { agentSessionId: result[0]?.agent_session_id, sessionId })
      return result[0]?.agent_session_id || ''
    } catch (error) {
      logger.error('Failed to get last agent session ID', {
        sessionId,
        error
      })
      return ''
    }
  }

  /**
   * 把本次 invoke 得到的内核会话 id 写回 sessions 表（映射指针）。
   * 下一轮消息据此复用同一 opencode 会话，上下文拼接由 opencode 原生完成。
   *
   * D1 子件④（2026-09-25，变更档 20260925_模块0_D1登记链核镜像与来源过滤落地.md）：
   * 与核镜像登记器合流防双写竞态——以 agent_session_id 幂等键仲裁。镜像登记器
   * （核 session.created 事件驱动）可能在回合结束前已登记同一核 id 的镜像行，
   * 直接 UPDATE 本行会撞 data_0005 UNIQUE 部分索引导致映射丢失。仲裁规则：
   * 镜像行（configuration 含 mirror:true 标记）并入本行——先重指后删除
   * （data_0005 同款顺序硬约束）；UI 行承载用户面身份（渲染层 Dexie topicId 键
   * agent-session:<cherryId>/排序），不可删。非镜像行占用 = 真实双写冲突，
   * fail-closed 不写不删、错误落盘。
   */
  /**
   * F20 R1-F1（2026-10-06，变更档 20261005_模块0_F20E1E2停止链路修复.md）：
   * abort/cancel 路径的会话登记保障——sessions 行缺失（「出生-登记分叉」活体：R1
   * 实测主回合被中止 ⇒ agents.db 零行、父映射 + 子登记全灭）时先补登记最小行
   *（source='user'，归属/模型取自会话对象），persistAgentSessionId 的映射 UPDATE
   * 才有落点（UPDATE 命中 0 行即静默丢映射）。幂等：行已在场零写入。
   * 子登记（registerChildSession）以父行在场为前提——父行保障即修复「全灭」的根。
   */
  private async ensureSessionRowForAbortPersistence(session: GetAgentSessionResponse): Promise<boolean> {
    try {
      const database = await this.getDatabase()
      const existing = await database
        .select({ id: sessionsTable.id })
        .from(sessionsTable)
        .where(eq(sessionsTable.id, session.id))
        .limit(1)
      if (existing[0]?.id) return false
      const now = new Date().toISOString()
      await database.insert(sessionsTable).values({
        id: session.id,
        agent_type: session.agent_type,
        agent_id: session.agent_id,
        name: session.name || session.id,
        accessible_paths: session.accessible_paths ? JSON.stringify(session.accessible_paths) : null,
        // 2026-12-17：#4 遗留 NULL 写路径收口——与 createSession/registerKernelMirrorSession 同源
        // 派生 workspace_key（严格过滤后不再有无归属行被永久隐藏）。
        workspace_key: workspaceKeyFromSessionPaths(session.accessible_paths),
        model: session.model || '',
        // D1 子件④同款来源标记口径：UI 会话补登记 = 'user'
        source: 'user',
        sort_order: 0,
        created_at: now,
        updated_at: now
      })
      logger.info('F20 R1-F1 abort persistence: missing session row registered', { sessionId: session.id })
      return true
    } catch (error) {
      // 登记失败不吞映射写回（persist 继续，行在场与否由其 UPDATE 自行裁决）
      logger.error('F20 R1-F1 abort persistence: session row ensure failed (mapping write continues)', {
        sessionId: session.id,
        error
      })
      return false
    }
  }

  private async persistAgentSessionId(sessionId: string, agentSessionId: string): Promise<void> {
    if (!agentSessionId) return
    try {
      // 2026-12-12 会话二重投影修复：合并/收敛逻辑单一实现下沉到 SessionService。
      // 此处只委托（幂等），保持持久化路径「不抛」语义（失败落日志，回合不中断）。
      await sessionService.bindKernelSessionMapping(sessionId, agentSessionId)
      logger.debug('Persisted agent session id mapping', { sessionId, agentSessionId })
    } catch (error) {
      logger.error('Failed to persist agent session id', { sessionId, agentSessionId, error })
    }
  }

  private deserializeSessionMessage(data: any): AgentSessionMessageEntity {
    if (!data) return data

    const deserialized = { ...data }

    // Parse content JSON
    if (deserialized.content && typeof deserialized.content === 'string') {
      try {
        deserialized.content = JSON.parse(deserialized.content)
      } catch (error) {
        logger.warn(`Failed to parse content JSON:`, error as Error)
      }
    }

    // Parse metadata JSON
    if (deserialized.metadata && typeof deserialized.metadata === 'string') {
      try {
        deserialized.metadata = JSON.parse(deserialized.metadata)
      } catch (error) {
        logger.warn(`Failed to parse metadata JSON:`, error as Error)
      }
    }

    return deserialized
  }
}

export const sessionMessageService = SessionMessageService.getInstance()
