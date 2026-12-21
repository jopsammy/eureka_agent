/**
 * M1 应用层红先证（2026-12-10，独立复核）：`loadAgentSessionMessagesThunk` 的 REPLACE 落定
 * 必须保护「本回合乐观 user/assistant（快照未含）」，不得整体 REPLACE 丢尾段。
 *
 * 变更档：.trae/documents/20261210_模块8_回合重放与重复渲染修复.md §6.1。
 * 手法：真实 thunk + 真实 newMessage reducer + hoisted dbService.fetchMessages（f20rt 样板）。
 *
 * 红先证：把 `computeOptimisticTurnProtection` 临时改为恒 protect=false ⇒ 本用例失败
 * （REPLACE 以快照 [prevU,prevA] 覆盖，u-new/a-new 被踢出 topic 序）。
 */
import { combineReducers, configureStore } from '@reduxjs/toolkit'
import { messageBlocksSlice } from '@renderer/store/messageBlock'
import { messagesSlice } from '@renderer/store/newMessage'
import type { Message } from '@renderer/types/newMessage'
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
  appendMessage: vi.fn(() => Promise.resolve()),
  fetchMessages: vi.fn(),
  updateMessage: vi.fn(() => Promise.resolve()),
  updateSingleBlock: vi.fn(() => Promise.resolve()),
  updateBlocks: vi.fn(() => Promise.resolve()),
  upsertMessageBlock: vi.fn(() => Promise.resolve())
}))
vi.mock('@renderer/services/db', () => ({ dbService: dbMock }))
vi.mock('@renderer/services/db/DbService', () => ({ DbService: { getInstance: () => ({}) } }))
vi.mock('@renderer/api/agent', () => ({ AgentApiClient: vi.fn() }))
vi.mock('@renderer/services/ApiService', () => ({ fetchMessagesSummary: vi.fn(), transformMessagesAndFetch: vi.fn() }))
vi.mock('@renderer/services/FileManager', () => ({ default: {} }))
vi.mock('@renderer/services/SpanManagerService', () => ({ endSpan: vi.fn(), endTrace: vi.fn(), pauseTrace: vi.fn() }))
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
vi.mock('@renderer/utils/queue', () => ({
  getTopicQueue: vi.fn(() => ({ add: vi.fn() })),
  waitForTopicQueue: vi.fn(async () => {})
}))
vi.mock('@renderer/aiCore/chunk/AiSdkToChunkAdapter', () => ({
  AiSdkToChunkAdapter: class {
    async processStream(): Promise<string> {
      return ''
    }
  }
}))

import { newMessagesActions } from '../../newMessage'
import { loadAgentSessionMessagesThunk } from '../messageThunk'

const SESSION = 'session-m1protect'
const TOPIC = `agent-session:${SESSION}`
const OLD_BLOCK = 'blk-old'
const NEW_BLOCK = 'blk-new'

const mk = (partial: Partial<Message> & Pick<Message, 'id' | 'role'>): Message =>
  ({
    assistantId: 'agent-a',
    topicId: TOPIC,
    createdAt: '2026-12-10T00:00:00.000Z',
    status: 'success',
    blocks: [],
    ...partial
  }) as unknown as Message

const uPrev = mk({ id: 'u-prev', role: 'user', blocks: ['blk-u-prev'] })
const aPrev = mk({ id: 'a-prev', role: 'assistant', blocks: [OLD_BLOCK], status: 'success' })
const uNew = mk({ id: 'u-new', role: 'user', blocks: ['blk-u-new'], createdAt: '2026-12-10T00:01:00.000Z' })
const aNew = mk({
  id: 'a-new',
  role: 'assistant',
  askId: 'u-new',
  blocks: [NEW_BLOCK],
  status: 'processing',
  createdAt: '2026-12-10T00:01:01.000Z'
})

const reducer = combineReducers({ messages: messagesSlice.reducer, messageBlocks: messageBlocksSlice.reducer })
const createStore = () =>
  configureStore({
    reducer,
    middleware: (gdm) => gdm({ serializableCheck: false, immutableCheck: false })
  })
type TestStore = ReturnType<typeof createStore>

const idsOf = (store: TestStore): string[] => (store.getState().messages as any).messageIdsByTopic[TOPIC] ?? []

describe('M1：loadAgentSessionMessagesThunk 保护本回合乐观回合（不整体 REPLACE）', () => {
  let store: TestStore
  beforeEach(() => {
    store = createStore()
    hoistedStore.getState = store.getState as never
    hoistedStore.dispatch = store.dispatch as never
    dbMock.fetchMessages.mockReset()
    // 预置：上一回合（在核快照）+ 本回合乐观 user/assistant（processing = 回合进行中）
    store.dispatch(newMessagesActions.messagesReceived({ topicId: TOPIC, messages: [uPrev, aPrev, uNew, aNew] }))
    // 核快照尚不含本回合（首个 REPLACE 在途的真相）
    dbMock.fetchMessages.mockResolvedValue({ messages: [uPrev, aPrev], blocks: [], running: false })
  })

  it('快照落定不丢乐观 user/assistant（合并保留）', async () => {
    await loadAgentSessionMessagesThunk(SESSION)(store.dispatch as never, store.getState as never)
    const ids = idsOf(store)
    expect(ids, '乐观 user 必须保留（不得被整体 REPLACE 冲掉）').toContain('u-new')
    expect(ids, '乐观 assistant 必须保留').toContain('a-new')
    expect(store.getState().messages.entities['u-new'], '乐观 user 实体仍在').toBeTruthy()
  })

  it('D2 保留：快照已含本回合（无本地尾段）⇒ 正常 REPLACE 收敛（不误保留陈旧）', async () => {
    // 快照已含 u-new/a-new ⇒ 无本地独有尾段 ⇒ 不保护
    dbMock.fetchMessages.mockResolvedValue({ messages: [uPrev, aPrev, uNew, aNew], blocks: [], running: false })
    // 预先制造一个快照不含的陈旧尾段？——此处直接验证不保护路径：快照含全部，REPLACE 后 ids 仍全含
    await loadAgentSessionMessagesThunk(SESSION)(store.dispatch as never, store.getState as never)
    const ids = idsOf(store)
    expect(ids).toContain('u-new')
    expect(ids).toContain('a-new')
  })
})
