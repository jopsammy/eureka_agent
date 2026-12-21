/**
 * 思考档位纯映射 + 会话级持久化（2026-12-10，reasoning-level-control W3d 基础件）。
 *
 * 范围（严格受限）：
 * - **纯映射**：统一档位 `auto | off | low | medium | high | max` ↔ 会话 variant 字符串。
 *   **显式 `auto` → 字面 `'auto'`**（核据显式 auto 短路为空 options，重置会话残留档位）；
 *   其余档位以**同名** canonical 变体承载。"从未设置"由调用方经
 *   `hasStoredSessionReasoningLevel` 判定后**不携带**该字段（区别于显式 auto）。
 * - **不复制 provider 方言表**：档位 → provider 原生 options 的映射唯一真源在模块i
 *   `provider_dialects.py`；本文件绝不内联任何 provider 族 / options 对象。
 * - **会话级持久化 helper**：localStorage key `eureka:reasoningLevel:<sessionId>`；
 *   读写容错（异常 / 不可用 → 内存回退）。
 *
 * 本模块纯逻辑、无 React / 无 DOM 依赖。
 */

import type { ThinkingOption } from '@renderer/types'

/** 统一思考档位（`xhigh` 仅当 catalog 显式声明时由上层呈现，不在此基础集合）。 */
export type ReasoningLevel = 'auto' | 'off' | 'low' | 'medium' | 'high' | 'max'

/** 全档位（含 `auto`），顺序 = UI 展示顺序。 */
export const REASONING_LEVELS: readonly ReasoningLevel[] = Object.freeze([
  'auto',
  'off',
  'low',
  'medium',
  'high',
  'max'
])

/** 可下发 variant 的档位子集（不含 auto）。 */
const SELECTABLE_LEVELS: ReadonlySet<ReasoningLevel> = new Set<ReasoningLevel>([
  'off',
  'low',
  'medium',
  'high',
  'max'
])

export function isReasoningLevel(value: unknown): value is ReasoningLevel {
  return typeof value === 'string' && (REASONING_LEVELS as readonly string[]).includes(value)
}

/**
 * 统一档位 → variant 字符串。
 * - **显式 `auto` → `'auto'`**（发送；核据 raw auto 短路为空 options，重置会话残留档位）。
 * - `off|low|medium|high|max` → 同名 canonical 变体字符串。
 * - 空 / 非字符串 / 未知档位 → `null`（不发送：视为「从未设置」，沿用 provider 默认）。
 *
 * 注意：区分「显式 auto」与「从未设置」由调用方负责——调用方应先用
 * `hasStoredSessionReasoningLevel` 判定是否曾设置；未设置时**不调用**本函数/不携带字段。
 */
export function reasoningLevelToVariant(level: ReasoningLevel | string | null | undefined): string | null {
  if (typeof level !== 'string') return null
  const normalized = level.trim().toLowerCase()
  if (!normalized) return null
  if (normalized === 'auto') return 'auto'
  return SELECTABLE_LEVELS.has(normalized as ReasoningLevel) ? normalized : null
}

/**
 * variant 字符串 → 统一档位（反向）。
 * 空 / `auto` / 未知 → `auto`（无法表示的档位按「继承默认」处理，不假装成其它档）。
 */
export function variantToReasoningLevel(variant: string | null | undefined): ReasoningLevel {
  if (typeof variant !== 'string') return 'auto'
  const normalized = variant.trim().toLowerCase()
  if (!normalized || normalized === 'auto') return 'auto'
  return isReasoningLevel(normalized) ? (normalized as ReasoningLevel) : 'auto'
}

/**
 * 统一档位 → Chat `ThinkingOption`（Chatbox 非受控写回 assistant.reasoning_effort）。
 * auto→default；off→none；low/medium/high→同名；max→xhigh。
 */
export function reasoningLevelToThinkingOption(
  level: ReasoningLevel | string | null | undefined
): ThinkingOption {
  const normalized = typeof level === 'string' ? level.trim().toLowerCase() : ''
  switch (normalized) {
    case 'off':
      return 'none'
    case 'low':
      return 'low'
    case 'medium':
      return 'medium'
    case 'high':
      return 'high'
    case 'max':
      return 'xhigh'
    case 'auto':
    case 'default':
    case '':
    default:
      return 'default'
  }
}

