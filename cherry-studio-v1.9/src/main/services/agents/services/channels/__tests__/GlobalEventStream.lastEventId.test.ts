/**
 * R1（Cherry 侧）全局事件流断线续接锚点测试：GlobalEventStream 记录最近有效事件 id
 * （桥下游帧顶层 additive `id` = 源 raw event_id；兼容 `event_id`），断流重连时带
 * `Last-Event-ID` 请求头，使桥/核补齐断窗期间事件。
 *
 * 红先证口径：旧实现 `connect()` 不带任何请求头 → 首次断流重连 header 断言失败。
 */
import { afterEach, describe, expect, it, vi } from 'vitest'

import { GlobalEventStream } from '../GlobalEventStream'

type TestEvent = {
  id?: string
  event_id?: string
  sessionID?: string
  type: string
  text?: string
}

const encoder = new TextEncoder()

const frame = (event: TestEvent): string => `data: ${JSON.stringify(event)}\n\n`

const sseResponse = (frames: string[]): Response => {
  const stream = new ReadableStream<Uint8Array>({
    start(controller) {
      for (const f of frames) controller.enqueue(encoder.encode(f))
      controller.close()
    }
  })
  return new Response(stream, { status: 200 })
}

/** 保持打开（consume 停在 reader.read）——用于稳定停在当前连接、不再触发重连。 */
const hangingResponse = (): Response => {
  const stream = new ReadableStream<Uint8Array>({})
  return new Response(stream, { status: 200 })
}

const controlledResponse = (): {
  response: Response
  controller: ReadableStreamDefaultController<Uint8Array>
} => {
  let controller!: ReadableStreamDefaultController<Uint8Array>
  const stream = new ReadableStream<Uint8Array>({
    start(c) {
      controller = c
    }
  })
  return { response: new Response(stream, { status: 200 }), controller }
}

const flush = async (rounds = 30): Promise<void> => {
  for (let i = 0; i < rounds; i++) await Promise.resolve()
}

const headerOfCall = (call: unknown[] | undefined): string | null => {
  const init = call?.[1] as RequestInit | undefined
  const headers = init?.headers as Record<string, string> | undefined
  if (!headers) return null
  return headers['Last-Event-ID'] ?? headers['last-event-id'] ?? null
}

const createStream = (extra?: { connectTimeoutMs?: number; watchdogIntervalMs?: number }) =>
  new GlobalEventStream<TestEvent>({
    bridgeBaseUrl: () => 'http://bridge',
    decodeFrame: (raw) => {
      const line = raw
        .split(/\r?\n/)
        .find((l) => l.startsWith('data:'))
      if (!line) return undefined
      try {
        return JSON.parse(line.slice('data:'.length).trimStart()) as TestEvent
      } catch {
        return undefined
      }
    },
    getSessionId: (event) => event.sessionID ?? '',
    ...extra
  })

