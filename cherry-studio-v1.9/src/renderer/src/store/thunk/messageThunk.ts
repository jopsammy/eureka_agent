/**
 * @deprecated Scheduled for removal in v2.0.0
 * --------------------------------------------------------------------------
 * ⚠️ NOTICE: V2 DATA&UI REFACTORING (by 0xfullex)
 * --------------------------------------------------------------------------
 * STOP: Feature PRs affecting this file are currently BLOCKED.
 * Only critical bug fixes are accepted during this migration phase.
 *
 * This file is being refactored to v2 standards.
 * Any non-critical changes will conflict with the ongoing work.
 *
 * 🔗 Context & Status:
 * - Contribution Hold: https://github.com/CherryHQ/cherry-studio/issues/10954
 * - v2 Refactor PR   : https://github.com/CherryHQ/cherry-studio/pull/10162
 * --------------------------------------------------------------------------
 */
import { loggerService } from '@logger'
import { AiSdkToChunkAdapter } from '@renderer/aiCore/chunk/AiSdkToChunkAdapter'
import { AgentApiClient } from '@renderer/api/agent'
import db from '@renderer/databases'
import { getModel } from '@renderer/hooks/useModel'
import { fetchMessagesSummary, transformMessagesAndFetch } from '@renderer/services/ApiService'
import {
  deriveContentSessionName,
  resolveValidatedSessionName,
  selectNamingContext,
  shouldAttemptAutoRename
} from '@renderer/services/sessionNaming'
import { dbService } from '@renderer/services/db'
import { HistoryUnavailableError } from '@renderer/services/db/AgentMessageDataSource'
import { DbService } from '@renderer/services/db/DbService'
import FileManager from '@renderer/services/FileManager'
import { BlockManager, observeChunkIdentity } from '@renderer/services/messageStreaming/BlockManager'
import { reduceBlocksMonotonic } from '@renderer/services/messageStreaming/projectionReducer'
import { isAgentTurnInProgress } from '@renderer/services/subagent/finalReplyReconcile'
import { isRunIntentActive } from '@renderer/store/runIntent'
import { withBurstReveal } from '@renderer/services/messageStreaming/burstRevealScheduler'
import { createCallbacks } from '@renderer/services/messageStreaming/callbacks'
// F17 R5（2026-10-06，B2+B3 批）：M3 核真相对账（完成证据门）/ M2 恢复协调器（单飞恢复）/
// M4 断面续接（采纳合并步）。变更档：.trae/documents/20261006_模块0_F17R5B2B3断线自愈核心.md
import {
  buildRecoveryMetadata,
  connectionRecoveryCoordinator,
  type RecoveryBinding
} from '@renderer/services/messageStreaming/connectionRecoveryCoordinator'
import { fastLane } from '@renderer/services/messageStreaming/fastLane'
import {
  checkAdoptionGates,
  hasAdoptedSuccess,
  type KernelTruthSnapshot,
  reconcileKernelTruth
} from '@renderer/services/messageStreaming/kernelTruth'
// F17 R4（2026-10-06）：K-d 回合超时收敛哨兵（D_ack/D_div/D_self/D_end）——
// 路径1（直连 SSE 发送）与路径2（频道流/内核自主回合）共用同一状态机与收敛动作。
// 变更档：.trae/documents/20261006_模块0_F17R4超时收敛与帧预算哨兵.md
import {
  buildTurnConvergedError,
  probeKernelBusyFromBridge,
  startTurnSentinel,
  type TurnSentinelController,
  withSentinelObservation} from '@renderer/services/messageStreaming/turnConvergenceSentinel'
import { endSpan } from '@renderer/services/SpanManagerService'
import { createStreamProcessor, type StreamProcessorCallbacks } from '@renderer/services/StreamProcessingService'
// f14 SB5 / E40：幂等重拉跳过（同签名 → REPLACE no-op）；F17 R4：收敛动作同步 E4 复用 guard
import { exchangeGuard } from '@renderer/services/subagent/sessionFlowIdempotency'
import {
  clearAgentRuntimePhase,
  setAgentRuntimePhase
} from '@renderer/services/subagent/agentRuntimePhase'
import store from '@renderer/store'
import { updateTopicUpdatedAt } from '@renderer/store/assistants'
// 2026-12-10（压缩中状态跨会话感知修复）：核 id 提示缓存上提为反应式外部 store
// （写入 bump 版本 + 通知），useEurekaSessionId 经 useSyncExternalStore 订阅重算。
// messageThunk 只做**再导出**以保持既有导出面（组件侧不 import 本模块具名导出——
// mock 面约束见下方 F20 W3b 注释）。
import {
  __clearKernelIdHintsForTest,
  rememberKernelIdHint,
  resolveKernelIdHint
} from '@renderer/store/kernelIdHints'
export { __clearKernelIdHintsForTest, rememberKernelIdHint, resolveKernelIdHint }
// 2026-12-08 叶 R：真实 send 置位 run 意图（呈现投影；快照不置位），真终态收回。
import { clearRunIntent, markRunIntent } from '@renderer/store/runIntent'
import { type ApiServerConfig, type Assistant, type FileMetadata, type Model, type Topic } from '@renderer/types'
import type {
  AgentEffort,
  AgentSessionEntity,
  AgentThinkingConfig,
  GetAgentSessionResponse
} from '@renderer/types/agent'
import { ChunkType } from '@renderer/types/chunk'
import type { FileMessageBlock, ImageMessageBlock, MainTextMessageBlock, Message, MessageBlock } from '@renderer/types/newMessage'
import {
  AssistantMessageStatus,
  MessageBlockStatus,
  MessageBlockType,
  UserMessageStatus
} from '@renderer/types/newMessage'
import { uuid } from '@renderer/utils'
import { addAbortController, removeAbortController } from '@renderer/utils/abortController'
// E60（F14d/SB8·L3）：统一寻址解析（优先运行时实际口）
import { resolveAgentBaseURL } from '@renderer/utils/agentBaseURL'
import {
  buildAgentSessionTopicId,
  extractAgentSessionIdFromTopicId,
  isAgentSessionTopicId
} from '@renderer/utils/agentSession'
// F17 R4 / K-c·F2（2026-10-06）：delta 计数强制提交开关（运行时消融）
// F17 R5（2026-10-06）：connectionRecovery 总开关 + turnSentinel 在役判定（onExhausted 终态归属）
// F17 R6-B2-P1（2026-10-07）：fastLane 总开关（T-R1 首内容帧 mount 提交）
import {
  isConnectionRecoveryEnabled,
  isDeltaForceCommitEnabled,
  isFastLaneEnabled,
  isTurnSentinelEnabled
} from '@renderer/utils/featureFlags'
import {
  createAssistantMessage,
  createTranslationBlock,
  resetAssistantMessage
} from '@renderer/utils/messageUtils/create'
import { getMainTextContent } from '@renderer/utils/messageUtils/find'
// f13 E31（snapshot 1.6.0 rendererProbe.promptSubmit）：agent 提交结果观测——
// createAgentMessageStream 四结果点（api_disabled/http_!ok/no_body/成功）+
// fetchAndProcessAgentResponseImpl catch 兜底；probe 内部防 accepted 后流错误回写。
import { promptSubmitProbe } from '@renderer/utils/promptSubmitProbe'
import { getTopicQueue, waitForTopicQueue } from '@renderer/utils/queue'
import { defaultAppHeaders } from '@shared/utils'
import type { AISDKError, TextStreamPart } from 'ai'
import { t } from 'i18next'
import { isEmpty, throttle } from 'lodash'
import { LRUCache } from 'lru-cache'
import { mutate } from 'swr'

import type { AppDispatch, RootState } from '../index'
import { removeManyBlocks, updateOneBlock, upsertManyBlocks, upsertOneBlock } from '../messageBlock'
import { newMessagesActions, selectMessagesForTopic, type TopicCompactionState } from '../newMessage'
// import {
//   bulkAddBlocksV2,
//   clearMessagesFromDBV2,
//   deleteMessageFromDBV2,
//   deleteMessagesFromDBV2,
//   loadTopicMessagesThunkV2,
//   saveMessageAndBlocksToDBV2,
//   updateBlocksV2,
//   updateFileCountV2,
//   updateMessageV2,
//   updateSingleBlockV2
// } from './messageThunk.v2'

const logger = loggerService.withContext('MessageThunk')

const finishTopicLoading = async (topicId: string) => {
  await waitForTopicQueue(topicId)
  // F20 RT / D3（2026-10-12）：无条件清 → 守卫清（单点覆盖 4 调用点 :1679/:1959/:2090/:2272；
  // 详见 guardedClearTopicLoading 块注与变更档 20261012_模块8_F20RT渲染运行态修复批.md）
  void guardedClearTopicLoading(topicId)
  store.dispatch(newMessagesActions.setTopicFulfilled({ topicId, fulfilled: true }))
}

// F17 K-d（2026-10-06）：哨兵共用谓词/解析器（路径1 直连 SSE 与路径2 频道流同源）。
/**
 * 活动消息状态（processing/pending/searching/interrupted）——哨兵「仍挂起」判据
 * （与 F19 E4 复用 guard 同集）。
 * F17 R5 / D3（2026-10-06，B4+B5 批）：**纳入 INTERRUPTED**——「被打断·自愈中」非终态，
 * 哨兵/协调器须视为仍挂起（否则恢复接管前哨兵提前收兵 ⇒ 丢失续接责任）。
 * 回落语义：断窗内续帧或重订阅成功后，块状态 reducer（newMessage.upsertBlockReference）
 * 将 INTERRUPTED 落回 PROCESSING（该处**有意**不把 INTERRUPTED 列入排除集）。
 */
export const isActiveAssistantStatus = (status?: string | null): boolean =>
  status === AssistantMessageStatus.PROCESSING ||
  status === AssistantMessageStatus.PENDING ||
  status === AssistantMessageStatus.SEARCHING ||
  status === AssistantMessageStatus.INTERRUPTED

/** 回合核会话 id（ses_*）解析：消息自身 agentSessionId → 该 topic 最新带值消息（供桥 busy 探针）。 */
const resolveTurnKernelSessionId = (
  getState: () => RootState,
  topicId: string,
  messageId: string
): string | undefined => {
  const state = getState()
  const self = state.messages.entities[messageId]?.agentSessionId
  if (self) return self
  const ids = state.messages.messageIdsByTopic[topicId] ?? []
  for (let i = ids.length - 1; i >= 0; i--) {
    const message = state.messages.entities[ids[i]]
    if (message?.agentSessionId) return message.agentSessionId
  }
  return undefined
}

// ===== F20 W3b（2026-10-12）：核 id 提示缓存——首回合在飞窗 D3 守卫供能 =====================
// 变更档：.trae/documents/20261012_模块0_F20RT在飞映射补腿批.md
// 缺陷（w3_live 4/4 红）：首回合在飞窗（映射持久化于回合收尾——SessionMessageService
// persistAgentSessionId）agents store 无 agentSessionId ∧ 快照消息无携带 ⇒ 守卫核 id 解析
// miss ⇒ fail-open 清 loading。补腿：mount 探针（AgentSessionMessages D2 消费点
// consumeKernelRunningState 收到 {running, kernelSessionId}）把 kernelSessionId 写入缓存。
// 通道 = 反应式外部 store（`@renderer/store/kernelIdHints`，底层仍落 globalThis 单例 Map
// '__eurekaKernelIdHints' 与既有测试直接读写同键）。组件侧**不得** import messageThunk
// 具名导出（AgentSessionMessages.d4fastswitch.test.tsx 等对 messageThunk 钉显式工厂替身，
// §4.8 行为差异 1）——组件改从 kernelIdHints 模块写入（同键同 Map，并触发版本通知）。
// 缓存语义：keyed by sessionId（cherry 会话↔核会话绑定，跨回合稳定）⇒ 幂等覆写、终态/卸载不清。
/** 守卫链专用：topicId →（agent 会话 topic 时）提示缓存 fallback。 */
const guardKernelIdHintFallback = (topicId: string): string | undefined => {
  if (!isAgentSessionTopicId(topicId)) return undefined
  return resolveKernelIdHint(extractAgentSessionIdFromTopicId(topicId))
}

// ===== F20 立项批 / F2 主刀（2026-10-12）：在飞发送登记 ==========================
// 变更档：.trae/documents/20261012_模块0_F20基线静默停止键修复批.md
// 缺陷（刺探档 test_reports/f20_live/rt/base/ + 归因表钉死）：首回合发送在飞窗 mount 快照
// 对账 finally ⇒ D3 守卫核 id 三源全 miss（消息未回写 agentSessionId / 回扫 miss / hint 缓存
// miss——D2 mount 探针跑在核会话创建之前）⇒ unresolvable 分支 fail-open 清 loading ⇒ 发送
// 在飞期无人再置位 ⇒ 停止键整窗缺席（核 busy）。登记语义：发送路径
// （fetchAndProcessAgentResponseImpl）置 loading 前 add、finally（含错误分支）delete ⇒
// guardedClearTopicLoading / guardProbeTick 见 registry 在飞即跳过清除（与 busy 持有同语义：
// 退避重排 + TTL 300s 兜底）——loading 清除权归发送方 finally 逃逸阀（:1581 直发收口；
// 与核态无关，此为 F2 与 F2b 的分界）。
const inflightSendTopics = new Set<string>()
/** 测试布置/隔离：登记或注销在飞发送（改前缺席时测试经 typeof 检查自动跳过——红先证口径）。 */
export const __setInflightSendForTest = (topicId: string, inflight: boolean): void => {
  if (inflight) inflightSendTopics.add(topicId)
  else inflightSendTopics.delete(topicId)
}
/** 测试只读查询：在飞发送登记快照。 */
export const __getInflightSendsForTest = (): ReadonlySet<string> => inflightSendTopics
/** 测试隔离：清空在飞发送登记。 */
export const __clearInflightSendsForTest = (): void => {
  inflightSendTopics.clear()
}

// ===== F20 RT / D3（2026-10-12）：loading 清除守卫（核 busy 不灭灯） =====================
// 变更档：.trae/documents/20261012_模块8_F20RT渲染运行态修复批.md
// 缺陷：核 busy 会话切走再切回——channel adapter finally（:3208 区）/ 快照 REPLACE 后 finally
// （:1744 区）/ finishTopicLoading（:127 区，覆盖 4 调用点）三处无条件清 loading ⇒ 停止键
// （AgentSessionInputbar canAbort = isTopicRunning(loading) && streamingAskIds>0）与呼吸三点
// （AgentSessionMessages showWorkingIndicator）双灭。
// 守卫语义：清除前若有活跃 assistant（isActiveAssistantStatus）或有核 busy 直接证词 ⇒ 探核：
//   busy ⇒ 跳过本次清除 + 重排探针（退避 2s 起 ×2、cap 15s；清成功即停）；
//   不可达/核 id 不可解析 ⇒ 立即清 + degraded 日志（fail-open，防桥崩 UI 呆滞）；
//   idle ⇒ 正常清；硬 TTL（EUREKA_LOADING_GUARD_TTL_MS，默认 300s）累计 ⇒ 强制清 + warn。
// 不守（显式人类意图与真错误路径）：:1378（SSE 流 finally）/ :1575（错误兜底）/ Inputbar
// 停止·暂停——这些路径的无条件清 = 逃逸阀（人类 abort 立即灭灯）。
// 实施口径登记（设计文两点澄清，依据见变更档 §二）：
//   ① 「活跃集空 ⇒ 立即清」实施于武装判定（快路径）：无活动消息且无 busyEvidence ⇒ 清；
//     已凭核 busy 证词武装后，清降级由核态（idle/不可达/TTL）裁决——活跃投影可能恰被本
//     缺陷链洗成 success（wash-to-success），以它做持有期判据 = 自指。
//   ② 「新 user 消息 ⇒ 立即清」经探针实现（新交换 ⇒ 核 busy ⇒ 正确持有；中止未启 ⇒ idle ⇒
//     清）——投影 id diff 会因快照 REPLACE 换 user 消息 id（Cherry uuid vs kernel id）误触发。
const LOADING_GUARD_CONSTANTS = {
  BACKOFF_START_MS: 2_000,
  BACKOFF_MAX_MS: 15_000,
  TTL_MS: 300_000
} as const

interface LoadingGuardTestConfig {
  backoffStartMs?: number
  backoffMaxMs?: number
  ttlMs?: number
}
let loadingGuardTestConfig: LoadingGuardTestConfig | null = null

/** 测试专用运行期配置（不改变生产默认；nil = 恢复默认）。先例：__setTurnSentinelTestConfigForTest。 */
export const __setLoadingGuardConfigForTest = (cfg: LoadingGuardTestConfig | null): void => {
  loadingGuardTestConfig = cfg
}

interface LoadingGuardEntry {
  timer: ReturnType<typeof setTimeout> | null
  armedAt: number
  attempt: number
}
const loadingGuards = new Map<string, LoadingGuardEntry>()

/** 测试隔离：释放全部守卫计时器（不触碰 store）。 */
export const __disposeLoadingGuardsForTest = (): void => {
  for (const entry of loadingGuards.values()) {
    if (entry.timer !== null) clearTimeout(entry.timer)
  }
  loadingGuards.clear()
}

/** 硬 TTL 读取：测试 setter 优先 → EUREKA_LOADING_GUARD_TTL_MS（globalThis 环境注入）→ 默认 300s。 */
const loadingGuardTtlMs = (): number => {
  if (loadingGuardTestConfig?.ttlMs != null) return loadingGuardTestConfig.ttlMs
  try {
    const env = (globalThis as { process?: { env?: Record<string, string | undefined> } }).process?.env
    const raw = env?.EUREKA_LOADING_GUARD_TTL_MS
    const parsed = raw === undefined ? NaN : Number(raw)
    if (Number.isFinite(parsed) && parsed > 0) return parsed
  } catch {
    // 读取失败 = 默认
  }
  return LOADING_GUARD_CONSTANTS.TTL_MS
}

const topicHasActiveAssistant = (state: RootState, topicId: string): boolean => {
  const ids = state.messages?.messageIdsByTopic?.[topicId] ?? []
  for (let i = ids.length - 1; i >= 0; i--) {
    const m = state.messages?.entities?.[ids[i]]
    if (m?.role === 'assistant' && isActiveAssistantStatus(m.status)) return true
  }
  return false
}

/**
 * D3 桥探针 helper：本会话核 id ∈ 桥 busy 全集 ⇒ true；否则 false；不可达/桥 base 缺席 ⇒
 * 'unreachable'（fail-open 语义由调用方承载）。端点构造与超时语义照仓内既有 renderer 直连
 * 先例 probeKernelBusyFromBridge（turnConvergenceSentinel.ts:109-128：GET {base}/api/session/status、
 * 响应 {data: string[]} = busy 全集、AbortSignal.timeout(5s)、失败 = 无证据）。
 */
export const probeSessionBusyViaBridge = async (kernelSessionId: string): Promise<boolean | 'unreachable'> => {
  const bridgeBaseUrl = store.getState().runtime?.bridgeBaseURL ?? null
  if (!bridgeBaseUrl) return 'unreachable'
  const probe = await probeKernelBusyFromBridge(bridgeBaseUrl)
  if (!probe.reachable) return 'unreachable'
  return probe.busyIds.includes(kernelSessionId)
}

const doClearTopicLoading = (topicId: string): void => {
  const entry = loadingGuards.get(topicId)
  if (entry) {
    if (entry.timer !== null) clearTimeout(entry.timer)
    loadingGuards.delete(topicId)
  }
  store.dispatch(newMessagesActions.setTopicLoading({ topicId, loading: false }))
}

/**
 * 守卫退避重排共用（F20 立项批提取）：busy 持有（D3）/ 在飞发送持有（F2）/ IPC busy 持有
 * （F2b）三路径同语义——退避 2s 起 ×2、cap 15s；清成功即停（entry 被 doClear 删除）。
 */
const scheduleGuardProbe = (topicId: string, entry: LoadingGuardEntry): void => {
  entry.attempt += 1
  const start = loadingGuardTestConfig?.backoffStartMs ?? LOADING_GUARD_CONSTANTS.BACKOFF_START_MS
  const max = loadingGuardTestConfig?.backoffMaxMs ?? LOADING_GUARD_CONSTANTS.BACKOFF_MAX_MS
  const delay = Math.min(start * 2 ** Math.max(0, entry.attempt - 1), max)
  if (entry.timer !== null) clearTimeout(entry.timer)
  entry.timer = setTimeout(() => {
    void guardProbeTick(topicId)
  }, delay)
}

