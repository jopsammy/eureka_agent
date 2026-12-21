/**
 * F701-a-IS · IS-2 增量 VM（产品实现；V4 冻结）
 *
 * 定位：domain 纯函数层。负责 `IsDelta` 归一/分类/脏集合/批处理/提交预算/R1–R10 断言钩子。
 * **不**渲染、**不**持状态、**不**触碰视图层。
 *
 * 依据：
 * - `test_reports/f701a/is/diff/delta_design.md`（§2 分类 / §3 脏集合 / §4 批处理 / §5 预算 / §7 R1–R10）
 * - `test_reports/f701a/is/v4/v4_record.md`（人类 V4 = A：预算 P0–P3 与 N/SLO 冻结）
 *
 * 纪律：
 * - 批处理只改**提交次数**，不改最终状态（B-4 由调用方/测试对照）。
 * - 终止走 P0 优先通道，且**不跨可见步**合并（B-2/B-3）。
 * - 预算超限只延后，不丢更新（调用方队列责任；本模块只给预算与优先级）。
 */
import type { ClusterTreeVM } from './clusterTree'
import { statsKey, structuralKeyOf } from './isObjectModel'

// ============ 类型 ============

export type IsDeltaKind =
  | 'structural'
  | 'state'
  | 'display'
  | 'terminal'
  | 'selection'
  | 'camera'
  | 'stats'
  | 'animation'

export interface IsDelta {
  kind: IsDeltaKind
  nodeId?: string
  edgeId?: string
  fieldMask: readonly string[]
  sourceSeq: number
  confirmed?: boolean
}

export type IsPriority = 'P0' | 'P1' | 'P2' | 'P3'

export interface Flush {
  priority: IsPriority
  kinds: IsDeltaKind[]
  ids: string[]
}

export interface IsDirtySet {
  structural: Set<string>
  state: Map<string, Set<string>>
  display: Set<string>
  edges: Set<string>
  labels: Set<string>
  terminal: Map<string, { terminalId: string; needsRetree: boolean }>
  selection: boolean
  camera: Set<'bounds' | 'fit' | 'user' | 'resize'>
  stats: boolean
  animation: Set<string>
}

export interface ClassifyResult {
  ok: boolean
  reason: string | null
  dirtyCats: string[]
}

export interface ReduceResult {
  flushes: Flush[]
  rejected: IsDelta[]
  dirty: IsDirtySet
  staleDropped: number
  accepted: number
}

// ============ 归一 ============

const KINDS: readonly IsDeltaKind[] = [
  'structural',
  'state',
  'display',
  'terminal',
  'selection',
  'camera',
  'stats',
  'animation'
]

const FIELD_MASK_ALLOWED: Record<Exclude<IsDeltaKind, 'terminal'>, readonly string[]> = {
  structural: ['rootId', 'order', 'parentId', 'children', 'depth'],
  state: ['state', 'terminated', 'arbitration', 'activity', 'incarnation'],
  display: ['displayName', 'role'],
  selection: ['selected', 'hover'],
  camera: ['fit', 'focus', 'pan', 'zoom', 'resize', 'bounds'],
  stats: ['counts'],
  animation: ['flow', 'breath', 'growth', 'reduced']
}

export interface NormalizeResult {
  ok: boolean
  delta: IsDelta | null
  reason: string | null
}

