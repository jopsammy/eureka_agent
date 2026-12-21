/**
 * R13 D 案4 红先证（组件级）：下钻视图「工具与正文被拆成两次会话」——
 * 碎片 store（同回合多条 assistant 消息）经 AgentSessionMessages 渲染后必须是
 * **单一 assistant 消息组**（blocks 按真实时序拼接）。
 *
 * 变更档：.trae/documents/20261011_模块8_R13D_子会话工具正文分组.md。
 * 红侧（修前）：T1 断言失败——同回合 a1/a2 各自成组（两条「eureka」气泡 = 人类
 *   所见『两次会话』）。
 * 绿侧（修后）：单组 + blocks 序 ['t1','k1','k2','t2']。
 * 防过修：T2 跨 user 两回合不得合并；T3 单消息不动。
 *
 * harness 与 AgentSessionMessages.e19Banner.test.tsx 同法（jsdom 已证）：
 * 真 getGroupedMessages + 真 newMessage reducer + 受控 useTopicMessages 夹具；
 * MessageGroup 替身暴露组内 ids/blocks 供断言（与产品渲染链解耦的下游观测面）。
 */
import { act, render } from '@testing-library/react'
import type { PropsWithChildren } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import type { Message } from '@renderer/types/newMessage'

const SESSION = 'session-r13d-frag'
const TOPIC = `agent-session:${SESSION}`
// setupChannelStream mock 的 assistantMessageId（实时流 assistant 消息 id）。
const LIVE_ID = 'm'

const mocks = vi.hoisted(() => ({
  messages: [] as Array<Record<string, unknown>>,
  blocks: {} as Record<string, unknown>,
  kernelState: null as { ok: boolean; data?: Record<string, unknown> } | null,
  chunkHandlers: [] as Array<(event: Record<string, unknown>) => void>,
  agent: undefined as unknown,
  storeRef: {
    current: null as unknown as {
      dispatch: (a: unknown) => unknown
      getState: () => unknown
      subscribe: (listener: () => void) => () => void
    }
  }
}))

vi.mock('@logger', () => ({
  loggerService: {
    withContext: () => ({ info: vi.fn(), warn: vi.fn(), error: vi.fn(), debug: vi.fn(), silly: vi.fn() })
  }
}))
vi.mock('@renderer/types', () => ({ TopicType: { Chat: 'chat', Session: 'session' } }))
vi.mock('@renderer/components/ContextMenu', () => ({ default: ({ children }: PropsWithChildren) => <div>{children}</div> }))
vi.mock('@renderer/components/Icons', () => ({ LoadingIcon: () => null }))
vi.mock('@renderer/components/Scrollbar', () => ({ default: ({ children }: PropsWithChildren) => <div>{children}</div> }))
vi.mock('@renderer/hooks/agents/useAgent', () => ({ useAgent: () => ({ agent: mocks.agent, isLoading: false }) }))
vi.mock('@renderer/hooks/agents/useSession', () => ({ useSession: () => ({ session: undefined, isLoading: false }) }))
vi.mock('@renderer/hooks/useAutoLoadMore', () => ({ useAutoLoadMore: () => {} }))
vi.mock('@renderer/hooks/useMessageOperations', () => ({
  useTopicMessages: () => mocks.messages,
  useEurekaSessionId: () => null
}))
vi.mock('@renderer/hooks/useScrollPosition', () => ({
  default: () => ({ containerRef: { current: null }, handleScroll: () => {} })
}))
vi.mock('@renderer/hooks/useSettings', () => ({ useSettings: () => ({ messageNavigation: 'none' }) }))
vi.mock('@renderer/hooks/useTimer', () => ({ useTimer: () => ({ setTimeoutTimer: () => {} }) }))
vi.mock('@renderer/pages/home/Messages/MessageAnchorLine', () => ({ default: () => null }))
// MessageGroup 替身：暴露「组内消息 id 序列 + 各消息 blocks 序列」——本测试的 DOM 观测面
vi.mock('@renderer/pages/home/Messages/MessageGroup', () => ({
  default: ({ messages }: { messages: Array<{ id: string; blocks?: string[] }> }) => (
    <div
      data-testid="mg"
      data-ids={messages.map((m) => m.id).join(',')}
      data-blockids={messages.map((m) => (m.blocks || []).join('+')).join('|')}
    />
  )
}))
vi.mock('@renderer/pages/home/Messages/NarrowLayout', () => ({ default: ({ children }: PropsWithChildren) => <div>{children}</div> }))
vi.mock('@renderer/pages/home/Messages/shared', () => ({
  MessagesContainer: ({ children }: PropsWithChildren) => <div>{children}</div>,
  ScrollContainer: ({ children }: PropsWithChildren) => <div>{children}</div>
}))
vi.mock('@renderer/pages/home/Markdown/Markdown', () => ({ default: () => null }))
vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { SEND_MESSAGE: 'SEND_MESSAGE' },
  EventEmitter: { on: () => vi.fn(), emit: () => {}, off: () => {} }
}))
// 真分组函数（复用产品实现，禁镜像 mock——AGENTS §4.10 契约纪律）
vi.mock('@renderer/services/MessagesService', async () => {
  const { getGroupedMessages } = await import('@renderer/utils/messageUtils/filters')
  return { getGroupedMessages }
})
vi.mock('@renderer/store/messageBlock', () => ({
  updateOneBlock: (payload: unknown) => ({ type: 'messageBlock/updateOneBlock', payload }),
  messageBlocksSelectors: { selectEntities: () => mocks.blocks }
}))
vi.mock('@renderer/store/u6Signal', () => ({ u6SignalActions: { signalReceived: vi.fn() } }))
vi.mock('@renderer/utils/abortController', () => ({ addAbortController: () => {} }))
vi.mock('@ide-panel/governance', () => ({
  GOV_BLOCK_CLASS: 'gov-block',
  GOV_VISUAL: { accent: '#d97706', border: '#d97706', bg: 'rgba(217,119,6,0.06)' }
}))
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

