// F21 R17 lane K（2026-10-11，变更档 20261011_模块8_R17核镜像回填分页与缺口自愈.md）：
// K1 核镜像回填分页（v2 /api/session cursor 循环 + 旧路由有界降级）+ K2 出生事件窗口缺口自愈
// （心跳 + 重连边沿 / 单飞 / 退避 / 封顶）+ K3 登记面已更新信号（revision + 事件）。
//
// 红先证（预修跑红）：预修代码上 listKernelSessionsFromKernel 未导出、runKernelMirrorGapHealOnce /
// onKernelMirrorRegistryUpdated / getKernelMirrorRegistryStatus 不存在——各用例先断类型存在性
// （各得其独立红锚），再断行为；修复后全绿。
//
// 模块加载纪律：生产自动接线由 EurekaAgentService 模块级守卫（VITEST 跳过）执行；
// 本测试手动调 startKernelMirrorRegistration / 显式调用各导出面，不依赖自动路径。

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

// 冷导入（本文件首个 loadModule 全量模块图）实测 ~15-20s；vitest 主项目默认 20s ⇒ 提上限（单跑仍 ≤290s 纪律）。
vi.setConfig({ testTimeout: 60_000 })

const hoisted = vi.hoisted(() => ({
  registerKernelMirrorSession: vi.fn()
}))

vi.mock('@main/apiServer/utils', () => ({
  getAvailableProviders: vi.fn(() => [])
}))

vi.mock('@main/services/OpenCodeKernelManager', () => ({
  openCodeKernelManager: { ensureReady: vi.fn() },
  buildKernelProviderConfig: vi.fn(() => ({ key: 'mock-provider', config: { models: {} } }))
}))

vi.mock('../SessionService', () => ({
  sessionService: {
    registerKernelMirrorSession: hoisted.registerKernelMirrorSession
  }
}))

type MirrorModule = typeof import('../EurekaAgentService')
type AnyApi = Record<string, any>

const ENV_KEYS = [
  'EUREKA_KERNEL_MIRROR_PAGE_LIMIT',
  'EUREKA_KERNEL_MIRROR_MAX_PAGES',
  'EUREKA_KERNEL_MIRROR_LIST_DEADLINE_MS',
  'EUREKA_KERNEL_MIRROR_LEGACY_LIMIT',
  'EUREKA_KERNEL_MIRROR_RECONCILE_BUDGET_MS',
  'EUREKA_KERNEL_MIRROR_HEAL_INTERVAL_MS',
  'EUREKA_KERNEL_MIRROR_HEAL_MAX_REGISTRATIONS',
  'EUREKA_KERNEL_MIRROR_HEAL_BACKOFF_BASE_MS',
  'EUREKA_KERNEL_MIRROR_HEAL_BACKOFF_CAP_MS'
]

let envSnapshot: Record<string, string | undefined> = {}

async function waitFor(cond: () => boolean, windowMs = 2000, stepMs = 10): Promise<boolean> {
  const deadline = Date.now() + windowMs
  while (Date.now() < deadline) {
    if (cond()) return true
    await new Promise((r) => setTimeout(r, stepMs))
  }
  return cond()
}

async function loadModule(): Promise<MirrorModule> {
  vi.resetModules()
  const mod = await import('../EurekaAgentService')
  // 环境退化旁路（R15BC 已在报告登记「sessionService 映射 mock 旁路」）：本环境 rolldown-vite
  // 可能旁路 vi.mock('../SessionService') ⇒ 在**同注册表**实例上覆写单点方法（两条路径同效：
  // mock 命中时覆写 mock 对象；旁路时覆写真实单例——EurekaAgentService 调用点属晚绑定）。
  const svc = await import('../SessionService')
  ;(svc.sessionService as unknown as { registerKernelMirrorSession: unknown }).registerKernelMirrorSession =
    hoisted.registerKernelMirrorSession
  return mod
}

interface FakeKernel {
  fetchFn: ReturnType<typeof vi.fn>
  calls: string[]
  sessions: Array<Record<string, unknown>>
}

/**
 * 模拟核 /session 双路由：
 * - GET /api/session（v2）：{data, cursor.next} 键集分页（cursor = base64url{start}）；
 * - GET /session（旧路由）：裸数组，无 limit 参数时按核默认上限 100 截断（R16 实证口径）。
 */
