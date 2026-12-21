/**
 * 模块17 #8 · 会话双态数据源（生命周期 × 传输标签）。
 *
 * 契约：`.trae/documents/20261212_模块17_波动非死亡_连接韧性架构.md` §七 / §二 2.3。
 *
 * 数据源分工（双轴正交，写者分离）：
 * - **SessionLifecycle** ← 核 `/state`（服务端 authoritative；run 显式终态）。传输事件**不写**本轴。
 * - **TransportHealth** ← 桥 `/healthz.comm.channels[*]`（comm 四态）经模块12 单一确定性映射聚合。
 *
 * 纪律：
 * - fail-soft：任一读失败只保留上一帧，**不得**把失败当终态 / 当确认断开（unknown≠dead）。
 * - 观察循环有界：固定短周期单发 + 卸载 clearInterval（无 sleep 长循环 / 无无界集合）。
 * - 不本地判死：终态仅由核 `terminal`（run 事件）产生。
 */
import { useEffect, useState } from 'react'

import {
  aggregateTransportHealth,
  DEFAULT_SESSION_TRANSPORT_CHANNELS,
  type CommChannels,
  type Lifecycle,
  type Liveness,
  type SuspendKind,
  type TransportHealth
} from '@eureka/session-status'

/**
 * 模块17 四轴接线（AW 叶3）：本快照直接承载核四轴真值投影。
 *
 * 边界（`.trae/documents/20261213_模块17_三套状态词汇映射基线.md` §3.1 / §2.3）：
 * `subagentStateRegistry`（`services/subagent/subagentState.ts`，9 态编排状态机）是**子会话编排**状态机，
 * 与会话 `lifecycle` **非 1:1**（含 requested/spawning/blocked/settling 等编排中间态）；本文件**不合并**两者，
 * 只消费核 `/state` 的会话 run 四轴。`SubagentState.blocked` 的「合法等待」语义由 `lifecycle=running + liveness=suspended`
 * 在此承载，编排中间态仍归 subagentState。
 *
 * - `lifecycle`：新四轴骨架（starting/running/completed/failed/interrupted），不再混入 legacy `suspended`/`abnormal`。
 * - `liveness`：进度子轴（仅 `running` 有意义）。
 * - `suspendKind`：合法等待种类（仅 `liveness=suspended` 有意义）。
 * - `resumable`：仅 `interrupted` 有意义（`terminal_resumable`，true/false/null 不臆测）。
 */
export type SessionStatusAxesSource = 'axes' | 'top-level' | 'legacy' | 'none'

/**
 * canonical 四轴 / `axes` 派生结果（`session_state_view` 1.4.0）。
 * `axes` 在场为权威结构化投影；缺失兼容顶层 6 轴键；再缺失兼容 legacy `state/terminal`。
 * `runId` 为 `rs<run_start_seq>`（形态漂移/缺失 ⇒ null，不臆造）；`transport=null` 表示载荷未提供（不伪造）。
 */
export interface CanonicalAxesDerivation {
  lifecycle: Lifecycle
  liveness: Liveness | null
  suspendKind: SuspendKind | null
  resumable: boolean | null
  runId: string | null
  transport: TransportHealth | null
  source: Exclude<SessionStatusAxesSource, 'none'>
}

export interface SessionStatusSnapshot {
  lifecycle: Lifecycle
  liveness: Liveness | null
  suspendKind: SuspendKind | null
  resumable: boolean | null
  transport: TransportHealth
  /**
   * 传输轴是否已取得真实观测。初始/读失败保持 false（UI 中性显示检测中，不显示连接异常/连接正常）。
   * 仅 comm 聚合成功（含主通道信号）或 kernel 真实 axes transport 观测后置 true。
   */
  transportObserved: boolean
  /** canonical run 身份（rs<seq>）；null = 缺失/不可判定。 */
  runId: string | null
  /** 生命周期证据来源（axes / top-level / legacy / none）。 */
  axesSource: SessionStatusAxesSource
  /** 观测到载荷但 lifecycle 证据不可判定（不得当终态/死亡；保留上一帧）。 */
  lifecycleUndecided: boolean
}

