// F702 面-B · W4-05（C5）fresh 消费者显式化 —— 级联停止链空闲确认 / 停止面快照。
//
// 承重判据：
//   m1 停止链显式消费 `?fresh=1`（请求存在且被用于判定）
//   m2 非 fresh 路径仍命中 120ms EAS TTL（500ms 桥缓存保留由桥侧套件证，另见 p3_bridge）
//   m3 fresh 不可达 ⇒ 明确 'unknown'（不静默当作新鲜 / 不当已停）
//   m4 停止确认时延：RED（改前非 fresh 轮询在 TTL 内滞留）→ GREEN（fresh 即时确认）
//
// 红先证（两跑制，同一断言两输入）：
//   RED   = `C5_MODE=red`：subject = **改前**生产轮询形态
//           （`getKernelBusySessionIdsCoalesced()` 无 fresh，逐拍回放 120ms TTL），
//           断言「无 fresh=1 且能 30ms 内确认 idle」⇒ 必须失败（滞后 + 零 fresh）。
//   GREEN = `C5_MODE=green`（缺省）：subject = 改后 `__pollKernelSessionIdleForTest`
//           （默认 fresh，经 readKernelBusyFreshBounded）⇒ 通过。
//
// 器械自检：每条断言附 fetch URL 列表 / 调用次数（观测动作未发生即失败）。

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

interface BusyRouterState {
  calls: number
  urls: string[]
}

function installBusyRouter(
  busy: (call: number, url: string) => Response | Promise<Response>
): BusyRouterState {
  const state: BusyRouterState = { calls: 0, urls: [] }
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
    const url = String(input)
    if (url.includes('/api/session/status')) {
      state.calls += 1
      state.urls.push(url)
      return busy(state.calls, url)
    }
    throw new Error(`unexpected fetch in test: ${url}`)
  })
  return state
}

const freshUrls = (state: BusyRouterState): string[] =>
  state.urls.filter((u) => u.includes('fresh=1'))

/** 改前生产轮询形态（逐字语义）：非 fresh coalesced，TTL 内回放旧快照。 */
async function legacyPollKernelSessionIdle(
  mod: Mod,
  sid: string,
  opts: { attempts: number; intervalMs: number }
): Promise<boolean | 'unknown'> {
  for (let attempt = 0; attempt < opts.attempts; attempt++) {
    try {
      const busy = await mod.getKernelBusySessionIdsCoalesced()
      if (!busy.includes(sid)) return false
    } catch {
      /* 单次不可达不作为证据 */
    }
    await new Promise((resolve) => setTimeout(resolve, opts.intervalMs))
  }
  return 'unknown'
}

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

const RED = process.env.C5_MODE === 'red'

;(RED ? describe : describe.skip)('C5 RED · 改前非 fresh 轮询（反事实）', () => {
  it('C5-R1 m1：改前停止链无显式 fresh=1（期望失败）', async () => {
    const mod = await loadModuleWithEnv()
    const router = installBusyRouter((call) => jsonResponse({ data: call === 1 ? ['ses_r'] : [] }))
    await mod.getKernelBusySessionIdsCoalesced() // 播种 120ms TTL 缓存 = busy
    await legacyPollKernelSessionIdle(mod, 'ses_r', { attempts: 40, intervalMs: 10 })

    // 与 GREEN 同形断言：必须有 fresh=1（RED 期望失败：零 fresh）
    expect(freshUrls(router).length, 'RED: 改前无显式 fresh=1').toBeGreaterThan(0)

    console.info('[C5-SELFCHECK-RED-M1]', JSON.stringify({
      mode: 'red', fetchCalls: router.calls, freshCount: freshUrls(router).length, urls: router.urls
    }))
  }, 15_000)

  it('C5-R2 m4：改前在 120ms TTL 内滞留 busy，确认滞后（期望失败）', async () => {
    const mod = await loadModuleWithEnv()
    const router = installBusyRouter((call) => jsonResponse({ data: call === 1 ? ['ses_r'] : [] }))
    await mod.getKernelBusySessionIdsCoalesced()

    const t0 = Date.now()
    const idle = await legacyPollKernelSessionIdle(mod, 'ses_r', { attempts: 40, intervalMs: 10 })
    const dt = Date.now() - t0

    // 与 GREEN 同形断言：idle 必须被即时确认（RED 期望失败：TTL 内滞留）
    expect(idle === false && dt < 30, `RED: 确认滞后 dt=${dt}ms`).toBe(true)

    console.info('[C5-SELFCHECK-RED-M4]', JSON.stringify({
      mode: 'red', fetchCalls: router.calls, freshCount: freshUrls(router).length, idle, elapsedMs: dt
    }))
  }, 15_000)
})

