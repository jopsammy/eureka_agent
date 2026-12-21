// W1b（2026-12-15）：task 类子会话核态真相优先（/state）
// 冻结口径：terminal_confirmed=true 且 reason∈completed/failed/interrupted → 直接终态；
// state/lifecycle=running → running（不被旧 coordinator/父 task part 压成 succeeded）；
// /state 失败/超时/不可达或 idle → 回退既有逻辑（不得降级成假终态）。
//
// 红先证：改前 `settleTaskChildFromKernelTruth` 不读 /state——terminal confirmed 仍被
// busy 表/父 task part running 压成 running；running 仍被旧 coordinator succeeded 压成 succeeded。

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

const kernelStateView = (overrides: Record<string, unknown> = {}) => ({
  data: {
    session_id: 'ses_task_1',
    state: 'idle',
    terminal: null,
    terminal_confirmed: false,
    ...overrides
  }
})

const confirmedTerminal = (reason: string) =>
  kernelStateView({
    state: 'terminal',
    terminal: { status: 'confirmed', confirmed: true, reason },
    terminal_confirmed: true
  })

/** 父会话消息投影：task tool part 状态（metadata.sessionId == 子核 id）。 */
const parentMessagesBody = (partStatus: string, childKernelId: string): { data: unknown[] } => ({
  data: [
    {
      id: 'msg_parent_1',
      type: 'assistant',
      time: { created: 2000 },
      content: [
        {
          type: 'tool',
          id: 'call_00',
          name: 'task',
          state: { status: partStatus },
          metadata: { sessionId: childKernelId, parentSessionId: 'ses_parent' }
        }
      ]
    }
  ]
})

interface FetchRoutes {
  governance?: () => Response | Promise<Response>
  state?: (url: string) => Response | Promise<Response>
  busy?: () => Response | Promise<Response>
  messages?: () => Response | Promise<Response>
}

function installFetchRouter(routes: FetchRoutes): {
  governanceHits: () => number
  stateHits: () => number
  busyHits: () => number
  messageHits: () => number
} {
  let governance = 0
  let state = 0
  let busy = 0
  let messages = 0
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
    const url = String(input)
    if (/\/api\/governance\/child\/[^/]+\/status$/.test(url)) {
      governance += 1
      return routes.governance
        ? routes.governance()
        : jsonResponse({ data: { ok: false, message: '未找到子会话对应的上交记录' } })
    }
    if (/\/api\/session\/[^/]+\/state$/.test(url)) {
      state += 1
      return routes.state
        ? routes.state(url)
        : jsonResponse({ data: { session_id: 'ses_task_1', state: 'idle', terminal: null, terminal_confirmed: false } })
    }
    if (/\/api\/session\/status$/.test(url)) {
      busy += 1
      return routes.busy ? routes.busy() : jsonResponse({ data: [] })
    }
    if (/\/api\/session\/[^/]+\/message$/.test(url)) {
      messages += 1
      return routes.messages ? routes.messages() : jsonResponse({ data: [] })
    }
    throw new Error(`unexpected fetch in test: ${url}`)
  })
  return {
    governanceHits: () => governance,
    stateHits: () => state,
    busyHits: () => busy,
    messageHits: () => messages
  }
}

