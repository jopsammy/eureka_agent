/**
 * 2026-12-08 叶 R（终止按钮幂等修复）：run-active 呈现派生（冻结签名，见方案 §7.2）。
 *
 * 症状（人类报告）：① 多点击终止失败；② 偶发无法终止；③ 输入后按钮不出现；④ 终止/运行态未幂等。
 * 本 hook 只解决**可见性**（按钮出现/呈现三态/停止动作门控），不改变终止执行权威。
 *
 * 派生（冻结公式）：
 *   runActive          := runIntent ∨ rootAuthoritativeRunning ∨ kernelProbeRunning
 *   buttonMode         := stopOverlay ? 'stopping' : (runActive ? 'pause' : 'send')
 *   stopActionEnabled  := runActive ∧ ¬stopOverlay   // stopping 中重复点击合并
 *
 * 输入源：
 * - `useRunIntent(topicId)`         —— 真实 send 置位的呈现投影（快照不置位）。
 * - `clusterSubtreeActivity(root)`  —— cherry f39 W3 权威活动源；`runningSessionIds` 含 root。
 * - `getKernelRunningState(root)`   —— mount 单发探针（重挂载恢复兜底）。
 * - `useSubagentStopIntent(root)`   —— stopping overlay（点击后、终态 fact 前的「终止中」窗口）。
 * - `eureka:cluster-terminal` / `eureka:session-terminal` —— 根终态事件到达即收 intent。
 *
 * 清/补消费者（本 hook 内 effect，§7.2-bis → §7.2-ter 修正后）：
 * - run 匹配终态 fact（`terminalMatchesRun` 门 ⇒ 属当前 run）⇒ `clearRunIntent`；
 * - authority/探针确认 running ⇒ `markRunIntent(topicId, 'recover')`（幂等）；
 * - **自然完成**仅当：intent 在场 ∧ ¬hasActiveAssistant ∧ authority 连续≥2轮 not-running
 *   （**根自身 run 口径**：不用子树 `activity.active`；assistant 活跃 / grace 窗内一律不清）；
 * - TTL(2h) 兜底。authority not-running **不得单独清** intent（症状③启动窗竞态）。
 *   §7.2-ter：子树 `active`（含后代）**不得**保根 intent——根回合结束即收回停止键，后代走集群树入口。
 *
 * 纪律：纯呈现派生——不写状态机、不写 message/block status、不新增终止语义。
 */
import { loggerService } from '@logger'
import store from '@renderer/store'
import {
  clearRunIntent,
  isRunIntentActive,
  markRunIntent,
  RUN_INTENT_START_GRACE_MS,
  runIntentStartedAt,
  terminalMatchesRun,
  useRunIntent
} from '@renderer/store/runIntent'
import { useSubagentStopIntent } from '@renderer/store/subagentStopIntent'
import { currentRunIdOf, currentRunStartOf } from '@renderer/services/subagent/terminalFacts'
import { buildAgentSessionTopicId } from '@renderer/utils/agentSession'
import { useEffect, useMemo, useRef, useState } from 'react'

/** 权威活动源轮询间隔（对齐 `AgentChat.tsx` 子树活动消费的 2s）。 */
const AUTHORITY_POLL_MS = 2_000
/** authority 连续 not-running 确认轮数（自然完成收回的防抖，跨 ≥2 轮询周期）。 */
const CLEAR_CONFIRM_POLLS = 2

const logger = loggerService.withContext('useTopicRunActive')

/**
 * §7.2-bis B：assistant 活跃状态（**局部谓词**，避免把重型 messageThunk 判定链拖入 hook）。
 * 仅这三态视为「run 仍在跑」——`hasActiveAssistant=true` 时 authority not-running 不得清 intent
 * （覆盖启动窗 / 慢启动 / assistant 未 materialize）。
 */
const isAssistantActiveStatus = (status?: string | null): boolean =>
  status === 'pending' || status === 'processing' || status === 'streaming'

/**
 * §7.2-bis B：topic「最新 assistant」是否处于活动态。
 * 轻量读取 `store.getState().messages`（messageIdsByTopic + entities），不 import messageThunk。
 */
const computeHasActiveAssistant = (topicId: string): boolean => {
  if (!topicId) return false
  const messages = (
    store.getState() as unknown as {
      messages?: {
        messageIdsByTopic?: Record<string, string[]>
        entities?: Record<string, { role?: string; status?: string } | undefined>
      }
    }
  ).messages
  const ids = messages?.messageIdsByTopic?.[topicId]
  if (!ids || ids.length === 0) return false
  const entities = messages?.entities
  for (let index = ids.length - 1; index >= 0; index -= 1) {
    const message = entities?.[ids[index]]
    if (message?.role === 'assistant') return isAssistantActiveStatus(message.status)
  }
  return false
}

export type ButtonMode = 'send' | 'pause' | 'stopping'

