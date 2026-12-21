/**
 * TrayService hide/show 接线 —— f48 W3 / B2（M1 hide 段）通道 A 单测。
 *
 * 覆盖：
 * - 未显式传 hideAll/showAll 时，托盘「隐藏」经注册表 `eurekaWindowRegistry.hideAll()`，
 *   「展开」经 `showAll()`（缺省接线）。
 * - 显式传入的 hideAll/showAll 优先于注册表缺省。
 * - 退出确认「取消」不调用 hideAll（FC9 取消语义）。
 *
 * 红先证（两跑制）：`EUREKA_B2_RED=1` 时运行反事实断言（期望取消应调用 hideAll → 必须失败）；
 * 默认跳过 RED，只留 GREEN。三值：B2 通道 A 单测；FC4/FC9 端到端 MDLT 属后续，仍 `未闭合`。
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

const RED = process.env.EUREKA_B2_RED === '1'

const HIDE_LABEL = zhCn.eureka.tray.hide_window
const EXPAND_LABEL = zhCn.eureka.tray.expand

async function flush(): Promise<void> {
  await Promise.resolve()
  await Promise.resolve()
  await Promise.resolve()
}

function toggleClick(): (() => void) | undefined {
  const tpl = h.menuTemplates[h.menuTemplates.length - 1] ?? []
  const item = tpl.find(
    (entry) => typeof entry?.label === 'string' && (entry.label === HIDE_LABEL || entry.label === EXPAND_LABEL)
  )
  return item?.click as (() => void) | undefined
}

beforeEach(() => {
  h.trayInstances.length = 0
  h.menuTemplates.length = 0
  h.registryHideAll.mockClear()
  h.registryShowAll.mockClear()
  h.dialogResponse = 2
})

describe('B2 缺省 hide/show 接线到窗口登记表', () => {
  it('未传 hideAll/showAll：点「隐藏」经 registry.hideAll，hidden 置 true', async () => {
    const service = new TrayService()
    service.enableEurekaTray({ instanceTag: 'inst-b2' })

    const click = toggleClick()
    expect(click).toBeTypeOf('function')
    click!()
    await flush()

    expect(h.registryHideAll).toHaveBeenCalledTimes(1)
    expect(h.registryShowAll).not.toHaveBeenCalled()
    expect(service.getEurekaState().hidden).toBe(true)
  })

  it('隐藏后再点「展开」经 registry.showAll，hidden 置 false', async () => {
    const service = new TrayService()
    service.enableEurekaTray({ instanceTag: 'inst-b2' })

    toggleClick()!()
    await flush()
    expect(service.getEurekaState().hidden).toBe(true)

    toggleClick()!()
    await flush()

    expect(h.registryShowAll).toHaveBeenCalledTimes(1)
    expect(service.getEurekaState().hidden).toBe(false)
  })

  it('显式传入 hideAll 优先于 registry 缺省', async () => {
    const explicitHideAll = vi.fn()
    const service = new TrayService()
    service.enableEurekaTray({ instanceTag: 'inst-b2', hideAll: explicitHideAll })

    toggleClick()!()
    await flush()

    expect(explicitHideAll).toHaveBeenCalledTimes(1)
    expect(h.registryHideAll).not.toHaveBeenCalled()
  })
})

describe('FC9 取消语义：取消不 hide', () => {
  it('确认框选「取消」不调用 registry.hideAll/showAll、hidden 不变', async () => {
    h.dialogResponse = 2 // cancel
    const service = new TrayService()
    service.enableEurekaTray({ instanceTag: 'inst-b2' })

    await service.requestEurekaExit()
    await flush()

    expect(h.registryHideAll).not.toHaveBeenCalled()
    expect(h.registryShowAll).not.toHaveBeenCalled()
    expect(service.getEurekaState().hidden).toBe(false)
  })
})

// 红先证：反事实断言，RED 运行时必须失败（默认跳过，只留 GREEN）。
describe.skipIf(!RED)('RED 反事实（必须失败）', () => {
  it('RED：取消应调用 registry.hideAll（反事实）', async () => {
    h.dialogResponse = 2
    const service = new TrayService()
    service.enableEurekaTray({ instanceTag: 'inst-b2' })

    await service.requestEurekaExit()
    await flush()

    expect(h.registryHideAll).toHaveBeenCalled()
  })
})
