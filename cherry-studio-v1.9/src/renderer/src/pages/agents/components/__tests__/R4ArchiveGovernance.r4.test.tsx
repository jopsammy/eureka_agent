/**
 * W1-β / G4 / R4-5「归档 M0/M1/M2 + 治理 dock」—— browser 组件测试（真实 Chromium headless）。
 *
 * 契约真相源：
 * - `test_reports/f27/r4/G4_GROUP_CONTRACT.md` §七（归档 M0/M1/M2 / 缩略图无节点无标签 / 只读 /
 *   治理 dock 4 字段 + 三族 + unknown 单列 + 主树零治理）/ §八（红先证 + 器械自检）
 * - `test_reports/f27/redesign/v10.3-frozen/index.html`：205-340（archive / gov dock 样式）；
 *   `NOTES.md` §6 + §6.1（M0/M1/M2 定义）+ §7（`[data-gov-node]=0`）
 * - `test_reports/f27/v10_3_contract/m13/`：contract.md §4 C3/C4；fixtures.json
 *   F-C3-M0M1M2-THUMB-01 / F-C3-ARCHIVE-LIVE-MUTATE-NEG-01 / F-C4-GOV-FAMILIES-01 /
 *   F-C4-UNKNOWN-NOT-HOMURA-01 / F-C4-GOV-IN-MAIN-NEG-01；dom_anchors.json
 *   DOM-THUMB-NO-NODE / DOM-THUMB-NO-LABEL / DOM-SCENE-READONLY / DOM-GOV-NODE-ZERO
 *
 * 判据（R4-5 → f27 R5 P0-10）：
 * - 归档：M0 当前回合钉住卡 / M1 历史行（可展开）/ M2 回合拓扑图（只读区域）；
 *   缩略图 = 真 mini 拓扑（DFS 叶序 + 父子 `<line data-thumb-edge>` + 异常环 + 分支字母 + baseline），
 *   viewBox 与 CSS 尺寸严格一致（M0 196×66 / M1 240×104 / M2 560×280），非网格菱形；
 *   内部 `[data-node]=0`、`[data-label]=0`、无 `data-cluster-node`；历史只读
 *   （组件根 + `body[data-readonly]`，卸载清理）；空历史一行诚实说明、无假缩略图；
 *   未归属块仅 count>0 出现且不印原始 id；
 * - 快照：`createTurnSnapshot` 深拷贝 + 递归冻结，live VM 变化不得改写历史（负例可断言）；
 * - 治理：4 字段（总数 / running / blocked / 最深）+ 三族 + unknown 单列（不得归入 homura）；
 *   成员行 `[data-gov-member]`，非 `data-gov-node`；整页 `[data-gov-node]=0`。
 *
 * 机测纪律（AGENTS.md §4.13）：每案先断言目标锚点命中 > 0（器械自检）；≥2 条反事实断言
 * 期望 `AssertionError`（红先证，判据非恒真）。
 */
import { page } from '@vitest/browser/context'
import { cleanup, fireEvent, render } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import {
  buildClusterTree,
  layoutClusterTree,
  type ClusterTreeSourceNode,
  type ClusterTreeVM
} from '@renderer/services/subagent/clusterTree'
import {
  buildGovernanceGroupVM,
  type GovernanceFamily
} from '@renderer/services/subagent/governanceGroup'
import type { SubagentState } from '@renderer/services/subagent/subagentState'
import {
  createTurnSnapshot,
  type TurnArchiveRecord
} from '@renderer/services/subagent/turnArchive'

import ClusterTreePanel from '../ClusterTreePanel'
import { ClusterTreeArchiveView } from '../ClusterTreeArchive'
import { GovernanceDockView } from '../GovernanceDock'

const mocks = vi.hoisted(() => ({ emit: vi.fn(), on: vi.fn(() => vi.fn()) }))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT' },
  EventEmitter: { emit: mocks.emit, on: mocks.on }
}))

// ============ 归档夹具（当前回合 + 两个历史回合；跨原点 id 不交） ============

const CUR_STATES: Record<string, SubagentState> = {
  ses_cur: 'running',
  cur_a: 'running',
  cur_b: 'blocked',
  cur_c: 'succeeded'
}

const makeCurrentVm = (states: Record<string, SubagentState> = CUR_STATES): ClusterTreeVM =>
  buildClusterTree({
    rootId: 'ses_cur',
    rootInputId: 'msg_cur',
    nodes: [
      { id: 'ses_cur', parentId: null, displayName: '当前回合' },
      { id: 'cur_a', parentId: 'ses_cur', displayName: '当前甲' },
      { id: 'cur_b', parentId: 'cur_a', displayName: '当前乙' },
      { id: 'cur_c', parentId: 'ses_cur', displayName: '当前丙' }
    ],
    stateOf: (id) => states[id]
  })

const makeTurnVm = (tag: string, origin: string, state: SubagentState): ClusterTreeVM =>
  buildClusterTree({
    rootId: `ses_${tag}`,
    rootInputId: origin,
    nodes: [
      { id: `ses_${tag}`, parentId: null, displayName: `回合 ${tag}` },
      { id: `${tag}_x`, parentId: `ses_${tag}`, displayName: `${tag} 子` }
    ],
    stateOf: () => state
  })

const makeHistory = (): TurnArchiveRecord[] => [
  createTurnSnapshot({
    vm: makeTurnVm('h1', 'msg_h1', 'succeeded'),
    originInputId: 'msg_h1',
    rootInputSummary: '历史回合一',
    createdAt: '2026-10-23T10:00:00.000Z'
  }),
  createTurnSnapshot({
    vm: makeTurnVm('h2', 'msg_h2', 'failed'),
    originInputId: 'msg_h2',
    rootInputSummary: '历史回合二',
    createdAt: '2026-10-22T10:00:00.000Z'
  })
]

const renderArchive = (vm: ClusterTreeVM = makeCurrentVm(), history = makeHistory(), rootInputId: string | null = 'msg_cur') =>
  render(<ClusterTreeArchiveView vm={vm} rootInputId={rootInputId} history={history} />)

// ============ 治理夹具（R3 同口径 identity；unknown 无 governance_type） ============

