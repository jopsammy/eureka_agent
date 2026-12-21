// G-6a 故障注入族·2MB 大帧（6a-3 ⑥）——端到端注入形态（frameEmitter 单测的加强）。
//
// 契约面（已勘察钉死）：
// - frames.schema.json 的 content 无 maxLength——2MB 是实现侧闸门
//   （clocks.FRAME_CONTENT_MAX_BYTES / FRAME_BATCH_MAX_BYTES），非契约错误码拒绝项；
//   合法大帧的处理 = ① Guard stat-only 档（>2MB 文件不读全文，帧无 content/hash）
//   ② emitter 分片（批总量 >2MB 切块，零截断零丢帧，单帧超限独占一批）。
// - 三错误码只覆盖非法载荷，与大帧无关（大帧合法 → 分片，非法载荷 → 本侧炸）。
//
// 红锚（危害模式实证）：
// - 红A：Guard stat-only 档缺位时 >2MB 文件必然全文上帧——fingerprintFileEntry
//   直读实测（字节数/耗时在案）对照 Guard 路径零全文字节；
// - 红B：分片缺位时单批 3MB 直接上信道（超 FRAME_BATCH_MAX_BYTES 的违例实证，
//   消费侧 decode 合法 = 契约不挡，策略闸门是唯一防线）。
//
// 绿断言：端到端真链路（真临时目录 + 真 Guard + 真 emitter + 消费侧真 decode）。
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { FRAME_BATCH_MAX_BYTES, FRAME_CONTENT_MAX_BYTES } from '../../../shared/clocks'
import { decode, PROTOCOL_VERSION, type FsEventFrame, type HostMessage } from '../../../shared/protocol'
import { fingerprintFileEntry } from '../../pipeline/fileFingerprint'
import { FileViewGuard } from '../../pipeline/fileViewGuard'
import { FrameEmitter, chunkFrames, type EmitterPortLike } from '../../pipeline/frameEmitter'
import { HostPipeline } from '../../pipeline/hostPipeline'

class FakePort implements EmitterPortLike {
  readonly sent: HostMessage[] = []
  postMessage(message: unknown): void {
    // 消费侧真 decode（zod 全校验）——信道对端的契约校验真执行
    this.sent.push(decode(message))
  }
  batches() {
    return this.sent
      .filter((m) => m.type === 'frame-batch')
      .map((m) => (m as Extract<HostMessage, { type: 'frame-batch' }>).payload)
  }
}

