/**
 * F7 §七 降级可见性——主进程侧用例（先红后绿）。
 *
 * 变更文档：.trae/documents/20260914_模块8_watcher降级可见性.md。
 *
 * 覆盖两层缺口：
 * - 层一（H1）：utilityProcessHost 装配处订阅 onStateChange/onFault，归一为
 *   「watcher 健康/降级事件」{ state, kind, detail, atMs } 经 I2 面 onHealth 上抛；
 * - 层二（H2）：idePanelService 经 IdePanel_WatcherHealth 推送出口送达渲染层。
 *
 * 窗口常量标定依据（可复算，原子零本地复制——来自 '@watcher-host' = 模块9
 * shared/clocks.ts 单点）：
 *   3×判挂窗（判挂窗 = WATCHDOG_HANG_THRESHOLD_MS = 3×HEARTBEAT_INTERVAL_MS = 6s）
 *   + 首次退避（WATCHDOG_RESTART_BACKOFF_BASE_MS = 1s）
 *   + IPC/渲染余量 1000ms ≈ 20s。
 */
import { IpcChannel } from '@shared/IpcChannel'
import { PROTOCOL_VERSION, WATCHDOG_HANG_THRESHOLD_MS, WATCHDOG_RESTART_BACKOFF_BASE_MS, decode, encode } from '@watcher-host'
import { afterEach, describe, expect, it, vi } from 'vitest'

const wsMock = vi.hoisted(() => ({
  win: null as null | { isDestroyed: () => boolean; webContents: { send: ReturnType<typeof vi.fn> } }
}))

vi.mock('electron', () => ({
  app: { isPackaged: false, getAppPath: vi.fn(() => '/repo/cherry-studio-v1.9') },
  utilityProcess: { fork: vi.fn() }
}))

vi.mock('@main/services/WindowService', () => ({
  windowService: { getMainWindow: vi.fn(() => wsMock.win) }
}))

import type { HostChildHandle } from '../watcher/client/hostLifecycle'
import { createUtilityProcessHost } from '../watcher/client/utilityProcessHost'
import type { WatcherHealthEvent, WatcherHost } from '../watcher/client/watcherHost'

/**
 * 降级条目可见性预算：从宿主故障成立到面板出现显式降级条目的容许时长。
 * 标定依据见文件头（≈20s）；原子来自 clocks.ts，禁止本地复制数值。
 */
const WATCHER_DEGRADE_ENTRY_WINDOW_MS =
  3 * WATCHDOG_HANG_THRESHOLD_MS + WATCHDOG_RESTART_BACKOFF_BASE_MS + 1000

const flush = (): Promise<void> => new Promise((resolve) => setTimeout(resolve, 0))

/** 协议忠实假子进程：postMessage 真 decode + 控制消息回 ack（沿用 G5 用例形态）。 */
class FakeChild implements HostChildHandle {
  readonly pid = 8888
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
    const msg = decode(raw) // 发送侧契约真校验
    this.emit('message', encode({ version: PROTOCOL_VERSION, type: 'ack', id: `ack`, payload: { ackTo: msg.id, ok: true } }))
  }
}

function makeUtilityHost(): { host: WatcherHost; children: FakeChild[] } {
  const children: FakeChild[] = []
  const host = createUtilityProcessHost({
    lifecycle: {
      resolveEntry: () => '/fake/watcherHost.js',
      forkImpl: () => {
        const child = new FakeChild()
        children.push(child)
        queueMicrotask(() => child.emit('spawn'))
        return child
      }
    },
    log: () => {}
  })
  return { host, children }
}

async function teardown(host: WatcherHost, children: FakeChild[]): Promise<void> {
  await host.dispose()
  for (const child of children) child.emit('exit', 0)
}

