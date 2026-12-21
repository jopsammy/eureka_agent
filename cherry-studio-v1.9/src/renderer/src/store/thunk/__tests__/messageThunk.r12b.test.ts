// F21 R12 案2（b 批）【红先证】：回合中断（TurnConvergenceError / D_div，channel 路径）双面修复——
//
// 根因（现场四方取证坐实）：会话视图订阅/挂载 ⇒ 主进程 restoreDelegationBlocksForView 补产
// 「restored subagent-start」帧 ⇒ 渲染层把其当新活动开头 → getOrCreateStream 建「补产展示流」
// + 物化 assistant 消息（E5 首内容帧语义）——但该流**无任何 turn 终态**（无 complete），
// 内核空闲 15s 后哨兵 D_div 误判「内核已收口但渲染侧未收到终态」→ channelFallbackConverge
// 落「回合中断」错误块（实证 test_reports/f21/r12/b/probe_store.json：6 个错误块全部与
// 订阅时刻相关，其中末条 2e3b67b9 即「会话最后一行」；内核 DB 无对应 turn）。
//
// 修复三面（最小 diff，零契约）：
//  (a) 补产展示流自收口（messageThunk setupChannelStream）：restored 帧突发且无实质帧
//      ⇒ 静默窗后自 complete（合成 finish ⇒ success）——哨兵随 complete 收兵，不落错误块；
//  (b) 收敛前核真值对账（无 M4 绑定时）：内核 done ⇒ 按 success 采纳（不落错误块）；
//      无证据/核 busy/采纳门不过 ⇒ 维持 fail-closed（真悬挂仍收敛）；
//  (c) fallback 后迟到终态 ⇒ 清理收敛错误块（防「消息已翻 success 而错误卡残留」）。
//
// 红先证两跑（修前/修后）：G-A1 / G-B1 / G-B3 修前必红（缺陷在场——waitFor 超时或断言
// 失败）；G-A2 / G-A2b / G-B2 为非恒真护栏（防过度收口/过度采纳），修前后均绿。
// 时窗配置：真实标定之压缩（settle=750ms 与 div=2500ms 的相对关系保持 —— settle < div；
// 生产为 750ms ≪ 15s）。
import { combineReducers, configureStore } from '@reduxjs/toolkit'
import { messageBlocksSlice } from '@renderer/store/messageBlock'
import { messagesSlice } from '@renderer/store/newMessage'
import type { Message } from '@renderer/types/newMessage'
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
vi.mock('@renderer/services/NotificationService', () => ({
  NotificationService: { getInstance: () => ({ send: vi.fn(() => Promise.resolve()) }) }
}))
vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { SEND_MESSAGE: 'SEND_MESSAGE', MESSAGE_COMPLETE: 'MESSAGE_COMPLETE', SUBAGENT_MANIFESTED: 'SUBAGENT_MANIFESTED' },
  EventEmitter: { on: vi.fn(() => vi.fn()), off: vi.fn(), emit: vi.fn() }
}))
// F21 R14A 环境替身（非产品行为、零断言影响）：messageThunk 静态图经 UI 链对 '@ide-panel'
// 非类型导入（模块8 dist → xterm.css）在 jsdom 工程 collect 期炸（2026-10-11 R13B dist
// 重建后出现，r12b 同炸实证）；钉替身切断。
vi.mock('@ide-panel', () => ({ idePanelStore: { isHostActive: () => false, requestJump: () => {} } }))
vi.mock('@ide-panel/governance', () => ({
  GOV_VISUAL: { bg: '', bgStrong: '', border: '' },
  GOV_BLOCK_CLASS: 'gov-block'
}))

import { __resetConnectionRecoveryForTest, connectionRecoveryCoordinator } from '@renderer/services/messageStreaming/connectionRecoveryCoordinator'
import {
  __disposeAllTurnSentinelsForTest,
  __setTurnSentinelTestConfigForTest
} from '@renderer/services/messageStreaming/turnConvergenceSentinel'
import { exchangeGuard } from '@renderer/services/subagent/sessionFlowIdempotency'

import { newMessagesActions } from '../../newMessage'
import { setupChannelStream } from '../messageThunk'

