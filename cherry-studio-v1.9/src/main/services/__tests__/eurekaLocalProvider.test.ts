/**
 * eurekaLocalProvider 单测（F44-A / A2）——纯函数。
 *
 * 钉死：
 * - `isStandardProviderConfigured` 边界（仅本地 / disabled / 无 key 非 ollama / ollama）。
 * - 有标准 provider → 不注入、不抢占（原引用返回）。
 * - 无标准 + 本地 running → 注入且 baseUrl 正确。
 * - 已存在 eureka-local → 去重并更新 apiHost。
 * - 未 running / 无 port → 不注入。
 * - 红先证（反事实）：无 fallback 的「直通」实现必须被抓 RED。
 * - 契约常量与 A1 `EurekaLocalModelService` 逐字一致（防漂移）。
 */
import type { Provider } from '@types'
import { describe, expect, it } from 'vitest'

import {
  EUREKA_LOCAL_MODEL_ID as A1_MODEL_ID,
  EUREKA_LOCAL_PROVIDER_ID as A1_PROVIDER_ID,
  EUREKA_LOCAL_PROVIDER_NAME as A1_PROVIDER_NAME
} from '../EurekaLocalModelService'
import {
  EUREKA_DEFAULT_AGENT,
  EUREKA_LOCAL_CHAT_AGENT,
  EUREKA_LOCAL_MODEL_ID,
  EUREKA_LOCAL_MODEL_NAME,
  EUREKA_LOCAL_PROVIDER_ID,
  EUREKA_LOCAL_PROVIDER_NAME,
  buildEurekaLocalProvider,
  isDegradedProviderState,
  isStandardProviderConfigured,
  pickLocalDefaultModelRef,
  resolveTargetAgent,
  withLocalProviderFallback
} from '../eurekaLocalProvider'

function makeProvider(overrides: Partial<Provider> = {}): Provider {
  return {
    id: 'std-openai',
    type: 'openai',
    name: 'Std OpenAI',
    apiKey: 'sk-standard',
    apiHost: 'https://api.example.com/v1',
    models: [{ id: 'gpt-x', provider: 'std-openai', name: 'GPT-X', group: 'std' }],
    enabled: true,
    ...overrides
  }
}

const running = { running: true, port: 45678 }
const notRunning = { running: false, port: null }

describe('isStandardProviderConfigured', () => {
  it('空列表 → false', () => {
    expect(isStandardProviderConfigured([])).toBe(false)
    expect(isStandardProviderConfigured(null)).toBe(false)
    expect(isStandardProviderConfigured(undefined)).toBe(false)
  })

  it('仅有本地降级 provider → false', () => {
    expect(isStandardProviderConfigured([{ id: 'eureka-local', enabled: true, apiKey: 'dummy', type: 'openai' }])).toBe(
      false
    )
  })

  it('disabled 标准 provider → false', () => {
    expect(isStandardProviderConfigured([{ id: 'std', enabled: false, apiKey: 'sk', type: 'openai' }])).toBe(false)
  })

  it('无 key 且非 ollama → false', () => {
    expect(isStandardProviderConfigured([{ id: 'std', enabled: true, apiKey: '   ', type: 'openai' }])).toBe(false)
  })

  it('有非空 key → true', () => {
    expect(isStandardProviderConfigured([{ id: 'std', enabled: true, apiKey: 'sk', type: 'openai' }])).toBe(true)
  })

  it('ollama 无 key → true', () => {
    expect(isStandardProviderConfigured([{ id: 'ollama', enabled: true, apiKey: '', type: 'ollama' }])).toBe(true)
  })
})

describe('isDegradedProviderState', () => {
  it('无 provider + running → true', () => {
    expect(isDegradedProviderState([], running)).toBe(true)
    expect(isDegradedProviderState(null, running)).toBe(true)
    expect(isDegradedProviderState(undefined, running)).toBe(true)
  })

  it('无 provider + 未 running → false（本地未起不降级）', () => {
    expect(isDegradedProviderState([], notRunning)).toBe(false)
    expect(isDegradedProviderState([], null)).toBe(false)
    expect(isDegradedProviderState([], { running: false })).toBe(false)
  })

  it('有标准 provider（key 存在，模拟 API 不可达/503/超时）→ false（钉死「API 故障不降级」）', () => {
    // enabled + 非空 apiKey = 配置面标准已配置；即便服务实际不可达也不得降级。
    expect(isDegradedProviderState([makeProvider({ apiKey: 'sk-still-config' })], running)).toBe(false)
    expect(isDegradedProviderState([makeProvider({ type: 'ollama', apiKey: '' })], running)).toBe(false)
  })

  it('仅 eureka-local + running → true', () => {
    expect(
      isDegradedProviderState(
        [{ id: EUREKA_LOCAL_PROVIDER_ID, enabled: true, apiKey: 'dummy', type: 'openai' }],
        running
      )
    ).toBe(true)
  })

  it('RED 反事实：把「有标准 provider + running」误判为降级必须被抓', () => {
    const buggy = (providers: ReturnType<typeof makeProvider>[], status: typeof running): boolean =>
      status.running === true && providers.length > 0 // 只看列表非空/运行态
    expect(isDegradedProviderState([makeProvider()], running)).toBe(false) // GREEN
    expect(buggy([makeProvider()], running)).toBe(true) // RED：缺陷实现被同一场景抓住
  })
})

