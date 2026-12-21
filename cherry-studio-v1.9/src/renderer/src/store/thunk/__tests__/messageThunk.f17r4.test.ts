// F17 R4 / Batch B 【红→绿】路径2（频道流）K-d 哨兵接线 + K-c·F2 delta 计数强制提交——
// 真管道集成（setupChannelStream + 真 reducer + 局部 store；mock 面 = f19e5 先例逐字复用）。
//
// 判据：
//  - K-d：悬挂回合（无 complete/终态帧）⇒ 收敛为「中断」终态（消息 ERROR + 错误块 +
//    exchangeGuard 收口）；正常终态（complete 合成 finish）⇒ 不收敛（误伤面自证）。
//    收敛动作与 F19 E4 复用 guard 咬合：收敛后不被他轮复用（新 setup 不绑旧消息）。
//  - F2：突发（68 deltas @6ms ≈ 160/s，U-1 实测口径）下可见提交数 ≥10（对照消融 ≤7）。
//    RED 两跑制：$env:F17_R4_REDFIRST='1' 时追加反事实断言（哨兵/强制提交关闭 ⇒ 期望
//    该发生的未发生，断言失败 = 判据非恒真证据）。
//
// 窗口常量：全部经 __setTurnSentinelTestConfigForTest 缩短（40/120/200ms），
// 生产标定见 turnConvergenceSentinel.ts（90s/15s/3s）。
import { combineReducers, configureStore } from '@reduxjs/toolkit'
import { messageBlocksSlice } from '@renderer/store/messageBlock'
import { messagesSlice } from '@renderer/store/newMessage'
import type { Message } from '@renderer/types/newMessage'
import { AssistantMessageStatus, MessageBlockType } from '@renderer/types/newMessage'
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
// F21 R14A 环境替身（非产品行为、零断言影响）：messageThunk 静态图经 UI 链对 '@ide-panel'
// 非类型导入（模块8 dist → xterm.css）在 jsdom 工程 collect 期炸（2026-10-11 R13B dist
// 重建后出现，r12b 同炸实证）；钉替身切断。
vi.mock('@ide-panel', () => ({ idePanelStore: { isHostActive: () => false, requestJump: () => {} } }))
vi.mock('@ide-panel/governance', () => ({
  GOV_VISUAL: { bg: '', bgStrong: '', border: '' },
  GOV_BLOCK_CLASS: 'gov-block'
}))

import { __resetFastLaneForTest, fastLane } from '@renderer/services/messageStreaming/fastLane'
import {
  __disposeAllTurnSentinelsForTest,
  __setTurnSentinelTestConfigForTest
} from '@renderer/services/messageStreaming/turnConvergenceSentinel'
import { exchangeGuard } from '@renderer/services/subagent/sessionFlowIdempotency'
import {
  setDeltaForceCommitEnabled,
  setTurnSentinelEnabled
} from '@renderer/utils/featureFlags'

import { newMessagesActions } from '../../newMessage'
import { cancelThrottledBlockUpdate, setupChannelStream } from '../messageThunk'

const RED_RUN = typeof process !== 'undefined' && process.env?.F17_R4_REDFIRST === '1'
const SESSION_ID = 'ses-f17r4'
const TOPIC = `agent-session:${SESSION_ID}`

const KERNEL_SESSION_ID = 'ses_kernel_f17r4'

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

const waitFor = async (predicate: () => boolean, timeoutMs = 3000, intervalMs = 25): Promise<void> => {
  const deadline = Date.now() + timeoutMs
  while (Date.now() < deadline) {
    if (predicate()) return
    await new Promise((resolve) => setTimeout(resolve, intervalMs))
  }
  throw new Error('waitFor timeout')
}

const topicMessageIds = (store: ReturnType<typeof createTestStore>) =>
  store.getState().messages.messageIdsByTopic[TOPIC] ?? []

const mkUserWithKernelId = (id: string): Message =>
  ({
    id,
    role: 'user',
    assistantId: 'eureka',
    topicId: TOPIC,
    createdAt: '2026-10-06T10:00:00.000Z',
    status: 'success',
    blocks: [],
    agentSessionId: KERNEL_SESSION_ID
  }) as unknown as Message

const seedKernelIdMessage = (store: ReturnType<typeof createTestStore>) => {
  store.dispatch(newMessagesActions.addMessage({ topicId: TOPIC, message: mkUserWithKernelId('u-kernel-seed') }))
}

