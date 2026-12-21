/**
 * 叶 T · 独立对抗验证（主进程）· 红侧：E1b「新 run 在 2s 空闲轮询窗内被折叠」。
 *
 * 候选风险（任务书必测）：方案 §7.3 的 epoch 幂等——`resolveRootStopKey` 仅当
 * `hasRecord && idleConfirmed` 才推进 epoch、`currentRunId` 首停后固定。若「run1 停止后
 * 立即 run2（2s 空闲窗口内）启动并停止」且期间**没有任何 idle 观测**（生产 2s 轮询未落在
 * 空闲窗），run2 的 stop 会被折叠返回 run1 的 record（症状②级缺陷）。
 *
 * 硬判据：新 run（新 runId/新 busy）的 stop 必须产独立 record（方案 §2.4 / §7.3「新 run 才有
 * 新键 ⇒ 新 record，符合 I9 新 incarnation」）。
 *
 * ⚠️ 本文件当前为 **RED = 缺陷在场**：断言 `rec2.frameId !== rec1.frameId` 失败即证明折叠。
 *    这不是测试写错，而是被测产品行为与冻结契约不符的证据。修复后本用例应转绿。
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

describe('叶 T 对抗（主进程红侧）：E1b 新 run 在 2s 空闲窗内不折叠', () => {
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

  it('E1b run1 stop → run2（新 busy，无 idle 观测）stop ⇒ run2 必须产独立 record2（≠record1）', async () => {
    const rec1 = await mod.finalizeHumanGlobalStop(stopInput('b1'))
    expect(rec1, 'run1 产出 record').toBeTruthy()

    // 无 idle 观测：直接 run2 停止（模拟 2s 轮询未落在空闲窗）。
    const rec2 = await mod.finalizeHumanGlobalStop(stopInput('b2'))
    expect(rec2, 'run2 stop 必须返回 record').toBeTruthy()

    // 硬判据：新 run 产独立 record（否则 = 折叠 = 缺陷）。
    expect(
      rec2!.frameId,
      `E1b 缺陷：run2 stop 被折叠返回 run1 record（rec1.frameId=${rec1!.frameId}，rec2.frameId=${rec2!.frameId}，key=${rec2!.idempotencyKey}）`
    ).not.toBe(rec1!.frameId)
    expect(rec2!.idempotencyKey, 'run2 stopKey ≠ run1').not.toBe(rec1!.idempotencyKey)
  })
})
