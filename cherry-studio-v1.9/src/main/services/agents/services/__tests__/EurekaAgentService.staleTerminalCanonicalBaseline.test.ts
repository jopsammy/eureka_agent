// 2026-12-10 C 修复（H1）：baseline 未种（生产形态）→ 旧 terminal 不得秒杀复用新 run
//
// 缺口背景：`kernelBusyMirrorLastTerminalSeq` 仅当本进程经 GES tap 见过终态才有值。boot
// `/api/event` 历史回放未处理完即发新回合 / `EUREKA_STOP_BUSY_PUSH=off` / 终态本进程未投递
// （如 app 重启后前一会话已 interrupted）⇒ map 无值。若把 undefined 静默当“无旧终态”，
// 旧 `session.terminal` 仍秒杀复用新 run。
//
// 本文件走**生产入口 `invoke`（复用分支）**，不经 dispatch 直投播种：
//   复用分支 → runInvocation 订阅前从 canonical `GET /api/session/:id/state` 取最后终态 seq
//   （terminal.seq / terminal_seq，见 u0_http_bridge._bp3_state_terminal_problem / readmodel/query.py:226）。
//
// 红先证：修复前复用分支不取 canonical、subscribeTurn baseline=undefined ⇒ 旧 interrupted
//   terminal 立即 settleReject ⇒ 收到 error（RED）。修复后：旧 terminal 被基线守卫忽略（pending），
//   本回合 completed(seq>baseline) 才结算。
//
// 器械自检：复用（createCalls=0）+ canonical /state 实取（stateCalls≥1）+ 订阅建立（hasSubscribers）。

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  registerChildSession: vi.fn(),
  ensureReady: vi.fn()
}))

vi.mock('@main/apiServer/utils', () => ({
  getAvailableProviders: vi.fn(() => [])
}))

vi.mock('@main/services/OpenCodeKernelManager', () => ({
  openCodeKernelManager: { ensureReady: hoisted.ensureReady },
  buildKernelProviderConfig: vi.fn(() => ({ key: 'mock-provider', config: { models: {} } }))
}))

vi.mock('../SessionService', () => ({
  sessionService: {
    registerChildSession: hoisted.registerChildSession
  }
}))

type Mod = typeof import('../EurekaAgentService')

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

const jsonResponse = (body: unknown, status = 200): Response =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })

const makeSession = (id: string) => ({ id, agent_id: 'eureka' }) as never

async function waitFor(cond: () => boolean, windowMs = 3000, stepMs = 10): Promise<boolean> {
  const deadline = Date.now() + windowMs
  while (Date.now() < deadline) {
    if (cond()) return true
    await new Promise((r) => setTimeout(r, stepMs))
  }
  return cond()
}

async function loadService(env: Record<string, string> = {}): Promise<{ mod: Mod; service: InstanceType<Mod['default']> }> {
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
    return { mod, service: new mod.default() }
  } finally {
    for (const [k, v] of Object.entries(saved)) {
      if (v === undefined) delete process.env[k]
      else process.env[k] = v
    }
  }
}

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

/** 持续重推事件直到 predicate 成立或时长到期（规避 SSE 首帧握手竞态）。 */
async function pushUntil(
  sse: { push: (e: Record<string, unknown>) => void },
  event: Record<string, unknown>,
  predicate: () => boolean,
  durationMs: number
): Promise<boolean> {
  const started = Date.now()
  while (Date.now() - started < durationMs) {
    sse.push(event)
    await new Promise((r) => setTimeout(r, 50))
    if (predicate()) return true
  }
  return predicate()
}

interface RouterState {
  stateCalls: number
  createCalls: number
}

/** 复用分支生产路由：/agent 重绑 ok、/state 由 handler 决定、/prompt ok、create 不应被调。 */
function installReuseRouter(
  sse: { response: Response },
  onState: () => Response,
  sid: string
): RouterState {
  const state: RouterState = { stateCalls: 0, createCalls: 0 }
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    const url = String(input)
    const method = (init as RequestInit | undefined)?.method ?? 'GET'
    if (url.endsWith('/api/event')) return sse.response
    if (new RegExp(`/api/session/${sid}/state$`).test(url)) {
      state.stateCalls += 1
      return onState()
    }
    if (new RegExp(`/api/session/${sid}/agent$`).test(url) && method === 'POST') return jsonResponse({})
    if (new RegExp(`/api/session/${sid}/prompt$`).test(url) && method === 'POST') return jsonResponse({})
    if (url.endsWith('/api/session') && method === 'POST') {
      state.createCalls += 1
      return jsonResponse({ data: { id: 'ses_unexpected_create' } })
    }
    if (url.includes('127.0.0.1:7777')) return jsonResponse({})
    if (/127\.0\.0\.1:4096\/session\/[^/]+$/.test(url)) return jsonResponse({ data: { id: 'mirrored' } })
    throw new Error(`unexpected fetch in test: ${url}`)
  })
  return state
}

