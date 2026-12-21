/**
 * f45 P10 · 自定义代理真实数据层。
 *
 * 数据链路（J2 唯一写者）：renderer → `window.api.eurekaAgents.*`（P12 主进程薄客户端）
 *   → 桥 `/api/agent*` → 核 `AgentRegistry` → `.eureka/agents/<id>.md`。
 *
 * 三个写 hook（`useUpsertCustomAgent` / `useDeleteCustomAgent`）成功后经模块级
 * invalidation 通知所有挂载中的 `useCustomAgents` 重新拉取清单（= reload）。
 *
 * 失败语义（J5 fail-loud）：列表 / 工具失败记录 error，不静默假绿；工具列表为空且错误可见。
 */
import { useProviders } from '@renderer/hooks/useProvider'
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { stringify as stringifyYaml } from 'yaml'

import {
  type AgentCatalog,
  type CustomAgent,
  type CustomAgentMode,
  createEmptyCustomAgent,
  type EurekaAgentIpcEnvelope,
  type EurekaAgentRecord,
  type EurekaAgentScanError,
  type ProviderCatalogEntry,
  type SelectOption
} from './types'

const errText = (error: unknown): string => (error instanceof Error ? error.message : String(error))

/** 把 provider catalog 的 `models` 值归一到 ref 字符串数组（兼容 string[] 与 dict/对象元素）。 */
const toModelRef = (value: unknown): string | null => {
  if (typeof value === 'string') return value.trim() || null
  if (value && typeof value === 'object') {
    const obj = value as Record<string, unknown>
    for (const key of ['ref', 'id', 'name', 'model', 'provider_model', 'providerModel']) {
      const candidate = obj[key]
      if (typeof candidate === 'string' && candidate.trim()) return candidate.trim()
    }
  }
  return null
}

const asModelRefs = (value: unknown): string[] => {
  if (Array.isArray(value)) {
    return value.map(toModelRef).filter((item): item is string => item !== null)
  }
  if (value && typeof value === 'object') {
    // 契约 dict 形：key 即 ref。
    return Object.keys(value as Record<string, unknown>)
  }
  return []
}

const asVariantNames = (value: unknown): string[] => {
  if (Array.isArray(value)) {
    return value.filter((item): item is string => typeof item === 'string' && item.trim() !== '')
  }
  if (value && typeof value === 'object') {
    // 契约 dict 形：key 即 variant 名。
    return Object.keys(value as Record<string, unknown>)
  }
  return []
}

/** 归一 `provider catalog` 为 `Record<providerId, ProviderCatalogEntry>`（形态容错，缺省不伪造）。 */
export const normalizeProviderCatalog = (raw: unknown): Record<string, ProviderCatalogEntry> => {
  if (!raw || typeof raw !== 'object') return {}
  const source = raw as Record<string, unknown>
  const providers: Record<string, ProviderCatalogEntry> = {}
  for (const [providerId, entry] of Object.entries(source)) {
    if (!entry || typeof entry !== 'object') continue
    const obj = entry as Record<string, unknown>
    providers[providerId] = {
      models: asModelRefs(obj.models),
      variants: asVariantNames(obj.variants),
      default_variant: typeof obj.default_variant === 'string' ? obj.default_variant : null,
      unknown_variant_policy:
        typeof obj.unknown_variant_policy === 'string' ? obj.unknown_variant_policy : 'fallback'
    }
  }
  return providers
}

/**
 * 解析 model 引用所属 provider（`provider/model` 或 `provider:model`；裸 model 遍历 catalog
 * 找唯一/首个匹配）。解析不出返回 null（→ 仅 provider 默认档位）。
 */
