import { existsSync } from 'fs'
import { dirname, join, resolve } from 'path'
import { fileURLToPath } from 'url'
import { describe, expect, it } from 'vitest'

import { ALL_SOUND_IDS, ALL_SOUNDS, CHATBOX_SOUND_IDS, SOUND_CATALOG, soundsOfClass } from '../catalog'
import { INVENTORY_IDS } from '../types'

const V4_DIR = resolve(dirname(fileURLToPath(import.meta.url)), '../../../../../../../modules/模块15_音景资产/assets/audio/v4')

describe('f35 catalog (V4 wiring)', () => {
  it('has exactly 22 unique playable sound IDs', () => {
    expect(ALL_SOUND_IDS).toHaveLength(22)
    expect(new Set(ALL_SOUND_IDS).size).toBe(22)
    expect(Object.keys(SOUND_CATALOG)).toHaveLength(22)
  })

  it('covers the 19 inventory semantics exactly (22 sounds, no orphan)', () => {
    const covered = new Set(ALL_SOUNDS.map((s) => s.inventoryId))
    expect(covered.size).toBe(19)
    expect([...covered].sort()).toEqual([...INVENTORY_IDS].sort())
    expect(covered.has('P-02Q')).toBe(true)
    expect(covered.has('P-12')).toBe(true)
  })

  it('class counts match the W9 approval batches (10/9/3)', () => {
    expect(soundsOfClass('operation')).toHaveLength(10)
    expect(soundsOfClass('notification')).toHaveLength(9)
    expect(soundsOfClass('error')).toHaveLength(3)
  })

  it('chatbox basic feedback is exactly two semantics reusing existing assets', () => {
    expect(CHATBOX_SOUND_IDS).toEqual(['turn_complete', 'turn_failed'])
    for (const id of CHATBOX_SOUND_IDS) {
      expect(SOUND_CATALOG[id].chatbox).toBeTruthy()
    }
    const chatboxSounds = ALL_SOUNDS.filter((s) => s.chatbox)
    expect(chatboxSounds.map((s) => s.id).sort()).toEqual(['turn_complete', 'turn_failed'])
    // V4's two new semantics are eureka-only, never chatbox.
    expect(SOUND_CATALOG.question_asked.chatbox).toBeUndefined()
    expect(SOUND_CATALOG.root_pacing.chatbox).toBeUndefined()
  })

  it('every asset points at the V4 f35 WAV and every sound is labelled', () => {
    for (const sound of ALL_SOUNDS) {
      expect(sound.asset).toMatch(/[\\/]v4[\\/]f35_/)
      expect(sound.asset.endsWith('.wav')).toBe(true)
      expect(sound.label.length).toBeGreaterThan(0)
    }
  })

  it('every catalogued asset file exists on disk under V4', () => {
    for (const sound of ALL_SOUNDS) {
      expect(existsSync(join(V4_DIR, `f35_${sound.id}.wav`)), `missing V4 asset for ${sound.id}`).toBe(true)
    }
  })

  it('root_pacing is catalogued and wired (root_repacing U6 signal)', () => {
    expect(SOUND_CATALOG.root_pacing.inventoryId).toBe('P-12')
    expect(SOUND_CATALOG.root_pacing.className).toBe('notification')
    // Trigger wired in adapters.ts (payload.kind === 'root_pacing'); see root_pacing_wiring evidence.
  })
})
