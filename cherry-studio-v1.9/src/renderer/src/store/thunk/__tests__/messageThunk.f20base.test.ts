// F20 立项批【红先证两跑】基线静默停止键缺席——F2 在飞发送登记 + F2b 守卫解析末位补腿。
//
// 变更档：.trae/documents/20261012_模块0_F20基线静默停止键修复批.md。
// 根因（刺探档 rt/base/ + 归因表钉死）：首回合发送 → mount 快照对账 finally → D3 守卫
// guardProbeTick 核 id 三源全 miss（消息未回写 agentSessionId / 回扫 miss / hint 缓存 miss——
// D2 mount 探针跑在核会话创建之前）⇒ unresolvable 分支 fail-open 降级清灯 ⇒ 发送在飞期
// 无人再置位 ⇒ 停止键整窗缺席（核 busy）。~1s 时序窗。
//
// 手法库（popper-sword-coding，编号+验证状态引用）：
//  - #7 变因对照（已实证）：B1（registry 在飞 ⇒ F2 持有）vs 反事实（IPC false ⇒ 照常清）
//    vs B2（无 registry + IPC true ⇒ F2b 持有）——同注入路径多形态互为对照，分腿归因；
//  - #2 await 窗口注入（已实证）：loadAgentSessionMessagesThunk finally 与发送在飞窗并发
//    （实况时序的结构性复现——快照 REPLACE 把核 id 洗掉 + finally 守卫即发即至）；
//  - 反事实锚：反事实用例断言「错误期望须 AssertionError」（判据非恒真证据）；
//  - P3 消融（#7）：反转 F2 判定（has ⇒ miss）跑 B1 场景 ⇒ 必红；还原 ⇒ 绿恢复（承重证明，
//    证据落 test_reports/f20_live/rt/base2/p3_ablation.json，由驱动侧执行并落盘）。
// 窗口常量标定（可复算）：
//  - waitFor 3000ms = f20rt 同源先例（f19e5 实测流收口/守卫首拍 ≤1s × 3 安全系数）；
//  - sleep 150ms = 测试注入退避（backoffStartMs=5、cap 25）重排两拍 ≤30ms × ≥4 余量。
// mock 面：f20rt 全套（hoistedStore 转发 + dbService/queue/adapter 替身）+ settings slice
// （P4：apiServer.enabled=false ⇒ createAgentMessageStream :763 显式 throw——错误路径注入点）
// + apiMock.agentSessionStream.getKernelRunningState（F2b IPC 仪器）。
// 测试钩子可选调用（typeof 检查）：改前（无 F2）钩子缺席自动跳过 ⇒ B1/B2 红在目标缺陷
// （unresolvable fail-open 清灯）；改后钩子在场 ⇒ 同用例转绿。红归因锚见变更档 §四。
//
// 红形态（GN-004 O-4 口径登记）：B1/B2 = 行为红（loading 被降级清）；反事实/P4 = 绿护栏
// （修复不得破坏 fail-open 与逃逸阀语义）。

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
const queueAddRun = vi.hoisted(() => ({ run: false }))
vi.mock('@renderer/utils/queue', () => ({
  // P4 需要 fetchAndProcessAgentResponseImpl 真跑（queue.add 立即执行 fn）；其余用例不进发送链
  getTopicQueue: vi.fn(() => ({ add: (fn: () => Promise<unknown>) => (queueAddRun.run ? fn() : Promise.resolve()) })),
  waitForTopicQueue: vi.fn(async () => {})
}))
// 确定性替身（f20rt 同源口径）：processStream = 读流至 done 即结算、零回调（不触发 onComplete 洗态）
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

const { loadAgentSessionMessagesThunk, sendMessage } = messageThunkModule

const SESSION_ID = 'session_f20base'
const TOPIC = `agent-session:${SESSION_ID}`

const runtimeState = { bridgeBaseURL: null as string | null }
const settingsState = { apiServer: { enabled: false } }

const reducer = combineReducers({
  messages: messagesSlice.reducer,
  messageBlocks: messageBlocksSlice.reducer,
  runtime: (state: typeof runtimeState = runtimeState) => state,
  settings: (state: typeof settingsState = settingsState) => state,
  topics: (state: { entities: Record<string, unknown> } = { entities: {} }) => state
})

// immutableCheck:false = 测试面 runtimeState/settingsState 引用突变合法（f20rt 同源器械口径）
const createTestStore = () =>
  configureStore({
    reducer,
    middleware: (getDefaultMiddleware) => getDefaultMiddleware({ serializableCheck: false, immutableCheck: false })
  })

type TestStore = ReturnType<typeof createTestStore>

// 窗口常量标定见头注（f20rt 同源 ×3 / 退避两拍 ×≥4）
const waitFor = async (predicate: () => boolean, timeoutMs = 3000, intervalMs = 25): Promise<void> => {
  const deadline = Date.now() + timeoutMs
  while (Date.now() < deadline) {
    if (predicate()) return
    await new Promise((resolve) => setTimeout(resolve, intervalMs))
  }
  throw new Error('waitFor timeout')
}