describe('resolveTargetAgent', () => {
  it('降级 → 恒为 local-chat（覆盖用户所选 agent）', () => {
    expect(resolveTargetAgent(true, 'some-agent')).toBe(EUREKA_LOCAL_CHAT_AGENT)
    expect(resolveTargetAgent(true, '   ')).toBe(EUREKA_LOCAL_CHAT_AGENT)
    expect(resolveTargetAgent(true, undefined)).toBe(EUREKA_LOCAL_CHAT_AGENT)
    expect(EUREKA_LOCAL_CHAT_AGENT).toBe('local-chat')
  })

  it('非降级 → 保持 selectedAgent（trim）或回退 eureka（旧行为逐字节不变）', () => {
    expect(resolveTargetAgent(false, '  custom-agent  ')).toBe('custom-agent')
    expect(resolveTargetAgent(false, 'eureka')).toBe('eureka')
    expect(resolveTargetAgent(false, '')).toBe(EUREKA_DEFAULT_AGENT)
    expect(resolveTargetAgent(false, undefined)).toBe('eureka')
    expect(resolveTargetAgent(false, null)).toBe('eureka')
  })
})

describe('pickLocalDefaultModelRef', () => {
  it('存在 eureka-local → 返回 eureka-local:<model>', () => {
    const local = buildEurekaLocalProvider('http://127.0.0.1:1234/v1')
    expect(pickLocalDefaultModelRef([local])).toBe(`eureka-local:${EUREKA_LOCAL_MODEL_ID}`)
  })

  it('无 eureka-local / 无模型 → null', () => {
    expect(pickLocalDefaultModelRef([])).toBeNull()
    expect(pickLocalDefaultModelRef(null)).toBeNull()
    expect(pickLocalDefaultModelRef([makeProvider()])).toBeNull()
    expect(pickLocalDefaultModelRef([{ id: 'eureka-local', models: [] }])).toBeNull()
  })
})

describe('buildEurekaLocalProvider', () => {
  it('字段与契约一致（OpenAI 兼容端点 + 显式降级命名）', () => {
    const provider = buildEurekaLocalProvider('http://127.0.0.1:1234/v1')
    expect(provider.id).toBe('eureka-local')
    expect(provider.name).toBe('Eureka Local (Degraded)')
    expect(provider.type).toBe('openai')
    expect(provider.apiKey).toBe('dummy')
    expect(provider.apiHost).toBe('http://127.0.0.1:1234/v1')
    expect(provider.enabled).toBe(true)
    expect(provider.isSystem).toBe(false)
    expect(provider.models).toHaveLength(1)
    expect(provider.models[0]).toMatchObject({
      id: EUREKA_LOCAL_MODEL_ID,
      provider: 'eureka-local',
      name: EUREKA_LOCAL_MODEL_NAME,
      group: 'Eureka'
    })
  })
})

describe('withLocalProviderFallback', () => {
  it('有标准 provider → 不注入、不抢占（原引用返回）', () => {
    const providers = [makeProvider()]
    const result = withLocalProviderFallback(providers, running)
    expect(result).toBe(providers)
    expect(result.some((p) => p.id === 'eureka-local')).toBe(false)
  })

  it('无标准 + 本地 running → 注入且 baseUrl 正确', () => {
    const result = withLocalProviderFallback<Provider>([], running)
    expect(result).toHaveLength(1)
    expect(result[0].id).toBe('eureka-local')
    expect(result[0].apiHost).toBe('http://127.0.0.1:45678/v1')
  })

  it('已有 eureka-local（无标准）→ 去重为单条并更新 apiHost', () => {
    const staleLocal = buildEurekaLocalProvider('http://127.0.0.1:1/v1')
    const result = withLocalProviderFallback<Provider>([staleLocal], running)
    expect(result).toHaveLength(1)
    expect(result[0].id).toBe('eureka-local')
    expect(result[0].apiHost).toBe('http://127.0.0.1:45678/v1')
  })

  it('未 running / 无 port → 不注入', () => {
    expect(withLocalProviderFallback<Provider>([], notRunning)).toHaveLength(0)
    expect(withLocalProviderFallback<Provider>([], { running: true, port: null })).toHaveLength(0)
    expect(withLocalProviderFallback<Provider>([], null)).toHaveLength(0)
  })

  it('RED 反事实：无 fallback 的直通实现必须被抓（注入断言能红）', () => {
    // 缺陷复现：省略本地注入（直通原列表）
    const buggyPassthrough = (providers: Provider[]): Provider[] => providers
    const buggy = buggyPassthrough([])
    const correct = withLocalProviderFallback<Provider>([], running)

    // 同一判据：必须存在 eureka-local
    const hasLocal = (list: Provider[]): boolean => list.some((p) => p.id === 'eureka-local')
    expect(hasLocal(correct)).toBe(true) // GREEN
    expect(hasLocal(buggy)).toBe(false) // RED：直通缺陷被同一断言抓住
  })
})

describe('契约常量漂移钉死（A2 ↔ A1）', () => {
  it('provider id / name / model id 与 A1 逐字一致', () => {
    expect(EUREKA_LOCAL_PROVIDER_ID).toBe(A1_PROVIDER_ID)
    expect(EUREKA_LOCAL_PROVIDER_NAME).toBe(A1_PROVIDER_NAME)
    expect(EUREKA_LOCAL_MODEL_ID).toBe(A1_MODEL_ID)
  })
})
