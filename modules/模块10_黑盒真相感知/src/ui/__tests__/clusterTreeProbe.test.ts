/**
 * 通道 A（2026-10-25）：集群树 UI 观测面 DOM 读数（模块12 add-only 机判锚）。
 *
 * 判据（机械、非开放描述）：
 * - 面板打开且有节点 → clusterTree 的 nodeCount/runningCount/terminatedCount/
 *   terminalFactsCount/archivedSnapshotCount/buckets 与 DOM 属性逐一等值；
 * - 面板关闭 → open=false 且 nodeCount=0（不得残留/伪造节点）；
 * - 锚点完全缺席 → 返回 null（上报器不写键，I3 诚实）。
 *
 * 红先证（反事实）：实现前 `readClusterTree` 不存在 → 本文件 collect 期红；
 * 关闭态用例的 `not.toBe(open.nodeCount)` 即反事实断言——若实现恒返回打开态读数或
 * 伪造节点，该断言必红。
 */
import { describe, expect, it } from 'vitest'

import { readClusterTree, type ClusterTreeDomLike } from '../clusterTreeProbe'

type Attrs = Record<string, string | undefined>

class FakeElement {
  constructor(
    private readonly attrs: Attrs,
    private readonly children: FakeElement[] = []
  ) {}

  getAttribute(name: string): string | null {
    const v = this.attrs[name]
    return v === undefined ? null : v
  }

  querySelector(selector: string): FakeElement | null {
    return this.collect(selector)[0] ?? null
  }

  querySelectorAll(selector: string): FakeElement[] {
    return this.collect(selector)
  }

  private collect(selector: string): FakeElement[] {
    const out: FakeElement[] = []
    const walk = (el: FakeElement): void => {
      if (matches(el, selector)) out.push(el)
      for (const c of el.children) walk(c)
    }
    for (const c of this.children) walk(c)
    return out
  }
}

const ATTR_RE = /\[([^=\]]+)(?:="([^"]*)")?\]/g

function matches(el: FakeElement, selector: string): boolean {
  const parts = selector.match(ATTR_RE)
  if (parts === null) return false
  for (const part of parts) {
    const m = /\[([^=\]]+)(?:="([^"]*)")?\]/.exec(part)
    if (m === null) return false
    const value = el.getAttribute(m[1])
    if (m[2] === undefined) {
      if (value === null) return false
    } else if (value !== m[2]) {
      return false
    }
  }
  return true
}

function node(attrs: Attrs): FakeElement {
  return new FakeElement(attrs)
}

function openPanelDoc(): ClusterTreeDomLike {
  const trigger = new FakeElement({
    'data-cluster-tree-trigger': 'active',
    'data-cluster-tree-open': 'true',
    'data-cluster-tree-breathing': 'true',
    title: '集群树'
  })
  const panelRoot = new FakeElement(
    { 'data-cluster-panel-root': 'true' },
    [
      node({
        'data-cluster-node': 'session_root',
        'data-cluster-depth': '0',
        'data-cluster-bucket': 'running'
      }),
      node({
        'data-cluster-node': 'session_child_1',
        'data-cluster-depth': '1',
        'data-cluster-bucket': 'running',
        'data-cluster-terminated': 'false',
        'data-selected': '1'
      }),
      node({
        'data-cluster-node': 'session_child_2',
        'data-cluster-depth': '1',
        'data-cluster-bucket': 'terminated',
        'data-cluster-terminated': 'true'
      }),
      new FakeElement({ 'data-archive-history-count': '4' })
    ]
  )
  const panel = new FakeElement({ 'data-cluster-tree-panel': 'shell' }, [panelRoot])
  return new FakeElement({}, [trigger, panel])
}

function closedPanelDoc(): ClusterTreeDomLike {
  const trigger = new FakeElement({
    'data-cluster-tree-trigger': 'idle',
    'data-cluster-tree-open': 'false',
    'data-cluster-tree-breathing': 'false',
    title: '集群树'
  })
  return new FakeElement({}, [trigger])
}

describe('clusterTreeProbe：面板打开读数与 DOM 一致', () => {
  it('节点/桶/终止事实/归档计数/选中态逐项对齐锚点', () => {
    const r = readClusterTree(openPanelDoc())
    expect(r).not.toBeNull()
    expect(r!.present).toBe(true)
    expect(r!.open).toBe(true)
    expect(r!.triggerState).toBe('active')
    expect(r!.triggerTip).toBe('集群树')
    expect(r!.activeRootId).toBe('session_root')
    expect(r!.nodeCount).toBe(3)
    expect(r!.runningCount).toBe(2)
    expect(r!.terminatedCount).toBe(1)
    expect(r!.terminalFactsCount).toBe(1)
    expect(r!.archivedSnapshotCount).toBe(4)
    expect(r!.selectedNodeId).toBe('session_child_1')
    expect(r!.buckets).toEqual({
      running: 2,
      blocked: 0,
      requested: 0,
      completed: 0,
      terminated: 1,
      unknown: 0
    })
  })

  it('重复锚点（外框 + 行）按节点 id 去重，不重复计数', () => {
    const trigger = new FakeElement({ 'data-cluster-tree-open': 'true' })
    const panelRoot = new FakeElement(
      { 'data-cluster-panel-root': 'true' },
      [
        new FakeElement({ 'data-cluster-node': 'ses_a', 'data-cluster-depth': '0' }, [
          node({ 'data-cluster-node': 'ses_a', 'data-cluster-bucket': 'running' })
        ]),
        node({ 'data-cluster-node': 'ses_b', 'data-cluster-depth': '1', 'data-cluster-bucket': 'completed' })
      ]
    )
    const r = readClusterTree(new FakeElement({}, [trigger, new FakeElement({ 'data-cluster-tree-panel': 'shell' }, [panelRoot])]))
    expect(r!.nodeCount).toBe(2)
    expect(r!.buckets.running).toBe(1)
    expect(r!.buckets.completed).toBe(1)
    expect(r!.activeRootId).toBe('ses_a')
  })
})

describe('clusterTreeProbe：面板关闭不伪造节点', () => {
  it('open=false 且 nodeCount=0；反事实断言：不得等于打开态读数', () => {
    const open = readClusterTree(openPanelDoc())!
    const closed = readClusterTree(closedPanelDoc())!
    expect(closed.present).toBe(false)
    expect(closed.open).toBe(false)
    expect(closed.triggerState).toBe('idle')
    expect(closed.nodeCount).toBe(0)
    expect(closed.runningCount).toBe(0)
    expect(closed.terminatedCount).toBe(0)
    expect(closed.terminalFactsCount).toBe(0)
    expect(closed.archivedSnapshotCount).toBe(0)
    expect(closed.selectedNodeId).toBeNull()
    // 反事实：若实现残留/伪造打开态节点，本断言必红
    expect(closed.nodeCount).not.toBe(open.nodeCount)
  })
})

describe('clusterTreeProbe：诚实缺席', () => {
  it('集群树 UI 锚点完全不存在 → null（不写键）', () => {
    expect(readClusterTree(new FakeElement({}))).toBeNull()
    expect(readClusterTree(null)).toBeNull()
  })
})
