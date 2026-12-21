// C1（2026-12-15，anyaforger-full-wiring FC6）：Cherry 主进程 canonical 四轴 + terminal_resumable 三态对齐。
//
// 变更档：.trae/documents/20261215_模块0_Cherry主进程canonical状态对齐.md
// 判据（canonical：public/schema/session/session_lifecycle.schema.json 2.0.0 +
// terminal/session_state_view.schema.json 1.4.0 + module17/state_envelope.schema.json 1.0.0）：
//   1. parseKernelSessionStateData 归一并保留 canonical axes（axes 优先于顶层 6 键；legacy 缺失 null 不伪造）；
//   2. watchdog/reconcile（人类 2026-12-17 裁决「改 Cherry C1」后修订）：
//        interrupted(resumable=true)  -> 已中断·可续非运行态：reject（非成功结算；不 abort 核；不保持 pending/不等待自动续跑）
//        interrupted(resumable=false) -> 永久不可续（reject 非成功结算；不 abort 核）
//        interrupted(resumable=null)  -> 可续性不可判定，非运行态（reject；不猜 true/false，不 abort）
//        failed                       -> 保留 fail-close（abort best-effort + reject）
//        stalled/busy/unreachable/awaiting-human -> 只升级/等待，不 abort；
//        awaiting-human 双证据：canonical suspend_kind=question（axes/顶层）+ kernelQuestionRelay；
//   3. lease_expired 仅 fencing（非死亡证据）：reclaimed 旧路径不再走三 abort，按可续中断等待；
//   4. task truth（2026-12-17 人类裁决「改 Cherry C1」）：interrupted(resumable=true) -> status 'interrupted'
//      + terminal_resumable/resumable=true（已中断·可续非运行态，不再 running）；false -> status 'interrupted'
//      + false；null -> unknown + null；legacy pre-1.3 帧保留旧 interrupted 映射；
//   5. channels/subagentState mapMadokaStatus 可传 terminalResumable：true/null -> blocked（非终态等待，不压成
//      永久 cancelled）；false -> cancelled；failed 仍只来自 failed；单参旧调用保持双镜像字面表；
//   6. ChildSessionCoordinator（2026-12-17 裁决后）：terminal-bearing interrupted 显式 canonical 三态在场时
//      不再保持 running —— true/null -> interrupted 非运行态（unknown 投影）；false -> cancelled。
//
// 红先证：本文件对改前实现必红（旧实现 interrupted 一律 failed+abort；lease_expired 触发 abort；
// parse 不归一 axes；coordinator interrupted 一律 failed）。修改实现后转 GREEN。

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  registerChildSession: vi.fn(),
  listChildSessions: vi.fn(),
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
    listChildSessions: hoisted.listChildSessions,
    getKernelSessionMapping: hoisted.getKernelSessionMapping,
    getSession: hoisted.getSession,
    registerKernelMirrorSession: vi.fn()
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
const isGovernance = (url: string) => /\/api\/governance\/child\/[^/]+\/status$/.test(url)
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

async function waitFor(pred: () => boolean, timeoutMs: number): Promise<boolean> {
  const t0 = Date.now()
  while (Date.now() - t0 < timeoutMs) {
    if (pred()) return true
    await new Promise((r) => setTimeout(r, 12))
  }
  return pred()
}

