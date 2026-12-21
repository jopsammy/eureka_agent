/**
 * collector/ 类型面——snapshot/frames 契约的 TS 投影 + 探针编排类型（f9 T4）。
 *
 * 纪律：
 * - 本层零 Electron、零 Node 特有 API（depDag 断言钉死）；宿主能力全部经
 *   BlackboxHost / ProbeExecutors 依赖注入（cherry 侧真身 = services/blackbox/）。
 * - 类型逐字段对齐 public/schema/blackbox/snapshot.schema.json @1.0.0 与
 *   frames.schema.json @1.0.0（probes 投影见 shared/probesRegistry.ts @1.0.1）。
 * - 隐私口径（#9 裁决）：事件摘要/治理摘要入快照前必经 sanitizeSummary
 *   （路径只留末段文件名）；本层是唯一收口点。
 */

import type { ChainLineState, ChainMember, FiveState, Observation } from '../shared/types'

// ---------------------------------------------------------------------------
// snapshot.schema.json @1.0.0 投影
// ---------------------------------------------------------------------------

export interface SnapshotMeta {
  capturedAtMs: number
  uptimeMs: number
  schemaVersion: '1.10.0'
  distMd5: { blackbox: string | null; idePanel: string | null }
}

export type ProcessBusMember = ChainMember | 'DEV'

export interface ProcessBusRow {
  member: ProcessBusMember
  state: FiveState
  latencyMs: number | null
  asOfMs: number
  enabledWhen?: string | null
  detail?: Record<string, unknown> | null
}

export interface SnapshotChainLine {
  pulseAgeMs: number | null
  state: ChainLineState
  T_path_ok_ms: number
  asOfMs: number
}

/**
 * 会话状态（sessionRing.sessions[].status；对齐 snapshot.schema.json @1.9.0 enum）。
 *
 * `cancelled`（1.9.0 MINOR / M13 H1=A）= **人类/治理终止的非失败终态**——读取方必须原值
 * 透传/显式映射，**不得折叠成 `failed`（失败）或 `succeeded`（完成）**。词表外值仍按既有
 * fail-closed 口径处理（不猜、不归入任一已知态）。
 *
 * canonical 词汇对齐（2026-12-15 anyaforger-full-wiring U1b）：
 * - 本类型属**黑盒观测域词汇**（宿主 listSessions/childStatus 观测），不是 canonical 四轴真相；
 *   黑盒仅观察/非关键路径，不参与运行期防呆，不构成死亡证据源；
 * - 与 canonical 的语义对齐见 `mapSessionStatusToCanonicalAxes`：
 *   `cancelled → interrupted(terminal_resumable=false)`；`unknown → 观测未知（lifecycle=null，不判死/不压终态）`。
 */
export type SessionStatus =
  | 'idle'
  | 'opening'
  | 'running'
  | 'stopping'
  | 'succeeded'
  | 'failed'
  | 'cancelled'
  | 'unknown'

/**
 * 黑盒仅观察/非关键路径声明（2026-12-15 U1b；模块10 红线：黑盒必须是真相、不得进关键路径）。
 * - 不参与运行期防呆/判死/终止/写会话终态；
 * - 不构成死亡证据源（dead 只来自独立死亡证据：进程退出/独立终态）。
 */
export const BLACKBOX_NON_CRITICAL_PATH = true as const
export const BLACKBOX_IS_DEATH_EVIDENCE_SOURCE = false as const
export const BLACKBOX_SESSION_STATUS_DOMAIN = 'observation-only' as const

/** canonical 生命周期的黑盒词汇投影值域（null = 观测未知/不可判定，不压终态）。 */
export type SessionStatusCanonicalLifecycle =
  | 'starting'
  | 'running'
  | 'completed'
  | 'failed'
  | 'interrupted'
  | null

/**
 * 黑盒观测域 `SessionStatus` → canonical 词汇投影（**仅词汇对齐，不是判死/终态判据**）。
 * `observationOnly: true` 为字面量声明：调用方不得据此执行任何处置/判死。
 */
export interface SessionStatusCanonicalProjection {
  readonly lifecycle: SessionStatusCanonicalLifecycle
  readonly terminalResumable: boolean | null
  readonly observationOnly: true
}

/**
 * 八态对齐表（成文映射）：
 * - idle/opening → starting（未进入 turn）；running/stopping → running（非终态过渡）；
 * - succeeded → completed；failed → failed；
 * - cancelled → interrupted(resumable=false)（人类/治理显式终止）；
 * - unknown → lifecycle=null（观测未知，不判死/不压终态）。
 */
export const SESSION_STATUS_CANONICAL_MAP: Readonly<
  Record<SessionStatus, SessionStatusCanonicalProjection>
