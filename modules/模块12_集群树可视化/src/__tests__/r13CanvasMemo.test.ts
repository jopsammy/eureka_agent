/**
 * F34-R13 叶 B 最小单测：画布/ISO 的 N++ 增量判据（`__eureka_r13_nplus`）。
 *
 * 覆盖（红先证：先证明反例/朴素做法会产生不同结果，再证明 N++ 判据成立）：
 * 1) structuralKey 不变（状态-only）⇒ iso / points 引用稳定（不重算几何）；
 *    RED：对同一状态-only VM 直接重跑 `layoutClusterIso` 必得新对象（判据有区分力）。
 * 2) IsoNode 值比较器：值同身份不同 ⇒ true；state / 几何变化 ⇒ false；
 *    RED：朴素对象身份比较器在「值同身份不同」时返回 false。
 * 3) subtreeActivity 按 active + runningRuns（sessionId/runId）值比较。
 */
import { act, createElement } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { layoutClusterIso } from '../domain/clusterIso'
import { buildClusterTree, layoutClusterTree, type ClusterTreeNodeVM, type ClusterTreeVM } from '../domain/clusterTree'
import { structuralKeyOf } from '../domain/structureState'
import type { SubtreeActivity } from '../domain/state'
import { isoNodePropsEqual, type IsoNodeProps } from '../view/ClusterTreeCanvas'
import { ClusterTreeIso, r13MemoIsoAndPoints } from '../view/ClusterTreeIso'

const NODES = [
  { id: 'root', parentId: null, displayName: '主会话' },
  { id: 'child_a', parentId: 'root', displayName: '子会话 A' },
  { id: 'child_b', parentId: 'root', displayName: '子会话 B' },
  { id: 'child_a_1', parentId: 'child_a', displayName: '孙会话 A1' }
]

const vmOf = (state: string): ClusterTreeVM =>
  buildClusterTree({ rootId: 'root', nodes: NODES, stateOf: () => state as never })

const noop = (): void => undefined

const propsOf = (node: ClusterTreeNodeVM, point: ReturnType<typeof layoutClusterIso>['nodes'][number]): IsoNodeProps => ({
  node,
  point,
  isRoot: false,
  selected: false,
  dim: false,
  ancestor: false,
  hovered: false,
  growth: false,
  onSelect: noop,
  onHover: noop,
  onRequestConfirm: noop,
  confirming: false,
  onCloseConfirm: noop,
  descendantCount: 1
})

const activityOf = (overrides: Partial<SubtreeActivity> = {}): SubtreeActivity => ({
  sessionId: 'child_a',
  active: true,
  runningRuns: [{ sessionId: 'child_a', runId: 'run-1', state: 'running' }],
  runningSessionIds: ['child_a'],
  activityUnknown: false,
  source: 'kernel_status_children',
  observedAt: '2026-11-13T00:00:00.000Z',
  ...overrides
})

describe('R13 结构/状态分离：iso/points 引用稳定', () => {
  it('structuralKey 不变（仅 state 变化）⇒ 复用同一 iso/points 引用，不重算几何', () => {
    const running = vmOf('running')
    const completed = vmOf('completed')
    // 前置：两份 VM 拓扑签名相同（只有状态不同）。
    expect(structuralKeyOf(running)).toBe(structuralKeyOf(completed))

    const baseL = 26
    const key = `${structuralKeyOf(running)}|${baseL}`
    const first = r13MemoIsoAndPoints(null, running, baseL, key)
    expect(first.isoReused).toBe(false)

    const second = r13MemoIsoAndPoints(first.cache, completed, baseL, key)
    expect(second.isoReused).toBe(true)
    expect(second.pointsReused).toBe(true)
    expect(second.cache.iso).toBe(first.cache.iso)
    expect(second.cache.points).toBe(first.cache.points)

    // RED 反证：朴素「每次重算」路径对同一状态-only VM 产生不同对象 ⇒ 本判据能分辨复用与否。
    const relayout = layoutClusterIso(completed, { baseL })
    expect(relayout === first.cache.iso).toBe(false)
    expect(relayout === second.cache.iso).toBe(false)
  })

  it('结构键变化（拓扑变化）⇒ 不复用，重建 iso/points', () => {
    const base = vmOf('running')
    const baseL = 26
    const key = `${structuralKeyOf(base)}|${baseL}`
    const first = r13MemoIsoAndPoints(null, base, baseL, key)

    const changed = buildClusterTree({
      rootId: 'root',
      nodes: [...NODES, { id: 'child_b_1', parentId: 'child_b', displayName: '新增孙会话' }],
      stateOf: () => 'running' as never
    })
    expect(structuralKeyOf(changed)).not.toBe(structuralKeyOf(base))

    const next = r13MemoIsoAndPoints(first.cache, changed, baseL, `${structuralKeyOf(changed)}|${baseL}`)
    expect(next.isoReused).toBe(false)
    expect(next.cache.iso).not.toBe(first.cache.iso)
    expect(next.cache.points).not.toBe(first.cache.points)
  })
})

