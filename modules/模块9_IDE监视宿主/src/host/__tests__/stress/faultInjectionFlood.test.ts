// G-6a 故障注入族·高频小帧洪泛（6a-3 ⑦）——postMessage 信道压力。
//
// 三层断言（信道 = emitter→port 唯一出口，frameOutlet.assert 钉死）：
// 绿A（emitter 层吞吐）：10k 小帧同步洪泛 → 收帧比=1（零丢帧）、seq 连续、
//   批数 = 分片函数真值、耗时 ≤ 标定窗（首跑实测回填 ×3）；
// 绿B（真进程信道形态）：真 spawn probe（WATCHER_HOST_DISABLE_PIPELINE=1 直通
//   + stub 10ms 周期帧）经真 Node IPC 洪泛 1.2s → 主侧收批 ≥100、seq 连续无洞、
//   进程无 fault-report 无死亡（无失控）；
// 绿C（红锚对照组·合批价值实证）：同一 10k 事件洪泛，无 debouncer 直通形态
//   = 10k 信道消息 vs pipeline 形态（debouncer 合批 + Guard 电平吸收）= 0 帧——
//   红 = 无合批时消息数=事件数（信道淹没危害实证）；绿 = 合批后 ≤1 批。
//
// 窗口标定：
// - FLOOD_EMIT_BUDGET_MS = 首跑实测 ×3（注释回填；emitFrames 为纯内存操作，
//   10k 帧含 JSON 字节估算 + zod encode 校验）；
// - 真进程臂：READY/OBSERVE 窗复用进程族标定（8000ms，出处 faultInjectionProcess）。
import { spawn, type ChildProcess } from 'node:child_process'
import { createRequire } from 'node:module'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

import { afterEach, describe, expect, it } from 'vitest'

import { FsEventDebouncer } from '../../../shared/debouncer'
import { decode, PROTOCOL_VERSION, type FsEventFrame, type HostMessage } from '../../../shared/protocol'
import { FrameEmitter, chunkFrames, type EmitterPortLike } from '../../pipeline/frameEmitter'

const HERE = dirname(fileURLToPath(import.meta.url))
const MODULE_ROOT = join(HERE, '..', '..', '..', '..')
const PROBE_PATH = join(HERE, 'probes', 'hostProbe.ts')

const READY_TIMEOUT_MS = 8000
/** emitter 层 10k 帧洪泛耗时上限：实测 25/32ms（flood_run1/run2 tee 原文）
 *  ×3=96ms → 取 500ms（再叠加 CI 负载余量 ~5×；纯内存操作 + zod 校验，无 IO）。 */
const FLOOD_EMIT_BUDGET_MS = 500

