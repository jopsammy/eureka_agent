/**
 * H-13a · 纯场景构建器（UI 原样消费 H-09 投影）。
 *
 * `buildScene` 不 fold、不 hash、不重新聚类、不生成 meaning/action。
 * 它只读取 `snapshot.views[kind]`（ViewGraph.to_dict）与 `snapshot.push`，
 * 决定“当前缩放下可见什么”，并按视图选择不同布局。
 */
import {
  VIEW_META,
  ZOOM_META,
  breadcrumb,
  depthForZoom,
  type UiState
} from './state'
import {
  isTopLevel,
  layoutFor,
  layoutKindFor,
  type LayoutKind,
  type Point
} from './layout'
import type {
  HsgGraphEdge,
  HsgGraphNode,
  HsgUiSnapshot,
  HsgViewGraph,
  HsgViewKind
} from './types'

export const COLOR_HEX: Record<string, string> = {
  ok: '#4ade80',
  warn: '#fbbf24',
  critical: '#f87171',
  unknown: '#94a3b8'
}

export const KIND_LABEL: Record<string, string> = {
  cluster: '星团',
  anchor: '宝石',
  owner: '责任域',
  scope: '范围',
  evidence: '证据',
  evidence_missing: '缺失证据',
  rollback_epoch: '回滚纪元',
  anchor_ref: '未解析锚点'
}

const VIEW_LABELS: Record<string, string> = Object.fromEntries(
  VIEW_META.map((item) => [item.kind, item.label])
)
const ZOOM_LABELS: Record<string, string> = Object.fromEntries(
  ZOOM_META.map((item) => [item.level, item.label])
)

export interface BadgeValues {
  unknown: boolean
  critical: string
  conflict: string
  rollback: string
  views: string
}

/**
 * 错误/未知态 badge。缺失/损坏视图是“不可判定”，不是“0 critical / 0 conflict”。
 */
export function badgeValues(scene: Scene | null | undefined): BadgeValues {
  const unknown = scene?.error != null || scene?.budget?.unknown === true
  const show = (value: number | null | undefined): string =>
    unknown || value === null || value === undefined ? '—' : String(value)
  return {
    unknown,
    critical: show(scene?.budget?.criticalCount),
    conflict: show(scene?.budget?.conflictCount),
    rollback: show(scene?.budget?.rollbackCount),
    views: Number.isFinite(scene?.tabs?.length) ? String((scene as Scene).tabs.length) : '—'
  }
}

/**
 * 预算/省略行。未知预算绝不能渲染“全部展开”的伪成功文案。
 */
export function budgetLabel(budget: SceneBudget | null | undefined): string {
  if (
    !budget ||
    budget.unknown === true ||
    budget.budget === null ||
    budget.omitted === null
  ) {
    return '预算 — · 已省略 — · 不可判定'
  }
  const parts = [`预算 ${budget.budget}`, `已省略 ${budget.omitted}`, budget.text || '全部对象已展开']
  return parts.filter(Boolean).join(' · ')
}

export function getViewGraph(snapshot: HsgUiSnapshot, state: UiState): HsgViewGraph {
  const graph = snapshot?.views?.[state.view]
  if (!graph) {
    throw new Error(`snapshot has no view '${state.view}'`)
  }
  return graph
}

export function isConflictNode(node: HsgGraphNode): boolean {
  const labels = node.labels ?? []
  if (node.attributes?.conflict === true) return true
  if (labels.includes('conflict')) return true
  return String(node.state?.S ?? '').startsWith('conflict')
}

export function isRollbackNode(node: HsgGraphNode): boolean {
  return (
    node.kind === 'rollback_epoch' ||
    node.kind === 'anchor_ref' ||
    (node.labels ?? []).includes('rollback')
  )
}

function isAnomalous(node: HsgGraphNode): boolean {
  return (
    node.pulse === true ||
    node.color === 'critical' ||
    isConflictNode(node) ||
    isRollbackNode(node)
  )
}