describe('GlobalEventStream — R1 Last-Event-ID 断线续接锚点', () => {
  afterEach(() => {
    vi.useRealTimers()
    vi.restoreAllMocks()
  })

  it('首连不带 Last-Event-ID；收到带 id 帧后断流，重连携带最后有效 id', async () => {
    vi.useFakeTimers()
    const fetchMock = vi
      .spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(
        sseResponse([
          frame({ id: 'evt_1', sessionID: 'sess-a', type: 'delta', text: 'one' }),
          frame({ id: 'evt_2', sessionID: 'sess-a', type: 'delta', text: 'two' })
        ])
      )
      .mockResolvedValueOnce(hangingResponse())

    const stream = createStream()
    stream.subscribe('sess-a', () => {})
    await flush()

    expect(fetchMock).toHaveBeenCalledTimes(1)
    expect(headerOfCall(fetchMock.mock.calls[0])).toBeNull()

    await vi.advanceTimersByTimeAsync(1000)
    await flush()

    expect(fetchMock.mock.calls.length).toBeGreaterThanOrEqual(2)
    expect(headerOfCall(fetchMock.mock.calls[1])).toBe('evt_2')
  })

  it('多帧取最后有效 id；无 id 帧不覆盖；优先顶层 id、兼容 event_id；损坏帧不破坏；重连后新 id 更新', async () => {
    vi.useFakeTimers()
    const received: string[] = []
    const fetchMock = vi
      .spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(
        sseResponse([
          'data: {not-json\n\n',
          frame({ id: 'evt_a', sessionID: 'sess-a', type: 'delta', text: 'a' }),
          frame({ sessionID: 'sess-a', type: 'delta', text: 'no-id' }),
          frame({ id: 'evt_b', event_id: 'evt_ignored', sessionID: 'sess-a', type: 'delta', text: 'b' }),
          frame({ event_id: 'evt_legacy', sessionID: 'sess-a', type: 'delta', text: 'legacy' })
        ])
      )
      .mockResolvedValueOnce(
        sseResponse([
          frame({ sessionID: 'sess-a', type: 'delta', text: 'still-no-id' }),
          frame({ id: 'evt_c', sessionID: 'sess-a', type: 'delta', text: 'c' })
        ])
      )
      .mockResolvedValueOnce(hangingResponse())

    const stream = createStream({ watchdogIntervalMs: 60_000 })
    stream.subscribe('sess-a', (event) => received.push(String(event.text)))
    await flush()

    expect(headerOfCall(fetchMock.mock.calls[0])).toBeNull()

    await vi.advanceTimersByTimeAsync(1000)
    await flush()
    expect(headerOfCall(fetchMock.mock.calls[1])).toBe('evt_legacy')

    await vi.advanceTimersByTimeAsync(1000)
    await flush()
    expect(headerOfCall(fetchMock.mock.calls[2])).toBe('evt_c')

    expect(received).toEqual(['a', 'no-id', 'b', 'legacy', 'still-no-id', 'c'])
  })

  it('外部 abort 时不重连（既有语义保持）', async () => {
    vi.useFakeTimers()
    const fetchMock = vi
      .spyOn(globalThis, 'fetch')
      .mockImplementation((_url: RequestInfo | URL, init?: RequestInit) =>
        new Promise<Response>((_, reject) => {
          const signal = init?.signal as AbortSignal
          signal.addEventListener('abort', () => reject(signal.reason ?? new Error('aborted')))
        })
      )
    const stream = createStream({ watchdogIntervalMs: 60_000 })
    stream.subscribe('sess-a', () => {})
    await flush()

    const controller = (stream as unknown as { controller: AbortController | null }).controller
    expect(controller).toBeTruthy()
    controller!.abort()
    await flush()

    await vi.advanceTimersByTimeAsync(5000)
    await flush()

    expect(fetchMock).toHaveBeenCalledTimes(1)
  })

  it('兼容 decodeFrame 消费与 waitUntilConnected/setConnected；断流后可再次就绪', async () => {
    vi.useFakeTimers()
    const first = controlledResponse()
    const fetchMock = vi
      .spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(first.response)
      .mockResolvedValueOnce(hangingResponse())
    const stream = createStream({ watchdogIntervalMs: 60_000 })
    const received: string[] = []
    stream.subscribe('sess-a', (event) => received.push(event.type))

    await stream.waitUntilConnected(1000)
    expect(stream.isConnected).toBe(true)

    first.controller.enqueue(encoder.encode(frame({ id: 'evt_1', sessionID: 'sess-a', type: 'delta' })))
    await flush()
    expect(received).toEqual(['delta'])

    first.controller.close()
    await flush()
    expect(stream.isConnected).toBe(false)

    await vi.advanceTimersByTimeAsync(1000)
    await flush()
    expect(headerOfCall(fetchMock.mock.calls[1])).toBe('evt_1')
    await stream.waitUntilConnected(1000)
    expect(stream.isConnected).toBe(true)
  })

  it('旧连接迟到帧不污染 lastEventId、不覆盖新连接状态（controller 身份守卫）', async () => {
    const stream = createStream()
    const internal = stream as unknown as {
      controller: AbortController | null
      lastEventId: string | null
      setConnected: (value: boolean) => void
      consume: (response: Response, controller: AbortController) => Promise<void>
    }
    const newController = new AbortController()
    internal.controller = newController
    internal.setConnected(true)

    const oldController = new AbortController()
    const old = controlledResponse()
    const consuming = internal.consume(old.response, oldController)

    old.controller.enqueue(encoder.encode(frame({ id: 'evt_stale', sessionID: 'sess-a', type: 'delta' })))
    await flush()
    expect(internal.lastEventId).toBeNull()

    old.controller.close()
    await consuming
    expect(internal.controller).toBe(newController)
    expect(stream.isConnected).toBe(true)
  })
})
