/**
 * F17 R4 / K-d（2026-10-06）：回合超时收敛哨兵——渲染层最后一道「断了必收敛」防线。
 *
 * 背景（R2/R3 实证 + U-1 归因）：
 *  - 通道断连型悬挂（X1/X2 注入：桥死后核已收口，终态帧随死窗丢失，重连不重放）
 *    ⇒ 渲染侧 processing 永久悬挂（实测 256.7/256.9s 至测试窗超时）；A5-r4 自然
 *    形态 176.2s（prompt 未被核受理的死窗）。
 *  - 哲学（E2 对标 opencode 第三层语义）：不保证不断，保证断了必收敛——渲染层
 *    永不无条件相信中间态，核侧真相 + 本地超时双保险（失败关闭，不谎报 success）。
 *
 * 四条判据（阈值标定 = R3 设计稿 `test_reports/f17_r3/f17_r3_design.md` §一.2，
 * 检出器区分力实测：悬挂 3/3 + 注入 2/2 + 正常轮 0/101 误报）：
 *  - D_ack：回合开始（fire）后 T_ACK=90s 零**执行证据** ⇒ 收敛。
 *           「执行证据」= 除 `raw init`（建会话即发、先于 prompt）以外的任何 chunk——
 *           init 到达不代表回合被受理执行（A5-r4 形态即 prompt 丢失但 init 在场）。
 *           标定：实测 fire→核受理 max=59.6s（A5-r3）× 1.5 ≈ 90s。
 *  - D_div：已见执行证据 ∧ 桥 `/api/session/status` 证核 idle（该会话不在 busy 全集）
 *           ∧ 无 message 事件持续 ≥ T_DIV=15s ⇒ 收敛（核已收口而渲染未收敛）。
 *           标定：正常轮收敛 lag p90=1.086s（R2，n=77）× ~14 ≈ 15s。
 *  - D_self：已见执行证据 ∧ 桥探针「不可达→可达」重连证据在场后 T_SELF=15s
 *           零 message 事件 ∧ 仍 processing ∧ **核 idle（不在 busy 全集）** ⇒ 收敛
 *           （终态事件丢失型）。标定同 D_div（重连后事件回补应在秒级；实测反例
 *           176.2s/256.9s）。F21 R14 案5（2026-10-11）：核 idle 前置为修复项——
 *           原判据不查 busy，合法长静默（等待委派子代理）遇探针瞬断即误报「中断」；
 *           且 latch 加固为「瞬断持续 ≥1 拍」（连续 ≥2 拍不可达）确认级。
 *  - D_end：响应流已结束（>T_END_GRACE=3s）而消息仍 processing ⇒ 收敛（静默关流
 *           缺口；标定 = 3 × 正常收敛 lag p90 1.086s 上取整）。
 *
 * 计时纪律（R3 细勘 V-2）：一律**时间戳差**判定，不依赖 tick 计数——kill 期主线程
 * 停顿 ~32s 后恢复仍能正确判定（tick 迟到只是把判定推迟到恢复后第一次 tick）。
 *
 * 轮询成本上界（F702 D8，2026-11-26 定向化）：活跃回合期间每 5s 一次
 * **单会话定向** GET `/api/session/{sid}/state`（本地回环，V2 SessionStateView，
 * N 无关恒 ≈395B / 1 query）；旧全表 GET `/api/session/status`（N=103 ⇒ 103 query /
 * 4842B）仅在缺 kernelSessionId 或显式注入回退时使用（成本经 probeStats 记录）。
 * 回合终态（finish/error/complete/abort 帧或消息状态离开活动集）即停表；哨兵自身设
 * T_MAX=30min 生存期上限（对齐主进程 T-01 看门狗 busy 上限 20×90s），到期自弃（防哨兵泄漏）。
 *
 * 变更档：.trae/documents/20261006_模块0_F17R4超时收敛与帧预算哨兵.md。
 * 依据：F17 note §五-1（人类 2026-10-05 批准全案）；R3 设计稿 §一；U-1 校准
 * （通道 = HTTP SSE；探针挂点）。
 */
import { loggerService } from '@logger'
import { isTurnSentinelEnabled } from '@renderer/utils/featureFlags'

const logger = loggerService.withContext('TurnSentinel')

