/**
 * f45 P10 · 自定义代理设置页（GUI `/settings/agents`）。
 *
 * 真实数据层：`window.api.eurekaAgents.*`（P12）→ 桥 → 核 AgentRegistry（J2 唯一写者）。
 * 列表摘要无 prompt；打开编辑时先 `get(id)` 拉全文，避免保存时用摘要覆盖 prompt。
 * 失败 fail-loud：列表/目录/保存/删除失败均可见，不假成功（J5）。
 *
 * 写面：仅 `pages/settings/CustomAgentsSettings/**`（+ SettingsPage 接线区段 + i18n）。
 */
import type { CSSProperties, FC } from 'react'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'

import { SettingContainer, SettingDescription, SettingDivider, SettingGroup, SettingTitle } from '..'
import AgentEditorDrawer from './AgentEditorDrawer'
import AgentList from './AgentList'
import {
  recordToCustomAgent,
  useCustomAgentCatalog,
  useCustomAgents,
  useDeleteCustomAgent,
  useUpsertCustomAgent
} from './hooks'
import { messages } from './messages'
import type { CustomAgent, EurekaAgentRecord } from './types'

const newButtonStyle: CSSProperties = {
  padding: '4px 12px',
  borderRadius: 6,
  border: '0.5px solid var(--color-border)',
  background: 'var(--color-background-soft)',
  color: 'var(--color-text-1)',
  fontSize: 13,
  cursor: 'pointer'
}
const noticeStyle: CSSProperties = {
  marginTop: 8,
  padding: '6px 8px',
  borderRadius: 6,
  fontSize: 12,
  border: '0.5px solid var(--color-error, #ff4d4f)',
  background: 'rgba(255, 77, 79, 0.08)',
  color: 'var(--color-error, #ff4d4f)'
}

const errText = (error: unknown): string => (error instanceof Error ? error.message : String(error))

const CustomAgentsSettings: FC = () => {
  const { t } = useTranslation()
  const { agents, errors: scanErrors, loading, error: loadError } = useCustomAgents()
  const catalog = useCustomAgentCatalog()
  const upsertAgent = useUpsertCustomAgent()
  const deleteAgent = useDeleteCustomAgent()

  const [drawerOpen, setDrawerOpen] = useState(false)
  const [editing, setEditing] = useState<CustomAgent | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)

  const openNew = (): void => {
    setEditing(null)
    setActionError(null)
    setDrawerOpen(true)
  }

  const openEdit = async (agent: CustomAgent): Promise<void> => {
    setActionError(null)
    try {
      const res = await window.api.eurekaAgents.get(agent.id)
      if (res?.success && res.data) {
        // F1：仅拿到全文才打开抽屉，避免用列表摘要（prompt=''）覆盖原 md。
        setEditing(recordToCustomAgent(res.data as EurekaAgentRecord))
        setDrawerOpen(true)
        return
      }
      setActionError(res?.error?.message ?? messages.loadFailed)
    } catch (e) {
      setActionError(errText(e))
    }
  }

  const closeDrawer = (): void => {
    setDrawerOpen(false)
    setEditing(null)
  }

  const handleSave = async (agent: CustomAgent): Promise<void> => {
    const trimmedId = agent.id.trim()
    if (!trimmedId) {
      // F5：空 id 本地报错，不发 create/update IPC。
      setActionError(t('settings.eureka.agents.idRequired', { defaultValue: messages.idRequired }))
      return
    }
    const isNew = editing === null
    setActionError(null)
    try {
      const res = await upsertAgent({ ...agent, id: trimmedId }, isNew)
      if (res?.success) {
        closeDrawer()
      } else {
        setActionError(res?.error?.message ?? messages.saveFailed)
      }
    } catch (e) {
      setActionError(errText(e))
    }
  }

  const handleDelete = async (id: string): Promise<boolean> => {
    setActionError(null)
    try {
      const res = await deleteAgent(id)
      if (res?.success) return true
      setActionError(res?.error?.message ?? messages.deleteFailed)
      return false
    } catch (e) {
      setActionError(errText(e))
      return false
    }
  }

  const visibleError = actionError ?? loadError

  return (
    <SettingContainer>
      <SettingGroup data-f45-agents-page="true" data-testid="settings-agents">
        <SettingTitle>
          <span>{t('settings.eureka.agents.title', { defaultValue: messages.title })}</span>
          <button type="button" data-f45-action="new" data-testid="agents-new-button" style={newButtonStyle} onClick={openNew}>
            {t('settings.eureka.agents.actions.new', { defaultValue: messages.actions.new })}
          </button>
        </SettingTitle>
        <SettingDivider />
        <SettingDescription>
          {t('settings.eureka.agents.description', { defaultValue: messages.description })}
        </SettingDescription>

        {visibleError ? (
          <div data-f45-agents-error="true" style={noticeStyle}>
            {visibleError}
          </div>
        ) : null}

        {catalog.error ? (
          <div data-f45-catalog-error="true" style={noticeStyle}>
            {catalog.error}
          </div>
        ) : null}

        {catalog.catalogError ? (
          <div data-f45-provider-catalog-error="true" style={noticeStyle}>
            {catalog.catalogError}
          </div>
        ) : null}

        {scanErrors.length > 0 ? (
          <div data-f45-scan-errors="true" style={noticeStyle}>
            <div>
              {t('settings.eureka.agents.scanErrorsTitle', { defaultValue: messages.scanErrorsTitle })}
            </div>
            {scanErrors.map((item) => (
              <div key={`${item.file}:${item.field}`} data-f45-scan-error={item.id} style={{ marginTop: 4 }}>
                {item.id} · {item.code}
                {item.field ? ` (${item.field})` : ''} — {item.message}
              </div>
            ))}
          </div>
        ) : null}

        {loading ? (
          <div data-f45-agents-loading="true" style={{ marginTop: 12, fontSize: 13, color: 'var(--color-text-3)' }}>
            {t('settings.eureka.agents.loading', { defaultValue: messages.loading })}
          </div>
        ) : (
          <AgentList agents={agents} onEdit={(agent) => void openEdit(agent)} />
        )}
      </SettingGroup>

      {drawerOpen ? (
        <AgentEditorDrawer
          open
          agent={editing}
          catalog={catalog}
          error={actionError}
          onClose={closeDrawer}
          onSave={handleSave}
          onDelete={handleDelete}
        />
      ) : null}
    </SettingContainer>
  )
}

export default CustomAgentsSettings
