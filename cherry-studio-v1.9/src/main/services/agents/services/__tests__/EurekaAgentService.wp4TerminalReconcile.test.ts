// WP4（2026-12-09）：主进程看门狗终态对账鲁棒性 + failed 语义。
// 变更档：.trae/documents/20261209_模块8_终态对账鲁棒与failed语义.md
//
// 红先证（rules-MDLT 定义）：
//   - failed terminal（terminal_confirmed=true, terminal.reason=failed）：
//     * 反事实「修复前」映射（只判 terminal_confirmed ⇒ completed）会 resolve（RED）；
//       本文件 `legacyReconcileCounterfactual` 用例机械复现该旧判据 → 证明判据非恒真。
//     * 修复后 reconcileTurnState 返回 'failed'，看门狗 settleReject（GREEN）。
//   - 已知 busy + 连续 unreachable：修复前 3 次即误杀；修复后按已知 busy 更长有界退避，
//     观测到 >3 次不可达才对账关闭（GREEN）。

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

type ReconcileHandle = {
  reconcileTurnState: (
    s: string,
    t: number,
    detail?: { failedMessage?: string }
  ) => Promise<string>
}

function makeReconciler(service: unknown): ReconcileHandle {
  return service as ReconcileHandle
}

/** 修复前的旧判据（仅 terminal_confirmed ⇒ completed），用于机械复现 RED。 */
function legacyReconcileCounterfactual(view: {
  state: string
  terminal_confirmed: boolean
  terminal: { status?: string } | null
}): 'completed' | 'busy' | 'stalled' | 'unreachable' {
  const terminalStatus = view.terminal && typeof view.terminal.status === 'string' ? view.terminal.status : 'none'
  const terminalConfirmed = view.terminal_confirmed === true && terminalStatus === 'confirmed'
  if (view.state === 'terminal') return terminalConfirmed ? 'completed' : 'busy'
  if (view.state === 'running' || view.state === 'stopping') return 'busy'
  if (view.state === 'idle') return terminalConfirmed ? 'completed' : 'stalled'
  return 'busy'
}

describe('WP4 failed 语义（reconcileTurnState 直接对账）', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
  })
  afterEach(() => {
    vi.restoreAllMocks()
  })

  function installState(handler: () => Response) {
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      if (isState(url)) return handler()
      throw new Error(`unexpected fetch in test: ${url}`)
    })
  }

  it('RED 反事实：旧判据把 failed terminal 当 completed（证明判据非恒真）', () => {
    const view = {
      state: 'terminal',
      terminal_confirmed: true,
      terminal: { status: 'confirmed', reason: 'failed' }
    }
    // 修复前的映射 ⇒ completed（这就是缺陷：失败被吞成成功）。
    expect(legacyReconcileCounterfactual(view)).toBe('completed')
  })

  it('GREEN：failed terminal ⇒ reconcile 返回 failed 且带语义化文案', async () => {
    const mod = await loadModule()
    const service = new mod.default()
    installState(
      () =>
        jsonResponse({
          data: {
            session_id: 'ses-wp4-failed',
            state: 'terminal',
            terminal: { status: 'confirmed', confirmed: true, reason: 'failed' },
            terminal_confirmed: true
          }
        })
    )
    const detail: { failedMessage?: string } = {}
    const outcome = await makeReconciler(service).reconcileTurnState('ses-wp4-failed', Date.now(), detail)
    expect(outcome).toBe('failed')
    expect(detail.failedMessage).toMatch(/失败|failed/)
  })

  it('GREEN：failed + error_code=model_credential_missing ⇒ 文案映射到凭证/API Key', async () => {
    const mod = await loadModule()
    const service = new mod.default()
    installState(
      () =>
        jsonResponse({
          data: {
            session_id: 'ses-wp4-code',
            state: 'terminal',
            terminal: { status: 'confirmed', confirmed: true, reason: 'failed', error_code: 'model_credential_missing' },
            terminal_confirmed: true
          }
        })
    )
    const detail: { failedMessage?: string } = {}
    const outcome = await makeReconciler(service).reconcileTurnState('ses-wp4-code', Date.now(), detail)
    expect(outcome).toBe('failed')
    expect(detail.failedMessage).toMatch(/API Key|凭证/)
  })

  it('GREEN：completed terminal ⇒ completed（不误伤正常完成）', async () => {
    const mod = await loadModule()
    const service = new mod.default()
    installState(
      () =>
        jsonResponse({
          data: {
            session_id: 'ses-wp4-ok',
            state: 'terminal',
            terminal: { status: 'confirmed', confirmed: true, reason: 'completed' },
            terminal_confirmed: true
          }
        })
    )
    const outcome = await makeReconciler(service).reconcileTurnState('ses-wp4-ok', Date.now())
    expect(outcome).toBe('completed')
  })

  it('GREEN：interrupted terminal ⇒ failed（不擅自当成功）', async () => {
    const mod = await loadModule()
    const service = new mod.default()
    installState(
      () =>
        jsonResponse({
          data: {
            session_id: 'ses-wp4-int',
            state: 'terminal',
            terminal: { status: 'confirmed', confirmed: true, reason: 'interrupted' },
            terminal_confirmed: true
          }
        })
    )
    const outcome = await makeReconciler(service).reconcileTurnState('ses-wp4-int', Date.now())
    expect(outcome).toBe('failed')
  })

  it('GREEN：HTTP 404（会话不存在）⇒ stalled 明确失败语义', async () => {
    const mod = await loadModule()
    const service = new mod.default()
    installState(() => {
      throw new Error('Kernel returned HTTP 404 for /api/session/ses-gone/state: not found')
    })
    const outcome = await makeReconciler(service).reconcileTurnState('ses-gone', Date.now())
    expect(outcome).toBe('stalled')
  })

  it('GREEN：5xx（桥不可用）仍归 unreachable（不误判会话不存在）', async () => {
    const mod = await loadModule()
    const service = new mod.default()
    installState(() => {
      throw new Error('Kernel returned HTTP 503 for /api/session/ses-503/state: unavailable')
    })
    const outcome = await makeReconciler(service).reconcileTurnState('ses-503', Date.now())
    expect(outcome).toBe('unreachable')
  })
})

