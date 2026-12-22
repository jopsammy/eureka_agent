/**
 * 2026-12-17 二次修复：Sessions 侧栏在 GUI runIntent 进入运行态时触发 active session 上浮。
 *
 * 判据：
 * 1) runIntent 未置位 → 不调用 promoteSessionToTop；
 * 2) runIntent 置位且 active 在当前列表中但不在首位 → 调用 promoteSessionToTop(activeSessionId)；
 * 3) active 已在首位 / 不在当前列表 / gating 未就绪 → 不调用。
 */
import { act, render, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import type { AgentSessionEntity } from '@renderer/types'
import Sessions from '../Sessions'

const mocks = vi.hoisted(() => ({
  runIntentActive: false,
  runIntentStart: 1000 as number | null,
  activeSessionIdMap: { 'agent-a': 'session-active' } as Record<string, string | null>,
  agent: { id: 'agent-a', accessible_paths: ['D:/eureka_agent'] } as
    | { id: string; accessible_paths: string[] }
    | undefined,
  activeSession: { id: 'session-active', accessible_paths: ['D:/new_repo'] } as
    | { id: string; accessible_paths: string[] }
    | undefined,
  sessionsList: [] as AgentSessionEntity[],
  dispatch: vi.fn(),
  promoteSessionToTop: vi.fn(async () => undefined),
  listChannels: vi.fn(async () => ({ data: [] as Array<{ sessionId?: string; type?: string }> }))
}))

vi.mock('@renderer/hooks/agents/useSessions', () => ({
  useSessions: () => ({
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
    reorderSessions: vi.fn(),
    promoteSessionToTop: mocks.promoteSessionToTop
  })
}))

vi.mock('@renderer/hooks/agents/useAgent', () => ({
  useAgent: () => ({ agent: mocks.agent, isLoading: false })
}))

vi.mock('@renderer/hooks/agents/useAgentClient', () => {
  // 稳定 client 引用：Sessions 的 channelTypeMap effect 依赖 client；每次渲染返回新对象
  // 会形成 setState 循环（既有测试未 await act 所以未暴露）。
  const client = { listChannels: mocks.listChannels }
  return { useAgentClient: () => client }
})

vi.mock('@renderer/hooks/agents/useCreateDefaultSession', () => ({
  useCreateDefaultSession: () => ({ createDefaultSession: vi.fn(), creatingSession: false })
}))

vi.mock('@renderer/hooks/agents/useSession', () => ({
  setSessionWorkspaceKeyHint: vi.fn(),
  useSession: () => ({ session: mocks.activeSession, error: undefined })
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

vi.mock('@renderer/store/runIntent', () => ({
  useRunIntent: () => mocks.runIntentActive,
  runIntentStartedAt: () => (mocks.runIntentActive ? mocks.runIntentStart : null)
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
  default: ({
    list,
    header,
    children
  }: {
    list: AgentSessionEntity[]
    header?: React.ReactNode
    children: (item: AgentSessionEntity) => React.ReactNode
  }) => (
    <div>
      {header}
      {list.map((item) => (
        <div key={item.id}>{children(item)}</div>
      ))}
    </div>
  )
}))

vi.mock('../SessionItem', () => ({
  default: () => <div />
}))

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key }),
  initReactI18next: { type: '3rdParty', init: vi.fn() }
}))

const ACTIVE_SESSION_ID = 'session-active'

const makeEntity = (id: string) =>
  ({
    id,
    agent_id: 'agent-a',
    name: id,
    accessible_paths: ['D:/new_repo']
  }) as unknown as AgentSessionEntity

const settle = async (ms = 30) => {
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, ms))
  })
}

beforeEach(() => {
  mocks.runIntentActive = false
  mocks.runIntentStart = 1000
  mocks.activeSessionIdMap = { 'agent-a': ACTIVE_SESSION_ID }
  mocks.agent = { id: 'agent-a', accessible_paths: ['D:/eureka_agent'] }
  mocks.activeSession = { id: ACTIVE_SESSION_ID, accessible_paths: ['D:/new_repo'] }
  mocks.sessionsList = [makeEntity('session-first'), makeEntity(ACTIVE_SESSION_ID)]
  mocks.promoteSessionToTop.mockReset()
  mocks.promoteSessionToTop.mockResolvedValue(undefined)
  mocks.dispatch.mockClear()
  window.localStorage.clear()
})