class FakePort implements EmitterPortLike {
  readonly sent: HostMessage[] = []
  postMessage(message: unknown): void {
    this.sent.push(decode(message)) // 消费侧真 decode
  }
  batches() {
    return this.sent
      .filter((m) => m.type === 'frame-batch')
      .map((m) => (m as Extract<HostMessage, { type: 'frame-batch' }>).payload)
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

function resolveViteNodeCli(): string {
  const req = createRequire(import.meta.url)
  const vitestPkg = req.resolve('vitest/package.json')
  return join(dirname(vitestPkg), '..', 'vite-node', 'dist', 'cli.mjs')
}

describe('6a-3 故障注入·高频小帧洪泛', () => {
  const spawned: ChildProcess[] = []
  afterEach(() => {
    for (const c of spawned) {
      try {
        if (c.exitCode === null && !c.killed) c.kill('SIGKILL')
      } catch {
        /* 已死 */
      }
    }
    spawned.length = 0
  })

  it('绿A：emitter 层 10k 小帧洪泛 → 收帧比=1、seq 连续、耗时 ≤ 标定窗', () => {
    const port = new FakePort()
    const em = new FrameEmitter(port)
    const TOTAL = 10_000
    const frameAt = (i: number): FsEventFrame => ({
      root: 'd:/ws',
      path: `d:/ws/flood/${i % 200}.txt`,
      kind: 'change'
    })

    const t0 = Date.now()
    for (let batch = 0; batch < 100; batch++) {
      const frames = Array.from({ length: 100 }, (_, k) => frameAt(batch * 100 + k))
      em.emitFrames(frames)
    }
    const elapsed = Date.now() - t0

    const batches = port.batches()
    const delivered = batches.flatMap((b) => b.frames)
    expect(delivered).toHaveLength(TOTAL) // 收帧比 = 1（零丢帧）
    expect(batches.map((b) => b.seq)).toEqual([...Array(batches.length).keys()]) // seq 连续
    // 批数断言依据：100 小帧/批（无 content，JSON ~5KB/批）≪ FRAME_BATCH_MAX_BYTES
    // =2MB → 零分片 → 批数恒 = 100（分片函数 chunkFrames 同输入复算验证）。
    expect(chunkFrames(Array.from({ length: 100 }, (_, k) => frameAt(k)), 2 * 1024 * 1024)).toHaveLength(1)
    expect(batches.length).toBe(100)
    expect(elapsed).toBeLessThanOrEqual(FLOOD_EMIT_BUDGET_MS)
    console.log(
      `[6a-3⑦绿A] 10k 小帧洪泛：批=${batches.length} 帧=${delivered.length} 收帧比=1 ` +
        `seq 连续 耗时=${elapsed}ms(≤${FLOOD_EMIT_BUDGET_MS})`
    )
  })

  it('绿B：真进程信道洪泛（stub 10ms 周期帧 ×1.2s）→ 主侧收批无洞、无 fault、无失控', async () => {
    const child = spawn(process.execPath, [resolveViteNodeCli(), PROBE_PATH], {
      cwd: MODULE_ROOT,
      stdio: ['ignore', 'pipe', 'pipe', 'ipc'],
      env: {
        ...process.env,
        WATCHER_HOST_ENGINE: 'stub',
        WATCHER_HOST_STUB_PERIODIC_FRAME_MS: '10',
        WATCHER_HOST_DISABLE_PIPELINE: '1'
      }
    })
    spawned.push(child)
    const messages: Array<{ type?: string; payload?: { seq?: number } }> = []
    let exited = false
    child.on('message', (m) => messages.push(m as { type?: string }))
    child.on('exit', () => {
      exited = true
    })

    await waitFor(() => messages.some((m) => m.type === 'engine-self-check'), READY_TIMEOUT_MS)
    // 条件等待收满 100 批（不撞固定时长：10ms 周期在 Windows 定时器粒度 ~15.6ms
    // 漂移下 1.2s 实测仅 78 tick——断言「持续收满」而非「固定窗收 N」）。
    const collectMs = await waitFor(
      () => messages.filter((m) => m.type === 'frame-batch').length >= 100,
      READY_TIMEOUT_MS
    )
    const batches: Array<{ seq: number }> = []
    for (const m of messages) {
      if (m.type === 'frame-batch') batches.push({ seq: (m.payload as { seq: number }).seq })
    }

    expect(batches.length).toBeGreaterThanOrEqual(100)
    // seq 连续无洞（0 起单调 +1——丢帧必出洞）
    const seqs = batches.map((b) => b.seq)
    expect(seqs).toEqual([...Array(seqs.length).keys()])
    // 无失控：无 fault-report、进程活着
    expect(messages.some((m) => m.type === 'fault-report')).toBe(false)
    expect(exited).toBe(false)
    console.log(
      `[6a-3⑦绿B] 真 IPC 信道洪泛：收批=${batches.length}（收满 100 批耗时=${collectMs}ms）seq 连续无洞 ` +
        `fault-report=0 进程存活=${!exited}（无丢帧无失控）`
    )
  }, 60000)

  it('绿C/红锚：无 debouncer 直通 = 10k 消息（信道淹没实证）vs pipeline 合批 = ≤1 批', async () => {
    const TOTAL = 10_000
    const events = Array.from({ length: TOTAL }, (_, i) => ({
      root: 'd:/ws',
      path: `d:/ws/flood/${i % 50}.txt`, // 50 路径 × 200 次重复
      kind: 'change' as const
    }))

    // 红：直通形态（无 debouncer）——逐事件 emitFrames = 消息数 = 事件数
    const portRed = new FakePort()
    const emRed = new FrameEmitter(portRed)
    const tRed = Date.now()
    for (const ev of events) emRed.emitFrames([{ ...ev }])
    const redMs = Date.now() - tRed
    expect(portRed.batches()).toHaveLength(TOTAL) // 10k 消息上信道（淹没实证）
    console.log(`[6a-3⑦红] 无合批直通：${TOTAL} 事件 → ${portRed.batches().length} 信道消息 耗时=${redMs}ms`)

    // 绿：debouncer 合批（20ms 窗，同步洪泛全落一窗）→ flush 一次 = 50 事件一批
    const flushed: number[] = []
    const deb = new FsEventDebouncer((evs) => flushed.push(evs.length), 20)
    for (const ev of events) deb.push(ev)
    await sleep(50) // 窗到期 trailing flush（真实定时器，非撞概率——窗 20ms ≪ 等 50ms）
    expect(flushed).toHaveLength(1) // 单次 flush
    expect(flushed[0]).toBe(50) // 50 唯一路径合批（200×重复被吸收）
    const ratio = TOTAL / flushed.length
    console.log(
      `[6a-3⑦绿C] debouncer 合批：${TOTAL} 事件 → ${flushed.length} 次 flush（${flushed[0]} 唯一路径）` +
        ` 消息压缩比=${ratio}:1（红绿对照：10000 消息 vs 1 批）`
    )
  }, 30000)
})