type TurnHandle = { promise: Promise<void>; unsubscribe: () => void }
function subscribe(service: unknown, sid: string, cherryId: string): TurnHandle {
  const calls = service as unknown as {
    subscribeTurn: (s: string, ac: AbortController, emit: (c: unknown) => void, session: unknown) => TurnHandle
  }
  return calls.subscribeTurn(sid, new AbortController(), () => {}, makeSession(cherryId))
}

async function settleOutcome(p: Promise<unknown>, timeoutMs: number): Promise<'settled' | 'rejected' | 'pending'> {
  return Promise.race([
    p.then(() => 'settled' as const, () => 'rejected' as const),
    new Promise<'pending'>((r) => setTimeout(() => r('pending'), timeoutMs))
  ])
}

describe('WP4 看门狗终态收敛（subscribeTurn 端到端）', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
  })
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('failed terminal ⇒ turn reject（不 resolve 成功），错误文案语义化', async () => {
    const mod = await loadModule({
      EUREKA_TURN_WATCHDOG_IDLE_MS: '60',
      EUREKA_TURN_RECONCILE_TIMEOUT_MS: '500'
    })
    const service = new mod.default()
    const sse = createControlledSse()
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      if (url.endsWith('/api/event')) return sse.response
      if (isState(url)) {
        return jsonResponse({
          data: {
            session_id: 'ses-wp4-e2e',
            state: 'terminal',
            terminal: { status: 'confirmed', confirmed: true, reason: 'failed' },
            terminal_confirmed: true
          }
        })
      }
      throw new Error(`unexpected fetch in test: ${url}`)
    })

    const turn = subscribe(service, 'ses-wp4-e2e', 'cherry-wp4-e2e')
    try {
      let captured: unknown = null
      turn.promise.catch((e: unknown) => {
        captured = e
      })
      const outcome = await settleOutcome(turn.promise, 4000)
      expect(outcome).toBe('rejected')
      expect(String((captured as Error)?.message)).toMatch(/失败|failed/)
    } finally {
      turn.unsubscribe()
    }
  }, 15_000)

  it('known-busy + 连续 unreachable ⇒ 不被 3 次误杀；P3：达到上限升级并继续等（不 fail-close 杀）', async () => {
    const mod = await loadModule({
      EUREKA_TURN_WATCHDOG_IDLE_MS: '40',
      EUREKA_TURN_RECONCILE_TIMEOUT_MS: '500',
      EUREKA_TURN_WATCHDOG_RETRY_BASE_MS: '10',
      EUREKA_TURN_WATCHDOG_KNOWN_BUSY_MAX_RETRIES: '4',
      EUREKA_TURN_WATCHDOG_KNOWN_BUSY_RETRY_BASE_MS: '10',
      EUREKA_TURN_WATCHDOG_ESCALATE_MIN_INTERVAL_MS: '0'
    })
    const service = new mod.default()
    const sse = createControlledSse()
    let stateFetches = 0
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      if (url.endsWith('/api/event')) return sse.response
      if (isState(url)) {
        stateFetches += 1
        // 首个对账：核侧 running（已知 busy）；其后桥不可达。
        if (stateFetches === 1) {
          return jsonResponse({
            data: {
              session_id: 'ses-wp4-knownbusy',
              state: 'running',
              terminal: { status: 'none' },
              terminal_confirmed: false
            }
          })
        }
        throw new Error('Kernel returned HTTP 503 for /api/session/ses-wp4-knownbusy/state: unavailable')
      }
      throw new Error(`unexpected fetch in test: ${url}`)
    })

    const turn = subscribe(service, 'ses-wp4-knownbusy', 'cherry-wp4-knownbusy')
    try {
      // 1 次 busy + 4 次不可达（known-busy max=4）⇒ ≥5；P3：达到上限升级 + 继续等，不再 kill。
      const t0 = Date.now()
      while (Date.now() - t0 < 2000 && stateFetches < 5) await new Promise((r) => setTimeout(r, 15))
      expect(stateFetches).toBeGreaterThanOrEqual(5)
      expect(await settleOutcome(turn.promise, 250), 'P3：不可观测不得 fail-close').toBe('pending')
    } finally {
      turn.unsubscribe()
    }
  }, 15_000)

  it('从未 busy 的瞬时不可达 ⇒ P3：升级并继续等（不再有限 3 次失败关闭）', async () => {
    const mod = await loadModule({
      EUREKA_TURN_WATCHDOG_IDLE_MS: '40',
      EUREKA_TURN_RECONCILE_TIMEOUT_MS: '500',
      EUREKA_TURN_WATCHDOG_RETRY_BASE_MS: '10',
      EUREKA_TURN_WATCHDOG_ESCALATE_MIN_INTERVAL_MS: '0'
    })
    const service = new mod.default()
    const sse = createControlledSse()
    let stateFetches = 0
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      if (url.endsWith('/api/event')) return sse.response
      if (isState(url)) {
        stateFetches += 1
        throw new Error('Kernel returned HTTP 503 for /api/session/ses-wp4-plain/state: unavailable')
      }
      throw new Error(`unexpected fetch in test: ${url}`)
    })

    const turn = subscribe(service, 'ses-wp4-plain', 'cherry-wp4-plain')
    try {
      const t0 = Date.now()
      while (Date.now() - t0 < 2000 && stateFetches < 3) await new Promise((r) => setTimeout(r, 15))
      expect(stateFetches).toBeGreaterThanOrEqual(3)
      expect(await settleOutcome(turn.promise, 250), 'P3：不可观测 ≠ 死，不 fail-close').toBe('pending')
    } finally {
      turn.unsubscribe()
    }
  }, 15_000)
})

