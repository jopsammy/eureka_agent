/**
 * W1-β / G4 / 叶 R4-1（立方体状态语法）机测（通道 A，真实 Chromium headless）。
 *
 * 契约真相源：
 * - G4 组级契约 `test_reports/f27/r4/G4_GROUP_CONTRACT.md` §一（沙色 token）/ §二（DOM 双命名）/
 *   §三（9 态 / 6 桶表格）/ §六（动效与 reduced-motion）/ §八（测试纪律）；
 * - 冻结样张 `test_reports/f27/redesign/v10.3-frozen/index.html`（`16-34` token、`104-166` CSS 状态语法、
 *   `1463-1567` cubeMarkup / nodeMarkup、`1174-1178` betaFor、`568-571` reduced-motion）与 NOTES.md §2；
 * - 契约 `test_reports/f27/v10_3_contract/m13/{contract.md §4 C2 行, fixtures.json F-C2-*, dom_anchors.json}`。
 *
 * 纪律（AGENTS.md §4.10 / §4.13 / G4 §八）：
 * - 只跑 renderer-browser；`vi.mock` 只用 `@renderer/...` alias 且导出面完整；
 * - 每案先断言目标锚点命中 > 0（器械自检）；红先证两跑制 + 反事实断言；
 * - 本叶不宣称 W1-β / R4 闭合：节点根 `data-body-ratio` / `data-edge-style` 由 R4-2 接入，本叶先钉
 *   Cube 内部属性（汇报中显式说明）。
 */
import { cleanup, render } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import {
  bucketOfState,
  buildClusterTree,
  layoutClusterTree,
  type BuildClusterTreeInput
} from '@renderer/services/subagent/clusterTree'
import { betaFor } from '@renderer/services/subagent/clusterIsoGeometry'
import type { SubagentState } from '@renderer/services/subagent/subagentState'

import ClusterTreePanel from '../ClusterTreePanel'
import { G4_TOKENS, cubeGeometryOf, edgeStyleOf, isFreshState } from '../CubeNode'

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

const buildNineStateInput = (): BuildClusterTreeInput => ({
  rootId: 'root',
  nodes: [
    { id: 'root', parentId: null, displayName: '主会话' },
    ...NINE_STATES.map((state) => ({ id: `n-${state}`, parentId: 'root', displayName: state }))
  ],
  stateOf: (id) => (id === 'root' ? 'running' : (id.slice(2) as SubagentState))
})

const renderNine = () => {
  const vm = buildClusterTree(buildNineStateInput())
  const layout = layoutClusterTree(vm)
  const view = render(<ClusterTreePanel vm={vm} layout={layout} />)
  expect(document.querySelectorAll('[data-cluster-node]').length, '自检：树节点锚点命中 > 0').toBeGreaterThan(0)
  return { vm, layout, ...view }
}

const q = <T extends Element = Element>(selector: string): T | null => document.querySelector(selector) as T | null
const qa = (selector: string): Element[] => Array.from(document.querySelectorAll(selector))
const nodeOf = (state: SubagentState): Element | null => q(`[data-cluster-node="n-${state}"]`)
const cubeOf = (state: SubagentState): Element | null =>
  nodeOf(state)?.querySelector('[data-iso-state]') as Element | null
const bodyOf = (state: SubagentState): Element | null =>
  nodeOf(state)?.querySelector('[data-material]') as Element | null
const faceOf = (state: SubagentState, face: 'top' | 'left' | 'right'): Element | null =>
  nodeOf(state)?.querySelector(`[data-iso-face="${face}"]`) as Element | null
const fillOpacityOf = (el: Element | null): number => Number(el?.getAttribute('fill-opacity'))

beforeEach(() => {
  mocks.emit.mockReset()
})

afterEach(() => {
  cleanup()
  document.body.removeAttribute('data-state-grammar')
})

// ============ C2-01 / C2-02 / C2-03：材质语法 + 无图例 ============

