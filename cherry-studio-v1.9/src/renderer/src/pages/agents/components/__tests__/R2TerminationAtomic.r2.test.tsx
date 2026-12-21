/**
 * W1-β / G2 / R2-3（2026-10-24）：终止 UI 原子性 —— browser 组件测试（真实 Chromium headless）。
 *
 * 契约真相源：`test_reports/f27/v10_3_contract/m13/contract.md` §2.2/§2.3/§5 C5
 * + G2 组级契约 `test_reports/f27/r2r3/g2/GROUP_CONTRACT.md` §1/§2/§5。
 *
 * 判据（任务书 §4.1）：
 * 1. 三预设映射：逐一点选 + 提交 ⇒ `terminateNode` 恰 1 次，`options.reasonCode` 对应；无二次确认。
 * 2. 自定义：文本 ⇒ `reasonCode='human_note'` + `note`（≤120）；空文本 ⇒ 提交禁用。
 * 3. 无理由：`reasonCode=null` + `note=null`。
 * 4. 单按钮：弹层内 `[data-terminate-entry]`=1、`[data-terminate-scope]`=0；文案含「及其下级」。
 * 5. 回执：record（15 字段，evidence 2 条异源）⇒ `data-receipt` 可见，字段/证据条数正确。
 * 6. record 缺失 ⇒ `data-record-absent-unknown` 可见、不显示已终止字段、无父消息。
 * 7. 只读/终态禁用：terminated / arbitrating 节点按钮 disabled、点击零 IPC。
 * 8. 零父投递：无 `[data-cluster-message-input]`；`terminateNode` 1 次；动作面无 `sendParentMessage`。
 * 9. 红先证（≥2）：故意断言错误映射 / 错误 scope ⇒ `expect(...).toThrow()`。
 *
 * 机测纪律（AGENTS.md §4.13）：每案先证目标锚点 `querySelector` 命中 > 0（器械自检）；
 * 文末与各案内联反事实断言（期望 `AssertionError`）证明判据非恒真。
 */
import { cleanup, fireEvent, render, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import {
  buildClusterTree,
  layoutClusterTree,
  type ClusterTreeVM
} from '@renderer/services/subagent/clusterTree'
import type { SubagentState } from '@renderer/services/subagent/subagentState'
import type { SubtreeActivity } from '@eureka/cluster-tree'

import type {
  ClusterTerminateOptions,
  ClusterTerminateResult,
  ClusterTreeActions,
  TerminalRecord
} from '../../hooks/useClusterTreeActions'
import ClusterTreeNode from '../ClusterTreeNode'
import ClusterTreePanel from '../ClusterTreePanel'

const eventMocks = vi.hoisted(() => ({ emit: vi.fn(), on: vi.fn(() => vi.fn()) }))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT' },
  EventEmitter: { emit: eventMocks.emit, on: eventMocks.on }
}))

const STATES: Record<string, SubagentState> = {
  root: 'running',
  w1: 'running',
  w1a: 'running',
  w2: 'failed',
  w3: 'running',
  // R5-07：非运行态（succeeded）终止入口置灰对照。
  w4: 'succeeded'
}

/** w3 = 仲裁接管（arbitrating）；w2 = 已终止（failed ⇒ terminated 桶）。 */
const OVERLAYS: Record<string, { status: 'arbitrating'; silenceMs: number; updatedAtMs: number } | undefined> = {
  w3: { status: 'arbitrating', silenceMs: 16000, updatedAtMs: 2000 }
}

const makeVm = (): ClusterTreeVM =>
  buildClusterTree({
    rootId: 'root',
    nodes: [
      { id: 'root', parentId: null, displayName: '主会话' },
      { id: 'w1', parentId: 'root', displayName: '工作包甲' },
      { id: 'w1a', parentId: 'w1', displayName: '子任务甲一' },
      { id: 'w2', parentId: 'root', displayName: '工作包乙' },
      { id: 'w3', parentId: 'root', displayName: '工作包丙' },
      { id: 'w4', parentId: 'root', displayName: '工作包丁' }
    ],
    stateOf: (id) => STATES[id],
    arbitrationOf: (id) => OVERLAYS[id]
  })

