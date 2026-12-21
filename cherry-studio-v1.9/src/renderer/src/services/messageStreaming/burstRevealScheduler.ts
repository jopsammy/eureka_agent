/**
 * F17 R6 / A（2026-10-07）：突发到达的分帧揭示（burst reveal）——clump 治理主案。
 *
 * 背景与机制（刺探档 `20261006_模块0_F17极端clump复现刺探.md` §4.3 H1+H2）：
 *  - H1：洪峰以大 chunk 批量到达（3 chunk 承载 65~101 段 delta，~1s 窗）；
 *  - H2：大 chunk 在**单宏任务**内被消费 ⇒ F2「每 5 段强制提交」的 rAF 提交相互
 *    cancel-reschedule 抵消 ⇒ 可见提交塌缩至 2~3（uob=2 实证；fpd600 0.03~0.05）。
 *
 * 修法（A）：流消费侧揭示——**只对「排队数据」（背压）**按预算（≤5 段/批）跨帧
 * 边界揭示（commits 间显式 yield 到下一 rAF），使每批消费分属不同帧 ⇒ 每批的
 * 可见提交（F2 强制提交 ⇒ rAF dispatch）落在不同帧 ⇒ 可见提交数 ≈ ceil(N/5)。
 * 同时截断单任务工作量（每任务 ≤5 段 delta ⇒ 无长任务）。
 *
 * 纪律：
 *  - 滴流零回归：到达间隔 > QUEUED_ARRIVAL_MS（非排队数据）不计数不揭示，纯透传；
 *  - 帧边界 yield 带 setTimeout 兜底（隐藏窗口 rAF 停摆 ⇒ 有界降速，不悬挂流）；
 *  - 揭示只改**消费节拍**，不改顺序/不改内容——下游观测层（UPC 身份 FIFO /
 *    K-d 哨兵 noteChunk / R5 onTerminal）看到的 chunk 序与内容恒等，仅时刻被
 *    拉开到帧节拍（哨兵计时窗口为 15s/90s 量级，~8ms/批的拉伸无语义影响）；
 *  - 单轮揭示次数有上限（MAX_YIELDS）——超限透传并 warn（防极端 N 万段流被
 *    无限拉伸；800 段 ≈ 160 yield 远未触及）。
 *  - 消融：featureFlag.burstReveal='off' ⇒ 本包装纯透传（恒等 R5 行为）。
 *
 * 变更档：.trae/documents/20261007_模块0_F17R6分帧揭示与提交调度.md。
 */
import { loggerService } from '@logger'
import { isBurstRevealEnabled } from '@renderer/utils/featureFlags'

const logger = loggerService.withContext('BurstReveal')

