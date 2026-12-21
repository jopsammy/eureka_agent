/**
 * 工时求值（HUD「工时」）。
 *
 * 恢复来源（R9 REC/R-C）：从冻结 `dist/index.js`（SHA-256 b95bc139…）逐函数反拆，
 * 行为与 bundle 逐字等值；仅补类型，不新增/不修正语义。
 *
 * 语义（不可"修正"）：
 * - `spanElapsedMs`：起点缺失/非法 → null；`running === true` 取 `now`，否则取 `endedAt`；
 *   `endedAt` 缺失/非法或差值 <0 → null。
 * - `computeWorkBreakdown`：root 非有限/负数 → null；**任一 span 缺源 ⇒ null**（不跳过、不估算）。
 * - `computeWorkTimeMs`：totalMs > 0 才返回，否则 null。
 * - `computeTurnWorkTimeMs`：**无有效子工时（childMs <= 0）⇒ null**（不显示工时）。
 *
 * 纯函数：零 I/O、同输入同输出、不改输入。
 */

export interface WorkSpan {
  startedAt?: unknown
  endedAt?: unknown
  running?: unknown
}

export interface WorkTimeInput {
  rootElapsedMs?: unknown
  now?: unknown
  children?: readonly WorkSpan[] | null
}

export interface WorkBreakdown {
  rootMs: number
  childMs: number
  totalMs: number
}

const toMs = (value: unknown): number | null => {
  if (typeof value !== 'string' || value.trim() === '') return null
  const parsed = Date.parse(value)
  return Number.isFinite(parsed) ? parsed : null
}

/** 单个 span 的实际耗时；缺源/非法/负跨度 → null。 */
export const spanElapsedMs = (span: WorkSpan, now: number = Date.now()): number | null => {
  const startMs = toMs(span.startedAt)
  if (startMs === null) return null
  const endMs = span.running === true ? now : toMs(span.endedAt)
  if (endMs === null) return null
  const elapsed = endMs - startMs
  return Number.isFinite(elapsed) && elapsed >= 0 ? elapsed : null
}

/** 根耗时 + 子会话工时合计；任一 span 缺源 → null。 */
export const computeWorkBreakdown = (input: WorkTimeInput): WorkBreakdown | null => {
  const rootMs = input.rootElapsedMs
  if (typeof rootMs !== 'number' || !Number.isFinite(rootMs) || rootMs < 0) return null
  const now = typeof input.now === 'number' && Number.isFinite(input.now) ? input.now : Date.now()
  let childMs = 0
  const children = Array.isArray(input.children) ? input.children : []
  for (const span of children) {
    const elapsed = spanElapsedMs(span, now)
    if (elapsed === null) return null
    childMs += elapsed
  }
  return { rootMs, childMs, totalMs: rootMs + childMs }
}

/** 工时（root + children）；totalMs <= 0 → null。 */
export const computeWorkTimeMs = (input: WorkTimeInput): number | null => {
  const breakdown = computeWorkBreakdown(input)
  return breakdown === null ? null : breakdown.totalMs > 0 ? breakdown.totalMs : null
}

/** 回合工时（HUD 展示口径）；无有效子工时 → null。 */
export const computeTurnWorkTimeMs = (input: WorkTimeInput): number | null => {
  const breakdown = computeWorkBreakdown(input)
  return breakdown === null || breakdown.childMs <= 0
    ? null
    : breakdown.totalMs > 0
      ? breakdown.totalMs
      : null
}
