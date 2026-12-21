/**
 * 黑盒面板模型（f9 T6）——纯逻辑、零 DOM、零定时器、**零 nowMs 依赖**。
 *
 * 真相纪律（判据①②③的结构保证）：
 * - 判据① 可回链：视图逐字段投影自 BlackboxSnapshot（collector/types.ts =
 *   snapshot.schema.json @1.0.0 的 TS 投影）；每区携带 asOfMs（快照各区自带
 *   的 asOf 字段，非渲染时刻）——「值 + 值的时刻」才是完整真相（§6.4 数据保鲜度）。
 *   各块注释标注探针字段来源（N1–N7 / 快照节名）。
 * - 判据② 空闲定格：本模型**不注入时钟**——所有时间戳取自快照数据本身；
 *   视图只在 ingest 时重建并缓存，空闲期 view() 返回**同一引用**（测试以引用
 *   相等 + 深相等双重断言）；TIMELINE 右端锚定 meta.capturedAtMs 而非渲染时刻。
 * - 判据③ 三面词表：一律经 FACE3_LABEL（五态原名）；ABSENT 按 2026-09-18 人类
 *   裁决 #4 = 与 ACTIVE 同款实心点 + 标签仅「不适用」（enabledWhen 仅进 tooltip）；
 *   UNKNOWN/FAILED 的标记与 ACTIVE/IDLE 结构不相交（face3Mark 测试钉死）。
 * - 区 3 流速 = 真实事件时间戳在 10s 窗内的测量（非推断，§6.4）；流速 0 →
 *   显式定格行（真实数据的确定性函数，不是动效）。
 * - 有界（§九 硬要求）：区 3 可见行 ≤ EVENT_BUFFER_VISIBLE_LINES（200）。
 */
import { EVENT_BUFFER_VISIBLE_LINES } from '../shared/cadence'
import { COLOR_FAILED, COLOR_PRESENT } from '../shared/chainGeometry'
import { FACE3_LABEL } from '../shared/compress'
import { BRG_MEANING_LABEL, SOURCE_DISPLAY } from '../shared/lexicon'
import { PANEL_AREA1_ORDER } from '../shared/spatialOrder'
import { translateReason } from '../shared/verdictCopy'
import {
  mapSessionStatusToCanonicalAxes,
  type BlackboxSnapshot,
  type EventTailItem,
  type ModuleMatrixCell,
  type ProcessBusRow,
  type SessionRingEntry,
  type SessionStatusCanonicalProjection
} from '../collector/types'
import type { ChainLineState, ChainMember, FiveState } from '../shared/types'
import { FLOW_RATE_WINDOW_MS, TIMELINE_BUCKET_MS, TIMELINE_BUCKETS, TIMELINE_WINDOW_MS } from './panelLayout'

// ---------------------------------------------------------------------------
// 面③ 呈现标记（§2.1 面③行：ACTIVE 米白实心 / IDLE 米白空心 / ABSENT 同款实心+
// 「不适用」标签（裁决 #4）/ UNKNOWN 虚线空心+问号 / FAILED 赤色实心——全局唯一赤）
// ---------------------------------------------------------------------------

export interface Face3Mark {
  readonly shape: 'square'
  /** 填充色；null = 空心 */
  readonly fill: string | null
  readonly border: 'none' | 'solid' | 'dashed'
  readonly glyph: '?' | null
}

export function face3Mark(state: FiveState): Face3Mark {
  switch (state) {
    case 'ACTIVE':
      return { shape: 'square', fill: COLOR_PRESENT, border: 'none', glyph: null }
    case 'IDLE':
      return { shape: 'square', fill: null, border: 'solid', glyph: null }
    case 'ABSENT':
      // 裁决 #4：与 ACTIVE 同款实心点，区分由文字标签「不适用」承载
      return { shape: 'square', fill: COLOR_PRESENT, border: 'none', glyph: null }
    case 'UNKNOWN':
      return { shape: 'square', fill: null, border: 'dashed', glyph: '?' }
    case 'FAILED':
      return { shape: 'square', fill: COLOR_FAILED, border: 'none', glyph: null }
  }
}