const GOV_IDENTITIES: Record<string, unknown> = {
  main: undefined,
  g1: { governance_type: 'geass' },
  g1a: { governance_type: 'Geass' },
  h1: { governance_type: 'homura' },
  n1: { governance_type: 'GN-004' },
  u1: { source: 'governance' }, // 无 governance_type ⇒ unknown（绝不归 homura）
  w1: { kind: 'task' }
}

const GOV_STATE: Record<string, SubagentState> = {
  main: 'running',
  g1: 'running',
  g1a: 'blocked',
  h1: 'succeeded',
  n1: 'failed',
  u1: 'unknown',
  w1: 'running'
}

const GOV_NODES: ClusterTreeSourceNode[] = [
  { id: 'main', parentId: null, displayName: '主会话' },
  { id: 'g1', parentId: 'main', displayName: 'Geass', identity: GOV_IDENTITIES.g1 },
  { id: 'g1a', parentId: 'g1', displayName: 'Geass 子', identity: GOV_IDENTITIES.g1a },
  { id: 'h1', parentId: 'main', displayName: 'Homura', identity: GOV_IDENTITIES.h1 },
  { id: 'n1', parentId: 'main', displayName: 'GN-004', identity: GOV_IDENTITIES.n1 },
  { id: 'u1', parentId: 'main', displayName: '未标注治理', identity: GOV_IDENTITIES.u1 },
  { id: 'w1', parentId: 'main', displayName: 'worker', identity: GOV_IDENTITIES.w1 }
]

const makeGovVm = (): ClusterTreeVM =>
  buildClusterTree({ rootId: 'main', nodes: GOV_NODES, stateOf: (id) => GOV_STATE[id] })

const renderDockWithMainTree = () => {
  const vm = makeGovVm()
  const result = buildGovernanceGroupVM({ vm, identityOf: (id) => GOV_IDENTITIES[id] })
  const view = render(
    <div>
      <ClusterTreePanel vm={vm} layout={layoutClusterTree(vm)} />
      <GovernanceDockView vm={vm} identityOf={(id) => GOV_IDENTITIES[id]} open={true} />
    </div>
  )
  return { vm, result, ...view }
}

const q = <T extends Element = HTMLElement>(selector: string): T | null =>
  document.querySelector(selector) as T | null

const fieldValue = (name: string): string | null =>
  q<HTMLElement>(`[data-gov-field="${name}"]`)?.getAttribute('data-gov-value') ?? null

beforeEach(() => {
  mocks.emit.mockReset()
  delete document.body.dataset.readonly
})

afterEach(async () => {
  cleanup()
  delete document.body.dataset.readonly
  await page.viewport(1280, 900)
})

// ============ R4-5-01 归档 M0 / M1 / M2 ============