const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms))

const loadingOf = (store: TestStore): boolean | undefined =>
  (store.getState().messages as { loadingByTopic?: Record<string, boolean> }).loadingByTopic?.[TOPIC]

const mkAssistantMsg = (id: string, status: AssistantMessageStatus, agentSessionId?: string): Message =>
  ({
    id,
    role: 'assistant',
    assistantId: 'eureka',
    topicId: TOPIC,
    createdAt: '2026-10-12T10:00:00.000Z',
    status,
    blocks: [],
    ...(agentSessionId ? { agentSessionId } : {})
  }) as Message

const mkUserMessage = (blocks: string[]): Message =>
  ({
    id: 'u-f20base',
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
    messageId: 'u-f20base',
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

const apiMock = vi.hoisted(() => ({
  agentSessionStream: {
    getKernelRunningState: vi.fn(async () => ({ running: false, source: 'test-default' }))
  }
}))

/** F2 测试钩子（可选调用：改前缺席自动跳过——保证改前红落在目标缺陷而非器械） */
const setInflight = (topicId: string, inflight: boolean): void => {
  const fn = (messageThunkModule as Record<string, unknown>).__setInflightSendForTest
  if (typeof fn === 'function') (fn as (t: string, i: boolean) => void)(topicId, inflight)
}
const inflightHas = (topicId: string): boolean => {
  const fn = (messageThunkModule as Record<string, unknown>).__getInflightSendsForTest
  if (typeof fn === 'function') return ((fn as () => ReadonlySet<string>)()).has(topicId)
  return false
}

let store: TestStore

beforeEach(() => {
  vi.clearAllMocks()
  store = createTestStore()
  hoistedStore.getState = store.getState
  hoistedStore.dispatch = store.dispatch
  runtimeState.bridgeBaseURL = null
  queueAddRun.run = false
  exchangeGuard.clear()
  Object.defineProperty(window, 'api', { value: apiMock, configurable: true })
  apiMock.agentSessionStream.getKernelRunningState.mockResolvedValue({ running: false, source: 'test-default' })
  // W3b 提示缓存清空（三源 miss 之 hint 面；改前该钩子缺席 = 默认空，等价）
  const clearHints = (messageThunkModule as Record<string, unknown>).__clearKernelIdHintsForTest
  if (typeof clearHints === 'function') (clearHints as () => void)()
  // F2 registry 清空（隔离；改前钩子缺席自动跳过）
  const clearInflight = (messageThunkModule as Record<string, unknown>).__clearInflightSendsForTest
  if (typeof clearInflight === 'function') (clearInflight as () => void)()
  // 测试注入短退避（生产默认 2s/15s/300s 不变；先例 __setTurnSentinelTestConfigForTest）
  const setCfg = (messageThunkModule as Record<string, unknown>).__setLoadingGuardConfigForTest
  if (typeof setCfg === 'function') {
    ;(setCfg as (c: unknown) => void)({ backoffStartMs: 5, backoffMaxMs: 25, ttlMs: 60_000 })
  }
})

afterEach(() => {
  const dispose = (messageThunkModule as Record<string, unknown>).__disposeLoadingGuardsForTest
  if (typeof dispose === 'function') (dispose as () => void)()
  const clearInflight = (messageThunkModule as Record<string, unknown>).__clearInflightSendsForTest
  if (typeof clearInflight === 'function') (clearInflight as () => void)()
  setTurnSentinelEnabled(null)
  setConnectionRecoveryEnabled(null)
  const setCfg = (messageThunkModule as Record<string, unknown>).__setLoadingGuardConfigForTest
  if (typeof setCfg === 'function') (setCfg as (c: unknown) => void)(null)
})

/**
 * 首回合在飞窗场景（根因链结构性复现，#2 await 窗口注入）：
 * 快照 REPLACE 把消息面洗成「无核 id 的 processing assistant」⇒ mount 快照对账 finally
 * 即发即至 ⇒ 守卫三源 miss。registry/IPC 两变因由用例分别布置（#7 变因对照）。
 */
const driveMountSnapshotGuard = async (opts: { inflight?: boolean; ipcRunning?: boolean }): Promise<void> => {
  if (opts.inflight !== undefined) setInflight(TOPIC, opts.inflight)
  if (opts.ipcRunning !== undefined) {
    apiMock.agentSessionStream.getKernelRunningState.mockResolvedValue(
      opts.ipcRunning ? { running: true, source: 'mirror' } : { running: false, source: 'mirror' }
    )
  }
  // 发送路径已置 loading（:1237 已过、finally 未至——在飞窗）
  store.dispatch(newMessagesActions.setTopicLoading({ topicId: TOPIC, loading: true }))
  // 快照：processing assistant 且无 agentSessionId（回扫 miss）+ 无 running 信封（D2 证词缺席）
  dbMock.fetchMessages.mockResolvedValueOnce({
    messages: [mkAssistantMsg('k-first-turn', AssistantMessageStatus.PROCESSING)],
    blocks: []
  })
  await loadAgentSessionMessagesThunk(SESSION_ID)(store.dispatch, store.getState)
}

describe('F20 立项批 · F2 在飞发送登记 / F2b 守卫解析末位补腿（红先证两跑）', () => {
  it('RED-B1【改前必红·F2 主刀】registry 在飞 + 三源 miss + IPC false ⇒ loading 保持 true（改前 unresolvable 降级清 ⇒ 红）', async () => {
    await driveMountSnapshotGuard({ inflight: true, ipcRunning: false })
    // 改前：无 F2 ⇒ unresolvable 分支 doClear ⇒ loading=false（断言 true 必红——红在目标缺陷）
    await sleep(150) // 退避重排窗（5ms 起 ⇒ 数拍重排；改后每拍均被 registry 挡）
    expect(loadingOf(store), '发送在飞期 loading 清除权归发送方 finally 逃逸阀（F2；与核态无关）').toBe(true)
  })

  it('RED-B2【改前必红·F2b 补腿】无 registry + 三源 miss + IPC running=true ⇒ 守卫咨询后持有（改前无咨询直接清 ⇒ 红）', async () => {
    await driveMountSnapshotGuard({ inflight: false, ipcRunning: true })
    await sleep(150)
    expect(loadingOf(store), '核 id 不可解析但核真在跑（IPC running=true）⇒ 守卫按 busy 持有（F2b）').toBe(true)
    expect(
      apiMock.agentSessionStream.getKernelRunningState.mock.calls.length,
      'F2b 必须实际咨询 IPC（观测动作发生性，AGENTS §4.13；改前无咨询 = 0 ⇒ 红）'
    ).toBeGreaterThan(0)
  })

  it('反事实-F2b【判据非恒真】IPC running=false ⇒ doClear 照常 + degraded 日志在场；「仍 true」须 AssertionError', async () => {
    const warnSpy = vi.spyOn(console, 'warn').mockImplementation(() => {})
    try {
      await driveMountSnapshotGuard({ inflight: false, ipcRunning: false })
      await waitFor(() => loadingOf(store) === false)
      expect(loadingOf(store), '核不在跑 ⇒ fail-open 照常清（防桥崩 UI 呆滞语义不因 F2b 收紧）').toBe(false)
      expect(
        warnSpy.mock.calls.some((args) => JSON.stringify(args).includes('degraded')),
        'degraded 日志必须在场（留痕语义保留）'
      ).toBe(true)
      let threw = false
      try {
        expect(loadingOf(store), '反事实：仅 running=true 形态持有').toBe(true)
      } catch {
        threw = true
      }
      expect(threw, 'B1/B2 判据非恒真：idle 形态必须能红').toBe(true)
    } finally {
      warnSpy.mockRestore()
    }
  })

  it('P4-逃逸阀【错误路径 finally】sendMessage 全链错误收口 ⇒ registry 清理 + loading 清不受阻', async () => {
    queueAddRun.run = true // queue.add 立即执行发送 fn（真实在飞链）
    // settings.apiServer.enabled=false ⇒ createAgentMessageStream 显式 throw（:763）⇒ catch ⇒ finally
    const thunk = sendMessage(
      mkUserMessage(['blk-f20base-u']),
      [mkMainTextBlock('blk-f20base-u', '首回合发送的错误路径')],
      mkAssistant(),
      TOPIC,
      { agentId: 'eureka', sessionId: SESSION_ID }
    )
    await thunk(store.dispatch as never, store.getState as never)
    await waitFor(() => loadingOf(store) === false)
    expect(loadingOf(store), '发送方 finally 无条件清（:1581 直发收口逃逸阀）不被 F2 阻').toBe(false)
    expect(inflightHas(TOPIC), '错误分支 finally 必须注销 registry（防泄漏 ⇒ 守卫永挡）').toBe(false)
  })

  it('P4-注销后不挡【registry 语义边界】在飞注销（发送 finally 已跑）⇒ 守卫照常清 + degraded 在场', async () => {
    const warnSpy = vi.spyOn(console, 'warn').mockImplementation(() => {})
    try {
      setInflight(TOPIC, true)
      setInflight(TOPIC, false) // 模拟发送 finally 的 delete 已执行
      await driveMountSnapshotGuard({ inflight: undefined, ipcRunning: false })
      await waitFor(() => loadingOf(store) === false)
      expect(loadingOf(store), '注销后守卫不再被 registry 挡（照常 fail-open 清）').toBe(false)
      expect(warnSpy.mock.calls.some((args) => JSON.stringify(args).includes('degraded')), 'degraded 在场').toBe(true)
    } finally {
      warnSpy.mockRestore()
    }
  })
})
