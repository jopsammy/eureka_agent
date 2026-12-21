import type { TextStreamPart } from 'ai'

import { assertChildLifecycleLegal, failureKindOfReason, stateFromChildLifecycle, type SubagentState } from './subagentState'

export interface ChildSessionStreamChunk {
  childSessionId: string
  chunk: TextStreamPart<any> | { type: 'stream-ended' }
}

/**
 * 子会话生命周期状态机（2026-08-25 方案C）。
 * 状态转换必须有证据，HTTP 200 不是证据。
 */
export type ChildLifecycle =
  | 'idle'
  | 'opening'
  | 'running'
  | 'stopping'
  | 'succeeded'
  | 'failed'
  | 'cancelled'
  | 'unknown'

/**
 * M13 H1=A（GN-004 R2R3 P1-1）：人类终止的 cause。仅 `cancelled` 终态携带
 * （add-only；`reason` 仍只用于 failed 的 error / human_aborted 历史分类）。
 */
export type ChildLifecycleCause = 'human_terminated'

export interface ChildLifecycleStatus {
  childSessionId: string
  state: ChildLifecycle
  /** failed 时的细分原因：核端失败 / 人工中止 */
  reason?: 'error' | 'human_aborted'
  /** cancelled 的人类终止 cause（M13 §2.2.2；add-only）。 */
  cause?: ChildLifecycleCause
}

/**
 * C1（2026-12-15，canonical `terminal_resumable` 三态）：terminal-bearing 事件终态分类。
 * - `settle`：明确终态（succeeded/failed/cancelled）；
 * - `interrupted`：canonical interrupted（resumable=true/null）非运行态（2026-12-17 人类裁决
 *   「改 Cherry C1」：不得保持 running / 不等待自动续跑）；协调器七态无 interrupted/blocked，
 *   投影 unknown（不冒充 succeeded/failed/cancelled；新 run 可经 beginRun 复位墓碑重新起步）；
 * - `wait`：保留位（旧分类兼容；裁决后 canonical interrupted 不再走 wait）。
 */
export type ChildTerminalClassification =
  | { kind: 'settle'; state: 'succeeded' | 'failed' | 'cancelled'; reason?: 'error' | 'human_aborted'; cause?: ChildLifecycleCause }
  | { kind: 'interrupted'; resumable: boolean | null; why: string }
  | { kind: 'wait'; why: string }

type ChildSessionChunkListener = (payload: ChildSessionStreamChunk) => void
type ChildLifecycleListener = (status: ChildLifecycleStatus) => void

/** 事件流订阅源（GlobalEventStream 注入）：按 sessionId 订阅，返回取消订阅函数。 */
export type SubscribeFn<Event> = (sessionId: string, listener: (event: Event) => void) => () => void

type ChildSessionCoordinatorOptions<Event> = {
  subscribe: SubscribeFn<Event>
  getSessionId: (event: Event) => string
  isTurnComplete: (event: Event, childSessionId: string) => boolean
  /** 核端回合失败终态（step.failed / finish='error'）——区别于正常结束，用于区分 succeeded/failed。 */
  isTurnFailed?: (event: Event, childSessionId: string) => boolean
  /**
   * C1（2026-12-15）：terminal-bearing 事件 canonical 终态分类（可选；缺省走旧 isTurnFailed 二值语义）。
   * 用于区分可续中断（wait，不结算）与永久终态（settle）。
   */
  classifyTerminal?: (event: Event, childSessionId: string) => ChildTerminalClassification | null
  mapEvent: (event: Event) => TextStreamPart<any> | null
  onListenerError?: (childSessionId: string, error: unknown) => void
}

/**
 * R15 W2-E3（2026-11-18，变更档 20261118_模块0_并发复用拒绝与fork.md）：
 * 同 `childSessionId` 已有活跃 run 时再次请求「启动运行」的 typed error 码。
 * 语义 = 拒绝（不产生第二个 run、不改既有 run 状态），与 `attach()` 的幂等复用显式区分。
 */
export const CHILD_SESSION_BUSY = 'EUREKA_CHILD_SESSION_BUSY' as const

