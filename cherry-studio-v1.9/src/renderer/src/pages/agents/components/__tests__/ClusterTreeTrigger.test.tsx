/**
 * f27 WP-C —— 集群树入口按钮 + 呼吸态 + 面板外壳（通道 A · renderer-browser 真实 Chromium）。
 *
 * 变更档：.trae/documents/20261020_模块0_f27WP-C入口呼吸态与面板外壳.md
 * 契约（C2，topology §6.1）：
 *   `ClusterTreeTrigger({ active, open, onToggle })`
 *   `ClusterTreePanel({ vm, layout, actions, onNavigate })`
 *
 * 判据（F5）：
 * - 未激活 → 灰占位且不呼吸（`data-cluster-tree-trigger="idle"` + 无 `[data-subagent-running]`）；
 * - 集群活跃（over-threshold）→ 呼吸态（`data-cluster-tree-trigger="active"` + RunningPulse 在场）；
 * - 点击 → 开关面板；阈值边界（running = threshold-1 / threshold）区分力。
 *
 * 红先证：本文件先于实现落盘（模块缺席 ⇒ collect 期失败 = RED），实现后 GREEN。
 * mock 纪律（AGENTS.md §4.8）：vi.mock 一律用 `@renderer/...` alias；上游数据源 mock
 * 导出面按被测文件实际导入补齐；真实 A（clusterTree）与状态机（subagentState）不 mock——
 * 呼吸判定必须走真实 `clusterActivity`。
 */
import { act, cleanup, fireEvent, render, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import {
  buildClusterTree,
  clusterActivity,
  layoutClusterTree,
  type ClusterStats,
  type ClusterTreeLayout,
  type ClusterTreeVM
} from '@renderer/services/subagent/clusterTree'
import type { DelegatedSessionItem } from '@renderer/hooks/agents/useDelegatedSessions'
import type { SubagentState } from '@renderer/services/subagent/subagentState'
import { subagentStateRegistry } from '@renderer/services/subagent/subagentState'
import {
  clearTerminalFacts,
  noteRunStartEvidence,
  rememberTerminalFact,
  terminalFactOf
} from '@renderer/services/subagent/terminalFacts'
import type { SubagentMessageBlock } from '@renderer/types/newMessage'
import { MessageBlockStatus, MessageBlockType } from '@renderer/types/newMessage'

import type { ClusterTerminalFacts } from '@renderer/pages/agents/hooks/useClusterTerminalFacts'
import {
  clearSubagentStopIntent,
  markSubagentStopIntents,
  resetSubagentStopIntents,
  useSubagentStopIntent
} from '@renderer/store/subagentStopIntent'

import ClusterTreePanel from '../ClusterTreePanel'
import { buildHostClusterTree, rootStateOf } from '../ClusterTreeTrigger'

const runtimeState = vi.hoisted(() => ({
  activeAgentId: 'agent-1' as string | null,
  activeSessionIdMap: { 'agent-1': 'root-1' } as Record<string, string>
}))

const delegatedState = vi.hoisted(() => ({
  entries: [] as unknown[]
}))

const actionMocks = vi.hoisted(() => ({
  terminateNode: vi.fn(),
  sendParentMessage: vi.fn()
}))

const eventMocks = vi.hoisted(() => ({ emit: vi.fn() }))

// R3-1 接线：根输入 id 由真实 hook 提供；测试以受控值驱动「注入 / 未注入」两态。
const rootInputState = vi.hoisted(() => ({ id: null as string | null }))

vi.mock('@renderer/hooks/useRuntime', () => ({
  useRuntime: () => ({ chat: runtimeState }),
  modelGenerating: () => Promise.resolve()
}))

vi.mock('@renderer/hooks/agents/useRootInputId', () => ({
  useRootInputId: () => rootInputState.id
}))

vi.mock('@renderer/hooks/agents/useDelegatedSessions', () => ({
  useDelegatedSessions: () => ({ delegatedSessions: delegatedState.entries, reload: async () => undefined }),
  mergeDelegatedSessions: () => []
}))

vi.mock('@renderer/pages/agents/hooks/useClusterTreeActions', () => ({
  useClusterTreeActions: () => actionMocks
}))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT' },
  EventEmitter: { emit: eventMocks.emit, on: () => () => undefined }
}))

const ROOT = 'root-1'

const entry = (id: string, name: string, parentSessionId = ROOT) => ({
  key: id,
  childSessionId: id,
  origin: 'db' as const,
  displayName: name,
  child: {
    id,
    name,
    parent_session_id: parentSessionId,
    source: 'delegation'
  },
  block: null,
  unattributed: false
})

const makeVm = (): ClusterTreeVM =>
  buildClusterTree({
    rootId: ROOT,
    nodes: [entry('c1', '子代理一'), entry('c2', '子代理二')].map((e) => ({
      id: e.childSessionId,
      parentId: e.child.parent_session_id,
      displayName: e.displayName,
      identity: e.child
    })),
    stateOf: (id) => subagentStateRegistry.project(id).state
  })

const makeLayout = (vm: ClusterTreeVM): ClusterTreeLayout => layoutClusterTree(vm)

const ZERO_STATS: ClusterStats = {
  total: 0,
  running: 0,
  blocked: 0,
  requested: 0,
  completed: 0,
  terminated: 0,
  unknown: 0
}

const load = () => import('../ClusterTreeTrigger')

beforeEach(async () => {
  // O9（F02-DEEP3）：面板 open 态持久化在 sessionStorage，跨用例不清会让下一次点击变「关闭」。
  ;(await load()).resetClusterPanelOpen()
  runtimeState.activeAgentId = 'agent-1'
  runtimeState.activeSessionIdMap = { 'agent-1': ROOT }
  delegatedState.entries = [entry('c1', '子代理一'), entry('c2', '子代理二')]
  actionMocks.terminateNode.mockReset().mockResolvedValue({ ok: true, state: 'cancelled', scope: 'node' })
  actionMocks.sendParentMessage.mockReset().mockResolvedValue({ delivered: false, reason: 'empty' })
  eventMocks.emit.mockReset()
  rootInputState.id = null
  delete document.body.dataset.fs
  subagentStateRegistry.clear()
})

