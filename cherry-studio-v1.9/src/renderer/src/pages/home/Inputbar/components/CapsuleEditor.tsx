/**
 * paste-capsule 内联胶囊编辑器（contenteditable）
 *
 * 语义对齐桌面设计稿 `paste-capsule-modes.html`：
 * - 长文本粘贴（> CAPSULE_MAX_CHARS 字 或 > CAPSULE_MAX_LINES 行）折叠为**嵌在输入文字里**的胶囊（.fold）；
 * - 全文永远保存在 `.fold-text`（发送/复制时由 serializeNode 还原全文，不读屏幕文本）；
 * - 胶囊显示「N 行 · M 字 · 前 14 字预览」；退格键在胶囊后时整块删；
 * - 点击胶囊：原位展开为可编辑块（B 方案）；展开态文字流末尾有内联按钮
 *   「收起为胶囊」+「解开胶囊」（解开 = 彻底解除折叠，把全文还原为普通文本，之后不再有胶囊态）；
 * - 阈值（字数 / 行数）由 props 传入（settings.pasteCapsuleMaxChars / pasteCapsuleMaxLines，可调）。
 * - 复制/剪切含胶囊选区 → 写入剪贴板的是还原后的全文。
 * - 引用（quote）同样以胶囊呈现：`.fold-quote` 的 `.fold-text` 存 `<blockquote>…</blockquote>` 源码，
 *   发送时原样还原。
 *
 * 尺寸/内边距与 InputbarCore 里的 `<Textarea>` 对齐（padding 6px 15px 0px / line-height 1.4 /
 * min-height 46px / max-height 500px），这样开关切换时输入框不会跳版。
 */
import type { TextAreaRef } from 'antd/lib/input/TextArea'
import type { CSSProperties } from 'react'
import React, { useCallback, useEffect, useImperativeHandle, useRef } from 'react'
import styled from 'styled-components'

import {
  caretOffset,
  getSelectionOffsets,
  QUOTE_CLOSE,
  QUOTE_OPEN,
  serializeNode,
  setCaretByOffset,
  setSelectionByOffsets
} from '../capsuleSerialize'

export { serializeNode }

/** 折叠阈值缺省值（对齐设计稿默认值：300 字 / 6 行）；实际阈值由设置项 props 传入（可调） */
export const CAPSULE_MAX_CHARS = 300
export const CAPSULE_MAX_LINES = 6

/** 与 `<Textarea>`（autoSize minRows=2 / maxRows=20 + TextareaStyle）对齐的尺寸常量 */
const EDITOR_MIN_HEIGHT = 46
// 2026-12-29 review #44：与 useTextareaResize({ maxHeight: 500 }) 统一
const EDITOR_MAX_HEIGHT = 500

const ICON_SVG =
  '<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/><path d="M8 13h8M8 17h5"/></svg>'
const QUOTE_SVG =
  '<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 11H6a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h3a1 1 0 0 1 1 1v6c0 2.5-1.5 4.5-4 5"/><path d="M19 11h-4a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h3a1 1 0 0 1 1 1v6c0 2.5-1.5 4.5-4 5"/></svg>'

export function countLines(t: string): number {
  return t.split(/\r\n|\r|\n/).length
}

/** 是否应折叠为胶囊（> maxChars 字 或 > maxLines 行；缺省 300 字 / 6 行） */
export function shouldCollapse(
  t: string,
  maxChars: number = CAPSULE_MAX_CHARS,
  maxLines: number = CAPSULE_MAX_LINES
): boolean {
  return t.length > maxChars || countLines(t) > maxLines
}

export function previewOf(t: string): string {
  const s = t.replace(/\s+/g, ' ').trim()
  return s.length > 14 ? s.slice(0, 14) + '…' : s
}

/** 引用胶囊 `.fold-text` 里的 markdown 源码（发送时原样带出） */
export function formatQuoteMarkdown(quoted: string): string {
  return QUOTE_OPEN + quoted + QUOTE_CLOSE
}

/** 从引用胶囊的 .fold-text 内容里取回被引用的原文（供统计/预览）；编辑后也能自洽 */
function quoteInner(full: string): string {
  let s = full
  if (s.startsWith('<blockquote>')) {
    s = s.slice('<blockquote>'.length)
    if (s.endsWith('</blockquote>\n')) s = s.slice(0, -'</blockquote>\n'.length)
    else if (s.endsWith('</blockquote>')) s = s.slice(0, -'</blockquote>'.length)
    s = s.replace(/^\n+/, '').replace(/\n+$/, '')
  }
  return s
}

function isZeroWidthOnly(n: Node | null): boolean {
  return !!n && n.nodeType === Node.TEXT_NODE && (n.textContent || '').replace(/\u200B/g, '') === ''
}