/**
 * Chat `ThinkingOption` → 统一档位（反向）。
 * default/auto→auto；none→off；minimal→low；low/medium/high→同名；xhigh→max。
 */
export function thinkingOptionToReasoningLevel(
  option: ThinkingOption | string | null | undefined
): ReasoningLevel {
  const normalized = typeof option === 'string' ? option.trim().toLowerCase() : ''
  switch (normalized) {
    case 'none':
    case 'off':
      return 'off'
    case 'minimal':
    case 'low':
      return 'low'
    case 'medium':
      return 'medium'
    case 'high':
      return 'high'
    case 'xhigh':
    case 'max':
      return 'max'
    case 'default':
    case 'auto':
    case '':
    default:
      return 'auto'
  }
}

/** 核 catalog 的模型 capabilities（桥代理核 `/api/providers/catalog` 的脱敏投影；无 options 值）。 */
export interface ReasoningCatalogCapability {
  supported?: boolean
  levels?: string[]
  closable?: boolean
  /** level → 近似说明（存在即近似）。 */
  approximate?: Record<string, string>
}

/** 核 catalog provider 条目（只声明本模块解析所需字段；其余结构容忍存在）。 */
export interface ReasoningCatalogProvider {
  /** 该 provider 下的模型 ref 列表（用于 providerId 缺失时按模型兜底定位）。 */
  models?: string[]
  variants?: string[]
  model_variants?: Record<string, string[]>
  model_capabilities?: Record<string, ReasoningCatalogCapability>
}

/** 核 catalog 响应（`{providers: {<providerId>: {...}}}`）。 */
export interface ReasoningCatalog {
  providers?: Record<string, ReasoningCatalogProvider>
}

/** 解析结果：catalog 声明的**合法档位**（不含 auto）+ 近似 / 可关闭标注。 */
export interface ResolvedReasoningCapability {
  /** catalog 声明的合法档位（仅 off/low/medium/high/max；不含 auto）。 */
  levels: ReasoningLevel[]
  /** level → 是否近似（catalog `approximate` 命中）。 */
  approximate: Record<string, boolean>
  /** 是否可关闭（catalog `closable !== false`；false 时 off 档标「不可关闭」）。 */
  closable: boolean
  /** 来源：`fallback` = catalog 不可用时的通用档位（未读取到能力声明）；其余按 catalog。 */
  source?: 'catalog' | 'fallback' | string
}

/** catalog 不可用时的通用档位（五档；核按方言表映射，不支持时核侧回退）。 */
export const FALLBACK_REASONING_LEVELS: readonly ReasoningLevel[] = Object.freeze([
  'off',
  'low',
  'medium',
  'high',
  'max'
])

/** 构造通用 fallback capability（source='fallback'，UI 据此标注「未读取到能力声明」）。 */
export function buildFallbackReasoningCapability(): ResolvedReasoningCapability {
  return {
    levels: [...FALLBACK_REASONING_LEVELS],
    approximate: {},
    closable: true,
    source: 'fallback'
  }
}

/** 把 catalog 原始档位名归一/过滤到统一可选档位（去重、小写；剔除 auto/xhigh/未知）。 */
function normalizeCatalogLevels(raw: unknown): ReasoningLevel[] {
  if (!Array.isArray(raw)) return []
  const out: ReasoningLevel[] = []
  for (const item of raw) {
    if (typeof item !== 'string') continue
    const normalized = item.trim().toLowerCase()
    if (!SELECTABLE_LEVELS.has(normalized as ReasoningLevel)) continue
    if (!out.includes(normalized as ReasoningLevel)) out.push(normalized as ReasoningLevel)
  }
  return out
}

/** 从任意 model 表示归一 provider/model identity（兼容 agents.db 的字符串 model）。 */
export interface ParsedModelRef {
  providerId?: string
  modelId?: string
}

/** 非空字符串（trim 后）提取；否则 undefined。 */
function nonEmpty(value: unknown): string | undefined {
  if (typeof value !== 'string') return undefined
  const trimmed = value.trim()
  return trimmed ? trimmed : undefined
}

/**
 * 解析 model 表示为 `{ providerId?, modelId? }`（纯函数，兼容字符串 / 对象）。
 * - 字符串 `provider:model` 或 `provider/model` → 拆分为 provider + model；
 * - 裸 `model` → 仅 `{ modelId }`；
 * - 对象 `{ provider?, id? }` / `{ provider?, model? }` → 归一；
 * - 空 / 非法 → `{}`。
 */