export interface UseSessionStatusViewOptions {
  /** 观察周期（毫秒）；默认 6s（与既有短轮询口径一致）。 */
  intervalMs?: number
  /** 关闭观察（如测试/非活跃面）。 */
  enabled?: boolean
}

const DEFAULT_INTERVAL_MS = 6000

const TERMINAL_REASONS: readonly Lifecycle[] = ['completed', 'failed', 'interrupted']

const isRecord = (value: unknown): value is Record<string, unknown> =>
  value !== null && typeof value === 'object' && !Array.isArray(value)

const LIFECYCLE_VALUES: readonly Lifecycle[] = ['starting', 'running', 'completed', 'failed', 'interrupted']
const LIVENESS_VALUES: readonly Liveness[] = ['active', 'suspended', 'stalled']
const SUSPEND_KIND_VALUES: readonly SuspendKind[] = ['task', 'question', 'io', 'phase']
const TRANSPORT_VALUES: readonly TransportHealth[] = ['normal', 'reconnecting', 'abnormal', 'disconnected_confirmed']
const RUN_ID_PATTERN = /^rs[0-9]+$/

const isTransportHealth = (value: unknown): value is TransportHealth =>
  typeof value === 'string' && (TRANSPORT_VALUES as readonly string[]).includes(value)

/** 读取 canonical run 身份（`rs<run_start_seq>`）；形态漂移/缺失 ⇒ null（不臆造）。 */
const readRunId = (data: Record<string, unknown>): string | null => {
  const raw = data.run_id
  return typeof raw === 'string' && RUN_ID_PATTERN.test(raw) ? raw : null
}

/** axes 三态可续性：仅 interrupted 有意义；缺失/null = 不可判定（不回落顶层，遵守 axes 权威）。 */
const readAxesTerminalResumable = (axes: Record<string, unknown>, lifecycle: Lifecycle): boolean | null => {
  if (lifecycle !== 'interrupted') return null
  return typeof axes.terminal_resumable === 'boolean' ? axes.terminal_resumable : null
}

/**
 * `axes` canonical 结构化投影（`session_state_view` 1.4.0）：
 * 字段枚举与 `session_lifecycle` 2.0.0 / `module17/state_envelope` 1.0.0 一致。
 * `axes` 在场即权威：缺轴一律 null（不回退顶层，防混源臆造）；lifecycle 非法 ⇒ null（fail-closed）。
 */
function deriveFromAxes(axes: Record<string, unknown>, data: Record<string, unknown>): CanonicalAxesDerivation | null {
  if (!isLifecycle(axes.lifecycle)) return null
  const lifecycle = axes.lifecycle
  const liveness: Liveness | null =
    lifecycle === 'running' && isLiveness(axes.liveness) ? axes.liveness : null
  const suspendKind: SuspendKind | null =
    liveness === 'suspended' && isSuspendKind(axes.suspend_kind) ? axes.suspend_kind : null
  return {
    lifecycle,
    liveness,
    suspendKind,
    resumable: readAxesTerminalResumable(axes, lifecycle),
    runId: readRunId(data),
    transport: isTransportHealth(axes.transport) ? axes.transport : null,
    source: 'axes'
  }
}

const isLifecycle = (value: unknown): value is Lifecycle =>
  typeof value === 'string' && (LIFECYCLE_VALUES as readonly string[]).includes(value)
const isLiveness = (value: unknown): value is Liveness =>
  typeof value === 'string' && (LIVENESS_VALUES as readonly string[]).includes(value)
const isSuspendKind = (value: unknown): value is SuspendKind =>
  typeof value === 'string' && (SUSPEND_KIND_VALUES as readonly string[]).includes(value)

/** 读可续性：显式 `terminal_resumable`（含 null）优先，其次 `resumable` 别名 / legacy `terminal.resumable`。 */
function readTerminalResumable(data: Record<string, unknown>): boolean | null {
  if ('terminal_resumable' in data) {
    return typeof data.terminal_resumable === 'boolean' ? data.terminal_resumable : null
  }
  if (typeof data.resumable === 'boolean') return data.resumable
  const terminal = isRecord(data.terminal) ? data.terminal : null
  return terminal && typeof terminal.resumable === 'boolean' ? terminal.resumable : null
}

