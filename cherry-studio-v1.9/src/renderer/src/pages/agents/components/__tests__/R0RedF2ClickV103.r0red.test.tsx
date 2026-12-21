/**
 * R0-2（W1-β / G0）红基线：F2 点击语义（C6）+ V10.3 视觉锚点（C2）。
 *
 * 契约真相源：test_reports/f27/v10_3_contract/contract.md §3（C2/C6）、§5 R-16/R-20、
 * fixtures.json：F-C6-CLICK-FOCUS-CARD-01 / F-C2-NO-LEGEND-GLYPH-01 / F-C2-RECT-ZERO-01、
 * dom_anchors.json：DOM-CUBE-GRAMMAR / DOM-PANEL-INPUT / P-DOM-LEGEND / P-DOM-MESSAGE-INPUT。
 *
 * 纪律：
 * - 真实 Chromium headless（renderer-browser，AGENTS.md §4.8）；vi.mock 用 @renderer alias。
 * - 只读渲染生产组件；不改生产、不改既有测试期望。
 * - RED = 契约期望 vs 当前实现；GREEN 对照 = 同一断言组跑本地合规观测（证明非恒真）。
 */
import { cleanup, fireEvent, render } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { layoutClusterIso } from '@renderer/services/subagent/clusterIso'
import {
  buildClusterTree,
  layoutClusterTree,
  type ClusterTreeVM
} from '@renderer/services/subagent/clusterTree'
import type { SubagentState } from '@renderer/services/subagent/subagentState'

import type { ClusterTreeActions } from '../../hooks/useClusterTreeActions'
import { ClusterTreeCanvas } from '../ClusterTreeCanvas'
import ClusterTreePanel from '../ClusterTreePanel'

const mocks = vi.hoisted(() => ({ emit: vi.fn(), on: vi.fn(() => vi.fn()) }))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT' },
  EventEmitter: { emit: mocks.emit, on: mocks.on }
}))

const STATES: Record<string, SubagentState> = {
  root: 'running',
  w1: 'running',
  w1a: 'succeeded'
}

const makeVm = (): ClusterTreeVM =>
  buildClusterTree({
    rootId: 'root',
    nodes: [
      { id: 'root', parentId: null, displayName: '主会话' },
      { id: 'w1', parentId: 'root', displayName: '工作包甲' },
      { id: 'w1a', parentId: 'w1', displayName: '子任务甲一' }
    ],
    stateOf: (id) => STATES[id]
  })

const renderPanel = (onNavigate?: (id: string) => void, actions?: ClusterTreeActions) => {
  const vm = makeVm()
  const layout = layoutClusterTree(vm)
  const view = render(<ClusterTreePanel vm={vm} layout={layout} actions={actions} onNavigate={onNavigate} />)
  expect(document.querySelectorAll('[data-cluster-node]').length, '自检：树节点确实渲染').toBeGreaterThan(0)
  return { vm, layout, ...view }
}

const makeActions = (): ClusterTreeActions => ({
  terminateNode: async () => ({ ok: true, state: 'cancelled', scope: 'node' })
})

const q = <T extends Element = HTMLElement>(selector: string): T | null => document.querySelector(selector) as T | null
const qa = (selector: string): Element[] => Array.from(document.querySelectorAll(selector))

// ============ 断言组（RED 与 GREEN 共用） ============

interface ClickObservation {
  navigateCalls: number
  cardOpened: boolean
  selected: boolean
}

/** F-C6-CLICK-FOCUS-CARD-01 / R-20：点击 = 聚焦 + 开卡，不得直接导航。 */
function assertClickFocusCard(observed: ClickObservation): void {
  expect(observed.navigateCalls, 'R-20：点击节点不得直接 onNavigate/NAVIGATE').toBe(0)
  expect(observed.cardOpened, 'F-C6-CLICK-FOCUS-CARD-01：点击必须开节点卡').toBe(true)
  expect(observed.selected, '点击必须产生选中/聚焦态').toBe(true)
}

