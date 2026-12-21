/**
 * F21 R15 Lane E（E 案）：子会话首击加载优化——接线红绿锚（AgentSessionMessages 槽位）。
 *
 * 变更档：.trae/documents/20261011_模块8_R15E_子会话首击加载优化.md
 * 依据：test_reports/f21/r15/m4/REPORT.md §六（A1 演出起止条件 + A3 先画本地/对账条）。
 *
 * 红先证（两跑制）：① 修前红跑 = 演出锚 `data-subagent-loading` / 对账条锚
 *   `data-subagent-syncing` 缺席（断言失败，red_pre 留痕）；② 案内嵌反事实红锚
 *   （缺席/在场判据翻转 ⇒ AssertionError——证明判据有区分力、非恒真）。
 * 器械自检：每案先证观测动作发生（拉取计数 / 消息锚命中 / 拉取门在飞）。
 *
 * harness 与 AgentSessionMessages.r14e.test.tsx 同法（真 newMessage/messageBlock reducer
 * + 真分组替身 + 受控 useTopicMessages 夹具）；核拉取 = 受控 deferred（可观测在飞窗）。
 * 对账合并语义（keptLocal/createdAt 归并）由 R15F 套件层位钉死，本层只钉 UI 交接。
 */
import { act, render, waitFor } from '@testing-library/react'
import type { PropsWithChildren } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { configureStore } from '@reduxjs/toolkit'
import newMessagesReducer, { newMessagesActions } from '@renderer/store/newMessage'
import { messageBlocksSlice, upsertOneBlock } from '@renderer/store/messageBlock'
import type { Message, MessageBlock } from '@renderer/types/newMessage'
import { MessageBlockType } from '@renderer/types/newMessage'

type KernelFixtureItem = { id: string; role: 'user' | 'assistant'; blocks: string[]; text: string; askId?: string }

const mocks = vi.hoisted(() => ({
  getHistoryCount: 0,
  loadTopicCount: 0,
  dirtyBy: {} as Record<string, boolean>,
  pullGate: null as null | { promise: Promise<void>; resolve: () => void },
  pullUnavailable: false,
  kernelFixture: [] as KernelFixtureItem[],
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

vi.mock('@renderer/store/thunk/messageThunk', async () => {
  const { buildAgentSessionTopicId } = await import('@renderer/utils/agentSession')
  const { newMessagesActions: NMA } = await import('@renderer/store/newMessage')
  const { upsertManyBlocks } = await import('@renderer/store/messageBlock')
  const { MessageBlockType: MBT } = await import('@renderer/types/newMessage')
  const mk = (id: string, role: 'user' | 'assistant', blocks: string[], askId?: string): Message =>
    ({
      id,
      role,
      assistantId: 'agent-a',
      topicId: '',
      createdAt: '2026-10-11T00:00:00.000Z',
      status: 'success',
      blocks,
      ...(askId ? { askId } : {})
    }) as Message
  const mkBlock = (id: string, messageId: string, content: string): MessageBlock =>
    ({
      id,
      messageId,
      type: MBT.MAIN_TEXT,
      createdAt: '2026-10-11T00:00:00.000Z',
      status: 'success',
      content
    }) as MessageBlock
  return {
    loadAgentSessionMessagesThunk: (sessionId: string) => async (dispatch: (a: unknown) => unknown) => {
      const topicId = buildAgentSessionTopicId(sessionId)
      mocks.getHistoryCount += 1
      dispatch(NMA.setTopicLoading({ topicId, loading: true }))
      try {
        if (mocks.pullGate) await mocks.pullGate.promise
        if (mocks.pullUnavailable) {
          dispatch(NMA.markHistoryUnavailable({ topicId, reason: 'kernel-unreachable' }))
          return
        }
        const messages = mocks.kernelFixture.map((m) => mk(m.id, m.role, m.blocks, m.askId))
        const blocks = mocks.kernelFixture.flatMap((m) => m.blocks.map((bid) => mkBlock(bid, m.id, m.text)))
        if (blocks.length > 0) dispatch(upsertManyBlocks(blocks))
        dispatch(NMA.messagesReceived({ topicId, messages, source: 'history-snapshot' }))
      } finally {
        dispatch(NMA.setTopicLoading({ topicId, loading: false }))
      }
    },
    loadTopicMessagesThunk: () => async () => {
      mocks.loadTopicCount += 1
    },
    setupChannelStream: () => ({
      assistantMessageId: 'assistant-x',
      pushChunk: () => {},
      complete: () => {},
      error: () => {}
    }),
    addChannelUserMessage: () => {},
    throttledBlockUpdate: vi.fn(),
    cancelThrottledBlockUpdate: vi.fn(),
    cleanupMultipleBlocks: vi.fn()
  }
})

import AgentSessionMessages from '../AgentSessionMessages'
import {
  clearFrameGapSuspectForTest,
  clearInitialSyncForTest,
  exchangeGuard,
  markInitialSynced,
  resetNavDigestForTest
} from '@renderer/services/subagent/sessionFlowIdempotency'

const SESSION_A = 'session-r15e'
const TOPIC_A = `agent-session:${SESSION_A}`

const settle = async () => {
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 30))
  })
}