/** 从载荷读 suspend_kind（snake 主键 + camel 兼容）；仅 `liveness=suspended` 时返回。 */
function readSuspendKind(data: Record<string, unknown>, liveness: Liveness | null): SuspendKind | null {
  if (liveness !== 'suspended') return null
  const raw = 'suspend_kind' in data ? data.suspend_kind : data.suspendKind
  return isSuspendKind(raw) ? raw : null
}

/**
 * 核 `/state` → 会话四轴投影。
 *
 * 优先读核四轴真值（`lifecycle` 存在即权威）：`running` 读 `liveness`/`suspend_kind`；
 * `interrupted` 读 `terminal_resumable`；其余轴不适用一律 null（不伪造）。
 * 无四轴 `lifecycle` 时回落 legacy `state` / `terminal`（idle→starting / busy/stopping→running / terminal.reason→终态）；
 * **不再**用 `data.tools` 猜 `suspended`（旧逻辑把 `busy + liveness=suspended` 折成 legacy `lifecycle='suspended'`）。
 * 缺证据 → 保守（不伪造终态 / 不伪造可续）。
 */
export function deriveSessionStatusAxes(
  data: Record<string, unknown> | null | undefined
): CanonicalAxesDerivation | null {
  if (!isRecord(data)) return null

  // L2-①（2026-12-14）：stale 观测不可信 → 不应用（保留上一帧），防"复活后旧终态"误显已完成。
  if (data.stale === true) return null

  // `axes` 在场为权威结构化投影；场但形态非法/缺 lifecycle ⇒ fail-closed null（不回退混源）。
  if (data.axes !== undefined && data.axes !== null) {
    if (!isRecord(data.axes)) return null
    return deriveFromAxes(data.axes, data)
  }

  // 顶层 canonical 四轴（session_state_view 1.3.0+ 兼容键）。
  if (isLifecycle(data.lifecycle)) {
    const lifecycle = data.lifecycle
    if (lifecycle === 'running') {
      const liveness = isLiveness(data.liveness) ? data.liveness : null
      return {
        lifecycle,
        liveness,
        suspendKind: readSuspendKind(data, liveness),
        resumable: null,
        runId: readRunId(data),
        transport: null,
        source: 'top-level'
      }
    }
    if (lifecycle === 'interrupted') {
      return {
        lifecycle,
        liveness: null,
        suspendKind: null,
        resumable: readTerminalResumable(data),
        runId: readRunId(data),
        transport: null,
        source: 'top-level'
      }
    }
    // starting / completed / failed：liveness/suspendKind/resumable 均不适用。
    return {
      lifecycle,
      liveness: null,
      suspendKind: null,
      resumable: null,
      runId: readRunId(data),
      transport: null,
      source: 'top-level'
    }
  }

  // legacy `lifecycle='suspended'`（旧 SessionLifecycle 兼容并集）→ 兼容投影为 running+suspended。
  // legacy `lifecycle='abnormal'` 仅属 transport 轴（不在 canonical lifecycle 枚举内），不得作 lifecycle。
  if (data.lifecycle === 'suspended') {
    const raw = 'suspend_kind' in data ? data.suspend_kind : data.suspendKind
    return {
      lifecycle: 'running',
      liveness: 'suspended',
      suspendKind: isSuspendKind(raw) ? raw : null,
      resumable: null,
      runId: readRunId(data),
      transport: null,
      source: 'legacy'
    }
  }

  // legacy 载荷：**活体 `state` 优先于 `terminal_confirmed`**（修"终态先于 state"误序——
  // 复活 run 时对象可能残留旧 run 的 terminal_confirmed，若先判终态会把运行中误显已完成）。
  const state = typeof data.state === 'string' ? data.state : ''
  if (state === 'busy' || state === 'running' || state === 'stopping') {
    // legacy 也可携带显式 liveness 子轴（`liveness` / `liveness_state`）；不再靠 tools 猜 suspended。
    const livenessRaw = 'liveness' in data ? data.liveness : data.liveness_state
    const liveness = isLiveness(livenessRaw) ? livenessRaw : null
    return {
      lifecycle: 'running',
      liveness,
      suspendKind: readSuspendKind(data, liveness),
      resumable: null,
      runId: readRunId(data),
      transport: null,
      source: 'legacy'
    }
  }
  if (state === 'starting' || state === 'idle') {
    // idle 且无 run 终态：无活跃 run（非终态）；保持「启动/待命」呈现，绝不伪造 failed。
    return {
      lifecycle: 'starting',
      liveness: null,
      suspendKind: null,
      resumable: null,
      runId: readRunId(data),
      transport: null,
      source: 'legacy'
    }
  }
  if (state === 'unavailable') return null

  // legacy 终态（仅当 state 非活体/非启动待命时）。
  const terminal = isRecord(data.terminal) ? data.terminal : null
  const terminalConfirmed = data.terminal_confirmed === true
  const reason = terminal && typeof terminal.reason === 'string' ? terminal.reason : null
  if (terminalConfirmed && reason && (TERMINAL_REASONS as readonly string[]).includes(reason)) {
    const lifecycle = reason as Lifecycle
    // 终态可续性仅 interrupted 有意义；其余强制 null（不读取、不伪造）。
    const resumable = lifecycle === 'interrupted' ? readTerminalResumable(data) : null
    return {
      lifecycle,
      liveness: null,
      suspendKind: null,
      resumable,
      runId: readRunId(data),
      transport: null,
      source: 'legacy'
    }
  }
  return null
}

