/**
 * P5 renderer 收口叶 H：store-before-VM（事件入口先写 per-node store，再让 VM 收敛）红先证。
 *
 * 冻结目标（上级证据：layout effect 写 store ⇒ VM 首次折叠事实同 render ⇒ 首拍仍重渲染 canvas）：
 * - ON：`applyStoreFirstTerminalFacts` 先写 store ⇒ 随后 VM 收敛到终态时 `canvasVmEqual` 判「已收敛」
 *   ⇒ ClusterTreeCanvas render Δ0、目标 IsoNode +1；
 * - OFF（`__eureka_p5_store_first === false`）：不提前写 store ⇒ store 未激活，VM 收敛（+facts prop）
 *   走 legacy 通路 ⇒ canvas +1（对照臂红）。
 *
 * 观测面（真实探针）：`canvasRenders`（Canvas 渲染体）/ `isoNodeRenders`（每节点渲染体）。
 * 参照通道：OFF 臂（改前行为快照）。
 */
import { act, type ReactElement } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { layoutClusterIso } from '../domain/clusterIso'
import { buildClusterTree, layoutClusterTree, type ClusterTreeVM } from '../domain/clusterTree'
import { isProbeReset, isProbeSnapshot } from '../domain/structureState'
import { ClusterTreeCanvas, type IsTerminalFact } from '../view/ClusterTreeCanvas'
import {
  __resetNodeFactsStoreForTests,
  applyStoreFirstTerminalFacts,
  type NodeFact
} from '../view/nodeFactsStore'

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

const STORE_FIRST_INPUT = [
  { id: 'child_a', terminalState: 'cancelled' as const, terminalId: 't_a', confirmedAt: '2026-11-22T00:00:01.000Z' }
]

let container: HTMLDivElement
let root: Root

const g = globalThis as unknown as Record<string, unknown>

const setFlags = (): void => {
  g.__eureka_is_incremental = true
  g.__eureka_is_terminal_priority = true
  g.__eureka_is_probe = true
  g.__eureka_r13_nplus = false
  delete g.__eureka_p5_node_facts_store
}

beforeEach(() => {
  ;(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true
  setFlags()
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
  delete g.__eureka_p5_store_first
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
  terminalFacts?: Readonly<Record<string, IsTerminalFact>>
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
    terminalFacts={terminalFacts}
  />
)

const probe = (key: string): number => isProbeSnapshot()[key] ?? 0
const nodeOf = (id: string): HTMLElement | null =>
  container.querySelector<HTMLElement>(`[data-cluster-node="${id}"]`)

describe('P5-H store-before-VM × Canvas', () => {
  it('ON：事件入口先写 store ⇒ 随后 VM 收敛 canvas Δ0、目标 IsoNode +1、终态可见', () => {
    const vmRunning = vmWith({ root: 'running', child_a: 'running', child_b: 'running' })
    const vmTerminal = vmWith({ root: 'running', child_a: 'cancelled', child_b: 'running' })
    const scene = sceneOf(vmRunning)
    render(canvasOf(vmRunning, scene, {}))
    expect(nodeOf('child_a')?.getAttribute('data-cluster-terminated')).toBe('false')

    const canvasBefore = probe('canvasRenders')
    const isoBefore = probe('isoNodeRenders')

    // 事件入口：先写 store（同一 task 内、VM 变化之前）
    let wrote = false
    act(() => {
      wrote = applyStoreFirstTerminalFacts(STORE_FIRST_INPUT)
    })
    expect(wrote, 'store-first 已写入').toBe(true)
    expect(probe('canvasRenders') - canvasBefore, 'store 写入不得重渲染 canvas').toBe(0)
    expect(probe('isoNodeRenders') - isoBefore, '只有目标节点重渲染').toBe(1)
    expect(nodeOf('child_a')?.getAttribute('data-cluster-terminated')).toBe('true')

    // 随后 registry/VM 收敛到终态（同取值）⇒ canvas 判「已收敛」不重渲染
    const canvasBefore2 = probe('canvasRenders')
    render(canvasOf(vmTerminal, scene, { child_a: CONFIRMED }))
    expect(probe('canvasRenders') - canvasBefore2, 'VM 收敛到 store 事实不得重渲染 canvas').toBe(0)
    expect(nodeOf('child_a')?.getAttribute('data-cluster-state')).toBe('cancelled')
  })

  it('OFF（对照臂红）：不提前写 store ⇒ VM 收敛走 legacy prop 通路 ⇒ canvas +1', () => {
    g.__eureka_p5_store_first = false
    const vmRunning = vmWith({ root: 'running', child_a: 'running', child_b: 'running' })
    const vmTerminal = vmWith({ root: 'running', child_a: 'cancelled', child_b: 'running' })
    const scene = sceneOf(vmRunning)
    render(canvasOf(vmRunning, scene, {}))
    expect(nodeOf('child_a')?.getAttribute('data-cluster-terminated')).toBe('false')

    const wrote = applyStoreFirstTerminalFacts(STORE_FIRST_INPUT)
    expect(wrote, 'OFF：store-first 不写').toBe(false)
    const canvasBefore = probe('canvasRenders')

    render(canvasOf(vmTerminal, scene, { child_a: CONFIRMED }))
    expect(probe('canvasRenders') - canvasBefore, 'OFF：VM 变化 + legacy facts ⇒ 必重渲染 canvas').toBe(1)
    expect(nodeOf('child_a')?.getAttribute('data-cluster-terminated')).toBe('true')
  })
})

// 类型守卫：NodeFact 形状（编译期锚；防与 store 契约漂移）
const _typeAnchor: NodeFact = CONFIRMED
void _typeAnchor
