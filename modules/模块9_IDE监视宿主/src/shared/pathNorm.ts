/**
 * pathNorm.ts——路径归一单点（增强C §C2.2「吸收 E-C2 散落三处」）。
 *
 * 口径 = sandbox/f7_baseline_probe/probe.js L52 同款的**形态因子**版本：
 *   - Windows 形态（盘符 `X:` 或 UNC `\\` / `//` 开头）：反斜杠→`/` + 小写化
 *     （NTFS 默认大小写不敏感）；
 *   - 其余（POSIX 绝对或相对路径）：只做分隔符/斜杠归一，**保留大小写**
 *     （POSIX 文件系统大小写敏感；2026-12-29 Linux 移植裁定）。
 * 形态因子只看字符串形状（不读 process / 平台 API，保持 shared/ 零 Node 特有 API 纪律）。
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
  // 显式形态因子（2026-12-29 review #43）：不再用「是否 '/' 开头」猜平台——
  //   Windows 形态 = 盘符 `X:` / UNC（`\\` 或正斜杠 `//` 开头）→ 小写归一；
  //   其余（POSIX 绝对或相对路径）→ 保留大小写（POSIX 文件系统大小写敏感）。
  //   //server/share、\\server\share 都按 UNC 处理（小写），不再误进保留大小写分支。
  const windowsShaped = /^[A-Za-z]:/.test(p) || p.startsWith('\\\\') || p.startsWith('//')
  let out = p.replace(/\\/g, '/')
  // 折叠重复斜杠（UNC 前导 '//' 已由形态因子归类，折叠后统一 '/server/share'）
  out = out.replace(/\/{2,}/g, '/')
  // 去尾部斜杠（盘符根 'C:/' 例外：剥到 drive-letter 根即停，不得剥成 'C:'）
  while (out.length > 1 && out.endsWith('/')) {
    const next = out.slice(0, -1)
    if (/^[A-Za-z]:$/.test(next)) break
    out = next
  }
  return windowsShaped ? out.toLowerCase() : out
}

/** path 是否位于 root 之下（含等于 root 本身）。两者都先归一。
 *  根 `'/'` 边界（review #43）：`r + '/'` 会拼成 `'//'` → 永远 false；统一用前缀 `r === '/' ? '/' : r + '/'`。 */
export function isUnderRoot(root: string, path: string): boolean {
  const r = normalizePath(root)
  const p = normalizePath(path)
  if (p === r) return true
  const prefix = r === '/' ? '/' : r + '/'
  return p.startsWith(prefix)
}

/**
 * path 相对 root 的相对段（'/' 分隔，小写归一后截取）；不在 root 下返回 null。
 * 契约 FingerprintEntry.path 语义 = 「相对所属 root 的绝对路径」的归一载体。
 */
export function relativeToRoot(root: string, path: string): string | null {
  const r = normalizePath(root)
  const p = normalizePath(path)
  if (p === r) return ''
  const prefix = r === '/' ? '/' : r + '/'
  if (!p.startsWith(prefix)) return null
  return p.slice(prefix.length)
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
