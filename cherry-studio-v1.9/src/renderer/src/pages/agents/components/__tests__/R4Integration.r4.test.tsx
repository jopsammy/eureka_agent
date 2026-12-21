/**
 * W1-β / G4 / R4-7「集成接线」机测（通道 A，真实 Chromium headless）。
 *
 * 契约真相源：
 * - G4 组级契约 `test_reports/f27/r4/G4_GROUP_CONTRACT.md` §二（DOM 双命名）/§三（9 态 / 6 桶）/
 *   §四（镜头/全屏）/§五（标签预算）/§六（动效）/§七（信息层 / 卡片 / 归档 / 治理）/§八（测试纪律）；
 * - 冻结样张 `test_reports/f27/redesign/v10.3-frozen/index.html`：88-100（stage/label）、574（body 属性）、
 *   2070-2100（setScene 只读/归档）；`NOTES.md` §6 / §6.1 / §7；
 * - 各叶交付件（本叶只做接线，不重写）：`CubeNode` / `LabelLayer` / `ClusterTreeCanvas` /
 *   `ClusterTreeCard` / `ClusterTreeArchive` / `GovernanceDock` / `ClusterTreeHud`。
 *
 * 判据（R4-7）：
 * - 视觉不变量：body 材质语法 / 零图例 / 节点内 rect=0 / body-ratio=1 / running 有 sweep+arc、completed 无；
 * - 交互：点击 = 聚焦 + 开卡（onNavigate 0 次）；卡片跳转 = `onNavigate(node.id)` 一次；全屏开关唯一且可逆；
 * - 信息层：6 桶文字计数守恒；筛选一次 opacity=.08、复位 1；
 * - 标签：1600×980 全屏 `data-label-budget="22/24"`；
 * - 归档：`[data-cluster-archive-root]` 存在；缩略图内 `[data-node]` / `[data-label]` = 0；
 * - 治理：`[data-gov-dock-toggle]` 默认折叠（无成员行），展开后三族 + unknown 单列；整页 `[data-gov-node]=0`。
 *
 * 说明（诚实接线）：包含归档时节点卡按契约 `readonly=true`（跳转禁用）。因此跳转正向断言在
 * 「同一面板 rerender 去掉 archive」后执行——不伪造可跳转的只读卡。
 *
 * 机测纪律（AGENTS.md §4.13 / G4 §八）：每类锚点先断言命中 > 0（器械自检）；≥2 条反事实断言
 * 期望 `AssertionError`（红先证，判据非恒真）。
 */
import { page } from '@vitest/browser/context'
import { cleanup, fireEvent, render, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import {
  buildClusterTree,
  layoutClusterTree,
  type ClusterTreeSourceNode,
  type ClusterTreeVM
} from '@renderer/services/subagent/clusterTree'
import type { SubagentState } from '@renderer/services/subagent/subagentState'
import { buildGovernanceGroupVM, governanceFamilyOf } from '@renderer/services/subagent/governanceGroup'
import {
  buildTurnArchive,
  createTurnSnapshot,
  type TurnArchiveRecord,
  type TurnArchiveVM
} from '@renderer/services/subagent/turnArchive'
import { mergeDelegatedSessions } from '@renderer/hooks/agents/useDelegatedSessions'
import type { ChildSessionEntity } from '@renderer/types'
import { MessageBlockType, type SubagentMessageBlock } from '@renderer/types/newMessage'

import ClusterTreePanel from '../ClusterTreePanel'
import { buildHostClusterTree, hostGovernanceIdentityOf } from '../ClusterTreeTrigger'
import { clusterFsSnapshot, toggleClusterFs } from '../ClusterTreeCanvas'

const mocks = vi.hoisted(() => ({ emit: vi.fn(), on: vi.fn(() => vi.fn()) }))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT' },
  EventEmitter: { emit: mocks.emit, on: mocks.on }
}))

const NINE_STATES: SubagentState[] = [
  'requested',
  'spawning',
  'running',
  'blocked',
  'settling',
  'succeeded',
  'failed',
  'cancelled',
  'unknown'
]

/** 治理成员身份（R3 口径：显式 governance_type；unknown 仅 source=governance）。 */
const GOVERNANCE_IDENTITIES: Record<string, unknown> = {
  'g-geass': { governance_type: 'geass' },
  'g-homura': { governance_type: 'homura' },
  'g-gn004': { governance_type: 'GN-004' },
  'g-unknown': { source: 'governance' }
}

