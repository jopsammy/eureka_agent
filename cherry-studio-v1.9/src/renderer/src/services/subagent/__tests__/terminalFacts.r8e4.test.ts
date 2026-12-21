/**
 * f27 R8 E4（2026-10-26）：terminal fact 的 run 维度与有效性门纯函数真值表。
 *
 * 组级契约：test_reports/f27/r8/GROUP_CONTRACT.md §1/§2。
 * 红先证两跑：本文件首跑含一条反事实断言（superseded fact 仍压制）→ 期望 AssertionError；
 * 修正为正确期望后全绿（记录见 test_reports/f27/r8/e4/RED.md）。
 */
import { beforeEach, describe, expect, it } from 'vitest'

import {
  clearTerminalFacts,
  currentRunIdOf,
  currentRunStartOf,
  isLegacyTerminalFact,
  isReplaySubagentStart,
  isRestoredReplayBlock,
  isTerminalFactActiveForRun,
  latestTerminalFactOf,
  noteRunIdEvidence,
  noteRunStartEvidence,
  rememberTerminalFact,
  terminalFactHistoryOf,
  terminalFactOf,
  type TerminalFact
} from '../terminalFacts'

const at = (iso: string): number => Date.parse(iso)

const factOf = (over: Partial<TerminalFact> = {}): TerminalFact => ({
  state: 'cancelled',
  endedAt: '2026-10-25T10:00:00.000Z',
  ...over
})

beforeEach(() => {
  clearTerminalFacts()
})

describe('R8 E4 isTerminalFactActiveForRun 真值表', () => {
  it('同 run（fact.runStartedAt == run 起点）⇒ 有效', () => {
    const fact = factOf({ runStartedAt: '2026-10-25T09:00:00.000Z' })
    expect(isTerminalFactActiveForRun(fact, at('2026-10-25T09:00:00.000Z'))).toBe(true)
  })

  it('新 run（run 起点严格晚于 fact.runStartedAt）⇒ 无效（历史）', () => {
    const fact = factOf({ runStartedAt: '2026-10-25T09:00:00.000Z' })
    expect(isTerminalFactActiveForRun(fact, at('2026-10-25T10:05:00.000Z'))).toBe(false)
  })

  it('legacy fact（无 runStartedAt）+ 新 run 证据（run 起点 > endedAt）⇒ 无效', () => {
    expect(isTerminalFactActiveForRun(factOf(), at('2026-10-25T10:05:00.000Z'))).toBe(false)
  })

  it('legacy fact + 同 run（run 起点 <= endedAt）⇒ 有效', () => {
    expect(isTerminalFactActiveForRun(factOf(), at('2026-10-25T09:00:00.000Z'))).toBe(true)
  })

  it('endedAt 不可解析 ⇒ fail-closed 有效', () => {
    expect(isTerminalFactActiveForRun(factOf({ endedAt: 'not-a-date' }), at('2026-10-25T12:00:00.000Z'))).toBe(
      true
    )
  })

  it('run 起点未知（null）⇒ fail-closed 有效', () => {
    expect(isTerminalFactActiveForRun(factOf(), null)).toBe(true)
    expect(isTerminalFactActiveForRun(factOf({ runStartedAt: '2026-10-25T09:00:00.000Z' }), null)).toBe(true)
  })

  it('已 supersede ⇒ 无效（历史保留但不压制）', () => {
    const fact = factOf({
      runStartedAt: '2026-10-25T09:00:00.000Z',
      supersededAt: '2026-10-25T10:05:00.000Z',
      supersededBy: 'live-start'
    })
    expect(isTerminalFactActiveForRun(fact, at('2026-10-25T09:00:00.000Z'))).toBe(false)
  })

  it('fact 属更新 run（fact.runStartedAt > 当前块 run）⇒ 有效', () => {
    const fact = factOf({ runStartedAt: '2026-10-25T11:00:00.000Z' })
    expect(isTerminalFactActiveForRun(fact, at('2026-10-25T09:00:00.000Z'))).toBe(true)
  })

  it('R8 叶 R：同 run 毫秒错位（run 起点晚于 fact.runStartedAt 但仍 <= endedAt）⇒ 仍有效', () => {
    // GN-004 BLOCKER-1 确定性复算：live start 的 run 起点 t_live 可能比首块 createdAt
    // 早数毫秒；同 run 的 runMs > fact.runStartedAt 不得判成「新 run」。
    const fact = factOf({
      runStartedAt: '2026-10-25T10:00:00.000Z',
      endedAt: '2026-10-25T10:00:01.000Z'
    })
    expect(isTerminalFactActiveForRun(fact, at('2026-10-25T10:00:00.003Z'))).toBe(true)
  })

  it('R8 叶 R：run 起点严格晚于 endedAt ⇒ 无效（真新 run）', () => {
    const fact = factOf({
      runStartedAt: '2026-10-25T10:00:00.000Z',
      endedAt: '2026-10-25T10:00:01.000Z'
    })
    expect(isTerminalFactActiveForRun(fact, at('2026-10-25T10:00:01.003Z'))).toBe(false)
  })
})

