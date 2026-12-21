/**
 * H2（2026-12-10，独立复核）：AgentSessionMessages 组件级集成——冷启动首挂载
 * `hasSynced=false + 回合进行中` 必须走 add-only 对账合并（runStallMerge），不得整体 REPLACE，
 * 乐观回合保留、旧块不折叠。renderer-browser（chromium）真实挂载。
 *
 * 变更档：.trae/documents/20261210_模块8_回合重放与重复渲染修复.md §6.2。
 *
 * 红先证：把 `decideKernelSnapshotMode` 改回旧公式（危险窗返回 replace）⇒ 本用例失败
 * （REPLACE 冲掉乐观 newU/newA ⇒ 乐观回合丢失、newA carrier 消失）。
 */
import { act, render, waitFor } from '@testing-library/react'
import type { PropsWithChildren } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { configureStore } from '@reduxjs/toolkit'
import { coalesceTurnFragments } from '@renderer/pages/agents/components/turnCoalesce'
import newMessagesReducer, { newMessagesActions } from '@renderer/store/newMessage'
import type { Message } from '@renderer/types/newMessage'

const mocks = vi.hoisted(() => {
  return {
    replaceCalls: 0,
    mergeCalls: 0,
    historyFor: {} as Record<string, () => Message[]>,
    dirtyBy: {} as Record<string, boolean>,
    chunkListener: null as ((event: unknown) => void) | null,
    storeRef: {
      current: null as unknown as {
        dispatch: (action: unknown) => unknown
        getState: () => unknown
        subscribe: (listener: () => void) => () => void
      }
    }
  }
})

// ---- 组件重依赖 mock（导出面覆盖组件值导入面；browser ESM 链接期缺导出即炸）----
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
      React.useSyncExternalStore(mocks.storeRef.current.subscribe, () => selector(mocks.storeRef.current.getState())),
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

// H2 关键注入：runStallMerge 计数替身（add-only 语义：不触碰 store）。
vi.mock('@renderer/services/messageStreaming/liveTurnStallMerge', () => ({
  runStallMerge:
    (_sessionId: string) =>
    async () => {
      mocks.mergeCalls += 1
      return { attempted: true, appended: 0, updated: 0 }
    },
  planStallMerge: () => ({ targetMessageId: null, actions: [], appended: 0, updated: 0 })
}))

// messageThunk 替身：loadAgentSessionMessagesThunk 以**真实 REPLACE 语义**（messagesReceived 覆盖）落地并计数。
vi.mock('@renderer/store/thunk/messageThunk', async () => {
  const { buildAgentSessionTopicId } = await import('@renderer/utils/agentSession')
  return {
    loadAgentSessionMessagesThunk:
      (sessionId: string) => async (dispatch: (a: unknown) => unknown) => {
        mocks.replaceCalls += 1
        const topicId = buildAgentSessionTopicId(sessionId)
        const messages = mocks.historyFor[sessionId]?.() ?? []
        dispatch(newMessagesActions.messagesReceived({ topicId, messages, source: 'history-snapshot' }))
      },
    loadTopicMessagesThunk:
      (_topicId: string) => async (_dispatch: (a: unknown) => unknown) => {
        /* 本地加载替身：无写表副作用 */
      },
    setupChannelStream: () => ({ pushChunk: () => {}, complete: () => {} }),
    addChannelUserMessage: () => {}
  }
})

import AgentSessionMessages from '../AgentSessionMessages'

const SESSION = 'session-h2optimistic'
const TOPIC = `agent-session:${SESSION}`

const mk = (partial: Partial<Message> & Pick<Message, 'id' | 'role'>): Message =>
  ({
    assistantId: 'agent-a',
    topicId: TOPIC,
    createdAt: '2026-12-10T00:00:00.000Z',
    status: 'success',
    blocks: [],
    ...partial
  }) as unknown as Message

