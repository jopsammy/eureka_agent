import type winston from 'winston'
import DailyRotateFile from 'winston-daily-rotate-file'

import type { RotatingFileTransportSpec } from './loggerTransportSpecs'

/**
 * TransportRecoveryGuard — self-healing wrapper for winston-daily-rotate-file
 * transports (E32 / OB-17 stuck-write fix).
 *
 * Why this exists (RED-B evidence, evidence/T9N/e32/red_ws_b):
 * file-stream-rotator@0.6.1 opens rotation targets with
 * `fs.createWriteStream(target, { flags: 'a' })` and has NO error handling —
 * when the target cannot be opened (Windows EBUSY/EPERM while an external
 * handle holds the file, e.g. antivirus/backup/log tools) the error surfaces
 * ONLY on the transport's `logStream` proxy emitter:
 *   - with no listener  -> uncaughtException (would take down the whole main process)
 *   - with a swallowing global handler -> every subsequent write is silently
 *     dropped FOREVER (console face alive, file face dead — the OB-17 shape)
 * The transport instance itself never emits 'error' for this path, and winston
 * re-routes nothing. Upstream is not fixable from the config face, so this
 * guard is the encapsulation layer:
 *   1. wire 'error' on BOTH the transport and its logStream,
 *   2. on error, replace the broken transport with a fresh instance after a
 *      backoff (2s/4s/8s/16s, capped at 30s, unbounded retries), so once the
 *      external fault clears, file logging resumes (self-heal branch).
 */
export class TransportRecoveryGuard {
  /** Backoff schedule: 2s→4s→8s→16s, then constant 30s cap; unbounded retries. */
  private static readonly RECOVERY_BACKOFF_MS = [2_000, 4_000, 8_000, 16_000]
  private static readonly RECOVERY_BACKOFF_CAP_MS = 30_000

  private readonly logger: winston.Logger
  private readonly specs: readonly RotatingFileTransportSpec[]
  private readonly timers = new Map<string, NodeJS.Timeout>()
  private readonly attempts = new Map<string, number>()
  private readonly recovering = new Map<string, boolean>()
  private readonly live = new Map<string, winston.transport>()
  private disposed = false

  /** Observable recovery ledger (assertion surface for the regression test). */
  readonly recoveryEvents: Array<{ label: string; atMs: number; code?: string; message: string; attempt: number; backoffMs: number }> = []

  constructor(logger: winston.Logger, specs: readonly RotatingFileTransportSpec[]) {
    this.logger = logger
    this.specs = specs
  }

  /** Create and register all guarded transports on the logger. */
  attachAll(): winston.transport[] {
    return this.specs.map((spec) => {
      const transport = this.createTransport(spec)
      this.logger.add(transport)
      return transport
    })
  }

  /** Stop all recovery timers and close live transports (used on app shutdown). */
  dispose(): void {
    this.disposed = true
    for (const timer of this.timers.values()) {
      clearTimeout(timer)
    }
    this.timers.clear()
    for (const transport of this.live.values()) {
      try {
        transport.close?.()
      } catch {
        // closing a broken transport may itself throw; shutdown must not
      }
    }
    this.live.clear()
  }

  /** Number of live replacement transports created so far (test surface). */
  get rebuildCount(): number {
    return this.recoveryEvents.filter((e) => e.message === 'rebuilt').length
  }

  private createTransport(spec: RotatingFileTransportSpec): winston.transport {
    const transport = new DailyRotateFile(spec.options)
    this.wireErrorHandling(spec, transport)
    this.live.set(spec.label, transport)
    return transport
  }

  private wireErrorHandling(spec: RotatingFileTransportSpec, transport: winston.transport): void {
    const onError = (err: Error & { code?: string }) => this.onTransportError(spec, err)
    transport.on('error', onError)
    // Critical wiring: rotation/open errors surface ONLY on logStream (the
    // EventEmitter proxy inside file-stream-rotator); the transport instance
    // never sees them (RED-B events=[] proof). Without this listener the
    // process dies with uncaughtException.
    const stream = (transport as DailyRotateFile).logStream
    stream?.on?.('error', onError)
  }

  private onTransportError(spec: RotatingFileTransportSpec, err: Error & { code?: string }): void {
    if (this.disposed) return
    const attempt = this.attempts.get(spec.label) ?? 0
    this.attempts.set(spec.label, attempt + 1)
    const backoffMs =
      attempt < TransportRecoveryGuard.RECOVERY_BACKOFF_MS.length
        ? TransportRecoveryGuard.RECOVERY_BACKOFF_MS[attempt]
        : TransportRecoveryGuard.RECOVERY_BACKOFF_CAP_MS
    console.error(
      `[LoggerTransportGuard] file transport '${spec.label}' failed (${err?.code ?? ''} ${err?.message ?? err}); ` +
        `scheduling recovery in ${backoffMs}ms (attempt ${attempt + 1})`
    )
    this.recoveryEvents.push({
      label: spec.label,
      atMs: Date.now(),
      code: err?.code,
      message: err?.message ?? String(err),
      attempt: attempt + 1,
      backoffMs
    })
    if (this.recovering.get(spec.label)) return // one recovery in flight per transport
    this.recovering.set(spec.label, true)
    const timer = setTimeout(() => this.recover(spec), backoffMs)
    timer.unref?.()
    this.timers.set(spec.label, timer)
  }

  private recover(spec: RotatingFileTransportSpec): void {
    this.recovering.set(spec.label, false)
    this.timers.delete(spec.label)
    if (this.disposed) return
    try {
      const broken = this.live.get(spec.label)
      if (broken) {
        this.logger.remove(broken)
        try {
          broken.close?.()
        } catch {
          // the broken transport is being discarded anyway
        }
      }
      const fresh = this.createTransport(spec)
      this.logger.add(fresh)
      this.attempts.set(spec.label, 0) // healthy again — reset backoff ladder
      console.warn(`[LoggerTransportGuard] file transport '${spec.label}' rebuilt`)
      this.recoveryEvents.push({ label: spec.label, atMs: Date.now(), message: 'rebuilt', attempt: 0, backoffMs: 0 })
    } catch (e) {
      console.error(`[LoggerTransportGuard] recovery failed for '${spec.label}': ${e}; retrying with next backoff`)
      this.onTransportError(spec, e as Error & { code?: string })
    }
  }
}
