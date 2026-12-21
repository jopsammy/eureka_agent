/**
 * F17 R5 / M2（2026-10-06）：断线恢复协调器（渲染层 per-session 单飞状态机）。
 *
 * 设计对照（R5 设计稿 §2.4.3 + §2.4.5~§2.4.9 + §2.4.10 总则）：
 *  - 单飞（single-flight）：每会话同一时刻至多一个在飞 tick（仿
 *    OpenCodeKernelManager.ensureReady 单飞先例；重复触发合并为 pending 重排）。
 *  - 触发源：M1 连接态边沿（notifyConnectionState——断/回，A1 传输级即时）/
 *    K-d 哨兵收敛前拦截（tryResumeOnSentinel——「先 M4 后 R4」）/ 人类动作（stop/retry）。
 *  - 每轮 tick：M3 对账（reconcileKernelTruth）→ 动作选择：
 *    done ⇒ M4 pull-resume（binding 注入；采纳门在 binding 内先过）；
 *    busy ⇒ （渲染侧静默超窗）M5/M8 reattach 重订阅/管线重建/快照收敛；否则观察；
 *    absent ⇒ M6 安全重投（卡 A 全条件；本批 wired）；
 *    truncated ⇒ 不自动（卡 D）——有界重探；
 *    unreachable ⇒ 有界退避 + ensureKernelReady 触达内核就绪（本批 wired）。
 *  - 进步性（A6）：每轮记 (归因, 痕迹) 三元组；与上轮相同 ⇒ stallCount++；
 *    连续 STALL_K 轮无新证据 ⇒ 退避置顶（不提前终态；登记注记）。
 *  - 有界：attempt 上限（非 busy 类）+ 生存期 ≤30min（对齐 K-d T_MAX）；
 *    busy 类仅受生存期限（防误伤长回合——H7）。越界 ⇒ onExhausted。
 *  - 异常包壳：tick 全链 try/catch（异常留痕不反噬，同 turnConvergenceSentinel.fire 纪律）。
 *  - 人类主权：stop(sessionId)（独立停止：停恢复不杀核，Q-R5-9）/ retry(sessionId)。
 *  - 消融：featureFlag.connectionRecovery='off' ⇒ 注册/边沿/前拦截/动作全旁路（恒等 R4）。
 *
 * B2/B3 批：M1 消费 + M2 状态机 + M3 对账 + M4 断面续接。
 * B4/B5 批（本批）：M5/M8 reattach + M6 卡 A 安全重投 + D3 第三态状态回报 + D4 只读视图。
 *
 * 变更档：.trae/documents/20261006_模块0_F17R5B2B3断线自愈核心.md（B2/B3）；
 *        .trae/documents/20261006_模块0_F17R5B4B5断线自愈动作与UI.md（B4/B5）。
 */
import { loggerService } from '@logger'
import { isConnectionRecoveryEnabled } from '@renderer/utils/featureFlags'

import { type KernelAttribution, type KernelTruthSnapshot,reconcileKernelTruth } from './kernelTruth'

const logger = loggerService.withContext('ConnectionRecovery')

/** 文本归一（内容缺口比较；忽略空白差异——与 kernelTruth.normText 同口径）。 */
const normTextLocal = (s: unknown): string => (typeof s === 'string' ? s.replace(/\s+/g, '') : '')

export const RECOVERY_CONSTANTS = {
  /**
   * 退避序列（ms）：1s 起（对齐 GES RECONNECT_DELAY_MS=1000，GlobalEventStream.ts:41）
   * ×2 递增，封顶 30s（R5 设计稿 §2.4.10 退避封顶）。
   */
  BACKOFF_MS: [1_000, 2_000, 4_000, 8_000, 16_000, 30_000] as const,
  /**
   * 非 busy 类 attempt 上限（unreachable/absent/truncated）——
   * 12 轮 × 封顶退避 ≈ 4min 级有界探测窗（覆盖桥重启窗口；越界转 onExhausted）。
   * busy 类不受本限（仅受 LIFETIME_MS）——防误伤核上长回合（H7 恢复噪声防线）。
   */
  MAX_ATTEMPTS_PER_BINDING: 12,
  /** 生存期上限：对齐 K-d T_MAX_MS=30min（turnConvergenceSentinel.ts:76）。 */
  LIFETIME_MS: 30 * 60_000,
  /** 进步性：连续 K 轮同三元组 ⇒ 无进步（退避置顶 + 注记；不提前终态）。 */
  STALL_K: 4,
  /**
   * M5/M8「渲染侧静默超窗」（ms）：核 busy 而渲染侧在窗口内无任何本地进展 ⇒ 触发
   * reattach（重订阅/管线重建）。标定 = 复用 K-d D_div 口径（正常轮收敛 lag p90=1.086s
   * × ~14 ≈ 15s；turnConvergenceSentinel.ts:19）——同一「核在跑而渲染侧无帧」语义。
   */
  REATTACH_SILENCE_MS: 15_000,
  /** 无「本地进展源」注入时的后备触发：连续 K 轮 busy 同态 ⇒ 尝试 reattach。 */
  REATTACH_STALL_K: 2,
  /**
   * M6 安全重投上限（卡 A5，N=1）：核侧零痕迹的自动重投每 binding 最多 1 次（附退避）；
   * 超限转 onExhausted（interrupted-settled + 人类可见）。
   */
  REQUEUE_MAX_PER_BINDING: 1,
  /**
   * M6 双探确认间隔 Δ（卡 A4，ms）：必须 > 桥消息投影 TTL（`/api/session/:sid/message`
   * 5s 缓存，u0_http_bridge.py:1149-1151），保证第二次探针为**独立新读**（非同缓存）。
   * 正常受理 <1s；慢受理极端值（59.6s，EurekaAgentService.ts:1206 注）由卡 A3
   * 「核投影零痕迹」承担（若已受理，user 记录必在场 ⇒ A3 直接失败），非靠延长时间兜。
   */
  REQUEUE_CONFIRM_DELTA_MS: 6_000,
  /** unreachable 触达内核就绪的节流：每 N 次探针触达一次（避免每拍重入 ensureReady）。 */
  ENSURE_READY_EVERY: 3
} as const

