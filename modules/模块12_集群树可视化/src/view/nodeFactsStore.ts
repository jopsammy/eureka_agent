/**
 * P5 renderer 收口叶 G：per-node 终止事实 external store（默认 ON；回滚
 * `globalThis.__eureka_p5_node_facts_store === false`）。
 *
 * 背景（P5 冻结证据）：终态事实变化会让宿主重建 VM ⇒ 目标节点 state 变化 ⇒ 整棵
 * `ClusterTreeCanvas` / 标签链重渲染，facts 提交 ~340ms。事实只影响目标节点的
 * state / bucket / terminated 标记；本 store 把事实从整表 prop 改为 **per-id 订阅**：
 * - 宿主在 facts 变化时 `setNodeFacts(record)`（只写 diff，只有变化 id 通知订阅者）；
 * - 节点 / rail / 标签用 `useNodeFact(id)` 只订阅自己的 fact ⇒ 非目标节点不重渲染。
 *
 * 纪律：
 * - 纯 UI 派生状态：无持久化、无 I/O、永不抛；不伪造事实（冻结门：confirmed +
 *   integrity=verified + source=kernel，缺一即拒绝显示）。
 * - 模块级单例（同一渲染进程只允许一个集群面板的事实通道；跨 root 多面板 = 后写覆盖，
 *   见变更档「剩余风险」）。
 * - 未写入过（`active === false`）时消费者仍走既有 `terminalFacts` prop 通路 ⇒ 既有
 *   直接渲染 Canvas 的用例逐字旧行为。
 */
import { useCallback, useSyncExternalStore } from 'react'

/**
 * 单个节点的最小终止事实（与 `ClusterTreeCanvas.IsTerminalFact` 结构一致；
 * 为避免 view ↔ view 循环依赖，此处独立声明并由 Canvas re-export 类型别名）。
 */
export interface NodeFact {
  confirmed: boolean
  terminalId: string
  /** 冻结规则：仅 `verified` 可显示终态（缺失按不满足处理，fail-closed）。 */
  integrity: 'verified' | 'unverified' | 'corrupt'
  /** 冻结规则：仅 `kernel` 可显示终态（`bridge_compat` 不得冒充 confirmed）。 */
  source: 'kernel' | 'bridge_compat'
  /** 终态细分（缺省 `cancelled`；不得用于推断 confirmed）。 */
  terminalState?: 'cancelled' | 'failed' | 'succeeded'
}

export type NodeFacts = Readonly<Record<string, NodeFact>>

/** 开关：默认 ON；显式 `false` 回滚到旧 prop 通路。 */
export function isNodeFactsStoreEnabled(): boolean {
  try {
    const value = (globalThis as unknown as Record<string, unknown>).__eureka_p5_node_facts_store
    return value !== false
  } catch {
    return true
  }
}

let facts: Record<string, NodeFact> = {}
/** 是否已被宿主写入过（`false` ⇒ 消费者走 legacy prop 通路）。 */
let active = false
const listeners = new Map<string, Set<() => void>>()
const allListeners = new Set<() => void>()

/** store 是否已接管（宿主至少写过一次）。 */
export function isNodeFactsStoreActive(): boolean {
  return isNodeFactsStoreEnabled() && active
}

/** 冻结门：只有 confirmed + verified + kernel 的事实可用于 UI 终态显示。 */
export function isUsableNodeFact(fact: NodeFact | null | undefined): fact is NodeFact {
  if (!fact) return false
  return fact.confirmed === true && fact.integrity === 'verified' && fact.source === 'kernel'
}

const sameFact = (a: NodeFact | undefined, b: NodeFact | undefined): boolean => {
  if (a === b) return true
  if (!a || !b) return false
  return (
    a.confirmed === b.confirmed &&
    a.terminalId === b.terminalId &&
    a.integrity === b.integrity &&
    a.source === b.source &&
    a.terminalState === b.terminalState
  )
}

