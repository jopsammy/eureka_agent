/**
 * watcherPlatform.ts——引擎侧路径形态的平台单点接缝（win32 vs posix）。
 *
 * 背景：@parcel/watcher 的路径词法形态按平台不同——
 *  - win32：入引擎 root 走 `\\?\` 扩展长度前缀 + 反斜杠（V1② 口径；G-3a 前置实证
 *    ignorepaths_longpath_report.json：ignorePaths 条目必须与订阅 root 同形带前缀，
 *    否则 C++ 前缀比较永不命中，过滤静默失效）；分隔符 = 反斜杠；出引擎先剥前缀。
 *  - 非 win32（darwin / linux）：无扩展长度前缀概念；词法形态 = 正斜杠绝对路径；
 *    分隔符 = 正斜杠；无前缀可剥。
 *
 * 本文件是「平台路径假设」的唯一接缝：Linux/macOS 适配者只需审视本文件与
 * backendPin.ts，不用逐处翻 Windows 假设（防打地鼠）。
 *
 * ⚠️ 已知未闭合偏差登记（posix 大小写敏感）：posix 分支沿用 shared/pathNorm.ts 的
 * normalizePath——它含 toLowerCase()（Windows NTFS 大小写不敏感口径）。POSIX 文件系统
 * 大小写敏感，小写化会改变真实路径（如 '/Users/Foo' → '/users/foo'）。本接缝**不**
 * 改 normalizePath 的既有语义（会破坏大量既有断言与契约口径）；posix 下的
 * 大小写敏感偏差是**已知未闭合项**，留待 Linux/macOS 适配支线在 pathNorm 层统一裁决。
 */
import {
  normalizePath,
  stripExtendedPathPrefix,
  toExtendedPathPrefixed
} from '../../shared/pathNorm'

/** 平台判定（本接缝唯一分支点）。 */
function isWin32(platform: string): boolean {
  return platform === 'win32'
}

/**
 * 入引擎 root 路径。
 * - win32：`toExtendedPathPrefixed`（`\\?\` 前缀 + 反斜杠；与改前逐字一致，不做大小写改写）。
 * - 非 win32：只做 `normalizePath`（正斜杠、无前缀、小写——小写化见文件头已知偏差登记）。
 */
export function toEngineRootPath(p: string, platform: string = process.platform): string {
  if (isWin32(platform)) return toExtendedPathPrefixed(p)
  return normalizePath(p)
}

/**
 * 出引擎路径（事件路径 → 契约归一形态）。
 * - win32：`normalizePath(stripExtendedPathPrefix(p))`（V1②「出引擎无前缀」原组合逐字保留）。
 * - 非 win32：无前缀可剥，直接 `normalizePath(p)`。
 */
export function stripEngineRootPath(p: string, platform: string = process.platform): string {
  if (isWin32(platform)) return normalizePath(stripExtendedPathPrefix(p))
  return normalizePath(p)
}

/**
 * 引擎级路径拼接（ignorePaths 条目 = 「引擎形态 root + 分隔符 + 目录名」）。
 * - win32：反斜杠分隔（与改前 engineIgnorePaths 模板 `${prefixedDir}\\${name}` 逐字一致）。
 * - 非 win32：正斜杠分隔。
 */
export function joinEnginePath(dir: string, name: string, platform: string = process.platform): string {
  return isWin32(platform) ? `${dir}\\${name}` : `${dir}/${name}`
}