export type TurnConvergenceReason = 'D_ack' | 'D_div' | 'D_self' | 'D_end'

/** 桥探针结果：reachable=false = 无证据（不可达/非 2xx/形状非法）——不得当「idle」用。 */
export interface KernelBusyProbeResult {
  reachable: boolean
  busyIds: string[]
}

/**
 * F702 D8（2026-11-26）：定向单会话 busy 探针结果。
 * 语义：`reachable=false` = 无判据（不可达/非 2xx/形状漂移/内核 unavailable）——不得当「idle」用；
 * `reachable=true ∧ busy=false` = 会话确认 idle / terminal / 404 缺席（三者对 D_div/D_self 等价为「核已收口」）。
 */
export interface KernelSessionBusyProbeResult {
  reachable: boolean
  busy: boolean
  /** 响应体字节数（定向探针请求 / 字节计数证据；不可得时省略）。 */
  bytes?: number
}

export interface TurnSentinelOptions {
  /** 消息是否仍在活动集（processing/pending/searching）——离开即收兵（正常终态已到）。 */
  isMessageActive: () => boolean
  /** 当前回合的核会话 id（ses_*）解析（未解析到 ⇒ D_div 不启用，D_ack/D_self 不受影响）。 */
  kernelSessionId?: () => string | undefined
  /** 桥 base URL 解析（null/空 = 未回填/不可解析 ⇒ 不轮询，失败关闭）。 */
  bridgeBaseUrl: () => string | null | undefined
  /** 收敛动作（失败关闭：终态化 + 呈现 + 重试入口由调用方承载；此回调经幂等保护后恰调一次）。 */
  onConverge: (reason: TurnConvergenceReason) => void
  /** 注入点（测试/离线复算用；缺省 = 真实 Date.now / fetch 桥探针）。 */
  now?: () => number
  /**
   * 全表 busy 探针（`GET /api/session/status`）。F702 D8 起**非默认**：仅在显式注入
   * （测试 / 回退）或缺失 kernelSessionId 时使用；保留以兼容 kernelTruth 复用与回退。
   */
  probeKernel?: (bridgeBaseUrl: string) => Promise<KernelBusyProbeResult>
  /**
   * F702 D8 定向单会话 busy 探针（`GET /api/session/{sid}/state`）。缺省 = 真实
   * `probeKernelSessionBusyFromBridge`；提供则优先于全表 `probeKernel`。
   */
  probeSessionBusy?: (bridgeBaseUrl: string, kernelSessionId: string) => Promise<KernelSessionBusyProbeResult>
  setIntervalFn?: (fn: () => void, ms: number) => ReturnType<typeof setInterval>
  clearIntervalFn?: (handle: ReturnType<typeof setInterval>) => void
}

/** 阈值（公开供测试/变更档复算；标定算式见文件头注释）。 */
export const TURN_SENTINEL_CONSTANTS = {
  T_ACK_MS: 90_000,
  T_DIV_MS: 15_000,
  T_SELF_MS: 15_000,
  T_END_GRACE_MS: 3_000,
  POLL_INTERVAL_MS: 5_000,
  PROBE_TIMEOUT_MS: 5_000,
  T_MAX_MS: 30 * 60_000
} as const

/** 测试专用运行期配置（不改变默认常量；nil = 恢复默认）。 */
export interface TurnSentinelTestConfig {
  ackTimeoutMs?: number
  divTimeoutMs?: number
  selfTimeoutMs?: number
  endGraceMs?: number
  pollIntervalMs?: number
  maxLifetimeMs?: number
}
let testConfig: TurnSentinelTestConfig | null = null

export const __setTurnSentinelTestConfigForTest = (cfg: TurnSentinelTestConfig | null): void => {
  testConfig = cfg
}

/** 活动哨兵注册表（测试隔离用；生产语义 = 便于统一释放防泄漏）。 */
const activeSentinels = new Set<TurnConvergenceSentinel>()

export const __disposeAllTurnSentinelsForTest = (): void => {
  for (const s of activeSentinels) s.dispose()
  activeSentinels.clear()
}

/**
 * 桥探针：GET `/api/session/status`（u0_http_bridge `_handle_session_status`，
 * 既有端点；响应 {data: string[]} = 核 busy 会话 id 全集）。渲染层直连先例 =
 * `useU6AwaitingRecovery`（`AbortSignal.timeout` + 双形态信封 + 失败关闭）。
 */