describe('R13 Iso 集成冒烟（N++ ON）', () => {
  let container: HTMLDivElement
  let root: Root

  beforeEach(() => {
    ;(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true
    ;(globalThis as unknown as Record<string, unknown>).__eureka_r13_nplus = true
    container = document.createElement('div')
    document.body.appendChild(container)
    root = createRoot(container)
  })

  afterEach(() => {
    act(() => root.unmount())
    container.remove()
    document.body.innerHTML = ''
    delete (globalThis as unknown as Record<string, unknown>).__eureka_r13_nplus
    delete (globalThis as unknown as Record<string, unknown>).__eureka_r13_force_fallback
  })

  it('状态-only 重渲染：节点仍按稳定 id 挂载，state 变化被投影', () => {
    const renderIso = (vm: ClusterTreeVM): void => {
      act(() => {
        root.render(
          createElement(ClusterTreeIso, {
            vm,
            layout: layoutClusterTree(vm),
            scene: 'current',
            onSceneChange: noop,
            confirmId: null,
            onRequestConfirm: noop,
            onCloseConfirm: noop,
            govOpen: false,
            onToggleGov: noop
          })
        )
      })
    }

    renderIso(vmOf('running'))
    const runningNodes = container.querySelectorAll('[data-cluster-node]')
    expect(runningNodes.length).toBe(NODES.length)
    expect(container.querySelector('[data-cluster-node="child_a"]')?.getAttribute('data-cluster-state')).toBe('running')

    renderIso(vmOf('succeeded'))
    const nextNodes = container.querySelectorAll('[data-cluster-node]')
    expect(nextNodes.length).toBe(NODES.length)
    expect(container.querySelector('[data-cluster-node="child_a"]')?.getAttribute('data-cluster-state')).toBe('succeeded')
  })

  it('fallback 路径强制钩子（path-forcing）：命中 fallback-large 分支且带 force 标记', () => {
    ;(globalThis as unknown as Record<string, unknown>).__eureka_r13_force_fallback = true
    const vm = vmOf('running')
    act(() => {
      root.render(
        createElement(ClusterTreeIso, {
          vm,
          layout: layoutClusterTree(vm),
          scene: 'current',
          onSceneChange: noop,
          confirmId: null,
          onRequestConfirm: noop,
          onCloseConfirm: noop,
          govOpen: false,
          onToggleGov: noop
        })
      )
    })
    expect(container.querySelector('[data-cluster-iso="fallback-large"]')).not.toBeNull()
    expect(
      container.querySelector('[data-cluster-iso-force-fallback="true"]')
    ).not.toBeNull()
  })
})

describe('R13 IsoNode 值比较器', () => {
  it('值相同但对象身份不同 ⇒ true（状态-only 更新不 re-render 未变化节点）', () => {
    const vm1 = vmOf('running')
    const vm2 = vmOf('running')
    const iso = layoutClusterIso(vm1, { baseL: 26 })
    const point = iso.nodes.find((item) => item.id === 'child_a')!
    const a = propsOf(vm1.nodes.child_a, point)
    const b = propsOf(vm2.nodes.child_a, { ...point })

    expect(a.node).not.toBe(b.node)
    expect(a.point).not.toBe(b.point)
    expect(isoNodePropsEqual(a, b)).toBe(true)

    // RED 反证：朴素对象身份比较器对同一对 props 返回 false（判据有区分力，不是恒真）。
    const naiveIdentityEqual = (x: IsoNodeProps, y: IsoNodeProps): boolean => x.node === y.node && x.point === y.point
    expect(naiveIdentityEqual(a, b)).toBe(false)
  })

  it('state 变化 ⇒ false', () => {
    const running = vmOf('running')
    const succeeded = vmOf('succeeded')
    const iso = layoutClusterIso(running, { baseL: 26 })
    const point = iso.nodes.find((item) => item.id === 'child_a')!
    expect(isoNodePropsEqual(propsOf(running.nodes.child_a, point), propsOf(succeeded.nodes.child_a, point))).toBe(false)
  })

  it('几何按值：point.x 变化 ⇒ false（不因 worldL 等未变而误判相同）', () => {
    const vm = vmOf('running')
    const iso = layoutClusterIso(vm, { baseL: 26 })
    const point = iso.nodes.find((item) => item.id === 'child_a')!
    const a = propsOf(vm.nodes.child_a, point)
    const b = propsOf(vm.nodes.child_a, { ...point, x: point.x + 1 })
    expect(isoNodePropsEqual(a, b)).toBe(false)
  })

  it('交互/徽标字段按值：selected / hovered / descendantCount 变化 ⇒ false', () => {
    const vm = vmOf('running')
    const iso = layoutClusterIso(vm, { baseL: 26 })
    const point = iso.nodes.find((item) => item.id === 'child_a')!
    const base = propsOf(vm.nodes.child_a, point)
    expect(isoNodePropsEqual(base, { ...base, selected: true })).toBe(false)
    expect(isoNodePropsEqual(base, { ...base, hovered: true })).toBe(false)
    expect(isoNodePropsEqual(base, { ...base, descendantCount: 9 })).toBe(false)
  })

  it('subtreeActivity 按 active + runningRuns(sessionId/runId) 值比较', () => {
    const vm = vmOf('running')
    const iso = layoutClusterIso(vm, { baseL: 26 })
    const point = iso.nodes.find((item) => item.id === 'child_a')!
    const base = propsOf(vm.nodes.child_a, point)
    const activity = activityOf()

    const sameContentDifferentArray = {
      ...activity,
      runningRuns: [{ sessionId: 'child_a', runId: 'run-1', state: 'running' }]
    }
    expect(
      isoNodePropsEqual(
        { ...base, subtreeActivity: activity },
        { ...base, subtreeActivity: sameContentDifferentArray }
      )
    ).toBe(true)

    expect(
      isoNodePropsEqual(
        { ...base, subtreeActivity: activity },
        { ...base, subtreeActivity: activityOf({ runningRuns: [{ sessionId: 'child_a', runId: 'run-2', state: 'running' }] }) }
      )
    ).toBe(false)

    expect(
      isoNodePropsEqual(
        { ...base, subtreeActivity: activity },
        { ...base, subtreeActivity: activityOf({ active: false, runningRuns: [] }) }
      )
    ).toBe(false)
  })
})
