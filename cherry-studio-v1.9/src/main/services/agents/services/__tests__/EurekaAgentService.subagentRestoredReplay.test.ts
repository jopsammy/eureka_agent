// E51-c 二批（2026-10-03，变更档 20261003_模块0_会话复用残块锁修复E51c二批.md）：
// 会话级 fresh 孤立残块——「重放帧 vs live 帧」接缝打标（turn 内 handleSubagentStart）。
//
// 红先证（run_C21 形态）：kernel 会话映射加载重放历史子会话 session.created 帧 →
// 桥合成器（内存幂等集桥重启清零后判首见）合成 subagent-start（无配对 finish）→
// cherry turn 内 handleSubagentStart 反查缺位 → emitChunk rawValue 无「重放」区分信号 →
// 渲染层建 WRITING 块（createdAt=now）→ 逃逸 T1/T2 → delegatedRunning 恒真 → r2 锁。
//
// 接缝判据（与 reconcileTurnState:1370 同构，非新发明）：子会话核侧 time.created
// < turnStartedAt（本回合起点，subscribeTurn:1194）⇒ 非本回合 spawn ⇒ 历史重放。
// G1 守护（B21 形态）：本回合 spawn（time.created > turnStartedAt）与反查不可达
// 均不得打标（fail-closed toward live）。
//
// 模块加载纪律：与 timing.test.ts 同款（VITEST 守卫跳过自动接线；loadService
// resetModules + resetBeforeFirstPromptHandlers；mock 重依赖链 SessionService/
// OpenCodeKernelManager/apiServer utils）。核 session 记录 time.created 形状依据
// u0_kernel_adapter.py:512（「time ← info.time（含 created，单位毫秒）」实帧注释）。

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  registerChildSession: vi.fn(),
  ensureReady: vi.fn(),
  getKernelSessionMapping: vi.fn()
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
    registerChildSession: hoisted.registerChildSession,
    getKernelSessionMapping: hoisted.getKernelSessionMapping
  }
}))

import type { AgentStreamEvent } from '../../interfaces/AgentStreamInterface'

type KernelEvent = Record<string, unknown>

/** 受控 SSE：/api/event fetch 返回永不自结束的流，测试手动 push 事件帧（timing 同款）。 */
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
    push(event: KernelEvent) {
      controller.enqueue(encoder.encode(`data: ${JSON.stringify(event)}\n\n`))
    }
  }
}

const jsonResponse = (body: unknown, status = 200): Response =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })

// 窗口化判据标定（timing.test.ts 头注同款口径）：loopback fetch + 微任务链，
// 实测底噪 <100ms；N=2000ms 为 20x 安全余量。
async function waitFor(cond: () => boolean, windowMs = 2000, stepMs = 10): Promise<boolean> {
  const deadline = Date.now() + windowMs
  while (Date.now() < deadline) {
    if (cond()) return true
    await new Promise((r) => setTimeout(r, stepMs))
  }
  return cond()
}

const makeSession = (id: string) => ({ id, agent_id: 'eureka' }) as never

type EurekaModule = typeof import('../EurekaAgentService')

const envSnapshot = new Map<string, string | undefined>()

async function loadService(env: Record<string, string>): Promise<{
  mod: EurekaModule
  service: InstanceType<EurekaModule['default']>
}> {
  for (const [key, value] of Object.entries(env)) {
    if (!envSnapshot.has(key)) envSnapshot.set(key, process.env[key])
    process.env[key] = value
  }
  vi.resetModules()
  const mod = await import('../EurekaAgentService')
  const { resetBeforeFirstPromptHandlers } = await import('../../../idepanel/sessionBaseline')
  resetBeforeFirstPromptHandlers()
  return { mod, service: new mod.default() }
}

function restoreEnv(): void {
  for (const [key, value] of envSnapshot) {
    if (value === undefined) delete process.env[key]
    else process.env[key] = value
  }
  envSnapshot.clear()
}

const matchSessionCreate = (url: string, init?: RequestInit) =>
  url.endsWith('/api/session') && init?.method === 'POST'
const matchPrompt = (url: string) => /\/api\/session\/[^/]+\/prompt$/.test(url)
const matchMessages = (url: string) => /\/api\/session\/[^/]+\/message$/.test(url)

