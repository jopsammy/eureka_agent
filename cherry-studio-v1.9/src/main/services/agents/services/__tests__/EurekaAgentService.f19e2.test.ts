// F19 E2 Task 3（2026-10-05）：task 类子会话（无治理提交）核态对账覆盖 —— 红先证 I8
//
// 变更文档：.trae/documents/20261005_模块0_F19E2滞留正在委派收敛.md
// 依据：f19 spec §四 E2.1 子因②（自愈反查不覆盖 task 类——`getGovernanceChildStatus`
//       治理真无记录 ⇒ 直接 NOT_FOUND ⇒ 渲染层 `!ok` return ⇒ 永不收口）+ §五.3
//       （自愈反查覆盖 task 类 = 非 F16 依赖可先行）。
//
// 红主断言（修前红，e2_r1_main_red.log）：治理事务真无记录（data.ok===false，OV-1 有证据
// 结论）的 task 子会话，修前 `getGovernanceChildStatus` 直接返回 NOT_FOUND ⇒ 渲染层
// 自愈反查永不收口 ⇒ task 委派块永久 WRITING（滞留「正在委派」病灶②）。
//
// 观测面：真实入口 `getGovernanceChildStatus`（fetch 路由器隔离 I/O）+ 核 busy 端点
// （`/api/session/status`，D-B6-F 驱动方无关真相）调用计数；参照通道：期望终态
// （succeeded/running/failed/fail-closed 四分支）。
// 窗口常量：纯求值（无时间窗）；反激约束用例为确定性计数断言。
//
// 消融开关（R2 缝）：EUREKA_TASK_CHILD_KERNEL_RECONCILE=off|0|false ⇒ 回 NOT_FOUND 旧语义
// （spec §7.3「回退……仅保留 T1」运行时落点；全局 env 红跑证据 = e2_r2_ablation_red.log）。

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  registerChildSession: vi.fn(),
  getKernelSessionMapping: vi.fn(),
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
    registerKernelMirrorSession: vi.fn()
  }
}))

type Mod = typeof import('../EurekaAgentService')

/** 每用例独立模块实例（env 在模块加载期求值——消融开关须随 load 注入）。 */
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

interface FetchRoutes {
  /** 治理事务反查：默认「真无记录」（data.ok===false = OV-1 有证据结论）。 */
  governance?: () => Response
  /** 核 busy 真相表（GET /api/session/status）。 */
  busy?: () => Response
}

function installFetchRouter(routes: FetchRoutes): { governanceHits: () => number; busyHits: () => number } {
  let governance = 0
  let busy = 0
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
    const url = String(input)
    if (/\/api\/governance\/child\/[^/]+\/status$/.test(url)) {
      governance += 1
      return routes.governance ? routes.governance() : jsonResponse({ data: { ok: false, message: '未找到子会话对应的上交记录' } })
    }
    if (/\/api\/session\/status$/.test(url)) {
      busy += 1
      return routes.busy ? routes.busy() : jsonResponse({ data: [] })
    }
    throw new Error(`unexpected fetch in test: ${url}`)
  })
  return { governanceHits: () => governance, busyHits: () => busy }
}