;(RED ? describe.skip : describe)('C5 GREEN · 显式 fresh 消费', () => {
  it('C5-G1 m1/m4：级联空闲确认显式 fresh=1 且即时确认（bypass 120ms TTL）', async () => {
    const mod = await loadModuleWithEnv()
    const router = installBusyRouter((call) => jsonResponse({ data: call === 1 ? ['ses_g'] : [] }))
    await mod.getKernelBusySessionIdsCoalesced() // 播下 stale busy（120ms 内本应回放）
    expect(router.calls).toBe(1)

    const t0 = Date.now()
    const idle = await mod.__pollKernelSessionIdleForTest('ses_g', { attempts: 3, intervalMs: 5 })
    const dt = Date.now() - t0

    expect(idle).toBe(false)
    expect(freshUrls(router).length).toBeGreaterThan(0)
    expect(router.urls[1]).toContain('fresh=1')
    expect(dt).toBeLessThan(30)

    console.info('[C5-SELFCHECK-G1]', JSON.stringify({
      mode: 'green', fetchCalls: router.calls, urls: router.urls, idle, elapsedMs: dt
    }))
  }, 15_000)

  it('C5-G2 m2：非 fresh 路径仍命中 120ms TTL；fresh 显式旁路（500ms 缓存保留在桥侧）', async () => {
    const mod = await loadModuleWithEnv()
    const router = installBusyRouter(() => jsonResponse({ data: ['ses_c'] }))

    await mod.getKernelBusySessionIdsCoalesced()
    await mod.getKernelBusySessionIdsCoalesced()
    expect(router.calls, '非 fresh：TTL 内只实算一次（缓存命中）').toBe(1)
    expect(freshUrls(router).length, '非 fresh 不得被计入 fresh').toBe(0)

    await mod.getKernelBusySessionIdsCoalesced({ fresh: true })
    expect(router.calls, 'fresh：显式旁路 TTL 实算一次').toBe(2)
    expect(router.urls[1]).toContain('fresh=1')

    console.info('[C5-SELFCHECK-G2]', JSON.stringify({
      mode: 'green', fetchCalls: router.calls, urls: router.urls
    }))
  }, 15_000)

  it('C5-G3 m3：fresh 不可达 ⇒ unknown（不静默当新鲜 / 不当已停）', async () => {
    const mod = await loadModuleWithEnv()
    const router = installBusyRouter((call) => {
      if (call === 1) return jsonResponse({ data: ['ses_u'] })
      throw new Error('bridge unreachable (injected)')
    })
    await mod.getKernelBusySessionIdsCoalesced() // 播下 busy（不可作为 fresh 证据）

    const r = await mod.__pollKernelSessionIdleForTest('ses_u', { attempts: 2, intervalMs: 1 })
    expect(r).toBe('unknown')
    expect(freshUrls(router).length).toBeGreaterThan(0)

    console.info('[C5-SELFCHECK-G3]', JSON.stringify({
      mode: 'green', fetchCalls: router.calls, urls: router.urls, result: r
    }))
  }, 15_000)
})