describe('R4-5-01 归档 M0 当前回合 / M1 历史行 / M2 回合拓扑图', () => {
  it('三块齐全；数据来自 buildTurnArchive（origin / history / unassigned 显式）', () => {
    renderArchive()

    const root = q<HTMLElement>('[data-cluster-archive]')
    expect(root, '自检：归档根锚点命中 > 0（观测动作确实发生）').not.toBeNull()
    expect(root?.getAttribute('data-cluster-archive'), '根 = [data-cluster-archive="<scope>"]').toBe('archive')

    expect(q('[data-archive-m0]'), 'M0 当前回合钉住卡必须存在').not.toBeNull()
    expect(document.querySelectorAll('[data-archive-m1]').length, 'M1 = 两个历史回合行').toBe(2)
    expect(q('[data-archive-m2]'), 'M2 回合拓扑图（只读区域）必须存在').not.toBeNull()

    expect(q('[data-thumb="M0"]'), 'M0 缩略拓扑').not.toBeNull()
    expect(document.querySelectorAll('[data-thumb="M1"]').length, 'M1 缩略拓扑（每历史行一枚）').toBe(2)
    expect(q('[data-thumb="M2"]'), 'M2 缩略拓扑').not.toBeNull()

    // 数据来源证据：buildTurnArchive 的 currentOrigin / history / unassigned
    expect(root?.getAttribute('data-archive-current-origin'), '当前回合原点 = originInputId').toBe('msg_cur')
    expect(root?.getAttribute('data-archive-history-count'), '历史回合数').toBe('2')
    expect(root?.getAttribute('data-archive-unassigned-count'), '无原点节点显式计数').toBe('0')
    expect(q('[data-archive-unassigned]'), 'unassigned = 0 ⇒ 不渲染空块（不造死行）').toBeNull()
    expect(q('[data-archive-m2]')?.getAttribute('data-origin-id'), 'M2 默认展示最近历史回合').toBe('msg_h1')

    // 可见「只读」badge 已删（tab / 只读场景已表达）；机判锚点仍在
    expect(q('[data-archive-readonly-badge]'), '可见只读 badge 必须删除').toBeNull()
    expect(root?.getAttribute('data-readonly'), '根仍带 data-readonly=true').toBe('true')
  })

  it('F-C3-M0M1M2-THUMB-01：真 mini 拓扑（父子 line / 精确 viewBox / 无网格 / 无节点标签）', () => {
    renderArchive()

    const thumbs = document.querySelectorAll('[data-thumb]')
    expect(thumbs.length, '自检：thumb 命中 > 0').toBeGreaterThan(0)

    expect(
      document.querySelectorAll('[data-thumb] [data-node]').length,
      'DOM-THUMB-NO-NODE：缩略图内不得有可交互节点'
    ).toBe(0)
    expect(
      document.querySelectorAll('[data-thumb] [data-label]').length,
      'DOM-THUMB-NO-LABEL：缩略图内不得有标签'
    ).toBe(0)
    expect(
      document.querySelectorAll('[data-thumb] [data-cluster-node]').length,
      '缩略图内不得混入主树节点'
    ).toBe(0)

    const expectedViewBox: Record<string, string> = {
      M0: '0 0 196 66',
      M1: '0 0 240 104',
      M2: '0 0 560 280'
    }
    for (const thumb of Array.from(thumbs)) {
      const kind = thumb.getAttribute('data-thumb') ?? ''
      expect(expectedViewBox[kind], `未知档位 ${kind}`).toBeDefined()
      expect(thumb.getAttribute('viewBox'), `${kind} viewBox 必须与 CSS 尺寸严格一致（无 letterbox）`).toBe(
        expectedViewBox[kind]
      )
      expect(
        thumb.querySelectorAll('polygon').length,
        `${kind} 不得退回网格菱形（polygon）`
      ).toBe(0)
      const edges = thumb.querySelectorAll('[data-thumb-edge]')
      expect(edges.length, `${kind} 必须有父子边（真拓扑，非空壳）`).toBeGreaterThan(0)
      for (const edge of Array.from(edges)) {
        expect(edge.tagName.toLowerCase(), '边必须是 <line data-thumb-edge>').toBe('line')
      }
      expect(thumb.querySelectorAll('[data-thumb-baseline]').length, `${kind} 保留基线`).toBe(1)
    }

    // 当前回合 M0 = 根 + 3 子（4 节点有根树）⇒ 父子边 = 3 = nodes - 1
    const m0 = q<HTMLElement>('[data-thumb="M0"]')
    expect(m0, '自检：M0 缩略图命中 > 0').not.toBeNull()
    expect(m0?.querySelectorAll('[data-thumb-edge]').length, 'M0：4 节点有根树 ⇒ 3 条父子边').toBe(3)

    // depth-1 分支字母 A/B（按 DFS 叶序，最多 4 个）
    const letters = Array.from(m0?.querySelectorAll('[data-thumb-branch]') ?? []).map((el) => el.textContent)
    expect(letters, 'M0 depth-1 分支字母 = A/B').toEqual(['A', 'B'])

    // 节点 = 小圆点（非网格菱形）；异常态（blocked / failed / cancelled）加环。
    expect(m0?.querySelectorAll('[data-thumb-dot]').length, 'M0：4 个节点圆点').toBe(4)
    expect(m0?.querySelectorAll('[data-thumb-ring="cur_b"]').length, 'blocked 节点必须有异常环').toBe(1)
    expect(m0?.querySelectorAll('[data-thumb-ring]').length, 'M0 仅 cur_b 异常').toBe(1)
    const m1Rings = Array.from(document.querySelectorAll('[data-thumb="M1"]')).map(
      (thumb) => thumb.querySelectorAll('[data-thumb-ring]').length
    )
    expect(m1Rings, 'M1：h1 succeeded 无环 / h2 failed（根+子 2 节点）各一环').toEqual([0, 2])
    expect(
      q('[data-thumb="M2"]')?.querySelectorAll('[data-thumb-ring]').length,
      'M2（最近历史 h1 succeeded）无异常环'
    ).toBe(0)
    // 红先证（反事实）：若异常环判据恒真（0 环也算通过），本断言必抛
    expect(() => expect(m0?.querySelectorAll('[data-thumb-ring]').length).toBe(0)).toThrow()

    // 红先证（反事实）：若缩略图为旧网格菱形（0 条边），本断言必抛 AssertionError
    expect(() => expect(m0?.querySelectorAll('[data-thumb-edge]').length).toBe(0)).toThrow()
    // 红先证（反事实）：若 M2 仍是 240×104 letterbox，本断言必抛
    expect(() =>
      expect(q('[data-thumb="M2"]')?.getAttribute('viewBox')).toBe('0 0 240 104')
    ).toThrow()
  })

  it('无原点节点：只在 count>0 时出现，且不印原始 id（未归属 N 个节点）', () => {
    const orphanVm = buildClusterTree({
      rootId: 'ses_orphan',
      rootInputId: null,
      nodes: [
        { id: 'ses_orphan', parentId: null, displayName: '无原点根' },
        { id: 'orphan_a', parentId: 'ses_orphan', displayName: '无原点子' }
      ],
      stateOf: () => 'unknown'
    })
    renderArchive(orphanVm, [], null)

    const box = q<HTMLElement>('[data-archive-unassigned]')
    expect(box, '自检：unassigned 容器命中 > 0（count>0）').not.toBeNull()
    expect(box?.getAttribute('data-count'), '计数属性保留').toBe('2')
    expect(box?.textContent, '只给数量，不铺内部会话 id').toBe('未归属 2 个节点')
    expect(box?.textContent, '不得印原始 session id').not.toContain('orphan_a')
    expect(box?.textContent, '不得印原始 session id（根）').not.toContain('ses_orphan')
    expect(
      document.querySelectorAll('[data-unassigned-node]').length,
      '不再逐条铺原始 id'
    ).toBe(0)
    expect(
      q('[data-cluster-archive]')?.getAttribute('data-archive-unassigned-count'),
      '计数与块一致'
    ).toBe('2')
    expect(q('[data-cluster-archive]')?.getAttribute('data-archive-current-origin'), '无原点 ⇒ 空串（不伪造）').toBe('')

    // 空历史：一行诚实说明；不画假缩略图 / 不造假时间
    expect(q('[data-archive-history-empty]')?.textContent, '空历史诚实文案').toContain(
      '本会话内暂无历史回合（新回合开始后自动归档）'
    )
    expect(q('[data-thumb="M1"]'), '空历史 ⇒ 无假 M1 缩略图').toBeNull()
    expect(q('[data-thumb="M2"]'), '无历史/回放 ⇒ 无假 M2 拓扑').toBeNull()
    expect(q('[data-archive-m2]'), '无真实历史 ⇒ M2 面板整块不渲染（不留空壳大块）').toBeNull()
    expect(q('[data-archive-m2-empty]'), '不再以 M2 空态占位冒充缩略图').toBeNull()

    // 红先证（反事实）：若未归属块铺原始 id（旧实现），本断言必抛
    expect(() => expect(box?.textContent).toContain('orphan_a')).toThrow()
    // 红先证（反事实）：若 M2 空壳仍被渲染（上一版），本断言必抛
    expect(() => expect(q('[data-archive-m2]')).not.toBeNull()).toThrow()
  })
})

// ============ R4-5-02 历史只读 ============

