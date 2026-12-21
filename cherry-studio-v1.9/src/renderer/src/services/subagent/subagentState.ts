/**
 * 渲染侧子会话唯一状态机（SubagentState Machine）——f14 SB2 / E54。
 *
 * 变更文档：.trae/documents/20261001_模块0_子会话状态单一权威.md
 * 依据：plans/01 §3.1（唯一状态机）/§3.2（派生投影）/§3.3（状态权威三层）/§3.4（残留卫生）/§2.5（信封最小化）；
 *       spec §四 I7~I12 + M1/M2/M3；§五 IV4（状态一致）。
 * 契约唯一真相源：public/schema/subagent/subagent_state.schema.json（SB0① 冻结，**只读消费**）。
 *
 * 设计：
 * - 状态全集 = 基态 {requested,spawning,running,blocked,settling} + 终态 {succeeded,failed,cancelled,unknown}；
 * - 转移合法性与契约 `transitions` **严格一致**；非法转移 **fail-loud**（SubagentStateError）；
 * - 派生投影 isRunning/isTerminal/isBlocked **必须由本状态机派生**（新增第 8 类判定源即违规）；
 * - unknown = 未判定（既非收口亦非不可达），**须显式呈现且触发对账**；为唯一可逆终态；
 * - 原始信号单点映射器：块状态 / topic loading / 消息状态 / 协调器七态 / 内核事件 / Madoka → 状态；
 *   **7 类判定源的收敛落点**——一切「是否运行中 / 是否收口」判定改经此映射器派生。
 *
 * 信封最小化（M1/M3）：状态**不内联进事件信封**；本模块为静态小表（模块加载期一次求值），
 * 运行期仅 O(1) 查表、零 I/O。IV6 状态主权：本模块为纯函数/纯值，不提供「子会话直写主状态」的口子。
 */

export type SubagentState =
  | 'requested'
  | 'spawning'
  | 'running'
  | 'blocked'
  | 'settling'
  | 'succeeded'
  | 'failed'
  | 'cancelled'
  | 'unknown'

export type FailureKind = 'error' | 'human_aborted' | 'timeout'

/** 1.1.0（s0601）：越过终态不可逆的唯一证据门。 */
export type EvidenceKind = 'action_receipt' | 'cancel_reason'

export interface TransitionEvidence {
  kind: EvidenceKind
  id: string
  source: string
  at: number
}

export interface StateTransition {
  from: SubagentState[]
  to: SubagentState[]
  failureKind?: FailureKind[]
  evidence?: EvidenceKind[]
  note?: string
}

export interface StateProjection {
  isRunning: boolean
  isTerminal: boolean
  isBlocked: boolean
}

export class SubagentStateError extends Error {
  constructor(message: string) {
    super(message)
    this.name = 'SubagentStateError'
  }
}

/** 状态全集（契约 states.default 镜像）。 */
export const SUBAGENT_STATES: SubagentState[] = [
  'requested',
  'spawning',
  'running',
  'blocked',
  'settling',
  'succeeded',
  'failed',
  'cancelled',
  'unknown'
]

/** 基态集（非终态）。 */
export const BASE_STATES: SubagentState[] = ['requested', 'spawning', 'running', 'blocked', 'settling']

/** 终态集（unknown 为唯一可逆终态）。 */
export const TERMINAL_STATES: SubagentState[] = ['succeeded', 'failed', 'cancelled', 'unknown']

/** failed 终态的失败分类。 */
export const FAILURE_KINDS: FailureKind[] = ['error', 'human_aborted', 'timeout']

/** 终态重置的唯一合法证据（契约 evidenceKinds 镜像）。 */
export const EVIDENCE_KINDS: EvidenceKind[] = ['action_receipt', 'cancel_reason']

/** 权威转移表（契约 transitions.default 镜像；漂移由离线用例守护，I12）。 */
export const TRANSITIONS: StateTransition[] = [
  { from: ['requested'], to: ['spawning'] },
  { from: ['spawning'], to: ['running'] },
  { from: ['spawning'], to: ['failed'], failureKind: ['error'], note: '生成期失败仅允许 failureKind=error。' },
  { from: ['running'], to: ['blocked'] },
  { from: ['blocked'], to: ['running'] },
  { from: ['running', 'blocked'], to: ['settling'] },
  { from: ['settling'], to: ['succeeded', 'failed', 'cancelled', 'unknown'] },
  { from: ['running'], to: ['failed'], failureKind: ['error', 'timeout', 'human_aborted'] },
  { from: ['running'], to: ['cancelled'] },
  {
    from: ['requested', 'spawning', 'running', 'blocked', 'settling'],
    to: ['unknown'],
    note: '证据不足时显式结算为 unknown；不得默认成 succeeded/failed。'
  },
  { from: ['unknown'], to: ['succeeded', 'failed', 'cancelled'], note: 'unknown 为唯一可逆终态；获新证据允许重新结算。' },
  {
    from: ['succeeded', 'failed', 'cancelled'],
    to: ['failed'],
    failureKind: ['human_aborted', 'timeout', 'error'],
    evidence: ['action_receipt', 'cancel_reason'],
    note: '唯一终态重置边：必须携带 action_receipt 或 cancel_reason 证据；无证据的终态→failed 仍非法。'
  }
]

/** 派生投影（契约 derivedProjections 镜像，expr 冻结）。 */
export const DERIVED_PROJECTIONS = {
  isRunning: { expr: 'state in {spawning, running, settling}', states: ['spawning', 'running', 'settling'] },
  isTerminal: { expr: 'state in {succeeded, failed, cancelled, unknown}', states: TERMINAL_STATES },
  isBlocked: { expr: 'state == blocked', states: ['blocked'] }
} as const

/** 状态记录持久化版本（残留卫生要求，plans/01 §3.4）。 */
export const STATE_VERSION = 1

/** 残留陈旧阈值：asOf 超此值 → 强制对账为 unknown（默认 30 分钟）。 */
export const DEFAULT_STALE_MAX_AGE_MS = 30 * 60 * 1000

const STATE_SET = new Set<string>(SUBAGENT_STATES)

export const isBaseState = (s: unknown): s is SubagentState =>
  typeof s === 'string' && (BASE_STATES as string[]).includes(s)

export const isTerminalState = (s: unknown): s is SubagentState =>
  typeof s === 'string' && (TERMINAL_STATES as string[]).includes(s)

/** 转移合法性求值（含封闭枚举校验；非法状态值即 false）。 */
export const isLegalTransition = (
  from: unknown,
  to: unknown,
  failureKind?: FailureKind,
  evidence?: Pick<TransitionEvidence, 'kind'>
): boolean => {
  if (typeof from !== 'string' || typeof to !== 'string') return false
  if (!STATE_SET.has(from) || !STATE_SET.has(to)) return false
  if (from === to) return true
  for (const t of TRANSITIONS) {
    if (!t.from.includes(from as SubagentState)) continue
    if (!t.to.includes(to as SubagentState)) continue
    if (t.evidence && t.evidence.length > 0) {
      if (!evidence || !t.evidence.includes(evidence.kind)) continue
    }
    if (to !== 'failed') return true
    if (!t.failureKind || t.failureKind.length === 0) return true
    if (failureKind === undefined) return true
    if (t.failureKind.includes(failureKind)) return true
  }
  return false
}

