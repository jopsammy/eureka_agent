/**
 * f27 W1-β / G3 / R3-2 叶：治理族归一/聚合 VM 单测（C4 契约）。
 *
 * 契约来源：
 * - test_reports/f27/v10_3_contract/m13/contract.md §4 C4（三族 / unknown 单列 / 主树零治理）、§5 H3
 * - test_reports/f27/redesign/v10.3-frozen/NOTES.md §6（治理 dock：4 字段、3 族、只读、主画布 `[data-gov-node]=0`）
 * - 计划 = .trae/documents/20261024_模块0_R2R3终止与回合治理批.md §2.1 R3-2
 *
 * 红先证（AGENTS §4.13 两跑制）：
 * - 本文件先于 `governanceGroup.ts` 落盘并跑红（模块缺失 ⇒ 采集期失败，日志
 *   test_reports/f27/r2r3/g3/r3_2/red_*.log）；
 * - 实现后 GREEN 全量（green_*.log）；文件内保留 RED 反事实用例（同 clusterTree.test 风格）。
 *
 * 纪律：unknown 绝不回退 homura；主树零治理节点；纯函数（不改输入 VM、不新增状态源）。
 */
import { describe, expect, it } from 'vitest'

import { buildClusterTree, type ClusterTreeSourceNode, type ClusterTreeVM } from '../domain/clusterTree'
import {
  buildGovernanceGroupVM,
  GOVERNANCE_FAMILIES,
  governanceFamilyOf,
  normalizeGovernanceType,
  type GovernanceFamily,
  type GovernanceGroupVMResult
} from '../domain/governanceGroup'
import type { SubagentState } from '../domain/state'

// ============ 样例装置 ============

const IDENTITIES: Record<string, unknown> = {
  main: undefined,
  g1: { governance_type: 'geass' },
  g1a: { governance_type: 'Geass' }, // 治理节点嵌套一层（relDepth 1）
  g1b: { kind: 'task' }, // 治理后代中的业务节点：从主树剔除，但不是治理成员
  h1: { governance_type: 'homura' },
  n1: { governance_type: 'GN-004' },
  u1: { source: 'governance' }, // 无 governance_type：unknown，绝不归 Homura
  w1: { kind: 'task' },
  d1: {} // 无身份记录：非治理
}

const STATE: Record<string, SubagentState> = {
  main: 'running',
  g1: 'running',
  g1a: 'blocked',
  g1b: 'succeeded',
  h1: 'succeeded',
  n1: 'failed',
  u1: 'unknown',
  w1: 'running',
  d1: 'succeeded'
}

const NODES: ClusterTreeSourceNode[] = [
  { id: 'main', parentId: null, displayName: '主会话' },
  { id: 'g1', parentId: 'main', displayName: 'Geass', identity: IDENTITIES.g1 },
  { id: 'g1a', parentId: 'g1', displayName: 'Geass 子', identity: IDENTITIES.g1a },
  { id: 'g1b', parentId: 'g1a', displayName: '业务后代', identity: IDENTITIES.g1b },
  { id: 'h1', parentId: 'main', displayName: 'Homura', identity: IDENTITIES.h1 },
  { id: 'n1', parentId: 'main', displayName: 'GN-004', identity: IDENTITIES.n1 },
  { id: 'u1', parentId: 'main', displayName: '未标注治理', identity: IDENTITIES.u1 },
  { id: 'w1', parentId: 'main', displayName: 'worker', identity: IDENTITIES.w1 },
  { id: 'd1', parentId: 'main', displayName: '无名节点', identity: IDENTITIES.d1 }
]

const buildFixture = (): ClusterTreeVM =>
  buildClusterTree({ rootId: 'main', nodes: NODES, stateOf: (id: string) => STATE[id] })

const buildResult = (
  vm: ClusterTreeVM,
  opts: Partial<{ classify: (id: string) => GovernanceFamily | null | undefined }> = {}
): GovernanceGroupVMResult =>
  buildGovernanceGroupVM({
    vm,
    identityOf: (id: string) => IDENTITIES[id],
    ...opts
  })

