// C1 裁决（人类 2026-12-17 裁决「改 Cherry C1（推荐）」）：
// canonical `lifecycle=interrupted`（含 terminal_resumable=true/false/null）一律不得映射为
// `status:'running'`（不冒充运行中 / 不等待自动续跑）；resumable=true 呈现为「已中断·可续」
// 非运行态；内核 W2 语义不变（不自动续跑），仅人工 / 显式 resume 才跑。
//
// 红先证：改前 `interrupted(resumable=true)` 返回 status:'running'、协调器 live 终态保持
// running、T-03 不沉降；本文件对改前实现必红，修改后转绿。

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

const isState = (url: string) => /\/api\/session\/[^/]+\/state$/.test(url)
const isStatus = (url: string) => /\/api\/session\/status(\?|$)/.test(url)
const isGovernance = (url: string) => /\/api\/governance\/child\/[^/]+\/status$/.test(url)
const isMessage = (url: string) => /\/api\/session\/[^/]+\/message$/.test(url)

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

const baseTerminal = (overrides: Record<string, unknown> = {}) => ({
  state: 'terminal',
  terminal: { status: 'confirmed', confirmed: true, reason: 'interrupted' },
  terminal_confirmed: true,
  ...overrides
})

async function waitFor(pred: () => boolean, timeoutMs = 1500): Promise<boolean> {
  const t0 = Date.now()
  while (Date.now() - t0 < timeoutMs) {
    if (pred()) return true
    await new Promise((r) => setTimeout(r, 10))
  }
  return pred()
}

describe('C1 裁决（2026-12-17）· task truth interrupted 非运行态 + 附加字段透传', () => {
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
  ): Promise<{
    ok: boolean
    status?: string
    decision?: string
    terminal_resumable?: boolean | null
    resumable?: boolean | null
  }> {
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
    return mod.getGovernanceChildStatus('cherry-task-c1', 'main') as Promise<{
      ok: boolean
      status?: string
      decision?: string
      terminal_resumable?: boolean | null
      resumable?: boolean | null
    }>
  }

  it('RED→GREEN interrupted(resumable=true) ⇒ status interrupted（非 running）+ 双附加字段 + 渲染层 blocked', async () => {
    const r = await queryTaskStatus(
      'ses_c1_rule_true',
      baseTerminal({
        session_id: 'ses_c1_rule_true',
        lifecycle: 'interrupted',
        terminal_resumable: true,
        axes: fullAxes({ lifecycle: 'interrupted', terminal_resumable: true })
      })
    )
    expect(r).toMatchObject({ ok: true, status: 'interrupted' })
    expect(r.status).not.toBe('running')
    expect(r.status).not.toBe('succeeded')
    expect(r.terminal_resumable).toBe(true)
    expect(r.resumable).toBe(true)
    expect(r.decision).toMatch(/已中断·可续/)
    expect(r.decision).toMatch(/显式 resume|不自动续跑/)
    expect(r.decision).not.toMatch(/等待自动续跑/)

    const renderer = (await import(
      '../../../../../renderer/src/services/subagent/subagentState' as string
    )) as {
      readCanonicalResumable: (v: unknown) => boolean | null | undefined
      mapMadokaStatus: (s?: string | null, resumable?: boolean | null) => { to: string } | null
    }
    const resumable = renderer.readCanonicalResumable(r)
    expect(resumable).toBe(true)
    expect(
      renderer.mapMadokaStatus(r.status, typeof resumable === 'boolean' ? resumable : null)
    ).toEqual({ to: 'blocked' })
  })

  it('RED→GREEN interrupted(resumable=false) ⇒ status interrupted + 附加字段 false（永久不可续）', async () => {
    const r = await queryTaskStatus(
      'ses_c1_rule_false',
      baseTerminal({
        session_id: 'ses_c1_rule_false',
        lifecycle: 'interrupted',
        terminal_resumable: false,
        axes: fullAxes({ lifecycle: 'interrupted', terminal_resumable: false })
      })
    )
    expect(r).toMatchObject({ ok: true, status: 'interrupted' })
    expect(r.terminal_resumable).toBe(false)
    expect(r.resumable).toBe(false)
    expect(r.decision).toMatch(/永久不可续/)
    expect(r.status).not.toBe('running')
  })

  it('RED→GREEN interrupted(resumable=null) ⇒ status interrupted（非运行）+ 附加字段 null 显式在场（复核 F1/F2 收口）', async () => {
    const r = await queryTaskStatus(
      'ses_c1_rule_null',
      baseTerminal({
        session_id: 'ses_c1_rule_null',
        lifecycle: 'interrupted',
        terminal_resumable: null,
        axes: fullAxes({ lifecycle: 'interrupted', terminal_resumable: null })
      })
    )
    expect(r).toMatchObject({ ok: true, status: 'interrupted' })
    expect(r.status).not.toBe('running')
    expect('terminal_resumable' in r).toBe(true)
    expect('resumable' in r).toBe(true)
    expect(r.terminal_resumable).toBeNull()
    expect(r.resumable).toBeNull()
  })

  it('legacy 无 canonicalSignal ⇒ 保持 interrupted 非运行（不新增臆造字段）', async () => {
    const r = await queryTaskStatus('ses_c1_rule_legacy', baseTerminal({ session_id: 'ses_c1_rule_legacy' }))
    expect(r).toMatchObject({ ok: true, status: 'interrupted' })
    expect(r.status).not.toBe('running')
    expect(r.status).not.toBe('succeeded')
  })
})