export const resolveProviderForModel = (
  providers: Record<string, ProviderCatalogEntry>,
  model: string
): string | null => {
  const text = (model ?? '').trim()
  if (!text) return null
  const hasColon = text.includes(':')
  const hasSlash = text.includes('/')
  if (hasColon || hasSlash) {
    const sep = hasColon ? ':' : '/'
    const provider = text.slice(0, text.indexOf(sep)).trim()
    return provider && providers[provider] ? provider : null
  }
  for (const [providerId, entry] of Object.entries(providers)) {
    if (entry.models.includes(text)) return providerId
  }
  return null
}

/**
 * 按 model 派生档位选项：`[{value:'', label:''}, ...variants]`；无 variants 只返回 `''`。
 * 标签为空串时由抽屉对 `''` 渲染 i18n「provider 默认」。
 */
export const buildVariantOptionsForModel = (
  providers: Record<string, ProviderCatalogEntry>,
  model: string
): SelectOption[] => {
  const providerDefault: SelectOption = { value: '', label: '' }
  const providerId = resolveProviderForModel(providers, model)
  if (!providerId) return [providerDefault]
  const variants = providers[providerId]?.variants ?? []
  if (variants.length === 0) return [providerDefault]
  return [providerDefault, ...variants.map((variant) => ({ value: variant, label: variant }))]
}

const normalizeMode = (mode: string | undefined): CustomAgentMode => {
  if (mode === 'subagent' || mode === 'all' || mode === 'primary') return mode
  return 'primary'
}

/** GUI 管理的字段：不得进入 raw_frontmatter（F2）。 */
const MANAGED_FIELDS = new Set([
  'id',
  'file',
  'prompt',
  'description',
  'mode',
  'model',
  'variant',
  'eureka'
])

/**
 * 收集本 UI 不管理的 frontmatter（F2），防止编辑时丢弃核已知字段：
 * temperature / top_p / steps / hidden / color / permission + record.extra 未知键。
 * 仅收有意义的值（避免给原本没有这些键的 md 平白写入默认值）。
 */
const collectRawFrontmatter = (record: EurekaAgentRecord): Record<string, unknown> => {
  const raw: Record<string, unknown> = {}
  if (typeof record.temperature === 'number') raw.temperature = record.temperature
  if (typeof record.top_p === 'number') raw.top_p = record.top_p
  if (typeof record.steps === 'number') raw.steps = record.steps
  if (record.hidden === true) raw.hidden = true
  if (typeof record.color === 'string' && record.color.trim()) raw.color = record.color
  if (record.permission && Object.keys(record.permission).length > 0) {
    raw.permission = { ...record.permission }
  }
  for (const [key, value] of Object.entries(record.extra ?? {})) {
    if (!MANAGED_FIELDS.has(key)) raw[key] = value
  }
  return raw
}

/** record（核 md 投影）→ CustomAgent。lock_model = eureka.lock_model || eureka.lock_variant。 */
export const recordToCustomAgent = (record: EurekaAgentRecord): CustomAgent => ({
  id: record.id,
  description: record.description ?? '',
  prompt: record.prompt ?? '',
  mode: normalizeMode(record.mode),
  lock_model: Boolean(record.eureka?.lock_model || record.eureka?.lock_variant),
  model: record.model ?? '',
  variant: record.variant ?? '',
  restrict_tools: Boolean(record.eureka?.restrict_tools),
  allowed_tools: Array.isArray(record.eureka?.allowed_tools) ? [...record.eureka.allowed_tools] : [],
  raw_frontmatter: collectRawFrontmatter(record)
})

/**
 * CustomAgent → md content（可 round-trip）。
 *
 * - 先铺 `raw_frontmatter`（保留 temperature/top_p/steps/hidden/color/permission/extra），
 *   再用 GUI 管理字段覆盖；id/file/prompt 永不写入 frontmatter（id 由文件名决定）；
 * - model / variant 仅在 lock_model 且有值时写出；
 * - eureka.lock_variant 仅在 lock_model 且有 variant 时写出（锁模型 + 空 variant → false，
 *   走 provider 默认档位；本 UI 不单列档位锁）；
 * - allowed_tools 仅在 restrict_tools 时写出，否则显式 []。
 */