vi.mock('@renderer/store/thunk/messageThunk', () => ({
  loadAgentSessionMessagesThunk: () => () => {},
  loadTopicMessagesThunk: () => () => {},
  setupChannelStream: () => ({ pushChunk: () => {}, complete: () => {}, isClosed: false, assistantMessageId: 'm' }),
  addChannelUserMessage: () => {},
  throttledBlockUpdate: vi.fn(),
  cancelThrottledBlockUpdate: vi.fn(),
  cleanupMultipleBlocks: vi.fn()
}))

import { configureStore } from '@reduxjs/toolkit'
import newMessagesReducer, { newMessagesActions } from '@renderer/store/newMessage'

import AgentSessionMessages from '../AgentSessionMessages'
import { coalesceTurnFragments } from '../turnCoalesce'

const mkMsg = (id: string, role: Message['role'], blocks: string[], createdAt: string): Message =>
  ({
    id,
    role,
    assistantId: 'agent-a',
    topicId: TOPIC,
    createdAt,
    status: 'success',
    blocks
  }) as unknown as Message

const mkBlock = (id: string, type: string, content = ''): Record<string, unknown> => ({
  id,
  messageId: 'x',
  type,
  status: 'success',
  content
})

const settle = async () => {
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 30))
  })
}

const assistantGroups = () =>
  [...document.querySelectorAll('[data-testid="mg"]')].filter((el) => !(el.getAttribute('data-ids') || '').startsWith('u'))

