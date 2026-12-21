/**
 * f27 WP-B（R4-0 纯结构拆分 2026-10-23）→ W1-β / G2 / R2-3（2026-10-24）→ W1-β / G4 / R4-2
 * （2026-10-24）：等轴测画布 = 轨道 + 节点 + 镜头（点击聚焦）+ 全屏开关 + 沙色 stage。
 *
 * 由 `ClusterTreeIso` 薄壳传入 `layoutClusterIso` 的结果；本文件不重算布局，
 * 只把 `ClusterIsoPoint[]` 投影为 SVG 轨道与绝对定位节点。
 *
 * R2-3（M13 原子终止）：删除两步父留言；`NodeActionPanel` 持有理由/说明/范围/回执/错误。
 *
 * R4-2（V10.3 镜头/布局/全屏/380；组级契约 `test_reports/f27/r4/G4_GROUP_CONTRACT.md` §二/§四/§六）：
 * - **点击 = 选中 + 聚焦 + 开卡，绝不导航**：本文件只做选中/聚焦/相机；卡片由 `ClusterTreePanel`
 *   同 tick 挂载（受控偏差：样张在 320ms 动画结束后开卡，本实现卡与相机并行——R0RED-C6-02 要求同 tick）。
 * - 相机：`animateCam(320ms)`，目标居中于安全区 50%，缩放下限 `1.35`（不把整图 fit 当点击结果）；
 *   `focusMs<=0` 或 `prefers-reduced-motion` ⇒ 瞬时到位。
 * - 全屏：`body[data-fs]`（V10.3 canonical；`data-fs` 亦由面板根订阅呈现），退出后常驻标签归 0 归 R4-3。
 * - 380：文档不横向溢出；画布容器内滚动允许。
 * - 背景 = 沙色 stage + 双 60° 细网格 + 底部暖 pool（token 取自 `CubeNode.tsx` 的 `G4_TOKENS`；
 *   `--grid` / `--pool` 两个样张局部值尚未被 `G4_TOKENS` 收录，本文件以 `R4_GRID` / `R4_POOL`
 *   常量承载样张原值，待 R4-1 add-only 补入后替换）。
 *
 * R4-3（标签 / 动效 / 背景；组级契约 §五/§六）：
 * - 标签**不在被 scale 的 World 内**：`ClusterLabelLayer` 以同一相机状态（k/tx/ty）在 render 期
 *   算屏幕坐标，与相机更新同一 commit（同一 render tick）；无 opacity 过渡 / 190ms 空窗。
 * - hover 状态在本层（节点 mouseenter）→ 非全屏 hover / 选中聚焦链 ≤4。
 * - 动效 gating：`data-motion-active` / `-breathing` / `-flow` / `-flow-dots` / `data-idle-static`
 *   （idle/archive/replay/reduced ⇒ 0 循环、0 粒子）。
 * - 背景（R5b P1-4 A / C.6）：current 且非 reduced 时**常驻**环境底噪（20 微立方 + 3 等高线），
 *   即使 0 running 也不消失；强度由 `--alive`（running>0 ⇒ 1，停止 ⇒ .25）平滑过渡；
 *   idle/archive/replay/reduced 不渲染 DOM（无泄漏、无 timer）。
 *
 * R5-L1（V10.3 视觉差距修复，2026-10-24）：相机商店接线（`publishClusterCam` / `registerClusterCamCommands`）、
 * 滚轮指针锚定缩放、拖拽平移、空白点击退一层、聚焦包围盒（子树∪祖先，pad 32/24）、聚焦 dim（.28/.72）、
 * 地面 pool + 台地、连线下分支配色（a–d）；根节点 G3 装饰改由 `Cube` 的 `g3` 承担（删 SolverRing 调用点）。
 *
 * F34-R13 N++（2026-11-13，`__eureka_r13_nplus`，默认 OFF = 逐字旧行为）：
 * - IsoNode 值比较器（`isoNodePropsEqual`）：状态/几何按值比较，未变化节点 bail；
 * - 稳定回调（ref 读取最新实现）：回调身份跨状态更新不变；
 * - camera/fit：仅结构 bounds / 显式 fit / resize 触发；setCamera 前比较 k/tx/ty；
 * - rails：几何按 structuralKey 缓存，状态-only 只改 class/属性；
 * - descendants：`descendantCountsOf` 一次预计算（OFF 仍走 `countDescendants`）。
 */
import { ARBITRATION_STATUS_LABELS, type ArbitrationStatus } from '../domain/arbitration'
import { r12Mark } from '../domain/r12Marks'
import {
  getNodeFact,
  isNodeFactsStoreActive,
  isUsableNodeFact,
  type NodeFact,
  useNodeFact,
  useNodeFactsCount
} from './nodeFactsStore'
import type { ClusterIsoLayout, ClusterIsoPoint } from '../domain/clusterIso'
import {
  bucketOfState,
  type ClusterTreeLayout,
  type ClusterTreeNodeVM,
  type ClusterTreeVM
} from '../domain/clusterTree'
import {
  descendantCountsOf,
  isIncrementalActive,
  isIncrementalEnabled,
  isMark,
  isProbeBump,
  isTerminalPriorityEnabled,
  structuralKeyOf
} from '../domain/structureState'
import {
  type CSSProperties,
  type KeyboardEvent,
  memo,
  type MouseEvent,
  type PointerEvent,
  useCallback,
  useEffect,
  useLayoutEffect,
  useMemo,
  useRef,
  useState,
  useSyncExternalStore} from 'react'
import styled, { keyframes } from 'styled-components'

import type { ClusterTreeActions } from './types'
import { countDescendants } from './ClusterTreeCardModel'
import { CLUSTER_INSET_BOTTOM, CLUSTER_INSET_TOP } from './ClusterTreeHudMeta'
import {
  clusterFsSnapshot,
  publishClusterCam,
  registerClusterCamCommands,
  setClusterFs,
  subscribeClusterFs
} from './ClusterTreeHudStore'
import { ClusterIntentGhost, type IntentGhostPlacement } from './ClusterIntentGhost'
import { Cube, CubeImpl, CUBE_DRAW_SCALE, edgeStyleOf,G4_TOKENS } from './CubeNode'
import { isR12CubeMemoEnabled } from '../domain/f02R10Switches'
import { arbitrationTextOf,RootArbitrationBadge } from './GovernanceDock'
import { ClusterLabelLayer, NodeLabel, stateLabelOf } from './LabelLayer'
import { NodeActionPanel, useSubtreeActivityOf } from './NodeActionPanel'
import type { RootPhase } from './rootPhase'
import type { ReplacementMark } from './swapHold'
import type { UsageNodeAnnotation } from './usageView'
import { deriveNodeActivity, type SubtreeActivity } from '../domain/state'
import { cachedStateKeyOf, cachedStructuralKeyOf, nodeValueEqual } from './r13PanelMemo'

/** 样张 `--grid` / `--pool`（`index.html:31`）；`G4_TOKENS` 暂未收录（待 R4-1 add-only 补齐）。 */
const R4_GRID = 'rgba(90,74,52,.045)'
const R4_POOL = 'rgba(180,118,47,.10)'

/**
 * F34-R13 N++ 开关（`__eureka_r13_nplus`）。R15.5g（2026-11-19 人类裁决 B）：**默认 ON**；
 * 显式 `false` 仍可回滚到旧行为。与 f02R10Switches 同纪律：不缓存、每次现读 `globalThis`。
 */
export function isR13NPlusEnabled(): boolean {
  try {
    const value = (globalThis as unknown as Record<string, unknown>).__eureka_r13_nplus
    return typeof value === 'boolean' ? value : true
  } catch {
    return true
  }
}

/**
 * R13 fallback 路径强制（测试辅助；**path-forcing，不是 n>160 数据**）。
 * 仅在 `__eureka_r13_nplus` 开启时生效；用于覆盖 fallback 分支，不改变生产 n>160 判定。
 */
export function isR13ForceFallback(): boolean {
  try {
    const value = (globalThis as unknown as Record<string, unknown>).__eureka_r13_force_fallback
    return value === true
  } catch {
    return false
  }
}

/**
 * R15.5f 相机等值 bail（`__eureka_camera_bailout`）：默认 OFF = 逐字旧行为。
 * 仅作用于 `applyCamera` 的 OFF 写入路径（N++ OFF 时也先比值再决定是否 setState），
 * 用于隔离「layout effect 每次 fitCamera → setState 新对象 → 同任务二次 render」。
 * 与 f02R10Switches 同纪律：不缓存、每次现读 `globalThis`，可在线切换 A/B 臂。
 */
export function isCameraBailoutEnabled(): boolean {
  try {
    const value = (globalThis as unknown as Record<string, unknown>).__eureka_camera_bailout
    return typeof value === 'boolean' ? value : false
  } catch {
    return false
  }
}

/** 连线下分支配色（样张 `index.html:30` `--branch-a..d`）。 */
const BRANCH_COLORS = {
  a: '#5F7F99',
  b: '#7E8A5E',
  c: '#9C7B66',
  d: '#5F8A7A'
} as const
type BranchLetter = keyof typeof BRANCH_COLORS
const BRANCH_LETTERS: readonly BranchLetter[] = ['a', 'b', 'c', 'd']

/** 地面 pool 径向渐变 id（单画布实例；与样张 `poolGrad` 同源）。 */
const CLUSTER_POOL_GRAD_ID = 'cluster-pool-grad'
/** 台地菱形间距（样张 `3.12*baseL`；仅视觉，不改 `ISO_DEPTH_FACTOR`）。 */
const TERRACE_GAP_FACTOR = 3.12

/** 聚焦相机默认时长（V10.3 `focusNode` → `animateCam(target,320,...)`）。 */
export const R4_FOCUS_MS = 320
/** 聚焦缩放下限（V10.3 `clamp(kfit,1.35,1.8)`；点击不把整图 fit 当结果）。 */
export const R4_FOCUS_MIN_SCALE = 1.35

/**
 * R5-03 安全区（F3 冻结口径）：全屏且卡片打开时右侧详情列宽度（px）。
 * 只作为 fit/focus/标签的**安全区扣减**；不改任何布局常量（1.92 / 3.25）。
 */
export const CLUSTER_DETAIL_COLUMN_WIDTH = 360
/** 安全区短边下限：扣掉详情列后仍须留出的最小可视宽（短边不裁节点）。 */
export const CLUSTER_MIN_SAFE_WIDTH = 220

/**
 * 纯函数：把「请求的右侧占位」夹到「不裁节点」的可用范围。
 * - `right <= 0` ⇒ 0；
 * - `width - right < CLUSTER_MIN_SAFE_WIDTH` ⇒ 只扣到 `width - CLUSTER_MIN_SAFE_WIDTH`（短边优先保节点）。
 */
export const resolveClusterSafeRight = (width: number, right: number): number => {
  if (!Number.isFinite(right) || right <= 0) return 0
  const w = Number.isFinite(width) ? Math.max(0, width) : 0
  const maxRight = Math.max(0, w - CLUSTER_MIN_SAFE_WIDTH)
  return Math.min(right, maxRight)
}

/** R5-23 新节点「长出来」标记窗口（ms）：只服务连接轨描边生长；节点淡入见 REAL_FADE_IN_MS。 */
export const CLUSTER_GROWTH_MS = 700

/** SUP-R9-05：真实节点替换后淡入时长（ms）；reduced-motion 下由 Stage 媒体查询归零。 */
export const REAL_FADE_IN_MS = 120

/** SUP-R9-05 / O-2：淡入首帧 opacity（≥0.6 ⇒ 替换后无 120ms 视觉空洞）。 */
export const REAL_FADE_IN_FIRST_FRAME_OPACITY = 0.6

/**
 * F701-a W2：节点 hit box 几何（真实指针命中 `[data-cluster-node]`，ownRect 非 0×0）。
 *
 * 几何来源（`CubeNode.tsx` `CubeImpl`，只读复算；SVG 定位 `$left=-cx=-1.1L`、`$top=-cy=-1.6L`）：
 * - 已绘制立方体相对锚点的 x 极值 = ±0.866L（BL/BR：`cx ± 0.866L`）；
 * - SVG 内绘制 y = 0.1L（最高点）… 2.1L（接地底 BB）⇒ 相对锚点 y ∈ [-1.5L, +0.5L]（2L 高）；
 *   注意：**锚点 = SVG 的 (cx, cy) 位置，不是立方体接地底**——box 必须跟随绘制范围整体下移 0.5L，
 *   否则 box 相对可见立方体上偏 0.5L（上沿空白抢命中、下沿接地区漏出）。
 * - 加 3~4% padding：宽 = 1.732L × 1.04，高 = 2.0L × 1.03；底边到 `y + 0.53L`（接地底 + 0.03L 余量）。
 * 常数一律命名（便于审查按 `L = worldL * CUBE_DRAW_SCALE` 复算）。
 */
const NODE_HIT_WIDTH_FACTOR = 1.732 * 1.04
const NODE_HIT_HEIGHT_FACTOR = 2.0 * 1.03
/** 锚点 → 立方体接地底（BB）的相对偏移（SVG `$top=-1.6L` 下 BB 在 SVG y=2.1L）。 */
const NODE_CUBE_BOTTOM_FACTOR = 0.5
/** 接地底向下余量（防下半像素漏点）。 */
const NODE_HIT_BOTTOM_PAD_FACTOR = 0.03

export interface NodeHitBox {
  left: number
  top: number
  width: number
  height: number
  /** 锚点（原节点原点）相对 hit box 左/上边缘的偏移；`AnchorLayer` 用它把子元素钉回原 0×0 原点。 */
  anchorLeft: number
  anchorTop: number
}

/**
 * 纯函数：由节点锚点 + 世界边长求透明 hit box。
 * `L = worldL * CUBE_DRAW_SCALE`（与 `Cube` 的 `edge` 同源）。
 */
