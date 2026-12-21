/**
 * f27 B6（F34 仲裁联动）：`subagent.arbitration` 渲染层叠加态 registry（内存态，不持久化）。
 *
 * 纪律：
 * - **不改 C1 `state` 语义**：本模块只维护「疑似卡死 / 仲裁中 / 已终止」叠加注记，
 *   `ClusterTreeNodeVM.state` 仍唯一来自 `subagentState` 9 态状态机。
 * - 单调键 = (revision, atMs)：旧事件忽略；`terminated` 保留（不被更高 revision 的
 *   suspected/arbitrating 回退）；`cleared` 删除并以 tombstone 拒绝旧事件复活。
 * - 主进程映射后的载荷优先 `cherrySessionId`（映射失败时主进程 fail-visible 回填
 *   kernel id，不隐藏事件）。
 *
 * 变更档：.trae/documents/（B6 由 W1-β f27 支线承载；证据 test_reports/f27/b6/**）
 */
export type ArbitrationStatus = 'suspected' | 'arbitrating' | 'terminated'
export type ArbitrationEventStatus = ArbitrationStatus | 'cleared'

/** 节点叠加注记（add-only；不承载 C1 `state` 语义）。 */
export interface ArbitrationOverlay {
  status: ArbitrationStatus
  silenceMs?: number
  lastActivityAt?: string
  termination?: unknown
  updatedAtMs: number
}

export interface ArbitrationEvent {
  sessionId?: string
  cherrySessionId?: string
  rootSessionId?: string
  rootCherrySessionId?: string
  parentSessionId?: string | null
  parentCherrySessionId?: string | null
  status: ArbitrationEventStatus
  revision?: number
  atMs?: number
  silenceMs?: number
  lastActivityAt?: string
  lastActivityType?: string
  lastSource?: string
  action?: string
  result?: unknown
  termination?: unknown
  eventId?: string
  [key: string]: unknown
}

export type ArbitrationListener = (snapshot: ReadonlyMap<string, ArbitrationOverlay>) => void

export const ARBITRATION_STATUSES: readonly ArbitrationStatus[] = ['suspected', 'arbitrating', 'terminated']

export const ARBITRATION_STATUS_LABELS: Record<ArbitrationStatus, string> = {
  suspected: '疑似卡死',
  arbitrating: '仲裁中',
  terminated: '已终止'
}

export const isArbitrationStatus = (value: unknown): value is ArbitrationStatus =>
  typeof value === 'string' && (ARBITRATION_STATUSES as readonly string[]).includes(value)

const isEventStatus = (value: unknown): value is ArbitrationEventStatus =>
  value === 'cleared' || isArbitrationStatus(value)

interface StoredEntry {
  overlay: ArbitrationOverlay
  revision: number | null
  atMs: number
}

interface Tombstone {
  revision: number | null
  atMs: number
}

const entries = new Map<string, StoredEntry>()
const tombstones = new Map<string, Tombstone>()
const listeners = new Set<ArbitrationListener>()

let windowSubscription: { refs: number; unsubscribe: () => void } | null = null

const finiteNumber = (value: unknown): number | null =>
  typeof value === 'number' && Number.isFinite(value) ? value : null

const keyOf = (event: ArbitrationEvent): string | null => {
  const cherry = typeof event.cherrySessionId === 'string' && event.cherrySessionId.trim() !== '' ? event.cherrySessionId : null
  if (cherry) return cherry
  if (typeof event.sessionId === 'string' && event.sessionId.trim() !== '') return event.sessionId
  return null
}

const atMsOf = (event: ArbitrationEvent): number => finiteNumber(event.atMs) ?? Date.now()

const revisionOf = (event: ArbitrationEvent): number | null => finiteNumber(event.revision)

/** 单调键比较：revision 优先，atMs 次之；缺 revision 时退化为 atMs 比较。 */
const isNewer = (
  incomingRevision: number | null,
  incomingAtMs: number,
  existingRevision: number | null,
  existingAtMs: number
): boolean => {
  if (incomingRevision !== null && existingRevision !== null) {
    if (incomingRevision !== existingRevision) return incomingRevision > existingRevision
    return incomingAtMs > existingAtMs
  }
  if (incomingRevision !== null && existingRevision === null) return true
  return incomingAtMs > existingAtMs
}

const notify = (): void => {
  const snapshot = arbitrationSnapshot()
  for (const listener of listeners) {
    try {
      listener(snapshot)
    } catch {
      // 订阅者异常不得阻断 registry / 其他订阅者。
    }
  }
}

