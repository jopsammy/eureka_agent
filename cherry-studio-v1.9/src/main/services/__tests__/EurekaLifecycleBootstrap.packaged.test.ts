/**
 * H1：打包态退出编排 —— 不走 start_dev.py / 系统 python / 裸 PY 模块名；走托管资源关闭。
 */
import { describe, expect, it, vi } from 'vitest'

import type { CensusResult } from '../EurekaInstanceCensus'
import {
  createEurekaLifecycle,
  shutdownManagedRuntimeResources,
  type EurekaLifecycleDeps
} from '../EurekaLifecycleBootstrap'
import type { ExitTarget, TargetRunResult } from '../EurekaExitOrchestrator'

const SELF_PID = 5001
const SELF_TAG = 'dev-test'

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
    aliveTags: [SELF_TAG],
    selfTag: SELF_TAG,
    candidates: [{ tag: SELF_TAG, shell: 'alive' }],
    warnings: []
  }
}

function makeDeps(over: Partial<EurekaLifecycleDeps> = {}) {
  const health = { start: vi.fn(), stop: vi.fn(), getState: vi.fn(() => 'gray' as const), onHealthChange: vi.fn(() => vi.fn()) }
  const control = { start: vi.fn(async () => ({})), stop: vi.fn(async () => {}), getState: vi.fn(() => ({ state: 'started' })) }
  const tray = { enableEurekaTray: vi.fn(), getEurekaState: vi.fn(), setEurekaHidden: vi.fn() }
  const registry = { hideAll: vi.fn(() => 0), showAll: vi.fn(() => 0) }
  const censusSpy = vi.fn(async () => makeCensus())
  const buildSpy = vi.fn(() => {
    throw new Error('packaged must not build start_dev plan')
  })
  const execSpy = vi.fn(async () => {
    throw new Error('packaged must not execute exit plan')
  })
  const ran: ExitTarget[] = []
  const runner = vi.fn(async (target: ExitTarget): Promise<TargetRunResult> => {
    ran.push(target)
    return { ok: true, exitCode: 0 }
  })
  const shutdownManaged = vi.fn(async () => {})
  const deps: EurekaLifecycleDeps = {
    isEurekaMode: () => true,
    resolveHandles: () => ({}),
    selfPid: () => SELF_PID,
    selfTag: SELF_TAG,
    createHealthService: () => health as any,
    createControlEndpoint: () => control as any,
    tray: tray as any,
    registry: registry as any,
    census: censusSpy,
    runner,
    buildExitPlan: buildSpy as any,
    executeExitPlan: execSpy as any,
    isPackaged: () => true,
    shutdownManaged,
    ...over
  }
  return { deps, censusSpy, buildSpy, execSpy, runner, ran, shutdownManaged }
}

describe('H1 打包态退出：绝不 spawn start_dev.py / 系统 python / 裸模块名', () => {
  it('requestExit → 只调用 shutdownManaged（不 census / 不 buildPlan / 不 runner）', async () => {
    const { deps, censusSpy, buildSpy, execSpy, runner, shutdownManaged } = makeDeps()
    const lifecycle = createEurekaLifecycle(deps)

    const result = await lifecycle.requestExit('tray-confirm')

    expect(shutdownManaged).toHaveBeenCalledTimes(1)
    expect(censusSpy).not.toHaveBeenCalled()
    expect(buildSpy).not.toHaveBeenCalled()
    expect(execSpy).not.toHaveBeenCalled()
    expect(runner).not.toHaveBeenCalled()
    expect(result).not.toBeNull()
    expect(result!.ok).toBe(true)
    expect(result!.complete).toBe(true)
    expect(result!.executed).toEqual([])
    expect(result!.blockedReasons).toEqual([])
  })

  it('shutdownManaged 未注入 → fail-visible blocked，不回落 start_dev/python/runner', async () => {
    const { deps, buildSpy, execSpy, runner } = makeDeps({ shutdownManaged: undefined })
    const lifecycle = createEurekaLifecycle(deps)

    const result = await lifecycle.requestExit('before-quit')

    expect(buildSpy).not.toHaveBeenCalled()
    expect(execSpy).not.toHaveBeenCalled()
    expect(runner).not.toHaveBeenCalled()
    expect(result).not.toBeNull()
    expect(result!.ok).toBe(false)
    expect(result!.complete).toBe(false)
    expect(result!.blockedReasons.join(' ')).toContain('shutdownManaged')
  })

  it('will-quit 兜底重复调用：shutdownManaged 只执行一次（幂等），仍不 spawn', async () => {
    const { deps, runner, shutdownManaged } = makeDeps()
    const lifecycle = createEurekaLifecycle(deps)

    await lifecycle.handleBeforeQuit('before-quit')
    await lifecycle.handleBeforeQuit('will-quit')

    expect(shutdownManaged).toHaveBeenCalledTimes(1)
    expect(runner).not.toHaveBeenCalled()
  })

  it('shutdownManaged 抛错 → 结构化 blocked，不回落 runner', async () => {
    const { deps, runner } = makeDeps({
      shutdownManaged: async () => {
        throw new Error('bridge stop failed')
      }
    })
    const lifecycle = createEurekaLifecycle(deps)
    const result = await lifecycle.requestExit('before-quit')
    expect(runner).not.toHaveBeenCalled()
    expect(result!.ok).toBe(false)
    expect(result!.blockedReasons.join(' ')).toContain('bridge stop failed')
  })

  it('shutdownManagedRuntimeResources：依次精确关闭全部已管理 JS 资源；单步失败不阻断其余', async () => {
    const calls: string[] = []
    const ok = await shutdownManagedRuntimeResources({
      runtimeShutdown: () => {
        calls.push('runtime')
      },
      bridgeStop: () => {
        calls.push('bridge')
      },
      auxDispose: () => {
        calls.push('aux')
      },
      localModelStop: () => {
        calls.push('localModel')
      },
      tuiKill: () => {
        calls.push('tui')
      }
    })
    expect(ok).toEqual({ ok: true, errors: [] })
    expect(calls).toEqual(['runtime', 'bridge', 'aux', 'localModel', 'tui'])

    const calls2: string[] = []
    const partial = await shutdownManagedRuntimeResources({
      runtimeShutdown: () => {
        calls2.push('runtime')
        throw new Error('runtime dispose failed')
      },
      bridgeStop: () => {
        calls2.push('bridge')
      },
      auxDispose: () => {
        calls2.push('aux')
      },
      localModelStop: () => {
        calls2.push('localModel')
      },
      tuiKill: () => {
        calls2.push('tui')
      }
    })
    expect(partial.ok).toBe(false)
    expect(partial.errors.some((e) => e.includes('runtime'))).toBe(true)
    expect(calls2).toEqual(['runtime', 'bridge', 'aux', 'localModel', 'tui'])
  })

  it('dev（isPackaged=false）仍走原 census + buildExitPlan + runner 路径（行为不变）', async () => {
    const { deps, censusSpy, runner, shutdownManaged } = makeDeps({
      isPackaged: () => false,
      buildExitPlan: undefined as any,
      executeExitPlan: undefined as any
    })
    const lifecycle = createEurekaLifecycle(deps)

    const result = await lifecycle.requestExit('dev')

    expect(censusSpy).toHaveBeenCalledTimes(1)
    expect(runner).toHaveBeenCalled()
    expect(shutdownManaged).not.toHaveBeenCalled()
    const target = runner.mock.calls[0][0]
    expect(target.entry).toBe('start_dev.py')
    expect(target.args).toContain('--stop')
    expect(result).not.toBeNull()
  })
})
