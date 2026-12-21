import { EVENT_NAMES, EventEmitter } from '@renderer/services/EventService'
// F19 E2 / 3.4：状态四桶分类经唯一状态机派生（coerceLegacyState/isActiveState）
import { coerceLegacyState, isActiveState } from '@renderer/services/subagent/subagentState'
// f14 SB6 / E45：图标与配色**由 role×authority 查注册表**得出（禁止就地硬编码 role 视觉）
import { accentForRole, iconForRole, roleOfSubagent } from '@renderer/services/subagent/subagentVisual'
// F20 B6-2b / C1-1c（2026-10-07）：半终止态 intent 订阅——有 intent 时文案 ⇒「终止命令传递中」
import {
  currentRunStartOf,
  isLegacyTerminalFact,
  isRestoredReplayBlock,
  isTerminalFactActiveForRun,
  latestTerminalFactOf,
  terminalFactText
} from '@renderer/services/subagent/terminalFacts'
import { useSubagentStopIntent } from '@renderer/store/subagentStopIntent'
import type { SubagentMessageBlock } from '@renderer/types/newMessage'
import { Collapse } from 'antd'
import { ChevronRight, ExternalLink } from 'lucide-react'
import { motion, type Variants } from 'motion/react'
import React, { memo, useCallback, useMemo, useState } from 'react'
import { useTranslation } from 'react-i18next'
import styled, { keyframes } from 'styled-components'

import { GOV_BLOCK_CLASS, GOV_VISUAL } from '@ide-panel/governance'

// ============ 治理/委派容器底色（琥珀金 = 格式塔统一）============
// 容器底色/描边保持统一琥珀金（治理域格式塔，T15 唯一源 GOV_VISUAL）；
// **图标与前景强调色**改由 role×authority 查注册表得出（f14 SB6 / E45：分层标记）。
// T15：色值唯一源迁出至模块8 governance.ts（GOV_VISUAL，经 '@ide-panel/governance'
// 别名消费），本地常量别名保留以收窄本文件 diff。
const GOVERNANCE_BG = GOV_VISUAL.bg
const GOVERNANCE_BG_STRONG = GOV_VISUAL.bgStrong
const GOVERNANCE_BORDER = GOV_VISUAL.border

// 复刻 ThinkingEffect 的 lightbulbVariants 流动语言：委派中盾牌持续脉冲
const shieldWritingVariants: Variants = {
  active: {
    opacity: [1, 0.35, 1],
    transition: {
      duration: 1.4,
      ease: 'easeInOut',
      times: [0, 0.5, 1],
      repeat: Infinity
    }
  },
  idle: {
    opacity: 1,
    transition: {
      duration: 0.3,
      ease: 'easeInOut'
    }
  }
}

const shimmer = keyframes`
  from {
    background-position: 200% 0;
  }
  to {
    background-position: -200% 0;
  }
`

interface Props {
  block: SubagentMessageBlock
}

