// 时序故障注入测试族 Batch 2 Wave 3（2026-08-27）：Cherry 主进程事件流 5 条真实缺陷
// （T-01/T-02/T-03/T-13/T-14）先红后绿用例。父锚点：
// .trae/documents/20260827_模块0_时序故障注入测试族立项.md
//
// 独立成文件理由：既有 EurekaAgentService.governance.test.ts 仅测 governanceQuestion
// 纯函数、不加载 EurekaAgentService 类本体；本族用例必须 import 类本体并 mock 重依赖链
// （SessionService 数据库绑定 / OpenCodeKernelManager 核进程管理 / apiServer utils），
// 混入既有文件会改变其模块加载面，故独立。
//
// 窗口化判据（立项 §三.4）：所有「不得永久悬挂」断言转写为有限窗口判据。
// 本文件统一窗口 N=2000ms（看门狗/对账路径均为 loopback fetch + 毫秒级定时器，
// P99 远低于 100ms，2000ms 为 20x 余量）；T-13 停止确认闭环 N=4000ms
// （200ms×10 轮询 + 余量）。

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

/** 受控 SSE 响应：/api/event fetch 返回永不自结束的流，测试手动 push 事件帧。 */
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

/** 轮询等待条件成立；窗口内不成立返回 false（窗口化判据，不抛超时悬挂）。 */
async function waitFor(cond: () => boolean, windowMs: number, stepMs = 10): Promise<boolean> {
  const deadline = Date.now() + windowMs
  while (Date.now() < deadline) {
    if (cond()) return true
    await new Promise((r) => setTimeout(r, stepMs))
  }
  return cond()
}

const makeSession = (id: string) => ({ id, agent_id: 'eureka' }) as never

type TimingModule = typeof import('../EurekaAgentService')

/** loadService 设置的 env 键快照（afterEach 还原，防跨用例泄漏——窗口常量在用例间必须独立）。 */
const envSnapshot = new Map<string, string | undefined>()

/** 每用例独立模块实例（resetModules）：全局单例 globalEventStream/childSessionCoordinator 隔离。 */
async function loadService(env: Record<string, string>): Promise<{
  mod: TimingModule
  service: InstanceType<TimingModule['default']>
}> {
  for (const [key, value] of Object.entries(env)) {
    if (!envSnapshot.has(key)) envSnapshot.set(key, process.env[key])
    process.env[key] = value
  }
  vi.resetModules()
  const mod = await import('../EurekaAgentService')
  // S4.5 T14 Batch 2：模块加载即执行 idepanel wiring（E18 基线前置注册）——
  // 时序用例不测基线，注销 handler 防 invoke 前置对工程根做全量枚举拖慢用例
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

/** 标准 fetch 路由：session 创建/prompt 成功，7777 调试端点吞掉，其余由 override 接管。 */
function installFetchRouter(overrides: Array<{ match: (url: string, init?: RequestInit) => boolean; handle: (url: string, init?: RequestInit) => Promise<Response> | Response }>) {
  const fetchMock = vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    const url = String(input)
    for (const o of overrides) {
      if (o.match(url, init)) return o.handle(url, init)
    }
    if (url.includes('127.0.0.1:7777')) return jsonResponse({})
    // E51-c 二批连带：turn 内 handleSubagentStart 新增核直连反查（isRestoredSubagentStart
    // → GET :4096/session/:id）。兜底返回无 time 的最小体 ⇒ timeCreated 缺省 ⇒ 判定
    // fail-closed（live）——既有用例行为不变；router 契约显式化（非断言放宽）。
    if (/127\.0\.0\.1:4096\/session\/[^/]+$/.test(url)) return jsonResponse({ data: { id: 'mirrored' } })
    throw new Error(`unexpected fetch in test: ${url}`)
  })
  return fetchMock
}

const matchSessionCreate = (url: string, init?: RequestInit) =>
  url.endsWith('/api/session') && init?.method === 'POST'
const matchPrompt = (url: string, _init?: RequestInit) => /\/api\/session\/[^/]+\/prompt$/.test(url)
const matchMessages = (url: string) => /\/api\/session\/[^/]+\/message$/.test(url)
// D3 / W4-02（2026-11-26）：看门狗对账证据源改为 canonical `/state`（不再重放 `/message`）。
const matchState = (url: string) => /\/api\/session\/[^/]+\/state$/.test(url)
/** canonical `/state` 终态视图应答（confirmed terminal）——看门狗直接判 completed。 */
const stateTerminalConfirmed = (sessionId: string) =>
  jsonResponse({
    data: {
      session_id: sessionId,
      state: 'terminal',
      terminal: { status: 'confirmed', confirmed: true, confirmed_at: new Date().toISOString() },
      terminal_confirmed: true
    }
  })

describe('T-01 回合终态丢失看门狗（subscribeTurn 永久悬挂）', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
  })
  afterEach(() => {
    vi.restoreAllMocks()
    restoreEnv()
  })

  it('终态事件丢失但核侧已完成：看门狗窗口内主动对账并正常收口（不悬挂）', async () => {
    const { service } = await loadService({
      EUREKA_TURN_WATCHDOG_IDLE_MS: '120',
      EUREKA_TURN_RECONCILE_TIMEOUT_MS: '500'
    })
    const sse = createControlledSse()
    let stateFetches = 0
    installFetchRouter([
      { match: (url) => url.endsWith('/api/event'), handle: () => sse.response },
      { match: matchSessionCreate, handle: () => jsonResponse({ data: { id: 'ses-t01' } }) },
      { match: matchPrompt, handle: () => jsonResponse({}) },
      {
        match: matchState,
        handle: () => {
          stateFetches += 1
          // D3（W4-02）：证据源 = canonical `/state` 终态视图（confirmed terminal ⇒ 回合已终结）。
          return stateTerminalConfirmed('ses-t01')
        }
      }
    ])

    const events: AgentStreamEvent[] = []
    const stream = await service.invoke('测试 prompt', makeSession('cherry-t01'), new AbortController())
    stream.on('data', (e) => events.push(e))

    // 等待 SSE 订阅建立后只推 delta、永发终态（注入：终态事件丢失）
    await waitFor(() => events.some((e) => e.type === 'chunk'), 1000)
    sse.push({ type: 'session.next.text.delta', sessionID: 'ses-t01', data: { delta: 'chunk' } })

    // 窗口化判据：N=2000ms（看门狗 120ms + 对账 loopback，20x 余量）内必须经对账收口
    const completed = await waitFor(() => events.some((e) => e.type === 'complete'), 2000)
    // 红归因锚（D3 改前：重放 /message，canonical 证据源未接）：completed=false 且 stateFetches=0
    expect(completed).toBe(true)
    expect(stateFetches).toBeGreaterThanOrEqual(1)
    expect(events.some((e) => e.type === 'error')).toBe(false)
  })

  it('终态丢失且桥接不可达（核活但不可观测）：升级人类 + 继续等，不 fail-close 杀', async () => {
    const { service } = await loadService({
      EUREKA_TURN_WATCHDOG_IDLE_MS: '120',
      EUREKA_TURN_RECONCILE_TIMEOUT_MS: '500',
      EUREKA_TURN_WATCHDOG_RETRY_BASE_MS: '30',
      EUREKA_TURN_WATCHDOG_ESCALATE_MIN_INTERVAL_MS: '0'
    })
    const sse = createControlledSse()
    let stateFetches = 0
    installFetchRouter([
      { match: (url) => url.endsWith('/api/event'), handle: () => sse.response },
      { match: matchSessionCreate, handle: () => jsonResponse({ data: { id: 'ses-t01x' } }) },
      { match: matchPrompt, handle: () => jsonResponse({}) },
      {
        match: matchState,
        handle: () => {
          stateFetches += 1
          throw new Error('ConnectionAbortedError: connection aborted (probe timeout)')
        }
      }
    ])

    const events: AgentStreamEvent[] = []
    const stream = await service.invoke('测试 prompt', makeSession('cherry-t01x'), new AbortController())
    stream.on('data', (e) => events.push(e))

    await waitFor(() => events.some((e) => e.type === 'chunk'), 1000)
    sse.push({ type: 'session.next.text.delta', sessionID: 'ses-t01x', data: { delta: 'chunk' } })

    // P3（2026-12-12）：不可观测 ≠ 死——重试用尽后升级（root_pacing）+ 继续等，不 error。
    const escalated = await waitFor(
      () => JSON.stringify(events).includes('root_pacing'),
      3000
    )
    expect(escalated, '不可观测必须升级人类信号（root_pacing）而非静默杀').toBe(true)
    expect(stateFetches).toBeGreaterThanOrEqual(3) // 对账确实发生（器械自检）
    expect(events.some((e) => e.type === 'error'), 'P3：不得 fail-close').toBe(false)
    expect(events.some((e) => e.type === 'complete')).toBe(false)
  })

  it('核侧持续 busy（回合未结束）：看门狗对账不得误收口，后续真实终态正常生效', async () => {
    const { service } = await loadService({
      EUREKA_TURN_WATCHDOG_IDLE_MS: '100',
      EUREKA_TURN_RECONCILE_TIMEOUT_MS: '500'
    })
    const sse = createControlledSse()
    let stateFetches = 0
    installFetchRouter([
      { match: (url) => url.endsWith('/api/event'), handle: () => sse.response },
      { match: matchSessionCreate, handle: () => jsonResponse({ data: { id: 'ses-t01b' } }) },
      { match: matchPrompt, handle: () => jsonResponse({}) },
      {
        match: matchState,
        handle: () => {
          stateFetches += 1
          // D3：canonical `/state` = running（核仍在推进，回合未结束）⇒ busy（重臂，不收口）
          return jsonResponse({
            data: {
              session_id: 'ses-t01b',
              state: 'running',
              terminal: { status: 'none' },
              terminal_confirmed: false
            }
          })
        }
      }
    ])

    const events: AgentStreamEvent[] = []
    const stream = await service.invoke('测试 prompt', makeSession('cherry-t01b'), new AbortController())
    stream.on('data', (e) => events.push(e))

    await waitFor(() => events.some((e) => e.type === 'chunk'), 1000)
    sse.push({ type: 'session.next.text.delta', sessionID: 'ses-t01b', data: { delta: 'chunk' } })

    // 两个看门狗窗口内对账 >= 2 次且不得收口（busy ≠ 终态）
    const reconciled = await waitFor(() => stateFetches >= 2, 2000)
    // 红归因锚（未修复时）：stateFetches=0——无 canonical 对账机制
    expect(reconciled).toBe(true)
    expect(events.some((e) => e.type === 'complete' || e.type === 'error')).toBe(false)

    // 真实终态到达即正常收口（修复不破坏既有事件路径）
    sse.push({ type: 'session.next.step.ended', sessionID: 'ses-t01b', data: { finish: 'stop' } })
    const completed = await waitFor(() => events.some((e) => e.type === 'complete'), 2000)
    expect(completed).toBe(true)
  })
})

