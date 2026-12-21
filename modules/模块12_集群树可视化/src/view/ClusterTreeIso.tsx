/**
 * f27 WP-B（视觉校准 2026-10-21）：等轴测集群树（Eukaryon 工程进展同画风）。
 *
 * 设计约束（人类 2026-10-21 裁决）：
 * - 参考 `Eukaryon_Project/progress-tree-mockup` D1：极简、克制、等轴测立方体、暗色底、细轨；
 * - 空间本身传递信息：层级 = 向右，先序 = 向下，方块状态 = 填充/轮廓/赤色；
 * - 根 = solver core（顶部大立方 + 基座环 + SOLVER 标记），不占分支中点；
 * - 380px 面板优先；深层/大 N 允许横向/纵向滚动，大 N 回退既有虚拟化行视图（显式标注）。
 *
 * 语义纪律不变：状态桶只经 `bucketOfState`；角色视觉只经 `subagentVisual`；
 * 导航/动作仍走既有 panel 回调与 WP-D actions（本文件不新造 IPC）。
 *
 * R4-0 纯结构拆分（2026-10-23）：本文件保留为薄壳（状态编排 + 分支选择）；
 * 画布/节点/标签/详情卡/归档/治理/上下栏分别迁至
 * `ClusterTreeCanvas` / `CubeNode` / `LabelLayer` / `ClusterTreeCard` /
 * `ClusterTreeArchive` / `GovernanceDock` / `ClusterTreeHud`。导出面与行为不变。
 *
 * R5 UX 修复（2026-10-24，人类 13 条）：归档 = **真 tab 场景**（同区域换内容）。
 * - `scene: 'current' | 'archive'` 由 Panel 持有（本层不持场景状态）；
 * - `archive` 态：渲染 `[data-cluster-archive-view]` 包裹的 `ClusterTreeArchiveView`，
 *   **不渲染 Canvas**（画布卸载，不是覆盖层）；底栏换成只读单行 + `返回当前`；
 * - `confirmId` 由 Panel 持有（终止确认不再悬空在本层），本层只向下透传给 Canvas。
 */
import {
  baseLForWidth,
  layoutClusterIso,
  type ClusterIsoLayout,
  type ClusterIsoPoint
} from '../domain/clusterIso'
import { r12Mark, r12MarkLatest } from '../domain/r12Marks'
import { reuseEqualIsoPoints, worldLOf } from '../domain/clusterIsoGeometry'
import { isStableTreeNodesEnabled } from '../domain/f02R10Switches'
import {
  descendantCountsOf,
  isIncrementalActive,
  isIncrementalEnabled,
  isProbeBump,
  structuralKeyOf
} from '../domain/structureState'
import {
  bucketOfState,
  type ClusterStats,
  type ClusterTreeLayout,
  type ClusterTreeNodeVM,
  type ClusterTreeVM,
  layoutClusterTree} from '../domain/clusterTree'
import type { SubtreeActivity } from '../domain/state'
import type { TurnArchiveRecord, TurnArchiveVM } from '../domain/turnArchive'
import { useCallback, useEffect, useLayoutEffect, useMemo, useRef } from 'react'
import styled from 'styled-components'

import type { ClusterTreeActions } from './types'
import { formatClock } from '../domain/time'
import { CLUSTER_ISO_MAX_NODES, ClusterEmptyState, ClusterTreeArchiveView, ClusterTreeFallbackView, type ClusterDetailMode } from './ClusterTreeArchive'
import { ClusterTreeCanvas, isR13ForceFallback, isR13NPlusEnabled } from './ClusterTreeCanvas'
import { registerClusterVm } from './ClusterTreeCardModel'
import { ClusterTreeBottomBar } from './ClusterTreeHudBottomBar'
import type { ClusterScene, ClusterTreeTurnMeta } from './ClusterTreeHudMeta'
import { CLUSTER_INSET_BOTTOM, CLUSTER_INSET_TOP } from './ClusterTreeHudMeta'
import { ClusterTreeTopBar } from './ClusterTreeHudTopBar'
import { G4_TOKENS } from './CubeNode'
import { anchorOf, ghostSlotPlacement, type IntentGhostVM, type KernelToCherryIdMap } from './intentGhosts'
import type { RootPhase } from './rootPhase'
import type { IntentGhostPlacement } from './ClusterIntentGhost'
import {
  childSessionOfIntentKey,
  composeRenderedPlacements,
  planReplacement,
  type GhostRecord,
  type ReplacementMark
} from './swapHold'
import type { UsageNodeAnnotation } from './usageView'

