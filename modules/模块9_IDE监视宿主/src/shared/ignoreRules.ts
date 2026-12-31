/**
 * ignoreRules.ts——ignore 语义唯一真相源（增强C §C2.2：消灭 E-C3 watcher 过滤
 * 寄生 treeList 内部常量；treeList 反向消费本文件 = C-越4，后续任务落地）。
 *
 * 双形态（schema ConfigPayload.ignoreMode）：
 * - cpp-glob      = glob 清单下传引擎 C++ 层过滤（事件分发前求值）；
 * - js-early-exit = no-glob 退路：subscribe 不传 glob，过滤下沉子进程 JS 线程
 *                   早退——本文件 matcher 即该形态的 O(1) 段集实现（E1.4 翻车点②）。
 *
 * 清单真相源 = host_protocol.schema.json ConfigPayload.ignoreGlobs default（8 条），
 * 本文件为其 TS 投影（协议下发优先，本常量为缺省）。
 */

/** 默认 ignore glob 清单 8 条——逐字对齐 schema default：
 *  T13 TREE_IGNORED_DIRS 七条 name glob + '**\/*.asar'（E1.4 清单追加）。
 *  【约束】禁用否定式 '!' 前缀（issue #174：negated ignore 使 watcher 完全失效）。 */
export const DEFAULT_IGNORE_GLOBS: readonly string[] = [
  '**/node_modules/**',
  '**/.git/**',
  '**/dist/**',
  '**/build/**',
  '**/out/**',
  '**/coverage/**',
  '**/.next/**',
  '**/*.asar'
] as const

/**
 * no-glob 早退 matcher 的 O(1) 目录名段集——DEFAULT_IGNORE_GLOBS 中 7 条
 * 目录型 glob 的段名投影（'**\/X\/**' → 段名 X）。修改 DEFAULT_IGNORE_GLOBS
 * 目录型条目时必须同步本集合（契约测试对账钉死）。
 */
export const IGNORE_DIR_NAMES: ReadonlySet<string> = new Set([
  'node_modules',
  '.git',
  'dist',
  'build',
  'out',
  'coverage',
  '.next'
])

/** '**\/*.asar' 的后缀投影（文件型 glob 无法段集化，走后缀判定）。 */
export const IGNORE_FILE_SUFFIXES: readonly string[] = ['.asar'] as const

/**
 * no-glob 早退 matcher：归一化路径按 '/' 切段，目录名段集 O(1) 命中
 * 或文件后缀命中即忽略。
 *
 * 大小写（2026-12-29 review #43）：早退比较**大小写敏感**（段集 / 后缀均全小写常量）。
 * - Windows 形态路径经 pathNorm.normalizePath 已小写归一 → 等价大小写不敏感；
 * - POSIX 路径（normalizePath 保留大小写）→ 与 cpp-glob 参考（picomatch，大小写敏感）
 *   同口径：`Node_Modules` / `App.ASAR` 这类大小写变体**不**命中早退（N-7 parity 保持）。
 */
export function shouldIgnoreEarlyExit(normalizedPath: string): boolean {
  const segments = normalizedPath.split('/')
  for (const seg of segments) {
    if (IGNORE_DIR_NAMES.has(seg)) return true
  }
  const last = segments[segments.length - 1]
  for (const suffix of IGNORE_FILE_SUFFIXES) {
    if (last.endsWith(suffix)) return true
  }
  return false
}

/**
 * glob 清单合规校验：禁用否定式 '!' 前缀（issue #174 翻车点——negated ignore
 * 使 watcher 完全失效，schema ConfigPayload.ignoreGlobs 描述明列此约束）。
 * 返回首个违规条目；全部合法返回 null。
 */
export function findNegatedGlob(globs: readonly string[]): string | null {
  for (const g of globs) {
    if (g.startsWith('!')) return g
  }
  return null
}