export const BURST_REVEAL_CONSTANTS = {
  /**
   * 每揭示批的 delta 段预算 = 5——对齐 F2_FORCE_COMMIT_DELTAS（messageThunk）：
   * 每批恰触发一次 F2 强制提交 ⇒ 可见提交数上限 = ceil(N/5)（设计目标 ≥ N/5）。
   */
  SEGMENTS_PER_REVEAL: 5,
  /**
   * **到达背压密度门**（R6T live 三轮实证修正）：起爆判据 = **源侧 read() 解出耗时**
   * （readGap < QUEUED_READ_MS ⇒ 数据在源缓冲排队 = 洪峰到达背压），200ms 窗内
   * 快读次数 ≥ DENSITY_ARM ⇒ 起爆。**不得**用消费侧 pull 间隔做门控（runT1 红证：
   * 揭示自身把消费拉慢 ⇒ 密度失真 ⇒ arm/disarm 循环 ⇒ cfpdS 反降至 0.096）。
   * 标定：源排队时 read 即时解出（<4ms）；滴流/正常流 read 阻塞等网络（≥10ms 级）。
   */
  QUEUED_READ_MS: 4,
  DENSITY_WINDOW_MS: 200,
  DENSITY_ARM: 6,
  DENSITY_DISARM: 3,
  /**
   * 帧边界 yield 的 setTimeout 兜底（ms）：隐藏/最小化窗口 rAF 停摆 ⇒ 以此节拍
   * 降速揭示（50ms ≈ 20 批/s，远快于 D_ack 90s 窗——悬挂安全）。
   */
  REVEAL_FALLBACK_MS: 50,
  /** 单流揭示次数上限（超限透传 + warn）：400 批 × 5 段 = 2000 段洪峰覆盖。 */
  MAX_YIELDS_PER_STREAM: 400,
  /**
   * **平仓（catch-up / burst-through）**（F17 R6-St2，2026-10-07）：
   * 触发 = 武装期「帧节拍揭示」持续滞后超界——`armedSince` 起超过 JUMP_LAG_BOUND_MS
   * 仍未排空 ⇒ 进入穿透窗（JUMP_DURATION_MS 内**跳过 yield 连发**），由下游合并语义
   * (pendingBlockUpdates latest-wins / F2) 尽快 collapse 为「对齐最新」——一次性对齐、
   * **不丢内容**（所有 delta 仍按序交付，终态 = 全量文本，由内容对账与终态判据兜底）。
   * 界：每流 ≤ JUMP_MAX_PER_STREAM 次、相邻 ≥ JUMP_MIN_SPACING_MS，超界回落帧节拍。
   * 标定：帧节拍期望 1 批/帧（8.3~16.7ms）⇒ 1.2s ≈ 72 批积欠（远超单洪峰 200 段等效
   * 上限），既覆盖极端长洪峰、又为「总时延 ≤ 到达 + 小常数」提供有界兜底。
   */
  JUMP_LAG_BOUND_MS: 1200,
  JUMP_DURATION_MS: 500,
  JUMP_MAX_PER_STREAM: 8,
  JUMP_MIN_SPACING_MS: 700,
  /**
   * **负载自适应批**（R6 调优轮，2026-10-07 人类裁决「不降判据先调优」）：
   * 首轮 live 实证（runR6G r3：批 5 × 每批 ~100ms 真实负载〔适配器→BlockManager→
   * dispatch→React 渲染〕⇒ cfpdS 0.151 < 0.2）——把「每 5 段」从固定值改为帧预算语义：
   * 消费侧拉取间隔 EMA > SHRINK_MS（2×8.3=16.6ms， mandate 口径）⇒ 批缩 1（地板
   * BATCH_MIN=2，cfpd 上限 0.5）；< GROW_MS（8.3ms）连续 2 批 ⇒ 批回 1（顶 5）。
   * 快消费（单测/轻负载）⇒ 恒 5 = 首轮行为恒等（G1~G4 不回退）。
   */
  ADAPTIVE_SHRINK_MS: 16.6,
  ADAPTIVE_GROW_MS: 8.3,
  ADAPTIVE_GROW_STREAK: 2,
  BATCH_MIN: 2,
  BATCH_MAX: 5,
  /** EMA 平滑系数（0.3 = 新样本权重；快响应防单帧尖峰误缩）。 */
  EMA_ALPHA: 0.3
} as const

const isDeltaChunk = (chunk: unknown): boolean => {
  const t = (chunk as { type?: string } | null)?.type
  return t === 'text-delta' || t === 'reasoning-delta'
}

export interface BurstRevealDeps {
  /** 注入时钟（测试）；缺省 performance.now。 */
  now?: () => number
  /** 注入帧调度（测试）；缺省 requestAnimationFrame。 */
  raf?: (cb: () => void) => number
  /** 注入兜底定时器（测试）；缺省 setTimeout。 */
  fallbackTimer?: (cb: () => void, ms: number) => ReturnType<typeof setTimeout>
  /** 开关注入（测试/消融）；缺省 isBurstRevealEnabled()。 */
  enabled?: () => boolean
  /** 自适应批开关（测试/反事实）；缺省 true。false = 固定 SEGMENTS_PER_REVEAL（首轮行为）。 */
  adaptive?: boolean
  /** 观测钩子（测试/探针）：每次揭示回调（批大小 / 累计 yield 数 / EMA / 当前批额 / 平仓次数 / 是否穿透中）。 */
  onReveal?: (info: {
    batch: number
    yields: number
    ema: number
    budget: number
    jumps: number
    burstThrough: boolean
  }) => void
}

/**
 * 分帧揭示包装：包在流源最内层（网络/频道流 → 本包装 → 身份观测/哨兵/适配器）。
 * 顺序与内容恒等；仅对排队 delta 的交付节拍做跨帧拉开。
 */
