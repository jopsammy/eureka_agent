/**
 * 最终回复漏吐 · 已挂载视图「反式对账」安全网（P 方案，2026-12-09）。
 *
 * 根因（证据包 test_reports/final_reply_drop_20261209/run_20261209_2002/）：
 *   `SessionStreamBus.publish` 在该会话无订阅者时丢弃整帧并 `onDrop → sessionRelay.markDirty`；
 *   丢帧期无帧落 store ⇒ `sessionMessageCount` 冻结 ⇒ `AgentSessionMessages.syncFromKernel`
 *   的 effect（deps 含 count）不重跑 ⇒ dirty 无人消费 ⇒ 不主动对账。只有「下一次输入（新帧改
 *   count）」或「重挂载（mount sync）」才强拉核快照 ⇒ 上一段回复「瞬间弹出」。
 *
 * 本模块提供**有界、可清理**的主动对账协调器：
 *   - 挂载期周期性查询 `isSessionDirty`；dirty 且非流式态 ⇒ 触发一次「清除 dirty + 拉核快照」；
 *   - 流式写入期（loading）不 clobber——延迟到 loading 结束，或用既有 `getKernelRunningState`
 *     核探针确认终态（loading 卡死且核已 idle 时及时收口）；
 *   - 单飞（在途守卫 + 组件侧复用 `runInitialSnapshotSyncOnce`），dirty 清除后自然收敛；
 *   - `stop()` 清理定时器；`notifyTurnSettled()` 覆盖「最后一段丢且完成帧也丢」的终态边沿。
 *
 * 纪律（AGENTS §4.13 / rules-MDLT）：纯逻辑、无 React/DOM 依赖，供 jsdom `renderer` project
 * 红先证单测；不改主进程/桥/IPC；dirty 驱动，不放大 GetHistory。
 */

import type { Message } from '@renderer/types/newMessage'

import { isActiveMessageStatus } from './subagentState'

/**
 * 「回合进行中」纯谓词（2026-12-09 · 旧内容闪入新对话修复）：
 * 当某主题最新消息是**活动态 assistant**（仅 pending/processing/streaming——经
 * `isActiveMessageStatus`→`stateFromMessageStatus` 视为活动；searching/interrupted 落
 * `default→unknown`（终态），**非**活动态），
 * 或最新消息是 **user 且真实 send 意图在场**（`runIntent` 活动——`sendMessage` 在
 * `addMessage(user)` 后同步置位，覆盖「用户已入店、assistant 尚未物化 / 核尚未登记 busy」
 * 的启动窗）时，视为回合未收口。
 *
 * 语义：该窗口内**核快照尚不含本回合**（或含的是旧相位），此时执行快照 REPLACE 会把
 * 刚置入的乐观回合从 `messageIdsByTopic` 冲掉——随后 `coalesceTurnFragments` 会把
 * 「上一回合 assistant（核快照无 askId）」与「新回合 assistant（带 askId）」当作连续
 * assistant 合并，并把上一回合的块折叠进新回合分组 ⇒ 人类所见「旧内容闪入新对话」。
 * 故该窗口内必须延迟快照对账，待回合收口（assistant 终态）后再拉快照。
 *
 * 纯函数、无 I/O、无 React（jsdom `renderer` project 可红先证）。
 */
export function isAgentTurnInProgress(messages: Message[], runIntentActive: boolean): boolean {
  const newest = messages[messages.length - 1]
  if (!newest) return false
  if (newest.role === 'assistant') return isActiveMessageStatus(newest.status)
  return newest.role === 'user' && runIntentActive
}

