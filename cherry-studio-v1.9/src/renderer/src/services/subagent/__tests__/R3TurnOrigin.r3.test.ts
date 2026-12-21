/**
 * R3-1（W1-β / G3 回合/治理组）叶测试：H3=D 回合归档 VM（turnArchive）。
 *
 * 契约真相源：
 * - `test_reports/f27/v10_3_contract/m13/contract.md` §2.1（CORE-C1 / H3=D，T1~T7 + 字段表）
 * - `test_reports/f27/red/R0_RED.md` §2.1（R0RED-CORE-C1-01..04）
 * - `test_reports/f27/redesign/v10.3-frozen/NOTES.md` §6（归档只读 / M0/M1/M2）
 * - `.trae/documents/20261024_模块0_R2R3终止与回合治理批.md` §2.1 R3-1
 *
 * 纪律：
 * - 只读消费生产 `buildClusterTree`；本叶写面 = `turnArchive.ts` + 本测试。
 * - RED 先证：本文件先于实现落盘（模块不存在 → 收集期失败），日志 `r3_1/red_*.log`；
 *   实现后 `r3_1/green_*.log`。
 * - 反事实两跑（同 `clusterTree.test.ts` 风格）：核心判据各写 `expect(() => expect(actual).toBe(wrong)).toThrow()`，
 *   证明判据非恒真（不是「怎么写都绿」）。
 * - 禁 `turnKey` / `turn_key` / `round_*` 存储键（对 VM 节点与归档输出做递归键扫描）。
 */
import { renderHook } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

import { useRootInputId } from '@renderer/hooks/agents/useRootInputId'
import { buildClusterTree, type BuildClusterTreeInput, type ClusterTreeVM } from '@renderer/services/subagent/clusterTree'
import { resolveRootInputIdFromMessages, selectRootInputIdFromState } from '@renderer/services/subagent/rootInput'
import {
  buildTurnArchive,
  createTurnSnapshot,
  deepFreezeTree,
  TurnArchiveError,
  type TurnArchiveRecord
} from '@renderer/services/subagent/turnArchive'

// useRootInputId 的最小 store 替身（只覆盖 selector 读取面；不加载真实 store 副作用）。
const storeState = vi.hoisted(() => ({
  current: {
    messages: { messageIdsByTopic: {} as Record<string, string[]>, entities: {} as Record<string, { id?: unknown; role?: unknown }> }
  }
}))

vi.mock('@renderer/store', () => ({
  useAppSelector: (selector: (state: typeof storeState.current) => unknown) => selector(storeState.current)
}))

// ============ 夹具 ============

const SPAWN_NODES: BuildClusterTreeInput['nodes'] = [
  { id: 'ses_root', parentId: null, displayName: '主会话' },
  { id: 'ses_child_a', parentId: 'ses_root', displayName: '子甲' },
  { id: 'ses_child_b', parentId: 'ses_child_a', displayName: '孙乙' }
]

const buildOriginVm = (rootInputId: string | null = 'msg_root_001'): ClusterTreeVM =>
  buildClusterTree({
    rootId: 'ses_root',
    rootInputId,
    nodes: SPAWN_NODES,
    stateOf: () => 'running'
  })

/** 独立历史回合树（id 与 live 树不交，保证跨原点节点交集 0）。 */
const buildTurnVm = (tag: string, origin: string): ClusterTreeVM =>
  buildClusterTree({
    rootId: `ses_${tag}_root`,
    rootInputId: origin,
    nodes: [
      { id: `ses_${tag}_root`, parentId: null, displayName: tag },
      { id: `ses_${tag}_child`, parentId: `ses_${tag}_root`, displayName: `${tag} 子` }
    ],
    stateOf: () => 'succeeded'
  })

const intersection = (a: readonly string[], b: readonly string[]): string[] => {
  const setB = new Set(b)
  return a.filter((id) => setB.has(id))
}

const FORBIDDEN_KEY = /^(turnKey|turn_key|round_)/

const collectKeys = (value: unknown, acc: string[] = [], seen = new Set<unknown>()): string[] => {
  if (value === null || typeof value !== 'object') return acc
  if (seen.has(value)) return acc
  seen.add(value)
  if (Array.isArray(value)) {
    for (const item of value) collectKeys(item, acc, seen)
    return acc
  }
  for (const [key, child] of Object.entries(value as Record<string, unknown>)) {
    acc.push(key)
    collectKeys(child, acc, seen)
  }
  return acc
}

