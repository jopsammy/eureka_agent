// F19 E5 / SubTask 5.1【红→绿】setupChannelStream 落库层空 assistant 消除——
// 新建路径「首内容帧物化」（占位延迟落库）：零内容回合不得建消息/不得调
// appendMessage；有内容回合物化且顺序保持（V5.3）。
//
// 变更档：.trae/documents/20261005_模块0_F19E5空白会话消除.md。
// 依据：spec §四 E5.2 V5.1（落库层计数，非仅渲染抑制）/ V5.3（顺序不变）；
//   E5.3 R1（核自主回合 ⇒ 修前落库新增空 assistant 红）/ R3（顺序回归）。
//
// 手法库：#7（变因对照——零内容 vs 有内容两形态；反事实断言证判据区分力）。
//   窗口常量：无时间窗（同步判定 + waitFor 3000ms 底噪 = e4 套件同源，
//   底噪 = 流处理异步收敛实测 ≤1s × 3 安全系数，先例 setupChannelStream.f19e4.test.ts）。
// mock 面：setupChannelStream.f19e4.test.ts 先例逐字复用（真管道 + 局部 store +
//   hoistedStore 转发）；dbService.appendMessage mock 以断言落库通道调用。
//
// 红形态（修前）：setup 即 createAssistantMessage + addMessage +
//   appendMessage(topicId, emptyAssistant, []) ⇒ 零内容回合也落库空 assistant（R1 红）。

import { combineReducers, configureStore } from '@reduxjs/toolkit'
import { messageBlocksSlice } from '@renderer/store/messageBlock'
import { messagesSlice } from '@renderer/store/newMessage'
import type { Message } from '@renderer/types/newMessage'
import { AssistantMessageStatus, MessageBlockType } from '@renderer/types/newMessage'
import { beforeEach, describe, expect, it, vi } from 'vitest'

const hoistedStore = vi.hoisted(() => ({
  getState: undefined as undefined | (() => any),
  dispatch: undefined as undefined | ((...args: any[]) => any)
}))
vi.mock('@renderer/store', () => ({
  default: { getState: () => hoistedStore.getState?.(), dispatch: (...args: any[]) => hoistedStore.dispatch?.(...args) }
}))
vi.mock('@renderer/databases', () => ({ default: {} }))
const dbMock = vi.hoisted(() => ({
  appendMessage: vi.fn(
    (_topicId: string, _message: Message, _blocks: unknown[], _insertIndex?: number) => Promise.resolve()
  )
}))
vi.mock('@renderer/services/db', () => ({
  dbService: {
    appendMessage: dbMock.appendMessage,
    updateMessage: vi.fn(() => Promise.resolve()),
    updateSingleBlock: vi.fn(() => Promise.resolve()),
    updateBlocks: vi.fn(() => Promise.resolve()),
    upsertMessageBlock: vi.fn(() => Promise.resolve())
  }
}))
vi.mock('@renderer/services/db/DbService', () => ({ DbService: { getInstance: () => ({}) } }))
vi.mock('@renderer/api/agent', () => ({ AgentApiClient: vi.fn() }))
vi.mock('@renderer/services/ApiService', () => ({
  fetchMessagesSummary: vi.fn(),
  transformMessagesAndFetch: vi.fn()
}))
vi.mock('@renderer/services/FileManager', () => ({ default: {} }))
vi.mock('@renderer/services/SpanManagerService', () => ({ endSpan: vi.fn() }))
vi.mock('@renderer/hooks/useModel', () => ({ getModel: vi.fn() }))
vi.mock('@renderer/store/assistants', () => ({
  updateTopicUpdatedAt: vi.fn(() => ({ type: 'assistants/updateTopicUpdatedAt' })),
  default: {}
}))
vi.mock('@renderer/services/AssistantService', () => ({
  getDefaultAssistant: vi.fn(),
  getDefaultTopic: vi.fn(),
  getDefaultModel: vi.fn(),
  getAssistantSettings: vi.fn(() => ({}))
}))
vi.mock('@renderer/hooks/useTopic', () => ({ getTopicById: vi.fn(), autoRenameTopic: vi.fn() }))
vi.mock('@renderer/services/TokenService', () => ({
  estimateMessagesUsage: vi.fn(() => Promise.resolve(null)),
  estimateHistoryTokens: vi.fn(() => 0)
}))

