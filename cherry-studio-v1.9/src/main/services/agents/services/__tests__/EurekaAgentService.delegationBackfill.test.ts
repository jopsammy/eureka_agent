// T9-C.2/C.3（2026-09-27，变更档 20260927_模块0_普通子会话通路融合落地.md）：
// B2 委派呈现回填器（差集兜底）+ E4 合成事件消费分流（kind=task）单测。
// 红先证（I8）：实现前全部红（startDelegationPresentationBackfill 不存在 /
// registerChildSession 无 task 参数化 / subagent-start kind=task 走 Homura 默认）。
//
// 模块加载纪律：与 kernelMirror.test.ts 同款（VITEST 守卫跳过自动接线，手动注入 deps）。
// mock 手法（手法 #5）：核 session 记录形状从 D1 生产 deps 同源映射（mapKernelSessionRecord：
// {kernelSessionId, parentKernelSessionId, agent, title}）派生；title 两形态从
// 2026-09-27 GET :4096/session 实测（task='X (@eureka subagent)' / 治理='Child session - <ISO>'）。

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  registerChildSession: vi.fn(),
  registerKernelMirrorSession: vi.fn()
}))

vi.mock('@main/apiServer/utils', () => ({
  getAvailableProviders: vi.fn(() => [])
}))

vi.mock('@main/services/OpenCodeKernelManager', () => ({
  openCodeKernelManager: { ensureReady: vi.fn() },
  buildKernelProviderConfig: vi.fn(() => ({ key: 'mock-provider', config: { models: {} } }))
}))

vi.mock('../SessionService', () => ({
  sessionService: {
    registerChildSession: hoisted.registerChildSession,
    registerKernelMirrorSession: hoisted.registerKernelMirrorSession
  },
  normalizeGovernanceAgentName: (agent: string) => {
    const key = (agent ?? '').toLowerCase().replace(/-/g, '')
    if (key === 'gn004') return 'GN-004'
    if (key === 'geass') return 'Geass'
    if (key === 'homura') return 'Homura'
    return null
  }
}))

// 2026-08-26 §4.9 同类坑（SessionService.test.ts 头注先例）：rolldown-vite 下
// 相对路径 vi.mock 拦截不稳定（同一文件不同运行或绿或炸——实测 G-1 起连环
// this.store.get/app.getAppPath 崩 = 真实 SessionService 链漏进）。补绝对路径
// mock 双保险钉死。
vi.mock('d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/SessionService.ts', () => ({
  sessionService: {
    registerChildSession: hoisted.registerChildSession,
    registerKernelMirrorSession: hoisted.registerKernelMirrorSession
  },
  normalizeGovernanceAgentName: (agent: string) => {
    const key = (agent ?? '').toLowerCase().replace(/-/g, '')
    if (key === 'gn004') return 'GN-004'
    if (key === 'geass') return 'Geass'
    if (key === 'homura') return 'Homura'
    return null
  }
}))

type KernelEvent = Record<string, unknown>
type EurekaModule = typeof import('../EurekaAgentService')

// W-BF（窗口常量标定）：回填器异步 fire-and-forget（单飞 promise），tap/定时器路径
// 最坏完成时延 = 微任务链 + DB mock 解析（<50ms 实测底噪）；waitFor 窗口 2000ms =
// 底噪 ×40 安全系数（与 kernelMirror.test.ts waitFor 同款口径复用）。
async function waitFor(cond: () => boolean, windowMs = 2000, stepMs = 10): Promise<boolean> {
  const deadline = Date.now() + windowMs
  while (Date.now() < deadline) {
    if (cond()) return true
    await new Promise((r) => setTimeout(r, stepMs))
  }
  return cond()
}

async function loadModule(): Promise<EurekaModule> {
  vi.resetModules()
  const mod = await import('../EurekaAgentService')
  const { resetBeforeFirstPromptHandlers } = await import('../../../idepanel/sessionBaseline')
  resetBeforeFirstPromptHandlers()
  return mod
}

function dispatchEvent(mod: EurekaModule, event: KernelEvent): void {
  ;(mod.globalEventStream as unknown as { dispatch: (e: KernelEvent) => void }).dispatch(event)
}

// task.ts:159 title 签名（2026-09-27 核实测同形）
const TASK_TITLE = 'T9C3-probe (@eureka subagent)'
const GOV_TITLE = 'Child session - 2026-09-27T10:09:09.860Z'