/** 面③ 行标签：五态原名；ABSENT 例外 = 「不适用」（裁决 #4，标签仅三字无后缀） */
export function face3RowLabel(state: FiveState): string {
  return state === 'ABSENT' ? '不适用' : FACE3_LABEL[state]
}

/**
 * D 区 UNKNOWN 格 reason 缩写（措辞层 P3 起）：成因码翻译唯一权威 = 词本
 * lexicon.REASON_ZH + verdictCopy.translateReason（§2.4 可选翻译表：命中则译，
 * 未命中一律示原码——fail-visible）。批4 时期的本文件私有词表 MODULE_REASON_LABEL
 * 已废弃删除（与翻译表两份维护必漂移；表更全：probe_unreachable/ECONNRESET 等
 * 表外码按同一规则处理）。「未自报」语义钉死于 lexicon.test（U3/U6 已埋点仅无活动，
 * 探针实证 2026-09-21）。
 */

// ---------------------------------------------------------------------------
// 视图类型（每区带 asOfMs = 快照该区 asOf 字段，逐值可回链）
// ---------------------------------------------------------------------------

/** 区 1 · PROCESS BUS 行（来源：snapshot.processBus ← 探针 N5/N6/N1/KRL-HEALTH/WCH-HEARTBEAT/N7） */
export interface PanelBusRowView {
  readonly member: ChainMember | 'DEV'
  readonly isChainMember: boolean
  /** 行首符号与链节点同形对位（§4.2：前 5 行 ◆，第 6 行 DEV ◇） */
  readonly marker: '◆' | '◇'
  readonly state: FiveState
  readonly label: string
  /**
   * BRG 行可读语义注记（2026-12-16 方案 A）：`在位·活跃` / `在位·空闲`；
   * 仅 BRG 的 ACTIVE/IDLE 有值，其余成员/态 = null。不替换 label（五态原名）
   * 与 state（底层原值），不改契约；BRG UNKNOWN/FAILED 不美化。
   */
  readonly stateNote: string | null
  /** 窄列（272/300px）可见优先片段：仅 BRG 活动窗态 = liveness 证据（channel / checked）；其余 = [] */
  readonly priorityExtras: readonly string[]
  readonly mark: Face3Mark
  readonly latencyMs: number | null
  /** 增量读数（探针 detail 原值投影：EL p50/p99 / 堆内存 / watcher 心跳 seq 等） */
  readonly extras: readonly string[]
  /** enabledWhen 声明源——仅 tooltip 与导出包（裁决 #4：常驻面不明写） */
  readonly enabledWhen: string | null
  readonly asOfMs: number
}

/** 区 1 末行 · 链线判定依据（来源：snapshot.chainLine；pulseAgeMs 恒 null 为 T4 定格纪律） */
export interface PanelChainLineView {
  readonly state: ChainLineState
  readonly pulseAgeMs: number | null
  readonly tPathOkMs: number
  readonly asOfMs: number
}

/**
 * 区 2 · SESSION RING 行（来源：snapshot.sessionRing ← SessionRelay + ChildSessionCoordinator 七态）。
 *
 * canonical 词汇对齐（2026-12-15 U1b）：`status` 保持观测域原值透传（cancelled 不折成 failed/
 * succeeded；unknown 不判死/不压终态）；`canonical` 仅为词汇投影（observationOnly，非运行期判据）。
 */
export interface PanelSessionView {
  readonly sessionId: string
  readonly shortId: string
  readonly parentSessionId: string | null
  readonly isChild: boolean
  readonly status: SessionRingEntry['status']
  /** canonical 词汇投影（仅对齐展示；黑盒仅观察/非关键路径，不构成死亡证据源）。 */
  readonly canonical: SessionStatusCanonicalProjection
  readonly asOfMs: number
}

