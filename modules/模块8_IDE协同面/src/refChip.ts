/**
 * E3/E4 引用 chip 纯函数层（S4.5 T14 Batch 3 · 渲染层）。
 *
 * 设计书 v2/v2.1 出处：E3.1「引用而非内联——chip 载 {path, mtime, size,
 * content_hash} 快照；agent 消费时读当前内容 + hash 漂移显式标注」+ 边界
 * （单文件 ≤512KB / is_text 探测（NUL）/ 非 UTF-8 由主进程读取层按探测编码解码为文本 / 单次 ≤10 条 /
 * 目录引用 agent 侧枚举 ≤3 层 ≤200 文件超限截断标注）；E4.1「`@path#L10-20`
 * 引用——载荷 {path, line_start, line_end, snippet_text, snippet_hash} 原子提取」。
 *
 * 纯函数零 React/DOM/IPC 依赖（jsdom renderer project 可测；组件接线在
 * RefChipsBar / IdeEditorPane / IdeFileTree）。
 */

/** E3.2 快照四元组（chip 携带的磁盘快照——漂移检测依据）。 */
export interface RefSnapshot {
  mtime: number
  size: number
  content_hash: string
}

/** E3.2 DroppedRef（渲染层 chip 模型——勘察 R-06：缺口在 chip 模型非拖放骨架）。 */
export interface DroppedRef {
  path: string
  type: 'file' | 'directory'
  /** E4 行引用（编辑器选中行拉入）。 */
  lines?: [number, number]
  /** E4 原子提取的选中行正文（快照逐字一致判据）。 */
  snippet_text?: string
  /** E4 快照一致性键（fnv1a32——非加密用途，跨语言比对前缀自描述）。 */
  snippet_hash?: string
  /** E3 磁盘快照（面板打开文件时 readFile 已返回 MD5——主进程权威）。 */
  snapshot?: RefSnapshot
}

/** E3.1 边界常量。 */
export const REF_MAX_FILE_BYTES = 512 * 1024
export const REF_MAX_COUNT = 10

export type RefRejectReason = 'too_large' | 'not_text' | 'too_many' | 'invalid'

export type RefValidation = { ok: true; ref: DroppedRef } | { ok: false; reason: RefRejectReason }

/**
 * FNV-1a 32-bit（E4 snippet_hash）：非加密快照一致性键——同文本恒同值、
 * 异文本近零碰撞；渲染层无 MD5（SubtleCrypto 不支持），跨端比对以
 * `fnv1a32:` 前缀自描述算法（agent 侧消费时可按同算法复核逐字一致）。
 */
export function fnv1a32(text: string): string {
  let hash = 0x811c9dc5
  for (let i = 0; i < text.length; i++) {
    hash ^= text.charCodeAt(i)
    hash = Math.imul(hash, 0x01000193) >>> 0
  }
  return `fnv1a32:${hash.toString(16).padStart(8, '0')}`
}

/** E3 单文件引用校验（尺寸双检 stat.size 与解码后长度 + NUL 二进制探测）。 */
export function validateFileRef(input: {
  path: string
  mtime: number
  size: number
  content_hash: string
  content: string
}): RefValidation {
  if (!input.path) return { ok: false, reason: 'invalid' }
  if (input.size > REF_MAX_FILE_BYTES || input.content.length > REF_MAX_FILE_BYTES) {
    return { ok: false, reason: 'too_large' }
  }
  // is_text 探测（E3.1）：NUL 字节出现 = 二进制（非 UTF-8 由主进程读取层按探测
  // 编码解码为文本——渲染层拿到 string 后以 NUL 兜底）
  if (input.content.includes('\u0000')) return { ok: false, reason: 'not_text' }
  return {
    ok: true,
    ref: {
      path: input.path,
      type: 'file',
      snapshot: { mtime: input.mtime, size: input.size, content_hash: input.content_hash }
    }
  }
}

