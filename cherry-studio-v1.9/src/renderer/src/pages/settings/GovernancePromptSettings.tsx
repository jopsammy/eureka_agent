/**
 * GovernancePromptSettings（2026-12-14 · WP-D）
 *
 * 三族治理提示词（Geass / Homura / GN-004）深度设置覆盖面板（独立于自定义代理页，不挂主菜单）。
 * - 仅编辑「当前活动会话工程仓」的 `.eureka/agents/<Family>/prompt.md` 副本；
 * - 不写 eureka_agent 默认模板源，不影响其它工程仓；
 * - 支持单族/全部还原为最新默认；显示与默认一致性；无活动会话工程仓时提示并禁用。
 *
 * 机判锚：data-eureka-governance-prompt-*（overlay/root/family/path/textarea/save/reset/reset-all/
 * refresh/close/differs/status/no-root）。
 */
import type { CSSProperties, FC } from 'react'
import { useCallback, useEffect, useMemo, useState } from 'react'

import { useActiveSession } from '@renderer/hooks/agents/useActiveSession'

import {
  describeGovernancePromptConsistency,
  getGovernancePromptIpc,
  GOVERNANCE_PROMPT_FAMILIES,
  pickGovernancePromptEntry,
  resolveGovernancePromptRoot,
  runGovernancePromptRead,
  runGovernancePromptReset,
  runGovernancePromptWrite,
  shortGovernancePromptHash,
  type GovernancePromptFamily,
  type GovernancePromptIpc,
  type GovernancePromptResetTarget,
  type GovernancePromptSnapshotView
} from './governancePromptCore'

export interface GovernancePromptSettingsProps {
  open: boolean
  onClose: () => void
  /** 测试/特殊场景可注入 IPC；缺省读 window.api.eurekaGovernancePrompt */
  ipc?: GovernancePromptIpc | null
}

type Phase = 'idle' | 'loading' | 'loaded' | 'saving' | 'saved' | 'resetting' | 'reset' | 'error'

const overlayStyle: CSSProperties = {
  position: 'fixed',
  inset: 0,
  background: 'rgba(0, 0, 0, 0.45)',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  zIndex: 1200
}

const panelStyle: CSSProperties = {
  width: 'min(980px, 94vw)',
  height: 'min(720px, 88vh)',
  background: 'var(--color-background)',
  color: 'var(--color-text-1)',
  borderRadius: 10,
  border: '0.5px solid var(--color-border)',
  display: 'flex',
  flexDirection: 'column',
  overflow: 'hidden'
}

const headerStyle: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'space-between',
  padding: '12px 16px',
  borderBottom: '0.5px solid var(--color-border)'
}

const bodyStyle: CSSProperties = { display: 'flex', flex: 1, minHeight: 0 }

const sidebarStyle: CSSProperties = {
  width: 170,
  borderRight: '0.5px solid var(--color-border)',
  padding: 10,
  display: 'flex',
  flexDirection: 'column',
  gap: 6,
  overflowY: 'auto'
}

const mainStyle: CSSProperties = {
  flex: 1,
  minWidth: 0,
  padding: 16,
  display: 'flex',
  flexDirection: 'column',
  gap: 8,
  overflowY: 'auto'
}

