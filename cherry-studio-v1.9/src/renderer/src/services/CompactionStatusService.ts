import store from '@renderer/store'
import { useCallback, useEffect, useSyncExternalStore } from 'react'

/**
 * 压缩状态服务（2026-12-10）。
 *
 * 目标：把压缩的「进行中 / 成功 / 失败 / 已终止 / 重试」变成**持久可视状态**，
 * 并与 U0 桥真实状态对齐——不是只弹一次 toast。
 *
 * 冻结 API（桥侧实现，本服务只消费）：
 * - POST /api/session/:sid/summarize      body {initiator:'human'}
 *     202 {ok,inflight,operation} / 200 {ok:true,noop:true,reason:'only_summary',operation:null} / 409 busy
 * - GET  /api/session/:sid/compaction
 *     {ok,operation|null,can_compact,block_reason,has_applied_compaction,has_new_content}
 * - POST /api/session/:sid/compaction/cancel  body {operation_id}  202 / 409
 * - operation: {operation_id,state:compacting|succeeded|failed|cancelled,phase,started_at_ms,
 *              updated_at_ms,upto_seq,summary,error,can_cancel,initiator}
 *
 * 状态轮询（本叶用轮询，不改 main 事件流）：compacting 时 1.5s，其他状态按需。
 * 单例/模块级 store，避免每个消息组件各自轮询。
 */

export type CompactionState = 'compacting' | 'succeeded' | 'failed' | 'cancelled'

export interface CompactionOperation {
  operation_id: string
  state: CompactionState
  phase?: string | null
  started_at_ms?: number | null
  updated_at_ms?: number | null
  upto_seq?: number | null
  summary?: string | null
  error?: string | null
  can_cancel?: boolean
  initiator?: string | null
  /** 可选：桥侧若提供，压缩边界落点的最后一条消息 id（GUI 时间线分割用，不影响状态机）。 */
  boundary_message_id?: string | null
}

export interface CompactionStatus {
  operation: CompactionOperation | null
  can_compact: boolean
  block_reason: string | null
  has_applied_compaction: boolean
  has_new_content: boolean
}

export type CompactionActionKind = 'started' | 'inflight' | 'noop' | 'busy' | 'cancelled' | 'error'

export interface CompactionActionResult {
  ok: boolean
  status: number
  kind: CompactionActionKind
  error?: string
}

/** 默认压缩中轮询间隔（ms）。仅观测用途，受 §4.16 短周期口径约束（单次检查后自调度）。 */
export const COMPACTION_POLL_INTERVAL_MS = 1500

function asRecord(value: unknown): Record<string, unknown> | null {
  return value !== null && typeof value === 'object' && !Array.isArray(value) ? (value as Record<string, unknown>) : null
}

function asString(value: unknown): string | null {
  return typeof value === 'string' && value.length > 0 ? value : null
}

function asFiniteNumber(value: unknown): number | null {
  return typeof value === 'number' && Number.isFinite(value) ? value : null
}

function normalizeBridgeBaseUrl(baseUrl: string | null | undefined): string {
  return String(baseUrl ?? '')
    .trim()
    .replace(/\/+$/, '')
}

/** operation 归一：未知 state 视为 failed（不得静默当成通过）。 */
export function normalizeCompactionOperation(raw: unknown): CompactionOperation | null {
  const record = asRecord(raw)
  if (!record) return null
  const operationId = asString(record.operation_id)
  if (!operationId) return null
  const rawState = asString(record.state)
  const state: CompactionState =
    rawState === 'compacting' || rawState === 'succeeded' || rawState === 'failed' || rawState === 'cancelled'
      ? rawState
      : 'failed'
  return {
    operation_id: operationId,
    state,
    phase: asString(record.phase),
    started_at_ms: asFiniteNumber(record.started_at_ms),
    updated_at_ms: asFiniteNumber(record.updated_at_ms),
    upto_seq: asFiniteNumber(record.upto_seq),
    summary: asString(record.summary),
    error: asString(record.error),
    can_cancel: record.can_cancel === true,
    initiator: asString(record.initiator),
    boundary_message_id: asString(record.boundary_message_id)
  }
}

