/**
 * f27 WP-B（R4-0 纯结构拆分 2026-10-23）→ W1-β / G4 / R4-1（立方体状态语法 2026-10-24）：单节点立方体渲染。
 *
 * 唯一视觉基线：`test_reports/f27/redesign/v10.3-frozen/index.html`（只读冻结样张）。
 * - 每个节点只用 `polygon` / `path` / `ellipse`；节点内 `<rect>` = 0；
 * - 无图例 / 托盘 / 状态镜 / glyph / 角色 Icon / StateDot / 字母徽标 / 白框；
 * - 9 态只经材质（fill-opacity / filter）、几何（真实缺角 / 右面缺失）、光照（sweep / orbit / 呼吸）
 *   与接地影（solid / diffuse / broken / dashed）表达；6 桶由 `bucketOfState` 派生，组件不另立映射；
 * - `betaFor()` 恒 1：体高不随缩放 / LOD / 状态变化（冻结 `index.html:1174-1178`）；
 * - 一次性动画 `animation-iteration-count: 1`；`prefers-reduced-motion: reduce` 全停且不产粒子。
 *
 * 导出面（R4-2 起由 Canvas 消费，签名稳定）：`G4_TOKENS` / `edgeStyleOf` / `isFreshState` /
 * `cubeGeometryOf` / `Cube`。
 *
 * R5 V10.3 视觉对齐（f27 r5 叶 L3 `cube-parity`）：新增可选 `g3`，根 / depth1 节点在立方体 SVG 内、
 * 接地影之前渲染 G3 菱形 slot + 深槽 + 土壤椭圆 + 两条根须（冻结样张 `index.html:1478-1487`）；
 * 固定 62×20px 金色 `SolverRing` 已删除（样张无此语义，改由上述 G3 地面系统承载）。
 */
import { memo, useId } from 'react'
import styled, { keyframes } from 'styled-components'

import { betaFor } from '../domain/clusterIsoGeometry'
import { r12Mark } from '../domain/r12Marks'
import type { SubagentState } from '../domain/state'
import type { RootPhase } from './rootPhase'

/**
 * 沙色 token（唯一来源，逐字取自冻结样张 `index.html:16-34` 的 `body[data-theme="sand"]`）。
 * 组件一律 import 本常量，不得就地另立色值；深色旧 token（#0b0b0c / #e8e4dc / #8a857c /
 * #8fa3c8）自 V10.3 起退役。
 */
export const G4_TOKENS = {
  stage1: '#F3ECDF',
  stage2: '#E8DDCA',
  stageSolid: '#EDE4D4',
  top: '#EADDC8',
  left: '#CDBB9F',
  right: '#F7F0E4',
  ink: '#3B352B',
  inkSoft: '#4A4337',
  muted: '#6F6455',
  faint: '#8F8270',
  line: 'rgba(90,74,52,.17)',
  lineStrong: 'rgba(90,74,52,.30)',
  /** 样张 `index.html:31` 的画布局部 token（R4-2 stage 背景消费；add-only 补入，防双源漂移） */
  grid: 'rgba(90,74,52,.045)',
  pool: 'rgba(180,118,47,.10)',
  raised: 'rgba(120,96,64,.075)',
  raised2: 'rgba(120,96,64,.13)',
  panel: '#2D2821',
  panel2: '#373127',
  panelInk: '#F2E9DA',
  panelMuted: '#B9AC97',
  panelLine: 'rgba(231,219,197,.16)',
  shadow: '#5A4A34',
  halo: 'rgba(237,228,212,.90)',
  amber: '#B4762F',
  amberSoft: '#C99A5A',
  amberDeep: '#8E5A22',
  rust: '#A5543E',
  rustDeep: '#8A4A3A',
  ok: '#54724F',
  danger: '#A5543E',
  branchA: '#5F7F99',
  branchB: '#7E8A5E',
  branchC: '#9C7B66',
  branchD: '#5F8A7A',
  soil: '#8F7552',
  slot: '#B7A07A',
  slotDeep: '#9E8661'
} as const

