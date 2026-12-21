// F17 R4 / K-c·F1 帧预算哨兵——状态机机械化单测（GREEN 正向 + RED 反事实两跑制）。
//
// 判据（R3 设计稿 §二.2 语义等效代理；产品内不可测 CDP 送显帧的口径偏离与理由
// 见 frameBudgetSentinel.ts 头注）：装饰动画持续在场 ≥ SUSTAIN_MS=4s（≈连续 2 个
// 2s 翻涌窗）⇒ 降频；缺席 ≥ RECOVER_MS=4s ⇒ 恢复；content-aware（内容动画零触碰）。
// RED 跑法：$env:F17_R4_REDFIRST='1'; vitest run <本文件> --testNamePattern RED-FIRST
import { afterEach, describe, expect, it, vi } from 'vitest'

import {
  __resetFrameBudgetForTest,
  FRAME_BUDGET_CONSTANTS,
  FrameBudgetMonitor,
  isDecorativeAnimation,
  KNOWN_DECORATIVE_ANIMATION_NAMES,
  type DecorativeAnimationHandle,
  type FrameBudgetApplier
} from '../frameBudgetSentinel'

const RED_RUN = typeof process !== 'undefined' && process.env?.F17_R4_REDFIRST === '1'

class FakeApplier implements FrameBudgetApplier {
  present: string[] = []
  throttleCalls: Array<string[]> = []
  restoreCalls = 0
  collectDecorative(): DecorativeAnimationHandle[] {
    return this.present.map((key) => ({ key }))
  }
  throttle(handles: DecorativeAnimationHandle[]): void {
    this.throttleCalls.push(handles.map((h) => h.key))
  }
  restore(): void {
    this.restoreCalls += 1
  }
}

let clock = 0
const now = () => clock

const makeMonitor = (applier: FakeApplier, overrides: Partial<ConstructorParameters<typeof FrameBudgetMonitor>[0]> = {}) => {
  const changes: boolean[] = []
  const monitor = new FrameBudgetMonitor({
    applier,
    now,
    onThrottleChange: (t) => changes.push(t),
    ...overrides
  })
  return { monitor, changes }
}

afterEach(() => {
  __resetFrameBudgetForTest()
  vi.unstubAllGlobals()
})

describe('帧预算监视状态机（GREEN 正向）', () => {
  it('G-翻涌触发：装饰持续在场 4s ⇒ 进入降频（3.999s 前不触发）', () => {
    const applier = new FakeApplier()
    applier.present = ['a']
    const { monitor, changes } = makeMonitor(applier)

    clock = 0
    expect(monitor.sample()).toBe('noop')
    clock = FRAME_BUDGET_CONSTANTS.SUSTAIN_MS - 1
    expect(monitor.sample()).toBe('noop')
    expect(monitor.throttled).toBe(false)

    clock = FRAME_BUDGET_CONSTANTS.SUSTAIN_MS
    expect(monitor.sample()).toBe('throttled')
    expect(monitor.throttled).toBe(true)
    expect(changes).toEqual([true])
    expect(applier.throttleCalls).toEqual([['a']])
  })

  it('G-降频期间重申：新出现的装饰动画被补入（每轮 sample 重申）', () => {
    const applier = new FakeApplier()
    applier.present = ['a']
    const { monitor } = makeMonitor(applier)
    clock = 0
    monitor.sample()
    clock = FRAME_BUDGET_CONSTANTS.SUSTAIN_MS
    monitor.sample()
    expect(monitor.throttled).toBe(true)

    applier.present = ['a', 'b']
    clock += FRAME_BUDGET_CONSTANTS.SAMPLE_MS
    monitor.sample()
    expect(applier.throttleCalls[applier.throttleCalls.length - 1]).toEqual(['a', 'b'])
  })

  it('G-恢复：装饰缺席 4s ⇒ 恢复（3.999s 前不恢复）', () => {
    const applier = new FakeApplier()
    applier.present = ['a']
    const { monitor, changes } = makeMonitor(applier)
    clock = 0
    monitor.sample()
    clock = FRAME_BUDGET_CONSTANTS.SUSTAIN_MS
    monitor.sample()
    expect(monitor.throttled).toBe(true)

    applier.present = []
    clock += FRAME_BUDGET_CONSTANTS.SAMPLE_MS
    monitor.sample() // absentSince 起点
    clock += FRAME_BUDGET_CONSTANTS.RECOVER_MS - 1
    expect(monitor.sample()).toBe('noop')
    expect(monitor.throttled).toBe(true)

    clock += 1
    expect(monitor.sample()).toBe('restored')
    expect(monitor.throttled).toBe(false)
    expect(applier.restoreCalls).toBe(1)
    expect(changes).toEqual([true, false])
  })

  it('G-content-aware：无装饰在场（内容动画场景）⇒ 永不触发/永不触碰', () => {
    const applier = new FakeApplier()
    applier.present = []
    const { monitor } = makeMonitor(applier)
    for (let i = 0; i < 20; i++) {
      clock += FRAME_BUDGET_CONSTANTS.SAMPLE_MS
      expect(monitor.sample()).toBe('noop')
    }
    expect(monitor.throttled).toBe(false)
    expect(applier.throttleCalls).toEqual([])
    expect(applier.restoreCalls).toBe(0)
  })

  it('G-瞬态不误伤：装饰在场 <4s 即消失 ⇒ 不触发', () => {
    const applier = new FakeApplier()
    applier.present = ['a']
    const { monitor } = makeMonitor(applier)
    clock = 0
    monitor.sample()
    clock = 3_000
    applier.present = []
    monitor.sample()
    clock = 10_000
    monitor.sample()
    expect(monitor.throttled).toBe(false)
    expect(applier.throttleCalls).toEqual([])
  })
})

