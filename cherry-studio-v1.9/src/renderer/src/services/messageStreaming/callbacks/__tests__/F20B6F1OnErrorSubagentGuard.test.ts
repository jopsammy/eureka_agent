/**
 * F20 B6-3d-A · F-1 onError 类型守卫——红先证两跑用例。
 *
 * 变更档：.trae/documents/20261007_模块8_F20B63d渲染回调修复.md
 * 归因依据：test_reports/f20_live/b6/b6_3_block_degradation_analysis.md §二
 * （SUBAGENT 块唯一 error 写者 = baseCallbacks.onError possibleBlockId 腿无类型守卫；
 * D_div 误收敛 / 频道 error 事件 → findBlockIdForCompletion 取 active 块/末块 →
 * smartBlockUpdate(块, {status:ERROR})——store-only 写，WAL 仅 writing 版实证）。
 *
 * 保真纪律（§4.8 renderer-browser）：
 *  - vi.mock 一律 @renderer alias 形式；mock 导出面完整（值可桩，名字必须存在）；
 *    禁用 importOriginal。
 *  - store = 形状契约派发解释器（updateOne{ id, changes } 按载荷形状落 entities，
 *    SubagentCoverageConsistency.test.ts 同款纪律）。
 *  - BlockManager = 捕获式假替身（被测面 = findBlockIdForCompletion 选取语义 +
 *    守卫分流；activeBlockInfo / lastBlockType 由用例注入）。
 *
 * 红先证（两跑制）：RED = 反事实断言（期望旧缺陷行为 ⇒ AssertionError 证明判据有
 * 区分力）；GREEN = 正向断言（守卫后行为）。证据：test_reports/f20_live/b6/b6_3d_a/。
 */
import { describe, expect, it, vi } from 'vitest'

import { MessageBlockStatus, MessageBlockType } from '@renderer/types/newMessage'

vi.mock('@logger', () => ({
  loggerService: {
    withContext: () => ({ info: vi.fn(), warn: vi.fn(), error: vi.fn(), debug: vi.fn(), silly: vi.fn() })
  }
}))

vi.mock('@renderer/hooks/useTopic', () => ({ autoRenameTopic: vi.fn() }))

vi.mock('@renderer/i18n', () => ({ default: { t: (key: string) => key } }))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { MESSAGE_COMPLETE: 'MESSAGE_COMPLETE' },
  EventEmitter: { emit: vi.fn(), on: vi.fn(() => vi.fn()), off: vi.fn() }
}))

vi.mock('@renderer/services/NotificationService', () => ({
  NotificationService: { getInstance: () => ({ send: vi.fn().mockResolvedValue(undefined) }) }
}))

vi.mock('@renderer/services/TokenService', () => ({ estimateMessagesUsage: vi.fn().mockResolvedValue({}) }))

vi.mock('@renderer/store/messageBlock', () => ({
  isTodoWriteBlock: () => false,
  updateOneBlock: (payload: unknown) => ({ type: 'messageBlocks/updateOne', payload })
}))

vi.mock('@renderer/store/newMessage', () => ({
  selectMessagesForTopic: () => [],
  newMessagesActions: {
    updateMessage: (payload: unknown) => ({ type: 'newMessages/updateMessage', payload }),
    upsertBlockReference: (payload: unknown) => ({ type: 'newMessages/upsertBlockReference', payload })
  }
}))

vi.mock('@renderer/store/toolPermissions', () => ({ toolPermissionsActions: { clearPending: vi.fn() } }))

vi.mock('@renderer/utils', () => ({ uuid: vi.fn(() => 'mock-uuid-f1') }))

vi.mock('@renderer/utils/agentSession', () => ({ isAgentSessionTopicId: () => false }))

vi.mock('@renderer/utils/analytics', () => ({ trackTokenUsage: vi.fn() }))

vi.mock('@renderer/utils/error', () => ({
  isAbortError: () => false,
  isTimeoutError: () => false,
  serializeError: (error: Error) => ({ name: error.name, message: error.message })
}))

