// R15 W1-E2：busy mirror 消费终止事件（原生 `session.terminal` / compat terminal-bearing `session.idle`）
//
// 变更文档：.trae/documents/20261118_模块0_mirror消费终止事件.md（issue_id 模块0-20261118-04）
// 契约（R15 W1-E2 A~G）：
//   A 事件驱动清 busy（不依赖 TTL）｜B 不封新 run（清后新 busy 必须重新加入）
//   C per-sid 单调 seq 守卫 + terminal id 有界去重；seq 不可得按流序接受并标 seq=null
//   D unknown 状态不产生证据｜E 日志新增 source / terminalReason / seq
//   F 既有 w2BusyPush 用例零放宽｜G 禁止调小 TTL / 伪造 idle / session 级 tombstone
//
// 红先证（两跑制）：
//   RED-1 = 消融终止分支（`if (terminalEvent) return`，即修复前「只认 session.status」）⇒ A1/A2/A3/C4/E1 断言失败；
//   RED-2 = 消融守卫（dedupe + seq guard 短路，即「终止必清」）⇒ C1/C2 断言失败。
//   GREEN = 完整实现下全绿。
//
// 器械自检：每条判据锚定可复算观测面——mirror 快照（busy/ready/seeding/lastTerminalSeq/terminalIdCount）、
//   probe 三态 + busyFetches 计数（证明 fast path / 无回退）、日志 `F20-MIRROR-DIAG evt` 的
//   `source` 命中计数（>0 才允许判红/绿）。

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

const statusEvent = (sid: string, status: string): Record<string, unknown> => ({
  type: 'session.status',
  sessionID: sid,
  data: { status }
})

/** 核原生 durable `session.terminal`（V2 envelope 形态：字段在 data 内 + 顶层回退）。 */
const nativeTerminalEvent = (
  sid: string,
  seq: number | null,
  reason = 'completed',
  eventId = `evt_terminal_${sid}_${seq ?? 'noseq'}`
): Record<string, unknown> => ({
  id: eventId,
  type: 'session.terminal',
  sessionID: sid,
  ...(seq === null ? {} : { seq, terminal_seq: seq }),
  event_id: eventId,
  terminal_reason: reason,
  data: {
    sessionID: sid,
    ...(seq === null ? {} : { seq, terminal_seq: seq }),
    event_id: eventId,
    terminal_reason: reason
  }
})

/** TX-MAP 单一 compat 输出：`session.idle` + source_type + additive terminal。 */
const compatTerminalIdleEvent = (
  sid: string,
  seq: number | null,
  reason = 'completed',
  eventId = `evt_compat_${sid}_${seq ?? 'noseq'}`
): Record<string, unknown> => {
  const terminal = {
    event_id: eventId,
    ...(seq === null ? {} : { seq, terminal_seq: seq }),
    reason,
    confirmed: true
  }
  return {
    id: eventId,
    type: 'session.idle',
    source_type: 'session.terminal',
    sessionID: sid,
    ...(seq === null ? {} : { seq }),
    terminal_reason: reason,
    terminal_event_id: eventId,
    terminal,
    data: {
      sessionID: sid,
      status: 'idle',
      ...(seq === null ? {} : { seq }),
      terminal_reason: reason,
      terminal
    }
  }
}

