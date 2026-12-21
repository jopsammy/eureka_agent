/**
 * P5（2026-11-22）：NodeDetailCard memo + detail 通道分流（默认 ON）对照臂。
 *
 * 判据：
 * - memo：同 node 值 + 同 detail 值 + 同可见 props ⇒ 跳过重渲染；值变 ⇒ 1 次；
 *   未知 detail 字段身份变化 ⇒ 保守 false（1 次）；旧行为对照（未 memo 的 Impl）必 1 次。
 * - 分流 ON：detail 更新时紧急提交卡片 render 计数不变（旧 detail），延迟 flush 后 +1；
 *   最终显示终态 detail（不丢详情）。
 * - 分流 OFF：紧急提交即 +1（旧行为），后台延迟渲染被 memo 命中（不再 +1）。
 *
 * 观测面：mock 模块12 `ClusterTreeReviewDrawer`（NodeDetailCard 每次提交必渲染它），
 * 以替身组件的 `useEffect` 调用计数作为「卡片实际提交」的独立计数（渲染期 hook 计数会被并发
 * 渲染的丢弃重试放大，不能用于本判据；Profiler 会把 memo bailout 也记为 subtree update）。
 */
import { act, type ReactElement, useState } from 'react'
import { flushSync } from 'react-dom'
import { createRoot, type Root } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const probe = vi.hoisted(() => ({ commits: 0 }))

vi.mock('../view/ClusterTreeReviewDrawer', async () => {
  const { createElement, useEffect } = await import('react')
  return {
    ClusterTreeReviewDrawer: () => {
      useEffect(() => {
        probe.commits += 1
      })
      return createElement('div', { 'data-test-review-drawer': 'true' })
    },
    renderMarkdown: (text: string) => text
  }
})

import { useDeferredValue } from 'react'

import { buildClusterTree } from '../domain/clusterTree'
import { NodeDetailCard, NodeDetailCardImpl } from '../view/NodeDetailCard'
import type { ClusterChildDetail, NodeDetailSource } from '../view/types'

let container: HTMLDivElement
let root: Root