export const customAgentToMarkdown = (agent: CustomAgent): string => {
  const frontmatter: Record<string, unknown> = { ...(agent.raw_frontmatter ?? {}) }
  delete frontmatter.id
  delete frontmatter.file
  delete frontmatter.prompt
  // model / variant 完全由锁模型开关决定：lock 关时不从 raw 残留。
  delete frontmatter.model
  delete frontmatter.variant

  frontmatter.description = agent.description
  frontmatter.mode = agent.mode
  frontmatter.eureka = {
    lock_model: agent.lock_model,
    // 只有选中 variant 才锁 variant：锁模型 + 空 variant → false（provider 默认档位）。
    lock_variant: agent.lock_model && Boolean(agent.variant),
    restrict_tools: agent.restrict_tools,
    allowed_tools: agent.restrict_tools ? agent.allowed_tools : []
  }
  if (agent.lock_model && agent.model) frontmatter.model = agent.model
  if (agent.lock_model && agent.variant) frontmatter.variant = agent.variant
  return `---\n${stringifyYaml(frontmatter)}---\n\n${agent.prompt ?? ''}`
}

/** 模块级 reload 通知：写成功后让所有挂载中的 list hook 重新拉取（= reload）。 */
const reloadSubscribers = new Set<() => void>()
const notifyReload = (): void => {
  for (const listener of reloadSubscribers) listener()
}

export interface UseCustomAgentsResult {
  agents: CustomAgent[]
  errors: EurekaAgentScanError[]
  loading: boolean
  error: string | null
  reload: () => Promise<void>
}

