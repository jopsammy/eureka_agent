// F17 R6-B2-P2：显示道滞后界（平仓计数）+ 等价护栏（property/对抗；非恒真证明）。
// 红先证：本文件先于实现——首跑 RED（shouldSkipDelivery 未导出 / stats.laneJumps 缺席 /
// LAG_BOUND_MS 未定义）；实现后 GREEN。等价护栏另含"坏守卫能红"对照（RED 对照 = 证明
// 判据有鉴别力，非恒真）。
import { FastTailController } from '@renderer/pages/home/Markdown/fastTail'
import { beforeEach, describe, expect, it } from 'vitest'

import {
  __resetFastLaneForTest,
  __setFastLaneTestConfigForTest,
  FAST_LANE_CONSTANTS,
  fastLane,
  shouldSkipDelivery
} from '../fastLane'

// ---------- 等价护栏 harness（复刻 Markdown 的合成顺序：lane 订阅先置 laneOwned，再 apply） ----------
type Step = { src: 'store' | 'lane'; text: string } | { reset: string } | { release: true }

const runSequence = (
  steps: Step[],
  guard: (cur: string, next: string, laneOwned: boolean, src: 'store' | 'lane') => boolean = shouldSkipDelivery
): { text: string; violations: string[] } => {
  let ctrl = new FastTailController('')
  let laneOwned = false
  const violations: string[] = []
  for (const s of steps) {
    if ('reset' in s) {
      ctrl = new FastTailController(s.reset)
      laneOwned = false
      continue
    }
    if ('release' in s) {
      laneOwned = false
      continue
    }
    if (s.src === 'lane') laneOwned = true // 订阅回调语义（守卫条件对此短路，保持一致镜像）
    if (guard(ctrl.text, s.text, laneOwned, s.src)) continue
    const prev = ctrl.text
    if (s.text !== prev && !s.text.startsWith(prev)) {
      violations.push(`non-prefix apply: "${prev}" -> "${s.text}" (src=${s.src})`)
    }
    ctrl.push(s.text)
  }
  return { text: ctrl.text, violations }
}

// 确定性序列生成器（seeded LCG；单流前缀链 = store 滞后快照 × lane 领先快照 × 陈旧重放）
const lcg = (seed: number) => () => {
  seed = (seed * 1103515245 + 12345) % 2147483648
  return seed / 2147483648
}
const ALPHABET = ['a', 'b', 'c', ' ', 'x', '你', '好', '\n', '`']
const genFinal = (rnd: () => number, len: number): string => {
  let s = ''
  for (let i = 0; i < len; i++) s += ALPHABET[Math.floor(rnd() * ALPHABET.length)]
  return s
}
const genStream = (rnd: () => number, final: string, gapMax: number): Step[] => {
  const steps: Step[] = []
  let storePos = 0
  let lanePos = 0
  let n = 0
  // 到达/推进交错：每一步随机选推进 store 或 lane（lane 允许超越 store），陈旧帧按概率插入
  while (storePos < final.length && n < 400) {
    n += 1
    const goLane = rnd() < 0.55 || storePos >= final.length
    if (goLane) {
      lanePos = Math.min(final.length, lanePos + 1 + Math.floor(rnd() * gapMax))
      steps.push({ src: 'lane', text: final.slice(0, lanePos) })
      if (rnd() < 0.25 && lanePos > 1) {
        const stale = 1 + Math.floor(rnd() * Math.max(1, lanePos - 1))
        steps.push({ src: 'lane', text: final.slice(0, stale) }) // 陈旧重放（须 skipe）
      }
    } else {
      const inc = 1 + Math.floor(rnd() * gapMax)
      const nextStore = Math.min(lanePos, storePos + inc) // store 不超越 lane 快照（同流前缀链）
      if (nextStore > storePos) {
        storePos = nextStore
        steps.push({ src: 'store', text: final.slice(0, storePos) })
      }
      if (rnd() < 0.3 && storePos > 1 && lanePos > 0) {
        const stale = 1 + Math.floor(rnd() * Math.max(1, storePos - 1))
        steps.push({ src: 'store', text: final.slice(0, stale) }) // 陈旧重放（lane 已领先 ⇒ 须 skip）
      }
    }
  }
  // 终态收敛：store 追平至全文
  steps.push({ src: 'store', text: final })
  steps.push({ src: 'lane', text: final })
  return steps
}

