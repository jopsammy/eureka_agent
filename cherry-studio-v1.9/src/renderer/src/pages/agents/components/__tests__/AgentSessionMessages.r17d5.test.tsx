/**
 * F21 R17 lane D5（2026-10-11）：智能体 tab 冷挂载路径补拉历史——红先证（预修两跑制）。
 *
 * 变更档：.trae/documents/20261011_模块8_R17列表刷新与冷挂载历史修复.md
 * 证据源：test_reports/f21/r15/v/REPORT.md §八（tab 冷挂载无 GetHistory，仅委派卡；重入不恢复；
 *   reload 直入正常）+ test_reports/f21/r15/m2/REPORT.md §八（重挂载走本地读、无 GetHistory）。
 *
 * 缺陷机制（file:line = AgentSessionMessages.tsx:220-241 修前）：
 *   进入核快照分支时「未拉先标」——先置 didInitialSyncRef/markInitialSynced（:221-222）、
 *   再 clearSessionDirty（:236）、`if (cancelled) return`（:237）、最后才 thunk（:238）。
 *   冷挂载瞬间另一数据面（订阅即补产委派帧）写 store ⇒ sessionMessageCount 变化 ⇒ effect
 *   清理重跑（cancelled）——重跑落在「clear 在飞、thunk 未发」窗内即被吞噬：
 *   标记已置位 + 拉取从未发生 ⇒ 重跑/重入见 hasSynced=true 走本地读 ⇒ 历史永久缺席。
 *
 * 红先证（修前红侧）：
 *   - D5-1：核快照拉取在飞窗内 store 计数变化 ⇒ 修前 GetHistory=0（被取消吞噬）。
 *   - D5-2：拉取在飞窗内卸载 ⇒ 修前 GetHistory=0 + 标记已置位（重入永久本地读）。
 * 防过修（两跑均须绿）：
 *   - D5-3：无干扰冷挂载恰好一次核快照；完成重挂载走本地（F19 E4/4.2 幂等保留）。
 *
 * 测试层位：组件 + 真 newMessage reducer + 真模块级标记；mock window.api（clear 可控闸门）/
 * messageThunk（f19e4/r15f 样板）。
 * mock 纪律：@renderer/ alias 形式、导出面完整、无 importOriginal（AGENTS.md §4.8）。
 */
import { act, render, waitFor } from '@testing-library/react'
import type { PropsWithChildren } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { configureStore } from '@reduxjs/toolkit'
import newMessagesReducer, { newMessagesActions } from '@renderer/store/newMessage'
import type { Message } from '@renderer/types/newMessage'

const mocks = vi.hoisted(() => ({
  subscribeCalls: [] as string[],
  getHistoryCount: 0,
  loadTopicCount: 0,
  dirtyBy: {} as Record<string, boolean>,
  clearCount: 0,
  clearGate: null as null | (() => void),
  holdClear: false,
  chunkListener: null as ((event: unknown) => void) | null,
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
      (sessionId: string) => async (dispatch: (a: unknown) => unknown) => {
        const topicId = buildAgentSessionTopicId(sessionId)
        mocks.getHistoryCount += 1
        dispatch(NMA.messagesReceived({ topicId, messages: [mk('m-pulled')], source: 'history-snapshot' }))
      },
    loadTopicMessagesThunk: () => async () => {
      mocks.loadTopicCount += 1
    },
    setupChannelStream: () => ({ pushChunk: () => {}, complete: () => {}, error: () => {} }),
    addChannelUserMessage: () => {},
    throttledBlockUpdate: vi.fn(),
    cancelThrottledBlockUpdate: vi.fn(),
    cleanupMultipleBlocks: vi.fn()
  }
})

import AgentSessionMessages from '../AgentSessionMessages'
import { clearFrameGapSuspectForTest, clearInitialSyncForTest, resetNavDigestForTest } from '@renderer/services/subagent/sessionFlowIdempotency'

const SESSION = 'session-r17d5'
const TOPIC = `agent-session:${SESSION}`

const makeMessage = (id: string): Message =>
  ({
    id,
    role: 'assistant',
    assistantId: 'agent-a',
    topicId: TOPIC,
    createdAt: '2026-10-11T00:00:00.000Z',
    status: 'success',
    blocks: []
  }) as unknown as Message

const settle = async (ms = 30) => {
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, ms))
  })
}

