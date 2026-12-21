/**
 * f27 WP-B（R4-0 纯结构拆分 2026-10-23）：归档 / 缩略相关视图。
 *
 * 现有实现尚无 V10.3 归档 M0/M1/M2（R4-5 落地）；本文件承载现有的
 * 「大 N 行视口回退（缩略行视图）」与空态，作为 R4-5 归档能力的落点。
 * 阈值、文案、DOM 属性与拆分前逐字保持一致（不静默丢节点）。
 */
import { useEffect, useMemo, useState } from 'react'
import styled from 'styled-components'

import {
  bucketOfState,
  type ClusterTreeLayout,
  type ClusterTreeNodeVM,
  type ClusterTreeVM
} from '../domain/clusterTree'
import {
  buildTurnArchive,
  type TurnArchiveRecord
} from '../domain/turnArchive'

import type { ClusterTreeActions } from './types'
import ClusterTreeNode from './ClusterTreeNode'
import ClusterTreeViewport from './ClusterTreeViewport'
import { G4_TOKENS } from './CubeNode'
import { projectUsageInstanceIds, type UsageInstanceIdSource } from './archiveGrouping'

export const CLUSTER_ISO_MAX_NODES = 160

export interface ClusterTreeFallbackViewProps {
  vm: ClusterTreeVM
  layout: ClusterTreeLayout
  actions?: ClusterTreeActions
  onActivate: (node: ClusterTreeNodeVM) => void
}

export const ClusterTreeFallbackView = ({ vm, layout, actions, onActivate }: ClusterTreeFallbackViewProps) => (
  <>
    <LargeBanner data-cluster-iso-omitted={vm.order.length - CLUSTER_ISO_MAX_NODES} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:38:5:LargeBanner" >
      节点 {vm.order.length} 超过空间视图上限 {CLUSTER_ISO_MAX_NODES}；已回退行窗口，显式省略 {vm.order.length - CLUSTER_ISO_MAX_NODES} 个（不静默丢节点）
    </LargeBanner>
    <ViewportWrap data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:41:5:ViewportWrap">
      <ClusterTreeViewport
        vm={vm}
        layout={layout}
        windowLimit={24}
        height={320}
        renderItem={(node, layoutNode) => (
          <ClusterTreeNode
            node={node}
            geometry={layoutNode}
            rowHeight={layout.rowHeight}
            onActivate={(n) => onActivate(n)}
            actions={actions}
            dataNodeAttribute="data-cluster-render-node"
           data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:48:11:ClusterTreeNode" />
        )}
       data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:42:7:ClusterTreeViewport" />
    </ViewportWrap>
  </>
)

export const ClusterEmptyState = () => <EmptyState data-cluster-empty="true" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:62:40:EmptyState" >无会话节点</EmptyState>

const EmptyState = styled.div`
  padding: 18px 10px;
  color: #8a857c;
  font-size: 11px;
`

const LargeBanner = styled.div`
  padding: 5px 10px;
  color: #b8862e;
  font-size: 9px;
  line-height: 1.4;
  border-bottom: 1px solid rgba(232, 228, 220, 0.08);
`

const ViewportWrap = styled.div`
  flex: 1 1 auto;
  min-height: 0;
  overflow: auto;
`

// ===== R4-5 归档 M0/M1/M2 =====

export interface ClusterTreeArchiveViewProps {
  vm: ClusterTreeVM
  rootInputId?: string | null
  history?: readonly TurnArchiveRecord[]
  replayOf?: ClusterTreeVM | null
  scope?: string
  rootInputSummary?: string
  createdAt?: string | null
  /**
   * 场景只读标记（`body[data-readonly]`）：
   * - `true`（默认）= 独立归档 / 回放场景，挂载期设置、卸载清理；
   * - `false` = 内联在可编辑主树内（Panel），**不得**污染全局可编辑态。
   */
  sceneReadonly?: boolean
  /** 回放入口（同面板 stage 只读回放；缺省 ⇒ 只渲染按钮但不动作，不伪造）。 */
  onReplayTurn?: (record: TurnArchiveRecord) => void
  /**
   * R5 详情一致性：缩略图节点选择回调。M0 传当前 vm，M1 传该回合 snapshot，M2 传 M2 vm。
   * 缺省 ⇒ 缩略图保持非交互（独立只读呈现不变）。
   */
  onSelectNode?: (id: string, vm: ClusterTreeVM) => void
  /**
   * 详情形态（R5-08）：`compact` = 侧栏/小卡片（短预览 + 单行 M0/M1）；`full` = 全屏右侧详情列
   * （长预览 + 完整 M2）。缺省 `full`（既有独立归档/回放调用零变化）。
   */
  detailMode?: ClusterDetailMode
  /**
   * R9 usage（G2-T）：node id → 当前回合复用注记。**仅用于当前回合分组投影**
   * （组键 = `instanceId`）；history 记录保持真实 `childSessionId`；缩略图反向映射回真实节点。
   */
  usageByNodeId?: Readonly<Record<string, UsageInstanceIdSource>>
}

