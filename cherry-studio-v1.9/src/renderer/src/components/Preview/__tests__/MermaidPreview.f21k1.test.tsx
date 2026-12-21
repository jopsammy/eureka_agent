/**
 * F21-K1 —— MermaidPreview 挂起缺陷永久回归（browser mode 真实 Chromium）。
 * 变更档：.trae/documents/20261005_模块8_E1mermaid转圈修复.md（模块8-20261005-02）。
 *
 * 缺陷链（通道 A 探针实证 test_reports/f21/live/fix_k1/probe_c.txt / probe_d3.txt /
 * probe_d4.txt——修复前同判据全红，即红先证留痕）：
 *   挂载期容器零尺寸/无 offsetParent → isVisible 闩死 false（MutationObserver 只监听祖先
 *   class/style **属性**变化，布局长出尺寸不重查）→ useDebouncedRender 早退不清 isLoading
 *   → Spin 永转、永不渲染（活测 B1 三窗红证）。
 *
 * 修复：① useDebouncedRender 早退分支复位 loading；② MermaidPreview ResizeObserver
 *   「尺寸非正→正」转变自愈（bump layoutEpoch → 身份链 → 自动 re-trigger）。
 *
 * 红先证形态：本案三判据在修复前代码上分别 = 永挂起（growth 无自愈）/ loading 永真
 * （泄漏）/ 真链 Spin 永转——探针 C1/D3/D4 + B1 活测为红侧证据；GREEN 判据与探针同构。
 *
 * 窗口标定（popper-sword 纪律）：N=10s =（debounce 300ms + mermaid 预打包 import 首轮
 * ~2s + 生长注入 800ms + 自愈 re-trigger debounce 300ms + parse/render 实测 ~100ms）
 * ≈ 3.5s ×3 安全系数 ≈ 10.5s → 取 10s（可复算）。
 *
 * mock 纪律（AGENTS.md §4.8）：ThemeProvider 断 Redux（导出面完整）；案 1/3 mock
 * ImagePreviewLayout（透传 + data-loading 暴露 loading 态）；案 2 真链 = 仅断 TDZ 环边
 * （ImagePreviewService + CodeBlockView/constants——probe A 实证两边缘）。mermaid 不 mock。
 */
import { cleanup, render, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

vi.mock('@renderer/context/ThemeProvider', () => ({
  ThemeProvider: ({ children }: { children: React.ReactNode }) => <>{children}</>,
  useTheme: () => ({ theme: 'light', settedTheme: 'light', toggleTheme: () => {}, setTheme: () => {} })
}))

// 案 1/3 透传 mock（与 f21e1 同族；data-loading 暴露合并 isLoading 供泄漏断言）
vi.mock('@renderer/components/Preview/ImagePreviewLayout', () => ({
  default: ({ children, loading, error }: any) => (
    <div className="image-preview-layout" data-loading={loading ? 'true' : 'false'}>
      {error ? <div data-testid="preview-error">{error}</div> : null}
      {children}
    </div>
  )
}))

import { MermaidPreview } from '@renderer/components/Preview'

const SRC = ['graph TD', '  A[Start] --> B{Choice}', '  B -->|yes| C[OK]', '  B -->|no| D[End]'].join('\n')

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms))

/** 案 2 真链需要独立 mock 面（TDZ 环边）——独立 describe 文件级不共享，故案 2 用动态导入 + doMock。
 * 简化：案 2 独立成文件 MermaidPreview.f21k1.real.test.tsx（见同目录）。 */

afterEach(cleanup)

