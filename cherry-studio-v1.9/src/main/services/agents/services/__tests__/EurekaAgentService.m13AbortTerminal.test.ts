// M13 R2-7（U0 终止透传 · 主进程段）：会话流中断携带 abort optional body `{ terminal }`。
//
// 变更档：.trae/documents/20261024_模块0_M13终止透传.md
// 契约：内核 M13 abort 端点接受可选 body `{ terminal: CancelReason.Terminal, ... }`
//   （groups/session.ts:93-98 / handlers/session.ts:52-68,272-310）；空 body = legacy。
//
// 本文件判据：
//   M13-R2-7-1 人类终止上下文（TerminalStopContext）⇒ POST /api/session/:id/interrupt
//               带 JSON body `{ terminal: { frameId,state,cause,actor,confirmedAt } }`
//               （5 字段子集；不携带 source/owner/sessionId——核侧由 actor 推导，防伪造）。
//   M13-R2-7-2 无终止上下文（全局停止 / 回退腿）⇒ body 缺省（legacy 逐字不变）。
//   M13-R2-7-3 级联 kernel-only 腿同样携带 terminal（独立发送点）。
//
// 机械自检：fetch 路由记录 >0 发；body 由路由侧解析落账（未匹配 URL 一律抛错，防静默漏发）。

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

function restoreEnv(): void {
  for (const [key, value] of envSnapshot) {
    if (value === undefined) delete process.env[key]
    else process.env[key] = value
  }
  envSnapshot.clear()
}

const jsonResponse = (body: unknown, status = 200): Response =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })

const TERMINAL_CONTEXT = {
  frameId: 'trm_r2_7',
  actor: 'human' as const,
  state: 'cancelled' as const,
  cause: 'human_terminated' as const
}

interface RouterState {
  governanceInterrupts: string[]
  governanceInterruptBodies: unknown[]
  governanceInterruptHeaders: unknown[]
  sessionInterruptBodies: unknown[]
  governanceStatusFetches: number
  busyFetches: number
  sessionListFetches: number
}

/**
 * fetch 路由：治理中断 / 会话中断（记录解析后的 body）/ 治理状态 / 核 busy / 核会话列表（级联腿）。
 * 未匹配 URL = 显式抛错（防「观测动作未发生」被误判绿）。
 */
function installFetchRouter(routes: {
  governanceInterrupt?: (url: string) => Response
  sessionInterrupt?: (url: string, call: number) => Response
  governanceStatus?: (url: string, call: number) => Response
  busy?: (call: number) => Response
  sessionList?: () => Response
} = {}): RouterState {
  const state: RouterState = {
    governanceInterrupts: [],
    governanceInterruptBodies: [],
    governanceInterruptHeaders: [],
    sessionInterruptBodies: [],
    governanceStatusFetches: 0,
    busyFetches: 0,
    sessionListFetches: 0
  }
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    const url = String(input)
    if (/\/api\/governance\/child\/[^/]+\/interrupt$/.test(url) && init?.method === 'POST') {
      state.governanceInterrupts.push(url)
      // R5-11：治理首停同样记录 body/headers（无 body = undefined，保持 legacy 判据）。
      state.governanceInterruptBodies.push(typeof init.body === 'string' ? JSON.parse(init.body) : undefined)
      state.governanceInterruptHeaders.push(init.headers)
      return routes.governanceInterrupt
        ? routes.governanceInterrupt(url)
        : jsonResponse({ data: { ok: true, status: 'stopping' } })
    }
    if (/\/api\/session\/[^/]+\/interrupt$/.test(url) && init?.method === 'POST') {
      // 记录真实发送形态：无 body = undefined（legacy）；有 body = JSON.parse（断言字段）。
      const body = typeof init.body === 'string' ? JSON.parse(init.body) : undefined
      state.sessionInterruptBodies.push(body)
      const call = state.sessionInterruptBodies.length
      return routes.sessionInterrupt ? routes.sessionInterrupt(url, call) : jsonResponse({ data: { ok: true } })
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
    if (/\/api\/session\?limit=/.test(url)) {
      state.sessionListFetches += 1
      return routes.sessionList
        ? routes.sessionList()
        : jsonResponse({ data: [{ id: 'ses_r27_kid', parentID: 'ses_r27_root' }], cursor: { next: '' } })
    }
    throw new Error(`unexpected fetch in test: ${url}`)
  })
  return state
}

