import { describe, expect, it, vi } from 'vitest'

import { GlobalEventStream } from '../GlobalEventStream'

type TestEvent = { sessionID: string; type: string; text?: string }

const responseFor = (events: TestEvent[]): Response => {
  const encoder = new TextEncoder()
  const stream = new ReadableStream<Uint8Array>({
    start(controller) {
      controller.enqueue(encoder.encode(events.map((event) => `data: ${JSON.stringify(event)}\n\n`).join('')))
    }
  })
  return new Response(stream, { status: 200 })
}

const flush = async (rounds = 20): Promise<void> => {
  for (let i = 0; i < rounds; i++) await Promise.resolve()
}

const createStream = (extra?: { connectTimeoutMs?: number; watchdogIntervalMs?: number }) =>
  new GlobalEventStream<TestEvent>({
    // F14d/SB8·F-1（D7）：签名改惰性 getter（<() => string>）——测试按函数传入（机械适配，非放宽）。
    bridgeBaseUrl: () => 'http://bridge',
    decodeFrame: (frame) => JSON.parse(frame.replace(/^data:\s*/, '')) as TestEvent,
    getSessionId: (event) => event.sessionID,
    ...extra
  })

describe('GlobalEventStream', () => {
  it('routes A/B session events to their channels and broadcasts sessionless events', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      responseFor([
        { sessionID: 'sess-a', type: 'delta', text: 'a1' },
        { sessionID: 'sess-b', type: 'delta', text: 'b1' },
        { sessionID: '', type: 'server.connected' },
        { sessionID: 'sess-a', type: 'delta', text: 'a2' }
      ])
    )
    const stream = createStream()
    const a: string[] = []
    const b: string[] = []
    const broadcast: string[] = []

    stream.subscribe('sess-a', (event) => {
      if (event.type === 'delta') a.push(String(event.text))
      else broadcast.push(event.type)
    })
    stream.subscribe('sess-b', (event) => {
      if (event.type === 'delta') b.push(String(event.text))
      else broadcast.push(event.type)
    })

    await flush()

    // 全局订阅不带 session 过滤（单条连接，客户端按 sessionID 路由）
    expect(fetchMock).toHaveBeenCalledWith('http://bridge/api/event', expect.anything())
    expect(a).toEqual(['a1', 'a2'])
    expect(b).toEqual(['b1'])
    // sessionID 缺失事件广播给所有订阅者（A、B 各一次）
    expect(broadcast).toEqual(['server.connected', 'server.connected'])
    fetchMock.mockRestore()
  })

  it('unsubscribe removes a channel subscriber', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      responseFor([{ sessionID: 'sess-a', type: 'delta', text: 'x' }])
    )
    const stream = createStream()
    const received: string[] = []
    const unsubscribe = stream.subscribe('sess-a', (event) => received.push(String(event.text)))

    unsubscribe()
    expect(stream.hasSubscribers('sess-a')).toBe(false)
    expect(stream.subscriberCount).toBe(0)
    fetchMock.mockRestore()
  })

  // ---- T-02（2026-08-27 时序故障注入测试族）：建连就绪 promise --------------------
  // 缺陷锚：subscribe() 同步注册 listener 后 void ensureConnected() 异步建连，
  // 调用方（EurekaAgentService.invoke）无法感知建连完成 → 建连窗口内事件丢失。

  it('waitUntilConnected resolves only after the SSE connection is established', async () => {
    let resolveFetch!: (response: Response) => void
    const fetchMock = vi
      .spyOn(globalThis, 'fetch')
      .mockImplementation(() => new Promise<Response>((res) => (resolveFetch = res)))
    const stream = createStream()
    stream.subscribe('sess-a', () => {})

    let settled = false
    const pending = (stream as unknown as { waitUntilConnected: (ms: number) => Promise<void> })
      .waitUntilConnected(1000)
      .then(() => {
        settled = true
      })
    await flush()
    // 建连未完成：不得 resolve
    expect(settled).toBe(false)

    resolveFetch(responseFor([]))
    await pending
    expect(settled).toBe(true)
    fetchMock.mockRestore()
  })

  it('waitUntilConnected rejects when the connection fails (HTTP 500)', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response('boom', { status: 500 }))
    const stream = createStream()
    stream.subscribe('sess-a', () => {})

    await expect(
      (stream as unknown as { waitUntilConnected: (ms: number) => Promise<void> }).waitUntilConnected(1000)
    ).rejects.toThrow(/HTTP 500/)
    fetchMock.mockRestore()
  })

  it('waitUntilConnected rejects on timeout when connect never completes', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockImplementation(() => new Promise<Response>(() => {}))
    const stream = createStream()
    stream.subscribe('sess-a', () => {})

    await expect(
      (stream as unknown as { waitUntilConnected: (ms: number) => Promise<void> }).waitUntilConnected(50)
    ).rejects.toThrow(/timeout/i)
    fetchMock.mockRestore()
  })

  // ---- P1 事件归属寻址钉子（2026-09-01，变更文档 20260901_模块0_P1事件归属寻址.md） ----
  // 冻结条款 P1-1：dispatch 判别方式 =「有 sessionID 键的治理事件走定向，无键的非治理
  // 事件维持既有广播兼容」——生产侧注入 sessionID 后治理事件从广播退化为定向分发；
  // P1-4：缺键治理事件（旧事件/补投重放）仍广播（透传 fail-open 载体），具现 fail-closed
  // 由消费侧 handleSubagentStart 归属校验承接（见 EurekaAgentService.timing.test.ts F-Q 族）。

  it('P1-1: governance events carrying sessionID are routed only to the owning channel (no broadcast)', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      responseFor([
        { sessionID: 'parent-b', type: 'subagent-start', childSessionId: 'child-1' },
        { sessionID: 'parent-b', type: 'subagent-finish' }
      ] as unknown as TestEvent[])
    )
    const stream = createStream()
    const receivedA: string[] = []
    const receivedB: string[] = []
    stream.subscribe('parent-a', (event) => receivedA.push(event.type))
    stream.subscribe('parent-b', (event) => receivedB.push(event.type))

    await flush()

    expect(receivedA).toEqual([]) // 非归属父频道不得收到（定向而非广播）
    expect(receivedB).toEqual(['subagent-start', 'subagent-finish'])
    fetchMock.mockRestore()
  })

  it('P1-4: keyless governance events keep broadcast (transit fail-open carrier)', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      responseFor([{ sessionID: '', type: 'subagent-start', childSessionId: 'child-2' } as unknown as TestEvent])
    )
    const stream = createStream()
    const receivedA: string[] = []
    const receivedB: string[] = []
    stream.subscribe('parent-a', (event) => receivedA.push(event.type))
    stream.subscribe('parent-b', (event) => receivedB.push(event.type))

    await flush()

    // 缺键治理事件广播给所有订阅者——纯转发（mapSubagentFinish/日志类）不受影响，
    // 具现副作用由消费侧归属校验 fail-closed 拦截
    expect(receivedA).toEqual(['subagent-start'])
    expect(receivedB).toEqual(['subagent-start'])
    fetchMock.mockRestore()
  })

  // ---- D-B7-A（2026-09-24 变更档 20260924_模块0_GES断连自愈看护修复.md）------------
  // 自愈不变量（三选一分支 (a)）：注入「主进程冷重启形态」（新实例仅 blackbox tap 注册、
  // 零频道订阅——relay 冷启动清零，D-B6-G 同族）后，在看护窗口内 GES 必须收敛到
  // connected 且发起建连（fetch 被调用），期间无静默死窗，无 UI invoke 参与。
  // 窗口标定：watchdogIntervalMs 注入 50ms（生产 15s——算式与测量出处见
  // GlobalEventStream.ts WATCHDOG_INTERVAL_MS 注释：底噪=RECONNECT_DELAY_MS 1s+建连<1s，
  // 7.5× 底噪；上界远小于 undici bodyTimeout 300s 空闲循环与本案 >1h 死窗）。
  // 手法：手法 4（可控时钟）——fake timers 推进看护周期，结构性触发而非 sleep 撞概率。

  it('D-B7-A red anchor 1: cold-start tap-only world self-heals within watchdog window (no channel subscribe)', async () => {
    vi.useFakeTimers()
    try {
      const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(responseFor([]))
      const stream = createStream({ watchdogIntervalMs: 50 })
      // 主进程重启形态：仅 blackbox tap 注册（blackbox/index.ts wireTruthSources:206），
      // 无任何频道订阅（invoke 驱动的 registerSessionRelay 未发生）
      stream.tap(() => {})
      // 既有纪律保持：tap 不主动（同步）建连——模块加载零网络副作用
      expect(fetchMock).not.toHaveBeenCalled()
      // 看护窗口推进（N = watchdogInterval × 1 周期）
      await vi.advanceTimersByTimeAsync(50)
      // 自愈收敛：有订阅需求（tap 在表）时 N 窗口内建连
      expect(fetchMock).toHaveBeenCalledTimes(1)
      expect(stream.isConnected).toBe(true)
      fetchMock.mockRestore()
    } finally {
      vi.useRealTimers()
    }
  })

  it('D-B7-A red anchor 2: hung connect fails closed after connect timeout and controller resets (no permanent latch)', async () => {
    // 手法 4（可控时钟——超时注入）：真实 timers + connectTimeoutMs=50 注入，
    // 挂起的建连必须在超时内失败关闭（reject），且 controller 复位（不恒置）。
    // mock 实现 fetch 标准 AbortSignal 契约（abort → reject）——契约模拟非产品镜像。
    const fetchMock = vi
      .spyOn(globalThis, 'fetch')
      .mockImplementation((_url: RequestInfo | URL, init?: RequestInit) =>
        new Promise<Response>((_, reject) => {
          const signal = init?.signal as AbortSignal
          signal.addEventListener('abort', () => reject(signal.reason ?? new Error('aborted')))
        })
      )
    const stream = createStream({ connectTimeoutMs: 50 })
    stream.subscribe('sess-a', () => {})
    // 腿1：挂起建连失败关闭（connect 超时 reject；修复前由 waiter 300ms 超时兜底 reject——
    // 二者均可 reject，区分点在腿2）
    await expect(stream.waitUntilConnected(300)).rejects.toThrow()
    // 腿2（判决腿）：controller 复位——第二次 ensureConnected 必须能再次发起并成功
    // 修复前：controller 恒置 → ensureConnected 早退 → 300ms waiter 超时 reject = FAIL
    fetchMock.mockResolvedValue(responseFor([{ sessionID: 'sess-a', type: 'delta', text: 'x' }]))
    await stream.waitUntilConnected(300)
    expect(stream.isConnected).toBe(true)
    fetchMock.mockRestore()
  })
})
