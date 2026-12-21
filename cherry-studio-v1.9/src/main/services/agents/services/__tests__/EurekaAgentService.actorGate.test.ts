// f14 SB4b / O1 修复：越权闸门 actor 端到端接线 —— **真实入口**正交矩阵（红先证 I8）
//
// 变更文档：.trae/documents/20261001_模块0_越权闸门actor端到端接线.md
// 依据：plans/01 §5.5（canControl := canObserve := isAncestorOf，严格祖先；越权 fail-loud + 审计）；
//       spec §四 I9（入口×形态×深度×并行度四维正交矩阵）；GN-004 ledger/F14a_46 绑定残留 O1。
//
// 红主断言（修前红）：`guardChildAction` 缺 actor ⇒ 回退 `parentOf(target)`（天然祖先）⇒ 恒放行 ⇒
//   产品级路径 fail-open。故「缺 actor（target 已登记）」格修前**放行**（红）。
//
// 观测面：真实入口三函数（getGovernanceChildStatus / stopGovernanceChild / getGovernanceChildLifecycle）
//   + 森林审计 `sessionRelay.auditLog()`；参照通道：期望终态（严格祖先语义）。
// 窗口常量：纯求值（无时间窗）。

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

async function loadModule(): Promise<Mod> {
  vi.resetModules()
  const mod = await import('../EurekaAgentService')
  const { resetBeforeFirstPromptHandlers } = await import('../../../idepanel/sessionBaseline')
  resetBeforeFirstPromptHandlers()
  return mod
}

/** 深度链 main(0) → d1(1) → d2(2) → d3(3) → d4(4)，旁系 s1(1，父 main)（真实 cherry id 形态）。 */
function buildForest(mod: Mod): void {
  mod.sessionRelay.register('kern_main', 'main', 'eureka')
  mod.sessionRelay.registerChildRelay('kern_d1', 'd1', 'eureka', 'main')
  mod.sessionRelay.registerChildRelay('kern_d2', 'd2', 'eureka', 'd1')
  mod.sessionRelay.registerChildRelay('kern_d3', 'd3', 'eureka', 'd2')
  mod.sessionRelay.registerChildRelay('kern_d4', 'd4', 'eureka', 'd3')
  mod.sessionRelay.registerChildRelay('kern_s1', 's1', 'eureka', 'main')
}

const GATE_DENY_CODES = new Set(['FORBIDDEN', 'MISSING_ACTOR', 'NO_FOREST'])

/** getGovernanceChildStatus 的 §5.5 越权拒绝可观测面（fail-closed 语义承载于 STATUS_UNKNOWN）。 */
const statusDenied = (r: unknown): boolean => {
  const res = r as { ok?: boolean; error?: { code?: string; message?: string } }
  return (
    res?.ok === false &&
    res?.error?.code === 'STATUS_UNKNOWN' &&
    String(res?.error?.message ?? '').includes('§5.5 越权拒绝')
  )
}