/**
 * `start()`（strict 运行启动）/ `attach()`（幂等 attach）的统一返回：
 * - `ok:true` + `runId`（generation，run 级标识）；
 * - `ok:false` + `error=EUREKA_CHILD_SESSION_BUSY` + 既有 run 的 `state`/`runId`（拒绝证据）；
 * - `ok:false` + 其它 `error`（空 id / 建订阅失败）。
 */
export type StartResult =
  | { ok: true; childSessionId: string; runId: number }
  | { ok: false; error: typeof CHILD_SESSION_BUSY; childSessionId: string; state: ChildLifecycle; runId: number }
  | { ok: false; error: string }
/** interrupt 通道应答：accepted=核端受理中断请求；error=请求失败 */
type InterruptResult = 'accepted' | 'error'
type StopOptions = {
  /**
   * 停止确认闭环：向桥接发起 interrupt。HTTP 200 不是证据——
   * 须随后经 pollBusy 确认核端 idle，才允许 stopping → failed(human_aborted)。
   */
  interrupt: (childSessionId: string) => Promise<InterruptResult>
  /**
   * 查询核端该会话是否仍在运行（busy）。三态口径（T-13）：
   * true=仍在运行 / false=确认已停止 / 'unknown'=无法取得证据（桥接不可达等）——
   * 'unknown' 不是「已停止」的证据，停止确认继续轮询至上限后落 unknown。
   */
  pollBusy: (childSessionId: string) => Promise<boolean | 'unknown'>
  /** 停止确认轮询间隔，默认 200ms */
  confirmIntervalMs?: number
  /** 停止确认轮询次数上限，默认 10 次；超出则置 unknown */
  confirmAttempts?: number
  /**
   * F02-R10 WP4：事件驱动唤醒（mirror 收到目标 sid 的状态事件时提前结束本拍等待）。
   * **仅作唤醒信号**——绝不作为 idle 证据；每拍仍先 `pollBusy` 取真值判定。
   * 缺省未提供 ⇒ 逐字旧行为（只按 `confirmIntervalMs` sleep）；等待失败/超时 ⇒ sleep 兜底。
   */
  waitForChange?: (childSessionId: string, timeoutMs: number) => Promise<unknown>
  /**
   * M13 H1=A（P1-1）：人类终止上下文。存在时确认 idle 的终态为
   * `cancelled + cause='human_terminated'`（不再新写 failed/human_aborted）；
   * 缺省保持旧行为（guard/system/全局停止）。
   */
  terminal?: { state: 'cancelled'; cause: ChildLifecycleCause }
}

const isTerminal = (state: ChildLifecycle): boolean =>
  state === 'succeeded' || state === 'failed' || state === 'cancelled' || state === 'unknown'

export class ChildSessionCoordinator<Event> {
  private readonly listeners = new Map<string, Set<ChildSessionChunkListener>>()
  private readonly lifecycleListeners = new Map<string, Set<ChildLifecycleListener>>()
  private readonly unsubscribers = new Map<string, () => void>()
  private readonly generations = new Map<string, number>()
  private readonly states = new Map<string, ChildLifecycleStatus>()
  /** 进行中的停止确认闭环，防止重复发起 */
  private readonly stopConfirmations = new Map<string, Promise<ChildLifecycleStatus>>()

  constructor(private readonly options: ChildSessionCoordinatorOptions<Event>) {}

  // ---- 状态查询 ----------------------------------------------------------

  getStatus(childSessionId: string): ChildLifecycleStatus {
    return this.states.get(childSessionId) ?? { childSessionId, state: 'idle' }
  }

  /**
   * f14 SB2 / E54：本项目（协调器）生命周期在**唯一状态机**中的投影值。
   * 协调器 = 内核事件的投影与聚合（plans/01 §3.3 第 3 层）；对外 IPC 仍返回 legacy 七态
   * （`getStatus`），统一状态经本方法暴露给需要状态机口径的消费者。
   */
  getState(childSessionId: string): SubagentState {
    return stateFromChildLifecycle(this.getStatus(childSessionId).state)
  }

  /** 该子会话当前是否仍有活跃订阅（终态 cleanup 后为 false；resume 重新 attach 判据）。 */
  isSubscribed(childSessionId: string): boolean {
    return this.unsubscribers.has(childSessionId)
  }

