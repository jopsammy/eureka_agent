/**
 * F34-R13 叶 C 最小单测：labels/leader 的 N++ 增量判据（`__eureka_r13_nplus`）。
 *
 * 覆盖（红先证：先证明「每次重算」会把状态-only 也当成变化，再证明本判据成立）：
 * 1) structuralKey 不变 + 状态-only ⇒ placement 数组引用稳定（不重跑全量求解）；
 *    RED：对同一输入直接 `solveRenderedLabels` 两次必得不同数组/对象（判据有区分力）。
 * 2) 相机变化 ⇒ placement 键变化 ⇒ 重解（不复用旧数组）。
 * 3) per-label 值比较器：值同身份不同 ⇒ true；text 变 ⇒ false；placement / leader 变 ⇒ false；
 *    RED：朴素对象身份比较器在「值同身份不同」时返回 false。
 */
import { describe, expect, it } from 'vitest'

import { layoutClusterIso } from '../domain/clusterIso'
import { buildClusterTree, type ClusterTreeVM } from '../domain/clusterTree'
import type { ClusterIsoPoint } from '../domain/clusterIso'
import { structuralKeyOf } from '../domain/structureState'
import {
  r13LabelItemPropsEqual,
  r13LabelSolveKey,
  r13MemoLabelSolve,
  solveRenderedLabels,
  type R13LabelItemProps,
  type R13LabelSolveCache,
  type SolveLabelParams
} from '../view/LabelLayer'
import { tierOfStructural } from '../view/LabelLayer'

const NODES = [
  { id: 'root', parentId: null, displayName: '主会话' },
  { id: 'child_a', parentId: 'root', displayName: '子会话 A' },
  { id: 'child_b', parentId: 'root', displayName: '子会话 B' },
  { id: 'child_a_1', parentId: 'child_a', displayName: '孙会话 A1' }
]

const vmOf = (state: string): ClusterTreeVM =>
  buildClusterTree({ rootId: 'root', nodes: NODES, stateOf: () => state as never })

const pointsOf = (vm: ClusterTreeVM): Map<string, ClusterIsoPoint> => {
  const iso = layoutClusterIso(vm, { baseL: 26 })
  return new Map(iso.nodes.map((point) => [point.id, point]))
}

const memberIdsOf = (vm: ClusterTreeVM): string[] => vm.order.filter((id) => id !== vm.rootId)

const paramsOf = (
  vm: ClusterTreeVM,
  points: Map<string, ClusterIsoPoint>,
  camera: { k: number; tx: number; ty: number } | null = { k: 1, tx: 0, ty: 0 },
  memberIds: string[] = memberIdsOf(vm)
): SolveLabelParams => ({
  vm,
  points,
  memberIds,
  forcedIds: memberIds,
  hoverId: null,
  selectedId: null,
  camera,
  stage: { width: 1600, height: 980 },
  overlays: [],
  tierFor: tierOfStructural,
  prevAnchors: new Map<string, string>()
})

const leaderOf = (): NonNullable<R13LabelItemProps['leader']> => ({ x1: 1, y1: 2, x2: 3, y2: 4, len: 5 })

const labelPropsOf = (overrides: Partial<R13LabelItemProps> = {}): R13LabelItemProps => ({
  id: 'child_a',
  text: '子会话 A',
  tier: 'B',
  fontSize: 11,
  bucket: 'running',
  x: 100,
  y: 200,
  dx: 12,
  dy: 34,
  width: 64,
  height: 14,
  anchor: 'R',
  pinned: false,
  leader: leaderOf(),
  forced: true,
  hidden: false,
  selected: false,
  hovered: false,
  onEnter: () => undefined,
  onLeave: () => undefined,
  onActivate: () => undefined,
  ...overrides
})

