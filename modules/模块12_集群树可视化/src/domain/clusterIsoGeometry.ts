/**
 * f27 WP-B（R4-0 纯结构拆分 2026-10-23）→ R5 视觉还原（2026-10-24）：等轴测布局的几何基元。
 *
 * 本文件承载常量、类型、树坐标投影与障碍盒构造；不含标签求解与最终宽高汇总。
 * 纯函数：零 I/O、零时间/随机源；同输入同输出、不改输入。
 *
 * R5 视觉还原（人类 2026-10-24 裁决：当前实现与冻结样张差异巨大、不可用）：
 * 几何改为 V10.3 冻结样张 `index.html:1151-1173` 的轴向语义：
 * - **先序轴 = 水平**：叶按 DFS 顺序以 `1.92*baseL` 铺开，父 = 子均值；
 * - **深度轴 = 垂直向上**：`y = -depth * 3.25 * baseL`，根在底部；
 * - `worldL`：根 `1.28*baseL`、深度 1 `1.07*baseL`、其余 `baseL`；
 * - `baseL`：桌面 26 / <900 宽 22 / <600 宽 18（样张 `baseLFor`）。
 */
import type { ClusterTreeVM } from './clusterTree'

/** 样张 `baseLFor`：桌面默认 26（<900 → 22；<600 → 18 由调用方按视口选择）。 */
export const DEFAULT_ISO_BASE_L = 26
/** 叶间距系数（样张 `slot = 1.92*baseL`）。 */
export const ISO_SLOT_FACTOR = 1.92
/** 层间距系数（样张 `gap = 3.25*baseL`）。 */
export const ISO_DEPTH_FACTOR = 3.25
/** 兼容旧导出：默认叶间距 / 层间距改为 V10.3 系数（不再用 40/74 旧几何）。 */
export const DEFAULT_ISO_LEAF_GAP = DEFAULT_ISO_BASE_L * ISO_SLOT_FACTOR
export const DEFAULT_ISO_DEPTH_GAP = DEFAULT_ISO_BASE_L * ISO_DEPTH_FACTOR
export const DEFAULT_ISO_TOP = 0
export const DEFAULT_ISO_LEFT = 0
export const DEFAULT_ISO_LABEL_WIDTH = 132
export const DEFAULT_ISO_LEFT_LABEL_WIDTH = 112
export const ISO_LABEL_HEIGHT = 16

/** 视口宽度 → 样张 baseL（`index.html:1168-1173`）。 */
export const baseLForWidth = (width: number): number => {
  if (!Number.isFinite(width) || width <= 0) return DEFAULT_ISO_BASE_L
  if (width < 600) return 18
  if (width < 900) return 22
  return DEFAULT_ISO_BASE_L
}

/** 立方体世界边长（根 / 深度 1 / 其余）。 */
export const worldLOf = (depth: number, baseL: number = DEFAULT_ISO_BASE_L): number => {
  if (depth <= 0) return baseL * 1.28
  if (depth === 1) return baseL * 1.07
  return baseL
}

/**
 * 立方体体高比（V10.3 冻结样张 `index.html:1174-1178` 语义）。
 *
 * 冻结样张原文：「A cube stays a cube at every zoom / LOD / state. The old
 * per-LOD beta (.52 for G2, .85 for G1, .4-.75 for G3 states) made distant
 * cubes flat.」——因此恒返回 `1`：立方体高不随缩放 / LOD / 状态变化。
 */
export const betaFor = (_stateOrLod?: unknown): 1 => {
  void _stateOrLod
  return 1
}

export interface ClusterIsoPoint {
  id: string
  depth: number
  row: number
  /** 世界坐标（x 向右，y 向下；根在 (0,0)，深度向上为负 y） */
  x: number
  y: number
  /** 立方体世界边长（样张 `worldL`） */
  worldL: number
  /** 标签左上角（世界坐标；UI 标签层按屏幕空间二次求解） */
  labelX: number
  labelY: number
  labelWidth: number
}

export interface ClusterIsoBounds {
  minX: number
  minY: number
  maxX: number
  maxY: number
}

export interface ClusterIsoLayout {
  rootId: string
  nodes: ClusterIsoPoint[]
  maxDepth: number
  width: number
  height: number
  bounds: ClusterIsoBounds
  baseL: number
  leafGap: number
  depthGap: number
}

export interface ClusterIsoBox {
  x: number
  y: number
  w: number
  h: number
}

export interface ClusterIsoRawPoint {
  id: string
  depth: number
  row: number
  x: number
  y: number
  worldL: number
}

export interface ClusterIsoProjection {
  ordered: string[]
  raw: ClusterIsoRawPoint[]
  leafGap: number
  depthGap: number
  top: number
  baseL: number
}

export const overlaps = (a: ClusterIsoBox, b: ClusterIsoBox): boolean =>
  a.x < b.x + b.w && a.x + a.w > b.x && a.y < b.y + b.h && a.y + a.h > b.y

export const childrenOf = (vm: ClusterTreeVM, id: string): string[] =>
  Array.isArray(vm.nodes[id]?.children) ? vm.nodes[id].children.filter((child) => Boolean(vm.nodes[child])) : []