/** 无映射时的稳定空表（避免每次 render 新建依赖）。 */
const EMPTY_KERNEL_TO_CHERRY: ReadonlyMap<string, string> = new Map()

/** 真实时钟（gap 复算用；禁止用常量）。 */
const nowMs = (): number =>
  typeof performance !== 'undefined' && typeof performance.now === 'function' ? performance.now() : Date.now()

export interface ClusterTreeIsoProps {
  vm: ClusterTreeVM
  layout: ClusterTreeLayout
  actions?: ClusterTreeActions
  onNavigate?: (id: string) => void
  /**
   * 回合归档 VM（保留透传；R5 起由 `scene` 承载呈现，本层不直接叠加覆盖层）。
   * 只读语义由 `ClusterTreeArchiveView` 自身承载（根 `data-readonly="true"`）。
   */
  archive?: TurnArchiveVM | null
  /**
   * C4 物理剔除：在布局前从 `order/nodes/children` 移除的节点 id（rootId 永不剔除）。
   * 第二道防御（第一道 = Panel 传入 `governance.main`）；stats 同步按过滤后 VM 重算。
   */
  excludeIds?: readonly string[]
  /** 当前场景（真 tab；Panel 持有）。 */
  scene: ClusterScene
  /** 场景切换（Panel 的 setScene）。 */
  onSceneChange: (scene: ClusterScene) => void
  /** 回合归档原始记录（生产消费口；缺省 = 诚实空态）。 */
  archiveHistory?: readonly TurnArchiveRecord[]
  /** 终止确认（Panel 持有；本层只透传）。 */
  confirmId: string | null
  onRequestConfirm: (id: string | null) => void
  onCloseConfirm: () => void
  /** 治理 dock 开合（底栏 chip 驱动）。 */
  govOpen: boolean
  onToggleGov: () => void
  /** 根回合顶部信息（宿主预格式化；缺省 = 三项省略）。 */
  turn?: ClusterTreeTurnMeta
  /** 只读回放记录（`scene='archive'` 且非空 ⇒ 快照 VM 覆盖归档列表呈现）。 */
  replay?: TurnArchiveRecord | null
  /** 归档行回放入口。 */
  onReplayTurn?: (record: TurnArchiveRecord) => void
  /** R5 详情一致性：归档缩略图节点选择（id + 对应回合 VM；Panel 据此开归档详情卡）。 */
  onSelectArchiveNode?: (id: string, vm: ClusterTreeVM) => void
  /** 退出回放（回到归档列表）。 */
  onExitReplay?: () => void
  /**
   * R5-03 安全区：右侧详情列占位（px）。全屏且卡片打开 = 360，其余 = 0。
   * 只影响画布 fit/focus/标签安全区，不改布局常量（1.92 / 3.25）。
   */
  safeRight?: number
  /** R5-08 详情形态：compact = 小卡片/侧栏（短预览）；full = 全屏右侧详情列（长预览 + 完整 M2）。 */
  detailMode?: ClusterDetailMode
  /** R9：根相位（Panel 呈现字段；Iso 只透传，不写 node.state）。 */
  rootPhase?: RootPhase
  /** R9：intent ghost overlay（hidden 不挂载；无 anchor 不挂载）。 */
  intentGhosts?: readonly IntentGhostVM[]
  /** R9：pendingIntents（= 已揭示 ghost 数；不进六桶 / total）。 */
  pendingIntents?: number
  /**
   * R9：kernel session id → cherry session id（`anchorOf` 解析用）。
   * 缺省时 ghost 的 `parentNodeId` 若已是 cherry id 且命中 `iso.nodes` 仍可挂载。
   */
  kernelToCherryId?: KernelToCherryIdMap
  /**
   * R9 usage（C-3）：node id → 当前回合复用注记（**key = 真实 childSessionId**）。
   * 只由 current 场景传给 Canvas；归档场景不渲染（历史节点保持原样）。
   */
  usageByNodeId?: Readonly<Record<string, UsageNodeAnnotation>>
  /** R9 usage：当前回合复用实例总数（Panel 根 `data-r9-usage-total` 用）。 */
  usageInstanceCount?: number
  /**
   * f39 W3：子树活动查找（显式优先；缺省由 `SubtreeActivityContext` 提供）。
   * 仅当前场景下传 Canvas；归档/回放不提供终止入口。
   */
  subtreeActivityOf?: (id: string) => SubtreeActivity | undefined | null
  /**
   * r6（CP-V SUP-R9-05 / 人类裁决 B）：ghost→real 真同帧延续开关。
   * 缺省 true（生产）；false 仅用于反事实（证明「ghost 延续」判据非恒真）。
   */
  swapHoldOverride?: boolean
  /** r6：hold 上限覆盖（仅测试/标定）。 */
  swapHoldMaxMs?: number
}

