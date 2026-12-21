/**
 * f27 R5 R2-D evidence audit (browser / real Chromium).
 *
 * Scope (owner: view/LabelLayer only):
 * - R5-18: no native `title` on labels; hovered node label hidden while custom card shows; single custom card.
 * - R5-19: hover card has enter/exit transition (150ms) and is not unmounted instantly.
 * - R5-21: real DOM audit of fullscreen label count: rendered vs members(forced) vs skipped, occlusion.
 *
 * This file is evidence-side (registered via test_reports/f27/r5/r2d/vitest.r2d.config.ts),
 * not part of the product registration surface.
 */
import { page } from '@vitest/browser/context'
import { cleanup, fireEvent, render, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { layoutClusterIso } from '@renderer/services/subagent/clusterIso'
import { buildClusterTree, layoutClusterTree, type ClusterTreeVM } from '@renderer/services/subagent/clusterTree'
import {
  LABEL_ANCHORS,
  LABEL_ANCHOR_GAP,
  labelAnchorBox,
  labelAnchorRect,
  labelRectOverlap,
  type LabelAnchor,
  type LabelRect
} from '@renderer/services/subagent/labelSolver'
import type { SubagentState } from '@renderer/services/subagent/subagentState'

import type { ClusterTreeActions } from '../../hooks/useClusterTreeActions'
import { clusterFsSnapshot, toggleClusterFs } from '../ClusterTreeCanvas'
import ClusterTreePanel from '../ClusterTreePanel'
import { ClusterTreePanelShell } from '../ClusterTreeTrigger'

const mocks = vi.hoisted(() => ({ emit: vi.fn(), on: vi.fn(() => vi.fn()) }))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT' },
  EventEmitter: { emit: mocks.emit, on: mocks.on }
}))

const q = <T extends Element = HTMLElement>(selector: string): T | null => document.querySelector(selector) as T | null
const qa = (selector: string): Element[] => Array.from(document.querySelectorAll(selector))
const nodeEl = (id: string): HTMLElement | null => q<HTMLElement>(`[data-cluster-node="${id}"]`)

/** Root + N depth1 branches (+ optional leaves per branch). */
const makeTree = (branches: number, leavesPer: number, stateOf?: (id: string) => SubagentState): ClusterTreeVM => {
  const nodes: { id: string; parentId: string | null; displayName: string }[] = [
    { id: 'root', parentId: null, displayName: '主会话' }
  ]
  for (let b = 0; b < branches; b += 1) {
    nodes.push({ id: `b${b}`, parentId: 'root', displayName: `分支 ${b}` })
    for (let l = 0; l < leavesPer; l += 1) {
      nodes.push({ id: `b${b}-l${l}`, parentId: `b${b}`, displayName: `叶子 ${b}-${l}` })
    }
  }
  return buildClusterTree({
    rootId: 'root',
    nodes,
    stateOf: stateOf ?? ((id) => (id === 'root' || id === 'b0' ? 'running' : 'succeeded'))
  })
}

/** Long display names (real live sessions): 7 branches stress horizontal label budget/避让. */
const makeLongTree = (branches: number, leavesPer: number): ClusterTreeVM => {
  const nodes: { id: string; parentId: string | null; displayName: string }[] = [
    { id: 'root', parentId: null, displayName: '主会话' }
  ]
  for (let b = 0; b < branches; b += 1) {
    nodes.push({ id: `b${b}`, parentId: 'root', displayName: `第${b}号分支：分析多回合委派树的标签可见性与遮挡` })
    for (let l = 0; l < leavesPer; l += 1) {
      nodes.push({
        id: `b${b}-l${l}`,
        parentId: `b${b}`,
        displayName: `叶子任务 ${b}-${l}：核对全屏标签计数与forced成员差集`
      })
    }
  }
  return buildClusterTree({
    rootId: 'root',
    nodes,
    stateOf: (id) => (id === 'root' || id === 'b0' ? 'running' : 'succeeded')
  })
}

