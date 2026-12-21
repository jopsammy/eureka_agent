/**
 * f35 anti-annoyance policy (D7): dedupe, cooldown, global spacing.
 *
 * Pure logic with an injectable clock so unit tests are deterministic.
 */
import type { SoundClass } from './types'

export const DEDUPE_WINDOW_MS = 2_000
export const SAME_ID_COOLDOWN_MS = 800
export const GLOBAL_MIN_GAP_MS = 100
export const CLASS_COOLDOWN_MS: Record<SoundClass, number> = {
  operation: 120,
  notification: 300,
  error: 1_500
}
const DEDUPE_CAPACITY = 256

export interface PolicyOptions {
  dedupeKey?: string
  now?: number
  preview?: boolean
}

export class SoundPolicy {
  private readonly now: () => number
  private lastById = new Map<string, number>()
  private lastByClass = new Map<SoundClass, number>()
  private lastAny = Number.NEGATIVE_INFINITY
  private dedupe = new Map<string, number>()

  constructor(opts?: { now?: () => number }) {
    this.now = opts?.now ?? (() => Date.now())
  }

  /** Returns null when allowed, otherwise the suppression decision. */
  evaluate(id: string, className: SoundClass, opts?: PolicyOptions): 'suppressed:cooldown' | null {
    if (opts?.preview) return null
    const now = opts?.now ?? this.now()
    const key = opts?.dedupeKey
    if (key) {
      const seen = this.dedupe.get(key)
      if (seen !== undefined && now - seen < DEDUPE_WINDOW_MS) return 'suppressed:cooldown'
    }
    const lastId = this.lastById.get(id)
    if (lastId !== undefined && now - lastId < SAME_ID_COOLDOWN_MS) return 'suppressed:cooldown'
    const lastClass = this.lastByClass.get(className)
    if (lastClass !== undefined && now - lastClass < CLASS_COOLDOWN_MS[className]) {
      return 'suppressed:cooldown'
    }
    if (now - this.lastAny < GLOBAL_MIN_GAP_MS) return 'suppressed:cooldown'
    return null
  }

  /** Record an actually played (or intentionally accepted) event. */
  record(id: string, className: SoundClass, opts?: PolicyOptions): void {
    const now = opts?.now ?? this.now()
    this.lastById.set(id, now)
    this.lastByClass.set(className, now)
    this.lastAny = now
    const key = opts?.dedupeKey
    if (key) this.touchDedupe(key, now)
  }

  private touchDedupe(key: string, now: number): void {
    this.dedupe.delete(key)
    this.dedupe.set(key, now)
    while (this.dedupe.size > DEDUPE_CAPACITY) {
      const oldest = this.dedupe.keys().next().value
      if (oldest === undefined) break
      this.dedupe.delete(oldest)
    }
  }

  reset(): void {
    this.lastById.clear()
    this.lastByClass.clear()
    this.lastAny = Number.NEGATIVE_INFINITY
    this.dedupe.clear()
  }
}

/** Burst aggregation helper (P-06 / P-05 / P-08). */
export class BurstAggregator {
  private readonly windowMs: number
  private readonly now: () => number
  private pending = new Map<string, number[]>()

  constructor(windowMs: number, opts?: { now?: () => number }) {
    this.windowMs = windowMs
    this.now = opts?.now ?? (() => Date.now())
  }

  /**
   * Push an occurrence. Returns a flush token only for the first occurrence
   * inside the window; the caller emits when the token is non-null.
   */
  push(key: string): { flush: boolean; dedupeKey: string } {
    const now = this.now()
    const arr = this.pending.get(key) ?? []
    const fresh = arr.filter((t) => now - t < this.windowMs)
    fresh.push(now)
    this.pending.set(key, fresh)
    return { flush: fresh.length === 1, dedupeKey: `${key}:${Math.floor(now / this.windowMs)}` }
  }

  reset(): void {
    this.pending.clear()
  }
}
