/**
 * 缺陷 B（2026-12-04，变更档 20261204_模块0_本地provider核契约覆盖修复.md）：
 * 用户自配 provider（含本地回环 ollama/lmstudio/vLLM）在 eureka/prokaryon 态可被核解析。
 *
 * 背景：prokaryon 核只从静态 `provider_contract.json` 解析 provider，不读旧核
 * `~/.config/opencode/opencode.json`。非契约 provider 一律
 * `provider_contract_provider_missing` → 无响应（回环 IP 本身不是缺陷，已由隔离 E2E 实证）。
 *
 * 本模块把当前 Cherry 绑定的 provider 合并进核契约（**原生 `provider.id` 条目**，prokaryon 不
 * 再加 `Cherry-` 前缀）——**过渡最小单写者**（f45 V2 裁「桥 u0_provider_catalog 为契约唯一写者」，
 * 本接线与其对齐，后续收敛为单写者）。
 *
 * 约束：
 * - `entry` **绝不包含 apiKey / 任何密钥**（核按 `api_key_env` 从 env 读）。
 * - 本地回环 / keyless（ollama）/ 无 key → 复用核已注入的 `EUREKA_LOCAL_API_KEY`（dummy，本地服务忽略）。
 * - 带 key 的远端 provider → 赋 `EUREKA_PKEY_<sanitized id>`（`deepseek` 兼容
 *   `DEEPSEEK_API_KEY`），密钥写入运行时 key 覆盖文件（`syncProkaryonProviderKeys`），
 *   核按 mtime 热读，下次发消息即生效（不需重启核 / app）。
 * - 原子写（tmp + rename）+ 幂等（内容未变不写，避免核无谓热重载）。
 * - 任何异常都不得抛出阻断 invoke；**绝不打印 / 记录 key 值**。
 */
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { loggerService } from '@logger'

const logger = loggerService.withContext('ProkaryonProviderContract')

/** 核在本地 / keyless 场景已注入的 dummy key 环境变量名。 */
export const EUREKA_LOCAL_API_KEY_ENV = 'EUREKA_LOCAL_API_KEY'

/**
 * 主进程只读 IPC 通道（renderer 消费模型上下文上限；字面量常量，仿 f42/f45，
 * 不改 `packages/shared/IpcChannel.ts/.js`）。preload 以同值字面量调用。
 */
export const EUREKA_PROVIDER_LIMITS_CHANNEL = 'eureka-provider-limits:get'

/** 跳过原因（结构化，供调用方 WARN 与测试断言）。 */
export type ProkaryonProviderSkipReason =
  | 'bundled_local_kept_placeholder'
  | 'base_url_missing'
  | 'contract_path_missing'
  | 'key_env_not_applicable'

/** 模型可选上限（`limit.context` = 上下文窗口配置值；缺失=未知）。 */
export interface ProkaryonModelLimit {
  context?: number
  /** 其它 limit 兄弟键（保留式合并按原样保留；本模块不解释）。 */
  [key: string]: unknown
}

/** variants 映射（档位名 → provider 原生 options 对象；本模块只保留，不解释、不复制方言表）。 */
export type ProkaryonVariants = Record<string, Record<string, unknown>>

/** 模型 capabilities（模块i pool 生产；本模块只承载 / 保留，不解释、不伪造）。 */
export interface ProkaryonModelCapabilities {
  supported?: boolean
  levels?: string[]
  closable?: string[]
  approximate?: Record<string, boolean>
  source?: string
  /** 其它 capabilities 兄弟键（保留式合并按原样保留）。 */
  [key: string]: unknown
}

/**
 * 模型值（向后兼容）：旧形 = 字符串（provider 真实模型名）；
 * 新形 = 对象（携带上下文窗口分母与思考档位等 model 级字段）。
 * 合并时**保留**既有对象的 `variants` / `default_variant` / `capabilities` / `limit`
 * （只覆盖 model 名与 `limit.context` 的显式入参）。
 */
export type ProkaryonModelValue =
  | string
  | {
      model: string
      limit?: ProkaryonModelLimit
      variants?: ProkaryonVariants
      default_variant?: string
      capabilities?: ProkaryonModelCapabilities
      /** 其它 model 级字段（保留式合并按原样保留）。 */
      [key: string]: unknown
    }