const messageStatus = (store: ReturnType<typeof createTestStore>, id: string) =>
  store.getState().messages.entities[id]?.status

beforeEach(() => {
  vi.clearAllMocks()
  exchangeGuard.clear()
  // F21 R14A 环境替身（非产品行为）：真 LoggerService/NotificationService 经传递导入绕 mock 时
  // 需 window.electron.ipcRenderer（+on）；真 SpanManagerService.endTrace 需 window.api.trace.saveData
  // ——jsdom 缺省 undefined ⇒ 构造期/日志路径 TypeError 中断异步链（R14A A/B 实证与修复无关
  // 的环境退化、前后同败）；钉完整空实现。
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
  __setTurnSentinelTestConfigForTest({
    ackTimeoutMs: 200,
    divTimeoutMs: 120,
    selfTimeoutMs: 120,
    endGraceMs: 120,
    pollIntervalMs: 40,
    maxLifetimeMs: 60_000
  })
  // 桥探针：默认核 idle（busy 全集为空）
  vi.stubGlobal(
    'fetch',
    vi.fn(async () => ({ ok: true, json: async () => ({ data: [] }) }))
  )
})

afterEach(() => {
  __disposeAllTurnSentinelsForTest()
  __setTurnSentinelTestConfigForTest(null)
  setTurnSentinelEnabled(null)
  setDeltaForceCommitEnabled(null)
  vi.unstubAllGlobals()
})

describe('K-d 路径2（频道流）收敛接线（GREEN 正向）', () => {
  it('G-D_ack：零内容悬挂回合 ⇒ 物化一条「受理超时」终态消息（失败关闭，不零足迹吞没）', async () => {
    const store = createTestStore()
    hoistedStore.getState = store.getState
    hoistedStore.dispatch = store.dispatch
    seedKernelIdMessage(store)

    const ctrl = setupChannelStream(store.dispatch, store.getState as any, TOPIC, 'eureka')
    expect(topicMessageIds(store), '未物化（零内容）').toEqual(['u-kernel-seed'])

    await waitFor(() => messageStatus(store, ctrl.assistantMessageId) === AssistantMessageStatus.ERROR, 4000)
    const msg = store.getState().messages.entities[ctrl.assistantMessageId]
    expect(msg, '收敛动作须物化消息（E5 边界）').toBeTruthy()
    const blocks = msg!.blocks.map((bid: string) => store.getState().messageBlocks.entities[bid])
    const errorBlock: any = blocks.find((b: any) => b?.type === MessageBlockType.ERROR)
    expect(errorBlock, '错误块在场（fail-loud 可见）').toBeTruthy()
    expect(String(errorBlock.error?.message)).toContain('受理超时')
    // E4 复用 guard：收敛即收口（防迟到帧重建流）
    expect(exchangeGuard.isComplete(SESSION_ID)).toBe(true)
    // E5 语义：物化恰一次
    expect(dbMock.appendMessage).toHaveBeenCalledTimes(1)
  })

  it('G-D_div：已受理（有内容）+ 核 idle + 静默 ⇒ 收敛为「中断」终态', async () => {
    const store = createTestStore()
    hoistedStore.getState = store.getState
    hoistedStore.dispatch = store.dispatch
    seedKernelIdMessage(store)

    const ctrl = setupChannelStream(store.dispatch, store.getState as any, TOPIC, 'eureka')
    ctrl.pushChunk({ type: 'text-start' } as any)
    ctrl.pushChunk({ type: 'text-delta', text: '半句', textDelta: '半句' } as any)
    await waitFor(() => topicMessageIds(store).includes(ctrl.assistantMessageId))

    await waitFor(() => messageStatus(store, ctrl.assistantMessageId) === AssistantMessageStatus.ERROR, 4000)
    const msg = store.getState().messages.entities[ctrl.assistantMessageId]
    const blocks = msg!.blocks.map((bid: string) => store.getState().messageBlocks.entities[bid])
    const errorBlock: any = blocks.find((b: any) => b?.type === MessageBlockType.ERROR)
    expect(String(errorBlock?.error?.message)).toContain('中断')
  })

  it('G-正常终态不误伤：complete()（合成 finish）⇒ success 且随后不得被收敛覆盖', async () => {
    const store = createTestStore()
    hoistedStore.getState = store.getState
    hoistedStore.dispatch = store.dispatch
    seedKernelIdMessage(store)

    const ctrl = setupChannelStream(store.dispatch, store.getState as any, TOPIC, 'eureka')
    ctrl.pushChunk({ type: 'text-start' } as any)
    ctrl.pushChunk({ type: 'text-delta', text: '完整回答', textDelta: '完整回答' } as any)
    ctrl.pushChunk({ type: 'text-end' } as any)
    ctrl.complete()

    await waitFor(() => messageStatus(store, ctrl.assistantMessageId) === AssistantMessageStatus.SUCCESS, 4000)
    // 等待超过测试版全部阈值（ack=200ms / div=120ms）后仍是 success
    await new Promise((resolve) => setTimeout(resolve, 500))
    expect(messageStatus(store, ctrl.assistantMessageId)).toBe(AssistantMessageStatus.SUCCESS)
    const msg = store.getState().messages.entities[ctrl.assistantMessageId]
    const blocks = msg!.blocks.map((bid: string) => store.getState().messageBlocks.entities[bid])
    expect(blocks.some((b: any) => b?.type === MessageBlockType.ERROR)).toBe(false)
  })

  it('G-E4 咬合：收敛后（ERROR）新 setup 不复用收敛消息（终态不被复用续写）', async () => {
    const store = createTestStore()
    hoistedStore.getState = store.getState
    hoistedStore.dispatch = store.dispatch
    seedKernelIdMessage(store)

    const ctrl1 = setupChannelStream(store.dispatch, store.getState as any, TOPIC, 'eureka')
    await waitFor(() => messageStatus(store, ctrl1.assistantMessageId) === AssistantMessageStatus.ERROR, 4000)

    const ctrl2 = setupChannelStream(store.dispatch, store.getState as any, TOPIC, 'eureka')
    expect(ctrl2.assistantMessageId, '收敛（error）消息不得被复用').not.toBe(ctrl1.assistantMessageId)
  })
})

