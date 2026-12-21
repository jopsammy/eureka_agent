/**
 * localModelFallbackStore —— 本地降级模型状态的单一真相源。
 *
 * 背景（首启不自动激活缺陷）：旧 `useLocalModelFallback` 用组件内 `useState` 持有
 * `status`，仅在挂载 / `providers` 变化时读一次；`ensure()` 起本地模型期间若 effect
 * 被 cleanup（providers 落定 / 组件重挂），续体看到 `cancelled` 直接返回，不再重读
 * → 首启（无 reload）读到「本地未运行」后永久停在 deg=off。且 banner / MadokaSwitch /
 * MadokaRuntime 各持独立 hook 实例，即便某实例刷新成功，其它实例仍可能读到旧值。
 *
 * 本模块把 status 提升为进程内共享外部 store（`useSyncExternalStore` 订阅）：
 * - 任何消费者看到的 `running/port/backend` 完全一致（单一真相源）；
 * - `ensure()` 后无条件刷新，并由有界轮询兜底（本地后启动完成即翻 on，不依赖实例存活 / reload）；
 * - 最后一个消费者卸载时停止轮询并清空快照，避免残留与测试串扰。
 */
import type { EurekaLocalModelStatus } from './useLocalModelFallback'

export interface EurekaLocalModelBridge {
  status?: () => Promise<EurekaLocalModelStatus | undefined | null>
  ensure?: () => Promise<unknown>
  stop?: () => Promise<unknown>
  restart?: () => Promise<unknown>
  probe?: () => Promise<unknown>
}

export const STATUS_POLL_INTERVAL_MS = 1000
export const STATUS_POLL_DEADLINE_MS = 120_000

let snapshot: EurekaLocalModelStatus | null = null
let pollTimer: ReturnType<typeof setTimeout> | null = null
let pollDeadline = 0

const listeners = new Set<() => void>()

/** 防御式取桥：A1 可能尚未落地，窗口/命名空间缺失时返回 undefined。 */
export function getLocalModelBridge(): EurekaLocalModelBridge | undefined {
  if (typeof window === 'undefined') return undefined
  const api = (window as unknown as { api?: Record<string, unknown> }).api
  if (!api) return undefined
  return api.eurekaLocalModel as EurekaLocalModelBridge | undefined
}

export async function readStatus(
  bridge: EurekaLocalModelBridge | undefined
): Promise<EurekaLocalModelStatus | null> {
  try {
    const result = await bridge?.status?.()
    return result ?? null
  } catch {
    return null
  }
}

function sameStatus(a: EurekaLocalModelStatus | null, b: EurekaLocalModelStatus | null): boolean {
  if (a === b) return true
  if (!a || !b) return false
  return (
    a.running === b.running &&
    a.backend === b.backend &&
    a.port === b.port &&
    a.model === b.model &&
    a.pid === b.pid
  )
}

function emit(): void {
  for (const listener of listeners) listener()
}

export function getLocalModelStatusSnapshot(): EurekaLocalModelStatus | null {
  return snapshot
}

export function subscribeLocalModelStatus(listener: () => void): () => void {
  listeners.add(listener)
  return () => {
    listeners.delete(listener)
    if (listeners.size === 0) {
      stopStatusPolling()
      snapshot = null
    }
  }
}

/** 立即读一次主进程状态，仅在值变化时通知（避免无变化重渲染 / 循环）。 */
export async function refreshLocalModelStatus(): Promise<EurekaLocalModelStatus | null> {
  const next = await readStatus(getLocalModelBridge())
  if (!sameStatus(snapshot, next)) {
    snapshot = next
    emit()
  }
  return next
}

/** 有界轮询：直到 running 或超期或最后一个消费者卸载；幂等（已在跑则不重复起）。 */
export function startStatusPolling(
  intervalMs: number = STATUS_POLL_INTERVAL_MS,
  deadlineMs: number = STATUS_POLL_DEADLINE_MS
): void {
  if (pollTimer !== null) return
  pollDeadline = Date.now() + deadlineMs
  const tick = async (): Promise<void> => {
    pollTimer = null
    if (listeners.size === 0) return
    const next = await refreshLocalModelStatus()
    if (next?.running) return
    if (Date.now() >= pollDeadline) return
    pollTimer = setTimeout(() => void tick(), intervalMs)
  }
  pollTimer = setTimeout(() => void tick(), intervalMs)
}

export function stopStatusPolling(): void {
  if (pollTimer !== null) {
    clearTimeout(pollTimer)
    pollTimer = null
  }
}

/** 测试专用：清空共享状态与定时器（生产不需要）。 */
export function __resetLocalModelFallbackStoreForTests(): void {
  stopStatusPolling()
  listeners.clear()
  snapshot = null
}