export interface FinalReplyReconcileDeps {
  sessionId: string
  /** 主进程 relay 是否置脏（既有 `window.api.agentSessionStream.isSessionDirty`）。 */
  isSessionDirty: (sessionId: string) => Promise<{ dirty?: boolean } | null | undefined>
  /** 一次核快照对账（组件侧 = `runInitialSnapshotSyncOnce(clearSessionDirty + loadAgentSessionMessagesThunk)`）。 */
  reconcile: () => Promise<void>
  /** 当前是否处于流式写入态（组件侧读 `topicLoading` live ref）。 */
  isStreaming: () => boolean
  /**
   * 当前是否处于「回合进行中」（组件侧 = `isAgentTurnInProgress(store 消息, isRunIntentActive)`）。
   * 在**非流式态**（loading 已落、但回合尚未收口——如 send 启动窗）命中时**无条件延迟**对账，
   * 防止核快照尚不含本回合时 REPLACE 冲掉乐观回合（旧内容闪入新对话根因）。
   * 流式态（isStreaming=true）仍走既有核探针判定（fix #2 的『loading 卡死 + 核 idle 收口』不破）。
   */
  isTurnInProgress?: () => boolean
  /** 核运行态探针（既有 `getKernelRunningState`；缺省 ⇒ 流式态一律延迟，不 clobber）。 */
  probeKernelRunning?: (
    sessionId: string
  ) => Promise<{ running?: boolean; source?: string } | null | undefined>
  /** 对账在飞态变化（供 UI 细条/演出；可选）。 */
  onReconcileStateChange?: (inFlight: boolean) => void
  /**
   * 流式态但核探针确认已非运行（终态帧亦丢的形态）⇒ 通知组件收回 loading/收口流。
   * 仅在 `running === false` 且 `source !== 'unknown'`（确认态）时调用。
   */
  onTerminalWhileStreaming?: () => void
  /** 轮询周期（ms）；默认 2000，落在要求区间 1200–2000（终态边沿另有即时补查）。 */
  pollMs?: number
  /**
   * 最小对账间隔（ms；2026-12-18 GetHistory 自激修复）：两次 REPLACE 对账之间至少间隔该值，
   * dirty 在多拍 tick 间持续时合并为到期一次对账；默认 5000。
   */
  minReconcileIntervalMs?: number
  /** 无变化（visibleSignature 不变）指数退避上限（ms）；默认 30000。 */
  maxReconcileBackoffMs?: number
  /** 可注入时钟（测试）；默认 Date.now。 */
  now?: () => number
  /**
   * 可见进展签名（2026-12-10 残修 B）：组件侧从 store 计算「本会话可见进展」的稳定签名
   * （topic 末几条消息 id + blocks 数 + 末个 text block 的 id+文本长度）。用于停滞触发：
   * 签名在 `stallMs` 内未变化 ⇒ 视为活跃回合并未真正推进。
   */
  visibleSignature?: () => string
  /**
   * 停滞合并（追加式，绝不 REPLACE）：命中「回合未收口 ∧ 核 running ∧ 签名停滞」时调用。
   * 组件侧 = `dispatch(runStallMerge(sessionId))`（ok/updated 计数仅供 metrics）。
   */
  mergeStalledTurn?: () => Promise<{ appended: number; updated: number }>
  /** 停滞判定阈值（ms）：签名不变的持续时长达到该值才触发合并；默认 15000。 */
  stallMs?: number
  /** 停滞合并区间节流（ms）：两次合并之间的最小间隔；默认 30000。 */
  mergeIntervalMs?: number
  /** 每回合停滞合并尝试上限；达到后本回合不再合并（避免放大 GetHistory）；默认 10。 */
  maxStallMergeAttempts?: number
  logger?: { warn?: (message: string, meta?: Record<string, unknown>) => void }
}

export const DEFAULT_FINAL_REPLY_RECONCILE_POLL_MS = 2000
/** 最小对账间隔默认值（ms）：dirty 多拍合并的最小间隔。 */
export const DEFAULT_FINAL_REPLY_RECONCILE_MIN_INTERVAL_MS = 5000
/** 无变化对账退避上限默认值（ms）。 */
export const DEFAULT_FINAL_REPLY_RECONCILE_MAX_BACKOFF_MS = 30000

/** 停滞判定阈值默认值（ms）：签名不变持续该时长才触发追加式合并。 */
export const DEFAULT_LIVE_TURN_STALL_MS = 15000
/** 停滞合并区间节流默认值（ms）。 */
export const DEFAULT_LIVE_TURN_MERGE_INTERVAL_MS = 30000
/** 每回合停滞合并尝试上限默认值。 */
export const DEFAULT_LIVE_TURN_MAX_STALL_MERGE_ATTEMPTS = 10

export interface FinalReplyReconcileMetrics {
  /** 定时/边沿触发次数。 */
  ticks: number
  /** 观察到 dirty 的次数。 */
  dirtySeen: number
  /** 实际执行对账的次数。 */
  reconciles: number
  /** 因流式态（真在跑 / 核态不可判定）延迟的次数。 */
  deferredWhileStreaming: number
  /** 因「回合进行中」（非流式但未收口）延迟的次数。 */
  deferredWhileTurnInProgress: number
  /** 停滞触发的追加式合并实际尝试次数（残修 B）。 */
  stalledMergeAttempts: number
  /** 停滞合并产生了追加/更新的次数（残修 B）。 */
  stalledMergeApplied: number
  /** 因最小对账间隔/退避窗（dirty 多拍合并）延迟的次数。 */
  deferredWhileCooldown: number
  /** isSessionDirty / reconcile 抛错次数（fail-soft）。 */
  errors: number
}