describe('K-c·F2 delta 计数强制提交（GREEN 正向；对照实验 = 同口径 A/B）', () => {
  const pushBurst = async (ctrl: { pushChunk: (c: any) => void }, deltas: number, spacingMs: number) => {
    ctrl.pushChunk({ type: 'text-start' } as any)
    for (let i = 1; i <= deltas; i++) {
      ctrl.pushChunk({ type: 'text-delta', text: 'x'.repeat(i), textDelta: 'x' } as any)
      if (spacingMs > 0) await new Promise((resolve) => setTimeout(resolve, spacingMs))
    }
  }

  /** 单臂：68 deltas @6ms（U-1 实测 160/s 突发口径）→ 可见提交计数（含 text-start 直发）。 */
  const runArm = async (forceCommit: boolean): Promise<number> => {
    if (forceCommit) setDeltaForceCommitEnabled(true) // P3 退役后默认 OFF——显式还原旧语义（断言不动）
    else setDeltaForceCommitEnabled(false)
    const store = createTestStore()
    hoistedStore.getState = store.getState
    let count = 0
    const original = store.dispatch
    const counting = (action: any) => {
      if (action?.type === 'messageBlocks/updateOneBlock') count += 1
      return original(action)
    }
    hoistedStore.dispatch = counting
    const ctrl = setupChannelStream(counting as any, store.getState as any, TOPIC, 'eureka')
    await pushBurst(ctrl, 68, 6)
    await new Promise((resolve) => setTimeout(resolve, 120))
    ctrl.complete()
    return count
  }

  it('G-F2 对照实验：强制提交臂 显著高于 消融臂（绝对 ≥10 ∧ 相对 ≥1.5×）', async () => {
    const ablated = await runArm(false)
    const forced = await runArm(true)
    console.log(`[F17R4-F2] visible commits: ablated=${ablated} forced=${forced}`)
    expect(forced, `强制提交臂可见提交数（消融=${ablated}）`).toBeGreaterThanOrEqual(10)
    expect(forced, `相对消融臂（消融=${ablated}）`).toBeGreaterThanOrEqual(Math.ceil(ablated * 1.5))
  })
})