describe('R4-5-02 历史只读（DOM-SCENE-READONLY）', () => {
  it('组件根 data-readonly=true + body[data-readonly]；无终止 / 跳转入口', () => {
    const view = renderArchive()

    const root = q<HTMLElement>('[data-cluster-archive]')
    expect(root, '自检：归档根锚点命中 > 0').not.toBeNull()
    expect(root?.getAttribute('data-readonly'), '归档根只读标记').toBe('true')
    expect(document.body.dataset.readonly, 'DOM-SCENE-READONLY：body 只读标记').toBe('true')
    expect(q('[data-archive-m2]')?.getAttribute('data-readonly'), 'M2 只读').toBe('true')

    expect(
      document.querySelectorAll('[data-cluster-action="terminate"]').length,
      '历史只读：无终止入口'
    ).toBe(0)
    expect(document.querySelectorAll('[data-jump-session]').length, '历史只读：无跳转入口').toBe(0)
    expect(
      document.querySelectorAll('[data-cluster-message-input]').length,
      '历史只读：无旧留言入口'
    ).toBe(0)

    // 红先证（反事实）：若历史出现跳转入口，本断言必抛
    expect(() => expect(document.querySelectorAll('[data-jump-session]').length).toBeGreaterThan(0)).toThrow()

    view.unmount()
    expect(document.body.dataset.readonly, '卸载必须清理 body 只读标记（不留副作用）').toBeUndefined()
  })

  it('历史行可展开（展开后出现只读回合拓扑选择，不新增终止/跳转）', () => {
    renderArchive()

    const rows = document.querySelectorAll('[data-archive-m1]')
    expect(rows.length, '自检：历史行命中 > 0').toBeGreaterThan(0)
    const first = q<HTMLElement>('[data-archive-m1][data-origin-id="msg_h1"]')
    expect(first, '自检：目标历史行命中 > 0').not.toBeNull()
    expect(first?.getAttribute('data-expanded'), '默认折叠').toBe('false')

    const head = first?.querySelector('[data-archive-row-toggle]') as HTMLElement | null
    expect(head, '自检：展开按钮命中 > 0').not.toBeNull()
    fireEvent.click(head as HTMLElement)

    const expanded = q<HTMLElement>('[data-archive-m1][data-origin-id="msg_h1"]')
    expect(expanded?.getAttribute('data-expanded'), '点击后可展开').toBe('true')
    expect(expanded?.querySelector('[data-archive-m2-select]'), '展开后可切到回合拓扑图').not.toBeNull()
    expect(document.querySelectorAll('[data-jump-session]').length, '展开不引入跳转').toBe(0)
    expect(
      document.querySelectorAll('[data-cluster-action="terminate"]').length,
      '展开不引入终止'
    ).toBe(0)
  })
})

// ============ R4-5-03 快照不可变（F-C3-ARCHIVE-LIVE-MUTATE-NEG-01） ============

describe('R4-5-03 历史快照不得被 live VM 改写', () => {
  it('createTurnSnapshot 后 mutate live VM：nodeIds / state 不变（负例可断言）', () => {
    const live = makeTurnVm('snap', 'msg_snap', 'running')
    const record = createTurnSnapshot({
      vm: live,
      originInputId: 'msg_snap',
      rootInputSummary: '快照回合',
      createdAt: '2026-10-24T00:00:00.000Z'
    })

    const idsBefore = [...record.nodeIds]
    expect(idsBefore, '自检：快照节点集非空').toEqual(['ses_snap', 'snap_x'])
    expect(record.snapshot.nodes.snap_x.state, '快照初始状态').toBe('running')
    expect(Object.isFrozen(record.snapshot), '快照必须递归冻结').toBe(true)
    expect(Object.isFrozen(record.snapshot.nodes.snap_x), '快照节点必须冻结').toBe(true)

    // live VM 变化（构造同 id 的第二棵树后覆盖原树状态，模拟 live 事件改写）
    live.nodes.snap_x.state = 'failed'
    live.nodes.ses_snap.state = 'cancelled'

    expect(record.snapshot.nodes.snap_x.state, 'F-C3-ARCHIVE-LIVE-MUTATE-NEG-01：历史 state 不被改写').toBe(
      'running'
    )
    expect(record.snapshot.nodes.ses_snap.state, '历史根 state 不被改写').toBe('running')
    expect([...record.nodeIds], '历史 nodeIds 不被改写').toEqual(idsBefore)

    // 负例（反事实）：若快照与 live 共享引用，本断言必抛 AssertionError
    expect(() => expect(record.snapshot.nodes.snap_x.state).toBe('failed')).toThrow()
  })

  it('归档视图使用冻结历史：live 当前回合变化不改变历史行状态', () => {
    const history = makeHistory()
    const vm = makeCurrentVm()
    renderArchive(vm, history)

    const historyRootState = history[0].snapshot.nodes.ses_h1.state
    expect(historyRootState, '历史回合 h1 根状态').toBe('succeeded')

    // 改 live VM（同一渲染树之外）——历史记录来自冻结快照，不应受影响
    vm.nodes.cur_c.state = 'failed'
    expect(history[0].snapshot.nodes.ses_h1.state, '历史不受 live 改写').toBe('succeeded')

    // 负例（反事实）：若历史被 live 串改，本断言必抛
    expect(() => expect(history[0].snapshot.nodes.ses_h1.state).toBe('failed')).toThrow()
  })
})

// ============ R4-5-04 治理 dock（三族 / unknown 单列 / 4 字段 / 主树零治理） ============

