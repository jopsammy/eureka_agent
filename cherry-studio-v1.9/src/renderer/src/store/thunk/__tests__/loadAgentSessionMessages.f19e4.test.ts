// F19 E4 / SubTask 4.2【幂等扩面】loadAgentSessionMessagesThunk 空对空跳过 + 防过修两钉
// （spec §四 E4.2 V4.4「同签名快照 REPLACE 为 no-op；confirmed-empty 仍可 REPLACE 收敛」
//   ——幂等扩面（空对空跳过）不得牺牲空收敛（铁律 = messageThunk.ts:1160 注释语义））。
//
// 变更档：.trae/documents/20261005_模块0_F19E4子会话重复渲染.md。
// 手法库：#7（变因对照）+ #5（三值载荷按契约生成）。
// 窗口常量：无时间窗——thunk→reducer 同步链 + 即时 mock（threeValue 套件同款口径）。
// mock 面：messageThunk 重依赖链钉替身（loadAgentSessionMessages.threeValue.test.ts 先例
//   逐字复用）；真身 = newMessage slice。
//
// 红形态：修前无条件 REPLACE ⇒ 空对空也写 messageIdsByTopic[topic]=[] 新键
//   ⇒ T1「键不被创建」断言红（行为红）。

import { configureStore } from '@reduxjs/toolkit'
import type { Message } from '@renderer/types/newMessage'
import { AssistantMessageStatus } from '@renderer/types/newMessage'
import { beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  fetchMessages: vi.fn()
}))

vi.mock('@renderer/aiCore/chunk/AiSdkToChunkAdapter', () => ({ AiSdkToChunkAdapter: class {} }))
vi.mock('@renderer/api/agent', () => ({ AgentApiClient: class {} }))
vi.mock('@renderer/databases', () => ({ default: {} }))
vi.mock('@renderer/hooks/useModel', () => ({ getModel: vi.fn() }))
vi.mock('@renderer/services/ApiService', () => ({
  fetchMessagesSummary: vi.fn(),
  transformMessagesAndFetch: vi.fn()
}))
vi.mock('@renderer/services/db', () => ({ dbService: { fetchMessages: hoisted.fetchMessages } }))
vi.mock('@renderer/services/db/DbService', () => ({
  DbService: { getInstance: vi.fn(() => ({})) }
}))
vi.mock('@renderer/services/FileManager', () => ({ default: {} }))
vi.mock('@renderer/services/messageStreaming/BlockManager', () => ({ BlockManager: class {} }))
vi.mock('@renderer/services/messageStreaming/callbacks', () => ({ createCallbacks: vi.fn(() => ({})) }))
vi.mock('@renderer/services/SpanManagerService', () => ({ endSpan: vi.fn() }))
vi.mock('@renderer/services/StreamProcessingService', () => ({ createStreamProcessor: vi.fn(() => ({})) }))
vi.mock('@renderer/store', () => ({ default: { dispatch: vi.fn(), getState: vi.fn(() => ({})) } }))
vi.mock('@renderer/store/assistants', () => ({ updateTopicUpdatedAt: vi.fn(() => ({ type: 'mock' })) }))
vi.mock('@renderer/utils', () => ({ uuid: vi.fn(() => 'mock-uuid') }))
vi.mock('@renderer/utils/abortController', () => ({
  addAbortController: vi.fn(),
  removeAbortController: vi.fn()
}))
vi.mock('@renderer/utils/messageUtils/create', () => ({
  createAssistantMessage: vi.fn(),
  createTranslationBlock: vi.fn(),
  resetAssistantMessage: vi.fn()
}))
vi.mock('@renderer/utils/messageUtils/find', () => ({ getMainTextContent: vi.fn(() => '') }))
vi.mock('@renderer/utils/queue', () => ({
  getTopicQueue: vi.fn(() => ({ add: vi.fn() })),
  waitForTopicQueue: vi.fn(async () => {})
}))
vi.mock('@shared/utils', () => ({ defaultAppHeaders: {} }))
vi.mock('i18next', () => ({ t: vi.fn((k: string) => k) }))
vi.mock('swr', () => ({ mutate: vi.fn() }))
vi.mock('../../messageBlock', () => ({
  removeManyBlocks: vi.fn(),
  updateOneBlock: vi.fn(),
  upsertManyBlocks: vi.fn((blocks: unknown) => ({ type: 'messageBlock/upsertManyBlocks', payload: blocks })),
  upsertOneBlock: vi.fn()
}))

import newMessagesReducer, { newMessagesActions } from '../../newMessage'
import { loadAgentSessionMessagesThunk } from '../messageThunk'

