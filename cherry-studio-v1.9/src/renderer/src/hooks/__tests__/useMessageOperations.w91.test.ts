import {
  buildUrslUndoIntent,
  humanCheckpointUndoOptions,
  humanTurnUndoOptions
} from '@renderer/hooks/useMessageOperations'
import { describe, expect, it } from 'vitest'

// W91 补丁 A 红先证（2026-12-02）：
//   RED = agent 路径被误带 allow_partial 必抛；
//   RED = human 路径未带 allow_partial 必抛。
// W91_PATCH_A_RED=1 时启用反事实断言（期望失败），正向跑不启用。
const RED = typeof process !== 'undefined' && process.env?.W91_PATCH_A_RED === '1'
const SID = 'ses_w91'

const policyOf = (intent: Record<string, unknown>) => intent.policy as Record<string, unknown>
const scopeOf = (intent: Record<string, unknown>) => intent.scope as Record<string, unknown>

describe('W91 补丁 A · 人类手动撤销携带 allow_partial', () => {
  it('human turn undo → policy.allow_partial=true 且 actor=human', () => {
    const intent = buildUrslUndoIntent(SID, humanTurnUndoOptions())
    expect(intent.actor).toBe('human')
    expect(policyOf(intent).allow_partial).toBe(true)
    expect(scopeOf(intent).kind).toBe('turn')
  })

  it('human turn preempt 仍为 turn + allow_partial=true', () => {
    const intent = buildUrslUndoIntent(SID, humanTurnUndoOptions({ priority: 'preempt' }))
    expect(policyOf(intent).allow_partial).toBe(true)
    expect(policyOf(intent).priority).toBe('preempt')
    expect(scopeOf(intent).kind).toBe('turn')
  })

  it('human checkpoint undo → policy.allow_partial=true 且 scope.ref={seq,root}', () => {
    const intent = buildUrslUndoIntent(SID, humanCheckpointUndoOptions({ seq: 1, root: 'abc' }))
    expect(intent.actor).toBe('human')
    expect(policyOf(intent).allow_partial).toBe(true)
    expect(scopeOf(intent).kind).toBe('checkpoint')
    expect(scopeOf(intent).ref).toEqual({ seq: 1, root: 'abc' })
  })

  it('agent/自动化路径（默认 builder，不带 allowPartial）→ allow_partial=false（不被误带）', () => {
    const intent = buildUrslUndoIntent(SID, { scope: { kind: 'turn', ref: null, paths: null } })
    expect(policyOf(intent).allow_partial).toBe(false)
  })

  it('human helper 不可被 extra 覆盖 allowPartial=false（安全项强制）', () => {
    const intent = buildUrslUndoIntent(SID, humanTurnUndoOptions({ allowPartial: false }))
    expect(policyOf(intent).allow_partial).toBe(true)
  })

  it('RED counterfactual：human 未带 allow_partial 必抛（区分力证明）', () => {
    if (!RED) return
    const intent = buildUrslUndoIntent(SID, { scope: { kind: 'turn', ref: null, paths: null } })
    expect(policyOf(intent).allow_partial).toBe(true)
  })

  it('RED counterfactual：agent 被误带 allow_partial 必抛（区分力证明）', () => {
    if (!RED) return
    const intent = buildUrslUndoIntent(SID, humanTurnUndoOptions())
    expect(policyOf(intent).allow_partial).toBe(false)
  })
})
