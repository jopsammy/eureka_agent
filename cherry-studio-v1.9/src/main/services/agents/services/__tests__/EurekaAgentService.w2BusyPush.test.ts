// F20 W2 / O11(i) ④b-2 证据通道 push 化（核事件流 → in-process busy mirror）—— 红先证两跑制 + 消融
//
// 变更文档：.trae/documents/20261010_模块0_F20W2O11i证据通道push化.md
// 依据：F20 note §7.13 表 A（④b-2 confirm 环 ≈0.731s = 轮询腿）+ §7.21 刺探 A（U2 源选型 =
//   核原生 session.status/idle → in-process busy mirror）+ 协同锚点 §9.1-F14（O11(i) = F20 侧、
//   F14 ChildSessionCoordinator 零改动）+ F14 咨询稿 plans/04 R1~R7（三态 / 绝不构造 idle /
//   idle 判定口径不变 / 时效 + 红先证 / 错误 ⇒ 'unknown' / env 回退 / 联合验收）。
//
// 红先证（两跑制）：本文件对【默认 env（push on）】运行 = GREEN；对 `EUREKA_STOP_BUSY_PUSH=off`
//   （= 回退路径 / 改前行为）运行 = RED（W2-PUSH-1 / W2-E2E-1 抛 AssertionError ⇒ 判据非恒真）。
//   回退开关用例（W2-PUSH-4）自带 env，两跑均绿（证明 off 分支逐字节回退 coalesced）。
//   消融（W2-ABL-1a/1b）：摘 push 事件源（不注册 tap）⇒ idle 事件不更新 mirror ⇒ 快路径失效
//   （证明 GES tap 承重）。
//
// 器械自检（I7）：断言全部锚定可复算观测面（fetch 路由器计数 / 三态返回值 / seed 后 ready）；
//   路由器未匹配 URL 抛错（防静默假绿）；每条判据附「观测动作发生性」。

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

const loadModule = (): Promise<Mod> => loadModuleWithEnv()

function restoreEnv(): void {
  for (const [key, value] of envSnapshot) {
    if (value === undefined) delete process.env[key]
    else process.env[key] = value
  }
  envSnapshot.clear()
}

const jsonResponse = (body: unknown, status = 200): Response =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })

/** 核原生事件注入（GES tap 观测面；prompt-injection-free 的受控事件源）。 */
function dispatchEvent(mod: Mod, event: Record<string, unknown>): void {
  ;(mod.globalEventStream as unknown as { dispatch: (e: Record<string, unknown>) => void }).dispatch(event)
}

/** session.status 事件构造（核原生 `session.status` 载荷形态）。 */
const statusEvent = (sid: string, status: string): Record<string, unknown> => ({
  type: 'session.status',
  sessionID: sid,
  data: { status }
})

interface RouterState {
  governanceInterrupts: string[]
  sessionInterrupts: string[]
  governanceStatusFetches: number
  busyFetches: number
  /** R15 round3 F4：按发生顺序记录 fetch 种类（判定“interrupt 前是否已有 fresh”）。 */
  order: Array<{ kind: 'interrupt' | 'status' | 'busy'; fresh: boolean }>
}

