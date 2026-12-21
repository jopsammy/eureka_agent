// F21 R15 lane R15BC（2026-10-11）：主进程渲染链修复（C 案主侧）+ §5.5 扫描洪泛环破除（B 案）
// —— 红先证用例（预修跑红 → 后修跑绿）。
//
// 变更档：.trae/documents/20261011_模块8_R15BC_主进程渲染链与扫描环修复.md
// 依据：
//   C-1 = test_reports/f21/r15/m2/REPORT.md §三 使能环（reconcileTurnState 把中途
//         step-finish / time.completed 误判为回合完成；核事实：每 step 一条 assistant
//         消息，中途步同样带 completed，仅末条 reason='stop'）；
//   C-2 = 同报告 主因环（bus 无订阅者静默丢帧 → 重挂载零回补）；
//   B   = test_reports/f21/r15/m1/REPORT.md §3.3（§5.5 门控全量扫描失败无负缓存 →
//         全量重查自持环；warn 逐条洪泛 882MB/日 96.8%）。
//
// 红先证（改前形态）：①中途步证据误收口（看门狗 settle 提前）；②bus 丢帧不置脏；
//   ③失败重查各走真查（gov/busy 命中数=调用数）；④未登记 warn 逐调用。
//
// 环境说明（不改本文件判据）：本机 vitest 环境存在**前置退化**（R14A 登记同族：R13B dist
// 重建 + rolldown-vite mock 旁路；`EurekaAgentService.timing.test.ts` 改前 24/32 败、
// T-01 三例全败、messageFetches=0）——invoke 族 full-flow 不可用。本文件据此**不依赖
// invoke**：C-1 集成经 `subscribeTurn` 直驱（watchdog/reconcile 路径本身可用，见红跑证据）；
// B 案用门控扫描真实形态（核 id 目标、无 actor、无森林登记——即 10s/root 扫描的调用形）。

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

/** 每用例独立模块实例（env 在模块加载期求值——窗口/TTL 常量须随 load 注入）。 */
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

async function raceSettle<T>(p: Promise<T>): Promise<'settled' | 'pending'> {
  return Promise.race([
    p.then(() => 'settled' as const, () => 'rejected' as const),
    new Promise<'pending'>((r) => setTimeout(() => r('pending'), 500))
  ]) as Promise<'settled' | 'pending'>
}

/** 受控 SSE 响应（timing 族同款）：/api/event 返回永不自结束的流，测试手动 push 事件帧。 */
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

describe('D3 reconcileTurnState（canonical /state 证据源）：running ⇒ busy；confirmed terminal ⇒ completed；无证据 ⇒ stalled', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
  })
  afterEach(() => {
    vi.restoreAllMocks()
  })

  async function reconcileWithState(mod: Mod, sid: string, data: Record<string, unknown>): Promise<string> {
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      if (new RegExp(`/api/session/${sid}/state$`).test(url)) {
        return jsonResponse({ data: { session_id: sid, ...data } })
      }
      throw new Error(`unexpected fetch in test: ${url}`)
    })
    const service = new mod.default()
    const calls = service as unknown as {
      reconcileTurnState: (s: string, t: number) => Promise<string>
    }
    return calls.reconcileTurnState(sid, Date.now() - 5_000)
  }

  const confirmedTerminal = () => ({
    state: 'terminal',
    terminal: { status: 'confirmed', confirmed: true, confirmed_at: new Date().toISOString() },
    terminal_confirmed: true
  })

  it('核 running（回合未结束，含 tool 步）⇒ busy（中途步不得结算——承接 R15 C-1 使能环教训）', async () => {
    const mod = await loadModule()
    await expect(
      reconcileWithState(mod, 'ses-d3-running', {
        state: 'running',
        terminal: { status: 'none' },
        terminal_confirmed: false
      })
    ).resolves.toBe('busy')
  })

  it('state=terminal 且 confirmed ⇒ completed（真终态正常收口）', async () => {
    const mod = await loadModule()
    await expect(reconcileWithState(mod, 'ses-d3-terminal', confirmedTerminal())).resolves.toBe('completed')
  })

  it('state=idle 且已确认 terminal ⇒ completed（终态已在、无新 run）', async () => {
    const mod = await loadModule()
    await expect(
      reconcileWithState(mod, 'ses-d3-idle-term', {
        state: 'idle',
        terminal: { status: 'confirmed', confirmed: true, confirmed_at: new Date().toISOString() },
        terminal_confirmed: true
      })
    ).resolves.toBe('completed')
  })

  it('state=idle 且无确认 terminal ⇒ stalled（无回合活动证据，失败关闭）', async () => {
    const mod = await loadModule()
    await expect(
      reconcileWithState(mod, 'ses-d3-idle', { state: 'idle', terminal: { status: 'none' }, terminal_confirmed: false })
    ).resolves.toBe('stalled')
  })

  it('state=stopping ⇒ busy（收尾中，重臂不收口）', async () => {
    const mod = await loadModule()
    await expect(
      reconcileWithState(mod, 'ses-d3-stopping', {
        state: 'stopping',
        terminal: { status: 'pending' },
        terminal_confirmed: false
      })
    ).resolves.toBe('busy')
  })

  it('state=unavailable ⇒ unreachable（证据源不可用，失败关闭，绝不当已收敛）', async () => {
    const mod = await loadModule()
    await expect(
      reconcileWithState(mod, 'ses-d3-unavail', { state: 'unavailable', terminal: null, terminal_confirmed: false })
    ).resolves.toBe('unreachable')
  })

  it('/state 读取失败（桥接不可达）⇒ unreachable（不再回退重放 /message；失败关闭）', async () => {
    const mod = await loadModule()
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      throw new Error(`connect ECONNREFUSED 127.0.0.1:8770 (${String(input)})`)
    })
    const service = new mod.default()
    const calls = service as unknown as {
      reconcileTurnState: (s: string, t: number) => Promise<string>
    }
    await expect(calls.reconcileTurnState('ses-d3-down', Date.now() - 5_000)).resolves.toBe('unreachable')
  })
})

