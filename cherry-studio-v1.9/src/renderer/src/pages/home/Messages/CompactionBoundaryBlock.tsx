import { useEurekaCapabilityActions } from '@renderer/hooks/useMessageOperations'
import type { CompactionOperation } from '@renderer/services/CompactionStatusService'
import { useAppSelector } from '@renderer/store'
// 2026-12-11（叶 G）：fork 纯逻辑走独立轻量模块（详见 utils/forkAccessibility.ts 头注）。
import { newForkNonce, runForkWithToast } from '@renderer/utils/forkAccessibility'
import { Archive, ChevronDown, ChevronUp, GitFork } from 'lucide-react'
import React, { useCallback, useState } from 'react'
import { useTranslation } from 'react-i18next'
import styled from 'styled-components'

interface Props {
  operation: CompactionOperation
  /** 用于解析桥会话 id（fork 接线）；缺省/无桥时 fork 禁用。 */
  topicId?: string
}

const formatClock = (ms: number | null | undefined): string => {
  if (!ms || !Number.isFinite(ms)) return ''
  try {
    return new Date(ms).toLocaleTimeString()
  } catch {
    return ''
  }
}

/**
 * 压缩完成态：消息时间线内的分割块（2026-12-10）。
 * 静态、随列表滚动；仅展示，不承载终止/重试动作（归 active/error 条）。
 */
const CompactionBoundaryBlock: React.FC<Props> = ({ operation, topicId }) => {
  const { t } = useTranslation()
  const [expanded, setExpanded] = useState(false)
  const [forking, setForking] = useState(false)
  const bridgeBaseURL = useAppSelector((state) => state.runtime?.bridgeBaseURL ?? null)
  const eurekaActions = useEurekaCapabilityActions(topicId)
  // legacy applied compaction 的 operation_id 可能为 null（无 lifecycle）——此时走 full fork（body {}，
  // 无 messageID）正是「摘要 + 压缩后有效上下文」入口。故 canFork 只要求 bridge + topicId。
  const canFork = Boolean(bridgeBaseURL) && Boolean(topicId)

  const handleFork = useCallback(
    async (options?: { nonce?: string }) => {
      if (!canFork || forking) return
      setForking(true)
      try {
        // operation_id 存在 → cmp_ 精确目标；为空 → full fork（无 messageID）。
        // 运行可见性：立即持久 loading toast，同 key 替换成功/错误（runForkWithToast）。
        await runForkWithToast(
          () =>
            operation.operation_id
              ? eurekaActions.fork(operation.operation_id, options)
              : eurekaActions.forkFull(options),
          window.toast,
          {
            loadingTitle: t('messageMenubar.eureka.forking'),
            loadingHint: t('messageMenubar.eureka.forkingHint'),
            failedTitle: t('messageMenubar.eureka.failed'),
            succeeded: (childId) => t('messageMenubar.eureka.forkSucceeded', { childId })
          }
        )
      } finally {
        setForking(false)
      }
    },
    [canFork, eurekaActions, forking, operation.operation_id, t]
  )

  const seq = typeof operation.upto_seq === 'number' ? operation.upto_seq : null
  const clock = formatClock(operation.updated_at_ms)
  const initiatorAgent = operation.initiator === 'agent'
  const summary = operation.summary ?? ''
  const hasSummary = summary.trim().length > 0

  return (
    <Boundary
      data-eureka-compaction-boundary="true"
      data-eureka-compaction-state="succeeded"
      role="separator"
      aria-label={t('compaction.boundary.boundaryAria')}>
      <DividerRow>
        <Line />
        <Center>
          <Archive size={13} />
          <Label>{t('compaction.boundary.compacted')}</Label>
          {seq !== null && <Seq>{t('compaction.boundary.seq', { seq })}</Seq>}
          {clock && <Time>{clock}</Time>}
          {initiatorAgent && <AgentTag>{t('compaction.boundary.agent')}</AgentTag>}
        </Center>
        <Line />
      </DividerRow>

      <ActionsRow>
        <ForkButton
          type="button"
          data-eureka-fork-source="compaction-boundary"
          disabled={!canFork || forking}
          title={!canFork ? t('messageMenubar.eureka.forkDisabled') : undefined}
          onClick={() => void handleFork()}>
          <GitFork size={13} />
          {forking ? t('messageMenubar.eureka.forking') : t('messageMenubar.eureka.fork')}
        </ForkButton>
        <ForkButton
          type="button"
          data-eureka-fork-source="compaction-boundary-again"
          disabled={!canFork || forking}
          title={!canFork ? t('messageMenubar.eureka.forkDisabled') : undefined}
          onClick={() => void handleFork({ nonce: newForkNonce() })}>
          {t('messageMenubar.eureka.forkAgain')}
        </ForkButton>
      </ActionsRow>

      {hasSummary && (
        <SummaryToggle
          type="button"
          onClick={() => setExpanded((prev) => !prev)}
          aria-expanded={expanded}>
          {expanded ? <ChevronUp size={13} /> : <ChevronDown size={13} />}
          {expanded ? t('compaction.boundary.hideSummary') : t('compaction.boundary.viewSummary')}
        </SummaryToggle>
      )}

      {expanded && hasSummary && <Summary>{summary}</Summary>}
    </Boundary>
  )
}

const Boundary = styled.div`
  position: static;
  display: flex;
  flex-direction: column;
  gap: 4px;
  width: 100%;
  margin: 6px 0;
  padding: 4px 10px;
  background: transparent;
  border: 0;
  box-shadow: none;
`

const DividerRow = styled.div`
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
`

const Line = styled.div`
  flex: 1;
  height: 0;
  border-top: 1px dashed var(--color-border);
`

const Center = styled.div`
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
  color: var(--color-text-3);
  font-size: 12px;
`

const Label = styled.span`
  color: var(--color-text-2);
  font-weight: 500;
`

const Seq = styled.span`
  color: var(--color-text-3);
`

const Time = styled.span`
  color: var(--color-text-3);
`

const AgentTag = styled.span`
  padding: 0 6px;
  border-radius: 999px;
  background: var(--color-background-soft, var(--color-background));
  color: var(--color-text-3);
  font-size: 11px;
`

const ActionsRow = styled.div`
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
`

const ForkButton = styled.button`
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 0;
  border: 0;
  background: transparent;
  color: var(--color-primary);
  font-size: 12px;
  cursor: pointer;

  &:disabled {
    color: var(--color-text-3);
    cursor: not-allowed;
    opacity: 0.6;
  }
`

const SummaryToggle = styled.button`
  align-self: flex-start;
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 0;
  border: 0;
  background: transparent;
  color: var(--color-primary);
  font-size: 12px;
  cursor: pointer;
`

const Summary = styled.div`
  max-height: 220px;
  overflow: auto;
  padding: 8px;
  border-radius: 6px;
  background: var(--color-background-soft, var(--color-background));
  color: var(--color-text-2);
  font-size: 12px;
  line-height: 1.5;
  white-space: pre-wrap;
`

export default React.memo(CompactionBoundaryBlock)
