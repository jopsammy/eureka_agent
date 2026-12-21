/**
 * R12 案2 (a) 承 F20 B6-3d F-1：onComplete 终态化类型守卫——红先证两跑用例。
 *
 * 背景（R12 现场取证）：补产展示流自收口（messageThunk setupChannelStream，R12 案2 a）
 * 经既有 complete() → adapter finish → onComplete(success) 收尾；展示流消息末块 =
 * restored SUBAGENT 委派卡（activeBlockInfo 已置空，F19 R2 :492-497 已知污染面：
 * 「stream 收尾 findBlockIdForCompletion 命中 activeBlockInfo / 末块时以 legacy
 * 'success' finalize」）⇒ 无守卫时第三态（UNKNOWN）委派卡被写 success（store+Dexie
 * 污染第三态，拦断 C4 覆盖守卫）。
 *
 * 修复：onComplete 侧与 onError 侧同款 SUBAGENT 类型守卫（skip legacy finalize；
 * 委派块生命周期归 subagentCallbacks / delegationAbort / E2 写者分权表）。
 *
 * 红先证（两跑制）：
 *   - GREEN（默认）：守卫后行为（委派卡保持第三态 + 零 smartBlockUpdate；非委派块零变化）。
 *   - RED（$env:R12B_ONCOMPLETE_RED='1'）：反事实断言（期望旧缺陷行为）——修后必 AssertionError
 *     （证明判据有区分力、非恒真）。证据：test_reports/f21/r12/b/。
 *
 * 保真纪律：与 F20B6F1OnErrorSubagentGuard.test.ts 同款（形状契约 dispatch 解释器 +
 * 捕获式 BlockManager 假替身 + @renderer alias mock 面完整）。
 */
import { describe, expect, it, vi } from 'vitest'

import { AssistantMessageStatus, MessageBlockStatus, MessageBlockType } from '@renderer/types/newMessage'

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

vi.mock('@renderer/utils', () => ({ uuid: vi.fn(() => 'mock-uuid-r12b') }))

vi.mock('@renderer/utils/agentSession', () => ({ isAgentSessionTopicId: () => false }))

vi.mock('@renderer/utils/analytics', () => ({ trackTokenUsage: vi.fn() }))

vi.mock('@renderer/utils/error', () => ({
  isAbortError: () => false,
  isTimeoutError: () => false,
  serializeError: (error: Error) => ({ name: error.name, message: error.message })
}))

vi.mock('@renderer/utils/messageUtils/create', () => ({
  createBaseMessageBlock: (messageId: string, type: MessageBlockType, extra: Record<string, unknown> = {}) => ({
    id: 'mock-uuid-r12b',
    messageId,
    type,
    createdAt: new Date().toISOString(),
    status: MessageBlockStatus.PROCESSING,
    ...extra
  }),
  createErrorBlock: (messageId: string, error: unknown) => ({
    id: 'mock-uuid-r12b',
    messageId,
    type: MessageBlockType.ERROR,
    status: MessageBlockStatus.SUCCESS,
    createdAt: new Date().toISOString(),
    error
  })
}))

// 形状复刻（器械自检——防「mock 返回 id 串而真实现返回实体」的假绿/假红）：
// findAllBlocks(message) → 消息 blocks 引用序列**实体**（BlockManager 假替身同源 entities）。
const hoistedFind = vi.hoisted(() => ({ entities: {} as Record<string, any> }))
vi.mock('@renderer/utils/messageUtils/find', () => ({
  findAllBlocks: (message: { blocks?: string[] }) =>
    (message?.blocks ?? []).map((id) => hoistedFind.entities[id]).filter(Boolean),
  getMainTextContent: () => ''
}))

vi.mock('@renderer/utils/window', () => ({ isFocused: () => true, isOnHomePage: () => true }))

vi.mock('ai', () => ({ NoOutputGeneratedError: { isInstance: () => false } }))

import { createBaseCallbacks } from '../baseCallbacks'

const RED_RUN = typeof process !== 'undefined' && process.env?.R12B_ONCOMPLETE_RED === '1'

const MESSAGE_ID = 'msg-r12b-complete'
const TOPIC_ID = 'topic-r12b-complete'

interface Ctx {
  callbacks: ReturnType<typeof createBaseCallbacks>
  entities: Record<string, Record<string, unknown>>
  dispatched: unknown[]
  blockManager: {
    activeBlockInfo: { id: string; type: MessageBlockType } | null
    initialPlaceholderBlockId: string | null
    lastBlockType: MessageBlockType | null
    resolveMessageId: (id: string) => string
    smartBlockUpdate: ReturnType<typeof vi.fn>
    handleBlockTransition: ReturnType<typeof vi.fn>
  }
  setBlocks: (ids: string[]) => void
}

