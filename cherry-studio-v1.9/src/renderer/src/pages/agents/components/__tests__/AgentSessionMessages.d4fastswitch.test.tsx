/**
 * F20 修复批 Wave 2 Track T —— D4 快速切换信号丢失：组件级故障注入（A3/A6）。
 *
 * 变更档：.trae/documents/20261012_模块8_F20RT测试资产批.md
 * 契约来源（Wave 1 冻结，mock 层按此建模、不依赖产品实现存在）：
 *   - D1：GetHistory 在飞回合（busy）尾 assistant `status:'processing'`；idle/unknown ⇒ 'success'。
 *   - D2：`window.api.agentSessionStream.getKernelRunningState(sessionId) → {running, kernelSessionId?, source}`；
 *     mount sync 无条件单发；running=true ⇒ setTopicLoading(true)。
 *   - D3：channel finally / loadAgent finally / finishTopicLoading 三点守卫（busy 不清、不可达才 fail-open 清）。
 *   - 信号投影：呼吸三点 = AgentSessionMessages.tsx:737-742（showWorkingIndicator）→ :924
 *     `<AgentWorkingIndicator/>` ⇒ DOM 锚 `[data-agent-working="true"]`。
 *
 * 红先证（I8 两跑制精神，本案为「改前红跑」半场——GREEN 留 Wave 3 M/R 修复后）：
 *   - A3 核心案：改前产品无 D2 查询 ⇒ busy 恒「unknown」⇒ mock 按契约返洗写快照（success）
 *     ⇒ 切回后锚缺席 ⇒ waitFor 2s 红。案内嵌反事实红锚（翻转断言必炸）。
 *   - A6 契约对照：busy ⇒ fetch 必须返 processing 且 REPLACE 尊重之 + loading 不被 fail-open 清——
 *     改前 busy unknown ⇒ 洗写 ⇒ 三断言全红。
 *
 * I7 器械自检（三证前置，不齐 ⇒ 当前不可判定，禁判红/绿）：
 *   ① remount 后 `[data-msg-id]` 命中 > 0（渲染面活着）；
 *   ② fetchMessages（loadAgentSessionMessagesThunk）调用计数 > 0（挂载取数链发生）；
 *   ③ getKernelRunningState 仪器应答正确——产品调用计数 > 0（post-fix 形态）；
 *     改前产品零调用 ⇒ 测试直探证明 mock 应答 running=true 并记 `probeFallback=true`
 *     （产品零调用本身即 D2 缺席的红侧缺陷签名，非器械故障）。
 *
 * harness 与 AgentSessionMessages.r14e.test.tsx 同法（真 newMessage/messageBlock reducer +
 * storeRef 真桥 + window.api 直挂）；messageThunk mock 建模 D1 契约端点：
 * busy「已知」=（getKernelRunningState 被产品调用过 ∧ running）——busy 未知/否 ⇒ 洗写侧。
 * 「切走」复刻说明：洗写链（REPLACE success + setTopicLoading(false)）为改前系统在离开期
 * 留下的 store 终态，本测试以等价 store 写复刻（与 sb5 remount 范式互补：无首次挂载，
 * 规避首次挂载自身触发的对账拉取对 phase-1 夹具的覆盖）。
 */
import { act, render, waitFor } from '@testing-library/react'
import type { PropsWithChildren } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { configureStore } from '@reduxjs/toolkit'
import newMessagesReducer, { newMessagesActions } from '@renderer/store/newMessage'
import { messageBlocksSlice, upsertOneBlock } from '@renderer/store/messageBlock'
import type { Message, MessageBlock } from '@renderer/types/newMessage'
import { MessageBlockType } from '@renderer/types/newMessage'

const KERNEL_SID = 'ses_kernel_d4_0001'