const rowStyle: CSSProperties = { display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap', fontSize: 13 }
const hintStyle: CSSProperties = { color: 'var(--color-text-2)', fontSize: 12, lineHeight: 1.5 }
const errorStyle: CSSProperties = { color: 'var(--color-error, #d03050)', fontSize: 12, lineHeight: 1.5 }
const buttonStyle: CSSProperties = {
  padding: '5px 12px',
  borderRadius: 6,
  border: '0.5px solid var(--color-border)',
  background: 'var(--color-background-soft)',
  color: 'var(--color-text-1)',
  fontSize: 13,
  cursor: 'pointer'
}
const disabledButtonStyle: CSSProperties = { ...buttonStyle, opacity: 0.5, cursor: 'not-allowed' }
const textareaStyle: CSSProperties = {
  width: '100%',
  flex: 1,
  minHeight: 260,
  boxSizing: 'border-box',
  padding: '8px 10px',
  borderRadius: 6,
  border: '0.5px solid var(--color-border)',
  background: 'var(--color-background)',
  color: 'var(--color-text-1)',
  fontSize: 13,
  fontFamily: 'monospace',
  resize: 'vertical'
}

const GovernancePromptSettings: FC<GovernancePromptSettingsProps> = ({ open, onClose, ipc }) => {
  const activeSession = useActiveSession()
  const root = resolveGovernancePromptRoot(activeSession.session ?? null)
  const resolvedIpc = useMemo<GovernancePromptIpc | null>(
    () => (ipc === undefined ? getGovernancePromptIpc() : ipc),
    [ipc]
  )

  const [family, setFamily] = useState<GovernancePromptFamily>('Geass')
  const [snapshot, setSnapshot] = useState<GovernancePromptSnapshotView | null>(null)
  const [draft, setDraft] = useState('')
  const [dirty, setDirty] = useState(false)
  const [phase, setPhase] = useState<Phase>('idle')
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(
    async (targetRoot: string | null): Promise<void> => {
      if (!targetRoot) {
        setSnapshot(null)
        setDraft('')
        setDirty(false)
        setError(null)
        setPhase('idle')
        return
      }
      if (!resolvedIpc) {
        setSnapshot(null)
        setError('治理提示词 IPC 不可用（preload 未暴露 eurekaGovernancePrompt）')
        setPhase('error')
        return
      }
      setPhase('loading')
      setError(null)
      const outcome = await runGovernancePromptRead(resolvedIpc, targetRoot)
      if (outcome.status === 'ok') {
        setSnapshot(outcome.value)
        setPhase('loaded')
      } else {
        setSnapshot(null)
        setError(outcome.error)
        setPhase('error')
      }
    },
    [resolvedIpc]
  )

  useEffect(() => {
    if (!open) return
    void load(root)
  }, [open, root, load])

  useEffect(() => {
    if (!snapshot) return
    const entry = pickGovernancePromptEntry(snapshot, family)
    setDraft(entry?.content ?? '')
    setDirty(false)
  }, [snapshot, family])

  const busy = phase === 'loading' || phase === 'saving' || phase === 'resetting'
  const entry = pickGovernancePromptEntry(snapshot, family)
  const consistency = describeGovernancePromptConsistency(entry)

  const handleSelectFamily = (next: GovernancePromptFamily): void => {
    setFamily(next)
    setError(null)
    setPhase(snapshot ? 'loaded' : 'idle')
  }

  const handleSave = useCallback(async (): Promise<void> => {
    if (!root || !resolvedIpc || busy) return
    setPhase('saving')
    setError(null)
    const outcome = await runGovernancePromptWrite(resolvedIpc, root, family, draft)
    if (outcome.status === 'error') {
      setError(outcome.error)
      setPhase('error')
      return
    }
    const reload = await runGovernancePromptRead(resolvedIpc, root)
    if (reload.status === 'ok') {
      setSnapshot(reload.value)
      setPhase('saved')
    } else {
      setError(reload.error)
      setPhase('error')
    }
  }, [root, resolvedIpc, busy, family, draft])

  const handleReset = useCallback(
    async (target: GovernancePromptResetTarget): Promise<void> => {
      if (!root || !resolvedIpc || busy) return
      setPhase('resetting')
      setError(null)
      const outcome = await runGovernancePromptReset(resolvedIpc, root, target)
      if (outcome.status === 'error') {
        setError(outcome.error)
        setPhase('error')
        return
      }
      setSnapshot({ root: outcome.value.root, families: outcome.value.families })
      setPhase('reset')
    },
    [root, resolvedIpc, busy]
  )

  if (!open) return null

  const disabled = !root || busy
  const phaseText = (() => {
    if (!root) return '未选工程仓：请先进入带工程仓的活动会话'
    if (phase === 'loading') return '加载中…'
    if (phase === 'saving') return '保存中…'
    if (phase === 'saved') return '已保存到当前工程仓副本'
    if (phase === 'resetting') return '还原中…'
    if (phase === 'reset') return '已还原为最新默认'
    if (phase === 'error') return error ?? '操作失败'
    if (phase === 'loaded') return '已加载当前工程仓副本'
    return '就绪'
  })()

  return (
    <div
      data-eureka-governance-prompt-overlay="true"
      style={overlayStyle}
      onClick={(event) => {
        if (event.target === event.currentTarget) onClose()
      }}>
      <div
        data-eureka-governance-prompt-panel="true"
        role="dialog"
        aria-modal="true"
        aria-label="治理提示词（三族）"
        style={panelStyle}>
        <div style={headerStyle}>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
            <strong style={{ fontSize: 15 }}>治理提示词（三族 · 深度设置）</strong>
            <span style={hintStyle}>仅编辑当前活动会话工程仓的副本；默认源只读，不影响其它工程仓</span>
          </div>
          <button
            type="button"
            data-eureka-governance-prompt-close="true"
            style={buttonStyle}
            onClick={onClose}>
            关闭
          </button>
        </div>

        {!root ? (
          <div
            data-eureka-governance-prompt-no-root="true"
            style={{ padding: '8px 16px', ...hintStyle, borderBottom: '0.5px solid var(--color-border)' }}>
            未选工程仓：当前没有带工程仓的活动会话，无法读取/保存/还原治理提示词。
          </div>
        ) : null}

        <div style={bodyStyle}>
          <div style={sidebarStyle}>
            {GOVERNANCE_PROMPT_FAMILIES.map((item) => {
              const itemEntry = pickGovernancePromptEntry(snapshot, item)
              const active = item === family
              return (
                <button
                  key={item}
                  type="button"
                  data-eureka-governance-prompt-family={item}
                  data-active={String(active)}
                  data-differs={itemEntry ? String(itemEntry.differs) : ''}
                  disabled={!root}
                  onClick={() => handleSelectFamily(item)}
                  style={{
                    ...(disabled || !root ? disabledButtonStyle : buttonStyle),
                    textAlign: 'left',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    fontWeight: active ? 600 : 400,
                    borderColor: active ? 'var(--color-primary, #4f8cff)' : 'var(--color-border)'
                  }}>
                  <span>{item}</span>
                  {itemEntry?.differs ? (
                    <span style={{ fontSize: 10, color: 'var(--color-warning, #c98b1a)' }}>已改</span>
                  ) : null}
                </button>
              )
            })}
          </div>

          <div style={mainStyle}>
            <div style={rowStyle}>
              <span style={{ fontWeight: 600 }}>当前工程仓：</span>
              <span
                data-eureka-governance-prompt-root={root ?? ''}
                style={{ ...hintStyle, fontFamily: 'monospace', wordBreak: 'break-all' }}>
                {root ?? '未选工程仓'}
              </span>
            </div>

            <div style={rowStyle}>
              <span style={{ fontWeight: 600 }}>{family} 副本：</span>
              <span
                data-eureka-governance-prompt-path={entry?.path ?? ''}
                style={{ ...hintStyle, fontFamily: 'monospace', wordBreak: 'break-all' }}>
                {entry?.path ?? '（未加载）'}
              </span>
            </div>

            <div style={rowStyle}>
              <span
                data-eureka-governance-prompt-differs={entry ? String(entry.differs) : ''}
                style={{ fontSize: 12, color: consistency.differs ? 'var(--color-warning, #c98b1a)' : 'var(--color-text-2)' }}>
                {consistency.label}
              </span>
              {entry ? (
                <span style={hintStyle}>
                  当前 {shortGovernancePromptHash(entry.hash)} / 默认 {shortGovernancePromptHash(entry.defaultHash)}
                </span>
              ) : null}
              {dirty ? <span style={hintStyle}>（有未保存修改）</span> : null}
            </div>

            <textarea
              data-eureka-governance-prompt-textarea="true"
              aria-label={`${family} 提示词`}
              spellCheck={false}
              disabled={disabled}
              value={draft}
              onChange={(event) => {
                setDraft(event.target.value)
                setDirty(true)
                if (phase === 'saved' || phase === 'reset' || phase === 'error') {
                  setPhase(snapshot ? 'loaded' : 'idle')
                  setError(null)
                }
              }}
              style={{
                ...textareaStyle,
                opacity: disabled ? 0.6 : 1
              }}
            />

            <div style={rowStyle}>
              <button
                type="button"
                data-eureka-governance-prompt-save="true"
                disabled={disabled}
                style={disabled ? disabledButtonStyle : buttonStyle}
                onClick={() => void handleSave()}>
                保存到当前工程仓
              </button>
              <button
                type="button"
                data-eureka-governance-prompt-reset="true"
                disabled={disabled}
                style={disabled ? disabledButtonStyle : buttonStyle}
                onClick={() => void handleReset(family)}>
                还原当前族默认
              </button>
              <button
                type="button"
                data-eureka-governance-prompt-reset-all="true"
                disabled={disabled}
                style={disabled ? disabledButtonStyle : buttonStyle}
                onClick={() => void handleReset('all')}>
                全部还原默认
              </button>
              <button
                type="button"
                data-eureka-governance-prompt-refresh="true"
                disabled={!root || busy}
                style={!root || busy ? disabledButtonStyle : buttonStyle}
                onClick={() => void load(root)}>
                刷新
              </button>
            </div>

            <div
              data-eureka-governance-prompt-status={phase}
              data-eureka-governance-prompt-error={error ?? ''}
              style={error ? errorStyle : hintStyle}>
              {phaseText}
            </div>
            {entry ? (
              <div style={hintStyle} data-eureka-governance-prompt-default-path={entry.defaultPath}>
                默认源模板（只读）：{entry.defaultPath}
              </div>
            ) : null}
          </div>
        </div>
      </div>
    </div>
  )
}

export default GovernancePromptSettings
