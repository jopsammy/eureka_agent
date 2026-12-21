/**
 * f39 W3 / T13：父节点 `data-node-activity=waiting_children`（run 状态保持 succeeded）。
 *
 * 判据：
 * - 父 run=succeeded + 子树活跃 ⇒ `data-node-activity="waiting_children"`；
 * - `data-state` 仍是 run state（9 态，不写成 waiting_children）；
 * - 后代全部结束 ⇒ 父 `data-node-activity="completed"`；
 * - 红先证：子孙运行中父节点不得 completed；不得把 waiting 写进 data-state。
 */
import { act, type ReactElement } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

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

const vm = buildClusterTree({
  rootId: 'root',
  nodes: [
    { id: 'root', parentId: null, displayName: '主会话' },
    { id: 'parent', parentId: 'root', displayName: '父' },
    { id: 'child', parentId: 'parent', displayName: '子' }
  ],
  stateOf: (id) => (id === 'parent' ? 'succeeded' : id === 'child' ? 'running' : 'running')
})
const layout = layoutClusterTree(vm)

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

describe('T13：waiting_children 投影', () => {
  it('父 succeeded + 子树活跃 ⇒ data-node-activity=waiting_children；data-state 仍 succeeded', () => {
    render(
      <ClusterTreePanel
        vm={vm}
        layout={layout}
        subtreeActivityOf={(id) => (id === 'parent' ? activity() : undefined)}
      />
    )

    const parent = q('[data-cluster-node="parent"]')
    expect(parent, '自检：父节点渲染命中 > 0').not.toBeNull()
    expect(parent?.getAttribute('data-node-activity')).toBe('waiting_children')
    expect(parent?.getAttribute('data-state')).toBe('succeeded')
    expect(parent?.getAttribute('data-state')).not.toBe('waiting_children')
    expect(parent?.getAttribute('data-run-id'), 'target 空闲 ⇒ 无运行 run id').toBeNull()

    mustThrowAssertion(() => expect(parent?.getAttribute('data-node-activity')).toBe('completed'))
    mustThrowAssertion(() => expect(parent?.getAttribute('data-state')).toBe('waiting_children'))
  })

  it('后代结束（activity.active=false）⇒ 父 completed', () => {
    render(
      <ClusterTreePanel
        vm={vm}
        layout={layout}
        subtreeActivityOf={(id) =>
          id === 'parent'
            ? activity({ active: false, runningRuns: [], runningSessionIds: [] })
            : undefined
        }
      />
    )
    const parent = q('[data-cluster-node="parent"]')
    expect(parent?.getAttribute('data-node-activity')).toBe('completed')
    expect(parent?.getAttribute('data-state')).toBe('succeeded')
    mustThrowAssertion(() => expect(parent?.getAttribute('data-node-activity')).toBe('waiting_children'))
  })

  it('activityUnknown ⇒ 父 waiting_children（保守；不判 completed）', () => {
    render(
      <ClusterTreePanel
        vm={vm}
        layout={layout}
        subtreeActivityOf={(id) =>
          id === 'parent' ? activity({ activityUnknown: true, source: 'unknown' }) : undefined
        }
      />
    )
    const parent = q('[data-cluster-node="parent"]')
    expect(parent?.getAttribute('data-node-activity')).toBe('waiting_children')
    mustThrowAssertion(() => expect(parent?.getAttribute('data-node-activity')).toBe('completed'))
  })
})
