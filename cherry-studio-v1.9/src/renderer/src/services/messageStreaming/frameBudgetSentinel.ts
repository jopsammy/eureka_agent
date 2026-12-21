/**
 * F17 R4 / K-c·F1（2026-10-06）：帧预算哨兵——翻涌期「无内容装饰动画」自动降频。
 *
 * 背景（R2 翻涌实测 + U-1 驱动定位）：
 *  - 饱和窗（2s 滑窗送显 ≥200 帧 = 100fps@120Hz）由**无内容装饰动画**持续在场驱动
 *    （U-1：BeatLoader ∞ / SubagentBlock shimmer ∞ / animation-rotate / antd Spin；
 *    正常轮 p50=22.7fps）。
 *  - 处置（R3 设计 §二.2）：无内容动画降频至 ≤30fps 观感、内容帧不受限
 *    （content-aware）；窗口回落后自动恢复。
 *
 * 实现口径与偏离登记（重要，变更档 §细勘同步）：
 *  - **产品内无法测 CDP 送显帧**；rAF tick 计数恒 ≈ vsync（显示率），不具备区分力
 *    （静止页也每次 vsync 触发，且随 60/120Hz 屏漂移，恒真/恒假）⇒ 采用**语义等效
 *    代理**：以「装饰动画持续在场」近似「翻涌窗」（U-1 实证饱和窗与装饰在场共现），
 *    阈值 = 连续 ≥ SUSTAIN_MS=4s（≈批准式「连续 ≥2 个 2s 窗」）；动作与恢复语义
 *    与批准设计一致。**实测口径与阈值校准留 Batch C**（CDP 送显帧作真值对照）。
 *  - 降频机制（≤30fps 观感）：对命中动画 `pause()` + 33ms 步进
 *    （`currentTime += 33`）——观感仍是连续动画、单位时间损伤帧降为 ~30fps；
 *    恢复 = `play()` + 撤步进；内容动画（有限迭代/带文本）零触碰。
 *
 * 变更档：.trae/documents/20261006_模块0_F17R4超时收敛与帧预算哨兵.md。
 * 依据：F17 note §五-1②（人类 2026-10-05 批准全案）；R3 设计稿 §二；U-1 靶点清单。
 */
import { loggerService } from '@logger'

import { isFrameBudgetSentinelEnabled } from '@renderer/utils/featureFlags'

const logger = loggerService.withContext('FrameBudgetSentinel')

/** 阈值（公开供测试/变更档复算）。 */
export const FRAME_BUDGET_CONSTANTS = {
  SAMPLE_MS: 1_000,
  SUSTAIN_MS: 4_000,
  RECOVER_MS: 4_000,
  STEP_MS: 33
} as const

/** 已知无内容装饰动画名（U-1 靶点清单：BeatLoader / LoadingIcon / antd Spin）。 */
export const KNOWN_DECORATIVE_ANIMATION_NAMES = new Set([
  'react-spinners-BeatLoader-beat',
  'animation-rotate',
  'antSpinMove',
  'antRotate'
])

/**
 * 装饰动画判据（content-aware 白名单侧）：
 *  - running（或已由本哨兵接管——由 applier 侧单独放行）；
 *  - 无限迭代（∞ spinner/指示器本质）；且
 *  - 名字在已知靶点集 ∨ （时长 ≤ 5s ∧ 目标元素无文本——覆盖 styled-components
 *    哈希名 shimmer，如 SubagentBlock WritingText）。
 * 有限迭代（入场动画）/ 带文本元素（内容动画）零触碰。
 */
export const isDecorativeAnimation = (anim: Animation): boolean => {
  try {
    if (anim.playState !== 'running') return false
    const timing = anim.effect?.getComputedTiming?.()
    if (!timing || timing.iterations !== Infinity) return false
    const name = (anim as Animation & { animationName?: string | null }).animationName ?? null
    if (name && KNOWN_DECORATIVE_ANIMATION_NAMES.has(name)) return true
    const duration = typeof timing.duration === 'number' ? timing.duration : Number.POSITIVE_INFINITY
    if (duration > 5_000) return false
    let target: Element | null = null
    if (typeof KeyframeEffect !== 'undefined' && anim.effect instanceof KeyframeEffect) {
      target = anim.effect.target as Element | null
    }
    if (!(target instanceof Element) || !target.isConnected) return false
    return (target.textContent ?? '').trim().length === 0
  } catch {
    return false
  }
}

