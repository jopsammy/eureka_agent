// 缺陷（2026-12-04，变更档 20261204_模块0_清除Cherry前缀残留.md）：prokaryon 路径的
// eureka 会话 model.providerID 应使用原生 provider.id（deepseek / eureka-local），不再出现
// `Cherry-` 前缀；legacy opencode 路径同样使用原生名。
//
// 红先证：本文件先于源码修复落地。修复前 GREEN 用例失败（返回 Cherry-deepseek），
// `it.fails` 反事实用例通过（旧行为）；修复后 GREEN 通过、it.fails 因断言抛错而通过。
// 依赖 tests/main.setup.ts 的 node:fs 全局 mock（statSync/readFileSync/writeFileSync/mkdirSync）。
import fs from 'node:fs'

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  getAvailableProviders: vi.fn(),
  updateSession: vi.fn()
}))

vi.mock('@main/apiServer/utils', () => ({
  getAvailableProviders: hoisted.getAvailableProviders
}))

vi.mock('@main/services/OpenCodeKernelManager', () => ({
  openCodeKernelManager: { ensureReady: vi.fn(), onReady: () => () => undefined },
  // legacy 语义下的 provider key —— prokaryon 分支应忽略它、改用 provider.id。
  buildKernelProviderConfig: vi.fn(() => ({ key: 'legacy-provider-key', config: { models: {} } }))
}))

vi.mock('../prokaryonProviderContract', () => ({
  syncProkaryonProviderContract: vi.fn(() => ({ ok: true, changed: false })),
  syncProkaryonProviderKeys: vi.fn(() => ({ ok: true, changed: false })),
  syncProkaryonSearchProviderKeys: vi.fn(() => ({
    ok: true,
    changed: false,
    matchedProviderIds: [],
    syncedProviderIds: [],
    skippedProviderIds: [],
    errors: []
  }))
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
  syncKernelProvider: (
    s: Record<string, unknown>,
    gp?: () => Promise<unknown[]>
  ) => Promise<{ providerID: string; modelId: string } | null>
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

const originalBackend = process.env.EUREKA_KERNEL_BACKEND

beforeEach(() => {
  process.env.EUREKA_KERNEL_BACKEND = 'prokaryon'
  hoisted.getAvailableProviders.mockReset()
  hoisted.updateSession.mockReset()
  fsm.statSync.mockReset()
  fsm.readFileSync.mockReset()
  fsm.writeFileSync.mockReset()
  fsm.mkdirSync.mockReset()
  fsm.statSync.mockReturnValue({ mtimeMs: 1000, size: 10 })
  fsm.readFileSync.mockReturnValue('{}')
  hoisted.getAvailableProviders.mockResolvedValue([provider()])
})

afterEach(() => {
  if (originalBackend === undefined) {
    delete process.env.EUREKA_KERNEL_BACKEND
  } else {
    process.env.EUREKA_KERNEL_BACKEND = originalBackend
  }
})

describe('syncKernelProvider — prokaryon 原生 provider.id', () => {
  it('GREEN：prokaryon 下返回原生 provider.id（deepseek），不含 Cherry-', async () => {
    const service = await loadService()
    const session = { id: 's', agent_id: 'a', model: 'deepseek:deepseek-flash' }

    const r = await service.syncKernelProvider(session)

    expect(r).not.toBeNull()
    expect(r?.providerID).toBe('deepseek')
    expect(r?.providerID.includes('Cherry-')).toBe(false)
    expect(r?.modelId).toBe('deepseek-flash')
  })

  it.fails('RED 反事实：旧行为返回 Cherry-deepseek', async () => {
    const service = await loadService()
    const session = { id: 's', agent_id: 'a', model: 'deepseek:deepseek-flash' }

    const r = await service.syncKernelProvider(session)

    expect(r?.providerID).toBe('Cherry-deepseek')
  })
})
