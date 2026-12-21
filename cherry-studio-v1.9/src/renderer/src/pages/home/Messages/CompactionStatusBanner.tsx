import { useEurekaSessionId } from '@renderer/hooks/useMessageOperations'
import { compactionStatusStore, isCompacting, useCompactionStatus } from '@renderer/services/CompactionStatusService'
import { Button } from 'antd'
import { CircleX, LoaderCircle, RotateCw } from 'lucide-react'
import React, { useEffect, useMemo, useState } from 'react'
import { useTranslation } from 'react-i18next'
import styled, { keyframes } from 'styled-components'

interface Props {
  topicId: string
}

/**
 * 压缩状态条（2026-12-10，2026-12-10 改）：仅承载进行中（可终止）/ 失败（重试 + 详情）/ 已终止（重试）。
 * 成功态不再走顶部条，由消息时间线内的 CompactionBoundaryBlock 承载。
 * 样式为非 sticky、非灰半透的轻量行（static / transparent / 虚线底）。
 */
const CompactionStatusBanner: React.FC<Props> = ({ topicId }) => {
  const { t } = useTranslation()
  const sessionId = useEurekaSessionId(topicId)
  const status = useCompactionStatus(sessionId)
  const operation = status?.operation ?? null
  const compacting = isCompacting(status)
  const [expanded, setExpanded] = useState(false)
  const [now, setNow] = useState(() => Date.now())

  useEffect(() => {
    if (!compacting) return
    const timer = setInterval(() => setNow(Date.now()), 1000)
    return () => clearInterval(timer)
  }, [compacting])

  const elapsed = useMemo(() => {
    if (!compacting || !operation?.started_at_ms) return 0
    return Math.max(0, Math.floor((now - operation.started_at_ms) / 1000))
  }, [compacting, now, operation?.started_at_ms])

  // 成功态不再走顶部悬浮条：改由消息时间线内的 CompactionBoundaryBlock 承载。
  // 无 operation 且后端报告历史已压缩 → 同样不渲染（避免成功态残留顶部条）。
  if (!operation) {
    return null
  }

  const state = operation.state
  if (state === 'succeeded') {
    return null
  }
  const initiatorAgent = operation.initiator === 'agent'

  const handleCancel = () => {
    if (!sessionId || !operation.operation_id) return
    void compactionStatusStore.cancel(sessionId, operation.operation_id)
  }

  const handleRetry = () => {
    if (!sessionId) return
    void compactionStatusStore.retry(sessionId)
  }

  return (
    <Banner data-eureka-compaction-banner="true" data-eureka-compaction-state={state}>
      {state === 'compacting' && (
        <>
          <IconWrap $tone="active">
            <LoaderCircle size={15} className="eureka-spin" />
            <BreathDots data-eureka-compaction-breathe="true" aria-hidden="true">
              {[0, 1, 2].map((index) => (
                <BreathDot key={index} $index={index} />
              ))}
            </BreathDots>
          </IconWrap>
          <TextBlock>
            <TitleText>{t('compaction.banner.compacting')}</TitleText>
            <SubText>
              {t('compaction.banner.elapsed', { seconds: elapsed })}
              {initiatorAgent ? ` · ${t('compaction.banner.initiatorAgent')}` : ''}
            </SubText>
          </TextBlock>
          <Actions>
            <Button size="small" danger onClick={handleCancel} icon={<CircleX size={13} />}>
              {t('compaction.banner.cancel')}
            </Button>
          </Actions>
        </>
      )}

      {state === 'failed' && (
        <>
          <IconWrap $tone="error">
            <CircleX size={15} />
          </IconWrap>
          <TextBlock>
            <TitleText>
              {t('compaction.banner.failed', {
                reason: operation.error || t('compaction.banner.unknownReason')
              })}
            </TitleText>
            {expanded && operation.error && <SummaryBox>{operation.error}</SummaryBox>}
          </TextBlock>
          <Actions>
            <Button size="small" onClick={() => setExpanded((prev) => !prev)} type="text">
              {t('compaction.banner.details')}
            </Button>
            <Button size="small" type="primary" onClick={handleRetry} icon={<RotateCw size={13} />}>
              {t('compaction.banner.retry')}
            </Button>
          </Actions>
        </>
      )}

      {state === 'cancelled' && (
        <>
          <IconWrap $tone="muted">
            <CircleX size={15} />
          </IconWrap>
          <TextBlock>
            <TitleText>{t('compaction.banner.cancelled')}</TitleText>
            {initiatorAgent ? <SubText>{t('compaction.banner.initiatorAgent')}</SubText> : null}
          </TextBlock>
          <Actions>
            <Button size="small" type="primary" onClick={handleRetry} icon={<RotateCw size={13} />}>
              {t('compaction.banner.retry')}
            </Button>
          </Actions>
        </>
      )}
    </Banner>
  )
}

