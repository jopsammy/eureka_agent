import { SessionStatusStrip } from '@eureka/session-status'
import { GOV_BLOCK_CLASS, GOV_VISUAL } from '@ide-panel/governance'
import { loggerService } from '@logger'
import ContextMenu from '@renderer/components/ContextMenu'
import { LoadingIcon } from '@renderer/components/Icons'
import Scrollbar from '@renderer/components/Scrollbar'
import { useAgent } from '@renderer/hooks/agents/useAgent'
import { useSession } from '@renderer/hooks/agents/useSession'
import { useAutoLoadMore } from '@renderer/hooks/useAutoLoadMore'
import { useEurekaSessionId, useTopicMessages } from '@renderer/hooks/useMessageOperations'
import useScrollPosition from '@renderer/hooks/useScrollPosition'
import { useSettings } from '@renderer/hooks/useSettings'
// F21 R14C / 案4（2026-10-11）：吸底自动跟随控制器（RO+rAF 内容增高侦测 + 释放/恢复）。
// 调查与设计依据 = test_reports/f21/r14/l5/；变更档 20261011_模块8_R14C_自动跟随下拉.md。
import { type StickToBottomController, useStickToBottom } from '@renderer/hooks/useStickToBottom'
import { useTimer } from '@renderer/hooks/useTimer'
import Markdown from '@renderer/pages/home/Markdown/Markdown'
// F21 R11 #2：近空 reasoning part 隐藏判据（叶子常量模块——不引入 ThinkingBlock
// 组件本体，防组件图污染既有 AgentSessionMessages 测试 mock 面）；与渲染隐藏同口径，
// 防「仅含近空思考段」消息残留空气泡
import { isNearEmptyReasoningContent } from '@renderer/pages/home/Messages/Blocks/nearEmptyReasoning'
import CompactionStatusBanner from '@renderer/pages/home/Messages/CompactionStatusBanner'
import CompactionBoundaryBlock from '@renderer/pages/home/Messages/CompactionBoundaryBlock'
import { findCompactionBoundaryMessageId } from '@renderer/pages/home/Messages/compactionBoundary'
import MessageAnchorLine from '@renderer/pages/home/Messages/MessageAnchorLine'
import MessageGroup from '@renderer/pages/home/Messages/MessageGroup'
import NarrowLayout from '@renderer/pages/home/Messages/NarrowLayout'
import { ScrollContainer } from '@renderer/pages/home/Messages/shared'
import { EVENT_NAMES, EventEmitter } from '@renderer/services/EventService'
import { getGroupedMessages } from '@renderer/services/MessagesService'
import { useCompactionStatus } from '@renderer/services/CompactionStatusService'
// F17 R5 / M1（2026-10-06）：连接态边沿消费（协调器触发源——断/回即时信号）
import { connectionRecoveryCoordinator } from '@renderer/services/messageStreaming/connectionRecoveryCoordinator'
// 模块17 #8（2026-12-12）：会话双态数据源（核 /state 生命周期 + 桥 /healthz.comm 传输健康）。
import { useSessionStatusView } from '../hooks/useSessionStatusView'
// F17 R4 / K-c·F1（2026-10-06）：帧预算哨兵（翻涌期装饰动画自动降频；判据/标定见
// frameBudgetSentinel.ts 头注）。agent 会话视图挂载即启用（模块级引用计数）。
import { startFrameBudgetSentinel } from '@renderer/services/messageStreaming/frameBudgetSentinel'
// f14 SB5 / E40：交换收口 guard 上提为模块级（跨重挂载存活）——重挂载后迟到帧不再新建 assistant 消息
// F19 E4 / 4.2 + 4.3（2026-10-05）：首挂载同步登记（markInitialSynced，跨重挂载存活）
// + 卸载语义判定（isViewSwitchAway——视图切换不 markComplete 保流）
// F21 R15 Lane F（2026-10-11）：丢帧疑云（离开有活动流 ⇒ 重挂载强拉核快照回补；m2 §三-放大环2）
import {
  clearFrameGapSuspect,
  exchangeGuard,
  isFrameGapSuspect,
  isInitialSynced,
  isViewSwitchAway,
  markFrameGapSuspect,
  runInitialSnapshotSyncOnce,
  sessionProjectionSignature
} from '@renderer/services/subagent/sessionFlowIdempotency'
// 2026-12-09 最终回复漏吐（尾段/整轮）反式对账安全网：已挂载视图在 dirty 置位但 count 冻结 /
// 无新输入时，有界主动对账补回最终回复（不符合「下一次输入 / 重挂载」）。纯逻辑协调器见该模块头注。
import {
  DEFAULT_FINAL_REPLY_RECONCILE_POLL_MS,
  FinalReplyReconciler,
  isAgentTurnInProgress
} from '@renderer/services/subagent/finalReplyReconcile'
// 2026-12-10 GN-004 返回后 GUI 冻结残修 B：活跃回合停滞「追加式合并」（只补不 clobber，绝不 REPLACE）。
import { runStallMerge } from '@renderer/services/messageStreaming/liveTurnStallMerge'
// 2026-12-10 第二通道收敛（变更档 20261210_模块8_回合重放与重复渲染修复.md §五）：
// 挂载期核快照取数模式纯决策（replace / merge / local）。
import { decideKernelSnapshotMode } from '@renderer/services/messageStreaming/kernelSnapshotDecision'
// 2026-12-10 D1 验证回修：组件级订阅配平控制器（mount + reattach 每次成功 subscribe 计数，卸载逐次退订）。
import { createSessionSubscriptionController } from '@renderer/services/subagent/sessionSubscriptionLedger'
// F20 C2-3（2026-10-08，Task 7）：子会话终态帧消费（停止确证即收口；帧为权威路径）
import {
  handleSubagentTerminal,
  isSubagentTerminalRawValue,
  isTerminalFlushSyncEnabled,
  f02Mark
} from '@renderer/services/subagent/subagentTerminal'
// F02-R9 H6：terminal 专用优先通道（全局单订阅，按 sessionId 扇出；失败回退 chunk 通道）
import { subscribeTerminalFrame } from '@renderer/services/subagent/terminalFrameChannel'
// F21 R14 E / 案2（2026-10-11）：工作态演出条件派生——唯一状态机口径（不新增第二判定源）
import { isActiveMessageStatus, isTopicRunning } from '@renderer/services/subagent/subagentState'
import {
  clearAgentRuntimePhase,
  setAgentRuntimePhase,
  useAgentRuntimePhase
} from '@renderer/services/subagent/agentRuntimePhase'
import store, { useAppDispatch, useAppSelector } from '@renderer/store'
import { messageBlocksSelectors } from '@renderer/store/messageBlock'
// 2026-12-08 叶 R：mount busy 恢复补种 runIntent；根终态收回 runIntent + 停止 overlay（run 匹配门）。
import { clearRunIntent, isRunIntentActive, markRunIntent, terminalMatchesRun } from '@renderer/store/runIntent'
import { clearSubagentStopIntent } from '@renderer/store/subagentStopIntent'
// 2026-12-10（压缩中状态跨会话感知修复）：mount 探针写核 id 提示走反应式外部 store
// （同键同 Map 与 messageThunk 互换；不 import messageThunk 具名导出——mock 面约束）。
import { rememberKernelIdHint } from '@renderer/store/kernelIdHints'
import { currentRunIdOf, currentRunStartOf } from '@renderer/services/subagent/terminalFacts'
// F20 RT / D2（2026-10-12）：mount busy 回放消费的 loading 写入（setTopicLoading）
import { newMessagesActions } from '@renderer/store/newMessage'
import {
  addChannelUserMessage,
  type ChannelStreamController,
  loadAgentSessionMessagesThunk,
  loadTopicMessagesThunk,
  setupChannelStream
} from '@renderer/store/thunk/messageThunk'
import { u6SignalActions } from '@renderer/store/u6Signal'
import { type Topic, TopicType } from '@renderer/types'
import { type MainTextMessageBlock, type Message, type MessageBlock, MessageBlockStatus, MessageBlockType } from '@renderer/types/newMessage'
import { addAbortController } from '@renderer/utils/abortController'
import { buildAgentSessionTopicId } from '@renderer/utils/agentSession'
import { paginateMessages } from '@renderer/utils/messageUtils/pagination'
import type { U6Signal } from '@shared/agents/types'
import { Spin } from 'antd'
import { ChevronDown, ChevronRight, ShieldCheck } from 'lucide-react'
import { memo, Fragment, useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react'
import { flushSync } from 'react-dom'
import { useTranslation } from 'react-i18next'
import styled from 'styled-components'

import ConnectionRecoveryBar from './ConnectionRecoveryBar'
// F21 R14 E / 案2（2026-10-11）：发送→流式空白期工作态演出（呼吸三点 + 文案轮播；空白期
// 唯一可见信号曾只有输入栏停止钮）。变更档 20261011_模块8_R14E_工作态演出与运行标识.md。
import AgentWorkingIndicator from './AgentWorkingIndicator'
// F21 R15 Lane E / E 案（2026-10-11）：子会话首击「正在加载委派代理」加载演出（核对账
// 在飞窗内；锚 data-subagent-loading）。变更档 20261011_模块8_R15E_子会话首击加载优化.md。
import SubagentLoadingIndicator from './SubagentLoadingIndicator'
// R13 D 案4（2026-10-11）：渲染层回合合并——同回合 assistant 碎片（live 流换代 /
// 挂载期快照 REPLACE 交错）恢复「一回合一条 assistant」不变量，消除「工具与正文
// 被拆成两次会话」。变更档 20261011_模块8_R13D_子会话工具正文分组.md。
import { coalesceTurnFragments } from './turnCoalesce'

const logger = loggerService.withContext('AgentSessionMessages')

// Agent messages are typically long, so load in smaller batches
const AGENT_PAGE_SIZE = 5

// D-4/D5（2026-09-24，人类裁决「立刻修」）：会话历史回看分页三重死锁修复。
// #messages 必须是正值域「正向」滚动容器——原布局复用 shared 的 MessagesContainer
// （column-reverse 滚动容器），在 Electron/Chromium 下：①滚轮对反向滚动容器失效
// （活测 scrollTop 恒 0.5）；②scroll 事件链不达（InfiniteScroll 的
// scrollableTarget 监听零触发，next 永不调用）；③useAutoLoadMore 以
// scrollHeight<=clientHeight 兜底退出（929>265）→ displayMessages 恒首屏 5 条。
// 归因链：evidence/B5/d_b5_1_fix/attribution.json#deadlock。
// 视觉「旧上新下」由内层 NarrowLayout/ScrollContainer 的 column-reverse 承担
// （非滚动元素，布局语义不变）；react-infinite-scroll-component 的 inverse
// 判定公式 scrollTop <= c + clientHeight - scrollHeight + 1（dist/index.es.js:387-399）
// 仅对负值域坐标系成立，正值域下恒 false——故删除 InfiniteScroll，改为下方自有监听。
const AgentMessagesContainer = styled(Scrollbar)`
  display: flex;
  flex-direction: column;
  overflow-x: hidden;
  z-index: 1;
  position: relative;
`

// 顶端加载阈值：距内容顶（历史更早侧）≤240px 时预取下一页。
// 标定：活测单消息均高 ~185px（929px/5 条），取 1.3× 均高 ≈ 240px——
// 一页（5 条 ≈ 925px）加载窗口（300ms 节流 + 渲染）内用户滚动不足一屏，
// 提前量保证衔接无缝。
const TOP_LOAD_THRESHOLD_PX = 240

// 贴底跟随阈值（80px）随状态实现移交 useStickToBottom（BOTTOM_FOLLOW_THRESHOLD_PX 同值）；
// 原「长度锚底」路径（deps=displayMessages.length）对流式增长永不触发，已由
// RO+rAF 控制器替换（F21 R14C；红证见 test_reports/f21/r14/l5/）。

// 治理回传消息前缀（push 通道注入父会话的 user 角色消息，见症状①修复）
const GOVERNANCE_PUSH_PREFIX = '[治理回传]'

// ============ P5 renderer 收窄：组列表数组引用稳定（2026-11-22） ============
// 背景（P5 冻结证据）：终态块同步 commit 仍 ~300ms；块实体表每次更新都会换引用 ⇒
// `groupedMessages` 重算 ⇒ 即使每组数组被 reconciled 复用，`entries.map` 仍产出**新外层数组**
// ⇒ 下游列表/虚拟器按新数组整体重渲染。
// 语义：本次 entries 与上一轮逐项相同（同 key + 同组数组引用）⇒ 直接返回上一轮数组本体。
// 保持：`__st2_ablate_a2 === true` = 旧行为（返回原始 entries，且不更新 prevRef）；
// 既有 reconciled 逻辑 / 空泡判定 / 滚动行为不变；块状态展示仍由组内 `MessageBlockRenderer`
// 按本消息 block ids 窄化订阅（MessageMenubar / MessageOutline 同口径），父列表不驱动块状态。
// 回滚：`globalThis.__eureka_p5_render_narrow === false` ⇒ 新分支短路（返回 reconciled 新数组，
// 与 P5 前逐字等价）。
export type GroupedMessageEntries = [string, (Message & { index: number })[]][]

export function isP5RenderNarrowEnabled(): boolean {
  try {
    const value = (globalThis as unknown as Record<string, unknown>).__eureka_p5_render_narrow
    return value !== false
  } catch {
    return true
  }
}

/**
 * 组列表对账 + 外层数组引用稳定（纯函数；导出供红先证单测）。
 * - `ablate` = `__st2_ablate_a2`：true ⇒ 逐字旧行为（返回 `entries`，不做对账）。
 * - 逻辑面等值复用（St2 加强版）：同 id/位次/角色/状态且 blocks id 列逐项相同 ⇒ 复用上一轮克隆体。
 * - P5：对账后全项逐引用相同（同 key + 同组数组）⇒ 返回 `prev` 本体（不产生新数组）。
 */
export function stabilizeGroupedEntries(
  entries: GroupedMessageEntries,
  prev: GroupedMessageEntries,
  ablate: boolean
): GroupedMessageEntries {
  if (ablate) return entries
  const sameBlocks = (a?: readonly string[], b?: readonly string[]): boolean => {
    if (a === b) return true
    if (!a || !b || a.length !== b.length) return false
    for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return false
    return true
  }
  const prevMap = new Map(prev)
  const reconciled = entries.map(([key, arr]) => {
    const prevGroup = prevMap.get(key)
    if (!prevGroup || prevGroup.length !== arr.length) {
      return [key, arr] as [string, (Message & { index: number })[]]
    }
    let changed = false
    const out = arr.map((m, i) => {
      const p = prevGroup[i]
      const logicalSame =
        !!p &&
        p.id === m.id &&
        p.index === m.index &&
        p.role === m.role &&
        (p as { status?: unknown }).status === (m as { status?: unknown }).status &&
        sameBlocks(p.blocks as string[], m.blocks as string[])
      if (logicalSame) {
        return p
      }
      changed = true
      return m
    })
    return changed
      ? ([key, out] as [string, (Message & { index: number })[]])
      : ([key, prevGroup] as [string, (Message & { index: number })[]])
  })
  if (!isP5RenderNarrowEnabled()) return reconciled
  const identical =
    reconciled.length === prev.length &&
    reconciled.every((pair, i) => pair[0] === prev[i][0] && pair[1] === prev[i][1])
  return identical ? prev : reconciled
}

// E19 修复③（T9-J.3，2026-09-29）：historyStateByTopic 三值信封的 UI 消费点——
// 信封在 store 层完整（T9-B.2），但此前全仓组件消费点 = 0 → unavailable 兑现为
// 静默空白（J.1 §一 面③，「点进去空白」现象）。reason 映射与
// HistoryUnavailableReason（newMessage.ts:43）同构；文案内联中文 = 主线程裁决②
// 口径（不修改 locales 文件，locales 授权留后续批次）。
const HISTORY_UNAVAILABLE_TEXT: Record<string, string> = {
  'mapping-missing': '会话映射缺失，暂无法加载历史',
  'kernel-unreachable': '内核不可达，历史暂不可用',
  'fetch-error': '历史加载失败',
  'ipc-error': '历史加载失败',
  'session-gone': '该会话的核侧历史已不存在（内核中已找不到该会话）'
}

// F21 R15 Lane E / E 案（A3）：先画本地 · 后台对账细条文案（内联中文 = E19 裁决②口径）
const SUBAGENT_SYNCING_TEXT = '已先呈现本地记录，正在与内核对账…'

// 2026-12-12 子会话模型归因：核 `/state.model` 形状兼容（str / {model_id, provider} /
// {id, providerID}）。变更档 .trae/documents/20261212_模块8_子会话模型归因与分段修复.md。
function parseKernelModel(raw: unknown): { modelId?: string; provider?: string } {
  if (typeof raw === 'string') {
    const id = raw.trim()
    return id ? { modelId: id } : {}
  }
  if (raw && typeof raw === 'object' && !Array.isArray(raw)) {
    const obj = raw as Record<string, unknown>
    let modelId: string | undefined
    for (const candidate of [obj.model_id, obj.id]) {
      if (typeof candidate === 'string' && candidate.trim()) {
        modelId = candidate.trim()
        break
      }
    }
    let provider: string | undefined
    for (const candidate of [obj.provider, obj.providerID]) {
      if (typeof candidate === 'string' && candidate.trim()) {
        provider = candidate.trim()
        break
      }
    }
    return { modelId, provider }
  }
  return {}
}

type Props = {
  agentId: string
  sessionId: string
  /**
   * S2-b「委派显式展示」只读模式：子会话视图（childSessionId）使用。
   * readOnly 仅禁用输入位，不跳过数据管线（A4）——子会话只读视图走与主会话
   * 同一条数据通路（同样的核快照回填），输入框由父级（AgentChat）隐藏。
   * （原「readOnly=true 时跳过 store 拉取与实时流订阅」表述已废除：f14 SB5 / E39。）
   */
  readOnly?: boolean
}

const AgentSessionMessages = ({ agentId, sessionId, readOnly = false }: Props) => {
  // readOnly（子会话只读视图）：childSessionId 是内核 Homura 子会话，Cherry 无对应
  // session，useSession 会 404；且只读视图不需要 session（模型 fallback 走 agent）。
  // 传 null 使 SWR key 为空、不发起请求。
  const { session, isLoading: isSessionLoading } = useSession(readOnly ? null : agentId, readOnly ? null : sessionId)
  const sessionTopicId = useMemo(() => buildAgentSessionTopicId(sessionId), [sessionId])
  const compactionSessionId = useEurekaSessionId(sessionTopicId)
  const compactionStatus = useCompactionStatus(compactionSessionId)
  const succeededCompaction =
    compactionStatus?.operation?.state === 'succeeded' ? compactionStatus.operation : null
  // C3（2026-12-09）：运行相位——模型生成 tool_calls 参数期间无可见帧，文本已可见时也需
  // 底部运行条（不再只剩三点/无信号）。相位由 onChunk 拦截 phase chunk 写入本 store。
  const agentRuntimePhase = useAgentRuntimePhase(sessionTopicId)
  // 模块17 #8：双态观察（仅主会话视图启用；子会话只读视图由集群树/头部徽标承载）。
  // 传输事件永不写生命周期终态；读失败只保留上一帧（unknown≠dead）。
  const sessionStatus = useSessionStatusView(sessionId, { enabled: !readOnly })
  // Use the same hook as Messages.tsx for consistent behavior
  const rawMessages = useTopicMessages(sessionTopicId)
  const { messageNavigation } = useSettings()
  const dispatch = useAppDispatch()
  // F17 R7-B3-P2 消融开关（仅测量用，默认关、零行为变更、可回退）：
  // window.__b3_ablate_asmsg === 1 ⇒ 本组件的「整表 entities 订阅」用恒等 equalityFn
  // （永不因 entities 换引用而重渲），用于判定「任何 messageBlocks 变化即整表重渲」是否为
  // 固定成本（~44ms）的来源。未命中/未设置 ⇒ equalityFn=undefined（与改前逐字等价）。
  const __b3AblateAsMsg = (globalThis as { __b3_ablate_asmsg?: number }).__b3_ablate_asmsg === 1
  if (__b3AblateAsMsg) {
    ;(globalThis as { __b3_abl_hit_asmsg?: number }).__b3_abl_hit_asmsg =
      ((globalThis as { __b3_abl_hit_asmsg?: number }).__b3_abl_hit_asmsg ?? 0) + 1
  }
  const blockEntities = useAppSelector(
    messageBlocksSelectors.selectEntities,
    __b3AblateAsMsg ? () => true : undefined
  )

  // R13 D 案4：渲染层回合合并（cached ref stable——无碎片/组成不变时引用复用，
  // 保 R6-St2 memo 链）。根因与语义见 turnCoalesce.ts 头注。
  // F21 R15 Lane F（2026-10-11）：块实体表作为归并时间源传入（碎片块按 createdAt 归位；
  // 表变化但块序逻辑等值 ⇒ 输出引用复用，防流式期 memo 链击穿）。
  const messages = useMemo(() => coalesceTurnFragments(rawMessages, blockEntities), [rawMessages, blockEntities])

  // Ensure messages are loaded when session changes (e.g. navigating from task logs)
  //
  // f14 SB5 / E39（公理 A4）：readOnly **不跳过数据管线**——子会话只读视图走与主会话
  // 同一条数据通路（同样的核快照回填）；只读只影响「输入位缺席（父级不渲染输入栏）+
  // 重试按钮隐藏 + useSession 拉取」。原 `if (readOnly) return` 已废除。
  //
  // F-L/F-M Batch 2（2026-08-30）：核为唯一权威持久层。打开视图时若主进程 relay
  // 标记 dirty（离开期间有新事件且无人观看）或本地无缓存 → 先经核快照回填
  // （loadAgentSessionMessagesThunk → AgentMessage_GetHistory → fetchKernelSessionMessages
  // + kernelMessagesToPersisted），再清除 dirty；未脏有缓存则直接读 store（拓扑同构：
  // 流式=bus 实时帧叠加，静止=核快照填充，组件不区分）。否则走既有 Cherry DB 加载。
  // P3-1（S4.5 T9/F-N，2026-09-01）：订阅本 topic 消息计数标量——-1=无缓存键，
  // >=0=有缓存（含空缓存）。他 topic 写入不再触发本 effect；整表 identity 订阅
  // 是快照回填自激循环的 deps 缺陷（红锚：GetHistory 自激 50 次/分钟窗口）。
  const sessionMessageCount = useAppSelector((state) => state.messages.messageIdsByTopic[sessionTopicId]?.length ?? -1)
  // E19 修复③：topic 级「历史暂不可用」标记消费——unavailable 显式提示（失败
  // 关闭分支），权威 REPLACE 成功自动清标记（自愈分支 a，newMessage.ts 既有路径）。
  const historyState = useAppSelector((state) => state.messages.historyStateByTopic[sessionTopicId])
  // f13 D-3a（2026-09-23）：挂载期无条件一次核快照对账。
  // 红侧实证（evidence/B3/case6·case9）：原条件 `dirty || !hasCache` 漏了第三态
  // 「本地有部分缓存且 dirty 已清」——reload 后核真值中未进本地缓存的消息永久缺席
  // （5/20 到场、滚扫不补；R3 user prompt 选择性缺席）。首次对账每 (sessionId ×
  // 挂载) 恰一次，不随 sessionMessageCount 变化自激（F-N 红锚 GetHistory ≤2 次/
  // topic 分钟窗口不受影响——snapshotLoop.test.tsx 继续约束）。
  const didInitialSyncRef = useRef(false)
  useEffect(() => {
    let cancelled = false
    // F20 RT / D2（2026-10-12）：busy 回放消费——mount 无条件单发核运行态探针（fail-soft）。
    // running=true ⇒ ① setTopicLoading(true)（停止键 canAbort / 呼吸三点供能）② 冻结
    // exchangeGuard 重验（await 后复检 isComplete——对齐 R15 Lane F reviveFrozenExchangeIfKernelBusy
    // :401-437 的 reset 前重验语义，不改其本体）再 reset；与 GetHistory 信封 running 消费
    // （loadAgentSessionMessagesThunk）幂等共存。契约（Track M）：
    // getKernelRunningState → {running, kernelSessionId?, source}。
    // 实现注：内联于组件（不经 messageThunk 命名导入）——messageThunk 为组件测试高密度
    // mock 面（§4.8 行为差异 1 导出面完整性），新增命名导出会炸既有 mock 面
    // （d4fastswitch 等以 window.api 探针计数为仪器，契约咬合见其测试头注）。
    const consumeKernelRunningState = async () => {
      try {
        const probe = await window.api.agentSessionStream.getKernelRunningState(sessionId)
        if (cancelled) return
        // W3b（2026-10-12，变更档 20261012_模块0_F20RT在飞映射补腿批.md）：核 id 提示写入
        // （反应式外部 store '@renderer/store/kernelIdHints'，底层 globalThis 键
        // '__eurekaKernelIdHints'，与 messageThunk.guardKernelIdHintFallback 同键——组件侧
        // 不 import messageThunk：见该文件头注 mock 面证据）。幂等覆写、终态/卸载不清
        // （会话↔核会话绑定跨回合稳定）；供 D3 守卫在首回合在飞窗（消息面 agentSessionId
        // 全 miss）解析核 id，防 fail-open 清 loading。running 与否均写（绑定与运行态无关）。
        // 2026-12-10 起写入 bump 版本 + 通知 ⇒ useEurekaSessionId 订阅者即时重算（压缩状态不再丢）。
        if (probe?.kernelSessionId) {
          rememberKernelIdHint(sessionId, probe.kernelSessionId)
        }
        if (probe?.running !== true) return
        dispatch(newMessagesActions.setTopicLoading({ topicId: sessionTopicId, loading: true }))
        // 2026-12-08 叶 R（方案 §2.2 窗口 E）：mount 核探针确认 running ⇒ 补种 run 意图
        // （重挂载后 runIntent 丢失的恢复路径；幂等）。
        markRunIntent(sessionTopicId, { rootSessionId: sessionId, kind: 'recover' })
        if (exchangeGuard.isComplete(sessionId)) {
          exchangeGuard.reset(sessionId)
          logger.info('F20 RT D2: mount busy replay re-armed loading + reset exchange guard', {
            sessionId,
            kernelSessionId: probe.kernelSessionId,
            source: probe.source
          })
        }
      } catch (error) {
        logger.warn('F20 RT D2: getKernelRunningState failed (fail-soft)', { sessionId, error: String(error) })
      }
    }
    void consumeKernelRunningState()
    const syncFromKernel = async () => {
      try {
        const dirtyRes = await window.api.agentSessionStream.isSessionDirty(sessionId)
        const hasCache = sessionMessageCount >= 0
        if (cancelled) return
        // F19 E4 / 4.2（2026-10-05）：didInitialSync 上提为模块级 per-session 集
        //（isInitialSynced，跨重挂载存活）——重挂载（无 dirty + 有缓存 + 本断面已
        // 同步过）走本地 loadTopicMessagesThunk，不再无条件核快照重拉（「进子视图
        // 重放两遍」体感抑制之一）。dirty / 无缓存 / 未同步 ⇒ 快照重拉（P3-3 边沿：
        // 离开期间新事件由 relay 置脏 ⇒ 切回仍对账；数据完整性由「核为唯一权威
        // 持久层」兜底）。进程重启集空 ⇒ 冷启动首挂载对账不变。
        const hasSynced = didInitialSyncRef.current || isInitialSynced(sessionId)
        // F21 R15 Lane F（C 案渲染侧）：丢帧疑云（上一断面离开时有活动流——无人订阅窗口
        // 可能丢帧）⇒ 与 dirty 等价地强制核快照回补（m2 §三-放大环2 恒零回补之修）。
        const frameGapSuspect = isFrameGapSuspect(sessionId)
        // 2026-12-09 旧内容闪入新对话修复：本断面已同步过（hasSynced）且回合进行中 ⇒ 延迟核快照。
        // 该窗口内核快照尚不含本回合，REPLACE 会把刚置入的乐观回合从 messageIdsByTopic 冲掉，
        // 随后 coalesceTurnFragments 跨回合折叠（上一回合 assistant 无 askId + 新回合 assistant 带
        // askId）⇒ 人类所见「旧内容闪入新对话」。以 hasSynced 为门、不误伤 mount 冷启/busy 回放
        //（F20 RT D2 依赖 mount 快照）。回合收口（assistant 终态 / runIntent 收回）后自然放行。
        const storeNow = store.getState().messages
        const idsNow = storeNow.messageIdsByTopic[sessionTopicId] ?? []
        const msgsNow = idsNow.map((id) => storeNow.entities[id]).filter((m): m is Message => !!m)
        const turnInProgressNow = isAgentTurnInProgress(msgsNow, isRunIntentActive(sessionTopicId))
        // 2026-12-10 第二通道收敛（变更档 20261210_模块8_回合重放与重复渲染修复.md §五）：
        // 取数模式抽为纯函数。危险窗 = 冷启动 `!hasSynced ∧ turnInProgressNow`：修前仍 REPLACE，
        // 核快照尚不含本回合 ⇒ 乐观回合被冲掉 ⇒ coalesce 折叠旧内容（旧内容闪入新对话）。
        // 现改走 add-only 对账合并（runStallMerge，保留乐观回合、仍取核快照）。F20 RT D2 的
        // mount busy replay 由「空 store ∧ 非进行中 ⇒ replace」保留（重启恢复 running 回合仍取快照）。
        const snapshotMode = decideKernelSnapshotMode({
          dirty: !!dirtyRes?.dirty,
          hasCache,
          hasSynced,
          frameGapSuspect,
          turnInProgress: turnInProgressNow
        })
        // F21 R18 J3（2026-10-12，变更档 20261012_模块8_R18委派卡丢帧链修复.md §2.3）：
        // 机制终判观测（D4 §五-3 触发源 (a)/(b)/(c) 归属）——syncFromKernel 每次执行落一条
        // 原因向量（renderer console.info 经 LoggerService；CDP 采集）。仅观测，零行为变更。
        logger.info('[R18 J3] syncFromKernel reason vector', {
          sessionId,
          mode: snapshotMode,
          branch: snapshotMode === 'replace' ? 'kernel-snapshot' : snapshotMode === 'merge' ? 'kernel-merge' : 'local-cache',
          dirty: !!dirtyRes?.dirty,
          hasCache,
          hasSynced,
          frameGapSuspect,
          turnInProgress: turnInProgressNow,
          sessionMessageCount
        })
        if (snapshotMode === 'merge') {
          // 冷启动首挂载 + 回合进行中：add-only 对账合并（绝不 REPLACE、保留乐观回合、仍取核快照）。
          // 不清 dirty / 不置 didInitialSync——回合收口后 turnInProgressNow 转 false 自然回落 replace。
          if (!cancelled) setKernelReconcilePending(true)
          try {
            await dispatch(runStallMerge(sessionId))
            logger.info('[R18 J3] cold-mount in-progress turn → reconcile-merge (preserve optimistic, no REPLACE)', {
              sessionId
            })
          } finally {
            if (!cancelled) setKernelReconcilePending(false)
          }
        } else if (snapshotMode === 'replace') {
          // F21 R17 D5（2026-10-11）：标记语义收紧为「拉取**成功**才置位」——由
          // runInitialSnapshotSyncOnce 承担（per-session 单飞 + mark-after-pull）。
          // 修前「未拉先标（此处原 didInitialSyncRef/markInitialSynced 先行置位）+
          // 取消吞噬（`if (cancelled) return` 位于 thunk 之前）」使会话被永久标记
          // 已同步而核快照从未拉取（tab 冷挂载历史全缺且重入不恢复；R15V §八）。
          // dirty 或无缓存或首挂载：核快照回填（覆盖本地缓存）。
          // P3-2（F-N）：先清 dirty 再拉快照——消灭「clear 在飞、effect 重跑读
          // dirty 仍 true」竞态窗口（含 cleanup 的 cancelled 守卫把后置 clear 整
          // 体跳过的形态）；clear 后新到帧由 relay 重新置脏（P3-3 边沿），若引起
          // 本 topic 计数真实变化则触发一次补偿拉取，计数稳定即收敛。
          // F21 R15：疑云标记改由**成功落定后**清（失败保留待下挂载重试；拉取恰好
          // 一次——单飞在途保证；无界循环护栏）。
          // F21 R15 Lane E（A1+A3）：对账在飞窗置位（含 clearSessionDirty 前置小窗）——
          // 收敛在 finally：不随 warm 重跑/cleanup 提前清零（否则「拉取在飞
          // 期间 store 计数变化触发 effect 重跑」会把窗标记误清、细条/演出误撤）；
          // 卸载后 setState 为 no-op，无需 cancelled 守卫。
          if (!cancelled) setKernelReconcilePending(true)
          try {
            // F21 R17 D5：单飞共享在途——重跑/重挂载加入同一拉取（不重复 GetHistory）；
            // 取消不再吞掉在途（本 await 以成功落定收口，成功即登记）。
            await runInitialSnapshotSyncOnce(sessionId, async () => {
              await window.api.agentSessionStream.clearSessionDirty(sessionId)
              await dispatch(loadAgentSessionMessagesThunk(sessionId))
            })
            clearFrameGapSuspect(sessionId)
            didInitialSyncRef.current = true
          } finally {
            setKernelReconcilePending(false)
          }
        } else {
          void dispatch(loadTopicMessagesThunk(sessionTopicId))
        }
      } catch {
        // dirty 查询失败（IPC 异常）：回退既有 Cherry DB 加载，不阻塞视图
        if (!cancelled) void dispatch(loadTopicMessagesThunk(sessionTopicId))
      }
    }
    void syncFromKernel()
    return () => {
      cancelled = true
    }
  }, [dispatch, readOnly, sessionId, sessionTopicId, sessionMessageCount])

  // F17 R4 / K-c·F1（2026-10-06）：帧预算哨兵挂载（引用计数；哨兵自身 1Hz 采样 +
  // 隐藏页跳过，采样成本有界）。翻涌期（装饰动画持续 ≥4s）对无内容动画降频至
  // ≤30fps 观感、窗口回落后自动恢复（content-aware，内容动画零触碰）。
  useEffect(() => {
    const release = startFrameBudgetSentinel()
    return release
  }, [])

  // Use agent's model as fallback when session model is not yet available
  const { agent } = useAgent(agentId)
  const agentModelRef = useRef(agent?.model)
  agentModelRef.current = agent?.model

  // Subscribe to real-time IM channel stream chunks and render via BlockManager pipeline
  const streamCtrlRef = useRef<ChannelStreamController | null>(null)

  // ============ 2026-12-12 子会话模型归因与分段修复（变更档
  // .trae/documents/20261212_模块8_子会话模型归因与分段修复.md） ============
  // 只读子会话没有 session 对象（useSession 传 null），实时流建 assistant 时只能取全局
  // agent.model，与核逐条 data.model 不一致 ⇒ 同屏 A/B 两头像；实时消息无 turnId 又与历史
  // 带 turnId 的尾消息被 turnCoalesce 拆成两段。此处从核 /state 取权威 model/running，对实时
  // assistant 做幂等归因（纠 model + running 时补尾消息 turnId）。仅新增区段：不改订阅生命周期
  // / turnCoalesce 语义 / 既有 W/AJ/AR/AK 区段。
  const kernelAttributionRef = useRef<{
    modelId?: string
    provider?: string
    running: boolean
    runStartSeq?: number
  } | null>(null)
  const readOnlyRef = useRef(readOnly)
  readOnlyRef.current = readOnly
  const applyKernelAttribution = useCallback(
    (messageId: string) => {
      const attr = kernelAttributionRef.current
      if (!attr) return
      try {
        const messagesState = store.getState().messages
        const msg = messagesState.entities[messageId]
        if (!msg) return
        const updates: Partial<Message> & { turnId?: string } = {}
        let changed = false
        // ① model 归因：内核模型与实时消息不一致 ⇒ 纠正（头像回到核模型）。
        if (attr.modelId && msg.model?.id !== attr.modelId) {
          updates.model = { id: attr.modelId, provider: attr.provider ?? '', name: '', group: '' }
          updates.modelId = attr.modelId
          changed = true
        }
        // ② 分段归因：只读子会话 ∧ 核 running ∧ 实时消息无 turnId，且其前一条为带 turnId 的
        //    assistant 尾消息 ⇒ 补同一 turnId，交由既有 turnCoalesce 合并为一段（消除「多开一段」）。
        //    同回合校验（2026-12-12 硬化，防「自主回合无 user-message / 挂载竞态」把新回合实时
        //    消息误挂到上一回合 ⇒ 跨回合错并）：全部满足才补，任一不满足宁可保留「多开一段」。
        if (readOnlyRef.current && attr.running && !(msg as { turnId?: string }).turnId) {
          const ids = messagesState.messageIdsByTopic[sessionTopicId] ?? []
          const idx = ids.indexOf(messageId)
          if (idx > 0) {
            const prev = messagesState.entities[ids[idx - 1]]
            const prevTurnId = (prev as { turnId?: string } | undefined)?.turnId
            if (prev?.role === 'assistant' && prevTurnId) {
              // ① prev.turnId 对应的 user 消息在场且 role=user；
              const turnUser = messagesState.entities[prevTurnId]
              const turnUserSeq = (turnUser as { seq?: unknown } | undefined)?.seq
              const runStartSeq = attr.runStartSeq
              // ② 该 user 的 seq 为 number（history 投影携带 seq）；
              // ③ 核 runStartSeq 为 number 且 turnUser.seq > runStartSeq（本回合 opener 在 run 起点
              //    之后；自主回合无新 user 时 opener 早于 run 起点 ⇒ 自然不满足）。
              if (
                turnUser?.role === 'user' &&
                typeof turnUserSeq === 'number' &&
                typeof runStartSeq === 'number' &&
                turnUserSeq > runStartSeq
              ) {
                updates.turnId = prevTurnId
                changed = true
              }
            }
          }
        }
        // 幂等：无变化不 dispatch（防自激循环）。
        if (!changed) return
        dispatch(newMessagesActions.updateMessage({ topicId: sessionTopicId, messageId, updates }))
      } catch {
        // fail-soft：归因失败保持现状。
      }
    },
    [dispatch, sessionTopicId]
  )
  // 供流 effect 内部（onChunk / getOrCreateStream）读取最新闭包，避免加入 effect 依赖触发重订阅。
  const applyKernelAttributionRef = useRef(applyKernelAttribution)
  applyKernelAttributionRef.current = applyKernelAttribution

  // B. 内核状态拉取（仅只读子会话）：失败 / 形状不符静默 fail-soft（保持现状，不伪造模型）。
  useEffect(() => {
    if (!readOnly) return
    let cancelled = false
    const fetchKernelState = async () => {
      try {
        const fn = window.api?.agentSessionStream?.getKernelSessionState
        if (typeof fn !== 'function') return
        const res = await fn(sessionId)
        if (cancelled || !res?.ok || !res.data) return
        const data = res.data as Record<string, unknown>
        const rawState = typeof data.state === 'string' ? data.state : ''
        // 核状态取 idle/busy/terminal；running/stopping 视为运行中（防御性兼容其它视图）。
        const running = rawState === 'busy' || rawState === 'running' || rawState === 'stopping'
        const { modelId, provider } = parseKernelModel(data.model)
        // run_start_seq：本轮 run 的起点序号（缺失 / 非 number = undefined；同回合校验用）。
        const runStartSeq =
          typeof data.run_start_seq === 'number' && Number.isFinite(data.run_start_seq)
            ? data.run_start_seq
            : undefined
        kernelAttributionRef.current = { modelId, provider, running, runStartSeq }
        const ctrl = streamCtrlRef.current
        if (ctrl) applyKernelAttributionRef.current(ctrl.assistantMessageId)
      } catch {
        // fail-soft
      }
    }
    void fetchKernelState()
    return () => {
      cancelled = true
    }
  }, [readOnly, sessionId])

  // E. 历史晚到：render 侧 messages 计数变化（历史尾消息到达）时，对当前实时消息再归因一次
  // （补 model / turnId；幂等）。
  const messagesLengthForAttribution = messages.length
  useEffect(() => {
    const ctrl = streamCtrlRef.current
    if (!ctrl) return
    applyKernelAttributionRef.current(ctrl.assistantMessageId)
  }, [messagesLengthForAttribution, sessionTopicId])

  // ???/??????????????????????????
  // ?????? loading / ??????????? probe?????????????
  useEffect(() => {
    const onSessionTerminal = (event: Event): void => {
      const detail = (
        event as CustomEvent<{ id?: string; state?: string; runId?: string | null; endedAt?: string | null }>
      ).detail
      if (!detail?.id || detail.id !== sessionId) return
      if (detail.state !== 'cancelled' && detail.state !== 'failed') return
      // 2026-12-08 叶 R（D2）：仅「run 匹配」终态才收回 intent/overlay——旧 run 终态不得清新 run。
      const gate = terminalMatchesRun(detail, currentRunIdOf(sessionId), currentRunStartOf(sessionId))
      if (!gate.matched) return
      // 根终态到达 ⇒ 收回 run 意图 + 停止 overlay（不再等 TTL / 轮询）。
      clearRunIntent(sessionTopicId)
      clearSubagentStopIntent(sessionId)
      dispatch(newMessagesActions.setTopicLoading({ topicId: sessionTopicId, loading: false }))
      connectionRecoveryCoordinator.notifyTerminalFrame(sessionId, 'complete')
      exchangeGuard.markComplete(sessionId)
      if (streamCtrlRef.current) {
        streamCtrlRef.current.complete()
        streamCtrlRef.current = null
      }
    }
    window.addEventListener('eureka:session-terminal', onSessionTerminal)
    return () => window.removeEventListener('eureka:session-terminal', onSessionTerminal)
  }, [dispatch, exchangeGuard, sessionId, sessionTopicId])

  // F17 R5 / B4（M5/M8）：本会话最近一次渲染侧进展时间戳（每次收到本会话帧更新）——
  // 供协调器判定「渲染侧静默超窗」（核 busy 而本地无帧 ⇒ 触发重订阅/管线重建）。
  const lastProgressAtRef = useRef<number>(Date.now())
  const sessionRef = useRef(session)
  sessionRef.current = session
  // F21 R14C / 案4 ③：子会话「新流开启」边沿（readOnly 子视图无发送入口，恢复条件③）。
  // loadingMap 现无生产消费方（磁盘实证 useLoading 零调用），以流开启边沿同语义替代：
  // 上一流收口后收到 user-message / 被接受的起始类帧 ⇒ recoverToBottom（直接回底）。
  const streamActiveRef = useRef(false)
  // 控制器 ref 持有：流订阅 effect 声明早于 useStickToBottom 调用位置（TDZ），经 ref 读取。
  const stickRef = useRef<StickToBottomController | null>(null)

  // Guard: once the current exchange is done (complete/error/unmount-with-open-stream),
  // prevent getOrCreateStream() from creating a second assistant message if any
  // late-arriving chunk events are processed after the controller is cleared.
  // f14 SB5 / E40：守卫上提为**模块级** `exchangeGuard`（per-session，跨组件重挂载存活）——
  // 原组件本地 ref 在「切出到子会话视图再切回」的重挂载中归零，导致迟到帧重建流 →
  // 新建 assistant 消息（IV1 违反）。本地 ref 语义不变，仅作用域上提。

  useEffect(() => {
    // f14 SB5 / E39（公理 A4）：readOnly **不跳过实时流订阅**——子会话只读视图走与主
    // 会话同一条数据通路。原 `if (readOnly) return` 已废除；只读仅由父级不渲染输入栏体现。

    let cancelled = false
    let cleanupChunk: (() => void) | null = null
    let cleanupTerminal: (() => void) | null = null

    // D1（2026-12-10 验证回修 v2）：组件级订阅配平控制器（可注入）——mount init 与每次 reattach 的
    // **成功** subscribe 各计 1 次；卸载按计数逐次 unsubscribe 并归零；订阅抛错不计数。避免 A 的 IPC
    // refcount 在「reattach 重订阅无配对退订」下单调增长（bus listener 泄漏 + 永久抑制 drop→dirty）。
    const subscriptionController = createSessionSubscriptionController({
      subscribe: () => window.api.agentSessionStream.subscribe(sessionId),
      unsubscribe: () => {
        void window.api.agentSessionStream.unsubscribe(sessionId)
      }
    })
    // await 期间组件已卸载 ⇒ 补偿一次（releaseIfCancelled 只 drain 一次；未取消不消费计数）。
    const compensateSubscriptionIfCancelled = (): void => {
      subscriptionController.releaseIfCancelled(() => cancelled)
    }

    // F02-R9 H6：终态帧唯一消费入口（chunk 通道与 terminal 专用通道共用）。
    // 帧为状态类帧：不进消息流、不受 exchangeDone 守卫；处理链幂等（重复帧无副作用）。
    const handleTerminalRaw = (raw: unknown): void => {
      if (!isSubagentTerminalRawValue(raw)) return
      f02Mark('stream', raw.childSessionId)
      // P1-b（F02 R8）：默认普通 dispatch；仅显式 opt-in 时用 flushSync 同步提交（A/B）。
      const flushSyncDeps = isTerminalFlushSyncEnabled()
        ? {
            dispatch,
            getState: store.getState,
            flushSync: (fn: () => void) => {
              try {
                flushSync(fn)
              } catch {
                fn()
              }
            }
          }
        : { dispatch, getState: store.getState }
      void handleSubagentTerminal(raw, flushSyncDeps).catch((error) => {
        logger.warn('F20 terminal frame handling failed (fail-soft)', error as Error)
      })
    }

    const getOrCreateStream = () => {
      // R12 案2 (a)（2026-10-11）：已收口的流（complete/error/补产展示流自收口）不得
      // 复用——重建新流（向已关流 enqueue 抛「Invalid state」）；重建经活动消息复用
      // guard 咬合（终端摘除闭环由 setupChannelStream 内部承担）。
      if (streamCtrlRef.current && !streamCtrlRef.current.isClosed) return streamCtrlRef.current
      const ctrl = setupChannelStream(
        dispatch,
        store.getState,
        sessionTopicId,
        agentId,
        sessionRef.current?.model ?? kernelAttributionRef.current?.modelId ?? agentModelRef.current
      )
      streamCtrlRef.current = ctrl
      // C：建流后立即按内核模型归因（覆盖「创建时已带全局 model」的窗口）。
      applyKernelAttributionRef.current(ctrl.assistantMessageId)
      return ctrl
    }

    // F17 R5 / M5+M8（B4+B5）：渲染侧自愈阶梯（协调器 busy 静默超窗时调用）——
    //   R0 重订阅（幂等）→ R0' 管线重建（仅 channel 类；`streamCtrlRef=null` 时复用活动
    //   assistant 重建，避免覆盖 SSE 直驱 binding）→ R0'' 权威快照收敛（loadAgentSessionMessagesThunk，
    //   `isSameSnapshot` 同源签名比对）。每级执行后由协调器复探核真相；一致即停（进步性）。
    // 幂等护栏 = 同 id upsert（不新建消息）+ exchangeGuard（收口后迟到帧丢弃）。
    const reattach = async (): Promise<{ ok: boolean; detail?: string }> => {
      // D1：成功订阅计数 +1（抛错不计数）；await 期间已卸载则补偿一次退订。
      await subscriptionController.subscribeReattach()
      compensateSubscriptionIfCancelled()
      // R0' 管线重建（仅 channel 类；避免覆盖 SSE 直驱绑定）
      if (connectionRecoveryCoordinator.getBindingKind(sessionId) === 'channel' && !streamCtrlRef.current) {
        try {
          const ctrl = setupChannelStream(
            dispatch,
            store.getState,
            sessionTopicId,
            agentId,
            sessionRef.current?.model ?? kernelAttributionRef.current?.modelId ?? agentModelRef.current
          )
          streamCtrlRef.current = ctrl
          addAbortController(ctrl.assistantMessageId, () => {
            void window.api.agentSessionStream.abort(sessionId)
          })
          applyKernelAttributionRef.current(ctrl.assistantMessageId)
        } catch (error) {
          logger.warn('F17 R5 reattach pipeline rebuild failed', error as Error)
        }
      }
      // R0'' 权威快照收敛（同源签名比对；一致/更新均由协调器下一拍复探判定）
      const signatureOf = (): string => {
        const ids = store.getState().messages.messageIdsByTopic[sessionTopicId] ?? []
        const msgs = ids.map((id) => store.getState().messages.entities[id]).filter((m): m is Message => !!m)
        return sessionProjectionSignature(msgs)
      }
      const before = signatureOf()
      try {
        await dispatch(loadAgentSessionMessagesThunk(sessionId))
      } catch (error) {
        logger.warn('F17 R5 reattach snapshot convergence failed', error as Error)
      }
      const after = signatureOf()
      return { ok: true, detail: before === after ? 'snapshot-stable' : 'snapshot-updated' }
    }

    // 注入组件级钩子（跨 register 存活；binding 尚未注册时也生效）
    connectionRecoveryCoordinator.attachSessionHooks(sessionId, {
      reattach,
      lastLocalProgressAt: () => lastProgressAtRef.current
    })

    // Await subscribe before registering the chunk listener.
    // This ensures the main-process bus subscription is active before any
    // events can be published, eliminating the race where user-message is
    // published before the subscriber exists.
    //
    // F19 R4a（2026-10-06）：顺序调整为「先注册 onChunk、后 subscribe」——主进程 Subscribe
    // 处理器现会触发该层直接子补产帧（restoreDelegationBlocksForView 向本会话频道 publish），
    // 若监听在 subscribe 返回后才注册，订阅处理期发射的帧落在「订阅返回→监听注册」窗口内丢失。
    // 反向无风险：总线仅向已订阅频道推送，监听先注册不会收到未订阅帧（event.sessionId 过滤兜底）。
    // F21 R15 Lane F（F 案链①，m5 §1.5-3）：重入自愈——子会话退出视图仍被收口
    //（:490-496 现值语义保留），重入时若 guard 已收口而核侧该会话仍 busy ⇒ 复位 guard
    //（点开即恢复演出）。探针 = 既有 IPC getGovernanceChildStatus（主进程解析
    // cherry→kernel 映射 + 核 busy 真相；actor 取同 child 的 SUBAGENT 块 parentSessionId，
    // 缺失 ⇒ undefined——治理 registry 缺 actor 时 fail-closed 拒绝，无副作用）。
    // 失败关闭：`!ok`/非 busy/探针缺席 ⇒ 保持收口（sb5 E40 幂等语义不破）。
    // 单发无轮询；reset 前重验 guard（防探测期间新 complete 被误复位）。
    const reviveFrozenExchangeIfKernelBusy = async (): Promise<void> => {
      if (!readOnly || cancelled) return
      if (!exchangeGuard.isComplete(sessionId)) return
      try {
        const probeFn = window.api?.agentSessionStream?.getGovernanceChildStatus
        if (typeof probeFn !== 'function') return
        let actor: string | undefined
        try {
          const entities = (
            store.getState() as {
              messageBlocks?: {
                entities?: Record<
                  string,
                  { type?: string; childSessionId?: string | null; parentSessionId?: string | null } | undefined
                >
              }
            }
          ).messageBlocks?.entities
          for (const block of Object.values(entities ?? {})) {
            if (block?.type === 'subagent' && block.childSessionId === sessionId && block.parentSessionId) {
              actor = block.parentSessionId
              break
            }
          }
        } catch {
          actor = undefined
        }
        const probe = await probeFn(sessionId, actor)
        if (cancelled) return
        if (probe?.ok && probe.status === 'running' && exchangeGuard.isComplete(sessionId)) {
          exchangeGuard.reset(sessionId)
          logger.info('F21 R15 F: frozen subagent exchange revived (kernel busy on re-entry)', { sessionId, actor })
        }
      } catch {
        // 探针失败关闭：保持收口（不猜测）
      }
    }

    const init = async () => {
      cleanupChunk = window.api.agentSessionStream.onChunk((event) => {
        // #region debug-point u6-question-card-lost
        if (event.type === 'chunk' && event.chunk && (event.chunk as { type?: string }).type !== 'text-delta') {
          logger.info('[DBG-U6] onChunk', {
            eventSessionId: event.sessionId,
            chunkType: (event.chunk as { type?: string }).type,
            componentSessionId: sessionId
          })
        }
        // #endregion
        // F17 R5 / M1（2026-10-06）：全局连接态边沿（断/回）——恢复协调器触发源。
        // 广播帧（sessionId='$global'）先于会话过滤分派；按本视图会话投递
        // （协调器 per-session 注册表过滤——无绑定的会话零副作用）。
        if (event.type === 'connection-state') {
          connectionRecoveryCoordinator.notifyConnectionState(
            sessionId,
            !!event.connection?.connected,
            event.connection?.atMs
          )
          return
        }
        if (event.sessionId !== sessionId) return

        // F17 R5 / B4（M5/M8）：本会话任何帧到达 = 渲染侧进展（供协调器「静默超窗」判定）
        lastProgressAtRef.current = Date.now()
        connectionRecoveryCoordinator.noteLocalProgress(sessionId)

        if (event.type === 'user-message' && event.userMessage) {
          // A new exchange starts — reset the done flag（模块级 guard）
          exchangeGuard.reset(sessionId)
          // F21 R14C ③：子会话新流开启边沿（上一流已收口 + 新 user-message ⇒ 直接回底）
          if (readOnly && !streamActiveRef.current) stickRef.current?.recoverToBottom()
          streamActiveRef.current = true
          addChannelUserMessage(dispatch, sessionTopicId, agentId, event.userMessage.text, event.userMessage.images)
          const ctrl = getOrCreateStream()
          if (ctrl) {
            // Register abort callback so the input bar's stop button can abort the main process stream
            addAbortController(ctrl.assistantMessageId, () => {
              void window.api.agentSessionStream.abort(sessionId)
            })
          }
        } else if (event.type === 'chunk' && event.chunk) {
          // C3（2026-12-09）：运行相位帧——拦截入相位 store（key=sessionTopicId），不物化
          // assistant、不进文本流（三点不再作唯一信号；文本已可见时也不丢运行条）。
          if ((event.chunk as { type?: string }).type === 'eureka-agent-phase') {
            const p = event.chunk as unknown as { phase?: unknown; tools?: unknown; atMs?: unknown }
            setAgentRuntimePhase(sessionTopicId, {
              phase: typeof p.phase === 'string' ? p.phase : '',
              tools: Array.isArray(p.tools) ? p.tools.map((t) => String(t)) : [],
              atMs: typeof p.atMs === 'number' && Number.isFinite(p.atMs) ? p.atMs : Date.now()
            })
            return
          }
          // 任意可见输出帧到达 ⇒ 结束相位。
          clearAgentRuntimePhase(sessionTopicId)
          // S4.5 T6：U6 结构化人机信号——拦截入 u6Signal store（按 signal_id 去重，
          // 四桶分形），不进 BlockManager 文本流（AiSdkToChunkAdapter 对未知 part
          // 静默忽略，此处显式拦截保证信号不流入文本管线）。
          if (event.chunk.type === 'eureka-u6-signal' && event.chunk.signal) {
            // F1（2026-09-04 跨会话驻留修复）：打到达频道戳——上方守卫已保证
            // event.sessionId === 本组件 sessionId，到达频道即属主会话；
            // 渲染层内部元数据（可选字段），不触碰 U6 契约形状。
            dispatch(
              u6SignalActions.signalReceived({
                ...(event.chunk.signal as U6Signal),
                channel_session_id: sessionId
              } as U6Signal)
            )
            return
          }
          // F20 C2-3（2026-10-08，Task 7）：子会话终态帧（停止确证即收口——帧为权威路径）。
          // 状态类帧与 u6-signal 同型特判：不进消息流物化、不依赖流生命周期（停止时消息流
          // 可能已收尾）；载荷信封钉死 = chunk.rawValue（与 subagent-start/subagent-finish
          // 同构；v2 envelope 双层教训）。位序：会话过滤（上方）之后、mayConsumeChunk（下方）
          // 之前——状态帧不受 exchangeDone 守卫拦截。
          const terminalFrame = (event.chunk as { rawValue?: unknown }).rawValue
          if (isSubagentTerminalRawValue(terminalFrame)) {
            // H6 OFF / 能力未握手 / 回退路径：终态帧经普通 chunk 通道到达。
            f02Mark('route_chunk', terminalFrame.childSessionId)
            handleTerminalRaw(terminalFrame)
            return
          }
          // R9（G-T2b r4 P1 / r5 P1-1，2026-10-27）：ghost-only raw 帧早退。
          // `subagent-intent` / `subagent-intent-cancelled` 只服务集群树 overlay
          // （`useClusterIntentBridge` 直接旁听同一事件流），消息管线无块消费者。
          // 修前它们穿过 mayConsumeChunk → getOrCreateStream：每回合凭空开一条流，
          // 回合收敛时物化空 UNKNOWN 块/哨兵。位序：U6 / terminal 特判之后（二者
          // 必须先消费），mayConsumeChunk 之前（ghost-only 帧不参与 exchange 复位）。
          //
          // `subagent-start`：channel-bound 会话里 bus 是唯一建块路径 ⇒ 必须放行
          // （F3 委派块语义）；SSE-bound 会话里 start 已由 messageThunk SSE 路径建块，
          // bus 副本只喂 ghost bridge ⇒ 再进管线会开第二条流/UNKNOWN/哨兵副本（r5 P1-1）。
          const r9RawType = (event.chunk as { rawValue?: { type?: unknown } }).rawValue?.type
          if (r9RawType === 'subagent-intent' || r9RawType === 'subagent-intent-cancelled') {
            return
          }
          if (r9RawType === 'subagent-start' && connectionRecoveryCoordinator.getBindingKind(sessionId) === 'sse') {
            return
          }
          // F2（2026-09-04 kernel 回合可见性）：kernel 侧自主回合（治理回传/推送
          // 续跑）无 user-message 总线事件先行——complete 置位的 exchangeDone 守卫
          // 会把其首帧静默丢弃。start 类帧（text-start/reasoning-start）只可能是
          // 新回合开头（同回合 start 必先于其 complete），据此复位守卫开新流；
          // 孤立迟到 delta 仍被丢弃（守卫原语义保留）。
          // F3：raw subagent-start 同为「kernel 侧新活动开头」（治理 dispatch 委派块
          // 具现帧），纳入复位判定；其余 raw（如补投的 subagent-finish）不复位。
          // f14 SB5 / E40：复位/丢弃判定经模块级 guard（跨重挂载存活）——收口后的
          // 孤立迟到帧不再重建流、不再新建 assistant 消息。
          const chunkType = (event.chunk as { type?: string }).type
          const rawType = (event.chunk as { rawValue?: { type?: string } }).rawValue?.type
          if (!exchangeGuard.mayConsumeChunk(sessionId, chunkType, rawType)) return
          // F21 R14C ③：接受帧 = 流活跃；「上一流已收口后首个接受帧」= 新流开启边沿
          // （收口后孤立迟到的非起始帧已被上方守卫丢弃，故此处首帧 ≈ 起始类帧）。
          if (readOnly && !streamActiveRef.current) stickRef.current?.recoverToBottom()
          streamActiveRef.current = true
          const chunkCtrl = getOrCreateStream()
          chunkCtrl?.pushChunk(event.chunk)
          // D：首内容帧（可能触发物化）后对同一 ctrl 再归因一次，覆盖「创建时实体尚未物化」的窗口。
          if (chunkCtrl) applyKernelAttributionRef.current(chunkCtrl.assistantMessageId)
        } else if (event.type === 'complete') {
          clearAgentRuntimePhase(sessionTopicId)
          exchangeGuard.markComplete(sessionId)
          streamActiveRef.current = false
          // F17 R5 / P1（2026-10-07）：终态帧观测 → 协调器「终态先行·内容补平」触发
          // （本轮曾断连 + 核 completed 证据在场 + 本地文本缺口 ⇒ 一次幂等采纳）
          connectionRecoveryCoordinator.notifyTerminalFrame(sessionId, 'complete')
          streamCtrlRef.current?.complete()
          streamCtrlRef.current = null
        } else if (event.type === 'error') {
          exchangeGuard.markComplete(sessionId)
          streamActiveRef.current = false
          // Push the error as a data chunk so the adapter can render it via
          // onError, then close the stream normally. Using complete() instead
          // of error() preserves any previously-enqueued chunks that the
          // adapter hasn't read yet (ReadableStream.error() discards them).
          if (streamCtrlRef.current) {
            streamCtrlRef.current.pushChunk({
              type: 'error',
              error: new Error(event.error?.message ?? 'Stream error')
            } as any)
            streamCtrlRef.current.complete()
          }
          streamCtrlRef.current = null
        }
      })
      await subscriptionController.subscribeMount()
      compensateSubscriptionIfCancelled()
      if (cancelled) return
      // #region debug-point u6-question-card-lost
      logger.info('[DBG-U6] renderer subscribed', { sessionId })
      // #endregion
      // F21 R15 Lane F：重入自愈（订阅就绪后单发一次；失败关闭）
      void reviveFrozenExchangeIfKernelBusy()
    }

    // F02-R9 H6：终态专用通道订阅（全局通道按 sessionId 扇出；与 chunk 通道去重互斥）。
    cleanupTerminal = subscribeTerminalFrame(sessionId, (raw) => {
      if (cancelled) return
      lastProgressAtRef.current = Date.now()
      connectionRecoveryCoordinator.noteLocalProgress(sessionId)
      if (isSubagentTerminalRawValue(raw)) f02Mark('route_dedicated', raw.childSessionId)
      handleTerminalRaw(raw)
    })

    void init()

    return () => {
      cancelled = true
      cleanupChunk?.()
      cleanupTerminal?.()
      // f14 SB5 / E40：卸载时若仍有开流（交换进行中），本地流被 complete 收口——
      // 同步把该会话标记为「已收口」到模块级 guard，使重挂载后的孤立迟到帧被丢弃，
      // 不再重建流 / 新建 assistant 消息。
      // F19 E4 / 4.3（2026-10-05 折中）：区分卸载语义——「视图切换」（isViewSwitchAway：
      // nav 处于子视图态且根会话 = 本会话 ⇒ 主视图因下钻卸载而会话未变）**不
      // markComplete**（保流：交换语义未收口，切回后新帧经 setupChannelStream 活动
      // assistant 复用续写）；其余（切会话/离页/子视图自身卸载）维持 SB5/E40 收口
      // 语义恒等。complete()（流控制器 flush 防悬挂）两种语义下均保留。
      // F21 R15 Lane F（C 案渲染侧）：离开时有活动流（交换仍未收口）⇒ 无人订阅窗口内
      // 可能丢帧（m2：>1000 帧 / SessionStreamBus 无订阅者丢弃）⇒ 置疑云，
      // 重挂载 mount sync 据它强制核快照回补（恰好一次；与视图切换/真实卸载无关，
      // 两种语义下均可能丢帧）。
      const hadActiveExchange = streamActiveRef.current || streamCtrlRef.current !== null
      if (streamCtrlRef.current) {
        streamCtrlRef.current.complete()
        streamCtrlRef.current = null
        if (!isViewSwitchAway(sessionId)) {
          exchangeGuard.markComplete(sessionId)
        }
      }
      if (hadActiveExchange) {
        markFrameGapSuspect(sessionId)
      }
      // D1：按控制器计数逐次退订（mount + 每次 reattach 配平），再归零（release 只 drain 一次）。
      subscriptionController.release()
      // F17 R5 / B4：卸载即撤组件级钩子（reattach/进展源；重挂载由新 effect 重注入）
      connectionRecoveryCoordinator.detachSessionHooks(sessionId)
    }
  }, [readOnly, sessionId, sessionTopicId, agentId, dispatch])

  // UI 流「闪上下滚」修复（2026-12-09）：挂载位置恢复交由 useStickToBottom 独占
  // （remount ⇒ 默认 follow + 直接落底，见其头注与 F21 R14C 人类口径）。若此处仍按
  // keyv 恢复旧位置/顶部（+50ms 重试），会与吸底 settle 在挂载窗内反复改写 scrollTop
  // ⇒ 旧会话（长历史）进入时先到顶部/旧位置再跳底，即用户所见「闪上下滚」。
  // 故传 restore:false——仅禁用挂载恢复，不改变其它消费方（默认 restore=true）。
  const { containerRef: scrollContainerRef, handleScroll: handleScrollPosition } = useScrollPosition(
    `agent-session-${sessionId}`,
    undefined,
    { restore: false }
  )

  // F21 R14C / 案4：吸底自动跟随（内容增高 RO+rAF 锚底；wheel/拖拽/安静期释放；
  // 程序性滚动标记排除；挂载/发送/子会话新流三条件恢复=直接到底）。
  // 内容外壳 ref 挂方下 NarrowLayout（:769 一带）——Lane E 槽（原 :770-784）未动。
  const stickContentRef = useRef<HTMLDivElement>(null)
  const stick = useStickToBottom(scrollContainerRef, stickContentRef)
  stickRef.current = stick

  const { setTimeoutTimer } = useTimer()

  const [displayMessages, setDisplayMessages] = useState<Message[]>([])
  const [messageCursor, setMessageCursor] = useState(0)
  const [hasMore, setHasMore] = useState(false)
  const [isLoadingMore, setIsLoadingMore] = useState(false)
  // UI 流「闪上下滚」修复（2026-12-09）——保留已加载页数：重置 effect 若恒按首页
  // （AGENT_PAGE_SIZE）重算，则「旧会话已向上加载多页 + 发送新任务/messages 变化」时
  // displayMessages 从 N 页塌缩回 1 页 ⇒ 内容高度骤降 ⇒ scrollTop 被 clamp 上跳，
  // 随后自动补页又展开（实测 sh 2030→1030→2030、top 1000→0→1000）= 上下闪滚。
  // 以 ref 记录「已加载组上限」，重置时按该上限重算（新消息到达时窗口整体前移、
  // 高度基本不变）；loadMore 每次 +AGENT_PAGE_SIZE。会话切换经 key=sessionId 重挂载
  // ⇒ ref 自动归位首页。
  const loadedGroupLimitRef = useRef(AGENT_PAGE_SIZE)
  // F21 R15 Lane E / E 案（A1+A3，2026-10-11）：核后台对账在飞标记——冷分支（dirty/无
  // 缓存/未同步/丢帧疑云）拉取窗置位、syncFromKernel finally 收敛（成功/失败/取消一律
  // 清零；单发拉取、无界循环护栏）。供子会话加载演出（A1）与「先画本地·对账中」细条
  // （A3）判定（覆盖 clearSessionDirty 前置小窗——m4 §六.1 设计口径）。
  const [kernelReconcilePending, setKernelReconcilePending] = useState(false)

  useEffect(() => {
    // 保留已加载窗口（而非恒回首页）：新消息追加时窗口前移包含最新，旧页不塌缩。
    const groupLimit = Math.max(AGENT_PAGE_SIZE, loadedGroupLimitRef.current)
    const page = paginateMessages(messages, 0, groupLimit)
    setDisplayMessages(page.messages)
    setMessageCursor(page.nextCursor)
    setHasMore(page.hasMore)
    // F21 R14C：末页重置最小处理（l5 未闭合项②）——重置=内容换血，标记程序性滚动窗 +
    // 刷新内容活跃时间，使重置引发的 scroll clamp / 视口跳变不被吸底控制器误判为用户释放。
    // 「重置丢弃已加载页 / 视口跳变」本身不在本批修复范围（登记见变更档）。
    stick.markProgrammatic()
  }, [messages, stick])

  // 空气泡抑制（x5 复测症状③）：push 注入触发的新一轮 assistant 回复，其 text part
  // 落盘滞后于消息记录；终态重拉的快照可能拿到「无可见块」的 assistant 消息，
  // 渲染成一条空对话栏。组内所有消息均无可见内容时整组不渲染，下轮重拉填入后自然出现。
  // 【F19 E5 / 5.3（2026-10-05）升级消息级——原文保真见上段】：
  //   ① 组级 ⇒ 消息级：组内**逐条**滤除无可见内容消息（修前组内任一可见即整组放行
  //     ⇒ 空 assistant 消息级照常渲染）；整组皆不可见 ⇒ 组不渲染（原组级语义降为
  //     聚合后置条件）。
  //   ② UNKNOWN 占位块不再计为可见内容（修前谓词对非 MAIN_TEXT 一律 return true ⇒
  //     UNKNOWN-only 空泡照常渲染——E5 根因环③）。
  //   ③ 误伤护栏（R2）：MAIN_TEXT 非空内容（含合法短消息）与 tool/subagent/thinking/
  //     error 等实块仍计可见——有内容消息不得被隐藏。
  //   ④ F21 R11 #2（2026-10-10）：THINKING 块改按近空判据计入——近空 reasoning part
  //     （<200 字符，渲染层已隐藏，见 ThinkingBlock NEAR_EMPTY_REASONING_HIDE_THRESHOLD）
  //     不再计为可见内容；否则「仅含近空思考段」的 assistant 消息会在思考行消失后
  //     残留空气泡（与本文件空泡抑制的初衷相悖）。正常思考段（≥200 字符）仍计可见。
  const messageHasVisibleContent = useCallback(
    (m: Message): boolean => {
      if (m.role === 'user') return true
      return (m.blocks ?? []).some((blockId) => {
        const block = blockEntities[blockId]
        if (!block) return false
        if (block.type === MessageBlockType.UNKNOWN) return false
        if (block.type === MessageBlockType.MAIN_TEXT) {
          const content = (block as MainTextMessageBlock).content
          return typeof content === 'string' && content.trim().length > 0
        }
        if (block.type === MessageBlockType.THINKING) {
          // Wave-5（2026-12-02）：流式态思考块计为可见——否则仅含近空流式思考的 assistant
          // 消息被整条滤除（组渲染前 filter），思考首现被推迟到内容 ≥200 字符或答案正文出现
          // （实测 ~2.5–4.8s）。完成态近空仍按噪声隐藏（F21 R11 #2 意图不变，见 ThinkingBlock）。
          const thinkingBlock = block as { content?: string; status?: MessageBlockStatus }
          if (thinkingBlock.status === MessageBlockStatus.STREAMING) return true
          // 回合进行中：已完成但近空的思考块仍视为「回合内临时内容」——
          // 否则 short reasoning finalize 的瞬间整条 assistant 消息被滤除、工作灯挂载，
          // 造成「思考→正文之间绿灯闪现 / 消息闪断」。回合结束后仍按近空隐藏（F21 R11 #2）。
          if (isActiveMessageStatus(m.status)) return true
          return !isNearEmptyReasoningContent(thinkingBlock.content)
        }
        return true
      })
    },
    [blockEntities]
  )

  // NOTE: displayMessages is reversed, so each group is also reversed — need to reverse back
  // F17 R6-St2 a2（2026-10-07）：行对账复用——成员逐引用相同 ⇒ 复用上一轮数组，
  // 保住 MessageGroup 的 memo（改前每块更新重算全新数组 ⇒ 下游全链重渲染；
  // 见 ST1B_STATUS §1.2b）。消融（仅测量）：window.__st2_ablate_a2 === true ⇒ 旧行为。
  // P5（2026-11-22）：对账后外层数组逐项相同 ⇒ 复用上一轮数组本体（引用稳定）。
  // 判据与消融口径见 `stabilizeGroupedEntries` 头注（导出供红先证单测）。
  const prevGroupedRef = useRef<GroupedMessageEntries>([])
  const groupedMessages = useMemo(() => {
    const grouped = Object.entries(getGroupedMessages(displayMessages))
    const newGrouped: { [key: string]: (Message & { index: number })[] } = {}
    grouped.forEach(([key, group]) => {
      const visibleGroup = group.toReversed().filter(messageHasVisibleContent)
      if (visibleGroup.length > 0) {
        newGrouped[key] = visibleGroup
      }
    })
    const entries = Object.entries(newGrouped) as GroupedMessageEntries
    const ablate = (globalThis as { __st2_ablate_a2?: boolean }).__st2_ablate_a2 === true
    const reconciled = stabilizeGroupedEntries(entries, prevGroupedRef.current, ablate)
    if (!ablate) prevGroupedRef.current = reconciled
    return reconciled
  }, [displayMessages, messageHasVisibleContent])

  const compactionBoundaryMessageId = useMemo(
    () =>
      succeededCompaction
        ? findCompactionBoundaryMessageId(
            displayMessages,
            succeededCompaction.started_at_ms,
            succeededCompaction.boundary_message_id
          )
        : null,
    [displayMessages, succeededCompaction]
  )

  const compactionBoundaryGroupKey = useMemo(() => {
    if (!compactionBoundaryMessageId) return null
    const entry = groupedMessages.find(([, group]) => group.some((message) => message.id === compactionBoundaryMessageId))
    return entry ? entry[0] : null
  }, [compactionBoundaryMessageId, groupedMessages])

  // F21 R14 E / 案2（2026-10-11）：工作态演出起止条件（全部派生自唯一状态机，不新增判定源）：
  //   - 最新消息 = user 且 topic loading ⇒ 发送后已上屏、assistant 尚未物化的空白窗；
  //   - 最新消息 = assistant（活跃态）且无可见块 ⇒ pending 空泡窗（该消息被 messageHasVisibleContent
  //     滤除、占位块整体不可达——修前此窗零信号）。
  // displayMessages 为倒序（reverse-chronological 分页，新在前）⇒ 最新 = [0]。
  // 注：loading 键经既有 store 键原位读取（与 useMessageOperations.selectNewTopicLoading
  // 同口径）——不新增该模块导入面，避免既有测试 mock 导出面连锁（§4.8 行为差异 1）。
  const topicLoading = useAppSelector((state) => state.messages?.loadingByTopic?.[sessionTopicId] ?? false)
  const newestMessage = displayMessages[0]
  // F21 R15 Lane E / E 案（2026-10-11）：子会话首击加载演出（A1）+ 先画本地/后台对账条（A3）。
  // 起止全部派生自既有状态（readOnly / groupedMessages / topicLoading / historyState）
  // + 组件级冷拉取窗标记 kernelReconcilePending（无第二判定源；m4 §六.1 设计口径）。
  // - A1 演出：子会话视图 ∧ 内容未就绪（无可见消息组）∧ 对账在飞 ∧ 非 unavailable
  //   （unavailable 撤演出、保留既有 banner+重试——E19 语义）；
  // - A3 细条：本地子集已先画（有可见组）∧ 对账仍在飞 ⇒ 显式「同步中」不静默陈旧
  //   （核快照落位/失败即撤；finally 收敛）。
  const reconcileInFlight = topicLoading || kernelReconcilePending
  const showDelegatedLoading =
    readOnly && groupedMessages.length === 0 && reconcileInFlight && historyState?.status !== 'unavailable'
  const showDelegatedSyncing = readOnly && groupedMessages.length > 0 && kernelReconcilePending
  const showWorkingIndicator =
    !showDelegatedLoading &&
    // C3（2026-12-09）：运行相位在场 ⇒ 即便文本已可见（messageHasVisibleContent=true）也要
    // 显示真实运行条（模型在生成 tool_calls 参数期间无可见帧，三点不得作唯一信号）。
    (Boolean(agentRuntimePhase?.phase) ||
      (newestMessage?.role === 'user' && isTopicRunning(topicLoading)) ||
      (newestMessage?.role === 'assistant' &&
        isActiveMessageStatus(newestMessage.status) &&
        !messageHasVisibleContent(newestMessage)))

  // ============ 2026-12-09 最终回复漏吐（尾段/整轮）· 反式对账安全网 ============
  // 证据包 test_reports/final_reply_drop_20261209/run_20261209_2002/：SessionStreamBus 在无订阅者
  // 窗口丢弃整帧并 relay 置脏；丢帧期无消息落 store ⇒ sessionMessageCount 冻结 ⇒ syncFromKernel
  // 的 effect（deps 含 count）不重跑 ⇒ dirty 无人消费 ⇒ 不主动对账（只有下一次输入/重挂载才拉
  // 核快照，上一段回复「瞬间弹出」）。本安全网在视图挂载期有界轮询 dirty，命中即主动对账补回。
  // 约束：dirty 驱动 + 单飞（复用 runInitialSnapshotSyncOnce）+ 流式写入期不 clobber（延迟到终态
  // 或核探针确认 idle）+ 卸载清理。仅新增区段，不改 syncFromKernel / 订阅生命周期既有行为。
  const topicLoadingRef = useRef(topicLoading)
  topicLoadingRef.current = topicLoading
  const finalReplyReconcilerRef = useRef<FinalReplyReconciler | null>(null)

  // 与 syncFromKernel 的核快照分支同构：先清 dirty 再拉历史快照（单飞共享在途），落定后清疑云。
  const reconcileFinalReplySnapshot = useCallback(async () => {
    await runInitialSnapshotSyncOnce(sessionId, async () => {
      await window.api.agentSessionStream.clearSessionDirty(sessionId)
      await dispatch(loadAgentSessionMessagesThunk(sessionId))
    })
    clearFrameGapSuspect(sessionId)
    didInitialSyncRef.current = true
  }, [dispatch, sessionId])

  // 流式态但核探针确认已非运行（终态帧亦丢）：收回 loading/收口流，避免工作态演出卡死。
  const finalizeDroppedTerminal = useCallback(() => {
    dispatch(newMessagesActions.setTopicLoading({ topicId: sessionTopicId, loading: false }))
    exchangeGuard.markComplete(sessionId)
    if (streamCtrlRef.current) {
      streamCtrlRef.current.complete()
      streamCtrlRef.current = null
    }
  }, [dispatch, exchangeGuard, sessionId, sessionTopicId])

  // 回合进行中判定（store 实时读取；供反式对账在「非流式但未收口」窗延迟——旧内容闪入修复）。
  const isTurnInProgressNow = useCallback((): boolean => {
    const st = store.getState().messages
    const ids = st.messageIdsByTopic[sessionTopicId] ?? []
    const msgs = ids.map((id) => st.entities[id]).filter((m): m is Message => !!m)
    return isAgentTurnInProgress(msgs, isRunIntentActive(sessionTopicId))
  }, [sessionTopicId])

  // 残修 B（2026-12-10）：可见进展签名——topic 末 3 条消息的 id + blocks 数 + 末个文本/思考块
  // 的 id+文本长度。纯读取 store（无 IPC），供停滞判定「在 stallMs 内是否真的没有可见推进」；
  // 与 mergeStalledTurn 配对，命中「回合未收口 ∧ 核 running ∧ 签名停滞」时追加式补齐。
  const computeVisibleProgressSignature = useCallback((): string => {
    const st = store.getState()
    const ids = st.messages.messageIdsByTopic[sessionTopicId] ?? []
    const tail = ids.slice(-3)
    const blockEntitiesNow = (st.messageBlocks?.entities ?? {}) as Record<string, MessageBlock | undefined>
    const parts: string[] = []
    for (const id of tail) {
      const message = st.messages.entities[id]
      const blocks = message?.blocks ?? []
      let lastTextId = ''
      let lastTextLen = 0
      for (let i = blocks.length - 1; i >= 0; i--) {
        const block = blockEntitiesNow[blocks[i]]
        if (
          block &&
          (block.type === MessageBlockType.MAIN_TEXT || block.type === MessageBlockType.THINKING) &&
          typeof (block as { content?: unknown }).content === 'string'
        ) {
          lastTextId = block.id
          lastTextLen = (block as { content: string }).content.length
          break
        }
      }
      parts.push(`${id}:${blocks.length}:${lastTextId}:${lastTextLen}`)
    }
    return parts.join('|')
  }, [sessionTopicId])

  // 残修 B：停滞合并（追加式/幂等，绝不 REPLACE、不清 dirty、不新建消息）。
  const mergeStalledTurnNow = useCallback(
    () => dispatch(runStallMerge(sessionId)),
    [dispatch, sessionId]
  )

  useEffect(() => {
    const reconciler = new FinalReplyReconciler({
      sessionId,
      isSessionDirty: (sid) => window.api.agentSessionStream.isSessionDirty(sid),
      reconcile: reconcileFinalReplySnapshot,
      isStreaming: () => topicLoadingRef.current,
      // 非流式但回合未收口（send 启动窗 / assistant 尚未物化）⇒ 延迟，防核快照 REPLACE 冲掉
      // 乐观回合（旧内容闪入新对话根因）。流式态仍走核探针判定（fix #2 stuck 收口不破）。
      isTurnInProgress: isTurnInProgressNow,
      probeKernelRunning: (sid) => window.api.agentSessionStream.getKernelRunningState(sid),
      onReconcileStateChange: (inFlight) => setKernelReconcilePending(inFlight),
      onTerminalWhileStreaming: finalizeDroppedTerminal,
      // 残修 B：活跃回合停滞触发追加式合并（dirty 失明 + 连续 busy 恒 defer 的第二路）。
      visibleSignature: computeVisibleProgressSignature,
      mergeStalledTurn: mergeStalledTurnNow,
      pollMs: DEFAULT_FINAL_REPLY_RECONCILE_POLL_MS,
      logger: { warn: (message, meta) => logger.warn(message, meta) }
    })
    finalReplyReconcilerRef.current = reconciler
    reconciler.start()
    return () => {
      reconciler.stop()
      finalReplyReconcilerRef.current = null
    }
  }, [
    sessionId,
    reconcileFinalReplySnapshot,
    finalizeDroppedTerminal,
    isTurnInProgressNow,
    computeVisibleProgressSignature,
    mergeStalledTurnNow
  ])

  // 终态一次收口：loading true→false 边沿补一次 dirty 检查（覆盖最后一段丢且完成帧也丢的形态）。
  const prevTopicLoadingForReconcileRef = useRef(topicLoading)
  useEffect(() => {
    const was = prevTopicLoadingForReconcileRef.current
    prevTopicLoadingForReconcileRef.current = topicLoading
    if (was && !topicLoading) {
      finalReplyReconcilerRef.current?.notifyTurnSettled()
    }
  }, [topicLoading])

  // 治理回传识别（症状①修复，2026-08-24）：push 通道把 [治理回传] 结论以 user 角色
  // 注入父会话（核仅支持注入 user prompt），按普通用户气泡渲染会显示为「我」发的。
  // 识别前缀后改渲染为治理通知卡。核历史消息无 askId、逐条独立成组，组级判定安全。
  const isGovernancePushGroup = useCallback(
    (groupMessages: Message[]): boolean =>
      groupMessages.every((m) => {
        if (m.role !== 'user') return false
        const firstBlockId = m.blocks?.[0]
        const block = firstBlockId ? blockEntities[firstBlockId] : undefined
        return (
          block?.type === MessageBlockType.MAIN_TEXT &&
          typeof (block as MainTextMessageBlock).content === 'string' &&
          (block as MainTextMessageBlock).content.startsWith(GOVERNANCE_PUSH_PREFIX)
        )
      }),
    [blockEntities]
  )
  const [showSessionLoading, setShowSessionLoading] = useState(false)

  useEffect(() => {
    if (!isSessionLoading || groupedMessages.length > 0 || session) {
      setShowSessionLoading(false)
      return
    }

    const timer = setTimeout(() => {
      setShowSessionLoading(true)
    }, 1000)

    return () => clearTimeout(timer)
  }, [groupedMessages.length, isSessionLoading, session])

  // prepend 保位锚：loadMore 在视觉顶部（更早历史侧）插入内容，正值域正向容器下
  // 若不补偿 scrollTop，视口内容会跳变（原 column-reverse 布局 scroll origin 在底、
  // 天然免此问题；正向布局须显式锚定——正值域标准 prepend 保位模式）
  const pendingTopAnchorRef = useRef<number | null>(null)
  // F21 R14C：原「贴底状态」（isNearBottomRef）/「首屏锚底」（didInitialScrollRef）refs
  // 已随长度锚底路径一并移除——跟随状态与首屏/发送/切换恢复由 useStickToBottom 承担。

  const loadMoreMessages = useCallback(() => {
    if (!hasMore || isLoadingMore) return

    setIsLoadingMore(true)
    setTimeoutTimer(
      'loadMoreMessages',
      () => {
        const page = paginateMessages(messages, messageCursor, AGENT_PAGE_SIZE)

        // prepend 保位：加载前记录内容高度，displayMessages 增长后由 layout effect 补偿。
        // 记录时刻 loader（视觉顶加载指示器）在场、加载完成后移除——补偿基准须与
        // 终态同基（无 loader），故扣除其当前占位高度
        const el = scrollContainerRef.current
        if (el) {
          const loaderEl = el.querySelector<HTMLElement>('[data-agent-load-more]')
          pendingTopAnchorRef.current = el.scrollHeight - (loaderEl?.offsetHeight ?? 0)
        } else {
          pendingTopAnchorRef.current = null
        }
        setDisplayMessages((prev) => [...prev, ...page.messages])
        setMessageCursor(page.nextCursor)
        setHasMore(page.hasMore)
        // 保留已加载页数（见 loadedGroupLimitRef 注释）：本次加载新增一页 ⇒ 上限 +1 页，
        // 使后续 messages 变化的重置仍维持同一组窗口、不塌缩回首页。
        loadedGroupLimitRef.current += AGENT_PAGE_SIZE
        setIsLoadingMore(false)
      },
      300
    )
  }, [hasMore, isLoadingMore, messageCursor, messages, setTimeoutTimer, scrollContainerRef])

  useAutoLoadMore({
    containerRef: scrollContainerRef,
    itemCount: displayMessages.length,
    hasMore,
    isLoading: isLoadingMore,
    loadMore: loadMoreMessages
  })

  // 自有顶端加载监听（替代 react-infinite-scroll-component inverse 模式）：
  // 正值域坐标系，scrollTop=0 为内容顶（历史更早侧）；距顶 ≤ 阈值预取下一页。
  // loadMoreMessages 自带 hasMore/isLoadingMore 守卫，事件频率安全。
  // F21 R14C：原 isNearBottomRef 更新行已移除（贴底状态移交 useStickToBottom）；
  // 本监听仅保留 loadMore 触发职责。
  useEffect(() => {
    const el = scrollContainerRef.current
    if (!el) return
    const onScroll = () => {
      if (el.scrollTop <= TOP_LOAD_THRESHOLD_PX) {
        loadMoreMessages()
      }
    }
    el.addEventListener('scroll', onScroll)
    return () => el.removeEventListener('scroll', onScroll)
  }, [scrollContainerRef, loadMoreMessages])

  // prepend 保位：历史消息插入后补偿 scrollTop，保持用户视口内容不跳（paint 前）
  useLayoutEffect(() => {
    const el = scrollContainerRef.current
    const prevScrollHeight = pendingTopAnchorRef.current
    if (!el || prevScrollHeight === null) return
    pendingTopAnchorRef.current = null
    const delta = el.scrollHeight - prevScrollHeight
    if (delta > 0) {
      // F21 R14C：补位=程序性滚动——标记，防吸底控制器把它判成用户释放
      stick.markProgrammatic()
      el.scrollTop += delta
    }
  }, [displayMessages.length, scrollContainerRef, stick])

  // F21 R14C / 案4：原「长度锚底」effect（deps=displayMessages.length，l5 红证根本因——
  // 流式增长不改变消息条数故永不触发）已移除。跟随/首屏锚底/切换恢复全部移交
  // useStickToBottom（内容增高 RO+rAF 侦测 + 挂载安定窗直接到底 + 发布前首帧补锚）。

  const sessionAssistantId = session?.agent_id ?? agentId
  const sessionName = session?.name ?? sessionId
  const sessionCreatedAt = session?.created_at ?? session?.updated_at ?? FALLBACK_TIMESTAMP
  const sessionUpdatedAt = session?.updated_at ?? session?.created_at ?? FALLBACK_TIMESTAMP

  const derivedTopic = useMemo<Topic>(
    () => ({
      id: sessionTopicId,
      type: TopicType.Session,
      assistantId: sessionAssistantId,
      name: sessionName,
      createdAt: sessionCreatedAt,
      updatedAt: sessionUpdatedAt,
      messages: []
    }),
    [sessionTopicId, sessionAssistantId, sessionName, sessionCreatedAt, sessionUpdatedAt]
  )

  logger.silly('Rendering agent session messages', {
    sessionId,
    messageCount: messages.length
  })

  // F21 R14C / 案4：发送消息 = 新一轮恢复（人类口径「直接滚到底」）——
  // 原 rAF 单跳 scrollToBottom 改为控制器安定窗补锚（rAF+60/160ms；发送后
  // 末页重置 / 内容替换均被吸收，且 follow=true 持续跟随流式增长）。
  useEffect(() => {
    const unsubscribes = [EventEmitter.on(EVENT_NAMES.SEND_MESSAGE, stick.recoverToBottom)]
    return () => unsubscribes.forEach((unsub) => unsub())
  }, [stick])

  // E19 修复③：历史不可用重试——重 dispatch 快照回填 thunk；成功路径由
  // messagesReceived 权威 REPLACE 清标记（自愈），失败则标记保持（显式不静默）。
  const retryHistoryLoad = useCallback(() => {
    void dispatch(loadAgentSessionMessagesThunk(sessionId))
  }, [dispatch, sessionId])

  // anyaforger-full-wiring U1a：canonical 轴/新字段透传（additive spread；模块12 SessionStatusStrip
  // 可在 U1b 扩展可选 props 消费 runId/axesSource/lifecycleUndecided；未声明时组件解构忽略，
  // 既有 lifecycle/liveness/suspendKind/resumable/transport 语义不变）。
  const sessionStatusStripProps = {
    lifecycle: sessionStatus.lifecycle,
    liveness: sessionStatus.liveness,
    suspendKind: sessionStatus.suspendKind,
    resumable: sessionStatus.resumable,
    transport: sessionStatus.transport,
    transportObserved: sessionStatus.transportObserved,
    runId: sessionStatus.runId,
    axesSource: sessionStatus.axesSource,
    lifecycleUndecided: sessionStatus.lifecycleUndecided
  }

  return (
    <AgentMessagesContainer
      id="messages"
      className="messages-container"
      ref={scrollContainerRef}
      onScroll={handleScrollPosition}>
      {/* F17 R5 / D4（B4+B5）：连接恢复条（人类可见 + 可打断 + 无缝续写）——数据源 = 协调器只读视图 */}
      <ConnectionRecoveryBar sessionId={sessionId} readOnly={readOnly} />
      {/* 模块17 #8：双态显式徽标（生命周期 × 传输标签，正交）；断开只显示「连接断开，重连中…」，
          绝不渲染 failed/dead，且无「重来」入口（仅主会话视图；子会话由头部/集群树承载）。 */}
      {!readOnly && <SessionStatusStrip {...sessionStatusStripProps} />}
      {/* 2026-12-10：压缩持久状态横幅（压缩中/成功/失败/已终止 + 终止/重试），与桥真实状态对齐 */}
      <CompactionStatusBanner topicId={sessionTopicId} />
      {historyState?.status === 'unavailable' && (
        <HistoryUnavailableBanner data-testid="history-unavailable-banner">
          <span>
            {HISTORY_UNAVAILABLE_TEXT[historyState.reason] ?? '历史暂不可用'}（
            {new Date(historyState.since).toLocaleTimeString()} 起）
          </span>
          {!readOnly && historyState.reason !== 'session-gone' && (
            <button type="button" data-testid="history-unavailable-retry" onClick={retryHistoryLoad}>
              重试
            </button>
          )}
        </HistoryUnavailableBanner>
      )}
      {/* F21 R15 Lane E / E 案（A3，2026-10-11）：先画本地 · 后台对账细条——本地子集
          已在场而核对账仍在飞 ⇒ 显式「同步中」标示（陈旧印象不静默）；落位/失败即撤。 */}
      {showDelegatedSyncing && (
        <DelegatedSyncingStrip data-subagent-syncing="true" role="status" aria-live="polite">
          {SUBAGENT_SYNCING_TEXT}
        </DelegatedSyncingStrip>
      )}
      <NarrowLayout ref={stickContentRef} style={{ display: 'flex', flexDirection: 'column-reverse' }}>
        <ContextMenu>
          <ScrollContainer>
            {/* F21 R14 E / 案2（2026-10-11）：工作态演出槽——column-reverse 首子位 = 视觉底部
                （待回复位，与空会话 Spin 槽同位）。条件 true 即挂载；首可见/失败/中止即卸载。 */}
            {showWorkingIndicator && (
              <AgentWorkingIndicator
                phase={agentRuntimePhase?.phase}
                tools={agentRuntimePhase?.tools}
                startedAtMs={agentRuntimePhase?.atMs}
              />
            )}
            {/* F21 R15 Lane E / E 案（2026-10-11）：子会话首击加载演出槽——条件 true 即挂载
                （打开子会话即挂）；首内容可见/拉取落位/unavailable/卸载即撤（父级条件路径，
                不得残留闪烁）。与 R14E 工作态演出互斥（showWorkingIndicator 前置反转）。 */}
            {showDelegatedLoading && <SubagentLoadingIndicator />}
            {groupedMessages.length > 0 ? (
              groupedMessages.map(([key, groupMessages]) =>
                isGovernancePushGroup(groupMessages) ? (
                  <GovernancePushNotice key={key} messages={groupMessages} blockEntities={blockEntities} />
                ) : (
                  <Fragment key={key}>
                    {key === compactionBoundaryGroupKey && succeededCompaction && (
                      <CompactionBoundaryBlock operation={succeededCompaction} topicId={sessionTopicId} />
                    )}
                    <MessageGroup messages={groupMessages} topic={derivedTopic} />
                  </Fragment>
                )
              )
            ) : showSessionLoading ? (
              <div className="flex items-center justify-center py-5">
                <Spin size="small" />
              </div>
            ) : null}
            {isLoadingMore && (
              <LoaderContainer data-agent-load-more>
                <LoadingIcon color="var(--color-text-2)" />
              </LoaderContainer>
            )}
            {/* 2026-12-11：有成功压缩但找不到边界消息（compactionBoundaryGroupKey 为空）时，
                顶部兜底渲染摘要块——保证 summary-only child 可见/可 fork；有边界时仅边界插槽渲染，
                不重复两份（column-reverse 下末尾子项 = 视觉顶部）。 */}
            {succeededCompaction && !compactionBoundaryGroupKey && (
              <CompactionBoundaryBlock operation={succeededCompaction} topicId={sessionTopicId} />
            )}
          </ScrollContainer>
        </ContextMenu>
      </NarrowLayout>
      {messageNavigation === 'anchor' && <MessageAnchorLine messages={displayMessages} />}
    </AgentMessagesContainer>
  )
}

const FALLBACK_TIMESTAMP = '1970-01-01T00:00:00.000Z'

/** E19 修复③：历史不可用显式提示条——sticky 于滚动容器顶部（滚动不带走提示） */
const HistoryUnavailableBanner = styled.div`
  position: sticky;
  top: 0;
  z-index: 2;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  flex-shrink: 0;
  padding: 6px 12px;
  font-size: 12px;
  color: var(--color-text-2);
  background: var(--color-background);
  border-bottom: 0.5px solid var(--color-border);

  button {
    flex-shrink: 0;
    font-size: 12px;
    color: var(--color-primary);
    background: none;
    border: none;
    padding: 0 2px;
    cursor: pointer;

    &:hover {
      text-decoration: underline;
    }
  }
`

const LoaderContainer = styled.div`
  display: flex;
  justify-content: center;
  padding: 10px;
  width: 100%;
  background: var(--color-background);
  pointer-events: none;
`

/** F21 R15 Lane E / E 案（A3）：先画本地 · 后台对账细条——sticky 于滚动容器顶部
 * （与 HistoryUnavailableBanner 同族样式；滚动不带走提示） */
const DelegatedSyncingStrip = styled.div`
  position: sticky;
  top: 0;
  z-index: 2;
  display: flex;
  align-items: center;
  flex-shrink: 0;
  padding: 4px 12px;
  font-size: 12px;
  color: var(--color-text-3);
  background: var(--color-background);
  border-bottom: 0.5px solid var(--color-border);
`

// ============ 治理回传通知卡（症状①修复，2026-08-24；x5 复测改为默认折叠） ============
// 视觉约定与 SubagentBlock 一致：琥珀金盾牌 = 治理/委派链路。
// 正文复用 Markdown 渲染（剥去 [治理回传] 前缀），与普通用户气泡明确区分。
// 默认折叠：完整回传正文很长（gn-004 完整结论全文），直接铺开会刷屏；
// 折叠态显示标题 + 首行预览，点击展开/收起。
const GovernancePushNotice = ({
  messages,
  blockEntities
}: {
  messages: Message[]
  blockEntities: ReturnType<typeof messageBlocksSelectors.selectEntities>
}) => {
  const { t } = useTranslation()
  const [expanded, setExpanded] = useState(false)

  const items = messages
    .map((m) => {
      const firstBlockId = m.blocks?.[0]
      const block = firstBlockId ? blockEntities[firstBlockId] : undefined
      if (block?.type !== MessageBlockType.MAIN_TEXT) return null
      const textBlock = block as MainTextMessageBlock
      const stripped = textBlock.content.startsWith(GOVERNANCE_PUSH_PREFIX)
        ? textBlock.content.slice(GOVERNANCE_PUSH_PREFIX.length).trimStart()
        : textBlock.content
      return { id: m.id, textBlock, stripped }
    })
    .filter((item): item is NonNullable<typeof item> => item !== null)

  // 折叠态预览：首条正文的首个非空行（去 markdown 标题符），截断 60 字
  const previewLine = (() => {
    const first = items[0]?.stripped ?? ''
    const line =
      first
        .split('\n')
        .map((l) => l.trim().replace(/^#+\s*/, ''))
        .find((l) => l.length > 0) ?? ''
    return line.length > 60 ? `${line.slice(0, 60)}…` : line
  })()

  return (
    <GovPushWrapper>
      <GovPushCard className={`${GOV_BLOCK_CLASS} ${GOV_BLOCK_CLASS}--governance-push`} data-gov-block="governance-push">
        <GovPushHeaderButton
          type="button"
          onClick={() => setExpanded((v) => !v)}
          title={expanded ? t('agent.session.governancePushCollapse') : t('agent.session.governancePushExpand')}>
          <ShieldCheck size={14} strokeWidth={2} color={GOV_VISUAL.accent} />
          <GovPushTitle>{t('agent.session.governancePush')}</GovPushTitle>
          {!expanded && previewLine && <GovPushPreview>{previewLine}</GovPushPreview>}
          {expanded ? <ChevronDown size={14} color={GOV_VISUAL.accent} /> : <ChevronRight size={14} color={GOV_VISUAL.accent} />}
        </GovPushHeaderButton>
        {expanded &&
          items.map((item) => (
            <GovPushBody key={item.id}>
              <Markdown block={{ ...item.textBlock, content: item.stripped }} />
            </GovPushBody>
          ))}
      </GovPushCard>
    </GovPushWrapper>
  )
}

const GovPushWrapper = styled.div`
  display: flex;
  flex-direction: column;
  gap: 8px;
  width: 100%;
  padding: 4px 0;
`

const GovPushCard = styled.div`
  border: 0.5px solid ${GOV_VISUAL.border};
  border-radius: 10px;
  background: ${GOV_VISUAL.bg};
  padding: 10px 12px;
`

const GovPushHeaderButton = styled.button`
  display: flex;
  align-items: center;
  gap: 6px;
  width: 100%;
  background: none;
  border: none;
  padding: 0;
  cursor: pointer;
  text-align: left;
`

const GovPushPreview = styled.span`
  flex: 1;
  min-width: 0;
  font-size: 12px;
  color: var(--color-text-3);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
`

const GovPushBody = styled.div`
  margin-top: 8px;
`

const GovPushTitle = styled.span`
  font-size: 12px;
  font-weight: 500;
  color: ${GOV_VISUAL.accent};
`

export default memo(AgentSessionMessages)
