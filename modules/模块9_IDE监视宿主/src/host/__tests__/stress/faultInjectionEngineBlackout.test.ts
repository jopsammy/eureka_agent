// G-6a 故障注入族·事件流断流——真杀引擎形态（6a-3 ④，G-5 D-1 的故障注入加强）。
//
// 与 D-1（hostPipeline.d1.test.ts）的形态差异（任务要求「真杀而非关闭开关」）：
// D-1 的断流 = 从不调用 onEngineFrames（开关等价形态）；本族 = 真 FsWatchAdapter
// 真 watch 真实临时目录、确认真引擎帧到达后 **engine.close() 真销毁 watcher**
// （物理断流），再注入磁盘改动。
//
// 红：杀引擎 + 复验停止 → 磁盘改动超 T+δ 零帧、Guard reloadCount 冻结（陈旧实证）；
// 绿：杀引擎 + 复验运行 → 同一改动 ≤ T+δ 经复验地板兜住出帧（D-2 同一 Guard）；
// noteHealthy：引擎死亡 ≠ 宿主死亡——杀引擎后心跳按节奏继续、watchedRoots 账面
// 随引擎侧清零（健康信号反映真实状态，正向复位语义 = 账面不撒谎）。
//
// 窗口标定（沿用 D-1 算式，出处 hostPipeline.d1.test.ts 头注）：
// - T=200ms（复验周期短周期档），δ=500ms：tick 相位差 ≤T 已计入 + stat/hash IO
//   （G-1a 实测 per-path ≤0.1ms）+ 事件循环/定时器调度余量 → 收敛断言 ≤700ms。
// - ENGINE_EVENT_TIMEOUT_MS = 5000：真 fs.watch 事件到达底噪（本族首跑实测回填；
//   首跑宽窗 5000ms = 引擎自检+挂载+事件回环的系统余量，非概率撞等——条件等待）。
// - HB_OBSERVE_MS = 1200：config 后心跳节奏 500ms（契约下限）×2 周期 + 200ms 余量。
//
// 基建缺陷登记（2026-09-12 复跑暴露，Guardrail ⑤ 单独归因，非产品缺陷）：
// engineBlackout_run_final 红臂 flake——快照 framesBefore 时 debouncer pending flush
// 未静置（根因与修复见 settleFrames 注释）；绿臂同步加固（防 leftover 帧稀释归因）。
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { normalizePath } from '../../../shared/pathNorm'
import { PROTOCOL_VERSION } from '../../../shared/protocol'
import { FsWatchAdapter } from '../../engine/fsWatchAdapter'
import { HostRuntime, type HostPortLike } from '../../hostRuntime'

const T = 200
const DELTA = 500
const ENGINE_EVENT_TIMEOUT_MS = 5000
const HB_OBSERVE_MS = 1200
/** 与 assemble() 的 pipeline.debounceMs 一致（静置窗算式的基数）。 */
const DEBOUNCE_MS = 20

class FakePort implements HostPortLike {
  readonly sent: Array<{ type: string; payload: Record<string, unknown> }> = []
  private readonly listeners: Record<'message' | 'close', Array<(arg?: unknown) => void>> = {
    message: [],
    close: []
  }
  on(event: 'close' | 'message', listener: (arg?: unknown) => void): void {
    this.listeners[event].push(listener)
  }
  postMessage(message: unknown): void {
    this.sent.push(message as { type: string; payload: Record<string, unknown> })
  }
  emitMessage(raw: unknown): void {
    for (const cb of this.listeners.message) cb(raw)
  }
}

const byType = (port: FakePort, type: string) => port.sent.filter((m) => m.type === type)
const framesOf = (port: FakePort) =>
  byType(port, 'frame-batch').flatMap(
    (m) => (m.payload as { frames: Array<Record<string, unknown>> }).frames
  )
const msg = (type: string, payload: unknown, id: string) => ({
  version: PROTOCOL_VERSION,
  type,
  id,
  payload
})

