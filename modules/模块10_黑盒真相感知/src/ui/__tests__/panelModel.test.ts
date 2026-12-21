/**
 * 黑盒面板模型测试（f9 T6）——判据①②③的机械断言面。
 *
 * - 判据①（五区数据各自可回链）：逐区断言「呈现值 === 快照字段」+ asOf 来源
 *   （区 asOfMs === 快照该区 asOf 字段，非渲染时刻；模型零时钟注入）。
 * - 判据②（空闲定格）：view() 空闲期返回同一引用（引用相等）+ 深相等；同一快照
 *   重复 ingest 深相等；TIMELINE 锚定 capturedAtMs（同一快照同一柱形）。
 * - 判据③（三面词表不混写）：面③ 标签 = 五态原名（ABSENT 例外 = 「不适用」，
 *   裁决 #4）；UNKNOWN/FAILED 标记与 ACTIVE/IDLE 结构不相交；视图字符串零面①
 *   压缩词（在位/不明/不在）。
 *
 * 纪律：node 环境纯逻辑，不 import jsdom/DOM。
 */
import { describe, expect, it } from 'vitest'

import { EVENT_BUFFER_VISIBLE_LINES } from '../../shared/cadence'
import { COLOR_FAILED, COLOR_PRESENT } from '../../shared/chainGeometry'
import { PANEL_AREA1_ORDER } from '../../shared/spatialOrder'
import type { BlackboxSnapshot, EventTailItem, ModuleMatrixCell, ModuleUnitId, ProcessBusRow } from '../../collector/types'
import { mapSessionStatusToCanonicalAxes, type SessionStatus } from '../../collector/types'
import type { FiveState } from '../../shared/types'
import { THRESHOLDS } from '../../shared/probesRegistry'
import { PanelModel, face3Mark, face3RowLabel, projectPanelView } from '../panelModel'
import { TIMELINE_BUCKETS, TIMELINE_BUCKET_MS } from '../panelLayout'

const T0 = 10_000_000 // 采集时刻锚点（全部时间戳以此为基准，确定性）

function busRow(member: ProcessBusRow['member'], state: FiveState, latencyMs: number | null, detail?: Record<string, unknown>): ProcessBusRow {
  return {
    member,
    state,
    latencyMs,
    asOfMs: T0 - 500,
    enabledWhen: member === 'DEV' ? "mode==='dev'" : null,
    detail: detail ?? null
  }
}

const UNITS: ModuleUnitId[] = ['U0', 'U1', 'U2', 'U3', 'U4', 'U5', 'U5p', 'U6', 'U7', 'M8', 'M9']

function matrixCell(unitId: ModuleUnitId, state: FiveState): ModuleMatrixCell {
  return { unitId, state, lastActivityAtMs: state === 'ACTIVE' ? T0 - 1000 : null, reason: state === 'UNKNOWN' ? 'not_instrumented' : null }
}

/** 事件布点：T0-9s / T0-5s（10s 窗内 2 条）；T0-25s / T0-24s（桶 27 两条）；T0-115s（桶 18）；T0-400s（窗口外） */
function fixtureEvents(): EventTailItem[] {
  const at = (offsetMs: number) => T0 - offsetMs
  return [
    { seq: 4816, atMs: at(400_000), source: 'U1 账本', type: 'dispatch', summary: '窗口外老事件' },
    { seq: 4818, atMs: at(115_000), source: 'U1 账本', type: 'deny', summary: 'per_x deny' },
    { seq: 4820, atMs: at(25_000), source: 'U0 核事件流', type: 'dispatch_start', summary: 'a' },
    { seq: 4821, atMs: at(24_000), source: 'U0 核事件流', type: 'execution_start', summary: 'b' },
    { seq: 4822, atMs: at(9_000), source: 'M9 帧', type: 'frame 3', summary: 'fs事件' },
    { seq: 4823, atMs: at(5_000), source: 'U0 核事件流', type: 'tool_call', summary: 'c' }
  ]
}

