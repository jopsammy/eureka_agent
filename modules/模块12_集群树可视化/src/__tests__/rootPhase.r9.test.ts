/**
 * R9 T1 · P-1：根相位纯函数（通道 A，红先证两跑制）。
 *
 * 判据来源：CP-V §3.2（3 值：idle / preparing / working；无 delegating）与 §8.4。
 * - `!generating` ⇒ idle（优先级最高）；
 * - restored / 任一进度证据 / pending intent ⇒ working；
 * - 有 turnStart 且无进度 ⇒ preparing；
 * - reload 回退（turnStart 不可恢复 = null）⇒ working，不得闪 preparing。
 */
import { describe, expect, it } from 'vitest'

import { deriveRootPhase, rootPhaseLabel, type RootPhaseInput } from '../view/rootPhase'

const input = (patch: Partial<RootPhaseInput> = {}): RootPhaseInput => ({
  generating: true,
  turnStartAtMs: 1000,
  hasProgress: false,
  hasPendingIntent: false,
  ...patch
})

/** 反事实断言：期望内部 AssertionError（证明判据非恒真）。 */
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

describe('R9 rootPhase：三值相位与转移', () => {
  it('idle：generating=false（即便有 turnStart / 进度 / pending / restored）', () => {
    const phase = deriveRootPhase(
      input({ generating: false, hasProgress: true, hasPendingIntent: true, restored: true })
    )
    expect(phase).toBe('idle')
    mustThrowAssertion(() => expect(phase).toBe('working'))
  })

  it('preparing：generating=true + turnStart 非空 + 无任何进度证据', () => {
    const phase = deriveRootPhase(input())
    expect(phase).toBe('preparing')
    mustThrowAssertion(() => expect(phase).toBe('working'))
  })

  it('working：出现 assistant 进度证据即退出 preparing（不靠计时器）', () => {
    const phase = deriveRootPhase(input({ hasProgress: true }))
    expect(phase).toBe('working')
    mustThrowAssertion(() => expect(phase).toBe('preparing'))
  })

  it('working：pending intent 视作进度证据', () => {
    const phase = deriveRootPhase(input({ hasPendingIntent: true }))
    expect(phase).toBe('working')
    mustThrowAssertion(() => expect(phase).toBe('idle'))
  })

  it('working：restored=true 直接落 working（历史重放不得闪 preparing）', () => {
    const phase = deriveRootPhase(input({ restored: true }))
    expect(phase).toBe('working')
    mustThrowAssertion(() => expect(phase).toBe('preparing'))
  })

  it('reload 回退：generating=true 且 turnStartAtMs=null ⇒ working（禁止 preparing）', () => {
    const phase = deriveRootPhase(input({ turnStartAtMs: null }))
    expect(phase).toBe('working')
    mustThrowAssertion(() => expect(phase).toBe('preparing'))
  })

  it('preparing 只在 turnStart 非空时成立（null 后 working 优先）', () => {
    expect(deriveRootPhase(input({ turnStartAtMs: 0 }))).toBe('preparing')
    expect(deriveRootPhase(input({ turnStartAtMs: null }))).toBe('working')
    mustThrowAssertion(() =>
      expect(deriveRootPhase(input({ turnStartAtMs: null }))).toBe('preparing')
    )
  })

  it('label：preparing=准备中 / working=运行中 / idle=集群树', () => {
    expect(rootPhaseLabel('preparing')).toBe('准备中')
    expect(rootPhaseLabel('working')).toBe('运行中')
    expect(rootPhaseLabel('idle')).toBe('集群树')
    mustThrowAssertion(() => expect(rootPhaseLabel('preparing')).toBe('集群树'))
  })

  it('枚举闭合：只可能返回 idle / preparing / working（不含 delegating）', () => {
    const phases = new Set<string>()
    for (const generating of [true, false]) {
      for (const turnStartAtMs of [0, null]) {
        for (const hasProgress of [true, false]) {
          for (const hasPendingIntent of [true, false]) {
            for (const restored of [true, false, undefined]) {
              phases.add(deriveRootPhase({ generating, turnStartAtMs, hasProgress, hasPendingIntent, restored }))
            }
          }
        }
      }
    }
    expect([...phases].sort()).toEqual(['idle', 'preparing', 'working'])
    expect(phases.has('delegating')).toBe(false)
    mustThrowAssertion(() => expect(phases.has('delegating')).toBe(true))
  })
})
