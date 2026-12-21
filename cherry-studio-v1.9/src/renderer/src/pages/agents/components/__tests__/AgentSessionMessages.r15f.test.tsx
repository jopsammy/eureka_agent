/**
 * F21 R15 Lane F（渲染层两链修复）：F 案链①重入冻结（白名单/自愈）+ C 案渲染侧
 * （重挂载强拉核快照回补）——红先证（预修两跑制）。
 *
 * 变更档：.trae/documents/20261011_模块8_R15F_渲染层两链修复.md
 * 调查依据：test_reports/f21/r15/m5/REPORT.md §一 + test_reports/f21/r15/m2/REPORT.md §三。
 *
 * 红先证（修前红侧）：
 *   - C1：guard 收口后 `tool-call` 帧被 mayConsumeChunk 白名单丢弃 ⇒ 子会话重入后
 *     工具段静默（修前 streamCreations 停留）。
 *   - C2：子会话视图退出（运行中）⇒ markComplete；重入时核侧仍 busy 但 guard 不
 *     复位 ⇒ 非 start 帧续流被冻（修前 text-delta 被丢）。
 *   - C4：离开视图时有活动流（无人订阅窗口可能丢帧）⇒ 重挂载必须强拉核快照回补
 *     （修前零 GetHistory）。
 * 防过修：C1 后半（孤立迟到 delta 仍丢弃 = E40 恒等）、C3（核已终态 ⇒ 保持收口）、
 *   C4 后半（无活动离开 ⇒ 不重拉；恰好一次 = 无界循环护栏）。
 *
 * 测试层位：组件 + 真 newMessage reducer + 真模块级 guard/疑云标记；mock window.api
 * （含 getGovernanceChildStatus 探针）/ messageThunk（f19e4 样板）。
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
  childStatusCalls: [] as Array<{ sessionId: string; actor?: string }>,
  childStatusResult: null as null | { ok: boolean; status?: string },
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
  const mk = (id: string) =>
    ({
      id,
      role: 'assistant',
      assistantId: 'agent-a',
      topicId: '',
      createdAt: '2026-10-11T00:00:00.000Z',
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
  clearFrameGapSuspectForTest,
  clearInitialSyncForTest,
  exchangeGuard,
  resetNavDigestForTest
} from '@renderer/services/subagent/sessionFlowIdempotency'

const SESSION_A = 'session-r15f'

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
  mocks.childStatusCalls = []
  mocks.childStatusResult = null
  exchangeGuard.clear()
  resetNavDigestForTest()
  clearInitialSyncForTest()
  clearFrameGapSuspectForTest()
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
        },
        getGovernanceChildStatus: async (sessionId: string, actor?: string) => {
          mocks.childStatusCalls.push({ sessionId, actor })
          return mocks.childStatusResult ?? { ok: false }
        }
      }
    },
    configurable: true,
    writable: true
  })
}

/** 开一轮「交换进行中」（streamCtrlRef 非空 = 离开时有活动流） */
const startOpenExchange = async () => {
  const listener = mocks.chunkListener
  expect(listener).toBeTruthy()
  act(() => {
    listener!({ type: 'user-message', sessionId: SESSION_A, userMessage: { text: '你好' } })
    listener!({ type: 'chunk', sessionId: SESSION_A, chunk: { type: 'text-start' } })
  })
  await settle()
  expect(mocks.streamCreations).toBeGreaterThanOrEqual(1)
}

