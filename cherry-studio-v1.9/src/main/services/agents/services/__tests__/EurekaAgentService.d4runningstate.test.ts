// F20 Wave 2 Track M（2026-10-12）：D4 运行态——GetHistory 在飞回合 status + busy 查询
//
// 变更文档：.trae/documents/20261012_模块0_F20RT主进程运行态修复批.md
// 任务书：F20 修复批 Wave 2 Track M（主进程轨）——D1 映射修复 + D2 busy 查询 IPC（方案 c）。
//
// 缺陷（file:line 证据）：kernelMessagesToPersisted 回合合并结构把 assistant 回合
// 硬编码 status:'success'（EurekaAgentService.ts:2487）⇒ 核 busy 的会话视图切换后
// 切回，在飞回合被投影为终态（fail-open 假成功家族）⇒ 渲染层双信号灭。
//
// 手法库：#7 变因对照（改前红/修后绿两跑制，证据落 test_reports/f20_live/rt/m/）
//   + #5 fetch 路由器替身（URL 逐字对齐实现：message = `/api/session/{sid}/message`
//   〔fetchKernelSessionMessages :2029〕、busy = `/api/session/status`
//   〔getKernelBusySessionIds :3511〕——probe fallback 经 coalesced 同源）。
//   message 响应体喂**倒序**（最新在前）——端点契约（fetchKernelSessionMessages
//   :2044/:2139 .reverse() 转正序）。
// 基线：改前行为快照（尾回合 'success' + busy 零 fetch）+ 期望终态（busy ⇒ processing）。
// 窗口常量：无时间窗——fetch 为即时 resolve/reject 桩，映射链为同步构造
//   （依据 = 与既有 getHistoryEnvelope.test.ts 同判：同步构造链 + 即时 mock）。
// mock 面（r18j2.test.ts 三重 mock + e1e2.test.ts 路由器范式）：SessionService /
//   OpenCodeKernelManager / apiServer/utils 钉替身；全局 fetch 钉路由器
//   （未匹配 URL 一律抛错防静默假绿）；vi.resetModules 每用例隔离模块单例
//   （kernelBusyMirror 初始 not-ready ⇒ probe 必走 HTTP fallback ⇒ 路由器可控）。

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  getKernelSessionMapping: vi.fn(),
  hasLocalSessionMessages: vi.fn()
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
    getKernelSessionMapping: hoisted.getKernelSessionMapping,
    hasLocalSessionMessages: hoisted.hasLocalSessionMessages
  }
}))

type Mod = typeof import('../EurekaAgentService')

/** 每用例独立模块实例（resetModules）：kernelBusyMirror / coalesce 缓存单例隔离（e1e2 loadModule 同款）。 */
async function loadModule(): Promise<Mod> {
  vi.resetModules()
  return import('../EurekaAgentService')
}

const jsonResponse = (body: unknown, status = 200): Response =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })

interface RouterState {
  messageFetches: number
  busyFetches: number
}

/**
 * fetch 路由器（器械替身）：会话消息投影 `/api/session/{sid}/message` 与核 busy 表
 * `/api/session/status` 两观测面计数 + 可注入应答。URL 匹配逐字对齐实现拼法。
 * 未匹配 URL 一律抛错（防静默假绿）。
 */
function installFetchRouter(routes: {
  messages?: () => Response | Promise<Response>
  busy?: () => Response | Promise<Response>
}): RouterState {
  const state: RouterState = { messageFetches: 0, busyFetches: 0 }
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
    const url = String(input)
    if (/\/api\/session\/[^/]+\/message$/.test(url)) {
      state.messageFetches += 1
      return routes.messages ? routes.messages() : jsonResponse({ data: [] })
    }
    if (/\/api\/session\/status$/.test(url)) {
      state.busyFetches += 1
      return routes.busy ? routes.busy() : jsonResponse({ data: [] })
    }
    throw new Error(`unexpected fetch in test: ${url}`)
  })
  return state
}

// ---- 记录工厂（KernelMessageRecord 投影后形态：fetchKernelSessionMessages 出口契约）----
type TestRecord = Mod['kernelMessagesToPersisted'] extends (r: infer R) => unknown ? R : never

const mkUser = (id: string, at = 1000): TestRecord =>
  ({
    id,
    type: 'user',
    text: `q_${id}`,
    createdAt: at,
    contentParts: [],
    orderedParts: [{ kind: 'text', text: `q_${id}` }]
  }) as unknown as TestRecord

