/**
 * frameReconciler.ts——帧 seq 对账 / gap 检测 / resync 触发（cherry 主进程侧，G-5；D5）。
 *
 * 设计真相源：定稿 v3 §一 `frameReconciler.ts seq 对账/gap/resync 粗帧请求` +
 * 增强B §B1.3 P-3（子进程死亡瞬间在途帧丢失 → seq gap 检测 + recover 差异补帧）。
 *
 * 口径（D5）：
 * - 维护「期望 seq」（frame-batch.seq 应连续递增，0 起）；
 * - 收到 seq === expected → ok，expected 前进；
 * - 收到 seq < expected → duplicate（重放/迟到，不触发 resync）；
 * - 收到 seq > expected → **gap 成立**（丢帧窗口）→ onGap 回调（调用方 log ERROR +
 *   时间线 + 发起 resync）；expected 前进到 actualSeq+1（避免同一缺口反复触发，
 *   缺口的实际内容由 resync → recover 补帧闭合）；
 * - recover-report 到达 → noteRecovered(toSeq) 校正期望（toSeq+1）。
 *
 * 纯状态机（零 IO / 零 Electron）——可独立单测。
 */

export type ReconcileStatus = 'ok' | 'duplicate' | 'gap'

export interface ReconcileResult {
  status: ReconcileStatus
  /** 判定时刻的期望 seq。 */
  expectedSeq: number
  /** 本批实际 seq。 */
  actualSeq: number
}

export interface GapInfo {
  expectedSeq: number
  actualSeq: number
}

export interface FrameReconcilerOptions {
  /** 缺口出口（调用方：log ERROR + 时间线 + 发起 recover-request resync）。 */
  onGap?: (info: GapInfo) => void
  /** 初始期望 seq（缺省 0——子进程帧 seq 生命周期内 0 起）。 */
  initialSeq?: number
}

export class FrameReconciler {
  private expected: number

  constructor(private readonly opts: FrameReconcilerOptions = {}) {
    this.expected = opts.initialSeq ?? 0
  }

  get expectedSeq(): number {
    return this.expected
  }

  /**
   * 对账一个 frame-batch 的 seq。
   * gap 时仍前进 expected（缺口待 resync 补），返回 gap 判定供调用方触发重放。
   */
  ingest(actualSeq: number): ReconcileResult {
    if (actualSeq === this.expected) {
      this.expected = actualSeq + 1
      return { status: 'ok', expectedSeq: actualSeq, actualSeq }
    }
    if (actualSeq < this.expected) {
      return { status: 'duplicate', expectedSeq: this.expected, actualSeq }
    }
    const expectedSeq = this.expected
    this.expected = actualSeq + 1
    this.opts.onGap?.({ expectedSeq, actualSeq })
    return { status: 'gap', expectedSeq, actualSeq }
  }

  /**
   * recover-report 到达后校正期望：补帧覆盖到 toSeq，则下一期望 = toSeq+1。
   * 仅单调前进（不回退——旧 report 迟到不倒退状态）。
   */
  noteRecovered(toSeq: number): void {
    if (toSeq + 1 > this.expected) this.expected = toSeq + 1
  }

  /** 子进程重启（新 generation）时复位（帧 seq 新生命周期 0 起）。 */
  reset(seq = 0): void {
    this.expected = seq
  }
}
