/**
 * IDE 面板状态条（S4.5 T14 Batch 3 升级 · E8/E9/E17 真锁态）。
 *
 * 变更文档：.trae/documents/20260902_模块0_C1工作台面板落地.md §2.3 +
 * 20260903_模块0_T14Batch3渲染层落地.md + 20261007_模块8_锁定徽标入标题行.md +
 * 20261008_模块8_时间线下线与diff认知重造.md（M3-B：承接 F7 §七 降级可见性）。
 *
 * F21 R9-3（2026-10-07 人类裁决）：锁定/可编辑灯牌（原 E17 真锁态呈现）移入
 * 面板头部标题右侧内联（IdeGateBadge——语义/测试锚不变），本组件不再承载锁态；
 * 状态条收敛为**治理信号条**——仅在治理状态、awaiting 提醒或 watcher 降级帧
 * 在场时渲染（无信号 → 整行不渲染）。
 *
 * M3-B（2026-10-08 人类裁决「时间线阉掉」）：F7 §七 watcher 降级可见性由本状态条
 * 承接（原 IdeTraceTimeline 呈现面退役）——消费 idePanelStore.watcherHealth 的
 * **最新帧**（当前态语义；历史帧保留于 store，WATCHER_HEALTH_MAX=100）。条目复用
 * 琥珀治理视觉 + gov-block/governance-push 语义标记，人类必须能读出「watcher 子进程
 * 不可用 / 自动恢复中 / 已恢复」（F7 §七 文案语义不变）。
 *
 * 职责（E8：面板是又一消费者而非新链路——呈现态透传，不复制账本）：
 * - 治理状态：消费 u6Signal.governanceStatus 桶最新一条；
 * - awaiting_human 提醒：**O-3 统一导出**——GN-004 O-3 裁定 foldAwaitingCount
 *   本地副本删除，直接消费 U6SignalPresenter.foldAwaitingEntries（单一折叠源）。
 * 禁止事项：不新建第二治理账本（u6Signal store 为唯一数据源）。
 */
import type { TFunction } from 'i18next'
import { AlertTriangle } from 'lucide-react'
import { useMemo } from 'react'
import { useTranslation } from 'react-i18next'
import { styled } from 'styled-components'

import { getIdePanelHostDeps } from './deps'
import { GOV_BLOCK_CLASS, GOV_VISUAL } from './governance'
import { idePanelStore, useIdePanelStore } from './idePanelStore'
import type { IdePanelWatcherHealthFrame } from './types'

/**
 * 降级条目文案（F7 §七：人类必须明确读出「watcher 子进程不可用 / 自动恢复中 / 已恢复」）。
 * defaultValue 承载中文兜底（i18n 资源缺失亦不静默）；cherry zh-cn.json 已落同义键
 * （M3-B 自 IdeTraceTimeline 原文迁移，语义逐字不变）。
 */
function watcherHealthText(frame: IdePanelWatcherHealthFrame, t: TFunction): string {
  if (frame.kind === 'recovered') return t('agent.idePanel.watcherRecovered', { defaultValue: 'watcher 已恢复' })
  if (frame.state === 'QUIESCED') {
    return t('agent.idePanel.watcherQuiesced', { defaultValue: 'watcher 子进程不可用（已熔断，等待人工恢复）' })
  }
  if (frame.state === 'BACKOFF') {
    return t('agent.idePanel.watcherRecovering', { defaultValue: 'watcher 子进程不可用，自动恢复中' })
  }
  const base = t('agent.idePanel.watcherUnavailable', { defaultValue: 'watcher 子进程不可用' })
  return frame.detail ? `${base}（${frame.detail}）` : base
}

