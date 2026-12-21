/**
 * F02-R10 WP3（F02-DEEP10）：集群树结构/状态分段单测。
 *
 * 覆盖：
 * 1. 稳定节点对象复用（buildClusterTree）：ON 同输入复用引用；仅状态变化的节点换新对象；
 *    OFF 全部新引用；不跨 root 复用。
 * 2. 布局结构签名缓存（memoizedLayoutClusterTree）：签名不变复用 layout；order/depth/options
 *    变化换新对象且值正确；OFF 逐字回退。
 * 3. IsoPoint 值相等复用（reuseEqualIsoPoints）：全字段比较，不裁剪。
 * 4. 红先证（两跑制）：反事实断言必须抛 AssertionError（证明判据非恒真）。
 *
 * 开关：globalThis.__eureka_tree_stable_nodes（缺省 true；与 cherry 侧读同一 flag）。
 */
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import {
  buildClusterTree,
  deepValueEqual,
  layoutClusterTree,
  memoizedLayoutClusterTree,
  type ClusterTreeSourceNode
} from '../domain/clusterTree'
import { isStableTreeNodesEnabled } from '../domain/f02R10Switches'
import {
  clusterIsoPointEqual,
  reuseEqualIsoPoints,
  type ClusterIsoPoint
} from '../domain/clusterIsoGeometry'
import type { SubagentState } from '../domain/state'

const FLAG = '__eureka_tree_stable_nodes'

const setStableFlag = (value: boolean | undefined): void => {
  const target = globalThis as unknown as Record<string, unknown>
  if (value === undefined) delete target[FLAG]
  else target[FLAG] = value
}

const n = (id: string, parentId: string | null, extra: Partial<ClusterTreeSourceNode> = {}): ClusterTreeSourceNode => ({
  id,
  parentId,
  ...extra
})

interface InputSpec {
  rootId: string
  states: Record<string, SubagentState>
  extraNodes?: ClusterTreeSourceNode[]
}

const mkInput = ({ rootId, states, extraNodes = [] }: InputSpec) => ({
  rootId,
  rootInputId: 'msg_root_r10',
  nodes: [
    n(rootId, null, { displayName: '主会话' }),
    n('a', rootId),
    n('a1', 'a'),
    n('a2', 'a'),
    n('b', rootId),
    ...extraNodes
  ],
  stateOf: (id: string): SubagentState => states[id] ?? 'unknown'
})

const mustThrowAssertion = (fn: () => void): Error => {
  try {
    fn()
  } catch (error) {
    return error as Error
  }
  throw new Error('expected AssertionError, but assertion passed')
}

beforeEach(() => {
  setStableFlag(true)
})

afterEach(() => {
  setStableFlag(undefined)
})

describe('器械自检（观测对象存在，判据非空）', () => {
  it('导出面齐备且开关默认 ON', () => {
    expect(typeof buildClusterTree).toBe('function')
    expect(typeof layoutClusterTree).toBe('function')
    expect(typeof memoizedLayoutClusterTree).toBe('function')
    expect(typeof deepValueEqual).toBe('function')
    expect(typeof reuseEqualIsoPoints).toBe('function')
    expect(typeof isStableTreeNodesEnabled).toBe('function')
    expect(isStableTreeNodesEnabled()).toBe(true)
  })
})

