/**
 * F17 R6-St2b：渐进 markdown 的「块边界安全切分」（增量渲染主路线的切分器）。
 *
 * 目的：流式期间每次可见更新由 smooth stream 逐帧触发 Markdown 全量重解析（remark+rehype
 * 全套 × 每 tick）。把内容在**块边界**切成 [已完成段...] + [活跃尾段]，已完成段经 memo
 * 化组件恒不重解析——每 tick 只解析尾段（≈最后一段块），随内容增长把成本钉在 O(尾段)。
 *
 * 切分规则（保守，保语义等价；不满足即整段回退——宁可不切不可切错）：
 *  - 仅在「空行」处切（CommonMark 块边界）；代码围栏（```/~~~）与数学围栏（$$）内不切；
 *  - 列表/引用延续启发式：空行两侧同为列表项/引用行 ⇒ 不切（防 loose-list 拆成两列表的间距差）；
 *  - 引用式链接定义（`^[ref]:`）或脚注（`[^`）出现 ⇒ 全内容不切（跨段解析会失真）；
 *  - 尾段永不预切（活跃区保持最后一块 + 其后内容）。
 */
export interface MarkdownSegments {
  /** 已完成的稳定段（可 memo；均以空行边界闭合）。 */
  segments: string[]
  /** 活跃尾段（每 tick 重解析区）。 */
  tail: string
}

const LIST_LIKE = /^\s{0,3}([-*+]|\d{1,9}[.)])\s/
const QUOTE_LIKE = /^\s{0,3}>/

export function splitMarkdownSafe(content: string): MarkdownSegments {
  if (!content) return { segments: [], tail: '' }
  // 跨段风险构造 → 不切（保守回退）
  if (/^ {0,3}\[[^\]]+\]:/m.test(content) || content.includes('[^')) {
    return { segments: [], tail: content }
  }
  const lines = content.split('\n')
  let fence: '`' | '~' | '$' | null = null
  const boundaries: number[] = []
  let pendingBlank = -1
  for (let i = 0; i < lines.length; i++) {
    const ln = lines[i]
    const trimmed = ln.trim()
    const fm = trimmed.match(/^(```+|~~~+)/)
    if (fm) {
      if (fence === null) fence = fm[1][0] as '`' | '~'
      else if (fm[1][0] === fence) fence = null
      pendingBlank = -1
      continue
    }
    if (/^\s*\$\$\s*$/.test(ln)) {
      fence = fence === '$' ? null : fence === null ? '$' : fence
      pendingBlank = -1
      continue
    }
    if (fence !== null) {
      pendingBlank = -1
      continue
    }
    if (trimmed === '') {
      if (pendingBlank < 0) pendingBlank = i
      continue
    }
    if (pendingBlank >= 0) {
      let prev = ''
      for (let j = pendingBlank - 1; j >= 0; j--) {
        if (lines[j].trim() !== '') {
          prev = lines[j]
          break
        }
      }
      const contPrev = LIST_LIKE.test(prev) || QUOTE_LIKE.test(prev)
      const contNext = LIST_LIKE.test(ln) || QUOTE_LIKE.test(ln)
      if (!(contPrev && contNext)) boundaries.push(pendingBlank - 1)
      pendingBlank = -1
    }
  }
  if (!boundaries.length) return { segments: [], tail: content }
  const segments: string[] = []
  let start = 0
  for (const b of boundaries) {
    const seg = lines.slice(start, b + 1).join('\n')
    if (seg.trim() !== '') segments.push(seg)
    start = b + 1
  }
  const tail = lines.slice(start).join('\n')
  return { segments, tail }
}
