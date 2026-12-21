/**
 * f39 W3 / T13：rootPhase 消费子树活动。
 *
 * 判据：根回合结束（generating=false）但子树仍活跃 ⇒ working（不是 idle）；
 * 子树全静默 ⇒ 既有 idle 行为不变；红先证证明判据非恒真。
 */
import { describe, expect, it } from 'vitest'

import { deriveGeneratingForPhase, deriveRootPhase } from '../view/rootPhase'

const mustThrowAssertion = (fn: () => void): void => {
  let thrown: unknown = null
  try {
    fn()
  } catch (error) {
    thrown = error
  }
  expect(thrown).not.toBeNull()
  expect((thrown as Error).name).toBe('AssertionError')
}

describe('deriveGeneratingForPhase：subtreeActive 消费', () => {
  it('子树活跃 ⇒ 生成中（即使宿主回合标志 false）', () => {
    expect(
      deriveGeneratingForPhase({
        turnStartAtMs: null,
        rootTurnActive: false,
        runningChildren: 0,
        pendingIntents: 0,
        subtreeActive: true
      })
    ).toBe(true)
  })

  it('子树全静默 + 回合未活跃 ⇒ 不生成（既有行为不变）', () => {
    expect(
      deriveGeneratingForPhase({
        turnStartAtMs: null,
        rootTurnActive: false,
        runningChildren: 0,
        pendingIntents: 0,
        subtreeActive: false
      })
    ).toBe(false)
  })

  it('红先证：子树活跃不得判不生成', () => {
    mustThrowAssertion(() =>
      expect(
        deriveGeneratingForPhase({
          turnStartAtMs: null,
          rootTurnActive: false,
          runningChildren: 0,
          pendingIntents: 0,
          subtreeActive: true
        })
      ).toBe(false)
    )
  })
})

describe('deriveRootPhase：父等待后代 = working', () => {
  it('generating=false + subtreeActive=true ⇒ working', () => {
    expect(
      deriveRootPhase({
        generating: false,
        turnStartAtMs: null,
        hasProgress: false,
        hasPendingIntent: false,
        subtreeActive: true
      })
    ).toBe('working')
  })

  it('generating=false + subtreeActive=false ⇒ idle（旧行为）', () => {
    expect(
      deriveRootPhase({
        generating: false,
        turnStartAtMs: null,
        hasProgress: false,
        hasPendingIntent: false,
        subtreeActive: false
      })
    ).toBe('idle')
  })

  it('generating=true + subtreeActive=true + turnStart 在场 ⇒ working（不闪 preparing）', () => {
    expect(
      deriveRootPhase({
        generating: true,
        turnStartAtMs: 123,
        hasProgress: false,
        hasPendingIntent: false,
        subtreeActive: true
      })
    ).toBe('working')
  })

  it('红先证：父等待后代不得落 idle', () => {
    mustThrowAssertion(() =>
      expect(
        deriveRootPhase({
          generating: false,
          turnStartAtMs: null,
          hasProgress: false,
          hasPendingIntent: false,
          subtreeActive: true
        })
      ).toBe('idle')
    )
  })
})
