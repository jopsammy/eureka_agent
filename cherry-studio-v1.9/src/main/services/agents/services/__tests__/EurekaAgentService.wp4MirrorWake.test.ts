// F02-R10 WP4：事件驱动 mirror wake —— 主进程等待器 + 运行时 A/B 注入锁定。
//
// 观测面（器械自检）：
// - 等待器挂起数（`__getKernelBusyMirrorWaiterCountForTest`）证明等待动作确实发生；
// - GES 事件注入（`globalEventStream.dispatch`）证明事件消费路径承重；
// - `childSessionCoordinator.stop` 调用实参（spy）证明 A/B 开关的注入/不注入差异。
//
// 红线：等待器只是唤醒信号（不构造 idle）；`probeKernelBusyNearRealTime` 三态不变；
//   协调器状态机零改动（由既有 ChildSessionCoordinator.test.ts 回归覆盖）。

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  registerChildSession: vi.fn(),
  getKernelSessionMapping: vi.fn(),
  getSession: vi.fn(),
  ensureReady: vi.fn()
}))

vi.mock('@main/apiServer/utils', () => ({ getAvailableProviders: vi.fn(() => []) }))

vi.mock('@main/services/OpenCodeKernelManager', () => ({
  openCodeKernelManager: { ensureReady: hoisted.ensureReady },
  buildKernelProviderConfig: vi.fn(() => ({ key: 'mock-provider', config: { models: {} } }))
}))

vi.mock('../SessionService', () => ({
  sessionService: {
    registerChildSession: hoisted.registerChildSession,
    getKernelSessionMapping: hoisted.getKernelSessionMapping,
    getSession: hoisted.getSession,
    registerKernelMirrorSession: vi.fn()
  }
}))

type Mod = typeof import('../EurekaAgentService')

const envSnapshot = new Map<string, string | undefined>()

async function loadModuleWithEnv(env: Record<string, string> = {}): Promise<Mod> {
  for (const [key, value] of Object.entries(env)) {
    if (!envSnapshot.has(key)) envSnapshot.set(key, process.env[key])
    process.env[key] = value
  }
  vi.resetModules()
  const mod = await import('../EurekaAgentService')
  const { resetBeforeFirstPromptHandlers } = await import('../../../idepanel/sessionBaseline')
  resetBeforeFirstPromptHandlers()
  return mod
}

const loadModule = (): Promise<Mod> => loadModuleWithEnv()

function restoreEnv(): void {
  for (const [key, value] of envSnapshot) {
    if (value === undefined) delete process.env[key]
    else process.env[key] = value
  }
  envSnapshot.clear()
}

const jsonResponse = (body: unknown, status = 200): Response =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })

function dispatchEvent(mod: Mod, event: Record<string, unknown>): void {
  ;(mod.globalEventStream as unknown as { dispatch: (e: Record<string, unknown>) => void }).dispatch(event)
}

const statusEvent = (sid: string, status: string): Record<string, unknown> => ({
  type: 'session.status',
  sessionID: sid,
  data: { status }
})

interface RouterState {
  governanceInterrupts: string[]
  sessionInterrupts: string[]
  governanceStatusFetches: number
  busyFetches: number
}

function installFetchRouter(routes: {
  governanceInterrupt?: (url: string) => Response
  sessionInterrupt?: (url: string, call: number) => Response
  governanceStatus?: (url: string, call: number) => Response | Promise<Response>
  busy?: (call: number) => Response | Promise<Response>
}): RouterState {
  const state: RouterState = {
    governanceInterrupts: [],
    sessionInterrupts: [],
    governanceStatusFetches: 0,
    busyFetches: 0
  }
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    const url = String(input)
    if (/\/api\/governance\/child\/[^/]+\/interrupt$/.test(url) && init?.method === 'POST') {
      state.governanceInterrupts.push(url)
      return routes.governanceInterrupt
        ? routes.governanceInterrupt(url)
        : jsonResponse({ data: { ok: true, status: 'stopping' } })
    }
    if (/\/api\/session\/[^/]+\/interrupt$/.test(url) && init?.method === 'POST') {
      state.sessionInterrupts.push(url)
      const call = state.sessionInterrupts.length
      return routes.sessionInterrupt ? routes.sessionInterrupt(url, call) : jsonResponse({ data: { ok: true } })
    }
    if (/\/api\/governance\/child\/[^/]+\/status$/.test(url)) {
      const call = state.governanceStatusFetches + 1
      state.governanceStatusFetches = call
      return routes.governanceStatus
        ? routes.governanceStatus(url, call)
        : jsonResponse({ data: { ok: false, message: '未找到子会话对应的上交记录' } })
    }
    if (/\/api\/session\/status$/.test(url)) {
      state.busyFetches += 1
      return routes.busy ? routes.busy(state.busyFetches) : jsonResponse({ data: [] })
    }
    throw new Error(`unexpected fetch in test: ${url}`)
  })
  return state
}

