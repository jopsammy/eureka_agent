/**
 * WatcherHost 双形态契约套件（G-4；增强C C3-② + 定稿 v3 §六 L2 行）。
 *
 * 同一组 I2 行为断言分别对 createInProcessHost（进程内）与
 * createUtilityProcessHost（注入协议忠实假 fork）双跑：
 *   ① watchRoots 返回 watching 全量 + 幂等；
 *   ② unwatchRoots 返回剩余全量 + 未监听项幂等；
 *   ③ onFrame 订阅面可达（可多次注册不抛）；
 *   ④ seedFingerprint/expectWrite 不抛 +（utility 形态）消息经 '@watcher-host' decode 通过；
 *   ⑤ dispose 幂等 + 订阅后不再产帧。
 * 签名漂移 TS 编译期挡，行为漂移本套件挡（P5 机械化封死）。
 *
 * 环境约束（P-A2 邻接，诚实登记）：tests/main.setup.ts 全局 vi.mock('node:fs')，
 * chokidar 内部 fs.watch 为 mock 缺项 → 主进程测试环境无法跑真 chokidar；本文件
 * vi.mock('chokidar')（与 idePanelIpc.test.ts 同做法）。InProcessHost 的 Map 幂等/
 * 订阅/清理行为真跑；UtilityProcessHost 形态协议编解码全真（假 fork 收到消息即
 * 真 decode 校验 + 回 ack，非法载荷在发送侧/接收侧即炸）。
 */
import { PROTOCOL_VERSION, decode, encode, type HostMessage } from '@watcher-host'
import { mkdir, mkdtemp, rm, writeFile } from 'node:fs/promises'
import { join } from 'node:path'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const chokidarMocks = vi.hoisted(() => ({ watchCount: 0 }))

vi.mock('chokidar', () => ({
  default: {
    watch: vi.fn(() => {
      chokidarMocks.watchCount += 1
      const instance = { on: vi.fn(() => instance), close: vi.fn(() => Promise.resolve()) }
      return instance
    })
  }
}))

import type { HostChildHandle } from '../watcher/client/hostLifecycle'
import { createInProcessHost } from '../watcher/client/inProcessHost'
import { createUtilityProcessHost } from '../watcher/client/utilityProcessHost'
import type { WatcherHost } from '../watcher/client/watcherHost'

const tmpRoot = process.env.TEMP || process.env.TMPDIR || '.'

/** 主→子 8 型（方向约定；假 fork 仅对控制消息回 ack）。 */
const MAIN_TO_HOST = new Set([
  'watch-roots',
  'unwatch-roots',
  'config',
  'heartbeat-ack',
  'recover-request',
  'shutdown',
  'seed-fingerprint',
  'expect-write'
])

/** 协议忠实假子进程：postMessage 即真 decode（非法即炸）+ 对控制消息回 ack。 */
class FakeProtocolChild implements HostChildHandle {
  readonly pid = 5555
  readonly received: HostMessage[] = []
  readonly kill = vi.fn()
  private readonly ls: Record<'spawn' | 'exit' | 'message', Array<(arg?: unknown) => void>> = {
    spawn: [],
    exit: [],
    message: []
  }
  on(event: 'spawn' | 'exit' | 'message', listener: (arg?: unknown) => void): void {
    this.ls[event].push(listener)
  }
  emit(event: 'spawn' | 'exit' | 'message', arg?: unknown): void {
    for (const cb of this.ls[event]) cb(arg)
  }
  postMessage(raw: unknown): void {
    // 消费方契约钉定纪律：client 发出的每条消息必须能被真 decode 消费（非法即炸）。
    const msg = decode(raw)
    this.received.push(msg)
    if (!MAIN_TO_HOST.has(msg.type)) return
    // 回执亦经真 encode 校验（发送侧契约）。
    const ack: HostMessage = {
      version: PROTOCOL_VERSION,
      type: 'ack',
      id: `ack-${this.received.length}`,
      payload: { ackTo: msg.id, ok: true }
    }
    this.emit('message', encode(ack))
  }
}

interface HostFixture {
  host: WatcherHost
  /** 观测：chokidar 实例化次数（inProcess 形态有意义；utility 恒 0）。 */
  watchCount: () => number
  /** 观测：假 fork 收到的主→子消息（utility 形态有意义）。 */
  messages: () => HostMessage[]
  cleanup: () => Promise<void>
}

const flush = (): Promise<void> => new Promise((resolve) => setTimeout(resolve, 0))

