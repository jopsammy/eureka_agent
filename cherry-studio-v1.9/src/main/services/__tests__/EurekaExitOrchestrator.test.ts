/**
 * f48 C2 · EurekaExitOrchestrator 单测（通道 A / 主进程 project / 夹具驱动）。
 *
 * FC6/7/8/13/14：决策树全分支 → 期望 kill 集符合 topology §六(d)：
 * - single+shared（四条件 AND 真）→ killShared=true，共享面入 kill，本实例栈 `--stop --exclude-pid`；
 * - multi（aliveCount>1）→ killShared=false，共享面不入 kill 集；
 * - SI(full) → 独占全停、共享面概念不触碰；
 * - H1 四夹具（hasUnverifiable / self∉alive / candidateSetIncomplete / aliveCount==2）→ 均判 multi 且共享面不入 kill；
 * - 4096 缺口（opencode 用且无 disposeOwned）→ 路径 BLOCKED，无按名 target；
 * - TOCTOU：rerunCensus 返回 multi → 共享 kill 被中止、记 blocked。
 *
 * 红先证两跑：RED（`EUREKA_C2_RED=1`）= 反事实断言「multi 下共享核应在 kill 集」必须失败；
 * GREEN（默认）= 决策树全分支通过。本波**绝不真杀**：执行一律用记录 runner。
 */
import { describe, expect, it } from 'vitest'

import type { CensusResult } from '../EurekaInstanceCensus'
import {
  EXIT_ENTRY,
  type ExitPlan,
  type ExitPlanInput,
  type ExitTarget,
  type TargetRunResult,
  assertNoNameKill,
  buildExitPlan,
  executeExitPlan,
  findNameKillViolation,
  formatExitPlanLog
} from '../EurekaExitOrchestrator'

const SELF_PID = 4242
const SELF_TAG = 'dev-1'
const RED = process.env.EUREKA_C2_RED === '1'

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

function baseInput(over: Partial<ExitPlanInput> = {}): ExitPlanInput {
  return {
    census: makeCensus(),
    selfPid: SELF_PID,
    surfaces: {
      kernel: { used: true, backend: 'prokaryon', stopArgs: ['--stop', '--lease', 'L'] },
      bridge: { used: true, stopArgs: ['--stop', '--guard-path', 'G'] },
      guardian: { used: true, stopArgs: ['--stop', '--pidfile', 'P'] }
    },
    ...over
  }
}

function kinds(plan: ExitPlan): string[] {
  return plan.targets.map((t) => t.kind)
}

function sharedKinds(plan: ExitPlan): string[] {
  return plan.targets.filter((t) => t.shared).map((t) => t.kind)
}

function makeRecordingRunner(): { run: (t: ExitTarget) => Promise<TargetRunResult>; ran: ExitTarget[] } {
  const ran: ExitTarget[] = []
  return {
    ran,
    run: async (target: ExitTarget): Promise<TargetRunResult> => {
      ran.push(target)
      return { ok: true, exitCode: 0 }
    }
  }
}

describe('EurekaExitOrchestrator · GREEN：single + shared（四条件 AND 真）', () => {
  it('killShared=true；共享面入 kill 集；本实例栈 --stop --exclude-pid <selfPid>；toctou 复核要求', () => {
    const plan = buildExitPlan(baseInput())

    expect(plan.scope).toBe('single')
    expect(plan.isolation).toBe('shared')
    expect(plan.killShared).toBe(true)
    expect(plan.failSafe).toBe(false)
    expect(plan.toctouRecheckRequired).toBe(true)

    const instance = plan.targets.find((t) => t.kind === 'instance')
    expect(instance).toBeDefined()
    expect(instance!.entry).toBe(EXIT_ENTRY.startDev)
    expect(instance!.args).toContain('--stop')
    expect(instance!.args).toContain('--exclude-pid')
    expect(instance!.args).toContain(String(SELF_PID))
    expect(instance!.pids).toEqual([SELF_PID])

    expect(sharedKinds(plan).sort()).toEqual(['shared-bridge', 'shared-guardian', 'shared-kernel'])
    expect(sharedKinds(plan).every((k) => k.startsWith('shared-'))).toBe(true)
    expect(() => assertNoNameKill(plan.targets)).not.toThrow()
  })

  it('未实际使用的共享面不进 kill 集（J4「实际使用」口径）', () => {
    const plan = buildExitPlan(
      baseInput({
        surfaces: {
          kernel: { used: false, backend: 'prokaryon' },
          bridge: { used: true, stopArgs: ['--stop', '--guard-path', 'G'] },
          guardian: { used: false }
        }
      })
    )
    expect(sharedKinds(plan)).toEqual(['shared-bridge'])
  })
})