/** f39 合规 record：15 基础字段 + run 级字段；evidence 2 条且异源。 */
const makeRecord = (over: Partial<TerminalRecord> = {}): TerminalRecord => ({
  frameId: 'trm_r2r3_0001',
  idempotencyKey: 'term:w1:req-1',
  targetSessionId: 'w1',
  parentSessionId: 'root',
  scope: 'subtree',
  affected: ['w1', 'w1a'],
  actor: 'human',
  state: 'cancelled',
  cause: 'human_terminated',
  requestedAt: '2026-10-24T00:00:00.000Z',
  confirmedAt: '2026-10-24T00:00:01.000Z',
  evidence: [
    {
      kind: 'action_receipt',
      id: 'act:trm_r2r3_0001',
      source: 'main',
      at: '2026-10-24T00:00:00.000Z'
    },
    {
      kind: 'idle_confirm',
      id: 'idle:w1:2026-10-24T00:00:01.000Z',
      source: 'kernel',
      at: '2026-10-24T00:00:01.000Z'
    }
  ],
  note: null,
  tags: [],
  reasonCode: null,
  targetRunId: 'run:w1:1',
  targetTurnId: null,
  targetTurnSource: 'unassigned',
  affectedRuns: [
    { sessionId: 'w1', runId: 'run:w1:1', state: 'cancelled', cause: 'human_terminated' },
    { sessionId: 'w1a', runId: 'run:w1a:1', state: 'cancelled', cause: 'cascade' }
  ],
  kernelOnlySessionIds: [],
  cascade: [{ sessionId: 'w1a', runId: 'run:w1a:1', state: 'cancelled', cause: 'cascade' }],
  ...over
})

const makeResult = (record: TerminalRecord | null = makeRecord()): ClusterTerminateResult => ({
  ok: true,
  state: record?.state ?? 'cancelled',
  scope: record?.scope ?? 'subtree',
  record
})

const makeActions = (result: ClusterTerminateResult = makeResult()) => ({
  terminateNode: vi.fn(
    async (_id: string, _scope: 'node' | 'subtree', _options?: ClusterTerminateOptions) => result
  )
})

type ActionsMock = ReturnType<typeof makeActions>

const renderPanel = (
  actions: ActionsMock,
  subtreeActivityOf?: (id: string) => SubtreeActivity | undefined
) => {
  const vm = makeVm()
  const layout = layoutClusterTree(vm)
  const view = render(
    <ClusterTreePanel
      vm={vm}
      layout={layout}
      actions={actions as unknown as ClusterTreeActions}
      subtreeActivityOf={subtreeActivityOf}
    />
  )
  expect(document.querySelectorAll('[data-cluster-node]').length, '自检：树节点确实渲染').toBeGreaterThan(0)
  return { vm, layout, ...view }
}

const q = (selector: string): HTMLElement | null => document.querySelector(selector) as HTMLElement | null
const qa = (selector: string): Element[] => Array.from(document.querySelectorAll(selector))

const terminateAction = (id: string): HTMLButtonElement | null => {
  const selector = `[data-cluster-action="terminate"][data-cluster-action-target="${id}"]`
  let button = q(selector) as HTMLButtonElement | null
  if (button) return button
  // 终止入口只在节点卡内（立方体上不再有终止热区）：先选中节点开卡。
  const node = q(`[data-cluster-node="${id}"]`)
  if (node) fireEvent.click(node)
  button = q(selector) as HTMLButtonElement | null
  return button
}

/** 打开弹层（含器械自检：入口 + 弹层锚点均命中 > 0）。 */
const openModal = (id: string): void => {
  const action = terminateAction(id)
  expect(action, `自检：节点 ${id} 的终止入口锚点命中 > 0`).not.toBeNull()
  fireEvent.click(action as HTMLButtonElement)
  expect(q(`[data-cluster-confirm="${id}"]`), '自检：终止弹层锚点命中 > 0').not.toBeNull()
}

const choosePreset = (preset: string): void => {
  const button = q(`[data-terminate-preset="${preset}"]`)
  expect(button, `自检：预设锚点 ${preset} 命中 > 0`).not.toBeNull()
  fireEvent.click(button as HTMLElement)
}

const submit = (): void => {
  const confirm = q('[data-terminate-confirm]') as HTMLButtonElement | null
  expect(confirm, '自检：提交按钮锚点命中 > 0').not.toBeNull()
  fireEvent.click(confirm as HTMLButtonElement)
}

/** 取第 3 个实参（`ClusterTerminateOptions`）。 */
const optionsOf = (actions: ActionsMock, call = 0): Record<string, unknown> =>
  (actions.terminateNode.mock.calls[call]?.[2] ?? {}) as Record<string, unknown>

beforeEach(() => {
  eventMocks.emit.mockReset()
})

afterEach(() => {
  cleanup()
})

