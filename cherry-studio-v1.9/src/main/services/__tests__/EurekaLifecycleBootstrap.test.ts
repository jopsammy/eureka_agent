/**
 * f48 W4 / C4 · EurekaLifecycleBootstrap 通道 A 单测。
 *
 * 覆盖 bootstrap 幂等（health/control/tray 各启一次）、requestExit 调用
 * buildExitPlan + executeExitPlan（scope/精确 PID/无按名 kill）、重入防抖、shutdown 幂等、
 * eureka 模式=off 不启动、handleBeforeQuit 触发编排、test-hook 门控（非 test env 不注册）。
 *
 * 红先证：EUREKA_C4_RED=1 时运行反事实断言（期望失败）：requestExit 未调用 buildExitPlan。
 * 三值：C4 `未闭合`（FC6/7/8 端到端 MDLT/live 属后续；本波只注入记录 runner，绝不真杀）。
 */
import { describe, expect, it, vi } from 'vitest'

import type { CensusResult } from '../EurekaInstanceCensus'
import {
  buildExitPlan,
  executeExitPlan,
  findNameKillViolation,
  type ExitTarget,
  type TargetRunResult
} from '../EurekaExitOrchestrator'
import { createEurekaLifecycle, type EurekaLifecycleDeps } from '../EurekaLifecycleBootstrap'

const RED = process.env.EUREKA_C4_RED === '1'
const SELF_PID = 4321
const SELF_TAG = 'dev-c4'

function makeCensus(over: Partial<CensusResult> = {}): CensusResult {
  return {
    aliveCount: 1,
    isolation: 'shared',
    ownership: { dev: 'owned', bridge: 'shared', hsg: 'shared', kernel: 'shared' },
    selfIsOnly: true,
    scope: 'single',
    hasUnverifiable: false,
    selfInAlive: true,
    candidateSetComplete: true,
    aliveTags: [SELF_TAG],
    selfTag: SELF_TAG,
    candidates: [{ tag: SELF_TAG, shell: 'alive' }],
    warnings: [],
    ...over
  }
}

function makeDeps(over: Partial<EurekaLifecycleDeps> = {}) {
  const health = {
    start: vi.fn(),
    stop: vi.fn(),
    getState: vi.fn(() => 'gray' as const),
    getSnapshot: vi.fn(() => ({ state: 'gray' })),
    onHealthChange: vi.fn(() => vi.fn())
  }
  const control = {
    start: vi.fn(async () => ({})),
    stop: vi.fn(async () => {}),
    getState: vi.fn(() => ({ state: 'started' }))
  }
  const tray = {
    enableEurekaTray: vi.fn(),
    getEurekaState: vi.fn(() => ({ enabled: true, health: 'gray', hidden: false })),
    setEurekaHidden: vi.fn()
  }
  const registry = {
    hideAll: vi.fn(() => 2),
    showAll: vi.fn(() => 2),
    isHidden: vi.fn(() => false),
    describe: vi.fn(() => [{ id: 1, kind: 'main', isVisible: true }])
  }
  const ran: ExitTarget[] = []
  const runner = vi.fn(async (target: ExitTarget): Promise<TargetRunResult> => {
    ran.push(target)
    return { ok: true, exitCode: 0 }
  })
  const handlers = new Map<string, (...args: any[]) => unknown>()
  const ipc = {
    handle: vi.fn((channel: string, listener: (...args: any[]) => unknown) => {
      handlers.set(channel, listener)
    }),
    removeHandler: vi.fn(),
    broadcast: vi.fn()
  }
  const buildSpy = vi.fn(buildExitPlan)
  const execSpy = vi.fn(executeExitPlan)
  const deps: EurekaLifecycleDeps = {
    isEurekaMode: () => true,
    resolveHandles: () => ({}),
    selfPid: () => SELF_PID,
    selfTag: SELF_TAG,
    createHealthService: () => health as any,
    createControlEndpoint: () => control as any,
    tray: tray as any,
    registry: registry as any,
    census: () => makeCensus(),
    runner,
    buildExitPlan: buildSpy as any,
    executeExitPlan: execSpy as any,
    ipc: ipc as any,
    testHooksEnabled: () => true,
    closeWindow: vi.fn(),
    requestTrayExit: vi.fn(async () => ({ ok: true })),
    ...over
  }
  return { deps, health, control, tray, registry, runner, ran, ipc, handlers, buildSpy, execSpy }
}

