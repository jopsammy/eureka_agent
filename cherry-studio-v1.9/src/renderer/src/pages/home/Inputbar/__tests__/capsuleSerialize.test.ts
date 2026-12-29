/**
 * 2026-12-29 review #44 单测：capsuleSerialize（block/BR 归一 + 偏移映射 + 选区）+ inputbarEditorCompat
 * 的 range 语义（Tab ${} / MCP / QuickPhrases 用 selectionStart/End + setSelectionRange(start,end)）。
 */
import { describe, expect, it } from 'vitest'

import { asTextareaLike, serializeCapsuleContent } from '../inputbarEditorCompat'
import {
  caretOffset,
  getSelectionOffsets,
  serializeNode,
  setCaretByOffset,
  setSelectionByOffsets
} from '../capsuleSerialize'

function mkEditor(html: string): HTMLDivElement {
  const el = document.createElement('div')
  el.className = 'inputbar'
  const ed = document.createElement('div')
  ed.className = 'capsule-editor'
  ed.contentEditable = 'true'
  ed.innerHTML = html
  el.appendChild(ed)
  document.body.appendChild(el)
  return ed
}

describe('#44 capsuleSerialize · block/BR 归一', () => {
  it('`<div>a</div><div><br></div>` 不再变成 `a\\n\\n`（空块 = 空行，块间一个换行）', () => {
    const ed = mkEditor('<div>a</div><div><br></div>')
    expect(serializeNode(ed)).toBe('a\n')
  })

  it('两个普通块 → 一个换行分隔（无前导/多余换行）', () => {
    const ed = mkEditor('<div>第一行</div><div>第二行</div>')
    expect(serializeNode(ed)).toBe('第一行\n第二行')
  })

  it('行内 BR（同一文本节点内）→ 一个换行', () => {
    const ed = mkEditor('a<br>b')
    expect(serializeNode(ed)).toBe('a\nb')
  })

  it('与 inputbarEditorCompat.serializeCapsuleContent 共用同一份实现（quote 包回 blockquote）', () => {
    const ed = mkEditor(
      '<span class="fold fold-quote" data-state="collapsed"><span class="fold-chip"></span><span class="fold-text">被引用的原文</span></span>'
    )
    const s = serializeNode(ed)
    expect(s).toBe('<blockquote>\n\n被引用的原文\n</blockquote>\n')
    expect(serializeCapsuleContent(ed)).toBe(s)
  })
})

describe('#44 capsuleSerialize · 偏移映射（block/BR 换行也计数）', () => {
  it('setCaretByOffset 定位到多行中的第 2 行（与序列化一致）', () => {
    const ed = mkEditor('<div>abc</div><div>def</div>')
    setCaretByOffset(ed, 5) // a b c \n d|ef
    expect(caretOffset(ed)).toBe(5)
  })

  it('quote 胶囊之后的偏移与序列化一致（不再偏 28+ 字符）', () => {
    const ed = mkEditor(
      '前文<span class="fold fold-quote" data-state="collapsed"><span class="fold-chip"></span><span class="fold-text">引</span></span>后文'
    )
    const total = serializeNode(ed).length
    setCaretByOffset(ed, total)
    expect(caretOffset(ed)).toBe(total)
  })

  it('setSelectionByOffsets(start,end) 保留选区范围（start != end）', () => {
    const ed = mkEditor('hello world')
    setSelectionByOffsets(ed, 6, 11)
    const sel = getSelectionOffsets(ed)
    expect(sel.start).toBe(6)
    expect(sel.end).toBe(11)
  })
})

describe('#44 inputbarEditorCompat · range 语义（Tab ${} / MCP / QuickPhrases）', () => {
  it('shim 的 selectionStart/End 返回真实区间；setSelectionRange(start,end) 选中范围', () => {
    const ed = mkEditor('hello world')
    const shim = asTextareaLike(ed) as unknown as {
      selectionStart: number
      selectionEnd: number
      setSelectionRange: (s: number, e: number) => void
      value: string
    }
    shim.setSelectionRange(6, 11)
    expect(shim.selectionStart).toBe(6)
    expect(shim.selectionEnd).toBe(11)
    // Tab ${} 的 selectionEnd - selectionStart 语义
    expect(shim.selectionEnd - shim.selectionStart).toBe(5)
    expect(shim.value).toBe('hello world')
  })

  it('MCP/QuickPhrases：设选区后 start/end 可直接读回（选中插入文本）', () => {
    const ed = mkEditor('前缀 插入文本 后缀')
    const shim = asTextareaLike(ed) as unknown as {
      selectionStart: number
      selectionEnd: number
      setSelectionRange: (s: number, e: number) => void
    }
    shim.setSelectionRange(3, 7)
    expect(shim.selectionStart).toBe(3)
    expect(shim.selectionEnd).toBe(7)
  })
})
