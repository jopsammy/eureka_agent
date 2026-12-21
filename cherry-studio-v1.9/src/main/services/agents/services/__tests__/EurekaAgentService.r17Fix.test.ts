/**
 * R17-FIX（2026-11-20，人类批准「只修好，不跑 R17 采样」）：
 *
 * - R-PANEL：主进程 kernel session list 读面契约兼容。
 *   真实核（Prokaryon 栈）legacy `GET /session` 返回 `{sessions:[...], next_cursor}`，
 *   行键 `session_id`（`/api/session` 404）；旧解析器只接受 Array / `{data:[]}` + `r.id`
 *   ⇒ delegation backfill / kernel mirror reconcile / gap heal 永久 fail-closed。
 * - R-ROOT-NOOP：`finalizeHumanGlobalStopInner` 的 abort 前 busy 快照可能过旧
 *   （coalesced TTL）⇒ 真实 root-stop 被误判「全静默」而不产 root record。
 *
 * 纪律：popper-sword 六步（先布探针 → 红先证 → 红归因锚 → 收口）。本文件先于产品修复落盘，
 * 首跑必须红（R-PANEL 抛 shape invalid / R-ROOT-NOOP 返回 null），修复后转绿。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

vi.setConfig({ testTimeout: 60_000 })

const hoisted = vi.hoisted(() => ({
  registerChildSession: vi.fn(),
  registerKernelMirrorSession: vi.fn(),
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
    registerKernelMirrorSession: hoisted.registerKernelMirrorSession,
    getKernelSessionMapping: hoisted.getKernelSessionMapping,
    getSession: hoisted.getSession
  }
}))

type Mod = typeof import('../EurekaAgentService')

const ENV_KEYS = [
  'EUREKA_STOP_BUSY_COALESCE_MS',
  'EUREKA_KERNEL_MIRROR_PAGE_LIMIT',
  'EUREKA_KERNEL_MIRROR_MAX_PAGES',
  'EUREKA_KERNEL_MIRROR_LIST_DEADLINE_MS',
  'EUREKA_KERNEL_MIRROR_LEGACY_LIMIT'
]

let envSnapshot: Record<string, string | undefined> = {}

async function loadModule(): Promise<Mod> {
  vi.resetModules()
  return vi.importActual<Mod>('../EurekaAgentService')
}

beforeEach(() => {
  envSnapshot = {}
  for (const key of ENV_KEYS) {
    envSnapshot[key] = process.env[key]
    delete process.env[key]
  }
  hoisted.registerChildSession.mockReset()
  hoisted.registerKernelMirrorSession.mockReset().mockImplementation(async (info: { kernelSessionId: string }) => ({
    cherryId: `session_for_${info.kernelSessionId}`,
    created: true
  }))
  hoisted.getSession.mockReset().mockResolvedValue(undefined)
})

afterEach(() => {
  for (const key of ENV_KEYS) {
    if (envSnapshot[key] === undefined) delete process.env[key]
    else process.env[key] = envSnapshot[key]
  }
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
})

// ---------------------------------------------------------------------------
// R-PANEL：kernel session list 读面
// ---------------------------------------------------------------------------

interface KernelShapeOptions {
  /** legacy /session 行是否使用真实行键 session_id（否则旧 id）。 */
  rowKey?: 'session_id' | 'id'
  /** legacy /session 信封：真实核 {sessions,next_cursor} / 旧 {data} / 裸数组。 */
  envelope?: 'sessions' | 'data' | 'array'
  /** /api/session 是否可用（默认真实核 404）。 */
  v2?: boolean
}

function legacyRows(rowKey: 'session_id' | 'id'): Array<Record<string, unknown>> {
  return Array.from({ length: 12 }, (_, i) => {
    const kernelId = `ses_r17fix${String(i).padStart(3, '0')}`
    const row: Record<string, unknown> = {
      state: 'idle',
      created_at_ms: 1_790_000_000_000 + i * 1000,
      updated_at_ms: 1_790_000_000_500 + i * 1000,
      agent: 'eureka',
      title: `r17-fix-session-${i}`,
      parentID: i === 0 ? null : 'ses_r17fix000',
      metadata: { parent_session_id: i === 0 ? null : 'ses_r17fix000' }
    }
    if (rowKey === 'session_id') row.session_id = kernelId
    else row.id = kernelId
    return row
  })
}