describe('R4-1 C2：body 材质语法与图例删除', () => {
  it('R4-1-C2-01 渲染后 body[data-state-grammar="material"]；卸载后清除', () => {
    const { unmount } = renderNine()
    expect(qa('[data-cluster-node]').length, '自检：节点存在').toBeGreaterThan(0)
    expect(document.body.getAttribute('data-state-grammar'), 'DOM-CUBE-GRAMMAR').toBe('material')
    unmount()
    expect(document.body.hasAttribute('data-state-grammar'), '卸载必须清除（不泄漏到其它测试）').toBe(false)
  })

  it('R4-1-C2-02 图例计数 = 0，且反事实断言可抛错（判据非恒真）', () => {
    renderNine()
    expect(qa('[data-cluster-stats]').length, '自检：统计行锚点命中 > 0').toBeGreaterThan(0)
    expect(qa('[data-cluster-stat="legend"]').length, 'P-DOM-LEGEND：图例必须删除').toBe(0)
    // 红先证（反事实）：若仍把「0 图例」当「1 图例」，期望必须抛错。
    expect(() => expect(qa('[data-cluster-stat="legend"]').length).toBe(1)).toThrow()
  })

  it('R4-1-C2-03 图例 glyph 计数 = 0；节点内 status-icon = 0', () => {
    renderNine()
    expect(qa('[data-cluster-stat="legend"] [data-iso-state]').length, '图例 glyph 必须删除').toBe(0)
    expect(qa('[data-cluster-node] [data-status-icon]').length, 'DOM-STATUS-ICON-ZERO').toBe(0)
  })
})

// ============ RECT-ZERO + 9 态表格 ============

describe('R4-1 节点几何与 9 态 / 6 桶', () => {
  it('R4-1-RECT-ZERO 节点内 <rect> = 0（只用 polygon/path/ellipse）', () => {
    renderNine()
    expect(qa('[data-cluster-node]').length, '自检：节点存在').toBeGreaterThan(0)
    expect(qa('[data-cluster-node] rect').length, 'DOM-NODE-RECT-ZERO').toBe(0)
    // 红先证（反事实）：3 ≠ 0，若判据恒真则应抛错。
    expect(() => expect(qa('[data-cluster-node] rect').length).toBe(3)).toThrow()
  })

  it('R4-1-STATE 9 态逐一：data-cluster-state / data-cluster-bucket 与本叶派生一致', () => {
    const { vm } = renderNine()
    for (const state of NINE_STATES) {
      const node = nodeOf(state)
      expect(node, `自检：${state} 节点锚点命中 > 0`).not.toBeNull()
      expect(node?.getAttribute('data-cluster-state'), `${state} state`).toBe(state)
      expect(node?.getAttribute('data-cluster-bucket'), `${state} bucket`).toBe(bucketOfState(state))
      expect(bucketOfState(vm.nodes[`n-${state}`].state)).toBe(bucketOfState(state))
    }
  })

  it('R4-1-BODY-RATIO 9 态 Cube 内部 data-body-ratio="1"（节点根属性由 R4-2 落）', () => {
    renderNine()
    const cubes = qa('[data-cluster-node] [data-body-ratio]')
    // 根 + 9 个子节点 = 10 个 Cube（根也是立方体，必须同样恒高）
    expect(cubes.length, '自检：Cube 内 data-body-ratio 命中 > 0').toBe(NINE_STATES.length + 1)
    for (const state of NINE_STATES) {
      expect(cubeOf(state)?.getAttribute('data-body-ratio'), `${state} body-ratio`).toBe('1')
    }
    expect(nodeOf('running')?.querySelector('[data-body-ratio]')?.getAttribute('data-body-ratio')).toBe('1')
    expect(qa('[data-cluster-node] [data-body-ratio]:not([data-body-ratio="1"])').length, '全部恒 1').toBe(0)
    // 红先证（反事实）：恒真判据必须可红。
    expect(() => expect(cubes.length).toBe(NINE_STATES.length + 2)).toThrow()
  })
})

