/**
 * f27 WP-B（B2/IS2）：集群树可视组件 browser 组件测试（通道 A，真实 Chromium headless）。
 *
 * 依据（AGENTS.md §4.8）：只走 `renderer-browser` project；`vi.mock` 一律 `@renderer/...` alias 形式；
 * mock 导出面 = EventService 真实导出面（`EVENT_NAMES` / `EventEmitter`），用桩实现替代 emit 观测。
 *
 * 判据（checklist §二 WP-B / spec §四 F1/F2）：
 * - F1：整树渲染（DOM 节点数 = VM 节点数）+ 节点状态桶可辨 + 统计行 `data-*` 与 VM `stats` 一致；
 * - F2（**W1-β / G4 / R4-2 反向锁改写，2026-10-24**）：点击节点 = 选中 + 聚焦 + 开卡，
 *   **绝不导航**（`onNavigate` 0 次 / `emit` 0 次）；跳转只走卡片 `[data-jump-session]`；
 * - 边界：空树（无根）/仅根 / 孤儿碎片（父缺失不静默丢弃、不伪造主根链）。
 *
 * ── 旧口径逐字引文（V10.3 起失效；保留以便回溯，不静默删除）───────────────────────
 *   `- F2：点击节点 → `NAVIGATE_SUBAGENT`，payload 的 `navChain` = 根 → … → 目标（完整祖先链）；`
 *
 *   describe('f27 WP-B：点进（F2，NAVIGATE_SUBAGENT + 完整 navChain）', () => {
 *     it('点击深层节点 → emit NAVIGATE_SUBAGENT，navChain = 根→…→目标', () => {
 *       fireEvent.click(target as Element)
 *       expect(mocks.emit, '自检：导航事件确实发生').toHaveBeenCalledTimes(1)
 *       expect(mocks.emit).toHaveBeenCalledWith('NAVIGATE_SUBAGENT', {
 *         childSessionId: 'w1a',
 *         ref: '子任务甲一',
 *         navChain: ['root', 'w1', 'w1a']
 *       })
 *     })
 *
 *     it('点击根节点（主会话）→ navChain=[rootId]（回到主会话视图，不造第二通路）', () => {
 *       fireEvent.click(root as Element)
 *       expect(mocks.emit).toHaveBeenCalledWith('NAVIGATE_SUBAGENT', {
 *         childSessionId: 'root', ref: '主会话', navChain: ['root']
 *       })
 *     })
 *
 *     it('宿主接管导航（onNavigate）→ 仅回调目标 id、组件不 emit（防双发）', () => {
 *       fireEvent.click(target as Element)
 *       expect(onNavigate, '自检：宿主导航回调确实发生').toHaveBeenCalledTimes(1)
 *       expect(onNavigate).toHaveBeenCalledWith('w1a')
 *       expect(mocks.emit, '宿主接管时组件不得再 emit（防双发）').not.toHaveBeenCalled()
 *     })
 *   })
 *
 *   it('孤儿碎片（父缺失）…不伪造 navChain', () => {
 *     fireEvent.click(target as Element)
 *     expect(mocks.emit, '自检：孤儿节点点击仍发出导航事件').toHaveBeenCalledTimes(1)
 *     const payload = mocks.emit.mock.calls[0][1] as Record<string, unknown>
 *     expect(payload).not.toHaveProperty('navChain')
 *   })
 * ────────────────────────────────────────────────────────────────────────────────
 * **失效原因（V10.3 / 组契约 §四）**：C6 已改为「点击 = 选中 + 聚焦 + 开卡，绝不导航」；
 * `onNavigate` 是宿主回调，**只由卡片跳转按钮**使用（node.id = 真实 eureka 子会话 id）。
 * 点击语义的旧断言（emit + navChain）随之作废；`buildClusterNavChain` 仍保留，改由
 * `[data-nav-path]` 承载（非法/孤儿 ⇒ null，不伪造）。
 *
 * 机测纪律（AGENTS.md §4.13）：每案先断言目标 `[data-cluster-*]` 锚点命中 > 0（器械自检）；
 * 文末「红先证」两案以反事实断言期望 `AssertionError`（判据非恒真）。
 *
 * 证据：test_reports/f27/wp-b/**；R4-2 证据 = test_reports/f27/r4/{red,green}/R4-2_camera_*.log
 */
import { fireEvent, render } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import {
  buildClusterTree,
  layoutClusterTree,
  type BuildClusterTreeInput
} from '@renderer/services/subagent/clusterTree'
import type { SubagentState } from '@renderer/services/subagent/subagentState'

