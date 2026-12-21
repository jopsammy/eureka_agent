/**
 * f27 WP-C（B2/IS2）：集群树入口按钮 + 呼吸态 + 面板外壳。
 *
 * 契约（C2，topology §6.1 冻结，逐字为准）：
 *   `ClusterTreeTrigger({ active, open, onToggle })`
 *   `ClusterTreePanel({ vm, layout, actions, onNavigate })`
 * 消费者：AgentNavbar（本文件默认导出 `ClusterTreeEntry` = 唯一挂点，I9）；
 *         WP-B（实现 `ClusterTreePanel` 后经 `panelComponent` 注入或替换占位体）。
 *
 * 纪律：
 * - I2：呼吸态判定**唯一源** = WP-A `clusterActivity`；运行计数经状态机投影
 *   `runningSubagentIds()`（`deriveProjections` 口径），本文件不解释 `status`。
 * - I4：点进复用既有 `EVENT_NAMES.NAVIGATE_SUBAGENT` + `navChain`，不另造会话切换通路。
 * - I9：挂点收敛 `AgentNavbar` 一处（`AgentChat` 未登记，非 f27 挂点）。
 * - WP-B 未落地期间面板渲染显式占位（`data-cluster-tree-panel-placeholder="wp-b-pending"`），
 *   不伪造树内容。
 *
 * 变更档：.trae/documents/20261020_模块0_f27WP-C入口呼吸态与面板外壳.md
 */
import {
  clusterFsSnapshot,
  computeTurnWorkTimeMs,
  currentTreeChildIdSet,
  type ClusterTreeActions,
  ClusterTreePanel,
  type ClusterTreePanelProps,
  type ClusterTreeTurnMeta,
  deriveGeneratingForPhase,
  deriveRootPhase,
  G4_TOKENS,
  type IntentGhostVM,
  type IsTerminalFact,
  type KernelToCherryIdMap,
  type NodeDetailSource,
  planTurnTimeline,
  type ProgressEvidence,
  type   RootPhase,
  type SubtreeActivity,
  childKernelOfIntentKey,
  isNodeFactsStoreEnabled,
  runStateFromOwnActivityGuarded,
  setClusterFs,
  setNodeFacts,
  subscribeClusterFs,
  type TurnHistoryPlan,
  type TurnTimelinePlan} from '@eureka/cluster-tree'
import RunningPulse from '@renderer/components/RunningPulse'
import { type DelegatedSessionItem,useDelegatedSessions } from '@renderer/hooks/agents/useDelegatedSessions'
import { useRootInputId } from '@renderer/hooks/agents/useRootInputId'
import { useRuntime } from '@renderer/hooks/useRuntime'
import { useClusterChildDetail } from '@renderer/pages/agents/hooks/useClusterChildDetail'
import { useClusterIntentBridge } from '@renderer/pages/agents/hooks/useClusterIntentBridge'
import { useClusterRootTurnActive } from '@renderer/pages/agents/hooks/useClusterRootTurnActive'
import { useClusterTurnToolCount } from '@renderer/pages/agents/hooks/useClusterTurnToolCount'
import { useClusterUsageInstances } from '@renderer/pages/agents/hooks/useClusterUsageInstances'
import { type ClusterTerminalFacts, useClusterTerminalFacts } from '@renderer/pages/agents/hooks/useClusterTerminalFacts'
import {
  noteRunIdEvidence,
  noteRunStartEvidence,
  terminalFactText
} from '@renderer/services/subagent/terminalFacts'
import { computeAssistantTextEvidence } from '@renderer/services/subagent/entryEvidence'
import { useSubagentStopIntent } from '@renderer/store/subagentStopIntent'
import { isAuthorityStatusText, isCoordinatorReconciliationText, isTerminationSummaryText } from '../../../../../../../modules/模块12_集群树可视化/src/view/reportSourceModel'
import { clusterTreeValueEqual } from '../../../../../../../modules/模块12_集群树可视化/src/view/r13PanelMemo'
import { useClusterTreeActions } from '@renderer/pages/agents/hooks/useClusterTreeActions'
import { subtreeActivityMapEqual } from '@renderer/pages/agents/hooks/subtreeActivityStability'
import { shouldProbeSubtreeNode } from '@renderer/pages/agents/hooks/subtreeProbeSkip'
import {
  isEntryNarrowSubscriptionEnabled,
  isSkipTerminalSubtreeProbeEnabled
} from '@renderer/services/subagent/f02OptimizationSwitches'
import { useClusterTurnHistory } from '@renderer/pages/agents/hooks/useClusterTurnHistory'
import { f02CommitMarkCommittedForFacts, f02Mark, f02Seq, f02TermId } from '@renderer/services/subagent/f02Probe'
import store from '@renderer/store'
import {
  formatClock,
  formatDuration,
  useRootTurnMeta
} from '@renderer/pages/agents/hooks/useRootTurnMeta'
import { EVENT_NAMES, EventEmitter } from '@renderer/services/EventService'
import {
  arbitrationOf,
  type ArbitrationOverlay,
  subscribeArbitration,
  subscribeWindowArbitration,
  unmappedArbitrationIds} from '@renderer/services/subagent/arbitrationState'
import {
  buildClusterTree,
  CLUSTER_ACTIVITY_DEFAULT_THRESHOLD,
  clusterActivity,
  type ClusterActivityResult,
  type ClusterStateRead,
  type ClusterStats,
  type ClusterTreeVM,
  memoizedLayoutClusterTree,
  reuseEqualClusterNodes,
  structuralKeyOf} from '@renderer/services/subagent/clusterTree'
import { normalizeAgentKey } from '@renderer/services/subagent/subagentSpec'
import {
  projectSubagentState,
  type SubagentState,
  subagentStateRegistry,
  subscribeSubagentState} from '@renderer/services/subagent/subagentState'
import { ListTree, X } from 'lucide-react'
import {
  Component,
  type ComponentType,
  type CSSProperties,
  type ErrorInfo,
  Fragment,
  memo,
  type PointerEvent as ReactPointerEvent,
  type ReactNode,
  type Ref,
  useCallback,
  useDeferredValue,
  useEffect,
  useLayoutEffect,
  useMemo,
  useRef,
  useState,
  useSyncExternalStore} from 'react'
import styled, { css } from 'styled-components'

// ============ C2 触发 props（冻结） ============

export interface ClusterTreeTriggerProps {
  /** 集群活跃（over-threshold，唯一源 = WP-A `clusterActivity`）。 */
  active: boolean
  /** 面板是否打开。 */
  open: boolean
  /** 点击开关（由持有者翻转 open）。 */
  onToggle: () => void
  /** 入口按钮 ref（面板关闭后焦点归还；FIX_SPEC §2.2）。 */
  buttonRef?: Ref<HTMLButtonElement>
  /** 悬停信息（当前会话委派数 / 运行数 / 面板态；空 = 无活动会话）。 */
  tip?: string
  /** R9 根相位（`preparing | working | idle`）；缺省 = 沿用既有 active 文案。 */
  phase?: RootPhase
  /** R9 已揭示 intent ghost 数（不进桶 / total；仅 chip 提示）。 */
  pendingIntents?: number
}

const phaseTextOf = (phase: RootPhase): string => {
  switch (phase) {
    case 'preparing':
      return '集群树（准备中）'
    case 'working':
      return '集群树（运行中）'
    case 'idle':
    default:
      return '集群树'
  }
}

/**
 * 入口按钮（C2 冻结签名 + R5 焦点归还 + R9 相位 chip）。
 * - `active=false`：灰占位静态点，**不呼吸**（含 `preparing`）；
 * - `active=true`：复用 `RunningPulse`（`data-subagent-running="true"`）。
 * - R9：`data-r9-entry-chip="1"` / `data-r9-entry-phase` 为 add-only 锚点；
 *   chip 文案只随相位变化，**不改呼吸源 / 阈值**（`active` 仍由 `clusterActivity` 唯一决定）。
 * - R9 ③-01 已回滚（2026-11-02 r4）：preparing 呼吸改由**根立方体**承载
 *   （模块12 `CubeNode` 的 add-only 锚），chip 呼吸恢复为仅 `active` 驱动；
 *   详见 `.trae/documents/20261102_模块12_CPV根立方体呼吸修正.md`。
 *   设计正本 `CP_V_DESIGN.md:138` / `CP_V_ERRATA.md:88` 与 SUP-R9-01
 *   由此保持原义（入口呼吸唯一源 = `clusterActivity`）。
 * 机判锚（add-only）：`data-cluster-tree-trigger` / `data-cluster-tree-open` /
 * `data-cluster-tree-breathing`（=`active`）/ `data-cluster-tree-idle`。
 */
export const ClusterTreeTrigger = memo(
  ({ active, open, onToggle, buttonRef, tip, phase, pendingIntents = 0 }: ClusterTreeTriggerProps) => {
    const fallbackLabel = active ? '集群树（运行中）' : '集群树'
    const label = phase ? phaseTextOf(phase) : (tip ?? fallbackLabel)
    const tooltip = tip ? (pendingIntents > 0 ? `${tip} · 接入中 ${pendingIntents}` : tip) : undefined
    return (
      <TriggerShell data-r9-root-phase={phase ?? 'idle'}>
        <TriggerButton
          ref={buttonRef}
          type="button"
          data-cluster-tree-trigger={active ? 'active' : 'idle'}
          data-cluster-tree-open={open ? 'true' : 'false'}
          data-cluster-tree-breathing={active ? 'true' : 'false'}
          data-cluster-tree-tip-text={tip ?? ''}
          data-r9-entry-chip="1"
          data-r9-entry-phase={phase ?? 'idle'}
          data-r9-entry-pending={pendingIntents}
          aria-expanded={open}
          aria-pressed={open}
          aria-label={label}
          title={label}
          onClick={onToggle}>
          {active ? (
            <RunningPulse size={8} />
          ) : (
            <IdleDot data-cluster-tree-idle="true" aria-hidden="true" />
          )}
          <ListTree size={16} />
        </TriggerButton>
        {tooltip ? (
          <TriggerTip data-cluster-tree-tip="true" role="tooltip">
            {tooltip}
          </TriggerTip>
        ) : null}
      </TriggerShell>
    )
  }
)

ClusterTreeTrigger.displayName = 'ClusterTreeTrigger'

// ============ C2 面板 props（WP-B 挂入契约） ============

/** Shell render surface: actions/nav required; other props mirror module-12 Panel. */
export type ClusterTreePanelShellPanelProps = ClusterTreePanelProps & {
  actions: ClusterTreeActions
  onNavigate: (id: string) => void
}

export interface ClusterTreePanelShellProps extends ClusterTreePanelProps {
  actions: ClusterTreeActions
  onNavigate: (id: string) => void
  /**
   * Close the panel (second exit besides the trigger button).
   * The shell X calls it directly; it is also forwarded to the panel (Esc final layer).
   */
  onClose?: () => void
  /**
   * Panel component injection seam (omit = explicit placeholder).
   */
  panelComponent?: ComponentType<ClusterTreePanelShellPanelProps>
}

// ============ f27 R5 第二批 2B：浮窗拖拽 / z 序 / 崩溃兜底 ============

/**
 * 弹层 z 序链（与各组件实际取值一致；本文件 = 该链的文档落点）：
 *
 *   blackbox 面板 1200
 *   < 集群树浮窗 1250（`PanelFrame`，本文件）
 *   < 节点卡片 1260（`ClusterTreeCard`）
 *   < 审阅抽屉 1300（`ClusterTreeReviewDrawer`）
 *   < 终止确认 3000（`TerminationModal`，portal 到 body）
 *
 * 全屏态 2000：高于 blackbox 面板 1200、卡片 1260、审阅抽屉 1300（全屏必须盖住它们），
 * 仅低于终止确认 3000（终止是最终裁决面，任何态都必须可见）。
 * 机判锚：`data-cluster-z` / `data-cluster-z-full`（静态属性，读期望值）。
 */
export const CLUSTER_PANEL_Z = 1250
export const CLUSTER_PANEL_Z_FULL = 2000

/**
 * composer 占位预留（px）：紧凑浮窗底边不得进入 composer 占位区（R17 F701-a）。
 *
 * 实测依据（dev-77 栈，视口 962×601）：composer shell top = 490 ⇒ 距视口底 601-490 = 111px；
 * 再留 17px 视觉间隙 ⇒ reserve = 111 + 17 = 128px。
 * 修复前 `height: min(86vh, 900px)` 在 601 高视口给出 517px，底边 y = 52 + 517 = 569，
 * 压在 composer 控制行（y 550..580，中心 565）上：真实指针点暂停按钮时顶层命中
 * module12 HUD BottomRow，而非 `svg.lucide-circle-pause`（停止失效）。
 *
 * 与 `clusterPanelHeightCap` 共用本常量（CSS 与纯函数同源，不得双源漂移）。
 */