/** 非法转移 fail-loud（禁止静默兜底）。 */
export const assertLegalTransition = (
  from: unknown,
  to: unknown,
  failureKind?: FailureKind,
  evidence?: Pick<TransitionEvidence, 'kind'>
): void => {
  if (typeof from !== 'string' || !STATE_SET.has(from)) {
    throw new SubagentStateError(`非法状态值 from=${String(from)}（不在封闭枚举内）`)
  }
  if (typeof to !== 'string' || !STATE_SET.has(to)) {
    throw new SubagentStateError(`非法状态值 to=${String(to)}（不在封闭枚举内）`)
  }
  if (!isLegalTransition(from, to, failureKind, evidence)) {
    throw new SubagentStateError(
      `非法状态转移 ${from} → ${to}${failureKind ? `(${failureKind})` : ''}${
        evidence ? `[${evidence.kind}]` : ''
      }（违背 subagent_state.schema.json 转移表）`
    )
  }
}

export const deriveProjections = (state: SubagentState): StateProjection => {
  if (!STATE_SET.has(state)) throw new SubagentStateError(`deriveProjections: 非法状态值 ${String(state)}`)
  return {
    isRunning: state === 'spawning' || state === 'running' || state === 'settling',
    isTerminal: (TERMINAL_STATES as string[]).includes(state),
    isBlocked: state === 'blocked'
  }
}

// ============ 原始信号单点映射器（7 源收敛的映射真源） ============
// 值域镜像 @renderer/types/newMessage 的 MessageBlockStatus（此处按字面值消费，保持模块零依赖）。

/** 委派/消息块状态 → 状态。 */
export const stateFromBlockStatus = (status?: string | null): SubagentState => {
  switch (status) {
    case 'pending':
      return 'requested'
    case 'processing':
    case 'streaming':
      return 'spawning'
    case 'writing':
      return 'running'
    case 'paused':
      return 'blocked'
    case 'success':
    case 'done':
      return 'succeeded'
    case 'error':
    case 'failed':
      return 'failed'
    // R9 P0（2026-10-27）：统一取消词汇表——block 'cancelled' 显式一等映射（修前落 default→unknown，
    // 使取消在 registry 侧被抹平，与 block/terminal 的 failed 投影分叉）。
    case 'cancelled':
      return 'cancelled'
    // F19 批次2 Task 2.8（E1 V3.4）：第三态显式一等映射——'unknown' 块 token（历史重放·
    // 未判定，restored 重放帧结算载体）→ 状态机契约第九态 'unknown'。修前经 default 分支
    // 偶然同值（可读性缺口），且被 ingestBlockStatus 垃圾过滤误伤（见该函数注释）。
    case 'unknown':
      return 'unknown'
    default:
      return 'unknown'
  }
}

/** topic loading 单布尔 → 状态（消除「单布尔口径」）。 */
export const stateFromTopicLoading = (loading: boolean): SubagentState => (loading ? 'running' : 'succeeded')

/** 消息状态 → 状态（streamingAskIds 口径）。 */
export const stateFromMessageStatus = (status?: string | null): SubagentState => {
  switch (status) {
    case 'pending':
      return 'requested'
    case 'processing':
    case 'streaming':
      return 'running'
    case 'success':
      return 'succeeded'
    case 'error':
      return 'failed'
    default:
      return 'unknown'
  }
}

/** 主进程协调器七态（ChildLifecycle）→ 状态（第 6 源映射适配，plans/01 §3.3 第 3 层）。 */
export const stateFromChildLifecycle = (lifecycle?: string | null): SubagentState => {
  switch (lifecycle) {
    case 'idle':
      return 'requested'
    case 'opening':
      return 'spawning'
    case 'running':
      return 'running'
    case 'stopping':
      return 'settling'
    case 'succeeded':
      return 'succeeded'
    case 'failed':
      return 'failed'
    case 'unknown':
      return 'unknown'
    default:
      return 'unknown'
  }
}

/** 状态 → 协调器 legacy 视图（保持既有 IPC 契约不变；succeeded/failed/unknown 直通）。 */
export const childLifecycleOfState = (state: SubagentState): string => {
  switch (state) {
    case 'requested':
      return 'idle'
    case 'spawning':
      return 'opening'
    case 'running':
    case 'blocked':
      return 'running'
    case 'settling':
      return 'stopping'
    case 'succeeded':
      return 'succeeded'
    case 'failed':
    case 'cancelled':
      return 'failed'
    case 'unknown':
      return 'unknown'
    default:
      return 'unknown'
  }
}

/** 内核事件 → 转移（执行态权威，plans/01 §3.3 第 1 层）。 */
export const mapKernelEvent = (event: { type?: string; status?: string } | null | undefined): { to: SubagentState; failureKind?: FailureKind } | null => {
  if (!event || typeof event.type !== 'string') return null
  switch (event.type) {
    case 'session.status':
      if (event.status === 'busy' || event.status === 'running') return { to: 'running' }
      if (event.status === 'idle') return { to: 'settling' }
      return null
    case 'step.ended':
      return { to: 'settling' }
    case 'session.idle':
      // 会话完全静止 = 回合收口（驱经 settling → succeeded；不得跳步）
      return { to: 'succeeded' }
    case 'step.failed':
      return { to: 'failed', failureKind: 'error' }
    default:
      return null
  }
}

/** Madoka 事务 → 转移（治理态权威，plans/01 §3.3 第 2 层）。
 *
 * F19 E3（2026-10-05）：裸值归一——桥接早期应答形态 bare `succeeded`/`failed`
 * 与 `execution_*` 同语义（修前 default→null 丢弃 ⇒ 自愈反查永不收口 = E3 病灶）。
 * 词表外 token 返 null（fail-closed，不冒充已知态）。与主进程镜像
 * `channels/subagentState.ts mapMadokaStatus` 钉同一张字面表（双镜像同表，
 * 漂移由两侧套件各自比对同表守护）。变更文档：20261005_模块0_F19E3状态词表三源统一.md */
/**
 * canonical interrupted 三态 → 子会话编排态（不压扁可续语义）：
 * - true  → blocked（自动续跑等待 / 可重开；非终态，与 resumed 帧自洽）；
 * - false → cancelled（用户显式 stop 永久取消）；
 * - null / undefined → null（不可判定：不臆测永久、不转 cancelled/unknown 终态）。
 * 注：SubagentState `unknown` 是 registry 可逆终态（不是 lifecycle 未判定/死亡），
 * 不用于承载 interrupted(resumable=null)——不可判定走 null 映射（no transition）。
 */
export const mapInterruptedStatus = (
  resumable: boolean | null | undefined
): { to: SubagentState } | null => {
  if (resumable === true) return { to: 'blocked' }
  if (resumable === false) return { to: 'cancelled' }
  return null
}

