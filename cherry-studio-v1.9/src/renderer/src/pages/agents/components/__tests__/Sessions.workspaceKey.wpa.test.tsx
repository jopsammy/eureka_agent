/**
 * WP-A（2026-12-14）：Sessions 侧栏 workspace 分组键跟随当前活动会话（不再只用 agent 默认根）。
 */
import { render, screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { getLastActiveSessionId, rememberLastActiveSessionId } from '@renderer/hooks/agents/lastActiveSession'
import type { AgentSessionEntity } from '@renderer/types'
import Sessions from '../Sessions'

const mocks = vi.hoisted(() => ({
  sessionsAgentIdArg: undefined as string | null | undefined,
  workspaceKeyArg: undefined as string | undefined,
  activeSessionIdMap: { 'agent-a': 'session-newrepo' } as Record<string, string | null>,
  agent: { id: 'agent-a', accessible_paths: ['D:/eureka_agent'] } as
    | { id: string; accessible_paths: string[] }
    | undefined,
  activeSession: { id: 'session-newrepo', accessible_paths: ['D:/new_repo'] } as
    | { id: string; accessible_paths: string[] }
    | undefined,
  sessionError: undefined as unknown,
  sessionById: undefined as
    | Record<string, { session?: { id: string; accessible_paths: string[] } | undefined; error?: unknown }>
    | undefined,
  sessionsList: [] as AgentSessionEntity[],
  dispatch: vi.fn(),
  listChannels: vi.fn(async () => ({ data: [] as Array<{ sessionId?: string; type?: string }> }))
}))

vi.mock('@renderer/hooks/agents/useSessions', () => ({
  useSessions: (agentId: string | null, _pageSize?: number, workspaceKey?: string) => {
    mocks.sessionsAgentIdArg = agentId
    mocks.workspaceKeyArg = workspaceKey
    return {
      sessions: mocks.sessionsList,
      total: mocks.sessionsList.length,
      isLoading: false,
      error: undefined,
      deleteSession: vi.fn(),
      hasMore: false,
      loadMore: vi.fn(),
      isLoadingMore: false,
      isValidating: false,
      reload: vi.fn(),
      reorderSessions: vi.fn()
    }
  }
}))

vi.mock('@renderer/hooks/agents/useAgent', () => ({
  useAgent: () => ({ agent: mocks.agent, isLoading: false })
}))

vi.mock('@renderer/hooks/agents/useAgentClient', () => ({
  useAgentClient: () => ({ listChannels: mocks.listChannels })
}))

vi.mock('@renderer/hooks/agents/useCreateDefaultSession', () => ({
  useCreateDefaultSession: () => ({ createDefaultSession: vi.fn(), creatingSession: false })
}))

vi.mock('@renderer/hooks/agents/useSession', () => ({
  setSessionWorkspaceKeyHint: vi.fn(),
  useSession: (_agentId: string, sessionId: string | null) => {
    if (mocks.sessionById) {
      const key = sessionId ?? '__null__'
      if (key in mocks.sessionById) return mocks.sessionById[key]
      return { session: undefined, error: undefined }
    }
    return { session: mocks.activeSession, error: mocks.sessionError }
  }
}))

vi.mock('@renderer/hooks/useRuntime', () => ({
  useRuntime: () => ({ chat: { activeSessionIdMap: mocks.activeSessionIdMap } })
}))

vi.mock('@renderer/hooks/agents/useDelegatedSessions', () => ({
  useDelegatedSessions: () => ({ delegatedSessions: [] })
}))

vi.mock('@renderer/hooks/agents/useRunningDelegatedSessions', () => ({
  useRunningDelegatedSessions: () => new Set<string>()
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
  governanceFamilyLabelOf: () => null,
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
  formatErrorMessage: (error: unknown) => (error instanceof Error ? error.message : String(error)),
  formatErrorMessageWithPrefix: (error: unknown, prefix: string) =>
    `${prefix}: ${error instanceof Error ? error.message : String(error)}`
}))

vi.mock('@renderer/components/AddButton', () => ({
  default: () => <button type="button">add</button>
}))

vi.mock('@renderer/components/RunningPulse', () => ({
  default: () => <span />
}))

vi.mock('@renderer/components/DraggableList/virtual-list', () => ({
  default: ({ list, header, children }: { list: AgentSessionEntity[]; header?: React.ReactNode; children: (item: AgentSessionEntity) => React.ReactNode }) => (
    <div>
      {header}
      {list.map((item) => (
        <div key={item.id}>{children(item)}</div>
      ))}
    </div>
  )
}))

vi.mock('../SessionItem', () => ({
  default: ({ session }: { session: AgentSessionEntity }) => (
    <div data-testid={`session-item-${session.id}`}>{session.name ?? session.id}</div>
  )
}))

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key }),
  initReactI18next: { type: '3rdParty', init: vi.fn() }
}))