afterEach(() => {
  cleanup()
  delete document.body.dataset.fs
  subagentStateRegistry.clear()
})

const applyRunning = (id: string) => {
  subagentStateRegistry.apply(id, 'spawning')
  subagentStateRegistry.apply(id, 'running')
}

describe('f27 WP-C 入口按钮 + 呼吸态（browser）', () => {
  it('探测格：无入口的改前形态 → 触发器锚点零命中（判据区分力）', () => {
    const PreChangeNavbarStub = () => <div data-eureka="navbar-right-stub">update / search</div>
    const { container } = render(<PreChangeNavbarStub />)
    // 器械自检：stub 自身锚点在场（否则零命中无意义）
    expect(container.querySelectorAll('[data-eureka="navbar-right-stub"]').length).toBeGreaterThan(0)
    expect(document.querySelector('[data-cluster-tree-trigger]')).toBeNull()
  })

  it('GREEN：未激活 → 灰占位且不呼吸（idle + 无 RunningPulse）', async () => {
    const { ClusterTreeTrigger } = await load()
    const { container } = render(<ClusterTreeTrigger active={false} open={false} onToggle={() => undefined} />)
    const trigger = container.querySelector('[data-cluster-tree-trigger]') as HTMLElement
    // 器械自检：触发器锚点在场
    expect(trigger).not.toBeNull()
    expect(trigger.getAttribute('data-cluster-tree-trigger')).toBe('idle')
    expect(trigger.getAttribute('data-cluster-tree-open')).toBe('false')
    expect(container.querySelector('[data-subagent-running]')).toBeNull()
    expect(container.querySelector('[data-cluster-tree-idle="true"]')).not.toBeNull()
  })

  it('GREEN：活跃 → 呼吸态（active + RunningPulse 在场）', async () => {
    const { ClusterTreeTrigger } = await load()
    const { container } = render(<ClusterTreeTrigger active open={false} onToggle={() => undefined} />)
    const trigger = container.querySelector('[data-cluster-tree-trigger]') as HTMLElement
    expect(trigger.getAttribute('data-cluster-tree-trigger')).toBe('active')
    expect(container.querySelector('[data-subagent-running="true"]')).not.toBeNull()
    expect(container.querySelector('[data-cluster-tree-idle]')).toBeNull()
  })

  it('GREEN：点击触发 onToggle；open 映射 aria-expanded / data-attr', async () => {
    const { ClusterTreeTrigger } = await load()
    const onToggle = vi.fn()
    const { container, rerender } = render(<ClusterTreeTrigger active={false} open={false} onToggle={onToggle} />)
    fireEvent.click(container.querySelector('[data-cluster-tree-trigger]')!)
    expect(onToggle).toHaveBeenCalledTimes(1)
    rerender(<ClusterTreeTrigger active={false} open onToggle={onToggle} />)
    const trigger = container.querySelector('[data-cluster-tree-trigger]') as HTMLElement
    expect(trigger.getAttribute('data-cluster-tree-open')).toBe('true')
    expect(trigger.getAttribute('aria-expanded')).toBe('true')
  })

  it('GREEN：阈值边界（A 判定）——running=threshold-1 为 idle，running=threshold 为 active', async () => {
    const { ClusterTreeTrigger } = await load()
    // 器械自检：clusterActivity 在边界两侧确有区分力（非恒真判据）
    expect(clusterActivity({ ...ZERO_STATS, running: 1 }, 2)).toMatchObject({ active: false, running: 1, threshold: 2 })
    expect(clusterActivity({ ...ZERO_STATS, running: 2 }, 2)).toMatchObject({ active: true, running: 2, threshold: 2 })

    const below = render(
      <ClusterTreeTrigger active={clusterActivity({ ...ZERO_STATS, running: 1 }, 2).active} open={false} onToggle={() => undefined} />
    )
    expect(below.container.querySelector('[data-subagent-running]')).toBeNull()
    cleanup()
    const at = render(
      <ClusterTreeTrigger active={clusterActivity({ ...ZERO_STATS, running: 2 }, 2).active} open={false} onToggle={() => undefined} />
    )
    expect(at.container.querySelector('[data-subagent-running="true"]')).not.toBeNull()
  })
})

describe('f27 WP-C 面板外壳（C2 props）', () => {
  it('GREEN：默认占位（WP-B 未落地）——外壳挂载并显式标注 pending', async () => {
    const { ClusterTreePanelShell } = await load()
    const vm = makeVm()
    const { container } = render(
      <ClusterTreePanelShell vm={vm} layout={makeLayout(vm)} actions={actionMocks} onNavigate={() => undefined} />
    )
    const shell = container.querySelector('[data-cluster-tree-panel="shell"]') as HTMLElement
    expect(shell).not.toBeNull()
    expect(container.querySelector('[data-cluster-tree-panel-placeholder="wp-b-pending"]')).not.toBeNull()
  })

  it('GREEN：注入 panelComponent → 收到 C2 四 props；onNavigate/onClose 透传', async () => {
    const { ClusterTreePanelShell } = await load()
    const vm = makeVm()
    const onNavigate = vi.fn()
    const onClose = vi.fn()
    const Probe = (props: { vm: ClusterTreeVM; layout: ClusterTreeLayout; onNavigate: (id: string) => void }) => (
      <button
        data-probe="panel"
        data-probe-root={props.vm.rootId}
        data-probe-rows={props.layout.nodes.length}
        onClick={() => props.onNavigate('c1')}
      />
    )
    const { container } = render(
      <ClusterTreePanelShell
        vm={vm}
        layout={makeLayout(vm)}
        actions={actionMocks}
        onNavigate={onNavigate}
        onClose={onClose}
        panelComponent={Probe}
      />
    )
    const probe = container.querySelector('[data-probe="panel"]') as HTMLElement
    // 器械自检：注入面板锚点在场
    expect(probe).not.toBeNull()
    expect(probe.getAttribute('data-probe-root')).toBe(ROOT)
    expect(Number(probe.getAttribute('data-probe-rows'))).toBeGreaterThan(0)
    fireEvent.click(probe)
    expect(onNavigate).toHaveBeenCalledWith('c1')
    fireEvent.click(container.querySelector('[data-cluster-tree-panel-close]')!)
    expect(onClose).toHaveBeenCalledTimes(1)
  })
})