export const CLUSTER_PANEL_COMPOSER_RESERVE = 128

/**
 * 紧凑浮窗高度上限（px）——`panelPosition` 高度约束的纯函数投影（供机测同源校验）。
 *
 * 逐项对应 CSS `height/max-height: min(86vh, 900px, calc(100vh - 52px - reserve))`：
 * `0.86 * viewportH` ↔ `86vh`；`900` ↔ `900px`；`viewportH - 52 - reserve` ↔ `calc(...)`；
 * 其中 52 = 面板顶部偏移（`panelPosition` 的 `top: 52px`）。
 * `Math.max(240, ...)` = 面板最小可用高度下限（仅函数侧兜底，CSS 侧不设该下限）。
 */
export const clusterPanelHeightCap = (viewportH: number): number =>
  Math.min(0.86 * viewportH, 900, Math.max(240, viewportH - 52 - CLUSTER_PANEL_COMPOSER_RESERVE))

/** 拖拽边界余量（px）：面板任一方向都不得贴边。 */
const CLUSTER_PANEL_MARGIN = 32

interface PanelPos {
  left: number
  top: number
}

/**
 * 拖拽位置记忆（模块级）：面板关闭 / 卸载后重开仍回到上次位置。
 * `null` = 从未拖拽 ⇒ 交给 CSS 默认 `top:52px; right:16px`。
 */
let panelPosMemo: PanelPos | null = null

/** 清空拖拽记忆（测试隔离 / 需要复位到默认位置的入口）。 */
export const resetClusterPanelPosition = (): void => {
  panelPosMemo = null
}

/**
 * 视口夹取：`left ∈ [32, innerWidth - width - 32]`，`top ∈ [32, innerHeight - height - 32]`。
 * 视口装不下「面板 + 64」时，上下界同塌到 32（不产生 reverse range，也不把面板推出视口）。
 */
const clampPanelPos = (left: number, top: number, width: number, height: number): PanelPos => {
  const vw = typeof window === 'undefined' ? 0 : window.innerWidth
  const vh = typeof window === 'undefined' ? 0 : window.innerHeight
  const minLeft = CLUSTER_PANEL_MARGIN
  const minTop = CLUSTER_PANEL_MARGIN
  const maxLeft = Math.max(minLeft, vw - width - CLUSTER_PANEL_MARGIN)
  const maxTop = Math.max(minTop, vh - height - CLUSTER_PANEL_MARGIN)
  return {
    left: Math.min(Math.max(left, minLeft), maxLeft),
    top: Math.min(Math.max(top, minTop), maxTop)
  }
}

/** 顶栏上「不是拖拽热区」的元素：任何交互控件都不许起拖（点击必须照常生效）。 */
const DRAG_EXCLUSION_SELECTOR =
  'button, a, input, textarea, select, [role="tab"], [role="button"], [data-no-drag]'

interface DragSession {
  pointerId: number
  startX: number
  startY: number
  baseLeft: number
  baseTop: number
  width: number
  height: number
  lastLeft: number
  lastTop: number
}

/**
 * 面板外壳：按 C2 暴露 `{ vm, layout, actions, onNavigate }`，供 WP-B 的
 * `ClusterTreePanel` 挂入。外壳只负责定位/标题/关闭，不解释树数据。
 *
 * R5 2B 拖拽语义：
 * - 只认顶栏空白区（`[data-cluster-drag-handle]` 且不在任何交互控件内）、只认左键；
 * - 指针捕获在 frame 上，move/up 与指针一对一（`pointerId` 不符即忽略）；
 * - 位置经 32px 视口夹取后写内联 `left/top`（`right:auto` 覆盖 CSS 右锚）；
 * - 全屏态（`body[data-fs]`）**永不拖拽**，也不施加内联几何（全屏几何归 CSS）；
 *   退出全屏后从记忆恢复上次紧凑位置。
 */
/**
 * f39 W3：fail-closed unknown 快照（API 缺失 / 探测失败 / 尚未完成）。
 * 明确 `active=true` + `activityUnknown=true`：下游按「可能有运行下级」处理，
 * 不把缺失当静默（不得伪造 completed/inactive）。
 */
const unknownSubtreeActivity = (sessionId: string): SubtreeActivity => ({
  sessionId,
  active: true,
  runningRuns: [],
  runningSessionIds: [],
  activityUnknown: true,
  source: 'unknown',
  observedAt: '1970-01-01T00:00:00.000Z'
})

export const ClusterTreePanelShell = ({
  vm,
  layout,
  actions,
  onNavigate,
  onClose,
  panelComponent: Panel,
  identityOf,
  detailOf,
  archiveHistory,
  turn,
  childDetail,
  onSelectedChange,
  enableChildDetail = false,
  rootPhase,
  progressEvidence,
  intentGhosts,
  pendingIntents,
  kernelToCherryId,
  usageByNodeId,
  usageInstanceCount,
  usageUnassignedCount,
  subtreeActivityOf
}: ClusterTreePanelShellProps) => {
  // F34-R12 只读插桩：面板壳 render 体起止（默认 OFF）。
  const r12Tid = f02TermId()
  if (r12Tid) f02Mark('shell_start', r12Tid)
  const fs = useSyncExternalStore(subscribeClusterFs, clusterFsSnapshot, () => false)
  const frameRef = useRef<HTMLDivElement | null>(null)
  const dragRef = useRef<DragSession | null>(null)
  const [pos, setPos] = useState<PanelPos | null>(() => panelPosMemo)
  const [dragging, setDragging] = useState(false)

  // 挂载 / 退出全屏 / 视口变化后：把已有位置重新夹回视口（记忆可能是旧窗口尺寸下的）。
  useEffect(() => {
    if (fs) return
    const frame = frameRef.current
    if (!frame || !pos) return
    const rect = frame.getBoundingClientRect()
    const next = clampPanelPos(pos.left, pos.top, rect.width, rect.height)
    if (next.left === pos.left && next.top === pos.top) return
    panelPosMemo = next
    setPos(next)
  }, [fs, pos])

  useEffect(() => {
    if (typeof window === 'undefined') return
    const onResize = (): void => {
      if (clusterFsSnapshot()) return
      setPos((current) => {
        if (!current) return current
        const rect = frameRef.current?.getBoundingClientRect()
        const next = clampPanelPos(current.left, current.top, rect?.width ?? 0, rect?.height ?? 0)
        if (next.left === current.left && next.top === current.top) return current
        panelPosMemo = next
        return next
      })
    }
    window.addEventListener('resize', onResize, { passive: true })
    return () => window.removeEventListener('resize', onResize)
  }, [])

  const handlePointerDown = useCallback(
    (event: ReactPointerEvent<HTMLDivElement>) => {
      // 全屏：几何由 `body[data-fs='true'] &` CSS 独占，任何拖拽都不成立。
      if (fs) return
      if (event.button !== 0) return
      const frame = frameRef.current
      if (!frame) return
      const target = event.target
      if (!(target instanceof Element)) return
      // 只认顶栏拖拽热区；交互控件（按钮/tab/输入/[data-no-drag]）一律不起拖。
      if (!target.closest('[data-cluster-drag-handle]')) return
      if (target.closest(DRAG_EXCLUSION_SELECTOR)) return

      const rect = frame.getBoundingClientRect()
      event.preventDefault()
      dragRef.current = {
        pointerId: event.pointerId,
        startX: event.clientX,
        startY: event.clientY,
        baseLeft: rect.left,
        baseTop: rect.top,
        width: rect.width,
        height: rect.height,
        lastLeft: rect.left,
        lastTop: rect.top
      }
      setDragging(true)
      try {
        frame.setPointerCapture(event.pointerId)
      } catch {
        /* 合成指针（fireEvent / 无真实指针环境）可能无捕获实体：直接派发仍可驱动拖拽。 */
      }
    },
    [fs]
  )

  const handlePointerMove = useCallback((event: ReactPointerEvent<HTMLDivElement>) => {
    const session = dragRef.current
    if (!session || session.pointerId !== event.pointerId) return
    const next = clampPanelPos(
      session.baseLeft + (event.clientX - session.startX),
      session.baseTop + (event.clientY - session.startY),
      session.width,
      session.height
    )
    session.lastLeft = next.left
    session.lastTop = next.top
    setPos(next)
  }, [])

  const finishDrag = useCallback((event: ReactPointerEvent<HTMLDivElement>) => {
    const session = dragRef.current
    if (!session || session.pointerId !== event.pointerId) return
    const frame = frameRef.current
    if (frame && typeof frame.hasPointerCapture === 'function' && frame.hasPointerCapture(session.pointerId)) {
      try {
        frame.releasePointerCapture(session.pointerId)
      } catch {
        /* 捕获已失效：无需处理。 */
      }
    }
    const next = clampPanelPos(session.lastLeft, session.lastTop, session.width, session.height)
    panelPosMemo = next
    setPos(next)
    dragRef.current = null
    setDragging(false)
  }, [])

  const frameStyle: CSSProperties | undefined =
    !fs && pos ? { left: `${pos.left}px`, top: `${pos.top}px`, right: 'auto' } : undefined

  // R17-A2：根终态可见标记（复用既有四态文案：cancelled/failed → 「停了」）。
  // 根立方体在画布中无文字标签（module12 仅对非根渲染 NodeLabel），故外壳提供可达的
  // 常驻可见文案；状态真值仍只来自 vm（root 节点 state），此处不另造状态源。
  const rootNodeState = vm.nodes[vm.rootId]?.state
  const rootTerminal =
    rootNodeState === 'cancelled' || rootNodeState === 'failed' ? rootNodeState : null

  if (r12Tid) f02Mark('shell_end', r12Tid)
  return (
    <PanelFrame
      ref={frameRef}
      data-cluster-tree-panel="shell"
      data-cluster-tree-origin-source={vm.nodes[vm.rootId]?.originSource ?? 'unassigned'}
      data-cluster-z={String(CLUSTER_PANEL_Z)}
      data-cluster-z-full={String(CLUSTER_PANEL_Z_FULL)}
      data-cluster-drag-state={dragging ? 'dragging' : 'idle'}
      data-cluster-panel-pos={pos ? `${Math.round(pos.left)},${Math.round(pos.top)}` : ''}
      style={frameStyle}
      onPointerDown={handlePointerDown}
      onPointerMove={handlePointerMove}
      onPointerUp={finishDrag}
      onPointerCancel={finishDrag}
      onLostPointerCapture={finishDrag}
      role="dialog"
      aria-label="集群树面板">
      {rootTerminal ? (
        <RootTerminalBadge
          data-cluster-root-terminal={rootTerminal}
          role="status"
          title={rootTerminal === 'failed' ? '主会话执行失败（终态）' : '主会话已停止（终态）'}>
          主会话 · 停了
        </RootTerminalBadge>
      ) : null}
      {/* R9 add-only 非桶计数：接入中 N（不计入 total / 六桶 / vm.stats）。 */}
      {pendingIntents !== undefined && pendingIntents > 0 ? (
        <PreparingStat data-cluster-stat-preparing={pendingIntents} data-r9-count={pendingIntents}>
          接入中 {pendingIntents}（不计入统计）
        </PreparingStat>
      ) : null}
      {/* R5 视觉对齐：外壳标题行已删除（与顶栏品牌重复）；只保留关闭出口（顶栏右侧）。 */}
      {onClose ? (
        <PanelCloseButton
          type="button"
          data-cluster-tree-panel-close="true"
          aria-label="关闭集群树"
          title="关闭"
          onClick={onClose}>
          <X size={14} />
        </PanelCloseButton>
      ) : null}
      <PanelBody>
        {Panel ? (
          <Panel
            vm={vm}
            layout={layout}
            actions={actions}
            onNavigate={onNavigate}
            identityOf={identityOf}
            detailOf={detailOf}
            archiveHistory={archiveHistory}
            onClose={onClose}
            turn={turn}
            childDetail={childDetail}
            onSelectedChange={onSelectedChange}
            enableChildDetail={enableChildDetail}
            rootPhase={rootPhase}
            progressEvidence={progressEvidence}
            intentGhosts={intentGhosts}
            pendingIntents={pendingIntents}
            kernelToCherryId={kernelToCherryId}
            usageByNodeId={usageByNodeId}
            usageInstanceCount={usageInstanceCount}
            usageUnassignedCount={usageUnassignedCount}
            subtreeActivityOf={subtreeActivityOf}
          />
        ) : (
          <PanelPlaceholder data-cluster-tree-panel-placeholder="wp-b-pending">
            <strong>集群树视图（WP-B）尚未接入</strong>
            <span>面板外壳已按 C2 props 就绪；树可视组件落地后由此挂入。</span>
            <span data-cluster-tree-panel-stats="true">
              节点 {vm.order.length} · 运行 {vm.stats.running}
            </span>
          </PanelPlaceholder>
        )}
      </PanelBody>
    </PanelFrame>
  )
}