/** 核直连镜像端点（KERNEL_MIRROR_BASE_URL 缺省 http://127.0.0.1:4096）。 */
const matchKernelMirrorSession = (url: string) => /127\.0\.0\.1:4096\/session\/[^/]+$/.test(url)

function installFetchRouter(
  overrides: Array<{
    match: (url: string, init?: RequestInit) => boolean
    handle: (url: string, init?: RequestInit) => Promise<Response> | Response
  }>
) {
  const fetchMock = vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    const url = String(input)
    for (const o of overrides) {
      if (o.match(url, init)) return o.handle(url, init)
    }
    if (url.includes('127.0.0.1:7777')) return jsonResponse({})
    throw new Error(`unexpected fetch in test: ${url}`)
  })
  return fetchMock
}

/** 从 AgentStreamEvent 流中提取 subagent-start 委派块 raw chunk（timing 同款）。 */
const subagentStartChunks = (events: AgentStreamEvent[]): Array<Record<string, unknown>> =>
  events
    .filter(
      (e) =>
        e.type === 'chunk' &&
        (e as { chunk?: { type?: string; rawValue?: { type?: string } } }).chunk?.rawValue?.type === 'subagent-start'
    )
    .map((e) => (e as { chunk?: { rawValue?: Record<string, unknown> } }).chunk?.rawValue ?? {})