const guardProbeTick = async (topicId: string): Promise<void> => {
  const entry = loadingGuards.get(topicId)
  if (!entry) return // 已被清除路径收口（探针在飞期间的并发清除）
  // TTL 硬上限：守卫累计持有超时 ⇒ 强制清 + warn（守卫不得自身成为呆滞源）
  if (Date.now() - entry.armedAt >= loadingGuardTtlMs()) {
    logger.warn('F20 RT D3: loading guard TTL exceeded; force clear', { topicId, heldMs: Date.now() - entry.armedAt })
    doClearTopicLoading(topicId)
    return
  }
  // F2（2026-10-12，立项批）：在飞发送登记——发送路径仍在飞 ⇒ 跳过本次清除 + 重排（与 busy
  // 持有同语义；loading 清除权归发送方 finally 逃逸阀；TTL 兜底防发送方悬挂致呆滞）。
  if (inflightSendTopics.has(topicId)) {
    scheduleGuardProbe(topicId, entry)
    return
  }
  const state = store.getState()
  // 核 id 稳定源：会话上下文/消息回扫同一数据面（message.agentSessionId——:1606-1637
  // findExistingAgentSessionContext 与 :149-163 resolveTurnKernelSessionId 两先例）；缺 ⇒ 不可达清
  // W3b 追加末位 fallback：核 id 提示缓存（首回合在飞窗消息面全 miss 时由 mount 探针供能；
  // 仅守卫链——resolveTurnKernelSessionId 其它消费方〔pull-resume B2 映射门等〕语义不受染）。
  const kernelId = resolveTurnKernelSessionId(() => state, topicId, '') ?? guardKernelIdHintFallback(topicId)
  if (!kernelId) {
    // F2b（2026-10-12，立项批）：unresolvable 末位补腿——先 async 咨询核运行态 IPC（主进程
    // getSessionRunningState 有 mirror/http 双源；通道 agent-session-stream:get-kernel-running-state，
    // 异常兜底 {running:false}，sessionStreamIpc.ts:172-180）；running=true ⇒ 按 busy 持有处理
    // （退避重排）；false/IPC 异常 ⇒ 维持 fail-open doClear（degraded 日志保留）。sessionId 从
    // topicId 反解（isAgentSessionTopicId 门 + extractAgentSessionIdFromTopicId——与
    // guardKernelIdHintFallback 同反解先例）；非 agent 会话 topic ⇒ 无 IPC 语义 ⇒ doClear。
    const guardSessionId = isAgentSessionTopicId(topicId) ? extractAgentSessionIdFromTopicId(topicId) : null
    if (guardSessionId) {
      let ipcRunning: boolean | undefined
      try {
        const probe = await window.api.agentSessionStream.getKernelRunningState(guardSessionId)
        ipcRunning = probe?.running === true
      } catch {
        ipcRunning = undefined // IPC 失败（通道未注册/preload 未就绪）⇒ 维持 fail-open
      }
      if (!loadingGuards.has(topicId)) return // IPC 咨询在飞期间已被收口
      if (ipcRunning === true) {
        logger.info('F20 F2b: kernel id unresolvable but IPC reports running; hold loading (busy 语义)', {
          topicId,
          guardSessionId
        })
        scheduleGuardProbe(topicId, entry)
        return
      }
    }
    logger.warn('F20 RT D3: kernel id unresolvable; degraded clear (fail-open)', { topicId })
    doClearTopicLoading(topicId)
    return
  }
  let busy: boolean | 'unreachable'
  try {
    busy = await probeSessionBusyViaBridge(kernelId)
  } catch {
    busy = 'unreachable'
  }
  if (!loadingGuards.has(topicId)) return // 探针在飞期间已被收口
  if (busy === true) {
    // 核 busy ⇒ 跳过本次清除 + 重排探针（退避 2s 起 ×2、cap 15s；清成功即停）
    scheduleGuardProbe(topicId, entry)
    return
  }
  if (busy === 'unreachable') {
    logger.warn('F20 RT D3: bridge probe unreachable; degraded clear (fail-open)', { topicId, kernelId })
    doClearTopicLoading(topicId)
    return
  }
  // 核 idle ⇒ 正常清
  doClearTopicLoading(topicId)
}

/**
 * D3 守卫原语（三点共用：channel adapter finally / 快照 REPLACE 后 finally / finishTopicLoading）：
 *  - 无活动消息且无 busyEvidence ⇒ 立即清（活跃集空逃逸阀 + 快路径）；
 *  - 否则武装守卫（per-topic 单实例）首拍即探核：busy 持有 / idle·不可达清 / TTL 强制清。
 * opts.busyEvidence：GetHistory 信封 running=true 的直接核证词（D2）——绕过活跃前提
 * （投影可能已被 wash 成终态），清降级由核态裁决。
 */
const guardedClearTopicLoading = async (topicId: string, opts: { busyEvidence?: boolean } = {}): Promise<void> => {
  // F2（2026-10-12，立项批）：开头检查在飞发送登记——发送在飞 ⇒ 跳过本次清除 + 退避重排
  // （与 busy 持有同语义；TTL 300s 兜底）。置于活跃集快路径**之前**：首回合在飞窗快照
  // REPLACE 可把投影洗成终态/清空（活跃集空），以活跃集作前置判据会漏挡（实况双路径
  // 〔活跃集空直清 / unresolvable 降级清〕皆需此挡）。
  if (inflightSendTopics.has(topicId)) {
    let entry = loadingGuards.get(topicId)
    if (!entry) {
      entry = { timer: null, armedAt: Date.now(), attempt: 0 }
      loadingGuards.set(topicId, entry)
    }
    logger.info('F20 F2: inflight send registered; skip clear + reschedule guard', { topicId })
    scheduleGuardProbe(topicId, entry)
    return
  }
  const state = store.getState()
  if (!topicHasActiveAssistant(state, topicId) && !opts.busyEvidence) {
    doClearTopicLoading(topicId)
    return
  }
  if (!loadingGuards.has(topicId)) {
    loadingGuards.set(topicId, { timer: null, armedAt: Date.now(), attempt: 0 })
  }
  await guardProbeTick(topicId)
}

/**
 * F17 R5 / M4（2026-10-06，B2+B3 批）：断面续接采纳（pull-resume）——卡 B 三门强前置。
 *
 * 设计对照（R5 设计稿 §2.4.5 卡 B + 病灶 3 注）：
 *  - B1 completed 证据门（kernelTruth.checkAdoptionGates）：核 done 归因 + completed/step-finish
 *    证据在场才允许 success 翻转——**绕开**既有「快照构造全标 success」语义陷阱
 *    （EurekaAgentService.ts:2332 硬编码 success 不得单独作终态依据）；
 *  - B2 映射门：本地活动消息与核会话同源（agentSessionId 相等或无值——采纳落同源消息，
 *    不新建）；
 *  - B3 单调门：核 completed 文本（归一）⊇ 本地已呈现文本——防「拉回反而丢内容」；
 *  - 采纳执行 = 既有核快照通道（loadAgentSessionMessagesThunk：REPLACE/同签名幂等跳过，
 *    UPC 后块键同源），**不完整重发**（无新 user 消息 / 无新回合 id）；
 *  - 采纳成功 → 终态 success（核 completed 记录即真终态）→ exchangeGuard.markComplete 收口。
 * 返回 ok=false ⇒ 协调器交回 R4（不翻转不重试——H1 假恢复防线）。
 */
const buildPullResume = (args: {
  dispatch: AppDispatch
  getState: () => RootState
  sessionId: string
  topicId: string
  resolveMessageId: () => string
  kernelSessionId: () => string | undefined
  /** 路径2：采纳成功后回写物化标记（失败关闭的可见性反噬防线；路径1 无需）。 */
  onAdopted?: () => void
}): ((truth: KernelTruthSnapshot) => Promise<{ ok: boolean; detail?: string }>) => {
  return async (truth) => {
    try {
      const stateNow = args.getState()
      const resolvedId = args.resolveMessageId()
      const localMsg = stateNow.messages.entities[resolvedId]
      const gate = checkAdoptionGates(truth, {
        mapped: !localMsg?.agentSessionId || localMsg.agentSessionId === args.kernelSessionId(),
        localText: localMsg ? getMainTextContent(localMsg) : ''
      })
      if (!gate.ok) {
        logger.warn('F17 R5 pull-resume gate rejected (no fake recovery)', {
          sessionId: args.sessionId,
          failed: gate.failed
        })
        return { ok: false, detail: gate.failed }
      }
      await args.dispatch(loadAgentSessionMessagesThunk(args.sessionId))
      const after = args.getState()
      const resolvedAfter = after.messages.entities[resolvedId]
      const kernelSessionId = args.kernelSessionId()
      const adopted =
        resolvedAfter?.status === AssistantMessageStatus.SUCCESS ||
        (!!kernelSessionId &&
          hasAdoptedSuccess(
            Object.values(after.messages.entities) as unknown as Array<{
              role?: string
              topicId?: string
              agentSessionId?: string
              status?: string
            }>,
            args.topicId,
            kernelSessionId
          ))
      if (!adopted) {
        logger.warn('F17 R5 pull-resume adopted but terminal success not observed', { sessionId: args.sessionId })
        return { ok: false, detail: 'post-adopt-status-not-success' }
      }
      exchangeGuard.markComplete(args.sessionId)
      args.onAdopted?.()
      logger.info('F17 R5 pull-resume success', { sessionId: args.sessionId })
      return { ok: true }
    } catch (error) {
      logger.warn('F17 R5 pull-resume adoption failed (non-fatal)', {
        sessionId: args.sessionId,
        error: error instanceof Error ? error.message : String(error)
      })
      return { ok: false, detail: 'adoption-exception' }
    }
  }
}

/** F17 R5：恢复预算越界（哨兵禁用时）的显式收敛错误——不冒充 D_* 文案（语义独立）。 */
const buildRecoveryExhaustedError = (reason: string, attempts: number): Error => {
  const error = new Error(`回合恢复超界（${reason}，尝试 ${attempts} 次）仍无终态证据，按中断结算。可重试。`)
  error.name = 'TurnConvergenceError'
  return error
}

type AgentSessionContext = {
  agentId: string
  sessionId: string
  agentSessionId?: string
  effort?: AgentEffort
  thinking?: AgentThinkingConfig
  /** f45 B7e：本回合所选自定义 agent（缺省 = eureka；首发即随 POST body 携带）。 */
  agent?: string
  /** 思考档位（2026-12-10，reasoning-level-control）：统一档位随 prompt body 下发；
   * 缺省 = 从未设置（不携带）；显式 `auto` 以字面 'auto' 下发（核重置残留档位）。 */
  reasoningLevel?: 'auto' | 'off' | 'low' | 'medium' | 'high' | 'max'
}

const agentSessionRenameLocks = new Set<string>()
const dbFacade = DbService.getInstance()

// F17 R5 / B4（2026-10-06）：M6 安全重投预算守卫——按 userMessageId 键（每回合恰一次），
// 防「重投 → 再次 absent → 再重投」递归（卡 A5 N=1 的渲染层硬保险；新 user 消息自动获得新预算）。
const f17RequeueGuard = new Set<string>()

// F17 R5 / XR6 专案修复（2026-10-07）：重投代际表——同一 userMessageId 每次重入递增，
// 旧代尝试的流帧被 withSupersedeGate 丢弃（单写者；防双流双写重复块）。
const f17StreamGeneration = new Map<string, number>()

const findExistingAgentSessionContext = (
  state: RootState,
  topicId: string,
  assistantId: string
): AgentSessionContext | undefined => {
  if (!isAgentSessionTopicId(topicId)) {
    return undefined
  }

  const sessionId = extractAgentSessionIdFromTopicId(topicId)
  if (!sessionId) {
    return undefined
  }

  const messageIds = state.messages.messageIdsByTopic[topicId]
  let existingAgentSessionId: string | undefined

  if (messageIds?.length) {
    for (let index = messageIds.length - 1; index >= 0; index -= 1) {
      const messageId = messageIds[index]
      const message = state.messages.entities[messageId]
      const candidate = message?.agentSessionId?.trim()

      if (!candidate) {
        continue
      }

      if (message.assistantId !== assistantId) {
        continue
      }

      existingAgentSessionId = candidate
      break
    }
  }

  return {
    agentId: assistantId,
    sessionId,
    agentSessionId: existingAgentSessionId
  }
}

// E60（F14d/SB8·L3）：委托统一寻址解析——优先运行时实际口（actualPort），缺席回退持久化期望口。
const buildAgentBaseURL = (apiServer: ApiServerConfig, actualPort?: number | null) =>
  resolveAgentBaseURL(apiServer, actualPort)

export const renameAgentSessionIfNeeded = async (
  agentSession: AgentSessionContext,
  topicId: string,
  getState: () => RootState,
  options: { force?: boolean; onDegradeUserToast?: boolean } = {}
): Promise<void> => {
  const lockId = `${agentSession.agentId}:${agentSession.sessionId}`
  if (agentSessionRenameLocks.has(lockId)) {
    return
  }

  try {
    const state = getState()
    const apiServer = state.settings.apiServer
    if (!apiServer?.apiKey) {
      return
    }

    if (!options.force && !state.settings.enableTopicNaming) {
      return
    }

    const baseURL = buildAgentBaseURL(apiServer, state.runtime.apiServerActualPort)
    const client = new AgentApiClient({
      baseURL,
      headers: {
        Authorization: `Bearer ${apiServer.apiKey}`
      }
    })

    agentSessionRenameLocks.add(lockId)

    let session: GetAgentSessionResponse
    try {
      session = await client.getSession(agentSession.agentId, agentSession.sessionId)
    } catch (error) {
      logger.warn('Failed to fetch agent session for rename', error as Error)
      return
    }

    const currentName = (session.name ?? '').trim()

    // 命名稳定门（2026-12-10 人类裁决；变更档 20261210_模块0_会话命名稳定与首轮命名.md）：
    // 自动路径**只在「尚未命名（占位名）」时尝试命名**；一旦命名（系统自动 / 人类手工编辑 /
    // 人类手工「生成话题名」）即永久冻结，此后任何自动路径都不得再次自动改名。
    // `options.force`（SessionItem 手动「生成话题名」）绕过此门，保留人工能力。
    // 先判此门再拉消息：已命名会话每轮不再白拉 fetchMessages。
    // 门语义提取为 `shouldAttemptAutoRename`（2026-12-10 GN-004 回修，纯函数可测）：
    // `force`（SessionItem 手动「生成话题名」）→ true；否则仅占位名 → true。
    if (!shouldAttemptAutoRename(currentName, { force: options.force, defaultNames: ['eureka'] })) {
      return
    }

    const { messages, blocks } = await dbFacade.fetchMessages(topicId, true)
    if (!messages.length) {
      return
    }

    // F-04 G2：合法名直接采用；非法名带纠正提示重试；仅通讯不可用/重试耗尽才降级
    // （降级必登记，不静默）。
    // 缺陷 C1 修复（2026-12-09，第二轮）：降级兜底必须来自**该会话自身消息内容**，
    // 不得用 agentSession.agentId（旧行为产出 `agent_179624: 子任务 1` = 用户抱怨的
    // 「agent 编号」）。messages/blocks 已由 fetchMessages 取得；内容缺失/非法 → 空串，
    // 由下文 `!summaryText` 早退「保持原名」，不写无意义名（也因此天然幂等，不再累积
    // 「子任务」）。
    // 首轮问答命名（2026-12-10）：命名输入改用 `selectNamingContext(messages)`（首条 user +
    // 其后首条 assistant），不再把「最后 5 条消息」整段交给模型。
    const contentFallback = deriveContentSessionName(messages, blocks)
    const outcome = await resolveValidatedSessionName({
      call: (promptSuffix) => fetchMessagesSummary({ messages: selectNamingContext(messages), promptSuffix }),
      fallback: () => contentFallback,
      onDegrade: (info) => {
        logger.warn('agent session naming degraded', info)
        // 手动入口（force）才给用户可见反馈；自动路径只登记不刷屏。
        if (options.onDegradeUserToast) {
          window.toast?.error(`${t('message.error.fetchTopicName')}: ${info.reason}`)
        }
      }
    })
    const summaryText = outcome.name.trim()
    if (!summaryText || currentName === summaryText) {
      return
    }

    let updatedSession: GetAgentSessionResponse
    try {
      updatedSession = await client.updateSession(agentSession.agentId, {
        id: agentSession.sessionId,
        name: summaryText
      })
    } catch (error) {
      logger.warn('Failed to update agent session name', error as Error)
      return
    }

    const paths = client.getSessionPaths(agentSession.agentId)

    try {
      await mutate(paths.withId(agentSession.sessionId), updatedSession, {
        revalidate: false
      })

      // 缺陷 C2 修复（2026-12-09，第二轮）：agents 页左栏列表数据源是 useSessions →
      // useSWRInfinite，其缓存键是数组 [paths.base, pageIndex, pageSize, workspaceKey]；
      // 旧代码按字符串 key `paths.base` 调 mutate 命中不到该数组键 → 列表不刷新。
      // 这里用 SWR 全局 mutate 的「键过滤函数」匹配数组键首元素，并按页更新 data 内同名行。
      await mutate<any>(
        (key) => Array.isArray(key) && key[0] === paths.base,
        (currentData: any) => {
          if (!Array.isArray(currentData)) return currentData
          return currentData.map((page: any) => {
            if (!page || !Array.isArray(page.data)) return page
            return {
              ...page,
              data: (page.data as AgentSessionEntity[]).map((sessionItem) =>
                sessionItem.id === updatedSession.id
                  ? ({ ...sessionItem, name: updatedSession.name } as AgentSessionEntity)
                  : sessionItem
              )
            }
          })
        },
        {
          revalidate: false
        }
      )
    } catch (error) {
      logger.warn('Failed to update agent session cache after rename', error as Error)
    }
  } catch (error) {
    logger.warn('Unexpected error during agent session rename', error as Error)
  } finally {
    agentSessionRenameLocks.delete(lockId)
  }
}

const createSSEReadableStream = (
  source: ReadableStream<Uint8Array>,
  signal: AbortSignal
): ReadableStream<TextStreamPart<Record<string, any>>> => {
  return new ReadableStream<TextStreamPart<Record<string, any>>>({
    start(controller) {
      const reader = source.getReader()
      const decoder = new TextDecoder()
      let buffer = ''

      const cancelReader = (reason?: any) => reader.cancel(reason).catch(() => {})

      const abortHandler = () => {
        void cancelReader(signal.reason ?? 'aborted')
        controller.error(new DOMException('Aborted', 'AbortError'))
      }

      if (signal.aborted) {
        abortHandler()
        return
      }

      signal.addEventListener('abort', abortHandler, { once: true })

      const emitEvent = (eventString: string): boolean => {
        const lines = eventString.split(/\r?\n/)
        let dataPayload = ''
        for (const line of lines) {
          if (line.startsWith('data:')) {
            dataPayload += line.slice(5).trimStart()
          }
        }

        if (!dataPayload) {
          return false
        }

        if (dataPayload === '[DONE]') {
          signal.removeEventListener('abort', abortHandler)
          void cancelReader()
          controller.close()
          return true
        }

        try {
          const parsed = JSON.parse(dataPayload) as TextStreamPart<Record<string, any>>
          controller.enqueue(parsed)
        } catch (error) {
          logger.warn('Failed to parse agent SSE chunk', { dataPayload })
        }
        return false
      }

      const pump = async () => {
        try {
          while (true) {
            const { value, done } = await reader.read()
            if (done) break
            buffer += decoder.decode(value, { stream: true })

            let separatorIndex = buffer.indexOf('\n\n')
            while (separatorIndex !== -1) {
              const rawEvent = buffer.slice(0, separatorIndex).trim()
              buffer = buffer.slice(separatorIndex + 2)
              if (rawEvent) {
                const shouldStop = emitEvent(rawEvent)
                if (shouldStop) {
                  return
                }
              }
              separatorIndex = buffer.indexOf('\n\n')
            }
          }

          buffer += decoder.decode()
          if (buffer.trim()) {
            emitEvent(buffer.trim())
          }
          signal.removeEventListener('abort', abortHandler)
          controller.close()
        } catch (error) {
          signal.removeEventListener('abort', abortHandler)
          controller.error(error)
        }
      }

      pump().catch((error) => {
        signal.removeEventListener('abort', abortHandler)
        controller.error(error)
      })
    },
    cancel(reason) {
      return source.cancel(reason).catch(() => {})
    }
  })
}

/**
 * Wraps a parsed stream with abort-signal lifecycle handling.
 * In the normal chat pipeline the AI SDK runtime converts abort signals into
 * `{ type: 'abort' }` stream parts. The agent pipeline bypasses the AI SDK
 * runtime, so this middleware fills that gap — keeping the SSE parser
 * (transport) and the chunk adapter (protocol) free of lifecycle concerns.
 */
