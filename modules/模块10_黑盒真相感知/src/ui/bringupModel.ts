/**
 * 启动演出模型（f9 T5）——融合稿 §五 的可执行形态；纯逻辑、零 DOM、零定时器直调。
 *
 * 规格锚点：
 * - §5.1 时序模型：T_end = max(max T_ready(i), T_min)；T_min 只延后结束，
 *   绝不提前宣告完成。时长是真相的函数，不是动画时长。
 * - §5.3：空间序固定（BRINGUP_ORDER = 链序 + DEV 第 6 位）；时间序不预设——
 *   每项在自身探针就绪的那一刻点亮；APP/RND 耗时恒 '—'（瞬时事实不编造）。
 * - §5.4 失败分支：超时（>3000ms 无回复）→「不明」且继续不宣告 ALIVE；
 *   确证 FAILED → 收束不宣告 ALIVE；DEV ABSENT 不占链位不阻塞；跳过 → 立即收束。
 * - 耗时全为实测（判据⑥）：cost = 就绪时刻按需快照行的真实 latencyMs，闩锁一次；
 *   无值/0ms internal 探针 → '—'，绝不填默认值。
 *
 * 驱动方式（A2/判据⑤）：全部状态迁移由帧到达（chain/pulse/快照行）驱动，
 * 时间相关判定（超时转 UNKNOWN、T_end 到达）在 pulse 帧到达时重估，零定时器。
 */
import { face2Label } from '../shared/compress'
import { THRESHOLDS } from '../shared/probesRegistry'
import { BRINGUP_ORDER, BRINGUP_ORDER_EXCLUDING_DEV, phaseOf } from '../shared/spatialOrder'
import type { ChainFrame, ProcessBusRow } from '../collector/types'
import type { BringupExtraItem, ChainMember, FiveState } from '../shared/types'

type Member = ChainMember | BringupExtraItem

/** §5.4 冻结值：某项超时（>3000ms 无回复）→ 转「不明」。 */
export const BRINGUP_ITEM_TIMEOUT_MS = 3000 as const

/** §5.3：APP/RND 的就绪是瞬时事实，耗时恒 '—'（不编造耗时）。 */
const INSTANT_COST_MEMBERS: ReadonlySet<Member> = new Set(['APP', 'RND'])

export type BringupStatus = FiveState | 'PENDING'

export interface BringupItemView {
  readonly member: Member
  /** 契约静态阶段名（registry phase 字段；§5.2）。 */
  readonly phase: string
  /** 有效态（含超时推导：未观测且 >3000ms → UNKNOWN）。 */
  readonly status: BringupStatus
  /** 面② 词表标签（face2Label；PENDING → 「尚未探测」，面②独有非态）。 */
  readonly label: string
  /** 实测耗时（闩锁一次）；null → 显示 '—'。 */
  readonly costMs: number | null
  readonly costLabel: string
  /** 「尚未探测」累计等待秒数（真实计时，帧到达才刷新）。 */
  readonly waitSec: number | null
  readonly readyAtMs: number | null
}

export interface BringupOutcome {
  /** 全部链成员就绪（ACTIVE/IDLE）+ DEV 已解析 + now ≥ T_end。 */
  readonly alive: boolean
  /** 任一成员确证 FAILED（该节点由常驻链承担赤色）。 */
  readonly failed: boolean
  /** 人类点击跳过（§5.4：立即收束，缩短动画不隐藏真相）。 */
  readonly skipped: boolean
  /** T_end（alive 达成的最早时刻）；未达成 alive 条件时为 null。 */
  readonly tEndMs: number | null
  /**
   * 收束权（2026-09-20 人类指令：演出不得无限期占屏）：全部 6 项「已定」
   * （获得任一观测态，或越过超时线转「不明」）且 now ≥ max(start+T_min, max 已定时刻)。
   * settled ≠ alive：存在不明/不在项时 settled 照常成立，收束行如实标注、绝不宣告 ALIVE。
   */
  readonly settled: boolean
  /** settled 达成的最早时刻；未达成时为 null。 */
  readonly tSettleMs: number | null
}

interface ItemState {
  observed: FiveState | null
  firstSeenAtMs: number | null // 首次获得任一观测态的时刻（「已定」时刻之一）
  readyAtMs: number | null // 首次 ACTIVE/IDLE 时刻（T_end 输入）
  resolvedAtMs: number | null // DEV ABSENT 的解析时刻（不阻塞但计入就绪面）
  costMs: number | null
  costLatched: boolean
}

