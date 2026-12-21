/**
 * f27 WP-B（R4-0 纯结构拆分 2026-10-23）→ W1-β / G4 / R4-3（标签 / 动效 gating / 背景 2026-10-24）。
 *
 * 唯一视觉基线：`test_reports/f27/redesign/v10.3-frozen/index.html`（只读冻结样张）：
 * - 88-103：`.label` 裸字 + 同底色多层 halo `text-shadow`，tier A/B/C 字号 11.5/11/10.5；
 * - 1602-1645：`estWidth` / `truncate` / `tierOf` / `scoreOf` / `computeBudget`；
 * - 1698-1930：标签成员求解 + `updateLabelPositions`（与相机同一 tick 重投影）；无 opacity
 *   过渡、无 190ms 空窗、停手前不改成员。
 *
 * 结构（组契约 §二/§五）：
 * 1. **预算层（本文件 `ClusterLabelLayer`）**：文字标签走 `labelBudgetFor`（全屏目标 ≤8，
 *    cap 保留 24/18；非全屏 0 常驻）。R5 第二批 #4：全屏只强制 hover 链 / 选中链 /
 *    分支根（每个 root 子）/ 异常，**不做 pool 填充**。输出 `data-label` / `data-label-tier` /
 *    `data-follow-x|y|dx|dy|error`。
 *    标签层**不在被 scale 的 World 内**（否则字号被缩放），用同一相机状态算屏幕坐标。
 * 2. **常驻交互层（`NodeLabel`）**：动作按钮 `[data-cluster-action="terminate"]` 与仲裁徽标
 *    `[data-cluster-arbitration-badge]` 留在每节点上（不受预算裁剪；既有
 *    `ClusterTreeArbitration` / `ClusterTreeActions` / `R2TerminationAtomic` 依赖）。
 * 3. **hover 卡**：label hover 220ms 后显示 `[data-hover-card]`，字段 runtime/tools/last
 *    数据不可得时如实写 `—`（禁止编造）。
 */