const setup = (): Ctx => {
  const entities: Record<string, Record<string, unknown>> = {}
  hoistedFind.entities = entities
  // 消息面独立实体表（器械自检：曾把 messageBlocks.entities 误接到 messages.entities
  // ⇒ findBlockIdForCompletion 早退 ⇒ 假绿。此处 messageBlocks/messages 双面分离）。
  const messageEntities: Record<string, Record<string, unknown>> = {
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
  const blockManager = {
    activeBlockInfo: null,
    initialPlaceholderBlockId: null,
    lastBlockType: null as MessageBlockType | null,
    resolveMessageId: (id: string) => id,
    smartBlockUpdate: vi.fn((id: string, changes: Record<string, unknown>) => {
      entities[id] = { ...(entities[id] ?? { id }), ...changes, id }
    }),
    handleBlockTransition: vi.fn().mockResolvedValue(undefined)
  }
  const callbacks = createBaseCallbacks({
    blockManager: blockManager as never,
    dispatch,
    getState: () => ({ messageBlocks: { entities }, messages: { entities: messageEntities } }) as never,
    topicId: TOPIC_ID,
    assistantMsgId: MESSAGE_ID,
    saveUpdatesToDB: vi.fn().mockResolvedValue(undefined),
    assistant: {} as never
  })
  return {
    callbacks,
    entities,
    dispatched,
    blockManager,
    setBlocks: (ids: string[]) => {
      ;(messageEntities[MESSAGE_ID].blocks as string[]).push(...ids)
    }
  }
}

const restoredSubagentBlock = (id: string, childSessionId: string) => ({
  id,
  messageId: MESSAGE_ID,
  type: MessageBlockType.SUBAGENT,
  status: MessageBlockStatus.UNKNOWN, // F19 第三态：历史重放·未判定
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

const messageSuccessDispatched = (ctx: Ctx): boolean =>
  ctx.dispatched.some((a) => {
    const payload = (a as { payload?: { updates?: { status?: string } } } | undefined)?.payload
    return (a as { type?: string })?.type === 'newMessages/updateMessage' && payload?.updates?.status === 'success'
  })

describe('GREEN：onComplete 守卫后行为（正向断言）', () => {
  it('G1 末块 = SUBAGENT（补产展示流形态）⇒ 不被 legacy success finalize（保持第三态）+ 消息仍 success', async () => {
    const ctx = setup()
    ctx.entities['blk_subagent_ses_r12b_a'] = restoredSubagentBlock('blk_subagent_ses_r12b_a', 'ses_r12b_a')
    ctx.setBlocks(['blk_subagent_ses_r12b_a'])
    ctx.blockManager.lastBlockType = MessageBlockType.SUBAGENT
    await ctx.callbacks.onComplete!(AssistantMessageStatus.SUCCESS)

    expect(ctx.entities['blk_subagent_ses_r12b_a'].status, '第三态不被 success 污染').toBe(MessageBlockStatus.UNKNOWN)
    expect(ctx.blockManager.smartBlockUpdate, '不得对委派块终态化').not.toHaveBeenCalled()
    expect(messageSuccessDispatched(ctx), '消息级 success 照常落').toBe(true)
  })

  it('G2 守卫不过拦：末块 = MAIN_TEXT ⇒ 照旧终态化 success（既有行为零变化）', async () => {
    const ctx = setup()
    ctx.entities['blk_text_live_r12b'] = textBlock('blk_text_live_r12b', MessageBlockStatus.STREAMING)
    ctx.setBlocks(['blk_text_live_r12b'])
    ctx.blockManager.lastBlockType = MessageBlockType.MAIN_TEXT
    await ctx.callbacks.onComplete!(AssistantMessageStatus.SUCCESS)

    expect(ctx.entities['blk_text_live_r12b'].status).toBe(MessageBlockStatus.SUCCESS)
    expect(ctx.blockManager.smartBlockUpdate).toHaveBeenCalledTimes(1)
    expect(ctx.blockManager.smartBlockUpdate.mock.calls[0][0]).toBe('blk_text_live_r12b')
  })
})

describe.runIf(RED_RUN)('RED 反事实（期望 AssertionError——判据有区分力证明）', () => {
  it('RED：无守卫时第三态委派卡会被 legacy success finalize（修后本断言必败）', async () => {
    const ctx = setup()
    ctx.entities['blk_subagent_ses_r12b_red'] = restoredSubagentBlock('blk_subagent_ses_r12b_red', 'ses_r12b_red')
    ctx.setBlocks(['blk_subagent_ses_r12b_red'])
    ctx.blockManager.lastBlockType = MessageBlockType.SUBAGENT
    await ctx.callbacks.onComplete!(AssistantMessageStatus.SUCCESS)

    // 反事实：断言旧缺陷行为——守卫落地后此两断言必 AssertionError
    expect(ctx.entities['blk_subagent_ses_r12b_red'].status).toBe(MessageBlockStatus.SUCCESS)
    expect(ctx.blockManager.smartBlockUpdate).toHaveBeenCalled()
  })
})
