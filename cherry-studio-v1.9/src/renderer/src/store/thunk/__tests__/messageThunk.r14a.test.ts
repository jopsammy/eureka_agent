// F21 R14 Lane A（案5 回合中断）【红先证】messageThunk 集成：
// 「tryResumeOnSentinel 探核 busy ⇒ 不 fallback（不落「回合中断」错误块）」双路径——
//   ① 频道路径（setupChannelStream）：D_ack 触发 → tryResume busy → 修前 fallback 落错误块；
//   ② SSE 路径（sendMessage 真 thunk）：D_end 触发 → tryResume busy → 修前 fallback 落错误块；
//   ③ SSE 路径迟到终态清理（R14 案5 第 4 件）：fail-closed 收敛（absent）先落错误块，
//      迟到 finish 到达 ⇒ 修前错误块残留（红）；修后清理（绿）——对齐 R12 案2(c)。
//
// 器械自检（防器械假绿）：断言 healthz 探针确实发生（tryResume 的 reconcile 入口）+
// busy 短路口不拉 /message 投影（kernelTruth:171-173 busy 即返回）——证明 busy 归因真实成立。
//
// 窗口配置：真实标定之压缩（ack/div/endGrace 百 ms 级；生产 90s/15s/3s）。
import { combineReducers, configureStore } from '@reduxjs/toolkit'
import { messageBlocksSlice } from '@renderer/store/messageBlock'
import { messagesSlice } from '@renderer/store/newMessage'
import type { Assistant } from '@renderer/types'
import type { Message, MessageBlock } from '@renderer/types/newMessage'
import { AssistantMessageStatus, MessageBlockStatus, MessageBlockType } from '@renderer/types/newMessage'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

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
  ),
  fetchMessages: vi.fn(async (_topicId: string) => ({ messages: [] as unknown[], blocks: [] as unknown[] }))
}))
vi.mock('@renderer/services/db', () => ({
  dbService: {
    appendMessage: dbMock.appendMessage,
    fetchMessages: dbMock.fetchMessages,
    updateMessage: vi.fn(() => Promise.resolve()),
    updateSingleBlock: vi.fn(() => Promise.resolve()),
    updateBlocks: vi.fn(() => Promise.resolve()),
    upsertMessageBlock: vi.fn(() => Promise.resolve()),
    deleteBlocks: vi.fn(() => Promise.resolve()),
    deleteMessage: vi.fn(() => Promise.resolve()),
    deleteMessages: vi.fn(() => Promise.resolve())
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
// F21 R14A：队列替身——真 PQueue 尾钩 endTrace（SpanManager 真身经传递导入绕过 mock）在
// jsdom 无 performanceService 时产生 unhandled rejection；本替身同步执行投递（语义等价：
// void queue.add(fn) ⇒ fn 立即起飞），并断链止噪（不改产品行为）。
vi.mock('@renderer/utils/queue', () => ({
  getTopicQueue: () => ({ add: (fn: () => Promise<void>) => Promise.resolve().then(fn) }),
  waitForTopicQueue: () => Promise.resolve()
}))
vi.mock('@renderer/services/NotificationService', () => ({
  NotificationService: { getInstance: () => ({ send: vi.fn(() => Promise.resolve()) }) }
}))
vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: {
    SEND_MESSAGE: 'SEND_MESSAGE',
    MESSAGE_COMPLETE: 'MESSAGE_COMPLETE',
    SUBAGENT_MANIFESTED: 'SUBAGENT_MANIFESTED'
  },
  EventEmitter: { on: vi.fn(() => vi.fn()), off: vi.fn(), emit: vi.fn() }
}))
// F21 R14A：环境级替身（非产品行为改动）——messageThunk 静态图经 baseCallbacks → TokenService
// → Message UI 链触达模块8 dist（'@ide-panel' 非类型导入 → dist 内 xterm.css 在 jsdom 工程
// 无法加载，collect 期炸；2026-10-11 R13B dist 重建后出现，r12b 同炸实证）。钉替身切断。
vi.mock('@ide-panel', () => ({
  idePanelStore: { isHostActive: () => false, requestJump: () => {} }
}))
vi.mock('@ide-panel/governance', () => ({
  GOV_VISUAL: { bg: '', bgStrong: '', border: '' },
  GOV_BLOCK_CLASS: 'gov-block'
}))

import { __resetConnectionRecoveryForTest } from '@renderer/services/messageStreaming/connectionRecoveryCoordinator'
import {
  __disposeAllTurnSentinelsForTest,
  __setTurnSentinelTestConfigForTest
} from '@renderer/services/messageStreaming/turnConvergenceSentinel'
import { exchangeGuard } from '@renderer/services/subagent/sessionFlowIdempotency'

import { newMessagesActions } from '../../newMessage'
import { sendMessage, setupChannelStream } from '../messageThunk'

// ---------------------------------------------------------------------------
// F21 R14A 环境过滤器（非产品行为；审计判据 = 日志中 R14A_UR_FATAL 出现次数须为 0）：
// jsdom 无 IndexedDB，而 messageThunk 深链上部分真模块（Dexie / store 初始化等）在
// rolldown-vite 下经传递导入绕过 vi.mock 拦截 → 产生**无栈、具名**的
// MissingAPIError / DatabaseClosedError unhandled rejection（非本批被测面）。
// 仅吞这两个具名错误（降级 console.warn 存证）；其余 rejection 一律
// console.error('R14A_UR_FATAL', ...) 原样留痕，供证据审计（不得沉默）。
// ---------------------------------------------------------------------------
process.removeAllListeners('unhandledRejection')
process.on('unhandledRejection', (reason: any) => {
  const name = String(reason?.name ?? '')
  if (name === 'MissingAPIError' || name === 'DatabaseClosedError') {
    console.warn('R14A_ENV_UR', name)
    return
  }
  console.error('R14A_UR_FATAL', reason?.stack || reason)
})

const SESSION_ID = 'session_r14a'
const TOPIC = `agent-session:${SESSION_ID}`
const KERNEL_SESSION_ID = 'ses_kernel_r14a'

const runtimeState = { bridgeBaseURL: 'http://127.0.0.1:1' as string | null, apiServerActualPort: null as number | null }
const settingsState = {
  apiServer: { enabled: true, apiKey: 'r14a-test-key', host: '127.0.0.1', port: 23123 }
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

const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms))