describe('C1 裁决（2026-12-17）· 协调器 live 终态 interrupted 不再保持 running', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
  })
  afterEach(() => {
    vi.restoreAllMocks()
  })

  const dispatch = (mod: Mod, event: unknown): void => {
    ;(mod.globalEventStream as unknown as { dispatch: (e: unknown) => void }).dispatch(event)
  }

  it('RED→GREEN interrupted(resumable=true) ⇒ 协调器非运行（unknown 投影，不冒充 succeeded/failed/cancelled）且可新 run', async () => {
    const mod = await loadModule()
    expect((await mod.childSessionCoordinator.start('ses_c1_live_true')).ok).toBe(true)
    dispatch(mod, {
      type: 'session.terminal',
      sessionID: 'ses_c1_live_true',
      seq: 1,
      terminal_reason: 'interrupted',
      data: {
        sessionID: 'ses_c1_live_true',
        terminal_reason: 'interrupted',
        terminal_resumable: true,
        terminal: { status: 'confirmed', confirmed: true, reason: 'interrupted', resumable: true }
      }
    })
    const status = mod.childSessionCoordinator.getStatus('ses_c1_live_true')
    expect(status.state).not.toBe('running')
    expect(status.state).not.toBe('succeeded')
    expect(status.state).not.toBe('failed')
    expect(status.state).not.toBe('cancelled')
    expect(status.state).toBe('unknown')
    expect(mod.childSessionCoordinator.isSubscribed('ses_c1_live_true')).toBe(false)

    // 显式 resume / 新 run 仍可起步（终态墓碑复位）
    expect((await mod.childSessionCoordinator.start('ses_c1_live_true')).ok).toBe(true)
    expect(mod.childSessionCoordinator.getStatus('ses_c1_live_true').state).toBe('running')
  })

  it('RED→GREEN interrupted(resumable=null 显式) ⇒ 协调器非运行（不保持 running）', async () => {
    const mod = await loadModule()
    expect((await mod.childSessionCoordinator.start('ses_c1_live_null')).ok).toBe(true)
    dispatch(mod, {
      type: 'session.terminal',
      sessionID: 'ses_c1_live_null',
      seq: 1,
      terminal_reason: 'interrupted',
      data: {
        sessionID: 'ses_c1_live_null',
        terminal_reason: 'interrupted',
        terminal_resumable: null,
        terminal: { status: 'confirmed', confirmed: true, reason: 'interrupted' }
      }
    })
    const status = mod.childSessionCoordinator.getStatus('ses_c1_live_null')
    expect(status.state).not.toBe('running')
    expect(status.state).not.toBe('succeeded')
    expect(status.state).toBe('unknown')
  })

  it('interrupted(resumable=false) ⇒ cancelled（永久不可续，非 running）', async () => {
    const mod = await loadModule()
    expect((await mod.childSessionCoordinator.start('ses_c1_live_false')).ok).toBe(true)
    dispatch(mod, {
      type: 'session.terminal',
      sessionID: 'ses_c1_live_false',
      seq: 1,
      terminal_reason: 'interrupted',
      data: {
        sessionID: 'ses_c1_live_false',
        terminal_reason: 'interrupted',
        terminal_resumable: false,
        terminal: { status: 'confirmed', confirmed: true, reason: 'interrupted', resumable: false }
      }
    })
    expect(mod.childSessionCoordinator.getStatus('ses_c1_live_false').state).toBe('cancelled')
  })
})

