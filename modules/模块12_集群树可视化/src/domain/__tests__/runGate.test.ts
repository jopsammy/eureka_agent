/**
 * F701-a INT-W17 · V2 confirmed fact run 门（1C `run_start_seq` + 极性 A′）
 *
 * 两跑制（红先证 / 反事实对照）：
 * - 默认（`RUN_GATE_IMPL` / `COMPLETED_MAP_IMPL` 未设）→ 断言产品实现；必须全绿。
 * - `RUN_GATE_IMPL=bad` → 注入**旧门行为**（任何 fact 都视为 active/merge），
 *   P3 / P5 / P8 / P12 / null 必须变红；若 bad 下仍绿 ⇒ 判据恒真（D-T1），本组判据作废。
 * - `COMPLETED_MAP_IMPL=bad` → 注入反事实映射（completed → cancelled），
 *   `RG-COMPLETED-B` 必须变红（I-3=B 禁止该映射）。
 *
 * 纪律：只覆盖 domain 纯函数与 barrel 导出面；不测视图层、不跑 live、不改 cherry/public。
 */
import { describe, expect, it } from 'vitest'

import * as domain from '../index'
import type {
  V2RunGateDecision as PublicRunGateDecision,
  V2RunGateFactLike as PublicRunGateFactLike,
  V2RunGateInput as PublicRunGateInput,
  V2RunGateRunAffiliation as PublicRunGateRunAffiliation,
  V2RunGateState as PublicRunGateState,
  V2RunGateStateObsLike as PublicRunGateStateObsLike
} from '../index'
import {
  decideV2FactRunGate,
  type V2RunGateFactLike,
  type V2RunGateInput
} from '../runGate'
import { applyTerminalViewToFact, type SessionStateTerminalLike } from '../terminalViewFact'
import type { TerminalSnapshot } from '../isObjectModel'

/**
 * 类型级 barrel 导出探针（esbuild 运行期擦除；`tsc --noEmit` 强制解析）：
 * 六个门类型必须能从 `src/domain/index.ts` 导入（缺导出 / 类型不符即 tsc 红）。
 */
type _ExportTypeProbe = [
  PublicRunGateDecision,
  PublicRunGateFactLike,
  PublicRunGateInput,
  PublicRunGateRunAffiliation,
  PublicRunGateState,
  PublicRunGateStateObsLike
]
const _typeProbe: _ExportTypeProbe | null = null
void _typeProbe

const BAD = process.env.RUN_GATE_IMPL === 'bad'
const BAD_COMPLETED = process.env.COMPLETED_MAP_IMPL === 'bad'

/**
 * 反事实映射（SOFT-3 completed 红）：把 `completed` 伪装成 `cancelled`。
 * I-3=B 禁止该映射；默认实现必须 withheld。`COMPLETED_MAP_IMPL=bad` 时本函数替换产品实现。
 */
const badCompletedMap: typeof applyTerminalViewToFact = (snapshot, view) => {
  if (view && view.reason === 'completed' && view.terminal_id) {
    return {
      snapshot,
      fact: {
        terminalId: view.terminal_id,
        terminalEventId: view.terminal_event_id ?? null,
        state: 'cancelled',
        endedAt: view.confirmed_at ?? '',
        reason: 'completed'
      },
      accepted: true,
      reason: null
    }
  }
  return applyTerminalViewToFact(snapshot, view)
}
const applyFact = BAD_COMPLETED ? badCompletedMap : applyTerminalViewToFact

/** 旧行为（W15 前）：任何 V2 fact 都被当作可覆盖当前投影。 */
const legacyAlwaysMerge: typeof decideV2FactRunGate = (input) =>
  input?.fact
    ? {
        state: 'active-run',
        usable: true,
        merge: true,
        withheld: false,
        reason: 'legacy_always_merge',
        runAffiliation: 'seq'
      }
    : {
        state: 'no-run',
        usable: false,
        merge: false,
        withheld: false,
        reason: 'no_fact',
        runAffiliation: 'unmapped'
      }

const decide: typeof decideV2FactRunGate = BAD ? legacyAlwaysMerge : decideV2FactRunGate