// ============ f27 R5 2B：渲染崩溃兜底（tombstone，不留空白层） ============

export interface ClusterPanelErrorBoundaryProps {
  /** 关闭面板（tombstone 的「关闭」出口；与外壳 `×` 同义）。 */
  onClose: () => void
  children: ReactNode
}

interface ClusterPanelErrorBoundaryState {
  error: Error | null
  retryKey: number
}

/**
 * 面板渲染崩溃兜底：子树抛错时渲染**紧凑墓碑卡**（fixed，非全屏遮罩），
 * 提供「重试」（重挂子树）与「关闭」（交回宿主）。不留空白层、不吞掉会话。
 */
export class ClusterPanelErrorBoundary extends Component<
  ClusterPanelErrorBoundaryProps,
  ClusterPanelErrorBoundaryState
> {
  state: ClusterPanelErrorBoundaryState = { error: null, retryKey: 0 }

  static getDerivedStateFromError(error: Error): Partial<ClusterPanelErrorBoundaryState> {
    return { error }
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    // 台账之外的可观测出口：控制台留一行（测试按需压制）。
    console.error('[cluster-panel] render failed', error, info)
  }

  private handleRetry = (): void => {
    // 清错误 + 换 key 强制子树重新挂载（不是在同一棵坏树上继续渲染）。
    this.setState((prev) => ({ error: null, retryKey: prev.retryKey + 1 }))
  }

  render(): ReactNode {
    if (this.state.error) {
      const message = this.state.error.message || this.state.error.name || '未知错误'
      return (
        <GuardCard data-cluster-guard="tombstone" role="alert" title={`集群树面板异常：${message}`}>
          <GuardTitle>集群树面板异常</GuardTitle>
          <GuardMessage>{message}</GuardMessage>
          <GuardActions>
            <GuardButton type="button" data-cluster-guard-retry="true" onClick={this.handleRetry}>
              重试
            </GuardButton>
            <GuardButton type="button" data-cluster-guard-close="true" onClick={this.props.onClose}>
              关闭
            </GuardButton>
          </GuardActions>
        </GuardCard>
      )
    }
    return <Fragment key={this.state.retryKey}>{this.props.children}</Fragment>
  }
}

// ============ R5 F1：真实宿主的树装配（纯函数，可机测） ============

/**
 * 根节点状态口径（F1a；R17-A2 扩展根终态）。
 *
 * 主会话**不是子代理**：它不在 `subagentStateRegistry` 中，因此不能走子代理的
 * fail-closed 读法（那会把活动主会话读成 `unknown`）。根只看主会话运行态：
 * 有**当前 run 的有效终态事实** → 直接采用 `cancelled` / `failed`；
 * 否则：生成中 → `running`；未生成 → `succeeded`（完成桶）。两者都是真实观察值，不伪造。
 *
 * 终态事实的有效性（旧 run 不压制新 run）由调用方经 `rootTerminalStateFor` /
 * `terminalFactOf` 门先行判定；本函数只做状态落位。
 */
export const rootStateOf = (
  generating: boolean,
  terminalState?: SubagentState | null
): SubagentState =>
  terminalState === 'cancelled' || terminalState === 'failed'
    ? terminalState
    : generating
      ? 'running'
      : 'succeeded'

/**
 * 根终态事实 → 根状态（R17-A2）。
 *
 * - 根 run **自身仍在活动**（`rootRunActive`）⇒ `null`：新 run 的活跃是正证据，
 *   旧 run 的终态事实不得压制（与子节点 `stateOfChild` 的 N13 同口径）。
 * - `terminalFacts` 已是 `useClusterTerminalFacts` 的**有效事实投影**（`terminalFactOf`
 *   门已滤掉 superseded / 旧 run）；根键缺失 ⇒ `null`（无终态，保持原行为）。
 * - 只接受 `cancelled` / `failed`；其余/缺省 ⇒ `null`（不伪造终态）。
 */
export const rootTerminalStateFor = (
  facts: ClusterTerminalFacts,
  rootSessionId: string | null,
  rootRunActive: boolean
): SubagentState | null => {
  if (!rootSessionId || rootRunActive) return null
  const state = facts[rootSessionId]?.state
  return state === 'cancelled' || state === 'failed' ? state : null
}

const RECOGNIZED_GOVERNANCE_KEYS = new Set(['geass', 'homura', 'gn004'])

/**
 * 治理身份净化（F1b）。
 *
 * 历史缺陷：主进程 `listChildSessions` 曾把 `governance_type` 回落到 `row.name`
 * （普通 task 子行的 name = 任务描述，如「执行 sleep 300」），`governanceFamilyOf`
 * 见到任意非空 `governance_type` 即判为治理（unknown 族）⇒ 全部子节点被剔出主树。
 *
 * 净化规则（只保留真实治理信号）：
 * - `source === 'governance'` ⇒ 保留（无合法 type 时由 `governanceFamilyOf` 归 unknown 族）；
 * - `governance_type` 仅在归一后 ∈ {geass,homura,gn004} 时保留；
 * - 其余（delegation / task 行上的 name 型假 type）**删除**该字段，交回 role/kind/source 判定。
 */
export const sanitizeGovernanceIdentity = (identity: unknown): unknown => {
  if (identity === null || typeof identity !== 'object' || Array.isArray(identity)) return identity
  const record = identity as Record<string, unknown>
  const rawType = record.governance_type ?? record.governanceType
  const typeKey = typeof rawType === 'string' ? normalizeAgentKey(rawType) : ''
  const recognized = RECOGNIZED_GOVERNANCE_KEYS.has(typeKey)
  if (record.source === 'governance') {
    if (recognized) return record
    const copy = { ...record }
    delete copy.governance_type
    delete copy.governanceType
    return copy
  }
  if (recognized) return record
  if ('governance_type' in record || 'governanceType' in record) {
    const copy = { ...record }
    delete copy.governance_type
    delete copy.governanceType
    return copy
  }
  return record
}

export interface HostClusterTreeInput {
  rootSessionId: string
  rootInputId: string | null
  delegatedSessions: readonly DelegatedSessionItem[]
  /** 主会话是否在生成（`runtime.generating`）；仅用于根节点状态，不参与子节点判定。 */
  generating: boolean
  /**
   * 是否仍有在跑的子代理（生产 = 状态机 registry 投影）。
   * 父回合等待 task 子代理期间 `runtime.generating` 可能为 false（F1a 实测：子运行中根仍 completed），
   * 故根活跃 = `generating || childActive`——二者都是真实观察值，不伪造。
   */
  childActive?: boolean
  /**
   * R17-A2：根**当前 run** 的有效终态（`cancelled` / `failed`）；缺省 = 无终态。
   * 由宿主经 `rootTerminalStateFor`（有效事实投影 + 根 run 活跃门）提供，不在此推断。
   */
  rootTerminalState?: SubagentState | null
  /** 子节点状态读取（生产 = 子代理状态机 fail-closed）。 */
  stateOfChild: (id: string) => ClusterStateRead
  arbitrationOf?: (id: string) => ArbitrationOverlay | undefined | null
}

/**
 * 真实宿主装配：`delegatedSessions` → `ClusterTreeVM`。
 *
 * - 仅收 `childSessionId` 非空的条目（无 id 的 block 无法成为可导航节点；显式排除，不伪造 id）；
 * - 父键 = DB 行 `parent_session_id`，缺省挂当前主会话；
 * - 根状态 = `rootStateOf(generating, rootTerminalState)`；子节点 = `stateOfChild`（registry fail-closed）。
 */
export const buildHostClusterTree = ({
  rootSessionId,
  rootInputId,
  delegatedSessions,
  generating,
  childActive = false,
  rootTerminalState = null,
  stateOfChild,
  arbitrationOf: arbitrationOfNode
}: HostClusterTreeInput): ClusterTreeVM =>
  buildClusterTree({
    rootId: rootSessionId,
    rootInputId,
    nodes: delegatedSessions
      .filter((entry) => typeof entry.childSessionId === 'string' && entry.childSessionId !== '')
      .map((entry) => ({
        id: entry.childSessionId as string,
        parentId: entry.child?.parent_session_id ?? rootSessionId,
        displayName: entry.displayName,
        ref: entry.block?.ref ?? null,
        name: entry.child?.name ?? null,
        identity: entry.child ?? entry.block?.subagent ?? { name: entry.displayName }
      })),
    stateOf: (id) =>
      id === rootSessionId ? rootStateOf(generating || childActive, rootTerminalState) : stateOfChild(id),
    arbitrationOf: arbitrationOfNode
  })

/** 真实治理身份读取（已净化；F1b）。 */
export const hostGovernanceIdentityOf = (
  delegatedSessions: readonly DelegatedSessionItem[]
): ((id: string) => unknown) => {
  const map = new Map<string, unknown>()
  for (const entry of delegatedSessions) {
    const id = entry.childSessionId
    if (typeof id !== 'string' || id === '') continue
    const identity = entry.child ?? entry.block?.subagent
    if (identity != null) map.set(id, sanitizeGovernanceIdentity(identity))
  }
  return (id: string) => map.get(id)
}

/** 真实卡片数据源读取（task/decision/anchorPath/created_at；无源字段不入 map）。 */
export const hostDetailOf = (
  delegatedSessions: readonly DelegatedSessionItem[],
  terminalFacts: ClusterTerminalFacts = {}
): ((id: string) => NodeDetailSource | undefined) => {
  const map = new Map<string, NodeDetailSource>()
  for (const entry of delegatedSessions) {
    const id = entry.childSessionId
    if (typeof id !== 'string' || id === '') continue
    const fact = terminalFacts[id]
    const rawDecision = entry.block?.decision ?? null
    // R8 P：终止摘要以**文本形态**识别（块侧回执不一定与 fact 生成的摘要逐字相等）。
    // 有 fact：隐藏 decision，由终止事实提供摘要；无 fact：保留回执原文，来源标 termination，
    // 让 NodeDetailCard/reportSourceModel 显示为「终止摘要」而不是「委派块真实投递」。
    const decisionIsTerminationSummary = Boolean(
      rawDecision && (rawDecision === (fact ? terminalFactText(fact) : '') || isTerminationSummaryText(rawDecision))
    )
    // R8 P：权威/运行态状态戳（含 run 重激活）无论是否有 fact 都不是真实汇报。
    const decisionIsAuthorityStatus = isAuthorityStatusText(rawDecision)
    // R8 E3：协调器补写的通用对账文案不是子代理真实汇报（不得冒充 real/block）。
    const decisionIsGeneric = isCoordinatorReconciliationText(rawDecision)
    const decisionHidden =
      decisionIsAuthorityStatus ||
      decisionIsGeneric ||
      (Boolean(fact) && decisionIsTerminationSummary)
    map.set(id, {
      task: entry.block?.task ?? null,
      decision: decisionHidden ? null : rawDecision,
      // 真实 block 汇报保留（即使同一 child 已有终止事实）；终止摘要/通用对账/陈旧权威
      // 不得标成 block（R7 终止语义：真实汇报优先，终止原因独立展示）。
      decisionSource: decisionIsTerminationSummary
        ? 'termination'
        : rawDecision && !decisionHidden
          ? 'block'
          : undefined,
      anchorPath: entry.block?.anchorPath ?? null,
      createdAt: entry.child?.created_at ?? null,
      termination: fact ? { reason: fact.note ?? null, reasonCode: fact.reasonCode ?? null } : null
    })
  }
  return (id: string) => map.get(id)
}

// ============ 入口接线（默认导出；AgentNavbar 唯一挂点） ============

/**
 * O9（F02-DEEP3，2026-11-09）：面板 open 态跨 reload 恢复。
 *
 * 背景（DEEP2 reload 归因）：重载后面板 open 态复位 false，`ensure_panel_open` 需重新点开
 * ≈0.74–0.82s。用 sessionStorage 记住本标签页的 open 态：reload 后若此前打开则直接恢复。
 * 纯渲染层私面；异常/SSR（sessionStorage 不可用）一律 fail-safe 回默认 false。
 */
const CLUSTER_PANEL_OPEN_KEY = 'eureka.cluster.panel.open'

const readClusterPanelOpen = (): boolean => {
  try {
    if (typeof sessionStorage === 'undefined') return false
    return sessionStorage.getItem(CLUSTER_PANEL_OPEN_KEY) === 'true'
  } catch {
    return false
  }
}

const writeClusterPanelOpen = (open: boolean): void => {
  try {
    if (typeof sessionStorage === 'undefined') return
    sessionStorage.setItem(CLUSTER_PANEL_OPEN_KEY, open ? 'true' : 'false')
  } catch {
    /* storage 不可用：不阻断 UI */
  }
}

