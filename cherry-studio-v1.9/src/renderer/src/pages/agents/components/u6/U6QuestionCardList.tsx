/**
 * U6 对话流内嵌请示卡列表（S4.5 T7 §7.2b/§7.3①）。
 *
 * 变更文档：.trae/documents/20260901_模块6_U6真升级与裁决中心.md §7.2b；
 * F21 R11 #4（2026-10-10 人类裁决「整卡保留 + tab 页签」）：
 * .trae/documents/20261010_模块8_R11裁决中心收纳与路径可点.md。
 *
 * question_card 桶 → 请示卡呈现：从 u6Signal store 取信号（数据源替换——不依赖
 * tool-call chunk / toolPermissions），按 u6Adjudication 条目状态驱动交互
 * （①与裁决中心共享同一 store 状态，任一侧操作立即镜像）。挂载位：AgentChat
 * 消息区下方（对话流内嵌形态——视觉上属于对话区，与裁决中心面板双存在）。
 *
 * R11 #4 收纳与标签化（多裁决不再「一股脑无限堆叠」）：
 * - tab 单卡：pending 多条时渲染 tab 条（短标题 ellipsis + pending 状态点 +
 *   title 悬停全文），一次只展开一张完整卡；单条时无 tab 条（现状形态）；
 * - 默认激活 = 最新一条；激活条裁决收口（脱离 pending）后自动回落到下一条
 *   （提交 → markDecided → 激活 id 失效 → 回落剩余队列最新 = 下一条）；
 * - 高度约束：列表 Wrapper max-height 33vh 内滚兜底（多卡/超长两形态）+ 卡内
 *   contextSummary 区块级 33vh 内滚（U6QuestionCard 侧）；
 * - 最小化：列表级折叠开关——收起为一行摘要条「N 项待裁决 · 最新摘要」+
 *   展开钮（与 E9 中心收纳语义对齐；不复用其 store 态，组件本地 state）。
 */
import { useAppSelector } from '@renderer/store'
import { selectPendingEntries } from '@renderer/store/u6Adjudication'
import { ChevronRight, Minus } from 'lucide-react'
import { useMemo, useState } from 'react'
import { useTranslation } from 'react-i18next'
import styled from 'styled-components'

import { GOV_VISUAL } from '@ide-panel/governance'

import U6QuestionCard from './U6QuestionCard'
import { useU6DecisionSubmit } from './useU6DecisionSubmit'
import { parseU6QuestionSignal } from './u6Decision'

const CardListWrapper = styled.div`
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 0 12px 8px;
  flex-shrink: 0;
  /* R11 #4：容器级兜底——单卡超长与多卡堆叠两种形态均约束在 ≤1/3 视口内滚
     （border-box：33vh 计总盒高，padding 不外溢——测试环境无 tailwind preflight） */
  max-height: 33vh;
  overflow-y: auto;
`

/** R11 #4 tab 条承载行（tab 横滚条 + 右侧列表级收起钮）。 */
const ListHeaderRow = styled.div`
  display: flex;
  align-items: center;
  gap: 4px;
  min-width: 0;
`

/** R11 #4 tab 条：pending 多条时在场；自身横滚（tab 不折行）。 */
const ListTabStrip = styled.div`
  display: flex;
  align-items: center;
  gap: 4px;
  min-width: 0;
  flex: 1;
  overflow-x: auto;
  scrollbar-width: thin;
`

const ListTabButton = styled.button<{ $active: boolean }>`
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  gap: 4px;
  max-width: 150px;
  padding: 2px 8px;
  border-radius: 6px;
  border: 0.5px solid ${(p) => (p.$active ? GOV_VISUAL.accent : 'var(--color-border)')};
  background: ${(p) => (p.$active ? GOV_VISUAL.bg : 'var(--color-background)')};
  cursor: pointer;
  text-align: left;
`

const ListTabLabel = styled.span`
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 11px;
  color: var(--color-text-2);
`

/** pending 状态点（治理琥珀金唯一源 GOV_VISUAL）。 */
const ListTabDot = styled.span`
  flex-shrink: 0;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: ${GOV_VISUAL.accent};
`

/**
 * R11 #4 列表级折叠开关（形态对齐 E9 CollapseAction/CenterBar 视觉语言；
 * 语义 = 本地 state，不复用 u6Adjudication store 的 centerLevel 态）。
 */
const ListCollapseAction = styled.span`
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

/** R11 #4 最小化态摘要条（一行：「N 项待裁决 · 最新摘要」+ 展开语义，点击恢复）。 */
const CollapsedBar = styled.button`
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  border-radius: 8px;
  border: 0.5px solid ${GOV_VISUAL.borderStrong};
  background: ${GOV_VISUAL.bg};
  cursor: pointer;
  flex-shrink: 0;
  text-align: left;
`

const CollapsedText = styled.span`
  flex: 1;
  min-width: 0;
  font-size: 12px;
  color: var(--color-text-2);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
