/**
 * HTML 预览 —— file:// URL 生成（纯函数，零依赖）。
 *
 * 变更档：.trae/documents/20261205_模块8_HTML预览.md（模块8-20261205-01）。
 * 口径（人类裁决 2026-12-05）：内容源 = 磁盘文件直接加载（iframe src 指向 file://
 * 绝对路径）。本函数只做「绝对路径 → file URL」的确定性转换，不做任何 IO / 安全裁决。
 *
 * 规则：
 * - Windows 盘符绝对路径 `D:\a\b.html` → `file:///D:/a/b.html`：反斜杠转正斜杠；
 *   **盘符段（`D:`）保持原样不编码**（否则 `D%3A` 错误）；
 * - 逐段 `encodeURIComponent` 编码空格 / 中文 / `#` / `?` 等特殊字符；
 * - POSIX 绝对路径 `/a/b` → `file:///a/b`；
 * - 非绝对路径（相对 / 盘相对 `D:a`）/ 空路径 → `null`（调用侧降级：不渲染 iframe）。
 */

/** 逐段编码并拼接（丢空段——处理首尾/重复分隔符）。 */
function encodeSegments(segments: string[]): string {
  return segments
    .filter((segment) => segment.length > 0)
    .map((segment) => encodeURIComponent(segment))
    .join('/')
}

export function toFileUrl(path: string): string | null {
  if (!path) return null
  // Windows 盘符绝对路径：字母 + 冒号 + 分隔符（`\` 或 `/`）
  const winAbsolute = /^([a-zA-Z]):[\\/]/.exec(path)
  if (winAbsolute) {
    const drive = winAbsolute[1]
    const rest = path.slice(2) // 从盘符后的分隔符开始
    const encoded = encodeSegments(rest.split(/[\\/]/))
    return `file:///${drive}:/${encoded}`
  }
  // POSIX 绝对路径
  if (path.startsWith('/')) {
    const encoded = encodeSegments(path.split('/'))
    return `file:///${encoded}`
  }
  // 相对 / 盘相对 / 空 → 不可确定 —— 调用侧降级
  return null
}