const mocks = vi.hoisted(() => ({
  getHistoryCount: 0,
  loadTopicCount: 0,
  dirtyBy: {} as Record<string, boolean>,
  kernelRunning: false,
  getKernelRunningStateCalls: 0,
  i7ProbeFallback: false,
  /** I7 直探：与 window.api 同一底层应答逻辑，不计入产品调用计数（防探针污染 busy 判定）。 */
  probeKernelRunningState: null as null | (() => Promise<{ running: boolean; kernelSessionId?: string; source: string }>),
  storeRef: {
    current: null as unknown as {
      dispatch: (a: unknown) => unknown
      getState: () => unknown
      subscribe: (l: () => void) => () => void
    }
  }
}))

vi.mock('@logger', () => ({
  loggerService: {
    withContext: () => ({ info: vi.fn(), warn: vi.fn(), error: vi.fn(), silly: vi.fn(), debug: vi.fn() })
  }
}))
// 导出面完整性（§4.8 行为差异 1）：真实链 store/messageBlock 值引用 WEB_SEARCH_SOURCE
vi.mock('@renderer/types', () => ({
  TopicType: { Chat: 'chat', Session: 'session' },
  WEB_SEARCH_SOURCE: {}
}))
vi.mock('@renderer/components/ContextMenu', () => ({ default: ({ children }: PropsWithChildren) => children }))
vi.mock('@renderer/components/Icons', () => ({ LoadingIcon: () => null }))
vi.mock('@renderer/hooks/agents/useAgent', () => ({ useAgent: () => ({ agent: undefined, isLoading: false }) }))
vi.mock('@renderer/hooks/agents/useSession', () => ({ useSession: () => ({ session: undefined, isLoading: false }) }))
vi.mock('@renderer/hooks/useAutoLoadMore', () => ({ useAutoLoadMore: () => {} }))
vi.mock('@renderer/hooks/useMessageOperations', async () => {
  const React = await import('react')
  return {
    useEurekaSessionId: () => '',
    useEurekaCapabilityActions: () => ({ revert: vi.fn(), compact: vi.fn(), fork: vi.fn() }),
    useTopicMessages: (topicId: string) => {
      const state = React.useSyncExternalStore(
        mocks.storeRef.current.subscribe,
        () => mocks.storeRef.current.getState()
      ) as {
        messages: { messageIdsByTopic: Record<string, string[]>; entities: Record<string, Message> }
      }
      return React.useMemo(
        () =>
          (state.messages.messageIdsByTopic[topicId] ?? [])
            .map((id) => state.messages.entities[id])
            .filter((m): m is Message => !!m),
        [state, topicId]
      )
    }
  }
})
vi.mock('@renderer/hooks/useScrollPosition', () => ({
  default: () => ({ containerRef: { current: null }, handleScroll: () => {} })
}))
vi.mock('@renderer/hooks/useSettings', () => ({ useSettings: () => ({ messageNavigation: 'none' }) }))
vi.mock('@renderer/hooks/useTimer', () => ({ useTimer: () => ({ setTimeoutTimer: () => {} }) }))
vi.mock('@renderer/pages/home/Messages/MessageAnchorLine', () => ({ default: () => null }))
// 消息可见性观测面：mock MessageGroup 暴露 data-msg-id
vi.mock('@renderer/pages/home/Messages/MessageGroup', () => ({
  default: ({ messages }: { messages: Array<Message & { index: number }> }) => (
    <div data-group>
      {messages.map((m) => (
        <div key={m.id} data-msg-id={m.id} />
      ))}
    </div>
  )
}))
vi.mock('@renderer/pages/home/Messages/NarrowLayout', () => ({ default: ({ children }: PropsWithChildren) => children }))
vi.mock('@renderer/pages/home/Messages/shared', () => ({
  MessagesContainer: ({ children }: PropsWithChildren) => <div>{children}</div>,
  ScrollContainer: ({ children }: PropsWithChildren) => <div>{children}</div>
}))
vi.mock('@renderer/pages/home/Markdown/Markdown', () => ({ default: () => null }))
vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { SEND_MESSAGE: 'SEND_MESSAGE' },
  EventEmitter: { on: () => vi.fn(), emit: () => {}, off: () => {} }
}))
vi.mock('@renderer/services/MessagesService', () => ({
  getGroupedMessages: (messages: Array<Message & { index?: number }>) => {
    const groups: Record<string, Array<Message & { index: number }>> = {}
    messages.forEach((message, index) => {
      const key =
        message.role === 'assistant' && (message as { askId?: string }).askId
          ? 'assistant' + (message as { askId?: string }).askId
          : message.role + message.id
      if (!groups[key]) groups[key] = []
      groups[key].push({ ...message, index })
    })
    return groups
  }
}))
vi.mock('@renderer/store/u6Signal', () => ({ u6SignalActions: { signalReceived: vi.fn() } }))
vi.mock('@renderer/utils/abortController', () => ({ addAbortController: () => {} }))
vi.mock('antd', () => ({ Spin: () => null, Button: () => null }))
vi.mock('lucide-react', () => ({ ChevronDown: () => null, ChevronRight: () => null, ChevronUp: () => null, ShieldCheck: () => null, Archive: () => null, GitFork: () => null, CircleX: () => null, LoaderCircle: () => null, RotateCw: () => null }))
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key }),
  initReactI18next: { type: '3rdParty', init: vi.fn() },
  Trans: ({ children }: PropsWithChildren) => children
}))