export const mapMadokaStatus = (
  status?: string | null,
  resumable?: boolean | null
): { to: SubagentState; failureKind?: FailureKind } | null => {
  switch (status) {
    case 'running':
      return { to: 'running' }
    case 'awaiting_human':
    // 2026-12-15（W1b/W2 双镜像共识）：治理恢复态 → blocked（不冒充 running/终态）
    case 'recovery_required':
    // 2026-12-15（GAP-5 双镜像共识）：合法治理中间态 → blocked（不计 inconclusive/不早退 UNKNOWN）
    case 'submitted':
    case 'decision_approved':
      return { to: 'blocked' }
    case 'succeeded':
    case 'execution_succeeded':
      return { to: 'succeeded' }
    case 'failed':
    case 'execution_failed':
      return { to: 'failed', failureKind: 'error' }
    // A3（2026-12-10 round 2）治理上交状态（本端点真实返回）：中间态 → running
    case 'human_approved':
    case 'dispatching':
    case 'executing':
      return { to: 'running' }
    // rejected = 人类拒绝上交 ⇒ 终止（cancel 语义）；cancelled 为永久取消。
    case 'rejected':
    case 'cancelled':
    case 'execution_cancelled':
      return { to: 'cancelled' }
    // anyaforger-full-wiring U1a：interrupted 三态入口。调用方显式传 resumable（含 null）
    // 时走 canonical 三态（不把可续中断静默压成 cancelled）；缺省单参保留旧三源同表兼容。
    case 'interrupted':
      return resumable !== undefined ? mapInterruptedStatus(resumable) : { to: 'cancelled' }
    case 'completed':
    case 'done':
      return { to: 'succeeded' }
    default:
      return null
  }
}

/** 遗留/未知字符串 → 状态（读路径降级为显式 unknown，绝不冒充）。 */
export const coerceLegacyState = (raw?: string | null): SubagentState => {
  if (typeof raw !== 'string' || !raw) return 'unknown'
  if (STATE_SET.has(raw)) return raw as SubagentState
  return stateFromBlockStatus(raw)
}

// ============ F702 D6：canonical terminal（V2 SessionStateView）→ 状态机终态 ============
//
// 依据：F702 面-D D6（.eureka/specs/F702-kernel-potential-release/zhongda/04-render-consumption）
//   「注入 canonical terminal → 状态机应进 terminal（非 settling）；旧 run 不封新 run（runId 门）；
//    生产 caller 存在；fast_terminal>0」。
// 上游（面-B 机制级交付，只读消费）：桥 `GET /api/session/{sid}/state` → V2 SessionStateView；
//   terminal 视图字段 = public/schema/terminal/terminal_view.schema.json 1.1.0；run 起点 =
//   `run_start_seq`（与 terminal.seq 同域全序；null = 不可判定，**不得当 0**）。
// 纪律（INV-D-R1 / J8）：渲染层只投影规范状态，不写第二真相；非法/形状漂移一律 fail-closed
//   （返回 null / 不结算），绝不冒充终态。

/**
 * canonical terminal → 状态机目标（不含 unknown：canonical 终态必须有明确结论）。
 * `blocked`（2026-12-15 U1a）仅用于 interrupted(resumable=true|null)：可续等待/不可判定，
 * 非终态，不压成永久取消；legacy 无 resumable 字段的 interrupted 仍保持 cancelled 兼容。
 */
export type CanonicalTerminalTarget = 'succeeded' | 'failed' | 'cancelled' | 'blocked'

/** canonical terminal 的 run 标识（`rs<run_start_seq>`；缺失 = null，不得当 0）。 */
export interface CanonicalTerminalIdentity {
  runStartSeq: number | null
  runId: string | null
  terminalSeq: number | null
  terminalId: string | null
  terminalEventId: string | null
}

/** `mapCanonicalTerminal` 的映射结果（`evidence` = provenance；id = terminal_event_id）。 */
export interface CanonicalTerminalMapping extends CanonicalTerminalIdentity {
  to: CanonicalTerminalTarget
  failureKind?: FailureKind
  evidence: TransitionEvidence
  /** 是否 reason=interrupted（canonical 可续三态语义载体）。 */
  interrupted: boolean
  /** interrupted 可续三态：true/false；null=显式不可判定；undefined=legacy 缺字段（兼容边界）。 */
  resumable?: boolean | null
}

/**
 * 读取 canonical 三态可续性（`axes.terminal_resumable` 权威优先 → 顶层 `terminal_resumable` → `resumable`）。
 * 返回值：true/false 显式布尔；null 显式不可判定；undefined 字段缺失（legacy 兼容边界）。
 */
export const readCanonicalResumable = (value: unknown): boolean | null | undefined => {
  if (!isPlainObject(value)) return undefined
  if (isPlainObject(value.axes)) {
    if ('terminal_resumable' in value.axes) {
      const raw = value.axes.terminal_resumable
      return typeof raw === 'boolean' ? raw : null
    }
    return null
  }
  if ('terminal_resumable' in value) {
    const raw = value.terminal_resumable
    return typeof raw === 'boolean' ? raw : null
  }
  if ('resumable' in value) {
    const raw = value.resumable
    return typeof raw === 'boolean' ? raw : null
  }
  return undefined
}

/** `ingestCanonicalTerminal` 的判定结果（reason 分桶供测试/诊断）。 */
export interface CanonicalTerminalIngestResult {
  accepted: boolean
  reason:
    | 'accepted'
    | 'not_terminal'
    | 'parse_failed'
    | 'rejected_missing_run'
    | 'rejected_old_run'
    | 'rejected_stale_seq'
    | 'terminal_conflict'
  runId: string | null
  target?: CanonicalTerminalTarget
  state: SubagentState
}

/** canonical terminal 消费计数（`fastTerminal` = D6 判据 `fast_terminal>0`）。 */
export interface CanonicalTerminalMetrics {
  /** canonical terminal 直达终态（fast_terminal）。 */
  fastTerminal: number
  /** runId 门拒绝：terminal 属于已过时的旧 run。 */
  rejectedOldRun: number
  /** run 标识缺失 ⇒ fail-closed（不得静默放行）。 */
  rejectedMissingRun: number
  /** 同一视图内 terminal.seq 早于 run 起点（旧 run 残留）。 */
  rejectedStaleSeq: number
  /** terminal 形状漂移 / 非法枚举 ⇒ fail-closed。 */
  parseFailed: number
}

const isPlainObject = (v: unknown): v is Record<string, unknown> =>
  typeof v === 'object' && v !== null && !Array.isArray(v)

const nonEmptyString = (v: unknown): string | null =>
  typeof v === 'string' && v.trim() !== '' ? v : null

const finiteInt = (v: unknown, min = 0): number | null =>
  typeof v === 'number' && Number.isInteger(v) && v >= min ? v : null

/** `terminal_view.schema.json#/definitions/timestamp` 形状（与契约逐字一致）。 */
const CANONICAL_TIMESTAMP = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,3})?Z$/

/** 读取 view 的当前 run 起点（顶层优先，终端视图兜底）；null = 不可判定（不得当 0）。 */
export const readCanonicalRunStartSeq = (view: unknown): number | null => {
  if (!isPlainObject(view)) return null
  const top = finiteInt(view.run_start_seq)
  if (top !== null) return top
  const term = view.terminal
  if (isPlainObject(term)) return finiteInt(term.run_start_seq)
  return null
}

const readCanonicalTerminalSeq = (view: Record<string, unknown>): number | null => {
  const term = view.terminal
  return isPlainObject(term) ? finiteInt(term.seq) : null
}

/**
 * 把 V2 `SessionStateView.terminal` 解析为终态映射；**非法/形状漂移 fail-closed 返回 null**。
 *
 * 只认「确认的 canonical terminal」：`status=confirmed ∧ confirmed=true ∧ integrity=verified ∧
 * source=kernel`（契约：compat 不得声称 confirmed，防第二真相）。任一必需字段缺失/漂移 ⇒ null。
 */
