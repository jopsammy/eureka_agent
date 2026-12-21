/**
 * F701-a-IS · IS-4 标签/相机独立层（真实实现：`LabelLayer` placement 记忆化 + `ClusterTreeCanvas` 相机门控）
 *
 * 两跑制（消融）：
 * - GREEN：`__eureka_is_incremental = true` → 状态-only 命中 placement 缓存；相机变更不重建节点。
 * - RED  ：`IS_IMPL=bad` ⇒ 旧全量路径 → 同一断言必须失败。
 *
 * 观测面：`labelSolves` / `labelSolveReuses` / `cameraApplies` / `fitCalls` / `isoNodeRenders`（真实插桩）。
 * 边界：per-label bail 用纯函数判据（`r13LabelItemPropsEqual`）断言，不依赖 jsdom 标签预算宽度。
 */
import { act, type ReactElement } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { layoutClusterIso, type ClusterIsoPoint } from '../domain/clusterIso'
import { buildClusterTree, layoutClusterTree, type ClusterTreeVM } from '../domain/clusterTree'
import { isProbeReset, isProbeSnapshot } from '../domain/structureState'
import { ClusterTreeCanvas } from '../view/ClusterTreeCanvas'
import {
  r13LabelItemPropsEqual,
  r13LabelSolveKey,
  r13MemoLabelSolve,
  type R13LabelItemProps
} from '../view/LabelLayer'

const BAD = process.env.IS_IMPL === 'bad'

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

/** jsdom 无布局：给 stage 一个确定尺寸，使 `fitCamera` 能真正初始化相机（否则 wheel 缩放无基准）。 */
const defineStageSize = (): void => {
  Object.defineProperty(window.HTMLElement.prototype, 'clientWidth', { configurable: true, get: () => 1440 })
  Object.defineProperty(window.HTMLElement.prototype, 'clientHeight', { configurable: true, get: () => 900 })
}

const clearStageSize = (): void => {
  delete (window.HTMLElement.prototype as unknown as Record<string, unknown>).clientWidth
  delete (window.HTMLElement.prototype as unknown as Record<string, unknown>).clientHeight
}

const setFlags = (incremental: boolean): void => {
  const g = globalThis as unknown as Record<string, unknown>
  g.__eureka_is_incremental = incremental
  g.__eureka_is_probe = incremental
  g.__eureka_r13_nplus = false
}

