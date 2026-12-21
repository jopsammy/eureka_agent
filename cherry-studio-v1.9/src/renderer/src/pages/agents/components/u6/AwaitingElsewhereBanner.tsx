/**
 * 前会话阻塞显式标记横幅（S4.5 T10：B6 重喂 UX，裁决点 2 已裁定 2026-08-31）。
 *
 * 变更文档：.trae/documents/20260902_模块0_重喂UX显式标记.md。
 *
 * 语义（spec §四 A 场② 案②-3）：阻塞中会话【允许】另开会话（不禁止不排队），
 * 但当前视图须显式标记「前会话仍在阻塞」——F-P 根因链（阻塞不可见 → 用户重喂 →
 * 落新会话 → F-Q 双父诱因）的 UX 侧收口。
 *
 * 数据流：awaitingHuman 桶折叠（enter 登记 / clear 移除，复用 foldAwaitingEntries
 * 单一来源）→ 按 sessionId 分组 → 减去 governanceStatus 桶已终态会话（终态词表与
 * 主进程 EurekaAgentService timing 口径一致）→ 减去当前会话自身。
 *
 * 消散条件（任务定义：原会话终态到达）：
 * - awaiting clear（裁决到达/超时/失败，U6 resolve 链）折叠移除，该会话清空即消散；
 * - governance_status 终态（PY 终态时点附发，防御兜底）整组移除；
 * - 用户切回原会话：currentSessionId 过滤使标记立即不再显示（当前视图即该会话，
 *   T8 awaiting 常驻条接管呈现）。
 */
import { useAppSelector } from '@renderer/store'
import { useMemo } from 'react'
import { useTranslation } from 'react-i18next'
import styled from 'styled-components'

// f14 SB6 / E47：标记去重——前会话阻塞横幅用 Hourglass（区别于「等待人类裁决」条的 Clock，
// 五条琥珀件两两满足「颜色/标记/标题 ≥2 项不同」）。
import { Hourglass } from 'lucide-react'
import { GOV_BLOCK_CLASS, GOV_VISUAL, GOVERNANCE_TERMINAL_STATUSES } from '@ide-panel/governance'
import type { U6Signal } from '@shared/agents/types'
import { foldAwaitingEntries } from './U6SignalPresenter'

// R-02（T14 Batch 2，2026-09-02）：终态词表已提取共享常量（五枚举权威，
// unknown 不进终态枚举；主进程 E17 门控谓词同源），本组件私有词表删除改共享
// 引用（值不变，零行为差异）。T14.5：词表迁出至模块8（'@ide-panel/governance'）。

/** 「阻塞中会话集合」条目：一个仍在 awaiting 的非当前会话。 */
export interface AwaitingElsewhereSession {
  sessionId: string
  count: number
  reason: string
}

/** 阻塞中会话集合选择器（纯函数）：他 session 的 awaiting 折叠分组，
 *  扣除已终态会话与当前会话自身。 */
export function selectAwaitingElsewhereSessions(
  awaitingHuman: string[],
  bySignalId: Record<string, U6Signal>,
  governanceStatus: string[],
  currentSessionId: string | null
): AwaitingElsewhereSession[] {
  // 终态会话集合：governance_status 桶中已到终态的 session（防御兜底——
  // awaiting clear 帧丢失时凭终态信号移除标记）
  const terminalSessions = new Set<string>()
  for (const signalId of governanceStatus) {
    const signal = bySignalId[signalId]
    if (!signal) continue
    const status = (signal.payload as { status?: unknown } | undefined)?.status
    if (typeof status === 'string' && GOVERNANCE_TERMINAL_STATUSES.has(status)) {
      terminalSessions.add(signal.session_id)
    }
  }
  const grouped = new Map<string, { count: number; reason: string }>()
  for (const entry of foldAwaitingEntries(awaitingHuman, bySignalId)) {
    if (!entry.sessionId || entry.sessionId === currentSessionId) continue
    if (terminalSessions.has(entry.sessionId)) continue
    const existing = grouped.get(entry.sessionId)
    if (existing) {
      existing.count += 1
    } else {
      grouped.set(entry.sessionId, { count: 1, reason: entry.reason })
    }
  }
  return Array.from(grouped.entries()).map(([sessionId, { count, reason }]) => ({
    sessionId,
    count,
    reason
  }))
}

/**
 * 前会话阻塞横幅。挂载于 AgentChat 顶部（会话页顶部横幅形态，任务定义「形态勘察后
 * 定：会话页顶部横幅优先」）；集合为空时零占位。
 */
export function AwaitingElsewhereBanner({ currentSessionId }: { currentSessionId: string | null }) {
  const { t } = useTranslation()
  const awaitingHuman = useAppSelector((state) => state.u6Signal.awaitingHuman)
  const bySignalId = useAppSelector((state) => state.u6Signal.bySignalId)
  const governanceStatus = useAppSelector((state) => state.u6Signal.governanceStatus)

  const sessions = useMemo(
    () => selectAwaitingElsewhereSessions(awaitingHuman, bySignalId, governanceStatus, currentSessionId),
    [awaitingHuman, bySignalId, governanceStatus, currentSessionId]
  )

  if (sessions.length === 0) return null
  const totalCount = sessions.reduce((sum, s) => sum + s.count, 0)

  return (
    <Banner
      role="alert"
      className={`${GOV_BLOCK_CLASS} ${GOV_BLOCK_CLASS}--awaiting-banner`}
      data-testid="u6-awaiting-elsewhere"
      data-gov-block="awaiting-banner">
      <Hourglass size={14} strokeWidth={2} color={GOV_VISUAL.accent} />
      <BannerText>
        {t('agent.u6.awaitingElsewhere', { count: totalCount })}
        {sessions[0]?.reason ? ` · ${sessions[0].reason}` : ''}
      </BannerText>
      {sessions.length > 1 && (
        <BannerText title={sessions.map((s) => `${s.sessionId}: ${s.reason}`).join('\n')}>
          {t('agent.u6.awaitingMore', { count: sessions.length - 1 })}
        </BannerText>
      )}
    </Banner>
  )
}

/** 横幅形态：T15 治理琥珀金色系唯一源 GOV_VISUAL（治理域「常驻条=后台治理活动」心智）。 */
const Banner = styled.div`
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 4px 12px 0;
  padding: 6px 12px;
  border-radius: 8px;
  background: ${GOV_VISUAL.bg};
  border: 1px solid ${GOV_VISUAL.border};
  flex-shrink: 0;
`

const BannerText = styled.span`
  font-size: 12px;
  color: var(--color-text-2);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
`

export default AwaitingElsewhereBanner