/** 合并进核契约的 provider 条目（不含任何密钥明文）。 */
export interface ProkaryonProviderEntry {
  base_url: string
  api_key_env: string
  models: Record<string, ProkaryonModelValue>
  /**
   * 核侧传输通道：`chat`（默认，OpenAI 兼容 /chat/completions）或
   * `responses`（OpenAI /responses；内置 openai-response provider 使用）。
   * 旧契约缺省视为 `chat`，add-only 向后兼容。
   */
  api?: 'chat' | 'responses'
  /** provider 级 variants（保留式合并不得丢失）。 */
  variants?: ProkaryonVariants
  /** provider 级默认档位（保留式合并不得丢失）。 */
  default_variant?: string
  /** 未知档位策略（保留式合并不得丢失）。 */
  unknown_variant_policy?: 'strict' | 'fallback' | 'ignore'
  /** 用户自定义请求头（已规范化过滤；空时不写该字段）。 */
  headers?: Record<string, string>
  /** 其它 provider 级字段（保留式合并按原样保留）。 */
  [key: string]: unknown
}

/** 契约内某模型 ref 的上下文上限投影（未知 → null，绝不伪造）。 */
export interface ProviderLimitEntry {
  context: number | null
}

/** 主进程 → renderer 的只读分母投影（`models.<ref>.context` 缺一即 null）。 */
export interface ProviderLimitsMap {
  models: Record<string, ProviderLimitEntry>
  asOf: number
}

function isPlainRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

/** 正整数判定（上下文窗口分母）：非整数 / 非正 / 非 number → null。 */
export function toPositiveInt(value: unknown): number | null {
  if (typeof value !== 'number' || !Number.isInteger(value) || value <= 0) return null
  return value
}

/** 从模型值提取合法 `limit.context`（正整数）；非法/缺失 → null。 */
export function extractModelLimitContext(value: unknown): number | null {
  if (typeof value === 'string') return null
  if (!isPlainRecord(value)) return null
  const limit = value.limit
  if (!isPlainRecord(limit)) return null
  return toPositiveInt(limit.context)
}

/** 取模型值中的 provider 真实模型名（string 原样；对象取 `model`）。 */
function modelValueName(value: ProkaryonModelValue): string {
  return typeof value === 'string' ? value : value.model
}

/**
 * 重建单个 model 值（保留式合并）：以既有对象字段为基底（保留 `variants` /
 * `default_variant` / `capabilities` / `limit` 及其它 model 级键），只覆盖 `model` 名与
 * 显式入参的 `limit.context`（context=null 时仅移除 context 键，保留 limit 其它兄弟键）。
 * 结果仅剩 `model` 单键时回退为字符串（保持旧字符串形，向后兼容）。
 */
function rebuildModelValue(oldValue: unknown, name: string, context: number | null): ProkaryonModelValue {
  const out: Record<string, unknown> = isPlainRecord(oldValue) ? { ...oldValue } : {}
  out.model = name
  if (isPlainRecord(out.limit)) {
    const limitNext: Record<string, unknown> = { ...(out.limit as Record<string, unknown>) }
    if (context != null) limitNext.context = context
    else delete limitNext.context
    if (Object.keys(limitNext).length > 0) out.limit = limitNext
    else delete out.limit
  } else if (context != null) {
    out.limit = { context }
  } else {
    delete out.limit
  }
  const keys = Object.keys(out)
  if (keys.length === 1 && keys[0] === 'model') return name
  return out as ProkaryonModelValue
}

/** 纯函数入参的最小结构面（真实 `Provider` 结构兼容）。 */
export interface ProkaryonProviderInput {
  id: string
  apiHost: string
  apiKey?: string
  type?: string
  models?: ReadonlyArray<{ id?: string; context?: number | null } | null | undefined>
  extra_headers?: unknown
}

