import { useCallback, useEffect, useMemo, useRef, useState, useSyncExternalStore } from 'react'
import { flushSync } from 'react-dom'

import {
  applyTerminalViewToFact,
  decideV2FactRunGate,
  type SessionStateTerminalLike,
  type SessionStateViewLike,
  type TerminalFactLike,
  type TerminalSnapshot,
  type V2RunGateStateObsLike
} from '@eureka/cluster-tree'

import {
  getSnapshot as getSharedFactsSnapshot,
  loadFacts,
  storageKeyOf,
  subscribe as subscribeSharedFacts,
  type ClusterTerminalFact,
  type ClusterTerminalFacts
} from '../../../services/subagent/clusterTerminalFactsStore'
import { f02Mark, f02SetTerm } from '../../../services/subagent/f02Probe'
import { isSharedFactsStoreEnabled } from '../../../services/subagent/f02OptimizationSwitches'
import { isTerminalFactsFlushSyncEnabled } from '../../../services/subagent/terminalFlushSync'
import {
  currentRunIdOf,
  currentRunStartOf,
  isRestoredReplayBlock,
  noteRunIdEvidence,
  rememberTerminalFact,
  runFactsBatch,
  subscribeTerminalFacts,
  terminalFactOf
} from '../../../services/subagent/terminalFacts'

export type { ClusterTerminalFact, ClusterTerminalFacts }

/** 旧（per-hook）路径在 shared 模式下 getSnapshot 的稳定空引用（禁止就地修改）。 */
const EMPTY_FACTS: ClusterTerminalFacts = Object.freeze({}) as ClusterTerminalFacts

// ---- F701-a INT-W13 HOST（2026-11-16）：V2 `/active` + `/state` → 终止事实 ----------
// 纪律：
// - 仅消费 V2 **confirmed + verified + kernel + terminal_id 首见**（复用模块12 K-11
//   `applyTerminalViewToFact` 接受门）；pending/failed/unverified/bridge_compat 一律不产出事实。
// - `endedAt` 只来自 `confirmed_at`（helper 内校验 schema timestamp），本层不补 now()。
// - 失败/缺方法/超时 ⇒ 静默不合并（不伪造空事实，不崩 UI）。
// - 轮询有界：5s 间隔 + 每次请求 5s 超时 + 单轮在飞抑制；卸载/换根即清理。
const V2_FACTS_POLL_INTERVAL_MS = 5_000
const V2_FACTS_FETCH_TIMEOUT_MS = 5_000

/** 渲染层 `window.api.agentSessionStream` 的 V2 消费面（缺失即静默降级）。 */
interface V2FactsBridgeApi {
  getKernelActiveSessions?: () => Promise<V2BridgeResult>
  getKernelSessionState?: (sessionId: string) => Promise<V2BridgeResult>
}

type V2BridgeResult =
  | { ok: true; data: Record<string, unknown> }
  | { ok: false; error: string; code?: string }

const v2FactsBridgeApi = (): V2FactsBridgeApi | null => {
  if (typeof window === 'undefined') return null
  const api = (window as unknown as { api?: { agentSessionStream?: V2FactsBridgeApi } }).api
  return api?.agentSessionStream ?? null
}

/** 渲染层侧请求上限（主进程另有 5s AbortSignal.timeout；此墙防 IPC 悬挂）。 */
function withTimeout<T>(promise: Promise<T>, ms: number): Promise<T> {
  return new Promise<T>((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error('v2 terminal fact fetch timeout')), ms)
    promise.then(
      (value) => {
        clearTimeout(timer)
        resolve(value)
      },
      (error) => {
        clearTimeout(timer)
        reject(error)
      }
    )
  })
}

/**
 * F701-a INT-W17（1C）：V2 fact 在 f39 公共形状之上携带门所需的证据字段。
 * `terminalId` / `seq` 只存在于 hook 内部，不改变 `ClusterTerminalFacts` 公共返回形态。
 */
export interface V2ClusterTerminalFact extends ClusterTerminalFact {
  terminalId?: string | null
  seq?: number | null
}

export type V2ClusterTerminalFacts = Record<string, V2ClusterTerminalFact>

/** 每个 cherry key 的当前门输入（来自最近一轮 `/state`；缺失 = null）。 */
export interface V2GateStateObs extends V2RunGateStateObsLike {
  state: string | null
  stale: boolean | null
  terminalId: string | null
  terminalConfirmed: boolean | null
}

