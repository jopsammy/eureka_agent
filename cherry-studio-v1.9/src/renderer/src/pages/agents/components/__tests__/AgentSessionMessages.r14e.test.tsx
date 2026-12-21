/**
 * F21 R14 E（案2）——发送→流式空白期「工作态演出」接线红绿锚（AgentSessionMessages 槽位）。
 *
 * 变更档：.trae/documents/20261011_模块8_R14E_工作态演出与运行标识.md
 * 依据：test_reports/f21/r14/l4/DESIGN_DETAIL.md §1.5（条件 + 判据）。
 *
 * 红先证：① 修前红跑（无指示器 ⇒ pending 有锚断言失败，red_prefix 留痕）；
 * ② 案内嵌反事实红锚（缺席判据翻转为在场断言 ⇒ AssertionError）。
 * 器械自检：先证观测动作发生（store 内 pending 消息 + 置底槽锚点查询）。
 *
 * harness 与 AgentSessionMessages.f19e5.test.tsx 同法（真 newMessage/messageBlock reducer
 * + 真分组 + 受控 useTopicMessages 夹具；mock window.api / messageThunk）。
 */
import { act, render } from '@testing-library/react'
import type { PropsWithChildren } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { configureStore } from '@reduxjs/toolkit'
import newMessagesReducer, { newMessagesActions } from '@renderer/store/newMessage'
import { messageBlocksSlice, upsertOneBlock } from '@renderer/store/messageBlock'
import type { Message, MessageBlock } from '@renderer/types/newMessage'
import { MessageBlockType } from '@renderer/types/newMessage'

