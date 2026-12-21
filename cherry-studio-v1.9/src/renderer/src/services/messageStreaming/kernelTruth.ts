/**
 * F17 R5 / M3（2026-10-06）：核真相对账器（渲染层直连桥；失败关闭）。
 *
 * 设计对照（R5 设计稿 §2.4.4 + §2.1 判定树）：
 *  - 三查：① GET {bridge}/healthz（桥可达性）；② GET {bridge}/api/session/status
 *    （busy 集；与 K-d 哨兵共用 `probeKernelBusyFromBridge`——同端点同失败关闭纪律）；
 *    ③ GET {bridge}/api/session/:sid/message（本回合痕迹投影，含 time.created/completed
 *    与 step-finish part）。
 *  - 痕迹分级：none / user-only / assistant-open / assistant-completed；
 *    归因判定：busy（busy 集命中）/ done（completed 证据在场）/ truncated（有痕迹未完成）/
 *    absent（零痕迹）/ unreachable（任一探针失败或形状漂移——**无证据不得冒充任何态**）。
 *  - 卡 B 采纳门（供 M4 pull-resume 前置）：B1 completed 证据门（time.completed 或
 *    step-finish；同主进程 `reconcileTurnState` 口径，EurekaAgentService.ts:1365-1390）；
 *    B2 本地映射门（agentSessionId 与核会话同源）；B3 单调性门（核文本 ⊇ 本地已呈现文本）。
 *
 * 纪律：零 public 触碰（渲染层内部模块）；探针全部 5s 超时（与哨兵同源标定）；
 * 旁证通道（核 sqlite）不进产品路径。
 *
 * 变更档：.trae/documents/20261006_模块0_F17R5B2B3断线自愈核心.md。
 */
import {
  probeKernelBusyFromBridge,
  TURN_SENTINEL_CONSTANTS,
  type KernelBusyProbeResult
} from './turnConvergenceSentinel'

export const KERNEL_TRUTH_CONSTANTS = {
  /** 探针超时：与 K-d 哨兵同源（turnConvergenceSentinel PROBE_TIMEOUT_MS=5s；同桥端点族）。 */
  PROBE_TIMEOUT_MS: TURN_SENTINEL_CONSTANTS.PROBE_TIMEOUT_MS,
  /** turnStartedAt 与核消息 time.created 的时钟偏差容忍（同机同钟；防亚秒级与 RTT 误差）。 */
  CLOCK_SLACK_MS: 5_000
} as const

export type KernelTraceClass = 'none' | 'user-only' | 'assistant-open' | 'assistant-completed'

export type KernelAttribution = 'busy' | 'done' | 'truncated' | 'absent' | 'unreachable'

export interface KernelMessageRecord {
  id: string
  type: string
  created: number | null
  completed: number | null
  text: string
  hasStepFinish: boolean
}

export interface KernelAssistantRecord {
  id: string
  created: number
  completed: number | null
  text: string
  hasStepFinish: boolean
}

export interface KernelTruthSnapshot {
  /** 桥可达（/healthz 成功）。 */
  reachable: boolean
  /** 核 busy 探针结果（reachable=false 探针时为 null——不得当「idle」用）。 */
  kernelBusy: boolean | null
  /** 本回合痕迹分级（busy 分支不拉消息投影 ⇒ none）。 */
  traces: KernelTraceClass
  attribution: KernelAttribution
  /** 最近一条本回合 assistant 记录（done/truncated 类证据源）。 */
  lastAssistant: KernelAssistantRecord | null
}

export interface KernelTruthInput {
  bridgeBaseUrl: string | null | undefined
  kernelSessionId: string | null | undefined
  turnStartedAt: number
  fetchFn?: typeof fetch
  timeoutMs?: number
}

const unreachableTruth = (kernelBusy: boolean | null = null): KernelTruthSnapshot => ({
  reachable: false,
  kernelBusy,
  traces: 'none',
  attribution: 'unreachable',
  lastAssistant: null
})

/** 文本归一（单调性比较用；忽略空白差异——送显/投影排版容差，同 B1 判读器口径）。 */
const normText = (s: unknown): string => (typeof s === 'string' ? s.replace(/\s+/g, '') : '')

/**
 * 桥投影解析（`{data: [...]}` 或裸数组；条目 `{id, type, time, content}`——U0
 * `_project_message` 形状，u0_kernel_adapter.py:508-600）。形状非法 ⇒ null（无证据）。
 */
export const parseKernelMessages = (raw: unknown): KernelMessageRecord[] | null => {
  if (!Array.isArray(raw)) return null
  const records: KernelMessageRecord[] = []
  for (const item of raw) {
    if (!item || typeof item !== 'object') continue
    const m = item as Record<string, any>
    const time = m.time && typeof m.time === 'object' ? (m.time as Record<string, unknown>) : {}
    const content = Array.isArray(m.content) ? m.content : []
    let text = ''
    let hasStepFinish = false
    for (const part of content) {
      if (!part || typeof part !== 'object') continue
      const p = part as Record<string, any>
      if (p.type === 'text' && typeof p.text === 'string') text += p.text
      if (p.type === 'step-finish') hasStepFinish = true
    }
    records.push({
      id: typeof m.id === 'string' ? m.id : '',
      type: typeof m.type === 'string' ? m.type : '',
      created: typeof time.created === 'number' ? time.created : null,
      completed: typeof time.completed === 'number' ? time.completed : null,
      text,
      hasStepFinish
    })
  }
  return records
}

/**
 * 痕迹分级：只计本回合（`created >= turnStartedAt - slack`；created 缺失不定位——跳过）。
 * assistant-completed 判据 = 任一 assistant 记录带 time.completed 或 content 含 step-finish
 * （与主进程 reconcileTurnState `:1385-1390` 同口径）。
 */
