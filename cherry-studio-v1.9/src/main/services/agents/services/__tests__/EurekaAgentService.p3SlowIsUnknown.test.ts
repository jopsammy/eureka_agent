// P3（2026-12-12）：慢=未知不是死 —— cherry TURN_WATCHDOG 不再 fail-close 杀活簇。
//
// 变更档：.trae/documents/20261212_模块0_看护守护slow非dead.md
// 判据（popper-sword-coding 三选一不变量；静默永久错误判 FAIL）：
//   核不可观测（/state timeout/503/ConnectionAborted）/ busy 零事件达 MAX /
//   父等待达 tree 兜底上限 ⇒ 升级人类信号（U6 root_pacing toast）+ 继续等，
//   **不 abort 核、不 settleReject**（活簇不被当死杀掉）。
// 红先证：本文件对改前源码必红（改前 fail-close：settleReject + interrupt 被调用）。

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
  // 高频升级（本测试只验证「升级存在 + 不杀」，不验节流）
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
  chunks: Array<Record<string, any>>
): TurnHandle {
  const calls = service as unknown as {
    subscribeTurn: (s: string, ac: AbortController, emit: (c: unknown) => void, session: unknown) => TurnHandle
  }
  return calls.subscribeTurn(sid, new AbortController(), (c) => chunks.push(c as Record<string, any>), makeSession(cherryId))
}

/**
 * 窗口标定（popper-sword 窗口常量纪律）：
 * - `settleOutcome` 的 250ms = 3× 本测试主线程事件循环单批 flush 观察上限（idle=20ms，
 *   2 窗≈40ms + 定时器/CI 抖动余量），仅用于区分「pending vs 已 settle」，非产品判死窗。
 * - `waitFor` 的 3000/4000ms = 触发所需（idle=20ms 数个窗口 + 有限重试）的 ≥10× CI 抖动余量；
 *   超时即断言失败（不静默放行为通过）。
 */
async function settleOutcome(
  p: Promise<unknown>,
  timeoutMs: number
): Promise<'settled' | 'rejected' | 'pending'> {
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
  statusFetches: number
  childrenFetches: number
  interruptFetches: number
}

function installBusyFetch(options: {
  parent: string
  childId: string
  childBusy: boolean
}): Harness {
  const h: Harness = { stateFetches: 0, statusFetches: 0, childrenFetches: 0, interruptFetches: 0 }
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
          state: 'running',
          terminal: { status: 'none' },
          terminal_confirmed: false
        }
      })
    }
    if (isStatus(url)) {
      h.statusFetches += 1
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

describe('P3：busy 零事件达 MAX（无活跃子）⇒ 升级 + 继续等，不杀', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
  })
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('无活跃后代持续 busy 达 MAX ⇒ 不 reject、不 interrupt、发 root_pacing', async () => {
    const mod = await loadModule({
      EUREKA_TURN_WATCHDOG_IDLE_MS: '20',
      EUREKA_TURN_WATCHDOG_MAX_BUSY_WINDOWS: '3',
      EUREKA_TURN_WATCHDOG_TREE_MAX_WAIT_MS: '600000'
    })
    const service = new mod.default()
    const h = installBusyFetch({ parent: 'ses-p3-busy', childId: 'ses-p3-busy-c1', childBusy: false })
    const chunks: Array<Record<string, any>> = []
    const turn = subscribe(service, 'ses-p3-busy', 'cherry-p3-busy', chunks)
    try {
      expect(
        await waitFor(() => isRootPacingEscalation(chunks), 3000),
        '达 MAX 必须升级人类信号（root_pacing）'
      ).toBe(true)
      // 关键：活簇不被当死杀掉
      expect(await settleOutcome(turn.promise, 250), '不可再 fail-close').toBe('pending')
      expect(h.interruptFetches, '不得 abort 核').toBe(0)
      expect(h.stateFetches, '对账确实发生（器械自检）').toBeGreaterThan(0)
    } finally {
      turn.unsubscribe()
    }
  }, 20_000)
})

describe('P3：核不可观测（/state timeout/ConnectionAborted）⇒ 升级 + 继续等，不杀', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
  })
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('/state 持续不可达（重试用尽）⇒ 不 reject、不 interrupt、发 root_pacing', async () => {
    const mod = await loadModule({
      EUREKA_TURN_WATCHDOG_IDLE_MS: '20',
      EUREKA_TURN_RECONCILE_TIMEOUT_MS: '500',
      EUREKA_TURN_WATCHDOG_RETRY_BASE_MS: '20'
    })
    const service = new mod.default()
    const sse = createControlledSse()
    let stateFetches = 0
    let interruptFetches = 0
    let unknownEscalationObserved = false
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      if (url.endsWith('/api/event')) return sse.response
      if (isInterrupt(url)) {
        interruptFetches += 1
        return jsonResponse({ data: { accepted: true, affectedSessionIds: [] } })
      }
      if (isState(url)) {
        stateFetches += 1
        throw new Error('ConnectionAbortedError: connection aborted (probe timeout)')
      }
      throw new Error(`unexpected fetch in test: ${url}`)
    })
    const chunks: Array<Record<string, any>> = []
    const turn = subscribe(service, 'ses-p3-unreach', 'cherry-p3-unreach', chunks)
    try {
      unknownEscalationObserved = await waitFor(() => isRootPacingEscalation(chunks), 4000)
      expect(unknownEscalationObserved, '不可观测必须升级（root_pacing）而非静默杀').toBe(true)
      expect(await settleOutcome(turn.promise, 250), '不可观测不得 fail-close').toBe('pending')
      expect(interruptFetches, '不得 abort 核').toBe(0)
      expect(stateFetches, '对账确实发生（器械自检）').toBeGreaterThanOrEqual(3)
    } finally {
      turn.unsubscribe()
    }
  }, 20_000)
})

describe('P3：父等待达 tree 兜底上限 ⇒ 升级 + 继续等，不杀活簇', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
  })
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('活跃子长期存在达 TREE_MAX_WAIT ⇒ 不 reject、不 interrupt、发 root_pacing', async () => {
    const mod = await loadModule({
      EUREKA_TURN_WATCHDOG_IDLE_MS: '20',
      EUREKA_TURN_WATCHDOG_MAX_BUSY_WINDOWS: '999',
      EUREKA_TURN_WATCHDOG_TREE_MAX_WAIT_MS: '120'
    })
    const service = new mod.default()
    const h = installBusyFetch({ parent: 'ses-p3-tree', childId: 'ses-p3-tree-c1', childBusy: true })
    const chunks: Array<Record<string, any>> = []
    const turn = subscribe(service, 'ses-p3-tree', 'cherry-p3-tree', chunks)
    try {
      expect(
        await waitFor(() => isRootPacingEscalation(chunks), 3000),
        'tree 兜底上限到点必须升级（不得静默杀活簇）'
      ).toBe(true)
      expect(await settleOutcome(turn.promise, 250), '兜底上限也不得 fail-close').toBe('pending')
      expect(h.interruptFetches, '不得 abort 核').toBe(0)
      expect(h.childrenFetches, '树活动只读探测确实发生（器械自检）').toBeGreaterThan(0)
    } finally {
      turn.unsubscribe()
    }
  }, 20_000)
})
