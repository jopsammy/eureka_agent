/**
 * Card model helpers (recovered 2026-10-26 after accidental src loss).
 * Behavior preserved from `dist/index.js`; types from the frozen `.d.ts`.
 */
import type { ClusterTreeNodeVM, ClusterTreeVM } from '../domain/clusterTree'
import type { Lifecycle } from '../domain/sessionStatusView'
import {
  runStateFromOwnActivityGuarded,
  subtreeActivityIsActive,
  type SubagentState,
  type SubtreeActivity
} from '../domain/state'
import { colorForRole, visualMarkOf } from './subagentVisual'

export const errorMessageOf = (error: unknown): string =>
  error instanceof Error && error.message.trim() !== ''
    ? error.message
    : typeof error === 'string' && error.trim() !== ''
      ? error
      : '未知错误'

const VM_INDEX = new WeakMap<ClusterTreeNodeVM, ClusterTreeVM>()

export const registerClusterVm = (vm: ClusterTreeVM): void => {
  for (const id of vm.order) {
    const node = vm.nodes[id]
    if (node) VM_INDEX.set(node, vm)
  }
}

export const clusterVmOf = (node: ClusterTreeNodeVM): ClusterTreeVM | null => VM_INDEX.get(node) ?? null

export const countDescendants = (vm: ClusterTreeVM | null, nodeId: string): number => {
  if (!vm) return 0
  const seen = new Set<string>([nodeId])
  const queue = [...(vm.nodes[nodeId]?.children ?? [])]
  let count = 0
  while (queue.length > 0) {
    const id = queue.shift() as string
    if (seen.has(id)) continue
    seen.add(id)
    const node = vm.nodes[id]
    if (node) {
      count += 1
      queue.push(...node.children)
    }
  }
  return count
}

export const recordStateLabel = (state: string): string =>
  state === 'cancelled' ? '已取消' : state === 'failed' ? '已失败' : state

export type NodeDetailMode = 'compact' | 'full'

export const resolveDetailMode = (
  explicit: NodeDetailMode | undefined,
  fullscreen: boolean
): NodeDetailMode => explicit ?? (fullscreen ? 'full' : 'compact')

export const isLiveToolState = (state: string): boolean => state === 'running' || state === 'spawning'

export const detailEmptyTextOf = (state: string): string =>
  isLiveToolState(state) ? '正在链接拟态神经网络集群…' : '数据未接入'

export const lastToolOf = (childDetail: { lastTool?: string | null } | null | undefined): string | null => {
  const text = childDetail?.lastTool
  return typeof text === 'string' && text.trim() !== '' ? text.trim() : null
}

export const TERMINABLE_STATES: ReadonlySet<string> = new Set([
  'running',
  'spawning',
  'settling',
  'blocked'
])

export const isTerminableState = (state: string): boolean => TERMINABLE_STATES.has(state)

/**
 * f39 W3（activity-scoped 终止入口门）：
 * - 有 cherry 聚合 `subtreeActivity` ⇒ **只看子树活动**（active 或 activityUnknown ⇒ 可终止；
 *   全静默 ⇒ 禁用）。target 自身 run 态不构成门（activity-scoped）。
 * - 无聚合（API 缺失 / 尚未探测）⇒ 回退节点自身 run 态（旧口径，不伪造活动）。
 *
 * 唯一口径，供行视图 / 详情卡 / 动作面板共用；不得在调用点另写一套判定。
 */
export const subtreeTerminableOf = (
  node: Pick<ClusterTreeNodeVM, 'state' | 'terminated'>,
  activity?: SubtreeActivity | null
): boolean =>
  activity ? subtreeActivityIsActive(activity) : !node.terminated && isTerminableState(node.state)

export const terminateBlockedReasonOf = (state: string): string | null =>
  isTerminableState(state)
    ? null
    : state === 'succeeded'
      ? '已完成，无需终止'
      : state === 'failed'
        ? '已终止（终态不可逆）'
        : state === 'cancelled'
          ? '已取消（终态不可逆）'
          : state === 'requested'
            ? '已请求，等待启动后可终止'
            : '未知状态，不提供终止'

export type NodeOutputKind = 'running' | 'completed' | 'failed' | 'terminated'

export const outputKindOf = (state: string): NodeOutputKind =>
  state === 'succeeded'
    ? 'completed'
    : state === 'failed'
      ? 'failed'
      : state === 'cancelled'
        ? 'terminated'
        : 'running'

