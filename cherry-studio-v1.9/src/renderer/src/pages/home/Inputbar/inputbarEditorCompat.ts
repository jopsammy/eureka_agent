/**
 * 输入框元素解析（textarea / capsule-editor 兼容）
 *
 * Cherry 多处历史代码用 `document.querySelector('.inputbar textarea')` 直接拿 DOM 元素
 * 来读光标、设选区、挂 input 监听。paste-capsule 开启后输入框是 contenteditable 的
 * `.capsule-editor`（不是 `<textarea>`），这些硬编码就会取到 null、功能静默失效。
 *
 * 本模块提供统一解析 + 一个**最小兼容壳**：
 * - `resolveInputbarEditor()`：先找 `.inputbar textarea`，再找 `.inputbar .capsule-editor`；
 * - `asTextareaLike(el)`：胶囊态下返回一个代理对象，暴露 selectionStart / selectionEnd / value /
 *   focus() / setSelectionRange() / addEventListener() / removeEventListener() 等与
 *   HTMLTextAreaElement 对齐的最小面，让既有工具代码不改调用形态也能工作。
 */
import type { CSSProperties, RefObject } from 'react'

import {
  getSelectionOffsets as capsuleSelectionOffsets,
  serializeNode as serializeCapsuleContent,
  setCaretByOffset as setCapsuleCaretOffset,
  setSelectionByOffsets as setCapsuleSelection
} from './capsuleSerialize'

/** 2026-12-29 review #44：旧导出名保留（共享序列化单点的再导出）。 */
export { serializeCapsuleContent }

export interface TextareaLike {
  value: string
  selectionStart: number
  selectionEnd: number
  focus: () => void
  setSelectionRange: (start: number, end: number) => void
  addEventListener: (type: string, listener: EventListenerOrEventListenerObject) => void
  removeEventListener: (type: string, listener: EventListenerOrEventListenerObject) => void
  style?: CSSProperties | CSSStyleDeclaration
  /** 真元素用；胶囊壳为 null */
  tagName?: string
  /** 真 textarea 专用（胶囊态提供同形状的轻量替身） */
  valueSetter?: (v: string) => void
}

const CAPSULE_SELECTOR = '.inputbar .capsule-editor'
const TEXTAREA_SELECTOR = '.inputbar textarea'

export function isCapsuleEditor(el: Element | null): boolean {
  return !!el && el.classList.contains('capsule-editor')
}

/** 找当前输入框元素（textarea 优先，其次胶囊编辑器）；都没有返回 null */
export function findInputbarEditor(root: ParentNode = document): HTMLElement | null {
  return (root.querySelector(TEXTAREA_SELECTOR) || root.querySelector(CAPSULE_SELECTOR)) as HTMLElement | null
}

/** 只有胶囊态需要兼容；返回 null 表示直接用原 textarea */
export function capsuleEditorIfActive(root: ParentNode = document): HTMLElement | null {
  const ta = root.querySelector(TEXTAREA_SELECTOR)
  if (ta) return null
  return root.querySelector(CAPSULE_SELECTOR) as HTMLElement | null
}

/* 2026-12-29 review #44：序列化与偏移映射改由共享单点 `capsuleSerialize.ts` 提供
 * （消除两套 serializer 分叉：quote 之前不包 <blockquote> → 偏移错 ~28 字符）。 */

/**
 * 把胶囊编辑器包装成「像一个 HTMLTextAreaElement」的最小壳。
 * 真 textarea 场景直接返回原元素。
 *
 * 说明：
 * - `value` 读取 = 序列化后的全文；`value` 写入会重建内容（尽量少用，改文本请走受控 setState）。
 * - `selectionStart/End` 读写光标（基于文本偏移）。
 * - `addEventListener('input'|'composition*')` 透传到底层元素（React 的 onInput 依旧会触发）。
 */
export function asTextareaLike(el: HTMLElement): TextareaLike | HTMLTextAreaElement {
  if (!isCapsuleEditor(el)) return el as HTMLTextAreaElement

  const getLis = () => new Map<string, Set<EventListenerOrEventListenerObject>>()
  const listeners = getLis()

  const proxy: TextareaLike = {
    get value() {
      return serializeCapsuleContent(el)
    },
    set value(v: string) {
      el.textContent = v || ''
      el.dispatchEvent(new Event('input', { bubbles: true }))
    },
    get selectionStart() {
      return capsuleSelectionOffsets(el).start
    },
    set selectionStart(n: number) {
      setCapsuleSelection(el, n, n)
    },
    get selectionEnd() {
      return capsuleSelectionOffsets(el).end
    },
    set selectionEnd(n: number) {
      setCapsuleSelection(el, n, n)
    },
    focus: () => el.focus(),
    setSelectionRange: (start: number, end?: number) => {
      // 2026-12-29 review #44：真实区间——end 存在且不同于 start 时选中 [start, end]
      if (typeof end === 'number' && end !== start) setCapsuleSelection(el, start, end)
      else setCapsuleCaretOffset(el, start ?? end ?? 0)
    },
    addEventListener: (type, listener) => {
      let set = listeners.get(type)
      if (!set) {
        set = new Set()
        listeners.set(type, set)
      }
      set.add(listener)
      el.addEventListener(type, listener)
    },
    removeEventListener: (type, listener) => {
      listeners.get(type)?.delete(listener)
      el.removeEventListener(type, listener)
    },
    style: el.style,
    tagName: el.tagName
  }
  return proxy
}

/** 常用快捷：拿统一形态的输入框（找不到返回 null） */
export function resolveInputbarEditor(root: ParentNode = document): TextareaLike | HTMLTextAreaElement | null {
  const el = findInputbarEditor(root)
  if (!el) return null
  return asTextareaLike(el)
}

/** React 的 ref 对象形状（resizableTextArea）→ 统一形态；供 InputbarCore 等持有 textareaRef 的调用方使用 */
export function resolveEditorFromRef(
  ref: RefObject<{ resizableTextArea?: { textArea?: HTMLTextAreaElement | null } } | null> | undefined,
  root: ParentNode = document
): HTMLElement | null {
  const ta = ref?.current?.resizableTextArea?.textArea as unknown as HTMLElement | null | undefined
  if (ta && !isCapsuleEditor(ta as unknown as Element)) return ta
  return findInputbarEditor(root)
}