describe('R4-5-04 治理 dock：4 字段 + 三族 + unknown 单列', () => {
  it('4 字段值取自 GovernanceGroupVMResult（总数 / running / blocked / 最深）', () => {
    const { result } = renderDockWithMainTree()

    expect(q('[data-gov-dock="true"]'), '自检：治理 dock 锚点命中 > 0').not.toBeNull()
    expect(document.querySelectorAll('[data-gov-field]').length, 'F-C4-GOV-FAMILIES-01：dock 4 字段').toBe(4)

    expect(result.members.length, '装置前置：治理成员 5').toBe(5)
    expect(fieldValue('total'), '治理成员总数').toBe('5')
    expect(fieldValue('running'), 'running 数（bucket）').toBe('1')
    expect(fieldValue('blocked'), 'blocked 数（bucket）').toBe('1')
    expect(fieldValue('max-depth'), '最深 absDepth').toBe('2')

    // 红先证（反事实）：若 running 误按 state===running 之外口径或漏算，本断言必抛
    expect(() => expect(fieldValue('running')).toBe('0')).toThrow()
  })

  it('三族各 1 列 + unknown 独立列；unknown 不归 homura', () => {
    renderDockWithMainTree()

    expect(document.querySelectorAll('[data-gov-family]').length, 'GOVERNANCE_FAMILIES 四列').toBe(4)
    for (const family of ['geass', 'homura', 'gn004', 'unknown']) {
      expect(q(`[data-gov-family="${family}"]`), `族列 ${family} 必须存在`).not.toBeNull()
    }

    expect(document.querySelectorAll('[data-gov-family="geass"] [data-gov-member]').length, 'geass 2 成员').toBe(2)
    expect(document.querySelectorAll('[data-gov-family="homura"] [data-gov-member]').length, 'homura 1 成员').toBe(1)
    expect(document.querySelectorAll('[data-gov-family="gn004"] [data-gov-member]').length, 'gn004 1 成员').toBe(1)
    expect(document.querySelectorAll('[data-gov-family="unknown"] [data-gov-member]').length, 'unknown 1 成员').toBe(1)

    expect(q('[data-gov-family="unknown"] [data-gov-member="u1"]'), 'F-C4-UNKNOWN-NOT-HOMURA-01：unknown 单列').not.toBeNull()
    expect(q('[data-gov-family="homura"] [data-gov-member="u1"]'), 'unknown 不得归入 homura').toBeNull()
    expect(q('[data-gov-family="homura"] [data-gov-member="h1"]'), 'homura 列只放真 homura').not.toBeNull()

    // 负例（反事实）：若 u1 被归入 homura，本断言必抛
    expect(() => expect(q('[data-gov-family="homura"] [data-gov-member="u1"]')).not.toBeNull()).toThrow()
  })

  it('成员行 = [data-gov-member]（非 data-gov-node / data-cluster-node）；整页 [data-gov-node]=0', () => {
    renderDockWithMainTree()

    expect(document.querySelectorAll('[data-gov-member]').length, '成员行 5').toBe(5)
    for (const member of Array.from(document.querySelectorAll('[data-gov-member]'))) {
      expect(member.hasAttribute('data-gov-node'), 'dock 成员不得是 data-gov-node').toBe(false)
      expect(member.hasAttribute('data-cluster-node'), 'dock 成员不得是主树节点').toBe(false)
    }

    // 自检：主树确实渲染（观测动作发生），但主树/整页都不得出现治理节点
    expect(document.querySelectorAll('[data-cluster-node]').length, '自检：主树节点渲染 > 0').toBeGreaterThan(0)
    expect(
      document.querySelectorAll('[data-gov-node]').length,
      'DOM-GOV-NODE-ZERO / F-C4-GOV-IN-MAIN-NEG-01：整页 data-gov-node = 0'
    ).toBe(0)
    expect(document.querySelectorAll('[data-gov-dock] [data-cluster-node]').length, 'dock 内不得有主树节点').toBe(0)

    // 主树取自 partitionClusterTree(main)：治理子树已剔除
    const dock = q<HTMLElement>('[data-gov-dock="true"]')
    expect(dock?.getAttribute('data-gov-main-total'), 'dock 数据源 = partitionClusterTree 的 main').toBe('2')

    // 红先证（反事实）：若治理节点进入主树/整页，本断言必抛
    expect(() => expect(document.querySelectorAll('[data-gov-node]').length).toBeGreaterThan(0)).toThrow()
  })

  it('归一族映射：classify 覆盖 → 对应族；非法族名 → unknown（不冒充）', () => {
    const vm = makeGovVm()
    const overrides: Record<string, GovernanceFamily> = {
      geass: 'gn004',
      homura: 'geass',
      gn004: 'homura',
      unknown: 'unknown'
    }
    const classify = (id: string): GovernanceFamily | null | undefined => {
      if (id === 'g1') return overrides.geass
      if (id === 'h1') return overrides.homura
      if (id === 'n1') return overrides.gn004
      if (id === 'u1') return 'bogus' as unknown as GovernanceFamily
      if (id === 'g1a') return 'geass'
      return null
    }

    render(<GovernanceDockView vm={vm} classify={classify} open={true} />)
    expect(q('[data-gov-dock="true"]'), '自检：治理 dock 锚点命中 > 0').not.toBeNull()

    expect(q('[data-gov-family="gn004"] [data-gov-member="g1"]'), '显式 classify = gn004').not.toBeNull()
    expect(q('[data-gov-family="geass"] [data-gov-member="h1"]'), '显式 classify = geass').not.toBeNull()
    expect(q('[data-gov-family="homura"] [data-gov-member="n1"]'), '显式 classify = homura').not.toBeNull()
    expect(q('[data-gov-family="unknown"] [data-gov-member="u1"]'), '非法族名 → unknown 单列').not.toBeNull()
    expect(q('[data-gov-family="homura"] [data-gov-member="u1"]'), '非法族名不得回退 homura').toBeNull()

    // 负例（反事实）：非法族名若被归 homura，本断言必抛
    expect(() => expect(q('[data-gov-family="homura"] [data-gov-member="u1"]')).not.toBeNull()).toThrow()
  })
})

// ============ R4-8 残余收口（C4 物理剔除 / 归档生产消费） ============

/**
 * R4-8-A1 夹具：root=main（业务根），biz 子 b1 + b1a；治理 g1(gn004) + g1a；
 * unknown u1（source=governance）。身份只经 `identityOf`（真实身份，不猜 displayName/role）。
 */
const R48_IDENTITIES: Record<string, unknown> = {
  main: undefined,
  b1: { kind: 'task' },
  b1a: { kind: 'task' },
  g1: { governance_type: 'gn004' },
  g1a: { governance_type: 'gn004' },
  u1: { source: 'governance' }
}

const R48_STATES: Record<string, SubagentState> = {
  main: 'running',
  b1: 'running',
  b1a: 'succeeded',
  g1: 'running',
  g1a: 'blocked',
  u1: 'unknown'
}

