// F702 面-B · R-2（2026-11-26，残差收尾叶 A）：legacy 全量镜像**有界分页**回填。
//
// 背景（D1-FIX 遗留）：`EUREKA_KERNEL_BASE_URL` 指向 prokaryon（无 v2 `/api/session`）时降级
// legacy `/session`；D1-FIX 已把 limit 夹到核上限 200，但 `listKernelSessionsLegacy` 仍**单发**
// 不跟 `next_cursor` ⇒ >200 会话的旧条不回填（只 warn）。prokaryon legacy `/session` 本就支持
// `cursor=<created_at_ms>:<session_id>` 分页（`session/http_api.py:690` → `execution.py:2102`）。
//
// 判据（面 face-tasks §八 v17 R-2 + 任务书）：
//   m1 >200（构造 260）会话：全量镜像降级路径**跟随 next_cursor 回填至全部**（2 请求 / 260 行）
//   m2 ≤200 行为不变（1 请求 / 全部行 / 无 cursor）
//   m3 热扫单发不变：`listKernelSessionsHotFromKernel` 降级仍**单请求 200 行**（不分页）
//   m4 页数上限（EUREKA_KERNEL_MIRROR_LEGACY_MAX_PAGES=1）⇒ 有界部分集 + warn（不抛）
//   m5 中页失败仍 fail-closed（第 2 页 5xx ⇒ 抛，不静默空）
//
// 红先证：对 D1-FIX 单发源码（不跟 cursor）运行 m1/m3-hot-count 断言应【失败】（m1 仅 200 行）。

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

const BASE = 'http://127.0.0.1:4556'
const ENV_KEYS = ['EUREKA_KERNEL_BASE_URL', 'EUREKA_KERNEL_MIRROR_LEGACY_MAX_PAGES'] as const
let envSnapshot: Record<string, string | undefined> = {}

async function loadModule(): Promise<AnyMod> {
  vi.resetModules()
  return (await import('../EurekaAgentService')) as AnyMod
}

interface LegacyRow {
  session_id: string
  agent: string
  created_at_ms: number
  updated_at_ms: number
}

function makeSessions(total: number): LegacyRow[] {
  const base = 1_700_000_000_000
  return Array.from({ length: total }, (_, i) => ({
    session_id: 'ses_r2_' + String(i).padStart(4, '0'),
    agent: 'eureka',
    created_at_ms: base + i * 1000,
    updated_at_ms: base + i * 1000
  }))
}

/**
 * 模拟 prokaryon 核（v2 `/api/session` 404 + legacy `/session` cursor 分页）：
 * 排序 = created_at_ms DESC, session_id ASC（与 execution.py:2102-2129 一致）；limit 上限 200；
 * next_cursor = `<last.created_at_ms>:<last.session_id>`（仅当剩余 > limit）。
 */
function mockKernel(sessions: LegacyRow[], opts?: { page2Status?: number }) {
  const calls: string[] = []
  const sorted = [...sessions].sort(
    (a, b) => b.created_at_ms - a.created_at_ms || (a.session_id < b.session_id ? -1 : a.session_id > b.session_id ? 1 : 0)
  )
  const fetchFn = vi.fn(async (input: unknown): Promise<Response> => {
    const url = new URL(String(typeof input === 'string' ? input : (input as { url?: string })?.url ?? input))
    calls.push(url.pathname + url.search)
    if (url.pathname === '/api/session') {
      return new Response('', { status: 404 })
    }
    if (url.pathname === '/session') {
      const rawLimit = url.searchParams.get('limit')
      const limit = rawLimit === null ? 50 : Number(rawLimit)
      if (!Number.isInteger(limit) || limit < 1 || limit > 200) {
        return new Response(JSON.stringify({ message: `limit 必须在 1..200` }), {
          status: 400,
          headers: { 'content-type': 'application/json' }
        })
      }
      const pageIndex = calls.filter((c) => c.startsWith('/session')).length
      if (opts?.page2Status && pageIndex >= 2) {
        return new Response('', { status: opts.page2Status })
      }
      const cursor = url.searchParams.get('cursor')
      let rows = sorted
      if (cursor) {
        const [ctsRaw, csid] = cursor.split(':', 1).length === 2 ? cursor.split(':', 2) : cursor.split(':')
        const cts = Number(ctsRaw)
        rows = rows.filter(
          (r) => r.created_at_ms < cts || (r.created_at_ms === cts && r.session_id > csid)
        )
      }
      const page = rows.slice(0, limit)
      const next_cursor =
        rows.length > limit && page.length > 0
          ? `${page[page.length - 1].created_at_ms}:${page[page.length - 1].session_id}`
          : null
      return new Response(JSON.stringify({ sessions: page, next_cursor }), {
        status: 200,
        headers: { 'content-type': 'application/json' }
      })
    }
    return new Response('', { status: 404 })
  })
  return { fetchFn, calls }
}

