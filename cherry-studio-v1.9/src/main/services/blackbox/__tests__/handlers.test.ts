/**
 * internal 探针处理器工厂单元测试（f9 T4；handlers.ts 全注入形态 = 生产/harness 同码）。
 *
 * 覆盖：
 * - N5：EL 直方图 p50/p99 读数（ns→ms 两位小数）+ reset 滑动窗 + apiListening 透传；
 *   非有限读数 → field_missing(el_histogram_nan)；
 * - N6：主窗口缺失/销毁 → field_missing(main_window_absent)；webContents 销毁 →
 *   field_missing(webcontents_destroyed)；正常 → getOSProcessId→getAppMetrics pid 对账
 *   内存读数 + rendererCount（type==='Tab'）；getOSProcessId 抛 → probe_self_failure；
 *   无对账 metric → memoryKB null（诚实）；
 * - WCH-HEARTBEAT：快照 null → field_missing(watcher_host_not_started)；
 *   RUNNING+未挂+心跳新鲜 → ok；判挂 → watchdog_hung；非 RUNNING → lifecycle_<态>；
 *   心跳陈旧（>阈值）→ heartbeat_stale；边界 = 阈值恰新鲜（≤）。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { makeN5Handler, makeN6Handler, makeWatcherHandler } from '../handlers'
import type { N6Deps, N6WindowLike } from '../handlers'
import type { WatcherHostHealthSnapshot } from '../../idepanel/watcher/client/watcherHost'

function winOf(over: Partial<N6WindowLike['webContents']> = {}): N6WindowLike {
  return {
    isDestroyed: () => false,
    webContents: {
      isDestroyed: () => false,
      isLoading: () => false,
      getOSProcessId: () => 4321,
      ...over
    }
  }
}

function depsOf(win: N6WindowLike | null, metrics: N6Deps['getAppMetrics'] extends () => infer M ? M : never): N6Deps {
  return { getMainWindow: () => win, getAppMetrics: () => metrics }
}

describe('makeN5Handler（EL 延迟 + API LISTENING）', () => {
  it('正常：p50/p99 ns→ms 两位小数 + reset 滑动窗 + apiListening 透传', () => {
    let resetCount = 0
    const h = makeN5Handler(
      { percentile: (p) => (p === 50 ? 1.234e6 : 5.678e6), reset: () => resetCount++ },
      () => true
    )
    const r = h()
    // 1.4.0（E29-β P2-C）：data 增 apiPort/apiHost（未注入 getApiInfo → null 不伪造）
    expect(r).toEqual({ ok: true, latencyMs: 0, data: { elP50Ms: 1.23, elP99Ms: 5.68, apiListening: true, apiPort: null, apiHost: null } })
    expect(resetCount).toBe(1)
  })

  it('读数非有限（NaN）→ field_missing(el_histogram_nan) → UNKNOWN', () => {
    const h = makeN5Handler({ percentile: () => NaN, reset: () => {} }, () => false)
    expect(h()).toMatchObject({ ok: false, observation: 'field_missing', reason: 'el_histogram_nan' })
  })
})

describe('makeN6Handler（#11 等效替代：getOSProcessId→getAppMetrics pid 对账）', () => {
  it('主窗口缺失 / 已销毁 → field_missing(main_window_absent)', () => {
    expect(makeN6Handler(depsOf(null, []))()).toMatchObject({ ok: false, reason: 'main_window_absent' })
    const destroyed: N6WindowLike = { isDestroyed: () => true, webContents: winOf().webContents }
    expect(makeN6Handler(depsOf(destroyed, []))()).toMatchObject({ ok: false, reason: 'main_window_absent' })
  })

  it('webContents 销毁 → field_missing(webcontents_destroyed)', () => {
    const h = makeN6Handler(depsOf(winOf({ isDestroyed: () => true }), []))
    expect(h()).toMatchObject({ ok: false, observation: 'field_missing', reason: 'webcontents_destroyed' })
  })

  it('正常：pid 对账命中 → memoryKB 三读数 + loading + rendererCount（仅计 Tab）', () => {
    const h = makeN6Handler(
      depsOf(winOf({ isLoading: () => true }), [
        { pid: 4321, type: 'Tab', memory: { workingSetSize: 70020, peakWorkingSetSize: 80000, privateBytes: 60000 } },
        { pid: 9999, type: 'Tab', memory: { workingSetSize: 1 } },
        { pid: 1000, type: 'Browser' }
      ])
    )
    expect(h()).toEqual({
      ok: true,
      latencyMs: 0,
      data: {
        loading: true,
        memoryKB: { workingSetSizeKB: 70020, peakWorkingSetSizeKB: 80000, privateBytesKB: 60000 },
        rendererCount: 2
      }
    })
  })

  it('pid 对账未命中 / metric 无 memory → memoryKB null（诚实，不编造）', () => {
    const h = makeN6Handler(depsOf(winOf(), [{ pid: 9999, type: 'Tab' }]))
    const r = h()
    expect(r.ok).toBe(true)
    if (r.ok) expect((r.data as { memoryKB: unknown }).memoryKB).toBeNull()
  })

  it('getOSProcessId 抛异常 → probe_self_failure（不抛穿编排层）', () => {
    const h = makeN6Handler(
      depsOf(
        winOf({
          getOSProcessId: () => {
            throw new Error('gone')
          }
        }),
        []
      )
    )
    expect(h()).toMatchObject({ ok: false, observation: 'probe_self_failure' })
  })
})

describe('makeWatcherHandler（WCH-HEARTBEAT，fail-closed + reason 携带真实原因）', () => {
  const THRESHOLD = 6000
  const snapOf = (over: Partial<WatcherHostHealthSnapshot> = {}): WatcherHostHealthSnapshot => ({
    state: 'RUNNING',
    isHung: false,
    lastHeartbeatAtMs: Date.now(),
    lastHeartbeat: null,
    ...over
  })

  beforeEach(() => vi.useFakeTimers())
  afterEach(() => vi.useRealTimers())

  it('快照 null（宿主从未构建）→ field_missing(watcher_host_not_started)', () => {
    expect(makeWatcherHandler(() => null, THRESHOLD)()).toMatchObject({
      ok: false,
      observation: 'field_missing',
      reason: 'watcher_host_not_started'
    })
  })

  it('RUNNING + 未挂 + 心跳新鲜（含边界 =阈值）→ ok + detail 透传', () => {
    const now = Date.now()
    const h = makeWatcherHandler(() => snapOf({ lastHeartbeatAtMs: now - THRESHOLD }), THRESHOLD)
    const r = h()
    expect(r.ok).toBe(true)
    if (r.ok) expect((r.data as { lifecycleState: string }).lifecycleState).toBe('RUNNING')
  })

  it('判挂 → field_missing(watchdog_hung)；非 RUNNING → lifecycle_<态>；心跳陈旧 → heartbeat_stale', () => {
    const now = Date.now()
    expect(makeWatcherHandler(() => snapOf({ isHung: true }), THRESHOLD)()).toMatchObject({ ok: false, reason: 'watchdog_hung' })
    expect(makeWatcherHandler(() => snapOf({ state: 'BACKOFF' }), THRESHOLD)()).toMatchObject({
      ok: false,
      reason: 'lifecycle_BACKOFF'
    })
    expect(
      makeWatcherHandler(() => snapOf({ lastHeartbeatAtMs: now - THRESHOLD - 1 }), THRESHOLD)()
    ).toMatchObject({ ok: false, reason: 'heartbeat_stale' })
  })
})
