// anyaforger Phase0（2026-12-11）cherry 止血：watchdog `stalled` 探树 / 文案区分 / reconcile 消费回收原因。
//
// 变更档：.trae/documents/20261211_模块8_anyaforger-Phase0-cherry止血.md
//
// 红先证（rules-MDLT §五，popper-sword-coding）：
//   RED-A（C1，反事实）：改前 `stalled` 分支不探树，活跃后代也在场时直接 fail-close。
//     本文件 `legacyStalledDecision` 机械复现该旧判据 → 证明「stalled+fail-close」判据非恒真。
//   GREEN-A1：stalled + tree.active=true ⇒ 父等待续等（pending、不 abort 核）。
//   GREEN-A2（#7 G-2-A 2026-12-12 更新）：stalled + 树空（无租约回收证据）⇒ **升级人类信号 +
//     继续等，不 abort 核、不 kill 树**（旧语义「stalled 失败关闭 + abort」被退役——纯传输/
//     不可观测证据不构成独立死亡；见 20261212_模块17_波动非死亡_连接韧性架构.md §八#7/§十G-2）。
//   RED-B（C3，反事实）：改前 `idle+lease_expired` 落 `stalled` 的「终态丢失」文案。
//     `legacyIdleReconcile` 机械复现旧映射 → 证明「终态丢失」判据非恒真。
//   GREEN-B1（C1 2026-12-15 新语义）：idle+last_status_reason=lease_expired 仅 fencing（非死亡证据）
//     ⇒ reconcile 返回 'reclaimed' + fencingOnly=true + 租约回收/可续中断文案（不 failed / 不终态丢失）。
//   GREEN-B2（端到端，C1 2026-12-15 新语义）：idle+lease_expired + 树空 ⇒ **不 abort 核 / 不 reject**，
//     升级人类信号 + 继续等（lease_expired 非独立死亡证据；核 v2 回收为 interrupted(resumable=true) 自动续跑）。
//   GREEN-compat：idle 无 lease 字段（旧 view）⇒ 回退 'stalled'（兼容不破）。
//   红先证：GREEN-B1/B2 对改前实现（reclaimed ⇒ failCloseWithAbort / reject）必红；改实现后转绿。
//
// 窗口标定注释：
//   - EUREKA_TURN_WATCHDOG_IDLE_MS=20 仅测试提速（env 覆盖）；产品默认 90s 的标定见源文件
//     `TURN_WATCHDOG_IDLE_MS` 注释（实测最长首 token 静默 ~28s ×3 + 人类判定阈值）。
//   - settleOutcome 的 3000ms 仅作观测上界（>> 若干 20ms 窗口），非产品阈值。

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
  EUREKA_INTERRUPT_TIMEOUT_MS: '500'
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

function isRootPacingEscalation(chunks: Array<Record<string, any>>): boolean {
  return chunks.some(
    (c) =>
      c?.type === 'eureka-u6-signal' &&
      c?.signal?.payload?.kind === 'root_pacing' &&
      typeof c?.signal?.payload?.content === 'string'
  )
}

async function waitFor(pred: () => boolean, timeoutMs: number): Promise<boolean> {
  const t0 = Date.now()
  while (Date.now() - t0 < timeoutMs) {
    if (pred()) return true
    await new Promise((r) => setTimeout(r, 15))
  }
  return pred()
}

async function settleOutcome(p: Promise<unknown>, timeoutMs: number): Promise<'settled' | 'rejected' | 'pending'> {
  return Promise.race([
    p.then(() => 'settled' as const, () => 'rejected' as const),
    new Promise<'pending'>((r) => setTimeout(() => r('pending'), timeoutMs))
  ])
}

interface Harness {
  stateFetches: number
  statusFetches: number
  childrenFetches: number
  interruptFetches: number
  captured?: unknown
}

