/**
 * S2-GUI 补测叶 · GUI-024..028 ProkaryonSettings（renderer-browser 真 Chromium）。
 *
 * 断言钉消费方语义（只看机判锚 + 真实 localStorage/window.open）：
 * - GUI-024 端口输入：Enter=应用；非法端口 / 保留共享口 23333 报错且不应用。
 * - GUI-025 Apply：持久化端口 + iframe src 切到新端口。
 * - GUI-026 Reload：重载 iframe（remount）；未应用（appliedPort=null）时先 apply。
 * - GUI-027 Open external：window.open 打开 `127.0.0.1:<port>/ui/settings`；无 url 时禁用。
 * - GUI-028 内嵌 module7 settings iframe：src = `http://127.0.0.1:<port>/ui/settings?embed=1&theme=<light|dark>`。
 *
 * 红先证：关键判据后附反事实断言。
 */
import { cleanup, fireEvent, render, waitFor } from '@testing-library/react'
import i18n from 'i18next'
import { I18nextProvider, initReactI18next } from 'react-i18next'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('@renderer/context/ThemeProvider', () => ({
  useTheme: () => ({ theme: 'light', settedTheme: 'light', toggleTheme: () => {}, setTheme: () => {} })
}))

import ProkaryonSettings, { PROKARYON_DEFAULT_PORT, PROKARYON_PORT_STORAGE_KEY } from '../ProkaryonSettings'

// 本文件断言可见译文 → 用独立 zh-CN 实例（只含被断言的 key），不污染其他测试文件。
const i18nInstance = i18n.createInstance()

beforeAll(async () => {
  await i18nInstance.use(initReactI18next).init({
    lng: 'zh-CN',
    fallbackLng: 'zh-CN',
    resources: {
      'zh-CN': {
        translation: {
          settings: {
            prokaryon: {
              title: 'Prokaryon',
              description: 'desc',
              connection: 'Connection',
              port: 'Port',
              apply: 'Apply',
              reload: 'Reload',
              open_external: 'Open external',
              port_hint: 'hint',
              empty: 'empty',
              invalid_port: 'invalid_port-error',
              blocked_port: 'blocked_port-error'
            }
          }
        }
      }
    },
    interpolation: { escapeValue: false }
  })
})

beforeEach(() => {
  window.localStorage.clear()
})

afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
})

const q = (c: HTMLElement, sel: string): HTMLElement => c.querySelector(sel) as HTMLElement

const renderSettings = () =>
  render(
    <I18nextProvider i18n={i18nInstance}>
      <ProkaryonSettings />
    </I18nextProvider>
  )

describe('GUI-024 端口输入（Enter=应用 / 校验 / 禁共享口）', () => {
  it('默认端口 23336 显示于输入框', () => {
    const { container } = renderSettings()
    const input = q(container, '[data-f701-port-input]') as HTMLInputElement
    expect(input.value).toBe(String(PROKARYON_DEFAULT_PORT))
  })

  it('非法值 + Enter → 报错（invalid_port）', () => {
    const { container } = renderSettings()
    const input = q(container, '[data-f701-port-input]')
    fireEvent.change(input, { target: { value: 'abc' } })
    fireEvent.keyDown(input, { key: 'Enter' })
    const err = q(container, '[data-f701-port-error]')
    expect(err).not.toBeNull()
    expect(err.textContent).toContain('invalid_port')

    // 红先证：反事实（无报错）必须抛错
    expect(() => expect(container.querySelector('[data-f701-port-error]')).toBeNull()).toThrow()
  })

  it('保留共享口 23333 → 报错（blocked_port）且 iframe 端口不变', () => {
    const { container } = renderSettings()
    const input = q(container, '[data-f701-port-input]')
    fireEvent.change(input, { target: { value: '23333' } })
    fireEvent.keyDown(input, { key: 'Enter' })
    expect(q(container, '[data-f701-port-error]').textContent).toContain('blocked_port')
    const iframe = q(container, '[data-f701-iframe]')
    expect(iframe.getAttribute('data-f701-iframe-src')).toBe(
      `http://127.0.0.1:${PROKARYON_DEFAULT_PORT}/ui/settings?embed=1&theme=light`
    )

    // 红先证：反事实（已切到 23333）必须抛错
    expect(() =>
      expect(iframe.getAttribute('data-f701-iframe-src')).toBe('http://127.0.0.1:23333/ui/settings?embed=1&theme=light')
    ).toThrow()
  })

  it('Enter 合法端口 → 应用（iframe 切到新端口）', () => {
    const { container } = renderSettings()
    const input = q(container, '[data-f701-port-input]')
    fireEvent.change(input, { target: { value: '24000' } })
    fireEvent.keyDown(input, { key: 'Enter' })
    expect(q(container, '[data-f701-iframe]').getAttribute('data-f701-iframe-src')).toBe(
      'http://127.0.0.1:24000/ui/settings?embed=1&theme=light'
    )
  })
})