describe('D3 集成（subscribeTurn 直驱）：看门狗 canonical /state 对账——running 多窗重臂不收口', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
  })
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('核 /state=running（无终态事件）⇒ 看门狗多窗重臂不收口；真终态事件到达后正常收口', async () => {
    const mod = await loadModule({
      EUREKA_TURN_WATCHDOG_IDLE_MS: '120',
      EUREKA_TURN_RECONCILE_TIMEOUT_MS: '500'
    })
    const service = new mod.default()
    const sse = createControlledSse()
    let stateFetches = 0
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      if (url.endsWith('/api/event')) return sse.response
      if (/\/api\/session\/[^/]+\/state$/.test(url)) {
        stateFetches += 1
        return jsonResponse({
          data: {
            session_id: 'ses-r15w',
            state: 'running',
            terminal: { status: 'none' },
            terminal_confirmed: false
          }
        })
      }
      throw new Error(`unexpected fetch in test: ${url}`)
    })

    const calls = service as unknown as {
      subscribeTurn: (
        sid: string,
        ac: AbortController,
        emit: (chunk: unknown) => void,
        session: unknown
      ) => { promise: Promise<void>; unsubscribe: () => void }
    }
    const turn = calls.subscribeTurn('ses-r15w', new AbortController(), () => {}, makeSession('cherry-r15w'))
    try {
      // 红归因锚（D3 改前：重放 /message）：canonical /state 未接 ⇒ stateFetches=0；接入后多窗对账仍 busy 不收口
      expect(await raceSettle(turn.promise)).toBe('pending')
      expect(stateFetches).toBeGreaterThanOrEqual(2)

      // 真终态事件到达（既有事件路径）→ 正常收口
      sse.push({ type: 'session.next.step.ended', sessionID: 'ses-r15w', data: { finish: 'stop' } })
      let settled = false
      for (let i = 0; i < 40 && !settled; i++) {
        settled = (await raceSettle(turn.promise)) === 'settled'
      }
      expect(settled, '真终态到达后应正常收口').toBe(true)
    } finally {
      turn.unsubscribe()
    }
  }, 15_000)
})

describe('R15 C-2：bus 无订阅者丢帧 ⇒ 强制置 dirty（跨层信号镜像）', () => {
  beforeEach(() => {
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
  })
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('RED→GREEN：丢帧不静默——可查记录非空、dirty 置位（渲染层重挂载可感知）', async () => {
    const mod = await loadModule({ EUREKA_TURN_WATCHDOG_IDLE_MS: '60000' })
    const service = new mod.default()
    const { sessionStreamBus } = await import('../channels/SessionStreamBus')
    const sid = 'cherry-r15-drop'
    expect(service.isSessionDirty(sid)).toBe(false)

    sessionStreamBus.publish(sid, {
      sessionId: sid,
      agentId: 'eureka',
      type: 'chunk',
      chunk: { type: 'text-delta', text: 'x' } as never
    })

    // 红归因锚（改前）：takeDropRecord 不存在 / isDirty=false（帧静默丢失）
    expect(sessionStreamBus.takeDropRecord(sid)).toMatchObject({ sessionId: sid, dropped: 1 })
    expect(service.isSessionDirty(sid)).toBe(true)

    service.clearSessionDirty(sid)
    expect(service.isSessionDirty(sid)).toBe(false)
    expect(sessionStreamBus.peekDropRecord(sid)).toBeNull()
  })
})

