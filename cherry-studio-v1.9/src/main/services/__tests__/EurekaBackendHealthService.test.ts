/**
 * EurekaBackendHealthService —— f48 W1 / A1（FC1）主进程单测。
 *
 * 覆盖：healthz 200（kernel / bridge-only）/ 404 / 超时 / 双后端组合 → orange/gray；
 * 解析 baseUrl 不硬编码；状态无变化不重复发事件；切换在 ≤ 一个轮询周期内；stop 停止轮询。
 * 红先证（两跑制）：RED = 反事实断言「healthz 200 应判 gray」必须失败；GREEN = 正向断言通过。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { EurekaBackendHealthService, resolveBackendBaseUrls } from '../EurekaBackendHealthService'
import type {
  BackendHealthState,
  EurekaBackendHandles,
  EurekaRuntimePortsLike
} from '../EurekaBackendHealthService'

type Behavior = number | 'hang' | 'throw'
type FetchMock = ReturnType<typeof vi.fn> & typeof fetch

function makeFetch(behaviors: Record<string, Behavior>): FetchMock {
  return vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input.toString()
    const behavior = behaviors[url]
    if (behavior === 'hang') {
      return new Promise<Response>((_resolve, reject) => {
        const signal = init?.signal
        if (signal?.aborted) {
          reject(new Error('aborted'))
          return
        }
        signal?.addEventListener('abort', () => reject(new Error('aborted')), { once: true })
      })
    }
    if (behavior === undefined || behavior === 'throw') {
      return Promise.reject(new Error('boom'))
    }
    return Promise.resolve({ ok: behavior >= 200 && behavior < 300, status: behavior } as Response)
  }) as unknown as FetchMock
}

const KERNEL_BASE = 'http://127.0.0.1:54321'
const BRIDGE_BASE = 'http://127.0.0.1:54322'
const KERNEL_URL = `${KERNEL_BASE}/healthz`
const BRIDGE_URL = `${BRIDGE_BASE}/healthz`

function handles(overrides: Partial<EurekaBackendHandles> = {}): EurekaBackendHandles {
  return { kernelBaseUrl: KERNEL_BASE, bridgeBaseUrl: BRIDGE_BASE, ...overrides }
}

interface CreateServiceOptions {
  pollIntervalMs?: number
  timeoutMs?: number
  env?: Record<string, string | undefined>
  readRuntimePorts?: () => EurekaRuntimePortsLike | null
  readBridgeActualBase?: () => string | null
  resolveExpectedKernelBaseUrl?: () => string | null
  resolveExpectedBridgeBaseUrl?: () => string | null
}

function createService(
  fetchImpl: typeof fetch,
  resolveHandles: () => EurekaBackendHandles = () => handles(),
  options: CreateServiceOptions = {}
) {
  // 默认把回退源隔离为「空」——避免测试读真实 env / runtime_ports / sidecar（可复算、无环境耦合）。
  return new EurekaBackendHealthService({
    resolveHandles,
    fetchImpl,
    pollIntervalMs: options.pollIntervalMs ?? 1000,
    timeoutMs: options.timeoutMs ?? 200,
    env: options.env ?? {},
    readRuntimePorts: options.readRuntimePorts ?? (() => null),
    readBridgeActualBase: options.readBridgeActualBase ?? (() => null),
    resolveExpectedKernelBaseUrl: options.resolveExpectedKernelBaseUrl ?? (() => null),
    resolveExpectedBridgeBaseUrl: options.resolveExpectedBridgeBaseUrl ?? (() => null)
  })
}

async function flush(): Promise<void> {
  await vi.advanceTimersByTimeAsync(0)
}

beforeEach(() => {
  vi.useFakeTimers()
})

afterEach(() => {
  vi.useRealTimers()
  vi.restoreAllMocks()
})

describe('FC1 · healthz 组合 → orange/gray', () => {
  it('kernel healthz 200 → orange', async () => {
    const fetchImpl = makeFetch({ [KERNEL_URL]: 200, [BRIDGE_URL]: 404 })
    const service = createService(fetchImpl)
    const states: BackendHealthState[] = []
    service.onHealthChange((state) => states.push(state))

    service.start()
    await flush()

    expect(service.getState()).toBe('orange')
    expect(states).toEqual(['orange'])
    service.stop()
  })

  it('bridge-only healthz 200 → orange', async () => {
    const fetchImpl = makeFetch({ [KERNEL_URL]: 404, [BRIDGE_URL]: 200 })
    const service = createService(fetchImpl)

    service.start()
    await flush()

    expect(service.getState()).toBe('orange')
    service.stop()
  })

  it('双后端皆不可达（404 + 异常）→ gray 且不发变更事件', async () => {
    const fetchImpl = makeFetch({ [KERNEL_URL]: 404, [BRIDGE_URL]: 'throw' })
    const service = createService(fetchImpl)
    const states: BackendHealthState[] = []
    service.onHealthChange((state) => states.push(state))

    service.start()
    await flush()

    expect(service.getState()).toBe('gray')
    expect(states).toEqual([])
    service.stop()
  })

  it('双后端组合：任一 200 → orange；皆不可达 → gray', async () => {
    const cases: Array<{ behaviors: Record<string, Behavior>; expected: BackendHealthState }> = [
      { behaviors: { [KERNEL_URL]: 200, [BRIDGE_URL]: 500 }, expected: 'orange' },
      { behaviors: { [KERNEL_URL]: 404, [BRIDGE_URL]: 200 }, expected: 'orange' },
      { behaviors: { [KERNEL_URL]: 500, [BRIDGE_URL]: 404 }, expected: 'gray' }
    ]

    for (const testCase of cases) {
      const service = createService(makeFetch(testCase.behaviors))
      service.start()
      await flush()
      expect(service.getState()).toBe(testCase.expected)
      service.stop()
    }
  })

  it('healthz 超时 → gray（切换在一个轮询周期 + 超时窗内）', async () => {
    const behaviors: Record<string, Behavior> = { [KERNEL_URL]: 200, [BRIDGE_URL]: 404 }
    const fetchImpl = makeFetch(behaviors)
    const service = createService(fetchImpl, () => handles(), { pollIntervalMs: 1000, timeoutMs: 200 })
    const states: BackendHealthState[] = []
    service.onHealthChange((state) => states.push(state))

    service.start()
    await flush()
    expect(service.getState()).toBe('orange')

    behaviors[KERNEL_URL] = 'hang'
    behaviors[BRIDGE_URL] = 'hang'
    await vi.advanceTimersByTimeAsync(1000)
    await vi.advanceTimersByTimeAsync(200)

    expect(service.getState()).toBe('gray')
    expect(states).toEqual(['orange', 'gray'])
    service.stop()
  })
})

describe('FC1 · 解析 baseUrl（不硬编码端口 / 不按进程名）', () => {
  it('只探 resolveHandles 返回的 baseUrl + /healthz', async () => {
    const fetchImpl = makeFetch({ [KERNEL_URL]: 200, [BRIDGE_URL]: 404 })
    const service = createService(fetchImpl)

    service.start()
    await flush()

    const urls = fetchImpl.mock.calls.map((call: unknown[]) => String(call[0]))
    expect(urls).toEqual([KERNEL_URL, BRIDGE_URL])
    expect(urls.some((url: string) => url.includes('4096') || url.includes('23336'))).toBe(false)
    service.stop()
  })

  it('未解析到任何后端 → gray（不 fetch、不崩）', async () => {
    const fetchImpl = makeFetch({})
    const service = createService(fetchImpl, () => ({}))
    const states: BackendHealthState[] = []
    service.onHealthChange((state) => states.push(state))

    service.start()
    await flush()

    expect(service.getState()).toBe('gray')
    expect(states).toEqual([])
    expect(fetchImpl).not.toHaveBeenCalled()
    service.stop()
  })

  it('resolveHandles 抛错 → gray（不崩）', async () => {
    const fetchImpl = makeFetch({})
    const service = createService(fetchImpl, () => {
      throw new Error('runtime not ready')
    })

    service.start()
    await flush()

    expect(service.getState()).toBe('gray')
    service.stop()
  })
})

describe('FC1 · base URL 回退（handles 空 → env / runtime_ports）', () => {
  const ENV_KEYS = ['EUREKA_KERNEL_BASE_URL', 'EUREKA_BRIDGE_BASE_URL'] as const

  afterEach(() => {
    for (const key of ENV_KEYS) delete process.env[key]
  })

  it('env 提供 baseUrl（handles 为空）且 healthz 200 → orange（不判灰）', async () => {
    process.env.EUREKA_KERNEL_BASE_URL = KERNEL_BASE
    process.env.EUREKA_BRIDGE_BASE_URL = BRIDGE_BASE
    const fetchImpl = makeFetch({ [KERNEL_URL]: 200, [BRIDGE_URL]: 404 })
    const service = new EurekaBackendHealthService({
      resolveHandles: () => ({}),
      fetchImpl,
      pollIntervalMs: 1000,
      timeoutMs: 200
    })

    service.start()
    await flush()

    // 反事实：真实后端 200，若判 gray 即健康感知失真（本断言在修复前失败）。
    expect(service.getState()).toBe('orange')
    expect(service.getSnapshot()).toMatchObject({ kernelReachable: true, bridgeReachable: false })
    service.stop()
  })

  it('runtime_ports（同实例 tag）提供 kernel/bridge 实际口 → 探该口 → orange', async () => {
    const KERNEL_PORT = 23656
    const BRIDGE_PORT = 9090
    const fetchImpl = makeFetch({
      [`http://127.0.0.1:${KERNEL_PORT}/healthz`]: 200,
      [`http://127.0.0.1:${BRIDGE_PORT}/healthz`]: 404
    })
    const service = createService(fetchImpl, () => ({}), {
      readRuntimePorts: () => ({ instanceTag: 'self-iteration-320', ports: { kernel: KERNEL_PORT, bridge: BRIDGE_PORT } })
    })

    service.start()
    await flush()

    const urls = fetchImpl.mock.calls.map((call: unknown[]) => String(call[0]))
    expect(urls).toEqual([`http://127.0.0.1:${KERNEL_PORT}/healthz`, `http://127.0.0.1:${BRIDGE_PORT}/healthz`])
    expect(service.getState()).toBe('orange')
    service.stop()
  })

  it('bridge sidecar 实际 base（runtime_ports 缺失时）→ 探 sidecar → orange', async () => {
    const SIDECAR_BASE = 'http://127.0.0.1:9099'
    const fetchImpl = makeFetch({ [`${SIDECAR_BASE}/healthz`]: 200 })
    const service = createService(fetchImpl, () => ({}), {
      readRuntimePorts: () => null,
      readBridgeActualBase: () => SIDECAR_BASE
    })

    service.start()
    await flush()

    expect(fetchImpl).toHaveBeenCalledTimes(1)
    expect(fetchImpl.mock.calls[0][0]).toBe(`${SIDECAR_BASE}/healthz`)
    expect(service.getState()).toBe('orange')
    service.stop()
  })

  it('双后端皆不可达（env 有值但 404/异常）→ gray', async () => {
    process.env.EUREKA_KERNEL_BASE_URL = KERNEL_BASE
    process.env.EUREKA_BRIDGE_BASE_URL = BRIDGE_BASE
    const fetchImpl = makeFetch({ [KERNEL_URL]: 404, [BRIDGE_URL]: 'throw' })
    const service = createService(fetchImpl, () => ({}))

    service.start()
    await flush()

    expect(service.getState()).toBe('gray')
    service.stop()
  })

  it('所有来源缺失 → gray（不 fetch / 不默认 200）', async () => {
    const fetchImpl = makeFetch({})
    const service = createService(fetchImpl, () => ({}))

    service.start()
    await flush()

    expect(service.getState()).toBe('gray')
    expect(fetchImpl).not.toHaveBeenCalled()
    service.stop()
  })
})

describe('FC1 · resolveBackendBaseUrls 优先级（纯函数）', () => {
  it('① handles 最优先（压过 env / runtime_ports / expected）', () => {
    const out = resolveBackendBaseUrls({
      handles: { kernelBaseUrl: 'http://127.0.0.1:1111', bridgeBaseUrl: 'http://127.0.0.1:2222' },
      env: { EUREKA_KERNEL_BASE_URL: 'http://127.0.0.1:3333', EUREKA_BRIDGE_BASE_URL: 'http://127.0.0.1:4444' },
      runtimePorts: { ports: { kernel: 5555, bridge: 6666 } },
      expectedKernelBaseUrl: 'http://127.0.0.1:7777',
      expectedBridgeBaseUrl: 'http://127.0.0.1:8888'
    })
    expect(out).toEqual({ kernelBaseUrl: 'http://127.0.0.1:1111', bridgeBaseUrl: 'http://127.0.0.1:2222' })
  })

  it('② handles 空 → env（kernel/bridge 各自独立回退）', () => {
    const out = resolveBackendBaseUrls({
      handles: { kernelBaseUrl: 'http://127.0.0.1:1111' },
      env: { EUREKA_BRIDGE_BASE_URL: 'http://127.0.0.1:4444' },
      runtimePorts: { ports: { kernel: 5555, bridge: 6666 } }
    })
    expect(out.kernelBaseUrl).toBe('http://127.0.0.1:1111')
    expect(out.bridgeBaseUrl).toBe('http://127.0.0.1:4444')
  })

  it('③ env 空 → runtime_ports 实际口（kernel/bridge）', () => {
    const out = resolveBackendBaseUrls({
      handles: {},
      env: {},
      runtimePorts: { ports: { kernel: 23656, bridge: 9090 } }
    })
    expect(out).toEqual({ kernelBaseUrl: 'http://127.0.0.1:23656', bridgeBaseUrl: 'http://127.0.0.1:9090' })
  })

  it('③ bridge sidecar 优先于 runtime_ports 投影', () => {
    const out = resolveBackendBaseUrls({
      handles: {},
      env: {},
      runtimePorts: { ports: { bridge: 6666 } },
      bridgeActualBase: 'http://127.0.0.1:9099'
    })
    expect(out.bridgeBaseUrl).toBe('http://127.0.0.1:9099')
  })

  it('④ 仅端口谱期望口可用时使用；尾部斜杠归一化', () => {
    const out = resolveBackendBaseUrls({
      handles: {},
      env: { EUREKA_KERNEL_BASE_URL: 'http://127.0.0.1:1234/' },
      runtimePorts: null,
      expectedKernelBaseUrl: 'http://127.0.0.1:7777',
      expectedBridgeBaseUrl: 'http://127.0.0.1:8888/'
    })
    expect(out.kernelBaseUrl).toBe('http://127.0.0.1:1234')
    expect(out.bridgeBaseUrl).toBe('http://127.0.0.1:8888')
  })

  it('⑤ 全缺失 → 两后端皆 undefined（unreachable，非默认口）', () => {
    expect(resolveBackendBaseUrls({ handles: {}, env: {}, runtimePorts: null })).toEqual({
      kernelBaseUrl: undefined,
      bridgeBaseUrl: undefined
    })
  })
})

describe('FC1 · 事件语义与轮询周期', () => {
  it('状态无变化不重复发事件', async () => {
    const fetchImpl = makeFetch({ [KERNEL_URL]: 200, [BRIDGE_URL]: 404 })
    const service = createService(fetchImpl)
    const states: BackendHealthState[] = []
    service.onHealthChange((state) => states.push(state))

    service.start()
    await flush()
    await vi.advanceTimersByTimeAsync(1000)
    await vi.advanceTimersByTimeAsync(1000)

    expect(service.getState()).toBe('orange')
    expect(states).toEqual(['orange'])
    service.stop()
  })

  it('后端恢复在一个轮询周期内被检测（gray → orange）', async () => {
    const behaviors: Record<string, Behavior> = { [KERNEL_URL]: 404, [BRIDGE_URL]: 404 }
    const fetchImpl = makeFetch(behaviors)
    const service = createService(fetchImpl, () => handles(), { pollIntervalMs: 1000, timeoutMs: 200 })
    const states: BackendHealthState[] = []
    service.onHealthChange((state) => states.push(state))

    service.start()
    await flush()
    expect(service.getState()).toBe('gray')
    expect(states).toEqual([])

    behaviors[KERNEL_URL] = 200
    await vi.advanceTimersByTimeAsync(1000)

    expect(service.getState()).toBe('orange')
    expect(states).toEqual(['orange'])
    service.stop()
  })

  it('stop 后不再轮询（fetch 调用数冻结）', async () => {
    const fetchImpl = makeFetch({ [KERNEL_URL]: 200, [BRIDGE_URL]: 404 })
    const service = createService(fetchImpl)

    service.start()
    await flush()
    const callsAfterStart = fetchImpl.mock.calls.length
    service.stop()
    await vi.advanceTimersByTimeAsync(5000)

    expect(fetchImpl.mock.calls.length).toBe(callsAfterStart)
  })

  it('取消订阅后不再收到事件', async () => {
    const behaviors: Record<string, Behavior> = { [KERNEL_URL]: 404, [BRIDGE_URL]: 404 }
    const fetchImpl = makeFetch(behaviors)
    const service = createService(fetchImpl)
    const states: BackendHealthState[] = []
    const unsubscribe = service.onHealthChange((state) => states.push(state))

    service.start()
    await flush()
    unsubscribe()
    behaviors[KERNEL_URL] = 200
    await vi.advanceTimersByTimeAsync(1000)

    expect(service.getState()).toBe('orange')
    expect(states).toEqual([])
    service.stop()
  })
})
