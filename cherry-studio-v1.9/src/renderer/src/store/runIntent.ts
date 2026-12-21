/**
 * 2026-12-08 叶 R（终止按钮幂等修复）：per-topic「真实 run 进行中」呈现投影。
 *
 * 依据：`.trae/documents/20261208_模块0_终止按钮幂等修复方案.md` 第七章 §7.1（冻结 API）。
 *
 * 语义纪律（与 `subagentStopIntent.ts` 同族）：
 * - 本模块只是**呈现层上下文**——纯展示投影，`不写状态机、不写 message/block status`，
 *   不新增任何终止语义；真实终止权威仍是 f39 stop intent / root record。
 * - **主清除 = run 匹配终态 fact + authority 确认 not-running**；TTL 仅兜底
 *   「终态 fact 丢失且 authority 不可达」的极端。
 * - **仅真实 send 同步置位**（messageThunk send 起始）；历史快照**不**置位（快照 loading
 *   单独存在，不得点亮停止键）；mount 恢复（authority/probe=running）可补种（kind='recover'）。
 *
 * TTL = 7_200_000 ms（2 小时）· fail-soft 上限：停止按钮服务长程任务（可远超 30s/分钟级），
 * 短 TTL 会在长任务中错误收回按钮。
 */
import { useMemo, useSyncExternalStore } from 'react'

/** intent 保鲜期（fail-soft 上限，非主清除路径）。 */
export const RUN_INTENT_TTL_MS = 7_200_000

/**
 * mark 后「启动宽限」窗（§7.2-bis D）：覆盖 `markIntent → assistant 入 store(await save) →
 * kernel 登记 busy` 慢启动窗（2s×2 轮轮询 + save+注册时延）。窗内 authority not-running 不得清；
 * 一旦 authority running ∨ hasActiveAssistant 为真（seenActive），宽限即失效、交自然完成收回。
 * 10s 为保守上限；失败发送仍由 terminal/TTL 收敛。
 */
export const RUN_INTENT_START_GRACE_MS = 10_000

/** runIntent 元信息（仅诊断/溯源，不参与派生公式）。 */
export interface RunIntentMeta {
  /** 根 cherry 会话 id（诊断用；topicId 反推同值）。 */
  rootSessionId?: string
  /** 置位来源：真实发送（send）/ 重挂载恢复（recover）。 */
  kind?: 'send' | 'recover'
}

interface RunIntentEntry {
  /** 登记时刻（epoch ms）。 */
  at: number
  meta?: RunIntentMeta
}

/** topicId → 登记项。 */
const runIntentAt = new Map<string, RunIntentEntry>()
/** 每 topic 的到期定时器（TTL 后触发一次通知；重复登记重置）。 */
const expiryTimers = new Map<string, ReturnType<typeof setTimeout>>()
const listeners = new Set<() => void>()
let version = 0

const emit = (): void => {
  version += 1
  for (const listener of [...listeners]) {
    try {
      listener()
    } catch {
      /* 订阅者隔离：单个渲染订阅异常不影响意图登记 */
    }
  }
}

const clearExpiryTimer = (topicId: string): void => {
  const timer = expiryTimers.get(topicId)
  if (timer !== undefined) {
    clearTimeout(timer)
    expiryTimers.delete(topicId)
  }
}

const scheduleExpiry = (topicId: string): void => {
  clearExpiryTimer(topicId)
  expiryTimers.set(
    topicId,
    setTimeout(
      () => {
        expiryTimers.delete(topicId)
        // 到期即失效（读路径同口径复核）；仍在保鲜期（重复登记推后）则不清理
        if (!isRunIntentActive(topicId)) {
          if (runIntentAt.delete(topicId)) emit()
        }
      },
      RUN_INTENT_TTL_MS + 50
    )
  )
}

/** 订阅意图变更（React 重渲染触发面）。 */
export const subscribeRunIntent = (listener: () => void): (() => void) => {
  listeners.add(listener)
  return () => {
    listeners.delete(listener)
  }
}

/** 版本号快照（useSyncExternalStore 用；仅变更时递增）。 */
export const getRunIntentVersion = (): number => version

/**
 * 登记 run 意图（真实 send 起始 / mount 恢复补种）。
 * @param at 登记时刻（测试/对账可注入；缺省 now）
 */
export const markRunIntent = (
  topicId: string,
  meta?: RunIntentMeta,
  at: number = Date.now()
): void => {
  if (!topicId) return
  runIntentAt.set(topicId, { at, ...(meta ? { meta } : {}) })
  scheduleExpiry(topicId)
  emit()
}

/** 刷新已存在意图的保鲜时刻（不存在则 no-op；用于长任务续命，非置位）。 */
export const touchRunIntent = (topicId: string, at: number = Date.now()): void => {
  if (!topicId) return
  const current = runIntentAt.get(topicId)
  if (!current) return
  runIntentAt.set(topicId, { ...current, at })
  scheduleExpiry(topicId)
  emit()
}