describe('F19 E2 子因②：task 类子会话（无治理提交）核态对账覆盖', () => {
  let mod: Mod

  beforeEach(async () => {
    hoisted.getKernelSessionMapping.mockReset().mockResolvedValue(undefined)
    mod = await loadModule()
    // 森林（§5.5 observe 闸门）：main(根) → cherry-task-1（task 委派块持有 cherry id）
    mod.sessionRelay.register('kern_main', 'main', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_task_1', 'cherry-task-1', 'eureka', 'main')
    // cherry→kernel 映射（F-A 解析链）：cherry-task-1 → ses_task_1
    hoisted.getKernelSessionMapping.mockResolvedValue({ agentSessionId: 'ses_task_1' })
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('task 类（治理真无记录）+ 核 busy 不含 ⇒ ok:true unknown（R1-3：无独立收口证据，fail-closed）', async () => {
    const hits = installFetchRouter({ busy: () => jsonResponse({ data: ['ses_other_running'] }) })
    const r = await mod.getGovernanceChildStatus('cherry-task-1', 'main')
    // 〔旧期望引文（旧口径：超窗/缺席 ⇒ succeeded；R1-3 反转为 unknown（fail-closed））〕
    //   旧断言原文：`expect(r).toMatchObject({ ok: true, status: 'succeeded',
    //   decision: expect.stringContaining('kernel idle') })`
    expect(r).toMatchObject({
      ok: true,
      status: 'unknown',
      decision: expect.stringContaining('unknown')
    })
    expect(r.status).not.toBe('succeeded')
    expect(hits.governanceHits()).toBe(1)
    expect(hits.busyHits()).toBe(1)
  })

  it('task 类 + 核 busy 含 ⇒ ok:true running（非终态——渲染层继续等，不收口）', async () => {
    installFetchRouter({ busy: () => jsonResponse({ data: ['ses_task_1'] }) })
    const r = await mod.getGovernanceChildStatus('cherry-task-1', 'main')
    expect(r).toMatchObject({ ok: true, status: 'running' })
  })

  it('协调器已知终态 failed(human_aborted) ⇒ 采信 ok:true failed（live 观测优先，含中止细分）', async () => {
    installFetchRouter({ busy: () => jsonResponse({ data: [] }) })
    vi.spyOn(mod.childSessionCoordinator, 'getStatus').mockReturnValue({
      childSessionId: 'ses_task_1',
      state: 'failed',
      reason: 'human_aborted'
    } as never)
    const r = await mod.getGovernanceChildStatus('cherry-task-1', 'main')
    expect(r).toMatchObject({ ok: true, status: 'failed', decision: expect.stringContaining('人类中止') })
  })

  it('核 busy 不可达/形状非法 ⇒ ok:false KERNEL_UNREACHABLE（无证据不虚构终态——fail-closed）', async () => {
    installFetchRouter({ busy: () => jsonResponse({ data: { not: 'a-string-list' } }) })
    const r = await mod.getGovernanceChildStatus('cherry-task-1', 'main')
    expect(r).toMatchObject({ ok: false, error: { code: 'KERNEL_UNREACHABLE' } })
  })

  it('可信门：cherry→kernel 映射缺失（busy 必不含）⇒ 不虚构 succeeded，维持 NOT_FOUND 旧语义', async () => {
    const hits = installFetchRouter({ busy: () => jsonResponse({ data: [] }) })
    hoisted.getKernelSessionMapping.mockResolvedValue(undefined)
    const r = await mod.getGovernanceChildStatus('cherry-unmapped', 'main')
    expect(r).toMatchObject({ ok: false, error: { code: 'NOT_FOUND' } })
    expect(hits.busyHits()).toBe(0) // 可信门在 busy 反查之前拒绝（无映射证据不进核真相分流）
  })

  it('R2 消融缝：EUREKA_TASK_CHILD_KERNEL_RECONCILE=off ⇒ 回 NOT_FOUND 旧语义（V2.2 承重）', async () => {
    const disabled = await loadModule({ EUREKA_TASK_CHILD_KERNEL_RECONCILE: 'off' })
    disabled.sessionRelay.register('kern_main', 'main', 'eureka')
    disabled.sessionRelay.registerChildRelay('ses_task_1', 'cherry-task-1', 'eureka', 'main')
    const hits = installFetchRouter({ busy: () => jsonResponse({ data: [] }) })
    const r = await disabled.getGovernanceChildStatus('cherry-task-1', 'main')
    expect(r).toMatchObject({ ok: false, error: { code: 'NOT_FOUND' } })
    expect(hits.busyHits()).toBe(0) // 分流被拆 ⇒ 核真相端点零调用（真实拆缝，非断言放松）
  })

  it('反激约束：连续 N=5 次反查 ⇒ busy 端点恰被调 5 次（每调用恰一次，无重试风暴）', async () => {
    const hits = installFetchRouter({ busy: () => jsonResponse({ data: [] }) })
    for (let i = 0; i < 5; i++) {
      await mod.getGovernanceChildStatus('cherry-task-1', 'main')
    }
    expect(hits.busyHits()).toBe(5)
    expect(hits.governanceHits()).toBe(5)
  })

  it('治理有记录路径零打扰：data.ok!==false ⇒ 不触核 busy 端点（分流只在真无记录时进入）', async () => {
    const hits = installFetchRouter({
      governance: () => jsonResponse({ data: { status: 'execution_succeeded' } })
    })
    const r = await mod.getGovernanceChildStatus('cherry-task-1', 'main')
    expect(r).toMatchObject({ ok: true, status: 'execution_succeeded' })
    expect(hits.busyHits()).toBe(0)
  })

  it('治理 STATUS_UNKNOWN（桥接答 unknown=无证据）⇒ 不进 task 分流（维持既有 fail-closed 语义）', async () => {
    const hits = installFetchRouter({
      governance: () => jsonResponse({ data: { status: 'unknown', message: 'no evidence' } })
    })
    const r = await mod.getGovernanceChildStatus('cherry-task-1', 'main')
    expect(r).toMatchObject({ ok: false, error: { code: 'STATUS_UNKNOWN' } })
    expect(hits.busyHits()).toBe(0)
  })
})