describe('f27 WP-C 入口接线（Entry：真实 A + 真实状态机）', () => {
  it('GREEN：无运行子会话 → 灰；registry 进入 running → 呼吸（订阅驱动）', async () => {
    const { default: ClusterTreeEntry } = await load()
    const { container } = render(<ClusterTreeEntry />)
    const trigger = container.querySelector('[data-cluster-tree-trigger]') as HTMLElement
    // 器械自检：入口挂载
    expect(trigger).not.toBeNull()
    expect(trigger.getAttribute('data-cluster-tree-trigger')).toBe('idle')
    expect(document.querySelector('[data-subagent-running]')).toBeNull()

    act(() => {
      applyRunning('c1')
    })
    await waitFor(() => {
      expect(container.querySelector('[data-cluster-tree-trigger="active"]')).not.toBeNull()
    })
    expect(container.querySelector('[data-subagent-running="true"]')).not.toBeNull()
  })

  it('GREEN：点击 → 面板外壳开关；关闭按钮收起', async () => {
    const { default: ClusterTreeEntry } = await load()
    const { container } = render(<ClusterTreeEntry />)
    fireEvent.click(container.querySelector('[data-cluster-tree-trigger]')!)
    await waitFor(() => {
      expect(document.querySelector('[data-cluster-tree-panel="shell"]')).not.toBeNull()
    })
    // IS2 集成后：WP-B 面板已注入（外壳内为真实树面板，不再有 pending 占位）
    expect(document.querySelector('[data-cluster-tree-panel-placeholder="wp-b-pending"]')).toBeNull()
    expect(document.querySelector('[data-cluster-panel="true"]')).not.toBeNull()
    fireEvent.click(document.querySelector('[data-cluster-tree-panel-close]')!)
    await waitFor(() => {
      expect(document.querySelector('[data-cluster-tree-panel="shell"]')).toBeNull()
    })
    expect(container.querySelector('[data-cluster-tree-trigger]')?.getAttribute('data-cluster-tree-open')).toBe('false')
  })

  it('GREEN：阈值边界（Entry threshold=2）——1 个 running 仍 idle，2 个 running 转 active', async () => {
    const { default: ClusterTreeEntry } = await load()
    const { container } = render(<ClusterTreeEntry threshold={2} />)
    act(() => {
      applyRunning('c1')
    })
    await act(async () => {
      await Promise.resolve()
    })
    expect(container.querySelector('[data-cluster-tree-trigger="idle"]')).not.toBeNull()
    expect(container.querySelector('[data-subagent-running]')).toBeNull()

    act(() => {
      applyRunning('c2')
    })
    await waitFor(() => {
      expect(container.querySelector('[data-cluster-tree-trigger="active"]')).not.toBeNull()
    })
  })

  it('R5 round2 #3/#4: trigger breathing scoped to current session; tip carries counts', async () => {
    const { default: ClusterTreeEntry } = await load()
    const { container } = render(<ClusterTreeEntry />)

    act(() => {
      applyRunning('outsider-not-in-current-tree')
    })
    await act(async () => {
      await Promise.resolve()
    })
    const trigger = container.querySelector('[data-cluster-tree-trigger]') as HTMLElement
    expect(trigger.getAttribute('data-cluster-tree-trigger')).toBe('idle')
    expect(trigger.getAttribute('data-cluster-tree-breathing')).toBe('false')
    expect(container.querySelector('[data-subagent-running]')).toBeNull()
    expect(container.querySelector('[data-cluster-tree-tip]')?.textContent).toContain('2')
    expect(container.querySelector('[data-cluster-tree-tip]')?.textContent).toContain('0')

    expect(() => expect(trigger.getAttribute('data-cluster-tree-trigger')).toBe('active')).toThrow()
  })

  it('R5 UX：打开默认紧凑（不自动全屏）；关闭复位 data-fs 且焦点回入口按钮', async () => {
    const { default: ClusterTreeEntry } = await load()
    const { container } = render(<ClusterTreeEntry />)
    const trigger = container.querySelector('[data-cluster-tree-trigger]') as HTMLButtonElement
    expect(trigger, '自检：入口按钮命中 > 0').not.toBeNull()

    fireEvent.click(trigger)
    await waitFor(() => expect(document.querySelector('[data-cluster-tree-panel="shell"]')).not.toBeNull())
    expect(document.body.getAttribute('data-fs'), '打开面板不得自动全屏（默认 760 浮窗；fs 不得为 true）').not.toBe(
      'true'
    )
    expect(trigger.getAttribute('data-cluster-tree-open')).toBe('true')

    // 显式最大化 → 关闭必须复位（不把尺寸残留到下一次打开）
    fireEvent.click(document.querySelector('[data-cluster-fs-toggle]') as HTMLElement)
    await waitFor(() => expect(document.body.getAttribute('data-fs')).toBe('true'))
    fireEvent.click(document.querySelector('[data-cluster-tree-panel-close]') as HTMLElement)
    await waitFor(() => expect(document.querySelector('[data-cluster-tree-panel="shell"]')).toBeNull())
    expect(document.body.getAttribute('data-fs'), '关闭 = 复位全屏').toBe('false')
    await waitFor(() => expect(document.activeElement, '焦点归还入口按钮').toBe(trigger))

    // 红先证（反事实）：打开态若仍自动全屏，下面的断言必抛
    expect(() => expect(document.body.getAttribute('data-fs')).toBe('true')).toThrow()
  })

  it('R5 UX：归档 = 真 tab（当前/归档 aria-selected + Canvas 卸载 + 返回当前）', async () => {
    const { default: ClusterTreeEntry } = await load()
    const { container } = render(<ClusterTreeEntry />)
    fireEvent.click(container.querySelector('[data-cluster-tree-trigger]')!)
    await waitFor(() => expect(document.querySelector('[data-cluster-tree-panel="shell"]')).not.toBeNull())

    const currentBtn = document.querySelector('[data-scene-btn="current"]') as HTMLElement
    const archiveBtn = document.querySelector('[data-scene-btn="archive"]') as HTMLElement
    expect(currentBtn, '自检：当前 tab 命中 > 0').not.toBeNull()
    expect(archiveBtn, '自检：归档 tab 命中 > 0').not.toBeNull()
    expect(currentBtn.textContent?.trim()).toBe('当前')
    expect(archiveBtn.textContent?.trim()).toBe('归档')
    expect(currentBtn.getAttribute('aria-selected')).toBe('true')
    expect(archiveBtn.getAttribute('aria-selected')).toBe('false')
    expect(document.querySelector('[data-cluster-iso-stage]'), '自检：当前态画布在场').not.toBeNull()

    fireEvent.click(archiveBtn)
    await waitFor(() => expect(archiveBtn.getAttribute('aria-selected')).toBe('true'))
    expect(document.querySelector('[data-cluster-iso-stage]'), '归档态 Canvas 必须卸载').toBeNull()
    expect(document.querySelector('[data-cluster-archive-view]'), '归档同区域渲染').not.toBeNull()

    fireEvent.click(currentBtn)
    await waitFor(() => expect(document.querySelector('[data-cluster-iso-stage]')).not.toBeNull())
    expect(currentBtn.getAttribute('aria-selected')).toBe('true')
    expect(document.querySelector('[data-cluster-archive-view]')).toBeNull()

    // 红先证（反事实）：当前态画布在场 ⇒ 反断言「画布不存在」必抛
    expect(() => expect(document.querySelector('[data-cluster-iso-stage]')).toBeNull()).toThrow()
  })

  it('R3-1 接线：根输入 id 注入 → root_input；缺失 → unassigned（可判别）', async () => {
    const { default: ClusterTreeEntry } = await load()

    rootInputState.id = 'msg-root-9'
    const assignedRender = render(<ClusterTreeEntry />)
    fireEvent.click(assignedRender.container.querySelector('[data-cluster-tree-trigger]')!)
    await waitFor(() => {
      expect(document.querySelector('[data-cluster-tree-panel="shell"]')).not.toBeNull()
    })
    const assigned = document.querySelector('[data-cluster-tree-panel="shell"]') as HTMLElement
    expect(assigned.getAttribute('data-cluster-tree-origin-source')).toBe('root_input')
    // 反事实：注入态不得被读成 unassigned
    expect(() => expect(assigned.getAttribute('data-cluster-tree-origin-source')).toBe('unassigned')).toThrow()

    cleanup()
    // 同一用例内二次挂载：清掉上一段写入的 open 持久态，保证「点击 = 打开」语义（O9 持久化仅供 reload 恢复）。
    ;(await load()).resetClusterPanelOpen()
    rootInputState.id = null
    const unassignedRender = render(<ClusterTreeEntry />)
    fireEvent.click(unassignedRender.container.querySelector('[data-cluster-tree-trigger]')!)
    await waitFor(() => {
      expect(document.querySelector('[data-cluster-tree-panel="shell"]')).not.toBeNull()
    })
    const unassigned = document.querySelector('[data-cluster-tree-panel="shell"]') as HTMLElement
    expect(unassigned.getAttribute('data-cluster-tree-origin-source')).toBe('unassigned')
    // 反事实：未注入态不得被读成 root_input（禁止伪造）
    expect(() => expect(unassigned.getAttribute('data-cluster-tree-origin-source')).toBe('root_input')).toThrow()
  })

  it('R5 第二批 #14：卡片「跳转会话」后集群树面板立即收起（不伪造导航）', async () => {
    const { default: ClusterTreeEntry } = await load()
    const { container } = render(<ClusterTreeEntry />)
    fireEvent.click(container.querySelector('[data-cluster-tree-trigger]') as HTMLElement)
    await waitFor(() => expect(document.querySelector('[data-cluster-tree-panel="shell"]')).not.toBeNull())
    expect(container.querySelector('[data-cluster-tree-trigger]')?.getAttribute('data-cluster-tree-open')).toBe('true')

    const node = document.querySelector('[data-cluster-node="c1"]') as HTMLElement | null
    expect(node, '自检：子节点锚点命中 > 0（观测动作发生）').not.toBeNull()
    fireEvent.click(node as HTMLElement)
    await waitFor(() => expect(document.querySelector('[data-jump-session]')).not.toBeNull())

    const jump = document.querySelector('[data-jump-session]') as HTMLButtonElement
    expect(jump.disabled, '非只读子节点跳转可用').toBe(false)
    fireEvent.click(jump)

    await waitFor(() => expect(document.querySelector('[data-cluster-tree-panel="shell"]')).toBeNull())
    expect(container.querySelector('[data-cluster-tree-trigger]')?.getAttribute('data-cluster-tree-open')).toBe('false')
    expect(eventMocks.emit, '跳转仍走既有 NAVIGATE_SUBAGENT（不另造通路）').toHaveBeenCalled()
    const [eventName, payload] = eventMocks.emit.mock.calls[0]
    expect(eventName).toBe('NAVIGATE_SUBAGENT')
    expect((payload as { childSessionId?: string }).childSessionId).toBe('c1')

    // 红先证（反事实）：若面板未收起，本断言必抛
    expect(() => expect(document.querySelector('[data-cluster-tree-panel="shell"]')).not.toBeNull()).toThrow()
  })
})