function makeSnapshot(overrides: Partial<BlackboxSnapshot> = {}): BlackboxSnapshot {
  return {
    meta: { capturedAtMs: T0, uptimeMs: 2_531_000, schemaVersion: '1.10.0', distMd5: { blackbox: 'aa', idePanel: null } },
    processBus: [
      busRow('APP', 'ACTIVE', null, { elP50Ms: 2.1, elP99Ms: 3.3, apiListening: true }),
      busRow('KRL', 'ACTIVE', 312),
      busRow('BRG', 'FAILED', null),
      busRow('RND', 'IDLE', null, { loading: false, memoryKB: { workingSetSizeKB: 253_952 }, rendererCount: 1 }),
      busRow('WCH', 'UNKNOWN', null, { lifecycleState: 'BACKOFF', isHung: false, lastHeartbeatAtMs: null, heartbeat: null }),
      busRow('DEV', 'ABSENT', null)
    ],
    chainLine: { pulseAgeMs: null, state: 'continuous', T_path_ok_ms: THRESHOLDS.T_PATH_OK_MS, asOfMs: T0 - 400 },
    sessionRing: {
      sessions: [
        { sessionId: 'ses_7f3a', parentSessionId: null, kind: 'main', status: 'running', asOfMs: T0 - 252_000 },
        { sessionId: 'ses_91c2', parentSessionId: 'ses_7f3a', kind: 'child', status: 'running', asOfMs: T0 - 168_000 },
        { sessionId: 'ses_c803', parentSessionId: 'ses_7f3a', kind: 'child', status: 'unknown', asOfMs: T0 - 9_000 },
        { sessionId: 'ses_orph', parentSessionId: 'ses_gone', kind: 'child', status: 'idle', asOfMs: T0 - 1_000 }
      ],
      asOfMs: T0 - 300
    },
    moduleMatrix: {
      cells: [
        ...UNITS.map((u): ModuleMatrixCell => {
          if (u === 'U4' || u === 'U5') return matrixCell(u, 'UNKNOWN')
          if (u === 'U5p' || u === 'U7') return matrixCell(u, 'ABSENT')
          if (u === 'M9') return matrixCell(u, 'IDLE')
          return matrixCell(u, 'ACTIVE')
        })
      ],
      asOfMs: T0 - 200
    },
    governance: { pendingCount: 1, lockRoot: 'd:/repo（locked）', lastEventSummary: 'per_fe0745 deny', reason: null, asOfMs: T0 - 100 },
    eventTail: { events: fixtureEvents(), seqCursor: 4823, channelAlive: true, asOfMs: T0 - 50 },
    selfState: { blackboxOnline: true },
    ...overrides
  }
}

const IDLE_EXPORT = { stage: 'idle' as const, label: '', atMs: null, path: null, error: null }

const canonicalNote = (): string => 'canonical 词汇对齐：cancelled→interrupted(resumable=false)、unknown 观测未知不判死（跨模块核对）'