export interface V2GateMeta {
  runStartSeq: number | null
  currentRunId: string | null
  stateObs: V2GateStateObs | null
}

/** V2 事实 → f39 `ClusterTerminalFact` 形状（只填有证据的字段，其余显式 null）。 */
const toClusterTerminalFact = (fact: TerminalFactLike): V2ClusterTerminalFact => ({
  state: fact.state,
  endedAt: fact.endedAt,
  reasonCode: null,
  note: null,
  frameId: null,
  actor: null,
  scope: null,
  runStartedAt: null,
  runId: null,
  supersededAt: null,
  supersededBy: null,
  // INT-W17：门证据（不参与 f39 公共形态；投影时只读）。
  terminalId: fact.terminalId,
  seq: fact.seq ?? null
})

/**
 * INT-W14：V2 fact 的合并 key —— **只接受主进程解析出的 `cherry_session_id`**。
 * 缺失/非字符串/空白 ⇒ `null`（不得用 kernel id 冒充 cherry childSessionId）。
 * `kernelSessionId` 仅保留在签名中供诊断/调用方上下文，不参与 key 选择。
 */
export function pickV2FactKey(
  data: { cherry_session_id?: unknown } | null | undefined,
  _kernelSessionId: string
): string | null {
  const cherry = data?.cherry_session_id
  return typeof cherry === 'string' && cherry.trim() !== '' ? cherry : null
}

/** INT-W14 内部诊断（不改变 `ClusterTerminalFacts` 公共形态）。 */
export interface V2FactKeyDiagnostics {
  polls: number
  mapped: number
  unmapped: number
  unmappedKernelIds: string[]
}

const v2FactKeyDiagnostics: V2FactKeyDiagnostics = {
  polls: 0,
  mapped: 0,
  unmapped: 0,
  unmappedKernelIds: []
}

/** 测试/诊断只读快照（生产不消费）。 */
export const __getV2FactKeyDiagnosticsForTests = (): V2FactKeyDiagnostics => ({
  ...v2FactKeyDiagnostics,
  unmappedKernelIds: [...v2FactKeyDiagnostics.unmappedKernelIds]
})


/**
 * INT-W14 SOFT-1：V2 facts **持久合并** reducer（修复「每轮 next={} 重建」导致
 * 同 `terminal_id` 第二轮被 K-11 判 `idempotent_duplicate` 后 fact 消失）。
 *
 * - `prev` 一律保留：终止是历史事实；duplicate / 会话离开 `/active` / 本轮无 terminal
 *   都**不删除**已有 fact（与 f39 facts 持久语义一致）。
 * - `updates` 只含本轮 **accepted** fact（pending/failed/unverified/bridge_compat 已在
 *   调用方接受门被拒，不会进入本函数）；同 cherry key 的新 fact 覆盖旧 fact。
 * - `updates` 为空 ⇒ 返回 `prev` 原引用（`useState` 稳定，不触发无意义重渲染）。
 * - 纯函数：不改 `prev` / `updates`。
 */
export function mergeV2Facts(
  prev: V2ClusterTerminalFacts,
  updates: V2ClusterTerminalFacts
): V2ClusterTerminalFacts {
  const updateKeys = Object.keys(updates)
  if (updateKeys.length === 0) return prev
  // updates 只含本轮 accepted 新事实 ⇒ 每个 key 都是新证据，直接覆盖同 cherry key
  //（不按字段相等跳过：不同 terminal_id 可能产生同字段 fact，仍应视为新事实）。
  const merged: V2ClusterTerminalFacts = { ...prev }
  for (const key of updateKeys) {
    merged[key] = updates[key]
  }
  return merged
}

const sameStateObs = (a: V2GateStateObs | null, b: V2GateStateObs | null): boolean => {
  if (a === b) return true
  if (!a || !b) return false
  return (
    a.state === b.state &&
    a.stale === b.stale &&
    a.terminalId === b.terminalId &&
    a.terminalConfirmed === b.terminalConfirmed
  )
}

const sameGateMeta = (a: V2GateMeta, b: V2GateMeta): boolean =>
  a.runStartSeq === b.runStartSeq &&
  a.currentRunId === b.currentRunId &&
  sameStateObs(a.stateObs, b.stateObs)

