/**
 * P5 renderer 收口叶 G：per-commit（latest）marks —— 覆盖写语义（红先证）。
 *
 * 背景：r12/f02 marks 为 first-write-wins；同一样本第二次（facts）提交的各段不可见。
 * 本用例钉住：
 * - `r12Mark`（first-write）同 stage+id 第二次不覆盖；
 * - `r12MarkLatest` / `r12MarkLatestId` 同 stage+id 覆盖为最新；
 * - instrument OFF ⇒ 不创建 `__f02m`。
 */
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { r12Mark, r12MarkLatest, r12MarkLatestId } from '../domain/r12Marks'

type G = {
  __eureka_f02_instrument?: unknown
  __f02TermId?: unknown
  __f02m?: Record<string, Record<string, number>>
}

const g = globalThis as unknown as G

beforeEach(() => {
  delete g.__f02m
  delete g.__eureka_f02_instrument
  delete g.__f02TermId
})

afterEach(() => {
  delete g.__f02m
  delete g.__eureka_f02_instrument
  delete g.__f02TermId
})

describe('per-commit latest marks', () => {
  it('r12Mark first-write vs r12MarkLatest 覆盖写', () => {
    g.__eureka_f02_instrument = true
    g.__f02TermId = 'child_a'

    r12Mark('iso_layout')
    const first = g.__f02m?.iso_layout?.child_a
    expect(typeof first).toBe('number')

    r12Mark('iso_layout')
    expect(g.__f02m?.iso_layout?.child_a).toBe(first)

    r12MarkLatest('iso_layout')
    const latest1 = g.__f02m?.iso_layout?.child_a
    expect(latest1 as number).toBeGreaterThanOrEqual(first as number)

    // 覆盖：即使同毫秒也必须重新赋值（对象引用/值可独立复核）
    g.__f02m!.iso_layout!.child_a = 1
    r12MarkLatest('iso_layout')
    expect(g.__f02m?.iso_layout?.child_a as number).toBeGreaterThan(1)
  })

  it('r12MarkLatestId 按显式 id 覆盖（不影响其它 id / stage）', () => {
    g.__eureka_f02_instrument = true
    g.__f02TermId = 'term_a'

    r12MarkLatestId('node_label_render', 'child_b')
    g.__f02m!.node_label_render!.child_b = 1
    r12MarkLatestId('node_label_render', 'child_b')
    expect(g.__f02m?.node_label_render?.child_b as number).toBeGreaterThan(1)
    expect(g.__f02m?.node_label_render?.term_a).toBeUndefined()
  })

  it('instrument OFF ⇒ 不写 __f02m（默认零行为）', () => {
    g.__eureka_f02_instrument = false
    g.__f02TermId = 'child_a'
    r12Mark('iso_layout')
    r12MarkLatest('iso_layout')
    r12MarkLatestId('node_label_render', 'child_a')
    expect(g.__f02m).toBeUndefined()
  })
})
