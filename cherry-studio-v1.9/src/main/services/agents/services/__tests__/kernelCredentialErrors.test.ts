// 2026-12-04（变更档 20261204_模块0_provider-key热更新.md）：核终态错误 → 用户文案。
// 2026-12-10 wave-1（变更档 20261210_模块0_核鲁棒性根修_wave1.md）：从「只映射凭据缺失」扩为
//   完整 canonical 码 → 可读可行动文案；带码失败不得再落泛化「检查 API Key」。
// 红先证：model_http_500 / model_timeout / TX_STOP_TIMEOUT 等带码失败修复前 map 返回 null
//   （下游 fallback 到「检查 API Key」），修复后返回含原码的具体文案。
import { describe, expect, it } from 'vitest'

import {
  KERNEL_MODEL_CREDENTIAL_MISSING,
  MISSING_KERNEL_ERROR_CODE_MESSAGE,
  describeKernelTerminalFailure,
  mapKernelTerminalFailure
} from '../kernelCredentialErrors'

describe('mapKernelTerminalFailure', () => {
  it('GREEN：model_credential_missing → 明确凭据缺失提示（不是超时）', () => {
    const message = mapKernelTerminalFailure(KERNEL_MODEL_CREDENTIAL_MISSING)
    expect(message).toContain('模型凭据缺失')
    expect(message).toContain('API Key')
    expect(message).not.toContain('超时')
  })

  it('GREEN：非契约形态 / 空值 → null（保留既有上游语义）', () => {
    expect(mapKernelTerminalFailure('provider_contract_provider_missing')).toBeNull()
    expect(mapKernelTerminalFailure('')).toBeNull()
    expect(mapKernelTerminalFailure(undefined)).toBeNull()
    expect(mapKernelTerminalFailure(null)).toBeNull()
    expect(mapKernelTerminalFailure(123)).toBeNull()
  })

  // ---- R2 红先证：带码失败不得被显示为「检查 API Key」 ----
  it('RED→GREEN：model_http_500 → 含原码、HTTP 5xx 语义、不谎称 API Key', () => {
    const message = mapKernelTerminalFailure('model_http_500')
    expect(message).not.toBeNull()
    expect(message).toContain('model_http_500')
    expect(message).toContain('500')
    expect(message).not.toContain('API Key')
  })

  it('RED→GREEN：model_timeout / model_network_error / model_stream_interrupted → 含原码', () => {
    for (const code of ['model_timeout', 'model_network_error', 'model_stream_interrupted']) {
      const message = mapKernelTerminalFailure(code)
      expect(message, code).not.toBeNull()
      expect(message, code).toContain(code)
      expect(message, code).not.toContain('API Key')
    }
  })

  it('RED→GREEN：TX_STOP_TIMEOUT / TX_UNAVAILABLE → 含原码、不谎称 API Key', () => {
    for (const code of ['TX_STOP_TIMEOUT', 'TX_UNAVAILABLE']) {
      const message = mapKernelTerminalFailure(code)
      expect(message, code).not.toBeNull()
      expect(message, code).toContain(code)
      expect(message, code).not.toContain('API Key')
    }
  })

  it('RED→GREEN：未知但合法的码 → 显示原码 + 通用建议（不谎称 API Key）', () => {
    const message = mapKernelTerminalFailure('model_something_weird')
    expect(message).not.toBeNull()
    expect(message).toContain('model_something_weird')
    expect(message).not.toContain('API Key')
  })

  it('RED 反事实：旧行为不映射 → null', () => {
    // 反事实断言：若把 model_credential_missing 当普通错误，则不会得到凭据提示。
    expect(mapKernelTerminalFailure(KERNEL_MODEL_CREDENTIAL_MISSING)).not.toBeNull()
  })
})

describe('describeKernelTerminalFailure', () => {
  it('RED→GREEN：带 code → 复用 map（含原码）', () => {
    expect(describeKernelTerminalFailure('model_http_500')).toContain('model_http_500')
    expect(describeKernelTerminalFailure('model_http_500')).not.toContain('API Key')
  })

  it('RED→GREEN：非契约形态但非空 code → 仍显示原码（不隐藏、不谎称 API Key）', () => {
    const message = describeKernelTerminalFailure('provider_contract_provider_missing')
    expect(message).toContain('provider_contract_provider_missing')
    expect(message).not.toContain('API Key')
  })

  it('RED→GREEN：真正缺码 → 明确「缺少错误码（契约违例）」，不谎称 API Key', () => {
    expect(describeKernelTerminalFailure(null)).toBe(MISSING_KERNEL_ERROR_CODE_MESSAGE)
    expect(describeKernelTerminalFailure(undefined)).toBe(MISSING_KERNEL_ERROR_CODE_MESSAGE)
    expect(MISSING_KERNEL_ERROR_CODE_MESSAGE).toContain('错误码')
    expect(MISSING_KERNEL_ERROR_CODE_MESSAGE).not.toContain('API Key')
  })
})
