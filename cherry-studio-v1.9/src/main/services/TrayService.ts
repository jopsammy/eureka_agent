import { t as mainLocaleT } from '@main/utils/locales'
import { isLinux, isMac, isWin } from '@main/constant'
import { locales } from '@main/utils/locales'
import type { MenuItemConstructorOptions } from 'electron'
import { app, dialog, Menu, nativeImage, nativeTheme, Tray } from 'electron'

import icon from '../../../build/tray_icon.png?asset'
import iconDark from '../../../build/tray_icon_dark.png?asset'
import eurekaGrayIcon from '../../../build/tray_icon_eureka_gray.png?asset'
import eurekaOrangeIcon from '../../../build/tray_icon_eureka_orange.png?asset'
import iconLight from '../../../build/tray_icon_light.png?asset'
import { ConfigKeys, configManager } from './ConfigManager'
import type { EurekaExitChoice, EurekaExitConfirmOptions, ShowEurekaExitConfirm } from './EurekaExitConfirmService'
import { applyEurekaExitChoice, confirmEurekaExit } from './EurekaExitConfirmService'
import { eurekaWindowRegistry } from './EurekaWindowRegistry'
import selectionService from './SelectionService'
import { windowService } from './WindowService'

/** eureka 托盘健康态：orange = 后端可达；gray = 仅 Electron 壳。 */
export type EurekaTrayIconState = 'orange' | 'gray'

/** 未注入实例标识时的合理默认（缺失不抛）。 */
export const DEFAULT_EUREKA_INSTANCE_TAG = 'default'

/** 图标选择（纯函数）：orange → N7 橙资产；gray → N8 灰资产。 */
export function selectEurekaTrayIcon(state: EurekaTrayIconState): string {
  return state === 'orange' ? eurekaOrangeIcon : eurekaGrayIcon
}

/** 解析实例标识：注参优先，其次 `EUREKA_INSTANCE_TAG`，缺失回落默认值。 */
export function resolveEurekaInstanceTag(env: NodeJS.ProcessEnv = process.env): string {
  const raw = typeof env.EUREKA_INSTANCE_TAG === 'string' ? env.EUREKA_INSTANCE_TAG.trim() : ''
  return raw || DEFAULT_EUREKA_INSTANCE_TAG
}

/** tooltip（纯函数）：含实例标识。 */
export function buildEurekaTrayTooltip(instanceTag: string): string {
  const tag = (instanceTag ?? '').trim() || DEFAULT_EUREKA_INSTANCE_TAG
  return `Eureka Agent · ${tag}`
}

export interface EurekaTrayMenuLocale {
  showWindow: string
  hideWindow: string
  expand: string
  quit: string
}

export interface EurekaTrayMenuInput {
  health: EurekaTrayIconState
  hidden: boolean
  instanceTag: string
  locale: EurekaTrayMenuLocale
}

export type EurekaTrayMenuKey = 'show' | 'toggle' | 'separator' | 'quit'

export interface EurekaTrayMenuItem {
  key: EurekaTrayMenuKey
  label?: string
}

/**
 * 菜单模板构造（纯函数）：{ 显示窗口 / 隐藏|展开 / 退出 Eureka }。
 * hidden 态按钮文案切「展开」，非 hidden 态为「隐藏」。
 */
export function buildEurekaTrayMenu(input: EurekaTrayMenuInput): EurekaTrayMenuItem[] {
  return [
    { key: 'show', label: input.locale.showWindow },
    { key: 'toggle', label: input.hidden ? input.locale.expand : input.locale.hideWindow },
    { key: 'separator' },
    { key: 'quit', label: input.locale.quit }
  ]
}

export interface EurekaTrayHealthSource {
  getState(): EurekaTrayIconState
  on(event: 'health', listener: (state: EurekaTrayIconState) => void): () => void
}

