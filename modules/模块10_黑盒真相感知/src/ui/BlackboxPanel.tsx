/**
 * 黑盒面板常驻组件（f9 T6）——React 薄壳；全部真值投影在 panelModel.ts，
 * 全部像素/色值常量在 panelLayout.ts / chainGeometry.ts（组件不散写数字）。
 *
 * 形态权威 = 融合稿 §6.1 + 2026-09-20 人类指令修订（变更文档 §2.3/§2.4）：
 * **自由浮窗**（fixed 定位 + 顶栏拖拽 + 视口钳制，跨开合位置由宿主持有），
 * 非 Drawer / 非 Modal；720×480，FULL 可切全窗；收起 = `✕` / `Esc`
 * （「点击面板外关闭」已按人类指令移除——面板须可在运行会话的同时保持可见）；
 * §6.2 二维三角色版式（左主列 C+E / 右侧栏 A→B→D / 底横带 TIMELINE+[EXPORT]）
 * 与 §6.4 视觉规范（底 #0A0A0A、等宽 11px、圆角 0、三级标题亮度严格递减）不动。
 *
 * 纪律：
 * - data-blackbox="panel"（观测域第三域登记）；零治理域标记 / 零琥珀金；
 * - 零周期定时器（noPeriodicTimer 静态断言自动覆盖本文件）；Esc 关闭与拖拽
 *   均事件驱动（document 事件监听，按下挂载、抬起即拆）；
 * - 空闲定格（判据②）：面板不订阅 pulse/chain，仅消费 PanelModel 缓存视图；
 *   无新快照 → 零重渲染 → 抓帧逐像素相同；
 * - as-of 自证（§6.4）：每区标题右侧带 采于 HH:MM:SS（快照该区 asOf 字段；措辞层 P3）；
 * - 唯一赤 #B0362F 仅 FAILED（face3Mark）；周期动画/装饰性元素零引入（§7.2）。
 */
import { useEffect, useReducer, useRef } from 'react'
import type { CSSProperties, MouseEvent as ReactMouseEvent } from 'react'

import { COLOR_BG, COLOR_BORDER, COLOR_FAILED, COLOR_PRESENT, FONT_STACK } from '../shared/chainGeometry'
import {
  BRG_ACTIVITY_WINDOW_NOTE,
  CHAIN_LINE_LABEL,
  eventTerm,
  GATE_LABEL,
  GLOSSARY,
  MEMBER_DISPLAY,
  PANEL_AREA_DISPLAY,
  SESSION_LABEL,
  SOURCE_DISPLAY,
  TIMESTAMP_LABEL,
  TOPBAR_LABEL
} from '../shared/lexicon'
import type { ChainLineState } from '../shared/types'
import {
  areaAHeadline,
  areaBHeadline,
  areaCHeadline,
  areaDHeadline,
  gatePendingExtra,
  gatePendingVerdict
} from '../shared/verdictCopy'
import type { Face3Mark, PanelModel } from './panelModel'
import { TIMELINE_SOURCE_LABEL } from './panelModel'
import { PANEL_LAYOUT, PANEL_SEPARATOR, RIGHT_COL_FLEX, TITLE_COLORS } from './panelLayout'

export interface BlackboxPanelProps {
  readonly model: PanelModel
  /** FULL 模式（§6.2：左主列吃满，右侧栏固定 ≈300px，底横带全宽） */
  readonly full: boolean
  readonly onClose: () => void
  readonly onToggleFull: () => void
  /** [EXPORT] 点击（宿主负责 selectFolder + exportDiagnostics；进度帧经 model 流入） */
  readonly onExport: () => void
  /**
   * 浮窗位置（2026-09-20 人类指令）：宿主持有（跨开合记忆）；null = 默认位
   * （视口右上角内缩）。坐标 = 浮窗左上角，拖拽中经 onMove 回写宿主状态。
   */
  readonly position?: { x: number; y: number } | null
  /** 拖拽移动回调（事件驱动：mousedown 挂 document 监听、mouseup 即拆，零定时器） */
  readonly onMove?: (x: number, y: number) => void
  /**
   * 区 1 末行链线判定依据的渲染层本地计时读数（I5；生产 = 宿主从常驻 ChainModel
   * 的 view() 取数）。仅在渲染时刻读取——面板不订阅 pulse，空闲期不重渲染，
   * 不破坏定格判据②。缺省（测试/异常）回退快照字段并如实标注。
   */
  readonly chainLive?: () => { pulseAgeMs: number | null; line: ChainLineState }
  /**
   * 来源实例标识（F21 R9-1a，2026-10-07 人类裁决）：顶栏 BLACK BOX 标后克制呈现
   * （TEXT_DIM 小串）。真值链 = 宿主经 window.api.eurekaInstance.getInfo()（R8-3
   * 徽标同源 IPC）拉取后下传——模块10 零新增数据源。缺省/null = 不渲染（诚实缺席，
   * 同 chainLive 注入模式；不补假数据）。
   */
  readonly instanceTag?: string | null
}