type ArchiveThumbKind = 'M0' | 'M1' | 'M2'

/**
 * 详情形态（R5-08，F3 冻结口径）：`compact` = 上一版小卡片 / 侧栏；`full` = 全屏右侧详情列。
 * **缩略策略随形态分档**：compact 用短预览（更小 M0/M1 + 单行行密度），full 用长预览 + 完整 M2。
 * 不是同一列框缩放。
 */
export type ClusterDetailMode = 'compact' | 'full'

/**
 * 三档缩略图规格（V10.3 `renderThumb` 同源）：**viewBox 与 CSS 尺寸严格相等**（消 letterbox）。
 * 冻结样张 `index.html:2238-2300`。
 */
interface ThumbSpec {
  width: number
  height: number
  padX: number
  padY: number
  radius: number
  rootRadius: number
}

const THUMB_SPECS: Record<ArchiveThumbKind, ThumbSpec> = {
  M0: { width: 196, height: 66, padX: 10, padY: 9, radius: 2.1, rootRadius: 3.4 },
  M1: { width: 240, height: 104, padX: 10, padY: 9, radius: 1.8, rootRadius: 3.0 },
  M2: { width: 560, height: 280, padX: 18, padY: 22, radius: 2.4, rootRadius: 3.8 }
}

/**
 * compact 档短预览（R5-08）：M0/M1 等比缩小（仍是**真拓扑**，只是节点密度更紧、行更短）。
 * M2 保持完整规格——历史拓扑是唯一完整呈现面，压缩它会误导「回合里有什么」；
 * 紧凑态由容器裁切（`overflow:hidden`）自然呈现局部，全屏态完整可见（`完整 M2` 只在 full）。
 */
const THUMB_SPECS_COMPACT: Record<ArchiveThumbKind, ThumbSpec> = {
  M0: { width: 148, height: 46, padX: 8, padY: 6, radius: 1.6, rootRadius: 2.6 },
  M1: { width: 176, height: 62, padX: 8, padY: 6, radius: 1.5, rootRadius: 2.4 },
  M2: THUMB_SPECS.M2
}

const thumbSpecsOf = (detailMode: ClusterDetailMode): Record<ArchiveThumbKind, ThumbSpec> =>
  detailMode === 'compact' ? THUMB_SPECS_COMPACT : THUMB_SPECS

/** 异常态（奇点）：显示环（V10.3 `isAnomaly` 同口径 = 原始 state）。 */
const ANOMALY_STATES = new Set<string>(['blocked', 'failed', 'cancelled'])

const thumbColorOf = (vm: ClusterTreeVM, id: string): string => {
  const state = vm.nodes[id]?.state
  switch (state ? bucketOfState(state) : 'unknown') {
    case 'running':
      return G4_TOKENS.amber
    case 'blocked':
      return G4_TOKENS.amberDeep
    case 'completed':
      return G4_TOKENS.ok
    case 'terminated':
      return G4_TOKENS.rust
    case 'requested':
      return G4_TOKENS.slotDeep
    default:
      return G4_TOKENS.faint
  }
}

export interface ThumbPoint {
  id: string
  /** 视图坐标（已按档位缩放）。 */
  x: number
  y: number
  /** 相对该 id 集顶层的深度（根 = 0）。 */
  depth: number
  /** 数据集内的父节点 id（父不在集合内 ⇒ null，不画悬空边）。 */
  parentId: string | null
  isRoot: boolean
  anomaly: boolean
}

export interface ThumbLayout {
  kind: ArchiveThumbKind
  width: number
  height: number
  points: ThumbPoint[]
  edges: Array<{ parent: ThumbPoint; child: ThumbPoint }>
  /** depth-1 分支字母（A/B/C/D，最多 4 个；按 x 排序）。 */
  branchLabels: Array<{ id: string; x: number; y: number; label: string }>
}

