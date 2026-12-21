// hostRuntime × HostPipeline 接线测试（G-5）：runtime 装配真管线后——
// 帧通路走 debounce→guard→emitter（H1）、seed/expectWrite 承接（H2）、
// recover 真重放（H5/D4）、N-1 溢出即时复验、watchRoots → roots 同步。
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { normalizePath } from '../../shared/pathNorm'
import type { FsEventFrame } from '../../shared/protocol'
import { PROTOCOL_VERSION } from '../../shared/protocol'
import type { ConfigPayload } from '../../shared/protocol'
import type { EngineAdapter, EngineSelfCheckResult } from '../engine/engineAdapter'
import { HostRuntime, createHostRuntimeFromEnv, type HostPortLike } from '../hostRuntime'

class FakePort implements HostPortLike {
  readonly sent: unknown[] = []
  private readonly listeners: Record<'message' | 'close', Array<(arg?: unknown) => void>> = { message: [], close: [] }
  on(event: 'close' | 'message', listener: (arg?: unknown) => void): void {
    this.listeners[event].push(listener)
  }
  postMessage(message: unknown): void {
    this.sent.push(message)
  }
  emitMessage(raw: unknown): void {
    for (const cb of this.listeners.message) cb(raw)
  }
  byType(type: string) {
    return this.sent.filter((m) => (m as { type: string }).type === type) as Array<{ payload: never }>
  }
  frames() {
    const out: Array<Record<string, unknown>> = []
    for (const m of this.byType('frame-batch')) {
      out.push(...(m.payload as unknown as { frames: Array<Record<string, unknown>> }).frames)
    }
    return out
  }
}

/** 最小真引擎假身（仅承载 onFrames 出口与 roots 记账，协议校验全在被测侧）。 */
class TestEngine implements EngineAdapter {
  private listener: ((frames: FsEventFrame[]) => void) | null = null
  private roots: string[] = []
  async start(_c: Required<ConfigPayload>): Promise<EngineSelfCheckResult> {
    return { backend: 'parcel-windows', ok: true, scanMs: 0 }
  }
  watchRoots(roots: string[]): void {
    for (const r of roots) if (!this.roots.includes(r)) this.roots.push(r)
  }
  unwatchRoots(roots: string[]): void {
    this.roots = this.roots.filter((r) => !roots.includes(r))
  }
  getWatchedRoots(): string[] {
    return [...this.roots]
  }
  onFrames(l: (frames: FsEventFrame[]) => void): void {
    this.listener = l
  }
  async close(): Promise<void> {
    this.roots = []
  }
  emit(frames: FsEventFrame[]): void {
    this.listener?.(frames)
  }
}

const sleep = (ms: number) => new Promise((res) => setTimeout(res, ms))
async function waitFor(cond: () => boolean, timeoutMs = 2000, stepMs = 10): Promise<void> {
  const t0 = Date.now()
  while (!cond()) {
    if (Date.now() - t0 > timeoutMs) throw new Error('waitFor 超时')
    await sleep(stepMs)
  }
}

function msg(type: string, payload: unknown, id = `c-${type}`) {
  return { version: PROTOCOL_VERSION, type, id, payload }
}