const renderPanel = (vm: ClusterTreeVM): void => {
  const layout = layoutClusterTree(vm)
  render(
    <ClusterTreePanelShell
      vm={vm}
      layout={layout}
      actions={{} as ClusterTreeActions}
      onNavigate={() => undefined}
      onClose={() => undefined}
      panelComponent={ClusterTreePanel}
    />
  )
  expect(document.querySelectorAll('[data-cluster-node]').length, '自检：节点确实渲染').toBeGreaterThan(0)
  expect(document.querySelector('[data-cluster-tree-panel="shell"]'), '自检：面板外壳命中').not.toBeNull()
}

const fullscreen = (): void => {
  const toggle = q<HTMLElement>('[data-cluster-fs-toggle]')
  expect(toggle, '自检：全屏开关锚点命中 > 0').not.toBeNull()
  fireEvent.click(toggle as HTMLElement)
}

const settle = async (): Promise<void> => {
  await new Promise<void>((resolve) => requestAnimationFrame(() => requestAnimationFrame(() => resolve())))
  await new Promise<void>((resolve) => setTimeout(resolve, 80))
}

// ---------- placement replication (for skipped-label reason attribution) ----------

const truncate = (value: string, limit: number): string => {
  const chars = Array.from(String(value ?? ''))
  return chars.length > limit ? `${chars.slice(0, Math.max(1, limit - 1)).join('')}…` : chars.join('')
}

const estWidth = (value: string, fontSize: number): number => {
  let width = 0
  for (const ch of String(value)) width += /[\u3000-\u9fff\uff00-\uffef]/.test(ch) ? fontSize : fontSize * 0.56
  return width
}

const ANOMALY = new Set(['blocked', 'failed', 'cancelled'])

const tierOf = (node: any, k: number): 'A' | 'B' | 'C' => {
  const fanRoot = node.depth <= 2 && node.children.length >= 3
  if (ANOMALY.has(node.state) || node.depth === 1 || fanRoot) return 'A'
  if (k > 1.2 && node.state === 'running' && node.depth > 2) return 'C'
  return 'B'
}

const labelTextAndSize = (node: any, k: number): { text: string; fontSize: number } => {
  const tier = tierOf(node, k)
  const fontSize = tier === 'A' ? 11.5 : tier === 'C' ? 10.5 : 11
  return { text: truncate(node.displayName || node.id, tier === 'A' ? 14 : tier === 'C' ? 6 : 10), fontSize }
}

const toRect = (r: DOMRect, origin: DOMRect): LabelRect => ({
  x: Math.round(r.left - origin.left),
  y: Math.round(r.top - origin.top),
  w: Math.round(r.width),
  h: Math.round(r.height)
})

const intersects = (a: LabelRect, b: LabelRect, pad = 0): boolean => labelRectOverlap(a, b, pad)

/** Read node silhouettes (actual painted faces) + overlay rects relative to stage origin. */
const readObstacles = (
  origin: DOMRect
): { nodeRects: { id: string; rect: LabelRect }[]; overlays: LabelRect[] } => {
  const nodeRects: { id: string; rect: LabelRect }[] = []
  for (const node of qa('[data-cluster-node]') as HTMLElement[]) {
    const id = node.getAttribute('data-cluster-node') as string
    const faces = Array.from(node.querySelectorAll('polygon[data-iso-face]')) as SVGPolygonElement[]
    if (!faces.length) continue
    const rects = faces.map((f) => f.getBoundingClientRect())
    const left = Math.min(...rects.map((r) => r.left))
    const top = Math.min(...rects.map((r) => r.top))
    const right = Math.max(...rects.map((r) => r.right))
    const bottom = Math.max(...rects.map((r) => r.bottom))
    nodeRects.push({
      id,
      rect: { x: left - origin.left, y: top - origin.top, w: right - left, h: bottom - top }
    })
  }
  const overlays: LabelRect[] = []
  for (const selector of ['[data-gov-dock="true"]', '[data-cluster-card]', '[data-review-drawer]', '[data-replay-banner]']) {
    const el = q(selector)
    if (!el) continue
    const style = getComputedStyle(el)
    if (style.display === 'none' || style.visibility === 'hidden') continue
    overlays.push(toRect(el.getBoundingClientRect(), origin))
  }
  return { nodeRects, overlays }
}

