/**
 * 2026-12-17 R-1：useUpdateSession 与 useSessions infinite key 对齐（红先证/回归）。
 *
 * 修前（3 元素 key `[base,0,pageSize]` vs 列表 4 元素 `[base,i,pageSize,workspaceKey??null]`）：
 * 乐观更新/成功写回/错误回滚全部写不存在的 cache key → 列表不更新、旧仓缓存 stale。
 * 修后：经 sessionsListCache 统一 key；改名即时反映；搬仓从旧仓移除并向新仓插入；失败回滚重拉。
 */
import { act, render, waitFor } from '@testing-library/react'
import type { PropsWithChildren } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

const mocks = vi.hoisted(() => ({
  listSessions: vi.fn(),
  updateSession: vi.fn()
}))

vi.mock('@renderer/api/agent', () => ({ DEFAULT_SESSION_PAGE_SIZE: 20 }))

vi.mock('@renderer/hooks/agents/useAgentClient', () => ({
  useAgentClient: () => ({
    getSessionPaths: (agentId: string) => ({
      base: `/v1/agents/${agentId}/sessions`,
      withId: (id: string) => `/v1/agents/${agentId}/sessions/${id}`
    }),
    listSessions: mocks.listSessions,
    updateSession: mocks.updateSession
  })
}))

vi.mock('@renderer/services/subagent/subagentState', () => ({
  subagentStateRegistry: { remove: vi.fn() }
}))

vi.mock('@renderer/store', () => ({
  default: {
    getState: () => ({ settings: {} })
  }
}))

vi.mock('@renderer/hooks/agents/sessionDeleteBackup', () => ({
  buildSessionDeleteOptions: vi.fn(async () => undefined)
}))

vi.mock('@renderer/hooks/agents/useSessionChanged', () => ({
  useSessionChanged: vi.fn()
}))

vi.mock('@renderer/utils/error', () => ({
  formatErrorMessageWithPrefix: (error: unknown, prefix: string) =>
    `${prefix}: ${error instanceof Error ? error.message : String(error)}`,
  getErrorMessage: (error: unknown) => (error instanceof Error ? error.message : String(error))
}))

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key }),
  initReactI18next: { type: '3rdParty', init: vi.fn() },
  Trans: ({ children }: PropsWithChildren) => children
}))

import { useSessions } from '@renderer/hooks/agents/useSessions'
import { useUpdateSession } from '@renderer/hooks/agents/useUpdateSession'

const WS_A = 'D:/repo-a'
const WS_B = 'D:/repo-b'

const makeEntity = (id: string, name: string, accessible_paths: string[]) => ({
  id,
  agent_id: 'agent-a',
  agent_type: 'eureka',
  name,
  accessible_paths,
  model: '',
  source: 'user',
  created_at: '2026-12-17T00:00:00.000Z',
  updated_at: '2026-12-17T00:00:00.000Z'
})

const page = (data: ReturnType<typeof makeEntity>[]) => ({
  data,
  total: data.length,
  limit: 20,
  offset: 0
})

const settle = async (ms = 20) => {
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, ms))
  })
}

const setupToast = () => {
  Object.defineProperty(window, 'toast', {
    value: { success: vi.fn(), error: vi.fn(), info: vi.fn() },
    configurable: true,
    writable: true
  })
}

beforeEach(() => {
  mocks.listSessions.mockReset()
  mocks.updateSession.mockReset()
  setupToast()
})