describe('R8 叶 R isRestoredReplayBlock 真值表', () => {
  it('metadata.eurekaRestored === true ⇒ replay', () => {
    expect(isRestoredReplayBlock({ metadata: { eurekaRestored: true } })).toBe(true)
  })

  it('metadata 显式 false + 正常 decision ⇒ 非 replay（新 run 可清标）', () => {
    expect(
      isRestoredReplayBlock({ metadata: { eurekaRestored: false }, decision: 'run 重激活：同一子会话再次委派，运行中' })
    ).toBe(false)
  })

  it('无 metadata + stale authority decision ⇒ replay（旧持久化块回退）', () => {
    expect(isRestoredReplayBlock({ decision: '权威状态戳：历史重放仍在运行，已恢复运行态' })).toBe(true)
    expect(isRestoredReplayBlock({ decision: '状态对账：历史会话重放（非本回合实时委派），已显式结算为未判定' })).toBe(
      true
    )
  })

  it('null / 无标记且正常 decision ⇒ 非 replay', () => {
    expect(isRestoredReplayBlock(null)).toBe(false)
    expect(isRestoredReplayBlock({})).toBe(false)
    expect(isRestoredReplayBlock({ decision: '人类终止 · 方向不对' })).toBe(false)
  })
})

describe('R8 E4 live start replay 判定（重启回归）', () => {
  it('restored=true ⇒ replay', () => {
    expect(isReplaySubagentStart({ restored: true, existing: { task: 'A' }, hasPriorTerminal: true })).toBe(true)
  })

  it('无 restored + 同 task + 旧终止 fact ⇒ replay（不得复活旧 run）', () => {
    expect(
      isReplaySubagentStart({
        restored: false,
        eventTask: 'sleep 300s',
        existing: { task: 'sleep 300s' },
        hasPriorTerminal: true
      })
    ).toBe(true)
  })

  it('无 restored + 新 task + 旧终止 fact ⇒ 真新 run（允许重激活）', () => {
    expect(
      isReplaySubagentStart({
        restored: false,
        eventTask: '新任务：写 2000 字',
        existing: { task: 'sleep 300s' },
        hasPriorTerminal: true
      })
    ).toBe(false)
  })

  it('无既有块 / 无旧 fact ⇒ 非 replay（首次出生可正常建块）', () => {
    expect(isReplaySubagentStart({ restored: false, hasPriorTerminal: false })).toBe(false)
    expect(
      isReplaySubagentStart({ restored: false, eventTask: 'A', existing: { task: 'A' }, hasPriorTerminal: false })
    ).toBe(false)
  })

  it('无 task 的重发 + 既有块 + 旧 fact ⇒ replay（保守）', () => {
    expect(
      isReplaySubagentStart({ restored: false, eventTask: '', existing: { task: 'A' }, hasPriorTerminal: true })
    ).toBe(true)
  })
})

