// F20 B6-6 缺陷修复批（F1 治理两停传输级失败单发重试 + F5 cause/计数落盘）—— 红先证两跑制
//
// 变更文档：.trae/documents/20261008_模块0_F20B6治理停重试与cause落盘.md
// 依据：test_reports/f20_live/b6/b6_3c_defect_and_latency_analysis.md
//   §A.1/§A.4（R2：治理两停四发毫秒级连接级全灭〔fetch failed〕；首停/回退发送均无重试、
//   无核内传播兜底、无事后重入 ⇒ 治理子未被中止续跑 4m07s）
//   §四-1-①（cause 未落盘 ⇒ 拒绝机制不可判定）/ §四-2（验证设计：首败次成 ⇒ 终态
//   failed；全败有界 unknown + 尝试次数；两停调用序 spy）
//
// 覆盖（B6-6-1 ~ B6-6-6，8 案）：
//   B6-6-1 首停首发传输级失败 → 恰一次退避重试救回（RED 改前红：无重试落 unknown）
//   B6-6-2 首停 + 回退双败 → 各恰 2 发、终态 unknown、静置后无第三发（严格单次）
//   B6-6-3 首停双败 → 回退首发传输级失败 → 回退重试救回（两停路径均覆盖）
//   B6-6-4a 非传输级失败（HTTP 5xx，桥已应答）不触发重试（护栏，红绿同态）
//   B6-6-4b 本地 Abort/Timeout（DOMException）不触发重试（护栏，红绿同态）
//   B6-6-5a F5：首停 catch 落 .cause 链 + 计数（RED 改前红：cause/计数缺失）
//   B6-6-5b F5：回退 catch 落 .cause 链 + 计数；重试救回 info 落盘
//   B6-6-6 首停一次成功 ⇒ 零重试、零回退（调用序护栏，红绿同态）
//
// 器械自检（I7）：断言全部锚定 fetch 路由器计数 / 协调器终态 / logger spy；
//   判别性判据附 RED 改前红锚（两跑制）；路由器未匹配 URL 抛错防静默假绿。
// 窗口纪律：env 缩短退避（120ms / 20ms 案），生产默认 250ms（常量注释标定）。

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

/** loadModule env 键快照（afterEach 还原，防跨用例泄漏）。 */
const envSnapshot = new Map<string, string | undefined>()

/** 每用例独立模块实例（resetModules）：全局单例/常量 env 读取按用例隔离。 */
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

/** undici 网络层失败形态替身（生产实测 error.message='fetch failed'；cause.code=连接级码）。 */
function fetchFailed(code = 'ECONNREFUSED'): TypeError {
  const cause = Object.assign(new Error(`connect ${code} 127.0.0.1:8770`), { code })
  return Object.assign(new TypeError('fetch failed'), { cause })
}

interface RouterState {
  governanceInterrupts: string[]
  sessionInterrupts: string[]
  governanceStatusFetches: number
  busyFetches: number
}

/**
 * fetch 路由器（器械替身）：治理中断 / 会话流中断 / 治理状态反查 / 核 busy 表四观测面计数
 * + 可注入应答（处理器可 throw = 网络级失败注入）。未匹配 URL 一律抛错（防静默假绿）。
 */
function installFetchRouter(routes: {
  governanceInterrupt?: (url: string, call: number) => Response | Promise<Response>
  sessionInterrupt?: (url: string, call: number) => Response | Promise<Response>
  governanceStatus?: (url: string, call: number) => Response | Promise<Response>
  busy?: (call: number) => Response | Promise<Response>
}): RouterState {
  const state: RouterState = {
    governanceInterrupts: [],
    sessionInterrupts: [],
    governanceStatusFetches: 0,
    busyFetches: 0
  }
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    const url = String(input)
    if (/\/api\/governance\/child\/[^/]+\/interrupt$/.test(url) && init?.method === 'POST') {
      state.governanceInterrupts.push(url)
      const call = state.governanceInterrupts.length
      return routes.governanceInterrupt
        ? routes.governanceInterrupt(url, call)
        : jsonResponse({ data: { ok: true, status: 'stopping' } })
    }
    if (/\/api\/session\/[^/]+\/interrupt$/.test(url) && init?.method === 'POST') {
      state.sessionInterrupts.push(url)
      const call = state.sessionInterrupts.length
      return routes.sessionInterrupt ? routes.sessionInterrupt(url, call) : jsonResponse({ data: { ok: true } })
    }
    if (/\/api\/governance\/child\/[^/]+\/status$/.test(url)) {
      state.governanceStatusFetches += 1
      return routes.governanceStatus
        ? routes.governanceStatus(url, state.governanceStatusFetches)
        : jsonResponse({ data: { ok: false, message: '未找到子会话对应的上交记录' } })
    }
    // R15 W1-E3：停止确认 fresh 读拼 `?fresh=1`（add-only），器械匹配同时覆盖两种形态。
    if (/\/api\/session\/status(?:\?|$)/.test(url)) {
      state.busyFetches += 1
      return routes.busy ? routes.busy(state.busyFetches) : jsonResponse({ data: [] })
    }
    throw new Error(`unexpected fetch in test: ${url}`)
  })
  return state
}

