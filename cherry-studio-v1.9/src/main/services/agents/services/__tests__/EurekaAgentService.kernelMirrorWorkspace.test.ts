// 2026-12-18 全量统一：核镜像 workspace_root 提取与传递（event / fetched / map / reconcile / heal）。
// 红先证：实现前 workspaceRoot 字段未提取/未传递 → 相关断言红；实现后全绿。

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
  // 与 R17 同款退化旁路：若 rolldown-vite 旁路 vi.mock，则在同注册表单例上覆写方法。
  const svc = await import('../SessionService')
  ;(svc.sessionService as unknown as { registerKernelMirrorSession: unknown }).registerKernelMirrorSession =
    hoisted.registerKernelMirrorSession
  const { resetBeforeFirstPromptHandlers } = await import('../../../idepanel/sessionBaseline')
  resetBeforeFirstPromptHandlers()
  return mod
}

function dispatchEvent(mod: MirrorModule, event: KernelEvent): void {
  ;(mod.globalEventStream as unknown as { dispatch: (e: KernelEvent) => void }).dispatch(event)
}

describe('2026-12-18 核镜像 workspace_root 提取与传递', () => {
  let prevBaseUrl: string | undefined

  beforeEach(() => {
    prevBaseUrl = process.env.EUREKA_KERNEL_BASE_URL
    hoisted.registerKernelMirrorSession.mockReset()
    hoisted.registerKernelMirrorSession.mockImplementation(async (info: { kernelSessionId: string }) => ({
      cherryId: `session_for_${info.kernelSessionId}`,
      created: true
    }))
  })

  afterEach(() => {
    if (prevBaseUrl === undefined) delete process.env.EUREKA_KERNEL_BASE_URL
    else process.env.EUREKA_KERNEL_BASE_URL = prevBaseUrl
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
  })

  it('session.created：顶层 info.workspace_root → 透传 workspaceRoot', async () => {
    const mod = await loadModule()
    mod.startKernelMirrorRegistration({ listKernelSessions: async () => [], reconcileDelayMs: 60_000 })

    dispatchEvent(mod, {
      type: 'session.created',
      sessionID: 'ses_ws_top',
      data: {
        info: { id: 'ses_ws_top', agent: 'eureka', title: 'ws-top', workspace_root: 'D:/ws-b' }
      }
    })

    expect(await waitFor(() => hoisted.registerKernelMirrorSession.mock.calls.length > 0)).toBe(true)
    expect(hoisted.registerKernelMirrorSession).toHaveBeenCalledWith({
      kernelSessionId: 'ses_ws_top',
      agent: 'eureka',
      title: 'ws-top',
      workspaceRoot: 'D:/ws-b'
    })
  })

  it('session.created：info.metadata.workspace_root（对象形态）→ 透传 workspaceRoot', async () => {
    const mod = await loadModule()
    mod.startKernelMirrorRegistration({ listKernelSessions: async () => [], reconcileDelayMs: 60_000 })

    dispatchEvent(mod, {
      type: 'session.created',
      sessionID: 'ses_ws_meta',
      data: {
        info: {
          id: 'ses_ws_meta',
          agent: 'eureka',
          title: 'ws-meta',
          metadata: { workspace_root: 'D:/ws-meta' }
        }
      }
    })

    expect(await waitFor(() => hoisted.registerKernelMirrorSession.mock.calls.length > 0)).toBe(true)
    expect(hoisted.registerKernelMirrorSession).toHaveBeenCalledWith({
      kernelSessionId: 'ses_ws_meta',
      agent: 'eureka',
      title: 'ws-meta',
      workspaceRoot: 'D:/ws-meta'
    })
  })

  it('session.created：info.metadata 为 stringified JSON（含 workspace_root）→ 容错透传', async () => {
    const mod = await loadModule()
    mod.startKernelMirrorRegistration({ listKernelSessions: async () => [], reconcileDelayMs: 60_000 })

    dispatchEvent(mod, {
      type: 'session.created',
      sessionID: 'ses_ws_meta_str',
      data: {
        info: {
          id: 'ses_ws_meta_str',
          agent: 'eureka',
          title: 'ws-meta-str',
          metadata: JSON.stringify({ workspace_root: 'D:/ws-meta-str' })
        }
      }
    })

    expect(await waitFor(() => hoisted.registerKernelMirrorSession.mock.calls.length > 0)).toBe(true)
    expect(hoisted.registerKernelMirrorSession).toHaveBeenCalledWith({
      kernelSessionId: 'ses_ws_meta_str',
      agent: 'eureka',
      title: 'ws-meta-str',
      workspaceRoot: 'D:/ws-meta-str'
    })
  })

  it('无 workspace_root 的事件：寄存器调用参数不出现 workspaceRoot 字段', async () => {
    const mod = await loadModule()
    mod.startKernelMirrorRegistration({ listKernelSessions: async () => [], reconcileDelayMs: 60_000 })

    dispatchEvent(mod, {
      type: 'session.created',
      sessionID: 'ses_plain_ws',
      data: { info: { id: 'ses_plain_ws', agent: 'eureka', title: 'plain' } }
    })

    expect(await waitFor(() => hoisted.registerKernelMirrorSession.mock.calls.length > 0)).toBe(true)
    const callArg = hoisted.registerKernelMirrorSession.mock.calls[0][0] as Record<string, unknown>
    expect(callArg).not.toHaveProperty('workspaceRoot')
    expect(callArg).toEqual({ kernelSessionId: 'ses_plain_ws', agent: 'eureka', title: 'plain' })
  })

  it('稀疏载荷 + fetchKernelSession：fetched.workspaceRoot 被映射透传', async () => {
    const mod = await loadModule()
    const fetchKernelSession = vi.fn(async (kernelSessionId: string) => ({
      kernelSessionId,
      agent: 'eureka',
      title: 'fetched-ws',
      workspaceRoot: 'D:/ws-fetched'
    }))
    mod.startKernelMirrorRegistration({
      listKernelSessions: async () => [],
      reconcileDelayMs: 60_000,
      fetchKernelSession
    })

    dispatchEvent(mod, { type: 'session.created', sessionID: 'ses_sparse_ws' })

    expect(await waitFor(() => hoisted.registerKernelMirrorSession.mock.calls.length > 0)).toBe(true)
    expect(fetchKernelSession).toHaveBeenCalledWith('ses_sparse_ws')
    expect(hoisted.registerKernelMirrorSession).toHaveBeenCalledWith({
      kernelSessionId: 'ses_sparse_ws',
      agent: 'eureka',
      title: 'fetched-ws',
      workspaceRoot: 'D:/ws-fetched'
    })
  })

  it('reconcileKernelMirrorSessions：info.workspaceRoot 条件透传；缺省不出现字段', async () => {
    const mod = await loadModule()
    const result = await mod.reconcileKernelMirrorSessions(async () => [
      { kernelSessionId: 'ses_r_ws', workspaceRoot: 'D:/ws-r' },
      { kernelSessionId: 'ses_r_no_ws' }
    ])

    expect(result).toEqual({ listed: 2, registered: 2, skipped: 0, failed: 0 })
    expect(hoisted.registerKernelMirrorSession).toHaveBeenNthCalledWith(1, {
      kernelSessionId: 'ses_r_ws',
      workspaceRoot: 'D:/ws-r'
    })
    const secondArg = hoisted.registerKernelMirrorSession.mock.calls[1][0] as Record<string, unknown>
    expect(secondArg).toEqual({ kernelSessionId: 'ses_r_no_ws' })
    expect(secondArg).not.toHaveProperty('workspaceRoot')
  })

  it('runKernelMirrorGapHealOnce：info.workspaceRoot 条件透传', async () => {
    const mod = await loadModule()
    const result = await mod.runKernelMirrorGapHealOnce(async () => [
      { kernelSessionId: 'ses_h_ws', workspaceRoot: 'D:/ws-heal' }
    ])
    expect(result?.created).toBe(1)
    expect(hoisted.registerKernelMirrorSession).toHaveBeenCalledWith({
      kernelSessionId: 'ses_h_ws',
      workspaceRoot: 'D:/ws-heal'
    })
  })

  it('mapKernelSessionRecord（经 listKernelSessionsFromKernel）：顶层 / stringified metadata workspace_root', async () => {
    process.env.EUREKA_KERNEL_BASE_URL = 'http://127.0.0.1:4999'
    const fetchFn = vi.fn(async () => {
      return new Response(
        JSON.stringify({
          data: [
            {
              session_id: 'ses_map_top',
              agent: 'eureka',
              title: 'map-top',
              workspace_root: 'D:/ws-map-top'
            },
            {
              id: 'ses_map_meta',
              agent: 'eureka',
              title: 'map-meta',
              metadata: JSON.stringify({ workspace_root: 'D:/ws-map-meta' })
            },
            {
              id: 'ses_map_fork',
              agent: 'eureka',
              title: '父标题 (fork #1)',
              session_kind: 'fork',
              fork_parent_session_id: 'ses_map_parent'
            },
            {
              id: 'ses_map_fork_meta',
              agent: 'eureka',
              title: '父标题 (fork #2)',
              metadata: JSON.stringify({ session_kind: 'fork', fork_parent_session_id: 'ses_map_parent2' })
            }
          ],
          cursor: {}
        }),
        { status: 200, headers: { 'content-type': 'application/json' } }
      )
    })
    vi.stubGlobal('fetch', fetchFn)
    const mod = await loadModule()

    const rows = await mod.listKernelSessionsFromKernel()
    const byId = new Map(rows.map((row) => [row.kernelSessionId, row]))
    expect(byId.get('ses_map_top')?.workspaceRoot).toBe('D:/ws-map-top')
    expect(byId.get('ses_map_meta')?.workspaceRoot).toBe('D:/ws-map-meta')
    expect(byId.get('ses_map_fork')?.sessionKind).toBe('fork')
    expect(byId.get('ses_map_fork')?.forkParentSessionId).toBe('ses_map_parent')
    expect(byId.get('ses_map_fork_meta')?.sessionKind).toBe('fork')
    expect(byId.get('ses_map_fork_meta')?.forkParentSessionId).toBe('ses_map_parent2')
  })
})
