// compress 与三面映射断言（f9 P2）——融合稿 §2.5 三条不变式 + §2.1 三面词表逐条覆盖。
// I4：三面用同一套五态；压缩只作用于链节点；异常态绝不映射为「在位」。
import { describe, it, expect } from 'vitest'
import {
  COMPRESS_RANGE,
  FACE1_LABEL,
  FACE2_ABSENT_LABEL,
  FACE2_PENDING_LABEL,
  FACE3_LABEL,
  compress,
  face2Label
} from '../compress'
import { COLOR_FAILED, COLOR_UNKNOWN } from '../chainGeometry'
import type { FiveState } from '../types'

const ALL_STATES: FiveState[] = ['ACTIVE', 'IDLE', 'ABSENT', 'UNKNOWN', 'FAILED']

describe('§2.5 compress 三条不变式', () => {
  it('不变式 1：「在位」与「不明」「不在」三者互不相交（值域集合两两无交集）', () => {
    const sets = [COMPRESS_RANGE.present, COMPRESS_RANGE.unknown, COMPRESS_RANGE.failed].map(
      (a) => new Set(a as readonly string[])
    )
    for (let i = 0; i < sets.length; i++) {
      for (let j = i + 1; j < sets.length; j++) {
        const overlap = [...sets[i]].filter((s) => sets[j].has(s))
        expect(overlap).toEqual([])
      }
    }
    // I4 spec 断言形态：UNKNOWN/FAILED 的输出与 ACTIVE/IDLE 的输出不相交
    expect(compress('UNKNOWN')).not.toBe(compress('ACTIVE'))
    expect(compress('FAILED')).not.toBe(compress('IDLE'))
  })

  it('不变式 2：任何异常态都不得映射为「在位」外观（A3 压缩层等价表述）', () => {
    expect(compress('UNKNOWN')).not.toBe('present')
    expect(compress('FAILED')).not.toBe('present')
    // 且「在位」只可能来自 ACTIVE/IDLE
    expect(COMPRESS_RANGE.present).toEqual(['ACTIVE', 'IDLE'])
  })

  it('不变式 3：「不明」与「不在」必须可区分（压缩词不同 + 色值不同）', () => {
    expect(compress('UNKNOWN')).not.toBe(compress('FAILED'))
    expect(FACE1_LABEL[compress('UNKNOWN')]).not.toBe(FACE1_LABEL[compress('FAILED')])
    expect(COLOR_UNKNOWN).not.toBe(COLOR_FAILED)
  })
})

describe('§2.5 compress 域完备性与 ABSENT 拒绝', () => {
  it('compress 只作用于面① 节点：ACTIVE→present / IDLE→present / UNKNOWN→unknown / FAILED→failed', () => {
    expect(compress('ACTIVE')).toBe('present')
    expect(compress('IDLE')).toBe('present')
    expect(compress('UNKNOWN')).toBe('unknown')
    expect(compress('FAILED')).toBe('failed')
  })

  it('面① 不需要 ABSENT 分支：链成员永不为 ABSENT，compress(ABSENT) fail-closed 抛错', () => {
    expect(() => compress('ABSENT')).toThrow(/ABSENT/)
  })
})

describe('§2.1 三面词表（不得跨面混写）', () => {
  it('面① 压缩词 = 在位/不明/不在', () => {
    expect(FACE1_LABEL).toEqual({ present: '在位', unknown: '不明', failed: '不在' })
  })

  it('面② 演出面：同款压缩词 + ABSENT→「不适用」（人类裁决 #4）+ 非态「尚未探测」', () => {
    expect(face2Label('ACTIVE')).toBe('在位')
    expect(face2Label('IDLE')).toBe('在位')
    expect(face2Label('UNKNOWN')).toBe('不明')
    expect(face2Label('FAILED')).toBe('不在')
    expect(face2Label('ABSENT')).toBe('不适用')
    expect(face2Label('PENDING')).toBe('尚未探测')
    expect(FACE2_ABSENT_LABEL).toBe('不适用')
    expect(FACE2_PENDING_LABEL).toBe('尚未探测')
  })

  it('面③ 面板面 = 五态原名（不压缩）', () => {
    for (const s of ALL_STATES) expect(FACE3_LABEL[s]).toBe(s)
  })

  it('三面词表不混写：面③原名集合与面①压缩词集合无交集', () => {
    const face3 = new Set(Object.values(FACE3_LABEL) as string[])
    for (const w of Object.values(FACE1_LABEL)) expect(face3.has(w)).toBe(false)
  })
})
