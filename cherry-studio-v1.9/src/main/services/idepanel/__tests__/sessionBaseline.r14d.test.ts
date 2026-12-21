/**
 * F21 R14D —— 轮起点快照（B2「该轮净变化」前态素材）主进程语义测试（通道 A · 红先证）。
 *
 * 变更档：.trae/documents/20261011_模块8_R14D_diff按轮快照.md（模块8-20261011-03）。
 * 人类裁决：按轮（B2）方案——「轮起点 vs 轮终点 = 该轮净变化」；本文件钉主进程侧：
 * - 脏集捕获：轮起点「当前指纹 ≠ 基线指纹」的文件，把**当前内容**镜像入轮快照根；
 * - 单轮保留：每次捕获先 rotate（上一轮陈旧条目清除——deleted 文件不残留）；
 * - 预算对齐基线：>256KB / 二进制（NUL）/ 超预算不写；与基线同跳过集（walkFiles 同窗口）；
 * - 幂等：同轮重复捕获结果一致（内容与计数稳定）；
 * - 接线：idePanelBaselineWiring 每轮 runBeforeFirstPrompt 依序「先基线（幂等）→ 后轮快照」；
 * - 缺基线 → BaselineNotFoundError（handler 层降级 warn，不阻断对话）。
 *
 * 红先证：本文件对改前实现（无 captureRoundSnapshot/roundSnapshotRoot 导出）跑 RED——
 * 新导出经 unknown-cast 可选访问（改前 collect 不炸，红来自 typeof/行为断言）。
 * 实施后 GREEN；证据 test_reports/f21/r14/fd/。
 */
import { mkdir, mkdtemp, readFile, rm, writeFile } from 'node:fs/promises'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'

import {
  BaselineNotFoundError,
  BASELINE_SNAPSHOT_MAX_BYTES,
  captureBaseline,
  idePanelBaselineWiring,
  readBaseline,
  resetBeforeFirstPromptHandlers,
  runBeforeFirstPrompt
} from '../sessionBaseline'

const tmpRoot = process.env.TEMP || process.env.TMPDIR || '.'

/** R14D 新导出（改前不存在——可选访问，红来自断言而非 collect 炸）。 */
interface R14DModule {
  captureRoundSnapshot?: (
    baselinesDir: string,
    sessionId: string
  ) => Promise<{ dirtyCount: number; capturedCount: number; capturedBytes: number }>
  roundSnapshotRoot?: (baselinesDir: string, sessionId: string) => string
}

async function r14d(): Promise<R14DModule> {
  return (await import('../sessionBaseline')) as unknown as R14DModule
}

/** 镜像路径（与实现同构：toPosix + 去 ':'；见 sessionBaseline.ts mirrorEntryPath）。 */
function mirrorEntry(absPath: string): string {
  return absPath.replaceAll('\\', '/').replaceAll(':', '')
}

function roundEntryPath(roundRoot: string, absPath: string): string {
  return join(roundRoot, mirrorEntry(absPath))
}

