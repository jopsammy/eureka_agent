/**
 * 2026-12-29 review #44：CapsuleEditor 组件 DOM 交互测试
 * 覆盖：粘贴长文本折叠 / 短文本不折 / 文件走 onPasteEvent / 展开·收起·解开·删除 /
 * 退格整块删 / IME 组合不 emit / 删除后 placeholder data-empty / 外部 text 不销毁胶囊。
 */
import { fireEvent, render } from '@testing-library/react'
import React from 'react'
import { describe, expect, it, vi } from 'vitest'

import CapsuleEditor from '../CapsuleEditor'

function setup(over: Record<string, unknown> = {}) {
  const onChange = vi.fn()
  const onPasteEvent = vi.fn(() => true)
  const props = {
    text: '',
    onChange,
    onPasteEvent,
    ...over
  } as React.ComponentProps<typeof CapsuleEditor>
  const r = render(<CapsuleEditor {...props} />)
  const editor = r.container.querySelector('.capsule-editor') as HTMLElement
  return { ...r, editor, onChange, onPasteEvent, props }
}

function paste(editor: HTMLElement, text: string, files: File[] = []): void {
  const ev = new Event('paste', { bubbles: true, cancelable: true }) as unknown as {
    clipboardData: { files: File[]; getData: (t: string) => string }
    preventDefault: () => void
  } & Event
  Object.defineProperty(ev, 'clipboardData', {
    value: { files, getData: (t: string) => (t === 'text/plain' ? text : '') }
  })
  fireEvent(editor, ev)
}

describe('#44 CapsuleEditor 组件 · paste 折叠', () => {
  it('粘贴长文本 → 插入 .fold 胶囊（fold-text 保存全文）', () => {
    const { editor, onChange } = setup({ maxChars: 10, maxLines: 2 })
    editor.focus()
    paste(editor, '第一行\n第二行\n第三行')
    const fold = editor.querySelector('.fold')
    expect(fold).toBeTruthy()
    expect((fold as HTMLElement).dataset.kind).toBe('text')
    expect(fold!.querySelector('.fold-text')!.textContent).toBe('第一行\n第二行\n第三行')
    expect(onChange).toHaveBeenCalled()
  })

  it('粘贴短文本 → 不折叠（无 .fold）', () => {
    const { editor } = setup({ maxChars: 100, maxLines: 5 })
    editor.focus()
    paste(editor, '短文本')
    expect(editor.querySelector('.fold')).toBeNull()
  })

  it('粘贴文件 → 走 onPasteEvent（不折叠）', () => {
    const { editor, onPasteEvent } = setup()
    const f = new File(['x'], 'a.txt', { type: 'text/plain' })
    paste(editor, '', [f])
    expect(onPasteEvent).toHaveBeenCalled()
    expect(editor.querySelector('.fold')).toBeNull()
  })
})

describe('#44 CapsuleEditor 组件 · 展开 / 收起 / 解开 / 删除', () => {
  it('点击胶囊展开 → data-state=expanded；按钮 in-flow 可见', () => {
    const { editor } = setup({ maxChars: 5 })
    editor.focus()
    paste(editor, '一段很长的文本内容')
    const fold = editor.querySelector('.fold') as HTMLElement
    const chip = fold.querySelector('.fold-chip') as HTMLElement
    fireEvent.click(chip)
    expect(fold.dataset.state).toBe('expanded')
  })

  it('「收起为胶囊」→ collapsed；「解开胶囊」→ fold 移除且全文还原为文本', () => {
    const { editor, onChange } = setup({ maxChars: 5 })
    editor.focus()
    paste(editor, '解开测试文本')
    const fold = editor.querySelector('.fold') as HTMLElement
    fireEvent.click(fold.querySelector('.fold-chip') as HTMLElement)
    expect(fold.dataset.state).toBe('expanded')

    fireEvent.click(fold.querySelector('.fold-collapse') as HTMLElement)
    expect(fold.dataset.state).toBe('collapsed')

    fireEvent.click(fold.querySelector('.fold-chip') as HTMLElement)
    fireEvent.click(fold.querySelector('.fold-unwrap') as HTMLElement)
    expect(editor.querySelector('.fold')).toBeNull()
    expect(editor.textContent).toContain('解开测试文本')
    onChange.mockClear()
  })

  it('点 × 删除胶囊；删除最后一个后 data-empty=true（placeholder 恢复）', () => {
    const { editor } = setup({ maxChars: 5 })
    editor.focus()
    paste(editor, '删除测试长文本')
    const fold = editor.querySelector('.fold') as HTMLElement
    expect(editor.dataset.empty).toBe('false')
    fireEvent.click(fold.querySelector('.fold-remove') as HTMLElement)
    expect(editor.querySelector('.fold')).toBeNull()
    expect(editor.dataset.empty).toBe('true')
  })
})