/**
 * 是否存在「载荷已给但 lifecycle 证据不可判定」的显式边界（≠终态/死亡）。
 * 用于 `SessionStatusSnapshot.lifecycleUndecided`：不可判定时保留上一帧且不臆测 failed/dead。
 */
export function isLifecycleEvidenceUndecidable(data: Record<string, unknown> | null | undefined): boolean {
  if (!isRecord(data)) return false
  if (data.stale === true) return false
  if (isRecord(data.axes)) return deriveFromAxes(data.axes, data) === null
  if (data.axes !== undefined && data.axes !== null) return true
  if ('lifecycle' in data) {
    if (isLifecycle(data.lifecycle) || data.lifecycle === 'suspended') return false
    return true
  }
  if (data.state === 'unavailable') return true
  if (data.state === 'terminal' && data.terminal_confirmed !== true) return true
  return false
}

/** 四轴兼容导出（旧测试/调用面保持 4 字段形状；canonical 全量走 `deriveSessionStatusAxes`）。 */
export function lifecycleFromKernelState(
  data: Record<string, unknown> | null | undefined
): { lifecycle: Lifecycle; liveness: Liveness | null; suspendKind: SuspendKind | null; resumable: boolean | null } | null {
  const derived = deriveSessionStatusAxes(data)
  if (!derived) return null
  return {
    lifecycle: derived.lifecycle,
    liveness: derived.liveness,
    suspendKind: derived.suspendKind,
    resumable: derived.resumable
  }
}

const SYNTHETIC_COMM_REASON_MARKERS = ['unwired', 'no_sample_yet', 'no_transport_sample'] as const

/**
 * 通道信号是否为合成/无样本占位（桥 `_fill` 的 `unwired`、采样器注册后首样本前 `no_sample_yet`、
 * 或 `no_transport_sample`）。判定：
 * - `reason` 含占位标记（不区分大小写）；
 * - 且 `sampled_at_ms` 缺失或为 null（`transportHealthz` 归一会剥掉该字段，故字段缺失同样计入）。
 * 若通道已带数值型 `sampled_at_ms`（真实样本证据），则不再视为占位。
 * 不改变 public 契约，也不把真实 `unknown`（如 `no_success_in_window`）吞掉。
 */
export function isSyntheticCommSignal(signal: CommChannels[string]): boolean {
  if (!isRecord(signal)) return false
  const reason = typeof signal.reason === 'string' ? signal.reason.toLowerCase() : ''
  if (!SYNTHETIC_COMM_REASON_MARKERS.some((marker) => reason.includes(marker))) return false
  const record = signal as Record<string, unknown>
  const sampled = 'sampled_at_ms' in record ? record.sampled_at_ms : record.sampledAtMs
  return sampled === undefined || sampled === null
}

/**
 * 仅保留已观测（真实样本）的会话主通道信号；合成占位/空通道被剔除。
 * 返回 undefined = 没有任何真实主通道观测（未观测态，不得聚合出 abnormal）。
 */
