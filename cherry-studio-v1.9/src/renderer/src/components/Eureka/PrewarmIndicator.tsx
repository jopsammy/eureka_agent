/**
 * PrewarmIndicator —— 应用窗口右下角预热呼吸灯（f43 A+）。
 *
 * 位置：**整个窗口**右下角（`position: fixed` 相对 viewport），非对话流/输入卡；
 * 8px 小点 + 20×20 透明热区，低调不显眼。仅当输入卡与右下角热区相交时，按真实
 * `getBoundingClientRect()` 上移到输入卡之上，避免遮挡输入/发送。
 *
 * 真实源：`useRuntimeStatus`（模块级单例，与 MadokaSwitch 共享同一份轮询）。
 * 主视图只有一个点、零字；hover/键盘才展开 272px popover 与真实五步。
 * degraded/failed 可「忽略」（本次 operation 内隐藏，下次预热再现）；blocked 不可忽略。
 * 1.0.0-c：非成功态 popover 提供「导出诊断包」（只读；loading 防重；展示路径/错误，不改变忽略）。
 * degraded 与 failed 同为 tone='failed'（橙红），不再显示为正常黄色呼吸。
 *
 * 演出平滑：黄呼吸为纯 CSS `@keyframes`（opacity + transform），绿切换与淡出均走
 * CSS `transition`，淡出由 `onTransitionEnd` 卸载（`setTimeout` 仅兜底），无轮询跳变。
 */
import { useAppSelector } from '@renderer/store'
import { useRuntimeStatus } from '@renderer/hooks/useRuntimeStatus'
import type { FC, KeyboardEvent } from 'react'
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import styled, { css, keyframes } from 'styled-components'

import {
  buildLampSteps,
  deriveLampState,
  INITIAL_LAMP_STATE,
  LAMP_TIMING,
  type LampPhase,
  type LampState,
  type LampTone
} from './prewarmLamp'

const AMBER = '#E8B04B'
const ORANGE_RED = '#E5484D'
const RED = '#dc322f'
const GREEN = '#30A46C'

const HIT_SIZE = 20
const EDGE_INSET = 10
const DOT_SIZE = 8
const COLLISION_MARGIN = 8
const POPOVER_GAP = 8

const breathe = keyframes`
  0%, 100% { opacity: 0.45; transform: scale(0.94); }
  50% { opacity: 0.8; transform: scale(1); }
`

const breatheSoft = keyframes`
  0%, 100% { opacity: 0.5; transform: scale(0.96); }
  50% { opacity: 0.82; transform: scale(1); }
`

interface Anchor {
  top: number
  left: number
}

function colorFor(phase: LampPhase, tone: LampTone): string {
  if (phase === 'prewarmed') return GREEN
  if (phase === 'degraded') return tone === 'failed' ? ORANGE_RED : AMBER
  if (phase === 'blocked') return RED
  return AMBER
}

function animationFor(phase: LampPhase, tone: LampTone) {
  if (phase === 'prewarmed') return 'none'
  if (phase === 'degraded') {
    return tone === 'failed'
      ? css`${breatheSoft} 2600ms cubic-bezier(.45, 0, .55, 1) infinite`
      : css`${breatheSoft} 2800ms cubic-bezier(.45, 0, .55, 1) infinite`
  }
  if (phase === 'blocked') {
    return css`${breatheSoft} 2000ms cubic-bezier(.45, 0, .55, 1) infinite`
  }
  return css`${breathe} ${LAMP_TIMING.BREATH_MS}ms cubic-bezier(.45, 0, .55, 1) infinite`
}

const Root = styled.div<{ $bottom: number }>`
  position: fixed;
  right: ${EDGE_INSET}px;
  bottom: ${(p) => p.$bottom}px;
  width: ${HIT_SIZE}px;
  height: ${HIT_SIZE}px;
  z-index: 40;
  pointer-events: none;
`

const HitButton = styled.button`
  position: relative;
  width: ${HIT_SIZE}px;
  height: ${HIT_SIZE}px;
  padding: 0;
  margin: 0;
  border: none;
  background: transparent;
  display: flex;
  align-items: center;
  justify-content: center;
  pointer-events: auto;
  cursor: pointer;
  outline: none;

  &:focus-visible .prewarm-dot {
    box-shadow: 0 0 0 2px var(--color-background, #fff), 0 0 0 4px ${AMBER};
  }
`