const groupOf = (r: GovernanceGroupVMResult, family: GovernanceFamily) => {
  const g = r.groups.find((x: any) => x.family === family)
  if (!g) throw new Error(`缺少族 ${family}`)
  return g
}

/** 独立复算 main.stats（子会话口径；不依赖实现内部）。 */
const recomputeMainStats = (main: ClusterTreeVM) => {
  const stats = { total: 0, running: 0, blocked: 0, requested: 0, completed: 0, terminated: 0, unknown: 0 }
  for (const id of main.order) {
    if (id === main.rootId) continue
    stats.total += 1
    const state = main.nodes[id].state
    if (state === 'spawning' || state === 'running' || state === 'settling') stats.running += 1
    else if (state === 'blocked') stats.blocked += 1
    else if (state === 'succeeded') stats.completed += 1
    else if (state === 'failed' || state === 'cancelled') stats.terminated += 1
    else if (state === 'unknown') stats.unknown += 1
    else stats.requested += 1
  }
  return stats
}

// ============ 1. 治理类型归一 ============

describe('normalizeGovernanceType（族归一；不可识别 → unknown）', () => {
  it('已识别族：大小写/分隔符归一', () => {
    const cases: Array<[unknown, GovernanceFamily]> = [
      ['geass', 'geass'],
      ['Geass', 'geass'],
      ['homura', 'homura'],
      ['Homura', 'homura'],
      ['gn004', 'gn004'],
      ['GN-004', 'gn004'],
      ['gn_004', 'gn004'],
      [' GN004 ', 'gn004']
    ]
    for (const [raw, family] of cases) {
      expect(normalizeGovernanceType(raw)).toBe(family)
    }
  })

  it('不可识别 / 缺失 → unknown（不冒充任何已知族）', () => {
    for (const raw of ['unknown', '', null, undefined, 'foo', 123, {}, []]) {
      expect(normalizeGovernanceType(raw)).toBe('unknown')
    }
  })

  it('固定四族顺序（空族也占位，便于稳定 UI）', () => {
    expect(GOVERNANCE_FAMILIES).toEqual(['geass', 'homura', 'gn004', 'unknown'])
  })
})

// ============ 2. 治理成员判定与族判定（role 只判成员、不推断族） ============

describe('governanceFamilyOf（显式 governance_type 优先；role 仅判成员）', () => {
  it('显式 governance_type / governanceType → 对应族', () => {
    expect(governanceFamilyOf({ governance_type: 'geass' })).toBe('geass')
    expect(governanceFamilyOf({ governanceType: 'homura' })).toBe('homura')
    expect(governanceFamilyOf({ governance_type: 'gn_004' })).toBe('gn004')
    expect(governanceFamilyOf({ governance_type: 'GN-004' })).toBe('gn004')
  })

  it('source=governance 但无 governance_type → unknown（绝不回退 homura）', () => {
    expect(governanceFamilyOf({ source: 'governance' })).toBe('unknown')
    expect(governanceFamilyOf({ source: 'governance' })).not.toBe('homura')
  })

  it('role 可判治理成员，但不得用 role 推断族（governor → unknown）', () => {
    expect(governanceFamilyOf({ role: 'governor', authority: 'advisory', origin: 'governance' })).toBe('unknown')
    expect(governanceFamilyOf({ role: 'reviewer', authority: 'advisory', origin: 'governance' })).toBe('unknown')
  })

  it('非治理 / 非对象 / 缺失 → null', () => {
    expect(governanceFamilyOf({ kind: 'task' })).toBeNull()
    expect(governanceFamilyOf({ role: 'worker', authority: 'none', origin: 'subagent' })).toBeNull()
    expect(governanceFamilyOf({})).toBeNull()
    expect(governanceFamilyOf(null)).toBeNull()
    expect(governanceFamilyOf(undefined)).toBeNull()
    expect(governanceFamilyOf('governance')).toBeNull()
  })
})

