/**
 * f27 R8 E3：节点「汇报」来源模型（纯函数，无 React / 无 IO）。
 *
 * 契约（`test_reports/f27/r8/GROUP_CONTRACT.md` §3）：
 * 汇报显示必须归入且仅归入一态，并暴露来源：
 * - real       真实子会话 / 父收到的汇报        source = message | block
 * - termination 仅终止摘要（无真实汇报）        source = termination
 * - none       真无汇报                          source = none（诚实空态）
 *
 * 优先级（不编造、不假成功）：
 *   子会话消息 last assistant  >  块真实 decision  >  终止摘要  >  none
 *
 * 关键约束：
 * - 协调器补写的通用对账文案（如「核态对账：task 类子会话已收口（协调器观测）」）
 *   **不是**子代理真实汇报，不得冒充 real；
 * - `数据未接入` 只用于「读取失败且无任何可用来源」，且必须同时暴露失败原因；
 * - 读取中显示「正在读取子会话…」，真无汇报显示「无汇报」。
 */

export type ReportKind = 'real' | 'termination' | 'none'

export type ReportSourceValue = 'message' | 'block' | 'termination' | 'none'

export interface ReportTerminationInput {
  reason?: string | null
  reasonCode?: string | null
}

export interface ReportSourceInput {
  /** 子会话最后一条 assistant 的 MAIN_TEXT（真实汇报；最高优先）。 */
  childReport?: string | null
  /** `useClusterChildDetail` 状态（决定「读取中 / 读取失败」文案，不决定真实来源）。 */
  childDetailStatus?: 'idle' | 'loading' | 'ready' | 'error' | null
  /** 读取失败原因（`childDetailErrorMessageOf` 的结果）。 */
  childDetailError?: string | null
  /** 委派块 decision（仅当非终止摘要 / 非通用对账时才算真实来源）。 */
  blockDecision?: string | null
  /** 块来源标注（`hostDetailOf` 投影）。缺省按 `block` 处理。 */
  decisionSource?: 'block' | 'termination' | null
  /** 终止事实（reason/reasonCode）；存在且无真实汇报 ⇒ termination。 */
  termination?: ReportTerminationInput | null
  /** 终止摘要正文（宿主已格式化的「无真实汇报」说明；存在 ⇒ termination）。 */
  terminationText?: string | null
  /** 终态兜底说明（如「执行失败，无最终汇报」）；仅在无真实来源时作为 none 的诚实占位。 */
  fallbackPlaceholder?: string | null
}

export interface ReportSourceResult {
  kind: ReportKind
  source: ReportSourceValue
  /** 可直接展示的汇报正文（仅 real / termination 有值）。 */
  text: string | null
  /** 无正文时的诚实占位文案（none 态）。 */
  placeholder: string | null
  /** 是否处于子会话读取中（UI 可加 loading 标注）。 */
  loading: boolean
  /** 读取失败原因（原样透出，不静默）。 */
  error: string | null
}

const textOf = (value: unknown): string | null => {
  if (typeof value !== 'string') return null
  const trimmed = value.trim()
  return trimmed === '' ? null : value
}

/** 协调器/状态机补写的通用对账文案（非子代理真实汇报）。 */
export const isCoordinatorReconciliationText = (value: string | null | undefined): boolean => {
  const text = typeof value === 'string' ? value.trim() : ''
  if (text === '') return false
  if (/^(核态对账|权威状态戳|状态对账)[:：]/u.test(text)) return true
  return /（协调器观测）/u.test(text) && text.length <= 120
}

/**
 * 终止摘要文案（块被终止事实覆盖 / 人类终止回执），不得当真实汇报。
 *
 * R8 P（2026-10-26）：原 `/^人类终止\b/` 在 CJK 下是死分支——`\b` 只认 ASCII `\w`，
 * 「止」与后续中文/全角标点之间没有词边界。真实生产文案
 * `人类终止（已取消）` / `人类终止 · 方向不对` / `停止确证：…` 会漏判成真实汇报。
 * 这里改为前缀判定，并覆盖 `执行失败 · …`（终止态回执）与真实生产常量。
 */
