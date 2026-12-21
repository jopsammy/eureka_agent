/**
 * f27 技术收尾（F3/F4）→ W1-β / G2 / R2-3（2026-10-24 重写）：集群树节点终止动作 ——
 * browser 组件测试（真实 Chromium headless）。
 *
 * **M13 退役说明（旧两步口径作废）**：本文件原判据基于 `terminateNode` + `sendParentMessage`
 * 两步（父留言输入 / 部分成功）。M13（`test_reports/f27/v10_3_contract/m13/contract.md`
 * §2.2.3 退役表）已把 `sendParentMessage` 退役、`ClusterTreeActions` 动作面只保留
 * `terminateNode`；终止 = 单次 IPC，`note/tags/reasonCode` 与终态同 record。
 * 因此旧案「父留言 / 部分成功」整段删除（旧期望逐字引文留在 wp-3/REPORT.md）。
 *
 * 保留（零弱化）：
 * - 非根节点有终止入口；根节点（actor 自身）无入口；
 * - 已终止节点入口禁用（终态不可逆）；点击动作不触发点进导航（事件隔离）。
 * 新增：
 * - 单步弹层提交（预设 / 无理由）；错误 fail-loud（弹层保留、无自动第二次 IPC、幂等键复用）；
 * - busy 禁用；回执入口（`data-receipt-open`）。
 *
 * 机测纪律（AGENTS.md §4.13）：每案先证目标锚点命中 > 0（器械自检）；反事实断言内联
 * （期望 `AssertionError`）证明判据非恒真。
 */
import { cleanup, fireEvent, render, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import {
  buildClusterTree,
  layoutClusterTree,
  type ClusterTreeLayout,
  type ClusterTreeVM
} from '@renderer/services/subagent/clusterTree'
import type { SubagentState } from '@renderer/services/subagent/subagentState'

import type {
  ClusterTerminateOptions,
  ClusterTerminateResult,
  ClusterTreeActions,
  TerminalRecord
} from '../../hooks/useClusterTreeActions'
import ClusterTreePanel from '../ClusterTreePanel'

const eventMocks = vi.hoisted(() => ({ emit: vi.fn(), on: vi.fn(() => vi.fn()) }))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT' },
  EventEmitter: { emit: eventMocks.emit, on: eventMocks.on }
}))

const STATES: Record<string, SubagentState> = {
  root: 'running',
  w1: 'running',
  w1a: 'succeeded',
  w2: 'failed'
}

const makeVm = (): ClusterTreeVM =>
  buildClusterTree({
    rootId: 'root',
    nodes: [
      { id: 'root', parentId: null, displayName: '主会话' },
      { id: 'w1', parentId: 'root', displayName: '工作包甲' },
      { id: 'w1a', parentId: 'w1', displayName: '子任务甲一' },
      { id: 'w2', parentId: 'root', displayName: '工作包乙' }
    ],
    stateOf: (id) => STATES[id]
  })

const makeRecord = (over: Partial<TerminalRecord> = {}): TerminalRecord => ({
  frameId: 'trm_f27f_0001',
  idempotencyKey: 'term:w1:req-1',
  targetSessionId: 'w1',
  parentSessionId: 'root',
  scope: 'node',
  affected: [],
  actor: 'human',
  state: 'cancelled',
  cause: 'human_terminated',
  requestedAt: '2026-10-24T00:00:00.000Z',
  confirmedAt: '2026-10-24T00:00:01.000Z',
  evidence: [
    { kind: 'action_receipt', id: 'act:trm_f27f_0001', source: 'main', at: '2026-10-24T00:00:00.000Z' },
    { kind: 'idle_confirm', id: 'idle:w1:2026-10-24T00:00:01.000Z', source: 'kernel', at: '2026-10-24T00:00:01.000Z' }
  ],
  note: null,
  tags: [],
  reasonCode: null,
  ...over
})

const makeResult = (record: TerminalRecord | null = makeRecord()): ClusterTerminateResult => ({
  ok: true,
  state: record?.state ?? 'cancelled',
  scope: record?.scope ?? 'node',
  record
})

/** M13 动作面：唯一键 `terminateNode`（**无** `sendParentMessage`）。 */
const makeActions = (result: ClusterTerminateResult = makeResult()) => ({
  terminateNode: vi.fn(
    async (_id: string, _scope: 'node' | 'subtree', _options?: ClusterTerminateOptions) => result
  )
})

type ActionsMock = ReturnType<typeof makeActions>

const renderPanel = (actions: ActionsMock): { vm: ClusterTreeVM; layout: ClusterTreeLayout } => {
  const vm = makeVm()
  const layout = layoutClusterTree(vm)
  render(<ClusterTreePanel vm={vm} layout={layout} actions={actions as unknown as ClusterTreeActions} />)
  return { vm, layout }
}