/** E3 目录引用（无内容探测——枚举边界 ≤3 层 ≤200 文件由 agent 侧消费承载）。 */
export function validateDirectoryRef(path: string): RefValidation {
  if (!path) return { ok: false, reason: 'invalid' }
  return { ok: true, ref: { path, type: 'directory' } }
}

/** E3 批量上限校验（单次 ≤10 条）。 */
export function validateRefBatch(
  refs: DroppedRef[]
): { ok: true; refs: DroppedRef[] } | { ok: false; reason: 'too_many' } {
  if (refs.length > REF_MAX_COUNT) return { ok: false, reason: 'too_many' }
  return { ok: true, refs }
}

/**
 * E4 行引用原子提取（1-based 闭区间；行号越界 clamp 至末行；非法区间 null）。
 * snippet_text 与选中行逐字一致（含行尾换行——原文末行无换行则不加）。
 */
export function buildLineRef(path: string, content: string, lineStart: number, lineEnd: number): DroppedRef | null {
  if (!path || lineStart < 1 || lineEnd < lineStart) return null
  const rawLines = content.split('\n')
  const hasTrailingNewline = rawLines[rawLines.length - 1] === ''
  const logical = hasTrailingNewline ? rawLines.slice(0, -1) : rawLines
  const maxLine = Math.max(logical.length, 1)
  const start = Math.min(lineStart, maxLine)
  const end = Math.min(lineEnd, maxLine)
  if (end < start) return null
  const parts: string[] = []
  for (let i = start - 1; i < end; i++) parts.push(logical[i] ?? '')
  const inner = parts.join('\n')
  const endsWithNewline = end < logical.length || (end === logical.length && hasTrailingNewline)
  const snippetText = endsWithNewline ? `${inner}\n` : inner
  return {
    path,
    type: 'file',
    lines: [start, end],
    snippet_text: snippetText,
    snippet_hash: fnv1a32(snippetText)
  }
}

/** E4 引用 token 语法两形态：范围 `@path#L10-20` / 单行 `@path#L10`。 */
export function formatLineRefToken(path: string, lineStart: number, lineEnd: number): string {
  return lineStart === lineEnd ? `@${path}#L${lineStart}` : `@${path}#L${lineStart}-${lineEnd}`
}

/** chip 显示文本（输入框 chip 标签）。 */
export function formatRefChipLabel(ref: DroppedRef): string {
  const name = ref.path.split('/').pop() ?? ref.path
  if (ref.lines) {
    return `${name}#${formatLineRefToken('', ref.lines[0], ref.lines[1]).split('#')[1]}`
  }
  return ref.type === 'directory' ? `${name}/` : name
}

/**
 * E3/E4 sendMessage 拼接形态（AgentSessionInputbar 现状「Attached files: 路径
 * append」的引用升级——agent 侧按快照读当前内容 + hash 漂移显式标注）。
 */
export function formatRefMessageBlock(refs: DroppedRef[]): string {
  if (refs.length === 0) return ''
  const lines: string[] = ['Attached refs:']
  for (const ref of refs) {
    if (ref.lines && ref.snippet_text !== undefined && ref.snippet_hash) {
      lines.push(
        `[ref:lines] ${formatLineRefToken(ref.path, ref.lines[0], ref.lines[1])} (snippet_hash=${ref.snippet_hash})`
      )
      lines.push('```')
      lines.push(ref.snippet_text.replace(/\n$/, ''))
      lines.push('```')
    } else if (ref.type === 'directory') {
      lines.push(`[ref:directory] ${ref.path} (directory; enumerate up to 3 levels / 200 files)`)
    } else {
      const snap = ref.snapshot
      lines.push(
        snap
          ? `[ref:file] ${ref.path} (mtime=${snap.mtime}, size=${snap.size}, md5=${snap.content_hash})`
          : `[ref:file] ${ref.path}`
      )
    }
  }
  return lines.join('\n')
}
