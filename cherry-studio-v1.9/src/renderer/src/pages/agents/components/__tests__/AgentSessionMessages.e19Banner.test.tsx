/**
 * E19（T9-J.3）通道A红侧 A5——面③ historyStateByTopic UI 消费点（unavailable 显式提示条）。
 *
 * 变更档：.trae/documents/20260928_模块0_E19会话来源归一与委派区.md（第三章 A6→修复③）。
 * 红锚（J.1 §一 面③）：三值信封（newMessage.ts historyStateByTopic，T9-B.2 落地 +
 * threeValue.test.ts 钉定）在 store 层完整，但全仓组件消费点 = 0 → unavailable
 * 兑现为静默空白（「点进去空白」人类活测现象③）。
 *
 * 落点 = AgentSessionMessages.tsx（thunk dispatch 点 :141、消息区宿主，主线程裁决①
 * 纳入本批文件域）。banner 契约：
 * - unavailable → data-testid=history-unavailable-banner + reason 映射文案 + since + 重试（非 readOnly）；
 * - 重试 → 重 dispatch loadAgentSessionMessagesThunk；
 * - 权威 REPLACE（messagesReceived source='history-snapshot'）→ store 清标记 → banner 消失（自愈）。
 *
 * harness 与 snapshotLoop.test.tsx 同法：真 newMessage reducer + useSyncExternalStore
 * 订阅语义；thunk 行为替身仅计数。文案为内联中文（裁决②口径：不动 locales）。
 */
import { act, render } from '@testing-library/react'
import type { PropsWithChildren } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { configureStore } from '@reduxjs/toolkit'
import newMessagesReducer, { newMessagesActions } from '@renderer/store/newMessage'

const SESSION = 'session-e19-banner'
const TOPIC = `agent-session:${SESSION}`

const mocks = vi.hoisted(() => ({
  loadAgentSessionCalls: [] as string[],
  storeRef: {
    current: null as unknown as {
      dispatch: (a: unknown) => unknown
      getState: () => unknown
      subscribe: (listener: () => void) => () => void
    }
  }
}))

// ---- 组件重依赖 mock（与 snapshotLoop.test.tsx 同面） ----
vi.mock('@logger', () => ({
  loggerService: {
    withContext: () => ({ info: vi.fn(), warn: vi.fn(), error: vi.fn(), debug: vi.fn(), silly: vi.fn() })
  }
}))
vi.mock('@renderer/types', () => ({
  TopicType: { Chat: 'chat', Session: 'session' }
}))
vi.mock('@renderer/components/ContextMenu', () => ({ default: ({ children }: PropsWithChildren) => <div>{children}</div> }))
vi.mock('@renderer/components/Icons', () => ({ LoadingIcon: () => null }))
vi.mock('@renderer/components/Scrollbar', () => ({ default: ({ children }: PropsWithChildren) => <div>{children}</div> }))
vi.mock('@renderer/hooks/agents/useAgent', () => ({ useAgent: () => ({ agent: undefined, isLoading: false }) }))
vi.mock('@renderer/hooks/agents/useSession', () => ({ useSession: () => ({ session: undefined, isLoading: false }) }))
vi.mock('@renderer/hooks/useAutoLoadMore', () => ({ useAutoLoadMore: () => {} }))
vi.mock('@renderer/hooks/useMessageOperations', () => {
  const emptyMessages: unknown[] = []
  return { useTopicMessages: () => emptyMessages }
})
vi.mock('@renderer/hooks/useScrollPosition', () => ({
  default: () => ({ containerRef: { current: null }, handleScroll: () => {} })
}))
vi.mock('@renderer/hooks/useSettings', () => ({ useSettings: () => ({ messageNavigation: 'none' }) }))
vi.mock('@renderer/hooks/useTimer', () => ({ useTimer: () => ({ setTimeoutTimer: () => {} }) }))
vi.mock('@renderer/pages/home/Messages/MessageAnchorLine', () => ({ default: () => null }))
vi.mock('@renderer/pages/home/Messages/MessageGroup', () => ({ default: () => null }))
vi.mock('@renderer/pages/home/Messages/NarrowLayout', () => ({ default: ({ children }: PropsWithChildren) => <div>{children}</div> }))
vi.mock('@renderer/pages/home/Messages/shared', () => ({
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
vi.mock('@ide-panel/governance', () => ({
  GOV_BLOCK_CLASS: 'gov-block',
  GOV_VISUAL: { accent: '#d97706', border: '#d97706', bg: 'rgba(217,119,6,0.06)' }
}))
vi.mock('antd', () => ({ Spin: () => null }))
vi.mock('lucide-react', () => ({
  ChevronDown: () => null,
  ChevronRight: () => null,
  ShieldCheck: () => null
}))
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key }),
  initReactI18next: { type: '3rdParty', init: vi.fn() },
  Trans: ({ children }: PropsWithChildren) => children
}))

