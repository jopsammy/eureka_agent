/**
 * F34-R13（N++）：结构/状态分离的公共工具（组级冻结 API）。
 *
 * 目标（对应 `DECISION_NPLUSPLUS_R13.md` §3.1/§3.2/§3.4）：
 * - 布局只依赖拓扑：`structuralKeyOf(vm)` 只覆盖 root/order/parent/children/depth；
 * - 状态变化不重算布局：`stateKeyOf(vm)` 覆盖每节点 state/terminated/displayName；
 * - 状态-only 更新可复用等值节点对象：`reuseEqualClusterNodes(prev, next)`；
 * - 后代计数预计算一次：`descendantCountsOf(vm)`（禁止每节点 BFS）。
 *
 * 纪律：纯函数、零 I/O、只读、不抛（异常输入按空树处理）；不改变 VM 对外语义。
 */
import type { ClusterTreeVM, ClusterTreeNodeVM } from './clusterTree'

/** 拓扑签名：只含影响布局的字段（root / order / parent / children / depth）。 */
export function structuralKeyOf(vm: ClusterTreeVM | null | undefined): string {
  if (!vm || typeof vm.rootId !== 'string' || !Array.isArray(vm.order)) return '∅'
  const parts: string[] = [vm.rootId, String(vm.order.length)]
  for (const id of vm.order) {
    const node = vm.nodes?.[id]
    if (!node) {
      parts.push(`${id}|∅`)
      continue
    }
    parts.push(
      `${id}|${node.parentId ?? ''}|${node.depth}|${(node.children ?? []).join('.')}`
    )
  }
  return parts.join(';')
}

/** 状态签名：只含影响视觉的状态字段（state / terminated / displayName）。 */
export function stateKeyOf(vm: ClusterTreeVM | null | undefined): string {
  if (!vm || !Array.isArray(vm.order)) return '∅'
  const parts: string[] = []
  for (const id of vm.order) {
    const node = vm.nodes?.[id]
    if (!node) {
      parts.push(`${id}|∅`)
      continue
    }
    parts.push(`${id}|${node.state}|${node.terminated ? 1 : 0}|${node.displayName ?? ''}`)
  }
  return parts.join(';')
}

function shallowEqualNode(a: ClusterTreeNodeVM, b: ClusterTreeNodeVM): boolean {
  if (a === b) return true
  const ak = Object.keys(a) as Array<keyof ClusterTreeNodeVM>
  const bk = Object.keys(b) as Array<keyof ClusterTreeNodeVM>
  if (ak.length !== bk.length) return false
  for (const k of ak) {
    const av = a[k]
    const bv = b[k]
    if (av === bv) continue
    if (Array.isArray(av) && Array.isArray(bv)) {
      if (av.length !== bv.length) return false
      for (let i = 0; i < av.length; i++) if (av[i] !== bv[i]) return false
      continue
    }
    if (av && bv && typeof av === 'object' && typeof bv === 'object') {
      // 浅对象（如 arbitration）逐键比较，避免把引用身份当变化。
      const ao = av as unknown as Record<string, unknown>
      const bo = bv as unknown as Record<string, unknown>
      const aok = Object.keys(ao)
      const bok = Object.keys(bo)
      if (aok.length !== bok.length) return false
      let same = true
      for (const kk of aok) {
        if (ao[kk] !== bo[kk]) {
          same = false
          break
        }
      }
      if (same) continue
    }
    return false
  }
  return true
}

/**
 * 等值节点复用：状态-only 更新时，未变化节点保持旧对象引用；整棵 VM 未变化时返回 `prev`。
 * 只做对象层复用，不改变任何字段值（视觉/语义与 `next` 逐字一致）。
 */
export function reuseEqualClusterNodes(
  prev: ClusterTreeVM | null | undefined,
  next: ClusterTreeVM
): ClusterTreeVM {
  if (!prev || !prev.nodes || !next || !next.nodes) return next
  const nodes: Record<string, ClusterTreeNodeVM> = {}
  let changed = false
  for (const id of Object.keys(next.nodes)) {
    const n = next.nodes[id]
    const p = prev.nodes[id]
    if (p && shallowEqualNode(p, n)) {
      nodes[id] = p
      if (p !== n) changed = true
    } else {
      nodes[id] = n
      changed = true
    }
  }
  if (Object.keys(prev.nodes).length !== Object.keys(next.nodes).length) changed = true
  const orderSame =
    Array.isArray(prev.order) &&
    prev.order.length === next.order.length &&
    prev.order.every((id, i) => id === next.order[i])
  const statsSame = prev.stats === next.stats
  if (!changed && orderSame && prev.rootId === next.rootId && statsSame) return prev
  return { ...next, nodes, order: orderSame ? prev.order : next.order }
}

