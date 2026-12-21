/**
 * 本地降级模型 provider 纯函数（f44 F44-A3）。
 *
 * 语义：无标准 provider 时，把「随包本地 Q3_K_M 模型」注入为普通 OpenAI 兼容 provider，
 * 供 chatbox / eureka 共用；有标准 provider 时一律不抢占。
 *
 * 本文件只含纯函数，不做 IO / dispatch，便于 jsdom 单测与红先证。
 */
import type { Model, Provider } from '@renderer/types'

export const EUREKA_LOCAL_PROVIDER_ID = 'eureka-local'
export const EUREKA_LOCAL_MODEL_ID = 'qwen2.5-0.5b-instruct-q3_k_m'
export const EUREKA_LOCAL_PROVIDER_NAME = 'Eureka Local (Degraded)'
/** 本地 llama-server 走 OpenAI 兼容端点，apiKey 仅为占位（服务端不校验）。 */
export const EUREKA_LOCAL_API_KEY = 'dummy'
export const EUREKA_LOCAL_MODEL_REF = `${EUREKA_LOCAL_PROVIDER_ID}:${EUREKA_LOCAL_MODEL_ID}`

/** 本地模型推理后端（GPU 优先 CUDA→Vulkan→CPU，未知时 unknown）。 */
export type EurekaLocalBackend = 'cuda' | 'vulkan' | 'cpu' | 'unknown'

/** 由端口拼出 OpenAI 兼容 base URL（apiHost）。 */
export function buildEurekaLocalBaseUrl(port: number): string {
  return `http://127.0.0.1:${port}/v1`
}

/**
 * 是否已配置「标准 provider」。
 *
 * 标准 provider = 已启用 + 不是本地降级 provider + （有非空 apiKey 或 ollama 类型）。
 * 排除 eureka-local，避免「本地降级 provider 自己把自己算成标准 provider」。
 */
export function isStandardProviderConfigured(
  providers: readonly Provider[] | null | undefined
): boolean {
  if (!Array.isArray(providers)) return false
  return providers.some((provider) => {
    if (!provider || provider.enabled !== true) return false
    if (provider.id === EUREKA_LOCAL_PROVIDER_ID) return false
    const hasApiKey = typeof provider.apiKey === 'string' && provider.apiKey.trim().length > 0
    return hasApiKey || provider.type === 'ollama'
  })
}

/**
 * 是否处于「本地纯对话降级态」：无标准 provider 且本地服务 running。
 *
 * 与主进程 `isDegradedProviderState` 同语义（配置面判定）：有 provider 但 API 故障
 * （key/网络/超时/503）不会触发降级。
 */
export function isDegradedLocalModel(
  providers: readonly Provider[] | null | undefined,
  running: boolean | null | undefined
): boolean {
  return !isStandardProviderConfigured(providers) && running === true
}

/** 构造 eureka-local 的 Provider 形状（字段与现有 Provider 类型兼容）。 */
export function buildEurekaLocalProvider(baseUrl: string): Provider {
  const model: Model = {
    id: EUREKA_LOCAL_MODEL_ID,
    provider: EUREKA_LOCAL_PROVIDER_ID,
    name: EUREKA_LOCAL_PROVIDER_NAME,
    group: 'Eureka'
  }
  return {
    id: EUREKA_LOCAL_PROVIDER_ID,
    name: EUREKA_LOCAL_PROVIDER_NAME,
    type: 'openai',
    apiKey: EUREKA_LOCAL_API_KEY,
    apiHost: baseUrl,
    models: [model],
    enabled: true,
    isSystem: false
  }
}

/**
 * 决定是否把默认模型指向本地降级模型。
 *
 * - 有标准 provider → 返回 null（不抢占）。
 * - 无标准 provider 且当前默认模型为空 / 已指向本地 → 返回本地 model ref。
 * - 无标准 provider 但用户已选其他模型 → 返回 null（不抢占用户选择）。
 */
export function pickLocalDefaultModel(
  providers: readonly Provider[] | null | undefined,
  currentDefault: Model | null | undefined
): string | null {
  if (isStandardProviderConfigured(providers)) return null
  if (!currentDefault || !currentDefault.id) return EUREKA_LOCAL_MODEL_REF
  const currentRef = `${currentDefault.provider}:${currentDefault.id}`
  return currentRef === EUREKA_LOCAL_MODEL_REF ? EUREKA_LOCAL_MODEL_REF : null
}

/** 后端名 → 归一化 mode（横幅机判锚使用）。 */
export function mapBackendToMode(backend: string | null | undefined): EurekaLocalBackend {
  const normalized = (backend ?? '').toLowerCase()
  if (normalized === 'cuda') return 'cuda'
  if (normalized === 'vulkan') return 'vulkan'
  if (normalized === 'cpu') return 'cpu'
  return 'unknown'
}