describe('C1 裁决（2026-12-17）· T-03 startChildStreamBridge 对 status=interrupted 的处理', () => {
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

  async function bridgeWithState(
    sid: string,
    cherryId: string,
    stateData: Record<string, unknown>,
    mod: Mod
  ): Promise<void> {
    mod.sessionRelay.register(`kern_${sid}`, `main_${sid}`, 'eureka')
    mod.sessionRelay.registerChildRelay(sid, cherryId, 'eureka', `main_${sid}`)
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      if (isGovernance(url)) return jsonResponse({ data: { ok: false, message: '未找到子会话对应的上交记录' } })
      if (isState(url)) return jsonResponse({ data: stateData })
      if (isStatus(url)) return jsonResponse({ data: [] })
      if (isMessage(url)) return jsonResponse({ data: [] })
      if (/127\.0\.0\.1:\d+\/(?:api\/)?session(?:\?|$)/.test(url)) return jsonResponse({ data: [] })
      throw new Error(`unexpected fetch in test: ${url}`)
    })
    mod.sessionRelay.startChildStreamBridge(sid, cherryId, 'eureka')
  }

  it('RED→GREEN interrupted(resumable=true) ⇒ T-03 沉降非运行（不 succeeded/failed、不保持 running）', async () => {
    const sid = 'ses_t03_true'
    const mod = await loadModule()
    await bridgeWithState(
      sid,
      'cherry_t03_true',
      baseTerminal({
        session_id: sid,
        lifecycle: 'interrupted',
        terminal_resumable: true,
        axes: fullAxes({ lifecycle: 'interrupted', terminal_resumable: true })
      }),
      mod
    )
    expect(await waitFor(() => mod.childSessionCoordinator.getStatus(sid).state !== 'running')).toBe(true)
    const status = mod.childSessionCoordinator.getStatus(sid)
    expect(status.state).not.toBe('running')
    expect(status.state).not.toBe('succeeded')
    expect(status.state).not.toBe('failed')
    expect(status.state).toBe('unknown')
  })

  it('RED→GREEN interrupted(resumable=false) ⇒ T-03 沉降 cancelled（非 running/succeeded）', async () => {
    const sid = 'ses_t03_false'
    const mod = await loadModule()
    await bridgeWithState(
      sid,
      'cherry_t03_false',
      baseTerminal({
        session_id: sid,
        lifecycle: 'interrupted',
        terminal_resumable: false,
        axes: fullAxes({ lifecycle: 'interrupted', terminal_resumable: false })
      }),
      mod
    )
    expect(await waitFor(() => mod.childSessionCoordinator.getStatus(sid).state !== 'running')).toBe(true)
    const status = mod.childSessionCoordinator.getStatus(sid)
    expect(status.state).toBe('cancelled')
    expect(status.state).not.toBe('succeeded')
  })
})
