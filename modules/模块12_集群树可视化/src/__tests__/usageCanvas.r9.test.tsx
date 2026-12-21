/**
 * R9 T3（V 叶）：usage 呈现 DOM 锚点（C-3 / SUP-R9-06/07）组件测试。
 *
 * - Canvas 真实节点命中 `usageByNodeId[node.id]` 时 add-only：
 *   `data-r9-instance-id` / `data-r9-usage-count` / `data-r9-usage-session`（= sessionId）；
 * - **不得**把 instanceId 写成 node id / `data-r9-node-id`；既有 `data-cluster-node` 不动；
 * - Panel 根 `data-r9-usage-total={usageInstanceCount ?? 0}`；
 * - 归档场景（scene='archive'）不渲染 usage 注记。
 */
import { act, type ReactElement } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { buildClusterTree, layoutClusterTree } from '../domain/clusterTree'
import { layoutClusterIso, type ClusterIsoPoint } from '../domain/clusterIso'
import { ClusterTreeCanvas } from '../view/ClusterTreeCanvas'
import { ClusterTreeIso } from '../view/ClusterTreeIso'
import { ClusterTreePanel } from '../view/ClusterTreePanel'
import type { UsageNodeAnnotation } from '../view/usageView'

const NODES = [
  { id: 'root', parentId: null, displayName: '主会话' },
  { id: 'session_child_1', parentId: 'root', displayName: '子会话一' },
  { id: 'session_child_2', parentId: 'root', displayName: '子会话二' }
]

const vm = buildClusterTree({ rootId: 'root', nodes: NODES, stateOf: () => 'completed' })
const iso = layoutClusterIso(vm, { baseL: 26 })
const layout = layoutClusterTree(vm)
const points = new Map<string, ClusterIsoPoint>(iso.nodes.map((point) => [point.id, point]))

const usage: UsageNodeAnnotation = {
  instanceId: 'reuse:msg_root_t2:session_child_1',
  sessionId: 'session_child_1',
  originInputId: 'msg_root_t2',
  usageCount: 2,
  workTimeMs: 2600
}

const mustThrowAssertion = (fn: () => void): void => {
  let thrown: unknown = null
  try {
    fn()
  } catch (error) {
    thrown = error
  }
  expect(thrown).not.toBeNull()
  expect((thrown as Error).name).toBe('AssertionError')
}

let container: HTMLDivElement
let root: Root

