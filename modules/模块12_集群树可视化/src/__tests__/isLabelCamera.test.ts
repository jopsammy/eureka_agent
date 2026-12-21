/**
 * F701-a-IS · IS-4 标签/相机独立层 **参考桩**（P0）。
 *
 * 性质（必读）：测试桩，不是产品实现；不进入生产 import；不证明产品已增量。
 * 判据：placement 键不含 state；状态-only 不重解 placement；cameraV/ fit 门控；相机变更不触发 tree commit；
 *       per-label 值比较 bail 可计数。
 *
 * 两跑制：
 * - `IS_IMPL=good`（默认）→ 全绿；
 * - `IS_IMPL=bad` → placement 键混入 state + 状态 tick 触发 fit → 必须命中 RF-L1 / RF-L2。
 *
 * 依据：`test_reports/f701a/is/label_camera/design.md`；产品事实只读自
 *       `src/view/LabelLayer.tsx` / `src/view/ClusterTreeCanvas.tsx`（camera 门控 / rails）与 `src/domain/labelSolver.ts`。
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

const vmOf = (nodes: P0Node[]): ClusterTreeVM => ({
  rootId: 'r',
  nodes: Object.fromEntries(nodes.map((n) => [n.id, n])),
  order: nodes.map((n) => n.id),
  stats: { total: nodes.length, running: 2, blocked: 0, requested: 0, completed: 1, terminated: 0, unknown: 0 }
})

const baseVm = (): ClusterTreeVM =>
  vmOf([
    nodeOf('r', null, 0, ['a', 'b'], 'running'),
    nodeOf('a', 'r', 1, ['c'], 'running'),
    nodeOf('c', 'a', 2, [], 'succeeded'),
    nodeOf('b', 'r', 1, [], 'running')
  ])

const structuralKeyOf = (vm: ClusterTreeVM): string =>
  [vm.rootId, vm.order.join(','), ...vm.order.map((id) => {
    const n = vm.nodes[id]
    return n ? `${id}|${n.parentId ?? ''}|${n.depth}|${n.children.join('.')}` : `${id}|∅`
  })].join(';')

const bucketOf = (state: SubagentState): string => {
  if (state === 'requested') return 'requested'
  if (state === 'spawning' || state === 'running' || state === 'settling') return 'running'
  if (state === 'blocked') return 'blocked'
  if (state === 'succeeded') return 'completed'
  if (state === 'failed' || state === 'cancelled') return 'terminated'
  return 'unknown'
}

interface Camera {
  id: string
  k: number
  tx: number
  ty: number
}

interface Scene4 {
  vm: ClusterTreeVM
  camera: Camera
  cameraV: number
  fitCalls: number
  applyCameraCalls: number
  placementKey: string
  placement: { key: string; slots: Record<string, { x: number; y: number }> }
  placementResolves: number
  nodeRenders: number
  labelBails: number
  memberIds: string[]
  forcedIds: string[]
}

/** placement 键：结构 + 相机 + 视口 + 成员/强制 + 名称；**不含 state**（BAD：混入 bucket）。 */
function placementKeyOf(vm: ClusterTreeVM, camera: Camera, memberIds: string[], forcedIds: string[]): string {
  const mem = [...memberIds].sort()
  const names = mem.map((id) => `${id}:${vm.nodes[id]?.displayName ?? ''}`).sort().join(',')
  const parts = [
    structuralKeyOf(vm),
    `cam=${camera.k},${camera.tx},${camera.ty}`,
    'vp=1440x900@1,safe=24',
    `mem=${mem.join(',')}`,
    `forced=${[...forcedIds].sort().join(',')}`,
    `names=${names}`
  ]
  if (BAD) parts.push(`buckets=${mem.map((id) => `${id}=${bucketOf(vm.nodes[id]?.state ?? 'unknown')}`).join(',')}`)
  return parts.join(';')
}

function buildScene4(vm: ClusterTreeVM, memberIds: string[], forcedIds: string[] = []): Scene4 {
  const camera: Camera = { id: 'fit', k: 1, tx: 0, ty: 0 }
  const key = placementKeyOf(vm, camera, memberIds, forcedIds)
  return {
    vm,
    camera,
    cameraV: 1,
    fitCalls: 1,
    applyCameraCalls: 1,
    placementKey: key,
    placement: { key, slots: Object.fromEntries(memberIds.map((id, i) => [id, { x: i * 12, y: 0 }])) },
    placementResolves: 1,
    nodeRenders: vm.order.length,
    labelBails: 0,
    memberIds,
    forcedIds
  }
}

/** 状态-only：placement 必须复用；只有 per-label state 变化（bail 计数）。 */
function stateTick(prev: Scene4, nodeId: string, state: SubagentState): Scene4 {
  if (BAD) {
    const nodes = { ...prev.vm.nodes, [nodeId]: { ...(prev.vm.nodes[nodeId] as P0Node), state } }
    const vm = { ...prev.vm, nodes }
    const key = placementKeyOf(vm, prev.camera, prev.memberIds, prev.forcedIds)
    return {
      ...prev,
      vm,
      placementKey: key,
      placement: { key, slots: prev.placement.slots },
      placementResolves: prev.placementResolves + 1,
      fitCalls: prev.fitCalls + 1,
      applyCameraCalls: prev.applyCameraCalls + 1,
      cameraV: prev.cameraV + 1,
      nodeRenders: vm.order.length,
      labelBails: 0
    }
  }
  const nodes = { ...prev.vm.nodes, [nodeId]: { ...(prev.vm.nodes[nodeId] as P0Node), state } }
  const bail = bucketOf(prev.vm.nodes[nodeId]?.state ?? 'unknown') === bucketOf(state)
  return { ...prev, vm: { ...prev.vm, nodes }, nodeRenders: 1, labelBails: prev.labelBails + (bail ? 1 : 0) }
}

