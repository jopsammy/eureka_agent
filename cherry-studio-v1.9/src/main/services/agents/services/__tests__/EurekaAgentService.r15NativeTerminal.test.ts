// R15 W1-E6：busy mirror 消费**桥 canonical** `session.status(terminal)` 与
// `bridge.terminal_projection_unavailable` 诊断（E2 终止分支的 R15 端到端消费面）。
//
// 变更文档：.trae/documents/20261118_模块0_原生terminal送达.md（issue_id 模块0-20261118-11）
// 契约（R15 W1-E6 E）：
//   E1 canonical `session.status(status="idle", state="terminal")` 到达 ⇒ mirror 立即清 busy
//      （无 TTL 依赖 / 无回退 GET；runId/terminal 字段不改变判定）。
//   E2 `bridge.terminal_projection_unavailable`（fail-closed 诊断）⇒ **不得**清 busy
//      （避免「terminal 未送达」被伪装成 idle）。
//
// 器械自检：mirror 快照（busy/ready）+ probe 三态 + busyFetches 计数（证明无回退 GET）。
// 本文件**不修改产品代码**（mirror 既有 status/terminal 消费口径已满足 E；仅新增用例钉住）。

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  registerChildSession: vi.fn(),
  getKernelSessionMapping: vi.fn(),
  getSession: vi.fn(),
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
    getSession: hoisted.getSession,
    registerKernelMirrorSession: vi.fn()
  }
}))

type Mod = typeof import('../EurekaAgentService')

const envSnapshot = new Map<string, string | undefined>()

async function loadModuleWithEnv(env: Record<string, string> = {}): Promise<Mod> {
  for (const [key, value] of Object.entries(env)) {
    if (!envSnapshot.has(key)) envSnapshot.set(key, process.env[key])
    process.env[key] = value
  }
  vi.resetModules()
  const mod = await import('../EurekaAgentService')
  const { resetBeforeFirstPromptHandlers } = await import('../../../idepanel/sessionBaseline')
  resetBeforeFirstPromptHandlers()
  return mod
}

function restoreEnv(): void {
  for (const [key, value] of envSnapshot) {
    if (value === undefined) delete process.env[key]
    else process.env[key] = value
  }
  envSnapshot.clear()
}

const jsonResponse = (body: unknown, status = 200): Response =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })

function dispatchEvent(mod: Mod, event: Record<string, unknown>): void {
  ;(mod.globalEventStream as unknown as { dispatch: (e: Record<string, unknown>) => void }).dispatch(event)
}

/** 桥 `_Bp3NativeTerminalCanonicalizer` 产出的 canonical 帧（形状逐字段对齐）。 */
const canonicalTerminalStatus = (sid: string, seq = 9, runId: string | null = 'rs0'): Record<string, unknown> => {
  const terminal = {
    reason: 'completed',
    confirmedAt: '2025-10-09T08:53:22.500Z',
    eventId: `evt_e6_term_${String(seq).padStart(4, '0')}`,
    seq,
    terminal_event_id: `evt_e6_term_${String(seq).padStart(4, '0')}`
  }
  return {
    id: terminal.eventId,
    event_id: terminal.eventId,
    type: 'session.status',
    canonical: true,
    source_type: 'session.terminal',
    sessionID: sid,
    aggregate_id: sid,
    runId,
    state: 'terminal',
    status: 'idle',
    seq,
    durable: true,
    terminal,
    data: {
      sessionID: sid,
      status: 'idle',
      state: 'terminal',
      runId,
      seq,
      terminal
    }
  }
}

/** 适配层 fail-closed 诊断帧（不含 status / terminal additive）。 */
const projectionUnavailable = (sid: string, seq = 9): Record<string, unknown> => ({
  id: `evt_e6_term_${String(seq).padStart(4, '0')}`,
  type: 'bridge.terminal_projection_unavailable',
  sessionID: sid,
  source_type: 'session.terminal',
  source_event_id: `evt_e6_term_${String(seq).padStart(4, '0')}`,
  seq,
  reason: 'confirmed_at 不可得（accepted_at 不得充当 confirmed）',
  fail_closed: true,
  confirmed: false,
  diagnostic: true,
  data: {
    sessionID: sid,
    source_type: 'session.terminal',
    reason: 'confirmed_at 不可得（accepted_at 不得充当 confirmed）',
    fail_closed: true,
    confirmed: false,
    diagnostic: true
  }
})

interface RouterState {
  busyFetches: number
}

