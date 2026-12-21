// src/main/services/agents/services/channels/GlobalEventStream.ts
// 主进程单条常驻 SSE 订阅 + 内存 Map 分发（2026-08-25 方案C 传输层）。
//
// 背景：桥接 /api/event 此前按 session 过滤（服务端过滤），主会话 + 每个 child
// 各建一条独立 SSE 连接，连接数 O(N)。本模块把 session 过滤从桥接（服务端）移到
// 主进程（客户端）：维护唯一一条到桥接 /api/event 的 SSE 连接（不带 session 过滤），
// 收到原始事件后按 sessionID 分发到内存 Map 的订阅者集合，连接数 O(1)。
//
// 语义对齐 opencode 原生「单条全局事件流 + 客户端按 sessionID 路由」。

import { loggerService } from '@logger'

import { eurekaLocalFetch } from '../../../eurekaLocalFetch'

const logger = loggerService.withContext('GlobalEventStream')

export type GlobalStreamListener<E> = (event: E) => void

export type GlobalEventStreamOptions<E> = {
  /**
   * 桥接 base URL（/api/event 不带 session 过滤）。
   * F14d/SB8·F-1（D7/O-1b）：**惰性 getter**——每次建连（connect）重新解析，取当前桥**实际口**；
   * 禁止在构造/模块顶层把值烤死（桥口可能因桥崩重启 / 顺延而变化，须收敛新口）。
   */
  bridgeBaseUrl: () => string
  /** 解析单帧 SSE 为事件 dict；非 JSON / 无 data 行返回 undefined。 */
  decodeFrame: (frame: string) => E | undefined
  /** 取事件所属 sessionID；缺失（如 server.*）返回空串 → 广播给所有订阅者。 */
  getSessionId: (event: E) => string
  /**
   * D-B7-A（2026-09-24）：建连超时毫秒（测试注入用；生产缺省 CONNECT_TIMEOUT_MS）。
   * 挂起的建连 fetch 必须在超时内失败关闭，不得永久悬挂。
   */
  connectTimeoutMs?: number
  /**
   * D-B7-A（2026-09-24）：看护周期毫秒（测试注入用；生产缺省 WATCHDOG_INTERVAL_MS）。
   * 有订阅需求而未连接时周期性主动建连（冷启动死窗自愈 + 重连链断裂兜底）。
   */
  watchdogIntervalMs?: number
  /**
   * F17 R5 / M1（2026-10-06）：连接态**边沿**回调（仅状态变化时触发一次；非每帧）。
   * 断（consume 结束/建连失败）⇒ false；建连成功 ⇒ true。主进程据此把传输级即时
   * 信号透传渲染层（恢复协调器触发源；A1「传输级即时检测优先于哨兵超时」）。
   * 回调异常留痕不反噬（不得因监听方异常破坏连接自愈链）。
   */
  onConnectionChange?: (connected: boolean, atMs: number) => void
}

/** 断连重连延迟（毫秒）。重连后恢复分发；终态由桥接 dropping 直通 + 历史重拉兜底。 */
const RECONNECT_DELAY_MS = 1000

/**
 * D-B7-A（2026-09-24 变更档 20260924_模块0_GES断连自愈看护修复.md）：建连超时（毫秒）。
 * 标定：实测建连延迟 = app.2026-09-24.log.1 白天 19 轮 disconnected→connected 间隔
 * ≈1s（= RECONNECT_DELAY_MS 1000ms + 建连 <1s）；10_000 ≈ 实测建连上界 ×10 安全余量
 * （覆盖 TCP SYN 重试与桥/核冷启动窗口）。挂起的建连 fetch 必须在超时内失败关闭。
 */
const CONNECT_TIMEOUT_MS = 10_000

/**
 * D-B7-A：看护周期（毫秒）。标定：底噪 = RECONNECT_DELAY_MS(1s) + 建连(<1s) ≈ 2s，
 * 15_000 ≈ 7.5× 底噪；上界约束：远小于既有 ~5min07s 空闲断连循环（undici bodyTimeout
 * 300s，看护不与正常循环竞争）且远小于 D-B7-A 实证死窗 >1h。connected 时看护静默。
 * 治主根因（主进程冷重启后 tap-only 世界线无 invoke 则永不建连）+ 重连链断裂兜底。
 */