/**
 * 绘制缩放（f27 R5 P0 #4 / §2.5）：**只缩绘制尺寸与命中框**，不动 `ISO_SLOT_FACTOR` /
 * `ISO_DEPTH_FACTOR` / `worldL` / fit 公式。相邻可见面因此出现净空，且命中框不再重叠。
 * Canvas 以 `point.worldL * CUBE_DRAW_SCALE` 作为本组件的 `edge`。
 */
export const CUBE_DRAW_SCALE = 0.9

export type CubeEdgeStyle = 'dashed' | 'solid'
export type CubeMaterial = 'solid' | 'hollow' | 'frost' | 'stone' | 'faded' | 'open'
export type CubeCut = 'failed-left' | 'cancelled-right' | 'open'
export type CubeCutFace = 'left' | 'right'
export type CubeAnimation = 'riseIn' | 'settleIn' | 'settleDown'

/**
 * 立方体状态几何/材质/动画标记（9 态唯一派生；Canvas 用它在节点根写入
 * `data-body-ratio` / `data-edge-style`，R4-2 接入）。签名稳定，供后续叶调用。
 */
export interface CubeGeometrySpec {
  state: SubagentState
  edgeStyle: CubeEdgeStyle
  cut: CubeCut | null
  cutFace: CubeCutFace | null
  material: CubeMaterial
  animation: CubeAnimation | null
  sweep: boolean
  orbit: boolean
  bodyRatio: 1
}

/** 边样式：unknown / requested 为虚线，其余实线（组契约 §三）。 */
export const edgeStyleOf = (state: SubagentState): CubeEdgeStyle =>
  state === 'unknown' || state === 'requested' ? 'dashed' : 'solid'

/** 一次性入场的状态族（spawning / settling / 终态沉降）——`data-fresh="1"` 的派生源。 */
export const isFreshState = (state: SubagentState): boolean =>
  state === 'spawning' || state === 'settling' || state === 'failed' || state === 'cancelled'

/** 9 态 → 几何/材质/光照/接地影标记（组契约 §三逐条落点）。 */
export const cubeGeometryOf = (state: SubagentState): CubeGeometrySpec => {
  const base: CubeGeometrySpec = {
    state,
    edgeStyle: edgeStyleOf(state),
    cut: null,
    cutFace: null,
    material: 'solid',
    animation: null,
    sweep: false,
    orbit: false,
    bodyRatio: 1
  }
  switch (state) {
    case 'requested':
      return { ...base, material: 'hollow' }
    case 'spawning':
      return { ...base, animation: 'riseIn' }
    case 'running':
      return { ...base, sweep: true, orbit: true }
    case 'settling':
      return { ...base, animation: 'settleIn', sweep: true, orbit: true }
    case 'blocked':
      return { ...base, material: 'frost' }
    case 'succeeded':
      return { ...base, material: 'solid' }
    case 'failed':
      return { ...base, cut: 'failed-left', cutFace: 'left', material: 'stone', animation: 'settleDown' }
    case 'cancelled':
      return { ...base, cut: 'cancelled-right', cutFace: 'right', material: 'faded', animation: 'settleDown' }
    case 'unknown':
      return { ...base, cut: 'open', material: 'open' }
    default:
      return base
  }
}

type Point = readonly [number, number]

const round = (value: number): number => Math.round(value * 100) / 100
const pt = (point: Point): string => `${round(point[0])},${round(point[1])}`
const pointsOf = (points: Point[]): string => points.map(pt).join(' ')

/** 冻结样张 `cubeMarkup` 的 9 态面透明度（requested / unknown / spawning / cancelled 例外，其余实心）。 */
const faceOpacityOf = (state: SubagentState): number => {
  if (state === 'requested') return 0.2
  if (state === 'unknown') return 0.28
  if (state === 'spawning') return 0.55
  if (state === 'cancelled') return 0.78
  return 1
}

