/**
 * F17 R6-B2-P1（2026-10-07）：快车道显示道（双道解耦之显示道总线）。
 *
 * 定位：B2-P0 定案（`test_reports/f17_r4/d/r6/b2/p0/04_fastlane_attachment.md`）——
 * 接入点 = 「块内容已确定」点（`textCallbacks.onTextChunk` → `smartBlockUpdate` 边界）：
 * 投递内容 = 与 store 同源的投影后全量文本（零语义复制）；显示道**不等**状态道
 * 交付链（150ms 节流 / F2 凑批 / rAF 提交手交）。
 *
 * 语义（设计档 §3.1/§3.3）：
 *  - **帧合并**：同帧同块多次 publish 合并为一次投递（latest-wins）——显示节奏 =
 *    min(到达率, 帧率)；
 *  - **预算护栏**：单帧投递总耗时超 `FRAME_BUDGET_MS` ⇒ 进入降级窗（合并更激进：
 *    以降级间隔定时排程替代逐帧），**永不阻塞、永不反压**（publish 同步返回）；
 *  - **注册表**：Markdown 以 blockId 注册投递处理器；注册即追平（latest 保留）；
 *  - **清扫**：`clear(blockId)` 供终态/重置路径；订阅方在卸载时 unregister；
 *  - **恒等回退**：flag off ⇒ `publish` 不排程不投递（单道现状）。
 *
 * 消费方守卫（防回退）不在此层：订阅方（Markdown）以 `isStaleBehind` 判据
 * 跳过「落后于已显示文本」的投递（T-R2）。本模块只保证节拍与投递。
 *
 * 变更档：.trae/documents/20261007_模块0_F17R6B2P1快车道实施.md。
 */
import { isFastLaneEnabled } from '@renderer/utils/featureFlags'

export const FAST_LANE_CONSTANTS = {
  /**
   * 帧合并投递预算（ms/帧，跨块合计）。初值 = 4（B2-P0 定案初值）：
   * 依据 = 直写单次实测 0.1~1ms（St2c）+ 帧预算余量（16.7ms 的 ~1/4）；
   * 超限只降级不阻塞。完整标定留 P4（sanity 实测 + live 复算）。
   */
  FRAME_BUDGET_MS: 4,
  /** 降级窗时长（ms）：超预算后此窗内更激进合并（不逐帧投递）。 */
  DEGRADE_DURATION_MS: 200,
  /** 降级窗内的投递间隔（ms）——约 30fps 上限，保证不卡死。 */
  DEGRADE_INTERVAL_MS: 32,
  /**
   * 平仓滞后界（ms，F17 R6-B2-P2）：块首个待投递载荷起算，flush 时滞后超界 ⇒ 该次投递
   * 计为一次平仓（合并已按 latest-wins 一次性对齐最新、不丢内容——本界只做「有界」登记）。
   * 标定：底噪 = St2c/St2d 实测交付链最坏停顿 569ms（ZB27 r3）；界 = 2×569 ≈ 1200ms
   * （与 burstReveal JUMP_LAG_BOUND_MS=1200 同源同值，P4 复核）。
   */
  LAG_BOUND_MS: 1200
} as const

export interface FastLaneStats {
  /** publish 总次数（含被合并者） */
  publishes: number
  /** 实际投递次数（handler 调用；含注册追平） */
  deliveries: number
  /** 被帧合并吞并的 publish 次数（publishes - 非追平投递） */
  coalesced: number
  /** 超预算帧数 */
  budgetExceeded: number
  /** 降级窗内发生的投递帧数 */
  degradedFrames: number
  /** 单帧投递最大耗时（ms） */
  maxDeliveryMs: number
  /** 平仓次数（滞后超界仍完成投递的帧数；F17 R6-B2-P2） */
  laneJumps: number
  /** 最近一次平仓的滞后量（ms） */
  lastJumpLagMs: number
}

/**
 * 落后判定（T-R2 守卫纯函数）：`next` 是 `current` 的严格前缀 ⇒ next 落后
 * （显示已领先，不得回写）；非前缀（含更长/分叉/重置）不按落后处理。
 */
export const isStaleBehind = (current: string, next: string): boolean =>
  current.length > next.length && current.startsWith(next)

/**
 * 交付取舍守卫（T-R2 合成判据，F17 R6-B2-P2 自 Markdown 内联抽出为纯函数）：
 * - lane 投递：落后（前缀）⇒ 跳过（显示道自身乱序/历史帧）；
 * - store 投递：仅当显示道已接管（laneOwned）且落后 ⇒ 跳过（防 store 节奏回退直写）。
 */
export const shouldSkipDelivery = (
  current: string,
  next: string,
  laneOwned: boolean,
  src: 'store' | 'lane'
): boolean => (src === 'lane' || laneOwned) && isStaleBehind(current, next)

interface FastLaneTestConfig {
  now?: () => number
  raf?: (cb: () => void) => number
  schedule?: (cb: () => void, ms: number) => unknown
  enabled?: () => boolean
}

const handlers = new Map<string, (text: string) => void>()
/** 每个块的显示道最新值（注册追平/清扫用）。 */
const latest = new Map<string, string>()
/** 帧内待投递载荷（latest-wins）。 */
const pending = new Map<string, string>()
/** 首待投递时刻（平仓滞后界起算点；F17 R6-B2-P2）。 */
const pendingSince = new Map<string, number>()

