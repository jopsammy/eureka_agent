/**
 * 主进程侧子会话唯一状态机（SubagentState Machine，主进程镜像）——f14 SB2 / E54。
 *
 * 变更文档：.trae/documents/20261001_模块0_子会话状态单一权威.md
 * 依据：plans/01 §3.1/§3.2/§3.3/§3.4；spec §五 IV4。
 * 契约唯一真相源：public/schema/subagent/subagent_state.schema.json（SB0① 冻结，**只读消费**）。
 *
 * 作用域：本模块是**主进程**（ChildSessionCoordinator 生命周期聚合层）与唯一状态机的**接入适配**——
 * - `ChildSessionCoordinator` 的 `ChildLifecycle`（idle/opening/running/stopping/succeeded/failed/unknown）
 *   是**执行态投影**（plans/01 §3.3 第 3 层，合法），本模块只做「生命周期 ↔ 统一状态」双射与
 *   **路径合法性守卫**（协调器的每次状态变更必须在统一状态机中存在一条合法路径），不改其内部枚举语义。
 * - 漂移由离线用例守护（I12：禁进运行期热路径）。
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
export type EvidenceKind = 'action_receipt' | 'cancel_reason'

export interface StateTransition {
  from: SubagentState[]
  to: SubagentState[]
  failureKind?: FailureKind[]
  evidence?: EvidenceKind[]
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
export const FAILURE_KINDS: FailureKind[] = ['error', 'human_aborted', 'timeout']

/** 权威转移表（契约 transitions.default 镜像）。 */
export const TRANSITIONS: StateTransition[] = [
  { from: ['requested'], to: ['spawning'] },
  { from: ['spawning'], to: ['running'] },
  { from: ['spawning'], to: ['failed'], failureKind: ['error'] },
  { from: ['running'], to: ['blocked'] },
  { from: ['blocked'], to: ['running'] },
  { from: ['running', 'blocked'], to: ['settling'] },
  { from: ['settling'], to: ['succeeded', 'failed', 'cancelled', 'unknown'] },
  { from: ['running'], to: ['failed'], failureKind: ['error', 'timeout', 'human_aborted'] },
  { from: ['running'], to: ['cancelled'] },
  { from: ['requested', 'spawning', 'running', 'blocked', 'settling'], to: ['unknown'] },
  { from: ['unknown'], to: ['succeeded', 'failed', 'cancelled'] },
  {
    from: ['succeeded', 'failed', 'cancelled'],
    to: ['failed'],
    failureKind: ['human_aborted', 'timeout', 'error'],
    evidence: ['action_receipt', 'cancel_reason']
  }
]

export const DERIVED_PROJECTIONS = {
  isRunning: { expr: 'state in {spawning, running, settling}', states: ['spawning', 'running', 'settling'] },
  isTerminal: { expr: 'state in {succeeded, failed, cancelled, unknown}', states: TERMINAL_STATES },
  isBlocked: { expr: 'state == blocked', states: ['blocked'] }
} as const

const STATE_SET = new Set<string>(SUBAGENT_STATES)

export const isTerminalState = (s: unknown): s is SubagentState =>
  typeof s === 'string' && (TERMINAL_STATES as string[]).includes(s)

export const deriveProjections = (
  state: SubagentState
): { isRunning: boolean; isTerminal: boolean; isBlocked: boolean } => {
  if (!STATE_SET.has(state)) throw new SubagentStateError(`deriveProjections: 非法状态值 ${String(state)}`)
  return {
    isRunning: state === 'spawning' || state === 'running' || state === 'settling',
    isTerminal: (TERMINAL_STATES as string[]).includes(state),
    isBlocked: state === 'blocked'
  }
}

/** 主进程协调器七态（ChildLifecycle）→ 统一状态。 */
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
    case 'cancelled':
      return 'cancelled'
    case 'unknown':
      return 'unknown'
    default:
      return 'unknown'
  }
}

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
      return 'failed'
    case 'cancelled':
      return 'cancelled'
    default:
      return 'unknown'
  }
}

/** from → to 是否存在合法路径（契约图可达）。 */
export const isLegalPath = (
  from: SubagentState,
  to: SubagentState,
  failureKind?: FailureKind,
  evidenceKind?: EvidenceKind
): boolean => {
  if (!STATE_SET.has(from) || !STATE_SET.has(to)) return false
  if (from === to) return true
  const queue: SubagentState[] = [from]
  const visited = new Set<SubagentState>([from])
  while (queue.length > 0) {
    const cur = queue.shift() as SubagentState
    for (const t of TRANSITIONS) {
      if (!t.from.includes(cur)) continue
      for (const next of t.to) {
        if (next === to) {
          if (t.evidence && t.evidence.length > 0 && (!evidenceKind || !t.evidence.includes(evidenceKind))) continue
          if (to !== 'failed') return true
          if (!t.failureKind || t.failureKind.length === 0) return true
          if (failureKind === undefined || t.failureKind.includes(failureKind)) return true
        }
        if (!visited.has(next)) {
          visited.add(next)
          queue.push(next)
        }
      }
    }
  }
  return false
}

