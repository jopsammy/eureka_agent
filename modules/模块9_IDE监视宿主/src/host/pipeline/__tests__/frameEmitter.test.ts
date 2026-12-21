// frameEmitter 测试（postMessage 唯一出口 + t3 打点 + 2MB 大帧分片机械化断言）。
import { describe, expect, it } from 'vitest'

import { FRAME_BATCH_MAX_BYTES } from '../../../shared/clocks'
import type { ProbeRecord } from '../../../shared/perfProbe'
import { createCountingProbe, createFullProbe } from '../../../shared/perfProbe'
import { HostProtocolError, type FsEventFrame, type HostMessage } from '../../../shared/protocol'
import { FrameEmitter, chunkFrames, type EmitterPortLike } from '../frameEmitter'

class FakePort implements EmitterPortLike {
  readonly sent: unknown[] = []
  postMessage(message: unknown): void {
    this.sent.push(message)
  }
}

const frame = (path: string, content?: string): FsEventFrame => ({
  root: 'd:/ws',
  path: `d:/ws/${path}`,
  kind: 'change',
  ...(content !== undefined ? { content, hash: 'h-' + path } : {})
})

const batches = (port: FakePort) =>
  port.sent
    .filter((m) => (m as HostMessage).type === 'frame-batch')
    .map((m) => (m as Extract<HostMessage, { type: 'frame-batch' }>).payload)

describe('FrameEmitter（postMessage 唯一出口 + 分片策略）', () => {
  it('小帧批：单批发出，seq 0 起单调增，emittedAtMs 打点', () => {
    const port = new FakePort()
    const em = new FrameEmitter(port)
    expect(em.emitFrames([frame('a.txt')])).toBe(1)
    expect(em.emitFrames([frame('b.txt'), frame('c.txt')])).toBe(1)
    const b = batches(port)
    expect(b.map((x) => x.seq)).toEqual([0, 1])
    expect(typeof b[0].emittedAtMs).toBe('number')
    expect(b[1].frames.map((f) => f.path)).toEqual(['d:/ws/b.txt', 'd:/ws/c.txt'])
  })

  it('2MB 大帧封送：超限分片——零截断零丢帧，帧序保持，seq 连续', () => {
    const port = new FakePort()
    const em = new FrameEmitter(port)
    // 5 帧 × ~0.6MB content = 总量 ~3MB > 2MB 上限 → 期望分 ≥2 批
    const big = 'x'.repeat(600 * 1024)
    const input = [frame('f1', big), frame('f2', big), frame('f3', big), frame('f4', big), frame('f5', big)]
    const batchCount = em.emitFrames(input)
    expect(batchCount).toBeGreaterThanOrEqual(2)
    const b = batches(port)
    expect(b).toHaveLength(batchCount)
    expect(b.map((x) => x.seq)).toEqual([...Array(batchCount).keys()])
    // 零丢帧 + 帧序保持 + 内容零截断（逐字对账）
    const delivered = b.flatMap((x) => x.frames)
    expect(delivered).toHaveLength(input.length)
    expect(delivered.map((f) => f.path)).toEqual(input.map((f) => f.path))
    expect(delivered.every((f, i) => f.content === input[i].content)).toBe(true)
    // 每批 JSON 体量 ≤ 上限 + 单帧余量（分片判据为帧 JSON 字节和）
    for (const x of b) {
      const bytes = x.frames.reduce((acc, f) => acc + Buffer.byteLength(JSON.stringify(f), 'utf8'), 0)
      const singleMax = Math.max(...x.frames.map((f) => Buffer.byteLength(JSON.stringify(f), 'utf8')))
      expect(bytes).toBeLessThanOrEqual(Math.max(FRAME_BATCH_MAX_BYTES, singleMax))
    }
  })

  it('单帧自身逼近上限 → 独占一批（显式策略，不截断）', () => {
    const chunks = chunkFrames(
      [frame('huge', 'y'.repeat(FRAME_BATCH_MAX_BYTES)), frame('small')],
      FRAME_BATCH_MAX_BYTES
    )
    expect(chunks).toHaveLength(2)
    expect(chunks[0][0].path).toBe('d:/ws/huge')
    expect(chunks[1][0].path).toBe('d:/ws/small')
    expect(chunks[0][0].content).toHaveLength(FRAME_BATCH_MAX_BYTES) // 零截断
  })

  it('t3 打点 + frames_emitted 计数（FullProbe 全量 / CountingProbe 计数）', () => {
    const recs: ProbeRecord[] = []
    const port = new FakePort()
    const em = new FrameEmitter(port, createFullProbe((r) => recs.push(r)))
    em.emitFrames([frame('a.txt'), frame('b.txt')])
    expect(recs.filter((r) => r.point === 't3_post')).toHaveLength(1)

    const counting = createCountingProbe()
    const em2 = new FrameEmitter(new FakePort(), counting)
    em2.emitFrames([frame('a.txt')])
    em2.emitFrames([frame('b.txt')])
    expect(counting.snapshot().frames_emitted).toBe(2)
  })

  it('发送侧契约校验：非法载荷本侧即炸（HostProtocolError），不推上 MessagePort', () => {
    const port = new FakePort()
    const em = new FrameEmitter(port)
    const bad = {
      version: '1.0.0',
      type: 'frame-batch',
      id: 'x',
      payload: { seq: 0, frames: [] } // frames min 1 → 非法
    } as unknown as HostMessage
    expect(() => em.send(bad)).toThrow(HostProtocolError)
    expect(port.sent).toHaveLength(0)
  })

  it('空帧批零发送；lastFrameSeq 无帧时 -1（runtime 侧钳 0）', () => {
    const port = new FakePort()
    const em = new FrameEmitter(port)
    expect(em.emitFrames([])).toBe(0)
    expect(port.sent).toHaveLength(0)
    expect(em.lastFrameSeq).toBe(-1)
  })
})
