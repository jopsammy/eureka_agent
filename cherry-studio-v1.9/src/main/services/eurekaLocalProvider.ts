/**
 * f44-runtime-bundle / F44-A（A2 叶）：eureka 本地降级 provider 纯函数。
 *
 * 职责（纯函数、无 IO、无 electron）：
 * - `isStandardProviderConfigured`：判断是否存在「标准」可用的 Cherry provider。
 * - `buildEurekaLocalProvider`：把本地 llama-server 的 OpenAI 兼容端点塑造为 Provider。
 * - `withLocalProviderFallback`：**仅当无标准 provider 且本地服务 running** 时注入/更新
 *   `eureka-local`；有标准 provider 时绝不抢占、原样返回。
 *
 * 契约常量与 A1 `EurekaLocalModelService` 逐字一致（漂移由单测钉死；本模块刻意不做
 * 运行时 import，避免模块求值期把 electron / 循环依赖拉进 apiServer utils）。
 *
 * 变更档：.trae/documents/20261202_模块0_f44-runtime-bundle.md
 */
import type { Model, Provider } from '@types'

/** 与 A1 `EurekaLocalModelService` 导出的同名常量逐字一致（漂移测试见 __tests__）。 */
export const EUREKA_LOCAL_PROVIDER_ID = 'eureka-local'
export const EUREKA_LOCAL_PROVIDER_NAME = 'Eureka Local (Degraded)'
export const EUREKA_LOCAL_MODEL_ID = 'qwen2.5-0.5b-instruct-q3_k_m'
export const EUREKA_LOCAL_MODEL_NAME = 'Qwen2.5 0.5B Instruct (Q3_K_M)'

/** withLocalProviderFallback 需要的最小状态面（结构类型，避免依赖 A1 的运行时模块）。 */
export interface LocalProviderStatusLike {
  running?: boolean
  port?: number | null
}

/** 降级态强制使用的核内置会话 agent 名（纯对话旁路：零 system / 零 tools）。 */
export const EUREKA_LOCAL_CHAT_AGENT = 'local-chat'
/** 非降级态缺省 agent（旧行为）。 */
export const EUREKA_DEFAULT_AGENT = 'eureka'

interface ProviderLike {
  id: string
  enabled?: boolean
  apiKey?: string
  type?: string
}

/**
 * 是否存在「标准」provider：启用、非本地降级、且（有非空 apiKey 或 ollama 类型）。
 * ollama 本地端点通常无 apiKey，故放宽为 type==='ollama'。
 */
export function isStandardProviderConfigured(providers: ReadonlyArray<ProviderLike> | null | undefined): boolean {
  if (!providers || providers.length === 0) return false
  return providers.some((provider) => {
    if (!provider || provider.id === EUREKA_LOCAL_PROVIDER_ID) return false
    if (provider.enabled !== true) return false
    const apiKey = typeof provider.apiKey === 'string' ? provider.apiKey.trim() : ''
    return apiKey.length > 0 || provider.type === 'ollama'
  })
}

/**
 * 降级判定（主进程唯一真相源）：当且仅当「无标准 provider 且本地服务 running」。
 *
 * 关键语义：`isStandardProviderConfigured` 只看**配置面**（enabled + 非空 apiKey / ollama），
 * 不看健康度——因此「有 provider 但 API 故障（不可达 / 超时 / 503）」仍判定为标准已配置 →
 * **绝不降级、绝不静默切本地**。
 */
export function isDegradedProviderState(
  providers: ReadonlyArray<ProviderLike> | null | undefined,
  status?: LocalProviderStatusLike | null
): boolean {
  return !isStandardProviderConfigured(providers) && status?.running === true
}

/**
 * 从 provider 列表中挑选本地降级模型引用 `eureka-local:<model>`（无则 null）。
 * 语义对齐 renderer `pickLocalDefaultModel` 的「本地模型引用」，供主进程降级时强制绑定。
 */
export function pickLocalDefaultModelRef(
  providers:
    | ReadonlyArray<{ id?: string; models?: ReadonlyArray<{ id?: string; provider?: string }> }>
    | null
    | undefined
): string | null {
  if (!providers) return null
  const local = providers.find((provider) => provider?.id === EUREKA_LOCAL_PROVIDER_ID)
  if (!local) return null
  const model = (local.models ?? []).find((candidate) => !!candidate?.id)
  if (!model?.id) return null
  return `${model.provider || EUREKA_LOCAL_PROVIDER_ID}:${model.id}`
}

/**
 * 决定本回合生效的 agent（纯函数）：降级 → 强制 `local-chat`（覆盖用户所选）；
 * 非降级 → 保持 selectedAgent（trim 后非空）或回退 `eureka`（旧行为逐字节不变）。
 */
export function resolveTargetAgent(degraded: boolean, selectedAgent?: string | null): string {
  if (degraded) return EUREKA_LOCAL_CHAT_AGENT
  const trimmed = typeof selectedAgent === 'string' ? selectedAgent.trim() : ''
  return trimmed ? trimmed : EUREKA_DEFAULT_AGENT
}

/** 构造 eureka 本地降级 provider（OpenAI 兼容端点）。 */
export function buildEurekaLocalProvider(baseUrl: string): Provider {
  const model: Model = {
    id: EUREKA_LOCAL_MODEL_ID,
    provider: EUREKA_LOCAL_PROVIDER_ID,
    name: EUREKA_LOCAL_MODEL_NAME,
    group: 'Eureka'
  }
  return {
    id: EUREKA_LOCAL_PROVIDER_ID,
    name: EUREKA_LOCAL_PROVIDER_NAME,
    type: 'openai',
    apiKey: 'dummy',
    apiHost: baseUrl,
    models: [model],
    enabled: true,
    isSystem: false
  }
}

export function buildEurekaLocalBaseUrl(port: number): string {
  return `http://127.0.0.1:${port}/v1`
}

/**
 * 本地降级注入：当且仅当「无标准 provider」且「本地服务 running + 有 port」时生效。
 * - 有标准 provider → 原样返回（返回同一引用，不抢占）。
 * - 已含 `eureka-local` → 去重并更新 apiHost 到最新 baseUrl。
 * - 未运行 / 无 port → 原样返回。
 */
export function withLocalProviderFallback<T extends { id: string }>(
  providers: T[],
  status?: LocalProviderStatusLike | null
): T[] {
  const list = providers ?? []
  if (isStandardProviderConfigured(list as unknown as ProviderLike[])) return list

  const running = status?.running === true
  const port = typeof status?.port === 'number' && status.port > 0 ? status.port : null
  if (!running || port === null) return list

  const baseUrl = buildEurekaLocalBaseUrl(port)
  const existingIndex = list.findIndex((provider) => provider?.id === EUREKA_LOCAL_PROVIDER_ID)
  if (existingIndex >= 0) {
    const next = list.slice()
    next[existingIndex] = {
      ...list[existingIndex],
      apiHost: baseUrl
    } as unknown as T
    return next
  }

  const local = buildEurekaLocalProvider(baseUrl) as unknown as T
  return [...list, local]
}
