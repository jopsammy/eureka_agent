// F20 批3 Track M（2026-10-12）：D-1 父侧权威守卫 + D-2 tool part 状态保真 —— 红先证两跑
//
// 变更文档：.trae/documents/20261012_模块0_F20子会话委派态修复批.md
// 根因主档：.trae/documents/20261012_模块0_F20子会话委派态同构缺陷刺探.md §六（P0/P1）。
//
// 红主断言（修前红 9 failed | 7 passed——RED 输出留于 Track M 会话上下文未独立落盘，
// 判据非恒真由消融承重证明〔守卫回退 ⇒ 6 failed 重红，还原 ⇒ 16/16 重绿〕；GN-004 OBS-3 引注更正）：
//   R-A：busy 表不含 + 父 task part running ⇒ settleTaskChildFromKernelTruth ③ 分支
//        恒 succeeded（:3772）⇒ 误收口（kernel 假 idle 窗，本案 85s）。
//   R-B：state.status='running' 的 tool part ⇒ kernelMessagesToPersisted 洗成
//        'success'/'done'（:2425/:2440，兜底 :2468/:2479 同构）——四态坍缩二态。
//
// 手法库：#5 fetch 路由器替身（URL 逐字对齐实现拼法）+ #7 变因对照（修前红/修后绿
//   两跑制；消融 = D-1 守卫临时回退重红、还原重绿）。
// 观测面：getGovernanceChildStatus 全链（fetch 路由器计数：governance / busy /
//   parent messages 三端点）+ kernelMessagesToPersisted 纯函数直调。
// 基线：改前行为快照（③ 分支恒 succeeded / tool part 恒 success+done）+ 期望终态
//   （父侧 running / processing+'running'）。
// 窗口常量：无时间窗——GRACE 判据用真实 Date.now() 大边距构造（< GRACE = 出生
//   10s 前；≥ GRACE = 出生 200s 前，边距 >> 时钟抖动 ⇒ 确定性；依据 = d4runningstate
//   同判「同步构造链 + 即时 mock」）。GRACE=180s 本体标定 = 85s 实证 × ~2（变更档 §二）。
// mock 面（f19e2.test.ts 路由器范式 + d4runningstate.test.ts record 工厂）：
//   SessionService（getKernelSessionMapping / getSession）/ OpenCodeKernelManager /
//   apiServer/utils 钉替身；全局 fetch 钉路由器（未匹配 URL 一律抛错防静默假绿）；
//   vi.resetModules 每用例隔离模块单例（父消息 TTL 缓存单例隔离）。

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

/** 每用例独立模块实例（resetModules）：父消息 TTL 缓存 / inflight 单例隔离（f19e2 loadModule 同款）。 */
async function loadModule(): Promise<Mod> {
  vi.resetModules()
  const mod = await import('../EurekaAgentService')
  const { resetBeforeFirstPromptHandlers } = await import('../../../idepanel/sessionBaseline')
  resetBeforeFirstPromptHandlers()
  return mod
}

const jsonResponse = (body: unknown, status = 200): Response =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })

/** 父会话核消息投影端点响应体：assistant 记录含 task tool part（metadata.sessionId =
 *  子核 id——核 TaskTool task.ts:184-194 原生写入；桥/主进程投影透传后形态）。
 *  端点契约：倒序（最新在前）——fetchKernelSessionMessages :2044/:2139 .reverse() 转正序。 */
const parentMessagesBody = (partStatus: string | null): { data: unknown[] } => ({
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
                metadata: { sessionId: 'ses_child', parentSessionId: 'ses_parent' }
              }
            ]
          }
        ]
})

interface FetchRoutes {
  governance?: () => Response
  busy?: () => Response
  /** 父会话消息端点（GET /api/session/{sid}/message）；缺省 = 空 data。 */
  messages?: () => Response
}

function installFetchRouter(routes: FetchRoutes = {}): {
  governanceHits: () => number
  busyHits: () => number
  messageHits: () => number
} {
  let governance = 0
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
  return { governanceHits: () => governance, busyHits: () => busy, messageHits: () => messages }
}

