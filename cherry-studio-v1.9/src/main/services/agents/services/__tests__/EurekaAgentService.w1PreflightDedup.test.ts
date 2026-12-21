// F20 W1 ② preflight 压降（O1 预检去重「停止周期键」扩围）—— 红先证两跑制 + 器械自检
//
// 变更文档：.trae/documents/20261009_模块0_F20W1preflight压降.md
// 依据：F20 note §7.13/§7.26（W1 波次）+ b63k3 §2（② preflight 32% / O1）+ b63d（级联轮
//   同子间隔可 >1.85s，原 1500ms 去重窗覆盖不足）。
//
// 红先证（两跑制）：本文件对【默认 env（去重窗 8000ms）】运行 = GREEN（全绿）；对
//   `EUREKA_STOP_PRECHECK_DEDUP_MS=1500`（= 改前窗口）运行 = RED（W1-DD-1 抛 AssertionError
//   ⇒ 判据非恒真）。跨周期隔离 / off 回退两案自带 env，两跑均绿（证明周期边界与 off 回退）。
//
// 器械自检（I7）：全部断言锚定 fetch 路由器计数（可复算观测面），每条判据附「观测动作
//   发生性」计数（>0 / 终态在场）；路由器未匹配 URL 抛错（防静默假绿）。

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

interface RouterState {
  governanceStatusFetches: number
  busyFetches: number
  sessionInterrupts: string[]
}

function installFetchRouter(): RouterState {
  const state: RouterState = { governanceStatusFetches: 0, busyFetches: 0, sessionInterrupts: [] }
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    const url = String(input)
    if (/\/api\/session\/[^/]+\/interrupt$/.test(url) && init?.method === 'POST') {
      state.sessionInterrupts.push(url)
      return jsonResponse({ data: { ok: true } })
    }
    if (/\/api\/governance\/child\/[^/]+\/status$/.test(url)) {
      state.governanceStatusFetches += 1
      return jsonResponse({ data: { ok: false, message: '未找到子会话对应的上交记录' } })
    }
    // R15 W1-E3：停止确认 fresh 读拼 `?fresh=1`（add-only），器械匹配同时覆盖两种形态。
    if (/\/api\/session\/status(?:\?|$)/.test(url)) {
      state.busyFetches += 1
      // call1 = 首停预检腿③（running）⇒ 对账可达；其后确认轮询一律 idle（收口假想）。
      return jsonResponse({ data: state.busyFetches === 1 ? ['ses_w1_task'] : [] })
    }
    throw new Error(`unexpected fetch in test: ${url}`)
  })
  return state
}

function installTaskBaseline(): void {
  hoisted.getKernelSessionMapping.mockImplementation(async (id: string) =>
    id === 'cherry-w1-task' ? { agentId: 'eureka', agentSessionId: 'ses_w1_task' } : null
  )
  hoisted.getSession.mockResolvedValue({ configuration: { kind: 'task-child' } })
}

/** 同一子会话的两轮停止（模拟 P1 停止轮 → 级联停止轮）；间隔即两轮之间的真实 gap。 */
async function twoStopsWithGap(mod: Mod, gapMs: number): Promise<RouterState> {
  const router = installFetchRouter()
  await mod.childSessionCoordinator.start('ses_w1_task')
  const first = await mod.stopGovernanceChild('cherry-w1-task', 'main-w1')
  if (gapMs > 0) await new Promise((resolve) => setTimeout(resolve, gapMs))
  const second = await mod.stopGovernanceChild('cherry-w1-task', 'main-w1')
  // 器械自检（观测动作发生性）：两轮停止均发生且终态为确证。
  expect(first).toMatchObject({ state: 'failed', reason: 'human_aborted' })
  expect(second).toMatchObject({ state: 'failed', reason: 'human_aborted' })
  return router
}

describe('W1/O1 预检去重「停止周期键」扩围', () => {
  beforeEach(() => {
    hoisted.getKernelSessionMapping.mockReset()
    hoisted.getSession.mockReset()
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
    installTaskBaseline()
  })
  afterEach(() => {
    vi.restoreAllMocks()
    restoreEnv()
  })

  it('W1-DD-1 级联轮 gap（1800ms > 旧 1500ms 窗）在同一停止周期内 ⇒ 腿②仅一次查询（GREEN=默认 8000 / RED=1500）', async () => {
    const mod = await loadModule()
    const router = await twoStopsWithGap(mod, 1800)
    // 红主断言（RED=窗口 1500ms 时红）：周期键 ⇒ 级联轮同子重复预检被消除（腿② 一次；
    // 改前 1500ms 窗：1800ms gap > 窗 ⇒ 未去重 ⇒ 2）。
    expect(router.governanceStatusFetches).toBe(1)
    // 器械自检：首轮确证的中断观测在场。
    expect(router.sessionInterrupts.length).toBeGreaterThanOrEqual(1)
  }, 20_000)

  it('W1-DD-2 跨周期隔离（窗口 env=300ms，gap=500ms > 窗）⇒ 新周期不复用旧条目（2 次查询）', async () => {
    const mod = await loadModuleWithEnv({ EUREKA_STOP_PRECHECK_DEDUP_MS: '300' })
    const router = await twoStopsWithGap(mod, 500)
    // 周期边界生效：间隔 > 窗 ⇒ 开新周期 ⇒ 重跑预检（防长窗下无界陈旧复用）。
    expect(router.governanceStatusFetches).toBe(2)
  }, 20_000)

  it('W1-DD-3 同周期立即两轮停止 ⇒ 腿②仅一次查询（周期基线不破）', async () => {
    const mod = await loadModule()
    const router = await twoStopsWithGap(mod, 0)
    expect(router.governanceStatusFetches).toBe(1)
  }, 20_000)

  it('W1-DD-4 回退开关 EUREKA_STOP_PRECHECK_DEDUP_MS=off ⇒ 两轮停止各跑预检（2 次查询）', async () => {
    const mod = await loadModuleWithEnv({ EUREKA_STOP_PRECHECK_DEDUP_MS: 'off' })
    const router = await twoStopsWithGap(mod, 0)
    expect(router.governanceStatusFetches).toBe(2)
  }, 20_000)
})