/** 区 3 · EVENT FLOW 行（来源：snapshot.eventTail.events ← 三源合流，摘要已脱敏 #9） */
export type PanelEventView = EventTailItem

/** 区 4 · MODULE MATRIX 格（来源：snapshot.moduleMatrix ← N2 真实末次活动时间戳自报制） */
export interface PanelModuleCellView {
  readonly unitId: ModuleMatrixCell['unitId']
  readonly state: FiveState
  readonly label: string
  readonly mark: Face3Mark
  readonly lastActivityAtMs: number | null
  /** UNKNOWN 格的真实原因（not_instrumented 等；tooltip 用，常驻面不展开） */
  readonly reason: string | null
  /** reason 的中文缩写（批4修复②）：UNKNOWN 格常驻面显示，区分「未自报/无真相面」等 */
  readonly reasonLabel: string | null
}

/** 底横带 · TIMELINE 柱（1.2.0 权威源 = 独立活动直方图；右端锚定采集时刻——同一快照同一柱形，定格判据②） */
export interface TimelineBucketView {
  readonly startMs: number
  readonly endMs: number
  readonly count: number
  /** 柱高比 = count / maxCount（本快照内归一；maxCount=0 时全 0） */
  readonly ratio: number
  /** 分源强度（tooltip；kernel/watcher/governance/gate/session → 核/kernel · 监/watcher · 治/gov · 阀/gate · 环/ses） */
  readonly bySource?: Record<string, number>
}

/** [EXPORT] 脱敏进度反馈（#19：一次性事件驱动，sanitizing→sanitized→exported） */
export type ExportStageView = 'idle' | 'sanitizing' | 'sanitized' | 'exported' | 'failed'

export interface ExportFeedbackView {
  readonly stage: ExportStageView
  readonly label: string
  readonly atMs: number | null
  readonly path: string | null
  readonly error: string | null
}

export interface PanelView {
  readonly topbar: {
    readonly uptimeMs: number
    /** 待人类裁决计数（来源：snapshot.governance.pendingCount ← N4；全面板唯一「要求你行动」的数字） */
    readonly pendingCount: number | null
    readonly capturedAtMs: number
  }
  readonly areaA: {
    readonly rows: readonly PanelBusRowView[]
    readonly presentCount: number
    readonly chainLine: PanelChainLineView
    readonly asOfMs: number
  }
  readonly areaB: {
    readonly sessions: readonly PanelSessionView[]
    /** 在跑全量计数（1.1.0 = snapshot.sessionRing.activeCount；面板「N 运行」与窗口截断无关） */
    readonly runningCount: number
    /** 全量会话总数（1.1.0；缺省回落窗口条数） */
    readonly totalCount: number
    /** 窗口截断未入帧数（1.1.0；>0 标题栏须显式「显示 X/共 Y」——截断不静默） */
    readonly omittedCount: number
    readonly asOfMs: number
  }
  readonly areaC: {
    readonly events: readonly PanelEventView[]
    readonly seqCursor: number | null
    readonly channelAlive: boolean | null
    /** @10s 窗实测流速（事件/秒）；0 → 定格行（空闲即静止的证据） */
    readonly ratePerSec: number
    readonly frozen: boolean
    readonly asOfMs: number
  }
  readonly areaD: { readonly cells: readonly PanelModuleCellView[]; readonly activeCount: number; readonly asOfMs: number }
  readonly areaE: {
    readonly pendingCount: number | null
    readonly lockRoot: string | null
    readonly lastEventSummary: string | null
    readonly reason: string | null
    readonly asOfMs: number
  }
  readonly timeline: {
    readonly buckets: readonly TimelineBucketView[]
    readonly maxCount: number
    /** 真实时间刻度（刻度即量纲）：位置 = 桶索引，文本 = 距右端偏移 */
    readonly scales: readonly { readonly label: string; readonly bucketIndex: number }[]
    readonly asOfMs: number
  }
  readonly exportFeedback: ExportFeedbackView
}

