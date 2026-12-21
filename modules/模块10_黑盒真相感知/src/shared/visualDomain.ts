/**
 * 观测域视觉边界（融合稿 §3.4 + 治理渲染视觉区隔文档附录「第三视觉域（观测域）登记」，
 * 2026-09-18 P0 登记）。
 *
 * 黑盒是**观测域**（呈现系统自身存活与活动真相），不是治理域、不是工作区：
 * - 观测域元素一律携带 `data-blackbox="chain|bringup|panel"`；
 * - 不得携带 `gov-block` class 或 `data-gov-block` 属性；
 * - 不得使用治理域色（琥珀金 #d4a017 及 GOV_VISUAL 色族）。
 * 观测域独立色域常量见 chainGeometry.ts（底 #0A0A0A / 米白 #C8C2A5 /
 * 强调 #E8E4D0 / 全局唯一告警赤 #B0362F）。
 */

/** 观测域语义标记属性名 */
export const BLACKBOX_ATTR = 'data-blackbox' as const

/** 观测域三个合法标记值（链 / 启动演出 / 面板） */
export const BLACKBOX_DOMAINS = ['chain', 'bringup', 'panel'] as const
export type BlackboxDomain = (typeof BLACKBOX_DOMAINS)[number]

/** 治理域标记（观测域禁用；混入会污染既有治理断言面） */
export const GOV_BLOCK_CLASS = 'gov-block' as const
export const GOV_BLOCK_ATTR = 'data-gov-block' as const
/** 治理域琥珀金（观测域禁用色） */
export const GOV_AMBER = '#d4a017' as const

/** 观测域违规嗅探（纯函数）：给了 gov 标记或琥珀金即违规；ui 批次组件落盘时须过此断言 */
export function visualDomainViolation(input: {
  readonly classes?: readonly string[]
  readonly attrs?: Readonly<Record<string, string>>
  readonly colors?: readonly string[]
}): string[] {
  const violations: string[] = []
  if ((input.classes ?? []).includes(GOV_BLOCK_CLASS)) violations.push('gov-block class 出现在观测域元素')
  if (input.attrs && GOV_BLOCK_ATTR in input.attrs) violations.push('data-gov-block 出现在观测域元素')
  if (input.attrs && BLACKBOX_ATTR in input.attrs) {
    const v = input.attrs[BLACKBOX_ATTR]
    if (!(BLACKBOX_DOMAINS as readonly string[]).includes(v)) {
      violations.push(`data-blackbox 值越界: ${v}（合法值 = chain|bringup|panel）`)
    }
  }
  for (const c of input.colors ?? []) {
    if (c.toLowerCase() === GOV_AMBER) violations.push('观测域使用治理琥珀金 #d4a017')
  }
  return violations
}