const HEADER_NAME_PATTERN = /^[!#$%&'*+\-.^_`|~0-9A-Za-z]+$/
const RESERVED_HEADER_NAMES: ReadonlySet<string> = new Set([
  'authorization',
  'proxy-authorization',
  'host',
  'content-length',
  'content-type',
  'transfer-encoding',
  'connection',
  'upgrade',
  'te',
  'trailer'
])

/** 规范化 GUI 自定义请求头：仅 string→string、合法 RFC token 名、非保留头、值不含 CR/LF/NUL。 */
function normalizeCustomHeaders(raw: unknown): Record<string, string> {
  const out: Record<string, string> = {}
  if (!isPlainRecord(raw)) return out
  for (const [name, value] of Object.entries(raw)) {
    if (typeof value !== 'string') continue
    if (!HEADER_NAME_PATTERN.test(name)) continue
    if (RESERVED_HEADER_NAMES.has(name.toLowerCase())) continue
    if (/[\r\n\0]/.test(value)) continue
    out[name] = value
  }
  return out
}

const LOCAL_HOSTNAMES: ReadonlySet<string> = new Set(['127.0.0.1', 'localhost', '::1', '0.0.0.0'])

/** 去除 IPv6 字面量方括号（`new URL('http://[::1]:x').hostname` → `[::1]`）。 */
function normalizeHostname(hostname: string): string {
  if (hostname.startsWith('[') && hostname.endsWith(']')) return hostname.slice(1, -1)
  return hostname
}

function isEmpty(value: string | undefined): boolean {
  return typeof value !== 'string' || value.trim() === ''
}

/** provider id → 稳定 env 变量名后缀（大写、非字母数字折叠为 `_`）。 */
export function sanitizeProviderKeyEnvSuffix(id: string): string {
  const sanitized = String(id || '')
    .toUpperCase()
    .replace(/[^A-Z0-9]+/g, '_')
    .replace(/^_+|_+$/g, '')
  return sanitized || 'PROVIDER'
}

/**
 * provider 的专属 key env 名。
 * `deepseek` 兼容保留 `DEEPSEEK_API_KEY`（既有 start_dev / 用户环境口径）；
 * 其它 provider = `EUREKA_PKEY_<sanitized id>`。
 */
export function resolveProviderKeyEnv(id: string): string {
  if (id === 'deepseek') return 'DEEPSEEK_API_KEY'
  return `EUREKA_PKEY_${sanitizeProviderKeyEnvSuffix(id)}`
}

/** key 覆盖文件路径（与核侧 `provider_keys_path` 同口径）。 */
export function resolveProkaryonProviderKeysPath(
  env: Record<string, string | undefined>,
  tmpdir: () => string = () => os.tmpdir()
): string {
  const override = env.EUREKA_PROVIDER_KEYS_PATH
  if (typeof override === 'string' && override.trim()) return override.trim()
  const rawTag = env.EUREKA_INSTANCE_TAG
  const tag = typeof rawTag === 'string' && rawTag.trim() ? rawTag.trim() : 'default'
  return path.join(tmpdir(), `eureka-provider-keys-${tag}.json`)
}

/**
 * 稳定序列化（键递归排序）——用于判定目标 providerKey 条目是否真的变化，
 * 避免每次 invoke 无谓写盘触发核热重载。
 */
export function stableStringify(value: unknown): string {
  if (value === undefined) return 'undefined'
  if (value === null || typeof value !== 'object') return JSON.stringify(value)
  if (Array.isArray(value)) return `[${value.map((item) => stableStringify(item)).join(',')}]`
  const obj = value as Record<string, unknown>
  const keys = Object.keys(obj).sort()
  return `{${keys.map((key) => `${JSON.stringify(key)}:${stableStringify(obj[key])}`).join(',')}}`
}

/**
 * 把 Cherry provider 映射为核契约条目。
 *
 * - `providerKey = provider.id`（**原生 id**，prokaryon 会话 model provider 即 `provider.id`；
 *   legacy opencode 路径也已改用原生 id；`Cherry-<id>` 仅作旧条目清理判据保留）。
 * - `eureka-local` → 跳过（保留静态动态端口占位符条目，不覆写）。
 * - `base_url` 取 `apiHost.trim()`；空/非法 → 跳过。
 * - 本地回环 / ollama / 无 apiKey → `EUREKA_LOCAL_API_KEY`（dummy）。
 * - 远端带 key → `resolveProviderKeyEnv(provider.id)`（不再跳过；key 写覆盖文件）。
 */
export function buildProkaryonProviderEntry(
  provider: ProkaryonProviderInput,
  modelId: string
): { providerKey: string; entry?: ProkaryonProviderEntry; skippedReason?: ProkaryonProviderSkipReason } {
  const providerKey = provider.id

  if (provider.id === 'eureka-local') {
    return { providerKey, skippedReason: 'bundled_local_kept_placeholder' }
  }

  const baseUrl = typeof provider.apiHost === 'string' ? provider.apiHost.trim() : ''
  if (!baseUrl) {
    return { providerKey, skippedReason: 'base_url_missing' }
  }

  let hostname: string
  try {
    hostname = normalizeHostname(new URL(baseUrl).hostname)
  } catch {
    return { providerKey, skippedReason: 'base_url_missing' }
  }

  const isLocalHost = LOCAL_HOSTNAMES.has(hostname)
  const isOllama = provider.type === 'ollama'
  const hasApiKey = !isEmpty(provider.apiKey)
  const usesDummyKey = isLocalHost || isOllama || !hasApiKey
  const apiKeyEnv = usesDummyKey ? EUREKA_LOCAL_API_KEY_ENV : resolveProviderKeyEnv(provider.id)

  const models: Record<string, ProkaryonModelValue> = {}
  for (const model of provider.models ?? []) {
    if (!model || typeof model.id !== 'string' || !model.id) continue
    const context = toPositiveInt(model.context)
    models[model.id] = context != null ? { model: model.id, limit: { context } } : model.id
  }
  if (typeof modelId === 'string' && modelId && !models[modelId]) models[modelId] = modelId

  const entry: ProkaryonProviderEntry = {
    base_url: baseUrl,
    api_key_env: apiKeyEnv,
    models,
    // 2026-12-14：内置 OpenAI provider 为 openai-response（Responses API）；核侧
    // ModelRunner 只有 chat-completions 时 gpt-6.3 等模型无法携带 function tools。
    // 显式标记传输通道；旧内核忽略未知字段，缺省仍按 chat 处理。
    api: provider.type === 'openai-response' ? 'responses' : 'chat'
  }
  const headers = normalizeCustomHeaders(provider.extra_headers)
  if (Object.keys(headers).length > 0) entry.headers = headers
  return { providerKey, entry }
}

/**
 * 把目标 providerKey 条目合并进契约：保留其它条目与顶层键逐字不变，只增/改目标条目。
 * 写入后做一次性清理：原生 key 存在时移除重复的 `Cherry-<id>` 旧条目（绝不删除无原生对应
 * 的能力）。`changed` = 合并+清理后的整个 providers 与原始 providers 的稳定序列化是否不同
 * （false 则调用方不写盘；清理也计入变化，保证一次性迁移落盘、之后幂等 false）。
 */
export function mergeProviderIntoContract(
  contract: Record<string, unknown>,
  providerKey: string,
  entry: ProkaryonProviderEntry,
  explicitLimitRefs?: ReadonlySet<string>
): { contract: Record<string, unknown>; changed: boolean } {
  const base: Record<string, unknown> =
    contract && typeof contract === 'object' && !Array.isArray(contract) ? contract : {}
  const providersRaw = base.providers
  const providers: Record<string, unknown> =
    providersRaw && typeof providersRaw === 'object' && !Array.isArray(providersRaw)
      ? (providersRaw as Record<string, unknown>)
      : {}

  // 上下文用量展示（2026-12-09）：合并时对「新旧同 ref」**保留既有限额**——
  // 人类在生效契约里为某模型补齐 `limit.context` 后，后续 Cherry provider 同步不再把它冲回字符串；
  // 日后补值无需改代码即可被 GUI/TUI 读到（缺失/非法 context 不保留、不伪造）。
  const targetOldRaw = providers[providerKey]
  const targetOld = isPlainRecord(targetOldRaw) ? targetOldRaw : undefined
  const oldModels: Record<string, unknown> =
    targetOld && isPlainRecord(targetOld.models) ? (targetOld.models as Record<string, unknown>) : {}
  // 保留式合并（2026-12-10 思考档位，R2c）：以既有 models 为基底（**只保留不删除**旧 ref /
  // 不丢 model 级字段），再逐 ref 覆盖「model 名 + 显式 limit.context」；既有
  // variants/default_variant/capabilities/limit 兄弟键原样保留，用户手写 variants 优先
  // （entry 不携带这些字段）。
  const preservedModels: Record<string, ProkaryonModelValue> = {
    ...(oldModels as Record<string, ProkaryonModelValue>)
  }
  for (const [ref, value] of Object.entries(entry.models)) {
    const name = modelValueName(value)
    const entryCtx = extractModelLimitContext(value)
    // 显式 ref 以本次入参为准（含清除=null）；非显式 ref 保留既有限额（不冲掉已存在的 context）。
    const context = entryCtx ?? (explicitLimitRefs?.has(ref) ? null : extractModelLimitContext(oldModels[ref]))
    preservedModels[ref] = rebuildModelValue(oldModels[ref], name, context)
  }
  // provider 级保留（variants/default_variant/unknown_variant_policy 等）：旧条目为基底，
  // entry 只覆盖 base_url / api_key_env / models。
  const nextEntry: ProkaryonProviderEntry = {
    ...(targetOld ?? {}),
    ...entry,
    models: preservedModels
  }
  // 用户清空 GUI 自定义头后 entry 不带 headers → 必须删除旧 headers，不得残留。
  const entryHeaders = entry.headers
  const hasEntryHeaders = isPlainRecord(entryHeaders) && Object.keys(entryHeaders).length > 0
  if (!hasEntryHeaders) delete nextEntry.headers

  const nextProviders: Record<string, unknown> = { ...providers, [providerKey]: nextEntry }
  // 一次性清理：删除重复的 `Cherry-<id>` 条目（仅当 `<id>` 作为原生 key 存在于 providers 中）。
  for (const key of Object.keys(nextProviders)) {
    if (key.startsWith('Cherry-') && Object.prototype.hasOwnProperty.call(nextProviders, key.slice(7))) {
      delete nextProviders[key]
    }
  }

  const changed = stableStringify(providers) !== stableStringify(nextProviders)
  return {
    contract: { ...base, providers: nextProviders },
    changed
  }
}

/** 可注入文件 IO（默认 node:fs；单测用内存实现，不碰真实契约）。 */
export interface ProkaryonContractIO {
  readFileSync(path: string, encoding: BufferEncoding): string
  writeFileSync(path: string, data: string, encoding: BufferEncoding): void
  renameSync(oldPath: string, newPath: string): void
  unlinkSync(path: string): void
}

/** 可注入日志面（默认 loggerService，仅需 warn）。 */
export interface ProkaryonContractLogger {
  warn: (message: string, meta?: Record<string, unknown>) => void
}

export interface SyncProkaryonProviderOptions {
  env?: Record<string, string | undefined>
  io?: ProkaryonContractIO
  log?: ProkaryonContractLogger
  /** 显式改写的模型 ref：这些 ref 以本次入参为准（允许清除 context），其余保留既有限额。 */
  explicitLimitRefs?: ReadonlySet<string>
}

export interface SyncProkaryonProviderResult {
  ok: boolean
  changed: boolean
  skippedReason?: ProkaryonProviderSkipReason
  error?: string
}

/** key 覆盖文件同步结果（`changed` = 文件内容是否实际变化）。 */
export interface SyncProkaryonProviderKeysResult {
  ok: boolean
  changed: boolean
  skippedReason?: ProkaryonProviderSkipReason
  error?: string
}

const defaultIO: ProkaryonContractIO = {
  readFileSync: (path, encoding) => fs.readFileSync(path, encoding),
  writeFileSync: (path, data, encoding) => fs.writeFileSync(path, data, encoding),
  renameSync: (oldPath, newPath) => fs.renameSync(oldPath, newPath),
  unlinkSync: (path) => fs.unlinkSync(path)
}

function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : String(error)
}