describe('F17 R6-B2-P2 fastLane 平仓（滞后界）', () => {
  let fakeNow = 0
  let rafCbs: Array<() => void>

  beforeEach(() => {
    fakeNow = 0
    rafCbs = []
    __resetFastLaneForTest()
    __setFastLaneTestConfigForTest({
      now: () => fakeNow,
      raf: (cb) => {
        rafCbs.push(cb)
        return rafCbs.length
      },
      schedule: (cb, ms) => {
        void ms
        rafCbs.push(cb)
        return rafCbs.length
      },
      enabled: () => true
    })
    void FAST_LANE_CONSTANTS
  })

  const flushRaf = (): void => {
    rafCbs.splice(0, rafCbs.length).forEach((cb) => cb())
  }

  it('J1 滞后超界 ⇒ 平仓计数（laneJumps=1 + lastJumpLagMs 记录）', () => {
    fastLane.register('b1', () => {})
    fastLane.publish('b1', 'a')
    fakeNow = FAST_LANE_CONSTANTS.LAG_BOUND_MS + 300 // 模拟 rAF 饥饿（超界未投递）
    flushRaf()
    const s = fastLane.stats()
    expect(s.laneJumps).toBe(1)
    expect(s.lastJumpLagMs).toBe(FAST_LANE_CONSTANTS.LAG_BOUND_MS + 300)
  })

  it('J2 帧节拍内投递 ⇒ 无平仓计数', () => {
    fastLane.register('b1', () => {})
    fastLane.publish('b1', 'a')
    fakeNow = 10 // < LAG_BOUND_MS
    flushRaf()
    expect(fastLane.stats().laneJumps).toBe(0)
  })

  it('J3 一次平仓后恢复正常节拍 ⇒ 不重复计数', () => {
    fastLane.register('b1', () => {})
    fastLane.publish('b1', 'a')
    fakeNow = FAST_LANE_CONSTANTS.LAG_BOUND_MS + 100
    flushRaf()
    fakeNow += 20
    fastLane.publish('b1', 'ab')
    fakeNow += 10
    flushRaf()
    expect(fastLane.stats().laneJumps).toBe(1)
  })
})

describe('F17 R6-B2-P2 等价护栏（任意增量序列 == 全量重解析结果）', () => {
  it('T1 lane 领先 + store 陈旧 + 收敛（决定性）', () => {
    const steps: Step[] = [
      { src: 'lane', text: 'Hello' },
      { src: 'lane', text: 'Hello Wor' },
      { src: 'store', text: 'Hello ' },
      { src: 'store', text: 'Hello Wor' },
      { src: 'lane', text: 'Hello World' },
      { src: 'store', text: 'Hello World!' }
    ]
    const r = runSequence(steps)
    expect(r.violations).toEqual([])
    expect(r.text).toBe('Hello World!')
  })

  it('T2 结构信号（换行）经 sync 路径仍收敛', () => {
    const steps: Step[] = [
      { src: 'lane', text: 'abc' },
      { src: 'lane', text: 'abc\ndef' },
      { src: 'lane', text: 'abc\ndef ghi' },
      { src: 'store', text: 'abc\ndef ghi!' }
    ]
    const r = runSequence(steps)
    expect(r.violations).toEqual([])
    expect(r.text).toBe('abc\ndef ghi!')
  })

  it('T3 围栏语境 + 闭合（结构重同步）', () => {
    const steps: Step[] = [
      { src: 'lane', text: '```\ncode' },
      { src: 'lane', text: '```\ncode x' },
      { src: 'lane', text: '```\ncode x\n```' },
      { src: 'store', text: '```\ncode x\n```\n尾' }
    ]
    const r = runSequence(steps)
    expect(r.violations).toEqual([])
    expect(r.text).toBe('```\ncode x\n```\n尾')
  })

  it('T4 终态交还（release）后 store 收尾推进', () => {
    const steps: Step[] = [
      { src: 'lane', text: 'Hi there' },
      { release: true },
      { src: 'store', text: 'Hi there!' }
    ]
    const r = runSequence(steps)
    expect(r.violations).toEqual([])
    expect(r.text).toBe('Hi there!')
  })

  it('T5 投影换相（reset）后重同步无残留', () => {
    const steps: Step[] = [
      { src: 'lane', text: '制品进度占位' },
      { reset: '真实文本' },
      { src: 'store', text: '真实文本abc' }
    ]
    const r = runSequence(steps)
    expect(r.violations).toEqual([])
    expect(r.text).toBe('真实文本abc')
  })

  it('P1 随机流 property（200 序列 × 前缀链交错）：终态 == 全文 且 无不回退违例', () => {
    for (let seed = 1; seed <= 200; seed++) {
      const rnd = lcg(seed)
      const final = genFinal(rnd, 40)
      const steps = genStream(rnd, final, 3)
      const r = runSequence(steps)
      expect(r.text, `seed=${seed} final=${JSON.stringify(final)}`).toBe(final)
      expect(r.violations, `seed=${seed}`).toEqual([])
    }
  })

  it('RED 对照（判据鉴别力）：坏守卫（恒不跳过）⇒ 违例被抓（不得恒绿）', () => {
    const steps: Step[] = [
      { src: 'lane', text: 'Hello Wor' },
      { src: 'store', text: 'Hello ' }, // 陈旧：无守卫时会回退
      { src: 'store', text: 'Hello World!' }
    ]
    const bad = runSequence(steps, () => false)
    expect(bad.violations.length).toBeGreaterThan(0)
  })
})
