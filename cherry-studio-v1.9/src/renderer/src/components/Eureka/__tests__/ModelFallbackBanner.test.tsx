/**
 * f44 F44-A3 · ModelFallbackBanner 组件测试（`renderer-browser` 真 Chromium，AGENTS §4.8）。
 *
 * 断言只看消费方语义（机判锚 + 文本），不读实现内部：
 * - visible=true → 横幅渲染；`data-model-fallback-banner="on"`、`data-model-fallback-mode` 正确、
 *   「去配置」按钮存在且点击触发 openSettings。
 * - visible=false（已配置标准 provider）→ 横幅不渲染。
 *
 * 红先证：正断言后附反事实断言（期望相反值必须抛错）。
 */
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import type { ComponentProps } from 'react'
import { I18nextProvider, initReactI18next } from 'react-i18next'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import i18n from 'i18next'

import { useLocalModelFallback } from '@renderer/hooks/useLocalModelFallback'
import type { LocalModelFallbackState } from '@renderer/hooks/useLocalModelFallback'
import ModelFallbackBanner from '@renderer/components/Eureka/ModelFallbackBanner'

vi.mock('@renderer/hooks/useLocalModelFallback', () => ({
  useLocalModelFallback: vi.fn()
}))

const mockedHook = vi.mocked(useLocalModelFallback)

const i18nInstance = i18n.createInstance()

const resources = {
  'zh-CN': {
    translation: {
      eureka: {
        localFallback: {
          label: '本地降级模型（{{mode}}）',
          hint: '建议配置标准模型',
          configure: '去配置',
          degradedNotice: '本地试用模型不支持任何 eureka 功能',
          mode: { cuda: 'GPU CUDA', vulkan: 'GPU Vulkan', cpu: 'CPU', unknown: '未知' }
        }
      }
    }
  }
}

beforeAll(async () => {
  await i18nInstance.use(initReactI18next).init({
    lng: 'zh-CN',
    fallbackLng: 'zh-CN',
    resources,
    interpolation: { escapeValue: false }
  })
})

beforeEach(() => {
  mockedHook.mockReset()
})

afterEach(() => {
  cleanup()
})

function state(overrides: Partial<LocalModelFallbackState>): LocalModelFallbackState {
  return {
    visible: true,
    degraded: false,
    mode: 'unknown',
    backend: 'unknown',
    status: null,
    openSettings: vi.fn(),
    ...overrides
  }
}

function renderBanner(props?: ComponentProps<typeof ModelFallbackBanner>) {
  return render(
    <I18nextProvider i18n={i18nInstance}>
      <ModelFallbackBanner {...props} />
    </I18nextProvider>
  )
}

describe('ModelFallbackBanner — 无标准 provider 时可见', () => {
  it('visible=true → 横幅/锚点/模式/按钮齐备，按钮点击触发 openSettings', () => {
    const openSettings = vi.fn()
    mockedHook.mockReturnValue(state({ visible: true, mode: 'cuda', backend: 'cuda', openSettings }))

    const { container } = renderBanner()

    const banner = container.querySelector('[data-model-fallback-banner="on"]')
    expect(banner).not.toBeNull()
    expect(banner?.getAttribute('data-model-fallback-mode')).toBe('cuda')

    expect(screen.getByText('本地降级模型（GPU CUDA）')).toBeInTheDocument()
    expect(screen.getByText('建议配置标准模型')).toBeInTheDocument()

    const configure = container.querySelector('[data-model-fallback-configure="on"]')
    expect(configure).not.toBeNull()
    fireEvent.click(configure as HTMLElement)
    expect(openSettings).toHaveBeenCalledTimes(1)

    // 红先证：反事实（mode 应为 cpu）必须抛错
    expect(() => expect(banner?.getAttribute('data-model-fallback-mode')).toBe('cpu')).toThrow()
  })

  it('2026-12-04：药丸锚 data-model-fallback-pill 存在，文字/按钮在药丸内（不再整行）', () => {
    const openSettings = vi.fn()
    mockedHook.mockReturnValue(state({ visible: true, mode: 'cuda', backend: 'cuda', openSettings }))

    const { container } = renderBanner()

    const banner = container.querySelector('[data-model-fallback-banner="on"]')
    const pill = container.querySelector('[data-model-fallback-pill="on"]')
    expect(banner).not.toBeNull()
    expect(pill).not.toBeNull()

    // 文字与按钮都归属药丸内部（外层为透明全宽容器，不承载文字）
    expect(pill?.textContent).toContain('本地降级模型（GPU CUDA）')
    const configureInPill = pill?.querySelector('[data-model-fallback-configure="on"]')
    expect(configureInPill).not.toBeNull()
    // 按钮仍在药丸内部可交互
    fireEvent.click(configureInPill as HTMLElement)
    expect(openSettings).toHaveBeenCalledTimes(1)

    // 红先证：反事实（药丸不存在）必须抛错
    expect(() => expect(container.querySelector('[data-model-fallback-pill="on"]')).toBeNull()).toThrow()
  })

  it('degraded=true → 显示「本地试用模型不支持任何 eureka 功能」且锚点置 on', () => {
    mockedHook.mockReturnValue(state({ visible: true, degraded: true, mode: 'cpu', backend: 'cpu' }))

    const { container } = renderBanner()
    const banner = container.querySelector('[data-model-fallback-banner="on"]')
    expect(banner?.getAttribute('data-model-fallback-degraded')).toBe('on')
    expect(screen.getByText('本地试用模型不支持任何 eureka 功能')).toBeInTheDocument()

    // 红先证：反事实（degraded 锚点应为 off）必须抛错
    expect(() => expect(banner?.getAttribute('data-model-fallback-degraded')).toBe('off')).toThrow()
  })

  it('mode=cpu → data-model-fallback-mode=cpu（模式正确透传）', () => {
    mockedHook.mockReturnValue(state({ visible: true, mode: 'cpu', backend: 'cpu' }))

    const { container } = renderBanner()
    const banner = container.querySelector('[data-model-fallback-banner="on"]')
    expect(banner?.getAttribute('data-model-fallback-mode')).toBe('cpu')
    expect(screen.getByText('本地降级模型（CPU）')).toBeInTheDocument()

    // 红先证：反事实（mode 应为 cuda）必须抛错
    expect(() => expect(banner?.getAttribute('data-model-fallback-mode')).toBe('cuda')).toThrow()
  })
})

