/**
 * R0-2（W1-β / G0）红基线：H3=D / CORE-C1 因果原点（originInputId / originSource /
 * syntheticContinuation / newTurn）。
 *
 * 契约真相源：test_reports/f27/v10_3_contract/contract.md §2.1、fixtures.json：
 *   F-CORE-C1-ORIGIN-INHERIT-01 / F-CORE-C1-MISSING-UNASSIGNED-01 /
 *   F-CORE-C1-ROOT-SYNTH-01 / F-CORE-C1-ROOT-SYNTH-NEW-TURN-NEG-01
 *
 * 纪律：
 * - 只读消费生产 `buildClusterTree`；不改生产代码、不修改既有测试期望。
 * - RED = 契约期望 vs 当前实现（当前 VM 无 origin 字段 → AssertionError）。
 * - GREEN 对照 = 同一组断言跑「本地契约合规夹具」，证明断言可被满足（非恒真）。
 * - 每条用例名前缀 R0RED-（红）/ R0GREEN-（对照）。
 */
import { describe, expect, it } from 'vitest'

import {
  buildClusterTree,
  type BuildClusterTreeInput,
  type ClusterTreeVM
} from '@renderer/services/subagent/clusterTree'

/** 契约建议的新输入面（R0-1 §2.1.1 迁移路径）：rootInputId + root synthetic 标记。 */
type ProposedC1Input = BuildClusterTreeInput & {
  rootInputId?: string | null
  rootSyntheticContinuation?: boolean
}

/** 以契约建议输入构建（生产当前忽略这两个附加字段 → 输出缺 origin 字段）。 */
const build = (input: ProposedC1Input): ClusterTreeVM => buildClusterTree(input)

const looseNodes = (vm: ClusterTreeVM): Record<string, Record<string, unknown>> =>
  vm.nodes as unknown as Record<string, Record<string, unknown>>

// ============ 断言组（RED 与 GREEN 共用——证明非恒真） ============

function assertOriginInherit(vm: Pick<ClusterTreeVM, 'nodes'>): void {
  const nodes = looseNodes(vm as ClusterTreeVM)
  expect(nodes.ses_root.originInputId, 'F-CORE-C1-ORIGIN-INHERIT-01 root origin').toBe('msg_root_001')
  expect(nodes.ses_child_a.originInputId, 'F-CORE-C1-ORIGIN-INHERIT-01 child a 继承原点').toBe('msg_root_001')
  expect(nodes.ses_child_b.originInputId, 'F-CORE-C1-ORIGIN-INHERIT-01 child b 后代继承原点').toBe('msg_root_001')
  expect(nodes.ses_root.originSource).toBe('root_input')
  expect(nodes.ses_child_a.originSource).toBe('spawn_inherited')
  expect(nodes.ses_child_b.originSource).toBe('spawn_inherited')
  expect(nodes.ses_child_a.newTurn, '子节点不开启新回合').toBe(false)
  expect(nodes.ses_child_b.newTurn, '后代不开启新回合').toBe(false)
  expect(nodes.ses_child_a, 'R-05：禁 turnKey 存储键').not.toHaveProperty('turnKey')
}

function assertMissingUnassigned(vm: Pick<ClusterTreeVM, 'nodes'>): void {
  const nodes = looseNodes(vm as ClusterTreeVM)
  expect(nodes.ses_root.originInputId, 'F-CORE-C1-MISSING-UNASSIGNED-01 无证据必须显式 null').toBeNull()
  expect(nodes.ses_child_a.originInputId).toBeNull()
  expect(nodes.ses_root.originSource).toBe('unassigned')
  expect(nodes.ses_child_a.originSource).toBe('unassigned')
}

function assertRootSynthetic(vm: Pick<ClusterTreeVM, 'nodes'>): void {
  const nodes = looseNodes(vm as ClusterTreeVM)
  expect(nodes.ses_root.originInputId, 'F-CORE-C1-ROOT-SYNTH-01 synthetic 继承原点').toBe('msg_root_001')
  expect(nodes.ses_root.originSource).toBe('synthetic_inherited')
  expect(nodes.ses_root.syntheticContinuation, '仅 root 自身可标 synthetic').toBe(true)
  expect(nodes.ses_root.newTurn, 'synthetic continuation 不得算新回合').toBe(false)
  expect(nodes.ses_child_a.syntheticContinuation, '子节点不得标 synthetic（H4=A）').toBe(false)
  expect(nodes.ses_child_a.originSource).toBe('spawn_inherited')
}

