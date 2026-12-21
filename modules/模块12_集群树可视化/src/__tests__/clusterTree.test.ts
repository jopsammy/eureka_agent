/**
 * f27 WP-A（B1/IS1）：集群树数据/布局纯函数层单测（C1 契约落地）。
 *
 * 契约 C1（2026-10-17 主线程冻结，逐字为准；实现首部同文冻结）：
 *   ClusterTreeVM { rootId; nodes: Record<id,ClusterTreeNodeVM>; order: string[]; stats: ClusterStats }
 *   ClusterTreeNodeVM { id; parentId; depth; rootId; role; state; displayName; children; terminated }
 *
 * 闭合判据（topology §三 WP-A 行 / checklist §二）：
 * - 单测全绿；给定 (forest, stateOf) → stats.running === 状态机 deriveProjections isRunning 计数（可复算）；
 * - layoutClusterTree 纯函数（同输入同输出、不改输入）；
 * - 边界：孤儿（不静默挂根/不静默丢）/ 环（fail-loud）/ 大 N（计数守恒）。
 *
 * 红先证（AGENTS §4.13：两跑制）：
 * - 本文件先于实现落盘并跑红（模块不存在 ⇒ 采集期失败，见 test_reports/f27/wp-a/run1_red_no_impl.log）；
 * - 实现后「RED 反事实」用例子集独立成跑：故意断言错的期望、期望内层 AssertionError（非恒真证明）；
 * - GREEN = 正向断言全量（run2_green_full.log）。
 *
 * 变更文档：.trae/documents/20261017_模块0_f27WP-A集群树数据布局纯函数.md
 * 证据：test_reports/f27/wp-a/**
 */
import { describe, expect, it } from 'vitest'

import {
  buildClusterTree,
  bucketOfState,
  clusterActivity,
  clusterTreeDiagnostics,
  CLUSTER_ACTIVITY_DEFAULT_THRESHOLD,
  ClusterTreeError,
  layoutClusterTree,
  partitionClusterTree,
  type ClusterNodeBucket,
  type ClusterStats,
  type ClusterStateRead,
  type ClusterTreeNodeVM,
  type ClusterTreeSourceNode,
  type ClusterTreeVM
} from '../domain/clusterTree'
import { deriveProjections, SUBAGENT_STATES, type SubagentState } from '../domain/state'
import { SubagentTreeError } from '../domain/forest'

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

const STATE_TABLE_A: Record<string, SubagentState> = {
  main: 'running', // 根不计入 stats（子会话口径显式）
  c1: 'spawning',
  c2: 'running',
  c3: 'settling',
  c4: 'blocked',
  c5: 'requested',
  c6: 'succeeded',
  c7: 'failed',
  c8: 'cancelled',
  c9: 'unknown'
}

/** 夹具 A：root 1 节点（自身 state=running，证明不入 stats 的子会话口径）+ 9 态子会话各 1。 */
const buildFixtureA = (): ClusterTreeVM =>
  buildClusterTree({
    rootId: 'main',
    nodes: [
      n('main', null, { displayName: '主会话' }),
      n('c1', 'main'),
      n('c2', 'main'),
      n('c3', 'main'),
      n('c4', 'main'),
      n('c5', 'main'),
      n('c6', 'main'),
      n('c7', 'main'),
      n('c8', 'main'),
      n('c9', 'main')
    ],
    stateOf: (id) => STATE_TABLE_A[id]
  })

/** 独立复算：stats ← VM 节点（经状态机 deriveProjections + 封闭态枚举；不依赖实现内部桶函数）。 */
const recomputeStats = (vm: ClusterTreeVM): ClusterStats => {
  const stats: ClusterStats = { ...EMPTY_STATS }
  for (const id of vm.order) {
    if (id === vm.rootId) continue // 子会话口径：根主会话不计入
    stats.total += 1
    const state = vm.nodes[id].state
    const proj = deriveProjections(state)
    if (proj.isRunning) stats.running += 1
    else if (proj.isBlocked) stats.blocked += 1
    else if (proj.isTerminal) {
      if (state === 'succeeded') stats.completed += 1
      else if (state === 'failed' || state === 'cancelled') stats.terminated += 1
      else stats.unknown += 1
    } else stats.requested += 1
  }
  return stats
}

