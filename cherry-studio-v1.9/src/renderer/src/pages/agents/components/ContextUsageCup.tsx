/**
 * ContextUsageCup —— 会话输入区「上下文用量小水杯」（2026-12-09 人类「GUI 做成小水杯」）。
 *
 * 形态：SVG 杯形 + 水位随占用百分比 + 三段配色（≤30 淡绿 / >30 且 ≤70 淡黄 / >70 淡红）。
 * 悬浮/点击：antd Popover 展示摘要 tooltip + 详情面板（输入/上限/%/输出/reasoning/cache/provider/model/最后活动）。
 * 降级/边界：按显式状态机按态渲染——
 *   no_session（无会话）/ loading（加载骨架灰杯）/ empty（暂无用量灰杯）/
 *   ready（百分比）/ degraded（灰杯 + tokens，上限未知）/
 *   compacted（已压缩/待下一轮）/ cleared（已清空/待下一轮）/
 *   epoch_unknown（已压缩但边界未知，用量可能为压缩前，不给水位）/ interrupted（已中断）/ error（可重试）。
 * 绝不伪造百分比；不以旧值冒充新态。
 *
 * 数据来自 `useSessionContextUsage`（分子=边界后最后一条带 token assistant 的真上传输入；
 * 分母=产生 usage 的消息模型 context；边界=压缩/清空）。
 */
import { useId, useMemo } from 'react'

import { useTranslation } from 'react-i18next'
import styled from 'styled-components'

import { Popover } from 'antd'

import { contextColor } from '@renderer/pages/agents/hooks/contextUsageModel'
import { useSessionContextUsage } from '@renderer/pages/agents/hooks/useSessionContextUsage'

export interface ContextUsageCupProps {
  /** agent 会话 id（可选；首页 home topic 场景改用 `topicId`）。 */
  sessionId?: string
  /** 直接指定 topic id（首页 home topic 用；优先于 `sessionId`）。 */
  topicId?: string
  modelRef?: string | null
  provider?: string | null
  modelName?: string | null
  size?: number
}

const CUP_VIEW_WIDTH = 24
const CUP_VIEW_HEIGHT = 28
const CUP_INTERIOR_TOP = 5
const CUP_INTERIOR_BOTTOM = 26.5
const CUP_INTERIOR_HEIGHT = CUP_INTERIOR_BOTTOM - CUP_INTERIOR_TOP
const CUP_PATH = 'M5 5 H19 L17.5 25 Q17.5 26.5 16 26.5 H8 Q6.5 26.5 6.5 25 Z'
const HANDLE_PATH = 'M19 9 q4 0 4 4 q0 4 -4 4'

function formatNumber(value: number | null | undefined): string {
  if (value == null || !Number.isFinite(value)) return '—'
  return value.toLocaleString()
}

