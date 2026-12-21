/**
 * F21 R13A（2026-10-11）：diff「缺改删」——假 deleted 复核修复回归（BFS 窗口位移场景）。
 *
 * 变更档：.trae/documents/20261011_模块8_R13A_diff缺改删.md（模块8-20261011-02）。
 *
 * 红先证（改前跑 RED——证据 test_reports/f21/r13/a/red_r13a_newtests.txt）：
 * - T1「窗口外文件不假 deleted」：改前 actual = deleted（截断窗口 +1 位移落出扫描被直判），断言失败；
 * - T2/T3 为反事实守卫（改前改后同真），区分力经反事实翻转两跑钉死（redproof 证据同目录）。
 *
 * 机理：BASELINE_MAX_FILES=2000 BFS 窗口（sessionBaseline.ts:56/:153-179）；捕获与 diff 同窗口
 * （:404-416）；会话内新增文件使窗口 +1 位移 ⇒ 边界文件跌出当前扫描 ≠ 磁盘删除（:418-424 改前无复核）。
 * 窗口位移以「2000 文件 + 字母序首位新增」确定性构造（NTFS readdir 字母序 = collation 序；本机
 * Node/Python 顺序双证见 test_reports/f21/r13/a/r13a_readdir_order.py）。
 */
import { mkdir, mkdtemp, rm, writeFile } from 'node:fs/promises'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'

import { BASELINE_MAX_FILES, captureBaseline, readBaseline, sessionDiff } from '../sessionBaseline'

const tmpRoot = process.env.TEMP || process.env.TMPDIR || '.'

/** 生成 f0001..fNNNN（4 位补零——字母序稳定）。 */
async function writeNumberedFiles(dir: string, count: number): Promise<string> {
  await mkdir(dir, { recursive: true })
  for (let i = 1; i <= count; i += 1) {
    await writeFile(join(dir, `f${String(i).padStart(4, '0')}.md`), 'x', 'utf-8')
  }
  return dir
}

describe('F21 R13A 假 deleted 复核（BFS 窗口位移场景）', () => {
  it('窗口位移：跌出 2000 扫描窗口的清单内文件（磁盘存在）不得判 deleted；真新增文件仍 added', async () => {
    const root = await mkdtemp(join(tmpRoot, 'r13a-win-'))
    const baselines = await mkdtemp(join(tmpRoot, 'r13a-win-base-'))
    try {
      const files = join(root, 'files')
      await writeNumberedFiles(files, BASELINE_MAX_FILES)

      await captureBaseline(baselines, root, 'r13a-win')
      // 器械自检：窗口恰好封顶且边界文件（f2000）在清单内——否则本场景不成立，结论不可判定
      const manifest = await readBaseline(baselines, 'r13a-win')
      const rp = root.replaceAll('\\', '/')
      expect(manifest.truncated, '器械自检：截断标志必须置位（否则测试场景未成立）').toBe(true)
      expect(
        manifest.files.some((f) => f.path === `${rp}/files/f2000.md`),
        '器械自检：边界文件 f2000 必须在捕获窗口内'
      ).toBe(true)

      // 窗口位移注入：新增文件排序位在字母序首位 ⇒ 必落入扫描窗口（结构性触发，非睡眠撞概率）
      await writeFile(join(files, '0000_new.md'), 'n', 'utf-8')

      const { changed } = await sessionDiff(baselines, 'r13a-win')
      const map = new Map(changed.map((c) => [c.path, c]))
      expect(map.get(`${rp}/files/0000_new.md`)?.kind, '窗口内新增 → added（位移来源自检）').toBe('added')
      // 核心断言（改前 RED：actual=deleted）
      expect(map.has(`${rp}/files/f2000.md`), '窗口外文件（磁盘存在且未变）不得假 deleted').toBe(false)
    } finally {
      await rm(root, { recursive: true, force: true })
      await rm(baselines, { recursive: true, force: true })
    }
  }, 90_000)

  it('反事实：真删文件（磁盘确不存在）仍如实 deleted；共存未删文件不入清单', async () => {
    const root = await mkdtemp(join(tmpRoot, 'r13a-del-'))
    const baselines = await mkdtemp(join(tmpRoot, 'r13a-del-base-'))
    try {
      await writeFile(join(root, 'gone.md'), 'gone\n', 'utf-8')
      await writeFile(join(root, 'stay.md'), 'stay\n', 'utf-8')
      await captureBaseline(baselines, root, 'r13a-del')
      await rm(join(root, 'gone.md'), { force: true })

      const { changed } = await sessionDiff(baselines, 'r13a-del')
      const rp = root.replaceAll('\\', '/')
      const map = new Map(changed.map((c) => [c.path, c]))
      expect(map.get(`${rp}/gone.md`)?.kind, '真删（ENOENT）→ 仍 deleted').toBe('deleted')
      expect(map.has(`${rp}/stay.md`)).toBe(false)
    } finally {
      await rm(root, { recursive: true, force: true })
      await rm(baselines, { recursive: true, force: true })
    }
  })

  it('守卫：有快照的 modified → diffable=true（「被改」内容级 diff 素材链可用）', async () => {
    const root = await mkdtemp(join(tmpRoot, 'r13a-mod-'))
    const baselines = await mkdtemp(join(tmpRoot, 'r13a-mod-base-'))
    try {
      const file = join(root, 'm.md')
      await writeFile(file, 'v1\n', 'utf-8')
      await captureBaseline(baselines, root, 'r13a-mod')
      await writeFile(file, 'v2-agent\n', 'utf-8')

      const { changed } = await sessionDiff(baselines, 'r13a-mod')
      const rp = root.replaceAll('\\', '/')
      const entry = changed.find((c) => c.path === `${rp}/m.md`) as { kind: string; diffable?: boolean } | undefined
      expect(entry?.kind).toBe('modified')
      expect(entry?.diffable, '快照在 → diffable=true（内容级 diff 可渲染）').toBe(true)
    } finally {
      await rm(root, { recursive: true, force: true })
      await rm(baselines, { recursive: true, force: true })
    }
  })
})
