// F701-a INT-W13 HOST：V2 `/state` + `/active` 主进程消费（红先证 + 失败关闭）
//
// 被测对象：EurekaAgentService 新增的 getKernelSessionState / getKernelActiveSessions
//   与纯解析函数 parseKernelSessionStateData / parseKernelActiveSessionsData。
//
// 红线（fail-closed）：
// - 非 2xx / 超时 / 畸形 JSON / 缺 session_id / 缺 state / active 缺字段 ⇒ **必须 reject**，
//   不得返回空对象、空数组或「成功」形态（把失败当空 = 静默错误）。
// - 正常形状 ⇒ 逐字解析（字段名与 public/schema/terminal/session_state_view.schema.json
//   / BP `/api/session/active` 响应一致）。
//
// 红先证（两跑制）：实现落地前运行本文件 ⇒ 全部失败（模块无这些导出）；
//   实现落地后同文件应全绿。证据落 test_reports/f701a/integration/int_w13_20261116/host/。
//
// 器械自检：fetch 路由器未匹配 URL 一律抛错（防静默假绿）；每个用例断言计数器 >0
//   （观测动作确实发生）。

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  getKernelSessionMapping: vi.fn(),
  getSession: vi.fn(),
  ensureReady: vi.fn(),
  registerChildSession: vi.fn()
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

async function loadModule(): Promise<Mod> {
  vi.resetModules()
  return import('../EurekaAgentService')
}

const jsonResponse = (body: unknown, status = 200): Response =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })

const textResponse = (body: string, status = 200): Response =>
  new Response(body, { status, headers: { 'Content-Type': 'application/json' } })

interface RouterState {
  stateFetches: number
  activeFetches: number
  urls: string[]
}

function installFetchRouter(routes: {
  state?: (url: string, call: number) => Response | Promise<Response>
  active?: (url: string, call: number) => Response | Promise<Response>
}): RouterState {
  const state: RouterState = { stateFetches: 0, activeFetches: 0, urls: [] }
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
    const url = String(input)
    state.urls.push(url)
    if (/\/api\/session\/active$/.test(url)) {
      state.activeFetches += 1
      return routes.active ? routes.active(url, state.activeFetches) : jsonResponse({ data: [] })
    }
    if (/\/api\/session\/[^/]+\/state$/.test(url)) {
      state.stateFetches += 1
      return routes.state
        ? routes.state(url, state.stateFetches)
        : jsonResponse({ data: { session_id: 'ses_a', state: 'idle', terminal: null, terminal_confirmed: false } })
    }
    throw new Error(`unexpected fetch in test: ${url}`)
  })
  return state
}

const VALID_STATE = {
  schema_version: '1.0.0',
  session_id: 'ses_a',
  state_seq: 7,
  state: 'terminal',
  active: false,
  active_executor: null,
  last_event_seq: 12,
  last_event_id: 'evt_1',
  terminal: {
    schema_version: '1.0.0',
    session_id: 'ses_a',
    status: 'confirmed',
    terminal_id: 't_1',
    terminal_event_id: 'evt_t_1',
    reason: 'failed',
    confirmed: true,
    confirmed_at: '2026-11-16T12:00:00.000Z',
    integrity: 'verified',
    source: 'kernel'
  },
  terminal_confirmed: true,
  accepted_at: '2026-11-16T11:59:00.000Z',
  confirmed_at: '2026-11-16T12:00:00.000Z',
  fencing_token: 1,
  lease_valid: false,
  unavailable_reason: null,
  source: 'kernel',
  stale: false,
  observed_at: '2026-11-16T12:00:01.000Z'
}

const VALID_ACTIVE = { session_ids: ['ses_a', 'ses_b'], observed_at_ms: 1_700_000_000_000, source: 'kernel' }

beforeEach(() => {
  hoisted.getKernelSessionMapping.mockReset()
  hoisted.getSession.mockReset()
  hoisted.registerChildSession.mockReset()
  hoisted.ensureReady.mockResolvedValue(undefined)
})

afterEach(() => {
  vi.restoreAllMocks()
})

