/**
 * 模块8 —— pdfjs 动态加载器状态机 / worker 降级（通道 A）。
 *
 * 变更档：.trae/documents/20261205_模块8_PDF浏览.md（模块8-viewer 叶）。
 *
 * 红先证：改前 ../pdfjsLoader 不存在 ⇒ import 失败 RED；实现后 GREEN。
 *
 * 注入设计：worker 入口经顶层 vi.mock（构造期读 hoisted 开关，模拟 blob: 被 CSP 拦截）；
 * pdfjs 模块本体经 loader 导出的 __setPdfJsImportForTest 注入（避免真实 pdfjs 在 jsdom
 * 下初始化），逐用例 __resetPdfLoaderForTest 复位单例状态。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const flags = vi.hoisted(() => ({ workerCtorThrows: false }))

vi.mock('../pdfWorkerEntry?worker&inline', () => ({
  default: class FakeWorker {
    constructor() {
      if (flags.workerCtorThrows) throw new Error('[TEST_INJECT] pdf blob worker blocked')
    }
  }
}))

import * as loader from '../pdfjsLoader'

function makePdfJs(): { getDocument: ReturnType<typeof vi.fn>; GlobalWorkerOptions: { workerPort: unknown } } {
  return { getDocument: vi.fn(), GlobalWorkerOptions: { workerPort: null } }
}

beforeEach(() => {
  flags.workerCtorThrows = false
  loader.__resetPdfLoaderForTest()
})

afterEach(() => {
  vi.restoreAllMocks()
  loader.__resetPdfLoaderForTest()
})

describe('PL-R1 状态机：idle → loading → ready', () => {
  it('复位后初始 idle；加载发布 loading/ready 并返回 pdfjs 模块', async () => {
    expect(loader.getPdfLoadState().status).toBe('idle')
    const fake = makePdfJs()
    loader.__setPdfJsImportForTest(async () => fake as never)
    const seen: string[] = []
    loader.subscribePdfLoadState((s) => seen.push(s.status))

    const mod = await loader.loadPdfJs()
    expect(mod).toBe(fake)
    expect(seen).toContain('loading')
    expect(seen).toContain('ready')
    const state = loader.getPdfLoadState()
    expect(state.status).toBe('ready')
    expect(state.error).toBeNull()
    expect(state.workerDegraded).toBe(false)
  })

  it('成功加载后把 workerPort 接到 worker 实例（PdfWorker）', async () => {
    const fake = makePdfJs()
    loader.__setPdfJsImportForTest(async () => fake as never)
    await loader.loadPdfJs()
    expect(fake.GlobalWorkerOptions.workerPort).toBeTruthy()
    expect((fake.GlobalWorkerOptions.workerPort as { constructor: { name: string } }).constructor.name).toBe('FakeWorker')
  })
})

describe('PL-R2 worker 构造失败：workerDegraded=true，仍 ready（不阻断）', () => {
  it('worker 抛错 → 降级标记 + 控制台锚行 + 不阻断 loader 返回', async () => {
    flags.workerCtorThrows = true
    const fake = makePdfJs()
    loader.__setPdfJsImportForTest(async () => fake as never)
    const errSpy = vi.spyOn(console, 'error').mockImplementation(() => undefined)

    const mod = await loader.loadPdfJs()
    expect(mod, 'worker 降级不得阻断 pdfjs 返回').toBe(fake)
    const state = loader.getPdfLoadState()
    expect(state.status).toBe('ready')
    expect(state.workerDegraded).toBe(true)
    expect(fake.GlobalWorkerOptions.workerPort, 'worker 构造失败不得设 workerPort').toBeFalsy()
    expect(errSpy.mock.calls.flat().map(String).join(' ')).toContain('[IDE_PANEL_PDF_WORKER_DEGRADED]')
  })
})

describe('PL-R3 loader 失败：status=error + 语义前缀', () => {
  it('import 抛错 → reject + 错误面含 [IDE_PANEL_PDF_LOAD_FAILED] 与原始原因', async () => {
    loader.__setPdfJsImportForTest(async () => {
      throw new Error('[TEST_INJECT] pdf chunk load failed')
    })
    const errSpy = vi.spyOn(console, 'error').mockImplementation(() => undefined)

    await expect(loader.loadPdfJs()).rejects.toThrow()
    const state = loader.getPdfLoadState()
    expect(state.status).toBe('error')
    expect(state.error).toContain('[IDE_PANEL_PDF_LOAD_FAILED]')
    expect(state.error).toContain('[TEST_INJECT]')
    expect(errSpy.mock.calls.flat().map(String).join(' ')).toContain('[IDE_PANEL_PDF_LOAD_FAILED]')
  })
})