const forbiddenKeysIn = (value: unknown): string[] => collectKeys(value).filter((key) => FORBIDDEN_KEY.test(key))

// ============ 1. 同原点分组 ============

describe('R3-1 同原点分组（H3=D T1）', () => {
  it('R3-1-01 父子孙继承同 originInputId；currentTurn.nodeIds 与原点一致、unassigned 为空', () => {
    const vm = buildOriginVm('msg_root_001')

    // 生产前置（lead 已转绿）：原点继承本身
    expect(vm.nodes.ses_root.originInputId).toBe('msg_root_001')
    expect(vm.nodes.ses_child_a.originInputId).toBe('msg_root_001')
    expect(vm.nodes.ses_child_b.originInputId).toBe('msg_root_001')
    expect(vm.nodes.ses_root.originSource).toBe('root_input')
    expect(vm.nodes.ses_child_a.originSource).toBe('spawn_inherited')
    expect(vm.nodes.ses_child_b.originSource).toBe('spawn_inherited')

    const archive = buildTurnArchive({ vm, rootInputId: 'msg_root_001' })

    expect(archive.currentOrigin).toBe('msg_root_001')
    expect(archive.currentTurn).not.toBeNull()
    expect(archive.currentTurn?.originInputId).toBe('msg_root_001')
    expect(archive.currentTurn?.nodeIds).toEqual(vm.order)
    expect(archive.currentTurn?.nodeIds).toEqual(['ses_root', 'ses_child_a', 'ses_child_b'])
    expect(archive.currentTurn?.rootId).toBe('ses_root')
    expect(archive.unassignedNodeIds).toEqual([])
    // 组根 = root 节点：root_input 派生 newTurn=true（非 synthetic）；synthetic 仅 root 自身可为 true
    expect(archive.currentTurn?.newTurn).toBe(true)
    expect(archive.currentTurn?.syntheticContinuation).toBe(false)
  })

  it('R3-1-02 rootInputId 缺省时取根节点非空 originInputId（不另造原点）', () => {
    const vm = buildOriginVm('msg_root_001')
    const archive = buildTurnArchive({ vm })
    expect(archive.currentOrigin).toBe('msg_root_001')
    expect(archive.currentTurn?.nodeIds).toEqual(vm.order)
  })
})

// ============ 2. 缺失原点（显式 unassigned，不伪造） ============

describe('R3-1 缺失原点（H3=D T2：null + unassigned，禁止伪造）', () => {
  it('R3-1-03 无根输入证据：currentTurn=null、全量 unassigned、无伪造 id', () => {
    const vm = buildOriginVm(null)
    const archive = buildTurnArchive({ vm })

    expect(archive.currentOrigin).toBeNull()
    expect(archive.currentTurn).toBeNull()
    expect(archive.unassignedNodeIds).toEqual(vm.order)
    expect(archive.unassignedNodeIds).toEqual(['ses_root', 'ses_child_a', 'ses_child_b'])
    for (const id of vm.order) {
      expect(vm.nodes[id].originInputId).toBeNull()
      expect(vm.nodes[id].originSource).toBe('unassigned')
    }
    // 不伪造：任何节点都没有非空原点
    expect(vm.order.some((id) => vm.nodes[id].originInputId !== null)).toBe(false)
  })

  it('R3-1-04 rootInputId 完全缺省（undefined）同样显式 unassigned', () => {
    const vm = buildClusterTree({ rootId: 'ses_root', nodes: SPAWN_NODES, stateOf: () => 'running' })
    const archive = buildTurnArchive({ vm })
    expect(archive.currentOrigin).toBeNull()
    expect(archive.currentTurn).toBeNull()
    expect(archive.unassignedNodeIds).toHaveLength(3)
  })
})

// ============ 3. 历史分组 + 排序 + 跨原点隔离 ============

