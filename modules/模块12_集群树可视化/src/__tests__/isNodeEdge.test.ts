/**
 * F701-a-IS · IS-3 节点/边（rails）增量 **参考桩**（P0）。
 *
 * 性质（必读）：测试桩，不是产品实现；不进入生产 import；不证明产品已增量。
 * 判据：对象引用复用、rails 几何不重建、状态-only 只改属性、结构变更**只在** structuralKey 变化时发生。
 *
 * 两跑制：
 * - `IS_IMPL=good`（默认）→ 全绿；
 * - `IS_IMPL=bad` → 全量重建节点对象 + 重拼 rails → 必须命中 RF-N1 / RF-N2。
 *
 * 依据：`test_reports/f701a/is/node_edge/design.md`；产品事实只读自
 *       `src/view/ClusterTreeCanvas.tsx`（`railGeometry` 按 structuralKey 缓存）与 `src/domain/structureState.ts`。
 */
import { describe, expect, it } from 'vitest'

import type { ClusterTreeNodeVM, ClusterTreeVM } from '../domain/clusterTree'
import type { SubagentState } from '../domain/state'

const BAD = process.env.IS_IMPL === 'bad'

type P0Node = ClusterTreeNodeVM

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

const vmOf = (nodes: P0Node[], rootId = 'r'): ClusterTreeVM => ({
  rootId,
  nodes: Object.fromEntries(nodes.map((n) => [n.id, n])),
  order: nodes.map((n) => n.id),
  stats: { total: nodes.length, running: 1, blocked: 0, requested: 0, completed: 2, terminated: 0, unknown: 0 }
})

const baseVm = (): ClusterTreeVM =>
  vmOf([
    nodeOf('r', null, 0, ['a', 'b'], 'running'),
    nodeOf('a', 'r', 1, ['c'], 'running'),
    nodeOf('c', 'a', 2, [], 'succeeded'),
    nodeOf('b', 'r', 1, [], 'succeeded')
  ])

const structuralKeyOf = (vm: ClusterTreeVM): string =>
  [vm.rootId, vm.order.join(','), ...vm.order.map((id) => {
    const n = vm.nodes[id]
    return n ? `${id}|${n.parentId ?? ''}|${n.depth}|${n.children.join('.')}` : `${id}|∅`
  })].join(';')

interface RailGeom {
  to: string
  d: string
}

interface Scene3 {
  vm: ClusterTreeVM
  structuralKey: string
  layout: { key: string }
  iso: { key: string }
  points: Map<string, { x: number; y: number }>
  railGeometry: RailGeom[]
  railBucket: Record<string, string>
  railRebuilds: number
  layoutRebuilds: number
  nodeRenders: number
  touchedNodes: string[]
  chromeRenders: number
}

function buildScene3(vm: ClusterTreeVM): Scene3 {
  const sk = structuralKeyOf(vm)
  const points = new Map(vm.order.map((id, i) => [id, { x: i * 20, y: (vm.nodes[id]?.depth ?? 0) * 16 }]))
  return {
    vm,
    structuralKey: sk,
    layout: { key: sk },
    iso: { key: sk },
    points,
    railGeometry: vm.order
      .filter((id) => vm.nodes[id]?.parentId)
      .map((id) => {
        const from = points.get(vm.nodes[id]?.parentId ?? '')
        const to = points.get(id)
        return { to: id, d: `M${from?.x ?? 0},${from?.y ?? 0} L${to?.x ?? 0},${to?.y ?? 0}` }
      }),
    railBucket: Object.fromEntries(vm.order.map((id) => [id, vm.nodes[id]?.state ?? 'unknown'])),
    railRebuilds: 1,
    layoutRebuilds: 1,
    nodeRenders: vm.order.length,
    touchedNodes: [],
    chromeRenders: 0
  }
}

function rebuildAll(prev: Scene3, nextVm: ClusterTreeVM): Scene3 {
  const fresh = buildScene3(nextVm)
  return {
    ...fresh,
    railRebuilds: prev.railRebuilds + 1,
    layoutRebuilds: prev.layoutRebuilds + 1,
    nodeRenders: nextVm.order.length,
    touchedNodes: [...nextVm.order]
  }
}

/** 状态-only：复用未变化节点与 rails 几何，只改 bucket。 */
function applyStateOnly(prev: Scene3, nodeId: string, state: SubagentState): Scene3 {
  if (BAD) {
    const nodes = Object.fromEntries(prev.vm.order.map((id) => [id, { ...(prev.vm.nodes[id] as P0Node) }]))
    nodes[nodeId] = { ...(prev.vm.nodes[nodeId] as P0Node), state }
    return rebuildAll(prev, vmOf(Object.values(nodes) as P0Node[]))
  }
  return {
    ...prev,
    vm: { ...prev.vm, nodes: { ...prev.vm.nodes, [nodeId]: { ...(prev.vm.nodes[nodeId] as P0Node), state } } },
    railBucket: { ...prev.railBucket, [nodeId]: state },
    nodeRenders: 1,
    touchedNodes: [nodeId]
  }
}

