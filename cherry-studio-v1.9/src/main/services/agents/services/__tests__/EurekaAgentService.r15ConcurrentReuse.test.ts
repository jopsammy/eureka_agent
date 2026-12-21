// R15 W2-E3：同 session 并发复用拒绝（typed error）与并发需求 fork 新 session
//
// 变更文档：.trae/documents/20261118_模块0_并发复用拒绝与fork.md（issue_id 模块0-20261118-10）
// 契约（R15 W2-E3 A-F）：
//   A 同一 childSessionId 已有活跃 run 时第二次 start ⇒ typed error
//     `{ok:false, error:'EUREKA_CHILD_SESSION_BUSY'}`；不得 `{ok:true}` 静默复用；
//     不得产生两个独立运行。
//   B 幂等与并发显式区分：`attach()` = 重连/重复注册（幂等 ok，单订阅）；
//     `start()` = strict 运行启动（并发第二次 ⇒ BUSY）。两入口分别覆盖。
//   C fork：并发需求建新 session（新 childSessionId）⇒ 独立节点；两 run 互不抑制。
//   D 状态不被污染：拒绝不改既有 run 状态（不得把 running 置 failed）；
//     fork 失败 ⇒ typed error + orphan 显式回报（不留无记录半状态）。
//   F 红先证：改前 `start` 第二次返回 {ok:true} ⇒ 本文件 A 组断言 RED；
//     改后一次 ok + 一次 BUSY ⇒ GREEN；fork 断言新 id ≠ 旧 id。
//
// 红先证（两跑制）：
//   RED  = `test_reports/r15/w2/e3/red/prefix/ChildSessionCoordinator.ts`（改前实现 +
//          仅供导入解析的最小表面：attach = 改前 start 别名）覆盖产品文件后运行本文件。
//   GREEN = 修复后同文件全绿。
//
// 器械自检（观测动作发生性）：subscribe 调用数、双跑 execution 计数、唯一 session id 数
// 均在断言中机判；观测动作未发生（subscribeCalls=0 等）即失败，不判绿。

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { ChildSessionCoordinator, CHILD_SESSION_BUSY } from '../channels/ChildSessionCoordinator'

type TestEvent = { sessionID: string; type: string; text?: string }

type Harness = {
  listeners: Map<string, (event: TestEvent) => void>
  subscribeCalls: number
  emit: (sessionId: string, event: TestEvent) => void
}

/** 器械自检夹具：subscribe 计数 + 按 sid 的事件注入通道。 */
const makeHarness = (): Harness => {
  const harness: Harness = {
    listeners: new Map(),
    subscribeCalls: 0,
    emit: (sessionId, event) => {
      harness.listeners.get(sessionId)?.(event)
    }
  }
  return harness
}

const createCoordinator = (harness: Harness) =>
  new ChildSessionCoordinator<TestEvent>({
    subscribe: (sessionId, listener) => {
      harness.subscribeCalls += 1
      harness.listeners.set(sessionId, listener)
      return () => {
        harness.listeners.delete(sessionId)
      }
    },
    getSessionId: (event) => event.sessionID,
    isTurnComplete: (event, childSessionId) =>
      event.sessionID === childSessionId && (event.type === 'done' || event.type === 'fail'),
    isTurnFailed: (event, childSessionId) => event.sessionID === childSessionId && event.type === 'fail',
    mapEvent: (event) => (event.type === 'delta' ? ({ type: 'text-delta', text: event.text } as never) : null)
  })

/** StartResult 的测试侧只读视图（联合类型窄化用；不改产品契约）。 */
type StartView = {
  ok: boolean
  childSessionId?: string
  runId?: number
  error?: string
  state?: string
}

const view = (result: unknown): StartView => result as StartView

