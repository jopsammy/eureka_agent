/**
 * U6 信号呈现器（S4.5 T7 §7.1：notify 真呈现 + S4.5 T8 §8.4：awaiting_human 可见）。
 *
 * 变更文档：.trae/documents/20260901_模块6_U6真升级与裁决中心.md §7.1 +
 * .trae/documents/20260901_模块0_请示卡迁入U6与awaiting.md §2.5。
 *
 * 职责：
 * - notification 桶 → IDE 通知呈现（window.toast 桥——Cherry 全仓通知惯例，
 *   useAppInit/useApiServer 等 30+ 处先例，全局挂载/主题一致）。L2/L3 区分强度：
 *   L2 → info（判断题知悉级），L3 → warning（选择题/闸门级，更醒目）。
 *   防重放：ref 记忆已呈现 signal_id（store 幂等去重先行，此处兜底补投重放）。
 * - awaiting_human 桶 → 常驻「等待人类裁决」条（S4.5 T8：P2a-d 四时点结构化信号的
 *   UI 呈现——governance_submit wait=true 进入等待 enter / 裁决到达·超时·失败 clear）。
 *   按 submission_id 折叠（后到信号覆盖同 id 状态），多请示并发各占条目互不覆盖；
 *   clear 后消散。琥珀金常驻条与治理状态条同槽位形态。
 * - governance_status 桶 → 常驻治理状态条（DelegatedRunningBar 同槽位形态：
 *   AgentChat 消息区下方输入框上方——治理域用户已建立「常驻条=后台治理活动」心智）。
 *   显示最新一条 status + detail（状态呈现区的最小可见落点；完整治理状态面板归 T8）。
 */
