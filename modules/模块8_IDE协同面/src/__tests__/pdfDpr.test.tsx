/**
 * 高 DPI 清晰度回归（用户实测「PDF 是糊的」→ 纯实现 bug）。
 *
 * 根因：canvas 位图按 CSS 像素光栅化，漏乘 devicePixelRatio；DPR>1 时浏览器放大位图 → 糊。
 * 修法（pdf.js 官方高 DPI 范式）：位图 = viewport * outputScale；CSS 逻辑尺寸 = viewport；
 * render 传 transform=[outputScale,0,0,outputScale,0,0]；监听 matchMedia resolution 变化自适应。
 *
 * 红先证：改前 canvas.width == floor(viewport.width)（未乘 dpr）、无 style.width、render 无 transform
 * → 本文件断言 RED；修复后 GREEN。
 */
import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { PdfViewer } from '../PdfViewer'
import type { IdePanelFileView } from '../idePanelStore'

;(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true

// render 调用捕获（hoisted：vi.mock 工厂在顶部提升，需用 vi.hoisted 共享）
const h = vi.hoisted(() => ({ renderCalls: [] as Array<{ transform?: number[] }> }))

vi.mock('../pdfjsLoader', () => {
  function makePdf() {
    const page = {
      getViewport: ({ scale }: { scale: number }) => ({ width: 600 * scale, height: 800 * scale }),
      render: (opts: { transform?: number[] }) => {
        h.renderCalls.push(opts)
        return { promise: Promise.resolve(), cancel: () => undefined }
      }
    }
    const pdf = { numPages: 1, getPage: async () => page, destroy: async () => undefined }
    return {
      getDocument: () => ({ promise: Promise.resolve(pdf), destroy: async () => undefined }),
      GlobalWorkerOptions: {}
    }
  }
  return {
    loadPdfJs: () => Promise.resolve(makePdf()),
    getPdfLoadState: () => ({ status: 'ready', error: null, workerDegraded: false }),
    subscribePdfLoadState: () => () => undefined
  }
})

const PDF_FILE: IdePanelFileView = {
  path: 'D:/ws21/hidpi.pdf',
  content: '',
  hash: 'hash-hidpi',
  mtimeMs: 1,
  size: 100,
  pdfBase64: btoa('PDFDATA')
}

// matchMedia 桩：捕获 change 监听器以便模拟 DPR 变化。
const mql = vi.hoisted(() => ({ listeners: new Set<() => void>() }))

function setDpr(value: number): void {
  Object.defineProperty(window, 'devicePixelRatio', { configurable: true, value })
}

let container: HTMLDivElement
let root: Root | null = null

async function mount(): Promise<HTMLElement> {
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
  await act(async () => {
    root!.render(<PdfViewer file={PDF_FILE} />)
  })
  return container
}

async function flushAsync(rounds = 10): Promise<void> {
  for (let i = 0; i < rounds; i += 1) {
    await act(async () => {
      await Promise.resolve()
    })
  }
}

async function unmount(): Promise<void> {
  if (root) {
    await act(async () => root!.unmount())
    root = null
  }
  container?.remove()
}

const canvasEl = (el: HTMLElement): HTMLCanvasElement =>
  el.querySelector('[data-testid="ide-panel-pdf-canvas"]') as HTMLCanvasElement

beforeEach(() => {
  h.renderCalls.length = 0
  mql.listeners.clear()
  setDpr(2)
  vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockImplementation(((type: string) =>
    type === '2d' ? {} : null) as never)
  ;(window as unknown as { matchMedia: unknown }).matchMedia = vi.fn((query: string) => ({
    matches: false,
    media: query,
    onchange: null,
    addEventListener: (_t: string, cb: () => void) => mql.listeners.add(cb),
    removeEventListener: (_t: string, cb: () => void) => mql.listeners.delete(cb),
    addListener: (cb: () => void) => mql.listeners.add(cb),
    removeListener: (cb: () => void) => mql.listeners.delete(cb),
    dispatchEvent: () => false
  }))
})

afterEach(async () => {
  await unmount()
  vi.restoreAllMocks()
})

describe('DPR：高 DPI 位图清晰度', () => {
  it('DPR=2 → canvas 位图 = viewport*2，CSS 逻辑尺寸 = viewport，render transform=2x', async () => {
    const el = await mount()
    await flushAsync()

    const canvas = canvasEl(el)
    expect(canvas, 'canvas 在场').not.toBeNull()

    // 位图（物理像素）= viewport(600x800) * dpr(2)
    expect(canvas.width, '位图宽须乘 dpr').toBe(1200)
    expect(canvas.height, '位图高须乘 dpr').toBe(1600)
    // CSS 逻辑尺寸 = viewport（否则显示被放大）
    expect(canvas.style.width).toBe('600px')
    expect(canvas.style.height).toBe('800px')

    // 渲染 transform 必须是 2x 缩放
    const last = h.renderCalls[h.renderCalls.length - 1]
    expect(last, '应有 render 调用').toBeTruthy()
    expect(last.transform, 'DPR=2 须传 2x transform').toEqual([2, 0, 0, 2, 0, 0])
  })

  it('DPR 2→1 变化后重渲染：位图回落到 viewport，transform 不再缩放', async () => {
    const el = await mount()
    await flushAsync()
    const canvas = canvasEl(el)
    expect(canvas.width).toBe(1200)

    // 模拟 DPR 从 2 变 1（拖到不同 DPI 屏 / 改应用缩放）：更新 dpr + 触发 resolution 监听
    setDpr(1)
    await act(async () => {
      for (const cb of [...mql.listeners]) cb()
    })
    await flushAsync()

    expect(canvas.width, 'DPR=1 → 位图 = viewport').toBe(600)
    expect(canvas.height).toBe(800)
    expect(canvas.style.width).toBe('600px')

    const last = h.renderCalls[h.renderCalls.length - 1]
    expect(last.transform, 'DPR=1 不再缩放（undefined）').toBeUndefined()
  })
})
