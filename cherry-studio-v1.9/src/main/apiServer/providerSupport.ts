import type { Provider, ProviderType } from '@types'

/**
 * API server 可列举 / 可解析的 Cherry provider 类型。
 *
 * - `openai-response`：内置 OpenAI provider 的类型（见 renderer `config/providers.ts`）。
 *   核侧 `buildKernelProviderConfig` 已把它映射到 `@ai-sdk/openai`，eureka 会话需要它出现在
 *   `/v1/models` 与 `getAvailableProviders()` 中，否则模型选择器看不到、会话 provider 同步失败。
 *   注意：`/v1/chat/completions` 路由自身仍只接受 `type === 'openai'`，本白名单不放宽聊天转发。
 */
export const SUPPORTED_API_SERVER_PROVIDER_TYPES: readonly ProviderType[] = [
  'openai',
  'openai-response',
  'anthropic',
  'ollama',
  'new-api'
]

/** provider 是否属于 API server 的可列举/可解析集合（要求已启用）。 */
export function isSupportedApiServerProvider(
  provider: Pick<Provider, 'enabled' | 'type'> | null | undefined
): boolean {
  if (!provider || provider.enabled !== true) return false
  return (SUPPORTED_API_SERVER_PROVIDER_TYPES as readonly string[]).includes(provider.type)
}
