/**
 * f14 SB5 / E39 + E40：子会话只读通路（同一条数据管线）+ 流幂等（重挂载不产生新 assistant 消息）。
 *
 * 变更文档：.trae/documents/20261001_模块0_子会话视图语义与流幂等.md
 * 依据：spec §二 A4（只读 = 禁用输入位，不跳过数据管线）/§五 IV1（同一性）；
 *       plans/01 §5.2 / §10.2（E39 readOnly 通路 + E40 流幂等）。
 * 红先证（I8）：
 *   - E39 readOnly 通路：修前 AgentSessionMessages 在 readOnly 下两处 `return` 跳过
 *     subscribe + 核快照回填（file:line = AgentSessionMessages.tsx:138 / :186）→ 红。
 *   - E40 流幂等：修前 exchangeDoneRef 为组件本地 ref，重挂载归零 →
 *     迟到 delta 触发 setupChannelStream（新建 assistant 消息）→ 红。
 *
 * 测试层位：渲染层组件 + 真 newMessage reducer；mock window.api / messageThunk（含
 * setupChannelStream 落一条 assistant 消息，使 IV1 的 id 集合变化可观测）。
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

// 真 newMessage reducer + 订阅语义（同 snapshotLoop 先例）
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

// messageThunk 替身：loadAgentSessionMessagesThunk 回填「当前 store 快照」（模拟核与本地同物）；
// setupChannelStream 落一条 assistant 消息（使 IV1 的 id 集合变化可观测）。
vi.mock('@renderer/store/thunk/messageThunk', async () => {
  const { buildAgentSessionTopicId } = await import('@renderer/utils/agentSession')
  const { newMessagesActions: NMA } = await import('@renderer/store/newMessage')
  const mk = (id: string) =>
    ({
      id,
      role: 'assistant',
      assistantId: 'agent-a',
      topicId: '',
      createdAt: '2026-09-01T00:00:00.000Z',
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
    setupChannelStream: (dispatch: (a: unknown) => unknown, _gs: unknown, topicId: string) => {
      mocks.streamCreations += 1
      const msg = mk(`assistant-${mocks.streamCreations}`)
      dispatch(NMA.addMessage({ topicId, message: msg }))
      return { pushChunk: () => {}, complete: () => {}, error: () => {}, assistantMessageId: msg.id }
    },
    addChannelUserMessage: () => {},
    loadTopicMessagesThunk: () => async () => {},
    throttledBlockUpdate: vi.fn(),
    cancelThrottledBlockUpdate: vi.fn(),
    cleanupMultipleBlocks: vi.fn()
  }
})

import AgentSessionMessages from '../AgentSessionMessages'
import {
  clearInitialSyncForTest,
  exchangeGuard
} from '@renderer/services/subagent/sessionFlowIdempotency'

const SESSION_A = 'session-a'
const TOPIC_A = `agent-session:${SESSION_A}`

const settle = async () => {
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 30))
  })
}

const readTopicIds = (): string[] => {
  const st = mocks.storeRef.current.getState() as unknown as {
    messages: { messageIdsByTopic: Record<string, string[]> }
  }
  return st.messages.messageIdsByTopic[TOPIC_A] ?? []
}

const setupTestEnv = () => {
  mocks.subscribeCalls = []
  mocks.unsubscribeCalls = []
  mocks.getHistoryCount = 0
  mocks.dirtyBy = { [SESSION_A]: true }
  mocks.clearCount = 0
  mocks.chunkListener = null
  mocks.streamCreations = 0
  exchangeGuard.clear()
  // F19 E4 / 4.2：首同步登记跨用例隔离（模块级状态）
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

describe('E39 readOnly 通路：同一条数据管线（只禁用输入位，不跳过数据管线）', () => {
  beforeEach(setupTestEnv)

  it('readOnly=true 仍建立实时流订阅 + 仍发起核快照回填（消息到达）', async () => {
    render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} readOnly />)
    await waitFor(() => expect(mocks.subscribeCalls).toContain(SESSION_A))
    await waitFor(() => expect(mocks.getHistoryCount).toBeGreaterThanOrEqual(1))
    await settle()
    expect(mocks.subscribeCalls).toContain(SESSION_A)
    expect(mocks.getHistoryCount).toBeGreaterThanOrEqual(1)
  })
})

describe('E40 流幂等：重挂载后迟到帧不得新建 assistant 消息（IV1 同一性）', () => {
  beforeEach(setupTestEnv)

  it('切出（卸载）→切入（重挂载）→迟到 delta：流创建计数与消息 id 有序集合逐位不变', async () => {
    const { unmount } = render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await waitFor(() => expect(mocks.getHistoryCount).toBeGreaterThanOrEqual(1))
    await settle()
    const listener1 = mocks.chunkListener
    expect(listener1).toBeTruthy()

    // 一轮真实交换：user-message 开流 #1 → text-start → complete（收口）
    act(() => {
      listener1!({ type: 'user-message', sessionId: SESSION_A, userMessage: { text: '你好' } })
      listener1!({ type: 'chunk', sessionId: SESSION_A, chunk: { type: 'text-start' } })
      listener1!({ type: 'complete', sessionId: SESSION_A })
    })
    await settle()
    expect(mocks.streamCreations).toBe(1)

    const idsBefore = readTopicIds()
    expect(idsBefore).toContain('assistant-1')

    // 切出到子会话视图 = 卸载主会话消息组件（结构切换 → remount）
    unmount()
    await settle()

    // 切回 = 重挂载（新组件实例）
    // F19 E4 / 4.2 连带修订（2026-10-05）：重挂载在「无 dirty + 有缓存 + 本断面已
    // 同步」时不再核快照重拉（走本地读）——原 `>= 2` 断言钉的是修前无条件重拉
    // 形态，非 SB5 用例意图（意图 = 重挂载数据管线活着 + IV1 不变）；管线活性
    // 由下方 listener2 断言承载，语义不放宽。
    render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await waitFor(() => expect(mocks.getHistoryCount).toBeGreaterThanOrEqual(1))
    await settle()
    const listener2 = mocks.chunkListener
    expect(listener2).toBeTruthy()

    // 迟到 delta（收口后孤立帧）—— 不得开新流、不得新建 assistant 消息
    act(() => {
      listener2!({ type: 'chunk', sessionId: SESSION_A, chunk: { type: 'text-delta', text: '迟到尾帧' } })
    })
    await settle()

    expect(mocks.streamCreations, '重挂载后迟到 delta 不得重建流').toBe(1)
    expect(readTopicIds(), 'IV1：消息 id 有序集合逐位一致').toEqual(idsBefore)
  })

  it('防过修：重挂载后 kernel 自主回合的 start 帧仍必须开新流（不复用收口记忆）', async () => {
    const { unmount } = render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await waitFor(() => expect(mocks.getHistoryCount).toBeGreaterThanOrEqual(1))
    await settle()
    const listener1 = mocks.chunkListener
    if (listener1) {
      act(() => {
        listener1({ type: 'user-message', sessionId: SESSION_A, userMessage: { text: '你好' } })
        listener1({ type: 'chunk', sessionId: SESSION_A, chunk: { type: 'text-start' } })
        listener1({ type: 'complete', sessionId: SESSION_A })
      })
      await settle()
    }
    unmount()
    await settle()

    render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    // F19 E4 / 4.2 连带修订：同上——重挂载走本地读，管线活性由 listener2 承载
    await waitFor(() => expect(mocks.getHistoryCount).toBeGreaterThanOrEqual(1))
    await settle()
    const listener2 = mocks.chunkListener
    expect(listener2).toBeTruthy()

    act(() => {
      listener2!({ type: 'chunk', sessionId: SESSION_A, chunk: { type: 'text-start' } })
    })
    await settle()
    expect(mocks.streamCreations).toBe(2)
  })
})
