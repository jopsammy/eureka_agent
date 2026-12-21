/**
 * H-13a · 五视图画布。
 *
 * - 布局由 `scene.layoutKind` 决定（orbit / layered / bipartite / timeline / grouped）；
 * - 节点形状/密度随视图与 kind 变化，避免五视图共用同一径向视觉；
 * - 下钻使用**真实指针**三事件：pointerdown → pointerup → click；键盘 Enter/Space 同样可下钻。
 */
import {
  useRef,
  type CSSProperties,
  type KeyboardEvent as ReactKeyboardEvent,
  type MouseEvent as ReactMouseEvent,
  type PointerEvent as ReactPointerEvent
} from 'react'
import styled from 'styled-components'
import { HSG, HSG_FONT } from '../theme'
import type { Scene, SceneNode } from '../scene'

export interface HsgStageProps {
  scene: Scene
  onDrill: (node: SceneNode) => void
  archived?: boolean
}

interface PointerSession {
  pointerId: number
  id: string
  x: number
  y: number
}

interface ArmedSession {
  pointerId: number
  id: string
}

export function HsgStage({ scene, onDrill, archived = false }: HsgStageProps) {
  const pointerRef = useRef<PointerSession | null>(null)
  const armedRef = useRef<ArmedSession | null>(null)
  const { width, height } = scene.size

  const handlePointerDown = (event: ReactPointerEvent<HTMLButtonElement>, node: SceneNode) => {
    if (event.button !== 0) return
    pointerRef.current = {
      pointerId: event.pointerId,
      id: node.id,
      x: event.clientX,
      y: event.clientY
    }
    armedRef.current = null
    event.currentTarget.dataset.hsgPointerState = 'down'
    try {
      event.currentTarget.setPointerCapture(event.pointerId)
    } catch {
      // 合成指针（jsdom）可能无捕获实体；事件仍可驱动。
    }
  }

  const handlePointerUp = (event: ReactPointerEvent<HTMLButtonElement>, node: SceneNode) => {
    const session = pointerRef.current
    if (!session || session.pointerId !== event.pointerId || session.id !== node.id) {
      event.currentTarget.dataset.hsgPointerState = 'up-miss'
      return
    }
    const moved = Math.hypot(event.clientX - session.x, event.clientY - session.y)
    if (moved <= 10) {
      armedRef.current = { pointerId: event.pointerId, id: node.id }
      event.currentTarget.dataset.hsgPointerArmed = 'true'
    }
    event.currentTarget.dataset.hsgPointerState = 'up'
    try {
      if (event.currentTarget.hasPointerCapture?.(event.pointerId)) {
        event.currentTarget.releasePointerCapture(event.pointerId)
      }
    } catch {
      // 忽略捕获释放失败。
    }
  }

  const handlePointerCancel = (event: ReactPointerEvent<HTMLButtonElement>) => {
    pointerRef.current = null
    armedRef.current = null
    event.currentTarget.dataset.hsgPointerState = 'cancel'
  }

  const handleClick = (event: ReactMouseEvent<HTMLButtonElement>, node: SceneNode) => {
    const armed = armedRef.current
    // 键盘 Enter/Space 在 onKeyDown 处理；detail=0 的合成 click 也允许键盘路径。
    if (event.detail !== 0 && (!armed || armed.id !== node.id)) {
      return
    }
    if (armed) {
      delete event.currentTarget.dataset.hsgPointerArmed
    }
    armedRef.current = null
    pointerRef.current = null
    onDrill(node)
  }

  const handleKeyDown = (event: ReactKeyboardEvent<HTMLButtonElement>, node: SceneNode) => {
    if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault()
      onDrill(node)
    }
  }

  return (
    <Stage
      data-hsg-stage="true"
      data-hsg-view={scene.view}
      data-hsg-layout={scene.layoutKind}
      data-hsg-archived={archived ? 'true' : 'false'}
      data-hsg-view-error={scene.error ? scene.error.kind : undefined}>
      <Svg
        data-hsg-edges="true"
        viewBox={`0 0 ${width} ${height}`}
        preserveAspectRatio="none"
        aria-hidden="true">
        {scene.edges.map((edge) => (
          <line
            key={edge.id}
            data-hsg-edge="true"
            data-hsg-edge-kind={edge.kind}
            data-hsg-edge-dashed={edge.dashed ? 'true' : 'false'}
            data-hsg-edge-highlight={edge.highlight ? 'true' : 'false'}
            x1={edge.x1}
            y1={edge.y1}
            x2={edge.x2}
            y2={edge.y2}
            className={[
              'hsg-edge',
              `hsg-edge-${edge.kind}`,
              edge.dashed ? 'is-dashed' : '',
              edge.highlight ? 'is-highlight' : ''
            ]
              .filter(Boolean)
              .join(' ')}
          />
        ))}
      </Svg>

      {scene.nodes.map((node) => {
        const geometry = nodeGeometry(scene.view, node)
        const style = {
          left: `${node.x}px`,
          top: `${node.y}px`,
          width: `${geometry.width}px`,
          height: `${geometry.height}px`,
          '--hsg-node-color': node.fill,
          '--hsg-node-alpha': String(node.opacity)
        } as CSSProperties
        return (
          <NodeButton
            key={node.id}
            type="button"
            style={style}
            data-hsg-node={node.id}
            data-hsg-node-kind={node.kind}
            data-hsg-node-shape={geometry.shape}
            data-hsg-node-selected={node.selected ? 'true' : 'false'}
            data-hsg-node-critical={node.critical ? 'true' : 'false'}
            data-hsg-node-conflict={node.conflict ? 'true' : 'false'}
            data-hsg-node-rollback={node.rollback ? 'true' : 'false'}
            data-hsg-node-pulse={node.pulse ? 'true' : 'false'}
            data-hsg-node-archived={archived ? 'true' : 'false'}
            aria-label={`${archived ? '已归档 · ' : ''}${node.kindLabel} ${node.label}`}
            title={`${archived ? '已归档（非活跃）· ' : ''}${node.kindLabel} ${node.label}`}
            onPointerDown={(event) => handlePointerDown(event, node)}
            onPointerUp={(event) => handlePointerUp(event, node)}
            onPointerCancel={handlePointerCancel}
            onClick={(event) => handleClick(event, node)}
            onKeyDown={(event) => handleKeyDown(event, node)}
            className={[
              'hsg-node',
              `hsg-node-${node.kind}`,
              node.selected ? 'is-selected' : '',
              node.conflict ? 'is-conflict' : '',
              node.rollback ? 'is-rollback' : '',
              node.critical ? 'is-critical' : '',
              node.pulse ? 'is-pulse' : ''
            ]
              .filter(Boolean)
              .join(' ')}>
            <NodeLabel data-hsg-node-label={node.label}>{node.label}</NodeLabel>
          </NodeButton>
        )
      })}

      {archived ? (
        <ArchiveWatermark data-hsg-archive-watermark="true">
          ARCHIVED · 非活跃（只读）
        </ArchiveWatermark>
      ) : null}

      {scene.error ? (
        <ViewError role="alert" data-hsg-view-error="true">
          <strong>{scene.error.message}</strong>
          <span>该视图未提供或数据结构异常。请切换到其它可用视图恢复；界面不会保留旧视图。</span>
          {scene.error.detail ? <code>{scene.error.detail}</code> : null}
        </ViewError>
      ) : null}

      {scene.empty.is ? (
        <EmptyState data-hsg-empty="true">{scene.empty.text || '当前无簇'}</EmptyState>
      ) : null}
    </Stage>
  )
}

