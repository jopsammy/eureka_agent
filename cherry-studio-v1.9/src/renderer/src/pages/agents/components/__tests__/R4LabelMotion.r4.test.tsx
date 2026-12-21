/**
 * W1-β / G4 / R4-3（标签求解 / 动效 / 背景）—— browser 组件测试（真实 Chromium headless）。
 *
 * 契约真相源：
 * - `test_reports/f27/r4/G4_GROUP_CONTRACT.md` §二（双命名）/§五（标签求解·跟手·预算）/§六（动效·背景·静止）
 * - `test_reports/f27/redesign/v10.3-frozen/index.html`：88-103（label 样式）/525-540（bg）/
 *   568-571（reduced）/1602-1645（estWidth·truncate·tier·score·computeBudget）/1698-1930
 *   （placeOnRail·schedule·solveLabels·updateLabelPositions 同一 tick）/1393-1443（updateBgFx 20 微立方 + 3 等高线）
 * - `test_reports/f27/v10_3_contract/m13/fixtures.json`：F-C7-LABEL-BUDGET-1600-01 / -1100-01 /
 *   F-C7-FOLLOW-2PX-01 / F-C7-PERSISTENT-LABELS-NEG-01 / F-C7-190MS-BLANK-NEG-01 /
 *   F-C8-RUNNING-MOTION-01 / F-C8-IDLE-STATIC-01 / F-C8-REDUCED-MOTION-01 / F-C8-LEAK-NEG-01
 * - `dom_anchors.json`：DOM-FOLLOW-DX/DY、DOM-LABEL-BUDGET/COUNT、DOM-HIGHLIGHT-SWEEP/ORBIT-ARC、
 *   DOM-FRESH、P-DOM-LABEL
 *
 * 机测纪律（AGENTS.md §4.13）：每案先断言目标锚点命中 > 0（器械自检）；文末红先证以反事实断言
 * 期望 `AssertionError`（判据非恒真）；用例结束复位 viewport / reduced-motion 媒体。
 *
 * 红先证（两跑制）：本文件先于实现落盘 → `red/R4-3_label_red.log`（AssertionError）→ 实现后
 * 全绿 → `green/R4-3_label_green.log`。
 */
import { page } from '@vitest/browser/context'
import { cleanup, fireEvent, render, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { layoutClusterIso } from '@renderer/services/subagent/clusterIso'
import { labelBudgetFor } from '@renderer/services/subagent/labelSolver'
import { buildClusterTree, layoutClusterTree, type ClusterTreeVM } from '@renderer/services/subagent/clusterTree'
import type { SubagentState } from '@renderer/services/subagent/subagentState'

import { ClusterTreeCanvas, clusterFsSnapshot, toggleClusterFs } from '../ClusterTreeCanvas'
import ClusterTreePanel from '../ClusterTreePanel'

const mocks = vi.hoisted(() => ({ emit: vi.fn(), on: vi.fn(() => vi.fn()) }))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT' },
  EventEmitter: { emit: mocks.emit, on: mocks.on }
}))

/**
 * 树夹具：root → 若干分组 → 叶子。
 * `groups=6, leaves=43` ⇒ 50 节点（≥44，1632 口径大样本）；`groups=5, leaves=20` ⇒ 26 节点（1100 口径）。
 */
const makeTree = (groups: number, leaves: number, stateOf: (id: string) => SubagentState): ClusterTreeVM => {
  const nodes: { id: string; parentId: string | null; displayName: string }[] = [
    { id: 'root', parentId: null, displayName: '主会话' }
  ]
  for (let g = 0; g < groups; g += 1) nodes.push({ id: `g${g}`, parentId: 'root', displayName: `分组 ${g}` })
  for (let i = 0; i < leaves; i += 1) {
    nodes.push({ id: `c${i}`, parentId: `g${i % groups}`, displayName: `子任务 ${i}` })
  }
  return buildClusterTree({ rootId: 'root', nodes, stateOf })
}

/** 1600 大样本：混合状态（异常 5 个，forced 远小于 target）。 */
const bigTree = (): ClusterTreeVM =>
  makeTree(6, 43, (id) => {
    if (id === 'root' || id === 'g0') return 'running'
    if (id === 'c0' || id === 'c1') return 'blocked'
    if (id === 'c2' || id === 'c3') return 'failed'
    if (id === 'c4') return 'cancelled'
    return 'succeeded'
  })