/** task 类子会话基线（无上交记录 ⇒ 短路腿 ⇒ 会话流中断直停）。 */
function installTaskClassBaseline(routes: Parameters<typeof installFetchRouter>[0] = {}) {
  hoisted.getKernelSessionMapping.mockImplementation(async (id: string) =>
    id === 'cherry-r27-task' ? { agentId: 'eureka', agentSessionId: 'ses_r27_task' } : null
  )
  hoisted.getSession.mockResolvedValue({ configuration: { kind: 'task-child' } })
  return installFetchRouter({
    governanceStatus: () => jsonResponse({ data: { ok: false, message: '未找到子会话对应的上交记录' } }),
    busy: (call) => jsonResponse({ data: call === 1 ? ['ses_r27_task'] : [] }),
    ...routes
  })
}

/** 治理类子会话基线（不上短路腿 ⇒ 治理首停腿 ⇒ 桥 /governance/child/:sid/interrupt）。 */
function installGovernanceClassBaseline(routes: Parameters<typeof installFetchRouter>[0] = {}) {
  hoisted.getKernelSessionMapping.mockImplementation(async (id: string) =>
    id === 'cherry-r27-gov' ? { agentId: 'eureka', agentSessionId: 'ses_r27_gov' } : null
  )
  hoisted.getSession.mockResolvedValue({ configuration: { kind: 'governance-child', governanceType: 'GN-004' } })
  return installFetchRouter({
    governanceStatus: () => jsonResponse({ data: { ok: true, status: 'execution_failed', execution: {} } }),
    ...routes
  })
}