export function nodeHitBoxOf(point: { x: number; y: number; worldL: number }): NodeHitBox {
  const L = point.worldL * CUBE_DRAW_SCALE
  const width = NODE_HIT_WIDTH_FACTOR * L
  const height = NODE_HIT_HEIGHT_FACTOR * L
  const bottom = point.y + (NODE_CUBE_BOTTOM_FACTOR + NODE_HIT_BOTTOM_PAD_FACTOR) * L
  const top = bottom - height
  const left = point.x - width / 2
  return {
    left,
    top,
    width,
    height,
    anchorLeft: width / 2,
    anchorTop: point.y - top
  }
}

const prefersReducedMotion = (): boolean => {
  if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') return false
  try {
    return window.matchMedia('(prefers-reduced-motion: reduce)').matches
  } catch {
    return false
  }
}

// ============ 全屏（data-fs 模拟；商店已迁至 ClusterTreeHudStore，避免 Hud↔Canvas 循环） ============

export { clusterFsSnapshot, setClusterFs, subscribeClusterFs, toggleClusterFs } from './ClusterTreeHudStore'

export interface IsoNodeProps {
  node: ClusterTreeNodeVM
  point: ClusterIsoPoint
  isRoot: boolean
  actions?: ClusterTreeActions
  selected: boolean
  /** 聚焦 dim：不在「子树∪祖先」内（opacity .28）。 */
  dim: boolean
  /** 聚焦链路祖先（opacity .72）。 */
  ancestor: boolean
  /** 节点自身 hover（立方体可见反馈；P0-7）。 */
  hovered: boolean
  /** R5-23：运行中新增节点 = 「长出来」动效（700ms，一次性；不改布局/状态）。 */
  growth?: boolean
  onSelect: (node: ClusterTreeNodeVM, point: ClusterIsoPoint) => void
  onHover: (id: string | null) => void
  onRequestConfirm: (id: string | null) => void
  confirming: boolean
  onCloseConfirm: () => void
  descendantCount: number
  /** R9 usage：当前回合复用注记（命中才 add-only 锚点；key 恒为真实 childSessionId）。 */
  usage?: UsageNodeAnnotation
  /** R9 r4：根相位（仅根节点用于 preparing 呼吸；非根不产出根呼吸锚）。 */
  rootPhase?: RootPhase
  /** r5：本节点接管了 ghost（同帧替换）时的可机判标记。 */
  swap?: ReplacementMark
  /** f39：子树活动（cherry 聚合结果；仅投影 `data-node-activity` / 终止门）。 */
  subtreeActivity?: SubtreeActivity | null
}

const IsoNodeImpl = ({
    node: rawNode,
    point,
    isRoot,
    actions,
    selected,
    dim,
    ancestor,
    hovered,
    growth = false,
    onSelect,
    onHover,
    onRequestConfirm: _onRequestConfirm,
    confirming,
    onCloseConfirm,
    descendantCount,
    usage,
    rootPhase,
    swap,
    subtreeActivity
  }: IsoNodeProps) => {
    // IS-P1 探针：真实渲染体计数（R9 观测面；不参与语义）。
    isProbeBump('isoNodeRenders')
    // P5 叶 G：per-id 事实订阅——store 生效时只有本节点 fact 变化才重渲染（父级 bail）。
    const factsStoreActive = isNodeFactsStoreActive()
    const storedFact = useNodeFact(rawNode.id)
    const storedTerminal = factsStoreActive && isUsableNodeFact(storedFact) ? storedFact : undefined
    // F702 面-E F2（add-only）：facts-store 终态提交点——per-id 事实首次可用时，在 React commit
    // （useLayoutEffect；DOM 已 flip）打 commit 时刻（renderer 本地 clock）。去重：ref + 环内
    // nodeId+terminalId 扫描（防 StrictMode 重挂重复）；不改渲染/语义。
    const f2CommitMarkedRef = useRef<string | null>(null)
    useLayoutEffect(() => {
      if (!storedTerminal) return
      const tid = storedTerminal.terminalId
      if (f2CommitMarkedRef.current === tid) return
      f2CommitMarkedRef.current = tid
      try {
        const __w = (globalThis as unknown as { window?: { __eurekaTiming?: Array<Record<string, unknown>> } }).window
        if (!__w) return
        if (!__w.__eurekaTiming) __w.__eurekaTiming = []
        const ring = __w.__eurekaTiming
        if (ring.some((e) => e && e.hop === 'commit' && e.nodeId === rawNode.id && e.terminalId === tid)) return
        const __now = typeof performance !== 'undefined' ? performance.now() : 0
        const __origin =
          typeof performance !== 'undefined' && typeof performance.timeOrigin === 'number' ? performance.timeOrigin : 0
        ring.push({
          hop: 'commit',
          nodeId: rawNode.id,
          terminalId: tid,
          state: storedTerminal.terminalState ?? 'cancelled',
          mode: 'facts-store',
          epochMs: __origin ? __origin + __now : 0
        })
        if (ring.length > 512) ring.splice(0, ring.length - 512)
      } catch {
        /* observation only */
      }
    }, [storedTerminal, rawNode.id])
    const node: ClusterTreeNodeVM = storedTerminal
      ? { ...rawNode, state: storedTerminal.terminalState ?? 'cancelled', terminated: true }
      : rawNode
    const bucket = bucketOfState(node.state)
    // R12 A/B：Cube 是否走 memo（缺省 = 旧非 memo 实现）。
    const CubeComp = isR12CubeMemoEnabled() ? Cube : CubeImpl
    const title = node.displayName || node.id
    const canAct = Boolean(actions) && node.parentId !== null
    const stateLabel = stateLabelOf(node.state)
    // f39 T13：nodeActivity 投影（waiting_children），`data-state` 仍是 run state（9 态）。
    const nodeActivity = deriveNodeActivity(node.state, subtreeActivity)
    const activeRunId =
      subtreeActivity?.runningRuns?.find((run) => run?.sessionId === node.id && typeof run.runId === 'string')
        ?.runId ?? undefined
    const arbitration = node.arbitration
    const arbitrationStatus: ArbitrationStatus | undefined = arbitration?.status
    const actionBlocked = arbitrationStatus === 'arbitrating' || arbitrationStatus === 'terminated'
    const arbitrationText = arbitrationStatus
      ? arbitrationTextOf({ status: arbitrationStatus, silenceMs: arbitration?.silenceMs })
      : null

    // R4-2：点击 = 选中 + 聚焦（不导航；跳转只走卡片按钮）。
    const handleActivate = useCallback(() => {
      onSelect(node, point)
    }, [node, onSelect, point])

    const handleKeyDown = useCallback(
      (event: KeyboardEvent<HTMLDivElement>) => {
        if (event.target !== event.currentTarget) return
        if (event.key === 'Enter' || event.key === ' ') {
          event.preventDefault()
          handleActivate()
        }
      },
      [handleActivate]
    )

    // F701-a W2：透明 hit box（NodeWrap 自身背景）覆盖已绘制立方体 + padding；
    // 子元素全部收进 AnchorLayer，使其相对 0×0 原点解析 = 改造前逐像素一致。
    const hitBox = nodeHitBoxOf(point)

    return (
      <NodeWrap
        $x={hitBox.left}
        $y={hitBox.top}
        $w={hitBox.width}
        $h={hitBox.height}
        $root={isRoot}
        $selected={selected}
        $dim={dim}
        $ancestor={ancestor}
        role="button"
        tabIndex={0}
        data-cluster-node={node.id}
        data-r9-session-id={node.id}
        data-cluster-depth={node.depth}
        data-cluster-row={point.row}
        data-cluster-role={node.role}
        data-cluster-state={node.state}
        data-cluster-bucket={bucket}
        data-cluster-terminated={node.terminated ? 'true' : 'false'}
        data-cluster-can-act={canAct ? 'true' : 'false'}
        data-cluster-arbitration={arbitrationStatus}
        data-cluster-arbitration-silence={
          arbitration?.silenceMs !== undefined ? String(arbitration.silenceMs) : undefined
        }
        data-cluster-solver={isRoot ? 'true' : undefined}
        data-node={node.id}
        data-state={node.state}
        data-node-activity={nodeActivity}
        data-run-id={activeRunId}
        data-bucket={bucket}
        data-body-ratio="1"
        data-edge-style={edgeStyleOf(node.state)}
        data-focused={selected ? 'true' : 'false'}
        data-selected={selected ? '1' : '0'}
        data-hovered={hovered ? 'true' : undefined}
        data-dim={dim ? 'true' : undefined}
        data-ancestor={ancestor ? 'true' : undefined}
        data-cluster-growth={growth ? '1' : undefined}
        data-cluster-fresh={growth ? '1' : undefined}
        data-fresh={growth ? '1' : undefined}
        data-r9-instance-id={usage?.instanceId}
        data-r9-usage-count={usage ? String(usage.usageCount) : undefined}
        data-r9-usage-session={usage?.sessionId}
        data-r9-usage-instance={usage?.instanceId}
        data-r9-usage-origin={usage?.originInputId}
        data-r9-usage-reuse={usage ? 'true' : undefined}
        data-r9-swap-mode={swap ? 'same-frame' : undefined}
        data-r9-swap-frame={swap ? String(swap.resolveFrame) : undefined}
        data-r9-swap-ghost-frame={swap ? String(swap.ghostFrame) : undefined}
        data-r9-swap-gap-frames={swap ? String(swap.gapFrames) : undefined}
        data-r9-swap-gap-ms={swap ? String(swap.gapMs) : undefined}
        data-r9-swap-child={swap ? swap.childSessionId : undefined}
        aria-label={isRoot ? '主会话 · 求解器' : `${title}（${stateLabel}）`}
        aria-pressed={selected}
        onClick={handleActivate}
        onKeyDown={handleKeyDown}
        onMouseEnter={() => onHover(node.id)}
        onMouseLeave={() => onHover(null)} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx:201:7:NodeWrap" >
        <AnchorLayer $left={hitBox.anchorLeft} $top={hitBox.anchorTop}>
        <CubeComp
          state={node.state}
          edge={point.worldL * CUBE_DRAW_SCALE}
          size={point.worldL}
          root={isRoot}
          nodeId={node.id}
          g3={point.depth <= 1}
          rootPhase={isRoot ? rootPhase : undefined}
         data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx:242:9:Cube" />
        {/* R9 usage：复用徽标 ×count（绝对定位，不参与 NodeWrap 布局流 / 不改兄弟位置）。 */}
        {usage ? (
          <UsageBadge
            data-r9-usage-badge={String(usage.usageCount)}
            aria-hidden="true"
            style={{ position: 'absolute', right: -6, top: -6, pointerEvents: 'none' }}
           data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx:247:11:UsageBadge" >
            ×{usage.usageCount}
          </UsageBadge>
        ) : null}
        {isRoot && arbitrationStatus ? (
          <RootArbitrationBadge
            $tone={arbitrationStatus}
            data-cluster-arbitration-badge={arbitrationStatus}
            title={`${ARBITRATION_STATUS_LABELS[arbitrationStatus]}（叠加态，不替代会话状态）`} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx:251:11:RootArbitrationBadge" >
            {arbitrationText}
          </RootArbitrationBadge>
        ) : null}
        {!isRoot ? (
          <NodeLabel
            node={node}
            arbitrationStatus={arbitrationStatus}
            arbitrationText={arbitrationText}
           data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx:259:11:NodeLabel" />
        ) : null}
        <NodeActionPanel
          node={node}
          title={title}
          actions={actions}
          descendantCount={descendantCount}
          subtreeActivity={subtreeActivity}
          actionBlocked={actionBlocked}
          arbitrationStatus={arbitrationStatus}
          open={confirming}
          onClose={onCloseConfirm}
         data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx:265:9:NodeActionPanel" />
        </AnchorLayer>
      </NodeWrap>
    )
}

const sameUsageAnnotation = (a?: UsageNodeAnnotation, b?: UsageNodeAnnotation): boolean =>
  a === b ||
  (a !== undefined &&
    b !== undefined &&
    a.instanceId === b.instanceId &&
    a.sessionId === b.sessionId &&
    a.originInputId === b.originInputId &&
    a.usageCount === b.usageCount &&
    a.workTimeMs === b.workTimeMs)

const sameSwapMark = (a?: ReplacementMark, b?: ReplacementMark): boolean =>
  a === b ||
  (a !== undefined &&
    b !== undefined &&
    a.intentKey === b.intentKey &&
    a.childSessionId === b.childSessionId &&
    a.ghostFrame === b.ghostFrame &&
    a.resolveFrame === b.resolveFrame &&
    a.gapFrames === b.gapFrames &&
    a.gapMs === b.gapMs)

const sameSubtreeActivity = (a?: SubtreeActivity | null, b?: SubtreeActivity | null): boolean => {
  if (a === b) return true
  if (!a || !b) return false
  if (a.active !== b.active || a.activityUnknown !== b.activityUnknown) return false
  const ra = a.runningRuns ?? []
  const rb = b.runningRuns ?? []
  if (ra.length !== rb.length) return false
  for (let i = 0; i < ra.length; i += 1) {
    if ((ra[i]?.sessionId ?? '') !== (rb[i]?.sessionId ?? '')) return false
    if ((ra[i]?.runId ?? '') !== (rb[i]?.runId ?? '')) return false
  }
  return true
}

/**
 * F34-R13 N++：IsoNode 的值比较器（比较值而非对象身份）。
 *
 * - node：id / state / terminated / displayName / depth / role / parentId + 仲裁叠加态；
 * - point：id / x / y / row / worldL / depth（几何按值）；
 * - selected / dim / ancestor / hovered / growth / confirming / descendantCount / rootPhase；
 * - usage / swap / subtreeActivity 按值；回调按身份（N++ 下由 Canvas 提供稳定身份）。
 *
 * 未列出的字段不被 IsoNode 子树消费；新增消费字段时必须同步本比较器。
 */
