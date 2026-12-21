/**
 * f45 P10 · 清单容器（空态 + 逐行）。
 */
import type { CSSProperties, FC } from 'react'
import { useTranslation } from 'react-i18next'

import AgentRow from './AgentRow'
import { messages } from './messages'
import type { CustomAgent } from './types'

interface AgentListProps {
  agents: CustomAgent[]
  onEdit: (agent: CustomAgent) => void
}

const listStyle: CSSProperties = { display: 'flex', flexDirection: 'column', gap: 8, marginTop: 12 }
const emptyStyle: CSSProperties = {
  marginTop: 12,
  padding: '20px 12px',
  textAlign: 'center',
  fontSize: 13,
  color: 'var(--color-text-3)',
  border: '0.5px dashed var(--color-border)',
  borderRadius: 6
}

const AgentList: FC<AgentListProps> = ({ agents, onEdit }) => {
  const { t } = useTranslation()

  if (agents.length === 0) {
    return (
      <div data-f45-agent-empty="true" data-testid="agents-empty" style={emptyStyle}>
        {t('settings.eureka.agents.empty', { defaultValue: messages.empty })}
      </div>
    )
  }

  return (
    <div data-f45-agent-list="true" data-testid="agents-list" style={listStyle}>
      {agents.map((agent) => (
        <AgentRow key={agent.id} agent={agent} onEdit={onEdit} />
      ))}
    </div>
  )
}

export default AgentList