> = {
  idle: { lifecycle: 'starting', terminalResumable: null, observationOnly: true },
  opening: { lifecycle: 'starting', terminalResumable: null, observationOnly: true },
  running: { lifecycle: 'running', terminalResumable: null, observationOnly: true },
  stopping: { lifecycle: 'running', terminalResumable: null, observationOnly: true },
  succeeded: { lifecycle: 'completed', terminalResumable: null, observationOnly: true },
  failed: { lifecycle: 'failed', terminalResumable: null, observationOnly: true },
  cancelled: { lifecycle: 'interrupted', terminalResumable: false, observationOnly: true },
  unknown: { lifecycle: null, terminalResumable: null, observationOnly: true }
}

/** 词表外输入 fail-closed 回退 `unknown`（不猜、不折成终态/死亡）。 */
export function mapSessionStatusToCanonicalAxes(status: SessionStatus): SessionStatusCanonicalProjection {
  return SESSION_STATUS_CANONICAL_MAP[status] ?? SESSION_STATUS_CANONICAL_MAP.unknown
}

export interface SessionRingEntry {
  sessionId: string
  parentSessionId?: string | null
  kind: 'main' | 'child'
  status: SessionStatus
  /** 1.3.0（E29-α）：会话来源投影（sessions.source 列；缺省 = 数据源未回传）。 */
  source?: string | null
  asOfMs: number
}

export type ModuleUnitId = 'U0' | 'U1' | 'U2' | 'U3' | 'U4' | 'U5' | 'U5p' | 'U6' | 'U7' | 'M8' | 'M9' | 'HSG' | 'CUI'

export interface ModuleMatrixCell {
  unitId: ModuleUnitId
  state: FiveState
  lastActivityAtMs: number | null
  reason?: string | null
  enabledWhen?: string | null
}

/** 待裁决明细条目（governance.pendingList，1.3.0 E29-α P0-C；#9 脱敏：targetTail 只留末段）。 */
export interface PendingListItem {
  submissionId: string
  submissionType?: string | null
  status?: string | null
  targetTail?: string | null
  createdAtMs?: number | null
  ageMs?: number | null
}

export interface GovernanceSection {
  pendingCount: number | null
  lockRoot: string | null
  lastEventSummary: string | null
  reason?: string | null
  /** 1.3.0（E29-α P0-C）：待裁决明细——与 pendingCount 同源同 48h 新鲜窗；null = 与 pendingCount 同因不可达。 */
  pendingList?: Array<PendingListItem> | null
  asOfMs: number
}

export interface EventTailItem {
  seq: number
  atMs: number
  source: string
  type: string
  summary: string
}

export interface EventTailSection {
  events: EventTailItem[]
  seqCursor: number | null
  channelAlive: boolean | null
  /** 1.4.0（E29-β P1-B）：本快照 events 窗内首行 seq（与 seqCursor 配对判截断）。 */
  firstSeq?: number | null
  /** 1.4.0（E29-β P1-B）：内存环已驱逐旧事件累计计数（null = 未统计）。 */
  droppedCount?: number | null
  /** 1.4.0（E29-β P1-B）：SUPPRESSED_TYPES 六类累计计数（不再完全消失）。 */
  suppressedCount?: number | null
  /** 1.4.0（E29-β P1-B）：被聚合入聚合行的事件累计计数。 */
  aggregatedCount?: number | null
  asOfMs: number
}

/**
 * 活动直方图（snapshot 1.2.0 MINOR，2026-09-21 人类裁决）：TIMELINE 的独立
 * 强度真相源——按底层发生数计数，与事件缓冲驱逐彻底解耦（恒一根柱的结构性根治）。
 * bySource 键词表 = kernel/watcher/governance/gate/session（shared/eventPolicy）。
 */
export interface ActivityHistogramSection {
  bucketMs: number
  buckets: Array<{ startMs: number; total: number; bySource: Record<string, number> }>
}

/**
 * U6 裁决卡卡态读数（snapshot 1.5.0 rendererProbe.u6Card，E29-β T9-N6d #4）。
 *
 * 依赖边界（模块10 AGENTS.md §3.2）：模块10 不 import cherry/u6 源码——本类型在模块10 内
 * 独立定义；运行时读数由 cherry 渲染层 `blackboxHost.ts` 读 `u6Adjudication` store +
 * U6 中心 DOM 后经可选 dep 注入（无跨模块依赖边）。与契约 rendererProbe.u6Card 同形。
 */
export interface U6CardReading {
  /** 卡当前是否在场渲染（DOM 真值：data-testid=u6-adjudication-center）。 */
  present: boolean
  /** 卡归属会话 id（#9：只留 id 形态本身）。 */
  sessionId?: string | null
  /** E9/E26 收纳态（DOM 真值）。 */
  level?: 'dot' | 'bar' | 'panel' | 'hidden' | null
  /** 是否已最小化（E26 hidden 第四态）。 */
  hidden: boolean
  /** 当前会话待裁决计数（与 U6AdjudicationCenter 同口径）。 */
  pendingCount: number
}