const SubagentBlock: React.FC<Props> = ({ block }) => {
  const { t } = useTranslation()
  const [activeKey, setActiveKey] = useState<'detail' | ''>('')

  // F19 E2 / 3.4（V2.4 渲染判定健壮，2026-10-05）：状态分类经**唯一状态机**派生（四桶），
  // 废弃布尔级联「非 done/failed 即委派中」——后者把 legacy 'success'/'error' token 与
  // 一切未识别值淹没进「委派中」（= 滞留在呈现层的投影，E2 子因④）。
  //   活跃委派中 = isActiveState（requested/spawning/running/blocked/settling——含 paused 等待人类）；
  //   完成 = succeeded（含 legacy 'success'）；失败 = failed|cancelled（含 legacy 'error'）；
  //   未判定 = unknown（E1 第三态 UNKNOWN 同载体；含一切未识别遗留 token——不冒充成功、不滞留委派中）。
  // 变更档：20261005_模块0_F19E2滞留正在委派收敛.md
  // R7：已确认终止事实优先于 stale block.status（reload/权威回填可把块写回 failed/writing）。
  // R8 E4：只有**对该 run 有效**的 fact 才压制（块 createdAt 是 run 起点证据；旧 run 的
  // fact 保留为历史但不压制新 run）。无法判定 run 起点 ⇒ fail-closed 沿用 fact 并标 legacy。
  const rawTerminalFact = latestTerminalFactOf(block.childSessionId)
  // R8 叶 R：restored/replay 块的 createdAt 是重放建块时刻，不作新 run 证据。
  const createdAt =
    block.createdAt && !isRestoredReplayBlock(block) ? Date.parse(block.createdAt) : Number.NaN
  const knownRunStart = currentRunStartOf(block.childSessionId)
  const runStartedAt =
    Number.isFinite(createdAt) && knownRunStart !== null
      ? Math.max(createdAt, knownRunStart)
      : Number.isFinite(createdAt)
        ? createdAt
        : knownRunStart
  const terminalFact =
    rawTerminalFact && isTerminalFactActiveForRun(rawTerminalFact, runStartedAt) ? rawTerminalFact : undefined
  const state = terminalFact?.state ?? coerceLegacyState(block.status)
  const isWriting = isActiveState(state)
  const isCancelled = state === 'cancelled'
  const isFailed = state === 'failed'
  // F20 B6-2b / C1-1c（2026-10-07，协同 MD §4.1）：半终止态叠加——人在停止点击瞬间登记的
  // 「终止意图」（呈现层上下文）在场 ∧ 块未终态 ⇒ 呈现「终止命令传递中」（机判锚
  // data-subagent-stopping，add-only）。四桶状态分类逻辑零改动（isActiveState 已含 settling）。
  const stopIntentActive = useSubagentStopIntent(block.childSessionId)
  const stopping = stopIntentActive && isWriting
  // F19 批次2 Task 2（E1 V1.2）：第三态「历史重放·未判定」（UNKNOWN）——restored 重放块
  // 的显式结算态，先于 isWriting 判定（否则第三态落「委派中」= 另一种误显）。
  // 变更档：20261005_模块0_F19E1委派误显第三态.md
  const isRestoredUnknown = state === 'unknown'

  const name = block.subagent?.name || 'Subagent'
  const task = block.task || ''
  const errorSummary = terminalFact
    ? `${terminalFactText(terminalFact)}${isLegacyTerminalFact(terminalFact) ? ' · 历史记录（无 run 起点）' : ''}`
    : block.decision || block.error?.message || ''
  // f14 SB6 / E45：身份 → 视觉标记（图标/配色）由注册表 role×authority 查表得出。
  // 缺载荷/非法 kind → role=unknown → 中性图标 + 中性色（不享治理视觉，不冒充 Homura）。
  const role = roleOfSubagent(block.subagent)
  const RoleIcon = iconForRole(role)
  const accent = accentForRole(role)

  // 跳转入口：发出「侧栏委派区定位」事件，payload 以 childSessionId + ref 承载
  // （委派收纳区为 Task 5，本组件只负责发出，不消费）
  const handleNavigateToDelegation = useCallback(
    (event: React.MouseEvent) => {
      event.stopPropagation()
      void EventEmitter.emit(EVENT_NAMES.NAVIGATE_SUBAGENT, {
        childSessionId: block.childSessionId,
        ref: block.ref
      })
    },
    [block.childSessionId, block.ref]
  )

  const header = useMemo(() => {
    if (isWriting) {
      return (
        // F21 R14 E / 案6③（2026-10-11）：writing 分支补统一机判锚（add-only，视觉不动——
        // 既有盾牌脉冲 opacity 1→.35→1 + 辉光文字即「呼吸」语言，复核足够）。
        <HeaderRow data-subagent-stopping={stopping ? 'true' : undefined} data-subagent-running="true">
          <ShieldIconWrapper>
            <motion.div variants={shieldWritingVariants} animate="active" initial="idle">
              <RoleIcon size={14} strokeWidth={2} color={accent} />
            </motion.div>
          </ShieldIconWrapper>
          <WritingText>
            {stopping
              ? t('message.subagent.stopping')
              : task
                ? t('message.subagent.writing', { name, task })
                : t('message.subagent.writingNoTask', { name })}
          </WritingText>
        </HeaderRow>
      )
    }

    // F19 批次2 Task 2（E1 V1.2）：第三态分支——「历史重放·未判定」。视觉区分：
    // 静态盾牌（无脉冲=非运行）+ 中性 text-3 色（非 error 红=非失败）+ decision 摘要。
    // 核态对账命中后本分支被 DONE/FAILED 覆盖（C4），不长期驻留。
    if (isRestoredUnknown) {
      return (
        <HeaderRow data-delegation-third-state="restored-unknown">
          <ShieldIconWrapper>
            <RoleIcon size={14} strokeWidth={2} color="var(--color-text-3)" />
          </ShieldIconWrapper>
          <NameText $accent={accent}>{name}</NameText>
          <RestoredUnknownText>{t('message.subagent.restoredUnknown')}</RestoredUnknownText>
          {errorSummary && <ErrorSummary>{errorSummary}</ErrorSummary>}
        </HeaderRow>
      )
    }

    if (isFailed || isCancelled) {
      return (
        <HeaderRow data-subagent-cancelled={isCancelled ? 'true' : undefined}>
          <ShieldIconWrapper>
            <RoleIcon
              size={14}
              strokeWidth={2}
              color={isCancelled ? 'var(--color-text-3)' : 'var(--color-error)'}
            />
          </ShieldIconWrapper>
          {/* f8 T3：委派组摘要行要求「谁 + 状态 + 一行结论」——终态补显子代理名（谁） */}
          <NameText $accent={accent}>{name}</NameText>
          <FailedText>{t(isCancelled ? 'message.subagent.cancelled' : 'message.subagent.failed')}</FailedText>
          {/* f8 中止副标：仅由协调器 failed(human_aborted) 驱动；缺失 / 'error' / 非 FAILED 一律不显示（不伪造） */}
          {isFailed && block.failureReason === 'human_aborted' && (
            <HumanAbortedBadge data-delegation-human-aborted="true">
              {t('message.subagent.humanAborted')}
            </HumanAbortedBadge>
          )}
          {errorSummary && <ErrorSummary>{errorSummary}</ErrorSummary>}
        </HeaderRow>
      )
    }

    return (
      <HeaderRow>
        <ShieldIconWrapper>
          <RoleIcon size={14} strokeWidth={2} color={accent} />
        </ShieldIconWrapper>
        {/* f8 T3：委派组摘要行要求「谁 + 状态 + 一行结论」——终态补显子代理名（谁） */}
        <NameText $accent={accent}>{name}</NameText>
        <DoneText>{t('message.subagent.done', { ref: block.ref })}</DoneText>
        <NavigateButton $accent={accent} onClick={handleNavigateToDelegation} disabled={!block.childSessionId}>
          <ExternalLink size={12} strokeWidth={2} />
          <span>{t('message.subagent.viewInDelegation')}</span>
        </NavigateButton>
      </HeaderRow>
    )
  }, [isWriting, isFailed, isCancelled, isRestoredUnknown, stopping, name, task, errorSummary, t, block.ref, block.failureReason, handleNavigateToDelegation])

  const detailItems = useMemo(() => {
    const items: { label: string; value: string }[] = []
    if (task) {
      items.push({ label: t('message.subagent.task'), value: task })
    }
    if (block.childSessionId) {
      items.push({ label: t('message.subagent.childSession'), value: block.childSessionId })
    }
    if (block.anchorPath) {
      items.push({ label: t('message.subagent.anchorPath'), value: block.anchorPath })
    }
    if (block.decision) {
      items.push({ label: t('message.subagent.decision'), value: block.decision })
    }
    return items
  }, [task, block.childSessionId, block.anchorPath, block.decision, t])

  return (
    <CollapseContainer
      activeKey={activeKey}
      size="small"
      className={`${GOV_BLOCK_CLASS} ${GOV_BLOCK_CLASS}--delegated-block`}
      data-gov-block="delegated-block"
      /* F20 批3 D-6（2026-10-12，变更档 20261012_模块8_F20子会话委派态修复批.md）：
         委派卡状态机值锚——取 coerceLegacyState(block.status) 九态枚举（与文案解耦），
         MDLT 机判依赖（主档 §四 通道B盲区③）；Wave-3 换算：∉{succeeded,failed,cancelled}
         ⇔ 预告口径 ∉{done,failed}。只加属性，零样式/零行为变化。 */
      data-delegation-status={state}
      onChange={() => setActiveKey((key) => (key ? '' : 'detail'))}
      ghost
      items={[
        {
          key: 'detail',
          label: (
            <HeaderArea>
              {header}
              <ChevronWrapper $active={activeKey === 'detail'}>
                <ChevronRight size={18} color="var(--color-text-3)" strokeWidth={1.5} />
              </ChevronWrapper>
            </HeaderArea>
          ),
          children: (
            <DetailPanel>
              {detailItems.length > 0 ? (
                detailItems.map((item) => (
                  <DetailRow key={item.label}>
                    <DetailLabel>{item.label}</DetailLabel>
                    <DetailValue>{item.value}</DetailValue>
                  </DetailRow>
                ))
              ) : (
                <EmptyDetail>{t('message.subagent.noDetail')}</EmptyDetail>
              )}
            </DetailPanel>
          ),
          showArrow: false
        }
      ]}
    />
  )
}

