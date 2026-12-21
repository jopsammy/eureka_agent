// F19 E4 / SubTask 4.4【红】setupChannelStream 渲染/内存态防重复 assistant——
// 同 topic 已有活动（未收口）assistant 消息时复用而非另建
// （spec E4.1 环③：新活动开头先建 assistant 与快照/重放叠加生重复 assistant）。
//
// 变更档：.trae/documents/20261005_模块0_F19E4子会话重复渲染.md。
// 边界纪律：落库层「新活动不先建空 assistant」属 Task 5.1（批次3）——本套件钉的是
//   渲染/内存态复用；新建路径的 appendMessage 落库行为不变（T3 断言之）。
//
// 手法库：#7（变因对照——有/无活动 assistant 两形态）。窗口常量：无时间窗（同步判定）。
// mock 面：setupChannelStream.accumulate.test.ts 先例逐字复用（真管道 + 局部 store +
//   hoistedStore 转发）；dbService.appendMessage mock 以断言落库行为。
//
// 红形态：修前无条件 createAssistantMessage + addMessage ⇒ 有活动 assistant 时
//   topic 消息数 +1（T1 红）。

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
const dbMock = vi.hoisted(() => ({ appendMessage: vi.fn(() => Promise.resolve()) }))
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
import { setupChannelStream } from '../messageThunk'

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

const TOPIC = 'agent-session:ses-f19e4-sc'
const waitFor = async (predicate: () => boolean, timeoutMs = 3000, intervalMs = 25): Promise<void> => {
  const deadline = Date.now() + timeoutMs
  while (Date.now() < deadline) {
    if (predicate()) return
    await new Promise((resolve) => setTimeout(resolve, intervalMs))
  }
  throw new Error('waitFor timeout')
}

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

describe('F19 E4 / 4.4 setupChannelStream 活动助手复用（防重复 assistant）', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    Object.defineProperty(window, 'api', { value: {}, configurable: true })
  })

  const topicMessageIds = (store: ReturnType<typeof createTestStore>) =>
    store.getState().messages.messageIdsByTopic[TOPIC] ?? []

  it('T1【红侧】同 topic 已有活动（processing）assistant ⇒ 复用：消息数不变 + assistantMessageId = 复用 id', async () => {
    const store = createTestStore()
    hoistedStore.getState = store.getState
    hoistedStore.dispatch = store.dispatch
    store.dispatch(newMessagesActions.addMessage({ topicId: TOPIC, message: mkAssistant('A-live', AssistantMessageStatus.PROCESSING) }))

    const ctrl = setupChannelStream(store.dispatch, store.getState as any, TOPIC, 'eureka')

    // 修前红：无条件新建 ⇒ 消息数 2；修后复用 ⇒ 消息数 1
    expect(topicMessageIds(store), '已有活动 assistant 时不得另建').toEqual(['A-live'])
    expect(ctrl.assistantMessageId).toBe('A-live')
  })

  it('T2 活动态覆盖 pending / searching（终态 success/error 不复用）', async () => {
    for (const [status, expectReuse] of [
      [AssistantMessageStatus.PENDING, true],
      [AssistantMessageStatus.SEARCHING, true],
      // F17 R5 / D3（B4+B5）：INTERRUPTED = 交换未收口（被打断·自愈中）⇒ 复用续写
      [AssistantMessageStatus.INTERRUPTED, true],
      [AssistantMessageStatus.SUCCESS, false],
      [AssistantMessageStatus.ERROR, false]
    ] as const) {
      const store = createTestStore()
      hoistedStore.getState = store.getState
      hoistedStore.dispatch = store.dispatch
      store.dispatch(newMessagesActions.addMessage({ topicId: TOPIC, message: mkAssistant('A-x', status) }))

      const ctrl = setupChannelStream(store.dispatch, store.getState as any, TOPIC, 'eureka')

      if (expectReuse) {
        expect(ctrl.assistantMessageId).toBe('A-x')
      } else {
        expect(ctrl.assistantMessageId).not.toBe('A-x')
      }
    }
  })

  it('T3【Task 5.1 连带更新】无活动 assistant ⇒ 新建路径「首内容帧物化」：setup 零足迹，内容到达即建+落库', async () => {
    const store = createTestStore()
    hoistedStore.getState = store.getState
    hoistedStore.dispatch = store.dispatch

    const ctrl = setupChannelStream(store.dispatch, store.getState as any, TOPIC, 'eureka')

    // 原断言（E4 时点钉定「落库新建行为归 Task 5.1」= 有意冻结，2026-10-05 原文保真）：
    //   expect(topicMessageIds(store)).toHaveLength(1)
    //   expect(ctrl.assistantMessageId).toBe(topicMessageIds(store)[0])
    //   expect(dbMock.appendMessage, '新建路径落库行为不得改变（Task 5.1 域）').toHaveBeenCalled()
    // Task 5.1（E5 空白会话消除，变更档 20261005_模块0_F19E5空白会话消除.md §二.4）落地后：
    // setup 零足迹（红先证 = f19e5 套件 R1-A/R1-B，修前红实测）；物化行为由 f19e5 G1 钉定。
    expect(topicMessageIds(store), 'setup 不得即建空 assistant（E5.1）').toEqual([])
    expect(dbMock.appendMessage, 'setup 不得即落库空 assistant（E5.1）').not.toHaveBeenCalled()
    expect(ctrl.assistantMessageId).toBeTruthy()

    ctrl.pushChunk({ type: 'text-delta', text: '内容', textDelta: '内容' } as any)
    ctrl.complete()

    await waitFor(() => topicMessageIds(store).length === 1)
    expect(ctrl.assistantMessageId).toBe(topicMessageIds(store)[0])
    expect(dbMock.appendMessage, '内容帧到达 ⇒ 物化落库恰一次').toHaveBeenCalledTimes(1)
  })

  it('T4【续写语义】复用后 text-delta 落块挂复用消息 id 下（BlockManager 绑定复用 assistantMsgId）', async () => {
    const store = createTestStore()
    hoistedStore.getState = store.getState
    hoistedStore.dispatch = store.dispatch
    store.dispatch(newMessagesActions.addMessage({ topicId: TOPIC, message: mkAssistant('A-live', AssistantMessageStatus.PROCESSING) }))

    const ctrl = setupChannelStream(store.dispatch, store.getState as any, TOPIC, 'eureka')
    ctrl.pushChunk({ type: 'text-start' } as any)
    ctrl.pushChunk({ type: 'text-delta', text: '续写', textDelta: '续写' } as any)
    ctrl.pushChunk({ type: 'text-end' } as any)
    ctrl.complete()

    await waitFor(() => {
      const blocks = Object.values(store.getState().messageBlocks.entities)
      return blocks.some((b: any) => b.type === MessageBlockType.MAIN_TEXT)
    })
    const textBlock = Object.values(store.getState().messageBlocks.entities).find(
      (b: any) => b.type === MessageBlockType.MAIN_TEXT
    ) as { messageId?: string; content?: string } | undefined
    expect(textBlock?.messageId, '续写块必须挂在复用消息下').toBe('A-live')
    expect(textBlock?.content).toBe('续写')
  })
})