/**
 * 树坐标投影（V10.3 样张 `layoutWorld` 语义）：
 * - 叶 = DFS 先序（含未从根可达的孤儿根，显式保留为叶，不丢节点）；
 * - `x = (leafIndex - (leaves-1)/2) * 1.92*baseL`；父 = 子节点均值；
 * - `y = -depth * 3.25*baseL`（根在 0，深度向上）；
 * - `worldL` 按深度取 1.28/1.07/1.0 倍 baseL。
 */
export const projectClusterIso = (
  vm: ClusterTreeVM,
  options: { baseL?: number; leafGap?: number; depthGap?: number; top?: number; left?: number } = {}
): ClusterIsoProjection => {
  const baseL =
    options.baseL ??
    (options.leafGap && options.leafGap > 0 ? options.leafGap / ISO_SLOT_FACTOR : DEFAULT_ISO_BASE_L)
  const leafGap = options.leafGap ?? baseL * ISO_SLOT_FACTOR
  const depthGap = options.depthGap ?? baseL * ISO_DEPTH_FACTOR
  const top = options.top ?? DEFAULT_ISO_TOP
  const left = options.left ?? DEFAULT_ISO_LEFT

  const ordered = Array.isArray(vm.order) ? vm.order.filter((id) => Boolean(vm.nodes[id])) : []
  const rowOf = new Map<string, number>()
  ordered.forEach((id, index) => rowOf.set(id, index))

  // DFS 取叶（样张 `layoutWorld` 的 dfs）；孤儿根/不可达子树显式列为叶，避免静默丢节点。
  const leaves: string[] = []
  const seen = new Set<string>()
  const visit = (id: string): void => {
    if (seen.has(id)) return
    seen.add(id)
    const children = childrenOf(vm, id)
    if (children.length === 0) {
      leaves.push(id)
      return
    }
    children.forEach(visit)
  }
  if (vm.rootId && vm.nodes[vm.rootId]) visit(vm.rootId)
  for (const id of ordered) {
    if (!seen.has(id)) {
      seen.add(id)
      leaves.push(id)
    }
  }

  const xs = new Map<string, number>()
  leaves.forEach((id, index) => xs.set(id, (index - (leaves.length - 1) / 2) * leafGap))

  // 父 = 子均值（样张 `setX`）；叶保持叶序 x。
  const setX = (id: string, guard: Set<string>): number => {
    if (guard.has(id)) return xs.get(id) ?? 0
    guard.add(id)
    const children = childrenOf(vm, id)
    if (children.length === 0) {
      const value = xs.get(id) ?? 0
      xs.set(id, value)
      return value
    }
    const value = children.reduce((sum, child) => sum + setX(child, guard), 0) / children.length
    xs.set(id, value)
    return value
  }
  if (vm.rootId && vm.nodes[vm.rootId]) setX(vm.rootId, new Set())
  for (const id of ordered) {
    if (!xs.has(id)) setX(id, new Set())
  }

  const raw = ordered.map((id) => {
    const depth = Math.max(0, Math.floor(vm.nodes[id].depth))
    return {
      id,
      depth,
      row: rowOf.get(id) ?? 0,
      x: (xs.get(id) ?? 0) + left,
      y: top - depth * depthGap,
      worldL: worldLOf(depth, baseL)
    }
  })

  return { ordered, raw, leafGap, depthGap, top, baseL }
}

/** 障碍：所有立方体的包围盒（样张 `worldBBox` 口径：宽 1.732L、上 1.5L、下 0.5L）。 */
export const buildClusterIsoObstacles = (raw: ClusterIsoRawPoint[]): ClusterIsoBox[] =>
  raw.map((point) => {
    const half = 0.866 * point.worldL
    return {
      x: point.x - half,
      y: point.y - 1.5 * point.worldL,
      w: half * 2,
      h: 2 * point.worldL
    }
  })

// ============ F02-R10 WP3：IsoPoint 值相等复用（供 memo 节点保持 point 引用） ============

/**
 * IsoPoint 全字段值相等（不裁剪）：x/y/row/depth/worldL/labelX/labelY/labelWidth/id 全等。
 * 任一字段变化即判不等（保证不陈旧）。
 */
export const clusterIsoPointEqual = (a: ClusterIsoPoint, b: ClusterIsoPoint): boolean =>
  a.id === b.id &&
  a.depth === b.depth &&
  a.row === b.row &&
  a.x === b.x &&
  a.y === b.y &&
  a.worldL === b.worldL &&
  a.labelX === b.labelX &&
  a.labelY === b.labelY &&
  a.labelWidth === b.labelWidth

/**
 * 与上一版点表做值相等复用（纯函数；调用方持有上一版，无模块级缓存）：
 * 同 id 且全字段相等 ⇒ 返回旧对象引用；否则用新对象。返回数组恒为新数组（可按需 memo）。
 */
export const reuseEqualIsoPoints = (
  previous: readonly ClusterIsoPoint[] | undefined,
  next: readonly ClusterIsoPoint[]
): ClusterIsoPoint[] => {
  if (!previous || previous.length === 0) return [...next]
  const byId = new Map<string, ClusterIsoPoint>()
  for (const point of previous) byId.set(point.id, point)
  return next.map((point) => {
    const prior = byId.get(point.id)
    return prior !== undefined && clusterIsoPointEqual(prior, point) ? prior : point
  })
}