// ---- mock store：真 newMessagesReducer + useSyncExternalStore 订阅语义 ----
vi.mock('@renderer/store', async () => {
  const React = await import('react')
  return {
    useAppDispatch: () => mocks.storeRef.current.dispatch,
    useAppSelector: (selector: (state: unknown) => unknown) =>
      React.useSyncExternalStore(mocks.storeRef.current.subscribe, () =>
        selector(mocks.storeRef.current.getState())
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

// ---- thunk 行为替身：loadAgentSessionMessagesThunk 仅计数（重试断言点） ----
vi.mock('@renderer/store/thunk/messageThunk', () => ({
  loadAgentSessionMessagesThunk:
    (sessionId: string) => () => {
      mocks.loadAgentSessionCalls.push(sessionId)
    },
  loadTopicMessagesThunk: () => () => {},
  setupChannelStream: () => ({ pushChunk: () => {}, complete: () => {} }),
  addChannelUserMessage: () => {}
}))

import AgentSessionMessages from '../AgentSessionMessages'

const createTestStore = () => configureStore({ reducer: { messages: newMessagesReducer } })

const settle = async () => {
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 30))
  })
}

describe('AgentSessionMessages E19 history 不可用显式提示条（A5）', () => {
  beforeEach(() => {
    mocks.loadAgentSessionCalls = []
    mocks.storeRef.current = createTestStore() as never

    Object.defineProperty(window, 'api', {
      value: {
        agentSessionStream: {
          subscribe: async () => ({ success: true }),
          unsubscribe: async () => ({ success: true }),
          onChunk: () => () => {},
          isSessionDirty: async () => ({ dirty: true }),
          clearSessionDirty: async () => ({ success: true })
        }
      },
      configurable: true,
      writable: true
    })
  })

  it('store 预置 unavailable（mapping-missing）→ banner 在场 + reason 文案在场 + 重试可点', async () => {
    // 活测现象映射：核不可达/映射缺失 → GetHistory 失败 → markHistoryUnavailable 置标
    //（真 reducer 落标，非 mock 直改 state）——组件必须显式呈现而非静默空白
    ;(mocks.storeRef.current as never as { dispatch: (a: unknown) => unknown }).dispatch(
      newMessagesActions.markHistoryUnavailable({ topicId: TOPIC, reason: 'mapping-missing' })
    )

    render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION} />)
    await settle()

    // 初始同步：dirty → loadAgentSessionMessagesThunk 一次
    expect(mocks.loadAgentSessionCalls).toEqual([SESSION])

    // 红归因锚（未修复时）：historyStateByTopic 组件消费点 = 0 ——
    // banner 元素不存在，getByTestId 抛错（J.1 §一 面③静态缺陷直证）
    expect(document.querySelector('[data-testid="history-unavailable-banner"]')).not.toBeNull()
    expect(document.body.textContent).toContain('会话映射缺失')

    // 重试：点击 banner 内重试按钮 → 重 dispatch loadAgentSessionMessagesThunk
    const retry = document.querySelector<HTMLButtonElement>('[data-testid="history-unavailable-retry"]')
    expect(retry).not.toBeNull()
    await act(async () => {
      retry!.click()
    })
    expect(mocks.loadAgentSessionCalls).toEqual([SESSION, SESSION])
  })

  it('自愈（分支a）：权威 REPLACE（history-snapshot）清标记 → banner 消失', async () => {
    const store = mocks.storeRef.current as never as { dispatch: (a: unknown) => unknown }
    store.dispatch(newMessagesActions.markHistoryUnavailable({ topicId: TOPIC, reason: 'kernel-unreachable' }))

    render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION} />)
    await settle()
    expect(document.querySelector('[data-testid="history-unavailable-banner"]')).not.toBeNull()

    // 核恢复后重试成功：thunk 权威写表 → messagesReceived(source='history-snapshot')
    // → reducer 清除标记（newMessage.ts:156-158 既有自愈路径）
    await act(async () => {
      store.dispatch(newMessagesActions.messagesReceived({ topicId: TOPIC, messages: [], source: 'history-snapshot' }))
    })

    expect(document.querySelector('[data-testid="history-unavailable-banner"]')).toBeNull()
  })

  it('ok 态（无标记）无提示条——默认渲染不受消费点接入影响', async () => {
    render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION} />)
    await settle()

    expect(document.querySelector('[data-testid="history-unavailable-banner"]')).toBeNull()
  })

  it('session-gone：核侧历史已不存在 → 明确文案 + 无重试按钮（死指针不诱导狂点）', async () => {
    // 语义：mapping 在、核 GET /message 回 404 ⇒ 核侧会话已不存在。对死指针重试无意义，
    // 必须显式告知「已不存在」并撤掉重试按钮；本地历史仍保留（不 REPLACE 清空）。
    ;(mocks.storeRef.current as never as { dispatch: (a: unknown) => unknown }).dispatch(
      newMessagesActions.markHistoryUnavailable({ topicId: TOPIC, reason: 'session-gone' })
    )

    render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION} />)
    await settle()

    expect(document.querySelector('[data-testid="history-unavailable-banner"]')).not.toBeNull()
    expect(document.body.textContent).toContain('该会话的核侧历史已不存在（内核中已找不到该会话）')
    expect(document.querySelector('[data-testid="history-unavailable-retry"]')).toBeNull()
  })

  it('反向护栏 fetch-error：仍存在重试按钮（session-gone 抑制不得波及可恢复原因）', async () => {
    ;(mocks.storeRef.current as never as { dispatch: (a: unknown) => unknown }).dispatch(
      newMessagesActions.markHistoryUnavailable({ topicId: TOPIC, reason: 'fetch-error' })
    )

    render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION} />)
    await settle()

    expect(document.querySelector('[data-testid="history-unavailable-banner"]')).not.toBeNull()
    expect(document.querySelector('[data-testid="history-unavailable-retry"]')).not.toBeNull()
  })
})
