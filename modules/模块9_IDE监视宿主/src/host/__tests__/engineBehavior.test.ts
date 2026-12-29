// 双引擎 I1 行为断言双跑（G-3a 闭合判据①）：同一组行为断言跑 ParcelEngineAdapter
// （真 @parcel/watcher 原生后端）与 FsWatchAdapter（真 fs.watch recursive）——
// 真实临时目录、真实事件投递，非 mock。
import { mkdtempSync, rmSync, writeFileSync, mkdirSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

import { afterEach, describe, expect, it } from 'vitest'

import { normalizePath } from '../../shared/pathNorm'
import type { FsEventFrame } from '../../shared/protocol'
import type { EngineAdapter } from '../engine/engineAdapter'
import { FsWatchAdapter } from '../engine/fsWatchAdapter'
import { ParcelEngineAdapter } from '../engine/parcelEngineAdapter'

const CONFIG = {
  backend: 'parcel-windows' as const,
  ignoreMode: 'js-early-exit' as const,
  ignoreGlobs: [],
  debounceMs: 100,
  revalidateIntervalMs: 5000,
  revalidateMaxPaths: 100,
  heartbeatIntervalMs: 2000
}

/** 帧到达等待（行为断言：轮询而非定时器拍脑袋）。 */
async function waitForFrame(
  frames: FsEventFrame[],
  pred: (f: FsEventFrame) => boolean,
  timeoutMs = 8000
): Promise<FsEventFrame> {
  const deadline = Date.now() + timeoutMs
  while (Date.now() < deadline) {
    const hit = frames.find(pred)
    if (hit) return hit
    await new Promise((r) => setTimeout(r, 50))
  }
  throw new Error(`帧未在 ${timeoutMs}ms 内到达（已收 ${frames.length} 帧）`)
}

/** 静默期确认（负断言：窗口内无匹配帧——窗口取 1.5s，大于双后端事件回环常态）。 */
async function expectNoFrame(
  frames: FsEventFrame[],
  pred: (f: FsEventFrame) => boolean,
  windowMs = 1500
): Promise<void> {
  const before = frames.filter(pred).length
  await new Promise((r) => setTimeout(r, windowMs))
  expect(frames.filter(pred)).toHaveLength(before)
}

interface EngineFactory {
  name: string
  expectedBackend: 'parcel-windows' | 'fs-watch-recursive'
  create: () => EngineAdapter
}

const ENGINES: EngineFactory[] = [
  {
    name: 'ParcelEngineAdapter（@parcel/watcher backend:windows）',
    expectedBackend: 'parcel-windows',
    create: () => new ParcelEngineAdapter()
  },
  {
    name: 'FsWatchAdapter（fs.watch recursive 降级）',
    expectedBackend: 'fs-watch-recursive',
    create: () => new FsWatchAdapter()
  }
]

for (const { name, expectedBackend, create } of ENGINES) {
  describe(`I1 行为契约双跑：${name}`, () => {
    let dir: string
    let engine: EngineAdapter
    let frames: FsEventFrame[]

    afterEach(async () => {
      await engine.close()
      rmSync(dir, { recursive: true, force: true })
    })

    it('start 自检：ok=true + backend 正确 + scanMs 打点（行为侧判据）', async () => {
      dir = mkdtempSync(join(tmpdir(), 'g3a-behavior-'))
      engine = create()
      const check = await engine.start(CONFIG)
      expect(check.ok).toBe(true)
      expect(check.backend).toBe(expectedBackend)
      expect(check.scanMs).toBeTypeOf('number')
      expect(check.scanMs).toBeGreaterThanOrEqual(0)
    }, 20000)

    it('watchRoots → 真实文件写入 → 帧到达（root/path 归一无前缀，kind 合法）', async () => {
      dir = mkdtempSync(join(tmpdir(), 'g3a-behavior-'))
      engine = create()
      frames = []
      engine.onFrames((f) => frames.push(...f))
      await engine.start(CONFIG)
      engine.watchRoots([dir])
      await (engine as { settled?: () => Promise<void> }).settled?.()
      writeFileSync(join(dir, 'hello.txt'), 'v1')
      const frame = await waitForFrame(frames, (f) => f.path.endsWith('/hello.txt'))
      expect(frame.root).not.toContain('?') // 出引擎无前缀（V1②）
      expect(frame.root).toBe(normalizePath(dir))
      expect(['add', 'change']).toContain(frame.kind)
      expect(frame.path.startsWith(frame.root + '/')).toBe(true)
    }, 20000)

    it('JS 早退过滤：root 层 node_modules 与 .asar 事件不上帧，普通文件上帧', async () => {
      dir = mkdtempSync(join(tmpdir(), 'g3a-behavior-'))
      engine = create()
      frames = []
      engine.onFrames((f) => frames.push(...f))
      await engine.start(CONFIG)
      engine.watchRoots([dir])
      await (engine as { settled?: () => Promise<void> }).settled?.()
      mkdirSync(join(dir, 'node_modules', 'pkg-a'), { recursive: true })
      writeFileSync(join(dir, 'node_modules', 'pkg-a', 'noise.js'), 'n')
      writeFileSync(join(dir, 'release.asar'), 'a')
      writeFileSync(join(dir, 'normal.txt'), 'v')
      await waitForFrame(frames, (f) => f.path.endsWith('/normal.txt'))
      await expectNoFrame(frames, (f) => f.path.includes('node_modules') || f.path.endsWith('.asar'), 1200)
    }, 20000)

    it('unwatchRoots 后零新帧；getWatchedRoots 对账；close 幂等', async () => {
      dir = mkdtempSync(join(tmpdir(), 'g3a-behavior-'))
      engine = create()
      frames = []
      engine.onFrames((f) => frames.push(...f))
      await engine.start(CONFIG)
      engine.watchRoots([dir])
      await (engine as { settled?: () => Promise<void> }).settled?.()
      expect(engine.getWatchedRoots()).toHaveLength(1)
      engine.unwatchRoots([dir])
      await (engine as { settled?: () => Promise<void> }).settled?.()
      expect(engine.getWatchedRoots()).toHaveLength(0)
      writeFileSync(join(dir, 'after-unwatch.txt'), 'x')
      await expectNoFrame(frames, (f) => f.path.endsWith('/after-unwatch.txt'), 1500)
      await engine.close()
      await engine.close()
    }, 20000)
  })
}
