// R15 W1-E3：停止确认路径 fresh 读（主进程 120ms TTL bypass + mirror idle 复核）
//
// 变更文档：.trae/documents/20261118_模块0_停止确认fresh读.md（issue_id 模块0-20261118-05）
// 契约（R15 W1-E3 A/C/D/G）：
//   A getKernelBusySessionIdsCoalesced({fresh:true}) 跳过 120ms TTL 缓存读（仍单飞）
//   B getKernelBusySessionIds({fresh:true}) 请求 `?fresh=1`；probe 回退腿使用 fresh
//   C 停止确认只用新鲜证据：mirror 快路径 false ⇒ fresh 核快照复核；fresh busy ⇒ 不结算；
//     fresh 不可达 ⇒ 'unknown'（≠ 已停）
//   D 非停止路径缓存语义不变（不得全局删缓存 / 改 TTL 缺省）
//   G 器械自检：fresh 请求 URL 可机判（`fresh=1`）；fetch 调用次数可复算
//
// 红先证（两跑制，先红后绿）：
//   RED-1（行为）：未实现 fresh 时 F1/F3/F4/F5/F7 断言失败——F1 返回缓存旧 busy；
//     F3 mirror false 直接返回 false（无 fresh 复核）；F4 返回 false（而非 'unknown'）；
//     F5 无 probeKernelBusyForStop；F7 首拍 false 直接结算（polls=1）。
//   GREEN：完整实现下全绿。
//
// 器械自检：每次断言附 fetch URL/次数与 mirror 快照，观测动作未发生即失败（不判绿）。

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

function dispatchEvent(mod: Mod, event: Record<string, unknown>): void {
  ;(mod.globalEventStream as unknown as { dispatch: (e: Record<string, unknown>) => void }).dispatch(event)
}

const terminalEvent = (sid: string, seq = 1): Record<string, unknown> => ({
  id: `evt_r15e3_${sid}_${seq}`,
  type: 'session.terminal',
  sessionID: sid,
  seq,
  event_id: `evt_r15e3_${sid}_${seq}`,
  terminal_reason: 'completed',
  data: { sessionID: sid, seq, event_id: `evt_r15e3_${sid}_${seq}`, terminal_reason: 'completed' }
})

interface BusyRouterState {
  calls: number
  urls: string[]
}

