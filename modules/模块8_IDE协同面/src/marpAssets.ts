/**
 * Marp 幻灯片资源与尺寸纯函数（零 IO / 零 DOM）。
 *
 * 变更档：.trae/documents/20261207_模块8_Marp预览.md（模块8-20261207-01）。
 *
 * 职责：
 * - `stripEmbeddedTags`：剥离 marp-core 追加到页片段尾部的浏览器 `<script>` / `<style>`
 *   （auto-scaling 脚本），防污染 DOM；
 * - `parseSlideSize`：从 Marp 渲染 CSS 解析实际页尺寸（`@page size` 优先，回落 section 规则，
 *   最终回落 1280×720）；
 * - `rewriteMarpAssetUrls`：把页片段内 `src="…"` 与 `url(…)` 相对路径按 Marp 文件目录
 *   解析为绝对路径，再复用 `htmlPreviewUrl.toFileUrl` 转 file URL。
 */

import { toFileUrl } from './htmlPreviewUrl'

/** 默认页尺寸（16:9）。 */
export const DEFAULT_SLIDE_WIDTH = 1280
export const DEFAULT_SLIDE_HEIGHT = 720

export interface SlideSize {
  width: number
  height: number
}

/**
 * 剥离页片段内的 `<script>` / `<style>`（含内容）。
 * 先剥 script（marp-core 的 auto-scaling 脚本模板里夹带 `<style>` 字面量），再剥 style。
 */
export function stripEmbeddedTags(html: string): string {
  if (!html) return html
  return html
    .replace(/<script\b[^>]*>[\s\S]*?<\/script\s*>/gi, '')
    .replace(/<style\b[^>]*>[\s\S]*?<\/style\s*>/gi, '')
}

function positiveNumber(value: string | undefined): number | null {
  if (value === undefined) return null
  const n = Number(value)
  return Number.isFinite(n) && n > 0 ? n : null
}

/**
 * 解析幻灯片实际尺寸：
 * 1. `@page { size: 960px 720px; ... }`（Marp `size` 指令的权威落点）；
 * 2. 兜底：扫描所有 `section{...}` 规则，取**最后一条**同时含 width/height 的规则
 *    （CSS 层叠：后写覆盖先写——4:3 的有效 section 规则位于 CSS 末尾）；
 * 3. 最终回落 1280×720。
 */
export function parseSlideSize(css: string): SlideSize {
  if (css) {
    const page = /@page\s*\{[^}]*\bsize\s*:\s*(\d+(?:\.\d+)?)px\s+(\d+(?:\.\d+)?)px/i.exec(css)
    if (page) {
      const width = positiveNumber(page[1])
      const height = positiveNumber(page[2])
      if (width !== null && height !== null) return { width, height }
    }

    const ruleRe = /section\s*\{([^}]*)\}/gi
    let match: RegExpExecArray | null
    let last: SlideSize | null = null
    while ((match = ruleRe.exec(css)) !== null) {
      const body = match[1]
      const widthMatch = /\bwidth\s*:\s*(\d+(?:\.\d+)?)px/i.exec(body)
      const heightMatch = /\bheight\s*:\s*(\d+(?:\.\d+)?)px/i.exec(body)
      const width = positiveNumber(widthMatch?.[1])
      const height = positiveNumber(heightMatch?.[1])
      if (width !== null && height !== null) last = { width, height }
    }
    if (last) return last
  }
  return { width: DEFAULT_SLIDE_WIDTH, height: DEFAULT_SLIDE_HEIGHT }
}

/** 取文件所在目录（保留盘符；分隔符统一正斜杠）。 */
export function dirnameOf(filePath: string): string {
  const normalized = filePath.replace(/\\/g, '/')
  const idx = normalized.lastIndexOf('/')
  if (idx < 0) return ''
  return normalized.slice(0, idx)
}

/** 绝对路径判定：Windows 盘符绝对 / POSIX 绝对。 */
function isAbsolutePath(path: string): boolean {
  return /^[a-zA-Z]:[\\/]/.test(path) || path.startsWith('/')
}