export const probeKernelBusyFromBridge = async (
  bridgeBaseUrl: string,
  fetchFn: typeof fetch = fetch
): Promise<KernelBusyProbeResult> => {
  try {
    const res = await fetchFn(`${bridgeBaseUrl}/api/session/status`, {
      signal: AbortSignal.timeout(TURN_SENTINEL_CONSTANTS.PROBE_TIMEOUT_MS)
    })
    if (!res.ok) return { reachable: false, busyIds: [] }
    const body = (await res.json().catch(() => null)) as { data?: unknown } | null
    const ids = body?.data
    if (!Array.isArray(ids) || ids.some((id) => typeof id !== 'string')) {
      return { reachable: false, busyIds: [] }
    }
    return { reachable: true, busyIds: ids as string[] }
  } catch {
    // 失败关闭：不可达/超时 = 无证据（不伪造 idle，也不伪造 busy）
    return { reachable: false, busyIds: [] }
  }
}

/** UTF-8 字节数（无 TextEncoder 时退化为字符数——state 字段为 ASCII，量级判据不受影响）。 */
const utf8ByteLength = (text: string): number => {
  const Enc = (globalThis as { TextEncoder?: new () => { encode: (s: string) => Uint8Array } }).TextEncoder
  if (Enc) return new Enc().encode(text).length
  return text.length
}

/**
 * F702 D8（2026-11-26）：**定向单会话 busy 探针**——`GET {bridge}/api/session/{sid}/state`
 * （u0_http_bridge `_handle_native_session_state` → V2 SessionStateView `{data: view}`）。
 *
 * 背景：旧全表 `GET /api/session/status` 在活跃回合每 5s 轮询，N=103 时 = 103 query / 4842B；
 * 定向端点 = 1 query / ≈395B / p50≈0.9ms（C1 实测）。哨兵只需「本回合该会话是否 busy」，
 * 无需全集 ⇒ 定向化（face-D D8 判据：单会话或订阅、≤374B 量级、无假终态）。
 *
 * 判定（逐条对表；与全表 `kernelSessionId ∈ busyIds` 语义等价，**同向安全**）：
 *  - `state == "running"` ⇒ busy（compat busy 归一为 running；active executor 在）。
 *  - `state == "stopping"` ⇒ busy（wind-down 中仍有 executor；从宽，防假终态）。
 *  - `active === true` ⇒ busy（加固，等价核「仍在处理」）。
 *  - `state == "idle"` / `"terminal"` ⇒ 非 busy（核已收口 ⇒ 允许 D_div/D_self）。
 *  - HTTP 404 ⇒ 非 busy（会话不在核运行态 = 核重启后旧会话消失识别信号，等价全表「不在状态表」）。
 *  - `state == "unavailable"` / 非 2xx / 非 object / `state` 缺失或未知 / 网络异常
 *    ⇒ `reachable=false`（无判据，fail-closed，**不得当 idle** ⇒ 不制造假终态）。
 *
 * 不改 `probeKernelBusyFromBridge`（kernelTruth 复用，签名/语义保持）。
 */
