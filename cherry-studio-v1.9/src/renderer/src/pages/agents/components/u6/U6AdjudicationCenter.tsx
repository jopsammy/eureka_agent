/**
 * U6 F-H 裁决中心（S4.5 T7 §7.3，2026-08-29 人类裁决锚定的五条设计原则）。
 *
 * 变更文档：.trae/documents/20260901_模块6_U6真升级与裁决中心.md §7.3。
 *
 * 五条原则落点：
 * - 独立入口：待裁决常驻条（角标计数 + 最新摘要，DelegatedRunningBar 同槽位模式
 *   ——挂 AgentChat 消息区下方，无右栏槽位的前置开关依赖，保证可达性）；
 * - ①双向同步：面板内嵌 U6QuestionCard 与对话流内嵌卡（U6QuestionCardList）
 *   消费同一 store entry，任一侧提交先 dispatch markDecided 再回传——单一 action
 *   驱动两侧镜像；
 * - ②不漏：selectPendingEntries 全量 pending 条目（含 deadline 挂起态）；
 * - ③不留：markDecided/markExpired 后条目脱离 pending，中心不再显示；
 * - ④简洁：条目只显示 context_summary 摘要 + 选项 label 序号（impact/risk 不展开，
 *   详情按 signal_id 在 u6Signal.bySignalId 召回）；
 * - ⑤状态预判前置：deadline 已过的条目惰性 dispatch markExpired（渲染时判定，
 *   状态机见 u6Adjudication slice；持久化恢复由 persist 承载）。
 * - ⑥忽略第三态（D6 附加指令，2026-09-24）：pending → ignored（markIgnored）；队列条目
 *   附「忽略」操作（stopPropagation 不触发条目选中）+「已忽略」折叠桶（默认收起、展开
 *   只读找回）。忽略是呈现层状态非治理裁决——不计入待裁决计数，账本不动。
 * - E9 三级收纳（T9-E.2，2026-09-28，变更档 20260928_模块0_E9裁决中心三级收纳.md）：
 *   两态（bar / bar+panel）→ 三态「点（dot 小圆点带计数角标，默认收纳态不占通栏）
 *   → 条（bar）→ 面板（panel）」，逐级可逆（panel→bar→dot）；退场条件不变（E10 出口
 *   语义：pending 消散且死信桶空即整体退场）。
 */
import { useAppDispatch, useAppSelector } from '@renderer/store'
import {
  selectDeadLetterEntries,
  selectIgnoredEntries,
  selectPendingEntries,
  submitU6DecisionWithRetry,
  u6AdjudicationActions,
  type U6AdjudicationEntry,
  type U6CenterLevel
} from '@renderer/store/u6Adjudication'
import { cn } from '@renderer/utils'
import { Badge, Spin } from 'antd'
import { ChevronDown, ChevronRight, EyeOff, Minus, ShieldAlert } from 'lucide-react'
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import styled from 'styled-components'

import U6QuestionCard from './U6QuestionCard'
import { parseU6QuestionSignal, submitU6Decision } from './u6Decision'
import { useU6GovernanceLedgerReconcile } from './useU6GovernanceLedgerReconcile'
import { GOV_BLOCK_CLASS, GOV_VISUAL } from '@ide-panel/governance'
import type { U6Signal } from '@shared/agents/types'

/** E9 三级收纳·收纳态小圆点（默认态：不占通栏，仅圆点 + 计数角标；点击展开为 bar）。 */
const CenterDot = styled.button`
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 12px 4px;
  padding: 0;
  width: 28px;
  height: 28px;
  border-radius: 50%;
  background: ${GOV_VISUAL.bg};
  border: 1px solid ${GOV_VISUAL.borderStrong};
  cursor: pointer;
  flex-shrink: 0;
`