describe('2026-12-10 C：复用分支 canonical 基线（生产形态，非 dispatch 播种）', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
    delete process.env.EUREKA_SUBAGENT_DELEGATION
  })
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('C1 复用 + map 空：canonical 旧终态(seq=100) 不秒杀；本回合 completed(seq=101) 才结算', async () => {
    const sid = 'ses_reuse_c1'
    const { mod, service } = await loadService({ EUREKA_TURN_WATCHDOG_IDLE_MS: '60000' })
    vi.spyOn(mod.sessionRelay, 'startChildStreamBridge').mockImplementation(() => undefined)
    const sse = createControlledSse()
    const router = installReuseRouter(
      sse,
      () =>
        jsonResponse({
          data: {
            session_id: sid,
            state: 'terminal',
            terminal: { status: 'confirmed', confirmed: true, reason: 'interrupted', seq: 100 },
            terminal_confirmed: true,
            terminal_reason: 'interrupted',
            terminal_seq: 100
          }
        }),
      sid
    )

    const events: Array<{ type?: string; error?: unknown }> = []
    const stream = await service.invoke('hi', makeSession('cherry-c1'), new AbortController(), sid)
    stream.on('data', (e: { type?: string; error?: unknown }) => events.push(e))

    // 器械自检：复用（未新建）+ 订阅建立（SSE 通路就绪）。
    expect(await waitFor(() => mod.globalEventStream.hasSubscribers(sid))).toBe(true)
    expect(router.createCalls).toBe(0)

    // 阶段 A：核重放上一回合旧 interrupted terminal(seq=100)。契约：不得秒杀（保持 pending）。
    const stale = terminalEvent(sid, 100, 'interrupted', 'evt_old_int_100')
    await pushUntil(sse, stale, () => events.some((e) => e.type === 'error' || e.type === 'complete'), 700)
    expect(events.some((e) => e.type === 'error')).toBe(false) // 改前 RED：error(interrupted)（缺口秒杀）
    expect(events.some((e) => e.type === 'complete')).toBe(false)

    // 阶段 B：本回合自身终态 completed(seq=101 严格大于基线) ⇒ 结算。
    const done = terminalEvent(sid, 101, 'completed', 'evt_new_completed_101')
    const settled = await pushUntil(sse, done, () => events.some((e) => e.type === 'complete'), 1600)
    expect(settled).toBe(true)
    expect(events.some((e) => e.type === 'error')).toBe(false)

    // 器械自检：canonical 基线实取（非 map 播种）——修复的承重点。
    expect(router.stateCalls).toBeGreaterThanOrEqual(1)
  }, 20_000)

  it('C2 复用 + canonical /state 不可达 ⇒ 有界重试后显式失败关闭（错误可行动，不 fail-open 秒杀）', async () => {
    const sid = 'ses_reuse_c2'
    const { mod, service } = await loadService({ EUREKA_TURN_WATCHDOG_IDLE_MS: '60000' })
    vi.spyOn(mod.sessionRelay, 'startChildStreamBridge').mockImplementation(() => undefined)
    const sse = createControlledSse()
    const router = installReuseRouter(
      sse,
      () => jsonResponse({ code: 'EUREKA_NOT_READY', message: 'state unavailable' }, 503),
      sid
    )

    const events: Array<{ type?: string; error?: unknown }> = []
    const stream = await service.invoke('hi', makeSession('cherry-c2'), new AbortController(), sid)
    stream.on('data', (e: { type?: string; error?: unknown }) => events.push(e))

    const errored = await waitFor(() => events.some((e) => e.type === 'error'), 3000)
    expect(errored).toBe(true)
    const errEvt = events.find((e) => e.type === 'error')
    const msg = String((errEvt?.error as { message?: string } | undefined)?.message ?? errEvt?.error ?? '')
    expect(msg).toMatch(/基线|baseline/)
    // 有界重试（≥2 次 canonical 尝试）；且不新建会话。
    expect(router.stateCalls).toBeGreaterThanOrEqual(2)
    expect(router.createCalls).toBe(0)
  }, 20_000)
})
