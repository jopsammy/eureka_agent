/**
 * backendPin.ts——@parcel/watcher backend 参数钉死单点（按平台选值）。
 *
 * 依据（增强B N-10 / S-B6 源码实证）：Backend.cc getBackend 对 backend=="default"
 * 先于 Windows 段检查 WatchmanBackend::checkAvailable——不显式传 'windows'，
 * 装有 Watchman 的开发/用户机器会走 Watchman（issue #168：Windows 上 subscribe
 * 挂起；#155：弹控制台窗口）。这是配置项不是兜底，钉死即消灭。
 *
 * 跨平台依据（2026-12-23 平台化，单点接缝）：@parcel/watcher 的 backend 取值按平台——
 *   win32  → 'windows'   （上段 N-10 依据：显式传 'windows' 避免走 Watchman 挂起）
 *   darwin → 'fs-events' （macOS FSEvents 原生事件源）
 *   linux  → 'inotify'   （Linux inotify 原生事件源）
 *   未知平台 → 回落 'inotify'（POSIX 通用事件源；**不回落 'default'**——'default'
 *              会触发 Watchman 检查，等价于把平台假设重新交给环境，违反钉死纪律）
 *
 * 纪律：引擎封装（G-3a parcelEngineAdapter / fsWatchAdapter 选型处）必须消费
 * resolveWatcherBackend()（或等价的 WATCHER_BACKEND 常量），禁止字面量直写；
 * 断言见 src/host/__tests__/backendPin.test.ts 与 sandbox Watchman PATH 污染用例（G-1b）。
 */

/** 平台 → @parcel/watcher backend 取值表（平台化单一真相源）。 */
export const WATCHER_BACKEND_BY_PLATFORM = {
  win32: 'windows',
  darwin: 'fs-events',
  linux: 'inotify'
} as const

/** backend 取值联合（表值推导，非手写字面量联合）。 */
export type WatcherBackend = (typeof WATCHER_BACKEND_BY_PLATFORM)[keyof typeof WATCHER_BACKEND_BY_PLATFORM]

/** 未知平台回落值：POSIX 通用事件源（不回落 'default'——它会触发 Watchman 检查）。 */
const FALLBACK_WATCHER_BACKEND: WatcherBackend = 'inotify'

/**
 * 按平台解析 @parcel/watcher backend（单点解析函数）。
 * 未知平台回落 'inotify'（见 FALLBACK_WATCHER_BACKEND 注释）。
 */
export function resolveWatcherBackend(platform: string = process.platform): WatcherBackend {
  const table: Readonly<Record<string, WatcherBackend | undefined>> = WATCHER_BACKEND_BY_PLATFORM
  return table[platform] ?? FALLBACK_WATCHER_BACKEND
}

/** 旧导出名（兼容既有导入）：当前运行平台的解析结果。 */
export const WATCHER_BACKEND: WatcherBackend = resolveWatcherBackend()