describe('判据①：五区 + TIMELINE + 顶栏逐值可回链（呈现值 === 快照字段 + asOf 来源）', () => {
  const snap = makeSnapshot()
  const v = projectPanelView(snap, IDLE_EXPORT)

  it('区 A · PROCESS BUS：6 行 = PANEL_AREA1_ORDER 同序；state/latency/asOf 逐行 === 快照行', () => {
    expect(v.areaA.rows.map((r) => r.member)).toEqual([...PANEL_AREA1_ORDER])
    for (const row of v.areaA.rows) {
      const src = snap.processBus.find((r) => r.member === row.member)!
      expect(row.state).toBe(src.state)
      expect(row.latencyMs).toBe(src.latencyMs)
      expect(row.asOfMs).toBe(src.asOfMs)
      expect(row.enabledWhen).toBe(src.enabledWhen ?? null)
    }
    // 行首符号同形对位（§4.2）：前 5 行 ◆ = 链成员，第 6 行 ◇ = DEV
    expect(v.areaA.rows.slice(0, 5).every((r) => r.marker === '◆' && r.isChainMember)).toBe(true)
    expect(v.areaA.rows[5].marker).toBe('◇')
    expect(v.areaA.rows[5].isChainMember).toBe(false)
    // 增量读数 = 探针 detail 原值投影（N5 EL p50/p99；N6 内存 MB；WCH 降级 lifecycle 如实呈现 #24）
    expect(v.areaA.rows[0].extras).toContain('EL p50 2.1ms p99 3.3ms')
    expect(v.areaA.rows[3].extras).toContain('248MB')
    expect(v.areaA.rows[4].extras).toContain('lifecycle BACKOFF')
    // 标题计数 = 真实在位计数（ACTIVE+IDLE；ABSENT/UNKNOWN/FAILED 不计）
    expect(v.areaA.presentCount).toBe(3)
    // 末行链线判定依据 = snapshot.chainLine 字段（pulseAgeMs 恒 null 为 T4 定格纪律，如实 '—'）
    expect(v.areaA.chainLine.state).toBe(snap.chainLine.state)
    expect(v.areaA.chainLine.tPathOkMs).toBe(snap.chainLine.T_path_ok_ms)
    expect(v.areaA.chainLine.asOfMs).toBe(snap.chainLine.asOfMs)
    expect(v.areaA.chainLine.pulseAgeMs).toBeNull()
    expect(v.areaA.asOfMs).toBe(snap.meta.capturedAtMs)
  })

  it('区 B · SESSION RING：树形序（主→子紧随；孤儿子会话如实列末尾）；runningCount 真实计数', () => {
    expect(v.areaB.sessions.map((s) => s.sessionId)).toEqual(['ses_7f3a', 'ses_91c2', 'ses_c803', 'ses_orph'])
    expect(v.areaB.sessions[1].isChild).toBe(true)
    expect(v.areaB.sessions[3].isChild).toBe(true) // 父不在视野内不丢弃真相
    expect(v.areaB.sessions.map((s) => s.status)).toEqual(['running', 'running', 'unknown', 'idle'])
    expect(v.areaB.runningCount).toBe(2)
    expect(v.areaB.asOfMs).toBe(snap.sessionRing.asOfMs)
    for (const s of v.areaB.sessions) {
      const src = snap.sessionRing.sessions.find((x) => x.sessionId === s.sessionId)!
      expect(s.asOfMs).toBe(src.asOfMs)
    }
  })

  it('区 B · 1.1.0 计数改源：runningCount=activeCount 全量（不被窗口截断），截断时 omittedCount 显式', () => {
    const s2 = makeSnapshot()
    // 模拟窗口视图：帧内仅 2 条，但全量 176、在跑 5、被截 174
    s2.sessionRing = {
      sessions: s2.sessionRing.sessions.slice(0, 2),
      totalCount: 176,
      activeCount: 5,
      omittedCount: 174,
      asOfMs: s2.sessionRing.asOfMs
    }
    const v2 = projectPanelView(s2, IDLE_EXPORT)
    expect(v2.areaB.sessions).toHaveLength(2)
    expect(v2.areaB.runningCount).toBe(5) // 计数=全量真相，非窗内统计（窗内 running 只有 2）
    expect(v2.areaB.totalCount).toBe(176)
    expect(v2.areaB.omittedCount).toBe(174)
    // 向后兼容：旧帧无计数字段 → 回落窗内统计、不编造
    const s3 = makeSnapshot()
    const v3 = projectPanelView(s3, IDLE_EXPORT)
    expect(v3.areaB.runningCount).toBe(2)
    expect(v3.areaB.totalCount).toBe(4)
    expect(v3.areaB.omittedCount).toBe(0)
  })

  it('区 C · EVENT FLOW：行 === 快照事件；seq 游标/通道存活/asOf 原值；流速 = @10s 窗实测 0.2/s', () => {
    expect(v.areaC.events).toEqual(snap.eventTail.events)
    expect(v.areaC.seqCursor).toBe(snap.eventTail.seqCursor)
    expect(v.areaC.channelAlive).toBe(snap.eventTail.channelAlive)
    expect(v.areaC.asOfMs).toBe(snap.eventTail.asOfMs)
    // 流速测量（非推断）：窗内 seq 4822/4823 两条 → 2/10s = 0.2/s
    expect(v.areaC.ratePerSec).toBe(0.2)
    expect(v.areaC.frozen).toBe(false)
  })

  it('区 D · MODULE MATRIX：格 === 快照 cell；activeCount = ACTIVE 真实计数；UNKNOWN 格携带 reason', () => {
    expect(v.areaD.cells).toHaveLength(11)
    for (const c of v.areaD.cells) {
      const src = snap.moduleMatrix.cells.find((x) => x.unitId === c.unitId)!
      expect(c.state).toBe(src.state)
      expect(c.lastActivityAtMs).toBe(src.lastActivityAtMs)
      expect(c.reason).toBe(src.reason ?? null)
    }
    expect(v.areaD.activeCount).toBe(6) // U0/U1/U2/U3/U6/M8
    expect(v.areaD.cells.find((c) => c.unitId === 'U4')!.reason).toBe('not_instrumented')
    expect(v.areaD.asOfMs).toBe(snap.moduleMatrix.asOfMs)
  })

  it('区 D · reasonLabel 缩写投影（批4修复② / 补修O-2）：命词表映射中文缩写；词表外显原码；无 reason 为 null', () => {
    // fixture 中 UNKNOWN 格 reason = not_instrumented（makeCell L41）→ 「未自报」
    const u4 = v.areaD.cells.find((c) => c.unitId === 'U4')!
    expect(u4.reasonLabel).toBe('未自报')
    // ACTIVE/IDLE 格无 reason → null
    const u0 = v.areaD.cells.find((c) => c.unitId === 'U0')!
    expect(u0.reasonLabel).toBeNull()
    // 补修O-2（人类裁决「补全 + 词表外显原码」，修正原断言「词表外→null」，非放宽）：
    // (a) 词表外码不再留白，显原始 reason 码（fail-visible）
    const snap2 = structuredClone(snap)
    snap2.moduleMatrix.cells.find((c) => c.unitId === 'U4')!.reason = 'brand_new_reason'
    const v2 = projectPanelView(snap2, { stage: 'idle', label: '', atMs: null, path: null, error: null })
    expect(v2.areaD.cells.find((c) => c.unitId === 'U4')!.reasonLabel).toBe('brand_new_reason')
    // (b) M9/M8 采集层原因码映射（orchestrator.ts:718/720）→ 中文缩写
    const snap3 = structuredClone(snap)
    snap3.moduleMatrix.cells.find((c) => c.unitId === 'M9')!.reason = 'no_heartbeat_surface_yet'
    snap3.moduleMatrix.cells.find((c) => c.unitId === 'M8')!.reason = 'no_activity_truth_surface_yet'
    const v3 = projectPanelView(snap3, { stage: 'idle', label: '', atMs: null, path: null, error: null })
    expect(v3.areaD.cells.find((c) => c.unitId === 'M9')!.reasonLabel).toBe('无心跳面')
    expect(v3.areaD.cells.find((c) => c.unitId === 'M8')!.reasonLabel).toBe('无活动面')
  })

  it('区 E · GATE / HUMAN + 顶栏：pendingCount/lockRoot/摘要/asOf 原值；uptime/capturedAt 原值', () => {
    expect(v.areaE.pendingCount).toBe(1)
    expect(v.areaE.lockRoot).toBe('d:/repo（locked）')
    expect(v.areaE.lastEventSummary).toBe('per_fe0745 deny')
    expect(v.areaE.asOfMs).toBe(snap.governance.asOfMs)
    expect(v.topbar.uptimeMs).toBe(snap.meta.uptimeMs)
    expect(v.topbar.pendingCount).toBe(snap.governance.pendingCount)
    expect(v.topbar.capturedAtMs).toBe(snap.meta.capturedAtMs)
  })

  it('TIMELINE：30 桶 × 10s 锚定 capturedAtMs；桶计数 = 真实事件落桶；刻度位置 = 桶索引', () => {
    expect(v.timeline.buckets).toHaveLength(TIMELINE_BUCKETS)
    expect(v.timeline.buckets[29].count).toBe(2) // T0-9s + T0-5s
    expect(v.timeline.buckets[27].count).toBe(2) // T0-25s + T0-24s
    expect(v.timeline.buckets[18].count).toBe(1) // T0-115s
    expect(v.timeline.maxCount).toBe(2)
    expect(v.timeline.buckets[29].ratio).toBe(1)
    expect(v.timeline.buckets[18].ratio).toBe(0.5)
    // 窗口外事件（T0-400s）不进任何桶——总入桶数 = 5
    expect(v.timeline.buckets.reduce((s, b) => s + b.count, 0)).toBe(5)
    // 桶边界锚定 capturedAtMs：末桶 [T0-10s, T0)
    const last = v.timeline.buckets[TIMELINE_BUCKETS - 1]
    expect(last.endMs).toBe(T0)
    expect(last.startMs).toBe(T0 - TIMELINE_BUCKET_MS)
    expect(v.timeline.scales).toEqual([
      { label: '-5m', bucketIndex: 0 },
      { label: '-3m', bucketIndex: 12 },
      { label: '-1m', bucketIndex: 24 },
      { label: 'now', bucketIndex: 30 }
    ])
    expect(v.timeline.asOfMs).toBe(T0)
  })

  it('TIMELINE 1.2.0：直方图权威源优先（自备 startMs/bySource 透传），旧帧无直方图回落事件反推', () => {
    // 直方图形状 = 桥接实测真值形态：30 桶零填充 + 分源计数（核/察/治）
    const buckets: Array<{ startMs: number; total: number; bySource: Record<string, number> }> = Array.from(
      { length: TIMELINE_BUCKETS },
      (_, i) => ({
        startMs: T0 - (TIMELINE_BUCKETS - i) * TIMELINE_BUCKET_MS,
        total: i === 29 ? 6 : i === 27 ? 3 : 0,
        bySource: (i === 29 ? { kernel: 4, watcher: 2 } : i === 27 ? { governance: 3 } : {}) as Record<string, number>
      })
    )
    const s2 = makeSnapshot({ activityHistogram: { bucketMs: TIMELINE_BUCKET_MS, buckets } })
    const v2 = projectPanelView(s2, IDLE_EXPORT)
    // 权威源优先：桶计数 = 直方图 total（事件窗反推会得出桶 29=2——被直方图覆盖）
    expect(v2.timeline.buckets[29].count).toBe(6)
    expect(v2.timeline.buckets[27].count).toBe(3)
    expect(v2.timeline.maxCount).toBe(6)
    expect(v2.timeline.buckets[29].ratio).toBe(1)
    expect(v2.timeline.buckets[27].ratio).toBe(0.5)
    expect(v2.timeline.buckets[29].bySource).toEqual({ kernel: 4, watcher: 2 })
    expect(v2.timeline.buckets.reduce((s, b) => s + b.count, 0)).toBe(9)
    // 旧帧回落：无直方图快照仍走事件窗反推（上方主测试即回归锚）
    const s3 = makeSnapshot()
    expect(s3.activityHistogram).toBeUndefined()
    const v3 = projectPanelView(s3, IDLE_EXPORT)
    expect(v3.timeline.buckets[29].count).toBe(2)
  })

  it('A3 fail-closed：快照缺行 → 该行 UNKNOWN 暗格（asOfMs=0 → 组件显示 —），不补假数据', () => {
    const partial = makeSnapshot({ processBus: [busRow('APP', 'ACTIVE', null)] })
    const pv = projectPanelView(partial, IDLE_EXPORT)
    expect(pv.areaA.rows).toHaveLength(6)
    const brg = pv.areaA.rows.find((r) => r.member === 'BRG')!
    expect(brg.state).toBe('UNKNOWN')
    expect(brg.asOfMs).toBe(0)
    expect(brg.mark).toEqual(face3Mark('UNKNOWN'))
  })

  it('有界硬要求（§九）：>200 事件 → 可见切片恰 200 行，保留最新', () => {
    const many: EventTailItem[] = Array.from({ length: 250 }, (_, i) => ({
      seq: i + 1,
      atMs: T0 - (250 - i) * 1000,
      source: 'U1 账本',
      type: 't',
      summary: `e${i + 1}`
    }))
    const pv = projectPanelView(makeSnapshot({ eventTail: { events: many, seqCursor: 250, channelAlive: true, asOfMs: T0 } }), IDLE_EXPORT)
    expect(pv.areaC.events).toHaveLength(EVENT_BUFFER_VISIBLE_LINES)
    expect(pv.areaC.events[0].seq).toBe(51)
    expect(pv.areaC.events[199].seq).toBe(250)
  })
})

