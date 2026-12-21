import { describe, expect, it } from 'vitest'
import {
  ACK_TIMEOUT_MS,
  CRASH_SIGNATURE_SWITCH_THRESHOLD,
  DEBOUNCE_MS,
  ENGINE_SELF_CHECK_SCAN_REJECT_MS,
  FRAME_CONTENT_MAX_BYTES,
  HEARTBEAT_INTERVAL_MS,
  REVALIDATE_INTERVAL_MS,
  REVALIDATE_MAX_PATHS,
  SHUTDOWN_GRACE_MS,
  WATCHDOG_HANG_THRESHOLD_MS
} from '../clocks'

describe('clocks 窗口常量单点（数值锚定，调窗只改 clocks.ts）', () => {
  it('契约投影值逐条锚定（schema default 镜像）', () => {
    expect(DEBOUNCE_MS).toBe(100)
    expect(HEARTBEAT_INTERVAL_MS).toBe(2000)
    expect(REVALIDATE_INTERVAL_MS).toBe(5000)
    expect(REVALIDATE_MAX_PATHS).toBe(100)
    expect(SHUTDOWN_GRACE_MS).toBe(2000)
  })

  it('派生关系锚定：判挂 = 3×心跳', () => {
    expect(WATCHDOG_HANG_THRESHOLD_MS).toBe(3 * HEARTBEAT_INTERVAL_MS)
    expect(WATCHDOG_HANG_THRESHOLD_MS).toBe(6000)
  })

  it('不经协议下发项锚定（ack 5s / 自检拒绝窗 1s / 帧上限 2MB / 崩溃连发 2 次）', () => {
    expect(ACK_TIMEOUT_MS).toBe(5000)
    expect(ENGINE_SELF_CHECK_SCAN_REJECT_MS).toBe(1000)
    expect(FRAME_CONTENT_MAX_BYTES).toBe(2 * 1024 * 1024)
    expect(CRASH_SIGNATURE_SWITCH_THRESHOLD).toBe(2)
  })
})
