/**
 * f35 settings contract helpers (D2).
 *
 * Defaults are 100% / all-on. Reading a malformed/missing slice is a
 * fail-safe mute (enabled=false) and never writes bad data back.
 */
import { ALL_SOUND_IDS } from './catalog'
import type {
  ChatboxSoundSemantic,
  SoundClass,
  SoundLevel,
  SoundscapeFocusPolicy,
  SoundscapeSettings
} from './types'

export const SOUNDSCAPE_VERSION = 2 as const

const CLASSES: SoundClass[] = ['operation', 'notification', 'error']
const CHATBOX_SEMANTICS: ChatboxSoundSemantic[] = ['turn_complete', 'error']

const level100 = (): SoundLevel => ({ enabled: true, gain: 100 })

export function createDefaultSoundscapeSettings(): SoundscapeSettings {
  const events = {} as SoundscapeSettings['events']
  for (const id of ALL_SOUND_IDS) events[id] = level100()
  return {
    version: SOUNDSCAPE_VERSION,
    enabled: true,
    masterVolume: 100,
    classes: {
      operation: level100(),
      notification: level100(),
      error: level100()
    },
    events,
    focusPolicy: 'always',
    chatbox: {
      enabled: true,
      masterVolume: 100,
      events: {
        turn_complete: level100(),
        error: level100()
      }
    }
  }
}

const clampGain = (value: unknown, fallback: number): number => {
  const n = typeof value === 'number' && Number.isFinite(value) ? value : fallback
  return Math.min(100, Math.max(0, n))
}

const normalizeLevel = (raw: unknown, fallback: SoundLevel): SoundLevel => {
  if (!raw || typeof raw !== 'object') return { ...fallback }
  const rec = raw as Partial<SoundLevel>
  return {
    enabled: typeof rec.enabled === 'boolean' ? rec.enabled : fallback.enabled,
    gain: clampGain(rec.gain, fallback.gain)
  }
}

export function normalizeSoundscapeSettings(raw: unknown): SoundscapeSettings {
  const defaults = createDefaultSoundscapeSettings()
  if (!raw || typeof raw !== 'object') return defaults
  const rec = raw as Partial<SoundscapeSettings>
  const classes = {} as SoundscapeSettings['classes']
  for (const cls of CLASSES) {
    classes[cls] = normalizeLevel(rec.classes?.[cls], defaults.classes[cls])
  }
  const events = {} as SoundscapeSettings['events']
  for (const id of ALL_SOUND_IDS) {
    events[id] = normalizeLevel(rec.events?.[id], defaults.events[id])
  }
  const focusPolicy: SoundscapeFocusPolicy =
    rec.focusPolicy === 'unfocused-only-for-notification' ? 'unfocused-only-for-notification' : 'always'
  return {
    version: SOUNDSCAPE_VERSION,
    enabled: typeof rec.enabled === 'boolean' ? rec.enabled : defaults.enabled,
    masterVolume: clampGain(rec.masterVolume, defaults.masterVolume),
    classes,
    events,
    focusPolicy,
    chatbox: {
      enabled: typeof rec.chatbox?.enabled === 'boolean' ? rec.chatbox.enabled : defaults.chatbox.enabled,
      masterVolume: clampGain(rec.chatbox?.masterVolume, defaults.chatbox.masterVolume),
      events: {
        turn_complete: normalizeLevel(rec.chatbox?.events?.turn_complete, defaults.chatbox.events.turn_complete),
        error: normalizeLevel(rec.chatbox?.events?.error, defaults.chatbox.events.error)
      }
    }
  }
}

/**
 * f35 V4 wiring — settings backfill for migration '212'.
 *
 * Adds missing event keys (notably question_asked / root_pacing) to an existing
 * slice at the 100% default without touching any user value; a missing/non-object
 * slice is replaced by the full defaults. Pure function so it can be unit-tested
 * without loading the heavy store migration graph.
 */
export function backfillSoundscapeSettings(raw: unknown): unknown {
  const defaults = createDefaultSoundscapeSettings()
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return defaults

  const slice = raw as Record<string, unknown>
  const currentEvents = slice.events
  const events: Record<string, unknown> =
    currentEvents && typeof currentEvents === 'object' && !Array.isArray(currentEvents)
      ? { ...(currentEvents as Record<string, unknown>) }
      : {}

  for (const id of Object.keys(defaults.events)) {
    const value = events[id]
    if (value === undefined || value === null) {
      events[id] = { ...defaults.events[id as keyof typeof defaults.events] }
    }
  }

  return { ...slice, events, version: SOUNDSCAPE_VERSION }
}

/**
 * Reads the slice from Redux state without trusting its shape.
 * `readFailed` is true when the slice is absent or not an object; callers
 * must then mute in memory while leaving persistence untouched.
 */
export function readSoundscapeSettings(rootState: unknown): {
  settings: SoundscapeSettings
  readFailed: boolean
} {
  const raw = (rootState as { settings?: { soundscape?: unknown } } | null | undefined)?.settings?.soundscape
  if (!raw || typeof raw !== 'object') {
    return { settings: { ...createDefaultSoundscapeSettings(), enabled: false }, readFailed: true }
  }
  return { settings: normalizeSoundscapeSettings(raw), readFailed: false }
}

/** master × class × event gain (0..1). Callers pass the effective level group. */
export function combineGain(...gains: number[]): number {
  let out = 1
  for (const g of gains) out *= Math.min(100, Math.max(0, g)) / 100
  return out
}

export { CHATBOX_SEMANTICS, CLASSES }