describe('判据②：空闲定格（结构性：零时钟注入 + 视图缓存同一引用）', () => {
  it('无新输入：view() 连续两次返回同一引用（渲染输入不变 ⇒ 抓帧逐像素相同的测试层等价）', () => {
    const m = new PanelModel()
    m.ingestSnapshot(makeSnapshot())
    const a = m.view()
    const b = m.view()
    expect(a).toBe(b) // 引用相等——空闲期不存在任何重算
    expect(JSON.stringify(a)).toBe(JSON.stringify(b))
  })

  it('同一快照重复 ingest：视图深相等（电平推送重复帧不产生视觉漂移）', () => {
    const m = new PanelModel()
    m.ingestSnapshot(makeSnapshot())
    const a = JSON.stringify(m.view())
    m.ingestSnapshot(makeSnapshot())
    expect(JSON.stringify(m.view())).toBe(a)
  })

  it('空闲快照（零事件）：流速 0 → 显式定格行；TIMELINE 全零柱（静止即证据）', () => {
    const pv = projectPanelView(
      makeSnapshot({ eventTail: { events: [], seqCursor: null, channelAlive: true, asOfMs: T0 } }),
      IDLE_EXPORT
    )
    expect(pv.areaC.ratePerSec).toBe(0)
    expect(pv.areaC.frozen).toBe(true)
    expect(pv.timeline.maxCount).toBe(0)
    expect(pv.timeline.buckets.every((b) => b.count === 0 && b.ratio === 0)).toBe(true)
  })

  it('无快照：view() = null（诚实空态「尚无快照」，A3 不补假数据）', () => {
    expect(new PanelModel().view()).toBeNull()
  })
})

