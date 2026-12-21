/**
 * f48 W5 修复波 · EurekaLifecycleBootstrap 通道 A 单测（主进程 project / 夹具驱动）。
 *
 * 覆盖审计确认缺陷的修复：
 * - L1：`deriveExitSurfaces` 从 census + runtime 派生非空 surfaces；生产装配 `resolveSurfaces`
 *   使 requestExit 产出含共享核/桥/guardian 停止目标的 plan；opencode 4096 无 disposeOwned → BLOCKED；
 *   guard-path/pidfile 缺失 → stopUnavailable → BLOCKED（不杀、不按名兜底）；multi/H1 fail-safe 不杀共享面。
 * - L2：托盘 onConfirmedQuit / 控制端点 onSystemQuit 确认彻底退出后 → requestAppQuit 被调（与 X 同构）。
 * - L3：`createBlockingBeforeQuitHandler` → preventDefault + await handleBeforeQuit 完成后再 requestAppQuit；
 *   重入守卫；chatbox 不拦截。
 *
 * 红先证：`EUREKA_W5_RED=1` 时运行反事实断言（必须 AssertionError）。
 * 本波**绝不真杀**：runner 一律记录型；本文件不 import 重副作用 index.ts。
 */
import { describe, expect, it, vi } from 'vitest'

import type { CensusResult } from '../EurekaInstanceCensus'
import {
  EXIT_ENTRY,
  buildExitPlan,
  type ExitTarget,
  type TargetRunResult
} from '../EurekaExitOrchestrator'
import {
  createBlockingBeforeQuitHandler,
  createEurekaLifecycle,
  deriveExitSurfaces,
  type EurekaLifecycleDeps
} from '../EurekaLifecycleBootstrap'

const RED = process.env.EUREKA_W5_RED === '1'
const SELF_PID = 7788
const SELF_TAG = 'dev-w5'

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

const runtimeBoth = {
  kernelBaseUrl: 'http://127.0.0.1:23336',
  bridgeBaseUrl: 'http://127.0.0.1:8770'
}

function sharedKinds(plan: { targets: ExitTarget[] }): string[] {
  return plan.targets.filter((t) => t.shared).map((t) => t.kind)
}