const mkAssistant = (id: string, at = 2000): TestRecord =>
  ({
    id,
    type: 'assistant',
    text: `a_${id}`,
    createdAt: at,
    contentParts: [],
    orderedParts: [{ kind: 'text', text: `a_${id}` }]
  }) as unknown as TestRecord

/** 时间正序记录：两完整回合 + 在飞尾回合（u2 后 1 条部分 assistant）。 */
const inFlightRecords = (): TestRecord[] => [
  mkUser('u1', 1000),
  mkAssistant('a1a', 1100),
  mkAssistant('a1b', 1200),
  mkUser('u2', 2000),
  mkAssistant('a2a', 2100) // 尾回合在飞（部分 part）
]

/** 核消息投影端点响应体：倒序（最新在前）——fetchKernelSessionMessages :2044/:2139 契约（.reverse() 转正序）。 */
const kernelMessageResponseBody = (): { data: TestRecord[] } => ({ data: [...inFlightRecords()].reverse() })

/** 按角色取投影结果中的消息（消费方形态：AgentPersistedMessage = { message, blocks }）。 */
function messagesByRole(result: ReturnType<Mod['kernelMessagesToPersisted']>, role: string): Array<Record<string, any>> {
  return result.map((p) => p.message as Record<string, any>).filter((m) => m.role === role)
}

// =====================================================================
// D1 单元层：kernelMessagesToPersisted 尾回合 in-flight 置换（纯函数直调）
// =====================================================================
describe('D1 kernelMessagesToPersisted：lastTurnInFlight 尾回合置换', () => {
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('M1 红→绿：busy（lastTurnInFlight=true）⇒ 尾回合 assistant status=processing，历史回合恒 success，块级 status 零触碰', async () => {
    const mod = await loadModule()
    const result = mod.kernelMessagesToPersisted(inFlightRecords(), 'eureka', 'ses_d4_m1', {
      lastTurnInFlight: true
    })
    // 投影结构：[user u1, assistant round(a1a+a1b), user u2, assistant round(a2a)]
    const assistants = messagesByRole(result, 'assistant')
    expect(assistants.length).toBe(2)
    // 红锚（修复前）：尾回合硬编码 'success'（:2487）
    expect(assistants[1]!.status).toBe('processing')
    // 非尾回合恒 success
    expect(assistants[0]!.status).toBe('success')
    // 块级 status 零触碰（main_text 块恒 success——与块级渲染契约一致）
    for (const p of result) {
      for (const b of p.blocks as Array<Record<string, any>>) {
        expect(b.status).toBe('success')
      }
    }
  })

  it.fails('M2 反事实：busy 场景断言非尾回合历史回合为 processing ⇒ 期望 AssertionError（历史回合恒 success）', async () => {
    const mod = await loadModule()
    const result = mod.kernelMessagesToPersisted(inFlightRecords(), 'eureka', 'ses_d4_m2', {
      lastTurnInFlight: true
    })
    // 反事实断言：历史回合不是运行态——此断言必须失败（it.fails），证明 M1 判据
    // 有区分力（processing 只命中尾回合，非「所有 assistant 都 processing」恒真）。
    const assistants = messagesByRole(result, 'assistant')
    expect(assistants[0]!.status).toBe('processing')
  })

  it('M3 反事实锚（改前即绿）：idle（lastTurnInFlight=false）⇒ 尾回合 success——与 M1 构成区分对', async () => {
    const mod = await loadModule()
    const result = mod.kernelMessagesToPersisted(inFlightRecords(), 'eureka', 'ses_d4_m3', {
      lastTurnInFlight: false
    })
    const assistants = messagesByRole(result, 'assistant')
    expect(assistants[1]!.status).toBe('success')
    expect(assistants[0]!.status).toBe('success')
  })

  it('M4 无操作边界：busy 但无尾 assistant（records 尾为 user）⇒ 历史回合保持 success（无尾回合可置换）', async () => {
    const mod = await loadModule()
    const records = [mkUser('u1', 1000), mkAssistant('a1a', 1100), mkUser('u2', 2000)]
    const result = mod.kernelMessagesToPersisted(records, 'eureka', 'ses_d4_m4', { lastTurnInFlight: true })
    const assistants = messagesByRole(result, 'assistant')
    expect(assistants.length).toBe(1)
    expect(assistants[0]!.status).toBe('success')
  })

  it('M5 向后兼容：不传 options（旧调用形态）⇒ 全部回合 success（零增量）', async () => {
    const mod = await loadModule()
    const result = mod.kernelMessagesToPersisted(inFlightRecords(), 'eureka', 'ses_d4_m5')
    for (const m of messagesByRole(result, 'assistant')) {
      expect(m.status).toBe('success')
    }
  })
})