export const previewOf = (
  markdown: string | null | undefined,
  fallback: string,
  maxLines = 1
): string => {
  const text = typeof markdown === 'string' ? markdown : ''
  const lines = text
    .split('\n')
    .map((line) => line.replace(/^[#>*\-\s]+/u, '').trim())
    .filter((line) => line !== '')
  const picked = lines.slice(0, Math.max(1, maxLines)).join(' ')
  const out = picked !== '' ? picked : fallback
  return out.length > 72 ? `${out.slice(0, 72)}…` : out
}

export const branchOf = (
  node: ClusterTreeNodeVM,
  vm: ClusterTreeVM
): { label: string; title?: string } | null => {
  if (node.depth <= 1 || node.parentId === null) return null
  let cursor = node
  let guard = 0
  while (cursor.parentId !== null && cursor.parentId !== vm.rootId) {
    const parent = vm.nodes[cursor.parentId]
    if (!parent || guard > vm.order.length) return null
    cursor = parent
    guard += 1
  }
  if (cursor.parentId === null) return null
  const label = cursor.displayName || cursor.id
  return { label, title: label }
}

export const createdLabelOf = (createdAt: string | null | undefined): string | null => {
  if (!createdAt || createdAt.trim() === '') return null
  const match = /^(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2})/.exec(createdAt)
  return match ? `${match[2]}-${match[3]} ${match[4]}:${match[5]}` : createdAt
}

// ============ R15 W2-E2：节点四态与 stopped 原因（view 投影，不改 9 态状态机） ============

/**
 * 节点**用户可见主状态**（R15 spec §2.4 / C-4..C-8）。
 *
 * `completed / terminated / failed / human_terminated / mechanical_stop` **只是 `stopped` 的原因**，
 * 不是主状态（F-5：`unknown` 也不得合并进 `stopped`）。
 *
 * 放置说明：四态是渲染层投影，不放 `domain/state.ts` 导出——domain barrel 受
 * `domainParity.r9.test.ts`（冻结 dist 仲裁）约束，新增导出会制造非本叶的 parity 红。
 */
export type NodeLifecycle = 'preparing' | 'running' | 'stopped' | 'unknown'

/** `stopped` 的原因（审计/归因字段；不得冒充主状态）。 */
export type NodeStoppedReason =
  | 'completed'
  | 'terminated'
  | 'failed'
  | 'human_terminated'
  | 'mechanical_stop'

export interface NodeLifecycleView {
  lifecycle: NodeLifecycle
  /** 仅 `lifecycle === 'stopped'` 时非空；其余一律 null。 */
  stoppedReason: NodeStoppedReason | null
}

const NODE_LIFECYCLE_LABELS: Record<NodeLifecycle, string> = {
  preparing: '准备中',
  running: '在动',
  stopped: '停了',
  unknown: '状态不明'
}

const NODE_STOPPED_REASON_LABELS: Record<NodeStoppedReason, string> = {
  completed: '已完成',
  terminated: '已终止',
  failed: '失败',
  human_terminated: '人类终止',
  mechanical_stop: '机械停止'
}

const STOPPED_REASON_OF_STATE: Partial<Record<SubagentState, NodeStoppedReason>> = {
  succeeded: 'completed',
  cancelled: 'terminated',
  failed: 'failed'
}

/** 终态原因细分：审计 cause 可覆盖基础原因（仍是 `stopped` 的原因，不是主状态）。 */
export const stoppedReasonOf = (
  state: SubagentState,
  cause?: string | null
): NodeStoppedReason | null => {
  const base = STOPPED_REASON_OF_STATE[state] ?? null
  if (base === null) return null
  if (cause === 'human_terminated') return 'human_terminated'
  if (cause === 'mechanical_stop') return 'mechanical_stop'
  return base
}

/**
 * 9 态 → 四态（纯函数）：
 * - requested/spawning/running/blocked/settling ⇒ `running`（真实 child 在动/启动中；有 childSessionId 即不是 preparing）；
 * - succeeded/failed/cancelled ⇒ `stopped` + 原因；
 * - unknown ⇒ `unknown`（**绝不 stopped**）。
 */
export const lifecycleOfRunState = (
  state: SubagentState,
  cause?: string | null
): NodeLifecycleView => {
  switch (state) {
    case 'requested':
    case 'spawning':
    case 'running':
    case 'blocked':
    case 'settling':
      return { lifecycle: 'running', stoppedReason: null }
    case 'succeeded':
    case 'failed':
    case 'cancelled':
      return { lifecycle: 'stopped', stoppedReason: stoppedReasonOf(state, cause) }
    case 'unknown':
    default:
      return { lifecycle: 'unknown', stoppedReason: null }
  }
}

// ============ 模块17 叶2：`NodeLifecycle ↔ 内核 lifecycle` 映射成文（基线 §二2.2） ============

/**
 * 内核 `lifecycle` 投影（会话 run 骨架）。
 * `unknown` 是「未判定」哨兵——**不在** canonical `Lifecycle` 单值枚举内，故用并集显式标注，
 * 防止把 `unknown` 压扁为 failed / interrupted / completed 任一终态。
 */
export type KernelLifecycleProjection = Lifecycle | 'unknown'

/**
 * 粒度声明（2026-12-15 canonical 对齐）：`NodeLifecycle` 粒度**只到 lifecycle**，
 * 不承载 liveness / suspend_kind 子轴 —— 映射结果显式携带 null，绝不臆造 active/suspended/stalled。
 */
export const NODE_LIFECYCLE_GRANULARITY = 'lifecycle-only' as const

export interface KernelLifecycleProjectionView {
  lifecycle: KernelLifecycleProjection
  /** 仅映射为 `interrupted` 时可能非 null：true=可续 / false=不可续 / null=不可判定（不臆测）。 */
  resumable: boolean | null
  /** NodeLifecycle 无 liveness 语义：恒 null（不臆造 active/suspended/stalled）。 */
  liveness: null
  /** 仅 liveness=suspended 适用的 suspend_kind：本粒度无此证据，恒 null（不臆造）。 */
  suspendKind: null
}

/**
 * `NodeLifecycle(+NodeStoppedReason) → 内核 lifecycle` 纯映射（对照基线 §二2.2）。
 *
 * | NodeLifecycle (+reason) | ↔ lifecycle |
 * |---|---|
 * | `preparing` | `starting`（尚未进入 turn） |
 * | `running` | `running`（进度落 liveness 子轴 active/suspended/stalled） |
 * | `stopped` + `completed` | `completed` |
 * | `stopped` + `failed` | `failed` |
 * | `stopped` + `terminated` / `human_terminated` | `interrupted`(resumable=false)（显式终止，不复活） |
 * | `stopped` + `mechanical_stop` | `interrupted`(resumable=null)（可续性视 cause，不臆测） |
 * | `stopped` + 无原因 | `interrupted`(resumable=null)（保守归终态族） |
 * | `unknown` | **未判定**（不压扁；不进入任一终态） |
 *
 * 边界：`NodeLifecycle` 粒度只到 lifecycle，不携带 liveness/suspend_kind（返回恒 null）；
 * `resumable` 三态保留（true/false/null）；`unknown` 是未判定哨兵，不压扁为任一终态。
 * 本函数是**投影/展示映射**，不是 canonical 死亡/可续裁决；canonical 可续判据以
 * `lifecycle=interrupted ∧ terminal_resumable===true` 为准（且 unknown≠dead）。
 *
 * 纯函数、零 I/O；不改既有 9 态状态机与 `NodeLifecycleView` 行为。
 */
export const nodeLifecycleToKernelLifecycle = (
  view: NodeLifecycleView
): KernelLifecycleProjectionView => {
  const project = (
    lifecycle: KernelLifecycleProjection,
    resumable: boolean | null
  ): KernelLifecycleProjectionView => ({ lifecycle, resumable, liveness: null, suspendKind: null })
  switch (view.lifecycle) {
    case 'preparing':
      return project('starting', null)
    case 'running':
      // 进度子轴（liveness/suspend_kind）在 canonical 四轴内独立承载；NodeLifecycle 无此粒度 ⇒ null。
      return project('running', null)
    case 'stopped':
      switch (view.stoppedReason) {
        case 'completed':
          return project('completed', null)
        case 'failed':
          return project('failed', null)
        case 'terminated':
        case 'human_terminated':
          // 用户 / 治理显式终止 = 中断不可续（承基线 §二2.2）。
          return project('interrupted', false)
        case 'mechanical_stop':
          // 机械停止可续性视 cause；此处不给原因细节 ⇒ 不臆测（null）。
          return project('interrupted', null)
        default:
          // stopped 但无原因：保守归终态族，可续性不臆测。
          return project('interrupted', null)
      }
    case 'unknown':
    default:
      // 未判定：绝不压扁为 failed / interrupted / completed。
      return project('unknown', null)
  }
}

export interface NodeLifecycleOptions {
  /** 已确认终态事实的 endedAt（ISO）；缺省 ⇒ 新 run 可直接覆盖旧终态（复活语义）。 */
  terminalEndedAt?: string | null
  /** 已确认终态事实的 runId（用于区分新旧 run）。 */
  terminalRunId?: string | null
  /** 终态原因（审计字段）。 */
  cause?: string | null
}

/**
 * 节点四态解析（含 run incarnation 复活）：
 * 1. 节点**自身**有活动 run（`runningRuns.sessionId === node.id`）⇒ 以该 run 覆盖旧终态
 *    （`stopped → running`，新 run）；stale 快照由 `runStateFromOwnActivityGuarded` 的终态事实门压制。
 * 2. 否则按最近 run 状态映射（`unknown` 保持 unknown）。
 */
export const nodeLifecycleOf = (
  node: Pick<ClusterTreeNodeVM, 'id' | 'state'>,
  activity?: SubtreeActivity | null,
  options: NodeLifecycleOptions = {}
): NodeLifecycleView => {
  const terminalEndedAt = options.terminalEndedAt ?? null
  const terminalRunId = options.terminalRunId ?? null
  const own = runStateFromOwnActivityGuarded(node.id, activity, {
    staticState: node.state,
    terminalEndedAt,
    terminalRunId
  })
  const staticTerminal =
    node.state === 'succeeded' || node.state === 'failed' || node.state === 'cancelled'
  // N13：静态终态 + 无终态事实（endedAt/runId 均缺失）⇒ 不用活动快照洗回运行中（fail-closed）；
  // 新 run 的复活由宿主 state 更新承载（或调用方提供终态事实以证明 run 边界）。
  const hasTerminalFact =
    (typeof terminalEndedAt === 'string' && terminalEndedAt !== '') ||
    (typeof terminalRunId === 'string' && terminalRunId !== '')
  const effective = own !== null && (!staticTerminal || hasTerminalFact) ? own : node.state
  return lifecycleOfRunState(effective, effective === node.state ? options.cause : null)
}

export interface LifecycleTransitionOptions {
  /** true = 同一 run 内；false = 新 run / 新 incarnation。 */
  sameRun: boolean
}

/**
 * 四态迁移合法性（纯函数）：
 * - `stopped → running` **只在 run 边界**（`sameRun=false`）合法；同一 run 内无 `terminal → running` 边；
 * - `running → stopped / unknown` 合法；`unknown → running / stopped` 合法（证据恢复）；
 * - 任何状态不得迁回 `preparing`（preparing 只在真实 childSessionId 到达前存在）。
 */
export const isLifecycleTransitionAllowed = (
  from: NodeLifecycle,
  to: NodeLifecycle,
  options: LifecycleTransitionOptions
): boolean => {
  if (from === to) return true
  if (to === 'preparing') return false
  if (from === 'preparing') {
    if (to === 'running') return options.sameRun === false
    return to === 'unknown'
  }
  if (from === 'running') return to === 'stopped' || to === 'unknown'
  if (from === 'stopped') {
    if (to === 'running') return options.sameRun === false
    return to === 'unknown'
  }
  // unknown：证据恢复为新 run 或最近 run 终态。
  return to === 'running' || to === 'stopped'
}

export const nodeLifecycleLabel = (view: NodeLifecycleView | NodeLifecycle): string =>
  NODE_LIFECYCLE_LABELS[typeof view === 'string' ? view : view.lifecycle]

export const nodeStoppedReasonLabel = (reason: NodeStoppedReason | null): string | null =>
  reason === null ? null : NODE_STOPPED_REASON_LABELS[reason]

/** 节点级提示（状态不明 ⇒ 只刷新/重试；停了 ⇒ 可复活；准备中 ⇒ 占位）。 */
export const nodeLifecycleHintOf = (view: NodeLifecycleView): string | null => {
  if (view.lifecycle === 'preparing') return '准备中（占位，不可点击/不可停）'
  if (view.lifecycle === 'unknown') return '状态不明（可刷新/重试）'
  if (view.lifecycle === 'stopped') {
    const reason = nodeStoppedReasonLabel(view.stoppedReason)
    return reason === null ? '停了（可复活）' : `停了（${reason}；可复活）`
  }
  return null
}

/** preparing 不可点击；真实节点（running/stopped/unknown）可进入真实 child。 */
export const isNodeLifecycleClickable = (lifecycle: NodeLifecycle): boolean =>
  lifecycle !== 'preparing'

/** 节点级终止门：只有 `running` 可停；unknown 只能刷新/重试（activity-scoped 子树停仍由 f39 门负责）。 */
export const canTerminateLifecycle = (lifecycle: NodeLifecycle): boolean =>
  lifecycle === 'running'

/**
 * UI 复活入口门：只有 `stopped` 可发起新 run；unknown 不得执行已停语义。
 *
 * 边界声明：本函数**不是** canonical 死亡/可续判据 —— canonical 可续以
 * `lifecycle=interrupted ∧ terminal_resumable===true` 为准，`unknown` 不可判定既非死亡亦非可续；
 * `stopped` 仅表示最近 run 有终态记录（UI 可发起新 run），与 `resumable=false` 不等价。
 */
export const canReviveLifecycle = (lifecycle: NodeLifecycle): boolean =>
  lifecycle === 'stopped'

// Keep visual helpers reachable for older call sites.
export { colorForRole, visualMarkOf }