const waitFor = async (predicate: () => boolean, timeoutMs = 8000, intervalMs = 25): Promise<void> => {
  const deadline = Date.now() + timeoutMs
  while (Date.now() < deadline) {
    if (predicate()) return
    await new Promise((resolve) => setTimeout(resolve, intervalMs))
  }
  throw new Error('waitFor timeout')
}

const topicMessageIds = (store: TestStore) => store.getState().messages.messageIdsByTopic[TOPIC] ?? []

const messageStatus = (store: TestStore, id: string) => store.getState().messages.entities[id]?.status

const messageBlocks = (store: TestStore, id: string) => {
  const msg = store.getState().messages.entities[id]
  if (!msg) return []
  return (msg.blocks ?? [])
    .map((bid: string) => store.getState().messageBlocks.entities[bid])
    .filter(Boolean) as Array<Record<string, any>>
}

const hasConvergenceErrorBlock = (store: TestStore, id: string) =>
  messageBlocks(store, id).some(
    (b) => b.type === MessageBlockType.ERROR && String(b.error?.name ?? '') === 'TurnConvergenceError'
  )

const mkSeedUser = (id: string): Message =>
  ({
    id,
    role: 'user',
    assistantId: 'eureka',
    topicId: TOPIC,
    createdAt: '2026-10-11T06:00:00.000Z',
    status: 'success',
    blocks: [],
    agentSessionId: KERNEL_SESSION_ID
  }) as unknown as Message