const withAbortStreamPart = (
  source: ReadableStream<TextStreamPart<Record<string, any>>>,
  signal: AbortSignal
): ReadableStream<TextStreamPart<Record<string, any>>> => {
  const reader = source.getReader()

  return new ReadableStream<TextStreamPart<Record<string, any>>>({
    async pull(controller) {
      try {
        const { value, done } = await reader.read()
        if (done) {
          controller.close()
          return
        }
        controller.enqueue(value)
      } catch (error) {
        // When the source errors due to abort, emit the abort stream part
        // so downstream consumers (AiSdkToChunkAdapter) can fire onError.
        if (signal.aborted) {
          try {
            controller.enqueue({ type: 'abort' } as TextStreamPart<Record<string, any>>)
          } catch {
            // Controller may already be closed
          }
          controller.close()
        } else {
          controller.error(error)
        }
      }
    },
    cancel(reason) {
      return reader.cancel(reason)
    }
  })
}

const createAgentMessageStream = async (
  apiServer: ApiServerConfig,
  actualPort: number | null | undefined,
  agentSession: AgentSessionContext,
  content: string,
  signal: AbortSignal
): Promise<ReadableStream<TextStreamPart<Record<string, any>>>> => {
  if (!apiServer.enabled) {
    promptSubmitProbe.noteFailed('api_disabled', Date.now()) // f13 E31：类别点（服务面禁用）
    throw new Error('Agent API server is disabled')
  }

  const baseURL = buildAgentBaseURL(apiServer, actualPort)
  const url = `${baseURL}/v1/agents/${agentSession.agentId}/sessions/${agentSession.sessionId}/messages`

  const response = await fetch(url, {
    method: 'POST',
    headers: {
      Authorization: `Bearer ${apiServer.apiKey}`,
      'Content-Type': 'application/json',
      Accept: 'text/event-stream',
      'Cache-Control': 'no-cache'
    },
    body: JSON.stringify({
      content,
      ...(agentSession.effort ? { effort: agentSession.effort } : {}),
      ...(agentSession.thinking ? { thinking: agentSession.thinking } : {}),
      // f45 B7e：本回合所选自定义 agent（缺省不携带 = 主进程回退 eureka，旧行为）。
      ...(agentSession.agent ? { agent: agentSession.agent } : {}),
      // 思考档位（2026-12-10）：统一档位随 body 下发；缺省不携带。
      ...(agentSession.reasoningLevel ? { reasoningLevel: agentSession.reasoningLevel } : {})
    }),
    signal
  })

  if (!response.ok) {
    // f13 E31：内核拒绝类别点（保留 status 数字归因价值；#9——响应体不入观测面）
    promptSubmitProbe.noteFailed(`http_${response.status}`, Date.now())
    const errorText = await response.text().catch(() => '')
    throw new Error(errorText || `Failed to stream agent message: ${response.status}`)
  }

  if (!response.body) {
    promptSubmitProbe.noteFailed('no_body', Date.now()) // f13 E31：2xx 无 body
    throw new Error('Agent message stream has no body')
  }

  const sseStream = createSSEReadableStream(response.body, signal)
  promptSubmitProbe.noteAccepted(Date.now()) // f13 E31：POST 2xx+body = 内核已接受（SSE 流建立）
  return withAbortStreamPart(sseStream, signal)
}

/**
 * f13 E31：fetchAndProcessAgentResponseImpl catch 兜底归类（网络层异常/中止/流早期错误）。
 * probe 内部守卫：已 accepted 后的流中段错误不回写提交结果（「提交成功但流静默」与「提交被拒」可分）。
 */
const classifyStreamError = (error: unknown): string => {
  const name = (error as { name?: string } | null)?.name ?? ''
  const text = error instanceof Error ? `${error.name} ${error.message}` : String(error)
  if (name === 'AbortError' || /abort/i.test(text)) return 'aborted'
  if (name === 'TypeError' || /fetch|network|ECONN|ENOTFOUND|ECONNREFUSED/i.test(text)) return 'network'
  return 'stream_error'
}
// TODO: 后续可以将db操作移到Listener Middleware中
// export const saveMessageAndBlocksToDB = async (message: Message, blocks: MessageBlock[], messageIndex: number = -1) => {
//   return saveMessageAndBlocksToDBV2(message.topicId, message, blocks, messageIndex)
// }

const updateExistingMessageAndBlocksInDB = async (
  updatedMessage: Partial<Message> & Pick<Message, 'id' | 'topicId'>,
  updatedBlocks: MessageBlock[]
) => {
  try {
    // Always update blocks if provided
    if (updatedBlocks.length > 0) {
      await updateBlocks(updatedBlocks)
    }

    // Check if there are message properties to update beyond id and topicId
    const messageKeysToUpdate = Object.keys(updatedMessage).filter((key) => key !== 'id' && key !== 'topicId')

    if (messageKeysToUpdate.length > 0) {
      const messageUpdatesPayload = messageKeysToUpdate.reduce<Partial<Message>>((acc, key) => {
        acc[key] = updatedMessage[key]
        return acc
      }, {})

      await updateMessage(updatedMessage.topicId, updatedMessage.id, messageUpdatesPayload)

      store.dispatch(updateTopicUpdatedAt({ topicId: updatedMessage.topicId }))
    }
  } catch (error) {
    logger.error(`[updateExistingMsg] Failed to update message ${updatedMessage.id}:`, error as Error)
  }
}

/**
 * 消息块节流器。
 * 每个消息块有独立节流器，并发更新时不会互相影响
 */
const blockUpdateThrottlers = new LRUCache<string, ReturnType<typeof throttle>>({
  max: 100,
  ttl: 1000 * 60 * 5,
  updateAgeOnGet: true,
  dispose: (throttler, id) => {
    throttler.cancel()
    pendingBlockUpdates.delete(id) // F17 R6 / B：LRU 逐出时清帧内载荷（防陈旧提交）
    blockUpdateMountedBlocks.delete(id) // F17 R6-B2-P1：T-R1 表随 LRU 逐出复位
    fastLane.clear(id) // F17 R6-B2-P2：显示道本块清扫对齐（P1 遗留⑤）
    const rafId = blockUpdateRafs.get(id)
    if (rafId) {
      cancelAnimationFrame(rafId)
      blockUpdateRafs.delete(id)
    }
  }
})

/**
 * 消息块 RAF 缓存。
 * 用于管理 RAF 请求创建和取消。
 */
const blockUpdateRafs = new LRUCache<string, number>({
  max: 100,
  ttl: 1000 * 60 * 5,
  updateAgeOnGet: true,
  dispose: (rafId) => {
    cancelAnimationFrame(rafId)
  }
})

/**
 * 获取或创建消息块专用的节流函数。
 */
const getBlockThrottler = (id: string) => {
  if (!blockUpdateThrottlers.has(id)) {
    const throttler = throttle(async (blockUpdate: any) => {
      commitBlockUpdateToStore(id, blockUpdate)
      await updateSingleBlock(id, blockUpdate)
    }, 150)

    blockUpdateThrottlers.set(id, throttler)
  }

  return blockUpdateThrottlers.get(id)!
}

/**
 * F17 R4 / K-c·F2（2026-10-06）：delta 计数强制可见提交。
 *
 * 缺陷（U-1 live 实证，`test_reports/f17_u1/*`）：150ms 时间节流在突发到达率下把
 * 过程抹平——68 deltas/423ms（160.6/s）到达渲染层 ⇒ `updateOneBlock` 派发 2 ⇒
 * 送显帧 3（frames_per_delta=0.044，离线极值 0.02）；用户侧观感 = 流式过程
 * 「一次性蹦出来」。
 *
 * 修复：周期保底（150ms 节流，含 DB 写）不变；**另**每累计 ≥5 次节流调用
 * （≈5 段 delta）强制一次 store 可见提交（rAF 合并在同一帧内），覆盖 160/s 突发
 * ⇒ 目标 frames_per_delta ≥0.2 量级。强制提交**不叠加 DB 写**（持久化仍由 150ms
 * 节拍承担——保持轻活；SP4 长任务回归实测口径留 Batch C）。运行时消融开关 =
 * `featureFlag.deltaForceCommit='off'`。
 */
const F2_FORCE_COMMIT_DELTAS = 5
const blockUpdateDeltaCounters = new Map<string, number>()

// F17 R6-B2-P1（T-R1，2026-10-07）：首内容帧 mount 提交已触发表（每块一次；随块清理复位）。
const blockUpdateMountedBlocks = new Set<string>()

// F17 R6 / B（2026-10-07）：帧内待提交载荷表（合并语义——见 commitBlockUpdateToStore）。
// key = blockId，value = 最新 blockUpdate（accumulate=true ⇒ 每次携带全量内容，latest-wins 无损）。
const pendingBlockUpdates = new Map<string, any>()

/**
 * 立即可见提交（帧对齐合并语义）。
 *
 * F17 R6 / B 修（H2 主嫌锚 `20261006_模块0_F17R4超时收敛与帧预算哨兵.md` 实证后修正）：
 * 原实现 cancel+reschedule——单宏任务内 N/5 次 F2 强制提交相互取消，最终仅 1 次
 * dispatch（uob=2 实证塌缩）。改为**合并**：帧内多次到达只更新待提交载荷（latest-wins），
 * 由**最早排程**的 rAF 一次提交 ⇒ 每帧至多 1 次可见提交（=渲染预算），且跨帧提交
 * 不再互相抵消（与 R6/A 分帧揭示组合后每批一帧一提交 ⇒ 可见提交数 ≈ ceil(N/5)）。
 */
const commitBlockUpdateToStore = (id: string, blockUpdate: any) => {
  const existingRAF = blockUpdateRafs.get(id)
  if (existingRAF) {
    // 帧内合并：已排程的 rAF 保持原排程（不取消不重排），载荷 latest-wins
    pendingBlockUpdates.set(id, blockUpdate)
    return
  }
  pendingBlockUpdates.set(id, blockUpdate)
  const rafId = requestAnimationFrame(() => {
    blockUpdateRafs.delete(id)
    const payload = pendingBlockUpdates.get(id)
    pendingBlockUpdates.delete(id)
    if (payload !== undefined) {
      store.dispatch(updateOneBlock({ id, changes: payload }))
    }
  })
  blockUpdateRafs.set(id, rafId)
}

/**
 * 更新单个消息块（F2 改造入口：周期保底 + delta 计数强制提交双通道）。
 */
export const throttledBlockUpdate = (id: string, blockUpdate: any) => {
  const throttler = getBlockThrottler(id)
  // 周期保底（150ms 时间节流；含 DB 持久化）
  throttler(blockUpdate)
  // F17 R6-B2-P1（T-R1，2026-10-07）：首内容帧 mount 提交——显示道直写要求目标块已在
  // DOM（消息可见性以 store 非空内容为准）；主文本块首个节流调用立即提交一次
  // （不叠加 DB 写；epoch = 块 id，随块收口/清理复位；flag off ⇒ 恒等旁路）。
  if (isFastLaneEnabled() && !blockUpdateMountedBlocks.has(id)) {
    blockUpdateMountedBlocks.add(id)
    if (store.getState().messageBlocks.entities[id]?.type === MessageBlockType.MAIN_TEXT) {
      commitBlockUpdateToStore(id, blockUpdate)
    }
  }
  // F2：delta 计数强制提交——只加可见性，不加 DB 写（轻活边界）
  if (!isDeltaForceCommitEnabled()) return
  const count = (blockUpdateDeltaCounters.get(id) ?? 0) + 1
  if (count >= F2_FORCE_COMMIT_DELTAS) {
    blockUpdateDeltaCounters.set(id, 0)
    commitBlockUpdateToStore(id, blockUpdate)
  } else {
    blockUpdateDeltaCounters.set(id, count)
  }
}

/**
 * 取消单个块的节流更新，移除节流器和 RAF。
 */
export const cancelThrottledBlockUpdate = (id: string) => {
  blockUpdateDeltaCounters.delete(id) // F2：计数器随块收口/清理复位（防无界增长）
  pendingBlockUpdates.delete(id) // F17 R6 / B：帧内待提交载荷随块清理（防陈旧提交）
  blockUpdateMountedBlocks.delete(id) // F17 R6-B2-P1：T-R1 表随块收口复位
  fastLane.clear(id) // F17 R6-B2-P2：显示道本块清扫（块收口/类型切换 ⇒ 显示道条目失效）

  const rafId = blockUpdateRafs.get(id)
  if (rafId) {
    cancelAnimationFrame(rafId)
    blockUpdateRafs.delete(id)
  }

  const throttler = blockUpdateThrottlers.get(id)
  if (throttler) {
    throttler.cancel()
    blockUpdateThrottlers.delete(id)
  }
}

/**
 * 批量清理多个消息块。
 */
export const cleanupMultipleBlocks = (dispatch: AppDispatch, blockIds: string[]) => {
  blockIds.forEach((id) => {
    cancelThrottledBlockUpdate(id)
  })

  const getBlocksFiles = async (blockIds: string[]) => {
    const blocks = await db.message_blocks.where('id').anyOf(blockIds).toArray()
    const files = blocks
      .filter((block) => block.type === MessageBlockType.FILE || block.type === MessageBlockType.IMAGE)
      .map((block) => block.file)
      .filter((file): file is FileMetadata => file !== undefined)
    return isEmpty(files) ? [] : files
  }

  const cleanupFiles = async (files: FileMetadata[]) => {
    await Promise.all(files.map((file) => FileManager.deleteFile(file.id, false)))
  }

  void getBlocksFiles(blockIds).then(cleanupFiles)

  if (blockIds.length > 0) {
    dispatch(removeManyBlocks(blockIds))
  }
}

/**
 * F21 R14 案5 第4件（2026-10-11）：TurnConvergenceError 错误块清理（SSE / 频道双路径共用）。
 *
 * 背景（对齐 R12 案2(c)，本批扩展至 SSE 路径）：fallback 收敛（已落「中断」结算）后
 * **迟到终态**到达 ⇒ 消息翻 success，而收敛错误块仍留驻消息块目录（人类可见「成功消息
 * 下挂中断错误卡」错位；快照重载后以孤儿态残留）。清理判据 = 消息块中
 * `type=error ∧ error.name='TurnConvergenceError'`（覆盖 D_* 与 recovery-exhausted
 * 两源；其余错误块一律不动），出目录 + 出块表 + best-effort 落库（失败不反噬终态）。
 */
const removeTurnConvergenceErrorBlocks = (
  dispatch: AppDispatch,
  getState: () => RootState,
  topicId: string,
  messageId: string
): void => {
  try {
    const msg = getState().messages.entities[messageId]
    if (!msg || !Array.isArray(msg.blocks) || msg.blocks.length === 0) return
    const blockEntities = getState().messageBlocks.entities
    const convergenceErrorIds: string[] = []
    const keptBlocks: string[] = []
    for (const blockId of msg.blocks) {
      const block = blockEntities[blockId] as { type?: string; error?: { name?: string } } | undefined
      if (block?.type === MessageBlockType.ERROR && block.error?.name === 'TurnConvergenceError') {
        convergenceErrorIds.push(blockId)
      } else {
        keptBlocks.push(blockId)
      }
    }
    if (convergenceErrorIds.length === 0) return
    dispatch(newMessagesActions.updateMessage({ topicId, messageId, updates: { blocks: keptBlocks } }))
    // error 块无文件腿——直接出表（cleanupMultipleBlocks 的文件侧对 error 块无涉；
    // 避免其 Dexie 文件查询腿在本清理路径引入跨环境依赖）。
    dispatch(removeManyBlocks(convergenceErrorIds))
    for (const blockId of convergenceErrorIds) cancelThrottledBlockUpdate(blockId)
    void dbService.deleteBlocks(convergenceErrorIds).catch((err) => {
      logger.warn('R14 案5: delete convergence error blocks from DB failed (non-fatal)', { error: String(err) })
    })
    void saveUpdatesToDB(messageId, topicId, { blocks: keptBlocks }, []).catch((err) => {
      logger.warn('R14 案5: persist message after convergence error cleanup failed (non-fatal)', {
        error: String(err)
      })
    })
    logger.info('R14 案5: convergence error blocks cleaned after late terminal', {
      topicId,
      messageId,
      removed: convergenceErrorIds.length
    })
  } catch (error) {
    logger.warn('R14 案5: convergence error cleanup failed (non-fatal)', { error: String(error) })
  }
}

// 新增: 通用的、非节流的函数，用于保存消息和块的更新到数据库
const saveUpdatesToDB = async (
  messageId: string,
  topicId: string,
  messageUpdates: Partial<Message>, // 需要更新的消息字段
  blocksToUpdate: MessageBlock[] // 需要更新/创建的块
) => {
  try {
    const messageDataToSave: Partial<Message> & Pick<Message, 'id' | 'topicId'> = {
      id: messageId,
      topicId,
      ...messageUpdates
    }
    await updateExistingMessageAndBlocksInDB(messageDataToSave, blocksToUpdate)
  } catch (error) {
    logger.error(`[DB Save Updates] Failed for message ${messageId}:`, error as Error)
  }
}

// 新增: 辅助函数，用于获取并保存单个更新后的 Block 到数据库
const saveUpdatedBlockToDB = async (
  blockId: string | null,
  messageId: string,
  topicId: string,
  getState: () => RootState
) => {
  if (!blockId) {
    logger.warn('[DB Save Single Block] Received null/undefined blockId. Skipping save.')
    return
  }
  const state = getState()
  const blockToSave = state.messageBlocks.entities[blockId]
  if (blockToSave) {
    await saveUpdatesToDB(messageId, topicId, {}, [blockToSave]) // Pass messageId, topicId, empty message updates, and the block
  } else {
    logger.warn(`[DB Save Single Block] Block ${blockId} not found in state. Cannot save.`)
  }
}

interface AgentStreamParams {
  topicId: string
  assistant: Assistant
  assistantMessage: Message
  agentSession: AgentSessionContext
  userMessageId: string
  /**
   * F21 R10 W9（2026-10-08）：发送内容快照（sendMessage thunk 从 `userMessageBlocks`
   * 提取的 MAIN_TEXT 拼接）——store 回合内回读落空（实体/块状态异常）时的回退源。
   * 缺省（旧调用面）时行为不变。变更档：20261008_模块0_全新实例agent模型与发送400修复.md。
   */
  userContentFallback?: string
}

/**
 * F21 R10 W9：从发送方持有的块数组提取 MAIN_TEXT 内容——与 `upsertManyBlocks` 进 store
 * 的是同一数组（权威快照），供发送管线在 store 回读落空时回退，防 fail-open 空提交。
 */
const collectMainTextContent = (blocks: MessageBlock[]): string =>
  blocks
    .filter((block) => block.type === MessageBlockType.MAIN_TEXT)
    .map((block) => (block as MainTextMessageBlock).content)
    .join('\n\n')

/**
 * T9-B.5c E6 直驱路径身份观测层（变更档 20260927_模块0_E6直驱路径身份接线.md）：
 * pull-based 包装——每个 chunk 在交付 adapter 消费前先经 observeChunkIdentity
 * （与 bus 路径 setupChannelStream.pushChunk 同一观测语义：raw message.updated 喂
 * roleRegistry/rekey，text/tool 身份帧喂 part 身份 FIFO；'drop' = user 回声不开
 * assistant 块）。adapter.readFullStream 逐 chunk 串行消费 ⇒ observe(N) 先于
 * callbacks(N) 先于 observe(N+1)，FIFO 头不变量与 bus 路径同构成立（B.4 A-3b）。
 * fail-open：flag OFF / 身份缺席 / role 未知 → 'pass' 纯透传，行为恒等现状。
 */
export const withUpcIdentityObservation = (
  source: ReadableStream<TextStreamPart<Record<string, any>>>,
  blockManager: BlockManager
): ReadableStream<TextStreamPart<Record<string, any>>> => {
  const reader = source.getReader()
  return new ReadableStream<TextStreamPart<Record<string, any>>>({
    async pull(controller) {
      try {
        while (true) {
          const { value, done } = await reader.read()
          if (done) {
            controller.close()
            return
          }
          if (observeChunkIdentity(value, blockManager) === 'drop') continue
          controller.enqueue(value)
          return
        }
      } catch (error) {
        controller.error(error)
      }
    },
    cancel(reason) {
      return reader.cancel(reason).catch(() => {})
    }
  })
}

/**
 * F17 R5 / XR6 专案修复（2026-10-07）：重投代际门——同一 userMessageId 的重入（M6 安全
 * 重投）使旧尝试的流停止向适配器交付帧（单写者纪律；H3 重复渲染防线）。
 *
 * B6 live 实证（XR6 r4）：伪丢弃后的重投产生**两条并发 SSE**（attempt1 残流 + attempt2），
 * 主进程两条 subscribeTurn 监听器将同一回合事件双投 ⇒ 渲染层双适配器同写一条消息 ⇒
 * 重复文本块（reply 176 == 2×核记录 88；delta 同刻成对记录）。修法 = 代际递增后旧流
 * 的帧在适配器前被丢弃（哨兵仍观测，语义不变），新流独占写出。
 */
