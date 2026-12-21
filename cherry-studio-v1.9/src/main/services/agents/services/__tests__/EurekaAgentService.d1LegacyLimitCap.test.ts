// D1-FIX（2026-11-26，F702 面-B）：legacy `/session` 回填 limit 夹到 prokaryon 核上限 + 400 降级重试。
//
// 背景：`/api/session`（v2）在 prokaryon 上 404 ⇒ 降级 legacy `/session`；legacy 默认 limit=3000
// 超核硬上限 200（模块i_EurekaProkaryon/readmodel/query.py _MAX_LIMIT）⇒ 400。D1 live「合法 env
// 恢复」因此 FAIL。本测试锁：①默认 3000 请求被夹到 200；②对 limit 越界 400 按响应上限 clamp
// 重发一次；③非 limit 越界的 400/5xx 仍 fail-closed（不静默空列表）。
//
// 红先证（预修跑红）：改前 `listKernelSessionsLegacy` 直接发 limit=3000，遇 400 即 throw ⇒
// f1/f2 在预修源码上失败；改后绿。

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('@main/apiServer/utils', () => ({ getAvailableProviders: vi.fn(() => []) }))

vi.mock('@main/services/OpenCodeKernelManager', () => ({
  openCodeKernelManager: { ensureReady: vi.fn() },
  buildKernelProviderConfig: vi.fn(() => ({ key: 'mock-provider', config: { models: {} } }))
}))

vi.mock('../SessionService', () => ({
  sessionService: { registerKernelMirrorSession: vi.fn() }
}))

type AnyMod = Record<string, any>

const BASE = 'http://127.0.0.1:4555'
const ENV_KEYS = ['EUREKA_KERNEL_BASE_URL', 'EUREKA_KERNEL_MIRROR_LEGACY_LIMIT'] as const
let envSnapshot: Record<string, string | undefined> = {}

async function loadModule(): Promise<AnyMod> {
  vi.resetModules()
  return (await import('../EurekaAgentService')) as AnyMod
}

interface ListCall {
  path: string
  limit: number | null
}

/**
 * 模拟核：v2 `/api/session` → `v2Status`（默认 404）；legacy `/session` → 校验 limit：
 * - limit > cap ⇒ 400（prokaryon 文案 `limit 必须在 1..<cap>`）；
 * - 否则 200 `{sessions:[row], next_cursor:null}`。
 */
function mockKernel(opts?: { cap?: number; v2Status?: number; legacyStatus?: number; legacyBody?: string }) {
  const cap = opts?.cap ?? 200
  const v2Status = opts?.v2Status ?? 404
  const calls: ListCall[] = []
  const fetchFn = vi.fn(async (input: unknown): Promise<Response> => {
    const url = new URL(String(typeof input === 'string' ? input : (input as { url?: string })?.url ?? input))
    if (url.pathname === '/api/session') {
      return new Response('', { status: v2Status })
    }
    if (url.pathname === '/session') {
      const raw = url.searchParams.get('limit')
      const limit = raw === null ? null : Number(raw)
      calls.push({ path: '/session', limit })
      if (opts?.legacyStatus && opts.legacyStatus !== 200) {
        return new Response(opts.legacyBody ?? '', { status: opts.legacyStatus })
      }
      if (limit !== null && limit > cap) {
        return new Response(JSON.stringify({ code: 'EUREKA_BAD_REQUEST', message: `limit 必须在 1..${cap}` }), {
          status: 400,
          headers: { 'content-type': 'application/json' }
        })
      }
      return new Response(
        JSON.stringify({ sessions: [{ session_id: 'ses_legacy_1', agent: 'eureka', created_at_ms: 1 }], next_cursor: null }),
        { status: 200, headers: { 'content-type': 'application/json' } }
      )
    }
    return new Response('', { status: 404 })
  })
  return { fetchFn, calls }
}

beforeEach(() => {
  envSnapshot = {}
  for (const key of ENV_KEYS) {
    envSnapshot[key] = process.env[key]
    delete process.env[key]
  }
  process.env.EUREKA_KERNEL_BASE_URL = BASE
})

afterEach(() => {
  for (const key of ENV_KEYS) {
    if (envSnapshot[key] === undefined) delete process.env[key]
    else process.env[key] = envSnapshot[key]
  }
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

describe('D1-FIX legacy /session limit cap（prokaryon 200）', () => {
  it('f1: 默认 3000 被夹到 200（首请求不越界）', async () => {
    const kernel = mockKernel({ cap: 200 })
    vi.stubGlobal('fetch', kernel.fetchFn)
    const mod = await loadModule()

    const rows = await mod.listKernelSessionsFromKernel()
    expect(Array.isArray(rows)).toBe(true)
    expect(rows.length).toBe(1)
    const legacy = kernel.calls.filter((c) => c.path === '/session')
    expect(legacy.length).toBe(1)
    expect(legacy[0].limit).toBe(200)
  })

  it('f2: 服务端上限更小（100）⇒ 400 limit 越界后 clamp 重发一次', async () => {
    const kernel = mockKernel({ cap: 100 })
    vi.stubGlobal('fetch', kernel.fetchFn)
    const mod = await loadModule()

    const rows = await mod.listKernelSessionsFromKernel()
    expect(rows.length).toBe(1)
    const legacy = kernel.calls.filter((c) => c.path === '/session')
    expect(legacy.length).toBe(2)
    expect(legacy[0].limit).toBe(200) // 首请求夹到本地常量（仍超服务端 100）
    expect(legacy[1].limit).toBe(100) // 解析 400 文案后降级重发
  })

  it('f3: 非 limit 越界的 400 仍 fail-closed（不静默空、不重试）', async () => {
    const kernel = mockKernel({ legacyStatus: 400, legacyBody: JSON.stringify({ code: 'EUREKA_BAD_REQUEST', message: 'other' }) })
    vi.stubGlobal('fetch', kernel.fetchFn)
    const mod = await loadModule()

    await expect(mod.listKernelSessionsFromKernel()).rejects.toThrow(/kernel session list HTTP 400/)
    expect(kernel.calls.filter((c) => c.path === '/session').length).toBe(1)
  })

  it('f4: 5xx 仍 fail-closed', async () => {
    const kernel = mockKernel({ legacyStatus: 503 })
    vi.stubGlobal('fetch', kernel.fetchFn)
    const mod = await loadModule()

    await expect(mod.listKernelSessionsFromKernel()).rejects.toThrow(/kernel session list HTTP 503/)
  })
})
