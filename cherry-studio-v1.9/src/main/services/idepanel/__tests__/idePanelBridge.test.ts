/**
 * fs-event 推送管道测试（S4.5 T13 · E1 防抖 + E2 闸门汇合）。
 *
 * 变更文档：.trae/documents/20260902_模块0_C1工作台面板落地.md §2.2/§3.3。
 *
 * 覆盖（E1.3 验收② + E2 电平语义）：
 * - 防抖窗口内同 path 多次事件 → 1 帧（防抖合并）；窗口常量 = 100ms（E1.2 契约）；
 * - 窗口外事件 → 各 1 帧（不同窗口不互相合并）；
 * - 闸门过滤：指纹未变（touch/重放）→ 零推送；
 * - 真实变更 → 推送帧附新内容与 hash；
 * - unlink 帧：跳过闸门直接透传 + 指纹遗忘（重 add 重建基线）；
 * - 不同 path 互不合并。
 *
 * 实现注：不使用 fake timers——guard.maybeRefresh 走真实 node:fs/promises
 * （libuv 线程池），vi.advanceTimersByTimeAsync 不等待线程池 I/O 完成会假红；
 * 改为注入小窗口（5ms）+ 真实等待，防抖机制语义等价。
 */
import { mkdtemp, rm, utimes, writeFile } from 'node:fs/promises'
import { join } from 'node:path'

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { FileViewGuard } from '../fileViewGuard'
import { FS_EVENT_DEBOUNCE_MS } from '../fsEventDebouncer'
import type { FsEventFrame } from '../idePanelBridge'
import { createFsEventPipeline } from '../idePanelBridge'

const { tmpdir } = await vi.importActual<typeof import('node:os')>('node:os')

const sleep = (ms: number) => new Promise<void>((resolve) => setTimeout(resolve, ms))

describe('createFsEventPipeline（防抖 + 指纹闸门推送）', () => {
  let dir: string
  let guard: FileViewGuard
  let frames: FsEventFrame[]

  beforeEach(async () => {
    dir = await mkdtemp(join(tmpdir(), 'ide-panel-bridge-'))
    guard = new FileViewGuard()
    frames = []
  })

  afterEach(async () => {
    await rm(dir, { recursive: true, force: true })
  })

  function makePipeline() {
    const pipeline = createFsEventPipeline(
      guard,
      (f) => frames.push(f),
      5 // 注入小窗口：机制语义等价（生产默认 100ms 由常量用例锁定）
    )
    return pipeline
  }

  it('E1.2 契约常量：防抖窗口默认 100ms', () => {
    expect(FS_EVENT_DEBOUNCE_MS).toBe(100)
  })

  it('E1.3-② 防抖窗口内同 path 3 次事件（真实变更后）→ 推送恰好 1 帧', async () => {
    const file = join(dir, 'a.txt')
    await writeFile(file, 'v1\n', 'utf-8')
    await guard.seedFingerprint(file)
    await writeFile(file, 'v2-final\n', 'utf-8')

    const pipeline = makePipeline()
    pipeline.onRawEvent({ root: dir, path: file, kind: 'change' })
    pipeline.onRawEvent({ root: dir, path: file, kind: 'change' })
    pipeline.onRawEvent({ root: dir, path: file, kind: 'change' })
    await sleep(60)

    expect(frames).toHaveLength(1)
    expect(frames[0].content).toBe('v2-final\n')
    expect(frames[0].kind).toBe('change')
    expect(frames[0].hash).toBeTruthy()
    // 闸门语义闭环：模型重建计数恰好 1（重放被指纹吸收）
    expect(guard.getReloadCount(file)).toBe(1)
    pipeline.dispose()
  })

  it('两个窗口的事件互不合并（各 1 帧）', async () => {
    const file = join(dir, 'b.txt')
    await writeFile(file, 'v1\n', 'utf-8')
    await guard.seedFingerprint(file)

    const pipeline = makePipeline()
    await writeFile(file, 'v2\n', 'utf-8')
    pipeline.onRawEvent({ root: dir, path: file, kind: 'change' })
    await sleep(60)
    await writeFile(file, 'v3\n', 'utf-8')
    pipeline.onRawEvent({ root: dir, path: file, kind: 'change' })
    await sleep(60)

    expect(frames).toHaveLength(2)
    expect(frames[0].content).toBe('v2\n')
    expect(frames[1].content).toBe('v3\n')
    pipeline.dispose()
  })

  it('闸门过滤：touch（指纹未变）→ 零推送', async () => {
    const file = join(dir, 'c.txt')
    await writeFile(file, 'same\n', 'utf-8')
    await guard.seedFingerprint(file)
    const fsp = await vi.importActual<typeof import('node:fs/promises')>('node:fs/promises')
    const before = await fsp.stat(file)
    const future = new Date(before.mtimeMs + 5000)
    await utimes(file, future, future)

    const pipeline = makePipeline()
    pipeline.onRawEvent({ root: dir, path: file, kind: 'change' })
    await sleep(60)

    expect(frames).toHaveLength(0)
    pipeline.dispose()
  })

  it('unlink 帧：直接透传 + 指纹遗忘（重 add 重建基线不再触发旧指纹）', async () => {
    const file = join(dir, 'd.txt')
    await writeFile(file, 'x\n', 'utf-8')
    await guard.seedFingerprint(file)

    const pipeline = makePipeline()
    pipeline.onRawEvent({ root: dir, path: file, kind: 'unlink' })
    await sleep(60)
    expect(frames).toHaveLength(1)
    expect(frames[0].kind).toBe('unlink')
    expect(frames[0].content).toBeUndefined()

    // 重 add：指纹基线重建，同内容不误报变化
    await writeFile(file, 'x\n', 'utf-8')
    pipeline.onRawEvent({ root: dir, path: file, kind: 'add' })
    await sleep(60)
    expect(frames).toHaveLength(1) // add 未变 → 不追加帧
    expect(guard.getReloadCount(file)).toBe(0)
    pipeline.dispose()
  })

  it('不同 path 互不合并（两帧各自推送）', async () => {
    const f1 = join(dir, 'e1.txt')
    const f2 = join(dir, 'e2.txt')
    await writeFile(f1, 'a1\n', 'utf-8')
    await writeFile(f2, 'a2\n', 'utf-8')
    await guard.seedFingerprint(f1)
    await guard.seedFingerprint(f2)
    await writeFile(f1, 'b1\n', 'utf-8')
    await writeFile(f2, 'b2\n', 'utf-8')

    const pipeline = makePipeline()
    pipeline.onRawEvent({ root: dir, path: f1, kind: 'change' })
    pipeline.onRawEvent({ root: dir, path: f2, kind: 'change' })
    await sleep(60)

    expect(frames).toHaveLength(2)
    expect(frames.map((f) => f.content).sort()).toEqual(['b1\n', 'b2\n'])
    pipeline.dispose()
  })
})