describe('R8 E3 hostDetailOf：真实 decision vs 通用对账', () => {
  const withBlock = (id: string, decision: string | null) =>
    ({
      ...entry(id, id),
      block: { decision, task: `${id}-task`, ref: id } as never
    }) as never

  it('协调器通用对账 decision 不投影为真实汇报；真实 decision 保留且来源=block', async () => {
    const { hostDetailOf } = await load()
    const detailOf = hostDetailOf(
      [
        withBlock('generic-1', '核态对账：task 类子会话已收口（协调器观测）'),
        withBlock('real-1', '真实子→父投递正文')
      ] as never,
      {}
    )
    const generic = detailOf('generic-1')
    const real = detailOf('real-1')
    expect(generic?.decision, '通用对账不得作为汇报').toBeNull()
    expect(generic?.decisionSource).toBeUndefined()
    expect(real?.decision).toBe('真实子→父投递正文')
    expect(real?.decisionSource).toBe('block')

    // 红先证（反事实）：若通用对账被当作真实 block 汇报，本断言必抛
    expect(() => expect(generic?.decision).toBe('核态对账：task 类子会话已收口（协调器观测）')).toThrow()
  })

  it('无 fact 的块文本仍原样保留（真实/终止判定留给消费面）', async () => {
    const { hostDetailOf } = await load()
    const detailOf = hostDetailOf([withBlock('plain-1', '普通投递')] as never, {})
    expect(detailOf('plain-1')?.decision).toBe('普通投递')
    expect(detailOf('plain-1')?.decisionSource).toBe('block')
  })

  it('R8 P：真实 decision + 有效终止事实 ⇒ 仍保留真实汇报（终止信息独立展示）', async () => {
    const { hostDetailOf } = await load()
    const fact = {
      state: 'cancelled' as const,
      endedAt: '2026-10-25T15:28:00.000Z',
      reasonCode: 'human_note',
      note: '计划有变'
    }
    const detailOf = hostDetailOf([withBlock('real-fact', '上级实际收到的真实汇报')] as never, {
      'real-fact': fact
    })
    const detail = detailOf('real-fact')
    expect(detail?.decision, '真实汇报不得被终止事实抹掉').toBe('上级实际收到的真实汇报')
    expect(detail?.decisionSource, '来源仍是 block').toBe('block')
    expect(detail?.termination?.reason).toBe('计划有变')
    expect(() => expect(detail?.decision).toBeNull()).toThrow()
  })

  it('R8 P：终止回执与 fact 摘要文本不逐字相等时仍归 termination（不冒充 block 汇报）', async () => {
    const { hostDetailOf } = await load()
    const fact = {
      state: 'cancelled' as const,
      endedAt: '2026-10-25T15:28:00.000Z',
      reasonCode: 'human_note',
      note: '计划有变'
    }
    const detailOf = hostDetailOf(
      [withBlock('term-text', '人类终止（历史回执）\nreason_code = human_note')] as never,
      { 'term-text': fact }
    )
    const detail = detailOf('term-text')
    expect(detail?.decision, '终止回执不得当真实汇报').toBeNull()
    expect(detail?.decisionSource).toBe('termination')
    expect(() => expect(detail?.decisionSource).toBe('block')).toThrow()
  })

  it('R8 P：陈旧权威 decision + 有效终止事实 ⇒ 不投影为汇报', async () => {
    const { hostDetailOf } = await load()
    const fact = {
      state: 'cancelled' as const,
      endedAt: '2026-10-25T15:28:00.000Z',
      reasonCode: 'human_note',
      note: '计划有变'
    }
    const detailOf = hostDetailOf([withBlock('stale-fact', '权威状态戳：历史重放仍在运行，已恢复运行中')] as never, {
      'stale-fact': fact
    })
    expect(detailOf('stale-fact')?.decision).toBeNull()
    expect(detailOf('stale-fact')?.decisionSource).toBeUndefined()
  })

  it('R8 P：真实生产终止回执「人类终止（已取消）」不得标成 block（有/无 fact 两态）', async () => {
    const { hostDetailOf } = await load()
    const fact = {
      state: 'cancelled' as const,
      endedAt: '2026-10-25T15:28:00.000Z',
      reasonCode: 'human_note',
      note: '计划有变'
    }
    const withFact = hostDetailOf([withBlock('terminal-fact', '人类终止（已取消）')] as never, {
      'terminal-fact': fact
    })('terminal-fact')
    expect(withFact?.decision, '有 fact：由终止事实提供摘要').toBeNull()
    expect(withFact?.decisionSource).toBe('termination')

    const withoutFact = hostDetailOf([withBlock('terminal-text', '人类终止（已取消）')] as never, {})(
      'terminal-text'
    )
    expect(withoutFact?.decision, '无 fact：保留回执原文供 termination 展示').toBe('人类终止（已取消）')
    expect(withoutFact?.decisionSource).toBe('termination')
    expect(() => expect(withoutFact?.decisionSource).toBe('block')).toThrow()
  })

  it('R8 P：run 重激活状态文案不得投影为 block 汇报', async () => {
    const { hostDetailOf } = await load()
    const detail = hostDetailOf([
      withBlock('reactivated', 'run 重激活：同一子会话再次委派，运行中')
    ] as never, {})('reactivated')
    expect(detail?.decision).toBeNull()
    expect(detail?.decisionSource).toBeUndefined()
    expect(() => expect(detail?.decisionSource).toBe('block')).toThrow()
  })
})

