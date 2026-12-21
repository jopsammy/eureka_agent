/**
 * F701-a-IS · IS-1 对象模型测试（产品 `src/domain/isObjectModel.ts`）
 *
 * 两跑制（红先证 / 变因对照）：
 * - `IS_IMPL=good`（默认）→ 断言产品实现；必须全绿。
 * - `IS_IMPL=bad` → 断言注入的**反事实实现**；必须命中 M-2 / M-5 / M-7 / M-8 / M-9 / M-10。
 *   若 bad 下全绿 ⇒ 判据恒真（D-T1），本组判据作废。
 *
 * 纪律：本测试只覆盖 domain 纯函数；不测视图层（IS-3/4 另行）。不得据此宣称“增量已证明”。
 */
import { describe, expect, it } from 'vitest'

import * as product from '../domain/isObjectModel'
import type { ClusterStats, ClusterTreeNodeVM, ClusterTreeVM } from '../domain/clusterTree'
import type { SubagentState } from '../domain/state'

const BAD = process.env.IS_IMPL === 'bad'

type P0Node = ClusterTreeNodeVM & { incarnation?: string }

// ============ 反事实实现（仅测试内；不进入生产） ============

const rawStructuralKeyOf = product.structuralKeyOf

const badStructuralKeyOf = (vm: ClusterTreeVM | null | undefined): string => {
  if (!vm || !Array.isArray(vm.order)) return '∅'
  const states = vm.order.map((id) => `${id}=${vm.nodes?.[id]?.state ?? '∅'}`).join(',')
  return `${rawStructuralKeyOf(vm)};states=${states}`
}

const badEdgeGeomKeyOf = (edge: product.IsEdgeLike): string =>
  `${edge.from}|${edge.to}|${edge.d}|branch=${edge.branch}|dur=${edge.duration}`

const badLabelPlacementKeyOf = (input: product.LabelPlacementInput): string => {
  const mem = [...input.memberIds].sort()
  const buckets = mem.map((id) => `${id}=${product.bucketOf(input.vm.nodes?.[id]?.state ?? 'unknown')}`).join(',')
  const points = mem
    .map((id) => {
      const p = input.points[id]
      return p ? `${id}:${p.x},${p.y},${p.labelX},${p.labelY},${p.labelW}` : `${id}:∅`
    })
    .join('|')
  const cam = input.camera ? `${input.camera.k},${input.camera.tx},${input.camera.ty}` : '∅'
  return `${product.structuralKeyOf(input.vm)};cam=${cam};mem=${mem.join(',')};pts=${points};buckets=${buckets}`
}

const badApi: typeof product = {
  ...product,
  structuralKeyOf: badStructuralKeyOf,
  edgeGeomKeyOf: badEdgeGeomKeyOf,
  labelPlacementKeyOf: badLabelPlacementKeyOf,
  nextCameraV: (prevV: number) => prevV + 1,
  applyTerminalView: (snapshot, view) => {
    const next = { version: (snapshot.version ?? 0) + 1, seenTerminalIds: snapshot.seenTerminalIds ?? [] }
    if (view.status === 'pending') return { snapshot: next, accepted: true, reason: null }
    return { snapshot: next, accepted: true, reason: null }
  }
}

const K = BAD ? badApi : product

// ============ 样例装置 ============

const EMPTY_STATS: ClusterStats = {
  total: 0,
  running: 0,
  blocked: 0,
  requested: 0,
  completed: 0,
  terminated: 0,
  unknown: 0
}

const nodeOf = (
  id: string,
  parentId: string | null,
  depth: number,
  children: string[],
  over: Partial<P0Node> = {}
): P0Node => ({
  id,
  parentId,
  depth,
  rootId: 'r',
  role: 'subagent',
  state: 'unknown',
  displayName: id,
  children,
  terminated: false,
  originInputId: null,
  originSource: 'unassigned',
  syntheticContinuation: false,
  newTurn: false,
  ...over
})

const baseNodes = (): P0Node[] => [
  nodeOf('r', null, 0, ['a', 'b'], { role: 'root', state: 'running' }),
  nodeOf('a', 'r', 1, ['c'], { state: 'running' }),
  nodeOf('c', 'a', 2, [], { state: 'succeeded' }),
  nodeOf('b', 'r', 1, [], { state: 'blocked' })
]