export interface EurekaTrayEnableOptions {
  /** A1 健康服务：提供当前态与变更事件。 */
  healthService?: EurekaTrayHealthSource | null
  /** 实例标识（缺省读 env / 默认值）。 */
  instanceTag?: string
  /** 隐藏全部 GUI+TUI 窗口（B2/D1 后续接线；缺失安全 no-op）。 */
  hideAll?: () => void | Promise<void>
  /** 展开全部已登记窗口（D1 后续接线；缺失安全 no-op）。 */
  showAll?: () => void | Promise<void>
  /** 确认彻底退出后的接线（C2/C4 后续接线；本点绝不自实现 kill / app.quit）。 */
  onConfirmedQuit?: () => void | Promise<void>
  /** 确认对话框替身（生产缺省用 electron dialog）。 */
  showDialog?: ShowEurekaExitConfirm
  /** 未提供 healthService 时的初始态。 */
  health?: EurekaTrayIconState
}

/** 退出确认路由（绝不 app.quit）：quit → onConfirmedQuit；hide → hideAll；cancel → 无。 */
export interface EurekaTrayExitRouteHandlers {
  show: ShowEurekaExitConfirm
  hideAll?: () => void | Promise<void>
  onConfirmedQuit?: () => void | Promise<void>
}

export async function routeEurekaTrayExit(handlers: EurekaTrayExitRouteHandlers): Promise<EurekaExitChoice> {
  const choice = await confirmEurekaExit(mainLocaleT, handlers.show)
  await applyEurekaExitChoice(choice, {
    hide: handlers.hideAll,
    quit: handlers.onConfirmedQuit
  })
  return choice
}

async function defaultEurekaExitShow(options: EurekaExitConfirmOptions): Promise<number> {
  const { response } = await dialog.showMessageBox({
    type: 'question',
    title: options.title,
    message: options.message,
    buttons: options.buttons,
    defaultId: options.defaultId,
    cancelId: options.cancelId,
    noLink: true
  })
  return response
}

export class TrayService {
  private static instance: TrayService
  private tray: Tray | null = null
  private contextMenu: Menu | null = null

  private eurekaEnabled = false
  private eurekaHealth: EurekaTrayIconState = 'gray'
  private eurekaHidden = false
  private eurekaInstanceTag = DEFAULT_EUREKA_INSTANCE_TAG
  private eurekaOptions: EurekaTrayEnableOptions = {}
  private eurekaUnsubscribe: (() => void) | null = null

  constructor() {
    this.watchConfigChanges()
    this.updateTray()
    TrayService.instance = this
  }

  public static getInstance() {
    return TrayService.instance
  }

  /**
   * 显式启用 eureka 托盘：health 事件驱动橙/灰图标；tooltip 含实例标识；
   * 菜单改为 { 显示窗口 / 隐藏|展开 / 退出 Eureka }；退出走 B1 确认服务。
   * 未调用 = 保持 Cherry 原行为（chatbox）。
   */
  public enableEurekaTray(options: EurekaTrayEnableOptions = {}): void {
    this.eurekaEnabled = true
    // f48 B2：hide/show 缺省接线到窗口登记表；调用方显式传入者优先。
    this.eurekaOptions = {
      ...options,
      hideAll:
        options.hideAll ??
        (() => {
          eurekaWindowRegistry.hideAll()
        }),
      showAll:
        options.showAll ??
        (() => {
          eurekaWindowRegistry.showAll()
        })
    }
    this.eurekaInstanceTag = (options.instanceTag ?? resolveEurekaInstanceTag()).trim() || DEFAULT_EUREKA_INSTANCE_TAG
    this.eurekaHealth = options.healthService?.getState() ?? options.health ?? 'gray'
    this.eurekaHidden = false

    if (this.eurekaUnsubscribe) {
      this.eurekaUnsubscribe()
      this.eurekaUnsubscribe = null
    }
    if (options.healthService) {
      this.eurekaUnsubscribe = options.healthService.on('health', (state) => {
        this.setEurekaHealth(state)
      })
    }

    // J8：eureka 模式强制常驻托盘（不受 getTray() 关闭影响）。
    this.updateTray()
  }

