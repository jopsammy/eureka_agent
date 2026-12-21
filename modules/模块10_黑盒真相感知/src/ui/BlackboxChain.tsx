/**
 * 生命链常驻组件（f9 T5）——React 薄壳；全部真值判定在 chainModel.ts。
 *
 * 形态权威 = 融合稿 §4.3/§4.4 冻结值（经 shared/chainGeometry 常量消费，不复制数值）：
 * - 5 节点 4×4px 直角方块 + 间距 6px + 链线 1px；链总宽 44px；热区 = 链包围盒 + 6px
 *   padding（无可见外框，链线本身即结构）；
 * - 节点三态：在位米白实心 / 不明暗格 / 不在赤色实心（全局唯一赤仅 FAILED）；
 * - 链线两态穷尽：连续实线 / 断续虚线（无第三态，§十二 #13 克制取舍）；
 * - 链面零文字零数字（§7.2）；真值说明全在 hover tooltip（措辞层 P3 后：首行 =
 *   计数白描/判词 + 链线读数，逐成员一行 = 显示名 + 面①压缩词 + 真实延迟 + 探于；
 * - 可见变化仅两种（§一 动效 #2/#3）：真值翻转 ≤120ms 显隐；活动余温（事件驱动，
 *   帧携带 warmthUntilMs；hidden 降级时压掉——反假死②，真值不变）；
 * - O2-3 裁定（变更文档 §1.3-7）：放弃样张悬停亮度反馈（不在 §一 动效清单内），
 *   hover 反馈由 tooltip 出现承担。
 */
import { useEffect, useReducer, useState } from 'react'
import type { CSSProperties } from 'react'

import {
  CHAIN_LINE_BROKEN_GRADIENT,
  COLOR_BG,
  COLOR_BORDER,
  COLOR_FAILED,
  COLOR_PRESENT,
  COLOR_UNKNOWN,
  COLOR_WARM,
  FONT_STACK,
  HIT_PADDING_PX,
  NODE_GAP_PX,
  NODE_SIZE_PX
} from '../shared/chainGeometry'
import { BRG_ACTIVITY_WINDOW_NOTE, CHAIN_LINE_LABEL, GLOSSARY, MEMBER_DISPLAY, TIMESTAMP_LABEL } from '../shared/lexicon'
import { THRESHOLDS } from '../shared/probesRegistry'
import type { ChainMember } from '../shared/types'
import { chainHeadline, chainJudgement } from '../shared/verdictCopy'
import type { ChainModel, ChainNodeView } from './chainModel'

/** hover tooltip 的增量数据（真实延迟/实例数），由宿主按需拉取快照组装。 */
export interface ChainTooltipData {
  readonly latencies: Partial<Record<ChainMember, number | null>>
  /** #17 裁决：多渲染实例时 RND 行标注实例数。 */
  readonly rendererCount?: number | null
}

export interface BlackboxChainProps {
  readonly model: ChainModel
  /** 点击打开面板（T6 接线点；未接线时不挂 handler，不产生假动作）。 */
  readonly onOpenPanel?: () => void
  /** hover 进入时按需拉取 tooltip 增量（一次 invoke，非周期）。 */
  readonly loadTooltip?: () => Promise<ChainTooltipData>
}

function fmtClock(ms: number): string {
  if (ms <= 0) return '—'
  const d = new Date(ms)
  const p = (n: number) => String(n).padStart(2, '0')
  return `${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`
}

function fmtLatency(ms: number | null | undefined): string {
  return ms !== null && ms !== undefined && ms > 0 ? `${ms}ms` : '—'
}

function nodeColor(n: ChainNodeView): string {
  if (n.visual === 'failed') return COLOR_FAILED
  if (n.visual === 'unknown') return COLOR_UNKNOWN
  return n.warm ? COLOR_WARM : COLOR_PRESENT
}

// ---------------------------------------------------------------------------
// 措辞层 P3/P4（变更档 20260922_模块10_blackbox措辞层设计.md §2.3/§2.5 + §2.4 释文表）
// ---------------------------------------------------------------------------

