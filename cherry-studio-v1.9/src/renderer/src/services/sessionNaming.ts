/**
 * F-04 G2/G3（2026-11-09）：Eureka 会话命名纪律 —— 校验器 + 有界重试 + 降级登记。
 *
 * 定位：命名链的**纯逻辑层**（无 React / store / 网络依赖，便于单测与红先证）。
 * - 触发层仍在既有 `useTopic.autoRenameTopic`（chat topic）与
 *   `messageThunk.renameAgentSessionIfNeeded`（agent session）；二者共用
 *   `ApiService.fetchMessagesSummary` 的 quick-model 路由。
 * - 本模块不改变「谁触发命名」，只改变「命名结果是否被接受」：
 *   合法 → 采用；非法 → **带纠正提示重试**；仅当 API 通讯不可用（或重试耗尽）
 *   才降级并**显式登记**（不静默）。
 *
 * 纪律来源：`.eureka/config/naming-prompt.md`（f29 WP9）。本文件的常量是其在
 * 命名链上的可执行投影，二者语义须一致（改一处须同步另一处并留痕）。
 */

/** 产品口径最短长度（可见字符 / 码点）。 */
export const SESSION_NAME_MIN = 4
/** 产品口径最长长度（可见字符 / 码点）。 */
export const SESSION_NAME_MAX = 40
/** 容忍硬上限：超过即判非法（不采用）。 */
export const SESSION_NAME_HARD_MAX = 48
/** 有界重试上限：避免模型持续输出非法名导致命名链挂死（超限 = 登记后降级）。 */
export const SESSION_NAME_MAX_ATTEMPTS = 3

/** 泛名黑名单（小写比较）：不承载「委派任务 = 动作 + 对象」。 */
const GENERIC_NAMES = new Set([
  '未命名',
  'untitled',
  'new topic',
  '新话题',
  '默认话题',
  'default topic',
  'new session',
  '新会话',
  '任务',
  '对话',
  'chat',
  'session',
  'subagent',
  'todo',
  'gn-004',
  'gn004',
  'geass',
  'homura',
  'eureka'
])

const CONTROL_CHARS = /[\u0000-\u001F\u007F]/
const EMOJI = /\p{Extended_Pictographic}/gu

/**
 * 占位名集合（小写整串匹配）：这些名字表示「尚未被真正命名」，
 * 只允许在占位态下尝试自动命名；一旦被命名（含人类手工编辑 / 手工「生成话题名」）
 * 即永久冻结，任何自动路径不得再次改名。
 */
const PLACEHOLDER_NAMES = new Set([
  '未命名',
  'untitled',
  'new topic',
  '新话题',
  '默认话题',
  'default topic',
  'new session',
  'child session',
  '新会话',
  '会话',
  '任务',
  '对话',
  'chat',
  'session',
  'subagent',
  'eureka'
])


export interface SessionNameValidation {
  ok: boolean
  /** 归一化后的候选名（即使非法也返回，供日志/降级研判）。 */
  name: string
  /** 非法原因码（ok=false 时）。 */
  reason?: string
}

