/**
 * 资源树「文件类型图标」（20261205 增强）。
 *
 * 变更文档：.trae/documents/20261205_模块8_资源树文件类型图标.md（模块8-20261205-01）。
 *
 * 目的：给 IDE 左侧资源树的文件节点在文件名前方加一个按后缀区分的 icon（颜色 + lucide
 * 形状双重区分），使人类一眼定位代码/样式/数据/图片/配置/文档等性质；目录节点不渲染。
 *
 * 约束：图标库 = lucide-react（模块已有 peerDependency，本文件不新增依赖）。
 */
import type { LucideIcon } from 'lucide-react'
import {
  File,
  FileArchive,
  FileCode,
  FileCode2,
  FileCog,
  FileImage,
  FileJson,
  FileLock2,
  FileTerminal,
  FileText,
  FileType,
  Palette
} from 'lucide-react'

/** 单文件类型解析结果（纯函数产物）。 */
export interface FileTypeIconInfo {
  /** 分类标签（data-icon-kind；fallback = 'file'）。 */
  kind: string
  /** 取到的后缀（小写、最后一点之后；无扩展名 = ''）。 */
  ext: string
  /** 图标着色（同类同色，跨类明显不同）。 */
  color: string
  /** lucide 图标组件（形状区分）。 */
  Icon: LucideIcon
}

// ---- 分类后缀表（大小写不敏感；ext 取最后一个点之后） ----

const CODE_EXTS = new Set([
  'ts', 'tsx', 'js', 'jsx', 'mjs', 'cjs', 'vue', 'svelte', 'py', 'rs', 'go',
  'java', 'kt', 'c', 'h', 'cpp', 'hpp', 'cs', 'rb', 'php', 'swift', 'scala', 'lua'
])
const STYLE_EXTS = new Set(['css', 'scss', 'sass', 'less', 'styl'])
const MARKUP_EXTS = new Set(['html', 'htm', 'xml'])
const DATA_EXTS = new Set(['json', 'jsonc', 'json5'])
const CONFIG_EXTS = new Set(['yaml', 'yml', 'toml', 'ini', 'env', 'conf'])
const MARKDOWN_EXTS = new Set(['md', 'mdx', 'markdown'])
const DOC_EXTS = new Set(['txt', 'log'])
const IMAGE_EXTS = new Set(['png', 'jpg', 'jpeg', 'gif', 'webp', 'bmp', 'ico', 'svg'])
const SHELL_EXTS = new Set(['sh', 'bash', 'zsh', 'ps1', 'bat', 'cmd'])
const ARCHIVE_EXTS = new Set(['zip', 'tar', 'gz', 'tgz', '7z', 'rar'])
const LOCK_EXTS = new Set(['lock'])
const TEX_EXTS = new Set(['tex', 'bib'])
const PDF_EXTS = new Set(['pdf'])

/** kind → 颜色 + 图标（code/style/image/config/markdown/shell/archive 颜色明显不同）。 */
const KIND_STYLE: Record<string, { color: string; Icon: LucideIcon }> = {
  code: { color: '#2563eb', Icon: FileCode2 },
  style: { color: '#ec4899', Icon: Palette },
  markup: { color: '#f97316', Icon: FileCode },
  data: { color: '#16a34a', Icon: FileJson },
  config: { color: '#7c6b9c', Icon: FileCog },
  markdown: { color: '#38bdf8', Icon: FileText },
  doc: { color: '#94a3b8', Icon: FileText },
  image: { color: '#a855f7', Icon: FileImage },
  shell: { color: '#10b981', Icon: FileTerminal },
  archive: { color: '#f59e0b', Icon: FileArchive },
  lock: { color: '#ef4444', Icon: FileLock2 },
  tex: { color: '#06b6d4', Icon: FileType },
  pdf: { color: '#dc2626', Icon: FileText },
  file: { color: '#9ca3af', Icon: File }
}

/** 取路径最后一段（兼容 `/` 与 `\`；仅用于文件名/后缀判定）。 */
function baseName(fileName: string): string {
  const normalized = fileName.replace(/\\/g, '/')
  const idx = normalized.lastIndexOf('/')
  return idx >= 0 ? normalized.slice(idx + 1) : normalized
}

/** 取最后一个点之后的扩展名（小写）；无点返回 ''（`.env` → 'env'）。 */
function extOf(fileName: string): string {
  const base = baseName(fileName)
  const dot = base.lastIndexOf('.')
  if (dot < 0) return ''
  return base.slice(dot + 1).toLowerCase()
}

/** 通用后缀 → 分类。 */
function kindForExt(ext: string): string {
  if (!ext) return 'file'
  if (CODE_EXTS.has(ext)) return 'code'
  if (STYLE_EXTS.has(ext)) return 'style'
  if (MARKUP_EXTS.has(ext)) return 'markup'
  if (DATA_EXTS.has(ext)) return 'data'
  if (CONFIG_EXTS.has(ext)) return 'config'
  if (MARKDOWN_EXTS.has(ext)) return 'markdown'
  if (DOC_EXTS.has(ext)) return 'doc'
  if (IMAGE_EXTS.has(ext)) return 'image'
  if (SHELL_EXTS.has(ext)) return 'shell'
  if (ARCHIVE_EXTS.has(ext)) return 'archive'
  if (LOCK_EXTS.has(ext)) return 'lock'
  if (TEX_EXTS.has(ext)) return 'tex'
  if (PDF_EXTS.has(ext)) return 'pdf'
  return 'file'
}

/** kind + ext → 完整解析结果（未知 kind 回落 file）。 */
function build(kind: string, ext: string): FileTypeIconInfo {
  const style = KIND_STYLE[kind] ?? KIND_STYLE.file
  return { kind: KIND_STYLE[kind] ? kind : 'file', ext, color: style.color, Icon: style.Icon }
}

/**
 * 纯函数：按文件名解析类型图标信息。特殊文件名优先于通用后缀判定。
 * - package.json / tsconfig*.json → config
 * - Dockerfile* / Makefile* → shell
 * - .gitignore / .gitattributes → config
 * - README*.md → markdown
 */
export function resolveFileTypeIcon(fileName: string): FileTypeIconInfo {
  const base = baseName(fileName)
  const lower = base.toLowerCase()
  const ext = extOf(fileName)

  if (lower === 'package.json' || (lower.startsWith('tsconfig') && lower.endsWith('.json'))) {
    return build('config', ext)
  }
  if (lower.startsWith('dockerfile') || lower === 'makefile' || lower.startsWith('makefile.')) {
    return build('shell', ext)
  }
  if (lower === '.gitignore' || lower === '.gitattributes') {
    return build('config', ext)
  }
  if (lower.startsWith('readme') && lower.endsWith('.md')) {
    return build('markdown', ext)
  }

  return build(kindForExt(ext), ext)
}

/**
 * 文件类型图标组件（仅用于文件节点；目录节点不渲染）。
 * DOM 锚：data-testid / data-icon-kind / data-ext（测试与取证用）。
 */
export function FileTypeIcon({ name, size = 12 }: { name: string; size?: number }) {
  const { kind, ext, color, Icon } = resolveFileTypeIcon(name)
  return (
    <span
      data-testid="ide-panel-tree-file-icon"
      data-icon-kind={kind}
      data-ext={ext}
      aria-hidden="true"
      style={{ display: 'inline-flex', alignItems: 'center', flexShrink: 0 }}>
      <Icon size={size} color={color} strokeWidth={2} />
    </span>
  )
}