function installFetchRouter(routes: {
  governanceInterrupt?: (url: string) => Response
  sessionInterrupt?: (url: string, call: number) => Response
  governanceStatus?: (url: string, call: number) => Response | Promise<Response>
  busy?: (call: number) => Response | Promise<Response>
}): RouterState {
  const state: RouterState = {
    governanceInterrupts: [],
    sessionInterrupts: [],
    governanceStatusFetches: 0,
    busyFetches: 0,
    order: []
  }
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    const url = String(input)
    if (/\/api\/governance\/child\/[^/]+\/interrupt$/.test(url) && init?.method === 'POST') {
      state.governanceInterrupts.push(url)
      state.order.push({ kind: 'interrupt', fresh: false })
      return routes.governanceInterrupt
        ? routes.governanceInterrupt(url)
        : jsonResponse({ data: { ok: true, status: 'stopping' } })
    }
    if (/\/api\/session\/[^/]+\/interrupt$/.test(url) && init?.method === 'POST') {
      state.sessionInterrupts.push(url)
      state.order.push({ kind: 'interrupt', fresh: false })
      const call = state.sessionInterrupts.length
      return routes.sessionInterrupt ? routes.sessionInterrupt(url, call) : jsonResponse({ data: { ok: true } })
    }
    if (/\/api\/governance\/child\/[^/]+\/status$/.test(url)) {
      const call = state.governanceStatusFetches + 1
      state.governanceStatusFetches = call
      state.order.push({ kind: 'status', fresh: false })
      return routes.governanceStatus
        ? routes.governanceStatus(url, call)
        : jsonResponse({ data: { ok: false, message: '未找到子会话对应的上交记录' } })
    }
    // R15 W1-E3：停止确认 fresh 读拼 `?fresh=1`（add-only），器械匹配同时覆盖两种形态。
    if (/\/api\/session\/status(?:\?|$)/.test(url)) {
      state.busyFetches += 1
      state.order.push({ kind: 'busy', fresh: url.includes('fresh=1') })
      return routes.busy ? routes.busy(state.busyFetches) : jsonResponse({ data: [] })
    }
    throw new Error(`unexpected fetch in test: ${url}`)
  })
  return state
}

/** task 来源 + 桥无记录 + 对账可达——短路成立的标准器械基线。 */
function installTaskClassBaseline(routerRoutes: Parameters<typeof installFetchRouter>[0] = {}) {
  hoisted.getKernelSessionMapping.mockImplementation(async (id: string) =>
    id === 'cherry-w2-task' ? { agentId: 'eureka', agentSessionId: 'ses_w2_task' } : null
  )
  hoisted.getSession.mockResolvedValue({ configuration: { kind: 'task-child' } })
  return installFetchRouter({
    governanceInterrupt: () => jsonResponse({ data: { ok: false, message: '未找到子会话对应的上交记录' } }),
    governanceStatus: () => jsonResponse({ data: { ok: false, message: '未找到子会话对应的上交记录' } }),
    busy: () => jsonResponse({ data: ['ses_w2_task'] }),
    ...routerRoutes
  })
}

