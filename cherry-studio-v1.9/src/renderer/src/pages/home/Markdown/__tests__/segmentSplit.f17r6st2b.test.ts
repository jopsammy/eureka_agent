// F17 R6-St2b：splitMarkdownSafe 语义护栏单测。
// 1) 重接不变量：pieces.join('\n') === 原文（切分不丢字）。
// 2) 安全边界：围栏内/列表延续/引用定义/脚注 → 不切或不在险处切。
// 3) HTML 等价性对照：react-markdown（gfm）整段渲染 vs 分段拼接渲染 —— 语料样本必须相等。
import React from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { describe, expect, it } from 'vitest'

import { splitMarkdownSafe } from '../segmentSplit'

const rejoin = (c: string): string => {
  const r = splitMarkdownSafe(c)
  return [...r.segments, r.tail].join('\n')
}

const renderStatic = (c: string): string =>
  renderToStaticMarkup(React.createElement(ReactMarkdown, { remarkPlugins: [remarkGfm] }, c))

describe('F17 R6-St2b splitMarkdownSafe', () => {
  it('S1 段落流式：在段落边界切出稳定段，尾段保持活跃，重接不变量成立', () => {
    const c = 'para1\n\npara2\n\npara3-part'
    const r = splitMarkdownSafe(c)
    expect(r.segments.length).toBe(2)
    expect(r.tail).toContain('para3-part')
    expect(rejoin(c)).toBe(c)
  })

  it('S2 代码围栏含空行：不在围栏内切；围栏完整落入某段', () => {
    const c = 'a\n\n```\nx\n\ny\n```\n\nz'
    const r = splitMarkdownSafe(c)
    expect(rejoin(c)).toBe(c)
    const fenceSeg = r.segments.find((s) => s.includes('```'))
    expect(fenceSeg).toBeTruthy()
    expect(fenceSeg).toContain('y') // 围栏整体未被拆
  })

  it('S3 列表延续（空行两侧同为列表项）：不在项间断；仅在列表/段落界切', () => {
    const c = '- a\n\n- b\n\npara'
    const r = splitMarkdownSafe(c)
    expect(r.segments.length).toBe(1) // 列表整体成段（项间不切）
    expect(r.segments[0]).toContain('- a')
    expect(r.segments[0]).toContain('- b') // 两项同段（loose-list 不被拆分）
    expect(r.tail).toBe('\npara')
    expect(rejoin(c)).toBe(c)
  })

  it('S4 引用式链接定义/脚注：整体回退不切', () => {
    const c1 = 'para\n\n[ref]: http://x\n\nuse [ref]'
    expect(splitMarkdownSafe(c1).segments.length).toBe(0)
    const c2 = 'a[^1]\n\nb'
    expect(splitMarkdownSafe(c2).segments.length).toBe(0)
  })

  it('S5 数学围栏 $$ 内不切', () => {
    const c = 'a\n\n$$\nx=1\n\ny=2\n$$\n\nb'
    const r = splitMarkdownSafe(c)
    expect(rejoin(c)).toBe(c)
    const mathSeg = r.segments.find((s) => s.includes('$$'))
    expect(mathSeg).toBeTruthy()
    expect(mathSeg).toContain('y=2')
  })

  it('S6 HTML 等价性对照（gfm 基准）：整段渲染 === 分段拼接渲染（块间空白归一）', () => {
    const norm = (h: string): string => h.replace(/>\n+</g, '><') // 块间空白文本节点（视觉惰性）归一
    const samples = [
      'para1\n\npara2\n\npara3',
      '# H\n\ntext body\n\n```js\nconst a = 1\n```\n\nmore text',
      'a **bold** para\n\n- item1\n\n> quote\n\nlast'
    ]
    for (const c of samples) {
      const r = splitMarkdownSafe(c)
      const single = norm(renderStatic(c))
      const pieces = norm([...r.segments, r.tail].map(renderStatic).join(''))
      expect(pieces).toBe(single)
    }
  })
})
