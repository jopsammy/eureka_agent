/**
 * 2026-11-16 会话列表翻页修复 —— useSessions 分页面（total / hasMore / loadMore）。
 *
 * 变更档：.trae/documents/20261116_模块0_会话列表翻页修复.md
 * 背景（dev-58 实证）：列表首屏 20 行、服务端 total=2374，但渲染层拿不到可用于
 * 「已显示 n / 共 total」与「还有更多」判定的总数，也无显式翻页入口。
 * 本文件钉住 hook 契约：`total` 必须随列表返回值透出；`hasMore = sessions.length < total`；
 * `loadMore` 追加下一页（offset = pageIndex * pageSize）。
 *
 * 方法论（AGENTS §4.8）：vi.mock 一律 @renderer/ alias；mock 导出面完整；无 importOriginal。
 * SWR 缓存是模块级全局的 ⇒ 每个用例用独立 agentId（独立 key = 独立缓存），否则用例间互相污染。
 */
import { act, render, waitFor } from '@testing-library/react'
import type { PropsWithChildren } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

const mocks = vi.hoisted(() => ({
  listSessions: vi.fn(),
  dispatch: vi.fn(),
  listChangedSubs: [] as Array<(data: { agentId?: string | null }) => void>,
  sessionChanged: null as null | ((data: unknown) => void)
}))

const WORKSPACE = 'd:\\eureka_agent'

vi.mock('@renderer/api/agent', () => ({ DEFAULT_SESSION_PAGE_SIZE: 20 }))

vi.mock('@renderer/hooks/agents/useAgentClient', () => ({
  useAgentClient: () => ({
    getSessionPaths: (agentId: string) => ({
      base: `/v1/agents/${agentId}/sessions`,
      withId: (id: string) => `/v1/agents/${agentId}/sessions/${id}`
    }),
    listSessions: mocks.listSessions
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
let currentAgentId = 'agent-paging-0'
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
  created_at: '2026-11-16T00:00:00.000Z',
  updated_at: '2026-11-16T00:00:00.000Z'
})

const settle = async (ms = 60) => {
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, ms))
  })
}

/** 请求参数形态（listSessions(agentId, { limit, offset, workspaceKey })）。 */
const offsetsRequested = () =>
  mocks.listSessions.mock.calls.map((call) => (call[1] as { offset?: number } | undefined)?.offset)

beforeEach(() => {
  agentSeq += 1
  currentAgentId = `agent-paging-${agentSeq}`
  mocks.listSessions.mockReset()
  mocks.dispatch.mockClear()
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
})

describe('useSessions 分页契约（2026-11-16 会话列表翻页修复）', () => {
  it('返回 total 并据 total 计算 hasMore；loadMore 按 offset=20 追加下一页', async () => {
    const page1 = Array.from({ length: 20 }, (_, i) => makeEntity(`s-${i + 1}`))
    const page2 = Array.from({ length: 3 }, (_, i) => makeEntity(`s-${i + 21}`))
    // 按 offset 分发（不依赖调用次序）：offset=0 → 第 1 页；offset=20 → 第 2 页
    mocks.listSessions.mockImplementation(async (_agentId: string, params: { offset?: number }) =>
      (params?.offset ?? 0) === 0
        ? { data: page1, total: 23, limit: 20, offset: 0 }
        : { data: page2, total: 23, limit: 20, offset: 20 }
    )

    render(<Harness />)
    await waitFor(() => expect(mocks.listSessions).toHaveBeenCalled())
    await settle()

    // 器械自检：首屏确实只有一页请求（offset=0）
    expect(offsetsRequested()).toContain(0)
    expect(offsetsRequested()).not.toContain(20)

    // total 透出（footer 文案「共 {total}」依赖它）
    expect(hookRef.current.total, 'useSessions 必须返回 total').toBe(23)
    expect(hookRef.current.sessions.length).toBe(20)
    expect(hookRef.current.hasMore, '已显示 20 < 共 23 ⇒ 还有更多').toBe(true)

    await act(async () => {
      hookRef.current.loadMore()
    })
    await waitFor(() => expect(offsetsRequested(), 'loadMore 必须请求第二页（offset=20）').toContain(20))
    await settle()

    expect(hookRef.current.sessions.length, '第二页必须被追加').toBe(23)
    expect(hookRef.current.hasMore, '已显示 23 = 共 23 ⇒ 无更多').toBe(false)
  })

  it('反事实：单页已满载时 hasMore=false，loadMore 不新增分页请求', async () => {
    mocks.listSessions.mockResolvedValue({
      data: Array.from({ length: 5 }, (_, i) => makeEntity(`only-${i + 1}`)),
      total: 5,
      limit: 20,
      offset: 0
    })

    render(<Harness />)
    await waitFor(() => expect(mocks.listSessions).toHaveBeenCalled())
    await settle()

    expect(hookRef.current.total).toBe(5)
    expect(hookRef.current.hasMore).toBe(false)

    const callsBefore = mocks.listSessions.mock.calls.length
    await act(async () => {
      hookRef.current.loadMore()
    })
    await settle()
    expect(mocks.listSessions.mock.calls.length, '无更多时 loadMore 不得新增请求').toBe(callsBefore)
    expect(offsetsRequested(), '不得出现分页 offset=20').not.toContain(20)
  })
})
