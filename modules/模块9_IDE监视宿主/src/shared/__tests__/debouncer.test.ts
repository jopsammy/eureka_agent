import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { FsEventDebouncer, type RawFsEvent } from '../debouncer'

describe('debouncer（trailing 合并语义，cherry fsEventDebouncer 逐字搬迁）', () => {
  beforeEach(() => vi.useFakeTimers())
  afterEach(() => vi.useRealTimers())

  const collect = () => {
    const out: RawFsEvent[][] = []
    return { out, onFlush: (evs: RawFsEvent[]) => out.push(evs) }
  }

  it('同 path 窗口内多次变更合并为 1 帧，kind 取最新（change→unlink 以 unlink 收口）', () => {
    const { out, onFlush } = collect()
    const d = new FsEventDebouncer(onFlush, 100)
    d.push({ root: 'r', path: 'a.ts', kind: 'add' })
    d.push({ root: 'r', path: 'a.ts', kind: 'change' })
    d.push({ root: 'r', path: 'a.ts', kind: 'unlink' })
    vi.advanceTimersByTime(100)
    expect(out).toHaveLength(1)
    expect(out[0]).toEqual([{ root: 'r', path: 'a.ts', kind: 'unlink' }])
    d.dispose()
  })

  it('不同 path 各自成帧；插入序稳定（同 path 覆盖不换位）', () => {
    const { out, onFlush } = collect()
    const d = new FsEventDebouncer(onFlush, 100)
    d.push({ root: 'r', path: 'a.ts', kind: 'change' })
    d.push({ root: 'r', path: 'b.ts', kind: 'add' })
    d.push({ root: 'r', path: 'a.ts', kind: 'change' })
    vi.advanceTimersByTime(100)
    expect(out[0].map((e) => e.path)).toEqual(['a.ts', 'b.ts'])
    d.dispose()
  })

  it('trailing 语义：窗口静默到期才 flush；窗口内持续来事件不重置计时（合并窗非滑动窗）', () => {
    const { out, onFlush } = collect()
    const d = new FsEventDebouncer(onFlush, 100)
    d.push({ root: 'r', path: 'a.ts', kind: 'change' })
    vi.advanceTimersByTime(50)
    d.push({ root: 'r', path: 'b.ts', kind: 'change' })
    vi.advanceTimersByTime(50) // 首个 push 起算满 100ms → flush（b.ts 虽只等 50ms 一并合批）
    expect(out).toHaveLength(1)
    expect(out[0]).toHaveLength(2)
    d.dispose()
  })

  it('dispose 丢弃未 flush 的 pending', () => {
    const { out, onFlush } = collect()
    const d = new FsEventDebouncer(onFlush, 100)
    d.push({ root: 'r', path: 'a.ts', kind: 'change' })
    d.dispose()
    vi.advanceTimersByTime(1000)
    expect(out).toHaveLength(0)
  })
})
