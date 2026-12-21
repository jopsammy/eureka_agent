// hostRuntime 协议行为测试（G-2 seam：协议行为须真——zod decode/encode 真校验、
// 心跳真节奏（可控时钟，popper-sword 手法 4）、ack/fault-report/shutdown 真语义）。
// 假 port 为内存信道（非 mock 镜像实现：只承载收发，不含任何协议逻辑——协议校验
// 全部在被测 runtime 内真实执行）。
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { HEARTBEAT_INTERVAL_MS } from '../../shared/clocks'
import { PROTOCOL_VERSION } from '../../shared/protocol'
import { StubEngine } from '../engine/stubEngine'
import { HostRuntime, type HostPortLike } from '../hostRuntime'

class FakePort implements HostPortLike {
  readonly sent: unknown[] = []
  private readonly listeners: Record<'message' | 'close', Array<(arg?: unknown) => void>> = {
    message: [],
    close: []
  }
  on(event: 'close' | 'message', listener: (arg?: unknown) => void): void {
    this.listeners[event].push(listener)
  }
  postMessage(message: unknown): void {
    this.sent.push(message)
  }
  emitMessage(raw: unknown): void {
    for (const cb of this.listeners.message) cb(raw)
  }
  emitClose(): void {
    for (const cb of this.listeners.close) cb()
  }
}

const sentByType = (port: FakePort, type: string): Array<{ id: string; payload: never }> =>
  port.sent.filter((m) => (m as { type: string }).type === type) as Array<{ id: string; payload: never }>

function msg<T>(type: string, payload: T, id = `c-${type}-1`, version: string = PROTOCOL_VERSION) {
  return { version, type, id, payload }
}