describe('层一：utilityProcessHost 归一宿主健康/降级事件', () => {
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('宿主异常退出 → 20s 窗口内归一出 BACKOFF 降级事件', async () => {
    const { host, children } = makeUtilityHost()
    // onHealth 是 I2 接口面（层一新增）——红态下不存在即 fail-visible
    expect(typeof (host as { onHealth?: unknown }).onHealth).toBe('function')

    const events: WatcherHealthEvent[] = []
    host.onHealth((e) => events.push(e))
    await flush()
    expect(events).toHaveLength(0) // 健康启动不产噪条目

    const t0 = Date.now()
    children[0].emit('exit', 1) // 非预期退出 → 退避重启
    await flush()

    const degraded = events.find((e) => e.state === 'BACKOFF')
    expect(degraded).toBeDefined()
    expect(degraded?.kind).toBe('state-change')
    expect(Date.now() - t0).toBeLessThanOrEqual(WATCHER_DEGRADE_ENTRY_WINDOW_MS)

    await teardown(host, children)
  })

  it('退避后重启成功 → 归一出 recovered 事件（状态回 RUNNING）', async () => {
    const { host, children } = makeUtilityHost()
    const events: WatcherHealthEvent[] = []
    host.onHealth((e) => events.push(e))
    await flush()

    children[0].emit('exit', 1)
    await flush()
    // 首次退避 1s 后 spawnChild → children[1]；等退避计时器
    await new Promise((resolve) => setTimeout(resolve, WATCHDOG_RESTART_BACKOFF_BASE_MS + 200))
    expect(children.length).toBeGreaterThanOrEqual(2)

    const recovered = events.find((e) => e.kind === 'recovered')
    expect(recovered).toBeDefined()
    expect(recovered?.state).toBe('RUNNING')

    await teardown(host, children)
  })

  it('子进程 fault-report → 归一出 fault 事件（detail 透传）', async () => {
    const { host, children } = makeUtilityHost()
    const events: WatcherHealthEvent[] = []
    host.onHealth((e) => events.push(e))
    await flush()

    children[0].emit('message', {
      version: PROTOCOL_VERSION,
      type: 'fault-report',
      id: 'fr-1',
      payload: { kind: 'callback-exception', detail: 'scanner threw', atMs: 1234 }
    })
    await flush()

    const fault = events.find((e) => e.kind === 'fault')
    expect(fault).toBeDefined()
    expect(fault?.detail).toContain('callback-exception')

    await teardown(host, children)
  })
})

describe('层二：IdePanelService 经 IdePanel_WatcherHealth 推送', () => {
  afterEach(() => {
    wsMock.win = null
    vi.restoreAllMocks()
  })

  it('host.onHealth 触发 → webContents.send(IdePanel_WatcherHealth, 事件)', async () => {
    const send = vi.fn()
    wsMock.win = { isDestroyed: () => false, webContents: { send } }

    const healthCbs: Array<(e: WatcherHealthEvent) => void> = []
    const fakeHost = {
      watchRoots: async () => [],
      unwatchRoots: async () => [],
      onFrame: () => {},
      seedFingerprint: () => {},
      expectWrite: () => {},
      dispose: async () => {},
      onHealth: (cb: (e: WatcherHealthEvent) => void) => {
        healthCbs.push(cb)
      }
    } as unknown as WatcherHost

    const { IdePanelService } = await import('../idePanelIpc')
    // 构造即有副作用（attachHost 订阅 onHealth）——实例本身无需引用。
    void new (IdePanelService as new (h: WatcherHost) => unknown)(fakeHost)

    expect(healthCbs).toHaveLength(1)
    healthCbs[0]({ state: 'BACKOFF', kind: 'state-change', atMs: 1700000000000 })

    expect(send).toHaveBeenCalledWith(
      IpcChannel.IdePanel_WatcherHealth,
      expect.objectContaining({ state: 'BACKOFF', kind: 'state-change' })
    )
  })

  it('既有通道零改动：IdePanel_WatcherHealth 与 TraceEvent/TerminalEvent 独立', () => {
    expect(IpcChannel.IdePanel_WatcherHealth).toBe('ide-panel:watcher-health')
    expect(IpcChannel.IdePanel_TraceEvent).toBe('ide-panel:trace-event')
    expect(IpcChannel.IdePanel_TerminalEvent).toBe('ide-panel:terminal-event')
  })
})