// ============ 各态物理语法 ============

describe('R4-1 立方体状态语法（材质 / 几何 / 光照 / 接地影）', () => {
  it('requested：dashed 边 + 面 fill-opacity .20 + 虚线接地环', () => {
    renderNine()
    const cube = cubeOf('requested')
    expect(cube, '自检：requested cube 命中 > 0').not.toBeNull()
    expect(cube?.getAttribute('data-edge-style')).toBe('dashed')
    expect(fillOpacityOf(faceOf('requested', 'top'))).toBeCloseTo(0.2, 5)
    expect(fillOpacityOf(faceOf('requested', 'left'))).toBeCloseTo(0.2, 5)
    expect(faceOf('requested', 'top')?.getAttribute('stroke-dasharray'), '顶面虚线').toBeTruthy()
    const contact = nodeOf('requested')?.querySelector('[data-role="contact"]')
    expect(contact?.getAttribute('stroke-dasharray'), '虚线接地环').toBeTruthy()
  })

  it('spawning：fill-opacity .55 + data-fresh=1 + riseIn 620ms 只播一次', () => {
    renderNine()
    const cube = cubeOf('spawning')
    expect(cube, '自检：spawning cube 命中 > 0').not.toBeNull()
    expect(cube?.getAttribute('data-fresh'), 'DOM-FRESH').toBe('1')
    expect(fillOpacityOf(faceOf('spawning', 'top'))).toBeCloseTo(0.55, 5)
    const body = bodyOf('spawning')
    expect(body, '自检：动画载体命中 > 0').not.toBeNull()
    const cs = getComputedStyle(body as Element)
    expect(cs.animationName).not.toBe('none')
    expect(cs.animationIterationCount, '一次性动画不得 infinite').toBe('1')
    expect(cs.animationDuration).toBe('0.62s')
  })

  it('running：右侧高光 sweep + 外侧单弧 orbit（3.2s 循环 / 6.2s 闭环）', () => {
    renderNine()
    const cube = cubeOf('running')
    expect(cube, '自检：running cube 命中 > 0').not.toBeNull()
    const sweep = cube?.querySelectorAll('[data-highlight-sweep]') ?? []
    const arc = cube?.querySelectorAll('[data-orbit-arc]') ?? []
    expect(sweep.length, 'DOM-HIGHLIGHT-SWEEP').toBe(1)
    expect(arc.length, 'DOM-ORBIT-ARC').toBe(1)
    expect(getComputedStyle(sweep[0]).animationIterationCount).toBe('infinite')
    expect(getComputedStyle(arc[0]).animationIterationCount).toBe('infinite')
    expect(getComputedStyle(arc[0]).animationDuration).toBe('6.2s')
    expect(arc[0].getAttribute('pathLength')).toBe('360')
    expect(arc[0].getAttribute('stroke-dasharray')).toBe('90 270')
    expect(arc[0].getAttribute('style'), '按 id 哈希随机相位').toContain('animation-delay')
  })

  it('settling：高光收束 + 弧渐隐各 620ms，只播一次', () => {
    renderNine()
    const cube = cubeOf('settling')
    expect(cube, '自检：settling cube 命中 > 0').not.toBeNull()
    const sweep = cube?.querySelector('[data-highlight-sweep]')
    const arc = cube?.querySelector('[data-orbit-arc]')
    expect(sweep, 'settling sweep').not.toBeNull()
    expect(arc, 'settling arc').not.toBeNull()
    for (const el of [sweep as Element, arc as Element]) {
      const cs = getComputedStyle(el)
      expect(cs.animationIterationCount, '一次性动画不得 infinite').toBe('1')
      expect(cs.animationDuration).toBe('0.62s')
    }
  })

  it('succeeded：实心哑光，循环高光/弧 = 0', () => {
    renderNine()
    const cube = cubeOf('succeeded')
    expect(cube, '自检：succeeded cube 命中 > 0').not.toBeNull()
    expect(cube?.querySelectorAll('[data-highlight-sweep]').length, '循环高光 = 0').toBe(0)
    expect(cube?.querySelectorAll('[data-orbit-arc]').length, '循环弧 = 0').toBe(0)
    expect(fillOpacityOf(faceOf('succeeded', 'top'))).toBeCloseTo(1, 5)
  })

  it('blocked：mat-frost 磨砂 + blur 柔边 + 大散影，无描边/斜纹', () => {
    renderNine()
    const cube = cubeOf('blocked')
    expect(cube, '自检：blocked cube 命中 > 0').not.toBeNull()
    expect(bodyOf('blocked')?.getAttribute('data-material')).toBe('frost')
    const filter = getComputedStyle(bodyOf('blocked') as Element).filter
    expect(filter).toContain('blur')
    expect(filter).toContain('saturate')
    expect(cube?.querySelectorAll('.mat-frost').length, '磨砂覆盖三面').toBe(3)
    expect(cube?.querySelectorAll('[data-role="contact"]').length, '大散影 = 两个椭圆').toBe(2)
    for (const face of ['top', 'left', 'right'] as const) {
      const el = faceOf('blocked', face)
      expect(el?.getAttribute('stroke'), 'blocked 无描边').toBeNull()
      expect(el?.getAttribute('stroke-dasharray'), 'blocked 无斜纹').toBeNull()
    }
  })

  it('failed：石质 + 真实缺角（顶面+左面） + 断影', () => {
    renderNine()
    const cube = cubeOf('failed')
    expect(cube, '自检：failed cube 命中 > 0').not.toBeNull()
    expect(cube?.getAttribute('data-cut')).toBe('failed-left')
    expect(cube?.getAttribute('data-cut-face')).toBe('left')
    expect(bodyOf('failed')?.getAttribute('data-material')).toBe('stone')
    expect(getComputedStyle(bodyOf('failed') as Element).filter).toContain('saturate')
    expect(cube?.querySelectorAll('.contact-broken').length, '断影').toBe(1)
  })

  it('cancelled：褪色旧纸 + 真实剪切缺角（顶面+右面） + 一次性沉降', () => {
    renderNine()
    const cube = cubeOf('cancelled')
    expect(cube, '自检：cancelled cube 命中 > 0').not.toBeNull()
    expect(cube?.getAttribute('data-cut')).toBe('cancelled-right')
    expect(cube?.getAttribute('data-cut-face')).toBe('right')
    expect(bodyOf('cancelled')?.getAttribute('data-material')).toBe('faded')
    expect(getComputedStyle(bodyOf('cancelled') as Element).filter).toContain('sepia')
    expect(cube?.querySelectorAll('.contact-broken').length, 'cancelled 不掉断影').toBe(0)
    expect(getComputedStyle(bodyOf('cancelled') as Element).animationIterationCount).toBe('1')
  })

  it('failed 与 cancelled 物理不同：缺角边 + 材质 filter + 接地影', () => {
    renderNine()
    const failed = cubeOf('failed')
    const cancelled = cubeOf('cancelled')
    expect(failed?.getAttribute('data-cut'), '自检：failed cut 命中').toBeTruthy()
    expect(cancelled?.getAttribute('data-cut'), '自检：cancelled cut 命中').toBeTruthy()
    expect(failed?.getAttribute('data-cut')).not.toBe(cancelled?.getAttribute('data-cut'))
    expect(failed?.getAttribute('data-cut-face')).not.toBe(cancelled?.getAttribute('data-cut-face'))
    const failedFilter = getComputedStyle(bodyOf('failed') as Element).filter
    const cancelledFilter = getComputedStyle(bodyOf('cancelled') as Element).filter
    expect(failedFilter, 'filter 必须不同').not.toBe(cancelledFilter)
    expect(failed?.querySelectorAll('.contact-broken').length).not.toBe(
      cancelled?.querySelectorAll('.contact-broken').length
    )
  })

  it('unknown：右面缺失 + 上/侧虚线 + 断影', () => {
    renderNine()
    const cube = cubeOf('unknown')
    expect(cube, '自检：unknown cube 命中 > 0').not.toBeNull()
    expect(cube?.getAttribute('data-edge-style')).toBe('dashed')
    expect(faceOf('unknown', 'right'), 'unknown 不渲染右面').toBeNull()
    expect(faceOf('unknown', 'top')?.getAttribute('stroke-dasharray'), '顶面虚线').toBeTruthy()
    expect(faceOf('unknown', 'left')?.getAttribute('stroke-dasharray'), '侧面虚线').toBeTruthy()
    expect(cube?.querySelectorAll('[data-role="contact"]').length, '断影').toBe(1)
  })
})

