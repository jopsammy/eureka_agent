/**
 * R9 T3（V 叶）：usage 节点注记（C-3 / SUP-R9-06）单测。
 *
 * 契约：
 * - 只收**复用实例**（`instanceId !== sessionId`）；
 * - 只收 `usageOriginInputId === turnOriginInputId`（当前回合）；
 * - key = `sessionId`（真实 child id；**不是** instanceId）；
 * - 同 key 冲突取 `usageCount` 较大者；相等时按 instanceId 字典序（稳定）；
 * - 红先证：先于实现落盘（RED = resolve 失败），并在用例内保留反事实断言。
 */
import { describe, expect, it } from 'vitest'

import { annotateUsageNodes, type UsageNodeAnnotation } from '../view/usageView'
import type { UsageInstance } from '../view/usageInstances'

const instance = (
  patch: Pick<UsageInstance, 'instanceId' | 'sessionId'> & Partial<UsageInstance>
): UsageInstance => ({
  childSessionId: patch.sessionId,
  usageOriginInputId: 'msg_root_t2',
  originInputId: 'msg_root_t2',
  turnIds: ['turn-2'],
  firstSeenAt: 3400,
  lastSeenAt: 6000,
  workTimeMs: 2600,
  visibleInTurns: ['turn-2'],
  usageCount: 1,
  ...patch
})

const mustThrowAssertion = (fn: () => void): boolean => {
  try {
    fn()
    return false
  } catch (error) {
    return error instanceof Error && error.name === 'AssertionError'
  }
}

describe('R9 annotateUsageNodes：复用实例 → 节点注记', () => {
  it('只标注复用实例：origin 实例（instanceId === sessionId）被忽略', () => {
    const result = annotateUsageNodes(
      [
        instance({ instanceId: 'session_child_1', sessionId: 'session_child_1' }),
        instance({ instanceId: 'reuse:msg_root_t2:session_child_1', sessionId: 'session_child_1' })
      ],
      'msg_root_t2'
    )

    expect(Object.keys(result)).toEqual(['session_child_1'])
    expect(result.session_child_1).toMatchObject<UsageNodeAnnotation>({
      instanceId: 'reuse:msg_root_t2:session_child_1',
      sessionId: 'session_child_1',
      originInputId: 'msg_root_t2',
      usageCount: 1,
      workTimeMs: 2600
    })
    mustThrowAssertion(() => expect(Object.keys(result)).toEqual(['reuse:msg_root_t2:session_child_1']))
  })

  it('只标注当前回合：origin 不匹配的复用实例被丢弃', () => {
    const result = annotateUsageNodes(
      [
        instance({ instanceId: 'reuse:msg_root_t2:session_child_1', sessionId: 'session_child_1' }),
        instance({
          instanceId: 'reuse:msg_root_t3:session_child_1',
          sessionId: 'session_child_1',
          usageOriginInputId: 'msg_root_t3',
          originInputId: 'msg_root_t3'
        })
      ],
      'msg_root_t2'
    )

    expect(result.session_child_1?.instanceId).toBe('reuse:msg_root_t2:session_child_1')
    expect(result.session_child_1?.originInputId).toBe('msg_root_t2')
    mustThrowAssertion(() => expect(result.session_child_1?.instanceId).toBe('reuse:msg_root_t3:session_child_1'))
  })

  it('turnOriginInputId=null ⇒ 空表（不猜当前回合）', () => {
    const result = annotateUsageNodes(
      [instance({ instanceId: 'reuse:msg_root_t2:session_child_1', sessionId: 'session_child_1' })],
      null
    )
    expect(result).toEqual({})
    mustThrowAssertion(() => expect(Object.keys(result).length).toBe(1))
  })

  it('同 key 冲突：usageCount 较大者胜出（不累加、不合并）', () => {
    const result = annotateUsageNodes(
      [
        instance({
          instanceId: 'reuse:msg_root_t2:session_child_1',
          sessionId: 'session_child_1',
          usageCount: 1,
          workTimeMs: 1000
        }),
        instance({
          instanceId: 'reuse:msg_root_t2b:session_child_1',
          sessionId: 'session_child_1',
          usageCount: 2,
          workTimeMs: 2000
        })
      ],
      'msg_root_t2'
    )

    expect(result.session_child_1?.instanceId).toBe('reuse:msg_root_t2b:session_child_1')
    expect(result.session_child_1?.usageCount).toBe(2)
    expect(result.session_child_1?.workTimeMs).toBe(2000)
    mustThrowAssertion(() => expect(result.session_child_1?.usageCount).toBe(3))
  })

  it('usageCount 相等：按 instanceId 字典序稳定取小者（输入顺序无关）', () => {
    const a = instance({ instanceId: 'reuse:msg_root_t2:aaa', sessionId: 'session_child_1', usageCount: 2 })
    const b = instance({ instanceId: 'reuse:msg_root_t2:bbb', sessionId: 'session_child_1', usageCount: 2 })

    const forward = annotateUsageNodes([a, b], 'msg_root_t2')
    const reversed = annotateUsageNodes([b, a], 'msg_root_t2')
    expect(forward.session_child_1?.instanceId).toBe('reuse:msg_root_t2:aaa')
    expect(reversed.session_child_1?.instanceId).toBe('reuse:msg_root_t2:aaa')
    mustThrowAssertion(() => expect(forward.session_child_1?.instanceId).toBe('reuse:msg_root_t2:bbb'))
  })

  it('key = sessionId（不是 instanceId）；多 child 各自独立', () => {
    const result = annotateUsageNodes(
      [
        instance({ instanceId: 'reuse:msg_root_t2:session_child_1', sessionId: 'session_child_1' }),
        instance({ instanceId: 'reuse:msg_root_t2:session_child_2', sessionId: 'session_child_2' })
      ],
      'msg_root_t2'
    )

    expect(Object.keys(result).sort()).toEqual(['session_child_1', 'session_child_2'])
    expect(result['reuse:msg_root_t2:session_child_1']).toBeUndefined()
    expect(result.session_child_1?.sessionId).toBe('session_child_1')
    mustThrowAssertion(() => expect(result['reuse:msg_root_t2:session_child_1']).toBeDefined())
  })

  it('workTimeMs 保留 null（不得伪 0）；纯函数不改输入', () => {
    const input = [
      instance({
        instanceId: 'reuse:msg_root_t2:session_child_1',
        sessionId: 'session_child_1',
        workTimeMs: null
      })
    ]
    const snapshot = structuredClone(input)
    const result = annotateUsageNodes(input, 'msg_root_t2')

    expect(result.session_child_1?.workTimeMs).toBeNull()
    expect(result.session_child_1?.workTimeMs).not.toBe(0)
    expect(input).toEqual(snapshot)
    mustThrowAssertion(() => expect(result.session_child_1?.workTimeMs).toBe(0))
  })

  it('反事实判据非恒真：错误期望必须 AssertionError', () => {
    const result = annotateUsageNodes(
      [instance({ instanceId: 'reuse:msg_root_t2:session_child_1', sessionId: 'session_child_1' })],
      'msg_root_t2'
    )
    expect(mustThrowAssertion(() => expect(Object.keys(result)).toHaveLength(0))).toBe(true)
    expect(mustThrowAssertion(() => expect(result.session_child_1?.originInputId).toBe('msg_root_t9'))).toBe(true)
    expect(Object.keys(result)).toHaveLength(1)
  })
})