const FLOAT_MARGIN_PX = 8
const FLOAT_TITLEBAR_SAFE_PX = 80

function defaultFloatPos(widthPx: number): { x: number; y: number } {
  if (typeof window === 'undefined') return { x: 32, y: 64 }
  return { x: window.innerWidth - widthPx - 24, y: 64 }
}

function clampFloat(v: number, min: number, max: number): number {
  return Math.min(Math.max(v, min), Math.max(min, max))
}

const TEXT_DIM = 'rgba(200,194,165,.55)'

function fmtClock(ms: number): string {
  if (ms <= 0) return '—'
  const d = new Date(ms)
  const p = (n: number) => String(n).padStart(2, '0')
  return `${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`
}

function fmtUptime(ms: number): string {
  const s = Math.floor(ms / 1000)
  const p = (n: number) => String(n).padStart(2, '0')
  return `${p(Math.floor(s / 3600))}:${p(Math.floor((s % 3600) / 60))}:${p(s % 60)}`
}

function fmtLatency(ms: number | null): string {
  return ms !== null && ms > 0 ? `${ms}ms` : '—'
}

// ---------------------------------------------------------------------------
// 措辞层 P3/P4 辅助（变更档 20260922_模块10_blackbox措辞层设计.md §2.2–§2.5）
// 判词/读数一律经 verdictCopy 函数产出（模板闭集）；区名/词根经 lexicon 词本；
// 组件只做拼装与着色，不另起词表。
// ---------------------------------------------------------------------------

/** 五区标题形名（§2.2：`A · 链位 / PROCESS BUS`）——区码 + 词本双写拼接 */
function areaTitleText(code: keyof typeof PANEL_AREA_DISPLAY): string {
  return `${code} · ${PANEL_AREA_DISPLAY[code].zh} / ${PANEL_AREA_DISPLAY[code].en}`
}

/** hover 释文渲染（P4，与 BlackboxChain 同款纪律）：「释：」前缀 + GLOSSARY 同源；表外词不挂 */
function glossOf(term: string): string | undefined {
  return term in GLOSSARY ? `释：${GLOSSARY[term]}` : undefined
}

/** C 区事件行源标签：五源词本双写（核/kernel 等）；表外值示原码（fail-visible，e.source 为自由串）。
 *  collector appendEvent 的 source 承载中文单字前缀（治/核/监/阀/环）而非枚举键——
 *  从 SOURCE_DISPLAY 值形（`中/eng`，首字 = 单字前缀）反查双写值，词本仍是唯一数据源。 */
function sourceLabel(source: string): string {
  const table = SOURCE_DISPLAY as Readonly<Record<string, string>>
  if (table[source] !== undefined) return table[source]
  for (const v of Object.values(table)) {
    if (v.charAt(0) === source) return v
  }
  return source
}

/** C 区事件行文本（人类指令 2026-09-22：干练 + 视觉信息密度）：
 *  ① 去生产点冗余——治源 summary = `${type} ${decision}`（orchestrator appendEvent），
 *     与行首 type 重复展示，呈现层剥掉前缀（数据面不动）；
 *  ② 词眼中文——type/decision 经 EVENT_TERM_ZH（长英文换中文，短词保留），表外示原码。 */
function eventLineText(type: string, summary: string): string {
  let sum = summary
  if (type !== '' && sum.startsWith(`${type} `)) sum = sum.slice(type.length + 1)
  const sumZh = sum.split(' ').map((t) => eventTerm(t)).join(' ')
  const typeZh = eventTerm(type)
  return sumZh !== '' ? `${typeZh} ${sumZh}` : typeZh
}

/**
 * E 区 PENDING 0 释文（中-3 收口）：该词条特殊——**键 = 释文内容**（「没有在等你
 * 裁决的事」，即 PENDING 0 的白话读法）、值 = 设计注记（非用户面文本）。运行时以
 * `键 in GLOSSARY` 守卫：词本改键即断流（title 不再挂出），与词本保持联动。
 */
const PENDING_ZERO_GLOSS_TERM = '没有在等你裁决的事'
const pendingZeroGloss = PENDING_ZERO_GLOSS_TERM in GLOSSARY ? `释：${PENDING_ZERO_GLOSS_TERM}` : undefined

