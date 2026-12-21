/**
 * F701-a-IS · IS-5 最小终态优先通道（真实实现：`ClusterTreeCanvas.terminalFacts`）
 *
 * 两跑制（消融）：
 * - GREEN：`__eureka_is_incremental` + `__eureka_is_terminal_priority` ON，喂入**已确认** terminal 事实
 *   → 目标节点立即以终态渲染；标记 `terminal_commit` / `dom_flip` 先于 `retree_commit`。
 * - RED  ：`IS_IMPL=bad` ⇒ 通道关闭 → 同一断言必须失败。
 *
 * 纪律：
 * - 只消费 `confirmed === true`；不乐观终止；`preTerminationOverlay` entry **不能**充当终态。
 * - native 终止未接（BP 未就绪）⇒ 真实链路 `当前不可判定`；本测试只证明机制与顺序断言。
 * - 祖先 stats（HUD）不在 Canvas 层 ⇒ 本条**未覆盖**（登记为残余）。
 */
import { act, type ReactElement } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { layoutClusterIso, type ClusterIsoPoint } from '../domain/clusterIso'
import { buildClusterTree, layoutClusterTree, type ClusterTreeVM } from '../domain/clusterTree'
import { isMarkTime, isMarksReset, isProbeReset } from '../domain/structureState'
import { ClusterTreeCanvas, type IsTerminalFact } from '../view/ClusterTreeCanvas'
import { markPreTerminating, resetPreTermination } from '../view/preTerminationOverlay'

const BAD = process.env.IS_IMPL === 'bad'

const NODES = [
  { id: 'root', parentId: null, displayName: '主会话' },
  { id: 'child_a', parentId: 'root', displayName: '子会话 A' },
  { id: 'child_b', parentId: 'root', displayName: '子会话 B' }
]

const vmWith = (nodes = NODES): ClusterTreeVM =>
  buildClusterTree({ rootId: 'root', nodes, stateOf: () => 'running' })

const sceneOf = (vm: ClusterTreeVM) => {
  const iso = layoutClusterIso(vm, { baseL: 26 })
  return { iso, points: new Map(iso.nodes.map((point) => [point.id, point])), layout: layoutClusterTree(vm) }
}

let container: HTMLDivElement
let root: Root

beforeEach(() => {
  ;(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true
  const g = globalThis as unknown as Record<string, unknown>
  const on = !BAD
  g.__eureka_is_incremental = on
  g.__eureka_is_terminal_priority = on
  g.__eureka_is_probe = on
  g.__eureka_r13_nplus = false
  isProbeReset()
  isMarksReset()
  resetPreTermination()
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
})

afterEach(() => {
  act(() => root.unmount())
  container.remove()
  document.body.innerHTML = ''
  isMarksReset()
  isProbeReset()
  resetPreTermination()
})

const render = (element: ReactElement): void => {
  act(() => root.render(element))
}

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
    onActivate={() => undefined}
    confirmId={null}
    onRequestConfirm={() => undefined}
    onCloseConfirm={() => undefined}
    terminalFacts={terminalFacts}
  />
)

const confirmed: IsTerminalFact = {
  confirmed: true,
  terminalId: 't_1',
  integrity: 'verified',
  source: 'kernel'
}