const GOVERNANCE_STATES: Record<string, SubagentState> = {
  'g-geass': 'running',
  'g-homura': 'succeeded',
  'g-gn004': 'failed',
  'g-unknown': 'unknown'
}

/** 50 节点（≥44 保证 1600 全屏 22/24）；9 态 + 4 治理成员 + 36 填充。 */
const FILLER_COUNT = 36

const buildNodes = (): ClusterTreeSourceNode[] => {
  const nodes: ClusterTreeSourceNode[] = [
    { id: 'root', parentId: null, displayName: '主会话' },
    ...NINE_STATES.map((state) => ({ id: `n-${state}`, parentId: 'root', displayName: state })),
    ...Object.keys(GOVERNANCE_STATES).map((id) => ({ id, parentId: 'root', displayName: id })),
    ...Array.from({ length: FILLER_COUNT }, (_, index) => ({
      id: `f-${index}`,
      parentId: 'root',
      displayName: `填充 ${index}`
    }))
  ]
  return nodes
}

const stateOf = (id: string): SubagentState => {
  if (id === 'root') return 'running'
  if (id.startsWith('n-')) return id.slice(2) as SubagentState
  if (GOVERNANCE_STATES[id]) return GOVERNANCE_STATES[id]
  return 'succeeded'
}

const makeVm = (): ClusterTreeVM =>
  buildClusterTree({
    rootId: 'root',
    rootInputId: 'msg_current',
    nodes: buildNodes(),
    stateOf
  })

const makeHistory = (): TurnArchiveRecord[] => [
  createTurnSnapshot({
    vm: buildClusterTree({
      rootId: 'ses_h1',
      rootInputId: 'msg_h1',
      nodes: [
        { id: 'ses_h1', parentId: null, displayName: '历史回合 1' },
        { id: 'h1-child', parentId: 'ses_h1', displayName: '历史子 1' }
      ],
      stateOf: () => 'succeeded'
    }),
    originInputId: 'msg_h1',
    rootInputSummary: '历史回合一',
    createdAt: '2026-10-23T10:00:00.000Z'
  }),
  createTurnSnapshot({
    vm: buildClusterTree({
      rootId: 'ses_h2',
      rootInputId: 'msg_h2',
      nodes: [
        { id: 'ses_h2', parentId: null, displayName: '历史回合 2' },
        { id: 'h2-child', parentId: 'ses_h2', displayName: '历史子 2' }
      ],
      stateOf: () => 'failed'
    }),
    originInputId: 'msg_h2',
    rootInputSummary: '历史回合二',
    createdAt: '2026-10-22T10:00:00.000Z'
  })
]

const makeArchive = (vm: ClusterTreeVM, history: TurnArchiveRecord[]): TurnArchiveVM =>
  buildTurnArchive({ vm, rootInputId: 'msg_current', history, rootInputSummary: '当前回合' })

const q = <T extends Element = HTMLElement>(selector: string): T | null =>
  document.querySelector(selector) as T | null
const qa = (selector: string): Element[] => Array.from(document.querySelectorAll(selector))
const bodyAttr = (name: string): string | null => document.body.getAttribute(name)
const opacityOf = (el: Element | null): number => Number(getComputedStyle(el as Element).opacity)

const renderIntegrated = (
  options: { archive?: TurnArchiveVM | null; onNavigate?: (id: string) => void } = {}
) => {
  const vm = makeVm()
  const layout = layoutClusterTree(vm)
  const history = makeHistory()
  const archive = options.archive === undefined ? makeArchive(vm, history) : options.archive
  const identities = GOVERNANCE_IDENTITIES
  const renderPanel = (nextArchive: TurnArchiveVM | null) => (
    <ClusterTreePanel
      vm={vm}
      layout={layout}
      archive={nextArchive}
      identityOf={(id) => identities[id]}
      onNavigate={options.onNavigate}
    />
  )
  const view = render(renderPanel(archive))
  expect(qa('[data-cluster-node]').length, '自检：树节点锚点命中 > 0').toBeGreaterThan(0)
  return { vm, layout, archive, view, renderPanel }
}

beforeEach(() => {
  mocks.emit.mockReset()
  delete document.body.dataset.fs
  delete document.body.dataset.statusFilter
  delete document.body.dataset.readonly
})

afterEach(async () => {
  cleanup()
  if (clusterFsSnapshot()) toggleClusterFs()
  delete document.body.dataset.fs
  delete document.body.dataset.statusFilter
  delete document.body.dataset.readonly
  delete document.body.dataset.labelBudget
  delete document.body.dataset.labelCount
  delete document.body.dataset.labelForced
  delete document.body.dataset.labelOverflow
  delete document.body.dataset.motionActive
  delete document.body.dataset.idleStatic
  delete document.body.dataset.bg
  document.body.removeAttribute('data-state-grammar')
  await page.viewport(1280, 900)
})