export const mapCanonicalTerminal = (view: unknown): CanonicalTerminalMapping | null => {
  if (!isPlainObject(view)) return null
  const term = view.terminal
  if (!isPlainObject(term)) return null

  // 确认门（契约不变量）：只有 confirmed 才是 canonical 终态。
  if (term.status !== 'confirmed') return null
  if (term.confirmed !== true) return null
  if (term.integrity !== 'verified') return null
  // 契约：source 封闭枚举；bridge_compat 不得声称 confirmed（防第二真相）。
  if (term.source !== 'kernel') return null

  // 身份 / 生命周期必需字段（漂移 ⇒ fail-closed）。
  const transactionId = nonEmptyString(term.transaction_id)
  const terminalId = nonEmptyString(term.terminal_id)
  const terminalEventId = nonEmptyString(term.terminal_event_id)
  const confirmedAt =
    typeof term.confirmed_at === 'string' && CANONICAL_TIMESTAMP.test(term.confirmed_at) ? term.confirmed_at : null
  const seq = finiteInt(term.seq, 0)
  const fencingToken = finiteInt(term.fencing_token, 1)
  const schemaVersion =
    typeof term.schema_version === 'string' && /^\d+\.\d+\.\d+$/.test(term.schema_version) ? term.schema_version : null
  const scope = isPlainObject(term.scope) ? term.scope : null
  const scopeKind =
    scope && (scope.kind === 'node' || scope.kind === 'subtree' || scope.kind === 'set') ? scope.kind : null
  const cascade = isPlainObject(term.cascade) ? term.cascade : null
  const cascadePolicy =
    cascade && (cascade.policy === 'none' || cascade.policy === 'all_in_scope') ? cascade.policy : null

  if (
    !transactionId ||
    !terminalId ||
    !terminalEventId ||
    !confirmedAt ||
    seq === null ||
    fencingToken === null ||
    !schemaVersion ||
    !scopeKind ||
    !cascadePolicy
  ) {
    return null
  }

  let to: CanonicalTerminalTarget
  let failureKind: FailureKind | undefined
  let interrupted = false
  let resumable: boolean | null | undefined
  switch (term.reason) {
    case 'completed':
      to = 'succeeded'
      break
    case 'failed':
      to = 'failed'
      failureKind = 'error'
      break
    case 'interrupted': {
      interrupted = true
      resumable = readCanonicalResumable(view)
      if (resumable === true) to = 'blocked'
      else if (resumable === false) to = 'cancelled'
      else if (resumable === null) to = 'blocked' // 显式不可判定：不臆测永久取消（非终态等待）
      else to = 'cancelled' // legacy 无字段：保留既有 cancelled 兼容
      break
    }
    default:
      // reason 为 null / 词表外 ⇒ 非语义终态（fail-closed）。
      return null
  }

  const runStartSeq = readCanonicalRunStartSeq(view)
  const terminalSeq = readCanonicalTerminalSeq(view)
  const parsedAt = Date.parse(confirmedAt)
  const evidence: TransitionEvidence = {
    kind: 'action_receipt',
    id: terminalEventId,
    source: 'canonical_terminal',
    at: Number.isFinite(parsedAt) ? parsedAt : 0
  }

  return {
    to,
    ...(failureKind ? { failureKind } : {}),
    evidence,
    interrupted,
    ...(resumable !== undefined ? { resumable } : {}),
    runStartSeq,
    runId: runStartSeq === null ? null : `rs${runStartSeq}`,
    terminalSeq,
    terminalId,
    terminalEventId
  }
}

// ============ f39 W2：nodeActivity 投影（独立于 run 状态机） ============
//
// 依据：.trae/specs/f39-unified-termination/spec.md §2.0.3（v14 定案）。
// 纪律：`waiting_children` **不是** SubagentState；不进 states/transitions/isRunning/
// deriveProjections；`coerceLegacyState` 行为不变（waiting_children → unknown）。
// canonical 实现最终落 module12 `src/domain/state.ts`（W6/f27）；本叶按任务在 cherry
// renderer 提供同构实现，供 `data-node-activity` 与父等待投影消费（后续对齐不另造逻辑）。

export type NodeActivity = 'running' | 'waiting_children' | 'completed' | 'terminal' | 'idle' | 'unknown'

/** deriveNodeActivity 的子树活动输入（只读投影；由 cherry subtreeActivity 聚合提供）。 */
export interface NodeActivitySubtree {
  active?: boolean
  activityUnknown?: boolean
  spawnGraceUntil?: string | null
}

/** `data-node-activity` 词表归一（只产出 NodeActivity 6 值；不抛错、不伪造 completed）。 */
export const coerceNodeActivity = (raw?: string | null): NodeActivity => {
  switch (raw) {
    case 'running':
    case 'requested':
    case 'spawning':
    case 'settling':
    case 'blocked':
    case 'opening':
    case 'stopping':
      return 'running'
    case 'waiting_children':
      return 'waiting_children'
    case 'completed':
    case 'succeeded':
      return 'completed'
    case 'terminal':
    case 'failed':
    case 'cancelled':
      return 'terminal'
    case 'idle':
    case '':
    case null:
    case undefined:
      return 'idle'
    default:
      return 'unknown'
  }
}

/**
 * run 状态 × 子树活动 → 节点活动投影（映射优先级钉死）。
 *
 * 1. run 仍在活动（requested/spawning/running/settling/blocked）⇒ running（即使后代活跃也不标 waiting）
 * 2. run 终态 + 子树 active/unknown/宽限 ⇒ waiting_children（保守）
 * 3. succeeded ⇒ completed；failed/cancelled ⇒ terminal
 * 4. 无 run/idle ⇒ idle；run unknown ⇒ unknown（不伪造 completed）
 *
 * **不修改 run 状态**：调用方仍以 `data-state` 呈现 9 态 run state。
 */
export const deriveNodeActivity = (
  runState: SubagentState | null | undefined,
  subtree: NodeActivitySubtree | null | undefined,
  nowMs: number = Date.now()
): NodeActivity => {
  if (runState === null || runState === undefined || (runState as string) === '') return 'idle'
  const activityUnknown = subtree?.activityUnknown === true
  const graceMs = subtree?.spawnGraceUntil ? Date.parse(subtree.spawnGraceUntil) : NaN
  const inGrace = Number.isFinite(graceMs) && nowMs < graceMs
  const subtreeActive = subtree?.active === true || activityUnknown || inGrace
  switch (runState) {
    case 'requested':
    case 'spawning':
    case 'running':
    case 'settling':
    case 'blocked':
      return 'running'
    case 'succeeded':
    case 'failed':
    case 'cancelled':
      if (subtreeActive) return 'waiting_children'
      return runState === 'succeeded' ? 'completed' : 'terminal'
    case 'unknown':
      return 'unknown'
    default:
      return 'unknown'
  }
}


// ============ 消费侧派生助手（7 源收敛后的统一调用面） ============

/** 「未收口」：非终态即仍在推进（spawning/running/blocked/settling）。 */
export const isActiveState = (state: SubagentState): boolean => !deriveProjections(state).isTerminal

/** 委派块是否仍在推进（取代就地 `status === WRITING`；writing/pending/processing 均未收口）。 */
export const isActiveBlockStatus = (status?: string | null): boolean => isActiveState(stateFromBlockStatus(status))

/** 消息是否仍在推进（取代就地 `status ∈ {processing,pending}`）。 */
export const isActiveMessageStatus = (status?: string | null): boolean => isActiveState(stateFromMessageStatus(status))