describe('F21-K1 MermaidPreview 挂起缺陷回归（browser）', () => {
  it('案1 布局驱动生长自愈：挂载零宽 → 样式规则长大（祖先属性零变化）→ svg 必须上屏', async () => {
    const styleEl = document.createElement('style')
    // 初态：wrapper 宽 0（host min-height 有高无宽 → isVisible=false 闩死）；
    // 生长方式 = <style> 规则文本替换（非祖先 class/style 属性变化——MutationObserver 天生盲区，
    // 只有 ResizeObserver 能捕获，gap-faithful）
    styleEl.textContent = '.k1grow { width: 0; } .k1grow .mermaid.special-preview { min-height: 4rem; }'
    document.head.appendChild(styleEl)
    try {
      const { container } = render(
        <div className="k1grow">
          <MermaidPreview>{SRC}</MermaidPreview>
        </div>
      )
      // 器械自检：host 在场 + 初态零宽（观测前提成立）
      expect(container.querySelectorAll('.mermaid.special-preview').length).toBeGreaterThan(0)
      const host0 = container.querySelector('.mermaid.special-preview') as HTMLElement
      expect(host0.offsetWidth, '初态宽 0（挂起条件就位）').toBe(0)

      // 过防抖窗（让「修复前」的早退泄漏充分发生——红条件）
      await sleep(800)
      // 布局驱动生长
      styleEl.textContent = '.k1grow { width: 400px; } .k1grow .mermaid.special-preview { min-height: 4rem; }'

      // 窗口断言（N=10s，标定见文件头）：svg 必须真实上屏
      await waitFor(
        () => {
          const host = container.querySelector('.mermaid.special-preview') as HTMLElement | null
          expect(host?.shadowRoot, 'shadow root 必须创建').toBeTruthy()
          const svg = host?.shadowRoot?.querySelector('svg')
          expect(svg, 'mermaid svg 上屏').toBeTruthy()
          expect((svg as SVGElement).outerHTML.length, 'svg 非空壳').toBeGreaterThan(500)
        },
        { timeout: 10000 }
      )
    } finally {
      document.head.removeChild(styleEl)
    }
  }, 60000)

  it('案2 泄漏复位：零尺寸永不生长 → loading 必须复位（诚实空，非 Spin 永转）', async () => {
    const styleEl = document.createElement('style')
    styleEl.textContent = '.k1zero { width: 0; } .k1zero .mermaid.special-preview { min-height: 4rem; }'
    document.head.appendChild(styleEl)
    try {
      const { container } = render(
        <div className="k1zero">
          <MermaidPreview>{SRC}</MermaidPreview>
        </div>
      )
      expect(container.querySelectorAll('.mermaid.special-preview').length).toBeGreaterThan(0)
      // 窗口 6s（= debounce 300ms + import ~2s + 早退 + 余量；×3 标定同文件头）后：
      // data-loading 必须为 false（修复前此处永 true = 泄漏红锚）
      await sleep(6000)
      const layout = container.querySelector('.image-preview-layout') as HTMLElement | null
      expect(layout, 'mock 面在场（器械自检）').not.toBeNull()
      expect(layout?.getAttribute('data-loading'), '早退后 loading 必须复位（不得泄漏为永真）').toBe('false')
      const host = container.querySelector('.mermaid.special-preview') as HTMLElement | null
      expect(host?.shadowRoot ?? null, '永不生长 ⇒ 不渲染（诚实空——shadow 不创建）').toBeNull()
    } finally {
      document.head.removeChild(styleEl)
    }
  }, 60000)

  it('案3 常态挂载（有尺寸）零回归：挂载即渲染（RO 首观察自举 + 既有 MutationObserver 路径不受扰）', async () => {
    // mock 链无真 PreviewContainer 的 min-height 来源——注入等价尺寸条件（同 f21e1 修正）
    const styleEl = document.createElement('style')
    styleEl.textContent = '.mermaid.special-preview { min-height: 4rem; }'
    document.head.appendChild(styleEl)
    try {
      const { container } = render(
        <div style={{ width: '500px', minHeight: '300px' }}>
          <MermaidPreview>{SRC}</MermaidPreview>
        </div>
      )
      expect(container.querySelectorAll('.mermaid.special-preview').length).toBeGreaterThan(0)
      await waitFor(
        () => {
          const host = container.querySelector('.mermaid.special-preview') as HTMLElement | null
          const svg = host?.shadowRoot?.querySelector('svg')
          expect(svg, '常态挂载直接渲染').toBeTruthy()
          expect((svg as SVGElement).outerHTML.length).toBeGreaterThan(500)
        },
        { timeout: 10000 }
      )
      // loading 复位经 React commit（svg 上屏后异步落账）——窗口化断言（标定同文件头）
      await waitFor(
        () => {
          const layout = container.querySelector('.image-preview-layout') as HTMLElement | null
          expect(layout?.getAttribute('data-loading'), '渲染完成 loading 复位').toBe('false')
        },
        { timeout: 10000 }
      )
    } finally {
      document.head.removeChild(styleEl)
    }
  }, 60000)
})