  /** 供 A2 自省 / 后续 B2/D1 读取当前 eureka 托盘态。 */
  public getEurekaState(): { enabled: boolean; health: EurekaTrayIconState; hidden: boolean; instanceTag: string } {
    return {
      enabled: this.eurekaEnabled,
      health: this.eurekaHealth,
      hidden: this.eurekaHidden,
      instanceTag: this.eurekaInstanceTag
    }
  }

  /** health 事件入口：切换图标并刷新菜单。 */
  public setEurekaHealth(state: EurekaTrayIconState): void {
    if (!this.eurekaEnabled || this.eurekaHealth === state) return
    this.eurekaHealth = state
    this.applyEurekaTrayIcon()
    this.updateContextMenu()
  }

  /** 供 B2/D1 置位 hidden 态（触发菜单「隐藏↔展开」文案切换）。 */
  public setEurekaHidden(hidden: boolean): void {
    if (!this.eurekaEnabled || this.eurekaHidden === hidden) return
    this.eurekaHidden = hidden
    this.updateContextMenu()
  }

  /** 托盘「退出 Eureka」：统一确认 → hide/quit/cancel 路由（绝不 app.quit）。 */
  public async requestEurekaExit(): Promise<EurekaExitChoice> {
    return routeEurekaTrayExit({
      show: this.eurekaOptions.showDialog ?? defaultEurekaExitShow,
      hideAll: this.eurekaOptions.hideAll,
      onConfirmedQuit: this.eurekaOptions.onConfirmedQuit
    })
  }

  private async toggleEurekaHidden(): Promise<void> {
    if (this.eurekaHidden) {
      await this.eurekaOptions.showAll?.()
      this.setEurekaHidden(false)
    } else {
      await this.eurekaOptions.hideAll?.()
      this.setEurekaHidden(true)
    }
  }

  private createTray() {
    this.destroyTray()

    const eurekaIconPath = this.eurekaEnabled ? selectEurekaTrayIcon(this.eurekaHealth) : null
    const iconPath = eurekaIconPath ?? (isMac ? (nativeTheme.shouldUseDarkColors ? iconLight : iconDark) : icon)
    const tray = new Tray(iconPath)

    if (isWin) {
      tray.setImage(iconPath)
    } else if (isMac) {
      if (eurekaIconPath) {
        tray.setImage(nativeImage.createFromPath(iconPath))
      } else {
        const image = nativeImage.createFromPath(iconPath)
        const resizedImage = image.resize({ width: 16, height: 16 })
        resizedImage.setTemplateImage(true)
        tray.setImage(resizedImage)
      }
    } else if (isLinux) {
      const image = nativeImage.createFromPath(iconPath)
      const resizedImage = image.resize({ width: 16, height: 16 })
      tray.setImage(resizedImage)
    }

    this.tray = tray

    this.updateContextMenu()

    if (isLinux) {
      this.tray.setContextMenu(this.contextMenu)
    }

    this.tray.setToolTip(this.eurekaEnabled ? buildEurekaTrayTooltip(this.eurekaInstanceTag) : 'Eureka Agent')

    this.tray.on('right-click', () => {
      if (this.contextMenu) {
        this.tray?.popUpContextMenu(this.contextMenu)
      }
    })

    this.tray.on('click', () => {
      if (configManager.getEnableQuickAssistant() && configManager.getClickTrayToShowQuickAssistant()) {
        windowService.showMiniWindow()
      } else {
        windowService.showMainWindow()
      }
    })
  }

  private applyEurekaTrayIcon() {
    if (!this.tray || !this.eurekaEnabled) return
    const iconPath = selectEurekaTrayIcon(this.eurekaHealth)
    if (isWin) {
      this.tray.setImage(iconPath)
    } else {
      this.tray.setImage(nativeImage.createFromPath(iconPath).resize({ width: 16, height: 16 }))
    }
  }

