// F20 B6-2c / C1-3 停链压缩（task 类第一停短路）—— 红先证 I8 两跑制
//
// 变更文档：.trae/documents/20261007_模块0_F20B6C1停链压缩.md
// 依据：6.2.0 副作用重叠分析（test_reports/f20_live/b6/b6_2_0_sideeffect_overlap.md）
//   §二 D1（两停对核 = 同一 abort）/ §四 D8（task 类首停治理价值为零）/ §六 6.2 改动
//   sketch / §6.3 护栏（fail-safe：仅「真无记录」可短路；判定不确定 ⇒ 回退原两停）+
//   协同 MD §4.1 C1-3 行 / §5.3（C1-3 红先证）/ §6.3（开关回退）。
//
// 选型（本批核心，回应 6.2.0 未闭合项④——避开脆弱 message 匹配）：
//   短路预检 = 三腿结构化判据（全程零 data.message 读取）：
//     ① 本地注册来源（agents.db configuration.kind：task-child/delegation-child ⇒ 非治理
//        派发来源，与「无上交记录」同构；governance-child ⇒ 显式否决）；
//     ② 桥记录 presence（GET /api/governance/child/:sid/status 的 data.ok 结构化标志：
//        ok===true ⇒ 有记录否决；ok===false ⇒ OV-1「有证据的否定结论」）；
//     ③ 核真相对账（settleTaskChildFromKernelTruth：非 null 且 ok:true = 对账可达）。
//   任一腿不确定 ⇒ 回退原两停（fail-safe 取向为「不短路」）。
//
// 红线断言（RED 先证；修前红见 c1_3_redfirst.md §二）：
//   - T-1/T-2/T-7/T-8：短路成立时治理首停必须缺席（修前 governanceInterrupts 实发 = 红）；
//   - T-3/T-4/T-5/T-6：护栏三态 + 开关回退必须保持治理首停在场（不得过短路）。
//
// 器械自检（I7）：本文件断言全部锚定可复算观测面（fetch 路由器调用计数 / 协调器状态
//   快照 / 最终返回），每条判据附「观测动作发生性」计数断言（>0）；无「恒真」判据。
// 窗口纪律：本文件不引入新时间窗常量；重试用例以 env 缩短退避（20ms）——生产默认 250ms
//   （标定算式见变更档 §五）。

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

/** 每用例独立模块实例（resetModules）：全局单例/常量 env 读取按用例隔离。 */
async function loadModule(env: Record<string, string> = {}): Promise<Mod> {
  for (const [key, value] of Object.entries(env)) {
    process.env[key] = value
  }
  vi.resetModules()
  const mod = await import('../EurekaAgentService')
  const { resetBeforeFirstPromptHandlers } = await import('../../../idepanel/sessionBaseline')
  resetBeforeFirstPromptHandlers()
  return mod
}