describe('R8 E4 run 起点证据 / supersede / 历史保留', () => {
  it('noteRunStartEvidence 使更早 run 的 fact 变历史（不删除），terminalFactOf 返回 undefined', () => {
    rememberTerminalFact('e4-pure', factOf())
    expect(terminalFactOf('e4-pure')).toBeTruthy()
    expect(isLegacyTerminalFact(latestTerminalFactOf('e4-pure'))).toBe(true)

    noteRunStartEvidence('e4-pure', at('2026-10-25T10:05:00.000Z'), 'block-createdAt')

    expect(currentRunStartOf('e4-pure')).toBe(at('2026-10-25T10:05:00.000Z'))
    expect(terminalFactOf('e4-pure')).toBeUndefined()
    const raw = latestTerminalFactOf('e4-pure')
    expect(raw?.supersededAt).toBeTruthy()
    expect(raw?.supersededBy).toBe('block-createdAt')
    expect(raw?.endedAt).toBe('2026-10-25T10:00:00.000Z')
  })

  it('新 run 的终止事实允许替换旧 fact，并把旧 fact 留入历史', () => {
    rememberTerminalFact('e4-pure-2', factOf({ runStartedAt: '2026-10-25T09:00:00.000Z' }))
    noteRunStartEvidence('e4-pure-2', at('2026-10-25T10:05:00.000Z'), 'live-start')
    const next = rememberTerminalFact(
      'e4-pure-2',
      factOf({ endedAt: '2026-10-25T10:30:00.000Z', runStartedAt: '2026-10-25T10:05:00.000Z' })
    )

    expect(next?.runStartedAt).toBe('2026-10-25T10:05:00.000Z')
    expect(terminalFactOf('e4-pure-2')?.endedAt).toBe('2026-10-25T10:30:00.000Z')
    expect(terminalFactHistoryOf('e4-pure-2').some((f) => f.endedAt === '2026-10-25T10:00:00.000Z')).toBe(true)
  })

  it('已知当前 run 起点时，无 runStartedAt 的终止事实补录为该起点', () => {
    noteRunStartEvidence('e4-pure-3', at('2026-10-25T10:05:00.000Z'), 'live-start')
    const stored = rememberTerminalFact('e4-pure-3', factOf({ endedAt: '2026-10-25T10:10:00.000Z' }))
    expect(stored?.runStartedAt).toBe(new Date(at('2026-10-25T10:05:00.000Z')).toISOString())
    expect(terminalFactOf('e4-pure-3')).toBeTruthy()
  })

  it('同 run 更晚的重复 terminated 不覆盖更早确认（单调）', () => {
    rememberTerminalFact('e4-pure-4', factOf({ endedAt: '2026-10-25T10:00:00.000Z' }))
    const stored = rememberTerminalFact('e4-pure-4', factOf({ endedAt: '2026-10-25T10:01:00.000Z' }))
    expect(stored?.endedAt).toBe('2026-10-25T10:00:00.000Z')
  })

  it('legacy（无 run 起点、无新 run 证据）仍压制并标记 legacy', () => {
    rememberTerminalFact('e4-pure-5', factOf())
    expect(terminalFactOf('e4-pure-5')).toBeTruthy()
    expect(isLegacyTerminalFact(terminalFactOf('e4-pure-5'))).toBe(true)
  })

  it('R8 叶 R：noteRunStartEvidence 同 run 毫秒错位不得 supersede（WARNING-B）', () => {
    rememberTerminalFact(
      'e4-jitter-note',
      factOf({ endedAt: '2026-10-25T10:00:01.000Z', runStartedAt: '2026-10-25T10:00:00.000Z' })
    )
    noteRunStartEvidence('e4-jitter-note', at('2026-10-25T10:00:00.003Z'), 'block-createdAt')

    expect(latestTerminalFactOf('e4-jitter-note')?.supersededAt ?? null).toBeNull()
    expect(terminalFactOf('e4-jitter-note')).toBeTruthy()
  })

  it('R8 叶 R：同 run fact 写入不因 runStartedAt 毫秒差被标 superseded（WARNING-B）', () => {
    noteRunStartEvidence('e4-jitter-remember', at('2026-10-25T10:00:00.003Z'), 'block-createdAt')
    const stored = rememberTerminalFact(
      'e4-jitter-remember',
      factOf({
        endedAt: '2026-10-25T10:00:01.000Z',
        runStartedAt: '2026-10-25T10:00:00.000Z'
      })
    )

    expect(stored?.supersededAt ?? null).toBeNull()
    expect(terminalFactOf('e4-jitter-remember')).toBeTruthy()
  })
})