const nodeVM = (id: string): ClusterTreeNodeVM => ({
  id,
  parentId: null,
  depth: 0,
  rootId: id,
  role: 'unknown',
  state: 'unknown',
  displayName: id,
  children: [],
  terminated: false,
  originInputId: null,
  originSource: 'unassigned',
  syntheticContinuation: false,
  newTurn: false
})

// ============ C1 契约形状（冻结逐字） ============

describe('C1 契约形状（冻结：VM/节点字段无缺失无多余）', () => {
  it('VM 顶层字段 = {rootId, nodes, order, stats}；节点字段 = C1 九字段 + R3-1 原点四字段', () => {
    const vm = buildFixtureA()
    expect(Object.keys(vm).sort()).toEqual(['nodes', 'order', 'rootId', 'stats'])
    // 旧引文（C1 冻结九字段，2026-10-17）：
    //   ['children','depth','displayName','id','parentId','role','rootId','state','terminated']
    // R3-1（H3=D）契约扩展：新增 originInputId / originSource / syntheticContinuation / newTurn。
    expect(Object.keys(vm.nodes['c1']).sort()).toEqual(
      [
        'children',
        'depth',
        'displayName',
        'id',
        'newTurn',
        'originInputId',
        'originSource',
        'parentId',
        'role',
        'rootId',
        'state',
        'syntheticContinuation',
        'terminated'
      ].sort()
    )
    // 负例：禁止 turnKey / turn_key / round_* 存储键（R-M13-12）。
    expect(Object.keys(vm.nodes['c1']).some((k) => /^(turnKey|turn_key|round_)/.test(k))).toBe(false)
    expect(vm.rootId).toBe('main')
    expect(vm.order).toEqual(['main', 'c1', 'c2', 'c3', 'c4', 'c5', 'c6', 'c7', 'c8', 'c9'])
    expect(vm.nodes['c1'].parentId).toBe('main')
    expect(vm.nodes['c1'].depth).toBe(1)
    expect(vm.nodes['c1'].rootId).toBe('main')
    expect(vm.nodes['main'].children).toEqual(['c1', 'c2', 'c3', 'c4', 'c5', 'c6', 'c7', 'c8', 'c9'])
  })
})

// ============ stats 与状态机投影同口径（可复算） ============

describe('stats 同口径（子会话口径 · 可复算）', () => {
  it('9 态各 1：stats 逐桶精确值 + 与独立复算一致 + 分区守恒', () => {
    const vm = buildFixtureA()
    expect(vm.stats).toEqual({
      total: 9,
      running: 3, // spawning + running + settling（isRunning 集）
      blocked: 1,
      requested: 1,
      completed: 1,
      terminated: 2, // failed + cancelled
      unknown: 1
    })
    expect(vm.stats).toEqual(recomputeStats(vm)) // 独立复算（deriveProjections）
    // WP-A 闭合信号逐字：stats.running === 状态机 isRunning 计数
    const runningCount = vm.order.filter((id) => id !== 'main' && deriveProjections(vm.nodes[id].state).isRunning).length
    expect(vm.stats.running).toBe(runningCount)
    // 分区完备：6 桶和 === total；total === order − 根
    const sum =
      vm.stats.running + vm.stats.blocked + vm.stats.requested + vm.stats.completed + vm.stats.terminated + vm.stats.unknown
    expect(sum).toBe(vm.stats.total)
    expect(vm.stats.total).toBe(vm.order.length - 1)
  })

  it('根主会话：入树入节点但不入 cluster stats（口径显式；节点自身状态照常派生）', () => {
    const vm = buildClusterTree({
      rootId: 'main',
      nodes: [n('main', null), n('c1', 'main')],
      stateOf: (id) => (id === 'main' ? 'failed' : 'succeeded')
    })
    expect(vm.nodes['main'].state).toBe('failed')
    expect(vm.nodes['main'].terminated).toBe(true) // 节点级标记照常派生
    expect(vm.stats).toEqual({ ...EMPTY_STATS, total: 1, completed: 1 }) // 根失败不计入 terminated
  })

  it('bucketOfState：9 态全划分（6 桶恰分封闭枚举，与 SUBAGENT_STATES 对齐）', () => {
    const table: Array<[SubagentState, ClusterNodeBucket]> = [
      ['requested', 'requested'],
      ['spawning', 'running'],
      ['running', 'running'],
      ['blocked', 'blocked'],
      ['settling', 'running'],
      ['succeeded', 'completed'],
      ['failed', 'terminated'],
      ['cancelled', 'terminated'],
      ['unknown', 'unknown']
    ]
    const covered = new Set<string>()
    for (const [state, bucket] of table) {
      expect(bucketOfState(state)).toBe(bucket)
      covered.add(state)
    }
    expect([...covered].sort()).toEqual([...SUBAGENT_STATES].sort()) // 恰好覆盖封闭枚举
    // 契约冻结口径交叉核对：blocked 属基态但不在 isRunning 集
    expect(deriveProjections('blocked').isRunning).toBe(false)
    expect(deriveProjections('blocked').isBlocked).toBe(true)
  })

  it('terminated 节点字段 = 桶 terminated（failed/cancelled 真；其余假）', () => {
    const vm = buildFixtureA()
    expect(vm.nodes['c7'].terminated).toBe(true)
    expect(vm.nodes['c8'].terminated).toBe(true)
    for (const id of ['c1', 'c2', 'c3', 'c4', 'c5', 'c6', 'c9']) {
      expect(vm.nodes[id].terminated).toBe(false)
    }
  })
})

