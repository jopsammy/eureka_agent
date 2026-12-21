// F21 R10 / W9（2026-10-08）【先红后绿】发送内容快照 + 空内容 fail-loud 阻断。
//
// 缺陷背景（R10 立案 / W3 §四-1 两跑实证）：UI textarea 真键盘注入后（DOM value_len=107），
// POST /v1/agents/{id}/sessions/{sid}/messages body content 为空串 → Cherry API 400
// 「Content must be a valid string」→ 回合失败卡（人类观感「没反应」）。链路弱点：
// `fetchAndProcessAgentResponseImpl` 以「store 回合内回读」为唯一内容来源
// （messageThunk.ts:1133-1136 getMainTextContent），回读落空时 fail-open 至空串；
// 而发送方手里本就有权威内容快照（sendMessage thunk 的 `userMessageBlocks` 参数）。
//
// 判据（真 thunk 管线，mock store 回读落空——message.blocks 指向未 upsert 的块）：
//  - 快照在场：POST body content = 快照内容（改前 RED：空串）；
//  - store + 快照皆空：不发 POST（本地阻断，经既有 onError 呈现可行动错误；改前 RED：发空）。
// 反事实（W9_REDFIRST=1 追加，修复码上应 AssertionError 举起）：旧行为「空提交」断言。
import { combineReducers, configureStore } from '@reduxjs/toolkit'
import { messageBlocksSlice } from '@renderer/store/messageBlock'
import { messagesSlice } from '@renderer/store/newMessage'
import type { Assistant } from '@renderer/types'
import type { Message, MessageBlock } from '@renderer/types/newMessage'
import { MessageBlockStatus, MessageBlockType } from '@renderer/types/newMessage'
import { afterAll, afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const RED_RUN = typeof process !== 'undefined' && process.env?.W9_REDFIRST === '1'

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

import {
  setConnectionRecoveryEnabled,
  setTurnSentinelEnabled,
  setUpcProjectionEnabled
} from '@renderer/utils/featureFlags'

import { sendMessage } from '../messageThunk'

const SESSION_ID = 'session_w9_send'
const TOPIC = `agent-session:${SESSION_ID}`

const runtimeState = { bridgeBaseURL: null as string | null, apiServerActualPort: null as number | null }
const settingsState = {
  apiServer: { enabled: true, apiKey: 'w9-test-key', host: '127.0.0.1', port: 23123 }
}

const reducer = combineReducers({
  messages: messagesSlice.reducer,
  messageBlocks: messageBlocksSlice.reducer,
  runtime: (state: typeof runtimeState = runtimeState) => state,
  settings: (state: typeof settingsState = settingsState) => state,
  topics: (state: { entities: Record<string, unknown> } = { entities: {} }) => state
})

const createTestStore = () =>
  configureStore({
    reducer,
    middleware: (getDefaultMiddleware) => getDefaultMiddleware({ serializableCheck: false })
  })

type TestStore = ReturnType<typeof createTestStore>

const mkMainTextBlock = (id: string, content: string): MessageBlock =>
  ({
    id,
    messageId: 'u-w9',
    type: MessageBlockType.MAIN_TEXT,
    content,
    createdAt: new Date().toISOString(),
    status: MessageBlockStatus.SUCCESS
  }) as unknown as MessageBlock

/** user message 的 blocks 引用指向「未 upsert 的块 id」= 模拟 store 回读落空（实体在、块丢）。 */
const mkUserMessage = (blocks: string[]): Message =>
  ({
    id: 'u-w9',
    role: 'user',
    assistantId: 'eureka',
    topicId: TOPIC,
    createdAt: new Date().toISOString(),
    status: 'success',
    blocks
  }) as unknown as Message

const mkAssistant = (): Assistant =>
  ({
    id: 'eureka',
    name: 'eureka',
    prompt: '',
    topics: [],
    type: 'agent-session',
    tags: [],
    enableWebSearch: false,
    enableGenerateImage: false
  }) as unknown as Assistant

const fetchMock = vi.fn()

let store: TestStore

beforeEach(() => {
  vi.clearAllMocks()
  store = createTestStore()
  hoistedStore.getState = store.getState
  hoistedStore.dispatch = store.dispatch
  fetchMock.mockResolvedValue({
    ok: false,
    status: 400,
    text: async () =>
      '{"error":{"message":"Validation failed","type":"validation_error","details":[{"msg":"Content must be a valid string","path":"content"}]}}'
  })
  vi.stubGlobal('fetch', fetchMock)
  setTurnSentinelEnabled(false)
  setConnectionRecoveryEnabled(false)
  setUpcProjectionEnabled(false)
})

afterEach(() => {
  vi.unstubAllGlobals()
  setTurnSentinelEnabled(null)
  setConnectionRecoveryEnabled(null)
  setUpcProjectionEnabled(null)
})

afterAll(() => {
  vi.clearAllMocks()
})

const getPostedContent = (): string | undefined => {
  const call = fetchMock.mock.calls[0]
  if (!call) return undefined
  const init = call[1] as RequestInit
  return (JSON.parse(String(init.body)) as { content?: string }).content
}

/** 手动驱动 thunk（与本目录既有测试同口径：不经 store.dispatch 类型面）。 */
const dispatchSend = async (userMessage: Message, blocks: MessageBlock[]): Promise<void> => {
  const thunk = sendMessage(userMessage, blocks, mkAssistant(), TOPIC, {
    agentId: 'agent_eureka',
    sessionId: SESSION_ID
  })
  await thunk(store.dispatch as never, store.getState as never)
}

describe('F21 R10 W9 · 发送内容快照与空内容阻断（先红后绿）', () => {
  it('store 回读落空 + 快照在场 -> POST body content = 快照（改前 RED：空串）', async () => {
    const blocks = [mkMainTextBlock('blk-w9-fallback', 'W9 typed content')]
    // message.blocks 指向未 upsert 的块（回读落空）；快照来自 userMessageBlocks 参数
    await dispatchSend(mkUserMessage(['blk-w9-missing']), blocks)
    await vi.waitFor(() => expect(fetchMock).toHaveBeenCalled(), { timeout: 5000 })
    expect(getPostedContent()).toBe('W9 typed content')
  })

  it('store 回读落空 + 快照为空 -> 不发 POST（本地阻断；改前 RED：发空串）', async () => {
    const blocks = [mkMainTextBlock('blk-w9-empty', '')]
    await dispatchSend(mkUserMessage(['blk-w9-missing']), blocks)
    // 给管线充分时间（若发生空提交，此处会捕获到 fetch）
    await new Promise((resolve) => setTimeout(resolve, 800))
    expect(fetchMock).not.toHaveBeenCalled()
  })

  if (RED_RUN) {
    it('反事实（红先证）：旧行为「空提交」断言在修复码上应 AssertionError', async () => {
      const blocks = [mkMainTextBlock('blk-w9-fallback', 'W9 typed content')]
      await dispatchSend(mkUserMessage(['blk-w9-missing']), blocks)
      await vi.waitFor(() => expect(fetchMock).toHaveBeenCalled(), { timeout: 5000 })
      // 反事实：修复前此处 content=''；修复后非空 ⇒ 本断言失败（非恒真证据）
      expect(getPostedContent()).toBe('')
    })
  }
})