  private eurekaMenuLocale(locale: (typeof locales)[keyof typeof locales]): EurekaTrayMenuLocale {
    const translation = locale.translation as unknown as {
      eureka?: { tray?: Partial<Record<'show_window' | 'hide_window' | 'expand' | 'quit', string>> }
      tray?: Partial<Record<'show_window' | 'quit', string>>
    }
    const tray = translation?.eureka?.tray ?? {}
    const legacy = translation?.tray ?? {}
    return {
      showWindow: tray.show_window ?? legacy.show_window ?? 'Show Window',
      hideWindow: tray.hide_window ?? legacy.quit ?? 'Hide to Tray',
      expand: tray.expand ?? tray.show_window ?? 'Expand',
      quit: tray.quit ?? legacy.quit ?? 'Quit Eureka'
    }
  }

  private buildEurekaContextMenuTemplate(
    locale: (typeof locales)[keyof typeof locales]
  ): MenuItemConstructorOptions[] {
    const items = buildEurekaTrayMenu({
      health: this.eurekaHealth,
      hidden: this.eurekaHidden,
      instanceTag: this.eurekaInstanceTag,
      locale: this.eurekaMenuLocale(locale)
    })

    return items.map((item) => {
      if (item.key === 'separator') {
        return { type: 'separator' }
      }
      if (item.key === 'show') {
        return { label: item.label, click: () => windowService.showMainWindow() }
      }
      if (item.key === 'toggle') {
        return {
          label: item.label,
          click: () => {
            void this.toggleEurekaHidden()
          }
        }
      }
      return {
        label: item.label,
        click: () => {
          void this.requestEurekaExit()
        }
      }
    })
  }

  private updateContextMenu() {
    const locale = locales[configManager.getLanguage()]

    if (this.eurekaEnabled) {
      this.contextMenu = Menu.buildFromTemplate(this.buildEurekaContextMenuTemplate(locale))
      if (isLinux && this.tray) {
        this.tray.setContextMenu(this.contextMenu)
      }
      return
    }

    const { tray: trayLocale, selection: selectionLocale } = locale.translation

    const quickAssistantEnabled = configManager.getEnableQuickAssistant()
    const selectionAssistantEnabled = configManager.getSelectionAssistantEnabled()

    const template = [
      {
        label: trayLocale.show_window,
        click: () => windowService.showMainWindow()
      },
      quickAssistantEnabled && {
        label: trayLocale.show_mini_window,
        click: () => windowService.showMiniWindow()
      },
      (isWin || isMac) && {
        label: selectionLocale.name + (selectionAssistantEnabled ? ' - On' : ' - Off'),
        click: () => {
          if (selectionService) {
            selectionService.toggleEnabled()
            this.updateContextMenu()
          }
        }
      },
      { type: 'separator' },
      {
        label: trayLocale.quit,
        click: () => this.quit()
      }
    ].filter(Boolean) as MenuItemConstructorOptions[]

    this.contextMenu = Menu.buildFromTemplate(template)
  }

  private updateTray() {
    // J8：eureka 模式强制常驻托盘；chatbox 模式保持 Cherry 原行为。
    const showTray = this.eurekaEnabled ? true : configManager.getTray()
    if (showTray) {
      this.createTray()
    } else {
      this.destroyTray()
    }
  }

  private destroyTray() {
    if (this.tray) {
      this.tray.destroy()
      this.tray = null
    }
  }

  private watchConfigChanges() {
    configManager.subscribe(ConfigKeys.Tray, () => this.updateTray())

    configManager.subscribe(ConfigKeys.Language, () => {
      this.updateContextMenu()
    })

    configManager.subscribe(ConfigKeys.EnableQuickAssistant, () => {
      this.updateContextMenu()
    })

    configManager.subscribe(ConfigKeys.SelectionAssistantEnabled, () => {
      this.updateContextMenu()
    })
  }

  private quit() {
    app.quit()
  }
}

/** 显式启用入口（C4 后续接线）：eureka 行为由此打开；未调用 = 原 Cherry 行为。 */
export function enableEurekaTray(options: EurekaTrayEnableOptions = {}): void {
  const instance = TrayService.getInstance()
  if (!instance) return
  instance.enableEurekaTray(options)
}
