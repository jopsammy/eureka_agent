import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

import { cleanup, fireEvent, render, waitFor } from '@testing-library/react'
import i18n from 'i18next'
import { I18nextProvider, initReactI18next } from 'react-i18next'
import { MemoryRouter, useLocation } from 'react-router-dom'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('@renderer/context/ThemeProvider', () => ({
  useTheme: () => ({ theme: 'light', settedTheme: 'light', toggleTheme: () => {}, setTheme: () => {} })
}))

vi.mock('../WebSearchSettings/BasicSettings', () => ({
  default: () => <div data-testid="basic-settings" />
}))
vi.mock('../WebSearchSettings/CompressionSettings', () => ({
  default: () => <div data-testid="compression-settings" />
}))
vi.mock('../WebSearchSettings/BlacklistSettings', () => ({
  default: () => <div data-testid="blacklist-settings" />
}))

import EurekaConfigSettings, { EUREKA_SEARCH_SETTINGS_ID } from '../EurekaConfigSettings'
import WebSearchGeneralSettings from '../WebSearchSettings/WebSearchGeneralSettings'

const i18nInstance = i18n.createInstance()

beforeAll(async () => {
  await i18nInstance.use(initReactI18next).init({
    lng: 'zh-CN',
    fallbackLng: 'zh-CN',
    resources: {
      'zh-CN': {
        translation: {
          settings: {
            tool: {
              websearch: {
                eurekaHintTitle: '这里是 Chatbox（聊天窗口）的网页搜索设置',
                eurekaHintBody: 'Eureka Agent 的搜索方案（免费搜索 / DeepSeek 搜索）位于 设置 → Eureka → 搜索与文件。',
                eurekaHintFallback: 'DeepSeek 搜索需在模型服务中配置 DeepSeek Key；Key 不可用时自动回退免费搜索。',
                eurekaHintJump: '前往 Eureka 搜索设置'
              }
            }
          }
        }
      }
    },
    interpolation: { escapeValue: false }
  })
})

const LocationProbe = () => {
  const location = useLocation()
  const focus = (location.state as { focusSection?: string } | null)?.focusSection ?? ''
  return <div data-testid="location-probe" data-pathname={location.pathname} data-focus={focus} />
}

const scrollCalls: Array<{ id: string; options?: ScrollIntoViewOptions }> = []

beforeEach(() => {
  scrollCalls.length = 0
  window.localStorage.clear()
  vi.stubGlobal('api', {
    file: {
      get: vi.fn().mockResolvedValue(null),
      write: vi.fn().mockResolvedValue(undefined),
      mkdir: vi.fn().mockResolvedValue(undefined)
    },
    fs: { readText: vi.fn().mockResolvedValue('') }
  })
  Object.defineProperty(Element.prototype, 'scrollIntoView', {
    configurable: true,
    writable: true,
    value: function (this: Element, options?: ScrollIntoViewOptions) {
      scrollCalls.push({ id: this.id, options })
    }
  })
})

afterEach(() => cleanup())

const renderSettings = () =>
  render(
    <I18nextProvider i18n={i18nInstance}>
      <EurekaConfigSettings />
    </I18nextProvider>
  )