describe('WP-A Sessions workspace 分组键', () => {
  beforeEach(() => {
    mocks.sessionsAgentIdArg = undefined
    mocks.workspaceKeyArg = undefined
    mocks.activeSessionIdMap = { 'agent-a': 'session-newrepo' }
    mocks.agent = { id: 'agent-a', accessible_paths: ['D:/eureka_agent'] }
    mocks.activeSession = { id: 'session-newrepo', accessible_paths: ['D:/new_repo'] }
    mocks.sessionError = undefined
    mocks.sessionById = undefined
    mocks.sessionsList = []
    mocks.dispatch.mockReset()
    window.localStorage.clear()
  })

  it('优先用当前活动会话根（新仓）而不是 agent.accessible_paths[0]', () => {
    render(<Sessions agentId="agent-a" />)
    expect(mocks.workspaceKeyArg).toBe('D:/new_repo')
    expect(mocks.sessionsAgentIdArg).toBe('agent-a')
  })

  it('无活动会话时回退 agent 默认根（既有默认）', () => {
    mocks.activeSessionIdMap = {}
    mocks.activeSession = undefined
    render(<Sessions agentId="agent-a" />)
    expect(mocks.workspaceKeyArg).toBe('D:/eureka_agent')
  })

  it('活动会话显式空根（删最后 root）→ workspaceKey=undefined 且不拉取旧仓会话（不选回 eureka_agent）', () => {
    mocks.activeSessionIdMap = { 'agent-a': 'session-emptyroot' }
    mocks.activeSession = { id: 'session-emptyroot', accessible_paths: [] }
    render(<Sessions agentId="agent-a" />)
    expect(mocks.workspaceKeyArg).toBeUndefined()
    expect(mocks.sessionsAgentIdArg).toBeNull()
  })

  it('2026-12-17 R-2：活动会话加载中（已选 id 但 session 未到）→ 不回退 agent 默认根、以 null agentId 禁止无过滤请求', () => {
    mocks.activeSessionIdMap = { 'agent-a': 'session-uncached' }
    mocks.activeSession = undefined
    render(<Sessions agentId="agent-a" />)
    expect(mocks.workspaceKeyArg).toBeUndefined()
    expect(mocks.sessionsAgentIdArg).toBeNull()
  })

  it('2026-12-17 R-2：无活动会话且 agent 无可用根 → workspaceKey=undefined 时不得以非空 agentId 拉全仓列表', () => {
    mocks.activeSessionIdMap = {}
    mocks.activeSession = undefined
    mocks.agent = { id: 'agent-a', accessible_paths: [] }
    render(<Sessions agentId="agent-a" />)
    expect(mocks.workspaceKeyArg).toBeUndefined()
    expect(mocks.sessionsAgentIdArg).toBeNull()
  })

  it('2026-12-17 R-2：agent 未就绪（undefined）且无活动会话 → 不发无过滤请求', () => {
    mocks.activeSessionIdMap = {}
    mocks.activeSession = undefined
    mocks.agent = undefined
    render(<Sessions agentId="agent-a" />)
    expect(mocks.workspaceKeyArg).toBeUndefined()
    expect(mocks.sessionsAgentIdArg).toBeNull()
  })

  it('2026-12-17 #1 冷启动恢复挂起：persisted 存在但 activeSessionId 未设 → 不拉默认仓列表', () => {
    rememberLastActiveSessionId('agent-a', 'session-persisted')
    mocks.activeSessionIdMap = {}
    mocks.activeSession = undefined
    render(<Sessions agentId="agent-a" />)
    expect(mocks.workspaceKeyArg, '恢复挂起期不得回退 agent 默认根').toBeUndefined()
    expect(mocks.sessionsAgentIdArg, '恢复挂起期不得发无过滤全仓请求').toBeNull()
  })

  it('2026-12-17 #3 坏 activeSessionId（sessionError）→ 清理坏 id + 持久化，回到同仓/默认选择流程', async () => {
    rememberLastActiveSessionId('agent-a', 'session-deleted-bad')
    mocks.activeSessionIdMap = { 'agent-a': 'session-deleted-bad' }
    mocks.activeSession = undefined
    mocks.sessionError = new Error('404 session not found')
    render(<Sessions agentId="agent-a" />)
    expect(mocks.sessionsAgentIdArg).toBeNull()
    await waitFor(() => {
      expect(mocks.dispatch).toHaveBeenCalledWith({
        type: 'runtime/setActiveSessionId',
        payload: { agentId: 'agent-a', sessionId: null }
      })
    })
    expect(getLastActiveSessionId('agent-a')).toBeNull()
  })

  it('2026-12-17 N1：瞬时 sessionError 不清持久化/不 dispatch null（与 initializer 口径一致，不跨仓回退）', async () => {
    rememberLastActiveSessionId('agent-a', 'session-transient-bad')
    mocks.activeSessionIdMap = { 'agent-a': 'session-transient-bad' }
    mocks.activeSession = undefined
    mocks.sessionError = new Error('network timeout / 502 bad gateway')
    render(<Sessions agentId="agent-a" />)
    await new Promise((resolve) => setTimeout(resolve, 20))
    expect(mocks.sessionsAgentIdArg).toBeNull()
    const dispatchedNull = mocks.dispatch.mock.calls.some(([action]) => {
      const a = action as { type?: string; payload?: { sessionId?: string | null } }
      return a?.type === 'runtime/setActiveSessionId' && a?.payload?.sessionId === null
    })
    expect(dispatchedNull, '瞬时错误不得 dispatch null 触发跨仓默认首项').toBe(false)
    expect(getLastActiveSessionId('agent-a'), '瞬时错误不得清持久化').toBe('session-transient-bad')
  })

  it('2026-12-17 N1：错误态不得自动重选 sessions[0]（避免清理→重选→再失败循环）', async () => {
    mocks.activeSessionIdMap = {}
    mocks.activeSession = undefined
    mocks.sessionError = new Error('503 service unavailable')
    mocks.sessionsList = [
      { id: 'session-first', name: 'first', agent_id: 'agent-a' } as unknown as AgentSessionEntity
    ]
    render(<Sessions agentId="agent-a" />)
    await new Promise((resolve) => setTimeout(resolve, 20))
    expect(mocks.dispatch, '存在 sessionError 时自动选首项副作用必须被阻断').not.toHaveBeenCalled()
  })

  it('2026-12-22: 404 清空后自动重选排除刚失败/archived 行，不形成 404→清空→重选循环', async () => {
    mocks.activeSessionIdMap = { 'agent-a': 'session-bad' }
    mocks.activeSession = undefined
    mocks.sessionError = new Error('404 session not found')
    mocks.sessionById = {
      __null__: { session: undefined, error: undefined },
      'session-bad': { session: undefined, error: new Error('404 session not found') },
      'session-good': {
        session: { id: 'session-good', accessible_paths: ['D:/eureka_agent'] },
        error: undefined
      }
    }
    mocks.sessionsList = [
      {
        id: 'session-bad',
        name: 'bad',
        agent_id: 'agent-a',
        accessible_paths: ['D:/eureka_agent']
      } as unknown as AgentSessionEntity,
      {
        id: 'session-archived',
        name: 'archived',
        agent_id: 'agent-a',
        accessible_paths: ['D:/eureka_agent'],
        content_state: 'archived'
      } as unknown as AgentSessionEntity,
      {
        id: 'session-good',
        name: 'good',
        agent_id: 'agent-a',
        accessible_paths: ['D:/eureka_agent']
      } as unknown as AgentSessionEntity
    ]
    const setActive = (sessionId: string | null) => {
      mocks.activeSessionIdMap = { 'agent-a': sessionId as string }
    }
    mocks.dispatch.mockImplementation((action: unknown) => {
      const a = action as { type?: string; payload?: { agentId?: string; sessionId?: string | null } }
      if (a?.type === 'runtime/setActiveSessionId' && a.payload?.agentId === 'agent-a') {
        setActive(a.payload.sessionId ?? null)
      }
    })
    const { rerender } = render(<Sessions agentId="agent-a" />)
    await waitFor(() => {
      expect(mocks.dispatch).toHaveBeenCalledWith({
        type: 'runtime/setActiveSessionId',
        payload: { agentId: 'agent-a', sessionId: null }
      })
    })
    rerender(<Sessions agentId="agent-a" />)
    await waitFor(() => {
      expect(mocks.dispatch).toHaveBeenCalledWith({
        type: 'runtime/setActiveSessionId',
        payload: { agentId: 'agent-a', sessionId: 'session-good' }
      })
    })
    const selectedBad = mocks.dispatch.mock.calls.some(([action]) => {
      const a = action as { payload?: { sessionId?: string | null } }
      return a?.payload?.sessionId === 'session-bad'
    })
    const selectedArchived = mocks.dispatch.mock.calls.some(([action]) => {
      const a = action as { payload?: { sessionId?: string | null } }
      return a?.payload?.sessionId === 'session-archived'
    })
    expect(selectedBad).toBe(false)
    expect(selectedArchived).toBe(false)
  })

  it('2026-12-22：404 清空后保留当前仓（fallbackWorkspaceKey），不回退 agent 默认仓', async () => {
    mocks.agent = { id: 'agent-a', accessible_paths: ['D:/eureka_agent'] }
    mocks.activeSessionIdMap = { 'agent-a': 'session-good-a' }
    mocks.activeSession = { id: 'session-good-a', accessible_paths: ['D:/repoA'] }
    mocks.sessionError = undefined
    const { rerender } = render(<Sessions agentId="agent-a" />)
    expect(mocks.workspaceKeyArg).toBe('D:/repoA')

    mocks.activeSessionIdMap = { 'agent-a': 'session-bad' }
    mocks.activeSession = undefined
    mocks.sessionError = new Error('404 session not found')
    mocks.dispatch.mockImplementation((action: unknown) => {
      const a = action as { type?: string; payload?: { sessionId?: string | null } }
      if (a?.type === 'runtime/setActiveSessionId' && a.payload?.sessionId === null) {
        mocks.activeSessionIdMap = { 'agent-a': null as unknown as string }
      }
    })
    rerender(<Sessions agentId="agent-a" />)
    await waitFor(() => {
      expect(mocks.dispatch).toHaveBeenCalledWith({
        type: 'runtime/setActiveSessionId',
        payload: { agentId: 'agent-a', sessionId: null }
      })
    })
    rerender(<Sessions agentId="agent-a" />)
    expect(mocks.workspaceKeyArg, '404 清空后应保留 D:/repoA 而非回退 agent 默认仓').toBe('D:/repoA')
  })

  it('2026-12-22：failedSessionIdsRef 随工作仓切换清理（不永久拉黑）', async () => {
    mocks.agent = { id: 'agent-a', accessible_paths: ['D:/eureka_agent'] }
    mocks.activeSessionIdMap = { 'agent-a': 'session-good-a' }
    mocks.activeSession = { id: 'session-good-a', accessible_paths: ['D:/repoA'] }
    mocks.sessionError = undefined
    const { rerender } = render(<Sessions agentId="agent-a" />)
    expect(mocks.workspaceKeyArg).toBe('D:/repoA')

    mocks.activeSessionIdMap = { 'agent-a': 'session-bad' }
    mocks.activeSession = undefined
    mocks.sessionError = new Error('404 session not found')
    mocks.dispatch.mockImplementation((action: unknown) => {
      const a = action as { type?: string; payload?: { sessionId?: string | null } }
      if (a?.type === 'runtime/setActiveSessionId' && a.payload?.sessionId === null) {
        mocks.activeSessionIdMap = { 'agent-a': null as unknown as string }
      }
    })
    rerender(<Sessions agentId="agent-a" />)
    await waitFor(() => {
      expect(mocks.dispatch).toHaveBeenCalledWith({
        type: 'runtime/setActiveSessionId',
        payload: { agentId: 'agent-a', sessionId: null }
      })
    })
    rerender(<Sessions agentId="agent-a" />)
    await waitFor(() => expect(mocks.workspaceKeyArg).toBe('D:/repoA'))

    // 切换到 repoB 成功会话 → workspaceKey 变化清理 failed 集
    mocks.dispatch.mockReset()
    mocks.activeSessionIdMap = { 'agent-a': 'session-good-b' }
    mocks.activeSession = { id: 'session-good-b', accessible_paths: ['D:/repoB'] }
    mocks.sessionError = undefined
    rerender(<Sessions agentId="agent-a" />)
    await waitFor(() => expect(mocks.workspaceKeyArg).toBe('D:/repoB'))

    // 再次 active=null 时，同 repoB 的曾经失败行可重新被自动选择（证明未被永久拉黑）
    mocks.dispatch.mockReset()
    mocks.activeSessionIdMap = { 'agent-a': null as unknown as string }
    mocks.activeSession = undefined
    mocks.sessionsList = [
      {
        id: 'session-bad',
        name: 'bad-again',
        agent_id: 'agent-a',
        accessible_paths: ['D:/repoB']
      } as unknown as AgentSessionEntity,
      {
        id: 'session-good-b',
        name: 'good-b',
        agent_id: 'agent-a',
        accessible_paths: ['D:/repoB']
      } as unknown as AgentSessionEntity
    ]
    rerender(<Sessions agentId="agent-a" />)
    await waitFor(() => {
      expect(mocks.dispatch).toHaveBeenCalledWith({
        type: 'runtime/setActiveSessionId',
        payload: { agentId: 'agent-a', sessionId: 'session-bad' }
      })
    })
  })

  it('2026-12-22: 侧栏列表按当前 workspaceKey 防御过滤（异仓 accessible_paths 行不渲染）', () => {
    mocks.activeSessionIdMap = { 'agent-a': 'session-newrepo' }
    mocks.activeSession = { id: 'session-newrepo', accessible_paths: ['D:/new_repo'] }
    mocks.sessionsList = [
      {
        id: 'session-old-repo',
        name: 'old-repo',
        agent_id: 'agent-a',
        accessible_paths: ['D:/old_repo']
      } as unknown as AgentSessionEntity,
      {
        id: 'session-new-repo',
        name: 'new-repo',
        agent_id: 'agent-a',
        accessible_paths: ['D:/new_repo']
      } as unknown as AgentSessionEntity
    ]
    render(<Sessions agentId="agent-a" />)
    expect(screen.getByTestId('session-item-session-new-repo')).toBeInTheDocument()
    expect(screen.queryByTestId('session-item-session-old-repo')).toBeNull()
  })
})
