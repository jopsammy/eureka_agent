// A-1【T9-B.2 止血】GetHistory 三值信封——main 侧出口契约测试（test_design §一 A-1，观测面②）。
//
// 变更档：.trae/documents/20260927_模块0_E3会话召回止血三值.md。
//
// 三值契约（消费方 = AgentMessageDataSource.fetchMessages）：
//   { status:'ok', messages:[...] }                    —— 正常 REPLACE
//   { status:'confirmed-empty', messages:[] }          —— 核可达且确证无消息，允许 REPLACE 清空
//   { status:'unavailable', messages:[], reason }      —— 取不到；reason ∈
//        { mapping-missing, kernel-unreachable, fetch-error, ipc-error }
//
// 手法库：#5（schema 生成 mock——核 HTTP 响应体由桥投影实帧机械派生，
//   见 fixtures/getHistory/derive_fixtures.mjs + kernel_bridge_records_round1.json；
//   空数组 / HTTP 500 为 schema 合法最小形态）+ #7（变因对照：修前跑同套件录红侧）。
// 窗口常量：无时间窗——fetch 为即时 resolve/reject 桩，envelope 构造为同步链。
//   注释依据：「本案例无窗口常量，依据 = 同步构造链 + 即时 mock」。
// mock 面（saveAllOrder.test.ts 同款先例）：SessionService / OpenCodeKernelManager /
//   apiServer/utils 钉替身；全局 fetch 钉桩（fetchKernelSessionMessages 经桥 HTTP）。
//
// 红形态注明（GN-004 O-4）：修前 getAgentSessionHistoryEnvelope 不存在，
//   本套件红 = 「断言目标缺席」（A-2「Cannot find module」合法先例同族），
//   非断言失败；行为面红由 renderer thunk 套件 T3/T4/T5 承担（见 a1_three_value_red.md）。

// 注：tests/main.setup.ts 全局 mock 了 node:fs/node:path（readFileSync 返回 undefined），
// fixture 一律经 vite JSON import 加载，不走 fs。
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  getKernelSessionMapping: vi.fn(),
  // E23（2026-09-29）两态分离判据：「行存在 + 映射指针空」时查本地 session_messages
  // 存在性——无行 = 新会话（confirmed-empty），有行 = 曾有对话但映射丢（mapping-missing）。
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

import fixtureBody from './fixtures/getHistory/kernel_bridge_records_round1.json'

const jsonResponse = (body: unknown, status = 200): Response =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })

type EnvelopeModule = typeof import('../EurekaAgentService')

async function loadEnvelopeFn(): Promise<EnvelopeModule['getAgentSessionHistoryEnvelope']> {
  const mod = (await import('../EurekaAgentService')) as EnvelopeModule
  return mod.getAgentSessionHistoryEnvelope
}

