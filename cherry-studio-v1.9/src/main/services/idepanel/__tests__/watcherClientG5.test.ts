/**
 * G-5 client 接线测试：WatcherHostClient 的 seq 对账/resync + 指纹镜像 + recover
 * 校正；以及 D3 选型工厂判据（注入桩，避开 Electron fork）。
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('electron', () => ({
  app: { isPackaged: false, getAppPath: vi.fn(() => '/repo/cherry-studio-v1.9') },
  utilityProcess: { fork: vi.fn() }
}))

import { PROTOCOL_VERSION, decode } from '@watcher-host'
import type { HostChildHandle } from '../watcher/client/hostLifecycle'
import { createWatcherHostFromEnv, type WatcherHost } from '../watcher/client/watcherHost'
import { WatcherHostClient } from '../watcher/client/watcherHostClient'

class FakeChild implements HostChildHandle {
  readonly pid = 777
  readonly posted: unknown[] = []
  readonly kill = vi.fn()
  private readonly ls: Record<'spawn' | 'exit' | 'message', Array<(arg?: unknown) => void>> = { spawn: [], exit: [], message: [] }
  on(event: 'spawn' | 'exit' | 'message', listener: (arg?: unknown) => void): void {
    this.ls[event].push(listener)
  }
  emit(event: 'spawn' | 'exit' | 'message', arg?: unknown): void {
    for (const cb of this.ls[event]) cb(arg)
  }
  postMessage(message: unknown): void {
    const msg = decode(message) // 发送侧真校验
    this.posted.push(msg)
    if (msg.type === 'shutdown') return
    // 主→子控制消息回 ack
    this.emit('message', {
      version: PROTOCOL_VERSION,
      type: 'ack',
      id: `ack-${this.posted.length}`,
      payload: { ackTo: msg.id, ok: true }
    })
  }
  postedOf(type: string) {
    return this.posted.filter((m) => (m as { type: string }).type === type)
  }
}

describe('WatcherHostClient G-5 对账/镜像/recover 接线', () => {
  let children: FakeChild[]
  let logs: string[]
  let framesCalls: Array<{ frames: unknown[]; seq: number }>
  let client: WatcherHostClient

  beforeEach(() => {
    children = []
    logs = []
    framesCalls = []
    client = new WatcherHostClient(
      { onFrames: (frames, seq) => framesCalls.push({ frames, seq }), log: (l) => logs.push(l) },
      {
        lifecycle: {
          resolveEntry: () => '/fake/watcherHost.js',
          forkImpl: () => {
            const c = new FakeChild()
            children.push(c)
            return c
          }
        }
      }
    )
    client.start()
    children[0].emit('spawn')
  })

  const frameBatch = (seq: number, path = 'd:/ws/a/x.ts') => ({
    version: PROTOCOL_VERSION,
    type: 'frame-batch',
    id: `fb-${seq}`,
    payload: { seq, frames: [{ root: 'd:/ws/a', path, kind: 'change' }] }
  })

  it('连续 seq：无 gap、帧透传、期望前进', () => {
    children[0].emit('message', frameBatch(0))
    children[0].emit('message', frameBatch(1))
    expect(framesCalls.map((f) => f.seq)).toEqual([0, 1])
    expect(client.observedExpectedSeq).toBe(2)
    expect(logs.some((l) => l.includes('seq-gap'))).toBe(false)
  })

  it('seq gap：log ERROR + 发起 recover-request（sinceSeq=expected-1, mirror=快照）', () => {
    children[0].emit('message', frameBatch(0))
    children[0].emit('message', frameBatch(3)) // 1、2 丢
    expect(logs.some((l) => l.includes('seq-gap'))).toBe(true)
    const rr = children[0].postedOf('recover-request')
    expect(rr).toHaveLength(1)
    const payload = (rr[0] as { payload: { sinceSeq: number; mirror: unknown[] } }).payload
    // gap 判定时 expected=1 → sinceSeq = max(0, 1-1) = 0（从已知序列处重扫）
    expect(payload.sinceSeq).toBe(0)
    expect(payload.mirror).toEqual([])
    // 帧仍照常下发
    expect(framesCalls.map((f) => f.seq)).toEqual([0, 3])
  })

  it('fingerprint-mirror：整体刷新镜像快照', () => {
    children[0].emit('message', {
      version: PROTOCOL_VERSION,
      type: 'fingerprint-mirror',
      id: 'fm-1',
      payload: {
        seq: 4,
        roots: ['d:/ws/a'],
        entries: [{ path: 'd:/ws/a/x.ts', mtimeMs: 100, size: 10 }]
      }
    })
    expect(client.observedMirrorSnapshot()).toEqual([{ path: 'd:/ws/a/x.ts', mtimeMs: 100, size: 10 }])
    expect(logs.some((l) => l.includes('fingerprint-mirror'))).toBe(true)
  })

  it('recover-report：校正期望 seq（单调）', () => {
    children[0].emit('message', frameBatch(0))
    children[0].emit('message', {
      version: PROTOCOL_VERSION,
      type: 'recover-report',
      id: 'rp-1',
      payload: { fromSeq: 1, toSeq: 9, replayedFrames: 3, scanMs: 2 }
    })
    expect(client.observedExpectedSeq).toBe(10)
  })

  it('desiredRoots：watchRoots ack 后写入 stateMirror（唯一真相源）', async () => {
    await client.watchRoots(['d:/ws/a', 'd:/ws/b'])
    expect(client.desiredRoots).toEqual(['d:/ws/a', 'd:/ws/b'])
    await client.unwatchRoots(['d:/ws/a'])
    expect(client.desiredRoots).toEqual(['d:/ws/b'])
  })
})

describe('D3 选型工厂判据（注入桩）', () => {
  const sentinel = (tag: string) => ({ tag }) as unknown as WatcherHost

  it('缺省（无 env）= UtilityProcessHost', () => {
    const host = createWatcherHostFromEnv({} as NodeJS.ProcessEnv, {
      inProcess: () => sentinel('inprocess'),
      utility: () => sentinel('utility')
    })
    expect((host as unknown as { tag: string }).tag).toBe('utility')
  })

  it('WATCHER_HOST_CLIENT=inprocess（kill-switch）= InProcessHost', () => {
    const host = createWatcherHostFromEnv({ WATCHER_HOST_CLIENT: 'inprocess' } as NodeJS.ProcessEnv, {
      inProcess: () => sentinel('inprocess'),
      utility: () => sentinel('utility')
    })
    expect((host as unknown as { tag: string }).tag).toBe('inprocess')
  })

  it('其它 env 值（含历史 "utility"）= UtilityProcessHost（缺省真身）', () => {
    const host = createWatcherHostFromEnv({ WATCHER_HOST_CLIENT: 'utility' } as NodeJS.ProcessEnv, {
      inProcess: () => sentinel('inprocess'),
      utility: () => sentinel('utility')
    })
    expect((host as unknown as { tag: string }).tag).toBe('utility')
  })
})
