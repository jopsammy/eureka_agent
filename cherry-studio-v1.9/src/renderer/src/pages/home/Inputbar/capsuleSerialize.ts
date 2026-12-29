/**
 * capsuleSerialize.ts —— paste-capsule 的序列化 + 光标/选区映射单点（2026-12-29 review #44）
 *
 * 原先 `CapsuleEditor.tsx` 与 `inputbarEditorCompat.ts` 各有一份 serialize（已分叉：quote 不包
 * `<blockquote>`），且 `setCaretByOffset` 只累计文本节点、不算 block/BR 换行。本模块把
 * 「序列化」与「偏移 ↔ DOM 位置」收成同一份 piece 列表，两处共用：
 * - `serializeNode(node)`：DOM → 纯文本（`.fold` 取 `.fold-text` 全文；quote 包回 blockquote 源码）。
 * - `caretOffset(el)` / `getSelectionOffsets(el)`。
 * - `setCaretByOffset(el, pos)` / `setSelectionByOffsets(el, start, end)`（供 Tab ${} / MCP / QuickPhrases 选区）。
 * - block/BR 归一口径（review：`<div>a</div><div><br></div>` 不再变 `a\n\n`）：
 *   块与块之间一个换行；只含 `<br>` 的块表示空行。
 */

export const QUOTE_OPEN = '<blockquote>\n\n'
export const QUOTE_CLOSE = '\n</blockquote>\n'

const BLOCK_TAGS = new Set(['DIV', 'P', 'LI', 'BLOCKQUOTE', 'PRE', 'H1', 'H2', 'H3', 'H4', 'H5', 'H6'])

function cleanText(s: string): string {
  return s.replace(/\u200B/g, '').replace(/\u00A0/g, ' ')
}

export type PieceKind = 'text' | 'fold' | 'nl'
export interface Piece {
  kind: PieceKind
  node: Node
  text: string
}

function isEmptyBrBlock(el: HTMLElement): boolean {
  return (
    el.childNodes.length === 1 &&
    el.firstChild !== null &&
    el.firstChild.nodeType === Node.ELEMENT_NODE &&
    (el.firstChild as Element).tagName === 'BR'
  )
}

/** DOM → piece 列表（序列化与偏移映射共用这一份走法）。 */
export function serializePieces(root: Node): Piece[] {
  const out: Piece[] = []
  const walk = (node: Node): void => {
    const kids = node.childNodes
    for (let i = 0; i < kids.length; i += 1) {
      const n = kids[i]
      if (n.nodeType === Node.TEXT_NODE) {
        out.push({ kind: 'text', node: n, text: cleanText(n.textContent || '') })
        continue
      }
      if (n.nodeType !== Node.ELEMENT_NODE) continue
      const el = n as HTMLElement
      if (el.classList.contains('fold')) {
        const textEl = el.querySelector('.fold-text')
        const inner = textEl ? serializeNode(textEl) : ''
        const text = el.classList.contains('fold-quote') ? QUOTE_OPEN + inner + QUOTE_CLOSE : inner
        out.push({ kind: 'fold', node: el, text })
        continue
      }
      if (el.tagName === 'BR') {
        out.push({ kind: 'nl', node: el, text: '\n' })
        continue
      }
      if (BLOCK_TAGS.has(el.tagName)) {
        const prev = out.length > 0 ? out[out.length - 1].text : ''
        if (out.length > 0 && !prev.endsWith('\n')) {
          out.push({ kind: 'nl', node: el, text: '\n' })
        }
        // 只含一个 <br> 的块 = 空行（若继续走内部 BR 会产生 a\n\n）
        if (!isEmptyBrBlock(el)) walk(el)
        continue
      }
      walk(el)
    }
  }
  walk(root)
  return out
}

/** 文档序列化：把 DOM（含 .fold 藏起来的全文）还原为纯文本。 */
export function serializeNode(node: Node): string {
  let out = ''
  for (const p of serializePieces(node)) out += p.text
  return out
}

function visibleLen(raw: string): number {
  return raw.replace(/\u200B/g, '').length
}