/** 结构变更：仅当 structuralKey 变化才重算 layout/iso/points/rails；未变化节点对象复用。 */
function applyStructural(prev: Scene3, nextVm: ClusterTreeVM): Scene3 {
  const nextKey = structuralKeyOf(nextVm)
  if (nextKey === prev.structuralKey) {
    // 不是结构变更：必须走状态路径（不得伪装成结构提交）
    return { ...prev, vm: nextVm, touchedNodes: [] }
  }
  if (BAD) return rebuildAll(prev, nextVm)
  const nodes = Object.fromEntries(
    nextVm.order.map((id) => {
      const before = prev.vm.nodes[id]
      const after = nextVm.nodes[id] as P0Node
      const same =
        before &&
        before.state === after.state &&
        before.displayName === after.displayName &&
        before.terminated === after.terminated &&
        before.parentId === after.parentId &&
        before.depth === after.depth &&
        before.children.join(',') === after.children.join(',')
      return [id, same ? before : after]
    })
  )
  const vm = { ...nextVm, nodes }
  const scene = buildScene3(vm)
  return {
    ...scene,
    railRebuilds: prev.railRebuilds + 1,
    layoutRebuilds: prev.layoutRebuilds + 1,
    touchedNodes: nextVm.order.filter((id) => prev.vm.nodes[id] !== vm.nodes[id]),
    nodeRenders: nextVm.order.filter((id) => prev.vm.nodes[id] !== vm.nodes[id]).length
  }
}

const reusedNodeCount = (prev: Scene3, next: Scene3): number =>
  next.vm.order.filter((id) => prev.vm.nodes[id] === next.vm.nodes[id]).length

describe('IS-3 节点/边增量（P0 参考桩）', () => {
  it('RF-N1 未变化节点对象引用复用（复用数 = N − 脏节点数）', () => {
    const prev = buildScene3(baseVm())
    const next = applyStateOnly(prev, 'a', 'failed')
    expect(reusedNodeCount(prev, next)).toBe(prev.vm.order.length - 1)
  })

  it('RF-N2 rails 几何引用复用、d 逐字、状态-only 不重拼（R5 邻域 / FC-IS-3.b）', () => {
    const prev = buildScene3(baseVm())
    const next = applyStateOnly(prev, 'a', 'failed')
    expect(next.railGeometry).toBe(prev.railGeometry)
    expect(next.railRebuilds).toBe(prev.railRebuilds)
    expect(next.railGeometry.map((r) => r.d)).toEqual(prev.railGeometry.map((r) => r.d))
  })

  it('N-3 状态-only 只改属性/bucket，不改几何（FC-IS-3.c）', () => {
    const prev = buildScene3(baseVm())
    const next = applyStateOnly(prev, 'c', 'failed')
    expect(next.railBucket.c).toBe('failed')
    expect(next.railGeometry).toBe(prev.railGeometry)
    expect(next.points).toBe(prev.points)
    expect(next.layout).toBe(prev.layout)
    expect(next.iso).toBe(prev.iso)
  })

  it('N-4 结构变更只在 structuralKey 变化时重算；同类输入不得伪装结构提交（FC-IS-3.d）', () => {
    const prev = buildScene3(baseVm())
    // 同 structuralKey（仅状态变化）→ 不得触发 layout/iso/rails 重算
    const sameStructure = { ...baseVm() }
    sameStructure.nodes.a = { ...(sameStructure.nodes.a as P0Node), state: 'failed' }
    const same = applyStructural(prev, sameStructure)
    expect(same.layoutRebuilds).toBe(prev.layoutRebuilds)
    expect(same.railRebuilds).toBe(prev.railRebuilds)

    // 真结构变更（reparent c → b）→ 必须重算
    const reparented = baseVm()
    reparented.nodes.c = { ...(reparented.nodes.c as P0Node), parentId: 'b', depth: 2 }
    reparented.nodes.a = { ...(reparented.nodes.a as P0Node), children: [] }
    reparented.nodes.b = { ...(reparented.nodes.b as P0Node), children: ['c'] }
    const changed = applyStructural(prev, reparented)
    expect(changed.layoutRebuilds).toBe(prev.layoutRebuilds + 1)
    expect(changed.railRebuilds).toBe(prev.railRebuilds + 1)
    // 未变化节点仍复用（r 的字段未变 → 必须复用旧对象）
    expect(reusedNodeCount(prev, changed)).toBeGreaterThanOrEqual(1)
  })

  it('N-5 节点渲染体计数 ≤ 脏节点 + 可见 chrome（FC-IS-3.e）', () => {
    const prev = buildScene3(baseVm())
    const next = applyStateOnly(prev, 'b', 'succeeded')
    expect(next.nodeRenders).toBeLessThanOrEqual(1 + next.chromeRenders)
  })

  it('N-6 换根不复用旧树对象；新增/删除清理边与选中引用（FC-IS-3.b/3.d）', () => {
    const prev = buildScene3(baseVm())
    const otherRoot = vmOf([nodeOf('r2', null, 0, [], 'running')], 'r2')
    const next = applyStructural(prev, otherRoot)
    expect(next.vm.rootId).toBe('r2')
    expect(reusedNodeCount(prev, next)).toBe(0)
    expect(next.railGeometry.length).toBe(0)
  })
})
