/**
 * EurekaToggle —— Madoka 开关视觉层（f30 B6 D5b；f26 WP4 登记载波）。
 *
 * 视觉主体 = 「logo 动态变换」（人类 2026-10-18 指令；取代 r2 §1.1 双图标滑块的视觉主体）：
 * - 静息：chatbox = 聊天云 · eureka = 完整 logo（A-sliced-e：E 墨色 #C2410C + 圆 accent #F5A623）
 * - 前向：云退 → E 出现（圆不在）→ 三弧呼吸（找信号，循环）→ 圆从右向左飞入 → 完整 logo
 * - 反向：圆从左向右飞走 → 三弧呼吸 → E 拆解变回聊天云
 * - 失败：弧停 + E 退云 + 微抖 + 错误红环闪
 *
 * 实施规格 = D5b_animation_spec（§1 几何逐字 / §3-§4 时序 / §7 参数表）；动画 = CSS keyframes，
 * 相位由 data-madoka-visual 驱动（编排在 useMadokaMode / MadokaSwitch）；reduced-motion 降级为交叉淡入。
 * 机判锚：root[data-madoka-visual]（外层 MadokaSwitch 另挂 data-madoka-switch/-state/-phase）。
 *
 * f26 WP4 三态扩展（2026-11-01 人类批#2）：`value` 由 `boolean` 扩为 `boolean | TierValue`——
 * **同一组件的状态位扩展，不新建第二套开关**（I7）。boolean = 两态（行为/aria/机判锚零变化）；
 * 'sage'|'command'|'council'|'madness' = 多档（贤者|指挥|指挥·议会|疯狂），视觉由 deriveTierVisual 推导，
 * 额外机判锚 root[data-eureka-tier]。`madokaCore` 保持只读（此处仅 continue import deriveVisual）。
 */
import type { TierValue } from '@renderer/hooks/useToggleTransition'
import { deriveTierVisual } from '@renderer/hooks/useToggleTransition'
import type { FC, KeyboardEvent } from 'react'
import { useCallback } from 'react'
import styled, { keyframes } from 'styled-components'

import type { MadokaPhase } from './madokaCore'
import { deriveVisual } from './madokaCore'

/** 组件相位：两态沿用 MadokaPhase；三态新增 'switching'（'idle'/'error' 已含于 MadokaPhase）。 */
export type EurekaTogglePhase = MadokaPhase | 'switching'

export interface EurekaToggleProps {
  /** 状态位：boolean = 两态启闭（true = eureka 满血）；TierValue = 多档（贤者|指挥|指挥·议会|疯狂） */
  value: boolean | TierValue
  /** 瞬态相位（idle 时为静息） */
  phase: EurekaTogglePhase
  disabled?: boolean
  ariaLabel: string
  /** 原生 title 工具提示（随态文案由 MadokaSwitch 注入） */
  title?: string
  size?: number
  /** 两态激活回调（boolean value 时使用） */
  onActivate?: () => void
  /** 三态推进回调（TierValue value 时使用；direction 缺省 1 = 前进一档） */
  onTransition?: (direction: 1 | -1) => void
}

// ---------------------------------------------------------------- keyframes