export const classifyKernelTraces = (
  records: ReadonlyArray<KernelMessageRecord>,
  turnStartedAt: number,
  slackMs: number = KERNEL_TRUTH_CONSTANTS.CLOCK_SLACK_MS
): { traces: KernelTraceClass; lastAssistant: KernelAssistantRecord | null } => {
  const relevant = records.filter((r) => r.created !== null && r.created >= turnStartedAt - slackMs)
  const assistants = relevant.filter((r) => r.type === 'assistant')
  const users = relevant.filter((r) => r.type === 'user')
  let traces: KernelTraceClass = 'none'
  let lastAssistant: KernelAssistantRecord | null = null
  if (assistants.length > 0) {
    const completed = assistants.some((a) => a.completed !== null || a.hasStepFinish)
    traces = completed ? 'assistant-completed' : 'assistant-open'
    const last = assistants[assistants.length - 1]
    if (last.created !== null) {
      lastAssistant = {
        id: last.id,
        created: last.created,
        completed: last.completed,
        text: last.text,
        hasStepFinish: last.hasStepFinish
      }
    }
  } else if (users.length > 0) {
    traces = 'user-only'
  }
  return { traces, lastAssistant }
}

/**
 * 核真相对账（三查；任一失败 ⇒ unreachable——fail-closed，不伪造任何态）。
 * busy 命中即返回（不拉消息投影；痕迹类 = none，标注「未观测」语义）。
 */
export const reconcileKernelTruth = async (input: KernelTruthInput): Promise<KernelTruthSnapshot> => {
  const { bridgeBaseUrl: base, kernelSessionId: sid, turnStartedAt } = input
  const fetchFn = input.fetchFn ?? fetch
  const timeoutMs = input.timeoutMs ?? KERNEL_TRUTH_CONSTANTS.PROBE_TIMEOUT_MS
  if (!base || !sid) return unreachableTruth()
  // ① 桥可达性（/healthz：桥 handler 循环存活；纯进程内自报）
  try {
    const res = await fetchFn(`${base}/healthz`, { signal: AbortSignal.timeout(timeoutMs) })
    if (!res.ok) return unreachableTruth()
  } catch {
    return unreachableTruth()
  }
  // ② 核 busy 集（与哨兵同端点同失败关闭）
  const busy: KernelBusyProbeResult = await probeKernelBusyFromBridge(base, fetchFn)
  if (!busy.reachable) return unreachableTruth()
  if (busy.busyIds.includes(sid)) {
    return { reachable: true, kernelBusy: true, traces: 'none', attribution: 'busy', lastAssistant: null }
  }
  // ③ 消息投影（本回合痕迹）
  let raw: unknown = null
  try {
    const res = await fetchFn(`${base}/api/session/${sid}/message`, { signal: AbortSignal.timeout(timeoutMs) })
    if (!res.ok) return unreachableTruth(false)
    const body = (await res.json().catch(() => null)) as unknown
    raw = body && typeof body === 'object' && 'data' in (body as Record<string, unknown>) ? (body as any).data : body
  } catch {
    return unreachableTruth(false)
  }
  const records = parseKernelMessages(raw)
  if (!records) return unreachableTruth(false) // 形状漂移 = 无证据（不冒充 absent）
  const { traces, lastAssistant } = classifyKernelTraces(records, turnStartedAt)
  const attribution: KernelAttribution =
    traces === 'assistant-completed'
      ? 'done'
      : traces === 'assistant-open' || traces === 'user-only'
        ? 'truncated'
        : 'absent'
  return { reachable: true, kernelBusy: false, traces, attribution, lastAssistant }
}

export type AdoptionGateFailure = 'b1-not-completed' | 'b2-not-mapped' | 'b3-monotonic'

export interface AdoptionGateResult {
  ok: boolean
  failed?: AdoptionGateFailure
}

/**
 * 卡 B 采纳门（三卡强前置；H1「假恢复」防线——绕过任何一门都不得执行 success 采纳）。
 * B1 completed 证据门：done 归因 + lastAssistant 带 completed/step-finish 证据（双保）。
 * B2 映射门：本地活动消息与核会话同源（调用方判定：agentSessionId 相等或未绑定）。
 * B3 单调门：核文本（归一后）⊇ 本地已呈现文本；本地为空放行（无可丢内容）。
 */
export const checkAdoptionGates = (
  truth: KernelTruthSnapshot,
  local: { mapped: boolean; localText: string }
): AdoptionGateResult => {
  const last = truth.lastAssistant
  if (truth.attribution !== 'done' || !last || (last.completed === null && !last.hasStepFinish)) {
    return { ok: false, failed: 'b1-not-completed' }
  }
  if (!local.mapped) return { ok: false, failed: 'b2-not-mapped' }
  const kernelText = normText(last.text)
  const localText = normText(local.localText)
  if (localText && !kernelText.includes(localText)) return { ok: false, failed: 'b3-monotonic' }
  return { ok: true }
}

/**
 * 采纳后校验（M4）：topic 内存在与核会话同源的 success assistant（幂等成功判据；
 * REPLACE/upsert 后消息 id 可能与本地活动 id 不同源——按会话+状态复认，防 id 级假阴）。
 */
export const hasAdoptedSuccess = (
  messages: ReadonlyArray<{ role?: string; topicId?: string; agentSessionId?: string; status?: string }>,
  topicId: string,
  kernelSessionId: string
): boolean =>
  messages.some(
    (m) =>
      !!m &&
      m.role === 'assistant' &&
      m.topicId === topicId &&
      m.agentSessionId === kernelSessionId &&
      m.status === 'success'
  )
