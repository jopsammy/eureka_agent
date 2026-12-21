/**
 * S2-GUI 补测叶 · GUI-012..021 EurekaConfigSettings（renderer-browser 真 Chromium）。
 *
 * 断言钉消费方语义（只看机判锚 + 真实 window.api 写读回）：
 * - GUI-012 工程根输入 → 驱动 EurekaProbeButton 出现 + 持久 localStorage。
 * - GUI-013 global root 输入（仅 scope=global 渲染）→ 切 scope 后出现 + 持久 localStorage。
 * - GUI-014/015/016 Scope / Migration / Mask 下拉的选项域与联动选择。
 * - GUI-017 eureka.initialized 只读展示（无复选框；属性 true + 文本「是」）。
 * - GUI-018 Apply settings → 整档写 `.eureka/config/settings.json`（不逐键混合）+ 读回生效展示；
 *   非法组合（mask≠compat 且 migration≠migrated）被拒、零写。
 * - GUI-019 Refresh → 重读 project/global 层并按 project>global>default 解析生效来源。
 * - GUI-020 Open/Close migration dialog → 开关迁移选择面（中文文案切换）。
 * - GUI-021 高级折叠区默认收起，且已删除 decision projection 调试行。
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

import EurekaConfigSettings from '../EurekaConfigSettings'

// 本文件断言可见中文文案 → 用独立 zh-CN 实例（只含被断言的 key），不污染其他测试文件。
const i18nInstance = i18n.createInstance()

beforeAll(async () => {
  await i18nInstance.use(initReactI18next).init({
    lng: 'zh-CN',
    fallbackLng: 'zh-CN',
    resources: {
      'zh-CN': {
        translation: {
          settings: {
            eureka: {
              advanced: {
                migrationOpen: '选择迁移内容',
                migrationClose: '收起迁移内容',
                initializedYes: '是',
                initializedNo: '否'
              }
            }
          }
        }
      }
    },
    interpolation: { escapeValue: false }
  })
})

const renderSettings = () =>
  render(
    <I18nextProvider i18n={i18nInstance}>
      <EurekaConfigSettings />
    </I18nextProvider>
  )

const norm = (p: string): string => p.replace(/\\/g, '/').toLowerCase()
const ROOT = 'D:\\proj'
const GLOBAL = 'D:\\global'
const PROJECT_PATH = 'D:\\proj/.eureka/config/settings.json'
const GLOBAL_PATH = 'D:\\global/.eureka/config/settings.json'

let files: Map<string, string>
let fileGet: ReturnType<typeof vi.fn>
let fileWrite: ReturnType<typeof vi.fn>
let fileMkdir: ReturnType<typeof vi.fn>
let fsRead: ReturnType<typeof vi.fn>

beforeEach(() => {
  files = new Map()
  window.localStorage.clear()
  fileGet = vi.fn(async (p: string) => (files.has(norm(p)) ? { path: p } : null))
  fileWrite = vi.fn(async (p: string, data: string) => {
    files.set(norm(p), data)
  })
  fileMkdir = vi.fn(async () => {})
  fsRead = vi.fn(async (p: string) => files.get(norm(p)) ?? '')
  vi.stubGlobal('api', { file: { get: fileGet, write: fileWrite, mkdir: fileMkdir }, fs: { readText: fsRead } })
})

afterEach(() => cleanup())

const q = (c: HTMLElement, sel: string): HTMLElement => c.querySelector(sel) as HTMLElement

const seedSettings = (path: string, doc: Record<string, unknown>): void => {
  files.set(norm(path), JSON.stringify(doc))
}

describe('GUI-012 工程根输入驱动 probe 按钮', () => {
  it('空根时无 probe 按钮；输入绝对根后出现 [data-eureka-probe-root] 并持久化', () => {
    const { container } = renderSettings()
    const input = q(container, '[data-eureka-config-root-input]') as HTMLInputElement
    expect(input).not.toBeNull()
    expect(container.querySelector('[data-eureka-probe-root]')).toBeNull()

    fireEvent.change(input, { target: { value: ROOT } })
    expect(container.querySelector('[data-eureka-probe-root]')).not.toBeNull()
    expect(window.localStorage.getItem('eureka.probe.root')).toBe(ROOT)

    // 红先证：反事实（输入后仍未持久化）必须抛错
    expect(() => expect(window.localStorage.getItem('eureka.probe.root')).toBeNull()).toThrow()
  })
})

describe('GUI-013 global root 输入（仅 scope=global 时渲染）', () => {
  it('切到 global 后出现 → 输入持久化到 eureka.settings.globalRoot', () => {
    const { container } = renderSettings()
    expect(container.querySelector('[data-eureka-config-global-root-input]')).toBeNull()

    fireEvent.change(q(container, 'select[data-eureka-settings-scope]'), { target: { value: 'global' } })
    const input = q(container, '[data-eureka-config-global-root-input]') as HTMLInputElement
    expect(input).not.toBeNull()
    fireEvent.change(input, { target: { value: GLOBAL } })
    expect(window.localStorage.getItem('eureka.settings.globalRoot')).toBe(GLOBAL)

    // 红先证：反事实（未持久化）必须抛错
    expect(() => expect(window.localStorage.getItem('eureka.settings.globalRoot')).toBeNull()).toThrow()
  })
})

describe('GUI-014/015/016 Scope/Migration/Mask 下拉', () => {
  it('三下拉默认值与选项域正确', () => {
    const { container } = renderSettings()
    const scope = q(container, 'select[data-eureka-settings-scope]') as HTMLSelectElement
    const migration = q(container, 'select[data-eureka-settings-migration]') as HTMLSelectElement
    const mask = q(container, 'select[data-eureka-settings-mask]') as HTMLSelectElement

    expect(scope.value).toBe('project')
    expect(Array.from(scope.querySelectorAll('option')).map((o) => (o as HTMLOptionElement).value)).toEqual([
      'project',
      'global'
    ])
    expect(migration.value).toBe('compat')
    expect(Array.from(migration.querySelectorAll('option')).map((o) => (o as HTMLOptionElement).value)).toEqual([
      'compat',
      'migrated'
    ])
    expect(mask.value).toBe('compat')
    expect(Array.from(mask.querySelectorAll('option')).map((o) => (o as HTMLOptionElement).value)).toEqual([
      'compat',
      'mask',
      'dual_projection'
    ])

    fireEvent.change(scope, { target: { value: 'global' } })
    expect(scope.value).toBe('global')
    fireEvent.change(migration, { target: { value: 'migrated' } })
    expect(migration.value).toBe('migrated')
    fireEvent.change(mask, { target: { value: 'dual_projection' } })
    expect(mask.value).toBe('dual_projection')

    // 红先证：反事实（scope 仍 project）必须抛错
    expect(() => expect(scope.value).toBe('project')).toThrow()
  })
})

describe('GUI-017 eureka.initialized 只读展示', () => {
  it('无复选框；只读属性为 true 且文本显示「是」', () => {
    const { container } = renderSettings()
    expect(container.querySelector('input[type="checkbox"][data-eureka-settings-initialized]')).toBeNull()
    const el = q(container, '[data-eureka-settings-initialized]')
    expect(el.tagName).not.toBe('INPUT')
    expect(el.getAttribute('data-eureka-settings-initialized')).toBe('true')
    expect(el.textContent).toContain('是')

    // 红先证：反事实（属性为 false）必须抛错
    expect(() => expect(el.getAttribute('data-eureka-settings-initialized')).toBe('false')).toThrow()
  })
})

describe('GUI-018 Apply settings', () => {
  it('合法组合 → 整档写 settings.json 并读回生效', async () => {
    const { container } = renderSettings()
    fireEvent.change(q(container, '[data-eureka-config-root-input]'), { target: { value: ROOT } })
    fireEvent.change(q(container, 'select[data-eureka-settings-migration]'), { target: { value: 'migrated' } })
    fireEvent.change(q(container, 'select[data-eureka-settings-mask]'), { target: { value: 'mask' } })
    fireEvent.click(q(container, '[data-eureka-settings-apply]'))

    await waitFor(() => expect(fileWrite).toHaveBeenCalled())
    const call = fileWrite.mock.calls.find((c) => norm(String(c[0])).endsWith('/.eureka/config/settings.json'))
    expect(call).toBeTruthy()
    const doc = JSON.parse(String(call![1]))
    expect(doc.schema_version).toBe('1.0.0')
    expect(doc.scope).toBe('project')
    expect(doc.migration.mode).toBe('migrated')
    expect(doc.migration.migrated_pairs.length).toBe(6)
    expect(doc.mask.mode).toBe('mask')
    expect(doc.eureka.initialized).toBe(true)

    await waitFor(() => expect(q(container, '[data-eureka-settings-effective]').getAttribute('data-source')).toBe('project'))
    const effective = q(container, '[data-eureka-settings-effective]')
    expect(effective.getAttribute('data-migration')).toBe('migrated')
    expect(effective.getAttribute('data-mask')).toBe('mask')
    expect(q(container, '[data-eureka-settings-status]').getAttribute('data-eureka-settings-status')).toBe('applied')

    // 红先证：反事实（未写文件）必须抛错
    expect(() => expect(fileWrite).not.toHaveBeenCalled()).toThrow()
  })

  it('非法组合（mask=mask 且 migration=compat）→ 拒绝且零写', async () => {
    const { container } = renderSettings()
    fireEvent.change(q(container, '[data-eureka-config-root-input]'), { target: { value: ROOT } })
    fireEvent.change(q(container, 'select[data-eureka-settings-mask]'), { target: { value: 'mask' } })
    fireEvent.click(q(container, '[data-eureka-settings-apply]'))

    await waitFor(() =>
      expect(q(container, '[data-eureka-settings-status]').getAttribute('data-eureka-settings-status')).toBe('rejected')
    )
    const status = q(container, '[data-eureka-settings-status]')
    expect(status.getAttribute('data-eureka-settings-error')).toBe('mask/dual_projection requires migration.mode=migrated')
    expect(fileWrite).not.toHaveBeenCalled()

    // 红先证：反事实（非法组合仍写入）必须抛错
    expect(() => expect(fileWrite).toHaveBeenCalled()).toThrow()
  })
})

describe('GUI-019 Refresh 分层解析', () => {
  it('project 层覆盖 global 层（project 优先）', async () => {
    seedSettings(PROJECT_PATH, {
      schema_version: '1.0.0',
      scope: 'project',
      eureka: { initialized: true },
      migration: { mode: 'migrated', sources: [], migrated_pairs: [] },
      mask: { mode: 'compat', targets: [] }
    })
    seedSettings(GLOBAL_PATH, {
      schema_version: '1.0.0',
      scope: 'global',
      eureka: { initialized: false },
      migration: { mode: 'compat', sources: [], migrated_pairs: [] },
      mask: { mode: 'mask', targets: [] }
    })

    const { container } = renderSettings()
    fireEvent.change(q(container, '[data-eureka-config-root-input]'), { target: { value: ROOT } })
    fireEvent.change(q(container, 'select[data-eureka-settings-scope]'), { target: { value: 'global' } })
    fireEvent.change(q(container, '[data-eureka-config-global-root-input]'), { target: { value: GLOBAL } })
    fireEvent.click(q(container, '[data-eureka-settings-refresh]'))

    await waitFor(() => expect(q(container, '[data-eureka-settings-effective]').getAttribute('data-source')).toBe('project'))
    const effective = q(container, '[data-eureka-settings-effective]')
    expect(effective.getAttribute('data-migration')).toBe('migrated')
    expect(effective.getAttribute('data-scope')).toBe('project')

    // 红先证：反事实（来源为 global）必须抛错
    expect(() => expect(effective.getAttribute('data-source')).toBe('global')).toThrow()
  })

  it('仅 global 层存在 → 生效来源为 global', async () => {
    seedSettings(GLOBAL_PATH, {
      schema_version: '1.0.0',
      scope: 'global',
      eureka: { initialized: true },
      migration: { mode: 'migrated', sources: [], migrated_pairs: [] },
      mask: { mode: 'mask', targets: [] }
    })

    const { container } = renderSettings()
    fireEvent.change(q(container, '[data-eureka-config-root-input]'), { target: { value: ROOT } })
    fireEvent.change(q(container, 'select[data-eureka-settings-scope]'), { target: { value: 'global' } })
    fireEvent.change(q(container, '[data-eureka-config-global-root-input]'), { target: { value: GLOBAL } })
    fireEvent.click(q(container, '[data-eureka-settings-refresh]'))

    await waitFor(() => expect(q(container, '[data-eureka-settings-effective]').getAttribute('data-source')).toBe('global'))
    const effective = q(container, '[data-eureka-settings-effective]')
    expect(effective.getAttribute('data-scope')).toBe('global')
    expect(effective.getAttribute('data-migration')).toBe('migrated')
  })

  it('两层都缺失 → 生效来源为 default（compat 兜底）', async () => {
    const { container } = renderSettings()
    fireEvent.change(q(container, '[data-eureka-config-root-input]'), { target: { value: ROOT } })
    fireEvent.click(q(container, '[data-eureka-settings-refresh]'))

    await waitFor(() => expect(q(container, '[data-eureka-settings-effective]').getAttribute('data-source')).toBe('default'))
    const effective = q(container, '[data-eureka-settings-effective]')
    expect(effective.getAttribute('data-migration')).toBe('compat')
    expect(effective.getAttribute('data-initialized')).toBe('false')

    // 红先证：反事实（default 层 initialized 为 true）必须抛错
    expect(() => expect(effective.getAttribute('data-initialized')).toBe('true')).toThrow()
  })
})

describe('GUI-020 Open/Close migration dialog', () => {
  it('点击开关 → 迁移选择面出现/消失，按钮文案切换', () => {
    const { container } = renderSettings()
    const openBtn = q(container, '[data-eureka-migration-open]')
    expect(container.querySelector('[data-eureka-migration-dialog]')).toBeNull()
    expect(openBtn.textContent).toContain('选择迁移内容')

    fireEvent.click(openBtn)
    expect(container.querySelector('[data-eureka-migration-dialog]')).not.toBeNull()
    expect(openBtn.textContent).toContain('收起迁移内容')

    fireEvent.click(openBtn)
    expect(container.querySelector('[data-eureka-migration-dialog]')).toBeNull()
    expect(openBtn.textContent).toContain('选择迁移内容')

    // 红先证：反事实（关闭后仍存在 dialog）必须抛错
    expect(() => expect(container.querySelector('[data-eureka-migration-dialog]')).not.toBeNull()).toThrow()
  })
})

describe('GUI-021 高级折叠区与调试行移除', () => {
  it('details 默认不展开，且不再渲染 decision projection', () => {
    const { container } = renderSettings()
    const details = container.querySelector('details[data-eureka-settings-advanced]') as HTMLDetailsElement
    expect(details).not.toBeNull()
    expect(details.open).toBe(false)
    expect(container.textContent).not.toContain('decision projection')
    expect(container.querySelector('[data-eureka-settings-manifest-projection]')).toBeNull()

    // 红先证：反事实（details 默认展开）必须抛错
    expect(() => expect(details.open).toBe(true)).toThrow()
  })
})