// ---------------------------------------------------------------------------
// 投影纯函数（snapshot → view；零时钟依赖，同一输入必得同一输出）
// ---------------------------------------------------------------------------

function num(v: unknown): number | null {
  return typeof v === 'number' && Number.isFinite(v) ? v : null
}

/**
 * BRG 核通道观测年龄 stale 阈值（60s）。
 * 依据：kernelChannel/kernelCheckedAtMs 由 u0_kernel_adapter 在真实核请求时维护；活跃栈上
 * 桥/guardian/f34e 常规读核在秒级至 10s 级（远小于 60s）；60s = 6× N1 T_idle_ms(10s)，
 * 足以抓住事故窗内 kernelCheckedAtMs 冻结（15:25:32 vs 16:54）而不因短暂空闲误报。
 * 仅相对 row.asOfMs 计算，不取 Date.now（panelModel 零时钟纪律）。
 */
const BRG_CHANNEL_STALE_MS = 60_000

/** BRG 的 N1 原始载荷：真实形态为 ProbeOutcome（detail.data = /healthz JSON）；扁平 detail 兼容回退 */
function brgHealthPayload(d: Record<string, unknown>): Record<string, unknown> {
  const inner = d.data
  if (inner !== null && typeof inner === 'object') return inner as Record<string, unknown>
  return d
}

/** 区 1 行增量读数（探针 detail 原值投影；缺字段即缺，不补默认值） */
function busRowExtras(row: ProcessBusRow): string[] {
  const d = row.detail ?? {}
  const out: string[] = []
  if (row.member === 'APP') {
    const p50 = num(d.elP50Ms)
    const p99 = num(d.elP99Ms)
    if (p50 !== null && p99 !== null) out.push(`EL p50 ${p50}ms p99 ${p99}ms`)
  }
  if (row.member === 'BRG') {
    const payload = brgHealthPayload(d)
    // 桥自身存活与核通道活性可区分：channel 原值 + 观测年龄 + kernel_backend 健康态
    if (typeof payload.kernelChannel === 'string' && payload.kernelChannel !== '') {
      out.push(`channel ${payload.kernelChannel}`)
    }
    const checked = num(payload.kernelCheckedAtMs)
    if (checked !== null && row.asOfMs > 0) {
      const ageMs = row.asOfMs - checked
      const ageS = Math.round(ageMs / 1000)
      out.push(`checked ${ageS}s ago${ageMs > BRG_CHANNEL_STALE_MS ? ' (stale)' : ''}`)
    }
    const kb = payload.kernel_backend
    if (kb !== null && typeof kb === 'object') {
      const obj = kb as Record<string, unknown>
      const parts: string[] = []
      if (typeof obj.state === 'string') parts.push(`state=${obj.state}`)
      if (obj.health !== undefined) parts.push(`health=${String(obj.health)}`)
      if (parts.length > 0) out.push(`backend ${parts.join(' ')}`)
    }
    const build = payload.build
    if (build !== null && typeof build === 'object' && (build as Record<string, unknown>).stale === true) {
      out.push('build stale')
    }
  }
  if (row.member === 'RND') {
    const kb = num((d.memoryKB as Record<string, unknown> | null)?.workingSetSizeKB)
    if (kb !== null) out.push(`${Math.round(kb / 1024)}MB`)
    const rc = num(d.rendererCount)
    if (rc !== null && rc > 1) out.push(`实例 ×${rc}`) // #17 多实例标注
  }
  if (row.member === 'WCH') {
    const hb = d.heartbeat as Record<string, unknown> | null | undefined
    const seq = num(hb?.seq)
    const roots = num(hb?.watchedRoots)
    if (seq !== null) out.push(`seq ${seq}${roots !== null ? ` watched ${roots}` : ''}`)
    const lc = typeof d.lifecycleState === 'string' ? d.lifecycleState : null
    // #24：watcher 降级原因经 detail.lifecycleState 如实呈现（事实，非判定；态仍 UNKNOWN）
    if (lc !== null && lc !== 'RUNNING') out.push(`lifecycle ${lc}`)
    if (d.isHung === true) out.push('watchdog hung')
  }
  return out
}