/** loadModule env 键快照（afterEach 还原，防跨用例泄漏）。 */
const envSnapshot = new Map<string, string | undefined>()
async function loadModuleWithEnv(env: Record<string, string>): Promise<Mod> {
  for (const [key, value] of Object.entries(env)) {
    if (!envSnapshot.has(key)) envSnapshot.set(key, process.env[key])
    process.env[key] = value
  }
  return loadModule({})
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

interface RouterState {
  governanceInterrupts: string[]
  sessionInterrupts: string[]
  governanceStatusFetches: number
  busyFetches: number
}

/**
 * fetch 路由器（器械替身）：治理中断 / 会话流中断 / 治理状态反查 / 核 busy 表四观测面计数
 * + 可注入应答。未匹配 URL 一律抛错（防静默假绿）。
 * busy 应答按调用序号注入（同测试内模拟「abort 前 busy → abort 后 idle」）。
 */
function installFetchRouter(routes: {
  governanceInterrupt?: (url: string) => Response
  sessionInterrupt?: (url: string, call: number) => Response
  // C1-3d（2026-10-07）：加宽 = 允许延迟应答（Promise<Response>）+ 调用序号注入
  //（串行/并行判据的计时观测面）；既有同步处理器形状不变。
  governanceStatus?: (url: string, call: number) => Response | Promise<Response>
  busy?: (call: number, url: string) => Response | Promise<Response>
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
      return routes.governanceInterrupt
        ? routes.governanceInterrupt(url)
        : jsonResponse({ data: { ok: true, status: 'stopping' } })
    }
    if (/\/api\/session\/[^/]+\/interrupt$/.test(url) && init?.method === 'POST') {
      state.sessionInterrupts.push(url)
      const call = state.sessionInterrupts.length
      return routes.sessionInterrupt ? routes.sessionInterrupt(url, call) : jsonResponse({ data: { ok: true } })
    }
    if (/\/api\/governance\/child\/[^/]+\/status$/.test(url)) {
      const call = state.governanceStatusFetches + 1
      state.governanceStatusFetches = call
      return routes.governanceStatus
        ? routes.governanceStatus(url, call)
        : jsonResponse({ data: { ok: false, message: '未找到子会话对应的上交记录' } })
    }
    // R15 W1-E3：停止确认 fresh 读拼 `?fresh=1`（add-only），器械匹配同时覆盖两种形态。
    if (/\/api\/session\/status(?:\?|$)/.test(url)) {
      state.busyFetches += 1
      return routes.busy ? routes.busy(state.busyFetches, url) : jsonResponse({ data: [] })
    }
    throw new Error(`unexpected fetch in test: ${url}`)
  })
  return state
}

/** task 来源 + 桥无记录 + 对账可达——短路成立的标准器械基线。 */
function installTaskClassBaseline(routerRoutes: Parameters<typeof installFetchRouter>[0] = {}) {
  hoisted.getKernelSessionMapping.mockImplementation(async (id: string) =>
    id === 'cherry-c13-task' ? { agentId: 'eureka', agentSessionId: 'ses_c13_task' } : null
  )
  hoisted.getSession.mockResolvedValue({ configuration: { kind: 'task-child' } })
  return installFetchRouter({
    governanceInterrupt: () => jsonResponse({ data: { ok: false, message: '未找到子会话对应的上交记录' } }),
    governanceStatus: () => jsonResponse({ data: { ok: false, message: '未找到子会话对应的上交记录' } }),
    busy: (call) => jsonResponse({ data: call === 1 ? ['ses_c13_task'] : [] }),
    ...routerRoutes
  })
}

describe('C1-3 短路核心（task 类第一停跳过 → 直走会话流端点）', () => {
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

  it('T-1 task 类（task-child 标记 + 桥 ok:false + 对账可达）⇒ 治理首停缺席 + 会话流确认 failed/human_aborted', async () => {
    const mod = await loadModule()
    const router = installTaskClassBaseline()
    await mod.childSessionCoordinator.start('ses_c13_task')

    const final = await mod.stopGovernanceChild('cherry-c13-task', 'main-c13')

    // 红主断言（修前红）：修前治理首停实发（governanceInterrupts=1，Run B 两停结构）——
    // C1-3 语义翻转 = task 类第一停短路，治理端点不得被触碰。
    expect(router.governanceInterrupts).toEqual([])
    // 短路路径 = 会话流端点直停（第二停同构）+ 核 busy 确认。
    expect(router.sessionInterrupts.length).toBe(1)
    expect(router.sessionInterrupts[0]).toContain('ses_c13_task')
    expect(final).toMatchObject({ state: 'failed', reason: 'human_aborted' })
    // 器械自检（观测动作发生性）：预检桥查询发生 1 次；核 busy 表 ≥2（对账 1 + 确认轮询 ≥1）。
    expect(router.governanceStatusFetches).toBe(1)
    expect(router.busyFetches).toBeGreaterThanOrEqual(2)
  })

  it('T-2 delegation-child 标记（D1 镜像登记形态）同样短路', async () => {
    const mod = await loadModule()
    hoisted.getKernelSessionMapping.mockImplementation(async (id: string) =>
      id === 'cherry-c13-task' ? { agentId: 'eureka', agentSessionId: 'ses_c13_task' } : null
    )
    hoisted.getSession.mockResolvedValue({ configuration: { kind: 'delegation-child', mirror: true } })
    const router = installFetchRouter({
      governanceInterrupt: () => jsonResponse({ data: { ok: false } }),
      governanceStatus: () => jsonResponse({ data: { ok: false } }),
      busy: (call) => jsonResponse({ data: call === 1 ? ['ses_c13_task'] : [] })
    })
    await mod.childSessionCoordinator.start('ses_c13_task')

    const final = await mod.stopGovernanceChild('cherry-c13-task', 'main-c13')

    expect(router.governanceInterrupts).toEqual([])
    expect(router.sessionInterrupts.length).toBe(1)
    expect(final).toMatchObject({ state: 'failed', reason: 'human_aborted' })
  })
})