/** 把 DOM 点 (container, offset) 映射为序列化串里的偏移。 */
export function offsetOfPoint(root: HTMLElement, container: Node, offset: number): number {
  const pieces = serializePieces(root)
  let acc = 0
  const probe = document.createRange()
  try {
    probe.setStart(container, offset)
    probe.collapse(true)
  } catch {
    return serializeNode(root).length
  }
  for (const p of pieces) {
    if (p.kind === 'text' && p.node === container) {
      return acc + visibleLen((container.textContent || '').slice(0, offset))
    }
    let cmp = 1
    try {
      cmp = probe.comparePoint(p.node, 0)
    } catch {
      cmp = 1
    }
    if (cmp >= 0) break
    acc += p.text.length
  }
  return acc
}

/** 当前光标（折叠选区取 end）在序列化串里的偏移；选区不在 el 内 → 串长（末尾）。 */
export function caretOffset(el: HTMLElement): number {
  return getSelectionOffsets(el).end
}

/** 当前选区在序列化串里的 [start, end]（不在 el 内 → [len, len]）。 */
export function getSelectionOffsets(el: HTMLElement): { start: number; end: number } {
  const sel = window.getSelection()
  const len = serializeNode(el).length
  if (!sel || sel.rangeCount === 0) return { start: len, end: len }
  const r = sel.getRangeAt(0)
  const inside = (n: Node): boolean => el.contains(n) || n === el
  if (!inside(r.startContainer) && !inside(r.endContainer)) return { start: len, end: len }
  const start = inside(r.startContainer) ? offsetOfPoint(el, r.startContainer, r.startOffset) : 0
  const end = inside(r.endContainer) ? offsetOfPoint(el, r.endContainer, r.endOffset) : len
  return { start: Math.min(start, end), end: Math.max(start, end) }
}

/** 序列化串偏移 → 单点 Range。 */
function pointRangeAt(el: HTMLElement, pos: number): Range {
  const range = document.createRange()
  const pieces = serializePieces(el)
  const total = pieces.reduce((n, p) => n + p.text.length, 0)
  const target = Math.max(0, Math.min(pos, total))
  let acc = 0
  for (let i = 0; i < pieces.length; i += 1) {
    const p = pieces[i]
    const len = p.text.length
    if (p.kind === 'text') {
      if (target <= acc + len) {
        const raw = (p.node as Text).textContent || ''
        let remaining = Math.max(0, target - acc)
        let idx = 0
        while (idx < raw.length && remaining > 0) {
          if (raw.charAt(idx) !== '\u200B') remaining -= 1
          idx += 1
        }
        range.setStart(p.node, idx)
        range.collapse(true)
        return range
      }
    } else if (p.kind === 'fold') {
      if (target <= acc + len) {
        if (target <= acc) range.setStartBefore(p.node)
        else range.setStartAfter(p.node)
        range.collapse(true)
        return range
      }
    } else if (target <= acc + len) {
      // nl：偏移落在换行上 → 放到换行点之前
      range.setStartBefore(p.node)
      range.collapse(true)
      return range
    }
    acc += len
  }
  range.selectNodeContents(el)
  range.collapse(false)
  return range
}

/** 把光标放到序列化串偏移 pos 处。 */
export function setCaretByOffset(el: HTMLElement, pos: number): void {
  setSelectionByOffsets(el, pos, pos)
}

/** 选中序列化串 [start, end]（Tab ${} / MCP / QuickPhrases 选区）。 */
export function setSelectionByOffsets(el: HTMLElement, start: number, end: number): void {
  const a = Math.max(0, Math.min(start, end))
  const b = Math.max(start, end)
  const r1 = pointRangeAt(el, a)
  const r2 = pointRangeAt(el, b)
  const range = document.createRange()
  try {
    range.setStart(r1.startContainer, r1.startOffset)
    range.setEnd(r2.startContainer, r2.startOffset)
  } catch {
    range.selectNodeContents(el)
    range.collapse(false)
  }
  const sel = window.getSelection()
  if (sel) {
    sel.removeAllRanges()
    sel.addRange(range)
  }
}