describe('判据③：三面词表不混写（面③ = 五态原名；UNKNOWN/FAILED 呈现与 ACTIVE/IDLE 不相交）', () => {
  it('face3RowLabel：四态原名逐字；ABSENT = 「不适用」（裁决 #4，标签仅三字无后缀）', () => {
    expect(face3RowLabel('ACTIVE')).toBe('ACTIVE')
    expect(face3RowLabel('IDLE')).toBe('IDLE')
    expect(face3RowLabel('UNKNOWN')).toBe('UNKNOWN')
    expect(face3RowLabel('FAILED')).toBe('FAILED')
    expect(face3RowLabel('ABSENT')).toBe('不适用')
  })

  it('face3Mark 不相交（I4 面板面投影）：UNKNOWN 虚线空心+?；FAILED 唯一赤；ACTIVE 米白实心；IDLE 米白空心', () => {
    const active = face3Mark('ACTIVE')
    const idle = face3Mark('IDLE')
    const absent = face3Mark('ABSENT')
    const unknown = face3Mark('UNKNOWN')
    const failed = face3Mark('FAILED')
    // UNKNOWN ≠ ACTIVE/IDLE 任一维度组合（虚线 + 问号 glyph 双重区分）
    expect(unknown.border).toBe('dashed')
    expect(unknown.glyph).toBe('?')
    expect(unknown.fill).toBeNull()
    expect(active.border).toBe('none')
    expect(idle.border).toBe('solid')
    expect(idle.glyph).toBeNull()
    // FAILED = 全局唯一赤（Q8）；与在位色（COLOR_PRESENT）不同色
    expect(failed.fill).toBe(COLOR_FAILED)
    expect(failed.fill).not.toBe(COLOR_PRESENT)
    expect(active.fill).toBe(COLOR_PRESENT)
    // ABSENT 同款实心点（裁决 #4），区分由标签承载——但其标签与 ACTIVE 不同词
    expect(absent).toEqual(active)
    expect(face3RowLabel('ABSENT')).not.toBe(face3RowLabel('ACTIVE'))
  })

  it('面板视图字符串零面①压缩词（在位/不明/不在不得跨面出现在面板标签）', () => {
    const v = projectPanelView(makeSnapshot(), IDLE_EXPORT)
    const labels = [...v.areaA.rows.map((r) => r.label), ...v.areaD.cells.map((c) => c.label)]
    for (const l of labels) {
      expect(['在位', '不明', '不在']).not.toContain(l)
    }
    // ABSENT 行/格的标签 = 「不适用」（面③ 与面② 的 ABSENT 呈现同源裁决 #4）
    expect(v.areaA.rows[5].label).toBe('不适用')
    expect(v.areaD.cells.find((c) => c.unitId === 'U7')!.label).toBe('不适用')
    // UNKNOWN 行标签仍为 UNKNOWN（五态原名）
    expect(v.areaA.rows[4].label).toBe('UNKNOWN')
  })
})