// f39 W2（2026-11-06）：runId 门优先、runStartedAt 回退。
// 红先证：下方反事实用例先断言「旧 run fact 仍有效」——未加 runId 门时应失败；
// 实现后同 run 有效 / 异 run 失效两向断言区分力成立。
describe('f39 W2 terminalFacts runId 门', () => {
  it('RED 反事实：当前 runId 与 fact.runId 不同 ⇒ 不得压制新 run', () => {
    // 反事实期望：旧 run 的 fact 会压制新 run（错误）。正确实现应为 inactive。
    const fact = factOf({ runId: 'run:old', runStartedAt: '2026-10-25T09:00:00.000Z' })
    expect(isTerminalFactActiveForRun(fact, at('2026-10-25T09:00:00.000Z'), 'run:new')).toBe(false)
    // 若实现忽略 runId（只看时间）则上面会是 true ⇒ 本断言失败（红先证成立）。
  })

  it('同 runId ⇒ 有效（即使 runStartedAt 缺失）', () => {
    const fact = factOf({ runId: 'run:same' })
    expect(isTerminalFactActiveForRun(fact, null, 'run:same')).toBe(true)
  })

  it('异 runId ⇒ 失效（即使时间门会放行）', () => {
    const fact = factOf({ runId: 'run:old', runStartedAt: '2026-10-25T09:00:00.000Z' })
    expect(isTerminalFactActiveForRun(fact, at('2026-10-25T09:00:00.000Z'), 'run:new')).toBe(false)
  })

  it('任一侧缺 runId ⇒ 回退 runStartedAt 时间门', () => {
    const noFactRunId = factOf({ runStartedAt: '2026-10-25T09:00:00.000Z' })
    expect(isTerminalFactActiveForRun(noFactRunId, at('2026-10-25T09:00:00.000Z'), 'run:new')).toBe(true)
    const noActiveRunId = factOf({ runId: 'run:old', runStartedAt: '2026-10-25T09:00:00.000Z' })
    expect(isTerminalFactActiveForRun(noActiveRunId, at('2026-10-25T09:00:00.000Z'), null)).toBe(true)
  })

  it('noteRunIdEvidence 记录当前 runId；新 run 起点使旧 runId 失效', () => {
    noteRunIdEvidence('e4-run-gate', 'run:r1')
    expect(currentRunIdOf('e4-run-gate')).toBe('run:r1')
    rememberTerminalFact('e4-run-gate', factOf({ runId: 'run:r1', runStartedAt: '2026-10-25T09:00:00.000Z' }))
    expect(terminalFactOf('e4-run-gate')?.runId).toBe('run:r1')

    // 新 run 起点（严格晚于旧 fact.endedAt）⇒ 旧 fact 进历史，当前 runId 被清除。
    noteRunStartEvidence('e4-run-gate', at('2026-10-25T11:00:00.000Z'), 'live-start')
    expect(currentRunIdOf('e4-run-gate')).toBeNull()
    expect(terminalFactOf('e4-run-gate')).toBeUndefined()
    expect(latestTerminalFactOf('e4-run-gate')?.runId).toBe('run:r1')
  })
})
