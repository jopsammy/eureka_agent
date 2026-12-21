/**
 * 2026-12-17 二次修复：useSessions reorderSessions 透传当前 workspaceKey + promoteSessionToTop。
 *
 * 判据：
 * 1) reorderSessions 调 client.reorderSessions(agentId, orderedIds, workspaceKey)（不再漏传 workspaceKey）；
 * 2) 乐观更新保持；失败回滚 revalidate + toast；
 * 3) promoteSessionToTop 把目标会话提到首位并走同一持久化；已在首位/不在列表时 no-op。
 */
import { act, render, waitFor } from '@testing-library/react'
import type { PropsWithChildren } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

const mocks = vi.hoisted(() => ({
  listSessions: vi.fn(),
  reorderSessions: vi.fn(),
  dispatch: vi.fn(),
  toastError: vi.fn(),
  listChangedSubs: [] as Array<(data: { agentId?: string | null }) => void>,
  sessionChanged: null as null | ((data: unknown) => void)
}))

const WORKSPACE = 'D:/RepoA'

vi.mock('@renderer/api/agent', () => ({ DEFAULT_SESSION_PAGE_SIZE: 20 }))

vi.mock('@renderer/hooks/agents/useAgentClient', () => ({
  useAgentClient: () => ({
    getSessionPaths: (agentId: string) => ({
      base: `/v1/agents/${agentId}/sessions`,
      withId: (id: string) => `/v1/agents/${agentId}/sessions/${id}`
    }),
    listSessions: mocks.listSessions,
    reorderSessions: mocks.reorderSessions
  })
}))

vi.mock('@renderer/store', async () => {
  const React = await import('react')
  const stableState = { messages: { currentTopicId: null } }
  return {
    useAppDispatch: () => mocks.dispatch,
    useAppSelector: (selector: (state: unknown) => unknown) =>
      React.useSyncExternalStore(
        () => () => {},
        () => selector(stableState)
      ),
    default: {
      dispatch: mocks.dispatch,
      getState: () => stableState,
      subscribe: () => () => {}
    },
    persistor: {},
    handleSaveData: () => {}
  }
})

vi.mock('@renderer/store/newMessage', () => ({
  newMessagesActions: {
    setTopicFulfilled: vi.fn((payload: unknown) => ({ type: 'test/setTopicFulfilled', payload }))
  }
}))

vi.mock('@renderer/store/thunk/messageThunk', () => ({
  loadTopicMessagesThunk: (topicId: string) => async () => topicId
}))

vi.mock('@renderer/utils/agentSession', () => ({
  buildAgentSessionTopicId: (sessionId: string) => `agent-session:${sessionId}`
}))

vi.mock('@renderer/utils/error', () => ({
  formatErrorMessageWithPrefix: (error: unknown, prefix: string) =>
    `${prefix}: ${error instanceof Error ? error.message : String(error)}`
}))

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key }),
  initReactI18next: { type: '3rdParty', init: vi.fn() },
  Trans: ({ children }: PropsWithChildren) => children
}))

import { useSessions } from '@renderer/hooks/agents/useSessions'

const hookRef = { current: null as unknown as ReturnType<typeof useSessions> }
let currentAgentId = 'agent-reorder-0'
let agentSeq = 0

const Harness = () => {
  const list = useSessions(currentAgentId, undefined, WORKSPACE)
  hookRef.current = list
  return <div data-testid="count">{list.sessions.length}</div>
}

const makeEntity = (id: string) => ({
  id,
  agent_id: currentAgentId,
  name: id,
  created_at: '2026-12-17T00:00:00.000Z',
  updated_at: '2026-12-17T00:00:00.000Z'
})

const settle = async (ms = 60) => {
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, ms))
  })
}