/** 归一化：去控制符/换行、去包裹引号、收缩空白。不改变语义内容。 */
export function normalizeSessionName(raw: string): string {
  let s = (raw ?? '').replace(CONTROL_CHARS, ' ').replace(/[\r\n\t]+/g, ' ')
  s = s.replace(/^["'`“”‘’「」《》]+/, '').replace(/["'`“”‘’「」《》]+$/, '')
  s = s.replace(/\s+/g, ' ').trim()
  return s
}

/** 校验（可机判，红先证对端）：长度 / 单行 / 泛名 / 纯标点 / 时间戳 / emoji 过载。 */
export function validateSessionName(raw: string): SessionNameValidation {
  const name = normalizeSessionName(raw)
  if (!name) return { ok: false, name, reason: 'empty' }

  const length = [...name].length
  if (length < SESSION_NAME_MIN) return { ok: false, name, reason: 'too_short' }
  if (length > SESSION_NAME_HARD_MAX) return { ok: false, name, reason: 'too_long_hard' }
  if (length > SESSION_NAME_MAX) return { ok: false, name, reason: 'too_long' }

  const lower = name.toLowerCase()
  if (GENERIC_NAMES.has(lower)) return { ok: false, name, reason: 'generic' }
  // 占位形态统一拒绝（2026-12-10 GN-004 回修）：与 isPlaceholderSessionName 对称，避免
  // 「校验通过但被判占位 → 下轮再次自动改名」的改名环。核默认名（New/Child session - <ISO>）
  // 与分叉标题（fork #n）一律 reason=generic（仍拒绝；仅 reason 码由此前 generic_prefix 归一）。
  if (
    PLACEHOLDER_NAMES.has(lower) ||
    /^(new|child)\s+session\b/i.test(name) ||
    /^fork\s*#\d+/i.test(name)
  ) {
    return { ok: false, name, reason: 'generic' }
  }
  // 纯时间戳 / ISO 开头。
  if (/^\d{4}-\d{2}-\d{2}t/i.test(name) || /^\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}/.test(name)) {
    return { ok: false, name, reason: 'timestamp' }
  }
  // 纯标点 / 符号（无可读语义）。
  if (/^[\s\p{P}\p{S}]+$/u.test(name)) return { ok: false, name, reason: 'punct_only' }
  // emoji 过载（>2 个）：纪律要求「不堆叠 emoji」。
  const emojiCount = (name.match(EMOJI) ?? []).length
  if (emojiCount > 2) return { ok: false, name, reason: 'emoji_overload' }

  return { ok: true, name }
}

/**
 * 判定一个当前名是否仍处于「尚未命名（占位）」态。
 *
 * 用于命名稳定门（2026-12-10 人类裁决）：自动路径仅在占位态下尝试命名；
 * 一旦命名成功即永久冻结。`options.defaultNames` 传入的任意名字（如 agent 默认名、
 * i18n 各语言的 topic 默认名）也视为占位（整串、trim、大小写不敏感）。
 *
 * 注意：历史坏名（如 `未命名: 子任务 1`）**不**视为占位——它们是「已命名的既成事实」，
 * 按「历史数据不动」采用只向前生效，不再自动改写。
 */
export function isPlaceholderSessionName(raw: string, options?: { defaultNames?: Iterable<string> }): boolean {
  const name = normalizeSessionName(raw ?? '')
  if (!name) return true

  const lower = name.toLowerCase()
  if (PLACEHOLDER_NAMES.has(lower)) return true

  if (options?.defaultNames) {
    for (const candidate of options.defaultNames) {
      if (candidate == null) continue
      const normalized = normalizeSessionName(String(candidate)).toLowerCase()
      if (normalized && normalized === lower) return true
    }
  }

  // 核默认名（New session - <ISO> / Child session - <ISO>）。
  if (/^(new|child)\s+session\b/i.test(name)) return true
  // 分叉标题（fork #1 / fork #1 (fork #2)）：视为尚未命名，首次对话后可命名一次。
  if (/^fork\s*#\d+/i.test(name)) return true
  // 纯时间戳 / ISO 开头。
  if (/^\d{4}-\d{2}-\d{2}t/i.test(name) || /^\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}/.test(name)) return true

  return false
}

/**
 * 自动命名尝试门（wiring 提取，2026-12-10 GN-004 回修）：
 * - `force === true`（人类手动「生成话题名」）→ 恒 true（绕过占位门，保留人工能力）；
 * - 否则 = 当前名是否为占位名（`isPlaceholderSessionName`）。
 *
 * 语义与 `messageThunk.renameAgentSessionIfNeeded` 内联判据等价，仅提取为可测纯函数，
 * 供单测锁定「已命名即冻结」的 wiring 决策。
 */
export function shouldAttemptAutoRename(
  currentName: string,
  options?: { force?: boolean; defaultNames?: Iterable<string> }
): boolean {
  if (options?.force === true) return true
  return isPlaceholderSessionName(currentName, { defaultNames: options?.defaultNames })
}

/**
 * 选择命名上下文 = 首轮问答：首条 user 消息 + 其后首条 assistant 消息。
 * - 无 assistant → 只返回该 user；
 * - 无 user → 返回前 2 条消息；
 * - 空输入 → `[]`。
 *
 * 不修改入参（`slice` / 新数组）。
 */
export function selectNamingContext<T extends { role?: string }>(messages: ReadonlyArray<T> | null | undefined): T[] {
  if (!Array.isArray(messages) || messages.length === 0) return []

  const firstUserIndex = messages.findIndex((message) => message?.role === 'user')
  if (firstUserIndex === -1) return messages.slice(0, 2)

  const result: T[] = [messages[firstUserIndex]]
  for (let i = firstUserIndex + 1; i < messages.length; i++) {
    if (messages[i]?.role === 'assistant') {
      result.push(messages[i])
      break
    }
  }
  return result
}

/** 末尾「父: 子任务 N」片段（全/半角冒号）；用于降级兜底幂等剥离。 */
const SUBTASK_TAIL = /[:：]\s*子任务\s*\d+\s*$/u
/** 末尾「: 子任务」无序号残片（前一轮剥离数字尾巴后可能残留）。 */
const DANGLING_SUBTASK_TAIL = /[:：]\s*子任务\s*$/u
/** 剥离尾巴后可能残留的末尾标点/空白（含全/半角冒号与常见分隔符）。 */
const TRAILING_PUNCT = /[\s:：,，.。;；、|｜\-—]+$/u

/**
 * 幂等剥离输入末尾已有的 `[:：] 子任务 N`（及残留 `: 子任务`）尾巴。
 *
 * 用途：降级兜底 `fallbackSessionName` 的父头来源。若把「已降级过的 currentName」
 * 直接当父头再拼 `: 子任务 N`，会无限累积「子任务」并产生 `: :` 双冒号
 * （agents.db 实存 `未命名: 子任务 1: : 子任务 1` / `eureka: 子任务 : 子任务 1`）。
 * 剥离后对同一输入重复调用结果稳定。
 */
export function stripSubtaskTail(raw: string): string {
  let s = normalizeSessionName(raw ?? '')
  let prev: string
  do {
    prev = s
    s = s.replace(SUBTASK_TAIL, '').replace(DANGLING_SUBTASK_TAIL, '').replace(TRAILING_PUNCT, '').trim()
  } while (s !== prev)
  return s
}

/** 降级名：`父任务: 子任务 N`（父任务缺省用「会话」），保证长度合法。 */
export function fallbackSessionName(parentName: string | undefined, seq: number): string {
  const parent = stripSubtaskTail(parentName ?? '')
  const head = parent ? parent.slice(0, 12) : '会话'
  const n = Number.isFinite(seq) && seq > 0 ? Math.floor(seq) : 1
  const name = normalizeSessionName(`${head}: 子任务 ${n}`)
  return [...name].length > SESSION_NAME_MAX ? [...name].slice(0, SESSION_NAME_MAX).join('') : name
}

/** 正文块类型常量（与 MessageBlockType.MAIN_TEXT 同值；此处避免引入运行时枚举依赖）。 */
const MAIN_TEXT_BLOCK_TYPE = 'main_text'

/** 单条内容兜底名归一化：清理标记 / 限长 4–40 / 句读边界收束；非法返回空串。 */
function sanitizeContentName(raw: string): string {
  let s = normalizeSessionName(raw)
  // 去掉行首 markdown 标题 / 引用 / 列表 / 代码围栏标记，避免名字以符号开头。
  s = s.replace(/^[#>`~\-*+\s]+/u, '').replace(/\s+/gu, ' ').trim()
  if (!s) return ''
  const chars = [...s]
  if (chars.length > SESSION_NAME_MAX) {
    s = chars.slice(0, SESSION_NAME_MAX).join('')
    // 尽量在句读边界收束（但不短于最小值），否则硬截断。
    const boundary = Math.max(...['。', '！', '？', '；', '!', '?', ';', '，', ','].map((p) => s.lastIndexOf(p)))
    if (boundary + 1 >= SESSION_NAME_MIN) s = s.slice(0, boundary + 1)
  }
  s = s.replace(TRAILING_PUNCT, '').trim()
  const validation = validateSessionName(s)
  return validation.ok ? validation.name : ''
}

/**
 * 从会话自身消息内容推导降级兜底名（缺陷 C1 修复：兜底必须「内容相关」，不得是 agent 编号）。
 *
 * 规则：取首条 user 消息（无则首条有正文的消息）的 main_text 块正文，归一化 + 限长 4–40；
 * 无可用正文 / 结果非法 → 返回空串（调用方据此**不写**，保持原名，避免写入无意义名）。
 *
 * @param messages 会话消息（仅用 id / role）。
 * @param blocks 与消息对应的块（仅用 messageId / type / content）。
 */
export function deriveContentSessionName(
  messages: ReadonlyArray<{ id: string; role?: string }> | null | undefined,
  blocks: ReadonlyArray<{ messageId: string; type: string; content?: unknown }> | null | undefined
): string {
  if (!Array.isArray(messages) || messages.length === 0) return ''

  const textByMessageId = new Map<string, string>()
  for (const block of blocks ?? []) {
    if (!block || block.type !== MAIN_TEXT_BLOCK_TYPE) continue
    const content = typeof block.content === 'string' ? block.content : ''
    if (!content.trim()) continue
    const prev = textByMessageId.get(block.messageId)
    textByMessageId.set(block.messageId, prev ? `${prev}\n\n${content}` : content)
  }

  const firstUser = messages.find((message) => message?.role === 'user')
  const ordered = firstUser
    ? [firstUser, ...messages.filter((message) => message !== firstUser)]
    : messages

  for (const message of ordered) {
    const raw = textByMessageId.get(message.id)
    if (!raw) continue
    const name = sanitizeContentName(raw)
    if (name) return name
  }
  return ''
}

/** 纠正提示：附在重试请求后，明确纪律与上次失败原因（短、可操作）。 */
export function buildCorrectiveSuffix(reason: string): string {
  return [
    '',
    '上一次输出未通过命名纪律校验（' + reason + '）。',
    '请只输出一个符合纪律的会话名：4–40 个可见字符、单行；说清「动作 + 对象」；',
    '不要泛名（未命名/new session/任务/subagent 等）、不要模型名/时间戳/随机串、不要堆叠 emoji；',
    '只输出名字本身，不加引号与解释。'
  ].join('\n')
}

export interface NamingCallResult {
  text: string | null
  error?: string
}

export interface ResolveValidatedNameOptions {
  /** 命名调用（注入以便测试）；suffix 为纠正提示（首次 undefined）。 */
  call: (correctiveSuffix: string | undefined) => Promise<NamingCallResult>
  /** 降级名兜底工厂（API 不可用 / 重试耗尽时使用）。 */
  fallback: () => string
  /** 有界重试上限（默认 SESSION_NAME_MAX_ATTEMPTS）。 */
  maxAttempts?: number
  /** 通讯不可用判定（默认见 defaultIsApiUnavailable）。 */
  isApiUnavailable?: (error: string | undefined) => boolean
  /** 降级登记回调（不得静默降级：调用方须记录）。 */
  onDegrade?: (info: { reason: string; attempts: number; name: string }) => void
}

export type ResolveValidatedNameOutcome =
  | { ok: true; name: string; attempts: number; degraded: false }
  | { ok: false; name: string; attempts: number; degraded: true; reason: string }

/**
 * 默认通讯不可用判定：只有**通讯层**失败才降级。
 * - `no_response`（模型空回复）→ 视为可重试，不降级；
 * - `no_api_key` / 网络 / 超时 / 中止 / 5xx → 通讯或配置不可用，降级并登记。
 */
export function defaultIsApiUnavailable(error: string | undefined): boolean {
  if (!error) return false
  // 缺陷 B 修复（2026-12-09）：浏览器 fetch 失败抛 `TypeError: Failed to fetch`（词序不同于
  // Node 的 `fetch failed`），旧正则未命中 → 被当空回复重试 3 次。此处覆盖浏览器/Node 两侧
  // 网络失败词形（大小写不敏感）。
  return /no_api_key|network|timeout|timed out|abort|fetch failed|failed to fetch|load failed|networkerror|network request failed|typeerror|econn|enotfound|eai_again|socket|unavailable|\b(401|403|429|500|502|503|504)\b/i.test(
    error
  )
}

/**
 * 解析出一个通过纪律校验的会话名。
 * 重试策略：非法输出 → 带纠正提示重试（有界）；通讯不可用 → 立即降级并登记。
 */
export async function resolveValidatedSessionName(
  options: ResolveValidatedNameOptions
): Promise<ResolveValidatedNameOutcome> {
  const maxAttempts = Math.max(1, Math.floor(options.maxAttempts ?? SESSION_NAME_MAX_ATTEMPTS))
  const isApiUnavailable = options.isApiUnavailable ?? defaultIsApiUnavailable
  let lastReason = 'empty'

  for (let attempt = 1; attempt <= maxAttempts; attempt++) {
    const suffix = attempt === 1 ? undefined : buildCorrectiveSuffix(lastReason)
    let result: NamingCallResult
    try {
      result = await options.call(suffix)
    } catch (error) {
      const reason = `api_unavailable:${(error as Error)?.message ?? 'unknown'}`
      const name = options.fallback()
      options.onDegrade?.({ reason, attempts: attempt, name })
      return { ok: false, name, attempts: attempt, degraded: true, reason }
    }

    if (!result || result.text == null) {
      const error = result?.error
      if (isApiUnavailable(error)) {
        const reason = `api_unavailable:${error ?? 'unknown'}`
        const name = options.fallback()
        options.onDegrade?.({ reason, attempts: attempt, name })
        return { ok: false, name, attempts: attempt, degraded: true, reason }
      }
      // 模型空回复（非通讯问题）→ 继续重试。
      lastReason = error ? `empty_response:${error}` : 'empty_response'
      continue
    }

    const validation = validateSessionName(result.text)
    if (validation.ok) {
      return { ok: true, name: validation.name, attempts: attempt, degraded: false }
    }
    lastReason = validation.reason ?? 'invalid'
  }

  // 重试耗尽：仍降级，但**显式登记**（不是静默）。
  const reason = `validator_exhausted:${lastReason}`
  const name = options.fallback()
  options.onDegrade?.({ reason, attempts: maxAttempts, name })
  return { ok: false, name, attempts: maxAttempts, degraded: true, reason }
}
