/**
 * f48 W4.1（Gap2 / Gap3 收尾）· EurekaLifecycleBootstrap 通道 A 单测。
 *
 * Gap2（E3·C4）：bootstrap 把实际启动的控制端点注册为 TUI 注入源；shutdown 撤销。
 * Gap3（B1/B2）：`routeEurekaWindowClose` —— eureka 模式 X 关闭先弹统一确认，
 *   hide → hideAll（收敛窗口），quit → requestQuit，cancel → 无动作；绝不静默 hide。
 *
 * 承载判据：FC10（端点同源接线）/ FC3·FC4（close 确认 + hide→hideAll）。
 * 红先证：`EUREKA_F48_W41_RED=1` 时启用反事实（断言「close 不弹确认」→ 正确实现下必失败）。
 * 证据：`test_reports/gui-tray-lifecycle/fc6-8/w4_1/`、`.../fc10/w4_1/`。
 */
import { afterEach, describe, expect, it, vi } from 'vitest'

import type { CensusResult } from '../EurekaInstanceCensus'
import {
  createEurekaLifecycle,
  getEurekaControlEnvSource,
  routeEurekaWindowClose,
  setEurekaControlEnvSource,
  type EurekaLifecycleDeps
} from '../EurekaLifecycleBootstrap'

const RED = process.env.EUREKA_F48_W41_RED === '1'

function makeCensus(): CensusResult {
  return {
    aliveCount: 1,
    isolation: 'shared',
    ownership: { dev: 'owned', bridge: 'shared', hsg: 'shared', kernel: 'shared' },
    selfIsOnly: true,
    scope: 'single',
    hasUnverifiable: false,
    selfInAlive: true,
    candidateSetComplete: true,
    aliveTags: ['dev-x'],
    selfTag: 'dev-x',
    candidates: [{ tag: 'dev-x', shell: 'alive' }],
    warnings: []
  }
}

function makeDeps(over: Partial<EurekaLifecycleDeps> = {}) {
  const health = {
    start: vi.fn(),
    stop: vi.fn(),
    getState: vi.fn(() => 'gray' as const),
    onHealthChange: vi.fn(() => vi.fn())
  }
  const control = {
    start: vi.fn(async () => ({})),
    stop: vi.fn(async () => {}),
    getControlEnv: vi.fn(() => ({ baseUrl: 'http://127.0.0.1:61234', token: 'tok', instanceTag: 'dev-x' })),
    getState: vi.fn(() => ({ descriptorPath: 'C:/tmp/eureka-control/control-dev-x.json' }))
  }
  const deps: EurekaLifecycleDeps = {
    isEurekaMode: () => true,
    resolveHandles: () => ({}),
    selfPid: () => 4321,
    selfTag: 'dev-x',
    createHealthService: () => health as any,
    createControlEndpoint: () => control as any,
    census: () => makeCensus(),
    runner: vi.fn(async () => ({ ok: true, exitCode: 0 })),
    testHooksEnabled: () => false,
    ...over
  }
  return { deps, health, control }
}

afterEach(() => {
  setEurekaControlEnvSource(null)
})

describe('f48 W4.1 · Gap2：bootstrap 注册控制端点同源实例（TUI 注入源）', () => {
  it('bootstrap 把实际启动端点注册为 TUI 源；shutdown 撤销（默认注册表）', async () => {
    const { deps, control } = makeDeps()
    const lifecycle = createEurekaLifecycle(deps)

    await lifecycle.bootstrap()
    expect(getEurekaControlEnvSource()).toBe(control)

    await lifecycle.shutdown()
    expect(getEurekaControlEnvSource()).toBeNull()
  })

  it('注册回调可注入（spy 收到同一端点实例；shutdown 收到 null）', async () => {
    const { deps, control } = makeDeps()
    const registerControlSource = vi.fn()
    const lifecycle = createEurekaLifecycle({ ...deps, registerControlSource })

    await lifecycle.bootstrap()
    expect(registerControlSource).toHaveBeenCalledWith(control)

    await lifecycle.shutdown()
    expect(registerControlSource).toHaveBeenLastCalledWith(null)
  })

  it('端点异常启动不崩溃：记录 lastError，仍注册可提供 getControlEnv 的实例', async () => {
    const { deps, control } = makeDeps()
    control.start.mockRejectedValueOnce(new Error('bind failed'))
    const registerControlSource = vi.fn()
    const lifecycle = createEurekaLifecycle({ ...deps, registerControlSource })

    await lifecycle.bootstrap()
    expect(lifecycle.getState().error).toContain('bind failed')
    expect(registerControlSource).toHaveBeenCalledWith(control)
  })
})