describe('R2-3：预设映射（单步 IPC）', () => {
  it('R5-06：理由恰四项（方向不对 / 计划情况有变 / 其他原因 / 不提供理由），无「证据不够」', () => {
    renderPanel(makeActions())
    openModal('w1')
    const presets = qa('[data-terminate-preset]').map((button) => button.getAttribute('data-terminate-preset'))
    expect(presets).toEqual(['direction_drift', 'human_withdrawal', 'custom', 'none'])
    expect(qa('[data-terminate-preset]').map((button) => button.textContent)).toEqual([
      '方向不对',
      '计划/情况有变',
      '其他原因',
      '不提供理由'
    ])
    // 红先证：反事实「仍提供 insufficient_evidence」必抛
    expect(() => expect(presets).toContain('insufficient_evidence')).toThrow()
  })

  it.each(['direction_drift', 'human_withdrawal'] as const)(
    '预设 %s ⇒ terminateNode 恰 1 次且 reasonCode 对应；无二次确认',
    async (preset) => {
      const actions = makeActions()
      renderPanel(actions)
      openModal('w1')

      choosePreset(preset)
      expect(q(`[data-terminate-preset="${preset}"]`)?.getAttribute('aria-pressed'), '自检：预设已选中').toBe('true')
      submit()

      await waitFor(() => expect(actions.terminateNode).toHaveBeenCalledTimes(1))
      expect(actions.terminateNode.mock.calls[0][0]).toBe('w1')
      // f39：产品路径恒 activity-scoped subtree（无 node 执行分支）。
      expect(actions.terminateNode.mock.calls[0][1]).toBe('subtree')
      expect(optionsOf(actions).reasonCode).toBe(preset)
      expect(optionsOf(actions).note).toBeNull()
      expect(optionsOf(actions).idempotencyKey).toMatch(/^term:w1:/)

      // 无二次确认：提交即一次 IPC，成功后弹层关闭
      await waitFor(() => expect(q('[data-cluster-confirm="w1"]')).toBeNull())
      expect(actions.terminateNode).toHaveBeenCalledTimes(1)

      // 红先证：错误映射必抛（判据非恒真；`human_note` 永不等于三预设码）
      expect(() => expect(optionsOf(actions).reasonCode).toBe('human_note')).toThrow()
    }
  )
})

describe('R2-3：自定义理由与无理由', () => {
  it('自定义：空文本 ⇒ 提交禁用；输入后 ⇒ reasonCode=human_note + note（≤120）', async () => {
    const actions = makeActions()
    renderPanel(actions)
    openModal('w1')

    choosePreset('custom')
    const noteInput = q('[data-terminate-note]') as HTMLTextAreaElement | null
    expect(noteInput, '自检：自定义说明输入锚点命中 > 0').not.toBeNull()
    expect(noteInput?.getAttribute('maxlength'), '说明上限 120').toBe('120')
    const confirmEmpty = q('[data-terminate-confirm]') as HTMLButtonElement
    expect(confirmEmpty.disabled, '空文本 ⇒ 提交禁用').toBe(true)
    fireEvent.click(confirmEmpty)
    expect(actions.terminateNode, '禁用态点击零 IPC').not.toHaveBeenCalled()

    fireEvent.change(noteInput as HTMLTextAreaElement, { target: { value: '方向调整，先停一下' } })
    expect((q('[data-terminate-confirm]') as HTMLButtonElement).disabled).toBe(false)
    submit()

    await waitFor(() => expect(actions.terminateNode).toHaveBeenCalledTimes(1))
    expect(optionsOf(actions).reasonCode).toBe('human_note')
    expect(optionsOf(actions).note).toBe('方向调整，先停一下')

    // 红先证：反事实「自定义走预设码」必抛
    expect(() => expect(optionsOf(actions).reasonCode).toBe('direction_drift')).toThrow()
  })

  it('自定义：超长文本按 120 截断（不越界写 record）', async () => {
    const actions = makeActions()
    renderPanel(actions)
    openModal('w1')
    choosePreset('custom')
    const long = 'x'.repeat(150)
    fireEvent.change(q('[data-terminate-note]') as HTMLTextAreaElement, { target: { value: long } })
    submit()

    await waitFor(() => expect(actions.terminateNode).toHaveBeenCalledTimes(1))
    expect((optionsOf(actions).note as string).length).toBe(120)
    expect(() => expect((optionsOf(actions).note as string).length).toBe(150)).toThrow()
  })

  it('无理由：reasonCode=null + note=null（不伪造理由）', async () => {
    const actions = makeActions()
    renderPanel(actions)
    openModal('w1')
    choosePreset('none')
    expect(q('[data-terminate-note]'), '无理由不显示说明输入').toBeNull()
    submit()

    await waitFor(() => expect(actions.terminateNode).toHaveBeenCalledTimes(1))
    expect(optionsOf(actions).reasonCode).toBeNull()
    expect(optionsOf(actions).note).toBeNull()

    // 红先证：反事实「无理由被写成预设码」必抛
    expect(() => expect(optionsOf(actions).reasonCode).toBe('direction_drift')).toThrow()
  })
})

