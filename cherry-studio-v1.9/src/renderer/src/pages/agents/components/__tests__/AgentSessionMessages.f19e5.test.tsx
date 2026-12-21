/**
 * F19 E5 / SubTask 5.2 + 5.3：核自主回合编排 + 空泡抑制消息级升级。
 *
 * 变更档：.trae/documents/20261005_模块0_F19E5空白会话消除.md。
 * 依据：spec §四 E5.2 V5.2（消息级抑制、不误伤）/ E5.3 R2（误伤回归）；
 *   E5.1 根因环②（核自主回合无 user 先行 ⇒ 各开新流产空 assistant）。
 *
 * 红先证（I8）：
 *   - 5.3 红：修前组级抑制把 UNKNOWN 占位块计为可见 ⇒ UNKNOWN-only 空泡照常渲染。
 *   - 5.2 红（行为锁）：核自主空回合（start 帧 + complete、无内容）零消息。
 * R17 R2b（2026-10-12）：R2C 重基线至 R13D 渲染层回合合并语义（同回合碎片合体 · 锚=首片段；
 *   变更档 .trae/documents/20261011_模块8_R17_f19e5与f18a5修复.md）。红因 = R13D 语义变更
 *   （R15F 消融钉死非缺陷）；重基线保留全部原关注点 + 增「合并体载内容」断言，非放宽。
 *
 * 测试层位：渲染层组件 + 真 newMessage/messageBlock reducer + 真分组函数
 *   （@renderer/utils/messageUtils/filters.getGroupedMessages 纯函数委托）+ 真模块级
 *   guard；mock window.api / messageThunk（e4 样板）。
 *   ⚠️ messageThunk 替身按**新契约**（首内容帧物化）仿真——真实契约由
 *   setupChannelStream.f19e5.test.ts（真管线）钉定；本组件层仅锁编排
 *   （守卫复位 → 恰开一流 → 帧路由），非行为主证。
 * mock 纪律：@renderer/ alias 形式、导出面完整、无 importOriginal（AGENTS.md §4.8）。
 */
import { act, render, waitFor } from '@testing-library/react'
import type { PropsWithChildren } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { configureStore } from '@reduxjs/toolkit'
import newMessagesReducer from '@renderer/store/newMessage'
import type { Message, MessageBlock } from '@renderer/types/newMessage'
import { MessageBlockType } from '@renderer/types/newMessage'

