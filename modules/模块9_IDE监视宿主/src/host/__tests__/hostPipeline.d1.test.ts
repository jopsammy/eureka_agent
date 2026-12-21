// D-1 断流差分对照（红/绿两态）——G-5 核心证据（增强B §B1.4 / 增强A B4）。
//
// 形态：模块9 host 级集成测试——真实临时目录 + 真 FileViewGuard + 真
// InterestRevalidator（经 HostPipeline 装配，D-2 同一 Guard）。
// 同一磁盘改动剧本跑两遍：
//   ① 红：复验未启动（等价「杀引擎断流 + 无复验」）→ 磁盘改动无事件到达 →
//      Guard 侧状态陈旧，持续超过 T+δ（无帧、reloadCount 不增）；
//   ② 绿：复验运行 → 同一改动在 ≤ T+δ 内被复验检出（reloaded=true）且走同一 Guard。
// 另附断流注入：引擎帧停发（不 push 任何 raw 事件）→ 磁盘改动 → 复验在 T+δ 内兜住。
//
// δ 取值与来源（显式）：
//   - 短周期档 T=200ms：δ=500ms。来源 = 复验 tick 与「改动发生时刻」的最坏相位差
//     （≤T=200ms，改在 tick 刚过后需等满一拍）+ stat/hash IO（G-1a 实测 per-path
//     ≤0.1ms，100 路径 ≤8ms）+ 测试事件循环/定时器调度余量。取 500ms 留足。
//   - 生产口径档 T=5000ms（clocks.REVALIDATE_INTERVAL_MS）：δ=1000ms。来源同上，
//     tick 相位差 ≤5000ms 已计入 T，δ 只覆盖 IO+调度抖动，1000ms 为 20% 余量。
// 【生产等价论证】本文件实跑 T=5000ms 档（非仅短周期冒充）：收敛判据 ≤T+δ 在
//   真实 5s 周期下直接测量（见「绿·生产口径」用例），与短周期档共用同一
//   InterestRevalidator/FileViewGuard/revalidateOnce 代码路径——唯一变量是
//   intervalMs（构造参数）。短周期档仅用于快速回归，生产结论以 T=5000ms 档为据。
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { normalizePath } from '../../shared/pathNorm'
import { FrameEmitter } from '../pipeline/frameEmitter'
import { HostPipeline } from '../pipeline/hostPipeline'

class RecordsPort {
  readonly sent: Array<{ type: string; payload: never }> = []
  postMessage(message: unknown): void {
    this.sent.push(message as { type: string; payload: never })
  }
  frames() {
    const out: Array<Record<string, unknown>> = []
    for (const m of this.sent) {
      if (m.type !== 'frame-batch') continue
      out.push(...(m.payload as unknown as { frames: Array<Record<string, unknown>> }).frames)
    }
    return out
  }
}

const sleep = (ms: number) => new Promise((res) => setTimeout(res, ms))

async function waitFor(cond: () => boolean, timeoutMs: number, stepMs = 10): Promise<number> {
  const t0 = Date.now()
  while (!cond()) {
    if (Date.now() - t0 > timeoutMs) throw new Error(`waitFor 超时（${timeoutMs}ms）`)
    await sleep(stepMs)
  }
  return Date.now() - t0
}

