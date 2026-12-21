// R6 激活 / 版本握手 —— 红先证（wave-3，2026-12-10）
//
// 判据：
// - 契约版本不一致 ⇒ 产生告警（含双方版本），consistent=false；
// - 一致 ⇒ 不告警，consistent=true；
// - 核版本（kernel_handshake）不一致 ⇒ 告警；
// - 桥报告缺失 ⇒ reported_missing 告警。
//
// 红主断言（改动前）：无 compareActivationHandshake（导入失败 / 无告警）⇒ 本套件不可绿。

import { describe, expect, it, vi } from 'vitest'

import {
  compareActivationHandshake,
  EXPECTED_TERMINAL_CONTRACT_VERSION,
  extractActivationHandshake
} from '../activationHandshake'

const warn = () => vi.fn()

const wrap = (inner: Record<string, unknown>) => ({ data: inner })

describe('compareActivationHandshake', () => {
  it('一致时不告警且 consistent=true', () => {
    const w = warn()
    const report = compareActivationHandshake(
      wrap({ contract_version: EXPECTED_TERMINAL_CONTRACT_VERSION }),
      w
    )
    expect(w).not.toHaveBeenCalled()
    expect(report.consistent).toBe(true)
    expect(report.reason).toBeUndefined()
  })

  it('桥版本不一致 → 告警（含双方版本）+ bridge_mismatch', () => {
    const w = warn()
    const report = compareActivationHandshake(
      wrap({ contract_version: 'terminal_event@1.0.0', build: { stale: true } }),
      w
    )
    expect(w).toHaveBeenCalledTimes(1)
    const [message, meta] = w.mock.calls[0]
    expect(String(message)).toMatch(/activation skew/i)
    expect(meta).toMatchObject({
      expected: EXPECTED_TERMINAL_CONTRACT_VERSION,
      bridgeVersion: 'terminal_event@1.0.0',
      reason: 'bridge_mismatch'
    })
    expect(report.consistent).toBe(false)
    expect(report.reason).toBe('bridge_mismatch')
  })

  it('核握手版本不一致 → 告警 + kernel_mismatch', () => {
    const w = warn()
    const report = compareActivationHandshake(
      wrap({
        contract_version: EXPECTED_TERMINAL_CONTRACT_VERSION,
        kernel_handshake: { contract_version: 'terminal_event@0.9.0' }
      }),
      w
    )
    expect(w).toHaveBeenCalledTimes(1)
    expect(report.reason).toBe('kernel_mismatch')
    expect(report.consistent).toBe(false)
  })

  it('桥报告缺失 → reported_missing 告警', () => {
    const w = warn()
    const report = compareActivationHandshake(wrap({ build: {} }), w)
    expect(w).toHaveBeenCalledTimes(1)
    expect(report.reason).toBe('reported_missing')
  })

  it('extract 兼容顶层与 data 包裹', () => {
    const nested = extractActivationHandshake(wrap({ contract_version: 'x' }))
    expect(nested.bridgeVersion).toBe('x')
    const flat = extractActivationHandshake({ contract_version: 'y', build: { stale: false } })
    expect(flat.bridgeVersion).toBe('y')
    expect(flat.build).toEqual({ stale: false })
  })
})
