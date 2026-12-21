// f14 SB3 / E55 层级递归：全链递归端到端（depth=3）+ 四层断层红先证。
//
// 变更文档：.trae/documents/20261001_模块0_子会话层级递归.md
// 依据：plans/01 §4.3（全链递归四层断层——事件登记/会话登记/门控/呈现）/§5.6（信封自动注入）；
//       spec §四 I8 红先证 + §五 IV3。
//
// 红先证（I8）：实现前——
//   ① 孙会话（depth=2）的 start 帧**未被登记**（TYPE_MAPPERS 无 subagent-start 映射、
//      SessionRelay 只为 invoke 主会话注册 relay）⇒ depth=3 链路断裂；
//   ② 发射帧不含宿主注入的 depth/rootId/ancestors。
// 模块加载纪律与 delegationBackfill.test.ts 同款（VITEST 守卫跳过自动接线，手动注入 deps）。

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  registerChildSession: vi.fn()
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
    registerChildSession: hoisted.registerChildSession,
    registerKernelMirrorSession: vi.fn()
  },
  normalizeGovernanceAgentName: (agent: string) => {
    const key = (agent ?? '').toLowerCase().replace(/-/g, '')
    if (key === 'gn004') return 'GN-004'
    if (key === 'geass') return 'Geass'
    if (key === 'homura') return 'Homura'
    return null
  }
}))
vi.mock('d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/SessionService.ts', () => ({
  sessionService: {
    registerChildSession: hoisted.registerChildSession,
    registerKernelMirrorSession: vi.fn()
  },
  normalizeGovernanceAgentName: (agent: string) => {
    const key = (agent ?? '').toLowerCase().replace(/-/g, '')
    if (key === 'gn004') return 'GN-004'
    if (key === 'geass') return 'Geass'
    if (key === 'homura') return 'Homura'
    return null
  }
}))

type KernelEvent = Record<string, unknown>
type EurekaModule = typeof import('../EurekaAgentService')

const waitFor = async (cond: () => boolean, windowMs = 2000, stepMs = 10): Promise<boolean> => {
  const deadline = Date.now() + windowMs
  while (Date.now() < deadline) {
    if (cond()) return true
    await new Promise((r) => setTimeout(r, stepMs))
  }
  return cond()
}

async function loadModule(): Promise<EurekaModule> {
  vi.resetModules()
  const mod = await import('../EurekaAgentService')
  const { resetBeforeFirstPromptHandlers } = await import('../../../idepanel/sessionBaseline')
  resetBeforeFirstPromptHandlers()
  return mod
}

const dispatch = (mod: EurekaModule, event: KernelEvent): void => {
  ;(mod.globalEventStream as unknown as { dispatch: (e: KernelEvent) => void }).dispatch(event)
}

/** 深度 3 链路：ses_main → ses_c1 → ses_g1（孙）。owner 恒为父核会话 id。 */
const startEvent = (parentKernelId: string, childKernelId: string, ref: string): KernelEvent => ({
  type: 'subagent-start',
  sessionID: parentKernelId,
  subagent: { name: 'eureka', kind: 'task' },
  ref,
  childSessionId: childKernelId,
  parentSessionId: parentKernelId,
  task: `task-${ref}`
})

describe('E55 全链递归端到端（depth=3）：任意 depth 的 start 均登记', () => {
  let mod: EurekaModule

  beforeEach(async () => {
    hoisted.registerChildSession.mockReset()
    // cherry id 可由 mock 确定性推导（断言父链正确性）
    hoisted.registerChildSession.mockImplementation(async (_parent: string, childKernel: string) => `cherry_${childKernel}`)
    mod = await loadModule()
    // 器械隔离：spy 流桥真实现（阻断 coordinator→GES fetch 副作用）
    vi.spyOn(mod.sessionRelay, 'startChildStreamBridge').mockImplementation(() => undefined)
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('R 红→绿：主→子→孙 三层 subagent-start 全部登记（孙链不再断裂）', async () => {
    // 主会话（depth=0）登记 relay
    mod.sessionRelay.register('ses_main', 'cherry_main', 'agent_x')

    // depth=1：子会话
    dispatch(mod, startEvent('ses_main', 'ses_c1', 'r1'))
    expect(await waitFor(() => hoisted.registerChildSession.mock.calls.length >= 1)).toBe(true)
    expect(hoisted.registerChildSession.mock.calls[0][0]).toBe('cherry_main')
    expect(hoisted.registerChildSession.mock.calls[0][1]).toBe('ses_c1')

    // depth=2：孙会话（start 的 owner = 子会话核 id）——修前此帧被丢弃（红）
    dispatch(mod, startEvent('ses_c1', 'ses_g1', 'r2'))
    expect(await waitFor(() => hoisted.registerChildSession.mock.calls.length >= 2)).toBe(true)
    const g = hoisted.registerChildSession.mock.calls.find((c) => c[1] === 'ses_g1')
    expect(g).toBeTruthy()
    // 父链由 parentId 直接决定：孙的父 = 子的 cherry id（非主会话）
    expect(g?.[0]).toBe('cherry_ses_c1')
  })

  it('R 红→绿：宿主自动计算 depth/rootId/ancestors（森林权威，§5.6；不内联事件信封，M1）', async () => {
    mod.sessionRelay.register('ses_main', 'cherry_main', 'agent_x')
    dispatch(mod, startEvent('ses_main', 'ses_c1', 'r1'))
    expect(await waitFor(() => mod.sessionRelay.treeDoc().nodes.length >= 2)).toBe(true)
    dispatch(mod, startEvent('ses_c1', 'ses_g1', 'r2'))
    expect(await waitFor(() => mod.sessionRelay.treeDoc().nodes.length >= 3)).toBe(true)

    const doc = mod.sessionRelay.treeDoc()
    const node = (id: string) => doc.nodes.find((n) => n.id === id)
    expect(node('cherry_main')).toMatchObject({ depth: 0, rootId: 'cherry_main', ancestors: [] })
    expect(node('cherry_ses_c1')).toMatchObject({ depth: 1, rootId: 'cherry_main', ancestors: ['cherry_main'] })
    expect(node('cherry_ses_g1')).toMatchObject({
      depth: 2,
      rootId: 'cherry_main',
      ancestors: ['cherry_main', 'cherry_ses_c1']
    })
    // IV3：森林可枚举（单根单树）
    expect(doc.rootIds).toEqual(['cherry_main'])
    expect(() => mod.sessionRelay.assertTreeValid()).not.toThrow()
  })

  it('G 幂等：同一子会话 start 重放不产生第二个节点（child relay 幂等）', async () => {
    mod.sessionRelay.register('ses_main', 'cherry_main', 'agent_x')
    dispatch(mod, startEvent('ses_main', 'ses_c1', 'r1'))
    expect(await waitFor(() => mod.sessionRelay.treeDoc().nodes.length >= 2)).toBe(true)
    dispatch(mod, startEvent('ses_main', 'ses_c1', 'r1'))
    await new Promise((r) => setTimeout(r, 50))
    expect(mod.sessionRelay.treeDoc().nodes.filter((n) => n.id === 'cherry_ses_c1')).toHaveLength(1)
  })
})