/** 清除 run 意图（run 匹配终态 fact / authority not-running / 新回合接管时调用；幂等）。 */
export const clearRunIntent = (topicId: string | null | undefined): void => {
  if (!topicId) return
  clearExpiryTimer(topicId)
  if (runIntentAt.delete(topicId)) emit()
}

/** 意图在场 ∧ 未超 TTL（纯查询；读路径口径——过期即不在场）。 */
export const isRunIntentActive = (
  topicId: string | null | undefined,
  now: number = Date.now()
): boolean => {
  if (!topicId) return false
  const entry = runIntentAt.get(topicId)
  if (!entry) return false
  return now - entry.at <= RUN_INTENT_TTL_MS
}

/**
 * §7.2-bis D：该 topic 意图的登记时刻（epoch ms；无意图 ⇒ null）。供 hook 计算启动宽限窗。
 * 仅读，不续命（续命用 `touchRunIntent`）。
 */
export const runIntentStartedAt = (topicId: string | null | undefined): number | null => {
  if (!topicId) return null
  return runIntentAt.get(topicId)?.at ?? null
}

/** 测试隔离 / 显式清场：清空意图与定时器并通知订阅者。 */
export const resetRunIntents = (): void => {
  for (const timer of expiryTimers.values()) clearTimeout(timer)
  expiryTimers.clear()
  runIntentAt.clear()
  emit()
}

/** React 订阅钩子：该 topic 当前是否有「真实 run 意图」在场（TTL 内）。 */
export const useRunIntent = (topicId: string | null | undefined): boolean => {
  const currentVersion = useSyncExternalStore(
    subscribeRunIntent,
    getRunIntentVersion,
    getRunIntentVersion
  )
  // currentVersion 为订阅回填触发器（意图变更 / 到期后重算）
  return useMemo(() => isRunIntentActive(topicId), [topicId, currentVersion])
}

/** 终止事件的最小入参（`eureka:cluster-terminal` / `eureka:session-terminal` detail）。 */
export interface RunMatchTerminalDetail {
  state?: string | null
  /** 稳定 run id（`useClusterTreeActions` 派发时由 `runIdBySession` 提供；缺失 = null）。 */
  runId?: string | null
  endedAt?: string | null
}

export interface RunMatchResult {
  /** 该终态是否「属于当前 run」（false ⇒ 旧 run 终态，不得清 intent/overlay）。 */
  matched: boolean
  /** 诊断原因码。 */
  reason: string
}

/**
 * D2（2026-12-08 叶 R）：判定一条终止事件是否「属于当前 run」——纯函数、无 I/O、可独立复算。
 *
 * 语义（对齐方案 §7.2「run 匹配终态 fact」与 `terminalFacts.isTerminalFactActiveForRun` 时间门口径）：
 * 1. `detail.runId` 与当前 run id **均可比较** ⇒ 直接比较（不等 = 旧 run ⇒ matched=false）；
 * 2. 任一侧缺失 ⇒ 回退**时间门**：`endedAt < 当前 run 起点` ⇒ 明确属旧 run（matched=false）；
 * 3. 证据不足（runId 缺失 / 当前 run id 未知 / 起点未知）⇒ matched=true（回退「按 id 清」，
 *    由调用方登记残余 reason）。当前清理权威仍由 authority not-running 兜底（不失清）。
 *
 * @param detail     终止事件 detail
 * @param currentRunId     当前 run id（`currentRunIdOf(sessionId)`；无则 null）
 * @param currentRunStartMs 当前 run 起点（`currentRunStartOf(sessionId)`；无则 null）
 */
export function terminalMatchesRun(
  detail: RunMatchTerminalDetail,
  currentRunId: string | null,
  currentRunStartMs: number | null
): RunMatchResult {
  const detailRunId =
    typeof detail.runId === 'string' && detail.runId.trim() !== '' ? detail.runId.trim() : null
  const activeRunId =
    typeof currentRunId === 'string' && currentRunId.trim() !== '' ? currentRunId.trim() : null
  if (detailRunId) {
    if (activeRunId) {
      return detailRunId === activeRunId
        ? { matched: true, reason: 'run_id_match' }
        : { matched: false, reason: 'run_id_mismatch' }
    }
    // detail.runId 存在但当前 run 身份未知 ⇒ 无法确证「属当前 run」⇒ 保守不清
    // （run 匹配门不成立；intent/overlay 由 authority not-running 兜底收回，不失清）。
    return { matched: false, reason: 'current_run_id_unknown' }
  }
  // runId 缺失：回退时间门；`endedAt < 当前 run 起点` ⇒ 明确属旧 run（不清）；否则回退按 id 清。
  const endedMs =
    typeof detail.endedAt === 'string' && detail.endedAt.trim() !== '' ? Date.parse(detail.endedAt) : Number.NaN
  const runStartMs =
    typeof currentRunStartMs === 'number' && Number.isFinite(currentRunStartMs) ? currentRunStartMs : null
  if (Number.isFinite(endedMs) && runStartMs !== null && endedMs < runStartMs) {
    return { matched: false, reason: 'ended_before_run_start' }
  }
  return { matched: true, reason: 'run_id_missing_fallback' }
}