beforeEach(() => {
  ;(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true
  setFlags(!BAD)
  defineStageSize()
  isProbeReset()
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
})

afterEach(() => {
  act(() => root.unmount())
  container.remove()
  document.body.innerHTML = ''
  clearStageSize()
  isProbeReset()
})

const render = (element: ReactElement): void => {
  act(() => root.render(element))
}

const canvasOf = (vm: ClusterTreeVM, scene: ReturnType<typeof sceneOf>): ReactElement => (
  <ClusterTreeCanvas
    vm={vm}
    layout={scene.layout}
    iso={scene.iso}
    points={scene.points}
    onActivate={() => undefined}
    confirmId={null}
    onRequestConfirm={() => undefined}
    onCloseConfirm={() => undefined}
  />
)

const delta = (before: Record<string, number>, after: Record<string, number>, key: string): number =>
  (after[key] ?? 0) - (before[key] ?? 0)

const labelItemOf = (over: Partial<R13LabelItemProps> = {}): R13LabelItemProps => ({
  id: 'child_a',
  text: '子会话 A',
  tier: 'A',
  fontSize: 12,
  bucket: 'running',
  x: 10,
  y: 20,
  dx: 0,
  dy: 0,
  width: 60,
  height: 16,
  anchor: 'L',
  pinned: false,
  leader: null,
  forced: false,
  hidden: false,
  selected: false,
  hovered: false,
  onEnter: () => undefined,
  onLeave: () => undefined,
  onActivate: () => undefined,
  ...over
})

describe('IS-4 标签/相机独立层（真实实现）', () => {
  it('RF-L1 状态-only：placement 命中缓存（重解 0 次，复用 ≥1 次）', () => {
    const vm1 = vmWith({ root: 'running', child_a: 'running', child_b: 'running' })
    const scene = sceneOf(vm1)
    render(canvasOf(vm1, scene))
    expect(container.querySelectorAll('[data-cluster-node]').length).toBe(3)
    const before = isProbeSnapshot()

    render(canvasOf(vmWith({ root: 'running', child_a: 'succeeded', child_b: 'running' }), scene))
    const after = isProbeSnapshot()
    expect(delta(before, after, 'labelSolves')).toBe(0)
    expect(delta(before, after, 'labelSolveReuses')).toBeGreaterThanOrEqual(1)
  })

  it('RF-L2 状态-only：相机不重置（cameraApplies=0、fitCalls=0）', () => {
    const vm1 = vmWith({ root: 'running', child_a: 'running', child_b: 'running' })
    const scene = sceneOf(vm1)
    render(canvasOf(vm1, scene))
    const before = isProbeSnapshot()
    render(canvasOf(vmWith({ root: 'running', child_b: 'failed', child_a: 'running' }), scene))
    const after = isProbeSnapshot()
    expect(delta(before, after, 'cameraApplies')).toBe(0)
    expect(delta(before, after, 'fitCalls')).toBe(0)
  })

  it('RF-L3 相机变更不触发 tree commit（节点渲染体 0 次），但相机确实应用', () => {
    const vm = vmWith({ root: 'running', child_a: 'running', child_b: 'running' })
    const scene = sceneOf(vm)
    render(canvasOf(vm, scene))
    const stage = container.querySelector('[data-cluster-iso-stage="true"]')
    expect(stage).not.toBeNull()
    const before = isProbeSnapshot()
    act(() => {
      stage?.dispatchEvent(
        new WheelEvent('wheel', { deltaY: -120, clientX: 10, clientY: 10, bubbles: true, cancelable: true })
      )
    })
    const after = isProbeSnapshot()
    expect(delta(before, after, 'cameraApplies')).toBeGreaterThanOrEqual(1)
    expect(delta(before, after, 'isoNodeRenders')).toBe(0)
  })

  it('L-4 placement 键不含 node.state：状态-only 键不变（纯函数判据）', () => {
    const vm1 = vmWith({ root: 'running', child_a: 'running', child_b: 'running' })
    const vm2 = vmWith({ root: 'running', child_a: 'failed', child_b: 'running' })
    const scene = sceneOf(vm1)
    const base = {
      points: scene.points,
      camera: { k: 1, tx: 0, ty: 0 },
      stage: { width: 1440, height: 900 },
      memberIds: ['root', 'child_a', 'child_b'],
      forcedIds: [],
      hoverId: null,
      selectedId: null,
      overlays: []
    }
    expect(r13LabelSolveKey({ ...base, vm: vm1 })).toBe(r13LabelSolveKey({ ...base, vm: vm2 }))
    // 相机变化必须改变键（证明键有区分力，不是恒等）
    expect(r13LabelSolveKey({ ...base, vm: vm1 })).not.toBe(
      r13LabelSolveKey({ ...base, vm: vm1, camera: { k: 1.2, tx: 0, ty: 0 } })
    )
  })

  it('L-5 per-label 值比较 bail 可计数（值同⇒true；bucket 变⇒false）', () => {
    expect(r13LabelItemPropsEqual(labelItemOf(), labelItemOf())).toBe(true)
    expect(r13LabelItemPropsEqual(labelItemOf(), labelItemOf({ bucket: 'completed' }))).toBe(false)
    expect(r13LabelItemPropsEqual(labelItemOf(), labelItemOf({ x: 11 }))).toBe(false)
    expect(r13LabelItemPropsEqual(labelItemOf(), labelItemOf({ selected: true }))).toBe(false)
  })

  it('L-6 placement 复用非空真：真实求解产出 ≥1 标签，同键返回同一数组引用（GN-004 S-02 补强）', () => {
    const vm1 = vmWith({ root: 'running', child_a: 'running', child_b: 'running' })
    const vm2 = vmWith({ root: 'running', child_a: 'succeeded', child_b: 'running' })
    const base = sceneOf(vm1)
    const target = base.points.get('child_a')
    expect(target).toBeDefined()
    // 合成视口中心点：jsdom 无真实布局 ⇒ 把目标节点放到可放置位置（只改几何，不改语义）。
    const points = new Map(base.points)
    points.set('child_a', { ...(target as ClusterIsoPoint), x: 720, y: 450 })
    const params = {
      points,
      memberIds: ['child_a'],
      forcedIds: [],
      hoverId: null,
      selectedId: null,
      camera: { k: 1, tx: 0, ty: 0 },
      stage: { width: 1440, height: 900 },
      overlays: [],
      tierFor: () => 'A' as const,
      prevAnchors: new Map<string, string>()
    }
    const first = r13MemoLabelSolve(null, { ...params, vm: vm1 })
    // 器械自检：求解确实产出标签（排除"零标签 ⇒ 0 次重解"的空真）。
    expect(first.placements.length).toBeGreaterThan(0)
    const second = r13MemoLabelSolve(first.cache, { ...params, vm: vm2 })
    expect(second.reused).toBe(true)
    expect(second.placements).toBe(first.placements)
  })
})