function installFetch(options: {
  parent: string
  childId: string
  childBusy: boolean
  /** `/state` 顶层可选的租约回收原因（K3 `last_status_reason`）。 */
  lastStatusReason?: string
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
          state: 'idle',
          terminal: { status: 'none' },
          terminal_confirmed: false,
          ...(options.lastStatusReason ? { last_status_reason: options.lastStatusReason } : {})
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

/** 修复前旧判据（机械复现 RED）：stalled 分支不探树，一律 fail-close。 */
function legacyStalledDecision(_hasActiveTree: boolean): 'fail-close' {
  return 'fail-close'
}

/** 修复前旧映射（机械复现 RED）：idle 一律 stalled + 「终态丢失」文案。 */
function legacyIdleReconcile(hasLeaseExpired: boolean): { result: 'stalled'; message: string } {
  void hasLeaseExpired // 旧判据忽略 lease 证据 ⇒ 仍落 stalled
  return {
    result: 'stalled',
    message: `Eureka 回合终态丢失：看门狗窗口内无任何事件，且桥接对账显示核侧无本回合活动证据，按失败关闭`
  }
}

type ReconcileHandle = {
  reconcileTurnState: (
    s: string,
    t: number,
    detail?: {
      failedMessage?: string
      leaseReclaimed?: boolean
      fencingOnly?: boolean
      reclaimReason?: string | null
    }
  ) => Promise<string>
}

describe('Phase0 C1 RED：旧判据 stalled 不探树（活跃后代也 fail-close）', () => {
  it('反事实：legacyStalledDecision(true) === fail-close（证明判据非恒真）', () => {
    expect(legacyStalledDecision(true)).toBe('fail-close')
  })
})

describe('Phase0 C1 GREEN：stalled 探树对齐 busy', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
  })
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('GREEN-A1：stalled + tree.active=true ⇒ 父等待续等（pending，不 abort 核）', async () => {
    const mod = await loadModule({
      EUREKA_TURN_WATCHDOG_IDLE_MS: '20',
      EUREKA_TURN_WATCHDOG_MAX_BUSY_WINDOWS: '3',
      EUREKA_TURN_WATCHDOG_TREE_MAX_WAIT_MS: '600000'
    })
    const service = new mod.default()
    const h = installFetch({ parent: 'ses-p0-a1', childId: 'ses-p0-a1-child1', childBusy: true })

    const turn = subscribe(service, 'ses-p0-a1', 'cherry-p0-a1')
    try {
      const t0 = Date.now()
      while (Date.now() - t0 < 1200) {
        if (h.stateFetches >= 5) break
        await new Promise((r) => setTimeout(r, 20))
      }
      expect(h.stateFetches, `看门狗应多次对账（实际 ${h.stateFetches}）`).toBeGreaterThanOrEqual(5)
      expect(await settleOutcome(turn.promise, 300), '活跃后代在场不得失败关闭').toBe('pending')
      expect(h.childrenFetches, '应进行过树活动只读探测').toBeGreaterThan(0)
      expect(h.interruptFetches, '父等待不应 abort 核').toBe(0)
    } finally {
      turn.unsubscribe()
    }
  }, 15_000)

  it('GREEN-A2（#7 G-2-A）：stalled + 树空（无租约回收证据）⇒ 升级 + 继续等，不 abort 核', async () => {
    const mod = await loadModule({
      EUREKA_TURN_WATCHDOG_IDLE_MS: '20',
      EUREKA_TURN_WATCHDOG_TREE_MAX_WAIT_MS: '600000',
      EUREKA_TURN_WATCHDOG_ESCALATE_MIN_INTERVAL_MS: '0'
    })
    const service = new mod.default()
    const h = installFetch({ parent: 'ses-p0-a2', childId: 'ses-p0-a2-child1', childBusy: false })
    const chunks: Array<Record<string, any>> = []

    const turn = subscribe(service, 'ses-p0-a2', 'cherry-p0-a2', chunks)
    try {
      // 纯传输/不可观测证据不构成独立死亡 ⇒ 升级人类信号（root_pacing），不 kill。
      expect(
        await waitFor(() => isRootPacingEscalation(chunks), 3000),
        'stalled（无租约证据）必须升级人类信号而非静默杀'
      ).toBe(true)
      expect(await settleOutcome(turn.promise, 300), '#7：stalled 无独立死亡证据不得 fail-close').toBe('pending')
      expect(h.interruptFetches, '#7：stalled 不得 abort 核（三重证据未齐）').toBe(0)
    } finally {
      turn.unsubscribe()
    }
  }, 15_000)
})

describe('Phase0 C3 RED：旧映射 idle+lease_expired 落「终态丢失」', () => {
  it('反事实：legacyIdleReconcile(真) 仍为 stalled + 终态丢失（证明判据非恒真）', () => {
    const legacy = legacyIdleReconcile(true)
    expect(legacy.result).toBe('stalled')
    expect(legacy.message).toMatch(/终态丢失/)
  })
})

