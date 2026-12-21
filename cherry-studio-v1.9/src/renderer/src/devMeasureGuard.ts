/**
 * dev-only 有界缓冲守卫（2026-09-14，renderer OOM 收口）。
 *
 * 背景（变更文档 `.trae/documents/20260914_模块0_OOM消融测量方法修复.md` §5.2/§6）：
 * React 19 **development** 构建为**每一次组件渲染**发一条 `performance.measure`，其
 * `detail.devtools.properties` 携带 props/state 差分对象（`addObjectDiffToProperties`
 * 递归计算、按引用扣住对象图）；user-timing 缓冲区**无上限、无人清理**。IDE 面板
 * 展开期实测 ~345 条/s ⇒ 堆以 ~30MB/s 涨到 V8 上限（4GB）⇒ Chromium 判 `reason:oom`
 * 杀渲染进程。生产构建不含该埋点（react-dom-client.production.js 中 0 处），故本守卫
 * **只在 dev 生效、不进生产包**。
 *
 * 「界」的标定依据（三条：量化 / 可复算 / 留余量 —— 见变更文档 §6.2）：
 * - 单条目留存 ≈ 26 KB：实测 (清空前堆 2,716MB − 清空+GC 后 171MB) ÷ 98,028 条；
 * - MAX_MEASURE_ENTRIES = 8,000 ⇒ 最坏留存 ≈ 208MB（V8 上限的 5%）；
 *   按最坏速率 373 条/s 折合保留窗口 ≈ 21s（够一次 DevTools 取样）；
 * - CHECK_INTERVAL_MS = 5,000 ⇒ 相对 21s 窗口留 4 次采样余量（最坏瞬时 ≈9,700 条 ≈252MB）；
 * - MAX_HEAP_MB = 1,536 为兜底：覆盖「单条 detail 远大于均值」的尾部情形。
 *
 * 纪律：① 不静默——每次清理 `console.warn` 留痕；② 不掩盖——只清 measure，不动其他堆
 * 占用（真泄漏仍会把堆涨到 OOM，不会被本守卫藏住）；③ 不越权——阈值是清理触发线，
 * 不承担任何功能正确性判断。
 *
 * 回滚：删本文件 + `entryPoint.tsx` 中 import/调用两行（纯新增，无既有行修改）。
 */

/** 主触发：measure 条目数上限（标定见文件头，≈208MB 留存）。 */
export const MAX_MEASURE_ENTRIES = 8000
/** 副触发（兜底）：堆占用上限（MB）。 */
export const MAX_HEAP_MB = 1536
/** 检查周期（ms）：相对 21s 保留窗口留 4 次采样余量。 */
export const CHECK_INTERVAL_MS = 5000

interface PerformanceWithMemory extends Performance {
  memory?: { usedJSHeapSize?: number }
}

/** 装守卫（幂等）。仅在 dev 构建由 entryPoint 调用。 */
export function installDevMeasureGuard(): void {
  const perf = performance as PerformanceWithMemory
  // 无 user-timing 能力时 React 本就不埋点，守卫无需存在（与 React 同款能力探测）
  if (typeof perf?.measure !== 'function' || typeof perf?.clearMeasures !== 'function') return

  const tick = (): void => {
    try {
      const entries = perf.getEntriesByType('measure')
      const usedBytes = perf.memory?.usedJSHeapSize
      const heapMB = typeof usedBytes === 'number' ? usedBytes / 1048576 : undefined
      const overEntries = entries.length > MAX_MEASURE_ENTRIES
      const overHeap = typeof heapMB === 'number' && heapMB > MAX_HEAP_MB
      if (!overEntries && !overHeap) return
      const count = entries.length
      perf.clearMeasures()
      // 不静默：保留审计线索（何时清、清了多少、因哪个触发）
      console.warn(
        `[oom-guard] cleared ${count} measures (heap ${heapMB === undefined ? 'n/a' : Math.round(heapMB)}MB; trigger=${
          overEntries ? 'entries' : 'heap'
        })`
      )
    } catch {
      // 守卫自身绝不干扰运行
    }
  }

  window.setInterval(tick, CHECK_INTERVAL_MS)
}
