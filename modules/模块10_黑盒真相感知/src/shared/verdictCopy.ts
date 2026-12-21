/**
 * 判词层纯函数（f9 措辞层 P2）——三面（链 hover / 面板五区 / 导出）共用的唯一判词实现。
 *
 * 冻结依据：变更档 20260922_模块10_blackbox措辞层设计.md §2.3 分面判据 + §2.4 判词模板
 * （P0 人类 [V] 批准；GN-004 三轮审查 H-1/H-2/高-1 全部闭合）。
 *
 * 硬纪律：
 *  - 纯函数：只吃窄参数（显式接口，不 import collector/ui 类型），零时钟、零 I/O、
 *    零 Date.now()——同快照同判词（R4 定格判据②；fmtClock 只做 ms→字面的确定性格式化）。
 *  - 模板闭集：全部判词/读数由 VERDICT_TEMPLATES 常量填充而成，禁止自由拼接。
 *  - 成因中立（高-1）：链面/A 区判词不得含成因词——两面均无 reason 字段，
 *    FAILED 值域含 http_5xx，断言字段支撑不了的成因一律不写。
 *  - UNKNOWN 静默（H-1）：面① 仅 FAILED 出判词；「问不到」下放 A 区。
 *  - 白名单外必出判词（H-2）：异常侧不穷举，静默侧（D_SILENT_REASONS）穷举；
 *    表外码一律示原码（fail-visible）。
 *  - 机械断言载体 = src/shared/__tests__/verdictCopy.test.ts（六条断言，缺一转红）。
 */
import type { BringupExtraItem, ChainMember, FiveState } from './types'
import { MEMBER_DISPLAY, REASON_PREFIX_RULES, REASON_ZH } from './lexicon'

/** 面① 链帧态值域（链帧永不产 ABSENT——orchestrator 映射 + compress fail-closed） */
export type NonAbsentState = Exclude<FiveState, 'ABSENT'>

/** 面① 判词输入（窄参数；member 用于成因中立的成员点名，非成因断言） */
export interface ChainVerdictNode {
  readonly member: ChainMember
  readonly state: NonAbsentState
}

/** A 区判词输入行（窄参数；对齐 PanelBusRowView 字段名，P3 免转换） */
export interface AreaVerdictRow {
  readonly member: ChainMember | BringupExtraItem
  readonly state: FiveState
  readonly latencyMs: number | null
}

/** D 区判词输入格（窄参数；reason 为自由字符串——表外码示原码） */
export interface ModuleVerdictCell {
  readonly state: FiveState
  readonly reason: string | null
}

/** C 区读数输入（窄参数；静止秒数 = capturedAtMs − lastEventAtMs，同快照内确定性推导） */
export interface AreaCHeadlineInput {
  readonly ratePerSec: number
  readonly seqCursor: number | null
  readonly channelAlive: boolean | null
  readonly lastEventAtMs: number | null
  readonly capturedAtMs: number
}

// ---------- 模板闭集（§2.4；禁止自由拼接——全部输出由此填充） ----------

/** 判词/读数句式常量（快照钉死；改动 = 措辞变更，须回变更档走复核） */
export const VERDICT_TEMPLATES = {
  chainAllPresent: '全链在位',
  chainCount: '{p} 项在位 · {u} 项不明',
  chainFailed: '{p} 项在位 · {f} 项不在（{names}）',
  aRespond: '{p}/{t} 有应答',
  aFailed: '{names} 不在',
  aUnknown: '{names} 不明（问不到）',
  aSlowest: '最慢 {ms}ms（{zh}）',
  bRunning: '{n} 条会话在跑 RUNNING',
  cFlowing: '流入中 · {rate} 条/秒',
  cStatic: '静止 {sec}s',
  cStaticBare: '静止',
  cSeq: '已收 seq {seq}',
  cLast: '最近一条 {clock}',
  cChannelAlive: '通道活',
  cChannelDead: '通道断',
  cChannelUnknown: '通道 —',
  dActive: '{t} 格中 {a} 格近期有活动',
  dUnknown: '{n} 格不明（{items}）',
  ePending: '待你裁决 PENDING：{n} 件',
  eUnreadable: '待裁决不明（{reason}）',
  ePendingExtra: 'PENDING {n}',
  dash: '—'
} as const

/** 模板静态词表（机械断言扫描面：禁用词 / 成因词不得混入）。
 *  O-P1P2-3 收口（GN-004 第 4 轮）：由 VERDICT_TEMPLATES 按占位符切分自动派生——
 *  模板加词自动进扫描面，消除手工清单同步盲区；快照断言钉派生结果。 */
export const VERDICT_LEXEMES: readonly string[] = [
  ...new Set(
    Object.values(VERDICT_TEMPLATES)
      .flatMap((t) => t.split(/\{[a-z]+\}/))
      .map((s) => s.trim())
      .filter(Boolean)
  )
]