// ---------------------------------------------------------------------------
// WP4 补修：durable 事件路径（subscribeTurn 的 isTurnComplete 分支）
// 事故终态 session.terminal { reason:'failed', error_code:null } 经 WP1 适配器合成为
// error_code:'TX_UNAVAILABLE'；mapKernelTerminalFailure 不映射它 ⇒ 事件路径必须按 reason /
// error_code 自行 reject，不得 finish + settleResolve 假成功。
// ---------------------------------------------------------------------------

/** 核原生 durable `session.terminal`（V2 envelope：字段在 data 内 + 顶层回退）。 */
function durableTerminalEvent(
  sid: string,
  seq: number,
  reason: string,
  errorCode?: string
): Record<string, unknown> {
  return {
    id: `evt_terminal_${sid}_${seq}`,
    type: 'session.terminal',
    sessionID: sid,
    seq,
    terminal_seq: seq,
    terminal_reason: reason,
    ...(errorCode ? { error_code: errorCode } : {}),
    data: {
      sessionID: sid,
      seq,
      terminal_seq: seq,
      terminal_reason: reason,
      ...(errorCode ? { error_code: errorCode } : {})
    }
  }
}

/** 有界重复推送 terminal 事件直到 turn settle（避免 SSE 订阅握手竞态导致丢帧）。 */
async function driveTerminalUntilSettled(
  sse: { push: (e: Record<string, unknown>) => void },
  event: Record<string, unknown>,
  promise: Promise<void>,
  timeoutMs = 4000
): Promise<'settled' | 'rejected' | 'pending'> {
  const started = Date.now()
  let outcome: 'settled' | 'rejected' | 'pending' = 'pending'
  while (Date.now() - started < timeoutMs) {
    sse.push(event)
    outcome = await Promise.race([
      promise.then(() => 'settled' as const, () => 'rejected' as const),
      new Promise<'pending'>((r) => setTimeout(() => r('pending'), 60))
    ])
    if (outcome !== 'pending') return outcome
  }
  return outcome
}

