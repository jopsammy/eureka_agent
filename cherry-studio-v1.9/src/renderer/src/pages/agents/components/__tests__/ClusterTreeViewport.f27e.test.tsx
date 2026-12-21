/**
 * f27 WP-E（B2/IS2）—— 集群树窗口容器（ClusterTreeViewport）测试（通道 A · browser mode 真实 Chromium）。
 *
 * 判据（checklist §二 WP-E / topology §八 WP-E）：
 * - 大 N（≥200）DOM 渲染节点数 ≤ 窗上限（`data-cluster-window-count` 与 DOM 计数一致）；
 * - 滚动 → 窗口推进（行序 = 布局切片，先序语义不变）；
 * - omitted **显式**：`count + omitted === total`，含 0 亦常驻属性 + 文案；
 * - 空树 / 单节点边界；
 * - 窗口计算稳定（纯函数同输入同输出；滚动不足一行不跳窗）。
 *
 * 性能口径：阈值由 WP-F 标定后钉死——**本套件不预设性能通过**，仅记录实测数据（console.info）。
 *
 * 器械自检：每个计数类用例先证观测动作发生（`[data-cluster-node]` 命中 > 0 / total 可读）。
 * 红先证（两跑制）：计数器用例内联反事实断言，期望 `AssertionError`（RED）+ 正向断言通过（GREEN）。
 */