vi.mock('@renderer/store', async () => {
  const React = await import('react')
  return {
    useAppDispatch: () => mocks.storeRef.current.dispatch,
    useAppSelector: (selector: (state: unknown) => unknown) =>
      React.useSyncExternalStore(
        mocks.storeRef.current.subscribe,
        () => selector(mocks.storeRef.current.getState())
      ),
    useAppStore: () => mocks.storeRef.current,
    default: {
      dispatch: (a: unknown) => mocks.storeRef.current.dispatch(a),
      getState: () => mocks.storeRef.current.getState(),
      subscribe: (cb: () => void) => mocks.storeRef.current.subscribe(cb)
    },
    persistor: {},
    handleSaveData: () => {}
  }
})

/**
 * messageThunk 替身 = D1 冻结契约端点（非镜像实现）：
 * busy「已知」（产品做过 D2 查询 getKernelRunningStateCalls>0 ∧ running）⇒ 尾 assistant 'processing'；
 * idle/unknown ⇒ 'success'（洗写——改前 GetHistory 无条件洗写形态的契约化）。
 * busy 判定在调用时快照（记 busyKnownAtFetch），不受其后测试探针计数污染。
 */
vi.mock('@renderer/store/thunk/messageThunk', async () => {
  const { buildAgentSessionTopicId } = await import('@renderer/utils/agentSession')
  const { newMessagesActions: NMA } = await import('@renderer/store/newMessage')
  const mkUser = (): Message =>
    ({
      id: 'u1',
      role: 'user',
      assistantId: 'agent-a',
      topicId: '',
      createdAt: '2026-10-12T10:00:01.000Z',
      status: 'success',
      blocks: ['blk-u1']
    }) as Message
  const mkAssistant = (status: string): Message =>
    ({
      id: 'a1',
      role: 'assistant',
      assistantId: 'agent-a',
      topicId: '',
      createdAt: '2026-10-12T10:00:02.000Z',
      status,
      blocks: ['blk-a1-unknown'],
      askId: 'u1'
    }) as Message
  return {
    loadAgentSessionMessagesThunk:
      (sessionId: string) => async (dispatch: (a: unknown) => unknown, getState?: () => unknown) => {
        const topicId = buildAgentSessionTopicId(sessionId)
        mocks.getHistoryCount += 1
        const busyKnown = mocks.getKernelRunningStateCalls > 0 && mocks.kernelRunning === true
        const tail: string = busyKnown ? 'processing' : 'success'
        ;(mocks as unknown as { lastFetchBusyKnown?: boolean }).lastFetchBusyKnown = busyKnown
        const st = (getState ? getState() : mocks.storeRef.current.getState()) as {
          messages: { messageIdsByTopic: Record<string, string[]> }
        }
        void st
        dispatch(
          NMA.messagesReceived({
            topicId,
            messages: [mkUser(), mkAssistant(tail)],
            source: 'history-snapshot'
          })
        )
      },
    setupChannelStream: () => ({
      assistantMessageId: 'assistant-x',
      pushChunk: () => {},
      complete: () => {},
      error: () => {}
    }),
    addChannelUserMessage: () => {},
    loadTopicMessagesThunk: () => async () => {
      mocks.loadTopicCount += 1
    },
    throttledBlockUpdate: vi.fn(),
    cancelThrottledBlockUpdate: vi.fn(),
    cleanupMultipleBlocks: vi.fn()
  }
})

