/**
 * watchdog.ts——宿主看门狗（cherry 主进程侧，G-2）。
 *
 * 语义（增强B B3.1 看门狗行 + schema HeartbeatPayload 描述）：
 * - 心跳周期 2s（子→主 heartbeat）；连续 6s（=3×心跳周期）无心跳判子进程挂死；
 * - 判挂锁存：一次判挂只报一次 onHang，直到 noteHeartbeat 恢复（onRecovered）；
 * - start 即以当前时刻为对账基线——「从未发过心跳」的子进程同样在 6s 后判挂
 *   （覆盖挂起在启动窗口的形态，不只覆盖中途停滞）。
 *
 * 窗口标定（popper-sword 标定纪律）：
 * - CHECK_INTERVAL = HEARTBEAT_INTERVAL_MS = 2000ms——与心跳同周期采样，判挂延迟
 *   上界 = 阈值 6000 + 检查粒度 2000 = 8000ms（探针判挂窗 [6s, 8s] 的依据）；
 * - 阈值/周期常量零本地复制：全部 import 自 '@watcher-host'（模块9 clocks.ts 投影，
 *   AGENTS.md §3.3 单真相源纪律）。
 *
 * 零 electron 依赖（可控时钟测试友好：now 可注入 + vitest fake timers）。
 */
import { HEARTBEAT_INTERVAL_MS, WATCHDOG_HANG_THRESHOLD_MS } from '@watcher-host'

export interface WatchdogListener {
  /** 判挂（silenceMs = 距上一心跳的实际静默时长）。 */
  onHang(silenceMs: number): void
  /** 挂起后心跳恢复。 */
  onRecovered?(): void
}

export class HostWatchdog {
  private lastHeartbeatAt: number | null = null
  private hung = false
  private timer: ReturnType<typeof setInterval> | null = null

  constructor(
    private readonly listener: WatchdogListener,
    private readonly now: () => number = () => Date.now()
  ) {}

  /** 以对账基线启动周期检查（基线=此刻：启动即静默的形态同判挂口径覆盖）。 */
  start(): void {
    this.stop()
    this.lastHeartbeatAt = this.now()
    this.hung = false
    this.timer = setInterval(() => this.check(), HEARTBEAT_INTERVAL_MS)
  }

  stop(): void {
    if (this.timer !== null) clearInterval(this.timer)
    this.timer = null
    this.lastHeartbeatAt = null
    this.hung = false
  }

  /** 心跳到达登记（子→主 heartbeat 的唯一登记口）。 */
  noteHeartbeat(atMs: number = this.now()): void {
    this.lastHeartbeatAt = atMs
    if (this.hung) {
      this.hung = false
      this.listener.onRecovered?.()
    }
  }

  get isHung(): boolean {
    return this.hung
  }

  get lastHeartbeatAtMs(): number | null {
    return this.lastHeartbeatAt
  }

  private check(): void {
    if (this.lastHeartbeatAt === null || this.hung) return
    const silenceMs = this.now() - this.lastHeartbeatAt
    if (silenceMs > WATCHDOG_HANG_THRESHOLD_MS) {
      this.hung = true
      this.listener.onHang(silenceMs)
    }
  }
}
