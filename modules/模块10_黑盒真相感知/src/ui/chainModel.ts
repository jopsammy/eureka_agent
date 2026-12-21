/**
 * 生命链渲染层模型（f9 T5）——纯逻辑、零 DOM、零定时器直调。
 *
 * 真相纪律：
 * - 链线最终判定在渲染层（I5 / T4 定格纪律）：主进程帧的 chainLine 字段仅透传
 *   （恒 broken + pulseAgeMs 恒 null），本模型以 pulse 帧到达时刻本地计时
 *   PULSE AGE = now − lastPulseAt，经 shared/chainGeometry.chainLineState 重判。
 * - fail-closed：从未收到 pulse → 链线 broken（未证实畅通绝不映射为连续）。
 * - 零周期定时器（判据⑤）：脉冲缺席检测 = 一次性 deadline（每帧 pulse 到达即撤销
 *   并重新武装于 lastPulseAt + T_path_ok；触发后解除武装，待下一帧 pulse 再武装）。
 *   定时器本体经 DeadlineScheduler 注入，本文件不出现任何定时器直调。
 * - 反假死②呈现降级（§4.4）：hidden 时 degraded=true——真值（节点态/链线形态）
 *   照常更新，仅压掉余温呈现与翻转动效（组件层读 degraded 关 transition）。
 * - 词表（I4）：节点视觉一律经 shared/compress.ts 三面映射，不另起词表。
 */
import { chainLineState } from '../shared/chainGeometry'
import { compress, FACE1_LABEL } from '../shared/compress'
import { THRESHOLDS } from '../shared/probesRegistry'
import { CHAIN_ORDER } from '../shared/spatialOrder'
import type { ChainFrame, ChainNodeState, PulseFrame } from '../collector/types'
import type { ChainLineState, ChainMember, ChainNodeVisual } from '../shared/types'

/** 帧源最小面（cherry 侧 = preload blackbox 面的子集；测试 = 合成帧馈入）。 */
export interface ChainFrameSource {
  onPulse(cb: (frame: PulseFrame) => void): () => void
  onChain(cb: (frame: ChainFrame) => void): () => void
}

/**
 * 一次性 deadline 调度面（非周期、非常驻）：arm 返回解除函数。
 * 生产绑定 = cherry blackboxHost.ts 的 setTimeout/clearTimeout 包装。
 */
export interface DeadlineScheduler {
  arm(delayMs: number, cb: () => void): () => void
}

export interface ChainNodeView {
  readonly member: ChainMember
  /** 帧携带的五态子集（链成员永不为 ABSENT；无帧时 UNKNOWN）。 */
  readonly state: ChainNodeState
  /** 面① 压缩态（经 compress()，I4）。 */
  readonly visual: ChainNodeVisual
  /** 面① 压缩词标签（在位/不明/不在——仅供 tooltip；链面无文字，§7.2）。 */
  readonly label: string
  /** 活动余温呈现位（hidden 降级时强制 false——真值不变，只压动效）。 */
  readonly warm: boolean
  readonly asOfMs: number
}

export interface ChainViewState {
  /** 恒 5 节点，次序 = CHAIN_ORDER（契约 chainSegments 派生，位置 = 身份）。 */
  readonly nodes: ChainNodeView[]
  /** 渲染层本地判定的链线两态（两态穷尽，无第三态——§十二 #13 克制取舍）。 */
  readonly line: ChainLineState
  /** 渲染层本地计时 PULSE AGE；从未收到 pulse 为 null（诚实：还不知道）。 */
  readonly pulseAgeMs: number | null
  /** 反假死②降级位：document.visibilityState !== 'visible'。 */
  readonly degraded: boolean
  readonly everHadPulse: boolean
}

export interface ChainModelDeps {
  nowMs(): number
  scheduler: DeadlineScheduler
  /** 链线阈值默认取契约投影 THRESHOLDS.T_PATH_OK_MS（禁止实现期拍脑袋）。 */
  tPathOkMs?: number
  onChange?: () => void
}

export class ChainModel {
  private readonly deps: ChainModelDeps
  private readonly tPathOkMs: number
  private readonly listeners = new Set<() => void>()
  private lastPulseAtMs: number | null = null
  private frame: ChainFrame | null = null
  private hidden = false
  private disarmDeadline: (() => void) | null = null
  private disposers: Array<() => void> = []
  private disposed = false

  constructor(deps: ChainModelDeps) {
    this.deps = deps
    this.tPathOkMs = deps.tPathOkMs ?? THRESHOLDS.T_PATH_OK_MS
  }

  /** 视图变更订阅（React 薄壳经此触发重渲染；返回退订函数）。 */
  subscribe(cb: () => void): () => void {
    this.listeners.add(cb)
    return () => this.listeners.delete(cb)
  }

  private notify(): void {
    if (this.disposed) return
    this.deps.onChange?.()
    for (const cb of this.listeners) cb()
  }

  /** 订阅帧源（常驻：面板开合不释放——§九 层级①②）。幂等。 */
  attach(source: ChainFrameSource): void {
    if (this.disposers.length > 0) return
    this.disposers = [source.onPulse((f) => this.ingestPulse(f)), source.onChain((f) => this.ingestChain(f))]
  }

  detach(): void {
    for (const d of this.disposers) d()
    this.disposers = []
  }

  /**
   * pulse 帧到达（恒 500ms 不可见节拍）。注意：lastPulseAt 记渲染层本地到达时刻，
   * 不采信帧内 sentAtMs——PULSE AGE 的不可伪造性正来自「本地计时」（§2.4/I5）。
   */
  ingestPulse(_frame: PulseFrame): void {
    this.lastPulseAtMs = this.deps.nowMs()
    this.rearmDeadline()
    this.notify()
  }

  ingestChain(frame: ChainFrame): void {
    this.frame = frame
    this.notify()
  }

  /** 反假死②：窗口可见性翻转（事件驱动，visibilitychange）。 */
  setHidden(hidden: boolean): void {
    if (this.hidden === hidden) return
    this.hidden = hidden
    this.notify()
  }

  private rearmDeadline(): void {
    this.disarmDeadline?.()
    // 一次性 deadline：age 越过 T_path_ok 的瞬间触发一次即解除武装（非周期）。
    this.disarmDeadline = this.deps.scheduler.arm(this.tPathOkMs, () => {
      this.disarmDeadline = null
      this.notify() // view() 以当前 now 重算 age → 逾阈即 broken
    })
  }

  view(): ChainViewState {
    const now = this.deps.nowMs()
    const nodes: ChainNodeView[] = CHAIN_ORDER.map((member) => {
      const n = this.frame?.nodes.find((x) => x.member === member)
      const state: ChainNodeState = n?.state ?? 'UNKNOWN'
      const visual = compress(state)
      const warm = !this.hidden && n?.warmthUntilMs != null && n.warmthUntilMs > now
      return { member, state, visual, label: FACE1_LABEL[visual], warm, asOfMs: n?.asOfMs ?? 0 }
    })
    const pulseAgeMs = this.lastPulseAtMs === null ? null : now - this.lastPulseAtMs
    return {
      nodes,
      line: pulseAgeMs === null ? 'broken' : chainLineState(pulseAgeMs, this.tPathOkMs),
      pulseAgeMs,
      degraded: this.hidden,
      everHadPulse: this.lastPulseAtMs !== null
    }
  }

  dispose(): void {
    this.disposed = true
    this.detach()
    this.disarmDeadline?.()
    this.disarmDeadline = null
    this.listeners.clear()
  }
}
