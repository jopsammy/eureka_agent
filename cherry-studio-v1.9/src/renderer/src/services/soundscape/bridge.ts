/**
 * f35 SoundBridge — the single AudioContext / single play outlet (D2/D5/D7).
 *
 * Runtime uses Web Audio only. Assets are pre-generated WAVs; no pytheory and
 * no new npm audio dependency. All failures degrade silently (fail-safe).
 */
import { ALL_SOUND_IDS, SOUND_CATALOG } from './catalog'
import { isChatboxContext, previewGain, resolveGate } from './gate'
import { SoundPolicy } from './policy'
import { createDefaultSoundscapeSettings, readSoundscapeSettings } from './settings'
import type {
  SoundDecision,
  SoundEventId,
  SoundGateSnapshot,
  SoundLogEntry,
  SoundscapeContext,
  SoundscapeSettings
} from './types'

export const SOUNDLOG_LIMIT = 128
export const MAX_VOICES = 3
const PREEMPT_FADE_S = 0.02

export interface SoundBridgeDeps {
  now?: () => number
  createContext?: () => any
  fetchArrayBuffer?: (url: string) => Promise<ArrayBuffer>
  contextProvider?: () => SoundscapeContext
}

interface ActiveVoice {
  source: any
  gain: any
  priority: number
  startedAt: number
  id: SoundEventId
}

const PRIORITY_RANK: Record<string, number> = { P0: 0, P1: 1, P2: 2, P3: 3 }

export class SoundBridge {
  private readonly now: () => number
  private readonly createContext: () => any
  private readonly fetchArrayBuffer: (url: string) => Promise<ArrayBuffer>
  private readonly policy: SoundPolicy
  private settings: SoundscapeSettings = createDefaultSoundscapeSettings()
  private contextProvider: () => SoundscapeContext
  private ctx: any = null
  private contextFailure = ''
  private buffers = new Map<string, any>()
  private active: ActiveVoice[] = []
  private readonly log: SoundLogEntry[] = []

  constructor(deps?: SoundBridgeDeps) {
    this.now = deps?.now ?? (() => Date.now())
    this.policy = new SoundPolicy({ now: this.now })
    this.createContext =
      deps?.createContext ??
      (() => {
        const ctor = (globalThis as any).AudioContext || (globalThis as any).webkitAudioContext
        if (!ctor) throw new Error('AudioContext unavailable')
        return new ctor()
      })
    this.fetchArrayBuffer =
      deps?.fetchArrayBuffer ??
      (async (url: string) => {
        const res = await fetch(url)
        if (!res.ok) throw new Error(`asset fetch failed: ${res.status}`)
        return res.arrayBuffer()
      })
    this.contextProvider =
      deps?.contextProvider ??
      (() => ({ madokaEnabled: false, phase: 'idle', focused: typeof document === 'undefined' ? true : document.hasFocus() }))
  }

  /** Install-time store wiring; adapters call this on every settings change. */
  syncFromStore(rootState: unknown): void {
    const { settings } = readSoundscapeSettings(rootState)
    this.settings = settings
    this.publishGate()
  }

  setContext(context: SoundscapeContext): void {
    this.contextProvider = () => context
    this.publishGate()
  }

  getSettings(): SoundscapeSettings {
    return this.settings
  }

  getContext(): SoundscapeContext {
    return this.contextProvider()
  }

  getLog(): SoundLogEntry[] {
    return this.log
  }

  getGate(): SoundGateSnapshot {
    const ctx = this.contextProvider()
    const meta = SOUND_CATALOG.decision_required
    const chatbox = isChatboxContext(ctx)
    return {
      enabled: this.settings.enabled,
      masterVolume: this.settings.masterVolume,
      classGain: this.settings.classes[meta.className]?.gain ?? 0,
      eventGain: this.settings.events.decision_required?.gain ?? 0,
      contextState: this.contextFailure ? 'unavailable' : (this.ctx?.state ?? 'idle'),
      focusPolicy: this.settings.focusPolicy,
      madokaEnabled: ctx.madokaEnabled,
      phase: `${ctx.phase}${chatbox ? ':chatbox' : ''}`
    }
  }

  private publishGate(): void {
    const g = globalThis as any
    if (typeof g !== 'undefined') g.__f35_gate = this.getGate()
  }

  private pushLog(entry: SoundLogEntry): void {
    this.log.push(entry)
    while (this.log.length > SOUNDLOG_LIMIT) this.log.shift()
    const g = globalThis as any
    if (g) g.__f35_soundlog = this.log
  }

  private decisionLog(id: SoundEventId, decision: SoundDecision, dedupeKey?: string, preview?: boolean): SoundDecision {
    this.pushLog({
      id,
      inventoryId: SOUND_CATALOG[id].inventoryId,
      dedupeKey,
      at: this.now(),
      decision,
      preview
    })
    this.publishGate()
    return decision
  }