describe('C1-3 护栏（fail-safe 回退：守卫态一律保持原两停）', () => {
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

  it('T-3 治理来源（governance-child）⇒ 显式否决：治理首停在场且零预检桥查询', async () => {
    const mod = await loadModule()
    hoisted.getKernelSessionMapping.mockImplementation(async (id: string) =>
      id === 'cherry-c13-gov' ? { agentId: 'eureka', agentSessionId: 'ses_c13_gov' } : null
    )
    hoisted.getSession.mockResolvedValue({ configuration: { kind: 'governance-child', governanceType: 'GN-004' } })
    const router = installFetchRouter({
      // 治理子会话：桥事务已结算终态（首停 accepted → busy 轮询凭终态词表收口）
      governanceStatus: () => jsonResponse({ data: { ok: true, status: 'execution_failed', execution: {} } })
    })
    await mod.childSessionCoordinator.start('ses_c13_gov')

    const final = await mod.stopGovernanceChild('cherry-c13-gov', 'main-c13')

    expect(router.governanceInterrupts.length).toBe(1)
    expect(router.governanceInterrupts[0]).toContain('ses_c13_gov')
    expect(final).toMatchObject({ state: 'failed', reason: 'human_aborted' })
    // 器械自检：治理来源否决发生在桥查询之前（仅首停 busy 轮询的一次 status 查询）。
    expect(router.governanceStatusFetches).toBe(1)
    expect(router.sessionInterrupts).toEqual([])
  })

  it('T-4 桥反查不可达（预检腿②失败）⇒ 回退原两停（治理首停实发）', async () => {
    const mod = await loadModule()
    hoisted.getKernelSessionMapping.mockImplementation(async (id: string) =>
      id === 'cherry-c13-task' ? { agentId: 'eureka', agentSessionId: 'ses_c13_task' } : null
    )
    hoisted.getSession.mockResolvedValue({ configuration: { kind: 'task-child' } })
    const router = installFetchRouter({
      governanceInterrupt: () => jsonResponse({ data: { ok: false } }),
      governanceStatus: () => {
        throw new Error('connect ECONNREFUSED 127.0.0.1:8770')
      },
      busy: () => jsonResponse({ data: [] })
    })
    await mod.childSessionCoordinator.start('ses_c13_task')

    const final = await mod.stopGovernanceChild('cherry-c13-task', 'main-c13')

    // fail-safe：判定不确定 ⇒ 回退原两停——治理首停 + 二停会话流都在场。
    expect(router.governanceInterrupts.length).toBe(1)
    expect(router.sessionInterrupts.length).toBe(1)
    expect(final).toMatchObject({ state: 'failed', reason: 'human_aborted' })
  })

  it('T-5 桥应答无 ok 标志（legacy 形状，非结构化结论）⇒ 回退原两停', async () => {
    const mod = await loadModule()
    hoisted.getKernelSessionMapping.mockImplementation(async (id: string) =>
      id === 'cherry-c13-task' ? { agentId: 'eureka', agentSessionId: 'ses_c13_task' } : null
    )
    hoisted.getSession.mockResolvedValue({ configuration: { kind: 'task-child' } })
    const router = installFetchRouter({
      // bare 'failed' 词表 = F-I 注释所述旧 mock 形状：不得被当作结构化 no-record 证据。
      governanceStatus: () => jsonResponse({ data: { status: 'failed', execution: {} } })
    })
    await mod.childSessionCoordinator.start('ses_c13_task')

    const final = await mod.stopGovernanceChild('cherry-c13-task', 'main-c13')

    expect(router.governanceInterrupts.length).toBe(1)
    expect(final).toMatchObject({ state: 'failed', reason: 'human_aborted' })
  })

  it('T-6 开关关闭（EUREKA_STOP_TASK_SHORTCIRCUIT=off）⇒ 恢复原两停（task 类不再短路）', async () => {
    const mod = await loadModuleWithEnv({ EUREKA_STOP_TASK_SHORTCIRCUIT: 'off' })
    hoisted.getKernelSessionMapping.mockImplementation(async (id: string) =>
      id === 'cherry-c13-task' ? { agentId: 'eureka', agentSessionId: 'ses_c13_task' } : null
    )
    hoisted.getSession.mockResolvedValue({ configuration: { kind: 'task-child' } })
    const router = installFetchRouter({
      governanceInterrupt: () => jsonResponse({ data: { ok: false } }),
      busy: () => jsonResponse({ data: [] })
    })
    await mod.childSessionCoordinator.start('ses_c13_task')

    const final = await mod.stopGovernanceChild('cherry-c13-task', 'main-c13')

    expect(router.governanceInterrupts.length).toBe(1)
    expect(router.sessionInterrupts.length).toBe(1)
    expect(final).toMatchObject({ state: 'failed', reason: 'human_aborted' })
  })
})