// 补产展示流自收口窗（与 messageThunk 实现常量同值；红先证期以本字面量驱动，
// 实现落地后保持同名常量对齐——生产 750ms ≪ T_DIV 15s）。
const CHANNEL_REPLAY_PRESENTATION_SETTLE_MS = 750

const SESSION_ID = 'ses-r12b'
const TOPIC = `agent-session:${SESSION_ID}`
const KERNEL_SESSION_ID = 'ses_kernel_r12b'

const reducer = combineReducers({
  messages: messagesSlice.reducer,
  messageBlocks: messageBlocksSlice.reducer,
  runtime: (state: { bridgeBaseURL: string | null } = { bridgeBaseURL: 'http://127.0.0.1:1' }) => state,
  topics: (state: { entities: Record<string, unknown> } = { entities: {} }) => state
})

const createTestStore = () =>
  configureStore({
    reducer,
    middleware: (getDefaultMiddleware) => getDefaultMiddleware({ serializableCheck: false })
  })

const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms))

const waitFor = async (predicate: () => boolean, timeoutMs = 8000, intervalMs = 25): Promise<void> => {
  const deadline = Date.now() + timeoutMs
  while (Date.now() < deadline) {
    if (predicate()) return
    await new Promise((resolve) => setTimeout(resolve, intervalMs))
  }
  throw new Error('waitFor timeout')
}

const topicMessageIds = (store: ReturnType<typeof createTestStore>) =>
  store.getState().messages.messageIdsByTopic[TOPIC] ?? []

const mkSeedUser = (id: string): Message =>
  ({
    id,
    role: 'user',
    assistantId: 'eureka',
    topicId: TOPIC,
    createdAt: '2026-10-10T10:00:00.000Z',
    status: 'success',
    blocks: [],
    agentSessionId: KERNEL_SESSION_ID
  }) as unknown as Message

const seedStore = (store: ReturnType<typeof createTestStore>) => {
  store.dispatch(newMessagesActions.addMessage({ topicId: TOPIC, message: mkSeedUser('u-seed-r12b') }))
}

const messageStatus = (store: ReturnType<typeof createTestStore>, id: string) =>
  store.getState().messages.entities[id]?.status

const messageBlocks = (store: ReturnType<typeof createTestStore>, id: string) => {
  const msg = store.getState().messages.entities[id]
  if (!msg) return []
  return (msg.blocks ?? [])
    .map((bid: string) => store.getState().messageBlocks.entities[bid])
    .filter(Boolean) as Array<Record<string, any>>
}

const hasConvergenceErrorBlock = (store: ReturnType<typeof createTestStore>, id: string) =>
  messageBlocks(store, id).some(
    (b) => b.type === MessageBlockType.ERROR && String(b.error?.name ?? '') === 'TurnConvergenceError'
  )

const restoredFrame = (child: string) =>
  ({
    type: 'raw',
    rawValue: {
      type: 'subagent-start',
      subagent: { name: 'GN-004', kind: 'governance', governance_type: 'GN-004' },
      ref: `task_${child}`,
      childSessionId: child,
      childKernelSessionId: `ses_kernel_${child}`,
      parentSessionId: SESSION_ID,
      task: 'restored delegation',
      restored: true
    }
  }) as any