/**
 * 有界反式对账协调器。
 *
 * 调用契约：`start()` 挂载后启用；`stop()` 卸载清理；`notifyTurnSettled()` 在 loading true→false
 * 时补一次检查。所有异步路径 fail-soft（异常不抛出、只记 errors/日志）。
 */
export class FinalReplyReconciler {
  private readonly deps: FinalReplyReconcileDeps
  private readonly pollMs: number
  private readonly stallMs: number
  private readonly mergeIntervalMs: number
  private readonly maxStallMergeAttempts: number
  private readonly minReconcileIntervalMs: number
  private readonly maxReconcileBackoffMs: number
  private readonly now: () => number
  private timer: ReturnType<typeof setTimeout> | null = null
  private stopped = false
  private inFlight = false
  private started = false
  private stallSignature: string | null = null
  private stallSignatureAt = 0
  private stallMergeAttemptsThisTurn = 0
  private lastStallMergeAt = 0
  private reconcileIntervalMs: number
  private lastReconcileAt = Number.NEGATIVE_INFINITY
  private lastReconcileSignature: string | null = null
  /** notifyTurnSettled 终态边沿一次性绕过冷却门（仅下一次 attempt 生效，不永久打开）。 */
  private bypassCooldownOnce = false
  private readonly metricsState: FinalReplyReconcileMetrics = {
    ticks: 0,
    dirtySeen: 0,
    reconciles: 0,
    deferredWhileStreaming: 0,
    deferredWhileTurnInProgress: 0,
    deferredWhileCooldown: 0,
    stalledMergeAttempts: 0,
    stalledMergeApplied: 0,
    errors: 0
  }

  constructor(deps: FinalReplyReconcileDeps) {
    this.deps = deps
    this.pollMs = Math.max(1, deps.pollMs ?? DEFAULT_FINAL_REPLY_RECONCILE_POLL_MS)
    this.stallMs = Math.max(0, deps.stallMs ?? DEFAULT_LIVE_TURN_STALL_MS)
    this.mergeIntervalMs = Math.max(0, deps.mergeIntervalMs ?? DEFAULT_LIVE_TURN_MERGE_INTERVAL_MS)
    this.maxStallMergeAttempts = Math.max(0, deps.maxStallMergeAttempts ?? DEFAULT_LIVE_TURN_MAX_STALL_MERGE_ATTEMPTS)
    this.minReconcileIntervalMs = Math.max(
      1,
      deps.minReconcileIntervalMs ?? DEFAULT_FINAL_REPLY_RECONCILE_MIN_INTERVAL_MS
    )
    this.maxReconcileBackoffMs = Math.max(
      this.minReconcileIntervalMs,
      deps.maxReconcileBackoffMs ?? DEFAULT_FINAL_REPLY_RECONCILE_MAX_BACKOFF_MS
    )
    this.now = deps.now ?? Date.now
    this.reconcileIntervalMs = this.minReconcileIntervalMs
  }

  /** 挂载后启用（幂等）。首个 tick 在一个 pollMs 后开始，避免挂载瞬间与初始 sync 抢。 */
  start(): void {
    if (this.started) return
    this.started = true
    this.stopped = false
    this.scheduleNext()
  }

  /** 卸载清理：取消定时器；在途对账由调用方的单飞语义自行收口。 */
  stop(): void {
    this.stopped = true
    this.started = false
    if (this.timer !== null) {
      clearTimeout(this.timer)
      this.timer = null
    }
  }

  /**
   * 终态边沿（loading true→false）：立即补一次 dirty 检查（覆盖尾段丢 + 完成帧丢）。
   * 2026-12-18 回修：终态边沿语义为「立即补一次对账」，允许绕过一次最小对账间隔/退避门
   * （仅一次性，不永久打开；仍保留 inFlight / 流式 / 回合进行中 / dirty / 错误守卫）。
   */
  notifyTurnSettled(): void {
    if (this.stopped) return
    this.bypassCooldownOnce = true
    void this.attempt()
  }

  /** 测试/诊断：跑一次对账尝试（与定时 tick 同路径）。 */
  attempt(): Promise<void> {
    return this.runAttempt()
  }

  metrics(): FinalReplyReconcileMetrics {
    return { ...this.metricsState }
  }

  private scheduleNext(): void {
    if (this.stopped) return
    this.timer = setTimeout(() => {
      this.timer = null
      if (this.stopped) return
      void this.runAttempt().finally(() => this.scheduleNext())
    }, this.pollMs)
  }