const WATCHDOG_INTERVAL_MS = 15_000

export class GlobalEventStream<E> {
  private readonly listeners = new Map<string, Set<GlobalStreamListener<E>>>()
  /**
   * S4.5 T14 Batch 2（R-07 全局 tap）：全局观察者——全部事件无论 sessionID
   * 先于频道分发送达（E6 面板聚合器的「订阅全部」入口）。tap 是观察者语义：
   * 不计入频道订阅者集合，dropped 计数口径不变。
   */
  private readonly tapListeners = new Set<GlobalStreamListener<E>>()
  /** F-J（2026-08-30 事件迟到取证）：分发时无订阅者的事件按 sessionID 计数落盘。 */
  private readonly droppedBySession = new Map<string, number>()
  private controller: AbortController | null = null
  private connectPromise: Promise<void> | null = null
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null
  /** D-B7-A：看护定时器（subscribe/tap 注册需求时惰性启动，进程生命周期常驻）。 */
  private watchdogTimer: ReturnType<typeof setInterval> | null = null
  /** T-02：建连就绪标记（首个成功响应后置 true；断流/失败置 false）。 */
  private connected = false
  /** T-02：等待建连就绪的调用方（invoke 下发 prompt 前必须 await）。 */
  private readonly readyWaiters = new Set<{ resolve: () => void; reject: (error: Error) => void }>()
  /**
   * R1（2026-12-15）：全局流断线续接锚点——桥下游帧顶层 additive `id`（=源 raw event_id）。
   * 仅由当前连接（controller 身份守卫）解帧成功后更新；重连经 Last-Event-ID 头回传。
   */
  private lastEventId: string | null = null
  constructor(private readonly options: GlobalEventStreamOptions<E>) {}

  /** 订阅某 sessionID 频道；返回取消订阅函数。首次订阅时惰性建立全局 SSE。 */
  subscribe(sessionId: string, listener: GlobalStreamListener<E>): () => void {
    let set = this.listeners.get(sessionId)
    if (!set) {
      set = new Set()
      this.listeners.set(sessionId, set)
    }
    set.add(listener)
    void this.ensureConnected()
    this.ensureWatchdog()
    return () => this.unsubscribe(sessionId, listener)
  }

  /**
   * 全局 tap（R-07）：订阅全部事件（不区分频道）；返回注销函数。
   *
   * 连接活性契约：tap 不主动建连（模块加载零网络副作用——测试基建纪律）；
   * 连接生命周期由频道订阅（invoke 驱动）建立，tap 计入断连重连维持条件
   * （scheduleReconnect 含 tapListeners——桥接重启后聚合器不断流）。
   */
  tap(listener: GlobalStreamListener<E>): () => void {
    this.tapListeners.add(listener)
    // D-B7-A：tap 注册订阅需求 → 启动看护（周期性，非同步建连——
    // 「tap 不主动建连」的模块加载零网络副作用纪律保持；主进程冷重启后
    // blackbox tap 即注册，看护保证无 UI invoke 世界线也在看护窗口内建连）
    this.ensureWatchdog()
    return () => this.tapListeners.delete(listener)
  }

  unsubscribe(sessionId: string, listener: GlobalStreamListener<E>): void {
    const set = this.listeners.get(sessionId)
    if (!set) return
    set.delete(listener)
    if (set.size === 0) this.listeners.delete(sessionId)
  }

  hasSubscribers(sessionId: string): boolean {
    return (this.listeners.get(sessionId)?.size ?? 0) > 0
  }

  /** 当前订阅者总数（含所有 sessionID 频道，测试/诊断用）。 */
  get subscriberCount(): number {
    let total = 0
    for (const set of this.listeners.values()) total += set.size
    return total
  }

