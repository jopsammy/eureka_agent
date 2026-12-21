/**
 * F21-E1 —— cherry 侧 markdown 预览薄封装 对抗测试（通道 A · browser mode 真实 Chromium）。
 *
 * 变更文档：.trae/documents/20261005_模块8_E1markdown渲染与开关.md（模块8-20261005-01）。
 * 调研前置：test_reports/f21/e1/research_report.md（P-A 探针 6/6 绿 + 器械假红 ×3 规避）。
 *
 * 红先证形态（调研 craft 候选 4——「缺机制 Plain 变体」天然红侧）：RED 判别格 =
 * 同输入下「无 remark-gfm + 无 mermaid 映射」的 Plain 变体跑同判据必红（判据区分力
 * 永久回归资产；探针 P-A RED-first 已实证该形态可红）。GREEN = 薄封装真组件。
 *
 * mock 纪律（AGENTS.md §4.8——仅两刀，与调研探针同法）：
 * - '@renderer/context/ThemeProvider'：切断 useSettings→Redux store 链（不在被测面；
 *   导出面补齐 ThemeProvider/useTheme）；
 * - '@renderer/components/Preview/ImagePreviewLayout'：TDZ 断环（MermaidPreview→
 *   ImagePreviewLayout→useImageTools→ImagePreviewService→TopView→…→CodeBlockView/
 *   constants→Preview barrel→MermaidPreview；probe_run2 实证）；被测面
 *   useMermaid/useDebouncedRender/shadow svg 全保真。mermaid 不 mock（真加载）。
 *
 * 器械自检：每断言前锚点命中数 > 0（globals 不自动 cleanup——afterEach(cleanup)
 * 显式注册 + within(container) 防跨用例残留命中，probe_run3 实证）。
 */
import { cleanup, render, screen, waitFor, within } from '@testing-library/react'
import ReactMarkdown from 'react-markdown'
import { afterEach, describe, expect, it, vi } from 'vitest'

// 刀 1：ThemeProvider（导出面完整——mock 缺命名导出 = collect 期 SyntaxError）
vi.mock('@renderer/context/ThemeProvider', () => ({
  ThemeProvider: ({ children }: { children: React.ReactNode }) => <>{children}</>,
  useTheme: () => ({ theme: 'light', settedTheme: 'light', toggleTheme: () => {}, setTheme: () => {} })
}))

// 刀 2：ImagePreviewLayout（TDZ 断环 stub；error/loading 面保真——降级格消费）
vi.mock('@renderer/components/Preview/ImagePreviewLayout', () => ({
  default: ({ children, loading, error }: any) => (
    <div className="image-preview-layout" data-loading={loading ? 'true' : 'false'}>
      {error ? <div data-testid="preview-error">{error}</div> : null}
      {children}
    </div>
  )
}))

import MarkdownPreview from '@renderer/pages/agents/components/idepanel/MarkdownPreview'

afterEach(cleanup)

const MD = [
  '# F21 E1 Title',
  '',
  'some **bold** text',
  '',
  '| colA | colB |',
  '| --- | --- |',
  '| 1 | 2 |',
  '',
  '```mermaid',
  'graph TD',
  '  A[Start] --> B[End]',
  '```',
  ''
].join('\n')

