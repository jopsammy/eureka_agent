/**
 * 首启自动激活红先证（本地纯对话降级）· jsdom `renderer` project。
 *
 * 缺陷复现：`ensure()` 启动本地模型期间 `providers` 落定 → 旧 effect cleanup；
 * 旧实现续体见 `cancelled` 直接返回、且无轮询 → 本地 `running` 后 `degraded` 恒 false
 * （首启不 reload 不进入冻结）。本测试用 fake timers + 可控 status 模拟「本地后启动完成」。
 *
 * RED：去掉 `startStatusPolling()` 且把 ensure 后刷新恢复为 `cancelled` 早退 → 用例 1 必红。
 * GREEN：当前实现（无条件刷新 + 有界轮询）→ 全绿。
 */
import { __resetLocalModelFallbackStoreForTests } from '@renderer/hooks/localModelFallbackStore'
import { PROVIDER_SETTLE_GRACE_MS, useLocalModelFallback } from '@renderer/hooks/useLocalModelFallback'
import { act, cleanup, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const mocks = vi.hoisted(() => {
  const state: { llm: { providers: unknown[]; defaultModel: unknown } } = {
    llm: { providers: [], defaultModel: null }
  }
  return {
    state,
    dispatch: vi.fn(),
    addProvider: vi.fn(),
    setDefaultModel: vi.fn(),
    updateProvider: vi.fn(),
    status: vi.fn(),
    ensure: vi.fn()
  }
})

vi.mock('@renderer/store', () => ({
  useAppDispatch: () => mocks.dispatch,
  useAppSelector: (selector: (state: unknown) => unknown) => selector(mocks.state)
}))

vi.mock('@renderer/store/llm', () => ({
  addProvider: mocks.addProvider,
  setDefaultModel: mocks.setDefaultModel,
  updateProvider: mocks.updateProvider
}))

let running = false
let ensureResolve: (() => void) | null = null

function setProviders(next: unknown[]): void {
  mocks.state.llm.providers = next
  mocks.state.llm.defaultModel = null
}

function standardProvider(): unknown {
  return {
    id: 'openai',
    name: 'openai',
    type: 'openai',
    apiKey: 'sk-x',
    apiHost: 'https://api.openai.com/v1',
    models: [],
    enabled: true
  }
}

async function advance(ms: number): Promise<void> {
  await act(async () => {
    await vi.advanceTimersByTimeAsync(ms)
  })
}

beforeEach(() => {
  vi.useFakeTimers()
  __resetLocalModelFallbackStoreForTests()
  running = false
  ensureResolve = null
  setProviders([])
  mocks.dispatch.mockReset()
  mocks.addProvider.mockReset()
  mocks.setDefaultModel.mockReset()
  mocks.updateProvider.mockReset()
  mocks.status.mockReset().mockImplementation(async () => ({
    running,
    backend: 'cpu',
    port: running ? 23333 : null
  }))
  mocks.ensure.mockReset().mockImplementation(
    () =>
      new Promise<void>((resolve) => {
        ensureResolve = resolve
      })
  )
  ;(window as unknown as { api: unknown }).api = {
    eurekaLocalModel: { status: mocks.status, ensure: mocks.ensure }
  }
})

afterEach(() => {
  cleanup()
  __resetLocalModelFallbackStoreForTests()
  vi.useRealTimers()
  delete (window as unknown as { api?: unknown }).api
})

describe('本地降级首启自动激活（无 reload）', () => {
  it('ensure 期间 providers 落定致 effect cleanup，本地后启动完成 → degraded 自动 on', async () => {
    const { result, rerender } = renderHook(() => useLocalModelFallback())

    await advance(PROVIDER_SETTLE_GRACE_MS + 50)
    expect(mocks.ensure).toHaveBeenCalledTimes(1)
    expect(result.current.degraded).toBe(false)

    // providers 落定（非标准变化）→ 旧 effect cleanup（模拟首启 hydration）。
    setProviders([{ id: 'openai-disabled', enabled: false, apiKey: 'sk-x' }])
    rerender()
    await advance(50)

    // 本地模型后启动完成（ensure 此刻才落定）。
    running = true
    await act(async () => {
      ensureResolve?.()
      await Promise.resolve()
    })

    // 不 reload，仅靠共享 store 的无条件刷新 + 轮询兜底 → 必须自动翻 on。
    await advance(1500)
    expect(result.current.status?.running).toBe(true)
    expect(result.current.degraded).toBe(true)
  })

  it('单一真相源：两个消费者实例在同一时刻 degraded/status 一致', async () => {
    mocks.ensure.mockReset().mockResolvedValue(undefined)
    const a = renderHook(() => useLocalModelFallback())
    const b = renderHook(() => useLocalModelFallback())

    await advance(PROVIDER_SETTLE_GRACE_MS + 50)
    expect(a.result.current.degraded).toBe(false)

    running = true
    await advance(1500)

    expect(a.result.current.status?.running).toBe(true)
    expect(b.result.current.status?.running).toBe(true)
    expect(a.result.current.degraded).toBe(true)
    expect(b.result.current.degraded).toBe(true)
  })

  it('有标准 provider + 本地 running → 不降级、不 ensure（触发语义不变）', async () => {
    running = true
    setProviders([standardProvider()])
    const { result } = renderHook(() => useLocalModelFallback())

    await advance(50)
    expect(result.current.degraded).toBe(false)
    expect(mocks.ensure).not.toHaveBeenCalled()
  })
})