// ---------------------------------------------------------------------------
// L1：deriveExitSurfaces（纯函数）单测
// ---------------------------------------------------------------------------
describe('L1 · deriveExitSurfaces 派生（实际使用口径 + 精确定位）', () => {
  it('single+shared 且三后端实际使用 + 定位齐备 → kernel(prokaryon)/bridge/guardian 均入停止集', () => {
    const { surfaces } = deriveExitSurfaces({
      census: makeCensus(),
      runtime: runtimeBoth,
      kernelGuardPath: 'K',
      bridgeGuardPath: 'B',
      guardianPidfile: 'P'
    })
    expect(surfaces.kernel?.used).toBe(true)
    expect(surfaces.kernel?.backend).toBe('prokaryon')
    expect(surfaces.bridge?.used).toBe(true)
    expect(surfaces.guardian?.used).toBe(true)

    const plan = buildExitPlan({ census: makeCensus(), selfPid: SELF_PID, surfaces })
    expect(sharedKinds(plan).sort()).toEqual(['shared-bridge', 'shared-guardian', 'shared-kernel'])
    expect(plan.killShared).toBe(true)
    const bridge = plan.targets.find((t) => t.kind === 'shared-bridge')!
    expect(bridge.args).toEqual(['--stop', '--guard-path', 'B'])
    const guardian = plan.targets.find((t) => t.kind === 'shared-guardian')!
    expect(guardian.args).toEqual(['--stop', '--pidfile', 'P'])
  })

  it('未实际使用（无 runtime handles 且 ownership=shared）→ 不入停止集', () => {
    const { surfaces } = deriveExitSurfaces({
      census: makeCensus(),
      runtime: {},
      bridgeGuardPath: 'B',
      guardianPidfile: 'P'
    })
    expect(surfaces.kernel).toBeUndefined()
    expect(surfaces.bridge).toBeUndefined()
    expect(surfaces.guardian).toBeUndefined()
    const plan = buildExitPlan({ census: makeCensus(), selfPid: SELF_PID, surfaces })
    expect(sharedKinds(plan)).toEqual([])
  })

  it('opencode 4096 使用且无 disposeOwned → 4096 BLOCKED（不静默、不按名兜底）', () => {
    const { surfaces } = deriveExitSurfaces({
      census: makeCensus(),
      runtime: { kernelBaseUrl: 'http://127.0.0.1:4096', bridgeBaseUrl: 'http://127.0.0.1:8770' },
      opencodeDisposeOwnedAvailable: false,
      bridgeGuardPath: 'B',
      guardianPidfile: 'P'
    })
    expect(surfaces.kernel?.backend).toBe('opencode')
    const plan = buildExitPlan({ census: makeCensus(), selfPid: SELF_PID, surfaces })
    expect(plan.blockedReasons.some((r) => r.includes('4096') && r.includes('BLOCKED'))).toBe(true)
    expect(sharedKinds(plan)).not.toContain('shared-kernel')
    expect(plan.targets.some((t) => t.entry === EXIT_ENTRY.disposeOwned)).toBe(false)
  })

  it('opencode 4096 且 disposeOwned 可用 → opencode-dispose-owned 入停止集', () => {
    const { surfaces } = deriveExitSurfaces({
      census: makeCensus(),
      runtime: { kernelBaseUrl: 'http://127.0.0.1:4096' },
      opencodeDisposeOwnedAvailable: true
    })
    const plan = buildExitPlan({ census: makeCensus(), selfPid: SELF_PID, surfaces })
    const kernel = plan.targets.find((t) => t.kind === 'shared-kernel')
    expect(kernel).toBeDefined()
    expect(kernel!.entry).toBe(EXIT_ENTRY.disposeOwned)
  })

  it('bridge guard-path 不可核实 → stopUnavailable → BLOCKED（不杀共享桥）', () => {
    const { surfaces } = deriveExitSurfaces({
      census: makeCensus(),
      runtime: runtimeBoth,
      guardianPidfile: 'P'
    })
    expect(surfaces.bridge?.used).toBe(true)
    expect(surfaces.bridge?.stopUnavailable).toBe(true)
    const plan = buildExitPlan({ census: makeCensus(), selfPid: SELF_PID, surfaces })
    expect(sharedKinds(plan)).not.toContain('shared-bridge')
    expect(plan.blockedReasons.some((r) => r.includes('bridge') || r.includes('桥'))).toBe(true)
  })

  it('guardian pidfile 不可核实 → stopUnavailable → BLOCKED（不杀 guardian）', () => {
    const { surfaces } = deriveExitSurfaces({
      census: makeCensus(),
      runtime: runtimeBoth,
      bridgeGuardPath: 'B'
    })
    expect(surfaces.guardian?.stopUnavailable).toBe(true)
    const plan = buildExitPlan({ census: makeCensus(), selfPid: SELF_PID, surfaces })
    expect(sharedKinds(plan)).not.toContain('shared-guardian')
  })

  it('multi（fail-safe）：即便 surfaces 全 used，共享面也不入 kill 集', () => {
    const { surfaces } = deriveExitSurfaces({
      census: makeCensus({
        aliveCount: 2,
        selfIsOnly: false,
        scope: 'multi',
        aliveTags: [SELF_TAG, 'dev-2']
      }),
      runtime: runtimeBoth,
      kernelGuardPath: 'K',
      bridgeGuardPath: 'B',
      guardianPidfile: 'P'
    })
    const plan = buildExitPlan({
      census: makeCensus({ aliveCount: 2, selfIsOnly: false, scope: 'multi' }),
      selfPid: SELF_PID,
      surfaces
    })
    expect(sharedKinds(plan)).toEqual([])
  })

  it('H1（hasUnverifiable）fail-safe：共享面不入 kill 集', () => {
    const { surfaces } = deriveExitSurfaces({
      census: makeCensus(),
      runtime: runtimeBoth,
      kernelGuardPath: 'K',
      bridgeGuardPath: 'B',
      guardianPidfile: 'P'
    })
    const plan = buildExitPlan({
      census: makeCensus({ hasUnverifiable: true, selfIsOnly: false, scope: 'multi' }),
      selfPid: SELF_PID,
      surfaces
    })
    expect(sharedKinds(plan)).toEqual([])
  })
})