// ============ R17-A2 叶 W6：root 终态 marker（产品可见终态标记） ============
//
// 缺陷（勘察，file:line）：旧 `rootStateOf(generating)` 只有 running/succeeded 两值，
// 根节点从不映射 `cancelled`/`failed`；`buildHostClusterTree` 也从不消费
// `terminalFacts[rootSessionId]`（主进程 root record → `eureka:cluster-terminal` 的有效投影）。
// 判据：K18（root stop 后 data-state ∈ {cancelled,failed} + 可见「停了」）、
// K19（子节点零污染）、旧 run fact 不压制新 run。
const R17A2_ROOT = 'root-r17a2'
const R17A2_CHILD = 'child-r17a2'

const r17a2Q = <T extends Element = HTMLElement>(selector: string): T | null =>
  document.querySelector(selector) as T | null
const r17a2Qa = (selector: string): Element[] => Array.from(document.querySelectorAll(selector))

/** 契约式调用：修复前 `rootStateOf` 只接受 1 参，多传第 2 参被忽略 ⇒ 红。 */
const rootStateWithTerminal = (terminal: SubagentState | null): SubagentState =>
  Reflect.apply(rootStateOf, undefined, [false, terminal]) as SubagentState

const r17a2ChildEntry = (): DelegatedSessionItem => ({
  key: R17A2_CHILD,
  childSessionId: R17A2_CHILD,
  origin: 'block',
  displayName: '工作包甲',
  child: null,
  block: {
    id: `blk-${R17A2_CHILD}`,
    messageId: 'msg-r17a2',
    type: MessageBlockType.SUBAGENT,
    createdAt: '2026-11-19T09:00:00.000',
    status: MessageBlockStatus.DONE,
    subagent: { name: '工作包甲', kind: 'task' },
    ref: 'R17A2:步1',
    task: '执行子任务',
    childSessionId: R17A2_CHILD,
    parentSessionId: R17A2_ROOT
  } as SubagentMessageBlock,
  unattributed: false
})

