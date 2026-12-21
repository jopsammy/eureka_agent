// hostPipeline 全链集成测试（G-5；H1-H6）。
// 形态：真实临时目录 + 真 FileViewGuard + 真 InterestRevalidator + 真 FrameEmitter；
// 假 port 仅承载 postMessage 收集（emitter 内 encode 真校验，帧必须契约合规）。
// 覆盖：H1 全链（raw→debounce→guard→emitter）/ unlink 直出 / H2 ops 语义 /
// H3 复验接线（同一 Guard）/ H5 recover 差异补帧 / H6 镜像快照 / N-1 即时复验。
import { mkdtempSync, rmSync, unlinkSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import type { FingerprintEntry } from '../../shared/fingerprint'
import { normalizePath } from '../../shared/pathNorm'
import { FrameEmitter } from '../pipeline/frameEmitter'
import { HostPipeline } from '../pipeline/hostPipeline'

class RecordsPort {
  readonly sent: Array<{ type: string; payload: never }> = []
  postMessage(message: unknown): void {
    this.sent.push(message as { type: string; payload: never })
  }
  byType(type: string) {
    return this.sent.filter((m) => m.type === type)
  }
  frames() {
    const out: Array<Record<string, unknown>> = []
    for (const m of this.byType('frame-batch')) {
      const p = m.payload as unknown as { frames: Array<Record<string, unknown>> }
      out.push(...p.frames)
    }
    return out
  }
}

const sleep = (ms: number) => new Promise((res) => setTimeout(res, ms))

/** 轮询等待条件成立（防固定 sleep 抖动；上限兜底）。 */
async function waitFor(cond: () => boolean, timeoutMs = 2000, stepMs = 15): Promise<void> {
  const t0 = Date.now()
  while (!cond()) {
    if (Date.now() - t0 > timeoutMs) throw new Error('waitFor 超时')
    await sleep(stepMs)
  }
}

describe('HostPipeline 全链（G-5）', () => {
  let dir: string

  beforeEach(() => {
    dir = mkdtempSync(join(tmpdir(), 'g5-pipe-'))
  })
  afterEach(() => {
    rmSync(dir, { recursive: true, force: true })
  })

  it('H1：raw 事件 → debounce → guard → emitter（reloaded 才出帧，带 content/hash）', async () => {
    const port = new RecordsPort()
    const pipeline = new HostPipeline({ emitter: new FrameEmitter(port), debounceMs: 20 })
    pipeline.noteRoots([dir])
    const file = join(dir, 'a.txt')
    writeFileSync(file, 'v1')
    await pipeline.ops.seedFingerprint(file)

    // 外部改动（改变 size 保证闸门检出）；引擎 raw 事件（kind/root/path，无 content/hash）
    writeFileSync(file, 'v2-external-change')
    pipeline.onEngineFrames([{ root: dir, path: file, kind: 'change' }])
    await waitFor(() => port.frames().length > 0)

    const frames = port.frames()
    expect(frames).toHaveLength(1)
    expect(frames[0]).toMatchObject({ root: normalizePath(dir), path: normalizePath(file), kind: 'change' })
    expect(typeof frames[0].content).toBe('string')
    expect(typeof frames[0].hash).toBe('string')
    expect(pipeline.guard.getReloadCount(file)).toBe(1)
    pipeline.dispose()
  })

  it('H1：同指纹重复事件被 Guard 吸收（零重复帧）', async () => {
    const port = new RecordsPort()
    const pipeline = new HostPipeline({ emitter: new FrameEmitter(port), debounceMs: 20 })
    pipeline.noteRoots([dir])
    const file = join(dir, 'b.txt')
    writeFileSync(file, 'v1')
    await pipeline.ops.seedFingerprint(file)

    pipeline.onEngineFrames([{ root: dir, path: file, kind: 'change' }])
    await sleep(80) // flush 一轮，文件未变 → 零帧
    expect(port.frames()).toHaveLength(0)
    pipeline.dispose()
  })

  it('H1：unlink → guard.forget + 直接出 unlink 帧（无 content/hash）', async () => {
    const port = new RecordsPort()
    const pipeline = new HostPipeline({ emitter: new FrameEmitter(port), debounceMs: 20 })
    pipeline.noteRoots([dir])
    const file = join(dir, 'c.txt')
    writeFileSync(file, 'v1')
    await pipeline.ops.seedFingerprint(file)

    unlinkSync(file)
    pipeline.onEngineFrames([{ root: dir, path: file, kind: 'unlink' }])
    await waitFor(() => port.frames().length > 0)

    const frames = port.frames()
    expect(frames).toHaveLength(1)
    expect(frames[0]).toMatchObject({ root: normalizePath(dir), path: normalizePath(file), kind: 'unlink' })
    expect(frames[0].content).toBeUndefined()
    expect(frames[0].hash).toBeUndefined()
    pipeline.dispose()
  })

  it('H2：ops.seedFingerprint = guard 建基线 + revalidator 纳兴趣集（幂等）', async () => {
    const port = new RecordsPort()
    const pipeline = new HostPipeline({ emitter: new FrameEmitter(port), debounceMs: 20 })
    const file = join(dir, 'd.txt')
    writeFileSync(file, 'v1')
    await pipeline.ops.seedFingerprint(file)
    await pipeline.ops.seedFingerprint(file) // 幂等
    expect(pipeline.getInterest()).toEqual([file.replace(/\\/g, '/').toLowerCase()])
    // 兴趣集内路径已被 seed（unlink 后 forget 清计数，此处确认基线存在 → 外部改动可检出）
    writeFileSync(file, 'v2-longer')
    const diffs = await pipeline.revalidateNow()
    expect(diffs).toHaveLength(1)
    pipeline.dispose()
  })

  it('H2：ops.expectWrite = guard 预期写窗口（窗口内首事件被吸收，零重建）', async () => {
    const port = new RecordsPort()
    const pipeline = new HostPipeline({ emitter: new FrameEmitter(port), debounceMs: 20 })
    pipeline.noteRoots([dir])
    const file = join(dir, 'e.txt')
    writeFileSync(file, 'v1')
    await pipeline.ops.seedFingerprint(file)
    pipeline.ops.expectWrite(file)
    // 面板自身写盘（内容变）
    writeFileSync(file, 'v2-panel-saved')
    pipeline.onEngineFrames([{ root: dir, path: file, kind: 'change' }])
    await sleep(80)
    expect(port.frames()).toHaveLength(0) // 预期写吸收 → 零帧
    expect(pipeline.guard.getReloadCount(file)).toBe(0)
    pipeline.dispose()
  })

  it('H3：复验差异走同一 Guard（D-2），经同一 emitter 出真帧', async () => {
    const port = new RecordsPort()
    const pipeline = new HostPipeline({
      emitter: new FrameEmitter(port),
      debounceMs: 20,
      revalidateIntervalMs: 30
    })
    pipeline.noteRoots([dir])
    const file = join(dir, 'f.txt')
    writeFileSync(file, 'v1')
    await pipeline.ops.seedFingerprint(file)
    pipeline.start()

    writeFileSync(file, 'v2-external')
    await waitFor(() => port.frames().length > 0)

    expect(port.frames()[0]).toMatchObject({ root: normalizePath(dir), path: normalizePath(file), kind: 'change' })
    expect(typeof port.frames()[0].hash).toBe('string')
    // D-2：复验确实走了同一 Guard（reloadCounts 观测面）
    expect(pipeline.guard.getReloadCount(file)).toBe(1)
    pipeline.stop()
    pipeline.dispose()
  })

  it('H5：recover(mirror) 对 added/changed 产真帧、removed 产 unlink 帧', async () => {
    const port = new RecordsPort()
    const pipeline = new HostPipeline({ emitter: new FrameEmitter(port), debounceMs: 20 })
    pipeline.noteRoots([dir])
    const added = join(dir, 'added.txt')
    const changed = join(dir, 'changed.txt')
    const removed = join(dir, 'removed.txt')
    writeFileSync(added, 'new-content')
    writeFileSync(changed, 'changed-v2')
    // 兴趣集 = 面板打开文件（recover 扫描范围 = 镜像路径 ∪ 兴趣集，增强C §C1.1
    // 镜像 = 帧边带 fp 摘要（兴趣集范围）；见变更文档 D4 偏离登记）。
    await pipeline.ops.seedFingerprint(added)
    await pipeline.ops.seedFingerprint(changed)
    // mirror：陈旧快照——无 added、changed 大小不符、含已删除 removed
    const mirror: FingerprintEntry[] = [
      { path: normalizePath(changed), mtimeMs: 1, size: 5 },
      { path: normalizePath(removed), mtimeMs: 1, size: 5 }
    ]
    const { frames } = await pipeline.recover(mirror)
    const kinds = frames.map((f) => `${f.kind}:${f.path.split('/').pop()}`).sort()
    expect(kinds).toEqual(['add:added.txt', 'change:changed.txt', 'unlink:removed.txt'])
    pipeline.dispose()
  })

  it('H6：emitMirrorNow 上报 fingerprint-mirror（roots + stat-only entries）', async () => {
    const port = new RecordsPort()
    const pipeline = new HostPipeline({ emitter: new FrameEmitter(port), debounceMs: 20 })
    pipeline.noteRoots([dir])
    const file = join(dir, 'g.txt')
    writeFileSync(file, 'v1')
    await pipeline.ops.seedFingerprint(file)
    await pipeline.emitMirrorNow()

    const mirrors = port.byType('fingerprint-mirror')
    expect(mirrors).toHaveLength(1)
    const payload = mirrors[0].payload as unknown as { roots: string[]; entries: FingerprintEntry[] }
    expect(payload.roots).toEqual([dir.replace(/\\/g, '/').toLowerCase()])
    expect(payload.entries.length).toBeGreaterThanOrEqual(1)
    expect(payload.entries[0].hash).toBeUndefined() // stat-only（镜像不带 hash）
    pipeline.dispose()
  })

  it('N-1：revalidateNow 即时全量复验（溢出窗口兜底，复用周期同一实现）', async () => {
    const port = new RecordsPort()
    const pipeline = new HostPipeline({ emitter: new FrameEmitter(port), debounceMs: 20 })
    pipeline.noteRoots([dir])
    const file = join(dir, 'h.txt')
    writeFileSync(file, 'v1')
    await pipeline.ops.seedFingerprint(file)
    writeFileSync(file, 'v2-after-overflow')
    const diffs = await pipeline.revalidateNow()
    expect(diffs).toHaveLength(1)
    expect(diffs[0].result.reloaded).toBe(true)
    expect(port.frames()).toHaveLength(1)
    pipeline.dispose()
  })
})