import { loggerService } from '@logger'
import { useAppSelector } from '@renderer/store'
import { useEffect, useMemo, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import styled from 'styled-components'

import { Clock, ShieldCheck } from 'lucide-react'
import { GOV_BLOCK_CLASS, GOV_VISUAL } from '@ide-panel/governance'
import type { U6Signal } from '@shared/agents/types'

const logger = loggerService.withContext('U6SignalPresenter')

/** 治理状态条（与 O-3 DelegatedRunningBar 同槽位形态；T15：治理琥珀金色系唯一源 GOV_VISUAL）。 */
const GovStatusBar = styled.div`
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 0 12px 4px;
  padding: 6px 12px;
  border-radius: 8px;
  background: ${GOV_VISUAL.bg};
  border: 1px solid ${GOV_VISUAL.border};
  flex-shrink: 0;
`

const GovStatusText = styled.span`
  font-size: 12px;
  color: var(--color-text-2);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
`

/** U6 通知呈现强度映射：L2 判断题 → info；L3 选择题/闸门 → warning。 */
function notifyLevel(signal: U6Signal): 'info' | 'warning' {
  return signal.level === 'L3' ? 'warning' : 'info'
}

/** awaiting_human 桶按 submission_id 折叠（后到覆盖；多请示并发互不覆盖）。
 *  S4.5 T10：条目附 sessionId（信号寻址字段）——B6 重喂 UX 的「阻塞中会话集合」
 *  数据基础（selectAwaitingElsewhereSessions 按 sessionId 分组）。 */
export function foldAwaitingEntries(
  awaitingHuman: string[],
  bySignalId: Record<string, U6Signal>
): Array<{ submissionId: string; sessionId: string; reason: string }> {
  const map = new Map<string, { submissionId: string; sessionId: string; reason: string }>()
  for (const signalId of awaitingHuman) {
    const signal = bySignalId[signalId]
    if (!signal) continue
    const payload = signal.payload as { state?: unknown; submission_id?: unknown; reason?: unknown } | undefined
    if (!payload) continue
    const submissionId = typeof payload.submission_id === 'string' ? payload.submission_id : ''
    if (!submissionId) continue
    if (payload.state === 'enter') {
      map.set(submissionId, {
        submissionId,
        sessionId: signal.session_id,
        reason: typeof payload.reason === 'string' ? payload.reason : ''
      })
    } else if (payload.state === 'clear') {
      map.delete(submissionId)
    }
  }
  return Array.from(map.values())
}

export function U6SignalPresenter() {
  const { t } = useTranslation()
  const notifications = useAppSelector((state) => state.u6Signal.notifications)
  const bySignalId = useAppSelector((state) => state.u6Signal.bySignalId)
  const governanceStatus = useAppSelector((state) => state.u6Signal.governanceStatus)
  const awaitingHuman = useAppSelector((state) => state.u6Signal.awaitingHuman)

  // 通知桥：新到 notification 信号 → window.toast（signal_id 防重放记忆）
  const presentedRef = useRef<Set<string>>(new Set())
  useEffect(() => {
    for (const signalId of notifications) {
      if (presentedRef.current.has(signalId)) continue
      presentedRef.current.add(signalId)
      const signal = bySignalId[signalId]
      if (!signal) continue
      const content = (signal.payload as { content?: unknown })?.content
      if (typeof content !== 'string' || !content) continue
      const level = notifyLevel(signal)
      if (level === 'warning') {
        window.toast?.warning?.(content)
      } else {
        window.toast?.info?.(content)
      }
      logger.info('U6 notification 已呈现', { signalId, level })
    }
  }, [notifications, bySignalId])

  // 等待人类裁决条（S4.5 T8）：awaiting_human 桶折叠——多请示并发各占一行，
  // clear 后该 submission 消散；全部消散时不占位
  const awaitingEntries = useMemo(
    () => foldAwaitingEntries(awaitingHuman, bySignalId),
    [awaitingHuman, bySignalId]
  )

  // 治理状态条：最新 governance_status 信号（状态呈现区最小可见落点）
  const [dismissedStatus, setDismissedStatus] = useState<string | null>(null)
  const latestStatusId = governanceStatus.length > 0 ? governanceStatus[governanceStatus.length - 1] : null
  const latestStatus = latestStatusId ? bySignalId[latestStatusId] : undefined
  const statusPayload = latestStatus?.payload as { status?: unknown; detail?: unknown } | undefined
  const statusText =
    statusPayload && typeof statusPayload.status === 'string'
      ? `${statusPayload.status}${typeof statusPayload.detail === 'string' && statusPayload.detail ? ` · ${statusPayload.detail}` : ''}`
      : null
  const statusDismissed = !latestStatus || !statusText || dismissedStatus === latestStatusId

  return (
    <>
      {awaitingEntries.length > 0 && (
        <GovStatusBar
          role="status"
          className={`${GOV_BLOCK_CLASS} ${GOV_BLOCK_CLASS}--awaiting-human`}
          data-testid="u6-awaiting-human"
          data-gov-block="awaiting-human">
          <Clock size={14} strokeWidth={2} color={GOV_VISUAL.accent} />
          <GovStatusText>
            {t('agent.u6.awaitingHuman', { count: awaitingEntries.length })}
            {awaitingEntries[0]?.reason ? ` · ${awaitingEntries[0].reason}` : ''}
          </GovStatusText>
          {awaitingEntries.length > 1 && (
            <GovStatusText title={awaitingEntries.map((e) => `${e.submissionId}: ${e.reason}`).join('\n')}>
              {t('agent.u6.awaitingMore', { count: awaitingEntries.length - 1 })}
            </GovStatusText>
          )}
        </GovStatusBar>
      )}
      {!statusDismissed && latestStatusId && (
        <GovStatusBar
          role="status"
          className={`${GOV_BLOCK_CLASS} ${GOV_BLOCK_CLASS}--governance-status`}
          data-testid="u6-governance-status"
          data-gov-block="governance-status">
          <ShieldCheck size={14} strokeWidth={2} color={GOV_VISUAL.accent} />
          <GovStatusText title={statusText ?? undefined}>
            {t('agent.u6.governanceStatus')}: {statusText}
          </GovStatusText>
          <DismissButton
            type="button"
            onClick={() => setDismissedStatus(latestStatusId)}
            title={t('agent.u6.dismiss')}
            aria-label={t('agent.u6.dismiss')}>
            ×
          </DismissButton>
        </GovStatusBar>
      )}
    </>
  )
}

const DismissButton = styled.button`
  margin-left: auto;
  flex-shrink: 0;
  width: 18px;
  height: 18px;
  border: none;
  background: transparent;
  color: var(--color-text-3);
  font-size: 14px;
  line-height: 18px;
  cursor: pointer;
  border-radius: 4px;

  &:hover {
    background: var(--color-list-item-hover);
  }
`

export default U6SignalPresenter
