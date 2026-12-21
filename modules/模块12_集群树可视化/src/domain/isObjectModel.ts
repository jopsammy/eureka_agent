/**
 * F701-a-IS · IS-1 场景对象模型（产品实现；V4 冻结 12 键）
 *
 * 定位：domain 纯函数层。**零 I/O、零时间/随机、不抛、不改输入**。
 * 依据：
 * - `test_reports/f701a/is/model/keys_spec.md`（K-1..K-13，v0 → V4 冻结）
 * - `test_reports/f701a/is/model/object_model.md`（对象/版本/生命周期/提交矩阵/写主）
 * - `test_reports/f701a/is/v4/v4_record.md`（人类 V4 = A；冻结指纹）
 *
 * 边界（硬）：
 * - 本模块**不**渲染、不持状态、不缓存外部变量（允许 WeakMap 身份缓存，但结果必须与无缓存一致）。
 * - 不改变既有 `structureState.ts` / `clusterTree.ts` 的导出语义；本模块为**新增**层。
 * - 未变化对象的复用由调用方（VM builder / 视图层）执行；本模块只提供可复算的键与判据。
 */
import type { ClusterNodeBucket, ClusterStats, ClusterTreeNodeVM, ClusterTreeVM } from './clusterTree'
import type { SubagentState } from './state'

// ============ 冻结元信息 ============

/** 键规格版本（与 `v4_freeze.json` 的 keys.version 对应）。 */
export const IS_KEYS_VERSION = 'is-keys/1.0.0'

/** 12 键的冻结清单（供指纹复算与审查；顺序 = V4 记录顺序）。 */
export const KEY_SPEC = [
  { id: 'K-1', name: 'structuralKeyOf', signature: '(vm: ClusterTreeVM | null | undefined) => string' },
  { id: 'K-2', name: 'stateKeyOf', signature: '(vm: ClusterTreeVM | null | undefined) => string' },
  { id: 'K-3', name: 'nodeValueEqual', signature: '(a: ClusterTreeNodeVM, b: ClusterTreeNodeVM) => boolean' },
  { id: 'K-4', name: 'displayKeyOf', signature: '(node: ClusterTreeNodeVM) => string' },
  { id: 'K-5', name: 'edgeGeomKeyOf', signature: '(edge: IsEdgeLike) => string' },
  { id: 'K-6', name: 'edgeStateKeyOf', signature: '(edge: IsEdgeLike) => string' },
  { id: 'K-7', name: 'labelPlacementKeyOf', signature: '(input: LabelPlacementInput) => string' },
  { id: 'K-8', name: 'labelStateKeyOf', signature: '(node, sel: LabelSelectionState) => string' },
  { id: 'K-9', name: 'nextCameraV', signature: '(prevV: number, prev: CameraLike | null, next: CameraLike) => number' },
  { id: 'K-10', name: 'nextSelectionV', signature: '(prevV: number, prev: SelectionLike, next: SelectionLike) => number' },
  { id: 'K-11', name: 'applyTerminalView', signature: '(snapshot: TerminalSnapshot, view: TerminalViewLike) => TerminalApplyResult' },
  { id: 'K-12', name: 'statsKey', signature: '(stats: ClusterStats) => string' },
  { id: 'K-13', name: 'clusterTreeValueEqual', signature: '(prev: ClusterTreeVM, next: ClusterTreeVM) => boolean' }
] as const

// ============ 对象/写主/提交矩阵（可机检的冻结表） ============

export type IsObjectKind =
  | 'node'
  | 'edge'
  | 'label'
  | 'camera'
  | 'animation'
  | 'selection'
  | 'terminal'
  | 'stats'

export interface OwnerRow {
  kind: IsObjectKind
  key: string
  identity: string
  owner: string
  writableBy: readonly string[]
}