// ============ 3. 三族聚合 + abs/rel 深度 ============

describe('三族聚合（geass / homura / gn004 / unknown）', () => {
  it('族成员数 / absDepth / relDepth（含治理节点嵌套一层 → relDepth 1）', () => {
    const r = buildResult(buildFixture())

    expect(r.groups.map((g: any) => g.family)).toEqual(['geass', 'homura', 'gn004', 'unknown'])

    const geass = groupOf(r, 'geass')
    expect(geass.count).toBe(2)
    expect(geass.members.map((m: any) => m.id)).toEqual(['g1', 'g1a'])
    expect(geass.minAbsDepth).toBe(1)
    expect(geass.maxAbsDepth).toBe(2)
    expect(geass.members.map((m: any) => m.absDepth)).toEqual([1, 2])
    expect(geass.members.map((m: any) => m.relDepth)).toEqual([0, 1])

    const homura = groupOf(r, 'homura')
    expect(homura.count).toBe(1)
    expect(homura.members.map((m: any) => [m.id, m.absDepth, m.relDepth])).toEqual([['h1', 1, 0]])

    const gn004 = groupOf(r, 'gn004')
    expect(gn004.count).toBe(1)
    expect(gn004.members.map((m: any) => [m.id, m.absDepth, m.relDepth])).toEqual([['n1', 1, 0]])

    const unknown = groupOf(r, 'unknown')
    expect(unknown.count).toBe(1)
    expect(unknown.members.map((m: any) => m.id)).toEqual(['u1'])
    expect(unknown.members[0].relDepth).toBe(0)
  })

  it('成员字段完整（id/family/parentId/state/displayName/governanceType/abs-rel 深度）', () => {
    const r = buildResult(buildFixture())
    const g1a = r.members.find((m: any) => m.id === 'g1a')!
    expect(g1a).toEqual({
      id: 'g1a',
      family: 'geass',
      entry: 'nested',
      absDepth: 2,
      relDepth: 1,
      parentId: 'g1',
      state: 'blocked',
      displayName: 'Geass 子',
      governanceType: 'Geass'
    })
    const u1 = r.members.find((m: any) => m.id === 'u1')!
    expect(u1.governanceType).toBeNull() // 无 governance_type 显式字段
  })

  it('族内排序：absDepth 升序、同深度按 vm.order 稳定；空族 count=0', () => {
    const vm = buildFixture()
    const r = buildResult(vm)
    expect(r.members.map((m: any) => m.id)).toEqual(['g1', 'h1', 'n1', 'u1', 'g1a'])
    const empty = buildGovernanceGroupVM({ vm: buildClusterTree({ rootId: 'main', nodes: [{ id: 'main', parentId: null }] }) })
    expect(empty.groups.map((g: any) => [g.family, g.count, g.minAbsDepth, g.maxAbsDepth])).toEqual([
      ['geass', 0, null, null],
      ['homura', 0, null, null],
      ['gn004', 0, null, null],
      ['unknown', 0, null, null]
    ])
    expect(empty.members).toEqual([])
    expect(empty.governanceIds).toEqual([])
    expect(empty.unknownFamilyIds).toEqual([])
  })
})

// ============ 4. unknown 单列、绝不归 Homura ============