// T9-G.3b（2026-09-28，变更档 20260928_模块0_main测试两缺陷修复.md）器械缺陷修复：
// 形参名 parentKernelId → parentKernelSessionId——函数体引用与返回字段名均以此为准
// （对齐产品 KernelMirrorSessionInfo.parentKernelSessionId / EurekaAgentService.ts:2921）。
function taskChild(kernelId: string, parentKernelSessionId: string): { kernelSessionId: string; parentKernelSessionId: string; agent: string; title: string } {
  return { kernelSessionId: kernelId, parentKernelSessionId, agent: 'eureka', title: TASK_TITLE }
}

describe('B2 委派呈现回填器（差集兜底）', () => {
  let mod: EurekaModule

  beforeEach(async () => {
    hoisted.registerChildSession.mockReset()
    hoisted.registerChildSession.mockImplementation(async () => `cherry_${Date.now()}_${Math.random().toString(36).slice(2, 6)}`)
    mod = await loadModule()
    // 器械隔离（I7）：spy 掉流桥真实现——阻断 coordinator→GES fetch 与 T-03
    // 治理反查链在 vitest 环境的副作用（真实链路行为由生产链 + 通道 B MDLT 承证；
    // 回填幂等 = 回填器自有正向缓存，不依赖 bridge 置位）
    vi.spyOn(mod.sessionRelay, 'startChildStreamBridge').mockImplementation(() => undefined)
  })

  afterEach(() => {
    mod.stopDelegationPresentationBackfill?.()
    vi.restoreAllMocks()
    delete process.env.EUREKA_SUBAGENT_DELEGATION
  })

  it('R-2 红主断言：task 子会话核有而呈现缺 → 等价链补呈现（register task 形态 + 流桥 + raw chunk）', async () => {
    // 父 relay 在场（父会话曾激活）
    mod.sessionRelay.register('ses_parent_1', 'cherry_parent_1', 'agent_x')
    const listKernelSessions = vi.fn(async () => [taskChild('ses_task_1', 'ses_parent_1')])

    mod.startDelegationPresentationBackfill({
      listKernelSessions,
      backfillDelayMs: 60_000,
      reconnectPollMs: 60_000
    })
    await mod.runDelegationBackfillOnce(listKernelSessions)

    expect(await waitFor(() => hoisted.registerChildSession.mock.calls.length > 0)).toBe(true)
    const call = hoisted.registerChildSession.mock.calls[0]
    expect(call[0]).toBe('cherry_parent_1')
    expect(call[1]).toBe('ses_task_1')
    // task 参数化（E5）：kind=task + 任务摘要（title 截断）——修前第 4 参不存在 = 红
    const opts = call[3] as { kind?: string; taskSummary?: string }
    expect(opts?.kind).toBe('task')
    expect(opts?.taskSummary).toContain('T9C3-probe')
  })

  it('G-1 治理 spawn 形态（Child session title）→ 跳过（防与治理链双发）', async () => {
    mod.sessionRelay.register('ses_parent_2', 'cherry_parent_2', 'agent_x')
    const listKernelSessions = vi.fn(async () => [
      { kernelSessionId: 'ses_gov_1', parentKernelSessionId: 'ses_parent_2', agent: 'Homura', title: GOV_TITLE }
    ])
    mod.startDelegationPresentationBackfill({ listKernelSessions, backfillDelayMs: 60_000, reconnectPollMs: 60_000 })
    // 定时器 60s 不触发 → 主动触发一次（runOnce 导出为可测面）
    await mod.runDelegationBackfillOnce(listKernelSessions)
    expect(hoisted.registerChildSession).not.toHaveBeenCalled()
  })

  it('G-2 幂等：两次回填同一 task 子会话 → register 恰一次（bridgedChildren 短路）', async () => {
    mod.sessionRelay.register('ses_parent_3', 'cherry_parent_3', 'agent_x')
    const listKernelSessions = vi.fn(async () => [taskChild('ses_task_2', 'ses_parent_3')])
    mod.startDelegationPresentationBackfill({ listKernelSessions, backfillDelayMs: 60_000, reconnectPollMs: 60_000 })
    await mod.runDelegationBackfillOnce(listKernelSessions)
    await mod.runDelegationBackfillOnce(listKernelSessions)
    expect(hoisted.registerChildSession).toHaveBeenCalledTimes(1)
  })

  it('G-3 父 relay 缺席（父未激活）→ 不登记不加块（轻量口径：委派区条目由 D1 保证）', async () => {
    const listKernelSessions = vi.fn(async () => [taskChild('ses_task_3', 'ses_parent_nobody')])
    mod.startDelegationPresentationBackfill({ listKernelSessions, backfillDelayMs: 60_000, reconnectPollMs: 60_000 })
    await mod.runDelegationBackfillOnce(listKernelSessions)
    expect(hoisted.registerChildSession).not.toHaveBeenCalled()
  })

  it('G-4 fail-closed：核列表不可达 → 零写入不上抛（返回 null）', async () => {
    const listKernelSessions = vi.fn(async () => {
      throw new Error('kernel unreachable')
    })
    const result = await mod.runDelegationBackfillOnce(listKernelSessions)
    expect(result).toBeNull()
    expect(hoisted.registerChildSession).not.toHaveBeenCalled()
  })

  it('G-5 madoka 开关关（EUREKA_SUBAGENT_DELEGATION=0）→ 不挂锚零回填', async () => {
    process.env.EUREKA_SUBAGENT_DELEGATION = '0'
    const listKernelSessions = vi.fn(async () => [taskChild('ses_task_4', 'ses_parent_4')])
    const onKernelReady = vi.fn(() => () => undefined)
    const handle = mod.startDelegationPresentationBackfill({
      listKernelSessions,
      onKernelReady,
      backfillDelayMs: 50,
      reconnectPollMs: 60_000
    })
    expect(handle).toBeNull() // 关 = 不挂锚（冷启动定时器也不挂）
    await new Promise((r) => setTimeout(r, 200))
    expect(listKernelSessions).not.toHaveBeenCalled()
    expect(onKernelReady).not.toHaveBeenCalled()
  })

  it('G-6 三锚·定时器：backfillDelayMs 到点自动跑一次差集', async () => {
    mod.sessionRelay.register('ses_parent_5', 'cherry_parent_5', 'agent_x')
    const listKernelSessions = vi.fn(async () => [taskChild('ses_task_5', 'ses_parent_5')])
    mod.startDelegationPresentationBackfill({ listKernelSessions, backfillDelayMs: 80, reconnectPollMs: 60_000 })
    expect(await waitFor(() => hoisted.registerChildSession.mock.calls.length > 0)).toBe(true)
  })

  it('G-7 三锚·核就绪：onKernelReady 触发一次差集', async () => {
    mod.sessionRelay.register('ses_parent_6', 'cherry_parent_6', 'agent_x')
    const listKernelSessions = vi.fn(async () => [taskChild('ses_task_6', 'ses_parent_6')])
    let fire: (() => void) | null = null
    const onKernelReady = (listener: () => void) => {
      fire = listener
      return () => undefined
    }
    mod.startDelegationPresentationBackfill({ listKernelSessions, onKernelReady, backfillDelayMs: 60_000, reconnectPollMs: 60_000 })
    expect(fire).toBeTruthy()
    ;(fire as unknown as () => void)()
    expect(await waitFor(() => hoisted.registerChildSession.mock.calls.length > 0)).toBe(true)
  })

  it('G-8 三锚·GES 重连边沿：probe false→true 边沿触发一次差集', async () => {
    mod.sessionRelay.register('ses_parent_7', 'cherry_parent_7', 'agent_x')
    const listKernelSessions = vi.fn(async () => [taskChild('ses_task_7', 'ses_parent_7')])
    let connected = false
    const reconnectProbe = () => connected
    mod.startDelegationPresentationBackfill({ listKernelSessions, backfillDelayMs: 60_000, reconnectPollMs: 20, reconnectProbe })
    await new Promise((r) => setTimeout(r, 100))
    expect(listKernelSessions).not.toHaveBeenCalled() // 无边沿不触发
    connected = true // false→true 边沿
    expect(await waitFor(() => listKernelSessions.mock.calls.length > 0)).toBe(true)
    expect(await waitFor(() => hoisted.registerChildSession.mock.calls.length > 0)).toBe(true)
  })
})