describe('f39：单终止按钮（activity-scoped，无 node/subtree 选择）', () => {
  it('T2：单弹层内恰一个 `[data-terminate-entry]`、零 `[data-terminate-scope]`；文案含「及其下级」', () => {
    const actions = makeActions()
    renderPanel(actions)
    openModal('w1')

    expect(qa('[data-terminate-entry]').length, '单弹层恰一个终止入口').toBe(1)
    expect(qa('[data-terminate-scope]').length, '不得有 node/subtree 选择控件').toBe(0)
    expect(q('[data-terminate-modal]')?.textContent, '文案表达「该节点及其下级」').toContain('及其下级')
    expect(q('[data-terminate-preview]')?.textContent).toContain('仍在运行的下级')

    // 红先证：反事实「仍存在 scope 控件」必抛
    expect(() => expect(qa('[data-terminate-scope]').length).toBe(2)).toThrow()
  })

  it('提交恒为 activity-scoped subtree；默认预览不虚报 N', async () => {
    const actions = makeActions()
    renderPanel(actions)
    openModal('w1')

    const preview = q('[data-terminate-preview]')
    expect(preview, '自检：后果预览锚点命中 > 0').not.toBeNull()
    expect(preview?.textContent).toBe('将终止该节点及其仍在运行的下级')

    submit()
    await waitFor(() => expect(actions.terminateNode).toHaveBeenCalledTimes(1))
    expect(actions.terminateNode.mock.calls[0][1]).toBe('subtree')

    // 红先证：反事实「走 node」必抛
    expect(() => expect(actions.terminateNode.mock.calls[0][1]).toBe('node')).toThrow()
  })

  it('子树活动注入：活动时确认可用 + 运行下级计数；切静默后确认禁用', () => {
    const actions = makeActions()
    const active: SubtreeActivity = {
      sessionId: 'w1',
      active: true,
      runningRuns: [{ sessionId: 'w1a', runId: 'run:w1a:1', state: 'running' }],
      runningSessionIds: ['w1a'],
      activityUnknown: false,
      source: 'cherry_projection',
      observedAt: '2026-10-24T00:00:00.000Z'
    }
    const silent: SubtreeActivity = {
      sessionId: 'w1',
      active: false,
      runningRuns: [],
      runningSessionIds: [],
      activityUnknown: false,
      source: 'cherry_projection',
      observedAt: '2026-10-24T00:00:00.000Z'
    }
    const view = renderPanel(actions, (id) => (id === 'w1' ? active : undefined))
    openModal('w1')
    expect(q('[data-terminate-preview]')?.textContent).toBe('将终止该节点及 1 个仍在运行的下级')
    const confirm = q('[data-terminate-confirm]') as HTMLButtonElement
    expect(confirm.disabled, '子树活跃 ⇒ 可终止').toBe(false)

    // 同一弹层内重渲染为全静默：确认必须禁用（不依赖节点自身 run 态）。
    view.rerender(
      <ClusterTreePanel
        vm={view.vm}
        layout={view.layout}
        actions={actions as unknown as ClusterTreeActions}
        subtreeActivityOf={(id) => (id === 'w1' ? silent : undefined)}
      />
    )
    const silentConfirm = q('[data-terminate-confirm]') as HTMLButtonElement
    expect(silentConfirm.disabled, '全静默 ⇒ 确认禁用').toBe(true)
    expect(q('[data-terminate-hint="all-silent"]'), '全静默提示可见').not.toBeNull()
    expect(actions.terminateNode).not.toHaveBeenCalled()

    // 红先证：反事实「全静默仍可确认」必抛
    expect(() => expect(silentConfirm.disabled).toBe(false)).toThrow()
  })
})

