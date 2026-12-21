import { describe, expect, it } from 'vitest'

import { SoundBridge } from '../bridge'
import { createDefaultSoundscapeSettings } from '../settings'
import type { SoundscapeContext, SoundscapeSettings } from '../types'

class FakeParam {
  value: number
  constructor(value = 1) {
    this.value = value
  }
  setValueAtTime(value: number): void {
    this.value = value
  }
  linearRampToValueAtTime(value: number): void {
    this.value = value
  }
}

class FakeGain {
  gain = new FakeParam()
  connect(): void {}
}

class FakeSource {
  buffer: any = null
  onended: (() => void) | null = null
  started = 0
  stopped = 0
  connect(): void {}
  start(): void {
    this.started += 1
  }
  stop(): void {
    this.stopped += 1
    this.onended?.()
  }
  addEventListener(_type: string, cb: () => void): void {
    this.onended = cb
  }
}

class FakeContext {
  state = 'running'
  currentTime = 0
  destination = {}
  sources: FakeSource[] = []
  createBufferSource(): FakeSource {
    const s = new FakeSource()
    this.sources.push(s)
    return s
  }
  createGain(): FakeGain {
    return new FakeGain()
  }
  async decodeAudioData(): Promise<object> {
    return { duration: 0.2 }
  }
  async resume(): Promise<void> {
    this.state = 'running'
  }
}

const rootWith = (settings: SoundscapeSettings) => ({ settings: { soundscape: settings } })
const ctxOf = (madokaEnabled: boolean, phase = 'idle', focused = true): SoundscapeContext => ({
  madokaEnabled,
  phase,
  focused
})

const makeBridge = (opts?: {
  now?: () => number
  context?: SoundscapeContext
  createContext?: () => any
  fetchArrayBuffer?: () => Promise<ArrayBuffer>
}) => {
  let clock = 1_000
  const fake = new FakeContext()
  const bridge = new SoundBridge({
    now: opts?.now ?? (() => clock),
    createContext: opts?.createContext ?? (() => fake),
    fetchArrayBuffer: opts?.fetchArrayBuffer ?? (async () => new ArrayBuffer(8)),
    contextProvider: () => opts?.context ?? ctxOf(true)
  })
  return { bridge, fake, advance: (ms: number) => (clock += ms) }
}

describe('f35 SoundBridge', () => {
  it('plays through the single outlet and records the decision', async () => {
    const { bridge, fake } = makeBridge()
    bridge.syncFromStore(rootWith(createDefaultSoundscapeSettings()))
    const decision = await bridge.play('message_send')
    expect(decision).toBe('played')
    expect(fake.sources).toHaveLength(1)
    expect(fake.sources[0].started).toBe(1)
    expect(bridge.getLog().at(-1)).toMatchObject({ id: 'message_send', decision: 'played' })
  })

  it('mutes when the master switch is off', async () => {
    const s = createDefaultSoundscapeSettings()
    s.enabled = false
    const { bridge, fake } = makeBridge()
    bridge.syncFromStore(rootWith(s))
    expect(await bridge.play('message_send')).toBe('suppressed:muted')
    expect(fake.sources).toHaveLength(0)
  })

  it('applies dedupe/cooldown unless preview', async () => {
    const { bridge, fake } = makeBridge()
    bridge.syncFromStore(rootWith(createDefaultSoundscapeSettings()))
    expect(await bridge.play('message_send', { dedupeKey: 'send:1' })).toBe('played')
    expect(await bridge.play('message_send', { dedupeKey: 'send:1' })).toBe('suppressed:cooldown')
    expect(await bridge.play('message_send', { dedupeKey: 'send:1', preview: true })).toBe('played')
    expect(fake.sources).toHaveLength(2)
  })

  it('enforces the chatbox layer gate', async () => {
    const { bridge } = makeBridge({ context: ctxOf(false, 'idle') })
    bridge.syncFromStore(rootWith(createDefaultSoundscapeSettings()))
    expect(await bridge.play('decision_required')).toBe('suppressed:layer')
    expect(await bridge.play('turn_complete')).toBe('played')
  })

  it('degrades silently on decode failure', async () => {
    const { bridge } = makeBridge({ fetchArrayBuffer: async () => Promise.reject(new Error('404')) })
    bridge.syncFromStore(rootWith(createDefaultSoundscapeSettings()))
    expect(await bridge.play('message_send')).toBe('error')
    expect(bridge.getLog().at(-1)?.decision).toBe('error')
  })

  it('degrades silently when AudioContext cannot be created', async () => {
    let calls = 0
    const { bridge } = makeBridge({
      createContext: () => {
        calls += 1
        throw new Error('no context')
      }
    })
    bridge.syncFromStore(rootWith(createDefaultSoundscapeSettings()))
    expect(await bridge.play('message_send')).toBe('error')
    expect(await bridge.play('turn_complete')).toBe('error')
    expect(calls).toBe(1)
  })

  it('reads a missing settings slice as fail-safe mute', async () => {
    const { bridge, fake } = makeBridge()
    bridge.syncFromStore({ settings: {} })
    expect(await bridge.play('message_send')).toBe('suppressed:muted')
    expect(fake.sources).toHaveLength(0)
  })
})