export type RecoveryTrigger = 'connection-down' | 'connection-up' | 'retry' | 'manual'

export type RecoveryTickOutcome = 'resumed' | 'observing' | 'inactive' | 'skipped' | 'yielded' | 'exhausted'

/** 哨兵收敛前拦截结果（messageThunk 按此决定是否走 R4 失败关闭）。
 *  F21 R14 案5（2026-10-11）：新增 `'busy'`——核 busy（回合真实进行中）时回报归因，
 *  调用方**不 fallback**（继续 processing，不落「回合中断」错误块）。 */
export type SentinelResumeOutcome = 'resumed' | 'settled' | 'fallback' | 'disabled' | 'busy'

/** F17 R5 / D3：恢复阶段（视图/元数据子状态用）。 */
export type RecoveryPhase =
  | 'idle'
  | 'observing'
  | 'probing'
  | 'pulling'
  | 'reattaching'
  | 'requeueing'
  | 'waiting-human'
  | 'paused'

export interface RecoveryPhaseInfo {
  phase: RecoveryPhase
  attempt: number
  reason: string
  lastKernelState: KernelAttribution | null
  since: number
}

/** F17 R5 / D3：挂 `message.metadata.recovery` 的运行时子状态（不承担持久化契约）。 */
export type RecoveryMetadata = RecoveryPhaseInfo

export const buildRecoveryMetadata = (info: RecoveryPhaseInfo): RecoveryMetadata => ({ ...info })

/** F17 R5 / D4：协调器只读视图（ConnectionRecoveryBar 数据源；不新增持久化）。 */
export interface RecoveryView {
  sessionId: string
  phase: RecoveryPhase
  attempt: number
  lastAttribution: KernelAttribution | null
  stopped: boolean
}

/** F17 R5 / B4：组件级注入钩子（reattach 阶梯 + 本地进展源；与 binding 分离、跨 register 存活）。 */
export interface SessionHooks {
  reattach?: () => Promise<{ ok: boolean; detail?: string }>
  lastLocalProgressAt?: () => number | null
}

export interface RecoveryBinding {
  sessionId: string
  /** 绑定来源（M5/M8 R0' 管线重建仅对 channel 类执行，避免覆盖 SSE 直驱 binding）。 */
  kind?: 'sse' | 'channel'
  /** 回合起点（核记录定位 `created >= turnStartedAt - slack` 的输入；绑定注册时刻）。 */
  turnStartedAt: number
  /** 消息仍在活动集（processing/pending/searching/interrupted）——离开即收兵。 */
  isMessageActive: () => boolean
  /** 回合核会话 id（ses_*）解析。 */
  kernelSessionId: () => string | undefined
  /** 桥 base URL 解析（null/空 ⇒ 无证据，失败关闭）。 */
  bridgeBaseUrl: () => string | null | undefined
  /**
   * M4 采纳动作（messageThunk 注入）：调用方先过卡 B 三门（checkAdoptionGates）
   * 再执行幂等 upsert + 终态翻转；返回 ok=false 时协调器不再重试（交回 R4）。
   */
  pullResume: (truth: KernelTruthSnapshot) => Promise<{ ok: boolean; detail?: string }>
  /**
   * M5/M8 渲染侧自愈（busy 静默超窗时调用）：重订阅 / 管线重建 / 权威快照收敛。
   * 返回 ok=true = 已执行一级恢复（作「进步」计入，重置 stall）。
   */
  reattach?: () => Promise<{ ok: boolean; detail?: string }>
  /**
   * M6 安全重投（卡 A 全过时调用）：复用发送管线重发，**不新建 user 消息**，
   * assistant 绑定既有活动消息；返回 ok=true = 已发起重投（进入 R2 观察）。
   */
  requeue?: (truth: KernelTruthSnapshot) => Promise<{ ok: boolean; detail?: string }>
  /**
   * 卡 A1：本轮是否**从未**收到执行证据（除 raw init）。未提供 ⇒ 重投禁用（fail-closed）。
   */
  hadExecutionEvidence?: () => boolean
  /**
   * F17 R5 / P1（2026-10-07 收尾修复）：本地活动消息的答复文本读取（终态后内容补平的
   * 缺口判据输入）。未提供 ⇒ 补平跳过（无缺口证据，fail-closed）。
   */
  localText?: () => string
  /** unreachable：触达内核就绪（window.api.kernel.ensureReady 包装；异常留痕不反噬）。 */
  ensureKernelReady?: () => Promise<void>
  /** D3：回合进入「被打断·自愈中」——接线方置 INTERRUPTED + metadata.recovery。 */
  onInterrupted?: (info: RecoveryPhaseInfo) => void
  /** D3：恢复接管/续帧回落——接线方清 metadata.recovery。 */
  onRecovered?: () => void
  /** D4：人类「停止自动恢复」——接线方置 PAUSED（内容保留，不杀核 turn）。 */
  onStopped?: () => void
  /** 预算越界（attempt/生存期）且消息仍活动——接线方决定终态。 */
  onExhausted?: (info: { attempts: number; lastAttribution: KernelAttribution | null; reason: string }) => void
}