/**
 * 集群树 UI 观测面（2026-10-25，add-only；**契约位待 s0601**——public/schema/blackbox/
 * snapshot.schema.json 的 rendererProbe 仍为 additionalProperties:false，本类型先只做采集侧）。
 *
 * 依赖边界（模块10 AGENTS.md §3.2）：模块10 不 import 模块12 源码——只读模块12 已有的
 * add-only DOM 机判锚（`data-cluster-tree-*` / `data-cluster-node` / `data-cluster-bucket` /
 * `data-cluster-terminated` / `data-selected` / `data-archive-history-count`）。
 * 值域桶 = 模块12 `bucketOfState` 的 6 桶（running/blocked/requested/completed/terminated/unknown）。
 *
 * 诚实口径（I3/I5）：
 * - 集群树 UI 锚点完全不存在 → 返回 null → 上报帧不写本键（不是 present:false 冒充「已观测」）；
 * - 面板关闭 → open=false 且计数全 0（不残留/不伪造节点）；
 * - `terminalFactsCount` = UI 投影的终止事实（data-cluster-terminated=true），不是宿主
 *   sessionStorage terminalFacts 的私面读数；后者不可由 DOM 真值替代，不冒充。
 */
export type ClusterTreeBucket = 'running' | 'blocked' | 'requested' | 'completed' | 'terminated' | 'unknown'

export interface ClusterTreeReading {
  /** 集群树面板 DOM 是否在场（data-cluster-tree-panel / data-cluster-panel-root）。 */
  present: boolean
  /** 触发按钮 data-cluster-tree-open=true（面板仅在打开时挂载）。 */
  open: boolean
  /** 触发按钮呼吸态（data-cluster-tree-trigger：active/idle）。 */
  triggerState: 'active' | 'idle' | null
  /** 触发按钮静态提示（title / aria-label；不含动态敏感文本）。 */
  triggerTip: string | null
  /** 当前 VM 根节点 id（depth=0；#9 只留 id 形态）。 */
  activeRootId: string | null
  /** 去重后的节点的数量（同一 id 的外框 + 行只计一次）。 */
  nodeCount: number
  runningCount: number
  terminatedCount: number
  /** 当前选中节点 id（data-selected=1，卡片 data-cluster-card 兜底）。 */
  selectedNodeId: string | null
  /** UI 投影终止事实计数（data-cluster-terminated=true）。 */
  terminalFactsCount: number
  /** 回合归档快照数（data-archive-history-count）。 */
  archivedSnapshotCount: number
  /** 状态桶摘要（6 桶全量，缺失桶补 0）。 */
  buckets: Record<ClusterTreeBucket, number>
}

/**
 * prompt 提交意图/结果三值读数（snapshot 1.6.0 rendererProbe.promptSubmit，f13 E31 / OB-30 残留①）。
 *
 * 依赖边界（模块10 AGENTS.md §3.2）：模块10 不 import cherry 源码——本类型在模块10 内
 * 独立定义；运行时读数由 cherry 渲染层 `promptSubmitProbe`（提交管线事件驱动单例）经
 * `blackboxHost.ts` 可选 dep 注入（无跨模块依赖边）。与契约 rendererProbe.promptSubmit 同形。
 * 三值判读：未提交 = 本键缺席/null；提交失败 = accepted=false + error 类别词；
 * 提交成功 = accepted=true, error=null；在途 = accepted=null（诚实中间态，I3）。
 */
export interface PromptSubmitReading {
  /** 最近一次提交尝试是否经用户输入栏显式提交（false = 重发等非输入栏入口）。 */
  intent: boolean
  /** 内核是否接受（POST 2xx+body=true；显式拒绝=false+error；null=已发出在途）。 */
  accepted: boolean | null
  /** 失败类别词（#9：仅类别，无内容）：api_disabled|http_<status>|no_body|network|aborted|build_error|stream_error。 */
  error?: string | null
  /** 提交意图时刻（epoch ms）。 */
  atMs: number
  /** 生命周期内提交意图累计数（含失败）。 */
  submitCount: number
  /** 提交失败终态累计数。 */
  failCount: number
}

/**
 * 渲染层观测面（snapshot 1.3.0 可选节，E29-α P0-A）。数据源 = 渲染层 1Hz 上报
 * （ipc 1.2.0 blackbox:renderReport）；子字段全可空——渲染层未接线的面 null 诚实（I3），
 * 主进程不代答（I5：渲染层崩死 → 上报停 → 主进程侧 reportAgeMs 增大/节缺席，通道活性自证）。
 */