  onLifecycleChange(childSessionId: string, listener: ChildLifecycleListener): () => void {
    let listeners = this.lifecycleListeners.get(childSessionId)
    if (!listeners) {
      listeners = new Set()
      this.lifecycleListeners.set(childSessionId, listeners)
    }
    listeners.add(listener)
    return () => {
      listeners.delete(listener)
      if (listeners.size === 0) this.lifecycleListeners.delete(childSessionId)
    }
  }

  private transition(
    childSessionId: string,
    state: ChildLifecycle,
    reason?: 'error' | 'human_aborted',
    cause?: ChildLifecycleCause
  ): ChildLifecycleStatus {
    const current = this.states.get(childSessionId) ?? { childSessionId, state: 'idle' as ChildLifecycle }
    // M13 H1=A：cancelled 只带 cause、不带 reason；failed 老路径只带 reason。
    const normalizedReason = state === 'failed' ? reason : undefined
    const normalizedCause = state === 'cancelled' ? (cause ?? 'human_terminated') : undefined
    // 终态不可逆；同态不重复广播
    if (isTerminal(current.state)) return current
    if (current.state === state && current.reason === normalizedReason && current.cause === normalizedCause) return current
    // f14 SB2 / E54：状态变更须在唯一状态机中存在合法路径（fail-loud，禁止不可达跳变）
    assertChildLifecycleLegal(current.state, state, failureKindOfReason(normalizedReason))
    const next: ChildLifecycleStatus = { childSessionId, state, reason: normalizedReason }
    if (normalizedCause) next.cause = normalizedCause
    this.states.set(childSessionId, next)
    const listeners = this.lifecycleListeners.get(childSessionId)
    if (listeners) {
      for (const listener of listeners) {
        try {
          listener(next)
        } catch (error) {
          this.options.onListenerError?.(childSessionId, error)
        }
      }
    }
    return next
  }

  // ---- 流监听 ------------------------------------------------------------

  registerListener(childSessionId: string, listener: ChildSessionChunkListener): () => void {
    let listeners = this.listeners.get(childSessionId)
    if (!listeners) {
      listeners = new Set()
      this.listeners.set(childSessionId, listeners)
    }
    listeners.add(listener)

    return () => {
      listeners.delete(listener)
      if (listeners.size === 0) {
        this.listeners.delete(childSessionId)
        this.stop(childSessionId)
      }
    }
  }

  /**
   * 启动一次子会话运行（**strict 入口**，R15 W2-E3）。
   *
   * 准入判据 = 是否已有活跃 run（`opening/running/stopping` 状态、仍有订阅、或停止确认闭环
   * 在途——`stop()` 无 options 只断订阅不改状态，故不能只看订阅）：
   * - 已有活跃 run ⇒ **typed 拒绝** `{ok:false, error:'EUREKA_CHILD_SESSION_BUSY', state,
   *   runId}`：不产生第二个 run、不改变既有 run 状态（不得把运行中置 failed）。
   * - 无活跃 run ⇒ 建立新 run（终态墓碑先复位；generation+1 = 新 runId）。
   *
   * 幂等重入（重连 / 重复注册）**必须**走显式入口 `attach()`——两语义不得混同。
   */
  start(childSessionId: string): Promise<StartResult> {
    if (!childSessionId) return Promise.resolve({ ok: false, error: 'childSessionId 不能为空' })
    const active = this.activeRun(childSessionId)
    if (active) {
      return Promise.resolve({
        ok: false,
        error: CHILD_SESSION_BUSY,
        childSessionId,
        state: active.state,
        runId: this.generations.get(childSessionId) ?? 0
      })
    }
    return this.beginRun(childSessionId)
  }

  /**
   * 幂等 attach（**显式重入入口**，R15 W2-E3）：已有订阅时复用既有 run 并返回 ok，
   * 不声明新 run、不新增订阅。用途 = 重连 / 重复登记（如 `startChildStreamBridge` 的
   * `bridgedChildren` 守护路径）。
   */
  attach(childSessionId: string): Promise<StartResult> {
    if (!childSessionId) return Promise.resolve({ ok: false, error: 'childSessionId 不能为空' })
    if (this.unsubscribers.has(childSessionId)) {
      return Promise.resolve({
        ok: true,
        childSessionId,
        runId: this.generations.get(childSessionId) ?? 0
      })
    }
    // 2026-12-17：活跃 run（opening/running/stopping）但无订阅（如 stop() 纯断流后）
    // 不得 beginRun → opening（唯一状态机无可达路径会同步抛错，事故 app.log 22:17:06）。
    const active = this.activeRun(childSessionId)
    if (active) {
      return Promise.resolve({
        ok: false,
        error: CHILD_SESSION_BUSY,
        childSessionId,
        state: active.state,
        runId: this.generations.get(childSessionId) ?? 0
      })
    }
    return this.beginRun(childSessionId)
  }

