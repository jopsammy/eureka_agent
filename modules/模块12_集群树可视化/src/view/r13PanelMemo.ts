/**
 * F34-R13（N++）叶 D：面板 memo 判据（纯函数，可机测）。
 *
 * 目标（`DECISION_NPLUSPLUS_R13.md` §3.1/§3.2）：
 * - Panel 只在「结构键 / 每节点状态值 / 其它 props」真变化时 re-render；
 * - 状态-only 但值未变（例如宿主重建 VM 后 `reuseEqualClusterNodes` 全等返回 prev，
 *   或 arbitration tick 产出逐字相同 VM）⇒ 跳过不必要的 re-render。
 *
 * 语义安全（不得只比 stateKey）：
 * - `stateKeyOf` 只覆盖 state/terminated/displayName；`arbitration` / `originInputId` /
 *   `originSource` / `children` 等字段**不在状态键内**。这些字段变化必须仍触发 re-render，
 *   故在结构键 + 状态键快速拒绝之后，再做一次**节点全字段浅值比较**（与
 *   `domain/structureState.reuseEqualClusterNodes` 的等值口径同源，不改变任何语义）。
 *
 * 纪律：纯函数、零 I/O、只读、不抛；缓存只按对象身份（WeakMap，不阻止 GC）。
 */
import type { ClusterTreeNodeVM, ClusterTreeVM } from '../domain/clusterTree'
import { isProbeBump, stateKeyOf, structuralKeyOf } from '../domain/structureState'
import type { ClusterTreePanelProps } from './ClusterTreePanel'

const structuralKeyCache = new WeakMap<object, string>()
const stateKeyCache = new WeakMap<object, string>()

/** `structuralKeyOf` 的身份缓存（同一 VM 对象只算一次）。 */
export function cachedStructuralKeyOf(vm: ClusterTreeVM | null | undefined): string {
  if (!vm || typeof vm !== 'object') return '∅'
  const cached = structuralKeyCache.get(vm)
  if (cached !== undefined) return cached
  const key = structuralKeyOf(vm)
  structuralKeyCache.set(vm, key)
  return key
}

/** `stateKeyOf` 的身份缓存（同一 VM 对象只算一次）。 */
export function cachedStateKeyOf(vm: ClusterTreeVM | null | undefined): string {
  if (!vm || typeof vm !== 'object') return '∅'
  const cached = stateKeyCache.get(vm)
  if (cached !== undefined) return cached
  const key = stateKeyOf(vm)
  stateKeyCache.set(vm, key)
  return key
}

/** 标量/数组比较（对象不递归；对象逐键比较交给调用方按域决定深度）。 */
function valueEqual(a: unknown, b: unknown): boolean {
  if (Object.is(a, b)) return true
  if (Array.isArray(a) && Array.isArray(b)) {
    if (a.length !== b.length) return false
    for (let i = 0; i < a.length; i += 1) if (!Object.is(a[i], b[i])) return false
    return true
  }
  return false
}

/** 节点全字段浅值相等（口径与 `structureState.shallowEqualNode` 一致：数组逐元素、对象逐键一层）。 */
export function nodeValueEqual(a: ClusterTreeNodeVM, b: ClusterTreeNodeVM): boolean {
  if (a === b) return true
  const ak = Object.keys(a) as Array<keyof ClusterTreeNodeVM>
  const bk = Object.keys(b) as Array<keyof ClusterTreeNodeVM>
  if (ak.length !== bk.length) return false
  for (const key of ak) {
    if (valueEqual(a[key], b[key])) continue
    const av = a[key]
    const bv = b[key]
    if (av && bv && typeof av === 'object' && typeof bv === 'object') {
      const ao = av as unknown as Record<string, unknown>
      const bo = bv as unknown as Record<string, unknown>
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

/**
 * VM 全字段浅值相等：`rootId` / `order` 序列 / `nodes` 键集与逐节点值 / `stats` 值。
 * 不分配中间节点表（与 `reuseEqualClusterNodes` 的口径一致，但只读不建新对象）。
 */
export function clusterTreeValueEqual(prev: ClusterTreeVM, next: ClusterTreeVM): boolean {
  if (prev === next) return true
  if (prev.rootId !== next.rootId) return false
  if (!Array.isArray(prev.order) || !Array.isArray(next.order)) return false
  if (prev.order.length !== next.order.length) return false
  for (let i = 0; i < prev.order.length; i += 1) {
    if (prev.order[i] !== next.order[i]) return false
  }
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

/**
 * Panel props 等价判据（`__eureka_r13_nplus` ON 时用作 memo comparator）。
 *
 * - `vm`：结构键 → 状态键（快速拒绝）→ 节点全字段浅值（语义安全网）；
 * - 其余 props 一律按引用/原语身份比较（本层不解释其内部语义）。
 *
 * `selectedId` / `scene` / `confirmId` / `govOpen` / `replay` 是 Panel **内部 state**
 * （不是 props）：内部 `setState` 天然触发 re-render，memo 不会吞掉它们的行为。
 */
export function r13PanelPropsEqual(prev: ClusterTreePanelProps, next: ClusterTreePanelProps): boolean {
  if (prev === next) return true
  if (prev.vm !== next.vm) {
    if (cachedStructuralKeyOf(prev.vm) !== cachedStructuralKeyOf(next.vm)) return false
    if (cachedStateKeyOf(prev.vm) !== cachedStateKeyOf(next.vm)) return false
    if (!clusterTreeValueEqual(prev.vm, next.vm)) return false
  }
  if (prev.layout !== next.layout) return false
  if (prev.actions !== next.actions) return false
  if (prev.onNavigate !== next.onNavigate) return false
  if (prev.archive !== next.archive) return false
  if (prev.identityOf !== next.identityOf) return false
  if (prev.detailOf !== next.detailOf) return false
  if (prev.archiveHistory !== next.archiveHistory) return false
  if (prev.onClose !== next.onClose) return false
  if (prev.turn !== next.turn) return false
  if (prev.childDetail !== next.childDetail) return false
  if (prev.onSelectedChange !== next.onSelectedChange) return false
  if (prev.enableChildDetail !== next.enableChildDetail) return false
  if (prev.rootPhase !== next.rootPhase) return false
  if (prev.progressEvidence !== next.progressEvidence) return false
  if (prev.intentGhosts !== next.intentGhosts) return false
  if (prev.pendingIntents !== next.pendingIntents) return false
  if (prev.kernelToCherryId !== next.kernelToCherryId) return false
  if (prev.usageByNodeId !== next.usageByNodeId) return false
  if (prev.usageInstanceCount !== next.usageInstanceCount) return false
  if (prev.usageUnassignedCount !== next.usageUnassignedCount) return false
  if (prev.subtreeActivityOf !== next.subtreeActivityOf) return false
  return true
}

/**
 * F701-a-IS（IS-P1）：Panel memo 判据入口 + 只读探针（`panelCompares` / `panelRenders`）。
 *
 * - 判据本体仍是 `r13PanelPropsEqual`（结构键 → 状态键 → 节点全字段浅值安全网）；
 * - 本包装只增加计数，**不改变等价语义**（不得在此放宽任何一条比较）。
 * - 仅在 `isIncrementalActive(...)` 为真时被 Panel comparator 调用。
 */
export function isPanelPropsEqual(prev: ClusterTreePanelProps, next: ClusterTreePanelProps): boolean {
  isProbeBump('panelCompares')
  const equal = r13PanelPropsEqual(prev, next)
  if (!equal) isProbeBump('panelRenders')
  return equal
}