/** GET /compaction 响应归一。缺字段时用保守默认（can_compact=true，不误禁）。 */
export function normalizeCompactionStatus(raw: unknown): CompactionStatus | null {
  const record = asRecord(raw)
  if (!record) return null
  return {
    operation: normalizeCompactionOperation(record.operation),
    can_compact: record.can_compact === false ? false : true,
    block_reason: asString(record.block_reason),
    has_applied_compaction: record.has_applied_compaction === true,
    has_new_content: record.has_new_content === true
  }
}

export function isCompacting(status: CompactionStatus | null | undefined): boolean {
  return status?.operation?.state === 'compacting'
}

/** 只有 only_summary（can_compact=false）时禁用压缩；压缩中不禁用（此时点击 = 终止）。 */
export function isCompactItemDisabled(status: CompactionStatus | null | undefined): boolean {
  if (isCompacting(status)) return false
  return status?.can_compact === false
}

export function compactionStatusPath(sessionId: string): string {
  if (!sessionId) throw new Error('compactionStatusPath: sessionId 不得为空')
  return `/api/session/${encodeURIComponent(sessionId)}/compaction`
}

export function compactionSummarizePath(sessionId: string): string {
  if (!sessionId) throw new Error('compactionSummarizePath: sessionId 不得为空')
  return `/api/session/${encodeURIComponent(sessionId)}/summarize`
}

export function compactionCancelPath(sessionId: string): string {
  if (!sessionId) throw new Error('compactionCancelPath: sessionId 不得为空')
  return `/api/session/${encodeURIComponent(sessionId)}/compaction/cancel`
}

export interface CompactionStoreOptions {
  getBaseUrl: () => string | null
  fetchImpl?: typeof fetch
  setTimeoutImpl?: (fn: () => void, ms: number) => ReturnType<typeof setTimeout>
  clearTimeoutImpl?: (handle: ReturnType<typeof setTimeout>) => void
  pollIntervalMs?: number
}

interface StoreEntry {
  status: CompactionStatus | null
  listeners: Set<() => void>
  pollTimer: ReturnType<typeof setTimeout> | null
  inflightStart: Promise<CompactionActionResult> | null
  inflightRefresh: Promise<void> | null
}

export interface CompactionStatusStore {
  subscribe(sessionId: string, listener: () => void): () => void
  getSnapshot(sessionId: string): CompactionStatus | null
  ensure(sessionId: string): void
  refresh(sessionId: string): Promise<void>
  start(sessionId: string): Promise<CompactionActionResult>
  cancel(sessionId: string, operationId: string): Promise<CompactionActionResult>
  retry(sessionId: string): Promise<CompactionActionResult>
  reset(sessionId: string): void
}

