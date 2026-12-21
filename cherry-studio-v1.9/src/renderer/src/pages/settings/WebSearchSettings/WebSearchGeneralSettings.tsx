import { useTheme } from '@renderer/context/ThemeProvider'
import { Info } from 'lucide-react'
import type { CSSProperties, FC } from 'react'
import { useTranslation } from 'react-i18next'
import { useNavigate } from 'react-router'

import { SettingContainer } from '..'
import BasicSettings from './BasicSettings'
import BlacklistSettings from './BlacklistSettings'
import CompressionSettings from './CompressionSettings'

const hintBoxStyle: CSSProperties = {
  marginBottom: 16,
  padding: '12px 14px',
  borderRadius: 8,
  border: '0.5px solid var(--color-border)',
  background: 'var(--color-background)',
  display: 'flex',
  flexDirection: 'column',
  gap: 6
}

const hintHeaderStyle: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  gap: 6,
  color: 'var(--color-text-1)',
  fontSize: 14,
  fontWeight: 600
}

const hintTextStyle: CSSProperties = {
  color: 'var(--color-text-2)',
  fontSize: 12,
  lineHeight: 1.6
}

const jumpButtonStyle: CSSProperties = {
  alignSelf: 'flex-start',
  marginTop: 2,
  padding: '5px 12px',
  borderRadius: 6,
  border: '0.5px solid var(--color-border)',
  background: 'var(--color-background-soft)',
  color: 'var(--color-text-1)',
  fontSize: 13,
  cursor: 'pointer'
}

const EurekaSearchHint: FC = () => {
  const { t } = useTranslation()
  const navigate = useNavigate()

  return (
    <div data-websearch-eureka-search-hint="true" role="note" style={hintBoxStyle}>
      <div style={hintHeaderStyle}>
        <Info size={16} color="var(--color-primary, #1677ff)" />
        <span>{t('settings.tool.websearch.eurekaHintTitle')}</span>
      </div>
      <div style={hintTextStyle}>{t('settings.tool.websearch.eurekaHintBody')}</div>
      <div style={hintTextStyle}>{t('settings.tool.websearch.eurekaHintFallback')}</div>
      <button
        type="button"
        data-websearch-eureka-search-jump="true"
        style={jumpButtonStyle}
        onClick={() => navigate('/settings/eureka', { state: { focusSection: 'eureka-search' } })}>
        {t('settings.tool.websearch.eurekaHintJump')}
      </button>
    </div>
  )
}

const WebSearchGeneralSettings: FC = () => {
  const { theme } = useTheme()

  return (
    <SettingContainer theme={theme}>
      <EurekaSearchHint />
      <BasicSettings />
      <CompressionSettings />
      <BlacklistSettings />
    </SettingContainer>
  )
}

export default WebSearchGeneralSettings