describe('T-02 invoke 建连窗口丢事件（prompt 先于 SSE 建连下发）', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
  })
  afterEach(() => {
    vi.restoreAllMocks()
    restoreEnv()
  })

  it('prompt 必须在全局 SSE 建连完成后才下发', async () => {
    const { service } = await loadService({})
    const sse = createControlledSse()
    let sseResponded = false
    let sseResolve!: () => void
    let promptCalled = false
    let promptBeforeConnect = false
    installFetchRouter([
      {
        match: (url) => url.endsWith('/api/event'),
        // 延迟建连 mock：连接响应由测试手动放行（结构性制造建连窗口）
        handle: () =>
          new Promise<Response>((res) => {
            sseResolve = () => {
              sseResponded = true
              res(sse.response)
            }
          })
      },
      { match: matchSessionCreate, handle: () => jsonResponse({ data: { id: 'ses-t02' } }) },
      {
        match: matchPrompt,
        handle: () => {
          promptCalled = true
          if (!sseResponded) promptBeforeConnect = true
          return jsonResponse({})
        }
      },
      { match: matchMessages, handle: () => jsonResponse({ data: [] }) }
    ])

    const events: AgentStreamEvent[] = []
    const stream = await service.invoke('测试 prompt', makeSession('cherry-t02'), new AbortController())
    stream.on('data', (e) => events.push(e))

    // 窗口化判据：建连未放行的 150ms 观察窗内 prompt 不得下发
    // （invoke 全链路 mock 均为微任务级，150ms 足够 red 实现的同步下发路径走完）
    await new Promise((r) => setTimeout(r, 150))
    // 红归因锚（未修复时）：promptCalled=true 且 promptBeforeConnect=true——prompt 先于建连发出
    expect({ promptCalled, promptBeforeConnect }).toEqual({ promptCalled: false, promptBeforeConnect: false })

    // 放行建连，prompt 随后才允许下发
    sseResolve()
    const promptSent = await waitFor(() => promptCalled, 2000)
    expect(promptSent).toBe(true)
    expect(promptBeforeConnect).toBe(false)

    // 收尾：推真实终态，确认回合正常收口
    sse.push({ type: 'session.next.step.ended', sessionID: 'ses-t02', data: { finish: 'stop' } })
    const completed = await waitFor(() => events.some((e) => e.type === 'complete'), 2000)
    expect(completed).toBe(true)
  })

  it('建连失败（HTTP 500）：prompt 不得下发，调用以 error 终态失败关闭', async () => {
    const { service } = await loadService({ EUREKA_SSE_CONNECT_TIMEOUT_MS: '500' })
    let promptCalled = false
    installFetchRouter([
      { match: (url) => url.endsWith('/api/event'), handle: () => new Response('boom', { status: 500 }) },
      { match: matchSessionCreate, handle: () => jsonResponse({ data: { id: 'ses-t02f' } }) },
      {
        match: matchPrompt,
        handle: () => {
          promptCalled = true
          return jsonResponse({})
        }
      },
      { match: matchMessages, handle: () => jsonResponse({ data: [] }) }
    ])

    const events: AgentStreamEvent[] = []
    const stream = await service.invoke('测试 prompt', makeSession('cherry-t02f'), new AbortController())
    stream.on('data', (e) => events.push(e))

    // 窗口化判据：N=2000ms 内必须失败关闭（建连失败为微任务级，20x 余量）
    const errored = await waitFor(() => events.some((e) => e.type === 'error'), 2000)
    // 红归因锚（未修复时）：errored=false（悬挂）且 promptCalled=true（带病下发）
    expect(errored).toBe(true)
    expect(promptCalled).toBe(false)
  })
})

describe('T-03 子会话登记窗口丢终态（coordinator 永久 running）', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
  })
  afterEach(() => {
    vi.restoreAllMocks()
    restoreEnv()
  })

  it('登记窗口内子会话已完成：一次性对账收口到终态，不停在 running', async () => {
    const { mod, service } = await loadService({})
    // 登记窗口结构性制造：registerChildSession 80ms 后才返回
    hoisted.registerChildSession.mockImplementation(
      () => new Promise((res) => setTimeout(() => res('cherry-child-t03'), 80))
    )
    const sse = createControlledSse()
    let childStatusFetches = 0
    installFetchRouter([
      { match: (url) => url.endsWith('/api/event'), handle: () => sse.response },
      { match: matchSessionCreate, handle: () => jsonResponse({ data: { id: 'ses-t03' } }) },
      { match: matchPrompt, handle: () => jsonResponse({}) },
      {
        match: matchMessages,
        // 主回合对账（若被看门狗触发）：返回在途 assistant（busy），不干扰本用例
        handle: () =>
          jsonResponse({
            data: [{ id: 'm-asst', type: 'assistant', time: { created: Date.now() }, content: [] }]
          })
      },
      {
        match: (url) => /\/api\/governance\/child\/[^/]+\/status$/.test(url),
        handle: () => {
          childStatusFetches += 1
          // 桥接事务投影：子会话已终态（快子会话秒级跑完）
          return jsonResponse({ data: { status: 'succeeded', execution: { conclusion: { conclusion: '通过' } } } })
        }
      }
    ])

    // 渲染层收口信号观察：cherry 子会话频道应收到 complete
    const { sessionStreamBus } = await import('../channels/SessionStreamBus')
    const busEvents: string[] = []
    sessionStreamBus.subscribe('cherry-child-t03', (e) => busEvents.push(e.type))

    const events: AgentStreamEvent[] = []
    const stream = await service.invoke('测试 prompt', makeSession('cherry-t03'), new AbortController())
    stream.on('data', (e) => events.push(e))

    // 等主会话订阅建立（init chunk 已发出）
    await waitFor(() => events.some((e) => e.type === 'chunk'), 1000)

    // 注入：subagent-start（登记开始）→ 20ms 后（登记窗口内）子会话终态到达，
    // 此刻 child-t03 频道无订阅者，GlobalEventStream dispatch 直接丢弃（缺陷路径）
    sse.push({
      type: 'subagent-start',
      sessionID: 'ses-t03',
      data: { childSessionId: 'child-t03', subagent: { name: 'gn004', kind: 'governance' }, ref: 'r1', task: '审查' }
    })
    await new Promise((r) => setTimeout(r, 20))
    sse.push({ type: 'session.next.step.ended', sessionID: 'child-t03', data: { finish: 'stop' } })

    // 窗口化判据：N=2000ms（80ms 登记 + 一次性对账 loopback，20x 余量）内必须收口到终态
    const settledState = await waitFor(() => mod.childSessionCoordinator.getStatus('child-t03').state === 'succeeded', 2000)
    // 红归因锚（未修复时）：settledState=false，状态快照停在 'running' 且 childStatusFetches=0
    // （无对账动作——快子会话终态已随登记窗口丢弃，coordinator 永久 running）
    expect({
      settledState,
      stateSnapshot: mod.childSessionCoordinator.getStatus('child-t03').state,
      childStatusFetches
    }).toEqual({ settledState: true, stateSnapshot: 'succeeded', childStatusFetches: expect.any(Number) })
    expect(childStatusFetches).toBeGreaterThanOrEqual(1)

    // 渲染层收口信号：complete 必须经 bus 发出（不停在「运行中」视图）
    const busCompleted = await waitFor(() => busEvents.includes('complete'), 1000)
    expect(busCompleted).toBe(true)

    // 收尾：主回合真实终态
    sse.push({ type: 'session.next.step.ended', sessionID: 'ses-t03', data: { finish: 'stop' } })
    await waitFor(() => events.some((e) => e.type === 'complete'), 2000)
  })
})

describe('T-13 停止确认口径反转（桥接不可达被误判为已停止）', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
  })
  afterEach(() => {
    vi.restoreAllMocks()
    restoreEnv()
  })

  it('busy 反查不可达：不得误判 human_aborted，轮询至上限后落 unknown', async () => {
    const { mod } = await loadService({})
    const sse = createControlledSse()
    let statusFetches = 0
    installFetchRouter([
      { match: (url) => url.endsWith('/api/event'), handle: () => sse.response },
      {
        match: (url, init) => /\/api\/governance\/child\/[^/]+\/interrupt$/.test(url) && init?.method === 'POST',
        handle: () => jsonResponse({ data: { ok: true, status: 'stopping' } })
      },
      {
        match: (url) => /\/api\/governance\/child\/[^/]+\/status$/.test(url),
        handle: () => {
          statusFetches += 1
          // 注入：桥接 busy 反查不可达（连接拒绝）
          throw new Error('connect ECONNREFUSED 127.0.0.1:8770')
        }
      }
    ])

    // F20 E2-① 连带（2026-10-06）：child-t13 → ses_child_t13——id 形态随 fail-close
    // 收紧（非 ses_ 且无映射 ⇒ 显式拒绝）须可解析/直通；本用例本意 = 轮询至上限的
    // 停止确认口径，断言不放宽。
    await mod.childSessionCoordinator.start('ses_child_t13')
    expect(mod.childSessionCoordinator.getStatus('ses_child_t13').state).toBe('running')

    const finalPromise = mod.stopGovernanceChild('ses_child_t13') as Promise<{ state: string; reason?: string }>
    // 停止确认发起后应为 stopping（HTTP 200 不是证据）。
    // F-A 连带（2026-08-29）：停止入口新增 Cherry→核 id 异步解析（DB 反查），
    // stopping 转移从同步变为微任务后——IPC 调用方本就 await，业务语义不变；
    // 本断言的核心（确认闭环期间保持 stopping、轮询至上限落 unknown）不放宽。
    const stopping = await waitFor(() => mod.childSessionCoordinator.getStatus('ses_child_t13').state === 'stopping', 2000)
    expect(stopping).toBe(true)

    // 窗口化判据：200ms×10 轮询 + 余量 = N=4000ms；「连不上」不得作为「已停止」的证据
    const final = await finalPromise
    // 红归因锚（未修复时）：第一轮轮询 !ok→false→即 transition failed/human_aborted，
    // 状态快照 { state:'failed', reason:'human_aborted', statusFetches:1 }
    expect({ state: final.state, reason: final.reason, statusFetches }).toEqual({
      state: 'unknown',
      reason: undefined,
      statusFetches: 10 // 轮询至上限（200ms×10），未把不可达当证据
    })
  }, 10_000)
})