/** 主会话是否在运行（取代就地单布尔 `loading`）。 */
export const isTopicRunning = (loading: boolean): boolean => deriveProjections(stateFromTopicLoading(loading)).isRunning

/** 状态 → 块状态（生产者投影；与 stateFromBlockStatus 互逆，单一映射点）。 */
export const blockStatusOfState = (state: SubagentState): string => {
  if (state === 'succeeded') return 'done'
  // R9 P0（2026-10-27）：cancelled 投影为其自身 token（修前并入 failed ⇒ 同一次取消在
  // terminal/cluster/finish 三面产出两种 block 状态）。
  if (state === 'cancelled') return 'cancelled'
  if (state === 'failed') return 'failed'
  if (state === 'requested') return 'pending'
  if (state === 'unknown') return 'unknown'
  return 'writing' // spawning / running / blocked / settling
}

/** 人类中止判据（取代就地 `state==='failed' && reason==='human_aborted'`）。 */
export const isHumanAborted = (snapshot: { state?: string | null; reason?: string | null } | null | undefined): boolean => {
  if (!snapshot) return false
  return stateFromChildLifecycle(snapshot.state) === 'failed' && snapshot.reason === 'human_aborted'
}

// ============ 残留卫生（plans/01 §3.4） ============

export interface SubagentStateRecord {
  sessionId: string
  state: SubagentState
  failureKind?: FailureKind
  stateVersion: number
  asOf: number
  /** 最近一次终态重置证据（action_receipt / cancel_reason）；普通转移不写。 */
  lastEvidence?: TransitionEvidence & { priorState: SubagentState }
  /** 终态重置审计（有界 16 条；普通转移不写）。 */
  audit?: Array<TransitionEvidence & { priorState: SubagentState }>
}

export const isStale = (
  record: Pick<SubagentStateRecord, 'asOf'>,
  now: number,
  maxAgeMs: number = DEFAULT_STALE_MAX_AGE_MS
): boolean => now - record.asOf > maxAgeMs

/** 陈旧对账：非终态超陈旧阈值 → 强制 unknown（不得沿用旧值）。 */
export const reconcileState = (
  record: SubagentStateRecord,
  now: number,
  maxAgeMs: number = DEFAULT_STALE_MAX_AGE_MS
): SubagentState => {
  if (isTerminalState(record.state)) return record.state
  return isStale(record, now, maxAgeMs) ? 'unknown' : record.state
}

// ============ 图算法：契约驱动的最短合法路径（禁止跳步） ============

/**
 * 返回 from 之后到达 to 的最短合法路径（不含 from，含 to）；不可达返回 null。
 * failureKind 感知：目标为 failed 时，末段边必须接纳该 failureKind（避免经生成期 short-cut 误入）。
 */
export const shortestTransitionPath = (
  from: SubagentState,
  to: SubagentState,
  failureKind?: FailureKind
): SubagentState[] | null => {
  if (!STATE_SET.has(from) || !STATE_SET.has(to)) return null
  if (from === to) return []
  const queue: SubagentState[][] = [[from]]
  const visited = new Set<SubagentState>([from])
  while (queue.length > 0) {
    const path = queue.shift() as SubagentState[]
    const cur = path[path.length - 1]
    for (const t of TRANSITIONS) {
      if (!t.from.includes(cur)) continue
      for (const next of t.to) {
        if (next === to) {
          if (to === 'failed' && !isLegalTransition(cur, 'failed', failureKind)) continue
          return [...path.slice(1), next]
        }
        if (!visited.has(next)) {
          visited.add(next)
          queue.push([...path, next])
        }
      }
    }
  }
  return null
}

// ============ 状态注册表（状态权威 + 订阅 + 残留卫生） ============

export interface RegistryOptions {
  now?: () => number
  maxAgeMs?: number
}

export type StateListener = (record: SubagentStateRecord) => void

/**
 * R15.5g A（2026-11-19）：订阅方实际消费的「投影键」。
 * 订阅面（`subscribeSubagentState` / `subagentStateRegistry.subscribe`）全部只读派生投影
 * （isRunning / isTerminal / isBlocked）与 failureKind；中间转移（如 spawning→running→settling）
 * 投影不变 ⇒ 不应 fan-out 触发 app 全局 setState。状态本身 / 转移表 / 证据门均不变。
 */
const projectionNotifyKey = (record: Pick<SubagentStateRecord, 'state' | 'failureKind'>): string => {
  const p = deriveProjections(record.state)
  return `${p.isRunning ? 1 : 0}|${p.isTerminal ? 1 : 0}|${p.isBlocked ? 1 : 0}|${record.failureKind ?? ''}`
}

/**
 * 状态注册表：持有 per-session 唯一状态，一切判定经其派生投影。
 * - `apply` 非法转移 fail-loud；
 * - 终态不可逆（unknown 除外）；
 * - `reconcile` 残留卫生；`remove` 显式清理。
 */
export class SubagentStateRegistry {
  private readonly records = new Map<string, SubagentStateRecord>()
  private readonly listeners = new Set<StateListener>()
  private readonly nowFn: () => number
  private readonly maxAgeMs: number
  // F702 D6：per-session 当前 run 起点（只前进不后退；缺省 = 未观测）。
  private readonly currentRunStartSeq = new Map<string, number>()
  private canonicalMetrics: CanonicalTerminalMetrics = {
    fastTerminal: 0,
    rejectedOldRun: 0,
    rejectedMissingRun: 0,
    rejectedStaleSeq: 0,
    parseFailed: 0
  }

  constructor(opts: RegistryOptions = {}) {
    this.nowFn = opts.now ?? (() => Date.now())
    this.maxAgeMs = opts.maxAgeMs ?? DEFAULT_STALE_MAX_AGE_MS
  }

  get(sessionId: string): SubagentStateRecord {
    const rec = this.records.get(sessionId)
    if (rec) return rec
    return { sessionId, state: 'requested', stateVersion: STATE_VERSION, asOf: this.nowFn() }
  }

  /**
   * R1-4 追补（2026-10-23）：**在场判定**——区分「registry 有记录」与「缺席」。
   * 动机：`get()`/`project()` 对缺席返回默认 `requested`；R1-4 集成若以投影直接分桶，
   * 缺席节点（冷启动 / DB-only 行）会被误放进 requested 桶，违反组级契约
   * 「未知 / 缺席 ⇒ unknown（fail-closed）」。本方法纯查询、**零副作用**（不造记录）。
   */
  has(sessionId: string): boolean {
    return this.records.has(sessionId)
  }

  project(sessionId: string): StateProjection & { state: SubagentState; failureKind?: FailureKind; stale: boolean } {
    const rec = this.get(sessionId)
    return {
      state: rec.state,
      failureKind: rec.failureKind,
      ...deriveProjections(rec.state),
      stale: isStale(rec, this.nowFn(), this.maxAgeMs)
    }
  }