/** 归一：拒绝未知 kind / 非数组 fieldMask / 非有限 seq / 未确认终止（不猜）。 */
export function normalizeDelta(input: unknown): NormalizeResult {
  if (!input || typeof input !== 'object') return { ok: false, delta: null, reason: 'not_an_object' }
  const raw = input as Record<string, unknown>
  const kind = raw.kind
  if (typeof kind !== 'string' || !KINDS.includes(kind as IsDeltaKind)) {
    return { ok: false, delta: null, reason: `unknown_kind:${String(kind)}` }
  }
  const fieldMask = raw.fieldMask
  if (!Array.isArray(fieldMask) || fieldMask.some((f) => typeof f !== 'string')) {
    return { ok: false, delta: null, reason: 'field_mask_not_string_array' }
  }
  const sourceSeq = raw.sourceSeq
  if (typeof sourceSeq !== 'number' || !Number.isFinite(sourceSeq)) {
    return { ok: false, delta: null, reason: 'source_seq_not_finite_number' }
  }
  const nodeId = typeof raw.nodeId === 'string' && raw.nodeId.length > 0 ? raw.nodeId : undefined
  const edgeId = typeof raw.edgeId === 'string' && raw.edgeId.length > 0 ? raw.edgeId : undefined
  if (!nodeId && !edgeId && kind !== 'camera' && kind !== 'stats') {
    return { ok: false, delta: null, reason: 'missing_target_id' }
  }
  const confirmed = raw.confirmed === true
  if (kind === 'terminal' && !confirmed) {
    return { ok: false, delta: null, reason: 'terminal_requires_confirmed' }
  }
  return {
    ok: true,
    delta: { kind: kind as IsDeltaKind, nodeId, edgeId, fieldMask: [...(fieldMask as string[])], sourceSeq, confirmed },
    reason: null
  }
}

// ============ 分类 ============

const DIRTY_BY_KIND: Record<Exclude<IsDeltaKind, 'terminal'>, readonly string[]> = {
  structural: ['layout', 'iso', 'points', 'edges', 'labels', 'camera-bounds'],
  state: ['state', 'stats', 'labels', 'edges'],
  display: ['display', 'labels'],
  selection: ['selection', 'labels', 'edges'],
  camera: ['camera'],
  stats: ['stats'],
  animation: ['animation']
}

/** 分类：确定性；`fieldMask` 与 kind 不匹配即拒绝。 */
export function classifyDelta(delta: IsDelta): ClassifyResult {
  if (delta.kind === 'terminal') {
    if (delta.confirmed !== true) return { ok: false, reason: 'terminal_requires_confirmed', dirtyCats: [] }
    return {
      ok: true,
      reason: null,
      dirtyCats: ['terminal', 'state', 'stats', 'labels', 'edges', 'animation']
    }
  }
  const allowed = FIELD_MASK_ALLOWED[delta.kind]
  if (!allowed) return { ok: false, reason: `unknown_kind:${String(delta.kind)}`, dirtyCats: [] }
  const bad = delta.fieldMask.filter((f) => !allowed.includes(f))
  if (bad.length > 0) return { ok: false, reason: `field_mask_mismatch:${bad.join(',')}`, dirtyCats: [] }
  return { ok: true, reason: null, dirtyCats: [...DIRTY_BY_KIND[delta.kind]] }
}

/** 提交优先级：终止 P0；可见状态/选中/hover P1；统计/动画 P2；结构与相机 P3。 */
export function flushPriorityOf(kind: IsDeltaKind): IsPriority {
  if (kind === 'terminal') return 'P0'
  if (kind === 'state' || kind === 'display' || kind === 'selection') return 'P1'
  if (kind === 'stats' || kind === 'animation') return 'P2'
  return 'P3'
}

// ============ 提交预算（V4 冻结候选 = A） ============

export interface CommitBudget {
  priority: IsPriority
  budgetMs: number
  sliceNodes: number | null
  semantics: string
}

export const COMMIT_BUDGETS: readonly CommitBudget[] = [
  { priority: 'P0', budgetMs: 16, sliceNodes: null, semantics: '目标不拆分；其余降 P2' },
  { priority: 'P1', budgetMs: 8, sliceNodes: 64, semantics: '按可见集分片（每片 ≤64 节点）' },
  { priority: 'P2', budgetMs: 16, sliceNodes: null, semantics: '队列延后；不得丢更新' },
  { priority: 'P3', budgetMs: 16, sliceNodes: null, semantics: '按受影响子树分片；下一帧继续' }
]