export const withBurstReveal = <T extends { type?: string }>(
  source: ReadableStream<T>,
  deps: BurstRevealDeps = {}
): ReadableStream<T> => {
  const enabled = deps.enabled ?? (() => isBurstRevealEnabled())
  if (!enabled()) return source
  const now = deps.now ?? ((): number => performance.now())
  const raf = deps.raf ?? ((cb: () => void): number => requestAnimationFrame(cb))
  const fallbackTimer =
    deps.fallbackTimer ?? ((cb: () => void, ms: number): ReturnType<typeof setTimeout> => setTimeout(cb, ms))
  const reader = source.getReader()
  const adaptive = deps.adaptive !== false
  // 到达背压密度门状态（R6T：门控测源侧 read 解出耗时，与消费节拍解耦——见常量注释）
  const fastReads: number[] = [] // 快读（readGap < QUEUED_READ_MS）时刻窗
  let armed = false
  let batchSinceYield = 0
  let yields = 0
  // 负载自适应批状态（R6 调优轮）：消费侧拉取间隔 EMA + 当前批额
  let pullGapEma: number | null = null
  let lastEnqueueAt: number | null = null
  let skipNextGapSample = false // yield 后首拉不含消费耗时（含揭示等待）——跳采样
  let batchBudget = BURST_REVEAL_CONSTANTS.BATCH_MAX
  let growStreak = 0
  // 平仓（St2）：滞后计时/穿透窗/界
  let armedSince: number | null = null
  let burstThroughUntil = 0
  let jumps = 0
  let lastJumpAt = Number.NEGATIVE_INFINITY
  const evict = (t: number): void => {
    while (fastReads.length && t - fastReads[0] > BURST_REVEAL_CONSTANTS.DENSITY_WINDOW_MS) fastReads.shift()
  }
  return new ReadableStream<T>({
    async pull(controller) {
      try {
        for (;;) {
          const readStart = now()
          const { value, done } = await reader.read()
          const readGap = now() - readStart
          if (done) {
            controller.close()
            return
          }
          if (!isDeltaChunk(value)) {
            // 非 delta 帧（结构/终态/工具）：保序透传，不进密度窗不揭示
            controller.enqueue(value)
            return
          }
          const t = now()
          // 到达背压采样：快读 = 源缓冲有排队数据（洪峰形态）；慢读 = 等网络（滴流）
          if (readGap < BURST_REVEAL_CONSTANTS.QUEUED_READ_MS) {
            fastReads.push(t)
            evict(t)
          } else {
            evict(t)
          }
          if (!armed) {
            if (fastReads.length >= BURST_REVEAL_CONSTANTS.DENSITY_ARM) {
              armed = true
              batchSinceYield = 0
              armedSince = t
              logger.info('F17 R6 burst reveal armed (arrival backpressure)', {
                fastReads: fastReads.length,
                windowMs: BURST_REVEAL_CONSTANTS.DENSITY_WINDOW_MS
              })
            }
          } else if (fastReads.length < BURST_REVEAL_CONSTANTS.DENSITY_DISARM) {
            armed = false
            batchSinceYield = 0
            armedSince = null
            logger.info('F17 R6 burst reveal disarmed (backpressure drained)', { fastReads: fastReads.length })
          }
          // 消费负载采样：上一 enqueue → 本次 pull 的间隔 ≈ 消费侧处理耗时（自适应批输入）
          if (lastEnqueueAt !== null && !skipNextGapSample) {
            const gap = t - lastEnqueueAt
            pullGapEma =
              pullGapEma === null
                ? gap
                : pullGapEma * (1 - BURST_REVEAL_CONSTANTS.EMA_ALPHA) + gap * BURST_REVEAL_CONSTANTS.EMA_ALPHA
          }
          skipNextGapSample = false
          lastEnqueueAt = t
          // 批计数：armed 期每段无条件累积（R6T 修：原重构仅在 yieldDue 时自增 ⇒
          // 非 yield 轮计数永不累积 ⇒ 永不触发 yield——r6t_red 5 failed 红证）
          if (armed) batchSinceYield += 1
          // 平仓触发（St2）：滞后超界 ⇒ 开穿透窗（跳过 yield 连发，尽快对齐最新；界见常量注释）
          if (
            armed &&
            armedSince !== null &&
            t - armedSince > BURST_REVEAL_CONSTANTS.JUMP_LAG_BOUND_MS &&
            jumps < BURST_REVEAL_CONSTANTS.JUMP_MAX_PER_STREAM &&
            t - lastJumpAt > BURST_REVEAL_CONSTANTS.JUMP_MIN_SPACING_MS
          ) {
            const lagMs = Math.round(t - armedSince)
            jumps += 1
            lastJumpAt = t
            burstThroughUntil = t + BURST_REVEAL_CONSTANTS.JUMP_DURATION_MS
            armedSince = t
            logger.info('F17 R6 burst reveal catch-up (burst-through)', {
              jumps,
              lagMs,
              durationMs: BURST_REVEAL_CONSTANTS.JUMP_DURATION_MS
            })
            try {
              // 平仓事件上报（观测口径：batch=0 + burstThrough=true；常规揭示 burstThrough=false）
              deps.onReveal?.({ batch: 0, yields, ema: pullGapEma ?? -1, budget: batchBudget, jumps, burstThrough: true })
            } catch {
              // 观测钩子异常不反噬
            }
          }
          const inBurstThrough = t < burstThroughUntil
          const yieldDue = armed && batchSinceYield >= batchBudget
          // 自适应批额调整（每次到批额时按 EMA 重估——缩即时、回需连续快批）
          if (yieldDue && adaptive && pullGapEma !== null) {
            if (pullGapEma > BURST_REVEAL_CONSTANTS.ADAPTIVE_SHRINK_MS) {
              if (batchBudget > BURST_REVEAL_CONSTANTS.BATCH_MIN) {
                batchBudget -= 1
                growStreak = 0
                logger.info('F17 R6 burst reveal batch shrink', {
                  batchBudget,
                  ema: Math.round(pullGapEma * 10) / 10
                })
              }
            } else if (pullGapEma < BURST_REVEAL_CONSTANTS.ADAPTIVE_GROW_MS) {
              growStreak += 1
              if (
                growStreak >= BURST_REVEAL_CONSTANTS.ADAPTIVE_GROW_STREAK &&
                batchBudget < BURST_REVEAL_CONSTANTS.BATCH_MAX
              ) {
                batchBudget += 1
                growStreak = 0
                logger.info('F17 R6 burst reveal batch grow', { batchBudget, ema: Math.round(pullGapEma * 10) / 10 })
              }
            } else {
              growStreak = 0
            }
          }
          if (yieldDue && inBurstThrough) {
            // 平仓穿透：不等待、连发（下游合并 collapse）；批额视为已消费，不占 yield 配额
            batchSinceYield = 0
          } else if (yieldDue && yields < BURST_REVEAL_CONSTANTS.MAX_YIELDS_PER_STREAM) {
            const batch = batchSinceYield
            yields += 1
            batchSinceYield = 0
            skipNextGapSample = true
            try {
              deps.onReveal?.({ batch, yields, ema: pullGapEma ?? -1, budget: batchBudget, jumps, burstThrough: false })
            } catch {
              // 观测钩子异常不反噬
            }
            // 揭示 yield：跨帧边界——本批已交付消费（当前任务），下一段在下一帧
            // 交付 ⇒ 每批的 rAF 提交分属不同帧（React 18 任务内自动批处理边界）。
            await new Promise<void>((resolve) => {
              const timer = fallbackTimer(() => resolve(), BURST_REVEAL_CONSTANTS.REVEAL_FALLBACK_MS)
              try {
                raf(() => {
                  clearTimeout(timer)
                  resolve()
                })
              } catch {
                // rAF 不可用（极端）⇒ 兜底定时器路径
              }
            })
          } else if (yieldDue && yields >= BURST_REVEAL_CONSTANTS.MAX_YIELDS_PER_STREAM) {
            logger.warn('F17 R6 burst reveal yield cap reached; passing through', {
              yields,
              cap: BURST_REVEAL_CONSTANTS.MAX_YIELDS_PER_STREAM
            })
            batchSinceYield = 0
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