async function settleOutcome(p: Promise<unknown>, timeoutMs: number): Promise<'settled' | 'rejected' | 'pending'> {
  return Promise.race([
    p.then(() => 'settled' as const, () => 'rejected' as const),
    new Promise<'pending'>((r) => setTimeout(() => r('pending'), timeoutMs))
  ])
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
function rootPacingContent(chunks: Array<Record<string, any>>): string {
  const hit = chunks.find(
    (c) =>
      c?.type === 'eureka-u6-signal' &&
      c?.signal?.signal_type === 'notification' &&
      c?.signal?.payload?.kind === 'root_pacing'
  )
  return String(hit?.signal?.payload?.content ?? '')
}

async function captureLogs(): Promise<{
  warn: Array<{ msg: string; fields?: Record<string, any> }>
  info: Array<{ msg: string; fields?: Record<string, any> }>
}> {
  const { loggerService } = await import('@logger')
  const capture = {
    warn: [] as Array<{ msg: string; fields?: Record<string, any> }>,
    info: [] as Array<{ msg: string; fields?: Record<string, any> }>
  }
  vi.spyOn(loggerService as unknown as { warn: (...a: unknown[]) => void }, 'warn').mockImplementation(
    (...args: unknown[]) => {
      capture.warn.push({ msg: String(args[0]), fields: args[1] as Record<string, any> | undefined })
    }
  )
  vi.spyOn(loggerService as unknown as { info: (...a: unknown[]) => void }, 'info').mockImplementation(
    (...args: unknown[]) => {
      capture.info.push({ msg: String(args[0]), fields: args[1] as Record<string, any> | undefined })
    }
  )
  return capture
}

const fullAxes = (overrides: Record<string, unknown> = {}) => ({
  lifecycle: 'interrupted',
  liveness: null,
  suspend_kind: null,
  transport: 'normal',
  terminal_resumable: null,
  observer: { health: 'healthy', fault_domain: 'session', source: 'kernel' },
  coverage: { status: 'complete', observed: [], expected: [], reason: null },
  progress: { epoch: 0, age_ms: null, observed_at_ms: null },
  isolation: 'attached',
  generation: 1,
  last_action: { action: null, actor: null, reason: null, generation: 1 },
  reason_code: null,
  terminal: null,
  ...overrides
})

interface WatchdogHarness {
  stateFetches: number
  interruptFetches: number
  childrenFetches: number
  sse: ReturnType<typeof createControlledSse>
}

function installWatchdogFetch(options: {
  sid: string
  stateData: Record<string, unknown>
  children?: Array<{ id: string }>
  q?: { session_id?: string; state?: string }
  governance?: Record<string, unknown>
}): WatchdogHarness {
  const h: WatchdogHarness = {
    stateFetches: 0,
    interruptFetches: 0,
    childrenFetches: 0,
    sse: createControlledSse()
  }
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
    const url = String(input)
    if (url.endsWith('/api/event')) return h.sse.response
    if (isInterrupt(url)) {
      h.interruptFetches += 1
      return jsonResponse({ data: { accepted: true, affectedSessionIds: [] } })
    }
    if (isState(url)) {
      h.stateFetches += 1
      return jsonResponse({ data: options.stateData })
    }
    if (isStatus(url)) return jsonResponse({ data: [] })
    if (isChildren(url)) {
      h.childrenFetches += 1
      return jsonResponse(options.children ?? [])
    }
    if (isGovernance(url)) {
      return jsonResponse({ data: options.governance ?? { ok: false, message: '未找到子会话对应的上交记录' } })
    }
    if (isMessage(url)) return jsonResponse({ data: [] })
    if (/127\.0\.0\.1:\d+\/(?:api\/)?session(?:\?|$)/.test(url)) return jsonResponse({ data: [] })
    throw new Error(`unexpected fetch in test: ${url}`)
  })
  return h
}

describe('C1 · parseKernelSessionStateData canonical axes 归一', () => {
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('axes 在场时权威优先于顶层 6 键（含冲突字段）；transport/terminal_resumable 三态保真', async () => {
    const mod = await loadModule()
    const parsed = mod.parseKernelSessionStateData({
      session_id: 'ses-c1-parse-axes',
      state: 'terminal',
      lifecycle: 'failed',
      terminal_resumable: false,
      terminal: { status: 'confirmed', confirmed: true, reason: 'failed' },
      terminal_confirmed: true,
      axes: fullAxes({ lifecycle: 'interrupted', terminal_resumable: true, transport: 'reconnecting' })
    })
    expect(parsed.canonical_axes).toEqual({
      lifecycle: 'interrupted',
      liveness: null,
      suspend_kind: null,
      transport: 'reconnecting',
      terminal_resumable: true
    })
  })

  it('顶层 6 键归一：running+suspended+question；interrupted+terminal_resumable=true', async () => {
    const mod = await loadModule()
    const running = mod.parseKernelSessionStateData({
      session_id: 'ses-c1-parse-run',
      state: 'running',
      lifecycle: 'running',
      liveness: 'suspended',
      suspend_kind: 'question',
      terminal: null,
      terminal_confirmed: false
    })
    expect(running.canonical_axes).toEqual({
      lifecycle: 'running',
      liveness: 'suspended',
      suspend_kind: 'question',
      transport: null,
      terminal_resumable: null
    })

    const interrupted = mod.parseKernelSessionStateData({
      session_id: 'ses-c1-parse-int',
      state: 'terminal',
      lifecycle: 'interrupted',
      terminal_resumable: true,
      terminal: { status: 'confirmed', confirmed: true, reason: 'interrupted' },
      terminal_confirmed: true
    })
    expect(interrupted.canonical_axes?.lifecycle).toBe('interrupted')
    expect(interrupted.canonical_axes?.terminal_resumable).toBe(true)
  })

  it('legacy 缺失保持 null/缺省，不伪造（resumable 旧别名不用于臆造 terminal_resumable）', async () => {
    const mod = await loadModule()
    const parsed = mod.parseKernelSessionStateData({
      session_id: 'ses-c1-parse-legacy',
      state: 'terminal',
      terminal: { status: 'confirmed', confirmed: true, reason: 'interrupted' },
      terminal_confirmed: true,
      terminal_reason: 'interrupted',
      resumable: false
    })
    expect(parsed.canonical_axes).toEqual({
      lifecycle: null,
      liveness: null,
      suspend_kind: null,
      transport: null,
      terminal_resumable: null
    })
  })

  it('契约不变量归一：非 running liveness=null；非 suspended suspend_kind=null；非 interrupted terminal_resumable=null；显式 interrupted+null 保 null', async () => {
    const mod = await loadModule()
    const completed = mod.parseKernelSessionStateData({
      session_id: 'ses-c1-parse-inv',
      state: 'terminal',
      lifecycle: 'completed',
      liveness: 'active',
      suspend_kind: 'question',
      terminal_resumable: true,
      terminal: { status: 'confirmed', confirmed: true, reason: 'completed' },
      terminal_confirmed: true
    })
    expect(completed.canonical_axes).toEqual({
      lifecycle: 'completed',
      liveness: null,
      suspend_kind: null,
      transport: null,
      terminal_resumable: null
    })

    const nullTri = mod.parseKernelSessionStateData({
      session_id: 'ses-c1-parse-null',
      state: 'terminal',
      lifecycle: 'interrupted',
      terminal_resumable: null,
      liveness: 'active',
      terminal: { status: 'confirmed', confirmed: true, reason: 'interrupted' },
      terminal_confirmed: true
    })
    expect(nullTri.canonical_axes?.terminal_resumable).toBeNull()
    expect(nullTri.canonical_axes?.liveness).toBeNull()
  })
})

