// F19 R4：嵌套呈现三缺口——主进程侧红先证（R4a 订阅补产 / R4c 热扫即时登记）。
//
// 变更档：.trae/documents/20261006_模块0_F19R4嵌套呈现三缺口.md
// 依据：e8nest 实证（L2 零块；登记 +17.3s）+ live 日志时序（核 created 16:41:32.610 →
//       cherry 送达 16:41:44.174，投递腿滞 ~11.6s；消费侧 12ms）。
//
// 红先证（旧实现）：
//   ① `restoreDelegationBlocksForView` 不存在 ⇒ 订阅打开 L1 视图不补产 ⇒ 帧零发射（RED）；
//   ② `ensureDelegationHotWatch` 不存在/无热扫 ⇒ turn 活跃期新子会话不登记（RED）。
//   ③ 接缝：热扫帧 restored 由核 time.created vs turnStartedAt 判定（历史帧 restored=true）。
//
// 模块加载纪律与 delegationBackfill.test.ts 同款（VITEST 守卫跳过自动接线，手动注入 deps）。

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  registerChildSession: vi.fn(),
  listChildSessions: vi.fn()
}))

vi.mock('@main/apiServer/utils', () => ({
  getAvailableProviders: vi.fn(() => [])
}))

vi.mock('@main/services/OpenCodeKernelManager', () => ({
  openCodeKernelManager: { ensureReady: vi.fn(), onReady: vi.fn(() => () => undefined) },
  buildKernelProviderConfig: vi.fn(() => ({ key: 'mock-provider', config: { models: {} } }))
}))

vi.mock('../SessionService', () => ({
  sessionService: {
    registerChildSession: hoisted.registerChildSession,
    registerKernelMirrorSession: vi.fn(),
    listChildSessions: hoisted.listChildSessions
  },
  normalizeGovernanceAgentName: (agent: string) => {
    const key = (agent ?? '').toLowerCase().replace(/-/g, '')
    if (key === 'gn004') return 'GN-004'
    if (key === 'geass') return 'Geass'
    if (key === 'homura') return 'Homura'
    return null
  }
}))
vi.mock('d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/SessionService.ts', () => ({
  sessionService: {
    registerChildSession: hoisted.registerChildSession,
    registerKernelMirrorSession: vi.fn(),
    listChildSessions: hoisted.listChildSessions
  },
  normalizeGovernanceAgentName: (agent: string) => {
    const key = (agent ?? '').toLowerCase().replace(/-/g, '')
    if (key === 'gn004') return 'GN-004'
    if (key === 'geass') return 'Geass'
    if (key === 'homura') return 'Homura'
    return null
  }
}))

type EurekaModule = typeof import('../EurekaAgentService')
type Frame = {
  sessionId?: string
  type?: string
  chunk?: { rawValue?: Record<string, unknown> }
  rawValue?: Record<string, unknown>
}

async function loadModule(): Promise<EurekaModule> {
  vi.resetModules()
  const mod = await import('../EurekaAgentService')
  const { resetBeforeFirstPromptHandlers } = await import('../../../idepanel/sessionBaseline')
  resetBeforeFirstPromptHandlers()
  return mod
}

const drain = async (): Promise<void> => {
  for (let i = 0; i < 6; i++) await Promise.resolve()
}