// E51-c 三批（2026-10-03，变更档 20261003_模块0_backfill回填残块锁修复E51c三批.md）：
// C22 红证——backfill 差集回填投递点（EurekaAgentService.ts:3564-3580）rawValue
// 硬编码无 restored 判定 → 渲染层建 WRITING 残块 → delegatedRunning 恒真 → r2 锁。
// 判据（主线程裁定）：backfill 语义 = 「非本 turn 的差集呈现回填」→ 一律 restored=true。
describe('E51-c 三批：backfill 投递帧 restored 打标（C22 形态）', () => {
  let mod: EurekaModule

  beforeEach(async () => {
    hoisted.registerChildSession.mockReset()
    hoisted.registerChildSession.mockResolvedValue('cherry_child_bf1')
    mod = await loadModule()
    vi.spyOn(mod.sessionRelay, 'startChildStreamBridge').mockImplementation(() => undefined)
  })

  afterEach(() => {
    mod.stopDelegationPresentationBackfill?.()
    vi.restoreAllMocks()
    delete process.env.EUREKA_SUBAGENT_DELEGATION
  })

  it('R-BF1 红→绿：历史 child 差集回填投递 ⇒ publish rawValue 带 restored:true', async () => {
    const { sessionStreamBus } = await import('../channels/SessionStreamBus')
    const publishSpy = vi.spyOn(sessionStreamBus, 'publish')
    mod.sessionRelay.register('ses_parent_bf1', 'cherry_parent_bf1', 'agent_x')
    // C22 形态：核全量列表内的历史子会话（timeCreated 远早于 now、title 签名命中、父 relay 在场）
    const listKernelSessions = vi.fn(async () => [
      { ...taskChild('ses_task_bf1', 'ses_parent_bf1'), timeCreated: Date.now() - 3_600_000 }
    ])

    await mod.runDelegationBackfillOnce(listKernelSessions)

    // 窗口化判据：登记 mock 微任务 + publish 同步链，底噪 <50ms，2000ms = 40x 余量（W-BF 同口径）
    expect(await waitFor(() => publishSpy.mock.calls.length > 0)).toBe(true)
    const startFrame = publishSpy.mock.calls
      .map((c) => c[1] as { type?: string; chunk?: { type?: string; rawValue?: Record<string, unknown> } })
      .find((e) => e?.type === 'chunk' && e.chunk?.rawValue?.type === 'subagent-start')
    expect(startFrame).toBeTruthy()
    const rv = startFrame!.chunk!.rawValue!
    // 红锚（修复前）：rawValue 无 restored 字段——渲染层只能建 WRITING 块
    // （run_C22：5 块恒 writing 75s → delegatedRunning 恒真 → r2 submit_locked）
    expect(rv.restored).toBe(true)
  })

  it('G-BF1 守护：打标不改 backfill 帧其余载荷（登记/归属键/任务字段同构）', async () => {
    const { sessionStreamBus } = await import('../channels/SessionStreamBus')
    const publishSpy = vi.spyOn(sessionStreamBus, 'publish')
    mod.sessionRelay.register('ses_parent_bf2', 'cherry_parent_bf2', 'agent_x')
    const listKernelSessions = vi.fn(async () => [
      { ...taskChild('ses_task_bf2', 'ses_parent_bf2'), timeCreated: Date.now() - 3_600_000 }
    ])

    await mod.runDelegationBackfillOnce(listKernelSessions)

    expect(await waitFor(() => publishSpy.mock.calls.length > 0)).toBe(true)
    const startFrame = publishSpy.mock.calls
      .map((c) => ({ sessionId: c[0], event: c[1] as { type?: string; chunk?: { rawValue?: Record<string, unknown> } } }))
      .find((f) => (f.event.chunk?.rawValue?.type as string) === 'subagent-start')
    expect(startFrame).toBeTruthy()
    expect(startFrame!.sessionId).toBe('cherry_parent_bf2')
    const rv = startFrame!.event.chunk!.rawValue!
    // 载荷契约钉定（消费方字段，与修前逐一同构——打标是纯增量）
    expect(rv.subagent).toEqual({ name: 'eureka', kind: 'task' })
    expect(rv.ref).toBe('task_ses_task_bf2')
    expect(rv.childSessionId).toBe('cherry_child_bf1')
    expect(rv.childKernelSessionId).toBe('ses_task_bf2')
    expect(rv.parentSessionId).toBe('cherry_parent_bf2')
    expect(rv.task).toBe(TASK_TITLE)
  })
})

