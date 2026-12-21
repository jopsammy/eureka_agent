/**
 * 叶 T · 独立对抗验证（主进程）· 绿侧：E1a / E2 / E5②。
 *
 * 唯一方案源：`.trae/documents/20261208_模块0_终止按钮幂等修复方案.md`
 *   第七章 §7.3（稳定幂等键 + 事后幂等）/ §7.4 / 第四章测试矩阵 T6/T8 + §4.2 硬判据。
 *
 * 本文件**独立于叶 P 的 stopDoubleClick.test.ts**：不转述 P 摘要，自行搭建同一被测面
 * （finalizeHumanGlobalStop / resolveRootStopKey / buildTerminationAffect），覆盖 P 未测的
 * 「新 run / 双路径并发 / 二次 stop 不短路」对抗场景。
 *
 * 硬判据（产品对错）：root TerminalRecord 恰 1（同 run）/ 新 run 产独立 record / 根真被中断。
 * 观测值（不作产品红绿）：/interrupt HTTP 次数（核幂等吸收，可能 1 或 2）——此处仅记录。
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

describe('叶 T 对抗（主进程绿侧）：新 run / 双路径并发 / 二次 stop 不短路', () => {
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

  it('E1a 新 run 不折叠（有 idle 观测）：run1 stop → 观测 idle → run2 stop ⇒ 产独立 record2', async () => {
    const rec1 = await mod.finalizeHumanGlobalStop(stopInput('r1'))
    expect(rec1, 'run1 产出 root record').toBeTruthy()
    const irqAfterRun1 = interruptCalls.length
    expect(irqAfterRun1, 'run1 root busy ⇒ 触发中断（观测值）').toBeGreaterThanOrEqual(1)

    // 精确模拟生产 2s 轮询：buildSubtreeActivityForSession 以 bindRunIds:true、空 busy 观测 idle。
    // 该调用触发内部 markRootStopIdle（方案 §7.3 的唯一 idle 观测点）。
    mod.computeSubtreeActivity({
      sessionId: 'root',
      kernelRootSessionId: 'kern_root',
      busyKernelIds: new Set<string>(),
      registeredDescendants: [],
      bindRunIds: true
    })

    const rec2 = await mod.finalizeHumanGlobalStop(stopInput('r2'))
    expect(rec2, 'run2 产出 root record').toBeTruthy()
    // 硬判据：新 run 必须产独立 record（I9 新 incarnation）。
    expect(rec2!.frameId, 'run2 record frameId ≠ run1').not.toBe(rec1!.frameId)
    expect(rec2!.idempotencyKey, 'run2 stopKey ≠ run1').not.toBe(rec1!.idempotencyKey)
    expect(mod.getRootTerminalRecordByStopKey(rec1!.idempotencyKey), 'run1 key → run1 record').toBe(rec1)
    expect(mod.getRootTerminalRecordByStopKey(rec2!.idempotencyKey), 'run2 key → run2 record').toBe(rec2)
  })

  it('E2 双路径并发（路径 A abortK + 路径 B IPC）同时到达 ⇒ root record 恰 1', async () => {
    const pathA = mod.finalizeHumanGlobalStop({
      ...stopInput('dpA'),
      // 路径 A：本地 abort 已解析 abortK（KTarget）。
      abortK: { affectedSessionIds: ['kern_root'] } as never
    })
    const pathB = mod.finalizeHumanGlobalStop(stopInput('dpB'))
    const [a, b] = await Promise.all([pathA, pathB])

    const produced = [a, b].filter(Boolean) as NonNullable<typeof a>[]
    expect(produced.length, '两路径都收敛（都返回 record）').toBe(2)
    const distinctFrames = new Set(produced.map((r) => r.frameId))
    // 硬判据：一次用户动作 = 一条有效终止事务；root record 恰 1。
    expect(distinctFrames.size, 'A+B 并发 ⇒ root record 恰 1').toBe(1)
    // 观测值：interrupt 次数（核幂等吸收；不作红绿）。
    expect(interruptCalls.length, '根真被中断（观测值 ≥1）').toBeGreaterThanOrEqual(1)
  })

  it('E5② 二次 stop 不被短路：root 仍 busy ⇒ 第二次仍发起根中断（非空短路）', async () => {
    const first = await mod.finalizeHumanGlobalStop(stopInput('s1'))
    expect(first, '首停产出 record').toBeTruthy()
    const before = interruptCalls.length
    expect(before, '首停发起中断').toBeGreaterThanOrEqual(1)

    const second = await mod.finalizeHumanGlobalStop(stopInput('s2'))
    // 收敛：返回可用 record（非 null 空短路）。
    expect(second, '二次 stop 有收敛结果（非 null）').toBeTruthy()
    // 关键：第二次仍发起根中断，不得因已在途/已有 record 而短路（int 在 record 去重之前发生）。
    expect(interruptCalls.length, '二次 stop 仍发起根中断（观测值，> 首停计数）').toBeGreaterThan(before)
  })
})