function nodeGeometry(
  view: Scene['view'],
  node: SceneNode
): { width: number; height: number; shape: string } {
  if (view === 'task') {
    return { width: Math.max(84, node.r * 4.2), height: 26, shape: 'card' }
  }
  if (view === 'evidence') {
    if (isEvidenceKind(node.kind)) {
      return { width: Math.max(26, node.r * 2.2), height: Math.max(26, node.r * 2.2), shape: 'diamond' }
    }
    return { width: Math.max(70, node.r * 3.6), height: 24, shape: 'capsule' }
  }
  if (view === 'time') {
    return { width: 92, height: 20, shape: 'tick' }
  }
  if (view === 'responsibility') {
    return { width: 104, height: 26, shape: 'owner' }
  }
  if (node.kind === 'cluster') {
    return { width: node.r * 2.4, height: node.r * 2.4, shape: 'gem' }
  }
  return { width: node.r * 2, height: node.r * 2, shape: 'gem' }
}

function isEvidenceKind(kind: string): boolean {
  return kind === 'evidence' || kind === 'evidence_missing' || kind === 'anchor_ref'
}

const Stage = styled.div`
  position: relative;
  flex: 1 1 auto;
  min-height: 0;
  overflow: hidden;
  border-radius: 16px;
  border: 1px solid ${HSG.panelBorder};
  background:
    radial-gradient(700px 420px at 50% 45%, rgba(70, 100, 220, 0.13), transparent 65%),
    rgba(6, 10, 24, 0.72);
  font-family: ${HSG_FONT};

  &::before {
    content: '';
    position: absolute;
    inset: 0;
    background-image:
      radial-gradient(1px 1px at 12% 22%, rgba(255, 255, 255, 0.75), transparent),
      radial-gradient(1px 1px at 28% 72%, rgba(255, 255, 255, 0.5), transparent),
      radial-gradient(1.4px 1.4px at 66% 18%, rgba(190, 210, 255, 0.8), transparent),
      radial-gradient(1px 1px at 82% 64%, rgba(255, 255, 255, 0.55), transparent),
      radial-gradient(1px 1px at 44% 44%, rgba(255, 255, 255, 0.4), transparent);
    opacity: 0.62;
    pointer-events: none;
  }

  &[data-hsg-view='task']::before,
  &[data-hsg-view='responsibility']::before {
    background-image:
      linear-gradient(rgba(120, 150, 235, 0.08) 1px, transparent 1px),
      linear-gradient(90deg, rgba(120, 150, 235, 0.08) 1px, transparent 1px);
    background-size: 56px 56px;
  }

  &[data-hsg-view='time']::before {
    background-image: linear-gradient(0deg, rgba(245, 158, 11, 0.1) 1px, transparent 1px);
    background-size: 100% 25%;
    opacity: 0.9;
  }

  .hsg-edge {
    stroke: rgba(140, 165, 235, 0.3);
    stroke-width: 1.1;
  }
  .hsg-edge-part_of {
    stroke: rgba(140, 165, 235, 0.34);
  }
  .hsg-edge-evidences {
    stroke: rgba(74, 222, 128, 0.45);
  }
  .hsg-edge-owned_by {
    stroke: rgba(255, 255, 255, 0.24);
    stroke-dasharray: 3 4;
  }
  .hsg-edge-at_time {
    stroke: rgba(138, 180, 255, 0.3);
    stroke-dasharray: 2 5;
  }
  .hsg-edge-rollback {
    stroke: ${HSG.rollback};
    stroke-width: 1.8;
  }
  .hsg-edge.is-dashed {
    stroke-dasharray: 5 5;
    stroke: rgba(248, 113, 113, 0.58);
  }
  .hsg-edge.is-highlight {
    stroke-width: 2;
    filter: drop-shadow(0 0 4px rgba(248, 113, 113, 0.55));
  }
`