import AgentSessionMessages from '../AgentSessionMessages'
import { clearInitialSyncForTest, exchangeGuard, resetNavDigestForTest } from '@renderer/services/subagent/sessionFlowIdempotency'

const SESSION_A = 'session-d4fs'
const TOPIC_A = `agent-session:${SESSION_A}`

const settle = async () => {
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 30))
  })
}

const makeStore = () =>
  configureStore({
    reducer: {
      messages: newMessagesReducer,
      messageBlocks: messageBlocksSlice.reducer
    },
    middleware: (getDefaultMiddleware) => getDefaultMiddleware({ serializableCheck: false })
  })
type TestStore = ReturnType<typeof makeStore>

const mkBlock = (id: string, messageId: string, type: MessageBlockType, content?: string): MessageBlock =>
  ({
    id,
    messageId,
    type,
    createdAt: '2026-10-12T10:00:00.000Z',
    status: 'success',
    ...(type === MessageBlockType.MAIN_TEXT ? { content } : {})
  }) as MessageBlock

/** 预载「真实在飞态」：user（最新回合之问，可见）+ assistant processing（在飞尾，UNKNOWN 块不可见）。 */
const preloadLiveInFlight = (store: TestStore) => {
  store.dispatch(upsertOneBlock(mkBlock('blk-u1', 'u1', MessageBlockType.MAIN_TEXT, '进行中的问题')))
  store.dispatch(upsertOneBlock(mkBlock('blk-a1-unknown', 'a1', MessageBlockType.UNKNOWN)))
  store.dispatch(
    newMessagesActions.addMessage({
      topicId: TOPIC_A,
      message: {
        id: 'u1',
        role: 'user',
        assistantId: 'agent-a',
        topicId: TOPIC_A,
        createdAt: '2026-10-12T10:00:01.000Z',
        status: 'success',
        blocks: ['blk-u1']
      } as Message
    })
  )
  store.dispatch(
    newMessagesActions.addMessage({
      topicId: TOPIC_A,
      message: {
        id: 'a1',
        role: 'assistant',
        assistantId: 'agent-a',
        topicId: TOPIC_A,
        createdAt: '2026-10-12T10:00:02.000Z',
        status: 'processing',
        blocks: ['blk-a1-unknown'],
        askId: 'u1'
      } as Message
    })
  )
  store.dispatch(newMessagesActions.setTopicLoading({ topicId: TOPIC_A, loading: true }))
}

type MessagesState = {
  messages: {
    messageIdsByTopic: Record<string, string[]>
    entities: Record<string, { status?: string }>
    loadingByTopic: Record<string, boolean>
  }
}

const storeState = (): MessagesState => mocks.storeRef.current.getState() as MessagesState
const tailAssistantStatus = (): string | undefined => storeState().messages.entities['a1']?.status
const loadingOf = (): boolean => storeState().messages.loadingByTopic[TOPIC_A] ?? false

/** 复刻改前「切走」洗写链的 store 终态：REPLACE[user, assistant(success)] + setTopicLoading(false)。 */
const washLikePreFix = (store: TestStore) => {
  store.dispatch(
    newMessagesActions.messagesReceived({
      topicId: TOPIC_A,
      messages: [
        {
          id: 'u1',
          role: 'user',
          assistantId: 'agent-a',
          topicId: TOPIC_A,
          createdAt: '2026-10-12T10:00:01.000Z',
          status: 'success',
          blocks: ['blk-u1']
        } as Message,
        {
          id: 'a1',
          role: 'assistant',
          assistantId: 'agent-a',
          topicId: TOPIC_A,
          createdAt: '2026-10-12T10:00:02.000Z',
          status: 'success',
          blocks: ['blk-a1-unknown'],
          askId: 'u1'
        } as Message
      ],
      source: 'history-snapshot'
    })
  )
  store.dispatch(newMessagesActions.setTopicLoading({ topicId: TOPIC_A, loading: false }))
}

