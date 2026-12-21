// D3 / W4-02（2026-11-26）：看门狗证据源由「重放 GET /api/session/:id/message」改为
// canonical `/state` 终态视图（GET /api/session/:id/state）。
//
// 变更档：.trae/documents/20261126_模块0_F702_D3看门狗证据源改canonical_state.md
// 判据（面 face-checklist §二 D3 / 父 topology §八 D3）：
//   m1 90s 零事件场景**不重放 /message**（请求计数=0）；主路径只 GET /state；
//   m2 证据源（/state）不可用 → **失败关闭**（settleReject），即使旧 /message 有“假完成”
//      证据也不得静默放行（不重放 /message）；
//   m3 canonical 终态**只读消费**：确认 terminal ⇒ completed、running/pending ⇒ busy
//      （不改写终态语义），仅 GET 无写。
//
// 红先证两跑（rules-MDLT §五）：对**改前源码**（重放 /message）m1/m2/m3 必红（测试反事实：
//   改前 /message 被命中 ⇒ messageFetches>0 且 stateFetches=0）；改后全绿。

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

async function waitFor(pred: () => boolean, timeoutMs: number): Promise<boolean> {
  const t0 = Date.now()
  while (Date.now() - t0 < timeoutMs) {
    if (pred()) return true
    await new Promise((r) => setTimeout(r, 15))
  }
  return pred()
}

async function settleOutcome(
  p: Promise<unknown>,
  timeoutMs: number
): Promise<'settled' | 'rejected' | 'pending'> {
  return Promise.race([
    p.then(() => 'settled' as const, () => 'rejected' as const),
    new Promise<'pending'>((r) => setTimeout(() => r('pending'), timeoutMs))
  ])
}

const isState = (url: string) => /\/api\/session\/[^/]+\/state$/.test(url)
const isMessage = (url: string) => /\/api\/session\/[^/]+\/message$/.test(url)

type TurnHandle = { promise: Promise<void>; unsubscribe: () => void }
function subscribe(
  service: unknown,
  sid: string,
  cherryId: string,
  chunks: Array<Record<string, any>> = []
): TurnHandle {
  const calls = service as unknown as {
    subscribeTurn: (s: string, ac: AbortController, emit: (c: unknown) => void, session: unknown) => TurnHandle
  }
  return calls.subscribeTurn(sid, new AbortController(), (c) => chunks.push(c as Record<string, any>), makeSession(cherryId))
}

function isRootPacingEscalation(chunks: Array<Record<string, any>>): boolean {
  return chunks.some(
    (c) =>
      c?.type === 'eureka-u6-signal' &&
      c?.signal?.payload?.kind === 'root_pacing' &&
      typeof c?.signal?.payload?.content === 'string'
  )
}

describe('D3 m1：90s 零事件场景不重放 /message（改走 canonical /state）', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
  })
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('零事件窗口触发看门狗 → 只 GET /state（running 重臂），/message 请求计数=0', async () => {
    const mod = await loadModule({ EUREKA_TURN_WATCHDOG_IDLE_MS: '100', EUREKA_TURN_RECONCILE_TIMEOUT_MS: '500' })
    const service = new mod.default()
    const sse = createControlledSse()
    let stateFetches = 0
    let messageFetches = 0
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      if (url.endsWith('/api/event')) return sse.response
      if (isState(url)) {
        stateFetches += 1
        return jsonResponse({
          data: { session_id: 'ses-d3m1', state: 'running', terminal: { status: 'none' }, terminal_confirmed: false }
        })
      }
      if (isMessage(url)) {
        messageFetches += 1
        return jsonResponse({
          data: [
            {
              id: 'm-a',
              type: 'assistant',
              time: { created: Date.now(), completed: Date.now() },
              content: [{ type: 'text', text: 'done' }]
            }
          ]
        })
      }
      throw new Error(`unexpected fetch in test: ${url}`)
    })

    const turn = subscribe(service, 'ses-d3m1', 'cherry-d3m1')
    try {
      // 器械自检：canonical 对账确实发生（观测动作发生性）
      expect(await waitFor(() => stateFetches >= 1, 1500), 'canonical /state 对账应发生').toBe(true)
      // m1 关键判据：主路径不重放 /message
      expect(messageFetches, '/message 请求计数必须为 0（不重放）').toBe(0)
    } finally {
      turn.unsubscribe()
    }
  }, 15_000)
})