/**
 * 吸收一条仲裁事件。返回是否改变了 registry（旧事件 / 非法事件 → false）。
 *
 * - `sessionId` 优先用 `cherrySessionId`（主进程映射态）；
 * - `terminated` 保留；`cleared` 删除；
 * - 旧 (revision, atMs) 忽略。
 */
export const ingestArbitrationEvent = (event: ArbitrationEvent | null | undefined): boolean => {
  if (!event || typeof event !== 'object') return false
  if (!isEventStatus(event.status)) return false
  const key = keyOf(event)
  if (!key) return false

  const incomingAtMs = atMsOf(event)
  const incomingRevision = revisionOf(event)
  const existing = entries.get(key)
  const tombstone = tombstones.get(key)

  if (existing && !isNewer(incomingRevision, incomingAtMs, existing.revision, existing.atMs)) return false
  if (tombstone && !isNewer(incomingRevision, incomingAtMs, tombstone.revision, tombstone.atMs)) return false

  if (event.status === 'cleared') {
    entries.delete(key)
    tombstones.set(key, { revision: incomingRevision, atMs: incomingAtMs })
    notify()
    return true
  }

  // terminated 是叠加态的终局：更高 revision 的 suspected/arbitrating 不回退。
  if (existing && existing.overlay.status === 'terminated' && event.status !== 'terminated') {
    return false
  }

  tombstones.delete(key)
  const overlay: ArbitrationOverlay = {
    status: event.status,
    updatedAtMs: incomingAtMs
  }
  const silenceMs = finiteNumber(event.silenceMs)
  if (silenceMs !== null) overlay.silenceMs = silenceMs
  if (typeof event.lastActivityAt === 'string' && event.lastActivityAt.trim() !== '') {
    overlay.lastActivityAt = event.lastActivityAt
  }
  const termination = event.termination ?? event.result
  if (termination !== undefined) overlay.termination = termination

  entries.set(key, { overlay, revision: incomingRevision, atMs: incomingAtMs })
  notify()
  return true
}

export const arbitrationOf = (id: string): ArbitrationOverlay | undefined => entries.get(id)?.overlay

/** 返回 registry 中无法对上任何 C1 节点的 key（映射失败/未登记），用于 fail-visible 提示。 */
export const unmappedArbitrationIds = (nodeIds: Iterable<string>): string[] => {
  const known = new Set(nodeIds)
  return [...entries.keys()].filter((id) => !known.has(id))
}

/** 当前快照（浅拷贝 Map；overlay 对象按只读消费约定不再修改）。 */
export const arbitrationSnapshot = (): ReadonlyMap<string, ArbitrationOverlay> => {
  const snapshot = new Map<string, ArbitrationOverlay>()
  for (const [id, entry] of entries) snapshot.set(id, entry.overlay)
  return snapshot
}

export const subscribeArbitration = (listener: ArbitrationListener): (() => void) => {
  listeners.add(listener)
  return () => {
    listeners.delete(listener)
  }
}

/** 测试隔离 / 卸载点：清空 registry、订阅与窗口订阅。 */
export const resetArbitration = (): void => {
  entries.clear()
  tombstones.clear()
  listeners.clear()
  if (windowSubscription) {
    try {
      windowSubscription.unsubscribe()
    } catch {
      // 退订失败不影响 reset。
    }
    windowSubscription = null
  }
}

interface ArbitrationWindowSource {
  onArbitration?: (callback: (event: ArbitrationEvent) => void) => (() => void) | undefined
}

/**
 * 订阅主进程仲裁通道（`window.api.agentSessionStream.onArbitration`），返回退订函数。
 * 引用计数：Entry 与 PanelHost 可同时订阅，底层只挂一个 ipcRenderer listener。
 * 测试环境无该 API 时为无操作。
 */
export const subscribeWindowArbitration = (): (() => void) => {
  if (typeof window === 'undefined') return () => {}
  const stream = (window as unknown as { api?: { agentSessionStream?: ArbitrationWindowSource } }).api
    ?.agentSessionStream
  if (!stream || typeof stream.onArbitration !== 'function') return () => {}

  if (!windowSubscription) {
    let unsubscribe: (() => void) | undefined
    try {
      unsubscribe = stream.onArbitration(ingestArbitrationEvent)
    } catch {
      unsubscribe = undefined
    }
    windowSubscription = {
      refs: 1,
      unsubscribe: typeof unsubscribe === 'function' ? unsubscribe : () => {}
    }
  } else {
    windowSubscription.refs += 1
  }

  let released = false
  return () => {
    if (released) return
    released = true
    const current = windowSubscription
    if (!current) return
    current.refs -= 1
    if (current.refs > 0) return
    try {
      current.unsubscribe()
    } catch {
      // 退订失败不抛（卸载路径必须静默完成）。
    }
    windowSubscription = null
  }
}
