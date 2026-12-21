/**
 * EurekaWindowRegistry —— f48 W3 / B2（N4）通道 A 单测。
 *
 * 覆盖：
 * - FC4：hideAll 收起 main/mini/发现的 TUI 全部**可见**窗口；不可见者不被 hide。
 * - hideAll 幂等：连调两次终态一致、无异常、不重复 hide。
 * - FC4/FC5：showAll 恢复可见、hidden=false。
 * - register / unregister / describe 正确；destroyed 窗口安全跳过；发现源未登记窗口归类 tui。
 * - J5：hide/show 全程 **0** 次 process.kill / close / destroy（不杀进程）。
 *
 * 红先证（两跑制）：`EUREKA_B2_RED=1` 时运行反事实断言（期望 process.kill 被调用 → 必须失败）；
 * 默认跳过 RED，只留 GREEN。三值：B2 通道 A 单测；FC4/FC9 端到端 MDLT 属后续，仍 `未闭合`。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('electron', () => {
  const getAllWindows = vi.fn(() => [])
  const BrowserWindow: any = vi.fn()
  BrowserWindow.getAllWindows = getAllWindows
  return { __esModule: true, BrowserWindow, default: { BrowserWindow } }
})

import { EurekaWindowRegistry, type EurekaWindowLike } from '../EurekaWindowRegistry'

const RED = process.env.EUREKA_B2_RED === '1'

interface FakeWindow extends EurekaWindowLike {
  __state: { visible: boolean; destroyed: boolean }
  hide: ReturnType<typeof vi.fn>
  show: ReturnType<typeof vi.fn>
  close: ReturnType<typeof vi.fn>
  destroy: ReturnType<typeof vi.fn>
}

function makeWindow(id: number, options: { visible?: boolean; destroyed?: boolean } = {}): FakeWindow {
  const state = { visible: options.visible ?? true, destroyed: options.destroyed ?? false }
  const win = {
    id,
    getId: () => id,
    isDestroyed: () => state.destroyed,
    isVisible: () => state.visible,
    show: vi.fn(() => {
      state.visible = true
    }),
    hide: vi.fn(() => {
      state.visible = false
    }),
    close: vi.fn(),
    destroy: vi.fn(),
    __state: state
  }
  return win as unknown as FakeWindow
}

beforeEach(() => {
  vi.spyOn(process, 'kill').mockImplementation((() => true) as never)
})

afterEach(() => {
  vi.restoreAllMocks()
})

describe('FC4 hideAll：只收起可见窗口（含未登记的 TUI 发现源）', () => {
  it('隐藏 main / mini / 发现的 TUI 可见窗口；不可见者不触发 hide', () => {
    const main = makeWindow(1)
    const mini = makeWindow(2)
    const tuiVisible = makeWindow(3)
    const tuiAlreadyHidden = makeWindow(4, { visible: false })
    const registry = new EurekaWindowRegistry({ listAllWindows: () => [tuiVisible, tuiAlreadyHidden] })
    registry.register('main', main)
    registry.register('mini', mini)

    const hiddenCount = registry.hideAll()

    expect(hiddenCount).toBe(3)
    expect(main.hide).toHaveBeenCalledTimes(1)
    expect(mini.hide).toHaveBeenCalledTimes(1)
    expect(tuiVisible.hide).toHaveBeenCalledTimes(1)
    expect(tuiAlreadyHidden.hide).not.toHaveBeenCalled()
    expect(registry.isHidden()).toBe(true)
    expect(registry.describe().every((entry) => entry.isVisible === false)).toBe(true)
  })

  it('hideAll 幂等：连调两次终态一致、无异常、不重复 hide', () => {
    const main = makeWindow(1)
    const mini = makeWindow(2)
    const tuiVisible = makeWindow(3)
    const registry = new EurekaWindowRegistry({ listAllWindows: () => [tuiVisible] })
    registry.register('main', main)
    registry.register('mini', mini)

    const first = registry.hideAll()
    const snapshot = registry.describe()
    const second = registry.hideAll()

    expect(first).toBe(3)
    expect(second).toBe(0)
    expect(registry.describe()).toEqual(snapshot)
    expect(main.hide).toHaveBeenCalledTimes(1)
    expect(mini.hide).toHaveBeenCalledTimes(1)
    expect(tuiVisible.hide).toHaveBeenCalledTimes(1)
    expect(registry.isHidden()).toBe(true)
  })
})

describe('FC4/FC5 showAll：恢复可见、hidden=false', () => {
  it('隐藏后 showAll 恢复全部窗口可见', () => {
    const main = makeWindow(1)
    const mini = makeWindow(2)
    const tui = makeWindow(3)
    const registry = new EurekaWindowRegistry({ listAllWindows: () => [tui] })
    registry.register('main', main)
    registry.register('mini', mini)

    expect(registry.hideAll()).toBe(3)
    expect(registry.isHidden()).toBe(true)

    const shownCount = registry.showAll()

    expect(shownCount).toBe(3)
    expect(main.show).toHaveBeenCalledTimes(1)
    expect(mini.show).toHaveBeenCalledTimes(1)
    expect(tui.show).toHaveBeenCalledTimes(1)
    expect(registry.describe().every((entry) => entry.isVisible === true)).toBe(true)
    expect(registry.isHidden()).toBe(false)
  })

  it('showAll 幂等：全可见时再调返回 0 且不重复 show', () => {
    const main = makeWindow(1)
    const registry = new EurekaWindowRegistry({ listAllWindows: () => [] })
    registry.register('main', main)

    expect(registry.showAll()).toBe(0)
    expect(main.show).not.toHaveBeenCalled()
    expect(registry.isHidden()).toBe(false)
  })
})

describe('register / unregister / describe / destroyed 跳过', () => {
  it('登记与注销后 describe 正确', () => {
    const main = makeWindow(10)
    const registry = new EurekaWindowRegistry({ listAllWindows: () => [] })

    registry.register('main', main)
    expect(registry.describe()).toEqual([{ id: 10, kind: 'main', isVisible: true }])

    registry.unregister(main)
    expect(registry.describe()).toEqual([])
  })

  it('未登记但被发现的窗口归类为 tui', () => {
    const tui = makeWindow(11)
    const registry = new EurekaWindowRegistry({ listAllWindows: () => [tui] })

    expect(registry.describe()).toEqual([{ id: 11, kind: 'tui', isVisible: true }])
  })

  it('已登记窗口同时被列出时不重复，保留登记 kind', () => {
    const main = makeWindow(12)
    const registry = new EurekaWindowRegistry({ listAllWindows: () => [main] })
    registry.register('main', main)

    expect(registry.describe()).toEqual([{ id: 12, kind: 'main', isVisible: true }])
    expect(registry.hideAll()).toBe(1)
    expect(main.hide).toHaveBeenCalledTimes(1)
  })

  it('destroyed 窗口安全跳过（hide/show/describe 均不触达）', () => {
    const destroyed = makeWindow(13, { destroyed: true })
    const registry = new EurekaWindowRegistry({ listAllWindows: () => [destroyed] })
    registry.register('mini', destroyed)

    expect(registry.hideAll()).toBe(0)
    expect(registry.showAll()).toBe(0)
    expect(destroyed.hide).not.toHaveBeenCalled()
    expect(destroyed.show).not.toHaveBeenCalled()
    expect(registry.describe()).toEqual([])
  })
})

describe('J5 不杀进程：hide/show 全程 0 次 process.kill / close / destroy', () => {
  it('hideAll + showAll 不调用 process.kill、window.close、window.destroy', () => {
    const main = makeWindow(1)
    const tui = makeWindow(2)
    const registry = new EurekaWindowRegistry({ listAllWindows: () => [tui] })
    registry.register('main', main)

    registry.hideAll()
    registry.showAll()

    expect(process.kill).not.toHaveBeenCalled()
    expect(main.close).not.toHaveBeenCalled()
    expect(main.destroy).not.toHaveBeenCalled()
    expect(tui.close).not.toHaveBeenCalled()
    expect(tui.destroy).not.toHaveBeenCalled()
  })
})

// 红先证：反事实断言，RED 运行时必须失败（默认跳过，只留 GREEN）。
describe.skipIf(!RED)('RED 反事实（必须失败）', () => {
  it('RED：hideAll/showAll 应调用 process.kill（反事实）', () => {
    const main = makeWindow(1)
    const tui = makeWindow(2)
    const registry = new EurekaWindowRegistry({ listAllWindows: () => [tui] })
    registry.register('main', main)

    registry.hideAll()
    registry.showAll()

    expect(process.kill).toHaveBeenCalled()
  })
})
