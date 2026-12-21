/**
 * anyaforger-full-wiring U1a · subagentState canonical 三态对齐测试。
 *
 * 判据：
 * - `interrupted(resumable=true)` → blocked（自动续跑等待/可重开；非终态；与 resumed 帧自洽）——不压成 cancelled。
 * - `interrupted(resumable=false)` → cancelled（用户显式 stop 永久取消）。
 * - `interrupted(resumable=null/未显式)` → 不臆测永久（映射 null 或 legacy 兼容边界明确）。
 * - registry `ingestMadokaStatus`/`reopenMadokaStatus` 透传三态；既有 legacy 单参行为不破坏。
 * - canonical terminal：`terminal_resumable` 三态消费（legacy 无字段保留 cancelled 兼容）。
 * - SubagentState `unknown` 终态（registry 可逆未判定）与 lifecycle 未判定边界显式区分。
 */
import { describe, expect, it } from 'vitest'

import {
  SubagentStateRegistry,
  deriveProjections,
  mapCanonicalTerminal,
  mapInterruptedStatus,
  mapMadokaStatus,
  readCanonicalResumable
} from '../subagentState'

const baseTerminal = (overrides: Record<string, unknown> = {}): Record<string, unknown> => ({
  schema_version: '1.1.0',
  session_id: 'ses_canon_axes',
  status: 'confirmed',
  transaction_id: 'tx-1',
  terminal_id: 'term-1',
  terminal_event_id: 'evt-1',
  reason: 'interrupted',
  cause: null,
  error_code: null,
  forced: false,
  accepted_at: '2026-12-15T09:00:00Z',
  terminal_at: '2026-12-15T09:00:01Z',
  confirmed_at: '2026-12-15T09:00:02Z',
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
  observed_at: '2026-12-15T09:00:03Z',
  ...overrides
})

const viewWith = (terminalOverrides: Record<string, unknown> = {}, viewOverrides: Record<string, unknown> = {}) => ({
  schema_version: '1.4.0',
  session_id: 'ses_canon_axes',
  state_seq: 7,
  run_start_seq: 5,
  state: 'terminal',
  active: false,
  active_executor: null,
  last_event_seq: 7,
  last_event_id: 'evt-1',
  terminal: baseTerminal(terminalOverrides),
  terminal_confirmed: true,
  accepted_at: '2026-12-15T09:00:00Z',
  confirmed_at: '2026-12-15T09:00:02Z',
  fencing_token: 3,
  lease_valid: true,
  unavailable_reason: null,
  source: 'kernel',
  stale: false,
  observed_at: '2026-12-15T09:00:03Z',
  ...viewOverrides
})

describe('mapInterruptedStatus / mapMadokaStatus 三态', () => {
  it('resumable=true → blocked（自动续跑等待/可重开，非终态）', () => {
    expect(mapInterruptedStatus(true)).toEqual({ to: 'blocked' })
    expect(mapMadokaStatus('interrupted', true)).toEqual({ to: 'blocked' })
    expect(deriveProjections('blocked').isTerminal).toBe(false)
    expect(deriveProjections('blocked').isRunning).toBe(false)
  })

  it('resumable=false → cancelled（用户显式 stop 永久取消）', () => {
    expect(mapInterruptedStatus(false)).toEqual({ to: 'cancelled' })
    expect(mapMadokaStatus('interrupted', false)).toEqual({ to: 'cancelled' })
  })

  it('resumable=null/undefined → 不可判定不臆测永久（null 映射；不落 cancelled/unknown 终态）', () => {
    expect(mapInterruptedStatus(null)).toBeNull()
    expect(mapInterruptedStatus(undefined)).toBeNull()
    expect(mapMadokaStatus('interrupted', null)).toBeNull()
    expect(mapMadokaStatus('interrupted', null)).not.toEqual({ to: 'cancelled' })
    expect(mapMadokaStatus('interrupted', null)).not.toEqual({ to: 'unknown' })
  })

  it('既有 legacy 单参同表兼容保留（不破坏三源同表/幂等基线）', () => {
    expect(mapMadokaStatus('interrupted')).toEqual({ to: 'cancelled' })
    expect(mapMadokaStatus('running')).toEqual({ to: 'running' })
    expect(mapMadokaStatus('bogus')).toBeNull()
  })
})

describe('readCanonicalResumable（axes 优先 + 顶层/别名）', () => {
  it('axes.terminal_resumable 权威优先于顶层 terminal_resumable/resumable', () => {
    expect(
      readCanonicalResumable({
        terminal_resumable: false,
        resumable: false,
        axes: { terminal_resumable: true }
      })
    ).toBe(true)
    expect(
      readCanonicalResumable({
        resumable: true,
        axes: { terminal_resumable: null }
      })
    ).toBeNull()
  })

  it('无 axes 时依次读 terminal_resumable → resumable；缺失 = undefined（legacy 兼容边界）', () => {
    expect(readCanonicalResumable({ terminal_resumable: null })).toBeNull()
    expect(readCanonicalResumable({ terminal_resumable: false })).toBe(false)
    expect(readCanonicalResumable({ resumable: true })).toBe(true)
    expect(readCanonicalResumable({})).toBeUndefined()
    expect(readCanonicalResumable(null)).toBeUndefined()
  })
})

