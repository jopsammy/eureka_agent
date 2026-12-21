/**
 * F19 E4 / SubTask 4.3 + 4.2：卸载语义折中（V4.1 不中断）+ 首挂载模块级同步幂等。
 *
 * 变更档：.trae/documents/20261005_模块0_F19E4子会话重复渲染.md。
 * 依据：spec §四 E4.2 V4.1（进入子视图不中断主视图流）/ V4.4（幂等）；E4.5 折中
 *   ——f14 SB5/E40 卸载收口是有意设计，修正 = 区分「真实卸载会话」（收口，行为
 *   恒等）与「视图切换」（主↔子下钻/返回，不 markComplete——保流）。
 * 红先证（I8）：
 *   - V4.1 红：修前卸载无条件 markComplete ⇒ 视图切换后 guard 置位 ⇒ 切回后续帧
 *     被 mayConsumeChunk 丢弃（流被腰斩）。
 *   - 4.2 红：修前 didInitialSyncRef 组件本地 ⇒ 重挂载无条件核快照重拉
 *     （getHistoryCount 第二次挂载再 +1）。
 *
 * 测试层位：渲染层组件 + 真 newMessage reducer + 真模块级 guard/digest/首同步集；
 *   mock window.api / messageThunk（sb5Idempotency 样板复用 + loadTopicCount/digest 扩展）。
 * mock 纪律：@renderer/ alias 形式、导出面完整、无 importOriginal（AGENTS.md §4.8）。
 */
import { act, render, waitFor } from '@testing-library/react'
import type { PropsWithChildren } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { configureStore } from '@reduxjs/toolkit'
import newMessagesReducer from '@renderer/store/newMessage'
import type { Message } from '@renderer/types/newMessage'

const mocks = vi.hoisted(() => ({
  subscribeCalls: [] as string[],
  unsubscribeCalls: [] as string[],
  getHistoryCount: 0,
  loadTopicCount: 0,
  dirtyBy: {} as Record<string, boolean>,
  clearCount: 0,
  chunkListener: null as ((event: unknown) => void) | null,
  streamCreations: 0,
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
vi.mock('@renderer/types', () => ({ TopicType: { Chat: 'chat', Session: 'session' } }))
vi.mock('@renderer/components/ContextMenu', () => ({ default: ({ children }: PropsWithChildren) => children }))
vi.mock('@renderer/components/Icons', () => ({ LoadingIcon: () => null }))
vi.mock('@renderer/hooks/agents/useAgent', () => ({ useAgent: () => ({ agent: undefined, isLoading: false }) }))
vi.mock('@renderer/hooks/agents/useSession', () => ({ useSession: () => ({ session: undefined, isLoading: false }) }))
vi.mock('@renderer/hooks/useAutoLoadMore', () => ({ useAutoLoadMore: () => {} }))
vi.mock('@renderer/hooks/useMessageOperations', () => {
  const emptyMessages: unknown[] = []
  return { useTopicMessages: () => emptyMessages, useEurekaSessionId: () => '', useEurekaCapabilityActions: () => ({ revert: vi.fn(), compact: vi.fn(), fork: vi.fn() }) }
})
vi.mock('@renderer/hooks/useScrollPosition', () => ({
  default: () => ({ containerRef: { current: null }, handleScroll: () => {} })
}))
vi.mock('@renderer/hooks/useSettings', () => ({ useSettings: () => ({ messageNavigation: 'none' }) }))
vi.mock('@renderer/hooks/useTimer', () => ({ useTimer: () => ({ setTimeoutTimer: () => {} }) }))
vi.mock('@renderer/pages/home/Messages/MessageAnchorLine', () => ({ default: () => null }))
vi.mock('@renderer/pages/home/Messages/MessageGroup', () => ({ default: () => null }))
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
vi.mock('@renderer/services/MessagesService', () => ({ getGroupedMessages: () => ({}) }))
vi.mock('@renderer/store/messageBlock', () => {
  // F20 C2-3（2026-10-08）：按真实导出面补齐 updateOneBlock（AgentSessionMessages →
  // subagentTerminal 链路导入；Browser Mode ESM 链接期缺导出即炸，AGENTS §4.8）
  const emptyEntities: Record<string, never> = {}
  return {
    updateOneBlock: (payload: unknown) => ({ type: 'messageBlock/updateOneBlock', payload }),
    messageBlocksSelectors: { selectEntities: () => emptyEntities }
  }
})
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

// 真 newMessage reducer + 订阅语义（snapshotLoop / sb5Idempotency 先例）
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

// messageThunk 替身（sb5 样板 + loadTopicCount 观测）
vi.mock('@renderer/store/thunk/messageThunk', async () => {
  const { buildAgentSessionTopicId } = await import('@renderer/utils/agentSession')
  const { newMessagesActions: NMA } = await import('@renderer/store/newMessage')
  const mk = (id: string) =>
    ({
      id,
      role: 'assistant',
      assistantId: 'agent-a',
      topicId: '',
      createdAt: '2026-10-05T00:00:00.000Z',
      status: 'success',
      blocks: []
    }) as unknown as Message
  return {
    loadAgentSessionMessagesThunk:
      (sessionId: string) => async (dispatch: (a: unknown) => unknown, getState?: () => unknown) => {
        const topicId = buildAgentSessionTopicId(sessionId)
        mocks.getHistoryCount += 1
        const st = (getState ? getState() : mocks.storeRef.current.getState()) as {
          messages: { messageIdsByTopic: Record<string, string[]> }
        }
        const ids = st.messages.messageIdsByTopic[topicId] ?? []
        const messages = ids.map(mk)
        dispatch(NMA.messagesReceived({ topicId, messages, source: 'history-snapshot' }))
      },
    loadTopicMessagesThunk: () => async () => {
      mocks.loadTopicCount += 1
    },
    setupChannelStream: (dispatch: (a: unknown) => unknown, _gs: unknown, topicId: string) => {
      mocks.streamCreations += 1
      const msg = mk(`assistant-${mocks.streamCreations}`)
      dispatch(NMA.addMessage({ topicId, message: msg }))
      return { pushChunk: () => {}, complete: () => {}, error: () => {}, assistantMessageId: msg.id }
    },
    addChannelUserMessage: () => {},
    throttledBlockUpdate: vi.fn(),
    cancelThrottledBlockUpdate: vi.fn(),
    cleanupMultipleBlocks: vi.fn()
  }
})

import AgentSessionMessages from '../AgentSessionMessages'
import {
  clearInitialSyncForTest,
  exchangeGuard,
  resetNavDigestForTest,
  setNavDigest
} from '@renderer/services/subagent/sessionFlowIdempotency'

const SESSION_A = 'session-a'

const settle = async () => {
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 30))
  })
}