const r17a2Build = (overrides: {
  generating?: boolean
  rootTerminalState?: SubagentState | null
  childState?: SubagentState
}) =>
  buildHostClusterTree({
    rootSessionId: R17A2_ROOT,
    rootInputId: 'u-r17a2',
    delegatedSessions: [r17a2ChildEntry()],
    generating: overrides.generating ?? false,
    childActive: false,
    rootTerminalState: overrides.rootTerminalState ?? null,
    stateOfChild: () => overrides.childState ?? 'succeeded'
  } as Parameters<typeof buildHostClusterTree>[0] & {
    rootTerminalState?: SubagentState | null
  })

describe('R17-A2 K18 root 终态 marker：状态映射', () => {
  afterEach(() => {
    clearTerminalFacts()
  })

  it('rootStateOf：有当前 run 的有效终态 ⇒ 采用 cancelled/failed（旧实现恒 succeeded ⇒ RED）', () => {
    expect(
      rootStateWithTerminal('cancelled'),
      'root 终态 cancelled 未被 rootStateOf 映射（缺陷：rootStateOf 仅 generating 两值）'
    ).toBe('cancelled')
    expect(rootStateWithTerminal('failed'), 'root 终态 failed 未被 rootStateOf 映射').toBe('failed')
    // 无终态：保持原行为（running / succeeded）
    expect(rootStateWithTerminal(null)).toBe('succeeded')
    expect(Reflect.apply(rootStateOf, undefined, [true, null]) as SubagentState).toBe('running')
  })

  it('buildHostClusterTree：rootTerminalState=cancelled/failed ⇒ 根节点 state 采用终态（K18）', () => {
    const cancelled = r17a2Build({ rootTerminalState: 'cancelled' })
    expect(cancelled.nodes[R17A2_ROOT]?.state, '根节点未消费终端事实 ⇒ 仍 succeeded（缺陷）').toBe(
      'cancelled'
    )
    expect(cancelled.nodes[R17A2_ROOT]?.terminated, 'cancelled ⇒ 节点 terminated=true').toBe(true)

    const failed = r17a2Build({ rootTerminalState: 'failed' })
    expect(failed.nodes[R17A2_ROOT]?.state).toBe('failed')
    expect(failed.nodes[R17A2_ROOT]?.terminated).toBe(true)

    // 反事实：若根 marker 未生效（旧行为），以下断言必抛
    expect(() => expect(cancelled.nodes[R17A2_ROOT]?.state).toBe('succeeded')).toThrow()
  })

  it('K19 子节点零污染：根 marker 不影响子节点状态', () => {
    const before = r17a2Build({ childState: 'running' })
    const after = r17a2Build({ childState: 'running', rootTerminalState: 'cancelled' })
    expect(before.nodes[R17A2_CHILD]?.state, '自检：子节点存在且 running').toBe('running')
    expect(after.nodes[R17A2_CHILD]?.state, '根终态不得改写子节点状态').toBe('running')
    expect(after.nodes[R17A2_ROOT]?.state).toBe('cancelled')
    expect(after.nodes[R17A2_CHILD]?.terminated).toBe(false)
    // 反事实：若根 marker 污染子节点，本断言必抛
    expect(() => expect(after.nodes[R17A2_CHILD]?.state).toBe('cancelled')).toThrow()
  })

  it('无终态事实 ⇒ 原行为逐字保持（succeeded / running）', () => {
    expect(r17a2Build({ generating: false }).nodes[R17A2_ROOT]?.state).toBe('succeeded')
    expect(r17a2Build({ generating: true }).nodes[R17A2_ROOT]?.state).toBe('running')
  })

  it('旧 run 终态不压制新 run：根活跃时 rootTerminalStateFor=null；新回合起点作废旧 fact', async () => {
    const mod = (await load()) as unknown as {
      rootTerminalStateFor?: (
        facts: ClusterTerminalFacts,
        rootSessionId: string | null,
        rootRunActive: boolean
      ) => SubagentState | null
    }
    const rootTerminalStateFor = mod.rootTerminalStateFor
    expect(typeof rootTerminalStateFor, 'rootTerminalStateFor 未导出（门缺失）').toBe('function')
    const facts = {
      [R17A2_ROOT]: { state: 'cancelled', endedAt: '2026-11-19T09:05:00.000Z' }
    } as ClusterTerminalFacts
    expect(rootTerminalStateFor?.(facts, R17A2_ROOT, true), '根 run 活跃 ⇒ 旧 fact 不得压制').toBeNull()
    expect(rootTerminalStateFor?.(facts, R17A2_ROOT, false)).toBe('cancelled')
    expect(rootTerminalStateFor?.(facts, R17A2_CHILD, false), '非根键不得冒充根终态').toBeNull()
    expect(rootTerminalStateFor?.({}, R17A2_ROOT, false)).toBeNull()

    // 复用既有有效性门：新 run 起点严格晚于旧 fact endedAt ⇒ 旧 fact 失效（历史保留）
    rememberTerminalFact(R17A2_ROOT, {
      state: 'cancelled',
      endedAt: '2026-11-19T09:05:00.000Z',
      runStartedAt: '2026-11-19T09:00:00.000Z',
      runId: 'run-old'
    })
    expect(terminalFactOf(R17A2_ROOT), '自检：旧 fact 初始有效').toBeDefined()
    noteRunStartEvidence(R17A2_ROOT, Date.parse('2026-11-19T09:10:00.000Z'), 'root-turn')
    expect(terminalFactOf(R17A2_ROOT), '新 run 起点 ⇒ 旧 fact 不再压制新 run').toBeUndefined()
    // 反事实：若新 run 证据不生效，本断言必抛
    expect(() => expect(terminalFactOf(R17A2_ROOT)).toBeDefined()).toThrow()
  })
})