describe('WP4 durable 事件路径 failed 语义（subscribeTurn / isTurnComplete）', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
  })
  afterEach(() => {
    vi.restoreAllMocks()
  })

  function installSseOnly(sse: { response: Response }) {
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      if (url.endsWith('/api/event')) return sse.response
      // 事件路径不应触发对账；若触发则视为异常（返回 running 避免干扰）
      if (isState(url)) {
        return jsonResponse({
          data: { session_id: 'ses-wp4-event', state: 'running', terminal: { status: 'none' }, terminal_confirmed: false }
        })
      }
      throw new Error(`unexpected fetch in test: ${url}`)
    })
  }

  it('GREEN（wave-1 契约更新）：TX_UNAVAILABLE 现映射为可行动文案（旧行为返回 null → 会误 resolve）', async () => {
    const { mapKernelTerminalFailure } = await import('../kernelCredentialErrors')
    // 旧判据（缺陷，已被 wave-1 根修取代）：只映射 model_credential_missing，TX_UNAVAILABLE
    // 返回 null → 事件路径不 reject 而误 resolve，并回落到「检查 API Key」泛化文案。
    // wave-1 后：TX_UNAVAILABLE 映射为非空可行动文案（含原码），下游正确 reject。
    // 此为缺陷修复的必然连带更新（popper-sword Guardrail ⑥），非放宽断言。
    const txUnavailable = mapKernelTerminalFailure('TX_UNAVAILABLE')
    expect(txUnavailable).not.toBeNull()
    expect(txUnavailable).toContain('TX_UNAVAILABLE')
    expect(mapKernelTerminalFailure('model_credential_missing')).not.toBeNull()
  })

  it('GREEN：session.terminal reason=failed,error_code=TX_UNAVAILABLE ⇒ turn reject', async () => {
    const mod = await loadModule({ EUREKA_TURN_WATCHDOG_IDLE_MS: '60000' })
    const service = new mod.default()
    const sse = createControlledSse()
    installSseOnly(sse)
    const turn = subscribe(service, 'ses-wp4-event', 'cherry-wp4-event')
    try {
      let captured: unknown = null
      turn.promise.catch((e: unknown) => {
        captured = e
      })
      const outcome = await driveTerminalUntilSettled(
        sse,
        durableTerminalEvent('ses-wp4-event', 1, 'failed', 'TX_UNAVAILABLE'),
        turn.promise
      )
      expect(outcome).toBe('rejected')
      expect(String((captured as Error)?.message)).toMatch(/失败|failed/)
    } finally {
      turn.unsubscribe()
    }
  }, 15_000)

  it('GREEN：session.terminal reason=interrupted ⇒ turn reject（不按成功结算）', async () => {
    const mod = await loadModule({ EUREKA_TURN_WATCHDOG_IDLE_MS: '60000' })
    const service = new mod.default()
    const sse = createControlledSse()
    installSseOnly(sse)
    const turn = subscribe(service, 'ses-wp4-int-event', 'cherry-wp4-int-event')
    try {
      let captured: unknown = null
      turn.promise.catch((e: unknown) => {
        captured = e
      })
      const outcome = await driveTerminalUntilSettled(
        sse,
        durableTerminalEvent('ses-wp4-int-event', 1, 'interrupted'),
        turn.promise
      )
      expect(outcome).toBe('rejected')
      expect(String((captured as Error)?.message)).toMatch(/中断|interrupted/)
    } finally {
      turn.unsubscribe()
    }
  }, 15_000)

  it('GREEN：session.terminal reason=completed ⇒ turn resolve（不误伤正常完成）', async () => {
    const mod = await loadModule({ EUREKA_TURN_WATCHDOG_IDLE_MS: '60000' })
    const service = new mod.default()
    const sse = createControlledSse()
    installSseOnly(sse)
    const turn = subscribe(service, 'ses-wp4-ok-event', 'cherry-wp4-ok-event')
    try {
      const outcome = await driveTerminalUntilSettled(
        sse,
        durableTerminalEvent('ses-wp4-ok-event', 1, 'completed'),
        turn.promise
      )
      expect(outcome).toBe('settled')
    } finally {
      turn.unsubscribe()
    }
  }, 15_000)
})