/** E9 三级收纳·「收起为点」控件（bar/panel 态内；stopPropagation 不触发 bar 开合）。 */
const CollapseAction = styled.span`
  display: flex;
  align-items: center;
  justify-content: center;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  color: var(--color-text-3);
  cursor: pointer;
  user-select: none;
  flex-shrink: 0;

  &:hover {
    color: ${GOV_VISUAL.accent};
    border: 0.5px solid ${GOV_VISUAL.accent};
  }
`

/**
 * E26 hidden 第四态·「最小化」控件（bar 态内，与 collapse 并列；stopPropagation
 * 不触发 bar 开合）。与 collapse（→dot 收纳）的分野：hide = 整体收起腾屏
 * （连 dot 都不占），恢复走 restore 把手。
 */
const HideAction = styled.span`
  display: flex;
  align-items: center;
  justify-content: center;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  color: var(--color-text-3);
  cursor: pointer;
  user-select: none;
  flex-shrink: 0;

  &:hover {
    color: ${GOV_VISUAL.accent};
    border: 0.5px solid ${GOV_VISUAL.accent};
  }
`

/**
 * E26 hidden 第四态·恢复把手（hidden 态唯一在场件）：极小低视觉权重（腾屏诉求），
 * 但常驻可点——F-H 原则②「不漏/可达」：pending 条目永远有恢复入口，hidden
 * 不制造死路。点击 → dot（收纳态）。
 */
const RestoreHandle = styled.button`
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 12px 2px;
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

/** 裁决中心常驻条（O-3 DelegatedRunningBar 同槽位形态；T15：治理琥珀金色系唯一源 GOV_VISUAL）。 */
const CenterBar = styled.button`
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 0 12px 4px;
  padding: 8px 12px;
  border-radius: 8px;
  background: ${GOV_VISUAL.bg};
  border: 1px solid ${GOV_VISUAL.borderStrong};
  cursor: pointer;
  flex-shrink: 0;
  width: calc(100% - 24px);
  text-align: left;
`

const CenterBarText = styled.span`
  flex: 1;
  min-width: 0;
  font-size: 12px;
  color: var(--color-text-2);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
`

/** 队列面板（常驻条下方展开）。F21 R11 #4：高度口径对齐「≤1/3 视口」——固定
 *  360px 在小窗/低分屏下可超 1/3 视口，改 min(360px, 33vh)（大窗仍 360px 封顶）。 */
const QueuePanel = styled.div`
  box-sizing: border-box;
  margin: 0 12px 8px;
  padding: 8px;
  border-radius: 8px;
  border: 0.5px solid ${GOV_VISUAL.border};
  background: var(--color-background-soft, var(--color-background));
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-height: min(360px, 33vh);
  overflow-y: auto;
  flex-shrink: 0;
`

/** ④简洁条目行：摘要 + 选项 label 序号（不展开 impact/risk）。 */
const QueueItem = styled.button`
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 8px 10px;
  border-radius: 8px;
  border: 0.5px solid var(--color-border);
  background: var(--color-background);
  cursor: pointer;
  text-align: left;

  &:hover {
    border-color: ${GOV_VISUAL.accent};
  }
`

const ItemSummary = styled.span`
  font-size: 12px;
  color: var(--color-text-1);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
`

const ItemOptions = styled.span`
  font-size: 11px;
  color: var(--color-text-3);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
`

/**
 * 队列条目 advisory 类型徽标（E22/D12 判据⑥，2026-09-29）：三类呈现的可视层——
 * 「咨询·无绑定」（悬空：批准=仅留痕）vs「咨询→{族名}」（绑定：批准=直拉）vs
 * 无徽标（普通治理上交）。悬空徽标防人类把「批准」误当作实质写入类请示。
 */
const ItemKind = styled.span`
  flex-shrink: 0;
  font-size: 10px;
  line-height: 14px;
  color: var(--color-text-3);
  padding: 0 6px;
  border-radius: 4px;
  border: 0.5px solid var(--color-border);
  background: var(--color-background-soft, transparent);