  /** 单步合法转移（fail-loud）。 */
  apply(
    sessionId: string,
    to: SubagentState,
    opts: {
      failureKind?: FailureKind
      at?: number
      evidence?: TransitionEvidence
    } = {}
  ): SubagentStateRecord {
    const cur = this.get(sessionId)
    if (cur.state === to && cur.failureKind === opts.failureKind) return cur
    assertLegalTransition(cur.state, to, opts.failureKind, opts.evidence)
    const at = opts.at ?? this.nowFn()
    const evidence = opts.evidence
      ? { ...opts.evidence, at: opts.evidence.at || at, priorState: cur.state }
      : undefined
    const next: SubagentStateRecord = {
      sessionId,
      state: to,
      failureKind: to === 'failed' ? opts.failureKind : undefined,
      stateVersion: STATE_VERSION,
      asOf: at,
      ...(evidence
        ? {
            lastEvidence: evidence,
            audit: [...(cur.audit ?? []), evidence].slice(-16)
          }
        : {})
    }
    this.records.set(sessionId, next)
    // R15.5g A：仅当「订阅方可观测投影」变化时通知（投影同态不 fan-out）。
    if (projectionNotifyKey(cur) !== projectionNotifyKey(next)) {
      for (const l of this.listeners) {
        try {
          l(next)
        } catch {
          /* listener 隔离：单个订阅者异常不影响状态权威 */
        }
      }
    }
    return next
  }

  /**
   * 依契约图逐步合法转移至目标（禁止跳步）。
   * 1.1.0：终态→failed 仅当携带 action_receipt / cancel_reason 证据时允许，
   * 且直接走 apply（不 remove、不重造历史）。
   */
  driveTo(
    sessionId: string,
    to: SubagentState,
    opts: {
      failureKind?: FailureKind
      at?: number
      evidence?: TransitionEvidence
      allowTerminalNoop?: boolean
    } = {}
  ): SubagentStateRecord {
    const cur = this.get(sessionId)
    // R15.5g A：state 相同但 failureKind 变化（终态原因纠正）不得被早退吞掉；
    // 同 state 同 failureKind 才是真正的 no-op。
    if (cur.state === to && cur.failureKind === opts.failureKind) return cur
    if (isTerminalState(cur.state)) {
      if (cur.state === 'unknown' && (to === 'succeeded' || to === 'failed' || to === 'cancelled')) {
        // unknown 可逆：继续走图。
      } else if (to === 'failed' && opts.evidence) {
        // 终态重置边：证据门在 apply/assertLegalTransition 内求值。
        return this.apply(sessionId, 'failed', opts)
      } else if (to === 'failed' && cur.state !== 'failed' && !opts.allowTerminalNoop) {
        throw new SubagentStateError(
          `终态重置缺少证据：${cur.state} → failed（须 action_receipt / cancel_reason）`
        )
      } else {
        return cur
      }
    }
    const path = shortestTransitionPath(cur.state, to, opts.failureKind)
    if (!path) {
      throw new SubagentStateError(`driveTo: 从 ${cur.state} 无可达 ${to} 的合法路径`)
    }
    let last = cur
    for (let i = 0; i < path.length; i++) {
      const isLast = i === path.length - 1
      last = this.apply(sessionId, path[i], {
        failureKind: isLast ? opts.failureKind : undefined,
        at: opts.at,
        evidence: isLast ? opts.evidence : undefined
      })
    }
    return last
  }

  spawn(sessionId: string, at?: number): SubagentStateRecord {
    return this.driveTo(sessionId, 'spawning', { at })
  }

  settleFromEvidence(
    sessionId: string,
    to: 'succeeded' | 'failed' | 'cancelled',
    failureKind?: FailureKind,
    at?: number,
    opts: { allowTerminalNoop?: boolean } = {}
  ): SubagentStateRecord {
    return this.driveTo(sessionId, to, { failureKind, at, ...opts })
  }

  ingestKernelEvent(sessionId: string, event: { type?: string; status?: string }, at?: number): void {
    const mapped = mapKernelEvent(event)
    if (!mapped) return
    this.driveTo(sessionId, mapped.to, { failureKind: mapped.failureKind, at })
  }

  ingestMadokaStatus(
    sessionId: string,
    status: string | null | undefined,
    at?: number,
    resumable?: boolean | null
  ): void {
    const mapped = resumable !== undefined ? mapMadokaStatus(status, resumable) : mapMadokaStatus(status)
    if (!mapped) return
    this.driveTo(sessionId, mapped.to, { failureKind: mapped.failureKind, at })
  }

  /**
   * F20 批4 刀1②（2026-10-13，主档 §五-2）：UNKNOWN × 权威 running 的**重开原语**——
   * `remove`（复位默认 requested）→ `ingestMadokaStatus`（经合法路径 requested→spawning→running
   * 重新驱动运行态）。契约 `unknown→running` 边未授权（s0601 待专项；FV-2 = 活账红）期间，
   * B1（subagentCallbacks 写回）/ B2（AgentChat 卫生）/ B5（D-4 行反查）三站点经本原语达成
   * 「unknown 记录 × 权威 running ⇒ 投影 running」——契约图内合法路径（F20 批3 D-3 已验证
   * 模式），**不改 `ingestMadokaStatus` 本体**（其自 unknown 对 running 保持 no-op = 活账
   * 语义）。终态权威照走 `ingestMadokaStatus`（unknown→终态边在场）。词表外 fail-closed。
   */
  reopenMadokaStatus(
    sessionId: string,
    status: string | null | undefined,
    at?: number,
    resumable?: boolean | null
  ): void {
    const mapped = resumable !== undefined ? mapMadokaStatus(status, resumable) : mapMadokaStatus(status)
    if (!mapped) return
    this.remove(sessionId)
    this.ingestMadokaStatus(sessionId, status, at, resumable)
  }

  ingestBlockStatus(sessionId: string, blockStatus: string | null | undefined, at?: number): void {
    // F19 批次2 Task 2.8（E1 V3.4，R3 红证点）：第三态 token 'unknown' 显式一等驱动——
    // 修前其经 default→'unknown' 后被本守卫跳过（与垃圾串同待遇 = 词表降级），致
    // restored 第三态块在 AgentChat 逐批对账中注册表停留 requested（非终态）⇒ T1 陈旧
    // 清扫命中 ⇒ 清理体落 FAILED（重启回灌后第三态复发假失败，C3 断链）。显式 token
    // 直驱 + 词表外串仍跳过（fail-closed 不放宽）；driveTo 对已终态记录幂等无害。
    if (blockStatus === 'unknown') {
      this.driveTo(sessionId, 'unknown', { at })
      return
    }
    const to = stateFromBlockStatus(blockStatus)
    if (to === 'unknown') return
    this.driveTo(sessionId, to, { at })
  }

  ingestTopicLoading(topicId: string, loading: boolean, at?: number): void {
    this.driveTo(topicId, stateFromTopicLoading(loading), { at })
  }

  /**
   * F702 D6：登记某会话的当前 run 起点（只前进不后退）。返回是否推进到新 run。
   * 「新 run 证据（更大 run_start_seq）先于旧 terminal 生效」由本方法保证：
   * terminal 抵达前先经此登记当前 run，旧 run 的 terminal 才能被 runId 门拒绝。
   */
  observeCanonicalRun(sessionId: string, runStartSeq: number | null): boolean {
    if (typeof runStartSeq !== 'number' || !Number.isInteger(runStartSeq) || runStartSeq < 0) return false
    const cur = this.currentRunStartSeq.get(sessionId)
    if (cur !== undefined && runStartSeq <= cur) return false
    this.currentRunStartSeq.set(sessionId, runStartSeq)
    return true
  }

  /** F702 D6：读取某会话已观测到的当前 run 起点（null = 未观测/不可判定）。 */
  observedRunStartSeq(sessionId: string): number | null {
    const v = this.currentRunStartSeq.get(sessionId)
    return v === undefined ? null : v
  }

