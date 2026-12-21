/**
 * 模块8 —— PDF 只读浏览组件（通道 A）。
 *
 * 变更档：.trae/documents/20261205_模块8_PDF浏览.md（模块8-viewer 叶）。
 *
 * 红先证：改前无 PdfViewer / IdeEditorPane 无 pdf 分支 ⇒ loading/error/渲染/工具条全部
 * 行为断言 RED；实现后 GREEN。
 *
 * 测试基建复刻 htmlPreview.test.tsx / imagePreview.test.tsx：monaco 边界最小桩、
 * initIdePanelHost、mount/flushAsync、data-testid 探头。pdfjsLoader 整体 mock——
 * 用假 pdfjs（getDocument().promise → fakePdf）；canvas 2d ctx 桩（jsdom 无真实 canvas）。
 */
import i18n from 'i18next'
import { act, type ReactElement } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { initReactI18next } from 'react-i18next'
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import { initIdePanelHost, resetIdePanelHostForTest } from '../deps'
import { IdeEditorPane } from '../IdeEditorPane'
import { resetIdePanelStoreForTest, type IdePanelFileView } from '../idePanelStore'

;(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true

// ---- pdfjs loader 整体 mock（可控 mode / degraded / numPages） ----
const ctl = vi.hoisted(() => ({
  mode: 'ok' as 'ok' | 'error' | 'pending',
  degraded: false,
  numPages: 3
}))

vi.mock('../pdfjsLoader', () => {
  function makePdf(numPages: number) {
    const page = {
      getViewport: ({ scale }: { scale: number }) => ({ width: 600 * scale, height: 800 * scale }),
      render: () => ({ promise: Promise.resolve(), cancel: () => undefined })
    }
    const pdf = {
      numPages,
      getPage: async () => page,
      destroy: async () => undefined,
      cleanup: async () => undefined
    }
    const loadingTask = { promise: Promise.resolve(pdf), destroy: async () => undefined }
    return { getDocument: () => loadingTask, GlobalWorkerOptions: {} }
  }
  return {
    loadPdfJs: () => {
      if (ctl.mode === 'error') return Promise.reject(new Error('[IDE_PANEL_PDF_LOAD_FAILED] boom'))
      if (ctl.mode === 'pending') return new Promise(() => undefined)
      return Promise.resolve(makePdf(ctl.numPages))
    },
    getPdfLoadState: () => ({ status: 'ready', error: null, workerDegraded: ctl.degraded }),
    subscribePdfLoadState: () => () => undefined
  }
})

// ---- monaco 模块边界 mock（最小桩——不镜像实现；htmlPreview 同款） ----
vi.mock('monaco-editor/editor/editor.api.js', () => ({
  editor: {
    create: () => ({
      updateOptions: () => undefined,
      onDidChangeCursorSelection: () => ({ dispose: () => undefined }),
      onDidChangeModelContent: () => ({ dispose: () => undefined }),
      addCommand: () => undefined,
      layout: () => undefined,
      setModel: () => undefined,
      getValue: () => '',
      dispose: () => undefined
    }),
    createModel: () => ({ getValue: () => '', setValue: () => undefined, dispose() {} }),
    setTheme: () => {}
  },
  KeyMod: { CtrlCmd: 0 },
  KeyCode: { KeyS: 0 },
  Range: class {},
  languages: {
    getLanguages: () => [],
    register: () => undefined,
    registerTokensProviderFactory: () => undefined,
    setMonarchTokensProvider: () => undefined,
    setLanguageConfiguration: () => undefined,
    onLanguageEncountered: () => undefined,
    getEncodedLanguageId: () => 1
  }
}))

vi.mock('../monacoEditorWorker?worker&inline', () => ({
  default: class FakeWorker {}
}))

// ---- fixtures ----

const PDF_BASE64 = btoa('PDFDATA')

const PDF_FILE: IdePanelFileView = {
  path: 'D:/ws21/doc.pdf',
  content: '',
  hash: 'hash-pdf-1',
  mtimeMs: 1,
  size: 100,
  pdfBase64: PDF_BASE64
}

const TS_FILE: IdePanelFileView = { path: 'D:/ws21/main.ts', content: 'const x = 1', hash: 'hash-ts', mtimeMs: 1, size: 1 }

function injectHostDeps(): void {
  initIdePanelHost({
    useSession: () => ({ session: null }),
    useTheme: () => ({ theme: 'dark' }),
    useU6SignalBuckets: () => ({ bySignalId: {}, governanceStatus: [], awaitingHuman: [] }),
    foldAwaitingEntries: () => [],
    logger: { warn: () => undefined }
  })
}

// canvas 2d ctx 桩（jsdom 无真实 canvas）；null 用例可控。
let ctxReturn: unknown = {}

beforeAll(async () => {
  if (!i18n.isInitialized) {
    await i18n.use(initReactI18next).init({ lng: 'zh-CN', fallbackLng: 'zh-CN', resources: {} })
  }
  vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockImplementation(((type: string) =>
    type === '2d' ? ctxReturn : null) as never)
})

afterAll(() => {
  resetIdePanelHostForTest()
})

beforeEach(() => {
  ctl.mode = 'ok'
  ctl.degraded = false
  ctl.numPages = 3
  ctxReturn = {}
  resetIdePanelStoreForTest()
  injectHostDeps()
})

afterEach(() => {
  vi.useRealTimers()
})

let container: HTMLDivElement
let root: Root | null = null

async function mount(node: ReactElement): Promise<HTMLElement> {
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
  await act(async () => {
    root!.render(node)
  })
  return container
}

async function unmount(): Promise<void> {
  if (root) {
    await act(async () => root!.unmount())
    root = null
  }
  container?.remove()
}

async function flushAsync(rounds = 8): Promise<void> {
  for (let i = 0; i < rounds; i += 1) {
    await act(async () => {
      await Promise.resolve()
    })
  }
}

const viewer = (el: HTMLElement) => el.querySelector<HTMLElement>('[data-testid="ide-panel-pdf-viewer"]')
const canvas = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-pdf-canvas"]')
const loadingEl = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-pdf-loading"]')
const errorEl = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-pdf-error"]')
const degradedEl = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-pdf-degraded"]')
const pageIndicator = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-pdf-page-indicator"]')
const btn = (el: HTMLElement, id: string) => el.querySelector<HTMLButtonElement>(`[data-testid="${id}"]`)
const editorBody = (el: HTMLElement) => el.querySelector('[data-testid="ide-panel-editor-body"]')

async function click(id: string): Promise<void> {
  const b = btn(container, id)
  expect(b, `按钮 ${id} 必须存在`).not.toBeNull()
  await act(async () => {
    b!.click()
  })
  await flushAsync()
}

// ---------------------------------------------------------------------------

describe('PV-R1：pdf 分支渲染（改前红：IdeEditorPane 无 pdf 分支）', () => {
  it('PdfViewer 在场、Monaco 不挂载、页码显示 1 / numPages', async () => {
    const el = await mount(<IdeEditorPane file={PDF_FILE} gateLocked={false} reveal={null} />)
    await flushAsync()

    expect(el.querySelector('[data-testid="ide-panel-editor"]'), '器械自检：编辑器面在场').not.toBeNull()
    const v = viewer(el)
    expect(v, '改前红：pdf 无 PdfViewer 分支').not.toBeNull()
    expect(editorBody(el), 'pdf 态 Monaco 不挂载').toBeNull()
    expect(canvas(el), 'pdf canvas 在场').not.toBeNull()
    expect(pageIndicator(el)?.textContent ?? '').toContain('1')
    expect(v!.getAttribute('data-num-pages')).toBe('3')
    expect(v!.getAttribute('data-page')).toBe('1')
    await unmount()
  })

  it('loading 态可见', async () => {
    ctl.mode = 'pending'
    const el = await mount(<IdeEditorPane file={PDF_FILE} gateLocked={false} reveal={null} />)
    await flushAsync()
    expect(loadingEl(el), '加载中应有 loading 提示').not.toBeNull()
    await unmount()
  })

  it('加载失败 → error 态（含原始原因）', async () => {
    ctl.mode = 'error'
    const el = await mount(<IdeEditorPane file={PDF_FILE} gateLocked={false} reveal={null} />)
    await flushAsync()
    const e = errorEl(el)
    expect(e, '加载失败应渲染 error 面').not.toBeNull()
    expect(e!.textContent ?? '').toContain('boom')
    await unmount()
  })

  it('degraded 横幅出现（worker 降级）', async () => {
    ctl.degraded = true
    const el = await mount(<IdeEditorPane file={PDF_FILE} gateLocked={false} reveal={null} />)
    await flushAsync()
    expect(degradedEl(el), 'worker 降级应显示横幅').not.toBeNull()
    await unmount()
  })
})

describe('PV-R2：页码导航与 clamp 边界', () => {
  it('next 递增并在末页 clamp；prev 递减并在首页 clamp', async () => {
    const el = await mount(<IdeEditorPane file={PDF_FILE} gateLocked={false} reveal={null} />)
    await flushAsync()
    expect(viewer(el)!.getAttribute('data-page')).toBe('1')

    await click('ide-panel-pdf-next')
    expect(viewer(el)!.getAttribute('data-page')).toBe('2')
    await click('ide-panel-pdf-next')
    expect(viewer(el)!.getAttribute('data-page')).toBe('3')
    await click('ide-panel-pdf-next')
    expect(viewer(el)!.getAttribute('data-page'), '末页不得越过 numPages').toBe('3')

    await click('ide-panel-pdf-prev')
    expect(viewer(el)!.getAttribute('data-page')).toBe('2')
    await click('ide-panel-pdf-prev')
    expect(viewer(el)!.getAttribute('data-page')).toBe('1')
    await click('ide-panel-pdf-prev')
    expect(viewer(el)!.getAttribute('data-page'), '首页不得低于 1').toBe('1')
    await unmount()
  })
})

describe('PV-R3：缩放工具条（数学同源 pdfViewMath）', () => {
  it('zoom-in 增大 scale；zoom-out 减小 scale', async () => {
    const el = await mount(<IdeEditorPane file={PDF_FILE} gateLocked={false} reveal={null} />)
    await flushAsync()
    expect(Number(viewer(el)!.getAttribute('data-zoom'))).toBeCloseTo(1, 5)

    await click('ide-panel-pdf-zoom-in')
    const afterIn = Number(viewer(el)!.getAttribute('data-zoom'))
    expect(afterIn).toBeGreaterThan(1)

    await click('ide-panel-pdf-zoom-out')
    expect(Number(viewer(el)!.getAttribute('data-zoom'))).toBeCloseTo(1, 5)
    await unmount()
  })

  it('适配宽度按钮可点击不崩溃（jsdom 容器宽 0 → 回落默认 scale）', async () => {
    const el = await mount(<IdeEditorPane file={PDF_FILE} gateLocked={false} reveal={null} />)
    await flushAsync()
    await click('ide-panel-pdf-fit-width')
    expect(Number(viewer(el)!.getAttribute('data-zoom'))).toBeCloseTo(1, 5)
    await unmount()
  })
})

describe('PV-R4：canvas getContext 为 null 的守卫（jsdom 限制）', () => {
  it('无 2d ctx 时不崩溃，页码与工具条照常', async () => {
    ctxReturn = null
    const el = await mount(<IdeEditorPane file={PDF_FILE} gateLocked={false} reveal={null} />)
    await flushAsync()
    expect(viewer(el), 'null ctx 下 viewer 仍渲染').not.toBeNull()
    expect(pageIndicator(el)?.textContent ?? '').toContain('1')
    expect(btn(el, 'ide-panel-pdf-next'), '工具条照常').not.toBeNull()
    await unmount()
  })
})

describe('PV-C1：非 pdf 文件不误触', () => {
  it('.ts 文件 → 无 PdfViewer、Monaco 照常', async () => {
    const el = await mount(<IdeEditorPane file={TS_FILE} gateLocked={false} reveal={null} />)
    await flushAsync()
    expect(viewer(el), '非 pdf 不应出现 PdfViewer').toBeNull()
    expect(editorBody(el), 'Monaco 源码态照常').not.toBeNull()
    await unmount()
  })
})
