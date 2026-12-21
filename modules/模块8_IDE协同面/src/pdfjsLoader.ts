/**
 * pdfjs 动态加载单例（2026-12-05，模块8 PDF 只读浏览）。
 *
 * 变更档：.trae/documents/20261205_模块8_PDF浏览.md（模块8-viewer 叶）。
 *
 * 结构镜像 monacoLoader.ts（懒加载单例 + 状态机 + 降级），但按 PDF 所需简化：
 * - 懒加载：本文件只在打开 PDF 时被引用（不走启动路径）；动态 import pdfjs 构建产物；
 * - 状态机：idle / loading / ready / error（语义化错误前缀 [IDE_PANEL_PDF_LOAD_FAILED]）；
 * - worker：相对路径 + ?worker&inline 静态入口（见 pdfWorkerEntry.ts 头注），成功加载
 *   后把 workerPort 接到实例；worker 构造失败（CSP 拦截 blob: 等）→ workerDegraded=true
 *   + 控制台锚行 [IDE_PANEL_PDF_WORKER_DEGRADED]，**不静默、不阻断** loader 返回
 *   （PdfViewer 显示降级横幅，仍尝试主线程渲染）。
 *
 * 测试注入：__setPdfJsImportForTest / __resetPdfLoaderForTest（避免 jsdom 下真实 pdfjs 初始化）。
 */
import type * as PdfJs from 'pdfjs-dist'

import PdfWorker from './pdfWorkerEntry?worker&inline'

export type PdfJsModule = typeof PdfJs

export interface PdfLoadState {
  status: 'idle' | 'loading' | 'ready' | 'error'
  /** 最近一次加载失败的语义化错误（[IDE_PANEL_PDF_LOAD_FAILED] + 原始原因）。 */
  error: string | null
  /** worker 构造曾失败 → 当前为主线程降级模式。 */
  workerDegraded: boolean
}

export const PDF_LOAD_FAILED_PREFIX = '[IDE_PANEL_PDF_LOAD_FAILED]'
export const PDF_WORKER_DEGRADED_PREFIX = '[IDE_PANEL_PDF_WORKER_DEGRADED]'

type ImportFn = () => Promise<PdfJsModule>

/**
 * 默认动态 import：pdfjs ESM 构建入口。
 * 静态字符串说明符使 Vite 可分析（库构建 external 正则覆盖 pdfjs-dist）。
 */
// `as string`：pdfjs-dist 的子路径构建无 .d.ts（仅主入口有 types），TS 直解会报 TS7016；
// 该断言让 TS 视作「非字面量动态 import」而放行类型，esbuild/rollup 剥离断言后仍是
// 静态可分析的字符串字面量（Vite 仍能解析、库构建 external 正则覆盖）。
const defaultImport: ImportFn = () =>
  import('pdfjs-dist/build/pdf.mjs' as string) as unknown as Promise<PdfJsModule>

let importImpl: ImportFn = defaultImport
let pdfJsPromise: Promise<PdfJsModule> | null = null
let state: PdfLoadState = { status: 'idle', error: null, workerDegraded: false }
const listeners = new Set<(state: PdfLoadState) => void>()

function setState(patch: Partial<PdfLoadState>): void {
  state = { ...state, ...patch }
  for (const listener of listeners) listener(state)
}

export function getPdfLoadState(): PdfLoadState {
  return state
}

/** 订阅加载状态（React 侧 useEffect(() => subscribePdfLoadState(setX), [])）。 */
export function subscribePdfLoadState(listener: (state: PdfLoadState) => void): () => void {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

/** 错误消息沿 cause 链拼平（包装层常把真实原因藏进 cause）。 */
function flattenErrorMessage(err: unknown): string {
  const parts: string[] = []
  let cur: unknown = err
  while (cur) {
    parts.push(cur instanceof Error ? cur.message : String(cur))
    cur = (cur as { cause?: unknown }).cause
  }
  return parts.join(' <- ') || 'unknown error'
}

/**
 * 加载 pdfjs（单例）：
 * - 已 ready/loading → 返回同一 Promise；
 * - error → 清缓存重试（打开 PDF 是用户主动动作，失败后允许重试）；
 * - 成功 → 接 workerPort（构造失败仅降级标记）；
 * - 失败 → status=error + 语义前缀，并 reject（调用方渲染错误面）。
 */
export function loadPdfJs(): Promise<PdfJsModule> {
  if (pdfJsPromise) {
    if (state.status === 'error') pdfJsPromise = null
    else return pdfJsPromise
  }
  setState({ status: 'loading', error: null })
  pdfJsPromise = (async () => {
    try {
      const pdfjs = await importImpl()
      try {
        pdfjs.GlobalWorkerOptions.workerPort = new PdfWorker()
      } catch (err) {
        // worker 降级：标记 + 锚行，不阻断（pdfjs 内部回退主线程解析）
        setState({ workerDegraded: true })
        console.error(PDF_WORKER_DEGRADED_PREFIX, err)
      }
      setState({ status: 'ready', error: null })
      return pdfjs
    } catch (err) {
      const message = flattenErrorMessage(err)
      setState({ status: 'error', error: `${PDF_LOAD_FAILED_PREFIX} ${message}` })
      console.error(PDF_LOAD_FAILED_PREFIX, err)
      throw err
    }
  })()
  return pdfJsPromise
}

/** 测试注入：替换 pdfjs import 实现（null = 恢复默认）。 */
export function __setPdfJsImportForTest(fn: ImportFn | null): void {
  importImpl = fn ?? defaultImport
}

/** 测试复位：清缓存 / 状态 / 订阅 / 注入。生产不调用。 */
export function __resetPdfLoaderForTest(): void {
  pdfJsPromise = null
  state = { status: 'idle', error: null, workerDegraded: false }
  importImpl = defaultImport
  listeners.clear()
}