describe('unknown 单列（C4：unknown 不归 Homura）', () => {
  it('source=governance 无 governance_type → unknown 族；homura.count=0；unknownFamilyIds 含该 id', () => {
    // 独立夹具：仅一个 source=governance 且无 governance_type 的节点（无显式 homura 干扰）。
    const identityOf = (id: string): unknown => (id === 'u1' ? { source: 'governance' } : undefined)
    const vm = buildClusterTree({
      rootId: 'main',
      nodes: [
        { id: 'main', parentId: null, displayName: '主会话' },
        { id: 'u1', parentId: 'main', displayName: '未标注治理', identity: identityOf('u1') }
      ],
      stateOf: () => 'running'
    })
    const r = buildGovernanceGroupVM({ vm, identityOf })
    const u1 = r.members.find((m: any) => m.id === 'u1')!
    expect(u1.family).toBe('unknown')
    expect(groupOf(r, 'homura').count).toBe(0)
    expect(groupOf(r, 'homura').members).toEqual([])
    expect(r.unknownFamilyIds).toEqual(['u1'])
    // unknownFamilyIds 只能来自 unknown 族（不并入 homura）
    const homuraIds = new Set(groupOf(r, 'homura').members.map((m: any) => m.id))
    for (const id of r.unknownFamilyIds) expect(homuraIds.has(id)).toBe(false)
  })

  it('主夹具：homura 只来自显式 governance_type=homura（u1 不并入）', () => {
    const r = buildResult(buildFixture())
    expect(groupOf(r, 'homura').members.map((m: any) => m.id)).toEqual(['h1'])
    expect(groupOf(r, 'homura').members.some((m: any) => m.id === 'u1')).toBe(false)
  })
})

// ============ 5. 主树零治理节点 + stats 复算 ============

describe('主树零治理节点（partitionClusterTree 派生）', () => {
  it('main.nodes 无治理 id；业务节点保留；stats 与剔除后复算一致；governanceIds 覆盖治理+后代', () => {
    const vm = buildFixture()
    const r = buildResult(vm)
    const govSet = new Set(r.governanceIds)

    // 治理 id 覆盖：治理族成员 + 治理节点的后代（g1b）
    expect([...r.governanceIds].sort()).toEqual(['g1', 'g1a', 'g1b', 'h1', 'n1', 'u1'])
    expect(govSet.has('g1b')).toBe(true) // 后代覆盖（虽非治理成员）

    // 主树零治理节点
    expect(Object.values(r.main.nodes).some((node: any) => govSet.has(node.id))).toBe(false)
    expect(Object.keys(r.main.nodes).sort()).toEqual(['d1', 'main', 'w1'])
    expect(r.main.nodes['main'].children).toEqual(['w1', 'd1'])

    // 业务节点保留且统计可复算
    expect(r.main.nodes['w1'].state).toBe('running')
    expect(r.main.nodes['d1'].state).toBe('succeeded')
    expect(r.main.stats).toEqual(recomputeMainStats(r.main))
    expect(r.main.stats).toEqual({ total: 2, running: 1, blocked: 0, requested: 0, completed: 1, terminated: 0, unknown: 0 })

    // 根永不剔除
    expect(r.main.nodes['main']).toBeTruthy()
    expect(r.main.rootId).toBe('main')
  })

  it('纯函数：不改输入 VM；同输入重复调用深等（不新增状态源）', () => {
    const vm = buildFixture()
    const before = JSON.stringify(vm)
    const r1 = buildResult(vm)
    const r2 = buildResult(vm)
    expect(r1).toEqual(r2)
    expect(JSON.stringify(vm)).toBe(before)
    expect(r1.main).not.toBe(vm) // 有治理节点时必须产出剔除后的新 VM
  })
})

// ============ 6. 非治理节点不误判 ============

describe('非治理节点不误判（worker / 无名 unknown 不进 groups）', () => {
  it('普通 worker / 缺省身份 → 不在 members / governanceIds', () => {
    const r = buildResult(buildFixture())
    const memberIds = new Set(r.members.map((m: any) => m.id))
    for (const id of ['w1', 'd1', 'main']) {
      expect(memberIds.has(id)).toBe(false)
      expect(r.governanceIds).not.toContain(id)
    }
    // 全部成员都是治理族成员（family 值域封闭）
    for (const m of r.members) expect(GOVERNANCE_FAMILIES).toContain(m.family)
  })
})

// ============ 7. classify 覆盖优先 ============