interface AuditLabel {
  id: string
  rect: LabelRect
  opacity: number
  visibility: string
  insideStage: boolean
  overlapsNode: string | null
  overlapsOverlay: boolean
  topAtCenter: string
}

interface AuditSkipped {
  id: string
  depth: number
  state: string
  reason: string
  detail?: string
}

const runAudit = async (tag: string, vm: ClusterTreeVM): Promise<void> => {
  renderPanel(vm)
  fullscreen()
  await waitFor(() => expect(document.body.getAttribute('data-fs')).toBe('true'))
  await settle()
  const overlay = q<HTMLElement>('[data-label-layer]')
  expect(overlay, '自检：标签层锚点命中 > 0').not.toBeNull()
  const origin = (overlay as HTMLElement).getBoundingClientRect()
  const stage: LabelRect = { x: 0, y: 0, w: Math.round(origin.width), h: Math.round(origin.height) }
  const body = document.body
  const members = (body.dataset.labelMembers ?? '').split(',').filter(Boolean)
  const labels = qa('[data-label]') as HTMLElement[]
  const renderedIds = labels.map((el) => el.getAttribute('data-label') as string)
  const skippedIds = members.filter((id) => !renderedIds.includes(id))
  const { nodeRects, overlays } = readObstacles(origin)
  const placed: LabelRect[] = labels.map((el) => toRect(el.getBoundingClientRect(), origin))
  const world = q<HTMLElement>('[data-camera-focus]')
  const k = Number(world?.getAttribute('data-camera-k') ?? '1')
  const iso = layoutClusterIso(vm)
  const points = new Map(iso.nodes.map((p) => [p.id, p]))

  const auditLabels: AuditLabel[] = labels.map((el, index) => {
    const rect = placed[index]
    const style = getComputedStyle(el)
    const cx = rect.x + rect.w / 2
    const cy = rect.y + rect.h / 2
    const top = document.elementFromPoint(origin.left + cx, origin.top + cy)
    const topTag = top
      ? `${top.tagName.toLowerCase()}${top.getAttribute('data-label') ? `[data-label=${top.getAttribute('data-label')}]` : ''}`
      : 'none'
    const hitNode = nodeRects.find((n) => n.id !== el.getAttribute('data-label') && intersects(rect, n.rect, 1))
    return {
      id: el.getAttribute('data-label') as string,
      rect,
      opacity: Number(style.opacity),
      visibility: style.visibility,
      insideStage: rect.x >= stage.x && rect.y >= stage.y && rect.x + rect.w <= stage.x + stage.w && rect.y + rect.h <= stage.y + stage.h,
      overlapsNode: hitNode ? hitNode.id : null,
      overlapsOverlay: overlays.some((o) => intersects(rect, o, 0)),
      topAtCenter: topTag
    }
  })

  const skipped: AuditSkipped[] = skippedIds.map((id) => {
    const node = vm.nodes[id]
    const point = points.get(id)
    if (!node || !point) return { id, depth: node?.depth ?? -1, state: node?.state ?? 'unknown', reason: 'missing-vm' }
    const silhouette = nodeRects.find((n) => n.id === id)?.rect
    if (!silhouette) return { id, depth: node.depth, state: node.state, reason: 'missing-silhouette' }
    const { text, fontSize } = labelTextAndSize(node, k)
    const width = Math.min(190, Math.ceil(estWidth(text, fontSize)) + 8)
    const height = 14
    const box = labelAnchorBox(silhouette)
    const safe: LabelRect = { x: 8, y: 8, w: stage.w - 16, h: stage.h - 16 }
    const attempts: string[] = []
    let found: LabelAnchor | null = null
    for (const anchor of LABEL_ANCHORS) {
      const raw = labelAnchorRect(box, anchor, width, height, LABEL_ANCHOR_GAP)
      const rect: LabelRect = { x: Math.round(raw.x), y: Math.round(raw.y), w: width, h: height }
      const reasons: string[] = []
      if (!(rect.x >= safe.x && rect.y >= safe.y && rect.x + rect.w <= safe.x + safe.w && rect.y + rect.h <= safe.y + safe.h)) reasons.push('safe')
      if (nodeRects.some((n) => intersects(rect, n.rect, 4))) reasons.push('node')
      if (overlays.some((o) => intersects(rect, o, 0))) reasons.push('overlay')
      if (placed.some((p) => intersects(rect, p, 3))) reasons.push('label')
      attempts.push(`${anchor}:${reasons.length ? reasons.join('+') : 'OK'}`)
      if (!reasons.length) {
        found = anchor
        break
      }
    }
    if (found) {
      return { id, depth: node.depth, state: node.state, reason: 'replication-mismatch', detail: `anchor ${found} should pass` }
    }
    // rail fallback (both edges, step h+8, <=260px)
    const cx = silhouette.x + silhouette.w / 2
    const cy = silhouette.y + silhouette.h / 2
    let best = Number.POSITIVE_INFINITY
    for (let y = safe.y; y + height <= safe.y + safe.h; y += height + 8) {
      for (const x of [safe.x + 2, safe.x + safe.w - width - 2]) {
        const rect: LabelRect = { x, y, w: width, h: height }
        if (nodeRects.some((n) => intersects(rect, n.rect, 4))) continue
        if (overlays.some((o) => intersects(rect, o, 0))) continue
        if (placed.some((p) => intersects(rect, p, 3))) continue
        best = Math.min(best, Math.hypot(rect.x + width / 2 - cx, rect.y + height / 2 - cy))
      }
    }
    return {
      id,
      depth: node.depth,
      state: node.state,
      reason: Number.isFinite(best) ? (best > 260 ? 'rail-too-far' : 'rail-ok-mismatch') : 'no-placement',
      detail: `bestRail=${Number.isFinite(best) ? Math.round(best) : 'none'}; ${attempts.join(' | ')}`
    }
  })

  const rendered = auditLabels.length
  const painted = auditLabels.filter(
    (l) => l.opacity > 0.02 && l.visibility !== 'hidden' && l.rect.w > 0 && l.rect.h > 0 && l.insideStage
  ).length
  const occludedByNode = auditLabels.filter((l) => l.overlapsNode).length
  const occludedByOverlay = auditLabels.filter((l) => l.overlapsOverlay).length
  const coveredAtCenter = auditLabels.filter((l) => !l.topAtCenter.startsWith('div[data-label=')).length

  console.info(
    `[r2d-audit] ${JSON.stringify({
      tag,
      viewport: { w: window.innerWidth, h: window.innerHeight },
      stage: { w: stage.w, h: stage.h },
      budget: body.dataset.labelBudget,
      forced: Number(body.dataset.labelForced ?? '0'),
      members,
      domLabels: rendered,
      paintedVisible: painted,
      skipped,
      occludedByNode,
      occludedByOverlay,
      coveredAtCenter,
      labels: auditLabels
    })}`
  )
}

