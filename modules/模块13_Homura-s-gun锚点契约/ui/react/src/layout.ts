/**
 * H-13a · 确定性布局（无外部依赖）。
 *
 * 布局只是呈现：只放置 H-09 投影已经返回的节点，不新增/删除节点、不合并簇、
 * 不重新解释边。五种视图使用**不同几何语义**，避免“同一径向布局换皮”：
 * - constellation：星团 + 轨道（椭圆）；
 * - task：分层 DAG（左→右层级列）；
 * - evidence：锚点/证据双栏（证据固定在右栏）；
 * - time：时间轴（按 timestamp 从左到右）+ 纵向泳道；
 * - responsibility：owner/authority 分组列。
 */
import type { HsgGraphNode, HsgViewGraph, HsgViewKind } from './types'

export const TOP_LEVEL_KINDS = new Set(['cluster', 'scope', 'owner', 'rollback_epoch'])

export function isTopLevel(node: Pick<HsgGraphNode, 'kind'> | null | undefined): boolean {
  return Boolean(node && TOP_LEVEL_KINDS.has(node.kind))
}

export interface LayoutOptions {
  width?: number
  height?: number
  padding?: number
}

export interface Point {
  x: number
  y: number
}

const AUTH_KINDS = ['human', 'gn004', 'rule_engine', 'system_auto', 'none']

function clamp(value: number, low: number, high: number): number {
  return Math.max(low, Math.min(high, value))
}

function sizeOf(options: LayoutOptions): { width: number; height: number; padding: number } {
  return {
    width: Math.max(320, Number(options.width) || 1000),
    height: Math.max(240, Number(options.height) || 620),
    padding: Math.max(24, Number(options.padding) || 56)
  }
}

function ellipsePoint(
  cx: number,
  cy: number,
  rx: number,
  ry: number,
  index: number,
  total: number
): Point {
  if (total <= 1) return { x: cx, y: cy }
  const angle = -Math.PI / 2 + (index * 2 * Math.PI) / total
  return { x: cx + rx * Math.cos(angle), y: cy + ry * Math.sin(angle) }
}

function isEvidenceNode(node: HsgGraphNode): boolean {
  return (
    node.kind === 'evidence' ||
    node.kind === 'evidence_missing' ||
    node.kind === 'anchor_ref'
  )
}

function authorityOf(node: HsgGraphNode): string | null {
  const label = (node.labels ?? []).find((item) => AUTH_KINDS.includes(item))
  return label ?? null
}

function ownerKeyOf(node: HsgGraphNode): string {
  if (node.owner) return node.owner
  const authority = authorityOf(node)
  if (authority) return `authority:${authority}`
  return `kind:${node.kind}`
}

function timestampMs(node: HsgGraphNode): number | null {
  if (!node.timestamp) return null
  const value = Date.parse(node.timestamp)
  return Number.isFinite(value) ? value : null
}

// ============ constellation：星团 + 轨道 ============

function parentMap(
  edges: HsgViewGraph['edges'],
  nodeIds: Set<string>,
  topIds: Set<string>
): Map<string, string> {
  const parent = new Map<string, string>()
  for (const edge of edges) {
    if (!nodeIds.has(edge.source) || !nodeIds.has(edge.target)) continue
    if (edge.kind === 'part_of' && topIds.has(edge.target) && !parent.has(edge.source)) {
      parent.set(edge.source, edge.target)
    }
  }
  for (const edge of edges) {
    if (!nodeIds.has(edge.source) || !nodeIds.has(edge.target)) continue
    if (topIds.has(edge.target)) continue
    if (parent.has(edge.target)) continue
    if (edge.kind === 'evidences' || edge.kind === 'rollback') {
      parent.set(edge.target, edge.source)
    }
  }
  return parent
}