const R48_NODES: ClusterTreeSourceNode[] = [
  { id: 'main', parentId: null, displayName: '主会话' },
  { id: 'b1', parentId: 'main', displayName: '业务一' },
  { id: 'b1a', parentId: 'b1', displayName: '业务一甲' },
  { id: 'g1', parentId: 'main', displayName: 'GN-004', identity: R48_IDENTITIES.g1 },
  { id: 'g1a', parentId: 'g1', displayName: 'GN-004 子', identity: R48_IDENTITIES.g1a },
  { id: 'u1', parentId: 'main', displayName: '未标注治理', identity: R48_IDENTITIES.u1 }
]

const makeR48Vm = (): ClusterTreeVM =>
  buildClusterTree({ rootId: 'main', nodes: R48_NODES, stateOf: (id) => R48_STATES[id] })

const renderR48Panel = (archiveHistory?: readonly TurnArchiveRecord[]) => {
  const vm = makeR48Vm()
  const view = render(
    <ClusterTreePanel
      vm={vm}
      layout={layoutClusterTree(vm)}
      identityOf={(id) => R48_IDENTITIES[id]}
      {...(archiveHistory !== undefined ? { archiveHistory } : {})}
    />
  )
  return { vm, view }
}

describe('R4-8-A1 C4：治理节点物理剔除主画布（只经 identityOf，不猜 displayName/role）', () => {
  it('主画布无 g1/g1a；业务 b1/b1a 在；stats total=2；整页 data-gov-node=0', () => {
    renderR48Panel()

    expect(
      document.querySelectorAll('[data-cluster-node]').length,
      '自检：主画布节点锚点命中 > 0（观测动作确实发生）'
    ).toBeGreaterThan(0)
    expect(q('[data-cluster-node="g1"]'), 'C4：治理根不得进入主画布（物理剔除）').toBeNull()
    expect(q('[data-cluster-node="g1a"]'), 'C4：治理后代不得进入主画布（物理剔除）').toBeNull()
    expect(q('[data-cluster-node="u1"]'), 'C4：unknown（source=governance）也不得进入主画布').toBeNull()
    expect(q('[data-cluster-node="b1"]'), '业务子 b1 必须仍在主画布').not.toBeNull()
    expect(q('[data-cluster-node="b1a"]'), '业务子 b1a 必须仍在主画布').not.toBeNull()

    const stats = q<HTMLElement>('[data-cluster-stats]')
    expect(stats, '自检：统计行锚点命中 > 0').not.toBeNull()
    expect(stats?.getAttribute('data-cluster-stat-total'), 'stats total = 业务节点 2（不含治理）').toBe('2')

    expect(
      document.querySelectorAll('[data-gov-node]').length,
      'DOM-GOV-NODE-ZERO：整页 data-gov-node = 0'
    ).toBe(0)

    // 红先证（反事实）：若治理节点仍被渲染，本断言必抛 AssertionError
    expect(() => expect(document.querySelectorAll('[data-cluster-node="g1"]').length).toBe(1)).toThrow()
  })

  it('展开 dock：gn004 列有 g1（及 g1a）；unknown 单列 u1；homura 无 u1', () => {
    renderR48Panel()

    // 同一物理事实：治理节点只在 dock，不在主画布（本断言在实现前必红）。
    expect(q('[data-cluster-node="g1"]'), '主画布不得渲染治理根 g1').toBeNull()

    const toggle = q<HTMLElement>('[data-gov-dock-toggle]')
    expect(toggle, '自检：治理 dock 开关命中 > 0').not.toBeNull()
    expect(document.querySelectorAll('[data-gov-member]').length, '默认折叠：初始无成员行').toBe(0)
    fireEvent.click(toggle as HTMLElement)

    expect(
      document.querySelectorAll('[data-gov-member]').length,
      '自检：展开后成员行命中 > 0'
    ).toBeGreaterThan(0)
    expect(q('[data-gov-family="gn004"] [data-gov-member="g1"]'), 'gn004 列含 g1').not.toBeNull()
    expect(q('[data-gov-family="gn004"] [data-gov-member="g1a"]'), 'gn004 列含 g1a').not.toBeNull()
    expect(q('[data-gov-family="unknown"] [data-gov-member="u1"]'), 'unknown 单列 u1').not.toBeNull()
    expect(q('[data-gov-family="homura"] [data-gov-member="u1"]'), 'unknown 不得归入 homura').toBeNull()
    expect(
      document.querySelectorAll('[data-gov-node]').length,
      '展开 dock 也不得标 data-gov-node'
    ).toBe(0)

    // 红先证（反事实）：若 u1 被归入 homura，本断言必抛
    expect(() => expect(q('[data-gov-family="homura"] [data-gov-member="u1"]')).not.toBeNull()).toThrow()
  })
})

