/**
 * F21 R17 lane D5（2026-10-11）：会话列表刷新链——红先证（预修两跑制）。
 *
 * 变更档：.trae/documents/20261011_模块8_R17列表刷新与冷挂载历史修复.md
 * 证据源：test_reports/f21/r16/n4/REPORT.md §四（20:33 新建 → 20:47 列表无 → 重载后现于首位）。
 *
 * 红先证（修前红侧）：
 *   - 1a：`useCreateDefaultSession` 内部 `useSessions(agentId)` 不带 workspaceKey（键 = […, null]）
 *     而可见列表键 = […, "d:\\eureka_agent"]（Sessions.tsx:60-72）⇒ 乐观插入写入无人观察的
 *     缓存 ⇒ 新建会话不进可见列表（修前 sessions 恒空）。
 *   - 1b：`useSessions` 未订阅列表变更事件（`onSessionsListChanged` 未注册）⇒ 主进程
 *     广播（创建/回填完成）无法驱动重拉（修前观测动作缺失 + 行为断言必红）。
 *
 * mock 纪律：@renderer/ alias 形式、导出面完整、无 importOriginal（AGENTS.md §4.8）。
 */
import { act, render, waitFor } from '@testing-library/react'
import type { PropsWithChildren } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

const mocks = vi.hoisted(() => ({
  dispatch: vi.fn(),
  setActiveSessionIdAction: vi.fn((payload: unknown) => ({ type: 'runtime/setActiveSessionId', payload })),
  listChangedSubs: [] as Array<(data: { agentId?: string | null }) => void>,
  sessionChanged: null as null | ((data: unknown) => void),
  loadedTopics: [] as string[],
  listSessions: vi.fn(),
  createSession: vi.fn(),
  toastInfo: vi.fn(),
  activeSessionIdMap: {} as Record<string, string | null>,
  activeSession: null as null | { id: string; accessible_paths: string[] }
}))

const AGENT_KEY = 'agent-d5-key-align'
const AGENT_EVT = 'agent-d5-list-changed'
const WORKSPACE = 'd:\\eureka_agent'

vi.mock('@renderer/api/agent', () => ({ DEFAULT_SESSION_PAGE_SIZE: 20 }))

vi.mock('@renderer/hooks/agents/useAgentClient', () => ({
  useAgentClient: () => ({
    getSessionPaths: (agentId: string) => ({
      base: `/v1/agents/${agentId}/sessions`,
      withId: (id: string) => `/v1/agents/${agentId}/sessions/${id}`
    }),
    listSessions: mocks.listSessions,
    createSession: mocks.createSession
  })
}))

vi.mock('@renderer/hooks/agents/useAgent', () => ({
  useAgent: () => ({
    agent: {
      id: 'a',
      type: 'eureka',
      name: 'eureka',
      accessible_paths: [WORKSPACE],
      configuration: {}
    },
    isLoading: false
  })
}))

vi.mock('@renderer/hooks/useRuntime', () => ({
  useRuntime: () => ({ chat: { activeSessionIdMap: mocks.activeSessionIdMap } })
}))

