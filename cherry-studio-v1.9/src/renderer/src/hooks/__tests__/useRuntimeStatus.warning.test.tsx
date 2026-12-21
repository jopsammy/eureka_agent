/**
 * useRuntimeStatus · warning 变化触发快照刷新（2026-12-19 资源门分级）。
 *
 * 钉住：同一 operationId/state 下 warning 变化（message/availableMemoryMb）必须触发
 * sameHandle 判异 → 订阅者收到新快照（否则 popover 警告区保持旧文案）。
 */
import { act, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { __resetRuntimeStatusForTests, useRuntimeStatus } from '../useRuntimeStatus'

const statusMock = vi.fn()

async function flushPoll(): Promise<void> {
  await act(async () => {
    await Promise.resolve()
    await Promise.resolve()
  })
}

describe('useRuntimeStatus · warning 参与 sameHandle 变化比较', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    __resetRuntimeStatusForTests()
    statusMock.mockReset()
    ;(window as unknown as { api: unknown }).api = {
      eurekaRuntime: { status: statusMock }
    }
  })

  afterEach(() => {
    __resetRuntimeStatusForTests()
    vi.useRealTimers()
  })

  it('warning 字段变化（message/avail）→ 快照刷新；无变化 → 不重推', async () => {
    statusMock.mockResolvedValue({
      operationId: 'op-1',
      state: 'ready',
      warning: { code: 'resource_tight', message: 'm1', availableMemoryMb: 4096 }
    })
    const { result } = renderHook(() => useRuntimeStatus())
    await flushPoll()
    expect(result.current.handle?.warning?.message).toBe('m1')
    const firstReceivedAt = result.current.receivedAt

    // 同 handle（含 warning 相同）→ 轮询不改变快照。
    await act(async () => {
      await vi.advanceTimersByTimeAsync(1000)
    })
    expect(statusMock).toHaveBeenCalledTimes(2)
    expect(result.current.receivedAt).toBe(firstReceivedAt)

    // 仅 warning 变化（state/operationId 不变）→ 必须刷新。
    statusMock.mockResolvedValue({
      operationId: 'op-1',
      state: 'ready',
      warning: { code: 'resource_tight', message: 'm2', availableMemoryMb: 3073 }
    })
    await act(async () => {
      await vi.advanceTimersByTimeAsync(1000)
    })
    expect(result.current.handle?.warning?.message).toBe('m2')
    expect(result.current.handle?.warning?.availableMemoryMb).toBe(3073)
    expect(result.current.receivedAt).not.toBe(firstReceivedAt)
  })
})