export const withSupersedeGate = (
  source: ReadableStream<TextStreamPart<Record<string, any>>>,
  isSuperseded: () => boolean
): ReadableStream<TextStreamPart<Record<string, any>>> => {
  const reader = source.getReader()
  return new ReadableStream<TextStreamPart<Record<string, any>>>({
    async pull(controller) {
      try {
        while (true) {
          const { value, done } = await reader.read()
          if (done) {
            controller.close()
            return
          }
          if (isSuperseded()) continue
          controller.enqueue(value)
          return
        }
      } catch (error) {
        controller.error(error)
      }
    },
    cancel(reason) {
      return reader.cancel(reason).catch(() => {})
    }
  })
}

const fetchAndProcessAgentResponseImpl = async (
  dispatch: AppDispatch,
  getState: () => RootState,
  { topicId, assistant, assistantMessage, agentSession, userMessageId, userContentFallback }: AgentStreamParams
) => {
  // F17 R5 / XR6 专案修复：重投代际（同一 userMessageId 重入递增；旧尝试帧由
  // withSupersedeGate 丢弃——单写者纪律，防双流双写重复块）。函数顶部同步递增，
  // 使旧尝试在重投发起的最近一次 pull 即静默。
  const streamGeneration = (f17StreamGeneration.get(userMessageId) ?? 0) + 1
  f17StreamGeneration.set(userMessageId, streamGeneration)
  const isSuperseded = (): boolean => f17StreamGeneration.get(userMessageId) !== streamGeneration
  let callbacks: StreamProcessorCallbacks = {}
  // F17 K-d：哨兵句柄提升到 try 外层（finally 里补记流结束——D_end 计时起点）
  let sentinel: TurnSentinelController | null = null
  // F17 R5（B2+B3）：恢复协调器键 = Cherry 会话 id（与视图订阅/守卫同键空间）
  const recoverySessionId = agentSession.sessionId
  // F17 R5 / B4：活动消息 id 解析器提升到 try 外层（finally 的「仍活动」判定需读；try 内
  // 于 blockManager 就绪后重绑为别名解析版本）——rekey 后经 BlockManager 别名解析。
  let resolveActiveId = (): string => assistantMessage.id
  try {
    // F2（2026-10-12，立项批）：在飞发送登记——置 loading 前登记（发送 finally 收口注销，
    // 含错误分支；守卫见登记即跳过清除——loading 清除权归本函数 finally 逃逸阀）。
    inflightSendTopics.add(topicId)
    dispatch(newMessagesActions.setTopicLoading({ topicId, loading: true }))

    const blockManager = new BlockManager({
      dispatch,
      getState,
      saveUpdatedBlockToDB,
      saveUpdatesToDB,
      assistantMsgId: assistantMessage.id,
      topicId,
      throttledBlockUpdate,
      cancelThrottledBlockUpdate
    })

    callbacks = createCallbacks({
      blockManager,
      dispatch,
      getState,
      topicId,
      assistantMsgId: assistantMessage.id,
      saveUpdatesToDB,
      assistant
    })

    // F17 K-d（2026-10-06）：回合超时收敛哨兵（路径1 = 直连 SSE 发送；D_ack/D_div/
    // D_self/D_end——判据与标定见 turnConvergenceSentinel.ts 头注）。收敛动作 =
    // 经既有 fail-loud 通道 callbacks.onError 结算「中断」终态（消息 ERROR + 错误块 +
    // 可重试入口由既有消息菜单承载；不谎报 success）；消息离开活动集/终态帧到达即收兵。
    // 注：消息 id 经 blockManager 别名解析（UPC rekey 后旧 id 失效——与 baseCallbacks
    // resolveMsgId 同纪律）。
    // F17 R5 / M2（B2+B3）：恢复协调器绑定——M1 连接态边沿（断/回）驱动的「立刻」
    // 恢复路径（A1），与下方哨兵前拦截共用同一 binding/pullResume（单飞）。
    resolveActiveId = (): string => blockManager.resolveMessageId(assistantMessage.id)
    const pullResume = buildPullResume({
      dispatch,
      getState,
      sessionId: recoverySessionId,
      topicId,
      resolveMessageId: resolveActiveId,
      kernelSessionId: () => resolveTurnKernelSessionId(getState, topicId, resolveActiveId())
    })
    // F17 R5 / B4：执行证据引用（M6 卡 A1）——绑定先注册、哨兵随后创建，经可变 ref 桥接；
    // 注册期读为 false（尚未收到任何证据）符合 A1「本轮从未收到执行证据」语义。
    const sentinelRef: { current: TurnSentinelController | null } = { current: null }
    // F21 R14 案5 第4件（2026-10-11）：SSE 路径收敛错误已发射标记（迟到终态清理护栏；
    // 对齐 R12 案2(c) 的 channelConvergenceErrorEmitted——SSE 路径此前未覆盖）。
    let sseConvergenceErrorEmitted = false
    const cleanupSseConvergenceErrors = (): void => {
      removeTurnConvergenceErrorBlocks(dispatch, getState, topicId, resolveActiveId())
    }
    if (isConnectionRecoveryEnabled()) {
      const binding: RecoveryBinding = {
        sessionId: recoverySessionId,
        kind: 'sse',
        turnStartedAt: Date.now(),
        isMessageActive: () => isActiveAssistantStatus(getState().messages.entities[resolveActiveId()]?.status),
        kernelSessionId: () => resolveTurnKernelSessionId(getState, topicId, resolveActiveId()),
        bridgeBaseUrl: () => getState().runtime?.bridgeBaseURL ?? null,
        pullResume,
        // F17 R5 / P1（2026-10-07）：本地答复文本读取（终态后内容补平缺口判据输入）
        localText: () => {
          const m = getState().messages.entities[resolveActiveId()]
          return m ? getMainTextContent(m) : ''
        },
        hadExecutionEvidence: () => sentinelRef.current?.hasExecutionEvidence ?? false,
        ensureKernelReady: async () => {
          await window.api.kernel.ensureReady()
        },
        requeue: async () => {
          // M6 安全重投（卡 A 已由协调器全条件保证：零痕迹/双探/人类未打断）。
          // 复用发送管线重发（不新建 user 消息；assistant 绑定既有消息）；每 userMessageId 恰一次。
          if (f17RequeueGuard.has(userMessageId)) return { ok: false, detail: 'requeue-already' }
          f17RequeueGuard.add(userMessageId)
          logger.info('F17 R5 safe requeue reusing send pipeline', { sessionId: recoverySessionId })
          void fetchAndProcessAgentResponseImpl(dispatch, getState, {
            topicId,
            assistant,
            assistantMessage,
            agentSession,
            userMessageId,
            // W9：重投透传同一内容快照（store 回读仍落空时回退）
            userContentFallback
          }).catch((error) => {
            logger.warn('F17 R5 requeue stream failed (non-fatal)', {
              sessionId: recoverySessionId,
              error: error instanceof Error ? error.message : String(error)
            })
          })
          return { ok: true }
        },
        onInterrupted: (info) => {
          const id = resolveActiveId()
          const cur = getState().messages.entities[id]
          if (!cur) return
          if (cur.status !== AssistantMessageStatus.PAUSED && !isActiveAssistantStatus(cur.status)) return
          dispatch(
            newMessagesActions.updateMessage({
              topicId,
              messageId: id,
              updates: {
                status: AssistantMessageStatus.INTERRUPTED,
                metadata: { ...(cur.metadata ?? {}), recovery: buildRecoveryMetadata(info) }
              }
            })
          )
        },
        onRecovered: () => {
          const id = resolveActiveId()
          const cur = getState().messages.entities[id]
          if (!cur || cur.status !== AssistantMessageStatus.INTERRUPTED) return
          dispatch(
            newMessagesActions.updateMessage({
              topicId,
              messageId: id,
              updates: { status: AssistantMessageStatus.PROCESSING, metadata: { ...(cur.metadata ?? {}), recovery: undefined } }
            })
          )
        },
        onStopped: () => {
          const id = resolveActiveId()
          const cur = getState().messages.entities[id]
          if (!cur || cur.status !== AssistantMessageStatus.INTERRUPTED) return
          dispatch(
            newMessagesActions.updateMessage({
              topicId,
              messageId: id,
              updates: { status: AssistantMessageStatus.PAUSED }
            })
          )
        },
        onExhausted: ({ attempts, reason }) => {
          // 终态防线归属：哨兵在役 ⇒ 仅留痕（R4 承载失败关闭，行为恒等）；哨兵禁用 ⇒ 显式收敛
          if (isTurnSentinelEnabled()) {
            logger.warn('F17 R5 recovery exhausted; terminal responsibility retained by R4 sentinel', {
              sessionId: recoverySessionId,
              attempts,
              reason
            })
            return
          }
          if (!isActiveAssistantStatus(getState().messages.entities[resolveActiveId()]?.status)) return
          void callbacks.onError?.(buildRecoveryExhaustedError(reason, attempts))
        }
      }
      connectionRecoveryCoordinator.register(binding)
    }
    const sentinelHandle = startTurnSentinel({
      isMessageActive: () => isActiveAssistantStatus(getState().messages.entities[resolveActiveId()]?.status),
      kernelSessionId: () => resolveTurnKernelSessionId(getState, topicId, resolveActiveId()),
      bridgeBaseUrl: () => getState().runtime?.bridgeBaseURL ?? null,
      onConverge: (reason) => {
        if (!isActiveAssistantStatus(getState().messages.entities[resolveActiveId()]?.status)) return
        const fallback = (): void => {
          // F21 R14 案5 第4件（2026-10-11）：收敛错误已发射标记（迟到终态清理护栏；
          // 对齐 R12 案2(c)——SSE 路径此前未覆盖，人类实例错误块在 success 后残留在场）。
          sseConvergenceErrorEmitted = true
          void callbacks.onError?.(buildTurnConvergedError(reason))
        }
        // F17 R5 / B3：先尝试 M4 断面续接（成功即 success）；失败/无证据再走 R4 收敛。
        // F21 R14 案5（2026-10-11）：busy 回报 ⇒ 不 fallback（核在跑，继续 processing；
        // 防「合法长静默（等待子代理）+ 探针 blip」误报「回合中断」）。
        if (!isConnectionRecoveryEnabled() || !connectionRecoveryCoordinator.hasBinding(recoverySessionId)) {
          fallback()
          return
        }
        void connectionRecoveryCoordinator
          .tryResumeOnSentinel(recoverySessionId)
          .then((outcome) => {
            if (outcome === 'resumed' || outcome === 'settled' || outcome === 'busy') return
            if (!isActiveAssistantStatus(getState().messages.entities[resolveActiveId()]?.status)) return
            fallback()
          })
          .catch(() => {
            if (!isActiveAssistantStatus(getState().messages.entities[resolveActiveId()]?.status)) return
            fallback()
          })
      }
    })
    sentinel = sentinelHandle
    // F17 R5 / B4：回填执行证据引用（M6 卡 A1 读点；sentinelHandle 可能为 null——flag off）
    sentinelRef.current = sentinelHandle

    const streamProcessorCallbacks = createStreamProcessor(callbacks)

    // Emit initial chunk to mirror assistant behaviour and ensure pending UI state
    streamProcessorCallbacks({ type: ChunkType.LLM_RESPONSE_CREATED })

    const state = getState()
    const userMessageEntity = state.messages.entities[userMessageId]
    const storeContent = userMessageEntity ? getMainTextContent(userMessageEntity) : ''
    // F21 R10 W9（2026-10-08）：内容解析 = store 回读优先（行为恒等）+ 发送快照回退 +
    // 空内容显式阻断。修前仅 store 回读且 fail-open 至空串——W3 实况（DOM 全文 107 字符
    // 而 POST body content 为空）即此路径静默提交空内容 → Cherry API 400 → 人类观感
    // 「点了半天不给反应」。快照来自 sendMessage thunk 持有的 userMessageBlocks（同批
    // upsert 进 store 的同一数组），与任何 store 状态异常解耦。
    const userContent = storeContent !== '' ? storeContent : (userContentFallback ?? '')
    if (userContent === '') {
      throw new Error(
        '[messageThunk] 用户消息内容为空（store 回读与发送快照均不可用）；已阻断空内容提交（防 400 静默失败）'
      )
    }

    const abortController = new AbortController()
    addAbortController(userMessageId, () => abortController.abort())

    const stream = await createAgentMessageStream(
      state.settings.apiServer,
      state.runtime.apiServerActualPort,
      agentSession,
      userContent,
      abortController.signal
    )

    // Store the previous session ID to detect /clear command
    let latestAgentSessionId = agentSession.agentSessionId || ''
    let sessionWasCleared = false

    const persistAgentSessionId = async (sessionId: string) => {
      if (!sessionId || sessionId === latestAgentSessionId) {
        return
      }

      // Only mark as cleared if there was a previous session ID (not initial assignment)
      sessionWasCleared = !!latestAgentSessionId

      latestAgentSessionId = sessionId
      agentSession.agentSessionId = sessionId

      logger.debug(`Agent session ID updated`, {
        topicId,
        assistantMessageId: assistantMessage.id,
        value: sessionId
      })

      try {
        const stateAfterUpdate = getState()
        const assistantInState = stateAfterUpdate.messages.entities[assistantMessage.id]
        const userInState = stateAfterUpdate.messages.entities[userMessageId]

        const persistTasks: Promise<void>[] = []

        if (assistantInState?.agentSessionId !== sessionId) {
          dispatch(
            newMessagesActions.updateMessage({
              topicId,
              messageId: assistantMessage.id,
              updates: { agentSessionId: sessionId }
            })
          )
          persistTasks.push(saveUpdatesToDB(assistantMessage.id, topicId, { agentSessionId: sessionId }, []))
        }

        if (userInState && userInState.agentSessionId !== sessionId) {
          dispatch(
            newMessagesActions.updateMessage({
              topicId,
              messageId: userMessageId,
              updates: { agentSessionId: sessionId }
            })
          )
          persistTasks.push(saveUpdatesToDB(userMessageId, topicId, { agentSessionId: sessionId }, []))
        }

        if (persistTasks.length > 0) {
          await Promise.all(persistTasks)
        }

        // Refresh session data to get updated slash_commands from backend
        // This happens after the SDK init message updates the session in the database
        const apiServer = stateAfterUpdate.settings.apiServer
        if (apiServer?.apiKey) {
          const baseURL = buildAgentBaseURL(apiServer, stateAfterUpdate.runtime.apiServerActualPort)
          const client = new AgentApiClient({
            baseURL,
            headers: {
              Authorization: `Bearer ${apiServer.apiKey}`
            }
          })
          const paths = client.getSessionPaths(agentSession.agentId)
          await mutate(paths.withId(agentSession.sessionId))
          logger.info('Refreshed session data after sessionId update', {
            agentId: agentSession.agentId,
            sessionId: agentSession.sessionId
          })
        }
      } catch (error) {
        logger.error('Failed to persist agent session ID during stream', error as Error)
      }
    }

    const adapter = new AiSdkToChunkAdapter(
      streamProcessorCallbacks,
      [],
      // accumulate=true：文本 delta 需在适配器内累加后整体下发。若为 false，
      // 每个 delta 单独覆盖块内容，最终只剩最后一个字符（如暗号只剩 "6"）。
      true,
      false,
      (sessionId) => {
        void persistAgentSessionId(sessionId)
      },
      () => sessionWasCleared // Provide getter for session cleared flag
    )

    await adapter.processStream({
      // T9-B.5c：直驱路径身份观测层——喂 roleRegistry/part 身份 FIFO（E6 交错开块
      // + rekey-on-bind + user 回声过滤），flag OFF/身份缺席纯透传（fail-open 恒等现状）
      // F17 K-d：哨兵旁路观测（chunk 计数 + terminal 收兵）叠加包裹（pull-based 同构）
      // F17 R5 / P1：终态帧回调 → 协调器「终态先行·内容补平」触发（缺省零副作用）
      // F17 R5 / XR6：代际门最外层——被重投超越的旧尝试不得向适配器交付帧（单写者）
      // F17 R6 / A：分帧揭示最内层——排队 delta 按预算跨帧交付（只改节拍不改序/内容；
      //              下游观测层看到的 chunk 序恒等）
      fullStream: withSupersedeGate(
        withSentinelObservation(
          withUpcIdentityObservation(withBurstReveal(stream), blockManager),
          sentinelHandle,
          (kind) => {
            connectionRecoveryCoordinator.notifyTerminalFrame(recoverySessionId, kind)
            // F21 R14 案5 第4件（2026-10-11）：迟到终态（finish）到达 ⇒ 清理收敛错误块
            // （对齐 R12 案2(c)；该路径此前未覆盖——防「消息已翻 success 而错误卡残留」）。
            if (kind === 'finish' && sseConvergenceErrorEmitted) cleanupSseConvergenceErrors()
          }
        ),
        isSuperseded
      ),
      text: Promise.resolve('')
    })

    if (latestAgentSessionId) {
      await persistAgentSessionId(latestAgentSessionId)
    }

    await renameAgentSessionIfNeeded(agentSession, topicId, getState)
  } catch (error: any) {
    logger.error('Error in fetchAndProcessAgentResponseImpl:', error)
    // f13 E31：兜底失败点（fetch 网络层/中止/流早期错误——probe 内部防 accepted 后回写）
    promptSubmitProbe.noteFailed(classifyStreamError(error), Date.now())
    try {
      callbacks.onError?.(error)
    } catch (callbackError) {
      logger.error('Error in agent onError callback:', callbackError as Error)
    }
  } finally {
    // 流已结束（无论正常/出错/取消），移除本 userMessageId 的 abort 注册，
    // 避免残留 fn 被后续同 key 的 abortCompletion 误触发。
    removeAbortController(userMessageId)
    // F2（2026-10-12，立项批）：在飞发送注销（finally 覆盖正常/错误/中止三分支；下方无条件
    // 清即「:1581 直发收口」逃逸阀——语义零触碰，先注销再清防守卫被残留登记永挡）。
    inflightSendTopics.delete(topicId)
    dispatch(newMessagesActions.setTopicLoading({ topicId, loading: false }))
    // F17 K-d：流收口记录（D_end 计时起点——静默关流且消息仍未收口 ⇒ 宽限后收敛）
    sentinel?.noteStreamFinished()
    // F17 R5（B4 调整，原 B3 为无条件解绑）：回合流收口时**仅当消息已离活动集（真终态）**
    // 才解绑恢复协调器；消息仍活动（含 interrupted/absent 恢复窗）时保留绑定，交协调器接管
    // （C12 安全重投观察窗；否则 absent 回合在 finally 即失去恢复能力）。哨兵仍独立承载终态。
    const stillActive = isActiveAssistantStatus(getState().messages.entities[resolveActiveId()]?.status)
    // 2026-12-08 叶 R：run 意图收口——**仅真终态**（assistant 已退出活动集）在此清；interrupted/absent
    // 恢复窗（stillActive=true）保留，交 `useTopicRunActive` 以「run 匹配终态 fact / authority
    // not-running」收回（不提前无条件清）。同 topic 发送经 topic queue 串行，旧代 finally 先于新代
    // send 置位执行，不会误清新回合意图。
    if (!stillActive) {
      clearRunIntent(topicId)
    }
    // F17 R5 / XR6：代际守卫——被重投超越的旧代不得 unregister 新代绑定（跨代生命周期隔离）
    const isCurrentGeneration = f17StreamGeneration.get(userMessageId) === streamGeneration
    if ((!isConnectionRecoveryEnabled() || !stillActive) && isCurrentGeneration) {
      connectionRecoveryCoordinator.unregister(recoverySessionId, 'turn-finally')
    }
    // F17 R5 / XR6：代际清理——仅当本代仍为最新时移除（被重投超越的旧代不得清除新代）
    if (f17StreamGeneration.get(userMessageId) === streamGeneration) {
      f17StreamGeneration.delete(userMessageId)
    }
  }
}

// Removed persistAgentExchange and createPersistedMessagePayload functions
// These are no longer needed since messages are saved immediately via appendMessage
// and updated during streaming via updateMessageAndBlocks

