/**
 * F02-R10 WP2：跳过「已确认终态」节点的子树活动重探（纯判据）。
 *
 * 动机：`ClusterTreeTrigger` 的 subtree activity 探测会在终止事件的临界窗口内对
 * **已确认终态**的节点持续发 IPC 探测，结果等价仍会触发 setState → vm/layout 重算。
 * 终态节点的活动已由 `terminalFacts` 权威压制（N13 终态优先门），继续探测没有收益。
 *
 * 判据（全部满足才跳过）：
 * - 开关 ON（`isSkipTerminalSubtreeProbeEnabled()`；OFF ⇒ 逐字回退旧全量探测）；
 * - 不是根节点（根永远探测）；
 * - `terminalFacts[id]` 存在（= hook 已按有效性门过滤后的**有效**终态事实）；
 * - **没有新 run 证据**：
 *   ① 当前回合复用（`reuseIntervals[id]` 存在）⇒ 保留探测；
 *   ② 当前树条目（含 optimistic）的 child `created_at` / block `createdAt`
 *      **严格晚于** `terminalFacts[id].endedAt`（新 run 块）⇒ 保留探测。
 *
 * 不假停：`endedAt` 不可解析 / 条目时间不可得 ⇒ fail-open 继续探测（未知不洗成终态）。
 * 新 run 另有独立证据链（live start / block createdAt → `noteRunStartEvidence`
 * 使旧 fact 失效 ⇒ `terminalFacts[id]` 消失 ⇒ 本判据自动恢复探测）；当前回合复用由 ①
 * 同一帧兜住。
 */

export interface SubtreeProbeSkipFact {
  endedAt?: string | null
}

export interface SubtreeProbeSkipEntry {
  childSessionId?: string | null
  child?: { created_at?: string | null } | null
  block?: { createdAt?: string | null } | null
}

export interface ShouldProbeSubtreeNodeInput {
  id: string
  rootSessionId: string | null | undefined
  /** hook 过滤后的**有效**终态事实（按 childSessionId 归键）。 */
  terminalFacts?: Readonly<Record<string, SubtreeProbeSkipFact | undefined>> | null
  /** 当前回合复用区间（按 sessionId 归键）。 */
  reuseIntervals?: Readonly<Record<string, unknown>> | null
  /** 当前树成员（scopedWithOptimistic；新 run 块证据来源）。 */
  entries?: ReadonlyArray<SubtreeProbeSkipEntry> | null
  /** 开关（`isSkipTerminalSubtreeProbeEnabled()`）。 */
  enabled: boolean
}

const parseMs = (value: unknown): number | null => {
  if (typeof value !== 'string' || value.trim() === '') return null
  const ms = Date.parse(value)
  return Number.isFinite(ms) ? ms : null
}

/** 该 id 当前树条目里最新的 run 起点证据（block createdAt 优先，child.created_at 兜底）。 */
const newestRunStartMs = (
  id: string,
  entries: ReadonlyArray<SubtreeProbeSkipEntry> | null | undefined
): number | null => {
  if (!entries || entries.length === 0) return null
  let best: number | null = null
  for (const entry of entries) {
    if (!entry || entry.childSessionId !== id) continue
    for (const raw of [entry.block?.createdAt, entry.child?.created_at]) {
      const ms = parseMs(raw)
      if (ms !== null && (best === null || ms > best)) best = ms
    }
  }
  return best
}

/**
 * 是否需要为该节点发起 subtree activity 探测。
 * 返回 false = 跳过（已确认终态且无新 run 证据）。
 */
export const shouldProbeSubtreeNode = (input: ShouldProbeSubtreeNodeInput): boolean => {
  const { id, rootSessionId, enabled } = input
  if (typeof id !== 'string' || id === '') return false
  // 开关 OFF ⇒ 旧行为（全量探测），逐字一致。
  if (!enabled) return true
  // 根永远保留（根的活动是入口呼吸/回合相位的唯一源）。
  if (typeof rootSessionId === 'string' && rootSessionId !== '' && id === rootSessionId) return true
  const fact = input.terminalFacts?.[id]
  if (!fact) return true
  // 新 run 证据 ①：当前回合复用 ⇒ 必须探测。
  const reuse = input.reuseIntervals?.[id]
  if (reuse !== undefined && reuse !== null) return true
  const endedMs = parseMs(fact.endedAt)
  // 终止时刻不可解析 ⇒ fail-open（不把未知洗成「已停」）。
  if (endedMs === null) return true
  // 新 run 证据 ②：新 run 块严格晚于旧终态 ⇒ 必须探测。
  const runMs = newestRunStartMs(id, input.entries)
  if (runMs !== null && runMs > endedMs) return true
  return false
}