describe('[EXPORT] 脱敏进度反馈（#19：一次性事件驱动三态，fail-visible）', () => {
  it('sanitizing→sanitized→exported 逐帧迁移；路径以 invoke 返回为准；态持续不自动复位', () => {
    const m = new PanelModel()
    m.ingestSnapshot(makeSnapshot())
    expect(m.view()!.exportFeedback.stage).toBe('idle')
    m.ingestExportProgress('sanitizing', T0 + 10)
    expect(m.view()!.exportFeedback.label).toBe('正在脱敏')
    m.ingestExportProgress('sanitized', T0 + 20)
    expect(m.view()!.exportFeedback.label).toBe('已脱敏')
    m.ingestExportProgress('exported', T0 + 30)
    m.noteExportDone('d:/out/blackbox_20260918_143022')
    const fb = m.view()!.exportFeedback
    expect(fb.stage).toBe('exported')
    expect(fb.label).toBe('已导出')
    expect(fb.path).toBe('d:/out/blackbox_20260918_143022')
    expect(fb.atMs).toBe(T0 + 30) // as-of 自证：进度帧时刻
    // 一次性：无新输入则态持续（非周期动画，不自动消失）
    expect(m.view()!.exportFeedback.stage).toBe('exported')
  })

  it('导出失败 → 显式「导出失败」携带错误（fail-visible，不静默回 idle）', () => {
    const m = new PanelModel()
    m.ingestSnapshot(makeSnapshot())
    m.ingestExportProgress('sanitizing', T0 + 10)
    m.noteExportFailed('[BLACKBOX_EXPORT_FAILED] 目录不可写')
    const fb = m.view()!.exportFeedback
    expect(fb.stage).toBe('failed')
    expect(fb.label).toBe('导出失败')
    expect(fb.error).toContain('BLACKBOX_EXPORT_FAILED')
  })

  it('进度帧驱动 notify（每次迁移一次通知，事件驱动刷新的可观测面）', () => {
    const m = new PanelModel()
    let n = 0
    m.subscribe(() => n++)
    m.ingestSnapshot(makeSnapshot())
    m.ingestExportProgress('sanitizing', T0)
    m.ingestExportProgress('sanitized', T0)
    expect(n).toBe(3)
  })
})

describe('ingestSnapshot 合并语义（电平帧尾窗投影，2026-09-21 缺陷①）', () => {
  /** 全量快照：eventTail.events 恰 200 行，seq 1..200（模拟 getSnapshot 首帧满窗瀑布） */
  function fullSnapshot(): BlackboxSnapshot {
    const events: EventTailItem[] = Array.from({ length: EVENT_BUFFER_VISIBLE_LINES }, (_, i) => ({
      seq: i + 1,
      atMs: T0 - (EVENT_BUFFER_VISIBLE_LINES - i) * 1000,
      source: 'U0 核事件流',
      type: 'dispatch',
      summary: `满窗行 e${i + 1}`
    }))
    return makeSnapshot({
      eventTail: { events, seqCursor: EVENT_BUFFER_VISIBLE_LINES, channelAlive: true, asOfMs: T0 }
    })
  }

  it('用例1 · 尾窗电平帧不丢行：全量 200 行 + 尾窗 12 行（8 旧 seq 覆盖 + 4 新 seq 追加）→ 合并窗仍 200 行，滚动挤出最旧 4 行', () => {
    const m = new PanelModel()
    m.ingestSnapshot(fullSnapshot())
    // 尾窗帧：orchestrator runPanelTier 帧预算（2026-09-21 重定标 48KB，异常触发时）裁剪后的
    // 电平帧（events 仅最新尾窗若干行，
    // 行均 ~85B；同 seq 行内容会变——聚合行「▸ ×N」计数跳动即原位更新）
    const keptSeqs = [185, 188, 190, 192, 195, 197, 199, 200]
    const tailEvents: EventTailItem[] = [
      ...keptSeqs.map((seq, i) => ({
        seq,
        atMs: T0 + 500 - (keptSeqs.length - i) * 100,
        source: 'U0 核事件流',
        type: 'dispatch',
        summary: seq === 190 ? '▸ 生成中 ×99 跳动' : `尾窗行 e${seq}`
      })),
      ...[201, 202, 203, 204].map((seq, i) => ({
        seq,
        atMs: T0 + 500 + i * 100,
        source: 'U0 核事件流',
        type: 'tool_call',
        summary: `新行 e${seq}`
      }))
    ]
    m.ingestSnapshot(
      makeSnapshot({ eventTail: { events: tailEvents, seqCursor: 204, channelAlive: true, asOfMs: T0 + 500 } })
    )
    const events = m.view()!.areaC.events
    // 旧行保留 + 新行追加：唯一 seq 204 个 → 滚动窗 200 行（挤出 seq 1..4）
    expect(events).toHaveLength(EVENT_BUFFER_VISIBLE_LINES)
    expect(events[0].seq).toBe(5)
    expect(events[events.length - 1].seq).toBe(204)
    // 同 seq 聚合行显示新帧文本（后到覆盖——×N 跳动即原位更新）
    expect(events.find((e) => e.seq === 190)!.summary).toBe('▸ 生成中 ×99 跳动')
    // 挤出的最旧 4 行不在窗内；新行 4 条全部入窗
    expect(events.some((e) => e.seq <= 4)).toBe(false)
    expect([201, 202, 203, 204].every((s) => events.some((e) => e.seq === s))).toBe(true)
  })

  it('用例2 · 全量帧幂等：同一全量帧喂两次 → 仍 200 行且无重复 seq（重开面板/getSnapshot 重复帧不漂移）', () => {
    const m = new PanelModel()
    m.ingestSnapshot(fullSnapshot())
    m.ingestSnapshot(fullSnapshot())
    const events = m.view()!.areaC.events
    expect(events).toHaveLength(EVENT_BUFFER_VISIBLE_LINES)
    const seqs = events.map((e) => e.seq)
    expect(new Set(seqs).size).toBe(seqs.length) // 无重复 seq
    expect(seqs[0]).toBe(1)
    expect(seqs[seqs.length - 1]).toBe(200)
  })

  it('用例3 · 防御降级：新帧行 seq 非数字 → 整体替换不抛错（保守降级，宁可塌缩不可错乱）', () => {
    const m = new PanelModel()
    m.ingestSnapshot(fullSnapshot())
    const badEvents: EventTailItem[] = [
      { seq: null as unknown as number, atMs: T0 + 100, source: 'U0 核事件流', type: 'dispatch', summary: '异常帧行' },
      { seq: 201, atMs: T0 + 200, source: 'U0 核事件流', type: 'tool_call', summary: 'e201' }
    ]
    expect(() =>
      m.ingestSnapshot(
        makeSnapshot({ eventTail: { events: badEvents, seqCursor: 201, channelAlive: true, asOfMs: T0 + 200 } })
      )
    ).not.toThrow()
    // 整体替换：窗 = 新帧全部行（若误走合并路径，窗将是 202 个唯一 key 的滚动窗，长度 ≠ 2）
    expect(m.view()!.areaC.events).toHaveLength(badEvents.length)
  })
})

