/**
 * 上下文用量「小水杯」纯派生模型（无 React / 无 store / 无 window 依赖）。
 *
 * 口径（冻结，遵基线 §二）：
 * - 分子 = 边界之后最后一条带 token 的 assistant 消息的「真上传输入」（供应商计数=整包输入真值；
 *   **不含** output / reasoning / cache / total）。
 * - 分母 = **产生该 usage 的那条 assistant 消息自身模型**的 `limit.context`；不是当前选中模型；
 *   仅当消息无模型时才回退选中模型。
 * - 百分比 = round(input/limit*100)；≤30 淡绿 / >30 且 ≤70 淡黄 / >70 淡红。
 * - 分母未知 / 非法 → percent=null、level=unknown（绝不伪造）。
 * - 上下文边界（latest boundary）统一解析：
 *   - 压缩：`lastCompactedSeq` / `lastCompactedAt`；
 *   - 清空/新上下文：最后一条 `type:'clear'` 消息的数组位置（agent 无 clear → 忽略）；
 *   - 只统计边界之后的 assistant；边界后尚无 assistant → 状态 `compacted` / `cleared`（不回退旧值）。
 * - 显式状态机 `ContextUsageState`（no_session/loading/empty/ready/degraded/compacted/cleared/
 *   epoch_unknown/interrupted/error）：hook 派生 no_session/loading/error，纯函数派生 rest；组件按态渲染。
 * - `epoch_unknown`：后端报 `hasAppliedCompaction=true` 但 seq/时间边界全缺 → 不以旧值冒充 ready，
 *   可展示旧 tokens 但标「可能为压缩前」，不给百分比/水位。
 *
 * 本文件是纯逻辑测试（jsdom 例外，AGENTS §4.8 U-3=A）的被测对象；hook 与组件只消费这些函数。
 */

/** 阈值（含端点）：≤lowMax 淡绿；≤midMax 淡黄；其余淡红。 */
export const CONTEXT_THRESHOLDS = { lowMax: 30, midMax: 70 } as const

export type ContextLevel = 'low' | 'mid' | 'high' | 'unknown'

/** 显式状态机（不得压扁；不得用旧值冒充新态）。 */
export type ContextUsageState =
  | 'no_session'
  | 'loading'
  | 'empty'
  | 'ready'
  | 'degraded'
  | 'compacted'
  | 'cleared'
  | 'epoch_unknown'
  | 'interrupted'
  | 'error'

/** 主进程只读分母投影（与 main `ProviderLimitsMap` 同形）。 */
export interface ProviderLimitEntry {
  context: number | null
}
export interface ProviderLimitsMap {
  models: Record<string, ProviderLimitEntry>
  asOf: number
}

/** 派生所需的最小消息结构面（`Message` 结构兼容）。 */
export interface ContextUsageMessage {
  role?: string
  usage?: unknown
  model?: { id?: string; name?: string; provider?: string } | null
  /** 历史消息的扁平模型 id（主进程 `kernelMessagesToPersisted` 写入；无 `model` 对象时用）。 */
  modelId?: string
  /** 核 per-aggregate 单调 seq（边界比较用）。 */
  seq?: number
  /** 消息类型：`'clear'` = 清空/新上下文边界标记（chatbox；agent 无）。 */
  type?: string
  /** 消息状态（中断态识别用；`interrupted` / `error` …）。 */
  status?: string
  createdAt?: string
  updatedAt?: string
}

export interface ContextUsageTokenFields {
  input: number | null
  output: number | null
  total: number | null
  reasoning: number | null
  cacheRead: number | null
  cacheWrite: number | null
}

/** 最近一次压缩纪元（seq 权威、时间戳兜底）。 */
export interface ContextEpoch {
  /** 压缩边界 seq（= 核 `operation.upto_seq`；缺失则用时间戳）。 */
  lastCompactedSeq?: number | null
  /** 压缩完成时间（ms；seq 缺失时的时间戳兜底）。 */
  lastCompactedAt?: number | null
  /** 后端报告「历史已压缩」（即使边界不可判定）。 */
  hasAppliedCompaction?: boolean
}