export interface RendererProbeSection {
  asOfMs: number
  visibility?: string | null
  /** 渲染层本地 PULSE AGE 真值（ChainModel 同源读数）；chainLine.pulseAgeMs 由本值填充。 */
  pulseAgeMs?: number | null
  lineState?: 'continuous' | 'broken' | null
  longTaskCount?: number | null
  longTaskMaxMs?: number | null
  elDelayP50Ms?: number | null
  elDelayP99Ms?: number | null
  hydratedAtMs?: number | null
  blankSuspected?: boolean | null
  activeSessionId?: string | null
  messageCount?: number | null
  monacoReady?: boolean | null
  /** 1.4.0（E29-β P0-B 契约位，本批只写契约、埋点实现在 T9-N6b）：IDE reveal 请求计数（未接线 = null）。 */
  revealRequests?: number | null
  /** 1.4.0（E29-β P0-B 契约位）：已加载树节点计数（未接线 = null）。 */
  treeNodesLoaded?: number | null
  /** 1.4.0（E29-β P0-B 契约位）：编辑器打开累计次数（未接线 = null）。 */
  editorOpenCount?: number | null
  /** 1.4.0（E29-β P0-B 契约位）：末次 reveal 路径末段（#9 脱敏；未接线 = null）。 */
  lastRevealPathTail?: string | null
  /** 1.4.0（E29-β P0-B 契约位）：末次 reveal 来源入口（未接线 = null）。 */
  lastRevealSource?: string | null
  /** 1.5.0（E29-β T9-N6d #1）：会话历史不可用提示条 DOM 在场（渲染层 DOM 真值；未接线 = null）。 */
  historyUnavailableBannerPresent?: boolean | null
  /** 1.5.0（E29-β T9-N6d #4）：U6 裁决卡卡态（未接线 = null）。 */
  u6Card?: U6CardReading | null
  /** 2026-10-25（契约位待 s0601）：集群树 UI 观测面（未接线/锚点缺席 = 不写键）。 */
  clusterTree?: ClusterTreeReading | null
  /** 1.6.0（f13 E31 / OB-30 残留①）：prompt 提交意图/结果三值（未接线/无提交 = null 诚实降级）。 */
  promptSubmit?: PromptSubmitReading | null
  /** 快照时刻 − asOfMs（主进程组装时计算；>2×上报周期 = 通道疑似断流可判）。 */
  reportAgeMs?: number | null
}

/**
 * 回合作用域单回合（snapshot 1.4.0 turnTrace，E29-β P1-A）。
 * 关键：promptAdmittedAtMs（内核收到）与 promptModelVisibleAtMs（送模型可见）可分——
 * 回答「内核收到但未送模型」（OB-30 候选 b）。
 */
export interface TurnTraceTurn {
  turnId: string
  sessionId?: string | null
  promptAdmittedAtMs?: number | null
  promptModelVisibleAtMs?: number | null
  firstToolAtMs?: number | null
  stepCount?: number | null
  endedAtMs?: number | null
  endReason?: string | null
}

/** 回合作用域环（snapshot 1.4.0 可选节，E29-β P1-A；环形最近 N=32，超出淘汰最旧）。 */
export interface TurnTraceSection {
  turns: TurnTraceTurn[]
  asOfMs: number
}

/** 委派子会话明细条目（delegation.children，1.3.0 E29-α P0-C）。 */
export interface DelegationChild {
  /** 核空间 id（agent_session_id，ses_* 形态；空串/缺失 = null 诚实）。 */
  sessionId: string | null
  /** cherry 空间行 id（sessions.id，session_* 形态）——双 id 空间显式并排（OB-34 归因面）。 */
  rowSessionId?: string | null
  parentSessionId?: string | null
  kind: 'main' | 'child'
  governanceType?: string | null
  source?: string | null
  status?: string | null
  registeredAtMs?: number | null
}

/** 治理·委派明细节（snapshot 1.3.0 可选节）。 */
export interface DelegationSection {
  children: DelegationChild[]
  reason?: string | null
  /**
   * children 的采样口径（1.7.0 E50-a 新增可选）：
   * - active_turns = 当前活跃 turn 主会话并集（1.3.0 原口径）；
   * - recent_main_fallback = active 为空时回退「最近活跃主会话」采样（导出天然发生在
   *   空闲窗口——SA0 实证 delegation.children 恒空的根因即采样源瞬时性）；
   * - null/缺席 = 回退后仍无任何子会话（与 reason=no_active_parent 互证）或旧生产者。
   */
  sampledFrom?: 'active_turns' | 'recent_main_fallback' | null
  asOfMs: number
}

