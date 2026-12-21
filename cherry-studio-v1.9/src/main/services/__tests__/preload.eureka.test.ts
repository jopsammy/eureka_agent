/**
 * f48 W4 / C4 · preload `window.eureka` 暴露面单测。
 *
 * 覆盖：EUREKA_TEST_HOOKS=1 时核心 + test.* 均暴露；非 test env 时核心存在而 test 不存在
 * （FC13 生产不可达）；onHealthChange 订阅 health-changed 并返回退订。
 * 红先证：EUREKA_C4_RED=1 时反事实断言「非 test env 仍暴露 test」必须失败。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const h = vi.hoisted(() => ({
  exposed: {} as Record<string, any>,
  invoke: vi.fn(),
  on: vi.fn(),
  off: vi.fn(),
  removeListener: vi.fn(),
  send: vi.fn()
}))

vi.mock('@electron-toolkit/preload', () => ({ electronAPI: {} }))

vi.mock('electron', () => {
  const contextBridge = {
    exposeInMainWorld: (key: string, value: any) => {
      h.exposed[key] = value
    }
  }
  const ipcRenderer = {
    invoke: h.invoke,
    on: h.on,
    off: h.off,
    removeListener: h.removeListener,
    send: h.send
  }
  return {
    __esModule: true,
    contextBridge,
    ipcRenderer,
    shell: { openExternal: vi.fn() },
    webUtils: { getPathForFile: vi.fn() },
    default: { contextBridge, ipcRenderer }
  }
})

const RED = process.env.EUREKA_C4_RED === '1'

async function loadPreload(testHooks: boolean): Promise<Record<string, any>> {
  vi.resetModules()
  h.exposed = {}
  h.invoke.mockClear()
  h.on.mockClear()
  h.removeListener.mockClear()
  ;(process as any).contextIsolated = true
  if (testHooks) process.env.EUREKA_TEST_HOOKS = '1'
  else delete process.env.EUREKA_TEST_HOOKS
  await import('../../../preload/index')
  return h.exposed
}

beforeEach(() => {
  delete process.env.EUREKA_TEST_HOOKS
})

afterEach(() => {
  delete process.env.EUREKA_TEST_HOOKS
  delete (process as any).contextIsolated
})

describe('preload window.eureka 暴露面', () => {
  it('test env：核心 + test.* 均暴露', async () => {
    const exposed = await loadPreload(true)
    const eureka = exposed.eureka
    expect(eureka).toBeTruthy()
    expect(typeof eureka.getHealth).toBe('function')
    expect(typeof eureka.onHealthChange).toBe('function')
    expect(typeof eureka.hideAll).toBe('function')
    expect(typeof eureka.showAll).toBe('function')
    expect(eureka.test).toBeTruthy()
    expect(typeof eureka.test.requestClose).toBe('function')
    expect(typeof eureka.test.tray.invoke).toBe('function')
    expect(typeof eureka.test.tray.describe).toBe('function')
    expect(typeof eureka.test.exit.request).toBe('function')
    expect(typeof eureka.test.window.describe).toBe('function')
    expect(typeof eureka.test.describe).toBe('function')
  })

  it('非 test env：核心存在且 test 不存在', async () => {
    const exposed = await loadPreload(false)
    expect(exposed.eureka).toBeTruthy()
    expect(typeof exposed.eureka.getHealth).toBe('function')
    expect(exposed.eureka.test).toBeUndefined()
  })

  it('onHealthChange 订阅 health-changed 并返回退订函数', async () => {
    const exposed = await loadPreload(false)
    const callback = vi.fn()
    const unsubscribe = exposed.eureka.onHealthChange(callback)

    expect(h.on).toHaveBeenCalledWith('eureka:tray:health-changed', expect.any(Function))
    const listener = h.on.mock.calls[h.on.mock.calls.length - 1][1]
    listener({}, { state: 'orange' })
    expect(callback).toHaveBeenCalledWith({ state: 'orange' })

    unsubscribe()
    expect(h.removeListener).toHaveBeenCalledWith('eureka:tray:health-changed', listener)
  })
})

describe('1.0.0-k · preload eurekaOnTierChanged 订阅读面', () => {
  it('订阅 eureka:tier-changed 并返回幂等安全退订函数', async () => {
    const exposed = await loadPreload(false)
    const callback = vi.fn()
    const unsubscribe = exposed.api.eurekaOnTierChanged(callback)
    expect(typeof unsubscribe).toBe('function')

    expect(h.on).toHaveBeenCalledWith('eureka:tier-changed', expect.any(Function))
    const listener = h.on.mock.calls[h.on.mock.calls.length - 1][1]
    listener({}, { tier: 'command', isSource: false })
    expect(callback).toHaveBeenCalledWith({ tier: 'command', isSource: false })

    unsubscribe()
    expect(h.removeListener).toHaveBeenCalledTimes(1)
    expect(h.removeListener).toHaveBeenCalledWith('eureka:tier-changed', listener)
    // 退订后迟到事件不再回调
    listener({}, { tier: 'madness', isSource: false })
    expect(callback).toHaveBeenCalledTimes(1)
    // 重复退订幂等（不再次 removeListener）
    unsubscribe()
    expect(h.removeListener).toHaveBeenCalledTimes(1)
  })
})

describe.skipIf(!RED)('RED 反事实（必须失败）', () => {
  it('RED：非 test env 仍暴露 window.eureka.test（反事实）', async () => {
    const exposed = await loadPreload(false)
    expect(exposed.eureka.test).toBeDefined()
  })
})
