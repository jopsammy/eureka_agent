/**
 * Module 12 domain: minimal subagent state type/projections (ported; no cherry imports).
 *
 * Behaviour matches the corresponding subset of cherry
 * `services/subagent/subagentState.ts`:
 * - closed 9-state enum;
 * - frozen projection expressions (running / terminal / blocked);
 * - `coerceLegacyState` degrades out-of-vocabulary input to explicit `unknown`;
 * - block-status mapping consumes the existing vocabulary only (no new state source).
 *
 * Pure: no I/O, no time/random sources; same input -> same output.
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

export const BASE_STATES: SubagentState[] = ['requested', 'spawning', 'running', 'blocked', 'settling']

export const TERMINAL_STATES: SubagentState[] = ['succeeded', 'failed', 'cancelled', 'unknown']

const STATE_SET = new Set<string>(SUBAGENT_STATES)

/** Frozen derived projections (mirror of cherry contract derivedProjections). */
export const deriveProjections = (state: SubagentState): StateProjection => {
  if (!STATE_SET.has(state)) throw new SubagentStateError(`deriveProjections: illegal state ${String(state)}`)
  return {
    isRunning: state === 'spawning' || state === 'running' || state === 'settling',
    isTerminal: (TERMINAL_STATES as string[]).includes(state),
    isBlocked: state === 'blocked'
  }
}

/** Delegation/message block status -> state (same vocabulary; unknown otherwise). */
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
    case 'unknown':
      return 'unknown'
    default:
      return 'unknown'
  }
}

/** Legacy/unknown string -> state (read path degrades to explicit unknown). */
export const coerceLegacyState = (raw?: string | null): SubagentState => {
  if (typeof raw !== 'string' || !raw) return 'unknown'
  if (STATE_SET.has(raw)) return raw as SubagentState
  return stateFromBlockStatus(raw)
}

export const isTerminalState = (s: unknown): s is SubagentState =>
  typeof s === 'string' && (TERMINAL_STATES as string[]).includes(s)

// ============ f39 W3：nodeActivity 投影层（renderer-only；不改 run 状态机） ============

/**
 * 节点活动投影（**不是 `SubagentState`**；`waiting_children` 不进 run 状态机 /
 * `isRunning` / `derivedProjections`）。
 *
 * 正本：`public/schema/subagent/subagent_state.schema.json` 1.2.0 `NodeActivity` +
 * f39 `spec.md` §2.0.3 + `w0/W0-C3_projection_design.md` §二。
 */
export type NodeActivity = 'running' | 'waiting_children' | 'completed' | 'terminal' | 'idle' | 'unknown'

/** 子树活动 run 引用（cherry id 空间；`runId` 可缺省 = 不可判定，不伪造）。 */
export interface SubtreeActivityRunRef {
  /** **cherry id 空间（`session_*`）**；公共 API 只出 cherry。 */
  sessionId: string
  /** 核 id（`ses_*`），仅审计/对账用。 */
  kernelSessionId?: string
  runId?: string | null
  state: string
  idSpace?: 'cherry'
}

/**
 * 子树活动聚合结果（权威 = cherry；renderer 只消费、不自行 BFS）。
 * 形状冻结：`w0/W0-C3_projection_design.md` §1.1。
 */
export interface SubtreeActivity {
  sessionId: string
  /** 任一非终态 run，或 `activityUnknown`，或命中 spawn 宽限。 */
  active: boolean
  runningRuns: SubtreeActivityRunRef[]
  runningSessionIds: string[]
  activityUnknown: boolean
  source: 'kernel_status_children' | 'cherry_projection' | 'mixed' | 'unknown'
  observedAt: string
  spawnGraceUntil?: string
  kernelRootSessionId?: string
  kernelOnlyAudit?: string[]
}

const NODE_ACTIVITY_SET = new Set<string>([
  'running',
  'waiting_children',
  'completed',
  'terminal',
  'idle',
  'unknown'
])

/**
 * `SubtreeActivity` 是否按「活动」处理（fail-closed）：
 * `active === true` 或 `activityUnknown === true` ⇒ 活动；缺省/null ⇒ 非活动。
 */
export const subtreeActivityIsActive = (subtree?: SubtreeActivity | null): boolean =>
  subtree?.active === true || subtree?.activityUnknown === true

