import path from 'path'

import type DailyRotateFile from 'winston-daily-rotate-file'

/**
 * Rotating file transport specs for the main-process logger (E32 / OB-17).
 *
 * Single source of truth shared by LoggerService (production) and
 * LoggerRotation.test.ts (permanent regression asset) — tests consume this
 * factory instead of hand-copying the options (no mirror mocks).
 */
export interface RotatingFileTransportSpec {
  label: 'app' | 'app-error'
  options: DailyRotateFile.DailyRotateFileTransportOptions
}

/**
 * Build the two rotating-file transport specs.
 *
 * E32 naming contract: `filename` carries NO trailing extension and
 * `extension: '.log'` is set explicitly. file-stream-rotator appends the
 * rotation index BEFORE the extension, producing:
 *   active file:  app.2026-09-30.log        (unchanged)
 *   rotated file: app.2026-09-30.1.log      (canonical, index before ext)
 * instead of the legacy non-canonical `app.2026-09-30.log.1`.
 */
export function buildLogTransportSpecs(logsDir: string): RotatingFileTransportSpec[] {
  return [
    {
      label: 'app',
      options: {
        filename: path.join(logsDir, 'app.%DATE%'),
        datePattern: 'YYYY-MM-DD',
        maxSize: '10m',
        maxFiles: 20,
        extension: '.log'
      }
    },
    {
      label: 'app-error',
      options: {
        level: 'warn',
        filename: path.join(logsDir, 'app-error.%DATE%'),
        datePattern: 'YYYY-MM-DD',
        maxSize: '10m',
        maxFiles: 30,
        extension: '.log'
      }
    }
  ]
}