/** 光标之前的 DOM 节点（跳过零宽锚点 / 空文本） */
function nodeBeforeCaret(el: HTMLElement, range: Range): Node | null {
  const c = range.startContainer
  const o = range.startOffset
  let n: Node | null = null
  if (c.nodeType === Node.TEXT_NODE) {
    if (o > 0) return null
    n = c.previousSibling
  } else {
    n = c.childNodes[o - 1] || null
  }
  while (n && isZeroWidthOnly(n)) n = n.previousSibling
  if (n) return n
  let p: Node | null = c.nodeType === Node.TEXT_NODE ? c.parentNode : c
  while (p && p !== el) {
    let s = p.previousSibling
    while (s && isZeroWidthOnly(s)) s = s.previousSibling
    if (s) return s
    p = p.parentNode
  }
  return null
}

function foldTextAtStart(el: HTMLElement, range: Range): HTMLElement | null {
  const c = range.startContainer
  const o = range.startOffset
  if (c.nodeType === Node.TEXT_NODE && o > 0) return null
  if (c.nodeType === Node.ELEMENT_NODE && o > 0) return null
  let n: Node | null = c
  while (n && n !== el) {
    if (n.nodeType === Node.ELEMENT_NODE && (n as HTMLElement).classList.contains('fold-text')) {
      try {
        const probe = document.createRange()
        probe.selectNodeContents(n)
        probe.setEnd(range.startContainer, range.startOffset)
        return probe.toString() === '' ? (n.parentNode as HTMLElement) : null
      } catch {
        return null
      }
    }
    n = n.parentNode
  }
  return null
}

export interface CapsuleEditorHandle {
  /** 插入引用胶囊（`.fold-text` 存 `<blockquote>…</blockquote>` 源码，发送时原样带出） */
  insertQuote: (quoted: string) => void
  focus: () => void
}

export interface CapsuleEditorProps {
  text: string
  /** 内容变化（含光标位置，供上层做快捷面板触发检测） */
  onChange: (text: string, cursorPos: number) => void
  onKeyDown?: (e: React.KeyboardEvent<HTMLTextAreaElement>) => void
  /** 文件粘贴交给上层（PasteService）处理 */
  onPasteEvent?: (e: ClipboardEvent) => Promise<boolean> | boolean | void
  onFocus?: () => void
  onBlur?: () => void
  placeholder?: string
  disabled?: boolean
  fontSize?: number
  style?: CSSProperties
  textareaRef?: React.RefObject<TextAreaRef | null>
  className?: string
  /** 折叠阈值：字符数（默认 300，来自 settings.pasteCapsuleMaxChars） */
  maxChars?: number
  /** 折叠阈值：行数（默认 6，来自 settings.pasteCapsuleMaxLines） */
  maxLines?: number
  /** 2026-12-29 review #44：原 <Textarea> 的三个契约——挂载即聚焦 / 拼写检查 / 点输入框回调 */
  autoFocus?: boolean
  spellCheck?: boolean
  onClick?: (e: React.MouseEvent<HTMLDivElement>) => void
  /** 按钮/aria 文案（走 t()；缺省中文兜底） */
  labels?: CapsuleLabels
}

export interface CapsuleLabels {
  collapse: string
  unwrap: string
  remove: string
  expandTitle: string
  quotePrefix: string
}

const DEFAULT_LABELS: CapsuleLabels = {
  collapse: '收起为胶囊',
  unwrap: '解开胶囊',
  remove: '删除胶囊及原文',
  expandTitle: '点击在输入区展开全文',
  quotePrefix: '引用'
}