// --- Helper Function for Multi-Model Dispatch ---
// 多模型创建和发送请求的逻辑，用于用户消息多模型发送和重发
const dispatchMultiModelResponses = async (
  dispatch: AppDispatch,
  getState: () => RootState,
  topicId: string,
  triggeringMessage: Message, // userMessage or messageToResend
  assistant: Assistant,
  mentionedModels: Model[]
) => {
  const assistantMessageStubs: Message[] = []
  const tasksToQueue: { assistantConfig: Assistant; messageStub: Message }[] = []

  for (const mentionedModel of mentionedModels) {
    const assistantForThisMention = { ...assistant, model: mentionedModel }
    const assistantMessage = createAssistantMessage(assistant.id, topicId, {
      askId: triggeringMessage.id,
      model: mentionedModel,
      modelId: mentionedModel.id,
      traceId: triggeringMessage.traceId
    })
    dispatch(newMessagesActions.addMessage({ topicId, message: assistantMessage }))
    assistantMessageStubs.push(assistantMessage)
    tasksToQueue.push({
      assistantConfig: assistantForThisMention,
      messageStub: assistantMessage
    })
  }

  const topicFromDB = await db.topics.get(topicId)
  if (topicFromDB) {
    const currentTopicMessageIds = getState().messages.messageIdsByTopic[topicId] || []
    const currentEntities = getState().messages.entities
    const messagesToSaveInDB = currentTopicMessageIds.map((id) => currentEntities[id]).filter((m): m is Message => !!m)
    await db.topics.update(topicId, { messages: messagesToSaveInDB })
  } else {
    logger.error(`[dispatchMultiModelResponses] Topic ${topicId} not found in DB during multi-model save.`)
    throw new Error(`Topic ${topicId} not found in DB.`)
  }

  const queue = getTopicQueue(topicId)
  for (const task of tasksToQueue) {
    void queue.add(async () => {
      await fetchAndProcessAssistantResponseImpl(dispatch, getState, topicId, task.assistantConfig, task.messageStub)
    })
  }
}

// --- End Helper Function ---
// 发送和处理助手响应的实现函数，话题提示词在此拼接
const fetchAndProcessAssistantResponseImpl = async (
  dispatch: AppDispatch,
  getState: () => RootState,
  topicId: string,
  origAssistant: Assistant,
  assistantMessage: Message // Pass the prepared assistant message (new or reset)
) => {
  const topic = origAssistant.topics.find((t) => t.id === topicId)
  const assistant = topic?.prompt
    ? { ...origAssistant, prompt: `${origAssistant.prompt}\n${topic.prompt}` }
    : origAssistant
  const assistantMsgId = assistantMessage.id
  let callbacks: StreamProcessorCallbacks = {}
  try {
    dispatch(newMessagesActions.setTopicLoading({ topicId, loading: true }))

    // 创建 BlockManager 实例
    const blockManager = new BlockManager({
      dispatch,
      getState,
      saveUpdatedBlockToDB,
      saveUpdatesToDB,
      assistantMsgId,
      topicId,
      throttledBlockUpdate,
      cancelThrottledBlockUpdate
    })

    const allMessagesForTopic = selectMessagesForTopic(getState(), topicId)

    let messagesForContext: Message[] = []
    const userMessageId = assistantMessage.askId
    const userMessageIndex = allMessagesForTopic.findIndex((m) => m?.id === userMessageId)

    if (userMessageIndex === -1) {
      logger.error(
        `[fetchAndProcessAssistantResponseImpl] Triggering user message ${userMessageId} (askId of ${assistantMsgId}) not found. Falling back.`
      )
      const assistantMessageIndexFallback = allMessagesForTopic.findIndex((m) => m?.id === assistantMsgId)
      messagesForContext = (
        assistantMessageIndexFallback !== -1
          ? allMessagesForTopic.slice(0, assistantMessageIndexFallback)
          : allMessagesForTopic
      ).filter((m) => m && !m.status?.includes('ing'))
    } else {
      const contextSlice = allMessagesForTopic.slice(0, userMessageIndex + 1)
      messagesForContext = contextSlice.filter((m) => m && !m.status?.includes('ing'))
    }

    // Ensure at least the triggering user message is present to avoid empty payloads
    if ((!messagesForContext || messagesForContext.length === 0) && userMessageId) {
      const stateAfter = getState()
      const maybeUserMessage = stateAfter.messages.entities[userMessageId]
      if (maybeUserMessage) {
        messagesForContext = [maybeUserMessage]
      }
    }

    callbacks = createCallbacks({
      blockManager,
      dispatch,
      getState,
      topicId,
      assistantMsgId,
      saveUpdatesToDB,
      assistant
    })
    const streamProcessorCallbacks = createStreamProcessor(callbacks)

    const abortController = new AbortController()
    logger.silly('Add Abort Controller', { id: userMessageId })
    addAbortController(userMessageId!, () => abortController.abort())

    // Fetch agent allowed_tools for MCP auto-approval
    let allowedTools: string[] | undefined
    const activeAgentId = getState().runtime.chat.activeAgentId
    const apiServer = getState().settings.apiServer
    const apiServerActualPort = getState().runtime.apiServerActualPort
    if (activeAgentId && apiServer?.apiKey) {
      try {
        const baseURL = buildAgentBaseURL(apiServer, apiServerActualPort)
        const agentClient = new AgentApiClient({
          baseURL,
          headers: {
            Authorization: `Bearer ${apiServer.apiKey}`
          }
        })
        const agentData = await agentClient.getAgent(activeAgentId)
        allowedTools = agentData?.allowed_tools
      } catch {
        // Agent fetch failed — proceed without allowedTools
      }
    }

    await transformMessagesAndFetch(
      {
        messages: messagesForContext,
        assistant,
        topicId,
        allowedTools,
        blockManager,
        assistantMsgId,
        callbacks,
        options: {
          signal: abortController.signal,
          headers: defaultAppHeaders()
        }
      },
      streamProcessorCallbacks
    )
  } catch (error: any) {
    logger.error('Error in fetchAndProcessAssistantResponseImpl:', error)
    endSpan({
      topicId,
      error: error,
      modelName: assistant.model?.name
    })
    // 统一错误处理：确保 loading 状态被正确设置，避免队列任务卡住
    try {
      callbacks.onError?.(error)
    } catch (callbackError) {
      logger.error('Error in onError callback:', callbackError as Error)
    } finally {
      // 确保无论如何都设置 loading 为 false（onError 回调中已设置，这里是保险）
      dispatch(newMessagesActions.setTopicLoading({ topicId, loading: false }))
    }
  }
}

/**
 * 发送消息并处理助手回复
 * @param userMessage 已创建的用户消息
 * @param userMessageBlocks 用户消息关联的消息块
 * @param assistant 助手对象
 * @param topicId 主题ID
 */
export const sendMessage =
  (
    userMessage: Message,
    userMessageBlocks: MessageBlock[],
    assistant: Assistant,
    topicId: Topic['id'],
    agentSession?: AgentSessionContext
  ) =>
  async (dispatch: AppDispatch, getState: () => RootState) => {
    try {
      if (userMessage.blocks.length === 0) {
        logger.warn('sendMessage: No blocks in the provided message.')
        return
      }

      const stateBeforeSend = getState()
      let activeAgentSession = agentSession ?? findExistingAgentSessionContext(stateBeforeSend, topicId, assistant.id)
      if (activeAgentSession) {
        const derivedSession = findExistingAgentSessionContext(stateBeforeSend, topicId, assistant.id)
        if (derivedSession?.agentSessionId && derivedSession.agentSessionId !== activeAgentSession.agentSessionId) {
          activeAgentSession = {
            ...activeAgentSession,
            agentSessionId: derivedSession.agentSessionId
          }
        }
      }
      if (activeAgentSession?.agentSessionId && !userMessage.agentSessionId) {
        userMessage.agentSessionId = activeAgentSession.agentSessionId
      }

      await saveMessageAndBlocksToDB(topicId, userMessage, userMessageBlocks)
      dispatch(newMessagesActions.addMessage({ topicId, message: userMessage }))
      if (userMessageBlocks.length > 0) {
        dispatch(upsertManyBlocks(userMessageBlocks))
      }
      dispatch(updateTopicUpdatedAt({ topicId }))

      // F21 R10 W9：内容快照在发送点冻结（同一 userMessageBlocks 已 upsert 进 store）——
      // 供管线 store 回读落空时回退（防 fail-open 空提交 400；W3 实证路径）。
      const userContentFallback = collectMainTextContent(userMessageBlocks)

      const queue = getTopicQueue(topicId)

      if (activeAgentSession) {
        // 2026-12-08 叶 R（方案 §2.2 窗口 A）：真实 send 起始同步置 run 意图——**早于 assistant
        // materialize（下方 createAssistantMessage）与 abort 注册（fetchAndProcess 内 1526）**，
        // 故发送后 assistant 未 materialize / status 未 active 的窗口内 `runActive` 即为 true，
        // 停止键即时出现（症状③）。新回合 = 新 incarnation：先清旧 intent 再置新 intent。
        // 纪律：仅真实 send 走此处；历史快照（loadAgentSessionMessagesThunk）不置位。
        clearRunIntent(topicId)
        markRunIntent(topicId, { rootSessionId: activeAgentSession.sessionId, kind: 'send' })
        const assistantMessage = createAssistantMessage(assistant.id, topicId, {
          askId: userMessage.id,
          model: assistant.model,
          traceId: userMessage.traceId
        })
        if (activeAgentSession.agentSessionId && !assistantMessage.agentSessionId) {
          assistantMessage.agentSessionId = activeAgentSession.agentSessionId
        }
        await saveMessageAndBlocksToDB(topicId, assistantMessage, [])
        dispatch(newMessagesActions.addMessage({ topicId, message: assistantMessage }))

        void queue.add(async () => {
          await fetchAndProcessAgentResponseImpl(dispatch, getState, {
            topicId,
            assistant,
            assistantMessage,
            agentSession: activeAgentSession,
            userMessageId: userMessage.id,
            userContentFallback
          })
        })
      } else {
        const mentionedModels = userMessage.mentions

        if (mentionedModels && mentionedModels.length > 0) {
          await dispatchMultiModelResponses(dispatch, getState, topicId, userMessage, assistant, mentionedModels)
        } else {
          const assistantMessage = createAssistantMessage(assistant.id, topicId, {
            askId: userMessage.id,
            model: assistant.model,
            traceId: userMessage.traceId
          })
          await saveMessageAndBlocksToDB(topicId, assistantMessage, [])
          dispatch(
            newMessagesActions.addMessage({
              topicId,
              message: assistantMessage
            })
          )

          void queue.add(async () => {
            await fetchAndProcessAssistantResponseImpl(dispatch, getState, topicId, assistant, assistantMessage)
          })
        }
      }
    } catch (error) {
      logger.error('Error in sendMessage thunk:', error as Error)
    } finally {
      void finishTopicLoading(topicId)
    }
  }

/**
 * 2026-12-11 上下文小水杯：把 history 载入结果里的压缩纪元字段组装为 store 形态。
 * 无任何信号（seq/时间/已压缩标记）→ undefined（不写，保持旧行为）。
 */
function buildTopicCompactionState(
  result:
    | {
        lastCompactedSeq?: number
        lastCompactedAt?: number
        hasAppliedCompaction?: boolean
      }
    | undefined
): TopicCompactionState | undefined {
  if (!result) return undefined
  const seq =
    typeof result.lastCompactedSeq === 'number' && Number.isFinite(result.lastCompactedSeq)
      ? result.lastCompactedSeq
      : null
  const at =
    typeof result.lastCompactedAt === 'number' && Number.isFinite(result.lastCompactedAt)
      ? result.lastCompactedAt
      : null
  const hasApplied = result.hasAppliedCompaction === true || seq != null || at != null
  if (!hasApplied && seq == null && at == null) return undefined
  return { lastCompactedSeq: seq, lastCompactedAt: at, hasAppliedCompaction: hasApplied, updatedAt: Date.now() }
}

/**
 * Loads agent session messages from backend
 */
export const loadAgentSessionMessagesThunk =
  (sessionId: string) =>
  async (
    dispatch: AppDispatch,
    getState?: () => {
      messages: RootState['messages']
      messageBlocks?: { entities: Record<string, MessageBlock | undefined> }
    }
  ) => {
    const topicId = buildAgentSessionTopicId(sessionId)
    // F20 RT / D2（2026-10-12）：GetHistory 信封 running=true（Track M 契约）⇒ busy 回放——
    // 该次 finally 不得把刚置位的 loading 又立即清掉（以 busyEvidence 武装守卫，清降级由核态裁决）。
    let busyReplayArmed = false

    try {
      dispatch(newMessagesActions.setTopicLoading({ topicId, loading: true }))

      // F3（2026-09-05 治理子会话 GUI 不可见修复）：统一走 dbService.fetchMessages →
      // AgentMessageDataSource.fetchMessages，与 loadTopicMessagesThunk 非脏路径同构——
      // 除核历史快照外，还按策略 B 从 Dexie message_blocks 回填本地 SUBAGENT block
      // （合成事件，核历史无对应记录）。原裸 AgentMessage_GetHistory 路径缺失策略 B，
      // 脏回填时 messagesReceived REPLACE messageIdsByTopic 会把 live 合成 assistant
      // 消息（Cherry uuid 非 kernel id）连同其 SUBAGENT block 一起冲掉，block 成孤儿。
      const fetchResult = await dbService.fetchMessages(topicId)
      const { messages, blocks } = fetchResult
      // P2 投影鲁棒化（2026-12-10，INV-2）：快照权威投影版本（缺省 = legacy/P1 未落地 ⇒
      // 版本门降级不阻断，但 turnId/差集/非盲 REPLACE/失败三值仍生效）。
      const projectionSeq = (fetchResult as { projectionSeq?: number }).projectionSeq
      // 2026-12-11 上下文小水杯：核会话 id + 压缩纪元（additive；旧载荷缺省 → undefined）
      const kernelSessionId = (fetchResult as { kernelSessionId?: string }).kernelSessionId
      const compaction = buildTopicCompactionState(
        fetchResult as { lastCompactedSeq?: number; lastCompactedAt?: number; hasAppliedCompaction?: boolean }
      )
      // F20 RT / D2（2026-10-12）：信封 running 透传消费（AgentMessageDataSource additive
      // optional 字段；DbService 类型面不变、运行期值透传）——running=true ⇒ ① setTopicLoading(true)
      // ② 冻结 exchangeGuard 重验后 reset（与 mount 单发 syncKernelRunningStateThunk 幂等共存）。
      if ((fetchResult as { running?: boolean }).running === true) {
        busyReplayArmed = true
        dispatch(newMessagesActions.setTopicLoading({ topicId, loading: true }))
        if (exchangeGuard.isComplete(sessionId)) {
          exchangeGuard.reset(sessionId)
          logger.info('F20 RT D2: envelope busy replay re-armed loading + reset exchange guard', { sessionId })
        }
      }

      // Update Redux store（SR3，INV-3/INV-6）：快照块走**单一单调归约**，绝不盲覆盖——
      // 保守判据（在飞不被更旧内容覆盖 / 终态不回退 / 文本不被截断 / 只返回确需变更块）。
      if (blocks.length > 0) {
        const blockEntities = getState?.()?.messageBlocks?.entities ?? {}
        const { changed } = reduceBlocksMonotonic(blockEntities, blocks)
        if (changed.length > 0) {
          dispatch(upsertManyBlocks(changed))
        }
      }
      // F19 E4 / 4.2 空对空 no-op 保留（避免空键创建）——但「同签名跳过 REPLACE」已移除：
      // SR3 由幂等单归约器（引用复用）替代（INV-6/INV-8）。有 unavailable 标记 / 非空本地
      // ⇒ 必须仍应用（清标记自愈 / confirmed-empty 空收敛铁律不牺牲）。
      if (getState) {
        const st = getState().messages
        const currentIds = st.messageIdsByTopic[topicId]
        if (!st.historyStateByTopic[topicId] && messages.length === 0 && (!currentIds || currentIds.length === 0)) {
          logger.silly(`loadAgentSessionMessagesThunk: 幂等跳过 REPLACE（空对空 no-op）${sessionId}`)
          return
        }
      }
      // SR3（INV-3/INV-6）：回合进行中判定 → reducer 用 computeOptimisticTail 保留乐观尾段
      // （下沉自 optimisticTurnProtect 应用层启发式；不再在 thunk 内做应用层合并）。
      let turnActive = false
      if (getState) {
        const stTurn = getState().messages
        const idsTurn = stTurn.messageIdsByTopic[topicId] ?? []
        if (idsTurn.length > 0) {
          const msgsTurn = idsTurn.map((id) => stTurn.entities[id]).filter((m): m is Message => !!m)
          turnActive = isAgentTurnInProgress(msgsTurn, isRunIntentActive(topicId))
        }
      }
      // E3 止血（2026-09-27）：source 标记权威源——reducer 据此清除「历史暂不可用」标记。
      // P2/SR3：projectionSeq + turnActive 透传——reducer 单点做版本门 / 差集归约 / 乐观尾保留 / 水位前移。
      dispatch(
        newMessagesActions.messagesReceived({
          topicId,
          messages,
          source: 'history-snapshot',
          ...(projectionSeq !== undefined ? { projectionSeq } : {}),
          ...(turnActive ? { turnActive: true } : {}),
          ...(kernelSessionId ? { kernelSessionId } : {}),
          ...(compaction ? { compaction } : {})
        })
      )

      logger.silly(`Loaded ${messages.length} messages for agent session ${sessionId}`)
    } catch (error) {
      logger.error(`Failed to load agent session messages for ${sessionId}:`, error as Error)
      // E3 止血（2026-09-27，T9-B.2）：取数失败绝不 messagesReceived([])——REPLACE
      // 会把「取不到」误当「确认空」清空本地 live 消息（断点 B-6/B-7，E3 病灶）。
      // 改为只置 topic 级「历史暂不可用」显式标记，本地 messages/messageIdsByTopic 不动。
      // 变更档：.trae/documents/20260927_模块0_E3会话召回止血三值.md
      const reason = error instanceof HistoryUnavailableError ? error.reason : 'ipc-error'
      dispatch(newMessagesActions.markHistoryUnavailable({ topicId, reason }))
    } finally {
      // F20 RT / D3（2026-10-12）：无条件清 → 守卫清（核 busy 持有；busyEvidence = 本次
      // 信封 running=true 的直接核证词——活跃投影可能已被 wash 成终态，不能作持有判据）
      if (busyReplayArmed) {
        void guardedClearTopicLoading(topicId, { busyEvidence: true })
      } else {
        void guardedClearTopicLoading(topicId)
      }
    }
  }

// F20 RT / D2（2026-10-12）：mount 单发的 busy 回放消费在组件层内联实现
// （AgentSessionMessages.tsx mount sync effect——不经本模块命名导出，防扩组件测试
// 高密度 mock 面，§4.8 行为差异 1）；本模块承载信封 running 消费（上方
// loadAgentSessionMessagesThunk busyReplayArmed 分支）与 D3 清除守卫。

/**
 * Loads messages and their blocks for a specific topic from the database
 * and updates the Redux store.
 */
// export const loadTopicMessagesThunk =
//   (topicId: string, forceReload: boolean = false) =>
//   async (dispatch: AppDispatch, getState: () => RootState) => {
//     return loadTopicMessagesThunkV2(topicId, forceReload)(dispatch, getState)
//   }

/**
 * Thunk to delete a single message and its associated blocks.
 */
export const deleteSingleMessageThunk =
  (topicId: string, messageId: string) => async (dispatch: AppDispatch, getState: () => RootState) => {
    const currentState = getState()
    const messageToDelete = currentState.messages.entities[messageId]
    if (!messageToDelete || messageToDelete.topicId !== topicId) {
      logger.error(`[deleteSingleMessage] Message ${messageId} not found in topic ${topicId}.`)
      return
    }

    const blockIdsToDelete = messageToDelete.blocks || []

    try {
      dispatch(newMessagesActions.removeMessage({ topicId, messageId }))
      cleanupMultipleBlocks(dispatch, blockIdsToDelete)
      await deleteMessageFromDB(topicId, messageId)
    } catch (error) {
      logger.error(`[deleteSingleMessage] Failed to delete message ${messageId}:`, error as Error)
    }
  }

/**
 * Thunk to delete a group of messages (user query + assistant responses) based on askId.
 */
export const deleteMessageGroupThunk =
  (topicId: string, askId: string) => async (dispatch: AppDispatch, getState: () => RootState) => {
    const currentState = getState()
    const topicMessageIds = currentState.messages.messageIdsByTopic[topicId] || []
    const messagesToDelete: Message[] = []

    topicMessageIds.forEach((id) => {
      const msg = currentState.messages.entities[id]
      if (msg && msg.askId === askId) {
        messagesToDelete.push(msg)
      }
    })

    // const userQuery = currentState.messages.entities[askId]
    // if (userQuery && userQuery.topicId === topicId && !idsToDelete.includes(askId)) {
    //   messagesToDelete.push(userQuery)
    //   idsToDelete.push(askId)
    // }

    if (messagesToDelete.length === 0) {
      logger.warn(`[deleteMessageGroup] No messages found with askId ${askId} in topic ${topicId}.`)
      return
    }

    const blockIdsToDelete = messagesToDelete.flatMap((m) => m.blocks || [])
    const messageIdsToDelete = messagesToDelete.map((m) => m.id)

    try {
      dispatch(newMessagesActions.removeMessagesByAskId({ topicId, askId }))
      cleanupMultipleBlocks(dispatch, blockIdsToDelete)
      await deleteMessagesFromDB(topicId, messageIdsToDelete)
    } catch (error) {
      logger.error(`[deleteMessageGroup] Failed to delete messages with askId ${askId}:`, error as Error)
    }
  }

