/**
 * R15 W2-E1：节点身份与 usage 历史（C-1 / C-2 / C-9；spec §2.5）。
 *
 * 判据：
 * - A. 节点去重键统一为 `childSessionId`：usage 实例 id（`reuse:<origin>:<child>`）
 *   **不生成节点**（同 child 跨两回合 + 两个 usage 实例 ⇒ 仍 1 个节点）。
 * - B. `usageInstances` 降为历史/可见回合元数据：实例数量变化不改变节点集合；
 *   节点身份行（`instanceId === childSessionId`）承载跨回合 `visibleInTurns` 并集。
 * - C. 跨回合并集：origin 身份行 / 当前回合注记的 `visibleInTurns` 为两回合并集；
 *   旧回合快照保留（`createTurnSnapshot` 只派生、不删除），真实节点仍 1 个。
 *
 * 红先证（两跑制，AGENTS §4.13）：修复前
 * - 用例 1：`buildClusterTree` 把 usage 实例 id 登记成第 2 个节点 ⇒ 节点数断言抛 AssertionError；
 * - 用例 2/3：`visibleInTurns` 只有单回合（并集缺失）⇒ 断言抛 AssertionError。
 * 器械自检：每个用例先断言「构建/规划确实执行」（节点命中、实例计数、注记键数 > 0）。
 */
import { describe, expect, it } from 'vitest'

import { buildClusterTree } from '../domain/clusterTree'
import { createTurnSnapshot } from '../domain/turnArchive'
import { planUsageInstances } from '../view/usageInstances'
import { annotateUsageNodes } from '../view/usageView'

const ROOT = 'session_root_1'
const CHILD = 'session_child_1'
const TURN1 = 'turn_1'
const TURN2 = 'turn_2'
const ORIGIN1 = 'msg_root_t1'
const ORIGIN2 = 'msg_root_t2'
const REUSE_ID = `reuse:${ORIGIN2}:${CHILD}`

const mustThrowAssertion = (fn: () => void): Error => {
  try {
    fn()
  } catch (error) {
    return error as Error
  }
  throw new Error('expected AssertionError, but assertion passed')
}

const twoTurnPlan = () =>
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

describe('R15 W2-E1 · A：节点身份 = childSessionId（usage 不生成节点）', () => {
  it('同一 child 两回合 + 两个 usage 实例（含 reuse id）⇒ 仍 1 个节点', () => {
    const vm = buildClusterTree({
      rootId: ROOT,
      nodes: [
        { id: ROOT, parentId: null },
        { id: CHILD, parentId: ROOT },
        // F-4 形态：usage 历史行被当作节点数据源喂入（instanceId 不是会话身份）。
        { id: REUSE_ID, parentId: ROOT }
      ],
      stateOf: () => 'running'
    })

    // 器械自检：节点构建确实执行（根 + 真实 child 均被登记）。
    expect(vm.nodes[ROOT], '自检：根节点已构建').toBeDefined()
    expect(vm.nodes[CHILD], '自检：真实 child 节点已构建').toBeDefined()

    // 修复前：reuse: 行被登记为独立节点 ⇒ child 家族节点数 = 2（RED）。
    const childFamily = vm.order.filter((id) => id === CHILD || id.startsWith('reuse:'))
    expect(childFamily).toEqual([CHILD])
    expect(vm.order).not.toContain(REUSE_ID)
    expect(Object.keys(vm.nodes).length).toBe(2)

    // 反事实：错误期望必须抛 AssertionError（判据非恒真）。
    const error = mustThrowAssertion(() => expect(childFamily.length).toBe(2))
    expect(error.name).toBe('AssertionError')
  })

  it('节点集合不随 usage 实例数量变化（B：usage 仅元数据）', () => {
    const base = buildClusterTree({
      rootId: ROOT,
      nodes: [
        { id: ROOT, parentId: null },
        { id: CHILD, parentId: ROOT }
      ],
      stateOf: () => 'running'
    })
    const plan = twoTurnPlan()
    // 器械自检：usage 规划确实执行（两实例）。
    expect(plan.instances.length, '自检：usage 实例已生成').toBe(2)

    const withUsageRows = buildClusterTree({
      rootId: ROOT,
      nodes: [
        { id: ROOT, parentId: null },
        { id: CHILD, parentId: ROOT },
        ...plan.instances.map((instance) => ({ id: instance.instanceId, parentId: ROOT }))
      ],
      stateOf: () => 'running'
    })

    expect(withUsageRows.order).toEqual(base.order)
    expect(Object.keys(withUsageRows.nodes).sort()).toEqual(Object.keys(base.nodes).sort())

    const error = mustThrowAssertion(() =>
      expect(withUsageRows.order.length).toBe(base.order.length + plan.instances.length)
    )
    expect(error.name).toBe('AssertionError')
  })
})

