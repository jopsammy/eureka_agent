/**
 * F17 R6-St2c：活跃段（tail）增量直写决策器（渐进 markdown 的快路径）。
 *
 * 背景：smooth stream 每 tick 触发 Markdown 状态更新 ⇒ React 全量重解析（St2b 分段把
 * 「已完成段」冻结，但**活跃尾段**每 tick 仍全量 parse）。本模块提供**快路径判定**：
 * 当新增增量**不含任何 markdown 结构信号**（换行/围栏/强调/链接/表格/HTML 等）且当前
 * 尾段不处于**未闭合围栏**内时，允许「纯文本直写 DOM 追加」（零 React 成本）；
 * 一旦出现结构信号或围栏状态，立即回退到 React 全量重渲染（重同步）。
 *
 * 等价性护栏（mandate：任意增量序列下增量渲染结果 == 全量重解析）：
 *  - 直写仅追加**纯文本字符**到既有文本节点——与全量重解析对同一内容产出的文本字符相同；
 *  - 结构信号 ⇒ setState 全量渲染 ⇒ DOM 由 React 全量覆盖（重同步点）；
 *  - 未闭合围栏内禁用直写（围栏内容可能被高亮组件拆分/结构敏感）。
 *
 * 本模块为纯逻辑（可单测/可复算）；DOM 接线在 Markdown.tsx（旗标 featureFlag.fastTailWrite）。
 */

/** markdown 结构信号字符（保守集：任何可能改变块/内联结构或转义的字符）。 */
const STRUCTURAL_CHAR = /[\n\r`~#*_\[\]()!>|$<>&\\]/

/** 纯文本增量判定（保守：任一结构信号字符即拒绝；空增量拒绝）。 */
export function isPlainTextDelta(delta: string): boolean {
  if (!delta) return false
  if (STRUCTURAL_CHAR.test(delta)) return false
  // Unicode 行/段分隔符同样视为结构
  if (delta.includes('\u2028') || delta.includes('\u2029')) return false
  return true
}

/** 未闭合围栏检测（``` / ~~~ 计数奇偶；用于禁用围栏内直写）。 */
export function inOpenFence(text: string): boolean {
  let fence: string | null = null
  const lines = text.split('\n')
  for (const ln of lines) {
    const m = ln.trim().match(/^(```+|~~~+)/)
    if (!m) continue
    if (fence === null) fence = m[1][0]
    else if (m[1][0] === fence) fence = null
  }
  return fence !== null
}

/**
 * 快路径控制器（纯状态机）：串接 smooth-stream 的累计文本更新，输出该次更新应走
 * 的路径；直写路径下 `committedText` 前进但 React 状态不动（由调用方直写 DOM）。
 */
export class FastTailController {
  private committedText: string
  private dirty = false // 直写积累的未同步状态（React 状态落后）

  constructor(initialText: string) {
    this.committedText = initialText
  }

  /** 当前 DOM 实际文本（含直写增量）。 */
  get text(): string {
    return this.committedText
  }

  /** React 状态是否落后于 DOM（需要一次全量重渲染同步）。 */
  get needsResync(): boolean {
    return this.dirty
  }

  /**
   * 推入新的累计文本（smooth stream onUpdate 的入参）。
   * 返回：{ mode: 'direct', delta } = 直写追加（React 不动）；
   *       { mode: 'sync' } = 回退 React 全量渲染（结构信号/围栏/非前缀增长）。
   */
  push(nextText: string): { mode: 'direct'; delta: string } | { mode: 'sync' } {
    const prev = this.committedText
    const isPrefix = nextText.startsWith(prev)
    const delta = isPrefix ? nextText.slice(prev.length) : null
    if (delta !== null && delta.length > 0 && isPlainTextDelta(delta) && !inOpenFence(prev + delta)) {
      this.committedText = nextText
      this.dirty = true
      return { mode: 'direct', delta }
    }
    this.committedText = nextText
    this.dirty = false // sync 后由 React 全量渲染，DOM=state
    return { mode: 'sync' }
  }

  /** React 完成一次全量渲染（state=committedText 后调用）——清除 dirty。 */
  markSynced(): void {
    this.dirty = false
  }
}