describe('2026-12-17 二次修复：Sessions runIntent 活跃上浮', () => {
  it('runIntent 未置位 → 不调用 promoteSessionToTop', async () => {
    render(<Sessions agentId="agent-a" />)
    await settle()
    expect(mocks.promoteSessionToTop).not.toHaveBeenCalled()
  })

  it('runIntent 进入运行态且 active 非首位 → 调用 promoteSessionToTop(activeSessionId)', async () => {
    const { rerender } = render(<Sessions agentId="agent-a" />)
    await settle()
    expect(mocks.promoteSessionToTop).not.toHaveBeenCalled()

    mocks.runIntentActive = true
    rerender(<Sessions agentId="agent-a" onSelectItem={() => undefined} />)
    await waitFor(() => expect(mocks.promoteSessionToTop).toHaveBeenCalledWith(ACTIVE_SESSION_ID, { allowMissing: true }))
    await settle()
    expect(mocks.promoteSessionToTop).toHaveBeenCalledTimes(1)
  })

  it('同一 run 内：首次上浮成功后用户拖动（列表变回非首位）不再次 promote（不覆盖拖动）', async () => {
    // 首次 promote 成功：mock 模拟乐观上浮把 active 移到首位
    mocks.promoteSessionToTop.mockImplementation(async (sessionId: string) => {
      mocks.sessionsList = [makeEntity(sessionId), ...mocks.sessionsList.filter((s) => s.id !== sessionId)]
    })
    const { rerender } = render(<Sessions agentId="agent-a" />)
    await settle()
    mocks.runIntentActive = true
    rerender(<Sessions agentId="agent-a" onSelectItem={() => undefined} />)
    await waitFor(() => expect(mocks.promoteSessionToTop).toHaveBeenCalledTimes(1))

    // 渲染乐观上浮后的列表 [ACTIVE, first]
    rerender(<Sessions agentId="agent-a" onSelectItem={() => undefined} />)
    await settle()
    expect(mocks.promoteSessionToTop).toHaveBeenCalledTimes(1)

    // 用户运行中把 first 拖到 ACTIVE 之上 → 列表重新变为 [first, ACTIVE]
    mocks.sessionsList = [makeEntity('session-first'), makeEntity(ACTIVE_SESSION_ID)]
    rerender(<Sessions agentId="agent-a" onSelectItem={() => undefined} />)
    await settle()
    // 旧电平实现此处 needsPromote false→true 会再次 promote（计数 2）；边沿实现保持 1
    expect(mocks.promoteSessionToTop).toHaveBeenCalledTimes(1)
  })

  it('同一 run 内：首次上浮乐观成功但 PUT 失败回滚（列表首位→非首位）不形成重复 promote/循环', async () => {
    // 首次 promote：乐观上浮先改列表为 [ACTIVE, first]，随后 PUT 失败（reject）触发回滚重拉
    mocks.promoteSessionToTop.mockImplementationOnce(async (sessionId: string) => {
      mocks.sessionsList = [makeEntity(sessionId), ...mocks.sessionsList.filter((s) => s.id !== sessionId)]
      throw new Error('PUT failed')
    })
    const { rerender } = render(<Sessions agentId="agent-a" />)
    await settle()
    mocks.runIntentActive = true
    rerender(<Sessions agentId="agent-a" onSelectItem={() => undefined} />)
    await waitFor(() => expect(mocks.promoteSessionToTop).toHaveBeenCalledTimes(1))

    // 渲染乐观上浮后的列表 [ACTIVE, first]（旧实现 needsPromote=false）
    rerender(<Sessions agentId="agent-a" onSelectItem={() => undefined} />)
    await settle()
    // 失败回滚重拉 → 列表恢复旧序 [first, ACTIVE]（旧实现 needsPromote false→true 再触发）
    mocks.sessionsList = [makeEntity('session-first'), makeEntity(ACTIVE_SESSION_ID)]
    rerender(<Sessions agentId="agent-a" onSelectItem={() => undefined} />)
    await settle()
    expect(mocks.promoteSessionToTop).toHaveBeenCalledTimes(1)
  })

  it('新 run（startedAt 变化）→ 允许再次 promote 一次', async () => {
    const { rerender } = render(<Sessions agentId="agent-a" />)
    await settle()
    mocks.runIntentActive = true
    mocks.runIntentStart = 1000
    rerender(<Sessions agentId="agent-a" onSelectItem={() => undefined} />)
    await waitFor(() => expect(mocks.promoteSessionToTop).toHaveBeenCalledTimes(1))

    mocks.runIntentStart = 2000
    rerender(<Sessions agentId="agent-a" onSelectItem={() => undefined} />)
    await waitFor(() => expect(mocks.promoteSessionToTop).toHaveBeenCalledTimes(2))
  })

  it('active 已在首位：Sessions 边沿触发一次（由 promoteSessionToTop 内部幂等 no-op，hook 用例覆盖）', async () => {
    mocks.sessionsList = [makeEntity(ACTIVE_SESSION_ID), makeEntity('session-second')]
    const { rerender } = render(<Sessions agentId="agent-a" />)
    await settle()
    mocks.runIntentActive = true
    rerender(<Sessions agentId="agent-a" onSelectItem={() => undefined} />)
    await waitFor(() => expect(mocks.promoteSessionToTop).toHaveBeenCalledTimes(1))
  })

  it('active 不在已加载列表（如 21st 会话）→ 仍触发 promote（由 hook 以 [sessionId,...ids] 持久化并重拉）', async () => {
    mocks.sessionsList = [makeEntity('session-first'), makeEntity('session-other')]
    const { rerender } = render(<Sessions agentId="agent-a" />)
    await settle()
    mocks.runIntentActive = true
    rerender(<Sessions agentId="agent-a" onSelectItem={() => undefined} />)
    await waitFor(() => expect(mocks.promoteSessionToTop).toHaveBeenCalledWith(ACTIVE_SESSION_ID, { allowMissing: true }))
  })

  it('gating 未就绪（activeSession 加载中 listReady=false）→ 不触发 promote', async () => {
    mocks.activeSession = undefined
    mocks.sessionsList = [makeEntity('session-first'), makeEntity(ACTIVE_SESSION_ID)]
    const { rerender } = render(<Sessions agentId="agent-a" />)
    await settle()
    mocks.runIntentActive = true
    rerender(<Sessions agentId="agent-a" onSelectItem={() => undefined} />)
    await settle()
    expect(mocks.promoteSessionToTop).not.toHaveBeenCalled()
  })
})