// ---------------------------------------------------------------------------
// Applier（真正触摸动画的一侧；对上暴露不透明手柄，便于状态机用假体单测）
// ---------------------------------------------------------------------------

export interface DecorativeAnimationHandle {
  key: string
}

export interface FrameBudgetApplier {
  /** 收集当前「装饰」动画手柄（含已接管者——保证接管期间在场判定不丢）。 */
  collectDecorative(): DecorativeAnimationHandle[]
  /** 降频（暂停 + STEP_MS 步进；幂等，新增手柄逐次补入）。 */
  throttle(handles: DecorativeAnimationHandle[]): void
  /** 恢复（播放 + 撤步进；全量清空）。 */
  restore(): void
}

/** WAAPI 实现（Chromium；`document.getAnimations`）。 */
export class WaapiFrameBudgetApplier implements FrameBudgetApplier {
  private readonly keyed = new WeakMap<Animation, string>()
  private readonly pending = new Map<string, Animation>()
  private readonly tracked = new Map<string, Animation>()
  private seq = 0
  private stepper: ReturnType<typeof setInterval> | null = null

  private keyOf(anim: Animation): string {
    let key = this.keyed.get(anim)
    if (!key) {
      key = `anim-${this.seq++}`
      this.keyed.set(anim, key)
    }
    return key
  }

  collectDecorative(): DecorativeAnimationHandle[] {
    const animations = typeof document.getAnimations === 'function' ? document.getAnimations() : []
    const present = new Set<Animation>(animations)
    // 已销毁（元素卸载/替换）的接管项清理
    for (const [key, anim] of [...this.tracked]) {
      if (!present.has(anim)) {
        this.tracked.delete(key)
        this.keyed.delete(anim)
      }
    }
    for (const [key, anim] of [...this.pending]) {
      if (!present.has(anim)) this.pending.delete(key)
    }
    const out: DecorativeAnimationHandle[] = []
    for (const anim of animations) {
      const key = this.keyOf(anim)
      if (this.tracked.has(key) || this.pending.has(key)) {
        out.push({ key })
        continue
      }
      if (isDecorativeAnimation(anim)) {
        this.pending.set(key, anim)
        out.push({ key })
      }
    }
    return out
  }

  throttle(handles: DecorativeAnimationHandle[]): void {
    for (const handle of handles) {
      const anim = this.tracked.get(handle.key) ?? this.pending.get(handle.key)
      if (!anim) continue
      this.pending.delete(handle.key)
      this.tracked.set(handle.key, anim)
      try {
        anim.pause()
      } catch {
        // 动画已失效：跳过（下轮 collect 清理）
      }
    }
    this.ensureStepping()
  }

  restore(): void {
    this.clearStepping()
    for (const anim of this.tracked.values()) {
      try {
        anim.play()
      } catch {
        // 动画已失效：无需恢复
      }
    }
    this.tracked.clear()
    this.pending.clear()
  }

  private ensureStepping(): void {
    if (this.stepper !== null) return
    this.stepper = setInterval(() => {
      for (const anim of this.tracked.values()) {
        try {
          const ct = anim.currentTime
          if (typeof ct === 'number') {
            anim.currentTime = ct + FRAME_BUDGET_CONSTANTS.STEP_MS
          }
        } catch {
          // 失效动画：由下一轮 collect 清理
        }
      }
    }, FRAME_BUDGET_CONSTANTS.STEP_MS)
  }

  private clearStepping(): void {
    if (this.stepper !== null) {
      clearInterval(this.stepper)
      this.stepper = null
    }
  }

  /** 测试/诊断用：当前接管集合大小。 */
  get trackedCount(): number {
    return this.tracked.size
  }
}

// ---------------------------------------------------------------------------
// 状态机（纯逻辑；sample() 由驱动端按节拍调用）
// ---------------------------------------------------------------------------