describe('装饰动画判据（isDecorativeAnimation）', () => {
  const stubKeyframeEffect = () => {
    class FakeKeyframeEffect {
      constructor(public target: unknown) {}
    }
    vi.stubGlobal('KeyframeEffect', FakeKeyframeEffect)
  }

  const makeAnim = (opts: {
    playState?: string
    iterations?: number
    duration?: number
    animationName?: string | null
    target?: Element | null
  }): Animation =>
    ({
      playState: opts.playState ?? 'running',
      animationName: opts.animationName ?? null,
      effect: {
        getComputedTiming: () => ({ iterations: opts.iterations ?? Infinity, duration: opts.duration ?? 875 }),
        target: opts.target ?? null,
        __isKeyframeEffect: true
      }
    }) as unknown as Animation

  it('G-白名单名 + ∞ + running ⇒ 装饰（即使目标未知）', () => {
    stubKeyframeEffect()
    const anim = makeAnim({ animationName: 'react-spinners-BeatLoader-beat' })
    expect(KNOWN_DECORATIVE_ANIMATION_NAMES.has('react-spinners-BeatLoader-beat')).toBe(true)
    expect(isDecorativeAnimation(anim)).toBe(true)
  })

  it('G-∞ + 短时长 + 无文本元素 ⇒ 装饰（styled-components 哈希名 shimmer 启发）', () => {
    stubKeyframeEffect()
    const target = document.createElement('div')
    document.body.appendChild(target)
    // 通过全局 stub 后的 KeyframeEffect 构造实例，使 instanceof 命中
    const effect = new (globalThis as unknown as { KeyframeEffect: new (t: Element) => object }).KeyframeEffect(target)
    const anim = {
      playState: 'running',
      animationName: null,
      effect: Object.assign(effect, { getComputedTiming: () => ({ iterations: Infinity, duration: 2400 }) })
    } as unknown as Animation
    expect(isDecorativeAnimation(anim)).toBe(true)
    target.remove()
  })

  it('G-有限迭代（入场动画）⇒ 非装饰', () => {
    stubKeyframeEffect()
    const target = document.createElement('div')
    document.body.appendChild(target)
    expect(isDecorativeAnimation(makeAnim({ iterations: 1, target }))).toBe(false)
    target.remove()
  })

  it('G-带文本元素（内容动画）⇒ 非装饰', () => {
    stubKeyframeEffect()
    const target = document.createElement('div')
    target.textContent = '正在生成内容'
    document.body.appendChild(target)
    const effect = new (globalThis as unknown as { KeyframeEffect: new (t: Element) => object }).KeyframeEffect(target)
    const anim = {
      playState: 'running',
      animationName: null,
      effect: Object.assign(effect, { getComputedTiming: () => ({ iterations: Infinity, duration: 2400 }) })
    } as unknown as Animation
    expect(isDecorativeAnimation(anim)).toBe(false)
    target.remove()
  })

  it('G-paused（已由哨兵接管或被暂停）⇒ 非 running 不重复判定', () => {
    stubKeyframeEffect()
    expect(isDecorativeAnimation(makeAnim({ playState: 'paused', animationName: 'react-spinners-BeatLoader-beat' }))).toBe(
      false
    )
  })
})

// ---------------------------------------------------------------------------
// RED-FIRST（反事实，期望 AssertionError）——证明 GREEN 判据非恒真。
// ---------------------------------------------------------------------------
describe.runIf(RED_RUN)('RED-FIRST 反事实（期望 AssertionError）', () => {
  it('RED-FIRST 1：装饰持续在场必须「不触发降频」（反事实）', () => {
    const applier = new FakeApplier()
    applier.present = ['a']
    const { monitor } = makeMonitor(applier)
    clock = 0
    monitor.sample()
    clock = FRAME_BUDGET_CONSTANTS.SUSTAIN_MS
    monitor.sample()
    expect(monitor.throttled, '反事实：持续在场满 4s 触发降频实为正确行为').toBe(false)
  })

  it('RED-FIRST 2：缺席满 4s 必须「不恢复」（反事实）', () => {
    const applier = new FakeApplier()
    applier.present = ['a']
    const { monitor } = makeMonitor(applier)
    clock = 0
    monitor.sample()
    clock = FRAME_BUDGET_CONSTANTS.SUSTAIN_MS
    monitor.sample()
    applier.present = []
    clock += FRAME_BUDGET_CONSTANTS.SAMPLE_MS
    monitor.sample()
    clock += FRAME_BUDGET_CONSTANTS.RECOVER_MS
    monitor.sample()
    expect(applier.restoreCalls, '反事实：缺席满 4s 恢复实为正确行为').toBe(0)
  })
})