export function isoNodePropsEqual(prev: IsoNodeProps, next: IsoNodeProps): boolean {
  if (prev === next) return true
  const a = prev.node
  const b = next.node
  if (
    a.id !== b.id ||
    a.state !== b.state ||
    a.terminated !== b.terminated ||
    a.displayName !== b.displayName ||
    a.depth !== b.depth ||
    a.role !== b.role ||
    a.parentId !== b.parentId
  ) {
    return false
  }
  if ((a.arbitration?.status ?? null) !== (b.arbitration?.status ?? null)) return false
  if ((a.arbitration?.silenceMs ?? null) !== (b.arbitration?.silenceMs ?? null)) return false
  const pa = prev.point
  const pb = next.point
  if (
    pa.id !== pb.id ||
    pa.x !== pb.x ||
    pa.y !== pb.y ||
    pa.row !== pb.row ||
    pa.worldL !== pb.worldL ||
    pa.depth !== pb.depth
  ) {
    return false
  }
  if (
    prev.isRoot !== next.isRoot ||
    prev.selected !== next.selected ||
    prev.dim !== next.dim ||
    prev.ancestor !== next.ancestor ||
    prev.hovered !== next.hovered
  ) {
    return false
  }
  if ((prev.growth ?? false) !== (next.growth ?? false)) return false
  if (prev.confirming !== next.confirming) return false
  if (prev.descendantCount !== next.descendantCount) return false
  if (prev.rootPhase !== next.rootPhase) return false
  if (prev.actions !== next.actions) return false
  if (
    prev.onSelect !== next.onSelect ||
    prev.onHover !== next.onHover ||
    prev.onRequestConfirm !== next.onRequestConfirm ||
    prev.onCloseConfirm !== next.onCloseConfirm
  ) {
    return false
  }
  if (!sameUsageAnnotation(prev.usage, next.usage)) return false
  if (!sameSwapMark(prev.swap, next.swap)) return false
  if (!sameSubtreeActivity(prev.subtreeActivity, next.subtreeActivity)) return false
  return true
}

/** R13：**单一组件类型**（避免 A/B 切臂时整棵节点子树 remount 替换 DOM 节点）。
 *  OFF 时比较器恒 false = 旧行为（每次都 re-render）；ON 时走值比较 bail。
 *  IS-P1：门控扩展为 `nplus OR __eureka_is_incremental`（master ON 时复用同一实现）。 */
const IsoNodeNPlus = memo(IsoNodeImpl, (prev, next) =>
  isIncrementalActive(isR13NPlusEnabled()) ? isoNodePropsEqual(prev, next) : false
)

IsoNodeImpl.displayName = 'IsoNode'

export interface ClusterTreeCanvasProps {
  vm: ClusterTreeVM
  layout: ClusterTreeLayout
  iso: ClusterIsoLayout
  points: Map<string, ClusterIsoPoint>
  actions?: ClusterTreeActions
  /** 点击节点（= 选中 + 聚焦；由 `ClusterTreePanel` 挂卡；**不导航**）。 */
  onActivate: (node: ClusterTreeNodeVM) => void
  confirmId: string | null
  onRequestConfirm: (id: string | null) => void
  onCloseConfirm: () => void
  /** 聚焦动画时长（ms）；`<=0` ⇒ 瞬时到位。默认 320（V10.3）。 */
  focusMs?: number
  /**
   * C4 物理剔除第二道防御：渲染 rails / nodes 时跳过这些 id（rootId 不剔除）。
   * 第一道防御 = 上游传入已分区的 vm；本参数只作防御性兜底。
   */
  excludeIds?: readonly string[]
  /**
   * R5-03 安全区右侧占位（px）：全屏且卡片打开 = 360，其余 = 0。
   * fit 的宽/中心、focus 的聚点、标签层的可用宽都扣该值；短边由 `resolveClusterSafeRight` 夹取。
   */
  safeRight?: number
  /**
   * 点击选中后是否预留右侧详情列（默认 true = 当前场景点击即开卡）。
   * 回放（只读、无卡片）传 false ⇒ focus 不预留列宽。
   */
  reserveDetailColumn?: boolean
  /** R9：intent ghost overlay（Iso 已按 anchorOf 解析好世界坐标；hidden 不传入）。 */
  intentGhosts?: readonly IntentGhostPlacement[]
  /** R9：pendingIntents（ghost 数组缺省时的降级显示值；不进六桶 / total）。 */
  pendingIntents?: number
  /** r5：node id → 同帧替换标记（真实节点接管 ghost 的 commit 快照）。 */
  swapsByNodeId?: Readonly<Record<string, ReplacementMark>>
  /**
   * R9 usage（C-3）：node id → 当前回合复用注记（key = 真实 childSessionId）。
   * 命中节点 add-only `data-r9-instance-id` / `data-r9-usage-count` / `data-r9-usage-session` /
   * `data-r9-usage-instance` / `data-r9-usage-origin` / `data-r9-usage-reuse` + 绝对定位徽标
   * （`data-r9-usage-badge`，不参与 NodeWrap 布局流）。
   */
  usageByNodeId?: Readonly<Record<string, UsageNodeAnnotation>>
  /** R9 usage：当前回合复用实例总数（Panel 根锚点用；Canvas 不渲染桶 / total）。 */
  usageInstanceCount?: number
  /**
   * R9 r4：根相位（Panel 透传；仅用于根立方体 preparing 呼吸）。
   * 缺省 = 不产出 `data-r9-root-breathing`，既有调用点零变化。
   */
  rootPhase?: RootPhase
  /**
   * f39：子树活动查找（显式优先；缺省经 `SubtreeActivityContext`）。
   * 返回 undefined/null ⇒ 该节点无聚合（nodeActivity 退化为 run 态投影、终止门按 run 态回退）。
   */
  subtreeActivityOf?: (id: string) => SubtreeActivity | undefined | null
  /**
   * F34-R13 N++：预计算后代数（`descendantCountsOf`；键 = 节点 id）。
   * 缺省 / OFF ⇒ 逐节点 `countDescendants`（旧行为）。
   */
  descendantCounts?: ReadonlyMap<string, number> | null
  /** F34-R13 N++：拓扑签名（`structuralKeyOf`）；缺省时由本组件按 `vm` 现算。 */
  structuralKey?: string
  /**
   * IS-5（P1，`__eureka_is_terminal_priority` + `__eureka_is_incremental`）：已确认终止事实。
   * 仅消费 `confirmed === true` 的事实（kernel/verified 由上游 BP 保证；本层不推断）。
   * 缺省 ⇒ 无最小终态通道（旧行为）。
   */
  terminalFacts?: Readonly<Record<string, IsTerminalFact>>
}

/** IS-5：最小终态事实（UI 只读；**不得**由 UI 本地推断 confirmed）。
 *  P5 叶 G：事实形状迁至 `nodeFactsStore.NodeFact`（结构逐字一致），此处保留旧导出名。 */
export type IsTerminalFact = NodeFact

interface CameraTarget {
  id: string
  k: number
  tx: number
  ty: number
  instant: boolean
}

// ============ P5 renderer 收窄：画布 memo 自定义比较器（2026-11-22） ============
// 背景（P5 冻结证据，block-first 仪器样本）：终态块同步 commit ≈300ms，开销落在 react-dom
// 提交 + react 元素创建；`ClusterTreeCanvas` 默认浅比较，而宿主每次 facts 更新都会换 `vm` 引用
// ⇒ 整画布 re-render（即便 N++ 已复用节点对象）。
//
// 判据（与 `r13PanelMemo.r13PanelPropsEqual` 同源，但**不含 `stats`**）：
// - `vm` 换引用时：结构键 → 每节点状态键（快速拒绝）→ 节点全字段浅值（语义安全网）；
// - 其余 props：身份比较（几何 `iso`/`points`、交互 `usage`/`swap`、`size` 类标量）。
//   `intentGhosts` / `swapsByNodeId` / `terminalFacts` 由 VM 派生、每次 commit 会重建容器对象，
//   故按**值**比较（逐 item 同 ghost 引用 + 几何；逐 mark 同 6 字段；逐 fact 同 5 字段）。
// - `stats` **不参与**：Canvas render 体零引用 `vm.stats`（统计/桶归 Panel/HUD）；
//   本条若未来 Canvas 消费 stats 必须回收。
// - `layout` 不在本组件解构面（props 声明遗留、render 体不读），不参与比较。
// - `selectedId` / `hoverId` / camera / confirm 卡片是组件内部 state，memo comparator 不吞其行为。
// 终态目标节点 state 变化 ⇒ stateKey 变 ⇒ 必重渲染；非状态键字段（arbitration/origin*）变化由
// 节点全字段值安全网捕获。
// 回滚：`globalThis.__eureka_p5_render_narrow === false` ⇒ 退回 memo 默认浅比较（逐字旧行为）。
export function isP5RenderNarrowEnabled(): boolean {
  try {
    const value = (globalThis as unknown as Record<string, unknown>).__eureka_p5_render_narrow
    return value !== false
  } catch {
    return true
  }
}

/** memo 默认浅比较（`Object.is` 逐键）——回滚臂的逐字旧行为。 */
function shallowPropsEqual(prev: object, next: object): boolean {
  const prevKeys = Object.keys(prev)
  const nextKeys = Object.keys(next)
  if (prevKeys.length !== nextKeys.length) return false
  for (const key of prevKeys) {
    if (!Object.is((prev as Record<string, unknown>)[key], (next as Record<string, unknown>)[key])) return false
  }
  return true
}

function sameOrder(a: readonly string[], b: readonly string[]): boolean {
  if (a === b) return true
  if (a.length !== b.length) return false
  for (let i = 0; i < a.length; i += 1) if (a[i] !== b[i]) return false
  return true
}

/** VM 等价（结构键 → 状态键 → 节点全字段值；**忽略 `stats`**）。 */
export function canvasVmEqual(prev: ClusterTreeVM, next: ClusterTreeVM): boolean {
  if (prev === next) return true
  if (cachedStructuralKeyOf(prev) !== cachedStructuralKeyOf(next)) return false
  if (cachedStateKeyOf(prev) !== cachedStateKeyOf(next)) return false
  if (prev.rootId !== next.rootId) return false
  if (!sameOrder(prev.order, next.order)) return false
  const nextIds = Object.keys(next.nodes)
  if (Object.keys(prev.nodes).length !== nextIds.length) return false
  for (const id of nextIds) {
    const a = prev.nodes[id]
    const b = next.nodes[id]
    if (!a || !b || !nodeValueEqual(a, b)) return false
  }
  return true
}

/**
 * P5 叶 G：store 生效时 VM 等价判据 —— 允许「已被 per-id fact 覆盖的 state/terminated 差异」。
 * 目的：facts 写入导致宿主重建 VM（目标节点 state 变终态）时，Canvas 不因这层差异重渲染；
 * 目标节点的终态展示由 `IsoNode` 的 per-id 订阅驱动（VM 差异是同一事实的冗余投影）。
 * 其余字段仍走 `nodeValueEqual` 全字段安全网（不得放宽）。
 */
function nodeValueEqualWithFacts(a: ClusterTreeNodeVM, b: ClusterTreeNodeVM, id: string): boolean {
  if (a === b) return true
  if (a.state !== b.state || a.terminated !== b.terminated) {
    const fact = getNodeFact(id)
    // 只允许「VM 已收敛到 store 事实」的终态差异；反方向（新 run 回到 running）仍重渲染。
    const factState = isUsableNodeFact(fact) ? (fact.terminalState ?? 'cancelled') : null
    if (factState !== null && b.state === factState && b.terminated === true) {
      return nodeValueEqual({ ...a, state: b.state, terminated: b.terminated }, b)
    }
    return false
  }
  return nodeValueEqual(a, b)
}

export function canvasVmEqualWithFacts(prev: ClusterTreeVM, next: ClusterTreeVM): boolean {
  if (prev === next) return true
  if (cachedStructuralKeyOf(prev) !== cachedStructuralKeyOf(next)) return false
  if (prev.rootId !== next.rootId) return false
  if (!sameOrder(prev.order, next.order)) return false
  const nextIds = Object.keys(next.nodes)
  if (Object.keys(prev.nodes).length !== nextIds.length) return false
  for (const id of nextIds) {
    const a = prev.nodes[id]
    const b = next.nodes[id]
    if (!a || !b || !nodeValueEqualWithFacts(a, b, id)) return false
  }
  return true
}

/** 字符串集合等价（顺序无关；`excludeIds` 每次 host commit 会重建数组）。 */
function sameIdSet(a: readonly string[] | undefined, b: readonly string[] | undefined): boolean {
  if (a === b) return true
  const al = a?.length ?? 0
  const bl = b?.length ?? 0
  if (al !== bl) return false
  if (al === 0) return true
  const left = [...(a as readonly string[])].sort()
  const right = [...(b as readonly string[])].sort()
  for (let i = 0; i < al; i += 1) if (left[i] !== right[i]) return false
  return true
}

/** ghost 放置等价（同 ghost 引用 + 几何；容器数组每次 commit 会重建）。 */
function ghostPlacementsEqual(
  a: readonly IntentGhostPlacement[] | undefined,
  b: readonly IntentGhostPlacement[] | undefined
): boolean {
  if (a === b) return true
  const al = a?.length ?? 0
  const bl = b?.length ?? 0
  if (al !== bl) return false
  for (let i = 0; i < al; i += 1) {
    const x = a![i]
    const y = b![i]
    if (x === y) continue
    if (!x || !y) return false
    if (x.ghost !== y.ghost || x.x !== y.x || x.y !== y.y || x.baseL !== y.baseL) return false
  }
  return true
}

