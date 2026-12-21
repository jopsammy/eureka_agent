/**
 * f39 W3 / T4 / T10：NodeActionPanel activity-scoped 终止。
 *
 * 判据：
 * - 产品路径恒提交 `subtree`（无 node 执行分支）；
 * - target 有运行 run ⇒ options.targetRunId 为该 run；target 空闲 ⇒ 省略 targetRunId；
 * - 全静默 ⇒ 确认禁用、零 IPC；
 * - 红先证：全静默仍可提交 / target idle 仍写 targetRunId 必抛。
 */
import { act, type ReactElement } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { buildClusterTree } from '../domain/clusterTree'
import type { SubtreeActivity } from '../domain/state'
import { NodeActionPanel } from '../view/NodeActionPanel'
import type { ClusterTreeActions } from '../view/types'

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

const vm = buildClusterTree({
  rootId: 'root',
  nodes: [
    { id: 'root', parentId: null },
    { id: 'parent', parentId: 'root' },
    { id: 'child', parentId: 'parent' }
  ],
  stateOf: (id) => (id === 'parent' ? 'succeeded' : id === 'child' ? 'running' : 'running')
})

const activity = (over: Partial<SubtreeActivity> = {}): SubtreeActivity => ({
  sessionId: 'parent',
  active: true,
  runningRuns: [{ sessionId: 'child', runId: 'run:child:1', state: 'running' }],
  runningSessionIds: ['child'],
  activityUnknown: false,
  source: 'cherry_projection',
  observedAt: '2026-11-06T00:00:00.000Z',
  ...over
})

const makeActions = () => ({
  terminateNode: vi.fn(
    async (_id: string, _scope: 'node' | 'subtree', _options?: Record<string, unknown>) => ({
      ok: true,
      state: 'cancelled',
      scope: 'subtree' as const
    })
  )
})

const q = (selector: string): HTMLElement | null => document.querySelector(selector) as HTMLElement | null

const flush = async (): Promise<void> => {
  await act(async () => {
    await Promise.resolve()
    await Promise.resolve()
  })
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

describe('NodeActionPanel：activity-scoped', () => {
  it('target 空闲（succeeded）+ 后代 running ⇒ 可终止；省略 targetRunId；提交 subtree', async () => {
    const actions = makeActions()
    render(
      <NodeActionPanel
        node={vm.nodes.parent}
        title="parent"
        actions={actions as unknown as ClusterTreeActions}
        subtreeActivity={activity()}
        actionBlocked={false}
        open
        onClose={vi.fn()}
      />
    )
    expect(q('[data-terminate-modal="true"]'), '自检：弹层已渲染').not.toBeNull()
    expect(q('[data-terminate-preview]')?.textContent).toBe('将终止该节点及 1 个仍在运行的下级')
    const confirm = q('[data-terminate-confirm]') as HTMLButtonElement
    expect(confirm.disabled).toBe(false)
    act(() => confirm.click())
    await flush()

    expect(actions.terminateNode).toHaveBeenCalledTimes(1)
    const call = actions.terminateNode.mock.calls[0] as unknown[]
    expect(call[1]).toBe('subtree')
    expect('targetRunId' in (call[2] as Record<string, unknown>)).toBe(false)

    mustThrowAssertion(() => expect('targetRunId' in (call[2] as Record<string, unknown>)).toBe(true))
  })

  it('target 自身 running ⇒ options.targetRunId = 该 run', async () => {
    const actions = makeActions()
    const targetActivity = activity({
      runningRuns: [
        { sessionId: 'parent', runId: 'run:parent:1', state: 'running' },
        { sessionId: 'child', runId: 'run:child:1', state: 'running' }
      ],
      runningSessionIds: ['parent', 'child']
    })
    render(
      <NodeActionPanel
        node={vm.nodes.parent}
        title="parent"
        actions={actions as unknown as ClusterTreeActions}
        subtreeActivity={targetActivity}
        actionBlocked={false}
        open
        onClose={vi.fn()}
      />
    )
    const confirm = q('[data-terminate-confirm]') as HTMLButtonElement
    act(() => confirm.click())
    await flush()

    expect(actions.terminateNode).toHaveBeenCalledTimes(1)
    const options = actions.terminateNode.mock.calls[0][2] as Record<string, unknown>
    expect(options.targetRunId).toBe('run:parent:1')

    mustThrowAssertion(() => expect(options.targetRunId).toBeUndefined())
  })

  it('全静默 ⇒ 确认禁用 + 零 IPC', () => {
    const actions = makeActions()
    const silent = activity({ active: false, runningRuns: [], runningSessionIds: [] })
    render(
      <NodeActionPanel
        node={vm.nodes.parent}
        title="parent"
        actions={actions as unknown as ClusterTreeActions}
        subtreeActivity={silent}
        actionBlocked={false}
        open
        onClose={vi.fn()}
      />
    )
    const confirm = q('[data-terminate-confirm]') as HTMLButtonElement
    expect(confirm.disabled).toBe(true)
    act(() => confirm.click())
    expect(actions.terminateNode).not.toHaveBeenCalled()
    expect(q('[data-terminate-hint="all-silent"]')).not.toBeNull()

    mustThrowAssertion(() => expect(confirm.disabled).toBe(false))
  })
})
