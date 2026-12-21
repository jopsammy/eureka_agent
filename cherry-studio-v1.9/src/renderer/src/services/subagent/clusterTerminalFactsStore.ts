/**
 * F02-R10（2026-11-10）：集群终态事实的**模块级共享 store**（按 rootSessionId 分桶 +
 * 单监听 + 单订阅 + 稳定快照）。
 *
 * 背景：R10 前 `useClusterTerminalFacts` 在 `ClusterTreeTrigger.tsx` 被实例化两次
 *（入口 `ClusterTreeEntry` / 面板 `ClusterTreePanelHost`）。两个实例各自 useState、
 * 各自 `window.addEventListener('eureka:cluster-terminal')`、各自 `subscribeTerminalFacts`，
 * 同一终态事件会重复执行 `blockCreatedAtOf`（扫描全部 messageBlocks）、重复 setState、
 * 重复 localStorage 写。
 *
 * 本模块把「事件处理 + 事实落盘 + 投影」收口为**进程内唯一一份**：
 * - 模块级唯一 `window.addEventListener('eureka:cluster-terminal')`（首次被订阅时安装，
 *   最后一个订阅者退出时卸载——用引用计数，避免永久驻留与测试间串味）。
 * - 模块级唯一 `subscribeTerminalFacts(listener)`（同上，与窗口监听同生共死）。
 * - 每个 rootSessionId 一个桶；桶内维护**稳定快照对象**（只含 `terminalFactOf` 仍有效的项）。
 *   内容不变的桶在事件/证据变化后**保持旧对象引用**（`useSyncExternalStore` 要求
 *   `getSnapshot` 返回缓存引用，否则无限重渲染）。
 * - 事件到达时：`blockCreatedAtOf` / 打点 / 去重后的 localStorage 写各只做一次，
 *   不再乘以 hook 实例数。
 *
 * 语义红线：F6（禁止抢先终态）不变；unknown ≠ 已停；本模块不改 `terminalFacts.ts`
 * 的单调 / run 门语义，只是把旧 hook 的事件处理体原样搬移并单点执行。
 */
import { f02CommitMarkNotified, f02Mark, f02SetTerm } from './f02Probe'
import {
  currentRunStartOf,
  isRestoredReplayBlock,
  noteRunIdEvidence,
  rememberTerminalFact,
  subscribeTerminalFacts,
  terminalFactOf,
  type TerminalFact
} from './terminalFacts'

export type ClusterTerminalFact = TerminalFact

export type ClusterTerminalFacts = Record<string, ClusterTerminalFact>

/** 空投影的冻结单例（同内容的空桶共享同一引用；禁止就地修改）。 */
const EMPTY_FACTS: ClusterTerminalFacts = Object.freeze({}) as ClusterTerminalFacts

export const storageKeyOf = (rootSessionId: string | null): string =>
  `eureka:cluster-terminal-facts:${rootSessionId ?? 'none'}`

const parseMs = (value: unknown): number | null => {
  if (typeof value !== 'string' || value.trim() === '') return null
  const ms = Date.parse(value)
  return Number.isFinite(ms) ? ms : null
}

/**
 * R8 E4：终止事件载荷未携带 run 起点时，用该 child 当前块的 createdAt 补录
 *（GROUP_CONTRACT §1 来源 2：终止事件发生时该 child 的当前 block createdAt）。
 * 只接受**不晚于 endedAt** 的块起点（晚于则是新 run，不能冒充本 fact 的 run）。
 *
 * R10：由 store 单点执行（每事件一次），不再按 hook 实例数重复扫描 messageBlocks。
 */
const blockCreatedAtOf = (id: string): string | null => {
  try {
    const store = (
      window as unknown as {
        store?: { getState?: () => { messageBlocks?: { entities?: Record<string, unknown> } } }
      }
    ).store
    const entities = store?.getState?.()?.messageBlocks?.entities ?? {}
    let bestMs = Number.NEGATIVE_INFINITY
    let best: string | null = null
    for (const value of Object.values(entities)) {
      const block = value as {
        type?: string
        childSessionId?: string | null
        createdAt?: string
        decision?: string | null
        metadata?: Record<string, unknown> | null
      } | null
      if (!block || block.type !== 'subagent' || block.childSessionId !== id) continue
      // R8 叶 R：replay 块的 createdAt 是重放建块时刻，不得作 fact 的 run 起点证据。
      if (isRestoredReplayBlock(block)) continue
      const ms = parseMs(block.createdAt)
      if (ms !== null && ms > bestMs) {
        bestMs = ms
        best = block.createdAt ?? null
      }
    }
    return best
  } catch {
    return null
  }
}