describe('R5-04 / R5-07：沙色终止面 + 非运行节点置灰', () => {
  it('R5-04：弹层沙色（非黑底）、确认按钮保持红色', () => {
    renderPanel(makeActions())
    openModal('w1')
    const modal = q('[data-terminate-modal]') as HTMLElement
    const modalBg = getComputedStyle(modal).backgroundColor
    expect(modalBg, '沙色/纸色同构（G4 stageSolid）').toBe('rgb(237, 228, 212)')
    // 红先证：反事实「仍是旧黑底」必抛
    expect(() => expect(modalBg).toBe('rgb(20, 20, 22)')).toThrow()

    const confirmBg = getComputedStyle(q('[data-terminate-confirm]') as HTMLElement).backgroundColor
    expect(confirmBg, '确认按钮保留红色语义').toBe('rgb(180, 69, 59)')
  })

  it('R5-07：运行中节点可终止；已完成节点（卡片 + 行视图）置灰且点击零弹层', async () => {
    const actions = makeActions()
    renderPanel(actions)

    const running = terminateAction('w1')
    expect(running, '自检：运行中节点终止入口命中 > 0').not.toBeNull()
    expect(running?.disabled, 'running 可终止').toBe(false)

    fireEvent.click(q('[data-cluster-node="w4"]') as HTMLElement)
    await waitFor(() => expect(q('[data-cluster-card="w4"]'), '自检：卡片已打开').not.toBeNull())
    const cardButton = q('[data-cluster-card="w4"] [data-cluster-action="terminate"]') as HTMLButtonElement
    expect(cardButton, '自检：卡片终止入口命中 > 0').not.toBeNull()
    expect(cardButton.disabled, 'succeeded 非运行态 ⇒ 卡片置灰（R5-07）').toBe(true)
    fireEvent.click(cardButton)
    expect(q('[data-cluster-confirm="w4"]'), '禁用态点击不得打开弹层').toBeNull()
    expect(actions.terminateNode).not.toHaveBeenCalled()

    // 行视图（大 N 回退 / 收纳行）同源判定（先卸载面板，避免同 id 锚点歧义）。
    cleanup()
    const vm = makeVm()
    render(<ClusterTreeNode node={vm.nodes.w4} actions={actions as unknown as ClusterTreeActions} />)
    const rowButton = q(
      '[data-cluster-node="w4"] [data-cluster-action="terminate"][data-cluster-action-target="w4"]'
    ) as HTMLButtonElement
    expect(rowButton, '自检：行视图已完成节点终止入口命中 > 0（禁用态）').not.toBeNull()
    expect(rowButton.disabled, '行视图同样置灰').toBe(true)

    // 红先证：反事实「已完成节点仍可终止」必抛
    expect(() => expect(cardButton.disabled).toBe(false)).toThrow()
  })
})

