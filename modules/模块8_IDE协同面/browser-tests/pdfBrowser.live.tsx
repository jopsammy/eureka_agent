/**
 * 真实 Chromium 渲染用例（Vitest Browser Mode，通道 A 的浏览器补强）。
 *
 * 变更档：.trae/documents/20261205_模块8_PDF浏览.md。
 *
 * 放置：module8/browser-tests/（不带 .test/.spec 后缀 → 不被 module8 jsdom glob
 * （src 下 __tests__ 目录）收集）；经 cherry vitest.config.ts 的 renderer-browser
 * project 显式纳入：include 追加本文件 + `server.fs.allow` 放行 `../modules`
 * （主线程 2026-12-05 追加授权）。
 *
 * 判据（真实 Chromium）：
 * ① 页码指示显示「1 / 2」；② canvas 尺寸 > 0 且 getImageData 有真实绘制像素（非全透明/非全白）；
 * ③ 点击「下一页」→ 页码「2 / 2」且 `data-page=2`；④ 点击「放大」→ `data-zoom` 增大。
 * 若 worker/打包链路坏，getDocument 无法完成 → 页不到 ready → waitFor 超时 → 本用例红（可归因）。
 */
import { createRoot, type Root } from 'react-dom/client'
import { afterEach, describe, expect, it } from 'vitest'

import { PdfViewer } from '../src/PdfViewer'
import type { IdePanelFileView } from '../src/idePanelStore'

// 704B / 2 页 / 纯矢量矩形（page1 蓝、page2 红）——嵌入 base64，避免浏览器侧 fs 依赖。
const PDF_B64 =
  'JVBERi0xLjQKJeLjz9MKMSAwIG9iago8PCAvVHlwZSAvQ2F0YWxvZyAvUGFnZXMgMiAwIFIgPj4KZW5kb2JqCjIgMCBvYmoKPDwgL1R5cGUgL1BhZ2VzIC9LaWRzIFszIDAgUiA1IDAgUl0gL0NvdW50IDIgPj4KZW5kb2JqCjMgMCBvYmoKPDwgL1R5cGUgL1BhZ2UgL1BhcmVudCAyIDAgUiAvTWVkaWFCb3ggWzAgMCAyMDAgMjAwXSAvQ29udGVudHMgNCAwIFIgL1Jlc291cmNlcyA8PCA+PiA+PgplbmRvYmoKNCAwIG9iago8PCAvTGVuZ3RoIDM0ID4+CnN0cmVhbQowLjIgMC40IDAuOCByZyAyMCAyMCAxNjAgMTYwIHJlIGYKZW5kc3RyZWFtCmVuZG9iago1IDAgb2JqCjw8IC9UeXBlIC9QYWdlIC9QYXJlbnQgMiAwIFIgL01lZGlhQm94IFswIDAgMjAwIDIwMF0gL0NvbnRlbnRzIDYgMCBSIC9SZXNvdXJjZXMgPDwgPj4gPj4KZW5kb2JqCjYgMCBvYmoKPDwgL0xlbmd0aCAzNCA+PgpzdHJlYW0KMC44IDAuMiAwLjIgcmcgNDAgNDAgMTIwIDEyMCByZSBmCmVuZHN0cmVhbQplbmRvYmoKeHJlZgowIDcKMDAwMDAwMDAwMCA2NTUzNSBmIAowMDAwMDAwMDE1IDAwMDAwIG4gCjAwMDAwMDAwNjQgMDAwMDAgbiAKMDAwMDAwMDEyNyAwMDAwMCBuIAowMDAwMDAwMjMxIDAwMDAwIG4gCjAwMDAwMDAzMTQgMDAwMDAgbiAKMDAwMDAwMDQxOCAwMDAwMCBuIAp0cmFpbGVyCjw8IC9TaXplIDcgL1Jvb3QgMSAwIFIgPj4Kc3RhcnR4cmVmCjUwMQolJUVPRgo='

const FILE: IdePanelFileView = {
  path: 'D:/fixture/sample.pdf',
  content: '',
  hash: 'fixture-hash',
  mtimeMs: 1,
  size: 704,
  pdfBase64: PDF_B64
}

function q(container: HTMLElement, testid: string): HTMLElement | null {
  return container.querySelector(`[data-testid="${testid}"]`)
}

function waitFor(cond: () => boolean, timeout = 20000): Promise<void> {
  return new Promise((resolve, reject) => {
    const start = performance.now()
    const tick = (): void => {
      let ok = false
      try {
        ok = cond()
      } catch {
        ok = false
      }
      if (ok) return resolve()
      if (performance.now() - start > timeout) return reject(new Error('waitFor timeout'))
      setTimeout(tick, 50)
    }
    tick()
  })
}

let root: Root | null = null
let container: HTMLDivElement | null = null

afterEach(() => {
  root?.unmount()
  root = null
  container?.remove()
  container = null
})

describe('PdfViewer（真实 Chromium）', () => {
  it('渲染非空 canvas 且可翻页', async () => {
    container = document.createElement('div')
    container.style.width = '800px'
    container.style.height = '800px'
    document.body.appendChild(container)
    root = createRoot(container)
    root.render(<PdfViewer file={FILE} />)

    await waitFor(() => (q(container!, 'ide-panel-pdf-page-indicator')?.textContent ?? '').includes('1 / 2'))

    const canvas = q(container!, 'ide-panel-pdf-canvas') as HTMLCanvasElement | null
    expect(canvas, 'canvas 应存在').not.toBeNull()
    expect(canvas!.width).toBeGreaterThan(0)
    const ctx = canvas!.getContext('2d')
    expect(ctx, '2d ctx 应可用').not.toBeNull()

    const data = ctx!.getImageData(0, 0, canvas!.width, canvas!.height).data
    let painted = 0
    for (let i = 0; i < data.length; i += 4) {
      const r = data[i]
      const g = data[i + 1]
      const b = data[i + 2]
      const a = data[i + 3]
      if (a > 0 && (r < 245 || g < 245 || b < 245)) painted += 1
    }
    expect(painted, 'canvas 应有真实绘制像素').toBeGreaterThan(200)

    const next = q(container!, 'ide-panel-pdf-next') as HTMLButtonElement | null
    expect(next).not.toBeNull()
    next!.click()
    await waitFor(() => (q(container!, 'ide-panel-pdf-page-indicator')?.textContent ?? '').includes('2 / 2'))
    const viewer = q(container!, 'ide-panel-pdf-viewer') as HTMLElement
    expect(viewer.dataset.page).toBe('2')

    const zoomBefore = Number(viewer.dataset.zoom)
    const zoomInBtn = q(container!, 'ide-panel-pdf-zoom-in') as HTMLButtonElement | null
    expect(zoomInBtn).not.toBeNull()
    zoomInBtn!.click()
    await waitFor(() => Number((q(container!, 'ide-panel-pdf-viewer') as HTMLElement).dataset.zoom) > zoomBefore)
    expect(Number((q(container!, 'ide-panel-pdf-viewer') as HTMLElement).dataset.zoom)).toBeGreaterThan(zoomBefore)
  }, 40000)
})