describe('f48 W4.1 · Gap3：X 关闭 → 统一确认 → hide→hideAll / quit→requestQuit', () => {
  it('eureka 模式：先弹确认；选「隐藏」→ hideAll（不直接静默 hide）', async () => {
    const confirm = vi.fn(async () => 'hide' as const)
    const hideAll = vi.fn()
    const requestQuit = vi.fn()

    const routing = routeEurekaWindowClose({
      isEurekaMode: () => true,
      isQuitting: () => false,
      confirm,
      hideAll,
      requestQuit
    })
    expect(routing.intercepted).toBe(true)
    const choice = await routing.settled
    expect(choice).toBe('hide')
    expect(confirm).toHaveBeenCalledTimes(1)
    expect(hideAll).toHaveBeenCalledTimes(1)
    expect(requestQuit).not.toHaveBeenCalled()
  })

  it('选「彻底退出」→ requestQuit（不 hideAll）', async () => {
    const confirm = vi.fn(async () => 'quit' as const)
    const hideAll = vi.fn()
    const requestQuit = vi.fn()

    const routing = routeEurekaWindowClose({
      isEurekaMode: () => true,
      isQuitting: () => false,
      confirm,
      hideAll,
      requestQuit
    })
    expect(await routing.settled).toBe('quit')
    expect(confirm).toHaveBeenCalledTimes(1)
    expect(requestQuit).toHaveBeenCalledTimes(1)
    expect(hideAll).not.toHaveBeenCalled()
  })

  it('选「取消」→ 无隐藏、无退出', async () => {
    const confirm = vi.fn(async () => 'cancel' as const)
    const hideAll = vi.fn()
    const requestQuit = vi.fn()

    const routing = routeEurekaWindowClose({
      isEurekaMode: () => true,
      isQuitting: () => false,
      confirm,
      hideAll,
      requestQuit
    })
    expect(await routing.settled).toBe('cancel')
    expect(hideAll).not.toHaveBeenCalled()
    expect(requestQuit).not.toHaveBeenCalled()
  })

  it('非 eureka / 已退出中 → 不接管（intercepted=false，走既有路径）', () => {
    const off = routeEurekaWindowClose({
      isEurekaMode: () => false,
      isQuitting: () => false,
      confirm: vi.fn(async () => 'hide' as const),
      hideAll: vi.fn(),
      requestQuit: vi.fn()
    })
    expect(off.intercepted).toBe(false)
    expect(off.settled).toBeNull()

    const quitting = routeEurekaWindowClose({
      isEurekaMode: () => true,
      isQuitting: () => true,
      confirm: vi.fn(async () => 'hide' as const),
      hideAll: vi.fn(),
      requestQuit: vi.fn()
    })
    expect(quitting.intercepted).toBe(false)
  })
})

describe.skipIf(!RED)('f48 W4.1 · RED 反事实（必须失败）', () => {
  it('RED：X 关闭静默 hide、不弹确认（反事实）', async () => {
    const confirm = vi.fn(async () => 'hide' as const)
    const hideAll = vi.fn()
    const routing = routeEurekaWindowClose({
      isEurekaMode: () => true,
      isQuitting: () => false,
      confirm,
      hideAll,
      requestQuit: vi.fn()
    })
    await routing.settled
    // 反事实断言：关闭不应触发确认（正确实现必触发 → 本行必失败）
    expect(confirm).not.toHaveBeenCalled()
  })
})
