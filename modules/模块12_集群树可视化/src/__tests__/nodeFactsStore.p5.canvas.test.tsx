/**
 * P5 renderer 收口叶 G：per-node facts store × Canvas / Label 渲染计数（红先证）。
 *
 * 冻结目标：facts-only 更新只触发目标节点的 badge/label，不重渲染整 canvas / 标签 placement。
 *
 * 观测面（真实探针）：
 * - `canvasRenders`：`ClusterTreeCanvas` 渲染体；
 * - `isoNodeRenders`：`IsoNode` 渲染体（每节点）；
 * - `labelSolves` / `labelItemRenders`：标签 placement / per-label 渲染体。
 *
 * 两跑制：
 * - GREEN（默认 ON）：store 写入后，facts prop 变化 / VM 收敛到事实 ⇒ canvas 0；
 * - RED 对照臂（`__eureka_p5_node_facts_store === false`）：同一 facts prop 变化 ⇒ canvas +1。
 */
import { act, type ReactElement } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { layoutClusterIso } from '../domain/clusterIso'
import { buildClusterTree, layoutClusterTree, type ClusterTreeVM } from '../domain/clusterTree'
import { isProbeReset, isProbeSnapshot } from '../domain/structureState'
import { ClusterTreeCanvas, type IsTerminalFact } from '../view/ClusterTreeCanvas'
import { ClusterLabelLayer } from '../view/LabelLayer'
import { __resetNodeFactsStoreForTests, setNodeFacts } from '../view/nodeFactsStore'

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

const CONFIRMED: IsTerminalFact = {
  confirmed: true,
  terminalId: 't_a',
  integrity: 'verified',
  source: 'kernel',
  terminalState: 'cancelled'
}

let container: HTMLDivElement
let root: Root

const g = globalThis as unknown as Record<string, unknown>

const setFlags = (storeEnabled: boolean): void => {
  g.__eureka_is_incremental = true
  g.__eureka_is_terminal_priority = true
  g.__eureka_is_probe = true
  g.__eureka_r13_nplus = false
  if (storeEnabled) delete g.__eureka_p5_node_facts_store
  else g.__eureka_p5_node_facts_store = false
}

