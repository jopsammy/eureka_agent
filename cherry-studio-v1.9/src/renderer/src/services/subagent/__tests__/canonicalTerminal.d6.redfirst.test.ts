/**
 * F702 面-D · D6 红先证（两跑制之 RED）：反事实断言必须产出 `AssertionError`。
 *
 * 目的（rules-MDLT §五-1）：证明 D6 判据**非恒真**——若实现退化为「错误行为」，正向断言必然
 * 抛 `AssertionError`。本文件不复述正向判据（见 canonicalTerminal.d6.test.ts），只逐条捕获
 * 「期望错误行为 → 抛错」的 `error.name`，机械确认其为 `AssertionError`。
 *
 * 判据锚：
 *  - 旧 run 不得封新 run（runId 门）；
 *  - canonical terminal 必须直达终态（不得停留在 settling）；
 *  - 12/14 形状漂移必须 fail-closed（不得落终态）；
 *  - run 标识缺失必须 fail-closed（不得静默放行）。
 */
import { describe, expect, it } from 'vitest'

import { mapCanonicalTerminal, SubagentStateRegistry } from '../subagentState'

const baseTerminal = (overrides: Record<string, unknown> = {}): Record<string, unknown> => ({
  schema_version: '1.1.0',
  session_id: 'ses_red',
  status: 'confirmed',
  transaction_id: 'tx-red-1',
  terminal_id: 'term-red-1',
  terminal_event_id: 'evt-red-1',
  reason: 'completed',
  cause: null,
  error_code: null,
  forced: false,
  accepted_at: '2026-11-26T09:00:00Z',
  terminal_at: '2026-11-26T09:00:01Z',
  confirmed_at: '2026-11-26T09:00:02Z',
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
  observed_at: '2026-11-26T09:00:03Z',
  ...overrides
})

const baseView = (
  termOverrides: Record<string, unknown> = {},
  viewOverrides: Record<string, unknown> = {}
): Record<string, unknown> => ({
  schema_version: '1.1.0',
  session_id: 'ses_red',
  state_seq: 7,
  run_start_seq: 5,
  state: 'terminal',
  active: false,
  active_executor: null,
  last_event_seq: 7,
  last_event_id: 'evt-red-1',
  terminal: baseTerminal(termOverrides),
  terminal_confirmed: true,
  accepted_at: '2026-11-26T09:00:00Z',
  confirmed_at: '2026-11-26T09:00:02Z',
  fencing_token: 3,
  lease_valid: true,
  unavailable_reason: null,
  source: 'kernel',
  stale: false,
  observed_at: '2026-11-26T09:00:03Z',
  ...viewOverrides
})

const runningView = (runStartSeq: number): Record<string, unknown> =>
  baseView(
    {
      status: 'none',
      confirmed: false,
      integrity: 'unverified',
      reason: null,
      seq: null,
      terminal_id: null,
      terminal_event_id: null,
      transaction_id: null,
      confirmed_at: null,
      run_start_seq: runStartSeq
    },
    { state: 'running', active: true, terminal_confirmed: false, run_start_seq: runStartSeq }
  )

/** 捕获正向断言在错误期望下是否抛 `AssertionError`。返回 error.name（无抛 = null）。 */
const captureAssertionErrorName = (fn: () => void): string | null => {
  try {
    fn()
    return null
  } catch (e) {
    return e instanceof Error ? e.name : typeof e
  }
}

describe('D6 RED-first：错误行为必抛 AssertionError（判据非恒真）', () => {
  it('RED-1 旧 run 门：旧 terminal 若封新 run ⇒ 其 state==succeeded 断言必抛 AssertionError', () => {
    const reg = new SubagentStateRegistry({ now: () => 1 })
    reg.ingestCanonicalTerminal('r', runningView(5))
    reg.driveTo('r', 'running')
    reg.ingestCanonicalTerminal('r', baseView({ run_start_seq: 3, seq: 3 }, { run_start_seq: 3 }))
    // 正确 = 仍在 running；错误期望（succeeded）必须抛 AssertionError。
    const name = captureAssertionErrorName(() => expect(reg.get('r').state).toBe('succeeded'))
    expect(name).toBe('AssertionError')
  })

  it('RED-2 直达终态：若把对外状态停留在 settling ⇒ state==settling 断言必抛 AssertionError', () => {
    const reg = new SubagentStateRegistry({ now: () => 1 })
    reg.observeCanonicalRun('r', 5)
    reg.driveTo('r', 'running')
    reg.ingestCanonicalTerminal('r', baseView())
    const name = captureAssertionErrorName(() => expect(reg.get('r').state).toBe('settling'))
    expect(name).toBe('AssertionError')
  })

  it('RED-3 12/14 形状漂移：若被接受（落终态）⇒ state==succeeded 断言必抛 AssertionError', () => {
    const reg = new SubagentStateRegistry({ now: () => 1 })
    reg.driveTo('r', 'running')
    reg.ingestCanonicalTerminal('r', baseView({ transaction_id: null, fencing_token: null }))
    const name = captureAssertionErrorName(() => expect(reg.get('r').state).toBe('succeeded'))
    expect(name).toBe('AssertionError')
    // 纯映射同样反向锚定：漂移视图不得产出终态。
    expect(mapCanonicalTerminal(baseView({ transaction_id: null, fencing_token: null }))).toBeNull()
  })

  it('RED-4 缺 run 标识：若静默放行（落终态）⇒ state==succeeded 断言必抛 AssertionError', () => {
    const reg = new SubagentStateRegistry({ now: () => 1 })
    reg.driveTo('r', 'running')
    reg.ingestCanonicalTerminal('r', baseView({ run_start_seq: null }, { run_start_seq: null }))
    const name = captureAssertionErrorName(() => expect(reg.get('r').state).toBe('succeeded'))
    expect(name).toBe('AssertionError')
  })
})