describe('GUI-025 Apply 持久化 + 重载 iframe', () => {
  it('Apply → localStorage 落端口 + iframe src 更新', () => {
    const { container } = renderSettings()
    fireEvent.change(q(container, '[data-f701-port-input]'), { target: { value: '24000' } })
    fireEvent.click(q(container, '[data-f701-apply]'))

    expect(window.localStorage.getItem(PROKARYON_PORT_STORAGE_KEY)).toBe('24000')
    expect(q(container, '[data-f701-iframe]').getAttribute('data-f701-iframe-src')).toBe(
      'http://127.0.0.1:24000/ui/settings?embed=1&theme=light'
    )

    // 红先证：反事实（未持久化）必须抛错
    expect(() => expect(window.localStorage.getItem(PROKARYON_PORT_STORAGE_KEY)).toBeNull()).toThrow()
  })
})

describe('GUI-026 Reload 重载 iframe', () => {
  it('已应用状态 Reload → iframe 节点 remount（key 变化）', async () => {
    const { container } = renderSettings()
    fireEvent.change(q(container, '[data-f701-port-input]'), { target: { value: '24000' } })
    fireEvent.click(q(container, '[data-f701-apply]'))

    const first = container.querySelector('[data-f701-iframe]')
    expect(first).not.toBeNull()
    fireEvent.click(q(container, '[data-f701-reload]'))

    await waitFor(() => {
      const second = container.querySelector('[data-f701-iframe]')
      expect(second).not.toBeNull()
      expect(second).not.toBe(first)
    })

    // 红先证：反事实（reload 未 remount，仍是同一节点）必须抛错
    expect(() => expect(container.querySelector('[data-f701-iframe]')).toBe(first)).toThrow()
  })

  it('未应用（appliedPort=null）Reload → 先 apply，iframe 出现', async () => {
    window.localStorage.setItem(PROKARYON_PORT_STORAGE_KEY, 'not-a-port')
    const { container } = renderSettings()
    expect(container.querySelector('[data-f701-iframe]')).toBeNull()
    expect(container.querySelector('[data-f701-empty]')).not.toBeNull()

    fireEvent.change(q(container, '[data-f701-port-input]'), { target: { value: '24001' } })
    fireEvent.click(q(container, '[data-f701-reload]'))

    await waitFor(() =>
      expect(container.querySelector('[data-f701-iframe]')).not.toBeNull()
    )
    expect(q(container, '[data-f701-iframe]').getAttribute('data-f701-iframe-src')).toBe(
      'http://127.0.0.1:24001/ui/settings?embed=1&theme=light'
    )
  })
})

