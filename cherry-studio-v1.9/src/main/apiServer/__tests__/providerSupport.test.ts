import { isSupportedApiServerProvider, SUPPORTED_API_SERVER_PROVIDER_TYPES } from '../providerSupport'

describe('isSupportedApiServerProvider', () => {
  it('accepts enabled openai-response provider (内置 OpenAI，eureka 模型选择依赖)', () => {
    expect(isSupportedApiServerProvider({ enabled: true, type: 'openai-response' })).toBe(true)
  })

  it.each(['openai', 'anthropic', 'ollama', 'new-api'] as const)('accepts enabled %s provider', (type) => {
    expect(isSupportedApiServerProvider({ enabled: true, type })).toBe(true)
  })

  it('rejects provider types outside the API server surface', () => {
    expect(isSupportedApiServerProvider({ enabled: true, type: 'gemini' })).toBe(false)
    expect(isSupportedApiServerProvider({ enabled: true, type: 'azure-openai' })).toBe(false)
  })

  it('rejects disabled providers regardless of type', () => {
    expect(isSupportedApiServerProvider({ enabled: false, type: 'openai-response' })).toBe(false)
    expect(isSupportedApiServerProvider({ enabled: false, type: 'openai' })).toBe(false)
    expect(isSupportedApiServerProvider({ type: 'openai' })).toBe(false)
  })

  it('rejects null/undefined provider', () => {
    expect(isSupportedApiServerProvider(null)).toBe(false)
    expect(isSupportedApiServerProvider(undefined)).toBe(false)
  })

  it('whitelist includes openai-response exactly once', () => {
    expect(SUPPORTED_API_SERVER_PROVIDER_TYPES.filter((type) => type === 'openai-response')).toHaveLength(1)
  })
})