/**
 * 圆周弧起始相位：**只由 nodeId 哈希决定**，不混入渲染时刻。
 *
 * 历史缺陷（f27 R5 人类第 3 条）：每次 render 都把 `performance.now()` 加进相位，
 * 节点频繁重渲染 ⇒ `animationDelay` 字符串变化 ⇒ CSS 动画相位跳变/重启，看起来「断断续续」。
 * 稳定相位保证同一节点跨 render 的 animationDelay 逐字一致（动画只按自身 6.2s 周期推进）。
 */
export const orbitDelayOf = (nodeId?: string): string => {
  const seed = Array.from(String(nodeId ?? '')).reduce((acc, ch) => acc + ch.charCodeAt(0), 0)
  const offsetMs = (Math.imul(seed, 2654435761) >>> 0) % 6200
  return `${(-(offsetMs / 1000)).toFixed(3)}s`
}

const CubeImpl = ({
  state,
  size = 22,
  edge,
  root = false,
  g3 = false,
  nodeId,
  rootPhase
}: {
  state: SubagentState
  size?: number
  /**
   * 立方体世界边长（V10.3 `worldL`；R5 视觉还原新增，优先级高于 size）。
   * 传 edge 时节点原点 = 立方体接地底心（BB），与样张 `cubeMarkup` 的 L 口径一致。
   */
  edge?: number
  root?: boolean
  /**
   * G3 地面语义（根 / depth1 节点为 true，由 Canvas 传入）。
   * 仅 `g3 && L >= 14` 时在立方体 SVG 内、接地影之前渲染 slot / 深槽 / 土壤 / 根须
   * （冻结样张 `index.html:1478-1487`）；其余节点不渲染。
   */
  g3?: boolean
  /** 节点 id（用于环绕弧相位；R4-2 由 Canvas 传入，缺省为统一相位） */
  nodeId?: string
  /**
   * R9 r4 根相位（**仅根节点**由 Canvas 传入；非根一律 undefined）。
   * `preparing` ⇒ 根立方体呼吸（SUP-R9-01，振幅 ×1.30），只影响呈现，
   * 不改 `data-iso-state` / VM / 六桶。
   */
  rootPhase?: RootPhase
}) => {
  // F34-R12 只读插桩
  r12Mark('cube_start')
  const geometry = cubeGeometryOf(state)
  const fresh = isFreshState(state)
  const edgeStyle = geometry.edgeStyle
  /**
   * CP-V ③-01 / SUP-R9-01（r4 人类裁定 A；r4b 口径修正）：根 preparing 呼吸。
   * 振幅算式（设计正本 `CP_V_ERRATA.md:102`「只复用既有 running 呼吸参数」）：
   * running 呼吸基准 = `g4BreatheRight` 的 `1 − 0.92 = 0.08`；×1.30 = **0.104**；
   * 低位 = `1 − 0.104 = 0.896`（见 `g4RootBreathe`，fill-opacity 通道）。
   * 复用既有 running 呼吸时长/缓动（3.2s ease-in-out infinite）与既有 `.iso-right`；
   * 无几何新增、无外环弧、无第二指示器、无 transform/scale。
   */
  const rootPreparing = root === true && rootPhase === 'preparing'
  // 相位种子：优先真实节点 id（R4-2 由 Canvas 传入）；未传时用 React 实例 id 保证逐节点错落，
  // 同一 key 重建仍是同一实例 ⇒ 相位不闪回。
  const instanceId = useId()
  const phaseSeed = nodeId ?? instanceId

  // R5：edge = 世界边长 L（样张口径）；旧调用方仅传 size 时保持 size*0.9 兼容。
  const L = edge && Number.isFinite(edge) && edge > 0 ? edge : size * 0.9
  const H = betaFor(state) * L
  const boxW = 2.2 * L
  const boxH = 2.2 * L
  // 接地底心 BB = (cx, cy + .5L) = (1.1L, 2.1L)；SVG 左上 = (-1.1L, -1.6L) ⇒ BB 落在节点原点。
  const cx = 1.1 * L
  const cy = 1.6 * L

  const OL: Point = [cx - 0.866 * L, cy - H]
  const OT: Point = [cx, cy - 0.5 * L - H]
  const OR: Point = [cx + 0.866 * L, cy - H]
  const OB: Point = [cx, cy + 0.5 * L - H]
  const BL: Point = [cx - 0.866 * L, cy]
  const BR: Point = [cx + 0.866 * L, cy]
  const BB: Point = [cx, cy + 0.5 * L]

  // 真实缺角：顶面与相邻侧面**一起切**（不是贴片）；failed = 左上，cancelled = 右上。
  const cutOL: Point | null = state === 'failed' ? [OL[0] + 0.3 * L, OL[1] + 0.12 * L] : null
  const cutOR: Point | null = state === 'cancelled' ? [OR[0] - 0.32 * L, OR[1] - 0.02 * L] : null

  const fillOpacity = faceOpacityOf(state)
  const sideStroke =
    state === 'unknown'
      ? { stroke: G4_TOKENS.ink, strokeOpacity: 0.3, strokeWidth: 0.8, strokeDasharray: '2 4' }
      : state === 'requested'
        ? { stroke: G4_TOKENS.ink, strokeOpacity: 0.28, strokeWidth: 0.8, strokeDasharray: '3 3' }
        : {}
  const topStroke =
    state === 'requested'
      ? { stroke: G4_TOKENS.ink, strokeOpacity: 0.36, strokeWidth: 0.9, strokeDasharray: '3 3' }
      : state === 'unknown'
        ? { stroke: G4_TOKENS.ink, strokeOpacity: 0.26, strokeWidth: 0.8, strokeDasharray: '2 4' }
        : {}

  const leftPoints = pointsOf([cutOL ?? OL, OB, BB, BL])
  const rightPoints = pointsOf([OB, cutOR ?? OR, BR, BB])
  const topPoints = pointsOf([cutOL ?? OL, OT, cutOR ?? OR, OB])

  const contactScale = { rx: 0.525 * L, ry: 0.275 * L }

  // G3 地面系统：样张以接地底心为原点（`index.html:1478-1487`）；本 SVG 的原点 = (cx, cy)，
  // 故样张坐标 (x, y) 一律换算为 (cx + x, cy + y)。L < 14 不渲染（样张同口径）。
  const g3Active = g3 && L >= 14
  const g3SlotHalf = 0.86 * L
  const g3SlotDeepHalf = 0.62 * L

  r12Mark('cube_end')
  return (
    <CubeSvg
      width={boxW}
      height={boxH}
      viewBox={`0 0 ${boxW} ${boxH}`}
      $root={root}
      $left={-cx}
      $top={-cy}
      data-iso-state={state}
      data-edge-style={edgeStyle}
      data-body-ratio="1"
      data-fresh={fresh ? '1' : undefined}
      data-cut={geometry.cut ?? undefined}
      data-cut-face={geometry.cutFace ?? undefined}
      data-r9-root-breathing={rootPreparing ? '1' : undefined} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/CubeNode.tsx:254:5:CubeSvg" >
      {/* G3 地面（根 / depth1）：slot + 深槽 + 土壤 + 两条根须，先于接地影绘制。 */}
      {g3Active ? (
        <>
          <path
            className="g3-slot"
            data-role="slot"
            d={`M ${round(cx - g3SlotHalf)} ${round(cy)} L ${round(cx)} ${round(cy - 0.5 * g3SlotHalf)} L ${round(cx + g3SlotHalf)} ${round(cy)} L ${round(cx)} ${round(cy + 0.5 * g3SlotHalf)} Z`}
           data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/CubeNode.tsx:270:11:path" />
          <path
            className="g3-slot-deep"
            data-role="slot-deep"
            d={`M ${round(cx - g3SlotDeepHalf)} ${round(cy)} L ${round(cx)} ${round(cy - 0.5 * g3SlotDeepHalf)} L ${round(cx + g3SlotDeepHalf)} ${round(cy)} L ${round(cx)} ${round(cy + 0.5 * g3SlotDeepHalf)} Z`}
           data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/CubeNode.tsx:275:11:path" />
          <ellipse
            className="g3-soil"
            data-role="soil"
            cx={cx}
            cy={round(cy + 0.1 * L)}
            rx={round(0.7 * L)}
            ry={round(0.24 * L)}
           data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/CubeNode.tsx:280:11:ellipse" />
          <ellipse
            className="g3-soil-front"
            data-role="soil-front"
            cx={cx}
            cy={round(cy + 0.34 * L)}
            rx={round(0.58 * L)}
            ry={round(0.09 * L)}
           data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/CubeNode.tsx:288:11:ellipse" />
          <path
            className="g3-root"
            data-role="roothair"
            d={`M ${round(cx - 0.2 * L)} ${round(cy)} C ${round(cx - 0.42 * L)} ${round(cy + 0.18 * L)} ${round(cx - 0.56 * L)} ${round(cy + 0.32 * L)} ${round(cx - 0.68 * L)} ${round(cy + 0.44 * L)}`}
           data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/CubeNode.tsx:296:11:path" />
          <path
            className="g3-root"
            data-role="roothair"
            d={`M ${round(cx + 0.1 * L)} ${round(cy + 1)} C ${round(cx + 0.3 * L)} ${round(cy + 0.22 * L)} ${round(cx + 0.44 * L)} ${round(cy + 0.34 * L)} ${round(cx + 0.56 * L)} ${round(cy + 0.46 * L)}`}
           data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/CubeNode.tsx:301:11:path" />
        </>
      ) : null}

      {/* 接地影：solid / diffuse(blocked) / broken(failed, unknown) / dashed(requested) */}
      {state === 'requested' ? (
        <ellipse
          data-role="contact"
          className="contact"
          cx={cx}
          cy={cy}
          rx={contactScale.rx}
          ry={contactScale.ry}
          fill="none"
          stroke={G4_TOKENS.ink}
          strokeOpacity={0.32}
          strokeWidth={0.9}
          strokeDasharray="3 3"
         data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/CubeNode.tsx:311:9:ellipse" />
      ) : state === 'unknown' ? (
        <path
          data-role="contact"
          className="contact"
          d={`M ${round(cx - 0.55 * L)} ${round(cy + 3)} A ${round(0.55 * L)} ${round(0.275 * L)} 0 0 1 ${round(cx - 0.12 * L)} ${round(cy + 0.22 * L)} M ${round(cx + 0.12 * L)} ${round(cy + 0.22 * L)} A ${round(0.55 * L)} ${round(0.275 * L)} 0 0 1 ${round(cx + 0.55 * L)} ${round(cy + 3)}`}
          fill="none"
          stroke={G4_TOKENS.shadow}
          strokeWidth={1.1}
          strokeDasharray="4 4"
          opacity={0.55}
         data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/CubeNode.tsx:325:9:path" />
      ) : state === 'blocked' ? (
        <>
          <ellipse
            data-role="contact"
            className="contact-frost"
            cx={round(cx + 0.1 * L)}
            cy={round(cy + 0.22 * L)}
            rx={round(1.12 * L)}
            ry={round(0.56 * L)}
           data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/CubeNode.tsx:337:11:ellipse" />
          <ellipse
            data-role="contact"
            className="contact-frost"
            cx={cx}
            cy={round(cy + 0.06 * L)}
            rx={round(0.58 * L)}
            ry={round(0.29 * L)}
           data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/CubeNode.tsx:345:11:ellipse" />
        </>
      ) : state === 'failed' ? (
        <>
          <ellipse
            data-role="contact"
            className="contact"
            cx={round(cx + 0.18 * L)}
            cy={round(cy + 0.11 * L)}
            rx={contactScale.rx}
            ry={contactScale.ry}
           data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/CubeNode.tsx:356:11:ellipse" />
          <path
            data-role="contact"
            className="contact-broken"
            d={`M ${round(cx - 0.62 * L)} ${round(cy + 4)} A ${round(0.6 * L)} ${round(0.3 * L)} 0 0 1 ${round(cx - 0.08 * L)} ${round(cy + 0.26 * L)} M ${round(cx + 0.1 * L)} ${round(cy + 0.26 * L)} A ${round(0.6 * L)} ${round(0.3 * L)} 0 0 1 ${round(cx + 0.66 * L)} ${round(cy + 0.2 * L)}`}
           data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/CubeNode.tsx:364:11:path" />
        </>
      ) : (
        <>
          <ellipse className="contact-amb" cx={round(cx + 0.18 * L)} cy={round(cy + 0.1 * L)} rx={round(L)} ry={round(0.5 * L)}  data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/CubeNode.tsx:372:11:ellipse" />
          <ellipse
            data-role="contact"
            className="contact"
            cx={cx}
            cy={cy}
            rx={contactScale.rx}
            ry={contactScale.ry}
           data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/CubeNode.tsx:373:11:ellipse" />
        </>
      )}

      <g className="iso-body" data-material={geometry.material} data-animation={geometry.animation ?? undefined} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/CubeNode.tsx:384:7:g" >
        <polygon data-iso-face="left" className="iso-left" points={leftPoints} fillOpacity={fillOpacity} {...sideStroke}  data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/CubeNode.tsx:385:9:polygon" />
        {state === 'unknown' ? null : (
          <polygon data-iso-face="right" className="iso-right" points={rightPoints} fillOpacity={fillOpacity} {...sideStroke}  data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/CubeNode.tsx:387:11:polygon" />
        )}
        <polygon data-iso-face="top" className="iso-top" points={topPoints} fillOpacity={fillOpacity} {...topStroke}  data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/CubeNode.tsx:389:9:polygon" />
      </g>

      {/* 外侧单弧：pathLength=360 + 90° 段，6.2s 闭环（running / settling）。 */}
      {geometry.orbit ? (
        <ellipse
          data-orbit-arc=""
          className="orbit-arc"
          cx={cx}
          cy={round(cy - H * 0.5)}
          rx={round(1.28 * L)}
          ry={round(0.95 * L)}
          transform={`rotate(-18 ${round(cx)} ${round(cy - H * 0.5)})`}
          pathLength={360}
          fill="none"
          stroke={G4_TOKENS.amber}
          strokeWidth={1.1}
          strokeDasharray="90 270"
          strokeLinecap="round"
          vectorEffect="non-scaling-stroke"
          style={{ animationDelay: orbitDelayOf(phaseSeed) }}
         data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/CubeNode.tsx:394:9:ellipse" />
      ) : null}

      {/* 材质覆盖（仅纹理；无图标、无符号）。 */}
      {state === 'blocked' ? (
        <>
          <polygon className="mat-frost" points={leftPoints}  data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/CubeNode.tsx:416:11:polygon" />
          <polygon className="mat-frost" points={rightPoints}  data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/CubeNode.tsx:417:11:polygon" />
          <polygon className="mat-frost" points={topPoints}  data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/CubeNode.tsx:418:11:polygon" />
        </>
      ) : null}

      {/* unknown 的开放切口（虚线仍是状态几何，不是装饰棱边）。 */}
      {state === 'unknown' ? (
        <path
          className="cut"
          data-role="cut"
          d={`M ${round(OT[0] + 0.08 * L)} ${round(OT[1] + 0.02 * L)} L ${round(OR[0] - 0.1 * L)} ${round(OR[1] - 0.02 * L)}`}
          stroke={G4_TOKENS.ink}
          strokeOpacity={0.24}
          strokeDasharray="2 4"
         data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/CubeNode.tsx:424:9:path" />
      ) : null}

      {/* 高光：running 3.2s 循环 / settling 620ms 收束一次。 */}
      {geometry.sweep ? (
        <polygon
          className="hl-sweep"
          data-highlight-sweep=""
          points={rightPoints}
          fill={G4_TOKENS.right}
         data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/CubeNode.tsx:436:9:polygon" />
      ) : null}
    </CubeSvg>
  )
}