function focusIdFor(graph: HsgViewGraph, state: UiState, depth: number): string | null {
  if (state.selectedId) return state.selectedId
  if (depth < 2) return null
  const nodes = graph.nodes ?? []
  const anchor = nodes.find((node) => node.kind === 'anchor')
  return (anchor ?? nodes[0])?.id ?? null
}

/**
 * 缩放可见性是**对已投影图的呈现过滤**：
 * far  -> 顶层对象（cluster/scope/owner/epoch）
 * mid  -> 顶层 + 热/异常/冲突/回滚成员
 * near -> 一个焦点宝石 + 其直接邻居 + 卡片
 */
export function visibleNodes(
  graph: HsgViewGraph,
  zoom: UiState['zoom'],
  selectedId: string | null = null
): HsgGraphNode[] {
  const depth = depthForZoom(zoom)
  const nodes = graph.nodes ?? []
  const ids = new Set(nodes.map((node) => node.id))
  let keep: Set<string>
  if (depth === 0) {
    keep = new Set(nodes.filter(isTopLevel).map((node) => node.id))
  } else if (depth === 1) {
    keep = new Set(
      nodes.filter((node) => isTopLevel(node) || isAnomalous(node)).map((node) => node.id)
    )
  } else {
    const focusId = focusIdFor(graph, { selectedId } as UiState, depth)
    keep = new Set(focusId ? [focusId] : [])
    for (const edge of graph.edges ?? []) {
      if (!ids.has(edge.source) || !ids.has(edge.target)) continue
      if (edge.source === focusId) keep.add(edge.target)
      if (edge.target === focusId) keep.add(edge.source)
    }
  }
  if (selectedId && ids.has(selectedId)) {
    keep.add(selectedId)
    if (depth === 1) {
      for (const edge of graph.edges ?? []) {
        if (!ids.has(edge.source) || !ids.has(edge.target)) continue
        if (edge.source === selectedId) keep.add(edge.target)
        if (edge.target === selectedId) keep.add(edge.source)
      }
    }
  }
  return nodes.filter((node) => keep.has(node.id))
}

export function visibleEdges(graph: HsgViewGraph, nodeIds: Set<string>): HsgGraphEdge[] {
  return (graph.edges ?? []).filter(
    (edge) => nodeIds.has(edge.source) && nodeIds.has(edge.target)
  )
}

export interface SceneTab {
  kind: HsgViewKind
  label: string
  hint: string
  active: boolean
  nodeCount: number | null
  omitted: number | null
}

function tabsFor(snapshot: HsgUiSnapshot, state: UiState): SceneTab[] {
  return VIEW_META.map((meta) => {
    const graph = snapshot?.views?.[meta.kind]
    return {
      kind: meta.kind,
      label: meta.label,
      hint: meta.hint,
      active: meta.kind === state.view,
      nodeCount: graph?.node_count ?? null,
      omitted: graph?.omitted ?? null
    }
  })
}

export interface SceneNode {
  id: string
  kind: string
  kindLabel: string
  label: string
  labels: string[]
  state: Record<string, string> | null
  owner: string | null
  timestamp: string | null
  x: number
  y: number
  r: number
  fill: string
  opacity: number
  pulse: boolean
  conflict: boolean
  rollback: boolean
  critical: boolean
  selected: boolean
  proof: {
    claim: string | null
    evidence: string[]
    root: string | null
  }
}