describe('INT-W13 HOST · getKernelSessionState（V2 /state 失败关闭）', () => {
  it('H-01 合法 SessionStateView ⇒ 逐字解析 session_id/state/terminal/terminal_confirmed', async () => {
    const mod = await loadModule()
    const router = installFetchRouter({ state: () => jsonResponse({ data: VALID_STATE }) })
    const view = await mod.getKernelSessionState('ses_a')
    expect(router.stateFetches).toBe(1) // 器械自检：观测动作发生
    expect(view.session_id).toBe('ses_a')
    expect(view.state).toBe('terminal')
    expect(view.terminal_confirmed).toBe(true)
    expect(view.terminal).toMatchObject({ status: 'confirmed', terminal_id: 't_1', confirmed: true })
  })

  it('H-02 非 2xx ⇒ reject typed error（不得当成功/空）', async () => {
    const mod = await loadModule()
    const router = installFetchRouter({ state: () => jsonResponse({ error: { message: 'bad' } }, 502) })
    await expect(mod.getKernelSessionState('ses_a')).rejects.toMatchObject({ code: 'http_status' })
    expect(router.stateFetches).toBe(1)
  })

  it('H-03 超时 ⇒ reject timeout（不得把超时当空）', async () => {
    const mod = await loadModule()
    installFetchRouter({
      state: () => {
        throw new DOMException('timeout', 'TimeoutError')
      }
    })
    await expect(mod.getKernelSessionState('ses_a')).rejects.toMatchObject({ code: 'timeout' })
  })

  it('H-04 畸形 JSON ⇒ reject shape', async () => {
    const mod = await loadModule()
    installFetchRouter({ state: () => textResponse('not-json') })
    await expect(mod.getKernelSessionState('ses_a')).rejects.toMatchObject({ code: 'shape' })
  })

  it('H-05 缺 session_id ⇒ reject shape（不得默认空串）', async () => {
    const mod = await loadModule()
    installFetchRouter({ state: () => jsonResponse({ data: { state: 'running' } }) })
    await expect(mod.getKernelSessionState('ses_a')).rejects.toMatchObject({ code: 'shape' })
  })

  it('H-06 缺 / 非字符串 state ⇒ reject shape', async () => {
    const mod = await loadModule()
    installFetchRouter({ state: () => jsonResponse({ data: { session_id: 'ses_a', state: 42 } }) })
    await expect(mod.getKernelSessionState('ses_a')).rejects.toMatchObject({ code: 'shape' })
  })

  it('H-07 data 非对象（数组/字符串） ⇒ reject shape', async () => {
    const mod = await loadModule()
    installFetchRouter({ state: () => jsonResponse({ data: ['ses_a'] }) })
    await expect(mod.getKernelSessionState('ses_a')).rejects.toMatchObject({ code: 'shape' })
  })

  it('H-08 sessionId 参与路径编码（encodeURIComponent）', async () => {
    const mod = await loadModule()
    const router = installFetchRouter({ state: () => jsonResponse({ data: VALID_STATE }) })
    await mod.getKernelSessionState('ses a/b')
    expect(router.urls[0]).toContain('/api/session/ses%20a%2Fb/state')
  })
})

describe('INT-W13 HOST · getKernelActiveSessions（/active 失败关闭）', () => {
  it('H-09 合法 active 快照 ⇒ 解析 session_ids/observed_at_ms/source', async () => {
    const mod = await loadModule()
    const router = installFetchRouter({ active: () => jsonResponse({ data: VALID_ACTIVE }) })
    const active = await mod.getKernelActiveSessions()
    expect(router.activeFetches).toBe(1)
    expect(active.session_ids).toEqual(['ses_a', 'ses_b'])
    expect(active.observed_at_ms).toBe(1_700_000_000_000)
    expect(active.source).toBe('kernel')
  })

  it('H-10 缺 observed_at_ms ⇒ reject shape', async () => {
    const mod = await loadModule()
    installFetchRouter({ active: () => jsonResponse({ data: { session_ids: [], source: 'kernel' } }) })
    await expect(mod.getKernelActiveSessions()).rejects.toMatchObject({ code: 'shape' })
  })

  it('H-11 session_ids 含非字符串 ⇒ reject shape（不得静默过滤）', async () => {
    const mod = await loadModule()
    installFetchRouter({ active: () => jsonResponse({ data: { ...VALID_ACTIVE, session_ids: ['ses_a', 7] } }) })
    await expect(mod.getKernelActiveSessions()).rejects.toMatchObject({ code: 'shape' })
  })

  it('H-12 缺 source ⇒ reject shape', async () => {
    const mod = await loadModule()
    installFetchRouter({ active: () => jsonResponse({ data: { session_ids: [], observed_at_ms: 1 } }) })
    await expect(mod.getKernelActiveSessions()).rejects.toMatchObject({ code: 'shape' })
  })

  it('H-13 非 2xx ⇒ reject typed error（不得返回空集合）', async () => {
    const mod = await loadModule()
    installFetchRouter({ active: () => jsonResponse({ error: { message: 'down' } }, 503) })
    await expect(mod.getKernelActiveSessions()).rejects.toMatchObject({ code: 'http_status' })
  })
})

describe('INT-W13 HOST · 纯解析器（可独立红先证）', () => {
  it('H-14 parseKernelSessionStateData 拒绝 terminal 非对象', async () => {
    const mod = await loadModule()
    // 器械自检：函数必须真实存在（否则 toThrow 会因 undefined 调用而假绿）。
    expect(mod.parseKernelSessionStateData).toBeTypeOf('function')
    expect(() =>
      mod.parseKernelSessionStateData({ session_id: 'ses_a', state: 'running', terminal: 'x' })
    ).toThrow()
  })

  it('H-15 parseKernelActiveSessionsData 拒绝非对象 data', async () => {
    const mod = await loadModule()
    expect(mod.parseKernelActiveSessionsData).toBeTypeOf('function')
    expect(() => mod.parseKernelActiveSessionsData(null)).toThrow()
  })
})