export const probeKernelSessionBusyFromBridge = async (
  bridgeBaseUrl: string,
  kernelSessionId: string,
  fetchFn: typeof fetch = fetch
): Promise<KernelSessionBusyProbeResult> => {
  const failClosed: KernelSessionBusyProbeResult = { reachable: false, busy: false }
  try {
    const res = await fetchFn(`${bridgeBaseUrl}/api/session/${encodeURIComponent(kernelSessionId)}/state`, {
      signal: AbortSignal.timeout(TURN_SENTINEL_CONSTANTS.PROBE_TIMEOUT_MS)
    })
    // 404：核运行态无该会话（核重启后旧会话静默消失）——等价全表「不在状态表」= 非 busy。
    if (res.status === 404) return { reachable: true, busy: false }
    if (!res.ok) return failClosed
    let text: string | null = null
    if (typeof (res as { text?: unknown }).text === 'function') {
      text = await (res as { text: () => Promise<string> }).text()
    }
    let body: unknown = null
    if (text !== null) {
      if (!text) return failClosed
      try {
        body = JSON.parse(text)
      } catch {
        return failClosed
      }
    } else {
      body = await res.json().catch(() => null)
    }
    const bytes = text !== null ? utf8ByteLength(text) : body == null ? undefined : utf8ByteLength(JSON.stringify(body))
    const envelope =
      body && typeof body === 'object' && 'data' in (body as Record<string, unknown>) ? (body as { data: unknown }).data : body
    if (!envelope || typeof envelope !== 'object') return failClosed // 形状漂移 = 无判据（不冒充 idle）
    const view = envelope as Record<string, unknown>
    const state = view.state
    if (typeof state !== 'string') return failClosed // 缺 state / 形状漂移 = 无判据
    switch (state) {
      case 'running':
      case 'stopping':
        return { reachable: true, busy: true, bytes }
      case 'idle':
      case 'terminal':
        // 加固：active=true 视作 busy（防「标 idle 但 executor 仍在」的漂移被当已收口）
        return view.active === true ? { reachable: true, busy: true, bytes } : { reachable: true, busy: false, bytes }
      case 'unavailable':
      default:
        // unavailable = 内核当前不可判定 busy/idle；未知 state = 契约漂移 ⇒ 一律无判据（fail-closed）。
        return failClosed
    }
  } catch {
    // 失败关闭：不可达/超时 = 无证据（不伪造 idle，也不伪造 busy）
    return failClosed
  }
}

/** 收敛原因 → 人类可读文案（错误块 message 直显；可重试由既有重发/重新生成入口承载）。 */
export const TURN_CONVERGED_TEXT: Record<TurnConvergenceReason, string> = {
  D_ack: '回合受理超时：等待内核受理超过 90s 无任何执行响应（可能因通道中断），已按中断结算。可重试。',
  D_div: '回合中断：内核已收口但渲染侧未收到终态（持续 15s 以上），已按中断结算。可重试。',
  D_self: '回合中断：通道重连后 15s 未收到任何事件，已按中断结算。可重试。',
  D_end: '回合中断：响应流已结束但未收到终态，已按中断结算。可重试。'
}

export const buildTurnConvergedError = (reason: TurnConvergenceReason): Error => {
  const error = new Error(TURN_CONVERGED_TEXT[reason])
  error.name = 'TurnConvergenceError'
  return error
}

/**
 * 回合计时状态机（纯逻辑 + 注入计时/探针；不自行建表——`tick()` 由驱动端按节拍调用）。
 * 全部判定 = 时间戳差（kill 期 ~32s 停顿后恢复仍正确）。
 */
export class TurnConvergenceSentinel {
  private readonly opts: Required<Pick<TurnSentinelOptions, 'isMessageActive' | 'bridgeBaseUrl' | 'onConverge'>> &
    TurnSentinelOptions
  private readonly now: () => number
  private readonly pollIntervalMs: number
  private readonly ackTimeoutMs: number
  private readonly divTimeoutMs: number
  private readonly selfTimeoutMs: number
  private readonly endGraceMs: number
  private readonly maxLifetimeMs: number

  private readonly startedAt: number
  private lastEventAt: number
  /** 已见「执行证据」（非 init chunk）——D_ack 的否定条件 / D_div·D_self 的前置。 */
  private hadExecutionEvidence = false
  private streamFinishedAt: number | null = null
  /** 桥探针「不可达」起点（首次失败时刻）；可达恢复 ⇒ 重连证据（D_self）。 */
  private bridgeDownSince: number | null = null
  /**
   * F21 R14 案5（2026-10-11）latch 加固：连续不可达拍数——「瞬断持续 ≥1 拍」的确认级
   * = 连续 ≥2 拍不可达（首拍与确认拍间隔 ≥1×pollInterval）。单拍 blip 不得置 reconnectAt。
   */
  private bridgeDownProbeCount = 0
  private reconnectAt: number | null = null
  private convergedReason: TurnConvergenceReason | null = null
  private disposed = false
  private timer: ReturnType<typeof setInterval> | null = null
  private tickInFlight = false
  /** F702 D8 观测：定向 / 全表探针发起次数 + 最近一次定向响应字节数（请求/字节计数证据）。 */
  private directedProbeCount = 0
  private fullTableProbeCount = 0
  private lastProbeBytes: number | null = null

