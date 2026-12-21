/**
 * f43 P2 · RuntimeProviders 集成（通道 A）：真实 kernel/bridge provider 注入 P1 EurekaRuntimeManager。
 *
 * 证明 P2a/P2b 的 provider 结构上满足 `RuntimeProviders`，且 handles（kernelBaseUrl/bridgeBaseUrl）
 * 能回填到 P1 的 RuntimeHandle；不启真实核/桥。
 */
import { describe, expect, it } from 'vitest'

import {
  createUnavailableProviders,
  EurekaRuntimeManager,
  type RuntimeProviders,
  type RuntimeStepProvider,
  type StepName
} from '../EurekaRuntimeManager'
import { createBridgeRuntimeProvider } from '../BridgeRuntimeProvider'
import { createKernelRuntimeProvider } from '../KernelRuntimeProvider'

function okProvider(name: StepName): RuntimeStepProvider {
  return {
    id: name,
    ensure: async () => ({ status: 'ok' as const, detail: `${name} ok` })
  }
}

function fakeFetch(url: string) {
  if (url.includes(':5401/healthz')) return Promise.resolve({ status: 200, json: async () => ({}) })
  if (url.includes(':5401/api/health')) return Promise.resolve({ status: 200, json: async () => ({}) })
  if (url.includes(':9401/healthz')) {
    return Promise.resolve({ status: 200, json: async () => ({ pid: 321, startedAt: 1, version: 'test' }) })
  }
  return Promise.resolve({ status: 503, json: async () => ({}) })
}

describe('P2 providers ↔ P1 RuntimeProviders', () => {
  it('真实 kernel/bridge provider 注入后 handle 回填 kernelBaseUrl / bridgeBaseUrl', async () => {
    const providers: RuntimeProviders = {
      ...createUnavailableProviders(),
      kernel: createKernelRuntimeProvider({
        env: () => ({ EUREKA_KERNEL_BASE_URL: 'http://127.0.0.1:5401' }),
        fetch: fakeFetch as never,
        isPidAlive: () => true,
        writeSidecar: () => {},
        logger: { info: () => {}, warn: () => {}, error: () => {} }
      }),
      bridge: createBridgeRuntimeProvider({
        env: () => ({}),
        readSidecar: () => ({ ready: true, pid: 321, bridgePort: 9401 }),
        isPidAlive: () => true,
        fetch: fakeFetch as never,
        writeSidecar: () => {},
        logger: { info: () => {}, warn: () => {}, error: () => {} }
      }),
      api: okProvider('api'),
      models: okProvider('models'),
      agent: okProvider('agent'),
      activation: okProvider('activation'),
      governance: {
        id: 'governance',
        ensure: async () => ({ status: 'ok' as const, handshake: true, firstPromptAccepted: true })
      }
    }

    const mgr = new EurekaRuntimeManager({
      providers,
      getAvailableMemoryMb: () => 16_384,
      yieldToEventLoop: () => Promise.resolve(),
      env: () => ({ EUREKA_LAZY_RUNTIME: '1' }),
      eventSink: { emit: () => {} },
      generateOperationId: () => 'op-p2',
      generateRunId: () => 'run@f43p2-test',
      tag: 'test',
      logger: { info: () => {}, warn: () => {}, error: () => {} }
    })

    const handle = await mgr.ensureEurekaRuntime({
      trigger: 'click',
      requestId: 'req-p2',
      appInstanceId: 'app-p2',
      configFingerprint: 'fp-p2',
      priority: 'foreground'
    })

    expect(handle.state).toBe('ready')
    expect(handle.handles.kernelBaseUrl).toBe('http://127.0.0.1:5401')
    expect(handle.handles.bridgeBaseUrl).toBe('http://127.0.0.1:9401')
    expect(handle.steps.kernel.status).toBe('ok')
    expect(handle.steps.bridge.status).toBe('ok')
  })
})