function presentNode(node: HsgGraphNode, position: Point, selectedId: string | null): SceneNode {
  const labels = node.labels ?? []
  const impact = Number.isFinite(Number(node.impact)) ? Number(node.impact) : 1
  const brightness =
    node.brightness === null || node.brightness === undefined
      ? 0.55
      : Math.max(0, Math.min(1, Number(node.brightness)))
  const conflict = isConflictNode(node)
  const rollback = isRollbackNode(node)
  return {
    id: node.id,
    kind: node.kind,
    kindLabel: KIND_LABEL[node.kind] ?? node.kind,
    label: node.label,
    labels,
    state: node.state ?? null,
    owner: node.owner ?? null,
    timestamp: node.timestamp ?? null,
    x: position.x,
    y: position.y,
    r: 7 + Math.min(impact, 12) * 1.7,
    fill: COLOR_HEX[node.color ?? 'unknown'] ?? COLOR_HEX.unknown,
    opacity: 0.35 + 0.65 * brightness,
    pulse: node.pulse === true,
    conflict,
    rollback,
    critical: node.attributes?.critical === true,
    selected: node.id === selectedId,
    proof: {
      claim: node.proof?.claim ?? null,
      evidence: [...(node.proof?.evidence ?? [])],
      root: node.proof?.root ?? null
    }
  }
}

export interface SceneEdge {
  id: string
  source: string
  target: string
  kind: string
  dashed: boolean
  highlight: boolean
  x1: number
  y1: number
  x2: number
  y2: number
}

export interface SceneMember {
  id: string
  label: string
  kind: string
}

function memberLabels(graph: HsgViewGraph, nodeId: string): SceneMember[] {
  const byId = new Map((graph.nodes ?? []).map((node) => [node.id, node]))
  const members: SceneMember[] = []
  for (const edge of graph.edges ?? []) {
    if (edge.kind !== 'part_of') continue
    if (edge.target !== nodeId) continue
    const member = byId.get(edge.source)
    if (member) members.push({ id: member.id, label: member.label, kind: member.kind })
  }
  return members
}

function pushItemFor(snapshot: HsgUiSnapshot, node: HsgGraphNode) {
  const items = snapshot?.push?.items ?? []
  return items.find((item) => item.key === node.label) ?? null
}

export interface SceneDetail {
  id: string
  kind: string
  kindLabel: string
  label: string
  state: Record<string, string> | null
  labels: string[]
  owner: string | null
  timestamp: string | null
  attributes: Record<string, unknown>
  claim: string | null
  evidence: string[]
  root: string | null
  members: SceneMember[]
  conflict: boolean
  rollback: boolean
  meaning: string | null
  action: string | null
}

function detailFor(
  snapshot: HsgUiSnapshot,
  graph: HsgViewGraph,
  nodeId: string | null
): SceneDetail | null {
  if (!nodeId) return null
  const node = (graph.nodes ?? []).find((item) => item.id === nodeId)
  if (!node) return null
  const item = node.kind === 'cluster' ? pushItemFor(snapshot, node) : null
  return {
    id: node.id,
    kind: node.kind,
    kindLabel: KIND_LABEL[node.kind] ?? node.kind,
    label: node.label,
    state: node.state ?? null,
    labels: [...(node.labels ?? [])],
    owner: node.owner ?? null,
    timestamp: node.timestamp ?? null,
    attributes: { ...(node.attributes ?? {}) },
    claim: node.proof?.claim ?? null,
    evidence: [...(node.proof?.evidence ?? [])],
    root: node.proof?.root ?? null,
    members: memberLabels(graph, node.id),
    conflict: isConflictNode(node),
    rollback: isRollbackNode(node),
    meaning: item?.meaning ?? null,
    action: item?.action ?? null
  }
}

export interface ScenePush {
  boundary: string | null
  status: string
  ok: boolean
  note: string | null
  meaning: string | null
  action: string | null
  root: string | null
  remaining: number
  lineCount: number | null
  overExpected: boolean
  overReason: string | null
  items: Array<{
    key: string
    condition: string | null
    critical: boolean
    hot: boolean
    meaning: string | null
    action: string | null
  }>
}

function pushSummary(snapshot: HsgUiSnapshot): ScenePush | null {
  const push = snapshot?.push
  if (!push) return null
  return {
    boundary: push.boundary ?? null,
    status: push.status,
    ok: push.ok,
    note: push.note ?? null,
    meaning: push.meaning ?? null,
    action: push.action ?? null,
    root: push.root ?? null,
    remaining: push.remaining ?? 0,
    lineCount: push.line_count ?? null,
    overExpected: push.over_expected === true,
    overReason: push.over_reason ?? null,
    items: (push.items ?? []).map((item) => ({
      key: item.key,
      condition: item.condition ?? null,
      critical: item.critical === true,
      hot: item.hot === true,
      meaning: item.meaning ?? null,
      action: item.action ?? null
    }))
  }
}

