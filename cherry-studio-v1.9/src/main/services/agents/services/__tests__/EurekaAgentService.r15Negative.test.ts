// R15 W1-E4：停止链负向用例（旧 run 不封新 run / unknown≠stopped / fresh 复核）
//
// 变更文档：.trae/documents/20261118_模块0_停止链负向用例.md（issue_id 模块0-20261118-06）
// 契约（R15 W1-E4 验收）：
//   N1 旧 run terminal 清 busy 后，新 run `session.status(busy)` 必须重新加入；停止确认
//      probe 必须 true，协调器不得结算（不得因「刚清过」假停）。
//   N2 无新 run busy 时，终止后停止确认必须 false（fresh 证据确认）。
//   N3 `pollBusy` 持续 'unknown' ⇒ 终态 unknown（非 failed/cancelled/succeeded），可重试。
//   N4 `interrupt` 返回 'error' ⇒ unknown（不轮询、不结算），可重试。
//   N5 mirror idle + fresh busy ⇒ 不结算（继续轮询）；fresh 不可达 ⇒ unknown。
//   并发复用拒绝：当前无强制点（见变更档第四章取证）——本文件不写通过用例，标当前不可判定。
//
// 红先证（两跑制 / 手法 7 消融；完整实现下全绿）：
//   RED-1 协调器 `probe !== 'unknown' && !probe` → `!probe`（unknown 当已停）⇒ N3/N4 失败。
//   RED-2 mirror 终止粘滞（session 级 tombstone，禁 F-3）⇒ N1/N2 失败。
//   RED-3 mirror idle + fresh 直接返回 false（取消 E3 复核）⇒ N5a/N5b 失败。
//
// 器械自检：事件注入计数（terminal/busy）、poll 次数、fresh fetch 次数、mirror 快照为
//   可复算观测面；fetch 路由器未匹配 URL 即抛错（防静默假绿）。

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

const statusEvent = (sid: string, status: string): Record<string, unknown> => ({
  type: 'session.status',
  sessionID: sid,
  data: { status }
})

const terminalEvent = (sid: string, seq: number): Record<string, unknown> => ({
  id: `evt_r15e4_${sid}_${seq}`,
  type: 'session.terminal',
  sessionID: sid,
  seq,
  event_id: `evt_r15e4_${sid}_${seq}`,
  terminal_reason: 'completed',
  data: { sessionID: sid, seq, event_id: `evt_r15e4_${sid}_${seq}`, terminal_reason: 'completed' }
})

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

interface MirrorLogEntry {
  fields: Record<string, unknown>
}

async function captureMirrorEventLogs(): Promise<MirrorLogEntry[]> {
  const { loggerService } = await import('@logger')
  const entries: MirrorLogEntry[] = []
  vi.spyOn(loggerService as unknown as { info: (...a: unknown[]) => void }, 'info').mockImplementation(
    (...args: unknown[]) => {
      if (args[0] === 'F20-MIRROR-DIAG evt' && args[1] && typeof args[1] === 'object') {
        entries.push({ fields: args[1] as Record<string, unknown> })
      }
    }
  )
  return entries
}