describe('R14D 轮起点快照（captureRoundSnapshot）', () => {
  it('脏集捕获 + rotate 单轮保留：轮起点脏文件内容镜像；删除/未脏条目不入；上一轮陈旧清除', async () => {
    const mod = await r14d()
    expect(typeof mod.captureRoundSnapshot, '改前红：captureRoundSnapshot 不存在').toBe('function')
    expect(typeof mod.roundSnapshotRoot, '改前红：roundSnapshotRoot 不存在').toBe('function')
    const root = await mkdtemp(join(tmpRoot, 'r14d-dirty-'))
    const baselines = await mkdtemp(join(tmpRoot, 'r14d-dirty-base-'))
    try {
      const a = join(root, 'a.md')
      const b = join(root, 'b.md')
      const d = join(root, 'd.md')
      await writeFile(a, 'A-v1\n', 'utf-8')
      await writeFile(b, 'B-v1\n', 'utf-8')
      await writeFile(d, 'D-v1\n', 'utf-8')
      await captureBaseline(baselines, root, 'sess-r14d')

      // ---- 轮1 内改动：a 改 / d 改 / b 未动 ----
      await writeFile(a, 'A-v2-round1\n', 'utf-8')
      await writeFile(d, 'D-v2-round1\n', 'utf-8')

      // 轮2 起点捕获：dirty = {a, d}
      const r1 = await mod.captureRoundSnapshot!(baselines, 'sess-r14d')
      expect(r1.dirtyCount, '脏集 = 与基线指纹不同的文件').toBe(2)
      expect(r1.capturedCount).toBe(2)
      const roundRoot = mod.roundSnapshotRoot!(baselines, 'sess-r14d')
      expect(await readFile(roundEntryPath(roundRoot, a), 'utf-8'), '轮起点内容 = 该轮净变化基准').toBe(
        'A-v2-round1\n'
      )
      expect(await readFile(roundEntryPath(roundRoot, d), 'utf-8')).toBe('D-v2-round1\n')
      await expect(readFile(roundEntryPath(roundRoot, b), 'utf-8'), '未脏文件不入轮快照').rejects.toBeTruthy()

      // ---- 轮2 内改动：a 再改 / d 删除 / c 新建 ----
      await writeFile(a, 'A-v3-round2\n', 'utf-8')
      await rm(d, { force: true })
      const c = join(root, 'c.md')
      await writeFile(c, 'C-new-round2\n', 'utf-8')

      // 轮3 起点捕获：rotate 清上一轮 + dirty = {a, c}
      const r2 = await mod.captureRoundSnapshot!(baselines, 'sess-r14d')
      expect(r2.dirtyCount).toBe(2)
      expect(r2.capturedCount).toBe(2)
      expect(await readFile(roundEntryPath(roundRoot, a), 'utf-8')).toBe('A-v3-round2\n')
      expect(await readFile(roundEntryPath(roundRoot, c), 'utf-8'), '轮内新建文件（dirty=added）入轮快照').toBe(
        'C-new-round2\n'
      )
      await expect(
        readFile(roundEntryPath(roundRoot, d), 'utf-8'),
        'rotate：上一轮陈旧条目清除（删除文件不残留）'
      ).rejects.toBeTruthy()
      await expect(readFile(roundEntryPath(roundRoot, b), 'utf-8')).rejects.toBeTruthy()
    } finally {
      await rm(root, { recursive: true, force: true })
      await rm(baselines, { recursive: true, force: true })
    }
  })

  it('幂等：同轮重复捕获（其间无改动）内容与计数稳定', async () => {
    const mod = await r14d()
    expect(typeof mod.captureRoundSnapshot, '改前红：captureRoundSnapshot 不存在').toBe('function')
    const root = await mkdtemp(join(tmpRoot, 'r14d-idem-'))
    const baselines = await mkdtemp(join(tmpRoot, 'r14d-idem-base-'))
    try {
      const f = join(root, 'f.txt')
      await writeFile(f, 'v1\n', 'utf-8')
      await captureBaseline(baselines, root, 'sess-r14d-idem')
      await writeFile(f, 'v2-round1\n', 'utf-8')

      const first = await mod.captureRoundSnapshot!(baselines, 'sess-r14d-idem')
      const second = await mod.captureRoundSnapshot!(baselines, 'sess-r14d-idem')
      expect(second.dirtyCount).toBe(first.dirtyCount)
      expect(second.capturedCount).toBe(first.capturedCount)
      const roundRoot = mod.roundSnapshotRoot!(baselines, 'sess-r14d-idem')
      expect(await readFile(roundEntryPath(roundRoot, f), 'utf-8')).toBe('v2-round1\n')
    } finally {
      await rm(root, { recursive: true, force: true })
      await rm(baselines, { recursive: true, force: true })
    }
  })

  it('预算对齐基线：>256KB / 二进制（NUL）不入轮快照（dirty 计数含、captured 不含）', async () => {
    const mod = await r14d()
    expect(typeof mod.captureRoundSnapshot, '改前红：captureRoundSnapshot 不存在').toBe('function')
    const root = await mkdtemp(join(tmpRoot, 'r14d-budget-'))
    const baselines = await mkdtemp(join(tmpRoot, 'r14d-budget-base-'))
    try {
      const ok = join(root, 'ok.txt')
      const big = join(root, 'big.txt')
      const bin = join(root, 'bin.dat')
      await writeFile(ok, 'ok-v1\n', 'utf-8')
      await writeFile(big, 'x'.repeat(BASELINE_SNAPSHOT_MAX_BYTES + 16), 'utf-8')
      await writeFile(bin, 'a\u0000b', 'utf-8')
      await captureBaseline(baselines, root, 'sess-r14d-budget')

      await writeFile(ok, 'ok-v2-round1\n', 'utf-8')
      await writeFile(big, 'y'.repeat(BASELINE_SNAPSHOT_MAX_BYTES + 16), 'utf-8')
      await writeFile(bin, 'cd\u0000efg', 'utf-8') // 尺寸亦变（确保 stat 脏）

      const r = await mod.captureRoundSnapshot!(baselines, 'sess-r14d-budget')
      expect(r.dirtyCount, '三者皆脏').toBe(3)
      expect(r.capturedCount, '仅 ≤256KB 文本入快照').toBe(1)
      const roundRoot = mod.roundSnapshotRoot!(baselines, 'sess-r14d-budget')
      expect(await readFile(roundEntryPath(roundRoot, ok), 'utf-8')).toBe('ok-v2-round1\n')
      await expect(readFile(roundEntryPath(roundRoot, big), 'utf-8'), '超 256KB 不写').rejects.toBeTruthy()
      await expect(readFile(roundEntryPath(roundRoot, bin), 'utf-8'), '二进制不写').rejects.toBeTruthy()
    } finally {
      await rm(root, { recursive: true, force: true })
      await rm(baselines, { recursive: true, force: true })
    }
  })

  it('与基线同跳过集：实例数据/自迭代目录内文件不入轮快照（walkFiles 同窗口）', async () => {
    const mod = await r14d()
    expect(typeof mod.captureRoundSnapshot, '改前红：captureRoundSnapshot 不存在').toBe('function')
    const root = await mkdtemp(join(tmpRoot, 'r14d-skip-'))
    const baselines = await mkdtemp(join(tmpRoot, 'r14d-skip-base-'))
    try {
      await mkdir(join(root, 'test_reports', 'instances'), { recursive: true })
      await mkdir(join(root, '.eureka-self-iteration', 'self-1'), { recursive: true })
      const normal = join(root, 'normal.txt')
      const inst = join(root, 'test_reports', 'instances', 'x.md')
      const selfIter = join(root, '.eureka-self-iteration', 'self-1', 'y.md')
      await writeFile(normal, 'n-v1\n', 'utf-8')
      await writeFile(inst, 'i-v1\n', 'utf-8')
      await writeFile(selfIter, 's-v1\n', 'utf-8')
      await captureBaseline(baselines, root, 'sess-r14d-skip')

      await writeFile(normal, 'n-v2-round1-longer\n', 'utf-8')
      await writeFile(inst, 'i-v2-round1-longer\n', 'utf-8')
      await writeFile(selfIter, 's-v2-round1-longer\n', 'utf-8')

      const r = await mod.captureRoundSnapshot!(baselines, 'sess-r14d-skip')
      expect(r.capturedCount, '跳过集内文件不枚举（即使磁盘已变）').toBe(1)
      const roundRoot = mod.roundSnapshotRoot!(baselines, 'sess-r14d-skip')
      await expect(readFile(roundEntryPath(roundRoot, inst), 'utf-8')).rejects.toBeTruthy()
      await expect(readFile(roundEntryPath(roundRoot, selfIter), 'utf-8')).rejects.toBeTruthy()
    } finally {
      await rm(root, { recursive: true, force: true })
      await rm(baselines, { recursive: true, force: true })
    }
  })

  it('基线缺失 → BaselineNotFoundError（handler 层降级 warn 不阻断——承既有先例）', async () => {
    const mod = await r14d()
    expect(typeof mod.captureRoundSnapshot, '改前红：captureRoundSnapshot 不存在').toBe('function')
    const baselines = await mkdtemp(join(tmpRoot, 'r14d-ghost-base-'))
    try {
      await expect(mod.captureRoundSnapshot!(baselines, 'ghost-session')).rejects.toBeInstanceOf(
        BaselineNotFoundError
      )
    } finally {
      await rm(baselines, { recursive: true, force: true })
    }
  })

  it('接线：每轮 runBeforeFirstPrompt 依序「先基线（幂等）→ 后轮快照」——第二轮捕获首轮落盘改动', async () => {
    const mod = await r14d()
    expect(typeof mod.captureRoundSnapshot, '改前红：captureRoundSnapshot 不存在').toBe('function')
    resetBeforeFirstPromptHandlers()
    const root = await mkdtemp(join(tmpRoot, 'r14d-wire-'))
    const baselines = await mkdtemp(join(tmpRoot, 'r14d-wire-base-'))
    try {
      const f = join(root, 'w.txt')
      await writeFile(f, 'w-v1\n', 'utf-8')
      const unwire = idePanelBaselineWiring(baselines)

      // 轮1 起点：基线捕获即时启动（R17 lane S 异步化——变更档
      // 20261011_模块8_R17发送入口基线异步化.md）；等待后台捕获完成（改前 A/B 对照：
      // 该导出不存在且 hook 已同步完成，跳过——用例双侧恒绿）
      await runBeforeFirstPrompt({ sessionId: 'sess-r14d-wire', root })
      const r17s = (await import('../sessionBaseline')) as unknown as {
        ensureBaselineCaptured?: (dir: string, root: string, sid: string) => Promise<{ ok: boolean }>
        resetBaselineCaptureRecords?: () => void
      }
      if (typeof r17s.ensureBaselineCaptured === 'function') {
        const outcome = await r17s.ensureBaselineCaptured(baselines, root, 'sess-r14d-wire')
        expect(outcome.ok).toBe(true)
      }
      const manifest1 = await readBaseline(baselines, 'sess-r14d-wire')
      expect(manifest1.files.length).toBe(1)
      const roundRoot = mod.roundSnapshotRoot!(baselines, 'sess-r14d-wire')
      await expect(
        readFile(roundEntryPath(roundRoot, f), 'utf-8'),
        '轮1 起点无脏文件（改后=跳过快照 / 改前=无脏文件——双侧同判）'
      ).rejects.toBeTruthy()

      // 轮1 内改动
      await writeFile(f, 'w-v2-round1\n', 'utf-8')

      // 轮2 起点：基线 ready（幂等，不重落）+ 轮快照捕获轮1 净变化后的当前内容
      await runBeforeFirstPrompt({ sessionId: 'sess-r14d-wire', root })
      const manifest2 = await readBaseline(baselines, 'sess-r14d-wire')
      expect(manifest2.capturedAt, '基线幂等：不覆盖').toBe(manifest1.capturedAt)
      expect(await readFile(roundEntryPath(roundRoot, f), 'utf-8')).toBe('w-v2-round1\n')

      unwire()
      r17s.resetBaselineCaptureRecords?.()
    } finally {
      resetBeforeFirstPromptHandlers()
      await rm(root, { recursive: true, force: true })
      await rm(baselines, { recursive: true, force: true })
    }
  })
})