function makeFakeKernel(opts?: {
  total?: number
  v2Status?: number
  failOnCursor?: boolean
  infiniteNext?: boolean
  delayMs?: number
}): FakeKernel {
  const total = opts?.total ?? 250
  const sessions = Array.from({ length: total }, (_, i) => ({
    id: `ses_kk${String(i).padStart(4, '0')}`,
    title: `kernel-session-${i}`,
    agent: 'eureka',
    time: { created: 1_000_000 + i * 1000, updated: 1_000_000 + i * 1000 }
  }))
  const calls: string[] = []
  const fetchFn = vi.fn(async (input: unknown): Promise<Response> => {
    const url = String(typeof input === 'string' ? input : (input as { url?: string })?.url ?? input)
    calls.push(url)
    if (opts?.delayMs) await new Promise((r) => setTimeout(r, opts.delayMs))
    const u = new URL(url)
    if (u.pathname === '/api/session') {
      if (opts?.v2Status) return new Response('', { status: opts.v2Status })
      const cursorParam = u.searchParams.get('cursor')
      if (cursorParam && opts?.failOnCursor) return new Response('', { status: 500 })
      const limit = Number(u.searchParams.get('limit') ?? '50')
      let start = 0
      if (cursorParam) {
        try {
          start = Number(JSON.parse(Buffer.from(cursorParam, 'base64url').toString('utf8')).start ?? 0)
        } catch {
          return new Response('', { status: 400 })
        }
      }
      const page = sessions.slice(start, start + limit)
      const hasNext = opts?.infiniteNext ? true : start + limit < sessions.length
      const next = hasNext ? Buffer.from(JSON.stringify({ start: start + limit })).toString('base64url') : undefined
      return new Response(JSON.stringify({ data: page, cursor: next ? { next } : {} }), {
        status: 200,
        headers: { 'content-type': 'application/json' }
      })
    }
    if (u.pathname === '/session') {
      const limitParam = u.searchParams.get('limit')
      // 旧路由核默认行为：无 limit ⇒ 默认上限 100（R16 实证）；显式 limit ⇒ 按 limit 截断
      const limit = limitParam === null ? 100 : Number(limitParam)
      return new Response(JSON.stringify(sessions.slice(0, limit)), {
        status: 200,
        headers: { 'content-type': 'application/json' }
      })
    }
    return new Response('', { status: 404 })
  })
  return { fetchFn, calls, sessions }
}

function createdMock(): void {
  hoisted.registerKernelMirrorSession.mockImplementation(async (info: { kernelSessionId: string }) => ({
    cherryId: `session_for_${info.kernelSessionId}`,
    created: true
  }))
}

beforeEach(() => {
  envSnapshot = {}
  for (const key of ENV_KEYS) {
    envSnapshot[key] = process.env[key]
    delete process.env[key]
  }
  hoisted.registerKernelMirrorSession.mockReset()
  createdMock()
})

