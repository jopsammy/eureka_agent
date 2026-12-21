/**
 * 2026-11-16 会话列表翻页修复 —— Sessions 通道面（footer 四态 + onScroll 阈值触发）。
 *
 * 变更档：.trae/documents/20261116_模块0_会话列表翻页修复.md
 * 背景（dev-58 实证）：左栏首屏 20 行 / total=2374，滚到底不发 offset=20 请求、无显式翻页入口。
 * 修后契约：
 *   ① 滚动通道 = DraggableVirtualList onScroll（保留 100px 阈值 + 150ms 节流）；
 *   ② 显式通道 = footer「加载更多（已显示 n / 共 total）」，isLoadingMore 禁用并显示加载态；
 *      无更多时显示「已全部加载」；
 *   ③ 首屏不足一屏自动补页保留（本文件不覆盖该既有行为，见 Sessions 既有资产）。
 *
 * 方法论（AGENTS §4.8）：vi.mock 一律 @renderer/ alias；mock 导出面按 Sessions.tsx 真实导入面补齐；
 * 无 importOriginal；虚拟列表降级为平铺渲染（本文件关注翻页交互面，不关注虚拟化几何）。
 */
import { fireEvent, render, screen } from '@testing-library/react'
import type { PropsWithChildren } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import type { AgentSessionEntity } from '@renderer/types'
import Sessions from '../Sessions'

type SessionsState = {
  sessions: AgentSessionEntity[]
  total: number
  isLoading: boolean
  error: unknown
  deleteSession: (id: string) => Promise<boolean>
  hasMore: boolean
  loadMore: () => void
  isLoadingMore: boolean
  isValidating: boolean
  reload: () => Promise<void>
  reorderSessions: (list: AgentSessionEntity[]) => Promise<void>
}

const mocks = vi.hoisted(() => ({
  loadMore: vi.fn(),
  reload: vi.fn(async () => undefined),
  deleteSession: vi.fn(async () => true),
  reorderSessions: vi.fn(async () => undefined),
  dispatch: vi.fn(),
  listChannels: vi.fn(async () => ({ data: [] as Array<{ sessionId?: string; type?: string }> })),
  sessionsState: {
    sessions: [] as AgentSessionEntity[],
    total: 0,
    isLoading: false,
    error: undefined as unknown,
    deleteSession: vi.fn(),
    hasMore: false,
    loadMore: vi.fn(),
    isLoadingMore: false,
    isValidating: false,
    reload: vi.fn(),
    reorderSessions: vi.fn()
  } as SessionsState,
  listProps: null as null | { onScroll?: (el?: HTMLDivElement | null) => void; children?: React.ReactNode }
}))

vi.mock('@renderer/hooks/agents/useSessions', () => ({
  useSessions: () => mocks.sessionsState
}))

vi.mock('@renderer/hooks/agents/useAgent', () => ({
  useAgent: () => ({ agent: undefined, isLoading: false })
}))

vi.mock('@renderer/hooks/agents/useAgentClient', () => ({
  useAgentClient: () => ({ listChannels: mocks.listChannels })
}))

vi.mock('@renderer/hooks/agents/useCreateDefaultSession', () => ({
  useCreateDefaultSession: () => ({ createDefaultSession: vi.fn(), creatingSession: false })
}))

vi.mock('@renderer/hooks/agents/useDelegatedSessions', () => ({
  useDelegatedSessions: () => ({ delegatedSessions: [] })
}))

vi.mock('@renderer/hooks/agents/useRunningDelegatedSessions', () => ({
  useRunningDelegatedSessions: () => new Set<string>()
}))

vi.mock('@renderer/hooks/useRuntime', () => ({
  useRuntime: () => ({ chat: { activeSessionIdMap: {} } })
}))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT' },
  EventEmitter: { on: vi.fn(() => vi.fn()), emit: vi.fn() }
}))

vi.mock('@renderer/services/subagent/subagentSpec', () => ({
  resolveIdentity: () => ({ role: 'task', meta: { displayName: 'task' } })
}))