const mocks = vi.hoisted(() => ({
  getHistoryCount: 0,
  loadTopicCount: 0,
  dirtyBy: {} as Record<string, boolean>,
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

vi.mock('@renderer/store/thunk/messageThunk', () => ({
  loadAgentSessionMessagesThunk: (sessionId: string) => async () => {
    void sessionId
    mocks.getHistoryCount += 1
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
}))

import AgentSessionMessages from '../AgentSessionMessages'
import { clearInitialSyncForTest, exchangeGuard, resetNavDigestForTest } from '@renderer/services/subagent/sessionFlowIdempotency'

const SESSION_A = 'session-r14e'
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

const mkMsg = (
  id: string,
  role: 'user' | 'assistant',
  blocks: string[],
  status: string = 'success',
  askId?: string
): Message =>
  ({
    id,
    role,
    assistantId: 'agent-a',
    topicId: TOPIC_A,
    createdAt: `2026-10-11T10:00:0${blocks.length}.000Z`,
    status,
    blocks,
    ...(askId ? { askId } : {})
  }) as Message

const mkBlock = (id: string, messageId: string, type: MessageBlockType, content?: string): MessageBlock =>
  ({
    id,
    messageId,
    type,
    createdAt: '2026-10-11T10:00:00.000Z',
    status: 'success',
    ...(type === MessageBlockType.MAIN_TEXT || type === MessageBlockType.THINKING ? { content } : {})
  }) as MessageBlock

const preload = (store: TestStore, messages: Message[], blocks: MessageBlock[]) => {
  for (const b of blocks) store.dispatch(upsertOneBlock(b))
  for (const m of messages) store.dispatch(newMessagesActions.addMessage({ topicId: TOPIC_A, message: m }))
}

const setupTestEnv = () => {
  mocks.getHistoryCount = 0
  mocks.loadTopicCount = 0
  mocks.dirtyBy = { [SESSION_A]: false }
  exchangeGuard.clear()
  resetNavDigestForTest()
  clearInitialSyncForTest()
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

describe('R14E 案2 工作态演出（空白期锚：起止条件全部经唯一状态机）', () => {
  beforeEach(setupTestEnv)

  it('W1【settled 无锚】常规完成回合（user + 可见 assistant）⇒ 锚缺席（反事实红锚）', async () => {
    const store = mocks.storeRef.current as unknown as TestStore
    preload(
      store,
      [mkMsg('u1', 'user', ['blk-u1']), mkMsg('a1', 'assistant', ['blk-t1'], 'success', 'u1')],
      [mkBlock('blk-u1', 'u1', MessageBlockType.MAIN_TEXT, '问题'), mkBlock('blk-t1', 'a1', MessageBlockType.MAIN_TEXT, '回答')]
    )
    const { container } = render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await settle()

    expect(container.querySelector('[data-msg-id="a1"]'), '器械自检：可见回合已渲染').not.toBeNull()
    expect(anchor(container), 'settled 回合不得出现工作态演出').toBeNull()

    // 反事实红锚：缺席态翻转为「断言在场」必须炸（非恒真）
    const red = captureCounterfactualError(() => {
      expect(anchor(container)).not.toBeNull()
    })
    expect(red, '反事实断言必须抛 AssertionError').toBeInstanceOf(Error)
    console.log('[R14E 红锚] W1 反事实:', red instanceof Error ? red.message : String(red))
  })

  it('W2【pending 有锚 + 首帧撤】assistant PENDING 无可见块 ⇒ 锚在场；首可见块落盘 ⇒ 锚消失', async () => {
    const store = mocks.storeRef.current as unknown as TestStore
    preload(
      store,
      [mkMsg('u1', 'user', ['blk-u1']), mkMsg('a1', 'assistant', ['blk-unknown-1', 'blk-t1'], 'pending', 'u1')],
      [
        mkBlock('blk-u1', 'u1', MessageBlockType.MAIN_TEXT, '问题'),
        mkBlock('blk-unknown-1', 'a1', MessageBlockType.UNKNOWN),
        // 空 MAIN_TEXT = 尚不可见（首内容帧未到）
        mkBlock('blk-t1', 'a1', MessageBlockType.MAIN_TEXT, '')
      ]
    )
    const { container } = render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await settle()

    expect(anchor(container), 'pending 空泡窗 ⇒ 锚在场（器械自检：命中 >0）').not.toBeNull()
    expect(
      container.querySelector('[data-agent-working-phrase]')?.getAttribute('data-agent-working-phrase'),
      '文案锚在场（机判可读）'
    ).toBeTruthy()

    // 首内容帧落盘（同一块 content 由空转非空）⇒ 演出即撤
    act(() => {
      store.dispatch(upsertOneBlock(mkBlock('blk-t1', 'a1', MessageBlockType.MAIN_TEXT, '首帧内容')))
    })
    await settle()

    expect(container.querySelector('[data-msg-id="a1"]'), '器械自检：首可见后消息上屏').not.toBeNull()
    expect(anchor(container), '首可见帧 ⇒ 锚消失').toBeNull()

    // 反事实红锚：撤销后断言「锚仍在场」必须炸
    const red = captureCounterfactualError(() => {
      expect(anchor(container)).not.toBeNull()
    })
    expect(red).toBeInstanceOf(Error)
    console.log('[R14E 红锚] W2 反事实:', red instanceof Error ? red.message : String(red))
  })

  it('W2b【历史回合 + 新 pending】最新 assistant 活跃且无可见块 ⇒ 锚在场（防取错端回归）', async () => {
    const store = mocks.storeRef.current as unknown as TestStore
    preload(
      store,
      [
        mkMsg('u1', 'user', ['blk-u1']),
        mkMsg('a1', 'assistant', ['blk-t1'], 'success', 'u1'),
        mkMsg('u2', 'user', ['blk-u2']),
        mkMsg('a2', 'assistant', ['blk-unknown-2'], 'pending', 'u2')
      ],
      [
        mkBlock('blk-u1', 'u1', MessageBlockType.MAIN_TEXT, '前一问'),
        mkBlock('blk-t1', 'a1', MessageBlockType.MAIN_TEXT, '前一答'),
        mkBlock('blk-u2', 'u2', MessageBlockType.MAIN_TEXT, '新问'),
        mkBlock('blk-unknown-2', 'a2', MessageBlockType.UNKNOWN)
      ]
    )
    act(() => {
      store.dispatch(newMessagesActions.setTopicLoading({ topicId: TOPIC_A, loading: true }))
    })
    const { container } = render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await settle()

    expect(container.querySelector('[data-msg-id="a1"]'), '器械自检：历史回合在场').not.toBeNull()
    expect(anchor(container), '最新 pending ⇒ 锚在场').not.toBeNull()
  })

  it('W4【error 撤】assistant ERROR（无可见块）⇒ 锚缺席（离开活跃态即隐）', async () => {
    const store = mocks.storeRef.current as unknown as TestStore
    preload(
      store,
      [mkMsg('u1', 'user', ['blk-u1']), mkMsg('a1', 'assistant', ['blk-unknown-1'], 'error', 'u1')],
      [mkBlock('blk-u1', 'u1', MessageBlockType.MAIN_TEXT, '问题'), mkBlock('blk-unknown-1', 'a1', MessageBlockType.UNKNOWN)]
    )
    const { container } = render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await settle()

    expect(anchor(container), 'error 态不得驻留演出').toBeNull()
  })

  it('W5【user + loading】用户气泡入库、assistant 未物化 ⇒ 锚在场；loading 落 ⇒ 撤', async () => {
    const store = mocks.storeRef.current as unknown as TestStore
    preload(store, [mkMsg('u1', 'user', ['blk-u1'])], [mkBlock('blk-u1', 'u1', MessageBlockType.MAIN_TEXT, '问题')])
    act(() => {
      store.dispatch(newMessagesActions.setTopicLoading({ topicId: TOPIC_A, loading: true }))
    })
    const { container } = render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await settle()

    expect(anchor(container), '发送后空白窗 ⇒ 锚在场').not.toBeNull()

    act(() => {
      store.dispatch(newMessagesActions.setTopicLoading({ topicId: TOPIC_A, loading: false }))
    })
    await settle()
    expect(anchor(container), 'loading 落 ⇒ 锚撤（不永动）').toBeNull()
  })

  it('W6【防过演】内容可见 + loading 残留 true ⇒ 锚不得出现', async () => {
    const store = mocks.storeRef.current as unknown as TestStore
    preload(
      store,
      [mkMsg('u1', 'user', ['blk-u1']), mkMsg('a1', 'assistant', ['blk-t1'], 'streaming', 'u1')],
      [mkBlock('blk-u1', 'u1', MessageBlockType.MAIN_TEXT, '问题'), mkBlock('blk-t1', 'a1', MessageBlockType.MAIN_TEXT, '流式内容在场')]
    )
    act(() => {
      store.dispatch(newMessagesActions.setTopicLoading({ topicId: TOPIC_A, loading: true }))
    })
    const { container } = render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await settle()

    expect(container.querySelector('[data-msg-id="a1"]'), '器械自检：可见内容在场').not.toBeNull()
    expect(anchor(container), '内容可见期不得叠加演出（即便 loading 残留）').toBeNull()
  })

  it('W7【回合进行中近空思考计可见】活跃 assistant + SUCCESS 近空 THINKING ⇒ 不滤除、锚缺席（思考→正文绿灯闪现）', async () => {
    // 思考链尾部乱序修复：short reasoning finalize 瞬间（近空、状态 SUCCESS）若不计可见，
    // 整条活跃 assistant 消息被滤除、工作灯挂载 ⇒ 「思考→正文之间绿灯闪现」。
    // 修复后回合进行中（isActiveMessageStatus）的近空 SUCCESS 思考块仍计可见。
    const store = mocks.storeRef.current as unknown as TestStore
    preload(
      store,
      [mkMsg('u1', 'user', ['blk-u1']), mkMsg('a1', 'assistant', ['blk-th-1'], 'processing', 'u1')],
      [
        mkBlock('blk-u1', 'u1', MessageBlockType.MAIN_TEXT, '问题'),
        // 近空（< 200）已完成思考块：非流式态，但回合仍在进行中
        mkBlock('blk-th-1', 'a1', MessageBlockType.THINKING, '短思考')
      ]
    )
    const { container } = render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await settle()

    // 器械自检：回合消息未因近空思考被滤除（修复前整条被滤除、无 data-msg-id）
    expect(container.querySelector('[data-msg-id="a1"]'), '器械自检：活跃回合消息应上屏').not.toBeNull()
    expect(anchor(container), '回合进行中近空思考计可见 ⇒ 不得挂工作灯（绿灯闪现）').toBeNull()

    // 反事实红锚：缺席态翻转为「断言在场」必须炸
    const red = captureCounterfactualError(() => {
      expect(anchor(container)).not.toBeNull()
    })
    expect(red).toBeInstanceOf(Error)
    console.log('[R14E 红锚] W7 反事实:', red instanceof Error ? red.message : String(red))
  })
})
