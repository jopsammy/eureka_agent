/**
 * R9 T1 · P-1（2026-10-27）：intent ghost overlay 立方体（**不是** VM 节点）。
 *
 * 视觉（CP-V §3.1 / §9，SUP-R9-03 定稿）：
 * - 复用既有 `requested` 状态几何（hollow + 虚线棱边；虚线是状态几何，不是装饰）；
 * - opacity **0.35**（固定）、`scale 0.98`、无高光 / 无呼吸 / 无外环弧；
 * - 虚线棱边在 `prefers-reduced-motion: no-preference` 下缓慢流动（1.2s）；
 * - **不可点击**：整层 `pointer-events: none`（含 Cube 内部面），无事件处理器。
 *
 * DOM 锚点（CP-V §8.1）：`data-r9-ghost="1"` / `data-r9-intent-key` /
 * `data-r9-ghost-visibility`（只取 visible / removing；hidden 不渲染）。
 *
 * r6（2026-11-03，人类裁决 B）：**撤回第三态**。ghost 在被真实节点替换前始终以
 * `data-r9-ghost="1"` 渲染；overlap/hold 由 `ClusterTreeIso` 的延续记录驱动，
 * 本组件不再输出 `data-r9-swap-ghost` / `data-r9-swap-mode`（真实节点标记在 Canvas 上）。
 */
import styled, { keyframes } from 'styled-components'
import { useEffect, useState } from 'react'

import { Cube, CUBE_DRAW_SCALE, G4_TOKENS } from './CubeNode'
import { GHOST_HOVER_COPY, GHOST_HOVER_COPY_CYCLE_MS, type IntentGhostVM } from './intentGhosts'

export interface ClusterIntentGhostProps {
  ghost: IntentGhostVM
  /** 世界坐标 x（父锚点 + slot 偏移，由 ClusterTreeIso 计算）。 */
  x: number
  /** 世界坐标 y。 */
  y: number
  /** 子立方体世界边长基数（缺省 26）；实际绘制按 `CUBE_DRAW_SCALE` 收缩。 */
  baseL?: number
  /** hover 轮播周期（ms）；缺省 `GHOST_HOVER_COPY_CYCLE_MS`（仅测试/标定覆盖）。 */
  copyCycleMs?: number
  /** 测试注入：强制 reduced-motion 语义（真实环境取 `matchMedia`）。 */
  reducedMotionOverride?: boolean
}

/** 由 Iso 计算好的 ghost 放置信息（Canvas 在 World 内按世界坐标渲染）。 */
export interface IntentGhostPlacement {
  ghost: IntentGhostVM
  x: number
  y: number
  baseL: number
}

const ghostDashFlow = keyframes`
  from { stroke-dashoffset: 0; }
  to { stroke-dashoffset: -8; }
`

const ghostCopyIn = keyframes`
  from { opacity: 0; }
  to { opacity: 1; }
`

const prefersReducedMotion = (): boolean => {
  if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') return false
  try {
    return window.matchMedia('(prefers-reduced-motion: reduce)').matches
  } catch {
    return false
  }
}

const positiveCycle = (value: number | undefined): number =>
  typeof value === 'number' && Number.isFinite(value) && value > 0 ? value : GHOST_HOVER_COPY_CYCLE_MS

