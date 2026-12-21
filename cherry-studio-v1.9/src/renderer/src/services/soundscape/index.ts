/**
 * f35 soundscape public entry (single install point).
 */
import { installSoundscapeAdapters, type StoreLike } from './adapters'
import { getSoundBridge, SoundBridge } from './bridge'
import type { SoundEventId } from './types'

export { SOUND_CATALOG, ALL_SOUNDS, ALL_SOUND_IDS, CHATBOX_SOUND_IDS, soundsOfClass } from './catalog'
export { SoundBridge, getSoundBridge } from './bridge'
export { resolveGate, isChatboxContext, previewGain } from './gate'
export { createDefaultSoundscapeSettings, normalizeSoundscapeSettings, readSoundscapeSettings } from './settings'
export type {
  SoundEventId,
  SoundDecision,
  SoundLogEntry,
  SoundMeta,
  SoundscapeSettings,
  SoundscapeContext,
  SoundGateSnapshot,
  SoundClass,
  SoundLevel
} from './types'

let installed: (() => void) | null = null

/** Idempotent install; called once from the renderer store bootstrap. */
export function installSoundscape(store: StoreLike): () => void {
  if (installed) return installed
  const bridge = getSoundBridge()
  const dispose = installSoundscapeAdapters(store, bridge)
  const wrapper = (): void => {
    dispose()
    installed = null
  }
  installed = wrapper
  return wrapper
}

export function emitSoundEvent(
  id: SoundEventId,
  opts?: { dedupeKey?: string; preview?: boolean; previewScope?: 'eureka' | 'chatbox' }
): ReturnType<SoundBridge['play']> {
  return getSoundBridge().play(id, opts)
}

export function previewSoundscape(id: SoundEventId, scope: 'eureka' | 'chatbox' = 'eureka'): ReturnType<SoundBridge['play']> {
  return getSoundBridge().play(id, { preview: true, previewScope: scope })
}
