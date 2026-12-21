/**
 * 2026-11-16 内容面 —— Sessions 点击语义：archived 不打开（提示）、available 正常切换。
 *
 * 变更档：.trae/documents/20261116_模块0_会话列表翻页修复.md（§六 内容面小节）
 * 背景（dev-58 实证）：2375 根里 1397 条 content_state='archived'（无 kernel id、原始内容丢失）。
 * 点击若走 setActiveSessionId → getSession → 静默 404。修后：archived 点击只提示、不切 active。
 *
 * 方法论（AGENTS §4.8）：vi.mock 一律 @renderer/ alias 形式；导出面按 Sessions.tsx 真实导入面补齐；
 * 无 importOriginal。虚拟列表降级为平铺渲染；SessionItem 降级为可点按钮（只判点击语义）。
 */
import { fireEvent, render, screen } from '@testing-library/react'
import type { PropsWithChildren } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import type { AgentSessionEntity } from '@renderer/types'
import Sessions from '../Sessions'

const mocks = vi.hoisted(() => ({
  dispatch: vi.fn(),
  toastInfo: vi.fn(),
  onSelectItem: vi.fn(),
  listChannels: vi.fn(async () => ({ data: [] as Array<{ sessionId?: string; type?: string }> })),
  sessionsState: {
    sessions: [] as AgentSessionEntity[],
    total: 0,
    isLoading: false,
    error: undefined as unknown,
    deleteSession: vi.fn(async () => true),
    hasMore: false,
    loadMore: vi.fn(),
    isLoadingMore: false,
    isValidating: false,
    reload: vi.fn(async () => undefined),
    reorderSessions: vi.fn(async () => undefined)
  }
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

// 预置 active session ⇒ Sessions 的「无 active 自动选第一条」副作用不触发，
// 使 dispatch 调用可精确归因到点击路径。
vi.mock('@renderer/hooks/useRuntime', () => ({
  useRuntime: () => ({ chat: { activeSessionIdMap: { 'agent-a': 'session-avail' } } })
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

vi.mock('@renderer/components/DraggableList/virtual-list', () => ({
  default: ({
    list,
    header,
    footer,
    children
  }: {
    list: AgentSessionEntity[]
    header?: React.ReactNode
    footer?: React.ReactNode
    children: (item: AgentSessionEntity) => React.ReactNode
  }) => (
    <div data-testid="virtual-list-stub">
      {header}
      {list.map((item) => (
        <div key={item.id}>{children(item)}</div>
      ))}
      {footer}
    </div>
  )
}))

// SessionItem 降级为可点按钮：只判「点击后做了什么」，不重测标记视觉
vi.mock('@renderer/pages/agents/components/SessionItem', () => ({
  default: ({
    session,
    onPress
  }: {
    session: AgentSessionEntity
    onPress: () => void
  }) => (
    <button
      type="button"
      data-testid={`session-item-${session.id}`}
      data-content-state={session.content_state ?? ''}
      onClick={onPress}>
      {session.name ?? session.id}
    </button>
  )
}))

vi.mock('framer-motion', () => ({
  motion: { div: ({ children }: PropsWithChildren) => <div>{children}</div> }
}))

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key }),
  initReactI18next: { type: '3rdParty', init: vi.fn() }
}))

const makeSessions = (): AgentSessionEntity[] =>
  [
    {
      id: 'session-avail',
      agent_id: 'agent-a',
      agent_type: 'eureka',
      name: '可用会话',
      accessible_paths: ['d:\\eureka_agent'],
      model: 'deepseek-flash',
      content_state: 'available',
      created_at: '2026-11-16T00:00:00.000Z',
      updated_at: '2026-11-16T00:00:00.000Z'
    },
    {
      id: 'session-arch',
      agent_id: 'agent-a',
      agent_type: 'eureka',
      name: '历史会话',
      accessible_paths: ['d:\\eureka_agent'],
      model: 'deepseek-flash',
      content_state: 'archived',
      created_at: '2026-11-16T00:00:00.000Z',
      updated_at: '2026-11-16T00:00:00.000Z'
    }
  ] as unknown as AgentSessionEntity[]

/** dispatch 是否收到指定 sessionId 的 active-session 切换。 */
const switchedTo = (sessionId: string) =>
  mocks.dispatch.mock.calls.some(
    (call) =>
      (call[0] as { type?: string; payload?: { sessionId?: string } } | undefined)?.type ===
        'runtime/setActiveSessionId' &&
      (call[0] as { payload?: { sessionId?: string } }).payload?.sessionId === sessionId
  )

beforeEach(() => {
  mocks.dispatch.mockClear()
  mocks.toastInfo.mockClear()
  mocks.onSelectItem.mockClear()
  mocks.listChannels.mockClear()
  Object.assign(mocks.sessionsState, {
    sessions: makeSessions(),
    total: 2,
    isLoading: false,
    error: undefined,
    hasMore: false,
    isLoadingMore: false
  })
  Object.defineProperty(window, 'toast', {
    value: { info: mocks.toastInfo, error: vi.fn(), success: vi.fn(), warning: vi.fn(), loading: vi.fn() },
    configurable: true,
    writable: true
  })
})

describe('Sessions · archived 点击语义（2026-11-16 内容面）', () => {
  it('archived 行：不切换 active session、不触发 onSelectItem、给出显式提示', () => {
    render(<Sessions agentId="agent-a" onSelectItem={mocks.onSelectItem} />)

    // 器械自检：目标行确实渲染且带 archived 标记（否则点击断言无意义）
    const row = screen.getByTestId('session-item-session-arch')
    expect(row).toHaveAttribute('data-content-state', 'archived')

    fireEvent.click(row)

    expect(switchedTo('session-arch'), 'archived 行不得切换 active session（会引发静默 404）').toBe(false)
    expect(mocks.onSelectItem, 'archived 行不得关闭/切换侧栏').not.toHaveBeenCalled()
    expect(mocks.toastInfo, 'archived 行必须显式提示，不得静默').toHaveBeenCalledTimes(1)
    expect(mocks.toastInfo.mock.calls[0][0]).toContain('仅保留摘要')
  })

  it('available 行：正常切换 active session 并回调 onSelectItem（反事实：判据有区分力）', () => {
    render(<Sessions agentId="agent-a" onSelectItem={mocks.onSelectItem} />)

    const row = screen.getByTestId('session-item-session-avail')
    expect(row).toHaveAttribute('data-content-state', 'available')

    fireEvent.click(row)

    expect(switchedTo('session-avail'), 'available 行必须切换 active session').toBe(true)
    expect(mocks.onSelectItem).toHaveBeenCalledTimes(1)
    expect(mocks.toastInfo, 'available 行不应出现 archived 提示').not.toHaveBeenCalled()
  })
})
