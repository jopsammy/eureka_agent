/**
 * R9 T3（V 叶）/ G2-T：归档按 usage 实例 id 分组（archiveGrouping）单元测试。
 *
 * 契约（CP-V S6 权威）：
 * - 当前回合组键 = 复用实例 `instanceId`（`reuse:<本次使用回合 origin>:<childSessionId>`）；
 *   **nodeId 恒 = childSessionId**，instanceId 绝不作 nodeId 写回真实树。
 * - `history` 记录保持真实 `childSessionId`（创建 origin 实例）。
 * - 组键交集（current vs history）= 0；nodeId ∩ instanceId = 0（同一 child 的旧节点 vs 复用实例
 *   属两个 id 空间，真实 nodeIdSet 交集 = 1 是**合法复用**，不得当冲突）。
 * - **反例（RED 先证）**：不投影直接 `buildTurnArchive` ⇒ 必须抛 `TurnArchiveError`
 *   （证明「投影」这一判据非恒真，不是空跑）。
 * - `projectUsageInstanceIds` 不改输入 vm；无注记时映射为空、VM 等价。
 */
import { describe, expect, it } from 'vitest'

import { buildClusterTree, type ClusterTreeVM } from '../domain/clusterTree'
import { buildTurnArchive, TurnArchiveError, type TurnArchiveRecord } from '../domain/turnArchive'
import { projectUsageInstanceIds } from '../view/archiveGrouping'

const SOURCE = [
  { id: 'root', parentId: null, displayName: '主会话' },
  { id: 'session_child_1', parentId: 'root', displayName: '子会话一' }
]

/** 当前回合（origin = msg_root_t2）；child 继承父原点。 */
const currentVm = buildClusterTree({
  rootId: 'root',
  nodes: SOURCE,
  stateOf: () => 'completed',
  rootInputId: 'msg_root_t2'
})

/** 历史回合（origin = msg_root_t1）：真实 childSessionId 记录（创建 origin 实例）。 */
const historyRecord: TurnArchiveRecord = {
  originInputId: 'msg_root_t1',
  rootInputSummary: '上一回合',
  createdAt: '2026-10-27T00:00:00.000Z',
  nodeIds: ['session_child_1'],
  snapshot: buildClusterTree({
    rootId: 'root',
    nodes: SOURCE,
    stateOf: () => 'completed',
    rootInputId: 'msg_root_t1'
  })
}

const USAGE = {
  session_child_1: {
    instanceId: 'reuse:msg_root_t2:session_child_1',
    sessionId: 'session_child_1'
  }
} as const

const intersect = (a: readonly string[], b: readonly string[]): string[] => {
  const setB = new Set(b)
  return a.filter((id) => setB.has(id))
}

/** 断言异常类型精确（非泛 Error）。 */
const expectTurnArchiveError = (fn: () => void): unknown => {
  let thrown: unknown = null
  try {
    fn()
  } catch (error) {
    thrown = error
  }
  expect(thrown).not.toBeNull()
  expect(thrown).toBeInstanceOf(TurnArchiveError)
  return thrown
}

describe('R9 archiveGrouping：反例（不投影 ⇒ fail-loud）', () => {
  it('不投影直接 buildTurnArchive ⇒ 抛 TurnArchiveError（跨回合 nodeId 交集非 0）', () => {
    const thrown = expectTurnArchiveError(() =>
      buildTurnArchive({
        vm: currentVm,
        rootInputId: 'msg_root_t2',
        history: [historyRecord]
      })
    )
    expect(String((thrown as Error).message)).toContain('session_child_1')
  })
})

describe('R9 archiveGrouping：正例（投影后当前回合按 instanceId 分组）', () => {
  const projection = projectUsageInstanceIds(currentVm, USAGE)
  const archive = buildTurnArchive({
    vm: projection.vm,
    rootInputId: 'msg_root_t2',
    history: [historyRecord]
  })

  it('buildTurnArchive 不抛；currentTurn.nodeIds 含 instanceId、不含真实 child id', () => {
    expect(archive.currentTurn).not.toBeNull()
    const nodeIds = archive.currentTurn?.nodeIds ?? []
    expect(nodeIds).toContain('reuse:msg_root_t2:session_child_1')
    expect(nodeIds).not.toContain('session_child_1')
    // 根 = 会话身份，投影不触碰（正常 root 无注记）。
    expect(nodeIds).toContain('root')
    expect(archive.currentOrigin).toBe('msg_root_t2')
  })

  it('组键交集（current vs history）= 0；history.nodeIds 仍 = [child]；nodeId ∩ instanceId = 0', () => {
    const historyIds = archive.history.flatMap((record) => [...record.nodeIds])
    const currentNodeIds = archive.currentTurn?.nodeIds ?? []
    expect(intersect(currentNodeIds, historyIds)).toEqual([])
    expect(historyIds).toEqual(['session_child_1'])

    const instanceIds = Object.keys(projection.instanceToNodeId)
    expect(instanceIds).toEqual(['reuse:msg_root_t2:session_child_1'])
    expect(intersect(historyIds, instanceIds)).toEqual([])
    // 真实 nodeIdSet 交集 = 1（同一 child 的旧节点）——是合法复用，不是冲突。
    expect(projection.instanceToNodeId['reuse:msg_root_t2:session_child_1']).toBe('session_child_1')
  })
})

describe('R9 archiveGrouping：projectUsageInstanceIds 纯函数性', () => {
  it('不改原 vm（引用/内容对照）；投影 VM 使用 instanceId 作键', () => {
    const before = structuredClone(currentVm) as ClusterTreeVM
    const projection = projectUsageInstanceIds(currentVm, USAGE)

    // 原 vm 内容不变、引用不变。
    expect(currentVm).toEqual(before)
    expect(currentVm.nodes.session_child_1?.id).toBe('session_child_1')
    expect(currentVm.order).toEqual(['root', 'session_child_1'])
    expect(projection.vm).not.toBe(currentVm)
    expect(projection.vm.nodes).not.toBe(currentVm.nodes)

    // 投影副本：键/节点 id/order 全部替换；parentId/children 同步。
    expect(projection.vm.nodes.session_child_1).toBeUndefined()
    const projected = projection.vm.nodes['reuse:msg_root_t2:session_child_1']
    expect(projected?.id).toBe('reuse:msg_root_t2:session_child_1')
    expect(projected?.parentId).toBe('root')
    expect(projected?.children).toEqual([])
    expect(projection.vm.order).toEqual(['root', 'reuse:msg_root_t2:session_child_1'])
    expect(projection.vm.nodes.root?.children).toEqual(['reuse:msg_root_t2:session_child_1'])
    expect(projection.vm.rootId).toBe('root')
  })

  it('无注记 ⇒ 等价投影（VM 同形、映射空）；instanceId === id 不替换', () => {
    const noUsage = projectUsageInstanceIds(currentVm)
    expect(noUsage.instanceToNodeId).toEqual({})
    expect(noUsage.vm).toEqual(currentVm)
    expect(noUsage.vm).not.toBe(currentVm)

    const sameId = projectUsageInstanceIds(currentVm, {
      session_child_1: { instanceId: 'session_child_1', sessionId: 'session_child_1' }
    })
    expect(sameId.instanceToNodeId).toEqual({})
    expect(sameId.vm.order).toEqual(['root', 'session_child_1'])

    const empty = projectUsageInstanceIds(currentVm, null)
    expect(empty.instanceToNodeId).toEqual({})
    expect(empty.vm).toEqual(currentVm)
  })
})