/**
 * BRG 窄列优先 liveness 片段（2026-12-16 方案 A）：channel 原值 + checked 观测年龄，
 * 与 busRowExtras 的 BRG 分支同源取数（full extras 仍原样保留供 tooltip/导出），
 * 仅去掉「 ago」压缩长度以便 272px 右栏两行内可见。缺字段即缺，不补默认值。
 */
function busRowPriorityExtras(row: ProcessBusRow): string[] {
  const payload = brgHealthPayload(row.detail ?? {})
  const out: string[] = []
  if (typeof payload.kernelChannel === 'string' && payload.kernelChannel !== '') {
    out.push(`channel ${payload.kernelChannel}`)
  }
  const checked = num(payload.kernelCheckedAtMs)
  if (checked !== null && row.asOfMs > 0) {
    const ageMs = row.asOfMs - checked
    const ageS = Math.round(ageMs / 1000)
    out.push(`checked ${ageS}s${ageMs > BRG_CHANNEL_STALE_MS ? ' (stale)' : ''}`)
  }
  return out
}

function projectBusRow(member: ChainMember | 'DEV', row: ProcessBusRow | undefined): PanelBusRowView {
  // A3 fail-closed：快照缺行 → UNKNOWN 暗格（绝不补假数据）；asOfMs=0 → 组件显示「—」
  const state: FiveState = row?.state ?? 'UNKNOWN'
  const stateNote = member === 'BRG' ? (BRG_MEANING_LABEL[state as 'ACTIVE' | 'IDLE'] ?? null) : null
  const priorityExtras = stateNote !== null && row ? busRowPriorityExtras(row) : []
  return {
    member,
    isChainMember: member !== 'DEV',
    marker: member === 'DEV' ? '◇' : '◆',
    state,
    label: face3RowLabel(state),
    stateNote,
    priorityExtras,
    mark: face3Mark(state),
    latencyMs: row?.latencyMs ?? null,
    extras: row ? busRowExtras(row) : [],
    enabledWhen: row?.enabledWhen ?? null,
    asOfMs: row?.asOfMs ?? 0
  }
}

/** 区 2 树形序：主会话先行（保快照序），子会话紧随其父（缩进由 isChild 承载） */
function projectSessions(entries: readonly SessionRingEntry[]): PanelSessionView[] {
  const mains = entries.filter((e) => e.kind !== 'child')
  const childrenOf = (id: string) => entries.filter((e) => e.kind === 'child' && e.parentSessionId === id)
  const orphans = entries.filter((e) => e.kind === 'child' && !mains.some((m) => m.sessionId === e.parentSessionId))
  const ordered: SessionRingEntry[] = []
  for (const m of mains) {
    ordered.push(m, ...childrenOf(m.sessionId))
  }
  ordered.push(...orphans) // 父不在视野内的子会话如实列末尾（不丢弃真相）
  return ordered.map((e) => ({
    sessionId: e.sessionId,
    shortId: e.sessionId.length > 4 ? e.sessionId.slice(-4) : e.sessionId,
    parentSessionId: e.parentSessionId ?? null,
    isChild: e.kind === 'child',
    status: e.status,
    canonical: mapSessionStatusToCanonicalAxes(e.status),
    asOfMs: e.asOfMs
  }))
}

/** 直方图分源源标签（措辞层 P3：「察」→「监/watcher」等中英双写，词本 SOURCE_DISPLAY 唯一源；
 *  与事件流 C 区源标签同一词表——呈现层映射，契约 bySource 键原值不变）；BlackboxPanel tooltip 消费 */
export const TIMELINE_SOURCE_LABEL: Readonly<Record<string, string>> = SOURCE_DISPLAY