export function commitBudgetOf(priority: IsPriority): CommitBudget {
  const found = COMMIT_BUDGETS.find((b) => b.priority === priority)
  if (!found) throw new Error(`commitBudgetOf: unknown priority ${String(priority)}`)
  return found
}

// ============ 脏集合 ============

export function createDirtySet(): IsDirtySet {
  return {
    structural: new Set<string>(),
    state: new Map<string, Set<string>>(),
    display: new Set<string>(),
    edges: new Set<string>(),
    labels: new Set<string>(),
    terminal: new Map<string, { terminalId: string; needsRetree: boolean }>(),
    selection: false,
    camera: new Set<'bounds' | 'fit' | 'user' | 'resize'>(),
    stats: false,
    animation: new Set<string>()
  }
}

function addTo(set: Set<string>, value: string | undefined): void {
  if (value) set.add(value)
}

/** 把一条 delta 并入脏集合（调用方须先 classify）。 */
export function applyDeltaToDirty(dirty: IsDirtySet, delta: IsDelta): void {
  const target = delta.nodeId ?? delta.edgeId ?? ''
  switch (delta.kind) {
    case 'structural':
      addTo(dirty.structural, target)
      break
    case 'state': {
      if (!target) break
      const fields = dirty.state.get(target) ?? new Set<string>()
      for (const field of delta.fieldMask) fields.add(field)
      dirty.state.set(target, fields)
      addTo(dirty.edges, target)
      addTo(dirty.labels, target)
      dirty.stats = true
      break
    }
    case 'display':
      addTo(dirty.display, target)
      addTo(dirty.labels, target)
      break
    case 'terminal':
      if (!target) break
      dirty.terminal.set(target, { terminalId: '', needsRetree: true })
      addTo(dirty.edges, target)
      addTo(dirty.labels, target)
      dirty.stats = true
      break
    case 'selection':
      dirty.selection = true
      addTo(dirty.labels, target)
      addTo(dirty.edges, target)
      break
    case 'camera': {
      const kind = delta.fieldMask.find((f) => f === 'bounds' || f === 'fit' || f === 'user' || f === 'resize')
      dirty.camera.add((kind as 'bounds' | 'fit' | 'user' | 'resize' | undefined) ?? 'user')
      break
    }
    case 'stats':
      dirty.stats = true
      break
    case 'animation':
      addTo(dirty.animation, target)
      break
  }
}

// ============ 批处理 ============

export interface ReduceOptions {
  /** 已提交过的源序号下界（用于跨批次的 stale 判定；同批内也生效）。 */
  lastSeqByKey?: ReadonlyMap<string, number>
}

const seqKeyOf = (delta: IsDelta): string => `${delta.kind}:${delta.nodeId ?? delta.edgeId ?? '-'}`

/** 归一 → 分类 → stale 丢弃 → 脏集合 → 终止优先批处理（B-1/B-2/B-3）。 */
export function reduceDeltas(deltas: readonly IsDelta[], opts: ReduceOptions = {}): ReduceResult {
  const flushes: Flush[] = []
  const rejected: IsDelta[] = []
  const dirty = createDirtySet()
  const lastSeq = new Map<string, number>(opts.lastSeqByKey ?? [])
  let staleDropped = 0
  let accepted = 0
  let pending: Flush | null = null

  const pushToFlush = (priority: IsPriority, kind: IsDeltaKind, id: string): void => {
    if (!pending || pending.priority !== priority) {
      pending = { priority, kinds: [], ids: [] }
      flushes.push(pending)
    }
    if (!pending.kinds.includes(kind)) pending.kinds.push(kind)
    if (id && !pending.ids.includes(id)) pending.ids.push(id)
  }

  for (const delta of deltas) {
    const classified = classifyDelta(delta)
    if (!classified.ok) {
      rejected.push(delta)
      continue
    }
    const seqKey = seqKeyOf(delta)
    const previous = lastSeq.get(seqKey)
    if (previous !== undefined && delta.sourceSeq <= previous) {
      staleDropped += 1
      continue
    }
    lastSeq.set(seqKey, delta.sourceSeq)
    accepted += 1
    applyDeltaToDirty(dirty, delta)

    if (delta.kind === 'terminal') {
      // B-2/B-3：终止立即 P0，且与后续 delta 分属不同 flush
      flushes.push({ priority: 'P0', kinds: [delta.kind], ids: [delta.nodeId ?? delta.edgeId ?? ''] })
      pending = null
      continue
    }
    pushToFlush(flushPriorityOf(delta.kind), delta.kind, delta.nodeId ?? delta.edgeId ?? '')
  }

  return { flushes, rejected, dirty, staleDropped, accepted }
}