`

/**
 * 队列条目「忽略」操作（D6 忽略第三态）：span role=button 而非 <button>——
 * QueueItem 自身是 button，嵌套 button 非法（HTML 校验/浏览器行为不确定）；
 * onClick stopPropagation 不触发条目选中（忽略与选中分离）。
 */
const IgnoreAction = styled.span`
  align-self: flex-end;
  font-size: 11px;
  line-height: 16px;
  color: var(--color-text-3);
  cursor: pointer;
  padding: 1px 8px;
  border-radius: 6px;
  border: 0.5px solid var(--color-border);
  user-select: none;

  &:hover {
    color: ${GOV_VISUAL.accent};
    border-color: ${GOV_VISUAL.accent};
  }
`

/** 「已忽略」折叠桶（D6 找回入口：默认收起，展开只读摘要——无再操作面）。 */
const IgnoredBucket = styled.div`
  display: flex;
  flex-direction: column;
  gap: 4px;
  margin-top: 2px;
  padding-top: 6px;
  border-top: 0.5px dashed var(--color-border);
`

const IgnoredToggle = styled.span`
  font-size: 11px;
  line-height: 16px;
  color: var(--color-text-3);
  cursor: pointer;
  user-select: none;

  &:hover {
    color: ${GOV_VISUAL.accent};
  }
`

const IgnoredItem = styled.div`
  font-size: 11px;
  color: var(--color-text-3);
  padding: 4px 6px;
  border-radius: 6px;
  background: var(--color-background-soft, var(--color-background));
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
`

/** 批量清理操作（E10 出口③）：两段式确认按钮（首击武装、次击执行，防误触）。 */
const BulkIgnoreAction = styled.span<{ $armed?: boolean }>`
  align-self: flex-end;
  font-size: 11px;
  line-height: 16px;
  color: ${(p) => (p.$armed ? GOV_VISUAL.accent : 'var(--color-text-3)')};
  cursor: pointer;
  padding: 1px 8px;
  border-radius: 6px;
  border: 0.5px solid ${(p) => (p.$armed ? GOV_VISUAL.accent : 'var(--color-border)')};
  user-select: none;

  &:hover {
    color: ${GOV_VISUAL.accent};
    border-color: ${GOV_VISUAL.accent};
  }
`

/** 死信条目行（E10 出口②）：摘要 + 末次失败原因 + 重试/忽略操作。 */
const DeadLetterItem = styled.div`
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-size: 11px;
  color: var(--color-text-3);
  padding: 4px 6px;
  border-radius: 6px;
  background: var(--color-background-soft, var(--color-background));
`

const DeadLetterActions = styled.div`
  display: flex;
  gap: 8px;
  justify-content: flex-end;
`

const DeadLetterAction = styled.span`
  font-size: 11px;
  line-height: 16px;
  color: var(--color-text-3);
  cursor: pointer;
  padding: 1px 8px;
  border-radius: 6px;
  border: 0.5px solid var(--color-border);
  user-select: none;

  &:hover {
    color: ${GOV_VISUAL.accent};
    border-color: ${GOV_VISUAL.accent};
  }
