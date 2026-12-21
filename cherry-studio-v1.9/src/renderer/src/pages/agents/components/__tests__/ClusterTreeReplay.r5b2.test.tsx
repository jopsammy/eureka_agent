/**
 * f27 R5 重开（2026-10-25，功能组 A）：回合历史重算 + 同面板只读回放。
 *
 * 判据（FIX_SPEC3 R5-01 / R5-02 / R5-22）：
 * - 历史生产者 = **纯派生**：`selectRootTurnBoundaries`（消息边界）+ `planTurnTimeline`
 *   （按 `sessions.created_at` 落回合）→ `useClusterTurnHistory`（只读快照记录）。
 *   无进程内 Map、无累积状态 ⇒ 启动/重载幂等。
 * - `[治理回传]` user 消息 = 同回合续接，**不产生新回合**。
 * - 历史记录：originInputId = 该回合非续接 user 消息 id；createdAt = 该回合 startedAt
 *   （绝不 Date.now）；rootInputSummary = 该回合 user 文本；快照只含该回合子节点。
 * - 回放 UI：归档行 → 同面板 stage 只读回放（无卡片 / 无终止 / 无跳转 / 无实时底栏）。
 *
 * 机测纪律（AGENTS.md §4.13）：每个 UI 用例先断言目标锚点命中 > 0（器械自检）；
 * 每个核心判据带一条反事实断言（期望抛 AssertionError），证明判据非恒真。
 */
import { cleanup, fireEvent, render, renderHook } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import {
  buildClusterTree,
  layoutClusterTree,
  type ClusterTreeVM
} from '@renderer/services/subagent/clusterTree'
import type { SubagentState } from '@renderer/services/subagent/subagentState'
import { createTurnSnapshot, type TurnArchiveRecord } from '@renderer/services/subagent/turnArchive'
import {
  planTurnTimeline,
  selectRootTurnBoundaries,
  type RootTurnBoundary,
  type TurnHistoryPlan
} from '@renderer/services/subagent/turnTimeline'

import {
  MAX_CLUSTER_TURN_HISTORY,
  useClusterTurnHistory,
  type ClusterTurnHistoryInput
} from '../../hooks/useClusterTurnHistory'
import ClusterTreePanel from '../ClusterTreePanel'

const mocks = vi.hoisted(() => ({ emit: vi.fn(), on: vi.fn(() => vi.fn()) }))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT' },
  EventEmitter: { emit: mocks.emit, on: mocks.on }
}))

const q = <T extends Element = HTMLElement>(selector: string): T | null =>
  document.querySelector(selector) as T | null

/**
 * 回合 vm：同会话内 rootId 稳定；每个 tag 有唯一子节点 id（用于证明快照取的是该回合子集）。
 */
const makeVm = (
  rootId: string,
  tag: string,
  origin: string,
  state: SubagentState = 'succeeded'
): ClusterTreeVM =>
  buildClusterTree({
    rootId,
    rootInputId: origin,
    nodes: [
      { id: rootId, parentId: null, displayName: `回合 ${tag}` },
      { id: `${tag}_only`, parentId: rootId, displayName: `${tag} 独有子` }
    ],
    stateOf: () => state
  })

const boundary = (originInputId: string, startedAt: string, summary: string): RootTurnBoundary => ({
  originInputId,
  startedAt,
  summary
})

const historyFromPlan = (
  sessionId: string,
  plan: ReturnType<typeof planTurnTimeline>,
  rootId: string
): readonly TurnArchiveRecord[] =>
  renderHook(() =>
    useClusterTurnHistory({
      sessionId,
      plan,
      buildSnapshot: (turn: TurnHistoryPlan) =>
        buildClusterTree({
          rootId,
          rootInputId: turn.originInputId,
          nodes: [
            { id: rootId, parentId: null, displayName: '回合根' },
            ...turn.childIds.map((childId) => ({
              id: childId,
              parentId: rootId,
              displayName: childId
            }))
          ],
          stateOf: () => 'succeeded' as SubagentState
        })
    } as ClusterTurnHistoryInput)
  ).result.current

afterEach(() => {
  cleanup()
})