/** 统一上下文边界：压缩 seq/时间 + 清空数组位置（latest 语义）。 */
export interface ContextBoundary {
  epoch?: ContextEpoch | null
  /** 最后一条 `type:'clear'` 消息在数组中的下标；缺省/-1 = 无清空边界。 */
  clearIndex?: number
}

export interface ContextUsageView {
  /** 显式状态机（组件按态渲染）。 */
  state: ContextUsageState
  hasUsage: boolean
  inputTokens: number | null
  outputTokens: number | null
  reasoningTokens: number | null
  cacheReadTokens: number | null
  cacheWriteTokens: number | null
  totalTokens: number | null
  limitContext: number | null
  percent: number | null
  level: ContextLevel
  /** 上限未知 / 暂不可算（percent 为 null）。 */
  degraded: boolean
  /** 用量归属模型 ref（消息模型优先，回退选中模型）。 */
  modelRef: string | null
  /** 已压缩且边界之后尚无新 assistant（显示「已压缩/待下一轮」，不显示旧大数）。 */
  compacted: boolean
  /** 已清空/新上下文且边界之后尚无新 assistant（显示「已清空/待下一轮」）。 */
  cleared: boolean
  /** 最后一条 assistant 状态为中断态（显示「已中断」）。 */
  interrupted: boolean
  /** 后端报告已压缩但边界不可判定（seq/时间戳都缺，不伪造）。 */
  epochUnknown: boolean
  provider: string | null
  modelName: string | null
  lastActiveAt: string | null
}

