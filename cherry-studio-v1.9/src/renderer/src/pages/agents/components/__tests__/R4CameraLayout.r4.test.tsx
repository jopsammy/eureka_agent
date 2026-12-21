/**
 * W1-β / G4 / R4-2（镜头 / 布局 / 全屏 / 380）—— browser 组件测试（真实 Chromium headless）。
 *
 * 契约真相源：
 * - `test_reports/f27/r4/G4_GROUP_CONTRACT.md` §二（DOM 双命名）/§四（镜头·全屏·380）/§六（动效）
 * - `test_reports/f27/redesign/v10.3-frozen/index.html`：1168-1173（baseLFor）/1200-1272（nodeScreen /
 *   getSafeRect / applyCam / animateCam / fitCamera）/2477-2555（focusNode / returnOne / fitAll）
 * - `test_reports/f27/v10_3_contract/m13/fixtures.json`：F-C6-CLICK-FOCUS-CARD-01 /
 *   F-C9-380-NO-OVERFLOW-01 / F-C9-FULLSCREEN-01
 *
 * 判据（R4-2）：
 * - 点击 = 选中 + 聚焦 + 开卡；**不导航**（onNavigate 0 次 / emit 0 次）；
 * - 聚焦 320ms（`data-focus-ms="320"`）；`focusMs={0}` 时相机瞬时到位；
 * - 全屏 = `body[data-fs]` 切换（V10.3 为 `data-fs` 模拟，非 requestFullscreen）；
 * - 380 无横向文档溢出（容器内滚动允许）；
 * - 节点根 V10.3 canonical 属性齐全；跳转按钮 = 真实子会话 id（无回调 ⇒ 禁用 + title）。
 *
 * 机测纪律（AGENTS.md §4.13）：每案先断言目标锚点命中 > 0（器械自检）；至少两条反事实
 * 断言期望 `AssertionError`（红先证，判据非恒真）。
 */
import { page } from '@vitest/browser/context'
import { cleanup, fireEvent, render } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { layoutClusterIso } from '@renderer/services/subagent/clusterIso'
import {
  buildClusterTree,
  layoutClusterTree,
  type ClusterTreeVM
} from '@renderer/services/subagent/clusterTree'
import type { SubagentState } from '@renderer/services/subagent/subagentState'

import { ClusterTreeCanvas } from '../ClusterTreeCanvas'
import ClusterTreePanel from '../ClusterTreePanel'

const mocks = vi.hoisted(() => ({ emit: vi.fn(), on: vi.fn(() => vi.fn()) }))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT' },
  EventEmitter: { emit: mocks.emit, on: mocks.on }
}))

const STATES: Record<string, SubagentState> = {
  root: 'running',
  w1: 'running',
  w1a: 'succeeded',
  w2: 'blocked',
  w3: 'failed',
  w4: 'unknown'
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
      { id: 'w4', parentId: 'root', displayName: '未登记子会话' }
    ],
    stateOf: (id) => STATES[id]
  })

const renderPanel = (onNavigate?: (id: string) => void) => {
  const vm = makeVm()
  const layout = layoutClusterTree(vm)
  const view = render(<ClusterTreePanel vm={vm} layout={layout} onNavigate={onNavigate} />)
  expect(document.querySelectorAll('[data-cluster-node]').length, '自检：树节点确实渲染').toBeGreaterThan(0)
  return { vm, layout, ...view }
}

const renderCanvasOnly = (focusMs?: number) => {
  const vm = makeVm()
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
  return view
}

const q = <T extends Element = HTMLElement>(selector: string): T | null => document.querySelector(selector) as T | null
const nodeEl = (id: string): HTMLElement | null => q<HTMLElement>(`[data-cluster-node="${id}"]`)

/** Esc 关闭后必须落到「无卡」；同名断言在两案复用。 */
const cardInput = (): HTMLElement | null => q<HTMLElement>('[data-cluster-card]')

beforeEach(() => {
  mocks.emit.mockReset()
  delete document.body.dataset.fs
})

afterEach(async () => {
  cleanup()
  delete document.body.dataset.fs
  await page.viewport(1280, 900)
})