/** 面③ 状态标记（6px 方点；样式完全由 Face3Mark 描述符驱动，UNKNOWN/FAILED 与 ACTIVE/IDLE 不相交） */
function Mark(props: { mark: Face3Mark }) {
  const m = props.mark
  return (
    <span
      style={{
        display: 'inline-flex',
        width: 6,
        height: 6,
        flex: 'none',
        alignItems: 'center',
        justifyContent: 'center',
        background: m.fill ?? 'transparent',
        border: m.border === 'none' ? 'none' : `1px ${m.border} ${COLOR_PRESENT}`,
        fontSize: 8,
        lineHeight: '6px',
        color: COLOR_PRESENT
      }}>
      {m.glyph ?? ''}
    </span>
  )
}

/** 区标题（三级亮度由 TITLE_COLORS 承载；判词/读数在 extra 位、采于在标题右侧，§2.3/§6.4；
 *  extraTitle = extra 位 hover 释文（P4，仅 E 区 PENDING 0 消费——释文挂词上，不新增行）。
 *
 *  2026-12-16 live 复核修复（07_live_verification.md §4b）：272px 右栏旧标题在标题+计数+
 *  采于同处 flex 行内被挤成两行（实测 35.2px），静态预算漏掉导致 A 链线/D 第 3 行裁切。
 *  现统一显式单行：height/lineHeight 18px + marginBottom 4；标题/计数/时刻分列且
 *  nowrap + minWidth:0 + 文本省略；compact（右栏 A/B/D）标题省略英文副名、时刻缩为 HH:MM:SS，
 *  完整文本（含 full 标题/计数/采于）挂 title tooltip；重要计数始终位于 extra 首段可见。 */
function AreaTitle(props: {
  text: string
  level: 'left' | 'right' | 'bottom'
  asOfMs?: number
  extra?: string
  extraTitle?: string
  /** 右栏 272px 紧凑形态：标题取「区码 · 中文名」，时刻仅 HH:MM:SS（完整信息在 tooltip） */
  compact?: boolean
}) {
  const shownText = props.compact ? props.text.split(' / ')[0] : props.text
  const asOfFull = props.asOfMs !== undefined ? `${TIMESTAMP_LABEL.capturedAt} ${fmtClock(props.asOfMs)}` : ''
  const fullTitle = `${props.text}${props.extra ? `　${props.extra}` : ''}${asOfFull ? ` · ${asOfFull}` : ''}`
  return (
    <div
      title={fullTitle}
      style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        gap: 6,
        height: PANEL_LAYOUT.rightColTitlePx,
        lineHeight: `${PANEL_LAYOUT.rightColTitlePx}px`,
        marginBottom: PANEL_LAYOUT.rightColTitleMarginBottomPx,
        flex: 'none',
        whiteSpace: 'nowrap',
        overflow: 'hidden',
        color: TITLE_COLORS[props.level],
        letterSpacing: props.compact ? '.06em' : '.14em',
        textTransform: 'uppercase'
      }}>
      <span style={{ display: 'flex', alignItems: 'center', flex: 1, minWidth: 0, overflow: 'hidden', whiteSpace: 'nowrap' }}>
        <span style={{ flex: 'none', whiteSpace: 'nowrap' }}>{shownText}</span>
        {props.extra ? (
          <span
            title={props.extraTitle ?? props.extra}
            style={{
              letterSpacing: 0,
              marginLeft: 8,
              minWidth: 0,
              overflow: 'hidden',
              textOverflow: 'ellipsis',
              whiteSpace: 'nowrap'
            }}>
            {props.extra}
          </span>
        ) : null}
      </span>
      {props.asOfMs !== undefined && (
        <span style={{ flex: 'none', letterSpacing: 0, color: TEXT_DIM, whiteSpace: 'nowrap' }} title={asOfFull}>
          {props.compact ? fmtClock(props.asOfMs) : asOfFull}
        </span>
      )}
    </div>
  )
}

