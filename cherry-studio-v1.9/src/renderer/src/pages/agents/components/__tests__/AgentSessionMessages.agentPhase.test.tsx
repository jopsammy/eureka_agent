/**
 * C3（2026-12-09）agents AgentSessionMessages 运行相位红绿锚。
 *
 * 变更档：.trae/documents/20261209_模块i_工具调用生成进度与运行态一致性.md §二 C3。
 *
 * 契约：
 *   - 收到 `eureka-agent-phase` chunk（文本已可见场景）⇒ 消息流底部渲染真实运行条
 *     （机判锚 `data-agent-phase`），且 **不得物化 assistant / 不改文本**；
 *   - 任意 text 帧 / terminal 帧到达 ⇒ 相位清除、运行条消失。
 *
 * harness 与 AgentSessionMessages.d4fastswitch 同法（真 reducer + storeRef 桥 +
 * window.api 直挂 + 捕获 onChunk 回调驱动事件）。
 *
 * 红先证：修前 onChunk 不拦截 phase chunk ⇒ 无 data-agent-phase ⇒ 首案红。
 */
import { act, render, waitFor } from '@testing-library/react'
import type { PropsWithChildren } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { configureStore } from '@reduxjs/toolkit'
import newMessagesReducer, { newMessagesActions } from '@renderer/store/newMessage'
import { messageBlocksSlice, upsertOneBlock } from '@renderer/store/messageBlock'
import type { Message, MessageBlock } from '@renderer/types/newMessage'
import { MessageBlockType } from '@renderer/types/newMessage'

const mocks = vi.hoisted(() => ({
  onChunk: null as null | ((event: any) => void),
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
vi.mock('antd', () => ({ Spin: () => null }))
vi.mock('lucide-react', () => ({ ChevronDown: () => null, ChevronRight: () => null, ShieldCheck: () => null }))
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
  return {
    loadAgentSessionMessagesThunk:
      (sessionId: string) => async (dispatch: (a: unknown) => unknown) => {
        const topicId = buildAgentSessionTopicId(sessionId)
        void NMA
        void dispatch
        void topicId
      },
    setupChannelStream: () => ({
      assistantMessageId: 'assistant-x',
      pushChunk: () => {},
      complete: () => {},
      error: () => {}
    }),
    addChannelUserMessage: () => {},
    loadTopicMessagesThunk: () => async () => {},
    throttledBlockUpdate: vi.fn(),
    cancelThrottledBlockUpdate: vi.fn(),
    cleanupMultipleBlocks: vi.fn()
  }
})

import AgentSessionMessages from '../AgentSessionMessages'
import { clearInitialSyncForTest, exchangeGuard, resetNavDigestForTest } from '@renderer/services/subagent/sessionFlowIdempotency'
import { __resetAgentRuntimePhaseForTests } from '@renderer/services/subagent/agentRuntimePhase'

const SESSION = 'session-c3-phase'
const TOPIC = `agent-session:${SESSION}`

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
    createdAt: '2026-12-09T10:00:00.000Z',
    status: 'success',
    ...(type === MessageBlockType.MAIN_TEXT ? { content } : {})
  }) as MessageBlock

/** 预载「文本已可见」在飞态：user + assistant(processing, 已有可见正文)。 */
const preloadVisibleInFlight = (store: TestStore) => {
  store.dispatch(upsertOneBlock(mkBlock('blk-u1', 'u1', MessageBlockType.MAIN_TEXT, '进行中的问题')))
  store.dispatch(upsertOneBlock(mkBlock('blk-a1-text', 'a1', MessageBlockType.MAIN_TEXT, '已经开始输出的可见正文')))
  store.dispatch(
    newMessagesActions.addMessage({
      topicId: TOPIC,
      message: {
        id: 'u1',
        role: 'user',
        assistantId: 'agent-a',
        topicId: TOPIC,
        createdAt: '2026-12-09T10:00:01.000Z',
        status: 'success',
        blocks: ['blk-u1']
      } as Message
    })
  )
  store.dispatch(
    newMessagesActions.addMessage({
      topicId: TOPIC,
      message: {
        id: 'a1',
        role: 'assistant',
        assistantId: 'agent-a',
        topicId: TOPIC,
        createdAt: '2026-12-09T10:00:02.000Z',
        status: 'processing',
        blocks: ['blk-a1-text'],
        askId: 'u1'
      } as Message
    })
  )
  store.dispatch(newMessagesActions.setTopicLoading({ topicId: TOPIC, loading: true }))
}

