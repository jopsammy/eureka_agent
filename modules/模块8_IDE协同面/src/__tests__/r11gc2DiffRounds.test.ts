/**
 * F21 R11 G-C2 —— #8 轮次分组纯函数（diffRounds.ts）红先证（通道 A）。
 *
 * 变更档：.trae/documents/20261010_模块8_R11会话改动缓存与轮次diff.md（模块8-20261010-02）。
 *
 * 轮边界源裁决（任务书「先探明哪个源零契约可得」的探明结论）：
 * - 候选① cherry 会话消息时间轴（用户消息时间戳）→ 需在 cherry idePanelHost.ts 注入新
 *   host dep（该文件不在本组允许改动面）⇒ 本批不可得；
 * - 候选② idePanelContextBus affectedFiles 归属 → Ec7AffectedFile = {path,baseline,current}
 *   无时间/会话字段（idePanelContext.ts:22-26）⇒ 不可得；
 * - 实际源 = 既有 readFile IPC 返回的 stat.mtimeMs（零契约）× 时间窗聚类（gap 阈值），
 *   deleted/不可读条目 mtime 不可得 → 「时间未知」尾组（不伪造）。
 *
 * 判据：
 * - 3 文件跨 2 个时间窗（gap > 阈值）→ 2 轮组；roundIndex 时间升序 1..K；组内 mtime 升序；
 * - 组元信息：fromMs/toMs/addedCount（新增数徽标数据源）；
 * - 单窗（K=1）→ 空数组（优雅降级——调用方保持现状单列）；
 * - untimed（deleted/不可读）→ kind='unknown' 尾组（仅当 K>=2 时才有分组意义）；
 * - gapMs 可调（测试/标定口）。
 *
 * 红先证：改前 diffRounds.ts 不存在 → 动态 import 失败 → 全部断言红（RED）。
 */
import { describe, expect, it } from 'vitest'

import type { IdePanelSessionDiffEntry } from '../types'

type DiffRoundsModule = typeof import('../diffRounds')

let mod: DiffRoundsModule | null = null

async function loadModule(): Promise<void> {
  if (mod) return
  mod = (await import('../diffRounds').catch(() => null)) as DiffRoundsModule | null
}

const E = (path: string, kind: IdePanelSessionDiffEntry['kind']): IdePanelSessionDiffEntry => ({ path, kind })

const T0 = new Date('2026-10-10T10:00:00').getTime()

describe('R11 G-C2 diffRounds（轮次聚类纯函数）', () => {
  it('模块存在（改前红：diffRounds.ts 不存在）', async () => {
    await loadModule()
    expect(mod, '改前红：模块缺失').not.toBeNull()
  })

  it('3 文件跨 2 窗（gap 30min > 默认 10min）→ 2 轮组；roundIndex 1..2；组内 mtime 升序；addedCount 徽标', async () => {
    await loadModule()
    expect(mod, '器械自检：模块在场').not.toBeNull()
    const groups = mod!.clusterDiffRounds(
      [
        { entry: E('D:/ws/b.ts', 'modified'), mtimeMs: T0 + 60_000 },
        { entry: E('D:/ws/a.ts', 'modified'), mtimeMs: T0 },
        { entry: E('D:/ws/new.md', 'added'), mtimeMs: T0 + 30 * 60_000 }
      ],
      []
    )
    expect(groups).toHaveLength(2)
    expect(groups[0]!.kind).toBe('round')
    expect(groups[0]!.roundIndex).toBe(1)
    expect(groups[0]!.entries.map((e) => e.path)).toEqual(['D:/ws/a.ts', 'D:/ws/b.ts'])
    expect(groups[0]!.fromMs).toBe(T0)
    expect(groups[0]!.toMs).toBe(T0 + 60_000)
    expect(groups[0]!.addedCount).toBe(0)
    expect(groups[1]!.roundIndex).toBe(2)
    expect(groups[1]!.entries.map((e) => e.path)).toEqual(['D:/ws/new.md'])
    expect(groups[1]!.addedCount).toBe(1)
  })

  it('单窗（全部 gap < 阈值）→ 空数组（优雅降级：调用方保持现状单列）', async () => {
    await loadModule()
    expect(mod, '器械自检：模块在场').not.toBeNull()
    const groups = mod!.clusterDiffRounds(
      [
        { entry: E('D:/ws/a.ts', 'modified'), mtimeMs: T0 },
        { entry: E('D:/ws/b.ts', 'modified'), mtimeMs: T0 + 60_000 },
        { entry: E('D:/ws/c.ts', 'added'), mtimeMs: T0 + 2 * 60_000 }
      ],
      []
    )
    expect(groups, 'K=1 无分组意义 → 空（现状单列）').toEqual([])
  })

  it('untimed（deleted 等）→ kind=unknown 尾组（K>=2 时）；无 timed → 空（全未知不分组）', async () => {
    await loadModule()
    expect(mod, '器械自检：模块在场').not.toBeNull()
    const groups = mod!.clusterDiffRounds(
      [
        { entry: E('D:/ws/a.ts', 'modified'), mtimeMs: T0 },
        { entry: E('D:/ws/b.ts', 'added'), mtimeMs: T0 + 30 * 60_000 }
      ],
      [E('D:/ws/gone.ts', 'deleted')]
    )
    expect(groups).toHaveLength(3)
    const unknown = groups[2]!
    expect(unknown.kind).toBe('unknown')
    expect(unknown.roundIndex).toBeNull()
    expect(unknown.entries.map((e) => e.path)).toEqual(['D:/ws/gone.ts'])
    expect(unknown.fromMs).toBeNull()
    expect(unknown.toMs).toBeNull()

    expect(mod!.clusterDiffRounds([], [E('D:/ws/gone.ts', 'deleted')]), '全未知 → 不分组').toEqual([])
  })

  it('gapMs 可调：30min 阈值下原两轮并一轮 → 空；1ms 阈值下同窗也切分', async () => {
    await loadModule()
    expect(mod, '器械自检：模块在场').not.toBeNull()
    const timed = [
      { entry: E('D:/ws/a.ts', 'modified'), mtimeMs: T0 },
      { entry: E('D:/ws/b.ts', 'modified'), mtimeMs: T0 + 30 * 60_000 }
    ]
    expect(mod!.clusterDiffRounds(timed, [], 60 * 60_000), '阈值 60min → 单窗 → 空').toEqual([])
    const fine = mod!.clusterDiffRounds(
      [
        { entry: E('D:/ws/a.ts', 'modified'), mtimeMs: T0 },
        { entry: E('D:/ws/b.ts', 'modified'), mtimeMs: T0 + 5_000 }
      ],
      [],
      1_000
    )
    expect(fine).toHaveLength(2)
  })

  it('DIFF_ROUND_GAP_MS 常量导出（默认 10min——标定口，[V] 待人类验收校准）', async () => {
    await loadModule()
    expect(mod, '器械自检：模块在场').not.toBeNull()
    expect(mod!.DIFF_ROUND_GAP_MS).toBe(10 * 60 * 1000)
  })
})