describe('R15 W2-E3 A/B：并发复用拒绝（typed BUSY）与幂等 attach 显式区分', () => {
  it('R15-E3-A1 并发两次 start（Promise.all）⇒ 恰一次 ok + 一次 typed BUSY，单订阅', async () => {
    const harness = makeHarness()
    const coordinator = createCoordinator(harness)

    const [first, second] = (await Promise.all([
      coordinator.start('child-a'),
      coordinator.start('child-a')
    ])) as unknown[]

    const a = view(first)
    const b = view(second)
    // 器械自检：两次调用确实执行（观测动作发生性）——顺序固定（同一 tick 内同步准入）。
    expect([a.ok, b.ok]).toEqual([true, false])
    expect(a.runId).toBe(1)
    expect(b).toMatchObject({ error: CHILD_SESSION_BUSY, childSessionId: 'child-a', state: 'running', runId: 1 })
    // 不得产生第二个运行（单订阅 = 单一运行实体）
    expect(harness.subscribeCalls).toBe(1)
    expect(harness.listeners.size).toBe(1)
    expect(coordinator.getStatus('child-a').state).toBe('running')
  })

  it('R15-E3-A2 顺序第二次 start ⇒ typed BUSY（不静默复用）', async () => {
    const harness = makeHarness()
    const coordinator = createCoordinator(harness)

    const first = view(await coordinator.start('child-a'))
    const second = view(await coordinator.start('child-a'))

    expect(first.ok).toBe(true)
    expect(second.ok).toBe(false)
    expect(second.error).toBe('EUREKA_CHILD_SESSION_BUSY')
    expect(second.state).toBe('running')
    expect(second.runId).toBe(first.runId)
    expect(harness.subscribeCalls).toBe(1)
  })

  it('R15-E3-A3 拒绝不改变既有 run 状态（不置 failed、不重复广播）', async () => {
    const harness = makeHarness()
    const coordinator = createCoordinator(harness)
    await coordinator.start('child-a')
    const before = { ...coordinator.getStatus('child-a') }

    const states: string[] = []
    coordinator.onLifecycleChange('child-a', (s) => states.push(s.state))
    const rejected = view(await coordinator.start('child-a'))

    expect(rejected.ok).toBe(false)
    expect(coordinator.getStatus('child-a')).toEqual(before)
    // 拒绝路径零状态迁移（不广播 opening/running/failed）
    expect(states).toEqual([])
  })

  it('R15-E3-B1 attach 幂等（重连/重复注册）与 start 严格语义分离', async () => {
    const harness = makeHarness()
    const coordinator = createCoordinator(harness)

    const first = view(await coordinator.start('child-a'))
    const reattached = view(await coordinator.attach('child-a'))
    const attachedAgain = view(await coordinator.attach('child-a'))

    // attach：幂等 ok、复用同一 run（同 runId）、不新增订阅
    expect(reattached.ok).toBe(true)
    expect(attachedAgain.ok).toBe(true)
    expect(reattached.runId).toBe(first.runId)
    expect(attachedAgain.runId).toBe(first.runId)
    expect(harness.subscribeCalls).toBe(1)

    // 同一时刻的「运行启动」仍被拒绝（两语义不混同）
    const strict = view(await coordinator.start('child-a'))
    expect(strict.ok).toBe(false)
    expect(strict.error).toBe('EUREKA_CHILD_SESSION_BUSY')
  })

  it('R15-E3-B2 无活跃 run 时 attach 也能建立 run（与 start 同起点，非空操作）', async () => {
    const harness = makeHarness()
    const coordinator = createCoordinator(harness)

    const attached = view(await coordinator.attach('child-a'))

    expect(attached.ok).toBe(true)
    expect(attached.runId).toBe(1)
    expect(harness.subscribeCalls).toBe(1)
    expect(coordinator.getStatus('child-a').state).toBe('running')
  })

  it('R15-E3-C3 同一 sid 顺序新 run：上一条 run 终态墓碑被复位，新 run 获得更大 runId', async () => {
    const harness = makeHarness()
    const coordinator = createCoordinator(harness)
    const first = view(await coordinator.start('child-a'))
    harness.emit('child-a', { sessionID: 'child-a', type: 'done' })
    expect(coordinator.getStatus('child-a').state).toBe('succeeded')

    const second = view(await coordinator.start('child-a'))

    expect(second.ok).toBe(true)
    expect(second.runId).toBe((first.runId ?? 0) + 1)
    expect(coordinator.getStatus('child-a').state).toBe('running')
    expect(harness.subscribeCalls).toBe(2)
  })
})