describe('T-14 治理状态反查/中断 fetch 无超时（桥接挂起 → IPC handler 悬挂）', () => {
  afterEach(() => {
    vi.restoreAllMocks()
    restoreEnv()
  })

  it('两处 fetch 在桥接 accept 不响应时必须以超时错误收口', async () => {
    const { mod } = await loadService({ EUREKA_GOVERNANCE_HTTP_TIMEOUT_MS: '60' })
    // 注入：fetch 永不自行结算，仅在调用方提供 AbortSignal 并 abort 时以超时拒绝
    const hangingFetch = (_url: string, init?: RequestInit) =>
      new Promise<Response>((_resolve, reject) => {
        const signal = init?.signal
        if (signal) {
          signal.addEventListener('abort', () =>
            reject(new DOMException('The operation timed out.', 'TimeoutError'))
          )
        }
        // 无 signal（未修复路径）：永不结算——桥接 accept 不响应
      })
    installFetchRouter([
      { match: (url) => /\/api\/governance\/child\/[^/]+\/status$/.test(url), handle: hangingFetch },
      { match: (url) => /\/api\/governance\/child\/[^/]+\/interrupt$/.test(url), handle: hangingFetch }
    ])

    // 窗口化判据：N=500ms（超时 60ms + 余量）内必须以错误收口；悬挂=FAIL
    const raceSettle = <T>(p: Promise<T>) =>
      Promise.race([
        p.then((v) => ({ settled: true as const, value: v })),
        new Promise<{ settled: false }>((r) => setTimeout(() => r({ settled: false }), 500))
      ])

    const statusResult = await raceSettle(mod.getGovernanceChildStatus('child-t14'))
    const interruptResult = await raceSettle(mod.interruptGovernanceChildConfirmed('child-t14'))

    // 红归因锚（未修复时）：settled=false——500ms 窗口内无任何收口（悬挂）
    expect(statusResult.settled).toBe(true)
    expect(interruptResult.settled).toBe(true)
    if (statusResult.settled) {
      expect(statusResult.value.ok).toBe(false)
      expect(statusResult.value.error?.code).toBe('KERNEL_UNREACHABLE')
    }
    if (interruptResult.settled) {
      expect(interruptResult.value.ok).toBe(false)
    }
  })
})

// F-A（2026-08-29 停止链路 id 错配修复）：渲染层持有 Cherry session id
// （handleSubagentStart 回填），协调器/桥接/事务库以核 ses id 为 key——治理子会话
// 入口必须先解析。实证锚：④-b 活测 P1/P2/P3 日志——渲染层持 session_1787…，
// 协调器 idle（查无此 key）、桥接 ok:false（核不认得 Cherry id）。
describe('F-A 停止链路 session id 解析（Cherry id → 核 ses id）', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.getKernelSessionMapping.mockReset()
  })
  afterEach(() => {
    vi.restoreAllMocks()
    restoreEnv()
  })

  it('stopGovernanceChild 收到 Cherry id 时解析为核 id 后再发起 interrupt', async () => {
    const { mod } = await loadService({})
    hoisted.getKernelSessionMapping.mockResolvedValue({ agentId: 'eureka', agentSessionId: 'ses_kernel_x' })
    const interruptUrls: string[] = []
    installFetchRouter([
      {
        match: (url, init) => /\/api\/governance\/child\/[^/]+\/interrupt$/.test(url) && init?.method === 'POST',
        handle: (url) => {
          interruptUrls.push(url)
          return jsonResponse({ data: { ok: true, status: 'stopping' } })
        }
      },
      {
        match: (url) => /\/api\/governance\/child\/[^/]+\/status$/.test(url),
        handle: () => jsonResponse({ data: { status: 'failed', execution: {} } })
      }
    ])

    await mod.childSessionCoordinator.start('ses_kernel_x')
    const final = await mod.stopGovernanceChild('session_cherry_x')

    // 红归因锚（未修复时）：interrupt 以 Cherry id 直发（协调器查无此 key 视为 idle，
    // 桥接不认得 Cherry id 必返 ok:false）——interruptUrls 命中 session_cherry_x 且无核 id
    expect(interruptUrls.every((u) => !u.includes('session_cherry_x'))).toBe(true)
    expect(interruptUrls.some((u) => u.includes('ses_kernel_x'))).toBe(true)
    expect(final.state).toBe('failed')
    expect(final.reason).toBe('human_aborted')
  }, 10_000)

  it('映射缺失时 fail-close 显式拒绝（F20 E2-①/P0-3 阶段 2 翻转，2026-10-06）：零 POST + reason=no-mapping', async () => {
    const { mod } = await loadService({})
    hoisted.getKernelSessionMapping.mockResolvedValue(null)
    const interruptUrls: string[] = []
    installFetchRouter([
      {
        match: (url, init) => /\/api\/governance\/child\/[^/]+\/interrupt$/.test(url) && init?.method === 'POST',
        handle: (url) => {
          interruptUrls.push(url)
          return jsonResponse({ data: { ok: true, status: 'stopping' } })
        }
      },
      {
        match: (url) => /\/api\/governance\/child\/[^/]+\/status$/.test(url),
        handle: () => jsonResponse({ data: { status: 'failed', execution: {} } })
      }
    ])

    const final = await mod.stopGovernanceChild('session_unknown_x')
    // F20 E2-① 连带改旧断言（语义翻转是修复本体，非放宽）：本用例修前钉「原样透传
    //（POST 照发）」——P0-3 阶段 1 灰度证据足额后，阶段 2 翻转为显式拒绝：未解析
    // 且非 ses_ 核 id 形态 ⇒ 不向桥/核发任何 POST（E2-① 本来意图，spec §五 P3）。
    expect(interruptUrls).toEqual([])
    expect(final).toMatchObject({ childSessionId: 'session_unknown_x', state: 'unknown' })
  }, 10_000)

  // ---- S4.5 T2 P0-3 阶段 1（2026-09-01，冻结方案 20260831_模块0 §二）----
  // resolveGovernanceChildId 解析不到时的灰度计数——error 日志 + 计数随日志行
  // 落盘（收集误伤证据），行为完全不变（透传）。阶段 2 翻转不在本任务。
  it('P0-3 阶段1灰度：映射缺失时 error 计数日志落盘且透传行为完全不变', async () => {
    const { mod } = await loadService({})
    // resetModules 后必须取当前注册表的 @logger 单例（EurekaAgentService 的
    // withContext 返回该单例本身），spy 才能拦截到模块内 logger.error 调用。
    const { loggerService } = await import('@logger')
    const errSpy = vi.spyOn(loggerService, 'error')
    hoisted.getKernelSessionMapping.mockResolvedValue(null)

    const passthrough1 = await mod.resolveGovernanceChildId('session_unresolved_a')
    const passthrough2 = await mod.resolveGovernanceChildId('session_unresolved_a')

    // 行为不变（透传）：返回值与既有 fail-closed 语义完全一致
    expect(passthrough1).toBe('session_unresolved_a')
    expect(passthrough2).toBe('session_unresolved_a')
    // 红归因锚（未修复时）：解析不到静默透传，logger.error 0 次调用——误伤
    // 证据零落盘，阶段 2 翻转前无法评估误伤面。
    expect(errSpy).toHaveBeenCalledTimes(2)
    const firstMeta = errSpy.mock.calls[0][1] as { reason?: string; totalUnresolved?: number }
    const secondMeta = errSpy.mock.calls[1][1] as { reason?: string; totalUnresolved?: number }
    expect(firstMeta?.reason).toBe('no-mapping')
    expect(firstMeta?.totalUnresolved).toBe(1)
    expect(secondMeta?.totalUnresolved).toBe(2)
  })

  it('P0-3 阶段1灰度：查询异常路径同样计数（reason=lookup-error），透传不变', async () => {
    const { mod } = await loadService({})
    const { loggerService } = await import('@logger')
    const errSpy = vi.spyOn(loggerService, 'error')
    hoisted.getKernelSessionMapping.mockRejectedValue(new Error('db down'))

    const passthrough = await mod.resolveGovernanceChildId('session_lookup_err')

    expect(passthrough).toBe('session_lookup_err')
    expect(errSpy).toHaveBeenCalledTimes(1)
    const meta = errSpy.mock.calls[0][1] as { reason?: string; totalUnresolved?: number }
    expect(meta?.reason).toBe('lookup-error')
    expect(meta?.totalUnresolved).toBe(1)
  })

  it('getGovernanceChildLifecycle 收到 Cherry id 时返回核 id 对应的真实状态', async () => {
    const { mod } = await loadService({})
    hoisted.getKernelSessionMapping.mockResolvedValue({ agentId: 'eureka', agentSessionId: 'ses_kernel_y' })
    installFetchRouter([
      { match: (url) => url.endsWith('/api/event'), handle: () => createControlledSse().response }
    ])

    await mod.childSessionCoordinator.start('ses_kernel_y')
    const status = await mod.getGovernanceChildLifecycle('session_cherry_y')
    // 红归因锚（未修复时）：state='idle'——Cherry id 在协调器查无此 key，默认值伪装正常
    expect(status.state).toBe('running')
  })
})