describe('R3-1 历史归档（排序 / 只读 / 跨原点隔离）', () => {
  const liveVm = buildOriginVm('msg_root_001')

  const record = (tag: string, origin: string, createdAt: string | null): TurnArchiveRecord =>
    createTurnSnapshot({
      vm: buildTurnVm(tag, origin),
      originInputId: origin,
      rootInputSummary: `${tag} 原始任务`,
      createdAt
    })

  const h3 = record('h3', 'msg_h3', '2026-10-21T08:00:00.000Z')
  const h0 = record('h0', 'msg_h0', null)
  const h2 = record('h2', 'msg_h2', '2026-10-22T08:00:00.000Z')
  const h1 = record('h1', 'msg_h1', '2026-10-20T08:00:00.000Z')
  const h2b = record('h2b', 'msg_h2b', '2026-10-22T08:00:00.000Z')

  it('R3-1-05 按 createdAt 降序（null 最后；同值保持输入稳定序）', () => {
    const archive = buildTurnArchive({
      vm: liveVm,
      rootInputId: 'msg_root_001',
      history: [h3, h0, h2, h1, h2b]
    })

    expect(archive.history.map((r) => r.originInputId)).toEqual([
      'msg_h2',
      'msg_h2b',
      'msg_h3',
      'msg_h1',
      'msg_h0'
    ])
    // null 最后，且同值（h2/h2b）保持输入序
    expect(archive.history[archive.history.length - 1].createdAt).toBeNull()
  })

  it('R3-1-06 跨原点 id 交集必须为 0（history vs currentTurn，及 history 之间）', () => {
    const archive = buildTurnArchive({
      vm: liveVm,
      rootInputId: 'msg_root_001',
      history: [h3, h0, h2, h1, h2b]
    })

    expect(archive.currentTurn?.nodeIds).toEqual(['ses_root', 'ses_child_a', 'ses_child_b'])
    for (const rec of archive.history) {
      expect(intersection(rec.nodeIds, archive.currentTurn?.nodeIds ?? [])).toEqual([])
      expect(rec.originInputId).not.toBe(archive.currentOrigin)
    }
    const records = archive.history
    for (let i = 0; i < records.length; i += 1) {
      for (let j = i + 1; j < records.length; j += 1) {
        expect(intersection(records[i].nodeIds, records[j].nodeIds)).toEqual([])
      }
    }
  })

  it('R3-1-06b 同会话真实连续回合：共享会话根 id 不算交集（业务子节点仍 fail-loud）', () => {
    // 真实形态：同一会话两回合，rootId 恒定；根 origin 随回合变（buildClusterTree 口径）。
    const turnVm = (origin: string, childId: string): ClusterTreeVM =>
      buildClusterTree({
        rootId: 'ses_live',
        rootInputId: origin,
        nodes: [
          { id: 'ses_live', parentId: null, displayName: '主会话' },
          { id: childId, parentId: 'ses_live', displayName: childId }
        ],
        stateOf: () => 'succeeded'
      })
    const prevVm = turnVm('msg_prev', 'child_prev')
    const record = createTurnSnapshot({ vm: prevVm, originInputId: 'msg_prev', createdAt: '2026-10-24T10:00:00.000Z' })
    const liveSameSession = turnVm('msg_now', 'child_now')

    const archive = buildTurnArchive({ vm: liveSameSession, rootInputId: 'msg_now', history: [record] })
    expect(archive.currentTurn?.nodeIds).toEqual(['ses_live', 'child_now'])
    // 根 id 两侧都有（真实），但**业务节点**交集为 0 —— 不得因根 id 误抛
    expect(intersection(record.nodeIds, archive.currentTurn?.nodeIds ?? [])).toEqual(['ses_live'])
    expect(
      intersection(record.nodeIds, archive.currentTurn?.nodeIds ?? []).filter((id) => id !== 'ses_live')
    ).toEqual([])

    // 红先证（反事实）：若业务子节点也重叠，仍必须 fail-loud
    const badLive = turnVm('msg_now', 'child_prev')
    expect(() =>
      buildTurnArchive({ vm: badLive, rootInputId: 'msg_now', history: [record] })
    ).toThrow(TurnArchiveError)
  })

  it('R3-1-07 负例：history 记录 originInputId === currentOrigin 抛 TurnArchiveError', () => {
    const sameOrigin = createTurnSnapshot({
      vm: liveVm,
      originInputId: 'msg_root_001',
      createdAt: '2026-10-24T00:00:00.000Z'
    })
    expect(() =>
      buildTurnArchive({ vm: liveVm, rootInputId: 'msg_root_001', history: [sameOrigin] })
    ).toThrow(TurnArchiveError)
  })

  it('R3-1-08 负例：不同 origin 但节点 id 与 live 重叠也抛 TurnArchiveError（fail-loud）', () => {
    const overlap = Object.freeze({
      originInputId: 'msg_other',
      rootInputSummary: '重叠历史',
      createdAt: null,
      nodeIds: Object.freeze(['ses_child_b']) as unknown as readonly string[],
      snapshot: deepFreezeTree(liveVm)
    }) as TurnArchiveRecord
    expect(() =>
      buildTurnArchive({ vm: liveVm, rootInputId: 'msg_root_001', history: [overlap] })
    ).toThrow(TurnArchiveError)
  })
})

