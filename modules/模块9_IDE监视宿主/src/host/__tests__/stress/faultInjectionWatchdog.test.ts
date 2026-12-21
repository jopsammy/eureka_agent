// G-6a 故障注入族·看门狗失效（6a-3 ③）——可控时钟（手法 #4），in-process 形态。
//
// 注入：HostRuntime 探针档位 heartbeatSilenceAfterMs（= 生产 env
// WATCHER_HOST_HEARTBEAT_SILENCE_AFTER_MS 的注入面）——到时停发心跳，引擎帧流
// 继续 = 「活着但不报心跳」形态（hostRuntime.ts 头注 §看门狗失效注入）。
//
// 三用例：
// 红：失效注入后若无人干预，心跳在 3×判挂窗内持续缺席（看门狗侧必判挂的实证——
//     失效真实存在，非「没断言到」）；
// 绿：复位路径（清探针 + config 重发 = 运行期配置整体重发幂等语义）→ noteHealthy
//     正向复位断言（G-2 GN-004 审查建议）：心跳按节奏恢复 + seq 续增不归零 +
//     载荷三对账面合法 + 帧流账面 lastFrameSeq 推进——复位 ≠「没死」，而是健康
//     信号的正向恢复；
// 对照：失效期间引擎帧流正常（StubEngine 周期帧）= 「活着」的行为证据与「心跳
//     静默」并存，二者可分离观测（看门狗判挂不误判活进程的前提是心跳通道专属）。
//
// 时钟纪律：全程 vi.useFakeTimers（零真实 sleep，零概率）；advanceTimersByTimeAsync
// 推进到精确时点。心跳周期 config 到 500ms（契约下限），判挂窗等比 = 1500ms。
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { HEARTBEAT_INTERVAL_MS } from '../../../shared/clocks'
import { PROTOCOL_VERSION } from '../../../shared/protocol'
import { StubEngine } from '../../engine/stubEngine'
import { HostRuntime, type HostPortLike } from '../../hostRuntime'

class FakePort implements HostPortLike {
  readonly sent: Array<{ type: string; payload: Record<string, never> }> = []
  private readonly listeners: Record<'message' | 'close', Array<(arg?: unknown) => void>> = {
    message: [],
    close: []
  }
  on(event: 'close' | 'message', listener: (arg?: unknown) => void): void {
    this.listeners[event].push(listener)
  }
  postMessage(message: unknown): void {
    this.sent.push(message as { type: string; payload: Record<string, never> })
  }
  emitMessage(raw: unknown): void {
    for (const cb of this.listeners.message) cb(raw)
  }
}

const byType = (port: FakePort, type: string) => port.sent.filter((m) => m.type === type)
const msg = (type: string, payload: unknown, id: string) => ({
  version: PROTOCOL_VERSION,
  type,
  id,
  payload
})

/** 测试档心跳周期（契约 ConfigPayload.heartbeatIntervalMs 下限 500ms）。 */
const HB_MS = 500
/** 判挂窗等比 = 3×测试档心跳周期（生产 6s=3×2000ms 的同构缩比）。 */
const HANG_WINDOW_MS = 3 * HB_MS