describe('E4 合成事件消费分流（subagent-start kind=task）', () => {
  let mod: EurekaModule

  beforeEach(async () => {
    hoisted.registerChildSession.mockReset()
    hoisted.registerChildSession.mockImplementation(async () => 'cherry_child_1')
    mod = await loadModule()
    vi.spyOn(mod.sessionRelay, 'startChildStreamBridge').mockImplementation(() => undefined)
  })

  afterEach(() => {
    vi.restoreAllMocks()
    delete process.env.EUREKA_SUBAGENT_DELEGATION
  })

  it('R-3 红：kind=task 合成事件经 relay 路径 → task 参数化登记（不落 Homura 默认）', async () => {
    mod.sessionRelay.register('ses_parent_r', 'cherry_parent_r', 'agent_x')
    dispatchEvent(mod, {
      type: 'subagent-start',
      sessionID: 'ses_parent_r',
      subagent: { name: 'eureka', kind: 'task' },
      ref: 'task_ses_child_r',
      childSessionId: 'ses_child_r',
      parentSessionId: 'ses_parent_r',
      task: TASK_TITLE
    })

    expect(await waitFor(() => hoisted.registerChildSession.mock.calls.length > 0)).toBe(true)
    const call = hoisted.registerChildSession.mock.calls[0]
    expect(call[0]).toBe('cherry_parent_r')
    expect(call[1]).toBe('ses_child_r')
    // 修前：governanceType='eureka'（subagent.name）且无第 4 参 → 三族归一兜底 'Homura' = 红靶
    const opts = call[3] as { kind?: string; taskSummary?: string } | undefined
    expect(opts?.kind).toBe('task')
    expect(opts?.taskSummary).toContain('T9C3-probe')
  })

  it('G-9 治理事件（kind=governance）→ 登记路径行为不变（governanceType 三族名）', async () => {
    mod.sessionRelay.register('ses_parent_g', 'cherry_parent_g', 'agent_x')
    dispatchEvent(mod, {
      type: 'subagent-start',
      sessionID: 'ses_parent_g',
      subagent: { name: 'GN-004', kind: 'governance' },
      ref: 'gov_ref_1',
      childSessionId: 'ses_child_g',
      parentSessionId: 'ses_parent_g',
      task: '写治理锚点'
    })

    expect(await waitFor(() => hoisted.registerChildSession.mock.calls.length > 0)).toBe(true)
    const call = hoisted.registerChildSession.mock.calls[0]
    expect(call[2]).toBe('GN-004') // 第 3 参 governanceType 保持治理契约
    expect(call[3]).toBeUndefined() // 治理路径不带 task opts（行为恒等现状）
  })

  // f14 SB6 / E45：subagent 载荷缺失**不得**回落成 Homura/governance——
  // 修前 `subagentRecord` 兜底 { name:'Homura', kind:'governance' } 且 governanceType
  // 兜底 'Homura'（EurekaAgentService.ts:2689/2693）= 红靶；修后显式 'unknown'（语义真空）。
  it('E45 红：subagent 载荷缺失 → 治理类型显式 unknown（不冒充 Homura）', async () => {
    mod.sessionRelay.register('ses_parent_m', 'cherry_parent_m', 'agent_x')
    dispatchEvent(mod, {
      type: 'subagent-start',
      sessionID: 'ses_parent_m',
      // 刻意缺 subagent 字段（载荷缺失场景）
      ref: 'missing_payload_ref',
      childSessionId: 'ses_child_m',
      parentSessionId: 'ses_parent_m',
      task: '无载荷委派'
    })

    expect(await waitFor(() => hoisted.registerChildSession.mock.calls.length > 0)).toBe(true)
    const call = hoisted.registerChildSession.mock.calls[0]
    // 修前 = 'Homura'（冒充治理身份）；修后 = 'unknown'（语义真空，不享治理视觉/权限）
    expect(call[2]).not.toBe('Homura')
    expect(call[2]).not.toBe('governance')
    expect(call[2]).toBe('unknown')
    // 非 task kind（载荷缺失无从判 task）⇒ 不带 task opts
    expect(call[3]).toBeUndefined()
  })
})