export function parseModelRef(model: unknown): ParsedModelRef {
  if (typeof model === 'string') {
    const raw = model.trim()
    if (!raw || /^[:/]+$/.test(raw)) return {}
    const sepIndex = raw.indexOf(':') >= 0 ? raw.indexOf(':') : raw.indexOf('/')
    if (sepIndex > 0) {
      const providerId = nonEmpty(raw.slice(0, sepIndex))
      const modelId = nonEmpty(raw.slice(sepIndex + 1))
      return {
        ...(providerId ? { providerId } : {}),
        ...(modelId ? { modelId } : {})
      }
    }
    return { modelId: raw }
  }
  if (model && typeof model === 'object' && !Array.isArray(model)) {
    const obj = model as { provider?: unknown; id?: unknown; model?: unknown }
    const providerId = nonEmpty(obj.provider)
    const modelId = nonEmpty(obj.id) ?? nonEmpty(obj.model)
    return {
      ...(providerId ? { providerId } : {}),
      ...(modelId ? { modelId } : {})
    }
  }
  return {}
}

/**
 * 从核 catalog 解析某 provider/model 的合法思考档位（W3c 纯逻辑核心）。
 *
 * 规则：
 * - 来源优先级：`model_capabilities[modelId].levels` > `model_variants[modelId]` > `provider.variants`；
 * - **providerId 缺失/未命中**：按 `modelId` 遍历 `catalog.providers` 兜底定位——
 *   命中 `model_capabilities[modelId]` / `model_variants[modelId]` / `models` 含该 ref 的 provider；
 *   **唯一命中**才采用，多个命中 / 零命中 → `null`（不猜）；
 * - `supported === false` / catalog 不可达（null）/ 无任何合法 levels → `null`
 *   （**控件隐藏，禁止回退静态六档**）；
 * - `approximate[level]` 命中 = 近似；`closable === false` = 不可关闭（UI 对 off 档标注）。
 * 不复制任何 provider 方言 / options 值。
 */
export function resolveReasoningCapability(
  catalog: ReasoningCatalog | null | undefined,
  providerId: string | null | undefined,
  modelId: string | null | undefined
): ResolvedReasoningCapability | null {
  if (!catalog || !catalog.providers) return null
  if (typeof modelId !== 'string' || !modelId) return null

  let provider: ReasoningCatalogProvider | undefined =
    typeof providerId === 'string' && providerId ? catalog.providers[providerId] : undefined

  if (!provider) {
    // providerId 缺失/未命中 → 按 modelId 兜底；唯一命中才采用（防多 provider 同 ref 时瞎猜）。
    const matches: ReasoningCatalogProvider[] = []
    for (const candidate of Object.values(catalog.providers)) {
      if (!candidate) continue
      const hasCapability =
        candidate.model_capabilities && Object.prototype.hasOwnProperty.call(candidate.model_capabilities, modelId)
      const hasModelVariant =
        candidate.model_variants && Object.prototype.hasOwnProperty.call(candidate.model_variants, modelId)
      const inModels = Array.isArray(candidate.models) && candidate.models.includes(modelId)
      if (hasCapability || hasModelVariant || inModels) matches.push(candidate)
    }
    if (matches.length !== 1) return null
    provider = matches[0]
  }

  const capability = provider.model_capabilities?.[modelId]
  if (capability && capability.supported === false) return null

  // 已知模型校验：catalog 若枚举了 `models`，则未在其中且无 model 级数据的 ref 视为未知 → null
  // （避免把 provider 级 variants 套到契约里不存在的模型上）；`models` 缺失时容许 provider.variants 兜底。
  const hasModelLevel =
    Boolean(capability) ||
    Boolean(provider.model_variants && Object.prototype.hasOwnProperty.call(provider.model_variants, modelId))
  const modelKnown = hasModelLevel || (Array.isArray(provider.models) ? provider.models.includes(modelId) : true)
  if (!modelKnown) return null

  const modelLevels = normalizeCatalogLevels(provider.model_variants?.[modelId])
  const providerLevels = normalizeCatalogLevels(provider.variants)
  const capabilityLevels = normalizeCatalogLevels(capability?.levels)
  const levels = capabilityLevels.length > 0 ? capabilityLevels : modelLevels.length > 0 ? modelLevels : providerLevels
  if (levels.length === 0) return null

  const approximate: Record<string, boolean> = {}
  const approxRaw = capability?.approximate
  if (approxRaw && typeof approxRaw === 'object') {
    for (const key of Object.keys(approxRaw)) approximate[key] = true
  }

  return { levels, approximate, closable: capability?.closable !== false }
}

