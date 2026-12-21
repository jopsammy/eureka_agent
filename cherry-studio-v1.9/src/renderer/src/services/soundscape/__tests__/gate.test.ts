import { describe, expect, it } from 'vitest'

import { SOUND_CATALOG } from '../catalog'
import { isChatboxContext, previewGain, resolveGate } from '../gate'
import { createDefaultSoundscapeSettings } from '../settings'

const eureka = { madokaEnabled: true, phase: 'idle', focused: true }
const chatbox = { madokaEnabled: false, phase: 'idle', focused: true }

describe('f35 gate (D2/D5)', () => {
  it('all-on eureka allows a normal sound at full gain', () => {
    const g = resolveGate(createDefaultSoundscapeSettings(), 'message_send', eureka)
    expect(g.allowed).toBe(true)
    expect(g.decision).toBe('played')
    expect(g.gain).toBeCloseTo(1)
    expect(g.chatbox).toBe(false)
  })

  it('master / class / event switches are three layers', () => {
    const masterOff = { ...createDefaultSoundscapeSettings(), enabled: false }
    expect(resolveGate(masterOff, 'message_send', eureka).decision).toBe('suppressed:muted')

    const classOff = createDefaultSoundscapeSettings()
    classOff.classes.operation.enabled = false
    expect(resolveGate(classOff, 'message_send', eureka).decision).toBe('suppressed:muted')

    const eventOff = createDefaultSoundscapeSettings()
    eventOff.events.message_send.enabled = false
    expect(resolveGate(eventOff, 'message_send', eureka).decision).toBe('suppressed:muted')
  })

  it('chatbox only allows the two basic feedback semantics', () => {
    const s = createDefaultSoundscapeSettings()
    expect(isChatboxContext(chatbox)).toBe(true)
    expect(resolveGate(s, 'turn_complete', chatbox).allowed).toBe(true)
    expect(resolveGate(s, 'turn_failed', chatbox).allowed).toBe(true)
    expect(resolveGate(s, 'decision_required', chatbox).decision).toBe('suppressed:layer')
    expect(resolveGate(s, 'tool_failed', chatbox).decision).toBe('suppressed:layer')
  })

  it('new notification semantics play in eureka and are layer-suppressed in chatbox', () => {
    const s = createDefaultSoundscapeSettings()
    for (const id of ['question_asked', 'root_pacing'] as const) {
      expect(SOUND_CATALOG[id].className).toBe('notification')
      const g = resolveGate(s, id, eureka)
      expect(g.allowed).toBe(true)
      expect(g.decision).toBe('played')
      expect(g.chatbox).toBe(false)
      expect(resolveGate(s, id, chatbox).decision).toBe('suppressed:layer')
    }
  })

  it('chatbox respects its own switch and master volume', () => {
    const s = createDefaultSoundscapeSettings()
    s.chatbox.enabled = false
    expect(resolveGate(s, 'turn_complete', chatbox).decision).toBe('suppressed:muted')
    s.chatbox.enabled = true
    s.chatbox.masterVolume = 50
    s.chatbox.events.turn_complete.gain = 50
    expect(resolveGate(s, 'turn_complete', chatbox).gain).toBeCloseTo(0.25)
  })

  it('focus policy suppresses operation sounds only when unfocused', () => {
    const s = createDefaultSoundscapeSettings()
    s.focusPolicy = 'unfocused-only-for-notification'
    const unfocused = { ...eureka, focused: false }
    expect(resolveGate(s, 'message_send', unfocused).decision).toBe('suppressed:focus')
    expect(resolveGate(s, 'turn_complete', unfocused).allowed).toBe(true)
  })

  it('preview bypasses layer/focus but obeys master/class/event gains', () => {
    const s = createDefaultSoundscapeSettings()
    s.masterVolume = 50
    const g = resolveGate(s, 'decision_required', chatbox, { preview: true })
    expect(g.allowed).toBe(true)
    expect(g.gain).toBeCloseTo(0.5)
    s.enabled = false
    expect(resolveGate(s, 'decision_required', chatbox, { preview: true }).decision).toBe('suppressed:muted')
    expect(previewGain(s, 'turn_complete', 'chatbox')).toBe(0)
  })
})