/** 治理子会话基线（governance-child ⇒ 不短路 ⇒ 走两停路径；桥事务终态 ⇒ busy 轮询收口）。 */
function installGovernanceBaseline(routes: Parameters<typeof installFetchRouter>[0] = {}) {
  hoisted.getKernelSessionMapping.mockImplementation(async (id: string) =>
    id === 'cherry-b66-gov' ? { agentId: 'eureka', agentSessionId: 'ses_b66_gov' } : null
  )
  hoisted.getSession.mockResolvedValue({ configuration: { kind: 'governance-child', governanceType: 'GN-004' } })
  return installFetchRouter({
    governanceStatus: () => jsonResponse({ data: { ok: true, status: 'execution_failed', execution: {} } }),
    ...routes
  })
}

describe('B6-6 F1：治理两停传输级失败单发重试（RED 改前红 / GREEN 修复后绿）', () => {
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

  it('B6-6-1 首停首发传输级失败（fetch failed/ECONNREFUSED）⇒ 恰一次退避重试救回 failed/human_aborted', async () => {
    const mod = await loadModuleWithEnv({ EUREKA_STOP_INTERRUPT_RETRY_BACKOFF_MS: '120' })
    const router = installGovernanceBaseline({
      governanceInterrupt: (_url, call) => {
        if (call === 1) throw fetchFailed('ECONNREFUSED')
        return jsonResponse({ data: { ok: true, status: 'stopping' } })
      },
      sessionInterrupt: () => {
        throw fetchFailed()
      }
    })
    await mod.childSessionCoordinator.start('ses_b66_gov')

    const t0 = Date.now()
    const final = await mod.stopGovernanceChild('cherry-b66-gov', 'main-b66')
    const elapsed = Date.now() - t0

    // 红主断言（RED 改前红：改前无重试 ⇒ 治理中断恰 1 发、终态 unknown——R2 形态）：
    // 恰 2 发 = 单发重试的韧性口径。
    expect(router.governanceInterrupts.length).toBe(2)
    expect(final).toMatchObject({ state: 'failed', reason: 'human_aborted' })
    // 首停救回 ⇒ 回退面零发（不得顺带打第二停）。
    expect(router.sessionInterrupts).toEqual([])
    // 器械自检：确认轮询确实发生（终态经桥 status 证据收口，非未观测即判）。
    expect(router.governanceStatusFetches).toBeGreaterThanOrEqual(1)
    console.log(`[b6-6] B6-6-1 elapsed=${elapsed}ms govInterrupts=${router.governanceInterrupts.length}`)
    // 退避确实等待（env 120ms；上界 240 = 默认 250ms 未生效即越界）。
    expect(elapsed).toBeGreaterThanOrEqual(100)
    expect(elapsed).toBeLessThan(240)
  }, 10_000)

  it('B6-6-2 首停 + 回退双败 ⇒ 各恰 2 发、终态 unknown；静置后无第三发（严格单次）', async () => {
    const mod = await loadModuleWithEnv({ EUREKA_STOP_INTERRUPT_RETRY_BACKOFF_MS: '20' })
    const router = installGovernanceBaseline({
      governanceInterrupt: () => {
        throw fetchFailed()
      },
      sessionInterrupt: () => {
        throw fetchFailed()
      }
    })
    await mod.childSessionCoordinator.start('ses_b66_gov')

    const final = await mod.stopGovernanceChild('cherry-b66-gov', 'main-b66')

    // 红主断言（RED 改前红：改前各恰 1 发）——严格单次：首停 + 回退各 2 发。
    expect(router.governanceInterrupts.length).toBe(2)
    expect(router.sessionInterrupts.length).toBe(2)
    // 失败关闭口径不放宽（T-13）：全败 ⇒ unknown（不得把不可达当已停）。
    expect(final.state).toBe('unknown')
    // 无重试风暴：静置 150ms（>> 退避 20ms）后不得出现第三发/延迟补发。
    await new Promise((resolve) => setTimeout(resolve, 150))
    expect(router.governanceInterrupts.length).toBe(2)
    expect(router.sessionInterrupts.length).toBe(2)
  }, 10_000)

  it('B6-6-3 首停双败 ⇒ 回退首发传输级失败 ⇒ 回退重试救回（两停路径均覆盖）', async () => {
    const mod = await loadModuleWithEnv({ EUREKA_STOP_INTERRUPT_RETRY_BACKOFF_MS: '20' })
    const router = installGovernanceBaseline({
      governanceInterrupt: () => {
        throw fetchFailed()
      },
      sessionInterrupt: (_url, call) => {
        if (call === 1) throw fetchFailed('ECONNRESET')
        return jsonResponse({ data: { ok: true } })
      },
      busy: () => jsonResponse({ data: [] })
    })
    await mod.childSessionCoordinator.start('ses_b66_gov')

    const final = await mod.stopGovernanceChild('cherry-b66-gov', 'main-b66')

    // 红主断言（RED 改前红：改前回退恰 1 发 ⇒ unknown）——回退救回 ⇒ failed/human_aborted。
    expect(final).toMatchObject({ state: 'failed', reason: 'human_aborted' })
    expect(router.governanceInterrupts.length).toBe(2)
    expect(router.sessionInterrupts.length).toBe(2)
    // 器械自检：回退成功后的核 busy 确认轮询确实发生。
    expect(router.busyFetches).toBeGreaterThanOrEqual(1)
  }, 10_000)

  it('B6-6-4a 非传输级失败（HTTP 5xx，桥已应答）不触发重试（护栏，红绿同态）', async () => {
    const mod = await loadModuleWithEnv({ EUREKA_STOP_INTERRUPT_RETRY_BACKOFF_MS: '20' })
    const router = installGovernanceBaseline({
      governanceInterrupt: () => new Response('boom', { status: 500 }),
      sessionInterrupt: () => new Response('boom', { status: 500 })
    })
    await mod.childSessionCoordinator.start('ses_b66_gov')

    const final = await mod.stopGovernanceChild('cherry-b66-gov', 'main-b66')

    // 护栏：HTTP 状态错误 = 非传输级 ⇒ 零重试（首停 + 回退各恰 1 发）；失败关闭落 unknown。
    expect(router.governanceInterrupts.length).toBe(1)
    expect(router.sessionInterrupts.length).toBe(1)
    expect(final.state).toBe('unknown')
  }, 10_000)

  it('B6-6-4b 本地 Abort/Timeout（DOMException TimeoutError）不触发重试（护栏，红绿同态）', async () => {
    const mod = await loadModuleWithEnv({ EUREKA_STOP_INTERRUPT_RETRY_BACKOFF_MS: '20' })
    const timeoutError = (): DOMException =>
      new DOMException('The operation was aborted due to timeout', 'TimeoutError')
    const router = installGovernanceBaseline({
      governanceInterrupt: () => {
        throw timeoutError()
      },
      sessionInterrupt: () => {
        throw timeoutError()
      }
    })
    await mod.childSessionCoordinator.start('ses_b66_gov')

    const final = await mod.stopGovernanceChild('cherry-b66-gov', 'main-b66')

    // 护栏：本地超时/中止非「连接被拒」形态 ⇒ 零重试（T-14 超时收口语义不变）。
    expect(router.governanceInterrupts.length).toBe(1)
    expect(router.sessionInterrupts.length).toBe(1)
    expect(final.state).toBe('unknown')
  }, 10_000)

  it('B6-6-6 首停一次成功 ⇒ 零重试、零回退（调用序护栏，红绿同态）', async () => {
    const mod = await loadModuleWithEnv({ EUREKA_STOP_INTERRUPT_RETRY_BACKOFF_MS: '20' })
    const router = installGovernanceBaseline()
    await mod.childSessionCoordinator.start('ses_b66_gov')

    const final = await mod.stopGovernanceChild('cherry-b66-gov', 'main-b66')

    expect(final).toMatchObject({ state: 'failed', reason: 'human_aborted' })
    expect(router.governanceInterrupts.length).toBe(1)
    expect(router.sessionInterrupts).toEqual([])
  }, 10_000)
})