/**
 * 节点活动派生（正本；映射优先级钉死，见 W0-C3 §2.2）。
 *
 * 1. run still active（requested / spawning / running / settling / blocked）⇒ `running`
 *    （即使后代也活跃，也不得标 waiting）；
 * 2. run terminal（succeeded / failed / cancelled）且子树活动/unknown ⇒ `waiting_children`；
 * 3. succeeded ⇒ `completed`；failed/cancelled ⇒ `terminal`；
 * 4. 无 run / idle ⇒ `idle`；run unknown ⇒ `unknown`（不伪造 completed）。
 *
 * 纯函数：零 I/O、零时间/随机源、同输入同输出、不改输入。
 */
export const deriveNodeActivity = (
  runState: SubagentState | null | undefined,
  subtree?: SubtreeActivity | null
): NodeActivity => {
  if (runState === null || runState === undefined) return 'idle'
  // 活动前态 / 运行态 / 收尾中 / 阻塞（等待权限/问答）都仍属活动，不标 waiting。
  if (
    runState === 'requested' ||
    runState === 'spawning' ||
    runState === 'running' ||
    runState === 'settling' ||
    runState === 'blocked'
  ) {
    return 'running'
  }
  const terminal = runState === 'succeeded' || runState === 'failed' || runState === 'cancelled'
  if (terminal && subtreeActivityIsActive(subtree)) return 'waiting_children'
  if (runState === 'succeeded') return 'completed'
  if (runState === 'failed' || runState === 'cancelled') return 'terminal'
  // 词表外 / unknown：显式 unknown，不伪造 completed。
  return 'unknown'
}

// ============ f39 W7/T10：run incarnation 投影（reuse child 续接重激活） ============

/**
 * 节点**自身**当前活动 run（`runningRuns.sessionId === nodeId`）。
 *
 * 子树活动按「本会话 + 全部后代」聚合；只取 `sessionId === nodeId` 的那条才是
 * 本节点自己的 run。返回 `null` = 本节点自身无活动 run（活动只来自后代 ⇒ 父等待）。
 *
 * 纪律：只读投影，不做 id 映射（`nodeId` 必须是 cherry id 空间）。
 */
export const ownActiveRunOf = (
  nodeId: string,
  subtree?: SubtreeActivity | null
): SubtreeActivityRunRef | null => {
  if (typeof nodeId !== 'string' || nodeId === '') return null
  const runs = Array.isArray(subtree?.runningRuns) ? subtree.runningRuns : []
  return runs.find((run) => run?.sessionId === nodeId) ?? null
}

/**
 * f39 T10：节点自身活动 run ⇒ 以该 run 状态覆盖旧终态（run incarnation 投影）。
 *
 * 背景：root 视图不订阅被复用 child 的频道，registry/terminalFacts 会停留在**旧 run**
 * 终态（succeeded）；但子树活动（cherry 聚合）能看到该 child 的**新 run** 仍在跑。
 * 返回 `null` = 自身无活动 run（调用方回退 registry/terminalFacts 口径）。
 */
export const runStateFromOwnActivity = (
  nodeId: string,
  subtree?: SubtreeActivity | null
): SubagentState | null => {
  const own = ownActiveRunOf(nodeId, subtree)
  if (!own) return null
  return coerceLegacyState(own.state)
}

/**
 * N13：终态优先门——stale 子树活动快照不得压回已确认终态。
 *
 * 背景（N13 缺陷）：`stateOfChild = runStateFromOwnActivity(...) ?? stateOfChildStatic(id)`。
 * 终止确认后（terminalFacts 已生效、registry 已终态），上一次 `subtreeActivity` 轮询快照
 * 仍可能把该节点列为 running（快照 `observedAt` 早于终态 `endedAt`）。此时裸用
 * `runStateFromOwnActivity` 会让节点在 UI 上继续显示 running，直到 1500ms 轮询刷新——
 * 这是 record→UI 秒级滞后的主因。
 *
 * 本门只压「已确认终态」被 stale 快照覆盖的场景，**保留** T10「旧终态被新 run 重激活」语义：
 * - 无确认终态事实（`terminalEndedAt` 缺省）⇒ 原样返回活动 run 状态（含自然成功后复用）；
 * - 静态非终态 ⇒ 原样返回活动 run 状态；
 * - 静态终态 + 事实：仅当**可证明是新 run**（runId 不同，或活动 `observedAt` 晚于事实
 *   `endedAt`）才覆盖，否则返回 `null`（调用方回退静态终态，fail-closed）。
 *
 * 纯函数：零 I/O、零时间/随机源、同输入同输出、不改输入。
 */