import { newMessagesActions } from '../../newMessage'
import { addChannelUserMessage, setupChannelStream } from '../messageThunk'

const reducer = combineReducers({
  messages: messagesSlice.reducer,
  messageBlocks: messageBlocksSlice.reducer,
  topics: (state: { entities: Record<string, unknown> } = { entities: {} }) => state
})

const createTestStore = () =>
  configureStore({
    reducer,
    middleware: (getDefaultMiddleware) => getDefaultMiddleware({ serializableCheck: false })
  })

const TOPIC = 'agent-session:ses-f19e5-sc'
const waitFor = async (predicate: () => boolean, timeoutMs = 3000, intervalMs = 25): Promise<void> => {
  const deadline = Date.now() + timeoutMs
  while (Date.now() < deadline) {
    if (predicate()) return
    await new Promise((resolve) => setTimeout(resolve, intervalMs))
  }
  throw new Error('waitFor timeout')
}

const topicMessageIds = (store: ReturnType<typeof createTestStore>) =>
  store.getState().messages.messageIdsByTopic[TOPIC] ?? []

const mkAssistant = (id: string, status: AssistantMessageStatus): Message =>
  ({
    id,
    role: 'assistant',
    assistantId: 'eureka',
    topicId: TOPIC,
    createdAt: '2026-10-05T10:00:00.000Z',
    status,
    blocks: []
  }) as Message

