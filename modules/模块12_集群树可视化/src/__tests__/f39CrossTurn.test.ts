/**
 * f39 W3 / T11：跨回合存在性 = `usageInstances` origin 实例 + reuse 实例（无 occurrence 节点）。
 *
 * 判据：
 * - 同一 session 在 turn1/turn2 的 usage 实例都存在：origin 实例 id = childSessionId，
 *   复用实例 id = `reuse:<originInputId>:<childSessionId>`；
 * - R15 W2-E1：`visibleInTurns` 并集由 **origin 身份行**承载（一个 child 一个节点；reuse 行逐回合）；
 * - 真实树 node id 恒为 childSessionId（不重复 / 不被 instanceId 污染）；
 * - 归档投影只改投影 VM 的 id，不回写真实节点。
 */
import { describe, expect, it } from 'vitest'

import { buildClusterTree } from '../domain/clusterTree'
import { projectUsageInstanceIds } from '../view/archiveGrouping'
import { annotateUsageNodes } from '../view/usageView'
import { planUsageInstances } from '../view/usageInstances'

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

const CHILD = 'session_child_1'
const TURN1 = 'turn_1'
const TURN2 = 'turn_2'
const ORIGIN1 = 'origin_1'
const ORIGIN2 = 'origin_2'

const plan = () =>
  planUsageInstances({
    turns: [
      { id: TURN1, originInputId: ORIGIN1, startedAtMs: 1000, endedAtMs: 2000 },
      { id: TURN2, originInputId: ORIGIN2, startedAtMs: 3000, endedAtMs: 4000 }
    ],
    usages: [
      { childSessionId: CHILD, turnId: TURN1, atMs: 1100, endedAtMs: 1900 },
      { childSessionId: CHILD, turnId: TURN2, atMs: 3100, endedAtMs: 3900 }
    ],
    children: [{ childSessionId: CHILD, originTurnId: TURN1 }]
  })

describe('跨回合存在性（usageInstances reuse；无 occurrence 节点）', () => {
  it('origin 实例 + reuse 实例均存在；visibleInTurns 并集由身份行承载', () => {
    const { instances } = plan()
    const origin = instances.find((instance) => instance.instanceId === CHILD)
    const reuse = instances.find((instance) => instance.instanceId === `reuse:${ORIGIN2}:${CHILD}`)

    expect(origin, '自检：origin 实例存在').toBeDefined()
    expect(reuse, '自检：复用实例存在').toBeDefined()
    // R15 W2-E1（C-9）：并集由 origin 身份行承载（修复前 = ['turn_1']）；reuse 行仍逐回合历史。
    expect(origin?.visibleInTurns).toEqual([TURN1, TURN2])
    expect(reuse?.visibleInTurns).toEqual([TURN2])
    const union = new Set([...(origin?.visibleInTurns ?? []), ...(reuse?.visibleInTurns ?? [])])
    expect([...union].sort()).toEqual([TURN1, TURN2].sort())

    // 真实节点身份恒为 childSessionId（实例 id 不回写节点）。
    expect(origin?.sessionId).toBe(CHILD)
    expect(reuse?.sessionId).toBe(CHILD)

    // 红先证：反事实「身份行只有单回合」必抛（旧缺陷整行 RED）；「reuse 行含两回合」亦必抛。
    mustThrowAssertion(() => expect(origin?.visibleInTurns).toEqual([TURN1]))
    mustThrowAssertion(() => expect(reuse?.visibleInTurns).toEqual([TURN1, TURN2]))
  })

  it('当前回合 usage 注记按真实 childSessionId；归档投影不回写真实树', () => {
    const { instances } = plan()
    const annotations = annotateUsageNodes(instances, ORIGIN2)
    expect(Object.keys(annotations)).toEqual([CHILD])
    expect(annotations[CHILD].instanceId).toBe(`reuse:${ORIGIN2}:${CHILD}`)

    const vm = buildClusterTree({
      rootId: 'root',
      nodes: [
        { id: 'root', parentId: null },
        { id: CHILD, parentId: 'root' }
      ],
      stateOf: (id) => (id === 'root' ? 'running' : 'succeeded')
    })
    const projected = projectUsageInstanceIds(vm, annotations)
    expect(projected.vm.order).toContain(`reuse:${ORIGIN2}:${CHILD}`)
    // 真实 VM 不被改写（node id 唯一且恒为 childSessionId）。
    expect(vm.order).toContain(CHILD)
    expect(vm.order).not.toContain(`reuse:${ORIGIN2}:${CHILD}`)
    expect(new Set(vm.order).size).toBe(vm.order.length)

    mustThrowAssertion(() => expect(vm.order).toContain(`reuse:${ORIGIN2}:${CHILD}`))
  })
})

// F39-LIVE-1 红先证（live：root A 用 task_id=ses_* 续接 child，usage 行是核 id，
// 但树节点/归档身份是 cherry id ⇒ 旧实现 annotation 落核 key，复用 child 被过滤掉）。
// 反事实：旧实现 annotations[CHERRY] 为 undefined ⇒ 本断言抛 AssertionError。
describe('F39-LIVE-1 核 id → cherry id 归一（usage child id）', () => {
  const CHERRY = 'session_child_k2c'
  const KERNEL = 'ses_child_k2c'

  it('usage 行是核 id ⇒ 按 children.kernelSessionId 归一到 cherry', () => {
    const { instances } = planUsageInstances({
      turns: [
        { id: TURN1, originInputId: ORIGIN1, startedAtMs: 1000, endedAtMs: 2000 },
        { id: TURN2, originInputId: ORIGIN2, startedAtMs: 3000, endedAtMs: 4000 }
      ],
      usages: [
        { childSessionId: KERNEL, turnId: TURN1, atMs: 1100, endedAtMs: 1900 },
        { childSessionId: KERNEL, turnId: TURN2, atMs: 3100, endedAtMs: 3900 }
      ],
      children: [{ childSessionId: CHERRY, kernelSessionId: KERNEL, originTurnId: TURN1 }]
    })

    const origin = instances.find((instance) => instance.instanceId === CHERRY)
    const reuse = instances.find((instance) => instance.instanceId === `reuse:${ORIGIN2}:${CHERRY}`)
    expect(origin, 'origin 实例应按 cherry id 投影').toBeDefined()
    expect(reuse, 'reuse 实例应按 cherry id 投影').toBeDefined()
    expect(origin?.sessionId).toBe(CHERRY)
    expect(reuse?.sessionId).toBe(CHERRY)
    expect(instances.some((instance) => instance.sessionId === KERNEL)).toBe(false)

    const annotations = annotateUsageNodes(instances, ORIGIN2)
    expect(annotations[CHERRY]?.instanceId).toBe(`reuse:${ORIGIN2}:${CHERRY}`)
    mustThrowAssertion(() => expect(annotations[KERNEL]).toBeDefined())
  })
})
