/**
 * F34-R13（N++）：结构/状态分离域层单测（叶 A）。
 *
 * 依据 `test_reports/f34/r12_equiv3/decision/DECISION_NPLUSPLUS_R13.md` §3.1/§3.2/§3.4：
 * - 布局只依赖拓扑（`structuralKeyOf`：root/order/parent/children/depth）；
 * - 状态变化只影响状态键（`stateKeyOf`：state/terminated/displayName）；
 * - 状态-only 更新可复用等值节点对象（`reuseEqualClusterNodes`）；
 * - 后代数一次预计算（`descendantCountsOf`，含环形防御）。
 *
 * 本文件只测域层纯函数，不做性能结论；实现正本 = `src/domain/structureState.ts`，
 * 单入口再导出 = `src/domain/clusterTree.ts`（B/D 可直接 import）。
 */
import { describe, expect, it } from 'vitest'

import {
  buildClusterTree,
  descendantCountsOf,
  reuseEqualClusterNodes,
  stabilizeClusterTree,
  stateKeyOf,
  structuralKeyOf,
  type ClusterStats,
  type ClusterTreeNodeVM,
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

const EMPTY_STATS: ClusterStats = {
  total: 0,
  running: 0,
  blocked: 0,
  requested: 0,
  completed: 0,
  terminated: 0,
  unknown: 0
}

const build = (
  rootId: string,
  nodes: ClusterTreeSourceNode[],
  states: Record<string, SubagentState> = {}
): ClusterTreeVM =>
  buildClusterTree({
    rootId,
    rootInputId: 'msg_root_r13',
    nodes,
    stateOf: (id): SubagentState => states[id] ?? 'unknown'
  })

/** 手写节点（用于构造环形/菱形等 buildClusterTree 会 fail-loud 的防御性输入）。 */
const nodeVM = (id: string, children: string[], parentId: string | null = null, depth = 0): ClusterTreeNodeVM => ({
  id,
  parentId,
  depth,
  rootId: id,
  role: 'unknown',
  state: 'unknown',
  displayName: id,
  children,
  terminated: false,
  originInputId: null,
  originSource: 'unassigned',
  syntheticContinuation: false,
  newTurn: false
})

const vmOf = (rootId: string, nodes: ClusterTreeNodeVM[], order: string[]): ClusterTreeVM => ({
  rootId,
  nodes: Object.fromEntries(nodes.map((node) => [node.id, node])),
  order,
  stats: EMPTY_STATS
})

/** 链：r → a → a1 → a2。 */
const buildChain = (): ClusterTreeVM =>
  vmOf(
    'r',
    [
      nodeVM('r', ['a'], null, 0),
      nodeVM('a', ['a1'], 'r', 1),
      nodeVM('a1', ['a2'], 'a', 2),
      nodeVM('a2', [], 'a1', 3)
    ],
    ['r', 'a', 'a1', 'a2']
  )

/** 多分支：r → [a, b]；a → [a1, a2]；b → [b1]。 */
const buildBranch = (): ClusterTreeVM =>
  vmOf(
    'r',
    [
      nodeVM('r', ['a', 'b'], null, 0),
      nodeVM('a', ['a1', 'a2'], 'r', 1),
      nodeVM('a1', [], 'a', 2),
      nodeVM('a2', [], 'a', 2),
      nodeVM('b', ['b1'], 'r', 1),
      nodeVM('b1', [], 'b', 2)
    ],
    ['r', 'a', 'a1', 'a2', 'b', 'b1']
  )

// ============ 器械自检 ============

describe('器械自检（单入口再导出可用，判据非空）', () => {
  it('导出面齐备；stabilizeClusterTree 是 reuseEqualClusterNodes 的同一函数', () => {
    for (const fn of [structuralKeyOf, stateKeyOf, reuseEqualClusterNodes, descendantCountsOf, stabilizeClusterTree]) {
      expect(typeof fn).toBe('function')
    }
    expect(stabilizeClusterTree).toBe(reuseEqualClusterNodes)
  })
})

// ============ 结构键 vs 状态键 ============

describe('structuralKeyOf / stateKeyOf：状态-only 变化不污染结构键', () => {
  const nodes = [n('main', null, { displayName: '主会话' }), n('a', 'main'), n('a1', 'a'), n('b', 'main')]

  it('只改节点 state（running → failed）：结构键不变，状态键变化', () => {
    const before = build('r13-ss-state', nodes, { main: 'running', a: 'running', b: 'running' })
    const after = build('r13-ss-state', nodes, { main: 'running', a: 'running', b: 'failed' })

    expect(before.nodes.b.state).toBe('running')
    expect(after.nodes.b.state).toBe('failed')

    expect(structuralKeyOf(after)).toBe(structuralKeyOf(before))
    expect(stateKeyOf(after)).not.toBe(stateKeyOf(before))
  })

  it('只改 terminated 衍生态（succeeded ↔ cancelled）：结构键不变，状态键变化', () => {
    const before = build('r13-ss-term', nodes, { a: 'succeeded' })
    const after = build('r13-ss-term', nodes, { a: 'cancelled' })
    expect(before.nodes.a.terminated).toBe(false)
    expect(after.nodes.a.terminated).toBe(true)
    expect(structuralKeyOf(after)).toBe(structuralKeyOf(before))
    expect(stateKeyOf(after)).not.toBe(stateKeyOf(before))
  })

  it('只改 displayName：结构键不变，状态键变化（状态键含展示名）', () => {
    const renamed = [n('main', null, { displayName: '主会话' }), n('a', 'main', { displayName: '改名后' })]
    const before = build(
      'r13-ss-name',
      [n('main', null, { displayName: '主会话' }), n('a', 'main', { displayName: '旧名' })],
      { a: 'running' }
    )
    const after = build('r13-ss-name', renamed, { a: 'running' })
    expect(after.nodes.a.displayName).toBe('改名后')
    expect(structuralKeyOf(after)).toBe(structuralKeyOf(before))
    expect(stateKeyOf(after)).not.toBe(stateKeyOf(before))
  })

  it('空树/缺失：返回占位键（不抛）', () => {
    expect(structuralKeyOf(null)).toBe('∅')
    expect(stateKeyOf(undefined)).toBe('∅')
  })
})

describe('structuralKeyOf：拓扑变化（增删/顺序/父级/深度）必须变化', () => {
  const base = [n('main', null), n('a', 'main'), n('b', 'main')]

  it('新增子节点 ⇒ 结构键变化；删除子节点 ⇒ 结构键变化', () => {
    const prev = build('r13-ss-topo', base)
    const added = build('r13-ss-topo', [...base, n('c', 'a')])
    const removed = build('r13-ss-topo', [n('main', null), n('a', 'main')])
    expect(structuralKeyOf(added)).not.toBe(structuralKeyOf(prev))
    expect(structuralKeyOf(removed)).not.toBe(structuralKeyOf(prev))
  })

  it('child 声明顺序变化 ⇒ order 变化 ⇒ 结构键变化', () => {
    const ab = build('r13-ss-order', [n('main', null), n('a', 'main'), n('b', 'main')])
    const ba = build('r13-ss-order', [n('main', null), n('b', 'main'), n('a', 'main')])
    expect(ba.order).not.toEqual(ab.order)
    expect(structuralKeyOf(ba)).not.toBe(structuralKeyOf(ab))
  })

  it('改 parent ⇒ 结构键变化（depth 随之变化）', () => {
    const before = build('r13-ss-parent', [n('main', null), n('a', 'main'), n('b', 'main'), n('c', 'main')])
    const after = build('r13-ss-parent', [n('main', null), n('a', 'main'), n('b', 'a'), n('c', 'main')])
    expect(before.nodes.b.depth).toBe(1)
    expect(after.nodes.b.depth).toBe(2)
    expect(structuralKeyOf(after)).not.toBe(structuralKeyOf(before))
  })

  it('children 集合变化 ⇒ 结构键变化（父节点 children 参与键）', () => {
    const before = build('r13-ss-children', [n('main', null), n('a', 'main')])
    const after = build('r13-ss-children', [n('main', null), n('a', 'main'), n('a1', 'a')])
    expect(before.nodes.a.children).toEqual([])
    expect(after.nodes.a.children).toEqual(['a1'])
    expect(structuralKeyOf(after)).not.toBe(structuralKeyOf(before))
  })
})

// ============ 等值节点复用 ============

describe('reuseEqualClusterNodes：未变节点引用复用，变化节点换新对象', () => {
  const nodes = [n('main', null, { displayName: '主会话' }), n('a', 'main'), n('a1', 'a'), n('b', 'main')]

  it('状态-only：未变节点 === 旧对象；变化节点为新对象且值正确', () => {
    const prev = build('r13-ss-reuse', nodes, { a: 'running', a1: 'running', b: 'running' })
    const next = build('r13-ss-reuse', nodes, { a: 'running', a1: 'running', b: 'failed' })
    const reused = reuseEqualClusterNodes(prev, next)

    for (const id of ['main', 'a', 'a1']) {
      expect(reused.nodes[id]).toBe(prev.nodes[id])
      expect(reused.nodes[id]).toEqual(next.nodes[id])
    }
    expect(reused.nodes.b).not.toBe(prev.nodes.b)
    expect(reused.nodes.b.state).toBe('failed')
    expect(reused.nodes.b.terminated).toBe(true)
    // 值语义与 next 逐字一致（只换引用身份，不改值）
    expect(reused).toEqual(next)
    expect(JSON.stringify(reused)).toBe(JSON.stringify(next))
  })

  it('全等（同一 VM 或其浅拷贝）⇒ 返回 prev 引用', () => {
    const prev = build('r13-ss-reuse-same', nodes, { a: 'running' })
    expect(reuseEqualClusterNodes(prev, prev)).toBe(prev)
    // 浅拷贝共享 nodes/order/stats 引用 ⇒ 全等分支返回 prev
    expect(reuseEqualClusterNodes(prev, { ...prev })).toBe(prev)
  })

  it('prev 缺失 ⇒ 原样返回 next（首帧不复制）', () => {
    const next = build('r13-ss-reuse-new', nodes, { a: 'running' })
    expect(reuseEqualClusterNodes(null, next)).toBe(next)
    expect(reuseEqualClusterNodes(undefined, next)).toBe(next)
  })

  it('独立重建的同值 VM：节点复用旧引用，VM 值深等（不返回 prev，因节点对象身份是新的）', () => {
    const first = build('r13-ss-reuse-rebuild', nodes, { a: 'running' })
    const second = build('r13-ss-reuse-rebuild', nodes, { a: 'running' })
    const reused = reuseEqualClusterNodes(first, second)

    for (const id of first.order) {
      expect(reused.nodes[id]).toBe(first.nodes[id])
      expect(reused.nodes[id]).toEqual(second.nodes[id])
    }
    expect(JSON.stringify(reused)).toBe(JSON.stringify(second))
  })

  it('不修改输入（prev / next 快照前后一致）', () => {
    const prev = build('r13-ss-immutable', nodes, { a: 'running', b: 'running' })
    const next = build('r13-ss-immutable', nodes, { a: 'running', b: 'failed' })
    const prevSnapshot = JSON.stringify(prev)
    const nextSnapshot = JSON.stringify(next)
    reuseEqualClusterNodes(prev, next)
    expect(JSON.stringify(prev)).toBe(prevSnapshot)
    expect(JSON.stringify(next)).toBe(nextSnapshot)
  })
})

// ============ 后代计数 ============

describe('descendantCountsOf：一次预计算，链/多分支/环防御', () => {
  it('链：逐层后代数正确', () => {
    const counts = descendantCountsOf(buildChain())
    expect(counts.get('r')).toBe(3)
    expect(counts.get('a')).toBe(2)
    expect(counts.get('a1')).toBe(1)
    expect(counts.get('a2')).toBe(0)
  })

  it('多分支：父节点合计子树规模，叶为 0', () => {
    const counts = descendantCountsOf(buildBranch())
    expect(counts.get('r')).toBe(5)
    expect(counts.get('a')).toBe(2)
    expect(counts.get('a1')).toBe(0)
    expect(counts.get('a2')).toBe(0)
    expect(counts.get('b')).toBe(1)
    expect(counts.get('b1')).toBe(0)
  })

  it('环防御：两节点互指 / 自环按已访问集合去重，不无限循环', () => {
    const cyclic = vmOf(
      'r',
      [nodeVM('a', ['b']), nodeVM('b', ['a']), nodeVM('c', ['c'])],
      ['a', 'b', 'c']
    )
    const counts = descendantCountsOf(cyclic)
    expect(counts.get('a')).toBe(1) // b 计入，回指 a 不重复计
    expect(counts.get('b')).toBe(1) // a 计入，回指 b 不重复计
    expect(counts.get('c')).toBe(0) // 自环不计自己
  })

  it('菱形重复可达：同一后代只计一次', () => {
    const diamond = vmOf(
      'r',
      [nodeVM('r', ['a', 'b']), nodeVM('a', ['c'], 'r', 1), nodeVM('b', ['c'], 'r', 1), nodeVM('c', [], 'a', 2)],
      ['r', 'a', 'b', 'c']
    )
    const counts = descendantCountsOf(diamond)
    expect(counts.get('r')).toBe(3) // a, b, c（c 不重复计）
    expect(counts.get('a')).toBe(1)
    expect(counts.get('b')).toBe(1)
    expect(counts.get('c')).toBe(0)
  })

  it('空/缺失输入 ⇒ 空 Map（不抛）', () => {
    expect(descendantCountsOf(null).size).toBe(0)
    expect(descendantCountsOf(undefined).size).toBe(0)
    expect(descendantCountsOf(vmOf('', [], [])).size).toBe(0)
  })
})

// ============ 红先证（判据非恒真；反事实必须抛 AssertionError） ============

describe('红先证（两跑制：反事实断言必须抛 AssertionError）', () => {
  const nodes = [n('main', null), n('a', 'main'), n('b', 'main')]

  it('RED-structural：状态-only 时断言「结构键必变」⇒ AssertionError', () => {
    const before = build('r13-ss-red', nodes, { a: 'running', b: 'running' })
    const after = build('r13-ss-red', nodes, { a: 'running', b: 'failed' })
    expect(structuralKeyOf(after)).toBe(structuralKeyOf(before)) // GREEN 前置
    expect(() => expect(structuralKeyOf(after)).not.toBe(structuralKeyOf(before))).toThrow()
  })

  it('RED-state：状态变化时断言「状态键不变」⇒ AssertionError', () => {
    const before = build('r13-ss-red2', nodes, { b: 'running' })
    const after = build('r13-ss-red2', nodes, { b: 'failed' })
    expect(stateKeyOf(after)).not.toBe(stateKeyOf(before)) // GREEN 前置
    expect(() => expect(stateKeyOf(after)).toBe(stateKeyOf(before))).toThrow()
  })

  it('RED-reuse：未变节点引用相等时断言「引用必不同」⇒ AssertionError', () => {
    const prev = build('r13-ss-red3', nodes, { a: 'running', b: 'running' })
    const next = build('r13-ss-red3', nodes, { a: 'running', b: 'failed' })
    const reused = reuseEqualClusterNodes(prev, next)
    expect(reused.nodes.a).toBe(prev.nodes.a) // GREEN 前置
    expect(() => expect(reused.nodes.a).not.toBe(prev.nodes.a)).toThrow()
  })

  it('RED-descendants：链计数正确时断言「环外多计 1」⇒ AssertionError', () => {
    const counts = descendantCountsOf(buildChain())
    expect(counts.get('r')).toBe(3) // GREEN 前置
    expect(() => expect(counts.get('r')).toBe(4)).toThrow()
  })
})