describe('C1 · mapMadokaStatus canonical tri-state 对齐', () => {
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('interrupted(resumable=true/null) 不压成永久 cancelled；resumable=false 才 cancelled；failed 边界保持', async () => {
    const main = await import('../channels/subagentState')
    // legacy 单参调用保持既有字面表（双镜像 R-C09 依赖）
    expect(main.mapMadokaStatus('interrupted')).toEqual({ to: 'cancelled' })
    // canonical tri-state（显式传入）
    expect(main.mapMadokaStatus('interrupted', { terminalResumable: true })).toEqual({ to: 'blocked' })
    expect(main.mapMadokaStatus('interrupted', { terminalResumable: null })).toEqual({ to: 'blocked' })
    expect(main.mapMadokaStatus('interrupted', { terminalResumable: false })).toEqual({ to: 'cancelled' })
    // failed / cancelled 边界
    expect(main.mapMadokaStatus('failed')).toEqual({ to: 'failed', failureKind: 'error' })
    expect(main.mapMadokaStatus('execution_failed')).toEqual({ to: 'failed', failureKind: 'error' })
    expect(main.mapMadokaStatus('cancelled')).toEqual({ to: 'cancelled' })
    expect(main.mapMadokaStatus('rejected')).toEqual({ to: 'cancelled' })
    // 反事实：可续中断不得等于永久 cancelled
    expect(() => expect(main.mapMadokaStatus('interrupted', { terminalResumable: true })).toEqual({ to: 'cancelled' })).toThrow()
  })
})