const seedStore = (store: TestStore) => {
  store.dispatch(newMessagesActions.addMessage({ topicId: TOPIC, message: mkSeedUser('u-seed-r14a') }))
}

const mkMainTextBlock = (id: string, content: string): MessageBlock =>
  ({
    id,
    messageId: 'u-r14a',
    type: MessageBlockType.MAIN_TEXT,
    content,
    createdAt: new Date().toISOString(),
    status: MessageBlockStatus.SUCCESS
  }) as unknown as MessageBlock

const mkUserWithContent = (blockId: string): Message =>
  ({
    id: 'u-r14a',
    role: 'user',
    assistantId: 'eureka',
    topicId: TOPIC,
    createdAt: '2026-10-11T06:00:01.000Z',
    status: 'success',
    blocks: [blockId]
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

/** 核真值 fetch 路由器（healthz / session/status / session/:sid/message / SSE POST）。 */
interface RouterCounts {
  healthz: number
  status: number
  message: number
  ssePosts: number
}
const installFetchRouter = (opts: { kernelBusy: boolean; sse?: ReadableStream<Uint8Array> | null }): RouterCounts => {
  const counts: RouterCounts = { healthz: 0, status: 0, message: 0, ssePosts: 0 }
  const fetchMock = vi.fn(async (input: unknown, _init?: unknown) => {
    const url = String(input)
    if (url.includes('/healthz')) {
      counts.healthz += 1
      return { ok: true, json: async () => ({ ok: true }) }
    }
    if (url.includes('/api/session/status')) {
      counts.status += 1
      return { ok: true, json: async () => ({ data: opts.kernelBusy ? [KERNEL_SESSION_ID] : [] }) }
    }
    if (/\/api\/session\/[^/]+\/message/.test(url)) {
      counts.message += 1
      return { ok: true, json: async () => ({ data: [] }) }
    }
    if (url.includes('/v1/agents/') && url.includes('/messages')) {
      counts.ssePosts += 1
      return new Response(opts.sse ?? null, { status: 200, headers: { 'Content-Type': 'text/event-stream' } })
    }
    return { ok: false, status: 404 }
  })
  vi.stubGlobal('fetch', fetchMock)
  return counts
}

const encoder = new TextEncoder()
const sseChunk = (obj: unknown) => encoder.encode(`data: ${JSON.stringify(obj)}\n\n`)

/** 可控 SSE 流：先发 events 后保持开启（供迟到终态注入）。 */
const openSseStream = (events: unknown[]) => {
  let ctrl: ReadableStreamDefaultController<Uint8Array> | null = null
  const stream = new ReadableStream<Uint8Array>({
    start(controller) {
      ctrl = controller
      for (const e of events) controller.enqueue(sseChunk(e))
    }
  })
  return {
    stream,
    push: (e: unknown) => ctrl?.enqueue(sseChunk(e)),
    close: () => {
      try {
        ctrl?.close()
      } catch {
        // already closed
      }
    }
  }
}

beforeEach(() => {
  vi.clearAllMocks()
  dbMock.fetchMessages.mockImplementation(async () => ({ messages: [] as unknown[], blocks: [] as unknown[] }))
  exchangeGuard.clear()
  __resetConnectionRecoveryForTest()
  // 真 LoggerService / NotificationService（mock 拦截在本模块图偶发旁路）需 window.electron.ipcRenderer——
  // jsdom 缺省 undefined ⇒ unhandled rejection / 构造期炸；钉完整空实现止噪（不改产品行为）。
  Object.defineProperty(window, 'electron', {
    value: {
      ipcRenderer: {
        invoke: vi.fn(async () => undefined),
        send: vi.fn(),
        on: vi.fn(() => vi.fn()),
        off: vi.fn(),
        once: vi.fn(),
        removeListener: vi.fn(),
        removeAllListeners: vi.fn()
      }
    },
    configurable: true
  })
  // 真 SpanManagerService.endTrace（队列 idle 尾钩；经传递导入绕过 mock）读 window.api.trace.saveData——
  // jsdom 缺省 undefined ⇒ unhandled rejection；钉空实现止噪（trace 非本批被测面）。
  Object.defineProperty(window, 'api', {
    value: { trace: { saveData: vi.fn(async () => undefined), saveEntity: vi.fn(async () => undefined) } },
    configurable: true
  })
})

afterEach(() => {
  __disposeAllTurnSentinelsForTest()
  __setTurnSentinelTestConfigForTest(null)
  __resetConnectionRecoveryForTest()
  vi.unstubAllGlobals()
})

describe('R14 案5：tryResumeOnSentinel 探核 busy ⇒ 不 fallback（频道路径集成）', () => {
  it('G-R14A-1【红→绿】D_ack + tryResume(busy) ⇒ 不落「中断」错误块（继续 processing）', async () => {
    const store = createTestStore()
    hoistedStore.getState = store.getState
    hoistedStore.dispatch = store.dispatch
    seedStore(store)
    __setTurnSentinelTestConfigForTest({
      ackTimeoutMs: 200,
      divTimeoutMs: 60_000,
      selfTimeoutMs: 60_000,
      endGraceMs: 60_000,
      pollIntervalMs: 100,
      maxLifetimeMs: 120_000
    })
    const counts = installFetchRouter({ kernelBusy: true })

    const ctrl = setupChannelStream(store.dispatch, store.getState as any, TOPIC, 'eureka')

    // 器械自检：tryResume 的 reconcile 入口（healthz）确实发生 + busy 短路口未拉 /message
    await waitFor(() => counts.healthz >= 1, 5_000)
    expect(counts.status, 'busy 探针已执行').toBeGreaterThanOrEqual(1)
    expect(counts.message, 'busy 短路（不拉消息投影——kernelTruth busy 即返回）').toBe(0)

    // 行为判据：修前 fallback ⇒ 错误块 + ERROR（红）；修后 busy 早退 ⇒ 无错误块、仍活动
    await sleep(600)
    expect(hasConvergenceErrorBlock(store, ctrl.assistantMessageId), 'busy ⇒ 不得落「中断」错误块').toBe(false)
    expect(messageStatus(store, ctrl.assistantMessageId), 'busy ⇒ 不得翻 ERROR').not.toBe(AssistantMessageStatus.ERROR)
    expect(exchangeGuard.isComplete(SESSION_ID), 'busy ⇒ 不得收口（回合仍归实质路径）').toBe(false)
    expect(ctrl.isClosed).toBe(false)
  })
})

describe('R14 案5：tryResumeOnSentinel 探核 busy ⇒ 不 fallback（SSE 路径集成·真 sendMessage）', () => {
  it('G-R14A-2【红→绿】D_end + tryResume(busy) ⇒ 不落「中断」错误块（继续 processing）', async () => {
    const store = createTestStore()
    hoistedStore.getState = store.getState
    hoistedStore.dispatch = store.dispatch
    __setTurnSentinelTestConfigForTest({
      ackTimeoutMs: 60_000,
      divTimeoutMs: 60_000,
      selfTimeoutMs: 60_000,
      endGraceMs: 120,
      pollIntervalMs: 100,
      maxLifetimeMs: 120_000
    })
    // SSE：text 帧后静默关流（无 finish 终态）⇒ D_end（流收口 + 宽限）；核真值 = busy
    const sse = openSseStream([{ type: 'text-start' }, { type: 'text-delta', text: '半句' }, { type: 'text-end' }])
    const counts = installFetchRouter({ kernelBusy: true, sse: sse.stream })

    const block = mkMainTextBlock('blk-r14a-u1', 'R14A 内容')
    const thunk = sendMessage(mkUserWithContent('blk-r14a-u1'), [block], mkAssistant(), TOPIC, {
      agentId: 'agent_eureka',
      sessionId: SESSION_ID,
      agentSessionId: KERNEL_SESSION_ID
    } as any)
    await thunk(store.dispatch as never, store.getState as never)
    await waitFor(() => counts.ssePosts >= 1, 5_000)
    // 关流（无 finish）⇒ finally.noteStreamFinished ⇒ D_end
    sse.close()

    const assistantId = (): string => {
      const ids = topicMessageIds(store)
      for (let i = ids.length - 1; i >= 0; i--) {
        const m = store.getState().messages.entities[ids[i]]
        if (m?.role === 'assistant') return m.id
      }
      return ''
    }
    await waitFor(() => assistantId() !== '', 5_000)

    // 器械自检：D_end 已触发 tryResume（healthz 在场）+ busy 短路口
    await waitFor(() => counts.healthz >= 1, 8_000)
    expect(counts.message, 'busy 短路（不拉消息投影）').toBe(0)

    await sleep(600)
    const id = assistantId()
    expect(hasConvergenceErrorBlock(store, id), 'busy ⇒ 不得落「中断」错误块').toBe(false)
    expect(messageStatus(store, id), 'busy ⇒ 不得翻 ERROR').not.toBe(AssistantMessageStatus.ERROR)
  })
})

describe('R14 案5 第4件：SSE 路径迟到终态 ⇒ 清理收敛错误块（对齐 R12 案2(c)）', () => {
  it('G-R14A-3【红→绿】fail-closed 收敛（absent）落错误块 → 迟到 finish ⇒ 错误块被清 + success', async () => {
    const store = createTestStore()
    hoistedStore.getState = store.getState
    hoistedStore.dispatch = store.dispatch
    __setTurnSentinelTestConfigForTest({
      ackTimeoutMs: 60_000,
      divTimeoutMs: 400,
      selfTimeoutMs: 60_000,
      endGraceMs: 60_000,
      pollIntervalMs: 100,
      maxLifetimeMs: 120_000
    })
    // 静默流：evidence（text-delta）后保持开启 ⇒ D_div（核 idle + 静默）→ reconcile absent → fallback
    const sse = openSseStream([{ type: 'text-start' }, { type: 'text-delta', text: '半句' }])
    installFetchRouter({ kernelBusy: false, sse: sse.stream })

    const block = mkMainTextBlock('blk-r14a-u2', 'R14A 内容 2')
    const thunk = sendMessage(mkUserWithContent('blk-r14a-u2'), [block], mkAssistant(), TOPIC, {
      agentId: 'agent_eureka',
      sessionId: SESSION_ID,
      agentSessionId: KERNEL_SESSION_ID
    } as any)
    await thunk(store.dispatch as never, store.getState as never)

    const assistantId = (): string => {
      const ids = topicMessageIds(store)
      for (let i = ids.length - 1; i >= 0; i--) {
        const m = store.getState().messages.entities[ids[i]]
        if (m?.role === 'assistant') return m.id
      }
      return ''
    }
    // 先落 fail-closed 收敛错误块（absent：无核完成证据——真悬挂仍收敛，语义不变）
    await waitFor(() => assistantId() !== '' && hasConvergenceErrorBlock(store, assistantId()), 8_000)
    const id = assistantId()

    // 迟到终态：finish 经同一 SSE 流到达 ⇒ onComplete(success)
    sse.push({ type: 'finish' })
    sse.close()
    await waitFor(() => messageStatus(store, id) === AssistantMessageStatus.SUCCESS, 5_000)
    // 修前：错误块残留（红）；修后：清理（绿）
    expect(hasConvergenceErrorBlock(store, id), '迟到终态 ⇒ 收敛错误块清理').toBe(false)
  })
})
