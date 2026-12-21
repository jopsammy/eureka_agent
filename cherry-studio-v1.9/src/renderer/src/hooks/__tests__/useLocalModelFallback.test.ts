/**
 * f44 F44-A3 · 本地降级模型纯逻辑测试（jsdom `renderer` project）。
 *
 * 覆盖：isStandardProviderConfigured（标准 provider 存在/不存在/仅本地）、
 * pickLocalDefaultModel（不抢占）、buildEurekaLocalProvider 字段、mode 归一化。
 *
 * 红先证：每个关键正断言后附反事实断言（期望相反值必须抛错），证明判据非恒真。
 */
import {
  EUREKA_LOCAL_API_KEY,
  EUREKA_LOCAL_MODEL_ID,
  EUREKA_LOCAL_MODEL_REF,
  EUREKA_LOCAL_PROVIDER_ID,
  EUREKA_LOCAL_PROVIDER_NAME,
  buildEurekaLocalBaseUrl,
  buildEurekaLocalProvider,
  isDegradedLocalModel,
  isStandardProviderConfigured,
  mapBackendToMode,
  pickLocalDefaultModel
} from '@renderer/config/localModelProvider'
import type { Model, Provider } from '@renderer/types'
import { describe, expect, it } from 'vitest'

function provider(overrides: Partial<Provider> & { id: string }): Provider {
  const { id, ...rest } = overrides
  return {
    ...rest,
    id,
    type: rest.type ?? 'openai',
    name: rest.name ?? id,
    apiKey: rest.apiKey ?? '',
    apiHost: rest.apiHost ?? 'https://example.com/v1',
    models: rest.models ?? [],
    enabled: rest.enabled ?? false
  } as Provider
}

function model(overrides: Partial<Model> & { id: string; provider: string }): Model {
  const { id, provider: providerId, ...rest } = overrides
  return {
    ...rest,
    id,
    provider: providerId,
    name: rest.name ?? id,
    group: rest.group ?? 'default'
  }
}

describe('isStandardProviderConfigured', () => {
  it('已启用 + 非空 apiKey 的 provider → 标准已配置', () => {
    const providers = [provider({ id: 'openai', enabled: true, apiKey: 'sk-x' })]
    expect(isStandardProviderConfigured(providers)).toBe(true)
    // 红先证：反事实（未配置）必须抛错
    expect(() => expect(isStandardProviderConfigured(providers)).toBe(false)).toThrow()
  })

  it('ollama 类型（无需 apiKey）→ 标准已配置', () => {
    const providers = [provider({ id: 'ollama', type: 'ollama', enabled: true, apiKey: '' })]
    expect(isStandardProviderConfigured(providers)).toBe(true)
  })

  it('未启用的 provider 不算标准（即使有 apiKey）', () => {
    const providers = [provider({ id: 'openai', enabled: false, apiKey: 'sk-x' })]
    expect(isStandardProviderConfigured(providers)).toBe(false)
  })

  it('仅 eureka-local 时不算标准（排除本地降级 provider 自身）', () => {
    const providers = [
      provider({ id: EUREKA_LOCAL_PROVIDER_ID, enabled: true, apiKey: EUREKA_LOCAL_API_KEY })
    ]
    expect(isStandardProviderConfigured(providers)).toBe(false)
    // 红先证：反事实（误把本地算作标准）必须抛错
    expect(() => expect(isStandardProviderConfigured(providers)).toBe(true)).toThrow()
  })

  it('空/缺省输入 → 不算标准', () => {
    expect(isStandardProviderConfigured([])).toBe(false)
    expect(isStandardProviderConfigured(null)).toBe(false)
    expect(isStandardProviderConfigured(undefined)).toBe(false)
  })
})

describe('isDegradedLocalModel（降级激活判据）', () => {
  it('无标准 provider + 本地 running → 降级', () => {
    expect(isDegradedLocalModel([], true)).toBe(true)
    expect(isDegradedLocalModel(null, true)).toBe(true)
    // 红先证：反事实（未降级）必须抛错
    expect(() => expect(isDegradedLocalModel([], true)).toBe(false)).toThrow()
  })

  it('无标准 provider + 本地未运行 → 不降级（不能假装降级）', () => {
    expect(isDegradedLocalModel([], false)).toBe(false)
    expect(isDegradedLocalModel([], null)).toBe(false)
    expect(isDegradedLocalModel([], undefined)).toBe(false)
  })

  it('有 provider 但 API 故障（有 key、不可达/503/超时）→ 绝不降级', () => {
    // 配置面判定：不看健康度；API 故障不得静默切本地。
    const providers = [provider({ id: 'openai', enabled: true, apiKey: 'sk-x' })]
    expect(isDegradedLocalModel(providers, true)).toBe(false)
    // 红先证：反事实（误判降级）必须抛错
    expect(() => expect(isDegradedLocalModel(providers, true)).toBe(true)).toThrow()
  })

  it('仅 eureka-local + running → 降级（eureka-local 自身不算标准）', () => {
    const providers = [
      provider({ id: EUREKA_LOCAL_PROVIDER_ID, enabled: true, apiKey: EUREKA_LOCAL_API_KEY })
    ]
    expect(isDegradedLocalModel(providers, true)).toBe(true)
  })
})