const Svg = styled.svg`
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
`

const NodeButton = styled.button`
  position: absolute;
  transform: translate(-50%, -50%);
  display: grid;
  place-items: center;
  padding: 0;
  border: 0;
  cursor: pointer;
  color: ${HSG.text};
  background: radial-gradient(
    circle at 32% 28%,
    rgba(255, 255, 255, 0.95) 0%,
    var(--hsg-node-color) 30%,
    color-mix(in srgb, var(--hsg-node-color) 55%, #050813) 78%,
    rgba(5, 8, 19, 0.2) 100%
  );
  opacity: var(--hsg-node-alpha, 0.8);
  border-radius: 50%;
  box-shadow: 0 0 calc(8px + var(--hsg-node-alpha, 0.6) * 16px)
    color-mix(in srgb, var(--hsg-node-color) 55%, transparent);
  z-index: 2;
  transition: transform 120ms ease, box-shadow 160ms ease;
  overflow: hidden;

  &[data-hsg-node-shape='card'] {
    border-radius: 7px;
    background: linear-gradient(
      100deg,
      color-mix(in srgb, var(--hsg-node-color) 30%, #0b1226),
      rgba(10, 17, 36, 0.94)
    );
    border: 1px solid color-mix(in srgb, var(--hsg-node-color) 55%, transparent);
    box-shadow: 0 6px 18px rgba(0, 0, 0, 0.35);
  }
  &[data-hsg-node-shape='capsule'] {
    border-radius: 999px;
    background: linear-gradient(
      100deg,
      rgba(30, 48, 92, 0.94),
      color-mix(in srgb, var(--hsg-node-color) 18%, #0b1226)
    );
    border: 1px solid color-mix(in srgb, var(--hsg-node-color) 45%, transparent);
  }
  &[data-hsg-node-shape='diamond'] {
    border-radius: 0;
    clip-path: polygon(50% 0%, 100% 50%, 50% 100%, 0% 50%);
  }
  &[data-hsg-node-shape='tick'] {
    border-radius: 4px;
    background: linear-gradient(90deg, color-mix(in srgb, var(--hsg-node-color) 50%, #0b1226), rgba(10, 17, 36, 0.9));
    border-left: 2px solid var(--hsg-node-color);
  }
  &[data-hsg-node-shape='owner'] {
    border-radius: 9px 9px 14px 14px;
    background: linear-gradient(
      160deg,
      color-mix(in srgb, var(--hsg-node-color) 24%, #0b1226),
      rgba(10, 17, 36, 0.94)
    );
    border: 1px solid color-mix(in srgb, var(--hsg-node-color) 50%, transparent);
  }

  &:hover {
    transform: translate(-50%, -50%) scale(1.08);
    z-index: 4;
  }
  &:focus-visible {
    outline: 2px solid #fff;
    outline-offset: 3px;
  }
  &.is-selected {
    outline: 2px solid rgba(255, 255, 255, 0.9);
    outline-offset: 3px;
    z-index: 5;
  }
  &.is-critical {
    box-shadow: 0 0 15px rgba(248, 113, 113, 0.75);
  }
  &.is-conflict {
    outline: 2px dashed ${HSG.conflict};
    outline-offset: 3px;
  }
  &.is-rollback {
    outline: 2px dotted ${HSG.rollback};
    outline-offset: 4px;
  }
  &.is-pulse {
    animation: hsg-pulse 1.8s ease-in-out infinite;
  }

  @keyframes hsg-pulse {
    0%,
    100% {
      box-shadow: 0 0 8px color-mix(in srgb, var(--hsg-node-color) 45%, transparent);
    }
    50% {
      box-shadow: 0 0 22px color-mix(in srgb, var(--hsg-node-color) 85%, transparent);
    }
  }

  @media (prefers-reduced-motion: reduce) {
    &.is-pulse {
      animation: none;
    }
    transition: none;
  }
`