describe('BRG extras（20261215 事故 GAP-06：桥活 + 核通道坏/核 down vs 桥活健康可区分）', () => {
  function brgRow(detail: Record<string, unknown> | null, asOfMs: number = T0 - 500): ProcessBusRow {
    return { member: 'BRG', state: 'IDLE', latencyMs: 4, asOfMs, enabledWhen: null, detail }
  }

  function extrasOf(detail: Record<string, unknown> | null, asOfMs: number = T0 - 500): readonly string[] {
    const snap = makeSnapshot({ processBus: [brgRow(detail, asOfMs)] })
    const row = projectPanelView(snap, IDLE_EXPORT).areaA.rows.find((r) => r.member === 'BRG')!
    return row.extras
  }

  it('N1 真实载荷（detail.data）：channel + checked 年龄(stale) + backend 异常 + build stale 全部如实呈现', () => {
    const asOfMs = T0 - 500
    const extras = extrasOf(
      {
        ok: true,
        latencyMs: 4,
        status: 200,
        data: {
          kernelChannel: 'up',
          kernelCheckedAtMs: asOfMs - 125_000,
          kernel_backend: { health: false, state: 'down' },
          build: { stale: true }
        }
      },
      asOfMs
    )
    expect(extras).toContain('channel up')
    expect(extras).toContain('checked 125s ago (stale)')
    expect(extras).toContain('backend state=down health=false')
    expect(extras).toContain('build stale')
  })

  it('健康新鲜：channel down/up 原值、age ≤60s 不标 stale、backend 健康态可见、build fresh 不报 stale', () => {
    const asOfMs = T0 - 500
    const extras = extrasOf(
      {
        data: {
          kernelChannel: 'up',
          kernelCheckedAtMs: asOfMs - 3_000,
          kernel_backend: { health: true, state: 'up' },
          build: { stale: false }
        }
      },
      asOfMs
    )
    expect(extras).toContain('channel up')
    expect(extras).toContain('checked 3s ago')
    expect(extras).toContain('backend state=up health=true')
    expect(extras.some((e) => e.includes('stale'))).toBe(false)
  })

  it(canonicalNote(), () => {
    // canonical 词汇对齐（2026-12-15 U1b）：status 原值透传 + canonical 投影（仅对齐，非判死/终态判据）
    const snap = makeSnapshot({
      sessionRing: {
        sessions: [
          { sessionId: 'ses_a', parentSessionId: null, kind: 'main', status: 'cancelled', asOfMs: T0 },
          { sessionId: 'ses_b', parentSessionId: null, kind: 'main', status: 'unknown', asOfMs: T0 }
        ],
        asOfMs: T0
      }
    })
    const pv = projectPanelView(snap, IDLE_EXPORT)
    const cancelled = pv.areaB.sessions.find((s) => s.sessionId === 'ses_a')!
    const unknown = pv.areaB.sessions.find((s) => s.sessionId === 'ses_b')!
    expect(cancelled.status).toBe('cancelled')
    expect(cancelled.canonical).toEqual(mapSessionStatusToCanonicalAxes('cancelled' as SessionStatus))
    expect(cancelled.canonical.lifecycle).toBe('interrupted')
    expect(cancelled.canonical.terminalResumable).toBe(false)
    expect(unknown.status).toBe('unknown')
    expect(unknown.canonical).toEqual(mapSessionStatusToCanonicalAxes('unknown' as SessionStatus))
    expect(unknown.canonical.lifecycle).toBeNull()
    expect(unknown.canonical.lifecycle).not.toBe('failed')
  })

  it('缺字段不补默认值：只有 kernelChannel → 仅 channel 行；扁平 detail 回退同样可读', () => {
    expect(extrasOf({ data: { kernelChannel: 'unknown' } })).toEqual(['channel unknown'])
    const flat = extrasOf({
      kernelChannel: 'down',
      kernelCheckedAtMs: T0 - 500 - 61_000,
      kernel_backend: { state: 'down', health: false }
    })
    expect(flat).toContain('channel down')
    expect(flat).toContain('checked 61s ago (stale)')
    expect(flat).toContain('backend state=down health=false')
  })
})