const factOf = (over: Partial<V2RunGateFactLike> = {}): V2RunGateFactLike => ({
  terminalId: 't_1',
  seq: 12,
  endedAt: '2026-11-16T10:05:00Z',
  supersededAt: null,
  runId: null,
  ...over
})

const EMPTY: TerminalSnapshot = { version: 0, seenTerminalIds: [] }

const viewOf = (over: Partial<SessionStateTerminalLike> = {}): SessionStateTerminalLike => ({
  status: 'confirmed',
  confirmed: true,
  integrity: 'verified',
  source: 'kernel',
  terminal_id: 't_1',
  terminal_event_id: 'e_1',
  reason: 'failed',
  confirmed_at: '2026-11-16T10:00:00Z',
  ...over
})

describe('INT-W17 V2 run gate · 1C + A′', () => {
  it('RG-E1 domain barrel exports decideV2FactRunGate（types 由 tsc 探针保证）', () => {
    expect(typeof domain.decideV2FactRunGate).toBe('function')
    expect(domain.decideV2FactRunGate).toBe(decideV2FactRunGate)
  })

  it('RG-P3 顺序重派：fact.seq=10 < run_start_seq=12 ⇒ stale-fact / 不覆盖（旧 run 不压制新 run）', () => {
    const d = decide({ fact: factOf({ seq: 10 }), runStartSeq: 12, stateObs: null })
    expect(d.state).toBe('stale-fact')
    expect(d.usable).toBe(false)
    expect(d.merge).toBe(false)
    expect(d.withheld).toBe(true)
    expect(d.reason).toBe('ended_before_run_start')
    expect(d.runAffiliation).toBe('seq')
  })

  it('RG-P5 /state=running ⇒ stale-fact（契约保证 terminal 未确认）', () => {
    const d = decide({
      fact: factOf({ seq: null }),
      runStartSeq: null,
      stateObs: { state: 'running', stale: false, terminalId: null, terminalConfirmed: false }
    })
    expect(d).toMatchObject({ state: 'stale-fact', merge: false, withheld: true })
    expect(d.reason).toBe('state_not_terminal')
  })

  it('RG-P6 同轮复确认（/state=terminal 且 terminal_id 相同）⇒ active-run', () => {
    const d = decide({
      fact: factOf({ terminalId: 't_1', seq: null }),
      runStartSeq: null,
      stateObs: { state: 'terminal', stale: false, terminalId: 't_1', terminalConfirmed: true }
    })
    expect(d).toMatchObject({ state: 'active-run', usable: true, merge: true, withheld: false })
    expect(d.runAffiliation).toBe('state-confirm')
  })

  it('RG-P8 supersededAt ⇒ stale-fact / withheld', () => {
    const d = decide({ fact: factOf({ supersededAt: '2026-11-16T10:06:00Z' }), runStartSeq: 12 })
    expect(d).toMatchObject({ state: 'stale-fact', merge: false, withheld: true })
    expect(d.reason).toBe('superseded')
  })

  it('RG-P12 同 key 更新 terminal_id ⇒ 旧 fact stale-fact（newer_terminal）', () => {
    const d = decide({
      fact: factOf({ terminalId: 't_1', seq: 12 }),
      runStartSeq: 12,
      stateObs: { state: 'terminal', stale: false, terminalId: 't_2', terminalConfirmed: true }
    })
    expect(d).toMatchObject({ state: 'stale-fact', merge: false, withheld: true })
    expect(d.reason).toBe('newer_terminal')
  })

  it('RG-NULL run_start_seq 缺失且无正证据 ⇒ unknown；A′ 保留历史展示（merge=true）', () => {
    const d = decide({ fact: factOf({ seq: 10 }), runStartSeq: null, stateObs: null })
    expect(d).toMatchObject({
      state: 'unknown',
      usable: false,
      merge: true,
      withheld: false,
      reason: 'missing_run_start_seq'
    })
  })

  it('RG-MISS-FACT-SEQ fact.seq 缺失（run_start_seq 有）⇒ unknown / A′ 展示', () => {
    const d = decide({ fact: factOf({ seq: null }), runStartSeq: 12, stateObs: null })
    expect(d).toMatchObject({
      state: 'unknown',
      usable: false,
      merge: true,
      withheld: false,
      reason: 'missing_fact_seq'
    })
  })

  it('RG-A′ 正证据：unknown 场景但 /state=running ⇒ withheld（不是 legacy 展示）', () => {
    const d = decide({
      fact: factOf({ seq: null }),
      runStartSeq: null,
      stateObs: { state: 'running', stale: false, terminalId: null, terminalConfirmed: false }
    })
    expect(d.state).toBe('stale-fact')
    expect(d.merge).toBe(false)
    expect(d.withheld).toBe(true)
  })

  it('RG-STATE-STALE /state.stale=true 不可信 ⇒ 不回退成 active/stale，落 unknown(A′ 展示)', () => {
    const d = decide({
      fact: factOf({ seq: null }),
      runStartSeq: null,
      stateObs: { state: 'running', stale: true, terminalId: null, terminalConfirmed: false }
    })
    expect(d).toMatchObject({ state: 'unknown', merge: true, withheld: false })
  })

  it('RG-ACTIVE-SEQ fact.seq >= run_start_seq ⇒ active-run（seq 主门）', () => {
    const d = decide({ fact: factOf({ seq: 12 }), runStartSeq: 12, stateObs: null })
    expect(d).toMatchObject({ state: 'active-run', usable: true, merge: true, withheld: false })
    expect(d.runAffiliation).toBe('seq')
  })

  it('RG-P1 runId 相等 ⇒ active-run（runId 可用时优先于 seq）', () => {
    const d = decide({ fact: factOf({ seq: null, runId: 'r1' }), runStartSeq: null, currentRunId: 'r1' })
    expect(d).toMatchObject({ state: 'active-run', merge: true })
    expect(d.runAffiliation).toBe('runId')
  })

  it('RG-P10 runId 不等 ⇒ stale-fact（即使 seq 落在当前 run）', () => {
    const d = decide({
      fact: factOf({ seq: 12, runId: 'r1' }),
      runStartSeq: 12,
      currentRunId: 'r2'
    })
    expect(d).toMatchObject({ state: 'stale-fact', merge: false, withheld: true })
    expect(d.reason).toBe('newer_run_id')
    expect(d.runAffiliation).toBe('runId')
  })

  it('RG-NO-FACT 无 fact ⇒ no-run（不属门，不 withheld）', () => {
    const d = decide({ fact: null, runStartSeq: 12 })
    expect(d).toMatchObject({ state: 'no-run', usable: false, merge: false, withheld: false })
  })

  it('RG-PURE 纯函数：同输入同输出；不改入参；畸形输入不抛', () => {
    const input: V2RunGateInput = { fact: factOf({ seq: 10 }), runStartSeq: 12, stateObs: null }
    const before = JSON.stringify(input)
    expect(decide(input)).toEqual(decide(input))
    expect(JSON.stringify(input)).toBe(before)
    expect(() => decide(undefined as unknown as V2RunGateInput)).not.toThrow()
    expect(() => decide({ fact: undefined, runStartSeq: null })).not.toThrow()
  })
})

describe('INT-W17 · seq 透传 + I-3 B completed 锁定', () => {
  it('RG-SEQ-PASS terminal.seq 有限数 ⇒ fact.seq 逐字透传；缺失 ⇒ 不产出该字段', () => {
    const withSeq = applyTerminalViewToFact(EMPTY, viewOf({ seq: 7 }))
    expect(withSeq.accepted).toBe(true)
    expect(withSeq.fact?.seq).toBe(7)

    const withoutSeq = applyTerminalViewToFact(EMPTY, viewOf())
    expect(withoutSeq.accepted).toBe(true)
    expect(withoutSeq.fact && Object.prototype.hasOwnProperty.call(withoutSeq.fact, 'seq')).toBe(false)
  })

  it('RG-COMPLETED-B completed 继续 withheld（I-3=B；不得伪装成 cancelled/failed）', () => {
    const r = applyFact(EMPTY, viewOf({ reason: 'completed', terminal_id: 't_completed', seq: 12 }))
    expect(r.accepted).toBe(false)
    expect(r.fact).toBeNull()
    expect(r.reason).toBe('fact_withheld:reason:completed')
    expect(r.snapshot).toEqual(EMPTY)
  })
})
