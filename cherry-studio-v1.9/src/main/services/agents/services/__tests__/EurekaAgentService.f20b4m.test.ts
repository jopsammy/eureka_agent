// F20 批4 Track M（2026-10-13）：M-1 restore 帧权威状态戳 + M-3 热扫 fail-closed 判 live —— 红先证两跑
//
// 变更档：.trae/documents/20261013_模块0_F20批4主进程修复批.md
// 根因主档：.trae/documents/20261013_模块0_F20UNKNOWN栖息不达本质调查.md §三 B0（出生断点：
//   restored 帧无 status 字段 ⇒ 块诞生即 UNKNOWN）+ §三 P3（热扫接缝 parentTurnStart 缺失
//   默认 restored=true，与 :6101「fail-closed toward live」注释矛盾）+ §五-2（帧契约冻结：
//   restored subagent-start 载荷可选 status ∈ 'running'|'succeeded'|'failed'；缺省不发 =
//   现行为）。
//
// 红主断言（修前红）：
//   R-M1-A：busy mirror 含子 ⇒ 帧载荷含 status:'running'（现状无字段 ⇒ 必红）。
//   R-M1-B（反事实锚）：mirror 不含 + 父 task part completed ⇒ 'succeeded'（现状必红）。
//   R-M1-C（fail-closed 不回归守护）：不可达/无证据 ⇒ 帧无 status 字段（修前修后均绿——
//           守护例非红例，证明缺省面不回归）。
//   R-M3：热扫 emitter 在场但 parentTurnStart 缺失 ⇒ 帧 restored=false（现状 true ⇒ 必红）。
//
// 手法库：#5 fetch 路由器替身（f20b3.test.ts 范式——URL 逐字对齐实现拼法）+ #7 变因对照
//   （修前红/修后绿两跑制；消融 = M-1 状态戳临时回退重红、还原重绿）。
// 观测面：sessionStreamBus.publish 帧载荷（restore 面）+ turn emitter 帧载荷（热扫面）+
//   fetch 路由器计数（busy / parent messages 端点——解析序证据）。
// 基线：改前行为快照（帧无 status / restored=true）+ 期望终态（§五-2 帧契约）。
// 窗口常量：无时间窗断言——mirror 新鲜度（≤1200ms）由「seed 后立即调用」保证（同步链 +
//   即时 mock，d4runningstate 同判）；GRACE 判据用真实 Date.now() 大边距构造（10s 出生 /
//   200s 出生 >> 时钟抖动 ⇒ 确定性，f20b3.test.ts 同款）。
// mock 面：SessionService（listChildSessions / getKernelSessionMapping / getSession /
//   registerChildSession）/ OpenCodeKernelManager / apiServer/utils 钉替身；全局 fetch 钉
//   路由器（未匹配 URL 一律抛错防静默假绿）；vi.resetModules 每用例隔离模块单例
//   （parentTaskMessagesCache TTL 缓存 / busy mirror 单例隔离）。

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  registerChildSession: vi.fn(),
  listChildSessions: vi.fn(),
  getKernelSessionMapping: vi.fn(),
  getSession: vi.fn()
}))

vi.mock('@main/apiServer/utils', () => ({
  getAvailableProviders: vi.fn(() => [])
}))

vi.mock('@main/services/OpenCodeKernelManager', () => ({
  openCodeKernelManager: { ensureReady: vi.fn(), onReady: () => () => undefined },
  buildKernelProviderConfig: vi.fn(() => ({ key: 'mock-provider', config: { models: {} } }))
}))

vi.mock('../SessionService', () => ({
  sessionService: {
    registerChildSession: hoisted.registerChildSession,
    registerKernelMirrorSession: vi.fn(),
    listChildSessions: hoisted.listChildSessions,
    getKernelSessionMapping: hoisted.getKernelSessionMapping,
    getSession: hoisted.getSession
  }
}))
vi.mock('d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/SessionService.ts', () => ({
  sessionService: {
    registerChildSession: hoisted.registerChildSession,
    registerKernelMirrorSession: vi.fn(),
    listChildSessions: hoisted.listChildSessions,
    getKernelSessionMapping: hoisted.getKernelSessionMapping,
    getSession: hoisted.getSession
  }
}))

type Mod = typeof import('../EurekaAgentService')
type Frame = {
  sessionId?: string
  type?: string
  chunk?: { rawValue?: Record<string, unknown> }
  rawValue?: Record<string, unknown>
}

/** 每用例独立模块实例（resetModules）：busy mirror / 父消息 TTL 缓存单例隔离。 */
async function loadModule(): Promise<Mod> {
  vi.resetModules()
  const mod = await import('../EurekaAgentService')
  const { resetBeforeFirstPromptHandlers } = await import('../../../idepanel/sessionBaseline')
  resetBeforeFirstPromptHandlers()
  return mod
}

const jsonResponse = (body: unknown, status = 200): Response =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })

