// F20 批 3（2026-10-06）：E1 停止级联 + E2 子会话 abort 确认收敛 —— 红先证 I8 两跑制
//
// 变更文档：.trae/documents/20261005_模块0_F20E1E2停止链路修复.md
// 依据：f20 spec §四 E1/E2 + R1 证据（evidence/r1_segment_table.md / r1_fi_redfirst.md）
//       + evidence/e1e2_batch3_redfirst.md §〇-2（main 项目一律 pnpm.cmd exec vitest run）。
//
// 覆盖（A/B/C + S4 观测面；D = SessionMessageService.e1e2abort.test.ts 独立文件——
// vi.mock 面互斥：D 需 mock EurekaAgentService 默认导出，与本体测试不能同文件）：
//   A（E2-①）：stopGovernanceChild 未解析 id fail-close（零 POST + reason=no-mapping 落盘）
//              + ses_ 前缀直通回归钉定（FI-2 v2 形态）；
//   B（E2-②）：isGovernanceStopConfirmedState「已确证终态」语义（succeeded 竞态纳入；
//              human_aborted 到达形态 = failed 终态，修前已 true——口径登记见 redfirst §四）；
//   C（E1）  ：task 类子会话首停 unknown 的核真相腿回收（liveplan L-4）+ 级联面会话树全集
//              派生（registry 腿 + kernel 腿树外子会话 + busy 过滤 + 观测面落盘）。
//
// 两层验证口径（SubTask 2.8，防 F-B 假闭合）：核端 idle（真停）与事务 human_aborted（结算）
// 是两层独立断言——本文件 C 组以协调器状态（coordinator state）承载「核端 idle 确认」、
// 以桥应答形态（governance 端点结算 ok）承载「事务结算」，单测层分别断言，不互相顶替。
//
// 器械自检（I7 前置）：本文件断言全部锚定在可复算观测面（fetch 路由器调用计数 / 协调器
// 状态快照 / logger spy），无「恒真」判据；每条红先证判据的 RED 跑记录于
// evidence/e1e2_batch3_redfirst.md §二~§四（复算命令同文件）。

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

/** 每用例独立模块实例（resetModules）：全局单例 globalEventStream/childSessionCoordinator 隔离。 */
async function loadModule(): Promise<Mod> {
  vi.resetModules()
  const mod = await import('../EurekaAgentService')
  const { resetBeforeFirstPromptHandlers } = await import('../../../idepanel/sessionBaseline')
  resetBeforeFirstPromptHandlers()
  return mod
}

const jsonResponse = (body: unknown, status = 200): Response =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })

/** 轮询等待条件成立；窗口内不成立返回 false（窗口化判据，不抛超时悬挂）。 */
async function waitFor(cond: () => boolean, windowMs: number, stepMs = 10): Promise<boolean> {
  const deadline = Date.now() + windowMs
  while (Date.now() < deadline) {
    if (cond()) return true
    await new Promise((r) => setTimeout(r, stepMs))
  }
  return cond()
}

interface RouterState {
  governanceInterrupts: string[]
  sessionInterrupts: string[]
  governanceStatusFetches: number
  busyFetches: number
  kernelListFetches: number
}

/**
 * fetch 路由器（器械替身）：治理中断 / 会话流中断 / 治理状态反查 / 核 busy 表 / 核全量列表
 * 五观测面计数 + 可注入应答。未匹配 URL 一律抛错（防静默假绿）。
 */