describe('B6-6 F5：cause 链 + 计数器落盘（RED 改前红：字段缺失）', () => {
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

  it('B6-6-5a 首停 catch：warn 落 cause（ECONNREFUSED）+ transportFailure + 计数；救回 info 落盘', async () => {
    const mod = await loadModuleWithEnv({ EUREKA_STOP_INTERRUPT_RETRY_BACKOFF_MS: '20' })
    const { loggerService } = await import('@logger')
    const warnSpy = vi.spyOn(loggerService, 'warn')
    const infoSpy = vi.spyOn(loggerService, 'info')
    installGovernanceBaseline({
      governanceInterrupt: (_url, call) => {
        if (call === 1) throw fetchFailed('ECONNREFUSED')
        return jsonResponse({ data: { ok: true, status: 'stopping' } })
      }
    })
    await mod.childSessionCoordinator.start('ses_b66_gov')

    const final = await mod.stopGovernanceChild('cherry-b66-gov', 'main-b66')
    expect(final).toMatchObject({ state: 'failed', reason: 'human_aborted' })

    const failWarn = warnSpy.mock.calls.find((c) => String(c[0]).includes('Failed to interrupt governance child session'))
    expect(failWarn).toBeTruthy()
    const meta = failWarn?.[1] as Record<string, unknown>
    // 红主断言（RED 改前红）：cause 链/分类/计数为 F5 新增字段——改前 payload 仅 {childSessionId, error}。
    expect(meta.error).toBe('fetch failed')
    expect(String(meta.cause)).toContain('ECONNREFUSED')
    expect(meta.transportFailure).toBe(true)
    expect(meta.retryScheduled).toBe(true)
    expect(Number(meta.interrupt_send_fail_n)).toBeGreaterThanOrEqual(1)

    const recovered = infoSpy.mock.calls.find((c) => String(c[0]).includes('F20 B6-6 governance child interrupt retry recovered'))
    expect(recovered).toBeTruthy()
    const recoveredMeta = recovered?.[1] as Record<string, unknown>
    expect(Number(recoveredMeta?.interrupt_retry_n)).toBeGreaterThanOrEqual(1)
    expect(Number(recoveredMeta?.interrupt_retry_recovered_n)).toBeGreaterThanOrEqual(1)
  }, 10_000)

  it('B6-6-5b 回退 catch：warn 落 cause（ECONNRESET）+ 计数；会话流救回 info 落盘', async () => {
    const mod = await loadModuleWithEnv({ EUREKA_STOP_INTERRUPT_RETRY_BACKOFF_MS: '20' })
    const { loggerService } = await import('@logger')
    const warnSpy = vi.spyOn(loggerService, 'warn')
    const infoSpy = vi.spyOn(loggerService, 'info')
    installGovernanceBaseline({
      governanceInterrupt: () => {
        throw fetchFailed()
      },
      sessionInterrupt: (_url, call) => {
        if (call === 1) throw fetchFailed('ECONNRESET')
        return jsonResponse({ data: { ok: true } })
      },
      busy: () => jsonResponse({ data: [] })
    })
    await mod.childSessionCoordinator.start('ses_b66_gov')

    const final = await mod.stopGovernanceChild('cherry-b66-gov', 'main-b66')
    expect(final).toMatchObject({ state: 'failed', reason: 'human_aborted' })

    const sessionWarn = warnSpy.mock.calls.find((c) => String(c[0]).includes('F20-E1 session-stream interrupt failed'))
    expect(sessionWarn).toBeTruthy()
    const meta = sessionWarn?.[1] as Record<string, unknown>
    // 红主断言（RED 改前红）：cause 链与计数为 F5 新增字段。
    expect(meta.error).toBe('fetch failed')
    expect(String(meta.cause)).toContain('ECONNRESET')
    expect(meta.transportFailure).toBe(true)
    expect(Number(meta.interrupt_send_fail_n)).toBeGreaterThanOrEqual(2)

    const recovered = infoSpy.mock.calls.find((c) => String(c[0]).includes('F20 B6-6 session-stream interrupt retry recovered'))
    expect(recovered).toBeTruthy()
    const recoveredMeta = recovered?.[1] as Record<string, unknown>
    expect(Number(recoveredMeta?.interrupt_retry_recovered_n)).toBeGreaterThanOrEqual(1)
  }, 10_000)
})