import ClusterTreePanel, { buildClusterNavChain } from '../ClusterTreePanel'

const mocks = vi.hoisted(() => ({
  emit: vi.fn(),
  on: vi.fn(() => vi.fn())
}))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT' },
  EventEmitter: { emit: mocks.emit, on: mocks.on }
}))

const STATES: Record<string, SubagentState> = {
  root: 'running',
  w1: 'running',
  w1a: 'succeeded',
  w2: 'blocked',
  w3: 'failed',
  w4: 'unknown'
}

const TREE: BuildClusterTreeInput = {
  rootId: 'root',
  nodes: [
    { id: 'root', parentId: null, displayName: '主会话' },
    { id: 'w1', parentId: 'root', displayName: '工作包甲', identity: { name: 'worker-a', kind: 'task' } },
    { id: 'w1a', parentId: 'w1', displayName: '子任务甲一', identity: { name: 'worker-a1', kind: 'task' } },
    { id: 'w2', parentId: 'root', displayName: '工作包乙', identity: { name: 'worker-b', kind: 'task' } },
    { id: 'w3', parentId: 'root', displayName: '工作包丙', identity: { governance_type: 'gn004' } },
    { id: 'w4', parentId: 'root', displayName: '未登记子会话' }
  ],
  stateOf: (id) => STATES[id]
}

const ORPHAN_TREE: BuildClusterTreeInput = {
  rootId: 'root',
  nodes: [
    { id: 'root', parentId: null, displayName: '主会话' },
    { id: 'orphan', parentId: 'missing-parent', displayName: '孤儿甲' },
    { id: 'orphanChild', parentId: 'orphan', displayName: '孤儿甲一' }
  ],
  stateOf: () => 'running'
}

const renderPanel = (input: BuildClusterTreeInput = TREE, onNavigate?: (id: string) => void) => {
  const vm = buildClusterTree(input)
  const layout = layoutClusterTree(vm)
  const view = render(<ClusterTreePanel vm={vm} layout={layout} onNavigate={onNavigate} />)
  return { vm, layout, ...view }
}

const nodeEl = (id: string): Element | null => document.querySelector(`[data-cluster-node="${id}"]`)

const statEl = (key: string): HTMLElement | null =>
  document.querySelector(`[data-cluster-stats]`)?.querySelector(`[data-cluster-stat="${key}"]`) as HTMLElement | null

const jumpButton = (): HTMLButtonElement | null =>
  document.querySelector('[data-jump-session]') as HTMLButtonElement | null

beforeEach(() => {
  mocks.emit.mockReset()
})

describe('f27 WP-B：整树渲染 + 状态可辨 + 统计行（F1）', () => {
  it('渲染 VM 全部节点；根=主会话；状态桶/角色经唯一口径派生；统计行与 stats 一致', () => {
    const { vm } = renderPanel()
    const nodes = Array.from(document.querySelectorAll('[data-cluster-node]'))

    // 器械自检：目标锚点命中 > 0（观测动作确实发生）
    expect(nodes.length, '自检：树节点锚点命中 > 0').toBeGreaterThan(0)
    expect(nodes.length).toBe(vm.order.length)
    expect(vm.order.length).toBe(6)

    // 根 = 主会话（先序首位 / depth 0）
    expect(nodes[0].getAttribute('data-cluster-node')).toBe('root')
    expect(nodes[0].getAttribute('data-cluster-depth')).toBe('0')

    // 状态可辨（桶 = WP-A bucketOfState 派生，非组件就地判定）
    expect(nodeEl('w1')?.getAttribute('data-cluster-bucket')).toBe('running')
    expect(nodeEl('w1a')?.getAttribute('data-cluster-bucket')).toBe('completed')
    expect(nodeEl('w2')?.getAttribute('data-cluster-bucket')).toBe('blocked')
    expect(nodeEl('w3')?.getAttribute('data-cluster-bucket')).toBe('terminated')
    expect(nodeEl('w3')?.getAttribute('data-cluster-state')).toBe('failed')
    expect(nodeEl('w3')?.getAttribute('data-cluster-terminated')).toBe('true')
    expect(nodeEl('w4')?.getAttribute('data-cluster-bucket')).toBe('unknown')

    // 角色视觉源 = 注册表（worker / reviewer / unknown）
    expect(nodeEl('w1')?.getAttribute('data-cluster-role')).toBe('worker')
    expect(nodeEl('w3')?.getAttribute('data-cluster-role')).toBe('reviewer')
    expect(nodeEl('w4')?.getAttribute('data-cluster-role')).toBe('unknown')

    // 统计行（子会话口径，不含根）：1 running / 1 completed / 1 terminated / 5 total
    const stats = document.querySelector('[data-cluster-stats]') as HTMLElement
    expect(stats, '自检：统计行锚点命中 > 0').not.toBeNull()
    expect(stats.getAttribute('data-cluster-stat-running')).toBe('1')
    expect(stats.getAttribute('data-cluster-stat-completed')).toBe('1')
    expect(stats.getAttribute('data-cluster-stat-terminated')).toBe('1')
    expect(stats.getAttribute('data-cluster-stat-blocked')).toBe('1')
    expect(stats.getAttribute('data-cluster-stat-unknown')).toBe('1')
    expect(stats.getAttribute('data-cluster-stat-total')).toBe('5')
    expect(statEl('running')?.textContent).toContain('运行')
    expect(statEl('running')?.textContent).toContain('1')
    expect(statEl('total')?.textContent).toContain('总计')
  })
})