// ---- fork 层（服务模块级；桥 / 登记 / 节点由 spy 与 mock 隔离） -------------------------

const hoisted = vi.hoisted(() => ({
  registerChildSession: vi.fn(),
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
    getKernelSessionMapping: vi.fn(),
    getSession: vi.fn(),
    registerKernelMirrorSession: vi.fn()
  }
}))

type Mod = typeof import('../EurekaAgentService')

type StreamStub = {
  subscribeCalls: number
  emit: (sid: string, event: Record<string, unknown>) => void
  listenerCount: (sid: string) => number
}

/** 替换全局事件流订阅（避免测试期建 SSE 连接），按 sid 记录 listener = 器械自检面。 */
function installStreamStub(mod: Mod): StreamStub {
  const listeners = new Map<string, Set<(event: unknown) => void>>()
  const stub: StreamStub = {
    subscribeCalls: 0,
    emit: (sid, event) => {
      for (const listener of listeners.get(sid) ?? []) listener(event)
    },
    listenerCount: (sid) => (listeners.get(sid) ?? new Set()).size
  }
  vi.spyOn(mod.globalEventStream, 'subscribe').mockImplementation(((
    sessionId: string,
    listener: (event: unknown) => void
  ) => {
    stub.subscribeCalls += 1
    let set = listeners.get(sessionId)
    if (!set) {
      set = new Set()
      listeners.set(sessionId, set)
    }
    set.add(listener)
    return () => {
      set?.delete(listener)
    }
  }) as never)
  return stub
}

const jsonResponse = (body: unknown, status = 200): Response =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })

interface ForkRouterState {
  sessionCreateCalls: number
  sessionCreateBodies: unknown[]
}

/** 只应答 `POST /api/session`（fork 建会话）；其余请求一律失败（不静默）。 */
function installForkRouter(respond: (call: number, body: unknown) => Response): ForkRouterState {
  const state: ForkRouterState = { sessionCreateCalls: 0, sessionCreateBodies: [] }
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    const url = String(input)
    if (url.includes('/api/session') && String((init as RequestInit | undefined)?.method) === 'POST') {
      state.sessionCreateCalls += 1
      const body = JSON.parse(String((init as RequestInit).body ?? '{}')) as unknown
      state.sessionCreateBodies.push(body)
      return respond(state.sessionCreateCalls, body)
    }
    throw new Error(`unexpected fetch in test: ${url}`)
  })
  return state
}

async function loadModule(): Promise<Mod> {
  vi.resetModules()
  const mod = await import('../EurekaAgentService')
  const { resetBeforeFirstPromptHandlers } = await import('../../../idepanel/sessionBaseline')
  resetBeforeFirstPromptHandlers()
  return mod
}