describe('6a-3 故障注入·2MB 大帧（端到端）', () => {
  let dir: string
  beforeEach(() => {
    dir = mkdtempSync(join(tmpdir(), 'g6a-bigframe-'))
  })
  afterEach(() => {
    rmSync(dir, { recursive: true, force: true })
  })

  it('红A：stat-only 档缺位的危害实证——直读 >2MB 文件全文必然成功（字节/耗时在案）', async () => {
    const big = join(dir, 'big-red.txt')
    const size = FRAME_CONTENT_MAX_BYTES + 64 * 1024 // 2MB + 64KB
    writeFileSync(big, 'A'.repeat(size))

    const t0 = Date.now()
    const { content, fingerprint } = await fingerprintFileEntry(big) // 绕过 Guard 闸门直读
    const readMs = Date.now() - t0

    expect(content.length).toBe(size) // 闸门缺位 → 全文 2.06MB 必然读出
    expect(fingerprint.hash).toBeTruthy()
    console.log(
      `[6a-3⑥红A] 闸门缺位直读 >2MB 文件：${size}B 全文+MD5 耗时=${readMs}ms ` +
        `（对照绿A：Guard stat-only 档零全文字节）`
    )
  })

  it('绿A：>2MB 文件经 Guard 真链路 → stat-only 帧（无 content/hash），零全文读取', async () => {
    const port = new FakePort()
    const pipeline = new HostPipeline({
      emitter: new FrameEmitter(port),
      debounceMs: 20,
      revalidateIntervalMs: 60_000 // 本用例不靠周期复验
    })
    pipeline.noteRoots([dir])

    const big = join(dir, 'big-green.txt')
    const size = FRAME_CONTENT_MAX_BYTES + 64 * 1024
    writeFileSync(big, 'B'.repeat(size))
    await pipeline.ops.seedFingerprint(big) // stat-only 基线（hash=''）

    // 改动（保持 >2MB）→ 真 raw 事件注入 → debounce flush → Guard stat-only 档
    writeFileSync(big, 'C'.repeat(size + 1024))
    pipeline.onEngineFrames([{ root: dir, path: big, kind: 'change' }])
    await new Promise((res) => setTimeout(res, 200)) // debounce 20ms + flush IO 余量（条件见下）

    // 条件等待帧到达（非撞概率：waitFor 语义）
    const t0 = Date.now()
    while (port.batches().length === 0 && Date.now() - t0 < 2000) {
      await new Promise((res) => setTimeout(res, 10))
    }
    const batches = port.batches()
    expect(batches.length).toBe(1)
    const frame = batches[0].frames[0]
    // stat-only 契约形态：无 content 无 hash（content/hash 同现约束的对偶 = 皆无）
    expect(frame.content).toBeUndefined()
    expect(frame.hash).toBeUndefined()
    expect(frame.kind).toBe('change')
    expect(pipeline.guard.getReloadCount(big)).toBe(1)
    console.log(
      `[6a-3⑥绿A] >2MB(${size}B) 文件 → stat-only 帧：content=undefined hash=undefined ` +
        `reloadCount=1 消费侧 decode 全过（零全文读取，红A 对照闭合）`
    )
    pipeline.dispose()
  })

  it('红B：分片缺位时单批 3MB 直发上信道（超阈值违例实证，契约不挡 = 策略闸门是唯一防线）', () => {
    const port = new FakePort()
    const em = new FrameEmitter(port)
    // 无分片对照：绕开 emitFrames 的 chunkFrames，直接 send 单批 3MB 帧批
    const big = 'x'.repeat(600 * 1024)
    const frames = [0, 1, 2, 3, 4].map((i): FsEventFrame => {
      void i
      return { root: dir, path: `${dir}/f${i}.txt`, kind: 'change', content: big, hash: `h${i}` }
    })
    const batchBytes = frames.reduce((a, f) => a + Buffer.byteLength(JSON.stringify(f), 'utf8'), 0)
    em.send({ version: PROTOCOL_VERSION, type: 'frame-batch', id: 'red-b', payload: { seq: 0, frames } })

    expect(batchBytes).toBeGreaterThan(FRAME_BATCH_MAX_BYTES) // 3.0MB > 2MB 违例实证
    expect(port.batches()).toHaveLength(1) // 契约合法（消费侧 decode 过）——契约不挡
    console.log(
      `[6a-3⑥红B] 分片缺位：单批 ${batchBytes}B(>${FRAME_BATCH_MAX_BYTES}B) 直上信道且 decode 合法 ` +
        `（2MB 是实现侧策略闸门，非契约拒绝项——分片机制是唯一防线）`
    )
  })

  it('绿B：3MB 帧批经 emitter 真分片 → 多批、seq 连续、逐字零截断、消费侧 decode 全过', () => {
    const port = new FakePort()
    const em = new FrameEmitter(port)
    const big = 'y'.repeat(600 * 1024)
    const input = [0, 1, 2, 3, 4].map((i) => ({
      root: dir,
      path: `${dir}/g${i}.txt`,
      kind: 'change' as const,
      content: big,
      hash: `g${i}`
    }))

    const batchCount = em.emitFrames(input)
    const batches = port.batches()
    expect(batchCount).toBeGreaterThanOrEqual(2)
    expect(batches).toHaveLength(batchCount)
    expect(batches.map((b) => b.seq)).toEqual([...Array(batchCount).keys()]) // seq 单调连续
    const delivered = batches.flatMap((b) => b.frames)
    expect(delivered).toHaveLength(input.length) // 零丢帧
    expect(delivered.map((f) => f.path)).toEqual(input.map((f) => f.path)) // 帧序保持
    expect(delivered.every((f, i) => f.content === input[i].content)).toBe(true) // 逐字零截断
    for (const b of batches) {
      const bytes = b.frames.reduce((a, f) => a + Buffer.byteLength(JSON.stringify(f), 'utf8'), 0)
      expect(bytes).toBeLessThanOrEqual(FRAME_BATCH_MAX_BYTES) // 每批 ≤ 阈值
    }
    console.log(
      `[6a-3⑥绿B] 3MB 帧批分片=${batchCount} 批（每批 ≤2MB）seq 连续 零丢帧零截断 decode 全过`
    )
  })

  it('绿C：单帧自身 =2MB 上限 → 独占一批零截断（chunkFrames 显式策略 + 消费侧 decode）', () => {
    const port = new FakePort()
    const em = new FrameEmitter(port)
    const exact = 'z'.repeat(FRAME_BATCH_MAX_BYTES)
    const chunks = chunkFrames(
      [
        { root: dir, path: `${dir}/huge.txt`, kind: 'change', content: exact, hash: 'h' },
        { root: dir, path: `${dir}/small.txt`, kind: 'change' }
      ],
      FRAME_BATCH_MAX_BYTES
    )
    expect(chunks).toHaveLength(2) // 独占一批
    em.emitFrames([
      { root: dir, path: `${dir}/huge.txt`, kind: 'change', content: exact, hash: 'h' },
      { root: dir, path: `${dir}/small.txt`, kind: 'change' }
    ])
    const batches = port.batches()
    expect(batches).toHaveLength(2)
    expect(batches[0].frames[0].content).toHaveLength(FRAME_BATCH_MAX_BYTES) // 零截断
    console.log(`[6a-3⑥绿C] 单帧 2MB 独占一批，content 逐字完整（零截断），消费侧 decode 全过`)
  })
})
