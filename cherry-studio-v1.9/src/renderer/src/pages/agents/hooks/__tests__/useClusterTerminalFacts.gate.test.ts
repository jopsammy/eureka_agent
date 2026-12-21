// F701-a INT-W17 HOST：V2 fact 门控投影（1C run_start_seq + 极性 A′）——先红后绿
//
// 被测对象：`useClusterTerminalFacts.ts` 的纯函数 `projectV2Facts` / `mergeV2Facts`。
// 不渲染 React hook（沿用 W14 的 jsdom 纯逻辑策略，规避 React 19 jsdom 双实例限制）。
//
// 两跑制（红先证 / 反事实对照）：
// - 默认（`V2_GATE_IMPL` / `RUNSEQ_FALLBACK_IMPL` 未设）→ 断言产品实现；必须全绿。
// - `V2_GATE_IMPL=bad` → 注入**旧行为** `{...baseFacts, ...v2Facts}`（无门），
//   H17-P3 / P5 / P8 / P12 必须变红（旧 run fact 覆盖当前投影）；若 bad 下仍绿 ⇒ 判据恒真（D-T1）。
// - `RUNSEQ_FALLBACK_IMPL=bad` → 注入旧 fallback（顶层 null 回退 terminal），
//   H17-RUNSEQ-NULL 必须变红（null → 7 → active，而非 unknown）。
//
// 红线：
// - 仅 `decision.merge` 的 V2 fact 覆盖 base；stale 不覆盖但事实保留；
// - `unknown` 按 A′ 保留历史展示（无当前 run 正证据时不隐藏已确认终止）；
// - 公共返回形态 `ClusterTerminalFacts` 不变；`terminalId`/`seq` 仅内部证据字段。

import { decideV2FactRunGate } from '@eureka/cluster-tree'
import { describe, expect, it } from 'vitest'

import {
  mergeV2Facts,
  projectV2Facts,
  readRunStartSeq as productReadRunStartSeq,
  type ClusterTerminalFact,
  type ClusterTerminalFacts,
  type V2ClusterTerminalFact,
  type V2ClusterTerminalFacts,
  type V2GateMeta
} from '../useClusterTerminalFacts'

const BAD = process.env.V2_GATE_IMPL === 'bad'
const BAD_RUNSEQ = process.env.RUNSEQ_FALLBACK_IMPL === 'bad'

/** 旧行为（SOFT-2 缺陷）：顶层 null/非法也回退 terminal.run_start_seq。 */
const legacyReadRunStartSeq: typeof productReadRunStartSeq = (data, terminal) => {
  const top =
    typeof data.run_start_seq === 'number' && Number.isFinite(data.run_start_seq)
      ? data.run_start_seq
      : null
  const nested =
    terminal && typeof terminal.run_start_seq === 'number' && Number.isFinite(terminal.run_start_seq)
      ? terminal.run_start_seq
      : null
  return top ?? nested
}
const readSeq: typeof productReadRunStartSeq = BAD_RUNSEQ
  ? legacyReadRunStartSeq
  : productReadRunStartSeq

/** 旧行为：裸合并，无 run 门（W15 设计指出的 D2 缺陷）。 */
const legacyProject = (
  baseFacts: ClusterTerminalFacts,
  v2Facts: V2ClusterTerminalFacts,
  _gateMeta: Record<string, V2GateMeta>
): ClusterTerminalFacts => ({ ...baseFacts, ...v2Facts })

const project: typeof projectV2Facts = BAD ? legacyProject : projectV2Facts

const baseFact = (endedAt: string, state: 'cancelled' | 'failed' = 'failed'): ClusterTerminalFact => ({
  state,
  endedAt,
  reasonCode: null,
  note: null,
  frameId: null,
  actor: null,
  scope: null,
  runStartedAt: null,
  runId: null,
  supersededAt: null,
  supersededBy: null
})

const v2Fact = (over: Partial<V2ClusterTerminalFact> = {}): V2ClusterTerminalFact => ({
  ...baseFact('2026-11-16T10:05:00Z'),
  terminalId: 't_1',
  seq: 12,
  ...over
})

