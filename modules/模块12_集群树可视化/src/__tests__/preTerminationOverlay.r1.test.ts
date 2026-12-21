/**
 * O8（F02-DEEP3）：预终止非终态 overlay 的 store 契约测试。
 *
 * 判据：
 * - mark → 可见；clear → 不可见；同 requestId 幂等（不刷新 startedAt/expiresAt）；
 * - TTL 到期自动清除（只清 overlay，不产生任何终态）；
 * - 订阅在变更时触发；reset 清空；
 * - 红先证：overlay 的存在**不等于**终态——store 不暴露 cancelled/failed 语义，也不写 terminalFacts。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import {
  clearPreTerminating,
  getPreTermination,
  isPreTerminating,
  markPreTerminating,
  preTerminationSnapshot,
  preTerminationVersion,
  resetPreTermination,
  subscribePreTermination
} from '../view/preTerminationOverlay'

describe('preTerminationOverlay (O8)', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    resetPreTermination()
  })
  afterEach(() => {
    resetPreTermination()
    vi.useRealTimers()
  })

  it('mark makes a node visible and exposes a request id', () => {
    markPreTerminating('node-a', 'term:node-a:1')
    expect(isPreTerminating('node-a')).toBe(true)
    expect(getPreTermination('node-a')?.requestId).toBe('term:node-a:1')
  })

  it('is idempotent for the same request id (does not refresh timestamps)', () => {
    markPreTerminating('node-a', 'req-1', 10_000)
    const first = getPreTermination('node-a')
    vi.advanceTimersByTime(2_000)
    markPreTerminating('node-a', 'req-1', 10_000)
    const second = getPreTermination('node-a')
    expect(second?.startedAt).toBe(first?.startedAt)
    expect(second?.expiresAt).toBe(first?.expiresAt)
  })

  it('a new request id replaces the previous overlay', () => {
    markPreTerminating('node-a', 'req-1', 10_000)
    vi.advanceTimersByTime(100)
    markPreTerminating('node-a', 'req-2', 10_000)
    expect(getPreTermination('node-a')?.requestId).toBe('req-2')
  })

  it('clear removes the overlay (idempotent)', () => {
    markPreTerminating('node-a', 'req-1')
    clearPreTerminating('node-a')
    clearPreTerminating('node-a')
    expect(isPreTerminating('node-a')).toBe(false)
  })

  it('TTL expiry clears only the overlay (no terminal semantics)', () => {
    markPreTerminating('node-a', 'req-1', 1_000)
    vi.advanceTimersByTime(1_001)
    expect(isPreTerminating('node-a')).toBe(false)
    // 红先证反事实：过期 ≠ 已终止。store 中没有终态字段可读。
    const entry = getPreTermination('node-a') as unknown as Record<string, unknown> | undefined
    expect(entry?.state).toBeUndefined()
    expect(entry?.cancelled).toBeUndefined()
  })

  it('notifies subscribers and exposes a stable snapshot/version', () => {
    let notifications = 0
    const unsubscribe = subscribePreTermination(() => {
      notifications += 1
    })
    const v0 = preTerminationVersion()
    markPreTerminating('node-a', 'req-1')
    expect(notifications).toBe(1)
    expect(preTerminationVersion()).toBeGreaterThan(v0)
    expect(preTerminationSnapshot().get('node-a')?.requestId).toBe('req-1')
    clearPreTerminating('node-a')
    expect(notifications).toBe(2)
    unsubscribe()
    markPreTerminating('node-b', 'req-2')
    expect(notifications).toBe(2)
  })
})