describe('2026-12-17 R-1：useUpdateSession 与列表 infinite key 对齐', () => {
  it('改名成功写回真实列表缓存（修前 3 元素 key 失配 → 列表不更新）', async () => {
    const AGENT = 'agent-update-rename'
    const listRef = { current: null as unknown as ReturnType<typeof useSessions> }
    const updateRef = { current: null as unknown as ReturnType<typeof useUpdateSession>['updateSession'] }

    const s1 = makeEntity('session-s1', 'old-name', [WS_A])
    mocks.listSessions.mockImplementation(async (_agentId: string, opts: { workspaceKey?: string }) =>
      opts.workspaceKey === WS_A ? page([s1]) : page([])
    )
    mocks.updateSession.mockResolvedValue({ ...s1, name: 'renamed' })

    const Harness = () => {
      const list = useSessions(AGENT, undefined, WS_A)
      const { updateSession } = useUpdateSession(AGENT)
      listRef.current = list
      updateRef.current = updateSession
      return <div data-testid="names">{list.sessions.map((s) => s.name).join(',')}</div>
    }

    render(<Harness />)
    await waitFor(() => expect(listRef.current?.sessions[0]?.name).toBe('old-name'))

    await act(async () => {
      await updateRef.current!({ id: 'session-s1', name: 'renamed' })
    })
    await settle()

    await waitFor(() => expect(listRef.current.sessions[0]?.name, '改名必须即时写回可见列表缓存').toBe('renamed'))
  })

  it('搬仓：旧仓缓存移除该会话，新仓缓存 upsert（若新仓已缓存）', async () => {
    const AGENT = 'agent-update-move'
    const listARef = { current: null as unknown as ReturnType<typeof useSessions> }
    const listBRef = { current: null as unknown as ReturnType<typeof useSessions> }
    const updateRef = { current: null as unknown as ReturnType<typeof useUpdateSession>['updateSession'] }

    const sA = makeEntity('session-move-a', 'from-a', [WS_A])
    const sB = makeEntity('session-move-b', 'in-b', [WS_B])
    mocks.listSessions.mockImplementation(async (_agentId: string, opts: { workspaceKey?: string }) =>
      opts.workspaceKey === WS_A ? page([sA]) : page([sB])
    )
    mocks.updateSession.mockResolvedValue({ ...sA, accessible_paths: [WS_B], name: 'moved-to-b' })

    const Harness = () => {
      const a = useSessions(AGENT, undefined, WS_A)
      const b = useSessions(AGENT, undefined, WS_B)
      const { updateSession } = useUpdateSession(AGENT)
      listARef.current = a
      listBRef.current = b
      updateRef.current = updateSession
      return <div />
    }

    render(<Harness />)
    await waitFor(() => {
      expect(listARef.current?.sessions.map((s) => s.id)).toEqual(['session-move-a'])
      expect(listBRef.current?.sessions.map((s) => s.id)).toEqual(['session-move-b'])
    })

    await act(async () => {
      await updateRef.current!({ id: 'session-move-a', accessible_paths: [WS_B] })
    })
    await settle()

    await waitFor(() => {
      expect(listARef.current.sessions.map((s) => s.id), '旧仓缓存不得残留搬走会话').not.toContain('session-move-a')
      expect(listBRef.current.sessions.map((s) => s.id).sort(), '新仓缓存 upsert 搬入会话').toEqual([
        'session-move-a',
        'session-move-b'
      ])
      expect(listBRef.current.total).toBe(2)
    })
  })

  it('2026-12-17 #6：跨仓比较归一化（大小写/反斜杠/尾斜杠不同仍同仓，不误删/不重复）', async () => {
    const AGENT = 'agent-update-norm'
    const RAW_WS = 'D:\\Repo-A\\'
    const listRef = { current: null as unknown as ReturnType<typeof useSessions> }
    const updateRef = { current: null as unknown as ReturnType<typeof useUpdateSession>['updateSession'] }
    const s1 = makeEntity('session-norm', 'norm-old', [RAW_WS])
    mocks.listSessions.mockResolvedValue(page([s1]))
    mocks.updateSession.mockResolvedValue({ ...s1, accessible_paths: ['d:/repo-a'], name: 'norm-renamed' })

    const Harness = () => {
      const list = useSessions(AGENT, undefined, RAW_WS)
      const { updateSession } = useUpdateSession(AGENT)
      listRef.current = list
      updateRef.current = updateSession
      return <div />
    }

    render(<Harness />)
    await waitFor(() => expect(listRef.current?.sessions[0]?.name).toBe('norm-old'))

    await act(async () => {
      await updateRef.current!({ id: 'session-norm', accessible_paths: ['d:/repo-a'], name: 'norm-renamed' })
    })
    await settle()

    await waitFor(() => {
      expect(listRef.current.sessions.map((s) => s.id)).toEqual(['session-norm'])
      expect(listRef.current.sessions[0]?.name).toBe('norm-renamed')
      expect(listRef.current.total).toBe(1)
    })
  })

  it('失败回滚：revalidate 真实列表缓存（修前 mutate 不存在的 3 元素 key）', async () => {
    const AGENT = 'agent-update-error'
    const listRef = { current: null as unknown as ReturnType<typeof useSessions> }
    const updateRef = { current: null as unknown as ReturnType<typeof useUpdateSession>['updateSession'] }

    const s1 = makeEntity('session-e1', 'server-name', [WS_A])
    mocks.listSessions.mockImplementation(async () => page([s1]))
    mocks.updateSession.mockRejectedValue(new Error('update failed'))

    const Harness = () => {
      const list = useSessions(AGENT, undefined, WS_A)
      const { updateSession } = useUpdateSession(AGENT)
      listRef.current = list
      updateRef.current = updateSession
      return <div />
    }

    render(<Harness />)
    await waitFor(() => expect(listRef.current?.sessions[0]?.name).toBe('server-name'))
    const callsBefore = mocks.listSessions.mock.calls.length

    await act(async () => {
      await updateRef.current!({ id: 'session-e1', name: 'optimistic-name' })
    })
    await settle(40)

    await waitFor(() => expect(mocks.listSessions.mock.calls.length, '失败后应 revalidate 真实列表 key').toBeGreaterThan(callsBefore))
    await waitFor(() => expect(listRef.current.sessions[0]?.name).toBe('server-name'))
  })
})