const ContextUsageCup = ({ sessionId, topicId, modelRef, provider, modelName, size = 18 }: ContextUsageCupProps) => {
  const { t } = useTranslation()
  const clipId = useId()
  const { view, refresh } = useSessionContextUsage({ sessionId, topicId, modelRef, provider, modelName })

  const { state } = view
  const isPlaceholderState =
    state === 'no_session' ||
    state === 'loading' ||
    state === 'empty' ||
    state === 'compacted' ||
    state === 'cleared' ||
    state === 'epoch_unknown' ||
    state === 'error'
  const waterColor = contextColor(view.level)
  const strokeColor = view.level === 'unknown' ? '#bfbfbf' : 'var(--color-border)'
  const fillHeight =
    !isPlaceholderState && view.percent != null
      ? (Math.min(Math.max(view.percent, 0), 100) / 100) * CUP_INTERIOR_HEIGHT
      : 0

  const stateLabel = useMemo(() => {
    const input = formatNumber(view.inputTokens)
    const limit = view.limitContext != null ? formatNumber(view.limitContext) : '—'
    switch (state) {
      case 'no_session':
        return t('eureka.contextUsage.stateNoSession', { defaultValue: '暂无会话' })
      case 'loading':
        return t('eureka.contextUsage.stateLoading', { defaultValue: '上下文用量加载中' })
      case 'empty':
        return t('eureka.contextUsage.stateEmpty', { defaultValue: '暂无用量' })
      case 'cleared':
        return t('eureka.contextUsage.stateCleared', { defaultValue: '上下文已清空，等待下一轮' })
      case 'compacted':
        return t('eureka.contextUsage.ariaCompacted', {
          limit,
          defaultValue: '上下文已压缩，等待下一轮（上限 {{limit}}）'
        })
      case 'epoch_unknown':
        return t('eureka.contextUsage.ariaEpochUnknown', {
          defaultValue: '已压缩（边界未知），用量可能为压缩前，待下一轮'
        })
      case 'interrupted':
        return t('eureka.contextUsage.stateInterrupted', { input, defaultValue: '已中断（最后用量 {{input}}）' })
      case 'error':
        return t('eureka.contextUsage.stateError', { defaultValue: '上下文用量读取失败，点击重试' })
      case 'degraded':
        return t('eureka.contextUsage.ariaUnknown', { input, defaultValue: '上下文用量 {{input}}（上限未知）' })
      case 'ready':
      default:
        return view.percent == null
          ? t('eureka.contextUsage.ariaUnknown', { input, defaultValue: '上下文用量 {{input}}（上限未知）' })
          : t('eureka.contextUsage.aria', {
              input,
              percent: view.percent,
              defaultValue: '上下文用量 {{input}}（{{percent}}%）'
            })
    }
  }, [t, state, view.inputTokens, view.limitContext, view.percent])

  const limitLine =
    view.limitContext != null
      ? `${t('eureka.contextUsage.limit')}: ${formatNumber(view.limitContext)}（${t('eureka.contextUsage.limitIsConfig')}）`
      : `${t('eureka.contextUsage.limit')}: ${t('eureka.contextUsage.limitUnknown')}`

  const percentLine =
    view.percent != null
      ? `${t('eureka.contextUsage.percent')}: ${view.percent}%`
      : `${t('eureka.contextUsage.percent')}: ${t('eureka.contextUsage.unknown')}`

  const stateLine = t(`eureka.contextUsage.state.${state}`, {
    defaultValue: `状态: ${state}`
  })

  const epochLabel = view.compacted
    ? 'compacted'
    : view.cleared
      ? 'cleared'
      : view.epochUnknown
        ? 'epoch_unknown'
        : 'current'

  const title = <strong>{t('eureka.contextUsage.title')}</strong>

  const content = (
    <Panel data-testid="context-usage-details">
      <SummaryRow>{`${t('eureka.contextUsage.usedInput')}: ${formatNumber(view.inputTokens)} ${t('eureka.contextUsage.tokensUnit')}`}</SummaryRow>
      <SummaryRow>{limitLine}</SummaryRow>
      <SummaryRow>{percentLine}</SummaryRow>
      <SummaryRow data-testid="context-usage-state">{`${t('eureka.contextUsage.stateLabel', { defaultValue: '状态' })}: ${stateLine}`}</SummaryRow>
      {view.compacted && (
        <SummaryRow data-testid="context-usage-compacted">
          {t('eureka.contextUsage.compacted', { defaultValue: '已压缩，等待下一轮' })}
        </SummaryRow>
      )}
      {view.cleared && (
        <SummaryRow data-testid="context-usage-cleared">
          {t('eureka.contextUsage.cleared', { defaultValue: '已清空，等待下一轮' })}
        </SummaryRow>
      )}
      {view.interrupted && (
        <SummaryRow data-testid="context-usage-interrupted">
          {t('eureka.contextUsage.interrupted', { defaultValue: '已中断' })}
        </SummaryRow>
      )}
      {view.epochUnknown && (
        <SummaryRow data-testid="context-usage-epoch-unknown">
          {t('eureka.contextUsage.epochUnknown', {
            defaultValue: '已压缩（边界未知），用量可能为压缩前，待下一轮'
          })}
        </SummaryRow>
      )}
      <Divider />
      <DetailRow>
        <span>{t('eureka.contextUsage.output')}</span>
        <span>{formatNumber(view.outputTokens)}</span>
      </DetailRow>
      <DetailRow>
        <span>{t('eureka.contextUsage.reasoning')}</span>
        <span>{formatNumber(view.reasoningTokens)}</span>
      </DetailRow>
      <DetailRow>
        <span>{t('eureka.contextUsage.cacheRead')}</span>
        <span>{formatNumber(view.cacheReadTokens)}</span>
      </DetailRow>
      <DetailRow>
        <span>{t('eureka.contextUsage.cacheWrite')}</span>
        <span>{formatNumber(view.cacheWriteTokens)}</span>
      </DetailRow>
      <DetailRow>
        <span>{t('eureka.contextUsage.provider')}</span>
        <span>{view.provider ?? '—'}</span>
      </DetailRow>
      <DetailRow>
        <span>{t('eureka.contextUsage.model')}</span>
        <span>{view.modelName ?? '—'}</span>
      </DetailRow>
      <DetailRow>
        <span>{t('eureka.contextUsage.attributedModel', { defaultValue: '归属模型' })}</span>
        <span data-testid="context-usage-model-ref">{view.modelRef ?? '—'}</span>
      </DetailRow>
      <DetailRow>
        <span>{t('eureka.contextUsage.lastActive')}</span>
        <span>{view.lastActiveAt ?? '—'}</span>
      </DetailRow>
    </Panel>
  )

  return (
    <Popover title={title} content={content} trigger={['hover', 'click']} placement="top" onOpenChange={refresh}>
      <CupButton
        type="button"
        data-testid="context-usage-cup"
        data-state={state}
        data-epoch={epochLabel}
        data-level={view.level}
        data-percent={view.percent ?? ''}
        data-has-usage={view.hasUsage}
        data-degraded={view.degraded}
        data-compacted={view.compacted}
        data-cleared={view.cleared}
        data-interrupted={view.interrupted}
        data-epoch-unknown={view.epochUnknown}
        data-model-ref={view.modelRef ?? ''}
        aria-label={stateLabel}
        title={stateLabel}
        onClick={state === 'error' ? refresh : undefined}>
        <svg
          viewBox={`0 0 ${CUP_VIEW_WIDTH} ${CUP_VIEW_HEIGHT}`}
          width={size}
          height={size}
          role="img"
          aria-hidden="true">
          <defs>
            <clipPath id={clipId}>
              <path d={CUP_PATH} />
            </clipPath>
          </defs>
          <path d={CUP_PATH} fill="none" stroke={strokeColor} strokeWidth={1.5} />
          <path d={HANDLE_PATH} fill="none" stroke={strokeColor} strokeWidth={1.5} />
          {fillHeight > 0 ? (
            <rect
              x={4}
              y={CUP_INTERIOR_BOTTOM - fillHeight}
              width={16}
              height={fillHeight}
              fill={waterColor}
              opacity={0.9}
              clipPath={`url(#${clipId})`}
            />
          ) : null}
        </svg>
      </CupButton>
    </Popover>
  )
}

const CupButton = styled.button`
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 2px;
  border: none;
  background: transparent;
  cursor: pointer;
  line-height: 0;
  border-radius: 4px;

  &:hover {
    background: var(--color-background-mute);
  }
`

const Panel = styled.div`
  min-width: 220px;
  font-size: 12px;
`

const SummaryRow = styled.div`
  line-height: 1.6;
`

const Divider = styled.div`
  height: 1px;
  margin: 6px 0;
  background: var(--color-border);
`

const DetailRow = styled.div`
  display: flex;
  justify-content: space-between;
  gap: 16px;
  line-height: 1.6;
`

export default ContextUsageCup
