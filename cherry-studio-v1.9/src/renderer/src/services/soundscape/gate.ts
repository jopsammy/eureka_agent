/**
 * f35 gate resolution (D2 + D5).
 *
 * Priority layers: master > class > event. Chatbox mode uses only the two
 * basic-feedback semantics; every other eureka ID is suppressed:layer.
 */
import { CHATBOX_SOUND_IDS, SOUND_CATALOG } from './catalog'
import type { SoundDecision, SoundEventId, SoundscapeContext, SoundscapeSettings } from './types'

export interface GateResult {
  allowed: boolean
  decision: SoundDecision
  gain: number
  chatbox: boolean
}

export function isChatboxContext(ctx: SoundscapeContext): boolean {
  return !ctx.madokaEnabled && ctx.phase === 'idle'
}

const normalized = (gain: number): number => Math.min(100, Math.max(0, gain)) / 100

/**
 * Resolve whether `id` may play and at which linear gain.
 * `preview` bypasses the layer gate (chatbox / focus), but still obeys
 * master/class/event gains so the user hears the real level.
 */
export function resolveGate(
  settings: SoundscapeSettings,
  id: SoundEventId,
  ctx: SoundscapeContext,
  opts?: { preview?: boolean }
): GateResult {
  const meta = SOUND_CATALOG[id]
  const chatbox = isChatboxContext(ctx)

  if (!settings.enabled) {
    return { allowed: false, decision: 'suppressed:muted', gain: 0, chatbox }
  }

  if (chatbox && !opts?.preview) {
    if (!meta.chatbox || !CHATBOX_SOUND_IDS.includes(id)) {
      return { allowed: false, decision: 'suppressed:layer', gain: 0, chatbox }
    }
    if (!settings.chatbox.enabled) {
      return { allowed: false, decision: 'suppressed:muted', gain: 0, chatbox }
    }
    const eventLevel = settings.chatbox.events[meta.chatbox]
    if (!eventLevel.enabled) {
      return { allowed: false, decision: 'suppressed:muted', gain: 0, chatbox }
    }
    const gain = normalized(settings.masterVolume) * normalized(settings.chatbox.masterVolume) * normalized(eventLevel.gain)
    return gain > 0
      ? { allowed: true, decision: 'played', gain, chatbox }
      : { allowed: false, decision: 'suppressed:muted', gain: 0, chatbox }
  }

  const classLevel = settings.classes[meta.className]
  if (!classLevel.enabled) {
    return { allowed: false, decision: 'suppressed:muted', gain: 0, chatbox }
  }
  const eventLevel = settings.events[id]
  if (!eventLevel.enabled) {
    return { allowed: false, decision: 'suppressed:muted', gain: 0, chatbox }
  }

  if (
    !opts?.preview &&
    !ctx.focused &&
    settings.focusPolicy === 'unfocused-only-for-notification' &&
    meta.className !== 'notification'
  ) {
    return { allowed: false, decision: 'suppressed:focus', gain: 0, chatbox }
  }

  const gain = normalized(settings.masterVolume) * normalized(classLevel.gain) * normalized(eventLevel.gain)
  return gain > 0
    ? { allowed: true, decision: 'played', gain, chatbox }
    : { allowed: false, decision: 'suppressed:muted', gain: 0, chatbox }
}

/** Gate values for preview / debugging, without the chatbox/layer decision. */
export function previewGain(settings: SoundscapeSettings, id: SoundEventId, scope: 'eureka' | 'chatbox'): number {
  const meta = SOUND_CATALOG[id]
  if (!settings.enabled) return 0
  if (scope === 'chatbox' && meta.chatbox) {
    const level = settings.chatbox.events[meta.chatbox]
    if (!settings.chatbox.enabled || !level.enabled) return 0
    return (
      (Math.min(100, Math.max(0, settings.masterVolume)) / 100) *
      (Math.min(100, Math.max(0, settings.chatbox.masterVolume)) / 100) *
      (Math.min(100, Math.max(0, level.gain)) / 100)
    )
  }
  const cls = settings.classes[meta.className]
  if (!cls.enabled || !settings.events[id].enabled) return 0
  return (
    (Math.min(100, Math.max(0, settings.masterVolume)) / 100) *
    (Math.min(100, Math.max(0, cls.gain)) / 100) *
    (Math.min(100, Math.max(0, settings.events[id].gain)) / 100)
  )
}