// ---------------------------------------------------------------------------
// 上下文溢出 GUI 提示（CONTRACT B4 · 2026-12-18 叶 G）
// 口径：error_code=model_context_overflow 或 error_details.category=context_overflow
//   → 用户可行动文案（含原码 model_context_overflow）；其它 failed / interrupted 不回归。
// 红先证：新增用例在实现前跑 RED（旧路径只给通用「请重试」文案）；实现后 GREEN。
// ---------------------------------------------------------------------------

const CONTEXT_OVERFLOW_ACTIONABLE = '上下文已超出模型上限'
const CONTEXT_OVERFLOW_ACTION_HINT = '请压缩上下文或新建会话'

function terminalEventWithDetails(
  sid: string,
  seq: number,
  reason: string,
  errorCode: string | undefined,
  errorDetails: Record<string, unknown>
): Record<string, unknown> {
  const base = durableTerminalEvent(sid, seq, reason, errorCode)
  const data = base.data as Record<string, unknown>
  return { ...base, data: { ...data, error_details: errorDetails } }
}

function compatIdleTerminalWithDetails(
  sid: string,
  seq: number,
  reason: string,
  errorCode: string | undefined,
  errorDetails: Record<string, unknown>
): Record<string, unknown> {
  return {
    id: `evt_idle_terminal_${sid}_${seq}`,
    type: 'session.idle',
    sessionID: sid,
    seq,
    data: {
      sessionID: sid,
      seq,
      terminal: {
        reason,
        ...(errorCode ? { error_code: errorCode } : {}),
        error_details: errorDetails
      }
    }
  }
}

