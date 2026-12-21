/**
 * F21 R14 Lane B —— 预览 memo + 内容键缓存（热点①）对抗测试（通道 A · browser mode）。
 *
 * 变更档：.trae/documents/20261011_模块8_R14B_IDE卡顿性能.md（模块8-20261011-05）。
 *
 * 红先证（两跑制——改前 RED → 修后 GREEN）：
 * - 改前：`MarkdownPreview.tsx:27-43` FC 无 memo —— 父组件每次重渲即全量
 *   ReactMarkdown 重解析（L3：remark go 27.3ms self + 配套 ~20ms，点文件长任务主块）。
 * - 修后：memo(props 浅等即整树跳过) + content 键 useMemo（元素身份稳定，子树 bailout）。
 *
 * 探头：react-markdown 替身（记录每次 render=即解析调用次数）——「父重渲不重解析」
 * 的机判代理；基线：内容变化必须重解析（负向对照——机制非恒跳过）。
 * mock 纪律：仅本文件作用域 mock react-markdown 替身 + 两条既有断链刀（f21e1 同款）。
 */
import { cleanup, fireEvent, render, within } from '@testing-library/react'
import { useState } from 'react'
import { afterEach, describe, expect, it, vi } from 'vitest'

const mdRenders = vi.hoisted(() => ({ list: [] as string[] }))

// 探查桩：每次调用即一次「解析执行」（不镜像实现——只记录调用与 children 透传）。
vi.mock('react-markdown', () => ({
  default: ({ children }: { children: string }) => {
    mdRenders.list.push(children)
    return <div data-testid="md-stub">{children}</div>
  }
}))

// 刀 1：ThemeProvider（导出面完整——mock 缺命名导出 = collect 期 SyntaxError）
vi.mock('@renderer/context/ThemeProvider', () => ({
  ThemeProvider: ({ children }: { children: React.ReactNode }) => <>{children}</>,
  useTheme: () => ({ theme: 'light', settedTheme: 'light', toggleTheme: () => {}, setTheme: () => {} })
}))

// 刀 2：ImagePreviewLayout（TDZ 断环 stub；f21e1 同款）
vi.mock('@renderer/components/Preview/ImagePreviewLayout', () => ({
  default: ({ children }: any) => <div className="image-preview-layout">{children}</div>
}))

import MarkdownPreview from '@renderer/pages/agents/components/idepanel/MarkdownPreview'

afterEach(cleanup)

function Parent({ content }: { content: string }): React.ReactElement {
  const [n, setN] = useState(0)
  return (
    <div>
      <button data-testid="bump" onClick={() => setN((v) => v + 1)}>
        {n}
      </button>
      <MarkdownPreview content={content} />
    </div>
  )
}

describe('R14B（热点①）：MarkdownPreview memo + 内容键缓存', () => {
  it('父重渲（content 不变）→ 预览不重解析（改前红：无 memo 全量重解析）', () => {
    mdRenders.list.length = 0
    const { getByTestId } = render(<Parent content="# Fixed Title" />)
    const before = mdRenders.list.length
    // 器械自检：初始解析发生（观测动作确实发生）
    expect(before).toBe(1)

    fireEvent.click(getByTestId('bump'))

    expect(getByTestId('bump').textContent, '父组件确实重渲（计数变化）').toBe('1')
    expect(
      mdRenders.list.length,
      '改前红：父重渲即全量 ReactMarkdown 重解析（无 memo）——修复后应整树跳过'
    ).toBe(before)
  })

  it('负向对照（非恒真）：content 变化 → 重解析且新内容上屏', () => {
    mdRenders.list.length = 0
    const { container, rerender } = render(<MarkdownPreview content="AAA-version" />)
    const before = mdRenders.list.length
    expect(before).toBe(1)

    rerender(<MarkdownPreview content="BBB-version" />)

    expect(mdRenders.list.length, '内容变化必须重解析（memo/cache 不得恒跳过）').toBe(before + 1)
    expect(within(container).getByTestId('md-stub').textContent).toBe('BBB-version')
  })
})