describe('R5-01/R5-22 回合历史重算（纯派生，无内存 Map）', () => {
  it('① 单回合 ⇒ 无历史；当前回合子节点归属当前 origin', () => {
    const plan = planTurnTimeline(
      [boundary('msg_u1', '2026-10-24T10:00:00.000', '第一回合')],
      [
        { id: 'c1', createdAt: '2026-10-24T10:00:10.000' },
        { id: 'c2', createdAt: '2026-10-24T10:01:00.000' }
      ]
    )
    expect(plan.currentOrigin, '自检：当前 origin').toBe('msg_u1')
    expect(plan.history, '单回合不产生历史').toHaveLength(0)
    expect(plan.currentChildIds, '当前回合含两子').toEqual(['c1', 'c2'])

    const history = historyFromPlan('ses_one', plan, 'ses_one')
    expect(history, '无历史回合 ⇒ 0 条').toHaveLength(0)

    // 红先证（反事实）：若单回合也拍历史，本断言必抛
    expect(() => expect(history).toHaveLength(1)).toThrow()
  })

  it('② 两回合轨迹 ⇒ 恰好 1 条历史：origin/createdAt/summary/快照均属第一回合', () => {
    const plan = planTurnTimeline(
      [
        boundary('msg_u1', '2026-10-24T10:00:00.000', '第一回合文本'),
        boundary('msg_u2', '2026-10-24T10:05:00.000', '第二回合文本')
      ],
      [
        { id: 't0_only', createdAt: '2026-10-24T10:00:30.000' },
        { id: 't1_only', createdAt: '2026-10-24T10:05:30.000' }
      ]
    )
    expect(plan.currentOrigin).toBe('msg_u2')
    expect(plan.currentChildIds).toEqual(['t1_only'])
    expect(plan.history).toHaveLength(1)
    expect(plan.history[0].childIds).toEqual(['t0_only'])

    const history = historyFromPlan('ses_two', plan, 'ses_two')
    expect(history, '两回合 ⇒ 1 条历史').toHaveLength(1)
    const record = history[0]
    expect(record.originInputId, '历史 origin = 第一回合 user id').toBe('msg_u1')
    expect(record.createdAt, 'createdAt = 第一回合 startedAt（绝不 Date.now）').toBe('2026-10-24T10:00:00.000')
    expect(record.rootInputSummary, '摘要 = 第一回合 user 文本').toBe('第一回合文本')
    expect(record.snapshot.nodes['t0_only'], '快照含第一回合子节点').toBeTruthy()
    expect(record.snapshot.nodes['t1_only'], '快照不得混入第二回合子节点').toBeUndefined()
    expect(Object.isFrozen(record.snapshot), '快照深冻结（只读）').toBe(true)

    // 红先证（反事实）：若 createdAt 取切换时刻 / 快照取新回合，本断言必抛
    expect(() => expect(record.createdAt).toBe('2026-10-24T10:05:00.000')).toThrow()
    expect(() => expect(record.snapshot.nodes['t1_only']).toBeTruthy()).toThrow()
  })

  it('③ 同输入重复重算 ⇒ 幂等（不增长、内容一致）', () => {
    const boundaries = [
      boundary('msg_u1', '2026-10-24T10:00:00.000', 'A'),
      boundary('msg_u2', '2026-10-24T10:05:00.000', 'B'),
      boundary('msg_u3', '2026-10-24T10:10:00.000', 'C')
    ]
    const children = [
      { id: 'a', createdAt: '2026-10-24T10:00:30.000' },
      { id: 'b', createdAt: '2026-10-24T10:05:30.000' },
      { id: 'c', createdAt: '2026-10-24T10:10:30.000' }
    ]
    const plan1 = planTurnTimeline(boundaries, children)
    const plan2 = planTurnTimeline(boundaries, children)
    expect(plan2, '同输入同输出（幂等）').toEqual(plan1)

    const first = historyFromPlan('ses_idem', plan1, 'ses_idem')
    const second = historyFromPlan('ses_idem', plan2, 'ses_idem')
    expect(second.map((r) => r.originInputId), '重复重算不增长').toEqual(first.map((r) => r.originInputId))
    expect(second).toHaveLength(2)

    // 红先证（反事实）：若重算会累积（3 条），本断言必抛
    expect(() => expect(second).toHaveLength(3)).toThrow()
  })

  it('④ 超过上限 ⇒ 只保留最新 MAX 条（最新在前）', () => {
    const boundaries: RootTurnBoundary[] = []
    const children: Array<{ id: string; createdAt: string }> = []
    for (let index = 0; index <= 21; index += 1) {
      const minute = String(index).padStart(2, '0')
      const day = String(index + 1).padStart(2, '0')
      boundaries.push(boundary(`msg_${minute}`, `2026-10-${day}T10:00:00.000`, `回合 ${minute}`))
      children.push({ id: `c_${minute}`, createdAt: `2026-10-${day}T10:00:30.000` })
    }
    const plan = planTurnTimeline(boundaries, children)
    const history = historyFromPlan('ses_cap', plan, 'ses_cap')

    expect(history, '截断为 MAX').toHaveLength(MAX_CLUSTER_TURN_HISTORY)
    expect(history[0].originInputId, '最新历史在前').toBe('msg_20')
    expect(history[history.length - 1].originInputId, '最旧保留 msg_01').toBe('msg_01')

    // 红先证（反事实）：若未截断 / 最旧在前，本断言必抛
    expect(() => expect(history).toHaveLength(22)).toThrow()
    expect(() => expect(history[0].originInputId).toBe('msg_00')).toThrow()
  })

  it('⑤ 无 created_at ⇒ 显式 unassigned（不进当前/历史，不伪造）', () => {
    const plan = planTurnTimeline(
      [boundary('msg_u1', '2026-10-24T10:00:00.000', 'A'), boundary('msg_u2', '2026-10-24T10:05:00.000', 'B')],
      [{ id: 'no_time', createdAt: null }, { id: 'with_time', createdAt: '2026-10-24T10:05:30.000' }]
    )
    expect(plan.unassignedChildIds).toEqual(['no_time'])
    expect(plan.currentChildIds).toEqual(['with_time'])
    expect(plan.history[0].childIds).toEqual([])

    // 红先证（反事实）：若把无源子会话塞进当前回合，本断言必抛
    expect(() => expect(plan.currentChildIds).toContain('no_time')).toThrow()
  })

  it('⑥ `[治理回传]` user 消息不产生新回合（R5-22 共享判据）', () => {
    const blocksById = {
      b1: { type: 'main_text', content: '第一回合' },
      b2: { type: 'main_text', content: '[治理回传] GN-004 已完成' },
      b3: { type: 'main_text', content: '第二回合' }
    }
    const boundaries = selectRootTurnBoundaries(
      [
        { id: 'u1', role: 'user', createdAt: '2026-10-24T10:00:00.000', blocks: ['b1'] },
        { id: 'gov', role: 'user', createdAt: '2026-10-24T10:02:00.000', blocks: ['b2'] },
        { id: 'u2', role: 'user', createdAt: '2026-10-24T10:05:00.000', blocks: ['b3'] }
      ],
      (blockId) => blocksById[blockId as keyof typeof blocksById]
    )
    expect(boundaries.map((b) => b.originInputId), '治理回传被跳过，不成为回合边界').toEqual(['u1', 'u2'])

    // 红先证（反事实）：若治理回传被当成回合，本断言必抛
    expect(() => expect(boundaries.map((b) => b.originInputId)).toEqual(['u1', 'gov', 'u2'])).toThrow()
  })
})