describe('R4-7 集成：视觉不变量 / 信息层 / 归档治理 / 交互 / 标签', () => {
  it('整面板渲染后统一断言（含归档 + 治理成员）', async () => {
    await page.viewport(1600, 980)
    const onNavigate = vi.fn()
    const { vm, view, renderPanel } = renderIntegrated({ onNavigate })

    // ---- 器械自检（每类观测目标确实出现） ----
    expect(qa('[data-cluster-node]').length, '自检：节点 > 0').toBeGreaterThan(0)
    expect(qa('[data-scene-btn="archive"]').length, '自检：归档 tab > 0').toBe(1)
    expect(qa('[data-gov-dock-toggle]').length, '自检：治理 chip / dock 开关 > 0').toBe(1)
    expect(qa('[data-status-count]').length, '自检：6 桶计数 > 0').toBe(6)
    expect(qa('[data-cluster-fs-toggle]').length, '自检：最大化开关 > 0').toBe(1)

    // ---- 视觉不变量（C2 / C6） ----
    expect(bodyAttr('data-state-grammar'), 'DOM-CUBE-GRAMMAR').toBe('material')
    expect(qa('[data-cluster-stat="legend"]').length, 'P-DOM-LEGEND：无图例').toBe(0)
    // 红先证（反事实）：图例若被算成 1，本断言必抛
    expect(() => expect(qa('[data-cluster-stat="legend"]').length).toBe(1)).toThrow()

    expect(qa('[data-cluster-node] rect').length, 'DOM-NODE-RECT-ZERO').toBe(0)
    // 红先证（反事实）：节点内若出现 1 个 rect，本断言必抛
    expect(() => expect(qa('[data-cluster-node] rect').length).toBe(1)).toThrow()

    const themedNodes = qa('[data-cluster-node]')
    expect(
      themedNodes.every((node) => node.getAttribute('data-body-ratio') === '1'),
      'body-ratio 恒 1'
    ).toBe(true)

    expect(
      qa('[data-cluster-node][data-cluster-state="running"] [data-highlight-sweep]').length,
      'running 必须有移动高光'
    ).toBeGreaterThan(0)
    expect(
      qa('[data-cluster-node][data-cluster-state="running"] [data-orbit-arc]').length,
      'running 必须有外侧单弧'
    ).toBeGreaterThan(0)
    expect(
      qa('[data-cluster-node][data-cluster-state="succeeded"] [data-highlight-sweep]').length,
      'completed 无循环高光'
    ).toBe(0)
    expect(
      qa('[data-cluster-node][data-cluster-state="succeeded"] [data-orbit-arc]').length,
      'completed 无循环弧'
    ).toBe(0)

    // ---- 信息层：6 桶守恒 + 筛选 ----
    // 反向锁改写（R4-8 C4）：旧断言为「sum === vm.stats.total」（当时面板渲染全量 vm）。
    // 物理剔除治理节点后，HUD/画布一律以 `governance.main` 为口径，故守恒基准改为主树 total。
    // 旧表述引文：`expect(sum, '6 桶计数之和 = total').toBe(vm.stats.total)`。
    const mainVm = buildGovernanceGroupVM({ vm, identityOf: (id) => GOVERNANCE_IDENTITIES[id] }).main
    const counts = qa('[data-status-count]')
    const sum = counts.reduce((acc, el) => acc + Number(el.querySelector('b')?.textContent ?? 0), 0)
    expect(sum, '6 桶计数之和 = 主树 total（治理节点已物理剔除）').toBe(mainVm.stats.total)
    expect(mainVm.stats.total, '主树 total = 全量 - 治理成员').toBe(vm.stats.total - 4)

    fireEvent.click(q('[data-status-count="blocked"]') as HTMLElement)
    expect(bodyAttr('data-status-filter'), '点击计数 = 筛选').toBe('blocked')
    const blockedNode = q('[data-cluster-node="n-blocked"]')
    const completedNode = q('[data-cluster-node="n-succeeded"]')
    expect(blockedNode, '自检：blocked 节点命中 > 0').not.toBeNull()
    expect(completedNode, '自检：completed 节点命中 > 0').not.toBeNull()
    expect(opacityOf(blockedNode), '匹配节点保持 1').toBeCloseTo(1, 3)
    expect(opacityOf(completedNode), '非匹配节点 opacity=.22').toBeCloseTo(0.22, 3)
    fireEvent.click(q('[data-status-count="blocked"]') as HTMLElement)
    expect(bodyAttr('data-status-filter'), '再点清除筛选').toBeNull()
    expect(opacityOf(completedNode), '清除后复位 1').toBeCloseTo(1, 3)

    // ---- 归档：真 tab（同区域换内容；Canvas 卸载）+ 缩略图内无节点/标签 ----
    const archiveTab = q('[data-scene-btn="archive"]') as HTMLElement
    const currentTab = q('[data-scene-btn="current"]') as HTMLElement
    expect(archiveTab, '自检：归档 tab 命中 > 0').not.toBeNull()
    fireEvent.click(archiveTab)
    expect(archiveTab.getAttribute('aria-selected'), '归档 tab active').toBe('true')
    expect(q('[data-cluster-iso-stage]'), '归档场景 Canvas 必须卸载').toBeNull()
    expect(q('[data-cluster-archive-view] [data-cluster-archive]'), '归档视图已接线（同区域）').not.toBeNull()
    expect(qa('[data-thumb]').length, '自检：缩略图命中 > 0').toBeGreaterThan(0)
    expect(qa('[data-thumb] [data-node]').length, 'DOM-THUMB-NO-NODE').toBe(0)
    expect(qa('[data-thumb] [data-label]').length, 'DOM-THUMB-NO-LABEL').toBe(0)
    // 归档底栏 = 只读单行；当前态的筛选 / 相机控件一并卸载
    expect(qa('[data-status-count]').length, '归档态不渲染当前态筛选').toBe(0)
    expect(q('[data-cluster-zoom-percent]'), '归档态不渲染相机仪表').toBeNull()
    const backToCurrent = q<HTMLElement>('[data-cluster-return-current]')
    expect(backToCurrent, '归档底栏有真「返回当前」').not.toBeNull()
    expect(backToCurrent?.textContent?.trim()).toBe('返回当前')

    fireEvent.click(backToCurrent as HTMLElement)
    expect(currentTab.getAttribute('aria-selected'), '返回当前 tab active').toBe('true')
    expect(q('[data-cluster-iso-stage]'), '回当前后 Canvas 恢复').not.toBeNull()
    expect(q('[data-cluster-archive-view]'), '归档区卸载').toBeNull()

    // ---- 治理：默认折叠 chip；展开后三族 + unknown 单列；整页无 data-gov-node ----
    expect(qa('[data-gov-dock-toggle]').length, '治理开关唯一').toBe(1)
    expect(qa('[data-gov-member]').length, '默认折叠：初始 DOM 不含成员行').toBe(0)
    expect(qa('[data-gov-node]').length, '整页主树零治理节点').toBe(0)

    fireEvent.click(q('[data-gov-dock-toggle]') as HTMLElement)
    expect(qa('[data-gov-member]').length, '自检：展开后成员行命中 > 0').toBe(4)
    for (const family of ['geass', 'homura', 'gn004', 'unknown']) {
      expect(q(`[data-gov-family="${family}"]`), `自检：${family} 族存在`).not.toBeNull()
    }
    expect(q('[data-gov-family="geass"]')?.getAttribute('data-gov-family-count')).toBe('1')
    expect(q('[data-gov-family="homura"]')?.getAttribute('data-gov-family-count'), 'unknown 不并入 homura').toBe('1')
    expect(q('[data-gov-family="gn004"]')?.getAttribute('data-gov-family-count')).toBe('1')
    expect(q('[data-gov-family="unknown"]')?.getAttribute('data-gov-family-count'), 'unknown 单列').toBe('1')
    expect(qa('[data-gov-node]').length, '展开 dock 也不得在主树标治理节点').toBe(0)
    // 红先证（反事实）：展开后若仍 0 成员行，本断言必抛
    expect(() => expect(qa('[data-gov-member]').length).toBe(0)).toThrow()

    // ---- 交互：点击 = 聚焦 + 开卡（不导航）；只读 body 不阻断可编辑树 ----
    const target = q('[data-cluster-node="n-running"]')
    expect(target, '自检：目标节点命中 > 0').not.toBeNull()
    fireEvent.click(target as HTMLElement)
    expect(onNavigate, '点击节点不得直接导航').toHaveBeenCalledTimes(0)
    expect(q('[data-cluster-card]'), 'DOM-PANEL-INPUT：点击后开卡').not.toBeNull()
    expect(q('[data-cluster-node="n-running"][data-focused="true"]'), '选中即聚焦').not.toBeNull()
    // 面板内归档 = 场景（sceneReadonly=false）⇒ 不得污染全局 body 只读；只读性由卡片自身承载。
    expect(document.body.dataset.readonly, 'sceneReadonly=false：面板同名场景不写 body 只读').toBeUndefined()

    // 卡片跳转：包含归档时 readonly ⇒ 禁用（不伪造可跳转）；去掉归档后跳转可用且只调一次。
    const readonlyJump = q<HTMLButtonElement>('[data-jump-session]')
    expect(readonlyJump, '自检：卡片跳转按钮命中 > 0').not.toBeNull()
    expect(readonlyJump?.disabled, '归档只读：跳转禁用').toBe(true)

    view.rerender(renderPanel(null))
    await waitFor(() => expect(document.body.dataset.readonly, '卸载归档后清理 body 只读').toBeUndefined())
    const jump = q<HTMLButtonElement>('[data-jump-session]')
    expect(jump, '自检：可编辑卡跳转按钮命中 > 0').not.toBeNull()
    expect(jump?.disabled, '非只读：跳转可用').toBe(false)
    fireEvent.click(jump as HTMLButtonElement)
    expect(onNavigate, '卡片跳转 = onNavigate(node.id) 一次').toHaveBeenCalledTimes(1)
    expect(onNavigate).toHaveBeenCalledWith('n-running')
    expect(mocks.emit, '跳转只走宿主回调，不 emit').toHaveBeenCalledTimes(0)

    // ---- 全屏：开关唯一，点两次 true → false ----
    const toggles = qa('[data-cluster-fs-toggle]')
    expect(toggles.length, '全屏开关恰好 1 个').toBe(1)
    fireEvent.click(toggles[0] as HTMLElement)
    expect(bodyAttr('data-fs'), '进入全屏').toBe('true')
    fireEvent.click(toggles[0] as HTMLElement)
    expect(bodyAttr('data-fs'), '退出全屏').toBe('false')

    // ---- 标签：1600×980 全屏 8/24（R5 第二批 #4：≤8）----
    fireEvent.click(toggles[0] as HTMLElement)
    await waitFor(() => expect(bodyAttr('data-label-budget'), 'DOM-LABEL-BUDGET').toBe('8/24'))
    const labels = qa('[data-label]')
    expect(labels.length, '自检：全屏标签确实渲染 > 0').toBeGreaterThan(0)
    expect(labels.length, '标签数 ≤ cap 24').toBeLessThanOrEqual(24)
    // 红先证（反事实）：预算若被算成 9/24，本断言必抛
    expect(() => expect(bodyAttr('data-label-budget')).toBe('9/24')).toThrow()

    // 视口复位后不影响其它用例（afterEach 负责最终回收；此处先退出全屏）。
    fireEvent.click(toggles[0] as HTMLElement)
    await waitFor(() => expect(bodyAttr('data-fs')).toBe('false'))
  })
})

