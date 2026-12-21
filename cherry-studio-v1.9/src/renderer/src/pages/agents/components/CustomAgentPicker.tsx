/**
 * f45 · P11 —— 输入栏「自定义代理」控件（按钮 + 左上角标识 + 弹层）。
 *
 * 视觉与 InputbarTools 完全一致：按钮直接复用 `ActionIconButton`（antd text/circle，
 * 30px、hover/focus/active 由 antd 主题统一）；挂在输入栏左下角 leftToolbar。
 * - `CustomAgentBadge`：左上角标识块（`boundAgentId !== 'eureka'` 时显示 agent id），
 *   点击（非冻结）打开弹层；由 Inputbar 的 `topContent` 挂载（与规划模式标识可同屏）。
 * - `CustomAgentControl`：左下角图标按钮 + 向上弹出的选择层；默认也渲染 badge，
 *   Inputbar 集成时置 `includeBadge={false}` 以避免重复（badge 走 topContent）。
 * - `useCustomAgentPicker`：open / busy / bindError 状态与选择动作（binding 中禁用重复点击）。
 *
 * V3：`frozen = running || !canChange` 时按钮 disabled（aria-disabled + title 可见原因），弹层不可开。
 * 选中态：按钮高亮，tooltip/aria 变为「回到默认代理」；弹层默认项文案亦为「回到默认代理」。
 */
import { UserRoundCog } from 'lucide-react'
import type { CSSProperties, FC } from 'react'
import { useCallback, useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'

import {
  type CustomAgentBindError,
  EUREKA_DEFAULT_AGENT,
  type SessionCustomAgentController
} from '@renderer/hooks/agents/useEurekaAgents'

export interface CustomAgentPickerState {
  open: boolean
  frozen: boolean
  busy: boolean
  bindError: CustomAgentBindError | null
  toggle: () => void
  close: () => void
  select: (agentId: string | null) => Promise<void>
}

/** 弹层状态（按钮 / badge 共享，集成期由 Inputbar 提升以便 topContent 与下方控件协同）。 */
export function useCustomAgentPicker(controller: SessionCustomAgentController): CustomAgentPickerState {
  const [open, setOpen] = useState(false)
  const [busy, setBusy] = useState(false)
  const [bindError, setBindError] = useState<CustomAgentBindError | null>(null)
  const frozen = controller.running || !controller.canChange

  // 回合开始（frozen 翻真）时强制收起，避免冻结后仍可交互。
  useEffect(() => {
    if (frozen) setOpen(false)
  }, [frozen])

  const toggle = useCallback(() => {
    if (frozen) return
    setBindError(null)
    setOpen((prev) => !prev)
  }, [frozen])

  const close = useCallback(() => setOpen(false), [])

  const select = useCallback(
    async (agentId: string | null) => {
      if (frozen || busy) return
      setBusy(true)
      setBindError(null)
      try {
        const result = await controller.bindAgent(agentId)
        if (result.ok) {
          setOpen(false)
        } else if (result.error) {
          setBindError(result.error)
        }
      } finally {
        setBusy(false)
      }
    },
    [busy, controller, frozen]
  )

  return { open, frozen, busy, bindError, toggle, close, select }
}

const badgeStyle: CSSProperties = {
  alignSelf: 'flex-start',
  margin: '4px 8px 0',
  padding: '2px 10px',
  borderRadius: 10,
  fontSize: 12,
  fontWeight: 600,
  color: 'var(--color-link)',
  background: 'var(--color-background-mute)',
  border: '0.5px solid var(--color-border)',
  cursor: 'pointer',
  userSelect: 'none'
}

/** 左下角图标按钮容器：定位锚点，弹层向上打开。 */
const controlStyle: CSSProperties = {
  position: 'relative',
  display: 'inline-flex',
  alignItems: 'center',
  height: 30
}

/** 与 antd Popover/Dropdown 一致的弹层阴影、圆角与菜单式间距。 */
const pickerStyle: CSSProperties = {
  position: 'absolute',
  bottom: '100%',
  left: 0,
  marginBottom: 8,
  zIndex: 1000,
  minWidth: 240,
  display: 'flex',
  flexDirection: 'column',
  gap: 2,
  padding: 6,
  borderRadius: 8,
  border: '0.5px solid var(--color-border)',
  background: 'var(--color-background)',
  boxShadow:
    '0 6px 16px 0 rgba(0, 0, 0, 0.08), 0 3px 6px -4px rgba(0, 0, 0, 0.12), 0 9px 28px 8px rgba(0, 0, 0, 0.05)',
  maxWidth: 360
}
const pickerTitleStyle: CSSProperties = { fontSize: 12, fontWeight: 600, color: 'var(--color-text-2)', marginBottom: 4 }
const optionStyle: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'flex-start',
  gap: 2,
  padding: '6px 10px',
  borderRadius: 6,
  border: '0.5px solid transparent',
  background: 'transparent',
  color: 'var(--color-text-1)',
  fontSize: 13,
  textAlign: 'left',
  cursor: 'pointer'
}
const optionActiveStyle: CSSProperties = {
  ...optionStyle,
  borderColor: 'var(--color-link)',
  background: 'var(--color-background-mute)'
}
const optionDescStyle: CSSProperties = { fontSize: 11, color: 'var(--color-text-3)' }
const unbindStyle: CSSProperties = {
  ...optionStyle,
  marginTop: 2,
  borderTop: '0.5px solid var(--color-border)'
}
const emptyStyle: CSSProperties = { padding: '8px 4px', fontSize: 12, color: 'var(--color-text-3)' }
const errorStyle: CSSProperties = { padding: '4px 2px', fontSize: 12, color: 'var(--color-error, #ff4d4f)' }

