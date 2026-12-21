/**
 * V3.1 · trigger：透明 orbit 图标 + 待看数（未闭 ∪ 不可判）。
 *
 * 只负责入口呈现；overlay 由 HsgEntry 持有。颜色与集群树入口对齐：
 * 中性 ink/text，无状态色；hover/focus 只出 hairline；不呼吸、不闪。
 * 文案（星轨）只保留在读屏层，视觉上只有图标与数字。
 */
import { useCallback, type Ref } from 'react'
import styled from 'styled-components'
import { HSG_MONO } from '../theme'
import type { HsgSummary, HsgTriggerState } from '../types'

export interface HsgButtonProps {
  open?: boolean
  onClick?: () => void
  className?: string
  buttonRef?: Ref<HTMLButtonElement>
  state?: HsgTriggerState
  summary?: HsgSummary | null
  message?: string
}

function assignRef(ref: Ref<HTMLButtonElement> | undefined, node: HTMLButtonElement | null): void {
  if (!ref) return
  if (typeof ref === 'function') {
    ref(node)
    return
  }
  ;(ref as { current: HTMLButtonElement | null }).current = node
}

function shortStamp(raw: string | null): string {
  if (!raw) return '—'
  const stamp = Date.parse(raw)
  if (!stamp || Number.isNaN(stamp)) return raw
  const date = new Date(stamp)
  const pad = (value: number): string => String(value).padStart(2, '0')
  return `${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${pad(date.getHours())}:${pad(date.getMinutes())}`
}

function ageText(raw: string | null): string {
  if (!raw) return ''
  const stamp = Date.parse(raw)
  if (!stamp || Number.isNaN(stamp)) return ''
  const hours = (Date.now() - stamp) / 3600000
  if (hours < 1) return '刚刚'
  if (hours < 48) return `${Math.max(1, Math.round(hours))} 小时前`
  return `${Math.max(1, Math.floor(hours / 24))} 天前`
}

export function HsgButton({
  open = false,
  onClick,
  className,
  buttonRef,
  state = 'ready',
  summary = null,
  message
}: HsgButtonProps) {
  const setRef = useCallback(
    (node: HTMLButtonElement | null) => assignRef(buttonRef, node),
    [buttonRef]
  )
  const unreachable = state === 'unreachable'
  const attention = summary ? summary.open + summary.unknown : 0
  const label = open
    ? '收起全局进展锚点星轨图'
    : unreachable
      ? '星轨页未启动：请运行 serve.py'
      : `打开全局进展锚点星轨图（待看 ${attention}）`

  return (
    <TriggerShell className={className}>
      <TriggerButton
        ref={setRef}
        type="button"
        data-hsg-trigger="true"
        data-hsg-open={open ? 'true' : 'false'}
        data-hsg-state={state}
        data-hsg-attention={String(attention)}
        aria-label={label}
        aria-haspopup="dialog"
        aria-expanded={open}
        title={label}
        onClick={onClick}>
        <OrbitIcon aria-hidden="true" viewBox="0 0 24 24">
          <ellipse cx="12" cy="12" rx="10" ry="4.4" transform="rotate(-28 12 12)" fill="none" stroke="currentColor" strokeWidth="1.2" />
          <circle cx="19.4" cy="7.4" r="1.7" fill="currentColor" />
          <circle cx="12" cy="12" r="1.5" fill="currentColor" opacity="0.75" />
        </OrbitIcon>
        {unreachable ? null : <Count data-hsg-count="true">{attention}</Count>}
        <Sronly>星轨</Sronly>
      </TriggerButton>
      <TriggerTooltip role="tooltip" data-hsg-trigger-tooltip="true">
        {summary ? (
          <>
            <TooltipLine data-hsg-summary-title="true">全局进展锚点星轨图</TooltipLine>
            <TooltipLine>
              待看 {attention} · 未闭 {summary.open} · 不可判 {summary.unknown} · 已闭 {summary.settled}
            </TooltipLine>
            <TooltipLine>
              轨迹追踪时点 {shortStamp(summary.generated_at)}
              {ageText(summary.generated_at) ? `（${ageText(summary.generated_at)}）` : ''}
            </TooltipLine>
            <TooltipLine>点击查看</TooltipLine>
          </>
        ) : (
          <>
            <TooltipLine>全局进展锚点星轨图</TooltipLine>
            <TooltipLine>{unreachable ? '星轨页未启动：请运行 serve.py' : '正在读取摘要…'}</TooltipLine>
          </>
        )}
      </TriggerTooltip>
      {message ? (
        <Toast role="status" data-hsg-toast="true">
          {message}
        </Toast>
      ) : null}
    </TriggerShell>
  )
}