// F-I（2026-08-30 停止确认终态词表错配）：桥接/账本生产侧终态为
// execution_succeeded / execution_failed / rejected（u0_governance_consumer
// _TERMINAL_SUBMISSION_STATUSES），消费侧 isGovernanceChildBusy 此前只认得
// succeeded/failed/unknown——④-b 活测实证（app.2026-08-30.log L3234→L3248）：
// 桥接已同步结算 execution_failed（P3 bridgeOk:true），协调器却按 busy 轮询
// 耗尽落 unknown、IPC 误报 ok:false（「停止未生效」假阴性）。既有 F-A 测试
// 恰好用裸词表 'failed' 做 mock，恰好掩盖了该错配——本组改用生产词表钉死。
describe('F-I 停止确认终态词表（execution_* 生产词表对齐）', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
  })
  afterEach(() => {
    vi.restoreAllMocks()
    restoreEnv()
  })

  it('桥接已结算 execution_failed 时必须判已停止（failed/human_aborted），不得落 unknown', async () => {
    const { mod } = await loadService({})
    let statusFetches = 0
    installFetchRouter([
      {
        match: (url, init) => /\/api\/governance\/child\/[^/]+\/interrupt$/.test(url) && init?.method === 'POST',
        handle: () => jsonResponse({ data: { ok: true, status: 'execution_failed' } })
      },
      {
        match: (url) => /\/api\/governance\/child\/[^/]+\/status$/.test(url),
        handle: () => {
          statusFetches += 1
          // 生产侧真实词表（账本投影 status 字段）
          return jsonResponse({ data: { status: 'execution_failed', execution: {} } })
        }
      }
    ])

    await mod.childSessionCoordinator.start('ses_child_fi')
    const final = await mod.stopGovernanceChild('ses_child_fi')
    // 红归因锚（未修复时）：execution_failed 不在消费侧终态集 → 视为 busy →
    // 10 次轮询耗尽落 { state:'unknown', reason:undefined, statusFetches:10 }
    expect({ state: final.state, reason: final.reason, statusFetches }).toEqual({
      state: 'failed',
      reason: 'human_aborted',
      statusFetches: 1 // 首次轮询即凭终态词表收口
    })
  }, 10_000)

  it('execution_succeeded/execution_failed/rejected 与裸 succeeded/failed 均判已收口，awaiting_human 仍判 busy', async () => {
    const { mod } = await loadService({})
    let current = 'execution_succeeded'
    installFetchRouter([
      {
        match: (url) => /\/api\/governance\/child\/[^/]+\/status$/.test(url),
        handle: () => jsonResponse({ data: { status: current, execution: {} } })
      }
    ])

    for (const terminal of ['execution_succeeded', 'execution_failed', 'rejected', 'succeeded', 'failed']) {
      current = terminal
      expect(await mod.isGovernanceChildBusy('ses_child_fi2')).toBe(false)
    }
    current = 'awaiting_human'
    expect(await mod.isGovernanceChildBusy('ses_child_fi2')).toBe(true)
  }, 10_000)
})

// ---- F-L/F-M 常驻 relay（2026-08-30，变更文档 20260830_模块0 §9）----------------
// 契约：turn 结束后主会话/子会话事件仍有消费者（常驻 relay → bus 转发 + dirty 标记）。
// 生产侧红证据（活测 2026-08-30 20:27-20:34，变更文档 §8.2/§8.3）：
//   F-M——GN-004 结论 20:29:31 回传后主会话 20:32:50 流出 400+ 帧，GlobalEventStream
//        全部 "no listener for session" 丢弃（turn 注销后无消费者）；
//   F-L——治理 Homura ses_fad5b0424 共 2200+ 帧全部 "no listener" 丢弃
//        （主 turn 结束后 subagent-start 无人处理，coordinator 从未订阅）。
// 本组用例将生产红转写为机械化契约（红证据在生产日志，此处钉修复后的绿行为）。
describe('F-L/F-M 常驻 relay（turn 外事件可见性）', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
  })
  afterEach(() => {
    vi.restoreAllMocks()
    restoreEnv()
  })

  /** 驱动一个正常回合到完结（turn listener 随 finally 注销）。complete 在
   *  runInvocation finally（turn.unsubscribe）之后发射——观察到 complete 即保证
   *  turn listener 已注销、activeTurn 标记已清除。 */
  async function driveTurnToCompletion(
    service: InstanceType<TimingModule['default']>,
    sse: ReturnType<typeof createControlledSse>,
    cherryId: string,
    kernelSessionId: string
  ): Promise<void> {
    const events: AgentStreamEvent[] = []
    const stream = await service.invoke('首轮', makeSession(cherryId), new AbortController())
    stream.on('data', (e) => events.push(e))
    await waitFor(() => events.some((e) => e.type === 'chunk'), 2000)
    sse.push({ type: 'session.next.step.ended', sessionID: kernelSessionId, data: { finish: 'stop' } })
    const done = await waitFor(() => events.some((e) => e.type === 'complete'), 2000)
    expect(done).toBe(true)
  }

  it('F-M：turn 结束后推送续跑的 delta/终态必须经 relay 到达 bus；无人观看置 dirty', async () => {
    const { service } = await loadService({
      // 看门狗放大到测试全程不触发（本用例不测看门狗；终态由注入事件驱动）
      EUREKA_TURN_WATCHDOG_IDLE_MS: '60000'
    })
    const sse = createControlledSse()
    installFetchRouter([
      { match: (url) => url.endsWith('/api/event'), handle: () => sse.response },
      { match: matchSessionCreate, handle: () => jsonResponse({ data: { id: 'ses-fm' } }) },
      { match: matchPrompt, handle: () => jsonResponse({}) },
      { match: matchMessages, handle: () => jsonResponse({ data: [] }) }
    ])
    const { sessionStreamBus } = await import('../channels/SessionStreamBus')
    const busEvents: string[] = []
    const unsubBus = sessionStreamBus.subscribe('cherry-fm', (e) => busEvents.push(e.type))

    await driveTurnToCompletion(service, sse, 'cherry-fm', 'ses-fm')
    busEvents.length = 0

    // 推送续跑（模拟治理结论 route_conclusion 回传 prompt_async 后的核侧活动）：
    // turn 外事件必须经常驻 relay 转发到 bus——修复前此处无任何消费者，帧被
    // GlobalEventStream "no listener" 直接丢弃（生产红证据见文头注释）。
    sse.push({ type: 'session.next.text.delta', sessionID: 'ses-fm', data: { delta: '续跑内容' } })
    expect(await waitFor(() => busEvents.includes('chunk'), 2000)).toBe(true)
    // 有人观看（bus 有订阅者）→ 不置 dirty
    expect(service.isSessionDirty('cherry-fm')).toBe(false)

    // 推送续跑的回合终态 → relay 发 complete 收口渲染层流
    sse.push({ type: 'session.next.step.ended', sessionID: 'ses-fm', data: { finish: 'stop' } })
    expect(await waitFor(() => busEvents.includes('complete'), 2000)).toBe(true)

    // 无人观看时事件到达 → 置 dirty（视图打开时凭 dirty 从核拉快照补齐）
    unsubBus()
    sse.push({ type: 'session.next.text.delta', sessionID: 'ses-fm', data: { delta: '离线帧' } })
    expect(await waitFor(() => service.isSessionDirty('cherry-fm'), 2000)).toBe(true)
    service.clearSessionDirty('cherry-fm')
    expect(service.isSessionDirty('cherry-fm')).toBe(false)
  }, 15_000)

  it('F-L：无活动 turn 时 subagent-start 到达必须登记并建立 child 流桥（帧可达 bus）', async () => {
    const { service, mod } = await loadService({ EUREKA_TURN_WATCHDOG_IDLE_MS: '60000' })
    hoisted.registerChildSession.mockResolvedValue('cherry-child-fl') // P0-4 废除降级后登记必须成功返回 cherry id（返 null = 显式失败）
    const sse = createControlledSse()
    installFetchRouter([
      { match: (url) => url.endsWith('/api/event'), handle: () => sse.response },
      { match: matchSessionCreate, handle: () => jsonResponse({ data: { id: 'ses-fl' } }) },
      { match: matchPrompt, handle: () => jsonResponse({}) },
      { match: matchMessages, handle: () => jsonResponse({ data: [] }) },
      {
        // T-03 一次性对账（startChildStreamBridge 内反查）：
        // 无事务记录 → ok:false 不干预
        match: (url) => /\/api\/governance\/child\/[^/]+\/status$/.test(url),
        handle: () => jsonResponse({ data: { ok: false } })
      }
    ])

    await driveTurnToCompletion(service, sse, 'cherry-fl', 'ses-fl')

    // turn 外：治理管道经桥接直接拉起 Homura（主 turn 已结束——修复前该事件
    // 无人处理，coordinator 从未订阅，2200+ 帧全丢的生产红见文头注释）
    sse.push({
      type: 'subagent-start',
      sessionID: 'ses-fl',
      data: {
        childSessionId: 'ses-child-fl',
        ref: 'S2:步1',
        task: '写锚点',
        subagent: { name: 'Homura', kind: 'governance' }
      }
    })
    expect(
      await waitFor(() => mod.childSessionCoordinator.getStatus('ses-child-fl').state === 'running', 2000)
    ).toBe(true)
    // T9-G.3b 断言适配（非放宽，论证见变更档 20260928_模块0_main测试两缺陷修复.md）：
    // T9-C.2 kind=task 分流后治理路径恒传显式 undefined 第 4 参（EurekaAgentService.ts:2567-2574，
    // 行为变更已经 ledger/36 GN-004 审查通过；opts=undefined ≡ 缺省），exact-args 断言补齐第 4 参钉死。
    expect(hoisted.registerChildSession).toHaveBeenCalledWith('cherry-fl', 'ses-child-fl', 'Homura', undefined)

    // child 核事件经流桥转发到 bus（cherry id = 登记返回值；P0-4 后不得降级回核 id）
    const { sessionStreamBus } = await import('../channels/SessionStreamBus')
    const childBusEvents: string[] = []
    sessionStreamBus.subscribe('cherry-child-fl', (e) => childBusEvents.push(e.type))
    sse.push({ type: 'session.next.text.delta', sessionID: 'ses-child-fl', data: { delta: '锚点内容' } })
    expect(await waitFor(() => childBusEvents.includes('chunk'), 2000)).toBe(true)
  }, 15_000)
})