interface VisualObservation {
  stateGrammar: string | null
  legendCount: number
  glyphCount: number
  statusMirrorCount: number
  trayCount: number
  rectInsideNode: number
  messageInputCount: number
}

/** F-C2-NO-LEGEND-GLYPH-01 + F-C2-RECT-ZERO-01 / R-16：材质语法、零图例/glyph、节点内 rect=0。 */
function assertVisualGrammar(observed: VisualObservation): void {
  expect(observed.stateGrammar, 'DOM-CUBE-GRAMMAR：body[data-state-grammar="material"]').toBe('material')
  expect(observed.legendCount, 'R-16：不得有图例').toBe(0)
  expect(observed.glyphCount, 'R-16：不得有状态 glyph').toBe(0)
  expect(observed.statusMirrorCount, 'R-16：不得有状态镜').toBe(0)
  expect(observed.trayCount, 'R-16：不得有图例托盘').toBe(0)
  expect(observed.rectInsideNode, 'F-C2-RECT-ZERO-01：节点内 <rect> 必须为 0').toBe(0)
  expect(observed.messageInputCount, 'R-01/H2=E：终止面不得有父留言输入').toBe(0)
}

const COMPLIANT_CLICK: ClickObservation = { navigateCalls: 0, cardOpened: true, selected: true }
const COMPLIANT_VISUAL: VisualObservation = {
  stateGrammar: 'material',
  legendCount: 0,
  glyphCount: 0,
  statusMirrorCount: 0,
  trayCount: 0,
  rectInsideNode: 0,
  messageInputCount: 0
}

beforeEach(() => {
  mocks.emit.mockReset()
})

afterEach(() => {
  cleanup()
})

describe('R0-2 红基线：F2 点击语义（C6 / R-20）', () => {
  it('R0RED-C6-01 F-C6-CLICK-FOCUS-CARD-01：点击节点不得直接 onNavigate', () => {
    const onNavigate = vi.fn()
    renderPanel(onNavigate)
    const node = q('[data-cluster-node="w1"]')
    expect(node, '自检：目标节点锚点命中 > 0').not.toBeNull()
    fireEvent.click(node as Element)
    assertClickFocusCard({
      navigateCalls: onNavigate.mock.calls.length,
      cardOpened: q('[data-cluster-card]') !== null,
      selected: q('[data-cluster-node="w1"][data-focused="true"]') !== null
    })
  })

  it('R0RED-C6-02 F-C6-CLICK-FOCUS-CARD-01：点击节点必须开节点卡（DOM-PANEL-INPUT）', () => {
    const onNavigate = vi.fn()
    renderPanel(onNavigate)
    const node = q('[data-cluster-node="w1"]')
    expect(node, '自检：目标节点锚点命中 > 0').not.toBeNull()
    fireEvent.click(node as Element)
    expect(q('[data-cluster-card]'), 'DOM-PANEL-INPUT：点击后必须出现节点卡（原始任务收纳）').not.toBeNull()
  })

  it('R0RED-C6-03 真实指针：pointerdown 节点 → pointerup 舞台 ⇒ 开卡 + data-focused=true（P0 #11）', () => {
    const onNavigate = vi.fn()
    renderPanel(onNavigate)
    const node = q('[data-cluster-node="w1"]')
    const stage = q('[data-cluster-iso-stage="true"]')
    expect(node, '自检：目标节点锚点命中 > 0').not.toBeNull()
    expect(stage, '自检：舞台锚点命中 > 0').not.toBeNull()
    // 真实鼠标：pointerdown 命中节点，pointerup 因 Stage.setPointerCapture 被重定向到舞台。
    fireEvent.pointerDown(node as Element, { pointerId: 1, button: 0, clientX: 10, clientY: 10 })
    fireEvent.pointerUp(stage as Element, { pointerId: 1, button: 0, clientX: 10, clientY: 10 })
    expect(onNavigate.mock.calls.length, 'R-20：真实点击也不得直接 onNavigate').toBe(0)
    expect(q('[data-cluster-card]'), '真实指针点击必须开节点卡').not.toBeNull()
    expect(q('[data-cluster-node="w1"][data-focused="true"]'), '真实指针点击必须聚焦该节点').not.toBeNull()
    // P0-7：选中/悬停必须有立方体自身可见态（存在性可机判）。
    const cube = q('[data-cluster-node="w1"] > svg')
    expect(cube, '自检：立方体 SVG 命中 > 0').not.toBeNull()
    expect(getComputedStyle(cube as Element).filter, '选中态必须有立方体自身滤镜反馈').toContain('drop-shadow')
    fireEvent.mouseEnter(node as Element)
    expect(node?.getAttribute('data-hovered'), 'hover 必须有节点自身可见态锚点').toBe('true')
  })
})