/** D 区常态白名单（§2.3；静默侧穷举——可完备，随 orchestrator 字面量增长同步维护。
 *  复核触发器：白名单内码若在实测中造成常驻判词，调整白名单并登记理由。） */
export const D_SILENT_REASONS: readonly string[] = [
  'not_instrumented',
  'no_truth_surface_yet',
  'no_activity_truth_surface_yet',
  'no_heartbeat_surface_yet',
  'probe_not_run',
  'probe_disabled'
] as const

// ---------- 成因码翻译（§2.4 可选翻译表：命中则译，未命中一律示原码） ----------

/** 翻译成因码：REASON_ZH 精确命中 → 译名；前缀规则命中 → 兜底译；否则原码（fail-visible） */
export function translateReason(code: string): string {
  const exact = REASON_ZH[code]
  if (exact !== undefined) return exact
  for (const rule of REASON_PREFIX_RULES) {
    const m = code.match(rule.re)
    if (m) return rule.zh(m)
  }
  return code
}

// ---------- 时刻格式化（确定性：ms → HH:MM:SS 字面，不读当前时刻） ----------

function fmtClock(ms: number): string {
  const d = new Date(ms)
  const p = (n: number): string => String(n).padStart(2, '0')
  return `${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`
}

// ---------- 面① 链（§2.3：仅 FAILED 出判词；UNKNOWN 静默；首行计数白描为读数） ----------

/**
 * 面① 判词位：存在 FAILED → `N 项在位 · M 项不在（成员显示名）`（成因中立——只点名，不断言成因）；
 * 仅 UNKNOWN → null（H-1：面① 无法区分探针未启用与真不明，任何 UNKNOWN 判词都会把
 * WCH 计划内惰性打成常态报警）；ACTIVE/IDLE/全在位 → null。
 */
export function chainJudgement(nodes: readonly ChainVerdictNode[]): string | null {
  const failed = nodes.filter((n) => n.state === 'FAILED')
  if (failed.length === 0) return null
  const present = nodes.filter((n) => n.state === 'ACTIVE' || n.state === 'IDLE').length
  const names = failed.map((n) => MEMBER_DISPLAY[n.member]).join('、')
  return VERDICT_TEMPLATES.chainFailed.replace('{p}', String(present)).replace('{f}', String(failed.length)).replace('{names}', names)
}

/**
 * 面① 首行计数白描（读数，非判词）：全在位 → `全链在位`；有不明 → `N 项在位 · M 项不明`；
 * 有不在 → 判词位文本（成因中立）。不着色、不示警、不使用警示语气。
 */
export function chainHeadline(nodes: readonly ChainVerdictNode[]): string {
  const judgement = chainJudgement(nodes)
  if (judgement !== null) return judgement
  const present = nodes.filter((n) => n.state === 'ACTIVE' || n.state === 'IDLE').length
  const unknown = nodes.filter((n) => n.state === 'UNKNOWN').length
  if (unknown > 0) {
    return VERDICT_TEMPLATES.chainCount.replace('{p}', String(present)).replace('{u}', String(unknown))
  }
  return VERDICT_TEMPLATES.chainAllPresent
}

// ---------- A 区 链位（§2.3：ABSENT 静默 / FAILED 判词成因中立 / UNKNOWN 判词「问不到」） ----------

/**
 * A 区标题读数 + 判词：`N/6 有应答`（分母 = 行数，ABSENT 静默不计段）；
 * FAILED → `名 不在`（成因中立）；UNKNOWN → `名 不明（问不到）`（问不到是访问事实，非成因断言）；
 * 常态（无判词段）才附 `最慢 Nms（单字）`（样张逐字定稿 `（核）`；判词优先，行宽克制）。
 */
export function areaAHeadline(rows: readonly AreaVerdictRow[]): string {
  const total = rows.length
  const present = rows.filter((r) => r.state === 'ACTIVE' || r.state === 'IDLE').length
  const failed = rows.filter((r) => r.state === 'FAILED')
  const unknown = rows.filter((r) => r.state === 'UNKNOWN')
  const parts: string[] = [VERDICT_TEMPLATES.aRespond.replace('{p}', String(present)).replace('{t}', String(total))]
  if (failed.length > 0) {
    parts.push(VERDICT_TEMPLATES.aFailed.replace('{names}', failed.map((r) => MEMBER_DISPLAY[r.member]).join('、')))
  }
  if (unknown.length > 0) {
    parts.push(VERDICT_TEMPLATES.aUnknown.replace('{names}', unknown.map((r) => MEMBER_DISPLAY[r.member]).join('、')))
  }
  if (failed.length === 0 && unknown.length === 0) {
    let slowest: { row: AreaVerdictRow; ms: number } | null = null
    for (const r of rows) {
      if (r.latencyMs === null) continue
      if (slowest === null || r.latencyMs > slowest.ms) slowest = { row: r, ms: r.latencyMs }
    }
    if (slowest !== null) {
      parts.push(
        VERDICT_TEMPLATES.aSlowest.replace('{ms}', String(slowest.ms)).replace('{zh}', MEMBER_DISPLAY[slowest.row.member].charAt(0))
      )
    }
  }
  return parts.join(' · ')
}