/** 单一写主表（J-IS-9）。 */
export const OWNER_TABLE: readonly OwnerRow[] = [
  {
    kind: 'node',
    key: 'nodeId',
    identity: 'nodeId@incarnation',
    owner: 'host-vm-builder',
    writableBy: ['host-vm-builder']
  },
  {
    kind: 'edge',
    key: 'edgeId = childNodeId',
    identity: '随子节点身份',
    owner: 'host-vm-builder(geometry)',
    writableBy: ['host-vm-builder(geometry)', 'canvas(visual: dim/fresh/flow)']
  },
  {
    kind: 'label',
    key: 'nodeId',
    identity: '随节点；不得跨节点复用',
    owner: 'label-layer',
    writableBy: ['label-layer']
  },
  {
    kind: 'camera',
    key: 'singleton',
    identity: '每次 apply 新版本',
    owner: 'canvas',
    writableBy: ['canvas']
  },
  {
    kind: 'animation',
    key: 'nodeId/edgeId + kind',
    identity: '随对象；kind 独立',
    owner: 'canvas/animation-layer',
    writableBy: ['canvas/animation-layer']
  },
  {
    kind: 'selection',
    key: 'selectedId/hoverId',
    identity: '局部 UI 身份',
    owner: 'panel',
    writableBy: ['panel']
  },
  {
    kind: 'terminal',
    key: 'nodeId + terminalId',
    identity: '一次终止事务一身份；幂等',
    owner: 'host(from BP TerminalView)',
    writableBy: ['host(from BP TerminalView)']
  },
  {
    kind: 'stats',
    key: 'singleton',
    identity: '由节点桶计数派生',
    owner: 'host-vm-builder',
    writableBy: ['host-vm-builder']
  }
]

export interface CommitMatrixRow {
  unit: string
  independent: boolean
  partners: readonly string[]
  forbidden: readonly string[]
}

/** 独立提交矩阵（FC-IS-1.c）。 */
export const COMMIT_MATRIX: readonly CommitMatrixRow[] = [
  {
    unit: 'node-state',
    independent: true,
    partners: ['target-node', 'incoming-edge', 'target-label', 'stats'],
    forbidden: ['layout', 'fit-camera', 'rebuild-full-vm']
  },
  {
    unit: 'edge-state',
    independent: true,
    partners: ['child-state'],
    forbidden: ['geometry', 'rebuild-rails-list']
  },
  {
    unit: 'label-placement',
    independent: true,
    partners: ['camera', 'viewport', 'selection'],
    forbidden: ['tree-commit']
  },
  {
    unit: 'label-state',
    independent: true,
    partners: ['node-state'],
    forbidden: ['placement-resolve']
  },
  {
    unit: 'camera',
    independent: true,
    partners: ['label-projection'],
    forbidden: ['node-subtree-render', 'layout-recompute']
  },
  {
    unit: 'animation',
    independent: true,
    partners: ['raf-css'],
    forbidden: ['react-tree-commit']
  },
  {
    unit: 'selection',
    independent: true,
    partners: ['affected-node', 'affected-label', 'affected-edge'],
    forbidden: ['rebuild-vm']
  },
  {
    unit: 'terminal-minimal',
    independent: true,
    partners: ['target-node', 'ancestor-stats', 'incoming-edge', 'target-label-state'],
    forbidden: ['wait-structural-retree', 'resolve-all-labels', 'fit-camera']
  },
  {
    unit: 'structural-change(add/remove/reparent/order)',
    independent: false,
    partners: ['layout', 'iso', 'points', 'edge-geometry', 'label-members', 'camera-bounds'],
    forbidden: ['disguise-as-state-only']
  }
]

// ============ G-1/G-2 通用工具 ============

const ESC_SEQ: ReadonlyArray<readonly [RegExp, string]> = [
  [/%/g, '%25'],
  [/;/g, '%3B'],
  [/\|/g, '%7C'],
  [/,/g, '%2C'],
  [/=/g, '%3D']
]

/** G-1：分隔符转义（拼接型键安全）。 */
export function escapeKeyPart(value: string): string {
  let out = value
  for (const [pattern, replacement] of ESC_SEQ) out = out.replace(pattern, replacement)
  return out
}

const esc = escapeKeyPart

/** G-2：几何数值 2 位小数规范化（浮点尾差不得产生新版本）。 */
export function normalizeNumber(value: number): string {
  if (!Number.isFinite(value)) return '∅'
  return String(Math.round(value * 100) / 100)
}

const num2 = normalizeNumber

// ============ 身份 / 桶 ============

export interface NodeIdentity {
  nodeId: string
  incarnation: string | null
}

/** 节点身份 = `nodeId @ incarnation`；不得跨会话/跨 incarnation 复用。 */
export function nodeIdentityOf(node: Pick<ClusterTreeNodeVM, 'id'> & { incarnation?: string | null }): NodeIdentity {
  const incarnation = typeof node.incarnation === 'string' && node.incarnation.length > 0 ? node.incarnation : null
  return { nodeId: node.id, incarnation }
}

