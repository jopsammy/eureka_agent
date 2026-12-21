// F17 R6-B2-P3：A（分帧揭示）残留价值量化——单宏任务工作量边界（退役决策证据）。
// 手法：宏任务边界探测器（自续 setTimeout tick 链——微任务链不越过 tick，定时器越过）；
// 统计每个宏任务内被交付的 delta 数（= 单任务工作量近似）。
// 判据非恒真：B2 注入「同步 raf」（等价突变：yield 不跨宏任务）须无界（RED 对照）。
// 标定：批界 SEGMENTS_PER_REVEAL=5 + 首批启爆偏移（ARM=6）⇒ 上界 12（5+6+1 余量）。
import { describe, expect, it } from 'vitest'

import { withBurstReveal } from '../burstRevealScheduler'

const N = 60

const runBound = async (opts: { enabled: boolean; syncRaf?: boolean }): Promise<{ maxPerTick: number; total: number }> => {
  let tick = 0
  let running = true
  const bump = (): void => {
    if (!running) return
    tick += 1
    setTimeout(bump, 0)
  }
  setTimeout(bump, 0)

  const src = new ReadableStream<{ type: string }>({
    start(c) {
      for (let i = 0; i < N; i++) c.enqueue({ type: 'text-delta' })
      c.close()
    }
  })
  const stream = opts.enabled
    ? withBurstReveal(src, {
        enabled: () => true,
        now: () => 0, // 恒 0 时钟：全部快读 ⇒ 密度门立即起爆（与 f17r6 测试同法）
        raf: opts.syncRaf
          ? (cb) => {
              cb()
              return 0
            }
          : (cb) => {
              setTimeout(cb, 0)
              return 0
            }
      })
    : src

  const reader = stream.getReader()
  const perTick = new Map<number, number>()
  let total = 0
  for (;;) {
    const { done } = await reader.read()
    if (done) break
    perTick.set(tick, (perTick.get(tick) ?? 0) + 1)
    total += 1
  }
  running = false
  let maxPerTick = 0
  for (const v of perTick.values()) maxPerTick = Math.max(maxPerTick, v)
  return { maxPerTick, total }
}

describe('F17 R6-B2-P3 A 残留价值：单宏任务工作量边界', () => {
  it('B1 A 启用（跨宏任务 yield）⇒ 有界（每 tick ≤ 12 = 批界 5 + 启爆偏移 6 + 余量 1）', async () => {
    const r = await runBound({ enabled: true })
    expect(r.total).toBe(N)
    expect(r.maxPerTick, `maxPerTick=${r.maxPerTick}`).toBeLessThanOrEqual(12)
  })

  it('B2 RED 对照（同步 raf ⇒ yield 不跨宏任务）⇒ 无界（判据有鉴别力，非恒真）', async () => {
    const r = await runBound({ enabled: true, syncRaf: true })
    expect(r.maxPerTick, `maxPerTick=${r.maxPerTick}`).toBeGreaterThanOrEqual(30)
  })

  it('B3 退役态（A 关闭）⇒ 无界（残留价值 = 该边界本身；退役决策须以长任务面专项兜底）', async () => {
    const r = await runBound({ enabled: false })
    expect(r.total).toBe(N)
    expect(r.maxPerTick, `maxPerTick=${r.maxPerTick}`).toBeGreaterThanOrEqual(30)
  })
})
