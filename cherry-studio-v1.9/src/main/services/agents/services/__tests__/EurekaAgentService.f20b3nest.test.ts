// F20 批3b（2026-10-13）：多层委派链实例测试——D-1/D-2 在 main→父→孙→曾孙 三层链上的
// 全链行为（通道 A 过饱和补口；只加测试不改产品码）。
//
// 变更文档：.trae/documents/20261012_模块0_F20批3b多层链测试追加.md
// 根因主档：.trae/documents/20261012_模块0_F20子会话委派态同构缺陷刺探.md §六（P0/P1）
// 修复批档：.trae/documents/20261012_模块0_F20子会话委派态修复批.md（D-1/D-2）
// 既有单层测试：EurekaAgentService.f20b3.test.ts（16 例——本文件补其未覆盖的多层语义：
//   每层守卫独立成立 / 守卫只反查直接父不走根 / 中间层收口不传染下层 / metadata 缺失
//   GRACE 穿透 / 核事件乱序错位口径 / 真实投影链内 metadata 透传保真）。
//
// 数据形状（真实形状，非最小桩）：仿真相源 opencode-dev.db part JSON（主档 §二/§六 C
//   存证：task 状态在 state dict 内、行内更新、time.start/end 齐全）——
//   消息 {id,type,time:{created},model:{id},content:[…]}（端点契约：倒序 {data:[…]}，
//   fetchKernelSessionMessages :2052/.reverse() 转正序）；task 工具 part
//   {type:'tool',name:'task',state:{status,input,output?,time},metadata:{parentSessionId,
//   sessionId,model}}（核 TaskTool task.ts:184-194 原生写入，批3 桥/投影 add-only 透传）。
//
// 手法库：#5 fetch 路由器替身（URL 契约逐字对齐实现拼法；per-session message 路由 +
//   端点计数器——未预期端点命中可经计数断言观测，防静默假绿）+ #7 变因对照（反事实锚
//   it.fails；红先证引用既有证据，见下）。
// 观测面：getGovernanceChildStatus 全链（governance/busy/逐会话 message 三类端点计数）
//   + A3 全链 = 真实 fetchKernelSessionMessages 投影 → 真实 kernelMessagesToPersisted
//   （非手构中间形态——metadata 透传在链内 transitively 复钉）。
// 基线：期望终态（修复语义精确值 running/processing + 守卫/宽限窗 decision 串）+
//   改前行为快照（③ 分支恒 succeeded :3772 / tool part 洗 success+done :2425/:2440）。
// 红先证（任务书口径：不回退产品码——git stash 不准）：断言值精确锚定修复语义（非宽松
//   Truthy）⇒ 修前必红由批3 既有证据承重：RED 16 例 9 failed（R-A-1/2、R-B-1/2/5 红）
//   + 消融（D-1 守卫回退 ⇒ 6 re-red、还原重绿）——该机制与层数无关 ⇒ 多层同红；
//   本文件 it.fails 反事实锚（N1/N2/A5 反例）就地补区分力证明（判据非恒真）。
// 窗口常量：无时间窗——GRACE 判据用真实 Date.now() 大边距构造（新鲜 = 出生 10~30s 前
//   < 180s；陈旧 = 200s 前 > 180s；边距 20~170s ≫ 时钟抖动 ⇒ 确定性；依据 =
//   f20b3 R-A-6/7 与 d4runningstate 同口径「同步构造链 + 即时 mock」）。GRACE=180s
//   本体标定 = 85s 实证 × ~2（修复批档 §二）。
// mock 面（f20b3 路由器范式）：SessionService（getKernelSessionMapping/getSession）/
//   OpenCodeKernelManager / apiServer utils 钉替身；全局 fetch 钉路由器；vi.resetModules
//   每用例隔离模块单例（父消息 TTL 缓存 / inflight / 负缓存 / 协调器 / relay）。
//
// 零 CDP / 零真实网络 / 零进程操作：全部 I/O 经 vi.spyOn(globalThis,'fetch') 进程内
//   路由器（运行中 dev 栈零触碰）。

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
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
    registerChildSession: vi.fn(),
    getKernelSessionMapping: hoisted.getKernelSessionMapping,
    getSession: hoisted.getSession,
    registerKernelMirrorSession: vi.fn()
  }
}))