const toneColor = (tone: 'active' | 'ok' | 'error' | 'muted') => {
  switch (tone) {
    case 'active':
      return 'var(--color-primary)'
    case 'ok':
      return 'var(--color-primary)'
    case 'error':
      return 'var(--color-error)'
    default:
      return 'var(--color-text-3)'
  }
}

const Banner = styled.div`
  position: static;
  display: flex;
  align-items: flex-start;
  gap: 10px;
  margin: 0;
  padding: 6px 10px;
  background: transparent;
  border: 0;
  border-bottom: 1px dashed var(--color-border);
  box-shadow: none;
`

const IconWrap = styled.div<{ $tone: 'active' | 'ok' | 'error' | 'muted' }>`
  display: flex;
  align-items: center;
  padding-top: 1px;
  color: ${(props) => toneColor(props.$tone)};

  .eureka-spin {
    animation: eureka-compaction-spin 1s linear infinite;

    @media (prefers-reduced-motion: reduce) {
      animation: none;
    }
  }

  @keyframes eureka-compaction-spin {
    from {
      transform: rotate(0deg);
    }
    to {
      transform: rotate(360deg);
    }
  }
`

// 压缩中呼吸动效（2026-12-12）：3 个 5px primary 色错峰呼吸点，与旋转 LoaderCircle 并存。
// 1.8s ease-in-out，按 index*0.18s 错峰；opacity + scale 双通道呼吸，transform 不占布局（不抖）。
// prefers-reduced-motion: reduce 时停动画、静态可读（0.85 opacity 保留点位；状态仍由文字承载）。
const eurekaCompactionBreathe = keyframes`
  0%,
  100% {
    opacity: 0.3;
    transform: scale(0.75);
  }
  50% {
    opacity: 1;
    transform: scale(1.15);
  }
`

const BreathDots = styled.span`
  display: inline-flex;
  align-items: center;
  gap: 3px;
  margin-left: 6px;
  flex-shrink: 0;
`

const BreathDot = styled.span<{ $index: number }>`
  display: inline-block;
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background-color: var(--color-primary);
  will-change: opacity, transform;
  animation: ${eurekaCompactionBreathe} 1.8s ease-in-out ${(p) => p.$index * 0.18}s infinite;

  @media (prefers-reduced-motion: reduce) {
    animation: none;
    opacity: 0.85;
    transform: none;
  }
`

const TextBlock = styled.div`
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
`

const TitleText = styled.div`
  font-size: 13px;
  font-weight: 500;
  color: var(--color-text-1);
  word-break: break-word;
`

const SubText = styled.div`
  font-size: 12px;
  color: var(--color-text-3);
`

const SummaryBox = styled.div`
  margin-top: 6px;
  max-height: 220px;
  overflow: auto;
  padding: 8px;
  border-radius: 6px;
  background: var(--color-background);
  color: var(--color-text-2);
  font-size: 12px;
  line-height: 1.5;
  white-space: pre-wrap;
`

const Actions = styled.div`
  display: flex;
  flex-shrink: 0;
  align-items: center;
  gap: 6px;
`

export default React.memo(CompactionStatusBanner)
