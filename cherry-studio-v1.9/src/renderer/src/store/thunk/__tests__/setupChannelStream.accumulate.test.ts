/**
 * F-K（2026-08-30）子会话正文「单字闪烁、最后只剩一个字」缺陷的契约钉。
 *
 * 缺陷链（变更文档 20260830_模块0_子会话零输出与停止假阴性归因.md §8.1）：
 *   核事件流 text-delta 为**真增量**（u0_kernel_adapter.py:1029-1052 原样透传
 *   opencode message.part.delta 的逐 token delta，不累积）→ 子会话/频道视图的
 *   chunk 经 setupChannelStream 进入 AiSdkToChunkAdapter → 渲染层 onTextChunk
 *   为替换语义（textCallbacks.ts:70-82，content = text）。
 *
 * 契约：**经 setupChannelStream 管道，真 delta 序列必须累积为全文**——
 * 即 adapter 必须以 accumulate=true 构造（对齐主会话发送路径
 * messageThunk.ts:751-756 的既有修复；该处注释记载同一缺陷「暗号只剩 6」）。
 *
 * 红归因锚（未修复时）：accumulate=false 使 adapter 走替换分支
 * （AiSdkToChunkAdapter.ts:236-240，final.text = finalText），每个 delta 单独
 * 覆盖块内容，断言实测块内容 = 最后一个 delta（'世界'）而非全文。
 */
import { combineReducers, configureStore } from '@reduxjs/toolkit'
import { messageBlocksSlice } from '@renderer/store/messageBlock'
import { messagesSlice } from '@renderer/store/newMessage'
import { MessageBlockType } from '@renderer/types/newMessage'
import { beforeEach, describe, expect, it, vi } from 'vitest'

// ---- messageThunk 重量级依赖 mock（仅隔离侧效应，管道本体全部真实） ------------
// messageUtils/find.ts 等工具函数直接 import 真实 store 单例取 getState()，
// mock 为转发到测试 store（hoisted 引用在每个用例 beforeEach 里绑定）。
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
// store/assistants ↔ AssistantService 真实循环在原生 ESM 下 TDZ 致命
//（与 AgentChat.test.tsx L221-222 记载的同一链接期问题），mock 两端点切断环。
vi.mock('@renderer/store/assistants', () => ({
  // 返回 plain action：messageThunk 收尾会 dispatch(updateTopicUpdatedAt(...))
  updateTopicUpdatedAt: vi.fn(() => ({ type: 'assistants/updateTopicUpdatedAt' })),
  default: {}
}))
vi.mock('@renderer/services/AssistantService', () => ({
  getDefaultAssistant: vi.fn(),
  getDefaultTopic: vi.fn(),
  getDefaultModel: vi.fn(),
  getAssistantSettings: vi.fn(() => ({}))
}))
// onComplete 收尾副作用（自动改名/Token 估算）与文本累积契约无关，隔离之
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

describe('F-K setupChannelStream 真 delta 累积契约', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    Object.defineProperty(window, 'api', { value: {}, configurable: true })
  })

  it('真增量 text-delta 序列经管道后块内容必须等于全文（而非最后一个 delta）', async () => {
    const store = createTestStore()
    hoistedStore.getState = store.getState
    hoistedStore.dispatch = store.dispatch
    const topicId = 'agent_session_sess-fk-1'
    const agentId = 'eureka'

    // as any：测试 store 为 3-slice 局部组合（messages/messageBlocks/topics），
    // 结构性不满足完整 RootState 类型（缺 assistants 等 20+ 字段，与用例语义无关）。
    const ctrl = setupChannelStream(store.dispatch, store.getState as any, topicId, agentId)

    // 与总线真实载荷同构（EurekaAgentService mapTextDelta：text/textDelta 均为真增量）
    ctrl.pushChunk({ type: 'text-start' } as any)
    ctrl.pushChunk({ type: 'text-delta', text: '你好，', textDelta: '你好，' } as any)
    ctrl.pushChunk({ type: 'text-delta', text: '世界', textDelta: '世界' } as any)
    ctrl.pushChunk({ type: 'text-end' } as any)
    ctrl.complete()

    const findTextBlock = () =>
      Object.values(store.getState().messageBlocks.entities).find((b: any) => b.type === MessageBlockType.MAIN_TEXT) as
        | { content?: string }
        | undefined

    // 等流处理与节流落库完成：块出现且状态收敛（内容已定稿）
    await waitFor(() => {
      const block = findTextBlock()
      return !!block && typeof block.content === 'string' && block.content.length > 0
    })
    // 再等一个节流窗口，确保终态内容已写入
    await new Promise((resolve) => setTimeout(resolve, 300))

    expect(findTextBlock()?.content).toBe('你好，世界')
  })
})
