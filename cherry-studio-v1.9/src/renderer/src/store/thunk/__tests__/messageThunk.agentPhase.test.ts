/**
 * C3（2026-12-09）agents 路径 phase chunk 拦截契约（setupChannelStream.pushChunk）。
 *
 * 变更档：.trae/documents/20261209_模块i_工具调用生成进度与运行态一致性.md §二 C3。
 *
 * 契约：
 *   - phase chunk 进 pushChunk 时**不得物化 assistant**（无内容帧不建消息），只更新
 *     相位 store（key = topicId），供 AgentSessionMessages/AgentWorkingIndicator 呈现。
 *   - 任意 text/tool/terminal 帧到达即清 phase（三点动画不再作唯一信号）。
 *
 * 红先证：修前 pushChunk 不识别 phase chunk ⇒ store 无相位（getAgentRuntimePhase 返
 * undefined）⇒ 首案红。
 */
import { combineReducers, configureStore } from '@reduxjs/toolkit'
import { messageBlocksSlice } from '@renderer/store/messageBlock'
import { messagesSlice } from '@renderer/store/newMessage'
import { beforeEach, describe, expect, it, vi } from 'vitest'

const hoistedStore = vi.hoisted(() => ({
  getState: undefined as undefined | (() => any),
  dispatch: undefined as undefined | ((...args: any[]) => any)
}))
vi.mock('@renderer/store', () => ({
  default: { getState: () => hoistedStore.getState?.(), dispatch: (...args: any[]) => hoistedStore.dispatch?.(...args) }
}))
vi.mock('@renderer/databases', () => ({ default: {} }))
vi.mock('@renderer/services/db', () => ({
  dbService: {
    appendMessage: vi.fn(() => Promise.resolve()),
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

import { setupChannelStream } from '../messageThunk'
import { __resetAgentRuntimePhaseForTests, getAgentRuntimePhase } from '@renderer/services/subagent/agentRuntimePhase'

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

const assistantCount = (store: ReturnType<typeof createTestStore>, topicId: string): number =>
  (store.getState().messages.messageIdsByTopic[topicId] ?? []).filter(
    (id) => store.getState().messages.entities[id]?.role === 'assistant'
  ).length

describe('C3 agents 路径 setupChannelStream phase 拦截', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    __resetAgentRuntimePhaseForTests()
    Object.defineProperty(window, 'api', { value: {}, configurable: true })
  })

  it('phase chunk 更新相位 store 且不物化 assistant', () => {
    const store = createTestStore()
    hoistedStore.getState = store.getState
    hoistedStore.dispatch = store.dispatch
    const topicId = 'agent-session_c3-phase-1'
    const ctrl = setupChannelStream(store.dispatch, store.getState as any, topicId, 'eureka')

    ctrl.pushChunk({
      type: 'eureka-agent-phase',
      phase: 'tool_call',
      tools: ['write'],
      atMs: 1_796_000_000_000,
      sessionId: 'cherry-x',
      kernelSessionId: 'ses-kernel-x'
    } as any)

    expect(getAgentRuntimePhase(topicId)).toEqual({ phase: 'tool_call', tools: ['write'], atMs: 1_796_000_000_000 })
    expect(assistantCount(store, topicId), 'phase 不得物化 assistant').toBe(0)

    ctrl.complete()
  })

  it('text 帧到达后相位清除', () => {
    const store = createTestStore()
    hoistedStore.getState = store.getState
    hoistedStore.dispatch = store.dispatch
    const topicId = 'agent-session_c3-phase-2'
    const ctrl = setupChannelStream(store.dispatch, store.getState as any, topicId, 'eureka')

    ctrl.pushChunk({ type: 'eureka-agent-phase', phase: 'tool_call', tools: ['write'], atMs: 1 } as any)
    expect(getAgentRuntimePhase(topicId)).toBeDefined()

    ctrl.pushChunk({ type: 'text-start' } as any)
    ctrl.pushChunk({ type: 'text-delta', text: '你好', textDelta: '你好' } as any)
    expect(getAgentRuntimePhase(topicId), 'text 帧后相位清除').toBeUndefined()

    ctrl.complete()
  })

  it('terminal（complete）后相位清除', () => {
    const store = createTestStore()
    hoistedStore.getState = store.getState
    hoistedStore.dispatch = store.dispatch
    const topicId = 'agent-session_c3-phase-3'
    const ctrl = setupChannelStream(store.dispatch, store.getState as any, topicId, 'eureka')

    ctrl.pushChunk({ type: 'eureka-agent-phase', phase: 'tool_call', tools: [], atMs: 1 } as any)
    expect(getAgentRuntimePhase(topicId)).toBeDefined()

    ctrl.complete()
    expect(getAgentRuntimePhase(topicId), 'terminal 后相位清除').toBeUndefined()
  })
})
