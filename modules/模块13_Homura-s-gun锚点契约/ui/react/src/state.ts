/**
 * H-13a · 纯 UI 状态机（无 DOM、无数据派生）。
 *
 * 只记录“人正在看什么”：当前视图、语义缩放、选中节点与下钻轨迹。
 * 不 fold、不 hash、不生成 root/state/meaning —— 那些字段由 scene 原样透传。
 */
import type { HsgViewKind, HsgZoomLevel } from './types'

export const VIEW_KINDS: HsgViewKind[] = [
  'constellation',
  'task',
  'evidence',
  'time',
  'responsibility'
]

export interface ViewMeta {
  kind: HsgViewKind
  label: string
  hint: string
}

export const VIEW_META: ViewMeta[] = [
  { kind: 'constellation', label: '星座', hint: '簇=星团 · 锚点=宝石' },
  { kind: 'task', label: '任务', hint: '范围 DAG / roll-up · 分层' },
  { kind: 'evidence', label: '证据', hint: '锚点—证据双栏 · 虚线=缺失/过期' },
  { kind: 'time', label: '时间', hint: '时间轴 + 回滚纪元' },
  { kind: 'responsibility', label: '责任', hint: 'owner/authority 分组 · 冲突高亮' }
]

export const ZOOM_LEVELS: HsgZoomLevel[] = ['far', 'mid', 'near']

export const ZOOM_META = [
  { level: 'far' as const, label: '远', hint: '簇 / 星团' },
  { level: 'mid' as const, label: '中', hint: '热锚点 / 异常' },
  { level: 'near' as const, label: '近', hint: '单宝石 + 卡 + 证明' }
]

export const DEFAULT_VIEW: HsgViewKind = 'constellation'
export const DEFAULT_ZOOM: HsgZoomLevel = 'far'

export interface UiTrailEntry {
  id: string
  label: string
  kind: string
}

export interface UiState {
  view: HsgViewKind
  zoom: HsgZoomLevel
  selectedId: string | null
  trail: UiTrailEntry[]
}

function assertView(kind: string): asserts kind is HsgViewKind {
  if (!VIEW_KINDS.includes(kind as HsgViewKind)) {
    throw new Error(`unknown view '${kind}'; allowed=${VIEW_KINDS.join(',')}`)
  }
}

function assertZoom(level: string): asserts level is HsgZoomLevel {
  if (!ZOOM_LEVELS.includes(level as HsgZoomLevel)) {
    throw new Error(`unknown zoom '${level}'; allowed=${ZOOM_LEVELS.join(',')}`)
  }
}

export function createUiState(init: Partial<UiState> = {}): UiState {
  const view = init.view ?? DEFAULT_VIEW
  const zoom = init.zoom ?? DEFAULT_ZOOM
  assertView(view)
  assertZoom(zoom)
  return {
    view,
    zoom,
    selectedId: init.selectedId ?? null,
    trail: Array.isArray(init.trail) ? init.trail.slice() : []
  }
}

export function setView(state: UiState, kind: HsgViewKind): UiState {
  assertView(kind)
  return { ...state, view: kind, selectedId: null, trail: [] }
}

export function setZoom(state: UiState, level: HsgZoomLevel): UiState {
  assertZoom(level)
  return { ...state, zoom: level }
}

export function depthForZoom(level: HsgZoomLevel): number {
  assertZoom(level)
  return ZOOM_LEVELS.indexOf(level)
}

export function zoomForDepth(depth: number): HsgZoomLevel {
  if (![0, 1, 2].includes(depth)) {
    throw new Error(`unknown depth '${depth}'; allowed=0,1,2`)
  }
  return ZOOM_LEVELS[depth]
}

/** 向 `step` 方向移动一级（+1 进 / -1 出）；两端夹取。 */
export function zoomBy(state: UiState, step: number): UiState {
  const index = ZOOM_LEVELS.indexOf(state.zoom)
  const next = Math.max(0, Math.min(ZOOM_LEVELS.length - 1, index + step))
  return { ...state, zoom: ZOOM_LEVELS[next] }
}

export interface DrillNode {
  id: string
  label?: string
  kind?: string
}

function topLevelNode(node: DrillNode): boolean {
  const kind = node.kind
  return (
    kind === 'cluster' ||
    kind === 'owner' ||
    kind === 'scope' ||
    kind === 'rollback_epoch'
  )
}

/**
 * 点击下钻：cluster/owner/scope -> 展开成员（mid）；任意成员 -> near（单宝石 + 卡 + 证明）。
 * trail 仅用于面包屑回退。
 */
export function drillDown(state: UiState, node: DrillNode): UiState {
  if (!node || typeof node.id !== 'string' || !node.id) {
    throw new Error('drillDown requires a node with an id')
  }
  const entry: UiTrailEntry = {
    id: node.id,
    label: node.label ?? node.id,
    kind: node.kind ?? 'node'
  }
  const trail = [...state.trail, entry]
  const zoom: HsgZoomLevel = topLevelNode(node) ? 'mid' : 'near'
  return { ...state, selectedId: node.id, trail, zoom }
}

export function selectNode(state: UiState, nodeId: string | null): UiState {
  if (typeof nodeId !== 'string' && nodeId !== null) {
    throw new Error('selectNode requires a string id or null')
  }
  return { ...state, selectedId: nodeId }
}

export function goBack(state: UiState): UiState {
  if (!state.trail.length) {
    return { ...state, selectedId: null, zoom: 'far' }
  }
  const trail = state.trail.slice(0, -1)
  const depth = Math.min(trail.length, 2)
  return {
    ...state,
    trail,
    selectedId: trail.length ? trail[trail.length - 1].id : null,
    zoom: ZOOM_LEVELS[depth]
  }
}

export function resetView(state: UiState): UiState {
  return { ...state, selectedId: null, trail: [], zoom: 'far' }
}

export function breadcrumb(state: UiState): UiTrailEntry[] {
  return state.trail.map((entry) => ({ ...entry }))
}
