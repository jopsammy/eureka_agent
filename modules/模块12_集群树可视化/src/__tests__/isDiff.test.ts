/**
 * F701-a-IS · IS-2 增量 VM 测试 B：R1–R10 状态-only 差分（产品 `verifyStateOnly` + 键）
 *
 * 两跑制：
 * - `IS_IMPL=good`（默认）→ 全绿（参考场景满足 R1–R10）。
 * - `IS_IMPL=bad` → 参考场景改为**全量重建**（新 VM/points/rails/placement + fit + 全量渲染）→
 *   必须命中 RF-R2 / RF-R3 / RF-R4 / RF-R5 / RF-R6 / RF-R7。
 *
 * 说明：场景迁移（applyStateOnly）是**测试参考实现**（视图层的期望行为模型），不是产品码；
 * 产品码 = `src/domain/isDelta.verifyStateOnly`（判据）与 `isObjectModel`（键）。
 * P0/P1 不测真实 DOM；`domMutations`/`isoNodeRenders` 由测试场景提供（真实观测归 IS-6）。
 */
import { describe, expect, it } from 'vitest'

import * as iso from '../domain/isObjectModel'
import * as product from '../domain/isDelta'
import type { ClusterStats, ClusterTreeNodeVM, ClusterTreeVM } from '../domain/clusterTree'
import type { SubagentState } from '../domain/state'

const BAD = process.env.IS_IMPL === 'bad'

type P0Node = ClusterTreeNodeVM

const EMPTY_STATS: ClusterStats = {
  total: 0,
  running: 0,
  blocked: 0,
  requested: 0,
  completed: 0,
  terminated: 0,
  unknown: 0
}

const nodeOf = (id: string, parentId: string | null, depth: number, children: string[], state: SubagentState): P0Node => ({
  id,
  parentId,
  depth,
  rootId: 'r',
  role: 'subagent',
  state,
  displayName: id,
  children,
  terminated: false,
  originInputId: null,
  originSource: 'unassigned',
  syntheticContinuation: false,
  newTurn: false
})

function vmOf(nodes: P0Node[]): ClusterTreeVM {
  const stats: ClusterStats = { ...EMPTY_STATS }
  for (const node of nodes) {
    if (node.state === 'requested' || node.state === 'spawning') stats.requested += 1
    else if (node.state === 'running' || node.state === 'settling') stats.running += 1
    else if (node.state === 'blocked') stats.blocked += 1
    else if (node.state === 'succeeded') stats.completed += 1
    else if (node.state === 'failed' || node.state === 'cancelled') stats.terminated += 1
    else stats.unknown += 1
  }
  stats.total = nodes.length
  return { rootId: 'r', nodes: Object.fromEntries(nodes.map((n) => [n.id, n])), order: nodes.map((n) => n.id), stats }
}

const baseVm = (): ClusterTreeVM =>
  vmOf([
    nodeOf('r', null, 0, ['a', 'b'], 'running'),
    nodeOf('a', 'r', 1, ['c'], 'running'),
    nodeOf('c', 'a', 2, [], 'running'),
    nodeOf('b', 'r', 1, [], 'blocked')
  ])

interface Scene extends product.IsSceneSnapshot {
  railGeometry: { to: string; d: string }[]
  railGeometryText: string[]
  labelPlacement: { key: string }
  labelPlacementKey: string
  cameraV: number
  fitCalls: number
  applyCameraCalls: number
  terminalV: number
  touchedNodes: string[]
  domMutations: number
  isoNodeRenders: number
  chromeRenders: number
  layout: { key: string }
  iso: { key: string }
  points: Map<string, { x: number; y: number }>
}

function buildScene(vm: ClusterTreeVM): Scene {
  const sk = iso.structuralKeyOf(vm)
  const points = new Map(vm.order.map((id, i) => [id, { x: i * 24, y: (vm.nodes[id]?.depth ?? 0) * 20 }]))
  const rails = vm.order
    .filter((id) => vm.nodes[id]?.parentId)
    .map((id) => {
      const from = points.get(vm.nodes[id]?.parentId ?? '')
      const to = points.get(id)
      return { to: id, d: `M${from?.x ?? 0},${from?.y ?? 0} L${to?.x ?? 0},${to?.y ?? 0}` }
    })
  return {
    vm,
    layout: { key: sk },
    iso: { key: sk },
    points,
    railGeometry: rails,
    railGeometryText: rails.map((rail) => rail.d),
    labelPlacement: { key: sk },
    labelPlacementKey: sk,
    cameraV: 1,
    fitCalls: 1,
    applyCameraCalls: 1,
    terminalV: 0,
    touchedNodes: [...vm.order],
    domMutations: 0,
    isoNodeRenders: vm.order.length,
    chromeRenders: 0
  }
}