describe('R15 W1-E4 停止链负向用例', () => {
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

  it('R15-E4-N1 旧 run 终止后新 run busy ⇒ 停止确认 true，协调器不结算', async () => {
    const mod = await loadModuleWithEnv()
    const logs = await captureMirrorEventLogs()
    const { ChildSessionCoordinator } = await import('../channels/ChildSessionCoordinator')
    mod.startStopBusyMirror()
    const router = installBusyRouter(() => jsonResponse({ data: ['ses_n1'] }))

    // seed busy（观测动作：1 次真实核快照）
    await expect(mod.probeKernelBusyNearRealTime('ses_n1')).resolves.toBe(true)
    expect(router.calls).toBe(1)

    // run1 terminal ⇒ mirror 清 busy
    dispatchEvent(mod, terminalEvent('ses_n1', 10))
    const afterTerminal = mod.__getKernelBusyMirrorSnapshotForTest().busy
    expect(afterTerminal).not.toContain('ses_n1')

    // run2 busy ⇒ mirror 重新加入（不得被 session 级 tombstone 封口）
    dispatchEvent(mod, statusEvent('ses_n1', 'busy'))
    const afterRun2 = mod.__getKernelBusyMirrorSnapshotForTest().busy
    expect(afterRun2).toContain('ses_n1')

    // 停止确认：busy 为 fast-fresh，不需要 fresh 回退
    const callsBeforeStop = router.calls
    await expect(mod.probeKernelBusyForStop('ses_n1')).resolves.toBe(true)
    expect(router.calls).toBe(callsBeforeStop)

    // 协调器接线：连续 busy 两拍 ⇒ 不得结算，终态 unknown
    let polls = 0
    const coordinator = new ChildSessionCoordinator<Record<string, unknown>>({
      subscribe: () => () => {},
      getSessionId: () => '',
      isTurnComplete: () => false,
      mapEvent: () => null
    })
    const final = await coordinator.stop('ses_n1', {
      interrupt: async () => 'accepted',
      pollBusy: async (sid: string) => {
        polls += 1
        return mod.probeKernelBusyForStop(sid)
      },
      confirmIntervalMs: 1,
      confirmAttempts: 2
    })
    expect(polls).toBe(2)
    expect(final.state).toBe('unknown')
    expect(['failed', 'cancelled', 'succeeded']).not.toContain(final.state)

    const terminalHits = logs.filter((e) => e.fields.source === 'terminal').length
    const busyHits = logs.filter((e) => e.fields.source === 'status' && e.fields.busy === true).length
    expect(terminalHits).toBeGreaterThan(0)
    expect(busyHits).toBeGreaterThan(0)
    console.info(
      '[R15-E4-SELFCHECK]',
      JSON.stringify({
        case: 'N1',
        terminalEventHits: terminalHits,
        busyEventHits: busyHits,
        afterTerminal,
        afterRun2,
        polls,
        busyFetches: router.calls,
        finalState: final.state
      })
    )
  }, 10_000)

  it('R15-E4-N2 无新 run busy ⇒ 终止后停止确认 false（fresh 证据确认并结算）', async () => {
    const mod = await loadModuleWithEnv()
    const { ChildSessionCoordinator } = await import('../channels/ChildSessionCoordinator')
    mod.startStopBusyMirror()
    const router = installBusyRouter((call) => jsonResponse({ data: call === 1 ? ['ses_n2'] : [] }))

    await expect(mod.probeKernelBusyNearRealTime('ses_n2')).resolves.toBe(true)
    expect(router.calls).toBe(1)
    dispatchEvent(mod, terminalEvent('ses_n2', 11))
    expect(mod.__getKernelBusyMirrorSnapshotForTest().busy).not.toContain('ses_n2')

    await expect(mod.probeKernelBusyForStop('ses_n2')).resolves.toBe(false)
    expect(router.calls).toBe(2)
    expect(router.urls[1]).toContain('fresh=1')

    let polls = 0
    const coordinator = new ChildSessionCoordinator<Record<string, unknown>>({
      subscribe: () => () => {},
      getSessionId: () => '',
      isTurnComplete: () => false,
      mapEvent: () => null
    })
    const final = await coordinator.stop('ses_n2', {
      interrupt: async () => 'accepted',
      pollBusy: async (sid: string) => {
        polls += 1
        return mod.probeKernelBusyForStop(sid)
      },
      confirmIntervalMs: 1,
      confirmAttempts: 3
    })
    expect(polls).toBe(1)
    expect(final.state).toBe('failed')
    expect(final.reason).toBe('human_aborted')

    console.info(
      '[R15-E4-SELFCHECK]',
      JSON.stringify({
        case: 'N2',
        polls,
        freshFetches: router.urls.slice(1),
        finalState: final.state,
        reason: final.reason
      })
    )
  }, 10_000)

  it('R15-E4-N3 pollBusy 持续 unknown ⇒ 终态 unknown（不落停止态）且可重试', async () => {
    const { ChildSessionCoordinator } = await import('../channels/ChildSessionCoordinator')
    const coordinator = new ChildSessionCoordinator<Record<string, unknown>>({
      subscribe: () => () => {},
      getSessionId: () => '',
      isTurnComplete: () => false,
      mapEvent: () => null
    })
    let mode: 'unknown' | 'idle' = 'unknown'
    let polls = 0
    const runStop = () =>
      coordinator.stop('ses_n3', {
        interrupt: async () => 'accepted',
        pollBusy: async () => {
          polls += 1
          return mode === 'unknown' ? ('unknown' as const) : false
        },
        confirmIntervalMs: 1,
        confirmAttempts: 3
      })

    const first = await runStop()
    expect(polls).toBe(3) // 每拍都取证据（不把 unknown 当已停）
    expect(first.state).toBe('unknown')
    expect(['failed', 'cancelled', 'succeeded']).not.toContain(first.state)

    // 可重试：unknown 不毒化停止入口
    mode = 'idle'
    polls = 0
    const second = await runStop()
    expect(polls).toBe(1)
    expect(second.state).toBe('failed')

    console.info(
      '[R15-E4-SELFCHECK]',
      JSON.stringify({
        case: 'N3',
        unknownPolls: 3,
        firstState: first.state,
        retryPolls: polls,
        retryState: second.state
      })
    )
  }, 10_000)

  it('R15-E4-N4 interrupt=error ⇒ unknown（不轮询/不结算）且可重试', async () => {
    const { ChildSessionCoordinator } = await import('../channels/ChildSessionCoordinator')
    const coordinator = new ChildSessionCoordinator<Record<string, unknown>>({
      subscribe: () => () => {},
      getSessionId: () => '',
      isTurnComplete: () => false,
      mapEvent: () => null
    })
    let interruptMode: 'accepted' | 'error' = 'error'
    let polls = 0
    const runStop = () =>
      coordinator.stop('ses_n4', {
        interrupt: async () => interruptMode,
        pollBusy: async () => {
          polls += 1
          return false
        },
        confirmIntervalMs: 1,
        confirmAttempts: 2
      })

    const first = await runStop()
    expect(polls).toBe(0) // interrupt 失败：不发证据轮询
    expect(first.state).toBe('unknown')
    expect(['failed', 'cancelled', 'succeeded']).not.toContain(first.state)

    interruptMode = 'accepted'
    polls = 0
    const second = await runStop()
    expect(polls).toBe(1)
    expect(second.state).toBe('failed')

    console.info(
      '[R15-E4-SELFCHECK]',
      JSON.stringify({
        case: 'N4',
        pollsAfterInterruptError: 0,
        firstState: first.state,
        retryPolls: polls,
        retryState: second.state
      })
    )
  }, 10_000)

  it('R15-E4-N5a mirror idle + fresh busy ⇒ 不结算；run2 终止后 fresh idle 才结算', async () => {
    const mod = await loadModuleWithEnv()
    const { ChildSessionCoordinator } = await import('../channels/ChildSessionCoordinator')
    mod.startStopBusyMirror()
    const router = installBusyRouter((call) => jsonResponse({ data: call === 3 ? [] : ['ses_n5'] }))

    await expect(mod.probeKernelBusyNearRealTime('ses_n5')).resolves.toBe(true)
    expect(router.calls).toBe(1)
    dispatchEvent(mod, terminalEvent('ses_n5', 20))
    expect(mod.__getKernelBusyMirrorSnapshotForTest().busy).not.toContain('ses_n5')

    let polls = 0
    const coordinator = new ChildSessionCoordinator<Record<string, unknown>>({
      subscribe: () => () => {},
      getSessionId: () => '',
      isTurnComplete: () => false,
      mapEvent: () => null
    })
    const final = await coordinator.stop('ses_n5', {
      interrupt: async () => 'accepted',
      pollBusy: async (sid: string) => {
        polls += 1
        const r = await mod.probeKernelBusyForStop(sid)
        // 第一拍 fresh 说 busy ⇒ 必须继续轮询；随后 run2 终止，第二拍 fresh idle。
        if (polls === 1) dispatchEvent(mod, terminalEvent('ses_n5', 21))
        return r
      },
      confirmIntervalMs: 1,
      confirmAttempts: 5
    })
    expect(polls).toBe(2)
    expect(final.state).toBe('failed')
    expect(router.calls).toBe(3)
    expect(router.urls.slice(1).every((u) => u.includes('fresh=1'))).toBe(true)

    console.info(
      '[R15-E4-SELFCHECK]',
      JSON.stringify({
        case: 'N5a',
        polls,
        busyFetches: router.calls,
        freshUrls: router.urls.slice(1),
        finalState: final.state
      })
    )
  }, 10_000)

  it('R15-E4-N5b fresh 不可达 ⇒ unknown（不结算）', async () => {
    const mod = await loadModuleWithEnv()
    const { ChildSessionCoordinator } = await import('../channels/ChildSessionCoordinator')
    mod.startStopBusyMirror()
    const router = installBusyRouter((call) => {
      if (call === 1) return jsonResponse({ data: ['ses_n5b'] })
      throw new Error('bridge unreachable (injected)')
    })

    await expect(mod.probeKernelBusyNearRealTime('ses_n5b')).resolves.toBe(true)
    dispatchEvent(mod, terminalEvent('ses_n5b', 22))
    expect(mod.__getKernelBusyMirrorSnapshotForTest().busy).not.toContain('ses_n5b')

    let polls = 0
    const coordinator = new ChildSessionCoordinator<Record<string, unknown>>({
      subscribe: () => () => {},
      getSessionId: () => '',
      isTurnComplete: () => false,
      mapEvent: () => null
    })
    const final = await coordinator.stop('ses_n5b', {
      interrupt: async () => 'accepted',
      pollBusy: async (sid: string) => {
        polls += 1
        return mod.probeKernelBusyForStop(sid)
      },
      confirmIntervalMs: 1,
      confirmAttempts: 3
    })
    expect(polls).toBe(3)
    expect(final.state).toBe('unknown')
    expect(router.calls).toBe(4) // 1 seed + 3 fresh 尝试
    expect(router.urls.slice(1).every((u) => u.includes('fresh=1'))).toBe(true)

    console.info(
      '[R15-E4-SELFCHECK]',
      JSON.stringify({
        case: 'N5b',
        polls,
        busyFetches: router.calls,
        finalState: final.state
      })
    )
  }, 10_000)
})