/** 脏集合中的状态节点 id（稳定顺序：按 order 优先，其余字典序）。 */
export function dirtyStateNodeIds(dirty: IsDirtySet, order?: readonly string[]): string[] {
  const ids = [...dirty.state.keys()]
  if (!order) return ids.sort()
  const rank = new Map(order.map((id, index) => [id, index]))
  return ids.sort((a, b) => (rank.get(a) ?? Number.MAX_SAFE_INTEGER) - (rank.get(b) ?? Number.MAX_SAFE_INTEGER))
}

// ============ R1–R10 断言钩子 ============

export interface IsSceneSnapshot {
  vm: ClusterTreeVM
  /** 以下为可选观测面；缺失即判 `*-missing-observation`（不得静默通过）。 */
  layout?: unknown
  iso?: unknown
  points?: unknown
  railGeometry?: unknown
  railGeometryText?: readonly string[]
  labelPlacementKey?: string
  labelPlacement?: unknown
  cameraV?: number
  fitCalls?: number
  applyCameraCalls?: number
  terminalV?: number
  touchedNodes?: readonly string[]
  domMutations?: number
  isoNodeRenders?: number
  chromeRenders?: number
}

export interface VerifyInput {
  prev: IsSceneSnapshot
  next: IsSceneSnapshot
  dirty: { nodes: readonly string[]; terminal: boolean }
  /** R8 的 DOM mutation 上界（单节点状态默认 6；调用方可按场景覆写并注释依据）。 */
  domMutationCap?: number
}

export interface VerifyResult {
  violations: string[]
  checks: Record<string, boolean>
  metrics: {
    newObjectCount: number
    dirtyCount: number
    touchedCount: number
    domMutations: number | null
    isoNodeRenders: number | null
    statsKeyChanged: boolean
  }
}

const MISSING = (id: string): string => `${id}:missing-observation`

function ancestorsOf(vm: ClusterTreeVM, nodeId: string): string[] {
  const out: string[] = []
  let cur = vm.nodes?.[nodeId]?.parentId ?? null
  const guard = new Set<string>()
  while (cur && !guard.has(cur)) {
    guard.add(cur)
    out.push(cur)
    cur = vm.nodes?.[cur]?.parentId ?? null
  }
  return out
}

function countNewObjects(prev: ClusterTreeVM, next: ClusterTreeVM): number {
  let count = 0
  for (const id of next.order) if (prev.nodes?.[id] !== next.nodes?.[id]) count += 1
  if (Object.keys(prev.nodes ?? {}).length !== Object.keys(next.nodes ?? {}).length) count += 1
  return count
}

/**
 * R1–R10（状态-only 更新判据）。任一违反 → 该次更新不是增量。
 * 缺失观测面不会被当作通过：返回 `<R>:missing-observation`。
 */