describe('pickLocalDefaultModel（不抢占）', () => {
  const localModel = model({ id: EUREKA_LOCAL_MODEL_ID, provider: EUREKA_LOCAL_PROVIDER_ID })

  it('有标准 provider → 返回 null（绝不抢占）', () => {
    const providers = [provider({ id: 'openai', enabled: true, apiKey: 'sk-x' })]
    expect(pickLocalDefaultModel(providers, null)).toBeNull()
    // 红先证：反事实（返回本地 ref）必须抛错
    expect(() => expect(pickLocalDefaultModel(providers, null)).toBe(EUREKA_LOCAL_MODEL_REF)).toThrow()
  })

  it('无标准 provider 且当前默认模型为空 → 指向本地', () => {
    expect(pickLocalDefaultModel([], null)).toBe(EUREKA_LOCAL_MODEL_REF)
    expect(pickLocalDefaultModel([], undefined)).toBe(EUREKA_LOCAL_MODEL_REF)
    expect(pickLocalDefaultModel([], { ...localModel, id: '', provider: '' })).toBe(EUREKA_LOCAL_MODEL_REF)
  })

  it('无标准 provider 且当前已指向本地 → 保持本地', () => {
    expect(pickLocalDefaultModel([], localModel)).toBe(EUREKA_LOCAL_MODEL_REF)
  })

  it('无标准 provider 但用户已选其他模型 → 不抢占（null）', () => {
    const other = model({ id: 'gpt-4o', provider: 'openai' })
    expect(pickLocalDefaultModel([], other)).toBeNull()
    // 红先证：反事实（抢占用户选择）必须抛错
    expect(() => expect(pickLocalDefaultModel([], other)).toBe(EUREKA_LOCAL_MODEL_REF)).toThrow()
  })
})

describe('buildEurekaLocalProvider', () => {
  it('字段与 Provider 类型兼容（id/name/type/apiKey/apiHost/models/enabled/isSystem）', () => {
    const baseUrl = buildEurekaLocalBaseUrl(23333)
    expect(baseUrl).toBe('http://127.0.0.1:23333/v1')
    const p = buildEurekaLocalProvider(baseUrl)

    expect(p.id).toBe(EUREKA_LOCAL_PROVIDER_ID)
    expect(p.name).toBe(EUREKA_LOCAL_PROVIDER_NAME)
    expect(p.type).toBe('openai')
    expect(p.apiKey).toBe(EUREKA_LOCAL_API_KEY)
    expect(p.apiHost).toBe(baseUrl)
    expect(p.enabled).toBe(true)
    expect(p.isSystem).toBe(false)
    expect(p.models).toHaveLength(1)
    expect(p.models[0].id).toBe(EUREKA_LOCAL_MODEL_ID)
    expect(`${p.models[0].provider}:${p.models[0].id}`).toBe(EUREKA_LOCAL_MODEL_REF)

    // 红先证：反事实（isSystem 应为 true）必须抛错
    expect(() => expect(p.isSystem).toBe(true)).toThrow()
  })
})

describe('mapBackendToMode', () => {
  it('cuda/vulkan/cpu 原样归一，其余 → unknown', () => {
    expect(mapBackendToMode('cuda')).toBe('cuda')
    expect(mapBackendToMode('CUDA')).toBe('cuda')
    expect(mapBackendToMode('vulkan')).toBe('vulkan')
    expect(mapBackendToMode('cpu')).toBe('cpu')
    expect(mapBackendToMode('metal')).toBe('unknown')
    expect(mapBackendToMode(undefined)).toBe('unknown')
    expect(mapBackendToMode(null)).toBe('unknown')
    // 红先证：反事实（cpu 被解析成 cuda）必须抛错
    expect(() => expect(mapBackendToMode('cpu')).toBe('cuda')).toThrow()
  })
})