function legacyCalls(calls: string[]): string[] {
  return calls.filter((c) => c.startsWith('/session'))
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

describe('R-2 legacy /session bounded pagination (full mirror)', () => {
  it('m1 red->green: 260 sessions => follow next_cursor, backfill all (2 req / 260 rows)', async () => {
    const kernel = mockKernel(makeSessions(260))
    vi.stubGlobal('fetch', kernel.fetchFn)
    const mod = await loadModule()

    const rows = (await mod.listKernelSessionsFromKernel()) as Array<{ kernelSessionId: string }>
    const calls = legacyCalls(kernel.calls)
    expect(rows.length, 'all 260 backfilled').toBe(260)
    expect(new Set(rows.map((r) => r.kernelSessionId)).size, 'no dup').toBe(260)
    expect(calls.length, 'two legacy pages (200 + 60)').toBe(2)
    expect(calls[0]).not.toContain('cursor=')
    expect(calls[1], 'second page carries cursor').toContain('cursor=')
    expect(calls[0]).toContain('limit=200')
  })

  it('m2 red->green: <=200 sessions unchanged (1 req / all rows / no cursor)', async () => {
    const kernel = mockKernel(makeSessions(150))
    vi.stubGlobal('fetch', kernel.fetchFn)
    const mod = await loadModule()

    const rows = await mod.listKernelSessionsFromKernel()
    const calls = legacyCalls(kernel.calls)
    expect(rows.length).toBe(150)
    expect(calls.length, 'single page').toBe(1)
    expect(calls[0]).not.toContain('cursor=')
  })

  it('m3 hot sweep stays single-shot (no pagination): 260 => 1 legacy request / 200 rows', async () => {
    const kernel = mockKernel(makeSessions(260))
    vi.stubGlobal('fetch', kernel.fetchFn)
    const mod = await loadModule()

    const rows = await mod.listKernelSessionsHotFromKernel()
    const calls = legacyCalls(kernel.calls)
    expect(rows.length, 'hot source is bounded to one page').toBe(200)
    expect(calls.length, 'single request per tick').toBe(1)
    expect(calls[0]).not.toContain('cursor=')
  })

  it('m4 page cap => bounded partial + no throw', async () => {
    process.env.EUREKA_KERNEL_MIRROR_LEGACY_MAX_PAGES = '1'
    const kernel = mockKernel(makeSessions(260))
    vi.stubGlobal('fetch', kernel.fetchFn)
    const mod = await loadModule()

    const rows = await mod.listKernelSessionsFromKernel()
    const calls = legacyCalls(kernel.calls)
    expect(rows.length, 'bounded to one page by cap').toBe(200)
    expect(calls.length).toBe(1)
  })

  it('m5 mid-page 5xx stays fail-closed (throws, not silent empty)', async () => {
    const kernel = mockKernel(makeSessions(260), { page2Status: 503 })
    vi.stubGlobal('fetch', kernel.fetchFn)
    const mod = await loadModule()

    await expect(mod.listKernelSessionsFromKernel()).rejects.toThrow(/HTTP 503/)
  })
})
