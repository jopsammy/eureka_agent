// F702 面-B · D2（W4-01 热扫改订阅/增量）——红先证（rules-MDLT §五）。
//
// 判据（面 face-checklist §二 D2 行 / 父 topology D2）：
//   m1 空闲/活跃稳态无 1 req/s（事件驱动 + 低频安全扫，不再 1Hz 固定轮询）
//   m2 活跃回合增量生效（since/游标推进；请求参数可证 start=）
//   m3 首屏 200 行 → 后续增量（非全量重拉；行数/请求对比）
//   m4 低频安全扫仍存在且有上限（频次上限 = 1 次/安全间隔，不更密）
//
// 红先证口径：下列用例对「改前源码」（固定 1000ms setInterval + 无 since/start）运行应【失败】。
//
// 模块加载纪律与 f19r4 / delegationBackfill 同款：VITEST 守卫跳过自动接线；手动注入 deps。

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  registerChildSession: vi.fn(),
  listChildSessions: vi.fn()
}))

vi.mock('@main/apiServer/utils', () => ({
  getAvailableProviders: vi.fn(() => [])
}))

vi.mock('@main/services/OpenCodeKernelManager', () => ({
  openCodeKernelManager: { ensureReady: vi.fn(), onReady: vi.fn(() => () => undefined) },
  buildKernelProviderConfig: vi.fn(() => ({ key: 'mock-provider', config: { models: {} } }))
}))

vi.mock('../SessionService', () => ({
  sessionService: {
    registerChildSession: hoisted.registerChildSession,
    registerKernelMirrorSession: vi.fn(),
    listChildSessions: hoisted.listChildSessions
  },
  normalizeGovernanceAgentName: (agent: string) => {
    const key = (agent ?? '').toLowerCase().replace(/-/g, '')
    if (key === 'gn004') return 'GN-004'
    if (key === 'geass') return 'Geass'
    if (key === 'homura') return 'Homura'
    return null
  }
}))

type EurekaModule = typeof import('../EurekaAgentService')

async function loadModule(): Promise<EurekaModule> {
  vi.resetModules()
  const mod = await import('../EurekaAgentService')
  const { resetBeforeFirstPromptHandlers } = await import('../../../idepanel/sessionBaseline')
  resetBeforeFirstPromptHandlers()
  return mod
}

const drain = async (): Promise<void> => {
  for (let i = 0; i < 8; i++) await Promise.resolve()
}

function makeSessions(total: number): Array<Record<string, unknown>> {
  const base = 1_700_000_000_000
  return Array.from({ length: total }, (_, i) => ({
    id: 'ses_d2_' + String(i).padStart(4, '0'),
    title: 'd2 session ' + i,
    agent: 'eureka',
    time: { created: base + i * 1000, updated: base + i * 1000 }
  }))
}

/** 假核 v2 /api/session：time_updated DESC，support start（>= time_updated 下界）+ limit 单页。 */
function makeFakeKernel(sessions: Array<Record<string, unknown>>) {
  const calls: string[] = []
  const fetchFn = vi.fn(async (input: unknown): Promise<Response> => {
    const url = String(typeof input === 'string' ? input : (input as { url?: string })?.url ?? input)
    calls.push(url)
    const u = new URL(url)
    if (u.pathname === '/api/session') {
      const limit = Number(u.searchParams.get('limit') ?? '50')
      const startRaw = u.searchParams.get('start')
      const since = startRaw === null ? Number.NEGATIVE_INFINITY : Number(startRaw)
      const filtered = sessions
        .filter((s) => ((s.time as { updated: number }).updated ?? 0) >= since)
        .sort((a, b) => (b.time as { updated: number }).updated - (a.time as { updated: number }).updated)
      const page = filtered.slice(0, limit)
      return new Response(JSON.stringify({ data: page, cursor: {} }), {
        status: 200,
        headers: { 'content-type': 'application/json' }
      })
    }
    if (u.pathname === '/session') {
      const limit = Number(u.searchParams.get('limit') ?? '100')
      return new Response(JSON.stringify(sessions.slice(0, limit)), {
        status: 200,
        headers: { 'content-type': 'application/json' }
      })
    }
    return new Response('', { status: 404 })
  })
  return { fetchFn, calls }
}