/** 预计算后代数量（一次 DFS，O(N)）；环形/缺失按已访问集合去重。 */
export function descendantCountsOf(vm: ClusterTreeVM | null | undefined): Map<string, number> {
  const out = new Map<string, number>()
  if (!vm || !Array.isArray(vm.order)) return out
  for (const id of vm.order) {
    let count = 0
    const stack = [...(vm.nodes?.[id]?.children ?? [])]
    const seen = new Set<string>([id])
    while (stack.length) {
      const cur = stack.pop() as string
      if (seen.has(cur)) continue
      seen.add(cur)
      count += 1
      stack.push(...(vm.nodes?.[cur]?.children ?? []))
    }
    out.set(id, count)
  }
  return out
}

// ============================================================================
// F701-a-IS（IS-P1）：增量主开关 + 只读探针（**追加区；不改变上方既有导出语义**）
// ============================================================================

function readIsFlag(name: string): boolean {
  try {
    const value = (globalThis as unknown as Record<string, unknown>)[name]
    return typeof value === 'boolean' ? value : false
  } catch {
    return false
  }
}

/**
 * IS 总开关（`__eureka_is_incremental`）。
 * **默认 OFF** = 逐字旧行为；默认值变更须 V4/人类，不得由代码自行改默认。
 */
export function isIncrementalEnabled(): boolean {
  return readIsFlag('__eureka_is_incremental')
}

/** 最小终态优先通道（`__eureka_is_terminal_priority`）；仅 master ON 生效。 */
export function isTerminalPriorityEnabled(): boolean {
  return isIncrementalEnabled() && readIsFlag('__eureka_is_terminal_priority')
}

/** 探针开关（`__eureka_is_probe`）；仅作证据标注，不改变渲染语义（计数器始终廉价自增）。 */
export function isIsProbeEnabled(): boolean {
  return isIncrementalEnabled() && readIsFlag('__eureka_is_probe')
}

/**
 * 增量路径是否生效 = `__eureka_r13_nplus`（既有 N++ 基座）**或** IS 总开关。
 * 用途：视图层以「单一布尔」门控已有 N++ 缓存/比较器，不重复造第二套实现。
 */
export function isIncrementalActive(nplus: boolean): boolean {
  return nplus || isIncrementalEnabled()
}

/** 只读探针计数器键（观测面；不参与业务语义）。 */
export type IsProbeKey =
  | 'canvasRenders'
  | 'isoNodeRenders'
  | 'railRebuilds'
  | 'isoRebuilds'
  | 'pointsRebuilds'
  | 'labelSolves'
  | 'labelSolveReuses'
  | 'labelItemRenders'
  | 'cameraApplies'
  | 'fitCalls'
  | 'panelCompares'
  | 'panelRenders'
  | 'terminalCommits'
  | 'retreeCommits'

const probeCounters = new Map<string, number>()

/** 计数器 +1（供视图层最小侵入插桩）。 */
export function isProbeBump(key: IsProbeKey, by = 1): void {
  probeCounters.set(key, (probeCounters.get(key) ?? 0) + by)
}

/** 读快照（缺省 0；测试/探针用）。 */
export function isProbeSnapshot(): Record<string, number> {
  const out: Record<string, number> = {}
  for (const [key, value] of probeCounters) out[key] = value
  return out
}

export function isProbeReset(): void {
  probeCounters.clear()
}

/** 逻辑时序标记（顺序断言用；`t` 单调递增，不代表毫秒）。 */
export interface IsMark {
  name: string
  t: number
}

let isMarkClock = 0
let isMarkList: IsMark[] = []

export function isMark(name: string): number {
  isMarkClock += 1
  isMarkList.push({ name, t: isMarkClock })
  return isMarkClock
}

export function isMarksSnapshot(): readonly IsMark[] {
  return isMarkList.map((mark) => ({ ...mark }))
}

export function isMarksReset(): void {
  isMarkList = []
  isMarkClock = 0
}

/** 取某个标记的最近一次时序值（不存在 ⇒ null）。 */
export function isMarkTime(name: string): number | null {
  for (let i = isMarkList.length - 1; i >= 0; i -= 1) {
    if (isMarkList[i].name === name) return isMarkList[i].t
  }
  return null
}
