/** H-13a · 纯逻辑测试：状态机、场景、五视图布局差异、错误/空态。 */
import { describe, expect, it } from 'vitest'
import {
  buildScene,
  buildSceneSafe,
  badgeValues,
  budgetLabel,
  layoutFor,
  layoutKindFor,
  setView,
  setZoom,
  drillDown,
  createUiState,
  selectRenderSnapshot,
  isArchiveRender
} from '../index'
import { makeArchiveSnapshot, makeEmptySnapshot, makeSnapshot } from './fixtures'

describe('state machine', () => {
  it('defaults to constellation/far and rejects invalid values', () => {
    const state = createUiState()
    expect(state.view).toBe('constellation')
    expect(state.zoom).toBe('far')
    expect(state.selectedId).toBeNull()
    expect(() => setView(state, 'bogus' as never)).toThrow(/unknown view/)
    expect(() => setZoom(state, 'micro' as never)).toThrow(/unknown zoom/)
  })

  it('drill-down chooses mid for top-level and near for members, with trail', () => {
    const top = drillDown(createUiState(), { id: 'cluster:a', label: 'a', kind: 'cluster' })
    expect(top.zoom).toBe('mid')
    const member = drillDown(top, { id: 'anchor:x@1', label: 'x', kind: 'anchor' })
    expect(member.zoom).toBe('near')
    expect(member.trail.map((entry) => entry.id)).toEqual(['cluster:a', 'anchor:x@1'])
  })
})

describe('scene projection', () => {
  const snapshot = makeSnapshot()

  it('passes H-09 fields through without recomputation', () => {
    let state = createUiState({ zoom: 'near' })
    state = drillDown(state, { id: 'anchor:a1@1', label: 'a1', kind: 'anchor' })
    const scene = buildScene(snapshot, state, { width: 1000, height: 620 })
    expect(scene.detail?.claim).toBe('a1')
    expect(scene.detail?.evidence).toEqual(['evidence/one.md'])
    expect(scene.detail?.root).toBe('sha256:test-root')
    expect(scene.push?.meaning).toBe(snapshot.push.meaning)
    expect(scene.push?.action).toBe(snapshot.push.action)
    expect(scene.root).toBe('sha256:test-root')
  })

  it('far zoom shows only top-level, mid includes hot/conflict members', () => {
    const far = buildScene(snapshot, createUiState(), { width: 1000, height: 620 })
    expect(far.nodes.every((node) => ['cluster', 'scope', 'owner', 'rollback_epoch'].includes(node.kind))).toBe(true)
    const mid = buildScene(snapshot, setZoom(createUiState(), 'mid'), { width: 1000, height: 620 })
    expect(mid.nodes.some((node) => node.kind === 'anchor')).toBe(true)
  })

  it('view missing returns explicit error scene with zero nodes', () => {
    const broken = makeSnapshot()
    // @ts-expect-error 故意移除 task 视图（红侧价值）
    delete broken.views.task
    const scene = buildSceneSafe(broken, setView(createUiState(), 'task'), { width: 900, height: 560 })
    expect(scene.error?.kind).toBe('view_missing')
    expect(scene.nodes).toEqual([])
    expect(scene.edges).toEqual([])
    expect(badgeValues(scene).unknown).toBe(true)
    expect(budgetLabel(scene.budget)).toContain('不可判定')
  })

  it('empty projection is explicit, not a fabricated cluster', () => {
    const empty = makeEmptySnapshot()
    const scene = buildSceneSafe(empty, createUiState(), { width: 1000, height: 620 })
    expect(scene.empty.is).toBe(true)
    expect(scene.nodes).toEqual([])
    expect(empty.counts.active).toBe(0)
  })

  it('archive projection is preferred over empty active views and shown in full', () => {
    const archive = makeArchiveSnapshot(86)
    expect(archive.views.constellation.nodes).toHaveLength(0)
    expect(archive.archive?.views.constellation.nodes).toHaveLength(87)
    expect(isArchiveRender(archive)).toBe(true)
    expect(isArchiveRender(makeEmptySnapshot())).toBe(false)
    const render = selectRenderSnapshot(archive)
    expect(render.views.constellation.node_count).toBe(87)
    const scene = buildScene(render, createUiState(), { width: 1000, height: 620 })
    expect(scene.archived).toBe(true)
    expect(scene.archiveTotal).toBe(86)
    expect(scene.archiveRoot).toBe(archive.archive?.root)
    expect(scene.nodes).toHaveLength(87)
    expect(scene.nodes.filter((node) => node.kind === 'anchor')).toHaveLength(86)
    expect(scene.nodes.filter((node) => node.kind === 'cluster')).toHaveLength(1)
    expect(scene.empty.is).toBe(false)
  })

  it('critical/conflict/rollback are highlighted from graph fields', () => {
    const mid = buildScene(makeSnapshot(), setZoom(createUiState(), 'mid'), { width: 1000, height: 620 })
    expect(mid.nodes.find((node) => node.id === 'cluster:alpha::closure')?.critical).toBe(true)
    expect(mid.nodes.find((node) => node.id === 'cluster:alpha::closure')?.conflict).toBe(true)
    const time = buildScene(
      makeSnapshot(),
      setView(createUiState(), 'time'),
      { width: 1000, height: 620 }
    )
    expect(time.nodes.some((node) => node.rollback)).toBe(true)
  })
})

