/**
 * f39 W3 / T12 / T13：`nodeActivity` 投影层（renderer-only）纯函数测试。
 *
 * 判据：
 * - `deriveNodeActivity` 映射优先级（run 活跃 ⇒ running；errun 终态 + 子树活跃 ⇒ waiting_children）；
 * - `waiting_children` 不是 run 状态：`deriveProjections` / `isRunning` 不变；
 * - `coerceNodeActivity` 独立于 `coerceLegacyState`（后者 `waiting_children` 仍 unknown、不抛错）；
 * - 红先证：反事实「waiting 进 isRunning / run 活跃标 waiting」必抛。
 */
import { describe, expect, it } from 'vitest'

import {
  coerceLegacyState,
  coerceNodeActivity,
  deriveNodeActivity,
  deriveProjections,
  ownActiveRunOf,
  runStateFromOwnActivity,
  runStateFromOwnActivityGuarded,
  type SubagentState,
  type SubtreeActivity,
  withActiveRunId
} from '../domain/state'

const mustThrowAssertion = (fn: () => void): void => {
  let thrown: unknown = null
  try {
    fn()
  } catch (error) {
    thrown = error
  }
  expect(thrown).not.toBeNull()
  expect((thrown as Error).name).toBe('AssertionError')
}

const activity = (over: Partial<SubtreeActivity> = {}): SubtreeActivity => ({
  sessionId: 'p',
  active: false,
  runningRuns: [],
  runningSessionIds: [],
  activityUnknown: false,
  source: 'cherry_projection',
  observedAt: '2026-11-06T00:00:00.000Z',
  ...over
})

const ACTIVE = activity({ active: true, runningRuns: [{ sessionId: 'c', runId: 'run:c:1', state: 'running' }], runningSessionIds: ['c'] })
const UNKNOWN = activity({ active: true, activityUnknown: true, source: 'unknown' })

describe('deriveNodeActivity：映射优先级（W0-C3 §2.2）', () => {
  it.each<[SubagentState]>([['requested'], ['spawning'], ['running'], ['settling'], ['blocked']])(
    'run=%s 仍活跃 ⇒ running（即使后代也活跃）',
    (state) => {
      expect(deriveNodeActivity(state, ACTIVE)).toBe('running')
      expect(deriveNodeActivity(state, UNKNOWN)).toBe('running')
    }
  )

  it.each<[SubagentState]>([['succeeded'], ['failed'], ['cancelled']])(
    'run=%s 终态 + 子树活跃 ⇒ waiting_children',
    (state) => {
      expect(deriveNodeActivity(state, ACTIVE)).toBe('waiting_children')
      expect(deriveNodeActivity(state, UNKNOWN)).toBe('waiting_children')
    }
  )

  it('run=succeeded + 全静默 ⇒ completed；failed/cancelled + 全静默 ⇒ terminal', () => {
    expect(deriveNodeActivity('succeeded', activity())).toBe('completed')
    expect(deriveNodeActivity('failed', activity())).toBe('terminal')
    expect(deriveNodeActivity('cancelled', activity())).toBe('terminal')
    expect(deriveNodeActivity('succeeded', null)).toBe('completed')
  })

  it('无 run ⇒ idle；unknown ⇒ unknown（不伪造 completed）', () => {
    expect(deriveNodeActivity(null, ACTIVE)).toBe('idle')
    expect(deriveNodeActivity(undefined, ACTIVE)).toBe('idle')
    expect(deriveNodeActivity('unknown', ACTIVE)).toBe('unknown')
    expect(deriveNodeActivity('unknown', activity())).toBe('unknown')
  })

  it('红先证：子孙运行中父节点不得 completed；run 活跃不得 waiting', () => {
    expect(deriveNodeActivity('succeeded', ACTIVE)).not.toBe('completed')
    expect(deriveNodeActivity('running', ACTIVE)).not.toBe('waiting_children')
    mustThrowAssertion(() => expect(deriveNodeActivity('succeeded', ACTIVE)).toBe('completed'))
    mustThrowAssertion(() => expect(deriveNodeActivity('running', ACTIVE)).toBe('waiting_children'))
  })
})

