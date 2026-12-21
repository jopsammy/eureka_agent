// seqGapEmission.6a5.test.ts——G-6a 承接项「子→主 seq-gap 发射点」先红后绿。
//
// 背景（tasks.md L72 显式登记）：host_protocol@1.1.0 契约 16 型含 seq-gap
// （SeqGapPayload，public/schema/ide_panel/host_protocol.schema.json L230-244），
// cherry 侧 watcherHostClient 已真消费（收到即 resync），但模块9 子侧在 G-5 收口时
// 发射点缺席——G-5 设计档 §2.1 H4 原文：「引擎溢出时除 fault-report + resubscribe 外
// 追加 revalidateNow 并上报 seq-gap(cause='buffer-overflow')」（见
// 20260911_模块0_F7G5复验与对账接线.md）。本文件钉死该发射点。
//
// expected/actual 显式口径（G-5 设计档 §2.3，逐字执行）：
//   溢出丢的是事件内容非编号（frame seq 不跳号），故
//   expectedSeq = max(0, emitter.lastFrameSeq)   —— 最近已发连续基线
//   actualSeq   = max(0, emitter.lastFrameSeq+1) —— resubscribe 后补帧将发出的下一 seq
import { describe, expect, it, vi } from 'vitest'

import { decode, PROTOCOL_VERSION, type ConfigPayload, type FsEventFrame } from '../../../shared/protocol'
import type { EngineAdapter, EngineSelfCheckResult } from '../../engine/engineAdapter'
import { HostRuntime, type HostPortLike } from '../../hostRuntime'

class FakePort implements HostPortLike {
  readonly sent: unknown[] = []
  private readonly listeners: Record<'message' | 'close', Array<(arg?: unknown) => void>> = { message: [], close: [] }
  on(event: 'close' | 'message', listener: (arg?: unknown) => void): void {
    this.listeners[event].push(listener)
  }
  postMessage(message: unknown): void {
    this.sent.push(message)
  }
  byType(type: string): Array<{ payload: Record<string, unknown> }> {
    return this.sent.filter((m) => (m as { type: string }).type === type) as Array<{ payload: Record<string, unknown> }>
  }
}

/** 最小真引擎假身（hostRuntime.pipeline.test.ts TestEngine 同形）。 */
class TestEngine implements EngineAdapter {
  private listener: ((frames: FsEventFrame[]) => void) | null = null
  async start(_c: Required<ConfigPayload>): Promise<EngineSelfCheckResult> {
    return { backend: 'parcel-windows', ok: true, scanMs: 0 }
  }
  watchRoots(): void {}
  unwatchRoots(): void {}
  getWatchedRoots(): string[] {
    return []
  }
  onFrames(l: (frames: FsEventFrame[]) => void): void {
    this.listener = l
  }
  async close(): Promise<void> {}
  emit(frames: FsEventFrame[]): void {
    this.listener?.(frames)
  }
}

function makeRuntime(port: FakePort, engine: TestEngine, enablePipeline: boolean): HostRuntime {
  return new HostRuntime(port, engine, {
    exit: vi.fn() as (code: number) => void,
    enablePipeline,
    pipeline: { debounceMs: 20, revalidateIntervalMs: 3_600_000, mirrorIntervalMs: 3_600_000 }
  })
}

describe('子→主 seq-gap 发射点（G-6a 承接，tasks.md L72）', () => {
  it('engine-overflow → fault-report + seq-gap(buffer-overflow)，过契约 decode', async () => {
    const port = new FakePort()
    const runtime = makeRuntime(port, new TestEngine(), true)
    await runtime.start()

    runtime.reportEngineFault({ kind: 'engine-overflow', detail: 'Buffer overflow 注入' })

    const faults = port.byType('fault-report')
    expect(faults).toHaveLength(1)
    const gaps = port.byType('seq-gap')
    expect(gaps).toHaveLength(1)
    expect(gaps[0].payload.cause).toBe('buffer-overflow')
    // 无帧基线：lastFrameSeq=-1 → expected=0/actual=0（G-5 §2.3 max(0,·) 口径）
    expect(gaps[0].payload.expectedSeq).toBe(0)
    expect(gaps[0].payload.actualSeq).toBe(0)
    // 契约合规：发射出去的每条消息都必须能过 decode（host_protocol@1.1.0）
    for (const m of port.sent) expect(() => decode(m)).not.toThrow()
    runtime.observedPipeline?.dispose()
  })

  it('已发帧后溢出：expectedSeq=lastFrameSeq，actualSeq=lastFrameSeq+1（编号不跳、覆盖断档）', async () => {
    const port = new FakePort()
    const engine = new TestEngine()
    const runtime = makeRuntime(port, engine, false) // 直通形态：帧直达 emitter
    await runtime.start()

    engine.emit([{ root: 'd:/ws', path: 'd:/ws/a.txt', kind: 'add' }])
    expect(port.byType('frame-batch')).toHaveLength(1) // seq=0 已发

    runtime.reportEngineFault({ kind: 'engine-overflow', detail: 'Buffer overflow 注入' })
    const gaps = port.byType('seq-gap')
    expect(gaps).toHaveLength(1)
    expect(gaps[0].payload.expectedSeq).toBe(0)
    expect(gaps[0].payload.actualSeq).toBe(1)
    for (const m of port.sent) expect(() => decode(m)).not.toThrow()
  })

  it('callback-exception 不发 seq-gap（仅覆盖断档才发——fault-report 语义不混）', async () => {
    const port = new FakePort()
    const runtime = makeRuntime(port, new TestEngine(), true)
    await runtime.start()

    runtime.reportEngineFault({ kind: 'callback-exception', detail: 'S-B7 收编注入' })
    expect(port.byType('fault-report')).toHaveLength(1)
    expect(port.byType('seq-gap')).toHaveLength(0)
    runtime.observedPipeline?.dispose()
  })

  it('无 pipeline 直通形态（G-2/G-3a 路径）：engine-overflow 仍发 seq-gap（信号不依赖复验地板）', async () => {
    const port = new FakePort()
    const runtime = makeRuntime(port, new TestEngine(), false)
    await runtime.start()

    runtime.reportEngineFault({ kind: 'engine-overflow', detail: 'Buffer overflow 注入' })
    expect(port.byType('seq-gap')).toHaveLength(1)
    expect(port.byType('seq-gap')[0].payload.cause).toBe('buffer-overflow')
  })

  it('协议常量回归：PROTOCOL_VERSION 钉死 1.1.0（16 型契约面不变）', () => {
    expect(PROTOCOL_VERSION).toBe('1.1.0')
  })
})