/** watcher 自激对照·畸形根标注条目（watcherAudit.malformedRoots[]，1.7.0 E50-d）。 */
export interface MalformedRoot {
  /** 畸形根原文（判定于脱敏前；#9 脱敏由导出侧统一执行）。 */
  root: string
  /** 畸形类别（Windows 参考系）：missing_separator=盘符后无分隔符（d:sandbox）/ not_absolute=非绝对形态 / empty=空串。 */
  issue: 'missing_separator' | 'not_absolute' | 'empty'
  /** 畸形出现在哪个集合（同根两处畸形各记一条）。 */
  scope: 'desired' | 'watched'
}

/** watcher 自激对照节（snapshot 1.7.0 可选节，E50-d / OB-55 缺口④）。 */
export interface WatcherAuditSection {
  /** 期望监听根（宿主 m8 desiredRoots 投影）；null = 源不可达不伪造。 */
  desiredRoots?: ReadonlyArray<string> | null
  /** 实际监听根（最近心跳 heartbeat.watchedRoots 投影）；null = 源不可达。 */
  watchedRoots?: ReadonlyArray<string> | null
  /** desired vs watched 字面差集；任一缺席 = null 不编造。 */
  rootsDiff?: { missing: string[]; extra: string[] } | null
  /** 畸形根机械标注（上界 32，契约 maxItems）；空数组 = 无畸形根。 */
  malformedRoots: MalformedRoot[]
  /** 实际监听根计数显式投影；null = 源不可达。 */
  watchedCount?: number | null
  /** 源不可达原因（如 m8_source_absent）。 */
  reason?: string | null
  asOfMs: number
}

// ---------------------------------------------------------------------------
// snapshot 1.8.0（E57）四节类型——语义化导出与诊断
// ---------------------------------------------------------------------------

/** 会话树节点（tree.nodes[]，1.8.0 E57-a）。边空间 = cherry 行 id（parent 链真实载体）。 */
export interface TreeNode {
  /** 节点 id（cherry 行 id，session_* 形态）。 */
  id: string
  /** 核空间会话 id（agent_session_id，ses_* 形态）——双 id 并排（V 判据对照键）；null = 行未回传。 */
  kernelSessionId: string | null
  /** 父节点 id（同 cherry 行 id 空间）；根 = null。 */
  parentId: string | null
  /** 树深（根 = 0）；null = 不可判（孤儿/环——显式不静默挂根，IV3 I3.1/I3.4）。 */
  depth: number | null
  /** 所在树的根节点 id；null = 不可判。 */
  rootId: string | null
  /** 会话来源（sessions.source 投影；词表外值原样呈现 → anomalies.unknown_form，I11 不冒充）。 */
  origin: string | null
  /** 会话名投影（治理签名 (@Homura subagent) 等形态判读入口）。 */
  agentName: string | null
  /** 节点状态（主 = running|idle；子 = 协调器七态；视野外 = unknown）。 */
  status: string
  /** 行末次更新时刻（截断键）；null = 行未回传。 */
  updatedAtMs: number | null
  /** 四轴 role（F14a E53 契约位——注册表落地前不写入，不冒充）。 */
  role?: string | null
  /** 四轴 authority（E53 契约位，语义同 role）。 */
  authority?: string | null
  /** 并行批次 id（E53/E56 契约位，语义同 role）。 */
  batchId?: string | null
}

/** 会话树节（snapshot 1.8.0 可选节，E57-a / 人类调优 #3）。 */
export interface TreeSection {
  /** 节点集（有界 64；超出按 updatedAtMs 倒序保留最近活跃）。 */
  nodes: TreeNode[]
  /** 全量会话行计数（含截断未入节者——计数是全量真相，nodes 是窗口视图）。 */
  totalCount: number
  /** 被上界截断未入节的节点数。 */
  truncatedCount: number
  /** 组装限制说明（如 rows_lack_row_ids）；数据面正常 = null。 */
  reason: string | null
  asOfMs: number
}

/** 状态转移记录（stateTimeline.transitions[]，1.8.0 E57-b）。 */
export interface StateTransition {
  /** 状态归属会话 id（kernel scope = 核会话 id；lifecycle/coordinator = 子会话核 id）。 */
  sessionId: string
  /** 状态机域：kernel（核 idle/busy/retry）/ coordinator（七态）/ lifecycle（spawned/finished）。 */
  scope: 'kernel' | 'coordinator' | 'lifecycle'
  /** 迁移前态；null = 首见（起点未知，显式不伪造——I3）。 */
  from: string | null
  /** 迁移后态（值域随 scope）。 */
  to: string
  /** 迁移时刻（事件驱动取事件时刻，非采样时刻）。 */
  asOfMs: number
  /** 证据源（事件 type；或 coordinator.diff）。 */
  evidence: string
}

