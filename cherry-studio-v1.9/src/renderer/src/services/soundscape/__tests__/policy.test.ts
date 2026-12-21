import { describe, expect, it } from 'vitest'

import { BurstAggregator, SoundPolicy } from '../policy'

describe('f35 sound policy (D7)', () => {
  it('dedupes the same key inside 2s', () => {
    let now = 1_000
    const p = new SoundPolicy({ now: () => now })
    expect(p.evaluate('decision_required', 'notification', { dedupeKey: 'q:1' })).toBeNull()
    p.record('decision_required', 'notification', { dedupeKey: 'q:1' })
    now += 500
    expect(p.evaluate('decision_required', 'notification', { dedupeKey: 'q:1' })).toBe('suppressed:cooldown')
  })

  it('cooldowns the same sound ID for 800ms', () => {
    let now = 1_000
    const p = new SoundPolicy({ now: () => now })
    p.record('message_send', 'operation')
    now += 500
    expect(p.evaluate('message_send', 'operation')).toBe('suppressed:cooldown')
    now += 400
    expect(p.evaluate('message_send', 'operation')).toBeNull()
  })

  it('applies class cooldown and global gap', () => {
    let now = 1_000
    const p = new SoundPolicy({ now: () => now })
    p.record('message_send', 'operation')
    now += 50
    expect(p.evaluate('ide_drag_start', 'operation')).toBe('suppressed:cooldown')
    now += 2_000
    p.record('turn_complete', 'notification')
    now += 50
    expect(p.evaluate('connection_lost', 'notification')).toBe('suppressed:cooldown')
  })

  it('preview bypasses cooldowns and dedupe', () => {
    const p = new SoundPolicy({ now: () => 1_000 })
    p.record('message_send', 'operation', { dedupeKey: 'k' })
    expect(p.evaluate('message_send', 'operation', { dedupeKey: 'k', preview: true })).toBeNull()
  })

  it('burst aggregator flushes once per window', () => {
    let now = 1_000
    const b = new BurstAggregator(500, { now: () => now })
    expect(b.push('subagent').flush).toBe(true)
    now += 100
    expect(b.push('subagent').flush).toBe(false)
    now += 600
    expect(b.push('subagent').flush).toBe(true)
  })
})