describe('GUI-027 Open external 外部浏览器', () => {
  it('有 url → window.open 打开 127.0.0.1:<port>/ui/settings', () => {
    const openSpy = vi.spyOn(window, 'open').mockImplementation(() => null)
    const { container } = renderSettings()
    fireEvent.click(q(container, '[data-f701-open-external]'))
    expect(openSpy).toHaveBeenCalledWith(
      `http://127.0.0.1:${PROKARYON_DEFAULT_PORT}/ui/settings`,
      '_blank',
      'noopener,noreferrer'
    )

    // 红先证：反事实（未调用 window.open）必须抛错
    expect(() => expect(openSpy).not.toHaveBeenCalled()).toThrow()
  })

  it('无 url（appliedPort=null）→ 按钮禁用且点击不打开', () => {
    window.localStorage.setItem(PROKARYON_PORT_STORAGE_KEY, 'not-a-port')
    const openSpy = vi.spyOn(window, 'open').mockImplementation(() => null)
    const { container } = renderSettings()
    const btn = q(container, '[data-f701-open-external]') as HTMLButtonElement
    expect(btn.disabled).toBe(true)
    fireEvent.click(btn)
    expect(openSpy).not.toHaveBeenCalled()
  })
})

describe('GUI-028 内嵌 module7 settings iframe', () => {
  it('iframe 存在且 src=127.0.0.1:<port>/ui/settings，带 title', () => {
    const { container } = renderSettings()
    const iframe = q(container, '[data-f701-iframe]') as HTMLIFrameElement
    expect(iframe).not.toBeNull()
    expect(iframe.getAttribute('src')).toBe(
      `http://127.0.0.1:${PROKARYON_DEFAULT_PORT}/ui/settings?embed=1&theme=light`
    )
    expect(iframe.getAttribute('data-f701-iframe-src')).toBe(
      `http://127.0.0.1:${PROKARYON_DEFAULT_PORT}/ui/settings?embed=1&theme=light`
    )
    expect(iframe.getAttribute('title')).toBeTruthy()
    // title 取 settings.prokaryon.title（本文件经 I18nextProvider 注入，解析为译文）；此处只钉存在性

    // 红先证：反事实（无 iframe）必须抛错
    expect(() => expect(container.querySelector('[data-f701-iframe]')).toBeNull()).toThrow()
  })
})

describe('GUI-030 iframe 填满剩余高度 + 分组弹性（不再固定 720）', () => {
  it('iframe height=100%、minHeight=320、width=100%；分组 flex 含 1', () => {
    const { container } = renderSettings()
    const iframe = q(container, '[data-f701-iframe]') as HTMLIFrameElement

    expect(iframe.style.height).toBe('100%')
    expect(iframe.style.minHeight).toBe('320px')
    expect(iframe.style.width).toBe('100%')

    const group = q(container, '[data-f701-iframe-group]') as HTMLElement
    expect(group).not.toBeNull()
    expect(group.style.flex).toContain('1')
    expect(group.style.background).toBe('transparent')
    expect(group.style.border === '' || group.style.border.includes('none')).toBe(true)
    expect(['0px', '0']).toContain(group.style.marginBottom)

    // 红先证：反事实（仍固定 calc / maxHeight / 白底分组）必须抛错
    expect(() => expect(iframe.style.height).toContain('calc')).toThrow()
    expect(() => expect(iframe.style.maxHeight).toBe('720px')).toThrow()
    expect(() => expect(group.style.flex).not.toContain('1')).toThrow()
    expect(() => expect(group.style.background).toBe('var(--color-background)')).toThrow()
    expect(() => expect(group.style.marginBottom).toBe('20px')).toThrow()
  })
})

describe('GUI-029 标题 / 连接分组 / hint 文案', () => {
  it('标题与「连接」小标题存在，hint 来自 port_hint', () => {
    const { container } = renderSettings()
    expect(container.textContent).toContain('Prokaryon')
    expect(container.textContent).toContain('Connection')
    expect(q(container, '[data-f701-port-hint]').textContent).toBe('hint')

    // 红先证：反事实（hint 未取自 port_hint）必须抛错
    expect(() => expect(q(container, '[data-f701-port-hint]').textContent).toBe('other')).toThrow()
  })
})