interface SessionRecoveryState {
  attempts: number
  inFlight: boolean
  inFlightPromise: Promise<void> | null
  timer: ReturnType<typeof setTimeout> | null
  pending: boolean
  observedDown: boolean
  stopped: boolean
  lastTriple: string | null
  stallCount: number
  lastAttribution: KernelAttribution | null
  // F17 R5 / B4 additions
  phase: RecoveryPhase
  since: number
  absentFirstAt: number | null
  requeueCount: number
  lastReattachAt: number
  // F17 R5 / P1 additions（终态先行·内容补平）
  everDown: boolean
  contentVerifyDone: boolean
}

export interface CoordinatorDeps {
  now: () => number
  setTimeoutFn: (fn: () => void, ms: number) => ReturnType<typeof setTimeout>
  clearTimeoutFn: (handle: ReturnType<typeof setTimeout>) => void
  reconcile: (input: {
    bridgeBaseUrl: string | null | undefined
    kernelSessionId: string | null | undefined
    turnStartedAt: number
  }) => Promise<KernelTruthSnapshot>
}

export class ConnectionRecoveryCoordinator {
  private readonly bindings = new Map<string, RecoveryBinding>()
  private readonly states = new Map<string, SessionRecoveryState>()
  private readonly hooks = new Map<string, SessionHooks>()
  private readonly lastProgress = new Map<string, number>()
  private readonly views = new Map<string, RecoveryView>()
  private readonly listeners = new Set<() => void>()
  private readonly deps: CoordinatorDeps

  constructor(deps: Partial<CoordinatorDeps> = {}) {
    this.deps = {
      now: deps.now ?? (() => Date.now()),
      setTimeoutFn: deps.setTimeoutFn ?? ((fn, ms) => setTimeout(fn, ms)),
      clearTimeoutFn: deps.clearTimeoutFn ?? ((handle) => clearTimeout(handle)),
      reconcile:
        deps.reconcile ??
        ((input) =>
          reconcileKernelTruth({
            bridgeBaseUrl: input.bridgeBaseUrl,
            kernelSessionId: input.kernelSessionId,
            turnStartedAt: input.turnStartedAt
          }))
    }
  }

  /** 绑定回合（幂等覆盖；flag off ⇒ 全旁路——零副作用恒等 R4）。 */
  register(binding: RecoveryBinding): void {
    if (!isConnectionRecoveryEnabled()) return
    const existing = this.states.get(binding.sessionId)
    if (existing?.timer) this.deps.clearTimeoutFn(existing.timer)
    this.bindings.set(binding.sessionId, binding)
    this.states.set(binding.sessionId, {
      attempts: 0,
      inFlight: false,
      inFlightPromise: null,
      timer: null,
      pending: false,
      observedDown: false,
      stopped: false,
      lastTriple: null,
      stallCount: 0,
      lastAttribution: null,
      phase: 'idle',
      since: this.deps.now(),
      absentFirstAt: null,
      requeueCount: 0,
      lastReattachAt: 0,
      everDown: false,
      contentVerifyDone: false
    })
    this.views.delete(binding.sessionId)
    logger.info('F17 R5 recovery binding registered', { sessionId: binding.sessionId, kind: binding.kind ?? 'unknown' })
  }

  /** 解绑（回合收口/消息离开活动集/采纳成功；幂等）。 */
  unregister(sessionId: string, reason = 'cleanup'): void {
    const st = this.states.get(sessionId)
    if (st?.timer) this.deps.clearTimeoutFn(st.timer)
    if (this.bindings.has(sessionId) || st) {
      logger.info('F17 R5 recovery binding released', { sessionId, reason })
    }
    this.bindings.delete(sessionId)
    this.states.delete(sessionId)
    this.lastProgress.delete(sessionId)
    if (this.views.delete(sessionId)) this.emit()
  }

  hasBinding(sessionId: string): boolean {
    return this.bindings.has(sessionId)
  }

  /** 绑定来源（M5/M8 R0' 仅在 channel 类执行；见 RecoveryBinding.kind）。 */
  getBindingKind(sessionId: string): 'sse' | 'channel' | null {
    return this.bindings.get(sessionId)?.kind ?? null
  }

