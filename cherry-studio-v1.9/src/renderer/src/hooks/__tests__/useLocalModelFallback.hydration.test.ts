/**
 * f44 F44-A2 / R5 —— 标准 provider hydration 竞态回归（jsdom `renderer` project）。
 *
 * 被证对象：`useLocalModelFallback` 的 provider-settled gate。
 * R5：首帧 / seed 完成前 `providers` 为空，旧逻辑会立即 `ensure()` 启动本地 llama，
 * 随后标准 provider 注入 → 本地白启动。测试用 fake timers 精确控制宽限窗口。
 *
 * 红先证：把宽限常量临时改为 0（等同「立即 ensure」）→ 用例 1 / 4b 必红；
 * 恢复实现 → 全绿。证据见 test_reports/f44/a/hydration_race/{red.txt,green.txt}。
 */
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

import {
  PROVIDER_SETTLE_GRACE_MS,
  SEED_SETTLE_MS,
  useLocalModelFallback
} from '@renderer/hooks/useLocalModelFallback'
import { SEED_IMPORTED_EVENT } from '@renderer/hooks/useOnboardingState'
import type { Provider } from '@renderer/types'

function standardProvider(overrides: Partial<Provider> = {}): Provider {
  return {
    id: 'openai',
    name: 'openai',
    type: 'openai',
    apiKey: 'sk-x',
    apiHost: 'https://api.openai.com/v1',
    models: [],
    enabled: true,
    ...overrides
  } as Provider
}

function nonStandardProvider(overrides: Partial<Provider> = {}): Provider {
  // enabled=false → 不算标准 provider，但 providers 非空（模拟非 hydration 的变化）。
  return standardProvider({ id: 'openai-disabled', enabled: false, ...overrides })
}

function setProviders(next: Provider[]): void {
  mocks.state.llm.providers = next
  mocks.state.llm.defaultModel = null
}

async function advance(ms: number): Promise<void> {
  await act(async () => {
    await vi.advanceTimersByTimeAsync(ms)
  })
}

beforeEach(() => {
  vi.useFakeTimers()
  setProviders([])
  mocks.dispatch.mockReset()
  mocks.addProvider.mockReset()
  mocks.setDefaultModel.mockReset()
  mocks.updateProvider.mockReset()
  mocks.ensure.mockReset().mockResolvedValue(undefined)
  mocks.status.mockReset().mockResolvedValue({ running: false, backend: 'cpu', port: 23333 })
  ;(window as unknown as { api: unknown }).api = {
    eurekaLocalModel: { status: mocks.status, ensure: mocks.ensure }
  }
})

afterEach(() => {
  cleanup()
  vi.useRealTimers()
  delete (window as unknown as { api?: unknown }).api
})

describe('useLocalModelFallback provider-settled gate (R5)', () => {
  it('R5 核心：宽限内出现标准 provider → 不调用 ensure（本地不白启动）', async () => {
    const { rerender } = renderHook(() => useLocalModelFallback())

    // 宽限内（远早于宽限结束）尚无标准 provider，但此时不应触发 ensure。
    await advance(100)
    expect(mocks.ensure).not.toHaveBeenCalled()

    // seed/hydration 注入标准 provider → effect cleanup 取消计时器。
    setProviders([standardProvider()])
    rerender()
    await advance(PROVIDER_SETTLE_GRACE_MS + 100)

    expect(mocks.ensure).not.toHaveBeenCalled()
    // 反事实：若断言写成「必须调用」则应抛错，证明判据非恒真。
    expect(() => expect(mocks.ensure).toHaveBeenCalledTimes(1)).toThrow()
  })

  it('无标准 provider → 宽限后 ensure 恰好一次（不重复）', async () => {
    renderHook(() => useLocalModelFallback())

    expect(mocks.ensure).not.toHaveBeenCalled()
    await advance(PROVIDER_SETTLE_GRACE_MS + 50)
    expect(mocks.ensure).toHaveBeenCalledTimes(1)

    // 再等数个宽限周期仍只一次（ensureAttemptedRef 只在真正调用时置位）。
    await advance(PROVIDER_SETTLE_GRACE_MS * 3)
    expect(mocks.ensure).toHaveBeenCalledTimes(1)
  })

  it('标准 provider 一开始就在 → 永不 ensure', async () => {
    setProviders([standardProvider()])
    renderHook(() => useLocalModelFallback())

    await advance(PROVIDER_SETTLE_GRACE_MS * 2)
    expect(mocks.ensure).not.toHaveBeenCalled()
  })

  it('providers 多次变化（空→非标准→再非标准）→ 不重复 ensure', async () => {
    const { rerender } = renderHook(() => useLocalModelFallback())
    await advance(100)

    setProviders([nonStandardProvider()])
    rerender()
    await advance(PROVIDER_SETTLE_GRACE_MS + 50)
    expect(mocks.ensure).toHaveBeenCalledTimes(1)

    setProviders([nonStandardProvider(), nonStandardProvider({ id: 'openai-disabled-2' })])
    rerender()
    await advance(PROVIDER_SETTLE_GRACE_MS + 50)
    expect(mocks.ensure).toHaveBeenCalledTimes(1)
  })

  it('空→空→标准：宽限内多次变化最终取消 ensure', async () => {
    const { rerender } = renderHook(() => useLocalModelFallback())
    await advance(100)

    setProviders([])
    rerender()
    await advance(100)

    setProviders([standardProvider()])
    rerender()
    await advance(PROVIDER_SETTLE_GRACE_MS + 100)

    expect(mocks.ensure).not.toHaveBeenCalled()
  })

  it('seed 信号路径：事件后标准 provider 在场 → 不 ensure', async () => {
    const { rerender } = renderHook(() => useLocalModelFallback())

    setProviders([standardProvider()])
    rerender()
    act(() => {
      window.dispatchEvent(new Event(SEED_IMPORTED_EVENT))
    })
    await advance(SEED_SETTLE_MS + 100)

    expect(mocks.ensure).not.toHaveBeenCalled()
  })

  it('seed 信号缩短等待：SEED_SETTLE_MS 后即 ensure（早于固定宽限）', async () => {
    renderHook(() => useLocalModelFallback())

    act(() => {
      window.dispatchEvent(new Event(SEED_IMPORTED_EVENT))
    })
    await advance(SEED_SETTLE_MS + 20)

    // 前提：短宽限必须小于固定宽限，否则本用例失去「缩短」语义。
    expect(SEED_SETTLE_MS + 20).toBeLessThan(PROVIDER_SETTLE_GRACE_MS)
    expect(mocks.ensure).toHaveBeenCalledTimes(1)

    await advance(PROVIDER_SETTLE_GRACE_MS)
    expect(mocks.ensure).toHaveBeenCalledTimes(1)
  })
})