/** 测试隔离：清空持久化的面板 open 态。 */
export const resetClusterPanelOpen = (): void => {
  try {
    if (typeof sessionStorage !== 'undefined') sessionStorage.removeItem(CLUSTER_PANEL_OPEN_KEY)
  } catch {
    /* ignore */
  }
}

export interface ClusterTreeEntryProps {
  /**
   * 活跃阈值（over-threshold：running >= threshold）。
   * 默认 = WP-A `CLUSTER_ACTIVITY_DEFAULT_THRESHOLD`；**具体值为 `[V]` 待人类坐签③**。
   */
  threshold?: number
}

/**
 * 活动面轻量统计：只填充 `running`（`clusterActivity` 唯一消费字段）。
 * 其余桶置 0 = 「本面未知」占位，**不用于展示/判定**；完整统计由面板 host 的
 * `buildClusterTree` 提供。运行计数的范围 = 状态机注册表全量（见变更档风险登记）。
 */
const activityStatsOfRunning = (running: number): ClusterStats => ({
  total: running,
  running,
  blocked: 0,
  requested: 0,
  completed: 0,
  terminated: 0,
  unknown: 0
})

/**
 * R11-P5：窄化订阅臂的恒定占位快照（冻结、永不变引用）。入口在 `entryNarrow=ON` 时用它替换
 * messages/messageBlocks 原始快照 ⇒ `useSyncExternalStore` 永不因这两片 store 变化重渲染入口。
 * 不得把真实数据写进该对象（只作引用占位；证据判定走 `getNarrowEvidence` 布尔快照）。
 */
const NARROW_STORE_SLICE = Object.freeze({}) as never

const useClusterActivity = (
  threshold: number,
  delegatedSessions: DelegatedSessionItem[],
  terminalFacts: Record<string, { state: string; endedAt: string }>
): ClusterActivityResult => {
  // 入口呼吸只反映**当前会话**的委派运行态；全量 registry 会把其他会话的运行子代理
  // 也算进来，导致当前会话终止后按钮仍永远呼吸（R5 第二轮人类反馈 #4）。
  const [stateTick, setStateTick] = useState(0)
  useEffect(() => subscribeSubagentState(() => setStateTick((v) => v + 1)), [])
  const running = useMemo(
    () =>
      delegatedSessions.filter((entry) => {
        const id = entry.childSessionId
        if (typeof id !== 'string' || id === '') return false
        if (terminalFacts[id]) return false
        return subagentStateRegistry.has(id) && projectSubagentState(id).isRunning
      }).length,
    [delegatedSessions, stateTick, terminalFacts]
  )
  return useMemo(() => clusterActivity(activityStatsOfRunning(running), threshold), [running, threshold])
}

/** r6：optimistic 真实节点占位的受控清理上限（真实 delegated session 到达即去重替换）。 */
const OPTIMISTIC_CHILD_MAX_MS = 3000