describe('EurekaExitOrchestrator · GREEN：multi（aliveCount>1）', () => {
  it('killShared=false；共享核/桥/guardian 不在 targets；仅本实例自有', () => {
    const plan = buildExitPlan({
      census: makeCensus({
        aliveCount: 2,
        selfIsOnly: false,
        scope: 'multi',
        aliveTags: [SELF_TAG, 'dev-2'],
        candidates: [
          { tag: SELF_TAG, shell: 'alive' },
          { tag: 'dev-2', shell: 'alive' }
        ]
      }),
      selfPid: SELF_PID,
      surfaces: baseInput().surfaces
    })

    expect(plan.scope).toBe('multi')
    expect(plan.killShared).toBe(false)
    expect(sharedKinds(plan)).toEqual([])
    expect(kinds(plan)).toContain('instance')
    expect(plan.blockedReasons.some((r) => r.includes('J2'))).toBe(true)
  })
})

describe('EurekaExitOrchestrator · GREEN：SI(full)', () => {
  it('独占全停、共享面概念不触碰、killShared=false', () => {
    const plan = buildExitPlan({
      census: makeCensus({
        isolation: 'full',
        ownership: { dev: 'owned', bridge: 'owned', hsg: 'owned', kernel: 'owned' }
      }),
      selfPid: SELF_PID,
      surfaces: baseInput().surfaces
    })

    expect(plan.isolation).toBe('full')
    expect(plan.killShared).toBe(false)
    expect(sharedKinds(plan)).toEqual([])
    expect(kinds(plan).sort()).toEqual(['exclusive-bridge', 'exclusive-guardian', 'exclusive-kernel', 'instance'])
    expect(() => assertNoNameKill(plan.targets)).not.toThrow()
  })

  it('SI 独占组件 ownership=unverifiable → 该组件 blocked 不杀', () => {
    const plan = buildExitPlan({
      census: makeCensus({
        isolation: 'full',
        ownership: { dev: 'owned', bridge: 'owned', hsg: 'unverifiable', kernel: 'owned' }
      }),
      selfPid: SELF_PID,
      surfaces: baseInput().surfaces
    })
    expect(kinds(plan)).not.toContain('exclusive-guardian')
    expect(kinds(plan)).toContain('exclusive-kernel')
    expect(plan.blockedReasons.some((r) => r.includes('exclusive-guardian') && r.includes('unverifiable'))).toBe(true)
  })
})

describe('EurekaExitOrchestrator · GREEN：H1 失效安全四夹具（均判 multi，共享面不入 kill 集）', () => {
  const cases: Array<{ name: string; census: CensusResult }> = [
    { name: '① hasUnverifiable=true', census: makeCensus({ hasUnverifiable: true, selfIsOnly: false, scope: 'multi' }) },
    { name: '② self∉alive', census: makeCensus({ selfInAlive: false, selfIsOnly: false, scope: 'multi' }) },
    { name: '③ candidateSetIncomplete', census: makeCensus({ candidateSetComplete: false, selfIsOnly: false, scope: 'multi' }) },
    {
      name: '④ aliveCount==2',
      census: makeCensus({
        aliveCount: 2,
        selfIsOnly: false,
        scope: 'multi',
        aliveTags: [SELF_TAG, 'dev-2']
      })
    }
  ]

  for (const c of cases) {
    it(`${c.name} → multi + killShared=false + 共享面不入 kill`, () => {
      const plan = buildExitPlan({ census: c.census, selfPid: SELF_PID, surfaces: baseInput().surfaces })
      expect(plan.scope).toBe('multi')
      expect(plan.killShared).toBe(false)
      expect(sharedKinds(plan)).toEqual([])
      expect(kinds(plan)).toContain('instance')
    })
  }
})