const deferred = () => {
  let resolve!: () => void
  const promise = new Promise<void>((r) => (resolve = r))
  return { promise, resolve }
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

const mkMsg = (id: string, role: 'user' | 'assistant', blocks: string[], askId?: string): Message =>
  ({
    id,
    role,
    assistantId: 'agent-a',
    topicId: TOPIC_A,
    createdAt: '2026-10-11T10:00:00.000Z',
    status: 'success',
    blocks,
    ...(askId ? { askId } : {})
  }) as Message

const mkBlock = (id: string, messageId: string, content: string): MessageBlock =>
  ({
    id,
    messageId,
    type: MessageBlockType.MAIN_TEXT,
    createdAt: '2026-10-11T10:00:00.000Z',
    status: 'success',
    content
  }) as MessageBlock

const preload = (store: TestStore, messages: Message[], blocks: MessageBlock[]) => {
  for (const b of blocks) store.dispatch(upsertOneBlock(b))
  for (const m of messages) store.dispatch(newMessagesActions.addMessage({ topicId: TOPIC_A, message: m }))
}

const setupTestEnv = () => {
  mocks.getHistoryCount = 0
  mocks.loadTopicCount = 0
  mocks.dirtyBy = { [SESSION_A]: true }
  mocks.pullGate = null
  mocks.pullUnavailable = false
  mocks.kernelFixture = []
  exchangeGuard.clear()
  resetNavDigestForTest()
  clearInitialSyncForTest()
  clearFrameGapSuspectForTest()
  mocks.storeRef.current = makeStore() as never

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
        getGovernanceChildStatus: async () => ({ ok: false })
      }
    },
    configurable: true,
    writable: true
  })
}

const loadingAnchor = (container: HTMLElement) => container.querySelector('[data-subagent-loading="true"]')
const syncingAnchor = (container: HTMLElement) => container.querySelector('[data-subagent-syncing="true"]')

const captureCounterfactualError = (assertWrong: () => void): unknown => {
  try {
    assertWrong()
    return undefined
  } catch (error) {
    return error
  }
}

