/**
 * f45 P10 · 清单行（只读展示 + 编辑入口）。
 */
import type { CSSProperties, FC } from 'react'
import { useTranslation } from 'react-i18next'

import { messages } from './messages'
import type { CustomAgent } from './types'

interface AgentRowProps {
  agent: CustomAgent
  onEdit: (agent: CustomAgent) => void
}

const rowStyle: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'space-between',
  gap: 12,
  padding: '10px 12px',
  borderRadius: 6,
  border: '0.5px solid var(--color-border)',
  background: 'var(--color-background-soft)'
}

const idStyle: CSSProperties = { fontSize: 13, fontWeight: 600, color: 'var(--color-text-1)' }
const descriptionStyle: CSSProperties = { fontSize: 12, color: 'var(--color-text-2)', marginTop: 2 }
const metaStyle: CSSProperties = { display: 'flex', alignItems: 'center', gap: 8, marginTop: 6 }
const badgeStyle: CSSProperties = {
  fontSize: 11,
  padding: '1px 6px',
  borderRadius: 4,
  border: '0.5px solid var(--color-border)',
  color: 'var(--color-text-2)'
}
const lockBadgeStyle: CSSProperties = { ...badgeStyle, color: 'var(--color-primary, var(--color-text-2))' }
const buttonStyle: CSSProperties = {
  padding: '4px 10px',
  borderRadius: 6,
  border: '0.5px solid var(--color-border)',
  background: 'var(--color-background)',
  color: 'var(--color-text-1)',
  fontSize: 12,
  cursor: 'pointer'
}

const AgentRow: FC<AgentRowProps> = ({ agent, onEdit }) => {
  const { t } = useTranslation()
  const modeLabel = t(`settings.eureka.agents.modes.${agent.mode}`, {
    defaultValue: messages.modes[agent.mode]
  })

  return (
    <div data-f45-agent-row={agent.id} data-testid="agent-row" data-agent-id={agent.id} style={rowStyle}>
      <div style={{ minWidth: 0 }}>
        <div data-f45-agent-id={agent.id} data-testid="agent-id" style={idStyle}>
          {agent.id}
        </div>
        <div data-f45-agent-description={agent.description} style={descriptionStyle}>
          {agent.description ||
            t('settings.eureka.agents.emptyDescription', { defaultValue: messages.emptyDescription })}
        </div>
        <div style={metaStyle}>
          <span data-f45-agent-mode={agent.mode} style={badgeStyle}>
            {modeLabel}
          </span>
          {agent.lock_model ? (
            <span data-f45-agent-lock="on" style={lockBadgeStyle}>
              {agent.model || '—'}
              {agent.variant ? ` / ${agent.variant}` : ''}
            </span>
          ) : null}
          {agent.restrict_tools ? (
            <span data-f45-agent-tools={agent.allowed_tools.join(',')} style={badgeStyle}>
              {agent.allowed_tools.length} tools
            </span>
          ) : null}
        </div>
      </div>
      <button
        type="button"
        data-f45-action="edit"
        data-f45-agent-edit={agent.id}
        data-testid="agent-edit"
        style={buttonStyle}
        onClick={() => onEdit(agent)}>
        {t('settings.eureka.agents.actions.edit', { defaultValue: messages.actions.edit })}
      </button>
    </div>
  )
}

export default AgentRow