describe('W2/O11(i) busy mirror 快路径 + 回退 + T-13', () => {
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

  it('W2-PUSH-1 快路径：seed 后 idle 事件 ⇒ 首拍 in-process 判 idle（无额外桥 GET）', async () => {
    const mod = await loadModule()
    mod.startStopBusyMirror()
    const router = installFetchRouter({ busy: () => jsonResponse({ data: ['ses_x'] }) })

    // 器械自检：首次调用 mirror 未就绪 ⇒ 回退 coalesced（观测动作发生：busyFetches>0）、返回真实 busy。
    await expect(mod.probeKernelBusyNearRealTime('ses_x')).resolves.toBe(true)
    expect(router.busyFetches).toBe(1)

    // 核原生 idle 事件到达（GES tap）⇒ mirror 快路径更新（真实核观测）。
    dispatchEvent(mod, statusEvent('ses_x', 'idle'))

    // 红主断言（RED=push off 时红）：mirror 权威 ⇒ in-process 判 idle，无新增桥 GET。
    await expect(mod.probeKernelBusyNearRealTime('ses_x')).resolves.toBe(false)
    expect(router.busyFetches).toBe(1)
  }, 10_000)

  it('W2-PUSH-1b busy 事件（非 idle）⇒ mirror 记为 busy（in-process）', async () => {
    const mod = await loadModule()
    mod.startStopBusyMirror()
    const router = installFetchRouter({ busy: () => jsonResponse({ data: [] }) })
    await expect(mod.probeKernelBusyNearRealTime('ses_y')).resolves.toBe(false) // seed: 核 idle
    dispatchEvent(mod, statusEvent('ses_y', 'busy')) // 核原生 busy 事件
    await expect(mod.probeKernelBusyNearRealTime('ses_y')).resolves.toBe(true) // in-process
    expect(router.busyFetches).toBe(1)
  }, 10_000)

  it("W2-PUSH-2 T-13：核/桥不可达 ⇒ 回退亦不可达 ⇒ 'unknown'（不构造 idle）", async () => {
    const mod = await loadModule()
    mod.startStopBusyMirror()
    installFetchRouter({
      busy: () => {
        throw new Error('bridge/kernel unreachable')
      }
    })
    const result = await mod.probeKernelBusyNearRealTime('ses_x')
    expect(result).toBe('unknown')
    expect(result).not.toBe(false) // 未知 ≠ 已停（T-13 三态不放宽）
  }, 10_000)

  it('W2-PUSH-3 陈旧 mirror 不误报 idle（R4 红侧）：seed(idle) 过期后核转 busy ⇒ 回退得真实 busy', async () => {
    const mod = await loadModuleWithEnv({
      EUREKA_STOP_BUSY_MIRROR_MAX_AGE_MS: '30',
      EUREKA_STOP_BUSY_COALESCE_MS: 'off'
    })
    mod.startStopBusyMirror()
    let list: string[] = []
    const router = installFetchRouter({ busy: () => jsonResponse({ data: list }) })
    // seed：核 idle（[]）⇒ mirror 记 idle（ready）
    await expect(mod.probeKernelBusyNearRealTime('ses_x')).resolves.toBe(false)
    expect(router.busyFetches).toBe(1)
    // 核转 busy 但**不发事件**（模拟丢事件）；等 mirror 过期（>30ms）
    list = ['ses_x']
    await new Promise((resolve) => setTimeout(resolve, 50))
    // 过期 ⇒ 回退 coalesced ⇒ 得真实 busy（**不误报 idle**——陈旧证据不判已停）
    await expect(mod.probeKernelBusyNearRealTime('ses_x')).resolves.toBe(true)
    expect(router.busyFetches).toBe(2)
  }, 10_000)

  it('W2-PUSH-4 回退开关：EUREKA_STOP_BUSY_PUSH=off ⇒ 每次取数走 coalesced（无 mirror）', async () => {
    // coalesce 一并关（否则快速两拍被 coalesce 合并——本用例隔离「是否走 mirror」单轴）。
    const mod = await loadModuleWithEnv({
      EUREKA_STOP_BUSY_PUSH: 'off',
      EUREKA_STOP_BUSY_COALESCE_MS: 'off'
    })
    mod.startStopBusyMirror() // off ⇒ 零挂锚（no-op）
    const router = installFetchRouter({ busy: () => jsonResponse({ data: ['ses_x'] }) })
    await expect(mod.probeKernelBusyNearRealTime('ses_x')).resolves.toBe(true)
    await expect(mod.probeKernelBusyNearRealTime('ses_x')).resolves.toBe(true)
    expect(router.busyFetches).toBe(2) // 每拍各一次（回退路径逐字节保留，不经 mirror）
  }, 10_000)
})