const CONTEXT_COLORS: Record<ContextLevel, string> = {
  low: '#52c41a', // 淡绿
  mid: '#faad14', // 淡黄
  high: '#f5222d', // 淡红
  unknown: '#bfbfbf' // 灰（降级）
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function numField(source: Record<string, unknown>, key: string): number | null {
  const value = source[key]
  return typeof value === 'number' && Number.isFinite(value) ? value : null
}

/**
 * 从一条消息的 `usage` 读取 token 字段（缺一即 null，不臆造）。
 *
 * provider-aware 真上传输入：
 * - `prompt_tokens`（OpenAI 兼容）优先，已含 cache，**不再相加**；
 * - 缺失时回退 `input_tokens` / `inputTokens`（Anthropic 风格：与 cache 分离）；
 * - 若同时有 `cache_read_input_tokens` / `cache_creation_input_tokens` 等分离字段，
 *   按 provider 规则**求和**（`input_tokens` 为未含 cache 的输入），且绝不重复计
 *   （仅在使用分离字段回退分支时求和）；
 * - 未知 → null（降级，不伪造）。
 */
export function readUsageTokens(usage: unknown): ContextUsageTokenFields {
  const rec = isRecord(usage) ? usage : {}
  const promptDetails = isRecord(rec.prompt_tokens_details) ? rec.prompt_tokens_details : {}
  const completionDetails = isRecord(rec.completion_tokens_details) ? rec.completion_tokens_details : {}

  const cacheRead =
    numField(promptDetails, 'cached_tokens') ??
    numField(rec, 'cache_read_input_tokens') ??
    numField(rec, 'cacheReadInputTokens')
  const cacheWrite =
    numField(promptDetails, 'cache_creation_input_tokens') ??
    numField(rec, 'cache_creation_input_tokens') ??
    numField(rec, 'cacheCreationInputTokens')

  const promptTokens = numField(rec, 'prompt_tokens') ?? numField(rec, 'promptTokens')
  let input: number | null
  if (promptTokens != null) {
    // OpenAI 兼容：prompt_tokens 已是整包输入（含 cache），不再叠加。
    input = promptTokens
  } else {
    // 非 OpenAI：input_tokens 为未含 cache 的输入，按分离字段求和（绝不重复计）。
    const rawInput = numField(rec, 'input_tokens') ?? numField(rec, 'inputTokens')
    if (rawInput != null) {
      const separatedCache = (cacheRead ?? 0) + (cacheWrite ?? 0)
      input = rawInput + separatedCache
    } else {
      input = null
    }
  }
  // R4：0 / 非正数不是「有效 usage」，一律视为无（null），避免下游把 0 误当有效值。
  if (input != null && (!Number.isFinite(input) || input <= 0)) input = null

  return {
    input,
    output: numField(rec, 'completion_tokens') ?? numField(rec, 'completionTokens') ?? numField(rec, 'output_tokens'),
    total: numField(rec, 'total_tokens') ?? numField(rec, 'totalTokens'),
    reasoning:
      numField(rec, 'thoughts_tokens') ??
      numField(rec, 'reasoning_tokens') ??
      numField(completionDetails, 'reasoning_tokens'),
    cacheRead,
    cacheWrite
  }
}

/** 分母归一：仅接受正整数，其它一律 null（不伪造）。 */
function normalizeLimit(limit: number | null | undefined): number | null {
  return typeof limit === 'number' && Number.isInteger(limit) && limit > 0 ? limit : null
}

/** 百分比 = round(input/limit*100)；任一缺失/非法 → null。 */
export function contextPercent(input: number | null, limit: number | null): number | null {
  const normLimit = normalizeLimit(limit)
  if (input == null || normLimit == null || !Number.isFinite(input)) return null
  return Math.round((input / normLimit) * 100)
}

/** 阈值 → 配色等级。 */
export function contextLevel(percent: number | null): ContextLevel {
  if (percent == null || !Number.isFinite(percent)) return 'unknown'
  if (percent <= CONTEXT_THRESHOLDS.lowMax) return 'low'
  if (percent <= CONTEXT_THRESHOLDS.midMax) return 'mid'
  return 'high'
}

/** 配色等级 → 具体颜色（三段 + 降级灰）。 */
export function contextColor(level: ContextLevel): string {
  return CONTEXT_COLORS[level]
}

/** 用量归属模型 ref（展示）：`model.id` → 扁平 `modelId` → 回退（选中模型）。 */
export function resolveMessageModelRef(
  message: ContextUsageMessage | null | undefined,
  fallbackRef?: string | null
): string | null {
  const modelId = message?.model?.id
  if (typeof modelId === 'string' && modelId.length > 0) return modelId
  const flat = message?.modelId
  if (typeof flat === 'string' && flat.length > 0) return flat
  return fallbackRef ?? null
}

/** 纪元是否带可用信号（seq 或时间戳，或至少报告已压缩）。 */
export function epochHasSignal(epoch: ContextEpoch | null | undefined): boolean {
  if (!epoch) return false
  if (typeof epoch.lastCompactedSeq === 'number' && Number.isFinite(epoch.lastCompactedSeq)) return true
  if (typeof epoch.lastCompactedAt === 'number' && Number.isFinite(epoch.lastCompactedAt)) return true
  return epoch.hasAppliedCompaction === true
}

/** 纪元是否带可比较边界（seq 或时间戳；仅 hasAppliedCompaction 不算）。 */
export function epochHasBoundary(epoch: ContextEpoch | null | undefined): boolean {
  if (!epoch) return false
  if (typeof epoch.lastCompactedSeq === 'number' && Number.isFinite(epoch.lastCompactedSeq)) return true
  return typeof epoch.lastCompactedAt === 'number' && Number.isFinite(epoch.lastCompactedAt)
}

function messageSeq(message: ContextUsageMessage): number | null {
  return typeof message.seq === 'number' && Number.isFinite(message.seq) ? message.seq : null
}

function messageTime(message: ContextUsageMessage): number | null {
  const raw = message.updatedAt ?? message.createdAt
  if (typeof raw !== 'string') return null
  const parsed = Date.parse(raw)
  return Number.isFinite(parsed) ? parsed : null
}

/**
 * 判定消息相对压缩纪元的位置：
 * - `after`：可证明在边界之后；
 * - `before`：可证明在边界之前（含等于边界）；
 * - `unknown`：既无 seq 也无时间戳可比（保守：视为不可证明在边界之后）。
 */
export function classifyMessageEpoch(
  message: ContextUsageMessage,
  epoch: ContextEpoch | null | undefined
): 'before' | 'after' | 'unknown' {
  const seqBoundary =
    typeof epoch?.lastCompactedSeq === 'number' && Number.isFinite(epoch.lastCompactedSeq)
      ? epoch.lastCompactedSeq
      : null
  const seq = messageSeq(message)
  if (seqBoundary != null && seq != null) {
    return seq > seqBoundary ? 'after' : 'before'
  }
  const atBoundary =
    typeof epoch?.lastCompactedAt === 'number' && Number.isFinite(epoch.lastCompactedAt) ? epoch.lastCompactedAt : null
  const at = messageTime(message)
  if (atBoundary != null && at != null) {
    return at > atBoundary ? 'after' : 'before'
  }
  return 'unknown'
}

/**
 * 最后一条 `type:'clear'` 消息在数组中的下标；无则 -1。
 * 该消息及其之前的一切消息都不属于「当前上下文」。
 */
export function findLastClearIndex(messages: readonly ContextUsageMessage[] | undefined | null): number {
  if (!messages || messages.length === 0) return -1
  for (let index = messages.length - 1; index >= 0; index -= 1) {
    if (messages[index]?.type === 'clear') return index
  }
  return -1
}

/** 统一边界解析结果：起算下标 + 边界类型（用于状态标签，取「较晚边界」）。 */
export interface ContextBoundaryResolution {
  /** 当前上下文首个消息的数组下标（之前的消息不属于当前上下文）。 */
  startIndex: number
  /** 较晚边界类型；`none` = 无边界。 */
  kind: 'none' | 'cleared' | 'compacted'
}

/**
 * 解析「较晚边界」以统一 clear 与 compaction（取二者最大边界）。
 *
 * - clear：边界位置 = `clearIndex + 1`（其后为当前上下文）；
 * - compaction：边界位置 = 最后一条「非 after」消息的下一位（unknown 亦保守视为边界）；
 * - `startIndex = max(clearStart, epochStart)`；`kind` 取产生 startIndex 的那一侧（相等时 clear 优先）。
 */
export function resolveContextBoundary(
  messages: readonly ContextUsageMessage[] | undefined | null,
  options?: { epoch?: ContextEpoch | null; clearIndex?: number }
): ContextBoundaryResolution {
  const list = messages ?? []
  const epoch = options?.epoch ?? null
  const clearIndex = options?.clearIndex ?? findLastClearIndex(list)
  const clearStart = clearIndex >= 0 ? clearIndex + 1 : 0
  const epochBoundary = epochHasBoundary(epoch)
  let epochStart = 0
  if (epochBoundary) {
    let lastNotAfter = -1
    for (let index = 0; index < list.length; index += 1) {
      const message = list[index]
      if (!message) continue
      if (classifyMessageEpoch(message, epoch) !== 'after') lastNotAfter = index
    }
    epochStart = lastNotAfter + 1
  }
  const startIndex = Math.max(clearStart, epochStart)
  let kind: 'none' | 'cleared' | 'compacted' = 'none'
  if (epochBoundary && epochStart > clearStart) kind = 'compacted'
  else if (clearIndex >= 0) kind = 'cleared'
  else if (epochBoundary) kind = 'compacted'
  return { startIndex, kind }
}

/**
 * 最后一条「边界之后、带 token（真上传输入>0）」的 assistant 消息。
 *
 * 边界统一由 `resolveContextBoundary` 求「较晚边界」（clear 与 compaction 取最大）；
 * 只统计 startIndex 之后的消息，不回退到边界之前的旧值。返回 null 表示「边界之后无可用 usage」，
 * 由 `computeContextUsage` 依据边界类型判 `compacted` / `cleared` / `epoch_unknown`。
 */
export function findLastAssistantUsage(
  messages: readonly ContextUsageMessage[] | undefined | null,
  options?: { epoch?: ContextEpoch | null; clearIndex?: number }
): { message: ContextUsageMessage; usage: unknown } | null {
  if (!messages || messages.length === 0) return null
  const { startIndex } = resolveContextBoundary(messages, options)
  for (let index = messages.length - 1; index >= startIndex; index -= 1) {
    const message = messages[index]
    if (!message) continue
    if (message.role !== 'assistant') continue
    const fields = readUsageTokens(message.usage)
    if (fields.input != null && fields.input > 0) return { message, usage: message.usage }
  }
  return null
}

/** 分母解析：`limits.models[ref].context`（合法 int>0）或 null。 */
export function resolveLimitForRef(
  limits: ProviderLimitsMap | undefined | null,
  ref: string | null | undefined
): number | null {
  if (!limits || !ref) return null
  const entry = limits.models?.[ref]
  return normalizeLimit(entry?.context)
}

/**
 * 复合模型分母解析（候选顺序，命中即返回）：
 * `provider:model`（复合键）→ `modelId` → `model.name` → 选中模型回退。
 * 历史消息无 `model.provider` 时，可用 `providerHint`（同 topic 其他 assistant / 选中模型 provider）
 * 补出复合键；解析不到合法值 → null（降级，不用错误分母）。
 */
export function resolveLimitForMessage(
  message: ContextUsageMessage | null | undefined,
  limits: ProviderLimitsMap | undefined | null,
  selectedModelRef?: string | null,
  providerHint?: string | null
): number | null {
  if (!limits) return null
  const modelId = message?.model?.id ?? message?.modelId ?? null
  const provider = message?.model?.provider ?? providerHint ?? null
  const name = message?.model?.name ?? null
  const candidates: string[] = []
  if (provider && modelId) candidates.push(`${provider}:${modelId}`)
  if (modelId) candidates.push(modelId)
  if (name) candidates.push(name)
  if (selectedModelRef) candidates.push(selectedModelRef)
  for (const ref of candidates) {
    const limit = resolveLimitForRef(limits, ref)
    if (limit != null) return limit
  }
  return null
}

/**
 * 推导 histories 的 provider 提示（R2）：历史消息落库只有扁平 modelId、无 `model.provider`，
 * 用同 topic 最近一条带 provider 的 assistant（含命中消息自身）补出复合键；都没有 → 回退入参 provider。
 * 不保证正确时宁可降级（解析不到复合键仍走裸键/选中回退），不臆造 provider。
 */
export function resolveProviderHint(
  messages: readonly ContextUsageMessage[] | undefined | null,
  message?: ContextUsageMessage | null,
  fallbackProvider?: string | null
): string | null {
  const own = message?.model?.provider
  if (typeof own === 'string' && own.length > 0) return own
  if (messages) {
    for (let index = messages.length - 1; index >= 0; index -= 1) {
      const provider = messages[index]?.model?.provider
      if (typeof provider === 'string' && provider.length > 0) return provider
    }
  }
  return fallbackProvider ?? null
}

/** 拆分会话模型串 `provider:model`（首个冒号，容忍 model 含后续冒号）。 */
export function parseSessionModel(sessionModel: string | null | undefined): { provider?: string; modelId?: string } {
  if (!sessionModel || typeof sessionModel !== 'string') return {}
  const separator = sessionModel.indexOf(':')
  if (separator <= 0) return { modelId: sessionModel }
  return { provider: sessionModel.slice(0, separator), modelId: sessionModel.slice(separator + 1) }
}

/** agent 会话 topic 前缀（与 `@renderer/utils/agentSession` 同值；此处内联保持本模块零依赖）。 */
const AGENT_SESSION_TOPIC_PREFIX = 'agent-session:'

/**
 * 解析消息视图所属 topic id（纯函数，无 React / store 依赖）：
 * - `topicId` 非空 → 原样返回（首页 home topic 直传）；
 * - 否则 `sessionId` 非空 → `agent-session:<sessionId>`（agent 会话兼容旧路径）；
 * - 都空 → 空串（调用方据此优雅降级为无消息视图）。
 */
export function resolveContextTopicId({
  sessionId,
  topicId
}: {
  sessionId?: string | null
  topicId?: string | null
}): string {
  if (topicId) return topicId
  if (sessionId) return `${AGENT_SESSION_TOPIC_PREFIX}${sessionId}`
  return ''
}

/** 由 topic / 加载态 / 失败态派生 hook 级状态覆盖（否则交给纯函数按边界推导）。 */
export function deriveStateHint(input: {
  hasTopic: boolean
  loaded: boolean
  loading: boolean
  unavailable: boolean
  hasMessages: boolean
}): 'no_session' | 'loading' | 'error' | null {
  if (!input.hasTopic) return 'no_session'
  if (input.unavailable && !input.hasMessages) return 'error'
  if (!input.loaded && !input.hasMessages && input.loading) return 'loading'
  if (!input.loaded && !input.hasMessages && !input.loading) return input.unavailable ? 'error' : 'loading'
  return null
}

/** 合并「信封持久纪元」与「实时压缩状态」为单一纪元（seq/时间戳各取最大）。 */
export function mergeContextEpoch(
  envelope:
    | { lastCompactedSeq?: number | null; lastCompactedAt?: number | null; hasAppliedCompaction?: boolean }
    | undefined,
  live:
    | { uptoSeq?: number | null; updatedAtMs?: number | null; hasAppliedCompaction?: boolean; succeeded?: boolean }
    | undefined
): ContextEpoch | null {
  const seqs: number[] = []
  const ats: number[] = []
  if (typeof envelope?.lastCompactedSeq === 'number' && Number.isFinite(envelope.lastCompactedSeq)) {
    seqs.push(envelope.lastCompactedSeq)
  }
  if (typeof envelope?.lastCompactedAt === 'number' && Number.isFinite(envelope.lastCompactedAt)) {
    ats.push(envelope.lastCompactedAt)
  }
  if (live?.succeeded) {
    if (typeof live.uptoSeq === 'number' && Number.isFinite(live.uptoSeq) && live.uptoSeq >= 0) {
      seqs.push(live.uptoSeq)
    }
    if (typeof live.updatedAtMs === 'number' && Number.isFinite(live.updatedAtMs) && live.updatedAtMs > 0) {
      ats.push(live.updatedAtMs)
    }
  }
  const hasApplied = Boolean(envelope?.hasAppliedCompaction || live?.hasAppliedCompaction || seqs.length || ats.length)
  if (!hasApplied) return null
  return {
    lastCompactedSeq: seqs.length > 0 ? Math.max(...seqs) : null,
    lastCompactedAt: ats.length > 0 ? Math.max(...ats) : null,
    hasAppliedCompaction: true
  }
}

const INTERRUPTED_STATUSES = new Set(['interrupted', 'error'])

function isInterruptedStatus(status: string | undefined): boolean {
  return typeof status === 'string' && INTERRUPTED_STATUSES.has(status)
}

export interface ComputeContextUsageOptions {
  /** 当前选中模型 ref（仅当消息自身无模型时回退分母）。 */
  selectedModelRef?: string | null
  /** 压缩纪元（最近一次压缩边界）。 */
  epoch?: ContextEpoch | null
  /** 清空/新上下文边界（最后一条 `type:'clear'` 的数组下标；-1/缺省 = 无）。 */
  clearIndex?: number
  /** 展示回退（消息缺 model 时）。 */
  provider?: string | null
  modelName?: string | null
  /** 外部状态覆盖（hook 派生 no_session/loading/error 时用；纯函数默认按边界推导）。 */
  stateHint?: 'no_session' | 'loading' | 'error' | null
}

/** 汇总为组件视图模型。分母按「产生 usage 的消息模型」解析，见文件头口径。 */
export function computeContextUsage(
  messages: readonly ContextUsageMessage[] | undefined | null,
  limits: ProviderLimitsMap | null | undefined,
  options?: ComputeContextUsageOptions
): ContextUsageView {
  const selectedRef = options?.selectedModelRef ?? null
  const epoch = options?.epoch ?? null
  const clearIndex = options?.clearIndex ?? findLastClearIndex(messages)
  const epochUnknown = Boolean(
    epoch?.hasAppliedCompaction &&
      !(typeof epoch.lastCompactedSeq === 'number' && Number.isFinite(epoch.lastCompactedSeq)) &&
      !(typeof epoch.lastCompactedAt === 'number' && Number.isFinite(epoch.lastCompactedAt))
  )
  // R1：边界不可判定时不按压缩过滤（无法证明在边界之后），但绝不以旧值冒充 ready。
  const epochForFiltering = epochUnknown ? null : epoch
  const boundary = resolveContextBoundary(messages, { epoch: epochForFiltering, clearIndex })

  const found = findLastAssistantUsage(messages, { epoch: epochForFiltering, clearIndex })
  const providerHint = resolveProviderHint(messages, found?.message, options?.provider ?? null)

  const baseFallback = {
    hasUsage: false,
    inputTokens: null,
    outputTokens: null,
    reasoningTokens: null,
    cacheReadTokens: null,
    cacheWriteTokens: null,
    totalTokens: null,
    level: 'unknown' as ContextLevel,
    degraded: true,
    epochUnknown,
    provider: options?.provider ?? null,
    modelName: options?.modelName ?? null,
    lastActiveAt: null
  }

  if (!found) {
    const fallbackLimit = resolveLimitForRef(limits, selectedRef)
    // 边界之后无 usage：按较晚边界类型判态（不回退旧值）；边界不可判定 → epoch_unknown。
    let state: ContextUsageState = 'empty'
    if (options?.stateHint) state = options.stateHint
    else if (boundary.kind === 'cleared') state = 'cleared'
    else if (boundary.kind === 'compacted') state = 'compacted'
    else if (epochUnknown) state = 'epoch_unknown'
    return {
      ...baseFallback,
      state,
      limitContext: fallbackLimit,
      percent: null,
      modelRef: selectedRef,
      compacted: state === 'compacted',
      cleared: state === 'cleared',
      interrupted: false
    }
  }

  const tokens = readUsageTokens(found.usage)
  const modelRef = resolveMessageModelRef(found.message, selectedRef)
  const limit = resolveLimitForMessage(found.message, limits, selectedRef, providerHint)
  const rawPercent = contextPercent(tokens.input, limit)
  const interrupted = isInterruptedStatus(found.message.status)

  let state: ContextUsageState
  if (options?.stateHint) state = options.stateHint
  else if (epochUnknown) state = 'epoch_unknown'
  else if (interrupted) state = 'interrupted'
  else if (rawPercent == null) state = 'degraded'
  else state = 'ready'

  // R1：纪元不可判定 → 保留旧 tokens 供参考，但不给百分比/水位（绝不以 ready 呈现）。
  const percent = epochUnknown ? null : rawPercent
  const degraded = epochUnknown ? true : rawPercent == null

  return {
    state,
    hasUsage: true,
    inputTokens: tokens.input,
    outputTokens: tokens.output,
    reasoningTokens: tokens.reasoning,
    cacheReadTokens: tokens.cacheRead,
    cacheWriteTokens: tokens.cacheWrite,
    totalTokens: tokens.total,
    limitContext: limit,
    percent,
    level: contextLevel(percent),
    degraded,
    modelRef,
    compacted: false,
    cleared: false,
    interrupted,
    epochUnknown,
    provider: found.message.model?.provider ?? options?.provider ?? null,
    modelName:
      found.message.model?.name ??
      found.message.model?.id ??
      found.message.modelId ??
      options?.modelName ??
      null,
    lastActiveAt: found.message.updatedAt ?? found.message.createdAt ?? null
  }
}