// ============ Styled Components ============

const CollapseContainer = styled(Collapse)`
  width: 100%;

  .ant-collapse-item-active > .ant-collapse-header {
    border-radius: 10px 10px 0 0 !important;
  }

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

  .ant-collapse-content {
    border: 0.5px solid ${GOVERNANCE_BORDER};
    border-top: none;
    border-radius: 0 0 10px 10px;
    background: ${GOVERNANCE_BG};

    .ant-collapse-content-box {
      padding: 10px 12px !important;
    }
  }
`

const HeaderArea = styled.div`
  display: flex;
  align-items: center;
  width: 100%;
  height: 100%;
`

const HeaderRow = styled.div`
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

  > div {
    display: flex;
    align-items: center;
    justify-content: center;
  }
`

const WritingText = styled.div`
  flex: 1;
  min-width: 0;
  overflow: hidden;
  font-size: 13px;
  font-weight: 500;
  line-height: 14px;
  white-space: nowrap;
  background: linear-gradient(90deg, var(--color-text-3) 25%, var(--color-text-1) 50%, var(--color-text-3) 75%);
  background-size: 200% 100%;
  -webkit-background-clip: text;
  background-clip: text;
  -webkit-text-fill-color: transparent;
  color: transparent;
  animation: ${shimmer} 2.4s linear infinite;
`