function makeKernelFetch(opts?: KernelShapeOptions): ReturnType<typeof vi.fn> {
  const rowKey = opts?.rowKey ?? 'session_id'
  const envelope = opts?.envelope ?? 'sessions'
  const v2 = opts?.v2 ?? false
  const rows = legacyRows(rowKey)
  return vi.fn(async (input: unknown): Promise<Response> => {
    const url = new URL(String(input))
    if (url.pathname === '/api/session') {
      if (!v2) return new Response('', { status: 404 })
      return new Response(JSON.stringify({ data: rows, cursor: {} }), {
        status: 200,
        headers: { 'content-type': 'application/json' }
      })
    }
    if (url.pathname === '/session') {
      const body =
        envelope === 'sessions'
          ? JSON.stringify({ sessions: rows, next_cursor: null })
          : envelope === 'data'
            ? JSON.stringify({ data: rows })
            : JSON.stringify(rows)
      return new Response(body, { status: 200, headers: { 'content-type': 'application/json' } })
    }
    if (/^\/session\/[^/]+\/children$/.test(url.pathname)) {
      return new Response(JSON.stringify([]), { status: 200, headers: { 'content-type': 'application/json' } })
    }
    if (url.pathname === '/api/session/status') {
      return new Response(JSON.stringify({ data: [] }), {
        status: 200,
        headers: { 'content-type': 'application/json' }
      })
    }
    return new Response('', { status: 404 })
  })
}

describe('R-PANEL: kernel session list read-side compatibility', () => {
  it('legacy {sessions,next_cursor} + row-key session_id is recognized (full source)', async () => {
    const fetchFn = makeKernelFetch({ rowKey: 'session_id', envelope: 'sessions', v2: false })
    vi.stubGlobal('fetch', fetchFn)
    const mod = await loadModule()

    // 红锚（预修实现）：legacy 信封/行键不被接受 ⇒ throws 'kernel session list payload shape invalid'.
    const rows = await mod.listKernelSessionsFromKernel()
    expect(rows.length).toBe(12)
    expect(rows[0].kernelSessionId).toBe('ses_r17fix000')
    expect(rows[1].parentKernelSessionId).toBe('ses_r17fix000')
    expect(rows[1].timeCreated).toBe(1_790_000_001_000)
    expect(rows[1].agent).toBe('eureka')
    expect(rows[1].title).toBe('r17-fix-session-1')
  })

  it('legacy {sessions,next_cursor} + row-key session_id is recognized (hot source)', async () => {
    const fetchFn = makeKernelFetch({ rowKey: 'session_id', envelope: 'sessions', v2: false })
    vi.stubGlobal('fetch', fetchFn)
    const mod = await loadModule()

    const rows = await mod.listKernelSessionsHotFromKernel()
    expect(rows.length).toBe(12)
    expect(rows[0].kernelSessionId).toBe('ses_r17fix000')
  })

  it('legacy {sessions,next_cursor} + row-key session_id registers children (backfill path)', async () => {
    const fetchFn = makeKernelFetch({ rowKey: 'session_id', envelope: 'sessions', v2: false })
    vi.stubGlobal('fetch', fetchFn)
    const mod = await loadModule()

    const result = await mod.reconcileKernelMirrorSessions(mod.listKernelSessionsFromKernel)
    expect(result).toEqual({ listed: 12, registered: 12, skipped: 0, failed: 0 })
    expect(hoisted.registerKernelMirrorSession).toHaveBeenCalledTimes(12)
    expect(hoisted.registerKernelMirrorSession).toHaveBeenCalledWith(
      expect.objectContaining({ kernelSessionId: 'ses_r17fix001', parentKernelSessionId: 'ses_r17fix000' })
    )
  })

  it('old shapes remain compatible: bare array rows + r.id', async () => {
    const fetchFn = makeKernelFetch({ rowKey: 'id', envelope: 'array', v2: false })
    vi.stubGlobal('fetch', fetchFn)
    const mod = await loadModule()

    const rows = await mod.listKernelSessionsFromKernel()
    expect(rows.length).toBe(12)
    expect(rows[0].kernelSessionId).toBe('ses_r17fix000')
  })

  it('old shapes remain compatible: {data:[]} rows + r.id', async () => {
    const fetchFn = makeKernelFetch({ rowKey: 'id', envelope: 'data', v2: false })
    vi.stubGlobal('fetch', fetchFn)
    const mod = await loadModule()

    const rows = await mod.listKernelSessionsFromKernel()
    expect(rows.length).toBe(12)
    expect(rows[0].kernelSessionId).toBe('ses_r17fix000')
  })

  it('v2 {data,cursor} path still works', async () => {
    const fetchFn = makeKernelFetch({ rowKey: 'id', envelope: 'data', v2: true })
    vi.stubGlobal('fetch', fetchFn)
    const mod = await loadModule()

    const rows = await mod.listKernelSessionsFromKernel()
    expect(rows.length).toBe(12)
    expect(rows[0].kernelSessionId).toBe('ses_r17fix000')
  })

  it('genuinely malformed payload still fails closed (no silent empty)', async () => {
    const fetchFn = vi.fn(async (input: unknown): Promise<Response> => {
      const url = new URL(String(input))
      if (url.pathname === '/api/session') return new Response('', { status: 404 })
      if (url.pathname === '/session') {
        return new Response(JSON.stringify({ nonsense: true }), {
          status: 200,
          headers: { 'content-type': 'application/json' }
        })
      }
      return new Response('', { status: 404 })
    })
    vi.stubGlobal('fetch', fetchFn)
    const mod = await loadModule()

    await expect(mod.listKernelSessionsFromKernel()).rejects.toThrow(/payload shape invalid/)
  })
})