  /** 组件级钩子注入（跨 register 存活；reattach 阶梯 + 本地进展源）。 */
  attachSessionHooks(sessionId: string, hooks: SessionHooks): void {
    const prev = this.hooks.get(sessionId) ?? {}
    this.hooks.set(sessionId, { ...prev, ...hooks })
  }

  detachSessionHooks(sessionId: string): void {
    this.hooks.delete(sessionId)
    this.lastProgress.delete(sessionId)
  }

  /** M5/M8 本地进展打点（组件每次收到本会话帧时调用）。 */
  noteLocalProgress(sessionId: string, atMs?: number): void {
    this.lastProgress.set(sessionId, atMs ?? this.deps.now())
  }

  /** D4 人类「停止自动恢复」（Q-R5-9 独立停止：停恢复不杀核）。 */
  stop(sessionId: string): void {
    const st = this.states.get(sessionId)
    if (!st) return
    st.stopped = true
    if (st.timer) {
      this.deps.clearTimeoutFn(st.timer)
      st.timer = null
    }
    this.bindings.get(sessionId)?.onStopped?.()
    this.setPhase(sessionId, 'paused', 'stopped-by-human', st.lastAttribution, false)
    logger.info('F17 R5 recovery stopped by human', { sessionId })
  }

  /**
   * D4 人类「重试/继续」：重置预算并入队新一轮恢复（不杀核）。
   * 无绑定（已收兵/耗尽）⇒ 返回 false（调用方可提示不可恢复）。
   */
  retry(sessionId: string): boolean {
    const st = this.states.get(sessionId)
    const binding = this.bindings.get(sessionId)
    if (!st || !binding) return false
    st.stopped = false
    st.attempts = 0
    st.requeueCount = 0
    st.absentFirstAt = null
    st.stallCount = 0
    st.lastTriple = null
    this.setPhase(sessionId, 'probing', 'retry-manual', st.lastAttribution)
    this.schedule(sessionId, 0)
    logger.info('F17 R5 recovery manual retry', { sessionId })
    return true
  }

  /**
   * D4 只读视图（ConnectionRecoveryBar 数据源；引用稳定——变更时才换新对象）。
   * 返回 null = 无恢复进行（条不显示）。
   */
  getView(sessionId: string): RecoveryView | null {
    return this.views.get(sessionId) ?? null
  }

  /** D4 订阅（useSyncExternalStore）。 */
  subscribe(listener: () => void): () => void {
    this.listeners.add(listener)
    return () => this.listeners.delete(listener)
  }

  private emit(): void {
    for (const listener of this.listeners) {
      try {
        listener()
      } catch {
        // 订阅者异常不得反噬协调器
      }
    }
  }

  /**
   * M1 连接态边沿消费（断/回；断即首探 + 立即置 interrupted，回边沿再探——「立刻」路径不等哨兵超时）。
   * 未见断窗的 up 边沿不打扰（挂载初期/他会话噪）。
   */
  notifyConnectionState(sessionId: string, connected: boolean, atMs?: number): void {
    if (!isConnectionRecoveryEnabled()) return
    const st = this.states.get(sessionId)
    const binding = this.bindings.get(sessionId)
    if (!st || !binding || st.stopped) return
    if (!connected) {
      st.observedDown = true
      // F17 R5 / P1：本轮曾断（内容补平资格；跨「回边沿」后仍保留至本轮收口）
      st.everDown = true
      logger.info('F17 R5 connection down observed', { sessionId, atMs })
      // A1：传输级即时置「被打断·自愈中」（不必等语义超时）
      this.setPhase(sessionId, 'observing', 'connection-down', st.lastAttribution)
      this.schedule(sessionId, 0)
      return
    }
    if (!st.observedDown) return
    st.observedDown = false
    logger.info('F17 R5 connection restored, reconcile scheduled', { sessionId, atMs })
    this.schedule(sessionId, 0)
  }

  /**
   * F17 R5 / P1（2026-10-07 收尾修复）：终态帧观测（「终态先行·内容补平」触发源）。
   *
   * 背景（B6 live 实证 XR2 短断窗）：断窗内 delta 全丢且**终态帧在重连后先到** ⇒ 消息以
   * success 收口（消息离场、协调器 tick 不再接管）而本地答复文本为空——内容缺口无补平。
   * 本钩子在终态（finish/complete）到达时，若**本轮曾断连**（everDown）则触发一次性
   * 内容完整性复核：核 completed 证据在场且本地文本 < 核记录 ⇒ 执行一次 pull-resume
   * 式采纳（按 id 幂等 upsert + 文本单调；不新建消息、不改 id、不谎报）。
   *
   * 纪律：卡 B 不变——只有 completed 证据在场才补；核不可达/无证据 ⇒ 不动作、留痕；
   * 单次性（contentVerifyDone）；error/abort 终态不补（不把硬失败补成 success）。
   */
  notifyTerminalFrame(sessionId: string, kind: string): void {
    if (!isConnectionRecoveryEnabled()) return
    if (kind !== 'finish' && kind !== 'complete') return
    const st = this.states.get(sessionId)
    const binding = this.bindings.get(sessionId)
    if (!st || !binding) return
    if (!st.everDown || st.contentVerifyDone) return
    st.contentVerifyDone = true
    logger.info('F17 R5 post-terminal content verify scheduled', { sessionId, kind })
    void this.verifyContentAfterTerminal(sessionId, binding, st).catch((error) => {
      logger.warn('F17 R5 post-terminal content verify crashed (non-fatal)', {
        sessionId,
        error: error instanceof Error ? error.message : String(error)
      })
    })
  }