/** task 类子会话 + 桥无记录 + 对账可达——短路成立的器械基线（复用 w2BusyPush 口径）。 */
function installTaskClassBaseline(routerRoutes: Parameters<typeof installFetchRouter>[0] = {}) {
  hoisted.getKernelSessionMapping.mockImplementation(async (id: string) =>
    id === 'cherry-w2-task' ? { agentId: 'eureka', agentSessionId: 'ses_w2_task' } : null
  )
  hoisted.getSession.mockResolvedValue({ configuration: { kind: 'task-child' } })
  return installFetchRouter({
    governanceInterrupt: () => jsonResponse({ data: { ok: false, message: '未找到子会话对应的上交记录' } }),
    governanceStatus: () => jsonResponse({ data: { ok: false, message: '未找到子会话对应的上交记录' } }),
    busy: () => jsonResponse({ data: ['ses_w2_task'] }),
    ...routerRoutes
  })
}

describe('F02-R10 WP4 mirror 等待器', () => {
  beforeEach(() => {
    hoisted.getKernelSessionMapping.mockReset()
    hoisted.getSession.mockReset()
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
  })
  afterEach(() => {
    vi.restoreAllMocks()
    restoreEnv()
  })

  it('目标 sid 的状态事件到达 ⇒ 立即 resolve，等待器清理无泄漏', async () => {
    const mod = await loadModule()
    mod.startStopBusyMirror()
    installFetchRouter({ busy: () => jsonResponse({ data: [] }) })

    let resolved = false
    const waiter = mod.waitForKernelBusyChange('ses_x', 1000).then(() => {
      resolved = true
    })
    // 器械自检：等待动作确实发生（挂起 1 个）
    expect(mod.__getKernelBusyMirrorWaiterCountForTest()).toBe(1)
    expect(resolved).toBe(false)

    dispatchEvent(mod, statusEvent('ses_x', 'idle'))
    await waiter
    expect(resolved).toBe(true)
    expect(mod.__getKernelBusyMirrorWaiterCountForTest()).toBe(0)
  })

  it('无事件 ⇒ 到 timeout 有界 resolve（不悬挂、清理无泄漏）', async () => {
    const mod = await loadModule()
    const started = Date.now()
    await mod.waitForKernelBusyChange('ses_none', 20)
    const elapsed = Date.now() - started
    expect(elapsed).toBeGreaterThanOrEqual(10)
    // timeout 上限 250ms（有界），不会无限等待
    expect(elapsed).toBeLessThan(250)
    expect(mod.__getKernelBusyMirrorWaiterCountForTest()).toBe(0)
  })

  it('seeding 期间到达的事件只入增量、不 resolve 等待器（非 seeding 路径才唤醒）', async () => {
    const mod = await loadModule()
    mod.startStopBusyMirror()
    let releaseFetch: ((response: Response) => void) | null = null
    installFetchRouter({
      busy: () =>
        new Promise<Response>((resolve) => {
          releaseFetch = resolve
        })
    })

    // 进入 seeding 窗口（fetch 未返回）
    const seeding = mod.getKernelBusySessionIds()
    let resolved = false
    const waiter = mod.waitForKernelBusyChange('ses_seeding', 60).then(() => {
      resolved = true
    })
    expect(mod.__getKernelBusyMirrorWaiterCountForTest()).toBe(1)

    dispatchEvent(mod, statusEvent('ses_seeding', 'idle'))
    expect(resolved).toBe(false)

    releaseFetch!(jsonResponse({ data: [] }))
    await seeding
    // seed 完成时事件已叠加进快照，但 seeding 路径不唤醒等待器
    expect(resolved).toBe(false)

    await waiter // 超时 resolve
    expect(resolved).toBe(true)
    expect(mod.__getKernelBusyMirrorWaiterCountForTest()).toBe(0)
  })
})

describe('F02-R10 WP4 运行时 A/B 注入', () => {
  beforeEach(() => {
    hoisted.getKernelSessionMapping.mockReset()
    hoisted.getSession.mockReset()
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
  })
  afterEach(() => {
    vi.restoreAllMocks()
    restoreEnv()
  })

  it('ON（默认）注入 waitForChange；OFF 不注入（逐字回退旧固定节奏）', async () => {
    const mod = await loadModuleWithEnv({
      EUREKA_STOP_CONFIRM_INTERVAL_MS: '10',
      EUREKA_STOP_CONFIRM_ATTEMPTS: '2'
    })
    installTaskClassBaseline()
    const stopSpy = vi
      .spyOn(mod.childSessionCoordinator, 'stop')
      .mockImplementation(
        async (sid: string) =>
          ({ childSessionId: sid, state: 'failed', reason: 'human_aborted' }) as never
      )

    // 默认 ON
    expect(mod.isStopMirrorWakeEnabled()).toBe(true)
    await mod.stopGovernanceChild('cherry-w2-task', 'main-wp4')
    expect(stopSpy.mock.calls.length).toBeGreaterThanOrEqual(1)
    const onOptions = stopSpy.mock.calls[0][1] as { waitForChange?: unknown } | undefined
    expect(typeof onOptions?.waitForChange).toBe('function')

    // OFF
    stopSpy.mockClear()
    mod.setStopMirrorWakeEnabled(false)
    expect(mod.isStopMirrorWakeEnabled()).toBe(false)
    await mod.stopGovernanceChild('cherry-w2-task', 'main-wp4')
    const offOptions = stopSpy.mock.calls[0][1] as { waitForChange?: unknown } | undefined
    expect(offOptions?.waitForChange).toBeUndefined()
  })
})