describe('R17-A2 K18 root 终态 marker：DOM 可见（data-state + 文案）', () => {
  afterEach(() => {
    clearTerminalFacts()
  })

  const renderShell = async (rootTerminalState: SubagentState | null) => {
    const { ClusterTreePanelShell } = await load()
    const vm = r17a2Build({ rootTerminalState })
    const actions = {
      terminateNode: async () => ({ ok: false, state: 'unknown' })
    } as unknown as Parameters<typeof ClusterTreePanelShell>[0]['actions']
    render(
      <ClusterTreePanelShell
        vm={vm}
        layout={layoutClusterTree(vm)}
        actions={actions}
        onNavigate={() => undefined}
        panelComponent={ClusterTreePanel}
        onClose={() => undefined}
      />
    )
    return vm
  }

  it('root cancelled ⇒ 根节点 data-state=cancelled 且可见「停了」', async () => {
    await renderShell('cancelled')

    // ---- 器械自检：观测动作确实发生（锚点命中 > 0，非恒真）----
    expect(r17a2Qa('[data-cluster-node]').length, '自检：树节点锚点命中 > 0').toBeGreaterThan(0)
    const rootEl = r17a2Q(`[data-cluster-node="${R17A2_ROOT}"]`)
    expect(rootEl, '自检：root 节点锚点命中').not.toBeNull()

    expect(rootEl?.getAttribute('data-state'), 'K18：root 节点 data-state').toBe('cancelled')
    const badge = r17a2Q('[data-cluster-root-terminal]')
    expect(badge, 'K18：root 终态可见标记缺失').not.toBeNull()
    expect(badge?.getAttribute('data-cluster-root-terminal')).toBe('cancelled')
    expect(badge?.textContent, 'K18：可见文案必须含「停了」').toContain('停了')

    // 红先证（反事实）：旧实现 root=succeeded 且无 badge，以下必抛
    expect(() => expect(rootEl?.getAttribute('data-state')).toBe('succeeded')).toThrow()
    expect(() => expect(r17a2Q('[data-cluster-root-terminal]')).toBeNull()).toThrow()
  })

  it('root failed ⇒ 根节点 data-state=failed 且可见「停了」', async () => {
    await renderShell('failed')
    expect(r17a2Qa('[data-cluster-node]').length).toBeGreaterThan(0)
    expect(r17a2Q(`[data-cluster-node="${R17A2_ROOT}"]`)?.getAttribute('data-state')).toBe('failed')
    expect(r17a2Q('[data-cluster-root-terminal]')?.getAttribute('data-cluster-root-terminal')).toBe(
      'failed'
    )
    expect(r17a2Q('[data-cluster-root-terminal]')?.textContent).toContain('停了')
  })

  it('无终态 ⇒ 根 succeeded 且无终态 badge（原行为不回归）', async () => {
    await renderShell(null)
    expect(r17a2Qa('[data-cluster-node]').length).toBeGreaterThan(0)
    expect(r17a2Q(`[data-cluster-node="${R17A2_ROOT}"]`)?.getAttribute('data-state')).toBe(
      'succeeded'
    )
    expect(r17a2Q('[data-cluster-root-terminal]')).toBeNull()
    expect(() => expect(r17a2Q('[data-cluster-root-terminal]')).not.toBeNull()).toThrow()
  })
})

/**
 * R17-BLOCK-PRE（2026-11-20）：停止点击的根态中间提交（通道 A · 真实 Chromium）。
 *
 * 缺陷（RED）：停止点击时 `setTopicLoading(false)` ⇒ `rootTurnActive=false`，
 * `rootStateOf(false, null)` 的缺省枝把根投影成 **succeeded**（该回合其实被取消），
 * 且该 vm 身份变化会穿过 `r13PanelPropsEqual`（stateKey 变）触发一次多余整面板提交。
 *
 * 修复（GREEN）：停止点击登记根「终止意图」；意图在场期间 vm 的 `generating` =
 * `rootTurnActive || rootStopIntent` ⇒ 根保持 running；终态事实仍压过它。
 */