const cloudOut = keyframes`
  from { opacity: 1; transform: scale(1); }
  to { opacity: 0; transform: scale(0.72); }
`
const cloudIn = keyframes`
  from { opacity: 0; transform: scale(0.8); }
  to { opacity: 1; transform: scale(1); }
`
const axisIn = keyframes`
  from { opacity: 0; transform: scaleY(0.45); }
  to { opacity: 1; transform: scaleY(1); }
`
const axisOut = keyframes`
  from { opacity: 1; transform: scaleY(1); }
  to { opacity: 0; transform: scaleY(0.45); }
`
const barIn = keyframes`
  from { opacity: 0; transform: translateX(-10px); }
  to { opacity: 1; transform: translateX(0); }
`
const barOut = keyframes`
  from { opacity: 1; transform: translateX(0); }
  to { opacity: 0; transform: translateX(-10px); }
`
const arcIn = keyframes`
  from { opacity: 0; transform: scale(0.85); }
  to { opacity: 0.85; transform: scale(1); }
`
const arcBreath = keyframes`
  0%, 100% { opacity: 0.16; transform: scale(1); }
  50% { opacity: 0.9; transform: scale(1.05); }
`
const arcOut = keyframes`
  from { opacity: 0.85; }
  to { opacity: 0; }
`
const dotFly = keyframes`
  0% { transform: translate(32.5px, 0); opacity: 0; }
  10% { opacity: 1; }
  78% { transform: translate(-1.5px, 0); opacity: 1; }
  90% { transform: translate(0, 0) scale(1.14, 0.86); }
  100% { transform: translate(0, 0) scale(1, 1); opacity: 1; }
`
const dotOut = keyframes`
  0% { transform: translate(0, 0); opacity: 1; }
  45% { transform: translate(18px, -6px); opacity: 1; }
  80% { transform: translate(30px, -1px); opacity: 0.2; }
  100% { transform: translate(32.5px, 0); opacity: 0; }
`
const ringGo = keyframes`
  from { opacity: 0.75; transform: scale(0.55); }
  to { opacity: 0; transform: scale(1.9); }
`
const mkShake = keyframes`
  0%, 100% { transform: translateX(0); }
  25% { transform: translateX(-2px); }
  50% { transform: translateX(2px); }
  75% { transform: translateX(-1px); }
`

// ---------------------------------------------------------------- styles

