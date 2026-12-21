/**
 * wave-4B red-team - R2 cross-layer error text must not be invented (independent
 * adversarial cases; red-first / falsifiable).
 *
 * Target: src/main/services/agents/services/kernelCredentialErrors.ts
 *   - mapKernelTerminalFailure(code): known -> concrete; valid-unknown -> generic+code;
 *     blank/non-string -> null
 *   - describeKernelTerminalFailure(code): always returns text; a coded failure must
 *     never be reported as "check API Key"
 *
 * Extra adversarial angle beyond wave-1 happy-path:
 *   - model_http_500 non-null and NEVER contains "API Key";
 *   - describe(undefined/null/'') -> MISSING_...;
 *   - describe('TX_WEIRD') -> contains original code;
 *   - random valid codes (model_* / TX_*) never throw, never null;
 *   - RED-first: a legacy mapper (credential_missing only, else null) returns null for
 *     model_http_500 -> proves the "non-null" assertion is falsifiable.
 */
import { describe, expect, it } from 'vitest'

import {
  MISSING_KERNEL_ERROR_CODE_MESSAGE,
  describeKernelTerminalFailure,
  mapKernelTerminalFailure
} from '../kernelCredentialErrors'

describe('wave-4B R2 - mapKernelTerminalFailure adversarial', () => {
  it('model_http_500: non-null, contains 500, never says API Key', () => {
    const m = mapKernelTerminalFailure('model_http_500')
    expect(m).not.toBeNull()
    expect(m).toContain('500')
    expect(m).not.toContain('API Key')
  })

  it('random valid codes do not throw and are non-null (model_* / TX_*)', () => {
    const codes = [
      'model_http_502',
      'model_stream_stalled',
      'model_bad_response',
      'model_runner_not_configured',
      'TX_REPLAY_GAP',
      'TX_CASCADE_CHILD_FAILED',
      'TX_FENCED',
      'TX_NOT_FOUND'
    ]
    for (const code of codes) {
      const m = mapKernelTerminalFailure(code)
      expect(m, code).not.toBeNull()
      expect(m, code).toContain(code)
      expect(m, code).not.toContain('API Key')
    }
  })

  it('blank / non-string / whitespace -> null (describe handles missing code)', () => {
    expect(mapKernelTerminalFailure(undefined)).toBeNull()
    expect(mapKernelTerminalFailure(null)).toBeNull()
    expect(mapKernelTerminalFailure('')).toBeNull()
    expect(mapKernelTerminalFailure('   ')).toBeNull()
    expect(mapKernelTerminalFailure(42)).toBeNull()
  })

  it('RED-first (ablation): legacy mapper returns null for model_http_500 - proves non-null can go red', () => {
    // Pre-fix equivalent: only credential_missing is mapped, everything else null.
    const legacyMapper = (code: unknown): string | null =>
      code === 'model_credential_missing' ? 'credential missing' : null
    expect(legacyMapper('model_http_500')).toBeNull() // legacy: red
    expect(mapKernelTerminalFailure('model_http_500')).not.toBeNull() // current: green
  })
})

describe('wave-4B R2 - describeKernelTerminalFailure adversarial', () => {
  it('missing code (undefined/null/empty) -> MISSING contract-violation text, no API Key', () => {
    for (const v of [undefined, null, '']) {
      const m = describeKernelTerminalFailure(v)
      expect(m).toBe(MISSING_KERNEL_ERROR_CODE_MESSAGE)
      expect(m).not.toContain('API Key')
    }
  })

  it('TX_WEIRD (shape-valid): contains original code, not hidden, not API Key', () => {
    const m = describeKernelTerminalFailure('TX_WEIRD')
    expect(m).toContain('TX_WEIRD')
    expect(m).not.toContain('API Key')
  })

  it('non-contract but non-empty code (provider_custom_xyz): still contains code (no invention)', () => {
    const m = describeKernelTerminalFailure('provider_custom_xyz')
    expect(m).toContain('provider_custom_xyz')
    expect(m).not.toContain('API Key')
  })

  it('describe never returns empty string (any input)', () => {
    for (const v of [undefined, null, '', 'model_timeout', 'garbage!!', 123, {}]) {
      expect(typeof describeKernelTerminalFailure(v)).toBe('string')
      expect(describeKernelTerminalFailure(v).length).toBeGreaterThan(0)
    }
  })
})
