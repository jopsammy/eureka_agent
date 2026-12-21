/**
 * f27 WP-B（视觉校准 2026-10-21）→ W1-β / G4 / R4-2（2026-10-24）：集群树可视面板。
 *
 * 契约（C2，topology §6.1）保持不变：
 *   `ClusterTreePanel({ vm, layout, actions, onNavigate })`
 *   `ClusterTreeViewport({ vm, layout, renderItem, windowLimit })`
 *
 * 本文件只做「选择呈现载体」：默认等轴测空间视图（Eukaryon 工程进展同画风，
 * 人类 2026-10-21 裁决）；大 N 由 `ClusterTreeIso` 显式回退行虚拟化。
 *
 * R4-2 语义（V10.3 组契约 §四，**反向锁**）：
 * - **点击节点 = 选中 + 聚焦 + 开卡，绝不导航**；`onNavigate`（宿主回调）**只由卡片跳转按钮**使用。
 * - 卡片（`NodeDetailCard`）在本层挂载：与画布相机动画并行。
 * - `data-nav-path` 用既有 `buildClusterNavChain`；非法/孤儿 ⇒ `null`（**不伪造链**）。
 *
 * R4-8（2026-10-24）：治理物理剔除 + 归档生产消费 + 卡片真实数据源。
 *
 * R5 UX 修复（2026-10-24 人类 13 条，FIX_SPEC §2.2 / §2.3）：
 * - **场景（真 tab）由本层持有**：`scene: 'current' | 'archive'`；`Esc` 在归档态回 `current`
 *   （终止确认 / 卡片优先，各自由其组件处理，本层遇其存在即让行）；
 * - **`confirmId` 由本层持有**（不再悬空在 Iso）；卡片关闭时一并清空确认；
 * - **删除归档开关条 / 内联归档层**（ArchiveBar / ArchiveToggle / ArchiveInline 及其样式）；
 *   归档改由 `ClusterTreeIso` 按 `scene` 在同区域渲染，Canvas 卸载；
 * - **删除治理可见 toggle**：治理 dock 只由底栏 `治理 N` chip（N>0）驱动，绝对定位在顶栏下方。
 */
import type { ClusterTreeLayout, ClusterTreeNodeVM, ClusterTreeVM } from '../domain/clusterTree'
import { buildGovernanceGroupVM, type GovernanceFamily,governanceFamilyOf } from '../domain/governanceGroup'
import { isLegalNavPath } from '../domain/navPath'
import { r12Mark } from '../domain/r12Marks'
import type { TurnArchiveRecord, TurnArchiveVM } from '../domain/turnArchive'
import { memo, useCallback, useEffect, useMemo, useState, useSyncExternalStore } from 'react'
import styled from 'styled-components'

import type { ClusterChildDetail, ClusterTreeActions } from './types'
import type { RootPhase } from './rootPhase'
import { progressEvidenceKinds, type ProgressEvidence } from './rootPhase'
import type { IntentGhostVM, KernelToCherryIdMap } from './intentGhosts'
import type { UsageNodeAnnotation } from './usageView'
import type { ClusterScene, ClusterTreeTurnMeta } from './ClusterTreeHudMeta'
import { clusterFsSnapshot, resetClusterCamFocus, subscribeClusterFs } from './ClusterTreeHudStore'
import ClusterTreeIso from './ClusterTreeIso'
import { isIncrementalActive } from '../domain/structureState'
import { CLUSTER_DETAIL_COLUMN_WIDTH, isR13NPlusEnabled } from './ClusterTreeCanvas'
import { isPanelPropsEqual } from './r13PanelMemo'
import type { ClusterDetailMode } from './ClusterTreeArchive'
import { G4_TOKENS } from './CubeNode'
import { GovernanceDockView } from './GovernanceDock'
import { NodeDetailCard } from './NodeDetailCard'
import { NodeActionPanel, SubtreeActivityProvider, type SubtreeActivityLookup } from './NodeActionPanel'
import { countDescendants } from './ClusterTreeCardModel'
import type { NodeDetailSource } from './types'