  private async runAttempt(): Promise<void> {
    // 一次性绕过标记随本次 attempt 消费（若被 inFlight/stopped 吞掉也不留到后续 tick）。
    const bypassCooldown = this.bypassCooldownOnce
    this.bypassCooldownOnce = false
    if (this.stopped || this.inFlight) return
    this.metricsState.ticks += 1

    // 残修 B（2026-12-10）：停滞触发「追加式合并」——**先于 dirty 判定**，覆盖「活跃回合 SSE
    // 停摆不产生 dirty」的失明面。命中即合并并收本拍（不进入下方 REPLACE 路径）。
    const stallMerged = await this.maybeStallMerge()
    if (stallMerged) return

    let dirty = false
    try {
      const res = await this.deps.isSessionDirty(this.deps.sessionId)
      dirty = res?.dirty === true
    } catch (error) {
      this.metricsState.errors += 1
      this.deps.logger?.warn?.('final-reply reconcile: isSessionDirty failed (fail-soft)', {
        sessionId: this.deps.sessionId,
        error: String(error)
      })
      return
    }
    if (!dirty) return
    this.metricsState.dirtySeen += 1

    // 流式写入期不 clobber：真在跑 / 核态不可判定 ⇒ 延迟到终态（notifyTurnSettled / 后续 tick）。
    // fix #2（stuck 收口）保持不变：流式态仍走核探针判定（running=false 确认态 ⇒ 收口后对账）。
    if (this.deps.isStreaming()) {
      const deferred = await this.shouldDeferWhileStreaming()
      if (deferred) {
        this.metricsState.deferredWhileStreaming += 1
        return
      }
    } else if (this.deps.isTurnInProgress?.()) {
      // 非流式但回合未收口（send 启动窗 / assistant 尚未物化 / 核尚未登记 busy）：
      // 核快照尚不含本回合，无条件延迟，防 REPLACE 冲掉乐观回合（旧内容闪入新对话根因）。
      // 回合收口后 assistant 转终态 ⇒ 本判定自然转 false，下一 tick / notifyTurnSettled 收敛。
      this.metricsState.deferredWhileTurnInProgress += 1
      return
    }

    // 最小对账间隔 + 无变化退避（2026-12-18）：dirty 多拍 tick 合并为到期一次对账。
    // notifyTurnSettled 终态边沿（bypassCooldown）仅跳过此门一次；流式/回合判定已在上面先执行。
    const nowMs = this.now()
    if (
      !bypassCooldown &&
      this.lastReconcileAt !== Number.NEGATIVE_INFINITY &&
      nowMs - this.lastReconcileAt < this.reconcileIntervalMs
    ) {
      this.metricsState.deferredWhileCooldown += 1
      return
    }

    this.inFlight = true
    this.deps.onReconcileStateChange?.(true)
    try {
      await this.deps.reconcile()
      this.metricsState.reconciles += 1
      this.recordReconcileOutcome(true)
    } catch (error) {
      this.metricsState.errors += 1
      this.recordReconcileOutcome(false)
      this.deps.logger?.warn?.('final-reply reconcile: reconcile failed (fail-soft)', {
        sessionId: this.deps.sessionId,
        error: String(error)
      })
    } finally {
      this.inFlight = false
      this.deps.onReconcileStateChange?.(false)
    }
  }

  /**
   * 对账后更新节流状态（2026-12-18）：
   * - 成功且 visibleSignature 有值：与上次相同 ⇒ 区间翻倍（上限 maxReconcileBackoffMs）；
   *   有变化（新消息/新回合/摘要变化）或首次 ⇒ 重置回 minReconcileIntervalMs（及时放行）。
   * - 无 visibleSignature 或无变化参照：维持 minReconcileIntervalMs（至少不高于每分钟 12 次）。
   * - 失败：区间翻倍（fail-soft 退避），避免故障时紧循环重试。
   */
  private recordReconcileOutcome(success: boolean): void {
    const nowMs = this.now()
    this.lastReconcileAt = nowMs
    if (!success) {
      this.reconcileIntervalMs = Math.min(
        this.maxReconcileBackoffMs,
        Math.max(this.minReconcileIntervalMs, this.reconcileIntervalMs * 2)
      )
      return
    }
    const signature = this.deps.visibleSignature ? this.deps.visibleSignature() : null
    const unchanged =
      signature !== null && this.lastReconcileSignature !== null && signature === this.lastReconcileSignature
    if (unchanged) {
      this.reconcileIntervalMs = Math.min(
        this.maxReconcileBackoffMs,
        Math.max(this.minReconcileIntervalMs, this.reconcileIntervalMs * 2)
      )
    } else {
      this.reconcileIntervalMs = this.minReconcileIntervalMs
    }
    if (signature !== null) this.lastReconcileSignature = signature
  }