// =====================================================================
// D1 envelope 层：probe 接线（probe 走 HTTP fallback ⇒ 路由器可控）
// =====================================================================
describe('D1 getAgentSessionHistoryEnvelope：busy probe 接线', () => {
  beforeEach(() => {
    hoisted.getKernelSessionMapping.mockReset()
    hoisted.hasLocalSessionMessages.mockReset()
    hoisted.getKernelSessionMapping.mockResolvedValue({ agentId: 'eureka', agentSessionId: 'ses_kernel_d4' })
  })
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('E1 红→绿：busy 表含该核会话 ⇒ status ok + 尾回合 processing + running=true + busy fetch ≥1（改前零 busy fetch）', async () => {
    const mod = await loadModule()
    const router = installFetchRouter({
      messages: () => jsonResponse(kernelMessageResponseBody()),
      busy: () => jsonResponse({ data: ['ses_kernel_d4'] })
    })

    const envelope = await mod.getAgentSessionHistoryEnvelope('ses_d4_e1')

    expect(envelope.status).toBe('ok')
    // 红锚（修复前）：无 busy fetch（不 probe）+ 尾回合 'success' + running 字段缺席
    expect(router.busyFetches).toBeGreaterThanOrEqual(1)
    expect(envelope.running).toBe(true)
    const assistants = messagesByRole(envelope.messages, 'assistant')
    expect(assistants[assistants.length - 1]!.status).toBe('processing')
    expect(assistants[0]!.status).toBe('success')
  })

  it('E2 idle：busy 表空 ⇒ 尾回合 success + running=false', async () => {
    const mod = await loadModule()
    installFetchRouter({
      messages: () => jsonResponse(kernelMessageResponseBody()),
      busy: () => jsonResponse({ data: [] })
    })

    const envelope = await mod.getAgentSessionHistoryEnvelope('ses_d4_e2')

    expect(envelope.status).toBe('ok')
    expect(envelope.running).toBe(false)
    const assistants = messagesByRole(envelope.messages, 'assistant')
    expect(assistants[assistants.length - 1]!.status).toBe('success')
  })

  it('E3 fail-open：busy 端点不可达（probe=unknown）⇒ 尾回合维持 success + running=false（不假 busy）', async () => {
    const mod = await loadModule()
    installFetchRouter({
      messages: () => jsonResponse(kernelMessageResponseBody()),
      busy: () => Promise.reject(new Error('connect ECONNREFUSED'))
    })

    const envelope = await mod.getAgentSessionHistoryEnvelope('ses_d4_e3')

    expect(envelope.status).toBe('ok')
    expect(envelope.running).toBe(false)
    const assistants = messagesByRole(envelope.messages, 'assistant')
    expect(assistants[assistants.length - 1]!.status).toBe('success')
  })

  it('E4 probe 零调用钉死：records 空（confirmed-empty）⇒ busy fetch 计数恒 0', async () => {
    const mod = await loadModule()
    const router = installFetchRouter({
      messages: () => jsonResponse({ data: [] }),
      busy: () => jsonResponse({ data: ['ses_kernel_d4'] })
    })

    const envelope = await mod.getAgentSessionHistoryEnvelope('ses_d4_e4')

    expect(envelope).toEqual({ status: 'confirmed-empty', messages: [] })
    expect(router.busyFetches).toBe(0)
  })
})