const THUMB_BRANCH_LETTERS = ['A', 'B', 'C', 'D'] as const

/**
 * 纯布局（无副作用、不改输入；冻结快照安全）：DFS 叶序定 x slot，父 = 子均值，y = -depth，
 * z 轴不参与。**只连父子都在集合内的边**（历史 id 集可能缺祖先）。
 *
 * 样张 `layoutMini`（`index.html:2223-2237`）等价实现；差异仅在单点/空集边界做了中心化。
 */
export const layoutArchiveThumb = (
  vm: ClusterTreeVM,
  nodeIds: readonly string[],
  kind: ArchiveThumbKind,
  detailMode: ClusterDetailMode = 'full'
): ThumbLayout => {
  const spec = thumbSpecsOf(detailMode)[kind]
  const ids = nodeIds.filter((id) => !!vm.nodes[id])
  const idSet = new Set(ids)
  const childrenOf = new Map<string, string[]>()
  for (const id of ids) {
    const parentId = vm.nodes[id]?.parentId ?? null
    if (parentId === null || !idSet.has(parentId)) continue
    const bucket = childrenOf.get(parentId)
    if (bucket) bucket.push(id)
    else childrenOf.set(parentId, [id])
  }

  const roots = ids.filter((id) => {
    const parentId = vm.nodes[id]?.parentId ?? null
    return parentId === null || !idSet.has(parentId)
  })

  // DFS 叶序：叶从左到右占 slot；内部节点 x = 子均值。
  const slotOf = new Map<string, number>()
  const visited = new Set<string>()
  let nextSlot = 0
  const visit = (id: string): number => {
    visited.add(id)
    const kids = (childrenOf.get(id) ?? []).filter((child) => !visited.has(child))
    if (kids.length === 0) {
      const slot = nextSlot
      nextSlot += 1
      slotOf.set(id, slot)
      return slot
    }
    const childSlots = kids.map((child) => visit(child))
    const mean = childSlots.reduce((sum, value) => sum + value, 0) / childSlots.length
    slotOf.set(id, mean)
    return mean
  }
  for (const root of roots) visit(root)
  // 环 / 孤儿兜底：未访问者各自成根（不静默丢节点）。
  for (const id of ids) {
    if (!visited.has(id)) visit(id)
  }

  const rawX = (id: string): number => slotOf.get(id) ?? 0
  const depths = ids.map((id) => vm.nodes[id]?.depth ?? 0)
  const minDepth = depths.length > 0 ? Math.min(...depths) : 0
  const rawY = (id: string): number => (vm.nodes[id]?.depth ?? 0) - minDepth

  if (ids.length === 0) {
    return { kind, width: spec.width, height: spec.height, points: [], edges: [], branchLabels: [] }
  }

  const minX = Math.min(...ids.map(rawX))
  const maxX = Math.max(...ids.map(rawX))
  const maxY = Math.max(...ids.map(rawY))
  const spanX = Math.max(1, maxX - minX)
  const spanY = Math.max(1, maxY)

  let project: (id: string) => { x: number; y: number }
  if (maxY === 0) {
    // 单层（常见：只有一个根 / 平铺子集）：整行居中，根在顶部留白内。
    const count = Math.max(1, maxX - minX + 1)
    const step = count > 1 ? (spec.width - spec.padX * 2) / (count - 1) : 0
    project = (id) => ({
      x: count > 1 ? spec.padX + (rawX(id) - minX) * step : spec.width / 2,
      y: spec.padY + spec.rootRadius
    })
  } else {
    const scale = Math.min((spec.width - spec.padX * 2) / spanX, (spec.height - spec.padY * 2) / spanY)
    const offsetX = (spec.width - spanX * scale) / 2 - minX * scale
    const offsetY = (spec.height - spanY * scale) / 2
    project = (id) => ({ x: offsetX + rawX(id) * scale, y: offsetY + rawY(id) * scale })
  }

  const points: ThumbPoint[] = ids.map((id) => {
    const node = vm.nodes[id]
    const parentId = node?.parentId ?? null
    const hasParentInSet = parentId !== null && idSet.has(parentId)
    const { x, y } = project(id)
    return {
      id,
      x,
      y,
      depth: rawY(id),
      parentId: hasParentInSet ? parentId : null,
      isRoot: !hasParentInSet,
      anomaly: ANOMALY_STATES.has(node?.state ?? '')
    }
  })

  const pointOf = new Map(points.map((point) => [point.id, point]))
  const edges = points
    .filter((point) => point.parentId !== null)
    .map((point) => ({ parent: pointOf.get(point.parentId as string) as ThumbPoint, child: point }))

  const branchLabels = points
    .filter((point) => point.depth === 1)
    .sort((a, b) => a.x - b.x)
    .slice(0, THUMB_BRANCH_LETTERS.length)
    .map((point, index) => ({ id: point.id, x: point.x, y: point.y, label: THUMB_BRANCH_LETTERS[index] }))

  return { kind, width: spec.width, height: spec.height, points, edges, branchLabels }
}

