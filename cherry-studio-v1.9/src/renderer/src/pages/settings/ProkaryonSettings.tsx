import { useTheme } from '@renderer/context/ThemeProvider'
import type { CSSProperties, FC } from 'react'
import { useCallback, useMemo, useState } from 'react'
import { useTranslation } from 'react-i18next'

import { SettingContainer, SettingDescription, SettingDivider, SettingGroup, SettingTitle } from '.'

export const PROKARYON_PORT_STORAGE_KEY = 'eureka.prokaryon.modulePort'
export const PROKARYON_DEFAULT_PORT = 23336
export const PROKARYON_SHARED_API_PORT = 23333

const readStoredPort = (): string => {
  try {
    return window.localStorage.getItem(PROKARYON_PORT_STORAGE_KEY) ?? String(PROKARYON_DEFAULT_PORT)
  } catch {
    return String(PROKARYON_DEFAULT_PORT)
  }
}

const persistPort = (port: number): void => {
  try {
    window.localStorage.setItem(PROKARYON_PORT_STORAGE_KEY, String(port))
  } catch {
    return
  }
}

const parsePort = (value: string): number | null => {
  const trimmed = value.trim()
  if (!/^\d+$/.test(trimmed)) {
    return null
  }
  const port = Number(trimmed)
  if (!Number.isInteger(port) || port < 1 || port > 65535) {
    return null
  }
  return port
}

const rowStyle: CSSProperties = {
  display: 'flex',
  flexDirection: 'row',
  flexWrap: 'wrap',
  alignItems: 'center',
  gap: 8,
  marginTop: 10
}

const inputStyle: CSSProperties = {
  width: 120,
  padding: '6px 8px',
  borderRadius: 6,
  border: '0.5px solid var(--color-border)',
  background: 'var(--color-background)',
  color: 'var(--color-text-1)'
}

const buttonStyle: CSSProperties = {
  padding: '6px 12px',
  borderRadius: 6,
  border: '0.5px solid var(--color-border)',
  background: 'var(--color-background-soft)',
  color: 'var(--color-text-1)',
  cursor: 'pointer'
}

const hintStyle: CSSProperties = {
  marginTop: 8,
  fontSize: 12,
  color: 'var(--color-text-3)'
}

const errorStyle: CSSProperties = {
  marginTop: 8,
  fontSize: 12,
  color: 'var(--color-error)'
}

const iframeGroupStyle: CSSProperties = {
  padding: 0,
  overflow: 'hidden',
  flex: 1,
  minHeight: 320,
  display: 'flex',
  background: 'transparent',
  border: 'none',
  borderRadius: 0,
  marginBottom: 0
}

const iframeStyle: CSSProperties = {
  display: 'block',
  width: '100%',
  height: '100%',
  minHeight: 320,
  border: 'none',
  background: 'transparent'
}

const ProkaryonSettings: FC = () => {
  const { theme } = useTheme()
  const { t } = useTranslation()
  const [portInput, setPortInput] = useState<string>(() => readStoredPort())
  const [appliedPort, setAppliedPort] = useState<number | null>(() => parsePort(readStoredPort()))
  const [error, setError] = useState<string>('')
  const [reloadKey, setReloadKey] = useState<number>(0)

  const baseUrl = useMemo(
    () => (appliedPort === null ? '' : `http://127.0.0.1:${appliedPort}/ui/settings`),
    [appliedPort]
  )
  const iframeTheme = theme === 'dark' ? 'dark' : 'light'
  const iframeUrl = useMemo(
    () => (baseUrl === '' ? '' : `${baseUrl}?embed=1&theme=${iframeTheme}`),
    [baseUrl, iframeTheme]
  )

  const apply = useCallback(() => {
    const port = parsePort(portInput)
    if (port === null) {
      setError(t('settings.prokaryon.invalid_port'))
      return
    }
    if (port === PROKARYON_SHARED_API_PORT) {
      setError(t('settings.prokaryon.blocked_port'))
      return
    }
    setError('')
    persistPort(port)
    setAppliedPort(port)
    setReloadKey((value) => value + 1)
  }, [portInput, t])

  const reload = useCallback(() => {
    if (appliedPort === null) {
      apply()
      return
    }
    setReloadKey((value) => value + 1)
  }, [appliedPort, apply])

  const openExternal = useCallback(() => {
    if (!baseUrl) {
      return
    }
    window.open(baseUrl, '_blank', 'noopener,noreferrer')
  }, [baseUrl])

  return (
    <SettingContainer theme={theme} data-f701-cherry-mount="true">
      <SettingTitle>{t('settings.prokaryon.title')}</SettingTitle>
      <SettingDescription>{t('settings.prokaryon.description')}</SettingDescription>
      <SettingDivider />
      <SettingGroup theme={theme}>
        <SettingTitle>{t('settings.prokaryon.connection')}</SettingTitle>
        <label htmlFor="f701-module-port" style={{ fontSize: 14, fontWeight: 600 }}>
          {t('settings.prokaryon.port')}
        </label>
        <div style={rowStyle}>
          <input
            id="f701-module-port"
            data-f701-port-input="true"
            inputMode="numeric"
            style={inputStyle}
            value={portInput}
            onChange={(event) => setPortInput(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Enter') {
                apply()
              }
            }}
          />
          <button type="button" data-f701-apply="true" style={buttonStyle} onClick={apply}>
            {t('settings.prokaryon.apply')}
          </button>
          <button type="button" data-f701-reload="true" style={buttonStyle} onClick={reload}>
            {t('settings.prokaryon.reload')}
          </button>
          <button
            type="button"
            data-f701-open-external="true"
            style={buttonStyle}
            disabled={!iframeUrl}
            onClick={openExternal}>
            {t('settings.prokaryon.open_external')}
          </button>
        </div>
        <div style={hintStyle} data-f701-port-hint="true">
          {t('settings.prokaryon.port_hint')}
        </div>
        {error ? (
          <div role="alert" style={errorStyle} data-f701-port-error="true">
            {error}
          </div>
        ) : null}
      </SettingGroup>
      {iframeUrl ? (
        <SettingGroup theme={theme} style={iframeGroupStyle} data-f701-iframe-group="true">
          <iframe
            key={reloadKey}
            data-f701-iframe="true"
            data-f701-iframe-src={iframeUrl}
            title={t('settings.prokaryon.title')}
            src={iframeUrl}
            style={iframeStyle}
          />
        </SettingGroup>
      ) : (
        <SettingGroup theme={theme}>
          <div style={hintStyle} data-f701-empty="true">
            {t('settings.prokaryon.empty')}
          </div>
        </SettingGroup>
      )}
    </SettingContainer>
  )
}

export default ProkaryonSettings