export function filterObservedCommChannels(channels: CommChannels | undefined): CommChannels | undefined {
  if (!channels || typeof channels !== 'object') return undefined
  const observed: CommChannels = {}
  let count = 0
  for (const id of DEFAULT_SESSION_TRANSPORT_CHANNELS) {
    const signal = channels[id]
    if (signal !== null && signal !== undefined && typeof signal === 'object' && !isSyntheticCommSignal(signal)) {
      observed[id] = signal
      count += 1
    }
  }
  return count > 0 ? observed : undefined
}

/** comm 聚合是否已取得真实观测（至少一个会话主通道真实信号在场；合成占位/缺席 ≠ 已观测异常）。 */
export function hasObservedCommChannels(channels: CommChannels | undefined): boolean {
  return filterObservedCommChannels(channels) !== undefined
}

/**
 * kernel `axes.transport` 是否为真实几何观测（而非合成占位）。
 * 仅当 `axes.transport_health` 在场、`reason !== 'no_transport_sample'`，且非
 * `channel_id='unknown'` + 无任何通道样本 时视为真实观测。合成 axes 不得覆盖 comm 聚合。
 */
export function hasObservedAxesTransport(data: Record<string, unknown> | null | undefined): boolean {
  if (!isRecord(data)) return false
  const axes = isRecord(data.axes) ? data.axes : null
  if (!axes) return false
  const th = isRecord(axes.transport_health) ? axes.transport_health : null
  if (!th) return false
  const reason = typeof th.reason === 'string' ? th.reason : ''
  if (reason === 'no_transport_sample') return false
  const channelId = typeof th.channel_id === 'string' ? th.channel_id : ''
  const channels = isRecord(th.channels) ? th.channels : null
  let hasChannelSample = false
  if (channels) {
    for (const value of Object.values(channels)) {
      if (typeof value === 'string' && value.length > 0) {
        hasChannelSample = true
        break
      }
      if (isRecord(value) && typeof value.state === 'string') {
        hasChannelSample = true
        break
      }
    }
  }
  if ((channelId === 'unknown' || channelId === '') && !hasChannelSample) return false
  return true
}

/** 提取 `/healthz.comm.channels`（兼容 `{data}` 包裹 / IPC 扁平 `{channels}`；缺失 → undefined）。 */
export function extractCommChannels(data: Record<string, unknown> | null | undefined): CommChannels | undefined {
  if (!isRecord(data)) return undefined
  const envelope = isRecord(data.data) ? data.data : data
  const comm = isRecord(envelope.comm) ? envelope.comm : envelope
  return isRecord(comm.channels) ? (comm.channels as CommChannels) : undefined
}

const sameSnapshot = (a: SessionStatusSnapshot, b: SessionStatusSnapshot): boolean =>
  a.lifecycle === b.lifecycle &&
  a.liveness === b.liveness &&
  a.suspendKind === b.suspendKind &&
  a.resumable === b.resumable &&
  a.transport === b.transport &&
  a.transportObserved === b.transportObserved &&
  a.runId === b.runId &&
  a.axesSource === b.axesSource &&
  a.lifecycleUndecided === b.lifecycleUndecided

const createInitialSessionStatusSnapshot = (): SessionStatusSnapshot => ({
  lifecycle: 'starting',
  liveness: null,
  suspendKind: null,
  resumable: null,
  transport: 'abnormal',
  transportObserved: false,
  runId: null,
  axesSource: 'none',
  lifecycleUndecided: false
})

interface SessionStatusState {
  sessionId: string
  snapshot: SessionStatusSnapshot
}

/**
 * 观察一个会话的双轴状态。任一数据源不可用 → 保留上一帧；初始 transportObserved=false
 * （未观测态，UI 中性显示检测中，不显示连接异常也不伪造正常）。
 * `sessionId` 变化时快照立即重置为安全初值（不继承上一会话的 observed/lifecycle）。
 * 返回的 transport 恒为四值之一；lifecycle 绝不由 transport 推导。
 */
