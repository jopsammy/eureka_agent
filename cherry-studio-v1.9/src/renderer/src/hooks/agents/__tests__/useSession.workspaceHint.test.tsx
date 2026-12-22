/**
 * 2026-12-22：useSession workspaceKey hint 透传 / 模块级 hint / hint 变化触发重拉。
 */
import { renderHook, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

const mocks = vi.hoisted(() => ({
  getSession: vi.fn()
}))

vi.mock('@renderer/hooks/agents/useAgentClient', () => ({
  useAgentClient: () => ({
    getSessionPaths: (agentId: string) => ({
      base: `/v1/agents/${agentId}/sessions`,
      withId: (id: string) => `/v1/agents/${agentId}/sessions/${id}`
    }),
    getSession: mocks.getSession
  })
}))

vi.mock('@renderer/hooks/agents/useUpdateSession', () => ({
  useUpdateSession: () => ({ updateSession: vi.fn(), updateModel: vi.fn() })
}))

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key }),
  initReactI18next: { type: '3rdParty', init: vi.fn() }
}))

import { getSessionWorkspaceKeyHint, setSessionWorkspaceKeyHint, useSession } from '../useSession'

describe('useSession workspaceKey hint（2026-12-22）', () => {
  beforeEach(() => {
    mocks.getSession.mockReset()
    mocks.getSession.mockResolvedValue({ id: 's-1', accessible_paths: [] })
    setSessionWorkspaceKeyHint('agent-hint-a', null)
    setSessionWorkspaceKeyHint('agent-hint-b', null)
  })

  it('显式 workspaceKey 透传到 client.getSession；模块级 hint 作为省略参数的兜底', async () => {
    const { unmount } = renderHook(() => useSession('agent-hint-a', 's-explicit', 'D:/RepoA'))
    await waitFor(() =>
      expect(mocks.getSession).toHaveBeenCalledWith('agent-hint-a', 's-explicit', 'D:/RepoA')
    )
    unmount()

    setSessionWorkspaceKeyHint('agent-hint-b', 'D:/RepoB')
    expect(getSessionWorkspaceKeyHint('agent-hint-b')).toBe('D:/RepoB')
    renderHook(() => useSession('agent-hint-b', 's-module'))
    await waitFor(() => expect(mocks.getSession).toHaveBeenCalledWith('agent-hint-b', 's-module', 'D:/RepoB'))
  })

  it('hint 变化触发 mutate 重拉（同一 session key，带新 hint）', async () => {
    const { rerender } = renderHook(({ hint }) => useSession('agent-hint-a', 's-hint-change', hint), {
      initialProps: { hint: undefined as string | undefined }
    })
    await waitFor(() => expect(mocks.getSession).toHaveBeenCalledTimes(1))

    rerender({ hint: 'D:/RepoChanged' })
    await waitFor(() =>
      expect(mocks.getSession).toHaveBeenCalledWith('agent-hint-a', 's-hint-change', 'D:/RepoChanged')
    )
  })
})
