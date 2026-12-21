/**
 * PDF 浏览纯函数数学（2026-12-05）。
 *
 * 变更档：.trae/documents/20261205_模块8_PDF浏览.md（模块8-viewer 叶）。
 * 口径：PdfViewer 组件与测试**同源消费**本文件的判定/缩放/适配宽度/页码数学，
 * 保证「页面怎么算」只有一处真相。零依赖、零 IO、零 DOM。
 */

/** PDF 扩展名集合（大小写不敏感）。 */
const PDF_EXTENSIONS = new Set(['pdf'])

/** 缩放上下限与默认值（同源消费：组件按钮 + 测试断言）。 */
export const PDF_ZOOM_MIN = 0.25
export const PDF_ZOOM_MAX = 4
export const PDF_ZOOM_STEP = 0.25
export const PDF_DEFAULT_ZOOM = 1

/** 缩放到 4 位小数（消除浮点步进噪声，如 0.30000000000000004）。 */
function round4(value: number): number {
  return Math.round(value * 10000) / 10000
}

/**
 * 路径是否 PDF（纯函数）：与 imagePreview 判定同构。
 * - 先去掉 `?` / `#` 查询后缀，再取最后一段（分隔符 `\` 或 `/`）的扩展名；
 * - 空路径 / 无扩展名 / 点结尾 / 目录形 → false；`.pdf` 大小写不敏感。
 */
export function isPdfFilePath(path: string): boolean {
  if (!path) return false
  const cleaned = path.split(/[?#]/)[0]
  if (!cleaned) return false
  const lastSep = Math.max(cleaned.lastIndexOf('/'), cleaned.lastIndexOf('\\'))
  const base = cleaned.slice(lastSep + 1)
  const dot = base.lastIndexOf('.')
  if (dot <= 0) return false
  const ext = base.slice(dot + 1).toLowerCase()
  if (!ext) return false
  return PDF_EXTENSIONS.has(ext)
}

/** 缩放到 [min,max]；NaN / 非有限回落默认（防渲染尺寸变 NaN）。 */
export function clampPdfZoom(zoom: number, min = PDF_ZOOM_MIN, max = PDF_ZOOM_MAX): number {
  if (!Number.isFinite(zoom)) return PDF_DEFAULT_ZOOM
  return Math.min(max, Math.max(min, zoom))
}

/** 放大一档（clamp 到上限）。 */
export function zoomIn(zoom: number): number {
  return clampPdfZoom(round4(clampPdfZoom(zoom) + PDF_ZOOM_STEP))
}

/** 缩小一档（clamp 到下限）。 */
export function zoomOut(zoom: number): number {
  return clampPdfZoom(round4(clampPdfZoom(zoom) - PDF_ZOOM_STEP))
}

/**
 * 适配宽度：scale = 容器宽 / 页宽。
 * 除零/非法输入（容器或页宽 <= 0、NaN）→ 回落默认，绝不产生 Infinity/NaN；
 * 极端比例被 [min,max] 夹取。
 */
export function fitWidthScale(containerWidth: number, pageWidth: number): number {
  if (!Number.isFinite(containerWidth) || !Number.isFinite(pageWidth)) return PDF_DEFAULT_ZOOM
  if (containerWidth <= 0 || pageWidth <= 0) return PDF_DEFAULT_ZOOM
  return clampPdfZoom(round4(containerWidth / pageWidth))
}

/**
 * 页码夹取到 [1, numPages]：
 * - numPages 非法 / <= 0 → 退化为 1；页码 NaN → 1；四舍五入取整。
 */
export function clampPageNumber(page: number, numPages: number): number {
  const total = Number.isFinite(numPages) ? Math.floor(numPages) : 0
  if (total <= 0) return 1
  if (!Number.isFinite(page)) return 1
  return Math.min(total, Math.max(1, Math.round(page)))
}