/**
 * 读取现有核契约 → 合并目标 provider 条目 → 变化时原子写。
 *
 * - 契约路径取 `env.EUREKA_PROVIDER_CONTRACT`；缺失 → `skippedReason='contract_path_missing'`（不抛）。
 * - 缺失/坏 JSON → 视为 `{ providers: {} }` 并 WARN。
 * - 写盘失败 → `{ ok:false, error }`；任何异常都不抛出（不阻断 invoke）。
 */
export function syncProkaryonProviderContract(
  provider: ProkaryonProviderInput,
  modelId: string,
  opts: SyncProkaryonProviderOptions = {}
): SyncProkaryonProviderResult {
  const env = opts.env ?? process.env
  const io = opts.io ?? defaultIO
  const log = opts.log ?? logger

  const rawPath = env.EUREKA_PROVIDER_CONTRACT
  const contractPath = typeof rawPath === 'string' ? rawPath.trim() : ''
  if (!contractPath) {
    return { ok: false, changed: false, skippedReason: 'contract_path_missing' }
  }

  const built = buildProkaryonProviderEntry(provider, modelId)
  if (built.skippedReason || !built.entry) {
    log.warn('Eureka prokaryon provider contract entry skipped', {
      providerId: provider.id,
      modelId,
      skippedReason: built.skippedReason,
      contractPath
    })
    return { ok: false, changed: false, skippedReason: built.skippedReason }
  }

  try {
    let contract: Record<string, unknown> = { providers: {} }
    try {
      const parsed = JSON.parse(io.readFileSync(contractPath, 'utf8'))
      if (parsed && typeof parsed === 'object' && !Array.isArray(parsed)) {
        contract = parsed as Record<string, unknown>
      } else {
        log.warn('Eureka prokaryon provider contract has invalid shape; starting fresh', { contractPath })
      }
    } catch (error) {
      log.warn('Eureka prokaryon provider contract unreadable/bad JSON; starting fresh', {
        contractPath,
        error: errorMessage(error)
      })
    }

    const { contract: merged, changed } = mergeProviderIntoContract(
      contract,
      built.providerKey,
      built.entry,
      opts.explicitLimitRefs
    )
    if (!changed) {
      return { ok: true, changed: false }
    }

    const tmpPath = `${contractPath}.tmp`
    try {
      io.writeFileSync(tmpPath, JSON.stringify(merged, null, 2), 'utf8')
      io.renameSync(tmpPath, contractPath)
    } catch (error) {
      // 落盘失败：清理可能残留的 tmp，返回结构化失败（绝不抛出）。
      try {
        io.unlinkSync(tmpPath)
      } catch {
        /* tmp 不存在或清理失败均可忽略 */
      }
      return { ok: false, changed: false, error: errorMessage(error) }
    }

    return { ok: true, changed: true }
  } catch (error) {
    return { ok: false, changed: false, error: errorMessage(error) }
  }
}

