/**
 * W2（2026-12-15）：resumed 帧 / 新 run 证据使旧 terminal fact 失活回归。
 *
 * 冻结契约：主进程在直接父 cherry 频道发 `subagent-start { resumed:true, runId, childSessionId,
 * childKernelSessionId, parentSessionId }`。渲染层消费前须 `noteRunIdEvidence(childId, runId,
 * 'new-run')`（无 runId 时 `noteRunStartEvidence(Date.now(),'resumed-frame')`）作废旧 fact。
 *
 * 红先证（两跑制）：旧 fact 存在且 endedAt 在当前时刻之后时，时间门会判 active；
 * 新增证据须让 `terminalFactOf` 返回 undefined（旧 fact superseded、历史保留）。
 */
import { beforeEach, describe, expect, it } from 'vitest'

import {
  RESUMED_RUN_STALE_FRAME_GRACE_MS,
  clearTerminalFacts,
  currentRunIdOf,
  currentRunStartOf,
  isReplaySubagentStart,
  isStaleUnidentifiedFrameForChild,
  latestTerminalFactOf,
  markResumedRunActive,
  noteRunIdEvidence,
  noteRunStartEvidence,
  rememberTerminalFact,
  subscribeTerminalFacts,
  terminalFactOf,
  type TerminalFact
} from '../terminalFacts'

const factOf = (over: Partial<TerminalFact> = {}): TerminalFact => ({
  state: 'failed',
  endedAt: '2026-10-25T10:00:00.000Z',
  ...over
})

beforeEach(() => {
  clearTerminalFacts()
})

describe('W2 resumed / 新 run 证据使旧 terminal fact 失活', () => {
  it('noteRunIdEvidence(..., "new-run") 无条件作废旧 fact（即使 endedAt 在未来）', () => {
    rememberTerminalFact('resume-runid', factOf({ endedAt: '2099-01-01T00:00:00.000Z' }))
    expect(terminalFactOf('resume-runid'), '前置：旧 fact 当前有效').toBeTruthy()

    noteRunIdEvidence('resume-runid', 'rs42', 'new-run')

    expect(currentRunIdOf('resume-runid')).toBe('rs42')
    expect(terminalFactOf('resume-runid'), 'new-run runId 证据使旧 fact 失活').toBeUndefined()
    const raw = latestTerminalFactOf('resume-runid')
    expect(raw?.supersededAt).toBeTruthy()
    expect(raw?.supersededBy).toBe('new-run')
    // 反事实红锚：旧 fact 仍压制 ⇒ 上一断言已抛。
    expect(() => expect(terminalFactOf('resume-runid')).toBeTruthy()).toThrow()
  })

  it('noteRunStartEvidence(..., "resumed-frame") 时间起点晚于 endedAt ⇒ 旧 fact 失活', () => {
    rememberTerminalFact('resume-time', factOf({ endedAt: '2026-10-25T10:00:00.000Z' }))
    expect(terminalFactOf('resume-time')).toBeTruthy()

    const resumedAt = Date.parse('2026-10-25T10:05:00.000Z')
    noteRunStartEvidence('resume-time', resumedAt, 'resumed-frame')

    expect(currentRunStartOf('resume-time')).toBe(resumedAt)
    expect(terminalFactOf('resume-time')).toBeUndefined()
    expect(latestTerminalFactOf('resume-time')?.supersededBy).toBe('resumed-frame')
  })

  it('isReplaySubagentStart：既有终态块（DONE，无 fact）同 task ⇒ replay；新 task ⇒ 真新 run', () => {
    expect(
      isReplaySubagentStart({
        restored: false,
        eventTask: 'A',
        existing: { task: 'A', status: 'done' },
        hasPriorTerminal: false
      }),
      'succeeded 旧块（无 fact）必须被识别为 prior terminal（同 task replay）'
    ).toBe(true)
    expect(
      isReplaySubagentStart({
        restored: false,
        eventTask: '新任务',
        existing: { task: 'A', status: 'done' },
        hasPriorTerminal: false
      }),
      '不同 task ⇒ 真新 run（不误杀）'
    ).toBe(false)
    expect(
      isReplaySubagentStart({
        restored: false,
        eventTask: 'A',
        existing: { task: 'A', status: 'writing' },
        hasPriorTerminal: false
      }),
      '非终态既有块 ⇒ 非 replay（首次/活跃路径保持）'
    ).toBe(false)
  })

  it('GAP-3：同 runId 的 new-run evidence 仍强制 supersede 旧 fact（不得早退）', () => {
    rememberTerminalFact(
      'resume-same-runid',
      factOf({ state: 'cancelled', runId: 'rs42', endedAt: '2099-01-01T00:00:00.000Z' })
    )
    // 先由终止事件记录 currentRunId = rs42（非 new-run）。
    noteRunIdEvidence('resume-same-runid', 'rs42')
    expect(currentRunIdOf('resume-same-runid')).toBe('rs42')
    expect(terminalFactOf('resume-same-runid'), '前置：同 runId fact 当前有效').toBeTruthy()

    let calls = 0
    const off = subscribeTerminalFacts(() => {
      calls += 1
    })
    // resumed 新 run 证据：runId 与旧 fact 相同仍必须强制 supersede 并 notify。
    noteRunIdEvidence('resume-same-runid', 'rs42', 'new-run')
    off()

    expect(calls, 'new-run 强制 supersede 必须 notify').toBe(1)
    expect(currentRunIdOf('resume-same-runid')).toBe('rs42')
    expect(terminalFactOf('resume-same-runid'), '旧 fact 不得继续压制').toBeUndefined()
    expect(latestTerminalFactOf('resume-same-runid')?.supersededBy).toBe('new-run')
    expect(latestTerminalFactOf('resume-same-runid')?.supersededAt).toBeTruthy()
  })

  it('GAP-4：markResumedRunActive 开启有界 grace 窗（同 child 新 resumed 刷新窗口）', () => {
    const t0 = Date.now()
    markResumedRunActive('resume-grace-child', 'rs1', t0)
    expect(isStaleUnidentifiedFrameForChild('resume-grace-child', t0 + 100)).toBe(true)
    // 新 resumed run 刷新窗口
    markResumedRunActive('resume-grace-child', 'rs2', t0 + 1000)
    expect(
      isStaleUnidentifiedFrameForChild(
        'resume-grace-child',
        t0 + 1000 + RESUMED_RUN_STALE_FRAME_GRACE_MS - 1
      )
    ).toBe(true)
    // 窗口过期 ⇒ 不再视为 stale unidentified frame
    expect(
      isStaleUnidentifiedFrameForChild(
        'resume-grace-child',
        t0 + 1000 + RESUMED_RUN_STALE_FRAME_GRACE_MS + 1
      )
    ).toBe(false)
    expect(isStaleUnidentifiedFrameForChild('resume-grace-unknown', t0)).toBe(false)
  })

  it('同 (childId, runId) 重复 noteRunIdEvidence(new-run) 幂等：不再通知、不重复改写', () => {
    rememberTerminalFact('resume-idem', factOf())
    let calls = 0
    const off = subscribeTerminalFacts(() => {
      calls += 1
    })
    noteRunIdEvidence('resume-idem', 'rs7', 'new-run')
    expect(calls).toBe(1)
    const first = latestTerminalFactOf('resume-idem')

    noteRunIdEvidence('resume-idem', 'rs7', 'new-run')
    off()
    expect(calls, '同 runId 重复帧不产生额外通知').toBe(1)
    expect(latestTerminalFactOf('resume-idem')).toBe(first)
  })
})
