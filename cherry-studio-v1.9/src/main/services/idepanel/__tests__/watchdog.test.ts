/**
 * HostWatchdog 单元测试（可控时钟，popper-sword 手法 4）。
 * 窗口标定：判挂阈值 6s = 3×心跳（clocks.ts 标定）；检查粒度 2s → 判挂落窗
 * (6s, 8s]——本测试断言「>6s 判挂 + 锁存单次 + 恢复回调」语义而非撞概率。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { HEARTBEAT_INTERVAL_MS, WATCHDOG_HANG_THRESHOLD_MS } from '@watcher-host'

import { HostWatchdog } from '../watcher/client/watchdog'

describe('HostWatchdog 心跳判挂（6s = 3×2s 标定）', () => {
  let onHang: ReturnType<typeof vi.fn>
  let onRecovered: ReturnType<typeof vi.fn>
  let wd: HostWatchdog

  beforeEach(() => {
    vi.useFakeTimers()
    onHang = vi.fn()
    onRecovered = vi.fn()
    wd = new HostWatchdog({ onHang, onRecovered })
  })

  afterEach(() => {
    wd.stop()
    vi.useRealTimers()
  })

  it('常量投影断言：阈值=3×心跳周期（单真相源 clocks.ts）', () => {
    expect(WATCHDOG_HANG_THRESHOLD_MS).toBe(3 * HEARTBEAT_INTERVAL_MS)
  })

  it('start 后对账基线生效：从未心跳的子进程 6s 后判挂（覆盖启动即挂起形态）', () => {
    wd.start()
    vi.advanceTimersByTime(WATCHDOG_HANG_THRESHOLD_MS)
    expect(onHang).not.toHaveBeenCalled()
    vi.advanceTimersByTime(HEARTBEAT_INTERVAL_MS) // 越过阈值到下一检查点
    expect(onHang).toHaveBeenCalledTimes(1)
    expect((onHang.mock.calls[0][0] as number) > WATCHDOG_HANG_THRESHOLD_MS).toBe(true)
  })

  it('正常心跳节奏不判挂；停滞后判挂锁存单次（不重复轰炸）', () => {
    wd.start()
    for (let i = 0; i < 5; i++) {
      vi.advanceTimersByTime(HEARTBEAT_INTERVAL_MS)
      wd.noteHeartbeat()
    }
    expect(onHang).not.toHaveBeenCalled()
    vi.advanceTimersByTime(WATCHDOG_HANG_THRESHOLD_MS + HEARTBEAT_INTERVAL_MS * 6)
    expect(onHang).toHaveBeenCalledTimes(1)
  })

  it('判挂后心跳恢复 → onRecovered；再次停滞可再判挂', () => {
    wd.start()
    vi.advanceTimersByTime(WATCHDOG_HANG_THRESHOLD_MS + HEARTBEAT_INTERVAL_MS)
    expect(onHang).toHaveBeenCalledTimes(1)
    wd.noteHeartbeat()
    expect(onRecovered).toHaveBeenCalledTimes(1)
    expect(wd.isHung).toBe(false)
    vi.advanceTimersByTime(WATCHDOG_HANG_THRESHOLD_MS + HEARTBEAT_INTERVAL_MS)
    expect(onHang).toHaveBeenCalledTimes(2)
  })

  it('stop 后不再判挂', () => {
    wd.start()
    wd.stop()
    vi.advanceTimersByTime(WATCHDOG_HANG_THRESHOLD_MS * 3)
    expect(onHang).not.toHaveBeenCalled()
  })
})