const sleep = (ms: number) => new Promise((res) => setTimeout(res, ms))

async function waitFor(cond: () => boolean, timeoutMs: number, stepMs = 10): Promise<number> {
  const t0 = Date.now()
  while (!cond()) {
    if (Date.now() - t0 > timeoutMs) throw new Error(`waitFor 超时（${timeoutMs}ms）`)
    await sleep(stepMs)
  }
  return Date.now() - t0
}

describe('6a-3 故障注入·事件流断流（真杀引擎）', () => {
  let dir: string
  let port: FakePort
  let engine: FsWatchAdapter
  let runtime: HostRuntime

  beforeEach(() => {
    dir = mkdtempSync(join(tmpdir(), 'g6a-blackout-'))
    port = new FakePort()
    engine = new FsWatchAdapter()
  })

  afterEach(async () => {
    await engine.close().catch(() => undefined)
    rmSync(dir, { recursive: true, force: true })
  })

  /** 装配真 runtime（enablePipeline 全链 + 短周期档），起心跳 500ms 节奏。 */
  async function assemble(): Promise<void> {
    runtime = new HostRuntime(port, engine, {
      exit: () => undefined,
      enablePipeline: true,
      pipeline: { debounceMs: 20, revalidateIntervalMs: T }
    })
    await runtime.start()
    port.emitMessage(msg('config', { heartbeatIntervalMs: 500 }, 'bo-cfg'))
    port.emitMessage(msg('watch-roots', { roots: [dir] }, 'bo-watch'))
    await waitFor(() => byType(port, 'ack').length >= 2, ENGINE_EVENT_TIMEOUT_MS)
  }

  /**
   * 确定性静置（基建修复登记：engineBlackout_run_final 红臂 flake 归因）。
   * 根因：fs.watch 对单次写可投递多个事件且间隔可 >debounceMs → 首个 flush 到达时
   * 后续事件的 flush 定时器仍 pending；若此刻快照 framesBefore，pending flush 在
   * 快照后落到账面 = 假「新帧」污染红臂零帧断言（非产品缺陷——事件均产生于 kill 前）。
   * 修复依据（结构性，非概率）：debouncer flush 定时器时长恰为 debounceMs，事件源
   * 在静置期间无新增 → 帧计数连续 3×debounceMs 无增长 ⇒ 无 pending flush（定时器
   * 语义确定性）。上限 ENGINE_EVENT_TIMEOUT_MS 兜底防死循环。
   */
  async function settleFrames(): Promise<number> {
    let prev = -1
    const t0 = Date.now()
    while (Date.now() - t0 < ENGINE_EVENT_TIMEOUT_MS) {
      const n = framesOf(port).length
      if (n === prev) return n
      prev = n
      await sleep(3 * DEBOUNCE_MS)
    }
    throw new Error('帧流静置超时')
  }

  it('红：杀引擎 + 复验停止 → 磁盘改动超 T+δ 零帧，Guard 陈旧（reloadCount 冻结）', async () => {
    await assemble()
    const file = join(dir, 'stale-after-kill.txt')
    writeFileSync(file, 'v1')
    port.emitMessage(msg('seed-fingerprint', { path: file }, 'bo-seed-r'))
    await waitFor(
      () => runtime.observedPipeline!.getInterest().includes(normalizePath(file)),
      ENGINE_EVENT_TIMEOUT_MS
    )

    // 确认真引擎帧链路通（v2 经 fs.watch → debouncer → guard → emitter）
    writeFileSync(file, 'v2-live')
    await waitFor(() => framesOf(port).length > 0, ENGINE_EVENT_TIMEOUT_MS)
    await settleFrames() // 静置后再快照，杜绝 pending flush 污染零帧断言
    const reloadBaseline = runtime.observedPipeline!.guard.getReloadCount(file)
    expect(reloadBaseline).toBeGreaterThanOrEqual(1) // 链路通证据（flush 次数不钉——写事件可多次投递）

    // 红注入：真杀引擎（watcher 物理销毁）+ 停复验（无兜底形态）
    await engine.close()
    runtime.observedPipeline!.stop()
    const framesBefore = framesOf(port).length

    writeFileSync(file, 'v3-after-engine-kill')
    const staleMs = T + DELTA + 200
    await sleep(staleMs)

    expect(framesOf(port)).toHaveLength(framesBefore) // 零新帧
    expect(runtime.observedPipeline!.guard.getReloadCount(file)).toBe(reloadBaseline) // 陈旧冻结
    console.log(
      `[6a-3④红] 真杀引擎+复验停止：陈旧 ${staleMs}ms(>T+δ=${T + DELTA}) 零新帧 ` +
        `reloadCount 冻结=${reloadBaseline}（D-1 红的真杀引擎形态复现）`
    )
  }, 30000)

  it('绿：杀引擎 + 复验运行 → ≤T+δ 复验地板兜住出帧（同一 Guard）；noteHealthy 心跳不撒谎', async () => {
    await assemble()
    const file = join(dir, 'survive-engine-kill.txt')
    writeFileSync(file, 'v1')
    port.emitMessage(msg('seed-fingerprint', { path: file }, 'bo-seed-g'))
    await waitFor(
      () => runtime.observedPipeline!.getInterest().includes(normalizePath(file)),
      ENGINE_EVENT_TIMEOUT_MS
    )

    // 确认链路通
    writeFileSync(file, 'v2-live')
    await waitFor(() => framesOf(port).length > 0, ENGINE_EVENT_TIMEOUT_MS)
    await settleFrames() // 静置后再快照，杜绝 pending flush 稀释「复验兜住」归因
    const reloadBaseline = runtime.observedPipeline!.guard.getReloadCount(file)
    expect(reloadBaseline).toBeGreaterThanOrEqual(1)

    // 绿注入：真杀引擎（复验地板保持运行）
    await engine.close()
    expect(engine.getWatchedRoots()).toHaveLength(0) // 引擎侧账面清零

    writeFileSync(file, 'v3-after-engine-kill')
    const framesBefore = framesOf(port).length
    const elapsed = await waitFor(() => framesOf(port).length > framesBefore, T + DELTA)

    expect(elapsed).toBeLessThanOrEqual(T + DELTA)
    const rescue = framesOf(port)[framesOf(port).length - 1]
    expect(rescue).toMatchObject({ path: normalizePath(file), kind: 'change' })
    // D-2：复验走同一 Guard（reloadCount 恰 +1 = 同源证据；断言与 waitFor 同步执行，
    // 下一复验 tick（T=200ms）不可能抢入——确定性）
    expect(runtime.observedPipeline!.guard.getReloadCount(file)).toBe(reloadBaseline + 1)
    console.log(
      `[6a-3④绿] 真杀引擎→复验兜住：收敛=${elapsed}ms(≤T+δ=${T + DELTA}) ` +
        `reloadCount=${reloadBaseline}→${reloadBaseline + 1}（同一 Guard）`
    )

    // noteHealthy：引擎死 ≠ 宿主死——心跳按节奏继续且 watchedRoots 账面 = []
    const hbBefore = byType(port, 'heartbeat').length
    await sleep(HB_OBSERVE_MS)
    const hbs = byType(port, 'heartbeat').slice(hbBefore)
    expect(hbs.length).toBeGreaterThanOrEqual(1)
    const lastHb = hbs[hbs.length - 1].payload as { watchedRoots: string[]; seq: number }
    expect(lastHb.watchedRoots).toEqual([])
    console.log(
      `[6a-3④绿·noteHealthy] 杀引擎后心跳 +${hbs.length}（seq=${lastHb.seq}），` +
        `watchedRoots=[] 账面不撒谎（宿主健康信号正向反映引擎真实状态）`
    )
  }, 30000)
})