describe('R15 W2-E3 C/D：并发需求 fork 新 session（独立节点，互不抑制）', () => {
  beforeEach(() => {
    hoisted.registerChildSession.mockReset()
    hoisted.ensureReady.mockReset()
    hoisted.ensureReady.mockResolvedValue(undefined)
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('R15-E3-C1 fork 建新 session（新 id ≠ 旧 id）⇒ 独立节点 + 两个 run 互不抑制', async () => {
    const mod = await loadModule()
    const stream = installStreamStub(mod)
    const bridgeSpy = vi.spyOn(mod.sessionRelay, 'startChildStreamBridge').mockImplementation(() => {})
    hoisted.registerChildSession.mockResolvedValue('session_fork_cherry_1')
    const router = installForkRouter(() => jsonResponse({ data: { id: 'ses_fork_kid_1' } }))

    // 既有 run（并发需求的「被撞」session）
    const oldStart = view(await mod.childSessionCoordinator.start('ses_busy_old'))
    expect(oldStart.ok).toBe(true)

    // 并发第二次运行请求 ⇒ typed BUSY（不静默复用）
    const duplicate = view(await mod.childSessionCoordinator.start('ses_busy_old'))
    expect(duplicate.ok).toBe(false)
    expect(duplicate.error).toBe('EUREKA_CHILD_SESSION_BUSY')

    // 并发需求路径：fork 新 session
    const forked = (await mod.forkChildSessionRun({
      parentCherryId: 'cherry_parent',
      forkedFromKernelSessionId: 'ses_busy_old',
      agentId: 'eureka',
      governanceType: 'subagent'
    })) as unknown as {
      ok: boolean
      mode?: string
      childKernelSessionId?: string
      childSessionId?: string
      runId?: number
      code?: string
    }

    expect(forked.ok).toBe(true)
    expect(forked.mode).toBe('fork')
    expect(forked.childKernelSessionId).toBe('ses_fork_kid_1')
    expect(forked.childSessionId).toBe('session_fork_cherry_1')
    // 器械自检：唯一 session id 数 = 2（新 id 确实 ≠ 旧 id）、桥请求恰 1 次
    expect(new Set(['ses_busy_old', forked.childKernelSessionId]).size).toBe(2)
    expect(router.sessionCreateCalls).toBe(1)
    expect(router.sessionCreateBodies[0]).toMatchObject({ agent: 'eureka' })
    expect((router.sessionCreateBodies[0] as Record<string, unknown>).id).toBeUndefined()

    // 独立节点：森林父 = 同一父；新 run 与旧 run 各自 running
    expect(mod.sessionRelay.hasNode('session_fork_cherry_1')).toBe(true)
    expect(mod.sessionRelay.parentOf('session_fork_cherry_1')).toBe('cherry_parent')
    expect(bridgeSpy).toHaveBeenCalledWith('ses_fork_kid_1', 'session_fork_cherry_1', 'eureka')
    expect(mod.childSessionCoordinator.getStatus('ses_busy_old').state).toBe('running')
    expect(mod.childSessionCoordinator.getStatus('ses_fork_kid_1').state).toBe('running')
    expect(forked.runId).toBe(1)
    expect(oldStart.runId).toBe(1)

    // 事件互不串流：旧 run 终态只让旧 run 收口，新 run 不受影响
    stream.emit('ses_busy_old', { type: 'session.status', sessionID: 'ses_busy_old', status: 'idle' })
    expect(mod.childSessionCoordinator.getStatus('ses_busy_old').state).toBe('succeeded')
    expect(mod.childSessionCoordinator.getStatus('ses_fork_kid_1').state).toBe('running')
    expect(stream.listenerCount('ses_fork_kid_1')).toBeGreaterThan(0)
  })

  it('R15-E3-C2 fork 不触碰被撞 run（状态/runId 不变），两者可各自终态', async () => {
    const mod = await loadModule()
    const stream = installStreamStub(mod)
    vi.spyOn(mod.sessionRelay, 'startChildStreamBridge').mockImplementation(() => {})
    hoisted.registerChildSession.mockResolvedValue('session_fork_cherry_2')
    installForkRouter(() => jsonResponse({ data: { id: 'ses_fork_kid_2' } }))

    const oldStart = view(await mod.childSessionCoordinator.start('ses_busy_old2'))
    const before = { ...mod.childSessionCoordinator.getStatus('ses_busy_old2') }
    const forked = (await mod.forkChildSessionRun({
      parentCherryId: 'cherry_parent',
      forkedFromKernelSessionId: 'ses_busy_old2'
    })) as unknown as { ok: boolean; childKernelSessionId: string; runId: number }

    expect(forked.ok).toBe(true)
    // 被撞 run 零变化
    expect(mod.childSessionCoordinator.getStatus('ses_busy_old2')).toEqual(before)
    expect(view(await mod.childSessionCoordinator.start('ses_busy_old2')).runId).toBe(oldStart.runId)

    // 新 run 先终态：旧 run 仍 running（后者不被前者抑制）
    stream.emit('ses_fork_kid_2', { type: 'session.status', sessionID: 'ses_fork_kid_2', status: 'idle' })
    expect(mod.childSessionCoordinator.getStatus('ses_fork_kid_2').state).toBe('succeeded')
    expect(mod.childSessionCoordinator.getStatus('ses_busy_old2').state).toBe('running')
  })

  it('R15-E3-D1 fork 登记失败 ⇒ typed error + orphan 核会话显式回报（不静默、不建节点）', async () => {
    const mod = await loadModule()
    installStreamStub(mod)
    vi.spyOn(mod.sessionRelay, 'startChildStreamBridge').mockImplementation(() => {})
    hoisted.registerChildSession.mockRejectedValue(new Error('db unavailable'))
    installForkRouter(() => jsonResponse({ data: { id: 'ses_fork_orphan_1' } }))

    const result = (await mod.forkChildSessionRun({
      parentCherryId: 'cherry_parent',
      forkedFromKernelSessionId: 'ses_busy_old3'
    })) as unknown as {
      ok: boolean
      code?: string
      error?: string
      orphanKernelSessionId?: string
      orphanChildSessionId?: string
    }

    expect(result.ok).toBe(false)
    expect(result.code).toBe('EUREKA_FORK_REGISTER_FAILED')
    expect(result.error).toContain('db unavailable')
    expect(result.orphanKernelSessionId).toBe('ses_fork_orphan_1')
    expect(result.orphanChildSessionId).toBeUndefined()
    // 半状态显式留痕：无 coordinator run、无森林节点
    expect(mod.childSessionCoordinator.getStatus('ses_fork_orphan_1').state).toBe('idle')
    expect(mod.sessionRelay.hasNode('ses_fork_orphan_1')).toBe(false)
  })

  it('R15-E3-D2 fork 建会话无 id ⇒ typed error（SESSION_CREATE_FAILED），不进入登记', async () => {
    const mod = await loadModule()
    installStreamStub(mod)
    hoisted.registerChildSession.mockResolvedValue('session_should_not_exist')
    installForkRouter(() => jsonResponse({ data: {} }))

    const result = (await mod.forkChildSessionRun({
      parentCherryId: 'cherry_parent',
      forkedFromKernelSessionId: 'ses_busy_old4'
    })) as unknown as { ok: boolean; code?: string; orphanKernelSessionId?: string }

    expect(result.ok).toBe(false)
    expect(result.code).toBe('EUREKA_FORK_SESSION_CREATE_FAILED')
    expect(result.orphanKernelSessionId).toBeUndefined()
    expect(hoisted.registerChildSession).not.toHaveBeenCalled()
  })

  it('R15-E3-D3 入参缺失 ⇒ INVALID_INPUT（不发任何桥请求）', async () => {
    const mod = await loadModule()
    installStreamStub(mod)
    const router = installForkRouter(() => jsonResponse({ data: { id: 'ses_never' } }))

    const result = (await mod.forkChildSessionRun({
      parentCherryId: '',
      forkedFromKernelSessionId: 'ses_busy_old5'
    })) as unknown as { ok: boolean; code?: string }

    expect(result.ok).toBe(false)
    expect(result.code).toBe('EUREKA_FORK_INVALID_INPUT')
    expect(router.sessionCreateCalls).toBe(0)
  })
})