/** R12：未变化节点的 Cube 子树跳过 re-render/commit（props 全为原语）。 */
export const Cube = memo(CubeImpl)
export { CubeImpl }

const g4Sweep = keyframes`
  0%, 100% { opacity: .45 }
  50% { opacity: .88 }
`
const g4BreatheRight = keyframes`
  0%, 100% { fill-opacity: .92 }
  50% { fill-opacity: 1 }
`
/**
 * CP-V ③-01 / SUP-R9-01（r4b 口径修正）：根 preparing 呼吸。
 * **只复用既有 running 呼吸参数**（设计正本 `CP_V_ERRATA.md:102`）：
 * - 通道 = 既有 `g4BreatheRight` 的 `fill-opacity`（不是新增 transform/scale 通道）；
 * - running 振幅基准 = 1 − 0.92 = **0.08**；×1.30 = **0.104**；
 * - 低位 = 1 − 0.104 = **0.896** ⇒ `0%,100% { fill-opacity: 0.896 } 50% { fill-opacity: 1 }`。
 * 周期/缓动沿用既有 `3.2s ease-in-out infinite`；无几何新增 / 无外环弧。
 */
const g4RootBreathe = keyframes`
  0%, 100% { fill-opacity: 0.896 }
  50% { fill-opacity: 1 }
`
const g4OrbitDash = keyframes`
  to { stroke-dashoffset: -360 }
`
const g4SettleSweep = keyframes`
  0% { opacity: .8 }
  100% { opacity: 0 }
`
const g4SettleArc = keyframes`
  0% { opacity: .5 }
  100% { opacity: 0 }
`
const g4RiseIn = keyframes`
  0% { transform: translateY(10px) scale(.9); opacity: .25 }
  100% { transform: translateY(0) scale(1); opacity: 1 }
`
const g4SettleIn = keyframes`
  0% { transform: translateY(-2px) scale(1.02) }
  100% { transform: translateY(0) scale(1) }
`
const g4SettleDown = keyframes`
  0% { transform: translateY(-2px) scale(1.015); opacity: .55 }
  100% { transform: translateY(0) scale(1); opacity: 1 }
`