  private async verifyContentAfterTerminal(
    sessionId: string,
    binding: RecoveryBinding,
    st: SessionRecoveryState
  ): Promise<void> {
    try {
      // 终态先行场景：消息已 success 离场，isMessageActive=false 是**预期**（不以此退场）。
      let truth = await this.probe(binding)
      // 核投影写入滞后兜底：可达且回合在收尾（busy/assistant-open）⇒ 单次重试；
      // unreachable/absent 不重试（fail-closed，不动作）。
      if (truth.attribution !== 'done'
          && (truth.attribution === 'busy' || truth.traces === 'assistant-open')) {
        await new Promise<void>((resolve) => {
          this.deps.setTimeoutFn(() => resolve(), 2_000)
        })
        truth = await this.probe(binding)
      }
      if (truth.attribution !== 'done' || !truth.lastAssistant) {
        logger.info('F17 R5 post-terminal content verify: kernel evidence absent, no action', {
          sessionId,
          attribution: truth.attribution,
          traces: truth.traces
        })
        return
      }
      const localText = binding.localText ? normTextLocal(binding.localText()) : null
      if (localText === null) {
        logger.info('F17 R5 post-terminal content verify: no local text source, skip', { sessionId })
        return
      }
      const kernelText = normTextLocal(truth.lastAssistant.text)
      if (!kernelText || localText.length >= kernelText.length) {
        logger.info('F17 R5 post-terminal content verify: no content gap', {
          sessionId,
          localLen: localText.length,
          kernelLen: kernelText.length
        })
        return
      }
      // 代际安全：若已有**新的**绑定接管（下一 turn）⇒ 不采纳（旧轮补平不得污染新轮）；
      // 绑定已被 turn-finally 释放（None）则允许用捕获的 binding 继续（终态先行主形态）。
      const current = this.bindings.get(sessionId)
      if (current !== undefined && current !== binding) {
        logger.info('F17 R5 post-terminal content verify: superseded by new turn, skip', { sessionId })
        return
      }
      this.setPhase(sessionId, 'pulling', 'post-terminal-content-gap', truth.attribution)
      const result = await binding.pullResume(truth)
      logger.info('F17 R5 post-terminal content pull', {
        sessionId,
        ok: result.ok,
        detail: result.detail,
        localLen: localText.length,
        kernelLen: kernelText.length
      })
      if (result.ok) this.markRecovered(sessionId)
    } finally {
      // 仅当仍是本代绑定/状态时释放（防误 unregister 新 turn；state 已被释放则为 no-op）
      if (this.states.get(sessionId) === st) {
        this.unregister(sessionId, 'post-terminal-verified')
      }
    }
  }

  /**
   * K-d 哨兵收敛前拦截（B3 接线）：先尝试 M4 断面续接；成功 ⇒ 调用方不得收敛；
   * 失败/无证据 ⇒ fallback（调用方走原 R4 失败关闭路径，语义与改动前恒等）。
   * 单飞协同：若后台 tick 在飞，先等其结束再复探（幂等采纳门兜底）。
   */
  async tryResumeOnSentinel(sessionId: string): Promise<SentinelResumeOutcome> {
    if (!isConnectionRecoveryEnabled()) return 'disabled'
    const st = this.states.get(sessionId)
    const binding = this.bindings.get(sessionId)
    if (!st || !binding) return 'settled'
    if (st.inFlightPromise) {
      try {
        await st.inFlightPromise
      } catch {
        // 后台 tick 异常已被其内部包壳留痕；此处仅等收敛
      }
    }
    if (!binding.isMessageActive()) return 'settled'
    if (this.deps.now() - binding.turnStartedAt > RECOVERY_CONSTANTS.LIFETIME_MS) return 'fallback'
    try {
      const truth = await this.probe(binding)
      if (!binding.isMessageActive()) return 'settled'
      if (truth.attribution === 'busy') {
        // F21 R14 案5（2026-10-11）：核 busy = 回合真实进行中（合法长静默/等待委派
        // 子代理）——回报 busy 且**不** fallback（调用方继续 processing，不落「回合
        // 中断」错误块）。终态责任链：真实终态帧 / 主进程 T-01 看门狗（busy 有界重臂，
        // EurekaAgentService.ts:1329-1340）/ 协调器观察，均不悬空。
        st.lastAttribution = truth.attribution
        logger.info('F17 R5 sentinel pre-check: kernel busy, hold (R14 A: no fallback)', {
          sessionId,
          attribution: truth.attribution
        })
        return 'busy'
      }
      if (truth.attribution !== 'done') return 'fallback'
      this.setPhase(sessionId, 'pulling', 'sentinel-precheck', truth.attribution)
      const result = await binding.pullResume(truth)
      if (result.ok) {
        this.unregister(sessionId, 'resumed-sentinel')
        return 'resumed'
      }
      this.unregister(sessionId, `resume-gate-${result.detail ?? 'failed'}`)
      return 'fallback'
    } catch (error) {
      logger.warn('F17 R5 sentinel pre-check failed (fallback to R4)', {
        sessionId,
        error: error instanceof Error ? error.message : String(error)
      })
      return 'fallback'
    }
  }