/** catalog 拉取状态（loading / 不可达 / 已就绪）。 */
export type ReasoningCatalogState = 'loading' | 'unavailable' | 'ready'

/** 思考控件可用性状态（五态；UI 据此渲染菜单或灰色灯泡，绝不空白）。 */
export type ReasoningAvailabilityStatus = 'loading' | 'ready' | 'unavailable' | 'no-model' | 'unsupported'

export interface ReasoningAvailability {
  status: ReasoningAvailabilityStatus
  /** 仅在 `status === 'ready'` 时存在。 */
  capability?: ResolvedReasoningCapability
}

/**
 * 解析思考控件可用性（纯函数）：
 * - 无 model（modelId 空）→ `no-model`（请先选择模型；仍灰）；
 * - catalog 仍在拉取 → `loading`（短暂）；
 * - catalog 不可达（拉取失败 / ready 但无对象）→ **fallback 可用态**：
 *   `status:'ready'` + 通用五档 capability（source='fallback'），**不再变灰口袋**；
 * - catalog 就绪但该模型未声明合法档位 → 同样 **fallback 可用态**（用户要求「已有模型都能控」）；
 * - catalog 就绪且有合法档位 → `ready` + 真实 capability。
 * 保留 `resolveReasoningCapability` 作为底层兼容（本函数在其上判态）。
 */
export function resolveReasoningAvailability(
  catalog: ReasoningCatalog | null | undefined,
  providerId: string | null | undefined,
  modelId: string | null | undefined,
  catalogState: ReasoningCatalogState
): ReasoningAvailability {
  if (typeof modelId !== 'string' || !modelId) return { status: 'no-model' }
  if (catalogState === 'loading') return { status: 'loading' }
  if (catalogState === 'unavailable' || !catalog) {
    return { status: 'ready', capability: buildFallbackReasoningCapability() }
  }
  const capability = resolveReasoningCapability(catalog, providerId, modelId)
  if (!capability) {
    // 有 catalog 但该模型未声明档位 → 通用 fallback（不把 UI 变成灰色口袋）。
    return { status: 'ready', capability: buildFallbackReasoningCapability() }
  }
  return { status: 'ready', capability }
}

export interface ProviderCatalogLoadOptions {
  /** 失败后额外重试次数（有界；默认 0）。总尝试 = retries + 1。 */
  retries?: number
  /** 重试间隔毫秒（默认 0）。 */
  retryDelayMs?: number
  /** 可注入 sleep（测试避免真实计时器）。 */
  sleep?: (ms: number) => Promise<void>
}

/**
 * 拉取核 provider catalog（有界重试）。`getter` 抛错或返回 null/undefined 均视为失败；
 * 最多尝试 `retries + 1` 次，全部失败 → `null`。**不无限重试**。
 * UI 侧：失败后自动重试一次（`retries: 1, retryDelayMs: 1500`），并允许手动 refresh。
 */
export async function loadProviderCatalog(
  getter: () => Promise<unknown> | unknown,
  options: ProviderCatalogLoadOptions = {}
): Promise<ReasoningCatalog | null> {
  const retries = Math.max(0, options.retries ?? 0)
  const retryDelayMs = Math.max(0, options.retryDelayMs ?? 0)
  const sleep = options.sleep ?? ((ms: number) => new Promise<void>((resolve) => setTimeout(resolve, ms)))

  for (let attempt = 0; attempt <= retries; attempt += 1) {
    try {
      const value = await getter()
      if (value != null) return value as ReasoningCatalog
    } catch {
      /* 失败 → 有界重试 */
    }
    if (attempt < retries && retryDelayMs > 0) await sleep(retryDelayMs)
  }
  return null
}

/** localStorage key 前缀（会话级隔离）。 */
export const REASONING_LEVEL_STORAGE_PREFIX = 'eureka:reasoningLevel:'

