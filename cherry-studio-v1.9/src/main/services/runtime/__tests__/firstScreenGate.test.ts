import { describe, expect, it } from 'vitest'

import { isPrewarmFirstScreenReady } from '../firstScreenGate'

describe('isPrewarmFirstScreenReady', () => {
  it('packaged：home-shell-interactive / agent-shell-interactive + ready + hasInput → true', () => {
    for (const reason of ['home-shell-interactive', 'agent-shell-interactive']) {
      expect(isPrewarmFirstScreenReady({ ready: true, reason, hasInput: true }, { isPackaged: true })).toBe(
        true
      )
    }
  })

  it('packaged：first-screen-interactive + ready + hasInput → true', () => {
    expect(
      isPrewarmFirstScreenReady(
        { ready: true, reason: 'first-screen-interactive', hasInput: true },
        { isPackaged: true }
      )
    ).toBe(true)
  })

  it('packaged：未 ready / 无 input / 快照缺失 → false', () => {
    expect(
      isPrewarmFirstScreenReady(
        { ready: false, reason: 'home-shell-interactive', hasInput: true },
        { isPackaged: true }
      )
    ).toBe(false)
    expect(
      isPrewarmFirstScreenReady(
        { ready: true, reason: 'home-shell-interactive', hasInput: false },
        { isPackaged: true }
      )
    ).toBe(false)
    expect(
      isPrewarmFirstScreenReady({ ready: true, reason: 'home-shell-interactive' }, { isPackaged: true })
    ).toBe(false)
    expect(isPrewarmFirstScreenReady(null, { isPackaged: true })).toBe(false)
  })

  it('dev：home-shell-interactive → false；first-screen-interactive → true（保持严格门）', () => {
    expect(
      isPrewarmFirstScreenReady(
        { ready: true, reason: 'home-shell-interactive', hasInput: true },
        { isPackaged: false }
      )
    ).toBe(false)
    expect(
      isPrewarmFirstScreenReady(
        { ready: true, reason: 'agent-shell-interactive', hasInput: true },
        { isPackaged: false }
      )
    ).toBe(false)
    expect(
      isPrewarmFirstScreenReady(
        { ready: true, reason: 'first-screen-interactive', hasInput: true },
        { isPackaged: false }
      )
    ).toBe(true)
  })

  it('未知 reason / 空 reason → false（不假绿）', () => {
    expect(
      isPrewarmFirstScreenReady({ ready: true, reason: 'max-wait-exceeded', hasInput: true }, { isPackaged: true })
    ).toBe(false)
    expect(isPrewarmFirstScreenReady({ ready: true, reason: '', hasInput: true }, { isPackaged: true })).toBe(
      false
    )
  })
})