  /** 既有活跃 run 的当前状态（无活跃 run ⇒ null）。 */
  private activeRun(childSessionId: string): ChildLifecycleStatus | null {
    if (this.stopConfirmations.has(childSessionId) || this.unsubscribers.has(childSessionId)) {
      return this.getStatus(childSessionId)
    }
    const status = this.getStatus(childSessionId)
    return status.state === 'opening' || status.state === 'running' || status.state === 'stopping'
      ? status
      : null
  }

  /** 建立新 run：复位上一条 run 的终态墓碑 → opening → generation+1（新 runId）→ 建订阅。 */
  private beginRun(childSessionId: string): Promise<StartResult> {
    // 终态不可逆只约束单条 run：同 sid 的下一条 run 必须能从墓碑态重新起步
    // （E1 run 级作用域；否则 transition(opening) 被 isTerminal 短路，新 run 静默停在旧刻记）。
    if (isTerminal(this.getStatus(childSessionId).state)) this.states.delete(childSessionId)
    this.transition(childSessionId, 'opening')
    const generation = (this.generations.get(childSessionId) ?? 0) + 1
    this.generations.set(childSessionId, generation)
    return this.connect(childSessionId, generation)
  }

  /**
   * 停止子会话流。停止确认闭环（方案C证据规则）：
   * - 无 interrupt/pollBusy 选项：只断本地流（向后兼容），状态不变（离开视图 ≠ 失败）。
   * - 有选项：interrupt → 轮询核端 busy → 确认 idle 才 stopping → failed(human_aborted)；
   *   轮询期间保持 stopping；超时/无法确认 → unknown。HTTP 200 一律不算证据。
   */
  stop(childSessionId: string, options?: StopOptions): Promise<ChildLifecycleStatus> | ChildLifecycleStatus {
    this.generations.set(childSessionId, (this.generations.get(childSessionId) ?? 0) + 1)
    const unsubscribe = this.unsubscribers.get(childSessionId)
    if (unsubscribe) {
      this.unsubscribers.delete(childSessionId)
      unsubscribe()
    }

    if (!options) {
      // 纯断流：只释放本地流资源（generation 已 +1、订阅已注销），
      // 不改治理子会话的执行状态——「离开视图」≠「子会话失败」。
      return this.getStatus(childSessionId)
    }

    const current = this.getStatus(childSessionId)
    if (isTerminal(current.state)) {
      // F-D（2026-08-29）：unknown 是「无法取得停止证据」而非「已停止」事实——允许
      // 重试停止（复位状态机后重走 interrupt → 确认闭环）。否则一次桥接抖动即永久
      // 毒化该子会话的停止入口（④-b 活测实证：首次失败落 unknown 后，后续暂停/停止
      // 点击全部被 isTerminal 短路，连 interrupt HTTP 都不再发）。
      if (current.state !== 'unknown') return current
      const pending = this.stopConfirmations.get(childSessionId)
      if (pending) return pending
      this.states.delete(childSessionId)
    }
    const existing = this.stopConfirmations.get(childSessionId)
    if (existing) return existing

    this.transition(childSessionId, 'stopping')
    const intervalMs = options.confirmIntervalMs ?? 200
    const attempts = options.confirmAttempts ?? 10
    const confirmation = (async (): Promise<ChildLifecycleStatus> => {
      try {
        const interrupt = await options.interrupt(childSessionId)
        if (interrupt === 'error') {
          return this.transition(childSessionId, 'unknown')
        }
        for (let attempt = 0; attempt < attempts; attempt++) {
          const probe = await options.pollBusy(childSessionId)
          // T-13 三态口径：'unknown'（无法取得核端证据，如桥接不可达）不算
          // 「已停止」的证据——继续轮询至上限；只有明确的 false（确认 idle）
          // 才允许结算。M13 H1=A：携带人类终止上下文 ⇒ cancelled(human_terminated)；
          // 无上下文保持旧 failed(human_aborted)（guard/system/全局停止）。
          if (probe !== 'unknown' && !probe) {
            if (options.terminal) {
              return this.transition(childSessionId, 'cancelled', undefined, options.terminal.cause)
            }
            return this.transition(childSessionId, 'failed', 'human_aborted')
          }
          // F02-R10 WP4：事件驱动唤醒——mirror 收到目标 sid 的状态事件时立即进下一拍；
          // 无事件/等待器失败/超时 ⇒ 固定 interval sleep 兜底（缺省 = 逐字旧行为）。
          // 唤醒结果**不参与** idle 判定（下一拍 pollBusy 才是唯一证据源）。
          await this.waitNextConfirmationTick(childSessionId, intervalMs, options.waitForChange)
        }
        // 超时仍 busy / 始终无法取得权威状态：落 unknown（绝不把未知当已停止）
        return this.transition(childSessionId, 'unknown')
      } catch {
        return this.transition(childSessionId, 'unknown')
      } finally {
        this.stopConfirmations.delete(childSessionId)
      }
    })()
    this.stopConfirmations.set(childSessionId, confirmation)
    return confirmation
  }