export function layoutConstellation(
  graph: HsgViewGraph,
  nodes: HsgGraphNode[],
  options: LayoutOptions = {}
): Map<string, Point> {
  const { width, height, padding } = sizeOf(options)
  const cx = width / 2
  const cy = height / 2
  const positions = new Map<string, Point>()
  const nodeIds = new Set(nodes.map((node) => node.id))
  const tops = nodes.filter(isTopLevel)
  const topIds = new Set(tops.map((node) => node.id))
  const rx = Math.max(60, width / 2 - padding - 30)
  const ry = Math.max(50, height / 2 - padding - 20)

  tops.forEach((node, index) => {
    const point = ellipsePoint(cx, cy, rx, ry, index, tops.length)
    positions.set(node.id, {
      x: clamp(point.x, padding, width - padding),
      y: clamp(point.y, padding, height - padding)
    })
  })

  const parent = parentMap(graph.edges ?? [], nodeIds, topIds)
  const children = nodes.filter((node) => !isTopLevel(node))
  const siblings = new Map<string, string[]>()
  for (const child of children) {
    const key = parent.get(child.id) ?? '__free__'
    const bucket = siblings.get(key) ?? []
    bucket.push(child.id)
    siblings.set(key, bucket)
  }
  const siblingIndex = new Map<string, { index: number; total: number }>()
  for (const ids of siblings.values()) {
    ids.forEach((id, index) => siblingIndex.set(id, { index, total: ids.length }))
  }

  const unplaced = new Set(children.map((node) => node.id))
  for (let round = 0; round < children.length + 1 && unplaced.size; round += 1) {
    let placedThisRound = 0
    for (const id of [...unplaced]) {
      const parentId = parent.get(id)
      if (parentId && !positions.has(parentId)) continue
      const { index, total } = siblingIndex.get(id) ?? { index: 0, total: 1 }
      if (parentId) {
        const origin = positions.get(parentId) as Point
        const radius = 64 + 26 * Math.floor(index / 8)
        const angle =
          -Math.PI / 2 + (index * 2 * Math.PI) / Math.max(1, Math.min(total, 8))
        positions.set(id, {
          x: clamp(origin.x + radius * Math.cos(angle), padding, width - padding),
          y: clamp(origin.y + radius * Math.sin(angle), padding, height - padding)
        })
      } else {
        const point = ellipsePoint(cx, cy, width * 0.44, height * 0.42, index, total)
        positions.set(id, {
          x: clamp(point.x, padding, width - padding),
          y: clamp(point.y, padding, height - padding)
        })
      }
      unplaced.delete(id)
      placedThisRound += 1
    }
    if (!placedThisRound) break
  }
  for (const id of unplaced) positions.set(id, { x: cx, y: cy })
  return positions
}

// ============ task：分层 DAG ============

const TASK_EDGE_KINDS = new Set(['part_of', 'refines', 'depends_on', 'applies_to', 'owned_by'])

export function layoutTask(
  graph: HsgViewGraph,
  nodes: HsgGraphNode[],
  options: LayoutOptions = {}
): Map<string, Point> {
  const { width, height, padding } = sizeOf(options)
  const positions = new Map<string, Point>()
  const ids = new Set(nodes.map((node) => node.id))
  const incoming = new Map<string, string[]>()
  const outgoing = new Map<string, string[]>()
  for (const edge of graph.edges ?? []) {
    if (!ids.has(edge.source) || !ids.has(edge.target)) continue
    if (!TASK_EDGE_KINDS.has(edge.kind)) continue
    const inc = incoming.get(edge.target) ?? []
    inc.push(edge.source)
    incoming.set(edge.target, inc)
    const out = outgoing.get(edge.source) ?? []
    out.push(edge.target)
    outgoing.set(edge.source, out)
  }

  const layer = new Map<string, number>()
  for (const node of nodes) {
    if (!incoming.has(node.id)) layer.set(node.id, 0)
  }
  for (let round = 0; round < nodes.length + 1; round += 1) {
    let changed = false
    for (const node of nodes) {
      const parents = incoming.get(node.id)
      if (!parents || parents.length === 0) continue
      const known = parents.filter((id) => layer.has(id))
      if (known.length !== parents.length) continue
      const next = Math.max(...known.map((id) => (layer.get(id) as number) + 1))
      if (layer.get(node.id) !== next) {
        layer.set(node.id, next)
        changed = true
      }
    }
    if (!changed) break
  }
  for (const node of nodes) {
    if (!layer.has(node.id)) layer.set(node.id, 0)
  }
  const maxLayer = Math.max(0, ...layer.values())
  const columns = maxLayer + 1
  const byLayer = new Map<number, HsgGraphNode[]>()
  for (const node of nodes) {
    const depth = layer.get(node.id) ?? 0
    const bucket = byLayer.get(depth) ?? []
    bucket.push(node)
    byLayer.set(depth, bucket)
  }
  for (const [depth, bucket] of byLayer) {
    bucket.sort((a, b) => a.label.localeCompare(b.label) || a.id.localeCompare(b.id))
    const x = columns === 1 ? width / 2 : padding + (depth * (width - 2 * padding)) / (columns - 1)
    bucket.forEach((node, index) => {
      const y =
        bucket.length === 1
          ? height / 2
          : padding + (index * (height - 2 * padding)) / (bucket.length - 1)
      positions.set(node.id, {
        x: clamp(x, padding, width - padding),
        y: clamp(y, padding, height - padding)
      })
    })
  }
  return positions
}

// ============ evidence：锚点 / 证据双栏 ============

