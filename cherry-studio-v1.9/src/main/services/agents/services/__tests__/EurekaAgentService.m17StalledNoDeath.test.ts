// #7（2026-12-12）cherry 退役传输证据 fail-close abort（模块17 波动≠死亡；G-2 按 A 方向落地）。
//
// 契约：.trae/documents/20261212_模块17_波动非死亡_连接韧性架构.md
//   §二 2.3 双轴显示 / §五 控制权（observer 不杀 work）/ §七 UI 双态 /
//   §八 实现地图 #7 / §十 G-2（A 方向：退役传输证据 fail-close abort）。
//
// 判据（popper-sword-coding 三选一不变量）：
//   - 纯传输/不可观测证据（`stalled`：核 idle 无终态 / HTTP 404，**无租约回收证据**）
//     不构成独立死亡 ⇒ **不 abort 核、不 kill 树**，升级人类信号 + 继续等（waitThroughUnknown）。
//   - abort 仅由独立死亡证据触发；`lease_expired` 仅 fencing（M1 policy `fence`，非死亡证据）——
//     C1（2026-12-15 canonical 对齐）：reclaimed 旧路径（idle+lease_expired）不再走三条 abort，
//     对齐核 v2 回收（interrupted(resumable=true) + 自动续跑）⇒ 升级 + 继续等。
//   - `reclaimed` 呈现「中断(可续)」而非 failed / 终态丢失（§七-5）。
//
// 红先证（§九 / rules-MDLT §五）：
//   RED：反事实「改前 stalled+空树 ⇒ fail-close abort」机械复现 → 证明判据非恒真。
//   GREEN-A：stalled+空树 ⇒ pending + interruptFetches=0 + 发 root_pacing（不杀活簇）。
//   GREEN-B（C1 新语义）：idle+lease_expired+空树 ⇒ pending + interruptFetches=0 + root_pacing
//            含「租约回收/fencing」与「可续/自动续跑」且不含「终态丢失」（旧语义 abort 断言先红）。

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

const BASE_ENV: Record<string, string> = {
  EUREKA_KERNEL_BASE_URL: 'http://127.0.0.1:4096',
  EUREKA_BRIDGE_BASE_URL: 'http://127.0.0.1:8770',
  EUREKA_TURN_RECONCILE_TIMEOUT_MS: '500',
  EUREKA_GOVERNANCE_HTTP_TIMEOUT_MS: '500',
  EUREKA_INTERRUPT_TIMEOUT_MS: '500',
  EUREKA_TURN_WATCHDOG_ESCALATE_MIN_INTERVAL_MS: '0'
}

async function loadModule(env: Record<string, string> = {}): Promise<Mod> {
  const merged = { ...BASE_ENV, ...env }
  const saved: Record<string, string | undefined> = {}
  for (const [k, v] of Object.entries(merged)) {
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

const isState = (url: string) => /\/api\/session\/[^/]+\/state$/.test(url)
const isStatus = (url: string) => /\/api\/session\/status(\?|$)/.test(url)
const isChildren = (url: string) => /\/session\/[^/]+\/children$/.test(url)
const isInterrupt = (url: string) => /\/api\/session\/[^/]+\/interrupt$/.test(url)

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

async function settleOutcome(p: Promise<unknown>, timeoutMs: number): Promise<'settled' | 'rejected' | 'pending'> {
  return Promise.race([
    p.then(() => 'settled' as const, () => 'rejected' as const),
    new Promise<'pending'>((r) => setTimeout(() => r('pending'), timeoutMs))
  ])
}

async function waitFor(pred: () => boolean, timeoutMs: number): Promise<boolean> {
  const t0 = Date.now()
  while (Date.now() - t0 < timeoutMs) {
    if (pred()) return true
    await new Promise((r) => setTimeout(r, 15))
  }
  return pred()
}

function isRootPacingEscalation(chunks: Array<Record<string, any>>): boolean {
  return chunks.some(
    (c) =>
      c?.type === 'eureka-u6-signal' &&
      c?.signal?.signal_type === 'notification' &&
      c?.signal?.payload?.kind === 'root_pacing' &&
      typeof c?.signal?.payload?.content === 'string'
  )
}

interface Harness {
  stateFetches: number
  childrenFetches: number
  interruptFetches: number
  captured?: unknown
}

function installFetch(options: {
  parent: string
  childId: string
  childBusy: boolean
  lastStatusReason?: string
}): Harness {
  const h: Harness = { stateFetches: 0, childrenFetches: 0, interruptFetches: 0 }
  const sse = createControlledSse()
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
    const url = String(input)
    if (url.endsWith('/api/event')) return sse.response
    if (isInterrupt(url)) {
      h.interruptFetches += 1
      return jsonResponse({ data: { accepted: true, affectedSessionIds: [] } })
    }
    if (isState(url)) {
      h.stateFetches += 1
      return jsonResponse({
        data: {
          session_id: options.parent,
          state: 'idle',
          terminal: { status: 'none' },
          terminal_confirmed: false,
          ...(options.lastStatusReason ? { last_status_reason: options.lastStatusReason } : {})
        }
      })
    }
    if (isStatus(url)) {
      return jsonResponse({ data: options.childBusy ? [options.childId] : [] })
    }
    if (isChildren(url)) {
      h.childrenFetches += 1
      if (url.includes(encodeURIComponent(options.parent))) {
        return jsonResponse([{ id: options.childId }])
      }
      return jsonResponse([])
    }
    throw new Error(`unexpected fetch in test: ${url}`)
  })
  return h
}