export const isTerminationSummaryText = (value: string | null | undefined): boolean => {
  const text = typeof value === 'string' ? value.trim() : ''
  if (text === '') return false
  return (
    /^人类终止/u.test(text) ||
    /^(执行失败|停止确证)([:：·\s（(]|$)/u.test(text) ||
    /^\s*reason_code\s*=/mu.test(text) ||
    /^终止摘要（无真实子会话汇报）/u.test(text)
  )
}

/**
 * 权威/运行态状态戳（restored / replay / 重激活），不是子→父真实汇报。
 * 与 `isStaleTerminalDecision` 同源，但去掉裸 `仍在运行`（避免误杀真实汇报正文），
 * 并补 R8 E4 的 `run 重激活：…` 状态文案。
 */
export const isAuthorityStatusText = (value: string | null | undefined): boolean => {
  const text = typeof value === 'string' ? value.trim() : ''
  if (text === '') return false
  return (
    /^(权威状态戳|状态对账|run 重激活)[:：]/u.test(text) ||
    /^历史重放[·:：]/u.test(text) ||
    /^已恢复运行态/u.test(text) ||
    /^已重开委派块/u.test(text)
  )
}

/** 真实块汇报：有文本、非终止摘要、非通用对账、非权威/运行态状态戳。 */
export const isRealBlockDecision = (
  value: string | null | undefined,
  decisionSource?: 'block' | 'termination' | null
): boolean => {
  const text = textOf(value)
  if (text === null) return false
  if (decisionSource === 'termination') return false
  if (isTerminationSummaryText(text)) return false
  if (isCoordinatorReconciliationText(text)) return false
  if (isAuthorityStatusText(text)) return false
  return true
}

const base = (): ReportSourceResult => ({
  kind: 'none',
  source: 'none',
  text: null,
  placeholder: null,
  loading: false,
  error: null
})

/**
 * 纯来源裁决：三态 + 来源值。
 * 顺序严格按 GROUP_CONTRACT §3；任何一步未命中才进入下一层，不伪造。
 */
export const resolveReportSource = (input: ReportSourceInput = {}): ReportSourceResult => {
  const childReport = textOf(input.childReport)
  if (childReport !== null) {
    return { ...base(), kind: 'real', source: 'message', text: childReport }
  }

  const blockDecision = textOf(input.blockDecision)
  if (blockDecision !== null && isRealBlockDecision(blockDecision, input.decisionSource)) {
    return { ...base(), kind: 'real', source: 'block', text: blockDecision }
  }

  const terminationText = textOf(input.terminationText)
  if (input.termination || terminationText !== null) {
    return {
      ...base(),
      kind: 'termination',
      source: 'termination',
      text: terminationText ?? '（无真实汇报；终止原因见「终止」行）'
    }
  }
  // 无终止事实、但块文本本身就是人类终止回执（历史块）⇒ 仍归 termination，不冒充真实汇报。
  if (blockDecision !== null && isTerminationSummaryText(blockDecision)) {
    return { ...base(), kind: 'termination', source: 'termination', text: blockDecision }
  }

  const fallbackPlaceholder = textOf(input.fallbackPlaceholder)
  if (fallbackPlaceholder !== null) {
    return { ...base(), placeholder: fallbackPlaceholder }
  }

  if (input.childDetailStatus === 'loading') {
    return { ...base(), placeholder: '正在读取子会话…', loading: true }
  }

  if (input.childDetailStatus === 'error') {
    const error = textOf(input.childDetailError) ?? '读取失败（未知原因）'
    return { ...base(), placeholder: `数据未接入（读取失败：${error}）`, error }
  }

  // 通用对账 / 终止摘要型块文本不能当汇报，也不能冒充「有数据」——诚实空态。
  return { ...base(), placeholder: '无汇报' }
}