function projectTimeline(snap: BlackboxSnapshot): PanelView['timeline'] {
  // 1.2.0 权威源：独立活动直方图（与事件缓冲驱逐解耦——「恒一根柱」的结构性根治，
  // 2026-09-21 人类裁决）。直方图自带 startMs（10s 网格对齐），渲染层零重算。
  const hist = snap.activityHistogram
  if (hist !== undefined && Array.isArray(hist.buckets) && hist.buckets.length > 0) {
    const bucketMs = typeof hist.bucketMs === 'number' && hist.bucketMs > 0 ? hist.bucketMs : TIMELINE_BUCKET_MS
    const buckets: TimelineBucketView[] = hist.buckets.slice(-TIMELINE_BUCKETS).map((b) => ({
      startMs: b.startMs,
      endMs: b.startMs + bucketMs,
      count: b.total,
      ratio: 0,
      bySource: b.bySource
    }))
    const maxCount = buckets.reduce((m, b) => Math.max(m, b.count), 0)
    for (let i = 0; i < buckets.length; i += 1) {
      buckets[i] = { ...buckets[i], ratio: maxCount > 0 ? buckets[i].count / maxCount : 0 }
    }
    return { buckets, maxCount, scales: timelineScales(buckets.length), asOfMs: snap.meta.capturedAtMs }
  }
  // 旧帧回落（1.1.0 及以下无直方图）：事件窗反推（历史行为，仅兼容在途旧帧）
  const end = snap.meta.capturedAtMs // 右端锚定采集时刻（非渲染时刻）
  const counts = new Array<number>(TIMELINE_BUCKETS).fill(0)
  for (const ev of snap.eventTail.events) {
    const idx = Math.floor((ev.atMs - (end - TIMELINE_WINDOW_MS)) / TIMELINE_BUCKET_MS)
    if (idx >= 0 && idx < TIMELINE_BUCKETS) counts[idx] += 1
  }
  const maxCount = counts.reduce((m, c) => Math.max(m, c), 0)
  const buckets: TimelineBucketView[] = counts.map((count, i) => {
    const startMs = end - (TIMELINE_BUCKETS - i) * TIMELINE_BUCKET_MS
    return { startMs, endMs: startMs + TIMELINE_BUCKET_MS, count, ratio: maxCount > 0 ? count / maxCount : 0 }
  })
  return { buckets, maxCount, scales: timelineScales(TIMELINE_BUCKETS), asOfMs: snap.meta.capturedAtMs }
}

/** 时间刻度（刻度即量纲）：位置 = 桶索引，文本 = 距右端偏移 */
function timelineScales(bucketCount: number): PanelView['timeline']['scales'] {
  const at = (frac: number) => Math.round(frac * bucketCount)
  return [
    { label: '-5m', bucketIndex: at(0) },
    { label: '-3m', bucketIndex: at(0.4) },
    { label: '-1m', bucketIndex: at(0.8) },
    { label: 'now', bucketIndex: bucketCount }
  ]
}