`

/** deadline 是否已过（⑤状态预判前置：过期判定）。 */
function isDeadlinePassed(deadlineIfAny: string | null): boolean {
  if (!deadlineIfAny) return false
  const dt = new Date(deadlineIfAny)
  return !Number.isNaN(dt.getTime()) && dt.getTime() < Date.now()
}

/**
 * 队列条目三类呈现判定（E22/D12 判据⑥，2026-09-29）：
 * advisory-unbound（悬空：批准=仅留痕回传）/ advisory-bound（绑定：批准=直拉该族）/
 * standard（普通治理上交与 permission_ask；旧条目无 submission_type 同样回落）。
 */
function submissionKindOf(entry: U6AdjudicationEntry): 'advisory-unbound' | 'advisory-bound' | 'standard' {
  if (entry.submission_type !== 'advisory') return 'standard'
  return entry.bind_agent ? 'advisory-bound' : 'advisory-unbound'
}

/**
 * E26（2026-09-29，变更档 20260929_模块0_E26裁决卡盯会话与最小化.md）：
 * - 盯会话：sessionId prop（AgentChat 传 activeSessionId）——三组条目按到达频道
 *   channel_session_id 过滤，只显示当前会话的裁决卡；**无戳条目 fail-closed 入
 *   显式「未归属」桶，不静默吞、也不当作全会话可见**（Stage0 2026-11-28 反转旧
 *   「无戳兼容显示」口径）；无 prop = 现状兼容（全局显示，不过滤）；
 * - hidden 第四态：bar「最小化」→ 整体收起（仅恢复把手在场）→ 恢复回 dot；
 * - level 键控：sessionId 路径经 store centerLevelBySessionId（按会话隔离记忆，
 *   persist 持久——切走再切回恢复该会话上次形态）；无 prop 路径保持组件本地
 *   state（现状行为）。
 */
export function U6AdjudicationCenter({ sessionId }: { sessionId?: string }) {
  const { t } = useTranslation()
  const dispatch = useAppDispatch()
  const pendingEntries = useAppSelector(selectPendingEntries)
  // D6 忽略第三态：已忽略条目（找回口径——折叠桶数据源；不计入待裁决计数）
  const ignoredEntries = useAppSelector(selectIgnoredEntries)
  // E10 出口②：死信条目（回传重试耗尽——可观测面；不计入待裁决计数但保持 Center 在场）
  const deadLetterEntries = useAppSelector(selectDeadLetterEntries)
  const bySignalId = useAppSelector((state) => state.u6Signal.bySignalId)
  // E26 level 键控 store 面（仅 sessionId 路径消费；无 prop 走本地 state）
  const centerLevelBySessionId = useAppSelector((state) => state.u6Adjudication.centerLevelBySessionId)
  // D-B4-B 外部裁决对账：badge 在场即轮询——reply 端点等外部裁决后账本终态
  // 经 ledgerReconciled 收口，badge/卡与本 UI 点击路径同权消散（单一数据源）
  useU6GovernanceLedgerReconcile()

  // E26 会话盯守 + Stage0 fail-closed（2026-11-28 按会话隔离修复）：
  // - 本会话队列只收 channel_session_id === sessionId 的条目；
  // - 无戳条目（旧持久化行/映射缺失）不再当作全会话可见，改入显式「未归属」桶；
  // - 无 sessionId prop = 全局兼容视图（不过滤，现状不变）。
  const filterBySession = useCallback(
    (entries: U6AdjudicationEntry[]) =>
      sessionId ? entries.filter((e) => e.channel_session_id === sessionId) : entries,
    [sessionId]
  )
  const displayPending = useMemo(() => filterBySession(pendingEntries), [pendingEntries, filterBySession])
  const displayIgnored = useMemo(() => filterBySession(ignoredEntries), [ignoredEntries, filterBySession])
  const displayDeadLetter = useMemo(() => filterBySession(deadLetterEntries), [deadLetterEntries, filterBySession])
  // 未归属（孤儿）桶：仅在会话盯守路径启用；无 sessionId 时不单列（全局视图已包含全部）
  const orphanPending = useMemo(
    () => (sessionId ? pendingEntries.filter((e) => !e.channel_session_id) : []),
    [pendingEntries, sessionId]
  )

  // E9 三级收纳 + E26 hidden 第四态：dot（默认收纳态，不占通栏）→ bar（通栏条）
  // → panel（队列面板）→ hidden（最小化整体收起）；逐级可逆（panel→bar→dot /
  // bar→hidden→dot）；level 单值驱动结构性互斥（同一时刻仅一态）。
  // 键控双轨（E26）：sessionId 路径读 store（按会话记忆 + persist 持久，缺省
  // 'dot' 兜底）；无 prop 路径本地 state（现状行为）。
  const [localLevel, setLocalLevel] = useState<U6CenterLevel>('dot')
  const level: U6CenterLevel = sessionId ? (centerLevelBySessionId?.[sessionId] ?? 'dot') : localLevel
  const setLevel = useCallback(
    (next: U6CenterLevel) => {
      if (sessionId) dispatch(u6AdjudicationActions.setCenterLevel({ session_id: sessionId, level: next }))
      else setLocalLevel(next)
    },
    [sessionId, dispatch]
  )
  const [ignoredExpanded, setIgnoredExpanded] = useState(false)
  // 未归属桶默认展开（孤儿必须可见，不静默吞）
  const [orphanExpanded, setOrphanExpanded] = useState(true)
  const [activeQuestionId, setActiveQuestionId] = useState<string | null>(null)
  // E10 出口③：批量忽略两段式确认（首击武装 3s、次击执行，防误触）
  const [bulkArmed, setBulkArmed] = useState(false)
  const bulkArmTimer = useRef<ReturnType<typeof setTimeout> | null>(null)

  // ⑤状态预判前置：deadline 已过的 pending 条目惰性收口为 expired（挂起态可恢复
  // ——恢复后判定仍生效；dispatch 由渲染驱动，条目脱离 pending 后不再重入）。
  // E26：遍历全局 pendingEntries（治理状态机推进与会话呈现无关——不漏原则）
  useEffect(() => {
    for (const entry of pendingEntries) {
      if (isDeadlinePassed(entry.deadline_if_any)) {
        dispatch(u6AdjudicationActions.markExpired({ question_id: entry.question_id }))
      }
    }
  }, [pendingEntries, dispatch])

  const activeEntry = activeQuestionId
    ? [...displayPending, ...orphanPending].find((e) => e.question_id === activeQuestionId)
    : undefined
  const activeSignal: U6Signal | undefined = activeEntry ? bySignalId[activeEntry.signal_id] : undefined
  const activeQuestion = useMemo(
    () => (activeSignal ? parseU6QuestionSignal(activeSignal) : null),
    [activeSignal]
  )

  // E10 出口②：死信保持 Center 在场（可观测）——pending 清空但死信未处置时
  // 中心不退场，bar 转为死信指示（不计入待裁决计数）。
  // E26：在场性按会话盯守——过滤后集合均空（当前会话无可裁决项且无死信）即
  // 整体退场（他会话的条目在 store 不漏，切回时恢复呈现）。
  // Stage0：未归属桶非空时同样保持在场（孤儿必须可观测，不静默吞）。
  if (displayPending.length === 0 && displayDeadLetter.length === 0 && orphanPending.length === 0) {
    return null
  }

  const latest = displayPending.length > 0 ? displayPending[displayPending.length - 1] : undefined

  return (
    <div
      className={`${GOV_BLOCK_CLASS} ${GOV_BLOCK_CLASS}--adjudication-center`}
      data-testid="u6-adjudication-center"
      data-gov-block="adjudication-center">
      {/* E26 hidden 态·恢复把手：唯一在场件（极小腾屏），点击 → dot */}
      {level === 'hidden' && (
        <RestoreHandle
          data-testid="u6-adjudication-restore"
          onClick={() => setLevel('dot')}
          title={t('agent.u6.restore')}>
          <ShieldAlert size={12} strokeWidth={2} color="currentColor" />
        </RestoreHandle>
      )}

      {/* E9 三级收纳·态一 dot：小圆点 + 计数角标（默认收纳态，不占通栏）；点击 → bar */}
      {level === 'dot' && (
        <CenterDot
          data-testid="u6-adjudication-dot"
          onClick={() => setLevel('bar')}
          title={t('agent.u6.centerToggle')}>
          <Badge count={displayPending.length} size="small" offset={[6, -2]}>
            <ShieldAlert size={14} strokeWidth={2} color={GOV_VISUAL.accent} />
          </Badge>
        </CenterDot>
      )}

      {/* E9 三级收纳·态二/三 bar(+panel)：通栏条（bar 态仅条；panel 态条+队列面板）。
          点 bar：bar↔panel 开合；「收起为点」控件（stopPropagation）：任意态 → dot；
          E26「最小化」控件（stopPropagation）：bar/panel → hidden（整体收起腾屏）。 */}
      {(level === 'bar' || level === 'panel') && (
        <CenterBar
          role="status"
          onClick={() => {
            const toPanel = level === 'bar'
            setLevel(toPanel ? 'panel' : 'bar')
            if (toPanel && latest) setActiveQuestionId((q) => q ?? latest.question_id)
          }}
          aria-expanded={level === 'panel'}
          title={t('agent.u6.centerToggle')}>
          <Badge count={displayPending.length} size="small" offset={[2, 0]}>
            <ShieldAlert size={14} strokeWidth={2} color={GOV_VISUAL.accent} />
          </Badge>
          <CenterBarText>
            {latest
              ? `${t('agent.u6.pendingCount', { count: displayPending.length })} · ${latest.context_summary}`
              : orphanPending.length > 0
                ? `未归属 · ${orphanPending.length}`
                : `${t('agent.u6.submitFailed')} · ${displayDeadLetter.length}`}
          </CenterBarText>
          <CollapseAction
            data-testid="u6-adjudication-collapse"
            role="button"
            tabIndex={0}
            title={t('agent.u6.collapseToDot')}
            onClick={(e) => {
              e.stopPropagation()
              setLevel('dot')
            }}>
            <Minus size={12} />
          </CollapseAction>
          {/* E26 hidden 第四态入口：最小化（整体收起，恢复走 restore 把手）。
              f14 SB6 / E47：tooltip 改「最小化」本名——语义与实际行为一致（可恢复，非「关闭」）。 */}
          <HideAction
            data-testid="u6-adjudication-hide"
            role="button"
            tabIndex={0}
            title={t('agent.u6.minimize')}
            onClick={(e) => {
              e.stopPropagation()
              setLevel('hidden')
            }}>
            <EyeOff size={12} />
          </HideAction>
          {level === 'panel' ? (
            <ChevronDown size={14} color={GOV_VISUAL.accent} />
          ) : (
            <ChevronRight size={14} color={GOV_VISUAL.accent} />
          )}
        </CenterBar>
      )}

      {level === 'panel' && (
        <QueuePanel data-testid="u6-adjudication-queue" data-gov-block="adjudication-queue">
          {/* E10 出口③：堆积批量清理通道——全部 pending 一段忽略（呈现层状态，
              账本不动；两段式确认防误触，pending ≥ 2 才显示批量面）。
              E26：显示条件与执行域收窄到当前会话（displayPending）——执行改循环
              markIgnored（与单条忽略同 action 同语义）；store 的 ignoreAllPending
              （全局吞）在会话盯守语境下会越权吞他会话条目，组件不再调用。 */}
          {displayPending.length >= 2 && (
            <BulkIgnoreAction
              data-testid="u6-ignore-all-btn"
              role="button"
              tabIndex={0}
              $armed={bulkArmed}
              onClick={() => {
                if (bulkArmed) {
                  if (bulkArmTimer.current) clearTimeout(bulkArmTimer.current)
                  setBulkArmed(false)
                  for (const entry of displayPending) {
                    dispatch(u6AdjudicationActions.markIgnored({ question_id: entry.question_id }))
                  }
                } else {
                  setBulkArmed(true)
                  if (bulkArmTimer.current) clearTimeout(bulkArmTimer.current)
                  bulkArmTimer.current = setTimeout(() => setBulkArmed(false), 3000)
                }
              }}>
              {bulkArmed
                ? `${t('agent.u6.ignore')} ?`
                : `${t('agent.u6.ignore')}（${displayPending.length}）`}
            </BulkIgnoreAction>
          )}
          {displayPending.map((entry) => (
            <QueueItem
              key={entry.question_id}
              data-testid="u6-adjudication-item"
              onClick={() => setActiveQuestionId(entry.question_id)}
              className={cn(entry.question_id === activeQuestionId && 'u6-active-item')}
              data-submission-kind={submissionKindOf(entry)}>
              {/* E22/D12 判据⑥：advisory 三类呈现徽标（悬空/绑定；普通无徽标）——
                  悬空形态显式言明「批准=仅留痕」，防误当作实质写入类请示 */}
              {entry.submission_type === 'advisory' && (
                <ItemKind data-testid="u6-item-kind">
                  {entry.bind_agent ? `咨询→${entry.bind_agent}` : '咨询·无绑定'}
                </ItemKind>
              )}
              <ItemSummary title={entry.context_summary}>
                {entry.context_summary}
                {isDeadlinePassed(entry.deadline_if_any) && (
                  <Spin size="small" className="u6-deadline-spin" />
                )}
              </ItemSummary>
              {/* ④简洁：仅选项 label 序号列表，不展开 impact/risk 详情 */}
              <ItemOptions data-testid="u6-item-options">
                {entry.optionLabels.map((label, idx) => `${idx + 1}. ${label}`).join('　')}
              </ItemOptions>
              {/* D6 忽略第三态：条目级「忽略」操作（仅 pending 条目在队列——可忽略面）。
                  span role=button 而非 <button>（QueueItem 自身是 button，嵌套非法）；
                  onClick stopPropagation 不触发条目选中（忽略与选中分离）。 */}
              <IgnoreAction
                data-testid="u6-ignore-btn"
                role="button"
                tabIndex={0}
                title={t('agent.u6.ignore')}
                onClick={(e) => {
                  e.stopPropagation()
                  dispatch(u6AdjudicationActions.markIgnored({ question_id: entry.question_id }))
                }}>
                {t('agent.u6.ignore')}
              </IgnoreAction>
            </QueueItem>
          ))}

          {/* Stage0（2026-11-28）未归属（孤儿）桶：无 channel_session_id 的 pending
              条目不归属任何会话，fail-closed 收进此显式桶——不再当作全会话可见，
              但仍可观测、可选中裁决（不静默吞）。默认展开，避免孤儿被折叠隐藏。 */}
          {orphanPending.length > 0 && (
            <IgnoredBucket data-testid="u6-adjudication-orphan-bucket" data-gov-block="adjudication-orphan-bucket">
              <IgnoredToggle
                data-testid="u6-adjudication-orphan-toggle"
                role="button"
                tabIndex={0}
                onClick={() => setOrphanExpanded((v) => !v)}>
                {orphanExpanded ? (
                  <ChevronDown size={12} color={GOV_VISUAL.accent} />
                ) : (
                  <ChevronRight size={12} color={GOV_VISUAL.accent} />
                )}
                未归属（无会话戳）· {orphanPending.length}
              </IgnoredToggle>
              {orphanExpanded &&
                orphanPending.map((entry) => (
                  <QueueItem
                    key={entry.question_id}
                    data-testid="u6-adjudication-orphan-item"
                    onClick={() => setActiveQuestionId(entry.question_id)}
                    className={cn(entry.question_id === activeQuestionId && 'u6-active-item')}>
                    <ItemSummary title={entry.context_summary}>{entry.context_summary}</ItemSummary>
                    <ItemOptions data-testid="u6-orphan-item-options">
                      {entry.optionLabels.map((label, idx) => `${idx + 1}. ${label}`).join('　')}
                    </ItemOptions>
                  </QueueItem>
                ))}
            </IgnoredBucket>
          )}

          {/* D6 忽略第三态：「已忽略」折叠桶（找回入口）——默认收起，展开只读摘要
              （无再操作面）。仅在中心在场（有待裁决 pending 项）时出现；pending=0 时
              中心按现行逻辑退场，ignored 找回窗口 = 下一次中心在场时（变更档 §2 修复②边界）。 */}
          {displayIgnored.length > 0 && (
            <IgnoredBucket data-testid="u6-ignored-bucket" data-gov-block="adjudication-ignored-bucket">
              <IgnoredToggle
                data-testid="u6-ignored-toggle"
                role="button"
                tabIndex={0}
                onClick={() => setIgnoredExpanded((v) => !v)}>
                {ignoredExpanded ? (
                  <ChevronDown size={12} color={GOV_VISUAL.accent} />
                ) : (
                  <ChevronRight size={12} color={GOV_VISUAL.accent} />
                )}
                {t('agent.u6.ignoredSection')} · {t('agent.u6.ignoredCount', { count: displayIgnored.length })}
              </IgnoredToggle>
              {ignoredExpanded &&
                displayIgnored.map((entry) => (
                  <IgnoredItem key={entry.question_id} data-testid="u6-ignored-item" title={entry.context_summary}>
                    {entry.context_summary}
                  </IgnoredItem>
                ))}
            </IgnoredBucket>
          )}

          {/* E10 出口②：死信桶（回传有界重试耗尽条目——可观测、可人工处置，
              非静默吞没）。「重试」= rearmDeadLetter 再武装回 pending（重新点卡
              提交）；「忽略」= 人类主动搁置死信（markIgnored 接受 dead_letter）。
              复用既有 i18n 键（locale 文件不在本批白名单，不新增键）。 */}
          {displayDeadLetter.length > 0 && (
            <IgnoredBucket data-testid="u6-deadletter-bucket" data-gov-block="adjudication-deadletter-bucket">
              <IgnoredItem title={t('agent.u6.submitFailed')}>
                {t('agent.u6.submitFailed')} · {displayDeadLetter.length}
              </IgnoredItem>
              {displayDeadLetter.map((entry) => (
                <DeadLetterItem key={entry.question_id} data-testid="u6-deadletter-item">
                  <ItemSummary title={entry.context_summary}>{entry.context_summary}</ItemSummary>
                  {entry.submit_error && <ItemOptions title={entry.submit_error}>{entry.submit_error}</ItemOptions>}
                  <DeadLetterActions>
                    <DeadLetterAction
                      data-testid="u6-deadletter-retry"
                      role="button"
                      tabIndex={0}
                      onClick={() => dispatch(u6AdjudicationActions.rearmDeadLetter({ question_id: entry.question_id }))}>
                      {t('common.retry')}
                    </DeadLetterAction>
                    <DeadLetterAction
                      data-testid="u6-deadletter-ignore"
                      role="button"
                      tabIndex={0}
                      onClick={() => dispatch(u6AdjudicationActions.markIgnored({ question_id: entry.question_id }))}>
                      {t('agent.u6.ignore')}
                    </DeadLetterAction>
                  </DeadLetterActions>
                </DeadLetterItem>
              ))}
            </IgnoredBucket>
          )}

          {/* 内嵌裁决卡（与对话流内嵌卡同源同键——①双向同步：E10 出口②起提交经
              submitU6DecisionWithRetry thunk 统一编排（有界重试 + 耗尽死信），成功即
              dispatch markDecided，对话流侧同帧收口。f23 E5b-1：对话流内嵌卡路径
              （useU6DecisionSubmit）与本中心路径的 comment（填空/补充）透传同批修复
              ——两处 onSubmit 原丢弃 payload.decision.comment） */}
          {activeEntry && activeQuestion && (
            <U6QuestionCard
              question={activeQuestion}
              entry={activeEntry}
              compact
              onSubmit={async (payload) => {
                const selected = payload.decision.selected_option ?? payload.decision.decision
                const comment = payload.decision.comment ?? null
                const ok = await dispatch(
                  submitU6DecisionWithRetry({
                    transport: () => submitU6Decision(activeQuestion, selected, comment),
                    question_id: activeEntry.question_id,
                    decision: { decision: selected, selected_option: selected, comment }
                  })
                )
                if (!ok) throw new Error('U6 decision submission rejected')
              }}
            />
          )}
        </QueuePanel>
      )}
    </div>
  )
}

export default U6AdjudicationCenter