describe('W2/O11(i) 消融（tap 承重）+ 端到端', () => {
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

  it('W2-ABL-1a 有 tap：idle 事件更新 mirror ⇒ 快路径判 idle', async () => {
    const mod = await loadModule()
    mod.startStopBusyMirror()
    const router = installFetchRouter({ busy: () => jsonResponse({ data: ['ses_x'] }) })
    await mod.probeKernelBusyNearRealTime('ses_x') // seed busy
    dispatchEvent(mod, statusEvent('ses_x', 'idle'))
    await expect(mod.probeKernelBusyNearRealTime('ses_x')).resolves.toBe(false)
    expect(router.busyFetches).toBe(1)
  }, 10_000)

  it('W2-ABL-1b 消融（摘 push 事件源 = 不注册 tap）：idle 事件不更新 mirror ⇒ 仍判 busy（tap 承重）', async () => {
    const mod = await loadModule()
    // 消融：不调用 startStopBusyMirror()（无 GES tap）——事件源缺失
    const router = installFetchRouter({ busy: () => jsonResponse({ data: ['ses_x'] }) })
    await mod.probeKernelBusyNearRealTime('ses_x') // seed busy
    dispatchEvent(mod, statusEvent('ses_x', 'idle')) // 无 tap ⇒ 不被消费
    // tap 缺失 ⇒ mirror 未收到 idle ⇒ 快路径仍判 busy（与 ABL-1a 对照，证明 tap 承重）
    await expect(mod.probeKernelBusyNearRealTime('ses_x')).resolves.toBe(true)
    expect(router.busyFetches).toBe(1)
  }, 10_000)

  it('W2-E2E-1 端到端：短路停止 confirm 轮询读 mirror（interrupt 时核发 idle）⇒ failed(human_aborted)', async () => {
    const mod = await loadModuleWithEnv({
      EUREKA_STOP_CONFIRM_ATTEMPTS: '4',
      EUREKA_STOP_CONFIRM_INTERVAL_MS: '10'
    })
    mod.startStopBusyMirror()
    // R15 W1-E3（Guardrail ⑥ 必然连带）：停止确认新增「mirror idle ⇒ fresh 核快照复核」，
    // 因此本端到端器械必须提供与 interrupt 后核状态一致的 busy 真值（kernelIdle=true ⇒ []）。
    // 断言不变（failed/human_aborted；unknown ≠ 已停）；仅补齐新契约要求的第二证据源。
    let kernelIdle = false
    // 核 abort 语义模拟：interrupt POST 到达 ⇒ 核原生级联发 session.status idle（镜像真实行为）
    const router = installTaskClassBaseline({
      sessionInterrupt: (_url, _call) => {
        kernelIdle = true
        dispatchEvent(mod, statusEvent('ses_w2_task', 'idle'))
        return jsonResponse({ data: { ok: true } })
      },
      busy: () => jsonResponse({ data: kernelIdle ? [] : ['ses_w2_task'] })
    })
    await mod.childSessionCoordinator.start('ses_w2_task')

    const final = await mod.stopGovernanceChild('cherry-w2-task', 'main-w2')

    // 器械自检：中断发生（观测动作发生性）
    expect(router.sessionInterrupts.length).toBeGreaterThanOrEqual(1)
    // 红主断言（RED=push off 时红）：mirror 读到 idle ⇒ 确证收口（coalesced 恒 busy 时落 unknown）
    expect(final.state).toBe('failed')
    expect(final.reason).toBe('human_aborted')
  }, 10_000)
})

