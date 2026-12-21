// interestRevalidator 骨架测试（D-2 构造注入同源 + 周期复验 + 规模截断）。
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { FileViewGuard } from '../fileViewGuard'
import { InterestRevalidator, type RevalidateDifference } from '../interestRevalidator'

describe('InterestRevalidator（复验地板骨架，G-5 接线前）', () => {
  let dir: string

  beforeEach(() => {
    dir = mkdtempSync(join(tmpdir(), 'g3a-reval-'))
  })

  afterEach(() => {
    rmSync(dir, { recursive: true, force: true })
  })

  it('D-2：Guard 经构造注入且即用该实例（拿不到第二个 Guard 的结构化证据：无工厂/全局面）', async () => {
    const guard = new FileViewGuard()
    const spy = vi.spyOn(guard, 'maybeRefresh')
    const r = new InterestRevalidator(guard)
    const file = join(dir, 'a.txt')
    writeFileSync(file, 'x')
    r.addInterest(file)
    await r.revalidateOnce()
    expect(spy).toHaveBeenCalledTimes(1) // 用的就是注入的那一个实例
  })

  it('兴趣集增删幂等 + 归一化（大小写/斜杠形态归一）', () => {
    const r = new InterestRevalidator(new FileViewGuard())
    r.addInterest('D:\\WS\\A.txt')
    r.addInterest('d:/ws/a.txt')
    expect(r.getInterest()).toEqual(['d:/ws/a.txt'])
    r.removeInterest('D:/ws/A.txt')
    expect(r.getInterest()).toEqual([])
    r.removeInterest('d:/ws/a.txt') // 幂等
  })

  it('复验差异：兴趣集内文件被外部改动 → reloaded 差异汇出；无变化零差异', async () => {
    const guard = new FileViewGuard()
    const file = join(dir, 'watched.txt')
    writeFileSync(file, 'v1')
    await guard.seedFingerprint(file)
    const diffs: RevalidateDifference[] = []
    const r = new InterestRevalidator(guard, { onDifference: (d) => diffs.push(...d) })
    r.addInterest(file)
    expect(await r.revalidateOnce()).toEqual([]) // 无变化
    await new Promise((res) => setTimeout(res, 20))
    writeFileSync(file, 'v2-external')
    const round = await r.revalidateOnce()
    expect(round).toHaveLength(1)
    expect(round[0].result.reloaded).toBe(true)
    expect(diffs).toHaveLength(1)
  })

  it('规模闸门：兴趣集超 maxPaths → 截断 + onTruncated 显式上报', async () => {
    const guard = new FileViewGuard()
    const truncated: Array<{ total: number; kept: number }> = []
    const r = new InterestRevalidator(guard, {
      maxPaths: 2,
      onTruncated: (total, kept) => truncated.push({ total, kept })
    })
    for (let i = 0; i < 3; i++) {
      const p = join(dir, `f${i}.txt`)
      writeFileSync(p, 'x')
      r.addInterest(p)
    }
    const spy = vi.spyOn(guard, 'maybeRefresh')
    await r.revalidateOnce()
    expect(truncated).toEqual([{ total: 3, kept: 2 }])
    expect(spy).toHaveBeenCalledTimes(2)
  })

  it('周期复验：start 后按 intervalMs 触发 tick；stop 幂等停', async () => {
    vi.useFakeTimers()
    try {
      const guard = new FileViewGuard()
      const spy = vi.spyOn(guard, 'maybeRefresh')
      const r = new InterestRevalidator(guard, { intervalMs: 1000 })
      const file = join(dir, 't.txt')
      writeFileSync(file, 'x')
      r.addInterest(file)
      r.start()
      r.start() // 幂等：不起双定时器
      await vi.advanceTimersByTimeAsync(2500)
      expect(spy).toHaveBeenCalledTimes(2)
      r.stop()
      r.stop()
      await vi.advanceTimersByTimeAsync(3000)
      expect(spy).toHaveBeenCalledTimes(2)
    } finally {
      vi.useRealTimers()
    }
  })
})
