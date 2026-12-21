/**
 * f45 P10 · 编辑抽屉（Identity / Prompt / Mode / ModelLock / ToolRestriction / DeleteConfirm）。
 *
 * 受控表单 + 真实目录：model 来自 provider store（catalog.modelOptions），工具来自核
 * `GET /api/agent/tools`（catalog.toolOptions），variant 固定白名单。保存/删除为异步，
 * 失败经 `error` 展示、不假成功；连接与持久化由页面 hooks 负责（J2 唯一写者）。
 */
import type { ChangeEvent, CSSProperties, FC } from 'react'
import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'

import { buildVariantOptionsForModel } from './hooks'
import { messages } from './messages'
import {
  type AgentCatalog,
  createEmptyCustomAgent,
  type CustomAgent,
  type CustomAgentMode,
  MODE_OPTIONS
} from './types'

interface AgentEditorDrawerProps {
  open: boolean
  agent: CustomAgent | null
  catalog: AgentCatalog
  error?: string | null
  onClose: () => void
  onSave: (agent: CustomAgent) => Promise<void>
  onDelete: (id: string) => Promise<boolean>
}

const overlayStyle: CSSProperties = {
  position: 'fixed',
  inset: 0,
  background: 'rgba(0, 0, 0, 0.35)',
  display: 'flex',
  justifyContent: 'flex-end',
  zIndex: 1000
}

const panelStyle: CSSProperties = {
  width: 460,
  maxWidth: '92vw',
  height: '100%',
  overflowY: 'auto',
  background: 'var(--color-background)',
  borderLeft: '0.5px solid var(--color-border)',
  padding: 18,
  boxSizing: 'border-box',
  display: 'flex',
  flexDirection: 'column',
  gap: 14
}

const headerStyle: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'space-between',
  gap: 8
}
const panelTitleStyle: CSSProperties = { fontSize: 15, fontWeight: 700, color: 'var(--color-text-1)' }
const sectionStyle: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  gap: 8,
  padding: '12px 0',
  borderTop: '0.5px solid var(--color-border)'
}
const sectionTitleStyle: CSSProperties = { fontSize: 13, fontWeight: 600, color: 'var(--color-text-1)' }
const fieldStyle: CSSProperties = { display: 'flex', flexDirection: 'column', gap: 4 }
const inlineFieldStyle: CSSProperties = { display: 'flex', alignItems: 'center', gap: 8 }
const labelStyle: CSSProperties = { fontSize: 12, color: 'var(--color-text-2)' }
const inputStyle: CSSProperties = {
  width: '100%',
  boxSizing: 'border-box',
  padding: '6px 8px',
  borderRadius: 6,
  border: '0.5px solid var(--color-border)',
  background: 'var(--color-background-soft)',
  color: 'var(--color-text-1)',
  fontSize: 13
}
const hintStyle: CSSProperties = { fontSize: 11, color: 'var(--color-text-3)', lineHeight: 1.5 }
const errorStyle: CSSProperties = {
  fontSize: 12,
  padding: '6px 8px',
  borderRadius: 6,
  border: '0.5px solid var(--color-error, #ff4d4f)',
  background: 'rgba(255, 77, 79, 0.08)',
  color: 'var(--color-error, #ff4d4f)'
}
const warnStyle: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'space-between',
  gap: 8,
  fontSize: 12,
  padding: '6px 8px',
  borderRadius: 6,
  border: '0.5px solid var(--color-warning, #faad14)',
  background: 'rgba(250, 173, 20, 0.1)',
  color: 'var(--color-warning, #ad6800)'
}
const footerStyle: CSSProperties = { display: 'flex', justifyContent: 'flex-end', gap: 8, marginTop: 'auto' }
const buttonStyle: CSSProperties = {
  padding: '5px 12px',
  borderRadius: 6,
  border: '0.5px solid var(--color-border)',
  background: 'var(--color-background-soft)',
  color: 'var(--color-text-1)',
  fontSize: 13,
  cursor: 'pointer'
}
const primaryButtonStyle: CSSProperties = {
  ...buttonStyle,
  background: 'var(--color-primary, #1677ff)',
  borderColor: 'var(--color-primary, #1677ff)',
  color: '#fff'
}
const dangerButtonStyle: CSSProperties = {
  ...buttonStyle,
  borderColor: 'var(--color-error, #ff4d4f)',
  color: 'var(--color-error, #ff4d4f)'
}
const deleteBoxStyle: CSSProperties = {
  marginTop: 8,
  padding: 10,
  borderRadius: 6,
  border: '0.5px solid var(--color-error, #ff4d4f)',
  background: 'rgba(255, 77, 79, 0.08)',
  display: 'flex',
  flexDirection: 'column',
  gap: 8
}