const setupTestEnv = () => {
  mocks.getHistoryCount = 0
  mocks.loadTopicCount = 0
  mocks.dirtyBy = { [SESSION_A]: true }
  mocks.kernelRunning = false
  mocks.getKernelRunningStateCalls = 0
  mocks.i7ProbeFallback = false
  ;(mocks as unknown as { lastFetchBusyKnown?: boolean }).lastFetchBusyKnown = undefined
  exchangeGuard.clear()
  resetNavDigestForTest()
  clearInitialSyncForTest()
  mocks.storeRef.current = makeStore() as never

  const kernelRunningAnswer = async () => ({
    running: mocks.kernelRunning,
    ...(mocks.kernelRunning ? { kernelSessionId: KERNEL_SID } : {}),
    source: 'kernel-status'
  })
  mocks.probeKernelRunningState = kernelRunningAnswer

  Object.defineProperty(window, 'api', {
    value: {
      ...(window as { api?: object }).api,
      agentSessionStream: {
        subscribe: async (sessionId: string) => ({ success: true, sessionId }),
        unsubscribe: async () => ({ success: true }),
        onChunk: () => () => {},
        isSessionDirty: async (sessionId: string) => ({ dirty: mocks.dirtyBy[sessionId] ?? false }),
        clearSessionDirty: async (sessionId: string) => {
          mocks.dirtyBy[sessionId] = false
          return { success: true }
        },
        // D2 契约端点（Wave 1 冻结形状）：改前产品不调用（计数 0 = 缺陷签名）；post-fix mount sync 单发。
        getKernelRunningState: async (sessionId: string) => {
          mocks.getKernelRunningStateCalls += 1
          void sessionId
          return kernelRunningAnswer()
        }
      }
    },
    configurable: true,
    writable: true
  })
}

const anchor = (container: HTMLElement) => container.querySelector('[data-agent-working="true"]')

const captureCounterfactualError = (assertWrong: () => void): unknown => {
  try {
    assertWrong()
    return undefined
  } catch (error) {
    return error
  }
}

/** I7 三证：①渲染面 ②挂载取数链 ③busy 仪器（产品计数>0，或直探 fallback）。三证齐才许判红/绿。 */
const i7Gate = async (container: HTMLElement, rec: { i7?: Record<string, unknown> }) => {
  const msgHits = container.querySelectorAll('[data-msg-id]').length
  expect(msgHits, 'I7-① 渲染面活着（[data-msg-id] 命中>0）').toBeGreaterThan(0)
  expect(mocks.getHistoryCount, 'I7-② 挂载取数链发生（fetchMessages 计数>0）').toBeGreaterThan(0)
  if (mocks.getKernelRunningStateCalls === 0) {
    // 改前形态：产品零调用（D2 缺席——红侧缺陷签名）；直探证明仪器应答与设定一致
    const probe = await mocks.probeKernelRunningState!()
    expect(probe.running, 'I7-③ 直探：busy 仪器应答与设定一致（probeFallback，产品零调用=缺陷签名）').toBe(mocks.kernelRunning)
    mocks.i7ProbeFallback = true
  }
  rec.i7 = {
    msgHits,
    fetchCalls: mocks.getHistoryCount,
    kernelRunningCalls: mocks.getKernelRunningStateCalls,
    probeFallback: mocks.i7ProbeFallback
  }
}