// ---- F-Q 广播错归属重放族 / P1 事件归属寻址（2026-09-01，变更文档 20260901_模块0_P1事件归属寻址.md） ----
// 冻结条款：20260831_模块0_四端幂等性设计勘察与增强方案.md §二 P1-1/P1-2/P1-4/H2。
// 生产红证据（第六轮活测，冻结方案 §一/§三-1）：subagent-start 载荷不带 sessionID 键 →
// GlobalEventStream.dispatch 广播给全部订阅者 → turn/relay 两路径均不校验
// parentSessionId 与自身 kernelSessionId → 每个存活父上下文各自调用一次
// registerChildSession（同毫秒 3 对双行实证）→ 流桥独占先抢行、视图订阅另一行 →
// 观看中 3200+ 帧 100% 丢弃。
// 本族用例把生产红转写为机械化重放：无 sessionID 键（模拟修复前生产侧载荷/补投重放）
// 的 subagent-start 经广播到达两个父上下文——断言仅真父具现（P1-2）、缺键具现
// fail-closed（P1-4）、finish 归属同机理（H2）。
describe('F-Q/P1 事件归属寻址（广播错归属重放）', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
    hoisted.registerChildSession.mockResolvedValue('cherry-child-p1') // P0-4 废除降级后登记必须成功（返 null = 显式失败，具现链路不再继续）
  })
  afterEach(() => {
    vi.restoreAllMocks()
    restoreEnv()
  })

  /** 驱动一个正常回合到完结（与 F-L/F-M 块内同名函数同实现——块级作用域不可跨块复用）。 */
  async function driveTurnToCompletion(
    service: InstanceType<TimingModule['default']>,
    sse: ReturnType<typeof createControlledSse>,
    cherryId: string,
    kernelSessionId: string
  ): Promise<void> {
    const events: AgentStreamEvent[] = []
    const stream = await service.invoke('首轮', makeSession(cherryId), new AbortController())
    stream.on('data', (e) => events.push(e))
    await waitFor(() => events.some((e) => e.type === 'chunk'), 2000)
    sse.push({ type: 'session.next.step.ended', sessionID: kernelSessionId, data: { finish: 'stop' } })
    const done = await waitFor(() => events.some((e) => e.type === 'complete'), 2000)
    expect(done).toBe(true)
  }

  /** 双会话 fetch 路由：两个核会话 id 依次分发（matchSessionCreate 计数）。 */
  function installDualSessionRouter(
    sse: ReturnType<typeof createControlledSse>,
    kernelIds: string[]
  ): void {
    let sessionSeq = 0
    installFetchRouter([
      { match: (url) => url.endsWith('/api/event'), handle: () => sse.response },
      { match: matchSessionCreate, handle: () => jsonResponse({ data: { id: kernelIds[sessionSeq++] ?? `ses-${sessionSeq}` } }) },
      { match: matchPrompt, handle: () => jsonResponse({}) },
      { match: matchMessages, handle: () => jsonResponse({ data: [] }) },
      {
        // T-03 一次性对账（startChildStreamBridge 内反查）：无事务记录 → ok:false 不干预
        match: (url) => /\/api\/governance\/child\/[^/]+\/status$/.test(url),
        handle: () => jsonResponse({ data: { ok: false } })
      }
    ])
  }

  /** 从 AgentStreamEvent 流中提取 subagent-start 委派块（raw chunk）。 */
  const subagentStartChunks = (events: AgentStreamEvent[]): unknown[] =>
    events.filter(
      (e) =>
        e.type === 'chunk' &&
        (e as { chunk?: { type?: string; rawValue?: { type?: string } } }).chunk?.rawValue?.type === 'subagent-start'
    )

  it('F-Q/P1-2 relay：无 sessionID 的 subagent-start 广播到达双父 relay，仅真父具现一次', async () => {
    const { service } = await loadService({ EUREKA_TURN_WATCHDOG_IDLE_MS: '60000' })
    const sse = createControlledSse()
    installDualSessionRouter(sse, ['ses-a', 'ses-b'])

    // 两个会话各驱动一个完整回合 → turn 注销、双父 relay 常驻存活
    await driveTurnToCompletion(service, sse, 'cherry-a', 'ses-a')
    await driveTurnToCompletion(service, sse, 'cherry-b', 'ses-b')
    expect(hoisted.registerChildSession).not.toHaveBeenCalled()

    // 修复前生产侧载荷形态：无 sessionID 键（dispatch 广播）、平铺 parentSessionId 指向真父 ses-b
    sse.push({
      type: 'subagent-start',
      parentSessionId: 'ses-b',
      childSessionId: 'ses-child-fq',
      ref: 'S2:步1',
      task: '写锚点',
      subagent: { name: 'Homura', kind: 'governance' }
    })
    await new Promise((r) => setTimeout(r, 300)) // 等广播分发 + 异步 handleSubagentStart 落定

    // 红锚（修复前）：广播 + 无归属校验 → 两个父上下文各自具现（registerChildSession 2 次）
    // 绿（修复后）：仅真父 ses-b 具现一次，错归属父 ses-a 跳过
    expect(hoisted.registerChildSession).toHaveBeenCalledTimes(1)
    expect(hoisted.registerChildSession).toHaveBeenCalledWith('cherry-b', 'ses-child-fq', 'Homura', undefined) // T9-G.3b：T9-C.2 治理路径显式 undefined 第 4 参适配（非放宽，见 F-L 处注释）
  }, 15_000)

  it('F-Q/P1-2 turn：双活动 turn 期间无 sessionID 的 subagent-start 广播，仅真父具现并发射委派块', async () => {
    const { service } = await loadService({ EUREKA_TURN_WATCHDOG_IDLE_MS: '60000' })
    const sse = createControlledSse()
    installDualSessionRouter(sse, ['ses-ta', 'ses-tb'])

    // 两个活动 turn（不推终态，turn listener 存活）
    const streamA = await service.invoke('A', makeSession('cherry-ta'), new AbortController())
    const streamB = await service.invoke('B', makeSession('cherry-tb'), new AbortController())
    const eventsA: AgentStreamEvent[] = []
    const eventsB: AgentStreamEvent[] = []
    streamA.on('data', (e) => eventsA.push(e))
    streamB.on('data', (e) => eventsB.push(e))
    await new Promise((r) => setTimeout(r, 150)) // 等双 turn 订阅建立

    sse.push({
      type: 'subagent-start',
      parentSessionId: 'ses-tb',
      childSessionId: 'ses-child-fqt',
      ref: 'S2:步1',
      subagent: { name: 'Homura', kind: 'governance' }
    })
    await new Promise((r) => setTimeout(r, 300))

    // 红锚（修复前）：双 turn 各自具现（2 次）；绿：仅真父 ses-tb 具现
    expect(hoisted.registerChildSession).toHaveBeenCalledTimes(1)
    expect(hoisted.registerChildSession).toHaveBeenCalledWith('cherry-tb', 'ses-child-fqt', 'Homura', undefined) // T9-G.3b：同上适配
    // 错归属父 A 不发射委派块；真父 B 发射（透传展示归真父）
    expect(subagentStartChunks(eventsA)).toHaveLength(0)
    expect(subagentStartChunks(eventsB)).toHaveLength(1)
  }, 15_000)

  it('P1-4：缺键（无 sessionID 且无 parentSessionId）subagent-start 具现 fail-closed——0 具现 + warn 落盘', async () => {
    const { service, mod } = await loadService({ EUREKA_TURN_WATCHDOG_IDLE_MS: '60000' })
    const sse = createControlledSse()
    installDualSessionRouter(sse, ['ses-x'])

    await driveTurnToCompletion(service, sse, 'cherry-x', 'ses-x')
    expect(hoisted.registerChildSession).not.toHaveBeenCalled()

    const { loggerService } = await import('@logger')
    const warnCalls: string[] = []
    const warnSpy = vi
      .spyOn(loggerService, 'warn')
      .mockImplementation((...args: unknown[]) => {
        warnCalls.push(JSON.stringify(args))
      })

    // 旧事件/补投重放形态：两键全缺 → 广播到达，具现必须 fail-closed
    sse.push({
      type: 'subagent-start',
      childSessionId: 'ses-child-orphan',
      ref: 'S2:步9',
      subagent: { name: 'Homura', kind: 'governance' }
    })
    await new Promise((r) => setTimeout(r, 300))
    warnSpy.mockRestore()

    // 红锚（修复前）：无归属校验 → relay 具现一次（registerChildSession + 流桥 running）
    // 绿（修复后）：0 具现 + warn 落盘（含事件 type 与可得键）
    expect(hoisted.registerChildSession).not.toHaveBeenCalled()
    expect(mod.childSessionCoordinator.getStatus('ses-child-orphan').state).toBe('idle')
    const warnText = warnCalls.join('\n')
    expect(warnText).toContain('subagent-start')
    expect(warnText).toContain('P1-4')
  }, 15_000)

  it('H2：subagent-finish 带 sessionID 定向仅达真父频道；缺键 finish 广播透传 fail-open 且零具现', async () => {
    const { service } = await loadService({ EUREKA_TURN_WATCHDOG_IDLE_MS: '60000' })
    const sse = createControlledSse()
    installDualSessionRouter(sse, ['ses-fa', 'ses-fb'])

    await driveTurnToCompletion(service, sse, 'cherry-fa', 'ses-fa')
    await driveTurnToCompletion(service, sse, 'cherry-fb', 'ses-fb')

    const { sessionStreamBus } = await import('../channels/SessionStreamBus')
    const busA: string[] = []
    const busB: string[] = []
    sessionStreamBus.subscribe('cherry-fa', () => busA.push('chunk'))
    sessionStreamBus.subscribe('cherry-fb', () => busB.push('chunk'))

    // P1-1 注入后形态：带 sessionID → dispatch 定向，仅真父 ses-fb 的 relay 转发 finish 帧
    sse.push({ type: 'subagent-finish', sessionID: 'ses-fb', ref: 'S2:步1', status: '已闭合' })
    expect(await waitFor(() => busB.length === 1, 2000)).toBe(true)
    expect(busA).toHaveLength(0)

    // 缺键（旧事件/补投重放）→ 广播（透传 fail-open）：双父 relay 均收到透传帧，零具现
    sse.push({ type: 'subagent-finish', ref: 'S2:步2', status: '已闭合' })
    expect(await waitFor(() => busA.length === 1 && busB.length === 2, 2000)).toBe(true)
    expect(hoisted.registerChildSession).not.toHaveBeenCalled()
  }, 15_000)
})

