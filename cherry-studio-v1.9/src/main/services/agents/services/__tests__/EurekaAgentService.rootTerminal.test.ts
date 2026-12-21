/**
 * f34 C-f34-3（2026-11-04 人类授权「根会话语义特殊处理」）：
 * eureka 根（forest parentId=null）的 guard 终止必须产出 `RootTerminalRecord`
 * （`scope=root` / `parentSessionId=null` / `actor=guard`），且：
 * - 人类自控 root 仍走 §5.5 严格祖先门（FORBIDDEN，不产生 record）；
 * - 子代理 record（M13 15 字段）逐字不变；
 * - 未登记 id 不得借专用门 fail-open。
 *
 * 变更档：.trae/documents/20261104_模块0_f34根会话语义特殊处理.md
 * 契约包：test_reports/f34/w1/root_semantics_20261104/contract_package/
 *
 * 机测纪律（§4.13）：判绿前先做红先证（反事实断言必须失败）+ 器械自检（停止链确证被调）。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  registerChildSession: vi.fn(),
  getKernelSessionMapping: vi.fn(),
  getSession: vi.fn(),
  ensureReady: vi.fn()
}))

const ORIGINAL_STOP_BUSY_COALESCE = process.env.EUREKA_STOP_BUSY_COALESCE_MS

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

async function loadModule(): Promise<Mod> {
  vi.resetModules()
  const mod = await vi.importActual<Mod>('../EurekaAgentService')
  return mod
}

function createStopSpy(mod: Mod) {
  return vi.spyOn(mod.childSessionCoordinator, 'stop').mockResolvedValue({
    childSessionId: '',
    state: 'failed',
    reason: 'human_aborted'
  } as never)
}

describe('f34 C-f34-3：eureka 根会话语义（RootTerminalRecord）', () => {
  let mod: Mod
  let stopSpy: ReturnType<typeof createStopSpy>

  beforeEach(async () => {
    process.env.EUREKA_STOP_BUSY_COALESCE_MS = '0'
    mod = await loadModule()
    // 唯一森林：root（真实树根，parent=null）→ child；ghost 未登记。
    mod.sessionRelay.register('kern_root', 'root', 'eureka')
    mod.sessionRelay.registerChildRelay('kern_child', 'child', 'eureka', 'root')
    hoisted.getKernelSessionMapping.mockReset().mockImplementation(async (rowId: string) => {
      const kernel = rowId === 'root' ? 'kern_root' : rowId === 'child' ? 'kern_child' : undefined
      return kernel ? { agentId: 'eureka', agentSessionId: kernel } : undefined
    })
    hoisted.getSession.mockReset().mockResolvedValue(undefined)
    stopSpy = createStopSpy(mod)
    vi.spyOn(globalThis, 'fetch').mockImplementation(async () =>
      new Response(JSON.stringify({ data: { ok: false } }), { status: 200 })
    )
  })

  afterEach(() => {
    if (ORIGINAL_STOP_BUSY_COALESCE === undefined) delete process.env.EUREKA_STOP_BUSY_COALESCE_MS
    else process.env.EUREKA_STOP_BUSY_COALESCE_MS = ORIGINAL_STOP_BUSY_COALESCE
    vi.restoreAllMocks()
  })

  it('guard root ⇒ RootTerminalRecord（parent=null / actor=guard / scope=root）', async () => {
    const r = await mod.terminateClusterNode('root', 'subtree', 'root', { driver: 'guard' })

    // 器械自检：停止确证动作确实发生（否则红绿无意义；subtree 可能含后代腿）。
    expect(stopSpy, '自检：协调器停止确证被调用（观测动作发生）').toHaveBeenCalled()

    const record = r.record as unknown as Record<string, unknown>
    // 红先证（判据非恒真）：反事实断言「无 record」必须失败。
    expect(() => expect(record).toBeUndefined(), '红先证：record 判据有区分力').toThrow()

    expect(r.ok).toBe(true)
    expect(r.state).toBe('failed')
    expect(record).toMatchObject({
      targetSessionId: 'root',
      parentSessionId: null,
      scope: 'root',
      actor: 'guard',
      state: 'failed',
      cause: 'arbitrated'
    })
    expect(record.tags).toContain('root')
    const evidence = record.evidence as Array<{ kind: string; source: string }>
    expect(evidence.length, 'M13 同款：evidence ≥2').toBeGreaterThanOrEqual(2)
    expect(new Set(evidence.map((e) => e.source)).size, 'evidence 异源').toBeGreaterThanOrEqual(2)
  })

  it('人类自控 root ⇒ 仍 FORBIDDEN（§5.5 一般门不削弱，无 record）', async () => {
    // 红先证：反事实「人类可自控 root」必须失败。
    await expect(mod.terminateClusterNode('root', 'node', 'root')).rejects.toMatchObject({
      code: 'FORBIDDEN'
    })
    expect(stopSpy, '自检：越权在停止链前即拒（停止动作未发生）').not.toHaveBeenCalled()
  })

  it('guard 子代理 ⇒ M13 record 逐字不变（scope=node / parent=root / 15 字段）', async () => {
    const r = await mod.terminateClusterNode('child', 'node', 'root', { driver: 'guard' })
    const record = r.record as unknown as Record<string, unknown>
    expect(stopSpy, '自检：停止链被调用').toHaveBeenCalled()
    expect(record).toMatchObject({
      targetSessionId: 'child',
      parentSessionId: 'root',
      scope: 'node',
      actor: 'guard',
      state: 'failed',
      cause: 'arbitrated'
    })
    expect(Object.keys(record).length, 'M13 record 恰 15 字段（根语义不污染子代理）').toBe(15)
  })

  it('guard + 未登记 id ⇒ 不得借专用门 fail-open（无 record / 未确证）', async () => {
    const r = await mod.terminateClusterNode('ghost', 'node', 'ghost', { driver: 'guard' })
    // 既有语义：未登记 target 审计跳过（不抛），但**绝不能**产出根 record。
    expect(r.ok, '未登记 target 不得被确证').toBe(false)
    expect(r.state).toBe('unknown')
    expect(r.record, '专用门不得对未登记 id fail-open').toBeUndefined()
  })
})
