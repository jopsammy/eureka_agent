/**
 * F14d/SB8·F-1 批4（D3 残余 U-6/U-7）：桥 base URL 周期收敛 hook 测试。
 *
 * 变更文档：.trae/documents/20261003_模块0_编排与桥启动方.md。
 *
 * 钉「渲染层口变收敛」契约（批3 O-1，ledger/F14a_70）：
 * - 桥崩/顺延/口变后，周期经既有 IPC `ApiServer_GetStatus` 刷新 store → **≤1 拍收敛新口**
 *   （旧行为「只读一次快照」= 打旧口，本 hook 消除之）；
 * - 失败关闭：IPC 异常 → 保留旧值（消费方 null/失败分支兜底），下轮恢复重试。
 *
 * 手法：#4 可控时钟（fake timers 推进 4s 拍）。
 */
import { act, render } from '@testing-library/react'
import { combineReducers, configureStore } from '@reduxjs/toolkit'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const mocks = vi.hoisted(() => ({
  getStatus: vi.fn(),
  store: null as unknown as ReturnType<typeof buildStoreRef>
}))

function buildStoreRef() {
  return configureStore({
    reducer: combineReducers({ runtime: runtimeReducer })
  })
}

vi.mock('@renderer/store', async () => {
  const { useSyncExternalStore } = await import('react')
  return {
    useAppDispatch: () => mocks.store.dispatch,
    useAppSelector: (selector: (state: never) => unknown) =>
      selector(
        useSyncExternalStore(
          (onStoreChange: () => void) => mocks.store.subscribe(onStoreChange),
          () => mocks.store.getState()
        ) as never
      ),
    useAppStore: () => mocks.store,
    persistor: {},
    handleSaveData: vi.fn(),
    default: {}
  }
})

vi.mock('@logger', () => ({
  loggerService: {
    withContext: () => ({ info: vi.fn(), warn: vi.fn(), error: vi.fn(), debug: vi.fn() })
  }
}))

import runtimeReducer from '@renderer/store/runtime'
import { useBridgeBaseUrlSync } from '../useBridgeBaseUrlSync'

const currentBridgeBaseURL = () =>
  (mocks.store.getState() as { runtime: { bridgeBaseURL: string | null } }).runtime.bridgeBaseURL

const Probe = () => {
  useBridgeBaseUrlSync()
  return null
}

describe('useBridgeBaseUrlSync — 桥 base URL 口变收敛（D3 残余 U-6/U-7）', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    mocks.store = buildStoreRef()
    ;(window as unknown as { api: unknown }).api = { apiServer: { getStatus: mocks.getStatus } }
    mocks.getStatus.mockReset()
  })

  afterEach(() => {
    vi.useRealTimers()
    vi.restoreAllMocks()
  })

  it('口变后周期收敛到新口（桥崩重启/顺延）', async () => {
    mocks.getStatus.mockResolvedValue({ running: true, config: null, bridgeBaseURL: 'http://127.0.0.1:28770' })
    render(<Probe />)
    await act(async () => {
      await vi.advanceTimersByTimeAsync(4_000)
    })
    expect(currentBridgeBaseURL()).toBe('http://127.0.0.1:28770')

    // 桥崩重启 → 新口；下一拍（4s）必须收敛新口（旧行为 = 只读一次快照 → 恒旧口）
    mocks.getStatus.mockResolvedValue({ running: true, config: null, bridgeBaseURL: 'http://127.0.0.1:28771' })
    await act(async () => {
      await vi.advanceTimersByTimeAsync(4_000)
    })
    expect(currentBridgeBaseURL()).toBe('http://127.0.0.1:28771')
  })

  it('失败关闭：IPC 异常保留旧值，下轮恢复收敛', async () => {
    mocks.getStatus.mockResolvedValueOnce({ running: true, config: null, bridgeBaseURL: 'http://127.0.0.1:28770' })
    render(<Probe />)
    await act(async () => {
      await vi.advanceTimersByTimeAsync(4_000)
    })
    expect(currentBridgeBaseURL()).toBe('http://127.0.0.1:28770')

    // IPC 异常：保留旧值（不 fail-open 清空），下轮重试
    mocks.getStatus.mockRejectedValueOnce(new Error('ipc down'))
    await act(async () => {
      await vi.advanceTimersByTimeAsync(4_000)
    })
    expect(currentBridgeBaseURL()).toBe('http://127.0.0.1:28770')

    mocks.getStatus.mockResolvedValueOnce({ running: true, config: null, bridgeBaseURL: 'http://127.0.0.1:28772' })
    await act(async () => {
      await vi.advanceTimersByTimeAsync(4_000)
    })
    expect(currentBridgeBaseURL()).toBe('http://127.0.0.1:28772')
  })

  it('unmount 清理：停止周期轮询', async () => {
    mocks.getStatus.mockResolvedValue({ running: true, config: null, bridgeBaseURL: 'http://127.0.0.1:28770' })
    const { unmount } = render(<Probe />)
    await act(async () => {
      await vi.advanceTimersByTimeAsync(4_000)
    })
    const callsBefore = mocks.getStatus.mock.calls.length
    unmount()
    await act(async () => {
      await vi.advanceTimersByTimeAsync(8_000)
    })
    expect(mocks.getStatus.mock.calls.length).toBe(callsBefore)
  })
})
