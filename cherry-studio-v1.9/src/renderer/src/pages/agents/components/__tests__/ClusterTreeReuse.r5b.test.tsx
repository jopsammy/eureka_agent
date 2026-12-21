/**
 * f27 R5 第二批 / #15：子会话复用语义单测（FIX_SPEC2 §C.7）。
 *
 * 真实调度语义（不可用 ref / displayName 合并不同 id）：
 * - `childSessionId` 是立方体的身份键。同一 `childSessionId` 的多次委派/状态事件落到
 *   **同一个立方体**——`buildHostClusterTree` 首次登记为准、按 id 去重，后续状态变化只改
 *   该节点 `state`（running → succeeded），节点数不变；
 * - 不同 `childSessionId` 才是**新立方体**（节点数 +1）。
 * 因此本测试构造「两条 delegated 条目共享同一 childSessionId」的情形，验证：
 *   ① 节点数稳定为 root+1；② 同一 node id 的状态随 `stateOfChild` 变化；③ 换 id 才新增节点。
 */
import { describe, expect, it } from 'vitest'

import type { DelegatedSessionItem } from '@renderer/hooks/agents/useDelegatedSessions'
import type { SubagentMessageBlock } from '@renderer/types/newMessage'
import { MessageBlockStatus, MessageBlockType } from '@renderer/types/newMessage'

import { buildHostClusterTree } from '../ClusterTreeTrigger'

const entry = (childSessionId: string, displayName: string, ref = 'S5:步1'): DelegatedSessionItem => ({
  key: childSessionId,
  childSessionId,
  origin: 'block',
  displayName,
  child: null,
  block: {
    id: `blk-${childSessionId}-${ref}`,
    messageId: 'msg-1',
    type: MessageBlockType.SUBAGENT,
    createdAt: '2026-10-24T10:00:00.000',
    status: MessageBlockStatus.DONE,
    subagent: { name: displayName, kind: 'task' },
    ref,
    task: '执行子任务',
    childSessionId,
    parentSessionId: 'root'
  } as SubagentMessageBlock,
  unattributed: false
})

const build = (delegatedSessions: DelegatedSessionItem[], state: 'running' | 'succeeded') =>
  buildHostClusterTree({
    rootSessionId: 'root',
    rootInputId: 'u1',
    delegatedSessions,
    generating: false,
    childActive: false,
    stateOfChild: () => state
  })

describe('R5b #15 子会话复用 = 同 childSessionId 同一立方体状态变化', () => {
  it('同 childSessionId 两条委派 ⇒ 节点数 root+1；状态 running → succeeded 只改该节点', () => {
    const duplicated = [entry('child-1', '工作包甲'), entry('child-1', '工作包甲（重放）', 'S5:步2')]

    const running = build(duplicated, 'running')
    expect(running.order.length, '同 childSessionId 去重 ⇒ root+1').toBe(2)
    expect(running.order, '节点 id 只有根与 child-1').toEqual(['root', 'child-1'])
    expect(running.nodes['child-1']?.state, '首建状态 = running').toBe('running')

    const succeeded = build(duplicated, 'succeeded')
    expect(succeeded.order.length, '状态变化不新增节点').toBe(2)
    expect(succeeded.order, '同一节点 id 保持稳定').toEqual(['root', 'child-1'])
    expect(succeeded.nodes['child-1']?.state, '同一立方体状态被改写 = succeeded').toBe('succeeded')

    // 红先证（反事实）：若同 id 被当成新立方体（节点数 +1），本断言必抛
    expect(() => expect(succeeded.order.length).toBe(3)).toThrow()
    // 红先证（反事实）：若状态变化被丢弃（仍 running），本断言必抛
    expect(() => expect(succeeded.nodes['child-1']?.state).toBe('running')).toThrow()
  })

  it('不同 childSessionId ⇒ 新立方体（root+2）', () => {
    const twoChildren = [entry('child-1', '工作包甲'), entry('child-2', '工作包乙')]
    const vm = build(twoChildren, 'running')
    expect(vm.order.length, '不同 child id ⇒ root+2').toBe(3)
    expect(vm.order).toEqual(['root', 'child-1', 'child-2'])
    expect(vm.nodes['child-1']?.state).toBe('running')
    expect(vm.nodes['child-2']?.state).toBe('running')
  })

  it('不得按 displayName / ref 合并：同名不同 id 仍是两个节点', () => {
    const sameName = [entry('child-1', '同名工作包', 'S5:步1'), entry('child-2', '同名工作包', 'S5:步2')]
    const vm = build(sameName, 'running')
    expect(vm.order.length, 'displayName/ref 不是身份键 ⇒ 两个立方体').toBe(3)
    expect(vm.order, '两个不同 child id 都在').toEqual(['root', 'child-1', 'child-2'])

    // 红先证（反事实）：若按 displayName 合并（只剩一个子节点），本断言必抛
    expect(() => expect(vm.order.length).toBe(2)).toThrow()
  })
})