// =====================================================================
// D2-main：getSessionRunningState 四态 + envelope running 注入
// =====================================================================
describe('D2 getSessionRunningState：按 cherry 会话 id 查核运行态', () => {
  beforeEach(() => {
    hoisted.getKernelSessionMapping.mockReset()
    hoisted.hasLocalSessionMessages.mockReset()
  })
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('S1 红→绿：busy ⇒ { running:true, kernelSessionId, source }（修复前导出缺席）', async () => {
    const mod = await loadModule()
    // 红锚（修复前）：getSessionRunningState 导出缺席（O-4 断言目标缺席范式）
    expect(typeof mod.getSessionRunningState, 'getSessionRunningState 导出缺席').toBe('function')

    hoisted.getKernelSessionMapping.mockResolvedValue({ agentId: 'eureka', agentSessionId: 'ses_kernel_d4' })
    installFetchRouter({ busy: () => jsonResponse({ data: ['ses_kernel_d4'] }) })

    const state = await mod.getSessionRunningState('ses_d4_s1')
    expect(state.running).toBe(true)
    expect(state.kernelSessionId).toBe('ses_kernel_d4')
    expect(['mirror', 'http']).toContain(state.source)
  })

  it('S2 idle：busy 表不含 ⇒ { running:false, kernelSessionId }', async () => {
    const mod = await loadModule()
    hoisted.getKernelSessionMapping.mockResolvedValue({ agentId: 'eureka', agentSessionId: 'ses_kernel_d4' })
    installFetchRouter({ busy: () => jsonResponse({ data: [] }) })

    const state = await mod.getSessionRunningState('ses_d4_s2')
    expect(state.running).toBe(false)
    expect(state.kernelSessionId).toBe('ses_kernel_d4')
  })

  it('S3 no-mapping：无映射 ⇒ { running:false, source:no-mapping }，零 fetch', async () => {
    const mod = await loadModule()
    hoisted.getKernelSessionMapping.mockResolvedValue(undefined)
    const router = installFetchRouter({})

    const state = await mod.getSessionRunningState('ses_d4_s3')
    expect(state).toEqual({ running: false, source: 'no-mapping' })
    expect(router.busyFetches).toBe(0)
  })

  it('S4 unknown：busy 端点不可达 ⇒ { running:false, source:unknown }（不假 busy）', async () => {
    const mod = await loadModule()
    hoisted.getKernelSessionMapping.mockResolvedValue({ agentId: 'eureka', agentSessionId: 'ses_kernel_d4' })
    installFetchRouter({ busy: () => Promise.reject(new Error('connect ECONNREFUSED')) })

    const state = await mod.getSessionRunningState('ses_d4_s4')
    expect(state).toEqual({ running: false, kernelSessionId: 'ses_kernel_d4', source: 'unknown' })
  })
})

// =====================================================================
// W3b（2026-10-12，在飞映射补腿）：首回合在飞窗——持久映射缺席时 busy 回放结构性失效。
// 变更档：.trae/documents/20261012_模块0_F20RT在飞映射补腿批.md
// 缺陷链（w3_live 红归因）：persistAgentSessionId 回合末回写（SessionMessageService.ts:306/
// :361/:417）⇒ 在飞窗 getKernelSessionMapping 恒空 ⇒ getSessionRunningState 恒 no-mapping
// ⇒ busy 回放永不供能。在飞源 = sessionRelay（模块级单例 :3118）sessions∩activeTurns：
// register 于核会话诞生（runInvocation :990，先于持久映射跨进程回写），activeTurns 与
// turn 生命周期同界（:1398/:1452）。
// 手法库：#7 变因对照（改前红/修后绿两跑）+ #5 fetch 路由器（同上，未匹配 URL 抛错）。
// =====================================================================
describe('W3b getSessionRunningState：三级解析（持久映射 → 在飞源 → no-mapping）', () => {
  beforeEach(() => {
    hoisted.getKernelSessionMapping.mockReset()
    hoisted.hasLocalSessionMessages.mockReset()
  })
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('W1 红→绿：持久映射缺席 + 在飞源含该会话（relay 注册 ∧ activeTurn）⇒ { running:true, kernelSessionId, source:"active-turn" }，零 busy fetch（改前 no-mapping ⇒ 红）', async () => {
    const mod = await loadModule()
    // 首回合在飞窗形态（w3_live 实证 map_at_close=None）
    hoisted.getKernelSessionMapping.mockResolvedValue(undefined)
    mod.sessionRelay.register('ses_kernel_w3b1', 'ses_cherry_w3b1', 'eureka')
    mod.sessionRelay.markTurnActive('ses_kernel_w3b1')
    const router = installFetchRouter({})

    const state = await mod.getSessionRunningState('ses_cherry_w3b1')
    // 在飞即运行——无须再 probe busy（activeTurns 与 turn 生命周期同界，严格新于观测面）
    expect(state).toEqual({ running: true, kernelSessionId: 'ses_kernel_w3b1', source: 'active-turn' })
    expect(router.busyFetches, '在飞源命中 ⇒ 零 probe fetch').toBe(0)
  })

  it('W2 反事实·判据非恒真：relay 注册但无 activeTurn（回合已收）⇒ 现状 no-mapping（注册 ≠ 在飞）', async () => {
    const mod = await loadModule()
    hoisted.getKernelSessionMapping.mockResolvedValue(undefined)
    mod.sessionRelay.register('ses_kernel_w3b2', 'ses_cherry_w3b2', 'eureka')
    const router = installFetchRouter({})

    const state = await mod.getSessionRunningState('ses_cherry_w3b2')
    expect(state).toEqual({ running: false, source: 'no-mapping' })
    expect(router.busyFetches).toBe(0)
  })

  it('W3 红→绿：映射行在场但指针空（首回合窗 UI 行形态）+ activeTurn ⇒ active-turn 供能（改前 no-mapping ⇒ 红）', async () => {
    const mod = await loadModule()
    hoisted.getKernelSessionMapping.mockResolvedValue({ agentId: 'eureka', agentSessionId: '' })
    mod.sessionRelay.register('ses_kernel_w3b3', 'ses_cherry_w3b3', 'eureka')
    mod.sessionRelay.markTurnActive('ses_kernel_w3b3')
    const router = installFetchRouter({})

    const state = await mod.getSessionRunningState('ses_cherry_w3b3')
    expect(state).toEqual({ running: true, kernelSessionId: 'ses_kernel_w3b3', source: 'active-turn' })
    expect(router.busyFetches).toBe(0)
  })
})

