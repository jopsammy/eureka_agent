import * as electron from 'electron'

/**
 * Eureka 窗口登记表（f48 W3 / B2 / N4）。
 *
 * 职责：登记 main / mini / TUI 窗口，提供 hideAll / showAll 与 hidden 状态。
 * 硬约束（J5）：hide 只收起可见窗口，**绝不** close / destroy / kill / 启停任何进程；
 * hideAll / showAll 是纯窗口可见性操作。
 *
 * showAll 收窄（f48 W4 / D1）：只恢复**本 registry 的 hideAll 实际记录隐藏过的窗口**
 * （`hiddenByRegistry`），不得恢复「非本 registry hideAll 隐藏的窗口」（例如 hideAll 之前
 * 就不可见、或从未被本 registry 收起的窗口）。
 *
 * TUI 覆盖：默认发现源 = `BrowserWindow.getAllWindows()`；未显式登记的窗口被视为
 * kind `'tui'`（E3 会把 TUI 窗口显式登记，未登记前由发现源兜住）。测试可注入
 * `listAllWindows` 假窗口列表，不真实开窗。
 */

export type EurekaWindowKind = 'main' | 'mini' | 'tui'

export interface EurekaWindowLike {
  getId?(): number
  id?: number
  isDestroyed(): boolean
  isVisible(): boolean
  show(): void
  hide(): void
  on?(event: string, cb: () => void): void
}

export interface EurekaWindowRegistryDeps {
  /** 未显式登记窗口的发现源；默认 `BrowserWindow.getAllWindows()`。 */
  listAllWindows?: () => EurekaWindowLike[]
}

export interface EurekaWindowDescription {
  id: number
  kind: EurekaWindowKind | 'unknown'
  isVisible: boolean
}

/** 发现源中未登记窗口的归类（用于覆盖 TUI 窗口）。 */
const UNREGISTERED_WINDOW_KIND: EurekaWindowKind = 'tui'

function readWindowId(window: EurekaWindowLike): number {
  try {
    if (typeof window.getId === 'function') {
      return window.getId()
    }
    if (typeof window.id === 'number') {
      return window.id
    }
  } catch {
    // 读取失败按 unknown 处理
  }
  return -1
}

function readDestroyed(window: EurekaWindowLike): boolean {
  try {
    return typeof window.isDestroyed === 'function' ? window.isDestroyed() : false
  } catch {
    return true
  }
}

function readVisible(window: EurekaWindowLike): boolean {
  try {
    return typeof window.isVisible === 'function' ? window.isVisible() : false
  } catch {
    return false
  }
}

type ElectronBrowserWindowLike = {
  getAllWindows?: () => EurekaWindowLike[]
}

export class EurekaWindowRegistry {
  private readonly registered = new Map<EurekaWindowLike, EurekaWindowKind>()
  private hidden = false
  /** hideAll 本次实际执行过 hide() 的窗口；showAll 只恢复该集合。 */
  private readonly hiddenByRegistry = new Set<EurekaWindowLike>()
  private readonly discoverWindows: () => EurekaWindowLike[]

  constructor(deps: EurekaWindowRegistryDeps = {}) {
    this.discoverWindows =
      deps.listAllWindows ??
      (() => {
        try {
          const browserWindow = (electron as unknown as { BrowserWindow?: ElectronBrowserWindowLike }).BrowserWindow
          if (browserWindow && typeof browserWindow.getAllWindows === 'function') {
            return browserWindow.getAllWindows()
          }
        } catch {
          // electron 不可用（headless 测试）时发现源为空
        }
        return []
      })
  }

  register(kind: EurekaWindowKind, window: EurekaWindowLike): void {
    if (!window) return
    this.registered.set(window, kind)
  }

  unregister(window: EurekaWindowLike): void {
    this.registered.delete(window)
    this.hiddenByRegistry.delete(window)
  }

  clear(): void {
    this.registered.clear()
    this.hiddenByRegistry.clear()
    this.hidden = false
  }

  /**
   * 隐藏全部已登记 + 发现的可见窗口；不可见窗口不重复 hide。
   * 返回本次实际隐藏数；绝不 close / destroy / kill。幂等：重复调用终态一致、无异常。
   * 仅把「本次实际执行了 hide() 的窗口」记入 hiddenByRegistry，供 showAll 精确恢复。
   */
  hideAll(): number {
    this.hidden = true
    let hiddenCount = 0
    for (const window of this.collectActiveWindows()) {
      if (readDestroyed(window) || !readVisible(window)) continue
      try {
        window.hide()
        this.hiddenByRegistry.add(window)
        hiddenCount += 1
      } catch {
        // 单窗异常不阻断其余窗口隐藏
      }
    }
    return hiddenCount
  }

  /**
   * 只恢复本 registry 的 hideAll 实际隐藏过的窗口（hiddenByRegistry）；
   * 跳过已销毁 / 已可见者；hidden=false；show 后清空集合；返回本次实际 show 数。
   * **不**恢复非本 registry 隐藏的窗口（在 hideAll 之前就不可见 / 从未被本 registry 隐藏）。
   */
  showAll(): number {
    this.hidden = false
    let shownCount = 0
    for (const window of this.hiddenByRegistry) {
      if (readDestroyed(window) || readVisible(window)) continue
      try {
        window.show()
        shownCount += 1
      } catch {
        // 单窗异常不阻断其余窗口恢复
      }
    }
    this.hiddenByRegistry.clear()
    return shownCount
  }

  isHidden(): boolean {
    return this.hidden
  }

  /** 供 FC4/FC5 与测试自省：每窗口 {id,kind,isVisible}（跳过已销毁窗口）。 */
  describe(): EurekaWindowDescription[] {
    return this.collectActiveEntries().map(([window, kind]) => ({
      id: readWindowId(window),
      kind,
      isVisible: readVisible(window)
    }))
  }

  private collectActiveEntries(): Array<[EurekaWindowLike, EurekaWindowKind | 'unknown']> {
    const entries = new Map<EurekaWindowLike, EurekaWindowKind | 'unknown'>()

    for (const [window, kind] of this.registered) {
      if (!readDestroyed(window)) entries.set(window, kind)
    }

    let discovered: EurekaWindowLike[] = []
    try {
      discovered = this.discoverWindows() ?? []
    } catch {
      discovered = []
    }

    for (const window of discovered) {
      if (!window || entries.has(window) || readDestroyed(window)) continue
      entries.set(window, UNREGISTERED_WINDOW_KIND)
    }

    return Array.from(entries.entries())
  }

  private collectActiveWindows(): EurekaWindowLike[] {
    return this.collectActiveEntries().map(([window]) => window)
  }
}

export const eurekaWindowRegistry = new EurekaWindowRegistry()