/** 快照 → 面板视图（唯一投影入口；每区 asOfMs = 快照该区 asOf 字段） */
export function projectPanelView(snap: BlackboxSnapshot, exportFeedback: ExportFeedbackView): PanelView {
  const busRows = PANEL_AREA1_ORDER.map((m) => projectBusRow(m, snap.processBus.find((r) => r.member === m)))
  const sessions = projectSessions(snap.sessionRing.sessions)
  const events = snap.eventTail.events.slice(-EVENT_BUFFER_VISIBLE_LINES) // 有界：可见 200 行
  const rateWindowStart = snap.meta.capturedAtMs - FLOW_RATE_WINDOW_MS
  const rateCount = snap.eventTail.events.filter((e) => e.atMs > rateWindowStart && e.atMs <= snap.meta.capturedAtMs).length
  const ratePerSec = Math.round((rateCount / (FLOW_RATE_WINDOW_MS / 1000)) * 10) / 10
  return {
    topbar: {
      uptimeMs: snap.meta.uptimeMs,
      pendingCount: snap.governance.pendingCount,
      capturedAtMs: snap.meta.capturedAtMs
    },
    areaA: {
      rows: busRows,
      presentCount: busRows.filter((r) => r.state === 'ACTIVE' || r.state === 'IDLE').length,
      chainLine: {
        state: snap.chainLine.state,
        pulseAgeMs: snap.chainLine.pulseAgeMs,
        tPathOkMs: snap.chainLine.T_path_ok_ms,
        asOfMs: snap.chainLine.asOfMs
      },
      asOfMs: snap.meta.capturedAtMs
    },
    areaB: {
      sessions,
      // 1.1.0：计数是全量真相（activeCount），行只是窗口视图；旧帧无计数字段时回落窗内统计
      runningCount: snap.sessionRing.activeCount ?? sessions.filter((s) => s.status === 'running').length,
      totalCount: snap.sessionRing.totalCount ?? sessions.length,
      omittedCount: snap.sessionRing.omittedCount ?? 0,
      asOfMs: snap.sessionRing.asOfMs
    },
    areaC: {
      events,
      seqCursor: snap.eventTail.seqCursor,
      channelAlive: snap.eventTail.channelAlive,
      ratePerSec,
      frozen: ratePerSec === 0, // 定格行 = 真实流速为零的确定性呈现（静止即「它没在动」的证据）
      asOfMs: snap.eventTail.asOfMs
    },
    areaD: {
      cells: snap.moduleMatrix.cells.map((c) => ({
        unitId: c.unitId,
        state: c.state,
        label: face3RowLabel(c.state),
        mark: face3Mark(c.state),
        lastActivityAtMs: c.lastActivityAtMs,
        reason: c.reason ?? null,
        reasonLabel: c.reason != null ? translateReason(c.reason) : null
      })),
      activeCount: snap.moduleMatrix.cells.filter((c) => c.state === 'ACTIVE').length,
      asOfMs: snap.moduleMatrix.asOfMs
    },
    areaE: {
      pendingCount: snap.governance.pendingCount,
      lockRoot: snap.governance.lockRoot,
      lastEventSummary: snap.governance.lastEventSummary,
      reason: snap.governance.reason ?? null,
      asOfMs: snap.governance.asOfMs
    },
    timeline: projectTimeline(snap),
    exportFeedback
  }
}

// ---------------------------------------------------------------------------
// PanelModel——快照/进度帧摄入 + 视图缓存（空闲期 view() 返回同一引用）
// ---------------------------------------------------------------------------

/**
 * 事件行按 seq 合并（2026-09-21 缺陷①修复）。背景：电平帧是 orchestrator
 * runPanelTier 受帧预算（FRAME_PAYLOAD_MAX_BYTES，2026-09-21 重定标 48KB，
 * 见 20260921_模块10_帧预算哨兵值重设计）裁剪后的**尾窗投影**——
 * events 仅含最新若干行（行均 ~85B，哨兵不动）；若此间整体替换，全量首帧
 * （getSnapshot 200 行）会被尾窗帧覆盖 → UI 事件流塌缩（实机实证 2 行）。
 *
 * 合并语义：
 * - Map<number, 行> 先放旧行再放新行——后到覆盖同 seq（聚合行「▸ ×N」计数跳动
 *   即原位更新）；按 seq 升序排序后取尾 EVENT_BUFFER_VISIBLE_LINES（200）行 =
 *   渲染层滚动窗：旧行保留、新行自然挤出旧行（瀑布恢复）；
 * - snapshot 其余字段以新帧为准；
 * - sessionRing 二级裁剪（事件裁空仍超预算的罕见降级路径）不在本合并覆盖内——
 *   该帧 events 已是 orchestrator 侧尽力裁剪后的终态，诚实接受整体替换；
 * - 防御：任一行（旧窗或新帧）seq 非数字（appendEvent 统一分配递增 liveRowSeq，
 *   正常恒为有限数字）→ 无法按 seq 合并，保守降级整体替换——宁可塌缩不可错乱。
 */
