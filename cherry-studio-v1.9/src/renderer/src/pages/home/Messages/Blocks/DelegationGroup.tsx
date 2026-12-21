import { GOV_BLOCK_CLASS, GOV_VISUAL } from '@ide-panel/governance'
// F21 R14 E / 案6②（2026-10-11）：组头运行呼吸点（running > 0 时在场；判定源 = 既有状态机计数）
import RunningPulse from '@renderer/components/RunningPulse'
// F18 A5 / E4（2026-10-05）：分节数据源平铺 sectionDelegations → 折叠收纳 collapseDelegationSections
// （A4 纯函数层出口；默认 role 单轴 + windowLimit=6，人类已裁 2026-10-05，prop 可注入 = J4c 通路）。
import {
  collapseDelegationSections,
  DEFAULT_DELEGATION_WINDOW_LIMIT,
  type DelegationBlockLike
} from '@renderer/services/subagent/subagentBatch'
import { safeResolve } from '@renderer/services/subagent/subagentSpec'
// F20 B6-2b / C1-1d（2026-10-07）：组头计数统一状态机派生 + 半终止态（终止意图）叠加
import { coerceLegacyState, isActiveState } from '@renderer/services/subagent/subagentState'
// f14 SB6 / E45·E46：视觉标记/配色由 role 查表（禁止就地硬编码 role 视觉）
import { accentForRole, iconForRole, isGovernanceVisual, roleOfSubagent } from '@renderer/services/subagent/subagentVisual'
import { isSubagentStopIntentActive, useSubagentStopIntentVersion } from '@renderer/store/subagentStopIntent'
import type { SubagentMessageBlock } from '@renderer/types/newMessage'
import { Collapse } from 'antd'
import { ChevronRight, ShieldAlert } from 'lucide-react'
import React, { useEffect, useMemo, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import styled from 'styled-components'

import SubagentBlock from './SubagentBlock'

// ============ 治理/委派专属配色（琥珀金，与 SubagentBlock 同源）============
// T3（f8 规则 3）：委派组沿用委派链路的视觉语言（盾牌 + 琥珀金 + 分层色），
// 作为「同一归属的多个委派」的统一收纳单元，与执行折叠组（Wrench/中性色）区分。
const GOVERNANCE_BG = GOV_VISUAL.bg
const GOVERNANCE_BORDER = GOV_VISUAL.border

// F20 B6-2b / C1-1d（2026-10-07，协同 MD §10.2-4）：组头计数统一**状态机派生**。
// 旧口径 `isSettledDelegation = 非 DONE/FAILED 即运行中` 已废弃——它把 UNKNOWN（唯一
// 状态机下为终态）计为运行中，与块面（SubagentBlock）口径分叉；且无半终止态维度。
// 现行口径：
//   running  = isActiveState（requested/spawning/running/blocked/settling）∧ 无终止意图；
//   stopping = isActiveState ∧ 终止意图在场（半终止态：停止点击登记，TTL 30s + 终态即清）；
//   failed   = failed | cancelled；done = succeeded；unknown 为终态但非成功/失败（不冒充）。
const GROUP_KEY = 'delegation-group'

interface Props {
  /** 同一归属（parentDelegationId）的一组委派块，顺序 = 块首次出现顺序 */
  delegations: SubagentMessageBlock[]
  /** 归属键（≡ parentDelegationId）：无归属为 null（f8 T4 / I4 未归属占位判据） */
  parentDelegationId: string | null
  /** F18 A5 / E4：折叠窗口阈值（默认 DEFAULT_DELEGATION_WINDOW_LIMIT=6；组级配置通路 = J4c） */
  windowLimit?: number
}

/**
 * 委派组（f8-delegation-presentation T3 / spec §五规则 3）。
 *
 * - 标题计数：`委派 (N · M 运行中)`，N = 组内委派总数，M = 其中运行中（非终态）数量；
 * - I5 运行可见：M > 0 ⇒ **默认展开**，运行中的委派条目（「正在进行」）在主线上可见；
 * - s2-b「完成后收起为一行」：M === 0（全部完成）⇒ **收成一行摘要**，展开后可见
 *   每个委派的摘要行（谁 + 状态 + 一行结论，由既有 SubagentBlock 承载）；
 * - 下钻：组内每个 SubagentBlock 的「在委派区查看」按钮即既有只读详情入口
 *   （NAVIGATE_SUBAGENT → AgentChat → 子会话只读视图），本组件不新建第二套详情。
 */
const DelegationGroup: React.FC<Props> = ({ delegations, parentDelegationId, windowLimit }) => {
  const { t } = useTranslation()
  // 半终止态 intent 订阅：intent 登记/清除/到期 ⇒ 版本推进 ⇒ 计数重算（含 running→stopping 切换）
  const stopIntentVersion = useSubagentStopIntentVersion()

  const total = delegations.length
  // f8 T4（规则 4 / I4）：三态显式——成功 / 失败 / 运行（+ F20 半终止态「终止中」）。
  // `failed` 必须独立计数，否则 running=0 时失败会与成功一起被收成「已完成」外观
  // （GN-004 独立实测确认的缺陷）。「取消 / 人类中止」在渲染层数据面与失败**不可区分**
  // （同落 MessageBlockStatus.FAILED / 状态机 failed|cancelled）⇒ 合并计入 failed，
  // UI 不伪造区分。running/stopping 双计数器 = MB-2 判据口径（running==0 ∧ stopping==0 ⇒ 收敛）。
  const { running, stopping, failed, done, unknown } = useMemo(() => {
    let runningCount = 0
    let stoppingCount = 0
    let failedCount = 0
    let doneCount = 0
    let unknownCount = 0
    for (const block of delegations) {
      const state = coerceLegacyState(block.status)
      if (isActiveState(state)) {
        if (isSubagentStopIntentActive(block.childSessionId)) stoppingCount += 1
        else runningCount += 1
      } else if (state === 'succeeded') {
        doneCount += 1
      } else if (state === 'failed' || state === 'cancelled') {
        failedCount += 1
      } else if (state === 'unknown') {
        // F20 批4 R-2（B7，2026-10-13，主档 §六）：unknown **单列**——既不算运行也不算
        // 完成（修前 running==0 ⇒ allSettled ⇒ groupSummary「N 个委派已完成」把未判定
        // 卡冒充完成，运行期实证「委派 (2 · 0 运行中) 2 个委派已完成」而核 busy 全含）。
        unknownCount += 1
      }
    }
    return { running: runningCount, stopping: stoppingCount, failed: failedCount, done: doneCount, unknown: unknownCount }
  }, [delegations, stopIntentVersion])
  // 收敛 = 运行中与半终止态均归零（半终止期间保持展开、不给「已完成」摘要）
  const allSettled = running === 0 && stopping === 0
  // F20 批3 D-6（2026-10-12，变更档 20261012_模块8_F20子会话委派态修复批.md）：组级
  // 状态机值锚（rollup）——running>0 ∨ stopping>0 ⇒ 'running'；否则 failed>0 ⇒
  // 'failed'（失败不得静默入 succeeded）；否则 total>0 ∧ done===total ⇒ 'succeeded'；
  // 否则 'unknown'（仅第三态条目）。与 SubagentBlock 卡锚同枚举空间（coerceLegacyState
  // 九态的组级投影），MDLT 机判依赖；只加属性，零样式/零行为变化。
  const groupStatus =
    running > 0 || stopping > 0 ? 'running' : failed > 0 ? 'failed' : total > 0 && done === total ? 'succeeded' : 'unknown'
  // f8 T4（I4）：未归属 = 归属键缺失（parentDelegationId === null），须显式占位、不得静默。
  const isUnattributed = parentDelegationId === null

  // f14 SB4 / E56（plans/01 §5.2 消灭单指针族：「DelegationGroup 同父单组 → 组内按 depth/role 分节」）：
  // 组内按 **role**（四轴语义模型注册表派生，非 kind/name 字面量判类）分节；保持首次出现序。
  // 单节时不渲染分节标题（最小 DOM 变更，兼容既有呈现与快照）。
  // F18 A5 / E4（2026-10-05）：分节经 collapseDelegationSections（A4）——全库总数 > windowLimit
  // （默认 6）时各节折叠为「前 windowLimit 条 visible + 其余 omitted」；≤ 阈值不折叠（visible=全量、
  // omitted 空 ⇒ 渲染行为与修前平铺逐锚点一致）。
  const sections = useMemo(() => {
    const likes: DelegationBlockLike[] = delegations.map((block) => ({
      id: block.id,
      childSessionId: block.childSessionId ?? null,
      parentSessionId: block.parentSessionId ?? null,
      ref: block.ref ?? '',
      status: block.status,
      role: safeResolve({ name: block.subagent?.name, kind: block.subagent?.kind }).role
    }))
    const byId = new Map(delegations.map((block) => [block.id, block]))
    const toBlocks = (sectionLikes: DelegationBlockLike[]): SubagentMessageBlock[] =>
      sectionLikes.map((like) => byId.get(like.id)).filter((b): b is SubagentMessageBlock => !!b)
    return collapseDelegationSections(likes, {
      windowLimit: windowLimit ?? DEFAULT_DELEGATION_WINDOW_LIMIT
    }).map((section) => ({
      role: section.key,
      visibleBlocks: toBlocks(section.visibleBlocks),
      omittedBlocks: toBlocks(section.omittedBlocks),
      omittedCount: section.omittedCount,
      totalCount: section.totalCount
    }))
  }, [delegations, windowLimit])

  // F18 A5 / E4（J4b）：组级 omitted 显式（Σ 各节 omittedCount）——经组头徽标常驻呈现
  // （收起/运行态均显示，不静默）；组内容渲染 visible + omitted 全量（组头点击展开 = 直达全部，
  // 保 A2 钉定「点击组头 → 全部条目可见」与 I5 运行可见）。
  const omittedTotal = useMemo(() => sections.reduce((acc, section) => acc + section.omittedCount, 0), [sections])

  // f14 SB6 / E45：组头视觉标记由 role 查表（组内含治理族则取治理视觉，否则取首条 role）。
  const groupRoles = useMemo(() => delegations.map((block) => roleOfSubagent(block.subagent)), [delegations])
  const groupRole = useMemo(
    () => groupRoles.find((r) => isGovernanceVisual(r)) ?? groupRoles[0] ?? 'unknown',
    [groupRoles]
  )
  const GroupIcon = iconForRole(groupRole)
  const groupAccent = accentForRole(groupRole)

  // I5（运行中不收起）与 s2-b（完成后收一行）共同决定初值：有运行中 ⇒ 展开。
  const [activeKey, setActiveKey] = useState<string[]>(() => (allSettled ? [] : [GROUP_KEY]))
  const wasAllSettledRef = useRef(allSettled)

  useEffect(() => {
    if (!allSettled) {
      // 出现运行中委派 → 强制展开（运行可见），同 ToolBlockGroup 对等待态的处理
      setActiveKey((prev) => (prev.includes(GROUP_KEY) ? prev : [GROUP_KEY]))
    } else if (!wasAllSettledRef.current) {
      // 全部收敛的那一次跃迁 → 收起为一行摘要（不打断用户手动展开后的其它操作）
      setActiveKey([])
    }
    wasAllSettledRef.current = allSettled
  }, [allSettled])

  const header = useMemo(
    () => (
      <GroupHeader>
        <ShieldIconWrapper>
          <GroupIcon size={14} strokeWidth={2} color={groupAccent} />
        </ShieldIconWrapper>
        <GroupTitle>{t('message.subagent.groupTitle', { total, running })}</GroupTitle>
        {/* F21 R14 E / 案6②（2026-10-11）：运行中呼吸点——与「N · M 运行中」计数同源
            （running = isActiveState 计数 ∧ 无终止意图）⇒ 视觉形态随计数联动；停半终止
            期间 running=0 ⇒ 呼吸点自动撤（与 stopping 徽标不叠加）。 */}
        {running > 0 && (
          <GroupRunningDot>
            <RunningPulse />
          </GroupRunningDot>
        )}
        {/* F20 B6-2b / C1-1d：半终止态徽标「M 终止中」——仅 stopping>0 在场；锚值 = 计数
            （与 data-delegation-running 构成 MB-2 双计数器；缺省 = 0 ⇒ 收敛判据可判读） */}
        {stopping > 0 && (
          <StoppingBadge data-delegation-stopping={stopping}>
            {t('message.subagent.groupStopping', { stopping })}
          </StoppingBadge>
        )}
        {isUnattributed && (
          <UnattributedTag data-delegation-unattributed="true">{t('message.subagent.unattributed')}</UnattributedTag>
        )}
        {/* F18 A5 / E4（J4b）：omitted 徽标常驻组头（收起/运行态均显示）——折叠收纳显式不静默 */}
        {omittedTotal > 0 && (
          <OmittedBadge data-delegation-omitted-hint="true">
            {t('message.subagent.omittedHint', { count: omittedTotal })}
          </OmittedBadge>
        )}
        {failed > 0 && (
          <FailureBadge>
            <ShieldAlert size={12} strokeWidth={2} color="var(--color-error)" />
            <span>{t('message.subagent.groupFailed', { failed })}</span>
          </FailureBadge>
        )}
        {allSettled &&
          (failed > 0 ? (
            // f8 T4（I4）：收敛态含失败 ⇒ 摘要**不得**说「已完成」（红线 R2 静默）。
            <GroupSummary>{t('message.subagent.groupSummaryMixed', { total, done, failed })}</GroupSummary>
          ) : unknown > 0 ? (
            // F20 批4 R-2（B7）：收敛态含未判定卡 ⇒ 中性摘要（不宣称「已完成」——
            // unknown 既不算运行也不算完成；i18n key = groupSummaryUnknown）。
            <GroupSummary>{t('message.subagent.groupSummaryUnknown', { total, unknown })}</GroupSummary>
          ) : (
            <GroupSummary>{t('message.subagent.groupSummary', { total })}</GroupSummary>
          ))}
        <ChevronWrapper $active={activeKey.includes(GROUP_KEY)}>
          <ChevronRight size={18} color="var(--color-text-3)" strokeWidth={1.5} />
        </ChevronWrapper>
      </GroupHeader>
    ),
    [t, total, running, stopping, failed, done, unknown, allSettled, isUnattributed, omittedTotal, activeKey, GroupIcon, groupAccent]
  )

  const items = useMemo(
    () => [
      {
        key: GROUP_KEY,
        showArrow: false,
        label: header,
        children: (
          <GroupList>
            {sections.map((section) => {
              const SectionIcon = iconForRole(section.role)
              const sectionAccent = accentForRole(section.role)
              return (
                <GroupSection key={section.role} data-delegation-section={section.role}>
                  {sections.length > 1 && (
                    <GroupSectionHeader data-delegation-section-header={section.role}>
                      {/* f14 SB6 / E45：分节标记由 role 查表（图标 + 配色） */}
                      <SectionIcon size={11} strokeWidth={2} color={sectionAccent} />
                      <span>{section.role}</span>
                    </GroupSectionHeader>
                  )}
                  {/* F18 A5 / E4：组内容渲染 visible + omitted 全量——组头点击展开 = 直达全部条目
                      （≤ 阈值时 omitted 空 ⇒ 与修前平铺逐锚点一致，回归零变化） */}
                  {[...section.visibleBlocks, ...section.omittedBlocks].map((block) => (
                    <GroupItem key={block.id} data-block-id={block.id}>
                      <SubagentBlock block={block} />
                    </GroupItem>
                  ))}
                </GroupSection>
              )
            })}
          </GroupList>
        )
      }
    ],
    [header, sections]
  )

  return (
    <Container
      className={`${GOV_BLOCK_CLASS} ${GOV_BLOCK_CLASS}--delegation-group`}
      data-gov-block="delegation-group"
      data-delegation-status={groupStatus}
      data-delegation-total={total}
      data-delegation-running={running}
      data-delegation-done={done}
      data-delegation-failed={failed}
      data-delegation-unknown={unknown}
      data-delegation-omitted={omittedTotal}>
      <Collapse
        ghost
        size="small"
        activeKey={activeKey}
        onChange={(keys) => setActiveKey(Array.isArray(keys) ? keys : [keys])}
        items={items}
      />
    </Container>
  )
}

// ============ Styled Components ============

const Container = styled.div`
  width: 100%;
  max-width: 100%;

  .ant-collapse-header {
    box-sizing: border-box !important;
    height: 38px !important;
    min-height: 38px !important;
    padding: 0 !important;
    background: ${GOVERNANCE_BG};
    border: 0.5px solid ${GOVERNANCE_BORDER};
    border-radius: 10px !important;
    display: flex !important;
    align-items: center !important;

    .ant-collapse-header-text {
      height: 38px !important;
      min-width: 0;
      display: flex !important;
      align-items: center !important;
      flex: 1 !important;
    }
  }

  .ant-collapse-content-box {
    padding: 10px 0 0 0 !important;
  }
`

const GroupHeader = styled.div`
  display: flex;
  align-items: center;
  min-width: 0;
  flex: 1;
`

const ShieldIconWrapper = styled.div`
  width: 34px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
`

const GroupTitle = styled.div`
  flex-shrink: 0;
  font-size: 13px;
  font-weight: 500;
  line-height: 14px;
  color: var(--color-text-1);
  white-space: nowrap;
`

/** F21 R14 E / 案6②：组头运行点槽位（标题旁；与计数徽标同排） */
const GroupRunningDot = styled.span`
  display: inline-flex;
  align-items: center;
  margin-left: 8px;
  flex-shrink: 0;
`

// f8 T4（I4）：失败徽标——**表头常驻**，收起态亦可见（失败不得静默）。
const FailureBadge = styled.div`
  display: inline-flex;
  align-items: center;
  gap: 3px;
  flex-shrink: 0;
  margin-left: 8px;
  padding: 1px 6px;
  font-size: 12px;
  font-weight: 500;
  line-height: 14px;
  color: var(--color-error);
  background: transparent;
  border: 0.5px solid var(--color-error);
  border-radius: 6px;
  white-space: nowrap;
`

// F20 B6-2b / C1-1d（2026-10-07）：半终止态徽标——「M 终止中」（仅 stopping>0 渲染）。
// `data-delegation-stopping` 值 = stopping 计数：MB-1 按「锚在场」判半终止上屏、
// MB-2 双计数器按「running==0 ∧ stopping==0（缺席 ⇒ 0）∧ 块全终态」判收敛。
const StoppingBadge = styled.div`
  display: inline-flex;
  align-items: center;
  gap: 3px;
  flex-shrink: 0;
  margin-left: 8px;
  padding: 1px 6px;
  font-size: 12px;
  font-weight: 500;
  line-height: 14px;
  color: var(--color-text-2);
  background: transparent;
  border: 0.5px solid ${GOVERNANCE_BORDER};
  border-radius: 6px;
  white-space: nowrap;
`

// f8 T4（I4）：未归属标签——归属键缺失（parentDelegationId === null）的显式占位，
// 与普通归属组区分，避免「淹没在普通条目里」。
const UnattributedTag = styled.div`
  flex-shrink: 0;
  margin-left: 8px;
  padding: 1px 6px;
  font-size: 11px;
  font-weight: 500;
  line-height: 14px;
  color: var(--color-text-3);
  background: transparent;
  border: 0.5px dashed ${GOVERNANCE_BORDER};
  border-radius: 6px;
  white-space: nowrap;
`

// F18 A5 / E4（J4b）：omitted 徽标——组头常驻（收起/运行态均显示），折叠收纳显式不静默。
const OmittedBadge = styled.div`
  flex-shrink: 0;
  margin-left: 8px;
  padding: 1px 6px;
  font-size: 11px;
  font-weight: 500;
  line-height: 14px;
  color: var(--color-text-3);
  background: transparent;
  border: 0.5px dashed var(--color-border);
  border-radius: 6px;
  white-space: nowrap;
`

const GroupSummary = styled.div`
  flex: 1;
  min-width: 0;
  margin-left: 8px;
  font-size: 12px;
  color: var(--color-text-3);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
`

const ChevronWrapper = styled.div<{ $active: boolean }>`
  width: 34px;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: transform 150ms;
  transform: ${({ $active }) => ($active ? 'rotate(90deg)' : 'rotate(0deg)')};
`

const GroupList = styled.div`
  display: flex;
  flex-direction: column;
  gap: 4px;
  width: 100%;
`

// f14 SB4 / E56（§5.2）：组内按 role 分节（单节时不渲染标题）
const GroupSection = styled.div`
  display: flex;
  flex-direction: column;
  gap: 4px;
  width: 100%;
`

const GroupSectionHeader = styled.div`
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 11px;
  font-weight: 500;
  line-height: 14px;
  color: var(--color-text-3);
  padding: 2px 6px 0;
`

const GroupItem = styled.div`
  width: 100%;
`

export default React.memo(DelegationGroup)