/**
 * INT-W17：合并本轮 `/state` 门输入（只增/覆盖，不主动清空缺失 key——与 fact 持久语义一致）。
 * 引用稳定：无变化时返回 `prev`（`useState` 不触发无意义重渲染）。
 */
export function mergeV2GateMeta(
  prev: Record<string, V2GateMeta>,
  updates: Record<string, V2GateMeta>
): Record<string, V2GateMeta> {
  const keys = Object.keys(updates)
  if (keys.length === 0) return prev
  let changed = false
  const next: Record<string, V2GateMeta> = { ...prev }
  for (const key of keys) {
    const before = prev[key]
    const after = updates[key]
    if (before && sameGateMeta(before, after)) continue
    next[key] = after
    changed = true
  }
  return changed ? next : prev
}

/**
 * INT-W17：门控投影（纯函数；行为级 P3 判据的落点）。
 *
 * - 仅 `decision.merge === true` 的 V2 fact 覆盖 `baseFacts` 同 key；
 * - `stale-fact` ⇒ 不覆盖（旧 run 不压制新 run），但事实仍保留在调用方持久集合；
 * - `unknown` ⇒ A′ 沿用历史展示（merge=true, usable=false）；
 * - 无任何覆盖时返回 `baseFacts` 原引用（稳定快照，防无意义重渲染）。
 */
export function projectV2Facts(
  baseFacts: ClusterTerminalFacts,
  v2Facts: V2ClusterTerminalFacts,
  gateMeta: Record<string, V2GateMeta>
): ClusterTerminalFacts {
  const keys = Object.keys(v2Facts)
  if (keys.length === 0) return baseFacts

  let mergedAny = false
  const out: ClusterTerminalFacts = { ...baseFacts }
  for (const key of keys) {
    const fact = v2Facts[key]
    const meta = gateMeta[key]
    const decision = decideV2FactRunGate({
      fact: {
        terminalId: fact.terminalId ?? null,
        seq: fact.seq ?? null,
        endedAt: fact.endedAt,
        supersededAt: fact.supersededAt ?? null,
        runId: fact.runId ?? null
      },
      runStartSeq: meta?.runStartSeq ?? null,
      currentRunId: meta?.currentRunId ?? null,
      stateObs: meta?.stateObs ?? null
    })
    if (!decision.merge) continue
    out[key] = fact
    mergedAny = true
  }
  return mergedAny ? out : baseFacts
}



const parseMs = (value: unknown): number | null => {
  if (typeof value !== 'string' || value.trim() === '') return null
  const ms = Date.parse(value)
  return Number.isFinite(ms) ? ms : null
}

const finiteNumberOrNull = (value: unknown): number | null =>
  typeof value === 'number' && Number.isFinite(value) ? value : null

/**
 * INT-W17（1C）：从 `/state` 结果取 `run_start_seq`。
 * 允许落点：`state.run_start_seq`（推荐，不内嵌 terminal）或 `terminal.run_start_seq`
 * （向后兼容读取，不双写/不伪造）。
 *
 * SOFT-2（INT-GATE-REVIEW，2026-11-17）：**仅当顶层 key 不存在**才回退 terminal。
 * 顶层存在且为 `null` / 非法 ⇒ `null`（契约语义：null = unknown，不得回退成嵌套值）。
 */
export function readRunStartSeq(
  data: SessionStateViewLike,
  terminal: Record<string, unknown> | null
): number | null {
  if (Object.prototype.hasOwnProperty.call(data, 'run_start_seq')) {
    return finiteNumberOrNull(data.run_start_seq)
  }
  if (terminal && Object.prototype.hasOwnProperty.call(terminal, 'run_start_seq')) {
    return finiteNumberOrNull(terminal.run_start_seq)
  }
  return null
}

/** INT-W17：从 `/state` 结果取门所需结构观测（不改写、不推断）。 */
const readStateObs = (
  data: SessionStateViewLike,
  terminal: Record<string, unknown> | null
): V2GateStateObs => ({
  state: typeof data.state === 'string' ? data.state : null,
  stale: typeof data.stale === 'boolean' ? data.stale : null,
  terminalId:
    terminal && typeof terminal.terminal_id === 'string' && terminal.terminal_id.trim() !== ''
      ? terminal.terminal_id
      : null,
  terminalConfirmed:
    typeof data.terminal_confirmed === 'boolean'
      ? data.terminal_confirmed
      : terminal && typeof terminal.confirmed === 'boolean'
        ? terminal.confirmed
        : null
})