  /**
   * 凭外部证据源一次性对账收口（T-03，2026-08-27 时序故障注入测试族）。
   *
   * 缺陷锚：订阅建立前的登记窗口内（registerChildSession await 期间），该 child
   * 频道在 GlobalEventStream 无订阅者，终态事件被 dispatch 直接丢弃——快子会话
   * 秒级跑完则 coordinator 永久 running。
   *
   * 仅当当前非终态时沉降；发射 stream-ended 驱动监听方（渲染层 bus 转发）收口
   * 并回收订阅，与事件路径终态清理保持一致。
   */
  settleFromEvidence(
    childSessionId: string,
    state: 'succeeded' | 'failed' | 'cancelled',
    reason?: 'error' | 'human_aborted',
    /** 证据种类（状态机合法边可选证据；当前调用方传 undefined，保留位以对齐统一状态机）。 */
    _evidenceKind?: 'action_receipt' | 'cancel_reason',
    cause?: ChildLifecycleCause
  ): ChildLifecycleStatus {
    const current = this.getStatus(childSessionId)
    if (isTerminal(current.state)) return current
    const next = this.transition(childSessionId, state, reason, cause)
    this.finishSettlement(childSessionId)
    return next
  }

  /**
   * C1 裁决（人类 2026-12-17）：canonical interrupted（resumable=true/null）非运行态沉降。
   * 协调器七态无 interrupted/blocked → 投影 unknown（非运行；不冒充 succeeded/failed/cancelled；
   * 新 run 可经 attach/start → beginRun 复位墓碑重新起步）。用于 T-03 反查 status='interrupted'。
   */
  settleInterrupted(childSessionId: string): ChildLifecycleStatus {
    const current = this.getStatus(childSessionId)
    if (isTerminal(current.state)) return current
    const next = this.transition(childSessionId, 'unknown')
    this.finishSettlement(childSessionId)
    return next
  }

  private finishSettlement(childSessionId: string): void {
    this.emit(childSessionId, { type: 'stream-ended' })
    const unsubscribe = this.unsubscribers.get(childSessionId)
    if (unsubscribe) {
      this.cleanup(childSessionId, unsubscribe)
    } else {
      this.listeners.delete(childSessionId)
      this.lifecycleListeners.delete(childSessionId)
      // R15 W2-E3：generation 不随终态清理——runId 必须对同 sid 单调递增（run 级标识
      // 不得回卷；`states` 同样保留终态条目，二者同生命周期）。
    }
  }

  // ---- 内部 ---------------------------------------------------------------

  /**
   * F02-R10 WP4：确认拍之间的等待。缺省 = 固定 interval sleep（逐字旧行为）；
   * 提供 `waitForChange` 时与其竞争——事件先到 ⇒ 提前进下一拍（pollBusy 仍为唯一判定），
   * 等待器失败/超时 ⇒ 退化为固定 sleep（不破坏循环）。
   */
  private async waitNextConfirmationTick(
    childSessionId: string,
    intervalMs: number,
    waitForChange?: (childSessionId: string, timeoutMs: number) => Promise<unknown>
  ): Promise<void> {
    const sleepForInterval = (): Promise<void> =>
      new Promise<void>((resolve) => setTimeout(resolve, intervalMs))
    const sleep = sleepForInterval()
    if (!waitForChange) {
      await sleep
      return
    }
    const wake = (async (): Promise<void> => {
      try {
        await waitForChange(childSessionId, intervalMs)
      } catch {
        // 等待器自身失败 ⇒ 不提前唤醒（按固定节奏兜底；不破坏确认循环）。
        await sleepForInterval()
      }
    })()
    await Promise.race([sleep, wake])
  }