describe('C1-3 短路路径单发重试（250ms 标定，测试以 env 缩短）', () => {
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

  it('T-7 首次中断失败、重试成功 ⇒ accepted（恰 2 次会话流中断，收敛 failed）', async () => {
    const mod = await loadModuleWithEnv({ EUREKA_STOP_INTERRUPT_RETRY_BACKOFF_MS: '20' })
    const router = installTaskClassBaseline({
      sessionInterrupt: (_url, call) =>
        call === 1 ? new Response('boom', { status: 500 }) : jsonResponse({ data: { ok: true } })
    })
    await mod.childSessionCoordinator.start('ses_c13_task')

    const final = await mod.stopGovernanceChild('cherry-c13-task', 'main-c13')

    // 红主断言（修前红）：修前无短路亦无重试——恰 2 发是短路路径的韧性口径。
    expect(router.sessionInterrupts.length).toBe(2)
    expect(final).toMatchObject({ state: 'failed', reason: 'human_aborted' })
    expect(router.governanceInterrupts).toEqual([])
  })

  it('T-8 重试耗尽（两发皆败）⇒ unknown（失败关闭：不得把不可达当已停）', async () => {
    const mod = await loadModuleWithEnv({ EUREKA_STOP_INTERRUPT_RETRY_BACKOFF_MS: '20' })
    const router = installTaskClassBaseline({
      sessionInterrupt: () => new Response('boom', { status: 500 })
    })
    await mod.childSessionCoordinator.start('ses_c13_task')

    const final = await mod.stopGovernanceChild('cherry-c13-task', 'main-c13')

    expect(router.sessionInterrupts.length).toBe(2)
    expect(final.state).toBe('unknown')
    // 器械自检：对账腿确实发生（busy 观测 >0——结论不是「未观测即判定」）。
    expect(router.busyFetches).toBeGreaterThanOrEqual(1)
  })
})