describe('D3 m2（P3 更新）：证据源不可用 = 不可观测 ⇒ 升级 + 继续等，不静默放行也不杀', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
  })
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('/state 不可达 ⇒ 不静默放行、不重放 /message、升级 root_pacing 且 pending（P3：不可观测≠死）', async () => {
    const mod = await loadModule({
      EUREKA_TURN_WATCHDOG_IDLE_MS: '60',
      EUREKA_TURN_RECONCILE_TIMEOUT_MS: '500',
      EUREKA_TURN_WATCHDOG_RETRY_BASE_MS: '20',
      EUREKA_TURN_WATCHDOG_ESCALATE_MIN_INTERVAL_MS: '0'
    })
    const service = new mod.default()
    const sse = createControlledSse()
    let stateFetches = 0
    let messageFetches = 0
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      if (url.endsWith('/api/event')) return sse.response
      if (isState(url)) {
        stateFetches += 1
        throw new Error('connect ECONNREFUSED 127.0.0.1:8770')
      }
      if (isMessage(url)) {
        messageFetches += 1
        // 旧证据源会据此判 completed；D3 不得回退重放它以“静默放行”
        return jsonResponse({
          data: [
            {
              id: 'm-a',
              type: 'assistant',
              time: { created: Date.now(), completed: Date.now() },
              content: [{ type: 'text', text: 'done' }]
            }
          ]
        })
      }
      throw new Error(`unexpected fetch in test: ${url}`)
    })
    const chunks: Array<Record<string, any>> = []
    const turn = subscribe(service, 'ses-d3m2', 'cherry-d3m2', chunks)
    try {
      // P3（2026-12-12）：不可观测 → 升级人类信号 + 继续等（旧「3 次后退 reject」被人指令删除）。
      expect(
        await waitFor(() => isRootPacingEscalation(chunks), 4000),
        '不可观测必须升级（root_pacing），既不静默放行也不杀'
      ).toBe(true)
      // 仍不得静默 resolved（不得把不可观测当完成）
      expect(await settleOutcome(turn.promise, 250), 'P3：不得静默 resolved，也不得 reject 杀').toBe('pending')
      expect(messageFetches, '不得回退重放 /message').toBe(0)
      expect(stateFetches, '有限重试确实发生（器械自检）').toBeGreaterThanOrEqual(3)
    } finally {
      turn.unsubscribe()
    }
  }, 15_000)
})

describe('D3 m3：canonical 终态只读消费（不改写语义）', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
  })
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('confirmed terminal ⇒ completed；running/pending ⇒ busy；仅 GET、零 /message', async () => {
    const mod = await loadModule()
    const service = new mod.default()
    const calls = service as unknown as { reconcileTurnState: (s: string, t: number) => Promise<string> }
    let stateFetches = 0
    let messageFetches = 0
    const methods: string[] = []

    const install = (data: Record<string, unknown>): void => {
      stateFetches = 0
      messageFetches = 0
      methods.length = 0
      vi.restoreAllMocks()
      vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
        const url = String(input)
        methods.push(String(init?.method ?? 'GET'))
        if (isState(url)) {
          stateFetches += 1
          return jsonResponse({ data: { session_id: 'ses-d3m3', ...data } })
        }
        if (isMessage(url)) {
          messageFetches += 1
          return jsonResponse({ data: [] })
        }
        throw new Error(`unexpected fetch in test: ${url}`)
      })
    }

    // ① 确认终态 ⇒ completed（只读消费 confirmed terminal，不改写成别的）
    install({
      state: 'terminal',
      terminal: { status: 'confirmed', confirmed: true, confirmed_at: new Date().toISOString() },
      terminal_confirmed: true
    })
    await expect(calls.reconcileTurnState('ses-d3m3', Date.now() - 5_000)).resolves.toBe('completed')
    expect(stateFetches, '证据源 = /state').toBe(1)
    expect(messageFetches, '不重放 /message').toBe(0)
    expect(methods.every((m) => m === 'GET'), '仅只读 GET（无写）').toBe(true)

    // ② 未确认（running/pending）⇒ busy，不得把 pending 硬写成 completed
    install({ state: 'running', terminal: { status: 'pending' }, terminal_confirmed: false })
    await expect(calls.reconcileTurnState('ses-d3m3', Date.now() - 5_000)).resolves.toBe('busy')
    expect(stateFetches).toBe(1)
    expect(messageFetches).toBe(0)
  })
})
