/**
 * F21 R9 si_cfg：SI 核配置生成源修复单测。
 *
 * 覆盖三条生成侧不变量（变更档 20261007_模块0_SI配置生成源修复.md）：
 * 1. 三族 fallback 的 webfetch/websearch 必须是核 schema 的 Action 字符串
 *    （PermissionActionConfig；对象形 {"*":"allow"} 被核校验拒绝——实弹
 *    test_reports/f21/r9/si_cfg/red_probe.json）；
 * 2. 存量对象形键幂等自愈（不擅动非 {"*": action} 形状，核如实拒绝不静默吞）；
 * 3. 缺省核模型注入：缺失/空才写（canonical 全局 → 首个 syncable provider 首模型），
 *    既有值从不覆盖（会话绑定优先语义不变）。
 *
 * 红先证（两跑制）：反事实断言见 __tests__/_redfirst_ocm_siconfig.test.ts
 * （对修复前行为断言，期望 AssertionError；跑毕删除）。
 */

import { beforeEach, describe, expect, it, vi } from 'vitest'

// vitest main 项目把 @main/apiServer/utils 全局别名到 tests/__mocks__ 替身
// （vitest.config.ts:49）——沿用既有范式（OpenCodeKernelManager.test.ts）在其上 mock。
const { providersMock } = vi.hoisted(() => ({ providersMock: vi.fn(async () => [] as unknown[]) }))

vi.mock('@main/apiServer/utils', () => ({ getAvailableProviders: providersMock }))

import {
  OpenCodeKernelManager,
  isResolvableKernelModelRef,
  normalizeGovernanceToolPermission
} from '../OpenCodeKernelManager'

const PROVIDER = {
  id: 'deepseek',
  name: 'DeepSeek',
  type: 'openai',
  apiKey: 'sk-test-key',
  apiHost: 'https://api.deepseek.com/v1',
  enabled: true,
  models: [
    { id: 'deepseek-v4-flash', name: 'deepseek-v4-flash' },
    { id: 'deepseek-flash', name: 'deepseek-flash' }
  ]
}

const GOVERNANCE_AGENTS = ['Homura', 'GN-004', 'Geass']

/** 隔离核 IO 与消费面：readConfig 注入既有配置，writeConfig 捕获生成产物。 */
function harness(readValue: Record<string, unknown>, canonical: string | null = null) {
  providersMock.mockResolvedValue([PROVIDER])
  const manager = new OpenCodeKernelManager({ readCanonicalModel: () => canonical })
  vi.spyOn(manager as any, 'readConfig').mockReturnValue(readValue)
  let written: Record<string, any> | null = null
  vi.spyOn(manager as any, 'writeConfig').mockImplementation((...args: unknown[]) => {
    written = args[0] as Record<string, any>
  })
  return { manager, written: () => written }
}

describe('F21 R9 si_cfg 生成源：fallback 形状 / 自愈 / model 注入', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('全新配置（无既有 agent 段）：三族 webfetch/websearch fallback 均为字符串 allow', async () => {
    const h = harness({})
    await h.manager.syncAllProviders()
    const cfg = h.written()
    expect(cfg).not.toBeNull()
    expect(Object.keys(cfg?.provider ?? {})).toContain('deepseek')
    for (const name of GOVERNANCE_AGENTS) {
      const permission = cfg?.agent?.[name]?.permission
      expect(typeof permission?.webfetch).toBe('string')
      expect(permission?.webfetch).toBe('allow')
      expect(typeof permission?.websearch).toBe('string')
      expect(permission?.websearch).toBe('allow')
    }
  })

  it('存量对象形 {"*":"allow"} 幂等自愈为字符串，且不擅动其它 permission 键', async () => {
    const bashRules = { '*': 'allow', '.anchors/**': 'deny' }
    const readValue = {
      agent: Object.fromEntries(
        GOVERNANCE_AGENTS.map((name) => [
          name,
          { permission: { webfetch: { '*': 'allow' }, websearch: { '*': 'allow' }, bash: bashRules } }
        ])
      )
    }
    const h = harness(readValue)
    await h.manager.syncAllProviders()
    const cfg = h.written()
    for (const name of GOVERNANCE_AGENTS) {
      const permission = cfg?.agent?.[name]?.permission
      expect(permission?.webfetch).toBe('allow')
      expect(permission?.websearch).toBe('allow')
      expect(permission?.bash).toEqual(bashRules)
    }
  })

  it('自愈边界：非 {"*": action} 对象形保持原样（不静默吞，交核如实拒绝）', async () => {
    const weird = { public: 'deny' }
    const h = harness({ agent: { Homura: { permission: { webfetch: weird } } } })
    await h.manager.syncAllProviders()
    expect(h.written()?.agent?.Homura?.permission?.webfetch).toEqual(weird)
  })

  it('model 缺失：注入 canonical 全局 model（本地可解析时）', async () => {
    const h = harness({}, 'deepseek/deepseek-flash')
    await h.manager.syncAllProviders()
    expect(h.written()?.model).toBe('deepseek/deepseek-flash')
  })

  it('model 缺失：canonical 不可解析 → 退首个 syncable provider 首模型', async () => {
    const h = harness({}, 'ghost-provider/ghost-model')
    await h.manager.syncAllProviders()
    expect(h.written()?.model).toBe('deepseek/deepseek-v4-flash')
  })

  it('model 既有非空：不覆盖（会话绑定优先语义不变）', async () => {
    const h = harness({ model: 'deepseek/deepseek-flash' }, 'deepseek/deepseek-v4-flash')
    await h.manager.syncAllProviders()
    expect(h.written()?.model).toBe('deepseek/deepseek-flash')
  })

  it('provider apiKey/host 前后空格：写核配置时归一（防止 Authorization key invalid）', async () => {
    const h = harness({})
    providersMock.mockResolvedValue([
      { ...PROVIDER, apiKey: '  sk-test-key  ', apiHost: '  https://api.deepseek.com/v1  ' }
    ])
    await h.manager.syncAllProviders()
    const provider = h.written()?.provider?.['deepseek']
    expect(provider?.options?.apiKey).toBe('sk-test-key')
    expect(provider?.options?.baseURL).toBe('https://api.deepseek.com/v1')
  })

  it('normalizeGovernanceToolPermission：{"*":"ask"} 归一为 ask；非对象/数组不受影响', () => {
    const permission: Record<string, unknown> = { webfetch: { '*': 'ask' }, websearch: { '*': 'deny' }, bash: '*allow' }
    normalizeGovernanceToolPermission(permission)
    expect(permission.webfetch).toBe('ask')
    expect(permission.websearch).toBe('deny')
    expect(permission.bash).toBe('*allow')
    expect(() => normalizeGovernanceToolPermission(null)).not.toThrow()
    expect(() => normalizeGovernanceToolPermission([1, 2])).not.toThrow()
  })

  it('isResolvableKernelModelRef：model 条目不存在的引用不可解析', () => {
    const config = { provider: { 'deepseek': { models: { 'deepseek-flash': {} } } } }
    expect(isResolvableKernelModelRef(config, 'deepseek/deepseek-flash')).toBe(true)
    expect(isResolvableKernelModelRef(config, 'deepseek/not-in-list')).toBe(false)
    expect(isResolvableKernelModelRef(config, 'ghost/deepseek-flash')).toBe(false)
    expect(isResolvableKernelModelRef(config, 'no-slash')).toBe(false)
    expect(isResolvableKernelModelRef(config, '')).toBe(false)
  })
})