describe('R13 labels：placement 与 state 分离', () => {
  it('structuralKey 不变 + 状态-only ⇒ placement 数组引用稳定（不重解）', () => {
    const running = vmOf('running')
    const succeeded = vmOf('succeeded')
    expect(structuralKeyOf(running)).toBe(structuralKeyOf(succeeded))

    const points = pointsOf(running)
    const first = r13MemoLabelSolve(null, paramsOf(running, points))
    expect(first.reused).toBe(false)
    expect(first.placements.length).toBeGreaterThan(0)

    const second = r13MemoLabelSolve(first.cache, paramsOf(succeeded, points))
    expect(second.reused).toBe(true)
    expect(second.key).toBe(first.key)
    expect(second.placements).toBe(first.placements)

    // RED 反证：朴素「每次重算」对同一状态-only 输入产生新数组 ⇒ 引用稳定判据有区分力。
    const naive = solveRenderedLabels(paramsOf(succeeded, points))
    expect(naive === first.placements).toBe(false)
    expect(solveRenderedLabels(paramsOf(succeeded, points)) === naive).toBe(false)
  })

  it('placement 键显式不含 node.state（状态-only 键相等）', () => {
    const running = vmOf('running')
    const succeeded = vmOf('succeeded')
    const points = pointsOf(running)
    const keyOf = (vm: ClusterTreeVM): string =>
      r13LabelSolveKey({
        vm,
        points,
        camera: { k: 1, tx: 0, ty: 0 },
        stage: { width: 1600, height: 980 },
        memberIds: memberIdsOf(vm),
        forcedIds: memberIdsOf(vm),
        hoverId: null,
        selectedId: null,
        overlays: []
      })
    expect(keyOf(running)).toBe(keyOf(succeeded))
  })

  it('相机变化 ⇒ placement 键变化 ⇒ 重解（不复用旧数组）', () => {
    const vm = vmOf('running')
    const points = pointsOf(vm)
    const first = r13MemoLabelSolve(null, paramsOf(vm, points, { k: 1, tx: 0, ty: 0 }))
    const second = r13MemoLabelSolve(first.cache, paramsOf(vm, points, { k: 1.35, tx: 40, ty: -20 }))
    expect(second.reused).toBe(false)
    expect(second.key).not.toBe(first.key)
    expect(second.placements === first.placements).toBe(false)
  })

  it('同一缓存再次传入同一键 ⇒ 保持稳定（无抖动）', () => {
    const vm = vmOf('running')
    const points = pointsOf(vm)
    const first = r13MemoLabelSolve(null, paramsOf(vm, points))
    const cache: R13LabelSolveCache = first.cache
    const again = r13MemoLabelSolve(cache, paramsOf(vm, points))
    expect(again.reused).toBe(true)
    expect(again.placements).toBe(first.placements)
  })
})

describe('R13 labels：per-label 值比较器', () => {
  it('值相同但对象身份不同 ⇒ true（未变化 label bail）', () => {
    const a = labelPropsOf()
    const b = labelPropsOf()
    expect(a === b).toBe(false)
    expect(r13LabelItemPropsEqual(a, b)).toBe(true)

    // RED 反证：朴素对象身份比较器对同一对 props 返回 false。
    const naiveIdentityEqual = (x: R13LabelItemProps, y: R13LabelItemProps): boolean => x === y
    expect(naiveIdentityEqual(a, b)).toBe(false)
  })

  it('text 变化 ⇒ false', () => {
    const a = labelPropsOf()
    expect(r13LabelItemPropsEqual(a, labelPropsOf({ text: '子会话 A（改名）' }))).toBe(false)
  })

  it('placement 变化 ⇒ false', () => {
    const a = labelPropsOf()
    expect(r13LabelItemPropsEqual(a, labelPropsOf({ x: a.x + 1 }))).toBe(false)
    expect(r13LabelItemPropsEqual(a, labelPropsOf({ dy: a.dy - 1 }))).toBe(false)
  })

  it('leader / bucket / tier / pinned 变化 ⇒ false', () => {
    const a = labelPropsOf()
    expect(r13LabelItemPropsEqual(a, labelPropsOf({ leader: { ...leaderOf(), x2: 9 } }))).toBe(false)
    expect(r13LabelItemPropsEqual(a, labelPropsOf({ bucket: 'succeeded' }))).toBe(false)
    expect(r13LabelItemPropsEqual(a, labelPropsOf({ tier: 'C', fontSize: 10.5 }))).toBe(false)
    expect(r13LabelItemPropsEqual(a, labelPropsOf({ pinned: true }))).toBe(false)
  })
})