describe('C1 · ChildSessionCoordinator terminal-bearing 事件 canonical 三态', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
    hoisted.listChildSessions.mockReset().mockResolvedValue([])
    hoisted.getKernelSessionMapping.mockReset().mockResolvedValue(undefined)
    hoisted.getSession.mockReset().mockResolvedValue(null)
  })
  afterEach(() => {
    vi.restoreAllMocks()
  })

  const dispatch = (mod: Mod, event: unknown): void => {
    ;(mod.globalEventStream as unknown as { dispatch: (e: unknown) => void }).dispatch(event)
  }

  it('人类 2026-12-17 裁决改 Cherry C1：interrupted(resumable=true)（session.terminal）⇒ 非运行态（不再保持 running；不当 succeeded/failed）', async () => {
    const mod = await loadModule()
    expect((await mod.childSessionCoordinator.start('ses-c1-ct-res')).ok).toBe(true)
    dispatch(mod, {
      type: 'session.terminal',
      sessionID: 'ses-c1-ct-res',
      seq: 1,
      terminal_reason: 'interrupted',
      data: {
        sessionID: 'ses-c1-ct-res',
        terminal_reason: 'interrupted',
        terminal_resumable: true,
        terminal: { status: 'confirmed', confirmed: true, reason: 'interrupted', resumable: true }
      }
    })
    const status = mod.childSessionCoordinator.getStatus('ses-c1-ct-res')
    expect(status.state).not.toBe('running')
    expect(status.state).not.toBe('succeeded')
    expect(status.state).not.toBe('failed')
    expect(status.state).toBe('unknown')
    expect(mod.childSessionCoordinator.isSubscribed('ses-c1-ct-res')).toBe(false)

    // 显式 resume / 新 run 仍可经 start/attach 复位墓碑重新起步
    expect((await mod.childSessionCoordinator.start('ses-c1-ct-res')).ok).toBe(true)
    expect(mod.childSessionCoordinator.getStatus('ses-c1-ct-res').state).toBe('running')
  })

  it('interrupted(resumable=false)（terminal-bearing session.idle）⇒ cancelled（永久不可续，不是 succeeded）', async () => {
    const mod = await loadModule()
    expect((await mod.childSessionCoordinator.start('ses-c1-ct-perm')).ok).toBe(true)
    dispatch(mod, {
      type: 'session.idle',
      sessionID: 'ses-c1-ct-perm',
      source_type: 'session.terminal',
      terminal_reason: 'interrupted',
      data: {
        sessionID: 'ses-c1-ct-perm',
        status: 'idle',
        terminal_reason: 'interrupted',
        terminal: { status: 'confirmed', confirmed: true, reason: 'interrupted', resumable: false }
      }
    })
    const status = mod.childSessionCoordinator.getStatus('ses-c1-ct-perm')
    expect(status.state).toBe('cancelled')
    expect(status.state).not.toBe('succeeded')
  })

  it('人类 2026-12-17 裁决改 Cherry C1：interrupted(resumable=null 显式) ⇒ 非运行态（不再保持 running；不猜永久取消/可续终态）', async () => {
    const mod = await loadModule()
    expect((await mod.childSessionCoordinator.start('ses-c1-ct-null')).ok).toBe(true)
    dispatch(mod, {
      type: 'session.terminal',
      sessionID: 'ses-c1-ct-null',
      seq: 1,
      terminal_reason: 'interrupted',
      data: {
        sessionID: 'ses-c1-ct-null',
        terminal_reason: 'interrupted',
        terminal_resumable: null,
        terminal: { status: 'confirmed', confirmed: true, reason: 'interrupted' }
      }
    })
    const status = mod.childSessionCoordinator.getStatus('ses-c1-ct-null')
    expect(status.state).not.toBe('running')
    expect(status.state).not.toBe('succeeded')
    expect(status.state).toBe('unknown')
  })

  it('legacy interrupted（无 canonical 三态字段）保留 fail-closed failed（不冒充 succeeded）', async () => {
    const mod = await loadModule()
    expect((await mod.childSessionCoordinator.start('ses-c1-ct-legacy')).ok).toBe(true)
    dispatch(mod, {
      type: 'session.terminal',
      sessionID: 'ses-c1-ct-legacy',
      seq: 1,
      terminal_reason: 'interrupted'
    })
    const status = mod.childSessionCoordinator.getStatus('ses-c1-ct-legacy')
    expect(status.state).toBe('failed')
    expect(status.state).not.toBe('succeeded')
  })
})