/**
 * Thunk to clear all messages and associated blocks for a topic.
 */
export const clearTopicMessagesThunk =
  (topicId: string) => async (dispatch: AppDispatch, getState: () => RootState) => {
    try {
      const state = getState()
      const messageIdsToClear = state.messages.messageIdsByTopic[topicId] || []
      const blockIdsToDeleteSet = new Set<string>()

      messageIdsToClear.forEach((messageId) => {
        const message = state.messages.entities[messageId]
        message?.blocks?.forEach((blockId) => blockIdsToDeleteSet.add(blockId))
      })

      const blockIdsToDelete = Array.from(blockIdsToDeleteSet)

      dispatch(newMessagesActions.clearTopicMessages(topicId))
      cleanupMultipleBlocks(dispatch, blockIdsToDelete)
      await clearMessagesFromDB(topicId)
    } catch (error) {
      logger.error(`[clearTopicMessagesThunk] Failed to clear messages for topic ${topicId}:`, error as Error)
    }
  }

/**
 * Thunk to resend a user message by regenerating its associated assistant responses.
 * Finds all assistant messages responding to the given user message, resets them,
 * and queues them for regeneration without deleting other messages.
 */
export const resendMessageThunk =
  (topicId: Topic['id'], userMessageToResend: Message, assistant: Assistant) =>
  async (dispatch: AppDispatch, getState: () => RootState) => {
    try {
      const state = getState()
      // Use selector to get all messages for the topic
      const allMessagesForTopic = selectMessagesForTopic(state, topicId)

      // Filter to find the assistant messages to reset
      const assistantMessagesToReset = allMessagesForTopic.filter(
        (m) => m.askId === userMessageToResend.id && m.role === 'assistant'
      )

      // Clear cached search results for the user message being resent
      // This ensures that the regenerated responses will not use stale search results
      try {
        window.keyv.remove(`web-search-${userMessageToResend.id}`)
        window.keyv.remove(`knowledge-search-${userMessageToResend.id}`)
      } catch (error) {
        logger.warn(`Failed to clear keyv cache for message ${userMessageToResend.id}:`, error as Error)
      }

      const resetDataList: Message[] = []

      if (assistantMessagesToReset.length === 0 && !userMessageToResend?.mentions?.length) {
        // 没有相关的助手消息且没有提及模型时，使用助手模型创建一条消息

        const assistantMessage = createAssistantMessage(assistant.id, topicId, {
          askId: userMessageToResend.id,
          model: assistant.model
        })
        assistantMessage.traceId = userMessageToResend.traceId
        resetDataList.push(assistantMessage)

        resetDataList.forEach((message) => {
          dispatch(newMessagesActions.addMessage({ topicId, message }))
        })
      }

      // 处理存在相关的助手消息的情况
      const allBlockIdsToDelete: string[] = []
      const messagesToUpdateInRedux: {
        topicId: string
        messageId: string
        updates: Partial<Message>
      }[] = []

      // 先处理已有的重传
      for (const originalMsg of assistantMessagesToReset) {
        const modelToSet =
          assistantMessagesToReset.length === 1 && !userMessageToResend?.mentions?.length
            ? assistant.model
            : originalMsg.model
        const blockIdsToDelete = [...(originalMsg.blocks || [])]
        const resetMsg = resetAssistantMessage(originalMsg, {
          status: AssistantMessageStatus.PENDING,
          updatedAt: new Date().toISOString(),
          model: modelToSet
        })

        resetDataList.push(resetMsg)
        allBlockIdsToDelete.push(...blockIdsToDelete)
        messagesToUpdateInRedux.push({
          topicId,
          messageId: resetMsg.id,
          updates: resetMsg
        })
      }

      // 再处理新的重传（用户消息提及，但是现有助手消息中不存在提及的模型）
      const originModelSet = new Set(assistantMessagesToReset.map((m) => m.model).filter((m) => m !== undefined))
      const mentionedModelSet = new Set(userMessageToResend.mentions ?? [])
      const newModelSet = new Set([...mentionedModelSet].filter((m) => !originModelSet.has(m)))
      for (const model of newModelSet) {
        const assistantMessage = createAssistantMessage(assistant.id, topicId, {
          askId: userMessageToResend.id,
          model: model,
          modelId: model.id
        })
        resetDataList.push(assistantMessage)
        dispatch(newMessagesActions.addMessage({ topicId, message: assistantMessage }))
      }

      messagesToUpdateInRedux.forEach((update) => dispatch(newMessagesActions.updateMessage(update)))
      cleanupMultipleBlocks(dispatch, allBlockIdsToDelete)

      try {
        if (allBlockIdsToDelete.length > 0) {
          await db.message_blocks.bulkDelete(allBlockIdsToDelete)
        }
        const finalMessagesToSave = selectMessagesForTopic(getState(), topicId)
        await db.topics.update(topicId, { messages: finalMessagesToSave })
      } catch (dbError) {
        logger.error('[resendMessageThunk] Error updating database:', dbError as Error)
      }

      const queue = getTopicQueue(topicId)
      for (const resetMsg of resetDataList) {
        const assistantConfigForThisRegen = {
          ...assistant,
          ...(resetMsg.model ? { model: resetMsg.model } : {})
        }
        void queue.add(async () => {
          await fetchAndProcessAssistantResponseImpl(dispatch, getState, topicId, assistantConfigForThisRegen, resetMsg)
        })
      }
    } catch (error) {
      logger.error(`[resendMessageThunk] Error resending user message ${userMessageToResend.id}:`, error as Error)
    } finally {
      void finishTopicLoading(topicId)
    }
  }

/**
 * Thunk to resend a user message after its content has been edited.
 * Updates the user message's text block and then triggers the regeneration
 * of its associated assistant responses using resendMessageThunk.
 */
export const resendUserMessageWithEditThunk =
  (topicId: Topic['id'], originalMessage: Message, assistant: Assistant) => async (dispatch: AppDispatch) => {
    // Trigger the regeneration logic for associated assistant messages
    void dispatch(resendMessageThunk(topicId, originalMessage, assistant))
  }

/**
 * Thunk to regenerate a specific assistant response.
 */
export const regenerateAssistantResponseThunk =
  (topicId: Topic['id'], assistantMessageToRegenerate: Message, assistant: Assistant) =>
  async (dispatch: AppDispatch, getState: () => RootState) => {
    try {
      const state = getState()

      // 1. Use selector to get all messages for the topic
      const allMessagesForTopic = selectMessagesForTopic(state, topicId)

      const askId = assistantMessageToRegenerate.askId

      if (!askId) {
        logger.error(
          `[appendAssistantResponseThunk] Existing assistant message ${assistantMessageToRegenerate.id} does not have an askId.`
        )
        return // Stop if askId is missing
      }

      if (!state.messages.entities[askId]) {
        logger.error(
          `[appendAssistantResponseThunk] Original user query (askId: ${askId}) not found in entities. Cannot create assistant response without corresponding user message.`
        )

        // Show error popup instead of creating error message block
        window.toast.error(t('error.missing_user_message'))

        return
      }

      // 2. Find the original user query (Restored Logic)
      const originalUserQuery = allMessagesForTopic.find((m) => m.id === assistantMessageToRegenerate.askId)
      if (!originalUserQuery) {
        logger.error(
          `[regenerateAssistantResponseThunk] Original user query (askId: ${assistantMessageToRegenerate.askId}) not found for assistant message ${assistantMessageToRegenerate.id}. Cannot regenerate.`
        )
        return
      }

      // 3. Verify the assistant message itself exists in entities
      const messageToResetEntity = state.messages.entities[assistantMessageToRegenerate.id]
      if (!messageToResetEntity) {
        // No need to check topicId again as selector implicitly handles it
        logger.error(
          `[regenerateAssistantResponseThunk] Assistant message ${assistantMessageToRegenerate.id} not found in entities despite being in the topic list. State might be inconsistent.`
        )
        return
      }

      // 4. Get Block IDs to delete
      const blockIdsToDelete = [...(messageToResetEntity.blocks || [])]

      // 5. Reset the message entity in Redux
      const resetAssistantMsg = resetAssistantMessage(
        messageToResetEntity,
        // Grouped message (mentioned model message) should not reset model and modelId, always use the original model
        assistantMessageToRegenerate.modelId
          ? {
              status: AssistantMessageStatus.PENDING,
              updatedAt: new Date().toISOString()
            }
          : {
              status: AssistantMessageStatus.PENDING,
              updatedAt: new Date().toISOString(),
              model: assistant.model
            }
      )

      dispatch(
        newMessagesActions.updateMessage({
          topicId,
          messageId: resetAssistantMsg.id,
          updates: resetAssistantMsg
        })
      )

      // 6. Remove old blocks from Redux
      cleanupMultipleBlocks(dispatch, blockIdsToDelete)

      // 7. Update DB: Save the reset message state within the topic and delete old blocks
      // Fetch the current state *after* Redux updates to get the latest message list
      // Use the selector to get the final ordered list of messages for the topic
      const finalMessagesToSave = selectMessagesForTopic(getState(), topicId)

      await db.transaction('rw', db.topics, db.message_blocks, async () => {
        // Use the result from the selector to update the DB
        await db.topics.update(topicId, { messages: finalMessagesToSave })
        if (blockIdsToDelete.length > 0) {
          await db.message_blocks.bulkDelete(blockIdsToDelete)
        }
      })

      // 8. Add fetch/process call to the queue
      const queue = getTopicQueue(topicId)
      const assistantConfigForRegen = {
        ...assistant,
        ...(resetAssistantMsg.model ? { model: resetAssistantMsg.model } : {})
      }
      void queue.add(async () => {
        await fetchAndProcessAssistantResponseImpl(
          dispatch,
          getState,
          topicId,
          assistantConfigForRegen,
          resetAssistantMsg
        )
      })
    } catch (error) {
      logger.error(
        `[regenerateAssistantResponseThunk] Error regenerating response for assistant message ${assistantMessageToRegenerate.id}:`,
        error as Error
      )
      // dispatch(newMessagesActions.setTopicLoading({ topicId, loading: false }))
    } finally {
      void finishTopicLoading(topicId)
    }
  }

// --- Thunk to initiate translation and create the initial block ---
export const initiateTranslationThunk =
  (
    messageId: string,
    topicId: string,
    targetLanguage: string,
    sourceBlockId?: string, // Optional: If known
    sourceLanguage?: string // Optional: If known
  ) =>
  async (dispatch: AppDispatch, getState: () => RootState): Promise<string | undefined> => {
    // Return the new block ID
    try {
      const state = getState()
      const originalMessage = state.messages.entities[messageId]

      if (!originalMessage) {
        logger.error(`[initiateTranslationThunk] Original message ${messageId} not found.`)
        return undefined
      }

      // 1. Create the initial translation block (streaming state)
      const newBlock = createTranslationBlock(
        messageId,
        '', // Start with empty content
        targetLanguage,
        {
          status: MessageBlockStatus.STREAMING, // Set to STREAMING
          sourceBlockId,
          sourceLanguage
        }
      )

      // 2. Update Redux State
      const updatedBlockIds = [...(originalMessage.blocks || []), newBlock.id]
      dispatch(upsertOneBlock(newBlock)) // Add the new block
      dispatch(
        newMessagesActions.updateMessage({
          topicId,
          messageId,
          updates: { blocks: updatedBlockIds } // Update message's block list
        })
      )

      // 3. Update Database
      // Get the final message list from Redux state *after* updates
      const finalMessagesToSave = selectMessagesForTopic(getState(), topicId)

      await db.transaction('rw', db.topics, db.message_blocks, async () => {
        await db.message_blocks.put(newBlock) // Save the initial block
        await db.topics.update(topicId, { messages: finalMessagesToSave }) // Save updated message list
      })
      return newBlock.id // Return the ID
    } catch (error) {
      logger.error(`[initiateTranslationThunk] Failed for message ${messageId}:`, error as Error)
      return undefined
      // Optional: Dispatch an error action or show notification
    }
  }

// --- Thunk to update the translation block with new content ---
export const updateTranslationBlockThunk =
  (blockId: string, accumulatedText: string, isComplete: boolean = false) =>
  async (dispatch: AppDispatch) => {
    // Logger.log(`[updateTranslationBlockThunk] 更新翻译块 ${blockId}, isComplete: ${isComplete}`)
    try {
      const status = isComplete ? MessageBlockStatus.SUCCESS : MessageBlockStatus.STREAMING
      const changes: Partial<MessageBlock> = {
        content: accumulatedText,
        status: status
      }

      // 更新Redux状态
      dispatch(updateOneBlock({ id: blockId, changes }))

      await updateSingleBlock(blockId, changes)
      // Logger.log(`[updateTranslationBlockThunk] Successfully updated translation block ${blockId}.`)
    } catch (error) {
      logger.error(`[updateTranslationBlockThunk] Failed to update translation block ${blockId}:`, error as Error)
    }
  }

/**
 * Thunk to append a new assistant response (using a potentially different model)
 * in reply to the same user query as an existing assistant message.
 */
export const appendAssistantResponseThunk =
  (
    topicId: Topic['id'],
    existingAssistantMessageId: string, // ID of the assistant message the user interacted with
    newModel: Model, // The new model selected by the user
    assistant: Assistant, // Base assistant configuration
    traceId?: string
  ) =>
  async (dispatch: AppDispatch, getState: () => RootState) => {
    try {
      const state = getState()

      // 1. Find the existing assistant message to get the original askId
      const existingAssistantMsg = state.messages.entities[existingAssistantMessageId]
      if (!existingAssistantMsg) {
        logger.error(
          `[appendAssistantResponseThunk] Existing assistant message ${existingAssistantMessageId} not found.`
        )
        return // Stop if the reference message doesn't exist
      }
      if (existingAssistantMsg.role !== 'assistant') {
        logger.error(
          `[appendAssistantResponseThunk] Message ${existingAssistantMessageId} is not an assistant message.`
        )
        return // Ensure it's an assistant message
      }
      const askId = existingAssistantMsg.askId
      if (!askId) {
        logger.error(
          `[appendAssistantResponseThunk] Existing assistant message ${existingAssistantMessageId} does not have an askId.`
        )
        return // Stop if askId is missing
      }

      // (Optional but recommended) Verify the original user query exists
      if (!state.messages.entities[askId]) {
        logger.error(
          `[appendAssistantResponseThunk] Original user query (askId: ${askId}) not found in entities. Cannot create assistant response without corresponding user message.`
        )

        // Show error popup instead of creating error message block
        window.toast.error(t('error.missing_user_message'))

        return
      }

      // 2. Create the new assistant message stub
      const newAssistantMessageStub = createAssistantMessage(assistant.id, topicId, {
        askId: askId, // Crucial: Use the original askId
        model: newModel,
        modelId: newModel.id,
        traceId: traceId
      })

      // 3. Update Redux Store
      const currentTopicMessageIds = getState().messages.messageIdsByTopic[topicId] || []
      const existingMessageIndex = currentTopicMessageIds.findIndex((id) => id === existingAssistantMessageId)
      const insertAtIndex = existingMessageIndex !== -1 ? existingMessageIndex + 1 : currentTopicMessageIds.length

      // 4. Update Database (Save the stub to the topic's message list)
      await saveMessageAndBlocksToDB(topicId, newAssistantMessageStub, [], insertAtIndex)

      dispatch(
        newMessagesActions.insertMessageAtIndex({
          topicId,
          message: newAssistantMessageStub,
          index: insertAtIndex
        })
      )

      void dispatch(updateMessageAndBlocksThunk(topicId, { id: existingAssistantMessageId, foldSelected: false }, []))
      void dispatch(updateMessageAndBlocksThunk(topicId, { id: newAssistantMessageStub.id, foldSelected: true }, []))

      // 5. Prepare and queue the processing task
      const assistantConfigForThisCall = {
        ...assistant,
        model: newModel
      }
      const queue = getTopicQueue(topicId)
      void queue.add(async () => {
        await fetchAndProcessAssistantResponseImpl(
          dispatch,
          getState,
          topicId,
          assistantConfigForThisCall,
          newAssistantMessageStub // Pass the newly created stub
        )
      })
    } catch (error) {
      logger.error(`[appendAssistantResponseThunk] Error appending assistant response:`, error as Error)
      // Optionally dispatch an error action or notification
      // Resetting loading state should be handled by the underlying fetchAndProcessAssistantResponseImpl
    } finally {
      void finishTopicLoading(topicId)
    }
  }

/**
 * Clones messages from a source topic up to a specified index into a *pre-existing* new topic.
 * Generates new unique IDs for all cloned messages and blocks.
 * Updates the DB and Redux message/block state for the new topic.
 * Assumes the newTopic object already exists in Redux topic state and DB.
 * @param sourceTopicId The ID of the topic to branch from.
 * @param branchPointIndex The index *after* which messages should NOT be copied (slice endpoint).
 * @param newTopic The newly created Topic object (created and added to Redux/DB by the caller).
 */
export const cloneMessagesToNewTopicThunk =
  (
    sourceTopicId: string,
    branchPointIndex: number,
    newTopic: Topic // Receive newTopic object
  ) =>
  async (dispatch: AppDispatch, getState: () => RootState): Promise<boolean> => {
    if (!newTopic || !newTopic.id) {
      logger.error(`[cloneMessagesToNewTopicThunk] Invalid newTopic provided.`)
      return false
    }
    try {
      const state = getState()
      const sourceMessages = selectMessagesForTopic(state, sourceTopicId)

      if (!sourceMessages || sourceMessages.length === 0) {
        logger.error(`[cloneMessagesToNewTopicThunk] Source topic ${sourceTopicId} not found or is empty.`)
        return false
      }

      // 1. Slice messages to clone
      const messagesToClone = sourceMessages.slice(0, branchPointIndex)
      if (messagesToClone.length === 0) {
        logger.warn(`[cloneMessagesToNewTopicThunk] No messages to branch (index ${branchPointIndex}).`)
        return true // Nothing to clone, operation considered successful but did nothing.
      }

      // 2. Prepare for cloning: Maps and Arrays
      const clonedMessages: Message[] = []
      const clonedBlocks: MessageBlock[] = []
      const filesToUpdateCount: FileMetadata[] = []
      const originalToNewMsgIdMap = new Map<string, string>() // Map original message ID -> new message ID

      // 3. First pass: Create ID mappings for all messages
      for (const oldMessage of messagesToClone) {
        const newMsgId = uuid()
        originalToNewMsgIdMap.set(oldMessage.id, newMsgId) // Store mapping for all cloned messages
      }

      // 4. Second pass: Clone Messages and Blocks with New IDs using complete mapping
      for (const oldMessage of messagesToClone) {
        const newMsgId = originalToNewMsgIdMap.get(oldMessage.id)!

        let newAskId: string | undefined = undefined // Initialize newAskId
        if (oldMessage.role === 'assistant' && oldMessage.askId) {
          // If it's an assistant message with an askId, find the NEW ID of the user message it references
          const mappedNewAskId = originalToNewMsgIdMap.get(oldMessage.askId)
          if (mappedNewAskId) {
            newAskId = mappedNewAskId // Use the new ID
          } else {
            // This happens if the user message corresponding to askId was *before* the branch point index
            // and thus wasn't included in messagesToClone or the map.
            // In this case, the link is broken in the new topic.
            logger.warn(
              `[cloneMessages] Could not find new ID mapping for original askId ${oldMessage.askId} (likely outside branch). Setting askId to undefined for new assistant message ${newMsgId}.`
            )
            // newAskId remains undefined
          }
        }

        // --- Clone Blocks ---
        const newBlockIds: string[] = []
        if (oldMessage.blocks && oldMessage.blocks.length > 0) {
          for (const oldBlockId of oldMessage.blocks) {
            const oldBlock = state.messageBlocks.entities[oldBlockId]
            if (oldBlock) {
              const newBlockId = uuid()
              const newBlock = {
                ...oldBlock,
                id: newBlockId,
                messageId: newMsgId // Link block to the NEW message ID
              }
              clonedBlocks.push(newBlock)
              newBlockIds.push(newBlockId)

              if (newBlock.type === MessageBlockType.FILE || newBlock.type === MessageBlockType.IMAGE) {
                const fileInfo = (newBlock as FileMessageBlock | ImageMessageBlock).file
                if (fileInfo) {
                  filesToUpdateCount.push(fileInfo)
                }
              }
            } else {
              logger.warn(
                `[cloneMessagesToNewTopicThunk] Block ${oldBlockId} not found in state for message ${oldMessage.id}. Skipping block clone.`
              )
            }
          }
        }

        // --- Create New Message Object ---
        const newMessage: Message = {
          ...oldMessage,
          id: newMsgId,
          topicId: newTopic.id, // Use the NEW topic ID provided
          blocks: newBlockIds // Use the NEW block IDs
        }
        if (newMessage.role === 'assistant') {
          newMessage.askId = newAskId // Use the mapped/updated askId
        }
        clonedMessages.push(newMessage)
      }

      // 5. Update Database (Atomic Transaction)
      await db.transaction('rw', db.topics, db.message_blocks, db.files, async () => {
        // Update the NEW topic with the cloned messages
        // Assumes topic entry was added by caller, so we UPDATE.
        await db.topics.put({ id: newTopic.id, messages: clonedMessages })

        // Add the NEW blocks
        if (clonedBlocks.length > 0) {
          await bulkAddBlocks(clonedBlocks)
        }
        // Update file counts
        const uniqueFiles = [...new Map(filesToUpdateCount.map((f) => [f.id, f])).values()]
        for (const file of uniqueFiles) {
          await updateFileCount(file.id, 1, false)
        }
      })

      // --- Update Redux State ---
      dispatch(
        newMessagesActions.messagesReceived({
          topicId: newTopic.id,
          messages: clonedMessages
        })
      )
      if (clonedBlocks.length > 0) {
        dispatch(upsertManyBlocks(clonedBlocks))
      }

      return true // Indicate success
    } catch (error) {
      logger.error(`[cloneMessagesToNewTopicThunk] Failed to clone messages:`, error as Error)
      return false // Indicate failure
    }
  }

