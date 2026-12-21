import { usePrefersReducedMotion } from '@renderer/hooks/usePrefersReducedMotion'
import { memo } from 'react'
import styled, { css, keyframes } from 'styled-components'

/**
 * F21 R14 E（案6，2026-10-11）：子会话「运行中」共享呼吸点。
 *
 * - 判定唯一源（调用方）：`projectSubagentState`/状态机投影（fail-closed）；本组件只负责呈现。
 * - 视觉：与 `SubagentBlock` 脉冲（opacity 呼吸）及 `animation-pulse`（外扩波纹，assets/styles/
 *   animation.css）同语言——主体 1.8s 呼吸 + 外环波纹合并声明（避免双 `animation` 覆盖竞争）。
 * - 机判锚（add-only）：`data-subagent-running="true"`；加 `data-subagent-running-motion` 供降级判读。
 * - 降级（prefers-reduced-motion）：动画停（静态点）+ 自动补「运行中」静态文字（文案内联中文 =
 *   E19 主线程裁决②口径，locales 授权留后续批次）。
 */
const breathe = keyframes`
  0%, 100% { opacity: 0.35; }
  50% { opacity: 1; }
`

// E19 裁决②口径：内联中文兜底（locale 化留后续批次）
const REDUCED_MOTION_FALLBACK_LABEL = '运行中'

export interface RunningPulseProps {
  /** 点径（px）；默认 8 */
  size?: number
  /** 可选内联文字（左栏/组头窄语境不传；下钻头部传「运行中」） */
  label?: string
  className?: string
}

export const RunningPulse = memo(({ size = 8, label, className }: RunningPulseProps) => {
  const reduced = usePrefersReducedMotion()
  const text = label ?? (reduced ? REDUCED_MOTION_FALLBACK_LABEL : undefined)

  return (
    <PulseWrap className={className}>
      <PulseDot
        data-subagent-running="true"
        data-subagent-running-motion={reduced ? 'reduced' : 'full'}
        $size={size}
        $reduced={reduced}
        aria-hidden="true"
      />
      {text ? <PulseLabel>{text}</PulseLabel> : null}
    </PulseWrap>
  )
})

RunningPulse.displayName = 'RunningPulse'

const PulseWrap = styled.span`
  display: inline-flex;
  align-items: center;
  gap: 4px;
  flex-shrink: 0;
`

const PulseDot = styled.span<{ $size: number; $reduced: boolean }>`
  display: inline-block;
  width: ${(p) => p.$size}px;
  height: ${(p) => p.$size}px;
  border-radius: 50%;
  flex-shrink: 0;
  background-color: var(--color-primary);
  --pulse-color: 22, 119, 255;
  --pulse-size: ${(p) => Math.max(4, Math.round(p.$size * 0.9))}px;
  ${(p) =>
    p.$reduced
      ? css`
          opacity: 0.8;
          animation: none;
        `
      : css`
          animation:
            ${breathe} 1.8s ease-in-out infinite,
            animation-pulse 1.8s infinite;
        `}
`

const PulseLabel = styled.span`
  font-size: 11px;
  line-height: 14px;
  color: var(--color-text-2);
  white-space: nowrap;
`

export default RunningPulse