  constructor(options: TurnSentinelOptions) {
    this.opts = options
    this.now = options.now ?? Date.now
    this.pollIntervalMs = testConfig?.pollIntervalMs ?? TURN_SENTINEL_CONSTANTS.POLL_INTERVAL_MS
    this.ackTimeoutMs = testConfig?.ackTimeoutMs ?? TURN_SENTINEL_CONSTANTS.T_ACK_MS
    this.divTimeoutMs = testConfig?.divTimeoutMs ?? TURN_SENTINEL_CONSTANTS.T_DIV_MS
    this.selfTimeoutMs = testConfig?.selfTimeoutMs ?? TURN_SENTINEL_CONSTANTS.T_SELF_MS
    this.endGraceMs = testConfig?.endGraceMs ?? TURN_SENTINEL_CONSTANTS.T_END_GRACE_MS
    this.maxLifetimeMs = testConfig?.maxLifetimeMs ?? TURN_SENTINEL_CONSTANTS.T_MAX_MS
    this.startedAt = this.now()
    this.lastEventAt = this.startedAt
    activeSentinels.add(this)
  }

  get converged(): TurnConvergenceReason | null {
    return this.convergedReason
  }

  get isDisposed(): boolean {
    return this.disposed
  }

  /**
   * F17 R5 / B4（2026-10-06）：执行证据可见性（M6 卡 A1 输入）——是否已收到除 raw init
   * 以外的任何 chunk（「本轮是否已收到执行证据」）。只读，不改变哨兵语义。
   */
  get hasExecutionEvidence(): boolean {
    return this.hadExecutionEvidence
  }

  /**
   * F702 D8：探针观测（请求 / 字节计数证据）。`directed` 应为常态（每拍 1 次单会话 `/state`），
   * `fullTable` 仅在缺 kernelSessionId / 显式注入回退时增长。只读，不改变哨兵语义。
   */
  get probeStats(): { directed: number; fullTable: number; lastBytes: number | null } {
    return { directed: this.directedProbeCount, fullTable: this.fullTableProbeCount, lastBytes: this.lastProbeBytes }
  }

  /** chunk 观测：执行证据更新活动时间；init 结构帧不触计时（先于 prompt 发出）。 */
  noteChunk(chunk: any, at?: number): void {
    if (this.disposed || this.convergedReason || !chunk) return
    if (chunk.type === 'raw' && chunk.rawValue?.type === 'init') return
    this.hadExecutionEvidence = true
    this.lastEventAt = at ?? this.now()
  }

  /** 响应流结束（processStream 收口 / 通道 controller complete·error）——D_end 计时起点。 */
  noteStreamFinished(at?: number): void {
    if (this.disposed || this.convergedReason) return
    if (this.streamFinishedAt === null) this.streamFinishedAt = at ?? this.now()
  }

  /** 终态帧到达（finish/error/abort）→ 清零计时（收兵）。 */
  noteTerminalFrame(): void {
    this.dispose()
  }

  /** 启动节拍（幂等；dispose/已收敛后为 no-op）。 */
  start(): void {
    if (this.disposed || this.convergedReason || this.timer !== null) return
    const setIntervalFn = this.opts.setIntervalFn ?? setInterval
    this.timer = setIntervalFn(() => {
      void this.tick().catch((error) => {
        // 哨兵自身异常不得成为新卡顿源/未仰拒绝源：warn 留痕，下一拍继续
        logger.warn('turn sentinel tick failed (non-fatal)', { error: String(error) })
      })
    }, this.pollIntervalMs)
  }

  dispose(): void {
    this.disposed = true
    if (this.timer !== null) {
      const clearIntervalFn = this.opts.clearIntervalFn ?? clearInterval
      clearIntervalFn(this.timer)
      this.timer = null
    }
    activeSentinels.delete(this)
  }

