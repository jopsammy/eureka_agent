/**
 * 五态判定纯函数（融合稿 §2.1 判定区分表的可执行形态）。
 *
 * 核心红线（I3 未知即未知）：探针失效/超时/源不可达 → UNKNOWN，
 * 绝不 fallback 到「健康」或「故障」任一方向。
 * 判定规则的语义真相源 = probes.registry.json verdictRuleSet（本模块经
 * probesRegistry.VERDICT_RULE_SET 投影消费，不在此另写一份映射）。
 */
import { VERDICT_RULE_SET } from './probesRegistry'
import type { FiveState, Observation } from './types'

/** 观测事实 → 五态判定（§2.1 关键区分表逐行对应） */
export function verdictFor(observation: Observation): FiveState {
  return VERDICT_RULE_SET[observation]
}

/**
 * 探针综合判定。
 *
 * - `enabledWhenMet === false`：仅当有 `enabledWhen` 声明源时才判 ABSENT
 *   （§2.1：「无声明源的探针不得判 ABSENT」——没有声明源的"不在"只能是 UNKNOWN）；
 * - `observation === null`：尚未探测/未埋点 → UNKNOWN（「我还不知道」≠「它本就不该存在」）；
 * - 其余按 verdictRuleSet 判定。
 */
export function classifyProbe(input: {
  readonly enabledWhenMet: boolean
  readonly hasEnabledWhenDeclaration: boolean
  readonly observation: Observation | null
}): FiveState {
  if (!input.enabledWhenMet) {
    return input.hasEnabledWhenDeclaration ? 'ABSENT' : 'UNKNOWN'
  }
  if (input.observation === null) return 'UNKNOWN'
  return verdictFor(input.observation)
}
