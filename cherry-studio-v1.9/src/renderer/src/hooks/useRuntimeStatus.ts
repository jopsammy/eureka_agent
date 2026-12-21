/**
 * useRuntimeStatus —— 预热事实的唯一只读轮询源（f43 A+ 呼吸灯）。
 *
 * 动机：`MadokaSwitch`（可能多处挂载）与新的 `PrewarmIndicator` 若各自
 * `setInterval(() => status())`，会重复轮询、各自超时，违反「单一预热面 / 单轮询」。
 * 本模块用一个模块级单例订阅：首个订阅者启动一次轮询，最后一个订阅者释放；
 * 所有消费者经 `useSyncExternalStore` 订阅同一份快照。
 *
 * 诚实纪律（§4.5）：
 * - 轮询失败**不**改判颜色：保留 last handle，只有累计 ≥3 次失败才标 `stale`
 *   （灯仍保持原色，popover 可提示「状态暂时读不到」）。
 * - 不显示百分比 / 预计剩余；只有 `state` 与各 step 的 `durationMs` 是真实值。
 */
import { useSyncExternalStore } from 'react'

export interface RuntimeStepResult {
  status?: string
  durationMs?: number
  detail?: string
  errorCode?: string
}

export interface RuntimeStatusWarning {
  code?: string
  message?: string
  availableMemoryMb?: number
  totalMemoryMb?: number
  warnBelowMb?: number
  blockBelowMb?: number
}

export interface RuntimeStatusHandle {
  operationId?: string
  state?: string
  steps?: Record<string, RuntimeStepResult>
  error?: { code?: string; message?: string; retryable?: boolean }
  warning?: RuntimeStatusWarning
}

export interface RuntimeStatusSnapshot {
  handle: RuntimeStatusHandle | null
  receivedAt: number
  stale: boolean
  failedCount: number
}

interface RawApi {
  eurekaRuntime?: { status?: () => Promise<RuntimeStatusHandle> }
}

const listeners = new Set<() => void>()
let snapshot: RuntimeStatusSnapshot = {
  handle: null,
  receivedAt: 0,
  stale: false,
  failedCount: 0
}
let timer: ReturnType<typeof setInterval> | null = null
let inFlight = false
let intervalMs = 1000

const ACTIVE_INTERVAL_MS = 500
const IDLE_INTERVAL_MS = 1000
const STALE_AFTER_FAILURES = 3

function getApi(): RawApi | undefined {
  if (typeof window === 'undefined') return undefined
  return (window as unknown as { api?: RawApi }).api
}

function emit(): void {
  for (const listener of listeners) listener()
}

function sameHandle(a: RuntimeStatusHandle | null, b: RuntimeStatusHandle | null): boolean {
  if (a === b) return true
  if (!a || !b) return false
  if ((a.operationId ?? '') !== (b.operationId ?? '')) return false
  if ((a.state ?? '') !== (b.state ?? '')) return false
  if ((a.error?.code ?? '') !== (b.error?.code ?? '')) return false
  if ((a.warning?.code ?? '') !== (b.warning?.code ?? '')) return false
  if ((a.warning?.message ?? '') !== (b.warning?.message ?? '')) return false
  if ((a.warning?.availableMemoryMb ?? -1) !== (b.warning?.availableMemoryMb ?? -1)) return false
  if ((a.warning?.totalMemoryMb ?? -1) !== (b.warning?.totalMemoryMb ?? -1)) return false
  const aSteps = a.steps ?? {}
  const bSteps = b.steps ?? {}
  const keys = new Set([...Object.keys(aSteps), ...Object.keys(bSteps)])
  for (const key of keys) {
    const sa = aSteps[key]
    const sb = bSteps[key]
    if ((sa?.status ?? '') !== (sb?.status ?? '')) return false
    if ((sa?.durationMs ?? -1) !== (sb?.durationMs ?? -1)) return false
    // warming 进度 detail 变化（pool n_current/n_target 等）也要触发订阅者刷新。
    if ((sa?.detail ?? '') !== (sb?.detail ?? '')) return false
  }
  return true
}

function schedule(): void {
  if (timer !== null) {
    clearInterval(timer)
    timer = null
  }
  if (listeners.size > 0) {
    timer = setInterval(() => void poll(), intervalMs)
  }
}

async function poll(): Promise<void> {
  if (inFlight) return
  const status = getApi()?.eurekaRuntime?.status
  if (!status) return
  inFlight = true
  try {
    const handle = await status()
    const nextHandle = handle ?? snapshot.handle
    const changed = !sameHandle(snapshot.handle, nextHandle)
    // Recovery from failures must clear `stale` even when the handle is unchanged.
    const wasStale = snapshot.stale || snapshot.failedCount > 0
    if (changed || wasStale) {
      snapshot = {
        handle: nextHandle,
        receivedAt: Date.now(),
        stale: false,
        failedCount: 0
      }
      emit()
    }
    const active =
      nextHandle?.state === 'prewarming' ||
      nextHandle?.state === 'warming' ||
      nextHandle?.state === 'engaging'
    const desired = active ? ACTIVE_INTERVAL_MS : IDLE_INTERVAL_MS
    if (desired !== intervalMs) {
      intervalMs = desired
      schedule()
    }
  } catch {
    const failedCount = snapshot.failedCount + 1
    snapshot = {
      ...snapshot,
      failedCount,
      stale: failedCount >= STALE_AFTER_FAILURES
    }
    // G5: delay only marks staleness — colour/phase are derived from the held handle.
    emit()
  } finally {
    inFlight = false
  }
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener)
  if (listeners.size === 1) {
    void poll()
    schedule()
  }
  return () => {
    listeners.delete(listener)
    if (listeners.size === 0) schedule()
  }
}

function getSnapshot(): RuntimeStatusSnapshot {
  return snapshot
}

export function useRuntimeStatus(): RuntimeStatusSnapshot {
  return useSyncExternalStore(subscribe, getSnapshot, getSnapshot)
}

/** Test seam: reset the module singleton between unit tests. */
export function __resetRuntimeStatusForTests(): void {
  if (timer !== null) clearInterval(timer)
  timer = null
  inFlight = false
  intervalMs = IDLE_INTERVAL_MS
  snapshot = { handle: null, receivedAt: 0, stale: false, failedCount: 0 }
  listeners.clear()
}