describe('C1 · watchdog/reconcile canonical 三态（端到端）', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
  })
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('人类 2026-12-17 裁决改 Cherry C1：interrupted(resumable=true) ⇒ 非运行态 reject（非成功结算）、不 failCloseWithAbort、不 abort 核、不等待自动续跑', async () => {
    const mod = await loadModule({
      EUREKA_TURN_WATCHDOG_IDLE_MS: '20',
      EUREKA_TURN_WATCHDOG_MAX_BUSY_WINDOWS: '3',
      EUREKA_TURN_WATCHDOG_TREE_MAX_WAIT_MS: '600000'
    })
    const service = new mod.default()
    const h = installWatchdogFetch({
      sid: 'ses-c1-ir',
      stateData: {
        session_id: 'ses-c1-ir',
        state: 'terminal',
        lifecycle: 'interrupted',
        terminal_resumable: true,
        terminal: { status: 'confirmed', confirmed: true, reason: 'interrupted' },
        terminal_confirmed: true,
        axes: fullAxes({ lifecycle: 'interrupted', terminal_resumable: true })
      }
    })
    const logs = await captureLogs()
    const chunks: Array<Record<string, any>> = []
    const turn = subscribe(service, 'ses-c1-ir', 'cherry-c1-ir', chunks)
    let captured: unknown = null
    turn.promise.catch((e: unknown) => {
      captured = e
    })
    try {
      expect(await settleOutcome(turn.promise, 2500), '可续中断应非运行态 reject（不得保持 pending/不得当成功）').toBe('rejected')
      expect(String((captured as Error)?.message)).toMatch(/已中断·可续|中断/)
      expect(String((captured as Error)?.message)).toMatch(/显式 resume|不自动续跑/)
      expect(h.interruptFetches, '可续中断不得 abort 核').toBe(0)
      expect(logs.warn.filter((l) => l.msg.includes('kernel-terminal-failed'))).toEqual([])
      const waitLogs = logs.warn.filter((l) => l.msg.includes('interrupted(resumable=true)'))
      expect(waitLogs.length).toBeGreaterThan(0)
      expect(waitLogs[0].msg).toMatch(/non-running reject/)
    } finally {
      turn.unsubscribe()
    }
  }, 15_000)

  it('interrupted(resumable=false)：永久不可续 ⇒ reject（非成功结算），不 abort 核', async () => {
    const mod = await loadModule({
      EUREKA_TURN_WATCHDOG_IDLE_MS: '20',
      EUREKA_TURN_WATCHDOG_TREE_MAX_WAIT_MS: '600000'
    })
    const service = new mod.default()
    const h = installWatchdogFetch({
      sid: 'ses-c1-ip',
      stateData: {
        session_id: 'ses-c1-ip',
        state: 'terminal',
        lifecycle: 'interrupted',
        terminal_resumable: false,
        terminal: { status: 'confirmed', confirmed: true, reason: 'interrupted' },
        terminal_confirmed: true,
        axes: fullAxes({ lifecycle: 'interrupted', terminal_resumable: false })
      }
    })
    const turn = subscribe(service, 'ses-c1-ip', 'cherry-c1-ip')
    let captured: unknown = null
    turn.promise.catch((e: unknown) => {
      captured = e
    })
    try {
      expect(await settleOutcome(turn.promise, 2500), '不可续中断应 reject').toBe('rejected')
      expect(String((captured as Error)?.message)).toMatch(/不可续|中断/)
      expect(h.stateFetches).toBeGreaterThan(0)
      expect(h.interruptFetches, '不可续中断不是 failed fail-close：不调用 failCloseWithAbort').toBe(0)
    } finally {
      turn.unsubscribe()
    }
  }, 15_000)

  it('人类 2026-12-17 裁决改 Cherry C1：interrupted(resumable=null 显式) ⇒ 非运行态 reject，不猜 true/false，不 abort', async () => {
    const mod = await loadModule({
      EUREKA_TURN_WATCHDOG_IDLE_MS: '20',
      EUREKA_TURN_WATCHDOG_TREE_MAX_WAIT_MS: '600000'
    })
    const service = new mod.default()
    const h = installWatchdogFetch({
      sid: 'ses-c1-iu',
      stateData: {
        session_id: 'ses-c1-iu',
        state: 'terminal',
        lifecycle: 'interrupted',
        terminal_resumable: null,
        terminal: { status: 'confirmed', confirmed: true, reason: 'interrupted' },
        terminal_confirmed: true,
        axes: fullAxes({ lifecycle: 'interrupted', terminal_resumable: null })
      }
    })
    const logs = await captureLogs()
    const chunks: Array<Record<string, any>> = []
    const turn = subscribe(service, 'ses-c1-iu', 'cherry-c1-iu', chunks)
    let captured: unknown = null
    turn.promise.catch((e: unknown) => {
      captured = e
    })
    try {
      expect(await settleOutcome(turn.promise, 2500), '不可判定应非运行态 reject（不得保持 pending/不得当成功）').toBe('rejected')
      expect(String((captured as Error)?.message)).toMatch(/不可判定|中断/)
      expect(h.interruptFetches, '不得 abort 核').toBe(0)
      expect(logs.warn.filter((l) => l.msg.includes('interrupted(resumable=null)')).length).toBeGreaterThan(0)
    } finally {
      turn.unsubscribe()
    }
  }, 15_000)

  it('failed：保留 fail-close（abort best-effort + reject）', async () => {
    const mod = await loadModule({
      EUREKA_TURN_WATCHDOG_IDLE_MS: '20',
      EUREKA_TURN_WATCHDOG_TREE_MAX_WAIT_MS: '600000'
    })
    const service = new mod.default()
    const h = installWatchdogFetch({
      sid: 'ses-c1-failed',
      stateData: {
        session_id: 'ses-c1-failed',
        state: 'terminal',
        lifecycle: 'failed',
        terminal_resumable: null,
        terminal: { status: 'confirmed', confirmed: true, reason: 'failed', error_code: 'E_C1' },
        terminal_error_code: 'E_C1',
        terminal_confirmed: true,
        axes: fullAxes({ lifecycle: 'failed', terminal_resumable: null })
      }
    })
    const turn = subscribe(service, 'ses-c1-failed', 'cherry-c1-failed')
    try {
      expect(await settleOutcome(turn.promise, 2500), 'failed 终态保留失败关闭').toBe('rejected')
      expect(h.stateFetches).toBeGreaterThan(0)
      expect(h.interruptFetches, 'failed fail-close 保留 abort best-effort 行为').toBeGreaterThanOrEqual(1)
    } finally {
      turn.unsubscribe()
    }
  }, 15_000)

  it('awaiting-human：suspend_kind=question 来自 axes（无顶层 suspend_kind）⇒ 等待人类，不判 slow/不 abort', async () => {
    const mod = await loadModule({
      EUREKA_TURN_WATCHDOG_IDLE_MS: '20',
      EUREKA_TURN_WATCHDOG_MAX_BUSY_WINDOWS: '2',
      EUREKA_TURN_WATCHDOG_TREE_MAX_WAIT_MS: '600000'
    })
    const service = new mod.default()
    const h = installWatchdogFetch({
      sid: 'ses-c1-ah',
      stateData: {
        session_id: 'ses-c1-ah',
        state: 'running',
        terminal: { status: 'none' },
        terminal_confirmed: false,
        axes: fullAxes({ lifecycle: 'running', liveness: 'suspended', suspend_kind: 'question', terminal_resumable: null })
      }
    })
    const logs = await captureLogs()
    const chunks: Array<Record<string, any>> = []
    const turn = subscribe(service, 'ses-c1-ah', 'cherry-c1-ah', chunks)
    try {
      expect(await waitFor(() => h.stateFetches >= 4, 3000)).toBe(true)
      expect(await settleOutcome(turn.promise, 200), '等待人类不得 fail-close').toBe('pending')
      expect(h.interruptFetches, '不得 abort 核').toBe(0)
      expect(isRootPacingEscalation(chunks), '等待人类不得发 slow/unobservable root_pacing').toBe(false)
      expect(logs.warn.filter((l) => l.msg.includes('kernel slow/unobservable'))).toEqual([])
      expect(logs.info.filter((l) => l.msg.includes('awaiting human answer')).length).toBeGreaterThan(0)
    } finally {
      turn.unsubscribe()
    }
  }, 15_000)

  it('stalled（liveness=stalled，树空）⇒ 只升级/等待，不 abort', async () => {
    const mod = await loadModule({
      EUREKA_TURN_WATCHDOG_IDLE_MS: '20',
      EUREKA_TURN_WATCHDOG_MAX_BUSY_WINDOWS: '3',
      EUREKA_TURN_WATCHDOG_TREE_MAX_WAIT_MS: '600000'
    })
    const service = new mod.default()
    const h = installWatchdogFetch({
      sid: 'ses-c1-stalled',
      stateData: {
        session_id: 'ses-c1-stalled',
        state: 'running',
        terminal: { status: 'none' },
        terminal_confirmed: false,
        axes: fullAxes({ lifecycle: 'running', liveness: 'stalled', suspend_kind: null, terminal_resumable: null })
      }
    })
    const chunks: Array<Record<string, any>> = []
    const turn = subscribe(service, 'ses-c1-stalled', 'cherry-c1-stalled', chunks)
    try {
      expect(await waitFor(() => isRootPacingEscalation(chunks), 3000)).toBe(true)
      expect(await settleOutcome(turn.promise, 200)).toBe('pending')
      expect(h.stateFetches).toBeGreaterThan(0)
      expect(h.interruptFetches, 'stalled 不得 abort 核').toBe(0)
    } finally {
      turn.unsubscribe()
    }
  }, 15_000)
})

