/**
 * WatcherHostClient 单元测试（假 fork 句柄 + 可控时钟）。
 * 纪律：client 发出的每条消息经 '@watcher-host' 真 decode 复验（消费方契约钉定，
 * mock 非镜像实现——假 child 只承载收发，协议校验全部走真 zod）。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import {
  ACK_TIMEOUT_MS,
  CRASH_SIGNATURE_EXIT_CODE,
  HEARTBEAT_INTERVAL_MS,
  WATCHDOG_HANG_THRESHOLD_MS,
  WATCHDOG_RESTART_BACKOFF_BASE_MS,
  decode,
  type HostMessage
} from '@watcher-host'

vi.mock('electron', () => ({
  app: { isPackaged: false, getAppPath: vi.fn(() => '/repo/cherry-studio-v1.9') },
  utilityProcess: { fork: vi.fn() }
}))

import type { HostChildHandle } from '../watcher/client/hostLifecycle'
import { WatcherHostClient } from '../watcher/client/watcherHostClient'

class FakeChild implements HostChildHandle {
  readonly pid = 4321
  readonly posted: HostMessage[] = []
  readonly kill = vi.fn()
  private readonly ls: Record<string, Array<(arg?: unknown) => void>> = { spawn: [], exit: [], message: [] }
  on(event: 'spawn' | 'exit' | 'message', listener: (arg?: unknown) => void): void {
    this.ls[event].push(listener)
  }
  emit(event: 'spawn' | 'exit' | 'message', arg?: unknown): void {
    for (const cb of this.ls[event]) cb(arg)
  }
  postMessage(message: unknown): void {
    // 发送侧真校验回环：client 发出的消息必须能被真 decode 消费（非法即炸）。
    this.posted.push(decode(message))
  }
}

const HB = (seq: number) => ({
  version: '1.0.0',
  type: 'heartbeat',
  id: `hb-${seq}`,
  payload: { seq, rssBytes: 40 * 1024 * 1024, watchedRoots: ['d:/ws/a'], lastFrameSeq: 0 }
})

describe('WatcherHostClient 收发与对账', () => {
  let children: FakeChild[]
  let logs: string[]
  let events: {
    onFrames: ReturnType<typeof vi.fn>
    onFault: ReturnType<typeof vi.fn>
    onStateChange: ReturnType<typeof vi.fn>
  }
  let client: WatcherHostClient

  beforeEach(() => {
    vi.useFakeTimers()
    children = []
    logs = []
    events = { onFrames: vi.fn(), onFault: vi.fn(), onStateChange: vi.fn() }
    client = new WatcherHostClient(
      { ...events, log: (line) => logs.push(line) },
      { lifecycle: { resolveEntry: () => '/fake/watcherHost.js', forkImpl: () => {
        const c = new FakeChild()
        children.push(c)
        return c
      } } }
    )
  })

  afterEach(() => {
    vi.useRealTimers()
  })

  const startAndSpawn = () => {
    client.start()
    children[0].emit('spawn')
  }

  it('spawn 后装配：config 下发（真 decode 复验合法）', () => {
    startAndSpawn()
    const cfg = children[0].posted.find((m) => m.type === 'config')
    expect(cfg).toBeDefined()
    expect(cfg!.payload).toEqual({})
  })

  it('心跳对账：收 heartbeat → [host-hb] in 行 + heartbeat-ack（同 seq）+ out 行', () => {
    startAndSpawn()
    children[0].emit('message', HB(0))
    const ack = children[0].posted.find((m) => m.type === 'heartbeat-ack')
    expect(ack).toBeDefined()
    expect((ack as { payload: { seq: number } }).payload.seq).toBe(0)
    const inLine = logs.find((l) => l.includes('[host-hb]') && l.includes('dir=in') && l.includes('seq=0'))
    const outLine = logs.find((l) => l.includes('[host-hb]') && l.includes('dir=out') && l.includes('ackSeq=0'))
    expect(inLine).toBeDefined()
    expect(inLine).toContain('watched=1')
    expect(outLine).toMatch(/rttMs=\d+/)
  })

  it('watch-roots ack 回路：ack 到达 resolve；无 ack 超 ACK_TIMEOUT_MS reject（无悬挂 await）', async () => {
    startAndSpawn()
    const p1 = client.watchRoots(['d:/ws/a'])
    const wr = children[0].posted.find((m) => m.type === 'watch-roots')
    expect(wr).toBeDefined()
    children[0].emit('message', {
      version: '1.0.0',
      type: 'ack',
      id: 'ack-1',
      payload: { ackTo: (wr as { id: string }).id, ok: true }
    })
    await expect(p1).resolves.toBeUndefined()

    const p2 = client.watchRoots(['d:/ws/b'])
    const guarded = p2.catch((e: Error) => e)
    await vi.advanceTimersByTimeAsync(ACK_TIMEOUT_MS + 1)
    const err = await guarded
    expect(err).toBeInstanceOf(Error)
    expect((err as Error).message).toContain('ack 超时')
  })

  it('fault-report / frame-batch 路由到回调；解码垃圾显式 log 不静默', () => {
    startAndSpawn()
    children[0].emit('message', {
      version: '1.0.0',
      type: 'fault-report',
      id: 'f1',
      payload: { kind: 'crash-signature', exitCode: CRASH_SIGNATURE_EXIT_CODE, atMs: 1 }
    })
    expect(events.onFault).toHaveBeenCalledTimes(1)
    children[0].emit('message', {
      version: '1.0.0',
      type: 'frame-batch',
      id: 'fb1',
      payload: { seq: 0, frames: [{ root: 'd:/ws/a', path: 'd:/ws/a/x.ts', kind: 'change' }] }
    })
    expect(events.onFrames).toHaveBeenCalledTimes(1)
    expect(events.onFrames.mock.calls[0][1]).toBe(0)
    children[0].emit('message', { garbage: true })
    expect(logs.some((l) => l.includes('decode 失败'))).toBe(true)
  })

  it('看门狗判挂 → kill → 退避重启 → 新 generation 装配（集成路径）', () => {
    startAndSpawn()
    children[0].emit('message', HB(0))
    vi.advanceTimersByTime(WATCHDOG_HANG_THRESHOLD_MS + HEARTBEAT_INTERVAL_MS)
    expect(logs.some((l) => l.includes('HANG'))).toBe(true)
    expect(children[0].kill).toHaveBeenCalledTimes(1)
    children[0].emit('exit', null)
    vi.advanceTimersByTime(WATCHDOG_RESTART_BACKOFF_BASE_MS)
    expect(children).toHaveLength(2)
    children[1].emit('spawn')
    children[1].emit('message', HB(0))
    expect(children[1].posted.some((m) => m.type === 'config')).toBe(true)
  })

  it('崩溃签名连发 2 次 → 下一次装配 config 自动切 ignoreMode=js-early-exit（B2.3-R2③）', () => {
    startAndSpawn()
    children[0].emit('exit', CRASH_SIGNATURE_EXIT_CODE)
    vi.advanceTimersByTime(WATCHDOG_RESTART_BACKOFF_BASE_MS)
    children[1].emit('spawn')
    children[1].emit('exit', CRASH_SIGNATURE_EXIT_CODE)
    vi.advanceTimersByTime(WATCHDOG_RESTART_BACKOFF_BASE_MS * 2)
    expect(children).toHaveLength(3)
    children[2].emit('spawn')
    const cfg = children[2].posted.find((m) => m.type === 'config')
    expect((cfg as { payload: { ignoreMode: string } }).payload.ignoreMode).toBe('js-early-exit')
    expect(logs.some((l) => l.includes('js-early-exit'))).toBe(true)
  })

  it('stop：shutdown 控制消息发出（真 decode 复验）', async () => {
    startAndSpawn()
    const p = client.stop()
    const sd = children[0].posted.find((m) => m.type === 'shutdown')
    expect(sd).toBeDefined()
    children[0].emit('exit', 0)
    await expect(p).resolves.toBeUndefined()
  })
})