/**
 * 便捷函数（供 IPC）：把目标模型的 `context` 并入核契约。
 * - 克隆 provider 使目标模型 context=该值（合法正整数；否则视为清除=null）；
 * - 传 `explicitLimitRefs = new Set([modelId])`，仅该 ref 以本次入参为准，其余保留既有限额。
 * 任何异常不抛出（沿用 sync 的结构化结果）。
 */
export function syncModelContextLimit(
  provider: ProkaryonProviderInput,
  modelId: string,
  context: number | null,
  opts: SyncProkaryonProviderOptions = {}
): SyncProkaryonProviderResult {
  const normalized = toPositiveInt(context)
  const models = (provider.models ?? []).map((model) =>
    model && model.id === modelId ? { ...model, context: normalized } : model
  )
  if (!models.some((model) => model && model.id === modelId)) {
    models.push({ id: modelId, context: normalized })
  }
  const cloned: ProkaryonProviderInput = { ...provider, models }
  return syncProkaryonProviderContract(cloned, modelId, {
    ...opts,
    explicitLimitRefs: new Set([modelId])
  })
}

/**
 * 把 provider 的密钥写入核 key 覆盖文件（`EUREKA_PKEY_<id>` / `DEEPSEEK_API_KEY`）。
 *
 * - 远端带 key → 写入 / 更新；本地 / keyless → 删除该 provider 的旧 key（防 stale）。
 * - 读-合并-原子写（tmp+rename）+ 幂等（内容未变不写）；坏 JSON 视为 `{}` 起新。
 * - 任何异常都不抛出；**key 值绝不进日志 / 返回值**。
 */