// ---------------------------------------------------------------------------
// L1：生产装配断言（针对「surfaces 漏接」漏网）
// ---------------------------------------------------------------------------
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
  let controlOpts: { onSystemQuit?: () => unknown } = {}
  const tray = {
    enableEurekaTray: vi.fn(),
    getEurekaState: vi.fn(() => ({ enabled: true, health: 'gray', hidden: false })),
    setEurekaHidden: vi.fn()
  }
  const registry = {
    hideAll: vi.fn(() => 2),
    showAll: vi.fn(() => 2),
    describe: vi.fn(() => [{ id: 1, kind: 'main', isVisible: true }])
  }
  const ran: ExitTarget[] = []
  const runner = vi.fn(async (target: ExitTarget): Promise<TargetRunResult> => {
    ran.push(target)
    return { ok: true, exitCode: 0 }
  })
  const requestAppQuit = vi.fn()
  const deps: EurekaLifecycleDeps = {
    isEurekaMode: () => true,
    resolveHandles: () => ({}),
    selfPid: () => SELF_PID,
    selfTag: SELF_TAG,
    createHealthService: () => health as any,
    createControlEndpoint: (opts) => {
      controlOpts = opts as any
      return control as any
    },
    tray: tray as any,
    registry: registry as any,
    census: () => makeCensus(),
    runner,
    testHooksEnabled: () => false,
    requestAppQuit,
    ...over
  }
  return { deps, health, control, tray, registry, runner, ran, requestAppQuit, getControlOpts: () => controlOpts }
}

describe('L1 · 生产装配：resolveSurfaces 使 requestExit 产出非空共享停止集', () => {
  it('requestExit 经 resolveSurfaces 派生 surfaces → plan 含 shared-kernel/bridge/guardian 并执行', async () => {
    const { deps, ran } = makeDeps({
      resolveSurfaces: (c) =>
        deriveExitSurfaces({
          census: c,
          runtime: runtimeBoth,
          kernelGuardPath: 'K',
          bridgeGuardPath: 'B',
          guardianPidfile: 'P'
        }).surfaces
    })
    const lifecycle = createEurekaLifecycle(deps)
    const result = await lifecycle.requestExit('assembly')

    expect(result?.ok).toBe(true)
    const kinds = ran.map((t) => t.kind)
    expect(kinds).toContain('shared-kernel')
    expect(kinds).toContain('shared-bridge')
    expect(kinds).toContain('shared-guardian')
    // 本实例栈仍走精确 --stop --exclude-pid
    const instance = ran.find((t) => t.kind === 'instance')!
    expect(instance.args).toContain('--exclude-pid')
  })
})

// ---------------------------------------------------------------------------
// L2：托盘 / 控制端点确认彻底退出 → requestAppQuit（与 X 同构）
// ---------------------------------------------------------------------------
describe('L2 · 统一退出口：托盘/control quit → requestAppQuit', () => {
  it('托盘 onConfirmedQuit → 先编排（buildExitPlan）后 requestAppQuit', async () => {
    const { deps, tray, requestAppQuit } = makeDeps()
    const lifecycle = createEurekaLifecycle(deps)
    await lifecycle.bootstrap()

    const opts = tray.enableEurekaTray.mock.calls[0][0] as { onConfirmedQuit: () => Promise<void> }
    await opts.onConfirmedQuit()

    expect(requestAppQuit).toHaveBeenCalledTimes(1)
  })

  it('控制端点 onSystemQuit → 编排后 requestAppQuit', async () => {
    const { deps, requestAppQuit, getControlOpts } = makeDeps()
    const lifecycle = createEurekaLifecycle(deps)
    await lifecycle.bootstrap()

    await getControlOpts().onSystemQuit!()
    expect(requestAppQuit).toHaveBeenCalledTimes(1)
  })

  it('hide/cancel 语义不变：不触发 requestAppQuit（routeEurekaTrayExit 仅在 quit 时回调）', async () => {
    // onConfirmedQuit 只在「彻底退出」时被 TrayService 调用；此处直接验证未调用则不 quit。
    const { deps, requestAppQuit } = makeDeps()
    const lifecycle = createEurekaLifecycle(deps)
    await lifecycle.bootstrap()
    // 未触发 onConfirmedQuit（相当于 hide/cancel）→ 不应 requestAppQuit。
    expect(requestAppQuit).not.toHaveBeenCalled()
  })
})

