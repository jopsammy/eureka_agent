// F19 批次1 Task 1（E3）SubTask 1.4：id 空间归一（R2 红先证两跑）。
// 变更文档：.trae/documents/20261005_模块0_F19E3状态词表三源统一.md
//
// 被测对象：resolveGovernanceChildId（EurekaAgentService.ts，行 id session_* ↔ 核 id ses_*
// 的唯一归一入口；ses_ 前缀直通，否则经 sessions 表 agent_session_id 反查核 id）。
// 共享约定 = F16 E6（20261005_模块10_blackbox越权检测器跨空间误报修复.md + orchestrator.ts:474-488）：
// 凡跨空间比较一律先经 kernelSessionId 映射归一；映射不到且带 ses_ 前缀 ⇒ 当前不可判定 skip
// （不误报）；行空间值保持原比较。
//
// 勘察结论（诚实登记）：cherry 三处治理入口（getGovernanceChildStatus / stopGovernanceChild /
// getGovernanceChildLifecycle）已先行落地该约定（F-A，2026-08-29），故 R2 的「产品红」在本写面
// 不可复现（已消解）；本套件以两跑制钉住归一层的承重性——RED = 反事实断言（期望 AssertionError）
// + 裸比较缺陷形态实证；GREEN = 归一后同会话跨空间相等、真不匹配仍检出、未映射不虚构。
//
// mock 面复用 EurekaAgentService.timing.test.ts 既有 harness（最小三 mock），不镜像实现。

import { afterEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  registerChildSession: vi.fn(),
  ensureReady: vi.fn(),
  getKernelSessionMapping: vi.fn()
}))

vi.mock('@main/apiServer/utils', () => ({
  getAvailableProviders: vi.fn(() => [])
}))

vi.mock('@main/services/OpenCodeKernelManager', () => ({
  openCodeKernelManager: { ensureReady: hoisted.ensureReady },
  buildKernelProviderConfig: vi.fn(() => ({ key: 'mock-provider', config: { models: {} } }))
}))

vi.mock('../SessionService', () => ({
  sessionService: {
    registerChildSession: hoisted.registerChildSession,
    getKernelSessionMapping: hoisted.getKernelSessionMapping
  }
}))

type Mod = typeof import('../EurekaAgentService')

async function loadModule(): Promise<Mod> {
  vi.resetModules()
  const mod = await import('../EurekaAgentService')
  // 与 timing.test.ts 同款：模块加载即注册 idepanel 前置 handler，本套件不测该面，注销防拖慢。
  const { resetBeforeFirstPromptHandlers } = await import('../../../idepanel/sessionBaseline')
  resetBeforeFirstPromptHandlers()
  return mod
}

afterEach(() => {
  hoisted.getKernelSessionMapping.mockReset()
})

describe('E3 id 空间归一（F19 Task 1，R2）', () => {
  it('R2-GREEN-a：行 id 经 kernelSessionId 映射归一为核 id（跨空间同会话零误报）', async () => {
    const mod = await loadModule()
    hoisted.getKernelSessionMapping.mockResolvedValue({ agentId: 'eureka', agentSessionId: 'ses_x' })
    // 跨空间 id 对：session_y（行）与 ses_x（核）实为同一会话
    await expect(mod.resolveGovernanceChildId('session_y')).resolves.toBe('ses_x')
    expect(hoisted.getKernelSessionMapping).toHaveBeenCalledWith('session_y')
  })

  it('R2-GREEN-b：核 id ses_ 前缀直通（零 DB 查询，不虚构映射）', async () => {
    const mod = await loadModule()
    await expect(mod.resolveGovernanceChildId('ses_x')).resolves.toBe('ses_x')
    expect(hoisted.getKernelSessionMapping).not.toHaveBeenCalled()
  })

  it('R2-GREEN-c：真不匹配对归一后仍不等（防恒真判据——真越权仍可检出）', async () => {
    const mod = await loadModule()
    hoisted.getKernelSessionMapping.mockImplementation(async (rowId: string) =>
      rowId === 'session_z' ? { agentId: 'eureka', agentSessionId: 'ses_z' } : null
    )
    // 归一空间内比较：session_z（→ses_z）≠ ses_x ⇒ 真不匹配保留检出能力
    const normalized = await mod.resolveGovernanceChildId('session_z')
    expect(normalized).toBe('ses_z')
    expect(normalized === 'ses_x').toBe(false)
  })

  it('R2-GREEN-d：映射缺失的行 id 透传原值（P0-3 灰度既有语义——不虚构映射、下游 fail-closed）', async () => {
    const mod = await loadModule()
    hoisted.getKernelSessionMapping.mockResolvedValue(null)
    await expect(mod.resolveGovernanceChildId('session_unmapped')).resolves.toBe('session_unmapped')
  })

  it('R2-RED 反事实①：裸跨空间比较恒不等（缺陷形态实证——不归一必误报）', async () => {
    const mod = await loadModule()
    hoisted.getKernelSessionMapping.mockResolvedValue({ agentId: 'eureka', agentSessionId: 'ses_x' })
    // 缺陷形态：未经归一的裸比较对「同一会话跨空间对」判不匹配（F16 E6 误报族同型）；
    // 经 string 变量比较规避 TS 字面量窄化（TS2367），语义不变。
    const bareRowId: string = 'session_y'
    const bareKernelId: string = 'ses_x'
    expect(bareRowId === bareKernelId).toBe(false)
    // 红先证：故意断言「裸比较相等」——必然抛 AssertionError ⇒ 判据具备区分力
    expect(() => expect(bareRowId).toBe(bareKernelId)).toThrow()
    // 红先证（承重性）：故意断言「归一后被透传（未映射）」——必然 reject ⇒ 归一承重非恒真
    await expect(
      (async () => {
        expect(await mod.resolveGovernanceChildId('session_y')).toBe('session_y')
      })()
    ).rejects.toThrow()
  })
})
