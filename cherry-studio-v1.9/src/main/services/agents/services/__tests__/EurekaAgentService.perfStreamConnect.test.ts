// Phase-2（2026-12-01）：(d) waitUntilConnected 温轮短路单测——ensureStreamReady：
//   已连接 → 跳过 waitUntilConnected；未连接 → 仍 await（冷轮 SSE 先连红线保留）；失败 → 原样抛。
// 红先证：旧行为（已连接仍 await）→ it.fails 必败。
import { beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('@main/apiServer/utils', () => ({ getAvailableProviders: vi.fn(() => []) }))
vi.mock('@main/services/OpenCodeKernelManager', () => ({
  openCodeKernelManager: { ensureReady: vi.fn(), onReady: () => () => undefined },
  buildKernelProviderConfig: vi.fn(() => ({ key: 'mock-provider', config: { models: {} } }))
}))
vi.mock('../SessionService', () => ({ sessionService: { updateSession: vi.fn() } }))

type Service = { ensureStreamReady: () => Promise<void> }

async function load() {
  vi.resetModules()
  const mod = await import('../EurekaAgentService')
  const { resetBeforeFirstPromptHandlers } = await import('../../../idepanel/sessionBaseline')
  resetBeforeFirstPromptHandlers()
  const service = new mod.default() as unknown as Service
  return { mod, service }
}

function setConnected(stream: unknown, value: boolean): void {
  Object.defineProperty(stream as object, 'isConnected', { configurable: true, get: () => value })
}

describe('(d) ensureStreamReady 温轮短路', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('GREEN：已连接 → 不调用 waitUntilConnected', async () => {
    const { mod, service } = await load()
    setConnected(mod.globalEventStream, true)
    const spy = vi.spyOn(mod.globalEventStream, 'waitUntilConnected').mockResolvedValue(undefined)

    await service.ensureStreamReady()

    expect(spy).not.toHaveBeenCalled()
  })

  it('GREEN：未连接 → 调用 waitUntilConnected 且带超时（冷轮先连保留）', async () => {
    const { mod, service } = await load()
    setConnected(mod.globalEventStream, false)
    const spy = vi.spyOn(mod.globalEventStream, 'waitUntilConnected').mockResolvedValue(undefined)

    await service.ensureStreamReady()

    expect(spy).toHaveBeenCalledTimes(1)
    expect(typeof spy.mock.calls[0][0]).toBe('number')
  })

  it('GREEN：未连接且建连失败 → reject 传播（fail-closed）', async () => {
    const { mod, service } = await load()
    setConnected(mod.globalEventStream, false)
    vi.spyOn(mod.globalEventStream, 'waitUntilConnected').mockRejectedValue(new Error('connect failed'))

    await expect(service.ensureStreamReady()).rejects.toThrow('connect failed')
  })

  it.fails('RED 反事实：旧行为已连接仍调用 waitUntilConnected', async () => {
    const { mod, service } = await load()
    setConnected(mod.globalEventStream, true)
    const spy = vi.spyOn(mod.globalEventStream, 'waitUntilConnected').mockResolvedValue(undefined)

    await service.ensureStreamReady()

    expect(spy).toHaveBeenCalledTimes(1)
  })
})