// ============ 状态读取（唯一口径：经状态机归一，不冒充） ============

describe('状态读取归一（stateOf 仅作读取；词表外/缺失 → unknown）', () => {
  it('字符串 / 投影记录 / 旧块词表 / 垃圾 / 缺失 均经状态机归一', () => {
    const table: Record<string, ClusterStateRead> = {
      main: 'running',
      a: 'writing', // 旧块词表 → running（coerceLegacyState 委托）
      b: { state: 'succeeded' }, // 投影记录形态（project() 结果）
      c: '垃圾词',
      d: undefined
    }
    const vm = buildClusterTree({
      rootId: 'main',
      nodes: [n('main', null), n('a', 'main'), n('b', 'main'), n('c', 'main'), n('d', 'main')],
      stateOf: (id) => table[id]
    })
    expect(vm.nodes['a'].state).toBe('running')
    expect(vm.nodes['b'].state).toBe('succeeded')
    expect(vm.nodes['c'].state).toBe('unknown')
    expect(vm.nodes['d'].state).toBe('unknown')
  })

  it('无 stateOf：显式 unknown（读路径降级，不冒充已知态）', () => {
    const vm = buildClusterTree({ rootId: 'main', nodes: [n('main', null), n('a', 'main')] })
    expect(vm.nodes['a'].state).toBe('unknown')
    expect(vm.stats.unknown).toBe(1)
  })
})

// ============ 归属/层级唯一口径（只读消费森林派生） ============

describe('归属与层级（I3：经 SubagentForest 派生）', () => {
  it('嵌套树：depth/rootId/children/order（先序）逐点校验', () => {
    const vm = buildClusterTree({
      rootId: 'main',
      nodes: [n('main', null), n('A', 'main'), n('A1', 'A'), n('A2', 'A'), n('B', 'main'), n('B1', 'B'), n('B2', 'B1')],
      stateOf: () => 'running'
    })
    expect(vm.order).toEqual(['main', 'A', 'A1', 'A2', 'B', 'B1', 'B2'])
    expect(vm.nodes['A1'].depth).toBe(2)
    expect(vm.nodes['B2'].depth).toBe(3)
    expect(vm.nodes['B2'].rootId).toBe('main')
    expect(vm.nodes['A'].children).toEqual(['A1', 'A2'])
  })

  it('role 查表（subagentSpec）：kind/source 派生；缺省/非法 → unknown（不冒充）', () => {
    const vm = buildClusterTree({
      rootId: 'main',
      nodes: [
        n('main', null, { displayName: '主会话' }),
        n('d1', 'main', { identity: { kind: 'task' } }),
        n('d2', 'main', { identity: { source: 'governance' } }),
        n('d3', 'main', {}),
        n('d4', 'main', { identity: { kind: '不存在的kind' } })
      ],
      stateOf: () => 'succeeded'
    })
    expect(vm.nodes['d1'].role).toBe('worker')
    expect(vm.nodes['d2'].role).toBe('governor')
    expect(vm.nodes['d3'].role).toBe('unknown')
    expect(vm.nodes['d4'].role).toBe('unknown')
  })

  it('displayName 兜底链：displayName → ref → name → identity 派生名 → id', () => {
    const vm = buildClusterTree({
      rootId: 'main',
      nodes: [
        n('main', null, { displayName: '主会话' }),
        n('d1', 'main', { displayName: '显式名', ref: 'R1', name: 'N1' }),
        n('d2', 'main', { ref: 'D2', name: 'N2' }),
        n('d3', 'main', { name: 'N3' }),
        n('d4', 'main', { identity: { kind: 'task' } }), // meta.displayName = 'worker'
        n('d5', 'main', {}) // meta.displayName = '未知子会话'
      ],
      stateOf: () => 'succeeded'
    })
    expect(vm.nodes['main'].displayName).toBe('主会话')
    expect(vm.nodes['d1'].displayName).toBe('显式名')
    expect(vm.nodes['d2'].displayName).toBe('D2')
    expect(vm.nodes['d3'].displayName).toBe('N3')
    expect(vm.nodes['d4'].displayName).toBe('worker')
    expect(vm.nodes['d5'].displayName).toBe('未知子会话')
  })
})

