/**
 * F702 面-D · D6 生产装配点（U-1=A，人类 2026-11-26 裁决）：经 `AgentChat` 收口点的 canonical
 * terminal 消费回归。
 *
 * 装配点 = `AgentChat.tsx` 既有序时反查收口点（`getGovernanceChildStatus` 旁）新增的
 * `probeCanonicalTerminalIngest`（`window.api.agentSessionStream.getKernelSessionState` 既有通路；
 * 不新建桥/主进程/IPC）。本套件直接驱动该导出，证明「注入 canonical terminal 经该 caller →
 * 状态机进 terminal（非 settling）；runId 门仍成立；fail-closed 不冒充终态」。
 *
 * 装置：renderer（jsdom）纯逻辑（只导入/调用 caller，不挂载 React 树）。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

// 本套件只导入 `AgentChat` 以取得真导出 `probeCanonicalTerminalIngest`（不挂载 React 树）。
// 为控制 RSS（<2048MB 装置门），截断与接线无关的重型 UI 依赖（ide-panel/xterm 等）。
vi.mock('@renderer/pages/agents/idePanelHost', () => ({ IdePanelDock: () => null }))
vi.mock('@ide-panel/governance', () => ({ GOV_BLOCK_CLASS: '', GOV_VISUAL: {} }))

import { probeCanonicalTerminalIngest } from '@renderer/pages/agents/AgentChat'

import { resetCanonicalTerminalMetrics, subagentStateRegistry } from '../subagentState'

// ============ V2 SessionStateView 夹具（形状对齐 public/terminal 1.1.0） ============
const baseTerminal = (overrides: Record<string, unknown> = {}): Record<string, unknown> => ({
  schema_version: '1.1.0',
  session_id: 'ses_wire',
  status: 'confirmed',
  transaction_id: 'tx-wire-1',
  terminal_id: 'term-wire-1',
  terminal_event_id: 'evt-wire-1',
  reason: 'completed',
  cause: null,
  error_code: null,
  forced: false,
  accepted_at: '2026-11-26T10:00:00Z',
  terminal_at: '2026-11-26T10:00:01Z',
  confirmed_at: '2026-11-26T10:00:02Z',
  seq: 7,
  fencing_token: 3,
  run_start_seq: 5,
  scope: {
    kind: 'node',
    digest: 'sha256:abcdef01',
    targets_total: 1,
    confirmed: 1,
    failed: 0,
    missing: 0,
    targets: [{ id: 'n1', status: 'confirmed' }]
  },
  cascade: { policy: 'all_in_scope', ordering: 'independent', complete: true },
  integrity: 'verified',
  confirmed: true,
  source: 'kernel',
  stale: false,
  observed_at: '2026-11-26T10:00:03Z',
  ...overrides
})

const baseView = (
  termOverrides: Record<string, unknown> = {},
  viewOverrides: Record<string, unknown> = {}
): Record<string, unknown> => ({
  schema_version: '1.1.0',
  session_id: 'ses_wire',
  state_seq: 7,
  run_start_seq: 5,
  state: 'terminal',
  active: false,
  active_executor: null,
  last_event_seq: 7,
  last_event_id: 'evt-wire-1',
  terminal: baseTerminal(termOverrides),
  terminal_confirmed: true,
  accepted_at: '2026-11-26T10:00:00Z',
  confirmed_at: '2026-11-26T10:00:02Z',
  fencing_token: 3,
  lease_valid: true,
  unavailable_reason: null,
  source: 'kernel',
  stale: false,
  observed_at: '2026-11-26T10:00:03Z',
  ...viewOverrides
})

// ============ window.api 桩（getKernelSessionState = 既有通路；不新增通道） ============
type StreamStub = {
  getKernelSessionState?: (
    id: string
  ) => Promise<{ ok: true; data: Record<string, unknown> } | { ok: false; error: string; code?: string }>
}

const installStreamApi = (stub: StreamStub): void => {
  const w = window as unknown as { api?: { agentSessionStream?: StreamStub } }
  w.api = { ...(w.api ?? {}), agentSessionStream: stub }
}

const restoreWindowApi = (): void => {
  const w = window as unknown as { api?: unknown }
  delete w.api
}

const flush = async (): Promise<void> => {
  await Promise.resolve()
  await Promise.resolve()
  await new Promise((r) => setTimeout(r, 0))
}

describe('D6 生产装配点：canonical terminal 经 AgentChat caller → terminal', () => {
  beforeEach(() => {
    subagentStateRegistry.clear()
    resetCanonicalTerminalMetrics()
  })
  afterEach(() => {
    restoreWindowApi()
    subagentStateRegistry.clear()
    resetCanonicalTerminalMetrics()
  })

  it('注入 canonical terminal 经 caller ⇒ registry 进 succeeded（非 settling）', async () => {
    installStreamApi({ getKernelSessionState: async () => ({ ok: true, data: baseView() }) })
    subagentStateRegistry.observeCanonicalRun('child-wire', 5)
    subagentStateRegistry.driveTo('child-wire', 'running')

    const seen: string[] = []
    const off = subagentStateRegistry.subscribe((rec) => seen.push(rec.state))

    probeCanonicalTerminalIngest('child-wire', 1_000_000)
    await flush()
    off()

    expect(subagentStateRegistry.get('child-wire').state).toBe('succeeded')
    expect(subagentStateRegistry.project('child-wire').isTerminal).toBe(true)
    expect(seen, '器械自检：订阅者确实收到终态').toContain('succeeded')
    expect(seen).not.toContain('settling')
    expect(() => expect(seen).toContain('settling')).toThrow()
  })

  it('runId 门仍成立：caller 收到旧 run terminal ⇒ 不封新 run（保持 running）', async () => {
    // 旧 run（run_start_seq=3）经 caller 注入；registry 已观测当前 run=5。
    installStreamApi({
      getKernelSessionState: async () => ({
        ok: true,
        data: baseView({ run_start_seq: 3, seq: 3, terminal_event_id: 'evt-old' }, { run_start_seq: 3 })
      })
    })
    subagentStateRegistry.observeCanonicalRun('child-wire', 5)
    subagentStateRegistry.driveTo('child-wire', 'running')

    probeCanonicalTerminalIngest('child-wire', 1_000_000)
    await flush()

    expect(subagentStateRegistry.get('child-wire').state).toBe('running')
    expect(subagentStateRegistry.canonicalTerminalMetrics().rejectedOldRun).toBe(1)
  })

  it('fail-closed：caller 收到 {ok:false} / 无 API ⇒ 不结算（既有 Madoka 兜底不变）', async () => {
    // {ok:false}
    installStreamApi({ getKernelSessionState: async () => ({ ok: false, error: 'shape' }) })
    subagentStateRegistry.driveTo('child-wire', 'running')
    probeCanonicalTerminalIngest('child-wire', 1_000_000)
    await flush()
    expect(subagentStateRegistry.get('child-wire').state).toBe('running')

    // 无 API（缺方法）
    installStreamApi({})
    probeCanonicalTerminalIngest('child-wire', 1_000_000)
    await flush()
    expect(subagentStateRegistry.get('child-wire').state).toBe('running')
  })
})