/** 相机 apply：版本 +1；placement 重解；**节点子树 0 次 render**。 */
function applyCamera(prev: Scene4, next: Camera): Scene4 {
  const changed = prev.camera.id !== next.id || Math.abs(prev.camera.k - next.k) > 1e-6 ||
    Math.abs(prev.camera.tx - next.tx) > 1e-6 || Math.abs(prev.camera.ty - next.ty) > 1e-6
  if (!changed) return prev
  const key = placementKeyOf(prev.vm, next, prev.memberIds, prev.forcedIds)
  return {
    ...prev,
    camera: next,
    cameraV: prev.cameraV + 1,
    applyCameraCalls: prev.applyCameraCalls + 1,
    placementKey: key,
    placement: { key, slots: prev.placement.slots },
    placementResolves: prev.placementResolves + 1,
    nodeRenders: 0
  }
}

const labelStateKeyOf = (node: P0Node, sel: { selected: boolean; hovered: boolean }): string =>
  `${bucketOf(node.state)}|${node.displayName}|sel=${sel.selected ? 1 : 0}|hov=${sel.hovered ? 1 : 0}`

describe('IS-4 标签/相机独立层（P0 参考桩）', () => {
  it('RF-L1 状态-only：placementKey 不变、placement 引用不变、重解数 = 0（FC-IS-4.a/b）', () => {
    const prev = buildScene4(baseVm(), ['r', 'a', 'c', 'b'])
    const next = stateTick(prev, 'a', 'succeeded')
    expect(next.placementKey).toBe(prev.placementKey)
    expect(next.placement).toBe(prev.placement)
    expect(next.placementResolves).toBe(prev.placementResolves)
    expect(next.placementKey).not.toContain('buckets=')
  })

  it('RF-L2 状态-only：fit=0、applyCamera=0、cameraV 不变（FC-IS-4.c/d）', () => {
    const prev = buildScene4(baseVm(), ['r', 'a', 'c', 'b'])
    const next = stateTick(prev, 'b', 'failed')
    expect(next.fitCalls).toBe(prev.fitCalls)
    expect(next.applyCameraCalls).toBe(prev.applyCameraCalls)
    expect(next.cameraV).toBe(prev.cameraV)
  })

  it('L-3 cameraV 只在 transform 实际变化时递增（同值不递增）', () => {
    const prev = buildScene4(baseVm(), ['r', 'a', 'c', 'b'])
    expect(applyCamera(prev, { id: 'fit', k: 1, tx: 0, ty: 0 })).toBe(prev)
    const zoomed = applyCamera(prev, { id: 'fit', k: 1.25, tx: 0, ty: 0 })
    expect(zoomed.cameraV).toBe(prev.cameraV + 1)
  })

  it('L-4 相机变更不触发 tree commit（节点子树渲染体 = 0），且 placement 重解可计数（FC-IS-4.e）', () => {
    const prev = buildScene4(baseVm(), ['r', 'a', 'c', 'b'])
    const panned = applyCamera(prev, { id: 'fit', k: 1, tx: 40, ty: -10 })
    expect(panned.nodeRenders).toBe(0)
    expect(panned.placementResolves).toBe(prev.placementResolves + 1)
    expect(panned.placementKey).not.toBe(prev.placementKey)
  })

  it('L-5 per-label 值比较 bail 可计数；状态变化只改 labelStateKey（FC-IS-4.f）', () => {
    const prev = buildScene4(baseVm(), ['r', 'a', 'c', 'b'])
    const next = stateTick(prev, 'a', 'succeeded')
    expect(labelStateKeyOf(prev.vm.nodes.a as P0Node, { selected: false, hovered: false })).not.toBe(
      labelStateKeyOf(next.vm.nodes.a as P0Node, { selected: false, hovered: false })
    )
    // 同 bucket 内 state 变化（running→settling 同桶）→ 无需重提交 per-label
    const sameBucket = stateTick(prev, 'a', 'settling')
    expect(labelStateKeyOf(prev.vm.nodes.a as P0Node, { selected: false, hovered: false })).toBe(
      labelStateKeyOf(sameBucket.vm.nodes.a as P0Node, { selected: false, hovered: false })
    )
    expect(sameBucket.labelBails).toBe(prev.labelBails + 1)
  })

  it('L-6 预算成员/强制成员不丢：placement 槽位数 = 成员数（FC-IS-7.d 的 P0 结构部分）', () => {
    const scene = buildScene4(baseVm(), ['r', 'a', 'c', 'b'], ['c'])
    expect(Object.keys(scene.placement.slots).length).toBe(scene.memberIds.length)
    expect(scene.placementKey).toContain('forced=c')
    expect(scene.placementKey).toContain('mem=a,b,c,r')
  })
})