// f43 启动阻塞 1（2026-12-02，变更档 20261202_模块0_f43终局启动阻塞修复与干净统计.md）：
// 委派呈现回填移出冷启动关键路径——DelegationBackfillDeps 新增可选 waitForInteractiveIdle。
// 三锚触发前统一 await 一次 memoized gate；缺省注入 = 原即时行为（既有用例不变）；
// gate reject/throw = fail-open（logger.warn 后继续回填，功能不丢）。
describe('f43 交互就绪 gate（回填移出冷启动关键路径）', () => {
  let mod: EurekaModule

  beforeEach(async () => {
    hoisted.registerChildSession.mockReset()
    hoisted.registerChildSession.mockImplementation(async () => `cherry_gate_${Date.now()}_${Math.random().toString(36).slice(2, 6)}`)
    mod = await loadModule()
    vi.spyOn(mod.sessionRelay, 'startChildStreamBridge').mockImplementation(() => undefined)
  })

  afterEach(() => {
    mod.stopDelegationPresentationBackfill?.()
    vi.restoreAllMocks()
    delete process.env.EUREKA_SUBAGENT_DELEGATION
  })

  it('R-GATE 红主断言：waitForInteractiveIdle 挂起期间不触发回填（旧实现忽略 gate、立即触发=红）', async () => {
    mod.sessionRelay.register('ses_parent_gate', 'cherry_parent_gate', 'agent_x')
    const listKernelSessions = vi.fn(async () => [taskChild('ses_task_gate', 'ses_parent_gate')])
    let release: () => void = () => undefined
    const pending = new Promise<void>((resolve) => {
      release = resolve
    })
    const waitForInteractiveIdle = vi.fn(() => pending)

    mod.startDelegationPresentationBackfill({
      listKernelSessions,
      backfillDelayMs: 20,
      reconnectPollMs: 60_000,
      waitForInteractiveIdle
    })

    // 窗口标定：冷启动定时器 20ms 到点 + 微任务链底噪（<50ms 实测）→ 200ms = 4x+ 余量。
    // gate 挂起 ⇒ 旧实现（忽略 gate）会在 20ms 后立即 listKernelSessions = 红靶。
    await new Promise((r) => setTimeout(r, 200))
    // 红主断言：旧实现忽略 waitForInteractiveIdle、20ms 定时器到点即回填 = list 被调用。
    expect(listKernelSessions).not.toHaveBeenCalled()
    expect(waitForInteractiveIdle).toHaveBeenCalledTimes(1) // memoized：三锚统一只等一份

    release()
    expect(await waitFor(() => listKernelSessions.mock.calls.length > 0)).toBe(true)
  })

  it('G-GATE-FUNC 守护：gate 解析后 registerChildSession 仍被调用（呈现功能不丢）', async () => {
    mod.sessionRelay.register('ses_parent_gf', 'cherry_parent_gf', 'agent_x')
    const listKernelSessions = vi.fn(async () => [taskChild('ses_task_gf', 'ses_parent_gf')])
    let release: () => void = () => undefined
    const pending = new Promise<void>((resolve) => {
      release = resolve
    })

    mod.startDelegationPresentationBackfill({
      listKernelSessions,
      backfillDelayMs: 20,
      reconnectPollMs: 60_000,
      waitForInteractiveIdle: () => pending
    })

    await new Promise((r) => setTimeout(r, 60))
    release()
    expect(await waitFor(() => listKernelSessions.mock.calls.length > 0)).toBe(true)
    expect(await waitFor(() => hoisted.registerChildSession.mock.calls.length > 0)).toBe(true)
  })

  it('G-GATE-FAILOPEN 守护：gate reject → 仍触发 listKernelSessions（fail-open，功能不丢）', async () => {
    mod.sessionRelay.register('ses_parent_fo', 'cherry_parent_fo', 'agent_x')
    const listKernelSessions = vi.fn(async () => [taskChild('ses_task_fo', 'ses_parent_fo')])
    const waitForInteractiveIdle = vi.fn(() => Promise.reject(new Error('interactive idle gate boom')))

    mod.startDelegationPresentationBackfill({
      listKernelSessions,
      backfillDelayMs: 20,
      reconnectPollMs: 60_000,
      waitForInteractiveIdle
    })

    expect(await waitFor(() => listKernelSessions.mock.calls.length > 0)).toBe(true)
    expect(await waitFor(() => hoisted.registerChildSession.mock.calls.length > 0)).toBe(true)
  })
})