export interface TopicRunActive {
  /** 是否有真实 run 活跃（派生主值）。 */
  runActive: boolean
  /** 输入栏按钮三态。 */
  buttonMode: ButtonMode
  /** 停止动作是否可执行（runActive ∧ ¬stopOverlay）。 */
  stopActionEnabled: boolean
  /** 真实 send 置位的呈现投影（不作为唯一判据）。 */
  runIntent: boolean
  /** authority（clusterSubtreeActivity）判定根在跑。 */
  authoritativeRunning: boolean
  /** mount 核探针判定根在跑（首轮 authority 已知观测后即让位）。 */
  kernelProbeRunning: boolean
  /** stopping overlay（`subagentStopIntent`）。 */
  stopOverlay: boolean
}

interface SubtreeActivityLike {
  runningSessionIds?: string[]
  activityUnknown?: boolean
  /**
   * f39 子树活动：`active = runningRuns>0 ∨ kernelOnly ∨ activityUnknown ∨ inGrace`（**含后代**）。
   * §7.2-ter：根 intent 判定**不使用**该字段（子树口径会误保根 intent）；仅保留类型形状。
   */
  active?: boolean
}

interface AgentSessionStreamApiLite {
  getKernelRunningState?: (sessionId: string) => Promise<{ running?: boolean } | null | undefined>
  clusterSubtreeActivity?: (sessionId: string) => Promise<SubtreeActivityLike | null | undefined>
}

/** 渲染层 `window.api.agentSessionStream` 的轻量消费面（缺失即静默降级）。 */
const streamApi = (): AgentSessionStreamApiLite | null => {
  if (typeof window === 'undefined') return null
  const api = (window as unknown as { api?: { agentSessionStream?: AgentSessionStreamApiLite } }).api
  return api?.agentSessionStream ?? null
}