describe('waiting_children 不是 run 状态（isRunning/deriveProjections 不变）', () => {
  it('deriveProjections 仅 9 态；isRunning 只含 spawning/running/settling', () => {
    expect(deriveProjections('running').isRunning).toBe(true)
    expect(deriveProjections('blocked').isRunning).toBe(false)
    expect(deriveProjections('succeeded').isTerminal).toBe(true)
    // waiting_children 不是 SubagentState：deriveProjections 应 fail-loud（不在词表）。
    expect(() => deriveProjections('waiting_children' as unknown as SubagentState)).toThrow(/illegal state/)
  })

  it('coerceLegacyState 行为不变：waiting_children ⇒ unknown（不抛错）', () => {
    expect(coerceLegacyState('waiting_children')).toBe('unknown')
    expect(() => coerceLegacyState('waiting_children')).not.toThrow()
  })

  it('coerceNodeActivity 独立产出 NodeActivity 6 值', () => {
    expect(coerceNodeActivity('requested')).toBe('running')
    expect(coerceNodeActivity('blocked')).toBe('running')
    expect(coerceNodeActivity('waiting_children')).toBe('waiting_children')
    expect(coerceNodeActivity('succeeded')).toBe('completed')
    expect(coerceNodeActivity('failed')).toBe('terminal')
    expect(coerceNodeActivity('idle')).toBe('idle')
    expect(coerceNodeActivity(null)).toBe('idle')
    expect(coerceNodeActivity('')).toBe('idle')
    expect(coerceNodeActivity('unknown')).toBe('unknown')
    expect(coerceNodeActivity('made-up')).toBe('unknown')
    mustThrowAssertion(() => expect(coerceNodeActivity('waiting_children')).toBe('completed'))
  })
})

// ============ f39 W7/T10：run incarnation 投影（自身活动 run 覆盖旧终态 + runId） ============

describe('T10：ownActiveRunOf / runStateFromOwnActivity / withActiveRunId', () => {
  const ownActive = activity({
    sessionId: 'b',
    active: true,
    runningRuns: [{ sessionId: 'b', runId: 'run:b:1000:1', state: 'running' }],
    runningSessionIds: ['b']
  })

  it('ownActiveRunOf 只取自身 run（后代活动不冒充）', () => {
    expect(ownActiveRunOf('b', ownActive)?.runId).toBe('run:b:1000:1')
    // 后代 run 在活动里，但节点自身无 run ⇒ null（父等待口径）。
    expect(ownActiveRunOf('p', ACTIVE)).toBeNull()
    mustThrowAssertion(() => expect(ownActiveRunOf('b', ownActive)).toBeNull())
  })

  it('自身活动 run ⇒ 覆盖旧终态为活动 run 状态（run incarnation 重激活）', () => {
    expect(runStateFromOwnActivity('b', ownActive)).toBe('running')
    // 无自身 run ⇒ null（调用方回退 registry / terminalFacts）。
    expect(runStateFromOwnActivity('p', ACTIVE)).toBeNull()
    // 红先证：旧终态 succeeded 不得继续冒充（反事实必抛）。
    mustThrowAssertion(() => expect(runStateFromOwnActivity('b', ownActive)).toBe('succeeded'))
  })

  it('blocked run 仍按活动态投影（不伪 running）', () => {
    const blocked = activity({
      sessionId: 'b',
      active: true,
      runningRuns: [{ sessionId: 'b', state: 'blocked' }],
      runningSessionIds: ['b']
    })
    expect(runStateFromOwnActivity('b', blocked)).toBe('blocked')
  })

  it('withActiveRunId：只对自身活动 run 注入，且不覆盖既有 runId/无证据不伪造', () => {
    const noRunId = activity({
      sessionId: 'b',
      active: true,
      runningRuns: [{ sessionId: 'b', state: 'running' }],
      runningSessionIds: ['b']
    })
    const enriched = withActiveRunId(noRunId, 'b', 'run:b:1000:1')
    expect(enriched.runningRuns[0].runId).toBe('run:b:1000:1')
    expect(noRunId.runningRuns[0].runId, '不改输入（纯函数）').toBeUndefined()

    // 既有 runId 优先，不被覆盖。
    expect(withActiveRunId(ownActive, 'b', 'run:b:9999:9').runningRuns[0].runId).toBe('run:b:1000:1')
    // 无自身 run / 空 runId ⇒ 原样返回（不伪造）。
    expect(withActiveRunId(ACTIVE, 'p', 'run:p:1')).toBe(ACTIVE)
    expect(withActiveRunId(noRunId, 'b', '')).toBe(noRunId)
  })
})