// ---------------------------------------------------------------------------
// R-ROOT-NOOP：human global stop 稳定产出 root record
// ---------------------------------------------------------------------------

interface RootStopKernel {
  fetchFn: ReturnType<typeof vi.fn>
  busyCalls: string[]
}

function makeRootStopKernel(busySequence: string[][]): RootStopKernel {
  const busyCalls: string[] = []
  let busyIndex = 0
  const fetchFn = vi.fn(async (input: unknown): Promise<Response> => {
    const url = new URL(String(input))
    if (url.pathname === '/api/session/status') {
      busyCalls.push(url.pathname + (url.search || ''))
      const ids = busySequence[Math.min(busyIndex, busySequence.length - 1)] ?? []
      busyIndex += 1
      return new Response(JSON.stringify({ data: ids }), {
        status: 200,
        headers: { 'content-type': 'application/json' }
      })
    }
    if (/^\/session\/[^/]+\/children$/.test(url.pathname)) {
      return new Response(JSON.stringify([]), { status: 200, headers: { 'content-type': 'application/json' } })
    }
    return new Response(JSON.stringify({ data: { ok: false } }), {
      status: 200,
      headers: { 'content-type': 'application/json' }
    })
  })
  return { fetchFn, busyCalls }
}

async function prepareRoot(mod: Mod): Promise<void> {
  mod.sessionRelay.register('kern_root', 'root', 'eureka')
  hoisted.getKernelSessionMapping.mockReset().mockImplementation(async (rowId: string) => {
    const kernel = rowId === 'root' ? 'kern_root' : undefined
    return kernel ? { agentId: 'eureka', agentSessionId: kernel } : undefined
  })
  vi.spyOn(mod.childSessionCoordinator, 'stop').mockResolvedValue({
    childSessionId: '',
    state: 'failed',
    reason: 'human_aborted'
  } as never)
}