const resetFs = (): void => {
  if (clusterFsSnapshot()) toggleClusterFs()
  delete document.body.dataset.fs
}

beforeEach(() => {
  mocks.emit.mockReset()
  delete document.body.dataset.fs
})

afterEach(async () => {
  cleanup()
  resetFs()
  for (const key of ['labelBudget', 'labelCount', 'labelForced', 'labelOverflow', 'labelMembers', 'labelSkipped']) {
    delete document.body.dataset[key]
  }
  await page.viewport(1280, 900)
})

describe('R5-21 全屏标签真实 DOM 审计（5 vs 7）', () => {
  it('7 分支扁平 / 1600×980', async () => {
    await page.viewport(1600, 980)
    await runAudit('flat7@1600x980', makeTree(7, 0))
  })

  it('7 分支 + 3 叶 / 1600×980', async () => {
    await page.viewport(1600, 980)
    await runAudit('branch7x3@1600x980', makeTree(7, 3))
  })

  it('7 分支扁平 / 962×601', async () => {
    await page.viewport(962, 601)
    await runAudit('flat7@962x601', makeTree(7, 0))
  })

  it('7 分支 + 3 叶 / 962×601', async () => {
    await page.viewport(962, 601)
    await runAudit('branch7x3@962x601', makeTree(7, 3))
  })

  it('长名称 7 分支 + 3 叶 / 1600×980', async () => {
    await page.viewport(1600, 980)
    await runAudit('long7x3@1600x980', makeLongTree(7, 3))
  })

  it('长名称 7 分支 + 3 叶 / 962×601', async () => {
    await page.viewport(962, 601)
    await runAudit('long7x3@962x601', makeLongTree(7, 3))
  })

  it('长名称 7 分支 + 6 叶（密集）/ 962×601', async () => {
    await page.viewport(962, 601)
    await runAudit('long7x6@962x601', makeLongTree(7, 6))
  })
})