export function identityKeyOf(identity: NodeIdentity): string {
  return `${esc(identity.nodeId)}@${esc(identity.incarnation ?? '∅')}`
}

/** 9 态 → 6 桶（与产品 `bucketOfState`/`deriveProjections` 单一口径一致）。 */
export function bucketOf(state: SubagentState): ClusterNodeBucket {
  if (state === 'requested') return 'requested'
  if (state === 'spawning' || state === 'running' || state === 'settling') return 'running'
  if (state === 'blocked') return 'blocked'
  if (state === 'succeeded') return 'completed'
  if (state === 'failed' || state === 'cancelled') return 'terminated'
  return 'unknown'
}

// ============ K-1 / K-2 / K-3 / K-4 ============

/** K-1：结构键（不含 state/terminated/displayName/arbitration/origin*）。 */
export function structuralKeyOf(vm: ClusterTreeVM | null | undefined): string {
  if (!vm || typeof vm.rootId !== 'string' || !Array.isArray(vm.order)) return '∅'
  const parts: string[] = [`r=${esc(vm.rootId)}`, `n=${vm.order.length}`, `o=${esc(vm.order.join(','))}`]
  for (const id of vm.order) {
    const node = vm.nodes?.[id]
    if (!node) {
      parts.push(`${esc(id)}|∅`)
      continue
    }
    const children = Array.isArray(node.children) ? node.children.map(esc).join(',') : ''
    parts.push(`${esc(id)}|${esc(node.parentId ?? '')}|${node.depth}|${children}`)
  }
  return parts.join(';')
}

/** K-2：粗拒绝键（state + terminated + displayName）；不得当语义等价或 `stateV` 版本号。 */
export function stateKeyOf(vm: ClusterTreeVM | null | undefined): string {
  if (!vm || !Array.isArray(vm.order)) return '∅'
  const parts: string[] = []
  for (const id of vm.order) {
    const node = vm.nodes?.[id]
    if (!node) {
      parts.push(`${esc(id)}|∅`)
      continue
    }
    parts.push(`${esc(id)}|${node.state}|${node.terminated ? 1 : 0}|${esc(node.displayName ?? '')}`)
  }
  return parts.join(';')
}

function primitiveEqual(a: unknown, b: unknown): boolean {
  if (Object.is(a, b)) return true
  if (Array.isArray(a) && Array.isArray(b)) {
    if (a.length !== b.length) return false
    for (let i = 0; i < a.length; i += 1) if (!Object.is(a[i], b[i])) return false
    return true
  }
  return false
}

/** K-3：节点全字段浅值相等（数组逐元素、对象逐键一层）。 */
export function nodeValueEqual(a: ClusterTreeNodeVM, b: ClusterTreeNodeVM): boolean {
  if (a === b) return true
  const ak = Object.keys(a)
  const bk = Object.keys(b)
  if (ak.length !== bk.length) return false
  for (const key of ak) {
    const av = (a as unknown as Record<string, unknown>)[key]
    const bv = (b as unknown as Record<string, unknown>)[key]
    if (primitiveEqual(av, bv)) continue
    if (av && bv && typeof av === 'object' && typeof bv === 'object') {
      const ao = av as Record<string, unknown>
      const bo = bv as Record<string, unknown>
      const aok = Object.keys(ao)
      const bok = Object.keys(bo)
      if (aok.length !== bok.length) return false
      let same = true
      for (const kk of aok) {
        if (!Object.is(ao[kk], bo[kk])) {
          same = false
          break
        }
      }
      if (!same) return false
      continue
    }
    return false
  }
  return true
}

/** K-4：显示键（role + displayName；不含 state）。 */
export function displayKeyOf(node: Pick<ClusterTreeNodeVM, 'role' | 'displayName'>): string {
  return `${esc(node.role)}|${esc(node.displayName)}`
}

// ============ K-5 / K-6（边） ============

export interface IsEdgeLike {
  from: string
  to: string
  d: string
  branch: string
  duration: number
  bucket: string
  state: string
  dim: boolean
  fresh: boolean
  flow: boolean
}

/** K-5：边几何键（只含几何；不含视觉状态）。 */
export function edgeGeomKeyOf(edge: IsEdgeLike): string {
  return `${esc(edge.from)}|${esc(edge.to)}|${esc(edge.d)}|branch=${esc(edge.branch)}|dur=${num2(edge.duration)}`
}