describe('five views use different geometry', () => {
  const snapshot = makeSnapshot()

  it('maps each view to a distinct layout kind', () => {
    const kinds = ['constellation', 'task', 'evidence', 'time', 'responsibility'].map((view) =>
      layoutKindFor(view as never)
    )
    expect(new Set(kinds).size).toBe(5)
  })

  it('task is layered (columns share x), evidence is bipartite (evidence at right)', () => {
    const taskGraph = snapshot.views.task
    const task = layoutFor('task', taskGraph, taskGraph.nodes, { width: 1000, height: 620 })
    const a1 = task.get('anchor:a1@1')!
    const c1 = task.get('cluster:alpha::closure')!
    expect(a1.x).toBeGreaterThan(c1.x)

    const evidenceGraph = snapshot.views.evidence
    const evidence = layoutFor('evidence', evidenceGraph, evidenceGraph.nodes, {
      width: 1000,
      height: 620
    })
    const ev = evidence.get('evidence:evidence/one.md')!
    const anchor = evidence.get('anchor:a1@1')!
    expect(ev.x).toBeGreaterThan(anchor.x)
  })

  it('time spreads by timestamp, responsibility groups by owner', () => {
    const timeGraph = snapshot.views.time
    const time = layoutFor('time', timeGraph, timeGraph.nodes, { width: 1000, height: 620 })
    expect(time.get('anchor:a1@1')!.x).toBeLessThan(time.get('anchor:a2@1')!.x)

    const respGraph = snapshot.views.responsibility
    const resp = layoutFor('responsibility', respGraph, respGraph.nodes, {
      width: 1000,
      height: 620
    })
    const human = resp.get('owner:human:jopsa')!
    const gn004 = resp.get('owner:gn004:reviewer')!
    expect(human.x).not.toBe(gn004.x)
    expect(resp.get('anchor:a1@1')!.x).toBe(human.x)
    expect(resp.get('anchor:a2@1')!.x).toBe(gn004.x)
  })

  it('constellation is not the same geometry as the other four', () => {
    const points = new Set<string>()
    for (const view of ['constellation', 'task', 'evidence', 'time', 'responsibility'] as const) {
      const graph = snapshot.views[view]
      const layout = layoutFor(view, graph, graph.nodes, { width: 1000, height: 620 })
      const key = [...layout.entries()]
        .map(([id, point]) => `${id}:${Math.round(point.x)},${Math.round(point.y)}`)
        .join('|')
      points.add(key)
    }
    expect(points.size).toBe(5)
  })
})