describe('R2-3：回执抽屉（同一 record 投影）', () => {
  it('record 存在 ⇒ data-receipt 可见；frameId/actor/state/cause/confirmedAt 与证据条数正确', async () => {
    const record = makeRecord({ note: '计划变更', reasonCode: 'human_withdrawal' })
    // f39 2.0.0：15 基础字段 + run 级字段；不再断言「恰好 15」。
    expect(record.affectedRuns?.length, '自检：run 级受影响集合非空').toBe(2)
    const actions = makeActions(makeResult(record))
    renderPanel(actions)
    openModal('w1')
    choosePreset('human_withdrawal')
    submit()

    await waitFor(() => expect(q('[data-receipt]')).not.toBeNull())
    expect(q('[data-receipt-kind="task_terminated"]'), '自检：回执类型锚点命中 > 0').not.toBeNull()
    expect(q('[data-terminal-record]')?.getAttribute('data-frame-id')).toBe('trm_r2r3_0001')

    expect(q('[data-receipt-field="frameId"]')?.textContent).toBe('trm_r2r3_0001')
    expect(q('[data-receipt-field="actor"]')?.textContent).toBe('human')
    expect(q('[data-receipt-field="state"]')?.textContent).toBe('cancelled')
    expect(q('[data-receipt-field="cause"]')?.textContent).toBe('human_terminated')
    expect(q('[data-receipt-field="confirmedAt"]')?.textContent).toBe('2026-10-24T00:00:01.000Z')
    expect(q('[data-receipt-field="scope"]')?.textContent).toBe('subtree')
    expect(q('[data-receipt-field="note"]')?.textContent).toBe('计划变更')
    // f39：affected 含 target 的计数语义（去重 + run 数 + 含目标）。
    expect(q('[data-receipt-affected-count]')?.getAttribute('data-receipt-affected-count')).toBe('2')
    expect(q('[data-receipt-affected-run-count]')?.getAttribute('data-receipt-affected-run-count')).toBe('2')
    expect(
      q('[data-receipt-affected-includes-target]')?.getAttribute('data-receipt-affected-includes-target')
    ).toBe('true')

    const evidence = qa('[data-receipt-evidence] [data-evidence-source]')
    expect(evidence.length, '证据条数 = record.evidence.length').toBe(2)
    expect(new Set(evidence.map((item) => item.getAttribute('data-evidence-source'))).size).toBe(2)
    expect(q('[data-receipt-badge="user-messages"]')?.textContent).toContain('user_messages_added: 0')

    // 入口按钮在终止成功后出现
    expect(q('[data-receipt-open]'), '回执入口按钮（data-receipt-open）').not.toBeNull()
    // 零父投递：回执面不得出现父留言输入
    expect(qa('[data-cluster-message-input]').length).toBe(0)

    // 红先证：反事实「证据条数 = 1」必抛
    expect(() => expect(evidence.length).toBe(1)).toThrow()
  })

  it('R6: malformed record missing evidence/tags/affected must not crash receipt', async () => {
    const malformed = {
      ...makeRecord(),
      evidence: undefined,
      tags: undefined,
      affected: undefined
    } as unknown as TerminalRecord
    const actions = makeActions(makeResult(malformed))
    renderPanel(actions)
    openModal('w1')
    choosePreset('human_withdrawal')
    submit()

    await waitFor(() => expect(q('[data-receipt]')).not.toBeNull())
    expect(q('[data-receipt-field="tags"]')?.textContent).toBe('[]')
    expect(q('[data-receipt-field="affected"]')?.textContent).toBe('[]')
    expect(qa('[data-receipt-evidence] [data-evidence-source]').length).toBe(0)
    expect(() => expect(qa('[data-receipt-evidence] [data-evidence-source]').length).toBe(1)).toThrow()
  })

  it('R5-12：回执 portal 到 body、紧凑不遮挡、显示人类可读理由，X / Esc 可关闭', async () => {
    const record = makeRecord({ note: '方向调整，先停一下', reasonCode: 'direction_drift' })
    const actions = makeActions(makeResult(record))
    renderPanel(actions)
    openModal('w1')
    submit()

    await waitFor(() => expect(q('[data-receipt]')).not.toBeNull())
    const receipt = q('[data-receipt]') as HTMLElement
    const portal = receipt.closest('[data-receipt-portal]') as HTMLElement | null
    expect(portal, '自检：回执 portal 命中 > 0').not.toBeNull()
    expect(portal?.parentElement, '回执 portal 挂在 body 下（不受 stage 裁剪）').toBe(document.body)
    expect(receipt.closest('[data-cluster-iso-stage]'), '回执不得位于 stage 子树').toBeNull()

    expect(q('[data-receipt-reason="direction_drift"]')?.textContent, '回执显示人类可读理由').toContain('方向不对')
    expect(q('[data-receipt-reason="direction_drift"]')?.textContent).toContain('方向调整，先停一下')
    expect(q('[data-receipt-field="reasonCode"]')?.textContent, '契约码仍可见').toBe('direction_drift')

    const rect = receipt.getBoundingClientRect()
    expect(rect.width, '自检：回执有实际宽度').toBeGreaterThan(0)
    expect(rect.width, '紧凑宽度 <= 320').toBeLessThanOrEqual(320)
    expect(rect.right, '不超出视口右侧').toBeLessThanOrEqual(window.innerWidth)
    expect(rect.bottom, '不超出视口底部').toBeLessThanOrEqual(window.innerHeight)
    expect(rect.height, '高度受限（不巨大遮挡）').toBeLessThanOrEqual(window.innerHeight * 0.6)

    // X 关闭（卡片保留）
    fireEvent.click(q('[data-receipt-close-x]') as HTMLElement)
    await waitFor(() => expect(q('[data-receipt]')).toBeNull())
    expect(q('[data-cluster-card="w1"]'), 'X 只关回执，卡片保留').not.toBeNull()

    // 重新打开后用 Esc 关闭
    fireEvent.click(q('[data-receipt-open]') as HTMLElement)
    await waitFor(() => expect(q('[data-receipt]')).not.toBeNull())
    fireEvent.keyDown(document, { key: 'Escape' })
    await waitFor(() => expect(q('[data-receipt]')).toBeNull())
    expect(q('[data-cluster-card="w1"]'), 'Esc 只关回执，卡片保留').not.toBeNull()

    // 红先证：反事实「回执仍是旧 320 黑底内联卡」——portal 断言必抛
    expect(() => expect(receipt.closest('[data-cluster-iso-stage]')).not.toBeNull()).toThrow()
  })

  it('record 缺失 ⇒ unknown（不显示已终止字段、不伪造终态）', async () => {
    const actions = makeActions({ ok: true, state: 'cancelled', scope: 'subtree', record: null })
    renderPanel(actions)
    openModal('w1')
    submit()

    await waitFor(() => expect(q('[data-record-absent-unknown]')).not.toBeNull())
    expect(q('[data-record-absent-unknown]')?.textContent).toBe('unknown')
    expect(q('[data-terminal-record-state]')?.getAttribute('data-terminal-record-state')).toBe('unknown')
    expect(qa('[data-receipt-field]').length, 'record 缺失不得显示 frameId/actor 等已终止字段').toBe(0)
    expect(q('[data-receipt-kind="task_terminated"]'), '不得伪造 task_terminated 回执').toBeNull()
    expect(document.body.textContent).not.toContain('human_aborted')
    expect(qa('[data-cluster-message-input]').length).toBe(0)
    expect(actions.terminateNode).toHaveBeenCalledTimes(1)
    // 动作面无父留言键（M13 退役）
    expect('sendParentMessage' in actions).toBe(false)

    // 红先证：反事实「缺失 record 仍显示已终止 state」必抛
    expect(() => expect(q('[data-receipt-field="state"]')?.textContent).toBe('cancelled')).toThrow()
  })
})