  async play(
    id: SoundEventId,
    opts?: { dedupeKey?: string; preview?: boolean; previewScope?: 'eureka' | 'chatbox'; now?: number }
  ): Promise<SoundDecision> {
    const meta = SOUND_CATALOG[id]
    if (!meta) return this.decisionLog(id, 'error', opts?.dedupeKey, opts?.preview)
    const ctx = this.contextProvider()
    const preview = opts?.preview === true

    if (preview) {
      if (!this.settings.enabled) return this.decisionLog(id, 'suppressed:muted', opts?.dedupeKey, true)
      const gain = previewGain(this.settings, id, opts?.previewScope ?? 'eureka')
      if (gain <= 0) return this.decisionLog(id, 'suppressed:muted', opts?.dedupeKey, true)
      return this.start(id, gain, opts, true)
    }

    const gate = resolveGate(this.settings, id, ctx)
    if (!gate.allowed) return this.decisionLog(id, gate.decision, opts?.dedupeKey)
    const suppression = this.policy.evaluate(id, meta.className, { dedupeKey: opts?.dedupeKey, now: opts?.now })
    if (suppression) return this.decisionLog(id, suppression, opts?.dedupeKey)
    return this.start(id, gate.gain, opts, false)
  }

  private async start(
    id: SoundEventId,
    gain: number,
    opts?: { dedupeKey?: string; now?: number; preview?: boolean },
    preview = false
  ): Promise<SoundDecision> {
    const meta = SOUND_CATALOG[id]
    let ctx = this.ctx
    if (!ctx) {
      if (this.contextFailure) return this.decisionLog(id, 'error', opts?.dedupeKey, preview)
      try {
        ctx = this.createContext()
        this.ctx = ctx
      } catch (error) {
        this.contextFailure = error instanceof Error ? error.message : String(error)
        return this.decisionLog(id, 'error', opts?.dedupeKey, preview)
      }
    }

    let buffer = this.buffers.get(id)
    if (!buffer) {
      try {
        const data = await this.fetchArrayBuffer(meta.asset)
        buffer = await ctx.decodeAudioData(data)
        this.buffers.set(id, buffer)
      } catch {
        return this.decisionLog(id, 'error', opts?.dedupeKey, preview)
      }
    }

    try {
      if (ctx.state === 'suspended' && typeof ctx.resume === 'function') {
        try {
          await ctx.resume()
        } catch {
          // Keep going: some platforms resume on the next gesture.
        }
      }
      if (typeof ctx.createGain !== 'function' || typeof ctx.createBufferSource !== 'function') {
        this.contextFailure = 'AudioContext incomplete'
        return this.decisionLog(id, 'error', opts?.dedupeKey, preview)
      }
      if (ctx.state === 'closed') {
        this.contextFailure = 'AudioContext closed'
        return this.decisionLog(id, 'error', opts?.dedupeKey, preview)
      }

      this.preemptIfNeeded(PRIORITY_RANK[meta.priority] ?? 9)

      const source = ctx.createBufferSource()
      source.buffer = buffer
      const voiceGain = ctx.createGain()
      voiceGain.gain.value = gain
      source.connect(voiceGain)
      voiceGain.connect(ctx.destination)

      const voice: ActiveVoice = {
        source,
        gain: voiceGain,
        priority: PRIORITY_RANK[meta.priority] ?? 9,
        startedAt: this.now(),
        id
      }
      const cleanup = () => {
        this.active = this.active.filter((v) => v !== voice)
      }
      if (typeof source.addEventListener === 'function') source.addEventListener('ended', cleanup)
      else if ('onended' in source) source.onended = cleanup
      this.active.push(voice)
      source.start(0)
      if (!preview) this.policy.record(id, meta.className, { dedupeKey: opts?.dedupeKey, now: opts?.now })
      return this.decisionLog(id, 'played', opts?.dedupeKey, preview)
    } catch {
      return this.decisionLog(id, 'error', opts?.dedupeKey, preview)
    }
  }

  private preemptIfNeeded(rank: number): void {
    if (this.active.length < MAX_VOICES) return
    const victims = this.active.filter((v) => v.priority > rank).sort((a, b) => b.priority - a.priority)
    const victim = victims[0]
    if (!victim) return
    try {
      const ctx = this.ctx
      const now = ctx?.currentTime ?? 0
      victim.gain.gain.setValueAtTime(victim.gain.gain.value, now)
      victim.gain.gain.linearRampToValueAtTime(0, now + PREEMPT_FADE_S)
      victim.source.stop(now + PREEMPT_FADE_S)
    } catch {
      // ignore
    }
    this.active = this.active.filter((v) => v !== victim)
  }

  /** Test hook: drop cached settings/buffers/context state (not used at runtime). */
  resetForTest(): void {
    this.policy.reset()
    this.buffers.clear()
    this.active = []
    this.log.length = 0
    this.ctx = null
    this.contextFailure = ''
    this.settings = createDefaultSoundscapeSettings()
    this.contextProvider = () => ({ madokaEnabled: false, phase: 'idle', focused: true })
  }
}

let singleton: SoundBridge | null = null

export function getSoundBridge(): SoundBridge {
  if (!singleton) singleton = new SoundBridge()
  return singleton
}

export function __resetSoundBridgeForTest(): void {
  singleton = null
}

export { ALL_SOUND_IDS }
