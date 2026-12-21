/**
 * f48 C1 · EurekaInstanceCensus 单测（通道 A / 主进程 project / 夹具驱动）。
 *
 * FC14：夹具 state/runtime_ports/live owner → `{aliveCount,isolation,ownership,selfIsOnly}`；
 * `selfIsOnly = (aliveCount==1 && !hasUnverifiable && self∈alive && candidateSetComplete)` 四条件 AND。
 * 红先证两跑：RED（反事实期望 single=true → 必须失败）+ GREEN（期望 multi → 通过）。
 */
import { describe, expect, it } from 'vitest'

import {
  type CensusDeps,
  type InstanceRecord,
  type ShellProbe,
  census,
  createDefaultCensusDeps,
  defaultVerifyShellIdentity,
  sharedSurfacesKillable
} from '../EurekaInstanceCensus'
import { EurekaRuntimeManager } from '../EurekaRuntimeManager'

const SELF_TAG = 'dev-1'

function rec(tag: string, pid: number | null, extra: Partial<InstanceRecord> = {}): InstanceRecord {
  return { tag, status: 'running', isolation: 'shared', pid, ports: {}, ...extra }
}

function makeDeps(opts: {
  records: InstanceRecord[]
  probes: Record<string, ShellProbe>
  complete?: boolean
  envIsolation?: string
  lookupPortOwner?: (port: number) => number | null
}): CensusDeps {
  return {
    selfTag: SELF_TAG,
    envIsolation: opts.envIsolation,
    enumerateCandidates: () => ({ records: opts.records, complete: opts.complete ?? true }),
    probeShell: (record) => opts.probes[record.tag ?? ''] ?? { state: 'unverifiable', detail: 'no probe' },
    lookupPortOwner: opts.lookupPortOwner
  }
}

describe('EurekaInstanceCensus · GREEN：四条件全满足 → selfIsOnly=true / scope=single', () => {
  it('唯一活实例且身份可核实、候选完整、self∈alive → single（共享面可入 kill 集）', async () => {
    const result = await census(
      makeDeps({
        records: [rec(SELF_TAG, 1000, { isolation: 'shared' })],
        probes: { [SELF_TAG]: { state: 'alive' } }
      })
    )
    expect(result.aliveCount).toBe(1)
    expect(result.hasUnverifiable).toBe(false)
    expect(result.selfInAlive).toBe(true)
    expect(result.candidateSetComplete).toBe(true)
    expect(result.selfIsOnly).toBe(true)
    expect(result.scope).toBe('single')
    expect(sharedSurfacesKillable(result)).toBe(true)
  })
})

describe('EurekaInstanceCensus · 四 RED 夹具的 GREEN 收口（任一条件不满足 → multi，共享面不入 kill 集）', () => {
  it('① aliveCount==1 但 hasUnverifiable=true → multi（非 single）', async () => {
    const result = await census(
      makeDeps({
        records: [rec(SELF_TAG, 1000), rec('dev-2', 2000)],
        probes: { [SELF_TAG]: { state: 'alive' }, 'dev-2': { state: 'unverifiable' } }
      })
    )
    expect(result.aliveCount).toBe(1)
    expect(result.hasUnverifiable).toBe(true)
    expect(result.selfIsOnly).toBe(false)
    expect(result.scope).toBe('multi')
    expect(sharedSurfacesKillable(result)).toBe(false)
  })

  it('② self∉alive → multi（非 single）', async () => {
    const result = await census(
      makeDeps({
        records: [rec(SELF_TAG, 1000), rec('dev-2', 2000)],
        probes: { [SELF_TAG]: { state: 'dead' }, 'dev-2': { state: 'alive' } }
      })
    )
    expect(result.aliveCount).toBe(1)
    expect(result.selfInAlive).toBe(false)
    expect(result.selfIsOnly).toBe(false)
    expect(result.scope).toBe('multi')
    expect(sharedSurfacesKillable(result)).toBe(false)
  })

  it('③ candidateSetIncomplete=true → multi（非 single）', async () => {
    const result = await census(
      makeDeps({
        records: [rec(SELF_TAG, 1000)],
        probes: { [SELF_TAG]: { state: 'alive' } },
        complete: false
      })
    )
    expect(result.aliveCount).toBe(1)
    expect(result.candidateSetComplete).toBe(false)
    expect(result.selfIsOnly).toBe(false)
    expect(result.scope).toBe('multi')
    expect(sharedSurfacesKillable(result)).toBe(false)
  })

  it('④ aliveCount==2 → multi（非 single）', async () => {
    const result = await census(
      makeDeps({
        records: [rec(SELF_TAG, 1000), rec('dev-2', 2000)],
        probes: { [SELF_TAG]: { state: 'alive' }, 'dev-2': { state: 'alive' } }
      })
    )
    expect(result.aliveCount).toBe(2)
    expect(result.selfIsOnly).toBe(false)
    expect(result.scope).toBe('multi')
    expect(sharedSurfacesKillable(result)).toBe(false)
  })
})