const OLD_BLOCK = 'blk-old'
const NEW_BLOCK = 'blk-new'
const uPrev = mk({ id: 'u-prev', role: 'user', blocks: ['blk-u-prev'] })
const aPrev = mk({ id: 'a-prev', role: 'assistant', blocks: [OLD_BLOCK], status: 'success' })
const uNew = mk({ id: 'u-new', role: 'user', blocks: ['blk-u-new'], createdAt: '2026-12-10T00:01:00.000Z' })
const aNew = mk({
  id: 'a-new',
  role: 'assistant',
  askId: 'u-new',
  blocks: [NEW_BLOCK],
  status: 'processing',
  createdAt: '2026-12-10T00:01:01.000Z'
})

const settle = async () => {
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 40))
  })
}

const setupEnv = () => {
  mocks.replaceCalls = 0
  mocks.mergeCalls = 0
  mocks.dirtyBy = { [SESSION]: false } // 非脏：need 仅由 !hasSynced 触发
  // 核快照尚不含本回合（send 启动窗 / 首个 REPLACE 在途的真相）
  mocks.historyFor = { [SESSION]: () => [uPrev, aPrev] }
  mocks.chunkListener = null

  const store = configureStore({ reducer: { messages: newMessagesReducer } })
  mocks.storeRef.current = store as unknown as typeof mocks.storeRef.current
  // 预置：上一回合（已在核快照）+ 本回合乐观 user/assistant（processing = 回合进行中）
  store.dispatch(newMessagesActions.messagesReceived({ topicId: TOPIC, messages: [uPrev, aPrev, uNew, aNew] }))

  Object.defineProperty(window, 'electron', {
    value: {
      ipcRenderer: { invoke: async () => [] }
    },
    configurable: true,
    writable: true
  })
  Object.defineProperty(window, 'api', {
    value: {
      ...(window as { api?: object }).api,
      agentSessionStream: {
        subscribe: async () => ({ success: true }),
        unsubscribe: async () => ({ success: true }),
        onChunk: (listener: (event: unknown) => void) => {
          mocks.chunkListener = listener
          return () => {}
        },
        isSessionDirty: async (sid: string) => ({ dirty: mocks.dirtyBy[sid] ?? false }),
        clearSessionDirty: async (sid: string) => {
          mocks.dirtyBy[sid] = false
          return { success: true }
        },
        getKernelRunningState: async () => ({ running: false, source: 'probe' })
      }
    },
    configurable: true,
    writable: true
  })
  return store
}

const readTopicMessages = (store: ReturnType<typeof setupEnv>): Message[] => {
  const st = (store.getState() as { messages: { messageIdsByTopic: Record<string, string[]>; entities: Record<string, Message> } }).messages
  return (st.messageIdsByTopic[TOPIC] ?? []).map((id) => st.entities[id]).filter((m): m is Message => !!m)
}

describe('H2：冷启动首挂载 + 回合进行中 ⇒ add-only 合并、不 REPLACE、保留乐观回合', () => {
  beforeEach(() => {
    setupEnv()
  })

  it('走 runStallMerge、不调用 REPLACE、乐观 user/assistant 保留、旧块不折叠', async () => {
    const store = mocks.storeRef.current as unknown as ReturnType<typeof setupEnv>
    render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION} />)
    await waitFor(() => expect(mocks.mergeCalls + mocks.replaceCalls).toBeGreaterThan(0))
    await settle()

    // ① 走 add-only 合并（runStallMerge），不走 REPLACE 路径
    expect(mocks.mergeCalls, '危险窗必须走 runStallMerge（add-only）').toBeGreaterThanOrEqual(1)
    expect(mocks.replaceCalls, '不得调用 loadAgentSessionMessagesThunk（整体 REPLACE）').toBe(0)

    // ② 乐观回合保留（未被 REPLACE 冲掉）
    const after = readTopicMessages(store)
    const ids = after.map((m) => m.id)
    expect(ids, '乐观 user 必须保留').toContain('u-new')
    expect(ids, '乐观 assistant 必须保留').toContain('a-new')

    // ③ 旧块不折叠进新回合（真实 coalesceTurnFragments）
    const coalesced = coalesceTurnFragments(after)
    const newCarrier = coalesced.find((m) => (m.blocks ?? []).includes(NEW_BLOCK))
    expect(newCarrier, 'NEW 块必须有承载消息').toBeTruthy()
    expect((newCarrier!.blocks ?? []).includes(OLD_BLOCK), '新回合不得折叠上一回合 OLD 块').toBe(false)
  })
})