  /**
   * F702 D6：消费 canonical terminal（V2 SessionStateView）并按状态机合法路径落终态。
   *
   * - 先登记 run 起点（新 run 证据先于旧 terminal 生效）；
   * - runId 门：旧 run（更小 run_start_seq）的 terminal 不得结算当前（新）run；
   * - fail-closed：run 标识缺失 / 形状漂移 ⇒ 不结算（不冒充终态，显式分桶计数）；
   * - 落终态不经对外可观测的 settling（running→settling 投影同态不 fan-out；blocked 先回
   *   running，避免 blocked→settling 的投影变化被订阅者看见）。
   */
  ingestCanonicalTerminal(sessionId: string, view: unknown, at?: number): CanonicalTerminalIngestResult {
    const state0 = this.get(sessionId).state
    const runStartSeq = readCanonicalRunStartSeq(view)
    if (runStartSeq !== null) this.observeCanonicalRun(sessionId, runStartSeq)

    const mapping = mapCanonicalTerminal(view)
    if (!mapping) {
      // 声称 terminal 但形状漂移 ⇒ parseFailed；否则仅视为 run 观测（非终态注入）。
      const looksTerminal =
        isPlainObject(view) &&
        (view.state === 'terminal' ||
          (isPlainObject(view.terminal) &&
            (view.terminal.status === 'confirmed' || view.terminal.confirmed === true)))
      if (looksTerminal) {
        this.canonicalMetrics.parseFailed += 1
        return { accepted: false, reason: 'parse_failed', runId: null, state: state0 }
      }
      return { accepted: false, reason: 'not_terminal', runId: null, state: state0 }
    }

    // run 标识缺失 ⇒ fail-closed（不得静默放行；契约 null 不得当 0）。
    if (mapping.runStartSeq === null || mapping.runId === null) {
      this.canonicalMetrics.rejectedMissingRun += 1
      return { accepted: false, reason: 'rejected_missing_run', runId: null, state: this.get(sessionId).state }
    }

    // runId 门：已登记的更大 run 起点 ⇒ 该 terminal 属于旧 run，拒绝（旧 run 不封新 run）。
    const observed = this.currentRunStartSeq.get(sessionId)
    if (observed !== undefined && mapping.runStartSeq < observed) {
      this.canonicalMetrics.rejectedOldRun += 1
      return {
        accepted: false,
        reason: 'rejected_old_run',
        runId: mapping.runId,
        state: this.get(sessionId).state
      }
    }

    // 同视图内旧 run 残留：terminal.seq 早于当前 run 起点 ⇒ 属上一 run。
    if (mapping.terminalSeq !== null && mapping.terminalSeq < mapping.runStartSeq) {
      this.canonicalMetrics.rejectedStaleSeq += 1
      return {
        accepted: false,
        reason: 'rejected_stale_seq',
        runId: mapping.runId,
        state: this.get(sessionId).state
      }
    }

    const settled = this.settleCanonicalTerminal(sessionId, mapping, at)
    if (!settled) {
      return {
        accepted: false,
        reason: 'terminal_conflict',
        runId: mapping.runId,
        target: mapping.to,
        state: this.get(sessionId).state
      }
    }
    this.canonicalMetrics.fastTerminal += 1
    return {
      accepted: true,
      reason: 'accepted',
      runId: mapping.runId,
      target: mapping.to,
      state: this.get(sessionId).state
    }
  }

  /** 经合法路径落目标（终态或可续等待 blocked）；返回是否发生（或幂等成立）。 */
  private settleCanonicalTerminal(sessionId: string, mapping: CanonicalTerminalMapping, at?: number): boolean {
    const cur = this.get(sessionId)
    if (mapping.to === 'blocked') {
      // canonical 可续中断(resumable=true) / 不可判定(null)：非终态等待，不压成 cancelled。
      if (cur.state === 'blocked') return true
      if (isTerminalState(cur.state)) return false // 已终态 ⇒ 冲突，不覆盖
      try {
        this.driveTo(sessionId, 'blocked', { at })
      } catch {
        return false
      }
      return true
    }
    if (isTerminalState(cur.state)) {
      if (cur.state === mapping.to) return true // 幂等：同终态
      if (cur.state === 'unknown') {
        this.driveTo(sessionId, mapping.to, { failureKind: mapping.failureKind, at })
        return true
      }
      if (mapping.to === 'failed') {
        // 终态重置边（须证据门）：canonical terminal 作为动作收据。
        this.driveTo(sessionId, 'failed', {
          failureKind: mapping.failureKind ?? 'error',
          evidence: mapping.evidence,
          at
        })
        return true
      }
      // succeeded/cancelled 自另一终态无合法重置边 ⇒ 冲突，不覆盖（fail-closed）。
      return false
    }
    // 避免 blocked→settling 的可观测中间停留：先把 blocked 恢复 running（合法边），再落终态。
    if (cur.state === 'blocked') this.driveTo(sessionId, 'running', { at })
    this.driveTo(sessionId, mapping.to, { failureKind: mapping.failureKind, at })
    return true
  }

  /** F702 D6：canonical terminal 消费计数快照。 */
  canonicalTerminalMetrics(): CanonicalTerminalMetrics {
    return { ...this.canonicalMetrics }
  }

  /** F702 D6：清零 canonical terminal 消费计数（测试隔离用）。 */
  resetCanonicalTerminalMetrics(): void {
    this.canonicalMetrics = {
      fastTerminal: 0,
      rejectedOldRun: 0,
      rejectedMissingRun: 0,
      rejectedStaleSeq: 0,
      parseFailed: 0
    }
  }

  isRunning(sessionId: string): boolean {
    return deriveProjections(this.get(sessionId).state).isRunning
  }

  runningIds(): string[] {
    const out: string[] = []
    for (const [id, rec] of this.records) {
      if (deriveProjections(rec.state).isRunning) out.push(id)
    }
    return out
  }

  /** 残留卫生：非终态超陈旧阈值 → 强制 unknown；返回被清理的 id 列表。 */
  reconcile(at?: number): string[] {
    const now = at ?? this.nowFn()
    const swept: string[] = []
    for (const id of Array.from(this.records.keys())) {
      const rec = this.get(id)
      if (!isTerminalState(rec.state) && isStale(rec, now, this.maxAgeMs)) {
        this.apply(id, 'unknown', { at: now })
        swept.push(id)
      }
    }
    return swept
  }

  /**
   * f27/F34（2026-10-21，A+C 动作收据权威）：终止动作已由主进程确证后，
   * 以**动作收据**纠正投影。走合法路径 requested→spawning→running→failed，
   * 不直接写终态、不绕过状态机（动作收据是新增证据，非显示层覆盖）。
   * 仅用于「主进程已确认 failed/cancelled」的节点；正常完成不得调用。
   */
  reconcileTerminalFromAction(
    sessionId: string,
    failureKind: FailureKind = 'human_aborted',
    receiptId?: string
  ): SubagentStateRecord {
    const at = this.nowFn()
    return this.reconcileTerminalFromEvidence(sessionId, failureKind, {
      kind: 'action_receipt',
      id: receiptId ?? `action:${sessionId}:${at}`,
      source: 'main_process_action',
      at
    })
  }