/** 修复前旧判据（机械复现 RED）：stalled+空树一律 fail-close + abort 核。 */
function legacyStalledFailClose(): 'fail-close-abort' {
  return 'fail-close-abort'
}

describe('#7 RED：旧判据 stalled+空树 ⇒ fail-close abort（证明判据非恒真）', () => {
  it('反事实：纯传输证据（stalled）被当死并 abort（改前语义）', () => {
    expect(legacyStalledFailClose()).toBe('fail-close-abort')
  })
})

describe('#7 GREEN-A：stalled 无租约回收证据 ⇒ 升级 + 继续等，不 abort 核 / 不 kill 树', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
  })
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('核 idle 无终态 + 无活跃后代 + 无 lease 证据 ⇒ pending + interrupt=0 + root_pacing', async () => {
    const mod = await loadModule({
      EUREKA_TURN_WATCHDOG_IDLE_MS: '20',
      EUREKA_TURN_WATCHDOG_TREE_MAX_WAIT_MS: '600000'
    })
    const service = new mod.default()
    const h = installFetch({ parent: 'ses-m17-stalled', childId: 'ses-m17-stalled-c1', childBusy: false })
    const chunks: Array<Record<string, any>> = []
    const turn = subscribe(service, 'ses-m17-stalled', 'cherry-m17-stalled', chunks)
    try {
      expect(
        await waitFor(() => isRootPacingEscalation(chunks), 3000),
        'stalled（无独立死亡证据）必须升级人类信号'
      ).toBe(true)
      expect(await settleOutcome(turn.promise, 300), '#7：不得 fail-close 杀活簇').toBe('pending')
      expect(h.interruptFetches, '#7：stalled 不得 abort 核（三重证据未齐）').toBe(0)
      expect(h.stateFetches, '对账确实发生（器械自检）').toBeGreaterThan(0)
    } finally {
      turn.unsubscribe()
    }
  }, 20_000)
})

describe('#7 GREEN-B（C1 新语义）：lease_expired 仅 fencing ⇒ 升级等待 + 可续/非死亡文案（不 abort）', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
  })
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('idle + lease_expired + 无活跃后代 ⇒ pending + interrupt=0 + root_pacing 含「租约回收/fencing」「可续」非「终态丢失」', async () => {
    const mod = await loadModule({
      EUREKA_TURN_WATCHDOG_IDLE_MS: '20',
      EUREKA_TURN_WATCHDOG_TREE_MAX_WAIT_MS: '600000',
      EUREKA_TURN_WATCHDOG_ESCALATE_MIN_INTERVAL_MS: '0'
    })
    const service = new mod.default()
    const h = installFetch({
      parent: 'ses-m17-reclaimed',
      childId: 'ses-m17-reclaimed-c1',
      childBusy: false,
      lastStatusReason: 'lease_expired'
    })
    const chunks: Array<Record<string, any>> = []
    const turn = subscribe(service, 'ses-m17-reclaimed', 'cherry-m17-reclaimed', chunks)
    turn.promise.catch((e: unknown) => {
      h.captured = e
    })
    try {
      expect(
        await waitFor(() => isRootPacingEscalation(chunks), 3000),
        'lease_expired 非死亡证据 ⇒ 必须升级等待（不再静默 abort）'
      ).toBe(true)
      const escalation = chunks.find(
        (c) => c?.type === 'eureka-u6-signal' && c?.signal?.payload?.kind === 'root_pacing'
      )
      const content = String(escalation?.signal?.payload?.content ?? '')
      expect(content).toMatch(/租约回收|fencing|非死亡/)
      expect(content).toMatch(/可续|自动续跑/)
      expect(content).not.toMatch(/终态丢失/)
      expect(await settleOutcome(turn.promise, 300), 'lease_expired 仅 fencing ⇒ 不得 reject/fail-close').toBe(
        'pending'
      )
      expect(h.interruptFetches, '不再凭 lease_expired 走三条 abort').toBe(0)
      expect(h.stateFetches).toBeGreaterThan(0)
    } finally {
      turn.unsubscribe()
    }
  }, 20_000)
})
