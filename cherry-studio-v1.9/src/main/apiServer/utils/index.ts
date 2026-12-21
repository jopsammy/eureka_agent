import { formatProviderApiHost } from '@main/aiCore/provider/providerConfig'
import { CacheService } from '@main/services/CacheService'
import { withLocalProviderFallback } from '@main/services/eurekaLocalProvider'
import { loggerService } from '@main/services/LoggerService'
import { reduxService } from '@main/services/ReduxService'
import { isSiliconAnthropicCompatibleModel } from '@shared/config/providers'
import type { ApiModel, Model, Provider } from '@types'

import { isSupportedApiServerProvider } from '../providerSupport'

const logger = loggerService.withContext('ApiServerUtils')

// Cache configuration
const PROVIDERS_CACHE_KEY = 'api-server:providers'
const PROVIDERS_CACHE_TTL = 10 * 1000 // 10 seconds

/**
 * f44 F44-A（A2）：本地降级 provider 注入（fail-open）。
 *
 * - 标准 provider 存在时 `withLocalProviderFallback` 原样返回（不抢占）。
 * - 无标准 provider 且本地 llama-server running → 注入 `eureka-local`。
 * - 动态 import `EurekaLocalModelService`（其模块求值期依赖 electron），避免在
 *   apiServer utils 模块求值期把 electron/循环依赖拉入；import/status 抛错 → warn + 原样返回。
 *
 * 缓存语义：缓存只存格式化后的「基础」provider 列表（不含合成 eureka-local），
 * 因此缓存命中/新鲜两条路径每次都重新求值本地状态 → 本地 provider 不会因缓存永久缺席。
 */
async function applyEurekaLocalProviderFallback(providers: Provider[]): Promise<Provider[]> {
  try {
    const { eurekaLocalModelService } = await import('@main/services/EurekaLocalModelService')
    const status = eurekaLocalModelService.status()
    return withLocalProviderFallback(providers, status)
  } catch (error) {
    logger.warn('Eureka local provider fallback failed (fail-open)', {
      error: error instanceof Error ? error.message : String(error)
    })
    return providers
  }
}

export async function getAvailableProviders(): Promise<Provider[]> {
  try {
    // Try to get from cache first (faster)
    const cachedSupportedProviders = CacheService.get<Provider[]>(PROVIDERS_CACHE_KEY)
    if (cachedSupportedProviders && cachedSupportedProviders.length > 0) {
      logger.debug('Providers resolved from cache', {
        count: cachedSupportedProviders.length
      })
      return applyEurekaLocalProviderFallback(cachedSupportedProviders)
    }

    // If cache is not available, get fresh data from Redux
    const providers = await reduxService.select('state.llm.providers')
    if (!providers || !Array.isArray(providers)) {
      logger.warn('No providers found in Redux store')
      return []
    }

    // Support OpenAI-compatible and Anthropic-compatible providers for API server.
    // `openai-response` 同样纳入（eureka agent 的 OpenAI 模型列举/解析依赖它；见 providerSupport.ts）。
    const supportedProviders = providers.filter((p: Provider) => isSupportedApiServerProvider(p))

    // Format provider apiHost according to their type
    const results = await Promise.allSettled(supportedProviders.map((p: Provider) => formatProviderApiHost(p)))
    const formattedProviders: Provider[] = []
    for (let i = 0; i < results.length; i++) {
      const result = results[i]
      if (result.status === 'fulfilled') {
        formattedProviders.push(result.value)
      } else {
        logger.warn('Failed to format provider API host', {
          providerId: supportedProviders[i].id,
          error: result.reason
        })
      }
    }

    // Cache the formatted results
    CacheService.set(PROVIDERS_CACHE_KEY, formattedProviders, PROVIDERS_CACHE_TTL)

    logger.info('Providers filtered and formatted', {
      supported: formattedProviders.length,
      total: providers.length
    })

    return applyEurekaLocalProviderFallback(formattedProviders)
  } catch (error: any) {
    // T-18 修复（2026-08-27，人类裁决：阻断方向）：Redux 读取失败（renderer
    // 重载窗口期 store 失明，select 抛错）不得吞成空列表——空列表会被
    // OpenCodeKernelManager.syncAllProviders 当作「无 provider 可同步」继续，
    // invoke 带病运行（核缺 provider 配置 → 模型 503/零事件卡死，08-14 同族）。
    // 读取失败必须失败关闭：抛语义化错误，由 ensureReady 向上阻断。
    // 真·空列表（用户确实未配置 provider，select 正常返回 []）不走此路径，
    // 维持上方既有 warn + 空列表口径。
    logger.error('Failed to get providers from Redux store', { error })
    throw new Error(
      `Provider 配置暂时不可读，请重试 (provider config temporarily unreadable): ${error instanceof Error ? error.message : String(error)}`
    )
  }
}

export async function listAllAvailableModels(providers?: Provider[]): Promise<Model[]> {
  try {
    if (!providers) {
      providers = await getAvailableProviders()
    }
    return providers.map((p: Provider) => p.models || []).flat()
  } catch (error: any) {
    logger.error('Failed to list available models', { error })
    return []
  }
}

export async function getProviderByModel(model: string): Promise<Provider | undefined> {
  try {
    if (!model || typeof model !== 'string') {
      logger.warn('Invalid model parameter', { model })
      return undefined
    }

    // Validate model format first
    if (!model.includes(':')) {
      logger.warn('Invalid model format missing separator', { model })
      return undefined
    }

    const providers = await getAvailableProviders()
    const modelInfo = model.split(':')

    if (modelInfo.length < 2 || modelInfo[0].length === 0 || modelInfo[1].length === 0) {
      logger.warn('Invalid model format with empty parts', { model })
      return undefined
    }

    const providerId = modelInfo[0]
    const provider = providers.find((p: Provider) => p.id === providerId)

    if (!provider) {
      logger.warn('Provider not found for model', {
        providerId,
        available: providers.map((p) => p.id)
      })
      return undefined
    }

    logger.debug('Provider resolved for model', { providerId, model })
    return provider
  } catch (error: any) {
    logger.error('Failed to get provider by model', { error, model })
    return undefined
  }
}