const ArchiveThumb = ({
  kind,
  vm,
  nodeIds,
  detailMode = 'full',
  onSelectNode
}: {
  kind: ArchiveThumbKind
  vm: ClusterTreeVM
  nodeIds: readonly string[]
  detailMode?: ClusterDetailMode
  onSelectNode?: (id: string) => void
}) => {
  const layout = layoutArchiveThumb(vm, nodeIds, kind, detailMode)
  if (layout.points.length === 0) return null
  const { width, height } = layout
  const spec = thumbSpecsOf(detailMode)[kind]
  const labelFontSize =
    detailMode === 'compact'
      ? kind === 'M0'
        ? 4.6
        : 5
      : kind === 'M0'
        ? 5.5
        : kind === 'M1'
          ? 6
          : 6.5

  return (
    <ThumbSvg
      data-thumb={kind}
      data-thumb-tier={detailMode}
      $w={width}
      $h={height}
      $interactive={!!onSelectNode}
      viewBox={`0 0 ${width} ${height}`}
      preserveAspectRatio="xMidYMid meet"
      role="img"
      aria-label={`${kind} 缩略拓扑`} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:345:5:ThumbSvg" >
      <line
        data-thumb-baseline={kind}
        x1={6}
        y1={height - 4}
        x2={width - 6}
        y2={height - 4}
        stroke={G4_TOKENS.line}
        strokeWidth={1}
       data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:355:7:line" />
      {layout.edges.map((edge) => (
        <line
          key={`edge-${edge.child.id}`}
          data-thumb-edge={`${kind}-${edge.child.id}`}
          x1={edge.parent.x}
          y1={edge.parent.y}
          x2={edge.child.x}
          y2={edge.child.y}
          stroke={G4_TOKENS.lineStrong}
          strokeOpacity={0.5}
          strokeWidth={spec.radius >= 2.4 ? 1 : 0.9}
         data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:365:9:line" />
      ))}
      {layout.branchLabels.map((branch) => (
        <text
          key={`branch-${branch.id}`}
          data-thumb-branch={branch.label}
          x={branch.x + 3}
          y={branch.y - 2}
          fontSize={labelFontSize}
          fill={G4_TOKENS.muted} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:378:9:text" >
          {branch.label}
        </text>
      ))}
      {layout.points.map((point) => {
        const radius = point.isRoot ? spec.rootRadius : spec.radius
        const nodeName = vm.nodes[point.id]?.displayName || point.id
        const activate = onSelectNode ? () => onSelectNode(point.id) : undefined
        return (
          <g
            key={`node-${point.id}`}
            data-thumb-point={point.id}
            role={onSelectNode ? 'button' : undefined}
            tabIndex={onSelectNode ? 0 : undefined}
            aria-label={onSelectNode ? `查看节点 ${nodeName}` : undefined}
            style={onSelectNode ? { cursor: 'pointer' } : undefined}
            onClick={
              onSelectNode
                ? (event) => {
                    event.stopPropagation()
                    onSelectNode(point.id)
                  }
                : undefined
            }
            onKeyDown={
              onSelectNode
                ? (event) => {
                    if (event.key !== 'Enter' && event.key !== ' ' && event.key !== 'Spacebar') return
                    event.preventDefault()
                    event.stopPropagation()
                    activate?.()
                  }
                : undefined
            } data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:393:11:g" >
            {point.anomaly ? (
              <circle
                data-thumb-ring={point.id}
                cx={point.x}
                cy={point.y}
                r={radius + 1.5}
                fill="none"
                stroke={G4_TOKENS.rust}
                strokeWidth={0.8}
                strokeOpacity={0.75}
               data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:419:15:circle" />
            ) : null}
            <circle
              data-thumb-dot={point.id}
              data-thumb-depth={point.depth}
              cx={point.x}
              cy={point.y}
              r={radius}
              fill={point.anomaly ? G4_TOKENS.rust : thumbColorOf(vm, point.id)}
              fillOpacity={point.anomaly ? 0.78 : point.isRoot ? 0.9 : 0.55}
              stroke={G4_TOKENS.stageSolid}
              strokeWidth={0.35}
             data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:430:13:circle" />
          </g>
        )
      })}
    </ThumbSvg>
  )
}

