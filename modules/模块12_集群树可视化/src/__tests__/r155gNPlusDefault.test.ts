/**
 * R15.5g B 红先证：N++（`__eureka_r13_nplus`）默认值翻转。
 *
 * 人类 2026-11-19 裁决：B nplus 默认 ON（按 F1 落地）。
 * 本用例先红后绿：改前缺省 = OFF（第一条必红）；显式 false/true 必须保真（回滚面）。
 */
import { afterEach, describe, expect, it } from 'vitest'

import { isR13NPlusEnabled as labelFlag } from '../view/LabelLayer'
import { isR13NPlusEnabled as canvasFlag } from '../view/ClusterTreeCanvas'

const g = globalThis as unknown as Record<string, unknown>

afterEach(() => {
  delete g.__eureka_r13_nplus
})

describe('R15.5g B · nplus 默认 ON', () => {
  it('缺省（无 global flag）⇒ 两个读面均为 ON', () => {
    delete g.__eureka_r13_nplus
    expect(canvasFlag()).toBe(true)
    expect(labelFlag()).toBe(true)
  })

  it('显式 false ⇒ 仍可回滚到旧行为（OFF）', () => {
    g.__eureka_r13_nplus = false
    expect(canvasFlag()).toBe(false)
    expect(labelFlag()).toBe(false)
  })

  it('显式 true ⇒ ON（与缺省一致）', () => {
    g.__eureka_r13_nplus = true
    expect(canvasFlag()).toBe(true)
    expect(labelFlag()).toBe(true)
  })

  it('RED 反事实：缺省判据可红（若默认仍为 OFF，则第一条断言必抛）', () => {
    delete g.__eureka_r13_nplus
    expect(() => expect(canvasFlag()).toBe(false)).toThrow()
  })
})