beforeEach(() => {
  ;(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
})

afterEach(() => {
  act(() => root.unmount())
  container.remove()
  document.body.innerHTML = ''
})

const render = (element: ReactElement): void => {
  act(() => {
    root.render(element)
  })
}

describe('R9 usage DOM：Canvas 节点注记', () => {
  it('命中节点 add-only 三锚点；未命中节点无注记；既有锚点不变', () => {
    render(
      <ClusterTreeCanvas
        vm={vm}
        layout={layout}
        iso={iso}
        points={points}
        onActivate={() => undefined}
        confirmId={null}
        onRequestConfirm={() => undefined}
        onCloseConfirm={() => undefined}
        usageByNodeId={{ session_child_1: usage }}
        usageInstanceCount={1}
      />
    )

    const annotated = container.querySelector('[data-cluster-node="session_child_1"]')
    expect(annotated).not.toBeNull()
    expect(annotated?.getAttribute('data-r9-instance-id')).toBe('reuse:msg_root_t2:session_child_1')
    expect(annotated?.getAttribute('data-r9-usage-count')).toBe('2')
    expect(annotated?.getAttribute('data-r9-usage-session')).toBe('session_child_1')
    // node id 空间不被 instanceId 污染。
    expect(annotated?.getAttribute('data-cluster-node')).toBe('session_child_1')
    expect(annotated?.getAttribute('data-r9-session-id')).toBe('session_child_1')
    expect(annotated?.getAttribute('data-r9-session-id')).not.toBe(usage.instanceId)
    expect(annotated?.getAttribute('data-r9-node-id')).toBeNull()

    const plain = container.querySelector('[data-cluster-node="session_child_2"]')
    expect(plain).not.toBeNull()
    expect(plain?.getAttribute('data-r9-session-id')).toBe('session_child_2')
    expect(plain?.getAttribute('data-r9-instance-id')).toBeNull()
    expect(plain?.getAttribute('data-r9-usage-count')).toBeNull()

    mustThrowAssertion(() =>
      expect(annotated?.getAttribute('data-cluster-node')).toBe('reuse:msg_root_t2:session_child_1')
    )
    mustThrowAssertion(() =>
      expect(annotated?.getAttribute('data-r9-session-id')).toBe('reuse:msg_root_t2:session_child_1')
    )
  })

  it('命中节点：usage-instance / usage-origin / usage-reuse 新锚点 + 绝对定位徽标（不参与布局）', () => {
    render(
      <ClusterTreeCanvas
        vm={vm}
        layout={layout}
        iso={iso}
        points={points}
        onActivate={() => undefined}
        confirmId={null}
        onRequestConfirm={() => undefined}
        onCloseConfirm={() => undefined}
        usageByNodeId={{ session_child_1: usage }}
        usageInstanceCount={1}
      />
    )

    const annotated = container.querySelector('[data-cluster-node="session_child_1"]')
    expect(annotated).not.toBeNull()
    // 新锚点：instance id 与 origin（本次使用回合）分离表达。
    expect(annotated?.getAttribute('data-r9-usage-instance')).toBe('reuse:msg_root_t2:session_child_1')
    expect(annotated?.getAttribute('data-r9-usage-instance')).toBe(annotated?.getAttribute('data-r9-instance-id'))
    expect(annotated?.getAttribute('data-r9-usage-origin')).toBe('msg_root_t2')
    expect(annotated?.getAttribute('data-r9-usage-reuse')).toBe('true')

    // 徽标：×{usageCount}，绝对定位（不改变 NodeWrap 尺寸 / 兄弟位置）。
    const badge = annotated?.querySelector('[data-r9-usage-badge]')
    expect(badge).not.toBeNull()
    expect(badge?.getAttribute('data-r9-usage-badge')).toBe('2')
    expect(badge?.textContent).toBe('×2')
    const badgeStyle = (badge as HTMLElement).style
    expect(badgeStyle.position).toBe('absolute')
    expect(badgeStyle.pointerEvents).toBe('none')
    // NodeWrap 自身不得带内联定位（徽标为 absolute，不参与 flex/布局流）。
    expect(annotated?.getAttribute('style')).toBeNull()
    mustThrowAssertion(() => expect(annotated?.getAttribute('style')).toContain('position'))

    // 反事实：无 usage 节点不得有徽标 / 新锚点。
    const plain = container.querySelector('[data-cluster-node="session_child_2"]')
    expect(plain).not.toBeNull()
    expect(plain?.querySelector('[data-r9-usage-badge]')).toBeNull()
    expect(plain?.getAttribute('data-r9-usage-instance')).toBeNull()
    expect(plain?.getAttribute('data-r9-usage-origin')).toBeNull()
    expect(plain?.getAttribute('data-r9-usage-reuse')).toBeNull()
    expect(container.querySelectorAll('[data-r9-usage-badge]').length).toBe(1)
    mustThrowAssertion(() => expect(container.querySelectorAll('[data-r9-usage-badge]').length).toBe(2))
  })

  it('无 usageByNodeId ⇒ 所有节点无注记（缺省向前兼容）', () => {
    render(
      <ClusterTreeCanvas
        vm={vm}
        layout={layout}
        iso={iso}
        points={points}
        onActivate={() => undefined}
        confirmId={null}
        onRequestConfirm={() => undefined}
        onCloseConfirm={() => undefined}
      />
    )
    expect(container.querySelectorAll('[data-r9-instance-id]').length).toBe(0)
    expect(container.querySelectorAll('[data-r9-usage-instance]').length).toBe(0)
    expect(container.querySelectorAll('[data-r9-usage-badge]').length).toBe(0)
    expect(container.querySelector('[data-cluster-node="session_child_1"]')).not.toBeNull()
    mustThrowAssertion(() => expect(container.querySelectorAll('[data-r9-instance-id]').length).toBe(1))
  })
})

describe('R9 usage DOM：Panel 总数锚点', () => {
  it('data-r9-usage-total = usageInstanceCount；缺省 = 0', () => {
    render(
      <ClusterTreePanel
        vm={vm}
        layout={layout}
        usageByNodeId={{ session_child_1: usage }}
        usageInstanceCount={3}
        usageUnassignedCount={2}
      />
    )
    const panelRoot = container.querySelector('[data-cluster-panel-root="true"]')
    expect(panelRoot).not.toBeNull()
    expect(panelRoot?.getAttribute('data-r9-usage-total')).toBe('3')
    expect(panelRoot?.getAttribute('data-r9-usage-unassigned')).toBe('2')
    mustThrowAssertion(() => expect(panelRoot?.getAttribute('data-r9-usage-total')).toBe('0'))
    mustThrowAssertion(() => expect(panelRoot?.getAttribute('data-r9-usage-unassigned')).toBe('0'))

    render(<ClusterTreePanel vm={vm} layout={layout} />)
    expect(container.querySelector('[data-cluster-panel-root="true"]')?.getAttribute('data-r9-usage-total')).toBe('0')
    expect(
      container.querySelector('[data-cluster-panel-root="true"]')?.getAttribute('data-r9-usage-unassigned')
    ).toBe('0')
  })
})

describe('R9 usage DOM：归档场景不渲染 usage 注记', () => {
  it("scene='archive' ⇒ 无 data-r9-instance-id / usage-count（历史节点保持原样）", () => {
    render(
      <ClusterTreeIso
        vm={vm}
        layout={layout}
        scene="archive"
        onSceneChange={() => undefined}
        confirmId={null}
        onRequestConfirm={() => undefined}
        onCloseConfirm={() => undefined}
        govOpen={false}
        onToggleGov={() => undefined}
        usageByNodeId={{ session_child_1: usage }}
        usageInstanceCount={1}
      />
    )

    expect(container.querySelector('[data-cluster-archive-view="true"]')).not.toBeNull()
    expect(container.querySelectorAll('[data-r9-instance-id]').length).toBe(0)
    expect(container.querySelectorAll('[data-r9-usage-count]').length).toBe(0)
    expect(container.querySelectorAll('[data-r9-usage-badge]').length).toBe(0)
    expect(container.querySelectorAll('[data-r9-usage-instance]').length).toBe(0)
    mustThrowAssertion(() => expect(container.querySelectorAll('[data-r9-instance-id]').length).toBe(1))
  })
})