export interface FrameBudgetMonitorOptions {
  applier: FrameBudgetApplier
  now?: () => number
  sustainMs?: number
  recoverMs?: number
  onThrottleChange?: (throttled: boolean) => void
}

/**
 * 帧预算监视状态机：
 *  - 装饰动画**持续在场 ≥ sustainMs**（≈批准式「连续 ≥2 个 2s 翻涌窗」）⇒ 进入降频；
 *  - 降频期间每轮 sample 重申（新出现的装饰动画补入）；
 *  - 装饰**缺席 ≥ recoverMs** ⇒ 恢复。
 */
export class FrameBudgetMonitor {
  private readonly applier: FrameBudgetApplier
  private readonly now: () => number
  private readonly sustainMs: number
  private readonly recoverMs: number
  private readonly onThrottleChange?: (throttled: boolean) => void

  private decorativeSince: number | null = null
  private absentSince: number | null = null
  private throttledFlag = false

  constructor(options: FrameBudgetMonitorOptions) {
    this.applier = options.applier
    this.now = options.now ?? Date.now
    this.sustainMs = options.sustainMs ?? FRAME_BUDGET_CONSTANTS.SUSTAIN_MS
    this.recoverMs = options.recoverMs ?? FRAME_BUDGET_CONSTANTS.RECOVER_MS
    this.onThrottleChange = options.onThrottleChange
  }

  get throttled(): boolean {
    return this.throttledFlag
  }

  sample(): 'throttled' | 'restored' | 'noop' {
    const now = this.now()
    const handles = this.applier.collectDecorative()
    const present = handles.length > 0
    if (present) {
      if (this.decorativeSince === null) this.decorativeSince = now
      this.absentSince = null
    } else {
      if (this.absentSince === null) this.absentSince = now
      this.decorativeSince = null
    }

    if (!this.throttledFlag) {
      if (present && this.decorativeSince !== null && now - this.decorativeSince >= this.sustainMs) {
        this.applier.throttle(handles)
        this.throttledFlag = true
        this.onThrottleChange?.(true)
        return 'throttled'
      }
      return 'noop'
    }

    // 降频态
    if (present) {
      this.applier.throttle(handles) // 重申 + 新动画补入
      return 'noop'
    }
    if (this.absentSince !== null && now - this.absentSince >= this.recoverMs) {
      this.applier.restore()
      this.throttledFlag = false
      this.onThrottleChange?.(false)
      return 'restored'
    }
    return 'noop'
  }
}

// ---------------------------------------------------------------------------
// 模块级驱动（AgentSessionMessages 挂载引用计数；1Hz 采样，隐藏页跳过）
// ---------------------------------------------------------------------------

let moduleMonitor: FrameBudgetMonitor | null = null
let driverTimer: ReturnType<typeof setInterval> | null = null
let refCount = 0

export const __resetFrameBudgetForTest = (): void => {
  if (driverTimer !== null) {
    clearInterval(driverTimer)
    driverTimer = null
  }
  moduleMonitor = null
  refCount = 0
}

/**
 * 启动帧预算哨兵（幂等引用计数）；返回释放函数。flag 关闭 ⇒ no-op（运行时消融）。
 */
export const startFrameBudgetSentinel = (): (() => void) => {
  if (!isFrameBudgetSentinelEnabled()) return () => {}
  refCount += 1
  if (moduleMonitor === null) {
    moduleMonitor = new FrameBudgetMonitor({ applier: new WaapiFrameBudgetApplier() })
  }
  if (driverTimer === null) {
    driverTimer = setInterval(() => {
      if (typeof document !== 'undefined' && document.hidden) return
      try {
        moduleMonitor?.sample()
      } catch (error) {
        logger.warn('frame budget sample failed (non-fatal)', { error: String(error) })
      }
    }, FRAME_BUDGET_CONSTANTS.SAMPLE_MS)
  }
  let released = false
  return () => {
    if (released) return
    released = true
    refCount = Math.max(0, refCount - 1)
    if (refCount === 0 && driverTimer !== null) {
      clearInterval(driverTimer)
      driverTimer = null
    }
  }
}

/** 测试/诊断用：当前是否处于降频态。 */
export const isFrameBudgetThrottled = (): boolean => moduleMonitor?.throttled ?? false