describe('R-ROOT-NOOP: stable root terminal record on human global stop', () => {
  it('stale empty pre-busy snapshot is re-confirmed fresh and produces root record', async () => {
    process.env.EUREKA_STOP_BUSY_COALESCE_MS = '0'
    const kernel = makeRootStopKernel([['kern_root']])
    vi.stubGlobal('fetch', kernel.fetchFn)
    const mod = await loadModule()
    await prepareRoot(mod)

    // 红锚（预修实现）：preBusy=∅ ⇒ activity inactive ⇒ no-op ⇒ null（record 不产）。
    const record = await mod.finalizeHumanGlobalStop({
      sessionId: 'root',
      kernelSessionId: 'kern_root',
      preBusyKernelIds: new Set<string>(), // stale snapshot: root missing
      requestedAt: '2026-11-20T00:00:00.000Z',
      frameId: 'trm_r17fix_stale',
      idempotencyKey: 'global-stop:root:r17fix-stale'
    })

    expect(record).not.toBeNull()
    expect(record).toMatchObject({
      targetSessionId: 'root',
      parentSessionId: null,
      scope: 'root',
      actor: 'human',
      state: 'cancelled',
      cause: 'human_terminated'
    })
    expect(record?.frameId).toBe('trm_r17fix_stale')
    // 器械自检：新鲜 busy 读确实发生（观测动作发生，红绿才有意义）。
    expect(kernel.busyCalls.some((c) => c.includes('fresh=1'))).toBe(true)
  })

  it('normal busy snapshot keeps producing root record (no regression)', async () => {
    process.env.EUREKA_STOP_BUSY_COALESCE_MS = '0'
    const kernel = makeRootStopKernel([['kern_root']])
    vi.stubGlobal('fetch', kernel.fetchFn)
    const mod = await loadModule()
    await prepareRoot(mod)

    const record = await mod.finalizeHumanGlobalStop({
      sessionId: 'root',
      kernelSessionId: 'kern_root',
      preBusyKernelIds: new Set<string>(['kern_root']),
      requestedAt: '2026-11-20T00:00:01.000Z',
      frameId: 'trm_r17fix_normal',
      idempotencyKey: 'global-stop:root:r17fix-normal'
    })

    expect(record).not.toBeNull()
    expect(record?.frameId).toBe('trm_r17fix_normal')
  })

  it('root busy with no running descendants still yields root record (targetRunId carries root)', async () => {
    process.env.EUREKA_STOP_BUSY_COALESCE_MS = '0'
    const kernel = makeRootStopKernel([['kern_root']])
    vi.stubGlobal('fetch', kernel.fetchFn)
    const mod = await loadModule()
    await prepareRoot(mod)

    const record = await mod.finalizeHumanGlobalStop({
      sessionId: 'root',
      kernelSessionId: 'kern_root',
      preBusyKernelIds: new Set<string>(['kern_root']),
      requestedAt: '2026-11-20T00:00:02.000Z',
      frameId: 'trm_r17fix_rootonly',
      idempotencyKey: 'global-stop:root:r17fix-rootonly'
    })

    expect(record).not.toBeNull()
    expect(record?.targetRunId).toBeTruthy()
    expect(record?.affectedRuns).toEqual([])
  })

  it('truly silent subtree still no-ops (no fabricated record)', async () => {
    process.env.EUREKA_STOP_BUSY_COALESCE_MS = '0'
    const kernel = makeRootStopKernel([[]])
    vi.stubGlobal('fetch', kernel.fetchFn)
    const mod = await loadModule()
    await prepareRoot(mod)

    const record = await mod.finalizeHumanGlobalStop({
      sessionId: 'root',
      kernelSessionId: 'kern_root',
      preBusyKernelIds: new Set<string>(),
      requestedAt: '2026-11-20T00:00:03.000Z',
      frameId: 'trm_r17fix_silent',
      idempotencyKey: 'global-stop:root:r17fix-silent'
    })

    expect(record).toBeNull()
  })
})
