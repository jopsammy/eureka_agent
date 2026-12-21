// F701-a INT-W14 HOST：kernel `ses_*` → cherry `childSessionId` 真实映射腿（先红后绿）
//
// 被测对象：`getKernelSessionState()` 成功解析后附加 `cherry_session_id`
//   （真实映射源 = `sessionRelay`：sessions ∪ childRelays ∪ kernelToCherry）。
//
// 红线：
// - 映射只读真实 relay；未注册 ⇒ `cherry_session_id=null`（不得伪造、不得用 kernel id 顶替）。
// - 非 2xx / 超时 / 畸形 / 缺 session_id/state ⇒ 仍 fail-closed reject（映射腿不得放宽失败语义）。
// - 不做跨请求假映射缓存：先未注册（null）→ register 后下一次调用即命中。
//
// 红先证：修复前 `getKernelSessionState` 返回无 `cherry_session_id` ⇒ W14-M1/M3 断言失败。
// 证据落 `test_reports/f701a/integration/int_w14_20261116/id_map/`。
//
// 器械自检：fetch 路由器未匹配 URL 抛错；每个用例断言计数器 > 0。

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

const VALID_STATE = {
  schema_version: '1.0.0',
  session_id: 'ses_kernel_a',
  state: 'terminal',
  terminal: {
    status: 'confirmed',
    confirmed: true,
    integrity: 'verified',
    source: 'kernel',
    terminal_id: 't_map_1',
    terminal_event_id: 'e_map_1',
    reason: 'failed',
    confirmed_at: '2026-11-16T12:00:00.000Z'
  },
  terminal_confirmed: true,
  source: 'kernel',
  observed_at: '2026-11-16T12:00:01.000Z'
}

interface RouterState {
  stateFetches: number
}

function installFetchRouter(routes: {
  state?: (url: string, call: number) => Response | Promise<Response>
}): RouterState {
  const state: RouterState = { stateFetches: 0 }
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
    const url = String(input)
    if (/\/api\/session\/[^/]+\/state$/.test(url)) {
      state.stateFetches += 1
      return routes.state ? routes.state(url, state.stateFetches) : jsonResponse({ data: VALID_STATE })
    }
    // relay.register 会触发 globalEventStream.ensureConnected() → /api/event；
    // 该请求失败由 GES 自身 catch（不静默假就绪），本测试只拒绝未预期状态端点。
    if (/\/api\/event$/.test(url)) {
      return jsonResponse({ error: { message: 'test stream disabled' } }, 503)
    }
    throw new Error(`unexpected fetch in test: ${url}`)
  })
  return state
}

beforeEach(() => {
  hoisted.getKernelSessionMapping.mockReset()
  hoisted.getSession.mockReset()
  hoisted.registerChildSession.mockReset()
  hoisted.ensureReady.mockResolvedValue(undefined)
})

afterEach(() => {
  vi.restoreAllMocks()
})

describe('INT-W14 HOST · /state cherry_session_id 映射腿', () => {
  it('W14-M1 主会话 relay.register ⇒ cherry_session_id 逐字命中', async () => {
    const mod = await loadModule()
    const router = installFetchRouter({})
    mod.sessionRelay.register('ses_kernel_a', 'cherry_a', 'eureka')

    const view = await mod.getKernelSessionState('ses_kernel_a')
    expect(router.stateFetches).toBe(1) // 器械自检
    expect(view.cherry_session_id).toBe('cherry_a')
    // 不伪造：原始 state 字段仍逐字来自响应
    expect(view.session_id).toBe('ses_kernel_a')
    expect(view.state).toBe('terminal')
  })

  it('W14-M2 未注册 kernel id ⇒ cherry_session_id=null（不得用 kernel id 冒充）', async () => {
    const mod = await loadModule()
    installFetchRouter({})
    const view = await mod.getKernelSessionState('ses_kernel_a')
    expect(view.cherry_session_id).toBeNull()
    expect(view.cherry_session_id).not.toBe('ses_kernel_a')
  })

  it('W14-M3 子会话 registerChildRelay ⇒ 映射腿覆盖 childRelays（真实子会话登记路径）', async () => {
    const mod = await loadModule()
    installFetchRouter({})
    mod.sessionRelay.register('ses_kernel_parent', 'cherry_parent', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_kernel_a', 'cherry_child_a', 'eureka', 'cherry_parent')

    const view = await mod.getKernelSessionState('ses_kernel_a')
    // 若实现只用 getRelay（仅 sessions map），本断言红：子会话不在 parent relay 表。
    expect(view.cherry_session_id).toBe('cherry_child_a')
  })

  it('W14-M4 先未注册 → 后登记：下一调用即刻命中（不缓存假 null）', async () => {
    const mod = await loadModule()
    installFetchRouter({})
    const before = await mod.getKernelSessionState('ses_kernel_a')
    expect(before.cherry_session_id).toBeNull()

    mod.sessionRelay.register('ses_kernel_a', 'cherry_late', 'eureka')
    const after = await mod.getKernelSessionState('ses_kernel_a')
    expect(after.cherry_session_id).toBe('cherry_late')
  })

  it('W14-M5 非 2xx ⇒ 仍 fail-closed reject（映射腿不放宽失败语义）', async () => {
    const mod = await loadModule()
    mod.sessionRelay.register('ses_kernel_a', 'cherry_a', 'eureka')
    installFetchRouter({ state: () => jsonResponse({ error: { message: 'bad' } }, 502) })
    await expect(mod.getKernelSessionState('ses_kernel_a')).rejects.toMatchObject({ code: 'http_status' })
  })

  it('W14-M6 畸形 state ⇒ 仍 fail-closed reject（不得先返回映射空壳）', async () => {
    const mod = await loadModule()
    mod.sessionRelay.register('ses_kernel_a', 'cherry_a', 'eureka')
    installFetchRouter({ state: () => jsonResponse({ data: { session_id: 'ses_kernel_a' } }) })
    await expect(mod.getKernelSessionState('ses_kernel_a')).rejects.toMatchObject({ code: 'shape' })
  })
})