describe('R13 D 案4：下钻视图同回合碎片 → 单一串流（红先证）', () => {
  beforeEach(() => {
    mocks.storeRef.current = configureStore({ reducer: { messages: newMessagesReducer } }) as never
    mocks.blocks = {
      ub1: mkBlock('ub1', 'main_text', '你好'),
      t1: mkBlock('t1', 'main_text', '第一步正文'),
      k1: mkBlock('k1', 'tool'),
      k2: mkBlock('k2', 'tool'),
      t2: mkBlock('t2', 'main_text', '终稿正文')
    }
    mocks.messages = []
    mocks.kernelState = null
    mocks.chunkHandlers = []
    mocks.agent = undefined
    Object.defineProperty(window, 'api', {
      value: {
        agentSessionStream: {
          subscribe: async () => ({ success: true }),
          unsubscribe: async () => ({ success: true }),
          onChunk: (cb: (event: Record<string, unknown>) => void) => {
            mocks.chunkHandlers.push(cb)
            return () => {
              mocks.chunkHandlers = mocks.chunkHandlers.filter((h) => h !== cb)
            }
          },
          isSessionDirty: async () => ({ dirty: true }),
          clearSessionDirty: async () => ({ success: true }),
          getKernelRunningState: async () => ({ running: false, source: 'unknown' }),
          getKernelSessionState: async () => mocks.kernelState ?? { ok: false, error: 'unavailable' }
        }
      },
      configurable: true,
      writable: true
    })
  })

  // 触发一次「新活动开头」chunk（text-start）：走既有权衡链建流 + 归因（等价真实首帧）。
  const fireStartChunk = async () => {
    await act(async () => {
      for (const handler of mocks.chunkHandlers) {
        handler({ sessionId: SESSION, type: 'chunk', chunk: { type: 'text-start' } })
      }
      await new Promise((resolve) => setTimeout(resolve, 0))
    })
  }

  // 直接向真 reducer 播种消息（归因逻辑经 store.getState 读取，不依赖 useTopicMessages 夹具）。
  const seedStore = (msgs: Message[]) => {
    for (const message of msgs) {
      mocks.storeRef.current.dispatch(newMessagesActions.addMessage({ topicId: TOPIC, message }))
    }
  }
  const readStoreMessage = (id: string): (Message & { turnId?: string }) | undefined =>
    (mocks.storeRef.current.getState() as { messages: { entities: Record<string, Message> } }).messages.entities[id] as
      | (Message & { turnId?: string })
      | undefined

  it('T1【红侧】同回合两条 assistant 碎片（REPLACE 快照 + 流换代）⇒ 必须单一 assistant 消息组且 blocks 按序', async () => {
    mocks.messages = [
      mkMsg('u1', 'user', ['ub1'], '2026-10-10T17:49:01.097Z'),
      mkMsg('a1', 'assistant', ['t1', 'k1'], '2026-10-10T17:49:01.122Z'),
      mkMsg('a2', 'assistant', ['k2', 't2'], '2026-10-10T17:49:15.106Z')
    ]
    render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION} readOnly />)
    await settle()

    const groups = assistantGroups()
    expect(groups.length, '同一回合必须单条 assistant 消息（修前 = 2 条独立「会话」）').toBe(1)
    expect(groups[0].getAttribute('data-blockids'), 'blocks 按真实时序拼接（工具/正文交错单一串流）').toBe(
      't1+k1+k2+t2'
    )
  })

  it('T2【防过修】跨 user 两回合 ⇒ 不得合并（各回合独立）', async () => {
    mocks.messages = [
      mkMsg('u1', 'user', ['ub1'], '2026-10-10T17:49:01.000Z'),
      mkMsg('a1', 'assistant', ['t1'], '2026-10-10T17:49:02.000Z'),
      mkMsg('u2', 'user', ['ub1'], '2026-10-10T17:50:00.000Z'),
      mkMsg('a2', 'assistant', ['t2'], '2026-10-10T17:50:01.000Z')
    ]
    render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION} readOnly />)
    await settle()

    const groups = assistantGroups()
    expect(groups.length).toBe(2)
    expect(groups.map((g) => g.getAttribute('data-ids')).sort()).toEqual(['a1', 'a2'])
  })

  it('T3【防过修】无碎片单消息 ⇒ 原样渲染', async () => {
    mocks.messages = [
      mkMsg('u1', 'user', ['ub1'], '2026-10-10T17:49:01.000Z'),
      mkMsg('a1', 'assistant', ['t1', 'k1'], '2026-10-10T17:49:02.000Z')
    ]
    render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION} readOnly />)
    await settle()

    const groups = assistantGroups()
    expect(groups.length).toBe(1)
    expect(groups[0].getAttribute('data-blockids')).toBe('t1+k1')
  })

  // 2026-12-12 子会话模型归因与分段修复（变更档
  // .trae/documents/20261212_模块8_子会话模型归因与分段修复.md）
  it('T4【RED/GREEN】只读子会话：全局 agent.model=B、内核 model=A ⇒ 实时 assistant 归因到内核 A', async () => {
    mocks.agent = { model: 'model-B' }
    mocks.kernelState = {
      ok: true,
      data: { session_id: SESSION, state: 'idle', model: { provider: 'provider-A', model_id: 'model-A' } }
    }
    const live = {
      ...mkMsg(LIVE_ID, 'assistant', ['t2'], '2026-12-12T00:00:03.000Z'),
      model: { id: 'model-B', provider: 'provider-B', name: '', group: '' },
      modelId: 'model-B'
    } as unknown as Message
    seedStore([mkMsg('u1', 'user', ['ub1'], '2026-12-12T00:00:01.000Z'), live])

    render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION} readOnly />)
    await settle()
    await fireStartChunk()
    await settle()

    const liveNow = readStoreMessage(LIVE_ID)
    expect(liveNow?.modelId, '实时 assistant 的 modelId 必须归因到核模型 A（修前 = 全局 model-B）').toBe('model-A')
    expect(liveNow?.model?.id, '头像取 model.id ⇒ 必须等于核模型 A').toBe('model-A')
    expect(liveNow?.model?.provider, '展示 provider 归因到内核 provider（dict 形状）').toBe('provider-A')
  })

  it('T5【RED/GREEN】内核 running + 同回合 opener（seq > run_start_seq）⇒ 实时消息补 turnId 且由 turnCoalesce 合并为一段', async () => {
    // 同回合校验数据：opener user id = prev.turnId，seq=10；核 run_start_seq=8（opener 在 run 起点之后）。
    mocks.kernelState = {
      ok: true,
      data: {
        session_id: SESSION,
        state: 'busy',
        run_start_seq: 8,
        model: { provider: 'provider-A', model_id: 'model-A' }
      }
    }
    const opener = {
      ...mkMsg('turn-1', 'user', ['ub1'], '2026-12-12T00:00:01.000Z'),
      seq: 10
    } as unknown as Message
    const prev = {
      ...mkMsg('prev', 'assistant', ['t1'], '2026-12-12T00:00:02.000Z'),
      turnId: 'turn-1'
    } as unknown as Message
    const live = {
      ...mkMsg(LIVE_ID, 'assistant', ['t2'], '2026-12-12T00:00:03.000Z'),
      model: { id: 'model-A', provider: 'provider-A', name: '', group: '' },
      modelId: 'model-A'
    } as unknown as Message
    seedStore([opener, prev, live])

    render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION} readOnly />)
    await settle()
    await fireStartChunk()
    await settle()

    const prevNow = readStoreMessage('prev')
    const liveNow = readStoreMessage(LIVE_ID)
    expect(liveNow?.turnId, '同回合（opener.seq > run_start_seq）实时消息必须补前一条 assistant 的 turnId').toBe(
      'turn-1'
    )
    // 用既有 turnCoalesce 逻辑断言：同 turnId 的 assistant 碎片合并为一段（消除「多开一段」）。
    const merged = coalesceTurnFragments([prevNow!, liveNow!])
    expect(merged.length, '同回合（同 turnId）assistant 碎片必须合并为一段').toBe(1)
    expect(merged[0].id).toBe('prev')
  })

  it('T6【RED/GREEN 负例】内核 running 但 run_start_seq > 最后 user seq（自主回合无新 user）⇒ 实时消息不补 turnId（防跨回合错并）', async () => {
    // 误挂场景：run_start_seq=20 晚于旧 opener（seq=10）⇒ 旧 opener 不属于本轮 run，
    // 未硬化实现会把新回合实时消息补挂到上一回合（turnId='turn-1'）导致跨回合折叠。
    mocks.kernelState = {
      ok: true,
      data: {
        session_id: SESSION,
        state: 'busy',
        run_start_seq: 20,
        model: { provider: 'provider-A', model_id: 'model-A' }
      }
    }
    const opener = {
      ...mkMsg('turn-1', 'user', ['ub1'], '2026-12-12T00:00:01.000Z'),
      seq: 10
    } as unknown as Message
    const prev = {
      ...mkMsg('prev', 'assistant', ['t1'], '2026-12-12T00:00:02.000Z'),
      turnId: 'turn-1'
    } as unknown as Message
    const live = {
      ...mkMsg(LIVE_ID, 'assistant', ['t2'], '2026-12-12T00:00:03.000Z'),
      model: { id: 'model-A', provider: 'provider-A', name: '', group: '' },
      modelId: 'model-A'
    } as unknown as Message
    seedStore([opener, prev, live])

    render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION} readOnly />)
    await settle()
    await fireStartChunk()
    await settle()

    const prevNow = readStoreMessage('prev')
    const liveNow = readStoreMessage(LIVE_ID)
    expect(liveNow?.turnId, '自主回合（opener.seq <= run_start_seq）必须不补 turnId（宁可多开一段）').toBeUndefined()
    // 未补 turnId ⇒ coalesce 仍为两段（prev 带 turnId、live 无），不得跨回合折叠。
    const merged = coalesceTurnFragments([prevNow!, liveNow!])
    expect(merged.length, '未补 turnId 时不得跨回合折叠（仍两段）').toBe(2)
  })
})
