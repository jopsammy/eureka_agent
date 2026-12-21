/**
 * P5 renderer 收窄 · 叶 D（2026-11-22）：组列表数组引用稳定 —— 红先证（两跑制）。
 *
 * 冻结证据（P5 `B_render`）：终态块同步 commit ≈300ms，开销落在 react-dom 提交 + react 元素创建；
 * 块实体表每次更新换引用 ⇒ `groupedMessages` 重算 ⇒ 即使每组数组被 reconciled 复用，
 * `entries.map` 仍产出新**外层**数组。本用例钉住两件事：
 *   1) 外层数组引用稳定：本次 entries 与上一轮逐项相同（同 key + 同组数组）⇒ 返回上一轮数组本体；
 *      对照臂 `__st2_ablate_a2 === true` ⇒ 旧行为，引用必变；
 *      回滚臂 `__eureka_p5_render_narrow === false` ⇒ 返回 reconciled 新数组（P5 前行为）。
 *   2) 集成：更新一组内子代理块 status ⇒ 未变更组不 re-render（render counter）；
 *      对照臂（ablate）⇒ 两组都 re-render（旧行为必红）。
 *
 * 观测面：MessageGroup 替身 render counter（按组首消息 id）+ `stabilizeGroupedEntries` 返回引用。
 * 覆盖基线：块状态展示由组内 `MessageBlockRenderer` 按本消息 block ids 窄化订阅
 * （MessageMenubar / MessageOutline 同口径）——父列表不驱动块状态，故块 status 更新
 * 不要求父列表重建组数组。
 *
 * mock 纪律：`@renderer/` alias 形式、导出面完整、无 importOriginal（AGENTS.md §4.8）。
 */
import { act, render, waitFor } from '@testing-library/react'
import type { PropsWithChildren } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { configureStore } from '@reduxjs/toolkit'
import newMessagesReducer, { newMessagesActions } from '@renderer/store/newMessage'
import { messageBlocksSlice } from '@renderer/store/messageBlock'
import type { Message, MessageBlock } from '@renderer/types/newMessage'
import { MessageBlockType } from '@renderer/types/newMessage'