// ============ 边界：孤儿 / 环 / 大 N / 退化输入 ============

describe('边界（孤儿/环/大 N/退化）', () => {
  it('孤儿：不静默挂根、不静默丢弃——以独立碎片根显式出现在 order 尾部', () => {
    const vm = buildClusterTree({
      rootId: 'main',
      nodes: [n('main', null), n('c1', 'main'), n('o1', 'ghost'), n('o2', 'o1')],
      stateOf: () => 'running'
    })
    expect(vm.order).toEqual(['main', 'c1', 'o1', 'o2'])
    expect(vm.nodes['o1'].parentId).toBe('ghost') // 悬挂父保留（显式，不静默改挂）
    expect(vm.nodes['o1'].rootId).toBe('o1') // 碎片根 = 自身（森林 rootOf 语义）
    expect(vm.nodes['o2'].depth).toBe(1)
    expect(vm.nodes['o2'].rootId).toBe('o1')
    expect(vm.nodes['main'].children).toEqual(['c1']) // 绝不静默挂根
    expect(vm.stats.total).toBe(3) // 孤儿仍是子会话（计入集群口径）
  })

  it('环：经森林注册 fail-loud（SubagentTreeError），不产出半成品树', () => {
    expect(() =>
      buildClusterTree({
        rootId: 'main',
        nodes: [n('main', null), n('x', 'y'), n('y', 'x')],
        stateOf: () => 'running'
      })
    ).toThrow(SubagentTreeError)
    expect(() =>
      buildClusterTree({
        rootId: 'main',
        nodes: [n('main', null), n('s', 's')], // 自环
        stateOf: () => 'running'
      })
    ).toThrow(SubagentTreeError)
  })

  it('大 N（1110 子会话 + 根）：构建/复算/布局完整且计数守恒', () => {
    const states9: SubagentState[] = [
      'spawning',
      'running',
      'settling',
      'blocked',
      'requested',
      'succeeded',
      'failed',
      'cancelled',
      'unknown'
    ]
    const nodes: ClusterTreeSourceNode[] = [n('main', null)]
    const st: Record<string, SubagentState> = { main: 'running' }
    let k = 0
    for (let a = 0; a < 10; a++) {
      const id1 = `n1-${a}`
      nodes.push(n(id1, 'main'))
      st[id1] = states9[k++ % 9]
      for (let b = 0; b < 10; b++) {
        const id2 = `n2-${a}-${b}`
        nodes.push(n(id2, id1))
        st[id2] = states9[k++ % 9]
        for (let c = 0; c < 10; c++) {
          const id3 = `n3-${a}-${b}-${c}`
          nodes.push(n(id3, id2))
          st[id3] = states9[k++ % 9]
        }
      }
    }
    expect(k).toBe(1110)
    const vm = buildClusterTree({ rootId: 'main', nodes, stateOf: (id) => st[id] })
    expect(vm.order.length).toBe(1111)
    expect(vm.nodes['n3-0-0-0'].depth).toBe(3)
    // 1110 = 123×9 + 3：前 3 态各 124，其余各 123
    expect(vm.stats).toEqual({
      total: 1110,
      running: 372, // spawning124 + running124 + settling124
      blocked: 123,
      requested: 123,
      completed: 123,
      terminated: 246, // failed123 + cancelled123
      unknown: 123
    })
    expect(vm.stats).toEqual(recomputeStats(vm))
    const layout = layoutClusterTree(vm)
    expect(layout.nodes.length).toBe(1111)
    expect(layout.nodes.findIndex((p, i) => p.id !== vm.order[i])).toBe(-1) // 行 ↔ order 全对齐
    expect(layout.nodes[3]).toEqual({ id: 'n3-0-0-0', depth: 3, row: 3, x: 54, y: 84 })
  })

  it('重复 id 首次登记优先；畸形条目（无 id）跳过（噪声容忍，ID 空间只认合法键）', () => {
    const malformed = [{ id: '', parentId: 'main' }, { id: 123, parentId: 'main' }] as unknown as ClusterTreeSourceNode[]
    const vm = buildClusterTree({
      rootId: 'main',
      nodes: [n('main', null), n('d', 'main', { displayName: '第一' }), n('d', 'main', { displayName: '第二' }), ...malformed],
      stateOf: () => 'unknown'
    })
    expect(vm.nodes['d'].displayName).toBe('第一')
    expect(vm.order.filter((x) => x === 'd').length).toBe(1)
    expect(vm.order).toEqual(['main', 'd'])
  })

  it('退化输入：空节点集 → 仅根（stats 全 0）；空 rootId → 全空', () => {
    const vm = buildClusterTree({ rootId: 'main', nodes: [], stateOf: () => 'running' })
    expect(vm.order).toEqual(['main'])
    expect(vm.stats).toEqual(EMPTY_STATS) // 根 state=running 也不计入（口径证明）
    const layout = layoutClusterTree(vm)
    expect(layout.nodes.length).toBe(1)
    expect(layout.height).toBe(28)
    const vm2 = buildClusterTree({ rootId: '', nodes: [] })
    expect(vm2.order).toEqual([])
    expect(vm2.stats).toEqual(EMPTY_STATS)
    expect(layoutClusterTree(vm2).nodes).toEqual([])
  })
})