describe('R4-2-01 点击 = 选中 + 聚焦 + 开卡（绝不导航）', () => {
  it('点击节点 ⇒ onNavigate 0 次 / emit 0 次 / data-focused=true / 卡片同 tick 出现', () => {
    const onNavigate = vi.fn()
    renderPanel(onNavigate)
    const target = nodeEl('w1')
    expect(target, '自检：目标节点锚点命中 > 0').not.toBeNull()

    fireEvent.click(target as HTMLElement)

    expect(onNavigate, 'C6：点击不得直接导航（跳转独立）').toHaveBeenCalledTimes(0)
    expect(mocks.emit, 'C6：点击不得 emit NAVIGATE_SUBAGENT').toHaveBeenCalledTimes(0)
    expect(q('[data-cluster-node="w1"][data-focused="true"]'), '点击后目标节点必须 data-focused=true').not.toBeNull()
    expect(q('[data-cluster-node="w1"][data-selected="1"]'), '选中即聚焦：data-selected=1').not.toBeNull()
    expect(cardInput(), 'DOM-PANEL-INPUT：卡片必须与相机动画并行同 tick 出现').not.toBeNull()

    // 红先证（反事实）：点击若发生导航，本断言必抛 AssertionError
    expect(() => expect(mocks.emit).toHaveBeenCalled()).toThrow()
  })
})

describe('R4-2-02 聚焦 320ms（含 focusMs=0 瞬时）', () => {
  it('data-focus-ms="320" + 点击后相机带上目标 id 与 transform（≥1.35 倍下限）', () => {
    const { vm } = renderPanel()
    expect(vm.order.length, '自检：VM 有节点').toBeGreaterThan(1)
    fireEvent.click(nodeEl('w1') as HTMLElement)

    const camera = q<HTMLElement>('[data-camera-focus]')
    expect(camera, '自检：相机锚点命中 > 0（观测动作发生）').not.toBeNull()
    expect(camera?.getAttribute('data-camera-focus')).toBe('w1')
    expect(camera?.getAttribute('data-focus-ms')).toBe('320')
    const transform = camera?.style.transform ?? ''
    expect(transform.length, '相机 transform 必须非空').toBeGreaterThan(0)
    const scale = Number(/scale\(([\d.]+)\)/.exec(transform)?.[1] ?? '0')
    expect(scale, '点击聚焦缩放有下限 1.35（不把整图 fit 当点击结果）').toBeGreaterThanOrEqual(1.35)

    // 红先证（反事实）：320ms 口径若被写成 0/缺失，本断言必抛
    expect(() => expect(camera?.getAttribute('data-focus-ms')).toBe('0')).toThrow()
  })

  it('focusMs={0} ⇒ 相机立即到位（无过渡）', () => {
    renderCanvasOnly(0)
    fireEvent.click(nodeEl('w1a') as HTMLElement)

    const camera = q<HTMLElement>('[data-camera-focus]')
    expect(camera, '自检：相机锚点命中 > 0').not.toBeNull()
    expect(camera?.getAttribute('data-camera-focus')).toBe('w1a')
    expect(camera?.getAttribute('data-focus-ms')).toBe('0')
    expect((camera?.style.transform ?? '').length, 'focusMs=0 时 transform 必须已写入').toBeGreaterThan(0)
    expect(camera?.style.transition === '' || camera?.style.transition === 'none', '瞬时模式不得有过渡').toBe(true)
  })
})

describe('R4-2-03 全屏（data-fs 模拟）', () => {
  it('点 [data-cluster-fs-toggle] ⇒ body[data-fs=true]；再点 ⇒ false', () => {
    renderPanel()
    const toggle = q<HTMLElement>('[data-cluster-fs-toggle]')
    expect(toggle, '自检：全屏开关锚点命中 > 0').not.toBeNull()

    fireEvent.click(toggle as HTMLElement)
    expect(document.body.getAttribute('data-fs'), 'DOM-FS：进入全屏').toBe('true')
    expect(q('[data-cluster-panel-root="true"]')?.getAttribute('data-fs'), '面板根 data-fs 同步').toBe('true')

    fireEvent.click(toggle as HTMLElement)
    expect(document.body.getAttribute('data-fs'), '退出全屏').toBe('false')

    // 红先证（反事实）：退出后若仍为 true，本断言必抛
    expect(() => expect(document.body.getAttribute('data-fs')).toBe('true')).toThrow()
  })
})