export function BlackboxPanel(props: BlackboxPanelProps) {
  const [, force] = useReducer((c: number) => c + 1, 0)
  const rootRef = useRef<HTMLDivElement | null>(null)

  useEffect(() => props.model.subscribe(force), [props.model])

  // 收起路径（2026-09-20 修订）：Esc（✕ 按钮在顶栏）。「点击面板外关闭」已按
  // 人类指令移除——面板须可在与运行会话交互的同时保持可见（变更文档 §2.3）
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') props.onClose()
    }
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('keydown', onKey)
    }
  }, [props])

  const v = props.model.view()

  const L = PANEL_LAYOUT
  // WebkitAppRegion 不在 CSSProperties 类型面（React 19 csstype），同 BlackboxChain 先例 as 断言
  const baseStyle = {
    zIndex: 1200,
    display: 'flex',
    flexDirection: 'column',
    background: COLOR_BG,
    border: `1px solid ${COLOR_BORDER}`,
    fontFamily: FONT_STACK,
    fontSize: 11,
    color: COLOR_PRESENT,
    WebkitAppRegion: 'no-drag' // §4.4：父容器是拖拽区，显式脱离
  } as CSSProperties
  const floatPos = props.position ?? defaultFloatPos(L.widthPx)
  const rootStyle: CSSProperties = props.full
    ? { ...baseStyle, position: 'fixed', inset: 0 }
    : { ...baseStyle, position: 'fixed', left: floatPos.x, top: floatPos.y, width: L.widthPx, height: L.heightPx }

  // 顶栏拖拽（2026-09-20 人类指令）：mousedown（按钮除外）→ document mousemove
  // 逐帧回写宿主位置（视口钳制），mouseup 即拆监听——事件驱动零定时器。
  const onTitlebarMouseDown = (e: ReactMouseEvent<HTMLDivElement>): void => {
    if (props.full || !props.onMove) return
    if (e.target instanceof Element && e.target.closest('button')) return
    const baseX = floatPos.x
    const baseY = floatPos.y
    const startX = e.clientX
    const startY = e.clientY
    const onDrag = (ev: MouseEvent) => {
      const maxX =
        typeof window === 'undefined' ? baseX : Math.max(FLOAT_MARGIN_PX, window.innerWidth - L.widthPx - FLOAT_MARGIN_PX)
      const maxY =
        typeof window === 'undefined' ? baseY : Math.max(FLOAT_MARGIN_PX, window.innerHeight - FLOAT_TITLEBAR_SAFE_PX)
      props.onMove!(
        clampFloat(baseX + ev.clientX - startX, FLOAT_MARGIN_PX, maxX),
        clampFloat(baseY + ev.clientY - startY, FLOAT_MARGIN_PX, maxY)
      )
    }
    const onDragEnd = () => {
      document.removeEventListener('mousemove', onDrag)
      document.removeEventListener('mouseup', onDragEnd)
    }
    document.addEventListener('mousemove', onDrag)
    document.addEventListener('mouseup', onDragEnd)
    e.preventDefault()
  }

  const btn: CSSProperties = {
    background: 'none',
    border: `1px solid ${COLOR_BORDER}`,
    color: COLOR_PRESENT,
    fontFamily: FONT_STACK,
    fontSize: 10,
    padding: '1px 6px',
    cursor: 'pointer',
    borderRadius: 0
  }

  const rowText: CSSProperties = { height: L.rowHeightPx, lineHeight: `${L.rowHeightPx}px`, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }

  return (
    <div data-blackbox="panel" ref={rootRef} style={rootStyle}>
      {/* 顶栏（§6.2：BLACK BOX + uptime + 待裁决计数 + [FULL] [✕]；2026-09-20：
          顶栏兼任拖拽柄——按钮区域除外） */}
      <div
        onMouseDown={onTitlebarMouseDown}
        style={{
          height: L.topbarPx,
          flex: 'none',
          display: 'flex',
          alignItems: 'center',
          gap: 12,
          padding: '0 10px',
          borderBottom: `1px solid ${COLOR_BORDER}`,
          cursor: props.full ? 'default' : 'move',
          userSelect: 'none'
        }}>
        <span style={{ color: TITLE_COLORS.left, letterSpacing: '.14em' }}>BLACK BOX</span>
        {props.instanceTag != null && props.instanceTag !== '' && (
          <span
            data-blackbox-instance-tag={props.instanceTag}
            title="来源实例标识（与顶栏实例徽标同源）"
            style={{ color: TEXT_DIM }}>
            {props.instanceTag}
          </span>
        )}
        {v && <span style={{ color: TEXT_DIM }}>{`${TOPBAR_LABEL.uptime} ${fmtUptime(v.topbar.uptimeMs)}`}</span>}
        {v && (
          <span style={{ color: TEXT_DIM }}>{`${TIMESTAMP_LABEL.capturedAt} ${fmtClock(v.topbar.capturedAtMs)}`}</span>
        )}
        <span style={{ flex: 1 }} />
        {v && v.topbar.pendingCount !== null && v.topbar.pendingCount > 0 && (
          <span style={{ color: TITLE_COLORS.left }}>{`待裁决 ${gatePendingExtra(v.topbar.pendingCount)}`}</span>
        )}
        <button style={btn} onClick={props.onToggleFull}>
          {props.full ? 'POP' : 'FULL'}
        </button>
        <button style={btn} onClick={props.onClose}>
          ✕
        </button>
      </div>

      {v === null ? (
        // A3 诚实空态：快照不可得 ≠ 系统健康/故障，如实呈现「尚无快照」
        <div style={{ flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center', color: TEXT_DIM }}>
          尚无快照（blackbox 数据面未就绪；本面板零填充假数据）
        </div>
      ) : (
        <>
          {/* 主体行：左主列（C+E）｜ 右侧栏（A→B→D） */}
          <div style={{ height: props.full ? undefined : L.mainPx, flex: props.full ? 1 : 'none', display: 'flex', minHeight: 0 }}>
            {/* 左主列 · 动态与行动 */}
            <div style={{ width: props.full ? undefined : L.leftColPx, flex: props.full ? 1 : 'none', display: 'flex', flexDirection: 'column', minWidth: 0 }}>
              {/* C · EVENT FLOW（主导区；空闲定格 = 静止本身是证据）。
                  批4修复①（2026-09-21）：数据层 200 尾窗全量进 DOM 曾把内容撑到
                  1863px 溢出 307px 框体（探针实证 clientH=478/scrollH=1863/visible）。
                  批4补修（2026-09-21，SB-B）：GN-004 独立实测证伪「尾贴裁剪」——
                  事件行原未设「禁止收缩」，在纵向 flex 容器里被等比压扁
                  （20 行→13px/行、221 行→1.23px/行），overflow:hidden 从未触发。
                  真修 = 事件行/定格行加 flex:0 0 auto 禁止收缩（行高恒 rowHeightPx=19px）
                  → 容器真溢出 → overflow:hidden 生效 → 最新行贴底（flex-end）、
                  旧行滚出视野（等价正常终端/会话框行为，无需任何取舍策略）。 */}
              <div style={{ height: props.full ? undefined : L.areaCPx, flex: props.full ? 1 : 'none', display: 'flex', minHeight: 0, padding: '6px 8px', overflow: 'hidden' }}>
                <div style={{ width: L.gutterPx, flex: 'none', background: PANEL_SEPARATOR, marginRight: 6 }} />
                <div style={{ flex: 1, minWidth: 0, display: 'flex', flexDirection: 'column' }}>
                  <AreaTitle
                    text={areaTitleText('C')}
                    level="left"
                    asOfMs={v.areaC.asOfMs}
                    extra={areaCHeadline({
                      ratePerSec: v.areaC.ratePerSec,
                      seqCursor: v.areaC.seqCursor,
                      channelAlive: v.areaC.channelAlive,
                      lastEventAtMs: v.areaC.events.length > 0 ? v.areaC.events[v.areaC.events.length - 1].atMs : null,
                      capturedAtMs: v.areaC.asOfMs
                    })}
                  />
                  <div style={{ flex: 1, minHeight: 0, overflow: 'hidden', display: 'flex', flexDirection: 'column', justifyContent: 'flex-end' }}>
                    {v.areaC.events.length === 0 && <div style={{ ...rowText, color: TEXT_DIM }}>（无事件）</div>}
                    {v.areaC.events.map((e) => (
                      <div key={e.seq} style={{ ...rowText, flex: '0 0 auto', display: 'flex', gap: 6 }}>
                        <span style={{ width: L.eventTickPx, flex: 'none', background: PANEL_SEPARATOR }} />
                        <span style={{ color: TEXT_DIM, fontSize: 10 }}>#{e.seq}</span>
                        <span style={{ color: TEXT_DIM }}>{fmtClock(e.atMs)}</span>
                        <span style={{ flex: 'none' }}>{sourceLabel(e.source)}</span>
                        <span style={{ overflow: 'hidden', textOverflow: 'ellipsis' }}>
                          {eventLineText(e.type, e.summary)}
                        </span>
                      </div>
                    ))}
                    {v.areaC.frozen && <div style={{ ...rowText, flex: '0 0 auto', color: TEXT_DIM }}>── 定格（无新事件）</div>}
                  </div>
                </div>
              </div>
              <div style={{ height: 1, flex: 'none', background: PANEL_SEPARATOR }} />
              {/* E · 闸门 / GATE（薄带：要不要我出手）。§2.3 判据位分工：pendingCount>0 →
                  判词「待你裁决 PENDING：N 件」替换 extra 位；===0 → 判词位静默、
                  extra 位只剩读数 PENDING 0（挂白话释文「没有在等你裁决的事」，中-3 收口）；
                  ===null → 判词「待裁决不明（译名/原码）」（reason 如实示原码，fail-visible） */}
              <div style={{ height: props.full ? undefined : L.areaEPx, flex: 'none', padding: '6px 8px', overflow: 'hidden' }}>
                <AreaTitle
                  text={areaTitleText('E')}
                  level="left"
                  asOfMs={v.areaE.asOfMs}
                  extra={gatePendingVerdict(v.areaE.pendingCount, v.areaE.reason) ?? gatePendingExtra(v.areaE.pendingCount)}
                  extraTitle={v.areaE.pendingCount === 0 ? pendingZeroGloss : undefined}
                />
                <div style={rowText}>{`${GATE_LABEL.lockRoot}　${v.areaE.lockRoot ?? '无'}`}</div>
                <div style={{ ...rowText, color: TEXT_DIM }} title={v.areaE.reason ?? undefined}>
                  {`${GATE_LABEL.last}　${v.areaE.lastEventSummary ?? '—'}`}
                </div>
              </div>
            </div>
            <div style={{ width: 1, flex: 'none', background: PANEL_SEPARATOR }} />
            {/* 右侧栏 · 状态与读数（A → B → D 扫读比对，行宽一致对齐稳定） */}
            <div style={{ width: props.full ? L.fullRightColPx : L.rightColPx, flex: 'none', display: 'flex', flexDirection: 'column', minWidth: 0 }}>
              {/* A · 链位 / PROCESS BUS（6 行 = 链 5 成员同序 + DEV ◇；完整五态）。
                  标题 extra = areaAHeadline（判词替换 extra 位：常态读数 + 最慢；
                  FAILED/UNKNOWN 追加判词段并省略最慢段——verdictCopy 单源） */}
              <div style={{ flex: RIGHT_COL_FLEX.A, padding: `${L.rightColPadYPx}px ${L.rightColPadXPx}px`, overflow: 'hidden' }}>
                <AreaTitle text={areaTitleText('A')} level="right" compact asOfMs={v.areaA.asOfMs} extra={areaAHeadline(v.areaA.rows)} />
                {v.areaA.rows.map((r) => {
                  // 面③ 五态原名 + BRG 活动窗可读注记（2026-12-16 方案 A）：
                  // 仅 BRG 的 ACTIVE/IDLE 走两行——首行「原名 · 在位·空闲/活跃」，
                  // 次行优先显示 channel/checked（272px 列宽可见）；全量 extras 与探于留 tooltip。
                  const isBrgWindowRow = r.member === 'BRG' && r.stateNote !== null
                  const brgDetailTitle =
                    r.member === 'BRG'
                      ? `\n${BRG_ACTIVITY_WINDOW_NOTE}\n${r.extras.join(' ')}${r.priorityExtras.length > 0 ? `\n优先读数：${r.priorityExtras.join(' · ')}` : ''}`
                      : ''
                  const baseTitle =
                    r.state === 'ABSENT'
                      ? `${MEMBER_DISPLAY[r.member]} ABSENT\n${glossOf('不适用 ABSENT')}${r.enabledWhen ? `\nenabledWhen: ${r.enabledWhen}` : ''}`
                      : `${MEMBER_DISPLAY[r.member]} ${r.state}${r.stateNote !== null ? ` · ${r.stateNote}` : ''}${r.enabledWhen ? `\nenabledWhen: ${r.enabledWhen}` : ''}`
                  const title = `${baseTitle}${brgDetailTitle}\n${TIMESTAMP_LABEL.probedAt} ${fmtClock(r.asOfMs)}`
                  if (isBrgWindowRow) {
                    const liveness = [...r.priorityExtras, ...(r.latencyMs !== null && r.latencyMs > 0 ? [`${r.latencyMs}ms`] : [])]
                    return (
                      <div
                        key={r.member}
                        style={{ flex: 'none', height: L.brgRowPx, display: 'flex', flexDirection: 'column', justifyContent: 'center' }}
                        title={title}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: 5, height: 13, lineHeight: '13px', whiteSpace: 'nowrap', overflow: 'hidden' }}>
                          <span style={{ color: TEXT_DIM }}>{r.marker}</span>
                          <span style={{ width: 40, flex: 'none' }}>{MEMBER_DISPLAY[r.member]}</span>
                          <Mark mark={r.mark} />
                          <span>{r.label}</span>
                          <span style={{ color: TEXT_DIM }}>{`· ${r.stateNote}`}</span>
                        </div>
                        <div
                          style={{
                            color: TEXT_DIM,
                            fontSize: 10,
                            lineHeight: '12px',
                            paddingLeft: 16,
                            whiteSpace: 'nowrap',
                            overflow: 'hidden',
                            textOverflow: 'ellipsis'
                          }}>
                          {liveness.join(' · ')}
                        </div>
                      </div>
                    )
                  }
                  return (
                    <div
                      key={r.member}
                      style={{ ...rowText, display: 'flex', alignItems: 'center', gap: 5 }}
                      title={title}>
                      <span style={{ color: TEXT_DIM }}>{r.marker}</span>
                      <span style={{ width: 40, flex: 'none' }}>{MEMBER_DISPLAY[r.member]}</span>
                      <Mark mark={r.mark} />
                      <span>{r.label}</span>
                      <span style={{ color: TEXT_DIM }}>{fmtLatency(r.latencyMs)}</span>
                      {r.extras.length > 0 && <span style={{ color: TEXT_DIM }}>{r.extras.join(' ')}</span>}
                      <span style={{ color: TEXT_DIM }}>{`${TIMESTAMP_LABEL.probedAt} ${fmtClock(r.asOfMs)}`}</span>
                    </div>
                  )
                })}
                {/* 末行：链线判定依据（§6.3 链线可回链；词本 CHAIN_LINE_LABEL 全形，
                    「脉距 PULSE AGE」挂词本释文 P4） */}
                <div style={{ ...rowText, color: TEXT_DIM }}>
                  {(() => {
                    const live = props.chainLive?.()
                    const lineLabel = (s: ChainLineState) => (s === 'continuous' ? CHAIN_LINE_LABEL.continuous : CHAIN_LINE_LABEL.broken)
                    if (live) {
                      const age = live.pulseAgeMs === null ? '—' : `${(Math.round(live.pulseAgeMs / 100) / 10).toFixed(1)}s`
                      return ['─ ', CHAIN_LINE_LABEL.pulseAge, ` ${age} → ${lineLabel(live.line)}`]
                    }
                    const age = v.areaA.chainLine.pulseAgeMs === null ? '—' : `${v.areaA.chainLine.pulseAgeMs}ms`
                    return ['─ ', CHAIN_LINE_LABEL.pulseAge, ` ${age} → ${lineLabel(v.areaA.chainLine.state)}　${TIMESTAMP_LABEL.capturedAt} ${fmtClock(v.areaA.chainLine.asOfMs)}`]
                  })().map((seg, i) =>
                    i === 1 ? (
                      <span key={i} title={glossOf(CHAIN_LINE_LABEL.pulseAge)}>
                        {seg}
                      </span>
                    ) : (
                      seg
                    )
                  )}
                </div>
              </div>
              <div style={{ height: 1, flex: 'none', background: PANEL_SEPARATOR }} />
              {/* B · 语环 / SESSION RING（主会话 + 子会话树 + 七态；时长不显示——契约无 startedAt，A1 不编造）。
                  标题 extra = areaBHeadline（读数）；窗口截断不静默（omittedCount>0 追加「显示 X/共 Y」） */}
              <div style={{ flex: RIGHT_COL_FLEX.B, padding: `${L.rightColPadYPx}px ${L.rightColPadXPx}px`, overflow: 'hidden' }}>
                <AreaTitle
                  text={areaTitleText('B')}
                  level="right"
                  compact
                  asOfMs={v.areaB.asOfMs}
                  extra={
                    v.areaB.omittedCount > 0
                      ? `${areaBHeadline(v.areaB.runningCount)} · 显示 ${v.areaB.sessions.length}/共 ${v.areaB.totalCount}`
                      : areaBHeadline(v.areaB.runningCount)
                  }
                />
                {v.areaB.sessions.length === 0 && <div style={{ ...rowText, color: TEXT_DIM }}>（无活跃会话）</div>}
                {v.areaB.sessions.map((s) => (
                  <div key={s.sessionId} style={rowText} title={`${s.sessionId}\n${TIMESTAMP_LABEL.capturedAt} ${fmtClock(s.asOfMs)}`}>
                    {s.isChild ? '  ├ ' : '▸ '}
                    {`${s.isChild ? SESSION_LABEL.child : SESSION_LABEL.main} ${s.shortId}　${s.status}　`}
                    <span style={{ color: TEXT_DIM }}>{`${TIMESTAMP_LABEL.capturedAt} ${fmtClock(s.asOfMs)}`}</span>
                  </div>
                ))}
              </div>
              <div style={{ height: 1, flex: 'none', background: PANEL_SEPARATOR }} />
              {/* D · 模块 / MODULE MATRIX（N2 自报制真实末次活动；ABSENT 格 = 诚实性展示）。
                  批4修复②：UNKNOWN 格常驻面显示 reason 缩写（reasonLabel，翻译权威 =
                  verdictCopy.translateReason）。标题 extra = areaDHeadline（白名单外
                  格必出判词示原码/译名；常态「N 格中 M 格近期有活动」） */}
              <div style={{ flex: RIGHT_COL_FLEX.D, padding: `${L.rightColPadYPx}px ${L.rightColPadXPx}px`, overflow: 'hidden' }}>
                <AreaTitle
                  text={areaTitleText('D')}
                  level="right"
                  compact
                  asOfMs={v.areaD.asOfMs}
                  extra={areaDHeadline(v.areaD.cells)}
                />
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: `${L.dGridRowGapPx}px 10px`, lineHeight: `${L.dGridRowPx}px` }}>
                  {v.areaD.cells.map((c) => (
                    <span
                      key={c.unitId}
                      style={{ display: 'inline-flex', alignItems: 'center', gap: 4 }}
                      title={`${c.unitId} ${c.state}${c.reason ? `\nreason: ${c.reason}` : ''}${c.lastActivityAtMs ? `\nlast activity @${fmtClock(c.lastActivityAtMs)}` : ''}`}>
                      <span>{c.unitId}</span>
                      <Mark mark={c.mark} />
                      {c.state === 'ABSENT' && <span style={{ color: TEXT_DIM, fontSize: 10 }}>{c.label}</span>}
                      {c.state === 'UNKNOWN' && c.reasonLabel && (
                        <span style={{ color: TEXT_DIM, fontSize: 10 }}>{c.reasonLabel}</span>
                      )}
                    </span>
                  ))}
                </div>
              </div>
            </div>
          </div>

          {/* 底横带 · 时间与出口（TIMELINE 全宽横放 + [EXPORT]；刻度即量纲） */}
          <div style={{ height: L.bottomPx, flex: 'none', borderTop: `1px solid ${COLOR_BORDER}`, padding: '4px 10px 2px', display: 'flex', flexDirection: 'column' }}>
            <div style={{ flex: 1, display: 'flex', alignItems: 'flex-end', gap: 8, minHeight: 0 }}>
              <span style={{ color: TITLE_COLORS.bottom, letterSpacing: '.14em', alignSelf: 'flex-start' }}>TIMELINE</span>
              <div style={{ flex: 1, display: 'flex', alignItems: 'flex-end', height: L.timelineBarsPx }}>
                {v.timeline.buckets.map((b, i) => (
                  <span
                    key={i}
                    title={(() => {
                      const parts = Object.entries(b.bySource ?? {})
                        .filter(([k, n]) => TIMELINE_SOURCE_LABEL[k] !== undefined && n > 0)
                        .map(([k, n]) => `${TIMELINE_SOURCE_LABEL[k]} ${n}`)
                      return `${fmtClock(b.startMs)} 起 10s：${b.count} 事件${parts.length > 0 ? `（${parts.join(' ')}）` : ''}`
                    })()}
                    style={{
                      flex: 1,
                      height: b.count === 0 ? 1 : Math.max(2, Math.round(b.ratio * L.timelineBarsPx)),
                      background: COLOR_PRESENT,
                      opacity: b.count === 0 ? 0.15 : 0.85,
                      marginRight: i === v.timeline.buckets.length - 1 ? 0 : 1
                    }}
                  />
                ))}
              </div>
              {/* [EXPORT]：进度反馈严格真实驱动（#19 三态一次性；失败 fail-visible） */}
              {v.exportFeedback.stage !== 'idle' && (
                <span style={{ color: v.exportFeedback.stage === 'failed' ? COLOR_FAILED : TEXT_DIM, alignSelf: 'center' }} title={v.exportFeedback.error ?? v.exportFeedback.path ?? undefined}>
                  {v.exportFeedback.label}
                  {v.exportFeedback.atMs !== null ? ` @${fmtClock(v.exportFeedback.atMs)}` : ''}
                </span>
              )}
              <button style={{ ...btn, alignSelf: 'center' }} onClick={props.onExport}>
                EXPORT
              </button>
            </div>
            {/* 真实时间刻度（位置 = 桶索引；无刻度的高柱只是装饰——§6.3） */}
            <div style={{ position: 'relative', height: L.timelineScalePx, color: TITLE_COLORS.bottom, fontSize: 9 }}>
              {v.timeline.scales.map((s) => (
                <span key={s.label} style={{ position: 'absolute', left: `${(s.bucketIndex / v.timeline.buckets.length) * 100}%` }}>
                  {s.label}
                </span>
              ))}
            </div>
          </div>
        </>
      )}
    </div>
  )
}