// ============ clusterActivity（呼吸态判定唯一源） ============

describe('clusterActivity（over-threshold；F5 判定唯一源）', () => {
  const mk = (running: number): ClusterStats => ({ ...EMPTY_STATS, total: running, running })
  it('默认阈值 1：running ≥ 1 为活跃（over-threshold 暂定口径，[V] 待人类坐签③）', () => {
    expect(clusterActivity(mk(0)).active).toBe(false)
    expect(clusterActivity(mk(1)).active).toBe(true)
    expect(clusterActivity(mk(5)).active).toBe(true)
    expect(clusterActivity(mk(0)).threshold).toBe(CLUSTER_ACTIVITY_DEFAULT_THRESHOLD)
  })
  it('可注入阈值：边界 >= 语义', () => {
    expect(clusterActivity(mk(2), 3).active).toBe(false)
    expect(clusterActivity(mk(3), 3).active).toBe(true)
    expect(clusterActivity(mk(2), 3).running).toBe(2)
  })
})

// ============ layoutClusterTree（纯函数） ============

describe('layoutClusterTree（纯函数：同输入同输出、不改输入、不静默丢）', () => {
  it('坐标口径：row=先序序位 / x=x0+depth·indent / y=y0+row·rowHeight', () => {
    const vm = buildClusterTree({
      rootId: 'main',
      nodes: [n('main', null), n('A', 'main'), n('A1', 'A'), n('A2', 'A'), n('B', 'main'), n('B1', 'B'), n('B2', 'B1')],
      stateOf: () => 'running'
    })
    const l = layoutClusterTree(vm, { rowHeight: 20, indent: 10, x0: 4, y0: 8 })
    expect(l.nodes.map((p) => [p.id, p.depth, p.row, p.x, p.y])).toEqual([
      ['main', 0, 0, 4, 8],
      ['A', 1, 1, 14, 28],
      ['A1', 2, 2, 24, 48],
      ['A2', 2, 3, 24, 68],
      ['B', 1, 4, 14, 88],
      ['B1', 2, 5, 24, 108],
      ['B2', 3, 6, 34, 128]
    ])
    expect(l.width).toBe(4 + 3 * 10)
    expect(l.height).toBe(8 + 7 * 20)
    expect(l.rootId).toBe('main')
  })

  it('同输入重复调用同输出（深等）；不改动输入（VM 快照不变）', () => {
    const vm = buildFixtureA()
    const before = JSON.stringify(vm)
    const l1 = layoutClusterTree(vm)
    const l2 = layoutClusterTree(vm)
    expect(l1).toEqual(l2)
    expect(JSON.stringify(vm)).toBe(before)
    // 参数生效且确定性（选项不同 → 输出不同；同选项 → 同输出）
    const a = layoutClusterTree(vm, { rowHeight: 40 })
    const b = layoutClusterTree(vm, { rowHeight: 40 })
    expect(a).toEqual(b)
    expect(a.nodes[1].y - a.nodes[0].y).toBe(40)
  })

  it('构建确定性：同输入两次构建深等', () => {
    expect(buildFixtureA()).toEqual(buildFixtureA())
  })

  it('输入深度冻结仍可构建（零副作用硬证）', () => {
    const frozenNodes = Object.freeze(
      [n('main', null), n('a', 'main')].map((x) => Object.freeze(x))
    ) as readonly ClusterTreeSourceNode[]
    const input = Object.freeze({ rootId: 'main', nodes: frozenNodes, stateOf: () => 'running' as SubagentState })
    expect(() => buildClusterTree(input)).not.toThrow()
  })

  it('fail-loud：order 引用缺失节点 / 重复节点 / nodes-order 数量不一致 → ClusterTreeError', () => {
    expect(() =>
      layoutClusterTree({ rootId: 'a', nodes: { a: nodeVM('a') }, order: ['missing'], stats: EMPTY_STATS })
    ).toThrow(ClusterTreeError)
    expect(() =>
      layoutClusterTree({ rootId: 'a', nodes: { a: nodeVM('a'), b: nodeVM('b') }, order: ['a', 'a'], stats: EMPTY_STATS })
    ).toThrow(ClusterTreeError)
    expect(() =>
      layoutClusterTree({ rootId: 'a', nodes: { a: nodeVM('a'), b: nodeVM('b') }, order: ['a'], stats: EMPTY_STATS })
    ).toThrow(ClusterTreeError)
  })
})