vi.mock('@renderer/services/subagent/subagentBatch', () => ({
  collapseDelegationSections: () => [],
  DEFAULT_DELEGATION_WINDOW_LIMIT: 6
}))

vi.mock('@renderer/services/subagent/subagentTree', () => ({
  buildLayeredDelegation: () => ({ doc: { nodes: [] } })
}))

vi.mock('@renderer/services/subagent/subagentVisual', () => ({
  accentForRole: () => '#888888',
  iconForRole: () => () => null,
  isGovernanceVisual: () => false,
  roleOfSubagent: () => 'task'
}))

vi.mock('@renderer/store', () => ({
  useAppDispatch: () => mocks.dispatch
}))

vi.mock('@renderer/store/newMessage', () => ({
  newMessagesActions: { setTopicFulfilled: vi.fn(() => ({ type: 'test/setTopicFulfilled' })) }
}))

vi.mock('@renderer/store/runtime', () => ({
  setActiveSessionIdAction: vi.fn((payload: unknown) => ({ type: 'runtime/setActiveSessionId', payload }))
}))

vi.mock('@renderer/utils/agentSession', () => ({
  buildAgentSessionTopicId: (sessionId: string) => `agent-session:${sessionId}`
}))

vi.mock('@renderer/utils/error', () => ({
  formatErrorMessage: (error: unknown) => (error instanceof Error ? error.message : String(error))
}))

vi.mock('@renderer/components/AddButton', () => ({
  default: ({ children, onClick, disabled }: PropsWithChildren<{ onClick?: () => void; disabled?: boolean }>) => (
    <button type="button" onClick={onClick} disabled={disabled}>
      {children}
    </button>
  )
}))

vi.mock('@renderer/components/RunningPulse', () => ({
  default: () => <span />
}))

// 虚拟列表降级为平铺渲染 + footer 原样渲染（并捕获 onScroll 透传面）
vi.mock('@renderer/components/DraggableList/virtual-list', () => ({
  default: ({
    list,
    header,
    footer,
    onScroll,
    children
  }: {
    list: AgentSessionEntity[]
    header?: React.ReactNode
    footer?: React.ReactNode
    onScroll?: (el?: HTMLDivElement | null) => void
    children: (item: AgentSessionEntity) => React.ReactNode
  }) => {
    mocks.listProps = { onScroll, children: footer }
    return (
      <div data-testid="virtual-list-stub">
        {header}
        {list.map((item) => (
          <div key={item.id}>{children(item)}</div>
        ))}
        {footer}
      </div>
    )
  }
}))

vi.mock('../SessionItem', () => ({
  default: ({ session }: { session: AgentSessionEntity }) => (
    <div data-testid={`session-item-${session.id}`}>{session.name ?? session.id}</div>
  )
}))

vi.mock('framer-motion', () => ({
  motion: { div: ({ children }: PropsWithChildren) => <div>{children}</div> }
}))

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key }),
  initReactI18next: { type: '3rdParty', init: vi.fn() }
}))

const makeSessions = (count: number): AgentSessionEntity[] =>
  Array.from({ length: count }, (_, i) => ({
    id: `session-${i + 1}`,
    agent_id: 'agent-a',
    name: `会话 ${i + 1}`,
    created_at: '2026-11-16T00:00:00.000Z',
    updated_at: '2026-11-16T00:00:00.000Z'
  })) as unknown as AgentSessionEntity[]

beforeEach(() => {
  mocks.loadMore = vi.fn()
  mocks.reload.mockClear()
  mocks.deleteSession.mockClear()
  mocks.reorderSessions.mockClear()
  mocks.listProps = null
  Object.assign(mocks.sessionsState, {
    sessions: makeSessions(20),
    total: 2374,
    isLoading: false,
    error: undefined,
    deleteSession: mocks.deleteSession,
    hasMore: true,
    loadMore: mocks.loadMore,
    isLoadingMore: false,
    isValidating: false,
    reload: mocks.reload,
    reorderSessions: mocks.reorderSessions
  })
})