const notifyIds = (ids: Iterable<string>): void => {
  for (const id of ids) {
    const set = listeners.get(id)
    if (!set || set.size === 0) continue
    for (const listener of Array.from(set)) {
      try {
        listener()
      } catch {
        /* listener isolation */
      }
    }
  }
}

const notifyAll = (): void => {
  for (const listener of Array.from(allListeners)) {
    try {
      listener()
    } catch {
      /* listener isolation */
    }
  }
}

/** 快照落库核心（按 id 值比较，只写变化 id；消失 id 删除并通知）。 */
function commitFactsSnapshot(record: Readonly<Record<string, NodeFact>> | null | undefined): void {
  const nextSource = record && typeof record === 'object' ? record : {}
  const next: Record<string, NodeFact> = {}
  const changed = new Set<string>()
  for (const id of Object.keys(nextSource)) {
    if (typeof id !== 'string' || id === '') continue
    const fact = nextSource[id]
    if (!fact || typeof fact !== 'object') continue
    const prev = facts[id]
    if (sameFact(prev, fact)) {
      if (prev) next[id] = prev
      continue
    }
    next[id] = fact
    changed.add(id)
  }
  for (const id of Object.keys(facts)) {
    if (!(id in next)) changed.add(id)
  }
  const wasActive = active
  facts = next
  active = true
  if (changed.size > 0) {
    notifyIds(changed)
    notifyAll()
    return
  }
  // 首次激活（即使无事实差异）也要让已挂载的全量订阅者重读 active 状态。
  if (!wasActive) notifyAll()
}

/**
 * 全量事实快照写入（按 id 值比较，只写变化 id；消失 id 删除并通知）。
 *
 * - 空对象 `{}` 是合法快照（无事实）；首次写入会激活 store（消费者改走 per-id 通路）。
 * - 关闭开关时 no-op（保证 `__eureka_p5_node_facts_store === false` 的逐字旧行为）。
 */
export function setNodeFacts(record: Readonly<Record<string, NodeFact>> | null | undefined): void {
  if (!isNodeFactsStoreEnabled()) return
  commitFactsSnapshot(record)
}

/**
 * 局部事实合并（P5 renderer 收口叶 H）：事件处理入口先写终态事实，**不抹掉**其它已知事实。
 *
 * 与 `setNodeFacts` 的差异：`setNodeFacts` 是宿主**全量快照**（未出现的 id 会被删除）；
 * 本函数把 `patch` 叠到当前快照上（未出现的 id 保留），供「store-before-VM」在事件入口
 * 单点更新目标 id，而不影响兄弟节点。
 *
 * - 关闭开关时 no-op。
 * - 值未变（`sameFact`）的 id 不通知 ⇒ 幂等，重复帧不产生额外重渲染。
 */
export function mergeNodeFacts(patch: Readonly<Record<string, NodeFact>> | null | undefined): void {
  if (!isNodeFactsStoreEnabled()) return
  if (!patch || typeof patch !== 'object') return
  commitFactsSnapshot({ ...facts, ...patch })
}

/**
 * 开关：P5 store-first（终态事件入口先写 store，再触发 registry/VM）。默认 ON；
 * `globalThis.__eureka_p5_store_first === false` ⇒ 回滚为旧顺序（不提前写 store）。
 */
export function isP5StoreFirstEnabled(): boolean {
  try {
    const value = (globalThis as unknown as Record<string, unknown>).__eureka_p5_store_first
    return value !== false
  } catch {
    return true
  }
}

/** 一条候选「store-first」终态事实（消费方在事件入口构造；不推断、不伪造）。 */
export interface StoreFirstTerminalFact {
  id: string
  /** 终态值域：仅 `cancelled` / `failed` 会被写入（succeeded 走既有非 facts 通路）。 */
  terminalState: 'cancelled' | 'failed' | 'succeeded'
  /** 去重键（frame 路径取 `projection.frameId`；record 路径取 `record.frameId`）。 */
  terminalId?: string | null
  /** 确认时刻（ISO8601）；缺失 / 非法 ⇒ 无确认证据，本条跳过（不伪造 confirmed）。 */
  confirmedAt?: string | null
}

