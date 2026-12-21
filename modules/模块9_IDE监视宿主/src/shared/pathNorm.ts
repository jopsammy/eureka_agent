/**
 * pathNorm.ts——路径归一单点（增强C §C2.2「吸收 E-C2 散落三处」）。
 *
 * 口径 = sandbox/f7_baseline_probe/probe.js L52 同款：
 *   norm(p) = p 的反斜杠统一为 '/' + toLowerCase()
 * probe.js 另有 path.resolve 绝对化步骤——那是 Node path API，shared/ 零 Node
 * 特有 API 纪律下不落本文件；调用方须保证传入已是绝对路径（契约 RootPath 即
 * 「监听 root 绝对路径，'/' 分隔」）。
 *
 * Windows 口径说明：大小写不敏感（NTFS 默认），故 lower 归一；CJK 长路径安全——
 * 纯字符串操作，不经任何 fs/路径 API，无 MAX_PATH 触雷面。
 */

/**
 * 归一：反斜杠→正斜杠、折叠重复斜杠、去尾部斜杠、小写化。
 * 幂等：normalizePath(normalizePath(p)) === normalizePath(p)。
 */
export function normalizePath(p: string): string {
  let out = p.replace(/\\/g, '/')
  // 折叠重复斜杠（保留 UNC 前导 '//' 语义不在本工程范围——契约口径为本地绝对路径）
  out = out.replace(/\/{2,}/g, '/')
  // 去尾部斜杠（盘符根 'C:/' 例外：剥到 drive-letter 根即停，不得剥成 'C:'）
  while (out.length > 1 && out.endsWith('/')) {
    const next = out.slice(0, -1)
    if (/^[A-Za-z]:$/.test(next)) break
    out = next
  }
  return out.toLowerCase()
}

/** path 是否位于 root 之下（含等于 root 本身）。两者都先归一。 */
export function isUnderRoot(root: string, path: string): boolean {
  const r = normalizePath(root)
  const p = normalizePath(path)
  return p === r || p.startsWith(r + '/')
}

/**
 * path 相对 root 的相对段（'/' 分隔，小写归一后截取）；不在 root 下返回 null。
 * 契约 FingerprintEntry.path 语义 = 「相对所属 root 的绝对路径」的归一载体。
 */
export function relativeToRoot(root: string, path: string): string | null {
  const r = normalizePath(root)
  const p = normalizePath(path)
  if (p === r) return ''
  if (!p.startsWith(r + '/')) return null
  return p.slice(r.length + 1)
}

// ---------------------------------------------------------------------------
// Windows 扩展长度路径前缀（'\\?\'）——路线 a 消缺的纯字符串载体（G-3a）。
// 入引擎：toExtendedPathPrefixed（订阅 root 与 ignorePaths 条目同形带前缀——
//   G-3a 前置实证 ignorepaths_longpath_report.json：ignorePaths 条目不带前缀
//   则 C++ 前缀比较永不命中，过滤静默失效）；
// 出引擎：stripExtendedPathPrefix + normalizePath（事件路径剥前缀归一）。
// 纯字符串操作，不经任何 fs/路径 API，无 MAX_PATH 触雷面。
// ---------------------------------------------------------------------------

/** 是否已携 '\\?\' 扩展前缀（含 UNC 形态 '\\?\UNC\'）。 */
export function hasExtendedPathPrefix(p: string): boolean {
  return p.startsWith('\\\\?\\')
}

/**
 * 剥 '\\?\' 扩展前缀（幂等）。'\\?\UNC\server\share' → '\\server\share'。
 * 输出仍为反斜杠/原样形态——归一化（小写/'/' 化）由 normalizePath 承担，
 * 典型用法：normalizePath(stripExtendedPathPrefix(eventPath))。
 */
export function stripExtendedPathPrefix(p: string): string {
  if (p.startsWith('\\\\?\\UNC\\')) return '\\\\' + p.slice('\\\\?\\UNC\\'.length)
  if (p.startsWith('\\\\?\\')) return p.slice('\\\\?\\'.length)
  return p
}

/**
 * 加 '\\?\' 扩展前缀（幂等；输入先统一为反斜杠形态——Win32 扩展前缀路径的
 * 规范形态只认反斜杠）。约定输入为本地绝对路径（契约 RootPath 口径）。
 */
export function toExtendedPathPrefixed(p: string): string {
  if (hasExtendedPathPrefix(p)) return p
  const bs = p.replace(/\//g, '\\')
  if (bs.startsWith('\\\\')) {
    // UNC \\server\share → \\?\UNC\server\share
    return '\\\\?\\UNC\\' + bs.slice(2)
  }
  return '\\\\?\\' + bs
}