export interface ClusterTreePanelProps {
  vm: ClusterTreeVM
  layout: ClusterTreeLayout
  actions?: ClusterTreeActions
  /**
   * 宿主导航回调（**仅卡片跳转按钮**调用；`node.id` = 真实 eureka 子会话 id）。
   * 缺省 ⇒ 跳转按钮禁用并说明（禁止映射会话/造页）。
   */
  onNavigate?: (id: string) => void
  /** 回合归档（opt-in）：提供 ⇒ 卡片只读；历史记录见 `archiveHistory`。 */
  archive?: TurnArchiveVM | null
  /** 治理身份读取（`ClusterTreeSourceNode.identity` 原样）；缺省 ⇒ 不判为治理（不猜 displayName/role）。 */
  identityOf?: (id: string) => unknown
  /** 卡片真实数据源（`NodeDetailSource`）；缺省 ⇒ 卡片字段如实 `—`（不编造）。 */
  detailOf?: (id: string) => NodeDetailSource | undefined
  /** 回合归档原始记录（生产消费口）：归档 tab 内渲染。 */
  archiveHistory?: readonly TurnArchiveRecord[]
  /** 关闭面板（外壳 `×` / `Esc` 未命中内层时的最终出口）。 */
  onClose?: () => void
  /** 根回合顶部信息（宿主预格式化；缺省 = 三项省略）。 */
  turn?: ClusterTreeTurnMeta
  /**
   * Real child-session detail (host-injected; absent = no detail, never fabricated).
   * Since R1 the Panel no longer calls the cherry hook; the host computes it from selection.
   */
  childDetail?: ClusterChildDetail
  /** Selection mirrored upward (host uses it to read child detail on demand). */
  onSelectedChange?: (id: string | null) => void
  /**
   * @deprecated Host supplies `childDetail` since R1; kept only for old call-site compatibility.
   */
  enableChildDetail?: boolean
  /**
   * R9：根会话呈现相位（**VM 呈现字段，不是 SubagentState**）。
   * 缺省 = 'idle'（既有调用点输出保持不变，仅 add-only DOM 属性）。
   */
  rootPhase?: RootPhase
  /**
   * r5（CP-V §3.2）：宿主可注入的进度证据（含 `assistantText`）。
   * 缺省时由模块12 可见证据补齐（真实节点 / pending intent / 工具块）。
   */
  progressEvidence?: ProgressEvidence
  /** R9：intent ghost overlay（**不是 VM 节点**；hidden 由状态机过滤）。 */
  intentGhosts?: readonly IntentGhostVM[]
  /** R9：`pendingIntents`（= 已揭示 ghost 数；不进六桶 / total / vm.stats）。 */
  pendingIntents?: number
  /** R9：kernel session id → cherry session id（ghost 父锚点解析；缺省时 parentNodeId 须已是 cherry id）。 */
  kernelToCherryId?: KernelToCherryIdMap
  /**
   * R9 usage（C-3）：node id → 当前回合复用注记（key = 真实 childSessionId）。
   * 缺省 ⇒ 不渲染 usage 注记（向前兼容）。
   */
  usageByNodeId?: Readonly<Record<string, UsageNodeAnnotation>>
  /** R9 usage：当前回合复用实例总数（根 `data-r9-usage-total`；缺省 0）。 */
  usageInstanceCount?: number
  /**
   * R9 usage（G2-FIX / GN-004 r7 P1-3）：有 usage 证据但创建 origin 不可解析的 child 数
   * （显式 unassigned；根 `data-r9-usage-unassigned`；缺省 0，不伪造归属）。
   */
  usageUnassignedCount?: number
  /**
   * f39 W3：子树活动查找（cherry `cluster-subtree-activity` 聚合注入；renderer 只消费）。
   * 缺省 ⇒ 节点/卡片回退到自身 run 态（聚合不可用，W3 未完成项）。
   */
  subtreeActivityOf?: SubtreeActivityLookup | null
}

/** 从 VM 构造导航祖先链（根 → … → 目标，含目标自身）；非法/孤儿子树 → `null`
 * （不伪造完整链——消费侧回落既有通路）。
 */
export const buildClusterNavChain = (vm: ClusterTreeVM, targetId: string): string[] | null => {
  const chain: string[] = []
  const guard = new Set<string>()
  let current: string | null = targetId

  while (current !== null) {
    if (guard.has(current)) return null
    guard.add(current)
    const node: ClusterTreeNodeVM | undefined = vm.nodes[current]
    if (!node) return null
    chain.unshift(current)
    if (current === vm.rootId) break
    current = node.parentId
    if (current === null) return null
  }

  if (chain.length === 0 || chain[0] !== vm.rootId) return null
  const legal = isLegalNavPath(chain, {
    parentOf: (id: any) => (vm.nodes[id] ? vm.nodes[id].parentId : undefined)
  })
  return legal ? chain : null
}

