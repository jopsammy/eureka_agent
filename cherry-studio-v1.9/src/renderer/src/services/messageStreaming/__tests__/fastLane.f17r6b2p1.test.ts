// F17 R6-B2-P1：快车道显示道单测（帧合并 / 注册表 / 降级 / 守卫纯函数）。
// 红先证口径：本文件先于 fastLane 模块存在——首跑 = 能力缺席红（import 失败）；
// 实现后转绿。判据 = 可复算（注入时钟/调度，确定性复现）。
import { beforeEach, describe, expect, it } from 'vitest'

import {
  __resetFastLaneForTest,
  __setFastLaneTestConfigForTest,
  FAST_LANE_CONSTANTS,
  fastLane,
  isStaleBehind
} from '../fastLane'

describe('F17 R6-B2-P1 fastLane 显示道', () => {
  let fakeNow = 0
  let rafCbs: Array<() => void>
  let scheduleCbs: Array<{ cb: () => void; ms: number }>

  beforeEach(() => {
    fakeNow = 0
    rafCbs = []
    scheduleCbs = []
    __resetFastLaneForTest()
    __setFastLaneTestConfigForTest({
      now: () => fakeNow,
      raf: (cb) => {
        rafCbs.push(cb)
        return rafCbs.length
      },
      schedule: (cb, ms) => {
        scheduleCbs.push({ cb, ms })
        return scheduleCbs.length
      },
      enabled: () => true
    })
  })

  const flushRaf = (): void => {
    const cbs = rafCbs.splice(0, rafCbs.length)
    for (const cb of cbs) cb()
  }

  it('L1 帧合并：同帧同块多次 publish ⇒ 单排程 + 单投递（latest-wins）', () => {
    const got: string[] = []
    fastLane.register('b1', (t) => got.push(t))
    fastLane.publish('b1', 'a')
    fastLane.publish('b1', 'ab')
    fastLane.publish('b1', 'abc')
    expect(rafCbs.length).toBe(1)
    flushRaf()
    expect(got).toEqual(['abc'])
    const s = fastLane.stats()
    expect(s.publishes).toBe(3)
    expect(s.deliveries).toBe(1)
    expect(s.coalesced).toBe(2)
  })

  it('L2 多块同帧：每块各一次投递（≤1 更新/帧/块）', () => {
    const got1: string[] = []
    const got2: string[] = []
    fastLane.register('b1', (t) => got1.push(t))
    fastLane.register('b2', (t) => got2.push(t))
    fastLane.publish('b1', 'x1')
    fastLane.publish('b2', 'y1')
    fastLane.publish('b1', 'x2')
    flushRaf()
    expect(got1).toEqual(['x2'])
    expect(got2).toEqual(['y1'])
  })

  it('L3 跨帧：flush 后再次 publish ⇒ 新排程新投递', () => {
    const got: string[] = []
    fastLane.register('b1', (t) => got.push(t))
    fastLane.publish('b1', 'a')
    flushRaf()
    fastLane.publish('b1', 'ab')
    expect(rafCbs.length).toBe(1)
    flushRaf()
    expect(got).toEqual(['a', 'ab'])
  })

  it('L4 注册即追平：先 publish（无订阅）后 register ⇒ 立即收到最新', () => {
    fastLane.publish('b1', 'hello')
    flushRaf() // 无订阅：不投递，但 latest 保留
    const got: string[] = []
    fastLane.register('b1', (t) => got.push(t))
    expect(got).toEqual(['hello'])
  })

  it('L5 注销后不再投递', () => {
    const got: string[] = []
    const unregister = fastLane.register('b1', (t) => got.push(t))
    fastLane.publish('b1', 'a')
    flushRaf()
    unregister()
    fastLane.publish('b1', 'ab')
    flushRaf()
    expect(got).toEqual(['a'])
  })

  it('L6 clear：最新值清除后 register 不追平', () => {
    fastLane.publish('b1', 'a')
    flushRaf()
    fastLane.clear('b1')
    const got: string[] = []
    fastLane.register('b1', (t) => got.push(t))
    expect(got).toEqual([])
  })

  it('L7 订阅者异常不反噬：h1 抛错仍投递 h2', () => {
    const got: string[] = []
    fastLane.register('b1', () => {
      throw new Error('consumer boom')
    })
    fastLane.register('b2', (t) => got.push(t))
    fastLane.publish('b1', 'a')
    fastLane.publish('b2', 'b')
    expect(() => flushRaf()).not.toThrow()
    expect(got).toEqual(['b'])
  })

  it('L8 flag off：publish 恒等旁路（不排程不投递）', () => {
    __setFastLaneTestConfigForTest({ enabled: () => false })
    const got: string[] = []
    fastLane.register('b1', (t) => got.push(t))
    fastLane.publish('b1', 'a')
    expect(rafCbs.length).toBe(0)
    expect(got).toEqual([])
  })

  it('L9 预算护栏：投递超预算 ⇒ 进入降级窗（更激进合并），窗内走定时排程', () => {
    fastLane.register('b1', () => {
      fakeNow += FAST_LANE_CONSTANTS.FRAME_BUDGET_MS + 6 // 超预算投递
    })
    fastLane.publish('b1', 'a')
    flushRaf()
    expect(fastLane.stats().budgetExceeded).toBe(1)
    // 降级窗内：publish 不再走 rAF，改走 schedule(降级间隔)
    fastLane.publish('b1', 'ab')
    expect(rafCbs.length).toBe(0)
    expect(scheduleCbs.length).toBe(1)
    expect(scheduleCbs[0].ms).toBe(FAST_LANE_CONSTANTS.DEGRADE_INTERVAL_MS)
    scheduleCbs.shift()!.cb()
    expect(fastLane.stats().degradedFrames).toBe(1)
    // 降级窗过去后恢复 rAF
    fakeNow += FAST_LANE_CONSTANTS.DEGRADE_DURATION_MS + 50
    fastLane.publish('b1', 'abc')
    expect(rafCbs.length).toBe(1)
  })

  it('L10 守卫纯函数：落后（前缀）判定', () => {
    expect(isStaleBehind('abc', 'ab')).toBe(true)
    expect(isStaleBehind('abc', 'abc')).toBe(false)
    expect(isStaleBehind('ab', 'abc')).toBe(false)
    expect(isStaleBehind('abd', 'abx')).toBe(false) // 非前缀 = 重置/分叉，不按落后处理
    expect(isStaleBehind('', 'a')).toBe(false)
  })
})