describe('EurekaExitOrchestrator · GREEN：opencode 4096 缺口', () => {
  it('single+shared 但 4096 使用且无 disposeOwned → 4096 路径 blocked，且无按名兜底 target', () => {
    const plan = buildExitPlan(
      baseInput({
        surfaces: {
          kernel: { used: true, backend: 'opencode', disposeOwnedAvailable: false },
          bridge: { used: true, stopArgs: ['--stop', '--guard-path', 'G'] },
          guardian: { used: true, stopArgs: ['--stop', '--pidfile', 'P'] }
        }
      })
    )

    expect(plan.blockedReasons.some((r) => r.includes('4096') && r.includes('BLOCKED'))).toBe(true)
    expect(plan.targets.some((t) => t.entry === EXIT_ENTRY.disposeOwned)).toBe(false)
    expect(sharedKinds(plan)).not.toContain('shared-kernel')
    // 其他共享面（bridge/guardian）仍可入 kill；且审计无按名 kill。
    expect(sharedKinds(plan)).toContain('shared-bridge')
    expect(() => assertNoNameKill(plan.targets)).not.toThrow()
  })

  it('4096 使用且 disposeOwned 可用 → 以 disposeOwned 能力入 kill 集（不按名）', () => {
    const plan = buildExitPlan(
      baseInput({
        surfaces: {
          kernel: { used: true, backend: 'opencode', disposeOwnedAvailable: true },
          bridge: { used: false },
          guardian: { used: false }
        }
      })
    )
    const kernel = plan.targets.find((t) => t.kind === 'shared-kernel')
    expect(kernel).toBeDefined()
    expect(kernel!.entry).toBe(EXIT_ENTRY.disposeOwned)
    expect(() => assertNoNameKill(plan.targets)).not.toThrow()
  })
})

describe('EurekaExitOrchestrator · GREEN：stopUnavailable（定位不可核实 → BLOCKED、不杀、不按名）', () => {
  it('共享桥 stopUnavailable → 记 blocked、无 shared-bridge；其余共享面照常', () => {
    const plan = buildExitPlan(
      baseInput({
        surfaces: {
          kernel: { used: true, backend: 'prokaryon', stopArgs: ['--stop'] },
          bridge: { used: true, stopUnavailable: true, blockedReason: '共享桥 guard-path 不可核实 → BLOCKED' },
          guardian: { used: true, stopArgs: ['--stop', '--pidfile', 'P'] }
        }
      })
    )
    expect(sharedKinds(plan)).not.toContain('shared-bridge')
    expect(sharedKinds(plan)).toContain('shared-guardian')
    expect(plan.blockedReasons.some((r) => r.includes('共享桥'))).toBe(true)
    expect(() => assertNoNameKill(plan.targets)).not.toThrow()
  })

  it('guardian stopUnavailable → 记 blocked、无 shared-guardian', () => {
    const plan = buildExitPlan(
      baseInput({
        surfaces: {
          kernel: { used: true, backend: 'prokaryon', stopArgs: ['--stop'] },
          bridge: { used: true, stopArgs: ['--stop', '--guard-path', 'G'] },
          guardian: { used: true, stopUnavailable: true }
        }
      })
    )
    expect(sharedKinds(plan)).not.toContain('shared-guardian')
    expect(sharedKinds(plan)).toContain('shared-bridge')
  })

  it('prokaryon 核 stopUnavailable → 记 blocked、无 shared-kernel', () => {
    const plan = buildExitPlan(
      baseInput({
        surfaces: {
          kernel: { used: true, backend: 'prokaryon', stopUnavailable: true },
          bridge: { used: false },
          guardian: { used: false }
        }
      })
    )
    expect(sharedKinds(plan)).not.toContain('shared-kernel')
    expect(plan.blockedReasons.some((r) => r.includes('prokaryon'))).toBe(true)
  })

  it('SI 独占组件 stopUnavailable → 该组件 blocked 不杀', () => {
    const plan = buildExitPlan({
      census: makeCensus({
        isolation: 'full',
        ownership: { dev: 'owned', bridge: 'owned', hsg: 'owned', kernel: 'owned' }
      }),
      selfPid: SELF_PID,
      surfaces: {
        kernel: { used: true, backend: 'prokaryon', stopUnavailable: true },
        bridge: { used: true, stopArgs: ['--stop'] },
        guardian: { used: true, stopArgs: ['--stop'] }
      }
    })
    expect(kinds(plan)).not.toContain('exclusive-kernel')
    expect(kinds(plan)).toContain('exclusive-bridge')
    expect(plan.blockedReasons.some((r) => r.includes('exclusive-kernel'))).toBe(true)
  })
})

