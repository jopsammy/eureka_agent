/**
 * f34 / F02-DEEP3 O8（2026-11-09）：预终止（pre-terminating）渲染层 overlay。
 *
 * 目的：人类确认终止后，真实 `D_abort`（→ kernel 停）约 0.3–1.5s；此窗口内节点无反馈。
 * 本 store 提供**显式非终态**的即时 overlay（«终止中…»），把人类可感提前到 <100ms；
 * **不改变真实终止语义**：
 *
 * - 绝不写 `terminalFacts`、绝不产生 `data-state=cancelled/failed`、绝不算「已终止」；
 * - 真实终态（record / 终态帧 / 静态终态）永远优先，overlay 只作补充；
 * - 幂等：同一 nodeId 重复 mark 不叠加；clear 单调；
 * - TTL：到期自动 clear（不伪造「已终止」，仅停止展示终止中）；
 * - 纯渲染层私面，不跨进程、不进 f27/f39 契约。
 */
import { useSyncExternalStore } from 'react'

export interface PreTerminationEntry {
  /** 幂等键（requestId）/ idempotencyKey；仅作展示与幂等键，不进契约。 */
  requestId: string
  /** 标记时刻（epoch ms）。 */
  startedAt: number
  /** TTL 截止（epoch ms）。 */
  expiresAt: number
}

export const PRE_TERMINATING_DEFAULT_TTL_MS = 15_000

type Listener = () => void

const entries = new Map<string, PreTerminationEntry>()
const listeners = new Set<Listener>()
let snapshotVersion = 0
let snapshotCache = new Map<string, PreTerminationEntry>()
const timers = new Map<string, ReturnType<typeof setTimeout>>()

const emit = (): void => {
  snapshotVersion += 1
  snapshotCache = new Map(entries)
  for (const listener of Array.from(listeners)) {
    try {
      listener()
    } catch {
      /* listener 失败不得影响其它订阅者 */
    }
  }
}

const clearTimer = (nodeId: string): void => {
  const timer = timers.get(nodeId)
  if (timer !== undefined) {
    clearTimeout(timer)
    timers.delete(nodeId)
  }
}

/** 标记节点为「终止请求已发出、尚未确认」。幂等：同 nodeId 覆盖同键，不叠加。 */
export const markPreTerminating = (
  nodeId: string,
  requestId: string,
  ttlMs: number = PRE_TERMINATING_DEFAULT_TTL_MS
): void => {
  if (!nodeId) return
  const ttl = Number.isFinite(ttlMs) && ttlMs > 0 ? ttlMs : PRE_TERMINATING_DEFAULT_TTL_MS
  const now = Date.now()
  const existing = entries.get(nodeId)
  if (existing && existing.requestId === requestId && existing.expiresAt > now) {
    return // 幂等：同请求重复点击不刷新、不叠加
  }
  entries.set(nodeId, { requestId, startedAt: now, expiresAt: now + ttl })
  clearTimer(nodeId)
  const timer = setTimeout(() => {
    // TTL 到期：只清除 overlay（不伪造终态）。
    const current = entries.get(nodeId)
    if (current && current.requestId === requestId) {
      entries.delete(nodeId)
      timers.delete(nodeId)
      emit()
    }
  }, ttl)
  // 不要阻止宿主进程退出（测试 / 非浏览器环境 timer 可能没有 unref）。
  if (typeof timer === 'object' && timer !== null && 'unref' in timer) {
    try {
      ;(timer as { unref?: () => void }).unref?.()
    } catch {
      /* ignore */
    }
  }
  timers.set(nodeId, timer)
  emit()
}

/** 清除 overlay（真实终态到达 / 失败 / 已收口）。幂等。 */
export const clearPreTerminating = (nodeId: string): void => {
  if (!nodeId) return
  if (!entries.has(nodeId) && !timers.has(nodeId)) return
  clearTimer(nodeId)
  if (entries.delete(nodeId)) emit()
}

/**
 * F6（F02 round 8）：预终止 overlay 的展示门 = 有 entry 且节点**未**处于真实终态。
 * 真实终态永远优先；overlay 只作非终态补充（不伪造终态、不改测量属性）。
 */
export const shouldShowPreTerminating = (
  hasEntry: boolean,
  node: { terminated?: boolean; state?: string }
): boolean => {
  if (!hasEntry) return false
  if (node.terminated) return false
  const state = node.state
  return state !== 'cancelled' && state !== 'failed' && state !== 'succeeded'
}

export const isPreTerminating = (nodeId: string): boolean => entries.has(nodeId)

export const getPreTermination = (nodeId: string): PreTerminationEntry | undefined => entries.get(nodeId)

export const subscribePreTermination = (listener: Listener): (() => void) => {
  listeners.add(listener)
  return () => {
    listeners.delete(listener)
  }
}

export const preTerminationSnapshot = (): Map<string, PreTerminationEntry> => snapshotCache

export const preTerminationVersion = (): number => snapshotVersion

/** 测试 / 场景隔离：清空全部 overlay 与定时器。 */
export const resetPreTermination = (): void => {
  for (const timer of timers.values()) clearTimeout(timer)
  timers.clear()
  if (entries.size === 0) return
  entries.clear()
  emit()
}

/** React 订阅：返回节点 overlay（不存在 ⇒ undefined）。 */
export const usePreTermination = (nodeId: string): PreTerminationEntry | undefined => {
  useSyncExternalStore(subscribePreTermination, preTerminationVersion, preTerminationVersion)
  return getPreTermination(nodeId)
}