function makeInProcessFixture(): HostFixture {
  chokidarMocks.watchCount = 0
  const host = createInProcessHost()
  return {
    host,
    watchCount: () => chokidarMocks.watchCount,
    messages: () => [],
    cleanup: async () => {
      await host.dispose()
    }
  }
}

async function makeUtilityFixture(): Promise<HostFixture> {
  const children: FakeProtocolChild[] = []
  const host = createUtilityProcessHost({
    lifecycle: {
      resolveEntry: () => '/fake/watcherHost.js',
      forkImpl: () => {
        const child = new FakeProtocolChild()
        children.push(child)
        // 'spawn' 监听在 fork 返回后才注册——下一微任务/定时器发出。
        queueMicrotask(() => child.emit('spawn'))
        return child
      }
    },
    log: () => {}
  })
  await flush() // 让 spawn 装配完成（config 下发 + message 监听登记）
  return {
    host,
    watchCount: () => 0,
    messages: () => children.flatMap((c) => c.received),
    cleanup: async () => {
      await host.dispose()
      for (const child of children) child.emit('exit', 0)
    }
  }
}

function defineContractSuite(kind: 'inProcess' | 'utility'): void {
  describe(`I2 行为契约（${kind} 形态）`, () => {
    let fx: HostFixture
    let dirA: string
    let dirB: string
    let filePath: string
    let tmp: string

    beforeEach(async () => {
      tmp = await mkdtemp(join(tmpRoot, 'watcher-dual-'))
      dirA = join(tmp, 'a')
      dirB = join(tmp, 'b')
      await mkdir(dirA, { recursive: true })
      await mkdir(dirB, { recursive: true })
      filePath = join(tmp, 'seed.txt')
      await writeFile(filePath, 'seed-content\n', 'utf-8')
      fx = kind === 'inProcess' ? makeInProcessFixture() : await makeUtilityFixture()
    })

    afterEach(async () => {
      await fx.cleanup()
      await rm(tmp, { recursive: true, force: true })
    })

    it('① watchRoots 返回 watching 全量 + 重复 watch 幂等', async () => {
      const r1 = await fx.host.watchRoots([dirA, dirB])
      expect([...r1].sort()).toEqual([dirA, dirB].sort())
      const r2 = await fx.host.watchRoots([dirA])
      expect([...r2].sort()).toEqual([dirA, dirB].sort())
      if (kind === 'inProcess') expect(fx.watchCount()).toBe(2) // 幂等：不重复实例化
    })

    it('② unwatchRoots 返回剩余全量 + 未监听项幂等', async () => {
      await fx.host.watchRoots([dirA, dirB])
      const u1 = await fx.host.unwatchRoots([dirA])
      expect([...u1]).toEqual([dirB])
      const u2 = await fx.host.unwatchRoots([dirA]) // 未监听项幂等忽略
      expect([...u2]).toEqual([dirB])
    })

    it('③ onFrame 订阅面可达（可多次注册不抛）', () => {
      const cb1 = vi.fn()
      const cb2 = vi.fn()
      expect(() => {
        fx.host.onFrame(cb1)
        fx.host.onFrame(cb2)
      }).not.toThrow()
      expect(cb1).not.toHaveBeenCalled()
    })

    it('④ seedFingerprint/expectWrite 不抛（utility 形态协议 decode 通过）', async () => {
      await expect(Promise.resolve(fx.host.seedFingerprint(filePath))).resolves.toBeUndefined()
      await expect(Promise.resolve(fx.host.expectWrite(filePath))).resolves.toBeUndefined()
      if (kind === 'utility') {
        const msgs = fx.messages()
        expect(msgs.every((m) => m.version === PROTOCOL_VERSION)).toBe(true)
        const seedMsg = msgs.find((m) => m.type === 'seed-fingerprint')
        expect(seedMsg?.type).toBe('seed-fingerprint')
        if (seedMsg?.type === 'seed-fingerprint') expect(seedMsg.payload).toEqual({ path: filePath })
        const expectMsg = msgs.find((m) => m.type === 'expect-write')
        expect(expectMsg?.type).toBe('expect-write')
        if (expectMsg?.type === 'expect-write') expect(expectMsg.payload).toEqual({ path: filePath })
      }
    })

    it('⑤ dispose 幂等 + 订阅后不再产帧', async () => {
      const cb = vi.fn()
      fx.host.onFrame(cb)
      await fx.host.dispose()
      await expect(fx.host.dispose()).resolves.toBeUndefined() // 二次 dispose 幂等
      expect(cb).not.toHaveBeenCalled()
    })
  })
}