// ============ R4-8 集成：治理物理剔除 + dock + 归档 toggle ============

const R48_IDENTITIES: Record<string, unknown> = {
  main: undefined,
  b1: { kind: 'task' },
  b1a: { kind: 'task' },
  g1: { governance_type: 'gn004' },
  g1a: { governance_type: 'gn004' },
  u1: { source: 'governance' }
}

const R48_STATES: Record<string, SubagentState> = {
  main: 'running',
  b1: 'running',
  b1a: 'succeeded',
  g1: 'running',
  g1a: 'blocked',
  u1: 'unknown'
}

const makeR48Vm = (): ClusterTreeVM =>
  buildClusterTree({
    rootId: 'main',
    nodes: [
      { id: 'main', parentId: null, displayName: '主会话' },
      { id: 'b1', parentId: 'main', displayName: '业务一' },
      { id: 'b1a', parentId: 'b1', displayName: '业务一甲' },
      { id: 'g1', parentId: 'main', displayName: 'GN-004', identity: R48_IDENTITIES.g1 },
      { id: 'g1a', parentId: 'g1', displayName: 'GN-004 子', identity: R48_IDENTITIES.g1a },
      { id: 'u1', parentId: 'main', displayName: '未标注治理', identity: R48_IDENTITIES.u1 }
    ],
    stateOf: (id) => R48_STATES[id]
  })