const Root = styled.span<{ $size: number; $disabled?: boolean }>`
  position: relative;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: ${(p) => p.$size}px;
  height: ${(p) => p.$size}px;
  cursor: ${(p) => (p.$disabled ? 'default' : 'pointer')};
  opacity: ${(p) => (p.$disabled ? 0.72 : 1)};
  -webkit-app-region: no-drag;
  border-radius: 8px;
  outline: none;

  &:focus-visible {
    outline: 2px solid var(--color-primary);
    outline-offset: 2px;
  }

  svg {
    display: block;
    overflow: visible;
  }
  svg * {
    transform-box: view-box;
  }

  .mk-cloud circle,
  .mk-cloud rect,
  .mk-cloud path {
    fill: #5c6472;
  }
  .mk-cloud .knock {
    fill: var(--color-background, #ffffff);
  }
  .mk-e rect {
    fill: #c2410c;
  }
  .mk-arcs path {
    fill: none;
    stroke: #c2410c;
    stroke-width: 4;
    stroke-linecap: round;
    transform-origin: 75.5px 48px;
  }
  .mk-dot {
    fill: #f5a623;
    transform-origin: 75.5px 48px;
  }
  .mk-ring {
    fill: none;
    stroke: #f5a623;
    stroke-width: 2;
    transform-origin: 75.5px 48px;
  }

  /* 静息默认 = chatbox（聊天云） */
  .mk-cloud { opacity: 1; }
  .mk-e .rect { opacity: 0; }
  .mk-arcs path { opacity: 0; }
  .mk-dot { opacity: 0; }
  .mk-ring { opacity: 0; }

  &[data-madoka-visual='eureka'] {
    .mk-cloud { opacity: 0; }
    .mk-e .rect { opacity: 1; }
    .mk-dot { opacity: 1; }
  }

  /* ---------- f26 WP4 三态静息（data-eureka-tier 仅三态挂载 → 两态零影响） ---------- */
  &[data-eureka-tier] {
    .mk-cloud { opacity: 0; }
    .mk-e .rect { opacity: 1; }
    .mk-dot { opacity: 1; }
  }
  &[data-eureka-tier='command'] {
    .mk-e rect { fill: #b45309; }
    .mk-dot { fill: #fbbf24; }
  }
  /* 指挥·议会：与指挥区分（紫罗兰，示意「协商」而非「独断」） */
  &[data-eureka-tier='council'] {
    .mk-e rect { fill: #7c3aed; }
    .mk-dot { fill: #a78bfa; }
  }
  &[data-eureka-tier='madness'] {
    .mk-e rect { fill: #9a3412; }
    .mk-dot { fill: #ef4444; }
  }

  .mk-arcs path:nth-child(1) { --d: 380ms; --od: 140ms; }
  .mk-arcs path:nth-child(2) { --d: 520ms; --od: 70ms; }
  .mk-arcs path:nth-child(3) { --d: 660ms; --od: 0ms; }

  @media (prefers-reduced-motion: no-preference) {
    /* ---------- f26 WP4 三态切换中：弧呼吸（档位不变，只表现瞬态） ---------- */
    &[data-madoka-visual='switching'] {
      .mk-arcs path {
        animation-name: ${arcBreath};
        animation-duration: 1600ms;
        animation-timing-function: ease-in-out;
        animation-delay: var(--d);
        animation-fill-mode: none;
        animation-iteration-count: infinite;
      }
    }

    /* ---------- S0+S1：engaging（云退 / E 入 / 三弧入+呼吸循环） ---------- */
    &[data-madoka-visual='engaging'] {
      .mk-cloud {
        animation-name: ${cloudOut};
        animation-duration: 240ms;
        animation-timing-function: cubic-bezier(0.45, 0, 0.9, 0.55);
        animation-fill-mode: forwards;
      }
      .mk-e .axis {
        animation-name: ${axisIn};
        animation-duration: 220ms;
        animation-timing-function: cubic-bezier(0.1, 0.75, 0.3, 1);
        animation-delay: 60ms;
        animation-fill-mode: forwards;
      }
      .mk-e .bar-top {
        animation-name: ${barIn};
        animation-duration: 200ms;
        animation-timing-function: cubic-bezier(0.1, 0.75, 0.3, 1);
        animation-delay: 120ms;
        animation-fill-mode: forwards;
      }
      .mk-e .bar-mid {
        animation-name: ${barIn};
        animation-duration: 200ms;
        animation-timing-function: cubic-bezier(0.1, 0.75, 0.3, 1);
        animation-delay: 170ms;
        animation-fill-mode: forwards;
      }
      .mk-e .bar-bottom {
        animation-name: ${barIn};
        animation-duration: 200ms;
        animation-timing-function: cubic-bezier(0.1, 0.75, 0.3, 1);
        animation-delay: 220ms;
        animation-fill-mode: forwards;
      }
      .mk-arcs path {
        animation-name: ${arcIn}, ${arcBreath};
        animation-duration: 240ms, 1600ms;
        animation-timing-function: cubic-bezier(0.2, 0.7, 0.3, 1), ease-in-out;
        animation-delay: var(--d), calc(var(--d) + 240ms);
        animation-fill-mode: forwards, none;
        animation-iteration-count: 1, infinite;
      }
    }

    /* ---------- S2：arriving（弧收 / 圆飞入 / 落点光环） ---------- */
    &[data-madoka-visual='arriving'] {
      .mk-cloud { opacity: 0; }
      .mk-e .rect { opacity: 1; }
      .mk-arcs path {
        animation-name: ${arcOut};
        animation-duration: 200ms;
        animation-timing-function: ease-in;
        animation-delay: var(--od);
        animation-fill-mode: forwards;
      }
      .mk-dot {
        animation-name: ${dotFly};
        animation-duration: 520ms;
        animation-timing-function: cubic-bezier(0.22, 0.8, 0.3, 1);
        animation-delay: 120ms;
        animation-fill-mode: forwards;
      }
      .mk-ring {
        animation-name: ${ringGo};
        animation-duration: 420ms;
        animation-timing-function: ease-out;
        animation-delay: 560ms;
        animation-fill-mode: forwards;
      }
    }

    /* ---------- R1：leaving（圆飞出） ---------- */
    &[data-madoka-visual='leaving'] {
      .mk-cloud { opacity: 0; }
      .mk-e .rect { opacity: 1; }
      .mk-dot {
        animation-name: ${dotOut};
        animation-duration: 520ms;
        animation-timing-function: cubic-bezier(0.4, 0, 0.55, 1);
        animation-fill-mode: forwards;
      }
    }

    /* ---------- R2：searching（弧入 / 呼吸 / 定长收） ---------- */
    &[data-madoka-visual='searching'] {
      .mk-cloud { opacity: 0; }
      .mk-e .rect { opacity: 1; }
      .mk-arcs path {
        animation-name: ${arcIn}, ${arcBreath}, ${arcOut};
        animation-duration: 240ms, 1600ms, 200ms;
        animation-timing-function: cubic-bezier(0.2, 0.7, 0.3, 1), ease-in-out, ease-in;
        animation-delay: var(--d), calc(var(--d) + 240ms), calc(2200ms + var(--od));
        animation-fill-mode: forwards, none, forwards;
        animation-iteration-count: 1, infinite, 1;
      }
    }

    /* ---------- R3：to-chatbox（E 拆解 / 云入） ---------- */
    &[data-madoka-visual='to-chatbox'] {
      .mk-e .rect { opacity: 1; }
      .mk-cloud {
        opacity: 0;
        animation-name: ${cloudIn};
        animation-duration: 340ms;
        animation-timing-function: ease-out;
        animation-delay: 300ms;
        animation-fill-mode: forwards;
      }
      .mk-e .bar-bottom {
        animation-name: ${barOut};
        animation-duration: 180ms;
        animation-timing-function: ease-in;
        animation-fill-mode: forwards;
      }
      .mk-e .bar-mid {
        animation-name: ${barOut};
        animation-duration: 180ms;
        animation-timing-function: ease-in;
        animation-delay: 60ms;
        animation-fill-mode: forwards;
      }
      .mk-e .bar-top {
        animation-name: ${barOut};
        animation-duration: 180ms;
        animation-timing-function: ease-in;
        animation-delay: 120ms;
        animation-fill-mode: forwards;
      }
      .mk-e .axis {
        animation-name: ${axisOut};
        animation-duration: 200ms;
        animation-timing-function: cubic-bezier(0.45, 0, 0.9, 0.55);
        animation-delay: 140ms;
        animation-fill-mode: forwards;
      }
    }

    /* ---------- 失败回弹（弧停 / E 退云 / 错误红环 / 微抖） ---------- */
    &[data-madoka-visual='error'] {
      animation-name: ${mkShake};
      animation-duration: 240ms;
      animation-timing-function: ease-in-out;

      .mk-e .rect { opacity: 1; }
      .mk-arcs path {
        animation-name: ${arcOut};
        animation-duration: 200ms;
        animation-timing-function: ease-in;
        animation-fill-mode: forwards;
      }
      .mk-e .bar-bottom,
      .mk-e .bar-mid,
      .mk-e .bar-top {
        animation-name: ${barOut};
        animation-duration: 150ms;
        animation-timing-function: ease-in;
        animation-delay: 120ms;
        animation-fill-mode: forwards;
      }
      .mk-e .axis {
        animation-name: ${axisOut};
        animation-duration: 170ms;
        animation-timing-function: cubic-bezier(0.45, 0, 0.9, 0.55);
        animation-delay: 240ms;
        animation-fill-mode: forwards;
      }
      .mk-cloud {
        opacity: 0;
        animation-name: ${cloudIn};
        animation-duration: 300ms;
        animation-timing-function: ease-out;
        animation-delay: 380ms;
        animation-fill-mode: forwards;
      }
      .mk-ring {
        stroke: #e5484d;
        animation-name: ${ringGo};
        animation-duration: 380ms;
        animation-timing-function: ease-out;
        animation-delay: 300ms;
        animation-fill-mode: forwards;
      }
    }
  }

  /* ---------- reduced-motion：交叉淡入降级（无循环 / 无飞行） ---------- */
  @media (prefers-reduced-motion: reduce) {
    .mk-cloud,
    .mk-e .rect,
    .mk-dot,
    .mk-arcs path,
    .mk-ring {
      transition: opacity 160ms ease;
    }
    &[data-madoka-visual='engaging'],
    &[data-madoka-visual='arriving'],
    &[data-madoka-visual='leaving'],
    &[data-madoka-visual='searching'] {
      .mk-cloud { opacity: 0; }
      .mk-e .rect { opacity: 1; }
    }
    &[data-madoka-visual='arriving'],
    &[data-madoka-visual='eureka'] {
      .mk-dot { opacity: 1; }
    }
    &[data-madoka-visual='to-chatbox'],
    &[data-madoka-visual='error'],
    &[data-madoka-visual='chatbox'] {
      .mk-cloud { opacity: 1; }
    }
  }
`

