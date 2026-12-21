/**
 * F20 B6-2b / C1-1（2026-10-07）：半终止态（terminating / propagating）**呈现层 intent 上下文**。
 *
 * 依据：协同 MD `.trae/documents/20261007_模块0_F20F19_终止语义与集群事件架构协同.md`
 * §4.1 C1-1（stopIntentAt Map + TTL 30s + 终态即清，fail-soft 双保险）、§3.2.1（D1：不新增
 * 状态枚举——半终止态由既有 `settling` 承载 + 渲染层「终止意图」上下文区分文案）。
 *
 * 语义纪律（C1 护栏，§4.1）：
 * - 本模块只是**呈现层上下文**——`不写状态机、不写块 status`（不污染契约投影）；
 * - 意图在场 ≠ 终态：仅用于「终止命令传递中」的即时呈现（点击 → 感知 <100ms）；
 * - fail-soft 双保险：① TTL 30s 到期自动失效（到期定时器触发一次通知，防无后续渲染时
 *   文案滞留）；② 块到终态即由派生失效 / 确证链显式清除（`clearSubagentStopIntent`）。
 *
 * 派生唯一口径：`deriveSubagentStopping(childId, blockIsActive)` =
 *   intent 在场 ∧ 块未终态（调用方以状态机 isActiveState 派生传入）∧ 未超 TTL。
 */
import { useMemo, useSyncExternalStore } from 'react'

/**
 * intent 保鲜期（fail-soft 保险①）。
 * 标定依据（可复算）：C1-2 停止确证轮询最坏窗 = 500ms × 10 = 5s；停链最坏 ~4.3s；
 * 15s 反查冷却兜底一条周期 ⇒ 30s 为 ≥2× 余量（对齐 E2 `RUNNING_EVIDENCE_FRESH_MS` =
 * 2 × SELF_HEAL_LOOKUP_COOLDOWN_MS 的同族标定惯例）。
 */
export const STOP_INTENT_TTL_MS = 30_000

/** childSessionId → 登记时刻（epoch ms）。 */
const stopIntentAt = new Map<string, number>()
/** 每子会话的到期定时器（TTL 后触发一次通知；重复登记重置）。 */
const expiryTimers = new Map<string, ReturnType<typeof setTimeout>>()
const listeners = new Set<() => void>()
let version = 0

const emit = (): void => {
  version += 1
  for (const listener of [...listeners]) {
    try {
      listener()
    } catch {
      /* 订阅者隔离：单个渲染订阅异常不影响意图登记 */
    }
  }
}

const clearExpiryTimer = (childSessionId: string): void => {
  const timer = expiryTimers.get(childSessionId)
  if (timer !== undefined) {
    clearTimeout(timer)
    expiryTimers.delete(childSessionId)
  }
}

const scheduleExpiry = (childSessionId: string): void => {
  clearExpiryTimer(childSessionId)
  expiryTimers.set(
    childSessionId,
    setTimeout(
      () => {
        expiryTimers.delete(childSessionId)
        // 到期即失效（读路径同口径复核）；仍在保鲜期（重复登记推后）则不清理
        if (!isSubagentStopIntentActive(childSessionId)) {
          if (stopIntentAt.delete(childSessionId)) emit()
        }
      },
      STOP_INTENT_TTL_MS + 50
    )
  )
}

/** 订阅意图变更（React 重渲染触发面）。 */
export const subscribeSubagentStopIntent = (listener: () => void): (() => void) => {
  listeners.add(listener)
  return () => {
    listeners.delete(listener)
  }
}

/** 版本号快照（useSyncExternalStore 用；仅变更时递增）。 */
export const getSubagentStopIntentVersion = (): number => version

/**
 * 登记终止意图（停止点击瞬间，对每个目标子会话调用）。
 * @param at 登记时刻（测试/对账可注入；缺省 now）
 */
export const markSubagentStopIntents = (
  childSessionIds: Iterable<string | null | undefined>,
  at: number = Date.now()
): void => {
  let changed = false
  for (const childSessionId of childSessionIds) {
    if (!childSessionId) continue
    stopIntentAt.set(childSessionId, at)
    scheduleExpiry(childSessionId)
    changed = true
  }
  if (changed) emit()
}

/** 清除终止意图（块已终态 / 确证收口时调用；幂等）。 */
export const clearSubagentStopIntent = (childSessionId: string | null | undefined): void => {
  if (!childSessionId) return
  clearExpiryTimer(childSessionId)
  if (stopIntentAt.delete(childSessionId)) emit()
}

/**
 * 意图在场 ∧ 未超 TTL（纯查询；读路径口径——过期即不在场）。
 * 注意：不含「块未终态」条件——该项由 `deriveSubagentStopping` 以调用方状态机派生叠加。
 */
export const isSubagentStopIntentActive = (
  childSessionId: string | null | undefined,
  now: number = Date.now()
): boolean => {
  if (!childSessionId) return false
  const at = stopIntentAt.get(childSessionId)
  if (at === undefined) return false
  return now - at <= STOP_INTENT_TTL_MS
}

/**
 * 半终止态派生（呈现唯一口径）：
 * intent 在场 ∧ 块未终态（`blockIsActive` = 状态机 `isActiveState` 派生） ∧ 未超 TTL。
 */
export const deriveSubagentStopping = (
  childSessionId: string | null | undefined,
  blockIsActive: boolean,
  now: number = Date.now()
): boolean => blockIsActive && isSubagentStopIntentActive(childSessionId, now)

/** 测试隔离 / 显式清场：清空意图与定时器并通知订阅者。 */
export const resetSubagentStopIntents = (): void => {
  for (const timer of expiryTimers.values()) clearTimeout(timer)
  expiryTimers.clear()
  stopIntentAt.clear()
  emit()
}

/** React 订阅钩子：该子会话当前是否有「终止意图」在场（TTL 内）。 */
export const useSubagentStopIntent = (childSessionId: string | null | undefined): boolean => {
  const version = useSyncExternalStore(
    subscribeSubagentStopIntent,
    getSubagentStopIntentVersion,
    getSubagentStopIntentVersion
  )
  // version 为订阅回填触发器（意图变更 / 到期后重算）
  return useMemo(() => isSubagentStopIntentActive(childSessionId), [childSessionId, version])
}

/** React 订阅钩子：意图版本号（组级计数场景——一次订阅驱动整组重算）。 */
export const useSubagentStopIntentVersion = (): number =>
  useSyncExternalStore(subscribeSubagentStopIntent, getSubagentStopIntentVersion, getSubagentStopIntentVersion)