type Mod = typeof import('../EurekaAgentService')

/** 每用例独立模块实例（resetModules）：父消息 TTL 缓存 / busy 单飞 / 负缓存 / 协调器 / relay 单例隔离（f20b3 loadModule 同款）。 */
async function loadModule(): Promise<Mod> {
  vi.resetModules()
  const mod = await import('../EurekaAgentService')
  const { resetBeforeFirstPromptHandlers } = await import('../../../idepanel/sessionBaseline')
  resetBeforeFirstPromptHandlers()
  return mod
}

const jsonResponse = (body: unknown, status = 200): Response =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })

// ---------------------------------------------------------------------------
// 三层链固定件：main(kern_main/main) → 父(ses_parent/cherry-parent) →
// 孙(ses_grand/cherry-grand) → 曾孙(ses_great/cherry-great)。
// agents.db 子行 = D-1 权威父源（parent_session_id=父 Cherry id + created_at UTC ISO）。
// GRACE 边距：新鲜 10~30s（< 180s，边距 150s+）/ 陈旧 200s（> 180s，边距 20s）——均 ≫ 时钟抖动。
// ---------------------------------------------------------------------------

const CHAIN = {
  mainKernel: 'kern_main',
  mainCherry: 'main',
  parentKernel: 'ses_parent',
  parentCherry: 'cherry-parent',
  grandKernel: 'ses_grand',
  grandCherry: 'cherry-grand',
  greatKernel: 'ses_great',
  greatCherry: 'cherry-great',
  /** 孙已完成的第一笔委派的子核 id（曾孙1——completed 区分力锚） */
  greatDoneKernel: 'ses_great_done'
} as const

/** agents.db sessions 行投影（权威父源；parent_session_id + created_at，probe C 教训：UTC ISO）。 */
const agentRow = (id: string, parentCherryId: string | null, birthAgeMs: number) =>
  ({
    id,
    agent_id: 'eureka',
    parent_session_id: parentCherryId,
    created_at: new Date(Date.now() - birthAgeMs).toISOString(),
    updated_at: new Date(Date.now() - birthAgeMs).toISOString()
  }) as never

// ---- kernel JSON 工厂（真实形状；epoch 锚取自案发实测 2026-10-12 21:45 邻域）----

const T0 = 1_791_814_600_000

const kText = (text: string): { type: 'text'; text: string } => ({ type: 'text', text })

interface TaskPartSpec {
  id: string
  /** 子核 id（TaskTool metadata.sessionId——父侧守卫映射键） */
  childSid: string
  parentSid: string
  status: 'pending' | 'running' | 'completed' | 'error'
  start: number
  end?: number
  description: string
  /** A4：曾孙映射缺失形态（metadata 整体缺席——旧核/旧桥/未知工具形态） */
  noMetadata?: boolean
}

/** task 工具 part（核 TaskTool 原生写入形状：state.status/input/output/time + metadata 三元组）。 */
const taskPart = (p: TaskPartSpec) => ({
  type: 'tool' as const,
  id: p.id,
  name: 'task',
  state: {
    status: p.status,
    input: { description: p.description, prompt: `${p.description}：请按要求完成并回报。`, subagent_type: 'general' },
    ...(p.status === 'completed' ? { output: `${p.description}已完成并回报。` } : {}),
    ...(p.status === 'error' ? { error: { message: `${p.description}执行失败` } } : {}),
    time: { start: p.start, ...(p.end !== undefined ? { end: p.end } : {}) }
  },
  ...(p.noMetadata ? {} : { metadata: { parentSessionId: p.parentSid, sessionId: p.childSid, model: 'glm-4.7' } })
})

interface KernelMsgSpec {
  id: string
  type: 'user' | 'assistant'
  created: number
  content: unknown[]
}