/** hover 释文渲染（P4）：「释：」前缀（人类裁决）+ 词本 GLOSSARY 同源；表外词不挂 title */
function glossOf(term: string): string | undefined {
  return term in GLOSSARY ? `释：${GLOSSARY[term]}` : undefined
}

/** 面① 压缩视觉 → 释文词条键（键名即词本索引；释文文本一律取自 GLOSSARY 值） */
const VISUAL_GLOSS_TERM: Partial<Record<ChainNodeView['visual'], string>> = {
  unknown: '不明 UNKNOWN',
  failed: '不在 FAILED'
}

/** 链线全形词「脉距 PULSE AGE」→ 首行短形「脉距」（样张 §2.5；词本快照钉住全形，改词先转红） */
const PULSE_SHORT = CHAIN_LINE_LABEL.pulseAge.split(' ')[0]
/** 链线两态全形词 → 首行短形（通路连续 / 通路断续） */
const LINE_SHORT: Readonly<Record<'continuous' | 'broken', string>> = {
  continuous: CHAIN_LINE_LABEL.continuous.split(' ')[0],
  broken: CHAIN_LINE_LABEL.broken.split(' ')[0]
}

export function BlackboxChain(props: BlackboxChainProps) {
  const [, force] = useReducer((c: number) => c + 1, 0)
  const [hovered, setHovered] = useState(false)
  const [tip, setTip] = useState<ChainTooltipData | null>(null)

  useEffect(() => props.model.subscribe(force), [props.model])

  const v = props.model.view()
  // hidden 降级（反假死②）：真值照常，仅不作翻转动效（transition 归零）
  const flipTransition = v.degraded ? 'none' : 'background-color .12s linear'

  const onEnter = () => {
    setHovered(true)
    if (props.loadTooltip) {
      // 按需拉取一次（hover 事件驱动，非周期）；失败静默——tooltip 增量缺失即显示 —
      props.loadTooltip().then(setTip).catch(() => setTip(null))
    }
  }

  const containerStyle: CSSProperties = {
    position: 'relative',
    display: 'inline-flex',
    alignItems: 'center',
    gap: NODE_GAP_PX,
    height: 16,
    padding: `0 ${HIT_PADDING_PX}px`,
    cursor: props.onOpenPanel ? 'pointer' : 'default',
    // §4.4：父容器是拖拽区，链必须显式脱离（-webkit-app-region: no-drag）
    WebkitAppRegion: 'no-drag',
    fontFamily: FONT_STACK
  } as CSSProperties

  const lineStyle: CSSProperties = {
    position: 'absolute',
    left: HIT_PADDING_PX,
    right: HIT_PADDING_PX,
    top: '50%',
    height: 1,
    transform: 'translateY(-50%)',
    // 两态穷尽：连续实线 / 断续虚线（梯度值 = §4.4 冻结值常量）
    background: v.line === 'continuous' ? COLOR_PRESENT : CHAIN_LINE_BROKEN_GRADIENT,
    // 常态透明度样张值（§4.4 未冻结常态透明度——比对清单留痕项）
    opacity: v.line === 'continuous' ? 0.45 : 1,
    transition: v.degraded ? 'none' : 'opacity .12s linear'
  }

  // tooltip（措辞层 P3，§2.3/§2.5）：首行 = 计数白描（读数，不着色）+ 链线读数；
  // 仅 FAILED 追加成因中立判词（chainJudgement 唯一判词源，着警示色）——面① UNKNOWN
  // 静默（H-1：WCH 计划内惰性不得打成常态报警）。逐成员行 = MEMBER_DISPLAY 显示名 +
  // 面①压缩词（compress.ts 权威）+ 真实延迟 + 探于（hover 另拉的增量照旧）。
  const age = v.pulseAgeMs === null ? '—' : `${(Math.round(v.pulseAgeMs / 100) / 10).toFixed(1)}s`
  const lineShort = LINE_SHORT[v.line]
  const tPathSec = `${(THRESHOLDS.T_PATH_OK_MS / 1000).toFixed(1)}s`
  const chainVerdict = chainJudgement(v.nodes)
  const chainHeadlineText = chainHeadline(v.nodes)
  const hasUnknown = v.nodes.some((n) => n.state === 'UNKNOWN')

  return (
    <span
      data-blackbox="chain"
      style={containerStyle}
      onMouseEnter={onEnter}
      onMouseLeave={() => setHovered(false)}
      onClick={props.onOpenPanel}>
      <span style={lineStyle} />
      {v.nodes.map((n) => (
        <span
          key={n.member}
          style={{
            position: 'relative',
            width: NODE_SIZE_PX,
            height: NODE_SIZE_PX,
            flex: 'none',
            background: nodeColor(n),
            transition: flipTransition
          }}
        />
      ))}
      {hovered && (
        <span
          style={{
            position: 'absolute',
            top: '100%',
            right: 0,
            marginTop: 8,
            background: COLOR_BG,
            border: `1px solid ${COLOR_BORDER}`,
            padding: '8px 10px',
            lineHeight: 1.75,
            fontSize: 11,
            whiteSpace: 'pre',
            color: COLOR_PRESENT,
            zIndex: 1000,
            textAlign: 'left'
          }}>
          {/* 首行（§2.5 样张逐字）：FAILED → 成因中立判词（警示色）；全在位 → 白描 +
              脉距/判据线/通路态读数；有不明 → 白描 + 脉距→通路态（计数白描=读数不着色）。
              「脉距」短词挂词本释文（P4，GLOSSARY['脉距 PULSE AGE'] 同源） */}
          <span style={{ display: 'block' }}>
            {chainVerdict !== null ? (
              <span style={{ color: COLOR_FAILED }}>{`▕ ${chainVerdict}`}</span>
            ) : (
              <>
                {`▕ ${chainHeadlineText} · `}
                <span title={glossOf(CHAIN_LINE_LABEL.pulseAge)}>{PULSE_SHORT}</span>
                {hasUnknown ? ` ${age} → ${lineShort}` : ` ${age} / 判据线 ${tPathSec} · ${lineShort}`}
              </>
            )}
          </span>
          {/* 逐成员行：同形色点 + 显示名（MEMBER_DISPLAY）+ 面①压缩词（挂释文）+ 延迟 + 探于 */}
          {v.nodes.map((n) => {
            const lat = fmtLatency(tip?.latencies[n.member])
            const instances = n.member === 'RND' && (tip?.rendererCount ?? 0) > 1 ? ` ×${tip!.rendererCount}` : ''
            const glossTerm = VISUAL_GLOSS_TERM[n.visual]
            return (
              <span key={n.member} style={{ display: 'block' }}>
                <span style={{ color: nodeColor(n) }}>●</span>
                {` ${MEMBER_DISPLAY[n.member]}${instances}  `}
                <span title={glossTerm !== undefined ? glossOf(glossTerm) : undefined}>{n.label}</span>
                {`  ${lat}  ${TIMESTAMP_LABEL.probedAt} ${fmtClock(n.asOfMs)}`}
              </span>
            )
          })}
          {/* 活动窗说明（2026-12-16 方案 A）：外头链同款五态/压缩词，但 ACTIVE/IDLE
              只表示近 10s 核事件活动窗，不等同于桥存活——hover 内显式交代，不改压缩映射 */}
          <span style={{ display: 'block', color: 'rgba(200,194,165,.55)', fontSize: 10, whiteSpace: 'pre-wrap', maxWidth: 360 }}>
            {BRG_ACTIVITY_WINDOW_NOTE}
          </span>
          {v.degraded && (
            <span style={{ display: 'block', color: 'rgba(200,194,165,.55)' }}>
              window hidden（呈现降级：真值照常，动效暂停）
            </span>
          )}
        </span>
      )}
    </span>
  )
}