const mocks = vi.hoisted(() => ({
  getHistoryCount: 0,
  loadTopicCount: 0,
  dirtyBy: {} as Record<string, boolean>,
  chunkListener: null as ((event: unknown) => void) | null,
  streamCreations: 0,
  pushedChunks: [] as unknown[][],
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
// 导出面完整性（§4.8 行为差异 1）：真实链 store/messageBlock 值引用 WEB_SEARCH_SOURCE，
// mock 必须提供该命名导出（本套件不触 citation 通路，值面最小桩即可）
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
    // 真 store 投影：按 topic 序返回消息。⚠️ 引用稳定性是硬约束——组件
    // useEffect([messages]) 以 Object.is 比较，每次渲染新建数组 = 无限重渲染循环
    //（探针实测挂起根因）。useSyncExternalStore 订阅真 store + useMemo 锚定 state。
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
// 消息可见性观测面：mock MessageGroup 暴露 data-msg-id（空泡抑制判据的 DOM 锚点）
// + data-msg-blocks（R17 R2b：R13D 合并语义下「内容块入合并体」的观测面，r13d 档 data-blockids 同法）
vi.mock('@renderer/pages/home/Messages/MessageGroup', () => ({
  default: ({ messages }: { messages: Array<Message & { index: number }> }) => (
    <div data-group>
      {messages.map((m) => (
        <div key={m.id} data-msg-id={m.id} data-msg-blocks={(m.blocks ?? []).join(',')} />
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
// 分组整形（fixture 塑形，非被测面）：键公式与 filters.getGroupedMessages
// （utils/messageUtils/filters.ts:95：assistant+askId / role+id）逐字一致——被测面是
// 组件内 groupedMessages 管线（组内逆序 + 可见性过滤），保持全真实。不 import 真_filters
// 的原因：其模块链（→'@renderer/store' 工厂→动态 import react）在 browser mocker
// 工厂解析期死锁（e5_red_component.log 超时实measured）。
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
vi.mock('react-infinite-scroll-component', () => ({ default: ({ children }: PropsWithChildren) => <>{children}</> }))

// 真 newMessage + messageBlock reducer（5.3 需要真块实体投影）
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

// messageThunk 替身（e4 样板 + 新契约仿真：首内容帧物化——真契约由 thunk 套件钉定）
vi.mock('@renderer/store/thunk/messageThunk', async () => {
  const { newMessagesActions: NMA } = await import('@renderer/store/newMessage')
  const mk = (id: string) =>
    ({
      id,
      role: 'assistant',
      assistantId: 'agent-a',
      topicId: '',
      createdAt: new Date().toISOString(),
      status: 'success',
      blocks: []
    }) as unknown as Message
  return {
    loadAgentSessionMessagesThunk:
      (sessionId: string) => async (dispatch: (a: unknown) => unknown) => {
        void dispatch
        mocks.getHistoryCount += 1
        void sessionId
      },
    loadTopicMessagesThunk: () => async () => {
      mocks.loadTopicCount += 1
    },
    setupChannelStream: (dispatch: (a: unknown) => unknown, _gs: unknown, topicId: string) => {
      mocks.streamCreations += 1
      const msg = mk(`assistant-${mocks.streamCreations}`)
      let materialized = false
      const pushed: unknown[] = []
      mocks.pushedChunks.push(pushed)
      const isContentBearing = (chunk: unknown): boolean => {
        const c = chunk as { type?: string; rawValue?: { type?: string }; text?: string }
        switch (c?.type) {
          case 'text-delta':
          case 'reasoning-delta':
            return typeof c.text === 'string' ? c.text.length > 0 : true
          case 'tool-call':
          case 'tool-error':
          case 'tool-result':
          case 'error':
            return true
          case 'raw':
            return c?.rawValue?.type === 'subagent-start'
          default:
            return false
        }
      }
      return {
        assistantMessageId: msg.id,
        pushChunk: (chunk: unknown) => {
          pushed.push(chunk)
          if (!materialized && isContentBearing(chunk)) {
            materialized = true
            dispatch(NMA.addMessage({ topicId, message: msg }))
          }
        },
        complete: () => {},
        error: () => {}
      }
    },
    addChannelUserMessage: () => {},
    throttledBlockUpdate: vi.fn(),
    cancelThrottledBlockUpdate: vi.fn(),
    cleanupMultipleBlocks: vi.fn()
  }
})

import AgentSessionMessages from '../AgentSessionMessages'
import { clearInitialSyncForTest, exchangeGuard, resetNavDigestForTest } from '@renderer/services/subagent/sessionFlowIdempotency'
import { newMessagesActions } from '@renderer/store/newMessage'
import { upsertOneBlock } from '@renderer/store/messageBlock'
import { messageBlocksSlice } from '@renderer/store/messageBlock'

const SESSION_A = 'session-f19e5'
const TOPIC_A = `agent-session:${SESSION_A}`

const settle = async () => {
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 30))
  })
}

// 局部 store（messages + messageBlocks 两 slice——5.3 需要真块实体投影）；
// 结构性不满足完整 RootState，经 unknown 收窄（thunk 套件同口径）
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
    createdAt: `2026-10-05T10:00:0${blocks.length}.000Z`,
    status: 'success',
    blocks,
    ...(askId ? { askId } : {})
  }) as Message

const mkBlock = (id: string, messageId: string, type: MessageBlockType, content?: string): MessageBlock =>
  ({
    id,
    messageId,
    type,
    createdAt: '2026-10-05T10:00:00.000Z',
    status: 'success',
    ...(type === MessageBlockType.MAIN_TEXT ? { content } : {})
  }) as MessageBlock

const preload = (store: TestStore, messages: Message[], blocks: MessageBlock[]) => {
  for (const b of blocks) store.dispatch(upsertOneBlock(b))
  for (const m of messages) store.dispatch(newMessagesActions.addMessage({ topicId: TOPIC_A, message: m }))
}

const setupTestEnv = () => {
  mocks.getHistoryCount = 0
  mocks.loadTopicCount = 0
  mocks.dirtyBy = { [SESSION_A]: false }
  mocks.chunkListener = null
  mocks.streamCreations = 0
  mocks.pushedChunks = []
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
        onChunk: (listener: (event: unknown) => void) => {
          mocks.chunkListener = listener
          return () => {}
        },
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

const renderedMsgIds = (container: HTMLElement): string[] =>
  Array.from(container.querySelectorAll('[data-msg-id]')).map((el) => el.getAttribute('data-msg-id') as string)

describe('F19 E5 / 5.3 空泡抑制消息级（V5.2 + R2 误伤回归）', () => {
  beforeEach(setupTestEnv)

  it('R2A【红→绿】UNKNOWN 占位块-only 的 assistant ⇒ 不渲染（修前组级抑制计 UNKNOWN 为可见 ⇒ 红）', async () => {
    const store = mocks.storeRef.current as unknown as TestStore
    preload(
      store,
      [mkMsg('a-empty', 'assistant', ['blk-unknown-1'])],
      [mkBlock('blk-unknown-1', 'a-empty', MessageBlockType.UNKNOWN)]
    )
    const { container } = render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await settle()

    expect(renderedMsgIds(container), 'UNKNOWN-only 空泡不得渲染（消息级抑制）').not.toContain('a-empty')
  })

  it('R2B【误伤回归】合法短消息（MAIN_TEXT "ok"）⇒ 必须渲染（不得隐藏）', async () => {
    const store = mocks.storeRef.current as unknown as TestStore
    preload(
      store,
      [mkMsg('a-ok', 'assistant', ['blk-text-ok'])],
      [mkBlock('blk-text-ok', 'a-ok', MessageBlockType.MAIN_TEXT, 'ok')]
    )
    const { container } = render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await settle()

    expect(renderedMsgIds(container), '合法短消息不得被消息级抑制误伤').toContain('a-ok')
  })

  it('R2C【消息级·R13D 合并语义】同回合 [空 assistant + 有内容 assistant] 碎片 ⇒ 合并为单一气泡（锚=首片段）+ 内容块不丢 + user 恒渲染', async () => {
    const store = mocks.storeRef.current as unknown as TestStore
    preload(
      store,
      [
        mkMsg('u1', 'user', ['blk-u1']),
        mkMsg('a-empty', 'assistant', ['blk-unknown-1'], 'u1'),
        mkMsg('a-content', 'assistant', ['blk-text-1'], 'u1')
      ],
      [
        mkBlock('blk-u1', 'u1', MessageBlockType.MAIN_TEXT, '问题'),
        mkBlock('blk-unknown-1', 'a-empty', MessageBlockType.UNKNOWN),
        mkBlock('blk-text-1', 'a-content', MessageBlockType.MAIN_TEXT, '回答')
      ]
    )
    const { container } = render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await settle()

    const shown = renderedMsgIds(container)
    expect(shown, 'user 恒渲染').toContain('u1')
    // R13D（2026-10-11 变更档）：渲染层回合合并——同回合相邻 assistant 碎片合为单一显示消息，
    // 锚 = 片段序列首条（id/createdAt；核 round_<首条 record> 同口径）。其在场即蕴含合并体
    // 通过可见性过滤（UNKNOWN-only 仍会被消息级抑制）。
    expect(shown, '合并锚（首片段）渲染').toContain('a-empty')
    expect(shown, '次片段不再独立成泡（合并非重复渲染）').not.toContain('a-content')
    expect(shown, '【防重复/多余泡】本回合恰 1 条 assistant + 1 条 user').toHaveLength(2)
    // 内容不丢（增强断言）：合并体须载入内容块——原「UNKNOWN-only 空泡不得渲染」关注点
    // 在合并语义下的直接置换（空泡被并入承载内容的合并体，不再产生额外气泡）。
    const merged = container.querySelector('[data-msg-id="a-empty"]')
    expect(merged?.getAttribute('data-msg-blocks'), '合并体载入内容块（空泡抑制不损内容）').toContain('blk-text-1')
  })

  it('R2D【空 MAIN_TEXT 回归】MAIN_TEXT 空串内容 ⇒ 不算可见（落盘滞后空对话栏）', async () => {
    const store = mocks.storeRef.current as unknown as TestStore
    preload(
      store,
      [mkMsg('a-blank', 'assistant', ['blk-text-blank'])],
      [mkBlock('blk-text-blank', 'a-blank', MessageBlockType.MAIN_TEXT, '   ')]
    )
    const { container } = render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await settle()

    expect(renderedMsgIds(container), '空白文本不算可见内容').not.toContain('a-blank')
  })
})

describe('F19 E5 / 5.2 核自主回合编排（无 user 先行：不开空 assistant）', () => {
  beforeEach(setupTestEnv)

  it('E2-A 自主回合有内容：恰开一流 + 内容帧路由 + 物化恰一条 assistant', async () => {
    render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await waitFor(() => expect(mocks.chunkListener).toBeTruthy())
    await settle()

    act(() => {
      // 核自主回合：无 user-message 总线事件先行（治理回传/推送续跑形态）
      mocks.chunkListener!({ type: 'chunk', sessionId: SESSION_A, chunk: { type: 'text-start' } })
      mocks.chunkListener!({ type: 'chunk', sessionId: SESSION_A, chunk: { type: 'text-delta', text: '自主内容', textDelta: '自主内容' } as never })
      mocks.chunkListener!({ type: 'complete', sessionId: SESSION_A })
    })
    await settle()

    expect(mocks.streamCreations, '一个自主回合一条流').toBe(1)
    expect(mocks.pushedChunks[0]?.length, '内容帧须路由至流').toBeGreaterThanOrEqual(2)
    const state = mocks.storeRef.current.getState() as { messages: { entities: Record<string, Message> } }
    const assistants = Object.values(state.messages.entities).filter((m) => m.role === 'assistant')
    expect(assistants, '有内容自主回合物化恰一条 assistant').toHaveLength(1)
  })

  it('E2-B【红侧行为锁】自主空回合（仅 start 帧 + complete）⇒ 零 assistant 消息', async () => {
    render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await waitFor(() => expect(mocks.chunkListener).toBeTruthy())
    await settle()

    act(() => {
      mocks.chunkListener!({ type: 'chunk', sessionId: SESSION_A, chunk: { type: 'text-start' } })
      mocks.chunkListener!({ type: 'complete', sessionId: SESSION_A })
    })
    await settle()

    expect(mocks.streamCreations).toBe(1) // 开流本身合法（守卫复位语义保留）
    const state = mocks.storeRef.current.getState() as { messages: { entities: Record<string, Message> } }
    const assistants = Object.values(state.messages.entities).filter((m) => m.role === 'assistant')
    expect(assistants, '零内容自主回合不得产生空 assistant').toHaveLength(0)
  })

  it('E2-C 连续自主回合：每回合一流、互不吞并', async () => {
    render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await waitFor(() => expect(mocks.chunkListener).toBeTruthy())
    await settle()

    act(() => {
      mocks.chunkListener!({ type: 'chunk', sessionId: SESSION_A, chunk: { type: 'text-start' } })
      mocks.chunkListener!({ type: 'chunk', sessionId: SESSION_A, chunk: { type: 'text-delta', text: '一', textDelta: '一' } as never })
      mocks.chunkListener!({ type: 'complete', sessionId: SESSION_A })
    })
    await settle()
    act(() => {
      mocks.chunkListener!({ type: 'chunk', sessionId: SESSION_A, chunk: { type: 'text-start' } })
      mocks.chunkListener!({ type: 'chunk', sessionId: SESSION_A, chunk: { type: 'text-delta', text: '二', textDelta: '二' } as never })
      mocks.chunkListener!({ type: 'complete', sessionId: SESSION_A })
    })
    await settle()

    expect(mocks.streamCreations, '两个自主回合两条流').toBe(2)
    const state = mocks.storeRef.current.getState() as { messages: { entities: Record<string, Message> } }
    const assistants = Object.values(state.messages.entities).filter((m) => m.role === 'assistant')
    expect(assistants).toHaveLength(2)
  })
})

/**
 * R9（G-T2b r4 P1，2026-10-27）：ghost-only raw 帧早退。
 *
 * 缺陷：`subagent-intent` / `subagent-intent-cancelled` 只服务集群树 overlay
 * （`useClusterIntentBridge` 直接旁听），渲染层消息管线没有块消费者。修前它们
 * 穿过 `mayConsumeChunk` → `getOrCreateStream()`：每回合凭空开一条流，回合收敛
 * 时物化空 UNKNOWN 块/哨兵（消息级抑制只挡渲染，挡不住落库/额外 assistant）。
 *
 * 修后位序：U6 / terminal 特判之后（二者必须先消费），`mayConsumeChunk` 之前
 * （ghost-only 帧不参与 exchange 守卫复位）；`subagent-start` **不早退**——它是
 * 委派块（SUBAGENT）的真实内容帧，F3 语义必须保留。
 */
describe('R9 P1 · ghost-only raw 帧早退（不进 BlockManager）', () => {
  beforeEach(setupTestEnv)

  const intentChunk = {
    type: 'raw',
    rawValue: {
      type: 'subagent-intent',
      childKernelSessionId: 'ses_child_r9',
      parentKernelSessionId: 'ses_parent_r9',
      parentSessionId: SESSION_A,
      ref: '',
      intentKey: 'ses_parent_r9:ses_child_r9',
      task: 't',
      subagent: { name: 'eureka', kind: 'task' },
      atMs: 1_793_100_000_000,
      source: 'main-subagent-start',
      restored: 'unknown'
    }
  }
  const cancelChunk = {
    type: 'raw',
    rawValue: {
      type: 'subagent-intent-cancelled',
      childKernelSessionId: 'ses_child_r9',
      intentKey: 'ses_parent_r9:ses_child_r9',
      atMs: 1_793_100_000_100,
      reason: 'register-null'
    }
  }
  const startChunk = {
    type: 'raw',
    rawValue: {
      type: 'subagent-start',
      childKernelSessionId: 'ses_child_r9',
      childSessionId: 'cherry_child_r9'
    }
  }

  const assistants = (): Message[] => {
    const state = mocks.storeRef.current.getState() as { messages: { entities: Record<string, Message> } }
    return Object.values(state.messages.entities).filter((m) => m.role === 'assistant')
  }

  it('R9-P1-A【红→绿】仅 intent + cancelled + complete ⇒ 零流、零 assistant（不造空 UNKNOWN/哨兵）', async () => {
    render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await waitFor(() => expect(mocks.chunkListener).toBeTruthy())
    await settle()

    act(() => {
      mocks.chunkListener!({ type: 'chunk', sessionId: SESSION_A, chunk: intentChunk })
      mocks.chunkListener!({ type: 'chunk', sessionId: SESSION_A, chunk: cancelChunk })
      mocks.chunkListener!({ type: 'complete', sessionId: SESSION_A })
    })
    await settle()

    // 修前红：intent 帧即开流（streamCreations=1）并缓冲进 pendingChunks。
    expect(mocks.streamCreations, 'ghost-only 帧不得开流').toBe(0)
    expect(assistants(), 'ghost-only 帧不得产生 assistant（含空 UNKNOWN/哨兵）').toHaveLength(0)
    // 红先证（反事实）：若修前行为（开一流）成立，本断言必抛。
    expect(() => expect(mocks.streamCreations).toBe(1)).toThrow()
  })

  it('R9-P1-B intent/cancel 不进流；start 必须保留（委派块具现）且文本帧照常路由', async () => {
    render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await waitFor(() => expect(mocks.chunkListener).toBeTruthy())
    await settle()

    act(() => {
      // 先到 intent：不得开流
      mocks.chunkListener!({ type: 'chunk', sessionId: SESSION_A, chunk: intentChunk })
    })
    await settle()
    expect(mocks.streamCreations, 'intent 单独到达不开流').toBe(0)

    act(() => {
      mocks.chunkListener!({ type: 'chunk', sessionId: SESSION_A, chunk: startChunk })
      mocks.chunkListener!({ type: 'chunk', sessionId: SESSION_A, chunk: cancelChunk })
      mocks.chunkListener!({ type: 'chunk', sessionId: SESSION_A, chunk: { type: 'text-delta', text: '答案', textDelta: '答案' } })
      mocks.chunkListener!({ type: 'complete', sessionId: SESSION_A })
    })
    await settle()

    expect(mocks.streamCreations, 'start 开流（F3 委派块具现语义保留）').toBe(1)
    const pushed = (mocks.pushedChunks[0] ?? []) as Array<{ type?: string; rawValue?: { type?: string } }>
    const pushedTypes = pushed.map((chunk) =>
      chunk.type === 'raw' ? `raw:${String(chunk.rawValue?.type)}` : String(chunk.type)
    )
    expect(pushedTypes, 'start 与文本进流；intent/cancel 不进流').toEqual(['raw:subagent-start', 'text-delta'])
    // 红先证（反事实）：修前 intent/cancel 会被 push 进流，若断言它们在场必抛。
    expect(() => expect(pushedTypes).toContain('raw:subagent-intent')).toThrow()
    expect(assistants(), 'start 内容帧物化 → 恰一条 assistant').toHaveLength(1)
  })

  it('R9-P1-D【红→绿】SSE-bound 会话：subagent-start 已由 SSE 路径建块 ⇒ bus 副本不得再开流; channel-bound 仍放行', async () => {
    const { connectionRecoveryCoordinator } = await import('@renderer/services/messageStreaming/connectionRecoveryCoordinator')
    const kindSpy = vi.spyOn(connectionRecoveryCoordinator, 'getBindingKind')

    render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await waitFor(() => expect(mocks.chunkListener).toBeTruthy())
    await settle()

    // SSE 直驱会话：start 的建块已由 messageThunk SSE 路径完成，bus 副本只喂 ghost bridge。
    kindSpy.mockReturnValue('sse')
    act(() => {
      mocks.chunkListener!({ type: 'chunk', sessionId: SESSION_A, chunk: startChunk })
    })
    await settle()
    expect(mocks.streamCreations, 'SSE-bound start 不得开第二条流水线').toBe(0)
    expect(assistants(), 'SSE-bound start 不物化 bus assistant（防 UNKNOWN/哨兵副本）').toHaveLength(0)

    // channel-bound（bus 是唯一建块路径）：start 必须照常开流并物化 SUBAGENT 块。
    kindSpy.mockReturnValue('channel')
    act(() => {
      mocks.chunkListener!({ type: 'chunk', sessionId: SESSION_A, chunk: startChunk })
    })
    await settle()
    expect(mocks.streamCreations, 'channel-bound start 仍开流（F3 语义保留）').toBe(1)

    kindSpy.mockRestore()
  })

  it('R9-P1-C U6 信号帧仍走独立通道（不被 R9 早退吞掉）', async () => {
    const { u6SignalActions } = await import('@renderer/store/u6Signal')
    // 本套件的 u6 store 是替身：action creator 必须是纯对象（真 store dispatch 约束）。
    const signalReceived = vi.mocked(u6SignalActions.signalReceived).mockImplementation(
      ((payload: unknown) => ({ type: 'test/u6-signal-received', payload })) as never
    )
    signalReceived.mockClear()

    render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await waitFor(() => expect(mocks.chunkListener).toBeTruthy())
    await settle()

    act(() => {
      mocks.chunkListener!({
        type: 'chunk',
        sessionId: SESSION_A,
        chunk: { type: 'eureka-u6-signal', signal: { signal_id: 'sig-r9-p1', kind: 'question' } }
      })
      mocks.chunkListener!({ type: 'chunk', sessionId: SESSION_A, chunk: intentChunk })
      mocks.chunkListener!({ type: 'complete', sessionId: SESSION_A })
    })
    await settle()

    expect(signalReceived, 'U6 信号先于 R9 早退被消费').toHaveBeenCalledTimes(1)
    expect(mocks.streamCreations, 'U6 + ghost-only 均不开流').toBe(0)
  })
})