  /** 桥侧晚到 cancelReason 的纠正入口（同样受终态重置证据门约束）。 */
  reconcileTerminalFromEvidence(
    sessionId: string,
    failureKind: FailureKind,
    evidence: TransitionEvidence
  ): SubagentStateRecord {
    const cur = this.get(sessionId)
    if (cur.state === 'failed' && cur.failureKind === failureKind) return cur
    // R15.5g A：与 driveTo 合并为单一路径——终态重置边由 driveTo → apply 的证据门求值，
    // 删除第二套「terminal ⇒ 直 apply」分支（行为等价，避免双源通知/双源审计）。
    return this.driveTo(sessionId, 'failed', { failureKind, evidence, at: evidence.at })
  }

  remove(sessionId: string): void {
    this.records.delete(sessionId)
    this.currentRunStartSeq.delete(sessionId)
  }

  subscribe(listener: StateListener): () => void {
    this.listeners.add(listener)
    return () => this.listeners.delete(listener)
  }

  size(): number {
    return this.records.size
  }

  clear(): void {
    this.records.clear()
    this.currentRunStartSeq.clear()
    this.resetCanonicalTerminalMetrics()
  }
}

/** 进程级单例状态权威（渲染层唯一）。 */
export const subagentStateRegistry = new SubagentStateRegistry()

// ============ F702 D6：canonical terminal 消费面（生产读取 + 测试断言） ============

/** 消费 canonical terminal（V2 SessionStateView）；判定与计数见 `SubagentStateRegistry`。 */
export const ingestCanonicalTerminal = (
  sessionId: string,
  view: unknown,
  at?: number
): CanonicalTerminalIngestResult => subagentStateRegistry.ingestCanonicalTerminal(sessionId, view, at)

/** 登记当前 run 起点（新 run 证据先于旧 terminal 生效）；返回是否推进到新 run。 */
export const observeCanonicalRun = (sessionId: string, view: unknown): boolean =>
  subagentStateRegistry.observeCanonicalRun(sessionId, readCanonicalRunStartSeq(view))

/** canonical terminal 消费计数快照（`fastTerminal` = 判据 `fast_terminal>0`）。 */
export const getCanonicalTerminalMetrics = (): CanonicalTerminalMetrics =>
  subagentStateRegistry.canonicalTerminalMetrics()

/** 清零 canonical terminal 消费计数（测试隔离用）。 */
export const resetCanonicalTerminalMetrics = (): void => subagentStateRegistry.resetCanonicalTerminalMetrics()

// ============ 生产读取面（f14 SB2b / E54 补强） ============
// 定位：SB2 交付的注册表在产线**只写不读**（GN-004 O-1）。以下为产线读取的原语——
// 一切「是否运行中/是否收口」的判定经由 `projectSubagentState` 读取投影得出（订阅式收敛）。

/** 读取某会话的状态机投影（**读面**；判定唯一口径）。 */
export const projectSubagentState = (sessionId: string) =>
  subagentStateRegistry.project(sessionId)

/** 当前运行中子会话 id 列表（**读面**）。 */
export const runningSubagentIds = (): string[] => subagentStateRegistry.runningIds()

/** 订阅唯一状态机变更（**读面**；返回取消订阅函数）。listener 无参——订阅方按需重读投影。 */
export const subscribeSubagentState = (listener: () => void): (() => void) =>
  subagentStateRegistry.subscribe(() => listener())

// ============ R17 C2（H-2）：per-node 订阅面 + 合并通知 + 产品默认 ON ============
//
// 依据：.trae/specs/r17-dtotal-under-300/spec.md §1 R17-2/R17-3 + §5 写面
//       （R16.6 原依据：.trae/documents/20261119_模块0_R16_6_Dtotal攻坚与D_DOM根因补刀指导.md §4.1）。
// 纪律：R17 起 **产品默认 ON**；OFF 仅当显式 override（供 W3 跑 C0 对照臂）。
//       OFF 时 per-node 订阅面不被调用，既有 global listeners / `driveTo` /
//       `reconcileTerminalFromEvidence` 行为保持 R16.6 前口径。
// 开关（不自创第三个名字）：新键 `globalThis.__eureka_c2` → env `EUREKA_C2`；
//       兼容 R16.6 旧键 `globalThis.__eureka_r16_6_c2`（harness 曾写布尔 true/false）。
// 回滚：把 `C2_DEFAULT_ENABLED` 一行改回 false 即恢复 R16.6 default-OFF。

/**
 * R17 C2 产品开关缺省值（**单行回滚点**）：true = 产品默认 ON。
 */
const C2_DEFAULT_ENABLED = true

const coerceC2Switch = (value: unknown): boolean | undefined => {
  if (value === false || value === 'off') return false
  if (value === true || value === 'on') return true
  return undefined
}

/**
 * R17 C2 运行时开关（**不缓存**：探针可在不 reload 的情况下逐 case 切换 on/off）。
 * 读取顺序：`globalThis.__eureka_c2` → 旧键 `globalThis.__eureka_r16_6_c2` →
 * `process.env.EUREKA_C2` → 缺省 `C2_DEFAULT_ENABLED`（true）。
 * OFF 仅当显式 `false | 'off'`（新键/旧键）或 env `'off'`。
 */
export const readC2Enabled = (): boolean => {
  try {
    const g = globalThis as unknown as {
      __eureka_c2?: unknown
      __eureka_r16_6_c2?: unknown
      process?: { env?: Record<string, string | undefined> }
    }
    const fromNew = coerceC2Switch(g.__eureka_c2)
    if (fromNew !== undefined) return fromNew
    const fromLegacy = coerceC2Switch(g.__eureka_r16_6_c2)
    if (fromLegacy !== undefined) return fromLegacy
    const fromEnv = coerceC2Switch(g.process?.env?.EUREKA_C2)
    if (fromEnv !== undefined) return fromEnv
    return C2_DEFAULT_ENABLED
  } catch {
    return C2_DEFAULT_ENABLED
  }
}

/** 兼容导出（R16.6 调用面 `AgentChat.tsx` 不破）：与 `readC2Enabled` 同一实现。 */
export const readR166C2 = readC2Enabled

/** 按 node 读取投影（与 `project()` 同口径；纯查询、不造记录）。 */
export const getNodeProjection = (sessionId: string) => subagentStateRegistry.project(sessionId)

/**
 * 按 node 粒度订阅投影变更（C2 读面）：只接收该 `sessionId` 的通知，并按现成
 * `projectionNotifyKey` 语义去重（投影同态不回调）。返回取消订阅函数。
 */
export const subscribePerNode = (sessionId: string, listener: () => void): (() => void) => {
  let lastKey: string | null = null
  return subagentStateRegistry.subscribe((record) => {
    if (record.sessionId !== sessionId) return
    const key = projectionNotifyKey(record)
    if (key === lastKey) return
    lastKey = key
    listener()
  })
}

/**
 * 把同一 microtask 内的多次通知合并成一次（C2 通知面，供 per-node 消费者）。
 * 返回「notify」调用器：首个调用调度一次 `fn`，本 microtask 内后续调用直接合并。
 */
export const notifyCoalesced = (fn: () => void): (() => void) => {
  let scheduled = false
  return () => {
    if (scheduled) return
    scheduled = true
    const flush = () => {
      scheduled = false
      fn()
    }
    if (typeof queueMicrotask === 'function') queueMicrotask(flush)
    else void Promise.resolve().then(flush)
  }
}