// ---------------------------------------------------------------------------
// L3：before-quit 阻塞至编排完成（preventDefault + await + requestAppQuit）
// ---------------------------------------------------------------------------
describe('L3 · createBlockingBeforeQuitHandler 顺序与重入', () => {
  function deferred<T = void>() {
    let resolve!: (v: T) => void
    const promise = new Promise<T>((r) => (resolve = r))
    return { promise, resolve }
  }

  it('GREEN：preventDefault → await handleBeforeQuit 完成后再 requestAppQuit', async () => {
    const d = deferred()
    const order: string[] = []
    const handleBeforeQuit = vi.fn(async () => {
      order.push('orchestrate:start')
      await d.promise
      order.push('orchestrate:end')
    })
    const requestAppQuit = vi.fn(() => {
      order.push('quit')
    })
    const preventDefault = vi.fn()
    const handler = createBlockingBeforeQuitHandler({
      handleBeforeQuit,
      isEurekaMode: () => true,
      requestAppQuit
    })

    const running = handler({ preventDefault })
    // 编排未完成前不得 quit
    await Promise.resolve()
    expect(preventDefault).toHaveBeenCalledTimes(1)
    expect(requestAppQuit).not.toHaveBeenCalled()

    d.resolve()
    await running
    expect(requestAppQuit).toHaveBeenCalledTimes(1)
    expect(order).toEqual(['orchestrate:start', 'orchestrate:end', 'quit'])
  })

  it('重入守卫：二次 before-quit 不再 preventDefault（放行真正退出）', async () => {
    const requestAppQuit = vi.fn()
    const handler = createBlockingBeforeQuitHandler({
      handleBeforeQuit: vi.fn(async () => null),
      isEurekaMode: () => true,
      requestAppQuit
    })
    const e1 = { preventDefault: vi.fn() }
    const e2 = { preventDefault: vi.fn() }
    await handler(e1)
    await handler(e2)
    expect(e1.preventDefault).toHaveBeenCalledTimes(1)
    expect(e2.preventDefault).not.toHaveBeenCalled()
    expect(requestAppQuit).toHaveBeenCalledTimes(1)
  })

  it('chatbox 模式不拦截：不 preventDefault、不编排、不 quit', async () => {
    const handleBeforeQuit = vi.fn(async () => null)
    const requestAppQuit = vi.fn()
    const handler = createBlockingBeforeQuitHandler({
      handleBeforeQuit,
      isEurekaMode: () => false,
      requestAppQuit
    })
    const ev = { preventDefault: vi.fn() }
    await handler(ev)
    expect(ev.preventDefault).not.toHaveBeenCalled()
    expect(handleBeforeQuit).not.toHaveBeenCalled()
    expect(requestAppQuit).not.toHaveBeenCalled()
  })
})

// ---------------------------------------------------------------------------
// 红先证：反事实断言（EUREKA_W5_RED=1 时必须失败）
// ---------------------------------------------------------------------------
describe.skipIf(!RED)('f48 W5 · RED 反事实（必须 AssertionError）', () => {
  it('RED：生产 resolveSurfaces 后 plan 仍无共享停止目标（反事实，正确实现必失败）', async () => {
    const { deps, ran } = makeDeps({
      resolveSurfaces: (c) =>
        deriveExitSurfaces({
          census: c,
          runtime: runtimeBoth,
          kernelGuardPath: 'K',
          bridgeGuardPath: 'B',
          guardianPidfile: 'P'
        }).surfaces
    })
    const lifecycle = createEurekaLifecycle(deps)
    await lifecycle.requestExit('red')
    // 反事实：应无共享停止目标 —— 正确实现会产出，故本行必失败。
    expect(ran.some((t) => t.shared)).toBe(false)
  })

  it('RED：before-quit 未 await 即 quit（反事实，正确实现必失败）', async () => {
    let resolveOrch!: () => void
    const orch = new Promise<void>((r) => (resolveOrch = r))
    const requestAppQuit = vi.fn()
    const handler = createBlockingBeforeQuitHandler({
      handleBeforeQuit: () => orch,
      isEurekaMode: () => true,
      requestAppQuit
    })
    const running = handler({ preventDefault: vi.fn() })
    await Promise.resolve()
    // 反事实：编排未完成前应已 quit —— 正确实现不会，故本行必失败。
    expect(requestAppQuit).toHaveBeenCalledTimes(1)
    resolveOrch()
    await running
  })
})