/** 读取自定义代理清单（`GET /api/agent` → `{agents, errors}`）。 */
export const useCustomAgents = (): UseCustomAgentsResult => {
  const [agents, setAgents] = useState<CustomAgent[]>([])
  const [errors, setErrors] = useState<EurekaAgentScanError[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const mountedRef = useRef(true)

  const reload = useCallback(async (): Promise<void> => {
    setLoading(true)
    setError(null)
    try {
      const res = await window.api.eurekaAgents.list()
      if (!mountedRef.current) return
      if (res?.success) {
        const data = res.data as { agents?: EurekaAgentRecord[]; errors?: EurekaAgentScanError[] } | undefined
        setAgents((data?.agents ?? []).map(recordToCustomAgent))
        setErrors(Array.isArray(data?.errors) ? data.errors : [])
      } else {
        setError(res?.error?.message ?? 'list failed')
      }
    } catch (e) {
      if (mountedRef.current) setError(errText(e))
    } finally {
      if (mountedRef.current) setLoading(false)
    }
  }, [])

  useEffect(() => {
    mountedRef.current = true
    reloadSubscribers.add(reload)
    void reload()
    return () => {
      mountedRef.current = false
      reloadSubscribers.delete(reload)
    }
  }, [reload])

  return { agents, errors, loading, error, reload }
}

/**
 * 新建 / 更新。`isNew ? create({id,content}) : update({id,content})`，成功后通知 reload。
 * 返回原始信封，调用方可据 `success/error` 展示失败、不假成功。
 */
export const useUpsertCustomAgent = (): ((
  agent: CustomAgent,
  isNew: boolean
) => Promise<EurekaAgentIpcEnvelope>) =>
  useCallback(async (agent: CustomAgent, isNew: boolean): Promise<EurekaAgentIpcEnvelope> => {
    const id = (agent.id ?? '').trim()
    if (!id) {
      // F5：id 为空不发 IPC（fail-loud，由调用方展示错误）。
      return { success: false, status: 0, error: { code: 'agent_bad_request', message: '缺少 agent id' } }
    }
    const content = customAgentToMarkdown({ ...agent, id })
    const res = isNew
      ? await window.api.eurekaAgents.create({ id, content })
      : await window.api.eurekaAgents.update({ id, content })
    if (res?.success) notifyReload()
    return res
  }, [])

/** 删除。成功后通知 reload。 */
export const useDeleteCustomAgent = (): ((id: string) => Promise<EurekaAgentIpcEnvelope>) =>
  useCallback(async (id: string): Promise<EurekaAgentIpcEnvelope> => {
    const res = await window.api.eurekaAgents.remove(id)
    if (res?.success) notifyReload()
    return res
  }, [])

/**
 * 下拉目录：
 * - model：优先取核 `GET /api/provider/catalog`（`${provider}/${model}`，与核
 *   `_split_model_ref` 支持的落盘形态一致）；catalog 不可用时回退 `useProviders()`；
 * - tool：`window.api.eurekaAgents.tools()`；失败记录 error 且列表空（不静默假绿）；
 * - variant：由 catalog 按 model 派生（`buildVariantOptionsForModel`），不再硬编码。
 */
export const useCustomAgentCatalog = (): AgentCatalog => {
  const { providers: storeProviders } = useProviders()
  const [toolOptions, setToolOptions] = useState<SelectOption[]>([])
  const [providerCatalog, setProviderCatalog] = useState<Record<string, ProviderCatalogEntry>>({})
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [catalogError, setCatalogError] = useState<string | null>(null)

  const modelOptions = useMemo<SelectOption[]>(() => {
    const derived: SelectOption[] = []
    for (const [providerId, entry] of Object.entries(providerCatalog)) {
      for (const model of entry.models) {
        derived.push({ value: `${providerId}/${model}`, label: `${model} (${providerId})` })
      }
    }
    if (derived.length > 0) return derived
    // catalog 不可用 → 回退 provider store。
    const fallback: SelectOption[] = []
    for (const provider of storeProviders ?? []) {
      for (const model of provider.models ?? []) {
        fallback.push({
          value: `${provider.id}:${model.id}`,
          label: `${model.name || model.id} (${provider.name})`
        })
      }
    }
    return fallback
  }, [providerCatalog, storeProviders])

  useEffect(() => {
    let cancelled = false
    setLoading(true)
    setError(null)
    void (async () => {
      try {
        const res = await window.api.eurekaAgents.tools()
        if (cancelled) return
        if (res?.success) {
          const tools = (res.data as { tools?: { name: string; description: string }[] } | undefined)?.tools ?? []
          setToolOptions(tools.map((tool) => ({ value: tool.name, label: tool.name })))
        } else {
          setToolOptions([])
          setError(res?.error?.message ?? 'tools failed')
        }
      } catch (e) {
        if (!cancelled) {
          setToolOptions([])
          setError(errText(e))
        }
      } finally {
        if (!cancelled) setLoading(false)
      }
    })()
    return () => {
      cancelled = true
    }
  }, [])

  useEffect(() => {
    let cancelled = false
    setCatalogError(null)
    void (async () => {
      try {
        const api = window.api?.eurekaAgents
        if (!api?.catalog) {
          if (!cancelled) {
            setProviderCatalog({})
            setCatalogError('eurekaAgents.catalog API unavailable')
          }
          return
        }
        const res = await api.catalog()
        if (cancelled) return
        if (res?.success) {
          const data = res.data as { providers?: unknown } | undefined
          setProviderCatalog(normalizeProviderCatalog(data?.providers))
        } else {
          setProviderCatalog({})
          setCatalogError(res?.error?.message ?? 'provider catalog failed')
        }
      } catch (e) {
        if (!cancelled) {
          setProviderCatalog({})
          setCatalogError(errText(e))
        }
      }
    })()
    return () => {
      cancelled = true
    }
  }, [])

  return {
    modelOptions,
    toolOptions,
    variantOptions: buildVariantOptionsForModel(providerCatalog, ''),
    providers: providerCatalog,
    loading,
    error,
    catalogError
  }
}

/** 测试/骨架兼容：构造新草稿。 */
export const createDraft = createEmptyCustomAgent
