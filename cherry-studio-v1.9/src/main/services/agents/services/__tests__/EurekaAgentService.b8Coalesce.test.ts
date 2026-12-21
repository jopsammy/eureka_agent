// F20 B8 收敛压缩（C1 busy 快照合并 + C2 预检去重）—— 红先证两跑制 + 器械自检
//
// 变更文档：.trae/documents/20261008_模块0_F20B8收敛压缩.md
// 依据：test_reports/f20_live/b6/b63d_segmentation.md（b63d 段账 tail 主导）
//   + b6_3c_defect_and_latency_analysis.md §B.4（C1/C2）
//
// 红先证（两跑制）：本文件对【默认 env】运行 = GREEN（全绿）；对
//   `EUREKA_STOP_BUSY_COALESCE_MS=off EUREKA_STOP_PRECHECK_DEDUP_MS=off`（= 改前行为）
//   运行 = RED（B8-CO-1/2/3、B8-DD-1 抛 AssertionError ⇒ 判据非恒真）。回退开关用例
//   （B8-CO-4 / B8-DD-2）自带 env，两跑均绿（证明 off 分支逐字节回退）。
//
// 器械自检（I7）：全部断言锚定 fetch 路由器计数 / 返回列表（可复算观测面），每条判据
//   附「观测动作发生性」计数（>0）；路由器未匹配 URL 抛错（防静默假绿）。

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

const delayResponse = (ms: number, body: unknown): Promise<Response> =>
  new Promise((resolve) => setTimeout(() => resolve(jsonResponse(body)), ms))

interface RouterState {
  governanceStatusFetches: number
  busyFetches: number
  sessionInterrupts: string[]
}

function installFetchRouter(routes: {
  governanceStatus?: (url: string, call: number) => Response | Promise<Response>
  busy?: (call: number) => Response | Promise<Response>
}): RouterState {
  const state: RouterState = { governanceStatusFetches: 0, busyFetches: 0, sessionInterrupts: [] }
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    const url = String(input)
    if (/\/api\/session\/[^/]+\/interrupt$/.test(url) && init?.method === 'POST') {
      state.sessionInterrupts.push(url)
      return jsonResponse({ data: { ok: true } })
    }
    if (/\/api\/governance\/child\/[^/]+\/status$/.test(url)) {
      state.governanceStatusFetches += 1
      return routes.governanceStatus
        ? routes.governanceStatus(url, state.governanceStatusFetches)
        : jsonResponse({ data: { ok: false, message: '未找到子会话对应的上交记录' } })
    }
    // R15 W1-E3：停止确认 fresh 读拼 `?fresh=1`（add-only），器械匹配同时覆盖两种形态。
    if (/\/api\/session\/status(?:\?|$)/.test(url)) {
      state.busyFetches += 1
      return routes.busy ? routes.busy(state.busyFetches) : jsonResponse({ data: [] })
    }
    throw new Error(`unexpected fetch in test: ${url}`)
  })
  return state
}

