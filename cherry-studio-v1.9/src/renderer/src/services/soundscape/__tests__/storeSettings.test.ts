import { describe, expect, it } from 'vitest'

import { resetSoundscape, setSoundscape, settingsSlice } from '@renderer/store/settings'

import { backfillSoundscapeSettings, createDefaultSoundscapeSettings } from '../settings'

const init = () => settingsSlice.reducer(undefined, { type: '@@INIT' } as any)

describe('f35 settings slice (D2 persistence round-trip)', () => {
  it('starts with version 2, 100% all-on, including the two new IDs', () => {
    const s = init()
    expect(s.soundscape.version).toBe(2)
    expect(s.soundscape.masterVolume).toBe(100)
    expect(s.soundscape.enabled).toBe(true)
    expect(s.soundscape.chatbox.enabled).toBe(true)
    expect(s.soundscape.events.question_asked).toEqual({ enabled: true, gain: 100 })
    expect(s.soundscape.events.root_pacing).toEqual({ enabled: true, gain: 100 })
  })

  it('persists user edits through setSoundscape', () => {
    const edited = createDefaultSoundscapeSettings()
    edited.masterVolume = 42
    edited.classes.operation.enabled = false
    edited.events.message_send.gain = 12
    edited.chatbox.masterVolume = 55
    edited.focusPolicy = 'unfocused-only-for-notification'
    const s = settingsSlice.reducer(init(), setSoundscape(edited))
    expect(s.soundscape.masterVolume).toBe(42)
    expect(s.soundscape.classes.operation.enabled).toBe(false)
    expect(s.soundscape.events.message_send.gain).toBe(12)
    expect(s.soundscape.chatbox.masterVolume).toBe(55)
    expect(s.soundscape.focusPolicy).toBe('unfocused-only-for-notification')
  })

  it('restores the 100% defaults', () => {
    const edited = createDefaultSoundscapeSettings()
    edited.masterVolume = 1
    const s = settingsSlice.reducer(init(), resetSoundscape())
    expect(s.soundscape).toEqual(createDefaultSoundscapeSettings())
    expect(edited.masterVolume).toBe(1)
  })
})

describe('migration 212 soundscape backfill (V4 wiring)', () => {
  it('missing slice is fully replaced by the 100% defaults', () => {
    const out = backfillSoundscapeSettings(undefined) as any
    expect(out).toEqual(createDefaultSoundscapeSettings())
    expect(out.version).toBe(2)
    expect(out.events.question_asked).toEqual({ enabled: true, gain: 100 })
    expect(out.events.root_pacing).toEqual({ enabled: true, gain: 100 })
  })

  it('adds missing event keys without overwriting user values', () => {
    const raw = {
      version: 1,
      enabled: false,
      masterVolume: 42,
      classes: { operation: { enabled: false, gain: 20 } },
      events: {
        message_send: { enabled: false, gain: 12 },
        turn_complete: { enabled: true, gain: 66 }
      },
      focusPolicy: 'unfocused-only-for-notification',
      chatbox: { enabled: true, masterVolume: 55 }
    }
    const out = backfillSoundscapeSettings(raw) as any
    expect(out.version).toBe(2)
    expect(out.enabled).toBe(false)
    expect(out.masterVolume).toBe(42)
    expect(out.classes.operation).toEqual({ enabled: false, gain: 20 })
    expect(out.events.message_send).toEqual({ enabled: false, gain: 12 })
    expect(out.events.turn_complete).toEqual({ enabled: true, gain: 66 })
    expect(out.events.question_asked).toEqual({ enabled: true, gain: 100 })
    expect(out.events.root_pacing).toEqual({ enabled: true, gain: 100 })
    expect(out.focusPolicy).toBe('unfocused-only-for-notification')
    expect(out.chatbox.masterVolume).toBe(55)
    // Original object is not mutated (new events object is returned).
    expect((raw.events as any).question_asked).toBeUndefined()
  })

  it('fails safe to defaults on a non-object slice', () => {
    expect(backfillSoundscapeSettings('broken')).toEqual(createDefaultSoundscapeSettings())
    expect(backfillSoundscapeSettings(null)).toEqual(createDefaultSoundscapeSettings())
  })
})