describe('F20 D4 快速切换信号丢失（A3/A6）：切回后工作锚必须恢复', () => {
  beforeEach(setupTestEnv)

  it('A3【核心案·改前红】在飞回合切走被洗写 → 切回（busy 仍在跑）⇒ ≤2s 工作锚在场', async () => {
    const store = mocks.storeRef.current as unknown as TestStore
    // phase-1 夹具：真实在飞态（store 级自检——本相位由在飞流建立，非本挂载建立）
    preloadLiveInFlight(store)
    expect(tailAssistantStatus(), '夹具自检：在飞尾 assistant=processing').toBe('processing')
    expect(loadingOf(), '夹具自检：topicLoading=true').toBe(true)

    // phase-2 复刻改前「切走」洗写链终态
    washLikePreFix(store)
    expect(tailAssistantStatus(), '洗写确认：尾 assistant 被洗为 success（缺陷态）').toBe('success')
    expect(loadingOf(), '洗写确认：loading 被清').toBe(false)

    // phase-3 切回：重挂载（mock getKernelRunningState running=true；busy 未知侧 ⇒ fetch 返同洗写快照）
    mocks.kernelRunning = true
    const { container } = render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await waitFor(() => expect(mocks.getHistoryCount, '挂载取数发生（dirty 驱动）').toBeGreaterThan(0), {
      timeout: 4000,
      interval: 100
    })
    await settle()
    await i7Gate(container, {})

    // 判决（GREEN 期望；改前红：无 D2 查询 ⇒ busy unknown ⇒ 洗写快照 ⇒ 锚缺席）
    // 窗口标定：settle 底噪 30ms × 轮询 100ms；2s = 20 个轮询周期（与 MDLT 段1 同口径 ≤2s）。
    await waitFor(
      () =>
        expect(anchor(container), '切回 ≤2s：核仍在跑（busy）⇒ [data-agent-working="true"] 必须在场').not.toBeNull(),
      { timeout: 2000, interval: 100 }
    )
    expect(tailAssistantStatus(), '契约连带：尾 assistant 恢复 processing（D1 busy ⇒ processing）').toBe('processing')
  })

  it('A3-反事实【判据非恒真】busy=idle + 无在飞 ⇒ 切回后锚不在场（翻转断言必炸）', async () => {
    const store = mocks.storeRef.current as unknown as TestStore
    preloadLiveInFlight(store)
    washLikePreFix(store)
    // busy=idle：核不跑 ⇒ 切回后不得出现工作锚
    mocks.kernelRunning = false
    const { container } = render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await waitFor(() => expect(mocks.getHistoryCount).toBeGreaterThan(0), { timeout: 4000, interval: 100 })
    await settle()
    await i7Gate(container, {})

    expect(anchor(container), 'idle：无在飞 ⇒ 锚缺席').toBeNull()
    const red = captureCounterfactualError(() => {
      expect(anchor(container)).not.toBeNull()
    })
    expect(red, '反事实红锚：翻转断言必须抛 AssertionError').toBeInstanceOf(Error)
    console.log('[D4FS 红锚] A3-反事实翻转:', red instanceof Error ? red.message : String(red))
  })

  it('A6【post-D1 契约对照·改前红】busy ⇒ fetch 返 processing ⇒ REPLACE 尊重 processing + loading 不被 fail-open 清', async () => {
    const store = mocks.storeRef.current as unknown as TestStore
    preloadLiveInFlight(store)
    washLikePreFix(store)
    // post-D1 契约对照：busy ⇒ GetHistory 尾 processing（mock 契约）；D3 守卫 ⇒ loading 不清
    mocks.kernelRunning = true
    const { container } = render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await waitFor(() => expect(mocks.getHistoryCount).toBeGreaterThan(0), { timeout: 4000, interval: 100 })
    await settle()
    await i7Gate(container, {})

    // 判决一：REPLACE 必须尊重 processing（改前红：busy unknown ⇒ 'success' 洗写）
    await waitFor(
      () => expect(tailAssistantStatus(), 'A6：busy ⇒ 快照尾 assistant=processing（REPLACE 尊重 processing）').toBe('processing'),
      { timeout: 2000, interval: 100 }
    )
    // 判决二：信号在场
    expect(anchor(container), 'A6：processing + busy ⇒ 工作锚在场').not.toBeNull()
    // 判决三：loading 恢复且不被拉取收口 fail-open 清（D2 写 + D3 守卫；改前无人写 ⇒ false 红）
    expect(loadingOf(), 'A6：busy 期 loading=true（D2 恢复写，D3 不清）').toBe(true)
  })
})