describe('C1 · lease_expired 仅 fencing（reclaimed 旧路径不再走三条 abort）', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
  })
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('reconcileTurnState(idle+lease_expired) ⇒ reclaimed + fencingOnly（非死亡/非终态丢失）+ 可续文案', async () => {
    const mod = await loadModule()
    const service = new mod.default()
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      if (isState(url)) {
        return jsonResponse({
          data: {
            session_id: 'ses-c1-fence',
            state: 'idle',
            terminal: { status: 'none' },
            terminal_confirmed: false,
            last_status_reason: 'lease_expired'
          }
        })
      }
      throw new Error(`unexpected fetch in test: ${url}`)
    })
    const detail: {
      failedMessage?: string
      leaseReclaimed?: boolean
      fencingOnly?: boolean
      reclaimReason?: string | null
    } = {}
    const outcome = await (
      service as unknown as {
        reconcileTurnState: (
          s: string,
          t: number,
          d?: typeof detail
        ) => Promise<string>
      }
    ).reconcileTurnState('ses-c1-fence', Date.now(), detail)
    expect(outcome).toBe('reclaimed')
    expect(detail.leaseReclaimed).toBe(true)
    expect(detail.fencingOnly).toBe(true)
    const message = String(detail.failedMessage)
    expect(message).toMatch(/租约回收/)
    expect(message).toMatch(/可续|中断\(可续\)/)
    expect(message).toMatch(/非死亡|fencing/)
    expect(message).not.toMatch(/终态丢失/)
    expect(message).not.toMatch(/按失败关闭/)
  })

  it('端到端：idle+lease_expired + 树空 ⇒ 升级等待 + pending（不 abort 核 / 不 reject）', async () => {
    const mod = await loadModule({
      EUREKA_TURN_WATCHDOG_IDLE_MS: '20',
      EUREKA_TURN_WATCHDOG_TREE_MAX_WAIT_MS: '600000',
      EUREKA_TURN_WATCHDOG_ESCALATE_MIN_INTERVAL_MS: '0'
    })
    const service = new mod.default()
    const h = installWatchdogFetch({
      sid: 'ses-c1-fence-e2e',
      stateData: {
        session_id: 'ses-c1-fence-e2e',
        state: 'idle',
        terminal: { status: 'none' },
        terminal_confirmed: false,
        last_status_reason: 'lease_expired'
      }
    })
    const chunks: Array<Record<string, any>> = []
    const turn = subscribe(service, 'ses-c1-fence-e2e', 'cherry-c1-fence-e2e', chunks)
    try {
      expect(await waitFor(() => isRootPacingEscalation(chunks), 3000), 'lease fencing 应升级等待').toBe(true)
      expect(await settleOutcome(turn.promise, 250), 'lease_expired 非死亡证据：不得 fail-close').toBe('pending')
      expect(h.interruptFetches, '不得 abort 核').toBe(0)
      expect(rootPacingContent(chunks)).toMatch(/租约回收|fencing|非死亡/)
      expect(h.stateFetches).toBeGreaterThan(0)
    } finally {
      turn.unsubscribe()
    }
  }, 15_000)
})