describe('HostRuntime 协议行为（G-2 seam）', () => {
  let port: FakePort
  let engine: StubEngine
  let exitFn: ReturnType<typeof vi.fn>
  let runtime: HostRuntime

  beforeEach(() => {
    vi.useFakeTimers()
    port = new FakePort()
    engine = new StubEngine()
    exitFn = vi.fn()
    runtime = new HostRuntime(port, engine, {
      exit: exitFn as (code: number) => void,
      now: () => Date.now(),
      rssBytes: () => 40 * 1024 * 1024
    })
  })

  afterEach(() => {
    vi.useRealTimers()
  })

  it('start 后上报 engine-self-check（backend/ok/scanMs 三必填）', async () => {
    await runtime.start()
    const checks = sentByType(port, 'engine-self-check')
    expect(checks).toHaveLength(1)
    expect(checks[0].payload).toMatchObject({ backend: 'parcel-windows', ok: true })
    expect(typeof (checks[0].payload as { scanMs: number }).scanMs).toBe('number')
  })

  it('心跳按 HEARTBEAT_INTERVAL_MS 节奏发出，seq 0 起单调增，载荷携三对账面', async () => {
    await runtime.start()
    expect(sentByType(port, 'heartbeat')).toHaveLength(0)
    await vi.advanceTimersByTimeAsync(HEARTBEAT_INTERVAL_MS)
    await vi.advanceTimersByTimeAsync(HEARTBEAT_INTERVAL_MS)
    const hbs = sentByType(port, 'heartbeat')
    expect(hbs).toHaveLength(2)
    expect(hbs[0].payload).toMatchObject({ seq: 0, rssBytes: 40 * 1024 * 1024, watchedRoots: [], lastFrameSeq: 0 })
    expect((hbs[1].payload as { seq: number }).seq).toBe(1)
  })

  it('watch-roots → 引擎真实挂载 + ack(ackTo=id, ok=true)；心跳 watchedRoots 随之对账', async () => {
    await runtime.start()
    port.emitMessage(msg('watch-roots', { roots: ['d:/ws/a'] }))
    expect(engine.getWatchedRoots()).toEqual(['d:/ws/a'])
    const acks = sentByType(port, 'ack')
    expect(acks).toHaveLength(1)
    expect(acks[0].payload).toMatchObject({ ackTo: 'c-watch-roots-1', ok: true })
    await vi.advanceTimersByTimeAsync(HEARTBEAT_INTERVAL_MS)
    const hbs = sentByType(port, 'heartbeat')
    expect((hbs[0].payload as { watchedRoots: string[] }).watchedRoots).toEqual(['d:/ws/a'])
  })

  it('非法载荷/未知类型/版本不兼容 → fault-report(protocol-error) 三错误码，无静默丢弃', async () => {
    await runtime.start()
    port.emitMessage({ version: PROTOCOL_VERSION, type: 'watch-roots', id: 'x1', payload: { roots: [] } })
    port.emitMessage(msg('frobnicate', {}, 'x2'))
    port.emitMessage(msg('watch-roots', { roots: ['d:/ws/a'] }, 'x3', '2.0.0'))
    const faults = sentByType(port, 'fault-report')
    expect(faults).toHaveLength(3)
    const codes = faults.map((f) => (f.payload as { error: { code: string } }).error.code)
    expect(codes).toEqual([
      'IDE_PANEL_HOST_INVALID_PAYLOAD',
      'IDE_PANEL_HOST_UNKNOWN_TYPE',
      'IDE_PANEL_HOST_VERSION_INCOMPATIBLE'
    ])
    // 三非法消息均未产生 ack
    expect(sentByType(port, 'ack')).toHaveLength(0)
  })

  it('方向违例（子→主类型到达 host）→ fault-report(protocol-error)，不执行', async () => {
    await runtime.start()
    port.emitMessage(
      msg('heartbeat', { seq: 0, rssBytes: 1, watchedRoots: [], lastFrameSeq: 0 }, 'x-dir')
    )
    const faults = sentByType(port, 'fault-report')
    expect(faults).toHaveLength(1)
    expect((faults[0].payload as { error: { code: string } }).error.code).toBe(
      'IDE_PANEL_HOST_INVALID_PAYLOAD'
    )
  })

  it('config 整体重发：ack + 心跳周期按下发值重排（幂等覆盖语义）', async () => {
    await runtime.start()
    port.emitMessage(msg('config', { heartbeatIntervalMs: 500 }, 'c-cfg-1'))
    expect(sentByType(port, 'ack')[0].payload).toMatchObject({ ackTo: 'c-cfg-1', ok: true })
    await vi.advanceTimersByTimeAsync(1000)
    // 500ms 周期 → 1000ms 内 2 拍
    expect(sentByType(port, 'heartbeat')).toHaveLength(2)
  })

  it('引擎帧 → frame-batch（seq 0 起单调增 + emittedAtMs 打点）', async () => {
    const emitting = new StubEngine({ emitFrameOnWatch: true })
    runtime = new HostRuntime(port, emitting, { exit: exitFn as (code: number) => void })
    await runtime.start()
    port.emitMessage(msg('watch-roots', { roots: ['d:/ws/a'] }, 'c-w1'))
    port.emitMessage(msg('watch-roots', { roots: ['d:/ws/b'] }, 'c-w2'))
    const batches = sentByType(port, 'frame-batch')
    expect(batches).toHaveLength(2)
    expect(batches[0].payload).toMatchObject({ seq: 0 })
    expect(batches[1].payload).toMatchObject({ seq: 1 })
    expect(typeof (batches[0].payload as { emittedAtMs: number }).emittedAtMs).toBe('number')
  })

  it('shutdown → ack 先行 → engine.close()（unwatchAll）→ exit(0)（graceMs 内优雅路径）', async () => {
    await runtime.start()
    port.emitMessage(msg('watch-roots', { roots: ['d:/ws/a'] }, 'c-w1'))
    const closeSpy = vi.spyOn(engine, 'close')
    port.emitMessage(msg('shutdown', { graceMs: 2000 }, 'c-sd-1'))
    const acks = sentByType(port, 'ack')
    expect(acks[acks.length - 1].payload).toMatchObject({ ackTo: 'c-sd-1', ok: true })
    await vi.advanceTimersByTimeAsync(0)
    expect(closeSpy).toHaveBeenCalledTimes(1)
    expect(engine.getWatchedRoots()).toEqual([])
    expect(exitFn).toHaveBeenCalledWith(0)
  })

  it("parentPort 'close' → 自退 exit(0)（增强B P-4 第二保险）", async () => {
    await runtime.start()
    port.emitClose()
    await vi.advanceTimersByTimeAsync(0)
    expect(exitFn).toHaveBeenCalledWith(0)
  })

  it('看门狗失效注入（heartbeatSilenceAfterMs）：到时心跳停发（事件循环仍活）', async () => {
    runtime = new HostRuntime(port, engine, {
      exit: exitFn as (code: number) => void,
      rssBytes: () => 1024
    })
    runtime.setHeartbeatSilenceAfterMs(HEARTBEAT_INTERVAL_MS * 2)
    await runtime.start()
    await vi.advanceTimersByTimeAsync(HEARTBEAT_INTERVAL_MS * 2)
    const before = sentByType(port, 'heartbeat').length
    expect(before).toBe(2)
    expect(runtime.heartbeatSilencedAtMs).toBeTypeOf('number')
    await vi.advanceTimersByTimeAsync(HEARTBEAT_INTERVAL_MS * 4)
    expect(sentByType(port, 'heartbeat')).toHaveLength(before) // 冻结不再增长
  })

  it('Electron MessageEvent 包装剥壳（探针红证据回归件：{data,ports} 形态正常解码）', async () => {
    await runtime.start()
    // Electron parentPort 'message' 真实载荷形态（G-2 探针 A 红证据）。
    port.emitMessage({ data: msg('watch-roots', { roots: ['d:/ws/a'] }, 'c-me-1'), ports: [] })
    expect(engine.getWatchedRoots()).toEqual(['d:/ws/a'])
    const acks = sentByType(port, 'ack')
    expect(acks[0].payload).toMatchObject({ ackTo: 'c-me-1', ok: true })
    expect(sentByType(port, 'fault-report')).toHaveLength(0)
  })

  it('recover-request → ack + recover-report 零补帧闭合（G-2 占位语义）', async () => {
    await runtime.start()
    port.emitMessage(msg('recover-request', { sinceSeq: 7, mirror: [] }, 'c-rr-1'))
    const reports = sentByType(port, 'recover-report')
    expect(reports).toHaveLength(1)
    expect(reports[0].payload).toMatchObject({ fromSeq: 8, toSeq: 8, replayedFrames: 0 })
  })
})
