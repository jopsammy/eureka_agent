// F702 面-D · B5/G20 面-B 修复 · 叶 H2（completion settle）
//
// 根因（refine，lead live 复盘 2026-11-27 01:08 dev-15）：
//   原生 terminal pump 的「合成早投影」先于 durable 文本到达——
//   `session.status`（canonical:true, status:"idle", state:"terminal"）与
//   `session.idle`（legacy:true, source_type:"session.terminal"）。
//   若据此 settle，turn-listener 会 DROP 随后到达的 durable `part.text`/text 帧。
//   只有 durable compat `session.idle`（source_type=session.terminal，无 legacy）
//   在文本之后到达，才是正确 settle 信号。
//
// 红先证（两跑制）：先在「上一版代码」跑新断言抓 RED（legacy idle / canonical status
//   ⇒ 当前会 true），再改产品代码转 GREEN。
// 回归：durable 终止仍 settle；非 canonical status 回退仍有效；step.ended/failed 不变。
//
// 模块加载纪律参照同目录 EurekaAgentService.d10SettledReconcile.test.ts。

import { describe, expect, it, vi } from 'vitest'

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

async function loadService(): Promise<{ mod: Mod; service: InstanceType<Mod['default']> }> {
  vi.resetModules()
  const mod = await import('../EurekaAgentService')
  const { resetBeforeFirstPromptHandlers } = await import('../../../idepanel/sessionBaseline')
  resetBeforeFirstPromptHandlers()
  return { mod, service: new mod.default() }
}

/** 直连私有判定：`(svc as any).isTurnComplete(event, sid)`。 */
async function isComplete(event: Record<string, unknown>, sid = 'ses_h2'): Promise<boolean> {
  const { service } = await loadService()
  return (service as unknown as { isTurnComplete: (e: Record<string, unknown>, s: string) => boolean }).isTurnComplete(
    event,
    sid
  )
}

/** TX-MAP durable compat 输出：`session.idle` + source_type（无 legacy）。 */
const durableCompatIdleEvent = (sid: string, seq: number): Record<string, unknown> => ({
  id: `evt_compat_${sid}_${seq}`,
  type: 'session.idle',
  source_type: 'session.terminal',
  sessionID: sid,
  seq,
  terminal_reason: 'completed',
  terminal: { event_id: `evt_compat_${sid}_${seq}`, seq, terminal_seq: seq, reason: 'completed', confirmed: true },
  data: {
    sessionID: sid,
    status: 'idle',
    seq,
    terminal: { event_id: `evt_compat_${sid}_${seq}`, seq, terminal_seq: seq, reason: 'completed', confirmed: true }
  }
})

/** 原生 terminal pump 的合成早投影 idle：同 shape 但带 `legacy:true`。 */
const nativeLegacyIdleEvent = (sid: string, seq: number): Record<string, unknown> => ({
  ...durableCompatIdleEvent(sid, seq),
  legacy: true
})

/** 仅带 `data.terminal`（无 source_type / 无 legacy）的 durable terminal-bearing idle。 */
const dataOnlyTerminalIdleEvent = (sid: string, seq: number): Record<string, unknown> => ({
  id: `evt_data_only_${sid}_${seq}`,
  type: 'session.idle',
  sessionID: sid,
  data: {
    sessionID: sid,
    status: 'idle',
    terminal: { event_id: `evt_data_only_${sid}_${seq}`, seq, terminal_seq: seq, reason: 'completed', confirmed: true }
  }
})

/** 核原生 durable `session.terminal`（无 legacy / canonical）。 */
const durableNativeTerminalEvent = (sid: string, seq: number): Record<string, unknown> => ({
  id: `evt_terminal_${sid}_${seq}`,
  type: 'session.terminal',
  sessionID: sid,
  seq,
  terminal_seq: seq,
  terminal_reason: 'completed',
  data: { sessionID: sid, seq, terminal_seq: seq, terminal_reason: 'completed' }
})

describe('H2/B5-G20 completion settle（合成早投影排除，durable 才 settle）', () => {
  it('durable compat idle（source_type=session.terminal，无 legacy）⇒ true', async () => {
    await expect(isComplete(durableCompatIdleEvent('ses_h2', 11))).resolves.toBe(true)
  })

  it('durable 仅 data.terminal（无 source_type/legacy）⇒ true', async () => {
    await expect(isComplete(dataOnlyTerminalIdleEvent('ses_h2', 3))).resolves.toBe(true)
  })

  it('durable session.terminal（原生 envelope，无 legacy/canonical）⇒ true', async () => {
    await expect(isComplete(durableNativeTerminalEvent('ses_h2', 7))).resolves.toBe(true)
  })

  it('RED native legacy idle（合成早投影 legacy:true）⇒ false', async () => {
    await expect(isComplete(nativeLegacyIdleEvent('ses_h2', 11))).resolves.toBe(false)
  })

  it('RED canonical native status（canonical:true, idle/terminal）⇒ false', async () => {
    await expect(
      isComplete({
        type: 'session.status',
        sessionID: 'ses_h2',
        canonical: true,
        status: 'idle',
        state: 'terminal',
        data: { status: 'idle', state: 'terminal' }
      })
    ).resolves.toBe(false)
  })

  it('非 canonical session.status {status:idle} ⇒ true（kernel 回退）', async () => {
    await expect(isComplete({ type: 'session.status', sessionID: 'ses_h2', data: { status: 'idle' } })).resolves.toBe(
      true
    )
  })

  it('非 canonical session.status {status:terminal} ⇒ true', async () => {
    await expect(
      isComplete({ type: 'session.status', sessionID: 'ses_h2', data: { status: 'terminal' } })
    ).resolves.toBe(true)
  })

  it('非 canonical session.status {state:terminal} ⇒ true', async () => {
    await expect(isComplete({ type: 'session.status', sessionID: 'ses_h2', data: { state: 'terminal' } })).resolves.toBe(
      true
    )
  })

  it('session.status {status:busy} ⇒ false', async () => {
    await expect(isComplete({ type: 'session.status', sessionID: 'ses_h2', data: { status: 'busy' } })).resolves.toBe(
      false
    )
  })

  it('step.ended {finish:tool-calls} ⇒ false', async () => {
    await expect(
      isComplete({ type: 'session.next.step.ended', sessionID: 'ses_h2', data: { finish: 'tool-calls' } })
    ).resolves.toBe(false)
  })

  it('step.ended {finish:stop} ⇒ true', async () => {
    await expect(
      isComplete({ type: 'session.next.step.ended', sessionID: 'ses_h2', data: { finish: 'stop' } })
    ).resolves.toBe(true)
  })

  it('step.failed ⇒ true', async () => {
    await expect(isComplete({ type: 'session.next.step.failed', sessionID: 'ses_h2' })).resolves.toBe(true)
  })

  it('守卫 事件 sessionID 不匹配 ⇒ false（即使为 durable 终止事件）', async () => {
    await expect(isComplete(durableCompatIdleEvent('ses_other', 5), 'ses_h2')).resolves.toBe(false)
  })
})
