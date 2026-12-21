/**
 * f27 WP-B（R4-0 纯结构拆分 2026-10-23）：标签候选位碰撞求解。
 *
 * 候选位：下 / 上 / 右 / 左 / 下二行 / 上二行，按序尝试，保证标签不压 cube、不压住
 * 已放标签；全部失败时按「下 + 逐行下移」退让（最多 24 次），不做无界循环。
 *
 * W1-β / G4 / R4-3（2026-10-24）：跟手渲染与**标签预算**（`labelBudgetFor`）。
 *
 * R5 视觉还原（2026-10-24）：几何改为 V10.3 样张轴向（叶序水平、深度向上、根在底部），
 * 标签候选位随之按 `worldL` 重算；求解仍是纯函数（零 I/O、零时间/随机源）。
 */
import {
  DEFAULT_ISO_LABEL_WIDTH,
  DEFAULT_ISO_LEFT_LABEL_WIDTH,
  ISO_LABEL_HEIGHT,
  overlaps,
  type ClusterIsoBox,
  type ClusterIsoPoint,
  type ClusterIsoRawPoint
} from './clusterIsoGeometry'

/** 全量标签硬上限（冻结 `MAXFULL`，`index.html:795`）。 */
export const LABEL_MAX_FULL = 24
/**
 * R5 第二批 #4（2026-10-24）：全屏常驻标签目标硬上限 = 8。
 * 只保留分支根 / 异常 / 选中 / hover；不允许 20+ 铺满（`labelBudgetFor` 目标口径收紧）。
 */
export const LABEL_MAX_FULLSCREEN = 8
/** 全屏预算高度扣除（冻结 `INSET_TOP=64` / `INSET_BOTTOM=56`）。 */
export const LABEL_INSET_TOP = 64
export const LABEL_INSET_BOTTOM = 56
/** 非全屏常驻标签上限（hover / 选中聚焦强留）。 */
export const LABEL_MAX_PERSISTENT = 4

export interface LabelBudgetInput {
  width: number
  height: number
  visibleCount: number
  k: number
  fullscreen: boolean
}

export interface LabelBudget {
  target: number
  cap: number
}

/** 标签预算硬上限（冻结 `index.html:1636-1640`）。 */
export const labelCapFor = (width: number, height: number): number => {
  const usableH = Math.max(120, height - LABEL_INSET_TOP - LABEL_INSET_BOTTOM)
  const area = Math.max(1, width) * usableH
  return Math.min(LABEL_MAX_FULL, Math.max(8, Math.round(LABEL_MAX_FULL * Math.sqrt(area / 1312000))))
}

/**
 * 渲染期标签预算（冻结 `computeBudget` 的 V10.3 目标口径）：
 * - `cap = labelCapFor`；
 * - 占用密度：`visibleCount<=32 ? 0.72 : 0.92`；
 * - `k<0.55 ⇒ ≤12`；`k>1.6 ⇒ cap+4`（上限 24）；
 * - 非全屏 `target=0`（常驻 0；hover/选中 ≤4）；
 * - 全屏 `target` 一律再受 `LABEL_MAX_FULLSCREEN=8` 收紧（R5 第二批 #4）。
 */
export const labelBudgetFor = ({ width, height, visibleCount, k, fullscreen }: LabelBudgetInput): LabelBudget => {
  let cap = labelCapFor(width, height)
  if (!fullscreen) return { target: 0, cap }
  const count = Math.max(0, visibleCount)
  const density = count <= 32 ? 0.72 : 0.92
  let target = Math.min(cap, Math.round(cap * density))
  if (k < 0.55) target = Math.min(target, 12)
  if (k > 1.6) {
    cap = Math.min(LABEL_MAX_FULL, cap + 4)
    target = Math.min(cap, target + 4)
  }
  return { target: Math.min(LABEL_MAX_FULLSCREEN, Math.max(4, target)), cap }
}

export interface ClusterIsoLabelPlacement {
  labelX: number
  labelY: number
  labelWidth: number
}

/** V10.3 屏幕空间标签候选位（8 向；`index.html:1646-1657` `anchorRect` 语义）。 */
export type LabelAnchor = 'R' | 'L' | 'T' | 'B' | 'RT' | 'RB' | 'LT' | 'LB'

export const LABEL_ANCHORS: readonly LabelAnchor[] = ['R', 'L', 'T', 'B', 'RT', 'RB', 'LT', 'LB']

/** 候选位与节点包围盒的固定间隙（样张 `anchorRect` 的 `g=10`）。 */
export const LABEL_ANCHOR_GAP = 10