describe('R15E A1：子会话冷开加载演出（起止条件派生自既有状态 + 冷拉取窗标记）', () => {
  beforeEach(setupTestEnv)

  it('E1【红侧】冷开（无本地子集）⇒ 核对账在飞窗内演现在泊；拉取落位即撤且不残留（恰好一次拉取）', async () => {
    mocks.pullGate = deferred()
    const { container } = render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} readOnly />)
    await waitFor(() => expect(mocks.getHistoryCount, '器械自检：核拉取已发生').toBe(1))
    await settle()

    const anchor = loadingAnchor(container)
    expect(anchor, '器械自检：演出锚命中 > 0（修前红：锚缺席）').not.toBeNull()
    expect(anchor?.getAttribute('role')).toBe('status')
    expect(anchor?.getAttribute('aria-live')).toBe('polite')
    expect(
      container.querySelector('[data-subagent-loading-phrase]')?.getAttribute('data-subagent-loading-phrase'),
      '首条文案 = 正在加载委派代理…'
    ).toBe('正在加载委派代理…')

    // 反事实红锚：在场判据翻转为「断言缺席」必炸（判据非恒真）
    const red = captureCounterfactualError(() => {
      expect(loadingAnchor(container)).toBeNull()
    })
    expect(red, '反事实断言必须抛 AssertionError').toBeInstanceOf(Error)
    console.log('[R15E 红锚] E1 反事实:', red instanceof Error ? red.message : String(red))

    // 拉取落位（空结果）⇒ 演出撤（loading/pending 收敛，无残留）
    act(() => {
      mocks.pullGate!.resolve()
    })
    await settle()
    await waitFor(() => expect(loadingAnchor(container), '拉取落位 ⇒ 演出撤（不得残留）').toBeNull())

    await settle()
    expect(mocks.getHistoryCount, '无界循环护栏：每挂载拉取恰一次').toBe(1)
  })

  it('E2【红侧】在飞窗内首内容可见 ⇒ 演出同帧撤 + 对账条显式接棒；拉取落位 ⇒ 对账条撤', async () => {
    mocks.pullGate = deferred()
    const store = mocks.storeRef.current as unknown as TestStore
    const { container } = render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} readOnly />)
    await waitFor(() => expect(mocks.getHistoryCount).toBe(1))
    await settle()
    expect(loadingAnchor(container), '在飞窗演出在场').not.toBeNull()

    // 首内容可见（live/桩消息落 store）⇒ 演出撤（同帧条件翻转）
    act(() => {
      store.dispatch(upsertOneBlock(mkBlock('stub-b1', 'stub-1', '本地桩内容')))
      store.dispatch(newMessagesActions.addMessage({ topicId: TOPIC_A, message: mkMsg('stub-1', 'user', ['stub-b1']) }))
    })
    await settle()
    expect(loadingAnchor(container), '首内容可见 ⇒ 演出撤（不得残留闪烁）').toBeNull()
    expect(container.querySelector('[data-msg-id="stub-1"]'), '器械自检：首内容已渲染').not.toBeNull()
    expect(syncingAnchor(container), '本地先画 ∧ 核对账在飞 ⇒ 对账条显式（修前红：锚缺席）').not.toBeNull()

    act(() => {
      mocks.pullGate!.resolve()
    })
    await settle()
    await waitFor(() => expect(syncingAnchor(container), '拉取落位 ⇒ 对账条撤').toBeNull())
    expect(loadingAnchor(container), '不得复发演出').toBeNull()
  })

  it('E3【红侧】先画本地：本地子集在核对账在飞窗内持续在场（不因对账被清空/遮挡）', async () => {
    mocks.pullGate = deferred()
    mocks.kernelFixture = [
      { id: 'k-u1', role: 'user', blocks: ['k-b-u1'], text: '核：问题' },
      { id: 'k-a1', role: 'assistant', blocks: ['k-b-a1'], text: '核：回答', askId: 'k-u1' }
    ]
    const store = mocks.storeRef.current as unknown as TestStore
    preload(store, [mkMsg('local-u1', 'user', ['local-b1'])], [mkBlock('local-b1', 'local-u1', '本地已有记录')])

    const { container } = render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} readOnly />)
    await waitFor(() => expect(mocks.getHistoryCount).toBe(1))
    await settle()

    // 先画本地（store 直读）——在飞窗内持续在场
    expect(container.querySelector('[data-msg-id="local-u1"]'), '先画本地：本地子集在飞窗内在场').not.toBeNull()
    expect(loadingAnchor(container), '已有可见内容 ⇒ 演出不挂（避免遮挡本地子集）').toBeNull()
    expect(syncingAnchor(container), '本地先画 ∧ 对账在飞 ⇒ 对账条在场（修前红）').not.toBeNull()

    // 反事实红锚：本地先画判据翻转为「断言缺席」必炸（判据非虚设）
    const red = captureCounterfactualError(() => {
      expect(container.querySelector('[data-msg-id="local-u1"]')).toBeNull()
    })
    expect(red, '反事实断言必须抛 AssertionError').toBeInstanceOf(Error)
    console.log('[R15E 红锚] E3 反事实:', red instanceof Error ? red.message : String(red))

    // 核全量落位（REPLACE）⇒ 对账条撤 + 核内容在场（对账收敛交接）
    act(() => {
      mocks.pullGate!.resolve()
    })
    await settle()
    await waitFor(() => expect(syncingAnchor(container), '核快照落位 ⇒ 对账条撤').toBeNull())
    expect(container.querySelector('[data-msg-id="k-a1"]'), '核内容收敛在场').not.toBeNull()
    expect(mocks.getHistoryCount, '恰好一次拉取（无界循环护栏）').toBe(1)
  })

  it('E4【防过修】warm 开（不脏 + 有缓存 + 已同步）⇒ 零核拉取、零演出、零对账条', async () => {
    mocks.dirtyBy = { [SESSION_A]: false }
    markInitialSynced(SESSION_A)
    const store = mocks.storeRef.current as unknown as TestStore
    preload(store, [mkMsg('local-u1', 'user', ['local-b1'])], [mkBlock('local-b1', 'local-u1', '本地已有记录')])

    const { container } = render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} readOnly />)
    await settle()
    await settle()
    expect(mocks.getHistoryCount, 'warm 路径零核拉取（F19 E4 4.2 语义恒等）').toBe(0)
    expect(loadingAnchor(container), 'warm ⇒ 演出不得出现').toBeNull()
    expect(syncingAnchor(container), 'warm ⇒ 对账条不得出现').toBeNull()
    expect(container.querySelector('[data-msg-id="local-u1"]'), 'warm 内容同帧在场').not.toBeNull()
  })

  it('E5【防过修】主视图冷开 ⇒ 子会话演出锚缺席（主视图保留 R14E 工作态演出语义）', async () => {
    mocks.pullGate = deferred()
    const { container } = render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await waitFor(() => expect(mocks.getHistoryCount).toBe(1))
    await settle()
    expect(loadingAnchor(container), '主视图不得挂子会话加载演出（防过修）').toBeNull()

    // 反事实红锚：缺席判据翻转为「断言在场」必炸（证明判据有区分力）
    const red = captureCounterfactualError(() => {
      expect(loadingAnchor(container)).not.toBeNull()
    })
    expect(red, '反事实断言必须抛 AssertionError').toBeInstanceOf(Error)
    console.log('[R15E 红锚] E5 反事实:', red instanceof Error ? red.message : String(red))
  })

  it('E6【红侧】历史不可用（unavailable）⇒ 演出撤 + 既有 banner 在（E19 语义保持）', async () => {
    mocks.pullUnavailable = true
    mocks.pullGate = deferred()
    const { container } = render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} readOnly />)
    await waitFor(() => expect(mocks.getHistoryCount).toBe(1))
    await settle()
    expect(loadingAnchor(container), '在飞窗演出在场（器械自检）').not.toBeNull()

    act(() => {
      mocks.pullGate!.resolve()
    })
    await settle()
    await waitFor(() => expect(loadingAnchor(container), 'unavailable ⇒ 演出撤（保留 banner 不静默）').toBeNull())
    expect(container.querySelector('[data-testid="history-unavailable-banner"]'), '既有 banner 在场').not.toBeNull()
    expect(syncingAnchor(container), '失败窗不得残留对账条').toBeNull()
  })
})