describe('classify 显式覆盖（优先于 identityOf）', () => {
  it('classify 返回族 → 覆盖 identity；返回 null → 非治理（即使 identity 是治理）', () => {
    // w1 本是 worker → classify 强制 geass
    const forced = buildResult(buildFixture(), { classify: (id: string) => (id === 'w1' ? 'geass' : undefined) })
    const w1 = forced.members.find((m: any) => m.id === 'w1')!
    expect(w1.family).toBe('geass')
    expect(groupOf(forced, 'geass').members.map((m: any) => m.id)).toContain('w1')
    expect(forced.governanceIds).toContain('w1')

    // g1 本是 geass → classify 返回 null 覆盖为非治理
    const cleared = buildResult(buildFixture(), { classify: (id: string) => (id === 'g1' ? null : undefined) })
    expect(cleared.members.some((m: any) => m.id === 'g1')).toBe(false)
    expect(Object.keys(cleared.main.nodes)).toContain('g1')
    expect(cleared.governanceIds).not.toContain('g1')
  })

  it('未提供 classify → identityOf 生效（回落路径）', () => {
    const r = buildGovernanceGroupVM({ vm: buildFixture(), identityOf: (id: string) => IDENTITIES[id] })
    expect(groupOf(r, 'geass').count).toBe(2)
    expect(groupOf(r, 'homura').count).toBe(1)
  })

  it('classify 恒返回 undefined = 全部非治理（覆盖优先，不回落 identityOf）', () => {
    const r = buildResult(buildFixture(), { classify: () => undefined })
    expect(r.members).toEqual([])
    expect(r.governanceIds).toEqual([])
    expect(Object.keys(r.main.nodes).sort()).toEqual(Object.keys(buildFixture().nodes).sort())
  })
})

// ============ 8. 红先证：RED 反事实（非恒真证明） ============

describe('红先证（RED 反事实两跑 · 非恒真证明）', () => {
  it('RED-unknown-family：unknown 归 Homura 的反事实断言必须抛', () => {
    const r = buildResult(buildFixture())
    const u1 = r.members.find((m: any) => m.id === 'u1')!
    expect(u1.family).toBe('unknown') // GREEN 前置（同一观测量）
    expect(() => expect(u1.family).toBe('homura')).toThrow()
    expect(groupOf(r, 'homura').count).toBe(1) // 仅 h1（显式 homura）
    expect(() => expect(groupOf(r, 'homura').count).toBe(2)).toThrow()
  })

  it('RED-main-zero-gov：主树含治理 id 的反事实断言必须抛', () => {
    const r = buildResult(buildFixture())
    const govSet = new Set(r.governanceIds)
    expect(Object.values(r.main.nodes).some((node: any) => govSet.has(node.id))).toBe(false) // GREEN 前置
    expect(() => expect(Object.values(r.main.nodes).some((node: any) => govSet.has(node.id))).toBe(true)).toThrow()
  })

  it('RED-rel-depth：relDepth 差值判据非恒真（反事实期望 0 必抛）', () => {
    const r = buildResult(buildFixture())
    const g1a = r.members.find((m: any) => m.id === 'g1a')!
    expect(g1a.relDepth).toBe(1)
    expect(() => expect(g1a.relDepth).toBe(0)).toThrow()
  })

  it('RED-normalize：族归一判据非恒真（反事实期望 geass 必抛）', () => {
    expect(normalizeGovernanceType('GN-004')).toBe('gn004')
    expect(() => expect(normalizeGovernanceType('GN-004')).toBe('geass')).toThrow()
  })
})

// ============ 9. 器械自检（观测对象存在性） ============

describe('器械自检（观测动作发生性断言）', () => {
  it('被测模块导出齐备且夹具确实含治理节点（观测对象非空）', () => {
    for (const fn of [normalizeGovernanceType, governanceFamilyOf, buildGovernanceGroupVM]) {
      expect(typeof fn).toBe('function')
    }
    expect(Array.isArray(GOVERNANCE_FAMILIES)).toBe(true)
    const vm = buildFixture()
    const r = buildResult(vm)
    expect(r.members.length).toBeGreaterThan(0) // 防「零命中冒充绿」
    expect(r.governanceIds.length).toBeGreaterThan(0)
    expect(vm.nodes['g1']).toBeTruthy()
  })
})