export interface SceneBudget {
  unknown?: boolean
  budget: number | null
  omitted: number | null
  over: boolean | null
  text: string
  criticalCount: number | null
  conflictCount: number | null
  rollbackCount: number | null
}

export interface Scene {
  view: HsgViewKind
  zoom: UiState['zoom']
  depth: number
  size: { width: number; height: number }
  layoutKind: LayoutKind
  viewLabel: string
  zoomLabel: string
  root: string | null
  note: string
  /** 只读归档投影（source=archive 且 archive.total>0）。 */
  archived: boolean
  archiveTotal: number | null
  archiveRoot: string | null
  tabs: SceneTab[]
  breadcrumb: Array<{ id: string; label: string; kind: string }>
  nodes: SceneNode[]
  edges: SceneEdge[]
  focusId: string | null
  selectedId: string | null
  detail: SceneDetail | null
  push: ScenePush | null
  budget: SceneBudget
  empty: { is: boolean; text: string }
  statusLine: string
  error?: { kind: string; view: string; message: string; detail: string | null }
}

function sceneSize(options: { width?: number; height?: number }): { width: number; height: number } {
  return {
    width: Math.max(320, Number(options.width) || 1000),
    height: Math.max(240, Number(options.height) || 620)
  }
}

function errorScene(
  snapshot: HsgUiSnapshot,
  state: UiState,
  kind: string,
  detail: unknown,
  options: { width?: number; height?: number }
): Scene {
  const { width, height } = sceneSize(options)
  const view = state?.view ?? 'unknown'
  const zoom = state?.zoom ?? 'far'
  let depth = 0
  try {
    depth = depthForZoom(zoom)
  } catch {
    depth = 0
  }
  const message =
    kind === 'view_missing'
      ? `视图不可用：${view}`
      : `视图不可用：${view}（视图数据结构异常）`
  return {
    view: view as HsgViewKind,
    zoom,
    depth,
    size: { width, height },
    layoutKind: 'orbit',
    viewLabel: VIEW_LABELS[view] ?? view,
    zoomLabel: ZOOM_LABELS[zoom] ?? zoom,
    root: null,
    note: '',
    archived: false,
    archiveTotal: null,
    archiveRoot: null,
    tabs: tabsFor(snapshot, state ?? ({ view } as UiState)),
    breadcrumb: Array.isArray(state?.trail) ? breadcrumb(state) : [],
    nodes: [],
    edges: [],
    focusId: null,
    selectedId: null,
    detail: null,
    push: pushSummary(snapshot),
    budget: {
      unknown: true,
      budget: null,
      omitted: null,
      over: null,
      text: '不可判定',
      criticalCount: null,
      conflictCount: null,
      rollbackCount: null
    },
    empty: { is: false, text: '' },
    statusLine: message,
    error: { kind, view, message, detail: detail ? String(detail) : null }
  }
}

/**
 * UI 安全入口：缺失/损坏视图不抛异常，返回显式错误场景（0 节点），
 * 渲染器据此清空旧画布并显示「视图不可用：<kind>」。
 */
export function buildSceneSafe(
  snapshot: HsgUiSnapshot,
  state: UiState,
  options: { width?: number; height?: number } = {}
): Scene {
  const graph = snapshot?.views?.[state?.view]
  if (!graph) {
    return errorScene(snapshot, state, 'view_missing', 'snapshot.views 中没有该 kind', options)
  }
  if (!Array.isArray(graph.nodes) || !Array.isArray(graph.edges)) {
    return errorScene(snapshot, state, 'view_broken', 'graph.nodes / graph.edges 不是数组', options)
  }
  try {
    return buildScene(snapshot, state, options)
  } catch (error) {
    return errorScene(
      snapshot,
      state,
      'view_broken',
      error instanceof Error ? error.message : error,
      options
    )
  }
}