// ============ 回放 UI（同面板、同 stage；无新面板/路由） ============

const makeLiveVm = (): ClusterTreeVM =>
  buildClusterTree({
    rootId: 'ses_live',
    rootInputId: 'msg_live',
    nodes: [
      { id: 'ses_live', parentId: null, displayName: '当前会话' },
      { id: 'live_a', parentId: 'ses_live', displayName: '当前甲' },
      { id: 'live_b', parentId: 'ses_live', displayName: '当前乙' }
    ],
    stateOf: () => 'running'
  })

const makeHistory = (): TurnArchiveRecord[] => [
  createTurnSnapshot({
    vm: makeVm('ses_h1', 'h1', 'msg_h1'),
    originInputId: 'msg_h1',
    rootInputSummary: '历史回合 1',
    createdAt: '2026-10-23T10:00:00.000Z'
  }),
  createTurnSnapshot({
    vm: makeVm('ses_h2', 'h2', 'msg_h2'),
    originInputId: 'msg_h2',
    rootInputSummary: '历史回合 2',
    createdAt: '2026-10-22T10:00:00.000Z'
  })
]

const renderPanel = (history: readonly TurnArchiveRecord[] = makeHistory()) => {
  const vm = makeLiveVm()
  return render(
    <ClusterTreePanel vm={vm} layout={layoutClusterTree(vm)} archiveHistory={history} onClose={() => undefined} />
  )
}