/**
 * Thunk to edit properties of a message and/or its associated blocks.
 * Updates Redux state and persists changes to the database within a transaction.
 * Message updates are optional if only blocks need updating.
 */
export const updateMessageAndBlocksThunk =
  (
    topicId: string,
    // Allow messageUpdates to be optional or just contain the ID if only blocks are updated
    messageUpdates: (Partial<Message> & Pick<Message, 'id'>) | null, // ID is always required for context
    blockUpdatesList: MessageBlock[] // Block updates remain required for this thunk's purpose
  ) =>
  async (dispatch: AppDispatch): Promise<void> => {
    const messageId = messageUpdates?.id

    if (messageUpdates && !messageId) {
      logger.error('[updateMessageAndUpdateBlocksThunk] Message ID is required.')
      return
    }

    try {
      // 1. 更新 Redux Store
      if (messageUpdates && messageId) {
        // oxlint-disable-next-line @typescript-eslint/no-unused-vars
        const { id: msgId, ...actualMessageChanges } = messageUpdates // Separate ID from actual changes

        // Only dispatch message update if there are actual changes beyond the ID
        if (Object.keys(actualMessageChanges).length > 0) {
          dispatch(
            newMessagesActions.updateMessage({
              topicId,
              messageId,
              updates: actualMessageChanges
            })
          )
        }
      }

      if (blockUpdatesList.length > 0) {
        dispatch(upsertManyBlocks(blockUpdatesList))
      }
      // Update message properties if provided
      if (messageUpdates && Object.keys(messageUpdates).length > 0 && messageId) {
        await updateMessage(topicId, messageId, messageUpdates)
      }
      // Update blocks if provided
      if (blockUpdatesList.length > 0) {
        await updateBlocks(blockUpdatesList)
      }

      dispatch(updateTopicUpdatedAt({ topicId }))
    } catch (error) {
      logger.error(`[updateMessageAndBlocksThunk] Failed to process updates for message ${messageId}:`, error as Error)
    }
  }

export const removeBlocksThunk =
  (topicId: string, messageId: string, blockIdsToRemove: string[]) =>
  async (dispatch: AppDispatch, getState: () => RootState): Promise<void> => {
    if (!blockIdsToRemove.length) {
      logger.warn('[removeBlocksThunk] No block IDs provided to remove.')
      return
    }

    try {
      const state = getState()
      const message = state.messages.entities[messageId]

      if (!message) {
        logger.error(`[removeBlocksThunk] Message ${messageId} not found in state.`)
        return
      }
      const blockIdsToRemoveSet = new Set(blockIdsToRemove)

      const updatedBlockIds = (message.blocks || []).filter((id) => !blockIdsToRemoveSet.has(id))

      // 1. Update Redux state
      dispatch(
        newMessagesActions.updateMessage({
          topicId,
          messageId,
          updates: { blocks: updatedBlockIds }
        })
      )
      cleanupMultipleBlocks(dispatch, blockIdsToRemove)

      // 2. Update database - different handling for agent vs Dexie topics
      if (isAgentSessionTopicId(topicId)) {
        // For agent topics: dbService.updateMessage routes to AgentMessageDataSource
        await dbService.updateMessage(topicId, messageId, {
          blocks: updatedBlockIds
        })
      } else {
        // For Dexie topics: use transaction for atomicity
        const finalMessagesToSave = selectMessagesForTopic(getState(), topicId)
        await db.transaction('rw', db.topics, db.message_blocks, async () => {
          await db.topics.update(topicId, { messages: finalMessagesToSave })
          if (blockIdsToRemove.length > 0) {
            await db.message_blocks.bulkDelete(blockIdsToRemove)
          }
        })
      }

      dispatch(updateTopicUpdatedAt({ topicId }))
    } catch (error) {
      logger.error(`[removeBlocksThunk] Failed to remove blocks from message ${messageId}:`, error as Error)
      throw error
    }
  }

//以下内容从原 messageThunk.v2.ts 迁移过来，原文件已经删除
//原因：v2.ts并不是v2数据重构的一部分，而相关命名对v2重构造成重大误解，故两文件合并，以消除误解

/**
 * Load messages for a topic using unified DbService
 */
export const loadTopicMessagesThunk =
  (topicId: string, forceReload: boolean = false) =>
  async (dispatch: AppDispatch, getState: () => RootState) => {
    const state = getState()

    dispatch(newMessagesActions.setCurrentTopicId(topicId))

    // Skip if already cached and not forcing reload
    // 2026-12-11 上下文小水杯：加载失败残留（historyStateByTopic）不视为已加载——允许下次重试。
    if (!forceReload && state.messages.messageIdsByTopic[topicId] && !state.messages.historyStateByTopic?.[topicId]) {
      return
    }

    try {
      dispatch(newMessagesActions.setTopicLoading({ topicId, loading: true }))

      // Unified call - no need to check isAgentSessionTopicId
      const fetchResult = await dbService.fetchMessages(topicId)
      const { messages, blocks } = fetchResult
      // 2026-12-11 上下文小水杯：核会话 id + 压缩纪元（chatbox/旧载荷缺省 → undefined）
      const kernelSessionId = (fetchResult as { kernelSessionId?: string }).kernelSessionId
      const compaction = buildTopicCompactionState(
        fetchResult as { lastCompactedSeq?: number; lastCompactedAt?: number; hasAppliedCompaction?: boolean }
      )

      logger.silly('Loaded messages via DbService', {
        topicId,
        messageCount: messages.length,
        blockCount: blocks.length
      })

      // Update Redux state with fetched data
      if (blocks.length > 0) {
        dispatch(upsertManyBlocks(blocks))
      }
      dispatch(
        newMessagesActions.messagesReceived({
          topicId,
          messages,
          ...(kernelSessionId ? { kernelSessionId } : {}),
          ...(compaction ? { compaction } : {})
        })
      )
    } catch (error) {
      logger.error(`Failed to load messages for topic ${topicId}:`, error as Error)
      // 2026-12-11：agent 会话取数失败 → 显式标记（hook/重试据此不当「已加载」）。
      if (isAgentSessionTopicId(topicId)) {
        const reason = error instanceof HistoryUnavailableError ? error.reason : 'ipc-error'
        dispatch(newMessagesActions.markHistoryUnavailable({ topicId, reason }))
      }
    } finally {
      dispatch(newMessagesActions.setTopicLoading({ topicId, loading: false }))
    }
  }

/**
 * Get raw topic data using unified DbService
 * Returns topic with messages array
 */
export const getRawTopic = async (topicId: string): Promise<{ id: string; messages: Message[] } | undefined> => {
  try {
    const rawTopic = await dbService.getRawTopic(topicId)
    logger.silly('Retrieved raw topic via DbService', {
      topicId,
      found: !!rawTopic
    })
    return rawTopic
  } catch (error) {
    logger.error('Failed to get raw topic:', { topicId, error })
    return undefined
  }
}

/**
 * Update file reference count
 * Only applies to Dexie data source, no-op for agent sessions
 */
export const updateFileCount = async (fileId: string, delta: number, deleteIfZero: boolean = false): Promise<void> => {
  try {
    // Pass all parameters to dbService, including deleteIfZero
    await dbService.updateFileCount(fileId, delta, deleteIfZero)
    logger.silly('Updated file count', { fileId, delta, deleteIfZero })
  } catch (error) {
    logger.error('Failed to update file count:', { fileId, delta, error })
    throw error
  }
}

/**
 * Delete a single message from database
 */
export const deleteMessageFromDB = async (topicId: string, messageId: string): Promise<void> => {
  try {
    await dbService.deleteMessage(topicId, messageId)
    logger.silly('Deleted message via DbService', { topicId, messageId })
  } catch (error) {
    logger.error('Failed to delete message:', { topicId, messageId, error })
    throw error
  }
}

/**
 * Delete multiple messages from database
 */
export const deleteMessagesFromDB = async (topicId: string, messageIds: string[]): Promise<void> => {
  try {
    await dbService.deleteMessages(topicId, messageIds)
    logger.silly('Deleted messages via DbService', {
      topicId,
      count: messageIds.length
    })
  } catch (error) {
    logger.error('Failed to delete messages:', { topicId, messageIds, error })
    throw error
  }
}

/**
 * Clear all messages from a topic
 */
export const clearMessagesFromDB = async (topicId: string): Promise<void> => {
  try {
    await dbService.clearMessages(topicId)
    logger.silly('Cleared all messages via DbService', { topicId })
  } catch (error) {
    logger.error('Failed to clear messages:', { topicId, error })
    throw error
  }
}

/**
 * Save a message and its blocks to database
 * Uses unified interface, no need for isAgentSessionTopicId check
 */
export const saveMessageAndBlocksToDB = async (
  topicId: string,
  message: Message,
  blocks: MessageBlock[],
  messageIndex: number = -1
): Promise<void> => {
  try {
    const blockIds = blocks.map((block) => block.id)
    const shouldSyncBlocks =
      blockIds.length > 0 && (!message.blocks || blockIds.some((id, index) => message.blocks?.[index] !== id))

    const messageWithBlocks = shouldSyncBlocks ? { ...message, blocks: blockIds } : message
    // Direct call without conditional logic, now with messageIndex
    await dbService.appendMessage(topicId, messageWithBlocks, blocks, messageIndex)
    logger.silly('Saved message and blocks via DbService', {
      topicId,
      messageId: message.id,
      blockCount: blocks.length,
      messageIndex
    })
  } catch (error) {
    logger.error('Failed to save message and blocks:', {
      topicId,
      messageId: message.id,
      error
    })
    throw error
  }
}

/**
 * Update a message in the database
 */
export const updateMessage = async (topicId: string, messageId: string, updates: Partial<Message>): Promise<void> => {
  try {
    await dbService.updateMessage(topicId, messageId, updates)
    logger.silly('Updated message via DbService', { topicId, messageId })
  } catch (error) {
    logger.error('Failed to update message:', { topicId, messageId, error })
    throw error
  }
}

/**
 * Update a single message block
 */
export const updateSingleBlock = async (blockId: string, updates: Partial<MessageBlock>): Promise<void> => {
  try {
    await dbService.updateSingleBlock(blockId, updates)
    logger.silly('Updated single block via DbService', { blockId })
  } catch (error) {
    logger.error('Failed to update single block:', { blockId, error })
    throw error
  }
}

/**
 * Bulk add message blocks (for new blocks)
 */
export const bulkAddBlocks = async (blocks: MessageBlock[]): Promise<void> => {
  try {
    await dbService.bulkAddBlocks(blocks)
    logger.silly('Bulk added blocks via DbService', { count: blocks.length })
  } catch (error) {
    logger.error('Failed to bulk add blocks:', { count: blocks.length, error })
    throw error
  }
}

/**
 * Update multiple message blocks (upsert operation)
 */
export const updateBlocks = async (blocks: MessageBlock[]): Promise<void> => {
  try {
    await dbService.updateBlocks(blocks)
    logger.silly('Updated blocks via DbService', { count: blocks.length })
  } catch (error) {
    logger.error('Failed to update blocks:', { count: blocks.length, error })
    throw error
  }
}

// ---------------------------------------------------------------------------
// IM Channel stream rendering
// ---------------------------------------------------------------------------
// Reuses the same BlockManager + AiSdkToChunkAdapter pipeline used for SSE
// streaming. IPC chunks are wrapped into a ReadableStream and fed into the
// existing stream processing infrastructure.
//
// Persistence is handled by the same saveUpdatesToDB / saveUpdatedBlockToDB
// functions used for normal agent messages (writes to SQLite via
// AgentMessageDataSource). When the renderer is watching, the backend skips
// its own persistHeadlessExchange to avoid duplicate writes.
// ---------------------------------------------------------------------------

export type ChannelStreamController = {
  pushChunk: (chunk: TextStreamPart<Record<string, any>>) => void
  complete: () => void
  error: (err: Error) => void
  assistantMessageId: string
  /**
   * R12 案2 (a)（2026-10-11）：流已收口（complete/error/补产展示流自收口）——组件据此
   * 重建新流（防向已关流 enqueue 抛「Invalid state」；重建经复用 guard 咬合）。
   */
  readonly isClosed: boolean
}

/**
 * R12 案2 (a)（2026-10-11）：补产展示流自收口静默窗（ms）。
 *
 * 语义：restored subagent-start 补产帧（F19 R4a，视图订阅/R0' 重建时由主进程
 * `restoreDelegationBlocksForView` 按直接子重发）不属于任何内核 turn——无 complete
 * 终态可达。既有行为：该帧触发 getOrCreateStream 建流 + E5 首内容帧物化消息；内核空闲
 * 15s 后哨兵 D_div 误收敛，落「回合中断」错误块（R12 现场实证：6 次误报全部锚定订阅
 * 时刻；末条 = 人类所见「会话最后一行」消息）。
 *
 * 标定：补产帧为单次同步 publish 循环（IPC 投递为毫秒级）——750ms ≥ 10× 投递余量；
 * 且 ≪ T_DIV=15s（哨兵阈值），保证自收口先于任何误收敛判定。窗内出现任何非补产帧
 * （或流系复用活动消息）⇒ 撤销自收口（流归实质回合所有，既有终态链零变化）。
 */
export const CHANNEL_REPLAY_PRESENTATION_SETTLE_MS = 750

/**
 * Dispatches an IM channel user message to Redux and persists to DB.
 * Call this BEFORE setupChannelStream so the user message appears first.
 */
export const addChannelUserMessage = (
  dispatch: AppDispatch,
  topicId: string,
  agentId: string,
  text: string,
  images?: Array<{ data: string; media_type: string }>
) => {
  const now = new Date().toISOString()
  const userMsgId = uuid()
  const blockId = uuid()

  const allBlocks: MessageBlock[] = [
    {
      id: blockId,
      messageId: userMsgId,
      type: MessageBlockType.MAIN_TEXT,
      content: text,
      status: MessageBlockStatus.SUCCESS,
      createdAt: now
    }
  ]

  if (images && images.length > 0) {
    for (const img of images) {
      allBlocks.push({
        id: uuid(),
        messageId: userMsgId,
        type: MessageBlockType.IMAGE,
        url: `data:${img.media_type};base64,${img.data}`,
        status: MessageBlockStatus.SUCCESS,
        createdAt: now
      } as MessageBlock)
    }
  }

  const userMessage: Message = {
    id: userMsgId,
    role: 'user',
    assistantId: agentId,
    topicId,
    createdAt: now,
    status: UserMessageStatus.SUCCESS,
    blocks: allBlocks.map((b) => b.id)
  }

  for (const block of allBlocks) {
    dispatch(upsertOneBlock(block))
  }
  dispatch(newMessagesActions.addMessage({ topicId, message: userMessage }))

  dbService.appendMessage(topicId, userMessage, allBlocks).catch((err) => {
    logger.error('Failed to persist channel user message', err as Error)
  })
}

/**
 * Sets up the streaming pipeline for rendering IM channel responses in real-time.
 * Creates the assistant message immediately — call addChannelUserMessage first
 * to ensure correct message ordering.
 */