const kMsg = (m: KernelMsgSpec) => ({
  id: m.id,
  type: m.type,
  time: { created: m.created },
  ...(m.type === 'assistant' ? { model: { id: 'glm-4.7' } } : {}),
  content: m.content
})

/** 父会话消息端点体：user 委派指令 + assistant 含孙 task part（call_g0）。 */
const parentBody = (statusForGrand: TaskPartSpec['status']) => ({
  data: [
    kMsg({
      id: 'msg_p_1',
      type: 'assistant',
      created: T0 + 21_000,
      content: [
        kText('三章委派已发出，等待各孙完成。'),
        taskPart({
          id: 'call_g0',
          childSid: CHAIN.grandKernel,
          parentSid: CHAIN.parentKernel,
          status: statusForGrand,
          start: T0 + 12_000,
          end: statusForGrand === 'completed' ? T0 + 95_000 : undefined,
          description: '孙：写第二章（嵌套委派链）'
        })
      ]
    }),
    kMsg({
      id: 'msg_p_0',
      type: 'user',
      created: T0 + 10_000,
      content: [kText('请把打油诗按章拆给子代理并行完成')]
    })
  ]
})

/** 孙会话消息端点体：两回合真实历史——第一笔委派（曾孙1 completed）+ 在飞尾回合（第二笔 running）。 */
const grandBody = (opts: { runningStatus?: TaskPartSpec['status']; dropMetadata?: boolean } = {}) => ({
  data: [
    kMsg({
      id: 'msg_g_3',
      type: 'assistant',
      created: T0 + 95_000,
      content: [
        kText('第二章委派进行中，等待曾孙完成。'),
        taskPart({
          id: 'call_gg1',
          childSid: CHAIN.greatKernel,
          parentSid: CHAIN.grandKernel,
          status: opts.runningStatus ?? 'running',
          start: T0 + 90_000,
          end: (opts.runningStatus ?? 'running') === 'completed' ? T0 + 96_000 : undefined,
          description: '曾孙：写第二章',
          noMetadata: opts.dropMetadata
        })
      ]
    }),
    kMsg({ id: 'msg_g_2', type: 'user', created: T0 + 80_000, content: [kText('继续，写第二章')] }),
    kMsg({
      id: 'msg_g_1',
      type: 'assistant',
      created: T0 + 70_000,
      content: [
        taskPart({
          id: 'call_gg0',
          childSid: CHAIN.greatDoneKernel,
          parentSid: CHAIN.grandKernel,
          status: 'completed',
          start: T0 + 20_000,
          end: T0 + 60_000,
          description: '曾孙：写第一章'
        }),
        kText('第一章已完成。')
      ]
    }),
    kMsg({ id: 'msg_g_0', type: 'user', created: T0 + 10_000, content: [kText('请分三章写打油诗')] })
  ]
})

/** 主会话消息端点体（A1 干扰项：main 对父的 task part——守卫不得走到根消费它）。 */
const mainBody = (statusForParent: TaskPartSpec['status']) => ({
  data: [
    kMsg({
      id: 'msg_m_1',
      type: 'assistant',
      created: T0 + 15_000,
      content: [
        taskPart({
          id: 'call_p0',
          childSid: CHAIN.parentKernel,
          parentSid: CHAIN.mainKernel,
          status: statusForParent,
          start: T0 + 9_000,
          end: statusForParent === 'completed' ? T0 + 100_000 : undefined,
          description: '父A：三章编排总控'
        })
      ]
    }),
    kMsg({ id: 'msg_m_0', type: 'user', created: T0, content: [kText('请并行委派写一篇三章打油诗')] })
  ]
})

// ---- fetch 路由器（per-session message 路由 + 逐端点计数；未匹配 URL 抛错防静默假绿）----

interface NestFetchRoutes {
  busy?: () => Response
  /** 逐核会话 message 端点路由（键 = 核 session id）；未知会话 → 计数后回空 data（计数断言可观测）。 */
  messagesBySession?: Record<string, () => Response>
}

