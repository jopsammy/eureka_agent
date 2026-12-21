import { describe, expect, it, vi } from 'vitest'
import {
  createCountingProbe,
  createFullProbe,
  noOpProbe,
  type ProbeRecord
} from '../perfProbe'

describe('perfProbe（注入式探针：生产 NoOp/Counting、测试 Full）', () => {
  it('noOpProbe 全点位可调用且无副作用', () => {
    expect(() => {
      noOpProbe.mark('t0_engine', 'a.ts')
      noOpProbe.mark('t3_post')
      noOpProbe.increment('frames_emitted')
    }).not.toThrow()
  })

  it('createCountingProbe 只计数不打点（mark 为 no-op），snapshot 可读', () => {
    const p = createCountingProbe()
    p.increment('frames_emitted')
    p.increment('frames_emitted')
    p.increment('frames_received')
    p.mark('t3_post') // 不得抛错、不得产生记录
    expect(p.snapshot()).toEqual({ frames_emitted: 2, frames_received: 1 })
  })

  it('createFullProbe 全量打点经 sink 外送（t0-t4 点位 + path 可选载荷）', () => {
    const recs: ProbeRecord[] = []
    const p = createFullProbe((r) => recs.push(r))
    vi.useFakeTimers()
    vi.setSystemTime(1726000000000)
    p.mark('t0_engine', 'd:/repo/a.ts')
    p.mark('t3_post')
    vi.useRealTimers()
    expect(recs).toHaveLength(2)
    expect(recs[0]).toEqual({ point: 't0_engine', atMs: 1726000000000, path: 'd:/repo/a.ts' })
    expect(recs[1]).toEqual({ point: 't3_post', atMs: 1726000000000 })
  })
})