// ============ betaFor / helper 签名 ============

describe('R4-1 betaFor 与节点 helper（签名稳定，供 R4-2 调用）', () => {
  it('betaFor 恒为 1，与状态 / LOD / 空参无关', () => {
    expect(betaFor('failed')).toBe(1)
    expect(betaFor('running')).toBe(1)
    expect(betaFor()).toBe(1)
    expect(betaFor({ lod: 'G2', zoom: 0.69 })).toBe(1)
    expect(betaFor(0.52)).toBe(1)
    expect(betaFor('G3')).toBe(1)
  })

  it('edgeStyleOf / isFreshState / cubeGeometryOf 口径', () => {
    expect(edgeStyleOf('requested')).toBe('dashed')
    expect(edgeStyleOf('unknown')).toBe('dashed')
    expect(edgeStyleOf('running')).toBe('solid')
    expect(edgeStyleOf('succeeded')).toBe('solid')

    expect(isFreshState('spawning')).toBe(true)
    expect(isFreshState('settling')).toBe(true)
    expect(isFreshState('failed')).toBe(true)
    expect(isFreshState('cancelled')).toBe(true)
    expect(isFreshState('succeeded')).toBe(false)
    expect(isFreshState('blocked')).toBe(false)

    const failed = cubeGeometryOf('failed')
    const cancelled = cubeGeometryOf('cancelled')
    expect(failed.cut).toBe('failed-left')
    expect(failed.cutFace).toBe('left')
    expect(cancelled.cut).toBe('cancelled-right')
    expect(cancelled.cutFace).toBe('right')
    expect(failed.material).not.toBe(cancelled.material)
    expect(cubeGeometryOf('running').sweep).toBe(true)
    expect(cubeGeometryOf('succeeded').sweep).toBe(false)
    expect(cubeGeometryOf('unknown').cut).toBe('open')
    expect(cubeGeometryOf('running').bodyRatio).toBe(1)
  })

  it('G4_TOKENS 逐字取自冻结样张（沙色唯一来源）', () => {
    expect(G4_TOKENS.stage1).toBe('#F3ECDF')
    expect(G4_TOKENS.stage2).toBe('#E8DDCA')
    expect(G4_TOKENS.top).toBe('#EADDC8')
    expect(G4_TOKENS.left).toBe('#CDBB9F')
    expect(G4_TOKENS.right).toBe('#F7F0E4')
    expect(G4_TOKENS.ink).toBe('#3B352B')
    expect(G4_TOKENS.amber).toBe('#B4762F')
    expect(G4_TOKENS.danger).toBe('#A5543E')
    // 样张 index.html:31 的画布局部 token（R4-2 消费；add-only）
    expect(G4_TOKENS.grid).toBe('rgba(90,74,52,.045)')
    expect(G4_TOKENS.pool).toBe('rgba(180,118,47,.10)')
  })
})