  /** 测试/诊断只读快照。 */
  getStateForTest(sessionId: string): {
    attempts: number
    inFlight: boolean
    timerArmed: boolean
    stallCount: number
    lastAttribution: KernelAttribution | null
    observedDown: boolean
    phase: RecoveryPhase
    requeueCount: number
    everDown: boolean
    contentVerifyDone: boolean
  } | null {
    const st = this.states.get(sessionId)
    if (!st) return null
    return {
      attempts: st.attempts,
      inFlight: st.inFlight,
      timerArmed: st.timer !== null,
      stallCount: st.stallCount,
      lastAttribution: st.lastAttribution,
      observedDown: st.observedDown,
      phase: st.phase,
      requeueCount: st.requeueCount,
      everDown: st.everDown,
      contentVerifyDone: st.contentVerifyDone
    }
  }

  /** 测试隔离：清空全部绑定与定时器。 */
  __disposeAllForTest(): void {
    for (const sessionId of [...this.states.keys()]) this.unregister(sessionId, 'test-dispose')
    this.hooks.clear()
    this.lastProgress.clear()
    this.views.clear()
    this.listeners.clear()
  }

  private setPhase(
    sessionId: string,
    phase: RecoveryPhase,
    reason: string,
    lastKernelState: KernelAttribution | null,
    notifyInterrupted = true
  ): void {
    const st = this.states.get(sessionId)
    const binding = this.bindings.get(sessionId)
    if (!st || !binding) return
    if (st.phase !== phase) st.since = this.deps.now()
    st.phase = phase
    if (phase === 'idle') {
      if (this.views.delete(sessionId)) this.emit()
      return
    }
    const view: RecoveryView = {
      sessionId,
      phase,
      attempt: st.attempts,
      lastAttribution: lastKernelState ?? st.lastAttribution,
      stopped: st.stopped
    }
    this.views.set(sessionId, view)
    if (notifyInterrupted && phase !== 'paused') {
      try {
        binding.onInterrupted?.({ phase, attempt: st.attempts, reason, lastKernelState, since: st.since })
      } catch (error) {
        logger.warn('F17 R5 onInterrupted handler failed (non-fatal)', {
          sessionId,
          error: error instanceof Error ? error.message : String(error)
        })
      }
    }
    this.emit()
  }

  private markRecovered(sessionId: string): void {
    const st = this.states.get(sessionId)
    const binding = this.bindings.get(sessionId)
    if (!st || !binding) return
    try {
      binding.onRecovered?.()
    } catch (error) {
      logger.warn('F17 R5 onRecovered handler failed (non-fatal)', {
        sessionId,
        error: error instanceof Error ? error.message : String(error)
      })
    }
    this.setPhase(sessionId, 'observing', 'recovered', st.lastAttribution, false)
  }

  private schedule(sessionId: string, delayMs: number): void {
    const st = this.states.get(sessionId)
    if (!st || st.stopped) return
    // 注：in-flight 期间**允许**排程（tick 内部 scheduleNext 走此路径；macrotask 定时器
    // 必在本次 tick 的 finally（微任务链）之后触发——不会重入）。外部显式触发的跳过
    // 由 tick 入口的 inFlight 分支转 pending 续排（见 tick finally）。
    if (st.timer) {
      // 已有排程（单飞合并）；**即时信号（delay 0，断/回边沿）抢先重排**——
      // 回边沿不得被长尾退避（30s）拖延（A1「立刻」）。
      if (delayMs > 0) return
      this.deps.clearTimeoutFn(st.timer)
      st.timer = null
    }
    st.timer = this.deps.setTimeoutFn(() => {
      st.timer = null
      void this.tick(sessionId).catch((error) => {
        logger.warn('F17 R5 recovery tick crashed (non-fatal)', {
          sessionId,
          error: error instanceof Error ? error.message : String(error)
        })
      })
    }, delayMs)
  }

  private scheduleNext(sessionId: string): void {
    const st = this.states.get(sessionId)
    if (!st || st.stopped) return
    const idx = Math.max(0, Math.min(st.attempts - 1, RECOVERY_CONSTANTS.BACKOFF_MS.length - 1))
    const stalled = st.stallCount >= RECOVERY_CONSTANTS.STALL_K
    const delay = stalled
      ? RECOVERY_CONSTANTS.BACKOFF_MS[RECOVERY_CONSTANTS.BACKOFF_MS.length - 1]
      : RECOVERY_CONSTANTS.BACKOFF_MS[idx]
    this.schedule(sessionId, delay)
  }

