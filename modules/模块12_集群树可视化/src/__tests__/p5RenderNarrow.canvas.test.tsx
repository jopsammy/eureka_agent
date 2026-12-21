/**
 * P5 renderer 收窄 · 叶 D（2026-11-22）：`ClusterTreeCanvas` memo 自定义比较器 —— 红先证（两跑制）。
 *
 * 冻结证据（P5 `B_render`，block-first 仪器样本）：终态块同步 commit ≈300ms，开销落在
 * react-dom 提交 + react 元素创建；`ClusterTreeCanvas` 默认浅比较，宿主每次 facts 更新换 `vm`
 * 引用 ⇒ 整画布 re-render（即便 N++ 已复用节点对象）。
 *
 * 本用例钉住：
 *   1) GREEN（narrow 默认）：仅 facts 元数据（`stats` 桶值 + 容器/节点对象重建，node.state 不变）
 *      ⇒ 画布 render 计数不增；
 *   2) GREEN：终态目标节点 `state` 变化 ⇒ 计数 +1 且 DOM `data-cluster-state` 更新；
 *   3) GREEN：非状态键节点字段（`originInputId`）变化 ⇒ 计数 +1（全字段值安全网，不得漏判）；
 *   4) RED 对照臂（`__eureka_p5_render_narrow === false`）：退回 memo 默认浅比较 ⇒ 同一
 *      facts-only 更新必 re-render（计数 +）。
 *
 * 观测面：`canvasRenders`（`ClusterTreeCanvas` 渲染体探针，见 `isProbeSnapshot`）+ DOM 锚点。
 * 基线：同一 `iso`/`points`/`layout` 引用（状态-only 宿主 N++ 复用几何，见 r13CanvasMemo 用例）。
 */
import { act, createElement, type ReactElement } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { layoutClusterIso } from '../domain/clusterIso'
import { buildClusterTree, layoutClusterTree, type ClusterTreeVM } from '../domain/clusterTree'
import { isProbeReset, isProbeSnapshot } from '../domain/structureState'
import { canvasVmEqual, ClusterTreeCanvas } from '../view/ClusterTreeCanvas'

const NODES = [
  { id: 'root', parentId: null, displayName: '主会话' },
  { id: 'child_a', parentId: 'root', displayName: '子会话 A' },
  { id: 'child_b', parentId: 'root', displayName: '子会话 B' }
]

const vmWith = (states: Record<string, string>): ClusterTreeVM =>
  buildClusterTree({ rootId: 'root', nodes: NODES, stateOf: (id) => (states[id] ?? 'running') as never })

const sceneOf = (vm: ClusterTreeVM) => {
  const iso = layoutClusterIso(vm, { baseL: 26 })
  return { iso, points: new Map(iso.nodes.map((point) => [point.id, point])), layout: layoutClusterTree(vm) }
}

let container: HTMLDivElement
let root: Root

const setNarrow = (value: boolean | undefined): void => {
  const g = globalThis as unknown as Record<string, unknown>
  if (value === undefined) delete g.__eureka_p5_render_narrow
  else g.__eureka_p5_render_narrow = value
}

