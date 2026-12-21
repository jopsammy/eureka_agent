/**
 * collector/verdict.ts——探针判定纯逻辑（f9 T4）。
 *
 * 唯一权威 = probes.registry.json verdictRuleSet（observation→verdict 六条映射，
 * 融合稿 §2.1 判定区分表的可机械校验形态）。本文件只做机械应用，不引入任何
 * 契约外的判定口径：
 * - tcp_refused / http_5xx → FAILED（确证）
 * - tcp_timeout / probe_self_failure / field_missing / not_instrumented → UNKNOWN（不敢断言）
 * - enabledWhen 求值失败（未知表达式）→ 不执行（fail-closed：宁可不探也不假装探了）
 * - 应答正常 + T_idle 判定：窗口内有真实活动 → ACTIVE；无 → IDLE（§2.1 定义）
 * - 1.1.0〔E35〕expectStatus 在场的探针：状态码判读改走 Probe.expectStatus 契约口径
 *   （∈ 期望集 → ACTIVE 分支确证存活；2xx → FAILED fail-open 复辟；其余仍走冻结六条），
 *   既有九探针无该字段 → 判读路径与 1.0.x 逐字一致（零回归）。
 */

import type { ProbeEntry } from '../shared/probesRegistry'
import { VERDICT_RULE_SET } from '../shared/probesRegistry'
import type { FiveState } from '../shared/types'
import type { EnabledContext, ProbeOutcome } from './types'

/**
 * enabledWhen 声明式表达式求值（契约值域外一律 false——fail-closed）。
 * 契约现存四式：always / mode==='dev' / implemented===true / watcher_host_enabled===true。
 */
export function isProbeEnabled(enabledWhen: string, ctx: EnabledContext): boolean {
  switch (enabledWhen) {
    case 'always':
      return true
    case "mode==='dev'":
      return ctx.mode === 'dev'
    case 'implemented===true':
      return ctx.implemented === true
    case 'watcher_host_enabled===true':
      return ctx.watcherHostEnabled === true
    default:
      return false
  }
}

/**
 * 1.1.0〔E35〕expectStatus 期望匹配断言（纯判读，供 verdictOf 与编排层 reason 注记共用）。
 * 仅当条目声明 expectStatus 且执行体带回 HTTP 状态码且 ∈ expectStatus 时为 true。
 */
export function expectStatusMatch(entry: ProbeEntry, outcome: ProbeOutcome): boolean {
  if (!entry.expectStatus || entry.expectStatus.length === 0) return false
  const st = outcome.status
  return typeof st === 'number' && entry.expectStatus.includes(st)
}

/**
 * 单探针结论判定。
 *
 * @param lastActivityAtMs 该探针目标的真实末次活动（自报/事件驱动注入；无信号 = null）。
 *                         仅在 entry.T_idle_ms 非 null 时参与 ACTIVE/IDLE 区分；
 *                         T_idle 为 null 的探针应答正常即 ACTIVE（契约未要求活动区分）。
 */
export function verdictOf(
  entry: ProbeEntry,
  outcome: ProbeOutcome,
  lastActivityAtMs: number | null,
  nowMs: number
): FiveState {
  // 1.1.0〔E35〕错误语义分支判读（expectStatus 在场时激活；既有九探针无该字段 → 零回归）：
  // - 实测 ∈ expectStatus（如无效 id → 502/504 fail-closed）→ ACTIVE（分支确证存活）；
  // - 实测 2xx（执行体 ok 路径，含 200-空形态）→ FAILED（fail-open/语义失守——D-T9B-1 复辟信号）；
  // - 其余（4xx / 超时 / 拒连 / 自败 / 无状态码）→ 落入下方冻结六条机械映射
  //   （此类探针 verdictRules 不含 http_5xx——5xx 是期望态，非失败态；未声明观测 → UNKNOWN 不猜）。
  if (entry.expectStatus && entry.expectStatus.length > 0) {
    if (expectStatusMatch(entry, outcome)) return 'ACTIVE'
    if (outcome.ok) return 'FAILED'
  }
  if (!outcome.ok) {
    // verdictRuleSet 机械映射；条目未声明该观测 → UNKNOWN（fail-closed，不猜）
    if (!entry.verdictRules.includes(outcome.observation)) return 'UNKNOWN'
    return VERDICT_RULE_SET[outcome.observation]
  }
  if (entry.T_idle_ms === null) return 'ACTIVE'
  if (lastActivityAtMs === null) return 'IDLE'
  return nowMs - lastActivityAtMs <= entry.T_idle_ms ? 'ACTIVE' : 'IDLE'
}