export function layoutEvidence(
  _graph: HsgViewGraph,
  nodes: HsgGraphNode[],
  options: LayoutOptions = {}
): Map<string, Point> {
  const { width, height, padding } = sizeOf(options)
  const positions = new Map<string, Point>()
  const evidence = nodes.filter(isEvidenceNode)
  const clusters = nodes.filter((node) => node.kind === 'cluster')
  const anchors = nodes.filter((node) => !isEvidenceNode(node) && node.kind !== 'cluster')
  const evidenceIds = new Set(evidence.map((node) => node.id))

  const placeColumn = (
    list: HsgGraphNode[],
    x: number,
    yStart = padding,
    yEnd = height - padding
  ): void => {
    list
      .slice()
      .sort((a, b) => a.label.localeCompare(b.label) || a.id.localeCompare(b.id))
      .forEach((node, index) => {
        const y =
          list.length === 1 ? (yStart + yEnd) / 2 : yStart + (index * (yEnd - yStart)) / (list.length - 1)
        positions.set(node.id, { x, y: clamp(y, padding, height - padding) })
      })
  }

  placeColumn(clusters, padding + (width - 2 * padding) * 0.18)
  placeColumn(
    anchors.filter((node) => !evidenceIds.has(node.id)),
    padding + (width - 2 * padding) * 0.48
  )
  placeColumn(evidence, width - padding - 24)
  for (const node of nodes) {
    if (!positions.has(node.id)) positions.set(node.id, { x: width / 2, y: height / 2 })
  }
  return positions
}

// ============ time：时间轴 + 泳道 ============

function laneOf(node: HsgGraphNode): number {
  if (node.kind === 'rollback_epoch') return 0.16
  if (node.kind === 'cluster' || node.kind === 'scope') return 0.38
  if (node.kind === 'anchor') return 0.62
  if (isEvidenceNode(node)) return 0.82
  return 0.5
}

export function layoutTime(
  _graph: HsgViewGraph,
  nodes: HsgGraphNode[],
  options: LayoutOptions = {}
): Map<string, Point> {
  const { width, height, padding } = sizeOf(options)
  const positions = new Map<string, Point>()
  const ordered = nodes
    .map((node, index) => ({ node, index, ms: timestampMs(node) }))
    .sort((a, b) => {
      if (a.ms !== null && b.ms !== null && a.ms !== b.ms) return a.ms - b.ms
      if (a.ms !== null && b.ms === null) return -1
      if (a.ms === null && b.ms !== null) return 1
      return a.index - b.index
    })
  const count = ordered.length
  ordered.forEach((entry, index) => {
    const x =
      count <= 1
        ? width / 2
        : padding + (index * (width - 2 * padding)) / (count - 1)
    const y = padding + laneOf(entry.node) * (height - 2 * padding)
    positions.set(entry.node.id, {
      x: clamp(x, padding, width - padding),
      y: clamp(y, padding, height - padding)
    })
  })
  return positions
}

// ============ responsibility：owner / authority 分组列 ============

export function layoutResponsibility(
  _graph: HsgViewGraph,
  nodes: HsgGraphNode[],
  options: LayoutOptions = {}
): Map<string, Point> {
  const { width, height, padding } = sizeOf(options)
  const positions = new Map<string, Point>()
  const groups = new Map<string, HsgGraphNode[]>()
  for (const node of nodes) {
    const key = ownerKeyOf(node)
    const bucket = groups.get(key) ?? []
    bucket.push(node)
    groups.set(key, bucket)
  }
  const keys = [...groups.keys()].sort((a, b) => a.localeCompare(b))
  const columns = Math.max(1, keys.length)
  keys.forEach((key, columnIndex) => {
    const bucket = (groups.get(key) as HsgGraphNode[])
      .slice()
      .sort((a, b) => a.label.localeCompare(b.label) || a.id.localeCompare(b.id))
    const x =
      columns === 1
        ? width / 2
        : padding + (columnIndex * (width - 2 * padding)) / (columns - 1)
    bucket.forEach((node, index) => {
      const y =
        bucket.length === 1
          ? height / 2
          : padding + (index * (height - 2 * padding)) / (bucket.length - 1)
      positions.set(node.id, {
        x: clamp(x, padding, width - padding),
        y: clamp(y, padding, height - padding)
      })
    })
  })
  for (const node of nodes) {
    if (!positions.has(node.id)) positions.set(node.id, { x: width / 2, y: height / 2 })
  }
  return positions
}

export type LayoutKind = 'orbit' | 'layered' | 'bipartite' | 'timeline' | 'grouped'

export function layoutKindFor(view: HsgViewKind): LayoutKind {
  switch (view) {
    case 'task':
      return 'layered'
    case 'evidence':
      return 'bipartite'
    case 'time':
      return 'timeline'
    case 'responsibility':
      return 'grouped'
    case 'constellation':
    default:
      return 'orbit'
  }
}

export function layoutFor(
  view: HsgViewKind,
  graph: HsgViewGraph,
  nodes: HsgGraphNode[],
  options: LayoutOptions = {}
): Map<string, Point> {
  switch (view) {
    case 'task':
      return layoutTask(graph, nodes, options)
    case 'evidence':
      return layoutEvidence(graph, nodes, options)
    case 'time':
      return layoutTime(graph, nodes, options)
    case 'responsibility':
      return layoutResponsibility(graph, nodes, options)
    case 'constellation':
    default:
      return layoutConstellation(graph, nodes, options)
  }
}
