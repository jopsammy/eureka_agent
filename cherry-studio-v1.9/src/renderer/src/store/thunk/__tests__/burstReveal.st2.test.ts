// F17 R6-St2：平仓（catch-up / burst-through）确定性单测——假钟 + 手动帧驱动。
//
// 判别器：N 段 0 间隔连发（排队源 ⇒ 快读武装）；driver 以 8.33ms/帧推进假钟，
//   武装期揭示滞后累积 > JUMP_LAG_BOUND_MS(1200) ⇒ 穿透窗（跳过 yield 连发）⇒ jumps ≥1；
//   界：jumps ≤ JUMP_MAX_PER_STREAM；不丢内容：全量按序交付（ordered）。
// 红先证两跑制（F17_ST2_REDFIRST=1）：
//   RED  = 反事实断言「jumps === 0」（期望失败 ⇒ 捕获 AssertionError ⇒ 证判据有区分力）；
//   GREEN= 正向断言（jumps ≥1 且 ≤ MAX、全量按序、批额 ≤ BATCH_MAX）。
import { BURST_REVEAL_CONSTANTS, withBurstReveal } from '@renderer/services/messageStreaming/burstRevealScheduler'
import { describe, expect, it } from 'vitest'

const RED_RUN = typeof process !== 'undefined' && process.env?.F17_ST2_REDFIRST === '1'

interface DriveResult {
  delivered: number
  ordered: boolean
  jumps: number
  burstThroughSeen: boolean
  reveals: number
  maxBatch: number
  virtualMs: number
  completed: boolean
}

/**
 * 确定性驱动：源 = N 段排队 delta（同步 enqueue ⇒ read 即时解出 = 到达背压）；
 * 假钟 + 手动 rAF 队列；每轮驱动 t += frameMs 后 flush 帧回调。
 * frameMs=8.33（120Hz 名义帧）；N=800 时预平仓 pacing ≈ 160 批 × 帧 ⇒ 滞后必然越过 1200ms。
 */
const drive = async (n: number, frameMs = 8.33, maxTicks = 8000): Promise<DriveResult> => {
  let t = 0
  const rafQueue: Array<() => void> = []
  const reveals: Array<{ batch: number; jumps: number; burstThrough: boolean }> = []
  const src = new ReadableStream<{ type: string; seq: number }>({
    start(controller) {
      for (let i = 0; i < n; i++) {
        controller.enqueue({ type: 'text-delta', seq: i })
      }
      controller.close()
    }
  })
  const wrapped = withBurstReveal(src, {
    enabled: () => true,
    now: () => t,
    raf: (cb: () => void) => {
      rafQueue.push(cb)
      return rafQueue.length
    },
    fallbackTimer: (cb: () => void) => {
      rafQueue.push(cb)
      return 0 as unknown as ReturnType<typeof setTimeout>
    },
    onReveal: (i) => reveals.push({ batch: i.batch, jumps: i.jumps, burstThrough: i.burstThrough })
  })
  const rd = wrapped.getReader()
  const vals: number[] = []
  let completed = false
  const consumer = (async () => {
    for (;;) {
      const { value, done } = await rd.read()
      if (done) break
      vals.push((value as { seq: number }).seq)
    }
    completed = true
  })()
  let ticks = 0
  const timeline: Array<{ tick: number; t: number; delivered: number; reveals: number }> = []
  const macrotask = (): Promise<void> =>
    new Promise((resolve) => {
      if (typeof setImmediate === 'function') setImmediate(resolve)
      else setTimeout(resolve, 0)
    })
  while (!completed && ticks < maxTicks) {
    t += frameMs
    const q = rafQueue.splice(0)
    q.forEach((cb) => cb())
    // 宏任务全量排空：本 tick 内完成至下一个 yield 阻塞点（pull 链在同一虚拟时刻内解析
    // ⇒ readGap≈0 = 合法快读；微任务局部步进会让读取跨 tick 被误判慢读 ⇒ 提前 disarm）
    await macrotask()
    ticks++
    timeline.push({ tick: ticks, t: Math.round(t), delivered: vals.length, reveals: reveals.length })
  }
  await consumer.catch(() => {})
  const ordered = vals.length === n && vals.every((v, i) => v === i)
  const jumps = reveals.reduce((m, r) => Math.max(m, r.jumps), 0)
  const burstThroughSeen = reveals.some((r) => r.burstThrough)
  const maxBatch = reveals.reduce((m, r) => Math.max(m, r.batch), 0)
  void burstThroughSeen
  if (timeline.length && process.env?.F17_ST2_TL === '1') {
       
      console.log('timeline:', JSON.stringify(timeline.filter((_, i2) => i2 % 12 === 0 || (i2 > 130 && i2 < 160))))
    }
  return {
    delivered: vals.length,
    ordered,
    jumps,
    burstThroughSeen,
    reveals: reveals.filter((r) => !r.burstThrough).length,
    maxBatch,
    virtualMs: Math.round(t),
    completed
  }
}

describe('F17 R6-St2 平仓（catch-up）确定性单测', () => {
  it('G1 长洪峰（N=1600）⇒ 平仓触发且界内、全量按序不丢', async () => {
    const r = await drive(1600)
     
    console.log('G1 drive:', JSON.stringify(r))
    // 红先证 RED 侧：反事实「无平仓」断言——必须失败（否则判据无区分力）
    if (RED_RUN) {
      expect(r.jumps).toBe(0)
      return
    }
    expect(r.completed).toBe(true)
    expect(r.delivered).toBe(1600)
    expect(r.ordered).toBe(true) // 不丢内容（全量按序）
    expect(r.jumps).toBeGreaterThanOrEqual(1) // 平仓确实触发（承重）
    expect(r.jumps).toBeLessThanOrEqual(BURST_REVEAL_CONSTANTS.JUMP_MAX_PER_STREAM) // 有界
    expect(r.maxBatch).toBeLessThanOrEqual(BURST_REVEAL_CONSTANTS.BATCH_MAX) // 常规批额不越顶
  })

  it('G2 短洪峰（N=50）⇒ 无平仓（不误触发）且全量交付', async () => {
    const r = await drive(50)
    if (RED_RUN) {
      // RED 侧反事实：短洪峰「必有一次平仓」——必须失败
      expect(r.jumps).toBeGreaterThanOrEqual(1)
      return
    }
    expect(r.completed).toBe(true)
    expect(r.delivered).toBe(50)
    expect(r.ordered).toBe(true)
    expect(r.jumps).toBe(0) // 50 段 ≈ 10 批 < 1.2s 滞后 ⇒ 不应触发
  })

  it('G3 超长洪峰（N=3200）⇒ 平仓仍 ≤ 上限（界可靠性）', async () => {
    if (RED_RUN) return
    const r = await drive(3200)
    expect(r.completed).toBe(true)
    expect(r.delivered).toBe(3200)
    expect(r.ordered).toBe(true)
    expect(r.jumps).toBeGreaterThanOrEqual(1)
    expect(r.jumps).toBeLessThanOrEqual(BURST_REVEAL_CONSTANTS.JUMP_MAX_PER_STREAM)
  })
})