describe('registry 三态透传（interrupted resumable）', () => {
  it('resumable=true ⇒ blocked（非终态）且 resumed 可续接回 running', () => {
    const reg = new SubagentStateRegistry({ now: () => 1_000_000 })
    reg.driveTo('c-true', 'running')
    reg.ingestMadokaStatus('c-true', 'interrupted', undefined, true)
    expect(reg.get('c-true').state).toBe('blocked')
    expect(reg.project('c-true').isTerminal).toBe(false)
    // 与 resumed 帧自洽：重开原语可把等待态重新驱动回 running。
    reg.reopenMadokaStatus('c-true', 'running')
    expect(reg.get('c-true').state).toBe('running')
    expect(reg.project('c-true').isRunning).toBe(true)
  })

  it('resumable=false ⇒ cancelled 终态（用户显式 stop 永久）', () => {
    const reg = new SubagentStateRegistry({ now: () => 1_000_000 })
    reg.driveTo('c-false', 'running')
    reg.ingestMadokaStatus('c-false', 'interrupted', undefined, false)
    expect(reg.get('c-false').state).toBe('cancelled')
    expect(reg.project('c-false').isTerminal).toBe(true)
  })

  it('resumable=null ⇒ 不转终态（保持 running；不可判定不臆测永久）', () => {
    const reg = new SubagentStateRegistry({ now: () => 1_000_000 })
    reg.driveTo('c-null', 'running')
    reg.ingestMadokaStatus('c-null', 'interrupted', undefined, null)
    expect(reg.get('c-null').state).toBe('running')
    expect(reg.project('c-null').isTerminal).toBe(false)
  })

  it('legacy 单参 ingestMadokaStatus("interrupted") 保留原语义（cancelled）', () => {
    const reg = new SubagentStateRegistry({ now: () => 1_000_000 })
    reg.driveTo('c-legacy', 'running')
    reg.ingestMadokaStatus('c-legacy', 'interrupted')
    expect(reg.get('c-legacy').state).toBe('cancelled')
  })
})

describe('canonical terminal 三态消费（mapCanonicalTerminal / ingest）', () => {
  it('terminal_resumable=true ⇒ mapping.to=blocked（非 cancelled），registry 进等待非终态', () => {
    const view = viewWith({ reason: 'interrupted' }, { terminal_resumable: true })
    const m = mapCanonicalTerminal(view)
    expect(m?.interrupted).toBe(true)
    expect(m?.resumable).toBe(true)
    expect(m?.to).toBe('blocked')
    const reg = new SubagentStateRegistry({ now: () => 1_000_000 })
    reg.observeCanonicalRun('ct-true', 5)
    reg.driveTo('ct-true', 'running')
    const r = reg.ingestCanonicalTerminal('ct-true', view)
    expect(r.accepted).toBe(true)
    expect(reg.get('ct-true').state).toBe('blocked')
    expect(reg.project('ct-true').isTerminal).toBe(false)
  })

  it('terminal_resumable=false ⇒ cancelled 终态', () => {
    const view = viewWith({ reason: 'interrupted' }, { terminal_resumable: false })
    const m = mapCanonicalTerminal(view)
    expect(m?.resumable).toBe(false)
    expect(m?.to).toBe('cancelled')
    const reg = new SubagentStateRegistry({ now: () => 1_000_000 })
    reg.observeCanonicalRun('ct-false', 5)
    reg.driveTo('ct-false', 'running')
    const r = reg.ingestCanonicalTerminal('ct-false', view)
    expect(r.accepted).toBe(true)
    expect(reg.get('ct-false').state).toBe('cancelled')
  })

  it('terminal_resumable=null（显式）⇒ 不臆测永久取消（非 cancelled，保持等待非终态）', () => {
    const m = mapCanonicalTerminal(viewWith({ reason: 'interrupted' }, { terminal_resumable: null }))
    expect(m?.resumable).toBeNull()
    expect(m?.to).not.toBe('cancelled')
    expect(m?.to).toBe('blocked')
  })

  it('legacy terminal 无 terminal_resumable 字段 ⇒ 保留既有 cancelled 兼容（不破坏 D6 基线）', () => {
    const m = mapCanonicalTerminal(viewWith({ reason: 'interrupted' }))
    expect(m?.resumable).toBeUndefined()
    expect(m?.to).toBe('cancelled')
  })

  it('axes.terminal_resumable 在场为权威（优先于顶层/terminal 同名字段）', () => {
    const m = mapCanonicalTerminal(
      viewWith(
        { reason: 'interrupted', terminal_resumable: false },
        {
          axes: {
            lifecycle: 'interrupted',
            liveness: null,
            suspend_kind: null,
            transport: 'normal',
            terminal_resumable: true
          }
        }
      )
    )
    expect(m?.resumable).toBe(true)
    expect(m?.to).toBe('blocked')
  })
})

describe('unknown 终态 vs lifecycle 未判定边界显式', () => {
  it('SubagentState unknown 是 registry 可逆终态（非死亡），不承担 lifecycle 判定', () => {
    expect(deriveProjections('unknown').isTerminal).toBe(true)
    // 不可判定中断映射到 null，而不是 unknown 终态（不借 unknown 冒充不可判定）。
    expect(mapMadokaStatus('interrupted', null)).toBeNull()
  })
})