/**
 * 协调器生命周期变更守卫：变更前后映射到统一状态，须存在合法路径。
 * 不合法 = fail-loud（禁止协调器产出统一状态机不可达的状态跳变）。
 */
export const assertChildLifecycleLegal = (
  fromLifecycle: string | null | undefined,
  toLifecycle: string | null | undefined,
  failureKind?: FailureKind,
  evidenceKind?: EvidenceKind
): void => {
  const from = stateFromChildLifecycle(fromLifecycle)
  const to = stateFromChildLifecycle(toLifecycle)
  if (!isLegalPath(from, to, failureKind, evidenceKind)) {
    throw new SubagentStateError(
      `非法协调器状态变更 ${fromLifecycle}(${from}) → ${toLifecycle}(${to})：统一状态机无可达路径`
    )
  }
}

/** reason（协调器 failed 细分）→ failureKind。 */
export const failureKindOfReason = (reason?: string): FailureKind | undefined => {
  if (reason === 'human_aborted' || reason === 'error' || reason === 'timeout') return reason
  return undefined
}

/**
 * Madoka 事务词表 → 统一状态（F19 E3，2026-10-05，
 * 变更文档 20261005_模块0_F19E3状态词表三源统一.md）。
 *
 * 渲染侧同名映射（services/subagent/subagentState.ts mapMadokaStatus）的主进程镜像——
 * 双镜像钉同一张字面表（漂移由两侧各自套件比对同表守护）。裸值归一：桥接早期应答
 * 形态 bare succeeded/failed 与 execution_* 同语义。词表外 token 返 null（fail-closed）。
 * 消费点：EurekaAgentService.startChildStreamBridge 的 T-03 一次性终态反查。
 *
 * C1（2026-12-15，anyaforger-full-wiring FC6）：canonical `terminal_resumable` 三态对齐（可选第二参）：
 * - `interrupted` + `terminalResumable=true`  → `blocked`（可续中断/等待自动续跑：非终态、非永久取消）；
 * - `interrupted` + `terminalResumable=null`  → `blocked`（不可判定：不猜 true/false，不压成永久 cancelled）；
 * - `interrupted` + `terminalResumable=false` → `cancelled`（用户显式 stop，永久不可续）；
 * - 单参旧调用（未传 canonical 三态）保持既有字面表 `interrupted → cancelled`（双镜像 R-C09 一致；
 *   渲染侧镜像由 U1a 同步可选参数语义）。
 * 边界：`failed` 只来自 failed/execution_failed（failureKind=error）；`cancelled` 只来自 rejected/cancelled/
 * execution_cancelled 或显式 interrupted(resumable=false)（永久不可续）；可续中断永不压成 failed/cancelled。
 */
export interface MapMadokaStatusOptions {
  /** canonical `terminal_resumable` 三态（来自核 /state 四轴）；仅 interrupted token 有意义。 */
  terminalResumable?: boolean | null
}

/**
 * C1 HARD-1 修复（2026-12-15）：renderer 双镜像回归测试 R-A12 的主镜像文本解析器仅识别
 * `^case 'x':$` + 首条 `^return {` 登记单参冻结表；`interrupted` 分支因此不得写成块语法
 * （`case 'interrupted': {`），且 canonical 可续/不可判定等待分支经本 helper 返回（避免块内
 * `return {` 被解析器误登记为单参语义）。单参旧调用仍登记/返回 `{ to: 'cancelled' }`。
 */
const interruptedResumableWaitStatus = (): { to: SubagentState } => ({ to: 'blocked' })

export const mapMadokaStatus = (
  status?: string | null,
  options?: MapMadokaStatusOptions
): { to: SubagentState; failureKind?: FailureKind } | null => {
  switch (status) {
    case 'running':
      return { to: 'running' }
    case 'awaiting_human':
    case 'recovery_required':
    // GAP-5（2026-12-15）：合法治理中间态（未进入执行）→ blocked（非运行、非终态）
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
    // rejected = 人类拒绝上交 ⇒ 终止（cancel 语义）；核 terminal_reason 终态（防御性映射，防他源 no-op）
    case 'rejected':
    case 'cancelled':
    case 'execution_cancelled':
      return { to: 'cancelled' }
    // C1 canonical 三态：显式传入 true/null ⇒ 可续中断/不可判定 → 非终态等待（blocked，不压成永久 cancelled）；
    // false/未传 ⇒ cancelled（false=用户显式 stop 永久不可续；未传=legacy 单参冻结表，双镜像 R-A12 同表）。
    case 'interrupted':
      if (options && (options.terminalResumable === true || options.terminalResumable === null)) {
        return interruptedResumableWaitStatus()
      }
      return { to: 'cancelled' }
    case 'completed':
    case 'done':
      return { to: 'succeeded' }
    default:
      return null
  }
}
