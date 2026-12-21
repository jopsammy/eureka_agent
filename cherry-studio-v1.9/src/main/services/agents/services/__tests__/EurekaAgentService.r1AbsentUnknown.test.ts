// R1-3（2026-10-23，W1-β / G1 状态真相组叶）：主进程「缺席」→ unknown（fail-closed）。
//
// 变更依据：.trae/documents/20261023_模块0_R1状态真相批.md §2.1 R1-3 / §2.4；
// 契约：test_reports/f27/v10_3_contract/m13/contract.md §4 C1（状态真相：出生不完成、
// completed 先有 running/busy 证据、unknown 一等终态）；§6 R-CAP-C1-02。
//
// 红主断言（修前红）：`settleTaskChildFromKernelTruth` :4152 在
//   治理真无记录（data.ok===false）+ 核 busy 表不含 + 父侧权威守卫返回 null
//   （超宽限窗 / agents.db 行缺失 ⇒ 无独立收口证据）
// 时 fall-through `{ ok:true, status:'succeeded' }` ⇒ 缺席被洗成成功（假收口）。
// 修后：无独立证据 ⇒ `{ ok:true, status:'unknown' }`（有证据的结论，fail-closed）。
//
// 合法完成路径反事实锚（不得回归）：父 task part completed ⇒ succeeded；busy 含 ⇒ running；
// 出生宽限窗内无父 part ⇒ running（非终态，防假 idle 误收口）。
//
// 观测面：真实入口 `getGovernanceChildStatus`（fetch 路由器隔离 I/O 并计数：
// governance / busy / parent messages 三端点）。未匹配 URL 一律抛错（防静默假绿）。
// mock 面与 f20b3/f19e2 同范式：SessionService / OpenCodeKernelManager / apiServer utils
// 钉替身 + `vi.resetModules` 每用例隔离模块单例（父消息 TTL 缓存 / inflight / 负缓存）。
// 窗口常量：GRACE=180s 本体；边距 >> 时钟抖动（新鲜 = 出生 10s 前；陈旧 = 200s 前）。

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

/** 每用例独立模块实例（resetModules）：父消息 TTL 缓存 / inflight / 负缓存单例隔离。 */
async function loadModule(): Promise<Mod> {
  vi.resetModules()
  const mod = await import('../EurekaAgentService')
  const { resetBeforeFirstPromptHandlers } = await import('../../../idepanel/sessionBaseline')
  resetBeforeFirstPromptHandlers()
  return mod
}

const jsonResponse = (body: unknown, status = 200): Response =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })

/** 父会话核消息投影端点响应体（倒序；含 task tool part，metadata.sessionId = 子核 id）。 */
const parentMessagesBody = (partStatus: string | null): { data: unknown[] } => ({
  data:
    partStatus === null
      ? []
      : [
          {
            id: 'msg_r1_parent_1',
            type: 'assistant',
            time: { created: 2000 },
            model: { id: 'mock-model' },
            content: [
              {
                type: 'tool',
                id: 'call_r1',
                name: 'task',
                state: { status: partStatus },
                metadata: { sessionId: CHILD_KERNEL, parentSessionId: PARENT_KERNEL }
              }
            ]
          }
        ]
})

const CHILD_CHERRY = 'cherry-r1-absent'
const CHILD_KERNEL = 'ses_r1_absent'
const PARENT_CHERRY = 'cherry-r1-parent'
const PARENT_KERNEL = 'ses_r1_parent'
const MAIN_CHERRY = 'r1-main'