describe('A-1 GetHistory 三值信封（main 出口契约）', () => {
  beforeEach(() => {
    hoisted.getKernelSessionMapping.mockReset()
    hoisted.hasLocalSessionMessages.mockReset()
  })

  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('A-1a 映射缺失（无映射行）→ unavailable / mapping-missing，且不发 fetch', async () => {
    const fn = await loadEnvelopeFn()
    // 修前红形态：getAgentSessionHistoryEnvelope 缺席（O-4：断言目标缺席，非断言失败）
    expect(typeof fn, 'getAgentSessionHistoryEnvelope 导出缺席').toBe('function')

    hoisted.getKernelSessionMapping.mockResolvedValue(null)
    const fetchStub = vi.fn()
    vi.stubGlobal('fetch', fetchStub)

    const envelope = await fn('ses_t9b2_no_mapping')
    expect(envelope).toEqual({ status: 'unavailable', messages: [], reason: 'mapping-missing' })
    expect(fetchStub).not.toHaveBeenCalled()
    // E23：无行 = 真丢失，两态分离判据（本地消息存在性）不参与此分支——短路不查库。
    expect(hoisted.hasLocalSessionMessages).not.toHaveBeenCalled()
  })

  // ---- E23（2026-09-29）两态分离：「行存在 + 映射指针空」不再一律 mapping-missing ----
  // 背景：新会话首轮打开（映射回写发生在首回合之后）命中「行存在 + agent_session_id
  // 空」形态，修前误并 mapping-missing → 误显「会话映射缺失」banner。
  // 分离判据 = 本地 session_messages 存在性（persistExchange 逐回合写入）：
  //   无行 → 新会话（核会话尚未诞生）→ confirmed-empty；
  //   有行 → 曾有对话但映射丢 → 维持 mapping-missing（真丢失）。
  // 变更档：.trae/documents/20260929_模块0_E23新建会话误报两态分离.md

  it('E23 新会话：行存在 + agentSessionId 空 + 本地无消息 → confirmed-empty（不置 unavailable，不发核 fetch）', async () => {
    const fn = await loadEnvelopeFn()

    hoisted.getKernelSessionMapping.mockResolvedValue({ agentId: 'eureka', agentSessionId: '' })
    hoisted.hasLocalSessionMessages.mockResolvedValue(false)
    const fetchStub = vi.fn()
    vi.stubGlobal('fetch', fetchStub)

    const envelope = await fn('ses_t9n_e23_brand_new')
    // 修前红：此处实际返回 { status:'unavailable', reason:'mapping-missing' }
    expect(envelope).toEqual({ status: 'confirmed-empty', messages: [] })
    expect(fetchStub).not.toHaveBeenCalled()
  })

  it('E23 反例锚：行存在 + agentSessionId 空 + 本地有历史 → 仍 unavailable / mapping-missing（有历史但映射真丢 ≠ confirmed-empty）', async () => {
    const fn = await loadEnvelopeFn()

    hoisted.getKernelSessionMapping.mockResolvedValue({ agentId: 'eureka', agentSessionId: '' })
    hoisted.hasLocalSessionMessages.mockResolvedValue(true)
    vi.stubGlobal('fetch', vi.fn())

    const envelope = await fn('ses_t9n_e23_history_mapping_lost')
    expect(envelope).toEqual({ status: 'unavailable', messages: [], reason: 'mapping-missing' })
  })

  it('A-1a 映射行缺 agentSessionId 且本地有历史（真丢失形态）→ unavailable / mapping-missing', async () => {
    const fn = await loadEnvelopeFn()
    expect(typeof fn).toBe('function')

    // E23 同步：修前此形态无条件 mapping-missing；两态分离后「行存在 + 指针空」需
    // 本地有历史才维持真丢失语义（新会话形态已由 E23 用例分出）。
    hoisted.getKernelSessionMapping.mockResolvedValue({ agentId: 'eureka', agentSessionId: '' })
    hoisted.hasLocalSessionMessages.mockResolvedValue(true)
    vi.stubGlobal('fetch', vi.fn())

    const envelope = await fn('ses_t9b2_empty_mapping')
    expect(envelope).toEqual({ status: 'unavailable', messages: [], reason: 'mapping-missing' })
  })

  it('A-1b 核不可达（fetch 网络层 reject）→ unavailable / kernel-unreachable', async () => {
    const fn = await loadEnvelopeFn()
    expect(typeof fn).toBe('function')

    hoisted.getKernelSessionMapping.mockResolvedValue({ agentId: 'eureka', agentSessionId: 'ses_kernel_x' })
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('connect ECONNREFUSED 127.0.0.1:8770')))

    const envelope = await fn('ses_t9b2_kernel_down')
    expect(envelope).toEqual({ status: 'unavailable', messages: [], reason: 'kernel-unreachable' })
  })

  it('A-1b 桥/核 HTTP 非 2xx（500）→ unavailable / fetch-error', async () => {
    const fn = await loadEnvelopeFn()
    expect(typeof fn).toBe('function')

    hoisted.getKernelSessionMapping.mockResolvedValue({ agentId: 'eureka', agentSessionId: 'ses_kernel_x' })
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(jsonResponse({ error: 'internal' }, 500)))

    const envelope = await fn('ses_t9b2_http_500')
    expect(envelope).toEqual({ status: 'unavailable', messages: [], reason: 'fetch-error' })
  })

  // A-1d（历史不加载根因）：agents.db.sessions.agent_session_id 是跨重启存活的死指针，
  // 指向内核已不存在的会话 ⇒ 桥 GET /message 回 HTTP 404。404 ≠ 500/网络错误：
  // 语义 = 核会话已不存在（session-gone），须与 fetch-error 分开，供渲染侧区分可重试性。
  it('A-1d 映射在 + 核 HTTP 404（核会话已不存在）→ unavailable / session-gone', async () => {
    const fn = await loadEnvelopeFn()
    expect(typeof fn).toBe('function')

    hoisted.getKernelSessionMapping.mockResolvedValue({ agentId: 'eureka', agentSessionId: 'ses_kernel_gone' })
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(jsonResponse({ error: 'not found' }, 404)))

    const envelope = await fn('ses_t9b2_session_gone')
    // 修前红：404 与 500 混同，实际返回 reason:'fetch-error'
    expect(envelope).toEqual({ status: 'unavailable', messages: [], reason: 'session-gone' })
  })

  // A-1e（真机 2026-11-28）：桥把内核「会话不存在」的 404 包装成 **502**（KernelConnectionError），
  // body 携带 `EUREKA_SESSION_NOT_FOUND` / `HTTP 404`。只认 HTTP 404 会漏掉真机死指针形态。
  it('A-1e 映射在 + 桥 502 包装核 404（EUREKA_SESSION_NOT_FOUND）→ unavailable / session-gone', async () => {
    const fn = await loadEnvelopeFn()
    expect(typeof fn).toBe('function')

    hoisted.getKernelSessionMapping.mockResolvedValue({ agentId: 'eureka', agentSessionId: 'ses_kernel_gone' })
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        jsonResponse(
          {
            error: {
              name: 'KernelConnectionError',
              message: '核返回错误状态 GET /api/session/ses_kernel_gone/message: HTTP 404 {"code":"EUREKA_SESSION_NOT_FOUND"}'
            }
          },
          502
        )
      )
    )

    const envelope = await fn('ses_t9b2_session_gone_502')
    // 修前红：502 归 fetch-error（真机实测即此形态）
    expect(envelope).toEqual({ status: 'unavailable', messages: [], reason: 'session-gone' })
  })

  it('A-1c 映射在 + 核 200 空数组 → confirmed-empty（允许下游清空的唯一形态）', async () => {
    const fn = await loadEnvelopeFn()
    expect(typeof fn).toBe('function')

    hoisted.getKernelSessionMapping.mockResolvedValue({ agentId: 'eureka', agentSessionId: 'ses_kernel_x' })
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(jsonResponse({ data: [] })))

    const envelope = await fn('ses_t9b2_confirmed_empty')
    expect(envelope).toEqual({ status: 'confirmed-empty', messages: [] })
  })

  it('ok：映射在 + 核 200 实帧派生记录 → status ok + AgentPersistedMessage 消费方契约形态', async () => {
    const fn = await loadEnvelopeFn()
    expect(typeof fn).toBe('function')

    hoisted.getKernelSessionMapping.mockResolvedValue({ agentId: 'eureka', agentSessionId: 'ses_kernel_x' })
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(jsonResponse(fixtureBody)))

    const envelope = await fn('ses_t9b2_ok')
    expect(envelope.status).toBe('ok')
    expect(envelope.reason).toBeUndefined()
    expect(Array.isArray(envelope.messages)).toBe(true)
    expect(envelope.messages.length).toBeGreaterThan(0)
    // 消费方契约（AgentPersistedMessage = { message, blocks }），钉字段存在性而非实现细节
    for (const persisted of envelope.messages) {
      expect(typeof persisted.message.id).toBe('string')
      expect(persisted.message.topicId).toBe('agent-session:ses_t9b2_ok')
      expect(Array.isArray(persisted.blocks)).toBe(true)
    }
  })

  // ---- F-5（2026-10-07，B6-3d-B）confirmed-empty 保守化 --------------------------------
  // 依据：B6-3c §二-2.5/§五-4（agent 会话 memory-only ⇒「无本地消息」对活跃交换恒真，
  // E23 分支把活跃会话误判 brand-new）+ B6-3b §2.3-1（点击后 0.8s confirmed-empty
  // REPLACE 清 3 块 ⇒ 停止面空转）。变更档 20261007_模块0_F20B63d主进程修复.md §2.1。
  // 红先证：F-5a/F-5b 对未改代码红（返回 confirmed-empty）；F-5c = 反向护栏
  //（真新会话语义零回归，红绿同态）。

  it('F-5a relay 节点在场（本会话已创建核会话，映射指针跨进程回写竞态窗）⇒ withheld unavailable/mapping-missing，不发核 message fetch', async () => {
    const mod = (await import('../EurekaAgentService')) as EnvelopeModule
    // register 先于 fetch stub（relay 注册触发后台 SSE 建连，属环境噪声非本判据观测面）
    mod.sessionRelay.register('ses_f5_kernel_1', 'ses_f5_active_1', 'eureka')
    hoisted.getKernelSessionMapping.mockResolvedValue({ agentId: 'eureka', agentSessionId: '' })
    hoisted.hasLocalSessionMessages.mockResolvedValue(false)
    const fetchStub = vi.fn()
    vi.stubGlobal('fetch', fetchStub)

    const envelope = await mod.getAgentSessionHistoryEnvelope('ses_f5_active_1')
    // 修前红：{ status: 'confirmed-empty' }（允许 REPLACE 清活跃 store——B6-3b 主进程源头）
    expect(envelope).toEqual({ status: 'unavailable', messages: [], reason: 'mapping-missing' })
    const messageFetches = fetchStub.mock.calls.filter(([u]) => String(u).includes('/message')).length
    expect(messageFetches).toBe(0)
  })

  it('F-5b 委派后代在场（森林子树，父 relay 条目已注销形态）⇒ 同样 withheld', async () => {
    const mod = (await import('../EurekaAgentService')) as EnvelopeModule
    mod.sessionRelay.register('ses_f5_kernel_2', 'ses_f5_main_2', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_f5_child_k', 'ses_f5_child_c', 'eureka', 'ses_f5_main_2')
    // 隔离判据②：注销父 relay 条目（sessions 表移除；森林保留——unregisterByCherryId 不触森林）
    mod.sessionRelay.unregisterByCherryId('ses_f5_main_2')
    hoisted.getKernelSessionMapping.mockResolvedValue({ agentId: 'eureka', agentSessionId: '' })
    hoisted.hasLocalSessionMessages.mockResolvedValue(false)
    vi.stubGlobal('fetch', vi.fn())

    const envelope = await mod.getAgentSessionHistoryEnvelope('ses_f5_main_2')
    expect(envelope).toEqual({ status: 'unavailable', messages: [], reason: 'mapping-missing' })
  })

  it('F-5c 反向护栏：无任何主进程交换证据（真新会话）⇒ 仍 confirmed-empty（E23 语义零回归）', async () => {
    const fn = await loadEnvelopeFn()
    hoisted.getKernelSessionMapping.mockResolvedValue({ agentId: 'eureka', agentSessionId: '' })
    hoisted.hasLocalSessionMessages.mockResolvedValue(false)
    vi.stubGlobal('fetch', vi.fn())

    const envelope = await fn('ses_f5_brand_new_3')
    expect(envelope).toEqual({ status: 'confirmed-empty', messages: [] })
  })
})