  /** 单次判定（异步 = 桥探针）。返回本次收敛原因（否则 null）。 */
  async tick(): Promise<TurnConvergenceReason | null> {
    if (this.disposed || this.convergedReason) return this.convergedReason
    if (this.tickInFlight) return null
    this.tickInFlight = true
    try {
      const now = this.now()
      // 0) 消息已离开活动集（正常终态到达）或超出生存上限 ⇒ 收兵
      if (!this.opts.isMessageActive()) {
        this.dispose()
        return null
      }
      if (now - this.startedAt >= this.maxLifetimeMs) {
        this.dispose()
        return null
      }
      // 1) D_end：流已结束但消息仍未收口（静默关流缺口）
      if (this.streamFinishedAt !== null && now - this.streamFinishedAt >= this.endGraceMs) {
        return this.fire('D_end')
      }
      // 2) D_ack：零执行证据 + 超过受理上限
      if (!this.hadExecutionEvidence && now - this.startedAt >= this.ackTimeoutMs) {
        return this.fire('D_ack')
      }
      // 3) 桥探针（D_div 核 idle 证据 + D_self 重连证据）
      const base = this.opts.bridgeBaseUrl()
      if (base) {
        const kernelSessionId = this.opts.kernelSessionId?.()
        // F702 D8：定向单会话 busy 优先（1 query / ≈395B）；缺 kernelSessionId 或显式注入
        // 全表 hook 时回退既有全表路径（回退成本经 probeStats 记录）。
        const { reachable, busy } = await this.resolveBusyEvidence(base, kernelSessionId)
        if (this.disposed || this.convergedReason) return this.convergedReason
        if (!reachable) {
          if (this.bridgeDownSince === null) this.bridgeDownSince = now
          this.bridgeDownProbeCount += 1
        } else if (this.bridgeDownSince !== null) {
          // 不可达 → 可达 = 重连证据（D_self 的「重连在场」）。
          // F21 R14 案5（2026-10-11）latch 加固：仅当断线被「持续 ≥1 拍」观测确认
          // （连续 ≥2 拍不可达——瞬断时长 ≥ 1×pollInterval 的确认级）才置 reconnectAt；
          // 单拍瞬断（探针自身超时/风暴噪声）不 latch ⇒ 不产生「通道重连」事实。
          if (this.bridgeDownProbeCount >= 2) {
            this.reconnectAt = now
          }
          this.bridgeDownSince = null
          this.bridgeDownProbeCount = 0
        }
        // 4) D_self：重连后 T_SELF 秒零 message 事件 ∧ 仍 processing
        //    前置 hadExecutionEvidence：防抢 D_ack 标定（受理前的慢启动归 D_ack 的 90s 窗管）
        //    F21 R14 案5（2026-10-11）：追加核 idle 前置（同 D_div 口径 `reachable ∧ 该会话非 busy`）
        //    ——核 busy（回合真实进行中，如等待委派子代理的合法长静默）⇒ 不结算，交正常终态帧 /
        //    主进程 T-01 看门狗 / 协调器接管。
        if (
          this.hadExecutionEvidence &&
          this.reconnectAt !== null &&
          now - this.reconnectAt >= this.selfTimeoutMs &&
          this.lastEventAt <= this.reconnectAt &&
          reachable &&
          kernelSessionId &&
          !busy
        ) {
          return this.fire('D_self')
        }
        // 5) D_div：已见执行证据 ∧ 探针可达 ∧ 核 idle（非 busy）∧ 静默 ≥ T_DIV
        if (
          this.hadExecutionEvidence &&
          reachable &&
          kernelSessionId &&
          !busy &&
          now - this.lastEventAt >= this.divTimeoutMs
        ) {
          return this.fire('D_div')
        }
      }
      return null
    } finally {
      this.tickInFlight = false
    }
  }