/** 仅带 `data.terminal`（无 source_type）的 terminal-bearing idle。 */
const dataOnlyTerminalIdleEvent = (sid: string, seq: number, eventId: string): Record<string, unknown> => ({
  id: eventId,
  type: 'session.idle',
  sessionID: sid,
  data: {
    sessionID: sid,
    status: 'idle',
    terminal: { event_id: eventId, seq, terminal_seq: seq, reason: 'completed', confirmed: true }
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

interface MirrorLogEntry {
  msg: string
  fields: Record<string, unknown>
}

/** 捕获 mirror 事件日志（器械自检：`source` 命中计数可复算）。 */
async function captureMirrorEventLogs(): Promise<MirrorLogEntry[]> {
  const { loggerService } = await import('@logger')
  const entries: MirrorLogEntry[] = []
  vi.spyOn(loggerService as unknown as { info: (...a: unknown[]) => void }, 'info').mockImplementation(
    (...args: unknown[]) => {
      if (args[0] === 'F20-MIRROR-DIAG evt' && args[1] && typeof args[1] === 'object') {
        entries.push({ msg: String(args[0]), fields: args[1] as Record<string, unknown> })
      }
    }
  )
  return entries
}

async function waitFor(predicate: () => boolean, timeoutMs = 2000): Promise<void> {
  const started = Date.now()
  while (!predicate()) {
    if (Date.now() - started > timeoutMs) throw new Error('waitFor timeout (observation did not occur)')
    await new Promise((resolve) => setTimeout(resolve, 5))
  }
}

describe('R15 W1-E2 mirror 消费终止事件', () => {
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

  it('R15-E2-A1 已 seed busy + 原生 session.terminal ⇒ mirror 立即清 busy（无 TTL 依赖 / 无回退 GET）', async () => {
    const mod = await loadModuleWithEnv()
    const logs = await captureMirrorEventLogs()
    mod.startStopBusyMirror()
    const router = installFetchRouter({ busy: () => jsonResponse({ data: ['ses_t1'] }) })

    await expect(mod.probeKernelBusyNearRealTime('ses_t1')).resolves.toBe(true)
    expect(router.busyFetches).toBe(1)
    const seeded = mod.__getKernelBusyMirrorSnapshotForTest()
    expect(seeded.ready).toBe(true)
    expect(seeded.busy).toContain('ses_t1')

    dispatchEvent(mod, nativeTerminalEvent('ses_t1', 7))

    // 主断言：事件驱动清 busy（快照直读 + 三态 probe 双证据）。
    const after = mod.__getKernelBusyMirrorSnapshotForTest()
    expect(after.busy).not.toContain('ses_t1')
    await expect(mod.probeKernelBusyNearRealTime('ses_t1')).resolves.toBe(false)
    // 无 TTL 依赖：全过程零新增 GET（若过期/回退会 +1）。
    expect(router.busyFetches).toBe(1)

    // 器械自检：终止分支确实命中（source=terminal 日志 > 0）。
    const terminalLogs = logs.filter((e) => e.fields.source === 'terminal')
    expect(terminalLogs.length).toBeGreaterThan(0)
    expect(terminalLogs[0].fields).toMatchObject({ sid: 'ses_t1', busy: false, seq: 7, terminalReason: 'completed' })
    console.info(
      '[R15-E2-SELFCHECK]',
      JSON.stringify({
        case: 'A1',
        terminalSourceHits: terminalLogs.length,
        busyBefore: seeded.busy,
        busyAfter: after.busy,
        busyFetches: router.busyFetches,
        seededAgeMs: Date.now() - after.seededAt
      })
    )
  }, 10_000)

  it('R15-E2-A2 compat terminal-bearing idle（source_type=session.terminal）⇒ 清 busy', async () => {
    const mod = await loadModuleWithEnv()
    const logs = await captureMirrorEventLogs()
    mod.startStopBusyMirror()
    const router = installFetchRouter({ busy: () => jsonResponse({ data: ['ses_t2'] }) })

    await expect(mod.probeKernelBusyNearRealTime('ses_t2')).resolves.toBe(true)
    dispatchEvent(mod, compatTerminalIdleEvent('ses_t2', 11, 'failed'))
    await expect(mod.probeKernelBusyNearRealTime('ses_t2')).resolves.toBe(false)
    expect(router.busyFetches).toBe(1)
    expect(mod.__getKernelBusyMirrorSnapshotForTest().busy).not.toContain('ses_t2')
    expect(logs.filter((e) => e.fields.source === 'idle_terminal').length).toBeGreaterThan(0)
  }, 10_000)

  it('R15-E2-A3 仅 data.terminal（无 source_type）的 idle ⇒ 同效清 busy', async () => {
    const mod = await loadModuleWithEnv()
    mod.startStopBusyMirror()
    installFetchRouter({ busy: () => jsonResponse({ data: ['ses_t3'] }) })

    await expect(mod.probeKernelBusyNearRealTime('ses_t3')).resolves.toBe(true)
    dispatchEvent(mod, dataOnlyTerminalIdleEvent('ses_t3', 3, 'evt_data_only_3'))
    await expect(mod.probeKernelBusyNearRealTime('ses_t3')).resolves.toBe(false)
  }, 10_000)

  it('R15-E2-B1 终止清 busy 后，同 sid 新 session.status(busy) ⇒ 重新加入（不封新 run）', async () => {
    const mod = await loadModuleWithEnv()
    mod.startStopBusyMirror()
    const router = installFetchRouter({ busy: () => jsonResponse({ data: ['ses_b1'] }) })

    await expect(mod.probeKernelBusyNearRealTime('ses_b1')).resolves.toBe(true)
    dispatchEvent(mod, nativeTerminalEvent('ses_b1', 20))
    await expect(mod.probeKernelBusyNearRealTime('ses_b1')).resolves.toBe(false)

    // 新 run：必须能重新加入（无 session 级 tombstone / 无「终止后忽略 busy」）。
    dispatchEvent(mod, statusEvent('ses_b1', 'busy'))
    await expect(mod.probeKernelBusyNearRealTime('ses_b1')).resolves.toBe(true)
    expect(mod.__getKernelBusyMirrorSnapshotForTest().busy).toContain('ses_b1')
    expect(router.busyFetches).toBe(1)
  }, 10_000)

  it('R15-E2-C1 同 terminal_event_id 重复帧 ⇒ 不误清新 run', async () => {
    const mod = await loadModuleWithEnv()
    const logs = await captureMirrorEventLogs()
    mod.startStopBusyMirror()
    installFetchRouter({ busy: () => jsonResponse({ data: ['ses_c1'] }) })

    await expect(mod.probeKernelBusyNearRealTime('ses_c1')).resolves.toBe(true)
    const terminal = nativeTerminalEvent('ses_c1', 30, 'completed', 'evt_c1_terminal')
    dispatchEvent(mod, terminal)
    await expect(mod.probeKernelBusyNearRealTime('ses_c1')).resolves.toBe(false)

    // 新 run 起来后，迟到重复帧（同 terminal id）不得清掉新 busy。
    dispatchEvent(mod, statusEvent('ses_c1', 'busy'))
    await expect(mod.probeKernelBusyNearRealTime('ses_c1')).resolves.toBe(true)
    dispatchEvent(mod, terminal)
    await expect(mod.probeKernelBusyNearRealTime('ses_c1')).resolves.toBe(true)
    expect(mod.__getKernelBusyMirrorSnapshotForTest().busy).toContain('ses_c1')
    expect(logs.filter((e) => e.fields.duplicate === true).length).toBeGreaterThan(0)
    console.info(
      '[R15-E2-SELFCHECK]',
      JSON.stringify({
        case: 'C1',
        duplicateHits: logs.filter((e) => e.fields.duplicate === true).length,
        terminalSourceHits: logs.filter((e) => e.fields.source === 'terminal').length
      })
    )
  }, 10_000)

  it('R15-E2-C2 低 seq 陈旧 terminal（不同 event id）⇒ 不误清新 run', async () => {
    const mod = await loadModuleWithEnv()
    const logs = await captureMirrorEventLogs()
    mod.startStopBusyMirror()
    installFetchRouter({ busy: () => jsonResponse({ data: ['ses_c2'] }) })

    await expect(mod.probeKernelBusyNearRealTime('ses_c2')).resolves.toBe(true)
    dispatchEvent(mod, nativeTerminalEvent('ses_c2', 40, 'completed', 'evt_c2_40'))
    await expect(mod.probeKernelBusyNearRealTime('ses_c2')).resolves.toBe(false)

    dispatchEvent(mod, statusEvent('ses_c2', 'busy'))
    await expect(mod.probeKernelBusyNearRealTime('ses_c2')).resolves.toBe(true)

    // 陈旧终止（seq 更小、不同 event id）⇒ 不产生证据。
    dispatchEvent(mod, nativeTerminalEvent('ses_c2', 39, 'completed', 'evt_c2_39'))
    await expect(mod.probeKernelBusyNearRealTime('ses_c2')).resolves.toBe(true)
    expect(mod.__getKernelBusyMirrorSnapshotForTest().lastTerminalSeq.ses_c2).toBe(40)
    expect(logs.filter((e) => e.fields.stale === true).length).toBeGreaterThan(0)

    // 更高 seq 的终止 ⇒ 正常生效（守卫非「一律拒绝」）。
    dispatchEvent(mod, nativeTerminalEvent('ses_c2', 41, 'completed', 'evt_c2_41'))
    await expect(mod.probeKernelBusyNearRealTime('ses_c2')).resolves.toBe(false)
    console.info(
      '[R15-E2-SELFCHECK]',
      JSON.stringify({
        case: 'C2',
        staleHits: logs.filter((e) => e.fields.stale === true).length,
        lastTerminalSeq: mod.__getKernelBusyMirrorSnapshotForTest().lastTerminalSeq.ses_c2
      })
    )
  }, 10_000)

  it('R15-E2-C3 seq 不可得 ⇒ 按流序接受、日志 seq=null，且后续 busy 仍可加入', async () => {
    const mod = await loadModuleWithEnv()
    const logs = await captureMirrorEventLogs()
    mod.startStopBusyMirror()
    installFetchRouter({ busy: () => jsonResponse({ data: ['ses_c3'] }) })

    await expect(mod.probeKernelBusyNearRealTime('ses_c3')).resolves.toBe(true)
    dispatchEvent(mod, nativeTerminalEvent('ses_c3', null, 'completed', 'evt_c3_noseq'))
    await expect(mod.probeKernelBusyNearRealTime('ses_c3')).resolves.toBe(false)

    const nullSeqLog = logs.find((e) => e.fields.sid === 'ses_c3' && e.fields.source === 'terminal')
    expect(nullSeqLog).toBeDefined()
    expect(nullSeqLog?.fields.seq).toBeNull()
    console.info(
      '[R15-E2-SELFCHECK]',
      JSON.stringify({
        case: 'C3',
        terminalSourceHits: logs.filter((e) => e.fields.source === 'terminal').length,
        nullSeqLogSeq: nullSeqLog ? nullSeqLog.fields.seq : 'MISSING'
      })
    )

    // B 判据在 seq 不可得时仍必须成立（不得因无 seq 封口）。
    dispatchEvent(mod, statusEvent('ses_c3', 'busy'))
    await expect(mod.probeKernelBusyNearRealTime('ses_c3')).resolves.toBe(true)
  }, 10_000)

  it('R15-E2-D1 unknown / 未识别状态 ⇒ 不产生任何证据（不构造 idle）', async () => {
    const mod = await loadModuleWithEnv()
    mod.startStopBusyMirror()
    installFetchRouter({ busy: () => jsonResponse({ data: ['ses_d1'] }) })

    await expect(mod.probeKernelBusyNearRealTime('ses_d1')).resolves.toBe(true)
    dispatchEvent(mod, statusEvent('ses_d1', 'unknown'))
    dispatchEvent(mod, statusEvent('ses_d1', 'starting'))
    dispatchEvent(mod, { type: 'session.idle', sessionID: 'ses_d1', data: { sessionID: 'ses_d1' } })
    await expect(mod.probeKernelBusyNearRealTime('ses_d1')).resolves.toBe(true)
    expect(mod.__getKernelBusyMirrorSnapshotForTest().busy).toContain('ses_d1')
  }, 10_000)

  it('R15-E2-E1 seeding 窗口内 terminal ⇒ 作为 pending delta 参与叠加（陈旧快照不覆盖）', async () => {
    const mod = await loadModuleWithEnv()
    let releaseSeed: ((response: Response) => void) | null = null
    const seedGate = new Promise<Response>((resolve) => {
      releaseSeed = resolve
    })
    const router = installFetchRouter({ busy: () => seedGate })
    mod.startStopBusyMirror()

    const seeding = mod.getKernelBusySessionIds()
    await waitFor(() => router.busyFetches === 1)
    // 器械自检：确实处于 seed 在途窗口。
    expect(mod.__getKernelBusyMirrorSnapshotForTest().seeding).toBe(true)

    dispatchEvent(mod, nativeTerminalEvent('ses_e1', 50, 'completed', 'evt_e1_50'))
    expect(mod.__getKernelBusyMirrorSnapshotForTest().busy).not.toContain('ses_e1')

    // 快照仍报 busy（陈旧）——delta 必须胜过快照。
    // 类型层面收窄（E4 typecheck TS2349）：executor 内赋值不被流分析追踪，`releaseSeed` 在此被窄化为 `null`；
    // 断言为原联合类型后再作可选调用——运行期语义不变（null 时仍为 no-op）。
    const release = releaseSeed as ((response: Response) => void) | null
    release?.(jsonResponse({ data: ['ses_e1'] }))
    await seeding

    const snap = mod.__getKernelBusyMirrorSnapshotForTest()
    expect(snap.ready).toBe(true)
    expect(snap.seeding).toBe(false)
    expect(snap.busy).not.toContain('ses_e1')
    await expect(mod.probeKernelBusyNearRealTime('ses_e1')).resolves.toBe(false)
    console.info(
      '[R15-E2-SELFCHECK]',
      JSON.stringify({
        case: 'E1',
        seedingDeltaApplied: !snap.busy.includes('ses_e1'),
        ready: snap.ready,
        seeding: snap.seeding,
        busy: snap.busy
      })
    )
  }, 10_000)

  it('R15-E2-F1 EUREKA_STOP_BUSY_PUSH=off ⇒ 终止事件零挂锚（逐字节回退 coalesced）', async () => {
    const mod = await loadModuleWithEnv({ EUREKA_STOP_BUSY_PUSH: 'off', EUREKA_STOP_BUSY_COALESCE_MS: 'off' })
    mod.startStopBusyMirror()
    const router = installFetchRouter({ busy: () => jsonResponse({ data: ['ses_f1'] }) })

    dispatchEvent(mod, nativeTerminalEvent('ses_f1', 60, 'completed', 'evt_f1_60'))
    const snap = mod.__getKernelBusyMirrorSnapshotForTest()
    expect(snap.ready).toBe(false)
    expect(snap.busy).not.toContain('ses_f1')

    // 回退路径：每次取数走 coalesced（真实桥响应），mirror 不参与。
    await expect(mod.probeKernelBusyNearRealTime('ses_f1')).resolves.toBe(true)
    await expect(mod.probeKernelBusyNearRealTime('ses_f1')).resolves.toBe(true)
    expect(router.busyFetches).toBe(2)
  }, 10_000)
})