function installFetchRouter(routes: {
  governanceInterrupt?: (url: string) => Response
  sessionInterrupt?: (url: string) => Response
  governanceStatus?: (url: string) => Response
  busy?: () => Response
  kernelSessions?: () => Response
}): RouterState {
  const state: RouterState = {
    governanceInterrupts: [],
    sessionInterrupts: [],
    governanceStatusFetches: 0,
    busyFetches: 0,
    kernelListFetches: 0
  }
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    const url = String(input)
    if (/\/api\/governance\/child\/[^/]+\/interrupt$/.test(url) && init?.method === 'POST') {
      state.governanceInterrupts.push(url)
      return routes.governanceInterrupt ? routes.governanceInterrupt(url) : jsonResponse({ data: { ok: true, status: 'stopping' } })
    }
    if (/\/api\/session\/[^/]+\/interrupt$/.test(url) && init?.method === 'POST') {
      state.sessionInterrupts.push(url)
      return routes.sessionInterrupt ? routes.sessionInterrupt(url) : jsonResponse({ data: { ok: true } })
    }
    if (/\/api\/governance\/child\/[^/]+\/status$/.test(url)) {
      state.governanceStatusFetches += 1
      return routes.governanceStatus ? routes.governanceStatus(url) : jsonResponse({ data: { ok: false, message: '未找到子会话对应的上交记录' } })
    }
    // R15 W1-E3：停止确认 fresh 读拼 `?fresh=1`（add-only），器械匹配同时覆盖两种形态。
    if (/\/api\/session\/status(?:\?|$)/.test(url)) {
      state.busyFetches += 1
      return routes.busy ? routes.busy() : jsonResponse({ data: [] })
    }
    // R17 K-fix（2026-10-12）：核列表 URL 版本无关匹配——旧路由 `/session`（含 `?limit=`
    // 降级）与 v2 `/api/session?limit=[&cursor=]`（K 分页主路）同为核全量列表源。
    if (/127\.0\.0\.1:4096\/(?:api\/)?session(?:\?|$)/.test(url)) {
      state.kernelListFetches += 1
      return routes.kernelSessions ? routes.kernelSessions() : jsonResponse({ data: [] })
    }
    throw new Error(`unexpected fetch in test: ${url}`)
  })
  return state
}

describe('A / E2-① stopGovernanceChild 未解析 id fail-close（P0-3 阶段 2 翻转）', () => {
  let mod: Mod

  beforeEach(async () => {
    hoisted.getKernelSessionMapping.mockReset().mockResolvedValue(undefined)
    mod = await loadModule()
  })
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('未解析 Cherry id（非 ses_ 前缀且映射缺失）⇒ 零 POST + reason=no-mapping 落盘 + 返回非确认状态', async () => {
    const router = installFetchRouter({})
    const { loggerService } = await import('@logger')
    const errSpy = vi.spyOn(loggerService, 'error')

    const final = await mod.stopGovernanceChild('session_f20_fake_no_mapping')

    // 红主断言（修前红，redfirst §二 A-RED）：现行透传会把未解析 id 打到桥治理端点
    //（timing.test.ts:581-601 在 pnpm exec 下绿为旁证）——零 POST 是翻转后语义。
    expect(router.governanceInterrupts).toEqual([])
    expect(router.sessionInterrupts).toEqual([])
    expect(final).toMatchObject({ childSessionId: 'session_f20_fake_no_mapping', state: 'unknown' })
    const refusal = errSpy.mock.calls.find((c) => String(c[0]).includes('fail-close'))
    expect(refusal).toBeTruthy()
    expect((refusal?.[1] as { reason?: string })?.reason).toBe('no-mapping')
  })

  it('ses_ 前缀核 id 直通回归钉定（无映射也发治理中断——FI-2 v2 形态不变）', async () => {
    const router = installFetchRouter({
      governanceStatus: () => jsonResponse({ data: { status: 'failed', execution: {} } })
    })

    await mod.childSessionCoordinator.start('ses_direct_kernel')
    const final = await mod.stopGovernanceChild('ses_direct_kernel')

    expect(router.governanceInterrupts.some((u) => u.includes('ses_direct_kernel'))).toBe(true)
    expect(final).toMatchObject({ state: 'failed', reason: 'human_aborted' })
  })
})

describe('B / E2-② isGovernanceStopConfirmedState「已确证终态」', () => {
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('succeeded 终态（自然完成与停止点击竞态）⇒ 确认（修前 ok=false 误报停止失败——B-RED）', async () => {
    const mod = await loadModule()
    // 红主断言（修前红，redfirst §四 B-RED）：修前 IPC ok 表达式 state==='failed' 对
    // succeeded 终态返回 false ⇒ 用户在子会话自然完成的瞬间点停止会收到「停止失败」误报。
    expect(mod.isGovernanceStopConfirmedState('succeeded')).toBe(true)
  })

  it('failed 终态（含 human_aborted 到达形态）⇒ 确认；unknown/idle/stopping ⇒ 非确认', async () => {
    const mod = await loadModule()
    // human_aborted 结算在 IPC 层到达形态 = {state:'failed', reason:'human_aborted'}
    //（协调器停止确认闭环的唯一产出）——修前 state==='failed' 对它已为 true；
    // 口径登记见 redfirst §四（spec「漏 human_aborted」前提不成立）。
    expect(mod.isGovernanceStopConfirmedState('failed')).toBe(true)
    expect(mod.isGovernanceStopConfirmedState('unknown')).toBe(false)
    expect(mod.isGovernanceStopConfirmedState('idle')).toBe(false)
    expect(mod.isGovernanceStopConfirmedState('stopping')).toBe(false)
    expect(mod.isGovernanceStopConfirmedState('running')).toBe(false)
  })
})