describe('顶部搜索设置 Eureka 提示块', () => {
  it('渲染提示块与跳转按钮，点击跳转到 /settings/eureka 并携带 focusSection=eureka-search', () => {
    const { container, getByTestId } = render(
      <I18nextProvider i18n={i18nInstance}>
        <MemoryRouter initialEntries={['/settings/websearch']}>
          <WebSearchGeneralSettings />
          <LocationProbe />
        </MemoryRouter>
      </I18nextProvider>
    )

    const hint = container.querySelector('[data-websearch-eureka-search-hint="true"]') as HTMLElement | null
    expect(hint).not.toBeNull()
    expect(hint?.textContent).toContain('这里是 Chatbox（聊天窗口）的网页搜索设置')
    expect(hint?.textContent).toContain('设置 → Eureka → 搜索与文件')
    expect(hint?.textContent).toContain('DeepSeek 搜索需在模型服务中配置 DeepSeek Key；Key 不可用时自动回退免费搜索')

    const basic = container.querySelector('[data-testid="basic-settings"]') as HTMLElement | null
    expect(basic).not.toBeNull()
    expect(hint && basic ? hint.compareDocumentPosition(basic) & Node.DOCUMENT_POSITION_FOLLOWING : 0).toBeTruthy()

    const jump = container.querySelector('[data-websearch-eureka-search-jump="true"]') as HTMLButtonElement | null
    expect(jump).not.toBeNull()
    expect(jump?.textContent).toBe('前往 Eureka 搜索设置')

    fireEvent.click(jump as HTMLButtonElement)

    const probe = getByTestId('location-probe')
    expect(probe.getAttribute('data-pathname')).toBe('/settings/eureka')
    expect(probe.getAttribute('data-focus')).toBe('eureka-search')
  })
})

describe('EurekaConfigSettings 搜索区定位与滚动', () => {
  it('搜索区存在 id=eureka-search-settings', () => {
    const { container } = renderSettings()
    const section = container.querySelector(`#${EUREKA_SEARCH_SETTINGS_ID}`)
    expect(section).not.toBeNull()
    expect(section?.getAttribute('data-eureka-search-settings')).toBe('true')
  })

  it('带 focusSection=eureka-search 时平滑滚动到搜索区', async () => {
    render(
      <I18nextProvider i18n={i18nInstance}>
        <MemoryRouter initialEntries={[{ pathname: '/settings/eureka', state: { focusSection: 'eureka-search' } }]}>
          <EurekaConfigSettings />
        </MemoryRouter>
      </I18nextProvider>
    )

    await waitFor(() => expect(scrollCalls).toHaveLength(1))
    expect(scrollCalls[0]).toEqual({
      id: EUREKA_SEARCH_SETTINGS_ID,
      options: { block: 'start', behavior: 'smooth' }
    })
  })

  it('无 focusSection 时不触发滚动', () => {
    render(
      <I18nextProvider i18n={i18nInstance}>
        <MemoryRouter initialEntries={['/settings/eureka']}>
          <EurekaConfigSettings />
        </MemoryRouter>
      </I18nextProvider>
    )
    expect(scrollCalls).toHaveLength(0)
  })

  it('无 Router 上下文时仍可渲染（兼容既有测试挂载）', () => {
    const { container } = renderSettings()
    expect(container.querySelector(`#${EUREKA_SEARCH_SETTINGS_ID}`)).not.toBeNull()
    expect(scrollCalls).toHaveLength(0)
  })
})

describe('三语 locale 新增 key 与文案', () => {
  const locales = ['zh-cn', 'en-us', 'zh-tw'] as const
  const hintKeys = ['eurekaHintTitle', 'eurekaHintBody', 'eurekaHintFallback', 'eurekaHintJump']

  const readLocale = (locale: string): Record<string, unknown> =>
    JSON.parse(
      readFileSync(resolve(process.cwd(), 'src/renderer/src/i18n/locales', `${locale}.json`), 'utf8')
    ) as Record<string, unknown>

  it('三语 JSON 合法，新 key 非空且三语对齐，deepseekHint 已更新', () => {
    const docs = locales.map((locale) => readLocale(locale))
    for (const doc of docs) {
      const settings = doc.settings as {
        tool: { websearch: Record<string, unknown> }
        eureka: { search: Record<string, unknown> }
      }
      for (const key of hintKeys) {
        const value = settings.tool.websearch[key]
        expect(typeof value).toBe('string')
        expect((value as string).trim().length).toBeGreaterThan(0)
      }
      expect(settings.tool.websearch.eurekaHintFallback as string).toContain('DeepSeek')
      const deepseekHint = settings.eureka.search.deepseekHint
      expect(typeof deepseekHint).toBe('string')
      expect(deepseekHint as string).toMatch(/deepseek key/i)
      expect((deepseekHint as string).length).toBeGreaterThan(20)
    }
  })
})