describe('R15 W2-E1 · C：跨回合 visibleInTurns 取并集（旧快照保留）', () => {
  it('origin 身份行的 visibleInTurns = 两回合并集（reuse 行仍逐回合）', () => {
    const plan = twoTurnPlan()
    const origin = plan.instances.find((instance) => instance.instanceId === CHILD)
    const reuse = plan.instances.find((instance) => instance.instanceId === REUSE_ID)

    // 器械自检：两实例均存在（origin 身份行 + reuse 历史行）。
    expect(origin, '自检：origin 身份行存在').toBeDefined()
    expect(reuse, '自检：reuse 历史行存在').toBeDefined()

    expect(origin?.visibleInTurns).toEqual([TURN1, TURN2])
    // 历史行仍逐回合（降为历史，不改写 origin）。
    expect(reuse?.visibleInTurns).toEqual([TURN2])
    expect(origin?.usageOriginInputId).toBe(ORIGIN1)

    const error = mustThrowAssertion(() => expect(origin?.visibleInTurns).toEqual([TURN1]))
    expect(error.name).toBe('AssertionError')
  })

  it('usage 注记携带跨回合并集（usage 视图不生成节点）', () => {
    const plan = twoTurnPlan()
    const annotations = annotateUsageNodes(plan.instances, ORIGIN2)

    // 器械自检：当前回合复用注记存在，且键仍是真实 childSessionId。
    expect(Object.keys(annotations), '自检：注记键 = childSessionId').toEqual([CHILD])

    expect(annotations[CHILD].instanceId).toBe(REUSE_ID)
    expect(annotations[CHILD].sessionId).toBe(CHILD)
    expect([...(annotations[CHILD].visibleInTurns ?? [])].sort()).toEqual([TURN1, TURN2].sort())

    const error = mustThrowAssertion(() =>
      expect(annotations[CHILD].visibleInTurns ?? []).toEqual([TURN2])
    )
    expect(error.name).toBe('AssertionError')
  })

  it('旧回合快照保留：history 记录携带原节点，节点仍 1（不删快照）', () => {
    const turn1Vm = buildClusterTree({
      rootId: ROOT,
      nodes: [
        { id: ROOT, parentId: null },
        { id: CHILD, parentId: ROOT }
      ],
      rootInputId: ORIGIN1,
      stateOf: () => 'succeeded'
    })
    const snapshot = createTurnSnapshot({ vm: turn1Vm, originInputId: ORIGIN1 })
    const currentVm = buildClusterTree({
      rootId: ROOT,
      nodes: [
        { id: ROOT, parentId: null },
        { id: CHILD, parentId: ROOT }
      ],
      rootInputId: ORIGIN2,
      stateOf: () => 'running'
    })

    // 器械自检：快照确实由真实节点构建（非空且冻结）。
    expect(snapshot.nodeIds.length, '自检：快照含真实节点').toBeGreaterThan(0)
    expect(Object.isFrozen(snapshot)).toBe(true)

    // 旧快照不删；同 child 在两个断面仍是同一身份（各断面内 1 个节点）。
    expect(snapshot.nodeIds).toContain(CHILD)
    expect(currentVm.order.filter((id) => id === CHILD)).toHaveLength(1)
    expect(Object.isFrozen(snapshot.snapshot.nodes[CHILD])).toBe(true)
  })
})
