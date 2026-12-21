/**
 * 2026-12-17 BK：GUI 初始工程仓传递（renderer 侧）— jsdom `renderer` project 单测。
 *
 * 判据：
 * - launchTui：有非空 workspaceRoot → `api.spawn({ workspaceRoot })`；无/空 → `api.spawn()`（无参）；
 * - 纯 helper `resolveTuiSpawnPayload`：trim 后非空才产出载荷，否则 undefined；
 * - LaunchTuiButton：单击把当前活动会话工程仓根传给 spawn；无活动会话 / 显式空根 → 不传参。
 */
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import LaunchTuiButton from '@renderer/pages/agents/components/LaunchTuiButton'
import { spawnLatch } from '@renderer/pages/agents/components/eurekaSpawnLatch'
import { launchTui, resolveTuiSpawnPayload } from '@renderer/pages/agents/components/eurekaTuiLaunch'

const mocks = {
  chat: { activeAgentId: null as string | null, activeSessionIdMap: {} as Record<string, string | null> },
  session: null as { accessible_paths?: string[] | null } | null,
  agent: null as { accessible_paths?: string[] | null } | null
}

vi.mock('@renderer/hooks/useRuntime', () => ({
  useRuntime: () => ({ chat: mocks.chat }),
  modelGenerating: () => Promise.resolve()
}))

vi.mock('@renderer/hooks/agents/useSession', () => ({
  useSession: () => ({ session: mocks.session })
}))

vi.mock('@renderer/hooks/agents/useAgent', () => ({
  useAgent: () => ({ agent: mocks.agent })
}))

const spawn = vi.fn()
const toast = { info: vi.fn(), success: vi.fn(), error: vi.fn(), warning: vi.fn() }

beforeEach(() => {
  mocks.chat = { activeAgentId: null, activeSessionIdMap: {} }
  mocks.session = null
  mocks.agent = null
  spawn.mockReset()
  spawn.mockResolvedValue({ success: true, data: { pid: 4321 } })
  toast.info.mockReset()
  toast.success.mockReset()
  toast.error.mockReset()
  spawnLatch.end()
  vi.stubGlobal('api', { eurekaTui: { spawn } })
  vi.stubGlobal('toast', toast)
})

afterEach(() => {
  spawnLatch.end()
  cleanup()
})

describe('BK · resolveTuiSpawnPayload / launchTui 纯逻辑', () => {
  it('resolveTuiSpawnPayload：非空序列化，空白/缺省 undefined', () => {
    expect(resolveTuiSpawnPayload('D:/repo-a')).toEqual({ workspaceRoot: 'D:/repo-a' })
    expect(resolveTuiSpawnPayload('  D:/repo-a  ')).toEqual({ workspaceRoot: 'D:/repo-a' })
    expect(resolveTuiSpawnPayload('')).toBeUndefined()
    expect(resolveTuiSpawnPayload('   ')).toBeUndefined()
    expect(resolveTuiSpawnPayload(null)).toBeUndefined()
    expect(resolveTuiSpawnPayload(undefined)).toBeUndefined()
  })

  it('launchTui 有 workspaceRoot → spawn({ workspaceRoot })', async () => {
    const res = await launchTui({ spawn }, toast, { workspaceRoot: 'D:/repo-a' })
    expect(res).toEqual({ ok: true, pid: 4321 })
    expect(spawn).toHaveBeenCalledTimes(1)
    expect(spawn).toHaveBeenCalledWith({ workspaceRoot: 'D:/repo-a' })
  })

  it('launchTui 无 workspaceRoot → spawn() 无参（保持既有调用形状）', async () => {
    await launchTui({ spawn }, toast)
    await launchTui({ spawn }, toast, {})
    await launchTui({ spawn }, toast, { workspaceRoot: '   ' })
    expect(spawn).toHaveBeenCalledTimes(3)
    for (const call of spawn.mock.calls) {
      expect(call).toEqual([])
    }
  })
})

describe('BK · LaunchTuiButton 单击传递当前活动会话工程仓根', () => {
  it('活动会话 accessible_paths[0] → spawn({ workspaceRoot })', async () => {
    mocks.chat = { activeAgentId: 'agent-a', activeSessionIdMap: { 'agent-a': 'session-a' } }
    mocks.session = { accessible_paths: ['  D:/repo-active  '] }
    mocks.agent = { accessible_paths: ['D:/eureka_agent'] }
    render(<LaunchTuiButton dev />)
    fireEvent.click(screen.getByRole('button', { name: '新建 TUI' }))
    await waitFor(() => expect(spawn).toHaveBeenCalledTimes(1))
    expect(spawn).toHaveBeenCalledWith({ workspaceRoot: 'D:/repo-active' })
  })

  it('无活动会话（无 session/agent 数据）→ spawn() 不传参', async () => {
    render(<LaunchTuiButton dev />)
    fireEvent.click(screen.getByRole('button', { name: '新建 TUI' }))
    await waitFor(() => expect(spawn).toHaveBeenCalledTimes(1))
    expect(spawn.mock.calls[0]).toEqual([])
  })

  it('activeSessionId 存在但 session 未加载（agent 有默认根）→ pending，不回退 agent 默认，spawn() 不传参', async () => {
    mocks.chat = { activeAgentId: 'agent-a', activeSessionIdMap: { 'agent-a': 'session-loading' } }
    mocks.session = null
    mocks.agent = { accessible_paths: ['D:/eureka_agent'] }
    render(<LaunchTuiButton dev />)
    fireEvent.click(screen.getByRole('button', { name: '新建 TUI' }))
    await waitFor(() => expect(spawn).toHaveBeenCalledTimes(1))
    expect(spawn.mock.calls[0]).toEqual([])
  })

  it('活动会话显式空根（accessible_paths=[]）→ 不回退 agent 默认，spawn() 不传参', async () => {
    mocks.chat = { activeAgentId: 'agent-a', activeSessionIdMap: { 'agent-a': 'session-empty' } }
    mocks.session = { accessible_paths: [] }
    mocks.agent = { accessible_paths: ['D:/eureka_agent'] }
    render(<LaunchTuiButton dev />)
    fireEvent.click(screen.getByRole('button', { name: '新建 TUI' }))
    await waitFor(() => expect(spawn).toHaveBeenCalledTimes(1))
    expect(spawn.mock.calls[0]).toEqual([])
  })
})