function mergeEventTail(prev: BlackboxSnapshot | null, next: BlackboxSnapshot): BlackboxSnapshot {
  if (prev === null) return next
  const prevEvents = prev.eventTail.events
  const nextEvents = next.eventTail.events
  const seqUsable = (e: EventTailItem) => typeof e.seq === 'number' && Number.isFinite(e.seq)
  if (!prevEvents.every(seqUsable) || !nextEvents.every(seqUsable)) {
    return next // 防御降级：seq 非数字 → 整体替换（保守，见函数注释）
  }
  const merged = new Map<number, EventTailItem>()
  for (const e of prevEvents) merged.set(e.seq, e)
  for (const e of nextEvents) merged.set(e.seq, e) // 后到覆盖同 seq（原位更新）
  const events = [...merged.values()].sort((a, b) => a.seq - b.seq).slice(-EVENT_BUFFER_VISIBLE_LINES)
  return { ...next, eventTail: { ...next.eventTail, events } }
}

const EXPORT_LABEL: Readonly<Record<ExportStageView, string>> = {
  idle: '',
  sanitizing: '正在脱敏',
  sanitized: '已脱敏',
  exported: '已导出',
  failed: '导出失败'
}

const IDLE_EXPORT: ExportFeedbackView = { stage: 'idle', label: '', atMs: null, path: null, error: null }

export class PanelModel {
  private readonly listeners = new Set<() => void>()
  private snapshot: BlackboxSnapshot | null = null
  private exportFeedback: ExportFeedbackView = IDLE_EXPORT
  private cache: PanelView | null = null
  private disposed = false

  /** 视图变更订阅（React 薄壳经此触发重渲染；返回退订函数）。 */
  subscribe(cb: () => void): () => void {
    this.listeners.add(cb)
    return () => this.listeners.delete(cb)
  }

  private notify(): void {
    if (this.disposed) return
    for (const cb of this.listeners) cb()
  }

  /** 快照帧摄入（snapshot 电平帧或按需 getSnapshot 首帧；视图重建 + 通知）。
   *
   * 事件行走 mergeEventTail 按 seq 合并（电平帧尾窗投影不塌缩、全量帧幂等）；
   * 首帧（无旧快照）与 seq 异常帧整体替换——语义详见该函数注释。
   */
  ingestSnapshot(snapshot: BlackboxSnapshot): void {
    this.snapshot = mergeEventTail(this.snapshot, snapshot)
    this.cache = null
    this.notify()
  }

  /** 导出脱敏进度帧（#19 一次性事件驱动：sanitizing→sanitized→exported 各一次）。 */
  ingestExportProgress(stage: 'sanitizing' | 'sanitized' | 'exported', atMs: number): void {
    this.exportFeedback = { stage, label: EXPORT_LABEL[stage], atMs, path: this.exportFeedback.path, error: null }
    this.cache = null
    this.notify()
  }

  /** 导出 invoke 成功返回（进度帧 exported 亦会到达；路径以 invoke 返回为准）。 */
  noteExportDone(exportPath: string, atMs: number | null = null): void {
    this.exportFeedback = {
      stage: 'exported',
      label: EXPORT_LABEL.exported,
      atMs: this.exportFeedback.atMs ?? atMs,
      path: exportPath,
      error: null
    }
    this.cache = null
    this.notify()
  }

  /** 导出失败（fail-visible：显式「导出失败」，不静默回到 idle）。 */
  noteExportFailed(error: string): void {
    this.exportFeedback = { stage: 'failed', label: EXPORT_LABEL.failed, atMs: this.exportFeedback.atMs, path: null, error }
    this.cache = null
    this.notify()
  }

  /**
   * 当前视图。无快照 → null（组件呈现「尚无快照」诚实空态，A3：不补假数据）。
   * 空闲期返回缓存同一引用——判据②定格的机械断言面。
   */
  view(): PanelView | null {
    if (this.snapshot === null) return null
    if (this.cache === null) this.cache = projectPanelView(this.snapshot, this.exportFeedback)
    return this.cache
  }

  dispose(): void {
    this.disposed = true
    this.listeners.clear()
  }
}
