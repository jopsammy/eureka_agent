/**
 * FrameReconciler 单元测试（G-5；D5 seq 对账/gap/resync 判据）。
 */
import { describe, expect, it, vi } from 'vitest'

import { FrameReconciler } from '../watcher/client/frameReconciler'

describe('FrameReconciler（seq 对账）', () => {
  it('连续 seq → ok，期望前进', () => {
    const r = new FrameReconciler()
    expect(r.expectedSeq).toBe(0)
    expect(r.ingest(0)).toMatchObject({ status: 'ok', expectedSeq: 0, actualSeq: 0 })
    expect(r.ingest(1).status).toBe('ok')
    expect(r.ingest(2).status).toBe('ok')
    expect(r.expectedSeq).toBe(3)
  })

  it('seq > expected → gap（丢帧窗口），onGap 触发且只触发一次', () => {
    const onGap = vi.fn()
    const r = new FrameReconciler({ onGap })
    r.ingest(0)
    const res = r.ingest(3) // 1、2 丢失
    expect(res).toMatchObject({ status: 'gap', expectedSeq: 1, actualSeq: 3 })
    expect(onGap).toHaveBeenCalledTimes(1)
    expect(onGap).toHaveBeenCalledWith({ expectedSeq: 1, actualSeq: 3 })
    // 前进到 4：同缺口不重复触发
    expect(r.expectedSeq).toBe(4)
    expect(r.ingest(4).status).toBe('ok')
    expect(onGap).toHaveBeenCalledTimes(1)
  })

  it('seq < expected → duplicate（重放/迟到），不触发 gap', () => {
    const onGap = vi.fn()
    const r = new FrameReconciler({ onGap })
    r.ingest(0)
    r.ingest(1)
    const res = r.ingest(0)
    expect(res.status).toBe('duplicate')
    expect(onGap).not.toHaveBeenCalled()
    expect(r.expectedSeq).toBe(2) // 不回退
  })

  it('noteRecovered 单调前进校正期望（旧 report 不回退）', () => {
    const r = new FrameReconciler()
    r.ingest(0) // expected=1
    r.noteRecovered(5)
    expect(r.expectedSeq).toBe(6)
    r.noteRecovered(3) // 迟到旧 report
    expect(r.expectedSeq).toBe(6)
  })

  it('reset（子进程重启新 generation）复位到 0', () => {
    const r = new FrameReconciler()
    r.ingest(0)
    r.ingest(1)
    r.reset()
    expect(r.expectedSeq).toBe(0)
  })
})