const cloneAgent = (agent: CustomAgent): CustomAgent => ({ ...agent, allowed_tools: [...agent.allowed_tools] })

const AgentEditorDrawer: FC<AgentEditorDrawerProps> = ({
  open,
  agent,
  catalog,
  error,
  onClose,
  onSave,
  onDelete
}) => {
  const { t } = useTranslation()
  const isEditing = agent !== null
  const [form, setForm] = useState<CustomAgent>(() => (agent ? cloneAgent(agent) : createEmptyCustomAgent()))
  const [deleteConfirmOpen, setDeleteConfirmOpen] = useState(false)
  const [saving, setSaving] = useState(false)
  const [deleting, setDeleting] = useState(false)
  const [localError, setLocalError] = useState<string | null>(null)

  useEffect(() => {
    if (!open) return
    setForm(agent ? cloneAgent(agent) : createEmptyCustomAgent())
    setDeleteConfirmOpen(false)
    setSaving(false)
    setDeleting(false)
    setLocalError(null)
  }, [open, agent])

  if (!open) return null

  const patch = (next: Partial<CustomAgent>): void => setForm((prev) => ({ ...prev, ...next }))

  // 档位选项按当前 model 的 provider 派生（不硬编码）；无 variants 只剩 ''（provider 默认）。
  const variantOptions = buildVariantOptionsForModel(catalog.providers, form.model)
  const variantIsValid = form.variant === '' || variantOptions.some((option) => option.value === form.variant)
  const variantIllegal = form.lock_model && form.variant !== '' && !variantIsValid
  // 非阻断提示：该 model 无可用 variant（只剩 provider 默认）；锁模型 + 空 variant 只锁 model。
  const variantUnavailable = form.lock_model && variantOptions.length <= 1
  const variantNotSelected = form.lock_model && form.variant === '' && !variantUnavailable
  const shownError = localError ?? error

  const onIdChange = (event: ChangeEvent<HTMLInputElement>): void => patch({ id: event.target.value })
  const onDescriptionChange = (event: ChangeEvent<HTMLInputElement>): void => patch({ description: event.target.value })
  const onPromptChange = (event: ChangeEvent<HTMLTextAreaElement>): void => patch({ prompt: event.target.value })
  const onModeChange = (event: ChangeEvent<HTMLSelectElement>): void =>
    patch({ mode: event.target.value as CustomAgentMode })
  const onModelChange = (event: ChangeEvent<HTMLSelectElement>): void => {
    const nextModel = event.target.value
    setForm((prev) => {
      // model 变化 → 若当前 variant 不在新 model 的派生选项内，重置为 ''（防跨 model 非法残值）。
      const nextOptions = buildVariantOptionsForModel(catalog.providers, nextModel)
      const keepVariant = prev.variant === '' || nextOptions.some((option) => option.value === prev.variant)
      return { ...prev, model: nextModel, variant: keepVariant ? prev.variant : '' }
    })
    setLocalError(null)
  }
  const onVariantChange = (event: ChangeEvent<HTMLSelectElement>): void => patch({ variant: event.target.value })

  const onToggleTool = (toolId: string, checked: boolean): void => {
    setForm((prev) => ({
      ...prev,
      allowed_tools: checked
        ? Array.from(new Set([...prev.allowed_tools, toolId]))
        : prev.allowed_tools.filter((id) => id !== toolId)
    }))
  }

  const handleSave = async (): Promise<void> => {
    // 保存前置校验：锁定模型时，非空 variant 必须在该 model 的派生选项内（不得保存非法组合）。
    if (variantIllegal) {
      setLocalError(
        t('settings.eureka.agents.hints.variantInvalidSave', { defaultValue: messages.hints.variantInvalidSave })
      )
      return
    }
    setLocalError(null)
    setSaving(true)
    try {
      await onSave({ ...form, id: form.id.trim(), allowed_tools: [...form.allowed_tools] })
    } finally {
      setSaving(false)
    }
  }

  const handleConfirmDelete = async (): Promise<void> => {
    if (!agent) return
    setDeleting(true)
    try {
      const ok = await onDelete(agent.id)
      if (ok) {
        setDeleteConfirmOpen(false)
        onClose()
      }
    } finally {
      setDeleting(false)
    }
  }

  return (
    <div data-f45-agent-drawer="open" data-testid="agent-drawer" style={overlayStyle}>
      <div
        role="dialog"
        aria-modal="true"
        aria-label={
          isEditing
            ? t('settings.eureka.agents.actions.edit', { defaultValue: messages.actions.edit })
            : t('settings.eureka.agents.actions.new', { defaultValue: messages.actions.new })
        }
        style={panelStyle}>
        <div style={headerStyle}>
          <span style={panelTitleStyle}>
            {isEditing
              ? `${t('settings.eureka.agents.actions.edit', { defaultValue: messages.actions.edit })}：${agent?.id}`
              : t('settings.eureka.agents.actions.new', { defaultValue: messages.actions.new })}
          </span>
          <button type="button" data-f45-action="close" style={buttonStyle} onClick={onClose}>
            ×
          </button>
        </div>

        {shownError ? (
          <div data-f45-drawer-error="true" style={errorStyle}>
            {shownError}
          </div>
        ) : null}

        {/* Identity */}
        <section data-f45-section="identity" style={{ ...sectionStyle, borderTop: 'none' }}>
          <span style={sectionTitleStyle}>
            {t('settings.eureka.agents.sections.identity', { defaultValue: messages.sections.identity })}
          </span>
          <div style={fieldStyle}>
            <label htmlFor="f45-agent-id" style={labelStyle}>
              {t('settings.eureka.agents.fields.id', { defaultValue: messages.fields.id })}
            </label>
            <input
              id="f45-agent-id"
              data-f45-field="id"
              data-testid="agent-id-input"
              type="text"
              spellCheck={false}
              autoComplete="off"
              value={form.id}
              onChange={onIdChange}
              disabled={isEditing}
              style={inputStyle}
            />
            <span style={hintStyle}>
              {t('settings.eureka.agents.hints.id', { defaultValue: messages.hints.id })}
            </span>
          </div>
          <div style={fieldStyle}>
            <label htmlFor="f45-agent-description" style={labelStyle}>
              {t('settings.eureka.agents.fields.description', { defaultValue: messages.fields.description })}
            </label>
            <input
              id="f45-agent-description"
              data-f45-field="description"
              data-testid="agent-desc-input"
              type="text"
              value={form.description}
              onChange={onDescriptionChange}
              style={inputStyle}
            />
          </div>
        </section>

        {/* Prompt */}
        <section data-f45-section="prompt" style={sectionStyle}>
          <span style={sectionTitleStyle}>
            {t('settings.eureka.agents.sections.prompt', { defaultValue: messages.sections.prompt })}
          </span>
          <div style={fieldStyle}>
            <label htmlFor="f45-agent-prompt" style={labelStyle}>
              {t('settings.eureka.agents.fields.prompt', { defaultValue: messages.fields.prompt })}
            </label>
            <textarea
              id="f45-agent-prompt"
              data-f45-field="prompt"
              data-testid="agent-prompt-textarea"
              rows={5}
              value={form.prompt}
              onChange={onPromptChange}
              style={{ ...inputStyle, resize: 'vertical', fontFamily: 'inherit' }}
            />
          </div>
        </section>

        {/* Mode */}
        <section data-f45-section="mode" style={sectionStyle}>
          <span style={sectionTitleStyle}>
            {t('settings.eureka.agents.sections.mode', { defaultValue: messages.sections.mode })}
          </span>
          <div style={fieldStyle}>
            <label htmlFor="f45-agent-mode" style={labelStyle}>
              {t('settings.eureka.agents.fields.mode', { defaultValue: messages.fields.mode })}
            </label>
            <select
              id="f45-agent-mode"
              data-f45-field="mode"
              data-testid="agent-mode-select"
              value={form.mode}
              onChange={onModeChange}
              style={inputStyle}>
              {MODE_OPTIONS.map((mode) => (
                <option key={mode} value={mode}>
                  {t(`settings.eureka.agents.modes.${mode}`, { defaultValue: messages.modes[mode] })}
                </option>
              ))}
            </select>
            <span data-f45-mode-note="true" style={hintStyle}>
              {t('settings.eureka.agents.hints.modeAllNote', { defaultValue: messages.hints.modeAllNote })}
            </span>
          </div>
        </section>

        {/* ModelLock */}
        <section data-f45-section="model-lock" style={sectionStyle}>
          <span style={sectionTitleStyle}>
            {t('settings.eureka.agents.sections.modelLock', { defaultValue: messages.sections.modelLock })}
          </span>
          <label style={inlineFieldStyle}>
            <input
              type="checkbox"
              data-f45-field="lock_model"
              checked={form.lock_model}
              onChange={(event) => patch({ lock_model: event.target.checked })}
            />
            <span style={labelStyle}>
              {t('settings.eureka.agents.fields.lockModel', { defaultValue: messages.fields.lockModel })}
            </span>
          </label>
          <div style={fieldStyle}>
            <label htmlFor="f45-agent-model" style={labelStyle}>
              {t('settings.eureka.agents.fields.model', { defaultValue: messages.fields.model })}
            </label>
            <select
              id="f45-agent-model"
              data-f45-field="model"
              data-testid="agent-model-select"
              value={form.model}
              onChange={onModelChange}
              disabled={!form.lock_model}
              style={inputStyle}>
              <option value="">
                {t('settings.eureka.agents.fields.modelPlaceholder', {
                  defaultValue: messages.fields.modelPlaceholder
                })}
              </option>
              {catalog.modelOptions.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
            {catalog.modelOptions.length === 0 ? (
              <span data-f45-model-empty="true" style={hintStyle}>
                {t('settings.eureka.agents.hints.toolsEmpty', { defaultValue: messages.hints.toolsEmpty })}
              </span>
            ) : null}
          </div>
          <div style={fieldStyle}>
            <label htmlFor="f45-agent-variant" style={labelStyle}>
              {t('settings.eureka.agents.fields.variant', { defaultValue: messages.fields.variant })}
            </label>
            <select
              id="f45-agent-variant"
              data-f45-field="variant"
              data-testid="agent-variant-select"
              value={form.variant}
              onChange={onVariantChange}
              disabled={!form.lock_model}
              style={inputStyle}>
              {variantOptions.map((option) => (
                <option key={option.value || 'default'} value={option.value}>
                  {option.value === ''
                    ? t('settings.eureka.agents.fields.variantDefault', {
                        defaultValue: messages.fields.variantDefault
                      })
                    : option.label}
                </option>
              ))}
            </select>
            {variantIllegal ? (
              <div data-f45-variant-invalid="true" style={warnStyle}>
                <span data-f45-variant-invalid-text="true">
                  {t('settings.eureka.agents.hints.variantInvalid', { defaultValue: messages.hints.variantInvalid })}
                </span>
                <button
                  type="button"
                  data-f45-action="variant-fix-default"
                  data-testid="agent-variant-fix-default"
                  style={buttonStyle}
                  onClick={() => {
                    patch({ variant: '' })
                    setLocalError(null)
                  }}>
                  {t('settings.eureka.agents.actions.fixToDefault', { defaultValue: messages.actions.fixToDefault })}
                </button>
              </div>
            ) : null}
            {variantUnavailable ? (
              <span data-f45-variant-unavailable-hint="true" style={hintStyle}>
                {t('settings.eureka.agents.hints.variantUnavailable', {
                  defaultValue: messages.hints.variantUnavailable
                })}
              </span>
            ) : null}
            {variantNotSelected ? (
              <span data-f45-variant-notselected-hint="true" style={hintStyle}>
                {t('settings.eureka.agents.hints.variantNotSelected', {
                  defaultValue: messages.hints.variantNotSelected
                })}
              </span>
            ) : null}
          </div>
          {!form.lock_model ? (
            <span style={hintStyle}>
              {t('settings.eureka.agents.hints.lockOff', { defaultValue: messages.hints.lockOff })}
            </span>
          ) : null}
        </section>

        {/* ToolRestriction */}
        <section data-f45-section="tool-restriction" style={sectionStyle}>
          <span style={sectionTitleStyle}>
            {t('settings.eureka.agents.sections.toolRestriction', {
              defaultValue: messages.sections.toolRestriction
            })}
          </span>
          <label style={inlineFieldStyle}>
            <input
              type="checkbox"
              data-f45-field="restrict_tools"
              data-testid="agent-restrict-tools"
              checked={form.restrict_tools}
              onChange={(event) => patch({ restrict_tools: event.target.checked })}
            />
            <span style={labelStyle}>
              {t('settings.eureka.agents.fields.restrictTools', { defaultValue: messages.fields.restrictTools })}
            </span>
          </label>
          {form.restrict_tools ? (
            <div data-f45-tools-multiselect="open" data-testid="agent-tools-multiselect" style={{ ...fieldStyle, gap: 6 }}>
              <span style={labelStyle}>
                {t('settings.eureka.agents.fields.allowedTools', { defaultValue: messages.fields.allowedTools })}
              </span>
              {catalog.error ? (
                <span data-f45-tools-error="true" style={errorStyle}>
                  {catalog.error}
                </span>
              ) : catalog.toolOptions.length === 0 ? (
                <span data-f45-tools-empty="true" style={hintStyle}>
                  {t('settings.eureka.agents.hints.toolsEmpty', { defaultValue: messages.hints.toolsEmpty })}
                </span>
              ) : null}
              {catalog.toolOptions.map((tool) => (
                <label key={tool.value} style={inlineFieldStyle}>
                  <input
                    type="checkbox"
                    data-f45-tool-option={tool.value}
                    data-testid={`agent-tool-option-${tool.value}`}
                    checked={form.allowed_tools.includes(tool.value)}
                    onChange={(event) => onToggleTool(tool.value, event.target.checked)}
                  />
                  <span style={labelStyle}>{tool.label}</span>
                </label>
              ))}
            </div>
          ) : (
            <span style={hintStyle}>
              {t('settings.eureka.agents.hints.toolsOff', { defaultValue: messages.hints.toolsOff })}
            </span>
          )}
        </section>

        {/* DeleteConfirm（仅编辑已存在 agent） */}
        {isEditing ? (
          <section data-f45-section="delete" style={sectionStyle}>
            <span style={sectionTitleStyle}>
              {t('settings.eureka.agents.sections.delete', { defaultValue: messages.sections.delete })}
            </span>
            <div>
              <button
                type="button"
                data-f45-action="delete-open"
                data-testid="agent-delete"
                style={dangerButtonStyle}
                onClick={() => setDeleteConfirmOpen(true)}>
                {t('settings.eureka.agents.actions.delete', { defaultValue: messages.actions.delete })}
              </button>
            </div>
            {deleteConfirmOpen ? (
              <div
                role="alertdialog"
                aria-label={t('settings.eureka.agents.deleteConfirm.title', {
                  defaultValue: messages.deleteConfirm.title
                })}
                data-f45-delete-confirm="open"
                style={deleteBoxStyle}>
                <span style={{ ...labelStyle, color: 'var(--color-text-1)' }}>
                  {t('settings.eureka.agents.deleteConfirm.title', { defaultValue: messages.deleteConfirm.title })}
                </span>
                <span style={hintStyle}>
                  {t('settings.eureka.agents.deleteConfirm.body', { defaultValue: messages.deleteConfirm.body })}
                </span>
                <div style={{ display: 'flex', gap: 8 }}>
                  <button
                    type="button"
                    data-f45-action="delete-cancel"
                    style={buttonStyle}
                    disabled={deleting}
                    onClick={() => setDeleteConfirmOpen(false)}>
                    {t('settings.eureka.agents.deleteConfirm.cancel', {
                      defaultValue: messages.deleteConfirm.cancel
                    })}
                  </button>
                  <button
                    type="button"
                    data-f45-action="delete-confirm"
                    data-testid="agent-delete-confirm"
                    style={dangerButtonStyle}
                    disabled={deleting}
                    onClick={() => void handleConfirmDelete()}>
                    {t('settings.eureka.agents.deleteConfirm.confirm', {
                      defaultValue: messages.deleteConfirm.confirm
                    })}
                  </button>
                </div>
              </div>
            ) : null}
          </section>
        ) : null}

        <div style={footerStyle}>
          <button type="button" data-f45-action="cancel" data-testid="agent-cancel" style={buttonStyle} onClick={onClose}>
            {t('settings.eureka.agents.actions.cancel', { defaultValue: messages.actions.cancel })}
          </button>
          <button
            type="button"
            data-f45-action="save"
            data-testid="agent-save"
            style={primaryButtonStyle}
            disabled={saving}
            onClick={() => void handleSave()}>
            {saving
              ? t('settings.eureka.agents.actions.saving', { defaultValue: messages.actions.saving })
              : t('settings.eureka.agents.actions.save', { defaultValue: messages.actions.save })}
          </button>
        </div>
      </div>
    </div>
  )
}

export default AgentEditorDrawer