// ============ 器械自检（观测对象存在性；pure-function 版） ============

describe('器械自检（观测动作发生性断言）', () => {
  it('被测模块必需导出齐备（观测对象存在，import 面完整）', () => {
    for (const fn of [buildClusterTree, clusterActivity, layoutClusterTree, bucketOfState]) {
      expect(typeof fn).toBe('function')
    }
    expect(typeof CLUSTER_ACTIVITY_DEFAULT_THRESHOLD).toBe('number')
    expect(new ClusterTreeError('x') instanceof Error).toBe(true)
  })
})

// ============ 红先证：RED 反事实（期望内层 AssertionError；证明判据非恒真） ============

describe('红先证（RED 反事实两跑 · 非恒真证明）', () => {
  it('RED-stats：running 判据非恒真（反事实期望 2 必抛 AssertionError）', () => {
    const vm = buildFixtureA()
    expect(vm.stats.running).toBe(3) // GREEN 前置（同一观测量）
    expect(() => expect(vm.stats.running).toBe(2)).toThrow()
  })

  it('RED-bucket：failed/cancelled → terminated 判据非恒真（反事实期望 completed 必抛）', () => {
    expect(() => expect(bucketOfState('failed')).toBe('completed')).toThrow()
    expect(() => expect(bucketOfState('cancelled')).toBe('completed')).toThrow()
  })

  it('RED-activity：over-threshold 判据非恒真（反事实期望 active=false 必抛）', () => {
    const stats: ClusterStats = { ...EMPTY_STATS, total: 2, running: 2 }
    expect(() => expect(clusterActivity(stats).active).toBe(false)).toThrow()
  })

  it('RED-layout：行坐标判据非恒真（反事实期望两行 y 相等 必抛）', () => {
    const l = layoutClusterTree(buildFixtureA())
    expect(() => expect(l.nodes[1].y).toBe(l.nodes[0].y)).toThrow()
  })

  it('RED-terminated：terminated 标记判据非恒真（反事实期望 failed 节点未终止 必抛）', () => {
    const vm = buildFixtureA()
    expect(() => expect(vm.nodes['c7'].terminated).toBe(false)).toThrow()
  })

  it('RED-partition：分区守恒判据非恒真（反事实期望 total+1 必抛）', () => {
    const vm = buildFixtureA()
    const sum =
      vm.stats.running + vm.stats.blocked + vm.stats.requested + vm.stats.completed + vm.stats.terminated + vm.stats.unknown
    expect(sum).toBe(vm.stats.total)
    expect(() => expect(sum).toBe(vm.stats.total + 1)).toThrow()
  })
})

// ============ B6：F34 仲裁叠加注记（不改 state / stats） ============

type TestArbitrationOverlay = {
  status: 'suspected' | 'arbitrating' | 'terminated'
  silenceMs?: number
  lastActivityAt?: string
  termination?: unknown
  updatedAtMs: number
}