const metaOf = (over: Partial<V2GateMeta> = {}): V2GateMeta => ({
  runStartSeq: null,
  currentRunId: null,
  stateObs: null,
  ...over
})

describe('INT-W17 HOST · projectV2Facts 门控投影', () => {
  it('H17-P3 顺序重派：旧 V2 fact(seq=10) 在 run_start_seq=12 时不得覆盖当前投影（行为红点）', () => {
    const base = { cherry_a: baseFact('2026-11-16T10:00:00Z') }
    const v2 = {
      cherry_a: v2Fact({ terminalId: 't_old', seq: 10, endedAt: '2026-11-16T10:05:00Z' })
    }
    const meta = { cherry_a: metaOf({ runStartSeq: 12 }) }

    const projected = project(base, v2, meta)
    // 旧实现（`{...base,...v2}`）会返回 V2 的 endedAt=10:05 ⇒ 本断言红。
    expect(projected.cherry_a).toBe(base.cherry_a)
    expect(projected.cherry_a?.endedAt).toBe('2026-11-16T10:00:00Z')
  })

  it('H17-P3-NOBASE 无 base 时旧 V2 fact 也不得凭空显示为终止', () => {
    const v2 = { cherry_a: v2Fact({ terminalId: 't_old', seq: 10 }) }
    const meta = { cherry_a: metaOf({ runStartSeq: 12 }) }
    const projected = project({}, v2, meta)
    expect(projected.cherry_a).toBeUndefined()
  })

  it('H17-P5 /state=running ⇒ 旧 V2 fact 不覆盖', () => {
    const base = { cherry_a: baseFact('2026-11-16T10:00:00Z') }
    const v2 = { cherry_a: v2Fact({ terminalId: 't_1', seq: 12 }) }
    const meta = {
      cherry_a: metaOf({
        stateObs: { state: 'running', stale: false, terminalId: null, terminalConfirmed: false }
      })
    }
    const projected = project(base, v2, meta)
    expect(projected.cherry_a).toBe(base.cherry_a)
  })

  it('H17-P6 同轮复确认（/state=terminal 且 terminal_id 相同）⇒ V2 fact 覆盖', () => {
    const base = { cherry_a: baseFact('2026-11-16T10:00:00Z') }
    const v2 = { cherry_a: v2Fact({ terminalId: 't_1', seq: 12 }) }
    const meta = {
      cherry_a: metaOf({
        stateObs: { state: 'terminal', stale: false, terminalId: 't_1', terminalConfirmed: true }
      })
    }
    const projected = project(base, v2, meta)
    expect(projected.cherry_a).toBe(v2.cherry_a)
  })

  it('H17-NULL run_start_seq 缺失且无正证据 ⇒ A′ 保留历史展示（V2 fact 覆盖）', () => {
    const base = { cherry_a: baseFact('2026-11-16T10:00:00Z') }
    const v2 = { cherry_a: v2Fact({ terminalId: 't_1', seq: 10 }) }
    const meta = { cherry_a: metaOf({ runStartSeq: null }) }
    const projected = project(base, v2, meta)
    expect(projected.cherry_a).toBe(v2.cherry_a)
  })

  it('H17-P8 superseded V2 fact 不覆盖当前投影', () => {
    const base = { cherry_a: baseFact('2026-11-16T10:00:00Z') }
    const v2 = { cherry_a: v2Fact({ supersededAt: '2026-11-16T10:06:00Z' }) }
    const projected = project(base, v2, { cherry_a: metaOf() })
    expect(projected.cherry_a).toBe(base.cherry_a)
  })

  it('H17-P12 同 key 更新 terminal_id（/state=terminal t_2）⇒ 旧 V2 fact 不覆盖', () => {
    const base = { cherry_a: baseFact('2026-11-16T10:00:00Z') }
    const v2 = { cherry_a: v2Fact({ terminalId: 't_1', seq: 12 }) }
    const meta = {
      cherry_a: metaOf({
        stateObs: { state: 'terminal', stale: false, terminalId: 't_2', terminalConfirmed: true }
      })
    }
    const projected = project(base, v2, meta)
    expect(projected.cherry_a).toBe(base.cherry_a)
  })

  it('H17-MULTI 多 key：只覆盖 gate.merge 的 key，其他 key 保留 base', () => {
    const base = {
      cherry_a: baseFact('2026-11-16T10:00:00Z'),
      cherry_b: baseFact('2026-11-16T10:10:00Z')
    }
    const v2 = {
      cherry_a: v2Fact({ terminalId: 't_old', seq: 10 }),
      cherry_b: v2Fact({ terminalId: 't_new', seq: 12 })
    }
    const meta = {
      cherry_a: metaOf({ runStartSeq: 12 }),
      cherry_b: metaOf({ runStartSeq: 12 })
    }
    const projected = project(base, v2, meta)
    expect(projected.cherry_a).toBe(base.cherry_a) // stale
    expect(projected.cherry_b).toBe(v2.cherry_b) // active seq
  })

  it('H17-EMPTY 无 V2 fact ⇒ 返回 baseFacts 原引用（稳定快照）', () => {
    const base = { cherry_a: baseFact('2026-11-16T10:00:00Z') }
    expect(project(base, {}, {})).toBe(base)
  })

  it('H17-NO-MERGE-REF 有 V2 fact 但全部不覆盖 ⇒ 仍返回 baseFacts 原引用', () => {
    const base = { cherry_a: baseFact('2026-11-16T10:00:00Z') }
    const v2 = { cherry_a: v2Fact({ seq: 10 }) }
    const projected = project(base, v2, { cherry_a: metaOf({ runStartSeq: 12 }) })
    expect(projected).toBe(base)
  })

  it('H17-PURE project/merge 不改输入；mergeV2Facts 仍按 key 覆盖', () => {
    const base = { cherry_a: baseFact('2026-11-16T10:00:00Z') }
    const v2 = { cherry_a: v2Fact({ seq: 12 }) }
    const meta = { cherry_a: metaOf({ runStartSeq: 12 }) }
    const before = JSON.stringify({ base, v2, meta })
    project(base, v2, meta)
    expect(JSON.stringify({ base, v2, meta })).toBe(before)

    const merged = mergeV2Facts({}, { cherry_a: v2Fact({ endedAt: '2026-11-16T10:05:00Z' }) })
    expect(merged.cherry_a?.endedAt).toBe('2026-11-16T10:05:00Z')
    expect(mergeV2Facts(merged, {})).toBe(merged)
  })
})