describe('W3b getAgentSessionHistoryEnvelope：在飞源 fallback（行为对齐持久映射命中）', () => {
  beforeEach(() => {
    hoisted.getKernelSessionMapping.mockReset()
    hoisted.hasLocalSessionMessages.mockReset()
  })
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('E-W1 红→绿：无映射行 + 在飞源 ⇒ status ok + running=true + 尾回合 processing（改前 unavailable/mapping-missing ⇒ 红）', async () => {
    const mod = await loadModule()
    hoisted.getKernelSessionMapping.mockResolvedValue(undefined)
    mod.sessionRelay.register('ses_kernel_w3be1', 'ses_d4_w3be1', 'eureka')
    mod.sessionRelay.markTurnActive('ses_kernel_w3be1')
    installFetchRouter({
      messages: () => jsonResponse(kernelMessageResponseBody()),
      busy: () => jsonResponse({ data: ['ses_kernel_w3be1'] })
    })

    const envelope = await mod.getAgentSessionHistoryEnvelope('ses_d4_w3be1')

    expect(envelope.status).toBe('ok')
    expect(envelope.running).toBe(true)
    const assistants = messagesByRole(envelope.messages, 'assistant')
    expect(assistants[assistants.length - 1]!.status).toBe('processing')
    expect(assistants[0]!.status).toBe('success')
  })

  it('E-W2 红→绿：映射行在场指针空 + 在飞源 ⇒ ok（改前 F-5 withheld unavailable ⇒ 红）——在飞证据强于 withheld 保守化', async () => {
    const mod = await loadModule()
    hoisted.getKernelSessionMapping.mockResolvedValue({ agentId: 'eureka', agentSessionId: '' })
    hoisted.hasLocalSessionMessages.mockResolvedValue(false) // 钉改前路径：E23 分流 → F-5 withheld
    mod.sessionRelay.register('ses_kernel_w3be2', 'ses_d4_w3be2', 'eureka')
    mod.sessionRelay.markTurnActive('ses_kernel_w3be2')
    installFetchRouter({
      messages: () => jsonResponse(kernelMessageResponseBody()),
      busy: () => jsonResponse({ data: ['ses_kernel_w3be2'] })
    })

    const envelope = await mod.getAgentSessionHistoryEnvelope('ses_d4_w3be2')

    expect(envelope.status).toBe('ok')
    expect(envelope.running).toBe(true)
  })

  it('E-W3 反事实·现状不动：无映射且无在飞源 ⇒ 两形态维持（无行 unavailable/mapping-missing；行在指针空且新会话 confirmed-empty）', async () => {
    const mod = await loadModule()
    // 形态①：无行
    hoisted.getKernelSessionMapping.mockResolvedValue(undefined)
    const r1 = await mod.getAgentSessionHistoryEnvelope('ses_d4_w3be3a')
    expect(r1).toEqual({ status: 'unavailable', messages: [], reason: 'mapping-missing' })
    // 形态②：行在指针空 + 无本地历史 + 无在飞证据（relay 未注册）⇒ confirmed-empty（E23 语义保持）
    hoisted.getKernelSessionMapping.mockResolvedValue({ agentId: 'eureka', agentSessionId: '' })
    hoisted.hasLocalSessionMessages.mockResolvedValue(false)
    const r2 = await mod.getAgentSessionHistoryEnvelope('ses_d4_w3be3b')
    expect(r2).toEqual({ status: 'confirmed-empty', messages: [] })
  })
})
