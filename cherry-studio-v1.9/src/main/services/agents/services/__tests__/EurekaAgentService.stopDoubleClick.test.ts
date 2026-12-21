/**
 * 终止按钮幂等（主进程执行权威）——叶 P 波次 1 红先证 + D1(E1b) 回归。
 *
 * 方案：.trae/documents/20261208_模块0_终止按钮幂等修复方案.md §7.3 / §7.4
 *
 * 硬判据（产品对错）：同一逻辑 run 的并发连点 ⇒ root TerminalRecord 恰 1；新 run（runId 不同，
 * 无 idle 观测）⇒ 独立 record（I9 新 incarnation）；root busy 时 interruptKernelSession(root) ≥1。
 * 观测值（不作产品红绿）：/interrupt HTTP 次数（核幂等吸收）。
 *
 * 语义注（D1/E1b 后）：finalize 结束 run incarnation，故「首停完成后」的顺序二次 stop 在
 * incarnation 层已无法与真实新 run 区分——按 f39 I9 视为新 run（E1b）。同一 run 的“连点”
 * 由并发在途去重（globalStopInflight）收敛为 1 条 record；带 idle 观测的新 run 由 E1a 覆盖。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  getKernelSessionMapping: vi.fn(),
  getSession: vi.fn(),
  ensureReady: vi.fn()
}))

const ORIGINAL_STOP_BUSY_COALESCE = process.env.EUREKA_STOP_BUSY_COALESCE_MS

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
    if (url.includes('/session/status')) return jsonResponse({ data: ['kern_root'] })
    if (url.includes('/children')) return jsonResponse({ data: [] })
    return jsonResponse({ data: [] })
  })
  vi.spyOn(globalThis, 'fetch').mockImplementation(fetchMock as never)
}

async function loadModule(): Promise<Mod> {
  vi.resetModules()
  return vi.importActual<Mod>('../EurekaAgentService')
}

function stopInput(frameId: string) {
  return {
    sessionId: 'root',
    kernelSessionId: null,
    preBusyKernelIds: new Set(['kern_root']),
    requestedAt: '2026-12-08T00:00:00.000Z',
    frameId,
    idempotencyKey: `prov-${frameId}`
  }
}

describe('主进程终止幂等（叶 P）——root interrupt + 事后幂等', () => {
  beforeEach(async () => {
    process.env.EUREKA_STOP_BUSY_COALESCE_MS = '0'
    interruptCalls = []
    installFetchMock()
    mod = await loadModule()
    mod.__resetGlobalStopIdempotencyForTest()
    mod.__resetF39RunIncarnationsForTest()
    mod.sessionRelay.register('kern_root', 'root', 'eureka')
    hoisted.getKernelSessionMapping.mockReset().mockImplementation(async (rowId: string) => {
      if (rowId === 'root') return { agentId: 'eureka', agentSessionId: 'kern_root' }
      return undefined
    })
    hoisted.getSession.mockReset().mockResolvedValue(undefined)
  })

  afterEach(() => {
    if (ORIGINAL_STOP_BUSY_COALESCE === undefined) delete process.env.EUREKA_STOP_BUSY_COALESCE_MS
    else process.env.EUREKA_STOP_BUSY_COALESCE_MS = ORIGINAL_STOP_BUSY_COALESCE
    vi.restoreAllMocks()
  })

  it('root busy 时 finalize 必须中断根（interrupt 被调用 ≥1）', async () => {
    await mod.finalizeHumanGlobalStop(stopInput('trm_irq'))
    // 硬判据：root interrupt 观测动作发生（修前 = 0 ⇒ RED）。
    expect(interruptCalls.length, 'root busy ⇒ interruptKernelSession(root) 被调用').toBeGreaterThanOrEqual(1)
  })

  it('IPC abort 路径（kernelSessionId=null）root busy ⇒ interrupt 恰 1 次', async () => {
    await mod.finalizeHumanGlobalStop(stopInput('trm_ipc'))
    // 单次停止：/interrupt HTTP 次数为观测值，此处单点路径应恰 1。
    expect(interruptCalls.length, '单次 IPC abort root busy ⇒ interrupt 恰 1 次').toBe(1)
  })

  it('同一 run 并发连点 ⇒ root record 恰 1（在途去重，返回同一记录）', async () => {
    const [first, second] = await Promise.all([
      mod.finalizeHumanGlobalStop(stopInput('trm_a')),
      mod.finalizeHumanGlobalStop(stopInput('trm_b'))
    ])

    const recA = mod.getRootTerminalRecord('trm_a')
    const recB = mod.getRootTerminalRecord('trm_b')
    const produced = [recA, recB].filter(Boolean)

    // 硬判据：同 run 并发连点 ⇒ root record 恰 1。
    expect(produced.length, '并发连点 ⇒ root record 恰 1').toBe(1)
    expect(second, '在途去重返回同一 record').toBe(first)
    expect(first, '首次产出 record').toBeTruthy()
    expect(first?.idempotencyKey).toContain('global-stop:root:')
    expect(mod.getRootTerminalRecordByStopKey(first!.idempotencyKey), '键 → 同一 record').toBe(first)
  })

  it('D1/E1b：run1 stop → 无 idle 观测 → run2 stop ⇒ 独立 record2（不折叠）', async () => {
    const rec1 = await mod.finalizeHumanGlobalStop(stopInput('run1'))
    expect(rec1, 'run1 产出 record').toBeTruthy()

    // 无 idle 观测：run1 incarnation 被 finalize 结束后，run2 直接停止（2s 轮询未落空闲窗）。
    const rec2 = await mod.finalizeHumanGlobalStop(stopInput('run2'))
    expect(rec2, 'run2 stop 必须返回 record').toBeTruthy()

    // 硬判据：新 run（新 runId）⇒ 独立 record（I9 新 incarnation）。
    expect(rec2!.frameId, 'run2 frameId ≠ run1').not.toBe(rec1!.frameId)
    expect(rec2!.idempotencyKey, 'run2 stopKey ≠ run1').not.toBe(rec1!.idempotencyKey)
    expect(mod.getRootTerminalRecordByStopKey(rec1!.idempotencyKey), 'run1 key → run1 record').toBe(rec1)
    expect(mod.getRootTerminalRecordByStopKey(rec2!.idempotencyKey), 'run2 key → run2 record').toBe(rec2)
  })

  it('稳定键 helper：runId → runStartSeq → epoch 回退顺序', async () => {
    const keyFn = mod.buildGlobalStopIdempotencyKey
    expect(keyFn({ sessionId: 's1', runId: 'run:s1:100:1' })).toBe('global-stop:s1:run:s1:100:1')
    expect(keyFn({ sessionId: 's1', runId: null, runStartSeq: 42 })).toBe('global-stop:s1:seq:42')
    expect(keyFn({ sessionId: 's1', runId: null, runStartSeq: null, stopEpoch: 3 })).toBe(
      'global-stop:s1:epoch:3'
    )
    expect(keyFn({ sessionId: 's1' })).toBe('global-stop:s1:epoch:0')
  })
})