vi.mock('@renderer/hooks/agents/useSession', () => ({
  useSession: () => ({ session: mocks.activeSession })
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

vi.mock('@renderer/store/runtime', () => ({
  setActiveSessionIdAction: mocks.setActiveSessionIdAction
}))

vi.mock('@renderer/store/thunk/messageThunk', () => ({
  loadTopicMessagesThunk: (topicId: string) => async () => {
    mocks.loadedTopics.push(topicId)
  }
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

import { rememberLastActiveSessionId } from '@renderer/hooks/agents/lastActiveSession'
import { useCreateDefaultSession } from '@renderer/hooks/agents/useCreateDefaultSession'
import { useSessions } from '@renderer/hooks/agents/useSessions'

const listRef = {
  current: null as unknown as ReturnType<typeof useSessions>
}
const createRef = {
  current: null as unknown as ReturnType<typeof useCreateDefaultSession>['createDefaultSession']
}

const Harness = ({ create = true }: { create?: boolean }) => {
  const list = useSessions(create ? AGENT_KEY : AGENT_EVT, undefined, WORKSPACE)
  const creation = useCreateDefaultSession(AGENT_KEY)
  listRef.current = list
  createRef.current = creation.createDefaultSession
  return <div data-testid="n">{list.sessions.length}</div>
}

const makeEntity = (id: string, agentId: string) => ({
  id,
  agent_id: agentId,
  name: id,
  created_at: '2026-10-11T00:00:00.000Z',
  updated_at: '2026-10-11T00:00:00.000Z'
})

const settle = async (ms = 30) => {
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, ms))
  })
}

const setupWindowApi = () => {
  Object.defineProperty(window, 'api', {
    value: {
      ...(window as { api?: object }).api,
      agentSessionStream: {
        onSessionChanged: (callback: (data: unknown) => void) => {
          mocks.sessionChanged = callback
          return () => {
            mocks.sessionChanged = null
          }
        },
        onSessionsListChanged: (callback: (data: { agentId?: string | null }) => void) => {
          mocks.listChangedSubs.push(callback)
          return () => {
            mocks.listChangedSubs = mocks.listChangedSubs.filter((cb) => cb !== callback)
          }
        }
      }
    },
    configurable: true,
    writable: true
  })
}

/** 广播（多订阅者：Harness 内两个 useSessions 实例各自订阅，互不覆盖）。 */
const fireSessionsListChanged = async (data: { agentId?: string | null }) => {
  await act(async () => {
    for (const cb of [...mocks.listChangedSubs]) cb(data)
  })
  await settle()
}

beforeEach(() => {
  mocks.dispatch.mockClear()
  mocks.listSessions.mockReset()
  mocks.createSession.mockReset()
  mocks.toastInfo.mockReset()
  mocks.loadedTopics = []
  mocks.listChangedSubs = []
  mocks.sessionChanged = null
  mocks.activeSessionIdMap = {}
  mocks.activeSession = null
  window.localStorage.clear()
  Object.defineProperty(window, 'toast', {
    value: { success: vi.fn(), error: vi.fn(), info: mocks.toastInfo },
    configurable: true,
    writable: true
  })
  setupWindowApi()
})

describe('F21 R17 D5 1a：新建会话乐观插入必须落在可见列表（workspaceKey 键对齐）', () => {
  it('【红侧】创建路径与列表路径同键 ⇒ 新建会话即时进列表；反事实：空列表不造假', async () => {
    mocks.listSessions.mockResolvedValue({ data: [], total: 0, limit: 20, offset: 0 })
    mocks.createSession.mockResolvedValue(makeEntity('session-d5-new', AGENT_KEY))

    render(<Harness create />)
    await waitFor(() => expect(mocks.listSessions).toHaveBeenCalled())
    await settle()
    expect(listRef.current.sessions.length, '前置：初始列表为空').toBe(0)

    await act(async () => {
      await createRef.current()
    })
    await settle()

    await waitFor(() =>
      expect(
        listRef.current.sessions.map((s) => s.id),
        '新建会话必须出现在可见列表（修前：乐观插入写入 […, null] 键，可见列表 […, ws] 恒空）'
      ).toContain('session-d5-new')
    )
    expect(listRef.current.total, '总数同步递增').toBe(1)
  })

  it('WP-A：新会话优先继承当前活动会话的工程仓（不继承 agent 旧默认）', async () => {
    mocks.activeSessionIdMap = { [AGENT_KEY]: 'session-active-newrepo' }
    mocks.activeSession = { id: 'session-active-newrepo', accessible_paths: ['D:/new_repo'] }
    mocks.listSessions.mockResolvedValue({ data: [], total: 0, limit: 20, offset: 0 })
    mocks.createSession.mockResolvedValue(makeEntity('session-d5-new', AGENT_KEY))

    render(<Harness create />)
    await waitFor(() => expect(mocks.listSessions).toHaveBeenCalled())
    await settle()

    await act(async () => {
      await createRef.current()
    })
    await settle()

    expect(mocks.createSession).toHaveBeenCalledWith(
      AGENT_KEY,
      expect.objectContaining({ accessible_paths: ['D:/new_repo'] })
    )
    // 列表 key 同样走活动会话工程仓（与 Sessions 侧 workspaceKey 对齐）
    expect(
      mocks.listSessions.mock.calls.some(([, opts]) => opts && opts.workspaceKey === 'D:/new_repo')
    ).toBe(true)
  })

  it('WP-A（2026-12-17 R-4 收紧）：活动会话显式空根 → 不创建默认会话（避免建出 [] 侧栏不可见行）且不发无过滤请求', async () => {
    mocks.activeSessionIdMap = { [AGENT_KEY]: 'session-empty-root' }
    mocks.activeSession = { id: 'session-empty-root', accessible_paths: [] }
    mocks.listSessions.mockResolvedValue({ data: [], total: 0, limit: 20, offset: 0 })
    mocks.createSession.mockResolvedValue(makeEntity('session-d5-empty', AGENT_KEY))

    render(<Harness create />)
    await settle(50)

    let created: unknown = 'unset'
    await act(async () => {
      created = await createRef.current()
    })
    await settle()

    expect(created).toBeNull()
    expect(mocks.createSession).not.toHaveBeenCalled()
    expect(mocks.toastInfo, '2026-12-17 #3：被 gating 拦截时显式 toast，不静默失效').toHaveBeenCalled()
    expect(
      mocks.listSessions.mock.calls.every(([, opts]) => (opts as { workspaceKey?: string } | undefined)?.workspaceKey === WORKSPACE),
      'create 侧 useSessions 不得在显式空根时发无 workspaceKey 全量请求'
    ).toBe(true)
  })

  it('2026-12-17 R-4：活动会话加载中 → 不继承 agent 默认根创建默认会话；不发无过滤请求', async () => {
    mocks.activeSessionIdMap = { [AGENT_KEY]: 'session-still-loading' }
    mocks.activeSession = null
    mocks.listSessions.mockResolvedValue({ data: [], total: 0, limit: 20, offset: 0 })
    mocks.createSession.mockResolvedValue(makeEntity('session-wrong-repo', AGENT_KEY))

    render(<Harness create />)
    await settle(50)

    let created: unknown = 'unset'
    await act(async () => {
      created = await createRef.current()
    })
    await settle()

    expect(created).toBeNull()
    expect(mocks.createSession).not.toHaveBeenCalled()
    expect(mocks.toastInfo).toHaveBeenCalled()
    expect(
      mocks.listSessions.mock.calls.every(([, opts]) => (opts as { workspaceKey?: string } | undefined)?.workspaceKey === WORKSPACE)
    ).toBe(true)
  })

  it('2026-12-17 #1 冷启动恢复挂起：persisted 存在但 activeSessionId 未设 → 不创建默认会话、不发无过滤请求', async () => {
    rememberLastActiveSessionId(AGENT_KEY, 'session-persisted-cold')
    mocks.activeSessionIdMap = {}
    mocks.activeSession = null
    mocks.listSessions.mockResolvedValue({ data: [], total: 0, limit: 20, offset: 0 })
    mocks.createSession.mockResolvedValue(makeEntity('session-cold-default-wrong', AGENT_KEY))

    render(<Harness create />)
    await settle(50)

    let created: unknown = 'unset'
    await act(async () => {
      created = await createRef.current()
    })
    await settle()

    expect(created).toBeNull()
    expect(mocks.createSession, '恢复挂起期不得在默认仓建会话').not.toHaveBeenCalled()
    expect(mocks.toastInfo).toHaveBeenCalled()
    expect(
      mocks.listSessions.mock.calls.every(([, opts]) => (opts as { workspaceKey?: string } | undefined)?.workspaceKey === WORKSPACE)
    ).toBe(true)
  })
})

describe('F21 R17 D5 1b：列表变更事件驱动刷新（AgentSession_ListChanged）', () => {
  it('【红侧】订阅已注册（观测动作发生性）⇒ 匹配 agentId 广播触发重拉；异 agent 不打扰', async () => {
    mocks.listSessions.mockResolvedValue({ data: [], total: 0, limit: 20, offset: 0 })

    render(<Harness create={false} />)
    await waitFor(() => expect(mocks.listSessions).toHaveBeenCalled())
    await settle()
    expect(listRef.current.sessions.length).toBe(0)

    // 器械自检：无订阅则事件面判据当前不可判定（修前此处红——订阅缺失）
    expect(
      mocks.listChangedSubs.length,
      'useSessions 必须注册 onSessionsListChanged 订阅（修前零订阅 ⇒ 事件面刷新不可达）'
    ).toBeGreaterThan(0)

    // 服务端出现新行 + 广播（创建/登记事件形态）⇒ 重拉可见
    mocks.listSessions.mockResolvedValue({
      data: [makeEntity('session-d5-evt', AGENT_EVT)],
      total: 1,
      limit: 20,
      offset: 0
    })
    await fireSessionsListChanged({ agentId: AGENT_EVT })
    await waitFor(() =>
      expect(listRef.current.sessions.map((s) => s.id), '广播（本 agent）⇒ 列表重拉含新行').toContain(
        'session-d5-evt'
      )
    )

    // 反事实：异 agentId 广播不得触发本列表重拉（无谓刷新护栏）
    const callsBefore = mocks.listSessions.mock.calls.length
    await fireSessionsListChanged({ agentId: 'agent-other' })
    expect(mocks.listSessions.mock.calls.length, '异 agent 广播不重拉').toBe(callsBefore)

    // 全量广播（agentId=null，回填批形态）⇒ 重拉
    await fireSessionsListChanged({ agentId: null })
    await waitFor(() =>
      expect(mocks.listSessions.mock.calls.length, '全量广播（null）⇒ 重拉').toBeGreaterThan(callsBefore)
    )
  })
})