// ---- P0-4 登记失败回退废除（2026-09-01，变更文档 20260901_模块0_P0-4废除登记回退.md） ----
// 冻结条款：20260831_模块0_四端幂等性设计勘察与增强方案.md §二 P0-4。
// 红锚（修复前）：handleSubagentStart 两路径在 registerChildSession 失败（异常抛出或
// 软失败返 null）时降级回内核 id 继续走——kernel id 冒充 cherry id 进委派块/流桥/
// 订阅链路（键空间混用）：渲染层按真 cherry id 订阅 bus，kernel id 频道的帧全部
// 静默丢弃，且失败仅 warn 无显式信号。
// 绿（修复后）：登记失败 = 显式失败关闭——异常/返 null 均上抛，由调用方
// void ...catch 记 logger.error；零委派块、零流桥、kernel id 频道零帧。
describe('P0-4 登记失败回退废除（两条路径 fail-closed）', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
  })
  afterEach(() => {
    vi.restoreAllMocks()
    restoreEnv()
  })

  /** 驱动一个正常回合到完结（与 F-L/F-M 块内同名函数同实现——块级作用域不可跨块复用）。 */
  async function driveTurnToCompletion(
    service: InstanceType<TimingModule['default']>,
    sse: ReturnType<typeof createControlledSse>,
    cherryId: string,
    kernelSessionId: string
  ): Promise<void> {
    const events: AgentStreamEvent[] = []
    const stream = await service.invoke('首轮', makeSession(cherryId), new AbortController())
    stream.on('data', (e) => events.push(e))
    await waitFor(() => events.some((e) => e.type === 'chunk'), 2000)
    sse.push({ type: 'session.next.step.ended', sessionID: kernelSessionId, data: { finish: 'stop' } })
    const done = await waitFor(() => events.some((e) => e.type === 'complete'), 2000)
    expect(done).toBe(true)
  }

  /** 从 AgentStreamEvent 流中提取 subagent-start 委派块（raw chunk）。 */
  const subagentStartChunks = (events: AgentStreamEvent[]): unknown[] =>
    events.filter(
      (e) =>
        e.type === 'chunk' &&
        (e as { chunk?: { type?: string; rawValue?: { type?: string } } }).chunk?.rawValue?.type === 'subagent-start'
    )

  it('P0-4 turn：registerChildSession 抛错 → 显式失败关闭（零委派块 + 无流桥 + error 落盘），kernel id 不冒充', async () => {
    const { service, mod } = await loadService({ EUREKA_TURN_WATCHDOG_IDLE_MS: '60000' })
    hoisted.registerChildSession.mockRejectedValue(new Error('db locked (p0-4 turn)'))
    const sse = createControlledSse()
    installFetchRouter([
      { match: (url) => url.endsWith('/api/event'), handle: () => sse.response },
      { match: matchSessionCreate, handle: () => jsonResponse({ data: { id: 'ses-p04t' } }) },
      { match: matchPrompt, handle: () => jsonResponse({}) },
      { match: matchMessages, handle: () => jsonResponse({ data: [] }) },
      {
        // T-03 一次性对账兜底（红阶段降级建桥会触发；绿阶段不触发）
        match: (url) => /\/api\/governance\/child\/[^/]+\/status$/.test(url),
        handle: () => jsonResponse({ data: { ok: false } })
      }
    ])
    const { loggerService } = await import('@logger')
    const errorCalls: string[] = []
    const errorSpy = vi.spyOn(loggerService, 'error').mockImplementation((...args: unknown[]) => {
      errorCalls.push(JSON.stringify(args))
    })

    const events: AgentStreamEvent[] = []
    const stream = await service.invoke('p0-4 turn', makeSession('cherry-p04t'), new AbortController())
    stream.on('data', (e) => events.push(e))
    await waitFor(() => events.some((e) => e.type === 'chunk'), 2000)

    sse.push({
      type: 'subagent-start',
      sessionID: 'ses-p04t',
      data: {
        childSessionId: 'ses-child-p04t',
        ref: 'S2:步1',
        task: '写锚点',
        subagent: { name: 'Homura', kind: 'governance' }
      }
    })
    await waitFor(() => hoisted.registerChildSession.mock.calls.length === 1, 2000)
    await new Promise((r) => setTimeout(r, 300)) // 等异步 handleSubagentStart 失败路径落定
    errorSpy.mockRestore()

    // 绿断言（修复前红：降级回 kernel id 继续走）——零委派块（不得以 kernel id 具现）
    expect(subagentStartChunks(events)).toHaveLength(0)
    // 流桥未建立（kernel id 不进订阅链路）
    expect(mod.childSessionCoordinator.getStatus('ses-child-p04t').state).toBe('idle')
    // 显式失败上报：调用方 .catch 记 error（含原始异常信息）
    const errorText = errorCalls.join('\n')
    expect(errorText).toContain('Eureka handleSubagentStart failed')
    expect(errorText).toContain('db locked (p0-4 turn)')
  }, 15_000)

  it('P0-4 relay：registerChildSession 抛错 → 显式失败关闭（无流桥 + kernel id 频道零帧 + error 落盘）', async () => {
    const { service, mod } = await loadService({ EUREKA_TURN_WATCHDOG_IDLE_MS: '60000' })
    hoisted.registerChildSession.mockRejectedValue(new Error('db locked (p0-4 relay)'))
    const sse = createControlledSse()
    installFetchRouter([
      { match: (url) => url.endsWith('/api/event'), handle: () => sse.response },
      { match: matchSessionCreate, handle: () => jsonResponse({ data: { id: 'ses-p04r' } }) },
      { match: matchPrompt, handle: () => jsonResponse({}) },
      { match: matchMessages, handle: () => jsonResponse({ data: [] }) },
      {
        // T-03 一次性对账兜底（红阶段降级建桥会触发；绿阶段不触发）
        match: (url) => /\/api\/governance\/child\/[^/]+\/status$/.test(url),
        handle: () => jsonResponse({ data: { ok: false } })
      }
    ])
    const { loggerService } = await import('@logger')
    const errorCalls: string[] = []
    const errorSpy = vi.spyOn(loggerService, 'error').mockImplementation((...args: unknown[]) => {
      errorCalls.push(JSON.stringify(args))
    })

    await driveTurnToCompletion(service, sse, 'cherry-p04r', 'ses-p04r')

    // kernel id 频道观察（修复前降级建桥时该频道正是流桥 publish 目标——键空间混用实证锚）
    const { sessionStreamBus } = await import('../channels/SessionStreamBus')
    const kernelIdFrames: string[] = []
    sessionStreamBus.subscribe('ses-child-p04r', (e) => kernelIdFrames.push(e.type))

    // turn 外（relay 常驻）：带 sessionID 定向真父
    sse.push({
      type: 'subagent-start',
      sessionID: 'ses-p04r',
      data: {
        childSessionId: 'ses-child-p04r',
        ref: 'S2:步2',
        task: '写锚点',
        subagent: { name: 'Homura', kind: 'governance' }
      }
    })
    await waitFor(() => hoisted.registerChildSession.mock.calls.length === 1, 2000)
    await new Promise((r) => setTimeout(r, 300)) // 等异步 handleSubagentStart 失败路径落定

    // child 核事件到达：无流桥 → GlobalEventStream "no listener" 丢弃 → kernel id 频道零帧
    sse.push({ type: 'session.next.text.delta', sessionID: 'ses-child-p04r', data: { delta: '不应出现的帧' } })
    await new Promise((r) => setTimeout(r, 300))
    errorSpy.mockRestore()

    // 绿断言（修复前红：降级建桥 running + kernel id 频道有 chunk 帧）
    expect(mod.childSessionCoordinator.getStatus('ses-child-p04r').state).toBe('idle')
    expect(kernelIdFrames).toHaveLength(0)
    const errorText = errorCalls.join('\n')
    expect(errorText).toContain('Eureka relay handleSubagentStart failed')
    expect(errorText).toContain('db locked (p0-4 relay)')
  }, 15_000)

  it('P0-4 turn 软失败：registerChildSession 返 null（父会话缺失形态）→ 同样 fail-closed，不降级回 kernel id', async () => {
    const { service, mod } = await loadService({ EUREKA_TURN_WATCHDOG_IDLE_MS: '60000' })
    hoisted.registerChildSession.mockResolvedValue(null)
    const sse = createControlledSse()
    installFetchRouter([
      { match: (url) => url.endsWith('/api/event'), handle: () => sse.response },
      { match: matchSessionCreate, handle: () => jsonResponse({ data: { id: 'ses-p04n' } }) },
      { match: matchPrompt, handle: () => jsonResponse({}) },
      { match: matchMessages, handle: () => jsonResponse({ data: [] }) },
      {
        match: (url) => /\/api\/governance\/child\/[^/]+\/status$/.test(url),
        handle: () => jsonResponse({ data: { ok: false } })
      }
    ])
    const { loggerService } = await import('@logger')
    const errorCalls: string[] = []
    const errorSpy = vi.spyOn(loggerService, 'error').mockImplementation((...args: unknown[]) => {
      errorCalls.push(JSON.stringify(args))
    })

    const events: AgentStreamEvent[] = []
    const stream = await service.invoke('p0-4 soft', makeSession('cherry-p04n'), new AbortController())
    stream.on('data', (e) => events.push(e))
    await waitFor(() => events.some((e) => e.type === 'chunk'), 2000)

    sse.push({
      type: 'subagent-start',
      sessionID: 'ses-p04n',
      data: {
        childSessionId: 'ses-child-p04n',
        ref: 'S2:步3',
        task: '写锚点',
        subagent: { name: 'Homura', kind: 'governance' }
      }
    })
    await waitFor(() => hoisted.registerChildSession.mock.calls.length === 1, 2000)
    await new Promise((r) => setTimeout(r, 300)) // 等异步 handleSubagentStart 失败路径落定
    errorSpy.mockRestore()

    // 绿断言（修复前红：返 null 时 if (registered) 不命中 → 沿用 kernel id 具现+建桥）
    expect(subagentStartChunks(events)).toHaveLength(0)
    expect(mod.childSessionCoordinator.getStatus('ses-child-p04n').state).toBe('idle')
    const errorText = errorCalls.join('\n')
    expect(errorText).toContain('Eureka handleSubagentStart failed')
    expect(errorText).toContain('P0-4') // 软失败上抛的 Error 带 P0-4 标记（可追溯）
  }, 15_000)
})