export interface BringupModelDeps {
  nowMs(): number
  tMinMs?: number
  timeoutMs?: number
  onChange?: () => void
}

export class BringupModel {
  private readonly deps: BringupModelDeps
  private readonly tMinMs: number
  private readonly timeoutMs: number
  private readonly listeners = new Set<() => void>()
  private readonly items_ = new Map<Member, ItemState>()
  private startedAtMs: number | null = null
  private skipped = false

  constructor(deps: BringupModelDeps) {
    this.deps = deps
    this.tMinMs = deps.tMinMs ?? THRESHOLDS.T_MIN_MS
    this.timeoutMs = deps.timeoutMs ?? BRINGUP_ITEM_TIMEOUT_MS
    for (const m of BRINGUP_ORDER) {
      this.items_.set(m, {
        observed: null,
        firstSeenAtMs: null,
        readyAtMs: null,
        resolvedAtMs: null,
        costMs: null,
        costLatched: false
      })
    }
  }

  subscribe(cb: () => void): () => void {
    this.listeners.add(cb)
    return () => this.listeners.delete(cb)
  }

  private notify(): void {
    this.deps.onChange?.()
    for (const cb of this.listeners) cb()
  }

  /** 演出开始（挂载时调用一次）。 */
  start(): void {
    if (this.startedAtMs !== null) return
    this.startedAtMs = this.deps.nowMs()
    this.notify()
  }

  /** 链成员态由 chain 帧驱动（5 节点；帧 = 探针就绪结果，§5.2 帧源）。 */
  ingestChain(frame: ChainFrame): void {
    if (this.skipped || this.startedAtMs === null) return
    const now = this.deps.nowMs()
    for (const n of frame.nodes) {
      this.observe(n.member, n.state, now)
    }
    this.notify()
  }

  /**
   * 快照行馈入（就绪时刻按需拉取，消费方自负频率）：承担 ① DEV 第 6 项状态
   * （N7 属节拍层级③）② 实测耗时闩锁（latencyMs，闩锁一次不再覆盖）。
   */
  ingestProcessBus(rows: readonly ProcessBusRow[]): void {
    if (this.skipped || this.startedAtMs === null) return
    const now = this.deps.nowMs()
    for (const row of rows) {
      const entry = this.items_.get(row.member as Member)
      if (!entry) continue
      if (entry.observed === null) this.observe(row.member as Member, row.state, now)
      // 实测耗时闩锁：仅在已就绪/已解析后闩锁第一份正延迟；0/null → '—'
      if (!entry.costLatched && (entry.readyAtMs !== null || entry.resolvedAtMs !== null)) {
        entry.costLatched = true
        entry.costMs = row.latencyMs !== null && row.latencyMs > 0 ? row.latencyMs : null
      }
    }
    this.notify()
  }

  /** pulse 帧 = 时间相关判定的重估节拍（超时转 UNKNOWN、T_end 到达；零定时器）。 */
  ingestPulse(_frame: unknown): void {
    if (this.skipped || this.startedAtMs === null) return
    this.notify() // items()/outcome() 以 nowMs 现算，重估在渲染侧发生
  }

  /** 人类点击跳过（§5.4）：立即收束；此后输入不再改变结局。 */
  skip(): void {
    if (this.skipped) return
    this.skipped = true
    this.notify()
  }

  private observe(member: Member, state: FiveState, now: number): void {
    const entry = this.items_.get(member)
    if (!entry) return
    if (entry.observed === null) entry.firstSeenAtMs = now
    entry.observed = state
    if ((state === 'ACTIVE' || state === 'IDLE') && entry.readyAtMs === null) {
      entry.readyAtMs = now
    }
    if (state === 'ABSENT' && entry.resolvedAtMs === null) {
      entry.resolvedAtMs = now
    }
  }

  /**
   * 「已定」时刻（settled 输入，2026-09-20）：已观测项 = 首次观测时刻；
   * 未观测但已越过超时线项 = start+timeout（确定性推导——「不明」就定在超时线
   * 上，不依赖帧到达时刻）；两者皆无 → null（尚未定）。
   */
  private settledAtOf(entry: ItemState): number | null {
    if (entry.firstSeenAtMs !== null) return entry.firstSeenAtMs
    if (this.startedAtMs !== null) return this.startedAtMs + this.timeoutMs
    return null
  }

