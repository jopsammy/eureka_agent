/**
 * B6（f27 追加批）：F34 仲裁叠加态 UI —— browser 组件测试（真实 Chromium headless）。
 *
 * 判据：
 * - 根 / 非根节点均显示 `data-cluster-arbitration` 徽标与 `data-cluster-arbitration-silence`；
 * - arbitrating → 终止入口禁用且显示「仲裁中」；
 * - terminated → 保留「已终止」提示；根节点无终止入口规则不变；
 * - 叠加态不替代 `state` 渲染，6 桶统计不变。
 *
 * 机测纪律（AGENTS §4.13）：每案先证目标锚点命中 > 0；文末红先证以反事实断言期望
 * `AssertionError`（判据非恒真）。
 */
import { cleanup, fireEvent, render } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { buildClusterTree, layoutClusterTree, type BuildClusterTreeInput } from '@renderer/services/subagent/clusterTree'
import type { SubagentState } from '@renderer/services/subagent/subagentState'

import ClusterTreePanel from '../ClusterTreePanel'

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT' },
  EventEmitter: { emit: vi.fn(), on: vi.fn(() => vi.fn()) }
}))

type TestOverlay = {
  status: 'suspected' | 'arbitrating' | 'terminated'
  silenceMs?: number
  lastActivityAt?: string
  termination?: unknown
  updatedAtMs: number
}

const STATES: Record<string, SubagentState> = {
  root: 'running',
  w1: 'running',
  w2: 'running',
  w3: 'unknown'
}

const OVERLAYS: Record<string, TestOverlay | undefined> = {
  root: { status: 'suspected', silenceMs: 15000, updatedAtMs: 1000 },
  w1: { status: 'arbitrating', silenceMs: 16000, updatedAtMs: 2000 },
  w2: { status: 'terminated', termination: { attempted: true, confirmed: true }, updatedAtMs: 3000 }
}

const TREE: BuildClusterTreeInput & { arbitrationOf: (id: string) => TestOverlay | undefined } = {
  rootId: 'root',
  nodes: [
    { id: 'root', parentId: null, displayName: '主会话' },
    { id: 'w1', parentId: 'root', displayName: '工作包甲' },
    { id: 'w2', parentId: 'root', displayName: '工作包乙' },
    { id: 'w3', parentId: 'root', displayName: '工作包丙' }
  ],
  stateOf: (id) => STATES[id],
  arbitrationOf: (id) => OVERLAYS[id]
}

const ACTIONS = {
  terminateNode: vi.fn(async () => ({ ok: true, state: 'failed', scope: 'node' as const })),
  sendParentMessage: vi.fn(async () => ({ delivered: true }))
}

const renderPanel = () => {
  const vm = buildClusterTree(TREE)
  const layout = layoutClusterTree(vm)
  const view = render(<ClusterTreePanel vm={vm} layout={layout} actions={ACTIONS} />)
  return { vm, layout, ...view }
}

const q = (selector: string): HTMLElement | null => document.querySelector(selector) as HTMLElement | null

const nodeEl = (id: string): HTMLElement | null => q(`[data-cluster-node="${id}"]`)

const terminateAction = (id: string): HTMLButtonElement | null => {
  const selector = `[data-cluster-action="terminate"][data-cluster-action-target="${id}"]`
  let button = q(selector) as HTMLButtonElement | null
  if (button) return button
  const node = q(`[data-cluster-node="${id}"]`)
  if (node) fireEvent.click(node)
  button = q(selector) as HTMLButtonElement | null
  return button
}

afterEach(() => cleanup())