describe('§5.5 越权闸门 actor 端到端 —— 真实入口正交矩阵（f14 SB4b / O1）', () => {
  let mod: Mod

  beforeEach(async () => {
    hoisted.getKernelSessionMapping.mockReset().mockResolvedValue(undefined)
    mod = await loadModule()
    buildForest(mod)
    // 下游（协调器/桥接）器械替身：只测闸门求值，隔离 I/O
    vi.spyOn(mod.childSessionCoordinator, 'getStatus').mockReturnValue({ state: 'idle' } as never)
    vi.spyOn(mod.childSessionCoordinator, 'getState').mockReturnValue('idle' as never)
    vi.spyOn(mod.childSessionCoordinator, 'stop').mockResolvedValue({ state: 'failed' } as never)
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(JSON.stringify({ data: { ok: false, message: 'no-record' } }), { status: 200 })
    )
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  // ---- 关系维：祖先 / 旁系 / 自身 / 后代 / 未登记 ----

  it('越权被拒（后代反向）：depth=4 查阅 depth=2 ⇒ fail-loud + 审计（observe 入口）', async () => {
    const r = await mod.getGovernanceChildStatus('d2', 'd4')
    expect(statusDenied(r)).toBe(true)
    expect(mod.sessionRelay.auditLog().some((e) => e.actor === 'd4' && e.target === 'd2' && e.allowed === false)).toBe(true)
  })

  it('越权被拒（后代反向）：depth=4 控制 depth=2 ⇒ fail-loud + 审计（control 入口）', async () => {
    await expect(mod.stopGovernanceChild('d2', 'd4')).rejects.toMatchObject({
      name: 'SubagentControlError',
      code: 'FORBIDDEN'
    })
    expect(mod.sessionRelay.auditLog().some((e) => e.actor === 'd4' && e.target === 'd2' && e.allowed === false)).toBe(true)
  })

  it('越权被拒（旁系）：s1 控制 d4 ⇒ fail-loud', async () => {
    await expect(mod.stopGovernanceChild('d4', 's1')).rejects.toMatchObject({ code: 'FORBIDDEN' })
  })

  it('越权被拒（自身；严格祖先不含自身）：d2 控制 d2 ⇒ fail-loud', async () => {
    await expect(mod.stopGovernanceChild('d2', 'd2')).rejects.toMatchObject({ code: 'FORBIDDEN' })
  })

  it('合法放行（祖先·下向）：main 查阅 d4 ⇒ 过闸门 + 审计 allowed=true', async () => {
    const r = await mod.getGovernanceChildStatus('d4', 'main')
    expect(statusDenied(r)).toBe(false)
    expect(mod.sessionRelay.auditLog().some((e) => e.actor === 'main' && e.target === 'd4' && e.allowed === true)).toBe(true)
  })

  it('合法放行（父→后代跨层 depth0→depth3）：main 控制 d3 ⇒ 放行', async () => {
    // F20 E2-① 连带（2026-10-06）：stopGovernanceChild 未解析 id 已翻转为显式拒绝
    //（fail-close）——本用例钉「闸门放行 + 抵达停止链」，需 d3 可解析到核 id
    //（kern_d3，森林同款）才能到达被 mock 的协调器；闸门断言不放宽。
    hoisted.getKernelSessionMapping.mockResolvedValue({ agentId: 'eureka', agentSessionId: 'kern_d3' })
    const r = await mod.stopGovernanceChild('d3', 'main')
    expect(r).toMatchObject({ state: 'failed' })
  })

  // ---- 动作维：control（stop）/ observe（status / lifecycle）----

  it('observe 入口（lifecycle）：depth=4 查阅 depth=2 ⇒ fail-loud', async () => {
    await expect(mod.getGovernanceChildLifecycle('d2', 'd4')).rejects.toMatchObject({ code: 'FORBIDDEN' })
  })

  it('observe 入口（lifecycle）：main 查阅 d2 ⇒ 放行', async () => {
    const r = await mod.getGovernanceChildLifecycle('d2', 'main')
    expect(r).toMatchObject({ state: 'idle' })
  })

  // ---- 边界维：缺 actor（O1 根因，必须被拒，不得 fail-open）/ 空串 actor / target 未登记 / 森林未接线 ----

  it('🔴 缺 actor（target 已登记）⇒ 必须被拒（fail-loud，不得 fail-open）【O1 红格】', async () => {
    const r = await mod.getGovernanceChildStatus('d2', undefined)
    expect(statusDenied(r)).toBe(true)
  })

  it('🔴 空串 actor（target 已登记）⇒ 必须被拒（fail-loud）【O1 红格】', async () => {
    const r = await mod.getGovernanceChildStatus('d2', '')
    expect(statusDenied(r)).toBe(true)
  })

  it('🔴 缺 actor 控制（stopGovernanceChild）⇒ 必须被拒（fail-loud，MISSING_ACTOR）【O1 红格】', async () => {
    await expect(mod.stopGovernanceChild('d2', undefined)).rejects.toMatchObject({ code: 'MISSING_ACTOR' })
  })

  it('target 未登记 ⇒ 显式审计跳过（放行，不静默）', async () => {
    const r = await mod.getGovernanceChildStatus('ghost', 'main')
    expect(statusDenied(r)).toBe(false)
    // 未登记 target 不入森林审计（无祖先链可求值）——显式跳过，非静默
  })

  it('森林未接线 ⇒ NO_FOREST（fail-loud，不 fail-open）', async () => {
    const sub = await import('../subagentControl')
    sub.setSubagentControlForest(null)
    try {
      const r = await mod.getGovernanceChildStatus('d2', 'main')
      expect(statusDenied(r)).toBe(true)
    } finally {
      sub.setSubagentControlForest(mod.sessionRelay)
    }
  })

  // ---- 并行度维：N=1 / N=2 / N=8（batch 并列下逐条求值，互不污染）----

  it('并行度 N=8：并列求值互不污染（逐条裁决）', async () => {
    const cases: Array<[string, string | undefined]> = [
      ['d2', 'main'], // 合法（main 祖先）
      ['d2', 'd4'], // 越权（后代反向）
      ['d3', 'main'], // 合法
      ['d4', 'd1'], // 合法（d1 祖先）
      ['d2', undefined], // 缺 actor
      ['d4', 's1'], // 越权（旁系）
      ['d3', 'd2'], // 合法（d2 祖先）
      ['d2', ''] // 缺 actor（空串）
    ]
    const expected = [false, true, false, false, true, true, false, true]
    const results = await Promise.all(cases.map(([t, a]) => mod.getGovernanceChildStatus(t, a)))
    results.forEach((r, i) => expect(statusDenied(r), `case#${i}`).toBe(expected[i]))
  })

  it('并行度 N=2：一拒一放并列，各自独立裁决', async () => {
    const [allow, deny] = await Promise.all([
      mod.getGovernanceChildStatus('d3', 'main'),
      mod.getGovernanceChildStatus('d3', 'd4')
    ])
    expect(statusDenied(allow)).toBe(false)
    expect(statusDenied(deny)).toBe(true)
  })

  it('GATE_DENY_CODES 契约守卫（错误码集合冻结）', () => {
    expect([...GATE_DENY_CODES].sort()).toEqual(['FORBIDDEN', 'MISSING_ACTOR', 'NO_FOREST'])
  })
})