export function buildScene(
  snapshot: HsgUiSnapshot,
  state: UiState,
  options: { width?: number; height?: number } = {}
): Scene {
  const graph = getViewGraph(snapshot, state)
  const depth = depthForZoom(state.zoom)
  const { width, height } = sceneSize(options)
  const fullNodes = graph.nodes ?? []
  const archived = Boolean(
    snapshot.source === 'archive' && snapshot.archive && snapshot.archive.total > 0
  )
  // 归档投影是独立只读视图（87/88/173/87/88 节点）；默认星座必须同时显示
  // 1 簇 + 86 宝石，而不是被 active 语义的 far 过滤成空壳。near 仍保留单点聚焦。
  const nodes = archived && depth < 2
    ? fullNodes
    : visibleNodes(graph, state.zoom, state.selectedId)
  const positions = layoutFor(state.view, graph, nodes, { ...options, width, height })
  const sceneNodes = nodes.map((node) =>
    presentNode(node, positions.get(node.id) ?? { x: 0, y: 0 }, state.selectedId)
  )
  const sceneNodeIds = new Set(sceneNodes.map((node) => node.id))
  const edges = visibleEdges(graph, sceneNodeIds)
    .map((edge) => {
      const source = positions.get(edge.source)
      const target = positions.get(edge.target)
      if (!source || !target) return null
      return {
        id: `${edge.kind}:${edge.source}->${edge.target}`,
        source: edge.source,
        target: edge.target,
        kind: edge.kind,
        dashed: edge.dashed === true,
        highlight:
          edge.kind === 'rollback' ||
          edge.attributes?.conflict === true ||
          edge.attributes?.expired === true,
        x1: source.x,
        y1: source.y,
        x2: target.x,
        y2: target.y
      }
    })
    .filter((edge): edge is SceneEdge => edge !== null)

  const focusId = depth === 2 ? focusIdFor(graph, state, depth) : state.selectedId
  const criticalCount = fullNodes.filter(
    (node) => node.kind === 'cluster' && node.attributes?.critical === true
  ).length
  const conflictCount = fullNodes.filter(isConflictNode).length
  const rollbackCount = fullNodes.filter(isRollbackNode).length
  const omitted = Number(graph.omitted) || 0
  const empty = fullNodes.length === 0
  const viewLabel = VIEW_LABELS[state.view] ?? state.view
  const zoomLabel = ZOOM_LABELS[state.zoom] ?? state.zoom

  return {
    view: state.view,
    zoom: state.zoom,
    depth,
    size: { width, height },
    layoutKind: layoutKindFor(state.view),
    viewLabel,
    zoomLabel,
    root: graph.root ?? null,
    note: graph.note ?? '',
    archived,
    archiveTotal: archived ? (snapshot.archive?.total ?? null) : null,
    archiveRoot: archived ? (snapshot.archive?.root ?? null) : null,
    tabs: tabsFor(snapshot, state),
    breadcrumb: breadcrumb(state),
    nodes: sceneNodes,
    edges,
    focusId,
    selectedId: state.selectedId,
    detail: detailFor(snapshot, graph, focusId),
    push: pushSummary(snapshot),
    budget: {
      budget: graph.budget ?? null,
      omitted,
      over: omitted > 0,
      text: graph.note ?? '',
      criticalCount,
      conflictCount,
      rollbackCount
    },
    empty: {
      is: empty,
      text: empty ? graph.note || '当前无簇' : ''
    },
    statusLine: archived
      ? `归档（非活跃）· ${snapshot.archive?.total ?? 0} · ${viewLabel} · ${zoomLabel} · 可见 ${sceneNodes.length}/${fullNodes.length} 节点 · ${edges.length} 边`
      : `${viewLabel} · ${zoomLabel} · 可见 ${sceneNodes.length}/${fullNodes.length} 节点 · ${edges.length} 边`
  }
}