// ============ R3 lead merge：origin / partition / diagnostics（additive R3-1/R3-2/R3-3） ============

describe('R3 lead merge（H3=D origin / C4 partition / C3 空 parent 孤儿）', () => {
  it('H3=D：rootInputId 注入 → root_input；后代 spawn_inherited；缺失 → null+unassigned；synthetic 仅 root', () => {
    const vm = buildClusterTree({
      rootId: 'main',
      rootInputId: 'msg_root_001',
      nodes: [n('main', null), n('a', 'main'), n('b', 'a')],
      stateOf: () => 'running'
    })
    expect(vm.nodes['main'].originInputId).toBe('msg_root_001')
    expect(vm.nodes['main'].originSource).toBe('root_input')
    expect(vm.nodes['a'].originInputId).toBe('msg_root_001')
    expect(vm.nodes['a'].originSource).toBe('spawn_inherited')
    expect(vm.nodes['b'].originInputId).toBe('msg_root_001')
    expect(vm.nodes['a'].newTurn).toBe(false)
    expect(vm.nodes['a'].syntheticContinuation).toBe(false)

    const missing = buildClusterTree({
      rootId: 'main',
      rootInputId: null,
      nodes: [n('main', null), n('a', 'main')],
      stateOf: () => 'running'
    })
    expect(missing.nodes['main'].originInputId).toBeNull()
    expect(missing.nodes['a'].originInputId).toBeNull()
    expect(missing.nodes['main'].originSource).toBe('unassigned')
    expect(missing.nodes['a'].originSource).toBe('unassigned')

    const synth = buildClusterTree({
      rootId: 'main',
      rootInputId: 'msg_root_001',
      rootSyntheticContinuation: true,
      nodes: [n('main', null), n('a', 'main')],
      stateOf: () => 'running'
    })
    expect(synth.nodes['main'].originSource).toBe('synthetic_inherited')
    expect(synth.nodes['main'].syntheticContinuation).toBe(true)
    expect(synth.nodes['main'].newTurn).toBe(false)
    expect(synth.nodes['a'].syntheticContinuation).toBe(false)

    // originOf：derived 必须带 evidenceId；无证据 fail-closed 为 unassigned；带证据可采用。
    const derivedNoEvidence = buildClusterTree({
      rootId: 'main',
      rootInputId: 'msg_root_001',
      nodes: [n('main', null), n('a', 'main')],
      originOf: (id) => (id === 'a' ? { originInputId: 'msg_other' } : undefined),
      stateOf: () => 'running'
    })
    expect(derivedNoEvidence.nodes['a'].originSource).toBe('unassigned')
    expect(derivedNoEvidence.nodes['a'].originInputId).toBeNull()
    const derivedWithEvidence = buildClusterTree({
      rootId: 'main',
      rootInputId: 'msg_root_001',
      nodes: [n('main', null), n('a', 'main')],
      originOf: (id) => (id === 'a' ? { originInputId: 'msg_other', evidenceId: 'spawn:evidence:01' } : undefined),
      stateOf: () => 'running'
    })
    expect(derivedWithEvidence.nodes['a'].originSource).toBe('derived')
    expect(derivedWithEvidence.nodes['a'].originInputId).toBe('msg_other')
    expect(derivedWithEvidence.nodes['a'].newTurn).toBe(true) // 原点相对父变化 → 新回合（派生视图）

    // originOf 覆盖路径下 synthetic root 仍不得 newTurn=true（T4）。
    const synthOverride = buildClusterTree({
      rootId: 'main',
      rootInputId: 'msg_root_001',
      rootSyntheticContinuation: true,
      nodes: [n('main', null)],
      originOf: (id) =>
        id === 'main' ? { originInputId: 'msg_root_001', originSource: 'synthetic_inherited' } : undefined,
      stateOf: () => 'running'
    })
    expect(synthOverride.nodes['main'].syntheticContinuation).toBe(true)
    expect(synthOverride.nodes['main'].newTurn).toBe(false)

    // 红先证：判据非恒真
    expect(() => expect(vm.nodes['a'].originInputId).toBeNull()).toThrow()
    expect(() => expect(synth.nodes['main'].newTurn).toBe(true)).toThrow()
  })

  it('C3：空串 parent 不静默挂根 → 悬挂父保留 + orphan 诊断可见；root 不收养', () => {
    const vm = buildClusterTree({
      rootId: 'main',
      rootInputId: 'msg_root_001',
      nodes: [n('main', null), n('o1', '')],
      stateOf: () => 'running'
    })
    expect(vm.nodes['o1'].parentId).toBe('') // 悬挂父保留（不改成 null/不挂根）
    expect(vm.nodes['main'].children).toEqual([])
    const diag = clusterTreeDiagnostics(vm)
    expect(diag.orphans).toEqual(['o1'])
    expect(diag.unassigned).toBe(1) // o1 无父证据 → unassigned；root 已分配
    expect(() => expect(diag.orphans).toEqual([])).toThrow()
  })

  it('C4：partitionClusterTree 剔除治理子树并重算 stats；root 保留', () => {
    const vm = buildClusterTree({
      rootId: 'main',
      rootInputId: 'msg_root_001',
      nodes: [
        n('main', null),
        n('c1', 'main'),
        n('g1', 'main', { identity: { source: 'governance' } }),
        n('g2', 'g1', { identity: { governance_type: 'gn004' } })
      ],
      stateOf: (id) => (id === 'g2' ? 'succeeded' : 'running')
    })
    const part = partitionClusterTree(vm, (id) => id === 'g1' || id === 'g2')
    expect(part.governanceIds).toEqual(['g1', 'g2'])
    expect(Object.keys(part.main.nodes).sort()).toEqual(['c1', 'main'])
    expect(part.main.nodes['main'].children).toEqual(['c1'])
    expect(part.main.stats).toEqual({ ...EMPTY_STATS, total: 1, running: 1 })
    expect(part.main.order).toEqual(['main', 'c1'])
    // 红先证：主树不得含治理节点
    expect(() => expect(part.main.nodes['g1']).toBeDefined()).toThrow()
  })
})