describe('6a-3 故障注入·看门狗失效（可控时钟）', () => {
  let port: FakePort
  let engine: StubEngine
  let runtime: HostRuntime

  beforeEach(() => {
    vi.useFakeTimers()
    port = new FakePort()
  })
  afterEach(() => {
    vi.useRealTimers()
  })

  it('红：心跳失效注入后无干预 → 3×判挂窗内心跳持续缺席（失效真实存在）', async () => {
    engine = new StubEngine()
    runtime = new HostRuntime(port, engine, { exit: () => undefined })
    // 探针注入面 = setHeartbeatSilenceAfterMs（生产 env 经 createHostRuntimeFromEnv
    // 同路径注入）；须在 start() 前挂（startHeartbeat 读一次档位）。
    runtime.setHeartbeatSilenceAfterMs(2 * HEARTBEAT_INTERVAL_MS) // 4s 后停发（先跑 2 个默认周期）
    const now0 = Date.now()
    await runtime.start()

    // 注入前：默认周期（2000ms）心跳正常 2 个
    await vi.advanceTimersByTimeAsync(HEARTBEAT_INTERVAL_MS)
    await vi.advanceTimersByTimeAsync(HEARTBEAT_INTERVAL_MS)
    expect(byType(port, 'heartbeat')).toHaveLength(2)

    // 注入生效（4s 点）→ 继续推进 3×判挂窗（默认档 6s）：心跳缺席
    await vi.advanceTimersByTimeAsync(2 * 3 * HEARTBEAT_INTERVAL_MS)
    const hbs = byType(port, 'heartbeat')
    expect(hbs).toHaveLength(2) // 冻结在 2，无新增
    // 注入生效时刻观测面（fake 时钟起点偏移 4000ms）
    expect(runtime.heartbeatSilencedAtMs).toBe(now0 + 2 * HEARTBEAT_INTERVAL_MS)
    console.log(
      `[6a-3③红] 心跳失效注入 @+4000ms 生效；推进 12s（2×判挂窗）heartbeat 冻结=2 ` +
        `silencedAt-now0=${runtime.heartbeatSilencedAtMs! - now0}（无干预则看门狗必判挂——失效真实存在）`
    )
  })

  it('绿：复位（清探针+config 重发）→ noteHealthy 正向复位断言', async () => {
    engine = new StubEngine({ periodicFrameMs: 250 })
    runtime = new HostRuntime(port, engine, { exit: () => undefined })
    runtime.setHeartbeatSilenceAfterMs(1500)
    await runtime.start()
    // config 提速心跳到 500ms（同时重挂 silence 计时：复位点 = 此刻 +1500ms）
    port.emitMessage(msg('config', { heartbeatIntervalMs: HB_MS }, 'wd-cfg-1'))
    await vi.advanceTimersByTimeAsync(2 * HB_MS)
    const beforeSilence = byType(port, 'heartbeat').length
    expect(beforeSilence).toBeGreaterThanOrEqual(2)

    // 失效生效：推进越过失效点（1500ms）后，判挂窗等比 1500ms 内心跳零增量；
    // 帧流继续（StubEngine 周期帧）= 「活着但不报心跳」形态成立。
    // （失效点与 hb tick 同刻触发顺序依赖注册序，不钉精确计数，钉「越点后零增量」。）
    await vi.advanceTimersByTimeAsync(1200) // 总 2200 > 1500 失效点
    const frozenHb = byType(port, 'heartbeat').length
    const framesAtFreeze = byType(port, 'frame-batch').length
    await vi.advanceTimersByTimeAsync(HANG_WINDOW_MS)
    expect(byType(port, 'heartbeat').length).toBe(frozenHb) // 判挂窗内零增量
    expect(byType(port, 'frame-batch').length).toBeGreaterThan(framesAtFreeze) // 帧流继续
    console.log(
      `[6a-3③绿·失效期] heartbeat 冻结=${frozenHb}（判挂窗 ${HANG_WINDOW_MS}ms 零增量）` +
        ` frame-batch ${framesAtFreeze}→${byType(port, 'frame-batch').length}（帧流继续 = 活着的行为证据）`
    )

    // 复位：清探针 + config 重发（幂等覆盖语义，startHeartbeat 重跑）
    runtime.setHeartbeatSilenceAfterMs(undefined)
    port.emitMessage(msg('config', { heartbeatIntervalMs: HB_MS }, 'wd-cfg-2'))

    // noteHealthy 正向复位断言（GN-004 G-2 建议）：健康信号按节奏正向恢复
    await vi.advanceTimersByTimeAsync(HB_MS)
    await vi.advanceTimersByTimeAsync(HB_MS)
    await vi.advanceTimersByTimeAsync(HB_MS)
    const hbs = byType(port, 'heartbeat')
    const resumed = hbs.slice(frozenHb)
    expect(resumed.length).toBeGreaterThanOrEqual(3) // 复位后 3 周期按节奏发出
    // seq 续增不归零（生命周期内单调：schema HeartbeatPayload.seq 语义）
    const seqs = resumed.map((m) => (m.payload as unknown as { seq: number }).seq)
    expect(seqs).toEqual([...seqs].sort((a, b) => a - b))
    expect(seqs[0]).toBe((hbs[frozenHb - 1].payload as unknown as { seq: number }).seq + 1)
    // 载荷三对账面合法 + 帧流账面推进（lastFrameSeq 反映周期帧已入账）
    const last = resumed[resumed.length - 1].payload as unknown as {
      rssBytes: number
      watchedRoots: string[]
      lastFrameSeq: number
    }
    expect(last.rssBytes).toBeGreaterThanOrEqual(0)
    expect(Array.isArray(last.watchedRoots)).toBe(true)
    expect(last.lastFrameSeq).toBeGreaterThan(0)
    console.log(
      `[6a-3③绿·noteHealthy] 复位后 heartbeat +${resumed.length} seq=${seqs.join(',')} 续增不归零；` +
        `lastFrameSeq=${last.lastFrameSeq}>0（健康信号正向复位，非仅「没死」）`
    )
  })

  it('对照：失效期心跳通道与帧通道可分离观测（判挂不误判活帧流的前提）', async () => {
    engine = new StubEngine({ periodicFrameMs: 100 })
    runtime = new HostRuntime(port, engine, { exit: () => undefined })
    runtime.setHeartbeatSilenceAfterMs(1000)
    await runtime.start()
    port.emitMessage(msg('config', { heartbeatIntervalMs: HB_MS }, 'wd-cfg-3'))

    // 失效前：心跳与帧都在
    await vi.advanceTimersByTimeAsync(2 * HB_MS)
    const hbBefore = byType(port, 'heartbeat').length
    const frBefore = byType(port, 'frame-batch').length
    expect(hbBefore).toBeGreaterThanOrEqual(1)
    expect(frBefore).toBeGreaterThan(0)

    // 失效后 2 周期：心跳冻结，帧流增量 > 0（两通道独立）
    await vi.advanceTimersByTimeAsync(2 * HB_MS + 500)
    const hbAfter = byType(port, 'heartbeat').length
    const frAfter = byType(port, 'frame-batch').length
    expect(hbAfter).toBe(hbBefore)
    expect(frAfter).toBeGreaterThan(frBefore)
    console.log(
      `[6a-3③对照] 失效期：heartbeat ${hbBefore}→${hbAfter}（冻结），frame-batch ${frBefore}→${frAfter}（继续）`
    )
  })
})