describe('R2-3：只读 / 终态禁用（零 IPC）', () => {
  it('已终止节点（terminated）终止入口 disabled，点击不开弹层、零 IPC', () => {
    const actions = makeActions()
    renderPanel(actions)
    const button = terminateAction('w2')
    expect(button, '自检：w2 终止入口锚点命中 > 0').not.toBeNull()
    expect(button?.disabled, '已终止节点不可再次终止（终态不可逆）').toBe(true)
    fireEvent.click(button as HTMLButtonElement)
    expect(q('[data-cluster-confirm="w2"]'), '点击不打开弹层').toBeNull()
    expect(actions.terminateNode).not.toHaveBeenCalled()
    // 红先证：反事实「已终止节点仍可点击开弹层」必抛
    expect(() => expect(q('[data-cluster-confirm="w2"]')).not.toBeNull()).toThrow()
  })

  it('仲裁接管（arbitrating）终止入口 disabled，点击零 IPC', () => {
    const actions = makeActions()
    renderPanel(actions)
    const button = terminateAction('w3')
    expect(button, '自检：w3 终止入口锚点命中 > 0').not.toBeNull()
    expect(button?.disabled).toBe(true)
    fireEvent.click(button as HTMLButtonElement)
    expect(q('[data-cluster-confirm="w3"]')).toBeNull()
    expect(actions.terminateNode).not.toHaveBeenCalled()
  })

  it('无 actions ⇒ 无终止入口（零 IPC；archive-level readOnly = R3/R4 集成，当前不可判定）', () => {
    const vm = makeVm()
    const layout = layoutClusterTree(vm)
    render(<ClusterTreePanel vm={vm} layout={layout} />)
    expect(document.querySelectorAll('[data-cluster-node]').length, '自检：树节点确实渲染').toBeGreaterThan(0)
    expect(qa('[data-cluster-action="terminate"]').length).toBe(0)
    expect(qa('[data-cluster-confirm]').length).toBe(0)
  })
})

describe('R2-3：零父投递（全树）', () => {
  it('打开并提交终止后：无父留言输入 / terminateNode 1 次 / 动作面无 sendParentMessage', async () => {
    const actions = makeActions()
    renderPanel(actions)
    expect(qa('[data-cluster-message-input]').length, '初始树不得有父留言输入').toBe(0)
    openModal('w1')
    expect(qa('[data-cluster-message-input]').length, '弹层内不得有父留言输入').toBe(0)
    submit()

    await waitFor(() => expect(actions.terminateNode).toHaveBeenCalledTimes(1))
    expect(qa('[data-cluster-message-input]').length, '终止后不得出现父留言输入').toBe(0)
    expect('sendParentMessage' in actions).toBe(false)
    expect(Object.keys(actions)).toEqual(['terminateNode'])

    // 红先证：反事实「动作面仍含 sendParentMessage」必抛
    expect(() => expect('sendParentMessage' in actions).toBe(true)).toThrow()
  })
})