describe('CONTRACT B4 上下文溢出 GUI 提示（2026-12-18 叶 G）', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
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
          data: {
            session_id: 'ses-ctx-event',
            state: 'running',
            terminal: { status: 'none' },
            terminal_confirmed: false
          }
        })
      }
      throw new Error(`unexpected fetch in test: ${url}`)
    })
  }

  it('RED 反事实：修复前通用 model_* 文案（「请重试」）不含上下文超限可行动语义 —— 判据有区分力（含 /state 仅 error_code 无 details 路径）', async () => {
    // 修复前实际路径（事件路径 mapped 与 /state reconcile/lookup 无 details 路径均如此）：
    // mapKernelTerminalFailure('model_context_overflow') 落通用 model_* 兜底。
    const { mapKernelTerminalFailure, describeKernelTerminalFailure } = await import('../kernelCredentialErrors')
    const preFixMessage =
      mapKernelTerminalFailure('model_context_overflow') ?? describeKernelTerminalFailure('model_context_overflow')
    expect(preFixMessage).toContain('请重试')
    expect(preFixMessage).not.toContain(CONTEXT_OVERFLOW_ACTIONABLE)
    expect(preFixMessage).not.toContain(CONTEXT_OVERFLOW_ACTION_HINT)
  })

  it('GREEN：session.terminal failed + model_context_overflow + error_details.category=context_overflow ⇒ 可行动文案含原码且保留 .code', async () => {
    const mod = await loadModule({ EUREKA_TURN_WATCHDOG_IDLE_MS: '60000' })
    const service = new mod.default()
    const sse = createControlledSse()
    installSseOnly(sse)
    const turn = subscribe(service, 'ses-ctx-event', 'cherry-ctx-event')
    try {
      let captured: unknown = null
      turn.promise.catch((e: unknown) => {
        captured = e
      })
      const outcome = await driveTerminalUntilSettled(
        sse,
        terminalEventWithDetails('ses-ctx-event', 1, 'failed', 'model_context_overflow', {
          category: 'context_overflow',
          message: 'maximum context length exceeded',
          prompt_tokens: 1234,
          limit_context: 1000,
          http_status: 400
        }),
        turn.promise
      )
      expect(outcome).toBe('rejected')
      const err = captured as Error & { code?: string }
      expect(err?.message).toContain(CONTEXT_OVERFLOW_ACTIONABLE)
      expect(err?.message).toContain(CONTEXT_OVERFLOW_ACTION_HINT)
      expect(err?.message).toContain('model_context_overflow')
      expect(err?.message).not.toContain('回合被中断')
      expect(err?.message).not.toMatch(/请重试/)
      expect(err?.message).toContain('1234')
      expect(err?.message).toContain('1000')
      expect(err?.code, 'kernelTerminalError 保留原码').toBe('model_context_overflow')
    } finally {
      turn.unsubscribe()
    }
  }, 15_000)

  it('GREEN：compat session.idle terminal payload（terminal.error_details.category）同样映射为可行动文案', async () => {
    const mod = await loadModule({ EUREKA_TURN_WATCHDOG_IDLE_MS: '60000' })
    const service = new mod.default()
    const sse = createControlledSse()
    installSseOnly(sse)
    const turn = subscribe(service, 'ses-ctx-compat', 'cherry-ctx-compat')
    try {
      let captured: unknown = null
      turn.promise.catch((e: unknown) => {
        captured = e
      })
      const outcome = await driveTerminalUntilSettled(
        sse,
        compatIdleTerminalWithDetails('ses-ctx-compat', 1, 'failed', 'model_context_overflow', {
          category: 'context_overflow',
          message: 'prompt is too long'
        }),
        turn.promise
      )
      expect(outcome).toBe('rejected')
      const err = captured as Error & { code?: string }
      expect(err?.message).toContain(CONTEXT_OVERFLOW_ACTIONABLE)
      expect(err?.message).toContain(CONTEXT_OVERFLOW_ACTION_HINT)
      expect(err?.message).toContain('model_context_overflow')
      expect(err?.message).not.toContain('回合被中断')
      expect(err?.code).toBe('model_context_overflow')
    } finally {
      turn.unsubscribe()
    }
  }, 15_000)

  it('GREEN：普通 failed（model_http_500）不回归 —— 不走上下文超限文案、保留原码映射', async () => {
    const mod = await loadModule({ EUREKA_TURN_WATCHDOG_IDLE_MS: '60000' })
    const service = new mod.default()
    const sse = createControlledSse()
    installSseOnly(sse)
    const turn = subscribe(service, 'ses-ctx-normal-fail', 'cherry-ctx-normal-fail')
    try {
      let captured: unknown = null
      turn.promise.catch((e: unknown) => {
        captured = e
      })
      const outcome = await driveTerminalUntilSettled(
        sse,
        terminalEventWithDetails('ses-ctx-normal-fail', 1, 'failed', 'model_http_500', {
          message: 'internal server error'
        }),
        turn.promise
      )
      expect(outcome).toBe('rejected')
      const err = captured as Error & { code?: string }
      expect(err?.message).toContain('model_http_500')
      expect(err?.message).not.toContain(CONTEXT_OVERFLOW_ACTIONABLE)
      expect(err?.code).toBe('model_http_500')
    } finally {
      turn.unsubscribe()
    }
  }, 15_000)

  it('GREEN：interrupted 不回归 —— 仍为中断语义、不被改写为上下文超限', async () => {
    const mod = await loadModule({ EUREKA_TURN_WATCHDOG_IDLE_MS: '60000' })
    const service = new mod.default()
    const sse = createControlledSse()
    installSseOnly(sse)
    const turn = subscribe(service, 'ses-ctx-interrupted', 'cherry-ctx-interrupted')
    try {
      let captured: unknown = null
      turn.promise.catch((e: unknown) => {
        captured = e
      })
      const outcome = await driveTerminalUntilSettled(
        sse,
        durableTerminalEvent('ses-ctx-interrupted', 1, 'interrupted'),
        turn.promise
      )
      expect(outcome).toBe('rejected')
      const err = captured as Error
      expect(err?.message).toMatch(/中断|interrupted/)
      expect(err?.message).not.toContain(CONTEXT_OVERFLOW_ACTIONABLE)
    } finally {
      turn.unsubscribe()
    }
  }, 15_000)

  it('GREEN：/state 对账（reconcileTurnState）真实桥整形仅 terminal.error_code=model_context_overflow（无 error_details）⇒ failedMessage 可行动文案含原码', async () => {
    // CONTRACT B4（2026-12-18 复核裁决）：public schema 严格视图不含 error_details；
    // 桥不得塞入 → 真实 /state 兜底只有 terminal.error_code / terminal_reason。
    const mod = await loadModule()
    const service = new mod.default()
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      if (isState(url)) {
        return jsonResponse({
          data: {
            session_id: 'ses-ctx-state',
            state: 'terminal',
            terminal: {
              status: 'confirmed',
              confirmed: true,
              reason: 'failed',
              error_code: 'model_context_overflow'
            },
            terminal_confirmed: true
          }
        })
      }
      throw new Error(`unexpected fetch in test: ${url}`)
    })
    const detail: { failedMessage?: string } = {}
    const outcome = await makeReconciler(service).reconcileTurnState('ses-ctx-state', Date.now(), detail)
    expect(outcome).toBe('failed')
    expect(String(detail.failedMessage)).toContain(CONTEXT_OVERFLOW_ACTIONABLE)
    expect(String(detail.failedMessage)).toContain(CONTEXT_OVERFLOW_ACTION_HINT)
    expect(String(detail.failedMessage)).toContain('model_context_overflow')
    expect(String(detail.failedMessage)).not.toMatch(/请重试/)
  })

  it('GREEN：lookupKernelTerminalFailure 超时兜底 /state 严格桥整形（仅 terminal.error_code=model_context_overflow；无顶层 terminal_error_code/terminal_reason/error_details）⇒ 可行动文案含原码', async () => {
    // strict session_state_view（无顶层 terminal_error_code/terminal_reason/error_details）：
    // 必须由 terminalErrorCodeOfState(view) 回落到 terminal.error_code 命中上下文溢出映射。
    const mod = await loadModule()
    const service = new mod.default()
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      if (isState(url)) {
        return jsonResponse({
          data: {
            session_id: 'ses-ctx-timeout',
            state: 'terminal',
            terminal: {
              status: 'confirmed',
              confirmed: true,
              reason: 'failed',
              error_code: 'model_context_overflow'
            },
            terminal_confirmed: true
          }
        })
      }
      throw new Error(`unexpected fetch in test: ${url}`)
    })
    const lookup = service as unknown as {
      lookupKernelTerminalFailure: (sid: string) => Promise<string | null>
    }
    const message = await lookup.lookupKernelTerminalFailure('ses-ctx-timeout')
    expect(message).not.toBeNull()
    expect(String(message)).toContain(CONTEXT_OVERFLOW_ACTIONABLE)
    expect(String(message)).toContain(CONTEXT_OVERFLOW_ACTION_HINT)
    expect(String(message)).toContain('model_context_overflow')
    expect(String(message)).not.toMatch(/请重试/)
  })
})