describe('E51-c 二批：turn 内 subagent-start 重放接缝打标（time.created vs turnStartedAt）', () => {
  const KERNEL_SESSION = 'ses-turn-rr'

  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
    hoisted.registerChildSession.mockResolvedValue('cherry-child-rr')
  })

  afterEach(() => {
    vi.restoreAllMocks()
    restoreEnv()
  })

  /** 驱动一个活动 turn（不推终态）并注入一条 subagent-start 合成帧（平铺归属键，F-Q turn 同形）。 */
  async function driveTurnAndPushStart(
    service: InstanceType<EurekaModule['default']>,
    sse: ReturnType<typeof createControlledSse>,
    childKernelId: string
  ): Promise<AgentStreamEvent[]> {
    const events: AgentStreamEvent[] = []
    const stream = await service.invoke('复用会话 prompt', makeSession('cherry-rr'), new AbortController())
    stream.on('data', (e) => events.push(e))
    await waitFor(() => events.some((e) => e.type === 'chunk'))
    sse.push({
      type: 'subagent-start',
      sessionID: KERNEL_SESSION,
      parentSessionId: KERNEL_SESSION,
      childSessionId: childKernelId,
      ref: `task_${childKernelId}`,
      subagent: { name: 'eureka', kind: 'task' },
      task: '统计 .py 文件数 (@eureka subagent)'
    })
    return events
  }

  /** 标准路由：invoke 链 + 4096 反查（childKernelSessionRecord 可注入 time.created）+ T-03 治理反查 not ok。 */
  function installRouter(
    sse: ReturnType<typeof createControlledSse>,
    kernelSessionRecord: () => Record<string, unknown>
  ) {
    installFetchRouter([
      { match: (url) => url.endsWith('/api/event'), handle: () => sse.response },
      { match: matchSessionCreate, handle: () => jsonResponse({ data: { id: KERNEL_SESSION } }) },
      { match: matchPrompt, handle: () => jsonResponse({}) },
      { match: matchMessages, handle: () => jsonResponse({ data: [] }) },
      { match: matchKernelMirrorSession, handle: () => jsonResponse(kernelSessionRecord()) },
      {
        match: (url) => /\/api\/governance\/child\/[^/]+\/status$/.test(url),
        handle: () => jsonResponse({ data: { ok: false } })
      }
    ])
  }

  /** 收尾：推回合终态关闭流（防看门狗泄漏干扰后续用例）。 */
  async function finishTurn(sse: ReturnType<typeof createControlledSse>, events: AgentStreamEvent[]): Promise<void> {
    sse.push({ type: 'session.next.step.ended', sessionID: KERNEL_SESSION, data: { finish: 'stop' } })
    await waitFor(() => events.some((e) => e.type === 'complete'))
  }

  it('R1 红→绿：子会话 time.created 早于 turnStartedAt（历史重放）⇒ raw chunk 带 restored:true', async () => {
    const { service } = await loadService({ EUREKA_TURN_WATCHDOG_IDLE_MS: '60000' })
    const sse = createControlledSse()
    // 核真相源：该子会话创建于 1 小时前（历史子会话——kernel 会话映射加载重放而来）
    installRouter(sse, () => ({
      id: 'ses_child_hist',
      title: '统计 .py 文件数 (@eureka subagent)',
      parentID: KERNEL_SESSION,
      time: { created: Date.now() - 3_600_000, updated: Date.now() - 3_500_000 }
    }))

    const events = await driveTurnAndPushStart(service, sse, 'ses_child_hist')
    // 窗口化判据：登记（registerChildSession mock 微任务）+ 反查 + emitChunk，底噪 <100ms，20x 余量
    const chunkSeen = await waitFor(() => subagentStartChunks(events).length >= 1)
    expect(chunkSeen).toBe(true)

    const rv = subagentStartChunks(events)[0]
    // 红锚（修复前）：rawValue 无 restored 字段（undefined）——重放帧与 live 帧同形投递，
    // 渲染层只能建 WRITING 块（run_C21：5 块恒 writing → delegatedRunning 恒真 → r2 锁）
    expect(rv.restored).toBe(true)

    await finishTurn(sse, events)
  }, 15_000)

  it('G1m 守护：本回合 spawn（time.created > turnStartedAt）⇒ 不得打标（保持 live 投递）', async () => {
    const { service } = await loadService({ EUREKA_TURN_WATCHDOG_IDLE_MS: '60000' })
    const sse = createControlledSse()
    // 核真相源：子会话创建于本回合内（live spawn——路由 handle 时求 now，必然 > turnStartedAt）
    installRouter(sse, () => ({
      id: 'ses_child_live',
      title: '统计 .py 文件数 (@eureka subagent)',
      parentID: KERNEL_SESSION,
      time: { created: Date.now(), updated: Date.now() }
    }))

    const events = await driveTurnAndPushStart(service, sse, 'ses_child_live')
    expect(await waitFor(() => subagentStartChunks(events).length >= 1)).toBe(true)

    const rv = subagentStartChunks(events)[0]
    // G1（B21 形态）：真 live 委派帧零变化——restored 不得在场（fail 侧宁可漏标不可误标）
    expect(rv.restored).toBeUndefined()
    // live 形态其余载荷不变（childSessionId = 登记回填的 Cherry id）
    expect(rv.childSessionId).toBe('cherry-child-rr')

    await finishTurn(sse, events)
  }, 15_000)

  it('G1m2 守护：核反查不可达 ⇒ fail-closed toward live，不得打标', async () => {
    const { service } = await loadService({ EUREKA_TURN_WATCHDOG_IDLE_MS: '60000' })
    const sse = createControlledSse()
    installFetchRouter([
      { match: (url) => url.endsWith('/api/event'), handle: () => sse.response },
      { match: matchSessionCreate, handle: () => jsonResponse({ data: { id: KERNEL_SESSION } }) },
      { match: matchPrompt, handle: () => jsonResponse({}) },
      { match: matchMessages, handle: () => jsonResponse({ data: [] }) },
      // 注入：核直连反查不可达（连接拒绝）——判定必须 fail-closed（false = 按 live 投递）
      { match: matchKernelMirrorSession, handle: () => Promise.reject(new Error('connect ECONNREFUSED 127.0.0.1:4096')) },
      {
        match: (url) => /\/api\/governance\/child\/[^/]+\/status$/.test(url),
        handle: () => jsonResponse({ data: { ok: false } })
      }
    ])

    const events = await driveTurnAndPushStart(service, sse, 'ses_child_unreach')
    expect(await waitFor(() => subagentStartChunks(events).length >= 1)).toBe(true)

    const rv = subagentStartChunks(events)[0]
    // G1：反查不可达不是「历史重放」的证据——不得以此打标（防误杀 kernel 抖动窗口内的真 live）
    expect(rv.restored).toBeUndefined()

    await finishTurn(sse, events)
  }, 15_000)
})

