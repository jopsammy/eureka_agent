/**
 * useEurekaEngage · resource_tight 非阻断显式提示（2026-12-19 人类裁决）。
 *
 * 钉住：
 * - ready + warning → window.toast.warning 显式提醒（中文文案），仍成功返回 agent；
 * - ready 无 warning → 不弹 warning；
 * - window.toast.warning 不可用 / 抛错 → 安全降级，不影响 ready 返回。
 */
import { act, renderHook } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

const mocks = vi.hoisted(() => ({
  ensure: vi.fn(),
  toastWarning: vi.fn(),
  setActiveAgentId: vi.fn(async () => {}),
  agents: [{ id: 'agent-1', type: 'eureka', name: 'Eureka Agent' }] as Array<{
    id: string
    type: string
    name?: string
  }>
}))

vi.mock('@logger', () => ({
  loggerService: {
    withContext: () => ({ info: vi.fn(), warn: vi.fn(), error: vi.fn(), debug: vi.fn() })
  }
}))

vi.mock('@renderer/hooks/agents/useActiveAgent', () => ({
  useActiveAgent: () => ({ setActiveAgentId: mocks.setActiveAgentId })
}))

vi.mock('@renderer/hooks/agents/useAgentClient', () => ({
  useAgentClient: () => ({ getModels: vi.fn() })
}))

vi.mock('@renderer/hooks/agents/useAgents', () => ({
  useAgents: () => ({ agents: mocks.agents, addAgent: vi.fn() })
}))

vi.mock('@renderer/hooks/useApiServer', () => ({
  useApiServer: () => ({ apiServerRunning: false, startApiServer: vi.fn() })
}))

vi.mock('@renderer/hooks/useProvider', () => ({
  useAllProviders: () => []
}))

vi.mock('@renderer/services/ApiService', () => ({
  fetchModels: vi.fn(async () => [])
}))

vi.mock('@renderer/store', () => ({
  useAppDispatch: () => (action: unknown) => action
}))

vi.mock('@renderer/store/llm', () => ({
  updateProvider: (payload: unknown) => payload
}))

vi.mock('@renderer/types', () => ({
  AgentConfigurationSchema: { parse: (value: unknown) => value }
}))

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string, opts?: { defaultValue?: string }) => opts?.defaultValue ?? key
  })
}))

import { notifyRuntimeResourceWarning, useEurekaEngage } from '../useEurekaEngage'

const READY_WARNING = {
  code: 'resource_tight',
  message: '系统内存偏紧，可继续启动，但规模化推进可能受限',
  availableMemoryMb: 4096,
  warnBelowMb: 6144,
  blockBelowMb: 3072
}

describe('useEurekaEngage · resource_tight 非阻断显式提示（2026-12-19）', () => {
  beforeEach(() => {
    mocks.ensure.mockReset()
    mocks.toastWarning.mockReset()
    mocks.setActiveAgentId.mockClear()
    ;(window as unknown as { api: unknown }).api = { eurekaRuntime: { ensure: mocks.ensure } }
    ;(window as unknown as { toast: unknown }).toast = {
      warning: mocks.toastWarning,
      error: vi.fn()
    }
  })

  it('ready + warning → toast.warning 显式提醒，仍成功返回 agent', async () => {
    mocks.ensure.mockResolvedValue({
      state: 'ready',
      operationId: 'op-1',
      handles: { agentId: 'agent-1' },
      steps: {},
      timings: {},
      warning: READY_WARNING
    })
    const { result } = renderHook(() => useEurekaEngage())
    let agent: { id?: string } | undefined
    await act(async () => {
      agent = await result.current.engage('click')
    })
    expect(agent?.id).toBe('agent-1')
    expect(mocks.setActiveAgentId).toHaveBeenCalledWith('agent-1')
    expect(mocks.toastWarning).toHaveBeenCalledTimes(1)
    const msg = mocks.toastWarning.mock.calls[0][0] as string
    expect(msg).toContain('系统内存偏紧')
    expect(msg).toContain('规模化推进可能受限')
    // 红先证：反事实（未提示）必须抛错
    expect(() => expect(mocks.toastWarning).not.toHaveBeenCalled()).toThrow()
  })

  it('ready 无 warning → 不弹 warning toast', async () => {
    mocks.ensure.mockResolvedValue({
      state: 'ready',
      operationId: 'op-2',
      handles: { agentId: 'agent-1' },
      steps: {},
      timings: {}
    })
    const { result } = renderHook(() => useEurekaEngage())
    let agent: { id?: string } | undefined
    await act(async () => {
      agent = await result.current.engage('click')
    })
    expect(agent?.id).toBe('agent-1')
    expect(mocks.toastWarning).not.toHaveBeenCalled()
  })

  it('window.toast.warning 不可用或抛错 → 安全降级，不影响 ready 返回', async () => {
    mocks.ensure.mockResolvedValue({
      state: 'ready',
      handles: { agentId: 'agent-1' },
      steps: {},
      timings: {},
      warning: READY_WARNING
    })
    const { result } = renderHook(() => useEurekaEngage())
    delete (window as unknown as { toast?: unknown }).toast
    let agent: { id?: string } | undefined
    await act(async () => {
      agent = await result.current.engage('click')
    })
    expect(agent?.id).toBe('agent-1')

    ;(window as unknown as { toast: unknown }).toast = {
      warning: () => {
        throw new Error('toast boom')
      }
    }
    let agent2: { id?: string } | undefined
    await act(async () => {
      agent2 = await result.current.engage('retry')
    })
    expect(agent2?.id).toBe('agent-1')
  })

  it('notifyRuntimeResourceWarning：无 warning / toast 缺失或抛错均安全返回 false', () => {
    expect(notifyRuntimeResourceWarning(undefined, 'x', { warning: mocks.toastWarning })).toBe(false)
    expect(notifyRuntimeResourceWarning({ code: 'resource_tight' }, 'x', null)).toBe(false)
    expect(
      notifyRuntimeResourceWarning({ code: 'resource_tight' }, 'x', {
        warning: () => {
          throw new Error('boom')
        }
      })
    ).toBe(false)
    expect(notifyRuntimeResourceWarning({ code: 'resource_tight' }, 'x', { warning: mocks.toastWarning })).toBe(true)
    expect(mocks.toastWarning).toHaveBeenCalledWith('x')
  })
})
