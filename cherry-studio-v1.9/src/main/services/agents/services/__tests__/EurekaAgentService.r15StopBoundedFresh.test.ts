// R15 W1-E11：停止确认 mirror-busy 的有界 fresh 复核（bounded fresh recheck）
//
// 变更文档：.trae/documents/20261118_模块0_停止有界fresh复核.md（issue_id 模块0-20261118-14）
// 人类裁决（R-C）：mirror busy 时允许**一次有界** fresh 复核；不删缓存、不调小过期
// （mirror 1200ms / 主进程 120ms / 桥 500ms 全部不变）。
//
// 缺陷证据（E5R live）：test_reports/r15/w1/e5r/cases/c01/frames.jsonl:105-121 ——
// `fast-fresh` 连续 13 拍 result:true（ageMs 24→951）期间零 `?fresh=1` 请求。
//
// 验收（本文件逐条钉住）：
//   A 触发：mirror busy 且已过 2 拍（`STOP_FRESH_RECHECK_AFTER_BUSY_POLLS`）⇒ 一次 fresh 核快照复核
//   B 有界：每 stop 硬上限（默认 3）+ ≥50ms 间隔 + 每调用 500ms 窗口 + 并发只允许一个在途
//   C 语义：fresh idle ⇒ false（可结算）；fresh busy ⇒ true；fresh 不可达 ⇒ true（不伪造 idle）
//   D 不变：mirror idle 路径仍走 E3 fresh 确认且不消耗 busy 预算；非停止路径零改动
//   E 红先证（两跑制）：
//     RED-A（旧实现）——B1 断言 fresh≥1 失败（镜像恒 true 且零请求）；
//                       B2 断言 false 失败（旧实现返回 true，延迟结算）；
//                       B4 断言 fresh 观测发生失败（旧实现零请求 ⇒ 观测动作未发生）；
//     RED-B（消融）  ——B3 上限断言：临时解除上限后 fresh 次数 > 上限（红）→ 还原后 ≤3（绿）；
//     GREEN          ——实现后 B1–B6 全绿。
//
// 器械自检：每案机判 fresh 请求计数 / URL `fresh=1` / 在途峰值 / scope 计数（红灯不得当绿）。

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

/** 有界复核探针的「双态签名」：旧实现只有 (sid)，新实现有可选 scope 参数。 */
type StopProbeFn = (sid: string, state?: unknown) => Promise<boolean | 'unknown'>

/**
 * RED-A 取证需要同一测试文件在「旧实现」下也能跑到行为断言（而不是在导入期就因缺少
 * 导出而失败）：旧实现没有 scope 工厂 ⇒ 退化为 `{}`（旧签名忽略多余参数 ⇒ 行为红）。
 */
function stopProbe(mod: Mod): StopProbeFn {
  return mod.probeKernelBusyForStop as unknown as StopProbeFn
}

function newStopState(mod: Mod): unknown {
  const factory = (mod as unknown as { createStopBusyProbeState?: () => unknown })
    .createStopBusyProbeState
  return typeof factory === 'function' ? factory() : {}
}

function stateCounters(state: unknown): { busyPolls?: number; freshUsed?: number } {
  return state as { busyPolls?: number; freshUsed?: number }
}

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

function dispatchEvent(mod: Mod, event: Record<string, unknown>): void {
  ;(mod.globalEventStream as unknown as { dispatch: (e: Record<string, unknown>) => void }).dispatch(event)
}

const terminalEvent = (sid: string, seq = 1): Record<string, unknown> => ({
  id: `evt_r15e11_${sid}_${seq}`,
  type: 'session.terminal',
  sessionID: sid,
  seq,
  event_id: `evt_r15e11_${sid}_${seq}`,
  terminal_reason: 'completed',
  data: { sessionID: sid, seq, event_id: `evt_r15e11_${sid}_${seq}`, terminal_reason: 'completed' }
})

interface BusyRouterState {
  calls: number
  freshCalls: number
  urls: string[]
  inflight: number
  peakInflight: number
}

/**
 * 观测面：fetch 边界。
 * - `calls`：所有 `/api/session/status` 请求数（= 真实核快照观测次数）；
 * - `freshCalls`：其中带 `fresh=1` 的次数（= 有界复核动作发生性）；
 * - `peakInflight`：并发在途峰值（B 项「并发只允许一个在途」的机判）。
 */
function installBusyRouter(
  busy: (call: number, url: string) => Response | Promise<Response>
): BusyRouterState {
  const state: BusyRouterState = { calls: 0, freshCalls: 0, urls: [], inflight: 0, peakInflight: 0 }
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
    const url = String(input)
    if (!url.includes('/api/session/status')) {
      throw new Error(`unexpected fetch in test: ${url}`)
    }
    state.calls += 1
    state.urls.push(url)
    if (url.includes('fresh=1')) state.freshCalls += 1
    state.inflight += 1
    state.peakInflight = Math.max(state.peakInflight, state.inflight)
    try {
      return await busy(state.calls, url)
    } finally {
      state.inflight -= 1
    }
  })
  return state
}