describe('C / E1 停止级联（会话树全集派生 + 核真相腿回收）', () => {
  let mod: Mod

  beforeEach(async () => {
    hoisted.getKernelSessionMapping.mockReset().mockResolvedValue(undefined)
    mod = await loadModule()
  })
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('task 类子会话（治理真无记录）首停 unknown ⇒ 核真相腿回收为 failed(human_aborted)（L-4，修前红）', async () => {
    // 森林：main ← cherry-task-1（核 ses_task_1）
    mod.sessionRelay.register('ses_main_l4', 'main-l4', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_task_1', 'cherry-task-1', 'eureka', 'main-l4')
    hoisted.getKernelSessionMapping.mockImplementation(async (id: string) =>
      id === 'cherry-task-1'
        ? { agentId: 'eureka', agentSessionId: 'ses_task_1' }
        : id === 'main-l4'
          ? { agentId: 'eureka', agentSessionId: 'ses_main_l4' }
          : null
    )
    await mod.childSessionCoordinator.start('ses_task_1')
    // 治理中断：桥先打核 abort（会话流 POST 由路由器兜底 200）再结算 ⇒ 无上交记录 ⇒ ok:false。
    // 核 busy 表：ses_task_1 已不在（核端已被打停——两层验证口径之「核端 idle」由 busy 表承载）。
    const router = installFetchRouter({
      governanceInterrupt: () => jsonResponse({ data: { ok: false, message: '未找到子会话对应的上交记录' } }),
      busy: () => jsonResponse({ data: ['ses_other_busy'] })
    })

    const final = await mod.stopGovernanceChild('cherry-task-1', 'main-l4')

    // 红主断言（修前红，redfirst §三 C-RED）：修前首停 interrupt 'error' ⇒ 直接 unknown，
    // 核真相腿不存在 ⇒ task 子会话手动停永远 unknown（FI-4/S5 对象约束的宿主侧补偿）。
    expect(final).toMatchObject({ state: 'failed', reason: 'human_aborted' })
    // 回收腿证据：会话流端点（无上交记录门）补发了中断 + 核 busy 表被用于确认
    expect(router.sessionInterrupts.some((u) => u.includes('ses_task_1'))).toBe(true)
    expect(router.busyFetches).toBeGreaterThanOrEqual(1)
  })

  it('级联面 = 会话树全集派生（registry 腿）：不在委派块枚举内的 busy 后代全停 + 观测面落盘', async () => {
    // 森林：main ← c1（治理，busy）← c2（孙，busy）；c3（task，busy）；c4（idle 不停）
    mod.sessionRelay.register('ses_main_c', 'main-c', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_c1', 'c1', 'eureka', 'main-c')
    mod.sessionRelay.registerChildRelay('ses_c2', 'c2', 'eureka', 'c1')
    mod.sessionRelay.registerChildRelay('ses_c3', 'c3', 'eureka', 'main-c')
    mod.sessionRelay.registerChildRelay('ses_c4', 'c4', 'eureka', 'main-c')
    const mapping: Record<string, string> = {
      'main-c': 'ses_main_c',
      c1: 'ses_c1',
      c2: 'ses_c2',
      c3: 'ses_c3',
      c4: 'ses_c4'
    }
    hoisted.getKernelSessionMapping.mockImplementation(async (id: string) =>
      mapping[id] ? { agentId: 'eureka', agentSessionId: mapping[id] } : null
    )
    await mod.childSessionCoordinator.start('ses_c1')
    await mod.childSessionCoordinator.start('ses_c2')
    await mod.childSessionCoordinator.start('ses_c3')
    const router = installFetchRouter({
      governanceStatus: () => jsonResponse({ data: { status: 'failed', execution: {} } }),
      busy: () => jsonResponse({ data: ['ses_c1', 'ses_c2', 'ses_c3', 'ses_unrelated_busy'] }),
      kernelSessions: () =>
        jsonResponse({ data: [{ id: 'ses_main_c' }, { id: 'ses_c1', parentID: 'ses_main_c' }] })
    })
    const { loggerService } = await import('@logger')
    const infoSpy = vi.spyOn(loggerService, 'info')

    const report = await mod.stopSessionCascade('main-c')

    // 级联面：busy 后代 c1/c2/c3 全停（c2 = 孙——超出渲染层「委派块∩running」枚举语义）；
    // c4 非 busy 不停；无关 busy（ses_unrelated_busy）不越树停。
    expect(report.children.sort()).toEqual(['ses_c1', 'ses_c2', 'ses_c3'].sort())
    expect(report.tree).toEqual(expect.arrayContaining(['ses_c1', 'ses_c2', 'ses_c3', 'ses_c4']))
    expect(report.tree).not.toContain('ses_unrelated_busy')
    expect(report.source).toContain('registry')
    for (const sid of ['ses_c1', 'ses_c2', 'ses_c3']) {
      expect(router.governanceInterrupts.some((u) => u.includes(sid))).toBe(true)
      expect(mod.childSessionCoordinator.getStatus(sid)).toMatchObject({ state: 'failed', reason: 'human_aborted' })
    }
    expect(router.governanceInterrupts.some((u) => u.includes('ses_c4'))).toBe(false)
    // S4 观测面：主进程一行 info 落盘级联 child id 集合（渲染层不落盘是历史盲区）
    const obs = infoSpy.mock.calls.find((c) => String(c[0]).includes('F20-E1 cascade stop'))
    expect(obs).toBeTruthy()
    const obsMeta = obs?.[1] as { children?: string[]; tree?: string[]; source?: string }
    expect(obsMeta?.children?.sort()).toEqual(['ses_c1', 'ses_c2', 'ses_c3'].sort())
    expect(obsMeta?.source).toContain('registry')
  })

  it('kernel 腿：核 parentID 树外子会话（未登记 cherry）纳入级联面直停（FI-5 宿主补偿）', async () => {
    mod.sessionRelay.register('ses_main_k', 'main-k', 'eureka')
    hoisted.getKernelSessionMapping.mockImplementation(async (id: string) =>
      id === 'main-k' ? { agentId: 'eureka', agentSessionId: 'ses_main_k' } : null
    )
    const router = installFetchRouter({
      busy: () => jsonResponse({ data: ['ses_ext_child', 'ses_ext_grandson'] }),
      kernelSessions: () =>
        jsonResponse({
          data: [
            { id: 'ses_main_k' },
            { id: 'ses_ext_child', parentID: 'ses_main_k' },
            { id: 'ses_ext_grandson', parentID: 'ses_ext_child' },
            { id: 'ses_other_root_child', parentID: 'ses_other_root' }
          ]
        })
    })

    const report = await mod.stopSessionCascade('main-k')

    // FI-5 红（R1 实证：API 建 parentID 树 abort 父不级联）⇒ 宿主补偿：树外 busy 后代
    // （子 + 孙）逐一直停（会话流端点，无上交记录门）；他树后代不越界。
    expect(report.children.sort()).toEqual(['ses_ext_child', 'ses_ext_grandson'].sort())
    expect(report.source).toContain('kernel')
    expect(router.sessionInterrupts.some((u) => u.includes('ses_ext_child'))).toBe(true)
    expect(router.sessionInterrupts.some((u) => u.includes('ses_ext_grandson'))).toBe(true)
    expect(router.sessionInterrupts.some((u) => u.includes('ses_other_root_child'))).toBe(false)
  })

  it('主 idle 补停面：无活动主回合（无 invoke）时级联仍可达——busy 过滤为唯一闸门', async () => {
    // C-4：stopSessionCascade 不依赖主回合在场（主 idle = 异步等回传场景，历史立项第 7 点）。
    // 本用例零 invoke 直接级联——器械自检：观测面（fetch 计数 + 协调器状态）先证在场。
    mod.sessionRelay.register('ses_main_idle', 'main-idle', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_bg_child', 'bg-child', 'eureka', 'main-idle')
    hoisted.getKernelSessionMapping.mockImplementation(async (id: string) =>
      id === 'main-idle'
        ? { agentId: 'eureka', agentSessionId: 'ses_main_idle' }
        : id === 'bg-child'
          ? { agentId: 'eureka', agentSessionId: 'ses_bg_child' }
          : null
    )
    await mod.childSessionCoordinator.start('ses_bg_child')
    const router = installFetchRouter({
      governanceStatus: () => jsonResponse({ data: { status: 'failed', execution: {} } }),
      busy: () => jsonResponse({ data: ['ses_bg_child'] })
    })

    const report = await mod.stopSessionCascade('main-idle')

    expect(report.children).toEqual(['ses_bg_child'])
    expect(router.governanceInterrupts.some((u) => u.includes('ses_bg_child'))).toBe(true)
    expect(
      await waitFor(() => mod.childSessionCoordinator.getStatus('ses_bg_child').state === 'failed', 2000)
    ).toBe(true)
  })
})