describe('R4-2-04 380 无横向溢出（C9）', () => {
  it('viewport 380×760 ⇒ documentElement.scrollWidth <= 380（容器内滚动允许）', async () => {
    await page.viewport(380, 760)
    renderPanel()

    // 器械自检：渲染确实发生（锚点在 380 下仍命中 > 0）
    expect(document.querySelectorAll('[data-cluster-node]').length, '自检：380 下节点锚点命中 > 0').toBeGreaterThan(0)
    expect(q('[data-cluster-iso-stage="true"]'), '自检：画布外壳锚点命中 > 0').not.toBeNull()

    await new Promise<void>((resolve) => requestAnimationFrame(() => resolve()))
    const scrollWidth = document.documentElement.scrollWidth
    expect(scrollWidth, 'F-C9-380-NO-OVERFLOW-01：文档不得横向溢出').toBeLessThanOrEqual(380)

    // 红先证（反事实）：若有溢出（> 380），本断言必抛
    expect(() => expect(document.documentElement.scrollWidth).toBe(381)).toThrow()
  })
})

describe('R4-2-05 跳转 = 真实 eureka 子会话（无回调 ⇒ 禁用 + 说明）', () => {
  it('卡片跳转按钮 ⇒ onNavigate(node.id)；emit 0 次', () => {
    const onNavigate = vi.fn()
    renderPanel(onNavigate)
    fireEvent.click(nodeEl('w1a') as HTMLElement)

    const jump = q<HTMLButtonElement>('[data-jump-session]')
    expect(jump, '自检：跳转按钮锚点命中 > 0').not.toBeNull()
    expect(jump?.disabled, '有 onNavigate 时跳转可用').toBe(false)

    fireEvent.click(jump as HTMLButtonElement)
    expect(onNavigate, '跳转目标 = 真实子会话 id（禁止映射会话）').toHaveBeenCalledTimes(1)
    expect(onNavigate).toHaveBeenCalledWith('w1a')
    expect(mocks.emit, '跳转走宿主回调，不额外 emit').toHaveBeenCalledTimes(0)
  })

  it('无 onNavigate ⇒ 跳转禁用 + title 说明；根节点同样禁用', () => {
    renderPanel()
    fireEvent.click(nodeEl('w1') as HTMLElement)
    const jump = q<HTMLButtonElement>('[data-jump-session]')
    expect(jump, '自检：跳转按钮锚点命中 > 0').not.toBeNull()
    expect(jump?.disabled, '无宿主回调时不得伪造跳转').toBe(true)
    expect((jump?.getAttribute('title') ?? '').length, '禁用必须有 title 说明').toBeGreaterThan(0)

    fireEvent.click(nodeEl('root') as HTMLElement)
    const rootJump = q<HTMLButtonElement>('[data-jump-session]')
    expect(rootJump, '自检：根节点卡片与跳转按钮命中 > 0').not.toBeNull()
    expect(rootJump?.disabled, '根节点 = 主会话自身，无需跳转').toBe(true)
  })
})

describe('R4-2-06 节点根 V10.3 canonical 属性', () => {
  it('data-node / data-state / data-bucket / data-body-ratio=1 / data-edge-style 齐全', () => {
    renderPanel()
    const node = nodeEl('w1')
    expect(node, '自检：目标节点锚点命中 > 0').not.toBeNull()

    expect(node?.getAttribute('data-node')).toBe('w1')
    expect(node?.getAttribute('data-state')).toBe('running')
    expect(node?.getAttribute('data-bucket')).toBe('running')
    expect(node?.getAttribute('data-body-ratio')).toBe('1')
    expect(node?.getAttribute('data-edge-style')).toBe('solid')
    expect(node?.getAttribute('data-focused')).toBe('false')
    expect(node?.getAttribute('data-selected')).toBe('0')

    // 既有 data-cluster-* 不得删除（双命名并存）
    expect(node?.getAttribute('data-cluster-node')).toBe('w1')
    expect(node?.getAttribute('data-cluster-state')).toBe('running')
    expect(node?.getAttribute('data-cluster-bucket')).toBe('running')

    // dashed 语义：requested / unknown
    expect(nodeEl('w4')?.getAttribute('data-edge-style'), 'unknown ⇒ 虚线').toBe('dashed')

    // 红先证（反事实）：running 若被判为 dashed，本断言必抛
    expect(() => expect(node?.getAttribute('data-edge-style')).toBe('dashed')).toThrow()
  })
})