// ---- F20 B6-3d-B / C1-3 性能迭代（2026-10-07）---------------------------------------
// 变更档：.trae/documents/20261007_模块0_F20B63d主进程修复.md
// 依据：b6_3_rerun_summary.md §六-1（预检三腿串行 1~4s/子 + 确认尾 1.2~2.9s ⇒ 结构性
// 超 1.8s）+ b6_3_block_degradation_analysis.md §七 F-5。
// 红先证（两跑制）：P-1/P-2/P-3/P-4/P-5 对【未改代码】运行必须红（串行实现 / 无超时
// 上界 / 恒默认轮询节奏 = 红锚），实施后全绿；护栏断言（判定语义不变 / T-13 失败关闭
// 口径不放宽 / 保序落账）红绿同态。

/** C1-3d 计时观测 helper：延迟应答（模拟桥/核 HTTP 腿延迟）。 */
const delayResponse = (ms: number, body: unknown): Promise<Response> =>
  new Promise((resolve) => setTimeout(() => resolve(jsonResponse(body)), ms))

describe('C1-3d 预检腿并行化 + 超时弃权（红先证：串行实现红 / 并行绿）', () => {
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

  it('P-1 腿②（桥 status）与腿③（核 busy 对账）并发首访——时刻差 < 100ms（串行实现 ≈ 腿②延迟 150ms）', async () => {
    const mod = await loadModule()
    hoisted.getKernelSessionMapping.mockImplementation(async (id: string) =>
      id === 'cherry-c13-task' ? { agentId: 'eureka', agentSessionId: 'ses_c13_task' } : null
    )
    hoisted.getSession.mockResolvedValue({ configuration: { kind: 'task-child' } })
    let statusFirstAt: number | null = null
    let busyFirstAt: number | null = null
    installFetchRouter({
      governanceStatus: (_url, call) => {
        if (call === 1 && statusFirstAt === null) statusFirstAt = Date.now()
        return delayResponse(150, { data: { ok: false } })
      },
      busy: (call, url) => {
        // R-7 观测点修正（2026-11-26）：`stopGovernanceChild` 入口先发一次 F4 fresh seed
        // （`?fresh=1`，EAS:6525）——该调用消费 busy call#1，并非「腿③首访」。仅观测
        // **非 fresh** 的 busy 调用（腿③ `settleTaskChildFromKernelTruth` 走非 fresh），
        // 使时刻差判据对齐真实的腿②③并发而非入口 seed 串行前置。
        if (!url.includes('fresh=1') && busyFirstAt === null) busyFirstAt = Date.now()
        return delayResponse(call === 1 ? 150 : 0, { data: call === 1 ? ['ses_c13_task'] : [] })
      }
    })
    await mod.childSessionCoordinator.start('ses_c13_task')

    const final = await mod.stopGovernanceChild('cherry-c13-task', 'main-c13')

    // 护栏（红绿同态）：并行化不改变短路判定语义
    expect(final).toMatchObject({ state: 'failed', reason: 'human_aborted' })
    // 器械自检（观测发生性）：两腿首访均在场
    expect(statusFirstAt).not.toBeNull()
    expect(busyFirstAt).not.toBeNull()
    if (statusFirstAt === null || busyFirstAt === null) throw new Error('unreachable: legs not observed')
    const delta = Math.abs(busyFirstAt - statusFirstAt)
    console.log(`[c1-3d] P-1 预检腿②③首访时刻差 = ${delta}ms（串行预期 ≈150ms / 并行预期 ≈0ms）`)
    expect(delta).toBeLessThan(100)
  }, 10_000)

  it('P-2 腿②超时（上界 60ms < 腿②延迟 300ms）⇒ 该腿弃权回退原两停（治理首停在场）且预检有界', async () => {
    const mod = await loadModuleWithEnv({ EUREKA_STOP_PRECHECK_LEG_TIMEOUT_MS: '60' })
    hoisted.getKernelSessionMapping.mockImplementation(async (id: string) =>
      id === 'cherry-c13-task' ? { agentId: 'eureka', agentSessionId: 'ses_c13_task' } : null
    )
    hoisted.getSession.mockResolvedValue({ configuration: { kind: 'task-child' } })
    const router = installFetchRouter({
      // call1 = 预检腿②（延迟 300ms——超上界）；call2+ = 回退面首停 busy 探针（终态即收口）
      governanceStatus: (_url, call) =>
        call === 1
          ? delayResponse(300, { data: { ok: false } })
          : jsonResponse({ data: { ok: true, status: 'execution_failed', execution: {} } }),
      busy: (call) => jsonResponse({ data: call === 1 ? ['ses_c13_task'] : [] })
    })
    await mod.childSessionCoordinator.start('ses_c13_task')

    const t0 = Date.now()
    const final = await mod.stopGovernanceChild('cherry-c13-task', 'main-c13')
    const elapsed = Date.now() - t0

    // 弃权 ⇒ 回退原两停：治理首停在场、零短路直停（fail-safe 语义不变）
    expect(router.governanceInterrupts.length).toBe(1)
    expect(router.sessionInterrupts).toEqual([])
    expect(final).toMatchObject({ state: 'failed', reason: 'human_aborted' })
    console.log(`[c1-3d] P-2 腿②超时弃权回退 elapsed = ${elapsed}ms（无上界实现 ≥300ms）`)
    expect(elapsed).toBeLessThan(300)
  }, 10_000)

  it('P-5 腿①（kind 本地读）超时（上界 60ms < 读取延迟 300ms）⇒ 弃权回退原两停且有界', async () => {
    const mod = await loadModuleWithEnv({ EUREKA_STOP_PRECHECK_KIND_TIMEOUT_MS: '60' })
    hoisted.getKernelSessionMapping.mockImplementation(async (id: string) =>
      id === 'cherry-c13-task' ? { agentId: 'eureka', agentSessionId: 'ses_c13_task' } : null
    )
    hoisted.getSession.mockImplementation(async () => {
      await new Promise((resolve) => setTimeout(resolve, 300))
      return { configuration: { kind: 'task-child' } }
    })
    const router = installFetchRouter({
      governanceStatus: () => jsonResponse({ data: { ok: true, status: 'execution_failed', execution: {} } }),
      busy: (call) => jsonResponse({ data: call === 1 ? ['ses_c13_task'] : [] })
    })
    await mod.childSessionCoordinator.start('ses_c13_task')

    const t0 = Date.now()
    const final = await mod.stopGovernanceChild('cherry-c13-task', 'main-c13')
    const elapsed = Date.now() - t0

    expect(router.governanceInterrupts.length).toBe(1)
    expect(final).toMatchObject({ state: 'failed', reason: 'human_aborted' })
    console.log(`[c1-3d] P-5 腿①超时弃权 elapsed = ${elapsed}ms（无上界实现 ≥300ms）`)
    expect(elapsed).toBeLessThan(300)
  }, 10_000)
})