const setupTestEnv = () => {
  mocks.subscribeCalls = []
  mocks.unsubscribeCalls = []
  mocks.getHistoryCount = 0
  mocks.loadTopicCount = 0
  mocks.dirtyBy = { [SESSION_A]: true }
  mocks.clearCount = 0
  mocks.chunkListener = null
  mocks.streamCreations = 0
  exchangeGuard.clear()
  resetNavDigestForTest()
  clearInitialSyncForTest()
  mocks.storeRef.current = configureStore({ reducer: { messages: newMessagesReducer } })

  Object.defineProperty(window, 'api', {
    value: {
      ...(window as { api?: object }).api,
      agentSessionStream: {
        subscribe: async (sessionId: string) => {
          mocks.subscribeCalls.push(sessionId)
          return { success: true, sessionId }
        },
        unsubscribe: async (sessionId: string) => {
          mocks.unsubscribeCalls.push(sessionId)
          return { success: true }
        },
        onChunk: (listener: (event: unknown) => void) => {
          mocks.chunkListener = listener
          return () => {}
        },
        isSessionDirty: async (sessionId: string) => ({ dirty: mocks.dirtyBy[sessionId] ?? false }),
        clearSessionDirty: async (sessionId: string) => {
          mocks.clearCount += 1
          mocks.dirtyBy[sessionId] = false
          return { success: true }
        }
      }
    },
    configurable: true,
    writable: true
  })
}

/** 驱动一轮「交换进行中」的开流（streamCtrlRef 非空 = 卸载时仍有开流） */
const startOpenExchange = async () => {
  const listener = mocks.chunkListener
  expect(listener).toBeTruthy()
  act(() => {
    listener!({ type: 'user-message', sessionId: SESSION_A, userMessage: { text: '你好' } })
    listener!({ type: 'chunk', sessionId: SESSION_A, chunk: { type: 'text-start' } })
    listener!({ type: 'text-delta', text: '交换进行中', textDelta: '交换进行中' } as never)
  })
  await settle()
  expect(mocks.streamCreations).toBeGreaterThanOrEqual(1)
}