/** 父会话核消息投影（f20b3.test.ts 同款）：assistant 记录含 task tool part（metadata.sessionId）。 */
const parentMessagesBody = (partStatus: string | null, childKernelId: string): { data: unknown[] } => ({
  data:
    partStatus === null
      ? []
      : [
          {
            id: 'msg_parent_1',
            type: 'assistant',
            time: { created: 2000 },
            model: { id: 'mock-model' },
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
  busy?: () => Response
  messages?: () => Response
}

function installFetchRouter(routes: FetchRoutes = {}): { busyHits: () => number; messageHits: () => number } {
  let busy = 0
  let messages = 0
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
    const url = String(input)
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
  return { busyHits: () => busy, messageHits: () => messages }
}

/** 子行（agents.db sessions 投影）：parent_session_id（父 Cherry id）+ created_at（UTC ISO）。 */
const childRow = (birthAgeMs: number, parentCherryId: string | null = 'cherry_main') =>
  ({
    id: 'cherry_L1',
    agent_id: 'eureka',
    parent_session_id: parentCherryId,
    created_at: new Date(Date.now() - birthAgeMs).toISOString(),
    updated_at: new Date(Date.now() - birthAgeMs).toISOString()
  }) as never

/** restore 直接子行（listChildSessions 投影）。 */
const restoreChildRow = {
  id: 'cherry_L1',
  name: 'b4 task T (@eureka subagent)',
  agent_session_id: 'ses_L1',
  parent_session_id: 'cherry_main',
  source: 'delegation',
  governance_type: null
}

// =====================================================================
// R-M1：restore 帧权威状态戳（刀1①；主档 §三 B0 / §五-2 帧契约）
// =====================================================================
describe('F20 批4 M-1：restoreDelegationBlocksForView 帧权威状态戳（三序解析）', () => {
  let mod: Mod

  beforeEach(async () => {
    hoisted.listChildSessions.mockReset().mockResolvedValue([restoreChildRow])
    hoisted.registerChildSession.mockReset()
    hoisted.getKernelSessionMapping.mockReset()
    hoisted.getSession.mockReset().mockResolvedValue(null)
    mod = await loadModule()
    vi.spyOn(mod.sessionRelay, 'startChildStreamBridge').mockImplementation(() => undefined)
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  /** 标准固定件：cherry→kernel 映射（子/父）+ 子行 created_at。 */
  function setupSettleFixture(birthAgeMs = 10_000): void {
    hoisted.getKernelSessionMapping.mockImplementation(async (id: string) => {
      if (id === 'cherry_L1') return { agentId: 'eureka', agentSessionId: 'ses_L1' }
      if (id === 'cherry_main') return { agentId: 'eureka', agentSessionId: 'ses_parent' }
      return undefined
    })
    hoisted.getSession.mockImplementation(async (_agentId: string, id: string) =>
      id === 'cherry_L1' ? childRow(birthAgeMs) : null
    )
  }

  async function restoreFrames(): Promise<Array<Record<string, unknown>>> {
    const { sessionStreamBus } = await import('../channels/SessionStreamBus')
    const publishSpy = vi.spyOn(sessionStreamBus, 'publish')
    await mod.restoreDelegationBlocksForView('cherry_main')
    return publishSpy.mock.calls
      .map((c) => c[1] as Frame)
      .filter((f) => f?.sessionId === 'cherry_main' && f?.chunk?.rawValue?.type === 'subagent-start')
      .map((f) => f.chunk!.rawValue!)
  }

  it('R-M1-A 红→绿主断言：busy mirror 含子 ⇒ 帧含 status:"running"（出生即 running 而非 UNKNOWN）', async () => {
    setupSettleFixture()
    // 播种 busy mirror：真实核观测路径（getKernelBusySessionIds → seed）含 ses_L1
    installFetchRouter({ busy: () => jsonResponse({ data: ['ses_L1'] }) })
    await mod.getKernelBusySessionIds()

    const frames = await restoreFrames()
    expect(frames.length, 'restored 帧发射').toBe(1)
    // 红锚（修复前）：帧无 status 字段（undefined）——块诞生即 UNKNOWN（主档 §三 B0）
    expect(frames[0].status).toBe('running')
    // 帧既有载荷不回归（fire-and-forget / 去重 / restored 语义不变）
    expect(frames[0].restored).toBe(true)
    expect(frames[0].childKernelSessionId).toBe('ses_L1')
  })

  it('R-M1-B 反事实锚：mirror 不含 + 父 task part completed ⇒ status:"succeeded"（②父权威承接）', async () => {
    setupSettleFixture()
    const hits = installFetchRouter({
      busy: () => jsonResponse({ data: ['ses_other'] }),
      messages: () => jsonResponse(parentMessagesBody('completed', 'ses_L1'))
    })
    await mod.getKernelBusySessionIds()

    const frames = await restoreFrames()
    expect(frames.length).toBe(1)
    // 红锚（修复前）：无 status 字段；修复后 ② 分支父侧权威给 'succeeded'
    expect(frames[0].status).toBe('succeeded')
    // 解析序证据：① 未命中（busy 不含）⇒ ② 走父消息端点（15s TTL 缓存 miss 首取）
    expect(hits.messageHits()).toBe(1)
  })

  it('R-M1-C 守护（fail-closed 不回归）：mirror 不含 + 父无 part + 超宽限窗 ⇒ 帧无 status 字段', async () => {
    setupSettleFixture(200_000) // 出生 200s > GRACE 180s ⇒ ② 无证据
    installFetchRouter({
      busy: () => jsonResponse({ data: ['ses_other'] }),
      messages: () => jsonResponse({ data: [] })
    })
    await mod.getKernelBusySessionIds()

    const frames = await restoreFrames()
    expect(frames.length, '无证据 ⇒ 帧照发（fail-closed 缺省不发 status，不是不发帧）').toBe(1)
    expect(frames[0].status, '缺省不发 status = 现行为 UNKNOWN（不虚构终态/运行态）').toBeUndefined()
    expect(frames[0].restored).toBe(true)
  })

  it('R-M1-D 守护（宽限窗出生路径）：mirror 不含 + 父无 part + 出生 10s < GRACE ⇒ status:"running"', async () => {
    setupSettleFixture(10_000)
    installFetchRouter({
      busy: () => jsonResponse({ data: ['ses_other'] }),
      messages: () => jsonResponse({ data: [] })
    })
    await mod.getKernelBusySessionIds()

    const frames = await restoreFrames()
    expect(frames.length).toBe(1)
    // 出生宽限窗（批3 D-1 同口径）：新登记子行无父侧证据 ⇒ running（防出生即 UNKNOWN）
    expect(frames[0].status).toBe('running')
  })

  it('R-M1-E 守护（kernel id 缺失行）：agent_session_id 空 ⇒ 结构性无权威源 ⇒ 无 status 字段', async () => {
    hoisted.listChildSessions.mockResolvedValue([
      { ...restoreChildRow, id: 'cherry_nok', agent_session_id: null }
    ])
    installFetchRouter({ busy: () => jsonResponse({ data: [] }) })
    await mod.getKernelBusySessionIds()

    const frames = await restoreFrames()
    expect(frames.length).toBe(1)
    expect(frames[0].status).toBeUndefined()
  })
})

// =====================================================================
// R-M3：热扫接缝 fail-closed 判 live（P3；主档 §三 / :6101 注释对齐）
// =====================================================================
describe('F20 批4 M-3：热扫 parentTurnStart 缺失 ⇒ fail-closed 判 live（restored=false）', () => {
  let mod: Mod

  beforeEach(async () => {
    hoisted.listChildSessions.mockReset().mockResolvedValue([])
    hoisted.registerChildSession.mockReset()
    hoisted.registerChildSession.mockImplementation(async (_p: string, childKernel: string) => `cherry_${childKernel}`)
    hoisted.getKernelSessionMapping.mockReset()
    hoisted.getSession.mockReset().mockResolvedValue(null)
    mod = await loadModule()
    vi.spyOn(mod.sessionRelay, 'startChildStreamBridge').mockImplementation(() => undefined)
  })

  afterEach(() => {
    vi.useRealTimers()
    vi.restoreAllMocks()
  })

  const drain = async (): Promise<void> => {
    for (let i = 0; i < 6; i++) await Promise.resolve()
  }

  it('R-M3 红→绿主断言：emitter 在场 + turnStart 缺失 ⇒ 帧 restored=false（现状 true ⇒ 必红）', async () => {
    vi.useFakeTimers()
    mod.sessionRelay.register('ses_main', 'cherry_main', 'agent_x')
    const emitter = vi.fn()
    // 接缝注入：emitter 在场但**不带 startedAt** ⇒ getTurnStartMs → null（手法 #2 await 窗口
    // 之外的第三形态——上界输入缺失；无核反查依赖 ⇒ fetch 钉 reject 防静默旁路）
    mod.sessionRelay.markTurnActive('ses_main', emitter as never)
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => {
        throw new Error('unexpected fetch in R-M3: seam must not depend on kernel truth')
      })
    )

    const ensure = (mod as unknown as { ensureDelegationHotWatch?: (deps: unknown) => void })
      .ensureDelegationHotWatch
    ensure?.({
      listKernelSessions: async () => [
        {
          kernelSessionId: 'ses_child_m3',
          parentKernelSessionId: 'ses_main',
          title: 'm3 task T (@eureka subagent)',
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

    expect(emitter, '热扫检出并经 turn 发射器发帧').toHaveBeenCalledTimes(1)
    const frame = emitter.mock.calls[0][0] as Frame
    expect(frame.rawValue?.type).toBe('subagent-start')
    // 红锚（修复前）：restored=true（活体误判历史重放 ⇒ 诞生即 UNKNOWN——主档 §三 P3）
    expect(frame.rawValue?.restored, 'turnStart 缺失 ⇒ fail-closed toward live').toBe(false)
  })
})