describe('W1b task 类子会话核态真相优先（/state）', () => {
  let mod: Mod

  beforeEach(async () => {
    hoisted.registerChildSession.mockReset()
    hoisted.getKernelSessionMapping.mockReset()
    hoisted.getSession.mockReset().mockResolvedValue(null)
    hoisted.ensureReady.mockResolvedValue(undefined)
    mod = await loadModule()
    mod.sessionRelay.register('kern_main', 'main', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_task_1', 'cherry-task-1', 'eureka', 'main')
    hoisted.getKernelSessionMapping.mockImplementation(async (id: string) => {
      if (id === 'cherry-task-1') return { agentId: 'eureka', agentSessionId: 'ses_task_1' }
      if (id === 'main') return { agentId: 'eureka', agentSessionId: 'kern_main' }
      return undefined
    })
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('RED→GREEN：terminal_confirmed completed 压过 busy 表与父 task part running', async () => {
    const hits = installFetchRouter({
      state: () => jsonResponse(confirmedTerminal('completed')),
      busy: () => jsonResponse({ data: ['ses_task_1'] }),
      messages: () => jsonResponse(parentMessagesBody('running', 'ses_task_1'))
    })
    const r = await mod.getGovernanceChildStatus('cherry-task-1', 'main')
    expect(r).toMatchObject({ ok: true, status: 'succeeded' })
    expect(r.status).not.toBe('running')
    expect(hits.stateHits()).toBe(1)
    // 核终态优先：不再被 busy 表 / 父 task part 压回 running
    expect(hits.busyHits()).toBe(0)
    expect(hits.messageHits()).toBe(0)
  })

  it('terminal_confirmed failed / interrupted 直接返回对应终态（interrupted 不伪装 succeeded）', async () => {
    const hits = installFetchRouter({
      state: () => jsonResponse(confirmedTerminal('failed')),
      busy: () => jsonResponse({ data: ['ses_task_1'] })
    })
    const failed = await mod.getGovernanceChildStatus('cherry-task-1', 'main')
    expect(failed).toMatchObject({ ok: true, status: 'failed' })
    expect(hits.busyHits()).toBe(0)

    // 新模块实例隔离负缓存/单飞（避免同一链缓存干扰）
    vi.restoreAllMocks()
    mod = await loadModule()
    hoisted.getKernelSessionMapping.mockImplementation(async (id: string) =>
      id === 'cherry-task-1' ? { agentId: 'eureka', agentSessionId: 'ses_task_1' } : undefined
    )
    mod.sessionRelay.register('kern_main', 'main', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_task_1', 'cherry-task-1', 'eureka', 'main')
    installFetchRouter({
      state: () => jsonResponse(confirmedTerminal('interrupted')),
      busy: () => jsonResponse({ data: ['ses_task_1'] })
    })
    const interrupted = await mod.getGovernanceChildStatus('cherry-task-1', 'main')
    expect(interrupted).toMatchObject({ ok: true, status: 'interrupted' })
    expect(interrupted.status).not.toBe('succeeded')
  })

  it('RED→GREEN：核 /state running 优先于旧 coordinator succeeded', async () => {
    installFetchRouter({
      state: () => jsonResponse(kernelStateView({ state: 'running', terminal: null, terminal_confirmed: false }))
    })
    vi.spyOn(mod.childSessionCoordinator, 'getStatus').mockReturnValue({
      childSessionId: 'ses_task_1',
      state: 'succeeded'
    } as never)
    const r = await mod.getGovernanceChildStatus('cherry-task-1', 'main')
    expect(r).toMatchObject({ ok: true, status: 'running' })
  })

  it('lifecycle=running（state 为 idle）同样返回 running（W1a 透传四轴兼容）', async () => {
    installFetchRouter({
      state: () =>
        jsonResponse(kernelStateView({ state: 'idle', lifecycle: 'running', terminal: null, terminal_confirmed: false }))
    })
    const r = await mod.getGovernanceChildStatus('cherry-task-1', 'main')
    expect(r).toMatchObject({ ok: true, status: 'running' })
  })

  it('/state 失败（HTTP 503）回退既有逻辑（busy 命中 → running，不假终态）', async () => {
    const hits = installFetchRouter({
      state: () => jsonResponse({ error: { message: 'upstream unavailable' } }, 503),
      busy: () => jsonResponse({ data: ['ses_task_1'] })
    })
    const r = await mod.getGovernanceChildStatus('cherry-task-1', 'main')
    expect(r).toMatchObject({ ok: true, status: 'running' })
    expect(hits.stateHits()).toBe(1)
    expect(hits.busyHits()).toBe(1)
  })

  it('/state 网络异常回退既有逻辑（协调器 failed 仍生效）', async () => {
    installFetchRouter({
      state: () => {
        throw new Error('fetch failed')
      }
    })
    vi.spyOn(mod.childSessionCoordinator, 'getStatus').mockReturnValue({
      childSessionId: 'ses_task_1',
      state: 'failed',
      reason: 'human_aborted'
    } as never)
    const r = await mod.getGovernanceChildStatus('cherry-task-1', 'main')
    expect(r).toMatchObject({ ok: true, status: 'failed', decision: expect.stringContaining('人类中止') })
  })

  it('/state idle（未确认 terminal）按旧逻辑兜底：父 task part running ⇒ running（不误判完成）', async () => {
    hoisted.getSession.mockImplementation(async (_agentId: string, id: string) =>
      id === 'cherry-task-1'
        ? ({ id, parent_session_id: 'main', created_at: new Date().toISOString() } as never)
        : null
    )
    installFetchRouter({
      state: () => jsonResponse(kernelStateView({ state: 'idle', terminal: null, terminal_confirmed: false })),
      busy: () => jsonResponse({ data: [] }),
      messages: () => jsonResponse(parentMessagesBody('running', 'ses_task_1'))
    })
    const r = await mod.getGovernanceChildStatus('cherry-task-1', 'main')
    expect(r).toMatchObject({ ok: true, status: 'running' })
    expect(r.status).not.toBe('succeeded')
  })

  it('反激约束：每次反查恰一次 /state（无重试风暴）；负缓存命中后零新增', async () => {
    const hits = installFetchRouter({
      state: () => jsonResponse({ error: { message: 'bad' } }, 503),
      busy: () => jsonResponse({ data: ['ses_task_1'] })
    })
    for (let i = 0; i < 3; i++) {
      const r = await mod.getGovernanceChildStatus('cherry-task-1', 'main')
      expect(r).toMatchObject({ ok: true, status: 'running' })
    }
    expect(hits.stateHits()).toBe(3)
    expect(hits.busyHits()).toBe(3)

    // 全链失败 → KERNEL_UNREACHABLE 入 45s 负缓存；TTL 内再查不再打 /state/治理端点
    vi.restoreAllMocks()
    mod = await loadModule()
    hoisted.getKernelSessionMapping.mockImplementation(async (id: string) =>
      id === 'cherry-task-1' ? { agentId: 'eureka', agentSessionId: 'ses_task_1' } : undefined
    )
    mod.sessionRelay.register('kern_main', 'main', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_task_1', 'cherry-task-1', 'eureka', 'main')
    const failing = installFetchRouter({
      state: () => jsonResponse({ error: { message: 'bad' } }, 503),
      busy: () => jsonResponse({ error: { message: 'bad' } }, 503)
    })
    const first = await mod.getGovernanceChildStatus('cherry-task-1', 'main')
    expect(first).toMatchObject({ ok: false, error: { code: 'KERNEL_UNREACHABLE' } })
    const second = await mod.getGovernanceChildStatus('cherry-task-1', 'main')
    expect(second).toMatchObject({ ok: false, error: { code: 'KERNEL_UNREACHABLE' } })
    expect(failing.governanceHits()).toBe(1)
    expect(failing.stateHits()).toBe(1)
    expect(failing.busyHits()).toBe(1)
  })
})