/** 拆出 `?query` / `#fragment` 后缀（不参与路径解析，拼接时原样保留）。 */
function splitSuffix(value: string): { path: string; suffix: string } {
  const idx = value.search(/[?#]/)
  if (idx < 0) return { path: value, suffix: '' }
  return { path: value.slice(0, idx), suffix: value.slice(idx) }
}

/** 相对路径按 baseDir 解析为绝对路径（处理 `.` / `..`，保留盘符）。 */
export function resolveRelativePath(baseDir: string, relative: string): string {
  const base = baseDir.replace(/\\/g, '/')
  const combined = `${base}/${relative.replace(/\\/g, '/')}`
  const driveMatch = /^([a-zA-Z]):\//.exec(combined)
  const prefix = driveMatch ? `${driveMatch[1]}:` : ''
  const rest = driveMatch ? combined.slice(prefix.length + 1) : combined
  const rooted = rest.startsWith('/')
  const segments: string[] = []
  for (const segment of rest.split('/')) {
    if (!segment || segment === '.') continue
    if (segment === '..') {
      if (segments.length > 0 && segments[segments.length - 1] !== '..') {
        segments.pop()
      } else if (!prefix && !rooted) {
        segments.push('..')
      }
      continue
    }
    segments.push(segment)
  }
  const joined = segments.join('/')
  if (prefix) return `${prefix}/${joined}`
  if (rooted) return `/${joined}`
  return joined
}

/** Windows 盘符绝对路径（`D:` + 分隔符）——按绝对路径处理，不当作 URL scheme。 */
const WINDOWS_ABSOLUTE = /^[a-zA-Z]:[\\/]/
/** 通用 URL scheme（`http:` / `ftp:` / `cid:` / `data:` …）；盘符形态由上方先行排除。 */
const URL_SCHEME = /^[a-zA-Z][a-zA-Z0-9+.-]*:/

/** 单值 URL 重写：相对路径 → 绝对路径 → file URL；其它协议 / 锚点 / 协议相对原样返回。 */
function resolveAssetUrl(raw: string, baseDir: string): string {
  const value = raw.trim()
  if (!value) return raw
  if (value.startsWith('#')) return raw
  if (value.startsWith('//')) return raw
  // 通用 scheme：除 Windows 盘符绝对路径外一律原样返回（http/ftp/cid/data/blob/file/mailto…）。
  if (!WINDOWS_ABSOLUTE.test(value) && URL_SCHEME.test(value)) return raw
  const { path, suffix } = splitSuffix(value)
  if (!path) return raw
  const absolute = isAbsolutePath(path) ? path : resolveRelativePath(baseDir, path)
  const url = toFileUrl(absolute)
  if (!url) return raw
  return `${url}${suffix}`
}

/**
 * 重写页片段内相对资源：
 * - `src="…"` / `src='…'` 属性；
 * - 内联样式 / `<style>` 中的 `url(…)`（含引号）。
 * 主题 CSS 的 `@import` / url 不在此函数处理范围（只处理页片段）。
 */
export function rewriteMarpAssetUrls(html: string, baseDir: string): string {
  if (!html) return html

  // `(?<![\w:-])src` 只匹配独立属性名：排除 `data-src` / `x-src` / `data:src` 等前缀变体；
  // 裸 `src=`（字符串起始）与空白后的 `src=` 仍命中。srcset 因 `src` 后非 `=` 天然不命中。
  let out = html.replace(/(?<![\w:-])src\s*=\s*("([^"]*)"|'([^']*)')/gi, (match, _all, dq, sq) => {
    const quote = dq !== undefined ? '"' : "'"
    const value: string = dq !== undefined ? dq : sq
    const next = resolveAssetUrl(value, baseDir)
    return next === value ? match : `src=${quote}${next}${quote}`
  })

  out = out.replace(/url\(\s*(['"]?)([^'")]+)\1\s*\)/gi, (match, quote: string, value: string) => {
    const next = resolveAssetUrl(value, baseDir)
    return next === value ? match : `url(${quote}${next}${quote})`
  })

  return out
}