describe('B6 仲裁叠加注记（add-only；state / 6 桶不变）', () => {
  const nodes: ClusterTreeSourceNode[] = [
    n('main', null, { displayName: '主会话' }),
    n('c1', 'main'),
    n('c2', 'main'),
    n('c3', 'main')
  ]
  const stateOf = (id: string): SubagentState =>
    ({ main: 'running', c1: 'running', c2: 'blocked', c3: 'failed' })[id] as SubagentState

  const overlays: Record<string, TestArbitrationOverlay | undefined> = {
    main: { status: 'suspected', silenceMs: 15000, updatedAtMs: 1000 },
    c1: { status: 'arbitrating', silenceMs: 16000, updatedAtMs: 2000 },
    c2: { status: 'terminated', termination: { attempted: true, confirmed: true }, updatedAtMs: 3000 }
  }
  const arbitrationOf = (id: string): TestArbitrationOverlay | undefined => overlays[id]

  it('overlay 只附加到对应节点；state / terminated / stats 与无 overlay 构建一致', () => {
    const before = buildClusterTree({ rootId: 'main', nodes, stateOf })
    const vm = buildClusterTree({ rootId: 'main', nodes, stateOf, arbitrationOf })

    expect(vm.nodes['main'].arbitration).toEqual(overlays.main)
    expect(vm.nodes['c1'].arbitration).toEqual(overlays.c1)
    expect(vm.nodes['c2'].arbitration).toEqual(overlays.c2)
    expect(vm.nodes['c3'].arbitration).toBeUndefined()

    expect(vm.stats).toEqual(before.stats)
    for (const id of vm.order) {
      expect(vm.nodes[id].state).toBe(before.nodes[id].state)
      expect(vm.nodes[id].terminated).toBe(before.nodes[id].terminated)
      expect(vm.nodes[id].role).toBe(before.nodes[id].role)
    }
  })

  it('无 overlay：节点不新增 arbitration 键（C1 九字段形状保持）', () => {
    const vm = buildClusterTree({ rootId: 'main', nodes, stateOf })
    expect(Object.keys(vm.nodes['c1'])).not.toContain('arbitration')
  })

  it('红先证：反事实「overlay 改写 state」必抛（状态语义未被叠加态污染）', () => {
    const vm = buildClusterTree({ rootId: 'main', nodes, stateOf, arbitrationOf })
    expect(vm.nodes['c1'].state).toBe('running')
    expect(() => expect(vm.nodes['c1'].state).toBe('arbitrating')).toThrow()
    expect(vm.stats.terminated).toBe(1) // 仅 c3（failed），不因 c2 overlay terminated 增加
    expect(() => expect(vm.stats.terminated).toBe(2)).toThrow()
  })
})