/** 强制标签 rail 回落的最大距离（样张 `solveLabels`：`<=260` 才落）。 */
export const LABEL_RAIL_MAX_DISTANCE = 260

export interface LabelRect {
  x: number
  y: number
  w: number
  h: number
}

export interface LabelAnchorBox {
  left: number
  right: number
  top: number
  bottom: number
  cx: number
  cy: number
}

export const labelAnchorBox = (rect: LabelRect): LabelAnchorBox => ({
  left: rect.x,
  right: rect.x + rect.w,
  top: rect.y,
  bottom: rect.y + rect.h,
  cx: rect.x + rect.w / 2,
  cy: rect.y + rect.h / 2
})

const includesPad = (a: LabelRect, b: LabelRect, pad: number): boolean =>
  !(a.x + a.w + pad <= b.x || b.x + b.w + pad <= a.x || a.y + a.h + pad <= b.y || b.y + b.h + pad <= a.y)

export const labelRectOverlap = (a: LabelRect, b: LabelRect, pad = 0): boolean => includesPad(a, b, pad)

export const labelGapBetween = (a: LabelRect, b: LabelRect): number => {
  const dx = Math.max(0, Math.max(b.x - a.x - a.w, a.x - b.x - b.w))
  const dy = Math.max(0, Math.max(b.y - a.y - a.h, a.y - b.y - b.h))
  return Math.hypot(dx, dy)
}

/** 8 向候选位（`R/L/T/B/RT/RB/LT/LB`，默认 10px 间隙）。 */
export const labelAnchorRect = (
  box: LabelAnchorBox,
  anchor: LabelAnchor,
  width: number,
  height: number,
  gap: number = LABEL_ANCHOR_GAP
): LabelRect => {
  switch (anchor) {
    case 'L':
      return { x: box.left - gap - width, y: box.cy - height / 2, w: width, h: height }
    case 'T':
      return { x: box.cx - width / 2, y: box.top - gap - height, w: width, h: height }
    case 'B':
      return { x: box.cx - width / 2, y: box.bottom + gap, w: width, h: height }
    case 'RT':
      return { x: box.right + gap, y: box.top - gap - height, w: width, h: height }
    case 'RB':
      return { x: box.right + gap, y: box.bottom + gap, w: width, h: height }
    case 'LT':
      return { x: box.left - gap - width, y: box.top - gap - height, w: width, h: height }
    case 'LB':
      return { x: box.left - gap - width, y: box.bottom + gap, w: width, h: height }
    case 'R':
    default:
      return { x: box.right + gap, y: box.cy - height / 2, w: width, h: height }
  }
}

export interface LabelLeader {
  x1: number
  y1: number
  x2: number
  y2: number
  len: number
}

/**
 * 标签引线（样张 `leaderFor`）：`gap<=10` 不画；非 pinned 截断 22px，pinned 截断 260px。
 */
export const labelLeaderFor = (nodeRect: LabelRect, labelRect: LabelRect, maxLen = 22): LabelLeader | null => {
  if (labelGapBetween(labelRect, nodeRect) <= 10) return null
  const box = labelAnchorBox(nodeRect)
  let x1: number
  let y1: number
  let x2: number
  let y2: number
  if (labelRect.x > box.right) {
    x1 = labelRect.x
    y1 = labelRect.y + labelRect.h / 2
    x2 = box.right
    y2 = box.cy
  } else if (labelRect.x + labelRect.w < box.left) {
    x1 = labelRect.x + labelRect.w
    y1 = labelRect.y + labelRect.h / 2
    x2 = box.left
    y2 = box.cy
  } else if (labelRect.y > box.bottom) {
    x1 = labelRect.x + labelRect.w / 2
    y1 = labelRect.y
    x2 = box.cx
    y2 = box.bottom
  } else {
    x1 = labelRect.x + labelRect.w / 2
    y1 = labelRect.y + labelRect.h
    x2 = box.cx
    y2 = box.top
  }
  const dx = x2 - x1
  const dy = y2 - y1
  const dist = Math.hypot(dx, dy) || 1
  if (dist > maxLen) {
    x2 = x1 + (dx / dist) * maxLen
    y2 = y1 + (dy / dist) * maxLen
  }
  return { x1, y1, x2, y2, len: Math.min(dist, maxLen) }
}

export interface LabelRailInput {
  nodeRect: LabelRect
  width: number
  height: number
  safe: LabelRect
  nodeRects: readonly LabelRect[]
  overlays: readonly LabelRect[]
  placed: readonly LabelRect[]
}

export interface LabelRailPlacement {
  rect: LabelRect
  anchor: 'L' | 'R'
  dist: number
}