interface FetchRoutes {
  governance?: () => Response
  busy?: () => Response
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

/** agents.db 子行（权威父源）：parent_session_id（父 Cherry id）+ created_at（宽限窗锚点）。 */
const childRow = (birthAgeMs: number, parentCherryId: string | null = PARENT_CHERRY) =>
  ({
    id: CHILD_CHERRY,
    agent_id: 'eureka',
    parent_session_id: parentCherryId,
    created_at: new Date(Date.now() - birthAgeMs).toISOString(),
    updated_at: new Date(Date.now() - birthAgeMs).toISOString()
  }) as never

describe('R1-3：task 类子会话缺席 ⇒ unknown（fail-closed，不默认 succeeded）', () => {
  let mod: Mod

  /** 森林登记 + 映射（子/父）；agents.db 行由各用例自设（默认结构性缺席：null 行）。 */
  async function setupFixture(): Promise<void> {
    mod.sessionRelay.register('kern_r1_main', MAIN_CHERRY, 'eureka')
    mod.sessionRelay.registerChildRelay(CHILD_KERNEL, CHILD_CHERRY, 'eureka', MAIN_CHERRY)
    hoisted.getKernelSessionMapping.mockImplementation(async (id: string) => {
      if (id === CHILD_CHERRY) return { agentId: 'eureka', agentSessionId: CHILD_KERNEL }
      if (id === PARENT_CHERRY) return { agentId: 'eureka', agentSessionId: PARENT_KERNEL }
      return undefined
    })
  }

  beforeEach(async () => {
    hoisted.getKernelSessionMapping.mockReset()
    hoisted.getSession.mockReset().mockResolvedValue(null)
    mod = await loadModule()
    await setupFixture()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('R1-C1-A3-01a 缺席→unknown：治理真无记录 + busy 不含 + agents.db 行缺失（无父映射/无父 part）⇒ ok:true unknown（不得 succeeded）', async () => {
    const hits = installFetchRouter({ busy: () => jsonResponse({ data: ['ses_other_busy'] }) })
    const r = await mod.getGovernanceChildStatus(CHILD_CHERRY, MAIN_CHERRY)
    // 红锚（修前）：:4152 fall-through `{ok:true,status:'succeeded',decision:'…kernel idle'}` ⇒ 期望红
    expect(r).toMatchObject({ ok: true, status: 'unknown' })
    expect(r.status).not.toBe('succeeded')
    // 器械自检：两腿观测动作确实发生（治理反查 1 + 核 busy 表 ≥1）
    expect(hits.governanceHits()).toBe(1)
    expect(hits.busyHits()).toBeGreaterThanOrEqual(1)
  })

  it('R1-C1-A3-01b 缺席→unknown：父锚在场但超宽限窗 + 父侧无 task part ⇒ ok:true unknown（不得 succeeded）', async () => {
    hoisted.getSession.mockResolvedValue(childRow(200_000))
    const hits = installFetchRouter({
      busy: () => jsonResponse({ data: [] }),
      messages: () => jsonResponse({ data: [] })
    })
    const r = await mod.getGovernanceChildStatus(CHILD_CHERRY, MAIN_CHERRY)
    expect(r).toMatchObject({ ok: true, status: 'unknown' })
    // 器械自检：父消息端点确实被反查（观测动作发生性，非「未观测即判定」）
    expect(hits.messageHits()).toBeGreaterThanOrEqual(1)
  })

  it('R1-C1-A3-05 负例：无独立证据 ⇒ not succeeded 且 not failed（unknown 不得折叠为终态成功/失败）', async () => {
    installFetchRouter({ busy: () => jsonResponse({ data: [] }) })
    const r = await mod.getGovernanceChildStatus(CHILD_CHERRY, MAIN_CHERRY)
    expect(r.status).not.toBe('succeeded')
    expect(r.status).not.toBe('failed')
    expect(r).toMatchObject({ ok: true, status: 'unknown' })
  })

  it('R1-C1-A3-02 合法路径保留：父 task part completed ⇒ succeeded（父侧独立证据）', async () => {
    hoisted.getSession.mockResolvedValue(childRow(10_000))
    const hits = installFetchRouter({ messages: () => jsonResponse(parentMessagesBody('completed')) })
    const r = await mod.getGovernanceChildStatus(CHILD_CHERRY, MAIN_CHERRY)
    expect(r).toMatchObject({ ok: true, status: 'succeeded' })
    expect(hits.messageHits()).toBe(1)
  })

  it('R1-C1-A3-03 合法路径保留：busy 表含 ⇒ running（真实核观测，父端点零调用）', async () => {
    const hits = installFetchRouter({ busy: () => jsonResponse({ data: [CHILD_KERNEL] }) })
    const r = await mod.getGovernanceChildStatus(CHILD_CHERRY, MAIN_CHERRY)
    expect(r).toMatchObject({ ok: true, status: 'running' })
    expect(hits.messageHits()).toBe(0)
  })

  it('R1-C1-A3-04 宽限窗：出生 < GRACE 且无父 part ⇒ running（不回归）', async () => {
    hoisted.getSession.mockResolvedValue(childRow(10_000))
    installFetchRouter({ busy: () => jsonResponse({ data: [] }), messages: () => jsonResponse({ data: [] }) })
    const r = await mod.getGovernanceChildStatus(CHILD_CHERRY, MAIN_CHERRY)
    expect(r).toMatchObject({ ok: true, status: 'running' })
  })

  it.fails(
    'R1-C1-A3-N1 恒真防护（反事实）：父 part completed ⇒ 断言 unknown 必红（判据区分力证明）',
    async () => {
      hoisted.getSession.mockResolvedValue(childRow(10_000))
      installFetchRouter({ messages: () => jsonResponse(parentMessagesBody('completed')) })
      const r = await mod.getGovernanceChildStatus(CHILD_CHERRY, MAIN_CHERRY)
      expect(r).toMatchObject({ ok: true, status: 'unknown' }) // 实际 succeeded ⇒ AssertionError（期望红）
    }
  )
})