export interface CustomAgentBadgeProps {
  controller: SessionCustomAgentController
  state: CustomAgentPickerState
}

/** 左上角标识块：`boundAgentId !== 'eureka'` 时显示；点击打开弹层（冻结时禁用）。 */
export const CustomAgentBadge: FC<CustomAgentBadgeProps> = ({ controller, state }) => {
  if (controller.boundAgentId === EUREKA_DEFAULT_AGENT) return null
  return (
    <button
      type="button"
      data-f45-agent-badge={controller.boundAgentId}
      data-testid="custom-agent-badge"
      data-f45-agent-disabled={state.frozen ? 'true' : undefined}
      disabled={state.frozen}
      aria-disabled={state.frozen}
      title={controller.boundAgentId}
      aria-label={controller.boundAgentId}
      style={badgeStyle}
      onClick={state.toggle}>
      {controller.boundAgentId}
    </button>
  )
}

export interface CustomAgentControlProps {
  controller: SessionCustomAgentController
  state?: CustomAgentPickerState
  /** 默认 true（含 badge）；Inputbar 集成置 false（badge 走 topContent）。 */
  includeBadge?: boolean
}

/** 输入框左下角控制：圆形图标按钮 + 向上弹出的选择层（可选含左上角标识）。 */
export const CustomAgentControl: FC<CustomAgentControlProps> = ({ controller, state: externalState, includeBadge = true }) => {
  const { t } = useTranslation()
  const internalState = useCustomAgentPicker(controller)
  const state = externalState ?? internalState

  const bound = controller.boundAgentId !== EUREKA_DEFAULT_AGENT
  // 选中态：动作语义是「回到默认代理」，而不是「退出套皮」。
  const buttonLabel = bound
    ? t('settings.eureka.agents.inputbar.useDefault')
    : t('settings.eureka.agents.inputbar.button')
  const frozenTitle = t('settings.eureka.agents.inputbar.runningLocked')
  const controlLabel = state.frozen ? frozenTitle : buttonLabel
  // 与 InputbarTools 的 ActionIconButton 视觉一致（30px 圆形、透明底、主题图标色、
  // hover 背景与 focus ring），但不引其 barrel（避免测试 mock 依赖链扩张）。
  // 逐项对齐 antd ActionIconButton 的 computed style：
  // inline-flex / 14px / 21px line-height / 0.667px 透明边框 / 50% 圆角 /
  // 0.1s antd 缓动 / hover bg rgba(0,0,0,0.04)（而非 --color-background-mute 的 #eee）。
  const buttonClass = [
    'inline-flex h-7.5 w-7.5 cursor-pointer flex-row items-center justify-center rounded-[50%] border-[0.666667px] border-transparent bg-transparent p-0 text-[14px] leading-[21px] align-middle transition-all duration-100 ease-[cubic-bezier(0.645,0.045,0.355,1)]',
    '[&_.lucide]:text-icon',
    bound ? '[&_.lucide]:text-primary!' : '',
    'hover:bg-[rgba(0,0,0,0.04)]',
    'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-link)]',
    state.frozen ? 'cursor-not-allowed opacity-50' : ''
  ]
    .filter(Boolean)
    .join(' ')

  return (
    <div data-f45-agent-control="true" style={controlStyle}>
      {includeBadge ? <CustomAgentBadge controller={controller} state={state} /> : null}
      <button
        type="button"
        data-f45-agent-button="true"
        data-testid="custom-agent-button"
        data-f45-agent-disabled={state.frozen ? 'true' : undefined}
        data-f45-agent-bound={bound ? 'true' : undefined}
        disabled={state.frozen}
        aria-disabled={state.frozen}
        aria-label={controlLabel}
        title={controlLabel}
        className={buttonClass}
        style={{ display: 'inline-flex' }}
        onClick={state.toggle}>
        <UserRoundCog size={18} />
      </button>

      {state.open && !state.frozen ? (
        <div data-f45-agent-picker="true" data-testid="custom-agent-picker" role="dialog" aria-label={t('settings.eureka.agents.inputbar.pickerTitle')} style={pickerStyle}>
          <div style={pickerTitleStyle}>{t('settings.eureka.agents.inputbar.pickerTitle')}</div>

          {controller.loading ? (
            <div data-f45-agent-picker-loading="true" style={emptyStyle}>
              {t('settings.eureka.agents.inputbar.loading')}
            </div>
          ) : null}

          {controller.error ? (
            <div data-f45-agent-picker-error="true" style={errorStyle}>
              {controller.error}
            </div>
          ) : null}

          {!controller.loading && !controller.error && controller.agents.length === 0 ? (
            <div data-f45-agent-picker-empty="true" style={emptyStyle}>
              {t('settings.eureka.agents.inputbar.empty')}
            </div>
          ) : null}

          {controller.agents.map((agent) => {
            const active = agent.id === controller.boundAgentId
            return (
              <button
                key={agent.id}
                type="button"
                data-f45-agent-option={agent.id}
                data-testid={`custom-agent-option-${agent.id}`}
                data-f45-agent-active={active ? 'true' : undefined}
                disabled={state.busy || state.frozen}
                style={active ? optionActiveStyle : optionStyle}
                onClick={() => void state.select(active ? null : agent.id)}>
                <span style={{ fontWeight: 600 }}>{agent.id}</span>
                {agent.description ? <span style={optionDescStyle}>{agent.description}</span> : null}
              </button>
            )
          })}

          <button
            type="button"
            data-f45-agent-unbind="true"
            data-testid="custom-agent-unbind"
            disabled={state.busy || state.frozen}
            style={unbindStyle}
            onClick={() => void state.select(null)}>
            <span style={{ fontWeight: 600 }}>{t('settings.eureka.agents.inputbar.default')}</span>
            <span style={optionDescStyle}>{t('settings.eureka.agents.inputbar.unbind')}</span>
          </button>

          {state.bindError ? (
            <div
              data-f45-agent-error="true"
              data-f45-agent-error-code={state.bindError.code}
              style={errorStyle}>
              {state.bindError.code}: {state.bindError.message}
            </div>
          ) : null}
        </div>
      ) : null}
    </div>
  )
}

export default CustomAgentControl