describe('B6 仲裁徽标（根 / 非根）与叠加态呈现', () => {
  it('suspected（根）/ arbitrating（非根）/ terminated（非根）徽标与 silence 可机判', () => {
    renderPanel()

    expect(nodeEl('root'), '自检：根节点锚点命中 > 0').not.toBeNull()
    expect(nodeEl('root')?.getAttribute('data-cluster-arbitration')).toBe('suspected')
    expect(nodeEl('root')?.getAttribute('data-cluster-arbitration-silence')).toBe('15000')
    expect(q('[data-cluster-arbitration-badge="suspected"]')?.textContent).toContain('疑似卡死')

    expect(nodeEl('w1')?.getAttribute('data-cluster-arbitration')).toBe('arbitrating')
    expect(nodeEl('w1')?.getAttribute('data-cluster-arbitration-silence')).toBe('16000')
    expect(q('[data-cluster-arbitration-badge="arbitrating"]')?.textContent).toContain('仲裁中')

    expect(nodeEl('w2')?.getAttribute('data-cluster-arbitration')).toBe('terminated')
    expect(q('[data-cluster-arbitration-badge="terminated"]')?.textContent).toContain('已终止')

    expect(nodeEl('w3')?.getAttribute('data-cluster-arbitration')).toBeNull()
  })

  it('arbitrating 禁用终止入口并显示「仲裁中」；terminated 保留「已终止」提示', () => {
    renderPanel()

    const arbitrating = terminateAction('w1')
    expect(arbitrating, '自检：w1 终止入口存在').not.toBeNull()
    expect(arbitrating?.disabled).toBe(true)
    expect(arbitrating?.textContent).toContain('仲裁中')
    expect(arbitrating?.getAttribute('title')).toContain('仲裁中')

    const terminated = terminateAction('w2')
    expect(terminated, '自检：w2 终止入口存在').not.toBeNull()
    expect(terminated?.disabled).toBe(true)
    expect(terminated?.getAttribute('title')).toContain('已终止')

    // R5-07：unknown 非运行态 ⇒ 终止入口置灰（不提供测试旁路）。
    const unknown = terminateAction('w3')
    expect(unknown, '自检：w3（unknown）终止入口存在（禁用态）').not.toBeNull()
    expect(unknown?.disabled).toBe(true)
    expect(unknown?.getAttribute('title')).toContain('未知状态')
    expect(terminateAction('root'), '根节点无终止入口规则不变').toBeNull()
  })

  it('叠加态不替代 state 渲染；6 桶统计不变', () => {
    const { vm } = renderPanel()

    expect(nodeEl('w1')?.getAttribute('data-cluster-state')).toBe('running')
    expect(nodeEl('w1')?.getAttribute('data-cluster-bucket')).toBe('running')
    expect(nodeEl('w2')?.getAttribute('data-cluster-state')).toBe('running')
    expect(nodeEl('w2')?.getAttribute('data-cluster-bucket')).toBe('running')

    const stats = q('[data-cluster-stats]')
    expect(stats, '自检：统计行锚点命中 > 0').not.toBeNull()
    expect(stats?.getAttribute('data-cluster-stat-running')).toBe('2')
    expect(stats?.getAttribute('data-cluster-stat-unknown')).toBe('1')
    expect(stats?.getAttribute('data-cluster-stat-terminated')).toBe('0')
    expect(stats?.getAttribute('data-cluster-stat-total')).toBe('3')
    expect(vm.stats.terminated).toBe(0)
  })
})

describe('B6 红先证（判据非恒真）', () => {
  it('反事实「叠加态写进 state」必抛', () => {
    renderPanel()
    expect(nodeEl('w1')?.getAttribute('data-cluster-state')).toBe('running')
    expect(() => expect(nodeEl('w1')?.getAttribute('data-cluster-state')).toBe('arbitrating')).toThrow()
  })

  it('反事实「terminated 计入 6 桶」必抛', () => {
    renderPanel()
    const stats = q('[data-cluster-stats]')
    expect(stats?.getAttribute('data-cluster-stat-terminated')).toBe('0')
    expect(() => expect(stats?.getAttribute('data-cluster-stat-terminated')).toBe('1')).toThrow()
  })
})