/** 从 localStorage 水合一个桶（保持旧 hook 的 `rememberTerminalFact` 副作用）。 */
export const loadFacts = (key: string): ClusterTerminalFacts => {
  try {
    const raw = window.localStorage.getItem(key)
    if (!raw) return {}
    const parsed = JSON.parse(raw) as Record<string, Partial<ClusterTerminalFact>>
    const out: ClusterTerminalFacts = {}
    for (const [id, value] of Object.entries(parsed)) {
      if (value?.state !== 'cancelled' && value?.state !== 'failed') continue
      if (typeof value.endedAt !== 'string' || !Number.isFinite(Date.parse(value.endedAt))) continue
      out[id] = {
        state: value.state,
        endedAt: value.endedAt,
        reasonCode: typeof value.reasonCode === 'string' ? value.reasonCode : null,
        note: typeof value.note === 'string' ? value.note : null,
        frameId: typeof value.frameId === 'string' ? value.frameId : null,
        actor: typeof value.actor === 'string' ? value.actor : null,
        scope: value.scope === 'node' || value.scope === 'subtree' ? value.scope : null,
        runStartedAt: typeof value.runStartedAt === 'string' ? value.runStartedAt : null,
        runId: typeof value.runId === 'string' ? value.runId : null,
        supersededAt: typeof value.supersededAt === 'string' ? value.supersededAt : null,
        supersededBy: typeof value.supersededBy === 'string' ? value.supersededBy : null
      }
      rememberTerminalFact(id, out[id])
    }
    return out
  } catch {
    return {}
  }
}

interface FactsBucket {
  key: string
  /** 桶内原始事实（含已被新 run 作废的历史项；与旧 hook 的 `facts` state 同语义）。 */
  raw: ClusterTerminalFacts
  /** UI 投影：只含 `terminalFactOf` 仍有效的项；内容不变时保持旧引用。 */
  snapshot: ClusterTerminalFacts
  listeners: Set<() => void>
}

const buckets = new Map<string, FactsBucket>()
let subscriberCount = 0
let installed = false
let unsubscribeFacts: (() => void) | null = null
/** >0 时抑制桶刷新通知（事件批量落盘 / 水合期间只通知一次）。 */
let suppressDepth = 0

const sameFacts = (a: ClusterTerminalFacts, b: ClusterTerminalFacts): boolean => {
  const aKeys = Object.keys(a)
  if (aKeys.length !== Object.keys(b).length) return false
  for (const id of aKeys) {
    if (!Object.prototype.hasOwnProperty.call(b, id)) return false
    // 事实对象由 terminalFacts 单点持有，引用相等即内容相等。
    if (a[id] !== b[id]) return false
  }
  return true
}

const project = (raw: ClusterTerminalFacts): ClusterTerminalFacts => {
  let count = 0
  const out: ClusterTerminalFacts = {}
  for (const id of Object.keys(raw)) {
    const effective = terminalFactOf(id)
    if (effective) {
      out[id] = effective
      count += 1
    }
  }
  return count === 0 ? EMPTY_FACTS : out
}

const notifyBucket = (bucket: FactsBucket): void => {
  for (const listener of [...bucket.listeners]) {
    try {
      listener()
    } catch {
      /* listener isolation */
    }
  }
}

const rebuildBucket = (bucket: FactsBucket, notify: boolean): boolean => {
  const next = project(bucket.raw)
  if (sameFacts(bucket.snapshot, next)) return false
  bucket.snapshot = next
  if (notify) notifyBucket(bucket)
  return true
}

const refreshAllBuckets = (notify: boolean): void => {
  for (const bucket of buckets.values()) rebuildBucket(bucket, notify)
}

/** 全局事实证据变化（run 起点 / 作废 / 新事实）⇒ 重算各桶有效投影。 */
const onFactsChanged = (): void => {
  if (suppressDepth > 0) return
  refreshAllBuckets(true)
}

const persistBucket = (bucket: FactsBucket): void => {
  try {
    window.localStorage.setItem(bucket.key, JSON.stringify(bucket.raw))
  } catch {
    /* storage unavailable: in-memory fact still applies for this renderer */
  }
}

const bucketOf = (rootSessionId: string | null): FactsBucket => {
  const key = storageKeyOf(rootSessionId)
  const existing = buckets.get(key)
  if (existing) return existing
  const bucket: FactsBucket = { key, raw: {}, snapshot: EMPTY_FACTS, listeners: new Set() }
  buckets.set(key, bucket)
  suppressDepth += 1
  try {
    bucket.raw = loadFacts(key)
  } finally {
    suppressDepth -= 1
  }
  bucket.snapshot = project(bucket.raw)
  return bucket
}

const install = (): void => {
  if (installed) return
  installed = true
  window.addEventListener('eureka:cluster-terminal', onTerminalEvent)
  unsubscribeFacts = subscribeTerminalFacts(onFactsChanged)
}