describe('ModelFallbackBanner — placement 变体（top 行内 / 浮动）', () => {
  it('placement=tabs-bar → in-flow 相对定位（非 absolute/fixed），锚/按钮仍可交互', () => {
    const openSettings = vi.fn()
    mockedHook.mockReturnValue(state({ visible: true, mode: 'cuda', backend: 'cuda', openSettings }))

    const { container } = renderBanner({ placement: 'tabs-bar' })

    const banner = container.querySelector('[data-model-fallback-banner="on"]') as HTMLElement | null
    expect(banner).not.toBeNull()
    expect(banner?.getAttribute('data-model-fallback-placement')).toBe('tabs-bar')

    // 关键语义：必须是 in-flow（relative），不能用 absolute/fixed——
    // 本 Electron 下仅 in-flow 元素的 no-drag 能真正从 drag 带里挖出可点击区；居中由 TabsBar grid 承担。
    expect(banner?.style.position).toBe('relative')
    expect(['absolute', 'fixed']).not.toContain(banner?.style.position)

    const pill = container.querySelector('[data-model-fallback-pill="on"]')
    const configure = container.querySelector('[data-model-fallback-configure="on"]')
    expect(pill).not.toBeNull()
    expect(configure).not.toBeNull()
    fireEvent.click(configure as HTMLElement)
    expect(openSettings).toHaveBeenCalledTimes(1)

    // 红先证：反事实（absolute 定位——本 Electron 下不可点）必须抛错
    expect(() => expect(banner?.style.position).toBe('absolute')).toThrow()
    expect(() => expect(banner?.style.position).toBe('fixed')).toThrow()
  })

  it('缺省 placement=floating → 契约锚 placement=floating', () => {
    mockedHook.mockReturnValue(state({ visible: true, mode: 'cuda', backend: 'cuda' }))

    const { container } = renderBanner()
    const banner = container.querySelector('[data-model-fallback-banner="on"]')
    expect(banner?.getAttribute('data-model-fallback-placement')).toBe('floating')

    // 红先证：反事实（应为 tabs-bar）必须抛错
    expect(() => expect(banner?.getAttribute('data-model-fallback-placement')).toBe('tabs-bar')).toThrow()
  })
})

describe('ModelFallbackBanner — 有标准 provider 时消失', () => {
  it('visible=false → 不渲染横幅与按钮（零 DOM 痕迹）', () => {
    mockedHook.mockReturnValue(state({ visible: false, mode: 'unknown' }))

    const { container } = renderBanner()

    expect(container.querySelector('[data-model-fallback-banner="on"]')).toBeNull()
    expect(container.querySelector('[data-model-fallback-configure="on"]')).toBeNull()
    expect(screen.queryByText('建议配置标准模型')).not.toBeInTheDocument()

    // 红先证：反事实（横幅仍可见）必须抛错
    expect(() => expect(container.querySelector('[data-model-fallback-banner="on"]')).not.toBeNull()).toThrow()
  })
})