const vmOf = (nodes: P0Node[] = baseNodes(), over: Partial<ClusterTreeVM> = {}): ClusterTreeVM => ({
  rootId: 'r',
  nodes: Object.fromEntries(nodes.map((node) => [node.id, node])),
  order: nodes.map((node) => node.id),
  stats: { ...EMPTY_STATS, total: 3, running: 1, blocked: 1, completed: 1 },
  ...over
})

const patched = (id: string, patch: Partial<P0Node>, nodes: P0Node[] = baseNodes()): ClusterTreeVM =>
  vmOf(nodes.map((node) => (node.id === id ? { ...node, ...patch } : node)))

const edgeOf = (over: Partial<product.IsEdgeLike> = {}): product.IsEdgeLike => ({
  from: 'r',
  to: 'a',
  d: 'M0,0 L30,20',
  branch: 'A',
  duration: 700,
  bucket: 'running',
  state: 'running',
  dim: false,
  fresh: true,
  flow: true,
  ...over
})

const placementOf = (over: Partial<product.LabelPlacementInput> = {}): product.LabelPlacementInput => ({
  vm: vmOf(),
  camera: { k: 1, tx: 0, ty: 0 },
  viewport: { w: 1440, h: 900, dpr: 1, safeRight: 24 },
  memberIds: ['r', 'a', 'c', 'b'],
  forcedIds: [],
  selectedId: null,
  hoveredId: null,
  points: {
    r: { x: 0, y: 0, labelX: 0, labelY: 10, labelW: 40 },
    a: { x: 30, y: 20, labelX: 30, labelY: 30, labelW: 40 },
    c: { x: 60, y: 40, labelX: 60, labelY: 50, labelW: 40 },
    b: { x: 30, y: 60, labelX: 30, labelY: 70, labelW: 40 }
  },
  overlays: { preTerminating: [], confirmedTerminal: [] },
  labelCap: 160,
  ...over
})

const confirmedView = (
  over: Partial<product.TerminalViewLike> = {}
): product.TerminalViewLike => ({
  status: 'confirmed',
  confirmed: true,
  integrity: 'verified',
  source: 'kernel',
  terminal_id: 't_1',
  ...over
})

// ============ 判据 M-1..M-16 ============