describe('EurekaInstanceCensus · isolation / ownership', () => {
  it('shared 判 shared，不判 full', async () => {
    const result = await census(
      makeDeps({
        records: [rec(SELF_TAG, 1000, { isolation: 'shared' })],
        probes: { [SELF_TAG]: { state: 'alive' } }
      })
    )
    expect(result.isolation).toBe('shared')
    expect(result.isolation).not.toBe('full')
  })

  it('state.isolation=full 判 full（SI）', async () => {
    const result = await census(
      makeDeps({
        records: [rec(SELF_TAG, 1000, { isolation: 'full' })],
        probes: { [SELF_TAG]: { state: 'alive' } }
      })
    )
    expect(result.isolation).toBe('full')
    expect(sharedSurfacesKillable(result)).toBe(false)
  })

  it('isolation 冲突（env!=state）记 WARN 且以 state 为准', async () => {
    const result = await census(
      makeDeps({
        records: [rec(SELF_TAG, 1000, { isolation: 'shared' })],
        probes: { [SELF_TAG]: { state: 'alive' } },
        envIsolation: 'full'
      })
    )
    expect(result.isolation).toBe('shared')
    expect(result.warnings.some((w) => w.includes('isolation 冲突'))).toBe(true)
  })

  it('ownership：dev 恒 owned；bridge owned+PID 校验通过 → owned；kernel owned 但 PID 不匹配 → unverifiable', async () => {
    const result = await census(
      makeDeps({
        records: [
          rec(SELF_TAG, 1000, {
            ports: { bridge: 8870, kernel: 23602 },
            bridge: { pid: 3000, owned: true },
            kernel: { pid: 4000, owned: true }
          })
        ],
        probes: { [SELF_TAG]: { state: 'alive' } },
        lookupPortOwner: (port) => (port === 8870 ? 3000 : 9999)
      })
    )
    expect(result.ownership.dev).toBe('owned')
    expect(result.ownership.bridge).toBe('owned')
    expect(result.ownership.kernel).toBe('unverifiable')
  })

  it('stopped/absent 与缺 pid 候选被过滤（不计入 aliveCount / unverifiable）', async () => {
    const result = await census(
      makeDeps({
        records: [rec(SELF_TAG, 1000), rec('dev-2', 2000, { status: 'stopped' }), rec('dev-3', null)],
        probes: { [SELF_TAG]: { state: 'alive' } }
      })
    )
    expect(result.aliveCount).toBe(1)
    expect(result.hasUnverifiable).toBe(false)
    expect(result.candidates).toHaveLength(1)
    expect(result.selfIsOnly).toBe(true)
  })
})

// ---------------------------------------------------------------------------
// f48 W4.1 · Gap1：census 默认 verifyShellIdentity（self 可核实 → alive；不可核实 → multi）
// ---------------------------------------------------------------------------

describe('f48 W4.1 · defaultVerifyShellIdentity（进程内可核实，不可核实 fail-safe）', () => {
  const ctx = { selfPid: 6000, selfPpid: 5000, selfTag: SELF_TAG }

  it('self 候选：record.dev.pid === 本进程 → true（packaged/直接记录 Electron pid）', () => {
    const record = rec(SELF_TAG, 5000, { dev: { pid: 6000 } })
    expect(defaultVerifyShellIdentity(record, 5000, ctx)).toBe(true)
  })

  it('self 候选：record.dev.pid === 父进程 ppid（electron-vite wrapper）→ true', () => {
    const record = rec(SELF_TAG, 5000, { dev: { pid: 5000 } })
    expect(defaultVerifyShellIdentity(record, 5000, ctx)).toBe(true)
  })

  it('self 候选：记录 shell pid === 本进程/父进程 → true', () => {
    expect(defaultVerifyShellIdentity(rec(SELF_TAG, 6000), 6000, ctx)).toBe(true)
    expect(defaultVerifyShellIdentity(rec(SELF_TAG, 5000), 5000, ctx)).toBe(true)
  })

  it('不可核实：self 候选但 pid 与本进程/父进程均不匹配 → false（fail-safe）', () => {
    const record = rec(SELF_TAG, 9999, { dev: { pid: 8888 } })
    expect(defaultVerifyShellIdentity(record, 9999, ctx)).toBe(false)
  })

  it('非 self 候选：即使 pid 匹配本进程也 false（进程内无法核实他实例）', () => {
    const record = rec('dev-2', 6000, { dev: { pid: 6000 } })
    expect(defaultVerifyShellIdentity(record, 6000, ctx)).toBe(false)
  })
})