/**
 * R8 E4：终止事件载荷未携带 run 起点时，用该 child 当前块的 createdAt 补录
 *（GROUP_CONTRACT §1 来源 2：终止事件发生时该 child 的当前 block createdAt）。
 * 只接受**不晚于 endedAt** 的块起点（晚于则是新 run，不能冒充本 fact 的 run）。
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

/**
 * 终止事实（UI 投影）按根会话分桶，localStorage 持久化。
 * 事实单调：同 run 只能被更早的 confirmedAt 覆盖，stale/unknown 事件不得回写 running。
 *
 * R8 E4：**只向 UI 暴露对该 run 仍有效的事实**（`terminalFactOf` 有效性门）——旧 run 的
 * 终止记录保留为历史，但不再压制同一 child 的新 run。树图例/详情/活动读同一有效事实。
 *
 * 入口呼吸态与面板宿主共用本 hook；触发按钮不再读全局 registry，
 * 因此其他会话的运行子代理不会让当前会话的入口一直呼吸。
 *
 * R10：默认走**模块级共享 store**（`clusterTerminalFactsStore`）——按 rootSessionId 分桶的
 * 单监听 / 单订阅 / 稳定快照，Event 处理不再乘以 hook 实例数。以下旧（per-hook）实现作为
 * A/B 的 control 臂原位保留：`isSharedFactsStoreEnabled() === false`（关闭 R10-P1）
 * 或 `isTerminalFactsFlushSyncEnabled() === true`（flushSync 兼容路径）时生效。
 *
 * 两个分支共用同一套 hook 顺序（useState/useSyncExternalStore/effects 恒定），
 * 因此开关可在不 reload 的同一实例内切换（A/B），不会触发 hooks 顺序错误。
 */