const mocks = vi.hoisted(() => ({
  messages: [] as Message[],
  renders: {} as Record<string, number>,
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
// messageBlock 真实值引用 WEB_SEARCH_SOURCE（§4.8 导出面完整性）
vi.mock('@renderer/types', () => ({
  TopicType: { Chat: 'chat', Session: 'session' },
  WEB_SEARCH_SOURCE: {}
}))
vi.mock('@renderer/components/ContextMenu', () => ({ default: ({ children }: PropsWithChildren) => children }))
vi.mock('@renderer/components/Icons', () => ({ LoadingIcon: () => null }))
vi.mock('@renderer/hooks/agents/useAgent', () => ({ useAgent: () => ({ agent: undefined, isLoading: false }) }))
vi.mock('@renderer/hooks/agents/useSession', () => ({ useSession: () => ({ session: undefined, isLoading: false }) }))
vi.mock('@renderer/hooks/useAutoLoadMore', () => ({ useAutoLoadMore: () => {} }))
// 原始消息面固定（块更新不改消息本身——与生产一致）
vi.mock('@renderer/hooks/useMessageOperations', () => ({ useTopicMessages: () => mocks.messages }))
vi.mock('@renderer/hooks/useScrollPosition', () => ({
  default: () => ({ containerRef: { current: null }, handleScroll: () => {} })
}))
vi.mock('@renderer/hooks/useSettings', () => ({ useSettings: () => ({ messageNavigation: 'none' }) }))
vi.mock('@renderer/hooks/useTimer', () => ({ useTimer: () => ({ setTimeoutTimer: () => {} }) }))
vi.mock('@renderer/pages/home/Messages/MessageAnchorLine', () => ({ default: () => null }))
// 观测面：MessageGroup 替身 = 真实 memo 语义 + 按组首消息 id 计 render 次数
vi.mock('@renderer/pages/home/Messages/MessageGroup', async () => {
  const React = await import('react')
  const CountingGroup = React.memo(({ messages }: { messages: Array<Message & { index: number }> }) => {
    const key = messages[0]?.id ?? '∅'
    mocks.renders[key] = (mocks.renders[key] ?? 0) + 1
    return <div data-group-id={key} />
  })
  return { default: CountingGroup }
})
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
// 分组塑形（fixture 塑形，非被测面）：assistant+askId / role+id（与 filters.getGroupedMessages 同键公式）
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

vi.mock('@renderer/store/thunk/messageThunk', () => ({
  loadAgentSessionMessagesThunk: () => async () => {},
  loadTopicMessagesThunk: () => async () => {},
  setupChannelStream: () => ({ pushChunk: () => {}, complete: () => {}, error: () => {} }),
  addChannelUserMessage: () => {},
  throttledBlockUpdate: vi.fn(),
  cancelThrottledBlockUpdate: vi.fn(),
  cleanupMultipleBlocks: vi.fn()
}))

import { clearInitialSyncForTest, exchangeGuard, resetNavDigestForTest } from '@renderer/services/subagent/sessionFlowIdempotency'
import { upsertOneBlock } from '@renderer/store/messageBlock'

import AgentSessionMessages, { stabilizeGroupedEntries } from '../AgentSessionMessages'

const SESSION = 'session-p5-narrow'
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

const mkMsg = (id: string, role: 'user' | 'assistant', blocks: string[], askId?: string): Message =>
  ({
    id,
    role,
    assistantId: 'agent-a',
    topicId: TOPIC,
    createdAt: `2026-11-22T10:00:0${blocks.length}.000Z`,
    status: 'success',
    blocks,
    ...(askId ? { askId } : {})
  }) as Message

const mkBlock = (id: string, messageId: string, type: MessageBlockType, status?: string): MessageBlock =>
  ({
    id,
    messageId,
    type,
    createdAt: '2026-11-22T10:00:00.000Z',
    status: status ?? 'success',
    ...(type === MessageBlockType.MAIN_TEXT ? { content: 'text-' + id } : {})
  }) as MessageBlock

const U1 = mkMsg('u1', 'user', ['b-u1'])
const A1 = mkMsg('a1', 'assistant', ['b-sub', 'b-text'], 'turn-1')
const B_U1 = mkBlock('b-u1', 'u1', MessageBlockType.MAIN_TEXT)
const B_SUB_RUNNING = mkBlock('b-sub', 'a1', MessageBlockType.SUBAGENT, 'running')
const B_TEXT = mkBlock('b-text', 'a1', MessageBlockType.MAIN_TEXT)

const setupEnv = () => {
  mocks.renders = {}
  mocks.messages = [U1, A1]
  exchangeGuard.clear()
  resetNavDigestForTest()
  clearInitialSyncForTest()
  const store = makeStore()
  mocks.storeRef.current = store as never
  store.dispatch(upsertOneBlock(B_U1))
  store.dispatch(upsertOneBlock(B_SUB_RUNNING))
  store.dispatch(upsertOneBlock(B_TEXT))
  store.dispatch(newMessagesActions.addMessage({ topicId: TOPIC, message: U1 }))
  store.dispatch(newMessagesActions.addMessage({ topicId: TOPIC, message: A1 }))
  Object.defineProperty(window, 'api', {
    value: {
      ...(window as { api?: object }).api,
      agentSessionStream: {
        subscribe: async (sessionId: string) => ({ success: true, sessionId }),
        unsubscribe: async () => ({ success: true }),
        onChunk: () => () => {},
        isSessionDirty: async () => ({ dirty: false }),
        clearSessionDirty: async () => ({ success: true })
      }
    },
    configurable: true,
    writable: true
  })
}

const updateSubagentStatus = (status: string) => {
  const store = mocks.storeRef.current as unknown as TestStore
  act(() => {
    store.dispatch(upsertOneBlock({ ...B_SUB_RUNNING, status } as MessageBlock))
  })
}

describe('P5-A 组列表外层数组引用稳定（纯判据，红先证）', () => {
  const msg = (id: string): Message & { index: number } =>
    ({ ...mkMsg(id, 'assistant', ['blk-' + id], 'turn'), index: 0 }) as Message & { index: number }

  let saved: unknown
  beforeEach(() => {
    saved = (globalThis as Record<string, unknown>).__eureka_p5_render_narrow
    delete (globalThis as Record<string, unknown>).__eureka_p5_render_narrow
    delete (globalThis as Record<string, unknown>).__st2_ablate_a2
  })

  it('GREEN：入口新对象但逻辑等值 ⇒ 返回上一轮数组本体（引用稳定）', () => {
    const first = stabilizeGroupedEntries(
      [
        ['g1', [msg('m1')]],
        ['g2', [msg('m2')]]
      ],
      [],
      false
    )
    const next = stabilizeGroupedEntries(
      [
        ['g1', [{ ...msg('m1') }]],
        ['g2', [{ ...msg('m2') }]]
      ],
      first,
      false
    )
    expect(next).toBe(first)
  })

  it('RED 对照臂：__st2_ablate_a2=true ⇒ 旧行为返回新数组（引用必变）', () => {
    const a = stabilizeGroupedEntries(
      [
        ['g1', [msg('m1')]],
        ['g2', [msg('m2')]]
      ],
      [],
      true
    )
    const b = stabilizeGroupedEntries(
      [
        ['g1', [{ ...msg('m1') }]],
        ['g2', [{ ...msg('m2') }]]
      ],
      a,
      true
    )
    expect(b).not.toBe(a)
  })

  it('回滚臂：__eureka_p5_render_narrow === false ⇒ 返回新数组（P5 前行为）', () => {
    ;(globalThis as Record<string, unknown>).__eureka_p5_render_narrow = false
    const first = stabilizeGroupedEntries(
      [
        ['g1', [msg('m1')]],
        ['g2', [msg('m2')]]
      ],
      [],
      false
    )
    const next = stabilizeGroupedEntries(
      [
        ['g1', [{ ...msg('m1') }]],
        ['g2', [{ ...msg('m2') }]]
      ],
      first,
      false
    )
    expect(next).not.toBe(first)
    ;(globalThis as Record<string, unknown>).__eureka_p5_render_narrow = saved
  })

  it('组内容真变化（blocks id 变化）⇒ 必须返回新数组（不得恒等短路）', () => {
    const first = stabilizeGroupedEntries([['g1', [msg('m1')]]], [], false)
    const changedMsg = { ...msg('m1'), blocks: ['blk-other'] } as Message & { index: number }
    const next = stabilizeGroupedEntries([['g1', [changedMsg]]], first, false)
    expect(next).not.toBe(first)
  })
})

describe('P5-A 集成：子代理块 status 更新 ⇒ 未变更组不 re-render', () => {
  beforeEach(() => {
    setupEnv()
    delete (globalThis as Record<string, unknown>).__st2_ablate_a2
    delete (globalThis as Record<string, unknown>).__eureka_p5_render_narrow
  })

  it('GREEN（narrow 默认）：块 status 更新 ⇒ 两组 render 计数不变', async () => {
    render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION} />)
    await waitFor(() => expect(mocks.renders['u1']).toBeGreaterThanOrEqual(1))
    await settle()
    expect(mocks.renders['a1']).toBeGreaterThanOrEqual(1)
    const before = { ...mocks.renders }

    updateSubagentStatus('done')
    await settle()

    expect(mocks.renders['u1'], '未变更组不得 re-render').toBe(before['u1'])
    expect(mocks.renders['a1'], '块内容由组内按 id 读 store，组数组不必重建').toBe(before['a1'])
  })

  it('RED 对照臂（__st2_ablate_a2=true）：旧行为 ⇒ 两组都 re-render', async () => {
    ;(globalThis as Record<string, unknown>).__st2_ablate_a2 = true
    try {
      render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION} />)
      await waitFor(() => expect(mocks.renders['u1']).toBeGreaterThanOrEqual(1))
      await settle()
      expect(mocks.renders['a1']).toBeGreaterThanOrEqual(1)
      const before = { ...mocks.renders }

      updateSubagentStatus('done')
      await settle()

      expect(mocks.renders['u1'], '旧行为：每组数组新建 ⇒ memo 击穿').toBe(before['u1']! + 1)
      expect(mocks.renders['a1'], '旧行为：每组数组新建 ⇒ memo 击穿').toBe(before['a1']! + 1)
    } finally {
      delete (globalThis as Record<string, unknown>).__st2_ablate_a2
    }
  })
})
