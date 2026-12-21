/**
 * f43 P1 · IPC 契约测试：main ↔ preload 通道逐字一致 + handler 注册幂等 + 默认关闭语义。
 *
 * 依据：EXECUTION_GUIDE §5（`eureka-runtime:ensure/status/events`）；§12（EUREKA_LAZY_RUNTIME=0 回退）。
 * 通道以字面量表达（先例 EurekaLocalModelService），故此处直接核对常量值与 preload 源码字面量。
 */
import { beforeAll, describe, expect, it, vi } from 'vitest'

import { ipcMain } from 'electron'

import {
  type EnsureEurekaRuntimeOptions,
  EUREKA_RUNTIME_CHANNELS,
  EUREKA_RUNTIME_EVENT_SCHEMA,
  EUREKA_RUNTIME_EVENT_TYPES,
  EurekaRuntimeManager,
  type RuntimeHandle,
  type RuntimeProviders,
  type RuntimeStepProvider,
  type StepName
} from '../EurekaRuntimeManager'

const CHANNELS = ['eureka-runtime:ensure', 'eureka-runtime:status', 'eureka-runtime:events'] as const

let realFs: typeof import('node:fs')

beforeAll(async () => {
  // tests/main.setup.ts 全局 mock 了 node:fs；读取真实 preload 源码需 importActual。
  realFs = await vi.importActual<typeof import('node:fs')>('node:fs')
})

function makeProviders(): RuntimeProviders {
  const make = (name: StepName): RuntimeStepProvider => ({
    id: name,
    ensure: () => Promise.resolve({ status: 'ok' as const })
  })
  return {
    kernel: { ...make('kernel'), kind: 'kernel' },
    bridge: { ...make('bridge'), kind: 'bridge' },
    api: make('api'),
    models: make('models'),
    agent: make('agent'),
    activation: make('activation'),
    governance: make('governance')
  }
}

function makeManager(env: Record<string, string | undefined>): EurekaRuntimeManager {
  return new EurekaRuntimeManager({
    providers: makeProviders(),
    getAvailableMemoryMb: () => 16_384,
    yieldToEventLoop: () => Promise.resolve(),
    env: () => env,
    eventSink: { emit: () => {} },
    tag: 'ipc-test',
    logger: { info: () => {}, warn: () => {}, error: () => {} }
  })
}

function opts(overrides: Partial<EnsureEurekaRuntimeOptions> = {}): EnsureEurekaRuntimeOptions {
  return {
    trigger: 'click',
    requestId: 'req-1',
    appInstanceId: 'app-ipc',
    configFingerprint: 'fp-ipc',
    priority: 'foreground',
    ...overrides
  }
}

describe('f43 P1 IPC 契约', () => {
  it('main 通道常量与冻结契约逐字一致', () => {
    expect(EUREKA_RUNTIME_CHANNELS).toEqual({
      ensure: 'eureka-runtime:ensure',
      status: 'eureka-runtime:status',
      events: 'eureka-runtime:events'
    })
    expect(EUREKA_RUNTIME_EVENT_SCHEMA).toBe('eureka-runtime-event/v0.1')
    expect(EUREKA_RUNTIME_EVENT_TYPES).toContain('eureka_ready')
  })

  it('preload/index.ts 逐字使用同一组字面量通道', () => {
    const source = realFs.readFileSync(`${process.cwd()}/src/preload/index.ts`, 'utf8')
    for (const channel of CHANNELS) {
      expect(source.includes(`'${channel}'`)).toBe(true)
    }
    expect(source).toContain('eurekaRuntime:')
    expect(source).toContain('ipcRenderer.invoke(\'eureka-runtime:ensure\'')
  })

  it('registerIpcHandlers 注册三通道且幂等', () => {
    const handleMock = (ipcMain as unknown as { handle: { mock: { calls: Array<[string, unknown]> } } }).handle
    handleMock.mock.calls.length = 0
    const mgr = makeManager({})
    mgr.registerIpcHandlers()
    mgr.registerIpcHandlers()
    const registered = handleMock.mock.calls.map((call) => call[0])
    expect(registered.filter((channel) => (CHANNELS as readonly string[]).includes(channel))).toEqual([
      'eureka-runtime:ensure',
      'eureka-runtime:status',
      'eureka-runtime:events'
    ])
  })

  it('ensure handler：默认关闭返回 envelope {success:true, data.state=blocked}', async () => {
    const handleMock = (ipcMain as unknown as { handle: { mock: { calls: Array<[string, unknown]> } } }).handle
    handleMock.mock.calls.length = 0
    const mgr = makeManager({}) // EUREKA_LAZY_RUNTIME 未设 = 关闭
    mgr.registerIpcHandlers()
    const call = handleMock.mock.calls.find((entry) => entry[0] === 'eureka-runtime:ensure')
    expect(call).toBeTruthy()
    const handler = call![1] as (_event: unknown, options: EnsureEurekaRuntimeOptions) => Promise<{
      success: boolean
      data?: RuntimeHandle
      error?: string
    }>
    const result = await handler({}, opts())
    expect(result.success).toBe(true)
    expect(result.data?.state).toBe('blocked')
    expect(result.data?.error?.code).toBe('lazy_runtime_disabled')
  })
})
