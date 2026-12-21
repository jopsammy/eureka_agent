/**
 * H-13b · GN1 星轨页「未启动」粘滞态自愈 · 红先证。
 *
 * 背景：chatbox lazy 下 8779 要等 engage 后守护才拉起（实测 ~5.5min）。
 * HsgEntry 原实现只在挂载时 loadSummary 一次，失败后 unreachable 永久粘滞，
 * 即使 8779 晚起也不自愈。本测试驱动「首探失败 → 后端起来 → 同一实例自动 ready」。
 *
 * RED  = 对未改源码跑，应永远 unreachable（waitFor ready 超时）。
 * GREEN= 修复后无需重新挂载，自动转 ready；到 ready 后停止重探；卸载清理定时器。
 */
import { afterEach, describe, expect, it, vi } from 'vitest'
import { HsgEntry } from '../index'
import { mount, waitFor } from './helpers'

const SUMMARY = {
  schema: 'hsg-summary/v1',
  scope: 'f37/homura-s-gun',
  generated_at: '2026-11-16T14:57:13Z',
  claims: 44,
  settled: 32,
  open: 11,
  unknown: 1,
  conflict: 0,
  critical_clusters: [],
  oracle: { status: 'match' }
}

function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms))
}

describe('HsgEntry summary self-heal (H-13b GN1)', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
  })

  it('first probe fails, then recovers to ready without remount and stops retrying', async () => {
    let calls = 0
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => {
        calls += 1
        if (calls === 1) throw new Error('page down')
        return { ok: true, status: 200, json: async () => SUMMARY }
      })
    )

    const mounted = await mount(<HsgEntry madokaEnabled summaryRetryMs={20} />)
    try {
      const unreachable = await waitFor(
        () => mounted.host.querySelector('[data-hsg-trigger][data-hsg-state="unreachable"]'),
        { label: 'first failure -> unreachable' }
      )
      expect(unreachable).toBeTruthy()

      // 关键：不重新挂载，同一实例自动由 unreachable 变为 ready。
      const ready = await waitFor(
        () => mounted.host.querySelector('[data-hsg-trigger][data-hsg-state="ready"]'),
        { label: 'self-heal -> ready without remount', timeoutMs: 2000 }
      )
      expect(ready).toBeTruthy()
      expect(calls).toBeGreaterThanOrEqual(2)

      // 到 ready 后应停止重探：再等若干个重试周期，fetch 次数不再增加。
      const settledCalls = calls
      await sleep(160)
      expect(calls).toBe(settledCalls)
    } finally {
      await mounted.unmount()
    }
  })

  it('clears pending retry timer on unmount (no probe after unmount)', async () => {
    let calls = 0
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => {
        calls += 1
        throw new Error('still down')
      })
    )

    const mounted = await mount(<HsgEntry madokaEnabled summaryRetryMs={30} />)
    await waitFor(
      () => mounted.host.querySelector('[data-hsg-trigger][data-hsg-state="unreachable"]'),
      { label: 'unreachable before unmount' }
    )

    await mounted.unmount()
    const afterUnmount = calls
    await sleep(200)
    // 卸载后不应再有新的探测定时器触发。
    expect(calls).toBe(afterUnmount)
  })
})