vi.mock('@renderer/utils/messageUtils/create', () => ({
  createBaseMessageBlock: (messageId: string, type: MessageBlockType, extra: Record<string, unknown> = {}) => ({
    id: 'mock-uuid-f1',
    messageId,
    type,
    createdAt: new Date().toISOString(),
    status: MessageBlockStatus.PROCESSING,
    ...extra
  }),
  createErrorBlock: (messageId: string, error: unknown) => ({
    id: 'mock-uuid-f1',
    messageId,
    type: MessageBlockType.ERROR,
    status: MessageBlockStatus.SUCCESS,
    createdAt: new Date().toISOString(),
    error
  })
}))

vi.mock('@renderer/utils/messageUtils/find', () => ({
  // 形状复刻：findAllBlocks(message) → 消息 blocks 引用序列实体
  findAllBlocks: (message: { blocks?: string[] }) => (message?.blocks ?? []),
  getMainTextContent: () => ''
}))

vi.mock('@renderer/utils/window', () => ({ isFocused: () => true, isOnHomePage: () => true }))

vi.mock('ai', () => ({ NoOutputGeneratedError: { isInstance: () => false } }))

import { createBaseCallbacks } from '../baseCallbacks'

const MESSAGE_ID = 'msg-f1'
const TOPIC_ID = 'topic-f1'

interface FakeBlockManager {
  activeBlockInfo: { id: string; type: MessageBlockType } | null
  initialPlaceholderBlockId: string | null
  lastBlockType: MessageBlockType | null
  resolveMessageId: (id: string) => string
  smartBlockUpdate: ReturnType<typeof vi.fn>
  handleBlockTransition: ReturnType<typeof vi.fn>
}

interface Ctx {
  callbacks: ReturnType<typeof createBaseCallbacks>
  entities: Record<string, Record<string, unknown>>
  messages: Record<string, Record<string, unknown>>
  dispatched: unknown[]
  blockManager: FakeBlockManager
  setBlocks: (ids: string[]) => void
}

const setup = (): Ctx => {
  const entities: Record<string, Record<string, unknown>> = {}
  const messages: Record<string, Record<string, unknown>> = {
    [MESSAGE_ID]: { id: MESSAGE_ID, topicId: TOPIC_ID, blocks: [] as string[] }
  }
  const dispatched: unknown[] = []
  const dispatch = (action: unknown) => {
    dispatched.push(action)
    const p = (action as { payload?: unknown })?.payload
    if (!p || typeof p !== 'object') return
    const row = p as Record<string, unknown>
    if ('changes' in row && 'id' in row && !('type' in row)) {
      entities[row.id as string] = {
        ...(entities[row.id as string] ?? { id: row.id }),
        ...(row.changes as object),
        id: row.id as string
      }
    }
  }
  const blockManager: FakeBlockManager = {
    activeBlockInfo: null,
    initialPlaceholderBlockId: null,
    lastBlockType: null,
    resolveMessageId: (id: string) => id,
    // 忠实替身：镜像 updateOneBlock 派发语义（changes 合并落 entities + 补 id）
    smartBlockUpdate: vi.fn((id: string, changes: Record<string, unknown>) => {
      entities[id] = { ...(entities[id] ?? { id }), ...changes, id }
    }),
    handleBlockTransition: vi.fn().mockResolvedValue(undefined)
  }
  const callbacks = createBaseCallbacks({
    blockManager: blockManager as never,
    dispatch,
    getState: () => ({ messageBlocks: { entities }, messages: { entities } }) as never,
    topicId: TOPIC_ID,
    assistantMsgId: MESSAGE_ID,
    saveUpdatesToDB: vi.fn().mockResolvedValue(undefined),
    assistant: {} as never
  })
  return {
    callbacks,
    entities,
    messages,
    dispatched,
    blockManager,
    setBlocks: (ids: string[]) => {
      ;(messages[MESSAGE_ID].blocks as string[]).push(...ids)
    }
  }
}

const subagentBlock = (id: string, childSessionId: string) => ({
  id,
  messageId: MESSAGE_ID,
  type: MessageBlockType.SUBAGENT,
  status: MessageBlockStatus.WRITING,
  childSessionId,
  ref: 'task_' + childSessionId,
  createdAt: new Date().toISOString()
})

