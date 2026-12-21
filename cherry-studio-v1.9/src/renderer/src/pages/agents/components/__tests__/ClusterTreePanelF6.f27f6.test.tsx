/**
 * f27 F6 Panel 全路径补充（browser mode）：真实 ClusterTreePanel → Iso → Viewport 大 N。
 *
 * 目的：补 GN-004 指出的「WP-E 只有独立 Viewport 测量」缺口。记录 Panel 级 mount /
 * scroll 与 DOM 窗口计数；不把该 browser 测量冒充人类帧率终审。
 */
import { fireEvent, render, waitFor } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { buildClusterTree, layoutClusterTree } from '@renderer/services/subagent/clusterTree'

import ClusterTreePanel from '../ClusterTreePanel'

const fixture = (childCount: number) => {
  const nodes = Array.from({ length: childCount }, (_, i) => ({
    id: `child-${i}`,
    parentId: 'root',
    displayName: `child ${i}`
  }))
  const vm = buildClusterTree({
    rootId: 'root',
    nodes,
    stateOf: (id) => (id === 'root' ? 'running' : iState(id))
  })
  return { vm, layout: layoutClusterTree(vm) }
}

const iState = (id: string) => (id.endsWith('7') ? 'failed' : id.endsWith('3') ? 'running' : 'succeeded')

describe('f27 F6 Panel 全路径（browser）', () => {
  it('1000 子节点走大 N fallback：DOM 窗口受控、omitted 显式、滚动后可推进', async () => {
    const { vm, layout } = fixture(1000)
    const mountStart = performance.now()
    const { container } = render(<ClusterTreePanel vm={vm} layout={layout} />)
    await waitFor(() => {
      expect(container.querySelector('[data-cluster-viewport]'), 'Panel 应进入大 N viewport').not.toBeNull()
      expect(container.querySelectorAll('[data-cluster-node]').length).toBeGreaterThan(0)
    })
    const mountMs = performance.now() - mountStart

    const viewport = container.querySelector<HTMLElement>('[data-cluster-viewport]')!
    const domCount = container.querySelectorAll('[data-cluster-node]').length
    const total = Number(viewport.dataset.clusterWindowTotal)
    const omitted = Number(container.querySelector<HTMLElement>('[data-cluster-omitted]')?.dataset.clusterOmitted)

    expect(domCount).toBeLessThanOrEqual(40)
    expect(total).toBe(1001)
    expect(omitted).toBe(total - domCount)
    // 反事实：如果窗口控制失效，DOM 数应等于 1001；必须抛错。
    expect(() => expect(domCount).toBe(1001)).toThrow()

    const scroller = container.querySelector<HTMLElement>('[data-cluster-viewport-scroller]')!
    const samples: number[] = []
    for (const offset of [500, 7000, 12000]) {
      const before = Number(viewport.dataset.clusterWindowStart)
      scroller.scrollTop = offset
      fireEvent.scroll(scroller)
      // Skip the event-delivery frame; measure one subsequent painted frame.
      samples.push(
        await new Promise<number>((resolve) =>
          requestAnimationFrame(() => {
            const t = performance.now()
            requestAnimationFrame(() => resolve(performance.now() - t))
          })
        )
      )
      await waitFor(() => expect(Number(viewport.dataset.clusterWindowStart)).toBeGreaterThan(before))
    }
    samples.sort((a, b) => a - b)
    const scrollMs = samples[1]
    console.info(
      `[f27-f6-panel] N=1001 dom=${domCount} omitted=${omitted} mountMs=${mountMs.toFixed(2)} scrollMs=${samples.map((x) => x.toFixed(2)).join('/')} median=${scrollMs.toFixed(2)}`
    )
    // Load-sensitive Panel smoke budget (3-run median); C1-strict p95 is enforced by WP-F bench.
    expect(scrollMs).toBeLessThan(50)
  })
})
