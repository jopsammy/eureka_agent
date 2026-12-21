/**
 * f39 W3 / T2 / T10 / T13：终止入口活动门（activity-scoped）。
 *
 * 判据：
 * - 子树有运行 run（`subtreeActivity.active=true`，含 target 空闲但后代 running）⇒ 入口启用；
 * - 全静默（active=false）⇒ 入口禁用；activityUnknown ⇒ fail-closed 启用；
 * - 单按钮（无 node/subtree 选择控件）；文案含「及其下级」；
 * - 红先证：全静默仍启用 / 子孙运行中禁用 / 出现 scope 控件 必抛。
 */
import { act, type ReactElement } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { buildClusterTree } from '../domain/clusterTree'
import type { SubtreeActivity } from '../domain/state'
import { ClusterTreeNode } from '../view/ClusterTreeNode'
import { NodeDetailCard } from '../view/NodeDetailCard'
import { SubtreeActivityProvider } from '../view/NodeActionPanel'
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
    { id: 'root', parentId: null, displayName: '主会话' },
    { id: 'parent', parentId: 'root', displayName: '父任务' },
    { id: 'child', parentId: 'parent', displayName: '子任务' }
  ],
  stateOf: (id) => (id === 'parent' ? 'succeeded' : 'running')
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

const makeActions = () => ({ terminateNode: vi.fn(async () => ({ ok: true, state: 'cancelled', scope: 'subtree' as const })) })

const q = (selector: string): HTMLElement | null => document.querySelector(selector) as HTMLElement | null
const qa = (selector: string): Element[] => Array.from(document.querySelectorAll(selector))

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

const withActivity = (
  element: ReactElement,
  lookup: (id: string) => SubtreeActivity | undefined | null
): ReactElement => <SubtreeActivityProvider value={lookup}>{element}</SubtreeActivityProvider>

describe('f39 T2/T10：行视图终止入口活动门', () => {
  it('父 succeeded + 后代 running ⇒ 入口启用；单按钮；文案含「及其下级」', () => {
    const actions = makeActions()
    render(withActivity(<ClusterTreeNode node={vm.nodes.parent} actions={actions as unknown as ClusterTreeActions} />, (id) =>
      id === 'parent' ? activity() : undefined
    ))

    const button = q('[data-cluster-action="terminate"]') as HTMLButtonElement | null
    expect(button, '自检：终止入口命中 > 0').not.toBeNull()
    expect(button?.disabled, '子树有运行 run ⇒ 启用（target 自身 succeeded 不阻止）').toBe(false)
    expect(button?.getAttribute('data-cluster-action-blocked')).toBeNull()
    expect(button?.title).toContain('及其下级')

    act(() => {
      button?.click()
    })
    expect(q('[data-terminate-modal="true"]'), '自检：弹层打开').not.toBeNull()
    expect(q('[data-terminate-modal]')?.textContent).toContain('及其下级')
    expect(qa('[data-terminate-scope]').length, '单按钮：无 node/subtree 选择控件').toBe(0)

    mustThrowAssertion(() => expect(qa('[data-terminate-scope]').length).toBe(1))
    mustThrowAssertion(() => expect(button?.disabled).toBe(true))
  })

  it('全静默 ⇒ 入口禁用（不伪造可终止）', () => {
    const actions = makeActions()
    const silent = activity({ active: false, runningRuns: [], runningSessionIds: [] })
    render(withActivity(<ClusterTreeNode node={vm.nodes.parent} actions={actions as unknown as ClusterTreeActions} />, (id) =>
      id === 'parent' ? silent : undefined
    ))

    const button = q('[data-cluster-action="terminate"]') as HTMLButtonElement | null
    expect(button, '自检：终止入口命中 > 0（禁用态）').not.toBeNull()
    expect(button?.disabled).toBe(true)
    expect(button?.getAttribute('data-cluster-action-blocked')).toBe('all_silent')
    act(() => {
      button?.click()
    })
    expect(q('[data-terminate-modal="true"]'), '禁用态点击不得打开弹层').toBeNull()

    mustThrowAssertion(() => expect(button?.disabled).toBe(false))
  })

  it('activityUnknown ⇒ fail-closed 启用', () => {
    const actions = makeActions()
    const unknown = activity({ active: true, runningRuns: [], runningSessionIds: [], activityUnknown: true, source: 'unknown' })
    render(withActivity(<ClusterTreeNode node={vm.nodes.parent} actions={actions as unknown as ClusterTreeActions} />, (id) =>
      id === 'parent' ? unknown : undefined
    ))
    const button = q('[data-cluster-action="terminate"]') as HTMLButtonElement | null
    expect(button?.disabled, 'activityUnknown ⇒ 可终止（保守）').toBe(false)
    mustThrowAssertion(() => expect(button?.disabled).toBe(true))
  })
})

describe('f39 T2/T10：详情卡终止入口活动门', () => {
  it('父 succeeded + 后代 running ⇒ 卡片入口启用；文案含「及其下级」', () => {
    const actions = makeActions()
    const onRequestTerminate = vi.fn()
    render(
      withActivity(
        <NodeDetailCard
          node={vm.nodes.parent}
          vm={vm}
          actions={actions as unknown as ClusterTreeActions}
          onRequestTerminate={onRequestTerminate}
          onClose={() => undefined}
        />,
        (id) => (id === 'parent' ? activity() : undefined)
      )
    )

    const button = q('[data-cluster-card="parent"] [data-cluster-action="terminate"]') as HTMLButtonElement | null
    expect(button, '自检：卡片终止入口命中 > 0').not.toBeNull()
    expect(button?.disabled, '子树有运行 run ⇒ 卡片入口启用').toBe(false)
    expect(button?.title).toContain('及其下级')

    act(() => {
      button?.click()
    })
    expect(onRequestTerminate, '入口点击只请求确认（不直接 IPC）').toHaveBeenCalledWith('parent')

    mustThrowAssertion(() => expect(button?.disabled).toBe(true))
    mustThrowAssertion(() => expect(button?.title ?? '').not.toContain('及其下级'))
  })

  it('全静默 ⇒ 卡片入口禁用', () => {
    const actions = makeActions()
    const silent = activity({ active: false, runningRuns: [], runningSessionIds: [] })
    render(
      withActivity(
        <NodeDetailCard
          node={vm.nodes.parent}
          vm={vm}
          actions={actions as unknown as ClusterTreeActions}
          onRequestTerminate={vi.fn()}
          onClose={() => undefined}
        />,
        (id) => (id === 'parent' ? silent : undefined)
      )
    )
    const button = q('[data-cluster-card="parent"] [data-cluster-action="terminate"]') as HTMLButtonElement | null
    expect(button?.disabled, '全静默 ⇒ 卡片入口禁用').toBe(true)
    mustThrowAssertion(() => expect(button?.disabled).toBe(false))
  })
})
