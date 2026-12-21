/**
 * CouncilPromptSettings —— 「指挥·议会」档议会提示词编辑面板（AE-6）。
 *
 * 能力：
 * - 读取桥 `/api/governance/council-prompt`（effective/default/override/is_default）并展示；
 * - textarea 编辑 → 保存（PUT，经主进程 IPC 带机器令牌）；
 * - 还原/初始化（reset，删除覆盖回退默认；二次确认后执行）。
 *
 * 边界：只经主进程 IPC 读写桥端点（渲染层不直连核/桥、不持有令牌）；不改既有探测/迁移/开关区段。
 * 机判锚：data-eureka-council-prompt-root / -textarea / -save / -reset / -status / -is-default /
 *          -effective / -default / -override / -reset-confirm。
 *
 * 变更档：.trae/documents/20261208_模块7_指挥议会档与议会提示词.md §3.4 / 附录 B（AE-6）。
 */
import type { CSSProperties, FC } from 'react'
import { useCallback, useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'

/** 议会提示词快照（渲染层投影，与 preload `eurekaCouncilPrompt` 返回结构一致）。 */
export interface EurekaCouncilPromptSnapshot {
  effective: string
  default: string
  override: string
  is_default: boolean
}

/** 议会提示词 IPC 面（`window.api.eurekaCouncilPrompt`）。 */
export interface CouncilPromptIpc {
  get(): Promise<EurekaCouncilPromptSnapshot>
  put(text: string): Promise<EurekaCouncilPromptSnapshot>
  reset(): Promise<EurekaCouncilPromptSnapshot>
}

export type CouncilPromptOutcome =
  | { status: 'ok'; snapshot: EurekaCouncilPromptSnapshot }
  | { status: 'error'; error: string }

const toErrorMessage = (cause: unknown, fallback: string): string =>
  cause instanceof Error && cause.message ? cause.message : fallback

/** 可编辑文本：覆盖非空则覆盖，否则 effective（= 默认）。纯函数，供单测。 */
export function resolveCouncilPromptEditableText(
  snapshot: EurekaCouncilPromptSnapshot | null
): string {
  if (!snapshot) return ''
  return snapshot.override.trim() !== '' ? snapshot.override : snapshot.effective
}

export async function runCouncilPromptLoad(ipc: CouncilPromptIpc): Promise<CouncilPromptOutcome> {
  try {
    return { status: 'ok', snapshot: await ipc.get() }
  } catch (cause) {
    return { status: 'error', error: toErrorMessage(cause, 'council prompt load failed') }
  }
}

export async function runCouncilPromptSave(
  ipc: CouncilPromptIpc,
  text: string
): Promise<CouncilPromptOutcome> {
  try {
    return { status: 'ok', snapshot: await ipc.put(text) }
  } catch (cause) {
    return { status: 'error', error: toErrorMessage(cause, 'council prompt save failed') }
  }
}

export async function runCouncilPromptReset(ipc: CouncilPromptIpc): Promise<CouncilPromptOutcome> {
  try {
    return { status: 'ok', snapshot: await ipc.reset() }
  } catch (cause) {
    return { status: 'error', error: toErrorMessage(cause, 'council prompt reset failed') }
  }
}

/** 取 preload 暴露的 IPC 面；缺失 → null（调用方失败关闭）。 */
function getCouncilPromptIpc(): CouncilPromptIpc | null {
  if (typeof window === 'undefined') return null
  const api = (window as unknown as { api?: { eurekaCouncilPrompt?: CouncilPromptIpc } }).api
  const ns = api?.eurekaCouncilPrompt
  if (!ns || typeof ns.get !== 'function' || typeof ns.put !== 'function' || typeof ns.reset !== 'function') {
    return null
  }
  return ns
}

type Phase = 'loading' | 'idle' | 'saving' | 'resetting' | 'saved' | 'resetDone' | 'error'

const wrapStyle: CSSProperties = { display: 'flex', flexDirection: 'column', gap: 8, fontSize: 13 }
const hintStyle: CSSProperties = { color: 'var(--color-text-2)', fontSize: 12, lineHeight: 1.5 }
const textareaStyle: CSSProperties = {
  width: '100%',
  minHeight: 180,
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
const rowStyle: CSSProperties = { display: 'flex', alignItems: 'center', gap: 8, marginTop: 8, fontSize: 13 }
const buttonStyle: CSSProperties = {
  padding: '5px 12px',
  borderRadius: 6,
  border: '0.5px solid var(--color-border)',
  background: 'var(--color-background-soft)',
  color: 'var(--color-text-1)',
  fontSize: 13,
  cursor: 'pointer'
}
const preStyle: CSSProperties = {
  margin: 0,
  padding: '6px 8px',
  borderRadius: 6,
  background: 'rgba(127, 127, 127, 0.08)',
  color: 'var(--color-text-2)',
  fontSize: 12,
  whiteSpace: 'pre-wrap',
  wordBreak: 'break-word'
}

const CouncilPromptSettings: FC = () => {
  const { t } = useTranslation()
  const [snapshot, setSnapshot] = useState<EurekaCouncilPromptSnapshot | null>(null)
  const [text, setText] = useState('')
  const [phase, setPhase] = useState<Phase>('loading')
  const [error, setError] = useState<string | null>(null)
  const [confirmReset, setConfirmReset] = useState(false)

  const applySnapshot = useCallback((next: EurekaCouncilPromptSnapshot): void => {
    setSnapshot(next)
    setText(resolveCouncilPromptEditableText(next))
  }, [])

  const load = useCallback(async (): Promise<void> => {
    const ipc = getCouncilPromptIpc()
    if (!ipc) {
      setPhase('error')
      setError(t('settings.eureka.council.unavailable'))
      return
    }
    setPhase('loading')
    setError(null)
    const outcome = await runCouncilPromptLoad(ipc)
    if (outcome.status === 'ok') {
      applySnapshot(outcome.snapshot)
      setPhase('idle')
    } else {
      setPhase('error')
      setError(outcome.error)
    }
  }, [applySnapshot, t])

  useEffect(() => {
    void load()
  }, [load])

  const handleSave = useCallback(async (): Promise<void> => {
    const ipc = getCouncilPromptIpc()
    if (!ipc) {
      setPhase('error')
      setError(t('settings.eureka.council.unavailable'))
      return
    }
    setPhase('saving')
    setError(null)
    const outcome = await runCouncilPromptSave(ipc, text)
    if (outcome.status === 'ok') {
      applySnapshot(outcome.snapshot)
      setPhase('saved')
    } else {
      setPhase('error')
      setError(outcome.error)
    }
  }, [applySnapshot, t, text])

  const handleReset = useCallback(async (): Promise<void> => {
    const ipc = getCouncilPromptIpc()
    if (!ipc) {
      setPhase('error')
      setError(t('settings.eureka.council.unavailable'))
      return
    }
    setPhase('resetting')
    setError(null)
    setConfirmReset(false)
    const outcome = await runCouncilPromptReset(ipc)
    if (outcome.status === 'ok') {
      applySnapshot(outcome.snapshot)
      setPhase('resetDone')
    } else {
      setPhase('error')
      setError(outcome.error)
    }
  }, [applySnapshot, t])

  const statusText = (() => {
    if (phase === 'loading') return t('settings.eureka.council.loading')
    if (phase === 'saving') return t('settings.eureka.council.saving')
    if (phase === 'saved') return t('settings.eureka.council.saved')
    if (phase === 'resetDone') return t('settings.eureka.council.resetDone')
    if (phase === 'error') {
      return error ?? t('settings.eureka.council.loadFailed')
    }
    return ''
  })()

  const busy = phase === 'loading' || phase === 'saving' || phase === 'resetting'

  return (
    <div data-eureka-council-prompt-root="true" style={wrapStyle}>
      <div style={{ fontSize: 14, fontWeight: 'bold', color: 'var(--color-text-1)' }}>
        {t('settings.eureka.council.title')}
      </div>
      <div style={hintStyle}>{t('settings.eureka.council.description')}</div>

      <textarea
        data-eureka-council-prompt-textarea="true"
        spellCheck={false}
        value={text}
        disabled={busy}
        onChange={(event) => setText(event.target.value)}
        style={textareaStyle}
      />

      <div
        data-eureka-council-prompt-is-default={snapshot ? String(snapshot.is_default) : ''}
        data-eureka-council-prompt-effective={snapshot ? snapshot.effective : ''}
        style={hintStyle}>
        {snapshot
          ? snapshot.is_default
            ? t('settings.eureka.council.isDefault')
            : t('settings.eureka.council.hasOverride')
          : ''}
      </div>

      <details data-eureka-council-prompt-default-details="true">
        <summary style={{ cursor: 'pointer', color: 'var(--color-text-2)' }}>
          {t('settings.eureka.council.default')}
        </summary>
        <pre data-eureka-council-prompt-default={snapshot ? snapshot.default : ''} style={preStyle}>
          {snapshot ? snapshot.default : ''}
        </pre>
      </details>

      <details data-eureka-council-prompt-override-details="true">
        <summary style={{ cursor: 'pointer', color: 'var(--color-text-2)' }}>
          {t('settings.eureka.council.override')}
        </summary>
        <pre data-eureka-council-prompt-override={snapshot ? snapshot.override : ''} style={preStyle}>
          {snapshot && snapshot.override.trim() !== '' ? snapshot.override : '—'}
        </pre>
      </details>

      <div style={{ ...rowStyle, gap: 12 }}>
        <button
          type="button"
          data-eureka-council-prompt-save="true"
          style={buttonStyle}
          disabled={busy}
          onClick={() => void handleSave()}>
          {phase === 'saving' ? t('settings.eureka.council.saving') : t('settings.eureka.council.save')}
        </button>
        <button
          type="button"
          data-eureka-council-prompt-reset="true"
          style={buttonStyle}
          disabled={busy}
          onClick={() => setConfirmReset((value) => !value)}>
          {t('settings.eureka.council.reset')}
        </button>
      </div>

      {confirmReset ? (
        <div style={rowStyle} data-eureka-council-prompt-reset-confirm="true">
          <span style={hintStyle}>{t('settings.eureka.council.confirmReset')}</span>
          <button
            type="button"
            data-eureka-council-prompt-reset-confirm-yes="true"
            style={buttonStyle}
            disabled={busy}
            onClick={() => void handleReset()}>
            {t('settings.eureka.council.confirm')}
          </button>
          <button
            type="button"
            data-eureka-council-prompt-reset-confirm-cancel="true"
            style={buttonStyle}
            onClick={() => setConfirmReset(false)}>
            {t('settings.eureka.council.cancel')}
          </button>
        </div>
      ) : null}

      <div
        data-eureka-council-prompt-status={phase}
        data-eureka-council-prompt-error={error ?? ''}
        style={{ ...hintStyle, marginTop: 8 }}>
        {statusText}
      </div>
    </div>
  )
}

export default CouncilPromptSettings