describe('R2-3：错误 fail-loud（弹层保留、可重试、幂等键复用）', () => {
  it('rejection ⇒ data-terminate-error（role=alert）可见、弹层保留、无自动第二次 IPC', async () => {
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
    expect(q('[data-cluster-confirm="w1"]'), '失败后弹层保留（可重试）').not.toBeNull()
    expect(actions.terminateNode, '失败不自动重发 IPC').toHaveBeenCalledTimes(1)
    expect(q('[data-receipt]'), '失败不得显示回执').toBeNull()

    // 手动重试：同一幂等键（重试/双击复用同一个）
    submit()
    await waitFor(() => expect(actions.terminateNode).toHaveBeenCalledTimes(2))
    expect(optionsOf(actions, 0).idempotencyKey).toBe(optionsOf(actions, 1).idempotencyKey)
  })

  it('ok=false（未确证）⇒ 错误可见、弹层保留、不显示已终止', async () => {
    const actions = makeActions({ ok: false, state: 'unknown', scope: 'subtree', record: null })
    renderPanel(actions)
    openModal('w1')
    submit()

    await waitFor(() => expect(q('[data-terminate-error]')).not.toBeNull())
    expect(q('[data-terminate-error]')?.textContent).toContain('未确证')
    expect(q('[data-cluster-confirm="w1"]')).not.toBeNull()
    expect(q('[data-receipt]')).toBeNull()
    expect(actions.terminateNode).toHaveBeenCalledTimes(1)
  })
})

describe('R2-3：fallback 行视图（ClusterTreeNode）同源单步', () => {
  it('行视图复用同一控制器：无父留言输入、单步提交、回执可见', async () => {
    const actions = makeActions()
    const vm = makeVm()
    render(<ClusterTreeNode node={vm.nodes.w1} actions={actions as unknown as ClusterTreeActions} />)

    const action = terminateAction('w1')
    expect(action, '自检：行视图终止入口锚点命中 > 0').not.toBeNull()
    fireEvent.click(action as HTMLButtonElement)
    expect(q('[data-cluster-confirm="w1"]'), '自检：行视图弹层锚点命中 > 0').not.toBeNull()
    expect(qa('[data-cluster-message-input]').length).toBe(0)

    choosePreset('direction_drift')
    submit()
    await waitFor(() => expect(actions.terminateNode).toHaveBeenCalledTimes(1))
    expect(optionsOf(actions).reasonCode).toBe('direction_drift')
    await waitFor(() => expect(q('[data-receipt]')).not.toBeNull())
    expect(q('[data-receipt-field="frameId"]')?.textContent).toBe('trm_r2r3_0001')
  })

  it('大 N 走 Panel fallback 时：行视图单按钮 / 无 scope 控件 / 仍表达「及其下级」', () => {
    const children = Array.from({ length: 161 }, (_, i) => ({
      id: `child-${i}`,
      parentId: i === 0 ? 'root' : 'root',
      displayName: `child ${i}`
    }))
    const nodes = [...children, { id: 'child-0-1', parentId: 'child-0', displayName: 'child 0-1' }]
    const vm = buildClusterTree({ rootId: 'root', nodes, stateOf: () => 'running' })
    const layout = layoutClusterTree(vm)
    const actions = makeActions()
    render(<ClusterTreePanel vm={vm} layout={layout} actions={actions as unknown as ClusterTreeActions} />)

    expect(q('[data-cluster-iso="fallback-large"]'), '自检：确实走大 N 行视图回退').not.toBeNull()
    expect(q('[data-cluster-viewport]'), '自检：行窗口已渲染').not.toBeNull()

    const action = q('[data-cluster-action="terminate"][data-cluster-action-target="child-0"]') as HTMLButtonElement
    expect(action, '自检：行视图 child-0 终止入口命中 > 0').not.toBeNull()
    fireEvent.click(action)
    expect(q('[data-cluster-confirm="child-0"]'), '自检：行视图弹层锚点命中 > 0').not.toBeNull()
    expect(qa('[data-terminate-entry]').length, '行视图同样单入口').toBe(1)
    expect(qa('[data-terminate-scope]').length, '行视图无 scope 控件').toBe(0)
    expect(q('[data-terminate-preview]')?.textContent).toContain('仍在运行的下级')
    expect(q('[data-terminate-preview]')?.textContent).toContain('及其')
    expect(() => expect(q('[data-terminate-scope="subtree"]')).not.toBeNull()).toThrow()
  })
})