// ============ 4. 只读快照（深拷贝 + 递归冻结） ============

describe('R3-1 只读快照（NOTES §6：历史只读，不共享 live 引用）', () => {
  it('R3-1-09 createTurnSnapshot / buildTurnArchive 后改 live VM 不影响 snapshot/replay', () => {
    const vm = buildOriginVm('msg_root_001')
    const created = createTurnSnapshot({ vm, originInputId: 'msg_root_001', createdAt: null })
    const archive = buildTurnArchive({ vm, rootInputId: 'msg_root_001', replayOf: vm })

    expect(created.snapshot.nodes.ses_child_a.state).toBe('running')
    expect(created.snapshot.nodes.ses_child_a.displayName).toBe('子甲')

    // 改 live（不是改快照）
    vm.nodes.ses_child_a.state = 'failed'
    vm.nodes.ses_child_a.displayName = '被改写的名字'
    vm.nodes.ses_child_a.originInputId = 'msg_forged'

    expect(created.snapshot.nodes.ses_child_a.state).toBe('running')
    expect(created.snapshot.nodes.ses_child_a.displayName).toBe('子甲')
    expect(created.snapshot.nodes.ses_child_a.originInputId).toBe('msg_root_001')
    expect(archive.replay?.nodes.ses_child_a.state).toBe('running')
    expect(archive.replay?.nodes.ses_child_a.displayName).toBe('子甲')

    // 不共享引用
    expect(created.snapshot).not.toBe(vm)
    expect(created.snapshot.nodes).not.toBe(vm.nodes)
    expect(created.snapshot.nodes.ses_child_a).not.toBe(vm.nodes.ses_child_a)
    expect(archive.replay).not.toBe(vm)
  })

  it('R3-1-10 snapshot / replay 递归冻结（至少到 nodes 与节点）', () => {
    const vm = buildOriginVm('msg_root_001')
    const created = createTurnSnapshot({ vm, originInputId: 'msg_root_001' })
    const archive = buildTurnArchive({ vm, rootInputId: 'msg_root_001' })

    expect(Object.isFrozen(created.snapshot)).toBe(true)
    expect(Object.isFrozen(created.snapshot.nodes)).toBe(true)
    expect(Object.isFrozen(created.snapshot.nodes.ses_root)).toBe(true)
    expect(Object.isFrozen(created.snapshot.order)).toBe(true)
    expect(Object.isFrozen(created.snapshot.stats)).toBe(true)
    expect(Object.isFrozen(archive)).toBe(true)
    expect(Object.isFrozen(archive.replay)).toBe(true)
    expect(Object.isFrozen(archive.replay?.nodes)).toBe(true)
    expect(Object.isFrozen(archive.replay?.nodes.ses_child_b)).toBe(true)

    const deep = deepFreezeTree(vm)
    expect(Object.isFrozen(deep.nodes.ses_root.children)).toBe(true)
    expect(deep).not.toBe(vm)
  })
})

// ============ 5. createdAt 仅排序辅助 ============

describe('R3-1 createdAt 只作排序辅助（不参与 origin 分组）', () => {
  it('R3-1-11 改 createdAt 不改变 currentTurn.nodeIds / 原点分组', () => {
    const vm = buildOriginVm('msg_root_001')
    const early = buildTurnArchive({
      vm,
      rootInputId: 'msg_root_001',
      createdAtOf: (id) => (id === 'ses_root' ? '2025-01-01T00:00:00.000Z' : null)
    })
    const late = buildTurnArchive({
      vm,
      rootInputId: 'msg_root_001',
      createdAtOf: (id) => (id === 'ses_root' ? '2026-10-24T00:00:00.000Z' : null)
    })

    expect(early.currentOrigin).toBe(late.currentOrigin)
    expect(early.currentTurn?.nodeIds).toEqual(late.currentTurn?.nodeIds)
    expect(early.currentTurn?.rootId).toBe(late.currentTurn?.rootId)
    expect(early.currentTurn?.createdAt).toBe('2025-01-01T00:00:00.000Z')
    expect(late.currentTurn?.createdAt).toBe('2026-10-24T00:00:00.000Z')
  })

  it('R3-1-12 createdAt 缺省时显式 null（不以当前时间伪造）', () => {
    const vm = buildOriginVm('msg_root_001')
    const archive = buildTurnArchive({ vm, rootInputId: 'msg_root_001' })
    expect(archive.currentTurn?.createdAt).toBeNull()
  })
})

