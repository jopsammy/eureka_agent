import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

import { cleanup, render, waitFor } from '@testing-library/react'
import i18n from 'i18next'
import { I18nextProvider, initReactI18next } from 'react-i18next'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('@renderer/context/ThemeProvider', () => ({
  useTheme: () => ({ theme: 'light', settedTheme: 'light', toggleTheme: () => {}, setTheme: () => {} })
}))

import AboutSettings from '../AboutSettings'

const LOCALE_DIR = resolve(process.cwd(), 'src/renderer/src/i18n/locales')

const readLocale = (locale: string): Record<string, unknown> =>
  JSON.parse(readFileSync(resolve(LOCALE_DIR, `${locale}.json`), 'utf8')) as Record<string, unknown>

type AboutLocale = {
  description: string
  betaNotice: string
  title: string
  debug: { open: string; title: string }
}

const getAbout = (doc: Record<string, unknown>): AboutLocale =>
  (doc.settings as { about: AboutLocale }).about

const EXPECTED: Array<{ file: string; lng: string; description: string; betaNotice: string }> = [
  {
    file: 'zh-cn',
    lng: 'zh-CN',
    description: '愿你的事业在这个智能膨胀的时代永远坦途',
    betaNotice: '该版本为内测版本，没有任何升级功能；后续升级时建议彻底删除后再安装其他版本，避免残留与冲突'
  },
  {
    file: 'zh-tw',
    lng: 'zh-TW',
    description: '願你的事業在這個智能膨脹的時代永遠坦途',
    betaNotice: '該版本為內測版本，沒有任何升級功能；後續升級時建議徹底刪除後再安裝其他版本，避免殘留與衝突'
  },
  {
    file: 'en-us',
    lng: 'en-US',
    description: 'May your career always go smoothly in this age of ever-expanding intelligence',
    betaNotice:
      'This is an internal beta release without any update functionality. When upgrading later, we recommend completely deleting this version before installing another to avoid leftovers and conflicts.'
  }
]

const createI18n = async (locale: string, lng: string) => {
  const instance = i18n.createInstance()
  await instance.use(initReactI18next).init({
    lng,
    fallbackLng: lng,
    resources: { [lng]: { translation: readLocale(locale) } },
    interpolation: { escapeValue: false }
  })
  return instance
}

beforeEach(() => {
  Object.defineProperty(window, 'matchMedia', {
    configurable: true,
    writable: true,
    value: vi.fn().mockImplementation((query: string) => ({
      matches: false,
      media: query,
      onchange: null,
      addListener: vi.fn(),
      removeListener: vi.fn(),
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
      dispatchEvent: vi.fn()
    }))
  })
  vi.stubGlobal('api', {
    getAppInfo: vi.fn().mockResolvedValue({ version: '1.0.0-i' }),
    devTools: { toggle: vi.fn().mockResolvedValue(undefined) }
  })
})

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

describe('关于我们页三语 locale 定稿文案', () => {
  it('三语 JSON 合法，description 与 betaNotice 逐字对齐，其他 about key 未受影响', () => {
    for (const expected of EXPECTED) {
      const doc = readLocale(expected.file)
      const about = getAbout(doc)
      expect(typeof about.description).toBe('string')
      expect(about.description).toBe(expected.description)
      expect(typeof about.betaNotice).toBe('string')
      expect(about.betaNotice).toBe(expected.betaNotice)
      expect(typeof about.title).toBe('string')
      expect(about.title.trim().length).toBeGreaterThan(0)
      expect(typeof about.debug.title).toBe('string')
      expect(about.debug.title.trim().length).toBeGreaterThan(0)
      expect(typeof about.debug.open).toBe('string')
    }
  })
})

describe('AboutSettings 版本信息区渲染', () => {
  for (const expected of EXPECTED) {
    it(`${expected.lng}：渲染新描述、版本 Tag、内测小字与调试面板`, async () => {
      const instance = await createI18n(expected.file, expected.lng)
      const { container } = render(
        <I18nextProvider i18n={instance}>
          <AboutSettings />
        </I18nextProvider>
      )

      await waitFor(() => expect(container.textContent).toContain('v1.0.0-i'))

      expect(container.textContent).toContain(expected.description)

      const notice = container.querySelector('[data-eureka-about-beta-notice="true"]') as HTMLElement | null
      expect(notice).not.toBeNull()
      expect(notice?.textContent).toBe(expected.betaNotice)

      const versionTag = container.querySelector('.ant-tag') as HTMLElement | null
      expect(versionTag).not.toBeNull()
      expect(versionTag?.textContent).toBe('v1.0.0-i')
      expect(
        versionTag && notice
          ? versionTag.compareDocumentPosition(notice) & Node.DOCUMENT_POSITION_FOLLOWING
          : 0
      ).toBeTruthy()

      const noticeStyle = window.getComputedStyle(notice as HTMLElement)
      expect(noticeStyle.fontSize).toBe('12px')
      expect(noticeStyle.marginTop).toBe('8px')
      expect(['1.5', '18px']).toContain(noticeStyle.lineHeight)
      expect(noticeStyle.whiteSpace).toBe('normal')
      expect(noticeStyle.color).toContain('--color-text-3')

      const about = getAbout(readLocale(expected.file))
      const debugButton = Array.from(container.querySelectorAll('button')).find(
        (button) => button.textContent?.replace(/\s+/g, '') === about.debug.open.replace(/\s+/g, '')
      )
      expect(debugButton).toBeTruthy()
      expect(container.textContent).toContain(about.debug.title)
    })
  }
})
