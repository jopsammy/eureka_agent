// D3-A（2026-10-20）：eureka 会话空 model 自愈（先红后绿）。
// 背景：bootstrap 早于渲染层 seed → agent 行 model='' → 无重试 → 回合静默回退核默认。
// 本族直接测 EurekaAgentService.ensureSessionModel（会话级、幂等、fail-open）。
import { beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  getAvailableProviders: vi.fn(),
  updateSession: vi.fn()
}))

vi.mock('@main/apiServer/utils', () => ({
  getAvailableProviders: hoisted.getAvailableProviders
}))

vi.mock('@main/services/OpenCodeKernelManager', () => ({
  openCodeKernelManager: { ensureReady: vi.fn() },
  buildKernelProviderConfig: vi.fn(() => ({ key: 'mock', config: { models: {} } }))
}))

vi.mock('../SessionService', () => ({
  sessionService: { updateSession: hoisted.updateSession }
}))

type Service = { ensureSessionModel: (s: Record<string, unknown>) => Promise<Record<string, unknown>> }

async function loadService(): Promise<Service> {
  vi.resetModules()
  const mod = await import('../EurekaAgentService')
  const { resetBeforeFirstPromptHandlers } = await import('../../../idepanel/sessionBaseline')
  resetBeforeFirstPromptHandlers()
  return new mod.default() as unknown as Service
}

const provider = (over: Record<string, unknown> = {}) => ({
  id: 'deepseek',
  apiKey: 'test-placeholder-key',
  enabled: true,
  models: [{ id: 'deepseek-flash', provider: 'deepseek', name: 'deepseek-flash' }],
  ...over
})

describe('D3-A ensureSessionModel（空绑定自愈）', () => {
  beforeEach(() => {
    hoisted.getAvailableProviders.mockReset()
    hoisted.updateSession.mockReset()
    hoisted.updateSession.mockResolvedValue({})
  })

  it('空 model + 可用 provider → 绑定 provider:model 并 patch 会话', async () => {
    hoisted.getAvailableProviders.mockResolvedValue([provider()])
    const service = await loadService()
    const session: Record<string, unknown> = { id: 's1', agent_id: 'a1', model: '' }

    const out = await service.ensureSessionModel(session)

    expect(out.model).toBe('deepseek:deepseek-flash')
    expect(hoisted.updateSession).toHaveBeenCalledTimes(1)
    expect(hoisted.updateSession).toHaveBeenCalledWith('a1', 's1', { model: 'deepseek:deepseek-flash' })
  })

  it('无可用 provider → 原样返回且不写库（fail-open）', async () => {
    hoisted.getAvailableProviders.mockResolvedValue([])
    const service = await loadService()
    const session: Record<string, unknown> = { id: 's2', agent_id: 'a1', model: '' }

    const out = await service.ensureSessionModel(session)

    expect(out.model).toBe('')
    expect(hoisted.updateSession).not.toHaveBeenCalled()
  })

  it('provider 缺 apiKey → 跳过并原样返回', async () => {
    hoisted.getAvailableProviders.mockResolvedValue([provider({ apiKey: '' })])
    const service = await loadService()
    const session: Record<string, unknown> = { id: 's3', agent_id: 'a1', model: '' }

    const out = await service.ensureSessionModel(session)

    expect(out.model).toBe('')
    expect(hoisted.updateSession).not.toHaveBeenCalled()
  })

  it('已绑定 model → 幂等零动作（不查 provider/不写库）', async () => {
    const service = await loadService()
    const session: Record<string, unknown> = { id: 's4', agent_id: 'a1', model: 'deepseek:deepseek-flash' }

    const out = await service.ensureSessionModel(session)

    expect(out.model).toBe('deepseek:deepseek-flash')
    expect(hoisted.getAvailableProviders).not.toHaveBeenCalled()
    expect(hoisted.updateSession).not.toHaveBeenCalled()
  })

  it('写库失败 → 原样返回（fail-open，不抛出）', async () => {
    hoisted.getAvailableProviders.mockResolvedValue([provider()])
    hoisted.updateSession.mockRejectedValue(new Error('db down'))
    const service = await loadService()
    const session: Record<string, unknown> = { id: 's5', agent_id: 'a1', model: '' }

    const out = await service.ensureSessionModel(session)

    expect(out.model).toBe('')
  })
})

describe('D3-A RED 反事实（旧行为必须不成立）', () => {
  beforeEach(() => {
    hoisted.getAvailableProviders.mockReset()
    hoisted.updateSession.mockReset()
    hoisted.updateSession.mockResolvedValue({})
  })

  // 旧契约 = 空 model 永久保持空（不重试）。修复后该断言必须失败；
  // 若代码回退到旧行为，本用例会「意外通过」→ 套件红。
  it.fails('空 model 保持空（旧行为）', async () => {
    hoisted.getAvailableProviders.mockResolvedValue([provider()])
    const service = await loadService()
    const session: Record<string, unknown> = { id: 'r1', agent_id: 'a1', model: '' }

    const out = await service.ensureSessionModel(session)

    expect(out.model).toBe('')
  })
})