const Dot = styled.span<{
  $phase: LampPhase
  $tone: LampTone
  $fading: boolean
}>`
  width: ${DOT_SIZE}px;
  height: ${DOT_SIZE}px;
  border-radius: 50%;
  background: ${(p) => colorFor(p.$phase, p.$tone)};
  box-shadow: 0 0 0 3px ${(p) => `${colorFor(p.$phase, p.$tone)}22`};
  animation: ${(p) => animationFor(p.$phase, p.$tone)};
  opacity: ${(p) => (p.$fading ? 0 : 1)};
  transform: scale(${(p) => (p.$fading ? 0.78 : 1)});
  will-change: opacity, transform;
  transition:
    background ${LAMP_TIMING.GREEN_SWITCH_MS}ms ease,
    box-shadow ${LAMP_TIMING.GREEN_SWITCH_MS}ms ease,
    opacity ${LAMP_TIMING.FADE_OUT_MS}ms ease-in,
    transform ${LAMP_TIMING.FADE_OUT_MS}ms ease-in;

  @media (prefers-reduced-motion: reduce) {
    animation: none;
    transition-duration: 200ms;
    transform: none;
  }
`

const Popover = styled.div`
  position: absolute;
  right: 0;
  bottom: calc(100% + ${POPOVER_GAP}px);
  width: 272px;
  max-width: min(272px, calc(100vw - 32px));
  max-height: 320px;
  overflow: auto;
  border-radius: 12px;
  padding: 12px 14px;
  background: var(--color-background, #fff);
  box-shadow: 0 12px 32px rgba(0, 43, 54, 0.16);
  border: 1px solid var(--color-border, #eee8d5);
  color: var(--color-text, #222);
  pointer-events: auto;
  z-index: 31;
`

const Title = styled.div`
  font-size: 13px;
  font-weight: 600;
  color: var(--color-text, #222);
`

const Subtitle = styled.div`
  margin-top: 2px;
  font-size: 12px;
  color: var(--color-text-2, #666);
  line-height: 1.4;
`

const StepList = styled.ul`
  list-style: none;
  margin: 10px 0 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 6px;
`

const StepRow = styled.li`
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;

  .step-icon {
    width: 14px;
    text-align: center;
    color: var(--color-text-2, #888);
  }
  .step-name {
    flex: 1;
    color: var(--color-text, #222);
  }
  .step-duration {
    color: var(--color-text-2, #888);
    font-variant-numeric: tabular-nums;
  }
`

const Human = styled.div`
  margin-top: 10px;
  font-size: 12px;
  color: var(--color-text-2, #666);
  line-height: 1.4;
`

const WarningBox = styled.div`
  margin-top: 8px;
  padding: 8px 10px;
  border-radius: 8px;
  border: 1px solid ${AMBER};
  background: rgba(232, 176, 75, 0.14);
  font-size: 12px;
  line-height: 1.45;

  .warning-title {
    font-weight: 600;
    color: #9a6700;
    margin-bottom: 2px;
  }
  .warning-message {
    color: var(--color-text, #222);
    white-space: pre-wrap;
    word-break: break-word;
  }
`

const FailureDetail = styled.div`
  margin-top: 8px;
  padding: 6px 8px;
  border-radius: 6px;
  border: 1px solid ${ORANGE_RED}55;
  background: rgba(229, 72, 77, 0.08);
  font-size: 12px;
  line-height: 1.4;
  color: var(--color-text, #222);
  word-break: break-word;

  .failure-code {
    font-family: monospace;
    color: ${ORANGE_RED};
    font-weight: 600;
  }
`

const DiagnosticsResult = styled.div`
  margin-top: 8px;
  padding: 6px 8px;
  border-radius: 6px;
  background: var(--color-background-mute, #f2f2f2);
  font-size: 12px;
  line-height: 1.4;
  word-break: break-all;

  .diag-label {
    color: var(--color-text-2, #666);
  }
  .diag-path {
    color: var(--color-text, #222);
    background: none;
    border: none;
    padding: 0;
    font: inherit;
    cursor: pointer;
    text-decoration: underline;
    text-align: left;
    word-break: break-all;
  }
  .diag-error {
    color: ${ORANGE_RED};
  }
`

const Actions = styled.div`
  margin-top: 8px;
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 8px;
`

const DiagnosticsButton = styled.button`
  border: 1px solid var(--color-border, #d8d2c4);
  background: transparent;
  color: var(--color-text, #222);
  font-size: 12px;
  cursor: pointer;
  padding: 3px 8px;
  border-radius: 6px;

  &:hover:not(:disabled) {
    background: var(--color-background-mute, #f2f2f2);
  }
  &:disabled {
    opacity: 0.6;
    cursor: default;
  }
`

