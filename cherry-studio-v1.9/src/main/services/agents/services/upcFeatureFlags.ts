/**
 * T9-B.4 UPC 主进程侧 feature flag（fail-open 双轨闸）。
 *
 * 先例登记：settings/featureFlags 既有机制全仓不存在（grep 零命中），
 * 本模块为最小新建（变更档 20260927_模块0_UPC双路接入与rekey.md §二）。
 *
 * 语义：默认 ON；`off` 时历史构造器 kernelMessagesToPersisted 全部走 legacy
 * 派生公式（行为恒等于现状，A-3c 历史腿 diff=0 判据）。
 * 运行时回滚：环境变量 `CHERRY_UPC_PROJECTION=off`。
 */
let override: boolean | null = null

export function isUpcHistoryProjectionEnabled(): boolean {
  if (override !== null) return override
  if (typeof process !== 'undefined' && process.env?.CHERRY_UPC_PROJECTION === 'off') return false
  return true
}

/** 测试/运行时回滚用：显式设置开关；传 null 恢复默认解析。 */
export function setUpcHistoryProjectionEnabled(value: boolean | null): void {
  override = value
}
