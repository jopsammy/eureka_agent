/**
 * 图片文件浏览 —— 扩展名判定（纯函数，零依赖）。
 *
 * 变更档：.trae/documents/20261205_模块8_IDE浏览图片.md（模块8-20261205-02）。
 * 口径：编辑器面打开图片文件时直接渲染 `<img>`（file:// 路线，复用 htmlPreviewUrl.toFileUrl），
 * 而非把二进制当文本交给 Monaco。本函数只做「路径 → 是否图片」的确定性判定，不做 IO。
 *
 * 规则：
 * - 扩展名集合 png/jpg/jpeg/gif/webp/bmp/ico/avif/apng/svg（大小写不敏感）；
 * - 先去掉 path 的 `?` / `#` 查询后缀，再取最后一段（分隔符 `\` 或 `/`）的扩展名；
 * - 空路径 / 无扩展名 / 点结尾 / 目录形（末段像目录）→ false。
 */

const IMAGE_EXTENSIONS = new Set([
  'png',
  'jpg',
  'jpeg',
  'gif',
  'webp',
  'bmp',
  'ico',
  'avif',
  'apng',
  'svg'
])

export function isImageFilePath(path: string): boolean {
  if (!path) return false
  // 去掉查询串 / 锚点后缀（`?` 或 `#` 之后全部丢弃）
  const cleaned = path.split(/[?#]/)[0]
  if (!cleaned) return false
  const lastSep = Math.max(cleaned.lastIndexOf('/'), cleaned.lastIndexOf('\\'))
  const base = cleaned.slice(lastSep + 1)
  const dot = base.lastIndexOf('.')
  // `dot <= 0`：无点 / 点结尾 / 以点开头的隐藏文件（无有效扩展名）
  if (dot <= 0) return false
  const ext = base.slice(dot + 1).toLowerCase()
  if (!ext) return false
  return IMAGE_EXTENSIONS.has(ext)
}