/** 过滤后 VM（仅当确有节点被剔除时重建；否则原样返回，既有测试零变化）。 */
const scopeVm = (vm: ClusterTreeVM, excludeIds: readonly string[] | undefined): ClusterTreeVM => {
  if (!excludeIds || excludeIds.length === 0) return vm
  const excluded = new Set(excludeIds)
  excluded.delete(vm.rootId)
  if (!vm.order.some((id: any) => excluded.has(id))) return vm

  const order = vm.order.filter((id: string) => !excluded.has(id))
  const nodes: Record<string, ClusterTreeNodeVM> = {}
  const stats: ClusterStats = {
    total: 0,
    running: 0,
    blocked: 0,
    requested: 0,
    completed: 0,
    terminated: 0,
    unknown: 0
  }
  for (const id of order as string[]) {
    const node = vm.nodes[id]
    if (!node) continue
    const children = node.children.filter((childId: string) => !excluded.has(childId))
    // F02-R10 WP3：children 未变 ⇒ 复用输入节点（稳定引用穿透 C4 剔除层）；变了才换新对象。
    nodes[id] = children.length === node.children.length ? node : { ...node, children }
    if (id !== vm.rootId) {
      stats.total += 1
      stats[bucketOfState(node.state)] += 1
    }
  }
  return { rootId: vm.rootId, nodes, order, stats }
}

/**
 * F34-R13 N++（`__eureka_r13_nplus`）：按 structuralKey 缓存 iso / points。
 *
 * - key（structuralKey + baseL）不变 ⇒ 返回上一版 `iso` 与 `points` 引用，**不重算几何**；
 * - key 变化（拓扑/布局变化）⇒ 调 `layoutClusterIso` 并重建 points。
 * 纯函数（无模块级缓存；缓存由调用方 ref 持有），OFF 路径不调用。
 */
export interface R13IsoCache {
  key: string
  iso: ClusterIsoLayout
  points: Map<string, ClusterIsoPoint>
}

export function r13MemoIsoAndPoints(
  prev: R13IsoCache | null,
  vm: ClusterTreeVM,
  baseL: number,
  key: string
): { cache: R13IsoCache; isoReused: boolean; pointsReused: boolean } {
  if (prev && prev.key === key) return { cache: prev, isoReused: true, pointsReused: true }
  const iso = layoutClusterIso(vm, { baseL })
  const points = new Map<string, ClusterIsoPoint>(iso.nodes.map((point) => [point.id, point]))
  return { cache: { key, iso, points }, isoReused: false, pointsReused: false }
}

/**
 * 等轴测面板：小规模走空间视图；> ISO_MAX_NODES 显式回退行虚拟化（不静默丢节点）。
 */