describe('R4-8-B1/B2 归档生产消费（Panel archiveHistory + 真 tab 场景 + sceneReadonly=false）', () => {
  const openArchiveTab = (): void => {
    const tab = q<HTMLElement>('[data-scene-btn="archive"]')
    expect(tab, '自检：归档 tab 命中 > 0').not.toBeNull()
    fireEvent.click(tab as HTMLElement)
  }

  it('B1：当前场景默认无归档；切归档 tab 后同区域换内容；缩略图无节点/标签；无 history ⇒ 双空态；body 只读不泄漏', () => {
    renderR48Panel([])

    expect(q('[data-cluster-panel-root]')?.getAttribute('data-scene'), '默认当前场景').toBe('current')
    expect(q('[data-cluster-archive]'), '当前场景：归档视图不挂载').toBeNull()

    openArchiveTab()

    const archive = q('[data-cluster-archive]')
    expect(archive, '自检：切归档后 [data-cluster-archive] 命中 > 0').not.toBeNull()
    expect(
      q('[data-cluster-archive-view]'),
      '归档必须挂载在 [data-cluster-archive-view] 场景区（同区域换内容，非覆盖层）'
    ).not.toBeNull()

    expect(
      document.querySelectorAll('[data-thumb] [data-node]').length,
      'DOM-THUMB-NO-NODE：缩略图内无节点'
    ).toBe(0)
    expect(
      document.querySelectorAll('[data-thumb] [data-label]').length,
      'DOM-THUMB-NO-LABEL：缩略图内无标签'
    ).toBe(0)
    expect(q('[data-archive-history-empty]'), '无 history ⇒ 历史空态（不伪造）').not.toBeNull()
    expect(q('[data-archive-m2]'), '无 history 且无 replay ⇒ M2 面板整块不渲染').toBeNull()

    expect(
      document.body.dataset.readonly,
      'sceneReadonly=false：内联归档不得污染可编辑主树'
    ).toBeUndefined()

    // 红先证（反事实）：若内联归档设置 body[data-readonly]，本断言必抛
    expect(() => expect(document.body.dataset.readonly).toBe('true')).toThrow()
    // 红先证（反事实）：若 M2 空壳仍被渲染（上一版），本断言必抛
    expect(() => expect(q('[data-archive-m2]')).not.toBeNull()).toThrow()
  })

  it('B0（生产路径）：不传 archiveHistory 也有归档 tab；M0 用真实 VM；历史/M2 空态；不写 body 只读', () => {
    // 生产 `ClusterTreePanelHost` 当前无历史存储 ⇒ 不传 archiveHistory。
    // 归档不得因此消失（tab 常驻），当前回合 M0 必须由真实 VM 构建。
    renderR48Panel()

    const tab = q<HTMLElement>('[data-scene-btn="archive"]')
    expect(tab, '生产路径：归档 tab 必须常驻（不依赖 caller 传 history）').not.toBeNull()
    openArchiveTab()

    const archive = q('[data-cluster-archive]')
    expect(archive, '自检：切归档后 [data-cluster-archive] 命中 > 0').not.toBeNull()
    expect(q('[data-archive-m0]'), 'M0 当前回合必须存在（真实 VM）').not.toBeNull()
    // 生产口无 rootInputId 且 VM 无原点 ⇒ 当前回合不可归属：M0 只报 0 节点，
    // 不拿未归属节点冒充当前回合拓扑（诚实空态，不画假缩略图）。
    expect(q('[data-archive-m0]')?.getAttribute('data-origin-id'), '无原点 ⇒ 空串（不伪造）').toBe('')
    expect(q('[data-archive-m0-count]')?.textContent, '当前回合节点 = 0（不冒充）').toBe('0 节点')
    expect(q('[data-archive-m0] [data-thumb="M0"]'), '无当前回合节点 ⇒ 不画假拓扑').toBeNull()
    expect(q('[data-archive-history-empty]'), '无历史 ⇒ 空态').not.toBeNull()
    expect(q('[data-archive-m2]'), '无历史/回放 ⇒ M2 面板整块不渲染').toBeNull()
    expect(
      document.querySelectorAll('[data-thumb] [data-node]').length,
      'DOM-THUMB-NO-NODE：缩略图内无节点'
    ).toBe(0)
    expect(document.body.dataset.readonly, '生产内联归档不写 body 只读').toBeUndefined()

    // 红先证（反事实）：若归档 tab 不存在，本断言必抛
    expect(() => expect(q('[data-scene-btn="archive"]')).toBeNull()).toThrow()
  })

  it('B2：两条 history（origin A/B，nodeIds 不相交）⇒ 两 M1 行；快照前后 state 不变', () => {
    const history = makeHistory()
    const beforeStates = history.map((record) =>
      record.nodeIds.map((id) => record.snapshot.nodes[id]?.state ?? null)
    )
    const beforeIds = history.map((record) => [...record.nodeIds])

    renderR48Panel(history)
    openArchiveTab()

    const rows = document.querySelectorAll('[data-archive-m1]')
    expect(rows.length, '自检：M1 历史行命中 > 0').toBe(2)

    // 真实历史 ⇒ M2 必须渲染，且是真拓扑（父子边），不是空壳 / 假缩略图。
    const m2 = q<HTMLElement>('[data-archive-m2]')
    expect(m2, '有真实历史 ⇒ M2 面板必须存在').not.toBeNull()
    expect(m2?.getAttribute('data-origin-id'), 'M2 默认最近历史回合（h1）').toBe('msg_h1')
    const m2Thumb = q<HTMLElement>('[data-archive-m2] [data-thumb="M2"]')
    expect(m2Thumb, '有真实历史 ⇒ M2 真缩略拓扑').not.toBeNull()
    expect(m2Thumb?.getAttribute('viewBox'), 'M2 viewBox = 560×280').toBe('0 0 560 280')
    expect(
      m2Thumb?.querySelectorAll('[data-thumb-edge]').length,
      'M2：h1 快照 2 节点 ⇒ 1 条父子边'
    ).toBe(1)
    expect(q('[data-archive-m2]')?.textContent, '有真实历史 ⇒ 不再显示空态文案').not.toContain(
      '本会话内暂无历史回合'
    )

    const a = history.find((record) => record.originInputId === 'msg_h1') as TurnArchiveRecord
    const b = history.find((record) => record.originInputId === 'msg_h2') as TurnArchiveRecord
    const overlap = a.nodeIds.filter((id) => b.nodeIds.includes(id))
    expect(overlap, 'A.nodeIds ∩ B.nodeIds = 0').toEqual([])

    const afterStates = history.map((record) =>
      record.nodeIds.map((id) => record.snapshot.nodes[id]?.state ?? null)
    )
    expect(afterStates, '快照前后 state 不变（render 不写快照）').toEqual(beforeStates)
    expect(history.map((record) => [...record.nodeIds]), '快照前后 nodeIds 不变').toEqual(beforeIds)
    expect(Object.isFrozen(a.snapshot), '历史快照仍递归冻结').toBe(true)

    // 红先证（反事实）：若渲染改写了历史快照 state，本断言必抛
    expect(() => expect(afterStates[0][0]).toBe('failed')).toThrow()
  })
})

// ============ R5 详情一致性（2026-10-25）：归档缩略图节点可点 + 归档详情卡 ============

const archiveChildDetail = {
  status: 'ready' as const,
  task: '归档任务正文',
  report: '归档汇报正文',
  tools: 5,
  elapsedMs: 125_000,
  startedAt: '2026-10-24T10:00:00.000',
  endedAt: '2026-10-24T10:02:05.000',
  source: 'message' as const,
  error: null,
  lastTool: 'read · archive.ts'
}