`

/**
 * 对话流内嵌待裁决卡（仅 pending——F4 终态不消散修复后不再保留终态收口显示）。
 *
 * F1（2026-09-04 跨会话驻留修复）：按 sessionId 过滤——entry.channel_session_id
 * （到达频道戳）与当前会话不一致的条目不显示。Stage0（2026-11-28）fail-closed：
 * 无戳条目也不内嵌显示（不再「兼容显示」，改入裁决中心「未归属」桶）。
 * E26（2026-09-29）：裁决中心（U6AdjudicationCenter）同口径盯会话（经
 * sessionId prop 过滤）——本组件全局队列语义口径已成为历史。
 */
export function U6QuestionCardList({ sessionId }: { sessionId?: string }) {
  const { t } = useTranslation()
  const pendingEntries = useAppSelector(selectPendingEntries)
  const bySignalId = useAppSelector((state) => state.u6Signal.bySignalId)
  const submitDecision = useU6DecisionSubmit()
  // R11 #4：tab 选中态 + 列表最小化——组件本地 state（不改 u6Adjudication store 语义）
  const [collapsed, setCollapsed] = useState(false)
  const [activeTabId, setActiveTabId] = useState<string | null>(null)

  // 展示集：全部 pending（不漏）；按到达频道过滤到当前会话。
  // F4（2026-09-05 终态不消散修复）：移除「近期终态条目保留展示」分支——
  // F-H 原则③「不留」：markDecided/markExpired 后条目与裁决中心同帧脱离呈现
  // （selectPendingEntries 天然过滤终态）。④-c r5 活测实证 decided 收口态
  // 无限期驻留（含重启 persist 恢复）为人类感知缺陷「大框不消失」；裁决结果
  // 留痕归消息流回执 + U1 账本，对话流内嵌卡是交互面非留痕面。
  const displayEntries = useMemo(() => {
    if (!sessionId) return pendingEntries
    // Stage0（2026-11-28）fail-closed：无戳条目不归属当前对话，不内嵌显示
    //（其可观测面 = 裁决中心「未归属」桶）；旧「无戳兼容显示」是把 bug 当 expected。
    return pendingEntries.filter((e) => e.channel_session_id === sessionId)
  }, [pendingEntries, sessionId])

  const cards = useMemo(
    () =>
      displayEntries
        .map((entry) => {
          const signal = bySignalId[entry.signal_id]
          if (!signal) return null
          const question = parseU6QuestionSignal(signal)
          if (!question) return null
          return { entry, question }
        })
        .filter((item): item is { entry: (typeof displayEntries)[number]; question: NonNullable<ReturnType<typeof parseU6QuestionSignal>> } => item !== null),
    [displayEntries, bySignalId]
  )

  if (cards.length === 0) return null

  // R11 #4 tab 单卡：激活条无效（含裁决收口脱离 pending）时回落最新一条
  // （尾部即最新，与裁决中心 latest 同口径）；「裁决提交后自动切到下一条
  // pending」由此承载——提交 → markDecided → 激活 id 脱离 cards → 回落
  // 剩余队列最新 = 下一条。
  const activeCard =
    cards.find((c) => c.entry.question_id === activeTabId) ?? cards[cards.length - 1] ?? null
  const latestCard = cards[cards.length - 1]

  // R11 #4 最小化：收起为一行摘要条（N 项待裁决 · 最新摘要；点击恢复展开）
  if (collapsed) {
    return (
      <CardListWrapper data-testid="u6-question-card-list">
        <CollapsedBar
          data-testid="u6-question-list-collapsed-bar"
          onClick={() => setCollapsed(false)}
          title={t('agent.u6.expand', '展开')}>
          <ChevronRight size={12} color={GOV_VISUAL.accent} />
          <CollapsedText>
            {t('agent.u6.pendingCount', { count: cards.length })} · {latestCard.question.contextSummary}
          </CollapsedText>
        </CollapsedBar>
      </CardListWrapper>
    )
  }

  return (
    <CardListWrapper data-testid="u6-question-card-list">
      <ListHeaderRow>
        {cards.length > 1 && (
          <ListTabStrip data-testid="u6-question-list-tabs">
            {cards.map(({ entry, question }) => {
              const active = entry.question_id === activeCard?.entry.question_id
              return (
                <ListTabButton
                  key={entry.question_id}
                  data-testid="u6-question-list-tab"
                  data-question-id={entry.question_id}
                  data-active={active ? 'true' : 'false'}
                  $active={active}
                  title={question.contextSummary}
                  onClick={() => setActiveTabId(entry.question_id)}>
                  <ListTabDot />
                  <ListTabLabel>{question.contextSummary}</ListTabLabel>
                </ListTabButton>
              )
            })}
          </ListTabStrip>
        )}
        <ListCollapseAction
          data-testid="u6-question-list-collapse"
          role="button"
          tabIndex={0}
          title={t('agent.u6.collapse', '收起')}
          onClick={() => setCollapsed(true)}>
          <Minus size={12} />
        </ListCollapseAction>
      </ListHeaderRow>
      {activeCard && (
        <U6QuestionCard
          key={activeCard.entry.question_id}
          question={activeCard.question}
          entry={activeCard.entry}
          onSubmit={async (payload) => {
            const selected = payload.decision.selected_option ?? payload.decision.decision
            // f23 E5b-1：补充说明（comment，填空/补充通道）随载荷透传——修前丢弃
            const comment = payload.decision.comment ?? null
            const ok = await submitDecision(activeCard.question, activeCard.entry, selected, comment)
            if (!ok) throw new Error('U6 decision submission rejected')
          }}
        />
      )}
    </CardListWrapper>
  )
}

export default U6QuestionCardList
