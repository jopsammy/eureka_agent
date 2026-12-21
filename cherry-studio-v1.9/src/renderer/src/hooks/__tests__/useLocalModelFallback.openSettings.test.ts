/**
 * 2026-12-04 · useLocalModelFallback.openSettings 三级稳健导航（jsdom `renderer` project）。
 *
 * 背景：「去配置」按钮点击不跳转。导航在 Router 之外（Banner 挂 PersistGate 内），
 * 需依次尝试：① NavigationService.navigate（单例，路由器真实 navigate）→
 * ② window.navigate（HomePage 注入）→ ③ location.hash 兜底。
 *
 * 红先证：每个正断言后附反事实断言（期望相反值必须抛错），证明判据非恒真。
 */
import { cleanup, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const nav = vi.hoisted(() => ({ navigate: null as null | ((path: string) => void) }))

vi.mock('@renderer/store', () => ({
  useAppDispatch: () => vi.fn(),
  useAppSelector: (selector: (s: unknown) => unknown) =>
    selector({ llm: { providers: [], defaultModel: null } })
}))
vi.mock('@renderer/store/llm', () => ({
  addProvider: vi.fn(),
  setDefaultModel: vi.fn(),
  updateProvider: vi.fn()
}))
vi.mock('@renderer/hooks/localModelFallbackStore', () => ({
  getLocalModelBridge: () => null,
  getLocalModelStatusSnapshot: () => null,
  readStatus: async () => null,
  refreshLocalModelStatus: async () => null,
  startStatusPolling: () => undefined,
  stopStatusPolling: () => undefined,
  subscribeLocalModelStatus: () => () => undefined
}))
vi.mock('@renderer/hooks/useOnboardingState', () => ({
  SEED_IMPORTED_EVENT: 'eureka:seed-imported'
}))
vi.mock('@renderer/services/NavigationService', () => ({
  default: {
    get navigate() {
      return nav.navigate
    },
    setNavigate: vi.fn()
  }
}))

import { useLocalModelFallback } from '@renderer/hooks/useLocalModelFallback'

const OPEN_SETTINGS_PATH = '/settings/provider'

beforeEach(() => {
  nav.navigate = null
  delete (window as unknown as { navigate?: unknown }).navigate
  window.location.hash = ''
})

afterEach(() => {
  cleanup()
  nav.navigate = null
  delete (window as unknown as { navigate?: unknown }).navigate
})

describe('useLocalModelFallback.openSettings — 三级稳健导航', () => {
  it('优先使用 NavigationService.navigate（路由器真实 navigate）', () => {
    const serviceNavigate = vi.fn()
    const windowNavigate = vi.fn()
    nav.navigate = serviceNavigate
    ;(window as unknown as { navigate?: unknown }).navigate = windowNavigate

    const { result } = renderHook(() => useLocalModelFallback())
    result.current.openSettings()

    expect(serviceNavigate).toHaveBeenCalledTimes(1)
    expect(serviceNavigate).toHaveBeenCalledWith(OPEN_SETTINGS_PATH)
    // 命中单例后不再走 window.navigate
    expect(windowNavigate).not.toHaveBeenCalled()

    // 红先证：反事实（未调用单例）必须抛错
    expect(() => expect(serviceNavigate).not.toHaveBeenCalled()).toThrow()
  })

  it('NavigationService 不可用时回退 window.navigate（HomePage 注入）', () => {
    nav.navigate = null
    const windowNavigate = vi.fn()
    ;(window as unknown as { navigate?: unknown }).navigate = windowNavigate

    const { result } = renderHook(() => useLocalModelFallback())
    result.current.openSettings()

    expect(windowNavigate).toHaveBeenCalledTimes(1)
    expect(windowNavigate).toHaveBeenCalledWith(OPEN_SETTINGS_PATH)

    // 红先证：反事实（未调用 window.navigate）必须抛错
    expect(() => expect(windowNavigate).not.toHaveBeenCalled()).toThrow()
  })

  it('两者皆不可用 → location.hash 兜底为 #/settings/provider', () => {
    nav.navigate = null
    delete (window as unknown as { navigate?: unknown }).navigate

    const { result } = renderHook(() => useLocalModelFallback())
    result.current.openSettings()

    expect(window.location.hash).toBe(`#${OPEN_SETTINGS_PATH}`)

    // 红先证：反事实（hash 为空）必须抛错
    expect(() => expect(window.location.hash).toBe('')).toThrow()
  })
})