describe('Sessions 翻页 footer（2026-11-16 会话列表翻页修复）', () => {
  it('hasMore：footer 按钮显式可点，文案含「已显示 20 / 共 2374」，点击调 loadMore', () => {
    render(<Sessions agentId="agent-a" />)

    // 器械自检：footer 真的渲染进列表容器（否则后续断言无意义）
    expect(screen.getByTestId('sessions-load-more-footer')).toBeInTheDocument()

    const button = screen.getByTestId('sessions-load-more')
    expect(button).toHaveTextContent('加载更多（已显示 20 / 共 2374）')
    expect(button).not.toBeDisabled()

    fireEvent.click(button)
    expect(mocks.loadMore).toHaveBeenCalledTimes(1)
  })

  it('isLoadingMore：按钮禁用 + 加载态（不得重复触发翻页）', () => {
    mocks.sessionsState.isLoadingMore = true
    render(<Sessions agentId="agent-a" />)

    const button = screen.getByTestId('sessions-load-more')
    expect(button).toBeDisabled()
    expect(button).toHaveAttribute('aria-busy', 'true')
    expect(button).toHaveTextContent('加载中…')

    fireEvent.click(button)
    expect(mocks.loadMore, '禁用态点击不得触发翻页').not.toHaveBeenCalled()
  })

  it('无更多：显示「已全部加载」，不再渲染翻页按钮', () => {
    mocks.sessionsState.hasMore = false
    mocks.sessionsState.sessions = makeSessions(2374)
    render(<Sessions agentId="agent-a" />)

    expect(screen.getByTestId('sessions-load-more-exhausted')).toHaveTextContent('已全部加载')
    expect(screen.queryByTestId('sessions-load-more')).not.toBeInTheDocument()
  })

  it('滚动通道：onScroll 透传给虚拟列表；接近底部（<100px）触发 loadMore', () => {
    render(<Sessions agentId="agent-a" />)

    // 器械自检：onScroll 真的到达虚拟列表（修前只有 mount 手工 addEventListener，无此 prop）
    const onScroll = mocks.listProps?.onScroll
    expect(onScroll, 'Sessions 必须把 handleScroll 作为 onScroll 传入').toBeTypeOf('function')

    const nearEl = { scrollTop: 4400, scrollHeight: 5000, clientHeight: 560 } as unknown as HTMLDivElement
    onScroll?.(nearEl)
    expect(mocks.loadMore, '距底 40px < 阈值 100px ⇒ 触发翻页').toHaveBeenCalledTimes(1)
  })

  it('滚动通道反事实：远离底部（>=100px）不触发翻页（判据非恒真）', () => {
    render(<Sessions agentId="agent-a" />)

    const farEl = { scrollTop: 0, scrollHeight: 5000, clientHeight: 600 } as unknown as HTMLDivElement
    mocks.listProps?.onScroll?.(farEl)
    expect(mocks.loadMore, '距底 4400px ≥ 阈值 100px ⇒ 不得触发翻页').not.toHaveBeenCalled()
  })

  it('滚动通道护栏：hasMore=false 时 onScroll 不触发翻页', () => {
    mocks.sessionsState.hasMore = false
    mocks.sessionsState.sessions = makeSessions(2374)
    render(<Sessions agentId="agent-a" />)

    const nearEl = { scrollTop: 4400, scrollHeight: 5000, clientHeight: 560 } as unknown as HTMLDivElement
    mocks.listProps?.onScroll?.(nearEl)
    expect(mocks.loadMore, '无更多时不得再请求').not.toHaveBeenCalled()
  })

  it('滚动通道护栏：isLoadingMore=true 时 onScroll 不重入请求', () => {
    mocks.sessionsState.isLoadingMore = true
    render(<Sessions agentId="agent-a" />)

    const nearEl = { scrollTop: 4400, scrollHeight: 5000, clientHeight: 560 } as unknown as HTMLDivElement
    mocks.listProps?.onScroll?.(nearEl)
    expect(mocks.loadMore, '加载中不得重入').not.toHaveBeenCalled()
  })
})