  /**
   * f9-blackbox（2026-09-18，人类授权 add-only 触点⑨）：SSE 连接态只读访问器。
   * 真相依据 = T-02 建连就绪标记（首个成功响应置 true；断流/失败置 false，
   * 见 consume() finally 段）——#16 判据①「SSE 断开事件可作通道已死判据」的读取面。
   * 黑盒快照 eventTail.channelAlive 的唯一填充源；只读，零行为变更。
   */
  get isConnected(): boolean {
    return this.connected
  }

  /**
   * F17 R5 / M1（2026-10-06）：连接态置位 + 边沿回调（仅变化时触发；重复值 no-op）。
   * 观测语义与 `isConnected` 同源（T-02 建连就绪标记）——不新增第二真相。
   */
  private setConnected(value: boolean): void {
    if (this.connected === value) return
    this.connected = value
    try {
      this.options.onConnectionChange?.(value, Date.now())
    } catch (error) {
      logger.warn('global event stream connection listener failed (non-fatal)', {
        connected: value,
        error: error instanceof Error ? error.message : String(error)
      })
    }
  }

  /**
   * 等待全局 SSE 建连就绪（T-02，2026-08-27 时序故障注入测试族）。
   *
   * 缺陷锚：subscribe() 同步注册 listener 后 `void ensureConnected()` 异步建连，
   * 调用方（EurekaAgentService.invoke 下发 prompt）无法感知建连完成——建连窗口内
   * 核产生的事件全部丢失（SSE 不重放）。
   *
   * 语义：已建连 → 立即 resolve；建连中 → 挂起等待本次连接结果；
   * 首个成功响应（response.ok 且 body 可读）→ resolve；连接失败 → reject（携带原始错误）；
   * 超过 timeoutMs 未就绪 → reject（超时失败关闭）。连接失败后的既有重连机制不受影响。
   */
  waitUntilConnected(timeoutMs = 10_000): Promise<void> {
    if (this.controller && this.connected) return Promise.resolve()
    return new Promise<void>((resolve, reject) => {
      const timer = setTimeout(() => {
        this.readyWaiters.delete(waiter)
        reject(new Error(`Global event stream connect timeout after ${timeoutMs}ms`))
      }, timeoutMs)
      const waiter = {
        resolve: () => {
          clearTimeout(timer)
          resolve()
        },
        reject: (error: Error) => {
          clearTimeout(timer)
          reject(error)
        }
      }
      this.readyWaiters.add(waiter)
      void this.ensureConnected()
    })
  }

  /** 建连成功（error 缺省）/失败（error 携带）时结算全部等待方。 */
  private settleReadyWaiters(error?: Error): void {
    if (this.readyWaiters.size === 0) return
    const waiters = [...this.readyWaiters]
    this.readyWaiters.clear()
    for (const waiter of waiters) {
      if (error) waiter.reject(error)
      else waiter.resolve()
    }
  }

  private async ensureConnected(): Promise<void> {
    if (this.controller) return
    if (this.connectPromise) return this.connectPromise
    this.connectPromise = this.connect()
    try {
      await this.connectPromise
    } finally {
      this.connectPromise = null
    }
  }