const makeR48History = (): TurnArchiveRecord[] => [
  createTurnSnapshot({
    vm: buildClusterTree({
      rootId: 'ses_h48',
      rootInputId: 'msg_h48',
      nodes: [
        { id: 'ses_h48', parentId: null, displayName: '历史回合 R4-8' },
        { id: 'h48-child', parentId: 'ses_h48', displayName: '历史子 R4-8' }
      ],
      stateOf: () => 'succeeded'
    }),
    originInputId: 'msg_h48',
    rootInputSummary: '历史回合 R4-8',
    createdAt: '2026-10-23T10:00:00.000Z'
  })
]

describe('R4-8 集成：治理物理剔除 / dock 可见 / 归档 toggle（缩略图无节点无标签）', () => {
  it('主树无治理节点；dock 展开有成员；归档展开后缩略图无节点/标签；data-gov-node=0', async () => {
    const vm = makeR48Vm()
    render(
      <ClusterTreePanel
        vm={vm}
        layout={layoutClusterTree(vm)}
        identityOf={(id) => R48_IDENTITIES[id]}
        archiveHistory={makeR48History()}
      />
    )

    // ---- 器械自检 ----
    expect(qa('[data-cluster-node]').length, '自检：主树节点命中 > 0').toBeGreaterThan(0)
    expect(qa('[data-scene-btn="archive"]').length, '自检：归档 tab 命中 > 0').toBe(1)
    expect(qa('[data-gov-dock-toggle]').length, '自检：治理开关命中 > 0').toBe(1)

    // ---- 治理物理剔除（主画布） ----
    expect(q('[data-cluster-node="g1"]'), '治理根不得进入主画布').toBeNull()
    expect(q('[data-cluster-node="g1a"]'), '治理后代不得进入主画布').toBeNull()
    expect(q('[data-cluster-node="u1"]'), 'unknown 不得进入主画布').toBeNull()
    expect(q('[data-cluster-node="b1"]'), '业务子 b1 仍在').not.toBeNull()
    expect(q('[data-cluster-node="b1a"]'), '业务子 b1a 仍在').not.toBeNull()
    expect(qa('[data-gov-node]').length, 'DOM-GOV-NODE-ZERO').toBe(0)

    // ---- 治理只进 dock ----
    fireEvent.click(q('[data-gov-dock-toggle]') as HTMLElement)
    expect(qa('[data-gov-member]').length, '自检：dock 成员行命中 > 0').toBeGreaterThan(0)
    expect(q('[data-gov-family="gn004"] [data-gov-member="g1"]'), 'dock 含 g1').not.toBeNull()
    expect(q('[data-gov-family="unknown"] [data-gov-member="u1"]'), 'unknown 单列').not.toBeNull()
    expect(qa('[data-gov-node]').length, '展开 dock 仍无 data-gov-node').toBe(0)

    // ---- 归档 tab（真场景）：Canvas 卸载；缩略图无节点/标签；不污染可编辑主树 ----
    fireEvent.click(q('[data-scene-btn="archive"]') as HTMLElement)
    await waitFor(() => expect(q('[data-cluster-archive]')).not.toBeNull())
    expect(q('[data-cluster-iso-stage]'), '归档态 Canvas 卸载（不是覆盖层）').toBeNull()
    expect(qa('[data-thumb]').length, '自检：缩略图命中 > 0').toBeGreaterThan(0)
    expect(qa('[data-thumb] [data-node]').length, 'DOM-THUMB-NO-NODE').toBe(0)
    expect(qa('[data-thumb] [data-label]').length, 'DOM-THUMB-NO-LABEL').toBe(0)
    expect(document.body.dataset.readonly, 'sceneReadonly=false：不设置 body 只读').toBeUndefined()
    fireEvent.click(q('[data-scene-btn="current"]') as HTMLElement)
    expect(q('[data-cluster-iso-stage]'), '返回当前后 Canvas 恢复').not.toBeNull()

    // 红先证（反事实）：若治理节点进入主画布，本断言必抛
    expect(() => expect(qa('[data-cluster-node="g1"]').length).toBe(1)).toThrow()
    expect(() => expect(qa('[data-thumb] [data-node]').length).toBeGreaterThan(0)).toThrow()
  })
})