// ---------- B 区 语环（读数：在跑 = running 计数，态名 RUNNING 保留在后） ----------

/** B 区标题读数：`N 条会话在跑 RUNNING`（纯计数，0 也如实显示） */
export function areaBHeadline(runningCount: number): string {
  return VERDICT_TEMPLATES.bRunning.replace('{n}', String(runningCount))
}

// ---------- C 区 事件流（§2.3：静止是读数不是判词；同快照内推导秒数） ----------

/** C 区标题读数：流动 `流入中 · X 条/秒 · 已收 seq N · 通道活` / 静止 `静止 Ns · 最近一条 HH:MM:SS · 通道活`。
 *  缺失字段如实省略或示 `—`，不补默认值（A3）。 */
export function areaCHeadline(input: AreaCHeadlineInput): string {
  const channel =
    input.channelAlive === null
      ? VERDICT_TEMPLATES.cChannelUnknown
      : input.channelAlive
        ? VERDICT_TEMPLATES.cChannelAlive
        : VERDICT_TEMPLATES.cChannelDead
  const parts: string[] = []
  if (input.ratePerSec > 0) {
    parts.push(VERDICT_TEMPLATES.cFlowing.replace('{rate}', input.ratePerSec.toFixed(1)))
    if (input.seqCursor !== null) parts.push(VERDICT_TEMPLATES.cSeq.replace('{seq}', String(input.seqCursor)))
  } else if (input.lastEventAtMs !== null) {
    const sec = Math.max(0, Math.round((input.capturedAtMs - input.lastEventAtMs) / 1000))
    parts.push(VERDICT_TEMPLATES.cStatic.replace('{sec}', String(sec)))
    parts.push(VERDICT_TEMPLATES.cLast.replace('{clock}', fmtClock(input.lastEventAtMs)))
  } else {
    parts.push(VERDICT_TEMPLATES.cStaticBare)
    if (input.seqCursor !== null) parts.push(VERDICT_TEMPLATES.cSeq.replace('{seq}', String(input.seqCursor)))
  }
  parts.push(channel)
  return parts.join(' · ')
}

// ---------- D 区 模块矩阵（§2.3：默认出判词示原码；仅常态白名单静默） ----------

/**
 * D 区标题：白名单外格 > 0 → `N 格不明（译名/原码 列表）`（判词，异常侧不穷举）；
 * 否则 → `11 格中 N 格近期有活动`（常态读数）。ABSENT 格（无 reason）静默。
 */
export function areaDHeadline(cells: readonly ModuleVerdictCell[]): string {
  const flagged = cells.filter((c) => c.reason !== null && !D_SILENT_REASONS.includes(c.reason))
  if (flagged.length > 0) {
    const items = [...new Set(flagged.map((c) => translateReason(c.reason as string)))].join(' / ')
    return VERDICT_TEMPLATES.dUnknown.replace('{n}', String(flagged.length)).replace('{items}', items)
  }
  const active = cells.filter((c) => c.state === 'ACTIVE').length
  return VERDICT_TEMPLATES.dActive.replace('{t}', String(cells.length)).replace('{a}', String(active))
}

// ---------- E 区 闸门（§2.3：>0 判词 / ===0 判词位静默 / ===null 判词「待裁决不明」） ----------

/** E 区判词位：pendingCount>0 → `待你裁决 PENDING：N 件`；===0 → null（判词位静默，
 *  读数在 extra 位）；===null → `待裁决不明（译名/原码）`（reason 透传 enabledWhen 表达式
 *  原码时如实示原码，不加解释、不猜成因——fail-visible）。 */
export function gatePendingVerdict(pendingCount: number | null, reason: string | null): string | null {
  if (pendingCount === null) {
    const shown = reason !== null ? translateReason(reason) : VERDICT_TEMPLATES.dash
    return VERDICT_TEMPLATES.eUnreadable.replace('{reason}', shown)
  }
  if (pendingCount === 0) return null
  return VERDICT_TEMPLATES.ePending.replace('{n}', String(pendingCount))
}

/** E 区 extra 读数位：`PENDING N` / `PENDING —`（null = 探针不可判定，如实示占位） */
export function gatePendingExtra(pendingCount: number | null): string {
  return VERDICT_TEMPLATES.ePendingExtra.replace('{n}', pendingCount === null ? VERDICT_TEMPLATES.dash : String(pendingCount))
}