/** 参考实现：状态-only（对象级增量）。 */
function applyStateOnly(prev: Scene, nodeId: string, state: SubagentState): Scene {
  const node = prev.vm.nodes[nodeId]
  if (!node) throw new Error(`missing node ${nodeId}`)

  if (BAD) {
    const nodes = Object.fromEntries(prev.vm.order.map((id) => [id, { ...(prev.vm.nodes[id] as P0Node) }]))
    nodes[nodeId] = { ...(prev.vm.nodes[nodeId] as P0Node), state }
    const nextVm = vmOf(Object.values(nodes) as P0Node[])
    const rebuilt = buildScene(nextVm)
    const sk = iso.structuralKeyOf(nextVm)
    return {
      ...rebuilt,
      labelPlacement: { key: `${sk}#rebuilt` },
      labelPlacementKey: `${sk}#rebuilt`,
      cameraV: prev.cameraV + 1,
      fitCalls: prev.fitCalls + 1,
      applyCameraCalls: prev.applyCameraCalls + 1,
      touchedNodes: [...nextVm.order],
      domMutations: nextVm.order.length * 4,
      isoNodeRenders: nextVm.order.length
    }
  }

  const vm = { ...prev.vm, nodes: { ...prev.vm.nodes, [nodeId]: { ...node, state } } }
  const stats = vmOf(vm.order.map((id) => vm.nodes[id] as P0Node)).stats
  vm.stats = stats
  return {
    ...prev,
    vm,
    touchedNodes: [nodeId],
    domMutations: 3,
    isoNodeRenders: 1
  }
}

const prev = buildScene(baseVm())
const next = applyStateOnly(prev, 'a', 'succeeded')
const dirty = { nodes: ['a'], terminal: false }

const verify = () => product.verifyStateOnly({ prev, next, dirty })

describe('IS-2 增量 VM · R1–R10（产品判据）', () => {
  it('RF-R2 新建节点对象数 ≤ 脏节点数 + 1（R2）', () => {
    expect(verify().violations).not.toContain('R2')
  })

  it('RF-R3 layout 引用不变（R3）', () => {
    expect(verify().violations).not.toContain('R3')
  })

  it('RF-R4 iso/points 引用不变（R4）', () => {
    expect(verify().violations).not.toContain('R4')
  })

  it('RF-R5 railGeometry 引用不变且 d 逐字（R5）', () => {
    expect(verify().violations).not.toContain('R5')
  })

  it('RF-R6 labelPlacementKey 不变、placement 引用不变（R6）', () => {
    expect(verify().violations).not.toContain('R6')
  })

  it('RF-R7 cameraV 不变、fit=0、applyCamera=0（R7）', () => {
    expect(verify().violations).not.toContain('R7')
  })

  it('M-14 非终止状态更新复跑 R1–R10（FC-IS-2.f；不得只用终止）', () => {
    expect(verify().violations).toEqual([])
    expect(verify().checks.R10).toBe(true)
  })

  it('R8/R9/R10：touched 有界、渲染体有界、无终止参与', () => {
    const result = verify()
    expect(result.violations.filter((v) => v.startsWith('R8') || v.startsWith('R9') || v.startsWith('R10'))).toEqual([])
    expect(result.checks.R8).toBe(true)
    expect(result.checks.R9).toBe(true)
    expect(result.checks.R10).toBe(true)
    expect(result.metrics.newObjectCount).toBe(1)
  })

  it('R-缺观测不得静默通过：移除 iso 后必须 missing-observation', () => {
    const incomplete = { ...next } as Scene
    delete (incomplete as Partial<Scene>).iso
    const result = product.verifyStateOnly({ prev, next: incomplete, dirty })
    expect(result.violations).toContain('R4:missing-observation')
  })

  it('终止参与状态-only 判据时必须报错（R10:terminal-in-state-only）', () => {
    const result = product.verifyStateOnly({ prev, next, dirty: { nodes: ['a'], terminal: true } })
    expect(result.violations).toContain('R10:terminal-in-state-only')
  })

  it('统计变化可观测：statsKeyChanged 为 true（running→succeeded）', () => {
    expect(verify().metrics.statsKeyChanged).toBe(true)
    expect(prev.vm.stats.running).toBe(3)
    expect(next.vm.stats.running).toBe(2)
    expect(next.vm.stats.completed).toBe(1)
  })
})