export function useSessionStatusView(
  sessionId: string,
  options: UseSessionStatusViewOptions = {}
): SessionStatusSnapshot {
  const { intervalMs = DEFAULT_INTERVAL_MS, enabled = true } = options
  const [state, setState] = useState<SessionStatusState>(() => ({
    sessionId,
    snapshot: createInitialSessionStatusSnapshot()
  }))
  const snapshot = state.sessionId === sessionId ? state.snapshot : createInitialSessionStatusSnapshot()

  useEffect(() => {
    const api = (window as unknown as { api?: { agentSessionStream?: Record<string, unknown> } }).api
      ?.agentSessionStream as
      | {
          getTransportHealth?: () => Promise<
            { ok: true; data: Record<string, unknown> } | { ok: false; error: string; code?: string }
          >
          getKernelSessionState?: (sessionId: string) => Promise<
            { ok: true; data: Record<string, unknown> } | { ok: false; error: string; code?: string }
          >
          getKernelRunningState?: (sessionId: string) => Promise<{
            running: boolean
            kernelSessionId?: string
            source: 'mirror' | 'http' | 'no-mapping' | 'unknown'
          }>
        }
      | undefined

    const readTransport = api?.getTransportHealth
    const readLifecycle = api?.getKernelSessionState
    const resolveKernelId = api?.getKernelRunningState
    if (!enabled || !sessionId || (!readTransport && !readLifecycle)) return

    let cancelled = false
    // 根会话的 cherry id ≠ 核 id；`/state` 需要核 id。映射稳定，解析一次复用（幂等覆写无害）。
    let kernelSessionId: string | null = null

    const tick = async (): Promise<void> => {
      const next: Partial<SessionStatusSnapshot> = {}

      if (readTransport) {
        try {
          const res = await readTransport()
          if (!cancelled && res?.ok) {
            const channels = extractCommChannels(res.data)
            // 仅聚合真实主通道样本（剔除 unwired/no_sample_yet/no_transport_sample 合成占位）；
            // 读成功但无真实样本 = 未观测，保留上一帧观测态（不制造连接异常）。
            const observedChannels = filterObservedCommChannels(channels)
            if (observedChannels) {
              next.transport = aggregateTransportHealth(observedChannels)
              next.transportObserved = true
            }
          }
        } catch {
          // fail-soft：保留上一帧（失败 ≠ 确认断开）。
        }
      }

      if (readLifecycle) {
        if (!kernelSessionId && resolveKernelId) {
          try {
            const probe = await resolveKernelId(sessionId)
            if (!cancelled && probe?.kernelSessionId) kernelSessionId = probe.kernelSessionId
          } catch {
            // 映射不可得：本轮跳过生命周期读（保留上一帧，不伪造终态）。
          }
        }
        if (kernelSessionId) {
          try {
            const res = await readLifecycle(kernelSessionId)
            if (!cancelled && res?.ok) {
              const derived = deriveSessionStatusAxes(res.data)
              if (derived) {
                next.lifecycle = derived.lifecycle
                next.liveness = derived.liveness
                next.suspendKind = derived.suspendKind
                next.resumable = derived.resumable
                next.runId = derived.runId
                next.axesSource = derived.source
                next.lifecycleUndecided = false
                // axes.transport（canonical 链路轴）：仅真实观测（非合成 no_transport_sample/unknown 空样本）
                // 才可覆盖 /healthz.comm 聚合值；合成占位忽略（保留 comm 真值 / 未观测态）。
                if (derived.transport && hasObservedAxesTransport(res.data)) {
                  next.transport = derived.transport
                  next.transportObserved = true
                }
              } else if (isLifecycleEvidenceUndecidable(res.data)) {
                // 不可判定 ≠ 终态/死亡：保留上一帧 lifecycle，仅显式标记边界。
                next.lifecycleUndecided = true
              }
            }
          } catch {
            // fail-soft：保留上一帧（读失败 ≠ 终态）。
          }
        }
      }

      if (cancelled || Object.keys(next).length === 0) return
      setState((prev) => {
        const sameSession = prev.sessionId === sessionId
        const base = sameSession ? prev.snapshot : createInitialSessionStatusSnapshot()
        const merged: SessionStatusSnapshot = { ...base, ...next }
        if (sameSession && sameSnapshot(prev.snapshot, merged)) return prev
        return { sessionId, snapshot: merged }
      })
    }

    void tick()
    const timer = setInterval(() => void tick(), Math.max(1000, intervalMs))
    return () => {
      cancelled = true
      clearInterval(timer)
    }
  }, [sessionId, intervalMs, enabled])

  return snapshot
}
