/**
 * F701-a INT-W17 · V2 confirmed fact 的 run 维度覆盖门（1C `run_start_seq` + 极性 A′）
 *
 * 背景（W15 设计 → W16 批准输入 → W17 人类裁决）：
 * - V2 `terminal_view` / `session_state_view` 的终止事实本身没有 run 标识；
 * - 1C（人类 W17 裁决）：`run_start_seq`（本 run 首个 user prompt 在会话事件日志中的 seq）
 *   与会话内单调的 `terminal.seq` 同域 ⇒ `fact.seq < run_start_seq` 可确定「旧 run 的
 *   终止事实」；无跨时钟问题，且对重叠 run 正确；
 * - A′（人类 W17 裁决）：`unknown` 仅在存在当前 run 正证据（`/state=running|stopping`
 *   或更新的 `run_start_seq`）时 withheld；否则沿用历史展示（**不删历史、不回写 running**）。
 *
 * 纯函数纪律：零 I/O、零时间/随机、不抛异常、不改入参；所有判定可被独立复算。
 *
 * 不变量（W17 口径，与 W15 设计的差异已显式登记）：
 * - `usable ⇔ state === 'active-run'`；
 * - `merge ⇒ usable` **仅对 old polarity 成立**；A′ 的 `unknown` 允许
 *   `merge=true, usable=false`（保留历史展示），这是本门的显式语义；
 * - `withheld ⇒ 不删除事实`（调用方只控制当前投影，不改持久集合）；
 * - `state === 'unknown'` 必须带 `reason`，不得退化为 `active`；
 * - 判定顺序：superseded → state(running/stopping) → runId 不等 → seq 旧 →
 *   state 同轮复确认/newer_terminal → runId 相等 → seq 当前 → unknown(A′)。
 *   该顺序保证「新 run 正证据」先于任何沿用旧 fact 的路径。
 */

/** 门状态（W17 收敛：no-run / active-run / stale-fact / unknown）。 */
export type V2RunGateState = 'no-run' | 'active-run' | 'stale-fact' | 'unknown'

/** 该 fact 与当前 run 的归属依据（诊断/复算用）。 */
export type V2RunGateRunAffiliation =
  | 'seq'
  | 'runId'
  | 'state-confirm'
  | 'unmapped'
  | 'unknown'

/** V2 终止事实的最小入参（字段名与消费侧 `TerminalFactLike` 对齐）。 */
export interface V2RunGateFactLike {
  terminalId?: string | null
  /** `terminal_view.seq`（本终端事务在会话事件日志中的 seq；缺失/非法 = null）。 */
  seq?: number | null
  /** 仅作诊断/历史保留；1C 门不以时间比较为主。 */
  endedAt?: string | null
  supersededAt?: string | null
  /** 预留：稳定 run id（当前 V2 契约无 run_id；两侧都非空时才比较）。 */
  runId?: string | null
}

/** `/state` 的结构性观测（W15 §2.2：`stale === false` 才可信）。 */
export interface V2RunGateStateObsLike {
  state?: string | null
  stale?: boolean | null
  terminalId?: string | null
  terminalConfirmed?: boolean | null
}

export interface V2RunGateInput {
  fact: V2RunGateFactLike | null | undefined
  /** 1C：当前 run 的首个 user prompt seq（缺失/非法 = null ⇒ 不能做 seq 门）。 */
  runStartSeq?: number | null
  /** 预留：当前 runId（与 `fact.runId` 两侧都非空时优先于 seq）。 */
  currentRunId?: string | null
  stateObs?: V2RunGateStateObsLike | null
}

export interface V2RunGateDecision {
  state: V2RunGateState
  /** 是否可作「当前 run 已终止」的证据。 */
  usable: boolean
  /** 是否允许该 V2 fact 覆盖 base/live 投影。 */
  merge: boolean
  /** 是否显式 withheld（效果 = 不覆盖当前投影；事实本身保留）。 */
  withheld: boolean
  /** 机器可读原因码。 */
  reason: string
  runAffiliation: V2RunGateRunAffiliation
}

const isNonEmptyString = (value: unknown): value is string =>
  typeof value === 'string' && value.trim() !== ''

const finiteNumberOrNull = (value: unknown): number | null =>
  typeof value === 'number' && Number.isFinite(value) ? value : null

const noRun = (): V2RunGateDecision => ({
  state: 'no-run',
  usable: false,
  merge: false,
  withheld: false,
  reason: 'no_fact',
  runAffiliation: 'unmapped'
})

const active = (
  runAffiliation: Extract<V2RunGateRunAffiliation, 'seq' | 'runId' | 'state-confirm'>,
  reason: string
): V2RunGateDecision => ({
  state: 'active-run',
  usable: true,
  merge: true,
  withheld: false,
  reason,
  runAffiliation
})