describe('IS-5 最小终态（真实实现）', () => {
  it('RF-T1 已确认事实 → 目标节点立即终态 + terminal/dom_flip 标记（不乐观）', () => {
    const vm = vmWith()
    const scene = sceneOf(vm)
    render(canvasOf(vm, scene, { child_a: confirmed }))

    const node = container.querySelector('[data-cluster-node="child_a"]')
    expect(node).not.toBeNull()
    expect(node?.getAttribute('data-cluster-terminated')).toBe('true')
    expect(container.querySelector('[data-cluster-iso-stage="true"]')?.getAttribute('data-is-terminal-priority')).toBe(
      'on'
    )
    const terminalAt = isMarkTime('terminal_commit:child_a')
    const flipAt = isMarkTime('dom_flip:child_a')
    expect(terminalAt).not.toBeNull()
    expect(flipAt).not.toBeNull()
    expect(terminalAt as number).toBeLessThan(flipAt as number)
    // 未确认节点不受影响
    expect(container.querySelector('[data-cluster-node="child_b"]')?.getAttribute('data-cluster-terminated')).toBe(
      'false'
    )
  })

  it('RF-T2 顺序断言：t_terminal_commit < t_retree_commit（重树后置）', () => {
    const vm = vmWith()
    const scene = sceneOf(vm)
    render(canvasOf(vm, scene, { child_a: confirmed }))
    const terminalAt = isMarkTime('terminal_commit:child_a')
    expect(terminalAt).not.toBeNull()

    // 结构重树（新增节点）：retree 标记只能在此后出现
    const nodesPlus = [...NODES, { id: 'child_c', parentId: 'root', displayName: '子会话 C' }]
    const vm2 = vmWith(nodesPlus)
    const scene2 = sceneOf(vm2)
    render(canvasOf(vm2, scene2, { child_a: confirmed }))
    const retreeAt = isMarkTime('retree_commit')
    expect(retreeAt).not.toBeNull()
    expect(terminalAt as number).toBeLessThan(retreeAt as number)
    expect(container.querySelectorAll('[data-cluster-node]').length).toBe(4)
  })

  it('T-3 未确认（pending）不得显示终态、不得产生终态标记', () => {
    const vm = vmWith()
    const scene = sceneOf(vm)
    render(canvasOf(vm, scene, { child_a: { confirmed: false, terminalId: 't_pending', integrity: 'unverified', source: 'kernel' } }))
    expect(container.querySelector('[data-cluster-node="child_a"]')?.getAttribute('data-cluster-terminated')).toBe(
      'false'
    )
    expect(isMarkTime('terminal_commit:child_a')).toBeNull()
  })

  it('T-6 冻结规则：integrity≠verified 或 source≠kernel 一律拒绝（fail-closed）', () => {
    const vm = vmWith()
    const scene = sceneOf(vm)
    render(
      canvasOf(vm, scene, {
        child_a: { confirmed: true, terminalId: 't_unverified', integrity: 'unverified', source: 'kernel' },
        child_b: { confirmed: true, terminalId: 't_compat', integrity: 'verified', source: 'bridge_compat' }
      })
    )
    expect(container.querySelector('[data-cluster-node="child_a"]')?.getAttribute('data-cluster-terminated')).toBe(
      'false'
    )
    expect(container.querySelector('[data-cluster-node="child_b"]')?.getAttribute('data-cluster-terminated')).toBe(
      'false'
    )
    expect(isMarkTime('terminal_commit:child_a')).toBeNull()
    expect(isMarkTime('terminal_commit:child_b')).toBeNull()
  })

  it('T-4 预终止 overlay entry 不得冒充终态（只读消费）', () => {
    const vm = vmWith()
    const scene = sceneOf(vm)
    markPreTerminating('child_a', 'req_1')
    render(canvasOf(vm, scene))
    expect(container.querySelector('[data-cluster-node="child_a"]')?.getAttribute('data-cluster-terminated')).toBe(
      'false'
    )
    expect(isMarkTime('terminal_commit:child_a')).toBeNull()
  })

  it('T-5 幂等：同一 terminalId 重复渲染不重复提交（标记不递增）', () => {
    const vm = vmWith()
    const scene = sceneOf(vm)
    render(canvasOf(vm, scene, { child_a: confirmed }))
    const first = isMarkTime('terminal_commit:child_a')
    render(canvasOf(vm, scene, { child_a: { ...confirmed } }))
    const second = isMarkTime('terminal_commit:child_a')
    expect(second).toBe(first)
  })
})