const CapsuleEditor = function CapsuleEditor({
  ref,
  text,
  onChange,
  onKeyDown,
  onPasteEvent,
  onFocus,
  onBlur,
  placeholder,
  disabled,
  fontSize,
  style,
  textareaRef,
  className,
  maxChars = CAPSULE_MAX_CHARS,
  maxLines = CAPSULE_MAX_LINES,
  autoFocus,
  spellCheck = false,
  onClick,
  labels
}: CapsuleEditorProps & { ref?: React.RefObject<CapsuleEditorHandle | null> }) {
  const lbl = labels ?? DEFAULT_LABELS
  const editorRef = useRef<HTMLDivElement | null>(null)
  const seqRef = useRef(0)
  const lastEmittedRef = useRef<string | null>(null)
  const rafRef = useRef<number | null>(null)
  /** 编辑器内最后的选区（失焦后仍可用：引用投递来自右键菜单/划词工具，触发时焦点已不在编辑器内） */
  const lastRangeRef = useRef<Range | null>(null)
  /** IME 组合输入进行中（#29：组合期不 emit，避免受控 text 回写打断候选/上屏） */
  const composingRef = useRef(false)

  useEffect(() => {
    const el = editorRef.current
    if (!el) return
    const onSelectionChange = () => {
      const sel = window.getSelection()
      if (!sel || sel.rangeCount === 0) return
      const r = sel.getRangeAt(0)
      if (el.contains(r.commonAncestorContainer) || r.commonAncestorContainer === el) {
        lastRangeRef.current = r.cloneRange()
      }
    }
    document.addEventListener('selectionchange', onSelectionChange)
    return () => document.removeEventListener('selectionchange', onSelectionChange)
  }, [])

  /* ---------- 自动高度（对齐 Textarea：min 46 / max 500；与 useTextareaResize maxHeight 500 对齐） ---------- */
  /** 2026-12-29 review #44：显式 height（拖拽 / setExpanded 的 0.7×innerHeight）存在时不做 autoGrow，
   *  否则会被 Math.min(scrollHeight, EDITOR_MAX_HEIGHT) 截断。显式高度由 useTextareaResize 写 el.style.height。 */
  const autoGrow = useCallback(() => {
    const el = editorRef.current
    if (!el) return
    try {
      if (el.dataset.explicitHeight === '1') return
      const inlineH = el.style.height
      if (inlineH && parseInt(inlineH, 10) > EDITOR_MAX_HEIGHT) return
      el.style.height = 'auto'
      const next = Math.max(EDITOR_MIN_HEIGHT, Math.min(el.scrollHeight || 0, EDITOR_MAX_HEIGHT))
      el.style.height = `${next}px`
    } catch {
      /* ignore */
    }
  }, [])

  const scheduleAutoGrow = useCallback(() => {
    if (rafRef.current != null) return
    rafRef.current = requestAnimationFrame(() => {
      rafRef.current = null
      autoGrow()
    })
  }, [autoGrow])

  useEffect(() => {
    return () => {
      if (rafRef.current != null) {
        cancelAnimationFrame(rafRef.current)
        rafRef.current = null
      }
    }
  }, [])

  /* ---------- 与受控 text 的同步：只有「外部变化」才重写 DOM ---------- */
  useEffect(() => {
    const el = editorRef.current
    if (!el) return
    if (text === lastEmittedRef.current) return
    // 2026-12-29 review #44：外部 setText（QuickPhrases / MCP / slash / 翻译 / 附件追加 / 清空）
    // 旧实现无条件重建为纯文本 → 现有胶囊被销毁（quote 变字面 <blockquote> 文本）。
    // 现策略：当前 DOM 序列化已等于 text → 不动；有 fold 且新 text 不等于旧串 → 只做「保留结构」的
    // 最小改写（把 fold 的 .fold-text 之外的内容重建？无法安全保留 → 保留胶囊并只替换纯文本段）。
    const cur = serializeNode(el)
    if (cur === text) {
      lastEmittedRef.current = text
      return
    }
    const folds = Array.from(el.querySelectorAll('.fold')) as HTMLElement[]
    if (folds.length > 0 && text !== '') {
      // 增量：把 DOM 的纯文本段（非 fold）按 text 重写为前缀/后缀，fold 原位保留
      // 简化且安全：若 text 只是追加（以 cur 开头）→ 仅追加尾巴；若以 cur 结尾 → 仅前置；
      // 否则退化为「保留 fold 文本、把其余合并到第一段文本节点」（仍不销毁胶囊）。
      const textNodes = new Map<Text, string>()
      const collect = (n: Node): void => {
        if (n.nodeType === Node.TEXT_NODE) textNodes.set(n as Text, (n.textContent || '').replace(/\u200B/g, ''))
        else if (n.nodeType === Node.ELEMENT_NODE && !(n as HTMLElement).classList.contains('fold')) {
          for (const c of Array.from(n.childNodes)) collect(c)
        }
      }
      collect(el)
      if (text.startsWith(cur)) {
        // 追加：在末尾补 text 去掉 cur 的部分
        el.appendChild(document.createTextNode(text.slice(cur.length)))
        lastEmittedRef.current = text
        scheduleAutoGrow()
        return
      }
      if (text.endsWith(cur)) {
        el.insertBefore(document.createTextNode(text.slice(0, text.length - cur.length)), el.firstChild)
        lastEmittedRef.current = text
        scheduleAutoGrow()
        return
      }
      // 其他外部替换：保留胶囊，重建纯文本为 text（胶囊外文本无法定位 → 直接整体重建兜底，但先把 fold 保留）
      const kept: HTMLElement[] = []
      for (const f of folds) {
        f.remove()
        kept.push(f)
      }
      el.textContent = ''
      if (text) el.appendChild(document.createTextNode(text))
      for (const f of kept) el.appendChild(f)
      lastEmittedRef.current = text
      scheduleAutoGrow()
      return
    }
    // 无胶囊（或清空）：重建为纯文本
    el.textContent = ''
    if (text) {
      el.appendChild(document.createTextNode(text))
    }
    lastEmittedRef.current = text
    if (text && document.activeElement === el) {
      try {
        setCaretByOffset(el, text.length)
      } catch {
        /* ignore */
      }
    }
    scheduleAutoGrow()
  }, [text, scheduleAutoGrow])

  /* ---------- 内容变动（输入 / 展开 / 收起 / 增删胶囊）→ 重新量高 ---------- */
  useEffect(() => {
    const el = editorRef.current
    if (!el) return
    const mo = new MutationObserver(() => scheduleAutoGrow())
    mo.observe(el, { childList: true, subtree: true, characterData: true })
    return () => mo.disconnect()
  }, [scheduleAutoGrow])

  /* ---------- textareaRef 兼容壳（useTextareaResize / InputbarCore 的既有读取点） ---------- */
  useEffect(() => {
    const el = editorRef.current
    if (!el || !textareaRef) return
    const shim: TextAreaRef = {
      focus: () => el.focus(),
      blur: () => el.blur(),
      resizableTextArea: {
        textArea: {
          get value() {
            return serializeNode(el)
          },
          style: el.style,
          get offsetHeight() {
            return el.offsetHeight
          },
          get scrollHeight() {
            return el.scrollHeight
          },
          // 2026-12-29 review #44：真实选区（start/end 可不同）+ setSelectionRange(start,end) 生效
          get selectionStart() {
            return getSelectionOffsets(el).start
          },
          get selectionEnd() {
            return getSelectionOffsets(el).end
          },
          setSelectionRange: (start: number, end?: number) => {
            try {
              if (typeof end === 'number' && end !== start) setSelectionByOffsets(el, start, end)
              else setCaretByOffset(el, start ?? end ?? 0)
            } catch {
              /* ignore */
            }
          },
          focus: () => el.focus()
        } as unknown as NonNullable<TextAreaRef['resizableTextArea']>['textArea']
      }
    } as unknown as TextAreaRef
    textareaRef.current = shim
    return () => {
      if (textareaRef.current === shim) textareaRef.current = null
    }
  }, [textareaRef])

  const syncEmptyState = useCallback((el: HTMLElement) => {
    // 2026-12-29 review #44：placeholder 由 serialized content 驱动（data-empty），
    // 不再依赖 `:empty`（\u200B 锚点会让根永远非 :empty → 删除最后一个胶囊后 placeholder 不显示）。
    try {
      el.dataset.empty = serializeNode(el).length === 0 ? 'true' : 'false'
    } catch {
      /* ignore */
    }
  }, [])

  const emit = useCallback(() => {
    const el = editorRef.current
    if (!el) return
    const next = serializeNode(el)
    syncEmptyState(el)
    if (next === lastEmittedRef.current) return
    lastEmittedRef.current = next
    onChange(next, caretOffset(el))
  }, [onChange, syncEmptyState])

  /* ---------- 胶囊绘制 ---------- */
  const paintFold = useCallback((fold: HTMLElement) => {
    const textEl = fold.querySelector('.fold-text')
    if (!textEl) return
    const isQuote = fold.dataset.kind === 'quote'
    const full = textEl.textContent ? serializeNode(textEl) : ''
    const inner = isQuote ? quoteInner(full) : full
    const label = isQuote
      ? `引用 · ${countLines(inner)} 行 · ${inner.length} 字`
      : `${countLines(inner)} 行 · ${inner.length} 字`
    const chipText = fold.querySelector('.fold-chip-text')
    // 胶囊只显示预览（不显示「N 行 · M 字」）；行数/字数留在 title 提示里
    if (chipText) {
      chipText.textContent = isQuote ? `${lbl.quotePrefix} · ${previewOf(inner)}` : previewOf(inner)
    }
    const chip = fold.querySelector('.fold-chip') as HTMLElement | null
    if (chip) chip.title = `${lbl.expandTitle}（${label}）`
  }, [lbl])

  const buildFold = useCallback(
    (raw: string, kind: 'text' | 'quote' = 'text'): HTMLElement => {
      const fold = document.createElement('span')
      fold.className = kind === 'quote' ? 'fold fold-quote' : 'fold'
      fold.dataset.foldId = 'f' + ++seqRef.current
      fold.dataset.state = 'collapsed'
      fold.dataset.kind = kind
      // #29 口径：不设固定块头栏；展开内容 + 操作按钮都在文字流内原位内联呈现
      fold.innerHTML =
        '<span class="fold-chip" contenteditable="false">' +
        (kind === 'quote' ? QUOTE_SVG : ICON_SVG) +
        '<span class="fold-chip-text"></span>' +
        `<button class="fold-remove" type="button" contenteditable="false" aria-label="${lbl.remove}" title="${lbl.remove}">×</button>` +
        '</span>' +
        '<span class="fold-text"></span>' +
        '<span class="fold-actions" contenteditable="false">' +
        `<button class="fold-collapse" type="button" contenteditable="false">${lbl.collapse}</button>` +
        `<button class="fold-unwrap" type="button" contenteditable="false" title="${lbl.unwrap}">${lbl.unwrap}</button>` +
        '</span>'
      const textEl = fold.querySelector('.fold-text')
      if (textEl) textEl.textContent = raw
      paintFold(fold)
      return fold
    },
    [paintFold, lbl]
  )

  const placeCaretAfter = useCallback((node: Node) => {
    const sel = window.getSelection()
    if (!sel) return
    const r = document.createRange()
    r.setStartAfter(node)
    r.collapse(true)
    sel.removeAllRanges()
    sel.addRange(r)
  }, [])

  const ensureCaretAnchor = useCallback((el: HTMLElement) => {
    const last = el.lastChild
    if (last && last.nodeType === Node.TEXT_NODE && (last.textContent || '').indexOf('\u200B') >= 0) return
    el.appendChild(document.createTextNode('\u200B'))
  }, [])

  const expandFold = useCallback(
    (fold: HTMLElement) => {
      const el = editorRef.current
      fold.dataset.state = 'expanded'
      paintFold(fold)
      scheduleAutoGrow()
      if (el) {
        el.focus()
        const textEl = fold.querySelector('.fold-text')
        if (textEl) {
          const r = document.createRange()
          r.selectNodeContents(textEl)
          r.collapse(true)
          const sel = window.getSelection()
          sel?.removeAllRanges()
          sel?.addRange(r)
        }
      }
    },
    [paintFold, scheduleAutoGrow]
  )

  const collapseFold = useCallback(
    (fold: HTMLElement) => {
      const el = editorRef.current
      fold.dataset.state = 'collapsed'
      paintFold(fold)
      scheduleAutoGrow()
      if (el) {
        el.focus()
        placeCaretAfter(fold)
      }
      emit()
    },
    [emit, paintFold, placeCaretAfter, scheduleAutoGrow]
  )

  const revealFold = useCallback(
    (fold: HTMLElement) => {
      const textEl = fold.querySelector('.fold-text')
      const parent = fold.parentNode
      if (!parent || !textEl) return
      while (textEl.firstChild) parent.insertBefore(textEl.firstChild, fold)
      fold.remove()
      emit()
      scheduleAutoGrow()
    },
    [emit, scheduleAutoGrow]
  )

  /* ---------- 在光标处插入一个胶囊（粘贴 / 引用共用） ---------- */
  /** 若光标落在某个展开态的 .fold-text 内部，先把它收起并把光标移到胶囊后（禁止胶囊嵌胶囊） */
  const exitExpandedFoldText = useCallback(
    (el: HTMLElement) => {
      const sel = window.getSelection()
      if (!sel || sel.rangeCount === 0) return
      const r = sel.getRangeAt(0)
      const node = r.startContainer
      const startEl = node.nodeType === Node.ELEMENT_NODE ? (node as HTMLElement) : node.parentElement
      const foldText = startEl ? startEl.closest('.fold-text') : null
      if (!foldText || !el.contains(foldText)) return
      const outerFold = foldText.closest('.fold') as HTMLElement | null
      if (!outerFold) return
      outerFold.dataset.state = 'collapsed'
      paintFold(outerFold)
      placeCaretAfter(outerFold)
    },
    [paintFold, placeCaretAfter]
  )

  const insertFoldAtCaret = useCallback(
    (raw: string, kind: 'text' | 'quote') => {
      const el = editorRef.current
      if (!el) return
      el.focus()
      exitExpandedFoldText(el)
      const fold = buildFold(raw, kind)
      const sel = window.getSelection()
      let range: Range | null = sel && sel.rangeCount > 0 ? sel.getRangeAt(0) : null
      if (!range || !(el.contains(range.commonAncestorContainer) || range.commonAncestorContainer === el)) {
        range = document.createRange()
        range.selectNodeContents(el)
        range.collapse(false)
      }
      // 双保险：若仍落在 .fold-text 内，改插到该胶囊之后（不嵌套）
      const rc = range.startContainer
      const rcEl = rc.nodeType === Node.ELEMENT_NODE ? (rc as HTMLElement) : rc.parentElement
      const nestedIn = rcEl ? rcEl.closest('.fold-text') : null
      if (nestedIn && el.contains(nestedIn)) {
        const outerFold = nestedIn.closest('.fold') as HTMLElement | null
        if (outerFold) {
          range = document.createRange()
          range.setStartAfter(outerFold)
          range.collapse(true)
        }
      }
      range.deleteContents()
      range.insertNode(fold)
      ensureCaretAnchor(el)
      placeCaretAfter(fold)
      emit()
      scheduleAutoGrow()
    },
    [buildFold, emit, ensureCaretAnchor, exitExpandedFoldText, placeCaretAfter, scheduleAutoGrow]
  )

  /* ---------- 粘贴：长文本折叠为胶囊 ---------- */
  const handlePaste = useCallback(
    (e: React.ClipboardEvent<HTMLDivElement>) => {
      const dt = e.clipboardData
      if (!dt) return
      if (dt.files && dt.files.length > 0) {
        // 文件/图片粘贴交给上层 PasteService
        void onPasteEvent?.(e.nativeEvent)
        return
      }
      const raw = dt.getData('text/plain')
      if (!raw) return
      if (!shouldCollapse(raw, maxChars, maxLines)) return // 短文本：走浏览器默认插入
      e.preventDefault()
      insertFoldAtCaret(raw.replace(/\r\n/g, '\n'), 'text')
    },
    [insertFoldAtCaret, maxChars, maxLines, onPasteEvent]
  )

  /* ---------- 复制 / 剪切：含胶囊时写回全文 ---------- */
  const handleClipboard = useCallback(
    (e: React.ClipboardEvent<HTMLDivElement>, cut: boolean) => {
      const el = editorRef.current
      const sel = window.getSelection()
      if (!el || !sel || sel.rangeCount === 0 || sel.isCollapsed) return
      const r = sel.getRangeAt(0)
      if (!(el.contains(r.commonAncestorContainer) || r.commonAncestorContainer === el)) return
      const frag = r.cloneContents()
      if (!frag.querySelector('.fold')) return
      e.clipboardData.setData('text/plain', serializeNode(frag))
      e.preventDefault()
      if (cut) {
        r.deleteContents()
        r.collapse(true)
        sel.removeAllRanges()
        sel.addRange(r)
        emit()
        scheduleAutoGrow()
      }
    },
    [emit, scheduleAutoGrow]
  )

  /* ---------- 点击：胶囊 / 收起 / 删除 ---------- */
  const handleClick = useCallback(
    (e: React.MouseEvent<HTMLDivElement>) => {
      const t = e.target as HTMLElement | null
      if (!t || !t.closest) return
      const el = editorRef.current
      if (!el) return
      const removeBtn = t.closest('.fold-remove') as HTMLElement | null
      if (removeBtn) {
        e.preventDefault()
        e.stopPropagation()
        const fold = removeBtn.closest('.fold') as HTMLElement | null
        if (fold) {
          fold.remove()
          const sel = window.getSelection()
          if (sel) {
            const r = document.createRange()
            r.selectNodeContents(el)
            r.collapse(false)
            sel.removeAllRanges()
            sel.addRange(r)
          }
          el.focus()
          emit()
          scheduleAutoGrow()
        }
        return
      }
      const collapseBtn = t.closest('.fold-collapse') as HTMLElement | null
      if (collapseBtn) {
        e.preventDefault()
        const fold = collapseBtn.closest('.fold') as HTMLElement | null
        if (fold) collapseFold(fold)
        return
      }
      const unwrapBtn = t.closest('.fold-unwrap') as HTMLElement | null
      if (unwrapBtn) {
        e.preventDefault()
        const fold = unwrapBtn.closest('.fold') as HTMLElement | null
        if (fold) revealFold(fold)
        return
      }
      const chip = t.closest('.fold-chip') as HTMLElement | null
      if (!chip || !el.contains(chip)) return
      const fold = chip.closest('.fold') as HTMLElement | null
      if (!fold) return
      expandFold(fold)
    },
    [collapseFold, emit, expandFold, revealFold, scheduleAutoGrow]
  )

  /* ---------- 输入（含展开块内编辑） ---------- */
  const handleInput = useCallback(
    (e: React.FormEvent<HTMLDivElement>) => {
      const el = editorRef.current
      if (!el) return
      const target = e.target as HTMLElement | null
      const textEl = target && target.closest ? target.closest('.fold-text') : null
      if (textEl) {
        const fold = textEl.closest('.fold') as HTMLElement | null
        if (fold) paintFold(fold)
      }
      // IME 组合中：只量高，不 emit（受控 text 回写会重建 DOM、打断候选/上屏）
      if (composingRef.current) {
        scheduleAutoGrow()
        return
      }
      emit()
      scheduleAutoGrow()
    },
    [emit, paintFold, scheduleAutoGrow]
  )

  /* ---------- IME 组合事件（#29：组合期不 emit；结束时统一 emit 一次） ---------- */
  const handleCompositionStart = useCallback(() => {
    composingRef.current = true
  }, [])

  const handleCompositionEnd = useCallback(() => {
    composingRef.current = false
    // 上屏完成后再同步受控 text（一次）
    emit()
    scheduleAutoGrow()
  }, [emit, scheduleAutoGrow])

  /* ---------- 键盘：退格整块删 / 收起 ---------- */
  const handleKeyDownInternal = useCallback(
    (e: React.KeyboardEvent<HTMLDivElement>) => {
      const el = editorRef.current
      if (!el) return
      // IME 组合中：编辑键全部交还 IME/浏览器（含退格删候选）；仅透传给上层（上层用 isComposing 判 Enter）
      if (composingRef.current || (e.nativeEvent as KeyboardEvent).isComposing) {
        onKeyDown?.(e as unknown as React.KeyboardEvent<HTMLTextAreaElement>)
        return
      }
      if (e.key === 'Backspace' && !e.nativeEvent.isComposing && !e.metaKey && !e.ctrlKey && !e.altKey) {
        const sel = window.getSelection()
        if (sel && sel.rangeCount > 0 && sel.isCollapsed) {
          const r = sel.getRangeAt(0)
          if (el.contains(r.startContainer) || r.startContainer === el) {
            const prev = nodeBeforeCaret(el, r)
            if (prev && prev.nodeType === Node.ELEMENT_NODE && (prev as HTMLElement).classList.contains('fold')) {
              e.preventDefault()
              const fold = prev as HTMLElement
              if (fold.dataset.state === 'expanded') collapseFold(fold)
              else {
                fold.remove()
                emit()
                scheduleAutoGrow()
              }
              return
            }
            const fold = foldTextAtStart(el, r)
            if (fold && fold.dataset.state === 'expanded') {
              e.preventDefault()
              collapseFold(fold)
              return
            }
          }
        }
      }
      onKeyDown?.(e as unknown as React.KeyboardEvent<HTMLTextAreaElement>)
    },
    [collapseFold, emit, onKeyDown, scheduleAutoGrow]
  )

  /* ---------- 对外：插入引用胶囊 ---------- */
  const insertQuote = useCallback(
    (quoted: string) => {
      const el = editorRef.current
      if (!el) return
      // 1) 目标选区：现选区（若在编辑器内）→ 否则上次记录的光标（右键菜单/划词工具触发时焦点已离开编辑器）
      let target: Range | null = null
      const selNow = window.getSelection()
      if (selNow && selNow.rangeCount > 0) {
        const r0 = selNow.getRangeAt(0)
        if (el.contains(r0.commonAncestorContainer) || r0.commonAncestorContainer === el) target = r0.cloneRange()
      }
      if (!target && lastRangeRef.current && el.contains(lastRangeRef.current.startContainer)) {
        target = lastRangeRef.current.cloneRange()
      }
      el.focus()
      // 2) 真正在光标处插入：恢复目标选区；确无目标才落末尾
      if (target) {
        const sel = window.getSelection()
        sel?.removeAllRanges()
        sel?.addRange(target)
      } else {
        const r = document.createRange()
        r.selectNodeContents(el)
        r.collapse(false)
        const sel = window.getSelection()
        sel?.removeAllRanges()
        sel?.addRange(r)
      }
      // 3) 与粘贴胶囊一致：直接在光标所在行内插入，不额外补换行
      //    .fold-text 只存被引用的原文；发送/复制时 serializeNode 包回 <blockquote>…</blockquote>
      insertFoldAtCaret(quoted.replace(/\r\n/g, '\n'), 'quote')
    },
    [insertFoldAtCaret]
  )

  useImperativeHandle(
    ref,
    () => ({
      insertQuote,
      focus: () => editorRef.current?.focus()
    }),
    [insertQuote]
  )

  useEffect(() => {
    autoGrow()
  }, [text, autoGrow])

  // 2026-12-29 review #44：挂载即聚焦（原 <Textarea autoFocus>）+ 初始 data-empty
  useEffect(() => {
    const el = editorRef.current
    if (!el) return
    syncEmptyState(el)
    if (autoFocus && !disabled) {
      try {
        el.focus()
      } catch {
        /* ignore */
      }
    }
    // 仅挂载时执行（与 antd Textarea autoFocus 语义一致）
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  // 2026-12-29 review #44：onClick 回调（原 <Textarea onClick>：搜索态清 searching / 关 QuickPanel）
  const handleRootClick = useCallback(
    (e: React.MouseEvent<HTMLDivElement>) => {
      onClick?.(e)
      handleClick(e as unknown as React.MouseEvent<HTMLDivElement>)
    },
    [onClick, handleClick]
  )

  return (
    <EditorRoot
      ref={editorRef}
      className={['capsule-editor', className].filter(Boolean).join(' ')}
      contentEditable={!disabled}
      suppressContentEditableWarning
      spellCheck={spellCheck}
      role="textbox"
      aria-multiline="true"
      aria-placeholder={placeholder}
      data-placeholder={placeholder || ''}
      data-empty="true"
      data-disabled={disabled ? 'true' : undefined}
      style={{ fontSize: fontSize ? `${fontSize}px` : undefined, ...style }}
      onInput={handleInput}
      onCompositionStart={handleCompositionStart}
      onCompositionEnd={handleCompositionEnd}
      onKeyDown={handleKeyDownInternal}
      onPaste={handlePaste}
      onCopy={(e) => handleClipboard(e, false)}
      onCut={(e) => handleClipboard(e, true)}
      onClick={handleRootClick}
      onFocus={onFocus}
      onBlur={onBlur}
      onMouseUp={scheduleAutoGrow}
    />
  )
}

const EditorRoot = styled.div`
  white-space: pre-wrap;
  word-break: break-word;
  outline: none;
  cursor: text;
  width: 100%;
  box-sizing: border-box;
  /* 与 <Textarea> + TextareaStyle（padding 6px 15px 0px / line-height 1.4 / min 46 / max 500）对齐 */
  padding: 6px 15px 0px;
  margin: 0;
  font-family: inherit;
  font-size: inherit;
  color: inherit;
  line-height: 1.4;
  min-height: ${EDITOR_MIN_HEIGHT}px;
  max-height: ${EDITOR_MAX_HEIGHT}px;
  overflow: auto;
  border-radius: 0;
  transition: none;
  border: none;

  &[data-empty='true']::before {
    content: attr(data-placeholder);
    color: var(--color-text-3, #999);
    pointer-events: none;
  }

  &::-webkit-scrollbar {
    width: 3px;
  }

  /* ---------- 胶囊（.fold） ---------- */
  .fold {
    position: relative;
  }
  .fold-chip {
    display: inline-flex;
    align-items: center;
    gap: 3px;
    max-width: 100%;
    /* 高度压在行高（正文 14px × 1.4 = 19.6px）以内，避免两行连续胶囊互相叠压 */
    height: 18px;
    line-height: 1;
    padding: 0 6px;
    margin: 0 2px;
    box-sizing: border-box;
    border-radius: 999px;
    /* Eureka 品牌色：E 墨色 #C2410C + 圆点金 #F5A623（取浅一档：淡金底 + 亮金/浅墨文字） */
    border: 1px solid rgba(245, 166, 35, 0.38);
    background: rgba(245, 166, 35, 0.14);
    color: #f0b862;
    font-size: 11px;
    vertical-align: middle;
    cursor: pointer;
    user-select: none;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    svg {
      flex: none;
      width: 10px;
      height: 10px;
    }
  }
  .fold-quote .fold-chip {
    border-color: rgba(245, 166, 35, 0.5);
    background: rgba(245, 166, 35, 0.2);
  }
  body[theme-mode='light'] & .fold-chip {
    border-color: rgba(194, 65, 12, 0.28);
    background: rgba(245, 166, 35, 0.22);
    color: #b5470f;
  }
  body[theme-mode='light'] & .fold-quote .fold-chip {
    border-color: rgba(194, 65, 12, 0.38);
    background: rgba(245, 166, 35, 0.28);
  }
  .fold-chip-text {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .fold-remove {
    appearance: none;
    flex: none;
    border: none;
    margin-left: 1px;
    background: transparent;
    color: inherit;
    width: 14px;
    height: 14px;
    border-radius: 999px;
    font: inherit;
    font-size: 12px;
    line-height: 1;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    user-select: none;
    padding: 0;
  }
  .fold-remove:hover {
    background: var(--color-border, #dfe3ea);
    color: var(--color-text-1, #1d2330);
  }

  .fold[data-state='collapsed'] .fold-text,
  .fold[data-state='collapsed'] .fold-actions {
    display: none;
  }

  /* 展开态：默认暗色主题底（与输入框 #222 底色区分开） */
  .fold[data-state='expanded'] {
    display: block;
    position: relative;
    margin: 4px 0;
    border: 1px solid rgba(245, 166, 35, 0.26);
    border-radius: 10px;
    background: rgba(245, 166, 35, 0.1);
    overflow: hidden;
  }
  .fold[data-state='expanded'].fold-quote {
    border-left: 3px solid rgba(194, 65, 12, 0.55);
  }
  body[theme-mode='light'] & .fold[data-state='expanded'] {
    border-color: rgba(194, 65, 12, 0.22);
    background: #fbf1e4;
  }
  .fold[data-state='expanded'] .fold-chip {
    display: none;
  }
  /* 口径（2026-12-29 与 owner 对齐 review #44）：
     - #29 第 6 条「按钮内联在文字流」= 折叠态胶囊 .fold-chip 内嵌在文字当中（已实现，见 .fold-chip 样式）；
     - 展开态的操作按钮是另一件事：用户要求「浮动在展开容器左上方、正文滚动时不动」
       （.fold-text 内滚动时按钮始终可点）→ 保持 absolute 浮动，不是固定块头栏。
     容器 .fold[data-state='expanded'] 是 position:relative + overflow:hidden，所以绝对定位参照它。 */
  .fold[data-state='expanded'] .fold-actions {
    display: flex;
    align-items: center;
    justify-content: flex-start;
    gap: 6px;
    position: absolute;
    top: 4px;
    left: 8px;
    z-index: 2;
    padding: 2px 4px;
    border-radius: 999px;
    background: #2c2620;
    cursor: default;
    user-select: none;
  }
  body[theme-mode='light'] & .fold[data-state='expanded'] .fold-actions {
    background: #fdf3e3;
  }
  .fold-collapse {
    appearance: none;
    flex: none;
    border: 1px solid rgba(245, 166, 35, 0.35);
    background: transparent;
    color: inherit;
    border-radius: 999px;
    padding: 1px 10px;
    font: inherit;
    font-size: 12px;
    line-height: 1.5;
    cursor: pointer;
    user-select: none;
  }
  .fold-collapse:hover {
    border-color: rgba(245, 166, 35, 0.6);
    color: #f0b862;
  }
  body[theme-mode='light'] & .fold-collapse {
    border-color: rgba(194, 65, 12, 0.3);
  }
  body[theme-mode='light'] & .fold-collapse:hover {
    border-color: rgba(194, 65, 12, 0.6);
    color: #b5470f;
  }
  .fold-unwrap {
    appearance: none;
    flex: none;
    border: 1px solid rgba(245, 166, 35, 0.35);
    background: transparent;
    color: inherit;
    border-radius: 999px;
    padding: 1px 10px;
    font: inherit;
    font-size: 12px;
    line-height: 1.5;
    cursor: pointer;
    user-select: none;
  }
  .fold-unwrap:hover {
    border-color: rgba(245, 166, 35, 0.6);
    color: #f0b862;
  }
  body[theme-mode='light'] & .fold-unwrap {
    border-color: rgba(194, 65, 12, 0.3);
  }
  body[theme-mode='light'] & .fold-unwrap:hover {
    border-color: rgba(194, 65, 12, 0.6);
    color: #b5470f;
  }
  .fold[data-state='expanded'] .fold-text {
    display: block;
    /* 顶部 32px = 浮动按钮条(约 22px) + 间隙，保证正文首行不被按钮压住 */
    padding: 32px 10px 8px;
    max-height: 300px;
    overflow-y: auto;
    font-size: 14px;
    line-height: 1.75;
    color: var(--color-text-1, inherit);
    white-space: pre-wrap;
    word-break: break-word;
    outline: none;
    cursor: text;
    min-height: 24px;
  }
  .fold[data-state='expanded'] .fold-text::-webkit-scrollbar {
    width: 3px;
  }
`

export default CapsuleEditor