function installNestFetchRouter(routes: NestFetchRoutes = {}): {
  msgHits: (kernelSid: string) => number
  busyHits: () => number
  governanceHits: () => number
} {
  const msgHitsMap = new Map<string, number>()
  let busy = 0
  let governance = 0
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
    const url = String(input)
    if (/\/api\/governance\/child\/[^/]+\/status$/.test(url)) {
      governance += 1
      return jsonResponse({ data: { ok: false, message: '未找到子会话对应的上交记录' } })
    }
    if (/\/api\/session\/status$/.test(url)) {
      busy += 1
      return routes.busy ? routes.busy() : jsonResponse({ data: ['ses_other'] })
    }
    const m = /\/api\/session\/([^/]+)\/message$/.exec(url)
    if (m) {
      const sid = m[1] as string
      msgHitsMap.set(sid, (msgHitsMap.get(sid) ?? 0) + 1)
      const handler = routes.messagesBySession?.[sid]
      return handler ? handler() : jsonResponse({ data: [] })
    }
    throw new Error(`unexpected fetch in test: ${url}`)
  })
  return {
    msgHits: (kernelSid) => msgHitsMap.get(kernelSid) ?? 0,
    busyHits: () => busy,
    governanceHits: () => governance
  }
}

/** D-1 守卫分支 decision 串（源 :3837/:3818/:3916 原文——分支溯源锚，区分守卫/宽限窗/旧口径）。 */
const DECISION = {
  guardRunning: '核态对账：父侧 task part 仍在执行（父权威）',
  graceRunning: '核态对账：子会话出生宽限窗内（无父侧 task part 证据，防假 idle 误收口）',
  kernelIdle: '核态对账：task 类子会话回合已收口（kernel idle）'
} as const