// ---- U6 结构化人机信号帧分发（S4.5 T6，契约 U6_human_signal_gateway.pyi 2.0.0） ------
// 变更文档：.trae/documents/20260901_模块6_U6投递链路.md §2.5/§6.4。
// 链路测试 TS 侧（帧到达模拟）：PY publish → 桥接 SSE 信封帧 u6_signal.v2.published
// （信封 {type, id=signal_id, data=UiSignal, sessionID=P1-3 顶层注入}）→ 主进程
// buildU6SignalPart 构造 eureka-u6-signal part → 渲染层 u6Signal store 接收去重
// （store 侧断言见 renderer store/__tests__/u6Signal.test.ts）。
describe('U6 信号帧 → part 构造（buildU6SignalPart）', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
  })
  afterEach(() => {
    vi.restoreAllMocks()
    restoreEnv()
  })

  it('合法信封帧（桥接 _u6_delivery_channel 形态）→ 构造 eureka-u6-signal part', async () => {
    const { mod } = await loadService({})
    const frame = {
      type: 'u6_signal.v2.published',
      id: 'sig-link-ts',
      sessionID: 'ses-t6-ts',
      data: {
        signal_id: 'sig-link-ts',
        signal_type: 'question_card',
        level: 'L3',
        session_id: 'ses-t6-ts',
        parent_session_id: null,
        payload: { source: 'governance_submission', question: { submission_id: 'sub_ts' } },
        created_at: '2026-09-01T23:00:00+08:00'
      }
    }
    const part = mod.buildU6SignalPart(frame)
    expect(part).not.toBeNull()
    expect(part!.type).toBe(mod.U6_SIGNAL_PART_TYPE)
    expect(part!.signal.signal_id).toBe('sig-link-ts')
    expect(part!.signal.signal_type).toBe('question_card')
    expect(part!.signal.session_id).toBe('ses-t6-ts')
  })

  it('缺 data / 缺 signal_id / 缺 session_id 残帧 → fail-closed 跳过（P1-4 对齐）', async () => {
    const { mod } = await loadService({})
    expect(mod.buildU6SignalPart({ type: 'u6_signal.v2.published', id: 'x' })).toBeNull()
    expect(
      mod.buildU6SignalPart({ type: 'u6_signal.v2.published', data: { signal_type: 'notification', session_id: 's' } })
    ).toBeNull()
    expect(
      mod.buildU6SignalPart({ type: 'u6_signal.v2.published', data: { signal_id: 'sig', signal_type: 'notification' } })
    ).toBeNull()
  })

  it('帧到达 relay（turn 外）→ bus 转发 eureka-u6-signal part；缺键帧零转发', async () => {
    const { service, mod } = await loadService({ EUREKA_TURN_WATCHDOG_IDLE_MS: '60000' })
    const sse = createControlledSse()
    installFetchRouter([
      { match: (url) => url.endsWith('/api/event'), handle: () => sse.response },
      { match: matchSessionCreate, handle: () => jsonResponse({ data: { id: 'ses-u6' } }) },
      { match: matchPrompt, handle: () => jsonResponse({}) }
    ])

    // 驱动一个回合注册常驻 relay（turn 结束后 relay 仍持有 ses-u6 频道订阅）
    const events: AgentStreamEvent[] = []
    const stream = await service.invoke('首轮', makeSession('cherry-u6'), new AbortController())
    stream.on('data', (e) => events.push(e))
    await waitFor(() => events.some((e) => e.type === 'chunk'), 2000)
    sse.push({ type: 'session.next.step.ended', sessionID: 'ses-u6', data: { finish: 'stop' } })
    expect(await waitFor(() => events.some((e) => e.type === 'complete'), 2000)).toBe(true)

    const { sessionStreamBus } = await import('../channels/SessionStreamBus')
    const received: Array<{ chunk?: { type?: string; signal?: { signal_id?: string } } }> = []
    sessionStreamBus.subscribe('cherry-u6', (c) => received.push(c as never))

    // turn 外 U6 信号帧 → relay 构造 part 推 bus
    sse.push({
      type: 'u6_signal.v2.published',
      id: 'sig-relay-1',
      sessionID: 'ses-u6',
      data: {
        signal_id: 'sig-relay-1',
        signal_type: 'notification',
        level: 'L2',
        session_id: 'ses-u6',
        parent_session_id: null,
        payload: { content: 'B8 升级通知' },
        created_at: '2026-09-01T23:00:00+08:00'
      }
    })
    expect(await waitFor(() => received.length === 1, 2000)).toBe(true)
    expect(received[0].chunk?.type).toBe(mod.U6_SIGNAL_PART_TYPE)
    expect(received[0].chunk?.signal?.signal_id).toBe('sig-relay-1')

    // 缺键残帧：零转发（fail-closed，渲染层永不收到去重键缺失的信号）
    const before = received.length
    sse.push({ type: 'u6_signal.v2.published', data: { signal_type: 'notification' } })
    await new Promise((r) => setTimeout(r, 300))
    expect(received.length).toBe(before)
  }, 15_000)

  // T16 ④-c 活测实证缺陷（2026-09-04，debug-u6-question-card-lost）：GUI 会话经
  // SessionMessageService 以 publishToBus=false 创建（防文本双渲染），turn 内到达的
  // U6 信号只进 HTTP SSE 流被 adapter 静默忽略，relay 路径活动 turn 跳过（防双发）
  // ——两侧同时不覆盖 → question_card 静默蒸发。carve-out：U6 part 不受
  // publishToBus=false 抑制（非文本，SSE 路径不消费，无双渲染风险）。
  it('turn 内 U6 信号帧 + publishToBus=false（GUI 会话形态）→ bus 仍收到 part（carve-out）；文本 chunk 不进 bus', async () => {
    const { mod } = await loadService({ EUREKA_TURN_WATCHDOG_IDLE_MS: '60000' })
    const service = new mod.default({ publishToBus: false })
    const sse = createControlledSse()
    installFetchRouter([
      { match: (url) => url.endsWith('/api/event'), handle: () => sse.response },
      { match: matchSessionCreate, handle: () => jsonResponse({ data: { id: 'ses-u6-gui' } }) },
      { match: matchPrompt, handle: () => jsonResponse({}) }
    ])

    const { sessionStreamBus } = await import('../channels/SessionStreamBus')
    const received: Array<{ chunk?: { type?: string; signal?: { signal_id?: string } } }> = []
    sessionStreamBus.subscribe('cherry-u6-gui', (c) => received.push(c as never))

    const events: AgentStreamEvent[] = []
    const stream = await service.invoke('首轮', makeSession('cherry-u6-gui'), new AbortController())
    stream.on('data', (e) => events.push(e))

    // turn 内文本 chunk：publishToBus=false 抑制语义保持不变（不进 bus，防双渲染）
    sse.push({ type: 'session.next.text.delta', sessionID: 'ses-u6-gui', data: { text: 'hi' } })
    expect(await waitFor(() => events.some((e) => e.type === 'chunk'), 2000)).toBe(true)
    expect(received.length).toBe(0)

    // turn 内 U6 信号帧：carve-out 生效——bus 收到 eureka-u6-signal part
    sse.push({
      type: 'u6_signal.v2.published',
      id: 'sig-in-turn-1',
      sessionID: 'ses-u6-gui',
      data: {
        signal_id: 'sig-in-turn-1',
        signal_type: 'question_card',
        level: 'L3',
        session_id: 'ses-u6-gui',
        parent_session_id: null,
        payload: { source: 'governance_submission', question: { submission_id: 'sub_gui', question_id: 'gq_x' } },
        created_at: '2026-09-04T12:42:48+08:00'
      }
    })
    expect(await waitFor(() => received.length === 1, 2000)).toBe(true)
    expect(received[0].chunk?.type).toBe(mod.U6_SIGNAL_PART_TYPE)
    expect(received[0].chunk?.signal?.signal_id).toBe('sig-in-turn-1')

    sse.push({ type: 'session.next.step.ended', sessionID: 'ses-u6-gui', data: { finish: 'stop' } })
    expect(await waitFor(() => events.some((e) => e.type === 'complete'), 2000)).toBe(true)
  }, 15_000)
})