const textBlock = (id: string, status: MessageBlockStatus) => ({
  id,
  messageId: MESSAGE_ID,
  type: MessageBlockType.MAIN_TEXT,
  status,
  content: '',
  createdAt: new Date().toISOString()
})

const ddivError = () => new Error('converge: exchange idle (D_div false convergence)') as never

describe('F20 B6-3d F-1 GREEN：onError 守卫后行为（正向断言）', () => {
  it('GREEN① active 块腿：activeBlockInfo = SUBAGENT 委派块 ⇒ 不被翻 error（保持 writing）且零 smartBlockUpdate', async () => {
    const ctx = setup()
    ctx.entities['blk_subagent_ses_f1a'] = subagentBlock('blk_subagent_ses_f1a', 'ses_f1a')
    ctx.setBlocks(['blk_subagent_ses_f1a'])
    ctx.blockManager.activeBlockInfo = { id: 'blk_subagent_ses_f1a', type: MessageBlockType.SUBAGENT }
    ctx.blockManager.lastBlockType = MessageBlockType.SUBAGENT
    await (ctx.callbacks.onError as (e: never) => Promise<void>)(ddivError())

    // 守卫核心：委派块保持 writing（D_div 误收敛不得终态化活体委派块）
    expect(ctx.entities['blk_subagent_ses_f1a'].status).toBe(MessageBlockStatus.WRITING)
    // 终态化写未发生（该腿唯一出口 = smartBlockUpdate）
    expect(ctx.blockManager.smartBlockUpdate).not.toHaveBeenCalled()
    // onError 其余面不变：消息级 error 仍落（AssistantMessageStatus.ERROR）
    const updateMessage = ctx.dispatched.find(
      (a) => (a as { type?: string } | undefined)?.type === 'newMessages/updateMessage'
    ) as { payload?: { updates?: { status?: string } } } | undefined
    expect(updateMessage?.payload?.updates?.status).toBe('error')
  })

  it('GREEN② 末块回退腿：activeBlockInfo 空 + 末块 = SUBAGENT（B6-3c task2 形态）⇒ 不被翻 error', async () => {
    const ctx = setup()
    ctx.entities['blk_text_ok'] = textBlock('blk_text_ok', MessageBlockStatus.SUCCESS)
    ctx.entities['blk_subagent_ses_f1b'] = subagentBlock('blk_subagent_ses_f1b', 'ses_f1b')
    ctx.setBlocks(['blk_text_ok', 'blk_subagent_ses_f1b'])
    ctx.blockManager.lastBlockType = MessageBlockType.MAIN_TEXT
    await (ctx.callbacks.onError as (e: never) => Promise<void>)(ddivError())

    expect(ctx.entities['blk_subagent_ses_f1b'].status).toBe(MessageBlockStatus.WRITING)
    expect(ctx.blockManager.smartBlockUpdate).not.toHaveBeenCalled()
  })

  it('GREEN③ 守卫不过拦：active 块 = MAIN_TEXT（streaming）⇒ 照旧终态化为 ERROR（既有行为零变化）', async () => {
    const ctx = setup()
    ctx.entities['blk_text_live'] = textBlock('blk_text_live', MessageBlockStatus.STREAMING)
    ctx.setBlocks(['blk_text_live'])
    ctx.blockManager.activeBlockInfo = { id: 'blk_text_live', type: MessageBlockType.MAIN_TEXT }
    ctx.blockManager.lastBlockType = MessageBlockType.MAIN_TEXT
    await (ctx.callbacks.onError as (e: never) => Promise<void>)(ddivError())

    // 非 SUBAGENT 目标照旧被终态化（possibleBlockId 腿不受守卫影响）
    expect(ctx.entities['blk_text_live'].status).toBe(MessageBlockStatus.ERROR)
    expect(ctx.blockManager.smartBlockUpdate).toHaveBeenCalledTimes(1)
    expect(ctx.blockManager.smartBlockUpdate.mock.calls[0][0]).toBe('blk_text_live')
  })
})