/**
 * 强制标签 rail 回落（样张 `placeOnRail`）：左右 rail 贴 safe 边（`safe.x+2` /
 * `safe.x+safe.w-w-2`），y 按 `h+8` 扫描；须 insideSafe 且不压 nodeRects / overlays / placed。
 * 返回最近候选（调用方再按 `<=260px` 决定是否落）。
 */
export const placeLabelOnRail = ({
  nodeRect,
  width,
  height,
  safe,
  nodeRects,
  overlays,
  placed
}: LabelRailInput): LabelRailPlacement | null => {
  const cx = nodeRect.x + nodeRect.w / 2
  const cy = nodeRect.y + nodeRect.h / 2
  const xLeft = safe.x + 2
  const xRight = safe.x + safe.w - width - 2
  let best: LabelRailPlacement | null = null
  for (let y = safe.y; y + height <= safe.y + safe.h; y += height + 8) {
    for (const [x, anchor] of [
      [xLeft, 'L'],
      [xRight, 'R']
    ] as const) {
      const rect: LabelRect = { x, y, w: width, h: height }
      if (rect.x < safe.x || rect.x + rect.w > safe.x + safe.w) continue
      if (nodeRects.some((obstacle) => labelRectOverlap(rect, obstacle, 4))) continue
      if (overlays.some((obstacle) => labelRectOverlap(rect, obstacle, 0))) continue
      if (placed.some((obstacle) => labelRectOverlap(rect, obstacle, 3))) continue
      const dist = Math.hypot(rect.x + width / 2 - cx, rect.y + height / 2 - cy)
      if (!best || dist < best.dist) best = { rect, anchor, dist }
    }
  }
  return best
}

/**
 * 标签求解（世界坐标；UI 标签层再按屏幕空间复核）。
 * 候选位相对节点「接地底心」：下 / 上 / 右 / 左 / 下二行 / 上二行。
 */
export const solveLabelPlacement = (
  point: ClusterIsoRawPoint,
  isRoot: boolean,
  obstacles: ClusterIsoBox[],
  placed: ClusterIsoPoint[],
  ownObstacle?: ClusterIsoBox
): ClusterIsoLabelPlacement => {
  if (isRoot) {
    return { labelX: point.x, labelY: point.y - 1.5 * point.worldL, labelWidth: 0 }
  }
  const labelWidth = point.depth <= 1 ? DEFAULT_ISO_LEFT_LABEL_WIDTH : DEFAULT_ISO_LABEL_WIDTH
  const L = point.worldL
  const candidates = [
    { dx: -labelWidth / 2, dy: 0.5 * L + 6 },
    { dx: -labelWidth / 2, dy: -1.5 * L - ISO_LABEL_HEIGHT - 6 },
    { dx: 0.9 * L + 8, dy: -1.1 * L },
    { dx: -(0.9 * L + 8) - labelWidth, dy: -1.1 * L },
    { dx: -labelWidth / 2, dy: 0.5 * L + ISO_LABEL_HEIGHT + 10 },
    { dx: -labelWidth / 2, dy: -1.5 * L - 2 * ISO_LABEL_HEIGHT - 10 }
  ]

  const collides = (box: ClusterIsoBox): boolean =>
    obstacles.some((obstacle) => obstacle !== ownObstacle && overlaps(box, obstacle)) ||
    placed.some((node) => node.labelWidth > 0 && overlaps(box, { x: node.labelX, y: node.labelY, w: node.labelWidth, h: ISO_LABEL_HEIGHT }))

  let chosen: { x: number; y: number } | null = null
  for (const candidate of candidates) {
    const box: ClusterIsoBox = { x: point.x + candidate.dx, y: point.y + candidate.dy, w: labelWidth, h: ISO_LABEL_HEIGHT }
    if (!collides(box)) {
      chosen = { x: box.x, y: box.y }
      break
    }
  }
  if (!chosen) {
    // 兜底：从下方开始逐行下移（有界 24 次，不做无界循环）。
    let dy = 0.5 * L + 6
    for (let attempt = 0; attempt < 24; attempt += 1) {
      const box: ClusterIsoBox = { x: point.x - labelWidth / 2, y: point.y + dy, w: labelWidth, h: ISO_LABEL_HEIGHT }
      if (!collides(box)) {
        chosen = { x: box.x, y: box.y }
        break
      }
      dy += ISO_LABEL_HEIGHT + 4
    }
  }
  const labelX = chosen ? chosen.x : point.x - labelWidth / 2
  const labelY = chosen ? chosen.y : point.y + 0.5 * L + 6
  return { labelX, labelY, labelWidth }
}
