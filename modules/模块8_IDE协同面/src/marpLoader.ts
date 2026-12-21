/**
 * Marp 渲染器惰性加载（动态 import + 单例 + render 串行化）。
 *
 * 变更档：.trae/documents/20261207_模块8_Marp预览.md（模块8-20261207-01）。
 *
 * 设计：
 * - `@marp-team/marp-core` 体积大（~4.7MB 动态 chunk），**不得静态 import 进主包**；
 *   首次打开 Marp 文件才经 `import()` 拉取；
 * - Marp 实例缓存复用（render 幂等，可多次复用）；
 * - render 经 Promise 链串行化，避免并发重入；
 * - 加载失败暴露 error 状态 + `retryMarpLoad()`。
 */

import { stripEmbeddedTags } from './marpAssets'

export type MarpLoadStatus = 'idle' | 'loading' | 'ready' | 'error'

export interface MarpLoadState {
  status: MarpLoadStatus
  error: string | null
}

interface MarpRenderResult {
  html: string[] | string
  css?: string
  comments?: unknown
}

interface MarpInstanceLike {
  render(markdown: string, options: { htmlAsArray: boolean }): MarpRenderResult
}

export interface MarpRenderOutput {
  pages: string[]
  css: string
}

let marpInstance: MarpInstanceLike | null = null
let loadPromise: Promise<MarpInstanceLike> | null = null
let loadState: MarpLoadState = { status: 'idle', error: null }
const listeners = new Set<() => void>()
/** render 串行链（并发调用排队，不重入同一实例）。 */
let renderChain: Promise<unknown> = Promise.resolve()

function emit(patch: Partial<MarpLoadState>): void {
  loadState = { ...loadState, ...patch }
  for (const listener of listeners) listener()
}

function errorMessage(err: unknown): string {
  return err instanceof Error ? err.message : String(err)
}

export function getMarpLoadState(): MarpLoadState {
  return loadState
}

export function subscribeMarpLoadState(listener: () => void): () => void {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

/** 惰性加载 Marp 实例（单例；失败后 loadPromise 置空以允许重试）。 */
export async function loadMarp(): Promise<MarpInstanceLike> {
  if (marpInstance) return marpInstance
  if (!loadPromise) {
    emit({ status: 'loading', error: null })
    loadPromise = import('@marp-team/marp-core')
      .then((mod) => {
        const bag = mod as {
          Marp?: new (options?: Record<string, unknown>) => MarpInstanceLike
          default?: { Marp?: new (options?: Record<string, unknown>) => MarpInstanceLike }
        }
        const Ctor = bag.Marp ?? bag.default?.Marp
        if (!Ctor) throw new Error('@marp-team/marp-core 未导出 Marp')
        const instance = new Ctor({ inlineSVG: false })
        marpInstance = instance
        emit({ status: 'ready', error: null })
        return instance
      })
      .catch((err) => {
        loadPromise = null
        emit({ status: 'error', error: errorMessage(err) })
        throw err
      })
  }
  return loadPromise
}

/** 显式重试（清空失败态并重新加载）。 */
export function retryMarpLoad(): Promise<MarpInstanceLike> {
  marpInstance = null
  loadPromise = null
  emit({ status: 'idle', error: null })
  return loadMarp()
}

/**
 * 渲染 Marp markdown → 每页 section HTML 数组 + 主题 CSS。
 * 页片段统一剥离 marp-core 注入的 `<script>` / `<style>`。
 */
export async function renderMarp(markdown: string): Promise<MarpRenderOutput> {
  const marp = await loadMarp()
  const run = renderChain.then(() => {
    const result = marp.render(markdown, { htmlAsArray: true })
    const html = Array.isArray(result.html) ? result.html : [result.html]
    return {
      pages: html.map((page) => stripEmbeddedTags(String(page))),
      css: result.css ?? ''
    }
  })
  renderChain = run.then(
    () => undefined,
    () => undefined
  )
  return run
}

/** 测试隔离（生产不调用）。 */
export function __resetMarpLoaderForTest(): void {
  marpInstance = null
  loadPromise = null
  renderChain = Promise.resolve()
  loadState = { status: 'idle', error: null }
  listeners.clear()
}