export function useClusterTerminalFacts(rootSessionId: string | null): ClusterTerminalFacts {
  const key = storageKeyOf(rootSessionId)
  const shared = isSharedFactsStoreEnabled() && !isTerminalFactsFlushSyncEnabled()

  // ---- 旧路径状态（shared 模式下不水合、不订阅，保持零额外开销）----
  const [facts, setFacts] = useState<ClusterTerminalFacts>(() => (shared ? EMPTY_FACTS : loadFacts(key)))
  // F2（R15.5d）：渲染期镜像（非第二状态源）——事件回调里计算 next 并同步更新，保证同 tick
  // 多事件不互相覆盖；持久化写也不再依赖 setFacts updater（渲染期副作用）。
  const factsRef = useRef<ClusterTerminalFacts>(facts)
  factsRef.current = facts
  // R8 E4：run 起点证据/作废会改变「有效 fact」集合，须触发重算（树图例/详情同步）。
  const [version, setVersion] = useState(0)

  // ---- 共享 store 订阅（shared 模式生效；旧路径返回稳定空引用 + 空订阅）----
  const subscribeShared = useCallback(
    (listener: () => void) =>
      shared ? subscribeSharedFacts(rootSessionId, listener) : () => undefined,
    [shared, rootSessionId]
  )
  const readShared = useCallback(
    () => (shared ? getSharedFactsSnapshot(rootSessionId) : EMPTY_FACTS),
    [shared, rootSessionId]
  )
  const sharedFacts = useSyncExternalStore(subscribeShared, readShared, readShared)

  useEffect(() => {
    if (shared) return
    setFacts(loadFacts(key))
  }, [key, shared])

  useEffect(() => {
    if (shared) return
    return subscribeTerminalFacts(() => setVersion((v) => v + 1))
  }, [shared])
  // INT-W17 残余（登记，不改 f39 契约）：shared 模式下本 hook 不订阅 f39 `terminalFacts`
  // 证据变化；V2 run 门主要依赖 5s `/state` 轮询（`v2GateMeta`），因此
  // `noteRunStartEvidence` / `noteRunIdEvidence` 变化可能滞后一轮才反映到投影。

  // ---- V2 facts（F701-a INT-W13 HOST）：/active → /state → confirmed fact ----------
  const [v2Facts, setV2Facts] = useState<V2ClusterTerminalFacts>({})
  // INT-W17：每个 cherry key 的门输入（run_start_seq / 结构观测）；与 fact 一样跨轮保留。
  const [v2GateMeta, setV2GateMeta] = useState<Record<string, V2GateMeta>>({})
  const v2SnapshotRef = useRef<TerminalSnapshot>({ version: 0, seenTerminalIds: [] })

  useEffect(() => {
    const reset = (): void => {
      v2SnapshotRef.current = { version: 0, seenTerminalIds: [] }
      setV2Facts({})
      setV2GateMeta({})
    }
    // 无根会话不轮询（保持既有行为：不触网、无空转）。
    if (!rootSessionId) {
      reset()
      return
    }
    const api = v2FactsBridgeApi()
    const getActive = api?.getKernelActiveSessions
    const getState = api?.getKernelSessionState
    if (typeof getActive !== 'function' || typeof getState !== 'function') {
      reset()
      return
    }

    let cancelled = false
    let inFlight = false

    const poll = async (): Promise<void> => {
      if (cancelled || inFlight) return
      inFlight = true
      try {
        const active = await withTimeout(getActive(), V2_FACTS_FETCH_TIMEOUT_MS)
        if (cancelled) return
        if (!active.ok) return // active 失败：保持上一轮事实，不伪造空集合
        const ids = (active.data as { session_ids?: unknown }).session_ids
        if (!Array.isArray(ids)) return

        // 并行取 state（每请求独立 5s 超时；整轮上界 ≈ 单请求墙，不随节点数线性挂起）。
        const states = await Promise.all(
          ids.map(async (sessionId) => {
            if (typeof sessionId !== 'string' || sessionId === '') return null
            try {
              const state = await withTimeout(getState(sessionId), V2_FACTS_FETCH_TIMEOUT_MS)
              if (!state.ok) return null
              return { sessionId, data: state.data }
            } catch {
              return null // 单会话失败：静默跳过（不伪造）
            }
          })
        )
        if (cancelled) return

        const updates: V2ClusterTerminalFacts = {}
        const metaUpdates: Record<string, V2GateMeta> = {}
        const unmappedIds: string[] = []
        for (const entry of states) {
          if (!entry) continue
          // INT-W14：先定 key——未映射不得进入接受门（否则 terminal_id 会被错误记入
          // snapshot.seenTerminalIds，后续映射成功时反被判 idempotent_duplicate 丢掉事实）。
          const key = pickV2FactKey(entry.data, entry.sessionId)
          if (!key) {
            unmappedIds.push(entry.sessionId)
            continue
          }
          const data = entry.data as unknown as SessionStateViewLike
          const rawTerminal = data.terminal
          const terminal =
            rawTerminal && typeof rawTerminal === 'object' && !Array.isArray(rawTerminal)
              ? (rawTerminal as unknown as Record<string, unknown>)
              : null
          // INT-W17：门输入必须每轮更新（即使本轮没有 terminal——`/state=running` 正是
          // 让旧 fact 失效的正证据）。fact 仍由接受门决定是否产出。
          metaUpdates[key] = {
            runStartSeq: readRunStartSeq(data, terminal),
            currentRunId: currentRunIdOf(key),
            stateObs: readStateObs(data, terminal)
          }
          if (!terminal) continue
          const applied = applyTerminalViewToFact(
            v2SnapshotRef.current,
            terminal as unknown as SessionStateTerminalLike
          )
          // accepted ⇔ fact !== null（helper 不变量）；拒绝 = 不产出、不推进 snapshot。
          if (!applied.accepted || !applied.fact) continue
          v2SnapshotRef.current = applied.snapshot
          updates[key] = toClusterTerminalFact(applied.fact)
        }
        v2FactKeyDiagnostics.polls += 1
        v2FactKeyDiagnostics.mapped += Object.keys(updates).length
        v2FactKeyDiagnostics.unmapped += unmappedIds.length
        const prevUnmapped = v2FactKeyDiagnostics.unmappedKernelIds.join('\u0000')
        v2FactKeyDiagnostics.unmappedKernelIds = unmappedIds
        if (unmappedIds.length > 0 && unmappedIds.join('\u0000') !== prevUnmapped) {
          // 诊断面（不改变返回形态；每个 unmapped 集合变化只记一次，避免 5s 噪声）。
          console.debug('[useClusterTerminalFacts] V2 state unmapped (no cherry_session_id)', {
            kernelSessionIds: [...unmappedIds]
          })
        }
        // SOFT-1：持久合并（duplicate / 离开 active / 无 terminal 均保留历史 confirmed fact）。
        setV2Facts((prev) => mergeV2Facts(prev, updates))
        // INT-W17：门输入与 fact 同轮持久化；缺失 key 不清空（沿用最近一次观测，A′ 残余）。
        setV2GateMeta((prev) => mergeV2GateMeta(prev, metaUpdates))
      } catch {
        // active/整体失败或渲染层墙触发：保持上一轮事实（不伪造、不清空）。
      } finally {
        inFlight = false
      }
    }

    void poll()
    const timer = setInterval(() => {
      void poll()
    }, V2_FACTS_POLL_INTERVAL_MS)
    return () => {
      cancelled = true
      clearInterval(timer)
      reset()
    }
  }, [rootSessionId])

  const onTerminal = useCallback(
    (event: Event): void => {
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
      f02Mark('evt', detail.id)
      f02SetTerm(detail.id)
      const endedAt =
        detail.endedAt && Number.isFinite(Date.parse(detail.endedAt))
          ? detail.endedAt
          : new Date().toISOString()
      const endedMs = Date.parse(endedAt)
      const currentRun = currentRunStartOf(detail.id)
      const blockCreatedAt = blockCreatedAtOf(detail.id)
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
      // F2（R15.5d）：一个事件内 run 门证据 + 终止事实写入合成一次 notify（顺序不变：
      // noteRunIdEvidence 先于 rememberTerminalFact）。
      const stored = runFactsBatch(() => {
        if (typeof detail.runId === 'string' && detail.runId.trim() !== '') {
          noteRunIdEvidence(detail.id as string, detail.runId)
        }
        return rememberTerminalFact(detail.id as string, fact) ?? fact
      })
      const detailId = detail.id as string
      const apply = (): void => {
        f02Mark('store_pre', detailId)
        const prev = factsRef.current
        if (JSON.stringify(prev[detailId]) === JSON.stringify(stored)) {
          f02Mark('store_post', detailId)
          return
        }
        const next = { ...prev, [detailId]: stored }
        // 同步更新镜像，保证同 tick 多事件不互相覆盖。
        factsRef.current = next
        try {
          window.localStorage.setItem(key, JSON.stringify(next))
        } catch {
          /* storage unavailable: in-memory fact still applies for this renderer */
        }
        setFacts(next)
        f02Mark('store_post', detailId)
      }
      // P1-b（F02 R8）：终止事实到达即同步提交（flushSync），让「已停止」在下一帧绘制前落实，
      // 而非排队到批次末尾。flushSync 不可用 / 在 React 生命周期中而抛错时回退普通 setFacts。
      // F02-R9：改由 isTerminalFactsFlushSyncEnabled() 门控（默认 OFF——R8 只门控了逐块
      // dispatch，未门控本实例；Entry/PanelHost 两个 hook 实例可被 React 自动批处理）。
      if (isTerminalFactsFlushSyncEnabled()) {
        try {
          flushSync(apply)
        } catch {
          apply()
        }
      } else {
        apply()
      }
    },
    [key]
  )

  useEffect(() => {
    if (shared) return
    window.addEventListener('eureka:cluster-terminal', onTerminal)
    return () => window.removeEventListener('eureka:cluster-terminal', onTerminal)
  }, [onTerminal, shared])

  const legacyActive = useMemo(() => {
    const active: ClusterTerminalFacts = {}
    for (const id of Object.keys(facts)) {
      const effective = terminalFactOf(id)
      if (effective) active[id] = effective
    }
    return active
  }, [facts, version])

  const baseFacts = shared ? sharedFacts : legacyActive

  // INT-W17（1C + A′）：V2 confirmed 事实**门控**覆盖同 id f39 事实。
  // - 仅 `decideV2FactRunGate().merge === true` 的 V2 fact 覆盖（旧 run 的 fact 不压制新 run）；
  // - stale fact 仍保留在 `v2Facts`（历史），只是不进当前投影，不回写 running；
  // - `unknown` 按 A′ 沿用历史展示（无当前 run 正证据时不隐藏已确认终止）。
  return useMemo(
    () => projectV2Facts(baseFacts, v2Facts, v2GateMeta),
    [baseFacts, v2Facts, v2GateMeta]
  )
}