function assertRootSyntheticKeepsOrigin(vm: Pick<ClusterTreeVM, 'nodes'>): void {
  const nodes = looseNodes(vm as ClusterTreeVM)
  expect(
    nodes.ses_root.originInputId,
    'F-CORE-C1-ROOT-SYNTH-NEW-TURN-NEG-01：synthetic 不得新建原点（R-10）'
  ).toBe('msg_root_001')
  expect(nodes.ses_root.newTurn, 'R-10：synthetic 不得 newTurn=true').toBe(false)
}

// ============ 生产输入（fixture 对齐） ============

const SPAWN_NODES: BuildClusterTreeInput['nodes'] = [
  { id: 'ses_root', parentId: null, displayName: '主会话' },
  { id: 'ses_child_a', parentId: 'ses_root', displayName: '子甲' },
  { id: 'ses_child_b', parentId: 'ses_child_a', displayName: '孙乙' }
]

const makeOriginVm = (): ClusterTreeVM =>
  build({
    rootId: 'ses_root',
    rootInputId: 'msg_root_001',
    nodes: SPAWN_NODES,
    stateOf: () => 'running'
  })

const makeMissingVm = (): ClusterTreeVM =>
  build({
    rootId: 'ses_root',
    rootInputId: null,
    nodes: SPAWN_NODES,
    stateOf: () => 'running'
  })

const makeSyntheticVm = (): ClusterTreeVM =>
  build({
    rootId: 'ses_root',
    rootInputId: 'msg_root_001',
    rootSyntheticContinuation: true,
    nodes: SPAWN_NODES,
    stateOf: () => 'running'
  })

// ============ 本地契约合规夹具（GREEN 对照） ============

const COMPLIANT_ORIGIN_VM = {
  nodes: {
    ses_root: { originInputId: 'msg_root_001', originSource: 'root_input', syntheticContinuation: false, newTurn: true },
    ses_child_a: { originInputId: 'msg_root_001', originSource: 'spawn_inherited', syntheticContinuation: false, newTurn: false },
    ses_child_b: { originInputId: 'msg_root_001', originSource: 'spawn_inherited', syntheticContinuation: false, newTurn: false }
  }
}

const COMPLIANT_MISSING_VM = {
  nodes: {
    ses_root: { originInputId: null, originSource: 'unassigned', syntheticContinuation: false, newTurn: false },
    ses_child_a: { originInputId: null, originSource: 'unassigned', syntheticContinuation: false, newTurn: false }
  }
}

const COMPLIANT_SYNTHETIC_VM = {
  nodes: {
    ses_root: { originInputId: 'msg_root_001', originSource: 'synthetic_inherited', syntheticContinuation: true, newTurn: false },
    ses_child_a: { originInputId: 'msg_root_001', originSource: 'spawn_inherited', syntheticContinuation: false, newTurn: false }
  }
}

describe('R0-2 红基线：CORE-C1 / H3=D 因果原点', () => {
  it('R0RED-CORE-C1-01 F-CORE-C1-ORIGIN-INHERIT-01：父子节点均须继承根用户输入原点', () => {
    assertOriginInherit(makeOriginVm())
  })

  it('R0RED-CORE-C1-02 F-CORE-C1-MISSING-UNASSIGNED-01：无根输入证据须 null + unassigned（不得伪造）', () => {
    assertMissingUnassigned(makeMissingVm())
  })

  it('R0RED-CORE-C1-03 F-CORE-C1-ROOT-SYNTH-01：root synthetic 继承原点 + syntheticContinuation + 非新回合', () => {
    assertRootSynthetic(makeSyntheticVm())
  })

  it('R0RED-CORE-C1-04 F-CORE-C1-ROOT-SYNTH-NEW-TURN-NEG-01：root synthetic 不得新建原点/新回合', () => {
    assertRootSyntheticKeepsOrigin(makeSyntheticVm())
  })
})

describe('GREEN 对照：同一断言组 + 本地契约合规夹具（判据可满足）', () => {
  it('R0GREEN-CORE-C1-01 原点继承断言可满足', () => {
    assertOriginInherit(COMPLIANT_ORIGIN_VM as unknown as ClusterTreeVM)
  })

  it('R0GREEN-CORE-C1-02 缺失 unassigned 断言可满足', () => {
    assertMissingUnassigned(COMPLIANT_MISSING_VM as unknown as ClusterTreeVM)
  })

  it('R0GREEN-CORE-C1-03 root synthetic 断言可满足', () => {
    assertRootSynthetic(COMPLIANT_SYNTHETIC_VM as unknown as ClusterTreeVM)
  })

  it('R0GREEN-CORE-C1-04 synthetic 保持原点断言可满足', () => {
    assertRootSyntheticKeepsOrigin(COMPLIANT_SYNTHETIC_VM as unknown as ClusterTreeVM)
  })
})
