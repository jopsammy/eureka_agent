/**
 * EurekaWindowRegistry showAll 收窄 —— f48 W4 / D1（N4 showAll）通道 A 单测。
 *
 * 覆盖：
 * - W3 报的语义张力修复：showAll **只恢复本 registry 的 hideAll 实际记录隐藏过的窗口**，
 *   不恢复「非本 registry hideAll 隐藏的窗口」（hideAll 之前就不可见 / 从未被本 registry 隐藏）。
 * - hideAll 仍收起全部可见窗口（含发现的 TUI），幂等，绝不 close / destroy / kill。
 * - showAll 后 hidden=false；进程不变（process.kill 0 次、无 close/destroy）。
 *
 * 红先证（两跑制，环境变量门控 `EUREKA_D1_RED=1`，默认只跑 GREEN）：
 *   ①「showAll 应恢复一个非本 registry 隐藏的窗口」→ 必须失败；
 *   ②「showAll 应调用 process.kill（进程变化）」→ 必须失败。
 *
 * 三值：D1 通道 A 单测；FC4/FC5 端到端 MDLT 属后续波，保持 `未闭合`。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('electron', () => {
  const getAllWindows = vi.fn(() => [])
  const BrowserWindow: any = vi.fn()
  BrowserWindow.getAllWindows = getAllWindows
  return { __esModule: true, BrowserWindow, default: { BrowserWindow } }
})

import { EurekaWindowRegistry, type EurekaWindowLike } from '../EurekaWindowRegistry'

const RED = process.env.EUREKA_D1_RED === '1'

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

describe('hideAll 只记录实际 hide 的窗口；showAll 只 show 记录集', () => {
  it('hideAll 收起 main/mini/发现的 TUI 可见窗口；showAll 只恢复这些被记录窗口', () => {
    const main = makeWindow(1)
    const mini = makeWindow(2)
    const tuiVisible = makeWindow(3)
    const tuiAlreadyHidden = makeWindow(4, { visible: false })
    const registry = new EurekaWindowRegistry({ listAllWindows: () => [tuiVisible, tuiAlreadyHidden] })
    registry.register('main', main)
    registry.register('mini', mini)

    expect(registry.hideAll()).toBe(3)
    expect(tuiAlreadyHidden.hide).not.toHaveBeenCalled()

    const shownCount = registry.showAll()

    // 仅 main / mini / tuiVisible（hideAll 实际记录隐藏者）被恢复
    expect(shownCount).toBe(3)
    expect(main.show).toHaveBeenCalledTimes(1)
    expect(mini.show).toHaveBeenCalledTimes(1)
    expect(tuiVisible.show).toHaveBeenCalledTimes(1)
    // hideAll 之前就不可见的 TUI 不属于本 registry 的隐藏记录 → 不恢复
    expect(tuiAlreadyHidden.show).not.toHaveBeenCalled()
    expect(tuiAlreadyHidden.__state.visible).toBe(false)
    expect(registry.isHidden()).toBe(false)
  })

  it('showAll 幂等：恢复后再次调用返回 0、不重复 show', () => {
    const main = makeWindow(1)
    const registry = new EurekaWindowRegistry({ listAllWindows: () => [] })
    registry.register('main', main)

    expect(registry.hideAll()).toBe(1)
    expect(registry.showAll()).toBe(1)
    expect(main.show).toHaveBeenCalledTimes(1)
    expect(registry.showAll()).toBe(0)
    expect(main.show).toHaveBeenCalledTimes(1)
  })
})

describe('核心收窄：非本 registry 隐藏的窗口 showAll 后仍不可见、show 未被调用', () => {
  it('hideAll 之前已不可见（pre-hidden）的窗口不被恢复', () => {
    const main = makeWindow(1) // visible → 会被 hideAll 记录
    const preHidden = makeWindow(2, { visible: false }) // hideAll 之前已不可见
    const registry = new EurekaWindowRegistry({ listAllWindows: () => [main, preHidden] })
    registry.register('main', main)
    registry.register('mini', preHidden)

    expect(registry.hideAll()).toBe(1) // 仅 main 被实际 hide

    expect(registry.showAll()).toBe(1) // 仅恢复 main
    expect(main.show).toHaveBeenCalledTimes(1)
    expect(preHidden.show).not.toHaveBeenCalled()
    expect(preHidden.__state.visible).toBe(false)
  })

  it('从未被本 registry 隐藏的窗口（hideAll 后才出现的隐藏窗口）不被恢复', () => {
    const main = makeWindow(1)
    const all: FakeWindow[] = [main]
    const registry = new EurekaWindowRegistry({ listAllWindows: () => all })
    registry.register('main', main)

    expect(registry.hideAll()).toBe(1) // 仅 main 被记录

    // hideAll 之后才出现、且自身不可见的窗口：从未被本 registry 隐藏
    const lateHidden = makeWindow(9, { visible: false })
    all.push(lateHidden)

    expect(registry.showAll()).toBe(1) // 只恢复 main
    expect(main.show).toHaveBeenCalledTimes(1)
    expect(lateHidden.show).not.toHaveBeenCalled()
    expect(lateHidden.__state.visible).toBe(false)
  })
})

describe('hidden=false 且进程不变（process.kill / close / destroy 均 0 次）', () => {
  it('hideAll + showAll 不杀进程、不 close/destroy 窗口，hidden 复位为 false', () => {
    const main = makeWindow(1)
    const tui = makeWindow(2)
    const registry = new EurekaWindowRegistry({ listAllWindows: () => [tui] })
    registry.register('main', main)

    registry.hideAll()
    expect(registry.isHidden()).toBe(true)
    registry.showAll()

    expect(registry.isHidden()).toBe(false)
    expect(process.kill).not.toHaveBeenCalled()
    expect(main.close).not.toHaveBeenCalled()
    expect(main.destroy).not.toHaveBeenCalled()
    expect(tui.close).not.toHaveBeenCalled()
    expect(tui.destroy).not.toHaveBeenCalled()
  })
})

// 红先证：反事实断言，RED 运行时必须失败（默认跳过，只留 GREEN）。
describe.skipIf(!RED)('RED 反事实（必须失败）', () => {
  it('RED①：showAll 应恢复一个非本 registry 隐藏的窗口（反事实）', () => {
    const preHidden = makeWindow(2, { visible: false })
    const registry = new EurekaWindowRegistry({ listAllWindows: () => [preHidden] })
    registry.register('main', preHidden)

    registry.hideAll() // preHidden 不可见 → 不被记录
    registry.showAll()

    // 期望非本 registry 隐藏窗口也被恢复 —— 收窄实现下必然失败
    expect(preHidden.show).toHaveBeenCalled()
  })

  it('RED②：showAll 应调用 process.kill（进程变化，反事实）', () => {
    const main = makeWindow(1)
    const registry = new EurekaWindowRegistry({ listAllWindows: () => [] })
    registry.register('main', main)

    registry.hideAll()
    registry.showAll()

    // 期望发生进程变化 —— 纯可见性实现下必然失败
    expect(process.kill).toHaveBeenCalled()
  })
})