describe('F19 R4 主进程侧：R4a 订阅补产 + R4c 热扫即时登记（红先证）', () => {
  let mod: EurekaModule

  beforeEach(async () => {
    hoisted.registerChildSession.mockReset()
    hoisted.listChildSessions.mockReset().mockResolvedValue([])
    hoisted.registerChildSession.mockImplementation(async (_parent: string, childKernel: string) => `cherry_${childKernel}`)
    mod = await loadModule()
    vi.spyOn(mod.sessionRelay, 'startChildStreamBridge').mockImplementation(() => undefined)
    // W1b：restore 登记后会异步探子核 /state（失败软化）；默认拒绝网络访问，防测试触达真实桥。
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => {
        throw new Error('unexpected fetch in f19r4 test')
      })
    )
  })

  afterEach(() => {
    vi.useRealTimers()
    vi.restoreAllMocks()
    vi.unstubAllGlobals()
  })

  // ---- R4a：订阅补产（视图打开 → 该层直接子 restored 帧） ----------------------------------

  it('R 红→绿（R4a）：restoreDelegationBlocksForView 向本会话频道发直接子 restored 帧（task 行）', async () => {
    hoisted.listChildSessions.mockResolvedValue([
      {
        id: 'cherry_L1',
        name: 'E8NEST relay task T',
        agent_session_id: 'ses_L1',
        parent_session_id: 'cherry_main',
        source: 'delegation',
        governance_type: 'eureka'
      }
    ])
    const { sessionStreamBus } = await import('../channels/SessionStreamBus')
    const publishSpy = vi.spyOn(sessionStreamBus, 'publish')

    const fn = (mod as unknown as { restoreDelegationBlocksForView?: (id: string) => Promise<number> })
      .restoreDelegationBlocksForView
    // 旧实现：导出不存在 ⇒ 无可调用（本步零发射）⇒ 下方断言红
    await fn?.('cherry_main')

    expect(hoisted.listChildSessions).toHaveBeenCalledWith('cherry_main')
    const frames = publishSpy.mock.calls
      .map((c) => c[1] as Frame)
      .filter((f) => f?.sessionId === 'cherry_main' && f?.chunk?.rawValue?.type === 'subagent-start')
    expect(frames.length, 'R4a：直接子 restored 帧发射').toBeGreaterThanOrEqual(1)
    const rv = frames[0].chunk!.rawValue!
    expect(rv.restored).toBe(true)
    expect(rv.childSessionId).toBe('cherry_L1')
    expect(rv.childKernelSessionId).toBe('ses_L1')
    expect(rv.parentSessionId).toBe('cherry_main')
    expect(rv.ref).toBe('task_ses_L1')
    expect((rv.subagent as Record<string, unknown>).kind).toBe('task')
  })

  it('R 红→绿（R4a）：治理行帧带 governance_type（身份经注册表解析，不冒充 task）', async () => {
    hoisted.listChildSessions.mockResolvedValue([
      {
        id: 'cherry_g1',
        name: 'Homura',
        agent_session_id: 'ses_g1',
        parent_session_id: 'cherry_main',
        source: 'governance',
        governance_type: 'homura'
      }
    ])
    const { sessionStreamBus } = await import('../channels/SessionStreamBus')
    const publishSpy = vi.spyOn(sessionStreamBus, 'publish')

    const fn = (mod as unknown as { restoreDelegationBlocksForView?: (id: string) => Promise<number> })
      .restoreDelegationBlocksForView
    await fn?.('cherry_main')

    const frames = publishSpy.mock.calls
      .map((c) => c[1] as Frame)
      .filter((f) => f?.sessionId === 'cherry_main' && f?.chunk?.rawValue?.type === 'subagent-start')
    expect(frames.length).toBeGreaterThanOrEqual(1)
    const sub = frames[0].chunk!.rawValue!.subagent as Record<string, unknown>
    expect(sub.kind).toBe('governance')
    expect(sub.governance_type).toBe('homura')
  })

  // ---- R4c：热扫（turn 活跃期 ≤1s 检出 → 登记 + 发射） --------------------------------------

  const childInfo = (kernelSessionId: string, timeCreated: number) => ({
    kernelSessionId,
    parentKernelSessionId: 'ses_main',
    title: 'nested task T (@eureka subagent)',
    agent: 'eureka',
    timeCreated
  })

  it('R 红→绿（R4c）：turn 活跃期 1s 节拍检出核新子会话 ⇒ 登记 + 经 turn 发射器发 live 帧（restored=false）', async () => {
    vi.useFakeTimers()
    mod.sessionRelay.register('ses_main', 'cherry_main', 'agent_x')
    const emitter = vi.fn()
    mod.sessionRelay.markTurnActive('ses_main', emitter as never, Date.now())

    vi.stubGlobal(
      'fetch',
      vi.fn(async () => ({
        ok: true,
        json: async () => ({
          id: 'ses_child_a',
          agent: 'eureka',
          title: 'nested task T (@eureka subagent)',
          time: { created: Date.now() + 1000 }
        })
      }))
    )

    const ensure = (mod as unknown as { ensureDelegationHotWatch?: (deps: unknown) => void })
      .ensureDelegationHotWatch
    // 旧实现：导出不存在 ⇒ no-op（下方 advance 后断言红）
    ensure?.({
      listKernelSessions: async () => [childInfo('ses_child_a', Date.now() + 1000)],
      backfillDelayMs: 10 ** 9,
      reconnectPollMs: 10 ** 9
    })

    await drain()
    expect(hoisted.registerChildSession, 'D2：无事件不动作（事件驱动，非固定节拍）').not.toHaveBeenCalled()

    // D2（W4-01）：事件驱动——session.created 触发一次增量热扫（不再等 1s 节拍）
    ;(mod.globalEventStream as unknown as { dispatch: (e: unknown) => void }).dispatch({ type: 'session.created' })
    await vi.advanceTimersByTimeAsync(10)
    await drain()

    expect(hoisted.registerChildSession, 'R4c：事件触发检出登记').toHaveBeenCalled()
    expect(hoisted.registerChildSession.mock.calls[0][0]).toBe('cherry_main')
    expect(hoisted.registerChildSession.mock.calls[0][1]).toBe('ses_child_a')
    expect(emitter, 'R4c：live 帧经活跃 turn 发射器（与 turn 流同消息）').toHaveBeenCalledTimes(1)
    const frame = emitter.mock.calls[0][0] as Frame
    expect(frame.rawValue?.type).toBe('subagent-start')
    expect(frame.rawValue?.childSessionId).toBe('cherry_ses_child_a')
    expect(frame.rawValue?.restored, '接缝：本回合 spawn ⇒ live').toBe(false)

    // 幂等：再触发一次事件不重复发射（delegationBackfilledIds/bridged 门）
    ;(mod.globalEventStream as unknown as { dispatch: (e: unknown) => void }).dispatch({ type: 'session.created' })
    await vi.advanceTimersByTimeAsync(10)
    await drain()
    expect(emitter).toHaveBeenCalledTimes(1)
    expect(hoisted.registerChildSession).toHaveBeenCalledTimes(1)
  })

  it('R 红→绿（R4c 接缝）：历史帧（created < turnStartedAt）⇒ restored=true 经发射器下发（第三态）', async () => {
    vi.useFakeTimers()
    mod.sessionRelay.register('ses_main', 'cherry_main', 'agent_x')
    const emitter = vi.fn()
    const turnStart = Date.now()
    mod.sessionRelay.markTurnActive('ses_main', emitter as never, turnStart)

    vi.stubGlobal(
      'fetch',
      vi.fn(async () => ({
        ok: true,
        json: async () => ({
          id: 'ses_child_b',
          agent: 'eureka',
          time: { created: turnStart - 60_000 }
        })
      }))
    )

    const ensure = (mod as unknown as { ensureDelegationHotWatch?: (deps: unknown) => void })
      .ensureDelegationHotWatch
    ensure?.({
      listKernelSessions: async () => [childInfo('ses_child_b', turnStart - 60_000)],
      backfillDelayMs: 10 ** 9,
      reconnectPollMs: 10 ** 9
    })

    ;(mod.globalEventStream as unknown as { dispatch: (e: unknown) => void }).dispatch({ type: 'session.created' })
    await vi.advanceTimersByTimeAsync(10)
    await drain()

    expect(emitter).toHaveBeenCalledTimes(1)
    const frame = emitter.mock.calls[0][0] as Frame
    expect(frame.rawValue?.restored, '接缝：历史重放 ⇒ restored=true（不冒充 live）').toBe(true)
  })

  it('R 红→绿（R4c 深度 2）：孙会话（parent=L1 子 relay）检出不依赖主 sessions 表（全链父解析）', async () => {
    vi.useFakeTimers()
    // 主会话 relay + L1 子 relay（模拟 L1 已先行登记）——旧回填 getRelay 只见主 sessions 表 ⇒ 孙辈结构性 skippedNoParent
    mod.sessionRelay.register('ses_main', 'cherry_main', 'agent_x')
    mod.sessionRelay.registerChildRelay('ses_L1', 'cherry_L1', 'agent_x', 'cherry_main')
    const emitterL1 = vi.fn()
    mod.sessionRelay.markTurnActive('ses_L1', emitterL1 as never, Date.now())

    vi.stubGlobal(
      'fetch',
      vi.fn(async () => ({
        ok: true,
        json: async () => ({ id: 'ses_grand', agent: 'eureka', time: { created: Date.now() + 1000 } })
      }))
    )
    const ensure = (mod as unknown as { ensureDelegationHotWatch?: (deps: unknown) => void })
      .ensureDelegationHotWatch
    ensure?.({
      listKernelSessions: async () => [
        {
          kernelSessionId: 'ses_grand',
          parentKernelSessionId: 'ses_L1',
          title: 'grand task U (@eureka subagent)',
          agent: 'eureka',
          timeCreated: Date.now() + 1000
        }
      ],
      backfillDelayMs: 10 ** 9,
      reconnectPollMs: 10 ** 9
    })

    ;(mod.globalEventStream as unknown as { dispatch: (e: unknown) => void }).dispatch({ type: 'session.created' })
    await vi.advanceTimersByTimeAsync(10)
    await drain()

    expect(hoisted.registerChildSession).toHaveBeenCalled()
    expect(hoisted.registerChildSession.mock.calls[0][0]).toBe('cherry_L1')
    expect(hoisted.registerChildSession.mock.calls[0][1]).toBe('ses_grand')
  })
})