describe('C4 bootstrap 幂等与装配', () => {
  it('bootstrap 两次只启动一次 health/control/tray，并注册生产 IPC', async () => {
    const { deps, health, control, tray, handlers } = makeDeps()
    const lifecycle = createEurekaLifecycle(deps)

    await lifecycle.bootstrap()
    await lifecycle.bootstrap()

    expect(health.start).toHaveBeenCalledTimes(1)
    expect(control.start).toHaveBeenCalledTimes(1)
    expect(tray.enableEurekaTray).toHaveBeenCalledTimes(1)
    expect(handlers.has('eureka:tray:get-health')).toBe(true)
    expect(handlers.has('eureka:tray:hide-all')).toBe(true)
    expect(handlers.has('eureka:tray:show-all')).toBe(true)
    expect(lifecycle.getState().bootstrapped).toBe(true)
  })

  it('eureka 模式=off 时不启动 health/control/tray', async () => {
    const { deps, health, control, tray } = makeDeps({ isEurekaMode: () => false })
    const lifecycle = createEurekaLifecycle(deps)

    await lifecycle.bootstrap()

    expect(health.start).not.toHaveBeenCalled()
    expect(control.start).not.toHaveBeenCalled()
    expect(tray.enableEurekaTray).not.toHaveBeenCalled()
    expect(lifecycle.getState().bootstrapped).toBe(false)
  })
})

describe('C4 requestExit 编排接线', () => {
  it('requestExit 调用 buildExitPlan + executeExitPlan，scope/精确 PID 正确、无按名 kill', async () => {
    const { deps, runner, ran, buildSpy, execSpy } = makeDeps()
    const lifecycle = createEurekaLifecycle(deps)

    const result = await lifecycle.requestExit('unit')

    expect(buildSpy).toHaveBeenCalledTimes(1)
    expect(execSpy).toHaveBeenCalledTimes(1)
    expect(result?.ok).toBe(true)
    expect(runner).toHaveBeenCalled()
    const instance = ran.find((target) => target.kind === 'instance')
    expect(instance).toBeDefined()
    expect(instance!.args).toContain('--stop')
    expect(instance!.args).toContain('--exclude-pid')
    expect(instance!.args).toContain(String(SELF_PID))
    for (const target of ran) {
      expect(findNameKillViolation(target)).toBeNull()
    }
  })

  it('requestExit 防重入：并发两次只编排一次', async () => {
    const { deps, buildSpy } = makeDeps()
    const lifecycle = createEurekaLifecycle(deps)

    await Promise.all([lifecycle.requestExit('first'), lifecycle.requestExit('second')])

    expect(buildSpy).toHaveBeenCalledTimes(1)
  })

  it('handleBeforeQuit 触发退出编排', async () => {
    const { deps, buildSpy, execSpy } = makeDeps()
    const lifecycle = createEurekaLifecycle(deps)

    await lifecycle.handleBeforeQuit('before-quit')

    expect(buildSpy).toHaveBeenCalledTimes(1)
    expect(execSpy).toHaveBeenCalledTimes(1)
  })
})

describe('C4 shutdown 幂等', () => {
  it('shutdown 两次只停止 health/control 各一次', async () => {
    const { deps, health, control } = makeDeps()
    const lifecycle = createEurekaLifecycle(deps)
    await lifecycle.bootstrap()

    await lifecycle.shutdown()
    await lifecycle.shutdown()

    expect(health.stop).toHaveBeenCalledTimes(1)
    expect(control.stop).toHaveBeenCalledTimes(1)
  })
})

describe('C4 test-hook 门控', () => {
  it('非 test env：只注册生产 handler，测试自省 handler 不可达', async () => {
    const { deps, handlers } = makeDeps({ testHooksEnabled: () => false })
    const lifecycle = createEurekaLifecycle(deps)

    await lifecycle.bootstrap()

    expect(handlers.has('eureka:tray:get-health')).toBe(true)
    expect(handlers.has('eureka.test.requestClose')).toBe(false)
    expect(handlers.has('eureka.tray.invoke')).toBe(false)
    expect(handlers.has('eureka.exit.request')).toBe(false)
    expect(handlers.has('eureka.test.describe')).toBe(false)
  })

  it('test env：注册全部测试自省 handler', async () => {
    const { deps, handlers } = makeDeps({ testHooksEnabled: () => true })
    const lifecycle = createEurekaLifecycle(deps)

    await lifecycle.bootstrap()

    expect(handlers.has('eureka.test.requestClose')).toBe(true)
    expect(handlers.has('eureka.tray.invoke')).toBe(true)
    expect(handlers.has('eureka.exit.request')).toBe(true)
    expect(handlers.has('eureka.tray.describe')).toBe(true)
    expect(handlers.has('eureka.window.describe')).toBe(true)
    expect(handlers.has('eureka.test.describe')).toBe(true)
  })
})

describe.skipIf(!RED)('RED 反事实（必须失败）', () => {
  it('RED：requestExit 未调用 buildExitPlan（反事实）', async () => {
    const { deps, buildSpy } = makeDeps()
    const lifecycle = createEurekaLifecycle(deps)

    await lifecycle.requestExit('red')

    expect(buildSpy).not.toHaveBeenCalled()
  })
})