/** 状态转移时间线节（snapshot 1.8.0 可选节，E57-b——「非文本 tail」的结构化形态）。 */
export interface StateTimelineSection {
  /** 迁移记录（环形 256、快照投影最近 128 + droppedTransitions）。 */
  transitions: StateTransition[]
  /** 环形淘汰未入投影的累计计数；null = 未统计（旧生产者）。 */
  droppedTransitions?: number | null
  asOfMs: number
}

/** 逐类型信封字节分布行（envelopeMetrics.byteMetric.byType[]，1.8.0 E57-c）。 */
export interface EnvelopeTypeRow {
  /** 事件 type（分组键）。 */
  type: string
  /** 观测样本数。 */
  count: number
  minBytes: number
  p50Bytes: number
  p99Bytes: number
  maxBytes: number
}

/** 信封度量节（snapshot 1.8.0 可选节，E57-c——对齐 SB0 M1 复算口径，T③ 判据）。 */
export interface EnvelopeMetricsSection {
  byteMetric: {
    /** 字节口径常量（= python_json_dumps_utf8_bytes，与 SB0 M1 基线同表可比）。 */
    measurement: 'python_json_dumps_utf8_bytes'
    /** 逐类型分布（上界 32）。 */
    byType: EnvelopeTypeRow[]
    /** 计入观测的事件总数。 */
    totalEvents: number
    /** 类型数超上界后未单列的事件计数；null = 未溢出。 */
    otherTypesCount?: number | null
  }
  /** subagent 拉起间隔（窄口径代理：task 工具 → subagent-start；窄于 M3 L-A，不冒充）；无样本 = null。 */
  spawnLatency: {
    basis: 'task_tool_to_subagent_start'
    samples: number
    p50Ms: number | null
    p95Ms: number | null
    maxMs: number | null
  } | null
  /** SB0 基线回链（对照入口固定）。 */
  baselineRef: { m1: string; m3: string }
  asOfMs: number
}

/** 异常条目（anomalies.items[]，1.8.0 E57-d）。 */
export interface AnomalyItem {
  /** 异常类别（封闭枚举——未知类别不得映射已知类，I11）。 */
  kind: 'unknown_form' | 'orphan' | 'cycle' | 'depth_mismatch' | 'unauthorized_parent_claim' | 'swallowed_request'
  /** 涉及会话核 id（可判则填）。 */
  sessionId?: string | null
  /** 涉及会话 cherry 行 id（可判则填）。 */
  rowSessionId?: string | null
  /** 人读诊断（含触发值原文/环成员/差额——一键定位呈现面）。 */
  detail: string
  /** 判定依据（如 source_vocabulary_miss / parent_not_in_nodes / claim_vs_structure）。 */
  evidence: string
  detectedAtMs: number
}

/** 检出器三值状态（anomalies.detectors.*，rules-5 三值纪律在检出面的落地）。 */
export interface AnomalyDetectorState {
  /** evaluated = 数据面在场已评估；absent = 数据源缺席不可判定（不当作无异常）。 */
  state: 'evaluated' | 'absent'
  /** absent/部分缺席原因词表（如 tree_absent / pending_list_unreachable / u6_card_absent / route_trace_absent——E58 契约未落地的结构性缺席，常注）。 */
  absentReasons?: string[]
}

/** 异常检出节（snapshot 1.8.0 可选节，E57-d）。 */
export interface AnomaliesSection {
  /** 检出清单（上界 64；空 ≠ 无异常——须与 detectors 三值并读）。 */
  items: AnomalyItem[]
  /** 超出上界未列入的计数；null = 未截断。 */
  truncated?: number | null
  /** 检出器三值状态（structural / unauthorized_claims / swallowed_request）。 */
  detectors: {
    structural: AnomalyDetectorState
    unauthorized_claims: AnomalyDetectorState
    swallowed_request: AnomalyDetectorState
  }
  asOfMs: number
}