// ============ 6. 禁止 turnKey / turn_key / round_* ============

describe('R3-1 禁止 turnKey / turn_key / round_* 存储键（T6 / R-M13-12）', () => {
  it('R3-1-13 VM 节点与 archive 输出递归键扫描均无禁止键', () => {
    const vm = buildOriginVm('msg_root_001')
    const archived = createTurnSnapshot({
      vm: buildTurnVm('hist', 'msg_hist'),
      originInputId: 'msg_hist',
      createdAt: '2026-10-24T00:00:00.000Z'
    })
    const archive = buildTurnArchive({
      vm,
      rootInputId: 'msg_root_001',
      history: [archived],
      replayOf: vm
    })

    expect(forbiddenKeysIn(vm)).toEqual([])
    expect(forbiddenKeysIn(archive.currentTurn)).toEqual([])
    expect(forbiddenKeysIn(archive.replay)).toEqual([])
    expect(forbiddenKeysIn(archive.history)).toEqual([])
    // 键扫描器自检：命中判定确有区分力（不被空集合蒙混）
    expect(forbiddenKeysIn({ turnKey: 'x', round_index: 1, turn_key: 'y' }).sort()).toEqual([
      'round_index',
      'turnKey',
      'turn_key'
    ])
  })
})

// ============ 7. 反事实两跑（判据非恒真） ============

describe('R3-1 反事实 RED：核心判据均能红（非恒真验证）', () => {
  it('RED-grouping：同原点分组判据能红', () => {
    const vm = buildOriginVm('msg_root_001')
    const archive = buildTurnArchive({ vm, rootInputId: 'msg_root_001' })
    expect(archive.currentTurn?.nodeIds).toEqual(['ses_root', 'ses_child_a', 'ses_child_b'])
    expect(() => expect(archive.currentTurn?.nodeIds).toEqual(['ses_root'])).toThrow()
  })

  it('RED-missing：缺失原点判据能红', () => {
    const vm = buildOriginVm(null)
    const archive = buildTurnArchive({ vm })
    expect(archive.currentTurn).toBeNull()
    expect(archive.unassignedNodeIds).toHaveLength(3)
    expect(() => expect(archive.currentTurn).not.toBeNull()).toThrow()
    expect(() => expect(archive.unassignedNodeIds).toEqual([])).toThrow()
  })

  it('RED-sorting：降序排序判据能红', () => {
    const liveVm = buildOriginVm('msg_root_001')
    const archive = buildTurnArchive({
      vm: liveVm,
      rootInputId: 'msg_root_001',
      history: [
        createTurnSnapshot({ vm: buildTurnVm('a', 'msg_a'), originInputId: 'msg_a', createdAt: '2026-10-20T00:00:00.000Z' }),
        createTurnSnapshot({ vm: buildTurnVm('b', 'msg_b'), originInputId: 'msg_b', createdAt: '2026-10-22T00:00:00.000Z' })
      ]
    })
    expect(archive.history.map((r) => r.originInputId)).toEqual(['msg_b', 'msg_a'])
    expect(() => expect(archive.history.map((r) => r.originInputId)).toEqual(['msg_a', 'msg_b'])).toThrow()
  })

  it('RED-readonly：冻结判据能红', () => {
    const vm = buildOriginVm('msg_root_001')
    const archive = buildTurnArchive({ vm, rootInputId: 'msg_root_001' })
    expect(Object.isFrozen(archive.replay)).toBe(true)
    expect(() => expect(Object.isFrozen(archive.replay)).toBe(false)).toThrow()
  })

  it('RED-failloud：同原点 history 抛错判据能红', () => {
    const vm = buildOriginVm('msg_root_001')
    const sameOrigin = createTurnSnapshot({ vm, originInputId: 'msg_root_001' })
    expect(() => buildTurnArchive({ vm, rootInputId: 'msg_root_001', history: [sameOrigin] })).toThrow(TurnArchiveError)
    expect(() =>
      expect(() => buildTurnArchive({ vm, rootInputId: 'msg_root_001', history: [sameOrigin] })).not.toThrow()
    ).toThrow()
  })

  it('RED-forbidden-key：禁止键扫描判据能红', () => {
    expect(forbiddenKeysIn({ turnKey: 'x' })).toEqual(['turnKey'])
    expect(() => expect(forbiddenKeysIn({ turnKey: 'x' })).toEqual([])).toThrow()
  })
})

// ============ R3-1 接线：根输入 id 真实来源（Trigger 注入面） ============