/**
 * F34-R13（N++）叶 D：`__eureka_r13_nplus` **ON** 时对 Panel 做 props 级 memo
 * （判据见 `./r13PanelMemo`）；**OFF** 时 comparator 恒 false ⇒ 与旧实现逐字一致
 * （父级每次 re-render 都重渲染本组件，不发生组件类型切换 / 不 remount）。
 *
 * 注意：`selectedId` / `scene` / `confirmId` / `govOpen` / `replay` 是本组件内部 state，
 * 内部 setState 不经过 comparator，永远会 re-render（行为不因 memo 丢失）。
 */
const ClusterTreePanelImpl = ({
  vm,
  layout,
  actions,
  onNavigate,
  archive = null,
  identityOf,
  detailOf,
  archiveHistory,
  onClose,
  turn,
  childDetail,
  onSelectedChange,
  rootPhase,
  progressEvidence,
  intentGhosts,
  pendingIntents,
  kernelToCherryId,
  usageByNodeId,
  usageInstanceCount,
  usageUnassignedCount,
  subtreeActivityOf
}: ClusterTreePanelProps) => {
  r12Mark('panel_start')
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const [govOpen, setGovOpen] = useState(false)
  const [scene, setScene] = useState<ClusterScene>('current')
  const [confirmId, setConfirmId] = useState<string | null>(null)
  // R5 详情一致性：归档节点选择（id + 该回合 VM）；与 live 选中分开保存，场景切换清理。
  const [archiveSelection, setArchiveSelection] = useState<{ id: string; vm: ClusterTreeVM } | null>(null)
  // 回放（同面板 stage）：非空 ⇒ 归档 tab 内呈现历史快照（只读 Canvas），不新开面板/路由。
  const [replay, setReplay] = useState<TurnArchiveRecord | null>(null)
  const fs = useSyncExternalStore(subscribeClusterFs, clusterFsSnapshot, () => false)

  // R1: selection is mirrored upward; child detail is host-injected (no cherry hook here).
  useEffect(() => {
    onSelectedChange?.(selectedId)
  }, [onSelectedChange, selectedId])

  // 治理分类**只认** identityOf（`governanceFamilyOf`）；不再从 displayName/role 猜测（防伪造）。
  const classify = useCallback(
    (id: string): GovernanceFamily | null => governanceFamilyOf(identityOf?.(id)),
    [identityOf]
  )

  const governance = useMemo(() => buildGovernanceGroupVM({ vm, classify }), [classify, vm])

  // 主树节点集（C4 物理剔除）：一律取 `partitionClusterTree` 的业务主树（root 永不剔除）；
  // 无治理成员时 `governance.main === vm`（既有测试零变化）。
  const treeVm = governance.main

  // 画布回调 = 选中（+聚焦在画布内完成）；**不**流向宿主导航。
  const handleSelect = useCallback((id: string) => {
    setSelectedId(id)
  }, [])

  // 关卡时一并清终止确认（防悬空确认框；P0-6 根因），并回退镜头一层（FIX_SPEC §2.8）。
  const closeCard = useCallback(() => {
    setSelectedId(null)
    setArchiveSelection(null)
    setConfirmId(null)
    resetClusterCamFocus()
  }, [])

  /** 归档节点选中：同步 selectedId（宿主据此拉真实 childDetail）+ 保存归档 VM。 */
  const handleArchiveSelect = useCallback((id: string, vm: ClusterTreeVM) => {
    setSelectedId(id)
    setArchiveSelection({ id, vm })
    setConfirmId(null)
  }, [])

  /** 归档详情卡关闭：清 selectedId + archiveSelection（不留悬空选择）。 */
  const closeArchiveCard = useCallback(() => {
    setSelectedId(null)
    setArchiveSelection(null)
    setConfirmId(null)
  }, [])

  /** P5 叶 G：稳定回调（Iso → Canvas memo 不因 Panel 重渲染换身份而失效）。 */
  const closeConfirm = useCallback(() => setConfirmId(null), [])

  /** P5：卡片终止入口的稳定回调（memo 值比较按身份；避免每次 Panel 渲染都破 memo）。 */
  const requestTerminate = useCallback((id: string) => {
    setConfirmId(id)
  }, [])

  /** 场景切换：任一 tab 点击都退出回放（归档 tab 点击 = 回到归档列表；当前 tab = 回 live）。 */
  const handleSceneChange = useCallback((next: ClusterScene) => {
    setScene(next)
    setReplay(null)
    setSelectedId(null)
    setArchiveSelection(null)
    // R5-14：进入归档时治理收纳块自动收起，不遮挡归档；回当前不强制重开。
    if (next === 'archive') setGovOpen(false)
  }, [])

  /** 进入回放：切归档场景、清选中/确认（不把实时卡/确认带进历史）。 */
  const handleReplayTurn = useCallback((record: TurnArchiveRecord) => {
    setReplay(record)
    setScene('archive')
    setSelectedId(null)
    setArchiveSelection(null)
    setConfirmId(null)
  }, [])

  const handleExitReplay = useCallback(() => {
    setReplay(null)
  }, [])

  /**
   * Esc 逐层（FIX_SPEC §2.2）：终止确认 → 卡片 → 归档 → 面板。
   * 前两层分别由 `NodeActionPanel` / 卡片自身处理（本层让行）；
   * 最大化（fs）**不占** Esc 阶梯（尺寸不是层）。
   */
  useEffect(() => {
    const onKeyDown = (event: globalThis.KeyboardEvent): void => {
      if (event.key !== 'Escape') return
      if (typeof document !== 'undefined' && document.querySelector('[data-cluster-confirm]')) return
      if (typeof document !== 'undefined' && document.querySelector('[data-card-close]')) return
      // 回放层先于归档层：Esc 先退回归档列表（不关闭面板）。
      if (replay !== null) {
        event.preventDefault()
        setReplay(null)
        return
      }
      if (scene === 'archive') {
        event.preventDefault()
        setScene('current')
        return
      }
      onClose?.()
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [onClose, replay, scene])

  // R5-13：治理成员被物理剔除出主树，但仍是可详情/跳转/终止的真实节点。
  const node = selectedId !== null ? (treeVm.nodes[selectedId] ?? vm.nodes[selectedId] ?? null) : null
  const navChain = useMemo(() => (node ? buildClusterNavChain(vm, node.id) : null), [node, vm])

  // R5 详情一致性：归档选中节点（VM 来自对应回合快照/当前 VM）。
  const archiveNode = archiveSelection ? (archiveSelection.vm.nodes[archiveSelection.id] ?? null) : null
  const archiveNavChain = useMemo(
    () => (archiveSelection && archiveNode ? buildClusterNavChain(archiveSelection.vm, archiveNode.id) : null),
    [archiveNode, archiveSelection]
  )
  const liveCardOpen = scene === 'current' && node !== null && replay === null
  const archiveCardOpen = scene === 'archive' && replay === null && archiveNode !== null

  /**
   * R5-03 安全区（F3 冻结口径）：**全屏且卡片打开**时右侧详情列占 360px，fit/focus/标签都扣；
   * compact（非全屏）不扣。回放态不扣（无实时卡片）。
   * R5-08 详情形态：全屏 = `full`（右侧详情列 + 长预览），其余 = `compact`（小卡片 + 短预览）。
   */
  const detailMode: ClusterDetailMode = fs ? 'full' : 'compact'
  const detailColumnOpen = fs && node !== null && replay === null && scene === 'current'
  const safeRight = detailColumnOpen ? CLUSTER_DETAIL_COLUMN_WIDTH : 0

  /**
   * r7（相位单源）：Panel **只消费** trigger 供给的 `rootPhase`，不得二次 `refineRootPhase`。
   * evidence attr 仅展示宿主证据（`progressEvidence`），不参与相位判定。
   */
  const effectiveRootPhase = rootPhase ?? 'idle'
  const rootPhaseEvidence = progressEvidenceKinds(progressEvidence).join(',')

  r12Mark('panel_end')
  return (
    <SubtreeActivityProvider value={subtreeActivityOf ?? null}>
    <PanelRoot
      data-cluster-panel-root="true"
      data-fs={fs ? 'true' : 'false'}
      data-scene={scene}
      data-cluster-replay-active={replay !== null ? 'true' : 'false'}
      data-detail-mode={detailMode}
      data-cluster-card-open={liveCardOpen || archiveCardOpen ? 'true' : 'false'}
      data-cluster-safe-right={safeRight}
      data-cluster-detail-column={detailColumnOpen ? 'true' : 'false'}
      data-r9-root-phase={effectiveRootPhase}
      data-r9-root-phase-evidence={rootPhaseEvidence || undefined}
      data-r9-usage-total={usageInstanceCount ?? 0} data-r9-usage-unassigned={usageUnassignedCount ?? 0}
      data-cluster-node-count={vm.order.length}
      data-cluster-pending-ghosts={pendingIntents ?? 0}
      data-cluster-ghost-overlay="true" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreePanel.tsx:247:5:PanelRoot" >
      <ClusterTreeIso
        vm={treeVm}
        layout={layout}
        actions={actions}
        onNavigate={handleSelect}
        archive={archive}
        excludeIds={governance.governanceIds}
        scene={scene}
        onSceneChange={handleSceneChange}
        archiveHistory={archiveHistory}
        confirmId={confirmId}
        onRequestConfirm={setConfirmId}
        onCloseConfirm={closeConfirm}
        govOpen={govOpen}
        onToggleGov={() => setGovOpen((open) => !open)}
        turn={turn}
        replay={replay}
        onReplayTurn={handleReplayTurn}
        onSelectArchiveNode={handleArchiveSelect}
        onExitReplay={handleExitReplay}
        safeRight={safeRight}
        detailMode={detailMode}
        rootPhase={effectiveRootPhase}
        intentGhosts={intentGhosts}
        pendingIntents={pendingIntents}
        kernelToCherryId={kernelToCherryId}
        usageByNodeId={usageByNodeId}
        usageInstanceCount={usageInstanceCount}
       data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreePanel.tsx:256:7:ClusterTreeIso" />
      {/* 治理 dock（仅 chip 驱动；无重复「治理」文字，无第二个可见 toggle）。 */}
      {govOpen ? (
        <GovDockWrap data-gov-dock-wrap="true" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreePanel.tsx:281:9:GovDockWrap" >
          <GovernanceDockView
            vm={vm}
            result={governance}
            open
            onSelect={handleSelect}
            onNavigate={onNavigate}
            onTerminate={(id) => setConfirmId(id)}
           data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreePanel.tsx:282:11:GovernanceDockView" />
        </GovDockWrap>
      ) : null}
      {/* 回放期间抑制实时卡片（不得把实时任务/汇报混入历史回合）。 */}
      {liveCardOpen && node ? (
        <NodeDetailCard
          node={node}
          vm={vm}
          navChain={navChain}
          readonly={archive !== null}
          detail={detailOf?.(node.id)}
          childDetail={childDetail}
          detailMode={detailMode}
          actions={actions}
          onNavigate={onNavigate}
          onRequestTerminate={requestTerminate}
          onClose={closeCard}
         data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreePanel.tsx:294:9:NodeDetailCard" />
      ) : null}
      {/* R5 详情一致性：归档节点详情（只读、无终止；允许跳转真实子会话）。 */}
      {archiveCardOpen && archiveSelection && archiveNode ? (
        <NodeDetailCard
          node={archiveNode}
          vm={archiveSelection.vm}
          navChain={archiveNavChain}
          readonly
          allowJump
          detail={detailOf?.(archiveNode.id)}
          childDetail={childDetail}
          detailMode={detailMode}
          actions={undefined}
          onNavigate={onNavigate}
          onClose={closeArchiveCard}
         data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreePanel.tsx:310:9:NodeDetailCard" />
      ) : null}
      {/* R5-13：治理成员不在主树 Canvas 上，终止确认由 Panel 统一承载（不重复正常节点）。 */}
      {confirmId && vm.nodes[confirmId] && !treeVm.nodes[confirmId] ? (
        <NodeActionPanel
          node={vm.nodes[confirmId]}
          title={vm.nodes[confirmId].displayName || confirmId}
          actions={actions}
          descendantCount={countDescendants(vm, confirmId)}
          actionBlocked={false}
          arbitrationStatus={vm.nodes[confirmId].arbitration?.status}
          open
          onClose={() => setConfirmId(null)}
         data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreePanel.tsx:326:9:NodeActionPanel" />
      ) : null}
    </PanelRoot>
    </SubtreeActivityProvider>
  )
}

/**
 * Panel 导出面：memo 包壳（开关在 comparator 内现读，`globalThis` 可在线切 A/B 臂）。
 * OFF ⇒ comparator 恒 false，语义/渲染次数与旧实现逐字一致。
 */
export const ClusterTreePanel = memo(ClusterTreePanelImpl, (prev, next) =>
  isIncrementalActive(isR13NPlusEnabled()) ? isPanelPropsEqual(prev, next) : false
)
ClusterTreePanel.displayName = 'ClusterTreePanel'

export default ClusterTreePanel

const PanelRoot = styled.div`
  position: relative;
  display: flex;
  flex-direction: column;
  flex: 1 1 auto;
  min-height: 0;
  min-width: 0;
  width: 100%;
  max-width: 100%;
  height: 100%;
  overflow: hidden;
  background: ${G4_TOKENS.stage1};
  color: ${G4_TOKENS.ink};
`

/** 治理 dock：绝对定位在顶栏下方（右上），不占画布布局高度。 */
const GovDockWrap = styled.div`
  position: absolute;
  top: ${40 + 6}px;
  right: 8px;
  z-index: 8;
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  max-width: calc(100% - 16px);
  max-height: calc(100% - ${40 + 12}px);
  overflow: auto;
`
