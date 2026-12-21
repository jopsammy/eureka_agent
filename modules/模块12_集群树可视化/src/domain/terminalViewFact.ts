/**
 * F701-a INT-W13 · TerminalView → 终止事实纯映射（domain 层）
 *
 * 定位：`domain` 纯函数。零 I/O、零时间/随机、不抛、不改输入。
 * 输入：`TerminalSnapshot` + 兼容 V2 `SessionStateView.terminal` 的最小视图
 *       （status / confirmed / integrity / source / terminal_id + optional reason / confirmed_at / terminal_event_id）。
 * 输出：`{ snapshot, fact, accepted, reason }`。
 *
 * 硬约束（fail-closed，不伪造）：
 * - 只复用 K-11 `applyTerminalView` 做接受门（confirmed + verified + kernel + terminal_id 首次见到）；
 * - 仅当**事实可产出**时推进 snapshot；否则 snapshot 原样返回，保持可重试（不把缺字段的 terminal_id 提前记入 seen）；
 * - `endedAt` **只取 `confirmed_at`**（按 `public/schema/terminal/terminal_view.schema.json` 的 timestamp 形状校验）；
 *   **禁止**用 `accepted_at` / `now()` / 任何本地推断冒充；
 * - F701-a INT-W17（1C）：`seq` 逐字透传 `terminal.seq`（仅有限数）；缺失/非法不产出该字段；
 * - `TerminalFactLike.state` 值域 = `cancelled` | `failed`（f39 谱系 UI 值域）：
 *     `reason=failed` → `failed`；`reason=interrupted` → `cancelled`；
 *     `reason=completed` / `null` / 其他 → **不产出**（`completed` 是正常完成，不是 cancelled/failed；
 *     本层不把正常完成伪装成终止事实——映射归属由 owner 决策，登记为残余）。
 * - 不变量：`accepted === (fact !== null)`；`reason === null ⇔ accepted`；`accepted` 时 snapshot.version 才 +1。
 *
 * 幂等：同 `terminal_id` 第二次起 `applyTerminalView` 返回 `idempotent_duplicate` → 无新 fact、版本不变。
 */

import { applyTerminalView } from './isObjectModel'
import type { TerminalSnapshot, TerminalViewLike } from './isObjectModel'

/** `terminal_view.schema.json#/definitions/timestamp` 的字符串形状（draft-07 契约原文）。 */
const SCHEMA_TIMESTAMP = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,3})?Z$/

/** V2 `TerminalView.reason` 值域（契约原文）。 */
export type TerminalViewReason = 'completed' | 'interrupted' | 'failed'

/** V2 `SessionStateView.terminal` 的最小消费子集（字段名与契约逐字一致）。 */
export interface SessionStateTerminalLike {
  status: TerminalViewLike['status']
  confirmed: boolean
  integrity: TerminalViewLike['integrity']
  source: TerminalViewLike['source']
  terminal_id?: string | null
  terminal_event_id?: string | null
  reason?: TerminalViewReason | null
  confirmed_at?: string | null
  /**
   * F701-a INT-W17（1C）：本终端事务在会话事件日志中的 seq。
   * 只有有限数才透传；缺失/非法 = 不产出该字段（不伪造生产端）。
   */
  seq?: number | null
}

/**
 * V2 `/state` 的消费子集（F701-a INT-W17 / 1C：`run_start_seq` 为可选新增字段）。
 * 仅声明消费侧读取面；不伪造生产端，字段缺失 = 未知。
 */
export interface SessionStateViewLike {
  state?: string | null
  stale?: boolean | null
  terminal_confirmed?: boolean | null
  run_start_seq?: number | null
  terminal?: SessionStateTerminalLike | null
}

/** UI 侧终止事实（f39 值域：只承载 cancelled / failed）。 */
export interface TerminalFactLike {
  terminalId: string
  terminalEventId: string | null
  state: 'cancelled' | 'failed'
  /** 逐字来自 `confirmed_at`；不接受 accepted_at / now。 */
  endedAt: string
  reason: TerminalViewReason
  /** F701-a INT-W17（1C）：逐字透传 `terminal.seq`；缺失 = 不产出该字段。 */
  seq?: number | null
}

