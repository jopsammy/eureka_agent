/**
 * wave-4B red-team - R4 gateState fail-closed edge-throttle must not change behavior
 * (independent adversarial cases; behavior-unchanged invariant).
 *
 * Target: src/main/services/idepanel/gateState.ts::createSessionRegistryGateSource
 *   wave-2A turned repeated fail-closed WARN into a state edge (same cause -> debug),
 *   but the fail-closed RESULT must be unchanged: unreachable => available:false every
 *   time (never fail-open). Edge must be per-cause (a different cause re-warns).
 *
 * Extra adversarial angle:
 *   - 3x same-cause unreachable -> available:false x3 (fail-closed preserved);
 *   - cause change -> re-warn (edge keyed by cause, not global silent);
 *   - recovery -> available:true (fail-closed is not sticky).
 */
import { afterEach, describe, expect, it, vi } from 'vitest'

import { loggerService } from '@logger'

import { createSessionRegistryGateSource } from '../gateState'
import type { SessionRegistryGateDeps } from '../gateState'

type GateRows = Awaited<ReturnType<SessionRegistryGateDeps['loadGateSessions']>>

const rows: GateRows = [
  {
    id: 'w4b-child-0',
    name: 'GN-004',
    agent_session_id: 'w4b-kernel-child-0',
    parent_session_id: 'w4b-main-0',
    accessible_paths: ['D:/work/w4b']
  }
]

function deps(queryChildStatus: SessionRegistryGateDeps['queryChildStatus']): SessionRegistryGateDeps {
  return {
    loadGateSessions: () => Promise.resolve(rows),
    listActiveKernelSessions: () => [],
    queryChildStatus
  }
}

const warnMsgs = (calls: unknown[][]): string[] => calls.map((c) => String(c[0]))

afterEach(() => {
  vi.restoreAllMocks()
})

describe('wave-4B R4 · gateState fail-closed edge (behavior unchanged)', () => {
  it('连续 3 次同因不可达：每次都 available:false（fail-closed 不退化为 fail-open）', async () => {
    const warnSpy = vi.spyOn(loggerService, 'warn')
    const debugSpy = vi.spyOn(loggerService, 'debug')
    const src = createSessionRegistryGateSource(
      deps(() => Promise.resolve({ ok: false, error: { code: 'KERNEL_UNREACHABLE' } }))
    )
    const results = [await src(), await src(), await src()]
    for (const r of results) expect(r.available, 'fail-closed 必须每次成立').toBe(false)
    const warnHits = warnMsgs(warnSpy.mock.calls).filter((m) => m.includes('governance child status unreachable'))
    const debugHits = warnMsgs(debugSpy.mock.calls).filter((m) => m.includes('governance child status unreachable'))
    expect(warnHits.length, '同因边沿只 warn 一次').toBe(1)
    expect(debugHits.length, '后续同因降 debug').toBeGreaterThanOrEqual(2)
  })

  it('边沿按 cause 计：不同 cause 各 warn 一次（不因全局 silent 而漏报新故障）', async () => {
    const warnSpy = vi.spyOn(loggerService, 'warn')
    // 第 1 次：登记源抛异常（cause=session-registry-unreachable）。
    const throwingDeps: SessionRegistryGateDeps = {
      loadGateSessions: () => Promise.reject(new Error('registry down')),
      listActiveKernelSessions: () => [],
      queryChildStatus: () => Promise.resolve({ ok: true, status: 'running' })
    }
    const s1 = await createSessionRegistryGateSource(throwingDeps)()
    expect(s1.available).toBe(false)

    // 第 2 次：登记源可读、但子会话不可达（cause=governance-child-status-unreachable）。
    const s2 = await createSessionRegistryGateSource(
      deps(() => Promise.resolve({ ok: false, error: { code: 'KERNEL_UNREACHABLE' } }))
    )()
    expect(s2.available).toBe(false)

    const warnMsgsAll = warnMsgs(warnSpy.mock.calls)
    expect(warnMsgsAll.some((m) => m.includes('session registry load failed') || m.includes('gate session registry load failed'))).toBe(true)
    expect(warnMsgsAll.some((m) => m.includes('governance child status unreachable'))).toBe(true)
  })

  it('恢复：由不可达转可达 -> available:true（fail-closed 非粘性）', async () => {
    const infoSpy = vi.spyOn(loggerService, 'info')
    let unreachable = true
    const query: SessionRegistryGateDeps['queryChildStatus'] = () =>
      unreachable
        ? Promise.resolve({ ok: false, error: { code: 'KERNEL_UNREACHABLE' } })
        : Promise.resolve({ ok: true, status: 'running' })
    const src = createSessionRegistryGateSource(deps(query), { statusTtlMs: 0 })
    expect((await src()).available).toBe(false)
    unreachable = false
    expect((await src()).available).toBe(true)
    expect(warnMsgs(infoSpy.mock.calls).some((m) => m.includes('governance gate status recovered'))).toBe(true)
  })
})
