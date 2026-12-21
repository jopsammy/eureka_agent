/**
 * f27 · W1-INFRA · r5（2026-11-03）：根相位进度证据判据。
 *
 * 口径：CP_V_DESIGN.md:120「任一 progress evidence（assistant 文本 / 真实节点 /
 * pending intent）⇒ working」；同时反证「无证据不得恒 working」。
 */
import { describe, expect, it } from 'vitest'

import {
  PROGRESS_EVIDENCE_ORDER,
  deriveRootPhaseFromEvidence,
  hasProgressEvidence,
  progressEvidenceKinds,
  refineRootPhase,
  type ProgressEvidence,
  type RootPhaseInput
} from '../view/rootPhase'

const input = (patch: Partial<RootPhaseInput> = {}): RootPhaseInput => ({
  generating: true,
  turnStartAtMs: 1000,
  hasProgress: false,
  hasPendingIntent: false,
  ...patch
})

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

describe('r5 根相位：进度证据 → working', () => {
  it('assistantText（宿主证据）⇒ working；无证据 ⇒ preparing', () => {
    expect(deriveRootPhaseFromEvidence(input(), { assistantText: true })).toBe('working')
    expect(deriveRootPhaseFromEvidence(input(), {})).toBe('preparing')
    mustThrowAssertion(() => expect(deriveRootPhaseFromEvidence(input(), {})).toBe('working'))
  })

  it('真实节点 / pending intent / 工具块均视为进度证据', () => {
    for (const evidence of [
      { realNode: true },
      { pendingIntent: true },
      { toolBlock: true }
    ] as ProgressEvidence[]) {
      expect(deriveRootPhaseFromEvidence(input(), evidence)).toBe('working')
    }
  })

  it('无 generating ⇒ idle（证据不得把 idle 拉成 working）', () => {
    expect(deriveRootPhaseFromEvidence(input({ generating: false }), { assistantText: true })).toBe('idle')
    mustThrowAssertion(() =>
      expect(deriveRootPhaseFromEvidence(input({ generating: false }), { assistantText: true })).toBe('working')
    )
  })

  it('reload（turnStartAtMs=null）仍落 working（不闪 preparing；既有语义不变）', () => {
    expect(deriveRootPhaseFromEvidence(input({ turnStartAtMs: null }), {})).toBe('working')
  })
})

describe('r5 消费点：refineRootPhase 只向上提升 preparing', () => {
  it('preparing + 证据 ⇒ working；preparing 无证据 ⇒ preparing', () => {
    expect(refineRootPhase('preparing', { assistantText: true })).toBe('working')
    expect(refineRootPhase('preparing', {})).toBe('preparing')
    mustThrowAssertion(() => expect(refineRootPhase('preparing', {})).toBe('working'))
  })

  it('idle / working 原样返回（反事实：idle 不得被提升）', () => {
    expect(refineRootPhase('idle', { assistantText: true, realNode: true })).toBe('idle')
    expect(refineRootPhase('working', {})).toBe('working')
    mustThrowAssertion(() => expect(refineRootPhase('idle', { realNode: true })).toBe('working'))
  })

  it('证据种类稳定顺序（DOM 锚可复算）', () => {
    expect(progressEvidenceKinds({ toolBlock: true, assistantText: true })).toEqual([
      'assistantText',
      'toolBlock'
    ])
    expect(PROGRESS_EVIDENCE_ORDER).toEqual(['assistantText', 'realNode', 'pendingIntent', 'toolBlock'])
    expect(hasProgressEvidence({})).toBe(false)
    expect(hasProgressEvidence({ realNode: true })).toBe(true)
  })
})