export function createCompactionStatusStore(options: CompactionStoreOptions): CompactionStatusStore {
  const fetchImpl = options.fetchImpl ?? ((...args: Parameters<typeof fetch>) => fetch(...args))
  const setTimer = options.setTimeoutImpl ?? ((fn, ms) => setTimeout(fn, ms))
  const clearTimer = options.clearTimeoutImpl ?? ((handle) => clearTimeout(handle))
  const pollIntervalMs = options.pollIntervalMs ?? COMPACTION_POLL_INTERVAL_MS
  const entries = new Map<string, StoreEntry>()

  const getEntry = (sessionId: string): StoreEntry => {
    let entry = entries.get(sessionId)
    if (!entry) {
      entry = { status: null, listeners: new Set(), pollTimer: null, inflightStart: null, inflightRefresh: null }
      entries.set(sessionId, entry)
    }
    return entry
  }

  const notify = (entry: StoreEntry) => {
    for (const listener of entry.listeners) listener()
  }

  const clearPoll = (entry: StoreEntry) => {
    if (entry.pollTimer !== null) {
      clearTimer(entry.pollTimer)
      entry.pollTimer = null
    }
  }

  const schedulePoll = (sessionId: string) => {
    const entry = getEntry(sessionId)
    clearPoll(entry)
    if (!isCompacting(entry.status)) return
    if (!normalizeBridgeBaseUrl(options.getBaseUrl())) return
    entry.pollTimer = setTimer(() => {
      entry.pollTimer = null
      void refresh(sessionId)
    }, pollIntervalMs)
  }

  const setStatus = (sessionId: string, next: CompactionStatus, syncPoll = true) => {
    const entry = getEntry(sessionId)
    entry.status = next
    notify(entry)
    if (syncPoll) schedulePoll(sessionId)
  }

  const parseJson = async (response: { json?: () => Promise<unknown> }): Promise<unknown> => {
    try {
      const maybeJson = response.json
      return typeof maybeJson === 'function' ? await maybeJson.call(response) : undefined
    } catch {
      return undefined
    }
  }

  const refresh = async (sessionId: string): Promise<void> => {
    const entry = getEntry(sessionId)
    if (entry.inflightRefresh) return entry.inflightRefresh
    const base = normalizeBridgeBaseUrl(options.getBaseUrl())
    if (!base || !sessionId) return
    const promise = (async () => {
      try {
        const response = await fetchImpl(`${base}${compactionStatusPath(sessionId)}`, { method: 'GET' })
        const data = await parseJson(response as { json?: () => Promise<unknown> })
        const status = normalizeCompactionStatus(data)
        if (status) setStatus(sessionId, status)
        else schedulePoll(sessionId)
      } catch {
        schedulePoll(sessionId)
      } finally {
        entry.inflightRefresh = null
      }
    })()
    entry.inflightRefresh = promise
    return promise
  }

  const failWith = (sessionId: string, error: string) => {
    const entry = getEntry(sessionId)
    const prior = entry.status
    const now = Date.now()
    const operation: CompactionOperation = {
      operation_id: prior?.operation?.operation_id ?? `local-failed-${now}`,
      state: 'failed',
      phase: prior?.operation?.phase ?? null,
      started_at_ms: prior?.operation?.started_at_ms ?? now,
      updated_at_ms: now,
      upto_seq: prior?.operation?.upto_seq ?? null,
      summary: prior?.operation?.summary ?? null,
      error,
      can_cancel: false,
      initiator: prior?.operation?.initiator ?? 'human'
    }
    setStatus(sessionId, {
      operation,
      can_compact: prior?.can_compact ?? true,
      block_reason: prior?.block_reason ?? null,
      has_applied_compaction: prior?.has_applied_compaction ?? false,
      has_new_content: prior?.has_new_content ?? true
    })
  }

  const optimisticCompacting = (sessionId: string) => {
    const entry = getEntry(sessionId)
    const prior = entry.status
    const now = Date.now()
    setStatus(
      sessionId,
      {
        operation: {
          operation_id: `pending-${now}`,
          state: 'compacting',
          phase: null,
          started_at_ms: now,
          updated_at_ms: now,
          upto_seq: null,
          summary: null,
          error: null,
          can_cancel: false,
          initiator: 'human'
        },
        can_compact: prior?.can_compact ?? true,
        block_reason: prior?.block_reason ?? null,
        has_applied_compaction: prior?.has_applied_compaction ?? false,
        has_new_content: prior?.has_new_content ?? true
      },
      false
    )
  }

  const doStart = async (sessionId: string): Promise<CompactionActionResult> => {
    const base = normalizeBridgeBaseUrl(options.getBaseUrl())
    if (!base || !sessionId) return { ok: false, status: 0, kind: 'error', error: 'no_bridge' }

    optimisticCompacting(sessionId)
    try {
      const response = await fetchImpl(`${base}${compactionSummarizePath(sessionId)}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ initiator: 'human' })
      })
      const status = Number(response.status) || 0
      const data = asRecord(await parseJson(response as { json?: () => Promise<unknown> }))

      // 202：启动成功（或已在飞行）——绝不当作失败。
      if (status === 202 || (status >= 200 && status < 300 && data?.inflight === true)) {
        const operation = normalizeCompactionOperation(data?.operation)
        if (operation) {
          setStatus(sessionId, {
            operation,
            can_compact: false,
            block_reason: null,
            has_applied_compaction: getEntry(sessionId).status?.has_applied_compaction ?? false,
            has_new_content: getEntry(sessionId).status?.has_new_content ?? false
          })
        } else {
          await refresh(sessionId)
        }
        return { ok: true, status, kind: data?.inflight === true ? 'inflight' : 'started' }
      }

      // 200 noop（only_summary）：刷新取权威状态，不算错误。
      if (status >= 200 && status < 300 && data?.noop === true) {
        await refresh(sessionId)
        return { ok: true, status, kind: 'noop' }
      }

      // 409 busy：另一请求已在飞行，加入刷新即可。
      if (status === 409) {
        await refresh(sessionId)
        return { ok: true, status, kind: 'busy' }
      }

      const backendError = asString(data?.error) ?? asString(data?.reason) ?? `HTTP ${status}`
      failWith(sessionId, backendError)
      return { ok: false, status, kind: 'error', error: backendError }
    } catch {
      failWith(sessionId, 'network')
      return { ok: false, status: 0, kind: 'error', error: 'network' }
    }
  }

  const start = async (sessionId: string): Promise<CompactionActionResult> => {
    const entry = getEntry(sessionId)
    // 连点 single-flight：第二次点击 join 同一 promise，不发第二个 POST。
    if (entry.inflightStart) return entry.inflightStart
    const promise = doStart(sessionId).finally(() => {
      entry.inflightStart = null
    })
    entry.inflightStart = promise
    return promise
  }

  const doCancel = async (sessionId: string, operationId: string): Promise<CompactionActionResult> => {
    const base = normalizeBridgeBaseUrl(options.getBaseUrl())
    if (!base || !sessionId) return { ok: false, status: 0, kind: 'error', error: 'no_bridge' }
    if (!operationId) return { ok: false, status: 0, kind: 'error', error: 'invalid_operation' }
    try {
      const response = await fetchImpl(`${base}${compactionCancelPath(sessionId)}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ operation_id: operationId })
      })
      const status = Number(response.status) || 0
      const data = asRecord(await parseJson(response as { json?: () => Promise<unknown> }))
      if (status === 202 || (status >= 200 && status < 300)) {
        await refresh(sessionId)
        return { ok: true, status, kind: 'cancelled' }
      }
      if (status === 409) {
        // 已终态，刷新取真实状态；不算失败。
        await refresh(sessionId)
        return { ok: true, status, kind: 'busy' }
      }
      const backendError = asString(data?.error) ?? `HTTP ${status}`
      await refresh(sessionId)
      return { ok: false, status, kind: 'error', error: backendError }
    } catch {
      return { ok: false, status: 0, kind: 'error', error: 'network' }
    }
  }

  return {
    subscribe(sessionId, listener) {
      const entry = getEntry(sessionId)
      entry.listeners.add(listener)
      return () => {
        entry.listeners.delete(listener)
      }
    },
    getSnapshot(sessionId) {
      return entries.get(sessionId)?.status ?? null
    },
    ensure(sessionId) {
      if (!sessionId) return
      const entry = getEntry(sessionId)
      if (entry.status === null) {
        void refresh(sessionId)
        return
      }
      if (isCompacting(entry.status)) {
        schedulePoll(sessionId)
      }
    },
    refresh,
    start,
    cancel: async (sessionId, operationId) => doCancel(sessionId, operationId),
    retry: async (sessionId) => start(sessionId),
    reset(sessionId) {
      const entry = entries.get(sessionId)
      if (!entry) return
      clearPoll(entry)
      entry.status = null
      notify(entry)
    }
  }
}

/** 默认单例：base 取运行时桥地址（与 eureka 能力接线同源）。 */
export const compactionStatusStore: CompactionStatusStore = createCompactionStatusStore({
  getBaseUrl: () => store.getState().runtime?.bridgeBaseURL ?? null
})

/**
 * 渲染层 hook（useSyncExternalStore）。`sessionId` 已由调用方解析（核 `ses_*`）。
 * ensure 幂等：单例缓存命中即按需轮询，组件卸载不中断（持久状态语义）。
 */
export function useCompactionStatus(sessionId?: string): CompactionStatus | null {
  const subscribe = useCallback(
    (onStoreChange: () => void) => (sessionId ? compactionStatusStore.subscribe(sessionId, onStoreChange) : () => {}),
    [sessionId]
  )
  const getSnapshot = useCallback(
    () => (sessionId ? compactionStatusStore.getSnapshot(sessionId) : null),
    [sessionId]
  )
  const status = useSyncExternalStore(subscribe, getSnapshot, () => null)

  useEffect(() => {
    if (sessionId) compactionStatusStore.ensure(sessionId)
  }, [sessionId])

  return status
}