  private effectiveStatus(entry: ItemState, now: number): BringupStatus {
    if (entry.observed !== null) return entry.observed
    if (this.startedAtMs !== null && now - this.startedAtMs > this.timeoutMs) return 'UNKNOWN'
    return 'PENDING'
  }

  /** 是否还需要按需快照（就绪未闩锁耗时 / DEV 未解析）——宿主据此节制拉取频率。 */
  needsSnapshot(): boolean {
    if (this.skipped || this.startedAtMs === null) return false
    for (const [m, e] of this.items_) {
      if (m === 'DEV' && e.observed === null) return true
      if (m !== 'DEV' && e.readyAtMs !== null && !e.costLatched) return true
    }
    return false
  }

  items(): BringupItemView[] {
    const now = this.deps.nowMs()
    return BRINGUP_ORDER.map((member) => {
      const entry = this.items_.get(member)!
      const status = this.effectiveStatus(entry, now)
      const costLabel = INSTANT_COST_MEMBERS.has(member)
        ? '—'
        : entry.costMs !== null
          ? `${entry.costMs}ms`
          : '—'
      return {
        member,
        phase: phaseOf(member),
        status,
        label: face2Label(status),
        costMs: entry.costMs,
        costLabel,
        waitSec:
          entry.observed === null && this.startedAtMs !== null
            ? Math.round(((now - this.startedAtMs) / 1000) * 10) / 10
            : null,
        readyAtMs: entry.readyAtMs
      }
    })
  }

  outcome(): BringupOutcome {
    if (this.startedAtMs === null)
      return { alive: false, failed: false, skipped: false, tEndMs: null, settled: false, tSettleMs: null }
    if (this.skipped)
      return { alive: false, failed: false, skipped: true, tEndMs: null, settled: false, tSettleMs: null }
    const now = this.deps.nowMs()
    let failed = false
    const readyAts: number[] = []
    const settledAts: number[] = []
    for (const [m, e] of this.items_) {
      if (e.observed === 'FAILED') failed = true
      const s = this.settledAtOf(e)
      if (s !== null) settledAts.push(s)
      if (m === 'DEV') continue // DEV 不占链位、不计入链成员分母（§4.2/#4 裁决）
      if (e.observed === 'ACTIVE' || e.observed === 'IDLE') {
        if (e.readyAtMs !== null) readyAts.push(e.readyAtMs)
      }
    }
    // 收束权（2026-09-20）：全部已定（6/6）且过 max(start+T_min, max 已定时刻)；
    // 与 alive 独立——不明/不在项在场时照样收束，收束行由呈现层如实标注。
    const tSettle =
      settledAts.length === this.items_.size
        ? Math.max(this.startedAtMs + this.tMinMs, ...settledAts)
        : null
    if (failed) return { alive: false, failed: true, skipped: false, tEndMs: null, settled: tSettle !== null && now >= tSettle, tSettleMs: tSettle }
    // 链就绪分母 = 演出内链成员数（2026-09-20 指令后 = 4：演出不含 WCH；
    // 从 BRINGUP_ORDER 派生而非硬编码，演出成员集再变时此式自动跟随）
    const chainReady = readyAts.length === BRINGUP_ORDER_EXCLUDING_DEV.length
    const dev = this.items_.get('DEV')!
    // DEV 解析口径：ACTIVE/IDLE（就绪）或 ABSENT（不适用，不占链位）均不阻塞；
    // UNKNOWN/PENDING 阻塞 ALIVE（§5.4：超时项在，演出不宣告完成——A3）
    const devResolved = dev.readyAtMs !== null || dev.resolvedAtMs !== null
    if (!chainReady || !devResolved)
      return { alive: false, failed: false, skipped: false, tEndMs: null, settled: tSettle !== null && now >= tSettle, tSettleMs: tSettle }
    if (dev.readyAtMs !== null) readyAts.push(dev.readyAtMs)
    const tEnd = Math.max(this.startedAtMs + this.tMinMs, ...readyAts)
    return {
      alive: now >= tEnd,
      failed: false,
      skipped: false,
      tEndMs: tEnd,
      settled: tSettle !== null && now >= tSettle,
      tSettleMs: tSettle
    }
  }
}