function makeHotDeps(hotLister: ReturnType<typeof vi.fn>) {
  return {
    listKernelSessions: vi.fn(async () => [] as unknown[]),
    listKernelSessionsHot: hotLister,
    backfillDelayMs: 10 ** 9,
    reconnectPollMs: 10 ** 9
  } as unknown as Parameters<EurekaModule['ensureDelegationHotWatch']>[0]
}

const ENV_BASE = 'EUREKA_KERNEL_BASE_URL'
const ENV_SAFETY = 'EUREKA_DELEGATION_HOT_SAFETY_MS'
const ENV_SILENCE = 'EUREKA_DELEGATION_HOT_SILENCE_MS'
const ENV_KEYS = [ENV_BASE, ENV_SAFETY, ENV_SILENCE]
let envSnapshot: Record<string, string | undefined> = {}

beforeEach(() => {
  envSnapshot = {}
  for (const key of ENV_KEYS) envSnapshot[key] = process.env[key]
  process.env[ENV_BASE] = 'http://127.0.0.1:4499'
  delete process.env[ENV_SAFETY]
  delete process.env[ENV_SILENCE]
  hoisted.registerChildSession.mockReset()
  hoisted.listChildSessions.mockReset().mockResolvedValue([])
  hoisted.registerChildSession.mockImplementation(async (_p: string, child: string) => 'cherry_' + child)
})

afterEach(() => {
  for (const key of ENV_KEYS) {
    const prev = envSnapshot[key]
    if (prev === undefined) delete process.env[key]
    else process.env[key] = prev
  }
  vi.useRealTimers()
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
})

describe('D2 m2/m3: first-screen 200 -> incremental (since/cursor)', () => {
  it('m2 red->green: second hot fetch carries start=<cursor>', async () => {
    const sessions = makeSessions(250)
    const kernel = makeFakeKernel(sessions)
    vi.stubGlobal('fetch', kernel.fetchFn)
    const mod = await loadModule()

    const hot = mod.listKernelSessionsHotFromKernel as unknown as (sinceMs?: number) => Promise<unknown[]>
    expect(typeof hot).toBe('function')

    const first = await hot()
    expect(first.length).toBe(200)
    expect(kernel.calls[0]).toContain('/api/session')
    expect(kernel.calls[0]).not.toContain('start=')

    const since = (sessions[200].time as { updated: number }).updated
    const delta = await hot(since)
    const lastUrl = kernel.calls[kernel.calls.length - 1]
    expect(lastUrl).toContain('start=' + since)
    expect(delta.length).toBeLessThan(200)
  })

  it('m3 red->green: after first screen the delta row count drops (no full re-list)', async () => {
    const sessions = makeSessions(250)
    const kernel = makeFakeKernel(sessions)
    vi.stubGlobal('fetch', kernel.fetchFn)
    const mod = await loadModule()

    const hot = mod.listKernelSessionsHotFromKernel as unknown as (sinceMs?: number) => Promise<unknown[]>
    const first = await hot()
    expect(first.length).toBe(200)

    const since = (sessions[230].time as { updated: number }).updated
    const beforeCalls = kernel.calls.length
    const delta = await hot(since)
    const requestsThisSweep = kernel.calls.length - beforeCalls

    expect(requestsThisSweep).toBe(1)
    expect(delta.length).toBe(20)
    expect(delta.length).toBeLessThan(first.length)
  })
})

describe('D2/R-10 m1: active steady-state no 1Hz; silence-triggered <=2s; idle 0', () => {
  it('m1 red->green: active turn + no event => 0 at 1.5s (not 1Hz), 1 sweep at 2s silence', async () => {
    vi.useFakeTimers()
    const mod = await loadModule()
    mod.sessionRelay.register('ses_d2', 'cherry_d2', 'agent_x')
    mod.sessionRelay.markTurnActive('ses_d2', vi.fn() as never, Date.now())

    const hotLister = vi.fn(async () => [] as unknown[])
    mod.ensureDelegationHotWatch(makeHotDeps(hotLister))

    await vi.advanceTimersByTimeAsync(1500)
    await drain()
    expect(hotLister.mock.calls.length, 'no 1Hz poll: 0 before 2s silence threshold').toBe(0)

    // R-10：静默超过阈值（默认 2000ms）⇒ 触发一次（≤2s 最坏可观测延迟）。
    await vi.advanceTimersByTimeAsync(500) // total 2000ms
    await drain()
    expect(hotLister.mock.calls.length, 'silence-triggered sweep at <=2s').toBe(1)

    mod.stopDelegationHotWatch()
  })

  it('m1 green: idle (no active turn) => 0 requests over 10s', async () => {
    vi.useFakeTimers()
    const mod = await loadModule()
    const hotLister = vi.fn(async () => [] as unknown[])
    mod.ensureDelegationHotWatch(makeHotDeps(hotLister))
    ;(mod.globalEventStream as unknown as { dispatch: (e: unknown) => void }).dispatch({ type: 'session.created' })

    await vi.advanceTimersByTimeAsync(10_000)
    await drain()

    expect(hotLister.mock.calls.length, 'idle => 0 req').toBe(0)
    mod.stopDelegationHotWatch()
  })
})

