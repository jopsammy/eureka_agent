/**
 * F702 面-B ④D5 帧级 store 归类核验（无真 UI）。
 *
 * 输入 = 真 EAS `mapToTextStreamPart` 对 A3 帧序列求值后的产物（p1_frames/eas_parts.json，
 *   由 EurekaAgentService.d5FrameMapping.test.ts 经 D5_WRITE_PARTS 落盘；非手写镜像）。
 * 管道 = 真 setupChannelStream → AiSdkToChunkAdapter(accumulate) → BlockManager → redux store。
 * 断言：assistant 文本块归类为 MAIN_TEXT（非 unknown）+ 内容非空（== 全文 "Hello"）。
 *
 * 结构/ mock 面沿用既有 setupChannelStream.accumulate.test.ts（避免引入 React 链）。
 */
import { readFileSync } from 'node:fs'

import { combineReducers, configureStore } from '@reduxjs/toolkit'
import { messageBlocksSlice } from '@renderer/store/messageBlock'
import { messagesSlice } from '@renderer/store/newMessage'
import { MessageBlockType } from '@renderer/types/newMessage'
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

const waitFor = async (predicate: () => boolean, timeoutMs = 3000, intervalMs = 25): Promise<void> => {
  const deadline = Date.now() + timeoutMs
  while (Date.now() < deadline) {
    if (predicate()) return
    await new Promise((resolve) => setTimeout(resolve, intervalMs))
  }
  throw new Error('waitFor timeout')
}

describe('D5 帧级 store 归类（真 EAS 产物 → 真 store 管道）', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    Object.defineProperty(window, 'api', { value: {}, configurable: true })
  })

  const HAS = !!process.env.D5_EAS_PARTS

  it.skipIf(!HAS)('A3→EAS 文本帧经 store 管道：assistant 块归类 MAIN_TEXT（非 unknown）且内容非空 == 全文', async () => {
    const path = process.env.D5_EAS_PARTS
    if (!path) return
    const { parts, expected } = JSON.parse(readFileSync(path, 'utf-8')) as { parts: any[]; expected?: string }
    const expectedText = expected ?? 'Hello'

    const store = createTestStore()
    hoistedStore.getState = store.getState
    hoistedStore.dispatch = store.dispatch
    const topicId = 'agent_session_sess-d5-frame'
    const agentId = 'eureka'

    const ctrl = setupChannelStream(store.dispatch, store.getState as any, topicId, agentId)
    for (const p of parts) ctrl.pushChunk(p as any)
    ctrl.complete()

    const blocks = () => Object.values(store.getState().messageBlocks.entities) as any[]
    const findMainText = () => blocks().find((b) => b.type === MessageBlockType.MAIN_TEXT)

    await waitFor(() => {
      const block = findMainText()
      return !!block && typeof block.content === 'string' && block.content.length > 0
    })
    await new Promise((resolve) => setTimeout(resolve, 300))

    const mainTextBlocks = blocks().filter((b) => b.type === MessageBlockType.MAIN_TEXT)
    // 归类非 unknown：assistant 文本承载块类型为 MAIN_TEXT
    expect(mainTextBlocks.length).toBeGreaterThanOrEqual(1)
    // 无 unknown 型块携带正文（初始占位若残留也应为空串，不得承载正文）
    const unknownWithText = blocks().filter(
      (b) => b.type === MessageBlockType.UNKNOWN && typeof b.content === 'string' && b.content.length > 0
    )
    expect(unknownWithText.length).toBe(0)
    // 内容非空：exact 模式（帧级 fixture）或 contains 模式（live 真模型回复）
    const expectContains = process.env.D5_EXPECT_CONTAINS
    if (expectContains) {
      const withMarker = mainTextBlocks.filter(
        (b) => typeof b.content === 'string' && b.content.length > 0 && b.content.includes(expectContains)
      )
      expect(withMarker.length).toBe(1)
    } else {
      const withText = mainTextBlocks.filter((b) => b.content === expectedText)
      expect(withText.length).toBe(1)
    }
  })
})