// =====================================================================
// A1/A2/A4/A5 + N1：D-1 父侧权威守卫在多层链上的全链行为（经 getGovernanceChildStatus）
// =====================================================================
describe('F20 批3b D-1 多层链：③ 分支父侧权威守卫逐层独立成立', () => {
  let mod: Mod

  /** 三层链森林 + cherry→kernel 映射 + agents.db 行（rowsOverrides 覆盖个别行，如陈旧出生）。 */
  async function setupChain(rowsOverrides: Record<string, unknown> = {}): Promise<void> {
    mod.sessionRelay.register(CHAIN.mainKernel, CHAIN.mainCherry, 'eureka')
    mod.sessionRelay.registerChildRelay(CHAIN.parentKernel, CHAIN.parentCherry, 'eureka', CHAIN.mainCherry)
    mod.sessionRelay.registerChildRelay(CHAIN.grandKernel, CHAIN.grandCherry, 'eureka', CHAIN.parentCherry)
    mod.sessionRelay.registerChildRelay(CHAIN.greatKernel, CHAIN.greatCherry, 'eureka', CHAIN.grandCherry)
    hoisted.getKernelSessionMapping.mockImplementation(async (id: string) => {
      const table: Record<string, { agentId: string; agentSessionId: string }> = {
        [CHAIN.parentCherry]: { agentId: 'eureka', agentSessionId: CHAIN.parentKernel },
        [CHAIN.grandCherry]: { agentId: 'eureka', agentSessionId: CHAIN.grandKernel },
        [CHAIN.greatCherry]: { agentId: 'eureka', agentSessionId: CHAIN.greatKernel }
      }
      return table[id]
    })
    const rows: Record<string, unknown> = {
      // 出生年龄：父 30s / 孙 20s / 曾孙 10s（全新鲜——part 证据存在时 GRACE 不参与）
      [CHAIN.parentCherry]: agentRow(CHAIN.parentCherry, CHAIN.mainCherry, 30_000),
      [CHAIN.grandCherry]: agentRow(CHAIN.grandCherry, CHAIN.parentCherry, 20_000),
      [CHAIN.greatCherry]: agentRow(CHAIN.greatCherry, CHAIN.grandCherry, 10_000),
      ...rowsOverrides
    }
    hoisted.getSession.mockImplementation(async (_agentId: string, id: string) => rows[id] ?? null)
  }

  beforeEach(async () => {
    hoisted.getKernelSessionMapping.mockReset()
    hoisted.getSession.mockReset().mockResolvedValue(null)
    mod = await loadModule()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('A1 逐层守卫：孙经父 running part ⇒ running；曾孙经孙 running part ⇒ running；每层只反查直接父（kern_main 零反查）', async () => {
    await setupChain()
    // 干扰项：main 对父的 part 已 completed——若守卫错误走到根/消费错层 part，孙会被误收口 succeeded
    const hits = installNestFetchRouter({
      messagesBySession: {
        [CHAIN.mainKernel]: () => jsonResponse(mainBody('completed')),
        [CHAIN.parentKernel]: () => jsonResponse(parentBody('running')),
        [CHAIN.grandKernel]: () => jsonResponse(grandBody())
      }
    })
    // 孙：父 task part running ⇒ running（守卫分支——decision 溯源，非 busy/非宽限窗）
    const grand = await mod.getGovernanceChildStatus(CHAIN.grandCherry, CHAIN.mainCherry)
    expect(grand).toMatchObject({ ok: true, status: 'running', decision: DECISION.guardRunning })
    // 曾孙：孙 task part running ⇒ running（守卫在第二层独立成立）
    const great = await mod.getGovernanceChildStatus(CHAIN.greatCherry, CHAIN.mainCherry)
    expect(great).toMatchObject({ ok: true, status: 'running', decision: DECISION.guardRunning })
    // 端点记账：每层恰反查自己的直接父各 1 次；main 端点零调用（守卫不walk到根）
    expect(hits.msgHits(CHAIN.parentKernel)).toBe(1)
    expect(hits.msgHits(CHAIN.grandKernel)).toBe(1)
    expect(hits.msgHits(CHAIN.mainKernel)).toBe(0)
  })

  it('A2 中间层收口不传染：父 part completed + 孙自身 busy ⇒ 孙 running（② busy 分支短路，父端点零调用）；曾孙经孙 running part 仍 running', async () => {
    await setupChain()
    const hits = installNestFetchRouter({
      busy: () => jsonResponse({ data: [CHAIN.grandKernel] }), // 孙自身在飞（父侧已收口但孙继续跑自己的委派）
      messagesBySession: {
        [CHAIN.parentKernel]: () => jsonResponse(parentBody('completed')),
        [CHAIN.grandKernel]: () => jsonResponse(grandBody())
      }
    })
    // 孙：busy 真相表含 ⇒ running（② 分支——decision undefined 是该分支的形态签名）；
    // 不因父侧 completed 误收口（若守卫优先于 busy 或分支序漂移，此处会变 succeeded/触发父端点）
    const grand = await mod.getGovernanceChildStatus(CHAIN.grandCherry, CHAIN.mainCherry)
    expect(grand).toMatchObject({ ok: true, status: 'running' })
    expect(grand.decision).toBeUndefined()
    expect(hits.msgHits(CHAIN.parentKernel)).toBe(0) // busy 短路 ⇒ 父端点零调用
    // 曾孙：孙对曾孙 part running ⇒ running（父→孙层完成不传染下层——下层由自己的直接父权威守护）
    const great = await mod.getGovernanceChildStatus(CHAIN.greatCherry, CHAIN.mainCherry)
    expect(great).toMatchObject({ ok: true, status: 'running', decision: DECISION.guardRunning })
    expect(hits.msgHits(CHAIN.grandKernel)).toBe(1)
  })

  it('A4 metadata 缺失穿透：孙 part 无 metadata.sessionId ⇒ GRACE 分支（新鲜 ⇒ running 宽限窗；陈旧 ⇒ unknown〔R1-3 反转：无独立证据〕；父端点恰 1 次 TTL 复用）', async () => {
    await setupChain()
    const hits = installNestFetchRouter({
      messagesBySession: {
        [CHAIN.grandKernel]: () => jsonResponse(grandBody({ dropMetadata: true })) // 曾孙映射缺失形态
      }
    })
    // 新鲜（出生 10s < GRACE 180s）：无 part 证据 ⇒ 宽限窗 running（decision 溯源 = GRACE 而非守卫）
    const fresh = await mod.getGovernanceChildStatus(CHAIN.greatCherry, CHAIN.mainCherry)
    expect(fresh).toMatchObject({ ok: true, status: 'running', decision: DECISION.graceRunning })
    // 陈旧（出生 200s > GRACE）：无独立收口证据 ⇒ unknown（R1-3 反转，fail-closed）。
    // 〔旧期望引文（旧口径：超窗/缺席 ⇒ succeeded；R1-3 反转为 unknown（fail-closed））〕
    //   旧断言原文：`expect(aged).toMatchObject({ ok: true, status: 'succeeded',
    //   decision: expect.stringContaining('kernel idle') })`
    hoisted.getSession.mockImplementation(async (_agentId: string, id: string) =>
      id === CHAIN.greatCherry ? agentRow(CHAIN.greatCherry, CHAIN.grandCherry, 200_000) : null
    )
    const aged = await mod.getGovernanceChildStatus(CHAIN.greatCherry, CHAIN.mainCherry)
    expect(aged).toMatchObject({ ok: true, status: 'unknown' })
    expect(aged.status).not.toBe('succeeded')
    expect(hits.msgHits(CHAIN.grandKernel)).toBe(1) // 两次查询共享 15s TTL 缓存（恰 1 次真实拉取）
  })

  it('A5 对抗性错位（核事件乱序/迟到）：曾孙真完成（busy 空 + 协调器无观测）但孙 part 仍 running + 曾孙行超 GRACE ⇒ 系统口径 running（父 part 权威压过宽限窗到期；非假终态即合格）', async () => {
    // 错位构造：kernel 事件乱序——曾孙 runner 已结束（busy 不含）且无人观测其完成（协调器无
    // 终态记录），但孙的 task part state 更新迟到仍停留 running。曾孙行刻意置陈旧（200s）：
    // 若守卫误把「part 命中」也走宽限窗判定，陈旧侧会翻旧口径 succeeded（假终态）⇒ 此处必红。
    await setupChain({ [CHAIN.greatCherry]: agentRow(CHAIN.greatCherry, CHAIN.grandCherry, 200_000) })
    installNestFetchRouter({
      messagesBySession: {
        [CHAIN.grandKernel]: () => jsonResponse(grandBody()) // call_gg1 running（迟到未更新）
      }
    })
    const r = await mod.getGovernanceChildStatus(CHAIN.greatCherry, CHAIN.mainCherry)
    // 口径锚：part 命中即父权威（running）——非终态 ⇒ 不产生假终态（波普尔合格判据）。
    // 边界登记（变更档 §二）：若 kernel 永不更新该 part，本路径收口延迟直至 part 前进
    //（15s TTL 缓存逐拍拾取更新）——「延迟收口」风险而非「假终态」风险。
    expect(r).toMatchObject({ ok: true, status: 'running', decision: DECISION.guardRunning })
    expect(r.status).not.toBe('succeeded')
    expect(r.status).not.toBe('failed')
  })

  it.fails('N1 恒真防护（反事实）：孙 part completed ⇒ 曾孙断言 running 必红（深层收口能力保留 + 区分力证明）', async () => {
    await setupChain()
    installNestFetchRouter({
      messagesBySession: {
        [CHAIN.grandKernel]: () => jsonResponse(grandBody({ runningStatus: 'completed' }))
      }
    })
    const r = await mod.getGovernanceChildStatus(CHAIN.greatCherry, CHAIN.mainCherry)
    expect(r).toMatchObject({ ok: true, status: 'running' }) // 实际 succeeded ⇒ AssertionError（期望红）
  })
})

// =====================================================================
// A3 + N2：D-2 深链快照——孙会话自身作为被查看对象的 tool part 状态保真
//（全链：路由器喂 kernel JSON → 真实 fetchKernelSessionMessages 投影 → 真实映射）
// =====================================================================
describe('F20 批3b D-2 多层链：孙会话快照 tool part 状态保真（真实投影链）', () => {
  /** 取指定 toolId 的 tool block（消费方形态 AgentPersistedMessage = {message, blocks}）。 */
  function toolBlockBy(
    result: ReturnType<Mod['kernelMessagesToPersisted']>,
    toolId: string
  ): Record<string, any> {
    const blocks = result.flatMap((p) => p.blocks as Array<Record<string, any>>)
    const tool = blocks.find((b) => b.type === 'tool' && b.toolId === toolId)
    expect(tool).toBeDefined()
    return tool!
  }

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('A3 深链快照：completed 委派块终态不变 + running 委派块非终态保真 + 尾回合 processing + 投影链内 metadata 透传', async () => {
    const mod = await loadModule()
    installNestFetchRouter({
      messagesBySession: { [CHAIN.grandKernel]: () => jsonResponse(grandBody()) }
    })
    // 全链第一段：真实投影（kernel JSON → KernelMessageRecord）
    const records = await mod.fetchKernelSessionMessages(CHAIN.grandKernel)
    expect(records).toHaveLength(4) // 4 条消息（倒序转正序）
    expect(records.map((r) => r.type)).toEqual(['user', 'assistant', 'user', 'assistant'])
    // 批3 metadata 透传在链内保真（transitively 复钉：守卫映射键经真实投影可用）
    const gg0 = records[1]!.orderedParts?.find((p) => p.kind === 'tool')
    expect(gg0).toBeDefined()
    expect((gg0 as { metadata?: { sessionId?: unknown } }).metadata?.sessionId).toBe(CHAIN.greatDoneKernel)
    // 全链第二段：真实映射（lastTurnInFlight = 孙自身在飞——GetHistory busy 探针同语义）
    const persisted = mod.kernelMessagesToPersisted(records, 'eureka', CHAIN.grandCherry, {
      lastTurnInFlight: true
    })
    // 回合级（:2521 契约：user 记录亦产出条目，assistant 在两条 user 间合并）：
    // [user, assistant 回合1, user, assistant 尾回合]——历史回合 success / 尾回合 processing（在飞）
    expect(persisted).toHaveLength(4)
    expect(persisted.map((p) => (p.message as { role?: string }).role)).toEqual([
      'user',
      'assistant',
      'user',
      'assistant'
    ])
    expect((persisted[1]!.message as { status?: string }).status).toBe('success')
    expect((persisted[3]!.message as { status?: string }).status).toBe('processing')
    // 块级（D-2 核断言）：completed 委派 ⇒ 终态不变（区分力锚）；running 委派 ⇒ 非终态保真
    const doneBlock = toolBlockBy(persisted, 'call_gg0')
    expect(doneBlock.status).toBe('success')
    expect(doneBlock.metadata?.rawMcpToolResponse?.status).toBe('done')
    const runningBlock = toolBlockBy(persisted, 'call_gg1')
    expect(runningBlock.status).toBe('processing')
    expect(runningBlock.metadata?.rawMcpToolResponse?.status).toBe('running')
  })

  it.fails('N2 恒真防护（反事实）：running 位置改 completed ⇒ 断言 processing 必红（区分力证明）', async () => {
    const mod = await loadModule()
    installNestFetchRouter({
      messagesBySession: { [CHAIN.grandKernel]: () => jsonResponse(grandBody({ runningStatus: 'completed' })) }
    })
    const records = await mod.fetchKernelSessionMessages(CHAIN.grandKernel)
    const persisted = mod.kernelMessagesToPersisted(records, 'eureka', CHAIN.grandCherry, {
      lastTurnInFlight: true
    })
    const block = toolBlockBy(persisted, 'call_gg1')
    expect(block.status).toBe('processing') // 实际 success ⇒ AssertionError（期望红）
  })
})