const uninstall = (): void => {
  if (!installed) return
  installed = false
  window.removeEventListener('eureka:cluster-terminal', onTerminalEvent)
  unsubscribeFacts?.()
  unsubscribeFacts = null
}

/** 终止事件处理体：**逐字保留**旧 hook 的语义（记录证据 → 归一 fact → 落盘 → 投影）。 */
const onTerminalEvent = (event: Event): void => {
  const detail = (
    event as CustomEvent<{
      id?: string
      state?: string
      endedAt?: string
      reasonCode?: string | null
      note?: string | null
      frameId?: string | null
      actor?: string | null
      scope?: 'node' | 'subtree' | null
      runStartedAt?: string | null
      runId?: string | null
    }>
  ).detail
  if (!detail?.id || (detail.state !== 'cancelled' && detail.state !== 'failed')) return
  const id = detail.id
  f02Mark('evt', id)
  f02SetTerm(id)

  suppressDepth += 1
  try {
    // f39 W2：终止事件携带稳定 runId 时记录当前 run 门（runId 优先；缺失回退 runStartedAt）。
    if (typeof detail.runId === 'string' && detail.runId.trim() !== '') {
      noteRunIdEvidence(id, detail.runId)
    }
    const endedAt =
      detail.endedAt && Number.isFinite(Date.parse(detail.endedAt))
        ? detail.endedAt
        : new Date().toISOString()
    const endedMs = Date.parse(endedAt)
    const currentRun = currentRunStartOf(id)
    const blockCreatedAt = blockCreatedAtOf(id)
    const blockMs = parseMs(blockCreatedAt)
    const runStartedAt =
      (typeof detail.runStartedAt === 'string' && Number.isFinite(Date.parse(detail.runStartedAt))
        ? detail.runStartedAt
        : null) ??
      (currentRun !== null ? new Date(currentRun).toISOString() : null) ??
      (blockMs !== null && blockMs <= endedMs ? blockCreatedAt : null)
    const fact: ClusterTerminalFact = {
      state: detail.state as 'cancelled' | 'failed',
      endedAt,
      reasonCode: detail.reasonCode ?? null,
      note: detail.note ?? null,
      frameId: detail.frameId ?? null,
      actor: detail.actor ?? null,
      scope: detail.scope ?? null,
      runStartedAt,
      runId: detail.runId ?? null,
      supersededAt: null,
      supersededBy: null
    }
    const stored = rememberTerminalFact(id, fact) ?? fact

    // 每个事件只打一次 store_pre/store_post；localStorage 每个桶（键）只写一次。
    f02Mark('store_pre', id)
    for (const bucket of buckets.values()) {
      const prev = bucket.raw[id]
      if (prev !== undefined && JSON.stringify(prev) === JSON.stringify(stored)) continue
      bucket.raw = { ...bucket.raw, [id]: stored }
      persistBucket(bucket)
    }
    f02Mark('store_post', id)
  } finally {
    suppressDepth -= 1
  }

  // R17-A3 W11：桶已更新、监听者 notify 之前的只读 mark（instrument 关闭时早退）。
  f02CommitMarkNotified(id)
  refreshAllBuckets(true)
}

/**
 * 订阅某个 root 桶（`useSyncExternalStore` 的 subscribe）。首次订阅安装
 * 「唯一的窗口监听 + 唯一的全局事实订阅」；最后一个订阅者退出时卸载。
 */
export const subscribe = (rootSessionId: string | null, listener: () => void): (() => void) => {
  const bucket = bucketOf(rootSessionId)
  bucket.listeners.add(listener)
  subscriberCount += 1
  install()
  return () => {
    if (!bucket.listeners.delete(listener)) return
    subscriberCount -= 1
    if (subscriberCount <= 0) {
      subscriberCount = 0
      uninstall()
    }
  }
}

/**
 * 读取某个 root 桶的稳定快照（`useSyncExternalStore` 的 getSnapshot）。
 * **必须返回缓存引用**：内容不变的桶永远返回同一对象。
 */
export const getSnapshot = (rootSessionId: string | null): ClusterTerminalFacts =>
  bucketOf(rootSessionId).snapshot

/**
 * 测试用：跨桶 listener 总数（= 订阅本 store 的 hook 实例数；不是窗口监听数）。
 */
export const __f02StoreListenerCountForTests = (): number => {
  let total = 0
  for (const bucket of buckets.values()) total += bucket.listeners.size
  return total
}

/** 测试用：当前是否已安装唯一的窗口监听 + 全局事实订阅。 */
export const __isF02StoreInstalledForTests = (): boolean => installed

/** 测试用：清空模块级状态（不触碰 `terminalFacts.ts`，调用方自行 clear）。 */
export const __resetF02ClusterTerminalFactsStoreForTests = (): void => {
  uninstall()
  buckets.clear()
  subscriberCount = 0
  suppressDepth = 0
}