export const ClusterTreeIso = ({
  vm,
  layout,
  actions,
  onNavigate,
  excludeIds,
  scene,
  onSceneChange,
  archiveHistory,
  confirmId,
  onRequestConfirm,
  onCloseConfirm,
  govOpen,
  onToggleGov,
  turn,
  replay = null,
  onReplayTurn,
  onSelectArchiveNode,
  onExitReplay,
  safeRight = 0,
  detailMode = 'full',
  rootPhase,
  intentGhosts,
  pendingIntents,
  kernelToCherryId,
  usageByNodeId,
  usageInstanceCount,
  subtreeActivityOf
}: ClusterTreeIsoProps) => {
  // F34-R12 只读插桩：Iso 本体 render 体起止（默认 OFF）。
  r12Mark('iso_start')
  // F34-R13 N++ 开关：默认 OFF = 逐字旧行为（layout memo 每次随 scopedVm 重算）。
  // IS-P1：门控扩展为 `nplus OR __eureka_is_incremental`。
  const nplus = isIncrementalActive(isR13NPlusEnabled())
  const scopedVm = useMemo(() => scopeVm(vm, excludeIds), [vm, excludeIds])
  // 拓扑签名（只含 root/order/parent/children/depth）：状态-only 更新时保持不变。
  const topologyKey = nplus ? structuralKeyOf(scopedVm) : ''
  // R2-3：登记节点→VM 索引（后果预览 N 需要已登记后代计数；fallback 行视图只拿到 node）。
  const isoCacheRef = useRef<R13IsoCache | null>(null)
  const iso = useMemo(() => {
    registerClusterVm(scopedVm)
    // R5 视觉还原：baseL 随视口（样张 `baseLFor`：桌面 26 / <900 22 / <600 18）。
    const width = typeof window !== 'undefined' ? window.innerWidth : 1600
    if (!nplus) {
      // IS-P1 探针：旧路径每次重算（红先证对照臂）。
      isProbeBump('isoRebuilds')
      isProbeBump('pointsRebuilds')
      return layoutClusterIso(scopedVm, { baseL: baseLForWidth(width) })
    }
    // N++：结构/状态分离——structuralKey 不变 ⇒ 复用旧 iso（不重算几何）。
    const baseL = baseLForWidth(width)
    const memoized = r13MemoIsoAndPoints(isoCacheRef.current, scopedVm, baseL, `${topologyKey}|${baseL}`)
    isoCacheRef.current = memoized.cache
    if (!memoized.isoReused) isProbeBump('isoRebuilds')
    if (!memoized.pointsReused) isProbeBump('pointsRebuilds')
    return memoized.cache.iso
  }, [nplus, scopedVm, topologyKey])
  // F02-R10 WP3：结构未变的 IsoPoint 复用旧对象（IsoNode 的 `point` prop 引用稳定）；
  // 开关 OFF ⇒ 逐字回退（不读不写、每次新对象）。N++ 下 iso 本身已按结构键稳定。
  const prevIsoPointsRef = useRef<ClusterIsoPoint[] | undefined>(undefined)
  const stableIso = useMemo(() => {
    if (nplus) {
      prevIsoPointsRef.current = undefined
      return iso
    }
    if (!isStableTreeNodesEnabled()) {
      prevIsoPointsRef.current = undefined
      return iso
    }
    const nodes = reuseEqualIsoPoints(prevIsoPointsRef.current, iso.nodes)
    prevIsoPointsRef.current = nodes
    return { ...iso, nodes }
  }, [iso, nplus])
  const points = useMemo(() => {
    if (nplus) {
      // N++：iso 引用稳定 ⇒ points 引用稳定（同一 Map；不重建）。
      const cached = isoCacheRef.current
      if (cached && cached.iso === iso) return cached.points
    }
    return new Map<string, ClusterIsoPoint>(stableIso.nodes.map((point: ClusterIsoPoint) => [point.id, point]))
  }, [iso, nplus, stableIso])
  // N++：后代计数一次 O(N) 预计算，按结构键缓存（状态-only 不重算）。
  const descendantCacheRef = useRef<{ key: string; counts: Map<string, number> } | null>(null)
  const descendantCounts = useMemo(() => {
    if (!nplus) return null
    if (descendantCacheRef.current && descendantCacheRef.current.key === topologyKey) {
      return descendantCacheRef.current.counts
    }
    const counts = descendantCountsOf(scopedVm)
    descendantCacheRef.current = { key: topologyKey, counts }
    return counts
  }, [nplus, scopedVm, topologyKey])
  // R13 fallback 路径强制（测试辅助；path-forcing，不是 n>160 数据）。
  const forceFallback = nplus && isR13ForceFallback()
  const isLarge = scopedVm.order.length > CLUSTER_ISO_MAX_NODES || forceFallback
  const mode: 'iso' | 'large' | 'empty' =
    scopedVm.order.length === 0 ? 'empty' : isLarge ? 'large' : 'iso'

  /**
   * R9 intent ghost 放置（overlay，不是 VM 节点）：
   * - 只在 current 场景挂载（archive / history 不渲染 ghost）；
   * - 父锚点 = `anchorOf`（root / kernel→cherry 映射）；解析不到 ⇒ 不挂载 DOM；
   * - 父节点标记 `turnVisibility='history'` ⇒ 不挂载（历史节点不得被 ghost 冒充）；
   * - **slot 固定**：按 `ghost.slot` 排序 + `anchor + slot` 确定性偏移；同一 ghost
   *   生命周期内 x/y 不变，新 ghost 不移动既有 ghost（无位移动画）。
   */
  const ghostPlacements = useMemo<IntentGhostPlacement[]>(() => {
    if (scene !== 'current' || !intentGhosts || intentGhosts.length === 0) return []
    const mapping = kernelToCherryId ?? EMPTY_KERNEL_TO_CHERRY
    const ordered = [...intentGhosts].sort(
      (a, b) => a.slot - b.slot || (a.intentKey < b.intentKey ? -1 : a.intentKey > b.intentKey ? 1 : 0)
    )
    const out: IntentGhostPlacement[] = []
    for (const ghost of ordered) {
      if (ghost.visibility === 'hidden') continue
      const direct = ghost.parentNodeId !== null && points.has(ghost.parentNodeId) ? ghost.parentNodeId : null
      const mapped = anchorOf(ghost, scopedVm.rootId, mapping)
      const anchor = direct ?? (mapped !== null && points.has(mapped) ? mapped : null)
      if (!anchor) continue
      const parent = scopedVm.nodes[anchor]
      if (!parent) continue
      if ((parent as { turnVisibility?: string }).turnVisibility === 'history') continue
      const point = points.get(anchor)
      if (!point) continue
      const placement = ghostSlotPlacement({ x: point.x, y: point.y - iso.depthGap }, ghost.slot)
      out.push({
        ghost,
        x: placement.x,
        y: placement.y,
        baseL: worldLOf(parent.depth + 1, iso.baseL)
      })
    }
    return out
  }, [intentGhosts, iso, kernelToCherryId, points, scene, scopedVm])

  // ── r8（CP-V SUP-R9-05 / 人类裁决 A）：同帧收口（空窗=0 + 同现=0）──
  // - real 已在 VM：同一 commit 撤下 ghost（含 ghost 仍在 `intentGhosts` 的竞态）⇒ 同现=0；
  // - ghost 已离开状态机、real 未到：按上一 commit 快照 carry（有界 1s）⇒ 空窗=0；
  // - 替换标记的 `gapFrames` / `gapMs` 由 frame / `performance.now()` 差复算，不是常量。
  const realNodeIds = useMemo(() => new Set<string>(scopedVm.order), [scopedVm])
  const replacementFrameRef = useRef(0)
  const replacementFrame = replacementFrameRef.current
  const frameNowRef = useRef<{ frame: number; now: number }>({ frame: -1, now: 0 })
  if (frameNowRef.current.frame !== replacementFrame) {
    frameNowRef.current = { frame: replacementFrame, now: nowMs() }
  }
  const commitNow = frameNowRef.current.now
  const prevRenderedRef = useRef<ReadonlyMap<string, GhostRecord>>(new Map())
  const prevRealNodeIdsRef = useRef<ReadonlySet<string>>(new Set())
  const markedChildrenRef = useRef<ReadonlySet<string>>(new Set())
  const resolveSwapChild = useCallback(
    (intentKey: string): string | null => childSessionOfIntentKey(intentKey, kernelToCherryId),
    [kernelToCherryId]
  )
  const replacementPlan = planReplacement({
    prevRendered: prevRenderedRef.current,
    nextGhosts: intentGhosts ?? [],
    resolveChild: resolveSwapChild,
    realNodeIds,
    prevRealNodeIds: prevRealNodeIdsRef.current,
    frame: replacementFrame,
    nowMs: commitNow,
    markedChildren: markedChildrenRef.current,
    // archive 场景不 carry（防切换场景时复活已消失的 ghost）。
    carryEnabled: scene === 'current'
  })
  useLayoutEffect(() => {
    r12MarkLatest('iso_layout')
    // 每次 commit 帧序 +1：同一 commit 的多次 render 共享 frame / now，抖动度量稳定。
    replacementFrameRef.current += 1
  })
  // 状态机可见 ghost + 快照 carry，统一按 suppressed 过滤（real 出现的同一 commit 不渲染 ghost）。
  const renderedGhosts = useMemo<IntentGhostPlacement[]>(
    () => composeRenderedPlacements(ghostPlacements, replacementPlan),
    [ghostPlacements, replacementPlan]
  )
  useEffect(() => {
    // 提交后固化「本 commit 实际渲染」的 ghost（frame / now 供下一 commit 复算 gap）。
    const nextRendered = new Map<string, GhostRecord>()
    for (const placement of renderedGhosts) {
      nextRendered.set(placement.ghost.intentKey, {
        ghost: placement.ghost,
        x: placement.x,
        y: placement.y,
        baseL: placement.baseL,
        frame: replacementFrame,
        nowMs: commitNow
      })
    }
    prevRenderedRef.current = nextRendered
    prevRealNodeIdsRef.current = realNodeIds
    markedChildrenRef.current = replacementPlan.nextMarkedChildren
  })
  const swapsByNodeId = useMemo<Readonly<Record<string, ReplacementMark>>>(() => {
    const out: Record<string, ReplacementMark> = {}
    for (const mark of replacementPlan.marks) out[mark.childSessionId] = mark
    return out
  }, [replacementPlan.marks])

  // ===== 回放（只读）：用历史快照 VM 重算布局，复用同一 Canvas（动作全禁用） =====
  const replayScopedVm = useMemo(
    () => (replay ? scopeVm(replay.snapshot, excludeIds) : null),
    [replay, excludeIds]
  )
  const replayIso = useMemo(() => {
    if (!replayScopedVm) return null
    const width = typeof window !== 'undefined' ? window.innerWidth : 1600
    return layoutClusterIso(replayScopedVm, { baseL: baseLForWidth(width) })
  }, [replayScopedVm])
  const replayPoints = useMemo(
    () => new Map<string, ClusterIsoPoint>((replayIso?.nodes ?? []).map((point: any) => [point.id, point])),
    [replayIso]
  )
  const replayLayout = useMemo(
    () => (replayScopedVm ? layoutClusterTree(replayScopedVm) : null),
    [replayScopedVm]
  )
  const replayMode: 'iso' | 'large' | 'empty' = !replayScopedVm
    ? 'empty'
    : replayScopedVm.order.length === 0
      ? 'empty'
      : replayScopedVm.order.length > CLUSTER_ISO_MAX_NODES
        ? 'large'
        : 'iso'

  const handleActivate = useCallback(
    (node: ClusterTreeNodeVM) => {
      if (!onNavigate) return
      onNavigate(node.id)
    },
    [onNavigate]
  )

  /** 归档场景：同区域换内容（Canvas 不渲染）。 */
  const archiveBlock =
    scene === 'archive' ? (
      <ArchiveRegion data-cluster-archive-view="true" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeIso.tsx:199:7:ArchiveRegion" >
        <ClusterTreeArchiveView
          vm={scopedVm}
          history={archiveHistory ?? []}
          scope="panel"
          sceneReadonly={false}
          onReplayTurn={onReplayTurn}
          onSelectNode={onSelectArchiveNode}
          detailMode={detailMode}
          usageByNodeId={usageByNodeId}
         data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeIso.tsx:200:9:ClusterTreeArchiveView" />
      </ArchiveRegion>
    ) : null

  const topBar = (
    <ClusterTreeTopBar
      vm={scopedVm}
      mode={mode}
      scene={scene}
      onSceneChange={onSceneChange}
      excludeIds={excludeIds}
      turn={turn}
     data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeIso.tsx:213:5:ClusterTreeTopBar" />
  )
  const bottomBar = (
    <ClusterTreeBottomBar
      vm={scopedVm}
      mode={mode}
      scene={scene}
      onSceneChange={onSceneChange}
      excludeIds={excludeIds}
      govCount={excludeIds?.length ?? 0}
      govOpen={govOpen}
      onToggleGov={onToggleGov}
     data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeIso.tsx:223:5:ClusterTreeBottomBar" />
  )

  // 回放：同一 stage、同一面板；归档 tab 保持高亮，Canvas 只读（无动作/无卡片/无导航）。
  if (scene === 'archive' && replay && replayScopedVm && replayIso && replayLayout) {
    return (
      <PanelRoot
        data-cluster-replay="true"
        data-replay="true"
        data-cluster-scene="archive"
        data-cluster-replay-mode={replayMode}
        data-cluster-replay-nodes={replayScopedVm.order.length}
        data-cluster-replay-origin={replay.originInputId ?? ''}
        data-stage-inset-top={CLUSTER_INSET_TOP}
        data-stage-inset-bottom={CLUSTER_INSET_BOTTOM}
        data-stage-safe-right={safeRight}
        data-cluster-detail-mode={detailMode} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeIso.tsx:238:7:PanelRoot" >
        <ClusterTreeTopBar
          vm={replayScopedVm}
          mode={replayMode}
          scene="archive"
          onSceneChange={onSceneChange}
          excludeIds={excludeIds}
          turn={{ start: formatClock(replay.createdAt), duration: null, tools: null }}
         data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeIso.tsx:249:9:ClusterTreeTopBar" />
        {replayMode === 'empty' ? (
          <ClusterEmptyState  data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeIso.tsx:258:11:ClusterEmptyState"/>
        ) : replayMode === 'large' ? (
          <ClusterTreeFallbackView
            vm={replayScopedVm}
            layout={replayLayout}
            actions={undefined}
            onActivate={() => undefined}
           data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeIso.tsx:260:11:ClusterTreeFallbackView" />
        ) : (
          <ClusterTreeCanvas
            vm={replayScopedVm}
            layout={replayLayout}
            iso={replayIso}
            points={replayPoints}
            actions={undefined}
            onActivate={() => undefined}
            confirmId={null}
            onRequestConfirm={() => undefined}
            onCloseConfirm={() => undefined}
            reserveDetailColumn={false}
           data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeIso.tsx:267:11:ClusterTreeCanvas" />
        )}
        <ReplayBottomBar
          data-cluster-bottombar="true"
          data-cluster-bottom-mode="replay"
          data-cluster-inset-bottom={CLUSTER_INSET_BOTTOM} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeIso.tsx:280:9:ReplayBottomBar" >
          <ReplayBottomRow data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeIso.tsx:284:11:ReplayBottomRow">
            <span data-cluster-replay-readonly="true" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeIso.tsx:285:13:span" >回放 · 只读</span>
            <ReplaySpacer  data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeIso.tsx:286:13:ReplaySpacer"/>
            <ReplayBackButton
              type="button"
              data-cluster-replay-back="true"
              title="回到回合归档列表"
              onClick={() => onExitReplay?.()} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeIso.tsx:287:13:ReplayBackButton" >
              返回归档
            </ReplayBackButton>
          </ReplayBottomRow>
        </ReplayBottomBar>
      </PanelRoot>
    )
  }

  if (scene === 'archive') {
    return (
      <PanelRoot
        data-cluster-iso={mode}
        data-cluster-scene="archive"
        data-cluster-iso-total={scopedVm.order.length}
        data-stage-inset-top={CLUSTER_INSET_TOP}
        data-stage-inset-bottom={CLUSTER_INSET_BOTTOM}
        data-stage-safe-right={safeRight}
        data-cluster-detail-mode={detailMode} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeIso.tsx:302:7:PanelRoot" >
        {topBar}
        {archiveBlock}
        {bottomBar}
      </PanelRoot>
    )
  }

  if (scopedVm.order.length === 0) {
    return (
      <PanelRoot
        data-cluster-iso="empty"
        data-cluster-scene="current"
        data-cluster-iso-total={0}
        data-stage-inset-top={CLUSTER_INSET_TOP}
        data-stage-inset-bottom={CLUSTER_INSET_BOTTOM}
        data-stage-safe-right={safeRight}
        data-cluster-detail-mode={detailMode} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeIso.tsx:319:7:PanelRoot" >
        {topBar}
        <ClusterEmptyState  data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeIso.tsx:328:9:ClusterEmptyState"/>
        {bottomBar}
      </PanelRoot>
    )
  }

  if (isLarge) {
    // R13 path-forcing：`__eureka_r13_force_fallback`（仅 N++ 开启时生效）强制走本分支，
    // 用于覆盖 fallback 路径；它是路径强制，不是 n>160 数据，也不改变 n>160 的既有语义。
    return (
      <PanelRoot
        data-cluster-iso="fallback-large"
        data-cluster-scene="current"
        data-cluster-iso-total={scopedVm.order.length}
        data-cluster-iso-force-fallback={forceFallback ? 'true' : undefined}
        data-stage-inset-top={CLUSTER_INSET_TOP}
        data-stage-inset-bottom={CLUSTER_INSET_BOTTOM}
        data-stage-safe-right={safeRight}
        data-cluster-detail-mode={detailMode} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeIso.tsx:336:7:PanelRoot" >
        {topBar}
        <ClusterTreeFallbackView vm={scopedVm} layout={layout} actions={actions} onActivate={handleActivate}  data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeIso.tsx:345:9:ClusterTreeFallbackView" />
        {bottomBar}
      </PanelRoot>
    )
  }

  r12Mark('iso_end')
  return (
    <PanelRoot
      data-cluster-panel="true"
      data-cluster-iso="true"
      data-is-incremental={isIncrementalEnabled() ? 'on' : undefined}
      data-cluster-scene="current"
      data-cluster-iso-total={scopedVm.order.length}
      data-cluster-iso-nodes={stableIso.nodes.length}
      data-cluster-iso-width={iso.width}
      data-cluster-iso-height={iso.height}
      data-stage-inset-top={CLUSTER_INSET_TOP}
      data-stage-inset-bottom={CLUSTER_INSET_BOTTOM}
      data-stage-safe-right={safeRight}
      data-cluster-detail-mode={detailMode} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeIso.tsx:352:5:PanelRoot" >
      {topBar}
      <ClusterTreeCanvas
        vm={scopedVm}
        layout={layout}
        iso={stableIso}
        points={points}
        actions={actions}
        onActivate={handleActivate}
        excludeIds={excludeIds}
        confirmId={confirmId}
        onRequestConfirm={onRequestConfirm}
        onCloseConfirm={onCloseConfirm}
        safeRight={safeRight}
        rootPhase={rootPhase}
        intentGhosts={renderedGhosts}
        pendingIntents={pendingIntents}
        swapsByNodeId={swapsByNodeId}
        usageByNodeId={usageByNodeId}
        usageInstanceCount={usageInstanceCount}
        subtreeActivityOf={subtreeActivityOf}
        descendantCounts={descendantCounts}
        structuralKey={topologyKey}
       data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeIso.tsx:365:7:ClusterTreeCanvas" />
      {bottomBar}
    </PanelRoot>
  )
}