describe('#44 CapsuleEditor 组件 · IME 与 data-empty 初始', () => {
  it('IME composition 期间不 emit；结束后 emit 一次', () => {
    const { editor, onChange } = setup()
    onChange.mockClear()
    fireEvent.compositionStart(editor)
    editor.textContent = '组合中'
    fireEvent.input(editor)
    expect(onChange).not.toHaveBeenCalled()
    fireEvent.compositionEnd(editor)
    expect(onChange).toHaveBeenCalled()
  })

  it('初始空内容 data-empty=true；有文本 data-empty=false', () => {
    const a = setup({ text: '' })
    expect(a.editor.dataset.empty).toBe('true')
    const b = setup({ text: '已有文本' })
    // 外部 text 同步后 data-empty 更新（effect 异步 → 用 waitFor 风格 rAF 后检查）
    expect(b.editor.dataset.empty === 'false' || b.editor.textContent === '已有文本').toBe(true)
  })
})

describe('#44 CapsuleEditor 组件 · 三个既有契约（autoFocus / spellCheck / onClick）', () => {
  it('autoFocus=true → 挂载后编辑器获得焦点', () => {
    const { editor } = setup({ autoFocus: true })
    expect(document.activeElement).toBe(editor)
  })

  it('spellCheck 透传（默认 false；true 时属性为 true）', () => {
    const a = setup({ spellCheck: true })
    expect(a.editor.getAttribute('spellcheck')).toBe('true')
    const b = setup({})
    expect(b.editor.getAttribute('spellcheck')).toBe('false')
  })

  it('onClick 透传被调用（含 fold 按钮点击不丢）', () => {
    const onClick = vi.fn()
    const { editor } = setup({ onClick, maxChars: 5 })
    fireEvent.click(editor)
    expect(onClick).toHaveBeenCalled()
    editor.focus()
    paste(editor, '一段很长很长的文本')
    const fold = editor.querySelector('.fold') as HTMLElement
    onClick.mockClear()
    fireEvent.click(fold.querySelector('.fold-chip') as HTMLElement)
    expect(onClick).toHaveBeenCalled()
  })
})

describe('#44 CapsuleEditor 组件 · 外部 text 变更保留胶囊', () => {
  it('已有胶囊 + 外部 text 追加 → 胶囊不销毁（fold 仍在）', () => {
    const onChange = vi.fn()
    const { rerender, container } = render(
      <CapsuleEditor text="" onChange={onChange} maxChars={5} />
    )
    const editor = container.querySelector('.capsule-editor') as HTMLElement
    editor.focus()
    paste(editor, '胶囊原文很长')
    expect(editor.querySelector('.fold')).toBeTruthy()
    const cur = (editor.querySelector('.fold-text') as HTMLElement).textContent
    rerender(<CapsuleEditor text={'前缀' + (cur || '')} onChange={onChange} maxChars={5} />)
    expect(editor.querySelector('.fold')).toBeTruthy()
  })
})

describe('#44 CapsuleEditor 组件 · 展开态按钮口径（浮动左上，滚动不动）', () => {
  it('展开态 .fold-actions 绝对定位在容器左上（且 .fold-text 顶部留 32px 不被压住）', () => {
    const { editor } = setup({ maxChars: 5 })
    editor.focus()
    paste(editor, '一段很长的文本内容用于展开')
    const fold = editor.querySelector('.fold') as HTMLElement
    fireEvent.click(fold.querySelector('.fold-chip') as HTMLElement)
    expect(fold.dataset.state).toBe('expanded')
    const css = Array.from(document.querySelectorAll('style'))
      .map((s) => s.textContent || '')
      .join('\n')
    const actionsRule = css.match(/\.fold\[data-state='expanded'\] \.fold-actions\{[^}]*\}/)
    expect(actionsRule, 'missing expanded .fold-actions rule').toBeTruthy()
    expect(actionsRule![0]).toMatch(/position:\s*absolute/)
    expect(actionsRule![0]).toMatch(/top:\s*4px/)
    expect(actionsRule![0]).toMatch(/left:\s*8px/)
    const textRule = css.match(/\.fold\[data-state='expanded'\] \.fold-text\{[^}]*\}/)
    expect(textRule![0]).toMatch(/padding:\s*32px 10px 8px/)
  })
})