// ---------------------------------------------------------------------------
// GUI 超时兜底非溢出 failed 陈旧取值修正（2026-12-18）
// 缺陷：lookupKernelTerminalFailure 在上下文溢出判定之后仍读顶层 terminal_error_code /
//   terminal_reason；真实桥 strict /state 只有 terminal.error_code / terminal.reason（无顶层键）
//   ⇒ 非溢出 failed 返回 null（陈旧取值）。修复后改用 terminalErrorCodeOfState /
//   terminalReasonOfState（含顶层回退口径）。
// 红先证：本用例在修复前运行 RED（message=null），修复后 GREEN。
// ---------------------------------------------------------------------------

describe('GUI 超时兜底：非溢出 failed 陈旧取值修正（2026-12-18）', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
  })
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('RED→GREEN：lookupKernelTerminalFailure /state 严格桥整形（仅 terminal.reason=failed + terminal.error_code=model_http_500，无顶层键）⇒ 返回含原码的具体映射文案', async () => {
    const mod = await loadModule()
    const service = new mod.default()
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      if (isState(url)) {
        return jsonResponse({
          data: {
            session_id: 'ses-stale-timeout',
            state: 'terminal',
            terminal: {
              status: 'confirmed',
              confirmed: true,
              reason: 'failed',
              error_code: 'model_http_500'
            },
            terminal_confirmed: true
          }
        })
      }
      throw new Error(`unexpected fetch in test: ${url}`)
    })
    const lookup = service as unknown as {
      lookupKernelTerminalFailure: (sid: string) => Promise<string | null>
    }
    const message = await lookup.lookupKernelTerminalFailure('ses-stale-timeout')
    expect(message).not.toBeNull()
    expect(String(message)).toContain('model_http_500')
    expect(String(message)).toContain('HTTP 500')
  })
})