  private connect(childSessionId: string, generation: number): Promise<StartResult> {
    try {
      const unsubscribe = this.options.subscribe(childSessionId, (event) => {
        this.handleEvent(childSessionId, event, generation, unsubscribe)
      })
      this.unsubscribers.set(childSessionId, unsubscribe)
      this.transition(childSessionId, 'running')
      return Promise.resolve({ ok: true, childSessionId, runId: generation })
    } catch (error) {
      this.transition(childSessionId, 'failed', 'error')
      return Promise.resolve({ ok: false, error: error instanceof Error ? error.message : String(error) })
    }
  }

  private handleEvent(
    childSessionId: string,
    event: Event,
    generation: number,
    unsubscribe: () => void
  ): void {
    // 旧 generation 事件：已停止的流在途事件，丢弃并回收订阅
    if (this.generations.get(childSessionId) !== generation) {
      if (this.unsubscribers.get(childSessionId) === unsubscribe) {
        this.unsubscribers.delete(childSessionId)
        unsubscribe()
      }
      return
    }

    if (this.options.getSessionId(event) === childSessionId) {
      const part = this.options.mapEvent(event)
      if (part) this.emit(childSessionId, part)
    }
    if (this.options.isTurnComplete(event, childSessionId)) {
      // 核端回合终态：失败终态 → failed(error)，正常终态 → succeeded（仅当非人工中止路径）。
      // 方案C转换表：running → failed 的唯一证据是「核端失败」；step.failed / finish='error'
      // 不得被当作 succeeded（HTTP 200 不是证据，同理「终态」也不等于「成功终态」）。
      const current = this.getStatus(childSessionId)
      if (current.state !== 'stopping') {
        const classified = this.options.classifyTerminal?.(event, childSessionId) ?? null
        if (classified?.kind === 'wait') {
          // 保留位：旧分类兼容（裁决后 canonical interrupted 不再走 wait）。
          return
        }
        if (classified?.kind === 'interrupted') {
          // C1 裁决（人类 2026-12-17）：canonical interrupted(resumable=true/null) 非运行态，
          // 不保持 running / 不等待自动续跑；投影 unknown（不冒充 succeeded/failed/cancelled）。
          this.transition(childSessionId, 'unknown')
        } else if (classified?.kind === 'settle') {
          this.transition(childSessionId, classified.state, classified.reason, classified.cause)
        } else if (this.options.isTurnFailed?.(event, childSessionId)) {
          this.transition(childSessionId, 'failed', 'error')
        } else {
          this.transition(childSessionId, 'succeeded')
        }
      }
      this.emit(childSessionId, { type: 'stream-ended' })
      this.cleanup(childSessionId, unsubscribe)
    }
  }

  /** 终态清理（2026-08-25 方案C Task 4）：注销订阅 + 清空资源类 Map，无残留。
   *  保留 states 中的终态（供 getStatus 查询，渲染层据此显示 succeeded/failed）。 */
  private cleanup(childSessionId: string, unsubscribe: () => void): void {
    if (this.unsubscribers.get(childSessionId) === unsubscribe) {
      this.unsubscribers.delete(childSessionId)
      unsubscribe()
    }
    this.listeners.delete(childSessionId)
    this.lifecycleListeners.delete(childSessionId)
    // R15 W2-E3：generation 保留（runId 单调递增，见 settleFromEvidence 同款说明）。
  }

  private emit(childSessionId: string, chunk: ChildSessionStreamChunk['chunk']): void {
    const listeners = this.listeners.get(childSessionId)
    if (!listeners) return

    for (const listener of listeners) {
      try {
        listener({ childSessionId, chunk })
      } catch (error) {
        this.options.onListenerError?.(childSessionId, error)
      }
    }
  }
}