/** 1100 口径：26 节点（visibleCount ≤32 ⇒ 密度 0.72）。 */
const midTree = (): ClusterTreeVM =>
  makeTree(5, 20, (id) => {
    if (id === 'root') return 'running'
    if (id === 'c0') return 'blocked'
    if (id === 'c1') return 'failed'
    return 'succeeded'
  })

/** running 恰好 5 个（含根），其余 completed。 */
const runningTree = (): ClusterTreeVM =>
  makeTree(3, 12, (id) => {
    if (id === 'root' || id === 'g0' || id === 'c0' || id === 'c1' || id === 'c2') return 'running'
    return 'succeeded'
  })

/** 全 completed（idle / 静止口径）。 */
const settledTree = (): ClusterTreeVM => makeTree(3, 12, () => 'succeeded')

const renderPanel = (vm: ClusterTreeVM) => {
  const layout = layoutClusterTree(vm)
  const view = render(<ClusterTreePanel vm={vm} layout={layout} />)
  expect(document.querySelectorAll('[data-cluster-node]').length, '自检：树节点确实渲染').toBeGreaterThan(0)
  return { vm, layout, ...view }
}

const renderCanvas = (vm: ClusterTreeVM, focusMs = 320) => {
  const layout = layoutClusterTree(vm)
  const iso = layoutClusterIso(vm)
  const points = new Map<string, any>(iso.nodes.map((point) => [point.id, point]))
  const view = render(
    <ClusterTreeCanvas
      vm={vm}
      layout={layout}
      iso={iso}
      points={points}
      onActivate={() => undefined}
      confirmId={null}
      onRequestConfirm={() => undefined}
      onCloseConfirm={() => undefined}
      focusMs={focusMs}
    />
  )
  expect(document.querySelectorAll('[data-cluster-node]').length, '自检：画布节点确实渲染').toBeGreaterThan(0)
  return { vm, iso, points, ...view }
}

const q = <T extends Element = HTMLElement>(selector: string): T | null => document.querySelector(selector) as T | null
const qa = (selector: string): Element[] => Array.from(document.querySelectorAll(selector))
const nodeEl = (id: string): HTMLElement | null => q<HTMLElement>(`[data-cluster-node="${id}"]`)

const fullscreen = (): void => {
  const toggle = q<HTMLElement>('[data-cluster-fs-toggle]')
  expect(toggle, '自检：全屏开关锚点命中 > 0').not.toBeNull()
  fireEvent.click(toggle as HTMLElement)
}

/** `prefers-reduced-motion` 注入（`page.emulateMedia` 在 renderer-browser provider 不保证可用）。 */
const reducedRestores: (() => void)[] = []
const injectReducedMotion = (): void => {
  const original = window.matchMedia
  window.matchMedia = ((query: string) =>
    ({
      matches: /prefers-reduced-motion:\s*reduce/.test(query),
      media: query,
      onchange: null,
      addListener: () => undefined,
      removeListener: () => undefined,
      addEventListener: () => undefined,
      removeEventListener: () => undefined,
      dispatchEvent: () => false
    }) as unknown as MediaQueryList) as unknown as typeof window.matchMedia
  reducedRestores.push(() => {
    window.matchMedia = original
  })
}

beforeEach(() => {
  mocks.emit.mockReset()
  delete document.body.dataset.fs
  delete document.body.dataset.scene
})

afterEach(async () => {
  cleanup()
  while (reducedRestores.length) reducedRestores.pop()?.()
  if (clusterFsSnapshot()) toggleClusterFs()
  delete document.body.dataset.fs
  delete document.body.dataset.scene
  delete document.body.dataset.labelBudget
  delete document.body.dataset.labelCount
  delete document.body.dataset.labelForced
  delete document.body.dataset.labelOverflow
  delete document.body.dataset.motionActive
  delete document.body.dataset.idleStatic
  delete document.body.dataset.bg
  await page.viewport(1280, 900)
})