describe('稳定节点对象复用（buildClusterTree）', () => {
  it('ON：同输入两次构建，全部节点引用相等且值相等', () => {
    const input = mkInput({ rootId: 'r10-on', states: { a: 'running', a1: 'succeeded' } })
    const first = buildClusterTree(input)
    const second = buildClusterTree(input)

    expect(second.order).toEqual(first.order)
    expect(second.stats).toEqual(first.stats)
    for (const id of first.order) {
      expect(second.nodes[id]).toBe(first.nodes[id])
      expect(second.nodes[id]).toEqual(first.nodes[id])
    }
  })

  it('ON：仅 1 个节点 state 变化 ⇒ 仅该节点换新对象，其余复用', () => {
    const before = buildClusterTree(
      mkInput({ rootId: 'r10-state', states: { a: 'running', a1: 'succeeded', a2: 'running', b: 'running' } })
    )
    const after = buildClusterTree(
      mkInput({ rootId: 'r10-state', states: { a: 'running', a1: 'succeeded', a2: 'running', b: 'failed' } })
    )

    // 值语义：仅 b 的 state/terminated 变化。
    expect(after.nodes.b.state).toBe('failed')
    expect(after.nodes.b.terminated).toBe(true)
    expect(before.nodes.b.state).toBe('running')
    expect(after.nodes.b).not.toBe(before.nodes.b)

    // 身份语义：未变节点复用旧引用。
    for (const id of ['r10-state', 'a', 'a1', 'a2']) {
      expect(after.nodes[id]).toBe(before.nodes[id])
      expect(deepValueEqual(after.nodes[id], before.nodes[id])).toBe(true)
    }
  })

  it('OFF：同一输入两次构建 ⇒ 全部新引用（逐字回退旧行为），值仍相等', () => {
    setStableFlag(false)
    const input = mkInput({ rootId: 'r10-off', states: { a: 'running', a1: 'succeeded' } })
    const first = buildClusterTree(input)
    const second = buildClusterTree(input)

    for (const id of first.order) {
      expect(second.nodes[id]).not.toBe(first.nodes[id])
      expect(second.nodes[id]).toEqual(first.nodes[id])
    }
  })

  it('不跨 root 复用：不同 rootId 下值相同的节点也不共享引用', () => {
    // 'shared' 为孤儿碎片节点（parentId 指向不存在的父），两个 root 下 VM 值逐字段相同。
    const shared: ClusterTreeSourceNode[] = [n('shared', 'ghost-parent')]
    const a = buildClusterTree(mkInput({ rootId: 'r10-root-a', states: {}, extraNodes: shared }))
    const b = buildClusterTree(mkInput({ rootId: 'r10-root-b', states: {}, extraNodes: shared }))

    expect(a.nodes.shared).toEqual(b.nodes.shared)
    expect(b.nodes.shared).not.toBe(a.nodes.shared)
  })

  it('仲裁 overlay 对象值相等 ⇒ 复用；值变化 ⇒ 换新对象（全字段比较）', () => {
    const base = mkInput({ rootId: 'r10-arb', states: { a: 'running' } })
    const overlays: Record<string, { status: 'suspected' | 'arbitrating'; silenceMs: number; updatedAtMs: number }> =
      { a: { status: 'suspected', silenceMs: 1000, updatedAtMs: 1 } }
    const first = buildClusterTree({ ...base, arbitrationOf: (id) => overlays[id] })
    const second = buildClusterTree({ ...base, arbitrationOf: (id) => ({ ...overlays[id] }) })
    expect(second.nodes.a).toBe(first.nodes.a)

    const third = buildClusterTree({
      ...base,
      arbitrationOf: (id) => (id === 'a' ? { ...overlays.a, silenceMs: 1001 } : undefined)
    })
    expect(third.nodes.a).not.toBe(second.nodes.a)
    expect(third.nodes.a.arbitration?.silenceMs).toBe(1001)
  })
})

describe('布局结构签名缓存（memoizedLayoutClusterTree）', () => {
  it('结构签名不变（含状态 tick）⇒ 复用同一 layout 引用', () => {
    const first = buildClusterTree(mkInput({ rootId: 'r10-layout', states: { a: 'running' } }))
    const l1 = memoizedLayoutClusterTree(first)
    const same = buildClusterTree(mkInput({ rootId: 'r10-layout', states: { a: 'running' } }))
    expect(memoizedLayoutClusterTree(same)).toBe(l1)

    // 仅状态变化：布局输入（order/depth/options）不变 ⇒ 同一引用。
    const stateTick = buildClusterTree(mkInput({ rootId: 'r10-layout', states: { a: 'failed' } }))
    expect(memoizedLayoutClusterTree(stateTick)).toBe(l1)
    expect(stateTick.order).toEqual(first.order)
  })

  it('order / depth 变化 ⇒ 新对象且值正确', () => {
    const baseInput = mkInput({ rootId: 'r10-layout2', states: { a: 'running' } })
    const base = buildClusterTree(baseInput)
    const l1 = memoizedLayoutClusterTree(base)

    const grown = buildClusterTree({
      ...baseInput,
      nodes: [...baseInput.nodes, n('c', 'a1')]
    })
    const l2 = memoizedLayoutClusterTree(grown)
    expect(l2).not.toBe(l1)
    expect(l2.nodes).toEqual(layoutClusterTree(grown).nodes)
    expect(l2.nodes.length).toBe(grown.order.length)
    expect(l2.nodes.find((node) => node.id === 'c')?.depth).toBe(3)
  })

  it('options 变化 ⇒ 新对象且坐标正确；options 值相同（新对象）⇒ 复用', () => {
    const vm = buildClusterTree(mkInput({ rootId: 'r10-layout3', states: { a: 'running' } }))
    const base = memoizedLayoutClusterTree(vm)
    const tall = memoizedLayoutClusterTree(vm, { rowHeight: 40 })
    expect(tall).not.toBe(base)
    expect(tall.rowHeight).toBe(40)
    expect(tall.nodes[1].y - tall.nodes[0].y).toBe(40)
    expect(tall.nodes).toEqual(layoutClusterTree(vm, { rowHeight: 40 }).nodes)
    expect(memoizedLayoutClusterTree(vm, { rowHeight: 40 })).toBe(tall)
  })

  it('OFF：逐字回退（每次新 layout 对象），值与纯函数一致', () => {
    setStableFlag(false)
    const vm = buildClusterTree(mkInput({ rootId: 'r10-layout-off', states: { a: 'running' } }))
    const l1 = memoizedLayoutClusterTree(vm)
    const l2 = memoizedLayoutClusterTree(vm)
    expect(l2).not.toBe(l1)
    expect(l2).toEqual(layoutClusterTree(vm))
  })
})