describe('D2 m2 event-driven: session.created triggers one sweep immediately', () => {
  it('m2 red->green: dispatch session.created (no timer) => exactly 1 sweep', async () => {
    vi.useFakeTimers()
    const mod = await loadModule()
    mod.sessionRelay.register('ses_d2', 'cherry_d2', 'agent_x')
    mod.sessionRelay.markTurnActive('ses_d2', vi.fn() as never, Date.now())

    const hotLister = vi.fn(async () => [] as unknown[])
    mod.ensureDelegationHotWatch(makeHotDeps(hotLister))

    ;(mod.globalEventStream as unknown as { dispatch: (e: unknown) => void }).dispatch({
      type: 'session.created',
      data: { info: { id: 'ses_child_x' } }
    })
    await drain()

    expect(hotLister.mock.calls.length, 'event-driven sweep').toBe(1)
    mod.stopDelegationHotWatch()
  })
})

describe('D2/R-10 m4: silence-triggered safety + low-freq ceiling (bounded, no stacking)', () => {
  it('m4a red->green: silence threshold=2000ms => 0 within, 1 at 2000, no extra within next', async () => {
    process.env[ENV_SILENCE] = '2000'
    process.env[ENV_SAFETY] = '100000' // isolate silence axis (ceiling out of window)
    vi.useFakeTimers()
    const mod = await loadModule()
    mod.sessionRelay.register('ses_d2', 'cherry_d2', 'agent_x')
    mod.sessionRelay.markTurnActive('ses_d2', vi.fn() as never, Date.now())

    const hotLister = vi.fn(async () => [] as unknown[])
    mod.ensureDelegationHotWatch(makeHotDeps(hotLister))

    await vi.advanceTimersByTimeAsync(1900)
    await drain()
    expect(hotLister.mock.calls.length, 'no stacking within silence threshold').toBe(0)

    await vi.advanceTimersByTimeAsync(100) // total 2000ms
    await drain()
    expect(hotLister.mock.calls.length, 'silence-triggered sweep at threshold').toBe(1)

    await vi.advanceTimersByTimeAsync(500)
    await drain()
    expect(hotLister.mock.calls.length, 'no extra within interval (no stacking)').toBe(1)

    await vi.advanceTimersByTimeAsync(1600) // total 4100ms => next silence tick at 4000ms
    await drain()
    expect(hotLister.mock.calls.length, 'next silence window => second sweep').toBe(2)

    mod.stopDelegationHotWatch()
  })

  it('m4b low-freq ceiling independent of events: silence=100000, ceiling=2000 => ceiling still fires', async () => {
    process.env[ENV_SILENCE] = '100000'
    process.env[ENV_SAFETY] = '2000'
    vi.useFakeTimers()
    const mod = await loadModule()
    mod.sessionRelay.register('ses_d2', 'cherry_d2', 'agent_x')
    mod.sessionRelay.markTurnActive('ses_d2', vi.fn() as never, Date.now())

    const hotLister = vi.fn(async () => [] as unknown[])
    mod.ensureDelegationHotWatch(makeHotDeps(hotLister))

    // 非 created 事件重置静默期（但不立即热扫）；ceiling 不受事件影响，仍应到期触发。
    await vi.advanceTimersByTimeAsync(500)
    ;(mod.globalEventStream as unknown as { dispatch: (e: unknown) => void }).dispatch({ type: 'session.updated' })
    await drain()
    expect(hotLister.mock.calls.length, 'non-created event does not sweep').toBe(0)

    await vi.advanceTimersByTimeAsync(1500) // total 2000ms => ceiling tick
    await drain()
    expect(hotLister.mock.calls.length, 'ceiling fires despite event reset').toBe(1)

    mod.stopDelegationHotWatch()
  })
})
