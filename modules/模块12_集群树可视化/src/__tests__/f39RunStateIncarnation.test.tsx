/**
 * f39 W7 / T10 + T13（root 级）：run incarnation 投影与 root 父等待自动化。
 *
 * 判据：
 * - 节点自身活动 run（子树活动 `runningRuns.sessionId === nodeId`）⇒
 *   `data-state=running`、`data-node-activity=running`、`data-run-id` = 该 run 的 runId；
 * - root run 已 `succeeded`、后代仍 running ⇒ root `data-node-activity=waiting_children`
 *   （`data-state` 仍 `succeeded`）；后代全结束 ⇒ root `completed`（无需重挂面板）；
 * - 红先证：自身 run 活动却被投影成旧终态 waiting_children / 无 runId / completed 必抛。
 */
import { act, type ReactElement } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { buildClusterTree, layoutClusterTree } from '../domain/clusterTree'
import type { SubtreeActivity } from '../domain/state'
import { ClusterTreePanel } from '../view/ClusterTreePanel'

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

const activity = (over: Partial<SubtreeActivity> = {}): SubtreeActivity => ({
  sessionId: 'node',
  active: true,
  runningRuns: [],
  runningSessionIds: [],
  activityUnknown: false,
  source: 'cherry_projection',
  observedAt: '2026-11-07T00:00:00.000Z',
  ...over
})

const q = (selector: string): HTMLElement | null => document.querySelector(selector) as HTMLElement | null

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

describe('T10：自身活动 run 的 run incarnation 投影（reuse child 续接）', () => {
  const vm = buildClusterTree({
    rootId: 'root',
    nodes: [
      { id: 'root', parentId: null, displayName: '主会话' },
      // 宿主 `stateOfChild` 已把「自身活动 run」投影为 running（旧 succeeded 被 supersede）。
      { id: 'b', parentId: 'root', displayName: '复用子' }
    ],
    stateOf: (id) => (id === 'b' ? 'running' : 'succeeded')
  })
  const layout = layoutClusterTree(vm)
  const bActivity = activity({
    sessionId: 'b',
    runningRuns: [{ sessionId: 'b', runId: 'run:b:1793987329000:1', state: 'running' }],
    runningSessionIds: ['b']
  })

  it('data-state=running + data-node-activity=running + data-run-id=当前 run', () => {
    render(<ClusterTreePanel vm={vm} layout={layout} subtreeActivityOf={(id) => (id === 'b' ? bActivity : undefined)} />)

    const b = q('[data-cluster-node="b"]')
    expect(b, '自检：节点渲染命中 > 0').not.toBeNull()
    expect(b?.getAttribute('data-state')).toBe('running')
    expect(b?.getAttribute('data-node-activity')).toBe('running')
    expect(b?.getAttribute('data-run-id')).toBe('run:b:1793987329000:1')

    // 红先证（反事实）：旧 succeeded 终态 / 父等待口径都不得成立。
    mustThrowAssertion(() => expect(b?.getAttribute('data-state')).toBe('succeeded'))
    mustThrowAssertion(() => expect(b?.getAttribute('data-node-activity')).toBe('waiting_children'))
  })
})

describe('T13 root 级：root waiting_children → 后代结束 → completed（无需重挂面板）', () => {
  const vm = buildClusterTree({
    rootId: 'root',
    nodes: [
      { id: 'root', parentId: null, displayName: '主会话' },
      { id: 'child', parentId: 'root', displayName: '后台子' }
    ],
    // root 自身 run 已 succeeded；后代仍在跑（背景 subagent）。
    stateOf: (id) => (id === 'child' ? 'running' : 'succeeded')
  })
  const layout = layoutClusterTree(vm)
  const runningChild = activity({
    sessionId: 'root',
    runningRuns: [{ sessionId: 'child', runId: 'run:child:1', state: 'running' }],
    runningSessionIds: ['child']
  })
  const settled = activity({ sessionId: 'root', active: false, runningRuns: [], runningSessionIds: [] })

  it('root run succeeded + 后代 running ⇒ waiting_children（data-state 仍 succeeded）', () => {
    render(
      <ClusterTreePanel
        vm={vm}
        layout={layout}
        subtreeActivityOf={(id) => (id === 'root' ? runningChild : undefined)}
      />
    )
    const rootNode = q('[data-cluster-node="root"]')
    expect(rootNode, '自检：root 渲染命中 > 0').not.toBeNull()
    expect(rootNode?.getAttribute('data-node-activity')).toBe('waiting_children')
    expect(rootNode?.getAttribute('data-state')).toBe('succeeded')
    mustThrowAssertion(() => expect(rootNode?.getAttribute('data-node-activity')).toBe('completed'))
  })

  it('后代全结束（同面板继续渲染）⇒ root completed', () => {
    const panel = (act0: SubtreeActivity): ReactElement => (
      <ClusterTreePanel vm={vm} layout={layout} subtreeActivityOf={(id) => (id === 'root' ? act0 : undefined)} />
    )
    render(panel(runningChild))
    expect(q('[data-cluster-node="root"]')?.getAttribute('data-node-activity')).toBe('waiting_children')
    // 面板不卸载、不重开，仅活动快照更新。
    render(panel(settled))
    expect(q('[data-cluster-node="root"]')?.getAttribute('data-node-activity')).toBe('completed')
    expect(q('[data-cluster-node="root"]')?.getAttribute('data-state')).toBe('succeeded')
    mustThrowAssertion(() => expect(q('[data-cluster-node="root"]')?.getAttribute('data-node-activity')).toBe('waiting_children'))
  })
})

describe('T13 root 级红先证：unknown 不得判 completed', () => {
  const vm = buildClusterTree({
    rootId: 'root',
    nodes: [{ id: 'root', parentId: null, displayName: '主会话' }],
    stateOf: () => 'succeeded'
  })
  const layout = layoutClusterTree(vm)

  it('activityUnknown ⇒ root waiting_children（保守）', () => {
    render(
      <ClusterTreePanel
        vm={vm}
        layout={layout}
        subtreeActivityOf={() => activity({ sessionId: 'root', activityUnknown: true, source: 'unknown' })}
      />
    )
    expect(q('[data-cluster-node="root"]')?.getAttribute('data-node-activity')).toBe('waiting_children')
    mustThrowAssertion(() => expect(q('[data-cluster-node="root"]')?.getAttribute('data-node-activity')).toBe('completed'))
  })
})