const CubeSvg = styled.svg<{ $root: boolean; $left: number; $top: number }>`
  position: absolute;
  left: ${(p) => p.$left}px;
  top: ${(p) => p.$top}px;
  overflow: visible;
  /* P0 #11：2.2L 透明包围盒不得抢命中——只有已绘制面接收指针。 */
  pointer-events: none;

  .iso-top,
  .iso-left,
  .iso-right {
    pointer-events: auto;
    cursor: pointer;
  }
  /* 装饰层（G3 槽/土壤/根须、接地影、环绕弧、高光、材质覆盖、切口）一律不接指针。 */
  .g3-slot,
  .g3-slot-deep,
  .g3-soil,
  .g3-soil-front,
  .g3-root,
  .contact,
  .contact-amb,
  .contact-frost,
  .contact-broken,
  .orbit-arc,
  .hl-sweep,
  .mat-frost,
  .cut {
    pointer-events: none;
  }

  .iso-top {
    fill: ${G4_TOKENS.top};
  }
  .iso-left {
    fill: ${G4_TOKENS.left};
  }
  .iso-right {
    fill: ${G4_TOKENS.right};
  }

  /* G3 地面（冻结样张 index.html:119-123）：slot / 深槽 / 土壤 / 根须，无描边装饰 */
  .g3-slot {
    fill: ${G4_TOKENS.slot};
    fill-opacity: 0.3;
    stroke: ${G4_TOKENS.lineStrong};
    stroke-width: 0.8;
  }
  .g3-slot-deep {
    fill: ${G4_TOKENS.slotDeep};
    fill-opacity: 0.26;
  }
  .g3-soil {
    fill: ${G4_TOKENS.soil};
    opacity: 0.3;
  }
  .g3-soil-front {
    fill: ${G4_TOKENS.soil};
    opacity: 0.24;
  }
  .g3-root {
    fill: none;
    stroke: ${G4_TOKENS.soil};
    stroke-width: 1.1;
    opacity: 0.72;
    stroke-linecap: round;
  }

  /* 接地影：solid / diffuse / broken（虚线弧）/ dashed 由 JSX 面属性承担 */
  .contact {
    fill: ${G4_TOKENS.shadow};
    opacity: 0.16;
  }
  .contact-amb {
    fill: ${G4_TOKENS.shadow};
    opacity: 0.055;
  }
  .contact-frost {
    fill: ${G4_TOKENS.shadow};
    opacity: 0.07;
  }
  .contact-broken {
    fill: none;
    stroke: ${G4_TOKENS.shadow};
    stroke-width: 2;
    stroke-opacity: 0.18;
    stroke-dasharray: 5 6;
  }

  /* 材质：磨砂 / 石质 / 旧纸；无点纹、无斜纹、无描边 */
  .mat-frost {
    fill: rgba(201, 154, 90, 0.22);
    opacity: 0.76;
  }
  .cut {
    fill: none;
    stroke-linecap: round;
    stroke-width: 1.4;
  }

  .hl-sweep {
    opacity: 0;
    pointer-events: none;
  }
  .orbit-arc {
    pointer-events: none;
  }

  /* 材质 filter（blocked 琥珀磨砂 / failed 石质 / cancelled 褪色旧纸） */
  [data-material='frost'] {
    filter: blur(0.3px) saturate(0.62) brightness(1.05) drop-shadow(0 0 5px rgba(201, 154, 90, 0.24));
    opacity: 0.86;
  }
  [data-material='stone'] {
    filter: saturate(0.32) contrast(1.12) brightness(0.9);
    opacity: 0.92;
  }
  [data-material='faded'] {
    filter: saturate(0.55) sepia(0.18) brightness(1.02);
    opacity: 0.7;
  }

  /* 一次性入场 / 沉降：iteration-count 恒为 1（禁止 infinite） */
  [data-animation='riseIn'] {
    animation: ${g4RiseIn} 620ms cubic-bezier(0.2, 0.7, 0.2, 1) 1;
  }
  [data-animation='settleIn'] {
    animation: ${g4SettleIn} 500ms cubic-bezier(0.2, 0.7, 0.2, 1) 1;
  }
  [data-animation='settleDown'] {
    animation: ${g4SettleDown} 420ms cubic-bezier(0.2, 0.7, 0.2, 1) 1;
  }

  /* running：右侧面呼吸 + 移动高光 + 外侧单弧；settling：高光收束 / 弧渐隐各 620ms 只播一次 */
  &[data-iso-state='running'] .hl-sweep {
    opacity: 0.78;
    animation: ${g4Sweep} 3.2s ease-in-out infinite;
  }
  &[data-iso-state='running'] .iso-right {
    animation: ${g4BreatheRight} 3.2s ease-in-out infinite;
  }
  /* R9 r4b：根 preparing 呼吸（SUP-R9-01 变体 A，振幅 ×1.30）。
     只复用既有 running 呼吸通道与参数（g4BreatheRight: fill-opacity .92→1，振幅 0.08），
     仅把振幅放大 ×1.30 ⇒ 0.08 × 1.30 = 0.104 ⇒ 低位 = 1 − 0.104 = 0.896；
     无几何新增 / 无新弧 / 无 transform-box / transform-origin / scale。
     该规则在 running 之后且选择器更具体 ⇒ 仅根 + preparing 期生效；preparing 结束即回落既有 running / 静止。 */
  &[data-r9-root-breathing='1'][data-iso-state='running'] .iso-right,
  &[data-r9-root-breathing='1'] .iso-right {
    animation: ${g4RootBreathe} 3.2s ease-in-out infinite;
  }
  &[data-iso-state='running'] .orbit-arc {
    opacity: 0.62;
    animation: ${g4OrbitDash} 6.2s linear infinite;
  }
  &[data-iso-state='settling'] .hl-sweep {
    opacity: 0.8;
    animation: ${g4SettleSweep} 620ms cubic-bezier(0.2, 0.7, 0.2, 1) 1 forwards;
  }
  &[data-iso-state='settling'] .orbit-arc {
    opacity: 0.5;
    animation: ${g4SettleArc} 620ms ease-out 1 forwards;
  }

  /* 静止：idle / archive / replay 不循环（由上层场景属性关闭） */
  @media (prefers-reduced-motion: reduce) {
    &,
    & * {
      animation: none !important;
      transition: none !important;
    }
  }
`