describe('IsoPoint 值相等复用（reuseEqualIsoPoints）', () => {
  const point = (id: string, x: number): ClusterIsoPoint => ({
    id,
    depth: 1,
    row: 2,
    x,
    y: -84,
    worldL: 26,
    labelX: x + 10,
    labelY: -120,
    labelWidth: 132
  })

  it('同 id 且全字段相等 ⇒ 复用旧对象；任一字段变化 ⇒ 新对象', () => {
    const first = reuseEqualIsoPoints(undefined, [point('a', 0), point('b', 52)])
    expect(first).toHaveLength(2)
    const sameValues = [point('a', 0), point('b', 52)]
    const second = reuseEqualIsoPoints(first, sameValues)
    expect(second[0]).toBe(first[0])
    expect(second[1]).toBe(first[1])
    expect(second).not.toBe(first) // 数组本身新对象（可按需 memo）

    const moved = [point('a', 0), { ...point('b', 52), labelX: 99 }]
    const third = reuseEqualIsoPoints(second, moved)
    expect(third[0]).toBe(second[0])
    expect(third[1]).not.toBe(second[1])
    expect(third[1].labelX).toBe(99)

    expect(clusterIsoPointEqual(point('a', 0), point('a', 0))).toBe(true)
    expect(clusterIsoPointEqual(point('a', 0), point('a', 1))).toBe(false)
  })
})

describe('红先证（反事实断言必须抛 AssertionError；判据非恒真）', () => {
  it('反事实：未变节点的引用被断言“已变化” ⇒ AssertionError', () => {
    const before = buildClusterTree(mkInput({ rootId: 'r10-red', states: { a: 'running', b: 'running' } }))
    const after = buildClusterTree(mkInput({ rootId: 'r10-red', states: { a: 'running', b: 'failed' } }))

    // 先证明绿侧为真（未变节点确实同引用）。
    expect(after.nodes.a).toBe(before.nodes.a)

    // 反事实：断言未变节点引用“必须变化” ⇒ 必须抛 AssertionError（否则判据恒真）。
    const error = mustThrowAssertion(() => {
      expect(after.nodes.a).not.toBe(before.nodes.a)
    })
    expect(error.name).toBe('AssertionError')
  })

  it('反事实：结构签名不变时断言“layout 引用必须不同” ⇒ AssertionError', () => {
    const vm = buildClusterTree(mkInput({ rootId: 'r10-red-layout', states: { a: 'running' } }))
    const l1 = memoizedLayoutClusterTree(vm)
    const l2 = memoizedLayoutClusterTree(vm)
    expect(l2).toBe(l1)

    const error = mustThrowAssertion(() => {
      expect(l2).not.toBe(l1)
    })
    expect(error.name).toBe('AssertionError')
  })

  it('反事实：OFF 下断言“两次构建引用相同” ⇒ AssertionError', () => {
    setStableFlag(false)
    const input = mkInput({ rootId: 'r10-red-off', states: { a: 'running' } })
    const first = buildClusterTree(input)
    const second = buildClusterTree(input)
    expect(second.nodes.a).not.toBe(first.nodes.a)

    const error = mustThrowAssertion(() => {
      expect(second.nodes.a).toBe(first.nodes.a)
    })
    expect(error.name).toBe('AssertionError')
  })
})