describe('C1 · task truth（settleTaskChildFromKernelState）canonical terminal_resumable 三态', () => {
  beforeEach(() => {
    hoisted.registerChildSession.mockReset()
    hoisted.listChildSessions.mockReset().mockResolvedValue([])
    hoisted.getKernelSessionMapping.mockReset().mockResolvedValue(undefined)
    hoisted.getSession.mockReset().mockResolvedValue(null)
    hoisted.ensureReady.mockResolvedValue(undefined)
  })
  afterEach(() => {
    vi.restoreAllMocks()
  })

  async function queryTaskStatus(
    sid: string,
    stateData: Record<string, unknown>
  ): Promise<{ ok: boolean; status?: string; decision?: string }> {
    vi.restoreAllMocks()
    const mod = await loadModule()
    mod.sessionRelay.register('kern_main', 'main', 'eureka')
    mod.sessionRelay.registerChildRelay(sid, 'cherry-task-c1', 'eureka', 'main')
    hoisted.getKernelSessionMapping.mockImplementation(async (id: string) => {
      if (id === 'cherry-task-c1') return { agentId: 'eureka', agentSessionId: sid }
      if (id === 'main') return { agentId: 'eureka', agentSessionId: 'kern_main' }
      return undefined
    })
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      if (isGovernance(url)) return jsonResponse({ data: { ok: false, message: '未找到子会话对应的上交记录' } })
      if (isState(url)) return jsonResponse({ data: stateData })
      if (isStatus(url)) return jsonResponse({ data: [] })
      if (isMessage(url)) return jsonResponse({ data: [] })
      if (/127\.0\.0\.1:\d+\/(?:api\/)?session(?:\?|$)/.test(url)) return jsonResponse({ data: [] })
      throw new Error(`unexpected fetch in test: ${url}`)
    })
    return mod.getGovernanceChildStatus('cherry-task-c1', 'main')
  }

  const baseTerminal = (overrides: Record<string, unknown> = {}) => ({
    state: 'terminal',
    terminal: { status: 'confirmed', confirmed: true, reason: 'interrupted' },
    terminal_confirmed: true,
    ...overrides
  })

  it('人类 2026-12-17 裁决改 Cherry C1：canonical interrupted(resumable=true) ⇒ status interrupted（非 running）+ terminal_resumable/resumable=true（已中断·可续非运行态）', async () => {
    const r = await queryTaskStatus(
      'ses_c1_tt_true',
      baseTerminal({
        session_id: 'ses_c1_tt_true',
        lifecycle: 'interrupted',
        terminal_resumable: true,
        axes: fullAxes({ lifecycle: 'interrupted', terminal_resumable: true })
      })
    )
    expect(r).toMatchObject({ ok: true, status: 'interrupted' })
    expect(r.status).not.toBe('running')
    expect((r as Record<string, unknown>).terminal_resumable).toBe(true)
    expect((r as Record<string, unknown>).resumable).toBe(true)
    expect(r.decision).toMatch(/已中断·可续/)
    expect(r.decision).toMatch(/显式 resume|不自动续跑/)
  })

  it('canonical interrupted(resumable=false) ⇒ interrupted + 附加字段 false（永久不可续，不冒充 succeeded）', async () => {
    const r = await queryTaskStatus(
      'ses_c1_tt_false',
      baseTerminal({
        session_id: 'ses_c1_tt_false',
        lifecycle: 'interrupted',
        terminal_resumable: false,
        axes: fullAxes({ lifecycle: 'interrupted', terminal_resumable: false })
      })
    )
    expect(r).toMatchObject({ ok: true, status: 'interrupted' })
    expect((r as Record<string, unknown>).terminal_resumable).toBe(false)
    expect((r as Record<string, unknown>).resumable).toBe(false)
    expect(r.status).not.toBe('succeeded')
  })

  it('canonical interrupted(resumable=null) ⇒ interrupted + 附加字段 null（不可判定非运行态，不臆测 true/false；人类 2026-12-17 裁决改 Cherry C1）', async () => {
    const r = await queryTaskStatus(
      'ses_c1_tt_null',
      baseTerminal({
        session_id: 'ses_c1_tt_null',
        lifecycle: 'interrupted',
        terminal_resumable: null,
        axes: fullAxes({ lifecycle: 'interrupted', terminal_resumable: null })
      })
    )
    expect(r).toMatchObject({ ok: true, status: 'interrupted' })
    expect((r as Record<string, unknown>).terminal_resumable).toBeNull()
    expect((r as Record<string, unknown>).resumable).toBeNull()
    expect(r.status).not.toBe('running')
    expect(r.status).not.toBe('succeeded')
    expect(r.status).not.toBe('failed')
  })

  it('legacy pre-1.3 interrupted（无 canonical 字段）保留 interrupted 映射（兼容既有调用）', async () => {
    const r = await queryTaskStatus('ses_c1_tt_legacy', baseTerminal({ session_id: 'ses_c1_tt_legacy' }))
    expect(r).toMatchObject({ ok: true, status: 'interrupted' })
    expect(r.status).not.toBe('succeeded')
  })

  it('canonical completed ⇒ succeeded；failed ⇒ failed', async () => {
    const done = await queryTaskStatus(
      'ses_c1_tt_done',
      baseTerminal({
        session_id: 'ses_c1_tt_done',
        lifecycle: 'completed',
        terminal: { status: 'confirmed', confirmed: true, reason: 'completed' },
        axes: fullAxes({ lifecycle: 'completed', terminal_resumable: null })
      })
    )
    expect(done).toMatchObject({ ok: true, status: 'succeeded' })

    const failed = await queryTaskStatus(
      'ses_c1_tt_fail',
      baseTerminal({
        session_id: 'ses_c1_tt_fail',
        lifecycle: 'failed',
        terminal: { status: 'confirmed', confirmed: true, reason: 'failed', error_code: 'E_C1_FAIL' },
        terminal_error_code: 'E_C1_FAIL',
        axes: fullAxes({ lifecycle: 'failed', terminal_resumable: null })
      })
    )
    expect(failed).toMatchObject({ ok: true, status: 'failed' })
  })
})