describe('F19 E5 / 5.1 落库层空 assistant 消除（首内容帧物化）', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    Object.defineProperty(window, 'api', { value: {}, configurable: true })
  })

  it('R1-A【红→绿】零内容回合：setup + complete ⇒ 不建消息、appendMessage 不得被调（核自主空回合形态）', async () => {
    const store = createTestStore()
    hoistedStore.getState = store.getState
    hoistedStore.dispatch = store.dispatch

    const ctrl = setupChannelStream(store.dispatch, store.getState as any, TOPIC, 'eureka')
    ctrl.complete()

    // 修前红：setup 即 appendMessage(空 assistant) ⇒ 此断言失败
    expect(dbMock.appendMessage, '零内容回合不得经落库通道登记空 assistant').not.toHaveBeenCalled()
    expect(topicMessageIds(store), '零内容回合不得建 assistant 消息').toEqual([])
    // 顺序收敛护栏：loading 必须回落（processStream.finally）
    await waitFor(() => (store.getState().messages as any).loadingByTopic?.[TOPIC] !== true)
    expect(ctrl.assistantMessageId).toBeTruthy()
  })

  it('R1-B【红→绿】仅 start 帧（无 delta）：text-start + complete ⇒ 仍零足迹', async () => {
    const store = createTestStore()
    hoistedStore.getState = store.getState
    hoistedStore.dispatch = store.dispatch

    const ctrl = setupChannelStream(store.dispatch, store.getState as any, TOPIC, 'eureka')
    ctrl.pushChunk({ type: 'text-start' } as any)
    ctrl.complete()

    expect(dbMock.appendMessage, 'start 帧非内容 ⇒ 不得落库空 assistant').not.toHaveBeenCalled()
    expect(topicMessageIds(store), 'start 帧非内容 ⇒ 不得建消息').toEqual([])
    await waitFor(() => (store.getState().messages as any).loadingByTopic?.[TOPIC] !== true)
  })

  it('G1【绿】内容帧物化：start 缓冲 + delta ⇒ 消息建立 + appendMessage 恰一次（role=assistant）+ 块挂上', async () => {
    const store = createTestStore()
    hoistedStore.getState = store.getState
    hoistedStore.dispatch = store.dispatch

    const ctrl = setupChannelStream(store.dispatch, store.getState as any, TOPIC, 'eureka')
    ctrl.pushChunk({ type: 'text-start' } as any)
    expect(topicMessageIds(store), '内容帧未到 ⇒ 仍未物化').toEqual([])

    ctrl.pushChunk({ type: 'text-delta', text: '你好，', textDelta: '你好，' } as any)
    ctrl.pushChunk({ type: 'text-delta', text: '世界', textDelta: '世界' } as any)
    ctrl.pushChunk({ type: 'text-end' } as any)
    ctrl.complete()

    await waitFor(() => topicMessageIds(store).length === 1)
    expect(dbMock.appendMessage).toHaveBeenCalledTimes(1)
    const appended = dbMock.appendMessage.mock.calls[0][1] as Message
    expect(appended.role).toBe('assistant')
    expect(appended.id).toBe(ctrl.assistantMessageId)

    // 缓冲 flush 保序（text-start 先于 delta 入流）⇒ 累积全文
    await waitFor(() => {
      const blocks = Object.values(store.getState().messageBlocks.entities)
      return blocks.some((b: any) => b.type === MessageBlockType.MAIN_TEXT && b.content === '你好，世界')
    })
  })

  it('R3【顺序回归·两跑】先 user 后 assistant 标准序：appendMessage 调用序与 topic 序一致', async () => {
    const store = createTestStore()
    hoistedStore.getState = store.getState
    hoistedStore.dispatch = store.dispatch

    addChannelUserMessage(store.dispatch, TOPIC, 'eureka', '问个问题')
    const ctrl = setupChannelStream(store.dispatch, store.getState as any, TOPIC, 'eureka')
    ctrl.pushChunk({ type: 'text-start' } as any)
    ctrl.pushChunk({ type: 'text-delta', text: '答', textDelta: '答' } as any)
    ctrl.complete()

    await waitFor(() => topicMessageIds(store).length === 2)

    // GREEN（正向）：落库调用序 = [user, assistant]
    const roles = dbMock.appendMessage.mock.calls.map((c: any[]) => (c[1] as Message).role)
    expect(roles).toEqual(['user', 'assistant'])
    const ids = topicMessageIds(store)
    const roleById = (id: string) => store.getState().messages.entities[id]?.role
    expect(ids.map(roleById)).toEqual(['user', 'assistant'])

    // RED（反事实）：错误序必须被检出——断言 [assistant, user] 须抛错（判据区分力）
    let threw = false
    try {
      expect(roles).toEqual(['assistant', 'user'])
    } catch {
      threw = true
    }
    expect(threw, 'R3 反事实：顺序断言须能检出错误序（非恒真）').toBe(true)
  })

  it('G2【E4 回归护栏】复用路径不受本修复影响：有活动 assistant ⇒ setup 即绑、delta 落复用 id', async () => {
    const store = createTestStore()
    hoistedStore.getState = store.getState
    hoistedStore.dispatch = store.dispatch
    store.dispatch(
      newMessagesActions.addMessage({ topicId: TOPIC, message: mkAssistant('A-live', AssistantMessageStatus.PROCESSING) })
    )

    const ctrl = setupChannelStream(store.dispatch, store.getState as any, TOPIC, 'eureka')
    expect(ctrl.assistantMessageId).toBe('A-live')
    expect(topicMessageIds(store)).toEqual(['A-live'])
    expect(dbMock.appendMessage, '复用路径不重复落库（E4 语义恒等）').not.toHaveBeenCalled()

    ctrl.pushChunk({ type: 'text-delta', text: '续写', textDelta: '续写' } as any)
    ctrl.complete()
    await waitFor(() => {
      const blocks = Object.values(store.getState().messageBlocks.entities)
      return blocks.some((b: any) => b.type === MessageBlockType.MAIN_TEXT && b.messageId === 'A-live')
    })
  })

  it('G3【fail-loud】仅 error 帧的回合物化并落库（错误不吞、非空）', async () => {
    const store = createTestStore()
    hoistedStore.getState = store.getState
    hoistedStore.dispatch = store.dispatch

    const ctrl = setupChannelStream(store.dispatch, store.getState as any, TOPIC, 'eureka')
    ctrl.pushChunk({ type: 'error', error: new Error('kernel boom') } as any)
    ctrl.complete()

    await waitFor(() => topicMessageIds(store).length === 1)
    expect(dbMock.appendMessage, 'error 帧为内容 ⇒ 物化落库（fail-loud 可见）').toHaveBeenCalledTimes(1)
  })
})