  private async probe(binding: RecoveryBinding): Promise<KernelTruthSnapshot> {
    return this.deps.reconcile({
      bridgeBaseUrl: binding.bridgeBaseUrl(),
      kernelSessionId: binding.kernelSessionId(),
      turnStartedAt: binding.turnStartedAt
    })
  }

  /**
   * 卡 A（安全重投）全条件求值——任一不过即拒（fail-closed；H2 重复副作用防线）。
   * 见 R5 设计稿 §2.3 卡 A。
   */
  private checkRequeueCardA(
    binding: RecoveryBinding,
    truth: KernelTruthSnapshot,
    st: SessionRecoveryState
  ): boolean {
    if (st.stopped) return false // A6 人类未打断
    if (!binding.requeue) return false
    if (st.requeueCount >= RECOVERY_CONSTANTS.REQUEUE_MAX_PER_BINDING) return false // A5 有界
    const hadEvidence = binding.hadExecutionEvidence?.()
    if (hadEvidence === undefined || hadEvidence) return false // A1：本轮从未收到执行证据（无源 ⇒ fail-closed）
    if (!truth.reachable || truth.kernelBusy !== false) return false // A2 桥可达 ∧ 核探针成功 ∧ 核 idle
    if (truth.traces !== 'none') return false // A3 核投影双零痕迹（absent 已隐含；双保）
    const now = this.deps.now()
    if (st.absentFirstAt === null) {
      st.absentFirstAt = now
      return false // A4 首次零痕迹探针（等待双探间隔）
    }
    if (now - st.absentFirstAt < RECOVERY_CONSTANTS.REQUEUE_CONFIRM_DELTA_MS) return false // A4 间隔不足
    return true // 全过
  }

  private async tryReattach(sessionId: string, binding: RecoveryBinding, st: SessionRecoveryState): Promise<boolean> {
    const hookReattach = this.hooks.get(sessionId)?.reattach
    const reattach = hookReattach ?? binding.reattach
    if (!reattach) return false
    const now = this.deps.now()
    // 首次 reattach 不受「距上次 reattach」节流约束（lastReattachAt 初始 0 = 从未）
    if (st.lastReattachAt !== 0 && now - st.lastReattachAt < RECOVERY_CONSTANTS.REATTACH_SILENCE_MS) return false
    const lastLocal = this.hooks.get(sessionId)?.lastLocalProgressAt?.() ?? this.lastProgress.get(sessionId) ?? null
    const silent =
      lastLocal === null
        ? st.stallCount >= RECOVERY_CONSTANTS.REATTACH_STALL_K
        : now - lastLocal >= RECOVERY_CONSTANTS.REATTACH_SILENCE_MS
    if (!silent) return false
    st.lastReattachAt = now
    this.setPhase(sessionId, 'reattaching', 'renderer-silent', st.lastAttribution)
    try {
      const result = await reattach()
      if (result.ok) {
        this.markRecovered(sessionId)
        return true
      }
      logger.warn('F17 R5 reattach not recovered yet', { sessionId, detail: result.detail })
    } catch (error) {
      logger.warn('F17 R5 reattach failed (non-fatal)', {
        sessionId,
        error: error instanceof Error ? error.message : String(error)
      })
    }
    return false
  }

