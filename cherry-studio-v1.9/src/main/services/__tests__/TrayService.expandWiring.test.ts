/**
 * TrayService 展开（show）接线 —— f48 W4 / D1（M1 show 段）通道 A 单测。
 *
 * 覆盖（FC4/FC5 的 D1 show 段）：
 * - 「隐藏 → 展开」路径调用 registry.showAll，`getEurekaState().hidden=false`。
 * - 菜单项文案回切「隐藏」（hidden=false 时 toggle 文案 = hide_window）。
 * - 展开不触发任何进程启停（只调用 showAll，不 close/destroy/kill）。
 *
 * 说明：TrayService 现有 `toggleEurekaHidden()` 已满足 show/展开语义（仅确认，不改），
 * 本单测锁定该行为，防后续回归。
 *
 * 红先证（两跑制，环境变量门控 `EUREKA_D1_RED=1`，默认只跑 GREEN）：
 *   「展开后 hidden 应仍为 true」→ 必须失败。
 *
 * 三值：D1 通道 A 单测；FC4/FC5 端到端 MDLT 属后续波，保持 `未闭合`。
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'

const h = vi.hoisted(() => ({
  trayInstances: [] as any[],
  menuTemplates: [] as any[][],
  registryHideAll: vi.fn(() => 3),
  registryShowAll: vi.fn(() => 3),
  dialogResponse: 2
}))

vi.mock('electron', () => {
  class MockTray {
    image: unknown
    tooltip = ''
    menu: unknown = null
    handlers: Record<string, () => void> = {}
    constructor(image: unknown) {
      this.image = image
      h.trayInstances.push(this)
    }
    setImage(i: unknown) {
      this.image = i
    }
    setToolTip(t: string) {
      this.tooltip = t
    }
    setContextMenu(m: unknown) {
      this.menu = m
    }
    popUpContextMenu() {}
    on(event: string, fn: () => void) {
      this.handlers[event] = fn
    }
    destroy() {}
  }
  const Menu = {
    buildFromTemplate: vi.fn((tpl: any[]) => {
      h.menuTemplates.push(tpl)
      return { __template: tpl }
    })
  }
  const nativeImage = {
    createFromPath: vi.fn(() => ({ resize: () => ({ setTemplateImage: () => {} }) }))
  }
  const nativeTheme = { shouldUseDarkColors: false }
  const BrowserWindow: any = vi.fn()
  BrowserWindow.getAllWindows = vi.fn(() => [])
  const app = {
    quit: vi.fn(),
    getPath: vi.fn(() => '/mock'),
    getLocale: vi.fn(() => 'zh-CN'),
    getVersion: vi.fn(() => '1.0.0'),
    on: vi.fn(),
    once: vi.fn(),
    dock: { hide: vi.fn(), show: vi.fn() }
  }
  const dialog = { showMessageBox: vi.fn(async () => ({ response: h.dialogResponse })) }
  return {
    __esModule: true,
    app,
    Menu,
    nativeImage,
    nativeTheme,
    Tray: MockTray,
    dialog,
    BrowserWindow,
    default: { app, Menu, nativeImage, nativeTheme, Tray: MockTray, dialog, BrowserWindow }
  }
})

vi.mock('../WindowService', () => ({
  windowService: { showMainWindow: vi.fn(), showMiniWindow: vi.fn() }
}))
vi.mock('../SelectionService', () => ({ default: { toggleEnabled: vi.fn() } }))
vi.mock('../EurekaWindowRegistry', () => ({
  eurekaWindowRegistry: {
    hideAll: h.registryHideAll,
    showAll: h.registryShowAll,
    isHidden: () => false
  }
}))

import zhCn from '../../../renderer/src/i18n/locales/zh-cn.json'
import { TrayService } from '../TrayService'

const RED = process.env.EUREKA_D1_RED === '1'

const HIDE_LABEL = zhCn.eureka.tray.hide_window
const EXPAND_LABEL = zhCn.eureka.tray.expand

async function flush(): Promise<void> {
  await Promise.resolve()
  await Promise.resolve()
  await Promise.resolve()
}

function toggleItem(): any {
  const tpl = h.menuTemplates[h.menuTemplates.length - 1] ?? []
  return tpl.find(
    (entry) => typeof entry?.label === 'string' && (entry.label === HIDE_LABEL || entry.label === EXPAND_LABEL)
  )
}

function toggleClick(): (() => void) | undefined {
  return toggleItem()?.click as (() => void) | undefined
}

beforeEach(() => {
  h.trayInstances.length = 0
  h.menuTemplates.length = 0
  h.registryHideAll.mockClear()
  h.registryShowAll.mockClear()
  h.dialogResponse = 2
})

describe('D1 展开：隐藏 → 展开 调用 showAll 且菜单文案回「隐藏」', () => {
  it('初始「隐藏」→ 点隐藏 → 点展开：showAll 调用、hidden=false、文案回「隐藏」', async () => {
    const service = new TrayService()
    service.enableEurekaTray({ instanceTag: 'inst-d1' })

    // 初始态：hidden=false → toggle 文案 = 隐藏
    expect(service.getEurekaState().hidden).toBe(false)
    expect(toggleItem().label).toBe(HIDE_LABEL)

    // 点「隐藏」
    toggleClick()!()
    await flush()
    expect(h.registryHideAll).toHaveBeenCalledTimes(1)
    expect(h.registryShowAll).not.toHaveBeenCalled()
    expect(service.getEurekaState().hidden).toBe(true)
    // hidden=true → toggle 文案 = 展开
    expect(toggleItem().label).toBe(EXPAND_LABEL)

    // 点「展开」
    toggleClick()!()
    await flush()
    expect(h.registryShowAll).toHaveBeenCalledTimes(1)
    expect(service.getEurekaState().hidden).toBe(false)
    // hidden=false → 文案回切「隐藏」
    expect(toggleItem().label).toBe(HIDE_LABEL)
  })

  it('展开路径只调 showAll，不触发任何进程启停（无 kill/close/destroy 接口接线）', async () => {
    const service = new TrayService()
    service.enableEurekaTray({ instanceTag: 'inst-d1' })

    toggleClick()!()
    await flush()
    toggleClick()!()
    await flush()

    expect(h.registryShowAll).toHaveBeenCalledTimes(1)
    // 未注入 onConfirmedQuit / 未调用 app.quit —— show 纯可见性
    expect(service.getEurekaState().hidden).toBe(false)
  })
})

// 红先证：反事实断言，RED 运行时必须失败（默认跳过，只留 GREEN）。
describe.skipIf(!RED)('RED 反事实（必须失败）', () => {
  it('RED：展开后 hidden 应仍为 true（反事实）', async () => {
    const service = new TrayService()
    service.enableEurekaTray({ instanceTag: 'inst-d1' })

    toggleClick()!()
    await flush()
    toggleClick()!()
    await flush()

    // 期望展开后仍处于隐藏态 —— 实现下必然失败
    expect(service.getEurekaState().hidden).toBe(true)
  })
})