describe('R5 详情一致性：归档缩略图节点选择', () => {
  it('M0/M1/M2 节点可点击/键盘可达，回传对应 VM；不触发行展开', () => {
    const onSelectNode = vi.fn()
    const vm = makeCurrentVm()
    const history = makeHistory()
    const { container } = render(
      <ClusterTreeArchiveView vm={vm} rootInputId="msg_cur" history={history} onSelectNode={onSelectNode} />
    )

    expect(
      container.querySelectorAll('[data-thumb-point]').length,
      '自检：可交互缩略图节点命中 > 0'
    ).toBeGreaterThan(0)
    const row = q<HTMLElement>('[data-archive-m1]')
    expect(row, '自检：M1 行命中 > 0').not.toBeNull()
    expect(row?.getAttribute('data-expanded'), '初始未展开').toBe('false')

    const m1Dot = row?.querySelector('[data-thumb="M1"] [data-thumb-dot="h1_x"]')
    expect(m1Dot, '自检：M1 节点圆点命中 > 0').not.toBeNull()
    fireEvent.click(m1Dot as Element)
    expect(onSelectNode, 'M1 点击触发一次回调').toHaveBeenCalledTimes(1)
    expect(onSelectNode.mock.calls[0][0], 'M1 回调 id').toBe('h1_x')
    expect(onSelectNode.mock.calls[0][1].rootId, 'M1 回调 = 该回合 snapshot').toBe('ses_h1')
    expect(row?.getAttribute('data-expanded'), '点节点不得展开历史行').toBe('false')

    const m1Point = row?.querySelector('[data-thumb="M1"] [data-thumb-point="h1_x"]') as HTMLElement | null
    expect(m1Point?.getAttribute('tabindex'), '节点键盘可达').toBe('0')
    fireEvent.keyDown(m1Point as HTMLElement, { key: 'Enter' })
    expect(onSelectNode, 'Enter 激活同一节点').toHaveBeenCalledTimes(2)

    const m0Dot = q('[data-thumb="M0"] [data-thumb-dot="cur_a"]')
    expect(m0Dot, '自检：M0 节点圆点命中 > 0').not.toBeNull()
    fireEvent.click(m0Dot as Element)
    expect(onSelectNode.mock.calls[2][0], 'M0 回调 id').toBe('cur_a')
    expect(onSelectNode.mock.calls[2][1].rootId, 'M0 回调 = 当前 vm').toBe('ses_cur')

    const m2Dot = q('[data-archive-m2] [data-thumb="M2"] [data-thumb-dot="h1_x"]')
    expect(m2Dot, '自检：M2 节点圆点命中 > 0').not.toBeNull()
    fireEvent.click(m2Dot as Element)
    expect(onSelectNode.mock.calls[3][0], 'M2 回调 id').toBe('h1_x')
    expect(onSelectNode.mock.calls[3][1].rootId, 'M2 回调 = M2 vm').toBe('ses_h1')

    // 红先证（反事实）：点节点若触发行展开，本断言必抛
    expect(() => expect(row?.getAttribute('data-expanded')).toBe('true')).toThrow()
  })

  it('Panel 归档选中 ⇒ 归档详情卡（只读/无终止/可跳转；任务/汇报/耗时/工具真实）', () => {
    const vm = makeCurrentVm()
    const history = makeHistory()
    const onNavigate = vi.fn()
    const onSelectedChange = vi.fn()
    render(
      <ClusterTreePanel
        vm={vm}
        layout={layoutClusterTree(vm)}
        archiveHistory={history}
        childDetail={archiveChildDetail}
        onNavigate={onNavigate}
        onSelectedChange={onSelectedChange}
      />
    )

    const tab = q<HTMLElement>('[data-scene-btn="archive"]')
    expect(tab, '自检：归档 tab 命中 > 0').not.toBeNull()
    fireEvent.click(tab as HTMLElement)

    const dot = q('[data-thumb="M0"] [data-thumb-dot="cur_a"]')
    expect(dot, '自检：归档节点圆点命中 > 0').not.toBeNull()
    fireEvent.click(dot as Element)

    const card = q<HTMLElement>('[data-cluster-card="cur_a"]')
    expect(card, '归档节点点击后出现详情卡').not.toBeNull()
    expect(card?.getAttribute('data-readonly'), '归档详情只读').toBe('true')
    expect(q('[data-cluster-action="terminate"]'), '归档详情无终止入口').toBeNull()
    expect(onSelectedChange, 'selectedId 同步给宿主（拉真实 childDetail）').toHaveBeenCalledWith('cur_a')

    expect(q('[data-card-field="elapsed"]')?.textContent, '耗时 = 02:05').toBe('02:05')
    expect(
      q('[data-card-field="elapsed"]')?.parentElement?.querySelector('span')?.textContent,
      '归档卡片行标签 = 耗时'
    ).toBe('耗时')
    expect(q('[data-card-field="tools"]')?.textContent, '工具 = 5').toBe('5')
    expect(q('[data-card-field="lastTool"]')?.textContent, '最后工具').toContain('read · archive.ts')

    const open = q<HTMLButtonElement>('[data-review-open="detail"]')
    expect(open, '自检：归档详情入口命中 > 0').not.toBeNull()
    fireEvent.click(open as HTMLButtonElement)
    expect(q('[data-review-section="task"]')?.textContent, '归档任务正文').toContain('归档任务正文')
    expect(q('[data-review-section="report"]')?.textContent, '归档汇报正文').toContain('归档汇报正文')
    expect(q('[data-review-meta] [data-review-field="elapsed"]')?.textContent, '抽屉耗时').toBe('02:05')

    const jump = card?.querySelector('[data-jump-session]') as HTMLButtonElement | null
    expect(jump, '归档详情保留跳转').not.toBeNull()
    expect(jump?.disabled, '归档详情允许跳转（allowJump）').toBe(false)
    fireEvent.click(jump as HTMLButtonElement)
    expect(onNavigate, '归档跳转 = 真实子会话 id').toHaveBeenCalledWith('cur_a')

    fireEvent.click(q('[data-card-close]') as HTMLElement)
    expect(q('[data-cluster-card]'), '关闭归档卡后卡片消失').toBeNull()
    expect(onSelectedChange, '关闭后 selectedId 清空').toHaveBeenLastCalledWith(null)

    // 红先证（反事实）：归档详情若可终止，本断言必抛
    expect(() => expect(q('[data-cluster-action="terminate"]')).not.toBeNull()).toThrow()
  })
})