export const setupChannelStream = (
  dispatch: AppDispatch,
  getState: () => RootState,
  topicId: string,
  agentId: string,
  modelId?: string
): ChannelStreamController => {
  const model: Model | undefined =
    (modelId ? getModel(modelId) : undefined) ??
    (modelId ? { id: modelId, provider: '', name: '', group: '' } : undefined)

  // F19 E4 / 4.4（2026-10-05 渲染/内存态防重复 assistant）：同 topic 已有**活动**
  //（未收口：processing/pending/searching）assistant 消息时复用之——防「视图切换
  // 重挂载 + 快照/重放叠加」生重复 assistant（同回合两条消息）。复用时 BlockManager
  // 绑定复用消息 id，后续 chunk 续写其 blocks（交换语义：guard 未收口 = 交换仍在
  // 进行，续写正确）。无活动 assistant ⇒ 原路径新建。
  // 边界纪律：落库层「新活动开头不先建空 assistant」属 Task 5.1（批次3）——本处
  // 不改落库行为（新建路径 appendMessage 原样保留；复用路径不重复落库）。
  // 【2026-10-05 上段「边界纪律」由 Task 5.1（E5）落地取代——原文保真见上】：
  // 新建路径改为「首内容帧物化」（见下方 F19 E5 / 5.1 块）。
  const reuseActiveAssistant = (): Message | undefined => {
    const topicMessageIds = getState().messages?.messageIdsByTopic?.[topicId] ?? []
    for (let i = topicMessageIds.length - 1; i >= 0; i--) {
      const m = getState().messages?.entities?.[topicMessageIds[i]]
      if (!m || m.role !== 'assistant') continue
      if (
        m.status === AssistantMessageStatus.PROCESSING ||
        m.status === AssistantMessageStatus.PENDING ||
        m.status === AssistantMessageStatus.SEARCHING ||
        // F17 R5 / D3（B4+B5）：INTERRUPTED = 交换未收口（对齐 E4 注释）——恢复续写须复用
        // 原消息（不新建），故纳入复用集；与 isActiveAssistantStatus 同步扩面。
        m.status === AssistantMessageStatus.INTERRUPTED
      ) {
        return m
      }
    }
    return undefined
  }

  const existingActive = reuseActiveAssistant()
  let assistantMessage: Message
  // F19 E5 / 5.1（2026-10-05 空白会话消除）：新建路径「首内容帧物化」——
  // setup 不再即建/即落库空 assistant（原行为：createAssistantMessage + addMessage +
  // appendMessage(topicId, emptyAssistant, []) 立即执行——E5 根因环①，零内容回合
  // 也经落库通道登记空 assistant）。替代机制（V5.3 顺序保证，spec E5.5 候选 B）：
  //   - setup 仅预生成消息对象（id 供 BlockManager 绑定/abort 注册）+ 置 loading；
  //   - 非内容 chunk 入缓冲队列，首个**内容帧**到达时同步物化（addMessage →
  //     appendMessage → LLM_RESPONSE_CREATED → 按原序 flush 缓冲）——user 行必先于
  //     本回合任何 chunk 落库（总线装配序），物化点严格晚于 user ⇒ 顺序不变；
  //   - 零内容回合 complete() 直接关流 ⇒ 零足迹（无消息/无落库调用/无占位块）。
  // 复用路径（E4）语义恒等：setup 即绑 + setup 即派发 LLM_RESPONSE_CREATED。
  let materialized: boolean
  const pendingChunks: TextStreamPart<Record<string, any>>[] = []
  if (existingActive) {
    assistantMessage = existingActive
    materialized = true
    logger.debug('setupChannelStream reused active assistant message', {
      topicId,
      assistantMessageId: assistantMessage.id
    })
  } else {
    assistantMessage = createAssistantMessage(agentId, topicId, {
      ...(model ? { modelId: model.id, model } : {})
    })
    materialized = false
    dispatch(newMessagesActions.setTopicLoading({ topicId, loading: true }))
  }

  let streamController: ReadableStreamDefaultController<TextStreamPart<Record<string, any>>> | null = null
  let hasTerminalChunk = false
  const stream = new ReadableStream<TextStreamPart<Record<string, any>>>({
    start(controller) {
      streamController = controller
    }
  })

  const assistant: Assistant = { id: agentId, name: '', prompt: '', topics: [], type: 'code-agent', model }

  const blockManager = new BlockManager({
    dispatch,
    getState,
    saveUpdatedBlockToDB,
    saveUpdatesToDB,
    assistantMsgId: assistantMessage.id,
    topicId,
    throttledBlockUpdate,
    cancelThrottledBlockUpdate
  })

  const callbacks = createCallbacks({
    blockManager,
    dispatch,
    getState,
    topicId,
    assistantMsgId: assistantMessage.id,
    saveUpdatesToDB,
    assistant
  })

  const streamProcessorCallbacks = createStreamProcessor(callbacks)

  // F19 E5 / 5.1：内容帧判定——首个内容帧触动物化。内容帧 = 会创建/更新可见块的
  // chunk：非空文本 delta / 工具调用三态 / error（fail-loud）/ file / source /
  // raw.subagent-start（委派卡）。start/end/step/finish/abort 等结构帧与空 delta
  // 不物化（缓冲保序，回合最终无内容 ⇒ 零足迹）。
  const isContentBearingChunk = (chunk: TextStreamPart<Record<string, any>>): boolean => {
    switch (chunk.type) {
      case 'text-delta':
      case 'reasoning-delta': {
        const delta = (chunk as { text?: string }).text
        return typeof delta === 'string' ? delta.length > 0 : true
      }
      case 'tool-call':
      case 'tool-error':
      case 'tool-result':
      case 'error':
      case 'file':
      case 'source':
        return true
      case 'raw':
        return (chunk as { rawValue?: { type?: string } }).rawValue?.type === 'subagent-start'
      default:
        return false
    }
  }

  // F19 E5 / 5.1：物化 = 原新建路径的延迟执行（addMessage + appendMessage +
  // LLM_RESPONSE_CREATED + 缓冲 flush 保序）。物化先建消息再入流 ⇒ UPC rekey /
  // 块归属的 store 前提在首个块操作前成立（executePendingRekey 在
  // handleBlockTransition 入口同步执行，彼时消息已在 store）。
  const materializeAssistant = (): void => {
    if (materialized) return
    materialized = true
    dispatch(newMessagesActions.addMessage({ topicId, message: assistantMessage }))
    dbService.appendMessage(topicId, assistantMessage, []).catch((err) => {
      logger.error('Failed to persist initial channel assistant message', err as Error)
    })
    streamProcessorCallbacks({ type: ChunkType.LLM_RESPONSE_CREATED })
    for (const buffered of pendingChunks) {
      streamController?.enqueue(buffered)
    }
    pendingChunks.length = 0
  }

  if (materialized) {
    // 复用路径（E4 语义恒等）：setup 即派发（新建路径延迟至物化点）
    streamProcessorCallbacks({ type: ChunkType.LLM_RESPONSE_CREATED })
  }

  // F17 K-d（2026-10-06）：频道流回合同源哨兵（内核自主回合/通道消息；判据与标定见
  // turnConvergenceSentinel.ts 头注）。E5 边界（论证见变更档 §细勘/E5 段）：未物化
  // 回合（零内容）触发收敛时**物化一条终态消息**（失败关闭可见优先于零足迹——悬挂
  // 回合不是正常零内容回合）；随后经既有 fail-loud 通道 callbacks.onError 结算
  // （消息 ERROR + 错误块 + 重试入口）。并同步 E4 复用 guard（exchangeGuard.markComplete）
  // ——收敛消息不被下轮复用续写（与 messageThunk.ts 活跃 assistant 复用 guard 咬合）。
  //
  // F17 R5（B2+B3）：同构接入恢复协调器——M4 断面续接优先于 R4 收敛（采纳成功即
  // success；失败/无证据回落下方 fail-loud 原路径，行为恒等）。
  const recoverySessionId = (isAgentSessionTopicId(topicId) ? extractAgentSessionIdFromTopicId(topicId) : null) ?? topicId
  const resolveChannelActiveId = (): string => blockManager.resolveMessageId(assistantMessage.id)

  // R12 案2 (b)（2026-10-11）：收敛前核真值对账（无 M4 绑定分支）与迟到终态残留清理
  // 的共享状态——fallback 收敛错误是否已发射（= 本流已注入收敛错误块）。
  let channelConvergenceErrorEmitted = false
  const emitChannelConvergeError = (error: Error): void => {
    if (materialized) {
      if (!isActiveAssistantStatus(getState().messages.entities[resolveChannelActiveId()]?.status)) return
    } else {
      try {
        materializeAssistant()
      } catch (err) {
        logger.error('F17 K-d: materialize on converge failed', err as Error)
      }
    }
    exchangeGuard.markComplete(isAgentSessionTopicId(topicId) ? extractAgentSessionIdFromTopicId(topicId) : null)
    // F17 K-d：收敛错误经既有 fail-loud 通道结算（baseCallbacks.onError 运行时按
    // 普通 Error 序列化，类型面补 AISDKError 形状桥接）
    void callbacks.onError?.(error as unknown as AISDKError)
    channelConvergenceErrorEmitted = true
  }
  const channelFallbackConverge = (reason: Parameters<typeof buildTurnConvergedError>[0]): void => {
    emitChannelConvergeError(buildTurnConvergedError(reason))
  }

  /**
   * R12 案2 (b)（2026-10-11）：fallback 收敛（已落「中断」结算）后**迟到终态**到达时的
   * 残留清理——F21 R14 案5 第4件起与 SSE 路径共用 `removeTurnConvergenceErrorBlocks`
   * （行为恒等：判据/动作/留痕语义未变，仅提取复用——R12-B G-B3/G-B3b 回归钉死）。
   */
  const cleanupChannelConvergenceErrors = (): void => {
    removeTurnConvergenceErrorBlocks(dispatch, getState, topicId, resolveChannelActiveId())
  }
  // F17 R5 / D3（B4+B5）：频道流侧恢复阶段状态回报（与 SSE 直驱侧语义同构）；M6 卡 A1
  // 「本轮从未收到执行证据」经 channelHadEvidence（pushChunk 中非 init 帧置真）桥接。
  let channelHadEvidence = false
  const reportChannelInterrupted = (info: Parameters<NonNullable<RecoveryBinding['onInterrupted']>>[0]): void => {
    if (!materialized) {
      // 未物化的悬挂回合：置 interrupted 前先物化（失败关闭可见优先于零足迹；同 K-d 边界论证）
      try {
        materializeAssistant()
      } catch (err) {
        logger.error('F17 R5: materialize on interrupted failed', err as Error)
      }
    }
    const id = resolveChannelActiveId()
    const cur = getState().messages.entities[id]
    if (!cur) return
    if (cur.status !== AssistantMessageStatus.PAUSED && !isActiveAssistantStatus(cur.status)) return
    dispatch(
      newMessagesActions.updateMessage({
        topicId,
        messageId: id,
        updates: {
          status: AssistantMessageStatus.INTERRUPTED,
          metadata: { ...(cur.metadata ?? {}), recovery: buildRecoveryMetadata(info) }
        }
      })
    )
  }
  const reportChannelRecovered = (): void => {
    const id = resolveChannelActiveId()
    const cur = getState().messages.entities[id]
    if (!cur || cur.status !== AssistantMessageStatus.INTERRUPTED) return
    dispatch(
      newMessagesActions.updateMessage({
        topicId,
        messageId: id,
        updates: { status: AssistantMessageStatus.PROCESSING, metadata: { ...(cur.metadata ?? {}), recovery: undefined } }
      })
    )
  }
  const reportChannelStopped = (): void => {
    const id = resolveChannelActiveId()
    const cur = getState().messages.entities[id]
    if (!cur || cur.status !== AssistantMessageStatus.INTERRUPTED) return
    dispatch(
      newMessagesActions.updateMessage({
        topicId,
        messageId: id,
        updates: { status: AssistantMessageStatus.PAUSED }
      })
    )
  }
  // F17 R5 / B3：频道流 M4 断面续接采纳（与路径 1 同构）。R12 案2 (b)（2026-10-11）起
  // 兼供「无 M4 绑定」分支的收敛前核真值对账复用——同采纳门（B1 completed / B2 映射 /
  // B3 单调）/同幂等快照采纳/同 exchangeGuard 收口语义（证据标准 = M4 实战口径）。
  const channelTurnStartedAt = Date.now()
  const adoptChannelFromKernelTruth = buildPullResume({
    dispatch,
    getState,
    sessionId: recoverySessionId,
    topicId,
    resolveMessageId: resolveChannelActiveId,
    kernelSessionId: () => resolveTurnKernelSessionId(getState, topicId, resolveChannelActiveId()),
    // 采纳成功 = 消息已由快照物化——回写标记防后续 fallback 重复物化/重复消息
    onAdopted: () => {
      materialized = true
    }
  })
  if (isConnectionRecoveryEnabled()) {
    connectionRecoveryCoordinator.register({
      sessionId: recoverySessionId,
      kind: 'channel',
      turnStartedAt: channelTurnStartedAt,
      isMessageActive: () => {
        if (!materialized) return true
        return isActiveAssistantStatus(getState().messages.entities[resolveChannelActiveId()]?.status)
      },
      kernelSessionId: () => resolveTurnKernelSessionId(getState, topicId, resolveChannelActiveId()),
      bridgeBaseUrl: () => getState().runtime?.bridgeBaseURL ?? null,
      // F17 R5 / P1（2026-10-07）：本地答复文本读取（终态后内容补平缺口判据输入）
      localText: () => {
        const m = getState().messages.entities[resolveChannelActiveId()]
        return m ? getMainTextContent(m) : ''
      },
      hadExecutionEvidence: () => channelHadEvidence,
      ensureKernelReady: async () => {
        await window.api.kernel.ensureReady()
      },
      onInterrupted: reportChannelInterrupted,
      onRecovered: reportChannelRecovered,
      onStopped: reportChannelStopped,
      pullResume: adoptChannelFromKernelTruth,
      onExhausted: ({ attempts, reason }) => {
        if (isTurnSentinelEnabled()) {
          logger.warn('F17 R5 recovery exhausted; terminal responsibility retained by R4 sentinel', {
            sessionId: recoverySessionId,
            attempts,
            reason
          })
          return
        }
        if (materialized && !isActiveAssistantStatus(getState().messages.entities[resolveChannelActiveId()]?.status)) {
          return
        }
        emitChannelConvergeError(buildRecoveryExhaustedError(reason, attempts))
      }
    })
  }
  const sentinel = startTurnSentinel({
    isMessageActive: () => {
      if (!materialized) return true
      const resolvedId = blockManager.resolveMessageId(assistantMessage.id)
      return isActiveAssistantStatus(getState().messages.entities[resolvedId]?.status)
    },
    kernelSessionId: () =>
      resolveTurnKernelSessionId(getState, topicId, blockManager.resolveMessageId(assistantMessage.id)),
    bridgeBaseUrl: () => getState().runtime?.bridgeBaseURL ?? null,
    onConverge: (reason) => {
      // F17 R5 / B3：先尝试 M4 断面续接（成功即 success）；失败/无证据再走 R4 收敛
      // F21 R14 案5（2026-10-11）：busy 回报 ⇒ 不 fallback（核在跑，继续 processing；
      // 防「合法长静默（等待子代理）+ 探针 blip」误报「回合中断」）。
      if (isConnectionRecoveryEnabled() && connectionRecoveryCoordinator.hasBinding(recoverySessionId)) {
        void connectionRecoveryCoordinator
          .tryResumeOnSentinel(recoverySessionId)
          .then((outcome) => {
            if (outcome === 'resumed' || outcome === 'settled' || outcome === 'busy') return
            channelFallbackConverge(reason)
          })
          .catch(() => channelFallbackConverge(reason))
        return
      }
      // R12 案2 (b)（2026-10-11）：无 M4 绑定（含绑定已被他路释放/未及注册）时，失败关闭
      // 收敛前仍先做一次核真值对账——核消息已收口（done）⇒ 按 success 采纳（不落「中断」
      // 错误块；对齐 M4 同采纳门）；对账失败/无证据/核 busy/采纳门不过 ⇒ 维持现
      // fail-closed 收敛（「断了必收敛」语义不变，真悬挂仍要能收敛）。
      // 消融边界：connectionRecovery='off' ⇒ 整段旁路（行为恒等 R4，消融契约不破）。
      if (!isConnectionRecoveryEnabled()) {
        channelFallbackConverge(reason)
        return
      }
      void reconcileKernelTruth({
        bridgeBaseUrl: getState().runtime?.bridgeBaseURL ?? null,
        kernelSessionId: resolveTurnKernelSessionId(getState, topicId, resolveChannelActiveId()),
        turnStartedAt: channelTurnStartedAt
      })
        .then(async (truth) => {
          if (truth.attribution === 'done') {
            const adopted = await adoptChannelFromKernelTruth(truth)
            if (adopted.ok) {
              logger.info('R12 案2: channel converge pre-check adopted kernel truth (no interrupt block)', {
                sessionId: recoverySessionId,
                reason
              })
              return
            }
          }
          channelFallbackConverge(reason)
        })
        .catch(() => channelFallbackConverge(reason))
    }
  })

  // F-K（2026-08-30 子会话正文替换渲染缺陷修复）：accumulate 必须 true——
  // 核事件流 text-delta 为真增量（u0_kernel_adapter 原样透传 opencode
  // message.part.delta），false 时每个 delta 单独覆盖块内容，子会话视图最终
  // 只剩最后一个字符（与本文件 L751 主会话发送路径既有修复同一缺陷的遗留孪生）。
  const adapter = new AiSdkToChunkAdapter(streamProcessorCallbacks, [], true, false)
  adapter
    .processStream({
      // F17 R6 / A（2026-10-07）：频道路径同款分帧揭示（clump 治理双路径覆盖）
      fullStream: withBurstReveal(stream),
      text: Promise.resolve('')
    })
    .catch((err) => {
      logger.error('Channel stream processing failed', err as Error)
    })
    .finally(() => {
      // F20 RT / D3（2026-10-12）：卸载 complete() 链——无条件清 → 守卫清（核 busy ⇒
      // 跳过清除 + 重排探针；不可达 ⇒ fail-open 立即清 + degraded 日志；详见守卫块注）
      void guardedClearTopicLoading(topicId)
    })

  // R12 案2 (a)（2026-10-11）：补产展示流自收口——状态与接线（判据/标定见
  // CHANNEL_REPLAY_PRESENTATION_SETTLE_MS 注）。replayPresentationOnly 仅对**新建**
  // 消息的流置真（复用活动消息的流归实质回合所有）；非补产帧一律撤销。
  let replayPresentationOnly = !existingActive
  let replaySettleTimer: ReturnType<typeof setTimeout> | null = null
  let channelStreamClosed = false
  const isReplayPresentationChunk = (chunk: TextStreamPart<Record<string, any>>): boolean =>
    chunk?.type === 'raw' &&
    (chunk as { rawValue?: { type?: string; restored?: boolean } }).rawValue?.type === 'subagent-start' &&
    (chunk as { rawValue?: { restored?: boolean } }).rawValue?.restored === true
  const cancelReplaySettle = (): void => {
    if (replaySettleTimer !== null) {
      clearTimeout(replaySettleTimer)
      replaySettleTimer = null
    }
  }
  const armReplaySettle = (): void => {
    if (replaySettleTimer !== null) clearTimeout(replaySettleTimer)
    replaySettleTimer = setTimeout(() => {
      replaySettleTimer = null
      if (channelStreamClosed || !replayPresentationOnly) return
      try {
        // 展示流自收口：合成 finish ⇒ success（哨兵随 complete 收兵 ⇒ 不再 D_div）；
        // 收口即标记 exchange guard（防迟到孤立帧经 getOrCreateStream 重建流）。
        exchangeGuard.markComplete(isAgentSessionTopicId(topicId) ? extractAgentSessionIdFromTopicId(topicId) : null)
        controller.complete()
      } catch (error) {
        logger.warn('R12 案2: replay presentation self-settle failed (non-fatal)', {
          topicId,
          error: String(error)
        })
      }
    }, CHANNEL_REPLAY_PRESENTATION_SETTLE_MS)
  }

  const controller: ChannelStreamController = {
    assistantMessageId: assistantMessage.id,
    get isClosed() {
      return channelStreamClosed
    },
    pushChunk(chunk: TextStreamPart<Record<string, any>>) {
      // C3（2026-12-09）：运行相位帧——只更新轻量相位 store（key=topicId），不得物化 assistant。
      if ((chunk as { type?: string }).type === 'eureka-agent-phase') {
        const p = chunk as unknown as { phase?: unknown; tools?: unknown; atMs?: unknown }
        setAgentRuntimePhase(topicId, {
          phase: typeof p.phase === 'string' ? p.phase : '',
          tools: Array.isArray(p.tools) ? p.tools.map((t) => String(t)) : [],
          atMs: typeof p.atMs === 'number' && Number.isFinite(p.atMs) ? p.atMs : Date.now()
        })
        return
      }
      // 任意可见输出帧到达 ⇒ 结束相位（terminal 另于 complete/error 清）。
      clearAgentRuntimePhase(topicId)
      // T9-B.4 UPC 身份观测点（冻结面连带登记①，变更档 20260927_模块0_UPC双路接入与rekey.md §二-②）：
      // adapter 丢弃身份且不在白名单，观测须在 chunk 入流前完成；'drop' = user 回声不开 assistant 块
      if (observeChunkIdentity(chunk, blockManager) === 'drop') return
      // F17 K-d：chunk 观测（执行证据/活动计时；init 结构帧不触计时）
      sentinel?.noteChunk(chunk)
      // F17 R5 / B4（M6 卡 A1）：非 raw init 帧 = 执行证据在场 ⇒ 关闭本回合自动重投资格
      if (!(chunk.type === 'raw' && (chunk as { rawValue?: { type?: string } }).rawValue?.type === 'init')) {
        channelHadEvidence = true
      }
      if (chunk.type === 'finish' || chunk.type === 'abort' || chunk.type === 'error') {
        hasTerminalChunk = true
        sentinel?.noteTerminalFrame() // 终态帧到达 ⇒ 清零计时（收兵）
      }
      // R12 案2 (a)：补产帧突发窗口维护——补产帧（且流为新建展示流）续窗；
      // 任何非补产帧 ⇒ 撤销（流归实质回合所有，既有终态链零变化）。
      if (isReplayPresentationChunk(chunk)) {
        if (replayPresentationOnly) armReplaySettle()
      } else {
        replayPresentationOnly = false
        cancelReplaySettle()
      }
      // F19 E5 / 5.1：未物化时缓冲/物化判定——内容帧同步物化（含 flush）后入流，
      // 非内容帧缓冲保序；user 回声 'drop' 已在上行过滤（回声不触物化）。
      if (!materialized) {
        if (isContentBearingChunk(chunk)) {
          materializeAssistant()
          streamController?.enqueue(chunk)
        } else {
          pendingChunks.push(chunk)
        }
        return
      }
      streamController?.enqueue(chunk)
    },
    complete() {
      // C3：terminal ⇒ 清相位（运行条消失）。
      clearAgentRuntimePhase(topicId)
      // R12 案2：幂等护栏（组件收口/补产自收口/迟到终态可并发抵达；重入 enqueue 已关流
      // 会抛「Invalid state」——早退保护；哨兵收兵/关闭语义恰一次）。
      if (channelStreamClosed) return
      channelStreamClosed = true
      cancelReplaySettle()
      // F17 K-d：控制器收口 = 终态路径（合成 finish 经 adapter 收口），哨兵收兵
      sentinel?.noteTerminalFrame()
      // R12 案2 (b)：fallback 收敛后迟到终态 ⇒ 先清理收敛错误块再收口（防错误卡残留）
      if (channelConvergenceErrorEmitted) cleanupChannelConvergenceErrors()
      // F19 E5 / 5.1：零内容回合（从未物化）零足迹收口——不补 finish（无消息可
      // 收口）、不执行 pending rekey（无本地 stub 可 rekey；map 写随之不发生）。
      if (!materialized) {
        streamController?.close()
        return
      }
      // T9-B.4 UPC：流尾 flush 未执行的 pending rekey（防流尾未执行）
      blockManager.flushPendingRekey()
      if (!hasTerminalChunk) {
        streamController?.enqueue({ type: 'finish' } as TextStreamPart<Record<string, any>>)
        hasTerminalChunk = true
      }
      streamController?.close()
    },
    error(err: Error) {
      // C3：terminal（错误）⇒ 清相位。
      clearAgentRuntimePhase(topicId)
      if (channelStreamClosed) return
      channelStreamClosed = true
      cancelReplaySettle()
      // F17 K-d：控制器级 error = 终态路径，哨兵收兵
      sentinel?.noteTerminalFrame()
      hasTerminalChunk = true
      // F19 E5 / 5.1：未物化回合的控制器级 error 零足迹吞没（组件 error 路径走
      // pushChunk({type:'error'}) ⇒ 内容帧 ⇒ 物化 + ERROR 块 fail-loud，不在此列）
      if (!materialized) {
        streamController?.close()
        return
      }
      streamController?.error(err)
    }
  }
  return controller
}