describe('B8/C1 核 busy 快照合并（单飞 + 短 TTL）', () => {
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

  it('B8-CO-1 并发两路 coalesced 调用 ⇒ 恰一次桥 GET（单飞合并）', async () => {
    const mod = await loadModule()
    const router = installFetchRouter({ busy: () => delayResponse(120, { data: ['ses_x'] }) })
    const [a, b] = await Promise.all([
      mod.getKernelBusySessionIdsCoalesced(),
      mod.getKernelBusySessionIdsCoalesced()
    ])
    // 器械自检：两路返回均在场且等值（观测动作发生性）
    expect(a).toEqual(['ses_x'])
    expect(b).toEqual(['ses_x'])
    // 红主断言（RED=off 时红）：单飞 ⇒ 在途仅一次 GET（改前每路各发 = 2）
    expect(router.busyFetches).toBe(1)
  }, 10_000)

  it('B8-CO-2 TTL 内二次（非并发）调用复用快照 ⇒ 仍一次桥 GET', async () => {
    const mod = await loadModule()
    const router = installFetchRouter({ busy: () => jsonResponse({ data: ['ses_x'] }) })
    const first = await mod.getKernelBusySessionIdsCoalesced()
    const second = await mod.getKernelBusySessionIdsCoalesced()
    expect(first).toEqual(['ses_x'])
    expect(second).toEqual(['ses_x'])
    expect(router.busyFetches).toBe(1)
  }, 10_000)

  it('B8-CO-3 「恒 busy 不得误报 idle」+ TTL 过期后核真值可见', async () => {
    const mod = await loadModule()
    let list = ['ses_x']
    const router = installFetchRouter({ busy: () => jsonResponse({ data: list }) })
    const first = await mod.getKernelBusySessionIdsCoalesced()
    expect(first).toContain('ses_x') // 真实响应在场
    // TTL 内：合并只复用**真实快照**，绝不凭空返回 idle（[]）——恒 busy 不得被伪造成 idle。
    list = []
    const within = await mod.getKernelBusySessionIdsCoalesced()
    expect(within).toContain('ses_x')
    expect(router.busyFetches).toBe(1)
    // TTL 过期：重新取核真值 ⇒ idle 可见（合并不造成永久陈旧）。
    await new Promise((resolve) => setTimeout(resolve, 170))
    const after = await mod.getKernelBusySessionIdsCoalesced()
    expect(after).toEqual([])
    expect(router.busyFetches).toBe(2)
  }, 10_000)

  it('B8-CO-4 回退开关：EUREKA_STOP_BUSY_COALESCE_MS=off ⇒ 每调用各发一次', async () => {
    const mod = await loadModuleWithEnv({ EUREKA_STOP_BUSY_COALESCE_MS: 'off' })
    const router = installFetchRouter({ busy: () => jsonResponse({ data: [] }) })
    await mod.getKernelBusySessionIdsCoalesced()
    await mod.getKernelBusySessionIdsCoalesced()
    expect(router.busyFetches).toBe(2)
  }, 10_000)
})

describe('B8/C2 预检去重（同停止周期同子复用）', () => {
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

  function installTaskBaseline(routes: Parameters<typeof installFetchRouter>[0] = {}) {
    hoisted.getKernelSessionMapping.mockImplementation(async (id: string) =>
      id === 'cherry-b8-task' ? { agentId: 'eureka', agentSessionId: 'ses_b8_task' } : null
    )
    hoisted.getSession.mockResolvedValue({ configuration: { kind: 'task-child' } })
    return installFetchRouter({
      governanceStatus: () => jsonResponse({ data: { ok: false, message: '未找到子会话对应的上交记录' } }),
      busy: (call) => jsonResponse({ data: call === 1 ? ['ses_b8_task'] : [] }),
      ...routes
    })
  }

  it('B8-DD-1 同子两次停止 ⇒ 预检腿②（桥 gov-status）仅一次查询（去重）', async () => {
    const mod = await loadModule()
    const router = installTaskBaseline()
    await mod.childSessionCoordinator.start('ses_b8_task')

    const first = await mod.stopGovernanceChild('cherry-b8-task', 'main-b8')
    const second = await mod.stopGovernanceChild('cherry-b8-task', 'main-b8')

    // 器械自检：两次停止均发生且终态为确证（观测动作发生性）
    expect(first).toMatchObject({ state: 'failed', reason: 'human_aborted' })
    expect(second).toMatchObject({ state: 'failed', reason: 'human_aborted' })
    expect(router.sessionInterrupts.length).toBeGreaterThanOrEqual(1)
    // 红主断言（RED=off 时红）：同子停止周期内预检去重 ⇒ 腿② 一次（改前每轮各一次 = 2）
    expect(router.governanceStatusFetches).toBe(1)
  }, 10_000)

  it('B8-DD-2 回退开关：EUREKA_STOP_PRECHECK_DEDUP_MS=off ⇒ 两次停止各跑预检', async () => {
    const mod = await loadModuleWithEnv({ EUREKA_STOP_PRECHECK_DEDUP_MS: 'off' })
    const router = installTaskBaseline()
    await mod.childSessionCoordinator.start('ses_b8_task')
    await mod.stopGovernanceChild('cherry-b8-task', 'main-b8')
    await mod.stopGovernanceChild('cherry-b8-task', 'main-b8')
    expect(router.governanceStatusFetches).toBe(2)
  }, 10_000)
})