const openArchive = (): void => {
  const tab = q('[data-scene-btn="archive"]')
  expect(tab, '自检：归档 tab 命中 > 0').not.toBeNull()
  fireEvent.click(tab as HTMLElement)
}

const enterReplay = (): void => {
  const enter = q('[data-cluster-replay-enter]')
  expect(enter, '自检：回放入口按钮命中 > 0').not.toBeNull()
  fireEvent.click(enter as HTMLElement)
}

describe('R5b2 同面板只读回放', () => {
  it('归档行入口 ⇒ 同面板 stage 只读回放；无卡片/终止/跳转/实时底栏', () => {
    const history = makeHistory()
    renderPanel(history)
    openArchive()

    expect(
      document.querySelectorAll('[data-archive-m1]').length,
      '自检：历史行命中 > 0（观测动作确实发生）'
    ).toBeGreaterThan(0)
    expect(
      document.querySelectorAll('[data-cluster-replay-enter]').length,
      '自检：每行永久可见的回放入口命中 > 0'
    ).toBe(history.length)
    expect(q('[data-archive-memory-scope]')?.textContent, '归档头标注本会话内作用域').toBe('本会话内')
    expect(q('[data-archive-history-empty]'), '有历史时不再显示空态（锁定文案仅在空态）').toBeNull()

    enterReplay()

    const replay = q('[data-cluster-replay]')
    expect(replay, '自检：回放根锚点命中 > 0').not.toBeNull()
    expect(replay?.getAttribute('data-cluster-scene'), '回放仍在归档场景（tab 高亮）').toBe('archive')
    expect(replay?.getAttribute('data-replay'), 'data-replay 标记').toBe('true')
    expect(replay?.getAttribute('data-cluster-replay-origin'), '回放 origin = 点击行 origin').toBe('msg_h1')
    expect(replay?.getAttribute('data-cluster-replay-nodes'), '回放节点数 = 该回合快照节点数').toBe(
      String(history[0].snapshot.order.length)
    )
    expect(q('[data-scene-btn="archive"]')?.getAttribute('aria-selected'), '归档 tab 仍 aria-selected=true').toBe(
      'true'
    )
    expect(q('[data-cluster-replay-back]'), '回放底栏有返回归档按钮').not.toBeNull()
    expect(
      document.querySelectorAll('[data-cluster-replay] [data-cluster-node]').length,
      '自检：回放 Canvas 真实渲染节点 > 0'
    ).toBeGreaterThan(0)

    // 只读回放不得混入实时动作 / 卡片 / 实时底栏。
    expect(q('[data-cluster-action="terminate"]'), '回放无终止动作').toBeNull()
    expect(q('[data-jump-session]'), '回放无跳转会话').toBeNull()
    expect(q('[data-cluster-card]'), '回放不得开实时卡片').toBeNull()
    expect(q('[data-cluster-zoom-percent]'), '回放底栏不得复用实时统计条').toBeNull()

    // 红先证（反事实）：若回放与实时卡片/底栏同屏，本断言必抛
    expect(() => expect(q('[data-cluster-card]')).not.toBeNull()).toThrow()
    expect(() => expect(q('[data-cluster-zoom-percent]')).not.toBeNull()).toThrow()
  })

  it('返回归档 / Esc / 切回当前：三条退出路径真实生效', () => {
    renderPanel()
    openArchive()
    enterReplay()

    // 路径 1：返回归档按钮
    const back = q('[data-cluster-replay-back]')
    expect(back, '自检：返回归档按钮命中 > 0').not.toBeNull()
    fireEvent.click(back as HTMLElement)
    expect(q('[data-cluster-archive-view]'), '返回归档后归档列表在').not.toBeNull()
    expect(q('[data-cluster-replay]'), '返回归档后回放层已退出').toBeNull()

    // 路径 2：Esc 回归档列表（面板不关闭）
    enterReplay()
    expect(q('[data-cluster-replay]'), '自检：再次进入回放').not.toBeNull()
    fireEvent.keyDown(window, { key: 'Escape' })
    expect(q('[data-cluster-replay]'), 'Esc 后回放层已退出').toBeNull()
    expect(q('[data-cluster-archive-view]'), 'Esc 后回到归档列表').not.toBeNull()
    expect(q('[data-cluster-panel-root]'), 'Esc 只退一层：面板不得被关闭').not.toBeNull()

    // 路径 3：切回当前
    enterReplay()
    expect(q('[data-cluster-replay]'), '自检：第三次进入回放').not.toBeNull()
    const currentTab = q('[data-scene-btn="current"]')
    expect(currentTab, '自检：当前 tab 命中 > 0').not.toBeNull()
    fireEvent.click(currentTab as HTMLElement)
    expect(q('[data-cluster-scene="current"]'), '切回当前 ⇒ 实时 stage').not.toBeNull()
    expect(q('[data-cluster-replay]'), '切回当前后回放层退出').toBeNull()
    expect(
      q('[data-cluster-panel-root]')?.getAttribute('data-cluster-replay-active'),
      '面板回放态已清除'
    ).toBe('false')

    // 红先证（反事实）：若 Esc 直接关闭面板，本断言必抛
    expect(() => expect(q('[data-cluster-panel-root]')).toBeNull()).toThrow()

    // 路径 4：点击已 active 的归档 tab ⇒ 也退出回放、回列表（不留在回放快照）
    fireEvent.click(q('[data-scene-btn="archive"]') as HTMLElement)
    expect(q('[data-cluster-archive-view]'), '自检：归档列表已进入').not.toBeNull()
    enterReplay()
    expect(q('[data-cluster-replay]'), '自检：第四次进入回放').not.toBeNull()
    fireEvent.click(q('[data-scene-btn="archive"]') as HTMLElement)
    expect(q('[data-cluster-replay]'), '归档 tab 点击 ⇒ 退出回放').toBeNull()
    expect(q('[data-cluster-archive-view]'), '回到归档列表').not.toBeNull()
  })

  it('真实形态端到端：同会话根跨回合（共享 rootId）的纯派生历史可在同面板回放', () => {
    const vm1 = makeVm('ses_same_e2e', 'e1', 'msg_e1')
    const plan = planTurnTimeline(
      [
        boundary('msg_e0', '2026-10-24T09:00:00.000', '真实上一回合'),
        boundary('msg_e1', '2026-10-24T09:10:00.000', '真实新回合')
      ],
      [
        { id: 'e0_only', createdAt: '2026-10-24T09:00:30.000' },
        { id: 'e1_only', createdAt: '2026-10-24T09:10:30.000' }
      ]
    )
    const history = historyFromPlan('ses_same_e2e', plan, 'ses_same_e2e')
    expect(history, '自检：真实切换产出 1 条历史').toHaveLength(1)
    expect(history[0].snapshot.rootId, '快照与会话根同一 id').toBe('ses_same_e2e')

    // 同一 rootId 的 live vm + 该历史 ⇒ 归档/回放不得抛 TurnArchiveError。
    render(
      <ClusterTreePanel
        vm={vm1}
        layout={layoutClusterTree(vm1)}
        archiveHistory={history}
        onClose={() => undefined}
      />
    )
    openArchive()
    expect(q('[data-cluster-panel-root]'), '自检：面板仍存活（未因交集误报崩溃）').not.toBeNull()
    expect(q('[data-archive-history-count]')?.getAttribute('data-archive-history-count'), '真实历史计数').toBe('1')
    expect(document.querySelectorAll('[data-archive-m1]').length, 'self-check: 历史行命中').toBe(1)

    enterReplay()
    const replay = q('[data-cluster-replay]')
    expect(replay, '自检：回放根锚点命中 > 0').not.toBeNull()
    expect(replay?.getAttribute('data-cluster-replay-nodes'), '回放节点数 = 上一回合快照节点数').toBe(
      String(history[0].snapshot.order.length)
    )
    expect(q('[data-cluster-card]'), '回放仍无实时卡片').toBeNull()

    // 红先证（反事实）：若把会话根计入跨回合交集，buildTurnArchive 会抛错、面板崩掉
    expect(() => expect(q('[data-cluster-panel-root]')).toBeNull()).toThrow()
  })
})
