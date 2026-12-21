/**
 * CUI-PRODUCER internal handler 单元测试（probes registry 1.4.0）。
 *
 * makeCuiHandler 只读 <dataDir>/f1_status.json（崔判官 producer + start_dev watchdog 原子写）：
 * - 文件缺席（stat/read ENOENT）→ field_missing(cui_status_absent) → UNKNOWN；
 * - JSON 解析失败 / 非对象 → field_missing(cui_status_unparsable)；
 * - mtime 过期（> staleMs，默认 120000）→ field_missing(cui_status_stale)（UNKNOWN，不判 FAILED）；
 * - 正常 → ok + status/ageMs/watchdog/restartCount；
 * - stat/read 非 ENOENT 异常 → probe_self_failure（不抛穿编排层）。
 */
import { describe, expect, it } from 'vitest'

import { makeCuiHandler } from '../handlers'
import type { CuiHandlerDeps } from '../handlers'

const NOW = 1_000_000_000_000
const FRESH_MTIME = NOW - 1_000
const STALE_MTIME = NOW - 120_001

function enoent(): NodeJS.ErrnoException {
  const e = new Error('ENOENT: no such file or directory') as NodeJS.ErrnoException
  e.code = 'ENOENT'
  return e
}

function depsOf(over: Partial<CuiHandlerDeps> = {}): CuiHandlerDeps {
  return {
    resolveDataDir: () => '/data/cui',
    readFile: () => JSON.stringify({ status: 'running', watchdog: { state: 'alive' }, restart_count: 2 }),
    statMtimeMs: () => FRESH_MTIME,
    now: () => NOW,
    ...over
  }
}

describe('makeCuiHandler（CUI-PRODUCER：f1_status.json 只读存活探针）', () => {
  it('stat ENOENT（文件缺席）→ field_missing(cui_status_absent) → UNKNOWN', () => {
    const h = makeCuiHandler(
      depsOf({
        statMtimeMs: () => {
          throw enoent()
        }
      })
    )
    expect(h()).toMatchObject({ ok: false, observation: 'field_missing', latencyMs: null, reason: 'cui_status_absent' })
  })

  it('read ENOENT（stat 通过但读不到）→ field_missing(cui_status_absent)', () => {
    const h = makeCuiHandler(
      depsOf({
        readFile: () => {
          throw enoent()
        }
      })
    )
    expect(h()).toMatchObject({ ok: false, observation: 'field_missing', reason: 'cui_status_absent' })
  })

  it('JSON 解析失败 → field_missing(cui_status_unparsable)', () => {
    const h = makeCuiHandler(depsOf({ readFile: () => '{not json' }))
    expect(h()).toMatchObject({ ok: false, observation: 'field_missing', latencyMs: null, reason: 'cui_status_unparsable' })
  })

  it('mtime 过期（> staleMs=120000）→ field_missing(cui_status_stale)（UNKNOWN，非 FAILED）', () => {
    const h = makeCuiHandler(depsOf({ statMtimeMs: () => STALE_MTIME }))
    expect(h()).toMatchObject({ ok: false, observation: 'field_missing', latencyMs: null, reason: 'cui_status_stale' })
  })

  it('新鲜 → ok + status/ageMs/watchdog/restartCount 透传', () => {
    const h = makeCuiHandler(depsOf())
    expect(h()).toEqual({
      ok: true,
      latencyMs: 0,
      data: { status: 'running', ageMs: 1000, watchdog: { state: 'alive' }, restartCount: 2 }
    })
  })

  it('status 缺省回退 state；stage 字段缺失 → null（不伪造）', () => {
    const r1 = makeCuiHandler(depsOf({ readFile: () => JSON.stringify({ state: 'idle' }) }))()
    expect(r1.ok).toBe(true)
    if (r1.ok) expect((r1.data as { status: unknown }).status).toBe('idle')

    const r2 = makeCuiHandler(depsOf({ readFile: () => JSON.stringify({}) }))()
    expect(r2.ok).toBe(true)
    if (r2.ok) {
      const d = r2.data as { status: unknown; watchdog: unknown; restartCount: unknown }
      expect(d.status).toBeNull()
      expect(d.watchdog).toBeNull()
      expect(d.restartCount).toBeNull()
    }
  })

  it('stat/read 非 ENOENT 异常 → probe_self_failure（不抛穿）', () => {
    const h1 = makeCuiHandler(
      depsOf({
        statMtimeMs: () => {
          throw new Error('EACCES')
        }
      })
    )
    expect(h1()).toMatchObject({ ok: false, observation: 'probe_self_failure' })

    const h2 = makeCuiHandler(
      depsOf({
        readFile: () => {
          throw new Error('EACCES')
        }
      })
    )
    expect(h2()).toMatchObject({ ok: false, observation: 'probe_self_failure' })
  })
})