let stats: FastLaneStats = {
  publishes: 0,
  deliveries: 0,
  coalesced: 0,
  budgetExceeded: 0,
  degradedFrames: 0,
  maxDeliveryMs: 0,
  laneJumps: 0,
  lastJumpLagMs: 0
}

let rafId: number | null = null
let degradedUntil = 0

let testConfig: FastLaneTestConfig | null = null
const now = (): number => testConfig?.now?.() ?? performance.now()
const raf = (cb: () => void): number =>
  testConfig?.raf ? testConfig.raf(cb) : requestAnimationFrame(cb)
const schedule = (cb: () => void, ms: number): unknown =>
  testConfig?.schedule ? testConfig.schedule(cb, ms) : setTimeout(cb, ms)
const enabled = (): boolean => testConfig?.enabled?.() ?? isFastLaneEnabled()

const flush = (): void => {
  rafId = null
  const entries = [...pending]
  pending.clear()
  if (entries.length === 0) return
  const wasDegraded = now() < degradedUntil
  const t0 = now()
  for (const [id, text] of entries) {
    const since = pendingSince.get(id)
    const handler = handlers.get(id)
    if (handler) {
      try {
        handler(text)
        stats.deliveries += 1
        // 平仓登记（F17 R6-B2-P2）：合并投递已一次性对齐最新；滞后超界 ⇒ 计数
        if (since !== undefined) {
          const lagMs = Math.round(now() - since)
          if (lagMs >= FAST_LANE_CONSTANTS.LAG_BOUND_MS) {
            stats.laneJumps += 1
            stats.lastJumpLagMs = lagMs
          }
        }
      } catch {
        // 订阅者异常不反噬（其余块照常投递）
      }
    }
    pendingSince.delete(id)
  }
  const dt = now() - t0
  if (dt > stats.maxDeliveryMs) stats.maxDeliveryMs = dt
  if (wasDegraded) stats.degradedFrames += 1
  if (dt > FAST_LANE_CONSTANTS.FRAME_BUDGET_MS) {
    stats.budgetExceeded += 1
    degradedUntil = now() + FAST_LANE_CONSTANTS.DEGRADE_DURATION_MS
  }
  ;(globalThis as { __f17_fastlane?: unknown }).__f17_fastlane = { ...stats }
}

export const fastLane = {
  /** 投递（到达即投；帧合并；flag off / 无订阅亦保留 latest 供追平）。 */
  publish(blockId: string, text: string): void {
    if (!enabled()) return
    stats.publishes += 1
    latest.set(blockId, text)
    pending.set(blockId, text)
    if (!pendingSince.has(blockId)) pendingSince.set(blockId, now()) // 平仓滞后界起算（首个待投递）
    if (rafId !== null) {
      stats.coalesced += 1
      return
    }
    // 降级窗：更激进合并（定时排程替代逐帧）；正常：rAF 帧合并
    if (now() < degradedUntil) {
      schedule(() => flush(), FAST_LANE_CONSTANTS.DEGRADE_INTERVAL_MS)
      rafId = -1 // 标记已排程（-1 = 定时路径；clear 由 flush 复位）
    } else {
      rafId = raf(() => flush())
    }
  },

  /** 注册块投递处理器；注册即追平（有 latest 时同步投递一次）。返回注销函数。 */
  register(blockId: string, handler: (text: string) => void): () => void {
    handlers.set(blockId, handler)
    if (enabled()) {
      const cur = latest.get(blockId)
      if (cur !== undefined) {
        try {
          handler(cur)
          stats.deliveries += 1
          ;(globalThis as { __f17_fastlane?: unknown }).__f17_fastlane = { ...stats }
        } catch {
          // 订阅者异常不反噬
        }
      }
    }
    return () => {
      if (handlers.get(blockId) === handler) handlers.delete(blockId)
    }
  },

  /** 清扫（终态/重置/卸载路径）：清除 pending 与 latest。 */
  clear(blockId: string): void {
    pending.delete(blockId)
    latest.delete(blockId)
    pendingSince.delete(blockId)
  },

  /** 块显示道最新值（无 = undefined；读取前 flush 用，F17 R6-B2-P2）。 */
  latest(blockId: string): string | undefined {
    return latest.get(blockId)
  },

  isActive(blockId: string): boolean {
    return latest.has(blockId)
  },

  stats(): FastLaneStats {
    return { ...stats }
  }
}

/** 测试钩子：注入时钟/调度/开关（传 null 恢复默认）。 */
export const __setFastLaneTestConfigForTest = (cfg: FastLaneTestConfig | null): void => {
  testConfig = cfg
}

/** 测试钩子：复位全部内部状态（含统计）。 */
export const __resetFastLaneForTest = (): void => {
  handlers.clear()
  latest.clear()
  pending.clear()
  pendingSince.clear()
  stats = {
    publishes: 0,
    deliveries: 0,
    coalesced: 0,
    budgetExceeded: 0,
    degradedFrames: 0,
    maxDeliveryMs: 0,
    laneJumps: 0,
    lastJumpLagMs: 0
  }
  rafId = null
  degradedUntil = 0
  testConfig = null
}