/** 子行（agents.db sessions 投影，权威父源）：parent_session_id（父 Cherry id）+
 *  created_at（UTC ISO，probe C 教训）。birthAgeMs = 出生距今毫秒。 */
const childRow = (birthAgeMs: number, parentCherryId: string | null = 'cherry-parent') =>
  ({
    id: 'cherry-task-1',
    agent_id: 'eureka',
    parent_session_id: parentCherryId,
    created_at: new Date(Date.now() - birthAgeMs).toISOString(),
    updated_at: new Date(Date.now() - birthAgeMs).toISOString()
  }) as never

// =====================================================================
// R-A：D-1 settleTaskChildFromKernelTruth ③ 分支父侧权威守卫（经 getGovernanceChildStatus 全链）
// =====================================================================
describe('F20 批3 D-1：③ 分支 busy 不含 ⇒ 父侧权威守卫', () => {
  let mod: Mod

  /** 标准固定件：森林登记 + cherry→kernel 映射（子/父）+ 子行（默认出生 10s 前）。 */
  async function setupFixture(birthAgeMs = 10_000, parentCherryId: string | null = 'cherry-parent'): Promise<void> {
    mod.sessionRelay.register('kern_main', 'main', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_child', 'cherry-task-1', 'eureka', 'main')
    hoisted.getKernelSessionMapping.mockImplementation(async (id: string) => {
      if (id === 'cherry-task-1') return { agentId: 'eureka', agentSessionId: 'ses_child' }
      if (id === 'cherry-parent') return { agentId: 'eureka', agentSessionId: 'ses_parent' }
      return undefined
    })
    hoisted.getSession.mockImplementation(async (_agentId: string, id: string) =>
      id === 'cherry-task-1' ? childRow(birthAgeMs, parentCherryId) : null
    )
  }

  beforeEach(async () => {
    hoisted.getKernelSessionMapping.mockReset()
    hoisted.getSession.mockReset().mockResolvedValue(null)
    mod = await loadModule()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('R-A-1 红→绿主断言：busy 不含 + 父 task part running ⇒ running（≠ succeeded，不收口）', async () => {
    await setupFixture()
    installFetchRouter({ busy: () => jsonResponse({ data: ['ses_other'] }), messages: () => jsonResponse(parentMessagesBody('running')) })
    const r = await mod.getGovernanceChildStatus('cherry-task-1', 'main')
    // 红锚（修复前）：③ 分支恒 succeeded（:3772）——kernel 假 idle 窗误收口（主档 §六 P0）
    expect(r).toMatchObject({ ok: true, status: 'running' })
  })

  it('R-A-2：父 task part pending ⇒ running（非终态同守卫覆盖）', async () => {
    await setupFixture()
    installFetchRouter({ messages: () => jsonResponse(parentMessagesBody('pending')) })
    const r = await mod.getGovernanceChildStatus('cherry-task-1', 'main')
    expect(r).toMatchObject({ ok: true, status: 'running' })
  })

  it('R-A-3：父 task part error ⇒ failed（父侧权威失败判定）', async () => {
    await setupFixture()
    installFetchRouter({ messages: () => jsonResponse(parentMessagesBody('error')) })
    const r = await mod.getGovernanceChildStatus('cherry-task-1', 'main')
    expect(r).toMatchObject({ ok: true, status: 'failed' })
  })

  it('R-A-4 反事实锚（收口能力保留）：父 task part completed ⇒ succeeded（父侧实证）', async () => {
    await setupFixture()
    installFetchRouter({ messages: () => jsonResponse(parentMessagesBody('completed')) })
    const r = await mod.getGovernanceChildStatus('cherry-task-1', 'main')
    expect(r).toMatchObject({ ok: true, status: 'succeeded' })
  })

  it('R-A-5 反事实锚（既有正确侧不回归）：busy 含 ⇒ running 且父消息端点零调用（①② 分支不动）', async () => {
    await setupFixture()
    const hits = installFetchRouter({ busy: () => jsonResponse({ data: ['ses_child'] }) })
    const r = await mod.getGovernanceChildStatus('cherry-task-1', 'main')
    expect(r).toMatchObject({ ok: true, status: 'running' })
    expect(hits.messageHits()).toBe(0)
  })

  it('R-A-6 宽限窗：父无 part + 出生 < GRACE（10s 前）⇒ running（防假 idle 误收口）', async () => {
    await setupFixture(10_000)
    installFetchRouter({ messages: () => jsonResponse({ data: [] }) })
    const r = await mod.getGovernanceChildStatus('cherry-task-1', 'main')
    expect(r).toMatchObject({ ok: true, status: 'running' })
  })

  it('R-A-7 宽限窗反事实锚（R1-3 反转）：父无 part + 超 GRACE（200s 前 > 180s）⇒ unknown（无独立收口证据，fail-closed）', async () => {
    await setupFixture(200_000)
    installFetchRouter({ messages: () => jsonResponse({ data: [] }) })
    const r = await mod.getGovernanceChildStatus('cherry-task-1', 'main')
    // 〔旧期望引文（旧口径：超窗/缺席 ⇒ succeeded；R1-3 反转为 unknown（fail-closed））〕
    //   旧断言原文：`expect(r).toMatchObject({ ok: true, status: 'succeeded',
    //   decision: expect.stringContaining('kernel idle') })`
    expect(r).toMatchObject({ ok: true, status: 'unknown', decision: expect.stringContaining('unknown') })
    expect(r.status).not.toBe('succeeded')
  })

  it('R-A-8 父锚缺失（parent_session_id NULL）+ 出生 < GRACE ⇒ running；超 GRACE ⇒ unknown（R1-3 反转）', async () => {
    await setupFixture(10_000, null)
    installFetchRouter()
    const r1 = await mod.getGovernanceChildStatus('cherry-task-1', 'main')
    expect(r1).toMatchObject({ ok: true, status: 'running' })
    // 第二例：镜像行缺父锚 + 超宽限窗 ⇒ 无独立收口证据。
    // 〔旧期望引文（旧口径：超窗/缺席 ⇒ succeeded；R1-3 反转为 unknown（fail-closed））〕
    //   旧断言原文：`expect(r2).toMatchObject({ ok: true, status: 'succeeded' })`
    hoisted.getSession.mockImplementation(async () => childRow(200_000, null))
    const r2 = await mod.getGovernanceChildStatus('cherry-task-1', 'main')
    expect(r2).toMatchObject({ ok: true, status: 'unknown' })
  })

  it('R-A-9 反查风暴护栏：15s TTL 内两次 settle ⇒ 父消息端点恰 1 次（短缓存承重）', async () => {
    await setupFixture()
    const hits = installFetchRouter({ messages: () => jsonResponse(parentMessagesBody('running')) })
    await mod.getGovernanceChildStatus('cherry-task-1', 'main')
    await mod.getGovernanceChildStatus('cherry-task-1', 'main')
    expect(hits.busyHits()).toBe(2) // busy 每次新鲜（既有口径不动）
    expect(hits.messageHits()).toBe(1) // 父消息 15s TTL 缓存
  })

  it.fails('R-A-10 恒真防护（反事实）：父 part completed 断言 running ⇒ 期望 AssertionError（区分力证明）', async () => {
    await setupFixture()
    installFetchRouter({ messages: () => jsonResponse(parentMessagesBody('completed')) })
    const r = await mod.getGovernanceChildStatus('cherry-task-1', 'main')
    expect(r).toMatchObject({ ok: true, status: 'running' })
  })
})

// =====================================================================
// R-B：D-2 kernelMessagesToPersisted tool part 状态保真（纯函数直调）
// =====================================================================
describe('F20 批3 D-2：tool part 非终态保真', () => {
  type TestRecord = Mod['kernelMessagesToPersisted'] extends (r: infer R) => unknown ? R : never

  /** assistant 记录含单 task tool part（orderedParts 主路径；stateStatus 缺省 = 字段缺失形态）。 */
  const mkToolRound = (stateStatus?: string): TestRecord[] =>
    [
      {
        id: 'msg_t1',
        type: 'assistant',
        text: '',
        createdAt: 2000,
        contentParts: [],
        orderedParts: [
          {
            kind: 'tool',
            id: 'call_t1',
            name: 'task',
            state: stateStatus === undefined ? undefined : { status: stateStatus }
          }
        ]
      }
    ] as unknown as TestRecord[]

  /** 兜底分支（无 orderedParts）：contentParts + 顶层 text。 */
  const mkFallbackToolRound = (stateStatus?: string): TestRecord[] =>
    [
      {
        id: 'msg_t2',
        type: 'assistant',
        text: 'fallback round',
        createdAt: 2000,
        contentParts: [
          {
            type: 'tool',
            id: 'call_t2',
            name: 'task',
            state: stateStatus === undefined ? undefined : { status: stateStatus }
          }
        ]
      }
    ] as unknown as TestRecord[]

  /** 取唯一 tool block（消费方形态：AgentPersistedMessage = { message, blocks }）。 */
  function toolBlock(result: ReturnType<Mod['kernelMessagesToPersisted']>): Record<string, any> {
    const blocks = result.flatMap((p) => p.blocks as Array<Record<string, any>>)
    const tool = blocks.find((b) => b.type === 'tool')
    expect(tool).toBeDefined()
    return tool!
  }

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('R-B-1 红→绿主断言：state.running ⇒ block.status=processing + rawMcpToolResponse.status=running（≠ success/done）', async () => {
    const mod = await loadModule()
    const block = toolBlock(mod.kernelMessagesToPersisted(mkToolRound('running'), 'eureka', 'ses_rb1'))
    // 红锚（修复前）：:2425 'success' / :2440 'done'（四态坍缩二态，主档 §六 P1）
    expect(block.status).toBe('processing')
    expect(block.metadata?.rawMcpToolResponse?.status).toBe('running')
  })

  it('R-B-2：state.pending ⇒ 同非终态保真', async () => {
    const mod = await loadModule()
    const block = toolBlock(mod.kernelMessagesToPersisted(mkToolRound('pending'), 'eureka', 'ses_rb2'))
    expect(block.status).toBe('processing')
    expect(block.metadata?.rawMcpToolResponse?.status).toBe('running')
  })

  it('R-B-3 区分力锚（不回归）：state.error ⇒ block error + raw error', async () => {
    const mod = await loadModule()
    const block = toolBlock(mod.kernelMessagesToPersisted(mkToolRound('error'), 'eureka', 'ses_rb3'))
    expect(block.status).toBe('error')
    expect(block.metadata?.rawMcpToolResponse?.status).toBe('error')
  })

  it('R-B-4 快照已完成语义不变：state.completed ⇒ success + done；字段缺失 ⇒ 同（kernel 完成后原地更新）', async () => {
    const mod = await loadModule()
    const done = toolBlock(mod.kernelMessagesToPersisted(mkToolRound('completed'), 'eureka', 'ses_rb4a'))
    expect(done.status).toBe('success')
    expect(done.metadata?.rawMcpToolResponse?.status).toBe('done')
    const missing = toolBlock(mod.kernelMessagesToPersisted(mkToolRound(undefined), 'eureka', 'ses_rb4b'))
    expect(missing.status).toBe('success')
    expect(missing.metadata?.rawMcpToolResponse?.status).toBe('done')
  })

  it('R-B-5 兜底分支同构（无 orderedParts）：running ⇒ processing + running；error ⇒ error', async () => {
    const mod = await loadModule()
    const running = toolBlock(mod.kernelMessagesToPersisted(mkFallbackToolRound('running'), 'eureka', 'ses_rb5a'))
    expect(running.status).toBe('processing')
    expect(running.metadata?.rawMcpToolResponse?.status).toBe('running')
    const error = toolBlock(mod.kernelMessagesToPersisted(mkFallbackToolRound('error'), 'eureka', 'ses_rb5b'))
    expect(error.status).toBe('error')
    expect(error.metadata?.rawMcpToolResponse?.status).toBe('error')
  })

  it.fails('R-B-6 恒真防护（反事实）：error part 断言非终态 ⇒ 期望 AssertionError（区分力证明）', async () => {
    const mod = await loadModule()
    const block = toolBlock(mod.kernelMessagesToPersisted(mkToolRound('error'), 'eureka', 'ses_rb6'))
    expect(block.status).toBe('processing')
    expect(block.metadata?.rawMcpToolResponse?.status).toBe('running')
  })
})