  /** 回合终态 / 离开未收口窗：清空停滞基线、尝试计数与节流时间。 */
  private resetStallBaseline(): void {
    this.stallSignature = null
    this.stallSignatureAt = 0
    this.stallMergeAttemptsThisTurn = 0
    this.lastStallMergeAt = 0
  }

  /**
   * 停滞触发的追加式合并（残修 B）。
   *
   * 条件（全部满足）：回合未收口（streaming 或 turnInProgress）∧ 有 `visibleSignature` 与
   * `mergeStalledTurn` ∧ 签名在 `stallMs` 内未变化 ∧ 区间节流通过 ∧ 每回合尝试未超上限 ∧
   * 核探针 `running === true`。命中即调 `mergeStalledTurn`（单飞 + 计数），**绝不 REPLACE、
   * 绝不清 dirty**。返回 true = 本拍已由停滞合并处理（调用方应 return，跳过 dirty 路径）。
   */
  private async maybeStallMerge(): Promise<boolean> {
    const merge = this.deps.mergeStalledTurn
    const signatureFn = this.deps.visibleSignature
    const turnActive = this.deps.isStreaming() || this.deps.isTurnInProgress?.() === true
    if (!turnActive) {
      this.resetStallBaseline()
      return false
    }
    if (!merge || !signatureFn) return false

    const signature = signatureFn()
    const now = Date.now()
    if (this.stallSignature === null || signature !== this.stallSignature) {
      // 首次观测 / 可见进展变化 ⇒ 重置停滞计时与尝试计数（视为真在推进）。
      this.stallSignature = signature
      this.stallSignatureAt = now
      this.stallMergeAttemptsThisTurn = 0
      this.lastStallMergeAt = 0
      return false
    }
    if (now - this.stallSignatureAt < this.stallMs) return false
    if (this.lastStallMergeAt > 0 && now - this.lastStallMergeAt < this.mergeIntervalMs) return false
    if (this.stallMergeAttemptsThisTurn >= this.maxStallMergeAttempts) return false

    const probe = this.deps.probeKernelRunning
    if (!probe) return false
    let result: { running?: boolean; source?: string } | null | undefined
    try {
      result = await probe(this.deps.sessionId)
    } catch (error) {
      this.deps.logger?.warn?.('final-reply reconcile: stall kernel probe failed (skip merge)', {
        sessionId: this.deps.sessionId,
        error: String(error)
      })
      return false
    }
    if (result?.running !== true) {
      // 核已非运行（或不可判定）⇒ 交给既有 dirty 路径处理；重置停滞计数。
      this.resetStallBaseline()
      return false
    }

    this.inFlight = true
    this.deps.onReconcileStateChange?.(true)
    this.metricsState.stalledMergeAttempts += 1
    this.stallMergeAttemptsThisTurn += 1
    this.lastStallMergeAt = Date.now()
    try {
      const merged = await merge()
      if ((merged?.appended ?? 0) + (merged?.updated ?? 0) > 0) {
        this.metricsState.stalledMergeApplied += 1
      }
      return true
    } catch (error) {
      this.metricsState.errors += 1
      this.deps.logger?.warn?.('final-reply reconcile: stall merge failed (fail-soft)', {
        sessionId: this.deps.sessionId,
        error: String(error)
      })
      return true
    } finally {
      this.inFlight = false
      this.deps.onReconcileStateChange?.(false)
    }
  }

  /**
   * 流式态是否应延迟对账：
   * - 无核探针 ⇒ 延迟（无法确认终态，不冒覆盖风险）；
   * - `running === true` ⇒ 延迟（回合确在跑）；
   * - `source === 'unknown'` 或探针异常 ⇒ 延迟（不可判定，不 clobber）；
   * - `running === false` 且确认态（source 非 unknown）⇒ 不延迟（终态帧丢失形态，允许收口）。
   */
  private async shouldDeferWhileStreaming(): Promise<boolean> {
    const probe = this.deps.probeKernelRunning
    if (!probe) return true
    let result: { running?: boolean; source?: string } | null | undefined
    try {
      result = await probe(this.deps.sessionId)
    } catch (error) {
      this.deps.logger?.warn?.('final-reply reconcile: kernel running probe failed (defer)', {
        sessionId: this.deps.sessionId,
        error: String(error)
      })
      return true
    }
    if (result?.running === true) return true
    if (!result || result.source === 'unknown') return true
    // 核已确认非运行（终态帧亦丢）：收回 loading/收口流后再对账。
    this.deps.onTerminalWhileStreaming?.()
    return false
  }
}