export interface ActivityOverrideGate {
  /** 节点静态口径状态（terminalFacts 生效值优先，否则 registry）。 */
  staticState: SubagentState
  /** 生效终态事实的 endedAt（ISO；无事实 = null/缺省）。 */
  terminalEndedAt?: string | null
  /** 生效终态事实的 runId（可选；用于区分新旧 run）。 */
  terminalRunId?: string | null
}

/**
 * 终态事实「静默窗」：record.confirmedAt 可能**早于**核 message.completed（实测 D_record 恒负），
 * 因此 confirmedAt 之后短时间内采集的 busy 快照仍可能把节点列为 running（核/桥尚未真正 idle）。
 * 该窗口内确认终态优先；窗口之后若活动仍持续，则视为新 run（重激活）。
 */
export const TERMINAL_FACT_ACTIVITY_GRACE_MS = 2000

export const runStateFromOwnActivityGuarded = (
  nodeId: string,
  subtree: SubtreeActivity | null | undefined,
  gate: ActivityOverrideGate
): SubagentState | null => {
  const ownState = runStateFromOwnActivity(nodeId, subtree)
  if (!ownState) return null
  const staticTerminal =
    gate.staticState === 'succeeded' || gate.staticState === 'failed' || gate.staticState === 'cancelled'
  if (!staticTerminal) return ownState
  const endedAt = typeof gate.terminalEndedAt === 'string' ? gate.terminalEndedAt : ''
  // 无确认终态事实 ⇒ 保留原重激活语义（旧 natural-succeeded + 新 run 仍须可见）。
  if (endedAt === '') return ownState
  const own = ownActiveRunOf(nodeId, subtree)
  const factRunId =
    typeof gate.terminalRunId === 'string' && gate.terminalRunId !== '' ? gate.terminalRunId : null
  const ownRunId = typeof own?.runId === 'string' && own.runId !== '' ? own.runId : null
  // runId 证据优先：不同 runId ⇒ 新 run（即使快照时钟早于 endedAt，时钟错位不误杀）。
  if (factRunId && ownRunId && factRunId !== ownRunId) return ownState
  const observedMs = Date.parse(subtree?.observedAt ?? '')
  const endedMs = Date.parse(endedAt)
  // 静默窗之后仍观察到活动 ⇒ 新 run（重激活保留）。
  if (
    Number.isFinite(observedMs) &&
    Number.isFinite(endedMs) &&
    observedMs > endedMs + TERMINAL_FACT_ACTIVITY_GRACE_MS
  ) {
    return ownState
  }
  // stale / settle-window 快照：终态优先（不得把已确认终态洗回运行中）。
  return null
}

/**
 * f39 T10：为节点**自身活动 run** 注入 runId（不伪造：无对应 run / 已有 runId 时原样返回）。
 *
 * `runId` 是 renderer 可得的 run incarnation 证据（宿主按本回合 usage 起点派生）；
 * 无证据 ⇒ 保持缺省（`data-run-id` 不出现），不得编造。
 */
export const withActiveRunId = (
  activity: SubtreeActivity,
  nodeId: string,
  runId?: string | null
): SubtreeActivity => {
  const normalized = typeof runId === 'string' && runId.trim() !== '' ? runId : null
  if (!normalized || !Array.isArray(activity?.runningRuns)) return activity
  const index = activity.runningRuns.findIndex((run) => run?.sessionId === nodeId)
  if (index < 0) return activity
  const existing = activity.runningRuns[index]
  if (typeof existing?.runId === 'string' && existing.runId !== '') return activity
  const runningRuns = activity.runningRuns.slice()
  runningRuns[index] = { ...existing, runId: normalized }
  return { ...activity, runningRuns }
}

/**
 * 词表外/legacy → `NodeActivity`（独立于 `coerceLegacyState`；后者行为不变）。
 *
 * | 输入 | 输出 |
 * |---|---|
 * | running / requested / spawning / settling / blocked | running |
 * | waiting_children | waiting_children |
 * | completed / succeeded | completed |
 * | terminal / failed / cancelled | terminal |
 * | idle / null / undefined / '' | idle |
 * | unknown / 词表外 | unknown（不抛错、不伪造 completed） |
 */
export const coerceNodeActivity = (raw?: string | null): NodeActivity => {
  if (raw === null || raw === undefined || raw === '') return 'idle'
  switch (raw) {
    case 'running':
    case 'requested':
    case 'spawning':
    case 'settling':
    case 'blocked':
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
      return 'idle'
    default:
      return NODE_ACTIVITY_SET.has(raw) ? (raw as NodeActivity) : 'unknown'
  }
}