// ============ R5 UX：Esc 分层（归档 → 面板；确认/卡片让行） ============

describe('R5 UX Esc 分层（Panel 持有 scene / confirm）', () => {
  it('归档态 Esc 回当前（不关面板）；卡片在场时让行；无内层时关面板', async () => {
    const vm = makeVm()
    const onClose = vi.fn()
    render(<ClusterTreePanel vm={vm} layout={layoutClusterTree(vm)} onClose={onClose} />)
    expect(qa('[data-cluster-node]').length, '自检：树节点命中 > 0').toBeGreaterThan(0)

    fireEvent.click(q('[data-scene-btn="archive"]') as HTMLElement)
    expect(q('[data-cluster-iso-stage]'), '归档态 Canvas 卸载').toBeNull()

    fireEvent.keyDown(document, { key: 'Escape' })
    await waitFor(() => expect(q('[data-cluster-iso-stage]'), 'Esc：归档 → 当前').not.toBeNull())
    expect(q('[data-scene-btn="current"]')?.getAttribute('aria-selected')).toBe('true')
    expect(onClose, '归档层 Esc 不得关面板').toHaveBeenCalledTimes(0)

    fireEvent.click(q('[data-cluster-node="n-running"]') as HTMLElement)
    expect(q('[data-card-close]'), '自检：卡片在场').not.toBeNull()
    fireEvent.keyDown(document, { key: 'Escape' })
    await waitFor(() => expect(q('[data-card-close]'), 'Esc：卡片先关').toBeNull())
    expect(onClose, '卡片层 Esc 不得关面板').toHaveBeenCalledTimes(0)

    fireEvent.keyDown(document, { key: 'Escape' })
    await waitFor(() => expect(onClose, '无内层时 Esc 关面板').toHaveBeenCalledTimes(1))

    // 红先证（反事实）：若归档层 Esc 直达面板（未做分层），则 0 次断言必抛
    expect(() => expect(onClose).toHaveBeenCalledTimes(0)).toThrow()
  })
})

