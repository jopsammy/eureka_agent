// 2026-12-10：父终态后子代理未投递修复——陈旧 terminal 误结算新回合（红先证）
//
// 事故：会话 ses_adxru7... 于 11:02:48 被 interrupt（上一回合 terminal=interrupted），
// 11:07:31 复用同会话发起新回合；核重放了上一回合的 `session.terminal(reason=interrupted)`，
// turn listener 缺 per-run seq 基线守卫 → 新回合 40ms 内被误判失败；而该新回合实际已在核内
// 派发并运行子代理（子会话收到 role=user 提示并产出 tool_call），父不再收口 → 子代理孤儿，
// 最终被用户停止级联取消。
//
// 契约（三选一不变量 (a) 收敛到正确终态 + (b) 兜底失败关闭）：
//   - 复用被中断会话发起新回合：陈旧 terminal（seq <= 本回合基线）必须被忽略，不得结算新回合；
//     本回合自身终态（seq > 基线）才允许 settle。
//   - 全新会话（无基线）的真·interrupted 终态仍必须 reject（失败关闭不被放宽）。
//
// 红先证：修复前陈旧 terminal 立即 settleReject ⇒ 本文件 A1 phaseA 返 'rejected' 断言失败（RED）。
// 器械自检：assert busy-mirror 已播种基线 seq=100（观测动作发生性）；phaseB 由本回合终态 resolve
//   证明事件通路与 turn listener 真实生效（非空转）。

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  registerChildSession: vi.fn(),
  ensureReady: vi.fn(),
  getKernelSessionMapping: vi.fn()
}))

vi.mock('@main/apiServer/utils', () => ({ getAvailableProviders: vi.fn(() => []) }))

vi.mock('@main/services/OpenCodeKernelManager', () => ({
  openCodeKernelManager: { ensureReady: hoisted.ensureReady },
  buildKernelProviderConfig: vi.fn(() => ({ key: 'mock-provider', config: { models: {} } }))
}))

vi.mock('../SessionService', () => ({
  sessionService: {
    registerChildSession: hoisted.registerChildSession,
    getKernelSessionMapping: hoisted.getKernelSessionMapping
  }
}))

type Mod = typeof import('../EurekaAgentService')

async function loadModule(env: Record<string, string> = {}): Promise<Mod> {
  const saved: Record<string, string | undefined> = {}
  for (const [k, v] of Object.entries(env)) {
    saved[k] = process.env[k]
    process.env[k] = v
  }
  try {
    vi.resetModules()
    const mod = await import('../EurekaAgentService')
    const { resetBeforeFirstPromptHandlers } = await import('../../../idepanel/sessionBaseline')
    resetBeforeFirstPromptHandlers()
    return mod
  } finally {
    for (const [k, v] of Object.entries(saved)) {
      if (v === undefined) delete process.env[k]
      else process.env[k] = v
    }
  }
}

const jsonResponse = (body: unknown, status = 200): Response =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })

function createControlledSse() {
  let controller!: ReadableStreamDefaultController<Uint8Array>
  const stream = new ReadableStream<Uint8Array>({
    start(c) {
      controller = c
    }
  })
  const encoder = new TextEncoder()
  return {
    response: new Response(stream, { status: 200 }),
    push(event: Record<string, unknown>) {
      controller.enqueue(encoder.encode(`data: ${JSON.stringify(event)}\n\n`))
    }
  }
}

const makeSession = (id: string) => ({ id, agent_id: 'eureka' }) as never

function isState(url: string) {
  return /\/api\/session\/[^/]+\/state$/.test(url)
}

/** 核原生 durable `session.terminal`（V2 envelope：顶层 + data 双写，含 seq）。 */
function terminalEvent(
  sid: string,
  seq: number,
  reason: string,
  eventId: string
): Record<string, unknown> {
  return {
    id: eventId,
    type: 'session.terminal',
    sessionID: sid,
    seq,
    terminal_seq: seq,
    terminal_reason: reason,
    event_id: eventId,
    data: { sessionID: sid, seq, terminal_seq: seq, terminal_reason: reason, event_id: eventId }
  }
}

type TurnHandle = { promise: Promise<void>; unsubscribe: () => void }

function subscribe(service: unknown, sid: string, cherryId: string): TurnHandle {
  const calls = service as unknown as {
    subscribeTurn: (s: string, ac: AbortController, emit: (c: unknown) => void, session: unknown) => TurnHandle
  }
  return calls.subscribeTurn(sid, new AbortController(), () => {}, makeSession(cherryId))
}

/** 通过 GES.dispatch 直接投递（tap + 已注册 listener；用于订阅前播种 busy-mirror 基线）。 */
function dispatchEvent(mod: Mod, event: Record<string, unknown>): void {
  ;(mod.globalEventStream as unknown as { dispatch: (e: Record<string, unknown>) => void }).dispatch(event)
}

async function raceOutcome(
  promise: Promise<void>,
  waitMs: number
): Promise<'settled' | 'rejected' | 'pending'> {
  return Promise.race([
    promise.then(
      () => 'settled' as const,
      () => 'rejected' as const
    ),
    new Promise<'pending'>((resolve) => setTimeout(() => resolve('pending'), waitMs))
  ])
}

