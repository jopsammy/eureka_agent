// Phase-2（2026-12-01）：发送路径优化单测——(b) provider 合并 / (c) opencode.json mtime+size 缓存 /
// (B) part.reasoning.* → reasoning chunk 映射。红先证：每族含 RED 反事实（it.fails，修复后必败）+ GREEN。
// 依赖 tests/main.setup.ts 的 node:fs 全局 mock（statSync/readFileSync/writeFileSync/mkdirSync 均为 vi.fn）。
import fs from 'node:fs'
import { beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  getAvailableProviders: vi.fn(),
  updateSession: vi.fn()
}))

vi.mock('@main/apiServer/utils', () => ({
  getAvailableProviders: hoisted.getAvailableProviders
}))

vi.mock('@main/services/OpenCodeKernelManager', () => ({
  openCodeKernelManager: { ensureReady: vi.fn(), onReady: () => () => undefined },
  buildKernelProviderConfig: vi.fn(() => ({ key: 'mock-provider', config: { models: {} } }))
}))

vi.mock('../SessionService', () => ({
  sessionService: { updateSession: hoisted.updateSession }
}))

const fsm = fs as unknown as {
  statSync: ReturnType<typeof vi.fn>
  readFileSync: ReturnType<typeof vi.fn>
  writeFileSync: ReturnType<typeof vi.fn>
  mkdirSync: ReturnType<typeof vi.fn>
}

type Service = {
  ensureSessionModel: (s: Record<string, unknown>, gp?: () => Promise<unknown[]>) => Promise<Record<string, unknown>>
  syncKernelProvider: (
    s: Record<string, unknown>,
    gp?: () => Promise<unknown[]>
  ) => Promise<{ providerID: string; modelId: string } | null>
  makeProviderResolver: () => () => Promise<unknown[]>
}

async function loadService(): Promise<Service> {
  vi.resetModules()
  const mod = await import('../EurekaAgentService')
  const { resetBeforeFirstPromptHandlers } = await import('../../../idepanel/sessionBaseline')
  resetBeforeFirstPromptHandlers()
  return new mod.default() as unknown as Service
}

const provider = (over: Record<string, unknown> = {}) => ({
  id: 'deepseek',
  apiKey: 'k',
  enabled: true,
  models: [{ id: 'deepseek-flash', provider: 'deepseek', name: 'deepseek-flash' }],
  ...over
})

const seedSyncedConfig = () =>
  JSON.stringify({
    provider: {
      'mock-provider': { options: { apiKey: 'k' }, models: { 'deepseek-flash': { name: 'deepseek-flash' } } }
    }
  })

describe('(B) part.reasoning.* 映射（prokaryon 单发形态）', () => {
  it('GREEN：part.reasoning.delta（text/part_id/message_id）→ reasoning-delta chunk', async () => {
    const mod = await import('../EurekaAgentService')
    const part = mod.mapToTextStreamPart({
      type: 'part.reasoning.delta',
      data: { text: 'hello', part_id: 'p1', message_id: 'm1', sessionID: 's1' }
    } as never)
    expect(part).toEqual({ type: 'reasoning-delta', text: 'hello', textDelta: 'hello', messageID: 'm1', partID: 'p1' })
  })

  it('GREEN：part.reasoning.started / ended → reasoning-start / reasoning-end', async () => {
    const mod = await import('../EurekaAgentService')
    const s = mod.mapToTextStreamPart({ type: 'part.reasoning.started', data: { part_id: 'p1', message_id: 'm1' } } as never)
    const e = mod.mapToTextStreamPart({ type: 'part.reasoning.ended', data: { part_id: 'p1', message_id: 'm1' } } as never)
    expect(s).toEqual({ type: 'reasoning-start', id: 'p1', messageID: 'm1' })
    expect(e).toEqual({ type: 'reasoning-end', id: 'p1', messageID: 'm1' })
  })

  it.fails('RED 反事实：旧行为 part.reasoning.delta 未被映射 → null', async () => {
    const mod = await import('../EurekaAgentService')
    const part = mod.mapToTextStreamPart({
      type: 'part.reasoning.delta',
      data: { text: 'hello', part_id: 'p1', message_id: 'm1', sessionID: 's1' }
    } as never)
    expect(part).toBeNull()
  })
})

