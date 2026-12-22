/**
 * WP-A（2026-12-14）：会话级工程仓纯函数 + 上次活动会话持久化 + 初始化器恢复测试。
 */
import { act, renderHook, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

const mocks = vi.hoisted(() => ({
  dispatch: vi.fn(),
  setActiveSessionIdAction: vi.fn((payload: unknown) => ({ type: 'runtime/setActiveSessionId', payload })),
  listSessions: vi.fn(),
  getSession: vi.fn(),
  chatState: { activeAgentId: null as string | null, activeSessionIdMap: {} as Record<string, string | null> }
}))

vi.mock('@renderer/hooks/agents/useAgentClient', () => ({
  useAgentClient: () => ({ listSessions: mocks.listSessions, getSession: mocks.getSession })
}))

vi.mock('@renderer/hooks/useRuntime', () => ({
  useRuntime: () => ({ chat: mocks.chatState })
}))

vi.mock('@renderer/store', () => ({
  useAppDispatch: () => mocks.dispatch
}))

vi.mock('@renderer/store/runtime', () => ({
  setActiveSessionIdAction: mocks.setActiveSessionIdAction
}))

import {
  hasExplicitEmptyWorkspaceRoot,
  resolveEffectiveWorkspaceRoot,
  resolveInheritedAccessiblePaths,
  resolveWorkspaceListGating
} from '../agentWorkspace'
import {
  LAST_ACTIVE_SESSION_STORAGE_KEY,
  clearLastActiveSessionId,
  getLastActiveSessionId,
  isSessionNotFoundError,
  rememberLastActiveSessionId
} from '../lastActiveSession'
import { useAgentSessionInitializer } from '../useAgentSessionInitializer'
import { getSessionWorkspaceKeyHint, setSessionWorkspaceKeyHint } from '../useSession'

describe('WP-A agentWorkspace 纯函数', () => {
  const agent = { accessible_paths: ['D:/eureka_agent'] }

  it('resolveEffectiveWorkspaceRoot：活动会话显式空数组 → undefined（不得回退 agent 默认）', () => {
    expect(resolveEffectiveWorkspaceRoot({ accessible_paths: ['D:/repo2'] }, agent)).toBe('D:/repo2')
    expect(resolveEffectiveWorkspaceRoot({ accessible_paths: [] }, agent)).toBeUndefined()
    expect(resolveEffectiveWorkspaceRoot({ accessible_paths: ['   '] }, agent)).toBeUndefined()
    expect(resolveEffectiveWorkspaceRoot({ accessible_paths: ['  D:/repo3  '] }, agent)).toBe('D:/repo3')
    // 仅无 activeSession / 字段未定义（非数组）才回退既有 agent 默认
    expect(resolveEffectiveWorkspaceRoot(null, agent)).toBe('D:/eureka_agent')
    expect(resolveEffectiveWorkspaceRoot(undefined, agent)).toBe('D:/eureka_agent')
    expect(resolveEffectiveWorkspaceRoot({ accessible_paths: undefined }, agent)).toBe('D:/eureka_agent')
  })

  it('resolveInheritedAccessiblePaths：活动会话数组原样继承（含显式空数组→[]）', () => {
    expect(resolveInheritedAccessiblePaths({ accessible_paths: ['D:/repo2'] }, agent)).toEqual(['D:/repo2'])
    expect(resolveInheritedAccessiblePaths({ accessible_paths: [] }, agent)).toEqual([])
    // 仅无 activeSession / 字段未定义才回退 agent 默认
    expect(resolveInheritedAccessiblePaths(null, agent)).toEqual(['D:/eureka_agent'])
    expect(resolveInheritedAccessiblePaths({ accessible_paths: undefined }, agent)).toEqual(['D:/eureka_agent'])
    expect(resolveInheritedAccessiblePaths(null, null)).toEqual([])
  })

  it('hasExplicitEmptyWorkspaceRoot：区分显式空根与无活动会话/未定义', () => {
    expect(hasExplicitEmptyWorkspaceRoot({ accessible_paths: [] })).toBe(true)
    expect(hasExplicitEmptyWorkspaceRoot({ accessible_paths: ['  '] })).toBe(true)
    expect(hasExplicitEmptyWorkspaceRoot({ accessible_paths: ['D:/repo2'] })).toBe(false)
    expect(hasExplicitEmptyWorkspaceRoot({ accessible_paths: undefined })).toBe(false)
    expect(hasExplicitEmptyWorkspaceRoot(null)).toBe(false)
  })

  it('resolveWorkspaceListGating：活动会话加载中/失败不回退 agent 默认根，不发无过滤请求', () => {
    const loading = resolveWorkspaceListGating({
      activeSession: undefined,
      activeSessionId: 'session-uncached',
      agent
    })
    expect(loading).toEqual({ workspaceKey: undefined, explicitEmpty: false, pending: true, listReady: false })

    const failed = resolveWorkspaceListGating({
      activeSession: undefined,
      activeSessionId: 'session-broken',
      agent,
      sessionError: new Error('getSession failed')
    })
    expect(failed).toEqual({ workspaceKey: undefined, explicitEmpty: false, pending: false, listReady: false })
  })

  it('resolveWorkspaceListGating：无明确 workspace（agent 未就绪/无根）→ listReady=false；显式空根保持空根态', () => {
    expect(
      resolveWorkspaceListGating({ activeSession: null, activeSessionId: null, agent: undefined })
    ).toEqual({ workspaceKey: undefined, explicitEmpty: false, pending: false, listReady: false })
    expect(resolveWorkspaceListGating({ activeSession: null, agent: { accessible_paths: [] } })).toEqual({
      workspaceKey: undefined,
      explicitEmpty: false,
      pending: false,
      listReady: false
    })
    expect(
      resolveWorkspaceListGating({ activeSession: { accessible_paths: [] }, activeSessionId: 's-empty', agent })
    ).toEqual({ workspaceKey: undefined, explicitEmpty: true, pending: false, listReady: false })
  })

  it('2026-12-17 #1 恢复挂起：persisted 存在但 activeSessionId 未设/为 null → pending=true、listReady=false（不回退默认根）', () => {
    expect(
      resolveWorkspaceListGating({
        activeSession: undefined,
        activeSessionId: undefined,
        agent,
        persistedActiveSessionId: 'session-persisted'
      })
    ).toEqual({ workspaceKey: undefined, explicitEmpty: false, pending: true, listReady: false })
    expect(
      resolveWorkspaceListGating({
        activeSession: undefined,
        activeSessionId: null,
        agent,
        persistedActiveSessionId: 'session-persisted'
      })
    ).toEqual({ workspaceKey: undefined, explicitEmpty: false, pending: true, listReady: false })
    // 无 persisted 时才回到既有默认根行为
    expect(
      resolveWorkspaceListGating({
        activeSession: undefined,
        activeSessionId: undefined,
        agent,
        persistedActiveSessionId: null
      })
    ).toEqual({ workspaceKey: 'D:/eureka_agent', explicitEmpty: false, pending: false, listReady: true })
  })

  it('resolveWorkspaceListGating：已加载活动会话 / 无活动会话时回退 agent 默认根仍可用', () => {
    expect(
      resolveWorkspaceListGating({
        activeSession: { accessible_paths: ['D:/repo2'] },
        activeSessionId: 's-1',
        agent
      })
    ).toEqual({ workspaceKey: 'D:/repo2', explicitEmpty: false, pending: false, listReady: true })
    expect(resolveWorkspaceListGating({ activeSession: undefined, activeSessionId: null, agent })).toEqual({
      workspaceKey: 'D:/eureka_agent',
      explicitEmpty: false,
      pending: false,
      listReady: true
    })
  })

  it('2026-12-22：404 清空 active 后 fallbackWorkspaceKey 保留当前仓（不回退 agent 默认仓）', () => {
    expect(
      resolveWorkspaceListGating({
        activeSession: undefined,
        activeSessionId: null,
        agent,
        fallbackWorkspaceKey: 'D:/repoB'
      })
    ).toEqual({ workspaceKey: 'D:/repoB', explicitEmpty: false, pending: false, listReady: true })
    // 显式空根优先于 fallback（未选工程仓态不被旧仓 hint 复活）
    expect(
      resolveWorkspaceListGating({
        activeSession: { accessible_paths: [] },
        activeSessionId: 's-empty',
        agent,
        fallbackWorkspaceKey: 'D:/repoB'
      })
    ).toEqual({ workspaceKey: undefined, explicitEmpty: true, pending: false, listReady: false })
    // 有活动会话时以活动会话为准
    expect(
      resolveWorkspaceListGating({
        activeSession: { accessible_paths: ['D:/repoC'] },
        activeSessionId: 's-c',
        agent,
        fallbackWorkspaceKey: 'D:/repoB'
      })
    ).toEqual({ workspaceKey: 'D:/repoC', explicitEmpty: false, pending: false, listReady: true })
  })
})

describe('WP-A lastActiveSession 持久化', () => {
  beforeEach(() => {
    window.localStorage.clear()
  })

  it('remember → get 往返；非法/空 session 忽略', () => {
    expect(getLastActiveSessionId('agent-a')).toBeNull()
    rememberLastActiveSessionId('agent-a', 'session-1')
    expect(getLastActiveSessionId('agent-a')).toBe('session-1')
    rememberLastActiveSessionId('agent-a', '')
    expect(getLastActiveSessionId('agent-a')).toBe('session-1')
    expect(JSON.parse(window.localStorage.getItem(LAST_ACTIVE_SESSION_STORAGE_KEY) ?? '{}')).toEqual({
      'agent-a': 'session-1'
    })
  })

  it('clearLastActiveSessionId：清除失效持久化 id（其他 agent 保留）', () => {
    rememberLastActiveSessionId('agent-a', 'session-1')
    rememberLastActiveSessionId('agent-b', 'session-2')
    clearLastActiveSessionId('agent-a')
    expect(getLastActiveSessionId('agent-a')).toBeNull()
    expect(getLastActiveSessionId('agent-b')).toBe('session-2')
  })

  it('2026-12-17 N1 isSessionNotFoundError：仅明确 404/not found 为真；瞬时错误为假', () => {
    expect(isSessionNotFoundError(Object.assign(new Error('x'), { status: 404 }))).toBe(true)
    expect(isSessionNotFoundError(Object.assign(new Error('x'), { response: { status: 404 } }))).toBe(true)
    expect(isSessionNotFoundError(new Error('404 session not found'))).toBe(true)
    expect(isSessionNotFoundError(Object.assign(new Error('x'), { cause: { status: 404 } }))).toBe(true)
    expect(isSessionNotFoundError(new Error('network timeout'))).toBe(false)
    expect(isSessionNotFoundError(new Error('502 bad gateway'))).toBe(false)
    expect(isSessionNotFoundError(new Error('getaddrinfo ENOTFOUND'))).toBe(false)
  })
})

describe('WP-A useAgentSessionInitializer 重启恢复上次活动会话', () => {
  beforeEach(() => {
    mocks.dispatch.mockClear()
    mocks.setActiveSessionIdAction.mockClear()
    mocks.listSessions.mockReset()
    mocks.getSession.mockReset()
    mocks.chatState.activeAgentId = null
    mocks.chatState.activeSessionIdMap = {}
    window.localStorage.clear()
    setSessionWorkspaceKeyHint('agent-a', null)
  })

  it('持久化会话存在 → 直接 getSession 校验恢复（不拉全局无过滤列表，不受前 20 限制）', async () => {
    rememberLastActiveSessionId('agent-a', 'session-persisted')
    mocks.getSession.mockResolvedValue({ id: 'session-persisted' })
    mocks.chatState.activeAgentId = 'agent-a'

    renderHook(() => useAgentSessionInitializer())

    await waitFor(() => {
      expect(mocks.setActiveSessionIdAction).toHaveBeenCalledWith({
        agentId: 'agent-a',
        sessionId: 'session-persisted'
      })
    })
    expect(mocks.getSession).toHaveBeenCalledWith('agent-a', 'session-persisted')
    expect(mocks.listSessions, '不得再用全局无 workspaceKey 列表恢复').not.toHaveBeenCalled()
  })

  it('持久化 id 失效（getSession 返回 null）→ 清持久化并保守置 null（不跨仓挑首项）', async () => {
    rememberLastActiveSessionId('agent-a', 'session-deleted')
    mocks.getSession.mockResolvedValue(null)
    mocks.chatState.activeAgentId = 'agent-a'

    renderHook(() => useAgentSessionInitializer())

    await waitFor(() => {
      expect(mocks.setActiveSessionIdAction).toHaveBeenCalledWith({ agentId: 'agent-a', sessionId: null })
    })
    expect(getLastActiveSessionId('agent-a')).toBeNull()
    expect(mocks.listSessions, '不得回退全局无过滤列表 sessions[0]').not.toHaveBeenCalled()
  })

  it('2026-12-17 #2 瞬时错误（getSession 抛错）→ 保留 persisted、不置 null（不跨仓 fallback），不拉全局列表', async () => {
    rememberLastActiveSessionId('agent-a', 'session-broken')
    mocks.getSession.mockRejectedValue(new Error('network down'))
    mocks.chatState.activeAgentId = 'agent-a'

    renderHook(() => useAgentSessionInitializer())

    await waitFor(() => expect(mocks.getSession).toHaveBeenCalledWith('agent-a', 'session-broken'))
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 20))
    })
    expect(getLastActiveSessionId('agent-a'), '瞬时错误不得清持久化').toBe('session-broken')
    expect(mocks.setActiveSessionIdAction, '瞬时错误不得置 null 触发跨仓默认首项').not.toHaveBeenCalled()
    expect(mocks.listSessions).not.toHaveBeenCalled()
  })

  it('2026-12-17 #2 明确不存在（404）→ 清持久化并置 null 回到默认选择流程', async () => {
    rememberLastActiveSessionId('agent-a', 'session-gone')
    mocks.getSession.mockRejectedValue(Object.assign(new Error('404 Not Found'), { status: 404 }))
    mocks.chatState.activeAgentId = 'agent-a'

    renderHook(() => useAgentSessionInitializer())

    await waitFor(() => {
      expect(mocks.setActiveSessionIdAction).toHaveBeenCalledWith({ agentId: 'agent-a', sessionId: null })
    })
    expect(getLastActiveSessionId('agent-a')).toBeNull()
    expect(mocks.listSessions).not.toHaveBeenCalled()
  })

  it('无持久化 id → 不拉全局无过滤列表挑 sessions[0]，保守置 null 交由当前仓列表选择', async () => {
    mocks.chatState.activeAgentId = 'agent-a'

    renderHook(() => useAgentSessionInitializer())

    await waitFor(() => {
      expect(mocks.setActiveSessionIdAction).toHaveBeenCalledWith({ agentId: 'agent-a', sessionId: null })
    })
    expect(mocks.listSessions).not.toHaveBeenCalled()
    expect(mocks.getSession).not.toHaveBeenCalled()
  })

  it('2026-12-22：持久化恢复可透传当前仓 hint，并以恢复会话根更新 hint', async () => {
    setSessionWorkspaceKeyHint('agent-a', 'D:/repoB')
    rememberLastActiveSessionId('agent-a', 'session-persisted')
    mocks.getSession.mockResolvedValue({
      id: 'session-persisted',
      accessible_paths: ['D:/repoC']
    })
    mocks.chatState.activeAgentId = 'agent-a'

    renderHook(() => useAgentSessionInitializer())

    await waitFor(() => {
      expect(mocks.getSession).toHaveBeenCalledWith('agent-a', 'session-persisted', 'D:/repoB')
    })
    await waitFor(() => expect(getSessionWorkspaceKeyHint('agent-a')).toBe('D:/repoC'))
  })

  it('活动会话变化 → 记录为上次活动会话', async () => {
    mocks.listSessions.mockResolvedValue({ data: [] })
    mocks.chatState.activeAgentId = 'agent-a'
    mocks.chatState.activeSessionIdMap = { 'agent-a': 'session-active' }

    const { rerender } = renderHook(() => useAgentSessionInitializer())
    // 已存在 key ⇒ 不触发初始化拉取；仅记录持久化
    expect(mocks.listSessions).not.toHaveBeenCalled()
    await act(async () => {
      await waitFor(() => expect(getLastActiveSessionId('agent-a')).toBe('session-active'))
    })
    mocks.chatState.activeSessionIdMap = { 'agent-a': 'session-other' }
    rerender()
    await waitFor(() => expect(getLastActiveSessionId('agent-a')).toBe('session-other'))
  })
})
