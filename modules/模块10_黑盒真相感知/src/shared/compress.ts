/**
 * 三面呈现映射与 compress（融合稿 §2.1 三面呈现表 + §2.5 compress 不变式）。
 *
 * 铁律（I4 三面词表一致）：
 * - 面①（生命链节点，5 格）用压缩词「在位/不明/不在」，经 compress 映射；
 * - 面②（启动演出面，6 项）用同款压缩词 + ABSENT→「不适用」+ 非态「尚未探测」；
 * - 面③（黑盒面板）用五态原名；
 * - 三面不得跨面混写。
 *
 * compress 三条不变式（§2.5，compress.test.ts 逐条机械化断言）：
 * 1. 「在位」与「不明」「不在」三者互不相交；
 * 2. 任何异常态不得映射为「在位」外观（A3 在压缩层的等价表述）；
 * 3. 「不明」与「不在」必须可区分（暗格 vs 赤色）。
 *
 * 面① 不需要 ABSENT 分支：链成员资格在编译期确定，永不为 ABSENT；
 * 故 compress(ABSENT) 是契约外调用——抛错而非静默映射（fail-closed，不得 fail-open）。
 */
import { PRESENTATION } from './probesRegistry'
import type { ChainNodeVisual, FiveState } from './types'

/** compress 值域（投影自 registry.presentation.compressRange；值域断言的权威数据） */
export const COMPRESS_RANGE = PRESENTATION.compressRange

/** 五态 → 面① 压缩态。ABSENT 不在值域内（链成员永不为 ABSENT），抛错拒绝静默。 */
export function compress(state: FiveState): ChainNodeVisual {
  if ((COMPRESS_RANGE.present as readonly FiveState[]).includes(state)) return 'present'
  if ((COMPRESS_RANGE.unknown as readonly FiveState[]).includes(state)) return 'unknown'
  if ((COMPRESS_RANGE.failed as readonly FiveState[]).includes(state)) return 'failed'
  throw new Error(`compress: ABSENT 不在面①值域（链成员永不为 ABSENT，融合稿 §2.5）: ${state}`)
}

/** 面① 压缩词标签（小格放不下全称，词表与面②③不混写） */
export const FACE1_LABEL: Readonly<Record<ChainNodeVisual, string>> = {
  present: '在位',
  unknown: '不明',
  failed: '不在'
} as const

/** 面② 演出面词表：压缩词 + ABSENT→「不适用」（2026-09-18 人类裁决 #4）+ 非态「尚未探测」 */
export const FACE2_ABSENT_LABEL = '不适用' as const
/** 「尚未探测」是面②独有的非态显示项：不进入五态、不参与判定（§2.1） */
export const FACE2_PENDING_LABEL = '尚未探测' as const

/** 面③ 面板词表 = 五态原名（§2.1：面③ 用完整五态，不压缩） */
export const FACE3_LABEL: Readonly<Record<FiveState, FiveState>> = {
  ACTIVE: 'ACTIVE',
  IDLE: 'IDLE',
  ABSENT: 'ABSENT',
  UNKNOWN: 'UNKNOWN',
  FAILED: 'FAILED'
} as const

/** 面② 呈现标签：五态经压缩词；PENDING 为面②独有非态（探针未返回结果的初始呈现） */
export function face2Label(state: FiveState | 'PENDING'): string {
  if (state === 'PENDING') return FACE2_PENDING_LABEL
  if (state === 'ABSENT') return FACE2_ABSENT_LABEL
  return FACE1_LABEL[compress(state)]
}
