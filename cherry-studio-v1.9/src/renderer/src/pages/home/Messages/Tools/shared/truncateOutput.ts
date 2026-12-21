/**
 * Truncate output string to prevent UI performance issues
 * Tries to truncate at a newline boundary to avoid cutting in the middle of a line
 */

const MAX_OUTPUT_LENGTH = 50000

/**
 * 核 tool.result 的 `content` 可能是结构化 dict（bash → {exit,output}、skill →
 * {name,directory,output} 等），历史消费方一律按字符串处理会在 `.length` / `.slice`
 * / `.split` 处抛 TypeError → 被 ErrorBoundary 捕获显示「此内容块渲染失败」。
 *
 * 本函数把任意形态安全归一为可显示字符串：string 原样；null/undefined → ''；
 * 基本类型 → String；对象优先取文本承载字段（output/stdout/content/text/message/
 * stderr），否则 JSON.stringify，异常兜底 String——保证任何输入都不抛。
 */
function coerceToDisplayString(output: unknown): string {
  if (typeof output === 'string') return output
  if (output === null || output === undefined) return ''
  if (typeof output === 'number' || typeof output === 'boolean' || typeof output === 'bigint') {
    return String(output)
  }
  if (typeof output === 'object') {
    const record = output as Record<string, unknown>
    const textKeys = ['output', 'stdout', 'content', 'text', 'message', 'stderr'] as const
    for (const key of textKeys) {
      const value = record[key]
      if (typeof value === 'string' && value.length > 0) return value
    }
    try {
      return JSON.stringify(output) ?? ''
    } catch {
      return ''
    }
  }
  try {
    return String(output)
  } catch {
    return ''
  }
}

/**
 * Count non-empty lines in a string
 */
export function countLines(output: unknown): number {
  const text = coerceToDisplayString(output)
  if (!text) return 0
  return text.split('\n').filter((line) => line.trim()).length
}

export interface TruncateResult {
  data: string
  isTruncated: boolean
  originalLength: number
}

export function truncateOutput(output: unknown, maxLength: number = MAX_OUTPUT_LENGTH): TruncateResult {
  const text = coerceToDisplayString(output)
  if (!text) {
    return { data: '', isTruncated: false, originalLength: 0 }
  }

  const originalLength = text.length

  if (text.length <= maxLength) {
    return { data: text, isTruncated: false, originalLength }
  }

  // Truncate and try to find a newline boundary
  const truncated = text.slice(0, maxLength)
  const lastNewline = truncated.lastIndexOf('\n')

  // Only use newline boundary if it's reasonably close to maxLength (within 20%)
  const data = lastNewline > maxLength * 0.8 ? truncated.slice(0, lastNewline) : truncated

  return { data, isTruncated: true, originalLength }
}