describe('D-1 断流差分对照（红绿两态，G-5）', () => {
  let dir: string

  beforeEach(() => {
    dir = mkdtempSync(join(tmpdir(), 'g5-d1-'))
  })
  afterEach(() => {
    rmSync(dir, { recursive: true, force: true })
  })

  /** 同一剧本：seed 基线 → 断流（不 push 引擎帧）→ 外部改动。 */
  function makeScenario(intervalMs: number) {
    const port = new RecordsPort()
    const pipeline = new HostPipeline({
      emitter: new FrameEmitter(port),
      debounceMs: 20,
      revalidateIntervalMs: intervalMs
    })
    pipeline.noteRoots([dir])
    return { port, pipeline }
  }

  it('红：复验未启动（断流无复验）→ 磁盘改动无帧，Guard 侧陈旧持续超 T+δ', async () => {
    const T = 200
    const delta = 500
    const { port, pipeline } = makeScenario(T)
    const file = join(dir, 'stale.txt')
    writeFileSync(file, 'v1')
    await pipeline.ops.seedFingerprint(file) // 面板已打开（有基线）

    // 引擎帧停发（断流）；复验未启动（等价「杀引擎且无复验地板」）
    writeFileSync(file, 'v2-external-changed')

    const staleMs = T + delta + 200
    await sleep(staleMs) // 超过 T+δ 仍持续陈旧
    expect(port.frames()).toHaveLength(0) // 无事件到达 → 面板无帧
    expect(pipeline.guard.getReloadCount(file)).toBe(0) // Guard 从未 reload（状态陈旧）
    // D-1 红证据（实测输出）
    console.log(`[D-1红] T=${T} δ=${delta} 观测陈旧时长=${staleMs}ms(>T+δ) frames=0 reloadCount=0`)
    pipeline.dispose()
  })

  it('绿：复验运行 → 断流下同一改动 ≤ T+δ 被检出且走同一 Guard（D-2）', async () => {
    const T = 200
    const delta = 500
    const { port, pipeline } = makeScenario(T)
    const file = join(dir, 'converge.txt')
    writeFileSync(file, 'v1')
    await pipeline.ops.seedFingerprint(file)
    pipeline.start()

    writeFileSync(file, 'v2-external-changed')
    const elapsed = await waitFor(() => port.frames().length > 0, T + delta)

    expect(elapsed).toBeLessThanOrEqual(T + delta)
    const frames = port.frames()
    expect(frames).toHaveLength(1)
    expect(frames[0]).toMatchObject({ root: normalizePath(dir), path: normalizePath(file), kind: 'change' })
    expect(typeof frames[0].hash).toBe('string')
    // D-2：复验确实走了同一 Guard 实例（reloadCounts 增量观测面）
    expect(pipeline.guard.getReloadCount(file)).toBe(1)
    console.log(`[D-1绿] T=${T} δ=${delta} 收敛耗时=${elapsed}ms(≤T+δ=${T + delta}) reloadCount=1`)
    pipeline.stop()
    pipeline.dispose()
  })

  it('绿·生产口径：T=5000ms 真实周期下同一改动 ≤ T+δ 收敛（非短周期冒充）', async () => {
    const T = 5000
    const delta = 1000
    const { port, pipeline } = makeScenario(T)
    const file = join(dir, 'converge-prod.txt')
    writeFileSync(file, 'v1')
    await pipeline.ops.seedFingerprint(file)
    pipeline.start()

    writeFileSync(file, 'v2-external-changed')
    const elapsed = await waitFor(() => port.frames().length > 0, T + delta + 500)

    expect(elapsed).toBeLessThanOrEqual(T + delta)
    expect(pipeline.guard.getReloadCount(file)).toBe(1)
    expect(port.frames()[0]).toMatchObject({ root: normalizePath(dir), path: normalizePath(file), kind: 'change' })
    console.log(`[D-1绿·生产口径] T=${T} δ=${delta} 收敛耗时=${elapsed}ms(≤T+δ=${T + delta}) reloadCount=1`)
    pipeline.stop()
    pipeline.dispose()
  }, 12000)

  it('断流注入：引擎帧停发（不 push 任何 raw 事件）→ 复验在 T+δ 内兜住', async () => {
    const T = 200
    const delta = 500
    const { port, pipeline } = makeScenario(T)
    const file = join(dir, 'blackout.txt')
    writeFileSync(file, 'v1')
    await pipeline.ops.seedFingerprint(file)
    pipeline.start()

    // 显式「杀引擎」受控等价形态：本测试从不调用 onEngineFrames → 帧流全程断。
    writeFileSync(file, 'v2-during-blackout')
    const elapsed = await waitFor(() => port.frames().length > 0, T + delta)
    expect(elapsed).toBeLessThanOrEqual(T + delta)
    expect(port.frames()[0]).toMatchObject({ path: normalizePath(file), kind: 'change' })
    console.log(`[D-1断流注入] T=${T} δ=${delta} 无引擎帧下收敛耗时=${elapsed}ms(≤T+δ=${T + delta})`)
    pipeline.stop()
    pipeline.dispose()
  })
})