export function syncProkaryonProviderKeys(
  provider: ProkaryonProviderInput,
  modelId: string,
  opts: SyncProkaryonProviderOptions = {}
): SyncProkaryonProviderKeysResult {
  const env = opts.env ?? process.env
  const io = opts.io ?? defaultIO
  const log = opts.log ?? logger

  const built = buildProkaryonProviderEntry(provider, modelId)
  if (built.skippedReason || !built.entry) {
    return { ok: false, changed: false, skippedReason: built.skippedReason }
  }

  const envName = built.entry.api_key_env
  const apiKey = typeof provider.apiKey === 'string' ? provider.apiKey.trim() : ''
  const targetKeyEnv = envName !== EUREKA_LOCAL_API_KEY_ENV ? envName : resolveProviderKeyEnv(provider.id)
  const shouldSet = envName !== EUREKA_LOCAL_API_KEY_ENV && apiKey !== ''
  const keysPath = resolveProkaryonProviderKeysPath(env)

  try {
    const keys: Record<string, string> = {}
    try {
      const parsed = JSON.parse(io.readFileSync(keysPath, 'utf8'))
      if (parsed && typeof parsed === 'object' && !Array.isArray(parsed)) {
        for (const [key, value] of Object.entries(parsed as Record<string, unknown>)) {
          if (typeof value === 'string') keys[key] = value
        }
      } else {
        log.warn('Eureka prokaryon provider keys has invalid shape; starting fresh', { keysPath })
      }
    } catch (error) {
      const code = (error as NodeJS.ErrnoException | undefined)?.code
      if (code !== 'ENOENT') {
        log.warn('Eureka prokaryon provider keys unreadable/bad JSON; starting fresh', {
          keysPath,
          error: errorMessage(error)
        })
      }
    }

    const next: Record<string, string> = { ...keys }
    if (shouldSet) {
      next[envName] = apiKey
    } else {
      delete next[targetKeyEnv]
      if (envName !== EUREKA_LOCAL_API_KEY_ENV) delete next[envName]
    }

    if (stableStringify(next) === stableStringify(keys)) {
      return { ok: true, changed: false }
    }

    const tmpPath = `${keysPath}.tmp`
    try {
      io.writeFileSync(tmpPath, JSON.stringify(next, null, 2), 'utf8')
      io.renameSync(tmpPath, keysPath)
    } catch (error) {
      try {
        io.unlinkSync(tmpPath)
      } catch {
        /* tmp 不存在或清理失败均可忽略 */
      }
      return { ok: false, changed: false, error: errorMessage(error) }
    }

    return { ok: true, changed: true }
  } catch (error) {
    return { ok: false, changed: false, error: errorMessage(error) }
  }
}