// ---- S4.5 T10.5 P4-1（2026-09-02）：relay 条目注销（幽灵父消费广播——H1） ------
// 变更文档：.trae/documents/20260902_模块0_P4进程内存态恢复语义.md §2.1。
// 冻结条款：20260831_模块0_四端幂等性设计勘察与增强方案.md §二 P4（勘察隐患 H1：
// 全类无 unregister，deleteSession 不通知 relay → 幽灵父仍在消费广播——F-Q 双父土壤）。
// 红锚（修复前）：SessionRelay 无注销 API——deleteSession 后 listener 仍存活，
// 已删会话上下文继续消费广播（subagent-start 具现/置脏/publish 到已删频道）。
// 绿（修复后）：unregisterByCherryId 注销 listener + sessions/activeTurns/dirty 条目，
// 广播不再到达已删会话上下文；存活父不受影响（幂等：未注册返回 false）。
describe('P4-1 relay 条目注销（deleteSession 后广播不再到达已删会话上下文）', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
    hoisted.registerChildSession.mockResolvedValue('cherry-child-p41')
  })
  afterEach(() => {
    vi.restoreAllMocks()
    restoreEnv()
  })

  /** 驱动一个正常回合到完结（与 F-Q 块内同名函数同实现——块级作用域不可跨块复用）。 */
  async function driveTurnToCompletion(
    service: InstanceType<TimingModule['default']>,
    sse: ReturnType<typeof createControlledSse>,
    cherryId: string,
    kernelSessionId: string
  ): Promise<void> {
    const events: AgentStreamEvent[] = []
    const stream = await service.invoke('首轮', makeSession(cherryId), new AbortController())
    stream.on('data', (e) => events.push(e))
    await waitFor(() => events.some((e) => e.type === 'chunk'), 2000)
    sse.push({ type: 'session.next.step.ended', sessionID: kernelSessionId, data: { finish: 'stop' } })
    const done = await waitFor(() => events.some((e) => e.type === 'complete'), 2000)
    expect(done).toBe(true)
  }

  /** 双会话 fetch 路由：两个核会话 id 依次分发。 */
  function installDualSessionRouter(
    sse: ReturnType<typeof createControlledSse>,
    kernelIds: string[]
  ): void {
    let sessionSeq = 0
    installFetchRouter([
      { match: (url) => url.endsWith('/api/event'), handle: () => sse.response },
      { match: matchSessionCreate, handle: () => jsonResponse({ data: { id: kernelIds[sessionSeq++] ?? `ses-${sessionSeq}` } }) },
      { match: matchPrompt, handle: () => jsonResponse({}) },
      { match: matchMessages, handle: () => jsonResponse({ data: [] }) },
      {
        match: (url) => /\/api\/governance\/child\/[^/]+\/status$/.test(url),
        handle: () => jsonResponse({ data: { ok: false } })
      }
    ])
  }

  it('P4-1：注销后 subagent-start 广播不再被已删父具现，存活父不受影响', async () => {
    const { service, mod } = await loadService({ EUREKA_TURN_WATCHDOG_IDLE_MS: '60000' })
    const sse = createControlledSse()
    installDualSessionRouter(sse, ['ses-p41a', 'ses-p41b'])

    // 双父 relay 常驻（turn 结束后 listener 存活）
    await driveTurnToCompletion(service, sse, 'cherry-p41a', 'ses-p41a')
    await driveTurnToCompletion(service, sse, 'cherry-p41b', 'ses-p41b')

    // 删除会话 cherry-p41a → relay 注销（P4-1；红锚阶段：方法不存在 = TypeError 红）
    expect(mod.sessionRelay.unregisterByCherryId('cherry-p41a')).toBe(true)

    // 已删父的广播（无 sessionID 键 → dispatch 广播，parentSessionId 指向已删父 ses-p41a）
    sse.push({
      type: 'subagent-start',
      parentSessionId: 'ses-p41a',
      childSessionId: 'ses-child-p41a',
      ref: 'S2:步1',
      task: '写锚点',
      subagent: { name: 'Homura', kind: 'governance' }
    })
    await new Promise((r) => setTimeout(r, 300))
    // 绿断言（修复前红：幽灵 listener 仍在 → 已删父照样具现）
    expect(hoisted.registerChildSession).not.toHaveBeenCalled()

    // 存活父不受影响：注销只针对已删 cherryId
    sse.push({
      type: 'subagent-start',
      parentSessionId: 'ses-p41b',
      childSessionId: 'ses-child-p41b',
      ref: 'S2:步2',
      task: '写锚点',
      subagent: { name: 'Homura', kind: 'governance' }
    })
    await waitFor(() => hoisted.registerChildSession.mock.calls.length === 1, 2000)
    expect(hoisted.registerChildSession).toHaveBeenCalledWith('cherry-p41b', 'ses-child-p41b', 'Homura', undefined) // T9-G.3b：同上适配

    // 幂等：重复注销已删条目返回 false，不抛错
    expect(mod.sessionRelay.unregisterByCherryId('cherry-p41a')).toBe(false)
  }, 15_000)

  it('P4-1：注销后普通事件不再 publish 到已删 cherryId 频道（零帧）且 dirty 清除', async () => {
    const { service, mod } = await loadService({ EUREKA_TURN_WATCHDOG_IDLE_MS: '60000' })
    const sse = createControlledSse()
    installDualSessionRouter(sse, ['ses-p41c'])

    await driveTurnToCompletion(service, sse, 'cherry-p41c', 'ses-p41c')

    const { sessionStreamBus } = await import('../channels/SessionStreamBus')

    // 置脏锚：定向发一帧（无订阅者 → P3-3 边沿置脏）
    sse.push({ type: 'session.next.text.delta', sessionID: 'ses-p41c', data: { delta: '置脏帧' } })
    expect(await waitFor(() => mod.sessionRelay.isDirty('cherry-p41c'), 2000)).toBe(true)

    // 订阅已删频道（模拟视图重建）后注销 → 后续帧不得到达（listener 已 unsubscribe）
    const frames: string[] = []
    sessionStreamBus.subscribe('cherry-p41c', (e) => frames.push(e.type))
    expect(mod.sessionRelay.unregisterByCherryId('cherry-p41c')).toBe(true)

    sse.push({ type: 'session.next.text.delta', sessionID: 'ses-p41c', data: { delta: '注销后帧' } })
    await new Promise((r) => setTimeout(r, 300))

    // 绿断言（修复前红：零帧判定失败——幽灵 listener 继续 publish；dirty 残留）
    expect(frames).toHaveLength(0)
    expect(mod.sessionRelay.isDirty('cherry-p41c')).toBe(false)
  }, 15_000)

  it('F2：turn 外 kernel 回合终态帧在 bus 有订阅者时同样置脏（观看中被渲染丢弃的对账收口）', async () => {
    // 缺陷锚（2026-09-04 ④-c r5 活测）：用户观看中批准请示卡 → kernel 自主回合
    // 文本帧经 bus 送达（有订阅者 → P3-3 不置脏），但渲染层 exchangeDoneRef 守卫
    // 静默丢弃 → 切换会话走本地缓存永远不见回传消息。修复：turn 外终态帧无条件
    // 置脏 → 下次视图打开核快照回填补齐。本用例 pre-fix 红：有订阅者时 dirty 不置位。
    const { service, mod } = await loadService({ EUREKA_TURN_WATCHDOG_IDLE_MS: '60000' })
    const sse = createControlledSse()
    installDualSessionRouter(sse, ['ses-f2'])
    await driveTurnToCompletion(service, sse, 'cherry-f2', 'ses-f2')

    const { sessionStreamBus } = await import('../channels/SessionStreamBus')
    // 观看中：bus 有订阅者
    const unsubscribe = sessionStreamBus.subscribe('cherry-f2', () => {})
    try {
      // turn 外 kernel 自主回合：文本帧 + 回合终态帧（session.status idle）
      sse.push({ type: 'session.next.text.started', sessionID: 'ses-f2' })
      sse.push({ type: 'session.next.text.delta', sessionID: 'ses-f2', data: { delta: '回传' } })
      sse.push({ type: 'session.status', sessionID: 'ses-f2', data: { status: 'idle' } })
      expect(await waitFor(() => mod.sessionRelay.isDirty('cherry-f2'), 2000)).toBe(true)
    } finally {
      unsubscribe()
    }
  }, 15_000)

  it('F3：turn 外 subagent-start 登记后向父会话 bus 发射委派块 chunk（治理子会话具现）', async () => {
    // 缺陷锚（2026-09-04 ④-c r5 活测）：批准后 Geass 子会话经 kernel spawn +
    // subagent-start 事件注入，relay 做了登记+流桥但不发射 chunk → 渲染层
    // 委派块永不具现（DelegatedRunningBar 无源）。pre-fix 红：bus 零 raw chunk。
    const { service } = await loadService({ EUREKA_TURN_WATCHDOG_IDLE_MS: '60000' })
    const sse = createControlledSse()
    installDualSessionRouter(sse, ['ses-f3'])
    await driveTurnToCompletion(service, sse, 'cherry-f3', 'ses-f3')

    const { sessionStreamBus } = await import('../channels/SessionStreamBus')
    const frames: Array<{ type: string; chunkType?: string; rawType?: string }> = []
    const unsubscribe = sessionStreamBus.subscribe('cherry-f3', (e) => {
      frames.push({
        type: e.type,
        chunkType: e.type === 'chunk' ? (e.chunk as { type?: string })?.type : undefined,
        rawType:
          e.type === 'chunk'
            ? ((e.chunk as { rawValue?: { type?: string } })?.rawValue?.type ?? undefined)
            : undefined
      })
    })
    try {
      // turn 外 kernel 侧治理 dispatch：subagent-start（归属键齐全）
      sse.push({
        type: 'subagent-start',
        parentSessionId: 'ses-f3',
        childSessionId: 'ses-child-f3',
        ref: 'sub_f3',
        task: '执行已批准的契约写入',
        subagent: { name: 'Geass', kind: 'authority' }
      })
      // 登记（registerChildSession mock 回填 cherry child id）+ chunk 发射
      await waitFor(() => frames.some((f) => f.rawType === 'subagent-start'), 2000)
      const start = frames.find((f) => f.rawType === 'subagent-start')
      expect(start).toBeTruthy()
      expect(start!.type).toBe('chunk')
      expect(start!.chunkType).toBe('raw')
    } finally {
      unsubscribe()
    }
  }, 15_000)
})

// ---- 2026-12-08 最终回复漏吐修复（D）：turn settle 宽限 ---------------------------------
// 缺陷锚：app log 实证 session.next.step.ended(finish=stop) 可先于同 bot 的
// session.next.text.* durable 帧到达；立即 settle 会让迟到 text 帧被 turn-listener
// DROPPED(settled) 丢弃 → live 消息停在 unknown 占位（下一次输入的历史快照才补回）。
// 变更档 = .trae/documents/20261208_模块8_最终回复漏吐修复.md。
// 红先证：改前 step.ended 立即 settle ⇒ 随后 text.* 被 DROP ⇒ 无 text-end chunk（断言失败）。
describe('最终回复漏吐 D：step.ended 先于 text 帧的 settle 宽限', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
  })
  afterEach(() => {
    vi.restoreAllMocks()
    restoreEnv()
  })

  const dispatchModEvent = (mod: TimingModule, event: KernelEvent): void => {
    ;(mod.globalEventStream as unknown as { dispatch: (e: KernelEvent) => void }).dispatch(event)
  }

  it('RED→GREEN：宽限内迟到 text.* 不被 DROPPED，text-end 全文被 emit 且延迟后正常 complete', async () => {
    const { mod, service } = await loadService({
      // 看门狗放大到测试全程不触发（本用例不测看门狗；终态由注入事件驱动）
      EUREKA_TURN_WATCHDOG_IDLE_MS: '60000'
    })
    const sse = createControlledSse()
    installFetchRouter([
      { match: (url) => url.endsWith('/api/event'), handle: () => sse.response },
      { match: matchSessionCreate, handle: () => jsonResponse({ data: { id: 'ses-grace' } }) },
      { match: matchPrompt, handle: () => jsonResponse({}) },
      { match: matchMessages, handle: () => jsonResponse({ data: [] }) }
    ])

    const events: AgentStreamEvent[] = []
    const stream = await service.invoke('grace', makeSession('cherry-grace'), new AbortController())
    stream.on('data', (e) => events.push(e))
    expect(await waitFor(() => mod.globalEventStream.hasSubscribers('ses-grace'), 3000)).toBe(true)

    const t0 = Date.now()
    // 同一 dispatch 序列：step.ended 先到，text.* 随后落在 TURN_SETTLE_GRACE_MS 窗口内。
    dispatchModEvent(mod, { type: 'session.next.step.ended', sessionID: 'ses-grace', data: { finish: 'stop' } })
    dispatchModEvent(mod, { type: 'session.next.text.started', sessionID: 'ses-grace', data: {} })
    dispatchModEvent(mod, { type: 'session.next.text.delta', sessionID: 'ses-grace', data: { delta: '最终回复' } })
    dispatchModEvent(mod, {
      type: 'session.next.text.ended',
      sessionID: 'ses-grace',
      data: { textID: 'p-grace', messageID: 'm-grace', text: '最终回复' }
    })

    // GREEN：迟到 text-end 全文必须被 emit（改前 DROPPED(settled) ⇒ 无此 chunk）
    const gotText = await waitFor(
      () =>
        events.some(
          (e) =>
            e.type === 'chunk' &&
            (e as { chunk?: { type?: string; text?: string } }).chunk?.type === 'text-end' &&
            (e as { chunk?: { text?: string } }).chunk?.text === '最终回复'
        ),
      2000
    )
    expect(gotText).toBe(true)

    // 且 turn 仍正常收口（宽限结束 settle → complete）
    const done = await waitFor(() => events.some((e) => e.type === 'complete'), 2000)
    expect(done).toBe(true)

    // 宽限下界：complete 至少约 120ms 宽限之后（改前立即 settle ⇒ 远小于该下界）
    expect(Date.now() - t0).toBeGreaterThanOrEqual(90)
  }, 15_000)
})