const ClusterTreeEntry = ({ threshold = CLUSTER_ACTIVITY_DEFAULT_THRESHOLD }: ClusterTreeEntryProps) => {
  const [open, setOpen] = useState<boolean>(readClusterPanelOpen)
  const { chat } = useRuntime()
  const agentId = chat.activeAgentId
  const rootSessionId = agentId ? (chat.activeSessionIdMap[agentId] ?? null) : null
  const { delegatedSessions } = useDelegatedSessions(agentId)
  const terminalFacts = useClusterTerminalFacts(rootSessionId)
  const activity = useClusterActivity(threshold, delegatedSessions, terminalFacts)
  // R9：intent ghost 旁听桥常驻入口（面板关闭不卸载 ⇒ ghost 继续计时，重开不丢状态）。
  const { ghosts, pendingIntents, kernelToCherryId, lastProgressAt } = useClusterIntentBridge(rootSessionId)

  // r6（人类裁决 B）：start 帧同 commit 注入真实节点。
  // ghost 的 intentKey 记录 child kernel；start 帧把 childKernel → childCherry 写入
  // `kernelToCherryId`（与 ghost 删除同一状态更新）。入口据此在同一 render 注入
  // optimistic delegated child ⇒ `buildHostClusterTree` 立刻产出真实节点（设计 §5.4）。
  const childKernelsRef = useRef<Set<string>>(new Set())
  // r7：render 期同步记录（不再依赖 effect）——保证 start 帧与 ghost 同 commit 时
  // optimistic 真实节点注入不会因 effect 尚未执行而丢失。
  for (const ghost of ghosts) {
    const childKernel = childKernelOfIntentKey(ghost.intentKey)
    if (childKernel) childKernelsRef.current.add(childKernel)
  }
  const optimisticCancelledRef = useRef<Set<string>>(new Set())
  const [optimisticTick, setOptimisticTick] = useState(0)
  const optimisticChildren = useMemo<DelegatedSessionItem[]>(() => {
    const out: DelegatedSessionItem[] = []
    const known = new Set<string>()
    for (const entry of delegatedSessions) {
      if (typeof entry.childSessionId === 'string' && entry.childSessionId !== '') {
        known.add(entry.childSessionId)
      }
    }
    for (const childKernel of childKernelsRef.current) {
      const childSessionId = kernelToCherryId.get(childKernel)
      if (!childSessionId || known.has(childSessionId)) continue
      if (optimisticCancelledRef.current.has(childSessionId)) continue
      out.push({
        key: childSessionId,
        childSessionId,
        origin: 'block',
        displayName: '接入中',
        child: null,
        block: null,
        unattributed: false
      })
    }
    return out
    // optimisticTick：3s 未确认后受控清理；kernelToCherryId/ghosts 变化驱动重算。
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [delegatedSessions, ghosts, kernelToCherryId, optimisticTick])
  useEffect(() => {
    if (optimisticChildren.length === 0) return undefined
    const timer = setTimeout(() => {
      for (const entry of optimisticChildren) {
        if (entry.childSessionId) optimisticCancelledRef.current.add(entry.childSessionId)
      }
      setOptimisticTick((value) => value + 1)
    }, OPTIMISTIC_CHILD_MAX_MS)
    return () => clearTimeout(timer)
  }, [optimisticChildren])

  // R9-1：根回合真实活跃源（topic loading / isTopicRunning；与输入栏停止钮同源）。
  // `runtime.generating` 在 agents 会话从不置 true（V2a 根因），不得再作为相位输入。
  const rootTurnActive = useClusterRootTurnActive(rootSessionId)

  // R9 根相位：事件驱动（禁计时器）。根活跃口径与面板宿主同源（F1a：子代理在跑 = 父回合仍在）。
  const rootActive = rootTurnActive || activity.running > 0
  const rootTurn = useRootTurnMeta(rootSessionId, rootActive)

  // R17-A2：根回合起点 = 根 run 的新证据（**常驻入口记录**，面板关闭期间也生效）。
  // 新回合起点严格晚于旧终态 fact 的 endedAt 时，`noteRunStartEvidence` 会把旧 fact 标
  // superseded（历史保留）⇒ 旧 run 的终态不再压制新 run 的 `data-state`；同回合
  //（起点 <= endedAt）不触发，不误作废旧 fact。
  useEffect(() => {
    if (!rootSessionId || !rootTurn.startedAt) return
    const startedMs = Date.parse(rootTurn.startedAt)
    if (Number.isFinite(startedMs)) noteRunStartEvidence(rootSessionId, startedMs, 'root-turn')
  }, [rootSessionId, rootTurn.startedAt])
  // r7（相位单源）：assistantText 证据门控 = 当前回合 assistant 文本非空 +
  // `endedAt >= turnStartAtMs`；不再以「assistant 消息壳存在」单独成立。
  // R11-P5：`entryNarrow` = ON 时不再直接订阅整片 messages/messageBlocks（返回冻结占位，引用恒定
  // ⇒ 流式块更新不再触发入口重渲染/面板级联），证据改由布尔快照 `narrowEvidence` 订阅；
  // OFF = 逐字保留 R10 旧路径（两片原始快照 + useMemo 扫描），供同实例 A/B。
  const entryNarrow = isEntryNarrowSubscriptionEnabled()
  const getMessagesSnapshot = useCallback(
    () => (entryNarrow ? NARROW_STORE_SLICE : store.getState().messages),
    [entryNarrow]
  )
  const getBlocksSnapshot = useCallback(
    () => (entryNarrow ? NARROW_STORE_SLICE : store.getState().messageBlocks),
    [entryNarrow]
  )
  const messagesState = useSyncExternalStore(store.subscribe, getMessagesSnapshot, getMessagesSnapshot)
  const blocksState = useSyncExternalStore(store.subscribe, getBlocksSnapshot, getBlocksSnapshot)
  const turnStartAtMs = useMemo(() => {
    if (!rootTurn.startedAt) return null
    const parsed = Date.parse(rootTurn.startedAt)
    return Number.isFinite(parsed) ? parsed : null
  }, [rootTurn.startedAt])
  // R9-1：进展必须是**本回合**的（lastProgressAt 为会话级时间戳，按回合起点裁剪）。
  // 旧实现直接吃会话级 rootActivity ⇒ 第二个回合永远 hasProgress=true，preparing 被吞。
  const hasTurnProgress = useMemo(() => {
    if (lastProgressAt === null || turnStartAtMs === null) return false
    return lastProgressAt >= turnStartAtMs
  }, [lastProgressAt, turnStartAtMs])
  // R11-P5：布尔快照（原语 ⇒ 值不变时 React 直接 bail out）。计算口径见 `computeAssistantTextEvidence`。
  const getNarrowEvidence = useCallback((): boolean => {
    if (!entryNarrow) return false
    const state = store.getState()
    return computeAssistantTextEvidence({
      rootSessionId,
      turnStartAtMs,
      turnEndedAt: rootTurn.endedAt,
      boundaries: rootTurn.boundaries,
      messages: state.messages,
      blocks: state.messageBlocks
    })
  }, [entryNarrow, rootSessionId, rootTurn.boundaries, rootTurn.endedAt, turnStartAtMs])
  const narrowEvidence = useSyncExternalStore(store.subscribe, getNarrowEvidence, () => false)
  const assistantTextEvidence = useMemo(() => {
    if (entryNarrow) return narrowEvidence
    return computeAssistantTextEvidence({
      rootSessionId,
      turnStartAtMs,
      turnEndedAt: rootTurn.endedAt,
      boundaries: rootTurn.boundaries,
      messages: messagesState,
      blocks: blocksState
    })
  }, [
    blocksState,
    entryNarrow,
    messagesState,
    narrowEvidence,
    rootSessionId,
    rootTurn.boundaries,
    rootTurn.endedAt,
    turnStartAtMs
  ])
  const progressEvidence = useMemo<ProgressEvidence>(
    () => ({ assistantText: assistantTextEvidence }),
    [assistantTextEvidence]
  )
  // 仅“本回合新建”的委派节点算进展；历史回合节点不得让根相位一启动就 working。
  const currentTurnChildCount = useMemo(() => {
    const startMs = rootTurn.startedAt ? Date.parse(rootTurn.startedAt) : Number.NaN
    if (!Number.isFinite(startMs)) return 0
    return delegatedSessions.filter((entry) => {
      const raw = entry.child?.created_at ?? entry.block?.createdAt ?? null
      const createdMs = raw ? Date.parse(raw) : Number.NaN
      return Number.isFinite(createdMs) && createdMs >= startMs
    }).length
  }, [delegatedSessions, rootTurn.startedAt])
  // R9-1 修正（G-T2b P1-7）：相位生成态只认**本回合仍在跑**的子节点。
  // 「本回合曾有子节点」是进度证据，但不是活跃证据——回合结束后不得把 chip 永远钉在 working
  // （CP-V §2.1 退出规则：`generating=false` 且**无活动**子节点 ⇒ idle）。
  const [stateTick, setStateTick] = useState(0)
  useEffect(() => subscribeSubagentState(() => setStateTick((v) => v + 1)), [])
  const currentTurnRunningChildCount = useMemo(() => {
    const startMs = rootTurn.startedAt ? Date.parse(rootTurn.startedAt) : Number.NaN
    if (!Number.isFinite(startMs)) return 0
    return delegatedSessions.filter((entry) => {
      const id = entry.childSessionId
      if (typeof id !== 'string' || id === '') return false
      const raw = entry.child?.created_at ?? entry.block?.createdAt ?? null
      const createdMs = raw ? Date.parse(raw) : Number.NaN
      if (!Number.isFinite(createdMs) || createdMs < startMs) return false
      if (terminalFacts[id]) return false
      return subagentStateRegistry.has(id) && projectSubagentState(id).isRunning
    }).length
  }, [delegatedSessions, rootTurn.startedAt, stateTick, terminalFacts])
  // R9-1：进展必须是**本回合**的（lastProgressAt 为会话级时间戳，按回合起点裁剪）。
  // 旧实现直接吃会话级 rootActivity ⇒ 第二个回合永远 hasProgress=true，preparing 被吞。
  // 相位生成态只认「本回合」：历史 running 子会话不得把根相位长期钉在 working；
  // 且必须有**活动**证据（loading / 本回合 running 子节点 / pending intent），
  // 本回合“曾有但已结束”的子节点不再把相位钉住（G-T2b P1-7）。
  // r8：reload（turnStartAtMs=null）+ 根回合活跃 ⇒ working（不得落 idle）；
  // running child / pending intent 仍是独立活跃证据。
  const generatingForPhase = deriveGeneratingForPhase({
    turnStartAtMs,
    rootTurnActive,
    runningChildren: currentTurnRunningChildCount,
    pendingIntents,
    // f39 T13：子树活动（本宿主可见的直接/当前运行子节点）⇒ 父等待后代 = 生成中。
    // 权威 cherry `subtreeActivity` 接入后由同一输入替换（W3 已预留接口）。
    subtreeActive: currentTurnRunningChildCount > 0
  })
  const rootPhase = useMemo(
    () =>
      deriveRootPhase({
        generating: generatingForPhase,
        turnStartAtMs,
        // r8：assistantText 接入 hasProgress（纯文本回合：文本已产出 ⇒ working）。
        hasProgress:
          hasTurnProgress ||
          currentTurnChildCount > 0 ||
          (rootTurn.toolCount ?? 0) > 0 ||
          assistantTextEvidence,
        hasPendingIntent: pendingIntents > 0,
        restored: false
      }),
    [
      assistantTextEvidence,
      currentTurnChildCount,
      generatingForPhase,
      hasTurnProgress,
      pendingIntents,
      rootTurn.toolCount,
      turnStartAtMs
    ]
  )

  const tip = rootSessionId
    ? `集群树 · 当前会话 ${delegatedSessions.length} 个委派节点 · ${activity.running} 运行${open ? ' · 面板已打开' : ''}`
    : '集群树 · 当前没有活动会话'
  const triggerRef = useRef<HTMLButtonElement | null>(null)
  const handleToggle = useCallback(() => {
    setOpen((v) => {
      const next = !v
      writeClusterPanelOpen(next)
      return next
    })
  }, [])
  // 关闭 = 复位全屏态（尺寸不残留）+ 焦点归还入口按钮（blackbox 缺此能力，生产补上）。
  const handleClose = useCallback(() => {
    setOpen(false)
    writeClusterPanelOpen(false)
    setClusterFs(false)
    if (typeof requestAnimationFrame === 'function') {
      requestAnimationFrame(() => triggerRef.current?.focus())
    } else {
      triggerRef.current?.focus()
    }
  }, [])

  // B6：入口常驻期间持续吸收仲裁事件（面板未开也不丢一次性 terminated）；卸载即退订。
  useEffect(() => subscribeWindowArbitration(), [])

  return (
    <>
      <ClusterTreeTrigger
        buttonRef={triggerRef}
        active={activity.active}
        open={open}
        onToggle={handleToggle}
        tip={tip}
        phase={rootPhase}
        pendingIntents={pendingIntents}
      />
      {/* 面板仅在打开时挂载：避免常驻重复拉取委派子树（呼吸只用轻量运行计数）。
          2B：渲染崩溃只葬送面板（tombstone + 重试/关闭），不炸整页。
          R9：相位 / ghost / 核→cherry 映射由入口（常驻）持有，开关面板不重建。 */}
      {open ? (
        <ClusterPanelErrorBoundary onClose={handleClose}>
          <ClusterTreePanelHost
            onClose={handleClose}
            rootTurnActive={rootTurnActive}
            rootPhase={rootPhase}
            progressEvidence={progressEvidence}
            optimisticChildren={optimisticChildren}
            intentGhosts={ghosts}
            pendingIntents={pendingIntents}
            kernelToCherryId={kernelToCherryId}
          />
        </ClusterPanelErrorBoundary>
      ) : null}
    </>
  )
}

/**
 * F34-R13 N++ 开关（`__eureka_r13_nplus`）。R15.5g（2026-11-19 人类裁决 B）：**默认 ON**；
 * 显式 `false` 仍可回滚到旧行为。
 *
 * 与模块12（`ClusterTreeCanvas.isR13NPlusEnabled`）读**同一个** global flag；
 * 纪律同 `f02OptimizationSwitches`：不缓存、每次现读，可在线切换 A/B 臂。
 */
const isR13NPlusEnabled = (): boolean => {
  try {
    const value = (globalThis as unknown as Record<string, unknown>).__eureka_r13_nplus
    return typeof value === 'boolean' ? value : true
  } catch {
    return true
  }
}

/**
 * P5（2026-11-22）：详情通道分流开关（默认 ON；显式 `false` = 逐字旧行为）。
 * 只延迟 `detailOf` / `childDetailWithTerminal`；`vm` / `layout` / `actions` / `selectedId` 不动。
 * 与 `isR13NPlusEnabled` 同纪律：每次现读，可在线 A/B。
 */
const isP5DetailDeferEnabled = (): boolean => {
  try {
    return (globalThis as unknown as Record<string, unknown>).__eureka_p5_detail_defer !== false
  } catch {
    return true
  }
}

/** N++ 稳定导航回调的「最新上下文」读数（ref 持有；OFF 路径直接传当前 render 值）。 */
interface NavigateCtx {
  vm: ClusterTreeVM | null
  sessionIdOf: (nodeId: string) => string
  onClose?: () => void
}

/**
 * P5 叶 G：把宿主 `ClusterTerminalFacts` 投影为模块12 per-node 事实 store 的形状。
 *
 * - 只投影**带 terminalId 的有效事实**（V2 通道）；legacy / 无 id 事实保持 VM 通路，
 *   不伪造 terminalId、不改变既有显示。
 * - `confirmed/integrity/source` 是事实进入本 hook 前已通过的同一冻结门（有效事实 =
 *   confirmed + verified + kernel）；此处只做形状投影，不重新判定。
 */
const toNodeFacts = (facts: ClusterTerminalFacts): Record<string, IsTerminalFact> => {
  const out: Record<string, IsTerminalFact> = {}
  for (const [id, fact] of Object.entries(facts)) {
    const terminalId = (fact as { terminalId?: unknown }).terminalId
    if (typeof terminalId !== 'string' || terminalId === '') continue
    out[id] = {
      confirmed: true,
      terminalId,
      integrity: 'verified',
      source: 'kernel',
      terminalState: fact.state
    }
  }
  return out
}

interface ClusterTreePanelHostProps {
  onClose: () => void
  /** R9-1：根回合真实活跃源（topic loading）；面板宿主与入口同源。 */
  rootTurnActive: boolean
  rootPhase: RootPhase
  /** r6：宿主进度证据（`assistantText` 供源）。 */
  progressEvidence?: ProgressEvidence
  /** r6：start 帧同 commit 注入的 optimistic 真实节点（真实 delegated session 到达后去重）。 */
  optimisticChildren?: readonly DelegatedSessionItem[]
  intentGhosts: readonly IntentGhostVM[]
  pendingIntents: number
  kernelToCherryId: KernelToCherryIdMap
}

/** 面板宿主：打开时才执行数据装配（A 模型/布局 + D 动作 + I4 导航）。 */
const ClusterTreePanelHost = ({
  onClose,
  rootTurnActive,
  rootPhase,
  progressEvidence,
  optimisticChildren,
  intentGhosts,
  pendingIntents,
  kernelToCherryId
}: ClusterTreePanelHostProps) => {
  // F02-R11 插桩：render 体起止（只读、默认 OFF）。与既有 store_pre/store_post/commit 一起
  // 把 `store→commit` 拆成「调度等待（store_post→render_start）/ render 体（render_start→render_end）
  // / commit 收尾（render_end→commit）」；无 mark 时探针记 null，不填 0。
  const r11TermId = f02TermId()
  if (r11TermId) f02Mark('render_start', r11TermId)
  const { chat } = useRuntime()
  const agentId = chat.activeAgentId
  const rootSessionId = agentId ? (chat.activeSessionIdMap[agentId] ?? null) : null
  // R3-1（H3=D）：根用户输入 id 取自当前会话最后一条 user 消息（真实来源；缺省 null → unassigned）。
  const rootInputId = useRootInputId(rootSessionId)
  const { delegatedSessions } = useDelegatedSessions(agentId)
  const actions = useClusterTreeActions(rootSessionId ?? '')
  // R1: selection is lifted; the host hook reads child detail and passes it down.
  const [selectedId, setSelectedId] = useState<string | null>(null)

  // F34-R13 N++（`__eureka_r13_nplus`，R15.5g 起默认 ON）：vm 稳定化 / 布局按结构键 / 回调身份稳定。
  // 开关现读，ON 与 OFF 在同一实例上可切换（CDP A/B 臂）。
  const nplus = isR13NPlusEnabled()
  /** 上一版已稳定化的 VM（仅 N++ ON 时参与节点对象复用；OFF 不读写行为面）。 */
  const prevVmRef = useRef<ClusterTreeVM | null>(null)

  // R5 UX：**默认紧凑浮窗**（760 × min(86vh,900px)），不再"打开即全屏"。
  // 最大化是显式动作（顶栏单钮）；卸载时只清残留标记，不残留到其它场景。
  useEffect(() => () => setClusterFs(false), [])

  // R4-8 / R5 F1：真实身份（`ChildSessionEntity` 优先，block 载荷兜底）+ 真实数据源。
  // 治理分类只由 `governanceFamilyOf(净化后的 identity)` 决定；`sanitizeGovernanceIdentity`
  // 删除「task 行 name 被当成 governance_type」的历史污染（F1b 根因），不猜 displayName/role。
  const terminalFacts = useClusterTerminalFacts(rootSessionId)
  // P5 叶 G：per-node facts external store（默认 ON；`__eureka_p5_node_facts_store=false` 回滚）。
  // facts 变化只写 diff；节点 / rail / 标签按 id 订阅，Canvas 不因 facts 整树重渲染。
  useLayoutEffect(() => {
    if (!isNodeFactsStoreEnabled()) return
    setNodeFacts(toNodeFacts(terminalFacts))
  }, [terminalFacts])
  // R9-3：节点身份恒为 `childSessionId`（instanceId 只作注记，不进 node id）；
  // 故身份/详情读取直接用节点 id（单一 id 空间），呈现 id 解析器见 `sessionIdOf`（动作/导航）。
  const identityOf = useMemo(() => hostGovernanceIdentityOf(delegatedSessions), [delegatedSessions])
  const detailOf = useMemo(
    () => hostDetailOf(delegatedSessions, terminalFacts),
    [delegatedSessions, terminalFacts]
  )
  // f27 A+C（2026-10-21）：动作收据纠正 registry 后触发 VM 重建（不再依赖偶发事件）。
  const [stateTick, setStateTick] = useState(0)
  useEffect(() => subscribeSubagentState(() => setStateTick((v) => v + 1)), [])

  // R5 第二轮：终止事实是宿主内更高优先级的 UI 投影事实。
  // 主进程 record 已确认后发事件；后续 stale/unknown 事件不得把节点回写成 running。
  // 事实按父会话分桶持久化，避免切换会话时串显；同 id 取更早的 confirmedAt（单调，不可被后写推后）。

  // B6：面板挂载期间订阅仲裁事件（window 通道 + 本地 registry 变更都触发重算）。
  const [arbitrationTick, setArbitrationTick] = useState(0)
  useEffect(() => subscribeWindowArbitration(), [])
  useEffect(() => subscribeArbitration(() => setArbitrationTick((v) => v + 1)), [])

  // F1a：子代理仍在跑 ⇒ 父回合仍在等待（`runtime.generating` 在 task 等待期可能为 false）。
  const childActive = useMemo(
    () =>
      delegatedSessions.some((entry) => {
        const id = entry.childSessionId
        if (typeof id !== 'string' || id === '') return false
        if (terminalFacts[id]) return false
        return subagentStateRegistry.has(id) && projectSubagentState(id).isRunning
      }),
    [delegatedSessions, stateTick, terminalFacts]
  )

  // R5 第二批 #8：根回合真实 meta（最后一条非续接 user → 最后 assistant / 工具块计数）。
  // 子代理仍在跑 ⇒ 父回合仍在继续（与根状态口径同源）；running 时 hook 内部 1s tick。
  const rootActive = rootTurnActive || childActive
  const rootTurn = useRootTurnMeta(rootSessionId, rootActive)

  // R17-BLOCK-PRE（2026-11-20）：停止点击瞬间登记了根「终止意图」（AgentSessionInputbar）。
  // 该意图在场 ⇒ 集群树根投影为 running（而不是 `rootStateOf(false,null)` 的 succeeded 缺省枝），
  // 直到 root 终态事实到达由 `rootTerminalState` 压过。语义纠正 + 少一次中间整面板提交。
  // 清除责任在**发起侧**（新回合发送时清，避免 TTL 内误挡下一回合的结束翻转）与 TTL 到期；
  // 本投影层不写意图（避免与点击同 tick 的同步重渲染竞争，把刚登记的意图误清）。
  const rootStopIntent = useSubagentStopIntent(rootSessionId)

  // R9-3：跨回合 usage（直接子 task block `task_id`；object + JSON 字符串双形态）。
  // 当前回合复用的旧 child 需要**加回当前树**（nodeId 仍 = childSessionId；instanceId 只作注记）。
  const usageChildren = useMemo(() => {
    const list: Array<{ childSessionId: string; createdAtMs: number | null; kernelSessionId: string | null }> = []
    for (const entry of delegatedSessions) {
      const id = entry.childSessionId
      if (typeof id !== 'string' || id === '') continue
      const createdMs = entry.child?.created_at ? Date.parse(entry.child.created_at) : Number.NaN
      // F39-LIVE-1：task tool block 的 task_id 常为核 id（ses_*）；携带 cherry→kernel 映射，
      // 由 usage 规划层归一回 childSessionId（节点身份仍恒为 session）。
      const kernelSessionId =
        typeof entry.child?.agent_session_id === 'string' && entry.child.agent_session_id.trim() !== ''
          ? entry.child.agent_session_id
          : null
      list.push({
        childSessionId: id,
        createdAtMs: Number.isFinite(createdMs) ? createdMs : null,
        kernelSessionId
      })
    }
    return list
  }, [delegatedSessions])
  const usage = useClusterUsageInstances({
    rootSessionId,
    boundaries: rootTurn.boundaries,
    children: usageChildren
  })
  // 节点 → 真实 child 会话 id 的唯一解析器（防御：实例/呈现 id 永不下传到动作层）。
  const sessionIdOf = useCallback(
    (nodeId: string): string => usage.annotations[nodeId]?.sessionId ?? nodeId,
    [usage.annotations]
  )

  // R9-3：终止一律按真实 childSessionId（呈现 id 不下传；单一解析入口）。
  const resolvedActions = useMemo<ClusterTreeActions>(
    () => ({
      terminateNode: (id, scope, options) => actions.terminateNode(sessionIdOf(id), scope, options)
    }),
    [actions, sessionIdOf]
  )

  // R5-01 / R5-22：回合时间线 = 消息边界 + `sessions.created_at` 纯重算（无内存 Map）。
  const turnPlan = useMemo<TurnTimelinePlan>(() => {
    const children = delegatedSessions
      .filter(
        (entry): entry is DelegatedSessionItem & { childSessionId: string } =>
          typeof entry.childSessionId === 'string' && entry.childSessionId !== ''
      )
      .map((entry) => ({ id: entry.childSessionId, createdAt: entry.child?.created_at ?? null }))
    return planTurnTimeline(rootTurn.boundaries, children)
  }, [delegatedSessions, rootTurn.boundaries])

  // R5-01：当前树只含当前回合子节点（+ 显式 unassigned）；时间窗不可判定时不过滤（诚实回退）。
  // R9-3：当前回合**复用**的旧 child 必须加回当前树（否则跨回合复用不可见）；nodeId 不变。
  const allowedChildKey = turnPlan.currentWindowKnown
    ? [...currentTreeChildIdSet(turnPlan), ...usage.currentReuseSessionIds].sort().join('\u0000')
    : '*'
  const scopedDelegatedSessions = useMemo(() => {
    if (allowedChildKey === '*') return delegatedSessions
    const allowed = new Set(allowedChildKey === '' ? [] : allowedChildKey.split('\u0000'))
    // F39-LIVE-1：当前树的成员 = 本回合新建节点 + 本回合被显式复用的 child。
    // 不得把「被复用 child 的历史后代」一并塞入当前树：这些节点属于其创建回合，
    // 同时出现在 history 与 currentTurn 会触发 buildTurnArchive 的跨回合交集 fail-loud
    // （archive scene 崩溃）。本回合真实运行的孙辈要么 createdAt 落在本回合窗口
    // （currentChildIds 已收录），要么自身带本回合 usage 复用注记（currentReuseSessionIds）。
    return delegatedSessions.filter((entry) => {
      const id = entry.childSessionId
      if (typeof id !== 'string' || id === '') return true
      return allowed.has(id)
    })
  }, [allowedChildKey, delegatedSessions])
  // r6：optimistic child 是**本回合新 start** 的真实节点，可能尚未进入 turnPlan 时间窗；
  // 在 scoped 结果之后追加（真实 delegated session 到达即按 childSessionId 去重）。
  const scopedWithOptimistic = useMemo(() => {
    if (!optimisticChildren || optimisticChildren.length === 0) return scopedDelegatedSessions
    const known = new Set<string>()
    for (const entry of scopedDelegatedSessions) {
      if (typeof entry.childSessionId === 'string' && entry.childSessionId !== '') known.add(entry.childSessionId)
    }
    const extra = optimisticChildren.filter(
      (entry) => entry.childSessionId !== null && !known.has(entry.childSessionId)
    )
    return extra.length === 0 ? scopedDelegatedSessions : [...scopedDelegatedSessions, ...extra]
  }, [optimisticChildren, scopedDelegatedSessions])

  // 2026-12-09（AH）：本回合「工具 N」聚合——根 + 当前回合全部子代理（含孙辈）本回合工具块数。
  // running 判定与文件内 childActive / workTime 同源（终态事实优先 + 状态机 registry）。
  const turnToolChildren = useMemo<{ id: string; running: boolean }[]>(
    () =>
      scopedWithOptimistic
        .map((entry) => entry.childSessionId)
        .filter((id): id is string => typeof id === 'string' && id !== '')
        .map((id) => ({
          id,
          running: !terminalFacts[id] && subagentStateRegistry.has(id) && projectSubagentState(id).isRunning
        })),
    [scopedWithOptimistic, terminalFacts, stateTick]
  )
  // 本回合起点（rootTurn.startedAt）→ 裁剪线；非法/缺失 ⇒ null（hook 内不加载、不伪造）。
  const turnToolFromMs = useMemo(() => {
    if (!rootTurn.startedAt) return null
    const parsed = Date.parse(rootTurn.startedAt)
    return Number.isFinite(parsed) ? parsed : null
  }, [rootTurn.startedAt])
  // 面板仅在 open 时挂载 ⇒ enabled 恒 true，成本有界；rootCount 由 rootTurn 传入、hook 内合并。
  const turnToolCount = useClusterTurnToolCount({
    enabled: true,
    rootCount: rootTurn.toolCount,
    children: turnToolChildren,
    fromMs: turnToolFromMs
  })

  // f39 W3：子树活动（cherry 聚合）探测 + 缓存。
  // 主进程通道 `agent-session-stream:cluster-subtree-activity` 由 W3 落位；API 缺失 /
  // 探测失败 / 尚未完成 ⇒ 注入显式 unknown（active+activityUnknown；fail-closed），
  // 不发起假探测，也不把缺失当静默。
  const subtreeActivityApi = useMemo(() => {
    const api = (window as { api?: { agentSessionStream?: { clusterSubtreeActivity?: unknown } } }).api
      ?.agentSessionStream?.clusterSubtreeActivity
    return typeof api === 'function'
      ? (api as (sessionId: string) => Promise<SubtreeActivity>)
      : null
  }, [])
  const [subtreeActivities, setSubtreeActivities] = useState<Record<string, SubtreeActivity>>({})
  // f39 W7/T10：探测目标 = 根 + 当前树子节点。成员来自 `scopedWithOptimistic`（**不依赖 vm**），
  // 避免「vm 依赖 stateOfChild 依赖 subtreeActivities」与探测 effect 互相触发形成取数回环。
  // F02-R10 WP2：开关 ON 时跳过「已确认终态且无新 run 证据」的子节点重探（根恒探测）。
  // 判据为纯函数 `shouldProbeSubtreeNode`（依赖有效 terminalFacts / 本回合复用 / 新 run 块，
  // 均**不依赖 vm `subtreeActivities`**，不构成取数回环）。开关 OFF ⇒ 逐字旧行为。
  const subtreeActivityNodeIds = useMemo(() => {
    const ids: string[] = []
    const skipEnabled = isSkipTerminalSubtreeProbeEnabled()
    if (rootSessionId) ids.push(rootSessionId)
    for (const entry of scopedWithOptimistic) {
      const id = entry.childSessionId
      if (typeof id !== 'string' || id === '' || ids.includes(id)) continue
      const probe = shouldProbeSubtreeNode({
        id,
        rootSessionId,
        terminalFacts,
        reuseIntervals: usage.reuseIntervals,
        entries: scopedWithOptimistic,
        enabled: skipEnabled
      })
      if (!probe) {
        f02Mark('probe_skip', id)
        continue
      }
      ids.push(id)
    }
    return ids
  }, [rootSessionId, scopedWithOptimistic, terminalFacts, usage.reuseIntervals])
  // F39-LIVE-3：后代终态可能不被 renderer registry 观测（root 视图不订阅孙频道），
  // `vm` identity 不变时也必须重探。stateTick（状态机版本）+ 有界轮询双触发。
  const [subtreeRefreshTick, setSubtreeRefreshTick] = useState(0)
  useEffect(() => {
    if (!subtreeActivityApi) {
      setSubtreeActivities((prev) => (Object.keys(prev).length === 0 ? prev : {}))
      return
    }
    let cancelled = false
    void Promise.all(
      subtreeActivityNodeIds.map(async (nodeId) => {
        try {
          const activity = await subtreeActivityApi(sessionIdOf(nodeId))
          return [nodeId, activity] as const
        } catch {
          // 查询失败 = fail-closed unknown（不得当成全静默）。
          return [nodeId, unknownSubtreeActivity(sessionIdOf(nodeId))] as const
        }
      })
    ).then((entries) => {
      if (cancelled) return
      const next: Record<string, SubtreeActivity> = {}
      for (const [nodeId, activity] of entries) if (activity) next[nodeId] = activity
      setSubtreeActivities((prev) =>
        subtreeActivityMapEqual(prev, next, new Set(Object.keys(terminalFacts))) ? prev : next
      )
    })
    return () => {
      cancelled = true
    }
  }, [sessionIdOf, stateTick, subtreeActivityApi, subtreeRefreshTick, subtreeActivityNodeIds, terminalFacts])

  // 有界重探：仅在仍有 active/unknown 子树时运行；全静默 / 面板卸载即停。
  const subtreeHasActive = useMemo(
    () =>
      Object.values(subtreeActivities).some(
        (activity) => activity?.active === true || activity?.activityUnknown === true
      ),
    [subtreeActivities]
  )
  useEffect(() => {
    if (!subtreeHasActive) return
    const timer = window.setInterval(() => setSubtreeRefreshTick((value) => value + 1), 1500)
    return () => window.clearInterval(timer)
  }, [subtreeHasActive])

  // f39 W8/T10：观测到被复用 child 的**新 run**（子树活动里其自身 run 处于活动段）⇒
  // 以本回合 usage 起点作新 run 起点证据，并记录**主进程投影的 runId**
  // （主进程 `runIncarnations` 同源；renderer 不再合成 `run:<sid>:<atMs>:1`），
  // supersede 旧 terminal fact（旧记录留在 history，不删除）。
  // 这样旧 fact 不再压制该 child 的新 run；`data-state` 由 `stateOfChild` 投影为 running。
  useEffect(() => {
    for (const [nodeId, activity] of Object.entries(subtreeActivities)) {
      const sessionId = sessionIdOf(nodeId)
      const own = activity?.runningRuns?.find((run) => run?.sessionId === sessionId)
      if (!own) continue
      const startMs = usage.reuseIntervals[sessionId]?.firstSeenAt
      if (typeof startMs === 'number' && Number.isFinite(startMs)) {
        noteRunStartEvidence(sessionId, startMs, 'reuse-run-start')
      }
      if (typeof own.runId === 'string' && own.runId !== '') {
        noteRunIdEvidence(sessionId, own.runId, 'new-run')
      }
    }
  }, [sessionIdOf, subtreeActivities, usage.reuseIntervals])

  // f39 W7/T10：当前树节点状态 = 子树活动里的**自身活动 run** 优先（续接重激活 ⇒ running）；
  // 否则回退终止事实 / registry（旧 run 终态）。
  // 历史快照用 `stateOfChildStatic`：不得被「当前仍在跑的新 run」改写（T11 保留 turn1 旧终态）。
  const stateOfChildStatic = useCallback(
    (id: string) =>
      terminalFacts[id]?.state ??
      (subagentStateRegistry.has(id) ? projectSubagentState(id).state : 'unknown'),
    [stateTick, terminalFacts]
  )
  const stateOfChild = useCallback(
    (id: string) => {
      // N13：终态优先门——已确认终态不得被 stale 子树活动快照压回 running（详见 domain/state
      // `runStateFromOwnActivityGuarded`）。无确认终态事实时行为与旧实现逐字一致。
      const staticState = stateOfChildStatic(id)
      const fact = terminalFacts[id]
      return (
        runStateFromOwnActivityGuarded(sessionIdOf(id), subtreeActivities[id], {
          staticState,
          terminalEndedAt: fact?.endedAt ?? null,
          terminalRunId: fact?.runId ?? null
        }) ?? staticState
      )
    },
    [sessionIdOf, stateOfChildStatic, subtreeActivities, terminalFacts]
  )
  // f27 R5 人类第 7 条：工时与「耗时」共用同一时间基准。
  // 不在此处取 Date.now()（stateTick 事件驱动会带来不规则基准 ⇒ 工时跳变）；
  // 改由 rootTurn 的 startedAt + turnMs 推导当前墙钟（running 时 = hook 的 1s tick）。
  const turnNowMs = useMemo(() => {
    if (rootTurn.startedAt === null || rootTurn.turnMs === null) return null
    const startMs = Date.parse(rootTurn.startedAt)
    return Number.isFinite(startMs) ? startMs + rootTurn.turnMs : null
  }, [rootTurn.startedAt, rootTurn.turnMs])

  // R5-17：工时 = 根当前回合耗时 + 当前回合有效子代理工时之和。
  // 子代理结束时间 = `sessions.updated_at`；running 子代理 = 与「耗时」同一 now；无源不估算。
  // 无有效子工时（无子节点 / 子节点工时合计 0）⇒ null，HUD 整项省略（不与「耗时」重复）。
  const workTimeMs = useMemo(() => {
    const currentIds = new Set(turnPlan.currentChildIds)
    const entries = turnPlan.currentWindowKnown
      ? delegatedSessions.filter(
          (entry) => typeof entry.childSessionId === 'string' && currentIds.has(entry.childSessionId)
        )
      : delegatedSessions.filter(
          (entry) => typeof entry.childSessionId === 'string' && entry.childSessionId !== ''
        )
    const children = entries.flatMap((entry) => {
      const id = entry.childSessionId as string
      const fact = terminalFacts[id]
      const running = fact ? false : subagentStateRegistry.has(id) && projectSubagentState(id).isRunning
      // R9-3：当前回合复用实例的工时 = usage 区间或 null。
      // **不得**用旧 created_at 硬算；区间不可判定 ⇒ 从聚合剔除（不伪 0）。
      const reuse = usage.reuseIntervals[id]
      if (reuse) {
        if (
          typeof reuse.workTimeMs !== 'number' ||
          !Number.isFinite(reuse.workTimeMs) ||
          typeof reuse.firstSeenAt !== 'number' ||
          !Number.isFinite(reuse.firstSeenAt)
        ) {
          return []
        }
        return [
          {
            startedAt: new Date(reuse.firstSeenAt).toISOString(),
            endedAt: new Date(reuse.firstSeenAt + reuse.workTimeMs).toISOString(),
            running: false
          }
        ]
      }
      return [
        {
          // DB 行优先；block-only 子会话用消息块的真实时间戳兜底（不伪造）。
          startedAt: entry.child?.created_at ?? entry.block?.createdAt ?? null,
          // 已确认终止：以 record.confirmedAt 冻结子会话工时，不再随 now 累加。
          endedAt: fact?.endedAt ?? entry.child?.updated_at ?? entry.block?.updatedAt ?? null,
          running
        }
      ]
    })
    return computeTurnWorkTimeMs({
      rootElapsedMs: rootTurn.turnMs,
      children,
      now: turnNowMs ?? undefined
    })
  }, [delegatedSessions, rootTurn.turnMs, stateTick, terminalFacts, turnNowMs, turnPlan, usage.reuseIntervals])

  const turnView = useMemo<ClusterTreeTurnMeta>(
    () => ({
      start: formatClock(rootTurn.startedAt),
      duration: formatDuration(rootTurn.turnMs),
      work: formatDuration(workTimeMs),
      // 2026-12-09（AH）：工具数 = 根 + 当前回合全部子代理（含孙辈）本回合工具块数。
      // 由 useClusterTurnToolCount 合并；rootTurn.toolCount===null（无回合）⇒ total===null ⇒ 顶栏整项省略。
      tools: turnToolCount.total,
      // R5-01：显式 unassigned 计数（不进当前树；机判锚暴露，不伪造归属）。
      unassigned: turnPlan.currentWindowKnown ? turnPlan.unassignedChildIds.length : null
    }),
    [rootTurn, turnPlan, workTimeMs, turnToolCount]
  )

  const vm = useMemo(() => {
    if (!rootSessionId) return null
    // R1-4（W1-β / G1 状态真相）：子节点状态唯一源 = 状态机注册表（I2 不变），
    // 缺席（冷启动 / DB-only 行尚未 ingest、registry 无记录）fail-closed 为 unknown；
    // 根节点**不走** registry（主会话不是子代理）——只看主会话活跃态（F1a）。
    const next = buildHostClusterTree({
      rootSessionId,
      // R3-1（H3=D）：真实根输入 id 注入；null/缺失 ⇒ originSource='unassigned'（不伪造）。
      rootInputId,
      delegatedSessions: scopedWithOptimistic,
      // R9-1：根状态只认真实活跃源（topic loading），不用 runtime.generating。
      // f39 T13：根 run 状态 = **自身 run**（rootTurnActive），不再并入 childActive——
      // 「父 run 已 succeeded、后代仍 running」必须投影为 `data-node-activity=waiting_children`
      // （`data-state` 保持 run 态 succeeded），而不是把根 run 态写成 running。
      // R17-BLOCK-PRE：停止已请求、终态未达期间**保持 running**（避免 succeeded 中间态）；
      // 终态事实（`rootTerminalState`）仍压过该值。
      generating: rootTurnActive || rootStopIntent,
      // R17-A2：根终态 marker —— 只消费**当前 run** 的有效终态事实（旧 run 由
      // `terminalFacts` 的有效性门 + 下方 root run 起点证据作废，不压制新 run）。
      rootTerminalState: rootTerminalStateFor(terminalFacts, rootSessionId, rootTurnActive),
      stateOfChild,
      arbitrationOf: (id) => arbitrationOf(sessionIdOf(id))
    })
    if (!nplus) return next
    // N++ ON：状态-only 更新时未变化节点复用旧对象（值相等的节点保持引用）。
    // 全等时 VM 引用也应复用（下游 [vm] memo 全部保持）：`buildClusterTree` 每次都新建
    // `stats` 对象，`reuseEqualClusterNodes` 的 stats 是引用比较 ⇒ 这里再按**值**确认全等。
    // 换根（会话切换）不复用旧树对象，避免跨会话身份误用。
    const prev = prevVmRef.current
    const reused = prev && prev.rootId === next.rootId ? reuseEqualClusterNodes(prev, next) : next
    const stable = prev && reused !== prev && clusterTreeValueEqual(prev, reused) ? prev : reused
    prevVmRef.current = stable
    return stable
  }, [
    arbitrationTick,
    nplus,
    rootInputId,
    rootSessionId,
    rootStopIntent,
    rootTurnActive,
    scopedWithOptimistic,
    sessionIdOf,
    stateOfChild,
    terminalFacts
  ])

  // f39 W8/T10：runId 由主进程 `runIncarnations` 经 subtreeActivity 投影逐字提供；
  // renderer 只投影、不合成 `run:<sid>:<atMs>:1`（无证据 ⇒ `data-run-id` 缺省）。
  // P5 叶 G：ref 读取最新聚合，回调身份跨 facts 更新稳定（避免破 Canvas memo）。
  const subtreeActivitiesRef = useRef(subtreeActivities)
  subtreeActivitiesRef.current = subtreeActivities
  const subtreeActivityOf = useCallback(
    (nodeId: string): SubtreeActivity => {
      const sessionId = sessionIdOf(nodeId)
      return subtreeActivitiesRef.current[nodeId] ?? unknownSubtreeActivity(sessionId)
    },
    [sessionIdOf]
  )

  // R1: read child detail only for the selected node (no selection = idle, no DB read).
  // R9-3：详情读取按真实 childSessionId（呈现 id 不下传）。
  const selectedNode = selectedId !== null && vm ? (vm.nodes[selectedId] ?? null) : null
  const selectedSessionId = selectedId !== null ? sessionIdOf(selectedId) : null
  // R5-01/R5-22：根节点卡片只读当前回合；子会话卡片仍读其完整子会话。
  const selectedRootOrigin =
    selectedId !== null && selectedId === rootSessionId && rootTurn.boundaries.length > 0
      ? rootTurn.boundaries[rootTurn.boundaries.length - 1].originInputId
      : null
  const childDetail = useClusterChildDetail(selectedSessionId, {
    enabled: selectedSessionId !== null,
    running: selectedNode?.state === 'running',
    originInputId: selectedRootOrigin
  })

  // 终止后若无 assistant 消息，childDetail 的 endedAt/elapsed 会缺源；
  // 用已确认的终止时刻补齐，保证详情卡仍有「耗时」（不伪造中间过程）。
  const childDetailWithTerminal = useMemo(() => {
    if (!selectedSessionId || !childDetail) return childDetail
    const fact = terminalFacts[selectedSessionId]
    if (!fact) return childDetail
    const startedAt = childDetail.startedAt ?? detailOf?.(selectedSessionId)?.createdAt ?? null
    const startMs = startedAt ? Date.parse(startedAt) : Number.NaN
    const endMs = Date.parse(fact.endedAt)
    const computedMs =
      Number.isFinite(startMs) && Number.isFinite(endMs) && endMs >= startMs
        ? endMs - startMs
        : null
    // 已有真实 assistant 区间时保留详情自己的耗时；仅缺源/0 时用终止事实兜底。
    const elapsedMs =
      typeof childDetail.elapsedMs === 'number' && childDetail.elapsedMs > 0
        ? childDetail.elapsedMs
        : computedMs
    return { ...childDetail, endedAt: fact.endedAt, elapsedMs }
  }, [childDetail, detailOf, selectedSessionId, terminalFacts])

  // P5（2026-11-22）：flip 紧急提交用旧 detail（NodeDetailCard memo 命中、不重渲染），
  // 延迟渲染再更新卡片；只延迟这两个 detail 通道，vm/layout/actions/selectedId 不动。
  // 开关默认 ON；`__eureka_p5_detail_defer=false` 时直接传原值（旧行为）。
  const p5DetailDefer = isP5DetailDeferEnabled()
  const deferredDetailOf = useDeferredValue(detailOf)
  const deferredChildDetail = useDeferredValue(childDetailWithTerminal)
  const panelDetailOf = p5DetailDefer ? deferredDetailOf : detailOf
  const panelChildDetail = p5DetailDefer ? deferredChildDetail : childDetailWithTerminal

  // F34-R13 N++（§3.1）：布局只依赖拓扑（root/order/parent/children/depth）⇒ 按结构键 memo；
  // 状态-only 更新（结构键不变）不重算 layout、不换 layout 引用。
  // OFF：`layoutMemoKey === vm` ⇒ 与旧 `[vm]` 逐字一致。
  const structuralKey = useMemo(() => (nplus && vm ? structuralKeyOf(vm) : null), [nplus, vm])
  const layoutMemoKey: unknown = nplus ? structuralKey : vm
  // eslint-disable-next-line react-hooks/exhaustive-deps -- N++ 按结构键、OFF 按 vm 身份（见 layoutMemoKey）
  const layout = useMemo(
    () => (vm ? memoizedLayoutClusterTree(vm) : null),
    [layoutMemoKey]
  )

  // F02-R9 插桩：vm 生成 / React 提交后 layout effect / 提交后帧（只读、默认 OFF）。
  // 归键 = 本样本刚终止的 child（f02TermId），避免 commit/paint 打点停留在面板打开时的旧提交。
  useEffect(() => {
    const tid = f02TermId()
    if (tid) f02Mark('vm', tid)
  }, [rootSessionId, vm])
  useLayoutEffect(() => {
    const tid = f02TermId()
    if (!tid) return undefined
    f02Mark('commit', tid)
    f02Seq('commit', tid)
    let raf2 = 0
    const raf1 = requestAnimationFrame(() => {
      raf2 = requestAnimationFrame(() => f02Mark('paint', tid))
    })
    return () => {
      cancelAnimationFrame(raf1)
      if (raf2) cancelAnimationFrame(raf2)
    }
  }, [vm, rootSessionId])

  // R17-A3 W11：事实变化后的 React 提交只读 mark（每个 applied_seq 只记一次）。
  // 独立 layout effect，不改既有 f02 `commit` 打点的依赖与语义；仅写 `__r17commit`。
  useLayoutEffect(() => {
    f02CommitMarkCommittedForFacts(terminalFacts)
  }, [terminalFacts])

  // R5-01：历史快照由同一 VM 构建面按回合子集重算（幂等；不依赖进程内 Map）。
  const buildTurnSnapshot = useCallback(
    (turn: TurnHistoryPlan): ClusterTreeVM | null => {
      if (!rootSessionId) return null
      const ids = new Set(turn.childIds)
      const subset = delegatedSessions.filter(
        (entry) => typeof entry.childSessionId === 'string' && ids.has(entry.childSessionId)
      )
      return buildHostClusterTree({
        rootSessionId,
        rootInputId: turn.originInputId,
        delegatedSessions: subset,
        generating: false,
        childActive: false,
        // T11：历史快照只读旧 run 终态，不得被当前仍在跑的新 run（自身活动 run）改写。
        stateOfChild: stateOfChildStatic,
        arbitrationOf: (id) => arbitrationOf(id)
      })
    },
    [arbitrationTick, delegatedSessions, rootSessionId, stateOfChildStatic]
  )

  const turnHistory = useClusterTurnHistory({
    sessionId: rootSessionId,
    plan: turnPlan,
    buildSnapshot: buildTurnSnapshot
  })
  // B6 fail-visible：kernel→cherry 映射失败时事件 key 不在 C1 节点上；显式提示，不静默。
  const unmapped = useMemo(
    () => (vm ? unmappedArbitrationIds(Object.keys(vm.nodes)) : []),
    [arbitrationTick, vm]
  )

  // I4：点进走既有 NAVIGATE_SUBAGENT + navChain（含根与祖先链）。
  // R9-3：导航目标与 navChain 一律解析为真实 childSessionId（呈现 id 不下传）。
  // F34-R13（§3.2）：N++ ON ⇒ 回调身份稳定（经 ref 读最新 vm / sessionIdOf / onClose），
  // 避免「vm 每次 state tick 变化 ⇒ 回调换身份 ⇒ Panel 全量 re-render」；
  // OFF ⇒ 逐字沿用旧依赖（[onClose, sessionIdOf, vm]）。两条路径共用同一函数体。
  const navigateCtxRef = useRef<NavigateCtx>({ vm, sessionIdOf, onClose })
  navigateCtxRef.current = { vm, sessionIdOf, onClose }
  const navigateImpl = useCallback((id: string, ctx: NavigateCtx) => {
    const target = ctx.vm
    if (!target) return
    const chain: string[] = []
    const guard = new Set<string>()
    let current: string | null = id
    while (current && !guard.has(current)) {
      guard.add(current)
      chain.unshift(ctx.sessionIdOf(current))
      if (current === target.rootId) break
      current = target.nodes[current]?.parentId ?? null
    }
    void EventEmitter.emit(EVENT_NAMES.NAVIGATE_SUBAGENT, {
      childSessionId: ctx.sessionIdOf(id),
      ref: target.nodes[id]?.displayName ?? id,
      navChain: chain
    })
    // R5 第二批 #14：跳转后立即收起集群树面板（不关闭会话 / 不丢状态）。
    ctx.onClose?.()
  }, [])
  const handleNavigateStable = useCallback(
    (id: string) => navigateImpl(id, navigateCtxRef.current),
    [navigateImpl]
  )
  const handleNavigateLegacy = useCallback(
    (id: string) => navigateImpl(id, { vm, sessionIdOf, onClose }),
    [navigateImpl, onClose, sessionIdOf, vm]
  )
  const handleNavigate = nplus ? handleNavigateStable : handleNavigateLegacy

  if (!rootSessionId || !vm || !layout) {
    return <PanelFrame data-cluster-tree-panel="unavailable">当前没有活动会话，集群树不可用。</PanelFrame>
  }

  if (r11TermId) f02Mark('render_end', r11TermId)
  return (
    <>
      {unmapped.length > 0 ? (
        <UnmappedNotice
          data-cluster-arbitration-unmapped={unmapped.length}
          role="status"
          title={unmapped.join(', ')}>
          仲裁事件未映射到树节点（{unmapped.length}）：{unmapped.slice(0, 2).join(', ')}
          {unmapped.length > 2 ? ' …' : ''}
        </UnmappedNotice>
      ) : null}
      <ClusterTreePanelShell
        vm={vm}
        layout={layout}
        actions={resolvedActions}
        onNavigate={handleNavigate}
        onClose={onClose}
        panelComponent={ClusterTreePanel}
        identityOf={identityOf}
        detailOf={panelDetailOf}
        turn={turnView}
        archiveHistory={turnHistory}
        childDetail={panelChildDetail}
        onSelectedChange={setSelectedId}
        enableChildDetail
        rootPhase={rootPhase}
        progressEvidence={progressEvidence}
        intentGhosts={intentGhosts}
        pendingIntents={pendingIntents}
        kernelToCherryId={kernelToCherryId}
        usageByNodeId={usage.annotations}
        usageInstanceCount={usage.usageInstanceCount}
        usageUnassignedCount={usage.unassignedUsageChildIds.length}
        subtreeActivityOf={subtreeActivityOf}
      />
    </>
  )
}

export default ClusterTreeEntry

// ============ 样式 ============

const TriggerShell = styled.span`
  position: relative;
  display: inline-flex;
  align-items: center;

  &:hover > [data-cluster-tree-tip] {
    opacity: 1;
    transform: translate(-50%, 0);
    pointer-events: auto;
  }
`

const TriggerTip = styled.span`
  position: absolute;
  top: calc(100% + 8px);
  left: 50%;
  z-index: 1400;
  width: max-content;
  max-width: 260px;
  padding: 6px 9px;
  border: 1px solid ${G4_TOKENS.lineStrong};
  border-radius: 7px;
  background: ${G4_TOKENS.stageSolid};
  box-shadow: 0 6px 18px rgba(90, 74, 52, 0.16);
  color: ${G4_TOKENS.ink};
  font-size: 10.5px;
  line-height: 1.4;
  white-space: normal;
  opacity: 0;
  transform: translate(-50%, 3px);
  transition:
    opacity 0.14s ease,
    transform 0.14s ease;
  pointer-events: none;
`

const TriggerButton = styled.button`
  -webkit-app-region: none;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 5px;
  height: 30px;
  padding: 0 7px;
  border: none;
  border-radius: 8px;
  background: transparent;
  color: ${G4_TOKENS.ink};
  cursor: pointer;
  transition: background-color 0.2s ease-in-out;
  user-select: none;

  &:hover {
    background-color: ${G4_TOKENS.raised};
  }
`

const IdleDot = styled.span`
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background-color: ${G4_TOKENS.faint};
  opacity: 0.55;
  flex-shrink: 0;
`

const panelPosition = css`
  position: fixed;
  top: 52px;
  right: 16px;
  width: 760px;
  max-width: calc(100vw - 32px);
  /* R17 F701-a：第三项 = 不得侵入 composer 占位（52px = 本块 top 偏移；
     reserve 见 CLUSTER_PANEL_COMPOSER_RESERVE，与 clusterPanelHeightCap 同源）。 */
  height: min(86vh, 900px, calc(100vh - 52px - ${CLUSTER_PANEL_COMPOSER_RESERVE}px));
  max-height: min(86vh, 900px, calc(100vh - 52px - ${CLUSTER_PANEL_COMPOSER_RESERVE}px));
  display: flex;
  flex-direction: column;
  /* 弹层 z 序链：blackbox 1200 < 集群树浮窗 1250 < 卡片 1260 < 审阅抽屉 1300
     < 终止确认 3000（全屏态见 PanelFrame 的 body[data-fs] 分支 = 2000）。
     取值与常量 CLUSTER_PANEL_Z / CLUSTER_PANEL_Z_FULL 单一来源一致。 */
  z-index: ${CLUSTER_PANEL_Z};
  overflow: hidden;

  /* R4-2：<620px 收窄贴边（V10.3 index.html:489-513 响应式；DOM 锚点不变）。 */
  @media (max-width: 620px) {
    right: 8px;
    max-width: calc(100vw - 16px);
    width: calc(100vw - 16px);
  }
`

const UnmappedNotice = styled.div`
  ${panelPosition};
  top: 92px;
  max-width: 380px;
  padding: 6px 10px;
  border: 1px solid ${G4_TOKENS.amberDeep};
  border-radius: 8px;
  background: ${G4_TOKENS.panel};
  color: ${G4_TOKENS.panelInk};
  font-size: 11px;
  line-height: 15px;
  z-index: 1001;
`

const PanelFrame = styled.div`
  ${panelPosition};
  background: ${G4_TOKENS.stage1};
  border: 1px solid ${G4_TOKENS.line};
  border-radius: 10px;
  box-shadow: 0 10px 30px rgba(90, 74, 52, 0.16);
  overflow: hidden;
  font-size: 12px;
  color: ${G4_TOKENS.ink};

  /* R5 视觉还原：全屏 = 覆盖整个 eureka 视口（真正几何，不再是仅 body 属性）。
     样张为整页体验；面板标题栏让位给树 HUD，退出出口 = 画布「退出全屏」/ Esc。 */
  body[data-fs='true'] & {
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
    width: 100vw;
    max-width: none;
    height: 100vh;
    max-height: none;
    border: 0;
    border-radius: 0;
    box-shadow: none;
    z-index: ${CLUSTER_PANEL_Z_FULL};
  }
`

/** R9 非桶计数小字（面板顶栏左侧；不影响关闭按钮热区）。 */
const PreparingStat = styled.span`
  position: absolute;
  top: 9px;
  left: 12px;
  z-index: 1300;
  color: ${G4_TOKENS.muted};
  font-size: 10.5px;
  line-height: 14px;
  pointer-events: none;
  white-space: nowrap;
`

/** R17-A2：根终态可见标记（复用四态文案「停了」；不接管任何终止 affordance）。 */
const RootTerminalBadge = styled.span`
  position: absolute;
  top: 9px;
  left: 50%;
  z-index: 1300;
  transform: translateX(-50%);
  padding: 1px 8px;
  border: 1px solid ${G4_TOKENS.lineStrong};
  border-radius: 999px;
  background: ${G4_TOKENS.raised};
  color: ${G4_TOKENS.muted};
  font-size: 10.5px;
  line-height: 15px;
  white-space: nowrap;
  pointer-events: none;
`

const PanelCloseButton = styled.button`
  position: absolute;
  top: 8px;
  right: 8px;
  z-index: 1300;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  /* 热区 ≥24×24（FIX_SPEC §2.2）；视觉仍是一个小 ×，但可点面足够。 */
  width: 24px;
  height: 24px;
  padding: 0;
  border: none;
  border-radius: 6px;
  background: transparent;
  color: ${G4_TOKENS.muted};
  cursor: pointer;

  &:hover {
    background: ${G4_TOKENS.raised};
    color: ${G4_TOKENS.ink};
  }
`

const PanelBody = styled.div`
  display: flex;
  flex-direction: column;
  flex: 1 1 auto;
  min-height: 0;
  overflow: hidden;
  padding: 0;
`

const PanelPlaceholder = styled.div`
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 14px 12px;
  border: 1px dashed ${G4_TOKENS.lineStrong};
  border-radius: 8px;
  color: ${G4_TOKENS.muted};
  line-height: 1.5;
`

/* 崩溃墓碑：紧凑 fixed 卡（不是全屏遮罩），落在默认浮窗位附近，层级与浮窗一致。 */
const GuardCard = styled.div`
  position: fixed;
  top: 52px;
  right: 16px;
  z-index: ${CLUSTER_PANEL_Z};
  display: flex;
  flex-direction: column;
  gap: 8px;
  width: 320px;
  max-width: calc(100vw - 32px);
  padding: 14px 14px 12px;
  border: 1px solid ${G4_TOKENS.lineStrong};
  border-radius: 10px;
  background: ${G4_TOKENS.stage1};
  box-shadow: 0 10px 30px rgba(90, 74, 52, 0.16);
  color: ${G4_TOKENS.ink};
  font-size: 12px;
`

const GuardTitle = styled.strong`
  font-size: 12px;
  font-weight: 700;
  color: ${G4_TOKENS.rust};
`

const GuardMessage = styled.span`
  min-width: 0;
  overflow: hidden;
  color: ${G4_TOKENS.muted};
  font-size: 10.5px;
  line-height: 15px;
  text-overflow: ellipsis;
  white-space: nowrap;
`

const GuardActions = styled.div`
  display: flex;
  justify-content: flex-end;
  gap: 6px;
`

const GuardButton = styled.button`
  border: 1px solid ${G4_TOKENS.lineStrong};
  border-radius: 7px;
  background: ${G4_TOKENS.raised};
  color: ${G4_TOKENS.ink};
  font-size: 10.5px;
  padding: 4px 10px;
  cursor: pointer;

  &:hover {
    background: ${G4_TOKENS.raised2};
  }
`