const sleep = (ms: number): Promise<void> => new Promise((resolve) => setTimeout(resolve, ms))

describe('R15 W1-E11 停止确认有界 fresh 复核', () => {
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

  it('R15-E11-B1 mirror busy ⇒ 第 1 拍不取 fresh，第 2 拍恰取一次（计数=1）', async () => {
    const mod = await loadModuleWithEnv()
    mod.startStopBusyMirror()
    // 真值：ses_a 恒 busy（含 fresh 请求）
    const router = installBusyRouter(() => jsonResponse({ data: ['ses_a'] }))

    // 观测动作①：真实核快照 seed mirror（1 次请求，mirror.ready=true, 含 ses_a）
    await expect(mod.probeKernelBusyNearRealTime('ses_a')).resolves.toBe(true)
    expect(router.calls).toBe(1)
    expect(mod.__getKernelBusyMirrorSnapshotForTest().busy).toContain('ses_a')

    const state = newStopState(mod)
    const probe = stopProbe(mod)

    // 第 1 拍：mirror busy，未达触发拍数 ⇒ 零 fresh（标定 AFTER_BUSY_POLLS=2）
    await expect(probe('ses_a', state)).resolves.toBe(true)
    expect(router.freshCalls).toBe(0)

    // 第 2 拍：触发一次 fresh 核快照复核（RED-A 主断言：旧实现恒 0 ⇒ 此断言失败）
    await expect(probe('ses_a', state)).resolves.toBe(true)
    expect(router.freshCalls).toBe(1)
    expect(router.urls[router.urls.length - 1]).toContain('fresh=1')

    console.info(
      '[R15-E11-SELFCHECK]',
      JSON.stringify({
        case: 'B1',
        totalFetches: router.calls,
        freshFetches: router.freshCalls,
        peakInflight: router.peakInflight,
        state: stateCounters(state),
        lastUrl: router.urls[router.urls.length - 1]
      })
    )
  }, 10_000)

  it('R15-E11-B2 fresh 明确 idle ⇒ false（可结算，不得延迟到 mirror 过期）', async () => {
    const mod = await loadModuleWithEnv()
    mod.startStopBusyMirror()
    // 第 1 次请求 seed 说 busy；之后（fresh 复核）核已 idle
    const router = installBusyRouter((call) => jsonResponse({ data: call === 1 ? ['ses_b'] : [] }))

    await expect(mod.probeKernelBusyNearRealTime('ses_b')).resolves.toBe(true)
    expect(router.calls).toBe(1)

    const state = newStopState(mod)
    const probe = stopProbe(mod)

    await expect(probe('ses_b', state)).resolves.toBe(true) // 第 1 拍：mirror busy，不取 fresh

    // RED-A 主断言：旧实现返回 true（延迟结算）；修复后 fresh idle ⇒ false
    await expect(probe('ses_b', state)).resolves.toBe(false)
    expect(router.freshCalls).toBe(1)
    expect(router.urls[1]).toContain('fresh=1')
    // 复核结果重播种 mirror ⇒ 后续判定不再是陈旧 busy
    expect(mod.__getKernelBusyMirrorSnapshotForTest().busy).not.toContain('ses_b')

    console.info(
      '[R15-E11-SELFCHECK]',
      JSON.stringify({
        case: 'B2',
        freshFetches: router.freshCalls,
        urls: router.urls,
        mirrorAfter: mod.__getKernelBusyMirrorSnapshotForTest().busy,
        state: stateCounters(state)
      })
    )
  }, 10_000)

  it('R15-E11-B3 fresh 持续 busy ⇒ true，且 fresh 次数受间隔 + 每 stop 硬上限约束', async () => {
    // 间隔门压到 1ms 以便在测试内跑满确认拍数（上限缺省保持 3，不得用 env 放宽）
    const mod = await loadModuleWithEnv({ EUREKA_STOP_FRESH_RECHECK_MIN_INTERVAL_MS: '1' })
    mod.startStopBusyMirror()
    const router = installBusyRouter(() => jsonResponse({ data: ['ses_c'] }))

    await expect(mod.probeKernelBusyNearRealTime('ses_c')).resolves.toBe(true)
    const state = newStopState(mod)
    const probe = stopProbe(mod)

    // 模拟一次完整停止确认（STOP_CONFIRM_ATTEMPTS=40）：每拍照取一次证据
    let results: Array<boolean | 'unknown'> = []
    for (let attempt = 0; attempt < 40; attempt++) {
      results.push(await probe('ses_c', state))
      await sleep(1)
    }

    expect(results.every((r) => r === true)).toBe(true)
    // RED-B 主断言（消融上限 ⇒ 40 次）：修复后 ≤3（默认硬上限），且每 stop 内只增不减
    expect(router.freshCalls).toBeLessThanOrEqual(3)
    expect(router.freshCalls).toBe(3)
    expect(stateCounters(state).freshUsed).toBe(3)
    expect(router.urls.filter((u) => u.includes('fresh=1')).length).toBe(router.freshCalls)

    console.info(
      '[R15-E11-SELFCHECK]',
      JSON.stringify({
        case: 'B3',
        polls: results.length,
        freshFetches: router.freshCalls,
        totalFetches: router.calls,
        peakInflight: router.peakInflight,
        state: stateCounters(state)
      })
    )
  }, 20_000)

  it('R15-E11-B4 fresh 超时/拒绝 ⇒ true（保持 mirror busy 语义，绝不伪造 idle）', async () => {
    const mod = await loadModuleWithEnv()
    mod.startStopBusyMirror()
    const router = installBusyRouter((call) => {
      if (call === 1) return jsonResponse({ data: ['ses_d'] })
      throw new Error('bridge unreachable (injected)')
    })

    await expect(mod.probeKernelBusyNearRealTime('ses_d')).resolves.toBe(true)
    const state = newStopState(mod)
    const probe = stopProbe(mod)

    await expect(probe('ses_d', state)).resolves.toBe(true)
    // RED-A：旧实现零 fresh ⇒ 观测动作未发生（此断言失败 = 器械未能观测，不得当绿）
    await expect(probe('ses_d', state)).resolves.toBe(true)
    expect(router.freshCalls).toBe(1)
    expect(router.urls[1]).toContain('fresh=1')

    console.info(
      '[R15-E11-SELFCHECK]',
      JSON.stringify({
        case: 'B4',
        freshFetches: router.freshCalls,
        urls: router.urls,
        state: stateCounters(state),
        verdict: 'fresh-unreachable-keeps-busy'
      })
    )
  }, 10_000)

  it('R15-E11-B5 mirror idle 仍走 E3 fresh 确认，且不消耗 busy 复核预算', async () => {
    const mod = await loadModuleWithEnv()
    mod.startStopBusyMirror()
    // seed busy → 终止事件清 idle → fresh 复核取到 idle
    const router = installBusyRouter((call) => jsonResponse({ data: call === 1 ? ['ses_e'] : [] }))

    await expect(mod.probeKernelBusyNearRealTime('ses_e')).resolves.toBe(true)
    dispatchEvent(mod, terminalEvent('ses_e', 21))
    expect(mod.__getKernelBusyMirrorSnapshotForTest().busy).not.toContain('ses_e')

    const state = newStopState(mod)
    const probe = stopProbe(mod)

    // E3 原语义（不变）：mirror 说 idle ⇒ 必须 fresh 复核才能结算
    await expect(probe('ses_e', state)).resolves.toBe(false)
    expect(router.freshCalls).toBe(1)
    // busy 预算未被消耗（idle 腿不是有界复核）
    expect(stateCounters(state).busyPolls ?? 0).toBe(0)
    expect(stateCounters(state).freshUsed ?? 0).toBe(0)

    console.info(
      '[R15-E11-SELFCHECK]',
      JSON.stringify({
        case: 'B5',
        freshFetches: router.freshCalls,
        urls: router.urls,
        state: stateCounters(state),
        verdict: 'idle-path-unchanged'
      })
    )
  }, 10_000)

  it('R15-E11-B6 同 scope 并发 ⇒ 在途峰值 ≤1（并发只允许一个复核请求）', async () => {
    const mod = await loadModuleWithEnv()
    mod.startStopBusyMirror()

    let releaseFresh: (value: Response) => void = () => {}
    const freshGate = new Promise<Response>((resolve) => {
      releaseFresh = resolve
    })
    const router = installBusyRouter((call) => {
      if (call === 1) return jsonResponse({ data: ['ses_f'] })
      return freshGate
    })

    await expect(mod.probeKernelBusyNearRealTime('ses_f')).resolves.toBe(true)
    const state = newStopState(mod)
    const probe = stopProbe(mod)

    await expect(probe('ses_f', state)).resolves.toBe(true) // 第 1 拍：零 fresh

    // 第 2/3 拍并发：第 2 拍发起复核（在途），第 3 拍必须只读在途闸、不得再发
    const first = probe('ses_f', state)
    await Promise.resolve()
    const second = probe('ses_f', state)

    // 观测动作是否发生：在途确有 1 个 fresh 请求
    expect(router.freshCalls).toBe(1)
    expect(router.peakInflight).toBeLessThanOrEqual(1)
    expect(router.inflight).toBe(1)

    releaseFresh(jsonResponse({ data: [] }))
    await expect(first).resolves.toBe(false) // fresh 明确 idle ⇒ 可结算
    await expect(second).resolves.toBe(true) // 并发那拍不重复取证据 ⇒ 保持 busy（不伪造 idle）
    expect(router.freshCalls).toBe(1)
    expect(router.peakInflight).toBe(1)

    console.info(
      '[R15-E11-SELFCHECK]',
      JSON.stringify({
        case: 'B6',
        freshFetches: router.freshCalls,
        peakInflight: router.peakInflight,
        state: stateCounters(state)
      })
    )
  }, 10_000)
})