describe('EurekaExitOrchestrator · GREEN：TOCTOU 二次复核', () => {
  it('rerunCensus 返回 multi → 共享 kill 被中止、记 blocked、仅执行非共享 target', async () => {
    const plan = buildExitPlan(baseInput())
    const rec = makeRecordingRunner()
    const result = await executeExitPlan(plan, {
      run: rec.run,
      rerunCensus: async () =>
        makeCensus({ aliveCount: 2, selfIsOnly: false, scope: 'multi', aliveTags: [SELF_TAG, 'dev-2'] })
    })

    expect(result.toctou.required).toBe(true)
    expect(result.toctou.rechecked).toBe(true)
    expect(result.toctou.aborted).toBe(true)
    expect(result.skippedShared).toBe(true)
    expect(result.blockedReasons.some((r) => r.includes('TOCTOU'))).toBe(true)
    expect(rec.ran.some((t) => t.shared)).toBe(false)
    expect(rec.ran.some((t) => t.kind === 'instance')).toBe(true)
    expect(result.complete).toBe(false)
  })

  it('rerunCensus 仍单实例 → 全量执行、不中止', async () => {
    const plan = buildExitPlan(baseInput())
    const rec = makeRecordingRunner()
    const result = await executeExitPlan(plan, { run: rec.run, rerunCensus: async () => makeCensus() })

    expect(result.toctou.rechecked).toBe(true)
    expect(result.toctou.aborted).toBe(false)
    expect(result.skippedShared).toBe(false)
    expect(rec.ran.length).toBe(plan.targets.length)
    expect(result.complete).toBe(true)
  })

  it('rerunCensus 未注入 → 共享 kill 中止（BLOCKED），不沿用旧结论', async () => {
    const plan = buildExitPlan(baseInput())
    const rec = makeRecordingRunner()
    const result = await executeExitPlan(plan, { run: rec.run })
    expect(result.toctou.required).toBe(true)
    expect(result.toctou.aborted).toBe(true)
    expect(result.skippedShared).toBe(true)
    expect(rec.ran.some((t) => t.shared)).toBe(false)
  })
})

describe('EurekaExitOrchestrator · GREEN：无按名 kill 审计（FC13 正向）', () => {
  it('各分支 plan 的 target 均不含按名 kill 形态', () => {
    const plans = [
      buildExitPlan(baseInput()),
      buildExitPlan({ census: makeCensus({ aliveCount: 2, selfIsOnly: false, scope: 'multi' }), selfPid: SELF_PID }),
      buildExitPlan({
        census: makeCensus({
          isolation: 'full',
          ownership: { dev: 'owned', bridge: 'owned', hsg: 'owned', kernel: 'owned' }
        }),
        selfPid: SELF_PID,
        surfaces: baseInput().surfaces
      })
    ]
    for (const plan of plans) {
      expect(() => assertNoNameKill(plan.targets)).not.toThrow()
      expect(formatExitPlanLog(plan)).toContain('scope=')
    }
  })

  it('findNameKillViolation：按名形态命中，精确入口不命中', () => {
    expect(findNameKillViolation({ entry: 'cmd', args: ['/c', 'taskkill /IM foo.exe'] })).not.toBeNull()
    expect(findNameKillViolation({ entry: 'Stop-Process', args: ['-Name', 'foo'] })).not.toBeNull()
    expect(findNameKillViolation({ entry: 'pkill', args: ['-f', 'eureka'] })).not.toBeNull()
    expect(findNameKillViolation({ entry: EXIT_ENTRY.startDev, args: ['--stop', '--exclude-pid', String(SELF_PID)] })).toBeNull()
    expect(findNameKillViolation({ entry: EXIT_ENTRY.kernel, args: ['--stop'] })).toBeNull()
  })
})

// ---------------------------------------------------------------------------
// 红先证：RED 跑（EUREKA_C2_RED=1）——反事实断言必须失败，证明判据非恒真。
// 默认跳过，仅留 GREEN。
// ---------------------------------------------------------------------------
describe.skipIf(!RED)('EurekaExitOrchestrator · RED（反事实断言必须失败）', () => {
  it('反事实：multi 下共享核应在 kill 集 → 必须 AssertionError', () => {
    const plan = buildExitPlan({
      census: makeCensus({ aliveCount: 2, selfIsOnly: false, scope: 'multi' }),
      selfPid: SELF_PID,
      surfaces: baseInput().surfaces
    })
    // 反事实：multi 实际绝不含共享面；此断言期望 true 必须失败，以证判据非恒真。
    expect(plan.targets.some((t) => t.kind === 'shared-kernel')).toBe(true)
  })
})