function installFetchRouter(routes: { busy?: (call: number) => Response | Promise<Response> }): RouterState {
  const state: RouterState = { busyFetches: 0 }
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
    const url = String(input)
    if (url.endsWith('/api/session/status')) {
      state.busyFetches += 1
      return routes.busy ? routes.busy(state.busyFetches) : jsonResponse({ data: [] })
    }
    throw new Error(`unexpected fetch in test: ${url}`)
  })
  return state
}

describe('R15 W1-E6 mirror 消费桥 canonical terminal', () => {
  beforeEach(() => {
    hoisted.getKernelSessionMapping.mockReset()
    hoisted.getSession.mockReset()
    hoisted.ensureReady.mockResolvedValue(undefined)
    hoisted.registerChildSession.mockReset()
  })
  afterEach(() => {
    vi.restoreAllMocks()
    restoreEnv()
  })

  it('R15-E6-E1 canonical session.status(terminal) ⇒ 清 busy（无 TTL / 无回退 GET）', async () => {
    const mod = await loadModuleWithEnv()
    mod.startStopBusyMirror()
    const router = installFetchRouter({ busy: () => jsonResponse({ data: ['ses_e6a'] }) })

    await expect(mod.probeKernelBusyNearRealTime('ses_e6a')).resolves.toBe(true)
    expect(router.busyFetches).toBe(1)

    dispatchEvent(mod, canonicalTerminalStatus('ses_e6a', 9, 'rs0'))

    const after = mod.__getKernelBusyMirrorSnapshotForTest()
    expect(after.busy).not.toContain('ses_e6a')
    await expect(mod.probeKernelBusyNearRealTime('ses_e6a')).resolves.toBe(false)
    expect(router.busyFetches).toBe(1)
    console.info(
      '[R15-E6-SELFCHECK]',
      JSON.stringify({ case: 'E1', busyAfter: after.busy, busyFetches: router.busyFetches })
    )
  }, 10_000)

  it('R15-E6-E1b runId=null 的 canonical 同样清 busy（run 不可判定仍送达）', async () => {
    const mod = await loadModuleWithEnv()
    mod.startStopBusyMirror()
    installFetchRouter({ busy: () => jsonResponse({ data: ['ses_e6b'] }) })

    await expect(mod.probeKernelBusyNearRealTime('ses_e6b')).resolves.toBe(true)
    dispatchEvent(mod, canonicalTerminalStatus('ses_e6b', 10, null))
    await expect(mod.probeKernelBusyNearRealTime('ses_e6b')).resolves.toBe(false)
  }, 10_000)

  it('R15-E6-E2 terminal_projection_unavailable ⇒ 不得清 busy（负向）', async () => {
    const mod = await loadModuleWithEnv()
    mod.startStopBusyMirror()
    const router = installFetchRouter({ busy: () => jsonResponse({ data: ['ses_e6c'] }) })

    await expect(mod.probeKernelBusyNearRealTime('ses_e6c')).resolves.toBe(true)
    dispatchEvent(mod, projectionUnavailable('ses_e6c', 9))

    const after = mod.__getKernelBusyMirrorSnapshotForTest()
    expect(after.busy).toContain('ses_e6c')
    await expect(mod.probeKernelBusyNearRealTime('ses_e6c')).resolves.toBe(true)
    // 诊断不刷新 seed；仍在权威窗口内 => 快路径，无额外 GET。
    expect(router.busyFetches).toBe(1)
    console.info(
      '[R15-E6-SELFCHECK]',
      JSON.stringify({ case: 'E2', busyAfter: after.busy, busyFetches: router.busyFetches })
    )
  }, 10_000)

  it('R15-E6-E3 诊断后接 canonical ⇒ 仍能正常清 busy（不永久封口）', async () => {
    const mod = await loadModuleWithEnv()
    mod.startStopBusyMirror()
    installFetchRouter({ busy: () => jsonResponse({ data: ['ses_e6d'] }) })

    await expect(mod.probeKernelBusyNearRealTime('ses_e6d')).resolves.toBe(true)
    dispatchEvent(mod, projectionUnavailable('ses_e6d', 9))
    await expect(mod.probeKernelBusyNearRealTime('ses_e6d')).resolves.toBe(true)
    dispatchEvent(mod, canonicalTerminalStatus('ses_e6d', 11, 'rs0'))
    await expect(mod.probeKernelBusyNearRealTime('ses_e6d')).resolves.toBe(false)
  }, 10_000)
})