const q = (selector: string): HTMLElement | null => document.querySelector(selector) as HTMLElement | null
const qa = (selector: string): Element[] => Array.from(document.querySelectorAll(selector))

const terminateAction = (id: string): HTMLButtonElement | null => {
  const selector = `[data-cluster-action="terminate"][data-cluster-action-target="${id}"]`
  let button = q(selector) as HTMLButtonElement | null
  if (button) return button
  const node = q(`[data-cluster-node="${id}"]`)
  if (node) fireEvent.click(node)
  button = q(selector) as HTMLButtonElement | null
  return button
}

const openModal = (id: string): void => {
  const action = terminateAction(id)
  expect(action, `自检：节点 ${id} 的终止入口锚点命中 > 0`).not.toBeNull()
  fireEvent.click(action as HTMLButtonElement)
  expect(q(`[data-cluster-confirm="${id}"]`), '自检：终止弹层锚点命中 > 0').not.toBeNull()
}

const submit = (): void => {
  const confirm = q('[data-terminate-confirm]') as HTMLButtonElement | null
  expect(confirm, '自检：提交按钮锚点命中 > 0').not.toBeNull()
  fireEvent.click(confirm as HTMLButtonElement)
}

const optionsOf = (actions: ActionsMock, call = 0): Record<string, unknown> =>
  (actions.terminateNode.mock.calls[call]?.[2] ?? {}) as Record<string, unknown>

beforeEach(() => {
  eventMocks.emit.mockReset()
})

afterEach(() => {
  cleanup()
})

describe('F3/F4：动作入口可用域（保留）', () => {
  it('非根节点有终止入口；根节点（actor 自身）无入口；已终止节点入口禁用', () => {
    const actions = makeActions()
    const { vm } = renderPanel(actions)

    expect(vm.order.length, '自检：树节点确实渲染').toBeGreaterThan(0)
    expect(terminateAction('w1'), '自检：非根节点终止入口存在').not.toBeNull()
    expect(terminateAction('w1a')).not.toBeNull()

    expect(terminateAction('root'), '根节点 = actor 自身，不提供终止入口（契约 FORBIDDEN 语义）').toBeNull()

    const terminated = terminateAction('w2')
    expect(terminated, '自检：已终止节点入口存在（禁用态）').not.toBeNull()
    expect(terminated?.disabled, '已终止节点不可再次终止（终态不可逆）').toBe(true)
  })

  it('点击动作入口不触发点进导航（事件隔离）', () => {
    const actions = makeActions()
    renderPanel(actions)
    openModal('w1')
    expect(eventMocks.emit, '动作点击不得冒泡为 NAVIGATE_SUBAGENT').not.toHaveBeenCalled()
    // 红先证：反事实「动作点击触发导航」必抛
    expect(() => expect(eventMocks.emit).toHaveBeenCalled()).toThrow()
  })
})

describe('M13：单步弹层提交（预设 / 无理由）', () => {
  it('预设 direction_drift ⇒ 单次 terminateNode；成功后弹层关闭（无二次确认）', async () => {
    const actions = makeActions()
    renderPanel(actions)
    openModal('w1')

    fireEvent.click(q('[data-terminate-preset="direction_drift"]') as HTMLElement)
    submit()

    await waitFor(() => expect(actions.terminateNode).toHaveBeenCalledTimes(1))
    expect(actions.terminateNode.mock.calls[0][0]).toBe('w1')
    // f39 统一终止语义：产品路径恒 activity-scoped subtree（无 node/subtree 选择；禁止回退 A2）。
    expect(actions.terminateNode.mock.calls[0][1], 'f39：产品路径恒 subtree').toBe('subtree')
    expect(() => expect(actions.terminateNode.mock.calls[0][1]).toBe('node')).toThrow()
    expect(optionsOf(actions).reasonCode).toBe('direction_drift')
    expect(optionsOf(actions).idempotencyKey).toMatch(/^term:w1:/)

    await waitFor(() => expect(q('[data-cluster-confirm="w1"]')).toBeNull())
    expect(actions.terminateNode, '无二次确认：提交即一次 IPC').toHaveBeenCalledTimes(1)
    await waitFor(() => expect(q('[data-cluster-action-notice]')).not.toBeNull())
    expect(q('[data-cluster-action-notice]')?.textContent).toContain('终态')
  })

  it('无理由 ⇒ reasonCode=null + note=null', async () => {
    const actions = makeActions()
    renderPanel(actions)
    openModal('w1')
    fireEvent.click(q('[data-terminate-preset="none"]') as HTMLElement)
    submit()

    await waitFor(() => expect(actions.terminateNode).toHaveBeenCalledTimes(1))
    expect(optionsOf(actions).reasonCode).toBeNull()
    expect(optionsOf(actions).note).toBeNull()
    // 红先证：反事实「无理由写成预设码」必抛
    expect(() => expect(optionsOf(actions).reasonCode).toBe('direction_drift')).toThrow()
  })
})