describe('R4-3-01 标签预算纯函数（冻结实测硬断言）', () => {
  it('1600×980 / 44 可见 / k=1 / 全屏 ⇒ 8/24（R5 第二批 #4 目标 ≤8）', () => {
    const budget = labelBudgetFor({ width: 1600, height: 980, visibleCount: 44, k: 1, fullscreen: true })
    expect(budget, 'F-C7-LABEL-BUDGET-1600-01').toEqual({ target: 8, cap: 24 })
  })

  it('1100×760 / 26 可见 / k=1 / 全屏 ⇒ 8/18（cap 保留，目标同样 ≤8）', () => {
    const budget = labelBudgetFor({ width: 1100, height: 760, visibleCount: 26, k: 1, fullscreen: true })
    expect(budget, 'F-C7-LABEL-BUDGET-1100-01').toEqual({ target: 8, cap: 18 })
  })

  it('非全屏 ⇒ target=0（常驻 0）；k<0.55 与 k>1.6 的档位边界可复算', () => {
    const off = labelBudgetFor({ width: 1600, height: 980, visibleCount: 44, k: 1, fullscreen: false })
    expect(off.target, 'F-C7-PERSISTENT-LABELS-NEG-01：非全屏不得常驻').toBe(0)
    expect(off.cap).toBe(24)

    const zoomedOut = labelBudgetFor({ width: 1600, height: 980, visibleCount: 44, k: 0.5, fullscreen: true })
    expect(zoomedOut.target, 'k<0.55 ⇒ target ≤12').toBeLessThanOrEqual(12)
    const zoomedIn = labelBudgetFor({ width: 1600, height: 980, visibleCount: 44, k: 2, fullscreen: true })
    expect(zoomedIn.cap, 'k>1.6 ⇒ cap+4（上限 24）').toBeLessThanOrEqual(24)
    expect(zoomedIn.target).toBeLessThanOrEqual(zoomedIn.cap)

    // 红先证（反事实）：1600 目标若被算成 23，硬断言必抛 AssertionError
    expect(() => expect(budget1600().target).toBe(23)).toThrow()
    // 红先证（反事实）：非全屏若算出常驻成员，必抛
    expect(() => expect(off.target).toBe(4)).toThrow()
  })
})

const budget1600 = () => labelBudgetFor({ width: 1600, height: 980, visibleCount: 44, k: 1, fullscreen: true })

describe('R4-3-02 1600 全屏：8/24 且渲染数受预算约束 + 仅分支根/异常（C7 / R5 #4）', () => {
  it('viewport 1600×980 + 全屏开关 ⇒ body[data-label-budget="8/24"]；[data-label] ≤ 8 且 ⊆ 分支根/异常', async () => {
    await page.viewport(1600, 980)
    renderPanel(bigTree())
    expect(qa('[data-node]').length, '自检：≥44 节点锚点命中（大样本）').toBeGreaterThanOrEqual(44)

    fullscreen()
    await waitFor(() => expect(document.body.getAttribute('data-label-budget'), 'DOM-LABEL-BUDGET').toBe('8/24'))

    const labels = qa('[data-label]')
    expect(labels.length, '自检：全屏标签层确实渲染（观测动作发生）').toBeGreaterThan(0)
    const budget = budget1600()
    console.info(`[r4-3] 1600 budget=${budget.target}/${budget.cap} rendered=${labels.length} forced=${document.body.getAttribute('data-label-forced')}`)
    expect(labels.length, 'DOM-LABEL-COUNT：≤ cap 24').toBeLessThanOrEqual(24)
    expect(labels.length, '渲染数 ≤ target（8）').toBeLessThanOrEqual(budget.target)
    expect(Number(document.body.getAttribute('data-label-count')), 'data-label-count 与 DOM 一致').toBe(labels.length)
    expect(Number(document.body.getAttribute('data-label-forced')), 'forced ≤ 8（不得 runaway）').toBeLessThanOrEqual(8)

    // 成员纪律：只有分支根（g0..g5）+ 前两个异常（c0/c1）可入选中集，无 pool 填充。
    const allowed = new Set(['g0', 'g1', 'g2', 'g3', 'g4', 'g5', 'c0', 'c1'])
    const ids = labels.map((el) => el.getAttribute('data-label') as string)
    expect(ids.every((id) => allowed.has(id)), `仅分支根/异常可常驻，实际=${ids.join(',')}`).toBe(true)
    // 分支根必须出现（6 个 depth1 子均须被强制，放置失败才可能缺）
    for (const root of ['g0', 'g1', 'g2', 'g3', 'g4', 'g5']) {
      expect(q(`[data-label="${root}"]`), `分支根 ${root} 必须常驻`).not.toBeNull()
    }
    expect(labels.every((el) => el.getAttribute('data-label-forced') === '1'), '常驻标签均来自 forced 集').toBe(true)

    // 红先证（反事实）：若渲染数超出预算 / pool 填充，必抛
    expect(() => expect(labels.length).toBe(25)).toThrow()
    expect(() => expect(qa('[data-label="c20"]').length).toBe(1)).toThrow()
  })
})