describe('F21 R15 F链①：重入解冻（白名单扩面 + 核 busy 自愈）', () => {
  beforeEach(setupTestEnv)

  it('C1【红侧】guard 收口后 tool-call 帧必须解冻（白名单扩面）；孤立 text-delta 仍丢弃（E40 恒等）', async () => {
    render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await waitFor(() => expect(mocks.chunkListener).toBeTruthy())
    await settle()
    const listener = mocks.chunkListener!

    act(() => {
      listener({ type: 'user-message', sessionId: SESSION_A, userMessage: { text: '你好' } })
      listener({ type: 'chunk', sessionId: SESSION_A, chunk: { type: 'text-start' } })
      listener({ type: 'complete', sessionId: SESSION_A })
    })
    await settle()
    expect(mocks.streamCreations).toBe(1)

    // 收口后迟到 tool-call（新工具段起 = 新块创建类帧）：修前被 mayConsumeChunk 弃 ⇒ 红
    act(() => {
      listener({ type: 'chunk', sessionId: SESSION_A, chunk: { type: 'tool-call', toolName: 'read' } })
    })
    await settle()
    expect(mocks.streamCreations, 'tool-call 属新活动开头（新块创建类）——收口后必须解冻').toBe(2)

    // 防过修（E40 恒等）：再次收口后孤立迟到 delta 仍不得重建流
    act(() => {
      listener({ type: 'complete', sessionId: SESSION_A })
    })
    await settle()
    act(() => {
      listener({ type: 'chunk', sessionId: SESSION_A, chunk: { type: 'text-delta', text: '迟到尾帧' } })
    })
    await settle()
    expect(mocks.streamCreations, '收口后孤立迟到 delta 仍丢弃（sb5 E40 语义恒等）').toBe(2)
  })

  it('C2【红侧】重入自愈：子视图退出（运行中）⇒ 重入时核 busy ⇒ guard.reset ⇒ 续流帧回流', async () => {
    mocks.childStatusResult = { ok: true, status: 'running' }
    const first = render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} readOnly />)
    await waitFor(() => expect(mocks.chunkListener).toBeTruthy())
    await settle()
    await startOpenExchange()

    // 子会话视图退出（运行中不被 view-switch 豁免 ⇒ 收口恒等保留）
    first.unmount()
    await settle()
    expect(exchangeGuard.isComplete(SESSION_A), '退出视图（运行中）仍 markComplete（现值语义保留）').toBe(true)
    const creationsBefore = mocks.streamCreations

    // 重入：核侧仍 busy ⇒ 自愈复位 guard
    render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} readOnly />)
    await waitFor(() => expect(mocks.childStatusCalls.length).toBeGreaterThan(0))
    await settle()
    expect(mocks.childStatusCalls[0]?.sessionId).toBe(SESSION_A)

    const listener2 = mocks.chunkListener!
    act(() => {
      listener2({ type: 'chunk', sessionId: SESSION_A, chunk: { type: 'text-delta', text: '续流' } })
    })
    await settle()
    expect(mocks.streamCreations, '核 busy 重入 ⇒ 迟到续流帧不得被冻结丢弃（修前红）').toBeGreaterThan(creationsBefore)
  })

  it('C3【防过修】重入时核已终态（succeeded）⇒ 保持收口（E40 恒等，不得放宽）', async () => {
    mocks.childStatusResult = { ok: true, status: 'succeeded' }
    const first = render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} readOnly />)
    await waitFor(() => expect(mocks.chunkListener).toBeTruthy())
    await settle()
    await startOpenExchange()
    first.unmount()
    await settle()
    expect(exchangeGuard.isComplete(SESSION_A)).toBe(true)
    const creationsBefore = mocks.streamCreations

    render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} readOnly />)
    await waitFor(() => expect(mocks.childStatusCalls.length).toBeGreaterThan(0))
    await settle()

    const listener2 = mocks.chunkListener!
    act(() => {
      listener2({ type: 'chunk', sessionId: SESSION_A, chunk: { type: 'text-delta', text: '迟到尾帧' } })
    })
    await settle()
    expect(mocks.streamCreations, '核已终态 ⇒ 收口保持（迟到帧仍丢弃，防过修）').toBe(creationsBefore)
    expect(exchangeGuard.isComplete(SESSION_A), '不得误复位').toBe(true)
  })
})

describe('F21 R15 C 案渲染侧：离开有活动流 ⇒ 重挂载强拉核快照回补（丢帧疑云）', () => {
  beforeEach(setupTestEnv)

  it('C4【红侧】离开时有活动流 ⇒ 重挂载强拉一次；无活动离开 ⇒ 不重拉（防过修 + 无界循环护栏）', async () => {
    const first = render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await waitFor(() => expect(mocks.getHistoryCount).toBeGreaterThanOrEqual(1))
    await settle()
    expect(mocks.getHistoryCount).toBe(1)

    await startOpenExchange()
    first.unmount() // 流未收口即离开（无人订阅窗口可能丢帧）——修前重挂载零回补
    await settle()

    const second = render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await settle()
    await waitFor(() => expect(mocks.getHistoryCount, '离开有活动流 ⇒ 重挂载必须强拉核快照回补').toBe(2))
    await settle()
    expect(mocks.getHistoryCount, '回补恰好一次（无界循环护栏）').toBe(2)

    // 二次重挂载：上一轮无新活动（离开时无开流） ⇒ 不得再拉（幂等语义保留）
    second.unmount()
    await settle()
    render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await settle()
    expect(mocks.getHistoryCount, '无活动离开 ⇒ 不重拉（F19 E4 4.2 幂等恒等）').toBe(2)
  })
})

// ============================================================================================
// D1 订阅配平（2026-12-10 验证回修）：组件级真实挂载 —— 证明组件卸载代码路径确实经
// `subscriptionController.release()` 逐次退订（而非无条件单次 unsubscribe），且 subscribe 抛错不计数。
// 计数配平 N:1（mount+reattach×N）由注入式控制器单测 `sessionSubscriptionLedger.test.ts` 覆盖。
// ============================================================================================
describe('D1 订阅配平（组件级真实挂载）', () => {
  beforeEach(setupTestEnv)

  it('D1-a mount → 卸载 ⇒ cleanup 经控制器 release 真实退订（subscribe:unsubscribe = 1:1，无残留）', async () => {
    const view = render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await waitFor(() => expect(mocks.subscribeCalls.length, 'mount 订阅发生').toBe(1))
    await settle()
    expect(mocks.unsubscribeCalls.length, '卸载前不退订').toBe(0)

    view.unmount()
    await settle()
    expect(mocks.subscribeCalls.length, 'mount 仅订阅一次').toBe(1)
    expect(mocks.unsubscribeCalls.length, '卸载经控制器 release 退订（配平，无残留 listener）').toBe(1)
    expect(mocks.unsubscribeCalls).toEqual(mocks.subscribeCalls)
  })

  it('D1-b subscribe 抛错 ⇒ 不计数、组件挂载不崩，卸载不误退订', async () => {
    const throwingSubscribe = vi.fn(async () => {
      throw new Error('ipc down')
    })
    ;(window.api.agentSessionStream as unknown as { subscribe: typeof throwingSubscribe }).subscribe = throwingSubscribe

    const view = render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await waitFor(() => expect(throwingSubscribe).toHaveBeenCalled())
    await settle()
    view.unmount()
    await settle()

    expect(throwingSubscribe, 'mount 尝试订阅一次（失败）').toHaveBeenCalledTimes(1)
    expect(mocks.unsubscribeCalls.length, '订阅失败不计数 ⇒ 卸载不退订').toBe(0)
  })
})