// ============ R5 F1 真机回归（真实 store 形状；2026-10-24） ============

const F1_ROOT = 'session_1792593253893_fwntshddj'

/** 真实 `ChildSessionEntity` 行形状（含 F1b 的历史污染：governance_type 回落 name）。 */
const childRow = (over: {
  id: string
  name: string
  source: string
  governance_type: string | null
}): ChildSessionEntity =>
  ({
    id: over.id,
    name: over.name,
    agent_session_id: null,
    parent_session_id: F1_ROOT,
    source: over.source,
    governance_type: over.governance_type,
    created_at: '2026-10-24T04:46:17.628Z'
  }) as ChildSessionEntity

/** 真实 `SubagentMessageBlock` 形状（block-only 链路）。 */
const generalBlock = (): SubagentMessageBlock =>
  ({
    id: 'blk_subagent_session_general',
    messageId: 'msg_f1',
    type: MessageBlockType.SUBAGENT,
    status: 'writing',
    createdAt: '2026-10-24T04:46:17.628Z',
    subagent: { name: 'general', kind: 'task' },
    ref: 'task_ses_f1_general',
    childSessionId: 'session_general',
    parentSessionId: F1_ROOT,
    task: '执行 sleep 300 (@general subagent)'
  }) as unknown as SubagentMessageBlock

const f1Sessions = () =>
  mergeDelegatedSessions(
    [
      // F1b 污染源：task 行的 governance_type = name（"执行 sleep 300"）
      childRow({
        id: 'session_general',
        name: '执行 sleep 300',
        source: 'delegation',
        governance_type: '执行 sleep 300'
      }),
      childRow({ id: 'session_homura', name: 'Homura', source: 'governance', governance_type: 'homura' }),
      childRow({ id: 'session_gov_unknown', name: 'GN-004', source: 'governance', governance_type: null })
    ],
    [generalBlock()]
  )

const buildF1Vm = (generating: boolean) => {
  const sessions = f1Sessions()
  const vm = buildHostClusterTree({
    rootSessionId: F1_ROOT,
    rootInputId: null,
    delegatedSessions: sessions,
    generating,
    stateOfChild: (id) => (id === 'session_general' ? 'running' : 'succeeded')
  })
  const identityOf = hostGovernanceIdentityOf(sessions)
  const governance = buildGovernanceGroupVM({ vm, classify: (id) => governanceFamilyOf(identityOf(id)) })
  return { vm, identityOf, governance, sessions }
}

