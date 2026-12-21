/**
 * f27 · W1-INFRA · r7/r8/r9-fix：相位单源纯函数（通道 A）。
 *
 * - `deriveGeneratingForPhase`（**r9-fix，2026-11-03 人类裁「收窄判据 + 修假 working」**）：
 *   `turnStartAtMs === null` + `rootTurnActive` ⇒ **false**（无回合上下文 ⇒ 历史拉取窗的
 *   `loadingByTopic` 不是回合在飞，不得判 working）；`turnStartAtMs` 已知 + 活跃 ⇒ true。
 *   原文保真（r8 口径，已被本次裁决推翻）：「`turnStartAtMs === null` + `rootTurnActive`
 *   ⇒ **true**（reload ⇒ working，设计 `CP_V_DESIGN.md:129`；r7 的「null ⇒ idle」口径
 *   已由人类裁决更正）」。
 * - running child / pending intent 不依赖 turnStart，恒为活跃证据。
 * - `hasAssistantTextInCurrentTurn`：只认当前回合 assistant 的非空 `main_text`，
 *   空消息壳 / 空文本 / 回合前文本 ⇒ false。
 */
import { describe, expect, it } from 'vitest'

import { hasAssistantTextInCurrentTurn } from '../domain/assistantText'
import type { TurnMessageLike } from '../domain/turnTimeline'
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

describe('r9-fix deriveGeneratingForPhase（无回合上下文不得假 working）', () => {
  it('null + 活跃（无回合上下文）⇒ false（reload 不得假 working）', () => {
    const generating = deriveGeneratingForPhase({
      turnStartAtMs: null,
      rootTurnActive: true,
      runningChildren: 0,
      pendingIntents: 0
    })
    expect(generating, 'reload（null + 活跃）无回合上下文 ⇒ 不得视为生成中').toBe(false)
    mustThrowAssertion(() => expect(generating).toBe(true))
  })

  it('null + 不活跃 + 无 child/pending ⇒ false（idle）', () => {
    expect(
      deriveGeneratingForPhase({
        turnStartAtMs: null,
        rootTurnActive: false,
        runningChildren: 0,
        pendingIntents: 0
      })
    ).toBe(false)
  })

  it('null + pending intent / running child ⇒ true（活跃证据不依赖 turnStart）', () => {
    expect(
      deriveGeneratingForPhase({
        turnStartAtMs: null,
        rootTurnActive: false,
        runningChildren: 0,
        pendingIntents: 1
      })
    ).toBe(true)
    expect(
      deriveGeneratingForPhase({
        turnStartAtMs: null,
        rootTurnActive: false,
        runningChildren: 1,
        pendingIntents: 0
      })
    ).toBe(true)
  })

  it('turnStart 已知 + 活跃 ⇒ true；不活跃且无 child/pending ⇒ false', () => {
    expect(
      deriveGeneratingForPhase({
        turnStartAtMs: 1000,
        rootTurnActive: true,
        runningChildren: 0,
        pendingIntents: 0
      })
    ).toBe(true)
    expect(
      deriveGeneratingForPhase({
        turnStartAtMs: 1000,
        rootTurnActive: false,
        runningChildren: 0,
        pendingIntents: 0
      })
    ).toBe(false)
  })
})

describe('r8 相位序列（trigger 组合式：generating + hasProgress 含 assistantText）', () => {
  const phaseOf = (input: {
    turnStartAtMs: number | null
    rootTurnActive: boolean
    assistantText: boolean
  }) =>
    deriveRootPhase({
      generating: deriveGeneratingForPhase({
        turnStartAtMs: input.turnStartAtMs,
        rootTurnActive: input.rootTurnActive,
        runningChildren: 0,
        pendingIntents: 0
      }),
      turnStartAtMs: input.turnStartAtMs,
      hasProgress: input.assistantText,
      hasPendingIntent: false,
      restored: false
    })

  it('纯文本回合：idle → preparing → working → idle', () => {
    expect(phaseOf({ turnStartAtMs: null, rootTurnActive: false, assistantText: false })).toBe('idle')
    expect(phaseOf({ turnStartAtMs: 1000, rootTurnActive: true, assistantText: false })).toBe('preparing')
    expect(phaseOf({ turnStartAtMs: 1000, rootTurnActive: true, assistantText: true })).toBe('working')
    expect(phaseOf({ turnStartAtMs: 1000, rootTurnActive: false, assistantText: true })).toBe('idle')
  })

  it('reload（turnStartAtMs=null + 活跃）⇒ idle（不得假 working / 不得 preparing）', () => {
    const phase = phaseOf({ turnStartAtMs: null, rootTurnActive: true, assistantText: false })
    expect(phase).toBe('idle')
    mustThrowAssertion(() => expect(phase).toBe('working'))
    mustThrowAssertion(() => expect(phase).toBe('preparing'))
  })
})

describe('r7 hasAssistantTextInCurrentTurn（消息壳不算证据）', () => {
  const blockOf = (id: unknown): { type?: unknown; content?: unknown } | null => {
    if (id === 'b_text') return { type: 'main_text', content: '真实文本' }
    if (id === 'b_empty') return { type: 'main_text', content: '   ' }
    if (id === 'b_tool') return { type: 'tool', content: '' }
    return null
  }

  const messages: TurnMessageLike[] = [
    { id: 'u_old', role: 'user', blocks: ['b_text'] },
    { id: 'a_old', role: 'assistant', blocks: ['b_text'] },
    { id: 'u_now', role: 'user', blocks: ['b_text'] },
    { id: 'a_shell', role: 'assistant', blocks: [] },
    { id: 'a_tool', role: 'assistant', blocks: ['b_tool'] },
    { id: 'a_empty', role: 'assistant', blocks: ['b_empty'] }
  ]

  it('当前回合只有空壳 / 空文本 / 工具块 ⇒ false', () => {
    const result = hasAssistantTextInCurrentTurn(messages, 'u_now', blockOf)
    expect(result).toBe(false)
    mustThrowAssertion(() => expect(result).toBe(true))
  })

  it('当前回合 assistant 有非空 main_text ⇒ true', () => {
    const withText: TurnMessageLike[] = [...messages, { id: 'a_text', role: 'assistant', blocks: ['b_text'] }]
    expect(hasAssistantTextInCurrentTurn(withText, 'u_now', blockOf)).toBe(true)
  })

  it('回合之前的 assistant 文本不算当前回合证据', () => {
    const before: TurnMessageLike[] = [
      { id: 'u_old', role: 'user', blocks: ['b_text'] },
      { id: 'a_old', role: 'assistant', blocks: ['b_text'] },
      { id: 'u_now', role: 'user', blocks: ['b_text'] }
    ]
    expect(hasAssistantTextInCurrentTurn(before, 'u_now', blockOf)).toBe(false)
  })

  it('origin 缺失 / 无 blockOf ⇒ false（不猜）', () => {
    expect(hasAssistantTextInCurrentTurn(messages, 'missing', blockOf)).toBe(false)
    expect(hasAssistantTextInCurrentTurn(messages, 'u_now', undefined)).toBe(false)
  })
})