describe('HostRuntime × HostPipeline 接线（G-5）', () => {
  let dir: string
  let port: FakePort
  let engine: TestEngine
  let runtime: HostRuntime

  beforeEach(() => {
    dir = mkdtempSync(join(tmpdir(), 'g5-rt-'))
    port = new FakePort()
    engine = new TestEngine()
    runtime = new HostRuntime(port, engine, {
      exit: vi.fn() as (code: number) => void,
      enablePipeline: true,
      pipeline: { debounceMs: 20, revalidateIntervalMs: 30, mirrorIntervalMs: 3_600_000 }
    })
  })
  afterEach(() => {
    runtime.observedPipeline?.dispose()
    rmSync(dir, { recursive: true, force: true })
  })

  it('enablePipeline=true → 装配真管线；watchRoots 同步 roots（幂等）', async () => {
    await runtime.start()
    expect(runtime.observedPipeline).not.toBeNull()
    port.emitMessage(msg('watch-roots', { roots: [dir] }))
    expect(runtime.observedPipeline!.getRoots()).toEqual([dir.replace(/\\/g, '/').toLowerCase()])
    expect(engine.getWatchedRoots()).toEqual([dir])
  })

  it('H1：engine 帧 →（runtime 路由）debounce→guard→emitter；未变文件零帧', async () => {
    await runtime.start()
    port.emitMessage(msg('watch-roots', { roots: [dir] }))
    const file = join(dir, 'a.txt')
    writeFileSync(file, 'v1')
    port.emitMessage(msg('seed-fingerprint', { path: file }, 'c-seed'))
    await sleep(40) // 等 seed 异步落定

    engine.emit([{ root: dir, path: file, kind: 'change' }])
    await sleep(80)
    expect(port.frames()).toHaveLength(0) // 未变 → Guard 吸收

    writeFileSync(file, 'v2-external-longer')
    engine.emit([{ root: dir, path: file, kind: 'change' }])
    await waitFor(() => port.frames().length > 0)
    expect(port.frames()[0]).toMatchObject({ root: normalizePath(dir), path: normalizePath(file), kind: 'change' })
    expect(runtime.observedPipeline!.guard.getReloadCount(file)).toBe(1)
  })

  it('H2：seed-fingerprint → guard 基线 + 兴趣集（pipeline.ops 真身）', async () => {
    await runtime.start()
    const file = join(dir, 'seed.txt')
    writeFileSync(file, 'v1')
    port.emitMessage(msg('seed-fingerprint', { path: file }, 'c-seed-1'))
    await sleep(40)
    expect(runtime.observedPipeline!.getInterest()).toEqual([file.replace(/\\/g, '/').toLowerCase()])
    // ack 已回（协议层受理）
    expect(port.byType('ack').some((a) => (a.payload as unknown as { ackTo: string }).ackTo === 'c-seed-1')).toBe(true)
  })

  it('D4/H5：recover-request → 差异补帧 + recover-report（replayedFrames>0）', async () => {
    await runtime.start()
    port.emitMessage(msg('watch-roots', { roots: [dir] }))
    const file = join(dir, 'changed.txt')
    writeFileSync(file, 'changed-v2-content')
    // 陈旧镜像（大小不符）→ recover 应补 1 帧
    const mirror = [{ path: file.replace(/\\/g, '/').toLowerCase(), mtimeMs: 1, size: 1 }]
    port.emitMessage(msg('recover-request', { sinceSeq: 5, mirror }, 'c-rec-1'))
    await waitFor(() => port.byType('recover-report').length > 0)
    const report = port.byType('recover-report')[0].payload as unknown as {
      fromSeq: number
      replayedFrames: number
    }
    expect(report.fromSeq).toBe(6)
    expect(report.replayedFrames).toBe(1)
    expect(port.frames()).toHaveLength(1)
  })

  it('N-1：engine-overflow 故障 → 即时全量复验出真帧（复用周期同一实现）', async () => {
    await runtime.start()
    port.emitMessage(msg('watch-roots', { roots: [dir] }))
    const file = join(dir, 'overflow.txt')
    writeFileSync(file, 'v1')
    port.emitMessage(msg('seed-fingerprint', { path: file }, 'c-seed-ov'))
    await sleep(40)
    writeFileSync(file, 'v2-after-overflow')

    runtime.reportEngineFault({ kind: 'engine-overflow', detail: 'Buffer overflow 测试注入' })
    await waitFor(() => port.frames().length > 0)
    expect(port.frames()[0]).toMatchObject({ root: normalizePath(dir), path: normalizePath(file), kind: 'change' })
    // fault-report 同时已上报
    expect(port.byType('fault-report')).toHaveLength(1)
  })

  it('recover-request 未装配 pipeline（enablePipeline=false）→ G-2 零补帧占位语义保持', async () => {
    const p2 = new FakePort()
    const rt2 = new HostRuntime(p2, new TestEngine(), { exit: vi.fn() as (code: number) => void })
    await rt2.start()
    p2.emitMessage(msg('recover-request', { sinceSeq: 7, mirror: [] }, 'c-rec-2'))
    const report = p2.byType('recover-report')[0].payload as unknown as { fromSeq: number; toSeq: number; replayedFrames: number }
    expect(report).toMatchObject({ fromSeq: 8, toSeq: 8, replayedFrames: 0 })
    expect(rt2.observedPipeline).toBeNull()
  })

  // GN-004 G-5 观察项 OV-2：工厂缺省装配断言（生产装配路径的显式防线）。
  it('createHostRuntimeFromEnv 缺省 → enablePipeline 生效（observedPipeline 非 null）', () => {
    const prev = process.env.WATCHER_HOST_ENGINE
    process.env.WATCHER_HOST_ENGINE = 'stub' // 避开原生 parcel 引擎，仅验装配开关
    try {
      const p3 = new FakePort()
      const rt3 = createHostRuntimeFromEnv(p3, { exit: vi.fn() as (code: number) => void })
      expect(rt3.observedPipeline).not.toBeNull()
      rt3.observedPipeline?.dispose()
    } finally {
      if (prev === undefined) delete process.env.WATCHER_HOST_ENGINE
      else process.env.WATCHER_HOST_ENGINE = prev
    }
  })
})