describe('R0-2 红基线：V10.3 视觉锚点（C2 / R-16）', () => {
  it('R0RED-C2-01 F-C2-NO-LEGEND-GLYPH-01：body 必须有 data-state-grammar="material"', () => {
    renderPanel()
    expect(document.body.getAttribute('data-state-grammar'), 'DOM-CUBE-GRAMMAR 缺失').toBe('material')
  })

  it('R0RED-C2-02 F-C2-NO-LEGEND-GLYPH-01：不得有图例（legendCount=0）', () => {
    renderPanel()
    expect(qa('[data-cluster-stat="legend"]').length, 'R-16：生产仍有 LegendCube 图例').toBe(0)
  })

  it('R0RED-C2-03 F-C2-NO-LEGEND-GLYPH-01：不得有状态 glyph（glyphCount=0）', () => {
    renderPanel()
    expect(qa('[data-cluster-stat="legend"] [data-iso-state]').length, 'R-16：图例 glyph 必须删除').toBe(0)
  })

  it('R0RED-C2-04 F-C2-NO-LEGEND-GLYPH-01：终止确认面不得有向上级留言输入（P-DOM-MESSAGE-INPUT=0）', () => {
    // P0 #11：节点上的隐形终止热区已删除（终止只从卡片进入，卡片入口由 L3 接入）。
    // 本用例直接以受控 `confirmId` 打开终止确认面，验证「无父留言输入」这一既有断言。
    const vm = makeVm()
    const layout = layoutClusterTree(vm)
    const iso = layoutClusterIso(vm)
    const points = new Map<string, any>(iso.nodes.map((point) => [point.id, point]))
    render(
      <ClusterTreeCanvas
        vm={vm}
        layout={layout}
        iso={iso}
        points={points}
        actions={makeActions()}
        onActivate={() => undefined}
        confirmId="w1"
        onRequestConfirm={() => undefined}
        onCloseConfirm={() => undefined}
      />
    )
    expect(q('[data-cluster-confirm="w1"]'), '自检：终止确认条已打开').not.toBeNull()
    expect(qa('[data-cluster-message-input]').length, 'R-01/H2=E：父留言 UI 必须拆除').toBe(0)
    expect(qa('[data-cluster-action="terminate"]').length, 'P0-6：节点上不得再有隐形终止热区').toBe(0)
  })

  it('R0GREEN-C2-05 F-C2-RECT-ZERO-01（防回归 guard，当前已满足）：节点内 <rect>=0', () => {
    renderPanel()
    expect(qa('[data-cluster-node] rect').length, 'F-C2-RECT-ZERO-01：生产 Cube 为 polygon，rect 必须为 0').toBe(0)
  })
})

describe('GREEN 对照：同一断言组 + 本地合规观测（判据可满足）', () => {
  it('R0GREEN-C6-01 点击聚焦开卡断言可满足', () => {
    assertClickFocusCard(COMPLIANT_CLICK)
  })

  it('R0GREEN-C2-01 材质语法/零图例断言可满足', () => {
    assertVisualGrammar(COMPLIANT_VISUAL)
  })
})