import { memo, useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { r12Mark, r12MarkLatest, r12MarkLatestId } from '../domain/r12Marks'
import styled, { css, keyframes } from 'styled-components'

import { ARBITRATION_STATUS_LABELS, type ArbitrationStatus } from '../domain/arbitration'
import { bucketOfState, type ClusterTreeNodeVM, type ClusterTreeVM } from '../domain/clusterTree'
import type { ClusterIsoPoint } from '../domain/clusterIso'
import { isIncrementalActive, isProbeBump, structuralKeyOf } from '../domain/structureState'
import {
  LABEL_ANCHORS,
  LABEL_MAX_FULLSCREEN,
  LABEL_MAX_PERSISTENT,
  LABEL_RAIL_MAX_DISTANCE,
  labelAnchorBox,
  labelAnchorRect,
  labelBudgetFor,
  labelLeaderFor,
  labelRectOverlap,
  placeLabelOnRail,
  type LabelAnchor,
  type LabelLeader,
  type LabelRect
} from '../domain/labelSolver'

import { G4_TOKENS } from './CubeNode'
import { CLUSTER_STATE_LABELS } from './ClusterTreeNode'
import { ArbitrationBadge } from './GovernanceDock'
import { isNodeFactsStoreActive, isUsableNodeFact, type NodeFact, useNodeFact } from './nodeFactsStore'

export const stateLabelOf = (state: string): string => (CLUSTER_STATE_LABELS as Record<string, string>)[state] ?? state

// ============ 常驻交互层（动作 / 仲裁徽标；不受标签预算裁剪） ============

export interface NodeLabelProps {
  node: ClusterTreeNodeVM
  arbitrationStatus?: ArbitrationStatus
  arbitrationText: string | null
}

/**
 * F34-R13 N++ 开关（`__eureka_r13_nplus`）。R15.5g（2026-11-19 人类裁决 B）：**默认 ON**；
 * 显式 `false` 仍可回滚到旧行为。与 `ClusterTreeCanvas.isR13NPlusEnabled` 同纪律。
 */
export function isR13NPlusEnabled(): boolean {
  try {
    const value = (globalThis as unknown as Record<string, unknown>).__eureka_r13_nplus
    return typeof value === 'boolean' ? value : true
  } catch {
    return true
  }
}

/** 常驻 chrome 值比较器（R13）：只比较真实影响输出的字段；状态-only 无变化时 bail。 */
export function nodeLabelPropsEqual(a: NodeLabelProps, b: NodeLabelProps): boolean {
  return (
    a.node.id === b.node.id &&
    a.arbitrationStatus === b.arbitrationStatus &&
    a.arbitrationText === b.arbitrationText
  )
}

/**
 * 每节点常驻交互层：只保留仲裁徽标（文字标签已迁至预算层）。
 * `data-cluster-label` 保留（`P-DOM-LABEL` 锚点；既有测试依赖）。
 *
 * f27 R5 P0 #11 / #2.4（2026-10-24）：删除立方体上的隐形终止热区（`ActionButton`）。
 * 终止只从卡片进入（卡片入口由 L3 接入）；本层不再暴露任何破坏性操作。
 */
const NodeLabelImpl = ({ node, arbitrationStatus, arbitrationText }: NodeLabelProps) => {
  // P5 叶 G：per-id 事实订阅（node chrome 只在目标节点 fact 变化时 +1；父级不重渲染）。
  r12MarkLatestId('node_label_render', node.id)
  const storedFact = useNodeFact(node.id)
  const terminal =
    isNodeFactsStoreActive() && isUsableNodeFact(storedFact) ? storedFact : undefined
  return (
    <NodeChrome
      data-cluster-label={node.id}
      data-cluster-label-chrome="true"
      data-cluster-node-terminal={terminal ? (terminal.terminalState ?? 'cancelled') : undefined}
      data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/LabelLayer.tsx:66:5:NodeChrome" >
      {arbitrationStatus ? (
        <ArbitrationBadge
          $tone={arbitrationStatus}
          data-cluster-arbitration-badge={arbitrationStatus}
          title={`${ARBITRATION_STATUS_LABELS[arbitrationStatus]}（叠加态，不替代会话状态）`} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/LabelLayer.tsx:68:9:ArbitrationBadge" >
          {arbitrationText}
        </ArbitrationBadge>
      ) : null}
    </NodeChrome>
  )
}

const NodeLabelMemo = memo(NodeLabelImpl, nodeLabelPropsEqual)

/**
 * R13：ON = memo 值比较（未变化 chrome 不 re-render）；OFF = 逐字旧行为（每次渲染）。
 */
export const NodeLabel = (props: NodeLabelProps) =>
  isIncrementalActive(isR13NPlusEnabled()) ? <NodeLabelMemo {...props} /> : <NodeLabelImpl {...props} />

// ============ 预算层（文字标签） ============

const ANOMALY_STATES = new Set<string>(['blocked', 'failed', 'cancelled'])

const truncate = (value: string, limit: number): string => {
  const chars = Array.from(String(value ?? ''))
  return chars.length > limit ? `${chars.slice(0, Math.max(1, limit - 1)).join('')}…` : chars.join('')
}

/** 冻结 `estWidth`（`index.html:1603-1607`）。 */
const estWidth = (value: string, fontSize: number): number => {
  let width = 0
  for (const ch of String(value)) width += /[\u3000-\u9fff\uff00-\uffef]/.test(ch) ? fontSize : fontSize * 0.56
  return width
}

const round1 = (value: number): number => Math.round(value * 10) / 10

export type LabelTier = 'A' | 'B' | 'C'

export interface LabelCamera {
  k: number
  tx: number
  ty: number
}

/** 冻结 `tierOf`（`index.html:1612-1616`）：A = hover/选中/异常/分支根/浅层扇出；C = 深 running。 */
const tierOf = (node: ClusterTreeNodeVM, hoverId: string | null, selectedId: string | null, k: number): LabelTier => {
  const fanRoot = node.depth <= 2 && node.children.length >= 3
  if (node.id === hoverId || node.id === selectedId || ANOMALY_STATES.has(node.state) || node.depth === 1 || fanRoot) {
    return 'A'
  }
  if (k > 1.2 && bucketOfState(node.state) === 'running' && node.depth > 2) return 'C'
  return 'B'
}

/**
 * R13 N++ 结构面 tier（无状态输入）：placement 几何只依赖结构/相机/选中几何。
 * 与 `tierOf` 的差异仅在「不存在 node.state 分支」——异常/depth-2 running 的 A/C 由结构近似：
 * 深节点（depth>2）在 k>1.2 时仍给 C，其余 A/B 由 hover/选中/depth/扇出决定。
 * 状态对视觉的影响只走 `data-cluster-bucket`（class/bucket），不回灌 placement。
 */
export const tierOfStructural = (node: ClusterTreeNodeVM, hoverId: string | null, selectedId: string | null, k: number): LabelTier => {
  const fanRoot = node.depth <= 2 && node.children.length >= 3
  if (node.id === hoverId || node.id === selectedId || node.depth === 1 || fanRoot) {
    return 'A'
  }
  if (k > 1.2 && node.depth > 2) return 'C'
  return 'B'
}

type TierResolver = (node: ClusterTreeNodeVM, hoverId: string | null, selectedId: string | null, k: number) => LabelTier

const readViewport = (): { width: number; height: number } => {
  if (typeof window === 'undefined') return { width: 1600, height: 980 }
  return { width: window.innerWidth || 1600, height: window.innerHeight || 980 }
}

export interface ClusterLabelLayerProps {
  vm: ClusterTreeVM
  points: Map<string, ClusterIsoPoint>
  camera: LabelCamera | null
  fullscreen: boolean
  selectedId: string | null
  hoverId: string | null
  reduced: boolean
  onActivate?: (node: ClusterTreeNodeVM, point: ClusterIsoPoint) => void
  /**
   * P5 叶 G：OFF 通路保留的 facts prop（ON 由 per-id store 接管；本层不整体消费，
   * 避免 facts 进入 placement/memo 依赖）。
   */
  terminalFacts?: Readonly<Record<string, NodeFact>>
}

export interface RenderedLabel {
  /** 节点 id（placement 缓存按 id 复用；渲染期再解析当前 `vm.nodes[id]`，不持有状态对象）。 */
  id: string
  point: ClusterIsoPoint
  tier: LabelTier
  text: string
  fontSize: number
  x: number
  y: number
  dx: number
  dy: number
  width: number
  height: number
  anchor: LabelAnchor
  pinned: boolean
  leader: LabelLeader | null
}

const LABEL_HEIGHT = 14
const LABEL_SAFE_MARGIN = 8
/** 标签 hover 保持（防立方体↔标签移动时闪断）。 */
const LABEL_HOLD_MS = 140
/** hover 卡进入 / 退出短动效（R5-19：120-180ms 区间；reduced 关闭）。 */
const HOVER_CARD_ENTER_MS = 150
const HOVER_CARD_EXIT_MS = 150

/** 分支 = 根下第一层祖先的 displayName（与卡片同一 VM 推导；根/无第一层祖先 ⇒ null，不伪造）。 */
const branchNameOf = (node: ClusterTreeNodeVM, vm: ClusterTreeVM): string | null => {
  if (node.parentId === null) return null
  let current = node
  let guard = 0
  while (current.parentId !== null && current.parentId !== vm.rootId) {
    const parent = vm.nodes[current.parentId]
    if (!parent || guard > vm.order.length) return null
    current = parent
    guard += 1
  }
  return current.displayName || current.id
}
/** 标签不得压住的面板浮层（治理 dock / 节点卡 / 审阅抽屉 / 回放横幅）。 */
const LABEL_OVERLAY_SELECTORS = [
  '[data-gov-dock="true"]',
  '[data-cluster-card]',
  '[data-review-drawer]',
  '[data-replay-banner]'
]

const readOverlayRects = (origin: DOMRect | null): LabelRect[] => {
  if (!origin || typeof document === 'undefined') return []
  const out: LabelRect[] = []
  for (const selector of LABEL_OVERLAY_SELECTORS) {
    const element = document.querySelector(selector)
    if (!element) continue
    const style = getComputedStyle(element)
    if (style.display === 'none' || style.visibility === 'hidden') continue
    const rect = element.getBoundingClientRect()
    if (rect.width <= 0 || rect.height <= 0) continue
    out.push({ x: rect.left - origin.left, y: rect.top - origin.top, w: rect.width, h: rect.height })
  }
  return out
}

// ============ F34-R13 N++：placement 求解 / 缓存 / per-label memo ============

export interface SolveLabelParams {
  vm: ClusterTreeVM
  points: Map<string, ClusterIsoPoint>
  memberIds: readonly string[]
  forcedIds: readonly string[]
  hoverId: string | null
  selectedId: string | null
  camera: LabelCamera | null
  stage: { width: number; height: number }
  overlays: readonly LabelRect[]
  tierFor: TierResolver
  /** 上一轮命中的候选位（优先保留，减少标签跳位）；求解后原地刷新。 */
  prevAnchors: Map<string, string>
}

/**
 * 标签 placement 求解（从组件内联体抽出，OFF/ON 共用同一套几何）。
 * - `tierFor` 决定字号/截断（OFF = `tierOf`，含状态；ON = `tierOfStructural`，无状态）；
 * - 其余只依赖 `vm` 拓扑、`points` 几何、相机、viewport、成员/选中几何与 overlay 障碍盒。
 */
export function solveRenderedLabels({
  vm,
  points,
  memberIds,
  forcedIds,
  hoverId,
  selectedId,
  camera,
  stage,
  overlays,
  tierFor,
  prevAnchors
}: SolveLabelParams): RenderedLabel[] {
  const out: RenderedLabel[] = []
  const k = camera?.k ?? 1
  const tx = camera?.tx ?? 0
  const ty = camera?.ty ?? 0
  const safe: LabelRect = {
    x: LABEL_SAFE_MARGIN,
    y: LABEL_SAFE_MARGIN,
    w: Math.max(0, stage.width - LABEL_SAFE_MARGIN * 2),
    h: Math.max(0, stage.height - LABEL_SAFE_MARGIN * 2)
  }
  const insideSafe = (box: LabelRect): boolean =>
    box.x >= safe.x && box.y >= safe.y && box.x + box.w <= safe.x + safe.w && box.y + box.h <= safe.y + safe.h

  // 全部节点的屏幕包围盒（标签不得压住任何立方体；样张 `nodeScreen` 口径）。
  const nodeBoxes = new Map<string, LabelRect>()
  for (const id of vm.order) {
    const point = points.get(id)
    if (!point) continue
    const half = 0.866 * point.worldL * k
    const anchorX = point.x * k + tx
    const anchorY = point.y * k + ty
    nodeBoxes.set(id, {
      x: anchorX - half,
      y: anchorY - 1.5 * point.worldL * k,
      w: half * 2,
      h: 2 * point.worldL * k
    })
  }
  const nodeRects = Array.from(nodeBoxes.values())
  const occupied: LabelRect[] = []
  const previous = prevAnchors

  for (const id of memberIds) {
    const node = vm.nodes[id]
    const point = points.get(id)
    // 根节点无标签（冻结 `solveLabelPlacement`：root labelWidth=0）。
    if (!node || !point || point.labelWidth <= 0) continue
    const nodeBox = nodeBoxes.get(id)
    if (!nodeBox) continue
    const tier = tierFor(node, hoverId, selectedId, k)
    const baseFontSize = tier === 'A' ? 11.5 : tier === 'C' ? 10.5 : 11
    let fontSize = baseFontSize
    let text = truncate(node.displayName || node.id, tier === 'A' ? 14 : tier === 'C' ? 6 : 10)
    const height = LABEL_HEIGHT
    const anchorBox = labelAnchorBox(nodeBox)
    const prev = previous.get(id)
    const anchors: LabelAnchor[] = []
    if (prev && (LABEL_ANCHORS as readonly string[]).includes(prev)) anchors.push(prev as LabelAnchor)
    for (const anchor of LABEL_ANCHORS) if (!anchors.includes(anchor)) anchors.push(anchor)

    const attempt = (value: string, size: number): { rect: LabelRect; anchor: LabelAnchor } | null => {
      const width = Math.min(190, Math.ceil(estWidth(value, size)) + 8)
      for (const anchor of anchors) {
        const raw = labelAnchorRect(anchorBox, anchor, width, height)
        const rect: LabelRect = { x: Math.round(raw.x), y: Math.round(raw.y), w: width, h: height }
        if (!insideSafe(rect)) continue
        if (nodeRects.some((obstacle) => labelRectOverlap(rect, obstacle, 4))) continue
        if (overlays.some((obstacle) => labelRectOverlap(rect, obstacle, 0))) continue
        if (occupied.some((obstacle) => labelRectOverlap(rect, obstacle, 3))) continue
        return { rect, anchor }
      }
      return null
    }

    const forced = forcedIds.includes(id)
    let hit = attempt(text, fontSize)
    if (!hit && forced) {
      // 强制标签先换短名再试一轮，仍失败才走 rail。
      const shortText = truncate(node.displayName || node.id, 6)
      const short = attempt(shortText, 10.5)
      if (short) {
        hit = short
        text = shortText
        fontSize = 10.5
      }
    }
    let pinned = false
    if (!hit && forced) {
      const width = Math.min(190, Math.ceil(estWidth(text, fontSize)) + 8)
      const rail = placeLabelOnRail({
        nodeRect: nodeBox,
        width,
        height,
        safe,
        nodeRects,
        overlays,
        placed: occupied
      })
      if (rail && rail.dist <= LABEL_RAIL_MAX_DISTANCE) {
        hit = { rect: rail.rect, anchor: rail.anchor }
        pinned = true
      }
    }
    if (!hit) continue

    const anchorX = point.x * k + tx
    const anchorY = point.y * k + ty
    const leader = labelLeaderFor(nodeBox, hit.rect, pinned ? LABEL_RAIL_MAX_DISTANCE : 22)
    occupied.push(hit.rect)
    out.push({
      id,
      point,
      tier,
      text,
      fontSize,
      x: hit.rect.x,
      y: hit.rect.y,
      dx: hit.rect.x - anchorX,
      dy: hit.rect.y - anchorY,
      width: hit.rect.w,
      height,
      anchor: hit.anchor,
      pinned,
      leader: leader ? { ...leader, len: round1(leader.len) } : null
    })
  }
  prevAnchors.clear()
  for (const label of out) prevAnchors.set(label.id, label.anchor)
  return out
}

/** placement 缓存键输入（**显式不含 node.state**）。 */
export interface R13LabelSolveKeyInput {
  vm: ClusterTreeVM
  points: ReadonlyMap<string, ClusterIsoPoint>
  camera: LabelCamera | null
  stage: { width: number; height: number }
  memberIds: readonly string[]
  forcedIds: readonly string[]
  hoverId: string | null
  selectedId: string | null
  overlays: readonly LabelRect[]
}

const pointSignatureOf = (
  points: ReadonlyMap<string, ClusterIsoPoint>,
  ids: readonly string[]
): string => {
  const parts: string[] = []
  for (const id of ids) {
    const p = points.get(id)
    if (!p) {
      parts.push(`${id}:∅`)
      continue
    }
    parts.push(`${id}:${p.x.toFixed(2)},${p.y.toFixed(2)},${p.worldL.toFixed(2)},${p.labelWidth}`)
  }
  return parts.join(';')
}

/**
 * placement 键：`structuralKeyOf(vm)` + 相机 + viewport + 成员/选中几何 + 名称 + points 几何 + overlay。
 * 状态-only（仅 node.state 变化）不改变任何分量 ⇒ 命中缓存，不重跑全量求解。
 */
export function r13LabelSolveKey(input: R13LabelSolveKeyInput): string {
  const cam = input.camera
  const camKey = cam ? `${cam.k}|${cam.tx}|${cam.ty}` : '∅'
  const names = input.memberIds.map((id) => `${id}:${input.vm.nodes[id]?.displayName ?? ''}`).join(',')
  const overlays = input.overlays.map((r) => `${r.x},${r.y},${r.w},${r.h}`).join(';')
  return [
    structuralKeyOf(input.vm),
    camKey,
    `${input.stage.width}x${input.stage.height}`,
    input.memberIds.join(','),
    input.forcedIds.join(','),
    input.hoverId ?? '',
    input.selectedId ?? '',
    names,
    pointSignatureOf(input.points, input.memberIds),
    overlays
  ].join('#')
}

export interface R13LabelSolveCache {
  key: string | null
  placements: RenderedLabel[]
}

/**
 * placement 记忆化（R13 叶 C）：键不变 ⇒ 返回同一 `placements` 数组引用（不重排）。
 * 结构/相机/viewport/选中变化 ⇒ 重解；状态-only 不触发重解。
 */
export function r13MemoLabelSolve(
  cache: R13LabelSolveCache | null,
  params: SolveLabelParams
): { placements: RenderedLabel[]; reused: boolean; key: string; cache: R13LabelSolveCache } {
  const key = r13LabelSolveKey({
    vm: params.vm,
    points: params.points,
    camera: params.camera,
    stage: params.stage,
    memberIds: params.memberIds,
    forcedIds: params.forcedIds,
    hoverId: params.hoverId,
    selectedId: params.selectedId,
    overlays: params.overlays
  })
  if (cache && cache.key === key) {
    return { placements: cache.placements, reused: true, key, cache }
  }
  const placements = solveRenderedLabels(params)
  return { placements, reused: false, key, cache: { key, placements } }
}

/** per-label 值比较器：值同身份不同 ⇒ true（bail）；text / placement / bucket 变化 ⇒ false。 */
export interface R13LabelItemProps {
  id: string
  text: string
  tier: LabelTier
  fontSize: number
  bucket: string
  x: number
  y: number
  dx: number
  dy: number
  width: number
  height: number
  anchor: LabelAnchor
  pinned: boolean
  leader: LabelLeader | null
  forced: boolean
  hidden: boolean
  selected: boolean
  hovered: boolean
  onEnter: (id: string) => void
  onLeave: () => void
  onActivate: (id: string) => void
}

const leadersEqual = (a: LabelLeader | null, b: LabelLeader | null): boolean => {
  if (!a || !b) return a === b
  return a.x1 === b.x1 && a.y1 === b.y1 && a.x2 === b.x2 && a.y2 === b.y2 && a.len === b.len
}

export function r13LabelItemPropsEqual(a: R13LabelItemProps, b: R13LabelItemProps): boolean {
  if (a === b) return true
  if (a.id !== b.id || a.text !== b.text || a.tier !== b.tier || a.fontSize !== b.fontSize) return false
  if (a.bucket !== b.bucket) return false
  if (
    a.x !== b.x ||
    a.y !== b.y ||
    a.dx !== b.dx ||
    a.dy !== b.dy ||
    a.width !== b.width ||
    a.height !== b.height
  ) {
    return false
  }
  if (a.anchor !== b.anchor || a.pinned !== b.pinned) return false
  if (a.forced !== b.forced || a.hidden !== b.hidden || a.selected !== b.selected || a.hovered !== b.hovered) return false
  return leadersEqual(a.leader, b.leader)
}

const LabelItem = memo(function LabelItem(props: R13LabelItemProps) {
  // IS-P1 探针：per-label 渲染体计数（R9/label 层观测面）。
  isProbeBump('labelItemRenders')
  const { id, text, tier, fontSize, bucket, x, y, dx, dy, pinned, hidden, forced, onEnter, onLeave, onActivate } = props
  // P5 叶 G：per-id 事实订阅 —— facts 更新只重渲染目标 label（placement 不重解）。
  const storedFact = useNodeFact(id)
  const terminal = isNodeFactsStoreActive() && isUsableNodeFact(storedFact) ? storedFact : undefined
  const effectiveBucket = terminal ? bucketOfState(terminal.terminalState ?? 'cancelled') : bucket
  return (
    <Label
      data-label={id}
      data-label-tier={tier}
      data-label-forced={forced ? '1' : undefined}
      data-label-pinned={pinned ? '1' : undefined}
      data-label-hover-hidden={hidden ? '1' : undefined}
      data-cluster-bucket={effectiveBucket}
      data-cluster-node-terminal={terminal ? (terminal.terminalState ?? 'cancelled') : undefined}
      data-follow-x={String(Math.round(x))}
      data-follow-y={String(Math.round(y))}
      data-follow-dx={String(Math.round(dx))}
      data-follow-dy={String(Math.round(dy))}
      data-follow-error="0"
      $fontSize={fontSize}
      $tier={tier}
      $hidden={hidden}
      style={{ transform: `translate3d(${Math.round(x)}px, ${Math.round(y)}px, 0)` }}
      onMouseEnter={() => onEnter(id)}
      onMouseLeave={onLeave}
      onClick={(event) => {
        event.stopPropagation()
        onActivate(id)
      }}
    >
      {text}
    </Label>
  )
}, r13LabelItemPropsEqual)

interface R13LeaderItemProps {
  id: string
  pinned: boolean
  leader: LabelLeader
}

const leaderItemEqual = (a: R13LeaderItemProps, b: R13LeaderItemProps): boolean =>
  a.id === b.id && a.pinned === b.pinned && leadersEqual(a.leader, b.leader)

const LeaderItem = memo(function LeaderItem({ id, pinned, leader }: R13LeaderItemProps) {
  return (
    <g data-label-leader={id} data-leader-len={leader.len}>
      <line
        x1={round1(leader.x1)}
        y1={round1(leader.y1)}
        x2={round1(leader.x2)}
        y2={round1(leader.y2)}
        data-leader-pinned={pinned ? '1' : undefined}
        strokeDasharray={pinned ? '2 4' : undefined}
      />
      <circle cx={round1(leader.x2)} cy={round1(leader.y2)} r={1.5} />
    </g>
  )
}, leaderItemEqual)

/**
 * 跟手误差字符串（纯函数；口径与旧实现逐字一致）：
 * `error = max(|actualX-expectedX|, |actualY-expectedY|)`，`Math.round(error*100)/100` 的字符串形态。
 * 非有限输入（NaN/Infinity）沿用旧行为（`String(NaN)` / `String(Infinity)`），不静默改写值。
 */
export const followErrorOf = (expectedX: number, expectedY: number, actualX: number, actualY: number): string => {
  const error = Math.max(Math.abs(actualX - expectedX), Math.abs(actualY - expectedY))
  return String(Math.round(error * 100) / 100)
}

/**
 * 批量跟手度量（「读 → 写」两段式，消除逐元素读写交错造成的强制回流）：
 * 1. **只读段**：`overlay` rect 一次 + 全部 `[data-label]` 的 rect / 期望值（N 次读），全在写之前；
 * 2. **只写段**：统一写 `data-follow-error`，值未变化时跳过（不制造无谓 DOM mutation）。
 * 语义与旧实现一致：覆盖全部 `[data-label]`，`expected` 取 `data-follow-x|y`（缺省 0），origin 仍为 overlay rect。
 * 返回本次参与度量的元素数（供探针 / 测试核对读次数 = 1 + N）。
 */
export const measureLabelFollowError = (overlay: HTMLElement | null): number => {
  if (!overlay) return 0
  const origin = overlay.getBoundingClientRect()
  const elements = Array.from(overlay.querySelectorAll<HTMLElement>('[data-label]'))
  const samples = elements.map((element) => {
    const rect = element.getBoundingClientRect()
    return {
      element,
      actualX: rect.left - origin.left,
      actualY: rect.top - origin.top,
      expectedX: Number(element.dataset.followX ?? 0),
      expectedY: Number(element.dataset.followY ?? 0)
    }
  })
  for (const { element, actualX, actualY, expectedX, expectedY } of samples) {
    const next = followErrorOf(expectedX, expectedY, actualX, actualY)
    if (element.dataset.followError !== next) element.dataset.followError = next
  }
  return samples.length
}

/**
 * 标签预算层：成员选择 + 屏幕坐标投影 + hover 卡。
 * 与相机同 tick：`x = point.x*k+tx+dx` 在 render 期算好，同一 commit 写 `transform`。
 */
export const ClusterLabelLayer = ({
  vm,
  points,
  camera,
  fullscreen,
  selectedId,
  hoverId,
  reduced,
  onActivate
}: ClusterLabelLayerProps) => {
  // F34-R12 只读插桩
  r12Mark('label_start')
  const overlayRef = useRef<HTMLDivElement>(null)
  const hoverTimer = useRef<ReturnType<typeof setTimeout> | null>(null)
  const holdTimer = useRef<ReturnType<typeof setTimeout> | null>(null)
  const cardExitTimer = useRef<ReturnType<typeof setTimeout> | null>(null)
  // 上一轮命中的候选位（优先保留，减少标签跳位）。
  const prevAnchors = useRef<Map<string, string>>(new Map())
  const [viewport, setViewport] = useState(readViewport)
  // 画布实际尺寸（标签屏幕空间求解的边界；window 尺寸只用于预算）。
  const [stage, setStage] = useState(readViewport)
  const [cardId, setCardId] = useState<string | null>(null)
  // 退出过场：cardId 仍在，标记渐隐；延迟卸载避免瞬断（R5-19）。
  const [cardLeaving, setCardLeaving] = useState(false)
  // label 自身 hover 保持（指针从立方体移到标签时不丢成员）；优先级高于节点 hover。
  const [holdId, setHoldId] = useState<string | null>(null)

  useEffect(() => {
    const onResize = (): void => setViewport(readViewport())
    window.addEventListener('resize', onResize)
    return () => window.removeEventListener('resize', onResize)
  }, [])

  useEffect(() => {
    const element = overlayRef.current
    if (!element) return
    const measure = (): void => {
      const width = element.clientWidth
      const height = element.clientHeight
      if (width > 0 && height > 0) setStage((prev) => (prev.width === width && prev.height === height ? prev : { width, height }))
    }
    measure()
    if (typeof ResizeObserver === 'undefined') return
    const observer = new ResizeObserver(measure)
    observer.observe(element)
    return () => observer.disconnect()
  }, [])

  const clearHoverTimer = useCallback((): void => {
    if (hoverTimer.current !== null) {
      clearTimeout(hoverTimer.current)
      hoverTimer.current = null
    }
  }, [])

  const clearCardExitTimer = useCallback((): void => {
    if (cardExitTimer.current !== null) {
      clearTimeout(cardExitTimer.current)
      cardExitTimer.current = null
    }
  }, [])

  // 卸载必须清 timer（无泄漏）。
  useEffect(() => clearHoverTimer, [clearHoverTimer])
  useEffect(() => clearCardExitTimer, [clearCardExitTimer])

  const k = camera?.k ?? 1
  // R5-18：卡片打开（selected）时不再显示 hover 卡，避免出现“悬停卡 + 详情卡”双卡重叠。
  const effectiveHoverId = selectedId ? null : (holdId ?? hoverId)
  const budget = labelBudgetFor({
    width: viewport.width,
    height: viewport.height,
    visibleCount: vm.order.length,
    k,
    fullscreen
  })

  const { memberIds, forcedIds, forcedCount, overflow } = useMemo(() => {
    const order: string[] = vm.order.filter((id: string) => Boolean(vm.nodes[id]))
    const ancestorsOf = (id: string): string[] => {
      const out: string[] = []
      let current = vm.nodes[id]?.parentId ?? null
      const guard = new Set<string>()
      while (current !== null && !guard.has(current)) {
        guard.add(current)
        out.push(current)
        current = vm.nodes[current]?.parentId ?? null
      }
      return out
    }

    const forced: string[] = []
    const add = (id: string | null | undefined): void => {
      if (!id || !vm.nodes[id] || forced.includes(id)) return
      forced.push(id)
    }
    if (effectiveHoverId) {
      add(effectiveHoverId)
      ancestorsOf(effectiveHoverId).forEach((id: string) => add(id))
    }
    if (selectedId) {
      add(selectedId)
      ancestorsOf(selectedId).forEach((id: string) => add(id))
    }

    // 异常（blocked / failed / cancelled）：排序口径沿用既有（blocked → failed → cancelled，
    // 同态浅层优先，再按 id 稳定）；不再分 shallow/deep 另立上限，统一受 8 总帽约束。
    const anomalies = order
      .filter((id) => ANOMALY_STATES.has(vm.nodes[id].state))
      .sort((a: string, b: string) => {
        const rank = (id: string): number => (vm.nodes[id].state === 'blocked' ? 0 : vm.nodes[id].state === 'failed' ? 1 : 2)
        return rank(a) - rank(b) || vm.nodes[a].depth - vm.nodes[b].depth || (a < b ? -1 : 1)
      })

    // R5 第二批 #4（2026-10-24）：全屏**只**保留 hover 链 / 选中链 / 分支根 / 异常，禁止 pool 填充。
    // 优先级 = hover 链 → 选中链 → 分支根（每个 root 子，depth===1）→ 异常；去重后硬帽 8。
    if (fullscreen) {
      order.filter((id: string) => vm.nodes[id].depth === 1).forEach((id: string) => add(id))
      anomalies.forEach(add)
      const capped = forced.slice(0, LABEL_MAX_FULLSCREEN)
      return {
        memberIds: capped,
        forcedIds: capped,
        forcedCount: capped.length,
        overflow: Math.max(0, forced.length - LABEL_MAX_FULLSCREEN)
      }
    }

    // 非全屏：0 常驻；hover / 选中聚焦链 ≤4（异常不常驻）。
    const cappedForced = forced.slice(0, LABEL_MAX_PERSISTENT)
    return {
      memberIds: cappedForced,
      forcedIds: cappedForced,
      forcedCount: cappedForced.length,
      overflow: 0
    }
  }, [vm, points, fullscreen, effectiveHoverId, selectedId, budget.target, viewport.width])

  const tx = camera?.tx ?? 0
  const ty = camera?.ty ?? 0
  const nplus = isIncrementalActive(isR13NPlusEnabled())
  const placementCache = useRef<R13LabelSolveCache | null>(null)

  // OFF：逐字旧行为（状态感知 tier；按既有 deps 每次重解）。
  const legacyRendered: RenderedLabel[] = useMemo(() => {
    if (nplus) return []
    // IS-P1 探针：旧路径每次重解（红先证对照臂）。
    isProbeBump('labelSolves')
    return solveRenderedLabels({
      vm,
      points,
      memberIds,
      forcedIds,
      hoverId: effectiveHoverId,
      selectedId,
      camera,
      stage,
      overlays: readOverlayRects(overlayRef.current?.getBoundingClientRect() ?? null),
      tierFor: tierOf,
      prevAnchors: prevAnchors.current
    })
  }, [nplus, memberIds, forcedIds, vm, points, effectiveHoverId, selectedId, k, tx, ty, stage])

  // ON：placement 记忆化（结构 + 相机 + viewport + 选中几何；状态-only 命中缓存不重解）。
  const nplusPlacement = useMemo(() => {
    if (!nplus) return null
    const memoized = r13MemoLabelSolve(placementCache.current, {
      vm,
      points,
      memberIds,
      forcedIds,
      hoverId: effectiveHoverId,
      selectedId,
      camera,
      stage,
      overlays: readOverlayRects(overlayRef.current?.getBoundingClientRect() ?? null),
      tierFor: tierOfStructural,
      prevAnchors: prevAnchors.current
    })
    // IS-P1 探针：placement 重解 / 缓存命中（状态-only 应全部命中）。
    isProbeBump(memoized.reused ? 'labelSolveReuses' : 'labelSolves')
    return memoized
  }, [nplus, vm, points, memberIds, forcedIds, effectiveHoverId, selectedId, camera, stage])
  if (nplus && nplusPlacement) placementCache.current = nplusPlacement.cache

  const rendered: RenderedLabel[] = nplus && nplusPlacement ? nplusPlacement.placements : legacyRendered
  /**
   * 跟手度量触发键：ON = placement 键（状态-only 不变 ⇒ 不重复测量）；
   * OFF = 旧 `rendered` 引用（逐字旧行为）。
   */
  const followMeasureKey: unknown = nplus && nplusPlacement ? nplusPlacement.key : rendered

  // body 级预算属性（DOM-LABEL-BUDGET / COUNT）。
  // 全屏 forced 超预算时预算提升到 forced.length（样张 `solveLabels`）。
  const effectiveBudgetTarget = fullscreen ? Math.max(budget.target, forcedCount) : budget.target
  // R5-21 审计锚点：成员入选 ≠ 实际绘制（碰撞 / safe 区 / rail 距离都会跳过）。
  const skippedLabelIds = useMemo(() => {
    const renderedIds = new Set(rendered.map((label) => label.id))
    return memberIds.filter((id) => !renderedIds.has(id))
  }, [memberIds, rendered])

  useEffect(() => {
    const body = document.body
    body.dataset.labelBudget = `${effectiveBudgetTarget}/${budget.cap}`
    body.dataset.labelCount = String(rendered.length)
    body.dataset.labelForced = String(forcedCount)
    body.dataset.labelOverflow = String(overflow)
    body.dataset.labelMembers = memberIds.join(',')
    body.dataset.labelSkipped = skippedLabelIds.join(',')
    return () => {
      delete body.dataset.labelBudget
      delete body.dataset.labelCount
      delete body.dataset.labelForced
      delete body.dataset.labelOverflow
      delete body.dataset.labelMembers
      delete body.dataset.labelSkipped
    }
  }, [effectiveBudgetTarget, budget.cap, rendered.length, forcedCount, overflow, memberIds, skippedLabelIds])

  /**
   * 跟手度量（提交后帧测量，post-paint）：布局已完成后再读实际屏幕位置，与期望投影比对，
   * 写 `data-follow-error`。正常应恒为 0（≤2 为契约上限）。
   * 放在 `useEffect` + 双 rAF（两次帧回调 ⇒ 本帧已绘制）是为了让首次 `getBoundingClientRect()`
   * 的强制布局不再发生在 commit 内、阻塞后续 IPC / 终态事件；测量内容与值域不变。
   * 批量两段式（先读后写）见 `measureLabelFollowError`。
   */
  useEffect(() => {
    let raf1 = 0
    let raf2 = 0
    raf1 = requestAnimationFrame(() => {
      raf2 = requestAnimationFrame(() => {
        r12MarkLatest('label_layout')
        measureLabelFollowError(overlayRef.current)
      })
    })
    return () => {
      cancelAnimationFrame(raf1)
      if (raf2) cancelAnimationFrame(raf2)
    }
  }, [followMeasureKey, camera, viewport])

  // cardId 镜像（退出判定用；避免把 setState 放进 setter）。
  const cardIdRef = useRef<string | null>(null)
  useEffect(() => {
    cardIdRef.current = cardId
  }, [cardId])

  const openHoverCard = useCallback(
    (id: string): void => {
      clearHoverTimer()
      clearCardExitTimer()
      setCardLeaving(false)
      hoverTimer.current = setTimeout(() => {
        hoverTimer.current = null
        setCardId(id)
      }, 220)
    },
    [clearHoverTimer, clearCardExitTimer]
  )

  const closeHoverCard = useCallback((): void => {
    clearHoverTimer()
    if (cardIdRef.current === null) return
    if (reduced) {
      clearCardExitTimer()
      setCardLeaving(false)
      setCardId(null)
      return
    }
    // R5-19：先渐隐位移，延迟卸载；期间再次 hover 会被 openHoverCard 取消。
    clearCardExitTimer()
    setCardLeaving(true)
    cardExitTimer.current = setTimeout(() => {
      cardExitTimer.current = null
      setCardId(null)
      setCardLeaving(false)
    }, HOVER_CARD_EXIT_MS)
  }, [clearHoverTimer, clearCardExitTimer, reduced])

  // P0 #11：卡片由「有效 hover」驱动（节点 hover 或标签 hover 等价），不再只由标签触发。
  // 节点 hover 220ms 后出卡；标签 hover 同一路径（`holdId`）并带 140ms 退场保持防闪断。
  useEffect(() => {
    if (effectiveHoverId) {
      openHoverCard(effectiveHoverId)
    } else if (!holdId) {
      closeHoverCard()
    }
    return clearHoverTimer
  }, [effectiveHoverId, holdId, openHoverCard, closeHoverCard, clearHoverTimer])

  const clearHoldTimer = useCallback((): void => {
    if (holdTimer.current !== null) {
      clearTimeout(holdTimer.current)
      holdTimer.current = null
    }
  }, [])

  useEffect(
    () => () => {
      clearHoldTimer()
    },
    [clearHoldTimer]
  )

  // R13：稳定回调（ref 读取最新值），per-label memo 不因回调身份变化而失效。
  const latestActivation = useRef({ vm, points, onActivate })
  latestActivation.current = { vm, points, onActivate }
  const handleLabelEnter = useCallback(
    (id: string): void => {
      clearHoldTimer()
      setHoldId(id)
    },
    [clearHoldTimer]
  )
  const handleLabelLeave = useCallback((): void => {
    clearHoldTimer()
    holdTimer.current = setTimeout(() => {
      holdTimer.current = null
      setHoldId(null)
    }, LABEL_HOLD_MS)
  }, [clearHoldTimer])
  const handleLabelActivate = useCallback((id: string): void => {
    const { vm: latestVm, points: latestPoints, onActivate: latestOnActivate } = latestActivation.current
    const node = latestVm.nodes[id]
    const point = latestPoints.get(id)
    if (node && point) latestOnActivate?.(node, point)
  }, [])

  const cardNode = cardId ? vm.nodes[cardId] : undefined
  const cardLabel = cardId ? rendered.find((label) => label.id === cardId) : undefined
  const cardParent = cardNode?.parentId ? vm.nodes[cardNode.parentId] : undefined
  const cardParentName = cardNode?.parentId
    ? cardNode.parentId === vm.rootId
      ? '主会话'
      : cardParent
        ? cardParent.displayName || cardParent.id
        : null
    : null
  const cardBranchName = cardNode && cardNode.depth > 1 ? branchNameOf(cardNode, vm) : null
  // 定位回退：节点无渲染标签时，用 points[id] 的相机投影（hover 立方体仍出卡）。
  const cardAnchor = (() => {
    if (!cardId) return null
    if (cardLabel) return { x: cardLabel.x, y: cardLabel.y + 18 }
    const point = points.get(cardId)
    if (!point) return null
    return { x: point.x * k + tx, y: point.y * k + ty + 18 }
  })()

  r12MarkLatest('label_end')
  return (
    <Overlay ref={overlayRef} data-label-layer="true" data-label-reduced={reduced ? '1' : '0'} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/LabelLayer.tsx:584:5:Overlay" >
      <LeaderSvg aria-hidden="true" data-label-leaders="true" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/LabelLayer.tsx:585:7:LeaderSvg" >
        {nplus
          ? rendered.map((label) =>
              label.leader ? (
                <LeaderItem key={`leader-${label.id}`} id={label.id} pinned={label.pinned} leader={label.leader} />
              ) : null
            )
          : rendered.map((label) =>
              label.leader ? (
                <g key={`leader-${label.id}`} data-label-leader={label.id} data-leader-len={label.leader.len} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/LabelLayer.tsx:588:13:g" >
                  <line
                    x1={round1(label.leader.x1)}
                    y1={round1(label.leader.y1)}
                    x2={round1(label.leader.x2)}
                    y2={round1(label.leader.y2)}
                    data-leader-pinned={label.pinned ? '1' : undefined}
                    strokeDasharray={label.pinned ? '2 4' : undefined}
                   data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/LabelLayer.tsx:589:15:line" />
                  <circle cx={round1(label.leader.x2)} cy={round1(label.leader.y2)} r={1.5}  data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/LabelLayer.tsx:597:15:circle" />
                </g>
              ) : null
            )}
      </LeaderSvg>
      {nplus
        ? rendered.map((label) => {
            const node = vm.nodes[label.id]
            return (
              <LabelItem
                key={label.id}
                id={label.id}
                text={label.text}
                tier={label.tier}
                fontSize={label.fontSize}
                bucket={node ? bucketOfState(node.state) : 'unknown'}
                x={label.x}
                y={label.y}
                dx={label.dx}
                dy={label.dy}
                width={label.width}
                height={label.height}
                anchor={label.anchor}
                pinned={label.pinned}
                leader={label.leader}
                forced={forcedIds.includes(label.id)}
                hidden={cardId === label.id}
                selected={selectedId === label.id}
                hovered={effectiveHoverId === label.id}
                onEnter={handleLabelEnter}
                onLeave={handleLabelLeave}
                onActivate={handleLabelActivate}
              />
            )
          })
        : rendered.map((label) => {
            const node = vm.nodes[label.id]
            return (
              <Label
                key={label.id}
                data-label={label.id}
                data-label-tier={label.tier}
                data-label-forced={forcedIds.includes(label.id) ? '1' : undefined}
                data-label-pinned={label.pinned ? '1' : undefined}
                data-label-hover-hidden={cardId === label.id ? '1' : undefined}
                data-cluster-bucket={bucketOfState(node?.state ?? '')}
                data-follow-x={String(Math.round(label.x))}
                data-follow-y={String(Math.round(label.y))}
                data-follow-dx={String(Math.round(label.dx))}
                data-follow-dy={String(Math.round(label.dy))}
                data-follow-error="0"
                $fontSize={label.fontSize}
                $tier={label.tier}
                $hidden={cardId === label.id}
                style={{ transform: `translate3d(${Math.round(label.x)}px, ${Math.round(label.y)}px, 0)` }}
                onMouseEnter={() => {
                  clearHoldTimer()
                  setHoldId(label.id)
                }}
                onMouseLeave={() => {
                  clearHoldTimer()
                  holdTimer.current = setTimeout(() => {
                    holdTimer.current = null
                    setHoldId(null)
                  }, LABEL_HOLD_MS)
                }}
                onClick={(event) => {
                  event.stopPropagation()
                  if (node) onActivate?.(node, label.point)
                }} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/LabelLayer.tsx:603:9:Label" >
                {label.text}
              </Label>
            )
          })}
      {cardNode && cardAnchor ? (
        <HoverAnchor
          data-hover-card-anchor={cardNode.id}
          style={{
            transform: `translate3d(${Math.round(cardAnchor.x)}px, ${Math.round(cardAnchor.y)}px, 0)`
          }} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/LabelLayer.tsx:639:9:HoverAnchor" >
          <HoverCard
            data-hover-card={cardNode.id}
            data-hover-card-state={cardLeaving ? 'leaving' : 'visible'}
            role="tooltip"
            $reduced={reduced}
            $leaving={cardLeaving} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/LabelLayer.tsx:644:11:HoverCard" >
            <HoverTitle data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/LabelLayer.tsx:650:13:HoverTitle">{cardNode.displayName || cardNode.id}</HoverTitle>
            <HoverState data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/LabelLayer.tsx:651:13:HoverState">{stateLabelOf(cardNode.state)}</HoverState>
            {/* 只显示真实字段（P1-7 A）：名称/状态 + 上级；depth>1 才有分支；无源字段整行不出现。 */}
            {cardParentName ? (
              <HoverField data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/LabelLayer.tsx:654:15:HoverField">
                <span data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/LabelLayer.tsx:655:17:span">上级</span>
                <b data-hover-field="parent" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/LabelLayer.tsx:656:17:b" >{cardParentName}</b>
              </HoverField>
            ) : null}
            {cardBranchName ? (
              <HoverField data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/LabelLayer.tsx:660:15:HoverField">
                <span data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/LabelLayer.tsx:661:17:span">分支</span>
                <b data-hover-field="branch" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/LabelLayer.tsx:662:17:b" >{cardBranchName}</b>
              </HoverField>
            ) : null}
          </HoverCard>
        </HoverAnchor>
      ) : null}
    </Overlay>
  )
}

// ============ 样式 ============

const NodeChrome = styled.div`
  position: absolute;
  left: 10px;
  top: -30px;
  display: flex;
  align-items: center;
  gap: 3px;
  /* P0 #6：常驻 chrome 不接指针（终止热区已删除；徽标仅展示）。 */
  pointer-events: none;
`

const Overlay = styled.div`
  position: absolute;
  inset: 0;
  z-index: 5;
  pointer-events: none;
  overflow: visible;
`

const LeaderSvg = styled.svg`
  position: absolute;
  inset: 0;
  overflow: visible;
  pointer-events: none;

  line {
    stroke: ${G4_TOKENS.ink};
    stroke-opacity: 0.22;
    stroke-width: 0.6;
  }
  line[data-leader-pinned='1'] {
    stroke-opacity: 0.3;
    stroke-width: 0.7;
  }
  circle {
    fill: ${G4_TOKENS.ink};
    fill-opacity: 0.35;
  }
`

const Label = styled.div<{ $fontSize: number; $tier: LabelTier; $hidden?: boolean }>`
  position: absolute;
  left: 0;
  top: 0;
  white-space: nowrap;
  pointer-events: auto;
  cursor: pointer;
  color: ${(p) => (p.$tier === 'C' ? G4_TOKENS.muted : p.$tier === 'B' ? G4_TOKENS.inkSoft : G4_TOKENS.ink)};
  font-size: ${(p) => p.$fontSize}px;
  line-height: 1;
  letter-spacing: 0.01em;
  font-weight: ${(p) => (p.$tier === 'A' ? 600 : p.$tier === 'B' ? 500 : 450)};
  /* R5-18：hover 卡显示时隐藏被悬停节点的标签（只留一张自定义卡）。
     opacity:0 仍保留布局与命中区，避免悬停链断裂 / 标签闪烁。 */
  opacity: ${(p) => (p.$hidden ? 0 : p.$tier === 'C' ? 0.72 : 1)};
  will-change: transform;
  /* 裸字 + 同底色多层 halo（冻结 index.html:97）；无底板 / 白框。 */
  text-shadow:
    0 0 3.5px ${G4_TOKENS.halo},
    1px 0 0 ${G4_TOKENS.halo},
    -1px 0 0 ${G4_TOKENS.halo},
    0 1px 0 ${G4_TOKENS.halo},
    0 -1px 0 ${G4_TOKENS.halo},
    1px 1px 0 ${G4_TOKENS.halo},
    -1px -1px 0 ${G4_TOKENS.halo},
    1px -1px 0 ${G4_TOKENS.halo},
    -1px 1px 0 ${G4_TOKENS.halo};
  /* 禁止 opacity 过渡 / 190ms 空窗（组契约 §五）。 */
  transition: none;
`

const hoverCardIn = keyframes`
  from {
    opacity: 0;
    transform: translate3d(0, -3px, 0) scale(0.985);
  }
  to {
    opacity: 1;
    transform: translate3d(0, 0, 0) scale(1);
  }
`

/** 定位外壳（只承载 translate3d；避免与新动效 transform 相撞）。 */
const HoverAnchor = styled.div`
  position: absolute;
  left: 0;
  top: 0;
  pointer-events: none;
  will-change: transform;
`

const HoverCard = styled.div<{ $reduced: boolean; $leaving: boolean }>`
  position: relative;
  min-width: 132px;
  max-width: 210px;
  padding: 6px 8px 7px;
  border: 1px solid ${G4_TOKENS.lineStrong};
  border-radius: 7px;
  background: rgba(252, 246, 234, 0.97);
  color: ${G4_TOKENS.ink};
  box-shadow: 0 8px 20px rgba(87, 67, 39, 0.16);
  pointer-events: none;
  transform-origin: top left;
  opacity: ${(p) => (p.$leaving ? 0 : 1)};
  transform: ${(p) => (p.$leaving ? 'translate3d(0, -3px, 0) scale(0.985)' : 'translate3d(0, 0, 0) scale(1)')};
  /* R5-19：出现/消失 150ms 渐显/渐隐 + 轻微位移；reduced 关闭。 */
  animation: ${(p) =>
    p.$reduced ? 'none' : css`${hoverCardIn} ${HOVER_CARD_ENTER_MS}ms cubic-bezier(0.2, 0.7, 0.2, 1)`};
  transition: ${(p) =>
    p.$reduced ? 'none' : `opacity ${HOVER_CARD_EXIT_MS}ms ease, transform ${HOVER_CARD_EXIT_MS}ms cubic-bezier(0.2, 0.7, 0.2, 1)`};
  will-change: opacity, transform;
`

const HoverTitle = styled.div`
  overflow: hidden;
  font-size: 10.5px;
  font-weight: 650;
  text-overflow: ellipsis;
  white-space: nowrap;
`

const HoverState = styled.div`
  margin: 1px 0 4px;
  color: ${G4_TOKENS.muted};
  font-size: 8.5px;
`

const HoverField = styled.div`
  display: flex;
  justify-content: space-between;
  gap: 10px;
  color: ${G4_TOKENS.muted};
  font-size: 9px;
  line-height: 1.5;

  b {
    color: ${G4_TOKENS.ink};
    font-weight: 500;
    font-variant-numeric: tabular-nums;
  }
`