describe('R15 B 案：§5.5 门控扫描失败负缓存 / 单飞 / 候选收窄 / warn 聚合', () => {
  let mod: Mod

  beforeEach(async () => {
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
    hoisted.getKernelSessionMapping.mockReset()
    mod = await loadModule()
  })
  afterEach(() => {
    vi.restoreAllMocks()
  })

  // 门控扫描真实调用形态：核 id 目标 + 无 actor（10s/root 全表扫描，target 多未登记
  // → guard 审计跳过 → 治理 fetch →（真无记录）E2 核 busy 腿）。核 id 直通形态使
  // resolveGovernanceChildId 短路、credible 门直通——不依赖 sessionService 映射 mock
  //（该 mock 在本机环境旁路，见文头环境说明）。
  function installGateRouter(opts: {
    governance: (call: number) => Promise<Response> | Response
    busy?: (call: number) => Promise<Response> | Response
  }): { gov: () => number; busy: () => number } {
    let gov = 0
    let busy = 0
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      if (/\/api\/governance\/child\/[^/]+\/status$/.test(url)) {
        gov += 1
        return opts.governance(gov)
      }
      if (/\/api\/session\/status$/.test(url)) {
        busy += 1
        return opts.busy ? opts.busy(busy) : jsonResponse({ data: [] })
      }
      throw new Error(`unexpected fetch in test: ${url}`)
    })
    return { gov: () => gov, busy: () => busy }
  }

  const noRecord = () => jsonResponse({ data: { ok: false, message: '未找到子会话对应的上交记录' } })

  it('RED→GREEN：无证据失败负缓存——TTL 内同子重查零网络（破「失败→全量重查」环）', async () => {
    const hits = installGateRouter({
      governance: (call) => {
        if (call === 1) throw new Error('connect ECONNREFUSED 127.0.0.1:8770')
        return noRecord()
      }
    })
    const r1 = await mod.getGovernanceChildStatus('ses_r15gate_a')
    expect(r1).toMatchObject({ ok: false, error: { code: 'KERNEL_UNREACHABLE' } })

    // 红归因锚（改前）：第二次真查 → ok:true succeeded（gov=2）；修复后：负缓存命中（gov=1）
    const r2 = await mod.getGovernanceChildStatus('ses_r15gate_a')
    expect(r2).toMatchObject({ ok: false, error: { code: 'KERNEL_UNREACHABLE' } })
    expect(hits.gov()).toBe(1)
    expect(hits.busy()).toBe(0)
  })

  it('TTL 到期：负缓存失效后重查恢复（env 覆盖小 TTL；不永久遮蔽恢复）', async () => {
    const modTtl = await loadModule({ EUREKA_GATE_CHILD_NEGATIVE_TTL_MS: '60' })
    const hits = installGateRouter({
      governance: (call) => {
        if (call === 1) throw new Error('connect ECONNREFUSED 127.0.0.1:8770')
        return noRecord()
      }
    })
    const r1 = await modTtl.getGovernanceChildStatus('ses_r15gate_b')
    expect(r1).toMatchObject({ ok: false, error: { code: 'KERNEL_UNREACHABLE' } })
    await new Promise((r) => setTimeout(r, 120))
    const r2 = await modTtl.getGovernanceChildStatus('ses_r15gate_b')
    // 〔旧期望引文（旧口径：超窗/缺席 ⇒ succeeded；R1-3 反转为 unknown（fail-closed））〕
    //   旧断言原文：`expect(r2).toMatchObject({ ok: true, status: 'succeeded' })`
    // 本用例被证对象 = 负缓存 TTL（gov/busy 计数），状态值随 R1-3 反转；计数断言不变。
    expect(r2).toMatchObject({ ok: true, status: 'unknown' })
    expect(hits.gov()).toBe(2)
    expect(hits.busy()).toBe(1)
  })

  it('越权拒绝不经负缓存短路（actor 求值优先；缓存仅限无证据类失败）', async () => {
    // 需森林登记的越权路径：main → cherry-target → d4（后代反向观察被拒）
    mod.sessionRelay.register('kern_main', 'main', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_r15_tree', 'cherry-r15-tree', 'eureka', 'main')
    mod.sessionRelay.registerChildRelay('ses_r15_d4', 'd4-r15', 'eureka', 'cherry-r15-tree')
    installGateRouter({
      governance: () => {
        throw new Error('connect ECONNREFUSED 127.0.0.1:8770')
      }
    })
    const r1 = await mod.getGovernanceChildStatus('cherry-r15-tree', 'main')
    expect(r1).toMatchObject({ ok: false, error: { code: 'KERNEL_UNREACHABLE' } })
    // 后代反向观察 ⇒ 仍逐调用越权拒绝（不得吃到 main 的负缓存结果）
    const r2 = await mod.getGovernanceChildStatus('cherry-r15-tree', 'd4-r15')
    expect(r2).toMatchObject({ ok: false, error: { code: 'STATUS_UNKNOWN' } })
    expect(String(r2.error?.message ?? '')).toContain('§5.5 越权拒绝')
  })

  it('RED→GREEN：同子并发查询单飞——两条并发调用共享一次网络链', async () => {
    const hits = installGateRouter({
      governance: () => new Promise((resolve) => setTimeout(() => resolve(noRecord()), 40))
    })
    const [a, b] = await Promise.all([
      mod.getGovernanceChildStatus('ses_r15gate_c'),
      mod.getGovernanceChildStatus('ses_r15gate_c')
    ])
    expect(a).toMatchObject({ ok: true, status: 'unknown' })
    expect(b).toMatchObject({ ok: true, status: 'unknown' })
    // 〔旧期望引文（旧口径：超窗/缺席 ⇒ succeeded；R1-3 反转为 unknown（fail-closed））〕
    //   旧断言原文：`expect(a/b).toMatchObject({ ok: true, status: 'succeeded' })`
    // 本用例被证对象 = 单飞共享（gov/busy 计数），状态值随 R1-3 反转；计数断言不变。
    // 红归因锚（改前）：gov=2 / busy=2；修复后：单飞共享（gov=1 / busy=1）
    expect(hits.gov()).toBe(1)
    expect(hits.busy()).toBe(1)
  })

  it('GREEN 护栏：成功结果不入负缓存——顺序两次调用各走真查（新鲜度语义不变）', async () => {
    const hits = installGateRouter({
      governance: () => jsonResponse({ data: { status: 'execution_running' } })
    })
    const r1 = await mod.getGovernanceChildStatus('ses_r15gate_d')
    const r2 = await mod.getGovernanceChildStatus('ses_r15gate_d')
    expect(r1).toMatchObject({ ok: true, status: 'execution_running' })
    expect(r2).toMatchObject({ ok: true, status: 'execution_running' })
    expect(hits.gov()).toBe(2)
    expect(hits.busy()).toBe(0)
  })

  it('RED→GREEN：E2 腿核 busy 真相同窗单飞——多子并发时 busy 端点至多 1 在途（候选收窄）', async () => {
    const hits = installGateRouter({
      governance: () => new Promise((resolve) => setTimeout(() => resolve(noRecord()), 30)),
      busy: () => new Promise((resolve) => setTimeout(() => resolve(jsonResponse({ data: [] })), 40))
    })
    const [a, b] = await Promise.all([
      mod.getGovernanceChildStatus('ses_r15gate_e'),
      mod.getGovernanceChildStatus('ses_r15gate_f')
    ])
    expect(a).toMatchObject({ ok: true, status: 'unknown' })
    expect(b).toMatchObject({ ok: true, status: 'unknown' })
    // 〔旧期望引文（旧口径：超窗/缺席 ⇒ succeeded；R1-3 反转为 unknown（fail-closed））〕
    //   旧断言原文：`expect(a/b).toMatchObject({ ok: true, status: 'succeeded' })`
    // 红归因锚（改前）：busy=2（逐子各发一次）；修复后：同窗单飞（busy=1）
    expect(hits.busy()).toBe(1)
  })

  it('RED→GREEN：未登记 target 审计跳过按窗聚合——同窗 3 次调用至多 1 行 warn（防洪泛、不静默）', async () => {
    const { loggerService } = await import('@logger')
    const warnSpy = vi.spyOn(loggerService as unknown as { warn: (...a: unknown[]) => void }, 'warn')
    installGateRouter({
      governance: () => jsonResponse({ data: { status: 'execution_running' } })
    })
    await mod.getGovernanceChildStatus('ghost-a')
    await mod.getGovernanceChildStatus('ghost-b')
    await mod.getGovernanceChildStatus('ghost-c')
    const gateWarns = warnSpy.mock.calls.filter((c) => String(c[0]).includes('§5.5 执行侧闸门跳过'))
    // 红归因锚（改前）：3（逐调用一行）；修复后：窗口聚合 ≤1
    expect(gateWarns.length).toBe(1)
  })
})