export function reasoningLevelStorageKey(sessionId: string): string {
  return `${REASONING_LEVEL_STORAGE_PREFIX}${sessionId}`
}

/** 最小 storage 面（localStorage 兼容；测试可注入替身）。 */
export interface ReasoningLevelStorage {
  getItem(key: string): string | null
  setItem(key: string, value: string): void
}

/**
 * 内存回退（localStorage 不可用 / 抛错时）。进程内按 key 保留；不持久化。
 * 注意：`storage` 参数为 `undefined` = 自动探测 `globalThis.localStorage`；
 * 显式 `null` = 强制不持久化（走内存回退，供测试与受限环境）。
 */
const memoryFallback = new Map<string, string>()

function resolveStorage(storage?: ReasoningLevelStorage | null): ReasoningLevelStorage | null {
  if (storage !== undefined) return storage
  try {
    const candidate = (globalThis as { localStorage?: ReasoningLevelStorage }).localStorage
    if (
      candidate &&
      typeof candidate.getItem === 'function' &&
      typeof candidate.setItem === 'function'
    ) {
      return candidate
    }
  } catch {
    /* storage 访问被拒 → 回退内存 */
  }
  return null
}

/** 读取会话档位（容错）：持久值与内存回退均非法 / 缺失 → `auto`。 */
export function readSessionReasoningLevel(
  sessionId: string,
  storage?: ReasoningLevelStorage | null
): ReasoningLevel {
  const key = reasoningLevelStorageKey(sessionId)
  const resolved = resolveStorage(storage)
  let stored: unknown = null
  if (resolved) {
    try {
      stored = resolved.getItem(key)
    } catch {
      stored = null
    }
  }
  if (isReasoningLevel(stored)) return stored
  const mem = memoryFallback.get(key)
  return isReasoningLevel(mem) ? mem : 'auto'
}

/**
 * 会话是否**曾经设置**过思考档位（显式 auto 也算已设置）。
 * 供调用方区分「从未设置 → 不携带 variant 字段」与「显式 auto → 携带 `variant='auto'`」。
 * 持久值与内存回退任一存在合法档位即返回 true。
 */
export function hasStoredSessionReasoningLevel(
  sessionId: string,
  storage?: ReasoningLevelStorage | null
): boolean {
  const key = reasoningLevelStorageKey(sessionId)
  const resolved = resolveStorage(storage)
  let stored: unknown = null
  if (resolved) {
    try {
      stored = resolved.getItem(key)
    } catch {
      stored = null
    }
  }
  return isReasoningLevel(stored) || isReasoningLevel(memoryFallback.get(key))
}

/** 写入会话档位（容错）：非法档位归一为 `auto`；持久写失败不抛（内存已保留）。 */
export function writeSessionReasoningLevel(
  sessionId: string,
  level: ReasoningLevel | string | null | undefined,
  storage?: ReasoningLevelStorage | null
): void {
  const key = reasoningLevelStorageKey(sessionId)
  const normalized: ReasoningLevel = isReasoningLevel(level) ? level : 'auto'
  memoryFallback.set(key, normalized)
  const resolved = resolveStorage(storage)
  if (!resolved) return
  try {
    resolved.setItem(key, normalized)
  } catch {
    /* 配额 / 拒绝 → 内存回退已覆盖 */
  }
}

/**
 * 构造随 prompt 请求下发的思考档位片段（纯逻辑，供 AgentSessionInputbar 组装请求）。
 * - 会话**从未设置** → `{}`（不携带字段 = 沿用 provider 默认）；
 * - 已设置（含**显式 auto**）→ `{ reasoningLevel: <level> }`（auto 以字面 'auto' 下发，
 *   核短路为空 options 重置残留档位）。
 *
 * 注意：调用方应在用户选择时先 `writeSessionReasoningLevel`（本函数据存储判断「是否曾设置」）。
 */
export function buildReasoningLevelRequest(
  sessionId: string,
  level: ReasoningLevel | string | null | undefined,
  storage?: ReasoningLevelStorage | null
): { reasoningLevel?: ReasoningLevel } {
  if (!hasStoredSessionReasoningLevel(sessionId, storage)) return {}
  return { reasoningLevel: isReasoningLevel(level) ? level : 'auto' }
}