/** K-6：边状态键（只含视觉状态；不含几何）。 */
export function edgeStateKeyOf(edge: IsEdgeLike): string {
  return `${edge.bucket}|${edge.state}|dim=${edge.dim ? 1 : 0}|fresh=${edge.fresh ? 1 : 0}|flow=${edge.flow ? 1 : 0}`
}

// ============ K-7 / K-8（标签） ============

export interface LabelPoint {
  x: number
  y: number
  labelX: number
  labelY: number
  labelW: number
}

export interface LabelPlacementInput {
  vm: ClusterTreeVM
  camera: { k: number; tx: number; ty: number } | null
  viewport: { w: number; h: number; dpr: number; safeRight: number }
  memberIds: readonly string[]
  forcedIds: readonly string[]
  selectedId: string | null
  hoveredId: string | null
  points: Readonly<Record<string, LabelPoint>>
  overlays: { preTerminating: readonly string[]; confirmedTerminal: readonly string[] }
  labelCap: number
}

/** K-7：placement 键；**不含 node.state**。 */
export function labelPlacementKeyOf(input: LabelPlacementInput): string {
  const mem = [...input.memberIds].sort()
  const forced = [...input.forcedIds].sort()
  const names = mem
    .map((id) => `${esc(id)}:${esc(input.vm.nodes?.[id]?.displayName ?? '')}`)
    .sort()
    .join(',')
  const pts = mem
    .map((id) => {
      const p = input.points[id]
      if (!p) return `${esc(id)}:∅`
      return `${esc(id)}:${num2(p.x)},${num2(p.y)},${num2(p.labelX)},${num2(p.labelY)},${num2(p.labelW)}`
    })
    .sort()
    .join('|')
  const cam = input.camera
    ? `cam=${num2(input.camera.k)},${num2(input.camera.tx)},${num2(input.camera.ty)}`
    : 'cam=∅'
  return [
    `S=${structuralKeyOf(input.vm)}`,
    cam,
    `vp=${input.viewport.w}x${input.viewport.h}@${input.viewport.dpr},safe=${num2(input.viewport.safeRight)}`,
    `mem=${mem.map(esc).join(',')}`,
    `forced=${forced.map(esc).join(',')}`,
    `sel=${esc(input.selectedId ?? '∅')},hov=${esc(input.hoveredId ?? '∅')}`,
    `names=${names}`,
    `pts=${pts}`,
    `ovl=${[...input.overlays.preTerminating].sort().map(esc).join(',')}|${[
      ...input.overlays.confirmedTerminal
    ]
      .sort()
      .map(esc)
      .join(',')}`,
    `cap=${input.labelCap}`
  ].join(';')
}

export interface LabelSelectionState {
  selected: boolean
  hovered: boolean
  hidden: boolean
}

/** K-8：per-label 状态键（bucket + 文本 + 选中/hover/hidden）。 */
export function labelStateKeyOf(node: ClusterTreeNodeVM, sel: LabelSelectionState): string {
  return `${bucketOf(node.state)}|${esc(node.displayName)}|sel=${sel.selected ? 1 : 0}|hov=${sel.hovered ? 1 : 0}|hid=${
    sel.hidden ? 1 : 0
  }`
}

// ============ K-9 / K-10（相机 / 选中） ============

export interface CameraLike {
  id?: string
  k: number
  tx: number
  ty: number
}

const EPS = 1e-6

/** K-9：相机版本（仅 transform 或 id 实际变化时 +1）。 */
export function nextCameraV(prevV: number, prev: CameraLike | null, next: CameraLike): number {
  if (!Number.isFinite(prevV) || prevV < 0) return 1
  if (!prev) return prevV + 1
  const same =
    (prev.id ?? '') === (next.id ?? '') &&
    Math.abs(prev.k - next.k) <= EPS &&
    Math.abs(prev.tx - next.tx) <= EPS &&
    Math.abs(prev.ty - next.ty) <= EPS
  return same ? prevV : prevV + 1
}

export interface SelectionLike {
  selectedId: string | null
  hoverId: string | null
  focusSets?: string
}

export function selectionDigest(sel: SelectionLike): string {
  return `${esc(sel.selectedId ?? '∅')}|${esc(sel.hoverId ?? '∅')}|${esc(sel.focusSets ?? '∅')}`
}