describe('BRG 桥态可读性（20261216 修复：IDLE = 在位·空闲 / 活动窗非存活判据；不改 state/label/契约）', () => {
  /** 272px 列宽内可用宽 = 右栏宽 − 左右 padding(8×2) */
  const NARROW_INNER_PX = 272 - 16

  /** 等宽 11px 近似：CJK 全宽 11px，ASCII/符号 6.6px（保守上界估算） */
  const monoPx = (text: string): number =>
    [...text].reduce((sum, ch) => sum + (/[\u4e00-\u9fff]/.test(ch) ? 11 : 6.6), 0)

  function brgSnapshot(state: FiveState, detail: Record<string, unknown> | null): BlackboxSnapshot {
    const base = makeSnapshot()
    return {
      ...base,
      processBus: base.processBus.map((r) =>
        r.member === 'BRG' ? { ...r, state, latencyMs: 4, detail } : r
      )
    }
  }

  const HEALTHY_IDLE_DETAIL = {
    ok: true,
    latencyMs: 4,
    status: 200,
    data: {
      kernelChannel: 'up',
      kernelCheckedAtMs: T0 - 500 - 3_000,
      kernel_backend: { health: true, state: 'up' },
      build: { stale: false }
    }
  }

  it('BRG=IDLE：state 仍如实 IDLE、label 仍五态原名；新增 stateNote 可读为「在位·空闲」', () => {
    const row = projectPanelView(brgSnapshot('IDLE', HEALTHY_IDLE_DETAIL), IDLE_EXPORT).areaA.rows.find(
      (r) => r.member === 'BRG'
    )!
    expect(row.state).toBe('IDLE')
    expect(row.label).toBe('IDLE')
    expect(row.stateNote).toBe('在位·空闲')
    // 底层数据链不变：extras 原值仍完整保留
    expect(row.extras).toContain('channel up')
    expect(row.extras).toContain('checked 3s ago')
  })

  it('BRG 窄列优先项：272px 内两行可见构成含「在位·空闲」与 channel up / checked，且不超列宽', () => {
    const row = projectPanelView(brgSnapshot('IDLE', HEALTHY_IDLE_DETAIL), IDLE_EXPORT).areaA.rows.find(
      (r) => r.member === 'BRG'
    )!
    expect(row.stateNote).toBe('在位·空闲')
    expect(row.priorityExtras).toContain('channel up')
    expect(row.priorityExtras.some((e) => /^checked \d+s/.test(e))).toBe(true)
    // 行 1（◆ + 显示名 40px + 6px 方点 + label + 「· note」+ 4 个 5px gap）
    const line1Px = 11 + 40 + 6 + monoPx(row.label) + monoPx(`· ${row.stateNote}`) + 4 * 5
    expect(line1Px).toBeLessThanOrEqual(NARROW_INNER_PX)
    // 行 2（优先 liveness 片段 + 延迟）
    const line2 = [...row.priorityExtras, `${row.latencyMs}ms`].join(' · ')
    expect(line2).toContain('channel up')
    expect(line2).toMatch(/checked \d+s/)
    expect(monoPx(line2)).toBeLessThanOrEqual(NARROW_INNER_PX)
    // 旧单行全量（label + 全量 extras + 探于）确实超列宽——解释旧呈现为何只剩裸 IDLE
    const legacy = [row.label, ...row.extras, '探于 00:00:00'].join(' ')
    expect(monoPx(legacy)).toBeGreaterThan(NARROW_INNER_PX)
  })

  it('BRG=ACTIVE 同获活动窗注记「在位·活跃」；ACTIVE/IDLE 注记仅及于 BRG', () => {
    const pv = projectPanelView(brgSnapshot('ACTIVE', HEALTHY_IDLE_DETAIL), IDLE_EXPORT)
    const brg = pv.areaA.rows.find((r) => r.member === 'BRG')!
    expect(brg.label).toBe('ACTIVE')
    expect(brg.stateNote).toBe('在位·活跃')
    // 其他成员/其他态不得被赋予 BRG 存活语义（避免破坏既有 ACTIVE/IDLE 语义）
    for (const r of pv.areaA.rows.filter((x) => x.member !== 'BRG')) {
      expect(r.stateNote).toBeNull()
      expect(r.priorityExtras).toEqual([])
    }
    const rnd = pv.areaA.rows.find((r) => r.member === 'RND')!
    expect(rnd.label).toBe('IDLE')
    expect(rnd.stateNote).toBeNull()
  })

  it('BRG=UNKNOWN/FAILED 不加存活美化注记（错就是错；label 保持原名）', () => {
    for (const s of ['UNKNOWN', 'FAILED'] as const) {
      const row = projectPanelView(brgSnapshot(s, null), IDLE_EXPORT).areaA.rows.find((r) => r.member === 'BRG')!
      expect(row.state).toBe(s)
      expect(row.label).toBe(s)
      expect(row.stateNote).toBeNull()
      expect(row.priorityExtras).toEqual([])
    }
  })
})
