// D1 子件③（2026-09-25，变更档 20260925_模块0_D1登记链核镜像与来源过滤落地.md）：
// 核镜像出生登记接线测试——GES tap（session.created 主驱动 + session.updated 幂等兜底）
// 与冷启动差集回填。红先证（I8）：实现前全部应红（startKernelMirrorRegistration
// 不存在 / 行为缺失），证据落 evidence/B8/d1_fix/red_*.txt。
//
// 模块加载纪律：生产自动接线由 EurekaAgentService 模块级守卫（VITEST 跳过）执行；
// 本测试手动调 startKernelMirrorRegistration 注入 deps，不依赖自动路径。

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  registerKernelMirrorSession: vi.fn()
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
    registerKernelMirrorSession: hoisted.registerKernelMirrorSession
  }
}))

type KernelEvent = Record<string, unknown>
type MirrorModule = typeof import('../EurekaAgentService')

/** 轮询等待条件成立（tap 处理器为异步 fire-and-forget，窗口化判据防悬挂）。 */
async function waitFor(cond: () => boolean, windowMs = 2000, stepMs = 10): Promise<boolean> {
  const deadline = Date.now() + windowMs
  while (Date.now() < deadline) {
    if (cond()) return true
    await new Promise((r) => setTimeout(r, stepMs))
  }
  return cond()
}

async function loadModule(): Promise<MirrorModule> {
  vi.resetModules()
  const mod = await import('../EurekaAgentService')
  const { resetBeforeFirstPromptHandlers } = await import('../../../idepanel/sessionBaseline')
  resetBeforeFirstPromptHandlers()
  return mod
}

function dispatchEvent(mod: MirrorModule, event: KernelEvent): void {
  ;(mod.globalEventStream as unknown as { dispatch: (e: KernelEvent) => void }).dispatch(event)
}