defineContractSuite('inProcess')
defineContractSuite('utility')

// ---------------------------------------------------------------------------
// T9-A.6b 红→绿钉定：utility 形态 seedFingerprint 失败必须透传（A.5 MDLT 判据2/3 红归因
// ——utilityProcessHost.seedFingerprint 的 .catch 吞掉 rejection，readFile 降级标记在生产层断裂）。
// 注入设计（手法5·协议忠实假 fork 变体）：对 seed-fingerprint 回 ack ok=false（契约内合法
// 拒绝回执，携带结构化错误码）→ client.sendControl 确定性 reject，无窗口常量（同步 ack，
// 非时序竞态——不涉标定纪律）。探头 = host.seedFingerprint 返回 promise 的 settle 形态 +
// log 锚行；基线 = 改前行为（resolve undefined，吞错）。
// ---------------------------------------------------------------------------

/** 对 seed-fingerprint 回拒绝回执（ack ok=false + 结构化错误码，契约合法载荷）的假子进程。 */
class FakeNackSeedChild implements HostChildHandle {
  readonly pid = 5556
  readonly received: HostMessage[] = []
  readonly kill = vi.fn()
  private readonly ls: Record<'spawn' | 'exit' | 'message', Array<(arg?: unknown) => void>> = {
    spawn: [],
    exit: [],
    message: []
  }
  on(event: 'spawn' | 'exit' | 'message', listener: (arg?: unknown) => void): void {
    this.ls[event].push(listener)
  }
  emit(event: 'spawn' | 'exit' | 'message', arg?: unknown): void {
    for (const cb of this.ls[event]) cb(arg)
  }
  postMessage(raw: unknown): void {
    const msg = decode(raw)
    this.received.push(msg)
    if (!MAIN_TO_HOST.has(msg.type)) return
    if (msg.type === 'seed-fingerprint') {
      const nack: HostMessage = {
        version: PROTOCOL_VERSION,
        type: 'ack',
        id: `nack-${this.received.length}`,
        payload: {
          ackTo: msg.id,
          ok: false,
          error: { code: 'IDE_PANEL_HOST_INVALID_PAYLOAD', message: 'injected host dead' }
        }
      }
      this.emit('message', encode(nack))
      return
    }
    const ack: HostMessage = {
      version: PROTOCOL_VERSION,
      type: 'ack',
      id: `ack-${this.received.length}`,
      payload: { ackTo: msg.id, ok: true }
    }
    this.emit('message', encode(ack))
  }
}

describe('utility 形态 seedFingerprint 失败透传（T9-A.6b 修复钉定）', () => {
  it('seed-fingerprint ack 拒绝 → reject 透传 + log 锚行；expectWrite 吞错语义保留', async () => {
    const logLines: string[] = []
    const children: FakeNackSeedChild[] = []
    const host = createUtilityProcessHost({
      lifecycle: {
        resolveEntry: () => '/fake/watcherHost.js',
        forkImpl: () => {
          const child = new FakeNackSeedChild()
          children.push(child)
          queueMicrotask(() => child.emit('spawn'))
          return child
        }
      },
      log: (line) => logLines.push(line)
    })
    await flush() // spawn 装配完成（config 下发 + ack）
    try {
      // 修复核心断言：失败必须可透传（idePanelIpc readFile 降级 catch 可达）。
      // 改前红：.catch 吞掉 rejection → 本断言 FAIL（promise resolved instead of rejecting）。
      await expect(Promise.resolve(host.seedFingerprint('d:/any/file.txt'))).rejects.toThrow(
        'injected host dead'
      )
      // 「不静默」锚行保留（log 留痕不因透传而丢）。
      expect(logLines.some((l) => l.includes('seed-fingerprint 失败（不静默）'))).toBe(true)
      // 反向钉定：expectWrite 吞错语义保留——saveFile 写盘成功在 expectWrite 之前且无降级
      // 分支，透传会把已写盘成功反转为 IO_ERROR（a6b_change_doc §二 替代方案否决理由）。
      await expect(Promise.resolve(host.expectWrite('d:/any/file.txt'))).resolves.toBeUndefined()
    } finally {
      await host.dispose()
      for (const child of children) child.emit('exit', 0)
    }
  })
})