describe('R4-3-03 1100 全屏：8/18（cap 保留；目标 ≤8）', () => {
  it('viewport 1100×760 + 全屏 ⇒ data-label-budget="8/18"；[data-label] ≤ 8', async () => {
    await page.viewport(1100, 760)
    renderPanel(midTree())
    expect(qa('[data-cluster-node]').length, '自检：26 节点已渲染').toBe(26)

    fullscreen()
    await waitFor(() => expect(document.body.getAttribute('data-label-budget')).toBe('8/18'))
    const labels = qa('[data-label]')
    expect(labels.length, '自检：1100 全屏标签层确实渲染').toBeGreaterThan(0)
    console.info(`[r4-3] 1100 budget=8/18 rendered=${labels.length}`)
    expect(labels.length).toBeLessThanOrEqual(8)
    expect(labels.length).toBeLessThanOrEqual(18)
  })
})

describe('R4-3-04 非全屏：0 常驻 / hover ≤4 / 节点 hover 出卡（真实字段，P0 #11）', () => {
  it('非全屏常驻 0（即便有异常）；仅 hover 节点 ⇒ ≤4 标签 + 600ms 内 [data-hover-card]（parent/branch，无 —）', async () => {
    renderPanel(midTree())
    expect(qa('[data-label]').length, '非全屏不得常驻标签（异常也不强留）').toBe(0)

    const target = nodeEl('c0')
    expect(target, '自检：目标节点锚点命中 > 0').not.toBeNull()
    // P0 #11：只 hover 节点（不再要求先 hover 标签）。
    fireEvent.mouseEnter(target as HTMLElement)

    await waitFor(() => expect(qa('[data-label]').length).toBeGreaterThan(0))
    expect(qa('[data-label]').length, 'hover / 选中聚焦链 ≤4').toBeLessThanOrEqual(4)
    expect(q(`[data-label="c0"]`), '自检：hover 节点自身标签命中 > 0').not.toBeNull()

    await waitFor(() => expect(q('[data-hover-card]')).not.toBeNull(), { timeout: 600 })
    const card = q('[data-hover-card]')
    expect(card?.getAttribute('data-hover-card')).toBe('c0')

    // 只显示真实字段：名称/状态（标题区）+ 上级；depth>1 才有分支。
    expect(q('[data-hover-field="parent"]'), 'hover 卡上级字段必须存在').not.toBeNull()
    expect(q('[data-hover-field="parent"]')?.textContent).toBe('分组 0')
    expect(q('[data-hover-field="branch"]'), 'depth>1 节点必须有分支字段').not.toBeNull()
    expect(q('[data-hover-field="branch"]')?.textContent).toBe('分组 0')
    for (const field of ['runtime', 'tools', 'last']) {
      expect(q(`[data-hover-field="${field}"]`), `无源字段 ${field} 必须整行移除`).toBeNull()
    }
    expect(card?.textContent?.includes('—'), 'hover 卡不得出现 — 占位').toBe(false)

    // 红先证（反事实）：非全屏常驻 0 判据可红
    expect(() => expect(qa('[data-label]').length).toBe(0)).toThrow()
    expect(() => expect(card?.textContent?.includes('—')).toBe(true)).toThrow()
  })
})

describe('R4-3-05 跟手：同一 tick 重投影，误差 ≤2px，无 opacity 过渡（C7）', () => {
  it('focusMs=0 连续聚焦两节点：data-follow-error ≤2；标签不空窗；无 opacity 过渡', async () => {
    renderCanvas(midTree(), 0)

    fireEvent.click(nodeEl('c0') as HTMLElement)
    await waitFor(() => expect(qa('[data-label]').length, 'DOM-FOLLOW：首跳后标签存在').toBeGreaterThan(0))

    // 无 190ms 空窗：切换聚焦瞬间成员仍在（不是先清空再淡入）
    fireEvent.click(nodeEl('c1') as HTMLElement)
    expect(qa('[data-label]').length, 'F-C7-190MS-BLANK-NEG-01：不得出现空窗').toBeGreaterThan(0)

    await waitFor(() => {
      const errors = qa('[data-label]').map((el) => Number(el.getAttribute('data-follow-error') ?? 'NaN'))
      expect(errors.length, '自检：跟手度量锚点命中 > 0').toBeGreaterThan(0)
      expect(errors.every((value) => Number.isFinite(value) && value <= 2), 'DOM-FOLLOW-DX/DY ≤ 2px').toBe(true)
      console.info(`[r4-3] follow errors=${JSON.stringify(errors)} dx=${qa('[data-label]').map((el) => el.getAttribute('data-follow-dx')).join(',')}`)
    })

    const label = q<HTMLElement>('[data-label]')
    expect(label, '自检：标签锚点命中 > 0').not.toBeNull()
    const style = getComputedStyle(label as HTMLElement)
    expect(style.transitionDuration === '0s' || style.transitionDuration === '0s, 0s', '禁止 opacity 过渡/淡出').toBe(true)
    expect(style.transitionProperty.includes('opacity'), '标签不得有 opacity 过渡').toBe(false)
    expect(label?.getAttribute('data-follow-x'), 'DOM-FOLLOW：follow-x 必须输出').not.toBeNull()
    expect(label?.getAttribute('data-follow-dy'), 'DOM-FOLLOW：follow-dy 必须输出').not.toBeNull()

    // 红先证（反事实）：误差若被记成 3px，必抛
    expect(() => expect(Number(label?.getAttribute('data-follow-error'))).toBe(3)).toThrow()
  })
})