// ---------------------------------------------------------------------------
// RED-FIRST（反事实，期望失败）——证明 GREEN 判据非恒真（哨兵/强制提交是承重的）。
// 跑法：$env:F17_R4_REDFIRST='1'; vitest run <本文件> --testNamePattern RED-FIRST
// ---------------------------------------------------------------------------
describe.runIf(RED_RUN)('RED-FIRST 反事实（期望 AssertionError）', () => {
  it('RED-FIRST 1：关闭哨兵 ⇒ 悬挂回合「必须收敛」（反事实——实际不收敛 ⇒ 失败）', async () => {
    const store = createTestStore()
    hoistedStore.getState = store.getState
    hoistedStore.dispatch = store.dispatch
    seedKernelIdMessage(store)
    setTurnSentinelEnabled(false)

    const ctrl = setupChannelStream(store.dispatch, store.getState as any, TOPIC, 'eureka')
    void ctrl
    await new Promise((resolve) => setTimeout(resolve, 700))
    expect(
      messageStatus(store, ctrl.assistantMessageId),
      '反事实：哨兵在场时悬挂应收敛为 error；关闭后不会——此处断言 error 应失败'
    ).toBe(AssistantMessageStatus.ERROR)
  })

  it('RED-FIRST 2：强制提交必须「无增量」（反事实——实际显著增量 ⇒ 断言失败）', async () => {
    // 与 GREEN 对照实验同口径：消融臂 vs 强制臂；反事实 = 声称二者相等
    setDeltaForceCommitEnabled(false)
    const storeA = createTestStore()
    hoistedStore.getState = storeA.getState
    let countA = 0
    const origA = storeA.dispatch
    const countingA = (action: any) => {
      if (action?.type === 'messageBlocks/updateOneBlock') countA += 1
      return origA(action)
    }
    hoistedStore.dispatch = countingA
    const ctrlA = setupChannelStream(countingA as any, storeA.getState as any, TOPIC, 'eureka')
    ctrlA.pushChunk({ type: 'text-start' } as any)
    for (let i = 1; i <= 68; i++) {
      ctrlA.pushChunk({ type: 'text-delta', text: 'x'.repeat(i), textDelta: 'x' } as any)
      await new Promise((resolve) => setTimeout(resolve, 6))
    }
    await new Promise((resolve) => setTimeout(resolve, 120))
    ctrlA.complete()

    setDeltaForceCommitEnabled(true) // P3 退役后默认 OFF——显式还原（断言不动）
    const storeB = createTestStore()
    hoistedStore.getState = storeB.getState
    let countB = 0
    const origB = storeB.dispatch
    const countingB = (action: any) => {
      if (action?.type === 'messageBlocks/updateOneBlock') countB += 1
      return origB(action)
    }
    hoistedStore.dispatch = countingB
    const ctrlB = setupChannelStream(countingB as any, storeB.getState as any, TOPIC, 'eureka')
    ctrlB.pushChunk({ type: 'text-start' } as any)
    for (let i = 1; i <= 68; i++) {
      ctrlB.pushChunk({ type: 'text-delta', text: 'x'.repeat(i), textDelta: 'x' } as any)
      await new Promise((resolve) => setTimeout(resolve, 6))
    }
    await new Promise((resolve) => setTimeout(resolve, 120))
    ctrlB.complete()

    console.log(`[F17R4-F2-RED] ablated=${countA} forced=${countB}`)
    expect(countB, '反事实：声称强制提交无增量（实际应显著增量）——相等断言应失败').toBeLessThanOrEqual(countA)
  })
})

// F17 R6-B2-P2：cancelThrottledBlockUpdate × 显示道清扫对齐（P1 遗留⑤）
// 判据：块收口/类型切换的 cancel 出口必须同清扫显示道本块条目（pending+latest）——
// 否则已完成块的显示道残留会在重挂载时被"追平"复活（陈旧内容面）+ 内存面。
describe('F17 R6-B2-P2 cancel × fastLane 清扫对齐', () => {
  it('C1 cancelThrottledBlockUpdate ⇒ 显示道本块清扫（isActive=false）', () => {
    __resetFastLaneForTest()
    fastLane.publish('blk-cancel-1', 'hello')
    expect(fastLane.isActive('blk-cancel-1')).toBe(true)
    cancelThrottledBlockUpdate('blk-cancel-1')
    expect(fastLane.isActive('blk-cancel-1')).toBe(false)
  })
})