function installBusyRouter(busy: (call: number, url: string) => Response | Promise<Response>): BusyRouterState {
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

describe('R15 W1-E3 停止确认 fresh 读', () => {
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

  it('R15-E3-F1 Coalesced({fresh:true}) 跳过 120ms TTL 缓存读（仍单飞）', async () => {
    const mod = await loadModuleWithEnv()
    const router = installBusyRouter((call) => jsonResponse({ data: call === 1 ? ['ses_busy'] : [] }))

    await expect(mod.getKernelBusySessionIdsCoalesced()).resolves.toEqual(['ses_busy'])
    await expect(mod.getKernelBusySessionIdsCoalesced()).resolves.toEqual(['ses_busy'])
    expect(router.calls).toBe(1) // 基线：120ms TTL 内命中缓存（非 fresh 语义不变）

    // RED 主断言：改前 fresh 被忽略 ⇒ 仍返回缓存 ['ses_busy']。
    await expect(mod.getKernelBusySessionIdsCoalesced({ fresh: true })).resolves.toEqual([])
    expect(router.calls).toBe(2)
    expect(router.urls[1]).toContain('/api/session/status')
    expect(router.urls[1]).toContain('fresh=1')

    console.info(
      '[R15-E3-SELFCHECK]',
      JSON.stringify({
        case: 'F1',
        fetchCalls: router.calls,
        urls: router.urls,
        freshFlagPresent: router.urls.slice(1).every((u) => u.includes('fresh=1'))
      })
    )
  }, 10_000)

  it('R15-E3-F2 getKernelBusySessionIds({fresh:true}) 显式携带 fresh=1', async () => {
    const mod = await loadModuleWithEnv()
    const router = installBusyRouter(() => jsonResponse({ data: [] }))

    await mod.getKernelBusySessionIds()
    await mod.getKernelBusySessionIds({ fresh: true })
    expect(router.calls).toBe(2)
    expect(router.urls[0]).not.toContain('fresh=1')
    expect(router.urls[1]).toContain('fresh=1')
  }, 10_000)

  it('R15-E3-F3 mirror false（idle）+ fresh 核快照 busy ⇒ 返回 true（不得结算）', async () => {
    const mod = await loadModuleWithEnv()
    mod.startStopBusyMirror()
    const router = installBusyRouter(() => jsonResponse({ data: ['ses_x'] }))

    await expect(mod.probeKernelBusyNearRealTime('ses_x')).resolves.toBe(true)
    expect(router.calls).toBe(1)
    dispatchEvent(mod, terminalEvent('ses_x', 5))
    const mirrorAfterTerminal = mod.__getKernelBusyMirrorSnapshotForTest().busy
    expect(mirrorAfterTerminal).not.toContain('ses_x')

    // RED 主断言：改前 mirror 快路径直接返回 false（不取新鲜证据）。
    await expect(mod.probeKernelBusyNearRealTime('ses_x', { fresh: true })).resolves.toBe(true)
    expect(router.calls).toBe(2)
    expect(router.urls[1]).toContain('fresh=1')

    console.info(
      '[R15-E3-SELFCHECK]',
      JSON.stringify({
        case: 'F3',
        mirrorBefore: ['ses_x'],
        mirrorAfterTerminal,
        freshFetch: router.urls[1],
        result: 'busy'
      })
    )
  }, 10_000)

  it('R15-E3-F4 fresh 不可达 ⇒ unknown（不结算 / 不等于已停）', async () => {
    const mod = await loadModuleWithEnv()
    mod.startStopBusyMirror()
    const router = installBusyRouter((call) => {
      if (call === 1) return jsonResponse({ data: ['ses_y'] })
      throw new Error('bridge unreachable (injected)')
    })

    await expect(mod.probeKernelBusyNearRealTime('ses_y')).resolves.toBe(true)
    dispatchEvent(mod, terminalEvent('ses_y', 6))
    expect(mod.__getKernelBusyMirrorSnapshotForTest().busy).not.toContain('ses_y')

    // RED 主断言：改前返回 false（把「取不到新鲜证据」误当已停）。
    await expect(mod.probeKernelBusyNearRealTime('ses_y', { fresh: true })).resolves.toBe('unknown')
    expect(router.calls).toBe(2)
    expect(router.urls[1]).toContain('fresh=1')
  }, 10_000)

  it('R15-E3-F5 停止确认专用 probeKernelBusyForStop 使用 fresh 复核', async () => {
    const mod = await loadModuleWithEnv()
    mod.startStopBusyMirror()
    const router = installBusyRouter(() => jsonResponse({ data: ['ses_z'] }))

    await expect(mod.probeKernelBusyNearRealTime('ses_z')).resolves.toBe(true)
    dispatchEvent(mod, terminalEvent('ses_z', 7))

    expect(mod.probeKernelBusyForStop).toBeTypeOf('function')
    await expect(mod.probeKernelBusyForStop('ses_z')).resolves.toBe(true)
    expect(router.calls).toBe(2)
    expect(router.urls[1]).toContain('fresh=1')
  }, 10_000)

  it('R15-E3-F6 非停止路径 probe（无 fresh）仍走 mirror 快路径：零额外 GET', async () => {
    const mod = await loadModuleWithEnv()
    mod.startStopBusyMirror()
    const router = installBusyRouter(() => jsonResponse({ data: ['ses_other'] }))

    await mod.getKernelBusySessionIdsCoalesced()
    expect(mod.__getKernelBusyMirrorSnapshotForTest().ready).toBe(true)
    // 目标 sid 不在 mirror ⇒ idle 直接返回 false；不得触发 fresh / HTTP。
    await expect(mod.probeKernelBusyNearRealTime('ses_n')).resolves.toBe(false)
    expect(router.calls).toBe(1)
    expect(router.urls.every((u) => !u.includes('fresh=1'))).toBe(true)
  }, 10_000)

  it('R15-E3-F7 协调器接线：pollBusy=true 不结算，false 才结算（fresh 证据语义）', async () => {
    const mod = await loadModuleWithEnv()
    const { ChildSessionCoordinator } = await import('../channels/ChildSessionCoordinator')
    const coordinator = new ChildSessionCoordinator<Record<string, unknown>>({
      subscribe: () => () => {},
      getSessionId: () => '',
      isTurnComplete: () => true,
      mapEvent: () => null
    })
    let polls = 0
    const status = await coordinator.stop('ses_c', {
      interrupt: async () => 'accepted',
      pollBusy: async () => {
        polls += 1
        return polls === 1 // 第一拍 busy（不得结算）→ 第二拍 idle（允许结算）
      },
      confirmIntervalMs: 1,
      confirmAttempts: 5
    })
    expect(polls).toBe(2)
    expect(status.state).toBe('failed')
    expect(mod.probeKernelBusyForStop).toBeTypeOf('function')
  }, 10_000)
})