describe('R17-BLOCK-PRE 根停止意图（running 而不是 succeeded 的中间态）', () => {
  const BP_ROOT = 'session_r17bp_root'

  const bpRootState = (
    rootTurnActive: boolean,
    rootStopIntent: boolean,
    terminal: 'cancelled' | 'failed' | null = null
  ): string =>
    (
      buildHostClusterTree({
        rootSessionId: BP_ROOT,
        rootInputId: null,
        delegatedSessions: [],
        generating: rootTurnActive || rootStopIntent,
        rootTerminalState: terminal,
        stateOfChild: () => 'unknown'
      }).nodes[BP_ROOT] as { state: string }
    ).state

  const BpProbe = ({ sid }: { sid: string | null }): React.JSX.Element => (
    <span data-bp-intent={String(useSubagentStopIntent(sid))} />
  )

  afterEach(() => {
    // 意图存储会通知订阅者；挂载中的探针需在 act 内更新，避免 act(...) 警告。
    act(() => resetSubagentStopIntents())
  })

  it('RED（既有语义）：loading=false 且无终态 ⇒ 根 = succeeded（中间态缺陷）', () => {
    expect(rootStateOf(false, null)).toBe('succeeded')
    expect(bpRootState(false, false)).toBe('succeeded')
  })

  it('GREEN：根终止意图在场 ⇒ 根保持 running；反事实断言 succeeded 必抛', () => {
    expect(bpRootState(false, true)).toBe('running')
    expect(() => expect(bpRootState(false, true)).toBe('succeeded')).toThrow()
  })

  it('GREEN：终态事实压过意图（cancelled / failed）', () => {
    expect(bpRootState(false, true, 'cancelled')).toBe('cancelled')
    expect(bpRootState(true, true, 'failed')).toBe('failed')
  })

  it('回归：无意图时语义不变（true ⇒ running；false ⇒ succeeded）', () => {
    expect(bpRootState(true, false)).toBe('running')
    expect(bpRootState(false, false)).toBe('succeeded')
  })

  it('器械自检：意图存储 → hook 真实订阅（mark ⇒ true，clear ⇒ false）', () => {
    const { container } = render(<BpProbe sid={BP_ROOT} />)
    const anchor = (): string | null =>
      container.querySelector('[data-bp-intent]')?.getAttribute('data-bp-intent') ?? null
    expect(anchor(), '自检：探针组件已渲染').toBe('false')
    act(() => markSubagentStopIntents([BP_ROOT]))
    expect(anchor()).toBe('true')
    act(() => clearSubagentStopIntent(BP_ROOT))
    expect(anchor()).toBe('false')
  })
})

// ============ R17 F701-a：集群树浮窗几何（composer 占位预留） ============
//
// 缺陷（RED，证据 run `DIAGOPEN-20261121T182205/DIAG-OPEN-C`）：dev-77 视口 962×601 时
// `height: min(86vh, 900px)` = 517px，面板底边 y = 52 + 517 = 569，压住 composer 控制行
// （y 550..580，中心 (890,565)）；真实指针点暂停按钮中心时顶层命中 module12 HUD BottomRow，
// 未命中 `svg.lucide-circle-pause` ⇒ 停止 7s 无终态。面板关闭时同点命中 pause svg 且点击即中止
// （对照 run `DIAG-20261121T181841/DIAG-F701A`）。
//
// 修复口径（组级已冻结）：只缩短面板高度，底边不得进入 composer 占位；
// reserve = 128px = 111px（962×601 下 composer shell top=490 ⇒ 距底 111px）+ 17px 间隙。
// 本组钉「高度上限」这一几何不变量：CSS `min(86vh, 900px, calc(100vh - 52px - reserve))`
// 与纯函数 `clusterPanelHeightCap` 同源（共用 `CLUSTER_PANEL_COMPOSER_RESERVE`，防双源漂移）。
//
// oracle 独立性纪律：期望值在测试侧以**独立字面量**给出（不读实现常量作 RHS），
// 否则消融 reserve→0 时 RHS 同步缩小，判据退化为镜像实现、永远绿（本组 900 用例首版即踩此坑）。
const EXPECTED_COMPOSER_RESERVE = 128
const EXPECTED_PANEL_TOP = 52

describe('R17 F701-a 面板高度上限：composer 占位预留（纯函数同源校验）', () => {
  it('GREEN：962×601 视口 —— 底边不进 composer 占位（cap + 52 <= 601 - reserve）', async () => {
    const { clusterPanelHeightCap, CLUSTER_PANEL_COMPOSER_RESERVE } = await load()
    // 不变量：面板底边（top 52 + 高度）不得触及 composer 占位起点（viewportH - reserve）
    expect(clusterPanelHeightCap(601) + EXPECTED_PANEL_TOP).toBeLessThanOrEqual(
      601 - EXPECTED_COMPOSER_RESERVE
    )
    // 器械自检：常量在场且为实测标定值（111 composer 距底 + 17 间隙），非拍脑袋值
    expect(CLUSTER_PANEL_COMPOSER_RESERVE, '自检：reserve = 实测 111px + 17px 间隙').toBe(
      EXPECTED_COMPOSER_RESERVE
    )
    expect(clusterPanelHeightCap(601), '601 高视口下 cap 必须收窄到 601-52-128=421').toBe(421)
  })

  it('GREEN：900 高视口 —— 底边不进 composer 占位', async () => {
    const { clusterPanelHeightCap } = await load()
    expect(clusterPanelHeightCap(900) + EXPECTED_PANEL_TOP).toBeLessThanOrEqual(
      900 - EXPECTED_COMPOSER_RESERVE
    )
    expect(clusterPanelHeightCap(900)).toBe(720)
  })

  it('GREEN：1080 高视口 —— 大屏仍取 900px 上限（86vh/900 原封不动）', async () => {
    const { clusterPanelHeightCap } = await load()
    expect(clusterPanelHeightCap(1080)).toBe(900)
  })

  it('GREEN：400 高视口 —— 不低于 240px 下限（面板不可用高度兜底）', async () => {
    const { clusterPanelHeightCap } = await load()
    expect(clusterPanelHeightCap(400)).toBeGreaterThanOrEqual(240)
  })

  it('红先证（反事实）：旧公式 0.86*601 上限底边 569 > composer 占位起点 473 —— 判据能红', async () => {
    // 旧公式（修前 `height: min(86vh, 900px)`）在 601 高视口：0.86*601 = 516.86 ⇒ 底边 568.86。
    // composer 占位起点 = 601 - 128 = 473。差值 > 0 ⇒ 旧实现必被本组不变量判红。
    expect(0.86 * 601 + 52).toBeGreaterThan(601 - 128)
  })
})
