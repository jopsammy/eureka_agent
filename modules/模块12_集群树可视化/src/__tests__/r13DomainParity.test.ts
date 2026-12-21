/**
 * F34-R13（N++）：真实 `buildClusterTree` VM 上的域层等价（parity）测试（叶 A）。
 *
 * 判据（不改任何既有测试、不凑绿）：
 * 1. `reuseEqualClusterNodes(prev, next)` 的结果与 `next` **值深等**（JSON 逐字）；
 * 2. 复用不改变 `order` / `rootId` / `stats`（值语义与 next 一致）；
 * 3. 状态-only 场景下等值复用后 `structuralKeyOf` 不变（布局键不受状态影响）；
 * 4. 拓扑变化场景下值仍深等，但结构键必须变化。
 *
 * 输入形态沿用 `src/__tests__/clusterTree.test.ts` / `stableNodes.r10.test.ts`。
 */
import { describe, expect, it } from 'vitest'

import {
  buildClusterTree,
  reuseEqualClusterNodes,
  stabilizeClusterTree,
  stateKeyOf,
  structuralKeyOf,
  type ClusterTreeSourceNode,
  type ClusterTreeVM
} from '../domain/clusterTree'
import type { SubagentState } from '../domain/state'

// ============ 样例装置 ============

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
  rootInputId: 'msg_root_r13_parity',
  nodes: [n(rootId, null, { displayName: '主会话' }), n('a', rootId), n('a1', 'a'), n('a2', 'a'), n('b', rootId), ...extraNodes],
  stateOf: (id: string): SubagentState => states[id] ?? 'unknown'
})

const assertParity = (reused: ClusterTreeVM, next: ClusterTreeVM): void => {
  // 值深等（JSON 逐字）
  expect(JSON.stringify(reused)).toBe(JSON.stringify(next))
  expect(reused).toEqual(next)
  // order / rootId / stats 不改变
  expect(reused.rootId).toBe(next.rootId)
  expect(reused.order).toEqual(next.order)
  expect(reused.stats).toEqual(next.stats)
  expect(reused.stats.total).toBe(next.stats.total)
}

// ============ 状态-only parity ============

describe('状态-only：复用的值与 next 深等，结构键不变', () => {
  it('单节点 state 变化：值深等 + 未变节点引用复用 + 结构键稳定', () => {
    const prev = buildClusterTree(
      mkInput({ rootId: 'r13-parity-state', states: { a: 'running', a1: 'succeeded', a2: 'running', b: 'running' } })
    )
    const next = buildClusterTree(
      mkInput({ rootId: 'r13-parity-state', states: { a: 'running', a1: 'succeeded', a2: 'running', b: 'failed' } })
    )

    const reused = reuseEqualClusterNodes(prev, next)
    assertParity(reused, next)

    // 状态键反映 next；结构键与 prev 一致（布局不受状态影响）
    expect(stateKeyOf(reused)).toBe(stateKeyOf(next))
    expect(stateKeyOf(reused)).not.toBe(stateKeyOf(prev))
    expect(structuralKeyOf(reused)).toBe(structuralKeyOf(prev))
    expect(structuralKeyOf(reused)).toBe(structuralKeyOf(next))

    // 身份：未变节点复用旧对象；变化节点换新对象
    for (const id of ['r13-parity-state', 'a', 'a1', 'a2']) {
      expect(reused.nodes[id]).toBe(prev.nodes[id])
    }
    expect(reused.nodes.b).not.toBe(prev.nodes.b)
    expect(reused.nodes.b.state).toBe('failed')
    expect(reused.nodes.b.terminated).toBe(true)

    // stats 随状态变化（running → terminated），且与 next 一致
    expect(reused.stats).not.toEqual(prev.stats)
    expect(reused.stats.terminated).toBe(1)
  })

  it('terminated ↔ resurrect（cancelled → running）：值深等且结构键稳定', () => {
    const prev = buildClusterTree(
      mkInput({ rootId: 'r13-parity-resurrect', states: { a: 'cancelled', b: 'running' } })
    )
    const next = buildClusterTree(
      mkInput({ rootId: 'r13-parity-resurrect', states: { a: 'running', b: 'running' } })
    )
    const reused = reuseEqualClusterNodes(prev, next)
    assertParity(reused, next)
    expect(reused.nodes.a.terminated).toBe(false)
    expect(structuralKeyOf(reused)).toBe(structuralKeyOf(prev))
    expect(stabilizeClusterTree(prev, next)).toEqual(reuseEqualClusterNodes(prev, next))
  })
})

// ============ 拓扑变化 parity ============