/** 取首个非空 model id（无则回退默认搜索模型名）。 */
function pickFirstModelId(provider: ProkaryonProviderInput): string {
  for (const model of provider.models ?? []) {
    if (model && typeof model.id === 'string' && model.id.trim()) return model.id.trim()
  }
  return ''
}

/** 官方 DeepSeek hostname 判定（`deepseek.com` 或 `*.deepseek.com`）。 */
function isDeepSeekHost(apiHost: unknown): boolean {
  if (typeof apiHost !== 'string' || !apiHost.trim()) return false
  try {
    const hostname = normalizeHostname(new URL(apiHost.trim()).hostname).toLowerCase()
    return hostname === 'deepseek.com' || hostname.endsWith('.deepseek.com')
  } catch {
    return false
  }
}

/**
 * 是否为官方 DeepSeek provider：`id.toLowerCase() === 'deepseek'` 或 `apiHost`
 * hostname 为 `deepseek.com` / `*.deepseek.com`（自定义 id + 官方 host 也算）。
 * 非官方 DeepSeek 兼容服务（opencode-go / minimax / 代理）不匹配。
 */
export function isDeepSeekSearchProvider(provider: {
  id?: unknown
  apiHost?: unknown
}): boolean {
  const id = typeof provider.id === 'string' ? provider.id.trim().toLowerCase() : ''
  if (id === 'deepseek') return true
  return isDeepSeekHost(provider.apiHost)
}

export interface SyncProkaryonSearchProvidersResult {
  ok: boolean
  changed: boolean
  matchedProviderIds: string[]
  syncedProviderIds: string[]
  skippedProviderIds: string[]
  errors: string[]
}

/**
 * 搜索 Key 同步（1.0.0-e 实机修复）：把 `getAvailableProviders()` 中所有官方
 * DeepSeek provider（即使不是当前会话绑定的模型 provider）合并进核契约 + key 覆盖文件，
 * 使 DeepSeek 搜索/抓取的 key 解析在 prokaryon 态可用。
 *
 * - 匹配 `isDeepSeekSearchProvider`；仍校验 apiKey 非空 + apiHost 为合法 URL，不满足跳过。
 * - 每个匹配 provider 用首个 model id（无则 `deepseek-flash`）调
 *   `syncProkaryonProviderContract` + `syncProkaryonProviderKeys`（沿用 env/io/log 注入、
 *   幂等、原子写）。
 * - 返回结构化结果（providerIds / ok / changed / errors），**不含任何 key 明文**；
 *   任何异常不抛出（fail-open）。
 */