describe('INT-W17 SOFT-2 · run_start_seq 顶层 null 不回退', () => {
  it('H17-RUNSEQ-NULL 顶层 null 不得回退 terminal=7（旧 fallback → active；修复 → null/unknown）', () => {
    const runStartSeq = readSeq({ run_start_seq: null }, { run_start_seq: 7 })
    const decision = decideV2FactRunGate({
      fact: { terminalId: 't_1', seq: 10, endedAt: '2026-11-16T10:05:00Z', supersededAt: null },
      runStartSeq,
      stateObs: null
    })

    if (BAD_RUNSEQ) {
      // 旧 fallback：顶层 null 被 terminal=7 顶替 ⇒ seq 门把 10>=7 判 active（缺陷）。
      expect(runStartSeq).toBe(7)
      expect(decision.state).toBe('active-run')
    }
    expect(runStartSeq).toBe(BAD_RUNSEQ ? 7 : null)
    expect(decision.state).toBe('unknown')
    expect(decision.usable).toBe(false)
  })

  it('H17-RUNSEQ-HELPER 顶层缺失才回退；顶层 null/非法一律 null', () => {
    const terminal = { run_start_seq: 7 }
    expect(readSeq({}, terminal)).toBe(7)
    expect(readSeq({ run_start_seq: 9 }, terminal)).toBe(9)
    // INFO-2：顶层与 terminal 都缺失 ⇒ null（不得抛、不得伪造 0）。
    expect(readSeq({}, null)).toBeNull()
    // 纯 oracle：不随 bad 模式改写期望；bad 模式在此同时红（旧 fallback 返回 7）。
    expect(readSeq({ run_start_seq: null }, terminal)).toBeNull()
    expect(readSeq({ run_start_seq: 'bad' as unknown as number }, terminal)).toBeNull()
  })
})