describe('R5 F1 真机回归：真实 block-only 子代理 + 根状态（不得再用 mock 掩盖）', () => {
  it('F1a 根 bucket = running（generating）/ completed（idle），不查子代理 registry', () => {
    const running = buildF1Vm(true)
    expect(running.vm.nodes[F1_ROOT].state, '主会话生成中 ⇒ running').toBe('running')
    expect(running.vm.order.filter((id) => id === F1_ROOT).length, '自检：根节点在 VM 中唯一').toBe(1)
    const idle = buildF1Vm(false)
    expect(idle.vm.nodes[F1_ROOT].state, '主会话空闲 ⇒ succeeded（完成桶），不是 unknown').toBe('succeeded')

    // F1a 实测补口：父回合等待 task 子代理时 `runtime.generating` 可能为 false，
    // 但子代理仍在跑 ⇒ 根必须按活跃处理（childActive）。
    const waiting = buildHostClusterTree({
      rootSessionId: F1_ROOT,
      rootInputId: null,
      delegatedSessions: idle.sessions,
      generating: false,
      childActive: true,
      stateOfChild: (id) => (id === 'session_general' ? 'running' : 'succeeded')
    })
    expect(waiting.nodes[F1_ROOT].state, '子代理在跑 ⇒ 根活跃（generating=false 也不得 completed）').toBe(
      'running'
    )

    // 红先证（反事实）：旧行为（registry 未命中 ⇒ unknown）必抛
    expect(() => expect(running.vm.nodes[F1_ROOT].state).toBe('unknown')).toThrow()
    expect(() => expect(waiting.nodes[F1_ROOT].state).toBe('succeeded')).toThrow()
  })

  it('F1b block-only general 进入主树；只有显式治理族/unknown 进 dock', () => {
    const { vm, governance } = buildF1Vm(true)
    expect(vm.order, '自检：树节点命中 > 0').toContain('session_general')
    expect(vm.order.length, 'root + task 子 + 2 治理子').toBe(4)
    expect(vm.nodes['session_general'].state, '运行中的 general 子代理 = running').toBe('running')
    expect(governance.main.order, '业务主树保留 general/root').toEqual(
      expect.arrayContaining([F1_ROOT, 'session_general'])
    )
    expect(governance.main.order, '治理节点不进入业务主树').not.toContain('session_homura')
    expect(governance.governanceIds.sort(), '仅显式治理成员被剔除').toEqual([
      'session_gov_unknown',
      'session_homura'
    ])
    expect(
      governance.groups.find((group) => group.family === 'unknown')?.members.map((m) => m.id),
      'unknown 单列（source=governance 且无合法 type）'
    ).toEqual(['session_gov_unknown'])

    // 红先证（反事实）：旧行为把 task 行（name 当 type）也判成治理，本断言必抛
    expect(() => expect(governance.governanceIds).toContain('session_general')).toThrow()
  })

  it('真实 Panel 渲染：根/子 bucket 正确、节点数 ≥1、治理 dock 只含 2 个显式成员', () => {
    const { vm, identityOf } = buildF1Vm(true)
    render(<ClusterTreePanel vm={vm} layout={layoutClusterTree(vm)} identityOf={identityOf} />)

    // Panel 物理剔除后主画布 = root + general（治理 2 个只进 dock）。
    expect(qa('[data-cluster-node]').length, '自检：主画布节点命中 > 0').toBe(2)
    expect(q('[data-cluster-node]')?.getAttribute('data-cluster-node'), '根为首节点').toBe(F1_ROOT)
    expect(q(`[data-cluster-node="${F1_ROOT}"]`)?.getAttribute('data-cluster-bucket'), 'F1a 根桶').toBe(
      'running'
    )
    expect(
      q('[data-cluster-node="session_general"]')?.getAttribute('data-cluster-bucket'),
      'F1b 子代理出现在主画布且 running'
    ).toBe('running')
    expect(q('[data-cluster-node="session_homura"]'), '治理节点不得物理进入主画布').toBeNull()
    expect(qa('[data-gov-node]').length, 'DOM-GOV-NODE-ZERO').toBe(0)

    const govToggle = q<HTMLElement>('[data-gov-dock-toggle]')
    expect(govToggle, '自检：治理开关命中 > 0').not.toBeNull()
    expect(govToggle?.textContent, '治理计数 = 显式治理成员 2（不含 general）').toContain('2')
    fireEvent.click(govToggle as HTMLElement)
    expect(q('[data-gov-family="homura"] [data-gov-member="session_homura"]'), 'homura 列').not.toBeNull()
    expect(
      q('[data-gov-family="unknown"] [data-gov-member="session_gov_unknown"]'),
      'unknown 单列'
    ).not.toBeNull()
    expect(q('[data-gov-member="session_general"]'), 'general 不得出现在治理 dock').toBeNull()

    // 红先证（反事实）：若主树仍只有根（真机 F1b 现象），本断言必抛
    expect(() => expect(qa('[data-cluster-node]').length).toBe(1)).toThrow()
  })
})
