const FENCED_CODE_START_RE = /^( {0,3})(`{3,}|~{3,})(.*)$/

interface CodeBlockProgress {
  language: string
  lineCount: number
  charCount: number
}

type FormatCodeBlockProgress = (progress: CodeBlockProgress) => string

interface ActiveFence {
  char: string
  minLength: number
  language: string
  lineCount: number
  charCount: number
}

function isClosingFenceLine(source: string, start: number, end: number, fenceChar: string, minLength: number): boolean {
  let index = start
  let spaces = 0

  while (index < end && source[index] === ' ' && spaces < 4) {
    index++
    spaces++
  }

  if (spaces > 3) {
    return false
  }

  let markerLength = 0
  while (index < end && source[index] === fenceChar) {
    index++
    markerLength++
  }

  if (markerLength < minLength) {
    return false
  }

  while (index < end && (source[index] === ' ' || source[index] === '\t' || source[index] === '\r')) {
    index++
  }

  return index === end
}

function getFenceLanguage(meta: string, fallback: string): string {
  return meta.trim().split(/\s+/)[0] || fallback
}

function formatCodeBlockPlaceholder(fence: ActiveFence, formatCodeBlockProgress: FormatCodeBlockProgress): string {
  return formatCodeBlockProgress({
    language: fence.language,
    lineCount: fence.lineCount,
    charCount: fence.charCount
  })
}

/**
 * E7（变更档 20260927_模块0_E7流式占位可见性.md）：流式投影语义——
 * 已到达内容照常渲染，仅当末尾存在未闭合活动围栏时，人为闭合该围栏并在围栏外
 * 追加一行进度行（沿用 code_block_progress 文案）。已闭合围栏原样保留真文本，
 * 不再替换为占位串。onTextComplete 真文本写回语义不动（终态与改前等价）。
 */
export function createStreamingTextProjection(
  content: string,
  formatCodeBlockProgress: FormatCodeBlockProgress
): string {
  if (!content.includes('```') && !content.includes('~~~')) {
    return content
  }

  let position = 0
  let activeFence: ActiveFence | null = null

  while (position <= content.length) {
    const nextLineBreak = content.indexOf('\n', position)
    const lineEnd = nextLineBreak === -1 ? content.length : nextLineBreak
    const hasLineBreak = nextLineBreak !== -1

    if (!activeFence) {
      const rawLine = content.slice(position, lineEnd)
      const line = rawLine.endsWith('\r') ? rawLine.slice(0, -1) : rawLine
      const match = line.match(FENCED_CODE_START_RE)

      if (match) {
        activeFence = {
          char: match[2][0],
          minLength: match[2].length,
          language: getFenceLanguage(match[3], 'code'),
          lineCount: 0,
          charCount: 0
        }
      }
    } else {
      const fence = activeFence
      if (isClosingFenceLine(content, position, lineEnd, fence.char, fence.minLength)) {
        activeFence = null
      } else {
        fence.lineCount += 1
        fence.charCount += lineEnd - position + (hasLineBreak ? 1 : 0)
      }
    }

    if (!hasLineBreak) {
      break
    }

    position = lineEnd + 1
  }

  if (!activeFence) {
    return content
  }

  const closingFence = activeFence.char.repeat(activeFence.minLength)
  const progressLine = formatCodeBlockPlaceholder(activeFence, formatCodeBlockProgress)
  const separator = content.endsWith('\n') ? '' : '\n'

  return `${content}${separator}${closingFence}\n${progressLine}`
}
