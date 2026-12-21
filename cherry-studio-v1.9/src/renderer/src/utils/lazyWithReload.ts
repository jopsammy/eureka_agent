/**
 * lazyWithReload —— 懒加载零自愈缺陷修复（f13 T9-A.4 / E2 结构因 b）。
 *
 * 背景：dev 期 dep chunk 504 / 网络抖动 / HMR 换代时，`React.lazy(() => import(...))`
 * 的 dynamic import 直接 reject，表面化为 ErrorBoundary 报错，无自愈（E2 取证坐实，
 * 见 .trae/documents/f13-infra-sweep/evidence/T9A/ 与 test_reports/f13_t9a_forensics.md）。
 *
 * 机制（一次性自动 reload，sessionStorage 防死循环）：
 * 1. 加载失败且本路由未 reload 过 → 置 `lazy-reload:<key>` 标记 + window.location.reload()，
 *    factory promise 保持 pending（页面即将卸载，避免卸载前 ErrorBoundary 闪现）。
 * 2. reload 后再次失败（标记已在）→ 不再 reload，抛出含路由名与原始原因的可读错误，
 *    落 ErrorBoundary（DefaultFallback 经 formatErrorMessage 呈现）。
 * 3. 加载成功 → 清除标记，下一轮失败可重新获得一次自愈机会。
 */
import type { ComponentType, LazyExoticComponent } from 'react'
import { lazy } from 'react'

export const RELOAD_FLAG_PREFIX = 'lazy-reload:'

type ModuleFactory<T extends ComponentType<any>> = () => Promise<{ default: T }>

function hasReloadedFlag(key: string): boolean {
  try {
    return window.sessionStorage.getItem(RELOAD_FLAG_PREFIX + key) === '1'
  } catch {
    return false
  }
}

function setReloadedFlag(key: string): void {
  try {
    window.sessionStorage.setItem(RELOAD_FLAG_PREFIX + key, '1')
  } catch {
    // sessionStorage 不可用（隐私模式等）→ 放弃自愈，直接落 ErrorBoundary
  }
}

function clearReloadedFlag(key: string): void {
  try {
    window.sessionStorage.removeItem(RELOAD_FLAG_PREFIX + key)
  } catch {
    // 同上，静默降级
  }
}

/**
 * 将 dynamic import factory 包装为「失败时一次性自动 reload」的 factory。
 * reload 参数可注入（测试用），默认 window.location.reload。
 */
export function createReloadableFactory<T extends ComponentType<any>>(
  factory: ModuleFactory<T>,
  key: string,
  reload: () => void = () => window.location.reload()
): ModuleFactory<T> {
  return async () => {
    try {
      const module = await factory()
      clearReloadedFlag(key)
      return module
    } catch (error) {
      if (!hasReloadedFlag(key)) {
        setReloadedFlag(key)
        reload()
        // 页面即将卸载：保持 pending，避免 ErrorBoundary 在卸载前闪现
        return new Promise<{ default: T }>(() => {})
      }
      const reason = error instanceof Error ? error.message : String(error)
      const enriched = new Error(
        `页面「${key}」加载失败：已自动刷新一次仍未恢复（${reason}）。请检查网络连接，或重启应用后再试。`
      )
      ;(enriched as Error & { cause?: unknown }).cause = error
      throw enriched
    }
  }
}

/**
 * React.lazy 的直接替代品：懒加载失败时一次性自动 reload（同路由仅一次）。
 * key 为该懒加载点的稳定标识（一路由一键，sessionStorage 标记隔离）。
 */
export function lazyWithReload<T extends ComponentType<any>>(
  factory: ModuleFactory<T>,
  key: string
): LazyExoticComponent<T> {
  return lazy(createReloadableFactory(factory, key))
}