export interface BlackboxSnapshot {
  meta: SnapshotMeta
  processBus: ProcessBusRow[]
  chainLine: SnapshotChainLine
  sessionRing: {
    sessions: SessionRingEntry[]
    /** 1.1.0：全量会话总数（计数=全量真相，sessions=窗口视图）。 */
    totalCount?: number
    /** 1.1.0：A 层在跑全量计数（面板「N 运行」数据源）。 */
    activeCount?: number
    /** 1.1.0：窗口截断未入帧数（>0 面板须显式「显示 X/共 Y」）。 */
    omittedCount?: number
    asOfMs: number
  }
  moduleMatrix: { cells: ModuleMatrixCell[]; asOfMs: number }
  governance: GovernanceSection
  eventTail: EventTailSection
  /** 1.2.0：活动直方图（TIMELINE 独立数据源；快照缺失时渲染层如实空态） */
  activityHistogram?: ActivityHistogramSection
  /** 1.3.0（E29-α P0-A）：渲染层观测面（可选——渲染层从未上报则缺席，消费方判降级）。 */
  rendererProbe?: RendererProbeSection
  /** 1.3.0（E29-α P0-C）：治理·委派明细节（可选——宿主无数据源则缺席）。 */
  delegation?: DelegationSection
  /** 1.7.0（E50-d）：watcher 自激对照（可选——宿主无 m8 真相面则缺席，消费方判降级）。 */
  watcherAudit?: WatcherAuditSection
  /** 1.8.0（E57-a）：会话树重建（可选——宿主 sessions 源不可达则缺席）。 */
  tree?: TreeSection
  /** 1.8.0（E57-b）：状态转移时间线（可选——环形迁移记录的结构化投影）。 */
  stateTimeline?: StateTimelineSection
  /** 1.8.0（E57-c）：信封度量（可选——字节口径对齐 SB0 M1 基线）。 */
  envelopeMetrics?: EnvelopeMetricsSection
  /** 1.8.0（E57-d）：异常检出（可选——items 空 ≠ 无异常，须与 detectors 三值并读）。 */
  anomalies?: AnomaliesSection
  /** 1.4.0（E29-β P1-A）：回合作用域环（可选——无核事件则 turns 空）。 */
  turnTrace?: TurnTraceSection
  selfState: { blackboxOnline: boolean }
}

// ---------------------------------------------------------------------------
// frames.schema.json @1.0.0 投影
// ---------------------------------------------------------------------------

export interface PulseFrame {
  kind: 'pulse'
  seq: number
  sentAtMs: number
}

export type ChainNodeState = Exclude<FiveState, 'ABSENT'>

export interface ChainFrameNode {
  member: ChainMember
  state: ChainNodeState
  warmthUntilMs: number | null
  asOfMs: number
}

export interface ChainFrame {
  kind: 'chain'
  nodes: ChainFrameNode[]
  chainLine: { state: ChainLineState; pulseAgeMs: number | null }
  sentAtMs: number
}

export interface SnapshotFrame {
  kind: 'snapshot'
  snapshot: BlackboxSnapshot
  sentAtMs: number
}

// ---------------------------------------------------------------------------
// 探针执行与宿主注入面
// ---------------------------------------------------------------------------

/** 单探针执行结果：ok=拿到符合预期的应答；否则携带契约 observation 值域的观测事实。
 * 1.1.0〔E35〕两分支增可选 status：HTTP 应答状态码（执行体三应答路径 ok/http_5xx/field_missing
 * 回填；超时/拒连无应答自然缺省）——expectStatus 探针（错误语义分支判读）的机械输入。 */
export type ProbeOutcome =
  | { ok: true; latencyMs: number; data?: unknown; status?: number }
  | { ok: false; observation: Observation; latencyMs: number | null; reason?: string; status?: number }

/**
 * 探针执行体（cherry services/blackbox/executors.ts 实现）。
 * http/tcp 由编排器传入**已解析**的执行目标（静态 endpoint，或 endpointTemplate 经
 * `resolveEndpointTemplate` + `runtimeParams` 绑定后的产物）；internal 由宿主按 probeId 分派
 * （N5=EL 延迟+API LISTENING；N6=webContents+getOSProcessId→getAppMetrics 对账；WCH=watcher 面）。
 */
export interface ProbeExecutors {
  http(endpoint: string, timeoutMs: number): Promise<ProbeOutcome>
  tcp(endpoint: string, timeoutMs: number): Promise<ProbeOutcome>
  internal(probeId: string, timeoutMs: number): Promise<ProbeOutcome>
}

/**
 * 运行期参数解析（F14d/SB8·F-1·D8；probes registry 1.2.0 运行期参数化探针）。
 * 宿主按 registry `params[].source` 词表提供运行期取值——如
 * `runtime.bridgeActualBase` = 本实例桥实际 base URL（读绑定者 sidecar，
 * cherry 侧 = `portSpectrum.resolveBridgeActualBase()`）。不可解析 → **null**
 * （不伪造、不静态兜底）；编排层据此落 `not_instrumented` → UNKNOWN（fail-closed）。
 */
export type RuntimeParamResolver = (source: string) => string | null

/** enabledWhen 声明式表达式的求值上下文（宿主实时给出）。 */
export interface EnabledContext {
  /** N7：`mode==='dev'`（生产 = ABSENT/不适用） */
  mode: 'dev' | 'prod'
  /** WCH-HEARTBEAT：`watcher_host_enabled===true` */
  watcherHostEnabled: boolean
  /** N1–N4：`implemented===true`（T2 已交付端点机制；生产 8770 生效待桥接重启） */
  implemented: boolean
}

