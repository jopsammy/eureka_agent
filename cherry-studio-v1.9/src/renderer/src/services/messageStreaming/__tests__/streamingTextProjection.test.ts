import { describe, expect, it } from 'vitest'

import { createStreamingTextProjection } from '../streamingTextProjection'

const formatProgress = ({
  language,
  lineCount,
  charCount
}: {
  language: string
  lineCount: number
  charCount: number
}) => `Generating ${language} · ${lineCount.toLocaleString()} lines · ${charCount.toLocaleString()} chars`

describe('createStreamingTextProjection', () => {
  it('keeps text without fenced code unchanged', () => {
    const content = 'hello\nworld'

    expect(createStreamingTextProjection(content, formatProgress)).toBe(content)
  })

  // ===== 既有用例按 E7 新契约改写（任务预批行为变更，非缺陷修复连带放宽——
  // 论证见变更档 20260927_模块0_E7流式占位可见性.md §二「既有测试改写论证」）=====

  it('keeps closed fenced code content visible verbatim (E7: no placeholder)', () => {
    const content = ['Before', '```html', '<html><body>large streaming artifact</body></html>', '```', 'After'].join(
      '\n'
    )

    const projected = createStreamingTextProjection(content, formatProgress)

    // 已闭合围栏原样保留：真文本全程可见，无占位串、无进度行
    expect(projected).toBe(content)
    expect(projected).toContain('large streaming artifact')
    expect(projected).not.toContain('Generating')
  })

  it('keeps open fenced code content visible until the stream completes (E7)', () => {
    const content = ['Before', '```tsx', 'const value = "still streaming"'].join('\n')

    const projected = createStreamingTextProjection(content, formatProgress)

    // 已到达内容可见 + 人为闭合 + 围栏外进度行
    expect(projected).toBe(
      ['Before', '```tsx', 'const value = "still streaming"', '```', 'Generating tsx · 1 lines · 31 chars'].join('\n')
    )
    expect(projected).toContain('still streaming')
  })

  it('handles multiple fenced code blocks verbatim when all are closed (E7)', () => {
    const content = ['A', '```ts', 'const first = 1', '```', 'B', '~~~html', '<div>second</div>', '~~~', 'C'].join('\n')

    const projected = createStreamingTextProjection(content, formatProgress)

    expect(projected).toBe(content)
    expect(projected).toContain('const first')
    expect(projected).toContain('<div>second</div>')
  })

  it('recognizes closing fences with CRLF line endings', () => {
    const content = ['```ts\r', 'const value = 1\r', '```\r', 'after'].join('\n')

    const projected = createStreamingTextProjection(content, formatProgress)

    // 围栏已闭合 → 原文原样（含 \r 原字符不动）
    expect(projected).toBe(content)
    expect(projected).toContain('const value')
  })

  it('falls back to code label when fenced code has no language', () => {
    const content = ['```', 'plain text'].join('\n')

    // 无语言标注的活动围栏：闭合行 + 进度行，语言回退为 code（'plain text' 末行无换行 = 10 chars）
    expect(createStreamingTextProjection(content, formatProgress)).toBe(
      ['```', 'plain text', '```', 'Generating code · 1 lines · 10 chars'].join('\n')
    )
  })

  // ===== E7 新契约判据（先红后绿 · 红先证 I8）=====
  // 新判据：流式期已到达内容可见 + 末尾进度行在案 + 活动围栏被人为闭合。
  // 窗口标定：本组为进程内纯函数判据，无跨边界窗口常量（L1 层钉定，不过饱和加码）。

  it('E7: keeps arrived fenced content visible with a trailing progress line while streaming', () => {
    const content = ['Before', '```python', 'def hello():', '    print("hi")'].join('\n')

    const projected = createStreamingTextProjection(content, formatProgress)

    // 已到达内容照常渲染（改前：整体被占位串替换，不可见）
    expect(projected).toContain('def hello():')
    expect(projected).toContain('    print("hi")')
    // 活动围栏人为闭合 + 围栏外末尾进度行
    expect(projected).toBe(
      ['Before', '```python', 'def hello():', '    print("hi")', '```', 'Generating python · 2 lines · 28 chars'].join(
        '\n'
      )
    )
  })

  it('E7: keeps fully closed fences verbatim (no placeholder, no progress line)', () => {
    const content = ['A', '```ts', 'const first = 1', '```', 'B'].join('\n')

    expect(createStreamingTextProjection(content, formatProgress)).toBe(content)
  })

  it('E7: appends progress line after the artificially closed active fence only', () => {
    const content = ['```ts', 'const done = 1', '```', 'mid text', '```python', 'import os'].join('\n')

    const projected = createStreamingTextProjection(content, formatProgress)

    // 已闭合的前置围栏原样保留；仅末尾活动围栏补闭合 + 进度行
    expect(projected).toBe(
      ['```ts', 'const done = 1', '```', 'mid text', '```python', 'import os', '```', 'Generating python · 1 lines · 9 chars'].join(
        '\n'
      )
    )
  })
})
