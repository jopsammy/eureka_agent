/**
 * sessionHistoryFetchGate 单测（2026-12-18，GetHistory 2s 自激修复配套）。
 *
 * 判据：单飞 / 最小间隔冷却返回上次快照 / 无变化指数退避 / 签名变化重置 /
 * force 绕过冷却 / 失败不缓存且可重试 / cacheable=false 不进冷却。
 * 纯逻辑（无 React/DOM），走 renderer(jsdom) project；注入 now 保证确定性。
 */
import { describe, expect, it, vi } from 'vitest'

import { SessionHistoryFetchGate } from '../sessionHistoryFetchGate'

interface Snap {
  count: number
  version: string
}

const signatureOf = (s: Snap): string => `${s.count}|${s.version}`

describe('SessionHistoryFetchGate', () => {
  it('单飞：在途期间并发调用共享同一 Promise，只执行一次 fetcher', async () => {
    const now = vi.fn(() => 0)
    const gate = new SessionHistoryFetchGate<Snap>({ now })
    let resolveFetch: ((value: Snap) => void) | null = null
    const fetcher = vi.fn(
      () =>
        new Promise<Snap>((resolve) => {
          resolveFetch = resolve
        })
    )
    const p1 = gate.fetch('s1', fetcher, { signature: signatureOf })
    const p2 = gate.fetch('s1', fetcher, { signature: signatureOf })
    const p3 = gate.fetch('s1', fetcher, { signature: signatureOf, force: true })
    expect(p2).toBe(p1)
    expect(p3).toBe(p1)
    await Promise.resolve()
    expect(fetcher).toHaveBeenCalledTimes(1)
    resolveFetch!({ count: 1, version: 'v1' })
    await expect(p1).resolves.toEqual({ count: 1, version: 'v1' })
    const stats = gate.getStats('s1')
    expect(stats.fetches).toBe(1)
    expect(stats.coalesced).toBe(2)
  })

  it('冷却期返回上次快照（不重复执行 fetcher / 不重复 IPC）', async () => {
    let nowMs = 1000
    const gate = new SessionHistoryFetchGate<Snap>({ now: () => nowMs, baseIntervalMs: 5000, maxIntervalMs: 30000 })
    const fetcher = vi.fn(async () => ({ count: 1, version: 'v1' }))
    const r1 = await gate.fetch('s1', fetcher, { signature: signatureOf })
    expect(fetcher).toHaveBeenCalledTimes(1)

    nowMs = 5999 // 冷却期（nextAllowedAt = 1000 + 5000 = 6000）
    const r2 = await gate.fetch('s1', fetcher, { signature: signatureOf })
    expect(r2).toBe(r1)
    expect(fetcher).toHaveBeenCalledTimes(1)
    expect(gate.getStats('s1').cacheHits).toBe(1)
    expect(() => expect(gate.getStats('s1').cacheHits).toBe(0)).toThrow()
  })

  it('无变化指数退避（5s→10s→20s→30s 上限）；签名变化重置回基础间隔', async () => {
    let nowMs = 0
    const gate = new SessionHistoryFetchGate<Snap>({ now: () => nowMs, baseIntervalMs: 5000, maxIntervalMs: 30000 })
    let value: Snap = { count: 1, version: 'v1' }
    const fetcher = vi.fn(async () => value)
    await gate.fetch('s1', fetcher, { signature: signatureOf })
    expect(gate.getState('s1')?.intervalMs).toBe(5000)
    expect(gate.getState('s1')?.nextAllowedAt).toBe(5000)

    nowMs = 5000
    await gate.fetch('s1', fetcher, { signature: signatureOf }) // 无变化 → 10000
    expect(gate.getState('s1')?.intervalMs).toBe(10000)
    expect(gate.getState('s1')?.nextAllowedAt).toBe(15000)

    nowMs = 15000
    await gate.fetch('s1', fetcher, { signature: signatureOf }) // 无变化 → 20000
    expect(gate.getState('s1')?.intervalMs).toBe(20000)
    expect(gate.getState('s1')?.nextAllowedAt).toBe(35000)

    nowMs = 35000
    await gate.fetch('s1', fetcher, { signature: signatureOf }) // 无变化 → 上限 30000
    expect(gate.getState('s1')?.intervalMs).toBe(30000)
    expect(gate.getState('s1')?.nextAllowedAt).toBe(65000)
    expect(fetcher).toHaveBeenCalledTimes(4)

    // 摘要变化：重置回 5000 并立即放行下一次
    value = { count: 2, version: 'v2' }
    nowMs = 65000
    const changed = await gate.fetch('s1', fetcher, { signature: signatureOf })
    expect(changed).toEqual({ count: 2, version: 'v2' })
    expect(gate.getState('s1')?.intervalMs).toBe(5000)
    expect(gate.getState('s1')?.nextAllowedAt).toBe(70000)
  })

  it('force=true 绕过冷却强制取新，并更新快照与退避状态', async () => {
    let nowMs = 0
    const gate = new SessionHistoryFetchGate<Snap>({ now: () => nowMs, baseIntervalMs: 5000 })
    let value: Snap = { count: 1, version: 'v1' }
    const fetcher = vi.fn(async () => value)
    await gate.fetch('s1', fetcher, { signature: signatureOf })

    nowMs = 100 // 冷却期内
    value = { count: 2, version: 'v2' }
    const forced = await gate.fetch('s1', fetcher, { signature: signatureOf, force: true })
    expect(forced).toEqual({ count: 2, version: 'v2' })
    expect(fetcher).toHaveBeenCalledTimes(2)
    // 签名变化 ⇒ 重置基础间隔，冷却从本次完成时刻起算
    expect(gate.getState('s1')?.intervalMs).toBe(5000)
    expect(gate.getState('s1')?.nextAllowedAt).toBe(5100)
  })

  it('错误不缓存为成功，可传播且可重试', async () => {
    let nowMs = 0
    const gate = new SessionHistoryFetchGate<Snap>({ now: () => nowMs, baseIntervalMs: 5000 })
    const fetcher = vi
      .fn<() => Promise<Snap>>()
      .mockRejectedValueOnce(new Error('boom'))
      .mockResolvedValueOnce({ count: 1, version: 'v1' })
    await expect(gate.fetch('s1', fetcher, { signature: signatureOf })).rejects.toThrow('boom')
    expect(gate.getState('s1')?.hasCached).toBe(false)
    // 冷却期内也不得把失败当成功缓存：立即重试应真正执行
    const ok = await gate.fetch('s1', fetcher, { signature: signatureOf })
    expect(ok).toEqual({ count: 1, version: 'v1' })
    expect(fetcher).toHaveBeenCalledTimes(2)
    expect(gate.getStats('s1').cacheHits).toBe(0)
  })

  it('cacheable=false 的结果不进入冷却缓存（下次调用仍取新）', async () => {
    const gate = new SessionHistoryFetchGate<Snap>({ now: () => 0, baseIntervalMs: 5000 })
    const fetcher = vi.fn(async () => ({ count: 0, version: 'v-empty' }))
    await gate.fetch('s1', fetcher, { signature: signatureOf, cacheable: () => false })
    await gate.fetch('s1', fetcher, { signature: signatureOf, cacheable: () => false })
    expect(fetcher).toHaveBeenCalledTimes(2)
    expect(gate.getStats('s1').cacheHits).toBe(0)
  })
})