const IgnoreButton = styled.button`
  border: none;
  background: transparent;
  color: var(--color-text-2, #666);
  font-size: 12px;
  cursor: pointer;
  padding: 2px 6px;
  border-radius: 6px;

  &:hover {
    background: var(--color-background-mute, #f2f2f2);
  }
`

const SrOnly = styled.span`
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border: 0;
`

interface PrewarmIndicatorProps {
  /** Test seam: when set (any value), skip `#inputbar` collision and fix bottom. */
  testAnchor?: Anchor | null
}

const PrewarmIndicator: FC<PrewarmIndicatorProps> = ({ testAnchor }) => {
  const { t } = useTranslation()
  const madokaEnabled = useAppSelector((s) => s.settings.madokaEnabled)
  const madokaPhase = useAppSelector((s) => s.runtime.madoka.phase)
  const runtimeStatus = useRuntimeStatus()

  const [bottom, setBottom] = useState(EDGE_INSET)
  const [lamp, setLamp] = useState<LampState>(INITIAL_LAMP_STATE)
  const [open, setOpen] = useState(false)
  const [fading, setFading] = useState(false)
  const [done, setDone] = useState(false)
  const [dismissedOp, setDismissedOp] = useState<string | null>(null)
  const [diagExporting, setDiagExporting] = useState(false)
  const [diagPath, setDiagPath] = useState('')
  const [diagError, setDiagError] = useState('')

  const openTimer = useRef<ReturnType<typeof setTimeout> | null>(null)
  const closeTimer = useRef<ReturnType<typeof setTimeout> | null>(null)
  const diagExportingRef = useRef(false)

  // ---- bottom collision (viewport bottom-right, lift over the input card) ----
  // rAF once + resize + ResizeObserver only; never per-frame setState. When the
  // `#inputbar` rect intersects the 20×20 hot zone at the viewport corner, the
  // lamp lifts just above the input card so it never covers send/typing.
  useEffect(() => {
    if (testAnchor !== undefined) {
      setBottom(EDGE_INSET)
      return
    }
    if (typeof document === 'undefined' || typeof window === 'undefined') {
      setBottom(EDGE_INSET)
      return
    }
    let stopped = false
    let raf = 0

    const measure = (): void => {
      if (stopped) return
      const vw = window.innerWidth
      const vh = window.innerHeight
      const el = document.getElementById('inputbar')
      let next = EDGE_INSET
      if (el) {
        const rect = el.getBoundingClientRect()
        // Hot zone: x∈[vw-30, vw-10], y∈[vh-30, vh-10].
        const hx0 = vw - EDGE_INSET - HIT_SIZE
        const hx1 = vw - EDGE_INSET
        const hy0 = vh - EDGE_INSET - HIT_SIZE
        const hy1 = vh - EDGE_INSET
        const intersects =
          rect.right > hx0 && rect.left < hx1 && rect.bottom > hy0 && rect.top < hy1
        if (intersects) {
          next = Math.max(EDGE_INSET, vh - rect.top + COLLISION_MARGIN)
        }
      }
      setBottom(next)
    }
    const schedule = (): void => {
      cancelAnimationFrame(raf)
      raf = requestAnimationFrame(measure)
    }
    schedule()

    window.addEventListener('resize', schedule)
    let ro: ResizeObserver | null = null
    if (typeof ResizeObserver !== 'undefined') {
      ro = new ResizeObserver(schedule)
      ro.observe(document.documentElement)
      if (document.body) ro.observe(document.body)
      const el = document.getElementById('inputbar')
      if (el) ro.observe(el)
    }
    return () => {
      stopped = true
      cancelAnimationFrame(raf)
      window.removeEventListener('resize', schedule)
      ro?.disconnect()
    }
  }, [testAnchor])

  // ---- derive lamp from the shared status snapshot ----
  useEffect(() => {
    const handle = runtimeStatus.handle
    setLamp((prev) =>
      deriveLampState(prev, {
        state: handle?.state ?? null,
        operationId: handle?.operationId ?? prev.operationId,
        errorCode: handle?.error?.code ?? null,
        stale: runtimeStatus.stale
      })
    )
  }, [runtimeStatus])

  // ---- green hold -> fade -> unmount (paused while popover open) ----
  // Unmount is driven by `onTransitionEnd` on the dot; the `doneAt` timer is only
  // a fallback in case the transition event never fires (e.g. display:none).
  useEffect(() => {
    if (lamp.phase !== 'prewarmed') {
      setFading(false)
      setDone(false)
      return
    }
    if (open) return
    setFading(false)
    setDone(false)
    const fadeAt = setTimeout(() => setFading(true), LAMP_TIMING.GREEN_HOLD_MS)
    const doneAt = setTimeout(
      () => setDone(true),
      LAMP_TIMING.GREEN_HOLD_MS + LAMP_TIMING.FADE_OUT_MS + 120
    )
    return () => {
      clearTimeout(fadeAt)
      clearTimeout(doneAt)
    }
  }, [lamp.phase, lamp.operationId, open])

  useEffect(
    () => () => {
      if (openTimer.current) clearTimeout(openTimer.current)
      if (closeTimer.current) clearTimeout(closeTimer.current)
    },
    []
  )

  const clearTimers = useCallback(() => {
    if (openTimer.current) clearTimeout(openTimer.current)
    if (closeTimer.current) clearTimeout(closeTimer.current)
    openTimer.current = null
    closeTimer.current = null
  }, [])

  const scheduleOpen = useCallback(() => {
    clearTimers()
    if (!open) openTimer.current = setTimeout(() => setOpen(true), 120)
  }, [clearTimers, open])

  const scheduleClose = useCallback(() => {
    clearTimers()
    closeTimer.current = setTimeout(() => setOpen(false), 200)
  }, [clearTimers])

  const toggle = useCallback(() => {
    clearTimers()
    setOpen((v) => !v)
  }, [clearTimers])

  const onKeyDown = useCallback(
    (event: KeyboardEvent<HTMLButtonElement>) => {
      if (event.key === 'Enter' || event.key === ' ') {
        event.preventDefault()
        toggle()
      } else if (event.key === 'Escape') {
        setOpen(false)
      }
    },
    [toggle]
  )

  const steps = useMemo(() => buildLampSteps(runtimeStatus.handle), [runtimeStatus.handle])

  const revealDiagnostics = useCallback(async (targetPath: string) => {
    try {
      const api = typeof window !== 'undefined' ? window.api : undefined
      if (api?.eurekaDiagnostics?.reveal) {
        await api.eurekaDiagnostics.reveal(targetPath)
      } else if (api?.openPath) {
        await api.openPath(targetPath)
      }
    } catch {
      /* reveal 失败不影响导出结果展示 */
    }
  }, [])

  const handleExportDiagnostics = useCallback(async () => {
    if (diagExportingRef.current) return
    const diag = typeof window !== 'undefined' ? window.api?.eurekaDiagnostics : undefined
    if (!diag?.export) {
      setDiagPath('')
      setDiagError(t('eureka.prewarm.diagnostics.unavailable'))
      return
    }
    diagExportingRef.current = true
    setDiagExporting(true)
    setDiagError('')
    try {
      const result = await diag.export()
      if (result?.path) {
        setDiagPath(result.path)
        setDiagError('')
        await revealDiagnostics(result.path)
      } else {
        setDiagPath('')
        setDiagError(result?.errors?.[0] || t('eureka.prewarm.diagnostics.failed'))
      }
    } catch (error) {
      setDiagPath('')
      setDiagError(error instanceof Error && error.message ? error.message : t('eureka.prewarm.diagnostics.failed'))
    } finally {
      diagExportingRef.current = false
      setDiagExporting(false)
    }
  }, [revealDiagnostics, t])

  const yieldToLanding = madokaEnabled || madokaPhase !== 'idle'
  const dismissible = lamp.phase === 'degraded'
  const dismissed = dismissible && dismissedOp !== null && dismissedOp === lamp.operationId
  const showDiagnostics = lamp.phase !== 'prewarmed'
  const failureCode = lamp.phase === 'degraded' || lamp.phase === 'blocked' ? runtimeStatus.handle?.error?.code : undefined
  const failureMessage =
    lamp.phase === 'degraded' || lamp.phase === 'blocked' ? runtimeStatus.handle?.error?.message : undefined

  if (yieldToLanding || done || dismissed) {
    return null
  }
  if (lamp.phase === 'idle') {
    return null
  }

  const copyKey =
    lamp.phase === 'degraded' && lamp.tone === 'failed' ? 'failed' : lamp.phase
  const title = t(`eureka.prewarm.${copyKey}.title`)
  const subtitle = t(`eureka.prewarm.${copyKey}.subtitle`)
  const human =
    lamp.phase === 'degraded' || lamp.phase === 'blocked'
      ? t(`eureka.prewarm.human.${copyKey}`)
      : ''
  const ariaLabel = t(`eureka.prewarm.aria.${copyKey}`)
  const warning = runtimeStatus.handle?.warning
  const warningMessage = warning?.message || t('eureka.prewarm.warning.resource_tight')

  return (
    <Root
      $bottom={bottom}
      data-prewarm-indicator="on"
      data-prewarm={lamp.phase}
      data-prewarm-tone={lamp.tone}
      data-prewarm-stale={runtimeStatus.stale ? '1' : '0'}>
      <HitButton
        type="button"
        aria-label={ariaLabel}
        aria-expanded={open}
        aria-haspopup="dialog"
        tabIndex={0}
        onMouseEnter={scheduleOpen}
        onMouseLeave={scheduleClose}
        onFocus={scheduleOpen}
        onBlur={scheduleClose}
        onClick={toggle}
        onKeyDown={onKeyDown}>
        <Dot
          className="prewarm-dot"
          $phase={lamp.phase}
          $tone={lamp.tone}
          $fading={fading}
          onTransitionEnd={(event) => {
            if (fading && event.propertyName === 'opacity') {
              setDone(true)
            }
          }}
        />
        <SrOnly aria-live="polite">{title}</SrOnly>
      </HitButton>

      {open ? (
        <Popover
          role="dialog"
          aria-label={title}
          onMouseEnter={scheduleOpen}
          onMouseLeave={scheduleClose}>
          <Title>{title}</Title>
          <Subtitle>{subtitle}</Subtitle>
          {warning ? (
            <WarningBox data-prewarm-warning="1" role="note">
              <div className="warning-title">{t('eureka.prewarm.warning.title')}</div>
              <div className="warning-message">{warningMessage}</div>
            </WarningBox>
          ) : null}
          <StepList>
            {steps.map((step) => (
              <StepRow key={step.name} data-prewarm-step={step.name} data-prewarm-step-status={step.status}>
                <span className="step-icon">{step.icon}</span>
                <span className="step-name">{t(`eureka.prewarm.steps.${step.name}`)}</span>
                {step.duration ? <span className="step-duration">{step.duration}</span> : null}
              </StepRow>
            ))}
          </StepList>
          {human ? <Human>{human}</Human> : null}
          {failureCode || failureMessage ? (
            <FailureDetail
              data-prewarm-error-code={failureCode ?? ''}
              data-prewarm-error-message={failureMessage ? '1' : '0'}>
              {failureCode ? <span className="failure-code">{failureCode}</span> : null}
              {failureCode && failureMessage ? ' — ' : null}
              {failureMessage ? <span>{failureMessage}</span> : null}
            </FailureDetail>
          ) : null}
          {diagExporting || diagPath || diagError ? (
            <DiagnosticsResult
              data-prewarm-diagnostics-result="1"
              data-prewarm-diagnostics-state={diagPath ? 'success' : diagError ? 'error' : 'loading'}>
              {diagPath ? (
                <>
                  <span className="diag-label">{t('eureka.prewarm.diagnostics.success')}: </span>
                  <button
                    type="button"
                    className="diag-path"
                    onClick={() => {
                      void revealDiagnostics(diagPath)
                    }}
                    title={diagPath}
                    data-prewarm-diagnostics-path="1">
                    {diagPath}
                  </button>
                </>
              ) : diagError ? (
                <span className="diag-error" data-prewarm-diagnostics-error="1">
                  {diagError}
                </span>
              ) : (
                <span className="diag-label">{t('eureka.prewarm.diagnostics.exporting')}</span>
              )}
            </DiagnosticsResult>
          ) : null}
          {showDiagnostics || dismissible ? (
            <Actions>
              {showDiagnostics ? (
                <DiagnosticsButton
                  type="button"
                  disabled={diagExporting}
                  aria-busy={diagExporting}
                  onClick={() => {
                    void handleExportDiagnostics()
                  }}
                  data-prewarm-diagnostics-export="1">
                  {diagExporting
                    ? t('eureka.prewarm.diagnostics.exporting')
                    : t('eureka.prewarm.diagnostics.button')}
                </DiagnosticsButton>
              ) : null}
              {dismissible ? (
                <IgnoreButton
                  type="button"
                  onClick={() => {
                    setDismissedOp(lamp.operationId)
                    setOpen(false)
                  }}>
                  {t('eureka.prewarm.ignore')}
                </IgnoreButton>
              ) : null}
            </Actions>
          ) : null}
        </Popover>
      ) : null}
    </Root>
  )
}

export default PrewarmIndicator