describe('拓扑变化：复用仍值深等，但结构键必须变化', () => {
  it('新增节点：order/stats 增长，值深等，结构键变化', () => {
    const prev = buildClusterTree(mkInput({ rootId: 'r13-parity-add', states: { a: 'running' } }))
    const next = buildClusterTree(
      mkInput({ rootId: 'r13-parity-add', states: { a: 'running' }, extraNodes: [n('c', 'a1')] })
    )

    const reused = reuseEqualClusterNodes(prev, next)
    assertParity(reused, next)
    expect(structuralKeyOf(reused)).not.toBe(structuralKeyOf(prev))
    expect(next.order).toContain('c')
    expect(reused.order.length).toBe(prev.order.length + 1)
    expect(reused.stats.total).toBe(prev.stats.total + 1)
  })

  it('删除节点：order/stats 收缩，值深等，结构键变化', () => {
    const full = mkInput({ rootId: 'r13-parity-remove', states: { a: 'running' } })
    const prev = buildClusterTree(full)
    const next = buildClusterTree({
      ...full,
      nodes: full.nodes.filter((node) => node.id !== 'b')
    })

    const reused = reuseEqualClusterNodes(prev, next)
    assertParity(reused, next)
    expect(reused.order).not.toContain('b')
    expect(reused.order.length).toBe(prev.order.length - 1)
    expect(reused.stats.total).toBe(prev.stats.total - 1)
    expect(structuralKeyOf(reused)).not.toBe(structuralKeyOf(prev))
  })

  it('改 parent：depth / children / order 变化，值深等，结构键变化', () => {
    const base = mkInput({ rootId: 'r13-parity-parent', states: { a: 'running' } })
    const prev = buildClusterTree(base)
    const next = buildClusterTree({
      ...base,
      nodes: base.nodes.map((node) => (node.id === 'b' ? { ...node, parentId: 'a' } : node))
    })

    const reused = reuseEqualClusterNodes(prev, next)
    assertParity(reused, next)
    expect(prev.nodes.b.depth).toBe(1)
    expect(next.nodes.b.depth).toBe(2)
    expect(reused.nodes.b.depth).toBe(2)
    expect(structuralKeyOf(reused)).not.toBe(structuralKeyOf(prev))
  })
})

// ============ 全等 / 首帧 ============

describe('全等与首帧：值深等且不破坏 VM 形状', () => {
  it('独立重建的同值 VM：节点复用 prev 引用，结果 JSON 与 next 逐字一致', () => {
    const input = mkInput({ rootId: 'r13-parity-equal', states: { a: 'running', a1: 'succeeded' } })
    const prev = buildClusterTree(input)
    const next = buildClusterTree(input)
    const reused = reuseEqualClusterNodes(prev, next)

    assertParity(reused, next)
    expect(structuralKeyOf(reused)).toBe(structuralKeyOf(prev))
    for (const id of prev.order) {
      expect(reused.nodes[id]).toBe(prev.nodes[id])
    }
  })

  it('prev 缺失：返回 next 引用（首帧无复制）', () => {
    const next = buildClusterTree(mkInput({ rootId: 'r13-parity-first', states: { a: 'running' } }))
    expect(reuseEqualClusterNodes(null, next)).toBe(next)
    expect(stabilizeClusterTree(null, next)).toBe(next)
  })

  it('不修改 prev / next（前后快照一致）', () => {
    const prev = buildClusterTree(mkInput({ rootId: 'r13-parity-pure', states: { a: 'running', b: 'running' } }))
    const next = buildClusterTree(mkInput({ rootId: 'r13-parity-pure', states: { a: 'running', b: 'failed' } }))
    const prevSnapshot = JSON.stringify(prev)
    const nextSnapshot = JSON.stringify(next)
    reuseEqualClusterNodes(prev, next)
    expect(JSON.stringify(prev)).toBe(prevSnapshot)
    expect(JSON.stringify(next)).toBe(nextSnapshot)
  })
})

// ============ 红先证（判据非恒真） ============

describe('红先证（反事实断言必须抛 AssertionError）', () => {
  it('RED-parity：状态-only 复用值与 next 深等时，断言「不深等」⇒ AssertionError', () => {
    const prev = buildClusterTree(mkInput({ rootId: 'r13-parity-red', states: { b: 'running' } }))
    const next = buildClusterTree(mkInput({ rootId: 'r13-parity-red', states: { b: 'failed' } }))
    const reused = reuseEqualClusterNodes(prev, next)
    expect(JSON.stringify(reused)).toBe(JSON.stringify(next)) // GREEN 前置
    expect(() => expect(JSON.stringify(reused)).not.toBe(JSON.stringify(next))).toThrow()
  })

  it('RED-structural：拓扑变化时结构键必变，断言「结构键不变」⇒ AssertionError', () => {
    const prev = buildClusterTree(mkInput({ rootId: 'r13-parity-red2', states: { a: 'running' } }))
    const next = buildClusterTree(
      mkInput({ rootId: 'r13-parity-red2', states: { a: 'running' }, extraNodes: [n('c', 'a1')] })
    )
    expect(structuralKeyOf(next)).not.toBe(structuralKeyOf(prev)) // GREEN 前置
    expect(() => expect(structuralKeyOf(next)).toBe(structuralKeyOf(prev))).toThrow()
  })
})