describe('F19 E4 / 4.3 卸载语义折中（V4.1：视图切换不收口，真实卸载收口恒等）', () => {
  beforeEach(setupTestEnv)

  it('S-A【V4.1 红侧】视图切换（digest=subagent 且 root=本会话）卸载 ⇒ 不 markComplete（保流）', async () => {
    const handle = render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await waitFor(() => expect(mocks.chunkListener).toBeTruthy())
    await settle()
    await startOpenExchange()

    // AgentChat 渲染期已把 nav 摘要更新为「子视图态」（render phase 先于卸载 cleanup）
    setNavDigest({ rootSessionId: SESSION_A, mode: 'subagent' })
    handle.unmount()
    await settle()

    expect(exchangeGuard.isComplete(SESSION_A), '视图切换卸载不得 markComplete（保流语义）').toBe(false)
  })

  it('S-B【SB5/E40 恒等】真实卸载（digest=main 或未设）⇒ 仍 markComplete（收口语义不变）', async () => {
    const handle = render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await waitFor(() => expect(mocks.chunkListener).toBeTruthy())
    await settle()
    await startOpenExchange()

    // 真实卸载：切会话/离页（digest 保持 main 态）
    handle.unmount()
    await settle()

    expect(exchangeGuard.isComplete(SESSION_A), '真实卸载必须维持 SB5/E40 收口').toBe(true)
  })

  it('S-C【V4.1 行为链】视图切换后重挂载 + 交换中 delta 帧 ⇒ 帧不被守卫丢弃（流重建计数 +1）', async () => {
    const first = render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await waitFor(() => expect(mocks.chunkListener).toBeTruthy())
    await settle()
    await startOpenExchange()
    const creationsBefore = mocks.streamCreations

    setNavDigest({ rootSessionId: SESSION_A, mode: 'subagent' })
    first.unmount()
    await settle()
    expect(exchangeGuard.isComplete(SESSION_A)).toBe(false)

    // 切回主视图（digest 恢复 main）+ 重挂载
    setNavDigest({ rootSessionId: SESSION_A, mode: 'main' })
    render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await waitFor(() => expect(mocks.chunkListener).toBeTruthy())
    await settle()

    // 交换中的续流 delta（非 start 帧）：未收口 ⇒ 不得被 mayConsumeChunk 丢弃
    act(() => {
      mocks.chunkListener!({ type: 'chunk', sessionId: SESSION_A, chunk: { type: 'text-delta', text: '续流', textDelta: '续流' } as never })
    })
    await settle()

    expect(mocks.streamCreations, '交换中 delta 不得被丢（修前被 markComplete 拦截 = 流腰斩）').toBeGreaterThan(creationsBefore)
  })
})

describe('F19 E4 / 4.2 首挂载模块级同步幂等（V4.4：重挂载不无条件重拉）', () => {
  beforeEach(setupTestEnv)

  it('S-E【红侧】重挂载（无 dirty + 有缓存 + 已同步）⇒ 不再核快照重拉（走本地读）', async () => {
    // 第一次挂载：dirty=true ⇒ 快照重拉 + 回填缓存（topic 有键）
    const first = render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await waitFor(() => expect(mocks.getHistoryCount).toBeGreaterThanOrEqual(1))
    await settle()
    expect(mocks.getHistoryCount).toBe(1)

    first.unmount()
    await settle()
    // 离开期间无新事件 ⇒ dirty 保持 false；重挂载
    render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await settle()

    // 修前红：didInitialSyncRef 组件本地归零 ⇒ 无条件重拉（getHistoryCount=2）
    expect(mocks.getHistoryCount, '重挂载不得无条件核快照重拉（幂等扩面）').toBe(1)
    expect(mocks.loadTopicCount, '干净有缓存已同步 ⇒ 走本地 loadTopicMessagesThunk').toBeGreaterThanOrEqual(1)
  })

  it('S-F【防过修】重挂载时 dirty（离开期间有新事件）⇒ 仍快照重拉对账', async () => {
    const first = render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await waitFor(() => expect(mocks.getHistoryCount).toBeGreaterThanOrEqual(1))
    await settle()
    first.unmount()
    await settle()

    mocks.dirtyBy[SESSION_A] = true // 离开期间 relay 置脏
    render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await waitFor(() => expect(mocks.getHistoryCount).toBeGreaterThanOrEqual(2))

    expect(mocks.getHistoryCount, 'dirty ⇒ 必须快照重拉（数据完整性由核权威兜底）').toBeGreaterThanOrEqual(2)
  })
})