beforeEach(() => {
  agentSeq += 1
  currentAgentId = `agent-reorder-${agentSeq}`
  mocks.listSessions.mockReset()
  mocks.reorderSessions.mockReset()
  mocks.dispatch.mockClear()
  mocks.toastError.mockReset()
  mocks.listChangedSubs = []
  mocks.sessionChanged = null
  Object.defineProperty(window, 'api', {
    value: {
      ...(window as { api?: object }).api,
      agentSessionStream: {
        onSessionChanged: (cb: (data: unknown) => void) => {
          mocks.sessionChanged = cb
          return () => {
            mocks.sessionChanged = null
          }
        },
        onSessionsListChanged: (cb: (data: { agentId?: string | null }) => void) => {
          mocks.listChangedSubs.push(cb)
          return () => {
            mocks.listChangedSubs = mocks.listChangedSubs.filter((x) => x !== cb)
          }
        }
      }
    },
    configurable: true,
    writable: true
  })
  Object.defineProperty(window, 'toast', {
    value: { success: vi.fn(), error: mocks.toastError, info: vi.fn() },
    configurable: true,
    writable: true
  })
})

describe('2026-12-17 二次修复：useSessions reorder/promote 透传当前 workspaceKey', () => {
  it('reorderSessions 把当前 workspaceKey 传给 client 并保持乐观顺序', async () => {
    mocks.listSessions.mockResolvedValue({
      data: [makeEntity('s1'), makeEntity('s2'), makeEntity('s3')],
      total: 3,
      limit: 20,
      offset: 0
    })
    mocks.reorderSessions.mockResolvedValue(undefined)

    render(<Harness />)
    await waitFor(() => expect(mocks.listSessions).toHaveBeenCalled())
    await settle()
    expect(hookRef.current.sessions.map((s) => s.id)).toEqual(['s1', 's2', 's3'])

    const reordered = [
      hookRef.current.sessions[2],
      hookRef.current.sessions[0],
      hookRef.current.sessions[1]
    ]
    await act(async () => {
      await hookRef.current.reorderSessions(reordered)
    })
    await settle()

    expect(mocks.reorderSessions).toHaveBeenCalledWith(currentAgentId, ['s3', 's1', 's2'], WORKSPACE)
    expect(hookRef.current.sessions.map((s) => s.id)).toEqual(['s3', 's1', 's2'])
  })

  it('reorderSessions 失败 → toast + 回滚重拉（不静默吞错）', async () => {
    mocks.listSessions.mockResolvedValue({
      data: [makeEntity('s1'), makeEntity('s2')],
      total: 2,
      limit: 20,
      offset: 0
    })
    mocks.reorderSessions.mockRejectedValueOnce(new Error('boom'))

    render(<Harness />)
    await waitFor(() => expect(mocks.listSessions).toHaveBeenCalled())
    await settle()
    const callsBefore = mocks.listSessions.mock.calls.length

    await act(async () => {
      await hookRef.current.reorderSessions([hookRef.current.sessions[1], hookRef.current.sessions[0]])
    })
    await settle()

    expect(mocks.reorderSessions).toHaveBeenCalledWith(currentAgentId, ['s2', 's1'], WORKSPACE)
    expect(mocks.toastError).toHaveBeenCalled()
    await waitFor(() => expect(mocks.listSessions.mock.calls.length).toBeGreaterThan(callsBefore))
  })

  it('promoteSessionToTop：已加载页内目标提到首位并走同一持久化；已在首位 no-op；不在已加载页仍持久化并重拉', async () => {
    mocks.listSessions.mockResolvedValue({
      data: [makeEntity('s1'), makeEntity('s2'), makeEntity('s3')],
      total: 3,
      limit: 20,
      offset: 0
    })
    mocks.reorderSessions.mockResolvedValue(undefined)

    render(<Harness />)
    await waitFor(() => expect(mocks.listSessions).toHaveBeenCalled())
    await settle()

    await act(async () => {
      await hookRef.current.promoteSessionToTop('s3')
    })
    await settle()
    expect(mocks.reorderSessions).toHaveBeenCalledWith(currentAgentId, ['s3', 's1', 's2'], WORKSPACE)
    expect(hookRef.current.sessions.map((s) => s.id)).toEqual(['s3', 's1', 's2'])

    // 已在首位 → 幂等 no-op
    mocks.reorderSessions.mockClear()
    await act(async () => {
      await hookRef.current.promoteSessionToTop('s3')
    })
    await settle()
    expect(mocks.reorderSessions).not.toHaveBeenCalled()

    // 不在已加载分页（如 21st 会话）→ active 路径 allowMissing=true：写 [sessionId, ...已加载 ids] 并 mutate 重拉
    mocks.reorderSessions.mockClear()
    const listCallsBefore = mocks.listSessions.mock.calls.length
    await act(async () => {
      await hookRef.current.promoteSessionToTop('s-missing', { allowMissing: true })
    })
    await settle()
    expect(mocks.reorderSessions).toHaveBeenCalledWith(
      currentAgentId,
      ['s-missing', 's3', 's1', 's2'],
      WORKSPACE
    )
    await waitFor(() => expect(mocks.listSessions.mock.calls.length).toBeGreaterThan(listCallsBefore))
  })

  it('promoteSessionToTop 默认严格模式（事件路径）：sessionId 不在当前列表 → 不调用 reorder（防跨仓写）', async () => {
    mocks.listSessions.mockResolvedValue({
      data: [makeEntity('s1'), makeEntity('s2')],
      total: 2,
      limit: 20,
      offset: 0
    })
    mocks.reorderSessions.mockResolvedValue(undefined)

    render(<Harness />)
    await waitFor(() => expect(mocks.listSessions).toHaveBeenCalled())
    await settle()

    await act(async () => {
      await hookRef.current.promoteSessionToTop('s-other-workspace')
    })
    await settle()
    expect(mocks.reorderSessions).not.toHaveBeenCalled()
  })

  it('AgentSession_Changed 事件路径：缺失会话忽略；index>0 调用 reorder 且带当前 workspaceKey', async () => {
    mocks.listSessions.mockResolvedValue({
      data: [makeEntity('s1'), makeEntity('s2'), makeEntity('s3')],
      total: 3,
      limit: 20,
      offset: 0
    })
    mocks.reorderSessions.mockResolvedValue(undefined)

    render(<Harness />)
    await waitFor(() => expect(mocks.listSessions).toHaveBeenCalled())
    await settle()
    expect(mocks.sessionChanged, 'useSessionChanged 必须注册 onSessionChanged').not.toBeNull()

    // 事件来自当前列表之外的会话（可能属于其它仓）→ 严格模式忽略，不写当前仓目录
    await act(async () => {
      await (mocks.sessionChanged as (data: unknown) => Promise<void>)({
        agentId: currentAgentId,
        sessionId: 's-missing'
      })
    })
    await settle()
    expect(mocks.reorderSessions).not.toHaveBeenCalled()

    // 事件来自当前已加载列表 index>0 的会话 → 上浮并带当前 workspaceKey
    await act(async () => {
      await (mocks.sessionChanged as (data: unknown) => Promise<void>)({
        agentId: currentAgentId,
        sessionId: 's2'
      })
    })
    await settle()
    expect(mocks.reorderSessions).toHaveBeenCalledWith(currentAgentId, ['s2', 's1', 's3'], WORKSPACE)
  })

  it('promoteSessionToTop 不在已加载页（allowMissing）且 PUT 失败 → toast + 回滚重拉一次，不形成循环重试', async () => {
    mocks.listSessions.mockResolvedValue({
      data: [makeEntity('s1'), makeEntity('s2')],
      total: 2,
      limit: 20,
      offset: 0
    })
    mocks.reorderSessions.mockRejectedValueOnce(new Error('PUT failed'))

    render(<Harness />)
    await waitFor(() => expect(mocks.listSessions).toHaveBeenCalled())
    await settle()
    const callsBefore = mocks.listSessions.mock.calls.length

    await act(async () => {
      await hookRef.current.promoteSessionToTop('s-missing', { allowMissing: true })
    })
    await settle()

    expect(mocks.reorderSessions).toHaveBeenCalledTimes(1)
    expect(mocks.reorderSessions).toHaveBeenCalledWith(currentAgentId, ['s-missing', 's1', 's2'], WORKSPACE)
    expect(mocks.toastError).toHaveBeenCalled()
    await waitFor(() => expect(mocks.listSessions.mock.calls.length).toBeGreaterThan(callsBefore))
    expect(mocks.reorderSessions).toHaveBeenCalledTimes(1)
  })
})