const stale = (
  runAffiliation: Extract<V2RunGateRunAffiliation, 'seq' | 'runId' | 'state-confirm' | 'unmapped'>,
  reason: string
): V2RunGateDecision => ({
  state: 'stale-fact',
  usable: false,
  merge: false,
  withheld: true,
  reason,
  runAffiliation
})

/**
 * A′：证据不足时沿用历史展示（不删事实、不回写 running）。
 * 这是本门唯一允许 `merge=true ∧ usable=false` 的分支（W15 `merge ⇒ usable` 在 A′ 下收窄）。
 */
const unknown = (reason: string): V2RunGateDecision => ({
  state: 'unknown',
  usable: false,
  merge: true,
  withheld: false,
  reason,
  runAffiliation: 'unknown'
})

/**
 * 判定一个 V2 confirmed fact 是否可覆盖当前投影。
 *
 * P3（顺序重派）核心：`fact.seq < run_start_seq` ⇒ `stale-fact`（旧 run 不压制新 run）。
 * P5：可信 `/state=running|stopping` ⇒ `stale-fact`（契约保证 terminal 未确认）。
 * P6：可信 `/state=terminal` 且 `terminal_id` 与本 fact 相同 ⇒ 同轮复确认 `active-run`。
 * P8：`supersededAt` ⇒ `stale-fact`。
 * P12：可信 `/state=terminal` 且 `terminal_id` 不同 ⇒ 更新 terminal ⇒ 本 fact `stale-fact`。
 * null：`run_start_seq` 缺失且无正证据 ⇒ `unknown`（A′：历史展示）。
 */
export function decideV2FactRunGate(input: V2RunGateInput): V2RunGateDecision {
  const fact = input?.fact ?? null
  if (!fact) return noRun()

  // 1) 已被更新 run 作废（历史保留）。
  if (fact.supersededAt != null) return stale('unmapped', 'superseded')

  const stateObs = input?.stateObs ?? null
  // W15 §2.2：只有 `stale === false` 的观测可作结构性证据；stale/缺失均不信任。
  const stateTrusted = stateObs != null && stateObs.stale === false

  // 2) 当前 run 未终止的正证据：契约保证 terminal_confirmed=false。
  if (stateTrusted && (stateObs?.state === 'running' || stateObs?.state === 'stopping')) {
    return stale('state-confirm', 'state_not_terminal')
  }

  const factRunId = isNonEmptyString(fact.runId) ? fact.runId : null
  const currentRunId = isNonEmptyString(input?.currentRunId) ? input.currentRunId : null

  // 3) runId 权威不等（两侧都非空才比较；1C seq 为主，runId 可用时优先）。
  if (factRunId !== null && currentRunId !== null && factRunId !== currentRunId) {
    return stale('runId', 'newer_run_id')
  }

  const factSeq = finiteNumberOrNull(fact.seq)
  const runStartSeq = finiteNumberOrNull(input?.runStartSeq)

  // 4) 1C 主门：本 fact 的终止 seq 早于当前 run 起点 ⇒ 旧 run。
  //    该判定先于同轮复确认，避免「上一轮缓存的 terminal 观测」压过新 run 的 seq 证据。
  if (factSeq !== null && runStartSeq !== null && factSeq < runStartSeq) {
    return stale('seq', 'ended_before_run_start')
  }

  // 5) 同轮 `/state` 复确认 / 更新 terminal（仅可信观测）。
  if (stateTrusted && stateObs?.state === 'terminal' && stateObs.terminalConfirmed !== false) {
    const observedTerminalId = isNonEmptyString(stateObs.terminalId) ? stateObs.terminalId : null
    const factTerminalId = isNonEmptyString(fact.terminalId) ? fact.terminalId : null
    if (observedTerminalId !== null && factTerminalId !== null) {
      if (observedTerminalId === factTerminalId) {
        return active('state-confirm', 'state_confirmed')
      }
      return stale('state-confirm', 'newer_terminal')
    }
  }

  // 6) runId 权威相等。
  if (factRunId !== null && currentRunId !== null && factRunId === currentRunId) {
    return active('runId', 'run_id_match')
  }

  // 7) 1C 主门：本 fact 的 seq 落在当前 run 内 ⇒ 当前 run 的终止事实。
  if (factSeq !== null && runStartSeq !== null) {
    return active('seq', 'seq_in_current_run')
  }

  // 8) 证据不足：A′ ⇒ 保留历史展示（不删、不回写 running）。
  const reason =
    runStartSeq === null ? 'missing_run_start_seq' : factSeq === null ? 'missing_fact_seq' : 'not_comparable'
  return unknown(reason)
}