  /**
   * F702 D8：解析本拍 busy 证据（定向优先，全表回退）。
   *  - `probeSessionBusy` 显式注入（测试 / 自定义）⇒ 定向。
   *  - 否则若 `kernelSessionId` 可解析 ⇒ 默认定向 `probeKernelSessionBusyFromBridge`。
   *  - 否则（缺 kernelSessionId）或 `probeKernel` 显式注入 ⇒ 全表 `probeKernel`/`probeKernelBusyFromBridge`
   *    （D_div/D_self 依赖 kernelSessionId，缺它时 busy 无意义，仅取 reachable 供重连证据）。
   */
  private async resolveBusyEvidence(
    base: string,
    kernelSessionId: string | undefined
  ): Promise<{ reachable: boolean; busy: boolean }> {
    if (this.opts.probeSessionBusy) {
      this.directedProbeCount += 1
      const r = await this.opts.probeSessionBusy(base, kernelSessionId ?? '')
      if (typeof r.bytes === 'number') this.lastProbeBytes = r.bytes
      return { reachable: r.reachable, busy: r.busy }
    }
    if (this.opts.probeKernel) {
      // 显式全表 hook（测试 / legacy 注入）——保留既有 `busyIds.includes` 语义。
      this.fullTableProbeCount += 1
      const p = await this.opts.probeKernel(base)
      return { reachable: p.reachable, busy: !!kernelSessionId && p.busyIds.includes(kernelSessionId) }
    }
    if (kernelSessionId) {
      this.directedProbeCount += 1
      const r = await probeKernelSessionBusyFromBridge(base, kernelSessionId)
      if (typeof r.bytes === 'number') this.lastProbeBytes = r.bytes
      return { reachable: r.reachable, busy: r.busy }
    }
    // 缺 kernelSessionId：回退全表（仅取 reachable；D_div/D_self 因缺 sid 本就不触发）。
    this.fullTableProbeCount += 1
    const p = await probeKernelBusyFromBridge(base)
    return { reachable: p.reachable, busy: false }
  }

  private fire(reason: TurnConvergenceReason): TurnConvergenceReason | null {
    if (this.convergedReason) return this.convergedReason
    // 收敛前复核活动集（异步探针期间状态可能已正常收口 ⇒ 不得覆盖正常终态）
    if (!this.opts.isMessageActive()) {
      this.dispose()
      return null
    }
    this.convergedReason = reason
    this.dispose()
    try {
      this.opts.onConverge(reason)
    } catch (error) {
      // 收敛动作异常：状态已结算（convergedReason 置位），异常只留痕不反噬
      logger.warn('turn sentinel onConverge failed (non-fatal)', { reason, error: String(error) })
    }
    return reason
  }
}

/** 哨兵控制器（接线面；路径 1/路径 2 共用）。 */
export interface TurnSentinelController {
  noteChunk: (chunk: any) => void
  noteStreamFinished: () => void
  noteTerminalFrame: () => void
  dispose: () => void
  /** F17 R5 / B4：本轮是否已收到执行证据（除 raw init）——M6 卡 A1 输入。 */
  readonly hasExecutionEvidence: boolean
}

/**
 * 创建并启动回合哨兵（flag 关闭 ⇒ 返回 null，零副作用——本地 `featureFlag.turnSentinel='off'`
 * 为运行时消融开关）。节拍 = POLL_INTERVAL_MS 定时 tick。
 */
export const startTurnSentinel = (options: TurnSentinelOptions): TurnSentinelController | null => {
  if (!isTurnSentinelEnabled()) return null
  const sentinel = new TurnConvergenceSentinel(options)
  sentinel.start()
  return sentinel
}

/**
 * 流旁路观测（fetchAndProcessAgentResponseImpl 路径）：透传 + 计数 + 终态收兵。
 * 与 `withUpcIdentityObservation` 同构（pull-based 逐 chunk），可叠加包裹。
 *
 * F17 R5 / P1（2026-10-07 收尾修复）：新增可选 `onTerminal`——终态帧（finish/error/abort）
 * 透传前回调（协调器「终态先行·内容补平」触发源；不改变哨兵既有语义，缺省零副作用）。
 */
export const withSentinelObservation = <T extends { type?: string }>(
  source: ReadableStream<T>,
  sentinel: TurnSentinelController | null,
  onTerminal?: (kind: string) => void
): ReadableStream<T> => {
  if (!sentinel) return source
  const reader = source.getReader()
  return new ReadableStream<T>({
    async pull(controller) {
      try {
        while (true) {
          const { value, done } = await reader.read()
          if (done) {
            controller.close()
            return
          }
          sentinel.noteChunk(value)
          if (value?.type === 'finish' || value?.type === 'error' || value?.type === 'abort') {
            sentinel.noteTerminalFrame()
            if (onTerminal) {
              try {
                onTerminal(String(value.type))
              } catch {
                // 终态回调异常不得反噬流
              }
            }
          }
          controller.enqueue(value)
          return
        }
      } catch (error) {
        controller.error(error)
      }
    },
    cancel(reason) {
      return reader.cancel(reason).catch(() => {})
    }
  })
}
