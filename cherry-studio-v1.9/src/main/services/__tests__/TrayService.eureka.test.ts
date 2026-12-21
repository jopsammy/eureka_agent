/**
 * TrayService eureka 区段 —— f48 W2 / A2（FC1/FC2 通道 A）。
 *
 * 覆盖：
 * - 图标选择纯函数（orange → 橙资产；gray → 灰资产）。
 * - 菜单模板在 非 hidden / hidden 两态文案（隐藏 ↔ 展开、含显示窗口 / 退出 Eureka）。
 * - tooltip 含实例标识（注入 / env / 默认）。
 * - 退出确认路由：show 返回 quit → onConfirmedQuit 被调、**app.quit 未被调用**；
 *   hide → hideAll；cancel → 都不调。
 * - 未启用 eureka 时保持 Cherry 原行为（菜单仍为 chatbox 托盘菜单）。
 *
 * 红先证（两跑制）：`EUREKA_A2_RED=1` 时运行反事实断言（必须失败）；默认跳过 RED、只留 GREEN。
 * 三值：A2 通道 A = 单测已闭合；FC1/FC2 端到端 MDLT 属后续波，仍 `未闭合`。
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'

const h = vi.hoisted(() => ({
  trayInstances: [] as any[],
  menuTemplates: [] as any[][] ,
  appQuit: vi.fn(),
  dialogResponse: 2
}))

vi.mock('electron', () => {
  class MockTray {
    image: unknown
    tooltip = ''
    menu: unknown = null
    destroyed = false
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
    destroy() {
      this.destroyed = true
    }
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
  const app = {
    quit: h.appQuit,
    getPath: vi.fn(() => '/mock'),
    getLocale: vi.fn(() => 'zh-CN'),
    getVersion: vi.fn(() => '1.0.0'),
    on: vi.fn(),
    once: vi.fn(),
    dock: { hide: vi.fn(), show: vi.fn() }
  }
  const dialog = {
    showMessageBox: vi.fn(async () => ({ response: h.dialogResponse }))
  }
  return {
    __esModule: true,
    app,
    Menu,
    nativeImage,
    nativeTheme,
    Tray: MockTray,
    dialog,
    default: { app, Menu, nativeImage, nativeTheme, Tray: MockTray, dialog }
  }
})

vi.mock('../WindowService', () => ({
  windowService: { showMainWindow: vi.fn(), showMiniWindow: vi.fn() }
}))
vi.mock('../SelectionService', () => ({ default: { toggleEnabled: vi.fn() } }))

import zhCn from '../../../renderer/src/i18n/locales/zh-cn.json'
import {
  buildEurekaTrayMenu,
  buildEurekaTrayTooltip,
  DEFAULT_EUREKA_INSTANCE_TAG,
  enableEurekaTray,
  resolveEurekaInstanceTag,
  routeEurekaTrayExit,
  selectEurekaTrayIcon,
  TrayService
} from '../TrayService'

const RED = process.env.EUREKA_A2_RED === '1'

const testLocale = {
  showWindow: 'Show Window',
  hideWindow: 'Hide to Tray',
  expand: 'Expand',
  quit: 'Quit Eureka'
}

function lastTemplateLabels(): string[] {
  const tpl = h.menuTemplates[h.menuTemplates.length - 1] ?? []
  return tpl.filter((item) => typeof item?.label === 'string').map((item) => item.label as string)
}

beforeEach(() => {
  h.trayInstances.length = 0
  h.menuTemplates.length = 0
  h.appQuit.mockClear()
})

describe('FC1 图标选择（orange → 橙资产 / gray → 灰资产）', () => {
  it('selectEurekaTrayIcon 返回两个不同的非空资产路径', () => {
    const orange = selectEurekaTrayIcon('orange')
    const gray = selectEurekaTrayIcon('gray')
    expect(typeof orange).toBe('string')
    expect(typeof gray).toBe('string')
    expect(orange.length).toBeGreaterThan(0)
    expect(gray.length).toBeGreaterThan(0)
    expect(orange).not.toBe(gray)
  })

  it('health 事件到达后托盘图标随状态切换', () => {
    let listener: ((state: 'orange' | 'gray') => void) | null = null
    const healthService = {
      getState: () => 'orange' as const,
      on: (_event: 'health', cb: (state: 'orange' | 'gray') => void) => {
        listener = cb
        return () => {}
      }
    }

    const service = new TrayService()
    service.enableEurekaTray({ healthService, instanceTag: 'inst-7' })
    const tray = h.trayInstances[h.trayInstances.length - 1]
    expect(tray.image).toBe(selectEurekaTrayIcon('orange'))

    listener!('gray')
    expect(tray.image).toBe(selectEurekaTrayIcon('gray'))
  })
})

describe('FC2 菜单 / tooltip', () => {
  it('非 hidden 态：显示窗口 + 隐藏 + 退出 Eureka', () => {
    const items = buildEurekaTrayMenu({ health: 'orange', hidden: false, instanceTag: 'x', locale: testLocale })
    expect(items.map((item) => item.key)).toEqual(['show', 'toggle', 'separator', 'quit'])
    expect(items.find((item) => item.key === 'show')?.label).toBe('Show Window')
    expect(items.find((item) => item.key === 'toggle')?.label).toBe('Hide to Tray')
    expect(items.find((item) => item.key === 'quit')?.label).toBe('Quit Eureka')
  })

  it('hidden 态：按钮文案切「展开」', () => {
    const items = buildEurekaTrayMenu({ health: 'gray', hidden: true, instanceTag: 'x', locale: testLocale })
    expect(items.find((item) => item.key === 'toggle')?.label).toBe('Expand')
  })

  it('tooltip 含实例标识（注入 / env / 默认均不抛）', () => {
    expect(buildEurekaTrayTooltip('inst-7')).toContain('inst-7')
    expect(buildEurekaTrayTooltip('')).toContain(DEFAULT_EUREKA_INSTANCE_TAG)
    expect(resolveEurekaInstanceTag({ EUREKA_INSTANCE_TAG: '  inst-9  ' } as NodeJS.ProcessEnv)).toBe('inst-9')
    expect(resolveEurekaInstanceTag({} as NodeJS.ProcessEnv)).toBe(DEFAULT_EUREKA_INSTANCE_TAG)
  })

  it('实例启用后 tooltip / 菜单走 eureka 文案（含实例标识）', () => {
    const service = new TrayService()
    service.enableEurekaTray({ instanceTag: 'inst-7', health: 'orange' })

    const tray = h.trayInstances[h.trayInstances.length - 1]
    expect(tray.tooltip).toContain('inst-7')

    const labels = lastTemplateLabels()
    expect(labels).toContain(zhCn.eureka.tray.show_window)
    expect(labels).toContain(zhCn.eureka.tray.hide_window)
    expect(labels).toContain(zhCn.eureka.tray.quit)

    service.setEurekaHidden(true)
    expect(lastTemplateLabels()).toContain(zhCn.eureka.tray.expand)
  })

  it('未启用 eureka 时保持 Cherry 原托盘菜单（chatbox 行为不变）', () => {
    new TrayService()
    const labels = lastTemplateLabels()
    expect(labels).toContain(zhCn.tray.show_window)
    expect(labels).toContain(zhCn.tray.quit)
    expect(labels).not.toContain(zhCn.eureka.tray.quit)
  })
})

describe('托盘退出委托 onConfirmedQuit（app.quit 由 C4 接线负责，非托盘直调）', () => {
  // 口径修正（f48 W5/L2）：托盘「彻底退出」= 委托 onConfirmedQuit；生产 onConfirmedQuit 由
  // EurekaLifecycleBootstrap 接线为 requestExit → requestAppQuit（app.isQuitting=true; app.quit()）。
  // TrayService 自身**不直调** app.quit（避免绕过编排），故此处断言 app.quit 未被 TrayService 直调。
  it('show 返回 quit → onConfirmedQuit 被调（退出委托）、app.quit 未被托盘直调', async () => {
    const onConfirmedQuit = vi.fn()
    const hideAll = vi.fn()
    const service = new TrayService()
    service.enableEurekaTray({
      instanceTag: 'inst-7',
      showDialog: vi.fn(async () => 1),
      onConfirmedQuit,
      hideAll
    })

    await service.requestEurekaExit()

    expect(onConfirmedQuit).toHaveBeenCalledTimes(1)
    expect(hideAll).not.toHaveBeenCalled()
    expect(h.appQuit).not.toHaveBeenCalled()
  })

  it('show 返回 hide → hideAll 被调、quit 未调', async () => {
    const onConfirmedQuit = vi.fn()
    const hideAll = vi.fn()
    const service = new TrayService()
    service.enableEurekaTray({
      instanceTag: 'inst-7',
      showDialog: vi.fn(async () => 0),
      onConfirmedQuit,
      hideAll
    })

    await service.requestEurekaExit()

    expect(hideAll).toHaveBeenCalledTimes(1)
    expect(onConfirmedQuit).not.toHaveBeenCalled()
    expect(h.appQuit).not.toHaveBeenCalled()
  })

  it('show 返回 cancel → 两者都不调、app.quit 未调', async () => {
    const onConfirmedQuit = vi.fn()
    const hideAll = vi.fn()
    const service = new TrayService()
    service.enableEurekaTray({
      instanceTag: 'inst-7',
      showDialog: vi.fn(async () => 2),
      onConfirmedQuit,
      hideAll
    })

    await service.requestEurekaExit()

    expect(hideAll).not.toHaveBeenCalled()
    expect(onConfirmedQuit).not.toHaveBeenCalled()
    expect(h.appQuit).not.toHaveBeenCalled()
  })

  it('routeEurekaTrayExit 缺省回调时安全降级（不崩、不 app.quit）', async () => {
    const choice = await routeEurekaTrayExit({ show: async () => 1 })
    expect(choice).toBe('quit')
    expect(h.appQuit).not.toHaveBeenCalled()
  })
})

// 启用了显式启用入口模块函数（编译期覆盖）。
describe('显式启用入口', () => {
  it('enableEurekaTray 作用于已构造的单例', () => {
    new TrayService()
    enableEurekaTray({ instanceTag: 'inst-7', health: 'gray' })
    expect(TrayService.getInstance().getEurekaState().enabled).toBe(true)
    expect(TrayService.getInstance().getEurekaState().instanceTag).toBe('inst-7')
  })
})

// 红先证：反事实断言，RED 运行时必须失败（默认跳过，只留 GREEN）。
describe.skipIf(!RED)('RED 反事实（必须失败）', () => {
  it('RED：orange 图标应等于 gray 图标', () => {
    expect(selectEurekaTrayIcon('orange')).toBe(selectEurekaTrayIcon('gray'))
  })

  it('RED：hidden 态应显示「隐藏」文案', () => {
    const items = buildEurekaTrayMenu({ health: 'gray', hidden: true, instanceTag: 'x', locale: testLocale })
    expect(items.find((item) => item.key === 'toggle')?.label).toBe('Hide to Tray')
  })

  it('RED：quit 选择应直接 app.quit（而非 onConfirmedQuit）', async () => {
    await routeEurekaTrayExit({ show: async () => 1, onConfirmedQuit: vi.fn() })
    expect(h.appQuit).toHaveBeenCalled()
  })
})
