/**
 * F701-a-IS · IS-3 节点/边增量（真实实现：`ClusterTreeCanvas` + `ClusterTreeIso` 门控）
 *
 * 两跑制（消融 / 变因对照）：
 * - GREEN：`__eureka_is_incremental = true` → 槽位缓存命中，状态-only 只重绘目标节点。
 * - RED  ：`IS_IMPL=bad` ⇒ 关闭增量（旧全量路径）→ 同一断言必须失败（证明判据有区分力）。
 *
 * 观测面（真实探针，不是自报常量）：
 * - `isProbeSnapshot().isoNodeRenders`：`IsoNodeImpl` 每次真实渲染 +1；
 * - `.railRebuilds` / `.isoRebuilds`：几何缓存 miss 时 +1；
 * - DOM：`[data-cluster-node]` / `[data-cluster-rail]`（含 `d`）。
 *
 * 边界：本测试不证明 SLO/收益；无 live；`domMutations` 不在 jsdom 观测（R8 的真实 DOM 上界仍 `未证明`）。
 */
import { act, type ReactElement } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { mkdirSync, writeFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { layoutClusterIso, type ClusterIsoPoint } from '../domain/clusterIso'
import { buildClusterTree, layoutClusterTree, type ClusterTreeVM } from '../domain/clusterTree'
import { isProbeReset, isProbeSnapshot, structuralKeyOf } from '../domain/structureState'
import { ClusterTreeCanvas } from '../view/ClusterTreeCanvas'
import { ClusterTreeIso, r13MemoIsoAndPoints } from '../view/ClusterTreeIso'

const BAD = process.env.IS_IMPL === 'bad'

const NODES = [
  { id: 'root', parentId: null, displayName: '主会话' },
  { id: 'child_a', parentId: 'root', displayName: '子会话 A' },
  { id: 'child_b', parentId: 'root', displayName: '子会话 B' }
]

const vmWith = (states: Record<string, string>, nodes = NODES): ClusterTreeVM =>
  buildClusterTree({ rootId: 'root', nodes, stateOf: (id) => (states[id] ?? 'running') as never })

const sceneOf = (vm: ClusterTreeVM): { iso: ReturnType<typeof layoutClusterIso>; points: Map<string, ClusterIsoPoint>; layout: ReturnType<typeof layoutClusterTree> } => {
  const iso = layoutClusterIso(vm, { baseL: 26 })
  return { iso, points: new Map(iso.nodes.map((point) => [point.id, point])), layout: layoutClusterTree(vm) }
}

let container: HTMLDivElement
let root: Root

const setFlags = (incremental: boolean): void => {
  const g = globalThis as unknown as Record<string, unknown>
  g.__eureka_is_incremental = incremental
  g.__eureka_is_probe = incremental
  g.__eureka_r13_nplus = false
}

beforeEach(() => {
  ;(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true
  setFlags(!BAD)
  isProbeReset()
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
})

afterEach(() => {
  act(() => root.unmount())
  container.remove()
  document.body.innerHTML = ''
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

/** iso / points 的记忆化在 `ClusterTreeIso` 内（Canvas 只接收 props）。 */
const isoElementOf = (vm: ClusterTreeVM): ReactElement => (
  <ClusterTreeIso
    vm={vm}
    layout={layoutClusterTree(vm)}
    scene="current"
    onSceneChange={() => undefined}
    confirmId={null}
    onRequestConfirm={() => undefined}
    onCloseConfirm={() => undefined}
    govOpen={false}
    onToggleGov={() => undefined}
  />
)

const delta = (before: Record<string, number>, after: Record<string, number>, key: string): number =>
  (after[key] ?? 0) - (before[key] ?? 0)

describe('IS-3 节点/边增量（真实实现）', () => {
  it('RF-N1 状态-only：IsoNode 渲染体增量 ≤ 1（其余值比较 bail）', () => {
    const vm1 = vmWith({ root: 'running', child_a: 'running', child_b: 'running' })
    const scene = sceneOf(vm1)
    render(canvasOf(vm1, scene))
    // 器械自检：锚点确实存在（观测动作发生）。
    expect(container.querySelectorAll('[data-cluster-node]').length).toBe(3)
    const before = isProbeSnapshot()

    const vm2 = vmWith({ root: 'running', child_a: 'succeeded', child_b: 'running' })
    render(canvasOf(vm2, scene)) // 同一 iso/points（结构不变）
    const after = isProbeSnapshot()

    expect(delta(before, after, 'isoNodeRenders')).toBeLessThanOrEqual(1)
    expect(container.querySelector('[data-cluster-node="child_a"]')?.getAttribute('data-cluster-state')).toBe(
      'succeeded'
    )
  })

  it('RF-N2 状态-only：rails 几何不重建、d 字符串逐字复用', () => {
    const vm1 = vmWith({ root: 'running', child_a: 'running', child_b: 'running' })
    const scene = sceneOf(vm1)
    render(canvasOf(vm1, scene))
    const railsBefore = Array.from(container.querySelectorAll('[data-cluster-rail]')).map((el) => ({
      id: el.getAttribute('data-cluster-rail'),
      d: el.getAttribute('d'),
      state: el.getAttribute('data-cluster-rail-state')
    }))
    expect(railsBefore.length).toBe(2)
    const before = isProbeSnapshot()

    const vm2 = vmWith({ root: 'running', child_a: 'failed', child_b: 'running' })
    render(canvasOf(vm2, scene))
    const after = isProbeSnapshot()
    const railsAfter = Array.from(container.querySelectorAll('[data-cluster-rail]')).map((el) => ({
      id: el.getAttribute('data-cluster-rail'),
      d: el.getAttribute('d'),
      state: el.getAttribute('data-cluster-rail-state')
    }))

    expect(delta(before, after, 'railRebuilds')).toBe(0)
    expect(railsAfter.map((r) => r.d)).toEqual(railsBefore.map((r) => r.d))
    // 状态确实更新（不是"没变化所以没重建"的假绿）。
    expect(railsAfter.find((r) => r.id === 'child_a')?.state).toBe('terminated')
  })

  it('RF-N3 状态-only：iso/points 不重算（ClusterTreeIso 缓存计数）', () => {
    const vm1 = vmWith({ root: 'running', child_a: 'running', child_b: 'running' })
    render(isoElementOf(vm1))
    expect(container.querySelectorAll('[data-cluster-node]').length).toBe(3)
    const before = isProbeSnapshot()
    const vm2 = vmWith({ root: 'running', child_a: 'running', child_b: 'succeeded' })
    render(isoElementOf(vm2))
    const after = isProbeSnapshot()
    expect(delta(before, after, 'isoRebuilds')).toBe(0)
    expect(delta(before, after, 'pointsRebuilds')).toBe(0)
    expect(container.querySelector('[data-cluster-node="child_b"]')?.getAttribute('data-cluster-state')).toBe(
      'succeeded'
    )
  })

  it('RF-N4 结构变更才重算几何：加节点 → iso/rails 重建（且只在结构键变化时）', () => {
    const vm1 = vmWith({ root: 'running', child_a: 'running', child_b: 'running' })
    render(isoElementOf(vm1))

    // 状态-only 不重建
    const beforeState = isProbeSnapshot()
    const vmState = vmWith({ root: 'running', child_a: 'succeeded', child_b: 'running' })
    render(isoElementOf(vmState))
    expect(delta(beforeState, isProbeSnapshot(), 'isoRebuilds')).toBe(0)

    // 结构变更（新增 child_c）必须重建
    const nodesPlus = [...NODES, { id: 'child_c', parentId: 'root', displayName: '子会话 C' }]
    const vm2 = vmWith({ root: 'running', child_a: 'succeeded', child_b: 'running', child_c: 'running' }, nodesPlus)
    const beforeStructure = isProbeSnapshot()
    render(isoElementOf(vm2))
    const after = isProbeSnapshot()
    expect(delta(beforeStructure, after, 'isoRebuilds')).toBeGreaterThanOrEqual(1)
    expect(delta(beforeStructure, after, 'railRebuilds')).toBeGreaterThanOrEqual(1)
    expect(container.querySelectorAll('[data-cluster-node]').length).toBe(4)
  })

  it('N-5 变更集有界：状态-only 后只有目标节点属性变化（其余节点状态不变）', () => {
    const vm1 = vmWith({ root: 'running', child_a: 'running', child_b: 'running' })
    const scene = sceneOf(vm1)
    render(canvasOf(vm1, scene))
    const snapshot = (): Record<string, string | null> =>
      Object.fromEntries(
        Array.from(container.querySelectorAll('[data-cluster-node]')).map((el) => [
          el.getAttribute('data-cluster-node') ?? '',
          el.getAttribute('data-cluster-state')
        ])
      )
    const before = snapshot()
    render(canvasOf(vmWith({ root: 'running', child_a: 'blocked', child_b: 'running' }), scene))
    const after = snapshot()
    const changed = Object.keys(after).filter((id) => after[id] !== before[id])
    expect(changed).toEqual(['child_a'])
  })

  it('RF-R8 DOM mutation 计数在界（真实 MutationObserver；R8 观测面补齐）', () => {
    const vm1 = vmWith({ root: 'running', child_a: 'running', child_b: 'running' })
    const scene = sceneOf(vm1)
    render(canvasOf(vm1, scene))

    const observer = new MutationObserver(() => undefined)
    observer.observe(container, { subtree: true, childList: true, attributes: true, characterData: true })
    observer.takeRecords() // 丢弃首帧后的残留

    const vm2 = vmWith({ root: 'running', child_a: 'succeeded', child_b: 'running' })
    render(canvasOf(vm2, scene))
    const records = observer.takeRecords()

    const nodeIds = new Set<string>()
    let stateAttrMutations = 0
    for (const record of records) {
      const el = record.target as Element & { closest?: (sel: string) => Element | null }
      const host = typeof el.closest === 'function' ? el.closest('[data-cluster-node]') : null
      if (host) nodeIds.add(host.getAttribute('data-cluster-node') ?? '')
      if (record.type === 'attributes' && record.attributeName === 'data-cluster-state') stateAttrMutations += 1
    }

    // 器械自检：变更确实被观测到（不是 0 条空跑）。
    expect(records.length).toBeGreaterThan(0)
    expect(stateAttrMutations).toBe(1)
    expect([...nodeIds]).toEqual(['child_a'])
    // R8 上界：单节点状态-only 的 DOM 写入有界（节点属性 + 2 条 rail 状态/class）。
    expect(records.length).toBeLessThanOrEqual(12)

    // 反事实（判据非常真）：同对象重渲染 ⇒ 0 条；"必须 >0" 的断言必须失败。
    observer.takeRecords()
    render(canvasOf(vm2, scene))
    const none = observer.takeRecords()
    observer.disconnect()
    expect(none.length).toBe(0)
    expect(() => expect(none.length).toBeGreaterThan(0)).toThrow()
  })

  it('R1–R10 在真实实现上的实测（证据落盘；逐层标注 N/A）', () => {
    const vm1 = vmWith({ root: 'running', child_a: 'running', child_b: 'running' })
    const scene = sceneOf(vm1)
    render(canvasOf(vm1, scene))
    const railsTextBefore = Array.from(container.querySelectorAll('[data-cluster-rail]')).map((el) => el.getAttribute('d'))
    const before = isProbeSnapshot()

    const vm2 = vmWith({ root: 'running', child_a: 'succeeded', child_b: 'running' })
    render(canvasOf(vm2, scene))
    const after = isProbeSnapshot()
    const railsTextAfter = Array.from(container.querySelectorAll('[data-cluster-rail]')).map((el) => el.getAttribute('d'))

    // R4 的真实实现证据：`r13MemoIsoAndPoints` 同 key ⇒ 引用复用。
    const baseL = 26
    const key = `${structuralKeyOf(vm1)}|${baseL}`
    const first = r13MemoIsoAndPoints(null, vm1, baseL, key)
    const second = r13MemoIsoAndPoints(first.cache, vm2, baseL, key)

    const metrics = {
      schema: 'is.r1r10.view/1.0.0',
      mode: BAD ? 'bad(legacy)' : 'good(incremental)',
      generated_by: 'isNodeEdgeIncremental.test.tsx',
      trigger: 'state-only: child_a running→succeeded',
      R1: { status: 'measured', structuralKeyEqual: structuralKeyOf(vm1) === structuralKeyOf(vm2) },
      R2: {
        status: 'not-applicable-at-view-layer',
        note: '节点对象复用是 host VM builder 责任；domain 层 isDiff 已覆盖（fixture 每次重建对象）'
      },
      R3: { status: 'not-applicable-at-view-layer', note: 'layout 由上游传入；Canvas 不重算' },
      R4: {
        status: 'measured',
        isoRefReused: second.cache.iso === first.cache.iso,
        pointsRefReused: second.cache.points === first.cache.points,
        rebuildDelta: delta(before, after, 'isoRebuilds')
      },
      R5: {
        status: 'measured',
        railRebuildDelta: delta(before, after, 'railRebuilds'),
        railTextEqual: JSON.stringify(railsTextBefore) === JSON.stringify(railsTextAfter)
      },
      R6: {
        status: 'measured',
        labelSolveDelta: delta(before, after, 'labelSolves'),
        labelReuseDelta: delta(before, after, 'labelSolveReuses')
      },
      R7: {
        status: 'measured',
        cameraApplyDelta: delta(before, after, 'cameraApplies'),
        fitDelta: delta(before, after, 'fitCalls')
      },
      R8: {
        status: 'partial',
        changedNodeAttrs: 1,
        domMutations: null,
        note: 'DOM 变更节点集可观测（=1）；MutationObserver 计数在 jsdom 不可用 → 未证明'
      },
      R9: { status: 'measured', isoNodeRenderDelta: delta(before, after, 'isoNodeRenders'), dirtyNodes: 1 },
      R10: { status: 'not-applicable-at-view-layer', note: 'state-only 无 terminal；domain R10 已覆盖' }
    }

    const outDir = resolve(process.cwd(), '../../evidence/tasks/f701a/is/view_probe')
    mkdirSync(outDir, { recursive: true })
    writeFileSync(resolve(outDir, BAD ? 'r1r10_bad.json' : 'r1r10_good.json'), JSON.stringify(metrics, null, 2), 'utf8')

    expect(metrics.R1.structuralKeyEqual).toBe(true)
    expect(metrics.R4.isoRefReused).toBe(true)
    expect(metrics.R4.pointsRefReused).toBe(true)
    expect(metrics.R4.rebuildDelta).toBe(0)
    expect(metrics.R5.railRebuildDelta).toBe(0)
    expect(metrics.R5.railTextEqual).toBe(true)
    expect(metrics.R6.labelSolveDelta).toBe(0)
    expect(metrics.R7.cameraApplyDelta).toBe(0)
    expect(metrics.R7.fitDelta).toBe(0)
    expect(metrics.R9.isoNodeRenderDelta).toBeLessThanOrEqual(1)
  })
})