/**
 * P5 叶 H：把一条或多条**已确认**终态事实先写入 store（返回是否实际写入）。
 *
 * 冻结门纪律：仅当 `confirmedAt` 可解析、且 `terminalState ∈ {cancelled, failed}` 时写入
 * `confirmed + verified + kernel` 的可用事实；否则跳过（不伪造确认）。写入经 `mergeNodeFacts`
 * ⇒ 只更新目标 id，不抹除其它已知事实。
 */
export function applyStoreFirstTerminalFacts(inputs: ReadonlyArray<StoreFirstTerminalFact>): boolean {
  if (!isP5StoreFirstEnabled() || !isNodeFactsStoreEnabled()) return false
  const patch: Record<string, NodeFact> = {}
  for (const input of inputs) {
    if (!input || typeof input.id !== 'string' || input.id === '') continue
    if (input.terminalState !== 'cancelled' && input.terminalState !== 'failed') continue
    const confirmedAt = input.confirmedAt
    if (typeof confirmedAt !== 'string' || !Number.isFinite(Date.parse(confirmedAt))) continue
    const terminalId =
      typeof input.terminalId === 'string' && input.terminalId !== ''
        ? input.terminalId
        : `store-first:${input.id}:${input.terminalState}`
    patch[input.id] = {
      confirmed: true,
      terminalId,
      integrity: 'verified',
      source: 'kernel',
      terminalState: input.terminalState
    }
  }
  if (Object.keys(patch).length === 0) return false
  mergeNodeFacts(patch)
  return true
}

/** 当前事实（只读快照；对象身份在值不变时保持稳定）。 */
export function getNodeFact(id: string): NodeFact | undefined {
  return facts[id]
}

/** 当前事实条数（全量订阅者用）。 */
export function getNodeFactsCount(): number {
  return Object.keys(facts).length
}

/** 订阅单个 id（返回取消订阅）。 */
export function subscribeNodeFacts(id: string, listener: () => void): () => void {
  let set = listeners.get(id)
  if (!set) {
    set = new Set()
    listeners.set(id, set)
  }
  set.add(listener)
  return () => {
    const current = listeners.get(id)
    if (!current) return
    current.delete(listener)
    if (current.size === 0) listeners.delete(id)
  }
}

/** 订阅任意事实变化（计数 / 诊断用；不用于逐节点渲染）。 */
export function subscribeNodeFactsAll(listener: () => void): () => void {
  allListeners.add(listener)
  return () => {
    allListeners.delete(listener)
  }
}

/**
 * per-id 订阅 hook（`useSyncExternalStore`）。
 * 未激活（宿主未写过）或开关关闭 ⇒ 快照恒 `undefined`（消费者回退 legacy prop）。
 */
export function useNodeFact(id: string): NodeFact | undefined {
  const subscribe = useCallback(
    (listener: () => void) => (isNodeFactsStoreEnabled() ? subscribeNodeFacts(id, listener) : () => undefined),
    [id]
  )
  const snapshot = useCallback(
    () => (isNodeFactsStoreActive() ? getNodeFact(id) : undefined),
    [id]
  )
  return useSyncExternalStore(subscribe, snapshot, snapshot)
}

/** 全量事实条数订阅（仅诊断标记；不参与节点渲染）。 */
export function useNodeFactsCount(): number {
  const subscribe = useCallback(
    (listener: () => void) => (isNodeFactsStoreEnabled() ? subscribeNodeFactsAll(listener) : () => undefined),
    []
  )
  const snapshot = useCallback(() => (isNodeFactsStoreActive() ? getNodeFactsCount() : 0), [])
  return useSyncExternalStore(subscribe, snapshot, snapshot)
}

/** 测试隔离：清空事实、激活标记与订阅表。 */
export function __resetNodeFactsStoreForTests(): void {
  facts = {}
  active = false
  listeners.clear()
  allListeners.clear()
}
