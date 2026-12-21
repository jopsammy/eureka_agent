// f47 本地纯对话降级（Leaf-B / B3）：降级态强制绑定 eureka-local 模型 + 恢复自愈。
// 直接测 EurekaAgentService.ensureSessionModel（会话级、幂等、fail-open），不启真实核/llama。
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

type Service = {
  ensureSessionModel: (
    s: Record<string, unknown>,
    getProviders?: unknown,
    degraded?: boolean
  ) => Promise<Record<string, unknown>>
}

async function loadService(): Promise<Service> {
  vi.resetModules()
  const mod = await import('../EurekaAgentService')
  const { resetBeforeFirstPromptHandlers } = await import('../../../idepanel/sessionBaseline')
  resetBeforeFirstPromptHandlers()
  return new mod.default() as unknown as Service
}

const localProvider = () => ({
  id: 'eureka-local',
  name: 'Eureka Local (Degraded)',
  type: 'openai',
  apiKey: 'dummy',
  enabled: true,
  models: [{ id: 'qwen2.5-0.5b-instruct-q3_k_m', provider: 'eureka-local', name: 'Qwen2.5' }]
})

const standardProvider = (over: Record<string, unknown> = {}) => ({
  id: 'deepseek',
  apiKey: 'sk-standard',
  enabled: true,
  models: [{ id: 'deepseek-flash', provider: 'deepseek', name: 'deepseek-flash' }],
  ...over
})

const LOCAL_REF = 'eureka-local:qwen2.5-0.5b-instruct-q3_k_m'

describe('f47 降级模型绑定（ensureSessionModel）', () => {
  beforeEach(() => {
    hoisted.getAvailableProviders.mockReset()
    hoisted.updateSession.mockReset()
    hoisted.updateSession.mockResolvedValue({})
  })

  it('degraded=true → 强制绑定 eureka-local:<model> 并写库', async () => {
    hoisted.getAvailableProviders.mockResolvedValue([localProvider()])
    const service = await loadService()
    const session: Record<string, unknown> = { id: 's1', agent_id: 'a1', model: '' }

    const out = await service.ensureSessionModel(session, undefined, true)

    expect(out.model).toBe(LOCAL_REF)
    expect(hoisted.updateSession).toHaveBeenCalledWith('a1', 's1', { model: LOCAL_REF })
  })

  it('degraded=true 且已绑定标准模型 → 覆盖为本地模型（降级强制，不保留标准残留）', async () => {
    hoisted.getAvailableProviders.mockResolvedValue([localProvider()])
    const service = await loadService()
    const session: Record<string, unknown> = { id: 's2', agent_id: 'a1', model: 'deepseek:deepseek-flash' }

    const out = await service.ensureSessionModel(session, undefined, true)

    expect(out.model).toBe(LOCAL_REF)
    expect(hoisted.updateSession).toHaveBeenCalledWith('a1', 's2', { model: LOCAL_REF })
  })

  it('RED 反事实：degraded 时仍保留标准模型（未强制本地）必须被抓', async () => {
    hoisted.getAvailableProviders.mockResolvedValue([localProvider()])
    const service = await loadService()
    const session: Record<string, unknown> = { id: 's3', agent_id: 'a1', model: 'deepseek:deepseek-flash' }

    const out = await service.ensureSessionModel(session, undefined, true)

    expect(out.model).not.toBe('deepseek:deepseek-flash')
  })

  it('非降级 + 残留 eureka-local 绑定 → 恢复自愈到首个标准模型', async () => {
    hoisted.getAvailableProviders.mockResolvedValue([standardProvider()])
    const service = await loadService()
    const session: Record<string, unknown> = { id: 's4', agent_id: 'a1', model: LOCAL_REF }

    const out = await service.ensureSessionModel(session, undefined, false)

    expect(out.model).toBe('deepseek:deepseek-flash')
    expect(hoisted.updateSession).toHaveBeenCalledWith('a1', 's4', { model: 'deepseek:deepseek-flash' })
  })

  it('非降级 + 已绑定标准模型 → 幂等零动作（不查 provider/不写库，旧行为不变）', async () => {
    const service = await loadService()
    const session: Record<string, unknown> = { id: 's5', agent_id: 'a1', model: 'deepseek:deepseek-flash' }

    const out = await service.ensureSessionModel(session, undefined, false)

    expect(out.model).toBe('deepseek:deepseek-flash')
    expect(hoisted.getAvailableProviders).not.toHaveBeenCalled()
    expect(hoisted.updateSession).not.toHaveBeenCalled()
  })
})
