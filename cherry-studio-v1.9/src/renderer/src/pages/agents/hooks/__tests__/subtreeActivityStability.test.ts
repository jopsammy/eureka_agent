/**
 * P2（F02 round 8）：子树活动结构性等价守卫。
 *
 * 判据：1.5s 轮询返回的等价活动（字段/嵌套 run 全等、仅对象身份不同）必须判等，
 * 使 setSubtreeActivities 保持旧引用；任一可见字段变化必须判不等。
 */
import type { SubtreeActivity } from '@eureka/cluster-tree'
import { describe, expect, it } from 'vitest'

import { subtreeActivityMapEqual } from '../subtreeActivityStability'

const activity = (over: Partial<SubtreeActivity> = {}): SubtreeActivity => ({
  sessionId: 'session_a',
  active: true,
  runningRuns: [{ sessionId: 'session_a', runId: 'run_1', state: 'running' }],
  runningSessionIds: ['session_a'],
  activityUnknown: false,
  source: 'cherry_projection',
  observedAt: '2026-11-09T00:00:00.000Z',
  ...over
})

describe('subtreeActivityMapEqual (P2 stability guard)', () => {
  it('treats equal-content maps with distinct object identities as equal', () => {
    const prev = {
      a: activity(),
      b: activity({ sessionId: 'session_b', runningRuns: [], runningSessionIds: [] })
    }
    const next = {
      a: activity(),
      b: activity({ sessionId: 'session_b', runningRuns: [], runningSessionIds: [] })
    }
    expect(prev).not.toBe(next)
    expect(prev.a).not.toBe(next.a)
    expect(subtreeActivityMapEqual(prev, next)).toBe(true)
  })

  it('detects changes in scalar fields', () => {
    expect(subtreeActivityMapEqual({ a: activity() }, { a: activity({ active: false }) })).toBe(false)
  })

  it('ignores observedAt for nodes without a confirmed terminal fact', () => {
    expect(
      subtreeActivityMapEqual({ a: activity() }, { a: activity({ observedAt: '2026-11-09T00:00:01.000Z' }) })
    ).toBe(true)
  })

  it('compares observedAt for nodes with a confirmed terminal fact', () => {
    expect(
      subtreeActivityMapEqual(
        { a: activity() },
        { a: activity({ observedAt: '2026-11-09T00:00:01.000Z' }) },
        new Set(['a'])
      )
    ).toBe(false)
  })

  it('detects changes in nested running runs', () => {
    expect(
      subtreeActivityMapEqual(
        { a: activity() },
        { a: activity({ runningRuns: [{ sessionId: 'session_a', runId: 'run_2', state: 'running' }] }) }
      )
    ).toBe(false)
  })

  it('detects key-set changes', () => {
    expect(subtreeActivityMapEqual({ a: activity() }, {})).toBe(false)
    expect(subtreeActivityMapEqual({}, { a: activity() })).toBe(false)
    expect(subtreeActivityMapEqual({}, {})).toBe(true)
  })
})