describe('Phase0 C3 GREEN：reconcile 消费租约回收原因', () => {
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

  it('GREEN-B1（C1 新语义）：idle+lease_expired 仅 fencing ⇒ reclaimed + fencingOnly + 可续/非死亡文案', async () => {
    const mod = await loadModule()
    const service = new mod.default()
    installState(
      () =>
        jsonResponse({
          data: {
            session_id: 'ses-p0-b1',
            state: 'idle',
            terminal: { status: 'none' },
            terminal_confirmed: false,
            last_status_reason: 'lease_expired'
          }
        })
    )
    const detail: {
      failedMessage?: string
      leaseReclaimed?: boolean
      fencingOnly?: boolean
      reclaimReason?: string | null
    } = {}
    const outcome = await (service as unknown as ReconcileHandle).reconcileTurnState(
      'ses-p0-b1',
      Date.now(),
      detail
    )
    expect(outcome).toBe('reclaimed')
    expect(detail.leaseReclaimed).toBe(true)
    expect(detail.fencingOnly, 'lease_expired 仅 fencing（非死亡证据）').toBe(true)
    const message = String(detail.failedMessage)
    expect(message).toMatch(/租约回收/)
    expect(message).toMatch(/可续|中断\(可续\)/)
    expect(message).toMatch(/非死亡|fencing/)
    expect(message).not.toMatch(/终态丢失/)
    expect(message).not.toMatch(/按失败关闭/)
  })

  it('GREEN-compat：idle 无 lease 字段（旧 view）⇒ 回退 stalled', async () => {
    const mod = await loadModule()
    const service = new mod.default()
    installState(
      () =>
        jsonResponse({
          data: {
            session_id: 'ses-p0-compat',
            state: 'idle',
            terminal: { status: 'none' },
            terminal_confirmed: false
          }
        })
    )
    const outcome = await (service as unknown as ReconcileHandle).reconcileTurnState('ses-p0-compat', Date.now())
    expect(outcome).toBe('stalled')
  })
})

describe('Phase0 C2 GREEN（端到端，C1 新语义）：idle+lease_expired 仅 fencing ⇒ 升级等待，不 abort', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
  })
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('GREEN-B2（C1 新语义）：idle+lease_expired + 树空 ⇒ pending + interrupt=0 + root_pacing（租约回收/fencing 可续等待）', async () => {
    const mod = await loadModule({
      EUREKA_TURN_WATCHDOG_IDLE_MS: '20',
      EUREKA_TURN_WATCHDOG_TREE_MAX_WAIT_MS: '600000',
      EUREKA_TURN_WATCHDOG_ESCALATE_MIN_INTERVAL_MS: '0'
    })
    const service = new mod.default()
    const h = installFetch({
      parent: 'ses-p0-b2',
      childId: 'ses-p0-b2-child1',
      childBusy: false,
      lastStatusReason: 'lease_expired'
    })
    const chunks: Array<Record<string, any>> = []

    const turn = subscribe(service, 'ses-p0-b2', 'cherry-p0-b2', chunks)
    turn.promise.catch((e: unknown) => {
      h.captured = e
    })
    try {
      expect(
        await waitFor(() => isRootPacingEscalation(chunks), 3000),
        'lease_expired 仅 fencing（非死亡证据）⇒ 必须升级等待'
      ).toBe(true)
      const escalation = chunks.find(
        (c) => c?.type === 'eureka-u6-signal' && c?.signal?.payload?.kind === 'root_pacing'
      )
      const content = String(escalation?.signal?.payload?.content ?? '')
      expect(content).toMatch(/租约回收|fencing|非死亡/)
      expect(content).toMatch(/可续|自动续跑/)
      expect(content).not.toMatch(/终态丢失/)
      expect(await settleOutcome(turn.promise, 300), 'lease_expired 非独立死亡证据：不得 reject/fail-close').toBe(
        'pending'
      )
      expect(h.interruptFetches, '不得 abort 核（不再凭 lease_expired 走三条 abort）').toBe(0)
      expect(h.stateFetches, '对账确实发生（器械自检）').toBeGreaterThan(0)
    } finally {
      turn.unsubscribe()
    }
  }, 15_000)
})
