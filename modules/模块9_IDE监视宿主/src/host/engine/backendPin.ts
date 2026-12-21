/**
 * backendPin.ts——@parcel/watcher backend 参数钉死单点。
 *
 * 依据（增强B N-10 / S-B6 源码实证）：Backend.cc getBackend 对 backend=="default"
 * 先于 Windows 段检查 WatchmanBackend::checkAvailable——不显式传 'windows'，
 * 装有 Watchman 的开发/用户机器会走 Watchman（issue #168：Windows 上 subscribe
 * 挂起；#155：弹控制台窗口）。这是配置项不是兜底，钉死即消灭。
 *
 * 纪律：引擎封装（G-3a parcelEngineAdapter / fsWatchAdapter 选型处）必须消费
 * 本常量，禁止字面量直写；断言见 src/host/__tests__/backendPin.test.ts 与
 * sandbox Watchman PATH 污染用例（G-1b）。
 */
export const WATCHER_BACKEND = 'windows' as const

export type WatcherBackend = typeof WATCHER_BACKEND