const setupTestEnv = () => {
  mocks.subscribeCalls = []
  mocks.getHistoryCount = 0
  mocks.loadTopicCount = 0
  mocks.dirtyBy = { [SESSION]: false }
  mocks.clearCount = 0
  mocks.clearGate = null
  mocks.holdClear = false
  mocks.chunkListener = null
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
        unsubscribe: async () => ({ success: true }),
        onChunk: (listener: (event: unknown) => void) => {
          mocks.chunkListener = listener
          return () => {}
        },
        isSessionDirty: async (sessionId: string) => ({ dirty: mocks.dirtyBy[sessionId] ?? false }),
        clearSessionDirty: async (sessionId: string) => {
          mocks.clearCount += 1
          if (mocks.holdClear) {
            await new Promise<void>((resolve) => {
              mocks.clearGate = resolve
            })
          }
          mocks.dirtyBy[sessionId] = false
          return { success: true }
        }
      }
    },
    configurable: true,
    writable: true
  })
}

/** 挂载期另一数据面写入（委派 carrier 到场）：store 计数 -1 → 1 ⇒ sync effect 重跑。 */
const injectCarrier = () => {
  act(() => {
    mocks.storeRef.current.dispatch(newMessagesActions.addMessage({ topicId: TOPIC, message: makeMessage('carrier') }))
  })
}

describe('F21 R17 D5-②：冷挂载核快照拉取不得被"未拉先标 + 取消吞噬"断链', () => {
  beforeEach(setupTestEnv)

  it('D5-1【红侧】clear 在飞窗内 store 计数变化 ⇒ 核快照仍必须拉取（修前 GetHistory=0 永久断链）', async () => {
    mocks.holdClear = true
    render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION} />)

    // run#1 进入核快照分支：clear 调用在飞（闸门持有）
    await waitFor(() => expect(mocks.clearCount).toBe(1))

    // 挂载瞬间 carrier 到场（R19 R4a 订阅即补产委派帧形态）⇒ 计数 -1→1 ⇒ effect 重跑
    injectCarrier()
    await settle()

    // 释放 clear 闸门
    mocks.holdClear = false
    await act(async () => {
      mocks.clearGate?.()
    })

    await waitFor(
      () =>
        expect(
          mocks.getHistoryCount,
          '核快照拉取必须照常发生（修前：mark 已置位 + cancelled 吞掉 thunk ⇒ GetHistory=0，重入永久本地读）'
        ).toBeGreaterThanOrEqual(1)
    )
    await settle()
    expect(mocks.getHistoryCount, '单飞：重跑共享同一在途，不得重复拉取').toBe(1)
  })

  it('D5-2【红侧】clear 在飞窗内卸载 ⇒ 在途拉取续跑收口（修前标记已置位而拉取被吞 ⇒ 重入永久本地读）', async () => {
    mocks.holdClear = true
    const first = render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION} />)
    await waitFor(() => expect(mocks.clearCount).toBe(1))

    injectCarrier()
    await settle()

    first.unmount()
    await settle()

    mocks.holdClear = false
    await act(async () => {
      mocks.clearGate?.()
    })

    await waitFor(
      () =>
        expect(
          mocks.getHistoryCount,
          '在途核快照必须续跑落定（修前：cancelled 吞掉 ⇒ 0 次 + 标记已置位）'
        ).toBe(1)
    )

    // 重入：拉取已成功落定（标记置于成功之后）⇒ 本地读；不再出现"卡死 only carrier"
    render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION} />)
    await settle()
    expect(mocks.getHistoryCount, '重入走本地（幂等；拉取已成功）').toBe(1)
    expect(mocks.loadTopicCount, '重入经 loadTopicMessagesThunk 本地加载').toBeGreaterThanOrEqual(1)
  })

  it('D5-3【防过修】无干扰冷挂载恰好一次核快照；完成后重挂载走本地（F19 E4/4.2 幂等保留）', async () => {
    const first = render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION} />)
    await waitFor(() => expect(mocks.getHistoryCount).toBe(1))
    await settle()
    expect(mocks.clearCount).toBe(1)

    // 卸载后重挂载：无 dirty + 有缓存 + 已同步 ⇒ 本地读，不得重拉
    first.unmount()
    await settle()
    render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION} />)
    await settle()
    await waitFor(() => expect(mocks.loadTopicCount).toBeGreaterThanOrEqual(1))
    expect(mocks.getHistoryCount, '干净有缓存已同步 ⇒ 不得核快照重拉').toBe(1)
  })
})
