/**
 * F21-K1 真链回归（browser mode）——真 ImagePreviewLayout + 真 antd Spin + 真 PreviewContainer。
 * 变更档：.trae/documents/20261005_模块8_E1mermaid转圈修复.md（模块8-20261005-02）。
 *
 * mock 面（最小刀，TDZ 断环边缘——probe A 实证）：ThemeProvider（Redux）+
 * ImagePreviewService（useImageTools→TopView 环）+ CodeBlockView/constants（barrel 环）。
 * Spin / PreviewContainer(min-height:8rem) / useImageTools / useMermaid / useDebouncedRender
 * / mermaid 全保真。
 *
 * 红先证：修复前真链 = Spin 永转 + 无 svg（活测 B1 三窗 + 探针形态）；本案 GREEN 判据
 * = svg 上屏 + Spin 停转。窗口标定同 MermaidPreview.f21k1.test.tsx 文件头（N=10s）。
 */
import { cleanup, render, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

vi.mock('@renderer/context/ThemeProvider', () => ({
  ThemeProvider: ({ children }: { children: React.ReactNode }) => <>{children}</>,
  useTheme: () => ({ theme: 'light', settedTheme: 'light', toggleTheme: () => {}, setTheme: () => {} })
}))

vi.mock('@renderer/services/ImagePreviewService', () => ({
  ImagePreviewService: { show: vi.fn(async () => {}) }
}))

vi.mock('@renderer/components/CodeBlockView/constants', () => ({
  SPECIAL_VIEWS: ['mermaid', 'plantuml', 'svg', 'dot', 'graphviz'],
  SPECIAL_VIEW_COMPONENTS: {}
}))

import { MermaidPreview } from '@renderer/components/Preview'

afterEach(cleanup)

const SRC = ['graph TD', '  A[Start] --> B{Choice}', '  B -->|yes| C[OK]', '  B -->|no| D[End]'].join('\n')

describe('F21-K1 真链（真 Spin + 真 PreviewContainer）', () => {
  it('真链挂载（E1 预览体语义容器）→ svg 上屏 + Spin 停转', async () => {
    // PreviewBody 语义（模块8 IdeEditorPane.tsx:513：flex:1 overflow:auto padding）
    const { container } = render(
      <div style={{ display: 'flex', flexDirection: 'column', width: '800px', height: '600px', overflow: 'auto', padding: '12px 16px' }}>
        <MermaidPreview>{SRC}</MermaidPreview>
      </div>
    )
    // 器械自检：真链锚点在场
    expect(container.querySelectorAll('.mermaid.special-preview').length).toBeGreaterThan(0)
    expect(container.querySelectorAll('.image-preview-layout').length).toBeGreaterThan(0)

    await waitFor(
      () => {
        const host = container.querySelector('.mermaid.special-preview') as HTMLElement | null
        expect(host?.shadowRoot, 'shadow root 必须创建').toBeTruthy()
        const svg = host?.shadowRoot?.querySelector('svg')
        expect(svg, 'mermaid svg 上屏').toBeTruthy()
        expect((svg as SVGElement).outerHTML.length, 'svg 真实图（字节量级 >1KB）').toBeGreaterThan(1000)
      },
      { timeout: 10000 }
    )
    // Spin 停转（修复前永转 = 活测形态）
    await waitFor(
      () => {
        expect(container.querySelector('.ant-spin-spinning'), 'Spin 必须停转').toBeNull()
      },
      { timeout: 10000 }
    )
  }, 60000)
})