beforeEach(() => {
  ;(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true
  setFlags(true)
  __resetNodeFactsStoreForTests()
  isProbeReset()
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
})

afterEach(() => {
  act(() => root.unmount())
  container.remove()
  document.body.innerHTML = ''
  delete g.__eureka_p5_node_facts_store
  delete g.__eureka_is_incremental
  delete g.__eureka_is_terminal_priority
  delete g.__eureka_is_probe
  delete g.__eureka_r13_nplus
  __resetNodeFactsStoreForTests()
  isProbeReset()
})

const render = (element: ReactElement): void => {
  act(() => root.render(element))
}

const noop = (): void => undefined

const canvasOf = (
  vm: ClusterTreeVM,
  scene: ReturnType<typeof sceneOf>,
  terminalFacts?: Readonly<Record<string, IsTerminalFact>>,
  extra?: { safeRight?: number }
): ReactElement => (
  <ClusterTreeCanvas
    vm={vm}
    layout={scene.layout}
    iso={scene.iso}
    points={scene.points}
    onActivate={noop}
    confirmId={null}
    onRequestConfirm={noop}
    onCloseConfirm={noop}
    safeRight={extra?.safeRight ?? 0}
    terminalFacts={terminalFacts}
  />
)

const probe = (key: string): number => isProbeSnapshot()[key] ?? 0
const nodeOf = (id: string): HTMLElement | null =>
  container.querySelector<HTMLElement>(`[data-cluster-node="${id}"]`)

describe('P5-G per-node facts store × Canvas', () => {
  it('ON：store 写入只让目标节点 +1；facts-only prop / VM 收敛 ⇒ canvas 0', () => {
    const vm1 = vmWith({ root: 'running', child_a: 'running', child_b: 'running' })
    const scene = sceneOf(vm1)
    render(canvasOf(vm1, scene, {}))
    expect(nodeOf('child_a')?.getAttribute('data-cluster-terminated')).toBe('false')

    const canvasBefore = probe('canvasRenders')
    const isoBefore = probe('isoNodeRenders')

    // 1) store 写入：canvas 不动，只有 child_a 节点重渲染并显示终态
    act(() => setNodeFacts({ child_a: CONFIRMED }))
    expect(probe('canvasRenders') - canvasBefore, 'store 写入不得重渲染 canvas').toBe(0)
    expect(probe('isoNodeRenders') - isoBefore, '只有目标节点重渲染').toBe(1)
    expect(nodeOf('child_a')?.getAttribute('data-cluster-terminated')).toBe('true')
    expect(nodeOf('child_a')?.getAttribute('data-cluster-state')).toBe('cancelled')
    expect(nodeOf('child_b')?.getAttribute('data-cluster-terminated')).toBe('false')

    // 2) facts-only prop 更新（store 生效后 prop 不参与 memo）⇒ canvas 0
    const canvasBefore2 = probe('canvasRenders')
    render(canvasOf(vm1, scene, { child_a: CONFIRMED }))
    expect(probe('canvasRenders') - canvasBefore2, 'facts-only prop 不得重渲染 canvas').toBe(0)

    // 3) facts-only VM 收敛（目标节点 state 变 cancelled，几何/其它 props 不变）⇒ canvas 0
    const vm2 = vmWith({ root: 'running', child_a: 'cancelled', child_b: 'running' })
    const canvasBefore3 = probe('canvasRenders')
    render(canvasOf(vm2, scene, { child_a: CONFIRMED }))
    expect(probe('canvasRenders') - canvasBefore3, 'VM 收敛到事实不得重渲染 canvas').toBe(0)
    expect(nodeOf('child_a')?.getAttribute('data-cluster-state')).toBe('cancelled')
  })

  it('ON：VM 进入新 run（离开事实终态）仍重渲染 canvas（不得吞掉非 facts 变化）', () => {
    const vm1 = vmWith({ root: 'running', child_a: 'running', child_b: 'running' })
    const scene = sceneOf(vm1)
    render(canvasOf(vm1, scene, {}))
    act(() => setNodeFacts({ child_a: CONFIRMED }))

    const vmTerminal = vmWith({ root: 'running', child_a: 'cancelled', child_b: 'running' })
    // safeRight 变化强制一次真实渲染，使 memo 的 prevProps.vm 收敛到终态 VM。
    render(canvasOf(vmTerminal, scene, { child_a: CONFIRMED }, { safeRight: 8 }))
    const canvasBefore = probe('canvasRenders')

    // 新 run：state 回到 running，而 store 仍是旧 cancelled fact ⇒ 不得 bail。
    render(canvasOf(vm1, scene, { child_a: CONFIRMED }, { safeRight: 8 }))
    expect(probe('canvasRenders') - canvasBefore).toBe(1)
  })

  it('RED 对照臂（store OFF）：同一 facts prop 更新 ⇒ canvas +1 且显示终态', () => {
    setFlags(false)
    const vm1 = vmWith({ root: 'running', child_a: 'running', child_b: 'running' })
    const scene = sceneOf(vm1)
    render(canvasOf(vm1, scene, {}))
    act(() => setNodeFacts({ child_a: CONFIRMED }))
    const canvasBefore = probe('canvasRenders')
    expect(nodeOf('child_a')?.getAttribute('data-cluster-terminated')).toBe('false')

    render(canvasOf(vm1, scene, { child_a: CONFIRMED }))
    expect(probe('canvasRenders') - canvasBefore, '回滚臂 = prop 通路 ⇒ 必重渲染').toBe(1)
    expect(nodeOf('child_a')?.getAttribute('data-cluster-terminated')).toBe('true')
  })
})

describe('P5-G per-node facts store × Label', () => {
  it('ON：label placement 不重解；目标 label +1 且 bucket 终态，非目标不变', () => {
    const vm = vmWith({ root: 'running', child_a: 'running', child_b: 'running' })
    const scene = sceneOf(vm)
    render(
      <ClusterLabelLayer
        vm={vm}
        points={scene.points}
        camera={null}
        fullscreen
        selectedId={null}
        hoverId={null}
        reduced
      />
    )
    const labelOf = (id: string): HTMLElement | null =>
      container.querySelector<HTMLElement>(`[data-label="${id}"]`)
    expect(labelOf('child_a')?.getAttribute('data-cluster-bucket')).toBe('running')

    const solvesBefore = probe('labelSolves')
    const itemBefore = probe('labelItemRenders')

    act(() => setNodeFacts({ child_a: CONFIRMED }))
    expect(probe('labelSolves') - solvesBefore, 'facts 不得触发 placement 重解').toBe(0)
    expect(probe('labelItemRenders') - itemBefore, '只有目标 label 重渲染').toBe(1)
    expect(labelOf('child_a')?.getAttribute('data-cluster-bucket')).toBe('terminated')
    expect(labelOf('child_a')?.getAttribute('data-cluster-node-terminal')).toBe('cancelled')
    expect(labelOf('child_b')?.getAttribute('data-cluster-bucket')).toBe('running')
  })
})