export const ClusterIntentGhost = ({
  ghost,
  x,
  y,
  baseL = 26,
  copyCycleMs,
  reducedMotionOverride
}: ClusterIntentGhostProps) => {
  const [hovered, setHovered] = useState(false)
  const [copyIndex, setCopyIndex] = useState(0)
  const reduced = reducedMotionOverride ?? prefersReducedMotion()
  const cycleMs = positiveCycle(copyCycleMs)

  useEffect(() => {
    if (!hovered || reduced) {
      setCopyIndex(0)
      return
    }
    const timer = setInterval(() => {
      setCopyIndex((index) => (index + 1) % GHOST_HOVER_COPY.length)
    }, cycleMs)
    return () => clearInterval(timer)
  }, [cycleMs, hovered, reduced])

  // hidden 期不渲染 DOM（CP-V §8.1：`data-r9-ghost-visibility` 只允许 visible / removing）。
  if (ghost.visibility === 'hidden') return null

  const edge = (Number.isFinite(baseL) && baseL > 0 ? baseL : 26) * CUBE_DRAW_SCALE
  const childKernel = ghost.intentKey.slice(ghost.intentKey.indexOf(':') + 1)
  const copy = GHOST_HOVER_COPY[copyIndex] ?? GHOST_HOVER_COPY[0]

  return (
    <GhostWrap
      $x={x}
      $y={y}
      $removing={ghost.visibility === 'removing'}
      data-r9-ghost="1"
      data-r9-intent-key={ghost.intentKey}
      data-r9-ghost-visibility={ghost.visibility}
      data-r9-intent-child-kernel={childKernel}
      data-r9-ghost-removal={ghost.removal ?? undefined}
      aria-hidden="true"
      data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterIntentGhost.tsx:GhostWrap"
    >
      <GhostHitArea
        $edge={edge}
        data-r9-ghost-hover-hit="1"
        aria-hidden="true"
        onMouseEnter={() => setHovered(true)}
        onMouseLeave={() => setHovered(false)}
        data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterIntentGhost.tsx:GhostHitArea"
      />
      <Cube state="requested" edge={edge} />
      {hovered ? (
        <GhostCopy
          $edge={edge}
          $reduced={reduced}
          data-r9-ghost-hover="1"
          data-r9-ghost-copy-index={String(copyIndex)}
          data-r9-ghost-copy={copy}
          data-r9-ghost-copy-static={reduced ? '1' : undefined}
          data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterIntentGhost.tsx:GhostCopy"
        >
          {copy}
        </GhostCopy>
      ) : null}
    </GhostWrap>
  )
}

export default ClusterIntentGhost

const GhostWrap = styled.div<{ $x: number; $y: number; $removing: boolean }>`
  position: absolute;
  left: ${(p) => p.$x}px;
  top: ${(p) => p.$y}px;
  z-index: 1;
  width: 0;
  height: 0;
  opacity: ${(p) => (p.$removing ? 0 : 0.35)};
  transform: scale(0.98);
  transform-origin: 0 0;
  transition: opacity ${(p) => (p.$removing ? '120ms' : '0ms')} linear;
  pointer-events: none;
  cursor: default;
  color: ${G4_TOKENS.ink};

  /* 不可点击：Cube 内部面默认 pointer-events:auto，必须一并压掉。 */
  & *,
  & svg,
  & polygon {
    pointer-events: none !important;
    cursor: default !important;
  }

  /* 唯一可交互面 = hover 命中区（仍无 onClick；仅 mouseenter/leave）。 */
  & > [data-r9-ghost-hover-hit='1'] {
    pointer-events: auto !important;
    cursor: default;
  }

  & > svg {
    filter: none;
    transform: none;
  }

  @media (prefers-reduced-motion: no-preference) {
    & > svg polygon {
      animation: ${ghostDashFlow} 1.2s linear infinite;
    }
  }

  @media (prefers-reduced-motion: reduce) {
    transition: none;
  }
`

/**
 * hover 命中区：覆盖立方体投影包围盒的唯一可交互面。
 * **不是按钮**（无 role / tabIndex / onClick）；只提供 mouseenter / mouseleave。
 */
const GhostHitArea = styled.div<{ $edge: number }>`
  position: absolute;
  left: ${(p) => -1.1 * p.$edge}px;
  top: ${(p) => -1.6 * p.$edge}px;
  z-index: 2;
  width: ${(p) => 2.2 * p.$edge}px;
  height: ${(p) => 2.2 * p.$edge}px;
  background: transparent;
  pointer-events: auto;
`

/** hover 轮播文案：贴在立方体右侧；reduced-motion ⇒ 无淡入（仅静态首条）。 */
const GhostCopy = styled.div<{ $edge: number; $reduced: boolean }>`
  position: absolute;
  left: ${(p) => 1.15 * p.$edge}px;
  top: ${(p) => -1.3 * p.$edge}px;
  z-index: 3;
  max-width: 180px;
  padding: 3px 7px;
  border: 1px solid ${G4_TOKENS.lineStrong};
  border-radius: 6px;
  background: ${(p) => (p.$reduced ? G4_TOKENS.raised : G4_TOKENS.raised2)};
  box-shadow: 0 2px 6px rgba(90, 74, 52, 0.14);
  color: ${G4_TOKENS.ink};
  font-size: 10.5px;
  line-height: 1.35;
  white-space: normal;
  word-break: break-word;
  pointer-events: none;
  animation: ${(p) => (p.$reduced ? 'none' : ghostCopyIn)} 180ms linear;
`