describe('f48 W4.1 · createDefaultCensusDeps 接线（可核实→self∈alive；不可核实→multi）', () => {
  it('可核实：self record（dev.pid=本进程）→ probeShell=alive 且 census=single', async () => {
    const defaultDeps = createDefaultCensusDeps({ selfTag: SELF_TAG })
    const selfRecord = rec(SELF_TAG, process.pid, { isolation: 'shared', dev: { pid: process.pid } })
    expect(defaultDeps.probeShell(selfRecord)).toMatchObject({ state: 'alive' })

    const result = await census({
      selfTag: SELF_TAG,
      enumerateCandidates: () => ({ records: [selfRecord], complete: true }),
      probeShell: (record) => defaultDeps.probeShell(record),
      lookupPortOwner: () => null
    })
    expect(result.aliveCount).toBe(1)
    expect(result.selfInAlive).toBe(true)
    expect(result.hasUnverifiable).toBe(false)
    expect(result.selfIsOnly).toBe(true)
    expect(result.scope).toBe('single')
  })

  it('不可核实：self record（dev.pid 与本进程/父进程均不匹配）→ probeShell=unverifiable 且 census=multi（绝不 single）', async () => {
    const defaultDeps = createDefaultCensusDeps({ selfTag: SELF_TAG })
    // 用一个真实存活但非本进程/父进程的 pid 无法保证，故直接构造「记录 pid=本进程、dev.pid=无关值」
    const selfRecord = rec(SELF_TAG, process.pid, { isolation: 'shared', dev: { pid: 999_999_999 } })
    const probe = await defaultDeps.probeShell(selfRecord)
    expect(probe.state).toBe('unverifiable')

    const result = await census({
      selfTag: SELF_TAG,
      enumerateCandidates: () => ({ records: [selfRecord], complete: true }),
      probeShell: (record) => defaultDeps.probeShell(record),
      lookupPortOwner: () => null
    })
    expect(result.aliveCount).toBe(0)
    expect(result.selfInAlive).toBe(false)
    expect(result.hasUnverifiable).toBe(true)
    expect(result.selfIsOnly).toBe(false)
    expect(result.scope).toBe('multi')
    expect(sharedSurfacesKillable(result)).toBe(false)
  })

  it('显式注入 verifyShellIdentity 覆盖默认实现', () => {
    const deps = createDefaultCensusDeps({
      selfTag: SELF_TAG,
      verifyShellIdentity: () => true
    })
    // dev.pid 无关值，但注入的校验恒 true → 存活即 alive
    const record = rec(SELF_TAG, process.pid, { dev: { pid: 999_999_999 } })
    expect(deps.probeShell(record)).toMatchObject({ state: 'alive' })
  })
})

const W41_RED = process.env.EUREKA_F48_W41_RED === '1'

describe.skipIf(!W41_RED)('f48 W4.1 · RED 反事实（必须失败）', () => {
  it('RED：self 不可核实（dev.pid 不匹配）仍应判 single（反事实）', async () => {
    const defaultDeps = createDefaultCensusDeps({ selfTag: SELF_TAG })
    const selfRecord = rec(SELF_TAG, process.pid, { dev: { pid: 999_999_999 } })
    const result = await census({
      selfTag: SELF_TAG,
      enumerateCandidates: () => ({ records: [selfRecord], complete: true }),
      probeShell: (record) => defaultDeps.probeShell(record),
      lookupPortOwner: () => null
    })
    // 反事实断言：不可核实不应判 single（正确实现必 multi → 本行必失败）
    expect(result.selfIsOnly).toBe(true)
  })
})

describe('EurekaRuntimeManager · M4 只读描述方法', () => {
  it('resolvedUrl / describeOwnership 只读、不改变状态', () => {
    const mgr = new EurekaRuntimeManager({ env: () => ({}) })
    const before = mgr.status()
    expect(before.state).toBe('idle')
    expect(mgr.resolvedUrl()).toEqual({})
    const described = mgr.describeOwnership()
    expect(described.state).toBe('idle')
    expect(described.handles).toEqual({})
    expect(typeof described.appInstanceId).toBe('string')
    expect(mgr.status().state).toBe('idle')
  })
})