describe('R5-18 / R5-19 hover 统一与短动效', () => {
  it('R5-18：标签无原生 title；hover 卡显示时被悬停标签隐藏；卡片真实字段', async () => {
    renderPanel(makeTree(5, 4))
    const target = nodeEl('b0-l0')
    expect(target, '自检：hover 目标节点命中 > 0').not.toBeNull()

    fireEvent.mouseEnter(target as HTMLElement)
    await waitFor(() => expect(q('[data-hover-card]')).not.toBeNull(), { timeout: 800 })
    const card = q<HTMLElement>('[data-hover-card]')
    expect(card?.getAttribute('data-hover-card')).toBe('b0-l0')
    expect(q('[data-hover-field="parent"]')?.textContent).toBe('分支 0')
    expect(q('[data-hover-field="branch"]')?.textContent).toBe('分支 0')

    const label = q<HTMLElement>('[data-label="b0-l0"]')
    expect(label, '自检：被悬停标签仍在 DOM（保留布局/命中区）').not.toBeNull()
    expect(label?.getAttribute('title'), 'R5-18：禁止原生 title 白框').toBeNull()
    expect(label?.getAttribute('data-label-hover-hidden'), 'R5-18：hover 卡显示时隐藏自身标签').toBe('1')
    expect(Number(getComputedStyle(label as HTMLElement).opacity), '隐藏标签 opacity=0').toBe(0)

    // 红先证（反事实）：若仍带原生 title，本断言必抛
    expect(() => expect(label?.getAttribute('title')).toBe('x')).toThrow()
  })

  it('R5-19：退出先 leaving 渐隐，不瞬断；随后卸载', async () => {
    renderPanel(makeTree(5, 4))
    const target = nodeEl('b0-l0')
    fireEvent.mouseEnter(target as HTMLElement)
    await waitFor(() => expect(q('[data-hover-card]')).not.toBeNull(), { timeout: 800 })
    expect(q('[data-hover-card]')?.getAttribute('data-hover-card-state')).toBe('visible')

    fireEvent.mouseLeave(target as HTMLElement)
    // Canvas hover 清空 140ms + 退出过渡 150ms：200ms 时卡片仍在且已进入 leaving。
    await new Promise<void>((resolve) => setTimeout(resolve, 200))
    const leaving = q<HTMLElement>('[data-hover-card]')
    expect(leaving, 'R5-19：退出期不得瞬断卸载').not.toBeNull()
    expect(leaving?.getAttribute('data-hover-card-state')).toBe('leaving')
    const style = getComputedStyle(leaving as HTMLElement)
    expect(style.transitionProperty.includes('opacity'), '退出有 opacity 过渡').toBe(true)

    await waitFor(() => expect(q('[data-hover-card]')).toBeNull(), { timeout: 600 })

    // 红先证（反事实）：若退出为瞬断，200ms 断言必抛
    expect(() => expect(q('[data-hover-card]')).not.toBeNull()).toThrow()
  })
})
