import { loggerService } from '@logger'
import { ContentSearch, type ContentSearchRef } from '@renderer/components/ContentSearch'
// R9 P0（2026-10-27）：消息区局部错误边界——单块状态异常不再把整个主聊天交给全局边界。
import { ErrorBoundary } from '@renderer/components/ErrorBoundary'
import { QuickPanelProvider } from '@renderer/components/QuickPanel'
// F21 R14 E / 案6④（2026-10-11）：子会话运行标识共享呼吸点
import RunningPulse from '@renderer/components/RunningPulse'
import { useActiveAgent } from '@renderer/hooks/agents/useActiveAgent'
import { useAgents } from '@renderer/hooks/agents/useAgents'
import { useCreateDefaultSession } from '@renderer/hooks/agents/useCreateDefaultSession'
import {
  getSubagentKindColor,
  selectDelegatedSubagentBlocks,
  toDelegatedView,
  useDelegatedSubagentBlocks,
  type DelegatedView
} from '@renderer/hooks/agents/useDelegatedSubagentBlocks'
import { useRuntime } from '@renderer/hooks/useRuntime'
import { useNavbarPosition, useSettings } from '@renderer/hooks/useSettings'
import { useShortcut } from '@renderer/hooks/useShortcuts'
import { useShowTopics } from '@renderer/hooks/useStore'
import { shallowEqual } from 'react-redux'
import { useSessionMergeMapReconcile } from '@renderer/hooks/agents/useSessionMergeMapReconcile'
import { useRunningChildSessions } from '@renderer/hooks/agents/useSubagentRunning'
import {
  installTerminalRecordBridge,
  useClusterTreeActions
} from '@renderer/pages/agents/hooks/useClusterTreeActions'
import { persistDelegationBlockFields } from '@renderer/services/delegationAbort'
import { EVENT_NAMES, EventEmitter } from '@renderer/services/EventService'
// f14 SB2 / E54：唯一状态机——「是否运行中/是否收口」一律经其派生投影（删除就地 `=== WRITING` 判定源）
// f14 SB2b / E54 补强：注册表**读取面**接线（对账/清理）——消除「只写不读」
import {
  blockStatusOfState,
  coerceLegacyState,
  DEFAULT_STALE_MAX_AGE_MS,
  deriveProjections,
  isActiveBlockStatus,
  mapMadokaStatus,
  readR166C2,
  subagentStateRegistry
} from '@renderer/services/subagent/subagentState'
// f14 SB6 / E45：委派条文案与视觉标记**按 role 查表**（禁止就地硬编码治理措辞/视觉）
import { accentForRole, delegatedRunningTextKey, iconForRole, roleOfSubagent } from '@renderer/services/subagent/subagentVisual'
// W2（2026-12-15）：新 run 证据（resumed 帧 / 权威 running）与 terminal fact 失活判定
import {
  currentRunStartOf,
  latestTerminalFactOf,
  noteRunStartEvidence,
  resumedRunActiveAtOf,
  rotateRunIdentityForNewRun,
  supersedeTerminalFactForNewRun
} from '@renderer/services/subagent/terminalFacts'
// f14 SB5 / E39：视图语义 = navPath（根→…→当前）的纯函数——取代 H2 单指针模型
import { popNavPath, resetNavPath, resolveSessionView, tryPushNavPath } from '@renderer/services/subagent/navPath'
// F19 E4 / 4.3：渲染期 nav 摘要登记（视图切换 vs 真实卸载的判定源）
import { setNavDigest } from '@renderer/services/subagent/sessionFlowIdempotency'
import { useAppDispatch, useAppSelector } from '@renderer/store'
import { updateOneBlock } from '@renderer/store/messageBlock'
// F20 B6-2b / C1-1b（2026-10-07）：子视图节点停同样登记半终止态 intent（呈现层上下文）
import { markSubagentStopIntents } from '@renderer/store/subagentStopIntent'
import type { SubagentMessageBlock } from '@renderer/types/newMessage'
import { MessageBlockStatus } from '@renderer/types/newMessage'
import { cn } from '@renderer/utils'
import { buildAgentSessionTopicId } from '@renderer/utils/agentSession'
import { Alert, message, Spin } from 'antd'
import { ArrowLeft, ChevronDown, ChevronUp, EyeOff, RotateCcw, Shield, ShieldCheck, Square } from 'lucide-react'
import { AnimatePresence, motion } from 'motion/react'
import type { PropsWithChildren } from 'react'
import React, { startTransition, useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { useHotkeys } from 'react-hotkeys-hook'
import { useTranslation } from 'react-i18next'
import styled from 'styled-components'

import { PinnedTodoPanel } from '../home/Inputbar/components/PinnedTodoPanel'
import ChatNavigation from '../home/Messages/ChatNavigation'
import NarrowLayout from '../home/Messages/NarrowLayout'
import AgentChatNavbar from './components/AgentChatNavbar'
import AgentSessionInputbar from './components/AgentSessionInputbar'
import AgentSessionMessages from './components/AgentSessionMessages'
import Sessions from './components/Sessions'
// S4.5 T7：U6 真呈现与 F-H 裁决中心（DelegatedRunningBar 同槽位——消息区下方）
import { U6AdjudicationCenter } from './components/u6/U6AdjudicationCenter'
import { U6QuestionCardList } from './components/u6/U6QuestionCardList'
import { U6SignalPresenter } from './components/u6/U6SignalPresenter'
// S4.5 T10：B6 重喂 UX 显式标记（前会话阻塞横幅——会话页顶部）
import { AwaitingElsewhereBanner } from './components/u6/AwaitingElsewhereBanner'
// f13 T7.5/D6 裁决：awaiting 状态条 reload 重建（账本反查轮询——D-B5-2）
import { useU6AwaitingRecovery } from './components/u6/useU6AwaitingRecovery'

import { GOV_BLOCK_CLASS, GOV_VISUAL } from '@ide-panel/governance'
// S4.5 T13：C1 IDE 面板 Dock（同窗右侧可折叠——对话流为宿主，面板为协同面）
import { IdePanelDock } from './idePanelHost'

const logger = loggerService.withContext('AgentChat')

// E51-c 补全：还原残块判据的时间余量（`RESTORE_GRACE_MS`）。
// 标定依据（可复算）：①实时建块 → 入投影延迟为亚秒级（run_C1.json events：建块
// `upsertOneBlock` 与引用入列相邻帧差 ≈7ms，即 perf 94395→94402），60s 为其 ≥10^3 量级余量；
// ②须远小于 subagentState 的 30min 陈旧窗（DEFAULT_STALE_MAX_AGE_MS，30×）；
// ③与批次5 器械 V-C1=60s 同量级便于对照。
// 语义：非终态块「首见时刻 − createdAt > 60s」⇒ 非本回合实时建块（被还原/回灌）⇒ 孤立残块。
// F19 E2 / 3.3：导出供判据测试参数化对照（阈值显式可配的生价值）。
export const RESTORE_GRACE_MS = 60_000

// ============ F19 E2（Task 3，2026-10-05）：滞留「正在委派」收敛 ============
// 变更档：20261005_模块0_F19E2滞留正在委派收敛.md；spec §四 E2.1 四子因。

// E2 / 3.1+3.2：自愈反查冷却窗（同块两次反查最小间隔 = 周期反查周期）。
// 标定依据（可复算）：反查链路最坏单次时延 = 治理 HTTP 超时 5s
// （GOVERNANCE_HTTP_TIMEOUT_MS 默认，主进程 EurekaAgentService.ts）+ task 分流核 busy
// 反查 5s ⇒ 实测底噪上限 10s；×1.5 安全系数 = 15s。挂载时在跑、随后核收口而 finish
// 帧丢失（per-invoke SSE 回合结束即丢，子因①）的委派，最迟 ~2×15s 内被下一轮反查收口
// （窗口 = 周期 + 单次时延）。
export const SELF_HEAL_LOOKUP_COOLDOWN_MS = 15_000

// E2 / 3.3：运行证据保鲜期（G1 守护扩展——长跑 live 块防 T1 误清）。
// 标定：冷却 15s ×2（一个周期错过后下一周期必复验）= 30s；证据过期即恢复 T1 兜底
// 资格（核不可达时不阻塞兜底收口——fail-loud 既有语义保持）。
export const RUNNING_EVIDENCE_FRESH_MS = 2 * SELF_HEAL_LOOKUP_COOLDOWN_MS

// W2（2026-12-15）：自愈环「权威状态不可判定」（ok:false / status 缺省 / 词表外 null）的
// 有界处理——连续 N 次不可判定后显式结算为第三态 UNKNOWN（不永久 running；不伪造成功/失败）。
export const INCONCLUSIVE_RESULT_LIMIT = 4

/**
 * GAP-6（2026-12-15）：正向新 run 证据的新鲜窗（5min —— 比 SAME_ROUND_FRESH_MS 更短）。
 * 逻辑：resumed/fact.supersededAt/runStart/registry-running 仅作为「近期发生的新 run 证据」放行
 * 超 30min 窗的终态块；证据过期后 positiveNewRun 必失效，避免终态块因陈旧 supersededAt 被
 * 授权反查环永久每 15s 查询（无限时长 churn）。
 */
export const POSITIVE_NEW_RUN_EVIDENCE_FRESH_MS = 5 * 60 * 1000

/**
 * ADV-1（2026-12-15）：权威 running 新 run 证据记录（有界/安全）。
 * - 不得由旧 fact 的未来 endedAt 推导无界未来 runStart（runStart 固定取 now）；
 * - 旧 currentRunId 轮换注销为已终态（新 run 的 finish 可建新身份、旧 run 帧按 stale 忽略）；
 * - 对未 superseded 旧 fact（含未来 endedAt 异常 fact）用既有强制失活原语标记历史，
 *   禁止其压制后续真实终态 fact。
 */
const recordAuthorityRunningNewRunEvidence = (childSessionId: string): void => {
  const now = Date.now()
  rotateRunIdentityForNewRun(childSessionId)
  noteRunStartEvidence(childSessionId, now, 'authority-running')
  supersedeTerminalFactForNewRun(childSessionId, 'authority-running')
}

// W3（2026-12-15）：委派运行条三态（单行摘要 / 展开列表 / 隐藏）会话内记忆。
export type DelegatedRunningBarLevel = 'summary' | 'list' | 'hidden'

export const delegatedRunningLevelKey = (sessionId: string): string =>
  `eureka.delegated-running-bar.level:${sessionId}`

export const readDelegatedRunningLevel = (
  sessionId: string | null | undefined
): DelegatedRunningBarLevel => {
  try {
    if (!sessionId || typeof sessionStorage === 'undefined') return 'summary'
    const raw = sessionStorage.getItem(delegatedRunningLevelKey(sessionId))
    return raw === 'list' || raw === 'hidden' ? raw : 'summary'
  } catch {
    return 'summary'
  }
}

export const writeDelegatedRunningLevel = (
  sessionId: string | null | undefined,
  level: DelegatedRunningBarLevel
): void => {
  try {
    if (!sessionId || typeof sessionStorage === 'undefined') return
    sessionStorage.setItem(delegatedRunningLevelKey(sessionId), level)
  } catch {
    /* storage 不可用：仅内存态 */
  }
}

export const resetDelegatedRunningBarLevel = (sessionId?: string | null): void => {
  try {
    if (!sessionId || typeof sessionStorage === 'undefined') return
    sessionStorage.removeItem(delegatedRunningLevelKey(sessionId))
  } catch {
    /* ignore */
  }
}

const terminalBlockStatusOf = (
  to: 'succeeded' | 'failed' | 'cancelled'
): MessageBlockStatus =>
  to === 'cancelled'
    ? MessageBlockStatus.CANCELLED
    : to === 'failed'
      ? MessageBlockStatus.FAILED
      : MessageBlockStatus.DONE

// F21 R11 #3（2026-10-10 人类裁决，登记档 20261010_模块0_F21六轮不通过问题登记与
// R11调研定位.md §2.2 机制B）：T2「还原残块」结算的**同回合新鲜度保护窗**（导出供测试）。
//
// 语义：`block.createdAt` 距 now < 30min 的活跃块**不走 T2 结算**——同回合真实委派
// （本回合 task/治理 spawn）的 createdAt 必然新鲜，T2 把「晚到出现 + 首见滞后 >60s
// grace」的 fresh 块判为「还原/历史重放」即误判（Dexie 实证 2026-10-10：「改写三国
// 奇葩结局」块 17:48:40 真实本回合 task 委派、核侧 17:48:49 已收口，却被结算为
// 历史重放未判定）。历史重放块按定义是**旧会话回灌**（小时/天级）。
//
// 标定（可复算）：与 subagentState 陈旧窗 DEFAULT_STALE_MAX_AGE_MS（30min）同量级
// 取同值——同回合窗口内的块交给**反查对账**（getGovernanceChildStatus：核侧已收口
// ⇒ done/failed 真终态）收敛，而非 T2 时间判据一刀切；与 RESTORE_GRACE_MS（60s）
// 相比是保守宽放。超窗（createdAt 距 now ≥30min）后 T2/T1 兜底恢复资格（E51-c 原
// 契约对真正陈旧残块不变）。副作用边界：fresh 残块的收敛最迟延迟至 30min（T1/T2
// 兜底），期间反查持续可用——「恒 writing ⇒ r2 提交锁」的 E51-c 病灶不会复发（锁
// 判定读 subagentStateRegistry 投影，反查收敛照常驱动）。
export const SAME_ROUND_FRESH_MS = DEFAULT_STALE_MAX_AGE_MS

/** E2 / 3.3：T2 还原残块清理判据的纯函数入参块（阈值显式可配——测试可注入任意 grace）。 */
export interface RestoredResidueSweepBlockLike {
  id: string
  childSessionId?: string | null
  createdAt?: string
  status?: string | null
}

/** T2 判据上下文：`restoreGraceMs` 为显式可配阈值（生产 = RESTORE_GRACE_MS；消融 = Infinity ⇒ T2 永不命中，仅余 T1 兜底——spec §7.3 降级路径判据级落点）。 */
export interface RestoredResidueSweepContext {
  now: number
  firstNonEmptyMs: number
  restoreGraceMs: number
  /**
   * F21 R11 #3：同回合新鲜度保护窗（生产 = SAME_ROUND_FRESH_MS 30min；消融/反事实
   * = 0 ⇒ R11 保护拆除，复现修前「fresh 晚到块被 T2 误结算」红侧）。显式可配与
   * restoreGraceMs 同纪律（阈值显式可配 + 消融两跑制）。
   */
  sameRoundFreshMs: number
  firstSeenOf: (blockId: string) => number | undefined
  /** registry 终态保护查表（succeeded/failed/cancelled 跳过——与 T1 reconcile 同语义）。 */
  registryStateOf: (registryKey: string) => string
}

export interface RestoredResidueSweepHit {
  blockId: string
  registryKey: string
}

/**
 * E2 / 3.3（2026-10-05）：T2「本轮新落/还原孤立残块」清理判据——纯函数化。
 *
 * 语义逐字保持 E51-c 补全既有契约（L1a/L1b/G1b 为回归网）：
 *   命中 = isActive（非终态）∧ isLateAppearance（首见晚于首个非空渲染——G1 守护：
 *   挂载即在场的长跑 live 块不受 T2）∧ isRestored（首见晚于 createdAt 超 grace）
 *   ∧ 非终态保护（registry 终态不重结算；unknown 可逆允许重申）。
 * 阈值 `restoreGraceMs` 显式参数化：生产恒为 RESTORE_GRACE_MS（60s 既有标定）；
 * 消融/降级注入 Infinity ⇒ T2 永不命中（仅余 T1 30min 兜底）。
 *
 * F21 R11 #3（2026-10-10）：新增**同回合新鲜度保护**——`now − createdAt <
 * sameRoundFreshMs`（生产 30min）的块**不入扫**（continue）：同回合真实委派
 * createdAt 必然新鲜，晚到出现 ≠ 历史重放（Dexie 实证三国块误判链，见
 * SAME_ROUND_FRESH_MS 注）；fresh 块的收敛交给反查对账（核侧真相），超窗后
 * T2/T1 兜底资格恢复。消融注入 0 ⇒ 保护拆除（红侧两跑制）。
 */
export function computeRestoredResidueSweep(
  blocks: RestoredResidueSweepBlockLike[],
  ctx: RestoredResidueSweepContext
): RestoredResidueSweepHit[] {
  const hits: RestoredResidueSweepHit[] = []
  for (const block of blocks) {
    if (!isActiveBlockStatus(block.status)) continue
    const firstSeen = ctx.firstSeenOf(block.id)
    if (firstSeen === undefined) continue
    const createdMs = block.createdAt ? Date.parse(block.createdAt) : Number.NaN
    // R11：同回合新鲜度保护——createdAt 距 now 在保护窗内的活跃块不入扫（缺
    // createdAt/不可解析 = 不新鲜口径，保护不生效，维持既有兜底资格）。
    if (Number.isFinite(createdMs) && ctx.now - createdMs < ctx.sameRoundFreshMs) continue
    const isLateAppearance = firstSeen > ctx.firstNonEmptyMs
    const isRestored = Number.isFinite(createdMs) && firstSeen - createdMs > ctx.restoreGraceMs
    if (!isLateAppearance || !isRestored) continue
    const registryKey = block.childSessionId ?? block.id
    const currentState = ctx.registryStateOf(registryKey)
    if (currentState === 'succeeded' || currentState === 'failed' || currentState === 'cancelled') continue
    hits.push({ blockId: block.id, registryKey })
  }
  return hits
}

/**
 * F21 R11 #3（2026-10-10）：自愈反查资格谓词——反查发起循环与周期驱动 effect 的
 * **同源判定**（修前两处就地谓词口径分叉风险）。资格 = 带归属 ∧（活跃块【E2 既有
 * 契约】∨ 同回合新鲜第三态块【UNKNOWN ∧ createdAt 距 now < SAME_ROUND_FRESH_MS——
 * restored 误判出生即 UNKNOWN 的收口缺口，见 runHygienePass 反查段注】）。
 * reconciledRef 终态记账不在此判（调用方各自先行检查，语义与修前一致）。
 */
const isSelfHealLookupEligible = (block: {
  status?: string | null
  childSessionId?: string | null
  createdAt?: string
}): boolean => {
  if (!block.childSessionId) return false
  if (isActiveBlockStatus(block.status)) return true
  if (block.status === MessageBlockStatus.UNKNOWN) {
    const createdMs = block.createdAt ? Date.parse(block.createdAt) : Number.NaN
    return Number.isFinite(createdMs) && Date.now() - createdMs < SAME_ROUND_FRESH_MS
  }
  return false
}

/**
 * F20 批3 D-3（2026-10-12，变更档 20261012_模块8_F20子会话委派态修复批.md）：**权威降级
 * 重开资格谓词**——已结算块（task/restored 路径 settle 成 done/success/failed/error）∧ 有
 * 归属 ∧ 同回合新鲜窗（createdAt 距 now < freshMs，生产 = SAME_ROUND_FRESH_MS 30min——与
 * R11 #3 同源语义：fresh 块的收敛归反查对账；陈旧块不入扫 ⇒ churn 有界）。
 *
 * 动机（主档 §六 P0）：kernel 假 idle 窗（孙辈 spawn→runner-busy，实测 85~92s）内 task 分流
 * ③ 误报 succeeded ⇒ 块被 settle 终态后 `reconciledRef` 永锁（:389）+ 既有资格谓词排除终态块
 * ⇒ 永不复查 ⇒ 错误终态锁死。本谓词放行这些块进入反查环（冷却节流照旧），由权威 running
 * 信号触发降级重开（仅权威源门控，非任意降级——见 runHygienePass 结果分支）。
 *
 * F20 批4 R-1/B4（2026-10-13，主档 §三 P0-B4 + §六 FV-3a 证伪）：资格集**纳入 UNKNOWN**——
 * restored 出生/churn 重铸的第三态块（无人观看窗丢帧 ⇒ R4a 补产无状态戳 ⇒ 诞生即 UNKNOWN）
 * 对权威 running 同样需要重开手法；修前仅 {DONE,SUCCESS,FAILED,ERROR} ⇒ UNKNOWN ⇒ 合法
 * 重开手法（registry.remove+ingest）不可达 ⇒ 栖息至真终态到达。新鲜窗约束同源保持
 * （陈旧 UNKNOWN 不入扫——churn 有界）。
 */
export const isAuthorityReopenCandidateStatus = (status?: string | null): boolean =>
  status === MessageBlockStatus.DONE ||
  status === MessageBlockStatus.SUCCESS ||
  status === MessageBlockStatus.FAILED ||
  status === MessageBlockStatus.ERROR ||
  // F20 批4 B4：UNKNOWN 纳入资格面（同受新鲜窗约束）
  status === MessageBlockStatus.UNKNOWN ||
  // W2（2026-12-15）：CANCELLED 同属已结算终态，权威 running/新 run 证据到达时须可重开
  status === MessageBlockStatus.CANCELLED

export const isAuthorityReopenEligible = (
  block: {
    status?: string | null
    childSessionId?: string | null
    createdAt?: string
  },
  now: number = Date.now(),
  freshMs: number = SAME_ROUND_FRESH_MS
): boolean => {
  if (!block.childSessionId) return false
  if (!isAuthorityReopenCandidateStatus(block.status)) return false
  const createdMs = block.createdAt ? Date.parse(block.createdAt) : Number.NaN
  return Number.isFinite(createdMs) && now - createdMs < freshMs
}

/**
 * W2（2026-12-15）：正向新 run 证据判定（resumed 帧经 noteRunIdEvidence/noteRunStartEvidence
 * 写入，或权威 running 已把 registry 驱动回运行态 / 块回 WRITING）。用于：
 *  - 解锁 authorityConfirmedRef（权威终态证实后若出现新 run 证据须可再查/重开）；
 *  - 放行超 30min 新鲜窗的已结算块（正证据不被时间窗锁死；无证据的陈旧块仍不入扫，
 *    RED-1e churn 有界语义保持）。
 */
export const hasPositiveNewRunEvidenceForBlock = (
  block: {
    status?: string | null
    childSessionId?: string | null
    createdAt?: string
  },
  now: number = Date.now(),
  freshMs: number = POSITIVE_NEW_RUN_EVIDENCE_FRESH_MS
): boolean => {
  if (!block.childSessionId) return false
  // 活跃块本身即「正在运行」证据（常规自愈面；不属于 GAP-6 的陈旧 superseded 无限解锁源）。
  if (isActiveBlockStatus(block.status)) return true
  const isFresh = (ms: number | null | undefined): boolean =>
    typeof ms === 'number' && Number.isFinite(ms) && now - ms < freshMs
  const fact = latestTerminalFactOf(block.childSessionId)
  // GAP-6：supersededAt 必须新鲜（修前仅判非空 ⇒ 陈旧 supersede 永久放行 open-ended 反查）。
  const supersededMs = fact?.supersededAt ? Date.parse(fact.supersededAt) : Number.NaN
  if (Number.isFinite(supersededMs) && isFresh(supersededMs)) return true
  // resumed 新 run 标记时间（GAP-4 新增）在新鲜窗内亦为正向证据。
  if (isFresh(resumedRunActiveAtOf(block.childSessionId))) return true
  const knownRunStart = currentRunStartOf(block.childSessionId)
  if (knownRunStart !== null && isFresh(knownRunStart)) {
    const createdMs = block.createdAt ? Date.parse(block.createdAt) : Number.NaN
    const endedMs = fact?.endedAt ? Date.parse(fact.endedAt) : Number.NaN
    if (Number.isFinite(endedMs) && knownRunStart > endedMs) return true
    if (Number.isFinite(createdMs) && knownRunStart > createdMs) return true
  }
  if (subagentStateRegistry.has(block.childSessionId)) {
    const record = subagentStateRegistry.get(block.childSessionId)
    if (deriveProjections(record.state).isRunning && isFresh(record.asOf)) return true
  }
  return false
}

/**
 * W4（2026-12-15）：runHygienePass 落库 fallback 的 topicId 按块归属解析——
 *  - metadata.topicId 非空 ⇒ 保留原值（不得被根 topic 覆盖）；
 *  - 根 delegatedBlocks 块 ⇒ 根 topic；
 *  - 子视图 viewed 块 ⇒ 子会话 topic（不再错标到根 topic）。
 */
export const resolveDelegationBlockTopicId = (
  block: { id?: string; metadata?: Record<string, unknown> | null },
  ctx: {
    rootTopicId: string | null
    viewedTopicId?: string | null
    rootBlockIds?: ReadonlySet<string> | null
  }
): string | null => {
  const metaTopicId =
    block.metadata && typeof block.metadata.topicId === 'string' && block.metadata.topicId.trim() !== ''
      ? block.metadata.topicId
      : null
  if (metaTopicId) return metaTopicId
  const inRoot = ctx.rootBlockIds && block.id ? ctx.rootBlockIds.has(block.id) : false
  if (!ctx.rootBlockIds) return ctx.rootTopicId ?? ctx.viewedTopicId ?? null
  if (inRoot) return ctx.rootTopicId ?? ctx.viewedTopicId ?? null
  return ctx.viewedTopicId ?? ctx.rootTopicId ?? null
}

/** W4（2026-12-15）：直接子代守卫——parentSessionId 非空且不等于当前会话则排除；未归属保留旧行为。 */
const isDirectChildDelegationBlock = (
  block: { parentSessionId?: string | null },
  activeSessionId: string | null | undefined
): boolean => {
  const parent = typeof block.parentSessionId === 'string' ? block.parentSessionId.trim() : ''
  if (!parent) return true
  if (!activeSessionId) return true
  return parent === activeSessionId
}

/** F20 批3 D-3：viewedDelegatedBlocks 的稳定空引用（子视图缺席时选择器返回值——shallowEqual 前提）。 */
const EMPTY_AUTHORITY_BLOCKS: SubagentMessageBlock[] = []

/**
 * F702 D6（面-D）：canonical terminal 消费的**生产装配点**（人类 2026-11-26 裁决 U-1=A）。
 *
 * 在既有序时反查收口点旁路获取 V2 `SessionStateView`（`window.api.agentSessionStream.getKernelSessionState`，
 * F701-a INT-W13 HOST **既有通路**，不新建桥/主进程/IPC），交 `subagentStateRegistry.ingestCanonicalTerminal`
 * 走 runId 门落终态（非 settling；fail-closed 不冒充终态）。
 *
 * 回退（legacy）：删除收口点调用行即回到 D6 前语义（`ingestCanonicalTerminal` 为纯附加 API）。
 */
export const probeCanonicalTerminalIngest = (childSessionId: string, at?: number): void => {
  const streamApi = (
    window as {
      api?: {
        agentSessionStream?: {
          getKernelRunningState?: (
            id: string
          ) => Promise<
            { running?: boolean; kernelSessionId?: string; source?: string } | null | undefined
          >
          getKernelSessionState?: (
            id: string
          ) => Promise<{ ok: true; data: Record<string, unknown> } | { ok: false; error: string; code?: string }>
        }
      }
    }
  ).api?.agentSessionStream
  const getKernelSessionState = streamApi?.getKernelSessionState
  if (typeof getKernelSessionState !== 'function') return
  const resolveKernelId = streamApi?.getKernelRunningState
  const run = async (): Promise<void> => {
    let kernelSessionId = childSessionId
    if (typeof resolveKernelId === 'function') {
      // W2（2026-12-15）：/state 只认核会话 id —— 先用既有 getKernelRunningState 解析
      // kernelSessionId；取不到保持 fail-closed 跳过（不拿 cherry id 发 404 噪声请求）。
      try {
        const probe = await resolveKernelId(childSessionId)
        const resolved =
          probe && typeof probe.kernelSessionId === 'string' && probe.kernelSessionId.trim() !== ''
            ? probe.kernelSessionId
            : null
        if (!resolved) {
          logger.debug('F702 D6：kernelSessionId 不可解析（fail-closed 跳过 canonical terminal 探针）', {
            childSessionId
          })
          return
        }
        kernelSessionId = resolved
      } catch (error) {
        logger.warn('F702 D6：getKernelRunningState 解析失败（fail-soft 跳过）', {
          childSessionId,
          error: error instanceof Error ? error.message : String(error)
        })
        return
      }
    }
    const res = await getKernelSessionState(kernelSessionId)
    if (!res || res.ok !== true || !res.data) return
    try {
      subagentStateRegistry.ingestCanonicalTerminal(childSessionId, res.data, at)
    } catch (error) {
      logger.warn('F702 D6：canonical terminal ingest 失败（fail-closed 不冒充终态）', {
        childSessionId,
        kernelSessionId,
        error: error instanceof Error ? error.message : String(error)
      })
    }
  }
  void run().catch(() => undefined)
}

const AgentChat = () => {
  const { t } = useTranslation()
  const { messageNavigation, messageStyle, topicPosition } = useSettings()
  const { showTopics, setShowTopics } = useShowTopics()
  const { chat } = useRuntime()
  const { activeAgentId, activeSessionIdMap, isMultiSelectMode } = chat
  const activeSessionId = activeAgentId ? activeSessionIdMap[activeAgentId] : null
  // undefined = session not yet initialized, null = initialized but no sessions
  const isSessionInitialized = !activeAgentId || activeAgentId in activeSessionIdMap
  const { agent: activeAgent, isLoading: isAgentLoading } = useActiveAgent()
  const { isLoading: isAgentsLoading, agents } = useAgents()
  const { createDefaultSession } = useCreateDefaultSession(activeAgentId)

  // Don't show select/create alerts while data is still loading
  // apiServerRunning is guaranteed by AgentPage guard
  const isInitializing =
    isAgentsLoading || isAgentLoading || !isSessionInitialized || !agents || (!activeAgentId && agents.length > 0)

  const showRightSessions = topicPosition === 'right' && showTopics && !!activeAgentId

  const dispatch = useAppDispatch()
  const delegatedBlocks = useDelegatedSubagentBlocks(activeAgentId)
  // f14 SB2b / E54 补强：运行中委派经**唯一状态机投影**读取（生产读面，订阅式收敛）；
  // 无 childSessionId 的块（未归属占位）回退纯函数口径（向后兼容）。
  // R16.6 C2（H-2，default OFF）：root 消费面按 node selector 订阅（`readR166C2()=false` 时
  // 第二参数为 false ⇒ 与原调用逐字等价；回滚 = 删去第二参数即可）。
  const runningChildIds = useRunningChildSessions(delegatedBlocks, readR166C2())
  // f39 W7-3：root human / 非根 record 的 main→renderer 投递（与 IPC 返回路径共用投影）。
  const { terminateNode } = useClusterTreeActions(activeSessionId ?? '')
  useEffect(() => installTerminalRecordBridge(), [])
  // B3 P0-1 data_0005：消费会话合并映射快照——被删行 topicId 的 Dexie 缓存重指主行
  useSessionMergeMapReconcile()

  // ── F21 R15 Lane A（2026-10-11）：切会话点击路径——消息区挂载外移一拍 ──
  // 立案：test_reports/f21/r15/m1/REPORT.md（LoAF：`DIV#root.onclick` 181–300ms = 点击主犯）
  // + 本批修前复测（r15a_profile_before_v2_171158.json：root.onclick 570ms/574ms 长任务）。
  // 语义：activeSessionId 变化的**紧急提交只更新外壳**（侧栏高亮/导航/输入框即时=可视反馈）；
  // 消息区经 rAF → `startTransition` 在下一帧换挂（大子树重渲移出点击任务、可中断），
  // 元素经 useMemo 记忆化 ⇒ 紧急提交按元素身份 bailout（旧消息子树零重渲）。
  // 边界：首挂载（null→首个会话）不延后（无旧子树可保，防空窗）；remount/key 语义不变
  // （仅推迟一帧）；nav digest 渲染期登记保持在紧急提交内（早于延迟卸载，F19 E4 语义不变）；
  // 遮挡态 rAF 节流下切换落点最迟 ~1s 级（与既有 rAF 面同特性，登记于变更档）。
  // 实测定量（本批 AB 消融，同条件对照）：root.onclick 343ms→131ms（-62%）、
  // 点击→侧栏高亮 357ms→150ms（-58%）；消息区换挂转入延迟 pass（+~230ms 后落位）。
  const [displaySessionId, setDisplaySessionId] = useState<string | null>(activeSessionId)
  useEffect(() => {
    if (displaySessionId === activeSessionId) return
    if (displaySessionId === null) {
      // 首挂载：直接落位（无旧消息子树可保——不引入空窗/闪烁）
      setDisplaySessionId(activeSessionId)
      return
    }
    const raf = requestAnimationFrame(() => {
      startTransition(() => setDisplaySessionId(activeSessionId))
    })
    return () => cancelAnimationFrame(raf)
  }, [activeSessionId, displaySessionId])
  // 渲染用会话 id：首挂载窗口 displaySessionId 仍为 null 时直接用 active（防空白）；
  // 其余场景 = displaySessionId（延迟值）。元素记忆化 = 紧急提交整树 bailout 的承重面。
  const messagesSessionId = displaySessionId ?? activeSessionId
  const mainMessagesElement = useMemo(() => {
    // 本 hook 位于下方早退守卫之前 ⇒ 局部显式收窄（守卫处才收窄；TS 不跨 return 传播）
    if (messagesSessionId === null || !activeAgentId) return null
    return (
      // R9 P0（2026-10-27）：只包消息区（不是整个 AgentChat）。key 随会话变化重置边界，
      // 避免上一会话的 fallback 残留；默认内联 alert，不自动整页 reload。
      <ErrorBoundary key={messagesSessionId}>
        <AgentSessionMessages key={messagesSessionId} agentId={activeAgentId} sessionId={messagesSessionId} />
      </ErrorBoundary>
    )
  }, [messagesSessionId, activeAgentId])

  // O-3 修复（2026-08-24）：委派运行期间主线程运行态指示。wait=false 异步设计下
  // 主 turn 已结束、页面回到 idle，用户会误判「会话终止」；有 WRITING 委派块时
  // 在输入框上方显示常驻状态条（可点击进入子会话视图），委派收口后自动消失。
  // f14 SB2 / E54：运行态判定派生自唯一状态机（原 `b.status === WRITING` 为 E54 违规定判源 #4）
  // f14 SB2b / E54 补强：改读状态机**投影**（注册表读取面）
  const runningDelegated = (() => {
    const seen = new Set<string>()
    return delegatedBlocks.filter((b) => {
      // W4 显式直接子守卫：孙辈/旁系块（parentSessionId 非空且 ≠ 当前会话）不进根 bar。
      if (!isDirectChildDelegationBlock(b, activeSessionId)) return false
      const active = b.childSessionId ? runningChildIds.has(b.childSessionId) : isActiveBlockStatus(b.status)
      if (!active) return false
      // RG-14（2026-12-15）：同 child 多块按 childSessionId 去重（无 child 按块 id），
      // bar 计数/条目与唯一 running 集合同口径。
      const dedupKey = b.childSessionId ?? b.id
      if (seen.has(dedupKey)) return false
      seen.add(dedupKey)
      return true
    })
  })()
  // W3：默认单行摘要；按会话键控记忆展开/隐藏（仅会话内/批次内）。
  const [delegatedBarLevel, setDelegatedBarLevel] = useState<DelegatedRunningBarLevel>(() =>
    readDelegatedRunningLevel(activeSessionId)
  )
  useEffect(() => {
    setDelegatedBarLevel(readDelegatedRunningLevel(activeSessionId))
  }, [activeSessionId])
  // RG-15（2026-12-15）：仅在真批次 0→N→0 归零时复位偏好；首次空 registry/刷新新挂载不得清掉 hidden/list。
  const hadRunningDelegatedRef = useRef(false)
  const lastDelegatedBarSessionRef = useRef(activeSessionId)
  useEffect(() => {
    const switched = lastDelegatedBarSessionRef.current !== activeSessionId
    if (switched) {
      lastDelegatedBarSessionRef.current = activeSessionId
      hadRunningDelegatedRef.current = false
    }
    if (runningDelegated.length > 0) {
      hadRunningDelegatedRef.current = true
      return
    }
    if (!switched && hadRunningDelegatedRef.current) {
      hadRunningDelegatedRef.current = false
      resetDelegatedRunningBarLevel(activeSessionId)
      setDelegatedBarLevel('summary')
    }
  }, [runningDelegated.length, activeSessionId])
  const changeDelegatedBarLevel = useCallback(
    (level: DelegatedRunningBarLevel) => {
      setDelegatedBarLevel(level)
      writeDelegatedRunningLevel(activeSessionId, level)
    },
    [activeSessionId]
  )

  // S3b 回传修复（2026-08-21）：委派块自愈收口。subagent-finish 帧经 per-invoke
  // SSE 订阅投递，回合结束后发布会丢失，委派块因此可能永久 WRITING；此处对
  // WRITING 且带 childSessionId 的委派块反查 Madoka 事务状态（主进程→桥接），
  // 已到终态则置 DONE/FAILED 并展示结论（decision），落 Dexie 持久化。
  // 已终态的块记入 reconciledRef 避免重复反查；仍在执行的块不记，渲染循环
  // 下次触发时自然重试（终态后由本 effect 收口，不依赖 SSE 时序）。
  //
  // F19 E2 / 3.1+3.2（2026-10-05）：收口途径不再依赖 SSE 时序，也**不依赖块变更触发**——
  // ① 主侧 getGovernanceChildStatus 新增 task 类核态对账分流（治理真无记录 ⇒ 核 busy
  //   真相表对账，E2 子因②）；② 反查触发源扩为三路：挂载/块变更 + **周期复查**
  // （SELF_HEAL_LOOKUP_COOLDOWN_MS——子因①：挂载时在跑、随后核收口而 finish 帧丢失的
  //   委派由此获得再触发源）；③ 同块冷却节流（SELF_HEAL_LOOKUP_COOLDOWN_MS 内不重查，
  //   防反激——spec E2.5 易翻车点2）。
  // S2-b 子会话只读视图 → f14 SB5 / E39：以 **navPath（根→…→当前）** 承载视图语义，
  // **视图 = navPath 的纯函数**（`resolveSessionView`），取代原 `subagentView` 单实例
  // （H2 单指针模型的最终落地）。委派条目现在是 Cherry 真实 session（2026-08-25 方案C
  // 走同一管道），消息走同一条会话管道（AgentSessionMessages：opencode 历史 + SessionStreamBus 实时）。
  // F20 批3（2026-10-12）：声明上移至 reconciledRef 之前——下方 viewedDelegatedBlocks /
  // authorityBlocks（D-3 子视图块面）依赖 navView 派生值，须先于 runHygienePass 声明。
  const [navPath, setNavPath] = useState<string[]>(() => resetNavPath(activeSessionId))
  const navView = resolveSessionView(navPath)
  // F19 E4 / 4.3（2026-10-05）：渲染期登记 nav 摘要（模块级）——AgentSessionMessages
  // 卸载 cleanup 读它区分「视图切换」（主↔子下钻/返回，会话未变 ⇒ 不 markComplete
  // 保流）与「真实卸载」（切会话/离页 ⇒ SB5/E40 收口恒等）。⚠️ 必须在 render phase
  // 而非 effect 写：React 卸载旧子树的 effect cleanup 先于新 effect 运行，effect 期
  // 写入会令 cleanup 读到旧值；render phase 同步写模块变量幂等（并发渲染多次无害）。
  setNavDigest({ rootSessionId: navView.rootSessionId, mode: navView.mode })
  const isSubagentView = navView.mode === 'subagent'
  const subagentSessionId = isSubagentView ? navView.currentSessionId : null
  // f39 W7-3 / activity-scoped：子会话视图 stop 可用性 = 子树活动（target idle 但后代 running
  // 仍须可终止；S4）。renderer 只消费 cherry 聚合，不自行 BFS。
  const [subagentSubtreeActive, setSubagentSubtreeActive] = useState(false)
  useEffect(() => {
    if (!subagentSessionId) {
      setSubagentSubtreeActive(false)
      return
    }
    const api = (
      window as {
        api?: { agentSessionStream?: { clusterSubtreeActivity?: (id: string) => Promise<{ active?: boolean }> } }
      }
    ).api?.agentSessionStream?.clusterSubtreeActivity
    if (typeof api !== 'function') {
      setSubagentSubtreeActive(false)
      return
    }
    let cancelled = false
    const load = async (): Promise<void> => {
      try {
        const activity = await api(subagentSessionId)
        if (!cancelled) setSubagentSubtreeActive(!!activity?.active)
      } catch {
        // fail-closed：查询失败不得当作静默/不可终止
        if (!cancelled) setSubagentSubtreeActive(true)
      }
    }
    void load()
    const timer = window.setInterval(() => void load(), 2000)
    return () => {
      cancelled = true
      window.clearInterval(timer)
    }
  }, [subagentSessionId])

  // ── F20 批3 Track R（2026-10-12，变更档 20261012_模块8_F20子会话委派态修复批.md）──────
  // D-3 子视图块面：查看子会话（父A）时，其 topic 的 SUBAGENT 块（孙辈 restored/live 块）
  // **不在 delegatedBlocks**（= 根会话 active topic 块）——修前反查环只覆盖根 topic ⇒
  // 子视图内被误 settle 的委派卡（主档 P0「查看子会话时误显失败/完成」）零复查面。
  // 本选择器取 navPath 当前会话 topic 的委派块，并入反查环（authorityBlocks）；ingest/
  // T1/T2 清扫段维持 delegatedBlocks 语义零变化。
  const viewedDelegatedBlocks = useAppSelector(
    (state) =>
      subagentSessionId
        ? // W4：子视图块面同样带显式直接子守卫（activeSessionId = 当前子会话）
          selectDelegatedSubagentBlocks(
            state,
            buildAgentSessionTopicId(subagentSessionId),
            subagentSessionId
          )
        : EMPTY_AUTHORITY_BLOCKS,
    shallowEqual
  )
  // 反查环遍历集 = 根 topic 块 ∪ 子视图 topic 块（按块 id 去重；根在前保序）。
  const authorityBlocks = useMemo(() => {
    if (viewedDelegatedBlocks.length === 0) return delegatedBlocks
    const seen = new Set(delegatedBlocks.map((b) => b.id))
    return [...delegatedBlocks, ...viewedDelegatedBlocks.filter((b) => !seen.has(b.id))]
  }, [delegatedBlocks, viewedDelegatedBlocks])

  const reconciledRef = useRef<Set<string>>(new Set())
  // E2：反查记账（冷却节流 + 运行证据 + 在途标记；键 = block.id）
  const lookupMetaRef = useRef<
    Map<
      string,
      { lastAttemptAt: number; lastResultAt?: number; lastRunningAt?: number; inconclusiveCount?: number }
    >
  >(new Map())
  // E2 / 3.3：被扫入待结算但「首查在途」的块（在途守卫跳过登记；!ok 结果到达时补结算——
  // C1 有界：fresh 残块不因等待反查而回永久 WRITING）。
  const sweptPendingRef = useRef<Set<string>>(new Set())
  // F20 批3 D-3：权威证实锁——已结算块的复查以「权威终态证实（匹配或纠正后）」为终局
  // （authorityConfirmedRef 记账 ⇒ 止 churn：每块每结算周期至多一次确认查询；权威 running
  // 重开时清账，重开后回归活跃路径）。
  const authorityConfirmedRef = useRef<Set<string>>(new Set())
  // F20 批3 D-4b：子树刷新信号节流记账（同根会话 ≥ SELF_HEAL_LOOKUP_COOLDOWN_MS 一次）。
  const subtreeRefreshRef = useRef(0)

  // f14 SB2b / E54 补强（GN-004 O-2 残留卫生接线）→ E51-c 补全（逐批变更对账）。
  // 原实现以 `startupReconciledRef` 一次性门控（首次非空即置真）：会话复用场景下，
  // 回灌残块（AgentMessageDataSource.fetchMessages 策略 B）晚于首个非空渲染到达，
  // 一次性窗口已闭 → `reconcile()` 全仓唯一调用点永不再跑 → 陈旧/还原残块恒 writing
  //（T6 未转阴的机制；GN-004 F14a_65 §3-A 独立指向「首次非空一次性时序」）。
  // 现改「逐批变更对账」：每次 delegatedBlocks 变更，对**新出现**的块记录首见并跑
  // ingest + reconcile；并新增「还原残块」判据覆盖本轮新落的孤立 writing 残块。
  // 两条清理判据：
  //   T1（陈旧）：reconcile() 的 30min 阈值（SB2b 既有契约语义，未改）。
  //   T2（本轮新落/还原）：非终态块**首见时刻晚于其 createdAt 超过 RESTORE_GRACE_MS**
  //       且晚于首个非空渲染 ⇒ 该块非本回合实时建块（系被还原/回灌而来）⇒ 孤立残块，
  //       驱动状态机至 unknown 后显式结算 FAILED + persist。
  // G1 守护（不误清 live 块）：实时建块 createdAt≈首见时刻（差 < grace）⇒ 两条均不命中；
  //   挂载即在场的长跑 live 块（首见==首个非空）亦不受 T2。
  // F19 E2 / 3.3（G1 守护扩展——运行证据门）：T1 纯时间判据无法区分「长跑 live」与
  //   「死块」（N-2 已登记）⇒ 结算体对「反查实证 running/blocked（证据保鲜
  //   RUNNING_EVIDENCE_FRESH_MS）」或「首查在途」的带归属块**跳过结算**；证据过期/核
  //   不可达 ⇒ 恢复 T1 兜底资格。T1 兜底保持（subagentState 零改动）。
  const blockFirstSeenRef = useRef<Map<string, number>>(new Map())
  const firstNonEmptyMsRef = useRef<number | null>(null)

  const runHygienePass = useCallback(() => {
    const sessionId = activeAgentId ? chat.activeSessionIdMap[activeAgentId] : null
    const topicId = sessionId ? buildAgentSessionTopicId(sessionId) : null
    const viewedTopicId = subagentSessionId ? buildAgentSessionTopicId(subagentSessionId) : null
    const rootBlockIds = new Set(delegatedBlocks.map((b) => b.id))
    // W4：落库 fallback 的 topicId 按块归属解析（根块→根 topic；子视图块→子会话 topic；
    // metadata.topicId 非空保留原值）——防止 update 返 0 时 put 把子视图块错标到根 topic。
    const fallbackBlockWithTopic = (block: SubagentMessageBlock): SubagentMessageBlock => {
      const resolved = resolveDelegationBlockTopicId(block, { rootTopicId: topicId, viewedTopicId, rootBlockIds })
      return resolved ? { ...block, metadata: { ...block.metadata, topicId: resolved } } : block
    }

    // ── 反查发起（先于结算体：在途标记对本轮扫入块可见）─────────────────────
    // （S3b 原守卫保持：反查需 actor=当前视图根会话，无会话时跳过反查段；
    //   清扫段不依赖 topicId——原 Effect B 语义逐字保持。）
    if (topicId) {
      // F20 批3 D-4b：子树刷新信号（节流 ≥ 冷却周期一次）——running 证据 ⇒ 委派子树可能
      // 有新 DB 行（孙辈 spawn 窗内无 renderer 出生事件〔块未到场 ⇒ SUBAGENT_MANIFESTED
      // 不发〕而 DB 行已由主进程 1s 热扫登记），useChildSessions 订阅后触发既有 reload
      // （BFS）补「发现面」。自限：块全结算 ⇒ 周期定时器停 ⇒ 不再发射。
      const emitSubtreeRefresh = () => {
        if (!sessionId) return
        const now = Date.now()
        if (now - subtreeRefreshRef.current < SELF_HEAL_LOOKUP_COOLDOWN_MS) return
        subtreeRefreshRef.current = now
        void EventEmitter.emit(EVENT_NAMES.DELEGATION_SUBTREE_REFRESH, { sessionId })
      }
      // F20 批3 D-3：遍历集 = 根 topic 块 ∪ 子视图 topic 块（authorityBlocks）——
      // 「查看子会话时委派卡误显」的块（父A topic 的孙辈块）由此获得反查面。
      for (const block of authorityBlocks) {
      // f14 SB2 / E54：反查对象限定为「未收口」委派块，经唯一状态机派生（定判源 #4/#7）。
      // F21 R11 #3（收口缺口修复）：资格扩展至**同回合新鲜第三态块**（status=UNKNOWN ∧
      // createdAt 距 now < SAME_ROUND_FRESH_MS ∧ 带归属）——Dexie 实证（2026-10-10 三国
      // 块）：restored 误判链让真实本回合委派**出生即 UNKNOWN**（subagentCallbacks
      // restoredOverrides），而 reconcileRestoredTerminal 仅在建块时反查一次（subagentCallbacks.ts:514），
      // 建块时核侧仍在跑（running 非终态）⇒ 第三态保留后**再无重试**——修前本行
      // `!isActiveBlockStatus(UNKNOWN)` 把它永久排除 ⇒ 永久 unknown。扩展后：新鲜窗内
      // 周期反查接管（冷却节流/运行证据/在途守卫全部复用），核侧收口 ⇒ done/failed 真终态
      // （同批兄弟块 17:49:07-09 即由此路径收口）；超窗后停止查询（回到历史第三态语义，
      // churn 有界）。判定谓词与下方周期驱动 effect 同源（isSelfHealLookupEligible）。
      // F20 批3 D-3：资格再扩展至**同回合新鲜已结算块**（isAuthorityReopenEligible）——
      // 绕过 reconciledRef 永锁（主档 P0：误 settle 后永不复查 ⇒ 错误终态锁死）；
      // 权威 running ⇒ 降级重开，权威终态证实 ⇒ 确认锁止 churn（authorityConfirmedRef）。
      // W2：正向新 run 证据（resumed 帧/权威 running/块回活跃）解锁 authorityConfirmedRef 与
      // reconciledRef，并放行超 30min 窗的候选终态块（无证据的陈旧块仍不入扫——churn 有界）。
      const positiveNewRun = block.childSessionId ? hasPositiveNewRunEvidenceForBlock(block) : false
      if (positiveNewRun) {
        authorityConfirmedRef.current.delete(block.id)
        reconciledRef.current.delete(block.id)
      }
      const reopenCandidate =
        isAuthorityReopenEligible(block) ||
        (positiveNewRun && isAuthorityReopenCandidateStatus(block.status) && !!block.childSessionId)
      const reopenEligible = reopenCandidate && !authorityConfirmedRef.current.has(block.id)
      if ((!isSelfHealLookupEligible(block) && !reopenEligible) || !block.childSessionId) continue
      if (reconciledRef.current.has(block.id) && !reopenEligible) continue
      // E2：冷却节流（同块冷却窗内不重查——防反激）
      const attemptNow = Date.now()
      const prevMeta = lookupMetaRef.current.get(block.id)
      if (prevMeta && attemptNow - prevMeta.lastAttemptAt < SELF_HEAL_LOOKUP_COOLDOWN_MS) continue
      lookupMetaRef.current.set(block.id, { ...prevMeta, lastAttemptAt: attemptNow })
      const blockId = block.id
      const childSessionId = block.childSessionId
      const capturedReopenEligible = reopenEligible
      const capturedStatus = block.status
      const capturedFallbackBlock = fallbackBlockWithTopic(block)
      const registerInconclusiveResult = (): void => {
        // 仅活跃块（非终态、非第三态 UNKNOWN）计数；terminal/UNKNOWN 不被本环改写。
        if (deriveProjections(coerceLegacyState(capturedStatus)).isTerminal) return
        const meta = lookupMetaRef.current.get(blockId) ?? { lastAttemptAt: attemptNow }
        const count = (meta.inconclusiveCount ?? 0) + 1
        if (count < INCONCLUSIVE_RESULT_LIMIT) {
          lookupMetaRef.current.set(blockId, { ...meta, inconclusiveCount: count })
          return
        }
        lookupMetaRef.current.set(blockId, { ...meta, inconclusiveCount: 0 })
        try {
          subagentStateRegistry.driveTo(childSessionId, 'unknown', { at: Date.now() })
        } catch (error) {
          logger.debug('W2 inconclusive settle: registry driveTo unknown rejected', {
            blockId,
            childSessionId,
            error: error instanceof Error ? error.message : String(error)
          })
        }
        const changes: Partial<SubagentMessageBlock> = {
          status: MessageBlockStatus.UNKNOWN,
          decision: '状态对账：权威状态不可判定，已显式结算为未判定'
        }
        dispatch(updateOneBlock({ id: blockId, changes }))
        void persistDelegationBlockFields(blockId, changes, capturedFallbackBlock).catch(() => undefined)
        logger.info('W2 inconclusive authority results reached bounded limit → explicit UNKNOWN', {
          blockId,
          childSessionId,
          attempts: count
        })
      }
      // F702 D6（U-1=A）：canonical terminal 并行权威源——与 Madoka 反查同址、先于其早退分支；
      // 无 API / 非 ok / 形状漂移由 ingest 内部 fail-closed（runId 门 + 不冒充终态），
      // 既有 ingestMadokaStatus/ingestBlockStatus 兜底不变。
      probeCanonicalTerminalIngest(childSessionId, attemptNow)
      // f14 SB4b / O1：携带 actor = 当前视图根会话（主会话）——「谁在发起」；缺 actor 主进程 fail-loud。
      void window.api.agentSessionStream
        .getGovernanceChildStatus(childSessionId, sessionId ?? undefined)
        .then((result) => {
          const meta = lookupMetaRef.current.get(blockId)
          const lastResultAt = Date.now()
          if (meta) lookupMetaRef.current.set(blockId, { ...meta, lastResultAt })
          if (!result.ok || !result.status) {
            // E2 / 3.3：无证据（含主侧 fail-closed KERNEL_UNREACHABLE / task 分流可信门
            // 拒绝）⇒ 不收口、不记运行证据（T1 兜底资格保留）；若该块已被扫「待结算」
            // 跳过（在途守卫）⇒ 此处补结算（C1 有界：fresh 残块不回永久 WRITING）。
            if (sweptPendingRef.current.has(blockId)) {
              sweptPendingRef.current.delete(blockId)
              const changes: Partial<SubagentMessageBlock> = {
                status: MessageBlockStatus.FAILED,
                decision: '状态对账：陈旧/还原未收口，已显式结算为未判定'
              }
              dispatch(updateOneBlock({ id: blockId, changes }))
              void persistDelegationBlockFields(blockId, changes, capturedFallbackBlock).catch(() => undefined)
            } else {
              registerInconclusiveResult()
            }
            return
          }
          // f14 SB2 / E54：终态判定经唯一状态机（原就地 `!== 'execution_succeeded' && !== 'execution_failed'`
          // 为 E54 违规定判源 #7 Madoka 反查）——反查降级为「对账事件源」，判定统一由状态机给出。
          const settle = mapMadokaStatus(result.status)
          // ── F20 批3 D-3：已结算块的权威对账三分支（重开 / 证实 / 纠正）────────────────
          // 仅权威源门控（{ok:true} + mapMadokaStatus 词表内）：running ⇒ 重开；终态匹配 ⇒
          // 确认锁；终态不匹配 ⇒ 纠正。R2/I-3「DONE/FAILED 不被回滚」政策的显式例外 =
          // 本分支（变更档 §二 D-3「R2 政策修正登记」）；写入走字段级 update，不经整块 put。
          if (capturedReopenEligible) {
            if (settle && settle.to === 'running') {
              reconciledRef.current.delete(blockId)
              sweptPendingRef.current.delete(blockId)
              authorityConfirmedRef.current.delete(blockId)
              // W2 + ADV-1（2026-12-15）：重开前记录新 run 证据（runStart 取 now，绝不从旧 fact
              // 的未来 endedAt 推导无界未来；旧 fact 经强制失活原语标历史）。
              recordAuthorityRunningNewRunEvidence(childSessionId)
              const reopenMeta = lookupMetaRef.current.get(blockId)
              if (reopenMeta) lookupMetaRef.current.set(blockId, { ...reopenMeta, inconclusiveCount: 0 })
              // registry 终态不可逆（契约第九态）⇒ remove 复位为默认 requested 后经合法
              // 路径（requested→spawning→running）重新驱动运行态——契约图内达成降级。
              subagentStateRegistry.remove(childSessionId)
              subagentStateRegistry.ingestMadokaStatus(childSessionId, result.status)
              const changes: Partial<SubagentMessageBlock> = {
                status: MessageBlockStatus.WRITING,
                decision: '权威对账：子会话仍在运行，已重开委派块'
              }
              dispatch(updateOneBlock({ id: blockId, changes }))
              void persistDelegationBlockFields(blockId, changes, capturedFallbackBlock).catch((error) =>
                logger.warn('F20 批3 D-3：重开落库失败', { blockId, error })
              )
              emitSubtreeRefresh()
              logger.info('F20 批3 D-3：权威 running 重开已结算委派块', {
                blockId,
                childSessionId,
                capturedStatus
              })
              return
            }
            if (settle && deriveProjections(settle.to).isTerminal) {
              authorityConfirmedRef.current.add(blockId)
              reconciledRef.current.add(blockId)
              sweptPendingRef.current.delete(blockId)
              const capturedState = coerceLegacyState(capturedStatus)
              const matches =
                (settle.to === 'succeeded' && capturedState === 'succeeded') ||
                (settle.to === 'failed' && (capturedState === 'failed' || capturedState === 'cancelled')) ||
                (settle.to === 'cancelled' && capturedState === 'cancelled')
              if (!matches) {
                // 权威纠正：误 DONE 而核侧 failed（或反向）——以权威为准反转终态。
                subagentStateRegistry.remove(childSessionId)
                subagentStateRegistry.ingestMadokaStatus(childSessionId, result.status)
                const changes: Partial<SubagentMessageBlock> = {
                  status: terminalBlockStatusOf(settle.to),
                  decision: result.decision
                }
                dispatch(updateOneBlock({ id: blockId, changes }))
                void persistDelegationBlockFields(blockId, changes, capturedFallbackBlock).catch((error) =>
                  logger.warn('F20 批3 D-3：纠正落库失败', { blockId, error })
                )
                logger.info('F20 批3 D-3：权威终态纠正已结算委派块', {
                  blockId,
                  childSessionId,
                  capturedStatus,
                  status: result.status
                })
              }
              return
            }
            // blocked / 词表外：不动作（冷却后下轮复查）
            return
          }
          if (!settle || !deriveProjections(settle.to).isTerminal) {
            // E2 / 3.3（G1 守护扩展）：核侧实证仍在推进（running/blocked——含 task 分流
            // busy ⇒ 'running'）⇒ 记运行证据；长跑 live 块（>30min、updatedAt 不推进）
            // 凭此免于 T1 纯时间误清，证据过期即恢复兜底资格。
            if (!settle) {
              // W2：ok:true 但 status 不可映射（unknown/词表外）⇒ 有界计数，不永久 running。
              registerInconclusiveResult()
            }
            if (settle && (settle.to === 'running' || settle.to === 'blocked')) {
              const m = lookupMetaRef.current.get(blockId)
              if (m) lookupMetaRef.current.set(blockId, { ...m, lastRunningAt: Date.now(), inconclusiveCount: 0 })
              if (settle.to === 'running') {
                // RG-17 + ADV-1（2026-12-15）：权威 running 须能压过陈旧未 superseded 终态 fact
                //（含 endedAt 在未来的异常 fact）；runStart 取 now + 强制失活旧 fact（有界，仅未 superseded）。
                const staleFact = latestTerminalFactOf(childSessionId)
                if (staleFact && !staleFact.supersededAt) {
                  recordAuthorityRunningNewRunEvidence(childSessionId)
                }
                // RG-18（2026-12-15）：registry 终态（含 cancelled/unknown）但块仍活跃时，权威 running
                // 须经既有重开原语回到运行态（ingest 对终态是 no-op，不能只 ingest）。
                const currentRecordForReopen = subagentStateRegistry.has(childSessionId)
                  ? subagentStateRegistry.get(childSessionId)
                  : null
                if (currentRecordForReopen && deriveProjections(currentRecordForReopen.state).isTerminal) {
                  subagentStateRegistry.reopenMadokaStatus(childSessionId, result.status)
                } else {
                  // F20 批3 D-4a：running/blocked 权威状态同时 ingest 进 registry——覆盖
                  // 可见子树 DB 行的运行读面（委派区；幂等，终态记录 no-op 安全）+ D-4b 刷新信号。
                  subagentStateRegistry.ingestMadokaStatus(childSessionId, result.status)
                }
              } else {
                // F20 批3 D-4a：running/blocked 权威状态同时 ingest 进 registry——覆盖
                // 可见子树 DB 行的运行读面（委派区；幂等，终态记录 no-op 安全）+ D-4b 刷新信号。
                subagentStateRegistry.ingestMadokaStatus(childSessionId, result.status)
              }
              // F20 批4 R-1/B2（主档 §三 P0-B2 + §六 FV-3b 证伪）：UNKNOWN 块 + 权威
              // running ⇒ D-3 同款**重开原语**写回 WRITING——修前本分支只记证据+registry
              // ingest（对 unknown 记录 = B3 契约 no-op），块永不回 WRITING。B4 纳入资格面
              // 后新鲜 UNKNOWN 恒走重开分支（:486 起），本支 = 兜未来资格面漂移的防御位。
              // 重开原语而非直接 driveTo：契约 unknown→running 边未授权（主档 §五-2 冻结）。
              if (settle.to === 'running' && capturedStatus === MessageBlockStatus.UNKNOWN) {
                subagentStateRegistry.reopenMadokaStatus(childSessionId, result.status)
                const changes: Partial<SubagentMessageBlock> = {
                  status: MessageBlockStatus.WRITING,
                  decision: '权威对账：子会话仍在运行，已重开委派块'
                }
                dispatch(updateOneBlock({ id: blockId, changes }))
                void persistDelegationBlockFields(blockId, changes, capturedFallbackBlock).catch((error) =>
                  logger.warn('F20 批4 B2：UNKNOWN 写回落库失败', { blockId, error })
                )
              }
              emitSubtreeRefresh()
            }
            return
          }
          reconciledRef.current.add(blockId)
          sweptPendingRef.current.delete(blockId)
          subagentStateRegistry.ingestMadokaStatus(childSessionId, result.status)
          const changes: Partial<SubagentMessageBlock> = {
            // W2：cancelled 写 CANCELLED（修前落 DONE）；failed → FAILED；succeeded → DONE。
            status: terminalBlockStatusOf(settle.to),
            decision: result.decision
          }
          dispatch(updateOneBlock({ id: blockId, changes }))
          // 落库：SUBAGENT block 是桥接合成事件，核内无对应数据，必须本地持久化。
          // f8 收口：改为**字段级写入**——本站点只写自有 status/decision，绝不整块回写，
          // 故与中止副标写入（failureReason）交错时互不覆盖（从根上消除 lost update）。
          // 兜底 upsert 仅在记录不存在时使用（metadata.topicId 供按 topic 取回）。
          void persistDelegationBlockFields(blockId, changes, capturedFallbackBlock).catch((error) =>
            logger.warn('委派块自愈落库失败', { blockId, error })
          )
          logger.info('委派块自愈收口', { blockId, status: result.status, decision: result.decision })
        })
        .catch(() => {
          const meta = lookupMetaRef.current.get(blockId)
          if (meta) lookupMetaRef.current.set(blockId, { ...meta, lastResultAt: Date.now() })
        })
      }
    }

    if (delegatedBlocks.length === 0) return
    const now = Date.now()
    if (firstNonEmptyMsRef.current === null) firstNonEmptyMsRef.current = now
    const firstNonEmptyMs = firstNonEmptyMsRef.current ?? now
    // 首见记账：仅对**新出现**的块记录绝对时刻（逐批对账的输入）
    for (const block of delegatedBlocks) {
      if (!blockFirstSeenRef.current.has(block.id)) blockFirstSeenRef.current.set(block.id, now)
    }
    // 写面：块状态 → 状态机
    for (const block of delegatedBlocks) {
      // E51-c（修3，缺口2b）：无归属块（childSessionId=null）不再 continue 跳过——
      // 该族块此前被排除在一切卫生面外（本处与 S3b 反查的 continue），又经消费端
      // isActiveBlockStatus('writing') 判运行中，形成零收敛路径（人类「整体修」裁决）。
      // 以 block.id 作 registry 键 ingest（uuid 与 childSessionId 键空间不相交，
      // 不会与有归属块的记录互撞），使 reconcile 能将其判陈旧并结算 FAILED。
      const registryKey = block.childSessionId ?? block.id
      // E51-c（修2，缺口2a 一致性层）：asOf 回退链 updatedAt ?? createdAt——与
      // useSubagentRunning 写面同款。两个写面对同一块给出不同 asOf 属语义分裂：
      // 本写面此前对缺 updatedAt 的块回退 now，会把回灌残块洗新（见修1 注释）。
      // ingest 同态幂等（cur.state===to 提前返回）不覆盖先写面的 asOf，但两写面
      // 取值必须一致，任一先执行都不得改变对账结果。
      // 消融B 实证（2026-10-02）：对有归属块本修非独立承重（修1 先行写入正确
      // asOf，幂等保护）；对无归属块**承重**——useSubagentRunning 写面跳过该族
      // （childSessionId=null continue），本写面是其唯一 asOf 写入者。
      const asOfRaw = block.updatedAt ?? block.createdAt
      const parsed = asOfRaw ? Date.parse(asOfRaw) : Number.NaN
      // W2 回灌守卫：权威 blocked / 已终态不得被 stale 活跃块投影冲回 running
      //（blocked→running 合法边；终态由状态机 no-op，同样跳过避免无谓调用）。
      const currentRecord = subagentStateRegistry.get(registryKey)
      const authoritativeProtected =
        subagentStateRegistry.has(registryKey) &&
        (currentRecord.state === 'blocked' || deriveProjections(currentRecord.state).isTerminal)
      if (authoritativeProtected && isActiveBlockStatus(block.status)) continue
      // R9 P0（2026-10-27）：卫生 effect 的 ingest 是投影消费，不是转移证据——状态机拒绝
      //（如 registry 已取消而块仍投影 failed）时只 warn 并继续下一块，绝不让 effect 抛出后
      // 被全局 ErrorBoundary 接管（2026-10-27 治理终止崩溃的直接爆点）。
      try {
        subagentStateRegistry.ingestBlockStatus(registryKey, block.status, Number.isFinite(parsed) ? parsed : now)
      } catch (error) {
        // wave-2A（2026-12-10）：registry 拒绝**无证据的终态重置**（如 cancelled→failed，须
        // action_receipt/cancel_reason）是 R9 P0 既有的安全拒绝——这里已隔离不抛（防 ErrorBoundary）。
        // 属预期安全拒绝而非故障，降到 debug 去噪（行为不变：registry 保持权威终态）。
        logger.debug('R9 P0 safe ingest (AgentChat hygiene): registry rejected block projection', {
          registryKey,
          blockStatus: block.status,
          error: error instanceof Error ? error.message : String(error)
        })
      }
    }
    // T1：状态机陈旧对账（asOf 超 30min 阈值 → unknown；返回被清 id 列表）
    const sweptIds = new Set<string>(subagentStateRegistry.reconcile(now))
    // T2（E51-c 补全，F19 E2 / 3.3 纯函数化）：本轮新落/还原孤立残块——首见晚于
    // createdAt 超 grace，且晚于首个非空渲染（挂载即在场的长跑 live 块不受影响）。
    // 命中 → 状态机驱动至 unknown（阈值显式可配：生产 RESTORE_GRACE_MS / 消融 Infinity）。
    // F21 R11 #3：sameRoundFreshMs 同回合新鲜度保护——fresh 块不入扫（见常量注）。
    const t2Hits = computeRestoredResidueSweep(delegatedBlocks, {
      now,
      firstNonEmptyMs,
      restoreGraceMs: RESTORE_GRACE_MS,
      sameRoundFreshMs: SAME_ROUND_FRESH_MS,
      firstSeenOf: (blockId) => blockFirstSeenRef.current.get(blockId),
      registryStateOf: (key) => subagentStateRegistry.get(key).state
    })
    for (const hit of t2Hits) {
      subagentStateRegistry.driveTo(hit.registryKey, 'unknown', { at: now })
      sweptIds.add(hit.registryKey)
    }
    // 清理体：swept 匹配 (b.childSessionId ?? b.id) 与 ingest 键取法同构（含无归属通道）；
    // dispatch FAILED + 显式 decision + persist（复用既有逻辑零新增）。
    for (const childId of sweptIds) {
      const block = delegatedBlocks.find((b) => (b.childSessionId ?? b.id) === childId)
      if (!block) continue
      // E2 / 3.3（G1 守护扩展）：运行证据门 + 在途守卫（仅带归属块——无归属块无反查
      // 通道，维持 E51-c 修3 立即结算）。
      if (block.childSessionId) {
        const meta = lookupMetaRef.current.get(block.id)
        const nowMs = Date.now()
        if (meta?.lastRunningAt && nowMs - meta.lastRunningAt < RUNNING_EVIDENCE_FRESH_MS) continue
        if (meta && meta.lastAttemptAt > (meta.lastResultAt ?? 0)) {
          sweptPendingRef.current.add(block.id)
          continue
        }
      }
      const changes: Partial<SubagentMessageBlock> = {
        status: MessageBlockStatus.FAILED,
        decision: '状态对账：陈旧/还原未收口，已显式结算为未判定'
      }
      dispatch(updateOneBlock({ id: block.id, changes }))
      void persistDelegationBlockFields(block.id, changes, fallbackBlockWithTopic(block)).catch(() => undefined)
    }
  }, [
    delegatedBlocks,
    authorityBlocks,
    activeAgentId,
    chat.activeSessionIdMap,
    subagentSessionId,
    dispatch
  ])

  useEffect(() => {
    runHygienePass()
  }, [runHygienePass])

  // E2 / 3.1：周期反查驱动——存在「活跃且带归属」委派块时按冷却周期重跑卫生通过，
  // 使 finish 帧丢失（子因①）后核侧已收口的委派最迟一个周期内被反查收口；
  // 无合格块时不起定时器（空转零成本）。
  // F21 R11 #3：资格经 isSelfHealLookupEligible 同源谓词——同回合新鲜第三态块
  //（UNKNOWN）同享周期驱动（建块时一次性 reconcileRestoredTerminal 查到 running 后
  // 的重试来源；Dexie 实证三国块修前因此永久 unknown）。
  // F20 批3 D-3：遍历集扩为 authorityBlocks（含子视图 topic 块）；同回合新鲜已结算块
  //（未获权威证实锁）同享周期驱动——误 settle 块在 spawn 窗内由此获得复查节拍。
  useEffect(() => {
    const eligible = authorityBlocks.some((b) => {
      const positive = b.childSessionId ? hasPositiveNewRunEvidenceForBlock(b) : false
      if (positive) {
        authorityConfirmedRef.current.delete(b.id)
        reconciledRef.current.delete(b.id)
      }
      const reopenCandidate =
        isAuthorityReopenEligible(b) ||
        (positive && isAuthorityReopenCandidateStatus(b.status) && !!b.childSessionId)
      return (
        (isSelfHealLookupEligible(b) && !reconciledRef.current.has(b.id)) ||
        (reopenCandidate && !authorityConfirmedRef.current.has(b.id))
      )
    })
    if (!eligible) return
    const timer = window.setInterval(() => runHygienePass(), SELF_HEAL_LOOKUP_COOLDOWN_MS)
    return () => window.clearInterval(timer)
  }, [authorityBlocks, runHygienePass])

  // 呈现元数据（name/ref/kind/status）仅用于子视图头部展示，来自当前委派块；
  // **身份 / 渲染决策全部由 navView（navPath 的纯函数）给出**，不再由本地单实例决定。
  const subagentView: DelegatedView | null = useMemo(() => {
    if (!subagentSessionId) return null
    const matched = delegatedBlocks.find((b) => b.childSessionId === subagentSessionId)
    if (matched) return toDelegatedView(matched)
    return {
      childSessionId: subagentSessionId,
      ref: '',
      name: subagentSessionId,
      kind: 'unknown',
      // f14 SB2 / E54：合成视图状态经唯一状态机投影（原就地 `MessageBlockStatus.WRITING` 字面量）
      status: blockStatusOfState('running') as MessageBlockStatus
    }
  }, [subagentSessionId, delegatedBlocks])

  // 切会话 ⇒ 视图退出（navPath 重置为单元素主会话）——修 U14′「切会话后视图未退出」（OB-52）。
  // 根未变时返回同一引用（React bail-out），避免挂载期无谓重渲染（不打扰既有效应时序）。
  useEffect(() => {
    const root = activeSessionId ?? null
    setNavPath((prev) => ((prev[0] ?? null) === root ? prev : resetNavPath(root)))
  }, [activeSessionId])

  // D-B5-2（裁决 D6 选项 B）：reload 后按治理账本 awaiting_human 反查重建
  // awaitingHuman 桶——状态条呈现位在主会话视图（OB-9 口径：仅 UI active 会话；
  // 子会话只读视图传 null 零轮询）。**声明顺序**：须在 navPath 初始化之后
  // 调用（前置声明位置会触发 TDZ——2026-09-25 修复）。
  useU6AwaitingRecovery(isSubagentView ? null : activeSessionId)
  // DK-2（2026-09-26）：u6 awaiting 持久化真相双源（启动/激活对账拉取 + 主进程
  // tap 落账推送）——订阅挂载点已上移 App 全局层（U6AwaitingGlobalMount，步骤5：
  // 页面级挂载时首页世界线 publish 帧无订阅者丢失，面3 r3 非激活档红残余修复），
  // 本页不再重复挂载。

  // 跳转联动：消费 SubagentBlock「在委派区查看」按钮与委派条目点击发出的 NAVIGATE_SUBAGENT 事件
  useEffect(() => {
    const off = EventEmitter.on(EVENT_NAMES.NAVIGATE_SUBAGENT, (payload: unknown) => {
      const { childSessionId, navChain } = (payload ?? {}) as {
        childSessionId?: string
        ref?: string
        navChain?: string[]
      }
      if (!childSessionId) {
        return
      }
      // 下钻一层（navPath push）。合法性 oracle（IV5）：直系父 = 委派块的 parentSessionId；
      // 块不在当前主会话 topic（深层下钻）时回退**当前查看会话**（下向单链的本级），
      // 祖先/旁系/成环经 tryPushNavPath fail-soft 拒绝而不入路径（不炸渲染）。
      // F21 R10 / W6 #7（2026-10-08）：委派区条目携带完整祖先链（根 → … → 目标）时**重定位**
      // navPath——子视图内点击旁系/跨子树/深层条目均可跳转（旧通路仅允许逐层下钻 ⇒ 旁系被
      // fail-soft 静默拒绝，即人类「点了不跳」）。链结构不合法（含非串/重复/末端≠目标/
      // 首端≠当前根）⇒ 拒绝并回落旧通路（防护钉 T3）。
      setNavPath((prev) => {
        const root = prev.length > 0 ? prev[0] : activeSessionId
        if (Array.isArray(navChain) && navChain.length > 0) {
          const chainOk =
            navChain.every((id) => typeof id === 'string' && id.length > 0) &&
            new Set(navChain).size === navChain.length &&
            navChain[navChain.length - 1] === childSessionId &&
            navChain[0] === (root ?? null)
          if (chainOk) return [...navChain]
        }
        const current = prev.length > 0 ? prev[prev.length - 1] : activeSessionId
        const parentOf = (sessionId: string): string | null => {
          const matched = delegatedBlocks.find((b) => b.childSessionId === sessionId)
          return matched?.parentSessionId ?? current ?? null
        }
        return tryPushNavPath(prev, childSessionId, { parentOf })
      })
      // 触发侧栏可见（E36 后 eureka 约定 topicPosition='left'：左布局侧栏由
      // AgentSidePanel 承载常驻，setShowTopics(true) 幂等无害；right 布局时展开右侧栏）
      setShowTopics(true)
    })
    return () => off()
  }, [activeSessionId, delegatedBlocks, setShowTopics])

  useShortcut(
    'new_topic',
    () => {
      void createDefaultSession()
    },
    {
      enabled: true,
      preventDefault: true,
      enableOnFormTags: true
    }
  )

  // In-chat content search (Ctrl/Cmd+F). Mirrors pages/home/Chat.tsx wiring.
  const messagesScrollRef = React.useRef<HTMLDivElement>(null)
  const contentSearchRef = React.useRef<ContentSearchRef>(null)
  const [filterIncludeUser, setFilterIncludeUser] = useState(false)

  useHotkeys('esc', () => {
    contentSearchRef.current?.disable()
  })

  useShortcut('search_message_in_chat', () => {
    try {
      const selectedText = window.getSelection()?.toString().trim()
      contentSearchRef.current?.enable(selectedText)
    } catch (error) {
      logger.error('Error enabling content search:', error as Error)
    }
  })

  // Header search button wiring (human item 11) — same path as the in-chat shortcut above.
  const openContentSearch = useCallback(() => {
    try {
      const selectedText = window.getSelection()?.toString().trim()
      contentSearchRef.current?.enable(selectedText)
    } catch (error) {
      logger.error('Error enabling content search:', error as Error)
    }
  }, [])

  const contentSearchFilter: NodeFilter = {
    acceptNode(node) {
      const container = node.parentElement?.closest('.message-content-container')
      if (!container) return NodeFilter.FILTER_REJECT

      const message = container.closest('.message')
      if (!message) return NodeFilter.FILTER_REJECT

      if (filterIncludeUser) {
        return NodeFilter.FILTER_ACCEPT
      }
      if (message.classList.contains('message-assistant')) {
        return NodeFilter.FILTER_ACCEPT
      }
      return NodeFilter.FILTER_REJECT
    }
  }

  if (isInitializing) {
    return (
      <Container className="flex flex-1 flex-col items-center justify-center">
        <Spin />
      </Container>
    )
  }

  // Initialized — agents.length === 0 is handled by AgentPage
  if (!activeAgentId) {
    return (
      <Container className="flex flex-1 flex-col justify-between">
        <div className="flex h-full w-full items-center justify-center">
          <Alert type="info" message={t('chat.alerts.select_agent')} style={{ margin: '5px 16px' }} />
        </div>
      </Container>
    )
  }

  // 2026-12-22：!activeSessionId 不再提前丢弃整个 chat shell——保留 Navbar（工作仓选择）、
  // 右侧 Sessions 面板与 IDE Dock，仅在消息区显示选择/创建会话提示，避免整页失去可操作性。
  return (
    <Container
      // AgentChat doesn't support multi-select
      // But we want to apply the message style for consistency
      className={cn(messageStyle, { 'multi-select-mode': isMultiSelectMode })}>
      <QuickPanelProvider>
        {/* Main Chat */}
        <div className="flex min-w-0 flex-1 flex-col">
          {/* Header */}
          <div className="flex h-fit w-full min-w-0">
            {activeAgent && (
              <AgentChatNavbar
                className="min-w-0"
                activeAgent={activeAgent}
                onOpenContentSearch={openContentSearch}
              />
            )}
          </div>

          {/* No-model hint for eureka agents (driven by opencode kernel) */}
          {activeAgent?.type === 'eureka' && !activeAgent.model && (
            <Alert
              type="warning"
              showIcon
              message={t('eureka.model.missing', 'Eureka Agent 未绑定模型')}
              description={t(
                'eureka.model.missingHint',
                '请在设置 → 服务商（Provider）中配置模型后，再回到这里开始对话。'
              )}
              style={{ margin: '4px 12px 0' }}
            />
          )}

          {/* S4.5 T10：B6 重喂 UX 显式标记——存在非当前会话的 awaiting_human 阻塞时
              顶部横幅「前会话仍在阻塞」（裁决点 2：允许另开会话但显式标记；原会话
              终态到达或切回原会话后消散）。数据源 u6Signal store，零 props 依赖会话
              切换时序（跨会话常驻，currentSessionId 过滤即消散）。 */}
          {activeSessionId && <AwaitingElsewhereBanner currentSessionId={activeSessionId} />}

          {/* Messages —— f14 SB5 / E39：data-nav-* 为 IV5 的 DOM 观测面（DOM 渲染的 sessionId
              = navPath 末元素；视图 = navPath 的纯函数） */}
          <div
            ref={messagesScrollRef}
            data-testid="agent-messages-scroll"
            data-nav-mode={navView.mode}
            data-nav-current={navView.currentSessionId ?? ''}
            data-nav-path={navPath.join('>')}
            className="translate-z-0 relative flex w-full flex-1 flex-col justify-between overflow-y-auto overflow-x-hidden">
            {!activeSessionId ? (
              <div
                data-testid="agent-chat-empty-session"
                className="flex h-full w-full items-center justify-center">
                <Alert type="warning" message={t('chat.alerts.create_session')} style={{ margin: '5px 16px' }} />
              </div>
            ) : subagentView ? (
              <SubagentViewArea>
                {(() => {
                  // 2026-08-25：停止能力进入子会话视图——状态取委派块实时值（非进入
                  // 视图时的快照），停止经桥接中断子会话，事务落 execution_failed
                  // （人类中止），委派块由自愈轮询收口为 FAILED
                  const liveBlock = delegatedBlocks.find((b) => b.childSessionId === subagentView.childSessionId)
                  // f14 SB2 / E54：运行态判定派生自唯一状态机（原 `liveBlock?.status === WRITING` 为定判源 #5）
                  // f14 SB2b / E54 补强：经状态机**投影**读取（生产读面）
                  const running = subagentView.childSessionId
                    ? runningChildIds.has(subagentView.childSessionId)
                    : isActiveBlockStatus(liveBlock?.status)
                  const stop = () => {
                    logger.info('子会话视图内停止委派', { childSessionId: subagentView.childSessionId })
                    // F20 B6-2b / C1-1b：节点停同样登记「终止意图」（半终止态即时投影）
                    markSubagentStopIntents([subagentView.childSessionId])
                    // f39 W7-3 / spec S4：非根 stop 必须产 `TerminalRecord(scope=subtree)`。
                    // 统一走集群终止动作（actor = 当前主会话，对子会话为严格祖先；activity-scoped）。
                    void terminateNode(subagentView.childSessionId, 'subtree')
                      .then((res) => {
                        if (res && res.ok === false) {
                          message.error(t('agent.session.delegated.stop_failed'))
                        }
                      })
                      .catch((error) => {
                        logger.warn('cluster terminate (subagent view stop) failed', {
                          childSessionId: subagentView.childSessionId,
                          error: error instanceof Error ? error.message : String(error)
                        })
                        message.error(t('agent.session.delegated.stop_failed'))
                      })
                  }
                  return (
                    <SubagentViewHeader
                      view={subagentView}
                      onBack={() => setNavPath((prev) => popNavPath(prev))}
                      running={running}
                      canStop={running || subagentSubtreeActive}
                      onStop={stop}
                    />
                  )
                })()}
                <ErrorBoundary key={`subagent-boundary-${subagentView.childSessionId}`}>
                  <AgentSessionMessages
                    key={`subagent-${subagentView.childSessionId}`}
                    agentId={activeAgentId}
                    sessionId={subagentView.childSessionId}
                    readOnly
                  />
                </ErrorBoundary>
              </SubagentViewArea>
            ) : (
              // F21 R15A：主消息区经记忆化元素渲染（挂载外移一拍——见上方 displaySessionId 段）
              mainMessagesElement
            )}
            <ContentSearch
              ref={contentSearchRef}
              searchTarget={messagesScrollRef as React.RefObject<HTMLElement>}
              filter={contentSearchFilter}
              includeUser={filterIncludeUser}
              onIncludeUserChange={setFilterIncludeUser}
            />
            {activeSessionId && !isSubagentView && (
              <div className="mt-auto px-4.5 pb-2">
                <NarrowLayout>
                  <PinnedTodoPanel topicId={buildAgentSessionTopicId(activeSessionId)} />
                </NarrowLayout>
              </div>
            )}
            {activeSessionId && !isSubagentView && messageNavigation === 'buttons' && (
              <ChatNavigation containerId="messages" />
            )}
          </div>
          {/* S4.5 T7：U6 真呈现（notification→toast 桥 + governance_status 状态条）。
              仅主会话视图挂载（子会话只读视图无 U6 呈现位）；子会话治理信号经
              parentSessionId 寻址投到主会话（P1-2/P1-4 归属寻址）。 */}
          {activeSessionId && !isSubagentView && <U6SignalPresenter />}
          {/* S4.5 T7：对话流内嵌请示卡（question_card 桶 → 选择题界面，
              与裁决中心共享同一 store 状态——F-H ①双向同步） */}
          {activeSessionId && !isSubagentView && <U6QuestionCardList sessionId={activeSessionId} />}
          {/* S4.5 T7：F-H 裁决中心（角标常驻条 + 待裁决队列面板，五条原则）。
              E26（2026-09-29）：传 activeSessionId——裁决卡按到达频道盯会话（切会话
              不再钉显他会话条目）+ hidden 最小化 + level 按会话键控记忆。 */}
          {activeSessionId && !isSubagentView && <U6AdjudicationCenter sessionId={activeSessionId} />}
          {/* O-3：委派进行中常驻状态条（仅主会话视图；点击跳入子会话只读视图） */}
          {activeSessionId &&
            !isSubagentView &&
            runningDelegated.length > 0 &&
            (delegatedBarLevel === 'hidden' ? (
              <DelegatedRunningHiddenRoot
                className={`${GOV_BLOCK_CLASS} ${GOV_BLOCK_CLASS}--delegated-running`}
                data-gov-block="delegated-running"
                data-delegated-running-count={runningDelegated.length}
                data-delegated-running-level="hidden">
                <DelegatedRunningRestoreHandle
                  type="button"
                  data-delegated-running-restore="true"
                  aria-label={t('agent.session.delegated.restore')}
                  title={t('agent.session.delegated.restore')}
                  onClick={(e) => {
                    e.stopPropagation()
                    changeDelegatedBarLevel('summary')
                  }}>
                  <RotateCcw size={10} strokeWidth={2} />
                </DelegatedRunningRestoreHandle>
                {/* RG-16（2026-12-15）：hidden 态保留视觉隐藏但 DOM 可采样的条目机判锚点
                    （data-delegated-running-list/item 与真值一致；不改变 hidden 视觉/不占高）。 */}
                <DelegatedRunningList
                  data-delegated-running-list="true"
                  hidden
                  aria-hidden="true">
                  {runningDelegated.map((b) => (
                    <DelegatedRunningItem
                      key={b.childSessionId ?? b.id}
                      role="button"
                      data-delegated-running-item={b.childSessionId ?? b.ref}
                      onClick={(e) => {
                        e.stopPropagation()
                        if (b.childSessionId) {
                          void EventEmitter.emit(EVENT_NAMES.NAVIGATE_SUBAGENT, {
                            childSessionId: b.childSessionId,
                            ref: b.ref
                          })
                        }
                      }}>
                      <DelegatedRunningItemIcon>
                        {(() => {
                          const role = roleOfSubagent(b.subagent)
                          const Icon = iconForRole(role)
                          return <Icon size={12} strokeWidth={2} color={accentForRole(role)} />
                        })()}
                      </DelegatedRunningItemIcon>
                      <DelegatedRunningText>{b.subagent?.name ?? 'Subagent'}</DelegatedRunningText>
                    </DelegatedRunningItem>
                  ))}
                </DelegatedRunningList>
              </DelegatedRunningHiddenRoot>
            ) : (
              <DelegatedRunningBar
                role="status"
                aria-live="polite"
                className={`${GOV_BLOCK_CLASS} ${GOV_BLOCK_CLASS}--delegated-running`}
                data-gov-block="delegated-running"
                data-delegated-running-count={runningDelegated.length}
                data-delegated-running-level={delegatedBarLevel}
                onClick={() => {
                  // 容器点击 = 进入首条（向后兼容）；逐条点击由下方条目各自处理（§5.2 N 路逐条可点）
                  const target = runningDelegated.find((b) => !!b.childSessionId)
                  if (target?.childSessionId) {
                    void EventEmitter.emit(EVENT_NAMES.NAVIGATE_SUBAGENT, {
                      childSessionId: target.childSessionId,
                      ref: target.ref
                    })
                  }
                }}>
                <DelegatedRunningHeader>
                  <DelegatedRunningSpin>
                    <Spin size="small" />
                  </DelegatedRunningSpin>
                  <DelegatedRunningText>
                    {/* f14 SB6 / E45：文案**按 role 查表**——worker/explorer/unknown 用非治理文案；
                        仅治理族（governor/reviewer/authorizer）用治理文案（不得对普通 subagent 显示治理措辞）。 */}
                    {t(delegatedRunningTextKey(roleOfSubagent(runningDelegated[0].subagent)), {
                      name: runningDelegated[0].subagent?.name ?? 'Subagent',
                      count: runningDelegated.length
                    })}
                  </DelegatedRunningText>
                  <DelegatedRunningCount data-delegated-running-count-badge="true">
                    {runningDelegated.length}
                  </DelegatedRunningCount>
                  <DelegatedRunningControls>
                    <DelegatedRunningControlButton
                      type="button"
                      data-delegated-running-toggle="true"
                      aria-expanded={delegatedBarLevel === 'list'}
                      aria-label={t(
                        delegatedBarLevel === 'list'
                          ? 'agent.session.delegated.collapseList'
                          : 'agent.session.delegated.expandList'
                      )}
                      title={t(
                        delegatedBarLevel === 'list'
                          ? 'agent.session.delegated.collapseList'
                          : 'agent.session.delegated.expandList'
                      )}
                      onClick={(e) => {
                        e.stopPropagation()
                        changeDelegatedBarLevel(delegatedBarLevel === 'list' ? 'summary' : 'list')
                      }}>
                      {delegatedBarLevel === 'list' ? <ChevronUp size={12} /> : <ChevronDown size={12} />}
                    </DelegatedRunningControlButton>
                    <DelegatedRunningControlButton
                      type="button"
                      data-delegated-running-hide="true"
                      aria-label={t('agent.session.delegated.hide')}
                      title={t('agent.session.delegated.hide')}
                      onClick={(e) => {
                        e.stopPropagation()
                        changeDelegatedBarLevel('hidden')
                      }}>
                      <EyeOff size={12} />
                    </DelegatedRunningControlButton>
                  </DelegatedRunningControls>
                </DelegatedRunningHeader>
                {/* f14 SB4 / E56（plans/01 §5.2 消灭单指针族）：运行态条**列出 N 条**、逐条可点
                    （原 `runningDelegated.find(...)+[0].name` 单指针已废除）。
                    W3：折叠态条目 DOM 继续保留（hidden 隐藏）以兼容既有 MDLT 探针采样。 */}
                <DelegatedRunningList
                  data-delegated-running-list="true"
                  hidden={delegatedBarLevel !== 'list'}
                  aria-hidden={delegatedBarLevel !== 'list'}>
                  {runningDelegated.map((b) => (
                    <DelegatedRunningItem
                      key={b.childSessionId ?? b.id}
                      role="button"
                      data-delegated-running-item={b.childSessionId ?? b.ref}
                      onClick={(e) => {
                        e.stopPropagation()
                        if (b.childSessionId) {
                          void EventEmitter.emit(EVENT_NAMES.NAVIGATE_SUBAGENT, {
                            childSessionId: b.childSessionId,
                            ref: b.ref
                          })
                        }
                      }}>
                      {/* f14 SB6 / E45：逐条视觉标记由 role 查表得（worker→Bot 绿 / 治理族→盾 琥珀），
                          禁止就地硬编码 role 视觉。 */}
                      <DelegatedRunningItemIcon>
                        {(() => {
                          const role = roleOfSubagent(b.subagent)
                          const Icon = iconForRole(role)
                          return <Icon size={12} strokeWidth={2} color={accentForRole(role)} />
                        })()}
                      </DelegatedRunningItemIcon>
                      <DelegatedRunningText>{b.subagent?.name ?? 'Subagent'}</DelegatedRunningText>
                    </DelegatedRunningItem>
                  ))}
                </DelegatedRunningList>
              </DelegatedRunningBar>
            ))}
          {/* Inputbar —— 子会话只读视图无输入框（红线）：只读 = 禁用输入位，不跳过数据管线 */}
          {activeSessionId && !isSubagentView ? (
            <AgentSessionInputbar agentId={activeAgentId} sessionId={activeSessionId} />
          ) : null}
        </div>
      </QuickPanelProvider>

      {/* S4.5 T13/T14：C1/C2 IDE 面板（消息流右侧可折叠协同面；懒加载不进启动路径；
          T14 Batch 3 传参会话上下文——E18 sessionDiff 按 sessionId、roots 按 accessible_paths） */}
      <IdePanelDock agentId={activeAgentId} sessionId={activeSessionId ?? ''} />

      {/* Sessions Panel */}
      <AnimatePresence initial={false}>
        {showRightSessions && (
          <motion.div
            key="right-sessions"
            initial={{ width: 0, opacity: 0 }}
            animate={{ width: 'var(--assistants-width)', opacity: 1 }}
            exit={{ width: 0, opacity: 0 }}
            transition={{ duration: 0.3, ease: 'easeInOut' }}
            className="overflow-hidden">
            <div className="flex h-full w-(--assistants-width) flex-col overflow-hidden">
              <Sessions agentId={activeAgentId} />
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </Container>
  )
}

// ============ S2-b 子会话只读视图 ============

const SubagentViewArea = styled.div`
  display: flex;
  flex-direction: column;
  min-height: 0;
  flex: 1;
`

// O-3：委派运行状态条。T15 统一治理视觉语言：由蓝色系（#1890ff，与 WRITING 状态点同色系）
// 收敛进治理琥珀金系（唯一源 GOV_VISUAL）——委派运行是治理域后台活动，与工作区中性色区隔。
const DelegatedRunningBar = styled.div`
  display: flex;
  flex-direction: column;
  gap: 4px;
  margin: 0 12px 8px;
  padding: 8px 12px;
  border-radius: 8px;
  background: ${GOV_VISUAL.bg};
  border: 1px solid ${GOV_VISUAL.border};
  cursor: pointer;
  flex-shrink: 0;
  min-width: 0;
`

// 条头（首条文案 + 计数 + 控件）——单行摘要：文本 ellipsis / 控件不压缩
const DelegatedRunningHeader = styled.div`
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
  width: 100%;
`

const DelegatedRunningSpin = styled.span`
  display: inline-flex;
  align-items: center;
  flex-shrink: 0;
`

const DelegatedRunningCount = styled.span`
  flex-shrink: 0;
  font-size: 11px;
  line-height: 16px;
  padding: 0 6px;
  border-radius: 8px;
  color: ${GOV_VISUAL.accent};
  background: ${GOV_VISUAL.bgStrong};
  border: 0.5px solid ${GOV_VISUAL.border};
`

const DelegatedRunningControls = styled.div`
  display: flex;
  align-items: center;
  gap: 4px;
  flex-shrink: 0;
`

const DelegatedRunningControlButton = styled.button`
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 18px;
  height: 18px;
  padding: 0;
  border: none;
  border-radius: 50%;
  background: transparent;
  color: var(--color-text-3);
  cursor: pointer;
  flex-shrink: 0;

  &:hover {
    color: ${GOV_VISUAL.accent};
    background: ${GOV_VISUAL.bgStrong};
  }
`

// f14 SB4 / E56（§5.2）：N 路并列**逐条**列表——W3 有界滚动；折叠态 hidden 隐藏
const DelegatedRunningList = styled.div`
  display: flex;
  flex-direction: column;
  gap: 2px;
  width: 100%;
  min-height: 0;
  max-height: min(180px, 25vh);
  overflow-y: auto;
  overflow-x: hidden;

  &[hidden] {
    display: none;
  }
`

const DelegatedRunningItem = styled.div`
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
  padding: 2px 6px;
  border-radius: 6px;
  cursor: pointer;

  &:hover {
    background: ${GOV_VISUAL.border};
  }
`

const DelegatedRunningItemIcon = styled.span`
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
`

const DelegatedRunningText = styled.span`
  flex: 1;
  min-width: 0;
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
  font-size: 12px;
  color: var(--color-text-2);
`

// W3 hidden 态：仅极小恢复把手（保留根 data-gov-block / count / level 锚点）
const DelegatedRunningHiddenRoot = styled.div`
  display: flex;
  align-items: center;
  margin: 0 12px 2px;
  flex-shrink: 0;
  min-height: 0;
`

const DelegatedRunningRestoreHandle = styled.button`
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0;
  width: 16px;
  height: 16px;
  border-radius: 50%;
  background: transparent;
  border: none;
  color: var(--color-text-3);
  opacity: 0.55;
  cursor: pointer;
  flex-shrink: 0;

  &:hover {
    opacity: 1;
    color: ${GOV_VISUAL.accent};
  }
`

const SubagentViewHeader = ({
  view,
  onBack,
  running,
  canStop,
  onStop
}: {
  view: DelegatedView
  onBack: () => void
  /** 2026-08-25：委派运行中（WRITING）——子会话视图也保留停止能力（停止全停裁决的
   *  视图内落点；此前进入子会话视图输入栏整体卸载，停止按钮消失，用户误判「终止」） */
  running?: boolean
  /** f39 W7-3：activity-scoped 停止门——target 自身 idle 但后代仍运行也可终止（S4）。 */
  canStop?: boolean
  onStop?: () => void
}) => {
  const { t } = useTranslation()
  const accent = getSubagentKindColor(view.kind)
  const isDone = view.status === MessageBlockStatus.DONE

  return (
    <SubagentHeaderBar>
      <BackButton onClick={onBack} title={t('agent.session.delegated.back')}>
        <ArrowLeft size={14} />
      </BackButton>
      <HeaderIconWrap>{isDone ? <ShieldCheck size={14} color={accent} /> : <Shield size={14} color={accent} />}</HeaderIconWrap>
      <HeaderTitle>
        {view.name} · {view.ref}
      </HeaderTitle>
      <ReadOnlyBadge>{t('agent.session.delegated.readonly')}</ReadOnlyBadge>
      {/* F21 R14 E / 案6④（2026-10-11）：下钻头部运行标识——运行中在只读徽章旁落呼吸点 +
          「运行中」静态小字（修前此面仅靠停止钮在场间接暗示；reduced-motion 时点静+字在）。
          判定源 = running prop（调用侧经状态机投影派生，不在本组件另判）。 */}
      {running && <RunningPulse label="运行中" />}
      {/* F20 批 4 P2'（2026-10-06）：子视图终态徽章——主/子双面呈现同一终态（G4 缺口补齐）。
          data-subagent-terminal = 机判锚（w6 探针钉此选择器，不扫全 DOM 叶子）。 */}
      {view.status === MessageBlockStatus.FAILED && (
        <SubagentTerminalChip data-subagent-terminal={view.failureReason === 'human_aborted' ? 'aborted' : 'failed'}>
          {view.failureReason === 'human_aborted' ? t('agent.session.delegated.aborted') : t('agent.session.delegated.execFailed')}
        </SubagentTerminalChip>
      )}
      {isDone && (
        <SubagentTerminalChip data-subagent-terminal="done">
          {t('agent.session.delegated.completed')}
        </SubagentTerminalChip>
      )}
      {(canStop ?? running) && onStop && (
        <StopChildButton
          data-stop-child="true"
          onClick={onStop}
          title={t('agent.session.delegated.stop')}>
          <Square size={12} />
          <span>{t('agent.session.delegated.stop')}</span>
        </StopChildButton>
      )}
    </SubagentHeaderBar>
  )
}

const StopChildButton = styled.button`
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 3px 10px;
  font-size: 12px;
  color: var(--color-error, #ff4d4f);
  background: transparent;
  border: 1px solid var(--color-error, #ff4d4f);
  border-radius: 6px;
  cursor: pointer;
  transition: background 0.2s;

  &:hover {
    background: rgba(255, 77, 79, 0.1);
  }
`

const SubagentHeaderBar = styled.div`
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
  padding: 8px 14px;
  border-bottom: 0.5px solid var(--color-border);
`

const BackButton = styled.button`
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 24px;
  padding: 0;
  color: var(--color-text-2);
  background: transparent;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  transition: background 0.2s;

  &:hover {
    background: var(--color-list-item-hover);
  }
`

const HeaderIconWrap = styled.div`
  display: flex;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 22px;
  flex-shrink: 0;
`

const HeaderTitle = styled.div`
  flex: 1;
  min-width: 0;
  font-size: 13px;
  font-weight: 600;
  color: var(--color-text-1);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
`

const ReadOnlyBadge = styled.span`
  flex-shrink: 0;
  padding: 2px 8px;
  font-size: 11px;
  line-height: 16px;
  color: var(--color-text-2);
  background: var(--color-background-soft);
  border: 0.5px solid var(--color-border);
  border-radius: 8px;
`

/* F20 批 4 P2'（2026-10-06）：子视图终态徽章——与主视图委派区终态同源同词
 *（f8 中止副标同色系：中止 = error 红、失败同族、完成 = 文本二阶中性偏绿）。 */
const SubagentTerminalChip = styled.span<{ 'data-subagent-terminal': string }>`
  flex-shrink: 0;
  padding: 2px 8px;
  font-size: 11px;
  line-height: 16px;
  font-weight: 600;
  border-radius: 8px;
  color: var(--color-error, #d94437);
  background: var(--color-error-soft, rgba(217, 68, 55, 0.1));
  border: 0.5px solid var(--color-error, #d94437);

  &[data-subagent-terminal='done'] {
    color: var(--color-success, #389e0d);
    background: var(--color-success-soft, rgba(56, 158, 13, 0.1));
    border-color: var(--color-success, #389e0d);
  }
`

const Container = ({ children, className }: PropsWithChildren<{ className?: string }>) => {
  const { isTopNavbar } = useNavbarPosition()

  return (
    <div
      className={cn(
        'flex flex-1 overflow-hidden',
        isTopNavbar && 'rounded-tl-[10px] rounded-bl-[10px] bg-(--color-background)',
        className
      )}>
      {children}
    </div>
  )
}

export default AgentChat
