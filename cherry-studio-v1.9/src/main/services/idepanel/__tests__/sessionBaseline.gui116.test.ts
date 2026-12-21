/**
 * GUI-116（2026-11-27）：会话改动 diff 的**源码覆盖**红先证。
 *
 * 真机归因（生产基线，dev-24 manifest）：旧 FIFO BFS + 2000 名额被 `test_reports`
 * 在深度 2 吃光 ⇒ `modules/` 覆盖数 = 0，深层源码改动对「会话改动」永久不可见。
 *
 * 本测试以确定性构造复现：
 * - 根下 `test_reports/` 放 2600 个浅层文件（> 旧 2000 名额，低优先目录）；
 * - `modules/模块8/src/deep.ts` 位于深度 4（P0 源码面）。
 *
 * 改前（旧 walkFiles）：deep.ts 不在基线窗口 / diff 窗口 → 断言 RED；
 * 改后（分档优先级 + 12000 名额）：P0 先行覆盖 → deep.ts 在基线内，modified 可见。
 */
import { mkdir, mkdtemp, rm, writeFile } from 'node:fs/promises'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'

import { captureBaseline, readBaseline, sessionDiff } from '../sessionBaseline'

const tmpRoot = process.env.TEMP || process.env.TMPDIR || '.'

async function writeNumberedFiles(dir: string, count: number): Promise<void> {
  await mkdir(dir, { recursive: true })
  for (let i = 1; i <= count; i += 1) {
    await writeFile(join(dir, `f${String(i).padStart(4, '0')}.md`), 'x', 'utf-8')
  }
}

describe('GUI-116 会话改动：低优先目录不得挤出源码工作区', () => {
  it('test_reports 浅层 >2000 文件时，modules 深层源码仍在基线窗口且 modified 可见', async () => {
    const root = await mkdtemp(join(tmpRoot, 'gui116-src-'))
    const baselines = await mkdtemp(join(tmpRoot, 'gui116-src-base-'))
    try {
      await writeNumberedFiles(join(root, 'test_reports'), 2600)
      const deep = join(root, 'modules', '模块8_IDE协同面', 'src', 'deep.ts')
      await mkdir(join(root, 'modules', '模块8_IDE协同面', 'src'), { recursive: true })
      await writeFile(deep, 'v1\n', 'utf-8')

      await captureBaseline(baselines, root, 'gui116-src')
      const manifest = await readBaseline(baselines, 'gui116-src')
      const deepPosix = deep.replaceAll('\\', '/')
      expect(
        manifest.files.some((f) => f.path === deepPosix),
        '深层源码文件必须在基线窗口内（改前 RED：被 test_reports 挤出 2000 名额）'
      ).toBe(true)

      await writeFile(deep, 'v2-agent\n', 'utf-8')
      const { changed } = await sessionDiff(baselines, 'gui116-src')
      const entry = changed.find((c) => c.path === deepPosix) as { kind: string; diffable?: boolean } | undefined
      expect(entry?.kind, '深层源码改动必须进入会话改动清单（改前 RED：缺失）').toBe('modified')
      expect(entry?.diffable, '基线内容快照在 → 内容级 diff 可渲染').toBe(true)
    } finally {
      await rm(root, { recursive: true, force: true })
      await rm(baselines, { recursive: true, force: true })
    }
  }, 120_000)

  it('低优先目录仍被跟踪：test_reports 内改动在名额内如实可见（非排除，仅降序）', async () => {
    const root = await mkdtemp(join(tmpRoot, 'gui116-low-'))
    const baselines = await mkdtemp(join(tmpRoot, 'gui116-low-base-'))
    try {
      await writeNumberedFiles(join(root, 'test_reports'), 2600)
      const probe = join(root, 'test_reports', 'f2600.md')
      await captureBaseline(baselines, root, 'gui116-low')
      await writeFile(probe, 'changed\n', 'utf-8')

      const { changed } = await sessionDiff(baselines, 'gui116-low')
      const p = probe.replaceAll('\\', '/')
      expect(changed.find((c) => c.path === p)?.kind, '低优先目录改动仍应可见').toBe('modified')
    } finally {
      await rm(root, { recursive: true, force: true })
      await rm(baselines, { recursive: true, force: true })
    }
  }, 120_000)
})