  private async connect(): Promise<void> {
    const controller = new AbortController()
    this.controller = controller
    // D-B7-A：建连超时——手动 timeoutController + AbortSignal.any 组合（不用
    // AbortSignal.timeout：其计时不可解除，会在建连成功后切断 SSE body 长连接）。
    // 建连成功即 clearTimeout 解除超时；不污染 controller.signal（scheduleReconnect
    // 的「外部 abort 抑制重连」判据保持原语义）；超时 → fetch reject → 既有 catch →
    // controller 复位 + scheduleReconnect 1s 重连。
    const timeoutMs = this.options.connectTimeoutMs ?? CONNECT_TIMEOUT_MS
    const timeoutController = new AbortController()
    const timeoutTimer = setTimeout(
      () => timeoutController.abort(new Error(`Global event stream connect timed out after ${timeoutMs}ms`)),
      timeoutMs
    )
    const signal = AbortSignal.any([controller.signal, timeoutController.signal])
    try {
      // F14d/SB8·F-1（D7/O-1b）：每次建连经惰性 getter 重取桥实际口（禁止顶层固化）。
      // getter 抛 typed error（如 BRIDGE_SIDECAR_MISSING）→ 由本函数 catch 记日志 + 重连，不静默打旧口。
      const bridgeBaseUrl = this.options.bridgeBaseUrl()
      // R1（2026-12-15）：断线续接锚点——首连不带 header；收到过有效事件 id 后重连带 Last-Event-ID。
      // 桥对失效锚点返回 400 时自动回落 tail 并 200；非 2xx 仍走既有 catch + 1s 重连路径。
      const headers = this.lastEventId ? { 'Last-Event-ID': this.lastEventId } : undefined
      const response = await eurekaLocalFetch(`${bridgeBaseUrl}/api/event`, { signal, headers })
      clearTimeout(timeoutTimer)
      if (!response.ok || !response.body) {
        throw new Error(`Global event stream subscribe failed: HTTP ${response.status}`)
      }
      // T-02：首个成功响应 = 建连就绪（此后事件通路可用，等待方放行下发 prompt）
      // F17 R5 / M1：连接态边沿（false→true）经回调透传（恢复协调器触发源）
      this.setConnected(true)
      this.settleReadyWaiters()
      // F-J 取证：建连时刻与订阅面落盘（事件迟到归因的第一观测点）
      logger.info('global event stream connected', { subscriberCount: this.subscriberCount })
      // D-B7-A：consume 启动段（getReader 等，try/finally 覆盖之外）异常防护——
      // fire-and-forget 不得裸奔为 unhandled rejection；善后与 catch 分支同构
      //（失败关闭 + controller 复位 + 重连调度）。
      this.consume(response, controller).catch((error: unknown) => {
        const isCurrent = this.controller === controller
        if (isCurrent) {
          this.controller = null
          this.setConnected(false)
        }
        logger.warn('global event stream consume failed to start', {
          error: error instanceof Error ? error.message : String(error)
        })
        if (isCurrent) this.scheduleReconnect(controller.signal)
      })
    } catch (error) {
      clearTimeout(timeoutTimer)
      const isCurrent = this.controller === controller
      if (isCurrent) {
        this.setConnected(false)
        this.controller = null
      }
      logger.warn('global event stream connect failed', {
        error: error instanceof Error ? error.message : String(error)
      })
      // T-02：建连失败必须通知等待方（失败关闭），不得让其悬挂等超时
      this.settleReadyWaiters(error instanceof Error ? error : new Error(String(error)))
      if (isCurrent) this.scheduleReconnect(controller.signal)
    }
  }

