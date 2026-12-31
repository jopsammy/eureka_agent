import { describe, expect, it } from 'vitest'

import {
  CAPSULE_MAX_CHARS,
  CAPSULE_MAX_LINES,
  countLines,
  formatQuoteMarkdown,
  previewOf,
  serializeNode,
  shouldCollapse
} from '../CapsuleEditor'

describe('CapsuleEditor 纯逻辑（paste-capsule）', () => {
  it('阈值常量对齐设计稿（300 字 / 6 行）', () => {
    expect(CAPSULE_MAX_CHARS).toBe(300)
    expect(CAPSULE_MAX_LINES).toBe(6)
  })

  it('shouldCollapse：> 300 字 或 > 6 行（默认阈值）', () => {
    expect(shouldCollapse('a'.repeat(300))).toBe(false)
    expect(shouldCollapse('a'.repeat(301))).toBe(true)
    expect(shouldCollapse('1\n2\n3\n4\n5\n6')).toBe(false)
    expect(shouldCollapse('1\n2\n3\n4\n5\n6\n7')).toBe(true)
  })

  it('shouldCollapse：阈值可调（#29：设置项传入 maxChars / maxLines）', () => {
    expect(shouldCollapse('a'.repeat(50), 50, 6)).toBe(false)
    expect(shouldCollapse('a'.repeat(51), 50, 6)).toBe(true)
    expect(shouldCollapse('1\n2\n3', 300, 3)).toBe(false)
    expect(shouldCollapse('1\n2\n3\n4', 300, 3)).toBe(true)
  })

  it('countLines 识别 \\r\\n / \\r / \\n', () => {
    expect(countLines('a')).toBe(1)
    expect(countLines('a\nb')).toBe(2)
    expect(countLines('a\r\nb\rc')).toBe(3)
  })

  it('previewOf 压缩空白并截断到 14 字', () => {
    expect(previewOf('短')).toBe('短')
    expect(previewOf('一二三四五六七八九十一二三四五六七')).toBe('一二三四五六七八九十一二三四…')
  })

  it('serializeNode：折叠态仍还原 .fold-text 全文（不读屏上摘要）', () => {
    const root = document.createElement('div')
    const fold = document.createElement('span')
    fold.className = 'fold'
    fold.dataset.state = 'collapsed'
    fold.innerHTML =
      '<span class="fold-chip" contenteditable="false"><span class="fold-chip-text">2 行 · 9 字 · 摘要</span></span>' +
      '<span class="fold-actions" contenteditable="false"></span>' +
      '<span class="fold-text">长文本正文\n第二行</span>'
    root.appendChild(document.createTextNode('前缀'))
    root.appendChild(fold)
    root.appendChild(document.createTextNode('后缀'))
    expect(serializeNode(root)).toBe('前缀长文本正文\n第二行后缀')
  })

  it('serializeNode：过滤零宽锚点 \\u200B 与 nbsp', () => {
    const root = document.createElement('div')
    root.appendChild(document.createTextNode('\u200Bhello\u00A0world\u200B'))
    expect(serializeNode(root)).toBe('hello world')
  })

  it('引用胶囊：.fold-text 只存被引用原文，序列化时包回 <blockquote> 源码', () => {
    const md = formatQuoteMarkdown('被引用的原文')
    expect(md).toBe('<blockquote>\n\n被引用的原文\n</blockquote>\n')
    const root = document.createElement('div')
    const fold = document.createElement('span')
    fold.className = 'fold fold-quote'
    fold.dataset.state = 'collapsed'
    fold.innerHTML =
      '<span class="fold-chip" contenteditable="false"><span class="fold-chip-text">引用 · 1 行 · 6 字</span></span>' +
      '<span class="fold-actions" contenteditable="false"></span>' +
      '<span class="fold-text"></span>'
    fold.querySelector('.fold-text')!.textContent = '被引用的原文'
    root.appendChild(document.createTextNode('前文'))
    root.appendChild(fold)
    root.appendChild(document.createTextNode('后文'))
    expect(serializeNode(root)).toBe('前文<blockquote>\n\n被引用的原文\n</blockquote>\n后文')
  })
})