export default ClusterTreeIso

const PanelRoot = styled.section`
  display: flex;
  flex-direction: column;
  min-height: 0;
  height: 100%;
  /* V10.3 沙色外壳（空态 / 大 N 回退同用此壳，故同样沙色）。 */
  background: linear-gradient(180deg, ${G4_TOKENS.stage1}, ${G4_TOKENS.stage2});
  color: ${G4_TOKENS.ink};
`

/** 回放底栏（独立变体：不复用实时统计条，故无缩放/筛选/治理 chip）。 */
const ReplayBottomBar = styled.footer`
  display: flex;
  flex: 0 0 ${CLUSTER_INSET_BOTTOM}px;
  flex-direction: column;
  min-height: ${CLUSTER_INSET_BOTTOM}px;
  max-height: ${CLUSTER_INSET_BOTTOM}px;
  overflow: hidden;
  background: linear-gradient(0deg, rgba(243, 236, 223, 0.96), rgba(233, 222, 203, 0.88));
  border-top: 1px solid ${G4_TOKENS.line};
  color: ${G4_TOKENS.ink};
`

const ReplayBottomRow = styled.div`
  display: flex;
  align-items: center;
  gap: 8px;
  height: ${CLUSTER_INSET_BOTTOM}px;
  min-height: ${CLUSTER_INSET_BOTTOM}px;
  min-width: 0;
  padding: 0 12px;
  overflow: hidden;
  color: ${G4_TOKENS.muted};
  font-size: 10px;
`

const ReplaySpacer = styled.span`
  flex: 1;
  min-width: 4px;
`

const ReplayBackButton = styled.button`
  flex: none;
  border: 1px solid ${G4_TOKENS.lineStrong};
  border-radius: 7px;
  background: ${G4_TOKENS.raised};
  color: ${G4_TOKENS.ink};
  font-size: 10.5px;
  padding: 4px 10px;
  cursor: pointer;
  white-space: nowrap;

  &:hover {
    background: ${G4_TOKENS.raised2};
  }
`

/** 归档场景区：占满顶/底栏之间的 stage 区（Canvas 已卸载，不是覆盖层）。 */
const ArchiveRegion = styled.div`
  flex: 1 1 auto;
  min-height: 0;
  overflow: auto;
  margin: 0 8px;
  padding: 6px 0;
  border: 1px solid ${G4_TOKENS.line};
  border-radius: 10px;
  background: ${G4_TOKENS.stage1};
`