beforeEach(() => {
  ;(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true
  setNarrow(undefined)
  isProbeReset()
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
})

afterEach(() => {
  act(() => root.unmount())
  container.remove()
  document.body.innerHTML = ''
  setNarrow(undefined)
  isProbeReset()
})

const render = (element: ReactElement): void => {
  act(() => root.render(element))
}

// 稳定回调身份（生产由 useCallback 保证；宿主 facts 更新不换回调）。
const noop = (): void => undefined

const canvasOf = (vm: ClusterTreeVM, scene: ReturnType<typeof sceneOf>): ReactElement => (
  <ClusterTreeCanvas
    vm={vm}
    layout={scene.layout}
    iso={scene.iso}
    points={scene.points}
    onActivate={noop}
    confirmId={null}
    onRequestConfirm={noop}
    onCloseConfirm={noop}
  />
)

const renders = (): number => isProbeSnapshot().canvasRenders ?? 0

/** 重建容器/节点对象（值不变）——模拟宿主 facts 管线重建 VM。 */
const rebuildVm = (vm: ClusterTreeVM): ClusterTreeVM => ({
  ...vm,
  nodes: Object.fromEntries(Object.entries(vm.nodes).map(([id, node]) => [id, { ...node }])),
  order: [...vm.order],
  stats: { ...vm.stats }
})

/** 仅 facts 元数据变化（stats 桶值；node.state 不变）且对象全重建。 */
const factsOnlyVm = (vm: ClusterTreeVM): ClusterTreeVM => {
  const next = rebuildVm(vm)
  return { ...next, stats: { ...next.stats, unknown: next.stats.unknown + 1, total: next.stats.total + 1 } }
}

describe('P5-B canvasVmEqual（纯判据）', () => {
  it('facts-only（stats 变 + 对象重建）⇒ 等价', () => {
    const base = vmWith({ root: 'running', child_a: 'running', child_b: 'running' })
    const next = factsOnlyVm(base)
    expect(next).not.toBe(base)
    expect(canvasVmEqual(base, next)).toBe(true)
  })

  it('target state 变化 ⇒ 不等价', () => {
    const base = vmWith({ root: 'running', child_a: 'running', child_b: 'running' })
    const next = vmWith({ root: 'running', child_a: 'succeeded', child_b: 'running' })
    expect(canvasVmEqual(base, next)).toBe(false)
  })

  it('非状态键节点字段（originInputId）变化 ⇒ 不等价（安全网）', () => {
    const base = vmWith({ root: 'running', child_a: 'running', child_b: 'running' })
    const next = rebuildVm(base)
    next.nodes.child_a = { ...next.nodes.child_a, originInputId: 'msg_2', originSource: 'derived' }
    expect(canvasVmEqual(base, next)).toBe(false)
  })

  it('RED 反证：facts-only 下朴素引用比较必判「不等」（判据有区分力）', () => {
    const base = vmWith({ root: 'running', child_a: 'running', child_b: 'running' })
    const next = factsOnlyVm(base)
    const naive = (a: ClusterTreeVM, b: ClusterTreeVM): boolean => a === b
    expect(naive(base, next)).toBe(false)
    expect(canvasVmEqual(base, next)).toBe(true)
  })
})

describe('P5-B ClusterTreeCanvas memo 集成（narrow 默认 ON）', () => {
  it('facts-only 更新 ⇒ 画布 render 计数不增；target state 变化 ⇒ +1 且 DOM 更新', () => {
    const vm1 = vmWith({ root: 'running', child_a: 'running', child_b: 'running' })
    const scene = sceneOf(vm1)
    render(canvasOf(vm1, scene))
    expect(container.querySelector('[data-cluster-state="running"]')).not.toBeNull()
    const afterMount = renders()
    expect(afterMount).toBeGreaterThanOrEqual(1)

    // facts 元数据更新（stats 变 + 全部对象重建；node.state 不变）
    render(canvasOf(factsOnlyVm(vm1), scene))
    expect(renders() - afterMount, 'facts-only 更新不得 re-render 画布').toBe(0)

    // 终态目标节点 state 变化 ⇒ 必重渲染
    const beforeState = renders()
    render(canvasOf(vmWith({ root: 'running', child_a: 'succeeded', child_b: 'running' }), scene))
    expect(renders() - beforeState, 'target state 变化必须 re-render').toBeGreaterThanOrEqual(1)
    expect(container.querySelector('[data-cluster-node="child_a"]')?.getAttribute('data-cluster-state')).toBe(
      'succeeded'
    )
  })

  it('非状态键节点字段变化 ⇒ 必重渲染（全字段值安全网）', () => {
    const vm1 = vmWith({ root: 'running', child_a: 'running', child_b: 'running' })
    const scene = sceneOf(vm1)
    render(canvasOf(vm1, scene))
    const baseline = renders()

    const patched = rebuildVm(vm1)
    patched.nodes.child_a = { ...patched.nodes.child_a, originInputId: 'msg_2', originSource: 'derived' }
    render(canvasOf(patched, scene))
    expect(renders() - baseline).toBeGreaterThanOrEqual(1)
  })

  it('RED 对照臂（__eureka_p5_render_narrow === false）：同一 facts-only 更新必 re-render', () => {
    setNarrow(false)
    const vm1 = vmWith({ root: 'running', child_a: 'running', child_b: 'running' })
    const scene = sceneOf(vm1)
    render(canvasOf(vm1, scene))
    const baseline = renders()

    render(canvasOf(factsOnlyVm(vm1), scene))
    expect(renders() - baseline, '回滚臂 = memo 默认浅比较 ⇒ vm 换引用即 re-render').toBeGreaterThanOrEqual(1)
  })
})