const SESSION_ID = 'ses_f19e4_th'
const TOPIC = `agent-session:${SESSION_ID}`

const schemaMinimalMessage = (id: string): Message =>
  ({
    id,
    role: 'assistant',
    assistantId: 'agent-eureka',
    topicId: TOPIC,
    createdAt: '2026-10-05T10:00:00.000Z',
    status: AssistantMessageStatus.SUCCESS,
    blocks: []
  }) as Message

type TestStore = ReturnType<typeof makeStore>

function makeStore() {
  return configureStore({ reducer: { messages: newMessagesReducer } })
}

const topicIds = (store: TestStore): string[] | undefined => store.getState().messages.messageIdsByTopic[TOPIC]

describe('F19 E4 / 4.2 首挂载幂等扩面（V4.4：空对空 no-op；confirmed-empty 仍收敛）', () => {
  beforeEach(() => {
    hoisted.fetchMessages.mockReset()
  })

  it('T1【红侧】空对空（本地无键 + 快照空 + 无标记）⇒ 跳过 REPLACE：messageIdsByTopic 不创建新键', async () => {
    const store = makeStore() // 未 seed ⇒ TOPIC 无键
    hoisted.fetchMessages.mockResolvedValueOnce({ messages: [], blocks: [] })

    await loadAgentSessionMessagesThunk(SESSION_ID)(store.dispatch, store.getState)

    // 修前红：无条件 messagesReceived([]) ⇒ state.messageIdsByTopic[TOPIC] = []（键被创建）
    expect(topicIds(store), '空对空必须 no-op——不得创建空键（修前此处为 [] = 红）').toBeUndefined()
  })

  it('T2【防过修】本地空 + 快照空 + 有 unavailable 标记 ⇒ 必须仍 REPLACE（清标记自愈，不得跳过）', async () => {
    const store = makeStore()
    store.dispatch(
      (newMessagesActions as unknown as Record<string, (p: unknown) => { type: string }>).markHistoryUnavailable({
        topicId: TOPIC,
        reason: 'kernel-unreachable'
      })
    )
    hoisted.fetchMessages.mockResolvedValueOnce({ messages: [], blocks: [] })

    await loadAgentSessionMessagesThunk(SESSION_ID)(store.dispatch, store.getState)

    // 权威源 REPLACE 成功 ⇒ 标记必须清除（跳过会让标记滞留 = 过修红）
    expect(
      (store.getState().messages as unknown as { historyStateByTopic?: Record<string, unknown> }).historyStateByTopic?.[TOPIC]
    ).toBeUndefined()
    expect(topicIds(store)).toEqual([])
  })

  it('T3【R3 铁律回归】本地有消息 + confirmed-empty 快照 ⇒ 仍 REPLACE 收敛为空（不得为去重牺牲空收敛）', async () => {
    const store = makeStore()
    store.dispatch(
      newMessagesActions.messagesReceived({
        topicId: TOPIC,
        messages: [schemaMinimalMessage('m1'), schemaMinimalMessage('m2')]
      })
    )
    hoisted.fetchMessages.mockResolvedValueOnce({ messages: [], blocks: [] })

    await loadAgentSessionMessagesThunk(SESSION_ID)(store.dispatch, store.getState)

    expect(topicIds(store), 'confirmed-empty 必须允许 REPLACE 清空（真删除会话可收敛）').toEqual([])
  })

  it('T4【既有幂等不回归】本地非空 + 同签名快照 ⇒ 跳过 REPLACE（引用不变，SB5/E40 契约）', async () => {
    const store = makeStore()
    store.dispatch(
      newMessagesActions.messagesReceived({
        topicId: TOPIC,
        messages: [schemaMinimalMessage('m1')]
      })
    )
    const before = topicIds(store)
    hoisted.fetchMessages.mockResolvedValueOnce({ messages: [schemaMinimalMessage('m1')], blocks: [] })

    await loadAgentSessionMessagesThunk(SESSION_ID)(store.dispatch, store.getState)

    expect(topicIds(store)).toBe(before)
  })

  it('T5【空对空第二形态】本地空键（[] 显式）+ 快照空 ⇒ 同为 no-op', async () => {
    const store = makeStore()
    store.dispatch(newMessagesActions.messagesReceived({ topicId: TOPIC, messages: [] }))
    hoisted.fetchMessages.mockResolvedValueOnce({ messages: [], blocks: [] })

    await loadAgentSessionMessagesThunk(SESSION_ID)(store.dispatch, store.getState)

    expect(topicIds(store), '空数组键 + 空快照 ⇒ no-op（保持原引用）').toEqual([])
  })
})