/** 持续重推同一事件直到结算或时长到期（规避 SSE 订阅握手首帧竞态）。 */
async function pushFor(
  sse: { push: (e: Record<string, unknown>) => void },
  event: Record<string, unknown>,
  promise: Promise<void>,
  durationMs: number
): Promise<'settled' | 'rejected' | 'pending'> {
  const started = Date.now()
  let outcome: 'settled' | 'rejected' | 'pending' = 'pending'
  while (Date.now() - started < durationMs) {
    sse.push(event)
    outcome = await raceOutcome(promise, 50)
    if (outcome !== 'pending') return outcome
  }
  return outcome
}

describe('2026-12-10 陈旧父终态不误结算复用会话的新回合', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
    hoisted.getKernelSessionMapping.mockReset()
  })
  afterEach(() => {
    vi.restoreAllMocks()
  })

  function installSseOnly(sse: { response: Response }) {
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      if (url.endsWith('/api/event')) return sse.response
      if (isState(url)) {
        return jsonResponse({
          data: { session_id: 'ses_stale', state: 'running', terminal: { status: 'none' }, terminal_confirmed: false }
        })
      }
      throw new Error(`unexpected fetch in test: ${url}`)
    })
  }

  it('A1 复用被中断会话：陈旧 terminal(seq=baseline) 不结算新回合；本回合 completed 才 resolve', async () => {
    const mod = await loadModule({ EUREKA_TURN_WATCHDOG_IDLE_MS: '60000' })
    const service = new mod.default()
    mod.startStopBusyMirror()

    const sid = 'ses_stale_reuse_a1'
    const cherryId = 'cherry_stale_reuse_a1'
    const priorEventId = 'evt_prior_interrupted_100'

    // 播种上一回合终态（busy-mirror tap 常驻；无 turn listener）→ 建立 lastTerminalSeq[sid]=100。
    dispatchEvent(mod, terminalEvent(sid, 100, 'interrupted', priorEventId))
    // 器械自检：观测动作确实发生（基线已种）。
    expect(mod.__getKernelBusyMirrorSnapshotForTest().lastTerminalSeq[sid]).toBe(100)

    const sse = createControlledSse()
    installSseOnly(sse)
    const turn = subscribe(service, sid, cherryId)
    try {
      // 等 SSE 建连，确保后续 push 真实进入 turn listener（避免"未观测"假 pending）。
      await mod.globalEventStream.waitUntilConnected(4000)

      // 阶段 A：核重放上一回合陈旧 terminal（同 seq、同 event id、reason=interrupted）。
      // 契约：不得结算新回合（应保持 pending）。修复前 → 'rejected'（RED）。
      const phaseA = await pushFor(sse, terminalEvent(sid, 100, 'interrupted', priorEventId), turn.promise, 700)
      expect(phaseA).toBe('pending')

      // 阶段 B：本回合自身终态（seq=101 严格大于基线，reason=completed）→ 必须 resolve。
      const phaseB = await pushFor(sse, terminalEvent(sid, 101, 'completed', 'evt_new_completed_101'), turn.promise, 900)
      expect(phaseB).toBe('settled')
    } finally {
      turn.unsubscribe()
    }
  }, 20_000)

  it('A2 全新会话（无基线）：真·interrupted 终态仍必须 reject（失败关闭不被放宽）', async () => {
    const mod = await loadModule({ EUREKA_TURN_WATCHDOG_IDLE_MS: '60000' })
    const service = new mod.default()
    mod.startStopBusyMirror()

    const sid = 'ses_fresh_interrupted_a2'
    // 无先验终态 ⇒ baseline 不可得（自检）。
    expect(mod.__getKernelBusyMirrorSnapshotForTest().lastTerminalSeq[sid]).toBeUndefined()

    const sse = createControlledSse()
    installSseOnly(sse)
    const turn = subscribe(service, sid, 'cherry_fresh_interrupted_a2')
    try {
      await mod.globalEventStream.waitUntilConnected(4000)
      let captured: unknown = null
      turn.promise.catch((e: unknown) => {
        captured = e
      })
      const outcome = await pushFor(sse, terminalEvent(sid, 1, 'interrupted', 'evt_fresh_int_1'), turn.promise, 900)
      expect(outcome).toBe('rejected')
      expect(String((captured as Error)?.message)).toMatch(/中断|interrupted/)
    } finally {
      turn.unsubscribe()
    }
  }, 20_000)

  it('A3 全新会话（无基线）：completed 终态正常 resolve（不误伤）', async () => {
    const mod = await loadModule({ EUREKA_TURN_WATCHDOG_IDLE_MS: '60000' })
    const service = new mod.default()
    mod.startStopBusyMirror()

    const sid = 'ses_fresh_completed_a3'
    const sse = createControlledSse()
    installSseOnly(sse)
    const turn = subscribe(service, sid, 'cherry_fresh_completed_a3')
    try {
      await mod.globalEventStream.waitUntilConnected(4000)
      const outcome = await pushFor(sse, terminalEvent(sid, 1, 'completed', 'evt_fresh_ok_1'), turn.promise, 900)
      expect(outcome).toBe('settled')
    } finally {
      turn.unsubscribe()
    }
  }, 20_000)
})