/** 会话环原始数据源（cherry：sessionService/sessionRelay/childSessionCoordinator）。 */
export interface SessionRingSource {
  /**
   * sessions 表投影（agent_session_id / parent_session_id / updatedAtMs——1.1.0 分层排序键，解析失败落 null 不编造；
   * source = 1.3.0 增量可选投影；rowId/name = 1.8.0 E57-a 增量可选投影——tree 重建的节点 id
   * 与 agentName 数据面，数据源回传才写键，缺省 = tree 组装跳过该行并 reason 标注）。
   */
  listSessions(): Promise<
    Array<{
      agentSessionId: string | null
      parentSessionId: string | null
      updatedAtMs: number | null
      source?: string | null
      rowId?: string | null
      name?: string | null
    }>
  >
  /** 主会话活跃 turn（SessionRelay.listActiveKernelSessionIds）。 */
  listActiveKernelSessionIds(): string[]
  /** 子会话七态（ChildSessionCoordinator.getStatus；不在协调器视野内的子会话返回 'unknown'）。 */
  childStatus(childSessionId: string): SessionStatus
}

/** 治理口增量（pendingCount 由 N4 探针数据承载；lockRoot 走宿主门控面）。 */
export interface GovernanceSource {
  lockRoot(): string | null
  /**
   * S4 阀门差分面（2026-09-21 修正调优轮，add-only 可选）：各 tracked root 的
   * 锁定态全集。缺省（宿主未实现）= 阀门迁移不入流，E 区 lockRoot 快照不受影响。
   */
  gateStates?(): Array<{ root: string; locked: boolean; reasonKind: string | null }> | null
}

/** M8 真相面数据源（1.3.0 E29-α P0-B，add-only 可选注入；cherry 真身 = watcher 健康快照投影）。 */
export interface M8TruthSource {
  /** watcher 宿主生命周期（STOPPED/RUNNING/BACKOFF/QUIESCED）。 */
  watcherState: string
  isHung: boolean | null
  lastHeartbeatAtMs: number | null
  /** 末次 watcher 帧时刻（活动证据；null = 未知）。 */
  lastFrameAtMs?: number | null
  watchedRoots: readonly string[]
  /** 期望监听根（与 watchedRoots 并排——监视漂移可判；设计档 §1.6 #5）。 */
  desiredRoots?: readonly string[] | null
}

/**
 * 委派明细节输入（1.7.0 E50-a：DelegationSource 返回形态升级——携带采样口径）。
 * children = 采样到的直接子会话；sampledFrom = 采样口径（active_turns / recent_main_fallback）。
 */
export interface DelegationSourceResult {
  children: DelegationChild[]
  /** 采样口径（null = 回退后仍无子会话——此时 children 应为空数组）。 */
  sampledFrom: 'active_turns' | 'recent_main_fallback' | null
}

/**
 * 委派明细数据源（1.3.0 E29-α P0-C，add-only 可选注入；cherry 真身 = sessionService 对
 * active 主会话的 listChildSessions，1.7.0 E50-a 起 active 为空时回退最近活跃主会话采样）。
 * 返回 null = 无 active 且回退后亦无任何子会话（编排层落 no_active_parent）。
 */
export type DelegationSource = () => Promise<DelegationSourceResult | null>

/** 宿主注入总面。所有方法不得抛出——不可达时返回 null/空，由编排层填 null + reason。 */
export interface BlackboxHost {
  executors: ProbeExecutors
  enabledContext(): EnabledContext
  nowMs(): number
  uptimeMs(): number
  distMd5(): { blackbox: string | null; idePanel: string | null }
  channelAlive(): boolean | null
  sessions: SessionRingSource
  governance: GovernanceSource
  /** 1.3.0（E29-α P0-B，add-only 可选）：M8 真相面——缺省（宿主未实现）= M8 保持 UNKNOWN 诚实降级。 */
  m8?: () => M8TruthSource | null
  /** 1.3.0（E29-α P0-C，add-only 可选）：委派明细源——缺省 = delegation 节缺席（降级）；返回 null = 无 active 主会话。 */
  delegation?: DelegationSource
  /**
   * 1.2.0〔F-1，add-only 可选〕：运行期参数解析（宿主按 registry params[].source 提供取值）。
   * 缺省（旧装配）= 参数化探针（endpointTemplate 在场）恒不可解析 → not_instrumented → UNKNOWN
   * （fail-closed，绝不静默回落静态端点）。
   */
  runtimeParams?: RuntimeParamResolver
}

/** 单探针一轮的结论（编排层内部状态 + 快照/链帧组装的输入）。 */
export interface ProbeResult {
  probeId: string
  /** 本轮是否执行（enabledWhen 求值）。 */
  enabled: boolean
  state: FiveState
  latencyMs: number | null
  asOfMs: number
  observation?: Observation
  reason?: string | null
  /** ok 应答的业务载荷（N2 units / N3 ledger-tail / N4 pending / N5/N6 detail 等）。 */
  data?: unknown
}