const setupTestEnv = () => {
  mocks.onChunk = null
  exchangeGuard.clear()
  resetNavDigestForTest()
  clearInitialSyncForTest()
  __resetAgentRuntimePhaseForTests()
  mocks.storeRef.current = makeStore() as never

  Object.defineProperty(window, 'api', {
    value: {
      ...(window as { api?: object }).api,
      agentSessionStream: {
        subscribe: async (sessionId: string) => ({ success: true, sessionId }),
        unsubscribe: async () => ({ success: true }),
        onChunk: (cb: (event: any) => void) => {
          mocks.onChunk = cb
          return () => {
            mocks.onChunk = null
          }
        },
        // dirty=false ⇒ 挂载不拉快照覆盖夹具（保持「文本已可见」态）
        isSessionDirty: async () => ({ dirty: false }),
        clearSessionDirty: async () => ({ success: true }),
        getKernelRunningState: async (sessionId: string) => ({ running: false, sessionId, source: 'kernel-status' })
      }
    },
    configurable: true,
    writable: true
  })
}

const waitForOnChunk = async () => {
  await waitFor(() => expect(mocks.onChunk, 'onChunk 已注册').not.toBeNull(), { timeout: 4000, interval: 50 })
}

const drive = (event: any) => {
  act(() => {
    mocks.onChunk?.(event)
  })
}

const phaseAnchor = (container: HTMLElement) => container.querySelector('[data-agent-phase="tool_call"]')

describe('C3 AgentSessionMessages 运行相位（agents 路径）', () => {
  beforeEach(setupTestEnv)

  it('文本已可见时收到 phase chunk ⇒ 底部渲染运行条；text 帧到达后消失', async () => {
    const store = mocks.storeRef.current as unknown as TestStore
    preloadVisibleInFlight(store)

    const { container } = render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION} />)
    await waitForOnChunk()
    await settle()

    // 文本已可见（器械自检：消息面活着）
    expect(container.querySelectorAll('[data-msg-id]').length, '器械自检：消息面在场').toBeGreaterThan(0)
    expect(phaseAnchor(container), '初始无相位 ⇒ 无运行条').toBeNull()

    drive({
      type: 'chunk',
      sessionId: SESSION,
      chunk: { type: 'eureka-agent-phase', phase: 'tool_call', tools: ['write'], atMs: Date.now() - 2000 }
    })
    await settle()
    expect(phaseAnchor(container), 'phase chunk ⇒ 运行条渲染').not.toBeNull()
    const text = container.querySelector('[data-agent-working-phase]')?.getAttribute('data-agent-working-phase') ?? ''
    expect(text).toContain('模型正在生成工具调用')
    expect(text).toContain('write')

    drive({ type: 'chunk', sessionId: SESSION, chunk: { type: 'text-delta', text: '继续输出', textDelta: '继续输出' } })
    await settle()
    expect(phaseAnchor(container), 'text 帧 ⇒ 运行条消失').toBeNull()
  })

  it('terminal（complete）后运行条消失', async () => {
    const store = mocks.storeRef.current as unknown as TestStore
    preloadVisibleInFlight(store)

    const { container } = render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION} />)
    await waitForOnChunk()
    await settle()

    drive({
      type: 'chunk',
      sessionId: SESSION,
      chunk: { type: 'eureka-agent-phase', phase: 'tool_call', tools: ['write'], atMs: Date.now() }
    })
    await settle()
    expect(phaseAnchor(container), 'phase chunk ⇒ 运行条渲染').not.toBeNull()

    drive({ type: 'complete', sessionId: SESSION })
    await settle()
    expect(phaseAnchor(container), 'terminal ⇒ 运行条消失').toBeNull()
  })
})