describe('F21-E1 cherry 薄封装 MarkdownPreview（browser mode）', () => {
  it('RED 判别格：无 remark-gfm + 无 mermaid 映射的 Plain 变体 → table/svg 均不出现（判据区分力）', () => {
    const Plain = ({ content }: { content: string }) => (
      <div data-testid="md-plain">
        <ReactMarkdown>{content}</ReactMarkdown>
      </div>
    )
    const { container } = render(<Plain content={MD} />)
    // 器械自检：观测锚点在场（否则「无 svg/table」无意义）
    expect(container.querySelectorAll('[data-testid="md-plain"]').length).toBeGreaterThan(0)
    expect(screen.getByText(/F21 E1 Title/)).toBeInTheDocument()
    expect(container.querySelector('svg')).toBeNull()
    expect(container.querySelector('table')).toBeNull()
  })

  it('GREEN：markdown + GFM 表格渲染 + mermaid 经 MermaidPreview 渲染 shadow svg，且可卸载', async () => {
    // F21-K1 修正（判据收紧 + 上下文补尺寸）：
    // ① 原 `shadowRoot?.querySelector('svg')` 断言在 shadowRoot=null 时经 optional chaining
    //   得 undefined，`not.toBeNull()` 对 undefined 恒过 = 断言空转假绿——修复前的永久挂起
    //   缺陷正是被其掩盖（探针实证 test_reports/f21/live/fix_k1/probe_d2.txt：svgEl=undefined）。
    // ② 本测试 mock 掉 ImagePreviewLayout，真链中 PreviewContainer 提供的
    //   `.special-preview{min-height:8rem}` 挂载尺寸条件随之消失——无尺寸则挂载期 isVisible
    //   闩死 false（同根因）。注入等价样式复刻该条件。
    const styleEl = document.createElement('style')
    styleEl.textContent = '.mermaid.special-preview { min-height: 4rem; }'
    document.head.appendChild(styleEl)
    try {
      const { container, unmount } = render(<MarkdownPreview content={MD} />)
      // 器械自检：容器锚点在场
      expect(container.querySelectorAll('[data-testid="ide-md-preview"]').length).toBeGreaterThan(0)
      expect(container.querySelectorAll('.markdown').length, '白捡 cherry 全局排版类').toBeGreaterThan(0)
      expect(within(container).getByText('F21 E1 Title')).toBeInTheDocument()
      expect(container.querySelector('table'), 'GFM 表格渲染').not.toBeNull()

      // mermaid：惰性加载（useMermaid 单例）+ 300ms 防抖 → waitFor 收敛
      const mermaidHost = (await waitFor(
        () => {
          const el = container.querySelector('.mermaid.special-preview')
          expect(el).not.toBeNull()
          return el as HTMLElement
        },
        { timeout: 30000 }
      )) as HTMLElement
      await waitFor(
        () => {
          expect(mermaidHost.shadowRoot, 'shadow root 必须真实创建（renderSvgInShadowHost 已执行）').toBeTruthy()
          const svg = mermaidHost.shadowRoot?.querySelector('svg')
          expect(svg, 'mermaid svg 上屏（shadow DOM）').toBeTruthy()
          expect((svg as SVGElement).outerHTML.length, 'svg 非空壳').toBeGreaterThan(500)
        },
        { timeout: 30000 }
      )

      // 可卸载（注入组件生命周期完备——面板关闭/切原始态不残留）
      unmount()
      expect(container.innerHTML).toBe('')
    } finally {
      document.head.removeChild(styleEl)
    }
  }, 60000)

  it('GREEN（降级语义）：非法 mermaid 源码不炸组件，错误面上屏（PreviewError）', async () => {
    // F21-K1 修正：原断言只查 `.image-preview-layout` 在场（挂载即真，与降级语义无关 =
    // 对降级路径空转）。收紧为错误面真实出现（mock 面上 data-testid="preview-error"）。
    // 尺寸注入同上（isVisible 闳死会让 renderMermaid 不执行、无降级可断）。
    const styleEl = document.createElement('style')
    styleEl.textContent = '.mermaid.special-preview { min-height: 4rem; }'
    document.head.appendChild(styleEl)
    try {
      const BAD = ['```mermaid', 'graph TD', '  A[[[broken', '```'].join('\n')
      const { container } = render(<MarkdownPreview content={BAD} />)
      expect(container.querySelectorAll('[data-testid="ide-md-preview"]').length).toBeGreaterThan(0)
      await waitFor(
        () => {
          const errEl = container.querySelector('[data-testid="preview-error"]')
          expect(errEl, '降级错误面在场（失败显式，非静默）').toBeTruthy()
        },
        { timeout: 30000 }
      )
    } finally {
      document.head.removeChild(styleEl)
    }
  }, 60000)

  it('GREEN（流式档语义）：content 变化 → 新文本到场（E6 内容刷写跟随）', () => {
    const { container, rerender } = render(<MarkdownPreview content="# First Heading" />)
    expect(within(container).getByText('First Heading')).toBeInTheDocument()
    rerender(<MarkdownPreview content="# Second Heading v2" />)
    expect(within(container).getByText('Second Heading v2')).toBeInTheDocument()
    expect(container.querySelector('h1')?.textContent).toBe('Second Heading v2')
  })
})