describe('C1-3d 级联映射查找并行（保序）+ 确认轮询节奏压缩', () => {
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

  it('P-3 后代映射查找并发首访（spread < 60ms；串行实现 ≈160ms）+ tree 保序落账', async () => {
    const mod = await loadModule()
    mod.sessionRelay.register('ses_p3_main', 'p3-main', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_p3_c1', 'p3-c1', 'eureka', 'p3-main')
    mod.sessionRelay.registerChildRelay('ses_p3_c2', 'p3-c2', 'eureka', 'p3-main')
    mod.sessionRelay.registerChildRelay('ses_p3_c3', 'p3-c3', 'eureka', 'p3-main')
    const firstSeenAt: Record<string, number> = {}
    hoisted.getKernelSessionMapping.mockImplementation(async (id: string) => {
      if (id === 'p3-main') return null
      if (!(id in firstSeenAt)) firstSeenAt[id] = Date.now()
      await new Promise((resolve) => setTimeout(resolve, 80))
      return { agentId: 'eureka', agentSessionId: `ses_p3_${id}` }
    })
    // busy 真相 = 全 idle ⇒ 停止面空（本用例隔离「前置映射查找」段，不进停止链）
    installFetchRouter({ busy: () => jsonResponse({ data: [] }) })

    const t0 = Date.now()
    const report = await mod.stopSessionCascade('p3-main')
    const elapsed = Date.now() - t0

    const starts = ['p3-c1', 'p3-c2', 'p3-c3'].map((id) => firstSeenAt[id])
    // 器械自检：三个后代的映射查找均发生
    expect(starts.every((t) => typeof t === 'number')).toBe(true)
    const spread = Math.max(...(starts as number[])) - Math.min(...(starts as number[]))
    console.log(`[c1-3d] P-3 级联后代映射查找首访 spread = ${spread}ms, elapsed = ${elapsed}ms（串行预期 ≈160/240ms）`)
    expect(spread).toBeLessThan(60)
    expect(elapsed).toBeLessThan(150)
    // 保序落账：tree 与森林层序派生一致（并行化不乱序）
    const expectedOrder = mod.sessionRelay
      .layeredDelegation('p3-main')
      .byDepth.slice(1)
      .flat()
      .map((n) => `ses_p3_${n.id}`)
    expect(report.tree).toEqual(expectedOrder)
  }, 10_000)

  it('P-4 短路路径确认轮询节奏（env 上界 5 拍 × 20ms；默认实现恒 10 × 200）⇒ busy 拍数 6 且轮询至上限落 unknown（B8：coalescing=off 隔离节奏轴）', async () => {
    const mod = await loadModuleWithEnv({
      EUREKA_STOP_CONFIRM_INTERVAL_MS: '20',
      EUREKA_STOP_CONFIRM_ATTEMPTS: '5',
      // F20 B8（2026-10-08）：本用例测「确认轮询节奏」单轴——关闭 busy 快照合并，使每拍
      // 各发一次桥 GET 的计数不被 C1 合并掩盖（合并语义由 EurekaAgentService.b8Coalesce.test.ts
      // 专测）。断言不变：1（对账腿）+ 5（confirm 上界）= 6。
      EUREKA_STOP_BUSY_COALESCE_MS: 'off',
      // F20 W2 / O11(i)（2026-10-09）：本用例以 busy **拍数**（桥 GET 计数）表征确认轮询节奏；
      // 关闭证据通道 push（busy mirror 会使每拍 in-process、桥 GET 计数归零——push 语义由
      // EurekaAgentService.w2BusyPush.test.ts 专测）。断言不变：1（对账腿）+ 5（confirm 上界）= 6。
      EUREKA_STOP_BUSY_PUSH: 'off'
    })
    const router = installTaskClassBaseline({
      busy: () => jsonResponse({ data: ['ses_c13_task'] }) // 恒 busy ⇒ confirm 轮询至上限
    })
    await mod.childSessionCoordinator.start('ses_c13_task')

    const t0 = Date.now()
    const final = await mod.stopGovernanceChild('cherry-c13-task', 'main-c13')
    const elapsed = Date.now() - t0

    console.log(`[c1-3d] P-4 确认轮询至上限 elapsed = ${elapsed}ms, busyFetches = ${router.busyFetches}`)
    expect(final.state).toBe('unknown') // T-13 失败关闭口径不放宽（护栏，红绿同态）
    expect(router.busyFetches).toBe(6) // 1（对账腿）+ 5（confirm 上界）——默认实现 = 11
    expect(elapsed).toBeLessThan(500) // 5×20=100ms 预算；默认 10×200=2000ms
  }, 10_000)
})
