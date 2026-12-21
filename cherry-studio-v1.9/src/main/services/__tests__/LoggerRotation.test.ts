import { spawn } from 'child_process'
import fs from 'fs'
import os from 'os'
import path from 'path'
import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest'
import winston from 'winston'

import { TransportRecoveryGuard } from '../LoggerTransportGuard'
import { buildLogTransportSpecs } from '../loggerTransportSpecs'

// tests/main.setup.ts globally mocks winston / winston-daily-rotate-file /
// node:fs / node:os / node:path for the main project. This suite exercises
// REAL file rotation and self-healing, so it opts back into the real modules
// (per-file vi.unmock overrides setup-level vi.mock — documented vitest
// behavior; both specifier spellings listed for resolution safety).
vi.unmock('winston')
vi.unmock('winston-daily-rotate-file')
vi.unmock('node:fs')
vi.unmock('fs')
vi.unmock('node:os')
vi.unmock('os')
vi.unmock('node:path')
vi.unmock('path')

/**
 * E32 / OB-17 permanent regression asset — winston rotating-file transports.
 *
 * RED side (pre-fix, archived): evidence/T9N/e32/red_ws_{a,b}/result_*.json
 *   - scenarioA legacy naming: rotation produced `app.YYYY-MM-DD.log.N` (FAIL)
 *   - scenarioB lock injection: uncaught EBUSY + writes silently dropped forever (FAIL)
 *
 * GREEN side (this suite): consumes the REAL production modules
 * (buildLogTransportSpecs + TransportRecoveryGuard) — no mirror mocks.
 */

const MAX_BYTES = 10 * 1024 * 1024 // '10m', mirrors spec factory
const PREFILL = MAX_BYTES - 60 // cross the threshold with two ≥100-byte lines