export function verifyStateOnly(input: VerifyInput): VerifyResult {
  const { prev, next, dirty } = input
  const violations: string[] = []
  const checks: Record<string, boolean> = {}

  checks.R1 = structuralKeyOf(prev.vm) === structuralKeyOf(next.vm)
  if (!checks.R1) violations.push('R1')

  const newObjectCount = countNewObjects(prev.vm, next.vm)
  checks.R2 = newObjectCount <= dirty.nodes.length + 1
  if (!checks.R2) violations.push('R2')

  if (prev.layout === undefined || next.layout === undefined) violations.push(MISSING('R3'))
  else {
    checks.R3 = prev.layout === next.layout
    if (!checks.R3) violations.push('R3')
  }

  if (prev.iso === undefined || next.iso === undefined || prev.points === undefined || next.points === undefined) {
    violations.push(MISSING('R4'))
  } else {
    checks.R4 = prev.iso === next.iso && prev.points === next.points
    if (!checks.R4) violations.push('R4')
  }

  if (prev.railGeometry === undefined || next.railGeometry === undefined) violations.push(MISSING('R5'))
  else {
    const sameRef = prev.railGeometry === next.railGeometry
    const sameText =
      prev.railGeometryText !== undefined &&
      next.railGeometryText !== undefined &&
      prev.railGeometryText.length === next.railGeometryText.length &&
      prev.railGeometryText.every((text, index) => text === next.railGeometryText?.[index])
    checks.R5 = sameRef && sameText
    if (!checks.R5) violations.push('R5')
  }

  if (prev.labelPlacementKey === undefined || next.labelPlacementKey === undefined) violations.push(MISSING('R6'))
  else {
    checks.R6 = prev.labelPlacementKey === next.labelPlacementKey && prev.labelPlacement === next.labelPlacement
    if (!checks.R6) violations.push('R6')
  }

  if (
    prev.cameraV === undefined ||
    next.cameraV === undefined ||
    prev.fitCalls === undefined ||
    next.fitCalls === undefined ||
    prev.applyCameraCalls === undefined ||
    next.applyCameraCalls === undefined
  ) {
    violations.push(MISSING('R7'))
  } else {
    checks.R7 = prev.cameraV === next.cameraV && prev.fitCalls === next.fitCalls && prev.applyCameraCalls === next.applyCameraCalls
    if (!checks.R7) violations.push('R7')
  }

  if (!next.touchedNodes) violations.push(MISSING('R8'))
  else if (next.domMutations === undefined) violations.push(MISSING('R8-dom'))
  else {
    const allowed = new Set<string>([...dirty.nodes, ...dirty.nodes.flatMap((id) => ancestorsOf(prev.vm, id))])
    const outside = next.touchedNodes.filter((id) => !allowed.has(id))
    const cap = input.domMutationCap ?? 6
    checks.R8 = outside.length === 0 && next.domMutations <= cap
    if (!checks.R8) violations.push('R8')
  }

  if (next.isoNodeRenders === undefined) violations.push(MISSING('R9'))
  else {
    const chrome = next.chromeRenders ?? 0
    checks.R9 = next.isoNodeRenders <= dirty.nodes.length + chrome
    if (!checks.R9) violations.push('R9')
  }

  if (prev.terminalV === undefined || next.terminalV === undefined) violations.push(MISSING('R10'))
  else {
    checks.R10 = !dirty.terminal && next.terminalV === prev.terminalV
    if (!checks.R10) violations.push(dirty.terminal ? 'R10:terminal-in-state-only' : 'R10')
  }

  const prevStats = statsKey(prev.vm.stats)
  const nextStats = statsKey(next.vm.stats)

  return {
    violations,
    checks,
    metrics: {
      newObjectCount,
      dirtyCount: dirty.nodes.length,
      touchedCount: next.touchedNodes?.length ?? 0,
      domMutations: next.domMutations ?? null,
      isoNodeRenders: next.isoNodeRenders ?? null,
      statsKeyChanged: prevStats !== nextStats
    }
  }
}