/** 核真值 fetch 路由器（healthz / session/status / session/:sid/message）。 */
const installKernelTruthFetch = (opts: { kernelText?: string | null }) => {
  const text = opts.kernelText
  const fetchMock = vi.fn(async (input: unknown) => {
    const url = String(input)
    if (url.includes('/healthz')) return { ok: true, json: async () => ({ ok: true }) }
    if (url.includes('/api/session/status')) return { ok: true, json: async () => ({ data: [] }) }
    if (/\/api\/session\/[^/]+\/message/.test(url)) {
      const records =
        text === null
          ? []
          : [
              {
                id: 'msg_kernel_r12b',
                type: 'assistant',
                time: { created: Date.now() - 1500, completed: Date.now() - 500 },
                content: [
                  { type: 'text', text },
                  { type: 'step-finish', reason: 'stop' }
                ]
              }
            ]
      return { ok: true, json: async () => ({ data: records }) }
    }
    return { ok: true, json: async () => ({}) }
  })
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

beforeEach(() => {
  vi.clearAllMocks()
  // clearAllMocks 不清实现——显式复位 fetchMessages 默认（空快照；G-B1 用 mockImplementationOnce 级覆盖）
  dbMock.fetchMessages.mockImplementation(async () => ({ messages: [] as unknown[], blocks: [] as unknown[] }))
  exchangeGuard.clear()
  __resetConnectionRecoveryForTest()
  // F21 R14A 环境替身（非产品行为）：真 LoggerService/NotificationService 经传递导入绕 mock 时
  // 需 window.electron.ipcRenderer（+ipcRenderer.on）；真 SpanManagerService.endTrace 需
  // window.api.trace.saveData——jsdom 缺省 undefined ⇒ 构造期/日志路径 TypeError 中断异步链
  // （A/B 实证与修复无关、前后同败的环境退化）；钉完整空实现。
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
  Object.defineProperty(window, 'api', {
    value: { trace: { saveData: vi.fn(async () => undefined), saveEntity: vi.fn(async () => undefined) } },
    configurable: true
  })
  // settle=750ms 与 div=2500ms 的相对序保持（settle < div；生产 750ms ≪ 15s）
  __setTurnSentinelTestConfigForTest({
    ackTimeoutMs: 60_000,
    divTimeoutMs: 2_500,
    selfTimeoutMs: 2_500,
    endGraceMs: 1_000,
    pollIntervalMs: 100,
    maxLifetimeMs: 120_000
  })
  // 默认桥探针：核 idle（busy 全集为空）；message 投影默认空（absent）
  installKernelTruthFetch({ kernelText: null })
})

afterEach(() => {
  __disposeAllTurnSentinelsForTest()
  __setTurnSentinelTestConfigForTest(null)
  __resetConnectionRecoveryForTest()
  vi.unstubAllGlobals()
})

describe('R12 案2 (a)：补产展示流自收口（restored 帧无 turn 终态 ⇒ 不得被 D_div 误收敛）', () => {
  it('G-A1【红→绿】restored 突发（无实质帧）⇒ 展示流自收口 success；静默超窗不落「回合中断」；委派卡不污染', async () => {
    const store = createTestStore()
    hoistedStore.getState = store.getState
    hoistedStore.dispatch = store.dispatch
    seedStore(store)

    const ctrl = setupChannelStream(store.dispatch, store.getState as any, TOPIC, 'eureka')
    ctrl.pushChunk(restoredFrame('child_a'))

    // 自收口（b 面接线前：此 waitFor 超时 = 红——流悬挂直至 D_div 落错）
    await waitFor(() => messageStatus(store, ctrl.assistantMessageId) === AssistantMessageStatus.SUCCESS, 5_000)

    // 静默超窗（> div 2500ms + 余量）：仍 success 且无「回合中断」错误块（哨兵随 complete 收兵）
    await sleep(3_000)
    expect(messageStatus(store, ctrl.assistantMessageId), '静默超窗后不得被 D_div 反报').toBe(
      AssistantMessageStatus.SUCCESS
    )
    expect(hasConvergenceErrorBlock(store, ctrl.assistantMessageId), '不得落「回合中断」错误块').toBe(false)
    expect(ctrl.isClosed, '展示流已收口').toBe(true)

    // 委派卡（restored 第三态）不得被 onComplete legacy 'success' finalize 污染
    const subagentBlocks = messageBlocks(store, ctrl.assistantMessageId).filter(
      (b) => b.type === MessageBlockType.SUBAGENT
    )
    expect(subagentBlocks.length, 'restored 委派卡已建').toBeGreaterThanOrEqual(1)
    expect(subagentBlocks[0].status, '委派卡保持第三态（非 success）').not.toBe(MessageBlockStatus.SUCCESS)

    // E4 咬合：自收口即标记收口（防迟到孤立帧重建流）
    expect(exchangeGuard.isComplete(SESSION_ID)).toBe(true)
  })

  it('G-A2【护栏·非恒真】补产帧后出现实质帧 ⇒ 不收口（展示流归实质回合所有）', async () => {
    const store = createTestStore()
    hoistedStore.getState = store.getState
    hoistedStore.dispatch = store.dispatch
    seedStore(store)

    const ctrl = setupChannelStream(store.dispatch, store.getState as any, TOPIC, 'eureka')
    ctrl.pushChunk(restoredFrame('child_b'))
    ctrl.pushChunk({ type: 'text-start' } as any)
    ctrl.pushChunk({ type: 'text-delta', text: '半句', textDelta: '半句' } as any)
    await waitFor(() => topicMessageIds(store).includes(ctrl.assistantMessageId))

    // 超过 settle 窗（750ms）+ 余量：仍 processing（未被自收口抢跑）
    await sleep(CHANNEL_REPLAY_PRESENTATION_SETTLE_MS + 500)
    expect(messageStatus(store, ctrl.assistantMessageId), '实质帧在场 ⇒ 不得自收口').toBe(
      AssistantMessageStatus.PROCESSING
    )

    // 且随后既有终态路径仍正常工作（complete ⇒ success；不误伤）
    ctrl.complete()
    await waitFor(() => messageStatus(store, ctrl.assistantMessageId) === AssistantMessageStatus.SUCCESS, 3_000)
    expect(hasConvergenceErrorBlock(store, ctrl.assistantMessageId)).toBe(false)
  })

  it('G-A2b【护栏·非恒真】复用活动消息的流（非新建）不被自收口抢跑', async () => {
    const store = createTestStore()
    hoistedStore.getState = store.getState
    hoistedStore.dispatch = store.dispatch
    seedStore(store)

    // 预置一条活动（processing）assistant 消息：模拟「订阅时正有实质回合在跑」
    const activeMsg = {
      id: 'm-active-live',
      role: 'assistant',
      assistantId: 'eureka',
      topicId: TOPIC,
      createdAt: '2026-10-10T10:00:01.000Z',
      status: AssistantMessageStatus.PROCESSING,
      blocks: [],
      agentSessionId: KERNEL_SESSION_ID
    } as unknown as Message
    store.dispatch(newMessagesActions.addMessage({ topicId: TOPIC, message: activeMsg }))

    const ctrl = setupChannelStream(store.dispatch, store.getState as any, TOPIC, 'eureka')
    expect(ctrl.assistantMessageId, '复用活动消息（不新建）').toBe('m-active-live')

    ctrl.pushChunk(restoredFrame('child_c'))
    await sleep(CHANNEL_REPLAY_PRESENTATION_SETTLE_MS + 500)
    // 复用路径：不得因 restored 帧自收口他回合的在飞消息
    expect(messageStatus(store, 'm-active-live'), '复用路径不自收口').toBe(AssistantMessageStatus.PROCESSING)
    ctrl.complete()
    await waitFor(() => messageStatus(store, 'm-active-live') === AssistantMessageStatus.SUCCESS, 3_000)
  })
})

describe('R12 案2 (b)：收敛前核真值对账（无 M4 绑定分支）', () => {
  it('G-B1【红→绿】无绑定 + 核真值 done ⇒ 采纳 success（不落「中断」错误块）', async () => {
    const store = createTestStore()
    hoistedStore.getState = store.getState
    hoistedStore.dispatch = store.dispatch
    seedStore(store)

    const ctrl = setupChannelStream(store.dispatch, store.getState as any, TOPIC, 'eureka')
    // 制造「无 M4 绑定」（绑定被他路释放形态）：收敛走新增核真值对账分支
    connectionRecoveryCoordinator.unregister(SESSION_ID, 'test-no-binding')

    // 核真值：completed assistant 且文本 ⊇ 本地已呈现（B3 单调门）
    installKernelTruthFetch({ kernelText: '半句 完整答复' })
    ctrl.pushChunk({ type: 'text-start' } as any)
    ctrl.pushChunk({ type: 'text-delta', text: '半句', textDelta: '半句' } as any)
    await waitFor(() => topicMessageIds(store).includes(ctrl.assistantMessageId))

    // 采纳通道：核快照 REPLACE（UPC rekey 后同 id 形态——live 消息即核记录 id）
    dbMock.fetchMessages.mockImplementationOnce(async () => ({
      messages: [
        {
          id: ctrl.assistantMessageId,
          role: 'assistant',
          assistantId: 'eureka',
          topicId: TOPIC,
          createdAt: '2026-10-10T10:00:01.000Z',
          status: 'success',
          blocks: [],
          agentSessionId: KERNEL_SESSION_ID
        } as unknown as Message
      ],
      blocks: []
    }))

    // D_div（2500ms）触发 ⇒ 核真值 done ⇒ success 采纳（修前：直接 fallback ⇒ ERROR = 红）
    await waitFor(() => messageStatus(store, ctrl.assistantMessageId) === AssistantMessageStatus.SUCCESS, 8_000)
    expect(hasConvergenceErrorBlock(store, ctrl.assistantMessageId), '采纳成功不得落「中断」错误块').toBe(false)
  })

  it('G-B2【护栏·fail-closed】无绑定 + 核真值 absent（无证据）⇒ 维持失败关闭收敛', async () => {
    const store = createTestStore()
    hoistedStore.getState = store.getState
    hoistedStore.dispatch = store.dispatch
    seedStore(store)

    const ctrl = setupChannelStream(store.dispatch, store.getState as any, TOPIC, 'eureka')
    connectionRecoveryCoordinator.unregister(SESSION_ID, 'test-no-binding')
    // 默认 stub：/message 返回空（absent）——不得冒充 done
    ctrl.pushChunk({ type: 'text-start' } as any)
    ctrl.pushChunk({ type: 'text-delta', text: '半句', textDelta: '半句' } as any)
    await waitFor(() => topicMessageIds(store).includes(ctrl.assistantMessageId))

    await waitFor(() => messageStatus(store, ctrl.assistantMessageId) === AssistantMessageStatus.ERROR, 8_000)
    expect(hasConvergenceErrorBlock(store, ctrl.assistantMessageId), '无证据 ⇒ 真悬挂仍收敛（错误块在场）').toBe(true)
  })
})

describe('R12 案2 (c)：fallback 收敛后迟到终态的残留清理', () => {
  it('G-B3【红→绿】fallback 收敛后迟到 complete ⇒ 收敛错误块被清理且消息 success', async () => {
    const store = createTestStore()
    hoistedStore.getState = store.getState
    hoistedStore.dispatch = store.dispatch
    seedStore(store)

    const ctrl = setupChannelStream(store.dispatch, store.getState as any, TOPIC, 'eureka')
    connectionRecoveryCoordinator.unregister(SESSION_ID, 'test-no-binding')
    ctrl.pushChunk({ type: 'text-start' } as any)
    ctrl.pushChunk({ type: 'text-delta', text: '半句', textDelta: '半句' } as any)
    await waitFor(() => topicMessageIds(store).includes(ctrl.assistantMessageId))

    // 先失败关闭收敛（absent）
    await waitFor(() => messageStatus(store, ctrl.assistantMessageId) === AssistantMessageStatus.ERROR, 8_000)
    expect(hasConvergenceErrorBlock(store, ctrl.assistantMessageId)).toBe(true)

    // 迟到终态（组件 'complete' 事件路径 = streamCtrlRef.current.complete()）
    ctrl.complete()
    await waitFor(() => messageStatus(store, ctrl.assistantMessageId) === AssistantMessageStatus.SUCCESS, 3_000)
    // 残留清理：错误块出目录 + 出块表（修前：错误块残留 = 红）
    expect(hasConvergenceErrorBlock(store, ctrl.assistantMessageId), '迟到终态 ⇒ 收敛错误块清理').toBe(false)
  })

  it('G-B3b【护栏·非恒真】正常终态（无收敛）不受清理逻辑影响', async () => {
    const store = createTestStore()
    hoistedStore.getState = store.getState
    hoistedStore.dispatch = store.dispatch
    seedStore(store)

    const ctrl = setupChannelStream(store.dispatch, store.getState as any, TOPIC, 'eureka')
    ctrl.pushChunk({ type: 'text-start' } as any)
    ctrl.pushChunk({ type: 'text-delta', text: '完整回答', textDelta: '完整回答' } as any)
    ctrl.complete()
    await waitFor(() => messageStatus(store, ctrl.assistantMessageId) === AssistantMessageStatus.SUCCESS, 3_000)
    expect(hasConvergenceErrorBlock(store, ctrl.assistantMessageId)).toBe(false)
    expect(messageBlocks(store, ctrl.assistantMessageId).length).toBeGreaterThan(0)
  })
})