export interface TerminalViewFactResult {
  snapshot: TerminalSnapshot
  fact: TerminalFactLike | null
  /** `true` ⇔ `fact !== null`（事实被接受）。 */
  accepted: boolean
  /** `null` ⇔ `accepted`；否则为拒绝/扣留原因码。 */
  reason: string | null
}

function snapshotOf(snapshot: TerminalSnapshot | null | undefined): TerminalSnapshot {
  if (!snapshot || typeof snapshot !== 'object') return { version: 0, seenTerminalIds: [] }
  const version = Number.isFinite(snapshot.version) && snapshot.version >= 0 ? snapshot.version : 0
  const seen = Array.isArray(snapshot.seenTerminalIds) ? [...snapshot.seenTerminalIds] : []
  return { version, seenTerminalIds: seen }
}

function toTerminalViewLike(view: SessionStateTerminalLike): TerminalViewLike {
  return {
    status: view.status,
    confirmed: view.confirmed,
    integrity: view.integrity,
    source: view.source,
    terminal_id: view.terminal_id ?? null
  }
}

/**
 * I-3 = B（人类 W17 裁决）：`completed` 继续 withheld，**不**映射为 UI「完成」。
 * 本函数只接受 failed / interrupted；未来若误把 completed 加进来，
 * `src/domain/__tests__/runGate.test.ts` 的 completed-B 锁定用例会红。
 */
function reasonToState(reason: SessionStateTerminalLike['reason']): 'cancelled' | 'failed' | null {
  if (reason === 'failed') return 'failed'
  if (reason === 'interrupted') return 'cancelled'
  return null
}

function optionalId(value: unknown): string | null {
  return typeof value === 'string' && value.trim().length > 0 ? value : null
}

/**
 * 纯映射：TerminalSnapshot + V2 terminal 视图 → 终止事实（fail-closed）。
 *
 * `view.accepted_at` 即使存在也**不参与**任何字段计算——它甚至不在入参类型里。
 */
export function applyTerminalViewToFact(
  snapshot: TerminalSnapshot,
  view: SessionStateTerminalLike
): TerminalViewFactResult {
  const base = snapshotOf(snapshot)
  if (!view || typeof view !== 'object') {
    return { snapshot: base, fact: null, accepted: false, reason: 'invalid_view' }
  }

  const applied = applyTerminalView(base, toTerminalViewLike(view))
  if (!applied.accepted) {
    return { snapshot: applied.snapshot, fact: null, accepted: false, reason: applied.reason }
  }

  const terminalId = optionalId(view.terminal_id)
  const state = reasonToState(view.reason)
  const confirmedAt = view.confirmed_at
  // F701-a INT-W17（1C）：只透传有限数 seq；缺失/非法不产出该字段（不伪造生产端）。
  const seq = typeof view.seq === 'number' && Number.isFinite(view.seq) ? view.seq : null

  if (!terminalId) {
    // applyTerminalView 已拒绝缺 id；此处仅为类型收窄与 fail-closed 兜底。
    return { snapshot: base, fact: null, accepted: false, reason: 'fact_withheld:missing_terminal_id' }
  }
  if (!state) {
    return {
      snapshot: base,
      fact: null,
      accepted: false,
      reason: `fact_withheld:reason:${String(view.reason ?? null)}`
    }
  }
  if (typeof confirmedAt !== 'string' || !SCHEMA_TIMESTAMP.test(confirmedAt)) {
    return { snapshot: base, fact: null, accepted: false, reason: 'fact_withheld:missing_confirmed_at' }
  }

  const fact: TerminalFactLike = {
    terminalId,
    terminalEventId: optionalId(view.terminal_event_id),
    state,
    endedAt: confirmedAt,
    reason: view.reason as TerminalViewReason
  }
  // 条件性写入：保持既有 fact 形状在无 seq 生产端时逐字不变（回归无损）。
  if (seq !== null) fact.seq = seq

  return {
    snapshot: applied.snapshot,
    fact,
    accepted: true,
    reason: null
  }
}