beforeEach(() => {
  ;(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true
  probe.commits = 0
  delete (globalThis as { __eureka_p5_detail_defer?: unknown }).__eureka_p5_detail_defer
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
})

afterEach(() => {
  act(() => root.unmount())
  container.remove()
  document.body.innerHTML = ''
  delete (globalThis as { __eureka_p5_detail_defer?: unknown }).__eureka_p5_detail_defer
})

const render = (element: ReactElement): void => {
  act(() => {
    root.render(element)
  })
}

const q = (selector: string): HTMLElement | null => document.querySelector(selector) as HTMLElement | null

const noop = (): void => undefined

const makeVm = (childState: 'succeeded' | 'failed' = 'succeeded') =>
  buildClusterTree({
    rootId: 'root',
    nodes: [
      { id: 'root', parentId: null, displayName: '主会话' },
      { id: 'child-1', parentId: 'root', displayName: '子任务' }
    ],
    stateOf: (id) => (id === 'child-1' ? childState : 'succeeded')
  })

const vm = makeVm('succeeded')

const detail = (over: Partial<NodeDetailSource> = {}): NodeDetailSource => ({
  task: '执行任务',
  decision: '最终汇报',
  decisionSource: 'block',
  anchorPath: '/tmp/evidence.md',
  createdAt: '2026-11-22T00:00:00.000Z',
  tools: 3,
  lastCommand: 'ping',
  termination: { reason: '方向调整', reasonCode: 'direction_drift' },
  ...over
})

const childDetail = (over: Partial<ClusterChildDetail> = {}): ClusterChildDetail => ({
  status: 'ready',
  task: '执行任务',
  report: '最终汇报',
  tools: 3,
  elapsedMs: 7000,
  startedAt: '2026-11-22T00:00:00.000Z',
  endedAt: '2026-11-22T00:00:07.000Z',
  source: 'message',
  error: null,
  lastTool: 'bash · ping',
  ...over
})

describe('P5 NodeDetailCard memo（值比较）', () => {
  it('旧行为对照（Impl 未 memo）：同值新 detail 对象仍重渲染（+1）', () => {
    render(<NodeDetailCardImpl node={vm.nodes['child-1']} vm={vm} detail={detail()} onClose={noop} />)
    expect(probe.commits, '自检：首次渲染计数 > 0').toBe(1)
    render(<NodeDetailCardImpl node={vm.nodes['child-1']} vm={vm} detail={detail()} onClose={noop} />)
    expect(probe.commits, '未 memo ⇒ 同值也重渲染').toBe(2)

    // 红先证（反事实）：若 Impl 也跳过，本断言必抛
    expect(() => expect(probe.commits).toBe(1)).toThrow()
  })

  it('memo：同 detail 值（新对象）+ 新 vm 身份但可见值相同 ⇒ 跳过（0 次额外）', () => {
    render(<NodeDetailCard node={vm.nodes['child-1']} vm={vm} detail={detail()} onClose={noop} />)
    const base = probe.commits
    const vm2 = makeVm('succeeded')
    render(<NodeDetailCard node={vm2.nodes['child-1']} vm={vm2} detail={detail()} onClose={noop} />)
    expect(probe.commits, '值相同 ⇒ memo 命中，不重渲染').toBe(base)

    // 红先证（反事实）：若按 vm 身份破 memo，本断言必抛
    expect(() => expect(probe.commits).toBe(base + 1)).toThrow()
  })

  it('memo：detail 值变 ⇒ +1，且卡片显示终态 detail', () => {
    render(<NodeDetailCard node={vm.nodes['child-1']} vm={vm} detail={detail({ tools: 3 })} onClose={noop} />)
    const base = probe.commits
    render(<NodeDetailCard node={vm.nodes['child-1']} vm={vm} detail={detail({ tools: 7 })} onClose={noop} />)
    expect(probe.commits, '值变 ⇒ 1 次重渲染').toBe(base + 1)
    expect(q('[data-card-field="tools"]')?.textContent, '最终一致：显示新 detail').toBe('7')
  })

  it('memo：node state 值变 ⇒ +1（状态必须可见）', () => {
    render(<NodeDetailCard node={vm.nodes['child-1']} vm={vm} detail={detail()} onClose={noop} />)
    const base = probe.commits
    const failed = makeVm('failed')
    render(<NodeDetailCard node={failed.nodes['child-1']} vm={failed} detail={detail()} onClose={noop} />)
    expect(probe.commits, 'node 值变 ⇒ 1 次重渲染').toBe(base + 1)
    expect(q('[data-card-state="failed"]'), '状态标签已更新').not.toBeNull()
  })

  it('memo：未知 detail 字段对象身份变 ⇒ 保守 false ⇒ +1', () => {
    const withUnknown = (value: number): NodeDetailSource =>
      ({ ...detail(), __futureField: { value } }) as unknown as NodeDetailSource
    render(<NodeDetailCard node={vm.nodes['child-1']} vm={vm} detail={withUnknown(1)} onClose={noop} />)
    const base = probe.commits
    render(<NodeDetailCard node={vm.nodes['child-1']} vm={vm} detail={withUnknown(1)} onClose={noop} />)
    expect(probe.commits, '未知对象字段身份不同 ⇒ 保守重渲染').toBe(base + 1)
  })

  it('memo：childDetail 值变 ⇒ +1；值相同 ⇒ 跳过', () => {
    render(<NodeDetailCard node={vm.nodes['child-1']} vm={vm} childDetail={childDetail({ tools: 3 })} onClose={noop} />)
    const base = probe.commits
    render(<NodeDetailCard node={vm.nodes['child-1']} vm={vm} childDetail={childDetail({ tools: 3 })} onClose={noop} />)
    expect(probe.commits, 'childDetail 同值 ⇒ 跳过').toBe(base)
    render(<NodeDetailCard node={vm.nodes['child-1']} vm={vm} childDetail={childDetail({ tools: 7 })} onClose={noop} />)
    expect(probe.commits, 'childDetail 值变 ⇒ +1').toBe(base + 1)
  })
})

// ============ 分流组合臂（与 ClusterTreePanelHost 的同构接线：开关 + useDeferredValue） ============

const Harness = ({ detail: next }: { detail: ClusterChildDetail }) => {
  const enabled = (globalThis as { __eureka_p5_detail_defer?: unknown }).__eureka_p5_detail_defer !== false
  const deferred = useDeferredValue(next)
  const shown = enabled ? deferred : next
  return <NodeDetailCard node={vm.nodes['child-1']} vm={vm} childDetail={shown} onClose={noop} />
}

let setHarnessDetail: ((next: ClusterChildDetail) => void) | null = null

const HarnessRoot = () => {
  const [next, setNext] = useState<ClusterChildDetail>(childDetail({ tools: 3 }))
  setHarnessDetail = setNext
  return <Harness detail={next} />
}

const flushHarnessUpdate = (next: ClusterChildDetail): { urgentRenders: number; urgentTools: string | null } => {
  let urgentRenders = -1
  let urgentTools: string | null = null
  act(() => {
    flushSync(() => setHarnessDetail?.(next))
    urgentRenders = probe.commits
    urgentTools = q('[data-card-field="tools"]')?.textContent ?? null
  })
  return { urgentRenders, urgentTools }
}

describe('P5 detail 通道分流（默认 ON / OFF 回滚）', () => {
  it('ON：紧急提交卡片不重渲染（旧 detail），延迟 flush 后 +1，最终一致', async () => {
    render(<HarnessRoot />)
    expect(probe.commits, '自检：初始提交 1 次').toBe(1)
    expect(q('[data-card-field="tools"]')?.textContent).toBe('3')

    const urgent = flushHarnessUpdate(childDetail({ tools: 7, lastTool: 'bash · echo done' }))
    expect(urgent.urgentRenders, '紧急提交：旧 detail + memo 命中 ⇒ 计数不变').toBe(1)
    expect(urgent.urgentTools, '紧急提交仍显示旧 detail').toBe('3')

    await act(async () => {
      await Promise.resolve()
    })
    expect(probe.commits, '延迟 flush 后 +1').toBe(2)
    expect(q('[data-card-field="tools"]')?.textContent, '最终显示终态 detail').toBe('7')
    expect(q('[data-card-field="lastTool"]')?.textContent, '最后工具也更新（不丢详情）').toContain('echo done')

    // 红先证（反事实）：若紧急提交也重渲染，本断言必抛
    expect(() => expect(urgent.urgentRenders).toBe(2)).toThrow()
  })

  it('OFF：紧急提交即 +1（旧行为），后台延迟渲染被 memo 命中（不再 +1）', async () => {
    ;(globalThis as { __eureka_p5_detail_defer?: unknown }).__eureka_p5_detail_defer = false
    render(<HarnessRoot />)
    expect(probe.commits).toBe(1)

    const urgent = flushHarnessUpdate(childDetail({ tools: 7, lastTool: 'bash · echo done' }))
    expect(urgent.urgentRenders, 'OFF：紧急提交直接重渲染（旧行为 +1）').toBe(2)
    expect(urgent.urgentTools).toBe('7')

    await act(async () => {
      await Promise.resolve()
    })
    expect(probe.commits, '后台渲染同值 ⇒ memo 命中，不再 +1').toBe(2)
    expect(q('[data-card-field="tools"]')?.textContent).toBe('7')
  })
})