describe('f27 WP-B：点击语义（V10.3 C6：选中 + 聚焦 + 开卡，绝不导航）', () => {
  it('点击深层节点 → 聚焦 + 开卡；onNavigate / emit 均 0 次（旧口径已作废，见文件头引文）', () => {
    const onNavigate = vi.fn()
    renderPanel(TREE, onNavigate)
    const target = nodeEl('w1a')
    expect(target, '自检：目标节点锚点命中 > 0').not.toBeNull()

    fireEvent.click(target as Element)

    expect(onNavigate, '点击不得直接导航（跳转独立于点击）').toHaveBeenCalledTimes(0)
    expect(mocks.emit, '点击不得 emit NAVIGATE_SUBAGENT').toHaveBeenCalledTimes(0)
    expect(
      document.querySelector('[data-cluster-node="w1a"][data-focused="true"]'),
      '点击后目标节点必须聚焦（data-focused=true）'
    ).not.toBeNull()
    expect(document.querySelector('[data-cluster-card]'), '点击必须开节点卡（原始任务收纳）').not.toBeNull()

    // 负例（红先证）：反事实「点击触发 emit」必抛 AssertionError
    expect(() => expect(mocks.emit).toHaveBeenCalled()).toThrow()
  })

  it('点击根节点（主会话）→ 同样只聚焦开卡；根节点跳转按钮禁用', () => {
    const onNavigate = vi.fn()
    renderPanel(TREE, onNavigate)
    const root = nodeEl('root')
    expect(root, '自检：根节点锚点命中 > 0').not.toBeNull()

    fireEvent.click(root as Element)

    expect(mocks.emit, '根节点点击亦不导航').toHaveBeenCalledTimes(0)
    expect(onNavigate).toHaveBeenCalledTimes(0)
    expect(document.querySelector('[data-cluster-node="root"][data-focused="true"]')).not.toBeNull()

    const jump = jumpButton()
    expect(jump, '自检：根节点卡片跳转按钮命中 > 0').not.toBeNull()
    expect(jump?.disabled, '根节点 = 主会话自身，无需跳转').toBe(true)
    expect((jump?.getAttribute('title') ?? '').length, '禁用必须给出 title 说明').toBeGreaterThan(0)
  })

  it('宿主跳转（卡片按钮）→ 真实 onNavigate(node.id)；navChain 由 data-nav-path 承载', () => {
    const onNavigate = vi.fn()
    renderPanel(TREE, onNavigate)
    const target = nodeEl('w1a')
    expect(target, '自检：目标节点锚点命中 > 0').not.toBeNull()
    fireEvent.click(target as Element)

    const jump = jumpButton()
    expect(jump, '自检：跳转按钮锚点命中 > 0').not.toBeNull()
    expect(jump?.disabled).toBe(false)
    fireEvent.click(jump as HTMLButtonElement)

    expect(onNavigate, '自检：宿主跳转回调确实发生').toHaveBeenCalledTimes(1)
    expect(onNavigate).toHaveBeenCalledWith('w1a')
    expect(mocks.emit, '跳转走宿主回调，组件不得再 emit（防双发）').not.toHaveBeenCalled()
    expect(document.querySelector('[data-nav-path]')?.getAttribute('data-nav-path')).toBe('root > w1 > w1a')
  })
})

