// F17 R6-St2c：活跃段直写决策器单测（含等价性回放护栏）。
// 护栏口径：纯文本增量序列全程直写，text 恒等于最后入参（== 全量重解析的文本字符）；
// 结构信号/围栏/非前缀 ⇒ sync 且 text 前进；任意回放序列终态一致。
import { describe, expect, it } from 'vitest'

import { FastTailController, inOpenFence, isPlainTextDelta } from '../fastTail'

describe('F17 R6-St2c fastTail 决策器', () => {
  it('P1 纯文本增量允许；结构字符/换行/围栏拒绝（保守）', () => {
    expect(isPlainTextDelta('你好，世界')).toBe(true)
    expect(isPlainTextDelta('abc 123，。、：；？…')).toBe(true)
    expect(isPlainTextDelta('a\nb')).toBe(false)
    expect(isPlainTextDelta('`code`')).toBe(false)
    expect(isPlainTextDelta('**bold')).toBe(false)
    expect(isPlainTextDelta('[link](x)')).toBe(false)
    expect(isPlainTextDelta('a|b')).toBe(false)
    expect(isPlainTextDelta('')).toBe(false)
    expect(isPlainTextDelta('<div>')).toBe(false)
  })

  it('P2 围栏检测（``` / ~~~ 奇偶）', () => {
    expect(inOpenFence('a\n```\nx')).toBe(true)
    expect(inOpenFence('a\n```\nx\n```\nb')).toBe(false)
    expect(inOpenFence('~~~\nx')).toBe(true)
    expect(inOpenFence('plain text')).toBe(false)
  })

  it('P3 纯文本序列全程直写，文本逐次前进', () => {
    const c = new FastTailController('')
    expect(c.push('你好')).toEqual({ mode: 'direct', delta: '你好' })
    expect(c.push('你好，世界')).toEqual({ mode: 'direct', delta: '，世界' })
    expect(c.push('你好，世界abc')).toEqual({ mode: 'direct', delta: 'abc' })
    expect(c.text).toBe('你好，世界abc')
    expect(c.needsResync).toBe(true)
    c.markSynced()
    expect(c.needsResync).toBe(false)
  })

  it('P4 结构信号 ⇒ sync 且文本前进（回退全量渲染）', () => {
    const c = new FastTailController('abc')
    expect(c.push('abc\n\nd')).toEqual({ mode: 'sync' })
    expect(c.text).toBe('abc\n\nd')
    expect(c.needsResync).toBe(false)
  })

  it('P5 非前缀增长（内容重置/回退）⇒ sync', () => {
    const c = new FastTailController('abc')
    expect(c.push('xyz')).toEqual({ mode: 'sync' })
    expect(c.text).toBe('xyz')
  })

  it('P6 围栏内纯文本增量 ⇒ sync（禁直写）', () => {
    const c = new FastTailController('```\nlet a')
    expect(c.push('```\nlet a = 1')).toEqual({ mode: 'sync' })
    const c2 = new FastTailController('text')
    expect(c2.push('text`')).toEqual({ mode: 'sync' }) // 开启围栏信号
  })

  it('P7 等价性回放：任选增量序列，终态 text == 最后入参；直写段与同步段交错无丢失', () => {
    const c = new FastTailController('')
    let acc = ''
    // 直写段（纯文本）
    for (const ch of ['流', '式', '输', '出', '测', '试']) {
      acc += ch
      const r = c.push(acc)
      expect(r.mode).toBe('direct')
    }
    // 结构段（换行 + 列表）
    acc += '\n\n- 项目一'
    expect(c.push(acc)).toEqual({ mode: 'sync' })
    // 再直写
    acc += '继续'
    expect(c.push(acc).mode).toBe('direct')
    // 终止同步
    acc += '\n\n结尾'
    expect(c.push(acc)).toEqual({ mode: 'sync' })
    expect(c.text).toBe(acc)
    expect(c.needsResync).toBe(false)
  })
})