afterEach(() => {
  for (const key of ENV_KEYS) {
    if (envSnapshot[key] === undefined) delete process.env[key]
    else process.env[key] = envSnapshot[key]
  }
  vi.useRealTimers()
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

describe('K1 核镜像回填分页（>100 全量）', () => {
  it('K1-a 生产源经 v2 cursor 循环拉回全部 250 会话（>100 不再截断）', async () => {
    const kernel = makeFakeKernel({ total: 250 })
    vi.stubGlobal('fetch', kernel.fetchFn)
    const mod = await loadModule()
    const api = mod as unknown as AnyApi

    // 红锚①：预修代码 listKernelSessionsFromKernel 未导出（undefined）
    expect(typeof api.listKernelSessionsFromKernel).toBe('function')

    const rows = await api.listKernelSessionsFromKernel()
    expect(rows.length).toBe(250)
    const v2Calls = kernel.calls.filter((c) => c.includes('/api/session'))
    expect(v2Calls.length).toBe(2) // 200 + 50
    expect(v2Calls[0]).toContain('limit=200')
    expect(v2Calls[1]).toContain('cursor=')
    expect(kernel.calls.some((c) => c.includes('/session?') && !c.includes('/api/session'))).toBe(false)
  })

  it('K1-b 分页集成：reconcile 以生产源回填 >100（红锚：修前只回填前 100）', async () => {
    const kernel = makeFakeKernel({ total: 250 })
    vi.stubGlobal('fetch', kernel.fetchFn)
    const mod = await loadModule()
    const api = mod as unknown as AnyApi

    expect(typeof api.listKernelSessionsFromKernel).toBe('function')
    const result = await mod.reconcileKernelMirrorSessions(api.listKernelSessionsFromKernel)
    expect(result).not.toBeNull()
    expect(result).toEqual({ listed: 250, registered: 250, skipped: 0, failed: 0 })
    expect(hoisted.registerKernelMirrorSession).toHaveBeenCalledTimes(250)
  })

  it('K1-c 有界迭代：核无限下一页时按页上限截断（不无界拉取）', async () => {
    process.env.EUREKA_KERNEL_MIRROR_PAGE_LIMIT = '10'
    process.env.EUREKA_KERNEL_MIRROR_MAX_PAGES = '2'
    const kernel = makeFakeKernel({ infiniteNext: true })
    vi.stubGlobal('fetch', kernel.fetchFn)
    const mod = await loadModule()
    const api = mod as unknown as AnyApi

    expect(typeof api.listKernelSessionsFromKernel).toBe('function')
    const rows = await api.listKernelSessionsFromKernel()
    expect(rows.length).toBe(20) // 2 页 × 10
    expect(kernel.calls.filter((c) => c.includes('/api/session')).length).toBe(2)
  })

  it('K1-d 有界时限：deadline 到达即停（返回已有页，不悬挂）', async () => {
    process.env.EUREKA_KERNEL_MIRROR_LIST_DEADLINE_MS = '20'
    const kernel = makeFakeKernel({ total: 250, delayMs: 60 })
    vi.stubGlobal('fetch', kernel.fetchFn)
    const mod = await loadModule()
    const api = mod as unknown as AnyApi

    expect(typeof api.listKernelSessionsFromKernel).toBe('function')
    const rows = await api.listKernelSessionsFromKernel()
    expect(rows.length).toBe(200) // 只剩第一页（第二页前 deadline 已到）
    expect(kernel.calls.filter((c) => c.includes('/api/session')).length).toBe(1)
  })

  it('K1-e 旧核降级：v2 路由 404 ⇒ 旧路由单发且显式 limit（不落回核默认 100）', async () => {
    process.env.EUREKA_KERNEL_MIRROR_LEGACY_LIMIT = '120'
    const kernel = makeFakeKernel({ total: 250, v2Status: 404 })
    vi.stubGlobal('fetch', kernel.fetchFn)
    const mod = await loadModule()
    const api = mod as unknown as AnyApi

    expect(typeof api.listKernelSessionsFromKernel).toBe('function')
    const rows = await api.listKernelSessionsFromKernel()
    expect(rows.length).toBe(120)
    const legacyCalls = kernel.calls.filter((c) => c.includes('/session?') && !c.includes('/api/session'))
    expect(legacyCalls.length).toBe(1)
    expect(legacyCalls[0]).toContain('limit=120')
  })

  it('K1-f 失败关闭：v2 中段 500 ⇒ 源上抛，reconcile 返回 null 且零写入', async () => {
    const kernel = makeFakeKernel({ total: 250, failOnCursor: true })
    vi.stubGlobal('fetch', kernel.fetchFn)
    const mod = await loadModule()
    const api = mod as unknown as AnyApi

    expect(typeof api.listKernelSessionsFromKernel).toBe('function')
    const result = await mod.reconcileKernelMirrorSessions(api.listKernelSessionsFromKernel)
    expect(result).toBeNull()
    expect(hoisted.registerKernelMirrorSession).not.toHaveBeenCalled()
  })

  it('K1-g 热扫轻量源：单请求首屏（防全量分页被 1s 节拍消费放大）', async () => {
    const kernel = makeFakeKernel({ total: 250 })
    vi.stubGlobal('fetch', kernel.fetchFn)
    const mod = await loadModule()
    const api = mod as unknown as AnyApi

    expect(typeof api.listKernelSessionsHotFromKernel).toBe('function')
    const rows = await api.listKernelSessionsHotFromKernel()
    expect(rows.length).toBe(200) // 单页上限（默认 200）——不跟随 cursor
    expect(kernel.calls.filter((c) => c.includes('/api/session')).length).toBe(1)
    expect(kernel.calls.some((c) => c.includes('cursor='))).toBe(false)
  })

  it('K1-h 热扫接线：优先轻量源（缺省回退全量源 = 旧行为）', async () => {
    vi.useFakeTimers()
    try {
      const mod = await loadModule()
      const api = mod as unknown as AnyApi
      expect(typeof api.listKernelSessionsHotFromKernel).toBe('function')

      mod.sessionRelay.register('ses_main_h', 'cherry_main_h', 'agent_x')
      mod.sessionRelay.markTurnActive('ses_main_h', vi.fn() as never, Date.now())

      const fullLister = vi.fn(async () => [] as unknown[])
      const hotLister = vi.fn(async () => [] as unknown[])
      mod.ensureDelegationHotWatch({
        listKernelSessions: fullLister,
        listKernelSessionsHot: hotLister,
        backfillDelayMs: 10 ** 9,
        reconnectPollMs: 10 ** 9
      } as unknown as Parameters<typeof mod.ensureDelegationHotWatch>[0])

      ;(mod.globalEventStream as unknown as { dispatch: (e: unknown) => void }).dispatch({ type: 'session.created' })
      await vi.advanceTimersByTimeAsync(10)
      await Promise.resolve()
      expect(hotLister).toHaveBeenCalled()
      expect(fullLister).not.toHaveBeenCalled()
      mod.stopDelegationHotWatch()
    } finally {
      vi.useRealTimers()
    }
  })
})

describe('K2 出生事件窗口缺口自愈（有界）', () => {
  it('K2-a 只登记正缓存未覆盖的新会话（已登记零 DB 触碰）', async () => {
    const mod = await loadModule()
    const api = mod as unknown as AnyApi

    expect(typeof api.runKernelMirrorGapHealOnce).toBe('function')

    // 先经 reconcile 建立正缓存（3 例）
    const first = await mod.reconcileKernelMirrorSessions(async () => [
      { kernelSessionId: 'ses_h1' },
      { kernelSessionId: 'ses_h2' },
      { kernelSessionId: 'ses_h3' }
    ])
    expect(first?.registered).toBe(3)
    expect(hoisted.registerKernelMirrorSession).toHaveBeenCalledTimes(3)

    // 心跳/重连自愈：列表含 5 例（2 新）——只登记 2 新
    const summary = await api.runKernelMirrorGapHealOnce(async () => [
      { kernelSessionId: 'ses_h1' },
      { kernelSessionId: 'ses_h2' },
      { kernelSessionId: 'ses_h3' },
      { kernelSessionId: 'ses_h4' },
      { kernelSessionId: 'ses_h5' }
    ])
    expect(summary).toEqual({
      listed: 5,
      created: 2,
      skippedKnown: 3,
      skippedExisting: 0,
      failed: 0,
      truncated: false
    })
    expect(hoisted.registerKernelMirrorSession).toHaveBeenCalledTimes(5)
  })

  it('K2-b 单飞：并发自愈共享同一在途（列表只拉一次）', async () => {
    const kernel = makeFakeKernel({ total: 5 })
    vi.stubGlobal('fetch', kernel.fetchFn)
    const mod = await loadModule()
    const api = mod as unknown as AnyApi

    expect(typeof api.runKernelMirrorGapHealOnce).toBe('function')
    const [a, b, c] = await Promise.all([
      api.runKernelMirrorGapHealOnce(api.listKernelSessionsFromKernel),
      api.runKernelMirrorGapHealOnce(api.listKernelSessionsFromKernel),
      api.runKernelMirrorGapHealOnce(api.listKernelSessionsFromKernel)
    ])
    expect(a).toEqual(b)
    expect(b).toEqual(c)
    expect(a.created).toBe(5)
    // 5 例 < 页上限 ⇒ v2 恰好 1 次列表请求（三并发共享）
    expect(kernel.calls.filter((c) => c.includes('/api/session')).length).toBe(1)
    expect(hoisted.registerKernelMirrorSession).toHaveBeenCalledTimes(5)
  })

  it('K2-c 失败退避有界：列表源失败 ⇒ 退避窗内触发直接跳过（零网络）', async () => {
    const mod = await loadModule()
    const api = mod as unknown as AnyApi

    expect(typeof api.runKernelMirrorGapHealOnce).toBe('function')
    const failing = vi.fn(async () => {
      throw new Error('kernel down')
    })
    const first = await api.runKernelMirrorGapHealOnce(failing)
    expect(first).toBeNull()
    expect(failing).toHaveBeenCalledTimes(1)

    const kernel = makeFakeKernel({ total: 3 })
    vi.stubGlobal('fetch', kernel.fetchFn)
    const second = await api.runKernelMirrorGapHealOnce(api.listKernelSessionsFromKernel)
    expect(second).toBeNull() // 退避窗内跳过
    expect(kernel.fetchFn).not.toHaveBeenCalled()
  })

  it('K2-d 心跳接线：healIntervalMs 周期触发且 stop 后停止（有界）', async () => {
    const mod = await loadModule()
    const api = mod as unknown as AnyApi
    expect(typeof api.runKernelMirrorGapHealOnce).toBe('function')

    const stop = mod.startKernelMirrorRegistration({
      listKernelSessions: async () => [{ kernelSessionId: 'ses_hb1' }, { kernelSessionId: 'ses_hb2' }],
      reconcileDelayMs: 60_000,
      healIntervalMs: 40
    } as Parameters<typeof mod.startKernelMirrorRegistration>[0])

    expect(await waitFor(() => hoisted.registerKernelMirrorSession.mock.calls.length >= 2, 2000, 10)).toBe(true)
    stop.stop()
    const countAtStop = hoisted.registerKernelMirrorSession.mock.calls.length
    await new Promise((r) => setTimeout(r, 150))
    expect(hoisted.registerKernelMirrorSession.mock.calls.length).toBe(countAtStop)
  })

  it('K2-e GES 重连边沿触发自愈（断窗丢帧对口）', async () => {
    const mod = await loadModule()
    const api = mod as unknown as AnyApi
    expect(typeof api.runKernelMirrorGapHealOnce).toBe('function')

    // 心跳关（healIntervalMs=0 经 deps 显式关）——只应由重连边沿触发
    mod.startKernelMirrorRegistration({
      listKernelSessions: async () => [{ kernelSessionId: 'ses_rc1' }],
      reconcileDelayMs: 60_000,
      healIntervalMs: 0
    } as Parameters<typeof mod.startKernelMirrorRegistration>[0])

    const stream = mod.globalEventStream as unknown as { setConnected: (v: boolean) => void }
    stream.setConnected(true)
    expect(await waitFor(() => hoisted.registerKernelMirrorSession.mock.calls.length >= 1, 2000, 10)).toBe(true)
    expect(hoisted.registerKernelMirrorSession).toHaveBeenCalledWith(expect.objectContaining({ kernelSessionId: 'ses_rc1' }))
    mod.stopKernelMirrorRegistration()
  })
})

describe('K3 登记面已更新信号（供 D5 消费）', () => {
  it('K3-a 有新增登记 ⇒ 事件触发 + revision 递增（载荷含来源与计数）', async () => {
    const mod = await loadModule()
    const api = mod as unknown as AnyApi
    expect(typeof api.onKernelMirrorRegistryUpdated).toBe('function')
    expect(typeof api.getKernelMirrorRegistryStatus).toBe('function')

    const seen: unknown[] = []
    const off = api.onKernelMirrorRegistryUpdated((update: unknown) => seen.push(update))

    const result = await mod.reconcileKernelMirrorSessions(async () => [
      { kernelSessionId: 'ses_s1' },
      { kernelSessionId: 'ses_s2' }
    ])
    expect(result?.registered).toBe(2)
    expect(seen.length).toBe(1)
    expect(seen[0]).toMatchObject({ revision: 1, source: 'reconcile', created: 2, failed: 0 })
    expect(api.getKernelMirrorRegistryStatus().revision).toBe(1)
    off()
  })

  it('K3-b 无新增（全为幂等命中）⇒ 不触发事件（禁洪泛）', async () => {
    hoisted.registerKernelMirrorSession.mockImplementation(async (info: { kernelSessionId: string }) => ({
      cherryId: `session_for_${info.kernelSessionId}`,
      created: false
    }))
    const mod = await loadModule()
    const api = mod as unknown as AnyApi
    expect(typeof api.onKernelMirrorRegistryUpdated).toBe('function')

    const seen: unknown[] = []
    const off = api.onKernelMirrorRegistryUpdated((update: unknown) => seen.push(update))
    const result = await mod.reconcileKernelMirrorSessions(async () => [{ kernelSessionId: 'ses_dup' }])
    expect(result).toEqual({ listed: 1, registered: 0, skipped: 1, failed: 0 })
    expect(seen.length).toBe(0)
    expect(api.getKernelMirrorRegistryStatus().revision).toBe(0)
    off()
  })

  it('K3-c nested session.created real-time registration => source=birth edge (root subtree refresh reachable)', async () => {
    const mod = await loadModule()
    const api = mod as unknown as AnyApi
    const seen: unknown[] = []
    const off = api.onKernelMirrorRegistryUpdated((update: unknown) => seen.push(update))
    mod.startKernelMirrorRegistration({
      listKernelSessions: async () => [],
      reconcileDelayMs: 60_000,
      healIntervalMs: 0
    } as Parameters<typeof mod.startKernelMirrorRegistration>[0])
    ;(mod.globalEventStream as unknown as { dispatch: (e: unknown) => void }).dispatch({
      type: 'session.created',
      sessionID: 'ses_nested_birth',
      data: { info: { id: 'ses_nested_birth', parentID: 'ses_parent', agent: 'general', title: 'nested' } }
    })
    expect(await waitFor(() => seen.length > 0)).toBe(true)
    expect(seen[0]).toMatchObject({ source: 'birth', created: 1 })
    expect(api.getKernelMirrorRegistryStatus().revision).toBe(1)
    mod.stopKernelMirrorRegistration()
    off()
  })
})