/** K-10：选中版本（digest 变化时 +1）。 */
export function nextSelectionV(prevV: number, prev: SelectionLike, next: SelectionLike): number {
  if (!Number.isFinite(prevV) || prevV < 0) return 1
  return selectionDigest(prev) === selectionDigest(next) ? prevV : prevV + 1
}

// ============ K-11（终止；幂等 + 只接受已确认） ============

export interface TerminalViewLike {
  status: 'none' | 'pending' | 'confirmed' | 'failed' | 'aborted'
  confirmed: boolean
  integrity: 'verified' | 'unverified' | 'corrupt'
  source: 'kernel' | 'bridge_compat'
  terminal_id?: string | null
}

export interface TerminalSnapshot {
  version: number
  /** 已提交过的 terminalId（幂等去重）。 */
  seenTerminalIds: readonly string[]
}

export interface TerminalApplyResult {
  snapshot: TerminalSnapshot
  accepted: boolean
  reason: string | null
}

/** K-11：仅 `confirmed + verified + kernel` 且 `terminalId` 首次见到时递增；其余拒绝且不改版本。 */
export function applyTerminalView(snapshot: TerminalSnapshot, view: TerminalViewLike): TerminalApplyResult {
  const version = Number.isFinite(snapshot.version) && snapshot.version >= 0 ? snapshot.version : 0
  const seen = Array.isArray(snapshot.seenTerminalIds) ? snapshot.seenTerminalIds : []
  const terminalId = typeof view.terminal_id === 'string' && view.terminal_id.length > 0 ? view.terminal_id : null

  if (view.status === 'pending') {
    return { snapshot: { version, seenTerminalIds: seen }, accepted: false, reason: 'pending_is_not_terminal' }
  }
  if (view.status !== 'confirmed' || !view.confirmed) {
    return { snapshot: { version, seenTerminalIds: seen }, accepted: false, reason: `not_confirmed:${view.status}` }
  }
  if (view.integrity !== 'verified') {
    return { snapshot: { version, seenTerminalIds: seen }, accepted: false, reason: `unverified_integrity:${view.integrity}` }
  }
  if (view.source !== 'kernel') {
    return { snapshot: { version, seenTerminalIds: seen }, accepted: false, reason: `non_kernel_source:${view.source}` }
  }
  if (!terminalId) {
    return { snapshot: { version, seenTerminalIds: seen }, accepted: false, reason: 'missing_terminal_id' }
  }
  if (seen.includes(terminalId)) {
    return { snapshot: { version, seenTerminalIds: seen }, accepted: false, reason: 'idempotent_duplicate' }
  }
  return {
    snapshot: { version: version + 1, seenTerminalIds: [...seen, terminalId] },
    accepted: true,
    reason: null
  }
}

// ============ K-12 / K-13（统计 / VM 等价） ============

/** K-12：统计值键（与节点顺序无关）。 */
export function statsKey(stats: ClusterStats): string {
  return `t=${stats.total}|r=${stats.running}|b=${stats.blocked}|q=${stats.requested}|c=${stats.completed}|x=${stats.terminated}|u=${stats.unknown}`
}

/** K-13：VM 全字段浅值等价（stateKey 不足以判等价时的安全网）。 */
export function clusterTreeValueEqual(prev: ClusterTreeVM, next: ClusterTreeVM): boolean {
  if (prev === next) return true
  if (prev.rootId !== next.rootId) return false
  if (!Array.isArray(prev.order) || !Array.isArray(next.order)) return false
  if (prev.order.length !== next.order.length) return false
  for (let i = 0; i < prev.order.length; i += 1) if (prev.order[i] !== next.order[i]) return false
  if (!prev.nodes || !next.nodes) return prev.nodes === next.nodes
  const prevIds = Object.keys(prev.nodes)
  const nextIds = Object.keys(next.nodes)
  if (prevIds.length !== nextIds.length) return false
  for (const id of nextIds) {
    const a = prev.nodes[id]
    const b = next.nodes[id]
    if (!a || !b) return false
    if (!nodeValueEqual(a, b)) return false
  }
  const prevStats = prev.stats as unknown as Record<string, unknown>
  const nextStats = next.stats as unknown as Record<string, unknown>
  const statKeys = Object.keys(prevStats)
  if (statKeys.length !== Object.keys(nextStats).length) return false
  for (const key of statKeys) if (!Object.is(prevStats[key], nextStats[key])) return false
  return true
}