const MARK_FIELDS = ['intentKey', 'childSessionId', 'ghostFrame', 'resolveFrame', 'gapFrames', 'gapMs'] as const

/** swap 标记表等价（逐 key 逐字段；`planReplacement.marks` 每次 render 重建）。 */
function swapsByNodeIdEqual(
  a: Readonly<Record<string, ReplacementMark>> | undefined,
  b: Readonly<Record<string, ReplacementMark>> | undefined
): boolean {
  if (a === b) return true
  const ak = Object.keys(a ?? {})
  const bk = Object.keys(b ?? {})
  if (ak.length !== bk.length) return false
  for (const key of ak) {
    const x = a![key]
    const y = b![key]
    if (x === y) continue
    if (!x || !y) return false
    for (const field of MARK_FIELDS) if (x[field] !== y[field]) return false
  }
  return true
}

const FACT_FIELDS = ['confirmed', 'terminalId', 'integrity', 'source', 'terminalState'] as const

/** 终态事实表等价（逐 key 逐字段；宿主每次 facts 更新会重建表对象）。 */
function terminalFactsEqual(
  a: Readonly<Record<string, IsTerminalFact>> | undefined,
  b: Readonly<Record<string, IsTerminalFact>> | undefined
): boolean {
  if (a === b) return true
  const ak = Object.keys(a ?? {})
  const bk = Object.keys(b ?? {})
  if (ak.length !== bk.length) return false
  for (const key of ak) {
    const x = a![key]
    const y = b![key]
    if (x === y) continue
    if (!x || !y) return false
    for (const field of FACT_FIELDS) if (x[field] !== y[field]) return false
  }
  return true
}

/**
 * Canvas props 等价判据（P5 renderer 收窄；`__eureka_p5_render_narrow !== false` 时生效）。
 * 只读纯函数，无副作用；导出的 `canvasVmEqual` 供红先证单测。
 */
export function clusterCanvasPropsEqual(
  prev: ClusterTreeCanvasProps,
  next: ClusterTreeCanvasProps
): boolean {
  if (prev === next) return true
  if (!isP5RenderNarrowEnabled()) return shallowPropsEqual(prev, next)
  // P5 叶 G：store 生效 ⇒ facts 只经 per-id 订阅，不参与 Canvas 渲染/memo。
  const factsStoreActive = isNodeFactsStoreActive()
  if (prev.vm !== next.vm) {
    if (factsStoreActive) {
      if (!canvasVmEqualWithFacts(prev.vm, next.vm)) return false
    } else if (!canvasVmEqual(prev.vm, next.vm)) {
      return false
    }
  }
  if (prev.iso !== next.iso) return false
  if (prev.points !== next.points) return false
  if (prev.actions !== next.actions) return false
  if (prev.onActivate !== next.onActivate) return false
  if (prev.confirmId !== next.confirmId) return false
  if (prev.onRequestConfirm !== next.onRequestConfirm) return false
  if (prev.onCloseConfirm !== next.onCloseConfirm) return false
  if (prev.focusMs !== next.focusMs) return false
  if (!sameIdSet(prev.excludeIds, next.excludeIds)) return false
  if (prev.safeRight !== next.safeRight) return false
  if (prev.reserveDetailColumn !== next.reserveDetailColumn) return false
  if (!ghostPlacementsEqual(prev.intentGhosts, next.intentGhosts)) return false
  if (prev.pendingIntents !== next.pendingIntents) return false
  if (!swapsByNodeIdEqual(prev.swapsByNodeId, next.swapsByNodeId)) return false
  if (prev.usageByNodeId !== next.usageByNodeId) return false
  if (prev.usageInstanceCount !== next.usageInstanceCount) return false
  if (prev.rootPhase !== next.rootPhase) return false
  if (prev.subtreeActivityOf !== next.subtreeActivityOf) return false
  if (prev.descendantCounts !== next.descendantCounts) return false
  if (prev.structuralKey !== next.structuralKey) return false
  if (!factsStoreActive && !terminalFactsEqual(prev.terminalFacts, next.terminalFacts)) return false
  return true
}

/**
 * P5 叶 G：单条入边 per-id 事实订阅（Canvas bail 后仍能更新目标节点入边语义）。
 * 非目标 rail 的 fact 快照恒 undefined ⇒ 不重渲染。
 */
const RailView = memo(function RailView({
  rail,
  factsStoreActive
}: {
  rail: {
    id: string
    d: string
    branch: BranchLetter
    state: string
    bucket: string
    dim: boolean
    fresh: boolean
  }
  factsStoreActive: boolean
}) {
  const storedFact = useNodeFact(rail.id)
  const terminal = factsStoreActive && isUsableNodeFact(storedFact) ? storedFact : undefined
  const state: ClusterTreeNodeVM['state'] = terminal
    ? (terminal.terminalState ?? 'cancelled')
    : (rail.state as ClusterTreeNodeVM['state'])
  const bucket = terminal ? bucketOfState(state) : rail.bucket
  return (
    <path
      d={rail.d}
      data-cluster-rail={rail.id}
      data-cluster-rail-state={bucket}
      data-cluster-rail-fresh={rail.fresh ? '1' : undefined}
      data-edge-branch={rail.branch}
      data-edge-dim={rail.dim ? 'true' : undefined}
      pathLength={rail.fresh ? 1 : undefined}
      className={`edge branch-${rail.branch}${rail.fresh ? ' fresh' : ''}${bucket === 'terminated' ? ' dead' : bucket === 'running' ? ' hot' : ''}`}
    />
  )
})

/**
 * P5 叶 G：事实条数诊断标记（只有它订阅全量 store；Canvas 本体不因 facts 更新重渲染）。
 * 保留既有 `data-is-terminal-facts` 语义（数值 = 当前事实条数），位置从 Stage 移到隐藏子节点。
 */
const NodeFactsMarker = () => {
  const count = useNodeFactsCount()
  return <span hidden data-is-terminal-facts={count} data-node-facts-marker="true" />
}