describe('D1 子件③ 核镜像出生登记 tap 接线', () => {
  beforeEach(() => {
    hoisted.registerKernelMirrorSession.mockReset()
    hoisted.registerKernelMirrorSession.mockImplementation(async (info: { kernelSessionId: string }) => ({
      cherryId: `session_for_${info.kernelSessionId}`,
      created: true
    }))
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('session.created 主驱动：载荷字段完整时直接登记（parentID/agent/title 透传）', async () => {
    const mod = await loadModule()
    mod.startKernelMirrorRegistration({ listKernelSessions: async () => [], reconcileDelayMs: 60_000 })

    dispatchEvent(mod, {
      type: 'session.created',
      sessionID: 'ses_new',
      data: { info: { id: 'ses_new', parentID: 'ses_parent', agent: 'Homura', title: '治理子会话' } }
    })

    // 红归因锚（F6-γ 现状）：session.created 事件无人用于登记，spy 永不被调用
    expect(await waitFor(() => hoisted.registerKernelMirrorSession.mock.calls.length > 0)).toBe(true)
    expect(hoisted.registerKernelMirrorSession).toHaveBeenCalledWith({
      kernelSessionId: 'ses_new',
      parentKernelSessionId: 'ses_parent',
      agent: 'Homura',
      title: '治理子会话'
    })
  })

  it('2026-12-22 root 根治：session.created 的 fork 信号（data 顶层 session_kind/fork_parent_session_id）透传', async () => {
    const mod = await loadModule()
    mod.startKernelMirrorRegistration({ listKernelSessions: async () => [], reconcileDelayMs: 60_000 })

    dispatchEvent(mod, {
      type: 'session.created',
      sessionID: 'ses_fork_evt',
      data: {
        session_id: 'ses_fork_evt',
        session_kind: 'fork',
        fork_parent_session_id: 'ses_parent_evt',
        info: { id: 'ses_fork_evt', agent: 'eureka', title: '父标题 (fork #1)' }
      }
    })

    expect(await waitFor(() => hoisted.registerKernelMirrorSession.mock.calls.length > 0)).toBe(true)
    expect(hoisted.registerKernelMirrorSession).toHaveBeenCalledWith({
      kernelSessionId: 'ses_fork_evt',
      agent: 'eureka',
      title: '父标题 (fork #1)',
      sessionKind: 'fork',
      forkParentSessionId: 'ses_parent_evt'
    })
  })

  it('载荷字段不全时反查核补字段（fetchKernelSession 注入）后再登记', async () => {
    const mod = await loadModule()
    const fetchKernelSession = vi.fn(async (kernelSessionId: string) => ({
      kernelSessionId,
      parentKernelSessionId: 'ses_parent',
      agent: 'geass',
      title: '反查补全'
    }))
    mod.startKernelMirrorRegistration({
      listKernelSessions: async () => [],
      reconcileDelayMs: 60_000,
      fetchKernelSession
    })

    dispatchEvent(mod, { type: 'session.created', sessionID: 'ses_sparse' })

    expect(await waitFor(() => hoisted.registerKernelMirrorSession.mock.calls.length > 0)).toBe(true)
    expect(fetchKernelSession).toHaveBeenCalledWith('ses_sparse')
    expect(hoisted.registerKernelMirrorSession).toHaveBeenCalledWith({
      kernelSessionId: 'ses_sparse',
      parentKernelSessionId: 'ses_parent',
      agent: 'geass',
      title: '反查补全'
    })
  })

  it('session.updated 幂等兜底：未登记时补登记一次，已登记即短路（写放大防护）', async () => {
    hoisted.registerKernelMirrorSession.mockImplementation(async (info: { kernelSessionId: string }) => ({
      cherryId: `session_for_${info.kernelSessionId}`,
      created: false // 模拟已被其他路径登记
    }))
    const mod = await loadModule()
    mod.startKernelMirrorRegistration({ listKernelSessions: async () => [], reconcileDelayMs: 60_000 })

    dispatchEvent(mod, { type: 'session.updated', sessionID: 'ses_u', data: { info: { id: 'ses_u' } } })
    expect(await waitFor(() => hoisted.registerKernelMirrorSession.mock.calls.length > 0)).toBe(true)

    // 已登记（含 created=false 命中）后再次 updated → 不再触发登记调用
    dispatchEvent(mod, { type: 'session.updated', sessionID: 'ses_u', data: { info: { id: 'ses_u' } } })
    dispatchEvent(mod, { type: 'session.updated', sessionID: 'ses_u', data: { info: { id: 'ses_u' } } })
    await new Promise((r) => setTimeout(r, 100))
    expect(hoisted.registerKernelMirrorSession).toHaveBeenCalledTimes(1)
  })

  it('session.created 登记成功后同 id 的 session.updated 不再触发（正向缓存）', async () => {
    const mod = await loadModule()
    mod.startKernelMirrorRegistration({ listKernelSessions: async () => [], reconcileDelayMs: 60_000 })

    dispatchEvent(mod, { type: 'session.created', sessionID: 'ses_c', data: { info: { id: 'ses_c' } } })
    expect(await waitFor(() => hoisted.registerKernelMirrorSession.mock.calls.length > 0)).toBe(true)

    dispatchEvent(mod, { type: 'session.updated', sessionID: 'ses_c', data: { info: { id: 'ses_c' } } })
    await new Promise((r) => setTimeout(r, 100))
    expect(hoisted.registerKernelMirrorSession).toHaveBeenCalledTimes(1)
  })

  it('非出生事件（message.delta 等）不触发登记', async () => {
    const mod = await loadModule()
    mod.startKernelMirrorRegistration({ listKernelSessions: async () => [], reconcileDelayMs: 60_000 })

    dispatchEvent(mod, { type: 'message.delta', sessionID: 'ses_x', data: { delta: 'hi' } })
    dispatchEvent(mod, { type: 'session.status', sessionID: 'ses_x', data: { status: 'idle' } })
    await new Promise((r) => setTimeout(r, 100))
    expect(hoisted.registerKernelMirrorSession).not.toHaveBeenCalled()
  })

  it('缺 sessionID 的出生事件帧 fail-closed 跳过（不登记空键）', async () => {
    const mod = await loadModule()
    mod.startKernelMirrorRegistration({ listKernelSessions: async () => [], reconcileDelayMs: 60_000 })

    dispatchEvent(mod, { type: 'session.created', data: {} })
    await new Promise((r) => setTimeout(r, 100))
    expect(hoisted.registerKernelMirrorSession).not.toHaveBeenCalled()
  })

  // FIX（2026-11-18，20261118_模块0_治理child父锚随核session持久化.md）：
  // 治理 spawn 的非 kernel parentID 经核 metadata.parentCherryId 持久化；出生事件透传。
  it('session.created 带 info.metadata.parentCherryId（无 parentID）→ 透传 parentCherrySessionId', async () => {
    const mod = await loadModule()
    mod.startKernelMirrorRegistration({ listKernelSessions: async () => [], reconcileDelayMs: 60_000 })

    dispatchEvent(mod, {
      type: 'session.created',
      sessionID: 'ses_gov',
      data: {
        info: {
          id: 'ses_gov',
          agent: 'Homura',
          title: '治理子会话',
          metadata: { parentCherryId: 'session_root' }
        }
      }
    })

    expect(await waitFor(() => hoisted.registerKernelMirrorSession.mock.calls.length > 0)).toBe(true)
    expect(hoisted.registerKernelMirrorSession).toHaveBeenCalledWith({
      kernelSessionId: 'ses_gov',
      parentCherrySessionId: 'session_root',
      agent: 'Homura',
      title: '治理子会话'
    })
  })

  it('无 metadata.parentCherryId 时不伪造 parentCherrySessionId 字段', async () => {
    const mod = await loadModule()
    mod.startKernelMirrorRegistration({ listKernelSessions: async () => [], reconcileDelayMs: 60_000 })

    dispatchEvent(mod, {
      type: 'session.created',
      sessionID: 'ses_plain',
      data: { info: { id: 'ses_plain', agent: 'Homura', title: '普通治理' } }
    })

    expect(await waitFor(() => hoisted.registerKernelMirrorSession.mock.calls.length > 0)).toBe(true)
    const callArg = hoisted.registerKernelMirrorSession.mock.calls[0][0] as Record<string, unknown>
    expect(callArg).not.toHaveProperty('parentCherrySessionId')
    expect(callArg).not.toHaveProperty('parentKernelSessionId')
  })
})

describe('D1 子件③ 冷启动差集回填', () => {
  beforeEach(() => {
    hoisted.registerKernelMirrorSession.mockReset()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('核全量 vs 登记差集：已登记短路跳过（created=false），未登记逐条回填', async () => {
    hoisted.registerKernelMirrorSession.mockImplementation(async (info: { kernelSessionId: string }) => ({
      cherryId: `session_for_${info.kernelSessionId}`,
      created: info.kernelSessionId !== 'ses_already'
    }))
    const mod = await loadModule()
    mod.startKernelMirrorRegistration({
      listKernelSessions: async () => [
        { kernelSessionId: 'ses_already' },
        { kernelSessionId: 'ses_missing_1', parentKernelSessionId: 'ses_already', agent: 'Homura' },
        { kernelSessionId: 'ses_missing_2', title: '桥接直建' }
      ],
      reconcileDelayMs: 0
    })

    expect(await waitFor(() => hoisted.registerKernelMirrorSession.mock.calls.length >= 3)).toBe(true)
    const result = await mod.reconcileKernelMirrorSessions(async () => [
      { kernelSessionId: 'ses_already' },
      { kernelSessionId: 'ses_missing_1', parentKernelSessionId: 'ses_already', agent: 'Homura' },
      { kernelSessionId: 'ses_missing_2', title: '桥接直建' }
    ])
    expect(result).toEqual({ listed: 3, registered: 2, skipped: 1, failed: 0 })
  })

  it('核对账源不可达 fail-closed：返回 null 不上抛、不产生写入', async () => {
    const mod = await loadModule()
    const result = await mod.reconcileKernelMirrorSessions(async () => {
      throw new Error('kernel unreachable')
    })
    expect(result).toBeNull()
    expect(hoisted.registerKernelMirrorSession).not.toHaveBeenCalled()
  })

  // FIX（2026-11-18）：SSE 丢弃后冷启动/自愈回填源透传 parentCherrySessionId。
  it('reconcile 透传 parentCherrySessionId（读面 metadata 自愈父锚）', async () => {
    hoisted.registerKernelMirrorSession.mockImplementation(async (info: { kernelSessionId: string }) => ({
      cherryId: `session_for_${info.kernelSessionId}`,
      created: true
    }))
    const mod = await loadModule()
    const result = await mod.reconcileKernelMirrorSessions(async () => [
      { kernelSessionId: 'ses_child', parentCherrySessionId: 'session_root', agent: 'Homura' }
    ])

    expect(result).toEqual({ listed: 1, registered: 1, skipped: 0, failed: 0 })
    expect(hoisted.registerKernelMirrorSession).toHaveBeenCalledWith({
      kernelSessionId: 'ses_child',
      parentCherrySessionId: 'session_root',
      agent: 'Homura'
    })
  })
})

// 2026-12-12 会话二重投影修复（变更档 20261212_模块0_会话二重投影修复.md）：
// 首回合 createKernelSession 后的立即绑定是「安全包装」——bind 抛错只 warn，
// 绝不阻断回合（回合末 persistAgentSessionId 仍是兜底）。
describe('首回合立即绑定映射：bind 失败不阻断回合', () => {
  it('bindKernelSessionMappingSafely：binder 抛错返回 false 不抛出；成功返回 true', async () => {
    const mod = await loadModule()

    const failed = await mod.bindKernelSessionMappingSafely('session_ui', 'ses_k', async () => {
      throw new Error('bind boom')
    })
    expect(failed).toBe(false)

    const ok = await mod.bindKernelSessionMappingSafely('session_ui', 'ses_k', async () => undefined)
    expect(ok).toBe(true)
  })
})