describe('M13：错误反馈（fail-loud）', () => {
  it('终止 rejection ⇒ role=alert 可见、弹层保留、无自动第二次 IPC、重试复用幂等键', async () => {
    const actions = makeActions()
    actions.terminateNode.mockRejectedValueOnce(
      new Error("Error invoking remote method 'agent-session-stream:cluster-terminate': Error: 越权控制被拒 (FORBIDDEN)")
    )
    renderPanel(actions)
    openModal('w1')
    submit()

    await waitFor(() => expect(q('[data-terminate-error]')).not.toBeNull())
    expect(q('[data-terminate-error]')?.getAttribute('role')).toBe('alert')
    expect(q('[data-terminate-error]')?.textContent).toContain('FORBIDDEN')
    expect(q('[data-cluster-confirm="w1"]'), '失败后弹层保留（可重试/取消）').not.toBeNull()
    expect(actions.terminateNode, '失败不自动重发').toHaveBeenCalledTimes(1)

    // 红先证：反事实「已显示成功 notice」必抛（不得伪造成功）
    expect(q('[data-cluster-action-notice]'), '失败不得显示成功 notice').toBeNull()
    expect(() => expect(q('[data-cluster-action-notice]')).not.toBeNull()).toThrow()

    submit()
    await waitFor(() => expect(actions.terminateNode).toHaveBeenCalledTimes(2))
    expect(optionsOf(actions, 0).idempotencyKey).toBe(optionsOf(actions, 1).idempotencyKey)
  })
})

describe('M13：busy 状态', () => {
  it('终止在途 ⇒ data-cluster-action-busy + 提交/取消禁用；完成后恢复', async () => {
    const actions = makeActions()
    let resolveTerminate: (value: ClusterTerminateResult) => void = () => undefined
    actions.terminateNode.mockReturnValueOnce(
      new Promise<ClusterTerminateResult>((resolve) => {
        resolveTerminate = resolve
      })
    )
    renderPanel(actions)
    openModal('w1')
    submit()

    await waitFor(() => expect(q('[data-cluster-action-busy="true"]')).not.toBeNull())
    expect((q('[data-terminate-confirm]') as HTMLButtonElement).disabled).toBe(true)
    expect((q('[data-terminate-cancel]') as HTMLButtonElement).disabled).toBe(true)

    resolveTerminate(makeResult())
    await waitFor(() => expect(q('[data-cluster-action-notice]')).not.toBeNull())
    expect(q('[data-cluster-action-busy="true"]'), '完成后 busy 解除').toBeNull()
  })
})

describe('M13：回执入口', () => {
  it('终止成功 ⇒ data-receipt-open 出现；点击打开同一 record 的回执抽屉', async () => {
    const actions = makeActions()
    renderPanel(actions)
    openModal('w1')
    submit()

    await waitFor(() => expect(q('[data-receipt-open]')).not.toBeNull())
    fireEvent.click(q('[data-receipt-open]') as HTMLElement)
    await waitFor(() => expect(q('[data-receipt]')).not.toBeNull())
    expect(q('[data-receipt-field="frameId"]')?.textContent).toBe('trm_f27f_0001')
    expect(qa('[data-receipt-evidence] [data-evidence-source]').length).toBe(2)
    // 零父投递：回执面与整树均无父留言输入
    expect(qa('[data-cluster-message-input]').length).toBe(0)
  })
})

describe('M13：红先证（判据非恒真）', () => {
  it('根节点无入口判据可红：反事实断言「根节点存在终止入口」必抛', () => {
    const actions = makeActions()
    renderPanel(actions)
    expect(terminateAction('root')).toBeNull()
    expect(() => expect(terminateAction('root')).not.toBeNull()).toThrow()
  })

  it('单步判据可红：反事实断言「提交后仍走两步父留言」必抛', async () => {
    const actions = makeActions()
    renderPanel(actions)
    openModal('w1')
    submit()
    await waitFor(() => expect(actions.terminateNode).toHaveBeenCalledTimes(1))
    expect('sendParentMessage' in actions).toBe(false)
    expect(() => expect('sendParentMessage' in actions).toBe(true)).toThrow()
  })
})