// ============ N13：终态优先门（stale 活动快照不得压回已确认终态） ============
describe('N13：runStateFromOwnActivityGuarded', () => {
  const endedAt = '2026-11-08T00:00:10.000Z'
  // 终止前采集的 stale 快照：observedAt 早于 endedAt，却仍把节点列为 running。
  const staleRunning = activity({
    sessionId: 'b',
    active: true,
    runningRuns: [{ sessionId: 'b', runId: 'run:b:old', state: 'running' }],
    runningSessionIds: ['b'],
    observedAt: '2026-11-08T00:00:05.000Z'
  })

  it('静态终态 + stale 快照（无 runId 证据）⇒ null（回退终态，停手不再显示 running）', () => {
    expect(
      runStateFromOwnActivityGuarded('b', staleRunning, {
        staticState: 'cancelled',
        terminalEndedAt: endedAt
      })
    ).toBeNull()
  })

  it('runId 不同 ⇒ 新 run（重激活保留，即使快照时钟早于 endedAt）', () => {
    const newRun = activity({
      sessionId: 'b',
      active: true,
      runningRuns: [{ sessionId: 'b', runId: 'run:b:new', state: 'running' }],
      runningSessionIds: ['b'],
      observedAt: '2026-11-08T00:00:05.000Z'
    })
    expect(
      runStateFromOwnActivityGuarded('b', newRun, {
        staticState: 'cancelled',
        terminalEndedAt: endedAt,
        terminalRunId: 'run:b:old'
      })
    ).toBe('running')
  })

  it('事实终止之后**超出静默窗**观测到的活动 ⇒ 新 run（时间证据）', () => {
    const fresh = activity({
      sessionId: 'b',
      active: true,
      runningRuns: [{ sessionId: 'b', state: 'running' }],
      runningSessionIds: ['b'],
      observedAt: '2026-11-08T00:00:20.000Z'
    })
    expect(
      runStateFromOwnActivityGuarded('b', fresh, {
        staticState: 'succeeded',
        terminalEndedAt: endedAt
      })
    ).toBe('running')
  })

  it('静默窗内（confirmedAt 早于核 idle 的 busy 快照）⇒ 终态优先（N13 残余修复）', () => {
    const withinGrace = activity({
      sessionId: 'b',
      active: true,
      runningRuns: [{ sessionId: 'b', state: 'running' }],
      runningSessionIds: ['b'],
      observedAt: '2026-11-08T00:00:11.200Z' // endedAt(+11.0s) + 1.2s < 2s grace
    })
    expect(
      runStateFromOwnActivityGuarded('b', withinGrace, {
        staticState: 'cancelled',
        terminalEndedAt: endedAt
      })
    ).toBeNull()
  })

  it('无确认终态事实 / 静态非终态 ⇒ 保留旧重激活语义（等价 runStateFromOwnActivity）', () => {
    expect(
      runStateFromOwnActivityGuarded('b', staleRunning, { staticState: 'succeeded' })
    ).toBe('running')
    expect(
      runStateFromOwnActivityGuarded('b', staleRunning, { staticState: 'running', terminalEndedAt: endedAt })
    ).toBe('running')
  })

  it('无自身 run ⇒ null（调用方回退静态）', () => {
    expect(
      runStateFromOwnActivityGuarded('p', ACTIVE, { staticState: 'cancelled', terminalEndedAt: endedAt })
    ).toBeNull()
  })

  it('红先证：stale 快照不得被当作 running（反事实必抛 AssertionError）', () => {
    const guarded = runStateFromOwnActivityGuarded('b', staleRunning, {
      staticState: 'cancelled',
      terminalEndedAt: endedAt
    })
    expect(guarded).not.toBe('running')
    mustThrowAssertion(() => expect(guarded).toBe('running'))
  })
})