describe('IS-1 对象模型（产品实现）', () => {
  it('M-1 纯函数：同输入同输出、不改输入、不抛、空输入 ∅、缺节点不跳过（KINV-11 / G-6）', () => {
    const vm = vmOf()
    const snapshot = JSON.stringify(vm)
    const before = K.structuralKeyOf(vm)
    expect(K.structuralKeyOf(vm)).toBe(before)
    expect(JSON.stringify(vm)).toBe(snapshot)
    expect(K.stateKeyOf(vm)).toBe(K.stateKeyOf(vm))
    expect(K.structuralKeyOf(null)).toBe('∅')
    expect(K.stateKeyOf(undefined)).toBe('∅')
    const broken = { ...vm, order: [...vm.order, 'ghost'], nodes: { ...vm.nodes } } as ClusterTreeVM
    expect(() => K.structuralKeyOf(broken)).not.toThrow()
    expect(K.structuralKeyOf(broken)).toContain('ghost|∅')
    const cyclic = patched('c', { children: ['c'] })
    expect(() => K.structuralKeyOf(cyclic)).not.toThrow()
  })

  it('M-2 structuralKey 不随状态/终止/显示名/仲裁/原点变化（KINV-1 / C-1）', () => {
    const key = K.structuralKeyOf(vmOf())
    expect(K.structuralKeyOf(patched('a', { state: 'succeeded' }))).toBe(key)
    expect(K.structuralKeyOf(patched('a', { terminated: true }))).toBe(key)
    expect(K.structuralKeyOf(patched('a', { displayName: 'renamed' }))).toBe(key)
    expect(K.structuralKeyOf(patched('a', { arbitration: { status: 'arbitrating', updatedAtMs: 1 } as never }))).toBe(key)
    expect(K.structuralKeyOf(patched('a', { originInputId: 'msg_2', originSource: 'derived' }))).toBe(key)
  })

  it('M-3 structuralKey 随 parent/children/depth/order/rootId 变化（KINV-2）', () => {
    const base = vmOf()
    const key = K.structuralKeyOf(base)
    expect(K.structuralKeyOf(patched('c', { parentId: 'b' }))).not.toBe(key)
    expect(K.structuralKeyOf(patched('a', { children: [] }))).not.toBe(key)
    expect(K.structuralKeyOf(patched('c', { depth: 3 }))).not.toBe(key)
    expect(K.structuralKeyOf({ ...base, order: ['r', 'b', 'a', 'c'] })).not.toBe(key)
    expect(K.structuralKeyOf({ ...base, rootId: 'r2' })).not.toBe(key)
  })

  it('M-4 stateKey 只覆盖 state/terminated/displayName，不覆盖结构（KINV-3）', () => {
    const key = K.stateKeyOf(vmOf())
    expect(K.stateKeyOf(patched('c', { parentId: 'b' }))).toBe(key)
    expect(K.stateKeyOf(patched('c', { depth: 3 }))).toBe(key)
    expect(K.stateKeyOf(patched('c', { state: 'failed' }))).not.toBe(key)
    expect(K.stateKeyOf(patched('c', { terminated: true }))).not.toBe(key)
    expect(K.stateKeyOf(patched('c', { displayName: 'renamed' }))).not.toBe(key)
  })

  it('M-5 labelPlacementKey 不含 node.state（KINV-4 / C-2）', () => {
    const key = K.labelPlacementKeyOf(placementOf())
    expect(K.labelPlacementKeyOf(placementOf({ vm: patched('a', { state: 'succeeded' }) }))).toBe(key)
    expect(K.labelPlacementKeyOf(placementOf({ vm: patched('b', { state: 'failed', terminated: true }) }))).toBe(key)
  })

  it('M-6 labelPlacementKey 随相机/viewport/成员/名称/选中/points/overlay/cap 变化（KINV-4）', () => {
    const key = K.labelPlacementKeyOf(placementOf())
    expect(K.labelPlacementKeyOf(placementOf({ camera: { k: 1.2, tx: 0, ty: 0 } }))).not.toBe(key)
    expect(K.labelPlacementKeyOf(placementOf({ camera: { k: 1, tx: 8, ty: 0 } }))).not.toBe(key)
    expect(K.labelPlacementKeyOf(placementOf({ camera: null }))).not.toBe(key)
    expect(K.labelPlacementKeyOf(placementOf({ viewport: { w: 1280, h: 900, dpr: 1, safeRight: 24 } }))).not.toBe(key)
    expect(K.labelPlacementKeyOf(placementOf({ memberIds: ['r', 'a', 'b'] }))).not.toBe(key)
    expect(K.labelPlacementKeyOf(placementOf({ forcedIds: ['c'] }))).not.toBe(key)
    expect(K.labelPlacementKeyOf(placementOf({ selectedId: 'a' }))).not.toBe(key)
    expect(K.labelPlacementKeyOf(placementOf({ hoveredId: 'b' }))).not.toBe(key)
    expect(K.labelPlacementKeyOf(placementOf({ vm: patched('a', { displayName: 'renamed' }) }))).not.toBe(key)
    expect(
      K.labelPlacementKeyOf(
        placementOf({ points: { ...placementOf().points, a: { x: 31, y: 20, labelX: 31, labelY: 30, labelW: 40 } } })
      )
    ).not.toBe(key)
    expect(K.labelPlacementKeyOf(placementOf({ overlays: { preTerminating: ['a'], confirmedTerminal: [] } }))).not.toBe(
      key
    )
    expect(K.labelPlacementKeyOf(placementOf({ overlays: { preTerminating: [], confirmedTerminal: ['b'] } }))).not.toBe(
      key
    )
    expect(K.labelPlacementKeyOf(placementOf({ labelCap: 120 }))).not.toBe(key)
  })

  it('M-7 拼接型键分隔符安全（边几何；KINV-7a / C-6a；K-1 碰撞未证明见 KINV-7b）', () => {
    expect(K.edgeGeomKeyOf(edgeOf({ from: 'a|b', to: 'c' }))).not.toBe(K.edgeGeomKeyOf(edgeOf({ from: 'a', to: 'b|c' })))
    expect(K.edgeGeomKeyOf(edgeOf({ d: 'M0,0;L1,1' }))).not.toBe(K.edgeGeomKeyOf(edgeOf({ d: 'M0,0', branch: 'A;L1,1' })))
  })

  it('M-8 数值规范化：<0.005 的浮点尾差不产生新键（KINV-4 / C-7）', () => {
    const key = K.labelPlacementKeyOf(placementOf())
    const nudged = placementOf({
      points: { ...placementOf().points, a: { x: 30.0000001, y: 20, labelX: 30, labelY: 30, labelW: 40 } }
    })
    expect(K.labelPlacementKeyOf(nudged)).toBe(key)
    expect(product.normalizeNumber(30.0000001)).toBe('30')
  })

  it('M-9 cameraV 仅实际变化递增；同值不递增（KINV-10 / C-4）', () => {
    const cam = { k: 1, tx: 0, ty: 0 }
    expect(K.nextCameraV(0, null, cam)).toBe(1)
    expect(K.nextCameraV(1, cam, { ...cam })).toBe(1)
    expect(K.nextCameraV(1, cam, { k: 1.05, tx: 0, ty: 0 })).toBe(2)
    expect(K.nextCameraV(2, { ...cam, k: 1.05 }, { ...cam, k: 1.05 })).toBe(2)
    expect(K.nextCameraV(2, { ...cam, k: 1.05 }, { ...cam, k: 1.05, id: 'focus:a' })).toBe(3)
  })

  it('M-10 terminalV 仅 confirmed+verified+kernel 且 terminalId 幂等（KINV-9 / C-5）', () => {
    const empty: product.TerminalSnapshot = { version: 0, seenTerminalIds: [] }
    const pending = K.applyTerminalView(empty, confirmedView({ status: 'pending', confirmed: false, terminal_id: null }))
    expect(pending.accepted).toBe(false)
    expect(pending.snapshot.version).toBe(0)
    expect(K.applyTerminalView(empty, confirmedView({ status: 'failed', confirmed: false, integrity: 'unverified' })).accepted).toBe(
      false
    )
    expect(K.applyTerminalView(empty, confirmedView({ source: 'bridge_compat' })).accepted).toBe(false)
    expect(K.applyTerminalView(empty, confirmedView({ integrity: 'unverified' })).accepted).toBe(false)
    expect(K.applyTerminalView(empty, confirmedView({ terminal_id: null })).accepted).toBe(false)

    const first = K.applyTerminalView(empty, confirmedView())
    expect(first.accepted).toBe(true)
    expect(first.snapshot.version).toBe(1)
    const duplicate = K.applyTerminalView(first.snapshot, confirmedView())
    expect(duplicate.accepted).toBe(false)
    expect(duplicate.snapshot.version).toBe(1)
    const second = K.applyTerminalView(first.snapshot, confirmedView({ terminal_id: 't_2' }))
    expect(second.accepted).toBe(true)
    expect(second.snapshot.version).toBe(2)
  })

  it('M-11 selectionV 值键；statsKey 值键与节点顺序无关（KINV-6 邻域）', () => {
    const a: product.SelectionLike = { selectedId: null, hoverId: null, focusSets: '∅' }
    expect(K.nextSelectionV(0, a, { ...a })).toBe(0)
    expect(K.nextSelectionV(0, a, { selectedId: 'a', hoverId: null, focusSets: 'a' })).toBe(1)
    expect(K.nextSelectionV(1, { selectedId: 'a', hoverId: null, focusSets: 'a' }, { selectedId: 'a', hoverId: null, focusSets: 'a' })).toBe(
      1
    )

    const s1: ClusterStats = { ...EMPTY_STATS, total: 4, running: 2, blocked: 1, completed: 1 }
    const s2: ClusterStats = { total: 4, running: 2, blocked: 1, requested: 0, completed: 1, terminated: 0, unknown: 0 }
    expect(K.statsKey(s1)).toBe(K.statsKey(s2))
    expect(K.statsKey({ ...s1, completed: 2, running: 1 })).not.toBe(K.statsKey(s1))
    const sum = s1.running + s1.blocked + s1.requested + s1.completed + s1.terminated + s1.unknown
    expect(sum).toBe(s1.total)
  })

  it('M-12 边几何键与边状态键正交（KINV-6）', () => {
    const base = edgeOf()
    expect(K.edgeGeomKeyOf({ ...base, bucket: 'completed', state: 'succeeded', dim: true, flow: false })).toBe(
      K.edgeGeomKeyOf(base)
    )
    expect(K.edgeStateKeyOf(base)).not.toBe(K.edgeStateKeyOf({ ...base, bucket: 'completed' }))
    expect(K.edgeGeomKeyOf({ ...base, d: 'M0,0 L31,20' })).not.toBe(K.edgeGeomKeyOf(base))
    expect(K.edgeStateKeyOf({ ...base, d: 'M0,0 L31,20' })).toBe(K.edgeStateKeyOf(base))
  })

  it('M-13 stateKey 不足以判语义等价：incarnation/arbitration 由 K-13 捕获（C-3）', () => {
    const before = patched('a', { incarnation: 'i1' })
    const afterIncarnation = patched('a', { incarnation: 'i2' })
    const afterArbitration = patched('a', { arbitration: { status: 'arbitrating', updatedAtMs: 2 } as never })
    expect(K.structuralKeyOf(afterIncarnation)).toBe(K.structuralKeyOf(before))
    expect(K.structuralKeyOf(afterArbitration)).toBe(K.structuralKeyOf(before))
    expect(K.stateKeyOf(afterIncarnation)).toBe(K.stateKeyOf(before))
    expect(K.stateKeyOf(afterArbitration)).toBe(K.stateKeyOf(before))
    expect(K.clusterTreeValueEqual(before, afterIncarnation)).toBe(false)
    expect(K.clusterTreeValueEqual(before, afterArbitration)).toBe(false)
    expect(K.clusterTreeValueEqual(before, patched('a', { incarnation: 'i1' }))).toBe(true)
  })

  it('M-14 bucket 映射与产品 bucketOfState 单一口径一致（spawning → running；D-IS-7）', () => {
    expect(K.bucketOf('requested')).toBe('requested')
    expect(K.bucketOf('spawning')).toBe('running')
    expect(K.bucketOf('running')).toBe('running')
    expect(K.bucketOf('settling')).toBe('running')
    expect(K.bucketOf('blocked')).toBe('blocked')
    expect(K.bucketOf('succeeded')).toBe('completed')
    expect(K.bucketOf('failed')).toBe('terminated')
    expect(K.bucketOf('cancelled')).toBe('terminated')
    expect(K.bucketOf('unknown')).toBe('unknown')
  })

  it('M-15 写主表/提交矩阵完整：8 类对象、9 行提交单元、结构变更不可独立提交（FC-IS-1.a/c）', () => {
    expect(product.OWNER_TABLE).toHaveLength(8)
    expect(new Set(product.OWNER_TABLE.map((row) => row.kind)).size).toBe(8)
    for (const row of product.OWNER_TABLE) {
      expect(row.key.length).toBeGreaterThan(0)
      expect(row.identity.length).toBeGreaterThan(0)
      expect(row.owner.length).toBeGreaterThan(0)
      expect(row.writableBy.length).toBeGreaterThan(0)
    }
    expect(product.COMMIT_MATRIX).toHaveLength(9)
    expect(product.COMMIT_MATRIX.filter((row) => row.independent)).toHaveLength(8)
    const structural = product.COMMIT_MATRIX.find((row) => row.unit.startsWith('structural-change'))
    expect(structural?.independent).toBe(false)
    expect(structural?.forbidden).toContain('disguise-as-state-only')
    // 边几何与视觉的写主分离
    const edge = product.OWNER_TABLE.find((row) => row.kind === 'edge')
    expect(edge?.writableBy.join('|')).toContain('host-vm-builder(geometry)')
    expect(edge?.writableBy.join('|')).toContain('canvas(visual')
  })

  it('M-16 节点身份 = nodeId@incarnation；跨 incarnation 不得复用身份（KINV-8）', () => {
    const i1 = product.identityKeyOf(product.nodeIdentityOf({ id: 'n1', incarnation: 'i1' }))
    const i2 = product.identityKeyOf(product.nodeIdentityOf({ id: 'n1', incarnation: 'i2' }))
    expect(i1).not.toBe(i2)
    expect(product.identityKeyOf(product.nodeIdentityOf({ id: 'n1' }))).toContain('∅')
    // 身份不是结构：incarnation 变化不得改变结构键（但值比较必须看见）
    expect(K.structuralKeyOf(patched('a', { incarnation: 'i2' }))).toBe(K.structuralKeyOf(patched('a', { incarnation: 'i1' })))
    expect(K.nodeValueEqual(patched('a', { incarnation: 'i1' }).nodes.a as P0Node, patched('a', { incarnation: 'i2' }).nodes.a as P0Node)).toBe(
      false
    )
  })
})