describe('(c) opencode.json mtime+size 缓存', () => {
  beforeEach(() => {
    hoisted.getAvailableProviders.mockReset()
    hoisted.updateSession.mockReset()
    fsm.statSync.mockReset()
    fsm.readFileSync.mockReset()
    fsm.writeFileSync.mockReset()
    fsm.mkdirSync.mockReset()
    hoisted.getAvailableProviders.mockResolvedValue([provider()])
  })

  it('GREEN：mtime+size 未变 → 第二次调用复用缓存，readFileSync 仅 1 次', async () => {
    fsm.statSync.mockReturnValue({ mtimeMs: 1000, size: 500 })
    fsm.readFileSync.mockReturnValue(seedSyncedConfig())
    const service = await loadService()
    const session = { id: 's', agent_id: 'a', model: 'deepseek:deepseek-flash' }

    const r1 = await service.syncKernelProvider(session)
    const r2 = await service.syncKernelProvider(session)

    expect(r1).toEqual({ providerID: 'mock-provider', modelId: 'deepseek-flash' })
    expect(r2).toEqual({ providerID: 'mock-provider', modelId: 'deepseek-flash' })
    expect(fsm.readFileSync).toHaveBeenCalledTimes(1)
  })

  it('GREEN：mtime 变化 → 缓存失效重读，readFileSync 2 次', async () => {
    fsm.statSync.mockReturnValueOnce({ mtimeMs: 1000, size: 500 })
    fsm.statSync.mockReturnValueOnce({ mtimeMs: 2000, size: 500 })
    fsm.readFileSync.mockReturnValue(seedSyncedConfig())
    const service = await loadService()
    const session = { id: 's', agent_id: 'a', model: 'deepseek:deepseek-flash' }

    await service.syncKernelProvider(session)
    await service.syncKernelProvider(session)

    expect(fsm.readFileSync).toHaveBeenCalledTimes(2)
  })

  it.fails('RED 反事实：旧行为 mtime 未变仍每次 readFileSync（2 次）', async () => {
    fsm.statSync.mockReturnValue({ mtimeMs: 1000, size: 500 })
    fsm.readFileSync.mockReturnValue(seedSyncedConfig())
    const service = await loadService()
    const session = { id: 's', agent_id: 'a', model: 'deepseek:deepseek-flash' }

    await service.syncKernelProvider(session)
    await service.syncKernelProvider(session)

    expect(fsm.readFileSync).toHaveBeenCalledTimes(2)
  })

  it('GREEN：缺 provider → 写盘，载荷含 providerKey 与 modelId（幂等写盘语义保留）', async () => {
    fsm.statSync.mockReturnValue({ mtimeMs: 1000, size: 10 })
    fsm.readFileSync.mockReturnValue('{}')
    const service = await loadService()
    const session = { id: 's', agent_id: 'a', model: 'deepseek:deepseek-flash' }

    const r = await service.syncKernelProvider(session)

    expect(r).toEqual({ providerID: 'mock-provider', modelId: 'deepseek-flash' })
    expect(fsm.writeFileSync).toHaveBeenCalledTimes(1)
    const written = fsm.writeFileSync.mock.calls[0][1] as string
    expect(written).toContain('mock-provider')
    expect(written).toContain('deepseek-flash')
  })

  it('GREEN：已同步（apiKey+model 齐备）→ 不写盘', async () => {
    fsm.statSync.mockReturnValue({ mtimeMs: 1000, size: 500 })
    fsm.readFileSync.mockReturnValue(seedSyncedConfig())
    const service = await loadService()
    const session = { id: 's', agent_id: 'a', model: 'deepseek:deepseek-flash' }

    await service.syncKernelProvider(session)

    expect(fsm.writeFileSync).not.toHaveBeenCalled()
  })

  it('GREEN：写盘失败 → 返回 null，缓存置空（下次重读）', async () => {
    fsm.statSync.mockReturnValue({ mtimeMs: 1000, size: 10 })
    fsm.readFileSync.mockReturnValue('{}')
    fsm.writeFileSync.mockImplementation(() => {
      throw new Error('disk full')
    })
    const service = await loadService()
    const session = { id: 's', agent_id: 'a', model: 'deepseek:deepseek-flash' }

    const r = await service.syncKernelProvider(session)

    expect(r).toBeNull()
  })
})

describe('(b) provider 合并（本 invoke 至多一次 getAvailableProviders）', () => {
  beforeEach(() => {
    hoisted.getAvailableProviders.mockReset()
    hoisted.updateSession.mockReset()
    hoisted.updateSession.mockResolvedValue({})
    fsm.statSync.mockReset()
    fsm.readFileSync.mockReset()
    fsm.writeFileSync.mockReset()
    fsm.mkdirSync.mockReset()
    fsm.statSync.mockReturnValue({ mtimeMs: 1, size: 1 })
    fsm.readFileSync.mockReturnValue('{}')
    hoisted.getAvailableProviders.mockResolvedValue([provider()])
  })

  it('GREEN：空 model 自愈 + sync 共用 resolver → getAvailableProviders 仅 1 次', async () => {
    const service = await loadService()
    const session: Record<string, unknown> = { id: 's', agent_id: 'a', model: '' }
    const getProviders = service.makeProviderResolver()

    const bound = await service.ensureSessionModel(session, getProviders)
    await service.syncKernelProvider(bound, getProviders)

    expect(hoisted.getAvailableProviders).toHaveBeenCalledTimes(1)
    expect(bound.model).toBe('deepseek:deepseek-flash')
  })

  it.fails('RED 反事实：旧行为空 model 场景 getAvailableProviders 2 次', async () => {
    const service = await loadService()
    const session: Record<string, unknown> = { id: 's', agent_id: 'a', model: '' }
    const getProviders = service.makeProviderResolver()

    const bound = await service.ensureSessionModel(session, getProviders)
    await service.syncKernelProvider(bound, getProviders)

    expect(hoisted.getAvailableProviders).toHaveBeenCalledTimes(2)
  })

  it('GREEN：已绑 model → ensureSessionModel 早退不查 provider，sync 仅 1 次', async () => {
    const service = await loadService()
    const session: Record<string, unknown> = { id: 's', agent_id: 'a', model: 'deepseek:deepseek-flash' }
    const getProviders = service.makeProviderResolver()

    const bound = await service.ensureSessionModel(session, getProviders)
    await service.syncKernelProvider(bound, getProviders)

    expect(hoisted.getAvailableProviders).toHaveBeenCalledTimes(1)
  })
})