describe('C1 · subscribeTurn 事件路径 canonical interrupted 三态', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
  })
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('人类 2026-12-17 裁决改 Cherry C1：session.terminal interrupted(resumable=true)（显式 canonical 字段）⇒ 非运行态 reject（非成功；不等待自动续跑）', async () => {
    const mod = await loadModule({ EUREKA_TURN_WATCHDOG_IDLE_MS: '60000' })
    const service = new mod.default()
    const sse = createControlledSse()
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      if (url.endsWith('/api/event')) return sse.response
      if (isState(url)) {
        return jsonResponse({
          data: {
            session_id: 'ses-c1-ev-true',
            state: 'running',
            terminal: { status: 'none' },
            terminal_confirmed: false
          }
        })
      }
      throw new Error(`unexpected fetch in test: ${url}`)
    })
    const turn = subscribe(service, 'ses-c1-ev-true', 'cherry-c1-ev-true')
    let captured: unknown = null
    turn.promise.catch((e: unknown) => {
      captured = e
    })
    try {
      sse.push({
        id: 'evt_c1_int_true',
        type: 'session.terminal',
        sessionID: 'ses-c1-ev-true',
        seq: 1,
        terminal_reason: 'interrupted',
        data: {
          sessionID: 'ses-c1-ev-true',
          terminal_reason: 'interrupted',
          terminal_resumable: true,
          terminal: { status: 'confirmed', confirmed: true, reason: 'interrupted', resumable: true }
        }
      })
      expect(await settleOutcome(turn.promise, 1500), '可续中断事件应非运行态 reject（不得保持 pending/不得当成功完成）').toBe('rejected')
      expect(String((captured as Error)?.message)).toMatch(/已中断·可续|中断/)
      expect(String((captured as Error)?.message)).toMatch(/显式 resume|不自动续跑/)
    } finally {
      turn.unsubscribe()
    }
  }, 15_000)

  it('session.terminal interrupted(resumable=false)（显式 canonical 字段）⇒ reject 不可续，不按成功结算', async () => {
    const mod = await loadModule({ EUREKA_TURN_WATCHDOG_IDLE_MS: '60000' })
    const service = new mod.default()
    const sse = createControlledSse()
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      if (url.endsWith('/api/event')) return sse.response
      throw new Error(`unexpected fetch in test: ${url}`)
    })
    const turn = subscribe(service, 'ses-c1-ev-perm', 'cherry-c1-ev-perm')
    let captured: unknown = null
    turn.promise.catch((e: unknown) => {
      captured = e
    })
    try {
      sse.push({
        id: 'evt_c1_int_perm',
        type: 'session.terminal',
        sessionID: 'ses-c1-ev-perm',
        seq: 1,
        terminal_reason: 'interrupted',
        data: {
          sessionID: 'ses-c1-ev-perm',
          terminal_reason: 'interrupted',
          terminal_resumable: false,
          terminal: { status: 'confirmed', confirmed: true, reason: 'interrupted', resumable: false }
        }
      })
      expect(await settleOutcome(turn.promise, 1500)).toBe('rejected')
      expect(String((captured as Error)?.message)).toMatch(/不可续|中断/)
    } finally {
      turn.unsubscribe()
    }
  }, 15_000)
})