describe('f27 WP-B：空树 / 孤儿边界', () => {
  it('仅根（无委派）→ 1 节点 + 统计全 0（不因零子会话丢根）', () => {
    const { unmount } = renderPanel({ rootId: 'root', nodes: [] })
    const nodes = Array.from(document.querySelectorAll('[data-cluster-node]'))
    expect(nodes.length, '自检：仅根场景节点锚点命中 > 0').toBe(1)
    expect(nodes[0].getAttribute('data-cluster-node')).toBe('root')

    const stats = document.querySelector('[data-cluster-stats]') as HTMLElement
    expect(stats.getAttribute('data-cluster-stat-running')).toBe('0')
    expect(stats.getAttribute('data-cluster-stat-completed')).toBe('0')
    expect(stats.getAttribute('data-cluster-stat-terminated')).toBe('0')
    expect(stats.getAttribute('data-cluster-stat-total')).toBe('0')
    unmount()
  })

  it('完全空树（无根）→ 0 节点 + 显式空态（不静默留白）', () => {
    renderPanel({ rootId: '', nodes: [] })
    expect(document.querySelectorAll('[data-cluster-node]').length).toBe(0)
    const empty = document.querySelector('[data-cluster-empty="true"]')
    expect(empty, '自检：空态锚点命中 > 0').not.toBeNull()
  })

  it('孤儿碎片（父缺失）不被静默丢弃；无法构成主根链时不伪造 navChain', () => {
    const onNavigate = vi.fn()
    const { vm } = renderPanel(ORPHAN_TREE, onNavigate)
    expect(vm.order).toEqual(['root', 'orphan', 'orphanChild'])

    const nodes = Array.from(document.querySelectorAll('[data-cluster-node]'))
    expect(nodes.length, '自检：孤儿场景节点锚点命中 > 0').toBe(3)
    expect(buildClusterNavChain(vm, 'orphanChild'), '孤儿子树不属于 main root：链为 null').toBeNull()

    const target = nodeEl('orphanChild')
    expect(target, '自检：孤儿子节点锚点命中 > 0').not.toBeNull()
    fireEvent.click(target as Element)

    // V10.3：点击 = 选中 + 聚焦（不再 emit）；跳转按钮仍可用（宿主回调）
    expect(mocks.emit, '点击不再 emit（V10.3 C6）').toHaveBeenCalledTimes(0)
    expect(onNavigate).toHaveBeenCalledTimes(0)
    expect(document.querySelector('[data-cluster-node="orphanChild"][data-focused="true"]')).not.toBeNull()

    const card = document.querySelector('[data-cluster-card="orphanChild"]')
    expect(card, '自检：孤儿卡片锚点命中 > 0').not.toBeNull()
    // 负例：不得伪造根→目标祖先链
    expect(card?.getAttribute('data-nav-path'), 'navChain=null ⇒ 不得写 data-nav-path').toBeNull()
    expect(() => expect(card?.getAttribute('data-nav-path')).not.toBeNull()).toThrow()
  })

  it('孤儿节点 + 无宿主回调 → 跳转禁用且不 emit（不伪造导航）', () => {
    renderPanel(ORPHAN_TREE)
    const target = nodeEl('orphanChild')
    expect(target, '自检：孤儿子节点锚点命中 > 0').not.toBeNull()
    fireEvent.click(target as Element)

    const jump = jumpButton()
    expect(jump, '自检：跳转按钮锚点命中 > 0').not.toBeNull()
    expect(jump?.disabled, '无宿主回调 ⇒ 禁用（禁止映射会话/造页）').toBe(true)
    expect(mocks.emit, '禁用态不得 emit').toHaveBeenCalledTimes(0)
  })
})

describe('f27 WP-B：红先证（两跑制；判据非恒真）', () => {
  it('红先证：navChain 完整性判据可红（反事实期望 → AssertionError）', () => {
    renderPanel(TREE)
    fireEvent.click(nodeEl('w1a') as Element)
    const navPath = document.querySelector('[data-nav-path]')?.getAttribute('data-nav-path')
    expect(navPath).toBe('root > w1 > w1a')
    expect(() => expect(navPath).toBe('w1 > w1a')).toThrow()
  })

  it('红先证：统计行计数判据可红（反事实计数 → AssertionError）', () => {
    renderPanel()
    const stats = document.querySelector('[data-cluster-stats]') as HTMLElement
    expect(stats.getAttribute('data-cluster-stat-running')).toBe('1')
    expect(() => expect(stats.getAttribute('data-cluster-stat-running')).toBe('2')).toThrow()
  })
})