const TriggerShell = styled.span`
  position: relative;
  display: inline-flex;
  font-family: ${HSG_MONO};

  &:hover [data-hsg-trigger-tooltip='true'],
  &:focus-within [data-hsg-trigger-tooltip='true'] {
    opacity: 1;
    transform: translate(-50%, -2px);
    pointer-events: auto;
  }
`

const TriggerButton = styled.button`
  display: inline-flex;
  align-items: center;
  gap: 4px;
  height: 28px;
  padding: 0 6px;
  border: 1px solid transparent;
  border-radius: 6px;
  background: transparent;
  color: inherit;
  font-size: 12px;
  line-height: 1;
  cursor: pointer;
  transition: border-color 120ms ease, background-color 120ms ease, color 120ms ease;

  &:hover {
    border-color: rgba(128, 128, 128, 0.35);
    border-color: color-mix(in srgb, currentColor 30%, transparent);
    background: rgba(128, 128, 128, 0.10);
    background: color-mix(in srgb, currentColor 10%, transparent);
  }

  &:focus-visible {
    outline: 2px solid currentColor;
    outline-offset: 2px;
  }

  &[data-hsg-open='true'] {
    border-color: rgba(128, 128, 128, 0.35);
    border-color: color-mix(in srgb, currentColor 30%, transparent);
  }

  &[data-hsg-state='unreachable'] {
    opacity: 0.55;
  }
`

const OrbitIcon = styled.svg`
  width: 16px;
  height: 16px;
  color: currentColor;
`

const Count = styled.span`
  font-size: 11px;
  font-variant-numeric: tabular-nums;
  letter-spacing: 0.01em;
`

const Sronly = styled.span`
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0 0 0 0);
  clip-path: inset(50%);
  white-space: nowrap;
  border: 0;
`

const TriggerTooltip = styled.span`
  position: absolute;
  left: 50%;
  bottom: calc(100% + 8px);
  transform: translate(-50%, 0);
  opacity: 0;
  pointer-events: none;
  white-space: nowrap;
  padding: 5px 8px;
  border-radius: 7px;
  border: 1px solid rgba(128, 128, 128, 0.25);
  border: 1px solid color-mix(in srgb, currentColor 22%, transparent);
  background: var(--color-background-soft, #f7f1e5);
  color: var(--color-text-1, #2b2620);
  font-size: 10.5px;
  line-height: 1.45;
  box-shadow: 0 4px 12px rgba(43, 38, 32, 0.12);
  transition: opacity 120ms ease, transform 120ms ease;
  z-index: 2102;
`

const TooltipLine = styled.span`
  display: block;
`

const Toast = styled.span`
  position: absolute;
  left: 50%;
  top: calc(100% + 6px);
  transform: translateX(-50%);
  white-space: nowrap;
  padding: 3px 8px;
  border-radius: 6px;
  border: 1px solid rgba(128, 128, 128, 0.25);
  border: 1px solid color-mix(in srgb, currentColor 22%, transparent);
  background: var(--color-background-soft, #f7f1e5);
  color: var(--color-text-1, #2b2620);
  font-size: 10px;
  z-index: 2102;
`
