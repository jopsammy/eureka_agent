/**
 * 终止 pending-stop 有界重试（叶 P · §7.3-bis）——先红后修。
 *
 * 症状②真实窗口（通道 B MDLT 发现）：send 后**立刻**点停（根尚未 busy）⇒ finalize 走
 * R-ALL-SILENT-NOOP 返回 null；IPC fire-and-forget + Fork5a 无本地 abort ⇒ stop intent 丢失。
 *
 * 修复：root 专属 pending-stop 单飞重试（500ms，30s 上限），根一旦 busy 即 interrupt+cascade+record。
 *
 * 硬判据：重试后 busy ⇒ root record 恰 1（frameId 与首发同、稳定键同）+ interrupt 恰 1；重复
 * 点击/并发不产第二条；超时无 record（不伪造）、pending 清、无残留定时器。
 * 观测值：/interrupt HTTP 次数。
 *
 * 红先证（修前）：wrapper 缺失 ⇒ 用 finalizeHumanGlobalStop 兜底 ⇒ 首停 null 后无重试 ⇒
 * P_new1「重试后 busy ⇒ record」必 FAIL。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  getKernelSessionMapping: vi.fn(),
  getSession: vi.fn(),
  ensureReady: vi.fn()
}))

const ORIGINAL_STOP_BUSY_COALESCE = process.env.EUREKA_STOP_BUSY_COALESCE_MS
const RETRY_MS = 500
const TIMEOUT_MS = 30_000

vi.mock('@main/apiServer/utils', () => ({ getAvailableProviders: vi.fn(() => []) }))
vi.mock('@main/services/OpenCodeKernelManager', () => ({
  openCodeKernelManager: { ensureReady: hoisted.ensureReady },
  buildKernelProviderConfig: vi.fn(() => ({ key: 'mock-provider', config: { models: {} } }))
}))
vi.mock('../SessionService', () => ({
  sessionService: {
    getKernelSessionMapping: hoisted.getKernelSessionMapping,
    getSession: hoisted.getSession,
    registerChildSession: vi.fn(),
    registerKernelMirrorSession: vi.fn()
  }
}))

type Mod = typeof import('../EurekaAgentService')

let mod: Mod
let interruptCalls: string[] = []
let busyIds: string[] = []

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })
}

function installFetchMock(): void {
  const fetchMock = vi.fn(async (input: unknown) => {
    const url =
      typeof input === 'string'
        ? input
        : input instanceof URL
          ? input.href
          : String((input as { url?: string })?.url ?? input)
    if (url.includes('/interrupt')) {
      interruptCalls.push(url)
      return jsonResponse({ data: { accepted: true, affectedSessionIds: ['kern_root'] } })
    }
    if (url.includes('/session/status')) return jsonResponse({ data: busyIds })
    if (url.includes('/children')) return jsonResponse({ data: [] })
    return jsonResponse({ data: [] })
  })
  vi.spyOn(globalThis, 'fetch').mockImplementation(fetchMock as never)
}

async function loadModule(): Promise<Mod> {
  vi.resetModules()
  return vi.importActual<Mod>('../EurekaAgentService')
}

function stopInput(frameId: string, sessionId = 'root') {
  return {
    sessionId,
    kernelSessionId: null,
    preBusyKernelIds: null,
    requestedAt: '2026-12-08T00:00:00.000Z',
    frameId,
    idempotencyKey: `prov-${frameId}`
  }
}

type StopInput = ReturnType<typeof stopInput>
type RetryFn = { requestHumanGlobalStopWithRetry?: (input: StopInput) => ReturnType<Mod['finalizeHumanGlobalStop']> }
type TestHooks = {
  __hasPendingGlobalStopForTest?: (sessionId: string) => boolean
  __resetPendingGlobalStopsForTest?: () => void
}

function requestStop(input: StopInput): ReturnType<Mod['finalizeHumanGlobalStop']> {
  const withRetry = (mod as unknown as RetryFn).requestHumanGlobalStopWithRetry
  return (withRetry ?? mod.finalizeHumanGlobalStop)(input)
}

function hasPending(sessionId: string): boolean {
  const fn = (mod as unknown as TestHooks).__hasPendingGlobalStopForTest
  return fn ? fn(sessionId) : false
}

describe('pending global stop 有界重试（叶 P · §7.3-bis）', () => {
  beforeEach(async () => {
    process.env.EUREKA_STOP_BUSY_COALESCE_MS = '0'
    interruptCalls = []
    busyIds = []
    installFetchMock()
    mod = await loadModule()
    vi.useFakeTimers()
    mod.__resetGlobalStopIdempotencyForTest()
    mod.__resetF39RunIncarnationsForTest()
    ;(mod as unknown as TestHooks).__resetPendingGlobalStopsForTest?.()
    mod.sessionRelay.register('kern_root', 'root', 'eureka')
    hoisted.getKernelSessionMapping.mockReset().mockImplementation(async (rowId: string) => {
      if (rowId === 'root') return { agentId: 'eureka', agentSessionId: 'kern_root' }
      if (rowId === 'child') return { agentId: 'eureka', agentSessionId: 'kern_child' }
      return undefined
    })
    hoisted.getSession.mockReset().mockResolvedValue(undefined)
  })

  afterEach(() => {
    ;(mod as unknown as TestHooks).__resetPendingGlobalStopsForTest?.()
    vi.useRealTimers()
    if (ORIGINAL_STOP_BUSY_COALESCE === undefined) delete process.env.EUREKA_STOP_BUSY_COALESCE_MS
    else process.env.EUREKA_STOP_BUSY_COALESCE_MS = ORIGINAL_STOP_BUSY_COALESCE
    vi.restoreAllMocks()
  })

  it('P_new1 首发 root 未 busy ⇒ 不产 record；重试后 busy ⇒ interrupt 恰 1 + record 恰 1（同 frameId）', async () => {
    const pending = requestStop(stopInput('p1'))
    await vi.advanceTimersByTimeAsync(0)
    expect(mod.getRootTerminalRecord('p1'), '首发无 busy 不产 record').toBeUndefined()
    expect(interruptCalls.length, '首发无 busy 不中断').toBe(0)

    busyIds = ['kern_root']
    await vi.advanceTimersByTimeAsync(RETRY_MS)
    const rec = await pending

    expect(rec, '重试后 busy 产 record').toBeTruthy()
    expect(rec!.frameId, 'frameId 与首发同').toBe('p1')
    expect(interruptCalls.length, 'root busy ⇒ interrupt 恰 1').toBe(1)
    expect(mod.getRootTerminalRecord('p1'), 'root record 恰 1').toBe(rec)
    expect(mod.getRootTerminalRecordByStopKey(rec!.idempotencyKey), '稳定键 → 同一 record').toBe(rec)
    expect(hasPending('root'), '成功后 pending 清').toBe(false)
  })

  it('P_new2 重复点击/并发 ⇒ 不产第二条 record（单飞 + 在途/事后幂等）', async () => {
    const p1 = requestStop(stopInput('dupA'))
    const p2 = requestStop(stopInput('dupB'))
    await vi.advanceTimersByTimeAsync(0)
    busyIds = ['kern_root']
    await vi.advanceTimersByTimeAsync(RETRY_MS)

    const [r1, r2] = await Promise.all([p1, p2])
    expect(r1, '并发点击收敛出 record').toBeTruthy()
    expect(r2, '第二次点击复用同一 pending').toBe(r1)
    expect([mod.getRootTerminalRecord('dupA'), mod.getRootTerminalRecord('dupB')].filter(Boolean).length, '仅 1 条 frame record').toBe(1)
    expect(mod.getRootTerminalRecordByStopKey(r1!.idempotencyKey), '稳定键 → 同一 record').toBe(r1)
  })

  it('P_new3 30s 超时仍无 run ⇒ 无 record（不伪造）+ pending 清 + 无重试残留', async () => {
    const pending = requestStop(stopInput('to1'))
    await vi.advanceTimersByTimeAsync(0)
    expect(mod.getRootTerminalRecord('to1')).toBeUndefined()

    await vi.advanceTimersByTimeAsync(TIMEOUT_MS + 1_000)
    const rec = await pending
    expect(rec, '超时不伪造 record').toBeNull()
    expect(mod.getRootTerminalRecord('to1'), '超时无 record').toBeUndefined()
    expect(hasPending('root'), '超时后 pending 清').toBe(false)

    // 超时后继续推进时间：不得再产 record / 不残留重试循环。
    await vi.advanceTimersByTimeAsync(RETRY_MS * 4)
    expect(mod.getRootTerminalRecord('to1'), '超时后无迟到 record').toBeUndefined()
    expect(hasPending('root'), '超时后 pending 保持清').toBe(false)
  })

  it('非根 stop ⇒ 不登记 pending（保持原单次 finalize）', async () => {
    mod.sessionRelay.registerChildRelay('kern_child', 'child', 'eureka', 'root')
    busyIds = []
    const rec = await requestStop(stopInput('nr1', 'child'))
    expect(rec, '非根不产 root record').toBeNull()
    expect(hasPending('child'), '非根不登记 pending').toBe(false)
  })
})