export function getRealProviderModel(modelStr: string): string {
  return modelStr.split(':').slice(1).join(':')
}

export interface ModelValidationError {
  type: 'invalid_format' | 'provider_not_found' | 'model_not_available' | 'unsupported_provider_type'
  message: string
  code: string
}

export async function validateModelId(model: string): Promise<{
  valid: boolean
  error?: ModelValidationError
  provider?: Provider
  modelId?: string
}> {
  try {
    if (!model || typeof model !== 'string') {
      return {
        valid: false,
        error: {
          type: 'invalid_format',
          message: 'Model must be a non-empty string',
          code: 'invalid_model_parameter'
        }
      }
    }

    if (!model.includes(':')) {
      return {
        valid: false,
        error: {
          type: 'invalid_format',
          message: "Invalid model format. Expected format: 'provider:model_id' (e.g., 'my-openai:gpt-4')",
          code: 'invalid_model_format'
        }
      }
    }

    const modelInfo = model.split(':')
    if (modelInfo.length < 2 || modelInfo[0].length === 0 || modelInfo[1].length === 0) {
      return {
        valid: false,
        error: {
          type: 'invalid_format',
          message: "Invalid model format. Both provider and model_id must be non-empty. Expected: 'provider:model_id'",
          code: 'invalid_model_format'
        }
      }
    }

    const providerId = modelInfo[0]
    const modelId = getRealProviderModel(model)
    const provider = await getProviderByModel(model)

    if (!provider) {
      return {
        valid: false,
        error: {
          type: 'provider_not_found',
          message: `Provider '${providerId}' not found, not enabled, or not supported. Only OpenAI providers are currently supported.`,
          code: 'provider_not_found'
        }
      }
    }

    // Check if model exists in provider
    const modelExists = provider.models?.some((m) => m.id === modelId)
    if (!modelExists) {
      const availableModels = provider.models?.map((m) => m.id).join(', ') || 'none'
      return {
        valid: false,
        error: {
          type: 'model_not_available',
          message: `Model '${modelId}' not available in provider '${providerId}'. Available models: ${availableModels}`,
          code: 'model_not_available'
        }
      }
    }

    return {
      valid: true,
      provider,
      modelId
    }
  } catch (error: any) {
    logger.error('Error validating model ID', { error, model })
    return {
      valid: false,
      error: {
        type: 'invalid_format',
        message: 'Failed to validate model ID',
        code: 'validation_error'
      }
    }
  }
}

export function transformModelToOpenAI(model: Model, provider?: Provider): ApiModel {
  const providerDisplayName = provider?.name
  return {
    id: `${model.provider}:${model.id}`,
    object: 'model',
    name: model.name,
    created: Math.floor(Date.now() / 1000),
    owned_by: model.owned_by || providerDisplayName || model.provider,
    provider: model.provider,
    provider_name: providerDisplayName,
    provider_type: provider?.type,
    provider_model_id: model.id
  }
}

export async function getProviderById(providerId: string): Promise<Provider | undefined> {
  try {
    if (!providerId || typeof providerId !== 'string') {
      logger.warn('Invalid provider ID parameter', { providerId })
      return undefined
    }

    const providers = await getAvailableProviders()
    const provider = providers.find((p: Provider) => p.id === providerId)

    if (!provider) {
      logger.warn('Provider not found by ID', {
        providerId,
        available: providers.map((p) => p.id)
      })
      return undefined
    }

    logger.debug('Provider found by ID', { providerId })
    return provider
  } catch (error: any) {
    logger.error('Failed to get provider by ID', { error, providerId })
    return undefined
  }
}

export function validateProvider(provider: Provider): boolean {
  try {
    if (!provider) {
      return false
    }

    // Check required fields
    if (!provider.id || !provider.type || !provider.apiKey || !provider.apiHost) {
      logger.warn('Provider missing required fields', {
        id: !!provider.id,
        type: !!provider.type,
        apiKey: !!provider.apiKey,
        apiHost: !!provider.apiHost
      })
      return false
    }

    // Check if provider is enabled
    if (!provider.enabled) {
      logger.debug('Provider is disabled', { providerId: provider.id })
      return false
    }

    // Support OpenAI and Anthropic type providers
    if (provider.type !== 'openai' && provider.type !== 'anthropic') {
      logger.debug('Provider type not supported', {
        providerId: provider.id,
        providerType: provider.type
      })
      return false
    }

    return true
  } catch (error: any) {
    logger.error('Error validating provider', {
      error,
      providerId: provider?.id
    })
    return false
  }
}

const supportsAnthropicEndpoint = (m: Model): boolean =>
  m.endpoint_type === 'anthropic' || m.supported_endpoint_types?.includes('anthropic') === true

export const getProviderAnthropicModelChecker = (providerId: string): ((m: Model) => boolean) => {
  switch (providerId) {
    case 'cherryin':
    case 'new-api':
      // Both are OpenAI-compatible aggregators that may expose Anthropic-protocol models.
      // Auto-fetched models declare `supported_endpoint_types`; manually added or older
      // entries fall back to the legacy `endpoint_type === 'anthropic'` flag.
      return supportsAnthropicEndpoint
    case 'silicon':
      return (m: Model) => isSiliconAnthropicCompatibleModel(m.id)
    default:
      // allow all models when checker not configured (aihubmix, ollama, etc.)
      return () => true
  }
}
