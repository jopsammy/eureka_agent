// F20 RT / Wave 2 Track R（2026-10-12）【红先证两跑】loading 清除守卫（D3）+ 同签名跳过守卫（SG）
// + busy 回放消费（D2r）——核 busy 会话切换视图后切回「停止键/呼吸三点双灭」修复。
//
// 变更档：.trae/documents/20261012_模块8_F20RT渲染运行态修复批.md。
//
// 手法库（popper-sword-coding，编号+验证状态引用）：
//  - #7 变因对照（已实证）：D3-1（busy 持有）vs D3-3（idle 照常清）——同注入路径两形态互为对照；
//  - #5 schema 生成 mock（已实证）：桥 status 响应按 {data: string[]} 契约生成三态
//    （busy 全集含核 id / 空集 idle / 拒绝=不可达）；
//  - 反事实锚：D3-3/D2r 反事实用例断言「错误期望须 AssertionError」（判据非恒真证据）。
// 窗口常量标定（可复算）：
//  - waitFor 3000ms = f19e5 实测流收口/守卫首拍 ≤1s × 3 安全系数（先例 setupChannelStream.f19e5.test.ts 头注同源）；
//  - sleep 120~200ms = 测试注入退避（backoffStartMs=5、cap 25）重排两拍 ≤30ms × ≥4 余量。
// mock 面：f19e5（真 setupChannelStream 管线 + hoistedStore 转发）+ w9send（sendMessage 驱动面）
//  + threeValue（hoisted dbService.fetchMessages）三者并集；AiSdkToChunkAdapter 钉**确定性替身**
//  （读流至 done 即结算、零回调）——消除「合成 finish → onComplete 洗 SUCCESS」（baseCallbacks.ts:413-420，
//  浮动 promise）与 finally 的微任务赛跑；wash 行为本身归 D2/组件轨（Track T），本套件钉守卫。
//
// 红形态（GN-004 O-4 口径登记）：D3-1/D3-2/D2r-b = 行为红（loading 被清/停留 processing）；
// D3-4 = 留痕红（degraded 日志缺席）。D2「mount 单发」语义 = 组件层（Track T d4fastswitch 钉）。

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
  appendMessage: vi.fn((_t: string, _m: Message, _b: unknown[], _i?: number) => Promise.resolve()),
  fetchMessages: vi.fn()
}))
vi.mock('@renderer/services/db', () => ({
  dbService: {
    appendMessage: dbMock.appendMessage,
    fetchMessages: dbMock.fetchMessages,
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
vi.mock('@renderer/utils/queue', () => ({
  getTopicQueue: vi.fn(() => ({ add: vi.fn() })),
  waitForTopicQueue: vi.fn(async () => {})
}))
// D3 确定性替身（见头注）：processStream = 读流至 done 即结算、零回调（不触发 onComplete 洗态）
vi.mock('@renderer/aiCore/chunk/AiSdkToChunkAdapter', () => ({
  AiSdkToChunkAdapter: class {
    async processStream(aiSdkResult: { fullStream?: ReadableStream<unknown> }): Promise<string> {
      const stream = aiSdkResult?.fullStream
      if (!stream) return ''
      const reader = stream.getReader()
      for (;;) {
        const { done } = await reader.read()
        if (done) return ''
      }
    }
  }
}))

import { exchangeGuard } from '@renderer/services/subagent/sessionFlowIdempotency'
import { setConnectionRecoveryEnabled, setTurnSentinelEnabled } from '@renderer/utils/featureFlags'

import { newMessagesActions } from '../../newMessage'
import * as messageThunkModule from '../messageThunk'

const { loadAgentSessionMessagesThunk, sendMessage, setupChannelStream } = messageThunkModule

const SESSION_ID = 'session_f20rt'
const TOPIC = `agent-session:${SESSION_ID}`
const KERNEL_ID = 'ses_f20rt_kernel_1'
const BRIDGE = 'http://127.0.0.1:8770'

const runtimeState = { bridgeBaseURL: null as string | null }

const reducer = combineReducers({
  messages: messagesSlice.reducer,
  messageBlocks: messageBlocksSlice.reducer,
  runtime: (state: typeof runtimeState = runtimeState) => state,
  topics: (state: { entities: Record<string, unknown> } = { entities: {} }) => state
})

// immutableCheck:false = 测试面 runtimeState 引用突变（bridgeBaseURL 就地改）合法——
// 产品 runtime slice 为独立 reducer 写入，本测试面仅模拟其读值（器械口径，非产品语义）
const createTestStore = () =>
  configureStore({
    reducer,
    middleware: (getDefaultMiddleware) => getDefaultMiddleware({ serializableCheck: false, immutableCheck: false })
  })

type TestStore = ReturnType<typeof createTestStore>

// 窗口常量标定见头注（f19e5 先例 ×3 / 退避两拍 ×≥4）
const waitFor = async (predicate: () => boolean, timeoutMs = 3000, intervalMs = 25): Promise<void> => {
  const deadline = Date.now() + timeoutMs
  while (Date.now() < deadline) {
    if (predicate()) return
    await new Promise((resolve) => setTimeout(resolve, intervalMs))
  }
  throw new Error('waitFor timeout')
}

const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms))

/** topic loading 原值读取（true/false/undefined 三态可辨） */
const loadingOf = (store: TestStore): boolean | undefined =>
  (store.getState().messages as { loadingByTopic?: Record<string, boolean> }).loadingByTopic?.[TOPIC]

const mkAssistantMsg = (
  id: string,
  status: AssistantMessageStatus,
  agentSessionId?: string,
  blocks: string[] = []
): Message =>
  ({
    id,
    role: 'assistant',
    assistantId: 'eureka',
    topicId: TOPIC,
    createdAt: '2026-10-12T10:00:00.000Z',
    status,
    blocks,
    ...(agentSessionId ? { agentSessionId } : {})
  }) as Message

const mkUserMessage = (blocks: string[]): Message =>
  ({
    id: 'u-f20rt',
    role: 'user',
    assistantId: 'eureka',
    topicId: TOPIC,
    createdAt: '2026-10-12T10:00:01.000Z',
    status: 'success',
    blocks
  }) as Message

const mkMainTextBlock = (id: string, content: string): MessageBlock =>
  ({
    id,
    messageId: 'u-f20rt',
    type: MessageBlockType.MAIN_TEXT,
    content,
    createdAt: '2026-10-12T10:00:01.000Z',
    status: MessageBlockStatus.SUCCESS
  }) as unknown as MessageBlock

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

const fetchBridge = vi.fn()
const okJson = (body: unknown) => ({ ok: true, json: async () => body })
const probeSeen = () => fetchBridge.mock.calls.some((c) => String(c[0]).includes('/api/session/status'))

const apiMock = vi.hoisted(() => ({
  agentSessionStream: {
    getKernelRunningState: vi.fn(async () => ({ running: false, source: 'test-default' }))
  }
}))

let store: TestStore

beforeEach(() => {
  vi.clearAllMocks()
  store = createTestStore()
  hoistedStore.getState = store.getState
  hoistedStore.dispatch = store.dispatch
  runtimeState.bridgeBaseURL = null
  fetchBridge.mockReset()
  fetchBridge.mockResolvedValue(okJson({ data: [] })) // 缺省 idle（未配置用例不得意外持有）
  vi.stubGlobal('fetch', fetchBridge)
  setTurnSentinelEnabled(false)
  setConnectionRecoveryEnabled(false)
  exchangeGuard.clear()
  Object.defineProperty(window, 'api', { value: apiMock, configurable: true })
  apiMock.agentSessionStream.getKernelRunningState.mockResolvedValue({ running: false, source: 'test-default' })
  // 测试注入短退避（生产默认 2s/15s/300s 不变；先例 __setTurnSentinelTestConfigForTest）
  const setCfg = (messageThunkModule as Record<string, unknown>).__setLoadingGuardConfigForTest
  if (typeof setCfg === 'function') {
    ;(setCfg as (c: unknown) => void)({ backoffStartMs: 5, backoffMaxMs: 25, ttlMs: 60_000 })
  }
})

afterEach(() => {
  const dispose = (messageThunkModule as Record<string, unknown>).__disposeLoadingGuardsForTest
  if (typeof dispose === 'function') (dispose as () => void)()
  // fetch 不还原：beforeEach 每次重钉（stubGlobal 可重复覆盖）；不用 unstubAllGlobals——
  // 会连带清掉 setup 文件为全仓钉的 electron/api 全局桩 ⇒ createCallbacks→NotificationService
  // 假红〔run1 实证〕；unstubGlobal 单键 API 本 vitest 版本不存在〔run2 实证〕
  setTurnSentinelEnabled(null)
  setConnectionRecoveryEnabled(null)
  const setCfg = (messageThunkModule as Record<string, unknown>).__setLoadingGuardConfigForTest
  if (typeof setCfg === 'function') (setCfg as (c: unknown) => void)(null)
})

describe('F20 RT Track R · D3 loading 清除守卫（红先证两跑）', () => {
  it('RED-D3-1【缺陷复现】核 busy + 活跃消息 + 卸载 complete() ⇒ 守卫窗口内 loading 保持 true（改前 :3208 无条件清 ⇒ 红）', async () => {
    runtimeState.bridgeBaseURL = BRIDGE
    fetchBridge.mockResolvedValue(okJson({ data: [KERNEL_ID] })) // busy 全集含本会话核 id
    store.dispatch(
      newMessagesActions.addMessage({ topicId: TOPIC, message: mkAssistantMsg('A-live', AssistantMessageStatus.PROCESSING, KERNEL_ID) })
    )
    const ctrl = setupChannelStream(store.dispatch, store.getState as never, TOPIC, 'eureka')
    expect(ctrl.assistantMessageId).toBe('A-live') // E4 复用前提（在飞回合形态）
    store.dispatch(newMessagesActions.setTopicLoading({ topicId: TOPIC, loading: true })) // 在飞态
    ctrl.complete() // 复刻切走链（卸载收口）
    // 改前：finally 无条件清 ⇒ loading 即落 false（waitFor 短路）；改后：守卫探核 busy 持有
    await waitFor(() => probeSeen() || loadingOf(store) === false)
    await sleep(150) // 退避重排窗（5ms 起 ⇒ 数拍重探仍 busy）
    expect(loadingOf(store), '核 busy ⇒ 守卫窗口内 loading 必须仍为 true（改前必 false ⇒ 红）').toBe(true)
    expect(probeSeen(), '守卫必须实际探核（观测动作发生性，AGENTS §4.13）').toBe(true)
  })

  it('RED-D3-2【漏斗防漏】finishTopicLoading 路径（sendMessage finally）同场景不清（改前 :127 无条件清 ⇒ 红）', async () => {
    runtimeState.bridgeBaseURL = BRIDGE
    fetchBridge.mockResolvedValue(okJson({ data: [KERNEL_ID] }))
    store.dispatch(
      newMessagesActions.addMessage({ topicId: TOPIC, message: mkAssistantMsg('A-live', AssistantMessageStatus.PROCESSING, KERNEL_ID) })
    )
    store.dispatch(newMessagesActions.setTopicLoading({ topicId: TOPIC, loading: true }))
    const thunk = sendMessage(
      mkUserMessage(['blk-f20rt-u']),
      [mkMainTextBlock('blk-f20rt-u', '切走窗口的新消息')],
      mkAssistant(),
      TOPIC,
      { agentId: 'eureka', sessionId: SESSION_ID }
    )
    await thunk(store.dispatch as never, store.getState as never)
    await waitFor(() => probeSeen() || loadingOf(store) === false)
    await sleep(150)
    expect(loadingOf(store), 'finishTopicLoading 单点同受守卫（4 调用点漏斗，改前必 false ⇒ 红）').toBe(true)
  })

  it('RED-D3-3【反事实·判据非恒真】busy=idle ⇒ complete() 后照常清；「仍 true」断言须 AssertionError', async () => {
    runtimeState.bridgeBaseURL = BRIDGE
    fetchBridge.mockResolvedValue(okJson({ data: [] })) // idle（busy 全集不含核 id）
    store.dispatch(
      newMessagesActions.addMessage({ topicId: TOPIC, message: mkAssistantMsg('A-live', AssistantMessageStatus.PROCESSING, KERNEL_ID) })
    )
    store.dispatch(newMessagesActions.setTopicLoading({ topicId: TOPIC, loading: true }))
    const ctrl = setupChannelStream(store.dispatch, store.getState as never, TOPIC, 'eureka')
    ctrl.complete()
    await waitFor(() => loadingOf(store) === false) // idle ⇒ 正常清（GREEN 形态）
    expect(loadingOf(store)).toBe(false)
    let threw = false
    try {
      expect(loadingOf(store), '反事实：仅 busy 形态持有').toBe(true)
    } catch {
      threw = true
    }
    expect(threw, 'D3-1 判据非恒真：idle 形态必须能红').toBe(true)
  })

  it('RED-D3-4【fail-open】探针不可达 ⇒ 立即清 + degraded 日志在场（改前无 degraded 留痕 ⇒ 红）', async () => {
    runtimeState.bridgeBaseURL = BRIDGE
    fetchBridge.mockRejectedValue(new Error('bridge down'))
    const warnSpy = vi.spyOn(console, 'warn').mockImplementation(() => {})
    try {
      store.dispatch(
        newMessagesActions.addMessage({ topicId: TOPIC, message: mkAssistantMsg('A-live', AssistantMessageStatus.PROCESSING, KERNEL_ID) })
      )
      store.dispatch(newMessagesActions.setTopicLoading({ topicId: TOPIC, loading: true }))
      const ctrl = setupChannelStream(store.dispatch, store.getState as never, TOPIC, 'eureka')
      ctrl.complete()
      await waitFor(() => loadingOf(store) === false)
      expect(loadingOf(store), '不可达 ⇒ fail-open 立即清（防桥崩 UI 呆滞）').toBe(false)
      expect(
        warnSpy.mock.calls.some((args) => JSON.stringify(args).includes('degraded')),
        'degraded 日志必须在场（改前 :3208 直清无此留痕 ⇒ 红）'
      ).toBe(true)
    } finally {
      warnSpy.mockRestore()
    }
  })
})

describe('F20 RT Track R · 同签名跳过守卫（D1 配套）', () => {
  it('RED-SG【stale processing 收敛】current=[processing 同 id] vs incoming=[success 同 id 同 blocks] ⇒ 必须 REPLACE（改前同签名跳过 ⇒ 红）', async () => {
    store.dispatch(
      newMessagesActions.messagesReceived({
        topicId: TOPIC,
        messages: [mkAssistantMsg('m1', AssistantMessageStatus.PROCESSING, KERNEL_ID, ['b1'])]
      })
    )
    dbMock.fetchMessages.mockResolvedValueOnce({
      messages: [mkAssistantMsg('m1', AssistantMessageStatus.SUCCESS, KERNEL_ID, ['b1'])],
      blocks: []
    })
    await loadAgentSessionMessagesThunk(SESSION_ID)(store.dispatch, store.getState)
    expect(
      store.getState().messages.entities['m1']?.status,
      '活动投影必须经 REPLACE 收敛为快照终态（改前同签名跳过 ⇒ 停留 processing ⇒ 红）'
    ).toBe(AssistantMessageStatus.SUCCESS)
  })

  it('SG-回归护栏：两侧皆终态时同签名仍跳过（E40 幂等语义不因本修复放宽）', async () => {
    store.dispatch(
      newMessagesActions.messagesReceived({
        topicId: TOPIC,
        messages: [mkAssistantMsg('m1', AssistantMessageStatus.SUCCESS, KERNEL_ID, ['b1'])]
      })
    )
    const idsRef = store.getState().messages.messageIdsByTopic[TOPIC]
    dbMock.fetchMessages.mockResolvedValueOnce({
      messages: [mkAssistantMsg('m1', AssistantMessageStatus.SUCCESS, KERNEL_ID, ['b1'])],
      blocks: []
    })
    await loadAgentSessionMessagesThunk(SESSION_ID)(store.dispatch, store.getState)
    expect(store.getState().messages.messageIdsByTopic[TOPIC], '终态同签名 ⇒ 引用不变（E40 恒等）').toBe(idsRef)
  })
})

describe('F20 RT Track R · D2 busy 回放消费（信封透传层）', () => {
  // 层位登记：D2「mount 无条件单发 getKernelRunningState」语义在组件层内联实现
  // （AgentSessionMessages.tsx mount sync effect，不经 messageThunk 命名导出——防扩组件
  // 测试高密度 mock 面），其组件级契约由 Track T 资产钉住（AgentSessionMessages.d4fastswitch
  // .test.tsx A3/A6 + I7-③ 探针计数）；本套件钉 thunk 层信封 running 消费（D2r-b 两例）。

  it('RED-D2r-b【信封透传】GetHistory running=true ⇒ 消费置 loading + guard 复位 + finally 守卫持有（改前信封无 running 消费 ⇒ 红）', async () => {
    runtimeState.bridgeBaseURL = BRIDGE
    fetchBridge.mockResolvedValue(okJson({ data: [KERNEL_ID] }))
    exchangeGuard.markComplete(SESSION_ID)
    dbMock.fetchMessages.mockResolvedValueOnce({
      messages: [mkAssistantMsg('k1', AssistantMessageStatus.SUCCESS, KERNEL_ID)],
      blocks: [],
      running: true
    })
    await loadAgentSessionMessagesThunk(SESSION_ID)(store.dispatch, store.getState)
    await waitFor(() => probeSeen() || loadingOf(store) === false)
    await sleep(120)
    expect(loadingOf(store), '信封 running=true ⇒ busyEvidence 武装守卫持有 loading（改前 finally 无条件清 ⇒ 红）').toBe(true)
    expect(exchangeGuard.isComplete(SESSION_ID), 'isComplete 时 reset').toBe(false)
  })

  it('RED-D2r-b-反事实 信封无 running ⇒ finally 照常清（活跃集空快路径）', async () => {
    dbMock.fetchMessages.mockResolvedValueOnce({
      messages: [mkAssistantMsg('k1', AssistantMessageStatus.SUCCESS, KERNEL_ID)],
      blocks: []
    })
    await loadAgentSessionMessagesThunk(SESSION_ID)(store.dispatch, store.getState)
    await sleep(150)
    expect(loadingOf(store), '无 running ⇒ 不武装，照常清').not.toBe(true)
  })
})