/** 真实时间戳格式化（仅渲染真实值；缺省 ⇒ 调用方不渲染时间行，不造「时间未知」文本）。 */
const formatStamp = (value: string): string => value.replace('T', ' ').slice(0, 16)

export const ClusterTreeArchiveView = ({
  vm,
  rootInputId,
  history,
  replayOf,
  scope = 'archive',
  rootInputSummary,
  createdAt,
  sceneReadonly = true,
  onReplayTurn,
  onSelectNode,
  detailMode = 'full',
  usageByNodeId
}: ClusterTreeArchiveViewProps) => {
  // R9 usage：当前回合按复用实例 id 分组（投影 VM 只供归档分组；真实树 nodeId 不变）。
  const usageProjection = useMemo(
    () => projectUsageInstanceIds(vm, usageByNodeId),
    [vm, usageByNodeId]
  )
  const archive = useMemo(
    () =>
      buildTurnArchive({
        vm: usageProjection.vm,
        rootInputId,
        history,
        replayOf,
        rootInputSummary,
        createdAt
      }),
    [usageProjection, rootInputId, history, replayOf, rootInputSummary, createdAt]
  )
  const [expandedOrigin, setExpandedOrigin] = useState<string | null>(null)
  const [selectedOrigin, setSelectedOrigin] = useState<string | null>(null)

  useEffect(() => {
    // 内联（可编辑主树同屏）不设置全局只读，避免污染编辑态。
    if (!sceneReadonly) return
    const previous = document.body.dataset.readonly
    document.body.dataset.readonly = 'true'
    return () => {
      if (previous === undefined) delete document.body.dataset.readonly
      else document.body.dataset.readonly = previous
    }
  }, [sceneReadonly])

  // 组键（= 投影后的 instanceId）；M0 缩略图仍渲染**真实节点**（反向映射）。
  const currentIds = archive.currentTurn?.nodeIds ?? []
  const m0NodeIds = currentIds.map((id) => usageProjection.instanceToNodeId[id] ?? id)
  const selectedRecord =
    archive.history.find((record: any) => record.originInputId === selectedOrigin) ?? archive.history[0] ?? null
  // M2 = 回合拓扑图：只表达**历史**（或显式回放快照）；无历史且无 replay ⇒ 空态，
  // 绝不把当前回合冒充历史拓扑。
  const m2Vm: ClusterTreeVM | null = selectedRecord?.snapshot ?? replayOf ?? null
  const m2Ids = selectedRecord?.nodeIds ?? (m2Vm ? m2Vm.order : [])
  const hasM2Topology = m2Vm !== null && m2Ids.length > 0
  const compact = detailMode === 'compact'
  const m0Spec = thumbSpecsOf(detailMode).M0
  const m1Spec = thumbSpecsOf(detailMode).M1
  // R5 详情一致性：每个缩略图绑定**自己的** VM（M0=当前 / M1=回合快照 / M2=M2 VM）。
  const selectM0 = onSelectNode ? (id: string) => onSelectNode(id, vm) : undefined
  const selectM2 = onSelectNode && m2Vm ? (id: string) => onSelectNode(id, m2Vm) : undefined

  return (
    <ArchiveRoot
      data-cluster-archive={scope}
      data-detail-mode={detailMode}
      data-readonly="true"
      data-archive-current-origin={archive.currentOrigin ?? ''}
      data-archive-history-count={archive.history.length}
      data-archive-unassigned-count={archive.unassignedNodeIds.length}
     data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:506:5:ArchiveRoot" >
      <ArchiveHead data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:514:7:ArchiveHead">
        <span data-archive-title="true" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:515:9:span" >回合归档</span>
        {/* 作用域诚实标注：历史仅本次面板观测期间驻留内存（不持久化）。 */}
        <MemoryScopeChip data-archive-memory-scope="true" title="历史回合仅保留在本会话内存中（不写盘）" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:517:9:MemoryScopeChip" >
          本会话内
        </MemoryScopeChip>
      </ArchiveHead>

      <M0Card $compact={compact} data-archive-m0="true" data-origin-id={archive.currentOrigin ?? ''} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:522:7:M0Card" >
        {compact ? (
          <M0Row data-archive-m0-row="compact" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:524:11:M0Row" >
            <M0Kicker data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:525:13:M0Kicker">当前回合</M0Kicker>
            <M0Title $compact data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:526:13:M0Title" >{rootInputSummary ?? (archive.currentTurn ? '当前回合拓扑' : '当前回合原点未知')}</M0Title>
            <M0Meta data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:527:13:M0Meta">
              <span data-archive-m0-count={currentIds.length} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:528:15:span" >{currentIds.length} 节点</span>
            </M0Meta>
            <M0ThumbWrap $w={m0Spec.width} $h={m0Spec.height} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:530:13:M0ThumbWrap" >
              <ArchiveThumb kind="M0" vm={vm} nodeIds={m0NodeIds} detailMode={detailMode} onSelectNode={selectM0}  data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:531:15:ArchiveThumb" />
            </M0ThumbWrap>
          </M0Row>
        ) : (
          <>
            <M0Main data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:536:13:M0Main">
              <M0Kicker data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:537:15:M0Kicker">当前回合</M0Kicker>
              <M0Title data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:538:15:M0Title">{rootInputSummary ?? (archive.currentTurn ? '当前回合拓扑' : '当前回合原点未知')}</M0Title>
              <M0Meta data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:539:15:M0Meta">
                <span data-archive-m0-count={currentIds.length} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:540:17:span" >{currentIds.length} 节点</span>
              </M0Meta>
            </M0Main>
            <M0ThumbWrap $w={m0Spec.width} $h={m0Spec.height} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:543:13:M0ThumbWrap" >
              <ArchiveThumb kind="M0" vm={vm} nodeIds={m0NodeIds} detailMode={detailMode} onSelectNode={selectM0}  data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:544:15:ArchiveThumb" />
            </M0ThumbWrap>
          </>
        )}
      </M0Card>

      {/* 未归属：只在 count>0 时出现，只报数量（不把内部会话 id 铺给用户）。 */}
      {archive.unassignedNodeIds.length > 0 ? (
        <UnassignedBox data-archive-unassigned="true" data-count={archive.unassignedNodeIds.length} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:552:9:UnassignedBox" >
          未归属 {archive.unassignedNodeIds.length} 个节点
        </UnassignedBox>
      ) : null}

      <HistoryList data-archive-history="true" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:557:7:HistoryList" >
        {archive.history.length === 0 ? (
          <HistoryEmpty data-archive-history-empty="true" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:559:11:HistoryEmpty" >本会话内暂无历史回合（新回合开始后自动归档）</HistoryEmpty>
        ) : (
          archive.history.map((record: any) => {
            const origin = record.originInputId
            const expanded = expandedOrigin === origin
            return (
              <TurnRow
                key={String(origin)}
                $compact={compact}
                data-archive-m1="true"
                data-origin-id={origin ?? ''}
                data-expanded={expanded ? 'true' : 'false'}
               data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:565:15:TurnRow" >
                <RowHead
                  type="button"
                  data-archive-row-toggle="true"
                  aria-expanded={expanded}
                  onClick={() => setExpandedOrigin(expanded ? null : origin)}
                 data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:572:17:RowHead" >
                  {record.createdAt ? <RowTime data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:578:39:RowTime">{formatStamp(record.createdAt)}</RowTime> : null}
                  <RowTitle data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:579:19:RowTitle">{record.rootInputSummary || '（无摘要）'}</RowTitle>
                  <RowMeta data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:580:19:RowMeta">{record.nodeIds.length} 节点</RowMeta>
                  <RowChev data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:581:19:RowChev">{expanded ? '▾' : '▸'}</RowChev>
                </RowHead>
                {/* 永久可见回放入口（不是 hover / 不是展开后才出现）。 */}
                <ReplayRowButton
                  type="button"
                  data-cluster-replay-enter={origin ?? ''}
                  data-archive-replay-enter="true"
                  title="在集群树舞台中只读回放该回合"
                  onClick={() => onReplayTurn?.(record)} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:584:17:ReplayRowButton" >
                  查看该回合
                </ReplayRowButton>
                <RowThumbWrap $w={m1Spec.width} $h={m1Spec.height} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:592:17:RowThumbWrap" >
                  <ArchiveThumb
                    kind="M1"
                    vm={record.snapshot}
                    nodeIds={record.nodeIds}
                    detailMode={detailMode}
                    onSelectNode={onSelectNode ? (id: string) => onSelectNode(id, record.snapshot) : undefined}
                   data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:593:19:ArchiveThumb" />
                </RowThumbWrap>
                {expanded ? (
                  <RowBody data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:602:19:RowBody">
                    <RowSelect
                      type="button"
                      data-archive-m2-select="true"
                      onClick={() => setSelectedOrigin(record.originInputId)}
                     data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:603:21:RowSelect" >
                      回合拓扑图
                    </RowSelect>
                  </RowBody>
                ) : null}
              </TurnRow>
            )
          })
        )}
      </HistoryList>

      {/* 无真实历史 / 回放 ⇒ 不渲染 M2 面板（空壳大块会被误读为坏缩略图）。
          历史空态由上方 `[data-archive-history-empty]` 一行诚实说明承载。 */}
      {hasM2Topology ? (
        <M2Panel
          data-archive-m2="true"
          data-detail-mode={detailMode}
          data-readonly="true"
          data-origin-id={selectedRecord?.originInputId ?? archive.currentOrigin ?? ''} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:621:9:M2Panel" >
          <M2Head data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:626:11:M2Head">
            <span data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:627:13:span">回合拓扑图</span>
            <span data-archive-m2-readonly="true" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:628:13:span" >只读</span>
          </M2Head>
          <M2Canvas $compact={compact} $interactive={!!onSelectNode} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:630:11:M2Canvas" >
            <ArchiveThumb
              kind="M2"
              vm={m2Vm as ClusterTreeVM}
              nodeIds={m2Ids}
              detailMode={detailMode}
              onSelectNode={selectM2}
             data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:631:13:ArchiveThumb" />
          </M2Canvas>
        </M2Panel>
      ) : null}
    </ArchiveRoot>
  )
}

const ArchiveRoot = styled.section`
  display: flex;
  flex-direction: column;
  gap: 10px;
  min-height: 0;
  padding: 12px 14px 16px;
  overflow: auto;
  border-radius: 10px;
  background: linear-gradient(180deg, ${G4_TOKENS.stage1}, ${G4_TOKENS.stage2});
  color: ${G4_TOKENS.ink};
  scrollbar-width: thin;
`

const ArchiveHead = styled.div`
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.02em;
`

const M0Card = styled.div<{ $compact?: boolean }>`
  display: ${(p) => (p.$compact ? 'flex' : 'grid')};
  grid-template-columns: minmax(0, 1fr) 196px;
  align-items: center;
  gap: ${(p) => (p.$compact ? 8 : 14)}px;
  min-width: 0;
  padding: ${(p) => (p.$compact ? '6px 9px' : '10px 12px')};
  border: 1px solid ${G4_TOKENS.lineStrong};
  border-radius: 10px;
  background: ${G4_TOKENS.raised};
`

/** compact 的 M0 = 单行（1 行）：kicker + 标题 + 计数 + 短预览。 */
const M0Row = styled.div`
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
  width: 100%;
`

const M0Main = styled.div`
  min-width: 0;
`

const M0Kicker = styled.div`
  flex: none;
  font-size: 9px;
  font-weight: 700;
  letter-spacing: 0.12em;
  color: ${G4_TOKENS.ok};
`

const M0Title = styled.div<{ $compact?: boolean }>`
  min-width: 0;
  margin: ${(p) => (p.$compact ? '0' : '3px 0 2px')};
  overflow: ${(p) => (p.$compact ? 'hidden' : 'visible')};
  text-overflow: ${(p) => (p.$compact ? 'ellipsis' : 'clip')};
  white-space: ${(p) => (p.$compact ? 'nowrap' : 'normal')};
  font-size: ${(p) => (p.$compact ? 11.5 : 13)}px;
  font-weight: 700;
  line-height: 1.25;
`

const M0Meta = styled.div`
  display: flex;
  flex: none;
  gap: 10px;
  font-size: 10px;
  color: ${G4_TOKENS.faint};
  font-variant-numeric: tabular-nums;
`

const M0ThumbWrap = styled.div<{ $w: number; $h: number }>`
  flex: none;
  width: ${(p) => p.$w}px;
  height: ${(p) => p.$h}px;
`

/** 缩略图：CSS 尺寸 = viewBox 尺寸（$w/$h 由档位给定，禁止 100% 拉伸造成 letterbox）。 */
const ThumbSvg = styled.svg<{ $w: number; $h: number; $interactive?: boolean }>`
  display: block;
  flex: none;
  width: ${(p) => p.$w}px;
  height: ${(p) => p.$h}px;
  border-radius: 6px;
  background: ${G4_TOKENS.stageSolid};
  border: 1px solid ${G4_TOKENS.line};
  pointer-events: ${(p) => (p.$interactive ? 'auto' : 'none')};
`

const UnassignedBox = styled.div`
  padding: 5px 9px;
  border: 1px solid ${G4_TOKENS.line};
  border-radius: 8px;
  font-size: 10px;
  color: ${G4_TOKENS.muted};
  font-variant-numeric: tabular-nums;
`

const HistoryList = styled.div`
  display: flex;
  flex-direction: column;
  gap: 8px;
`

const HistoryEmpty = styled.div`
  padding: 14px;
  text-align: center;
  font-size: 11px;
  color: ${G4_TOKENS.muted};
`

const MemoryScopeChip = styled.span`
  flex: none;
  padding: 1px 6px;
  border: 1px solid ${G4_TOKENS.line};
  border-radius: 6px;
  color: ${G4_TOKENS.faint};
  font-size: 9px;
  font-weight: 400;
  letter-spacing: 0;
`

/** 回放入口：紧凑列，永久可见（标题说明只读）。 */
const ReplayRowButton = styled.button`
  flex: none;
  justify-self: end;
  padding: 3px 8px;
  border: 1px solid ${G4_TOKENS.lineStrong};
  border-radius: 6px;
  background: transparent;
  color: ${G4_TOKENS.ink};
  font-size: 9.5px;
  white-space: nowrap;
  cursor: pointer;

  &:hover {
    background: ${G4_TOKENS.raised2};
  }
`

const TurnRow = styled.div<{ $compact?: boolean }>`
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto ${(p) => (p.$compact ? 176 : 240)}px;
  gap: ${(p) => (p.$compact ? 8 : 10)}px;
  align-items: center;
  padding: ${(p) => (p.$compact ? '5px 8px' : '7px 10px')};
  border: 1px solid ${G4_TOKENS.line};
  border-radius: 9px;
  background: ${G4_TOKENS.raised};
`

const RowHead = styled.button`
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto 18px;
  align-items: center;
  gap: 10px;
  min-width: 0;
  padding: 2px 0;
  border: 0;
  background: transparent;
  color: ${G4_TOKENS.ink};
  font-size: 10.5px;
  text-align: left;
  cursor: pointer;
`

const RowTime = styled.span`
  color: ${G4_TOKENS.faint};
  font-variant-numeric: tabular-nums;
`

const RowTitle = styled.span`
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
`

const RowMeta = styled.span`
  font-size: 9.5px;
  color: ${G4_TOKENS.faint};
  font-variant-numeric: tabular-nums;
`

const RowChev = styled.span`
  color: ${G4_TOKENS.faint};
  text-align: center;
`

const RowThumbWrap = styled.div<{ $w: number; $h: number }>`
  width: ${(p) => p.$w}px;
  height: ${(p) => p.$h}px;
`

const RowBody = styled.div`
  grid-column: 1 / -1;
  display: flex;
  align-items: center;
  gap: 10px;
  padding-top: 6px;
  border-top: 1px solid ${G4_TOKENS.line};
  font-size: 10px;
  color: ${G4_TOKENS.muted};
`

const RowSelect = styled.button`
  border: 1px solid ${G4_TOKENS.lineStrong};
  border-radius: 6px;
  background: transparent;
  color: ${G4_TOKENS.ink};
  font-size: 10px;
  padding: 3px 9px;
  cursor: pointer;
`

const M2Panel = styled.div`
  display: flex;
  flex-direction: column;
  gap: 6px;
  border: 1px solid ${G4_TOKENS.lineStrong};
  border-radius: 10px;
  background: ${G4_TOKENS.raised};
  padding: 9px 11px 11px;
`

const M2Head = styled.div`
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.06em;
  color: ${G4_TOKENS.muted};
`

const M2Canvas = styled.div<{ $compact?: boolean; $interactive?: boolean }>`
  display: flex;
  justify-content: center;
  align-items: flex-start;
  width: 100%;
  max-width: 100%;
  /* compact：同尺寸容器裁切（历史拓扑不压缩）；full：完整可见（R5-08「完整 M2」）。 */
  height: ${(p) => (p.$compact ? 200 : 280)}px;
  overflow: hidden;
  pointer-events: ${(p) => (p.$interactive ? 'auto' : 'none')};
`