describe('M13 R2-7：U0 终止透传（abort optional body terminal）', () => {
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

  it('M13-R2-7-1 终止上下文 ⇒ 会话中断携带 { terminal } 5 字段子集', async () => {
    const mod = await loadModuleWithEnv({ EUREKA_STOP_INTERRUPT_RETRY_BACKOFF_MS: '20' })
    const router = installTaskClassBaseline()
    await mod.childSessionCoordinator.start('ses_r27_task')

    const final = await mod.stopGovernanceChild('cherry-r27-task', 'main-r27', { ...TERMINAL_CONTEXT })

    // 器械自检：确有一次会话流中断发送（观测动作确实发生）。
    expect(router.sessionInterruptBodies.length).toBe(1)
    // 正式判据：body 形状 = { terminal: {...} }，terminal 恰为 5 字段投影。
    const body = router.sessionInterruptBodies[0] as { terminal?: Record<string, unknown> }
    expect(body).toBeTruthy()
    expect(Object.keys(body)).toEqual(['terminal'])
    const terminal = body.terminal ?? {}
    expect(Object.keys(terminal).sort()).toEqual(['actor', 'cause', 'confirmedAt', 'frameId', 'state'])
    expect(terminal).toMatchObject({
      frameId: 'trm_r2_7',
      actor: 'human',
      state: 'cancelled',
      cause: 'human_terminated'
    })
    expect(typeof terminal.confirmedAt).toBe('string')
    expect(final.state).toBe('cancelled')
  }, 10_000)

  it('R5-11 终止上下文带 note/tags/reasonCode ⇒ 父 task 投影随 abort body 下发（既有 8 字段载体）', async () => {
    const mod = await loadModuleWithEnv({ EUREKA_STOP_INTERRUPT_RETRY_BACKOFF_MS: '20' })
    const router = installTaskClassBaseline()
    await mod.childSessionCoordinator.start('ses_r27_task')

    const final = await mod.stopGovernanceChild('cherry-r27-task', 'main-r27', {
      ...TERMINAL_CONTEXT,
      note: '方向不对，先停一下',
      tags: ['drift'],
      reasonCode: 'direction_drift'
    })

    expect(router.sessionInterruptBodies.length, '自检：会话中断确实发出').toBe(1)
    const body = router.sessionInterruptBodies[0] as { terminal?: Record<string, unknown> }
    expect(body.terminal, 'R5-11：父 task 块可见 note/reasonCode（不新增消息）').toMatchObject({
      frameId: 'trm_r2_7',
      actor: 'human',
      state: 'cancelled',
      cause: 'human_terminated',
      note: '方向不对，先停一下',
      tags: ['drift'],
      reasonCode: 'direction_drift'
    })
    // 红先证：反事实「父级只看到 5 字段、理由丢失」必抛
    expect(() => expect(Object.keys(body.terminal ?? {}).length).toBe(5)).toThrow()

    // R5-11 断言常量：父 user 消息增量 = 0（终止链零 /prompt 调用）。
    const calledUrls = (globalThis.fetch as unknown as { mock: { calls: Array<[string | URL]> } }).mock.calls.map(
      (call) => String(call[0])
    )
    expect(calledUrls.some((url) => url.includes('/prompt')), '终止链不得调用父 /prompt').toBe(false)
    expect(() => expect(calledUrls.some((url) => url.includes('/prompt'))).toBe(true)).toThrow()
    expect(final.state).toBe('cancelled')
  }, 10_000)

  it('M13-R2-7-2 无终止上下文 ⇒ 中断无 body（legacy 逐字不变）', async () => {
    const mod = await loadModuleWithEnv({ EUREKA_STOP_INTERRUPT_RETRY_BACKOFF_MS: '20' })
    const router = installTaskClassBaseline()
    await mod.childSessionCoordinator.start('ses_r27_task')

    const final = await mod.stopGovernanceChild('cherry-r27-task', 'main-r27')

    expect(router.sessionInterruptBodies.length).toBe(1)
    expect(router.sessionInterruptBodies[0]).toBeUndefined()
    expect(final).toMatchObject({ state: 'failed', reason: 'human_aborted' })
  }, 10_000)

  it('M13-R2-7-3 级联 kernel-only 腿 ⇒ 中断同样携带 terminal', async () => {
    const mod = await loadModuleWithEnv({ EUREKA_STOP_INTERRUPT_RETRY_BACKOFF_MS: '20' })
    hoisted.getKernelSessionMapping.mockImplementation(async (id: string) =>
      id === 'cherry-r27-root' ? { agentId: 'eureka', agentSessionId: 'ses_r27_root' } : null
    )
    hoisted.getSession.mockResolvedValue({ configuration: { kind: 'task-child' } })
    const router = installFetchRouter({
      busy: (call) => jsonResponse({ data: call === 1 ? ['ses_r27_kid'] : [] })
    })

    const report = await mod.stopSessionCascade('cherry-r27-root', { ...TERMINAL_CONTEXT })

    // 器械自检：kernel 腿确实被枚举并直停（1 次列表取回 + ≥1 次中断）。
    expect(router.sessionListFetches).toBeGreaterThanOrEqual(1)
    expect(router.sessionInterruptBodies.length).toBe(1)
    const body = router.sessionInterruptBodies[0] as { terminal?: Record<string, unknown> }
    expect(body?.terminal).toMatchObject({
      frameId: 'trm_r2_7',
      actor: 'human',
      state: 'cancelled',
      cause: 'human_terminated'
    })
    expect(report.children).toContain('ses_r27_kid')
  }, 10_000)

  // ---- R5-11 治理首停腿：人类终止理由必须到达父进程（桥 → 核 abort → task 投影） ----
  it('R5-11 治理首停 ⇒ 桥请求体携带 terminal（note/tags/reasonCode 保留）', async () => {
    const mod = await loadModuleWithEnv({ EUREKA_STOP_INTERRUPT_RETRY_BACKOFF_MS: '20' })
    const router = installGovernanceClassBaseline()
    await mod.childSessionCoordinator.start('ses_r27_gov')

    const final = await mod.stopGovernanceChild('cherry-r27-gov', 'main-r27', {
      ...TERMINAL_CONTEXT,
      note: '方向不对，请停一下',
      tags: ['drift'],
      reasonCode: 'direction_drift'
    })

    // 器械自检：治理首停请求确实发出（0 = 观测动作未发生，不得判绿）。
    expect(router.governanceInterruptBodies.length, '自检：治理首停请求确实发出').toBe(1)
    const body = router.governanceInterruptBodies[0] as { terminal?: Record<string, unknown> }
    expect(body.terminal, 'R5-11：治理首停必须随 abort 投影下发人类终止理由').toMatchObject({
      frameId: 'trm_r2_7',
      actor: 'human',
      state: 'cancelled',
      cause: 'human_terminated',
      note: '方向不对，请停一下',
      tags: ['drift'],
      reasonCode: 'direction_drift'
    })
    // 桥侧 JSON 投递形态：Content-Type 必须是 application/json。
    expect(router.governanceInterruptHeaders[0]).toMatchObject({ 'Content-Type': 'application/json' })
    // 反事实（红先证）：若仍丢字段只剩 5 字段，本断言必须炸。
    expect(() => expect(Object.keys(body.terminal ?? {}).length).toBe(5)).toThrow()
    // 治理首停腿不得混入 kernel 直停旁路。
    expect(router.sessionInterruptBodies).toEqual([])
    expect(final.state).toBe('cancelled')
  }, 10_000)

  it('R5-11 治理首停无终止上下文 ⇒ 桥请求无 body（legacy 逐字不变）', async () => {
    const mod = await loadModuleWithEnv({ EUREKA_STOP_INTERRUPT_RETRY_BACKOFF_MS: '20' })
    const router = installGovernanceClassBaseline()
    await mod.childSessionCoordinator.start('ses_r27_gov')

    const final = await mod.stopGovernanceChild('cherry-r27-gov', 'main-r27')

    expect(router.governanceInterruptBodies.length, '自检：治理首停请求确实发出').toBe(1)
    expect(router.governanceInterruptBodies[0]).toBeUndefined()
    expect(router.governanceInterruptHeaders[0]).toBeUndefined()
    expect(final).toMatchObject({ state: 'failed', reason: 'human_aborted' })
  }, 10_000)
})