// R15 round2 · F1/F2 红先证（两跑制）。对**改前代码**运行 = RED（下方关键断言抛 AssertionError）；
// 对**改后代码**运行 = GREEN。依据：Q-A=A / Q-B=A（2026-11-24 人类裁决）。
describe('R15 round2 F1/F2 红先证', () => {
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

  it('R15-R2-F2 原生 session.idle（无 terminal 载荷）⇒ 只唤醒停等、不更新 mirror', async () => {
    const mod = await loadModule()
    mod.startStopBusyMirror()
    const router = installFetchRouter({ busy: () => jsonResponse({ data: ['ses_f2'] }) })
    // seed ⇒ mirror 记 busy（真实核观测；busyFetches=1）
    await expect(mod.probeKernelBusyNearRealTime('ses_f2')).resolves.toBe(true)
    expect(router.busyFetches).toBe(1)

    // 注册停等；派发**原生 session.idle**（type=session.idle、无 terminal、无 session.status）
    const wake = mod.waitForKernelBusyChange('ses_f2', 200)
    const t0 = Date.now()
    dispatchEvent(mod, { type: 'session.idle', sessionID: 'ses_f2', data: {} })
    await wake
    const dt = Date.now() - t0
    // 红主断言（RED：改前 idle 被完全忽略 ⇒ 仅超时 200ms 唤醒 ⇒ dt≈200 ⇒ 本断言失败）
    expect(dt).toBeLessThan(150)
    // 协议守卫（两跑均须成立）：idle **不得**更新 mirror busy（唤醒≠证据；下一拍取 fresh 才结算）
    await expect(mod.probeKernelBusyNearRealTime('ses_f2')).resolves.toBe(true)
  }, 10_000)

  it('R15-R2-F1 首拍 busy 亦取 fresh（opt-in forceFreshFirstOnBusy；默认行为不变，N1 不破）', async () => {
    const mod = await loadModule()
    mod.startStopBusyMirror()
    let kernelBusy: string[] = ['ses_f1']
    const router = installFetchRouter({ busy: () => jsonResponse({ data: kernelBusy }) })
    // seed ⇒ mirror 记 busy（busyFetches=1）
    await expect(mod.probeKernelBusyNearRealTime('ses_f1')).resolves.toBe(true)
    expect(router.busyFetches).toBe(1)
    kernelBusy = [] // 核已 clear，但 mirror 仍 stale busy（T1 首拍陈旧形态）
    const state = mod.createStopBusyProbeState()
    const probe = mod.probeKernelBusyForStop as unknown as (
      sid: string,
      st: unknown,
      opts?: unknown
    ) => Promise<boolean | 'unknown'>
    // 红主断言（RED：改前第 3 参被忽略、busyPolls=1<AFTER_BUSY_POLLS ⇒ 直接回显 true、零 fresh
    // ⇒ busyFetches 仍=1 ⇒ 本条失败）
    const r = await probe('ses_f1', state, { forceFreshFirstOnBusy: true })
    expect(router.busyFetches).toBe(2)
    expect(r).toBe(false)
  }, 10_000)
})

// R15 round3 · F4 红先证（两跑制）。对**改前代码**= RED；改后 = GREEN。依据：面-A leader 裁决（基于 N1 取证）。
describe('R15 round3 F4 停止语义点强制 fresh（seed 首拍）', () => {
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

  it('R15-R3-F4 user stop 进入 coordinator.stop 前先发一次有界 fresh（序位早于首个 interrupt）', async () => {
    // 用 task 类短路路径（与 W2-E2E-1 同），其确认轮询走 stopPollBusy（F4 seed 生效面）。
    const mod = await loadModuleWithEnv({ EUREKA_STOP_CONFIRM_ATTEMPTS: '2', EUREKA_STOP_CONFIRM_INTERVAL_MS: '5' })
    mod.startStopBusyMirror()
    const router = installTaskClassBaseline({
      sessionInterrupt: () => jsonResponse({ data: { ok: true } }),
      busy: () => jsonResponse({ data: [] }) // 停止入口即 idle
    })
    await mod.childSessionCoordinator.start('ses_w2_task')

    const final = await mod.stopGovernanceChild('cherry-w2-task', 'main-f4')

    // 器械自检：确有 interrupt（观测动作发生性）
    const totalInterrupts = router.governanceInterrupts.length + router.sessionInterrupts.length
    expect(totalInterrupts).toBeGreaterThan(0)

    // RED 主断言：存在一次 fresh=true 的 busy 读，其序位 **早于** 首次 interrupt。
    // 改前（无 F4）：fresh 只出现在 interrupt 之后 ⇒ freshIdx>interruptIdx ⇒ 本断言失败（RED）。
    const firstInterruptIdx = router.order.findIndex((e) => e.kind === 'interrupt')
    const freshIdx = router.order.findIndex((e) => e.kind === 'busy' && e.fresh)
    expect(firstInterruptIdx).toBeGreaterThanOrEqual(0)
    expect(freshIdx).toBeGreaterThanOrEqual(0)
    expect(freshIdx).toBeLessThan(firstInterruptIdx)

    // 语义：入口 idle ⇒ 结算 failed/cancelled（不把 idle 当 unknown）
    expect(['failed', 'cancelled']).toContain(final.state)
  }, 10_000)
})