export function syncProkaryonSearchProviderKeys(
  providers: ReadonlyArray<ProkaryonProviderInput>,
  opts: SyncProkaryonProviderOptions = {}
): SyncProkaryonSearchProvidersResult {
  const log = opts.log ?? logger
  const matchedProviderIds: string[] = []
  const syncedProviderIds: string[] = []
  const skippedProviderIds: string[] = []
  const errors: string[] = []
  let changed = false
  let ok = true

  for (const provider of providers ?? []) {
    if (!provider || !isDeepSeekSearchProvider(provider)) continue
    const providerId = typeof provider.id === 'string' ? provider.id : ''
    matchedProviderIds.push(providerId)

    const apiKey = typeof provider.apiKey === 'string' ? provider.apiKey.trim() : ''
    let validUrl = false
    try {
      if (typeof provider.apiHost === 'string' && provider.apiHost.trim()) {
        new URL(provider.apiHost.trim())
        validUrl = true
      }
    } catch {
      validUrl = false
    }
    if (!apiKey || !validUrl) {
      skippedProviderIds.push(providerId)
      continue
    }

    const modelId = pickFirstModelId(provider) || 'deepseek-flash'
    const contractResult = syncProkaryonProviderContract(provider, modelId, opts)
    const keysResult = syncProkaryonProviderKeys(provider, modelId, opts)
    syncedProviderIds.push(providerId)
    changed = changed || contractResult.changed || keysResult.changed
    if (!contractResult.ok) {
      ok = false
      errors.push(`contract:${providerId}:${contractResult.skippedReason ?? contractResult.error ?? 'failed'}`)
    }
    if (!keysResult.ok) {
      ok = false
      errors.push(`keys:${providerId}:${keysResult.skippedReason ?? keysResult.error ?? 'failed'}`)
    }
    if (!contractResult.ok || !keysResult.ok) {
      log.warn('Eureka prokaryon DeepSeek search provider sync skipped/failed', {
        providerId,
        modelId,
        contractSkippedReason: contractResult.skippedReason,
        contractError: contractResult.error,
        keysSkippedReason: keysResult.skippedReason,
        keysError: keysResult.error
      })
    }
  }

  return { ok, changed, matchedProviderIds, syncedProviderIds, skippedProviderIds, errors }
}

/**
 * 从契约对象投影各模型 ref 的上下文上限（`providers.*.models.<ref>.limit.context`）。
 * 合法正整数 → 数值；字符串 / 无 limit / 非法 → null（不伪造）。
 */
export function readProkaryonProviderLimits(contract: unknown): { models: Record<string, ProviderLimitEntry> } {
  const models: Record<string, ProviderLimitEntry> = {}
  if (!isPlainRecord(contract)) return { models }
  const providers = contract.providers
  if (!isPlainRecord(providers)) return { models }
  for (const [providerKey, provider] of Object.entries(providers)) {
    if (!isPlainRecord(provider)) continue
    const providerModels = provider.models
    if (!isPlainRecord(providerModels)) continue
    for (const [ref, value] of Object.entries(providerModels)) {
      const context = extractModelLimitContext(value)
      // 2026-12-11 复合键（additive，向后兼容）：同时投影 `provider:model` 与裸 `model` 键，
      // 供 renderer 按「消息自身 provider+model」优先解析分母（多 provider 同名 model 不串）。
      models[ref] = { context }
      if (providerKey) models[`${providerKey}:${ref}`] = { context }
    }
  }
  return { models }
}

/**
 * 从生效 provider 契约文件读取各模型上下文上限（主进程只读出口；renderer 经 IPC 消费）。
 * `EUREKA_PROVIDER_CONTRACT` 缺失 / 文件不可读 / 坏 JSON → 空表（不抛、不伪造）。
 */
export function readEffectiveProviderLimits(
  env: Record<string, string | undefined> = process.env,
  io: Pick<ProkaryonContractIO, 'readFileSync'> = defaultIO
): ProviderLimitsMap {
  const asOf = Date.now()
  const rawPath = env.EUREKA_PROVIDER_CONTRACT
  const contractPath = typeof rawPath === 'string' ? rawPath.trim() : ''
  if (!contractPath) return { models: {}, asOf }
  try {
    const parsed: unknown = JSON.parse(io.readFileSync(contractPath, 'utf8'))
    const { models } = readProkaryonProviderLimits(parsed)
    return { models, asOf }
  } catch {
    return { models: {}, asOf }
  }
}