  private async consume(response: Response, controller: AbortController): Promise<void> {
    const reader = response.body!.getReader()
    const decoder = new TextDecoder()
    let buffer = ''
    try {
      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })
        let sep = buffer.indexOf('\n\n')
        while (sep !== -1) {
          const frame = buffer.slice(0, sep)
          buffer = buffer.slice(sep + 2)
          const event = this.options.decodeFrame(frame)
          if (event) {
            if (this.controller === controller) this.recordEventId(event)
            this.dispatch(event)
          }
          sep = buffer.indexOf('\n\n')
        }
      }
    } finally {
      reader.releaseLock()
      try {
        await response.body!.cancel()
      } catch {
        // 连接已断开时 cancel 忽略
      }
      // 断流后置为非就绪：下次 waitUntilConnected 需等重连成功（T-02）
      // F17 R5 / M1：连接态边沿（true→false）经回调透传（断窗即时信号）
      // R1：仅当前连接可改写连接态/调度重连（旧连接迟到 finally 不得覆盖新连接状态）。
      const isCurrent = this.controller === controller
      if (isCurrent) {
        this.setConnected(false)
        this.controller = null
      }
      // F-J 取证：断流时刻落盘（断连窗口 = 事件丢失窗口）
      logger.warn('global event stream disconnected', { subscriberCount: this.subscriberCount })
      if (isCurrent) this.scheduleReconnect(controller.signal)
    }
  }

  /**
   * R1（2026-12-15）：记录最近有效事件 id。优先顶层 `id`（桥 additive 字段 = raw event_id），
   * 兼容 `event_id`；缺失/空串/非字符串忽略且不覆盖既有锚点。
   */
  private recordEventId(event: E): void {
    if (event === null || typeof event !== 'object') return
    const payload = event as unknown as Record<string, unknown>
    const id = payload.id
    if (typeof id === 'string' && id.trim().length > 0) {
      this.lastEventId = id
      return
    }
    const legacyId = payload.event_id
    if (typeof legacyId === 'string' && legacyId.trim().length > 0) {
      this.lastEventId = legacyId
    }
  }

  private scheduleReconnect(signal: AbortSignal): void {
    if (signal.aborted) return
    if (this.listeners.size === 0 && this.tapListeners.size === 0) return
    if (this.reconnectTimer) return
    this.reconnectTimer = setTimeout(() => {
      this.reconnectTimer = null
      if ((this.listeners.size > 0 || this.tapListeners.size > 0) && !this.controller) {
        void this.ensureConnected()
      }
    }, RECONNECT_DELAY_MS)
  }

  /**
   * D-B7-A（2026-09-24）：自愈看护（幂等启动，进程生命周期常驻）。
   * 每周期检查：有订阅需求（频道订阅或 tap）且未连接、且无进行中连接
   * （controller/connectPromise）、且无待发重连（reconnectTimer）时主动建连。
   * 治两类形态：①主根因——主进程冷重启后 tap-only 世界线无 invoke 驱动的
   * 频道订阅，GES 永不建连（本案 >1h 死窗）；②重连链断裂兜底（任何形态的
   * 调度丢失）。connected 时静默（零副作用）；unref 可用时不阻进程退出。
   */
  private ensureWatchdog(): void {
    if (this.watchdogTimer) return
    const intervalMs = this.options.watchdogIntervalMs ?? WATCHDOG_INTERVAL_MS
    this.watchdogTimer = setInterval(() => {
      const hasDemand = this.listeners.size > 0 || this.tapListeners.size > 0
      // 需求清空 → 看护自灭（空转即停；需求回潮时 subscribe/tap 重新启动——
      // 测试 resetModules 遗弃实例的孤儿 timer 不再越权发起建连）
      if (!hasDemand) {
        this.stopWatchdog()
        return
      }
      if (this.connected || this.controller || this.connectPromise || this.reconnectTimer) return
      void this.ensureConnected()
    }, intervalMs)
    if (typeof this.watchdogTimer.unref === 'function') this.watchdogTimer.unref()
  }

  /** D-B7-A：停看护（需求清空自灭路径）。 */
  private stopWatchdog(): void {
    if (!this.watchdogTimer) return
    clearInterval(this.watchdogTimer)
    this.watchdogTimer = null
  }

  private dispatch(event: E): void {
    // tap 先行（观察者——R-07：聚合器等全局消费者先于频道语义收帧）
    for (const listener of [...this.tapListeners]) listener(event)
    const sessionId = this.options.getSessionId(event)
    if (sessionId) {
      const set = this.listeners.get(sessionId)
      if (!set) {
        // F-J 取证：事件到达但无订阅者 = 该 session 频道事件丢失点。
        // 首帧 + 每 200 帧落盘（与 SessionStreamBus 丢帧计数同口径，可跨层对账：
        // 核→主进程通路到达时刻 vs 主进程→渲染层通路到达时刻）。
        const dropped = (this.droppedBySession.get(sessionId) ?? 0) + 1
        this.droppedBySession.set(sessionId, dropped)
        if (dropped === 1 || dropped % 200 === 0) {
          logger.debug('global event dropped: no listener for session', { sessionId, dropped })
        }
        return
      }
      for (const listener of [...set]) listener(event)
    } else {
      // sessionID 缺失事件（如 server.*）：广播给所有订阅者
      for (const set of this.listeners.values()) {
        for (const listener of [...set]) listener(event)
      }
    }
  }
}