const DoneText = styled.div`
  flex: 1;
  min-width: 0;
  font-size: 13px;
  font-weight: 500;
  line-height: 14px;
  color: var(--color-text-1);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
`

const FailedText = styled.div`
  flex-shrink: 0;
  font-size: 13px;
  font-weight: 500;
  line-height: 14px;
  color: var(--color-error);
`

// F19 批次2 Task 2（E1 V1.2）：第三态文案——中性 text-2 色（区别于 FailedText 的 error
// 红与 WritingText 的 shimmer 流动），不抢「失败」也不冒充「进行中」。
const RestoredUnknownText = styled.div`
  flex-shrink: 0;
  font-size: 13px;
  font-weight: 500;
  line-height: 14px;
  color: var(--color-text-2);
`

// f8 T3：终态摘要行的「谁」（子代理名）。WRITING 分支已由 i18n 文案内嵌名字，
// 此处分弥补 DONE/FAILED 两态缺失的「谁」，使委派组展开后的摘要行满足
// 「谁 + 状态 + 一行结论」三要素。
const NameText = styled.div<{ $accent: string }>`
  flex-shrink: 0;
  max-width: 120px;
  margin-right: 8px;
  font-size: 12px;
  font-weight: 600;
  line-height: 14px;
  color: ${(p) => p.$accent};
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
`

const ErrorSummary = styled.div`
  flex: 1;
  min-width: 0;
  margin-left: 8px;
  font-size: 12px;
  color: var(--color-text-2);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
`

// f8 中止副标：失败条目上的「人类中止」标记（仅 failureReason === 'human_aborted' 渲染）
const HumanAbortedBadge = styled.div`
  flex-shrink: 0;
  margin-left: 8px;
  padding: 1px 6px;
  font-size: 11px;
  font-weight: 500;
  line-height: 15px;
  color: var(--color-text-2);
  background: var(--color-background-soft);
  border: 0.5px solid var(--color-border);
  border-radius: 6px;
  white-space: nowrap;
`

const NavigateButton = styled.button<{ $accent: string }>`
  display: inline-flex;
  align-items: center;
  gap: 4px;
  flex-shrink: 0;
  margin-right: 6px;
  padding: 3px 8px;
  font-size: 12px;
  line-height: 1;
  color: ${(p) => p.$accent};
  background: transparent;
  border: 0.5px solid ${GOVERNANCE_BORDER};
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.2s;

  &:hover:not(:disabled) {
    background: ${GOVERNANCE_BG_STRONG};
  }

  &:disabled {
    opacity: 0.4;
    cursor: not-allowed;
  }

  &:focus-visible {
    outline: 2px solid ${(p) => p.$accent};
    outline-offset: 2px;
  }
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

const DetailPanel = styled.div`
  display: flex;
  flex-direction: column;
  gap: 6px;
`

const DetailRow = styled.div`
  display: flex;
  align-items: baseline;
  gap: 8px;
  font-size: 12px;
`

const DetailLabel = styled.span`
  flex-shrink: 0;
  color: var(--color-text-3);
`

const DetailValue = styled.span`
  min-width: 0;
  color: var(--color-text-2);
  word-break: break-all;
  overflow-wrap: anywhere;
`

const EmptyDetail = styled.div`
  font-size: 12px;
  color: var(--color-text-3);
`

export default memo(SubagentBlock)