describe('R3-1 接线：根用户输入 id 真实来源（H3=D，禁止伪造）', () => {
  it('取最后一条 user 消息 id（assistant/system 忽略）', () => {
    const messages = [
      { id: 'msg_u1', role: 'user' },
      { id: 'msg_a1', role: 'assistant' },
      { id: 'msg_u2', role: 'user' },
      { id: 'msg_a2', role: 'assistant' }
    ]
    expect(resolveRootInputIdFromMessages(messages)).toBe('msg_u2')
  })

  it('缺失/畸形 user id → null（不伪造、不回溯旧回合）', () => {
    expect(resolveRootInputIdFromMessages([])).toBeNull()
    expect(resolveRootInputIdFromMessages(null)).toBeNull()
    expect(resolveRootInputIdFromMessages([{ id: 'msg_a', role: 'assistant' }])).toBeNull()
    // 最后一条 user 的 id 为空：显式 null，不退回更早的 user（避免上一回合原点错挂当前回合）
    expect(
      resolveRootInputIdFromMessages([
        { id: 'msg_u1', role: 'user' },
        { id: '   ', role: 'user' }
      ])
    ).toBeNull()
    expect(resolveRootInputIdFromMessages([{ id: 'msg_u1', role: 'user' }, { role: 'user' }])).toBeNull()
  })

  it('selectRootInputIdFromState：按 topic 有序 id 读最后 user；无 topic/无 state → null', () => {
    const state = {
      messageIdsByTopic: { 'agent-session:t1': ['m1', 'm2', 'm3'] },
      entities: {
        m1: { id: 'm1', role: 'user' },
        m2: { id: 'm2', role: 'assistant' },
        m3: { id: 'm3', role: 'user' }
      }
    }
    expect(selectRootInputIdFromState(state, 'agent-session:t1')).toBe('m3')
    expect(selectRootInputIdFromState(state, 'agent-session:t2')).toBeNull()
    expect(selectRootInputIdFromState(null, 'agent-session:t1')).toBeNull()
  })

  it('注入 → root_input / spawn_inherited；未注入 → unassigned（同一构建面可判别）', () => {
    const injected = resolveRootInputIdFromMessages([{ id: 'msg_root_9', role: 'user' }])
    const vmInjected = buildClusterTree({
      rootId: 'ses_root',
      rootInputId: injected,
      nodes: SPAWN_NODES,
      stateOf: () => 'running'
    })
    expect(vmInjected.nodes['ses_root'].originSource).toBe('root_input')
    expect(vmInjected.nodes['ses_root'].originInputId).toBe('msg_root_9')
    expect(vmInjected.nodes['ses_child_a'].originSource).toBe('spawn_inherited')
    expect(vmInjected.nodes['ses_child_b'].originInputId).toBe('msg_root_9')

    const notInjected = resolveRootInputIdFromMessages([{ id: 'msg_root_9', role: 'assistant' }])
    const vmUnassigned = buildClusterTree({
      rootId: 'ses_root',
      rootInputId: notInjected,
      nodes: SPAWN_NODES,
      stateOf: () => 'running'
    })
    expect(vmUnassigned.nodes['ses_root'].originSource).toBe('unassigned')
    expect(vmUnassigned.nodes['ses_child_a'].originSource).toBe('unassigned')
    expect(vmUnassigned.nodes['ses_child_b'].originInputId).toBeNull()

    // 反事实（判据非恒真）
    expect(() => expect(vmInjected.nodes['ses_root'].originSource).toBe('unassigned')).toThrow()
    expect(() => expect(vmUnassigned.nodes['ses_root'].originSource).toBe('root_input')).toThrow()
  })

  it('useRootInputId：按 buildAgentSessionTopicId 从消息 store 取最后 user；空 store → null', () => {
    storeState.current = {
      messages: {
        messageIdsByTopic: { 'agent-session:s1': ['u1', 'a1', 'u2'] },
        entities: {
          u1: { id: 'u1', role: 'user' },
          a1: { id: 'a1', role: 'assistant' },
          u2: { id: 'u2', role: 'user' }
        }
      }
    }
    const hit = renderHook(() => useRootInputId('s1'))
    expect(hit.result.current).toBe('u2')

    storeState.current = { messages: { messageIdsByTopic: {}, entities: {} } }
    const empty = renderHook(() => useRootInputId('s1'))
    expect(empty.result.current).toBeNull()
    const noSession = renderHook(() => useRootInputId(null))
    expect(noSession.result.current).toBeNull()
  })
})