// ---------------------------------------------------------------- component

const EurekaToggle: FC<EurekaToggleProps> = ({
  value,
  phase,
  disabled = false,
  ariaLabel,
  title,
  size = 32,
  onActivate,
  onTransition
}) => {
  const isThreeState = typeof value === 'string'
  // 两态：沿用 madokaCore.deriveVisual（只读单向依赖）；三态：deriveTierVisual（同一推导形状）。
  const visual = isThreeState
    ? deriveTierVisual(value, phase)
    : deriveVisual(value, phase as MadokaPhase)

  /** 单击：三态前进一档（sage→command→madness→sage）；两态保持原 onActivate 语义。 */
  const activate = useCallback(() => {
    if (disabled) return
    if (typeof value === 'string') {
      onTransition?.(1)
      return
    }
    onActivate?.()
  }, [disabled, onActivate, onTransition, value])

  const handleClick = useCallback(() => {
    activate()
  }, [activate])

  const handleKeyDown = useCallback(
    (e: KeyboardEvent<HTMLSpanElement>) => {
      if (disabled) return
      if (e.key === ' ' || e.key === 'Enter') {
        e.preventDefault()
        activate()
      }
    },
    [activate, disabled]
  )

  return (
    <Root
      role="switch"
      // 两态：aria-checked 严格 = boolean（既有语义不变）；三态：粗粒度近似（真实档位见 data-eureka-tier）
      aria-checked={typeof value === 'boolean' ? value : value !== 'sage'}
      aria-label={ariaLabel}
      aria-disabled={disabled || undefined}
      tabIndex={disabled ? -1 : 0}
      title={title}
      data-madoka-visual={visual}
      data-eureka-tier={isThreeState ? value : undefined}
      $size={size}
      $disabled={disabled}
      onClick={handleClick}
      onKeyDown={handleKeyDown}>
      <svg viewBox="0 0 96 96" width={size} height={size} aria-hidden="true">
        {/* 聊天云（chatbox 端核心图形；三点挖空） */}
        <g className="mk-cloud">
          <circle cx="34" cy="44" r="15" />
          <circle cx="54" cy="38" r="19" />
          <circle cx="68" cy="46" r="13" />
          <rect x="24" y="46" width="52" height="18" rx="9" />
          <path d="M 30 58 L 26 72 L 46 62 Z" />
          <circle className="knock" cx="42" cy="54" r="3" />
          <circle className="knock" cx="54" cy="54" r="3" />
          <circle className="knock" cx="66" cy="54" r="3" />
        </g>
        {/* E（A-sliced-e 几何逐字；过渡期 = 圆不在） */}
        <g className="mk-e">
          <rect className="rect axis" x="14" y="14" width="16" height="68" rx="3" />
          <rect className="rect bar-top" x="38" y="14" width="44" height="16" rx="3" />
          <rect className="rect bar-mid" x="38" y="40" width="26" height="16" rx="3" />
          <rect className="rect bar-bottom" x="38" y="66" width="44" height="16" rx="3" />
        </g>
        {/* 三个信号弧（以圆落点为心、右向开口 ±45°、与 E 零重叠——spec §1.2 几何证明） */}
        <g className="mk-arcs">
          <path d="M 81.16 42.34 A 8 8 0 0 1 81.16 53.66" />
          <path d="M 85.40 38.10 A 14 14 0 0 1 85.40 57.90" />
          <path d="M 89.64 33.86 A 20 20 0 0 1 89.64 62.14" />
        </g>
        <circle className="mk-ring" cx="75.5" cy="48" r="6.5" />
        <circle className="mk-dot" cx="75.5" cy="48" r="6.5" />
      </svg>
    </Root>
  )
}

export default EurekaToggle