function localDate() {
  const d = new Date()
  const p = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`
}

function bigLine(tag: string) {
  return { level: 'info', message: `${tag} ${'x'.repeat(120)}`, marker: tag }
}

function fileContains(dir: string, substr: string): { found: boolean; where: string | null } {
  for (const f of fs.readdirSync(dir)) {
    if (f.startsWith('.')) continue
    try {
      if (fs.readFileSync(path.join(dir, f), 'utf8').includes(substr)) {
        return { found: true, where: f }
      }
    } catch {
      // externally locked file — treat as not-containing (assertion runs after release anyway)
    }
  }
  return { found: false, where: null }
}

function sleep(ms: number) {
  return new Promise<void>((r) => setTimeout(r, ms))
}

/** Windows exclusive handle (FileShare.None) — deterministic fault injection. */
function holdLock(file: string): Promise<{ release: () => void }> {
  const escaped = file.replace(/\\/g, '\\\\').replace(/'/g, "''")
  const script = `$p = '${escaped}'\n$fs = [System.IO.File]::Open($p, 'OpenOrCreate', 'Write', 'None')\nWrite-Output 'LOCKED'\ntry { Start-Sleep -Seconds 300 } finally { $fs.Close() }`
  const ps = spawn('powershell.exe', ['-NoProfile', '-Command', script], {
    stdio: ['ignore', 'pipe', 'pipe'],
    // F21 R9-6（T4）：无窗旗标——测试从无控制台宿拉起时 powershell 会创建可见窗口
    windowsHide: true
  })
  return new Promise((resolve, reject) => {
    let out = ''
    ps.stdout?.on('data', (d) => {
      out += d.toString()
      if (out.includes('LOCKED')) resolve({ release: () => ps.kill() })
    })
    ps.on('error', reject)
    setTimeout(() => reject(new Error('lock holder did not signal LOCKED in 20s; out=' + out)), 20_000)
  })
}

function buildGuardedLogger(dir: string) {
  const logger = winston.createLogger({
    level: 'silly',
    format: winston.format.combine(winston.format.timestamp({ format: 'YYYY-MM-DD HH:mm:ss' }), winston.format.json()),
    exitOnError: false,
    transports: []
  })
  const specs = buildLogTransportSpecs(dir)
  const guard = new TransportRecoveryGuard(logger, specs)
  guard.attachAll()
  return { logger, guard, dispose: () => guard.dispose() }
}

const tmpRoot = fs.mkdtempSync(path.join(os.tmpdir(), 'e32-rotation-'))
const workspaces: string[] = []
const uncaughtSeen: Error[] = []

beforeAll(() => {
  process.on('uncaughtException', recordUncaught)
})
afterAll(() => {
  process.off('uncaughtException', recordUncaught)
  for (const ws of workspaces) {
    try {
      fs.rmSync(ws, { recursive: true, force: true })
    } catch {
      // best effort cleanup
    }
  }
})
function recordUncaught(e: Error) {
  uncaughtSeen.push(e)
}

function workspace(name: string) {
  const dir = path.join(tmpRoot, name)
  fs.mkdirSync(dir, { recursive: true })
  workspaces.push(tmpRoot)
  return dir
}

describe('E32/OB-17 rotating-file transports', () => {
  it(
    'rotation crosses the maxSize threshold, uses canonical app.YYYY-MM-DD.N.log naming and keeps persisting new lines',
    { timeout: 20_000 },
    async () => {
      const dir = workspace('canonical-naming')
      const date = localDate()
      fs.writeFileSync(path.join(dir, `app.${date}.log`), Buffer.alloc(PREFILL, 0x61))

      const { logger, dispose } = buildGuardedLogger(dir)
      logger.info(bigLine('E32_A_LINE_1'))
      logger.info(bigLine('E32_A_LINE_2'))
      // settle window: rotation + flush observed at <1s (RED harness) ×3 safety = 3s
      await sleep(3_000)
      dispose()

      const files = fs.readdirSync(dir).filter((f) => !f.startsWith('.'))
      const rotated = files.filter((f) => f !== `app.${date}.log` && f.startsWith('app.'))
      expect(rotated.length, `rotated files: ${files.join(',')}`).toBeGreaterThan(0)
      for (const f of rotated) {
        expect(f).toMatch(/^app\.\d{4}-\d{2}-\d{2}\.\d+\.log$/)
      }
      const marker = fileContains(dir, 'E32_A_LINE_')
      expect(marker.found, `marker persisted in ${marker.where}`).toBe(true)
      expect(marker.where).toMatch(/^app\.\d{4}-\d{2}-\d{2}\.\d+\.log$/)
    }
  )

  it(
    'self-heals after rotation-target lock injection: no uncaught crash, and file face resumes writing once the fault clears',
    // Window calibration: guard backoff ladder starts at 2s; lock is released
    // right after the first failed write, so worst case one backoff hop (≤4s)
    // + rebuild open (<1s) + flush (<1s); 15s = 4s × 1.5 safety + 3s flush margin.
    { timeout: 40_000 },
    async () => {
      const dir = workspace('stuckwrite-selfheal')
      const date = localDate()
      fs.writeFileSync(path.join(dir, `app.${date}.log`), Buffer.alloc(PREFILL, 0x61))

      // Deterministic injection: the next rotation target under canonical naming.
      const lock = await holdLock(path.join(dir, `app.${date}.1.log`))

      const uncaughtBefore = uncaughtSeen.length
      const { logger, guard, dispose } = buildGuardedLogger(dir)
      logger.info(bigLine('E32_B_P1')) // crosses threshold -> open locked target -> EBUSY
      logger.info(bigLine('E32_B_P1B'))
      await sleep(1_500)
      expect(guard.recoveryEvents.length, 'guard must have caught the rotation/open error').toBeGreaterThan(0)

      lock.release() // fault cleared
      await sleep(500)

      logger.info(bigLine('E32_B_P2'))
      logger.info(bigLine('E32_B_P3'))

      // Assertion window (calibration in the comment above)
      let persistedWhere: string | null = null
      const deadline = Date.now() + 15_000
      while (Date.now() < deadline) {
        await sleep(250)
        const hit = fileContains(dir, 'E32_B_P3')
        if (hit.found) {
          persistedWhere = hit.where
          break
        }
      }
      dispose()

      expect(persistedWhere, 'post-recovery writes must reach the file face').not.toBeNull()
      expect(persistedWhere).toMatch(/^app\.\d{4}-\d{2}-\d{2}(\.\d+)?\.log$/)
      expect(guard.rebuildCount, 'guard must have rebuilt the broken transport').toBeGreaterThan(0)
      expect(uncaughtSeen.length, 'no uncaught exception may escape the guarded transports').toBe(uncaughtBefore)
    }
  )

  it('spec factory pins the E32 naming contract (extension before-index, no legacy .log tail)', () => {
    const specs = buildLogTransportSpecs(path.join(os.tmpdir(), 'whatever'))
    expect(specs.map((s) => s.label)).toEqual(['app', 'app-error'])
    for (const spec of specs) {
      expect(spec.options.extension).toBe('.log')
      expect(spec.options.filename).not.toMatch(/\.log$/)
      expect(spec.options.filename).toContain('%DATE%')
      expect(spec.options.maxSize).toBe('10m')
    }
    expect(specs[0].options.maxFiles).toBe(20)
    expect(specs[1].options.maxFiles).toBe(30)
    expect(specs[1].options.level).toBe('warn')
  })
})