describe('R4-3-06 动效 gating：running live / idle 静止（C8）', () => {
  it('running 5 个 ⇒ sweep/orbit 各 5、data-motion-active="1"', () => {
    renderPanel(runningTree())
    await_microtask()
    expect(qa('[data-highlight-sweep]').length, 'DOM-HIGHLIGHT-SWEEP：running 全部有高光').toBe(5)
    expect(qa('[data-orbit-arc]').length, 'DOM-ORBIT-ARC：running 全部有环绕弧').toBe(5)
    expect(document.body.getAttribute('data-motion-active'), 'F-C8-RUNNING-MOTION-01').toBe('1')
    expect(Number(document.body.getAttribute('data-motion-flow-dots') ?? '0'), 'running 边至少 1 粒').toBeGreaterThan(0)
  })

  it('全 completed（静止语义）⇒ 环境底噪 live + 20 微立方，data-motion-active="0"、flow-dot=0', async () => {
    renderPanel(settledTree())
    await waitFor(() => expect(document.body.getAttribute('data-motion-active')).toBe('0'))
    expect(document.body.getAttribute('data-idle-static'), '语义动效静止').toBe('true')
    expect(qa('[data-flow-dot]').length, 'F-C8-IDLE-STATIC-01：静止无语义流粒子').toBe(0)
    expect(qa('[data-bg-particle]').length, '静止仍有环境底噪（P0 #10 / P1-4 A）').toBe(20)
    expect(document.body.getAttribute('data-motion-bg-particles')).toBe('20')
    expect(document.body.getAttribute('data-bg')).toBe('live')

    // 红先证（反事实）：静止态若仍有语义流粒子，必抛
    expect(() => expect(qa('[data-flow-dot]').length).toBe(1)).toThrow()
    // 红先证（反事实）：环境底噪若被误判为 0，必抛
    expect(() => expect(qa('[data-bg-particle]').length).toBe(0)).toThrow()
  })
})

describe('R4-3-07 背景：running live 20 微立方 + 3 等高线；reduced 全停（C8）', () => {
  it('running ⇒ data-bg="live"、20 个 [data-bg-particle] + 3 条 bg-line + motion-active=1', async () => {
    renderPanel(runningTree())
    await waitFor(() => expect(document.body.getAttribute('data-bg')).toBe('live'))
    expect(document.body.getAttribute('data-motion-active'), 'running 语义动效开启').toBe('1')
    expect(qa('[data-bg-particle]').length, '背景 = 20 个远距微立方').toBe(20)
    expect(qa('[data-bg-line]').length, '背景 = 3 条等高线').toBe(3)
    expect(document.body.getAttribute('data-motion-bg-particles')).toBe('20')
  })

  it('prefers-reduced-motion ⇒ 粒子/背景 0 且 data-motion-active="0"', async () => {
    injectReducedMotion()
    renderPanel(runningTree())
    await waitFor(() => expect(document.body.getAttribute('data-motion-active')).toBe('0'))
    expect(qa('[data-bg-particle]').length, 'F-C8-REDUCED-MOTION-01：reduced 不生成背景').toBe(0)
    expect(qa('[data-flow-dot]').length, 'reduced 不生成粒子').toBe(0)
    expect(document.body.getAttribute('data-motion-bg-particles')).toBe('0')
    expect(document.body.getAttribute('data-bg')).toBe('idle')
  })
})

/** 立即读 body 属性（同步 effect 已 flush；此 helper 只为可读性）。 */
const await_microtask = (): void => undefined
