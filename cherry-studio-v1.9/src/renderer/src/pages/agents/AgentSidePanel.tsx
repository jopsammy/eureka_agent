/**
 * 工作区会话栏（f30 B6 D5b 改写；r2 §2.3 会话栏呈现设计；U7/U8）。
 *
 * 原「智能体 | 会话」双 tab 退役（V5c「A 全切」页内 tab 移除面）→
 * **AgentRow**（活跃 agent 身份行）+ **Sessions** 会话列表。
 *
 * 多 agent 管理面（切换/新建/设置/删除 + 快捷「＋」）为 cherry v1.9.13 原生残留，
 * eureka 只需要唯一 eureka agent（AgentService 启动/engage 时 find-or-create），
 * 按「cherry 残留则删干净」移除；AgentRow 仅保留 f30 身份展示（星 + agent 名）。
 * 其余既有出口保留：聊天页顶栏 agent 名点击 → AgentSettingsPopup（AgentContent 不动）；
 * 空态建 agent（AgentEmpty 不动）；`/agents` 路由、AgentPage、AgentModal、AgentSettingsPopup 均保留。
 *
 * 挂载契约不变：AgentPage（左模式页面左栏）与 AgentSidePanelDrawer（顶栏模式抽屉）。
 * sessionsOnRight（topicPosition='right' 遗留路径）：仅渲染 AgentRow（兜底）。
 *
 * 机判锚：data-agent-side-panel（根）/ data-agent-row。
 */
import { useAgents } from '@renderer/hooks/agents/useAgents'
import { useRuntime } from '@renderer/hooks/useRuntime'
import { useNavbarPosition, useSettings } from '@renderer/hooks/useSettings'
import { AgentLabel } from '@renderer/pages/settings/AgentSettings/shared'
import { cn } from '@renderer/utils'
import type { FC } from 'react'
import { useMemo } from 'react'
import { useTranslation } from 'react-i18next'

import Sessions from './components/Sessions'

interface AgentSidePanelProps {
  onSelectItem?: () => void
}

const AgentSidePanel = ({ onSelectItem }: AgentSidePanelProps) => {
  const { t } = useTranslation()
  const { chat } = useRuntime()
  const { activeAgentId } = chat
  const { isLeftNavbar, isTopNavbar } = useNavbarPosition()
  const { topicPosition } = useSettings()

  const sessionsOnRight = topicPosition === 'right'

  return (
    <div
      data-agent-side-panel
      className="flex flex-col overflow-hidden"
      style={{
        width: 'var(--assistants-width)',
        height: '100%',
        borderRight: isLeftNavbar ? '0.5px solid var(--color-border)' : 'none',
        backgroundColor: isLeftNavbar ? 'var(--color-background)' : undefined
      }}>
      {/* f30 B6 D5b：身份行头部（sessionsOnRight 遗留路径亦只渲此行；cherry 多 agent 管理面已移除） */}
      <AgentRow isTopNavbar={isTopNavbar} />

      {!sessionsOnRight && (
        <div className="flex flex-1 flex-col overflow-hidden">
          {activeAgentId ? (
            <Sessions agentId={activeAgentId} onSelectItem={onSelectItem} />
          ) : (
            <div className="flex flex-1 items-center justify-center p-5 text-(--color-text-secondary) text-[13px]">
              {t('chat.alerts.select_agent')}
            </div>
          )}
        </div>
      )}
    </div>
  )
}

const AgentRow: FC<{ isTopNavbar: boolean }> = ({ isTopNavbar }) => {
  const { t } = useTranslation()
  const { agents, isLoading, error } = useAgents()
  const { chat } = useRuntime()
  const { activeAgentId } = chat

  const activeAgent = useMemo(() => {
    if (!agents || agents.length === 0) return undefined
    return agents.find((a) => a.id === activeAgentId) ?? agents[0]
  }, [agents, activeAgentId])

  if (isLoading) {
    return (
      <div className="mx-3 border-(--color-border) border-b px-1 py-2 text-center text-(--color-text-secondary) text-[12px]">
        {t('common.loading')}
      </div>
    )
  }
  if (error) {
    return (
      <div className="mx-3 border-(--color-border) border-b px-1 py-2 text-center text-(--color-error) text-[12px]">
        {error.message}
      </div>
    )
  }
  if (!activeAgent) {
    return null
  }

  return (
    <div
      data-agent-row
      className={cn('mx-3 flex items-center gap-1 border-(--color-border) border-b py-1.5', isTopNavbar && 'pt-0.5')}
      style={{ WebkitAppRegion: 'no-drag' } as React.CSSProperties}>
      <div className="flex h-7.5 min-w-0 flex-1 items-center gap-1 rounded-(--list-item-border-radius) px-1 text-left">
        <span className="flex min-w-0 flex-1 items-center truncate text-[13px] text-(--color-text)">
          <AgentLabel agent={activeAgent} />
        </span>
      </div>
    </div>
  )
}

export default AgentSidePanel