export function IdeStatusBar() {
  const { t } = useTranslation()
  // 宿主注入（T14.5 解耦裁决）：u6Signal 三桶订阅 + O-3 单一折叠源均由 cherry 挂点提供
  const { useU6SignalBuckets, foldAwaitingEntries } = getIdePanelHostDeps()
  const { bySignalId, governanceStatus, awaitingHuman } = useU6SignalBuckets()
  // M3-B：watcher 降级帧（F7 §七）——治理信号条第三在场判据
  const { watcherHealth } = useIdePanelStore()
  const latestHealth = watcherHealth.length > 0 ? watcherHealth[watcherHealth.length - 1] : null

  // O-3：统一消费 U6SignalPresenter.foldAwaitingEntries（本地 foldAwaitingCount 双源退役）
  const awaiting = useMemo(() => foldAwaitingEntries(awaitingHuman, bySignalId), [awaitingHuman, bySignalId])

  const latestGovernance = useMemo(() => {
    const lastId = governanceStatus[governanceStatus.length - 1]
    if (!lastId) return null
    const signal = bySignalId[lastId]
    if (!signal) return null
    const payload = signal.payload as { status?: unknown; detail?: unknown } | undefined
    if (!payload) return null
    return {
      status: typeof payload.status === 'string' ? payload.status : '',
      detail: typeof payload.detail === 'string' ? payload.detail : ''
    }
  }, [governanceStatus, bySignalId])

  // R9-3/M3-B：治理信号条按需在场——锁态已移头部（IdeGateBadge），无治理状态且无
  // awaiting 且无 watcher 降级帧时整行不渲染（hooks 已全量调用完毕，早退不违 hooks 规则）。
  if (!latestGovernance && awaiting.length === 0 && !latestHealth) return null

  return (
    <StatusBarContainer
      className={`${GOV_BLOCK_CLASS} ${GOV_BLOCK_CLASS}--ide-status-bar`}
      data-testid="ide-panel-status-bar"
      data-gov-block="ide-status-bar">
      {latestGovernance && (
        <GovernanceItem data-testid="ide-panel-governance-status" data-status={latestGovernance.status}>
          <span className="label">{t('agent.idePanel.governance')}</span>
          <span className="value">{latestGovernance.status || '—'}</span>
        </GovernanceItem>
      )}
      {awaiting.length > 0 && (
        <AwaitingItem
          data-testid="ide-panel-awaiting-human"
          data-count={awaiting.length}
          onClick={() => idePanelStore.setOpen(true)}>
          <span className="label">{t('agent.idePanel.awaitingHuman', { count: awaiting.length })}</span>
          {awaiting[0]?.reason && <span className="reason">{awaiting[0].reason}</span>}
        </AwaitingItem>
      )}
      {/* M3-B：F7 §七 降级可见性（最新帧=当前态；gov-block--governance-push 区隔语义
          与时间线时代一致——不与治理状态/awaiting 条目混同）。 */}
      {latestHealth && (
        <WatcherHealthItem
          className={`${GOV_BLOCK_CLASS} ${GOV_BLOCK_CLASS}--governance-push`}
          data-gov-block="governance-push"
          data-testid="ide-panel-watcher-health"
          data-state={latestHealth.state}
          data-kind={latestHealth.kind}
          title={latestHealth.detail ?? ''}>
          <AlertTriangle size={12} />
          <span className="value">{watcherHealthText(latestHealth, t)}</span>
        </WatcherHealthItem>
      )}
    </StatusBarContainer>
  )
}

/**
 * 状态条容器（T15 治理视觉语言：治理域一级常驻面——左侧 accent 条 +
 * 琥珀金 tint 底 + 治理描边下缘，与工作区面板中性背景形成色域区隔；
 * 色值唯一源 = governance.ts GOV_VISUAL，机械化断言语义标记 data-gov-block）。
 * R9-3：条随内容在场（无治理内容 → null），「常驻」语义收敛为「有治理信号即在场」。
 */
const StatusBarContainer = styled.div`
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  padding: 5px 10px;
  border-bottom: 0.5px solid ${GOV_VISUAL.border};
  border-left: 3px solid ${GOV_VISUAL.accent};
  background: ${GOV_VISUAL.bg};
  font-size: 12px;
  color: var(--color-text-2);
  flex-shrink: 0;
`

const GovernanceItem = styled.span`
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 1px 8px;
  border-radius: 10px;
  background: rgba(24, 144, 255, 0.08);

  .value {
    color: var(--color-primary);
    font-weight: 500;
  }
`

const AwaitingItem = styled.span`
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 1px 8px;
  border-radius: 10px;
  background: rgba(217, 119, 6, 0.1);
  cursor: pointer;

  .label {
    color: #d97706;
    font-weight: 500;
  }

  .reason {
    max-width: 180px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
`

/** M3-B：watcher 降级条目（琥珀金系——GOV_VISUAL accent 唯一源；长 detail ellipsis）。 */
const WatcherHealthItem = styled.span`
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 1px 8px;
  border-radius: 10px;
  background: rgba(212, 160, 23, 0.12);
  color: ${GOV_VISUAL.accent};

  .value {
    max-width: 320px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
`
