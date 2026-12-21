import { describe, expect, it } from 'vitest'

import { ALL_SOUND_IDS } from '../catalog'
import { combineGain, createDefaultSoundscapeSettings, normalizeSoundscapeSettings, readSoundscapeSettings } from '../settings'

describe('f35 settings contract (D2)', () => {
  it('defaults to version 2, 100% and all-on (including the two new IDs)', () => {
    const d = createDefaultSoundscapeSettings()
    expect(d.version).toBe(2)
    expect(d.enabled).toBe(true)
    expect(d.masterVolume).toBe(100)
    expect(d.classes.operation).toEqual({ enabled: true, gain: 100 })
    expect(d.classes.notification).toEqual({ enabled: true, gain: 100 })
    expect(d.classes.error).toEqual({ enabled: true, gain: 100 })
    expect(d.chatbox.enabled).toBe(true)
    expect(d.chatbox.masterVolume).toBe(100)
    expect(d.chatbox.events.turn_complete).toEqual({ enabled: true, gain: 100 })
    expect(d.chatbox.events.error).toEqual({ enabled: true, gain: 100 })
    expect(d.focusPolicy).toBe('always')
    expect(ALL_SOUND_IDS).toHaveLength(22)
    expect(d.events.question_asked).toEqual({ enabled: true, gain: 100 })
    expect(d.events.root_pacing).toEqual({ enabled: true, gain: 100 })
    for (const id of ALL_SOUND_IDS) expect(d.events[id]).toEqual({ enabled: true, gain: 100 })
  })

  it('round-trips defaults through normalize without losing the new IDs', () => {
    const d = createDefaultSoundscapeSettings()
    expect(normalizeSoundscapeSettings(d)).toEqual(d)
  })

  it('normalizes a partial slice without losing defaults', () => {
    const n = normalizeSoundscapeSettings({
      enabled: false,
      masterVolume: 33,
      classes: { operation: { enabled: false, gain: 20 } },
      events: { message_send: { gain: 40 } }
    })
    expect(n.enabled).toBe(false)
    expect(n.masterVolume).toBe(33)
    expect(n.classes.operation).toEqual({ enabled: false, gain: 20 })
    expect(n.classes.notification).toEqual({ enabled: true, gain: 100 })
    expect(n.events.message_send).toEqual({ enabled: true, gain: 40 })
    expect(n.events.turn_complete).toEqual({ enabled: true, gain: 100 })
    expect(n.events.question_asked).toEqual({ enabled: true, gain: 100 })
    expect(n.events.root_pacing).toEqual({ enabled: true, gain: 100 })
    expect(n.chatbox.events.error).toEqual({ enabled: true, gain: 100 })
  })

  it('clamps out-of-range gains', () => {
    const n = normalizeSoundscapeSettings({ masterVolume: 999, events: { message_send: { gain: -3 } } })
    expect(n.masterVolume).toBe(100)
    expect(n.events.message_send.gain).toBe(0)
  })

  it('missing slice is a fail-safe mute; valid slice reads 100%', () => {
    const missing = readSoundscapeSettings({ settings: {} })
    expect(missing.readFailed).toBe(true)
    expect(missing.settings.enabled).toBe(false)
    expect(missing.settings.masterVolume).toBe(100)

    const valid = readSoundscapeSettings({ settings: { soundscape: createDefaultSoundscapeSettings() } })
    expect(valid.readFailed).toBe(false)
    expect(valid.settings.version).toBe(2)
    expect(valid.settings.enabled).toBe(true)
    expect(valid.settings.masterVolume).toBe(100)
    expect(valid.settings.events.question_asked).toEqual({ enabled: true, gain: 100 })
    expect(valid.settings.events.root_pacing).toEqual({ enabled: true, gain: 100 })
  })

  it('combines master 脳 class 脳 event gains', () => {
    expect(combineGain(100, 100, 100)).toBeCloseTo(1)
    expect(combineGain(50, 50, 50)).toBeCloseTo(0.125)
    expect(combineGain(30, 0, 100)).toBe(0)
  })
})