  private async tick(sessionId: string): Promise<RecoveryTickOutcome> {
    const st = this.states.get(sessionId)
    const binding = this.bindings.get(sessionId)
    if (!st || !binding || st.stopped) return 'skipped'
    if (st.inFlight) {
      st.pending = true
      return 'skipped'
    }
    if (!binding.isMessageActive()) {
      this.unregister(sessionId, 'inactive')
      return 'inactive'
    }
    if (this.deps.now() - binding.turnStartedAt > RECOVERY_CONSTANTS.LIFETIME_MS) {
      return this.exhaust(sessionId, 'lifetime')
    }
    // 非 busy 类 attempt 上限；busy 类仅受生存期限（防误伤核上长回合）
    if (st.attempts >= RECOVERY_CONSTANTS.MAX_ATTEMPTS_PER_BINDING && st.lastAttribution !== 'busy') {
      return this.exhaust(sessionId, 'max-attempts')
    }

    st.inFlight = true
    let outcome: RecoveryTickOutcome = 'observing'
    const run = async (): Promise<void> => {
      try {
        const truth = await this.probe(binding)
        if (!binding.isMessageActive()) {
          this.unregister(sessionId, 'inactive-after-probe')
          outcome = 'inactive'
          return
        }
        st.lastAttribution = truth.attribution
        const triple = `${truth.attribution}|${truth.traces}`
        if (triple === st.lastTriple) st.stallCount += 1
        else {
          st.lastTriple = triple
          st.stallCount = 0
        }
        logger.info('F17 R5 recovery tick', {
          sessionId,
          attempt: st.attempts + 1,
          attribution: truth.attribution,
          traces: truth.traces,
          stallCount: st.stallCount
        })

        if (truth.attribution === 'done') {
          this.setPhase(sessionId, 'pulling', 'kernel-done', truth.attribution)
          const result = await binding.pullResume(truth)
          if (result.ok) {
            this.unregister(sessionId, 'resumed')
            outcome = 'resumed'
            return
          }
          // 采纳门失败（B1/B2/B3）——不翻转不新建不重试（假恢复防线）；交回 R4
          this.unregister(sessionId, `resume-gate-${result.detail ?? 'failed'}`)
          outcome = 'yielded'
          this.notifyExhausted(sessionId, binding, st.attempts + 1, truth.attribution, `resume-gate-${result.detail ?? 'failed'}`)
          return
        }

        if (truth.attribution === 'busy') {
          // M5/M8：渲染侧静默超窗 ⇒ 重订阅/管线重建/快照收敛
          this.setPhase(sessionId, 'observing', 'kernel-busy', truth.attribution)
          const recovered = await this.tryReattach(sessionId, binding, st)
          st.attempts += 1
          this.scheduleNext(sessionId)
          outcome = recovered ? 'observing' : 'observing'
          return
        }

        if (truth.attribution === 'absent') {
          // M6：卡 A 全过 ⇒ 安全重投（恰一次；严格 bounded）
          this.setPhase(sessionId, 'probing', 'kernel-absent', truth.attribution)
          if (this.checkRequeueCardA(binding, truth, st)) {
            this.setPhase(sessionId, 'requeueing', 'safe-requeue', truth.attribution)
            try {
              const r = await binding.requeue!(truth)
              if (r.ok) {
                st.requeueCount += 1
                logger.info('F17 R5 safe requeue issued', { sessionId, requeueCount: st.requeueCount })
              } else {
                logger.warn('F17 R5 safe requeue declined', { sessionId, detail: r.detail })
              }
            } catch (error) {
              logger.warn('F17 R5 safe requeue failed (non-fatal)', {
                sessionId,
                error: error instanceof Error ? error.message : String(error)
              })
            }
          }
          st.attempts += 1
          this.scheduleNext(sessionId)
          return
        }

        if (truth.attribution === 'unreachable') {
          // 有界退避 + 触达内核就绪（节流）
          this.setPhase(sessionId, 'probing', 'kernel-unreachable', truth.attribution)
          const ensure = binding.ensureKernelReady
          if (ensure && st.attempts % RECOVERY_CONSTANTS.ENSURE_READY_EVERY === 0) {
            try {
              await ensure()
            } catch (error) {
              logger.warn('F17 R5 ensureKernelReady failed (non-fatal)', {
                sessionId,
                error: error instanceof Error ? error.message : String(error)
              })
            }
          }
          st.attempts += 1
          this.scheduleNext(sessionId)
          return
        }

        // truncated（卡 D：不可自动重投——核侧可能已执行副作用）⇒ 有界重探等待
        this.setPhase(sessionId, 'probing', 'kernel-truncated', truth.attribution)
        st.attempts += 1
        this.scheduleNext(sessionId)
      } catch (error) {
        // 异常留痕不反噬（同哨兵 fire 纪律）；有界重试
        logger.warn('F17 R5 recovery tick failed (non-fatal)', {
          sessionId,
          error: error instanceof Error ? error.message : String(error)
        })
        st.attempts += 1
        this.scheduleNext(sessionId)
      }
    }
    st.inFlightPromise = run()
    try {
      await st.inFlightPromise
    } finally {
      st.inFlight = false
      st.inFlightPromise = null
      if (st.pending && !st.stopped) {
        st.pending = false
        this.schedule(sessionId, 0)
      }
    }
    return outcome
  }

  private exhaust(sessionId: string, reason: string): RecoveryTickOutcome {
    const st = this.states.get(sessionId)
    const binding = this.bindings.get(sessionId)
    if (!st || !binding || st.stopped) return 'skipped'
    if (!binding.isMessageActive()) {
      this.unregister(sessionId, 'inactive')
      return 'inactive'
    }
    logger.warn('F17 R5 recovery exhausted', {
      sessionId,
      attempts: st.attempts,
      lastAttribution: st.lastAttribution,
      reason
    })
    // interrupted-settled：置等待人类阶段（视图保留「等待人类」），再交回接线方决定终态
    this.setPhase(sessionId, 'waiting-human', `exhausted-${reason}`, st.lastAttribution)
    this.unregister(sessionId, `exhausted-${reason}`)
    this.notifyExhausted(sessionId, binding, st.attempts, st.lastAttribution, `exhausted-${reason}`)
    return 'exhausted'
  }

  private notifyExhausted(
    sessionId: string,
    binding: RecoveryBinding,
    attempts: number,
    lastAttribution: KernelAttribution | null,
    reason: string
  ): void {
    try {
      binding.onExhausted?.({ attempts, lastAttribution, reason })
    } catch (error) {
      logger.warn('F17 R5 onExhausted handler failed (non-fatal)', {
        sessionId,
        error: error instanceof Error ? error.message : String(error)
      })
    }
  }
}

/** 进程级单例（生产接线面）。 */
export const connectionRecoveryCoordinator = new ConnectionRecoveryCoordinator()

export const __resetConnectionRecoveryForTest = (): void => {
  connectionRecoveryCoordinator.__disposeAllForTest()
}
