/**
 * F6（F02 round 8）：预终止 overlay 不得抢占真实终态。
 *
 * 判据：真实终态（terminated / cancelled / failed / succeeded）抑制 «终止中…»；
 * 非终态（有 overlay 时）显示；无 overlay 一律不显示。
 */
import { describe, expect, it } from 'vitest'

import { shouldShowPreTerminating } from '../view/preTerminationOverlay'

describe('shouldShowPreTerminating (F6 precedence)', () => {
  it('suppresses pre-terminating for every real terminal state', () => {
    expect(shouldShowPreTerminating(true, { terminated: true })).toBe(false)
    expect(shouldShowPreTerminating(true, { state: 'cancelled' })).toBe(false)
    expect(shouldShowPreTerminating(true, { state: 'failed' })).toBe(false)
    expect(shouldShowPreTerminating(true, { state: 'succeeded' })).toBe(false)
  })

  it('shows pre-terminating for non-terminal states', () => {
    for (const state of ['requested', 'spawning', 'running', 'blocked', 'settling', 'unknown']) {
      expect(shouldShowPreTerminating(true, { state })).toBe(true)
    }
  })

  it('does not show pre-terminating without an overlay entry', () => {
    expect(shouldShowPreTerminating(false, { state: 'running' })).toBe(false)
    expect(shouldShowPreTerminating(false, { state: 'cancelled' })).toBe(false)
  })
})
