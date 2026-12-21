/**
 * F21 R11 G-C2 —— #8 会话改动轮次分组（纯逻辑；2026-10-10）。
 *
 * 变更档：.trae/documents/20261010_模块8_R11会话改动缓存与轮次diff.md（模块8-20261010-02）。
 * 人类裁决形态（登记档 §六-4）：「轮次折叠 + 顺序导航——单文件可点 + 整轮跨文件连续导航」。
 *
 * 轮边界源裁决（任务书「先探明哪个源零契约可得」的探明结论，均经代码实证）：
 * - 候选① cherry 会话消息时间轴（用户消息时间戳；子会话经 parentSessionId 归主轮）→
 *   渲染层不可达：消息历史经 redux/Dexie（cherry 渲染层内部），模块8 唯一合法通道 =
 *   idePanelHost 注入（idePanelHost.ts）——该文件不在本组允许改动面 ⇒ 本批不可得；
 * - 候选② idePanelContextBus affectedFiles 归属 → Ec7AffectedFile = {path, baseline,
 *   current}（idePanelContext.ts）无时间/会话字段 ⇒ 不可得；
 * - 实际源 = **既有 readFile IPC 的 stat.mtimeMs（零契约）× 时间窗聚类**：一轮人类提交后
 *   agent（主+子）集中写文件，轮间通常存在人类阅读/思考的空歇 ⇒ mtime 时间窗近似轮边界。
 *   ⚠️ 近似性如实登记：短间歇（<gap 阈值）的连续两轮会并轮；单轮内超长作业（>gap）会被
 *   切分——阈值 DIFF_ROUND_GAP_MS 为标定口（[V] 待人类验收校准），错分只影响分组呈现，
 *   不影响单文件 diff 正确性。
 * - deleted/不可读条目 mtime 不可得（文件已不存在）→ 「时间未知」尾组（不伪造）。
 *
 * 会话改动 IPC payload 无轮次字段且本批零契约变更 ⇒ 本模块纯渲染层 join，不触 public/。
 */
import type { IdePanelSessionDiffEntry } from './types'

/**
 * 轮切分时间窗阈值（默认 10 分钟）。mtime 相邻两文件间隔 > 阈值即切新轮。
 * 标定口：导出常量供测试与后续人类验收校准（[V]；改动须同步变更档失效矩阵）。
 */
export const DIFF_ROUND_GAP_MS = 10 * 60 * 1000

/** 轮组视图（呈现层消费）。 */
export interface DiffRoundGroup {
  /** round=时间窗轮（roundIndex 1..K 时间升序）；unknown=时间未知尾组（deleted/不可读）。 */
  kind: 'round' | 'unknown'
  /** 轮序（1-based，时间升序——最旧=1）；unknown 组为 null。 */
  roundIndex: number | null
  entries: IdePanelSessionDiffEntry[]
  /** 组内 mtime 窗（unknown 组 null）。 */
  fromMs: number | null
  toMs: number | null
  /** 新增文件数（kind='added'——组头徽标数据源）。 */
  addedCount: number
}

export interface DiffRoundTimedInput {
  entry: IdePanelSessionDiffEntry
  /** readFile stat.mtimeMs（当前磁盘真值）。 */
  mtimeMs: number
}

/**
 * mtime 时间窗聚类（纯函数——测试直钉）：
 * - timed 按 mtime 升序稳定排序；相邻间隔 > gapMs 切新轮；roundIndex 时间升序 1..K；
 * - 组内条目按 mtime 升序（轮内时间线叙事序）；
 * - untimed 追加 kind='unknown' 尾组（仅当 K>=2 时返回——分组有呈现意义）；
 * - K<=1 → 空数组（优雅降级：调用方保持现状单列——join 失败/单轮会话不分栏）。
 */
export function clusterDiffRounds(
  timed: DiffRoundTimedInput[],
  untimed: IdePanelSessionDiffEntry[],
  gapMs: number = DIFF_ROUND_GAP_MS
): DiffRoundGroup[] {
  const sorted = [...timed].sort((a, b) => a.mtimeMs - b.mtimeMs)
  const rounds: DiffRoundTimedInput[][] = []
  for (const item of sorted) {
    const current = rounds[rounds.length - 1]
    const prev = current?.[current.length - 1]
    if (!prev || item.mtimeMs - prev.mtimeMs > gapMs) {
      rounds.push([item])
    } else {
      current!.push(item)
    }
  }
  if (rounds.length <= 1) return []
  const groups: DiffRoundGroup[] = rounds.map((items, i) => ({
    kind: 'round',
    roundIndex: i + 1,
    entries: items.map((it) => it.entry),
    fromMs: items[0]!.mtimeMs,
    toMs: items[items.length - 1]!.mtimeMs,
    addedCount: items.filter((it) => it.entry.kind === 'added').length
  }))
  if (untimed.length > 0) {
    groups.push({
      kind: 'unknown',
      roundIndex: null,
      entries: [...untimed],
      fromMs: null,
      toMs: null,
      addedCount: untimed.filter((e) => e.kind === 'added').length
    })
  }
  return groups
}

/** 轮组头时间窗文案（HH:mm–HH:mm，本地时区；unknown 组返回空串）。 */
export function formatRoundClock(fromMs: number | null, toMs: number | null): string {
  if (fromMs === null || toMs === null) return ''
  const two = (n: number) => String(n).padStart(2, '0')
  const fmt = (ms: number) => {
    const d = new Date(ms)
    return `${two(d.getHours())}:${two(d.getMinutes())}`
  }
  return `${fmt(fromMs)}–${fmt(toMs)}`
}