export function useTopicRunActive(rootSessionId: string | null): TopicRunActive {
  const topicId = useMemo(
    () => (rootSessionId ? buildAgentSessionTopicId(rootSessionId) : ''),
    [rootSessionId]
  )
  const runIntent = useRunIntent(topicId)
  const stopOverlay = useSubagentStopIntent(rootSessionId)
  const [authoritativeRunning, setAuthoritativeRunning] = useState(false)
  const [kernelProbeRunning, setKernelProbeRunning] = useState(false)
  // authority 连续 not-running 计数（自然完成收回防抖）。
  const notRunningPollsRef = useRef(0)
  // §7.2-bis D：本 run 是否已被确证「跑起来」（authority running ∨ hasActiveAssistant）——解除启动 grace。
  const seenActiveRef = useRef(false)
  // 记录上次观测到的 intent 起点；变化 ⇒ 新 run，重置 seenActive（使新 run 重新受 grace 保护）。
  const lastStartRef = useRef<number | null>(null)

  // mount 单发核运行态探针（重挂载恢复兜底；fail-soft）。
  useEffect(() => {
    if (!rootSessionId) {
      setKernelProbeRunning(false)
      return
    }
    let cancelled = false
    const probe = streamApi()?.getKernelRunningState
    if (typeof probe !== 'function') return
    void (async () => {
      try {
        const state = await probe(rootSessionId)
        if (cancelled) return
        const running = state?.running === true
        setKernelProbeRunning(running)
        if (running) markRunIntent(topicId, { rootSessionId, kind: 'recover' })
      } catch {
        /* fail-soft：unknown ⇒ 保守不置位，交 authority 纠偏 */
      }
    })()
    return () => {
      cancelled = true
    }
  }, [rootSessionId, topicId])

  // authority 轮询（f39 W3 唯一活动源）：纠偏 + 重挂载恢复 + 自然完成收回。
  useEffect(() => {
    if (!rootSessionId) {
      setAuthoritativeRunning(false)
      return
    }
    const query = streamApi()?.clusterSubtreeActivity
    if (typeof query !== 'function') return
    let cancelled = false
    notRunningPollsRef.current = 0

    const tick = async (): Promise<void> => {
      try {
        const activity = await query(rootSessionId)
        if (cancelled) return
        // activityUnknown：无法区分 idle / 观测失败 ⇒ 不据此置 running、不据此清 intent（fail-closed）。
        if (activity?.activityUnknown === true) return
        // 首轮已知观测起，authority 接管：mount 探针让位（仅作首轮前桥接）。
        setKernelProbeRunning(false)
        const running =
          Array.isArray(activity?.runningSessionIds) && activity.runningSessionIds.includes(rootSessionId)
        setAuthoritativeRunning(running)

        // §7.2-bis / §7.2-ter 输入快照（每 tick 现读，避免闭包陈旧）。
        // 注：**不再**读子树 `activity.active`——子树口径含后代，`active=true` 保根 intent 会让
        // 「根回合完成、仅后代在跑」时停止键滞留（违反 R17 J1 / f39 T13）。启动窗保护改由
        // `hasActiveAssistant`（B）+ `RUN_INTENT_START_GRACE_MS`（D）承担。
        const hasActiveAssistant = computeHasActiveAssistant(topicId)
        const intentActive = isRunIntentActive(topicId)
        const startedAt = runIntentStartedAt(topicId)

        // 新 run（intent 起点变化）⇒ 重置 seenActive，使新 run 重新受启动 grace 保护。
        if (startedAt !== lastStartRef.current) {
          lastStartRef.current = startedAt
          seenActiveRef.current = false
        }
        // run 确已跑起来（authority running ∨ assistant 活动）⇒ 解除启动 grace。
        if (running || hasActiveAssistant) {
          seenActiveRef.current = true
        }

        if (running) {
          notRunningPollsRef.current = 0
          if (!intentActive) {
            // 重挂载 / 快照回放后 runIntent 丢失：authority 确证 running ⇒ 补种（幂等）。
            markRunIntent(topicId, { rootSessionId, kind: 'recover' })
          }
          return
        }

        // root 不在 runningSessionIds：以下均「不得清 intent」的守护路径（§7.2-ter A/B/D）。
        if (!intentActive) {
          notRunningPollsRef.current = 0
          return
        }
        // B：assistant 仍活动（pending/processing/streaming）⇒ authority not-running 不得清（启动窗/慢启动/未 materialize）。
        if (hasActiveAssistant) {
          notRunningPollsRef.current = 0
          return
        }
        // D：intent 年龄 grace（mark 后 RUN_INTENT_START_GRACE_MS 内、且尚未 seenActive）⇒ 不清。
        const now = Date.now()
        const withinGrace =
          startedAt !== null && now - startedAt < RUN_INTENT_START_GRACE_MS
        if (withinGrace && !seenActiveRef.current) {
          notRunningPollsRef.current = 0
          return
        }
        // 自然完成收回（A②，§7.2-ter）：intent 在场 ∧ ¬hasActiveAssistant ∧ authority 连续 ≥2 轮 not-running
        // （根自身 run 口径；子树 active 不参与清判定）。
        notRunningPollsRef.current += 1
        if (notRunningPollsRef.current >= CLEAR_CONFIRM_POLLS) {
          notRunningPollsRef.current = 0
          clearRunIntent(topicId)
        }
      } catch {
        /* fail-soft：保留上一轮投影，不伪造 running / 不误清 */
      }
    }

    void tick()
    const timer = window.setInterval(() => void tick(), AUTHORITY_POLL_MS)
    return () => {
      cancelled = true
      window.clearInterval(timer)
    }
  }, [rootSessionId, topicId])

  // 根终态事件（f39 root record 投影）⇒ 收回 intent / 探针（**仅当终态属于当前 run**）。
  useEffect(() => {
    if (!rootSessionId) return
    const onTerminal = (event: Event): void => {
      const detail = (
        event as CustomEvent<{ id?: string; state?: string; runId?: string | null; endedAt?: string | null }>
      ).detail
      if (!detail?.id || detail.id !== rootSessionId) return
      if (detail.state !== 'cancelled' && detail.state !== 'failed') return
      // D2（2026-12-08 叶 R）：仅「run 匹配」终态才清 intent —— 旧 run 终态（runId 不符 /
      // endedAt 早于当前 run 起点）不得清除新 run 的 intent（违背 §7.2「run 匹配终态 fact」）。
      const gate = terminalMatchesRun(detail, currentRunIdOf(rootSessionId), currentRunStartOf(rootSessionId))
      if (!gate.matched) {
        logger.debug('root terminal ignored: stale run (run-gate miss)', {
          rootSessionId,
          runId: detail.runId ?? null,
          reason: gate.reason
        })
        return
      }
      notRunningPollsRef.current = 0
      setAuthoritativeRunning(false)
      setKernelProbeRunning(false)
      clearRunIntent(topicId)
    }
    window.addEventListener('eureka:cluster-terminal', onTerminal)
    window.addEventListener('eureka:session-terminal', onTerminal)
    return () => {
      window.removeEventListener('eureka:cluster-terminal', onTerminal)
      window.removeEventListener('eureka:session-terminal', onTerminal)
    }
  }, [rootSessionId, topicId])

  const runActive = runIntent || authoritativeRunning || kernelProbeRunning
  const buttonMode: ButtonMode = stopOverlay ? 'stopping' : runActive ? 'pause' : 'send'
  const stopActionEnabled = runActive && !stopOverlay

  return useMemo(
    () => ({
      runActive,
      buttonMode,
      stopActionEnabled,
      runIntent,
      authoritativeRunning,
      kernelProbeRunning,
      stopOverlay
    }),
    [runActive, buttonMode, stopActionEnabled, runIntent, authoritativeRunning, kernelProbeRunning, stopOverlay]
  )
}