const NodeLabel = styled.span`
  position: relative;
  z-index: 1;
  max-width: 100%;
  padding: 0 5px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 10px;
  color: rgba(230, 236, 255, 0.94);
  text-shadow: 0 1px 3px #000;
  pointer-events: none;
`

const ArchiveWatermark = styled.div`
  position: absolute;
  top: 10px;
  left: 12px;
  z-index: 5;
  padding: 3px 9px;
  border: 1px solid rgba(251, 191, 36, 0.5);
  border-radius: 999px;
  background: rgba(20, 18, 8, 0.82);
  color: ${HSG.warn};
  font-family: ${HSG_FONT};
  font-size: 9.5px;
  letter-spacing: 0.08em;
  pointer-events: none;
`

const ViewError = styled.div`
  position: absolute;
  top: 52px;
  left: 50%;
  transform: translateX(-50%);
  z-index: 6;
  display: grid;
  gap: 3px;
  width: min(520px, 86%);
  padding: 10px 12px;
  border: 1px solid rgba(248, 113, 113, 0.55);
  border-radius: 10px;
  background: rgba(70, 18, 30, 0.9);
  color: #ffd9df;
  font-size: 12px;

  strong {
    color: ${HSG.critical};
    font-size: 13px;
  }
  span {
    opacity: 0.86;
  }
  code {
    font-family: ${HSG_FONT};
    font-size: 10px;
    opacity: 0.65;
    word-break: break-all;
  }
`

const EmptyState = styled.div`
  position: absolute;
  inset: 0;
  display: grid;
  place-items: center;
  color: ${HSG.muted};
  font-size: 13px;
`