import { cleanup, fireEvent, render, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'

import {
  buildClusterTree,
  layoutClusterTree,
  type ClusterTreeNodeVM,
  type ClusterTreeVM
} from '@renderer/services/subagent/clusterTree'

import ClusterTreeViewport, { computeClusterWindow, DEFAULT_CLUSTER_WINDOW_LIMIT } from '../ClusterTreeViewport'

const ROOT = 'ses-root'
const ROW_HEIGHT = 20
const VIEWPORT_HEIGHT = 200
const WINDOW_LIMIT = 12

interface Fixture {
  vm: ClusterTreeVM
  layout: ReturnType<typeof layoutClusterTree>
}

/** 夹具：root + childCount 个子会话（每 12 个成组，depth 1/2，先序稳定）。 */
const buildFixture = (childCount: number): Fixture => {
  const nodes: Array<{ id: string; parentId: string | null; displayName: string }> = []
  for (let i = 0; i < childCount; i += 1) {
    const groupStart = Math.floor(i / 12) * 12
    nodes.push({
      id: `ses-n${i}`,
      parentId: i % 12 === 0 ? ROOT : `ses-n${groupStart}`,
      displayName: `节点 ${i}`
    })
  }
  const vm = buildClusterTree({
    rootId: ROOT,
    nodes,
    stateOf: (id) => (id === ROOT ? 'running' : id.endsWith('7') ? 'failed' : 'succeeded')
  })
  return { vm, layout: layoutClusterTree(vm, { rowHeight: ROW_HEIGHT }) }
}

/** WP-B 注入替身（本组件不感知节点视觉；只证 renderItem 被调用）。 */
const renderItem = (node: ClusterTreeNodeVM) => <span data-testid={`item-${node.id}`}>{node.displayName}</span>

const viewport = (vm: ClusterTreeVM, layout: Fixture['layout'], windowLimit: number) => (
  <ClusterTreeViewport
    vm={vm}
    layout={layout}
    renderItem={renderItem}
    windowLimit={windowLimit}
    height={VIEWPORT_HEIGHT}
  />
)

const domNodes = (container: HTMLElement): HTMLElement[] =>
  Array.from(container.querySelectorAll<HTMLElement>('[data-cluster-node]'))

const viewportRoot = (container: HTMLElement): HTMLElement => {
  const el = container.querySelector<HTMLElement>('[data-cluster-viewport]')
  expect(el, '窗口容器应挂载（器械自检）').not.toBeNull()
  return el as HTMLElement
}

const omittedAnchor = (container: HTMLElement): HTMLElement => {
  const el = container.querySelector<HTMLElement>('[data-cluster-omitted]')
  expect(el, 'omitted 显式锚点应常驻（不得静默丢节点）').not.toBeNull()
  return el as HTMLElement
}

afterEach(() => {
  cleanup()
})

describe('f27 WP-E 集群树窗口容器（browser mode）', () => {
  it('大 N（240）→ DOM 节点数 ≤ 窗上限；window-count 与 DOM 计数一致（器械自检先行）', async () => {
    const { vm, layout } = buildFixture(240)
    const { container } = render(viewport(vm, layout, WINDOW_LIMIT))
    const root = viewportRoot(container)
    await waitFor(() => {
      expect(domNodes(container).length, '窗口内应有实际渲染行（观测动作发生）').toBeGreaterThan(0)
    })
    const nodes = domNodes(container)
    expect(nodes.length).toBeLessThanOrEqual(WINDOW_LIMIT)
    expect(Number(root.dataset.clusterWindowCount)).toBe(nodes.length)
    expect(Number(root.dataset.clusterWindowTotal)).toBe(241)
    // renderItem 确实被调用（非空壳窗口）
    expect(container.querySelectorAll('[data-testid^="item-"]').length).toBe(nodes.length)
  })

  it('硬上限优先于可见行数：窗上限 3 < 可见 10 行时仍只渲染 3 行（允许视口留白）', async () => {
    const { vm, layout } = buildFixture(240)
    const { container } = render(viewport(vm, layout, 3))
    const root = viewportRoot(container)
    await waitFor(() => expect(domNodes(container).length).toBeGreaterThan(0))
    expect(domNodes(container).length).toBeLessThanOrEqual(3)
    expect(Number(root.dataset.clusterWindowCount)).toBe(3)
    expect(Number(root.dataset.clusterWindowLimit)).toBe(3)
  })

  it('滚动 → 窗口推进（行序 = 布局切片；omitted 显式且守恒）', async () => {
    const { vm, layout } = buildFixture(240)
    const { container } = render(viewport(vm, layout, WINDOW_LIMIT))
    const root = viewportRoot(container)
    const scroller = container.querySelector<HTMLElement>('[data-cluster-viewport-scroller]')
    expect(scroller, '滚动容器应挂载').not.toBeNull()

    const startBefore = Number(root.dataset.clusterWindowStart)
    scroller!.scrollTop = ROW_HEIGHT * 100
    fireEvent.scroll(scroller!)

    await waitFor(() => {
      expect(Number(root.dataset.clusterWindowStart)).toBeGreaterThan(startBefore)
    })

    const start = Number(root.dataset.clusterWindowStart)
    const end = Number(root.dataset.clusterWindowEnd)
    const total = Number(root.dataset.clusterWindowTotal)
    const ids = domNodes(container).map((el) => el.getAttribute('data-cluster-node'))
    expect(ids).toEqual(layout.nodes.slice(start, end + 1).map((n) => n.id))
    expect(ids.length).toBeLessThanOrEqual(WINDOW_LIMIT)

    const omittedEl = omittedAnchor(container)
    const omitted = Number(omittedEl.dataset.clusterOmitted)
    expect(omitted).toBe(total - ids.length)
    expect(Number(omittedEl.dataset.clusterOmittedBefore)).toBe(start)
    expect(Number(omittedEl.dataset.clusterOmittedAfter)).toBe(total - 1 - end)
    expect(omittedEl.textContent).toContain('省略')
  })

  it('omitted 显式性：未裁剪时为 0 亦常驻属性 + 文案；语义数据不被窗口化改写', async () => {
    const { vm, layout } = buildFixture(10)
    const before = JSON.stringify(vm)
    const { container } = render(viewport(vm, layout, 100))
    const root = viewportRoot(container)
    await waitFor(() => expect(domNodes(container).length).toBeGreaterThan(0))

    const omittedEl = omittedAnchor(container)
    expect(omittedEl.dataset.clusterOmitted).toBe('0')
    expect(omittedEl.dataset.clusterOmittedExplicit).toBe('true')
    expect(Number(root.dataset.clusterWindowCount)).toBe(11)
    expect(omittedEl.textContent).toContain('全部显示')
    expect(JSON.stringify(vm)).toBe(before)
  })

  it('窗口计算稳定性：纯函数同输入同输出；滚动不足一行不跳窗；行序不因窗口化改变', () => {
    const input = {
      total: 241,
      scrollTop: 2000,
      viewportHeight: VIEWPORT_HEIGHT,
      rowHeight: ROW_HEIGHT,
      windowLimit: WINDOW_LIMIT
    }
    const a = computeClusterWindow(input)
    const b = computeClusterWindow(input)
    expect(a).toEqual(b)
    expect(computeClusterWindow({ ...input, scrollTop: 2004 }).start).toBe(a.start)
    expect(computeClusterWindow({ ...input, scrollTop: 2019 }).start).toBe(a.start)
    expect(a.count).toBeLessThanOrEqual(WINDOW_LIMIT)

    const { layout } = buildFixture(240)
    const grown = buildFixture(260).layout
    expect(grown.nodes.slice(0, layout.nodes.length).map((n) => n.id)).toEqual(layout.nodes.map((n) => n.id))
  })

  it('边界：空树（0 节点）→ count=0 / omitted=0 / 显式空态；单节点 → 渲染 1 行', async () => {
    const emptyVm = buildClusterTree({ rootId: '', nodes: [] })
    const emptyLayout = layoutClusterTree(emptyVm)
    const empty = render(viewport(emptyVm, emptyLayout, WINDOW_LIMIT))
    const emptyRoot = viewportRoot(empty.container)
    expect(Number(emptyRoot.dataset.clusterWindowCount)).toBe(0)
    expect(empty.container.querySelector('[data-cluster-empty="true"]')).not.toBeNull()
    expect(omittedAnchor(empty.container).dataset.clusterOmitted).toBe('0')
    expect(empty.container.querySelectorAll('[data-cluster-node]').length).toBe(0)
    empty.unmount()

    const single = buildClusterTree({ rootId: ROOT, nodes: [] })
    const singleLayout = layoutClusterTree(single, { rowHeight: ROW_HEIGHT })
    const singleRender = render(viewport(single, singleLayout, WINDOW_LIMIT))
    const singleRoot = viewportRoot(singleRender.container)
    await waitFor(() => expect(domNodes(singleRender.container).length).toBe(1))
    expect(Number(singleRoot.dataset.clusterWindowCount)).toBe(1)
    expect(omittedAnchor(singleRender.container).dataset.clusterOmitted).toBe('0')
    expect(domNodes(singleRender.container)[0].getAttribute('data-cluster-node')).toBe(ROOT)
  })

  it('器械自检 + 红先证两跑：计数判据具备区分力（反事实断言必失败）', async () => {
    const { vm, layout } = buildFixture(240)
    const { container } = render(viewport(vm, layout, WINDOW_LIMIT))
    await waitFor(() => expect(domNodes(container).length).toBeGreaterThan(0))
    const domCount = domNodes(container).length

    // 器械自检：观测动作确实发生（锚点命中数 > 0），否则红/绿均不可判定
    expect(domCount).toBeGreaterThan(0)
    // RED：反事实断言（故意错的期望）必须抛 AssertionError —— 证明判据非恒真
    expect(() => expect(domCount).toBe(WINDOW_LIMIT + 1)).toThrow()
    expect(() => expect(domCount).toBeGreaterThan(WINDOW_LIMIT)).toThrow()
    // GREEN：正向断言
    expect(domCount).toBeLessThanOrEqual(WINDOW_LIMIT)
  })

  it('实测数据记录（阈值未标定 → 不预设通过，只记录 DOM/耗时）', async () => {
    const { vm, layout } = buildFixture(1000)
    const mountStart = performance.now()
    const { container } = render(viewport(vm, layout, DEFAULT_CLUSTER_WINDOW_LIMIT))
    await waitFor(() => expect(domNodes(container).length).toBeGreaterThan(0))
    const mountMs = performance.now() - mountStart
    const domCount = domNodes(container).length

    const scroller = container.querySelector<HTMLElement>('[data-cluster-viewport-scroller]')!
    const scrollStart = performance.now()
    scroller.scrollTop = ROW_HEIGHT * 400
    fireEvent.scroll(scroller)
    await waitFor(() => expect(Number(viewportRoot(container).dataset.clusterWindowStart)).toBeGreaterThan(0))
    const scrollMs = performance.now() - scrollStart

    console.info(
      `[f27-wp-e] N=1001 windowLimit=${DEFAULT_CLUSTER_WINDOW_LIMIT} domNodes=${domCount} ` +
        `mountMs=${mountMs.toFixed(2)} scrollUpdateMs=${scrollMs.toFixed(2)}`
    )
    // 只做器械自检（数据已产出）；性能阈值判定归 WP-F 标定
    expect(domCount).toBeGreaterThan(0)
  })
})