export const ClusterTreeCanvas = memo(function ClusterTreeCanvasComponent({
  vm,
  iso,
  points,
  actions,
  onActivate,
  confirmId,
  onRequestConfirm,
  onCloseConfirm,
  focusMs = R4_FOCUS_MS,
  excludeIds,
  safeRight = 0,
  reserveDetailColumn = true,
  intentGhosts,
  pendingIntents,
  swapsByNodeId,
  usageByNodeId,
  rootPhase,
  subtreeActivityOf,
  descendantCounts,
  structuralKey: structuralKeyProp,
  terminalFacts
}: ClusterTreeCanvasProps) {
  // F34-R12 只读插桩：Canvas 本体 render 体起止（默认 OFF）。
  r12Mark('canvas_start')
  // IS-P1 探针：Canvas 渲染体计数（tree commit 观测面；不参与语义）。
  isProbeBump('canvasRenders')
  const contextSubtreeActivityOf = useSubtreeActivityOf()
  const resolveSubtreeActivity = subtreeActivityOf ?? contextSubtreeActivityOf ?? undefined
  // F34-R13 N++：默认 OFF（逐字旧行为）；开关现读 globalThis，可在线切换 A/B 臂。
  // IS-P1：`nplus` = N++ OR IS 总开关（master ON 时复用同一增量实现）。
  const nplus = isIncrementalActive(isR13NPlusEnabled())
  /** IS 总开关原值（仅用于 DOM 证据锚；OFF 时不产出新属性 ⇒ 逐字旧 DOM）。 */
  const isMasterOn = isIncrementalEnabled()
  const terminalPriority = isTerminalPriorityEnabled()
  /**
   * P5 叶 G：store 生效后 `terminalFacts` prop 不再参与渲染/memo（per-id 订阅接管）；
   * 未激活 / 开关 OFF ⇒ 逐字旧 behavior（prop 通路）。
   */
  const factsStoreActive = isNodeFactsStoreActive()
  const legacyTerminalFacts = factsStoreActive ? undefined : terminalFacts
  const topologyKey = nplus ? (structuralKeyProp ?? structuralKeyOf(vm)) : ''
  // ── IS-5 最小终态（P1）：只消费已确认事实；结构重树后置（顺序可断言） ──
  const appliedTerminalKeysRef = useRef<Set<string>>(new Set())
  const lastTerminalTopologyRef = useRef<string>(topologyKey)
  const terminalFactOf = useCallback(
    (id: string): IsTerminalFact | undefined => {
      if (!terminalPriority || !legacyTerminalFacts) return undefined
      const fact = legacyTerminalFacts[id]
      // 冻结规则（TX §6.2 / FC-IS-5.a）：confirmed + integrity=verified + source=kernel，缺一即拒绝。
      if (!isUsableNodeFact(fact)) return undefined
      return fact
    },
    [terminalPriority, legacyTerminalFacts]
  )
  // 目标节点 + 入边 + label bucket 先行（P0 通道）；不改结构键 ⇒ 不触发 layout/iso/points。
  useLayoutEffect(() => {
    if (!terminalPriority || !legacyTerminalFacts) return
    for (const [id, fact] of Object.entries(legacyTerminalFacts)) {
      if (!terminalFactOf(id)) continue
      const key = `${id}#${fact.terminalId}`
      if (appliedTerminalKeysRef.current.has(key)) continue
      appliedTerminalKeysRef.current.add(key)
      isMark(`terminal_commit:${id}`)
      // 该 effect 在 commit 之后运行 ⇒ DOM 已 flip。
      isMark(`dom_flip:${id}`)
      isProbeBump('terminalCommits')
      // F702 面-E F2（add-only）：commit 时刻（renderer 本地 epoch）写入只读环形缓冲，
      // 供 CDP probe 与 store-update 时刻求 commit 段（同 clock，offset-invariant）。
      try {
        const __g = globalThis as unknown as {
          window?: { __eurekaTiming?: Array<Record<string, unknown>> }
        }
        const __w = __g.window
        if (__w) {
          if (!__w.__eurekaTiming) __w.__eurekaTiming = []
          const __now = typeof performance !== 'undefined' ? performance.now() : 0
          const __origin =
            typeof performance !== 'undefined' && typeof performance.timeOrigin === 'number' ? performance.timeOrigin : 0
          __w.__eurekaTiming.push({ hop: 'commit', nodeId: id, epochMs: __origin ? __origin + __now : 0 })
          if (__w.__eurekaTiming.length > 512) __w.__eurekaTiming.splice(0, __w.__eurekaTiming.length - 512)
        }
      } catch {
        /* observation only */
      }
    }
  }, [terminalPriority, legacyTerminalFacts, terminalFactOf])
  // 结构重树标记：仅在拓扑键**后续**变化时打点（保证 t_terminal < t_retree）。
  useLayoutEffect(() => {
    if (!terminalPriority) return
    if (lastTerminalTopologyRef.current === topologyKey) return
    lastTerminalTopologyRef.current = topologyKey
    if (appliedTerminalKeysRef.current.size === 0) return
    isMark('retree_commit')
    isProbeBump('retreeCommits')
  }, [terminalPriority, topologyKey])
  const nplusRef = useRef(nplus)
  nplusRef.current = nplus
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const [hoverId, setHoverId] = useState<string | null>(null)
  const [camera, setCamera] = useState<CameraTarget | null>(null)
  /**
   * F34-R13 N++：统一相机写入——先比较 id/k/tx/ty/instant，无变化返回前一对象（React bail）。
   * OFF 路径逐字旧行为（直接 setState 新对象）。
   */
  const applyCamera = useCallback((next: CameraTarget): void => {
    if (!nplusRef.current && !isCameraBailoutEnabled()) {
      setCamera(next)
      return
    }
    setCamera((previous) =>
      previous &&
      previous.id === next.id &&
      previous.k === next.k &&
      previous.tx === next.tx &&
      previous.ty === next.ty &&
      previous.instant === next.instant
        ? previous
        : next
    )
  }, [])
  const stageRef = useRef<HTMLDivElement>(null)
  const fitRef = useRef<{ k: number; tx: number; ty: number } | null>(null)
  /** 生效安全区右占位（按 stage 实测宽夹取；短边不裁节点）。 */
  const [effectiveSafeRight, setEffectiveSafeRight] = useState(0)
  /** render 期回调读取最新请求值（避免闭包过期 / 不触发重新 fit）。 */
  const safeRightPropRef = useRef(safeRight)
  safeRightPropRef.current = safeRight
  /** 相机栈（V10.3 `camStack`）：聚焦前压栈，Esc / 空白点击逐层回退（上限 8）。 */
  const camStackRef = useRef<{ id: string; k: number; tx: number; ty: number }[]>([])
  /** 相机当前值镜像：轮播 / 按钮命令在事件回调里读取（避免闭包过期）。 */
  const cameraRef = useRef<CameraTarget | null>(null)
  /** 本轮 render 的相机 id（render 期同步；安全区效应要判「当前是否整图 fit」，
   * 不能用 cameraRef——它由更晚的 layout effect 才同步，会把刚点的聚焦误判为 fit 并覆盖）。 */
  const cameraIdRef = useRef<string | null>(null)
  cameraIdRef.current = camera?.id ?? null
  /** 拖拽平移中间态（V10.3 `onTreePointerDown/Move/Up`）。 */
  const panRef = useRef<{
    x: number
    y: number
    lastX: number
    lastY: number
    moved: boolean
    pointerId: number
    /** P0 #11：pointerdown 命中的节点（capture 重定向后 pointerup 仍能手动选中）。 */
    nodeId: string | null
  } | null>(null)
  /** 最后一次真实拖拽时间：抑制 drag 结束后的 click（位移 >4px）。 */
  const lastDragAtRef = useRef(0)
  /** 最近一次 pointerdown 命中的节点：pointerup 万一未被 React 收到时，click 兜底选中。 */
  const lastDownNodeRef = useRef<{ id: string; at: number } | null>(null)
  const hoverClearTimer = useRef<ReturnType<typeof setTimeout> | null>(null)
  const fs = useSyncExternalStore(subscribeClusterFs, clusterFsSnapshot, () => false)
  const reduced = useMemo(() => prefersReducedMotion(), [])
  // C4 物理剔除（第二道防御）：rootId 永不剔除。
  const excluded = useMemo(() => {
    const set = new Set<string>(excludeIds ?? [])
    set.delete(vm.rootId)
    return set
  }, [excludeIds, vm.rootId])
  const sceneNodes = useMemo<ClusterTreeNodeVM[]>(
    () =>
      vm.order
        .filter((id: string) => !excluded.has(id))
        .map((id: string) => vm.nodes[id])
        .filter((node: any): node is ClusterTreeNodeVM => Boolean(node)),
    [vm, excluded]
  )

  // ── R5-23 新节点「长出来」：比对 id 集合，新增 id 在 700ms 内带 fresh 标记 ──
  // 只做视觉（立方体入场缩放进 + 连接轨描边生长），**不改布局常量 / 不改状态语义**。
  // 首帧不标记（既有节点不整树一起动）；reduced 由 CSS 关闭动画（标记仍保留可机判）。
  const [growthIds, setGrowthIds] = useState<ReadonlySet<string>>(() => new Set<string>())
  const seenNodeIdsRef = useRef<Set<string> | null>(null)
  const growthTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  useEffect(() => {
    const current = new Set<string>(sceneNodes.map((node) => node.id))
    const previous = seenNodeIdsRef.current
    seenNodeIdsRef.current = current
    if (!previous) return
    const added = [...current].filter((id) => !previous.has(id))
    if (added.length === 0) return
    setGrowthIds((prev) => {
      const next = new Set(prev)
      for (const id of added) next.add(id)
      return next
    })
    if (growthTimerRef.current !== null) clearTimeout(growthTimerRef.current)
    growthTimerRef.current = setTimeout(() => {
      growthTimerRef.current = null
      setGrowthIds(new Set<string>())
    }, CLUSTER_GROWTH_MS)
  }, [sceneNodes])
  useEffect(
    () => () => {
      if (growthTimerRef.current !== null) clearTimeout(growthTimerRef.current)
      growthTimerRef.current = null
    },
    []
  )

  // ── R5 视觉还原：初始 fit 相机（样张 `fitCamera` 口径）──
  // 世界坐标 = V10.3 轴向（根 (0,0)、深度向上、叶序水平），必须整体 fit 到安全区；
  // 旧实现 camera=null 时 transform:none，导致节点铺在未缩放的原始坐标里。
  const fitCamera = useCallback(
    (animate = false): void => {
      const element = stageRef.current
      if (!element) return
      // IS-P1 探针：fit 调用次数（状态-only 应为 0）。
      isProbeBump('fitCalls')
      const width = element.clientWidth
      const height = element.clientHeight
      if (width <= 0 || height <= 0) return
      // R5-03：fit 的宽度与中心都扣右侧安全区（短边夹取，不裁节点）。
      const right = resolveClusterSafeRight(width, safeRightPropRef.current)
      setEffectiveSafeRight((prev) => (prev === right ? prev : right))
      const safeWidth = Math.max(1, width - right)
      const { minX, minY, maxX, maxY } = iso.bounds
      const spanX = Math.max(1, maxX - minX)
      const spanY = Math.max(1, maxY - minY)
      const innerWidth = typeof window !== 'undefined' ? window.innerWidth : width
      // 样张 `fitCamera`：pad 36（全屏）/ 28（≤1100）/ 48；有效区再乘 .88。
      const padding = fs ? 36 : innerWidth <= 1100 ? 28 : 48
      const fit = Math.min((safeWidth - padding * 2) * 0.88 / spanX, (height - padding * 2) * 0.88 / spanY)
      const maxK = innerWidth > 1400 ? 1.7 : innerWidth < 900 ? 1.55 : 1.45
      const k = Math.min(maxK, Math.max(0.6, fit))
      const tx = safeWidth / 2 - ((minX + maxX) / 2) * k
      const ty = height / 2 - ((minY + maxY) / 2) * k
      fitRef.current = { k, tx, ty }
      applyCamera({ id: 'fit', k, tx, ty, instant: !animate || focusMs <= 0 || reduced })
    },
    [applyCamera, focusMs, fs, iso, reduced]
  )

  /**
   * F34-R13 N++：fit 触发键 = 结构 bounds + 全屏/减动效（显式视图变化）。
   * 状态-only 更新不改 bounds ⇒ 不重跑 fit / 不产生相机 setState。OFF 路径逐字旧行为。
   */
  const fitSignatureRef = useRef<string | null>(null)
  const fitSignature = nplus
    ? `${topologyKey}|${iso.bounds.minX}|${iso.bounds.minY}|${iso.bounds.maxX}|${iso.bounds.maxY}|${fs ? 1 : 0}|${reduced ? 1 : 0}`
    : ''
  useLayoutEffect(() => {
    r12Mark('canvas_layout')
    if (!nplus) {
      fitCamera()
      return
    }
    if (fitSignatureRef.current === fitSignature) return
    fitSignatureRef.current = fitSignature
    fitCamera()
  }, [fitCamera, fitSignature, nplus])

  // R5-03：安全区**真的变化**（全屏开卡 / 关卡）——更新标签层可用宽；仅「整图 fit」相机重排，
  // 聚焦相机保持用户点击结果（不抢焦点）。仅 safeRight 变化时动作（不因 fitCamera 身份变化重排，
  // 否则全屏切换会多一次 320ms 动画 fit，标签/立方体测量落在动画中间帧）。
  const prevSafeRightRef = useRef(safeRight)
  useLayoutEffect(() => {
    const element = stageRef.current
    if (!element) return
    const width = element.clientWidth
    if (width <= 0) return
    const right = resolveClusterSafeRight(width, safeRight)
    setEffectiveSafeRight((prev) => (prev === right ? prev : right))
    const changed = prevSafeRightRef.current !== safeRight
    prevSafeRightRef.current = safeRight
    if (!changed) return
    // 用 render 期镜像的相机 id：本次点击已切到聚焦（id=节点）⇒ 不覆盖。
    if (cameraIdRef.current === 'fit') fitCamera(true)
  }, [fitCamera, safeRight])

  // 全屏切换 / 面板尺寸变化：重新 fit（ResizeObserver 仅在尺寸真的变化时触发，不抢点击聚焦）。
  useEffect(() => {
    const element = stageRef.current
    if (!element || typeof ResizeObserver === 'undefined') return
    let raf = 0
    // R5-03：ResizeObserver 的**初始回调**（每次 observe 都会排一次）不得当成尺寸变化——
    // 否则会在「全屏开卡」后抢走聚焦相机（实测：1280×817 → 1280×817 的伪变化）。
    let lastWidth = element.clientWidth
    let lastHeight = element.clientHeight
    const observer = new ResizeObserver(() => {
      const width = element.clientWidth
      const height = element.clientHeight
      if (width === lastWidth && height === lastHeight) return
      lastWidth = width
      lastHeight = height
      // 聚焦相机保持用户点击结果（尺寸微变不重排整图）。
      if (cameraIdRef.current !== 'fit') return
      cancelAnimationFrame(raf)
      raf = requestAnimationFrame(() => fitCamera())
    })
    observer.observe(element)
    return () => {
      cancelAnimationFrame(raf)
      observer.disconnect()
    }
  }, [fitCamera])

  // ── 连线分支（A/B/C/D）：真实树派生 —— root 子序 → a/b/c/d（索引 %4），子孙继承 depth-1 祖先；
  //    无 root 链的孤儿用自身顶层祖先。root 自身无入边。
  //    N++：分支只依赖拓扑 ⇒ 按 structuralKey 缓存（状态-only 不重算）。
  const branchCacheRef = useRef<{ key: string; map: Map<string, BranchLetter> } | null>(null)
  const branchOf = useMemo(() => {
    if (nplus && branchCacheRef.current && branchCacheRef.current.key === topologyKey) {
      return branchCacheRef.current.map
    }
    const map = new Map<string, BranchLetter>()
    const rootChildren = vm.nodes[vm.rootId]?.children ?? []
    const topLevel = vm.order.filter((id: any) => {
      if (id === vm.rootId) return false
      const parentId = vm.nodes[id]?.parentId
      return parentId === null || parentId === undefined || !vm.nodes[parentId]
    })
    const cache = new Map<string, BranchLetter>()
    const letterFor = (id: string): BranchLetter => {
      const cached = cache.get(id)
      if (cached) return cached
      const chain: string[] = []
      const guard = new Set<string>()
      let current: ClusterTreeNodeVM | undefined = vm.nodes[id]
      while (current && !guard.has(current.id)) {
        guard.add(current.id)
        chain.push(current.id)
        const parentId: string | null = current.parentId
        current = parentId !== null && vm.nodes[parentId] ? vm.nodes[parentId] : undefined
      }
      const rootChild = chain.find((cid) => vm.nodes[cid]?.parentId === vm.rootId)
      const index = rootChild
        ? rootChildren.indexOf(rootChild)
        : topLevel.indexOf(chain[chain.length - 1] ?? id)
      const letter = BRANCH_LETTERS[(index < 0 ? 0 : index) % BRANCH_LETTERS.length]
      for (const cid of chain) cache.set(cid, letter)
      return letter
    }
    for (const id of vm.order) {
      if (id === vm.rootId) continue
      map.set(id, letterFor(id))
    }
    if (nplus) branchCacheRef.current = { key: topologyKey, map }
    return map
  }, [nplus, topologyKey, vm])

  /** 聚焦集合：子树 ∪ 祖先（V10.3 `applyFocusDim`）；未选中 ⇒ null（无边不加）。 */
  const focusSetFor = useCallback(
    (id: string | null): { keep: Set<string>; ancestor: Set<string> } | null => {
      if (!id || !vm.nodes[id]) return null
      const keep = new Set<string>()
      const ancestor = new Set<string>()
      const stack = [id]
      while (stack.length > 0) {
        const current = stack.pop() as string
        if (keep.has(current)) continue
        keep.add(current)
        for (const childId of vm.nodes[current]?.children ?? []) stack.push(childId)
      }
      const guard = new Set<string>()
      let current = vm.nodes[id]
      let parentId = current?.parentId ?? null
      while (parentId !== null && vm.nodes[parentId] && !guard.has(parentId)) {
        guard.add(parentId)
        keep.add(parentId)
        ancestor.add(parentId)
        current = vm.nodes[parentId]
        parentId = current?.parentId ?? null
      }
      ancestor.delete(id)
      return { keep, ancestor }
    },
    [vm]
  )

  const focusSets = useMemo(() => focusSetFor(selectedId), [focusSetFor, selectedId])

  /** 聚焦包围盒（样张 `focusSetBBox` + `worldBBox` 口径）：宽 1.732L / 上 1.5L / 下 0.5L。 */
  const focusBBox = useCallback(
    (id: string): { w: number; h: number; cx: number; cy: number } | null => {
      const sets = focusSetFor(id)
      if (!sets) return null
      let minX = Infinity
      let minY = Infinity
      let maxX = -Infinity
      let maxY = -Infinity
      for (const point of iso.nodes) {
        if (!sets.keep.has(point.id) || excluded.has(point.id)) continue
        const half = 0.866 * point.worldL
        minX = Math.min(minX, point.x - half)
        maxX = Math.max(maxX, point.x + half)
        minY = Math.min(minY, point.y - 1.5 * point.worldL)
        maxY = Math.max(maxY, point.y + 0.5 * point.worldL)
      }
      if (!Number.isFinite(minX)) return null
      const point = points.get(id)
      return {
        w: Math.max(1, maxX - minX),
        h: Math.max(1, maxY - minY),
        cx: point?.x ?? (minX + maxX) / 2,
        cy: (point?.y ?? (minY + maxY) / 2) - (point?.worldL ?? 0) / 2
      }
    },
    [excluded, focusSetFor, iso.nodes, points]
  )

  // ── 相机命令（Hud 底栏 −/+/适配；Canvas 注册、卸载置 null）──
  const zoomAt = useCallback((factor: number, px?: number, py?: number): void => {
    const cam = cameraRef.current
    if (!cam) return
    const width = stageRef.current?.clientWidth ?? 0
    const height = stageRef.current?.clientHeight ?? 0
    const safeWidth = Math.max(1, width - resolveClusterSafeRight(width, safeRightPropRef.current))
    const anchorX = px ?? safeWidth / 2
    const anchorY = py ?? height / 2
    const k0 = cam.k
    const k = Math.min(2.4, Math.max(0.6, k0 * factor))
    if (!Number.isFinite(k) || k === k0) return
    camStackRef.current = []
    applyCamera({
      id: cam.id,
      k,
      tx: anchorX - (anchorX - cam.tx) * (k / k0),
      ty: anchorY - (anchorY - cam.ty) * (k / k0),
      instant: true
    })
  }, [applyCamera])

  /** 关闭 Panel 持有的节点卡（Panel 不在本组写面；卡的真实关闭出口 = 卡内 `[data-card-close]`）。 */
  const closePanelCard = useCallback((): void => {
    if (typeof document === 'undefined') return
    document.querySelector<HTMLElement>('[data-card-close]')?.click()
  }, [])

  /** 镜头/选中回退一层（不触碰 Panel 卡片；供卡片关闭命令复用，防递归）。 */
  const resettingRef = useRef(false)
  const resetFocus = useCallback((): void => {
    // 同一次 Esc 可能同时触发 Card 的 document 监听与 Canvas/Panel 的 window 监听；
    // 用一个微任务窗去重，避免同一按键回退两层。
    if (resettingRef.current) return
    resettingRef.current = true
    setTimeout(() => {
      resettingRef.current = false
    }, 0)
    const previous = camStackRef.current.pop()
    setSelectedId(null)
    if (previous) {
      applyCamera({
        id: previous.id,
        k: previous.k,
        tx: previous.tx,
        ty: previous.ty,
        instant: focusMs <= 0 || reduced
      })
      return
    }
    fitCamera(true)
  }, [applyCamera, fitCamera, focusMs, reduced])

  const returnOne = useCallback((): void => {
    closePanelCard()
    resetFocus()
  }, [closePanelCard, resetFocus])

  const fitAll = useCallback((): void => {
    closePanelCard()
    camStackRef.current = []
    setSelectedId(null)
    fitCamera(true)
  }, [closePanelCard, fitCamera])

  useEffect(() => {
    registerClusterCamCommands({ zoomBy: (factor) => zoomAt(factor), fit: fitAll, resetFocus })
    return () => registerClusterCamCommands(null)
  }, [fitAll, resetFocus, zoomAt])

  // 相机 / 选中变化 → 发布到 Hud 商店（缩放 %、选中名、−/+/适配）。
  const selectedName = selectedId ? vm.nodes[selectedId]?.displayName || vm.nodes[selectedId]?.id || null : null

  useLayoutEffect(() => {
    cameraRef.current = camera
    if (!camera) return
    // IS-P1 探针：相机提交次数（状态-only 应不变）。
    isProbeBump('cameraApplies')
    publishClusterCam({ k: camera.k, tx: camera.tx, ty: camera.ty, selectedId, selectedName })
  }, [camera, selectedId, selectedName])

  // 滚轮：以指针为锚缩放（1.12 / 0.89），必须非 passive 才能 preventDefault。
  useEffect(() => {
    const element = stageRef.current
    if (!element) return
    const onWheel = (event: WheelEvent): void => {
      event.preventDefault()
      const rect = element.getBoundingClientRect()
      zoomAt(event.deltaY < 0 ? 1.12 : 0.89, event.clientX - rect.left, event.clientY - rect.top)
    }
    element.addEventListener('wheel', onWheel, { passive: false })
    return () => element.removeEventListener('wheel', onWheel)
  }, [zoomAt])

  // Esc 阶梯（P0 #3）：确认条 → 卡片 → 选中/相机栈。最大化不是 Esc 层（尺寸不是层）；
  // 面板关闭由宿主（Panel/Trigger）负责，本层不关面板。
  useEffect(() => {
    const onKeyDown = (event: globalThis.KeyboardEvent): void => {
      if (event.key !== 'Escape') return
      if (confirmId) {
        onCloseConfirm()
        return
      }
      if (typeof document !== 'undefined' && document.querySelector('[data-card-close]')) {
        closePanelCard()
        return
      }
      if (selectedId || camStackRef.current.length > 0) {
        returnOne()
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [closePanelCard, confirmId, onCloseConfirm, returnOne, selectedId])

  // hover 退场迟滞 140ms：让指针从立方体移到标签（标签层在节点外）时不闪断。
  const handleHover = useCallback((id: string | null): void => {
    if (hoverClearTimer.current !== null) {
      clearTimeout(hoverClearTimer.current)
      hoverClearTimer.current = null
    }
    if (id) {
      setHoverId(id)
      return
    }
    hoverClearTimer.current = setTimeout(() => {
      hoverClearTimer.current = null
      setHoverId(null)
    }, 140)
  }, [])

  // 卸载清 hover 迟滞 timer（无泄漏）。
  useEffect(
    () => () => {
      if (hoverClearTimer.current !== null) {
        clearTimeout(hoverClearTimer.current)
        hoverClearTimer.current = null
      }
    },
    []
  )

  // 卸载/切场景复位全屏标记（不把 body[data-fs] 残留在下一场景）。
  useEffect(() => () => {
    if (clusterFsSnapshot()) setClusterFs(false)
  }, [])

  const handleSelect = useCallback(
    (node: ClusterTreeNodeVM, point: ClusterIsoPoint) => {
      // 拖拽抑制改由调用点精确判定（pointerup 的 `!pan.moved` / Stage click 的 250ms），
      // 不再用时间窗拦截真实点击（P0 #11：真实指针点击必须开卡）。
      const element = stageRef.current
      const width = element?.clientWidth && element.clientWidth > 0 ? element.clientWidth : 380
      const height = element?.clientHeight && element.clientHeight > 0 ? element.clientHeight : 420
      // R5-03：全屏点击会同时开卡 ⇒ focus 必须按「开卡后」的安全区居中（否则节点被列遮住）；
      // 非全屏 / 回放（reserveDetailColumn=false）不预留。
      const requestedRight =
        fs && reserveDetailColumn
          ? Math.max(safeRightPropRef.current, CLUSTER_DETAIL_COLUMN_WIDTH)
          : safeRightPropRef.current
      const right = resolveClusterSafeRight(width, requestedRight)
      const safeWidth = Math.max(1, width - right)
      const current = cameraRef.current
      if (current) {
        camStackRef.current.push({ id: current.id, k: current.k, tx: current.tx, ty: current.ty })
        if (camStackRef.current.length > 8) camStackRef.current.shift()
      }
      // 样张 `focusNode`：safe pad 32（全屏）/ 24；kfit 走 .72 系数，再 clamp 1.35~1.8。
      const padding = fs ? 32 : 24
      const bbox = focusBBox(node.id)
      const kfit = bbox
        ? Math.min((safeWidth - 2 * padding) * 0.72 / bbox.w, (height - 2 * padding) * 0.72 / bbox.h)
        : fitRef.current?.k ?? R4_FOCUS_MIN_SCALE
      const k = Math.min(1.8, Math.max(R4_FOCUS_MIN_SCALE, kfit))
      const centerX = bbox?.cx ?? point.x
      const centerY = bbox?.cy ?? point.y
      setSelectedId(node.id)
      applyCamera({
        id: node.id,
        k,
        tx: safeWidth / 2 - centerX * k,
        ty: height / 2 - centerY * k,
        instant: focusMs <= 0 || reduced
      })
      onActivate(node)
    },
    [applyCamera, focusBBox, focusMs, fs, onActivate, reduced, reserveDetailColumn]
  )

  // F34-R13 N++：稳定回调身份——用 ref 读取最新实现，保持函数身份跨状态更新不变，
  // 使 IsoNode 值比较器不因回调重建而失效。OFF 路径不传给 IsoNode（仍用原始回调）。
  const handleSelectRef = useRef(handleSelect)
  handleSelectRef.current = handleSelect
  const stableHandleSelect = useCallback((node: ClusterTreeNodeVM, point: ClusterIsoPoint) => {
    handleSelectRef.current(node, point)
  }, [])
  const onRequestConfirmRef = useRef(onRequestConfirm)
  onRequestConfirmRef.current = onRequestConfirm
  const stableOnRequestConfirm = useCallback((id: string | null) => {
    onRequestConfirmRef.current(id)
  }, [])
  const onCloseConfirmRef = useRef(onCloseConfirm)
  onCloseConfirmRef.current = onCloseConfirm
  const stableOnCloseConfirm = useCallback(() => {
    onCloseConfirmRef.current()
  }, [])

  // ── 拖拽平移（pointer 事件；位移 >4px 才视为 drag，并清空相机栈）──
  const handlePointerDown = useCallback((event: PointerEvent<HTMLDivElement>): void => {
    if (event.button !== 0) return
    // P0 #11：`setPointerCapture` 会把后续 pointerup/click 重定向到 Stage，故在此记录起始节点，
    // pointerup 时按真实意图手动选中（样张 `index.html:2891-2928` 同口径）。
    const target = event.target as Element | null
    panRef.current = {
      x: event.clientX,
      y: event.clientY,
      lastX: event.clientX,
      lastY: event.clientY,
      moved: false,
      pointerId: event.pointerId,
      nodeId: target?.closest?.('[data-cluster-node]')?.getAttribute('data-cluster-node') ?? null
    }
    lastDownNodeRef.current = panRef.current.nodeId
      ? { id: panRef.current.nodeId, at: performance.now() }
      : null
    try {
      event.currentTarget.setPointerCapture(event.pointerId)
    } catch {
      /* 合成事件（测试）无有效 pointerId：忽略 */
    }
  }, [])

  const handlePointerMove = useCallback((event: PointerEvent<HTMLDivElement>): void => {
    const pan = panRef.current
    if (!pan) return
    if (!pan.moved && Math.hypot(event.clientX - pan.x, event.clientY - pan.y) > 4) {
      pan.moved = true
      camStackRef.current = []
    }
    if (!pan.moved) return
    const dx = event.clientX - pan.lastX
    const dy = event.clientY - pan.lastY
    pan.lastX = event.clientX
    pan.lastY = event.clientY
    setCamera((previous) => (previous ? { ...previous, tx: previous.tx + dx, ty: previous.ty + dy, instant: true } : previous))
  }, [])

  const handlePointerUp = useCallback(
    (event: PointerEvent<HTMLDivElement>): void => {
      const pan = panRef.current
      if (!pan) return
      panRef.current = null
      try {
        event.currentTarget.releasePointerCapture(event.pointerId)
      } catch {
        /* 同上：合成事件无有效 pointerId */
      }
      if (pan.moved) {
        lastDragAtRef.current = performance.now()
        lastDownNodeRef.current = null
        return
      }
      // P0 #11：真实指针 = pointerdown 节点 + pointerup（可能被 capture 重定向到 Stage）。
      // 未拖动且起点是节点 ⇒ 手动选中 + 聚焦 + 开卡；随后 Stage click（target=Stage）被
      // `handleStageClick` 的 250ms 拖拽窗忽略，避免立即 returnOne 关掉卡片。
      if (pan.nodeId) {
        const node = vm.nodes[pan.nodeId]
        const point = points.get(pan.nodeId)
        lastDownNodeRef.current = null
        if (node && point) {
          lastDragAtRef.current = performance.now()
          handleSelect(node, point)
        }
      } else {
        lastDownNodeRef.current = null
      }
    },
    [handleSelect, points, vm.nodes]
  )

  const handlePointerCancel = useCallback((): void => {
    panRef.current = null
    lastDownNodeRef.current = null
  }, [])

  // 空白点击 = 退一层（有选中先清选中 / 回退相机栈，否则 fit）。
  const handleStageClick = useCallback(
    (event: MouseEvent<HTMLDivElement>): void => {
      const target = event.target as HTMLElement | null
      if (target?.closest('[data-cluster-node]')) return
      // G-T2b P2-3：ghost 是 overlay、不可点击；其命中区点击不得冒泡清掉节点选择。
      if (target?.closest('[data-r9-ghost]')) return
      // r6：ghost 延续（overlap / hold）仍占 `data-r9-ghost`，与普通 ghost 同一守卫。
      if (performance.now() - lastDragAtRef.current < 250) return
      // 兜底：pointerup 万一未被 React 收到（真实指针被 capture 重定向的极端时序），
      // 用最近一次 pointerdown 的节点完成选中；成功路径已清空该引用。
      const pending = lastDownNodeRef.current
      lastDownNodeRef.current = null
      if (pending && performance.now() - pending.at < 600) {
        const node = vm.nodes[pending.id]
        const point = points.get(pending.id)
        if (node && point) {
          lastDragAtRef.current = performance.now()
          handleSelect(node, point)
          return
        }
      }
      // 卡片在场：交给卡片关闭 → Panel 发 `resetFocus`（避免二次/递归回退）。
      if (typeof document !== 'undefined' && document.querySelector('[data-card-close]')) {
        closePanelCard()
        return
      }
      if (selectedId || camStackRef.current.length > 0) {
        returnOne()
        return
      }
      fitAll()
    },
    [closePanelCard, fitAll, handleSelect, points, returnOne, selectedId, vm.nodes]
  )

  // N++：后代数一次预计算 + 按结构键缓存（OFF ⇒ null，逐节点 countDescendants）。
  const descendantCacheRef = useRef<{ key: string; counts: ReadonlyMap<string, number> } | null>(null)
  const descendantCountsMap = useMemo(() => {
    if (!nplus) return null
    if (descendantCacheRef.current && descendantCacheRef.current.key === topologyKey) {
      return descendantCacheRef.current.counts
    }
    const counts = descendantCounts ?? descendantCountsOf(vm)
    descendantCacheRef.current = { key: topologyKey, counts }
    return counts
  }, [descendantCounts, nplus, topologyKey, vm])

  /**
   * F34-R13 N++：rails 几何与状态分离。
   * - 几何（id/from/to/d/branch/duration）只依赖拓扑/布局 ⇒ 按 structuralKey 缓存，
   *   状态-only 更新不重建 path 元素（d 字符串逐字复用，React 仅改 class/属性）；
   * - 状态（bucket/state/dim/fresh）单独派生。
   */
  interface RailGeometry {
    id: string
    from: string
    to: string
    d: string
    branch: BranchLetter
    duration: number
  }
  const railGeomRef = useRef<{ key: string; list: RailGeometry[] } | null>(null)
  const railGeometry = useMemo<RailGeometry[]>(() => {
    if (nplus && railGeomRef.current && railGeomRef.current.key === topologyKey) {
      return railGeomRef.current.list
    }
    // IS-P1 探针：rails 几何重建次数（状态-only 应不变）。
    isProbeBump('railRebuilds')
    const list: RailGeometry[] = []
    for (const point of iso.nodes) {
      if (excluded.has(point.id)) continue
      const node = vm.nodes[point.id]
      if (!node?.parentId || excluded.has(node.parentId)) continue
      if (!points.has(node.parentId)) continue
      const parentId = node.parentId as string
      const parent = points.get(parentId) as ClusterIsoPoint
      // 样张 `index.html:1368-1373`：父立方体上缘 → 子立方体下缘（接地底心坐标）。
      // P0 #4：端点跟随**绘制尺寸**（worldL * CUBE_DRAW_SCALE），避免轨道悬空。
      const fromX = parent.x
      const fromY = parent.y - 1.3 * parent.worldL * CUBE_DRAW_SCALE
      const toX = point.x
      const toY = point.y + 0.5 * point.worldL * CUBE_DRAW_SCALE
      list.push({
        id: point.id,
        from: parentId,
        to: point.id,
        d: `M ${fromX} ${fromY} C ${fromX} ${fromY - 14} ${toX} ${toY + 14} ${toX} ${toY}`,
        branch: branchOf.get(point.id) ?? 'a',
        /** 18 px/s 语义：曲线长度用 12 段折线近似（V10.3 NOTES §4）。 */
        duration: Math.max(0.4, (Math.abs(toX - fromX) + Math.abs(toY - fromY)) / 18)
      })
    }
    if (nplus) railGeomRef.current = { key: topologyKey, list }
    return list
  }, [branchOf, excluded, iso.nodes, nplus, points, topologyKey, vm.nodes])

  const rails = useMemo(
    () =>
      railGeometry.map((rail) => {
        const node = vm.nodes[rail.id]
        // IS-5：已确认终止事实优先（最小终态入边状态；几何键不变）。
        const terminalFact = terminalFactOf(rail.id)
        const state: ClusterTreeNodeVM['state'] = terminalFact
          ? (terminalFact.terminalState ?? 'cancelled')
          : node
            ? node.state
            : 'unknown'
        return {
          ...rail,
          bucket: bucketOfState(state),
          state,
          /** 聚焦 dim：两端不在「子树∪祖先」内即降透明（样张 `applyFocusDim`）。 */
          dim: focusSets ? !(focusSets.keep.has(rail.from) && focusSets.keep.has(rail.to)) : false,
          /** R5-23：新节点入边「描边生长」（700ms，一次性）。 */
          fresh: growthIds.has(rail.id)
        }
      }),
    [focusSets, growthIds, railGeometry, terminalFactOf, vm.nodes]
  )

  /** 地面：pool 椭圆 + 每个已用 depth 一条菱形台地（样张 `index.html:1340-1358`）。 */
  const ground = useMemo(() => {
    const depths = [...new Set<number>(iso.nodes.filter((point: any) => !excluded.has(point.id)).map((point: any) => point.depth))].sort(
      (a, b) => a - b
    )
    const span = Math.max(240, (iso.bounds.maxX - iso.bounds.minX) / 2)
    return {
      baseL: iso.baseL,
      span,
      ry: span * 0.5,
      gap: TERRACE_GAP_FACTOR * iso.baseL,
      depths
    }
  }, [excluded, iso])

  const worldStyle: CSSProperties = camera
    ? {
        transform: `translate(${Math.round(camera.tx)}px, ${Math.round(camera.ty)}px) scale(${camera.k})`,
        transition: camera.instant ? 'none' : `transform ${focusMs}ms cubic-bezier(.2,.7,.2,1)`
      }
    : { transform: 'none' }

  // ── R4-3 动效 / 背景 gating（组契约 §六；冻结 `computeFlowSets` / `updateBgFx` 等价物）──
  const scene = typeof document !== 'undefined' ? (document.body.dataset.scene ?? 'current') : 'current'
  const staticScene = scene === 'idle' || scene === 'archive' || scene === 'replay'
  const runningNodes = useMemo(() => sceneNodes.filter((node) => node.state === 'running'), [sceneNodes])
  // P0 #10 / P1-4 A：环境底噪（20 微立方 + 3 线）常驻极淡（archive/replay/reduced 除外）；
  // 语义流 / 呼吸仍只由 running 驱动（不用假活动冒充运行）。
  const bgLive = !reduced && !staticScene
  // `--alive` 连续量（R5b C.6）：running ⇒ 1，语义停止 ⇒ 0.25（环境底噪仍可见）；
  // reduced / staticScene ⇒ 0（不伪造活动，reduced 不渲染背景 DOM）。
  const alive = reduced || staticScene ? 0 : runningNodes.length > 0 ? 1 : 0.25
  const motionActive = bgLive && runningNodes.length > 0
  const flowRails = useMemo(() => rails.filter((rail: any) => rail.state === 'running'), [rails])
  const flowDots = motionActive ? flowRails : []
  const breathingCount = motionActive ? Math.min(16, runningNodes.length) : 0

  useEffect(() => {
    const body = document.body
    body.dataset.motionActive = motionActive ? '1' : '0'
    body.dataset.motionBreathing = String(breathingCount)
    body.dataset.motionFlow = String(motionActive ? flowRails.length : 0)
    body.dataset.motionFlowDots = String(flowDots.length)
    body.dataset.idleStatic = motionActive ? 'false' : 'true'
    body.dataset.bg = bgLive ? 'live' : 'idle'
    body.dataset.motionBgParticles = bgLive ? String(BG_PARTICLE_COUNT) : '0'
    return () => {
      delete body.dataset.motionActive
      delete body.dataset.motionBreathing
      delete body.dataset.motionFlow
      delete body.dataset.motionFlowDots
      delete body.dataset.idleStatic
      delete body.dataset.bg
      delete body.dataset.motionBgParticles
    }
  }, [motionActive, breathingCount, flowRails.length, flowDots.length, bgLive])

  // F34-R13 N++：OFF = legacy 浅比较；ON = 值比较器。
  const IsoNodeComponent = IsoNodeNPlus

  r12Mark('canvas_end')
  return (
    <Stage
      ref={stageRef}
      style={{ '--alive': String(alive) } as CSSProperties}
      data-cluster-iso-stage="true"
      // IS-P1：仅在 master ON 时产出（OFF ⇒ 逐字旧 DOM，不多一个属性）。
      data-is-incremental={isMasterOn ? 'on' : undefined}
      data-is-terminal-priority={terminalPriority ? 'on' : undefined}
      data-is-terminal-facts={
        !factsStoreActive && terminalPriority && legacyTerminalFacts
          ? Object.keys(legacyTerminalFacts).length
          : undefined
      }
      data-stage-inset-top={CLUSTER_INSET_TOP}
      data-stage-inset-bottom={CLUSTER_INSET_BOTTOM}
      data-cluster-safe-right={effectiveSafeRight}
      data-cluster-safe-requested-right={safeRight}
      data-cluster-fresh-count={growthIds.size}
      data-cluster-growth-ms={CLUSTER_GROWTH_MS}
      data-cluster-fade-ms={REAL_FADE_IN_MS}
      data-cluster-fade-first-opacity={REAL_FADE_IN_FIRST_FRAME_OPACITY}
      data-alive={String(alive)}
      data-motion-active={motionActive ? '1' : '0'}
      data-idle-static={motionActive ? 'false' : 'true'}
      data-bg={bgLive ? 'live' : 'idle'}
      onPointerDown={handlePointerDown}
      onPointerMove={handlePointerMove}
      onPointerUp={handlePointerUp}
      onPointerCancel={handlePointerCancel}
      onClick={handleStageClick} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx:989:5:Stage" >
      {factsStoreActive ? <NodeFactsMarker /> : null}
      <Canvas data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx:1008:7:Canvas">
        {bgLive ? <BackgroundFx alive={alive}  data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx:1009:19:BackgroundFx" /> : null}
        <World
          data-camera-focus={camera?.id}
          data-focus-ms={String(focusMs)}
          data-camera-k={camera ? camera.k.toFixed(2) : undefined}
          data-camera-tx={camera ? String(Math.round(camera.tx)) : undefined}
          data-camera-ty={camera ? String(Math.round(camera.ty)) : undefined}
          style={worldStyle} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx:1010:9:World" >
          <Rails
            aria-hidden="true"
            data-cluster-iso-rails={rails.length}
            viewBox={`${iso.bounds.minX} ${iso.bounds.minY} ${Math.max(1, iso.bounds.maxX - iso.bounds.minX)} ${Math.max(1, iso.bounds.maxY - iso.bounds.minY)}`}
            style={{
              left: iso.bounds.minX,
              top: iso.bounds.minY,
              width: Math.max(1, iso.bounds.maxX - iso.bounds.minX),
              height: Math.max(1, iso.bounds.maxY - iso.bounds.minY)
            }} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx:1017:11:Rails" >
            <defs data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx:1027:13:defs">
              <radialGradient id={CLUSTER_POOL_GRAD_ID} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx:1028:15:radialGradient" >
                <stop offset="0" stopColor="#B4762F" stopOpacity={0.1}  data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx:1029:17:stop" />
                <stop offset="1" stopColor="#B4762F" stopOpacity={0}  data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx:1030:17:stop" />
              </radialGradient>
            </defs>
            {/* 地面：pool 椭圆（根下方）+ 每层台地菱形（仅视觉，不改 depth 常量）。 */}
            <ellipse
              data-cluster-pool="true"
              cx={0}
              cy={0}
              rx={5 * ground.baseL}
              ry={2.4 * ground.baseL}
              fill={`url(#${CLUSTER_POOL_GRAD_ID})`}
             data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx:1034:13:ellipse" />
            {ground.depths.map((depth: number) => (
              <path
                key={`terrace-${depth}`}
                className="terrace"
                data-cluster-terrace={depth}
                d={`M ${-ground.span} ${-depth * ground.gap} L 0 ${-depth * ground.gap - ground.ry} L ${ground.span} ${-depth * ground.gap} L 0 ${-depth * ground.gap + ground.ry} Z`}
               data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx:1043:15:path" />
            ))}
            {rails.map((rail: any) => (
              <RailView key={rail.id} rail={rail} factsStoreActive={factsStoreActive} />
            ))}
            {/* 边粒子：running 边 1 粒（父→子方向）；idle/archive/replay/reduced 不生成。 */}
            {flowDots.map((rail: any) => (
              <circle
                key={`flow-${rail.id}`}
                data-flow-dot={rail.id}
                data-flow-pps="18"
                r={1.7}
                className="flow-dot"
                style={{ animationDuration: `${rail.duration.toFixed(2)}s` }} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx:1065:15:circle" >
                <animateMotion dur={`${rail.duration.toFixed(2)}s`} repeatCount="indefinite" path={rail.d}  data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx:1072:17:animateMotion" />
              </circle>
            ))}
          </Rails>
          {iso.nodes.map((point: any) => {
            if (excluded.has(point.id)) return null
            const rawNode = vm.nodes[point.id]
            if (!rawNode) return null
            // IS-5：已确认终止事实 ⇒ 目标节点立即以终态渲染（不等结构重树）。
            const terminalFact = terminalFactOf(point.id)
            const node: ClusterTreeNodeVM = terminalFact
              ? { ...rawNode, state: terminalFact.terminalState ?? 'cancelled', terminated: true }
              : rawNode
            return (
              <IsoNodeComponent
                key={point.id}
                node={node}
                point={point}
                isRoot={point.id === vm.rootId}
                actions={actions}
                selected={selectedId === point.id}
                dim={focusSets ? !focusSets.keep.has(point.id) : false}
                ancestor={focusSets ? focusSets.ancestor.has(point.id) : false}
                hovered={hoverId === point.id}
                growth={growthIds.has(point.id)}
                onSelect={nplus ? stableHandleSelect : handleSelect}
                onHover={handleHover}
                confirming={confirmId === point.id}
                onRequestConfirm={nplus ? stableOnRequestConfirm : onRequestConfirm}
                onCloseConfirm={nplus ? stableOnCloseConfirm : onCloseConfirm}
                descendantCount={
                  nplus && descendantCountsMap
                    ? descendantCountsMap.get(point.id) ?? 0
                    : countDescendants(vm, point.id)
                }
                usage={usageByNodeId?.[point.id]}
                rootPhase={rootPhase}
                swap={swapsByNodeId?.[point.id]}
                subtreeActivity={resolveSubtreeActivity?.(point.id)}
               data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx:1081:15:IsoNode" />
            )
          })}
          {/* R9 intent ghost overlay：与真实节点同处 World（随相机缩放），不可点击。 */}
          <GhostLayer
            data-r9-pending-intents={String(
              intentGhosts ? intentGhosts.length : Math.max(0, pendingIntents ?? 0)
            )}
            data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx:GhostLayer" >
            {(intentGhosts ?? []).map((placement) => (
              <ClusterIntentGhost
                key={placement.ghost.intentKey}
                ghost={placement.ghost}
                x={placement.x}
                y={placement.y}
                baseL={placement.baseL}
              />
            ))}
          </GhostLayer>
        </World>
        {/* 标签层不在 World 内（不被 scale）：同一相机状态在同一 render tick 投影。
            R5-03：以「安全区容器」把可用宽扣到右侧详情列之外——标签求解/避免浮层都用扣后宽度
            （不修改 LabelLayer 文件；接口冻结 = 容器宽度即 `safeRight` 语义，后继可由 D 组改为 prop）。 */}
        <LabelSafeRegion $safeRight={effectiveSafeRight} data-label-safe-region={effectiveSafeRight} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx:1105:9:LabelSafeRegion" >
          <ClusterLabelLayer
            vm={vm}
            points={points}
            camera={camera ? { k: camera.k, tx: camera.tx, ty: camera.ty } : null}
            fullscreen={fs}
            selectedId={selectedId}
            hoverId={hoverId}
            reduced={reduced}
            onActivate={handleSelect}
            terminalFacts={legacyTerminalFacts}
           data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx:1106:11:ClusterLabelLayer" />
        </LabelSafeRegion>
      </Canvas>
    </Stage>
  )
}, clusterCanvasPropsEqual)

ClusterTreeCanvas.displayName = 'ClusterTreeCanvas'

/**
 * 背景 = 20 个远距微立方（footprint 6–26px，侧面高 = 1 边长）+ 3 条极淡等高线
 * （冻结 `updateBgFx`，`index.html:1393-1443`）。current 且非 reduced 时常驻（R5b C.6）；
 * 强度由父级 `--alive` 驱动（opacity + 900ms 平滑），非 live（idle/archive/replay/reduced）
 * 不渲染任何 DOM，无 timer（纯 CSS 动画），卸载即清空。
 */
export const BG_PARTICLE_COUNT = 20
const BG_SIZES = [3.4, 6.8, 11.5, 15.0, 4.6, 8.6, 13.2, 5.2, 9.8, 7.4]
const BG_DURS = [14, 24, 38, 56, 80, 19, 46, 68, 30, 52]
const BG_INSET_TOP = 64
const BG_INSET_BOTTOM = 56

const bgFloat = keyframes`
  0% { transform: translate3d(0, 0, 0); opacity: 0 }
  12% { opacity: .50 }
  50% { transform: translate3d(var(--mx), var(--my), 0); opacity: .40 }
  82% { opacity: .32 }
  100% { transform: translate3d(var(--dx), var(--dy), 0); opacity: 0 }
`

/** SUP-R9-05：真实节点「淡入」（120ms；首帧 ≥0.6，防 120ms 视觉空洞；O-2 定稿）。 */
const clusterFadeIn = keyframes`
  0% { opacity: ${REAL_FADE_IN_FIRST_FRAME_OPACITY} }
  100% { opacity: 1 }
`

/** R5-23：连接轨「描边生长」（pathLength=1 ⇒ dashoffset 1→0；一次性 700ms）。 */
const clusterRailGrow = keyframes`
  0% { stroke-dashoffset: 1; opacity: .15 }
  100% { stroke-dashoffset: 0; opacity: .55 }
`

const BackgroundFx = ({ alive }: { alive: number }) => {
  const width = typeof window !== 'undefined' ? window.innerWidth || 1600 : 1600
  const height = typeof window !== 'undefined' ? window.innerHeight || 980 : 980
  const spanY = Math.max(120, height - BG_INSET_TOP - BG_INSET_BOTTOM)

  const cubes = Array.from({ length: BG_PARTICLE_COUNT }, (_, i) => {
    const x = (((i * 137 + 53) % 997) / 997) * width
    const y = BG_INSET_TOP + (((i * 271 + 97) % 743) / 743) * spanY
    const size = BG_SIZES[i % BG_SIZES.length]
    const ang = i * 2.399
    const dist = 90 + ((i * 67) % 260)
    const dx = Math.cos(ang) * dist
    const dy = Math.sin(ang) * dist * 0.58
    const mx = dx * 0.55 + Math.sin(ang * 1.9) * (18 + (i % 4) * 11)
    const my = dy * 0.55 + Math.cos(ang * 1.4) * (10 + (i % 5) * 9)
    const dur = BG_DURS[(i * 3) % BG_DURS.length]
    const delay = (i * 2.7) % dur
    // 侧面高度 = 1 个边长（非 0.5，避免扁平盒；addendum §3）
    const top: [number, number][] = [
      [0, -size * 0.5],
      [size * 0.866, -size],
      [0, -size * 1.5],
      [-size * 0.866, -size]
    ]
    const left: [number, number][] = [
      [-size * 0.866, -size],
      [0, -size * 0.5],
      [0, size * 0.5],
      [-size * 0.866, 0]
    ]
    const right: [number, number][] = [
      [size * 0.866, -size],
      [0, -size * 0.5],
      [0, size * 0.5],
      [size * 0.866, 0]
    ]
    const pts = (points: [number, number][]): string =>
      points.map((point) => `${Math.round(point[0])},${Math.round(point[1])}`).join(' ')
    return {
      i,
      x: Math.round(x),
      y: Math.round(y),
      top: pts(top),
      left: pts(left),
      right: pts(right),
      style: {
        '--dx': `${Math.round(dx)}px`,
        '--dy': `${Math.round(dy)}px`,
        '--mx': `${Math.round(mx)}px`,
        '--my': `${Math.round(my)}px`,
        '--dur': `${dur}s`,
        '--delay': `-${delay.toFixed(2)}s`
      } as CSSProperties
    }
  })

  return (
    <BgFx aria-hidden="true" data-bg-layer="true" data-bg-alive={String(alive)} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx:1212:5:BgFx" >
      {[0, 1, 2].map((i) => {
        const y = height * (0.3 + i * 0.2)
        const amp = height * (0.06 + i * 0.02)
        return (
          <BgLine
            key={`bg-line-${i}`}
            data-bg-line={i}
            d={`M ${-40} ${Math.round(y)} C ${Math.round(width * 0.28)} ${Math.round(y - amp)} ${Math.round(width * 0.68)} ${Math.round(y + amp)} ${width + 40} ${Math.round(y)}`}
           data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx:1217:11:BgLine" />
        )
      })}
      {cubes.map((cube) => (
        <g key={`bg-cube-${cube.i}`} transform={`translate(${cube.x} ${cube.y})`} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx:1225:9:g" >
          <BgCube data-bg-particle="1" data-bg-size={BG_SIZES[cube.i % BG_SIZES.length]} style={cube.style} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx:1226:11:BgCube" >
            <polygon className="bg-face-left" points={cube.left}  data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx:1227:13:polygon" />
            <polygon className="bg-face-right" points={cube.right}  data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx:1228:13:polygon" />
            <polygon className="bg-face-top" points={cube.top}  data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx:1229:13:polygon" />
          </BgCube>
        </g>
      ))}
    </BgFx>
  )
}

const BgFx = styled.svg`
  position: absolute;
  inset: 0;
  z-index: 0;
  overflow: visible;
  pointer-events: none;
  /* R5b C.6：环境底噪强度 = var(--alive)（running 1 / 停止 .25），平滑过渡。 */
  opacity: var(--alive, 0.25);
  transition: opacity 900ms ease;

  @media (prefers-reduced-motion: reduce) {
    opacity: 0;
    transition: none;
  }
`

const BgLine = styled.path`
  fill: none;
  stroke: ${G4_TOKENS.line};
  stroke-width: 0.7;
  opacity: 0.42;
`

const BgCube = styled.g`
  opacity: 0;
  transform-box: fill-box;
  transform-origin: center;
  animation: ${bgFloat} var(--dur, 32s) cubic-bezier(0.45, 0.05, 0.55, 0.95) infinite;
  animation-delay: var(--delay, 0s);

  .bg-face-top {
    fill: ${G4_TOKENS.amberSoft};
    opacity: 0.52;
  }
  .bg-face-left {
    fill: ${G4_TOKENS.soil};
    opacity: 0.39;
  }
  .bg-face-right {
    fill: ${G4_TOKENS.line};
    opacity: 0.46;
  }
`

const Stage = styled.div`
  position: relative;
  flex: 1 1 auto;
  width: 100%;
  max-width: 100%;
  min-height: 260px;
  height: auto;
  overflow: hidden;
  overscroll-behavior: contain;
  border-bottom: 1px solid ${G4_TOKENS.line};
  cursor: grab;
  touch-action: none;
  user-select: none;
  background:
    radial-gradient(70% 55% at 50% 84%, ${R4_POOL}, transparent 68%),
    repeating-linear-gradient(60deg, ${R4_GRID} 0 1px, transparent 1px 76px),
    repeating-linear-gradient(-60deg, ${R4_GRID} 0 1px, transparent 1px 76px),
    linear-gradient(180deg, ${G4_TOKENS.stage1}, ${G4_TOKENS.stage2});
  color: ${G4_TOKENS.ink};

  &:active {
    cursor: grabbing;
  }

  /* idle / archive / replay / reduced：立方体循环动效全停（组契约 §六）。 */
  &[data-motion-active='0'] [data-highlight-sweep],
  &[data-motion-active='0'] [data-orbit-arc] {
    animation: none !important;
  }

  @media (prefers-reduced-motion: reduce) {
    &,
    & * {
      animation: none !important;
      transition: none !important;
    }
  }
`

const Canvas = styled.div`
  position: absolute;
  inset: 0;
  min-width: 0;
  min-height: 0;
`

const World = styled.div`
  position: absolute;
  inset: 0;
  transform-origin: 0 0;
  will-change: transform;
`

/** R9 ghost overlay 容器（非桶 / 非 VM 字段；计数 = 已挂载 ghost 数）。 */
const GhostLayer = styled.div`
  position: absolute;
  inset: 0;
  z-index: 1;
  pointer-events: none;
`

/**
 * R5-03 安全区容器：标签层可用宽 = stage 宽 − 右侧详情列（`$safeRight`）。
 * 只收缩标签求解/浮层避让的可用宽；不裁剪溢出（标签仍可视觉越界，但求解器会把它们放回安全区）。
 */
const LabelSafeRegion = styled.div<{ $safeRight: number }>`
  position: absolute;
  inset: 0;
  right: ${(p) => p.$safeRight}px;
  z-index: 5;
  pointer-events: none;
`

const Rails = styled.svg`
  position: absolute;
  overflow: visible;
  pointer-events: none;

  path {
    fill: none;
    stroke: ${G4_TOKENS.line};
    stroke-width: 0.9;
  }
  /* 台地菱形（每层一条，仅视觉；gap = 3.12*baseL）。 */
  path.terrace {
    stroke-width: 0.7;
    opacity: 0.55;
  }
  path.edge {
    stroke-width: 1.05;
    stroke-linecap: round;
    stroke-linejoin: round;
    opacity: 0.55;
  }
  /* 分支 A/B/C/D 配色（样张 --branch-a..d）。 */
  path.branch-a {
    stroke: ${BRANCH_COLORS.a};
  }
  path.branch-b {
    stroke: ${BRANCH_COLORS.b};
  }
  path.branch-c {
    stroke: ${BRANCH_COLORS.c};
  }
  path.branch-d {
    stroke: ${BRANCH_COLORS.d};
  }
  /* 桶语义（在分支色之后，保持既有 running / terminated 观感）。 */
  path.hot {
    stroke: rgba(180, 118, 47, 0.55);
  }
  path.dead {
    stroke: rgba(165, 84, 62, 0.55);
    stroke-dasharray: 2 2;
  }
  path[data-edge-dim='true'] {
    opacity: 0.15;
  }
  /* R5-23：新节点入边描边生长（700ms 一次性；reduced 由 Stage 媒体查询全停）。 */
  path.edge[data-cluster-rail-fresh='1'] {
    stroke-dasharray: 1;
    animation: ${clusterRailGrow} 700ms cubic-bezier(0.2, 0.7, 0.2, 1) 1 both;
  }
  circle.flow-dot {
    fill: ${G4_TOKENS.amber};
    opacity: 0.85;
  }
`

/** R9 usage 徽标：绝对定位在节点右上角（AnchorLayer 的 0×0 原点内，不改变布局）。 */
const UsageBadge = styled.span`
  display: inline-block;
  z-index: 2;
  padding: 0 3px;
  border: 1px solid ${G4_TOKENS.lineStrong};
  border-radius: 6px;
  background: ${G4_TOKENS.raised2};
  color: ${G4_TOKENS.ink};
  font-size: 9px;
  font-weight: 700;
  line-height: 1.3;
  white-space: nowrap;
`

/**
 * F701-a W2：0×0 锚点层。NodeWrap 改为 hit box 后，把子元素的绝对定位参照系钉回
 * **原节点原点**（NodeWrap 改造前的 (0,0)）：`AnchorLayer` 位于 hit box 内的
 * `(anchorLeft, anchorTop)`，其 0×0 原点 = 原 NodeWrap 原点 ⇒ 子元素逐像素不变。
 */
const AnchorLayer = styled.div<{ $left: number; $top: number }>`
  position: absolute;
  left: ${(p) => p.$left}px;
  top: ${(p) => p.$top}px;
  width: 0;
  height: 0;
`

const NodeWrap = styled.div<{
  $x: number
  $y: number
  $w: number
  $h: number
  $root: boolean
  $selected: boolean
  $dim: boolean
  $ancestor: boolean
}>`
  position: absolute;
  left: ${(p) => p.$x}px;
  top: ${(p) => p.$y}px;
  z-index: ${(p) => (p.$selected ? 4 : p.$root ? 3 : 2)};
  width: ${(p) => p.$w}px;
  height: ${(p) => p.$h}px;
  color: ${G4_TOKENS.ink};
  cursor: pointer;
  opacity: ${(p) => (p.$dim ? 0.28 : p.$ancestor ? 0.72 : 1)};

  &:focus-visible {
    outline: 1px solid rgba(90, 74, 52, 0.8);
    outline-offset: 3px;
  }

  /* P0-7：hover / 选中必须有节点自身可见反馈（存在性可机判；样式克制）。
     F701-a W2：子 SVG 现挂在 AnchorLayer 下，选择器经 AnchorLayer 保持等价。 */
  &[data-hovered='true'] ${AnchorLayer} > svg {
    filter: drop-shadow(0 0 3px rgba(180, 118, 47, 0.55));
  }

  &[data-selected='1'] ${AnchorLayer} > svg {
    filter: drop-shadow(0 0 4px rgba(180, 118, 47, 0.85));
  }

  /* SUP-R9-05：真实节点替换后 120ms 淡入（ghost 同帧移除；首帧 ≥0.6 防视觉空洞）。
     reduced-motion 由 Stage 媒体查询全停动画 ⇒ NodeWrap opacity:1 即首帧 1.0。 */
  &[data-cluster-growth='1'] ${AnchorLayer} > svg {
    animation: ${clusterFadeIn} ${REAL_FADE_IN_MS}ms cubic-bezier(0.2, 0.7, 0.2, 1) 1 both;
  }
`
