/**
 * EurekaConfigSettings — f29 设置页 eureka 区段（WP1 探测 + WP5 开关 + WP2 迁移入口）
 *
 * 定位：已授权挂载面（AGENTS §4.2.1 D 组：`SettingsPage.tsx` 仅 eureka 菜单/路由区段；
 *      本文件为 D 组列名新建文件）。三块能力：
 *      1) 工程根输入 + `EurekaProbeButton`（WP1，通道 B 已绿）；
 *      2) 运行时设置开关（WP5 / E6）：scope / migration.mode / mask.mode / initialized；
 *         写入项目级或全局级 `.eureka/config/settings.json`，读回展示生效设置；
 *      3) 迁移对话框入口（WP2）：多选 → 写 `.eureka/config/migration.json`（selection-only）。
 *
 * 边界：只读写 `.eureka/config/*.json`；不改源 `.trae`/`.opencode`；不触核；
 *      文案走 `settings.eureka.*` i18n（三语），控件语义/机判锚不变；无第三方依赖。
 * 机判锚：`data-eureka-config-*` / `data-eureka-settings-*` / `data-eureka-migration-*`。
 */
import CouncilPromptSettings from '@renderer/components/Eureka/CouncilPromptSettings'
import EurekaMigrationDialog, {
  MIGRATION_PAIR_KEYS,
  type MigrationSelection
} from '@renderer/components/Eureka/EurekaMigrationDialog'
import EurekaProbeButton from '@renderer/components/Eureka/EurekaProbeButton'
import { useTheme } from '@renderer/context/ThemeProvider'
import { Sparkles } from 'lucide-react'
import type { CSSProperties, FC, ReactNode } from 'react'
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { useInRouterContext, useLocation } from 'react-router-dom'

import { SettingContainer, SettingDescription, SettingDivider, SettingGroup, SettingTitle } from '.'
import GovernancePromptSettings from './GovernancePromptSettings'

export const EUREKA_PROBE_ROOT_STORAGE_KEY = 'eureka.probe.root'
export const EUREKA_GLOBAL_ROOT_STORAGE_KEY = 'eureka.settings.globalRoot'
export const EUREKA_SEARCH_SETTINGS_ID = 'eureka-search-settings'

export type EurekaScope = 'project' | 'global'
export type EurekaMigrationMode = 'migrated' | 'compat'
export type EurekaMaskMode = 'mask' | 'dual_projection' | 'compat'

export interface EurekaSettingsDraft {
  schema_version: '1.0.0'
  scope: EurekaScope
  eureka: { initialized: boolean }
  migration: { mode: EurekaMigrationMode; sources: string[]; migrated_pairs: string[] }
  mask: { mode: EurekaMaskMode; targets: string[] }
  anchor_hotload: { mode: 'off'; anchors: string[] }
  naming: { auto: true; prompt_ref: string }
}

export interface EurekaSettingsInput {
  scope: EurekaScope
  migration: EurekaMigrationMode
  mask: EurekaMaskMode
  initialized: boolean
}

export interface EurekaManifestProjection {
  eureka_pairs: number
  included_sources: number
  masked_sources: number
  projection_sources: number
}

const readStorage = (key: string): string => {
  try {
    return window.localStorage.getItem(key) ?? ''
  } catch {
    return ''
  }
}

const persistStorage = (key: string, value: string): void => {
  try {
    window.localStorage.setItem(key, value)
  } catch {
    // localStorage 不可用时不阻断；仅本次挂载内存态生效
  }
}

export interface InitialEurekaRootResolution {
  root: string
  source: 'stored' | 'defaultRoot' | 'none'
  reason?: string
}

/**
 * 首次加载工程根：localStorage 已选非空 root 优先（不覆盖用户已选 root）；
 * 为空/空白时尝试 main 侧 `window.api.eurekaProject.defaultRoot()`。
 * 桥缺失 / 调用抛错 / 返回空一律安全回落 none（不崩、不写空值）。
 */
export const resolveInitialEurekaRoot = async (
  storedRoot: string,
  getDefaultRoot?: (() => Promise<string>) | null
): Promise<InitialEurekaRootResolution> => {
  const stored = typeof storedRoot === 'string' ? storedRoot.trim() : ''
  const isInvalidStoredValue = stored === '' || stored === 'null' || stored === 'undefined'
  if (!isInvalidStoredValue) return { root: stored, source: 'stored' }
  if (typeof getDefaultRoot !== 'function') {
    return { root: '', source: 'none', reason: 'bridge_unavailable' }
  }
  try {
    const value = await getDefaultRoot()
    const resolved = typeof value === 'string' ? value.trim() : ''
    if (!resolved) return { root: '', source: 'none', reason: 'empty' }
    return { root: resolved, source: 'defaultRoot' }
  } catch (cause) {
    return { root: '', source: 'none', reason: (cause as Error)?.message ?? 'default_root_failed' }
  }
}

/** 跨字段校验（与 `.eureka/config/settings.schema.json` 的 allOf 对齐）。 */
export const validateSettingsInput = (input: EurekaSettingsInput): string | null => {
  if (input.mask !== 'compat' && input.migration !== 'migrated') {
    return 'mask/dual_projection requires migration.mode=migrated'
  }
  return null
}

/** 由开关状态构造完整 settings 文档（整文件，不逐键混合）。 */
export const buildSettingsDraft = (input: EurekaSettingsInput): EurekaSettingsDraft => {
  const migrated = input.migration === 'migrated'
  return {
    schema_version: '1.0.0',
    scope: input.scope,
    eureka: { initialized: input.initialized },
    migration: {
      mode: input.migration,
      sources: ['trae', 'opencode'],
      migrated_pairs: migrated ? [...MIGRATION_PAIR_KEYS] : []
    },
    mask: { mode: input.mask, targets: ['trae', 'opencode'] },
    anchor_hotload: { mode: 'off', anchors: [] },
    naming: { auto: true, prompt_ref: 'config/naming-prompt.md' }
  }
}

/** 优先级：项目级 > 全局级 > 内置默认（整文件生效）。 */
export const resolveSettingsLayers = <T,>(project: T | null, globalLayer: T | null, fallback: T): { source: 'project' | 'global' | 'default'; settings: T } => {
  if (project) return { source: 'project', settings: project }
  if (globalLayer) return { source: 'global', settings: globalLayer }
  return { source: 'default', settings: fallback }
}

/** 决策级加载清单投影（存在性/ token 由 U0 解析器判定，此处只反映开关语义）。 */
export const buildManifestProjection = (input: EurekaSettingsInput): EurekaManifestProjection => {
  const pairs = MIGRATION_PAIR_KEYS.length
  const sources = 2
  const total = pairs * sources
  return {
    eureka_pairs: input.initialized ? pairs : 0,
    included_sources: input.mask === 'compat' ? total : 0,
    masked_sources: input.mask === 'mask' ? total : 0,
    projection_sources: input.mask === 'dual_projection' ? total : 0
  }
}

// ------------------------------------------------ 搜索与文件配置（revision 1）
// 契约：<root>/.eureka/config/search_and_files.json（不含密钥，密钥由 env 提供）。
// 搜索方案 revision 2（2026-12-19）：仅 free（免费搜索，OpenCode 同款 Exa / Parallel）/ deepseek；
// 旧值 auto|exa|parallel 读取/构造/校验时归一为 free，默认 free。
export type SearchProvider = 'free' | 'deepseek'
export type FetchProvider = 'auto' | 'direct' | 'deepseek'
export type AttachmentPurpose = 'text_recognition' | 'rich_layout_recognition' | 'user_data'

export const SEARCH_PROVIDERS: SearchProvider[] = ['free', 'deepseek']
export const LEGACY_SEARCH_PROVIDERS = ['auto', 'exa', 'parallel'] as const
export const FETCH_PROVIDERS: FetchProvider[] = ['auto', 'direct', 'deepseek']
export const ATTACHMENT_PURPOSES: AttachmentPurpose[] = [
  'text_recognition',
  'rich_layout_recognition',
  'user_data'
]

export interface SearchFilesInput {
  searchEnabled: boolean
  searchProvider: SearchProvider
  searchMaxResults: number
  fetchEnabled: boolean
  fetchProvider: FetchProvider
  filesEnabled: boolean
  filesDefaultPurpose: AttachmentPurpose
  filesMaxAttachments: number
}

export interface SearchFilesConfigDoc {
  version: 1
  search: { enabled: boolean; provider: SearchProvider; max_results: number }
  fetch: { enabled: boolean; provider: FetchProvider }
  files: { enabled: boolean; default_purpose: AttachmentPurpose; max_attachments: number }
}

export const DEFAULT_SEARCH_FILES_INPUT: SearchFilesInput = {
  searchEnabled: true,
  searchProvider: 'free',
  searchMaxResults: 8,
  fetchEnabled: true,
  fetchProvider: 'auto',
  filesEnabled: true,
  filesDefaultPurpose: 'text_recognition',
  filesMaxAttachments: 20
}

const isLegacySearchProvider = (value: unknown): value is (typeof LEGACY_SEARCH_PROVIDERS)[number] =>
  typeof value === 'string' && (LEGACY_SEARCH_PROVIDERS as readonly string[]).includes(value)

/** 搜索方案归一：deepseek 保留；free 及旧值 auto|exa|parallel 与未知值一律归为 free。 */
export const normalizeSearchProvider = (value: unknown): SearchProvider =>
  value === 'deepseek' ? 'deepseek' : 'free'

/** 校验可接受域：新值 free|deepseek，或可归一为 free 的旧值 auto|exa|parallel。 */
export const isAcceptableSearchProvider = (
  value: unknown
): value is SearchProvider | (typeof LEGACY_SEARCH_PROVIDERS)[number] =>
  value === 'free' || value === 'deepseek' || isLegacySearchProvider(value)

const clampInt = (value: number, low: number, high: number): number => {
  if (!Number.isFinite(value)) return low
  return Math.min(high, Math.max(low, Math.trunc(value)))
}

/** 输入校验：provider 合法域（含可归一为 free 的旧值）+ 整数范围 1..20（保存前闸门）。 */
export const validateSearchFilesInput = (input: SearchFilesInput): string | null => {
  if (!isAcceptableSearchProvider(input.searchProvider)) return 'invalid search.provider'
  if (!FETCH_PROVIDERS.includes(input.fetchProvider)) return 'invalid fetch.provider'
  if (!ATTACHMENT_PURPOSES.includes(input.filesDefaultPurpose)) return 'invalid files.default_purpose'
  if (!Number.isInteger(input.searchMaxResults) || input.searchMaxResults < 1 || input.searchMaxResults > 20) {
    return 'search.max_results must be an integer 1..20'
  }
  if (!Number.isInteger(input.filesMaxAttachments) || input.filesMaxAttachments < 1 || input.filesMaxAttachments > 20) {
    return 'files.max_attachments must be an integer 1..20'
  }
  return null
}

/** 由开关状态构造完整 config 文档（按契约重建，丢弃未知字段，非法枚举回落默认；旧 provider 归一为 free）。 */
export const buildSearchFilesDraft = (input: SearchFilesInput): SearchFilesConfigDoc => ({
  version: 1,
  search: {
    enabled: Boolean(input.searchEnabled),
    provider: normalizeSearchProvider(input.searchProvider),
    max_results: clampInt(input.searchMaxResults, 1, 20)
  },
  fetch: {
    enabled: Boolean(input.fetchEnabled),
    provider: FETCH_PROVIDERS.includes(input.fetchProvider)
      ? input.fetchProvider
      : DEFAULT_SEARCH_FILES_INPUT.fetchProvider
  },
  files: {
    enabled: Boolean(input.filesEnabled),
    default_purpose: ATTACHMENT_PURPOSES.includes(input.filesDefaultPurpose)
      ? input.filesDefaultPurpose
      : DEFAULT_SEARCH_FILES_INPUT.filesDefaultPurpose,
    max_attachments: clampInt(input.filesMaxAttachments, 1, 20)
  }
})

/** 序列化为规范 JSON 文本（缩进 2）。 */
export const serializeSearchFilesConfig = (state: SearchFilesInput): string =>
  JSON.stringify(buildSearchFilesDraft(state), null, 2)

/** 解析磁盘文档：缺失/非法字段逐字段回落默认；返回规范化输入 + 提示列表。 */
export const parseSearchFilesConfig = (doc: unknown): { input: SearchFilesInput; warnings: string[] } => {
  const warnings: string[] = []
  const def = DEFAULT_SEARCH_FILES_INPUT
  if (doc === null || doc === undefined) {
    return { input: { ...def }, warnings }
  }
  if (typeof doc !== 'object' || Array.isArray(doc)) {
    warnings.push('config is not an object; using defaults')
    return { input: { ...def }, warnings }
  }
  const root = doc as Record<string, unknown>
  const asSection = (value: unknown): Record<string, unknown> =>
    value !== null && typeof value === 'object' && !Array.isArray(value)
      ? (value as Record<string, unknown>)
      : {}
  const readBool = (section: Record<string, unknown>, key: string, fallback: boolean): boolean => {
    const value = section[key]
    if (value === undefined) return fallback
    if (typeof value !== 'boolean') {
      warnings.push(`${key} is not boolean; using default`)
      return fallback
    }
    return value
  }
  const readProvider = <T extends string>(
    section: Record<string, unknown>,
    key: string,
    allowed: readonly T[],
    fallback: T
  ): T => {
    const value = section[key]
    if (value === undefined) return fallback
    if (typeof value !== 'string' || !allowed.includes(value as T)) {
      warnings.push(`${key} is invalid; using default`)
      return fallback
    }
    return value as T
  }
  const readInt = (
    section: Record<string, unknown>,
    key: string,
    fallback: number,
    low: number,
    high: number
  ): number => {
    const value = section[key]
    if (value === undefined) return fallback
    if (typeof value !== 'number' || !Number.isInteger(value) || value < low || value > high) {
      warnings.push(`${key} is invalid; using default`)
      return fallback
    }
    return value
  }
  const readSearchProvider = (
    section: Record<string, unknown>,
    key: string,
    fallback: SearchProvider
  ): SearchProvider => {
    const value = section[key]
    if (value === undefined) return fallback
    if (value === 'free' || value === 'deepseek') return value
    if (isLegacySearchProvider(value)) {
      warnings.push(`${key} legacy value "${value}" normalized to free`)
      return 'free'
    }
    warnings.push(`${key} is invalid; using default`)
    return fallback
  }
  const search = asSection(root.search)
  const fetch = asSection(root.fetch)
  const files = asSection(root.files)
  const input: SearchFilesInput = {
    searchEnabled: readBool(search, 'enabled', def.searchEnabled),
    searchProvider: readSearchProvider(search, 'provider', def.searchProvider),
    searchMaxResults: readInt(search, 'max_results', def.searchMaxResults, 1, 20),
    fetchEnabled: readBool(fetch, 'enabled', def.fetchEnabled),
    fetchProvider: readProvider(fetch, 'provider', FETCH_PROVIDERS, def.fetchProvider),
    filesEnabled: readBool(files, 'enabled', def.filesEnabled),
    filesDefaultPurpose: readProvider(
      files,
      'default_purpose',
      ATTACHMENT_PURPOSES,
      def.filesDefaultPurpose
    ),
    filesMaxAttachments: readInt(files, 'max_attachments', def.filesMaxAttachments, 1, 20)
  }
  return { input, warnings }
}

// ------------------------------------------------ 上传文件到 DeepSeek（revision 1）
// 消费 preload `window.api.eurekaFiles.upload`：{ success, data?{id,...}, error?{code,message} }。
export interface EurekaUploadedFileInfo {
  id: string
  filename?: string
  bytes?: number
  purpose?: string
}

export interface EurekaUploadEnvelope {
  success: boolean
  data?: EurekaUploadedFileInfo
  error?: { code: string; message: string }
}

export type EurekaUploadOutcome =
  | { status: 'success'; fileId: string; filename?: string }
  | { status: 'error'; error: { code: string; message: string } }

export interface EurekaUploadWireDeps {
  filePath: string
  purpose: AttachmentPurpose
  upload: (opts: { filePath: string; purpose: AttachmentPurpose }) => Promise<EurekaUploadEnvelope>
}

export const UPLOAD_PROVIDER_UNAVAILABLE_CODE = 'files_provider_unavailable'

/** 上传编排（纯逻辑，脱离 React 挂载可测）：把 IPC 信封折叠为 success/error 两态。 */
export const runEurekaFileUpload = async (deps: EurekaUploadWireDeps): Promise<EurekaUploadOutcome> => {
  try {
    const res = await deps.upload({ filePath: deps.filePath, purpose: deps.purpose })
    if (res?.success && res.data?.id) {
      return { status: 'success', fileId: res.data.id, filename: res.data.filename }
    }
    const err = res?.error ?? { code: 'files_unknown_error', message: 'upload failed' }
    return { status: 'error', error: { code: err.code, message: err.message } }
  } catch (cause) {
    return {
      status: 'error',
      error: { code: 'files_ipc_error', message: (cause as Error)?.message ?? 'upload failed' }
    }
  }
}

/** 上传错误 → 人类可读（provider 不可用时提示桥未配置 DeepSeek 密钥）。 */
export const formatUploadError = (error: { code: string; message: string }): string => {
  if (error.code === UPLOAD_PROVIDER_UNAVAILABLE_CODE) {
    return `${error.code}: ${error.message} — 桥未配置 DeepSeek 密钥`
  }
  return `${error.code}: ${error.message}`
}

const joinPath = (base: string, ...parts: string[]): string => {
  const head = base.replace(/[\\/]+$/, '')
  const tail = parts.map((part) => part.replace(/^[\\/]+/, '')).join('/')
  return tail.length > 0 ? `${head}/${tail}` : head
}

const settingsPathFor = (root: string, scope: EurekaScope, globalRoot: string): string => {
  const base = scope === 'global' ? globalRoot || joinPath(root, '_global') : root
  return joinPath(base, '.eureka', 'config', 'settings.json')
}

const searchFilesPathFor = (root: string): string =>
  joinPath(root, '.eureka', 'config', 'search_and_files.json')

const readJsonIfExists = async (path: string): Promise<Record<string, unknown> | null> => {
  try {
    const meta = await window.api.file.get(path)
    if (!meta) return null
    const text = await window.api.fs.readText(path)
    return JSON.parse(text) as Record<string, unknown>
  } catch {
    return null
  }
}

const writeJson = async (path: string, doc: unknown): Promise<void> => {
  const dir = path.replace(/[\\/][^\\/]+$/, '')
  await window.api.file.mkdir(dir)
  await window.api.file.write(path, JSON.stringify(doc, null, 2))
}

const inputStyle: CSSProperties = {
  width: '100%',
  boxSizing: 'border-box',
  padding: '6px 8px',
  borderRadius: 6,
  border: '0.5px solid var(--color-border)',
  background: 'var(--color-background)',
  color: 'var(--color-text-1)',
  fontSize: 13
}

const rowStyle: CSSProperties = { display: 'flex', alignItems: 'center', gap: 8, marginTop: 8, fontSize: 13 }
const hintStyle: CSSProperties = { color: 'var(--color-text-2)', fontSize: 12, lineHeight: 1.5 }
const buttonStyle: CSSProperties = {
  padding: '5px 12px',
  borderRadius: 6,
  border: '0.5px solid var(--color-border)',
  background: 'var(--color-background-soft)',
  color: 'var(--color-text-1)',
  fontSize: 13,
  cursor: 'pointer'
}

// ------------------------------------------------ MCP 服务器管理（2026-12-10 模块0）
// 契约：<repo_root>/.eureka/config/mcp.json（内核唯一读写；本页经桥 GET/PUT/reload/test，不直写文件）。
// 启用即全允许：服务器 enabled=true 后其全部工具可用（与人类裁决一致）。
// 类型为渲染层视图投影；字段与 main 侧 EurekaMcpService / spec §4.3 对齐（结构可赋值）。
export type McpServerTypeView = 'local' | 'remote'
export type McpServerStateView = 'disabled' | 'connecting' | 'connected' | 'error'

export interface McpServerConfigView {
  type: McpServerTypeView
  command?: string[]
  environment?: Record<string, string>
  url?: string
  headers?: Record<string, string>
  enabled?: boolean
  timeout?: number
  connectTimeout?: number
  /** Wave B：按 agent 过滤（缺省 [] = 全部 agent 可用）。 */
  allowedAgents?: string[]
  [key: string]: unknown
}

export interface McpToolInfoView {
  name: string
  description?: string
  inputSchema?: unknown
}

export interface McpServerStatusView {
  state: McpServerStateView
  error?: string | null
  tools?: McpToolInfoView[]
}

export interface McpServerEntryView {
  id: string
  type: McpServerTypeView
  enabled: boolean
  config: McpServerConfigView
  status: McpServerStatusView
}

export interface McpSnapshotView {
  schema_version: string
  config_path: string
  repo_root: string
  config: { schema_version?: string; servers: Record<string, McpServerConfigView> }
  servers: McpServerEntryView[]
}

/** 编辑器表单模型（command/environment/headers 以文本承载，便于逐行/JSON 编辑）。 */
export interface McpServerForm {
  id: string
  type: McpServerTypeView
  enabled: boolean
  timeout: number
  commandText: string
  environmentText: string
  url: string
  headersText: string
  /** Wave B：逗号分隔的允许 agent；空串 = 全部。 */
  allowedAgentsText: string
}

const MCP_SERVER_ID_RE = /^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$/
export const MCP_DEFAULT_TIMEOUT_MS = 120000

export const defaultMcpServerForm = (): McpServerForm => ({
  id: '',
  type: 'local',
  enabled: false,
  timeout: MCP_DEFAULT_TIMEOUT_MS,
  commandText: '',
  environmentText: '',
  url: '',
  headersText: '',
  allowedAgentsText: ''
})

// ---- Wave B：allowedAgents 纯逻辑 helper（逗号分隔 ⇄ 数组；空 = 全部）。 ----

/** 解析交换机语义的 agent 列表文本（支持中英文逗号，去空、去重、保序）。 */
export const parseAllowedAgents = (text: string): string[] => {
  const seen = new Set<string>()
  const out: string[] = []
  for (const part of (text ?? '').split(/[,，]/)) {
    const token = part.trim()
    if (!token || seen.has(token)) continue
    seen.add(token)
    out.push(token)
  }
  return out
}

/** agent 数组 → 逗号展示文本（空 = 空串，由调用方渲染“全部 agent”）。 */
export const formatAllowedAgents = (agents: unknown): string =>
  Array.isArray(agents)
    ? agents
        .filter((item): item is string => typeof item === 'string' && item.trim() !== '')
        .map((item) => item.trim())
        .join(', ')
    : ''

/** allowedAgents 文本校验：token 内不得含空白（空串 = 全部，合法）。 */
export const validateAllowedAgents = (text: string): string | null => {
  for (const part of (text ?? '').split(/[,，]/)) {
    const token = part.trim()
    if (!token) continue
    if (/\s/.test(token)) return 'mcp_allowed_agents_invalid'
  }
  return null
}

/** 解析 JSON 对象文本（空串视为空对象）。返回 ok/error 判别联合，供表单校验与构造共用。 */
export const parseJsonObject = (
  text: string
): { ok: true; value: Record<string, string> } | { ok: false; error: string } => {
  const trimmed = (text ?? '').trim()
  if (trimmed === '') return { ok: true, value: {} }
  let parsed: unknown
  try {
    parsed = JSON.parse(trimmed)
  } catch {
    return { ok: false, error: 'mcp_json_invalid' }
  }
  if (parsed === null || typeof parsed !== 'object' || Array.isArray(parsed)) {
    return { ok: false, error: 'mcp_json_not_object' }
  }
  const value: Record<string, string> = {}
  for (const [key, raw] of Object.entries(parsed as Record<string, unknown>)) {
    if (typeof raw !== 'string') return { ok: false, error: 'mcp_json_value_not_string' }
    value[key] = raw
  }
  return { ok: true, value }
}

/** command 文本 → 参数数组（按行，去空行）。 */
export const splitCommandLines = (text: string): string[] =>
  (text ?? '')
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter((line) => line.length > 0)

const isHttpUrl = (value: string): boolean => {
  if (!value) return false
  try {
    const parsed = new URL(value)
    return parsed.protocol === 'http:' || parsed.protocol === 'https:'
  } catch {
    return false
  }
}

/** 保存/测试前的基本校验（id 正则 / command 非空 / remote url http(s) / JSON 可解析）。 */
export const validateServer = (form: McpServerForm): string | null => {
  if (!MCP_SERVER_ID_RE.test((form.id ?? '').trim())) return 'mcp_invalid_id'
  if (!Number.isInteger(form.timeout) || form.timeout < 0) return 'mcp_invalid_timeout'
  if (form.type === 'local') {
    if (splitCommandLines(form.commandText).length === 0) return 'mcp_command_required'
  } else if (!isHttpUrl((form.url ?? '').trim())) {
    return 'mcp_url_invalid'
  }
  if ((form.environmentText ?? '').trim() !== '' && !parseJsonObject(form.environmentText).ok) {
    return 'mcp_environment_invalid'
  }
  if ((form.headersText ?? '').trim() !== '' && !parseJsonObject(form.headersText).ok) {
    return 'mcp_headers_invalid'
  }
  const agentsInvalid = validateAllowedAgents(form.allowedAgentsText ?? '')
  if (agentsInvalid) return agentsInvalid
  return null
}

/** 表单 → 单服务器契约配置（local: command/environment；remote: url/headers）。 */
export const buildServerFromForm = (form: McpServerForm): McpServerConfigView => {
  const config: McpServerConfigView = {
    type: form.type,
    enabled: form.enabled,
    timeout: form.timeout
  }
  if (form.type === 'local') {
    config.command = splitCommandLines(form.commandText)
    const env = parseJsonObject(form.environmentText)
    if (env.ok && Object.keys(env.value).length > 0) config.environment = env.value
  } else {
    config.url = (form.url ?? '').trim()
    const headers = parseJsonObject(form.headersText)
    if (headers.ok && Object.keys(headers.value).length > 0) config.headers = headers.value
  }
  const agents = parseAllowedAgents(form.allowedAgentsText ?? '')
  if (agents.length > 0) config.allowedAgents = agents
  return config
}

/** 已有服务器条目 → 可编辑表单。 */
export const formFromServerEntry = (entry: McpServerEntryView): McpServerForm => {
  const config = entry.config ?? ({} as McpServerConfigView)
  return {
    id: entry.id,
    type: entry.type,
    enabled: entry.enabled,
    timeout: typeof config.timeout === 'number' ? config.timeout : MCP_DEFAULT_TIMEOUT_MS,
    commandText: Array.isArray(config.command) ? config.command.join('\n') : '',
    environmentText:
      config.environment && Object.keys(config.environment).length > 0
        ? JSON.stringify(config.environment, null, 2)
        : '',
    url: typeof config.url === 'string' ? config.url : '',
    headersText:
      config.headers && Object.keys(config.headers).length > 0 ? JSON.stringify(config.headers, null, 2) : '',
    allowedAgentsText: formatAllowedAgents(config.allowedAgents)
  }
}

/** 服务器列表 → PUT 的 `servers` 记录（按 id 键）。 */
export const toConfigServers = (
  servers: Array<{ id: string; config: McpServerConfigView }>
): Record<string, McpServerConfigView> => {
  const out: Record<string, McpServerConfigView> = {}
  for (const server of servers) out[server.id] = server.config
  return out
}

// ---- 有界状态收敛（bounded poll）：内核 PUT/reload 返回异步 apply 的早期快照（connecting），
//      前端不依赖单次 setSnapshot，而是有界轮询直到无 connecting / 达上限 / 卸载。
export const MCP_POLL_INTERVAL_MS = 750
export const MCP_POLL_MAX_ATTEMPTS = 20

type ServerStateCarrier = { status?: { state?: McpServerStateView } | null } | null | undefined

/** 是否仍存在处于连接中（connecting）的服务器。 */
export const hasConnectingServers = (
  servers: ReadonlyArray<ServerStateCarrier> | null | undefined
): boolean => Array.isArray(servers) && servers.some((server) => server?.status?.state === 'connecting')

/** 下一次轮询的延迟（固定 750ms；20 次 ≈ 15s 上限）。 */
export const nextPollDelayMs = (_attempt: number): number => MCP_POLL_INTERVAL_MS

/** 轮询是否应继续：未达上限且仍有 connecting 服务器（纯函数，便于逻辑测试与终止判定）。 */
export const shouldContinuePolling = (
  servers: ReadonlyArray<ServerStateCarrier> | null | undefined,
  attempt: number
): boolean => attempt < MCP_POLL_MAX_ATTEMPTS && hasConnectingServers(servers)

// ------------------------------------------------ MCP v2 自检 / artifact 预览（2026-12-10）
// 契约：GET /api/mcp/diagnostics（spec §2.3）+ GET /api/mcp/artifact/<id>（spec §2.2）。
// 纯逻辑 helper（formatDiagnostics / hasAttachments / artifactLabel）脱离 React 挂载可测；
// 任意/非法输入一律回落安全默认，不抛（UI 降级为文本，不因上游脏数据炸页）。
export interface McpDiagnosticsServerView {
  id: string
  state: McpServerStateView
  tools: number
  lastError: string | null
}

export interface McpDiagnosticsLogView {
  ts?: string | number
  level?: string
  server?: string
  message?: string
}

export interface McpDiagnosticsCountersView {
  calls: number
  errors: number
  artifacts: number
}

export interface McpAttachmentView {
  kind?: string
  id: string
  path?: string
  mimeType?: string
  bytes?: number
  sha256?: string
}

/** artifact 按需加载状态（仅用户点击时拉取；带 loading/loaded/error 三态）。 */
export type ArtifactLoadState =
  | { status: 'loading' }
  | { status: 'loaded'; mimeType: string; dataUrl: string }
  | { status: 'error'; error: string }

export interface McpDiagnosticsView {
  schemaVersion: string
  enabled: boolean
  configPath: string
  repoRoot: string
  servers: McpDiagnosticsServerView[]
  builtinTools: string[]
  mcpTools: string[]
  modelToolCount: number
  logs: McpDiagnosticsLogView[]
  counters: McpDiagnosticsCountersView
  attachments: McpAttachmentView[]
}

/** 日志尾部上限（UI 只展示最近 N 条，防大对象渲染）。 */
export const MCP_DIAGNOSTICS_LOG_TAIL = 20

const asStringArray = (value: unknown): string[] =>
  Array.isArray(value) ? value.filter((item): item is string => typeof item === 'string') : []

/** 归一化单条 attachment；无有效 id 视为非法（返回 null）。 */
export const normalizeAttachment = (raw: unknown): McpAttachmentView | null => {
  if (raw === null || typeof raw !== 'object' || Array.isArray(raw)) return null
  const obj = raw as Record<string, unknown>
  if (typeof obj.id !== 'string' || obj.id.trim() === '') return null
  return {
    kind: typeof obj.kind === 'string' ? obj.kind : undefined,
    id: obj.id,
    path: typeof obj.path === 'string' ? obj.path : undefined,
    mimeType: typeof obj.mimeType === 'string' ? obj.mimeType : undefined,
    bytes: typeof obj.bytes === 'number' && Number.isFinite(obj.bytes) ? obj.bytes : undefined,
    sha256: typeof obj.sha256 === 'string' ? obj.sha256 : undefined
  }
}

/** 归一化 attachments 数组（非法项剔除）。 */
export const normalizeAttachments = (value: unknown): McpAttachmentView[] =>
  Array.isArray(value)
    ? value.map(normalizeAttachment).filter((att): att is McpAttachmentView => att !== null)
    : []

/** 结果是否含可预览 attachments（正常/非法输入皆不抛）。 */
export const hasAttachments = (result: unknown): boolean => {
  if (result === null || typeof result !== 'object') return false
  const atts = (result as { attachments?: unknown }).attachments
  return Array.isArray(atts) && atts.some((att) => normalizeAttachment(att) !== null)
}

/** diagnostics 快照归一化：任意/非法输入回落安全默认（不抛）。 */
export const formatDiagnostics = (raw: unknown): McpDiagnosticsView => {
  const root =
    raw !== null && typeof raw === 'object' && !Array.isArray(raw) ? (raw as Record<string, unknown>) : {}
  const servers = Array.isArray(root.servers)
    ? root.servers.reduce<McpDiagnosticsServerView[]>((acc, entry) => {
        if (entry === null || typeof entry !== 'object') return acc
        const server = entry as Record<string, unknown>
        if (typeof server.id !== 'string') return acc
        const state: McpServerStateView =
          server.state === 'connected' || server.state === 'connecting' || server.state === 'error'
            ? server.state
            : 'disabled'
        acc.push({
          id: server.id,
          state,
          tools: typeof server.tools === 'number' && Number.isFinite(server.tools) ? server.tools : 0,
          lastError: typeof server.last_error === 'string' ? server.last_error : null
        })
        return acc
      }, [])
    : []
  const logs = Array.isArray(root.logs)
    ? root.logs
        .filter((entry): entry is Record<string, unknown> => entry !== null && typeof entry === 'object')
        .map<McpDiagnosticsLogView>((entry) => ({
          ts: typeof entry.ts === 'string' || typeof entry.ts === 'number' ? entry.ts : undefined,
          level: typeof entry.level === 'string' ? entry.level : undefined,
          server: typeof entry.server === 'string' ? entry.server : undefined,
          message: typeof entry.message === 'string' ? entry.message : undefined
        }))
        .slice(-MCP_DIAGNOSTICS_LOG_TAIL)
    : []
  const countersRaw =
    root.counters !== null && typeof root.counters === 'object' && !Array.isArray(root.counters)
      ? (root.counters as Record<string, unknown>)
      : {}
  const readCounter = (key: string): number => {
    const value = countersRaw[key]
    return typeof value === 'number' && Number.isFinite(value) ? value : 0
  }
  return {
    schemaVersion: typeof root.schema_version === 'string' ? root.schema_version : '',
    enabled: root.enabled === true,
    configPath: typeof root.config_path === 'string' ? root.config_path : '',
    repoRoot: typeof root.repo_root === 'string' ? root.repo_root : '',
    servers,
    builtinTools: asStringArray(root.builtin_tools),
    mcpTools: asStringArray(root.mcp_tools),
    modelToolCount:
      typeof root.model_tool_count === 'number' && Number.isFinite(root.model_tool_count)
        ? root.model_tool_count
        : 0,
    logs,
    counters: { calls: readCounter('calls'), errors: readCounter('errors'), artifacts: readCounter('artifacts') },
    attachments: normalizeAttachments(root.attachments)
  }
}

/** attachment → 人类可读标签（合法/非法皆安全）。 */
export const artifactLabel = (att: unknown): string => {
  const norm = normalizeAttachment(att)
  if (!norm) return 'artifact'
  const mime = norm.mimeType ?? 'application/octet-stream'
  const bytes = typeof norm.bytes === 'number' ? `${norm.bytes}B` : ''
  const kind = norm.kind ?? 'file'
  return [kind, mime, bytes].filter(Boolean).join(' · ')
}

/** 是否图片 attachment（决定 <img> 预览或下载链接）。 */
export const isImageAttachment = (att: McpAttachmentView | null | undefined): boolean =>
  Boolean(att?.mimeType && att.mimeType.startsWith('image/'))

// ------------------------------------------------ MCP v2 Wave B：resources / prompts（2026-12-10）
// 契约：GET /api/mcp/servers/<id>/resources、POST .../resources/read、
//       GET /api/mcp/servers/<id>/prompts、POST .../prompts/get（spec-v2 §2.5）。
// 纯逻辑 helper（formatResource / formatPrompt / validatePromptArgs）脱离 React 挂载可测；
// 任意/非法输入一律回落安全默认，不抛（UI 降级为文本，不因上游脏数据炸页）。
export interface McpResourceView {
  uri: string
  name?: string
  mimeType?: string
  description?: string
}

export interface McpResourceTemplateView {
  uriTemplate: string
  name?: string
  mimeType?: string
  description?: string
}

export interface McpPromptArgumentView {
  name: string
  description?: string
  required: boolean
}

export interface McpPromptView {
  name: string
  description?: string
  arguments: McpPromptArgumentView[]
}

/** 归一化 resources 列表端点结果 + capability 判定（无能力且无条目 → supported=false）。 */
export interface McpResourcesBundle {
  resources: McpResourceView[]
  templates: McpResourceTemplateView[]
  supported: boolean
}

/** 归一化 prompts 列表端点结果 + capability 判定。 */
export interface McpPromptsBundle {
  prompts: McpPromptView[]
  supported: boolean
}

/** 归一化 resources/read 与 prompts/get 结果（tool result 同形）。 */
export interface McpNormalizedResultView {
  content: string
  attachments: McpAttachmentView[]
}

const strOrUndef = (value: unknown): string | undefined =>
  typeof value === 'string' && value.trim() !== '' ? value : undefined

/** capability 是否声明（truthy / 对象即视为声明；false / null / 缺失 = 未声明）。 */
export const capabilityEnabled = (capabilities: unknown, key: string): boolean => {
  if (capabilities === null || typeof capabilities !== 'object' || Array.isArray(capabilities)) return false
  const value = (capabilities as Record<string, unknown>)[key]
  return value !== undefined && value !== null && value !== false
}

/** 单条 resource 归一化（无 uri 视为非法 → null）。 */
export const formatResource = (raw: unknown): McpResourceView | null => {
  if (raw === null || typeof raw !== 'object' || Array.isArray(raw)) return null
  const obj = raw as Record<string, unknown>
  const uri = typeof obj.uri === 'string' ? obj.uri.trim() : ''
  if (!uri) return null
  return {
    uri,
    name: strOrUndef(obj.name),
    mimeType: strOrUndef(obj.mimeType),
    description: strOrUndef(obj.description)
  }
}

/** 单条 resource template 归一化（无 uriTemplate 视为非法 → null）。 */
export const formatResourceTemplate = (raw: unknown): McpResourceTemplateView | null => {
  if (raw === null || typeof raw !== 'object' || Array.isArray(raw)) return null
  const obj = raw as Record<string, unknown>
  const uriTemplate = typeof obj.uriTemplate === 'string' ? obj.uriTemplate.trim() : ''
  if (!uriTemplate) return null
  return {
    uriTemplate,
    name: strOrUndef(obj.name),
    mimeType: strOrUndef(obj.mimeType),
    description: strOrUndef(obj.description)
  }
}

/** resources 端点结果归一化：兼容 `templates` / `resourceTemplates` 两种键名。 */
export const formatResourcesResult = (raw: unknown): McpResourcesBundle => {
  const root =
    raw !== null && typeof raw === 'object' && !Array.isArray(raw) ? (raw as Record<string, unknown>) : {}
  const resources = Array.isArray(root.resources)
    ? root.resources.map(formatResource).filter((item): item is McpResourceView => item !== null)
    : []
  const templateSource = Array.isArray(root.templates)
    ? root.templates
    : Array.isArray(root.resourceTemplates)
      ? root.resourceTemplates
      : []
  const templates = templateSource
    .map(formatResourceTemplate)
    .filter((item): item is McpResourceTemplateView => item !== null)
  const supported =
    capabilityEnabled(root.capabilities, 'resources') || resources.length > 0 || templates.length > 0
  return { resources, templates, supported }
}

/** 单条 prompt 参数归一化（无 name 视为非法 → null）。 */
export const formatPromptArgument = (raw: unknown): McpPromptArgumentView | null => {
  if (raw === null || typeof raw !== 'object' || Array.isArray(raw)) return null
  const obj = raw as Record<string, unknown>
  const name = typeof obj.name === 'string' ? obj.name.trim() : ''
  if (!name) return null
  return {
    name,
    description: strOrUndef(obj.description),
    required: obj.required === true
  }
}

/** 单条 prompt 归一化（无 name 视为非法 → null）。 */
export const formatPrompt = (raw: unknown): McpPromptView | null => {
  if (raw === null || typeof raw !== 'object' || Array.isArray(raw)) return null
  const obj = raw as Record<string, unknown>
  const name = typeof obj.name === 'string' ? obj.name.trim() : ''
  if (!name) return null
  const args = Array.isArray(obj.arguments)
    ? obj.arguments.map(formatPromptArgument).filter((item): item is McpPromptArgumentView => item !== null)
    : []
  return { name, description: strOrUndef(obj.description), arguments: args }
}

/** prompts 端点结果归一化 + capability 判定。 */
export const formatPromptsResult = (raw: unknown): McpPromptsBundle => {
  const root =
    raw !== null && typeof raw === 'object' && !Array.isArray(raw) ? (raw as Record<string, unknown>) : {}
  const prompts = Array.isArray(root.prompts)
    ? root.prompts.map(formatPrompt).filter((item): item is McpPromptView => item !== null)
    : []
  const supported = capabilityEnabled(root.capabilities, 'prompts') || prompts.length > 0
  return { prompts, supported }
}

/** prompts/get 结果归一化（content 文本 + attachments；非法输入安全默认）。 */
export const formatNormalizedResult = (raw: unknown): McpNormalizedResultView => {
  const root =
    raw !== null && typeof raw === 'object' && !Array.isArray(raw) ? (raw as Record<string, unknown>) : {}
  return {
    content: typeof root.content === 'string' ? root.content : '',
    attachments: normalizeAttachments(root.attachments)
  }
}

/** 获取 prompt 前校验必填参数（值缺失/空白 → 错误码；required=false 可空）。 */
export const validatePromptArgs = (
  prompt: McpPromptView | null | undefined,
  values: Record<string, string> | null | undefined
): string | null => {
  if (!prompt) return 'mcp_prompt_invalid'
  for (const arg of prompt.arguments) {
    if (!arg.required) continue
    const value = values?.[arg.name]
    if (typeof value !== 'string' || value.trim() === '') {
      return `mcp_prompt_arg_required:${arg.name}`
    }
  }
  return null
}

/** 浏览态（resources/prompts 列表与读取）。 */
export type McpBrowseStatus = 'idle' | 'loading' | 'loaded' | 'unsupported' | 'error'

export interface McpResourcesBrowseState {
  status: McpBrowseStatus
  error?: string
  resources: McpResourceView[]
  templates: McpResourceTemplateView[]
}

export interface McpPromptsBrowseState {
  status: McpBrowseStatus
  error?: string
  prompts: McpPromptView[]
}

export interface McpResourceReadState {
  status: McpBrowseStatus
  error?: string
  content?: string
  attachments?: McpAttachmentView[]
}

export interface McpPromptGetState {
  status: McpBrowseStatus
  error?: string
  content?: string
  attachments?: McpAttachmentView[]
}

const emptyResourcesBrowse = (): McpResourcesBrowseState => ({
  status: 'idle',
  resources: [],
  templates: []
})
const emptyPromptsBrowse = (): McpPromptsBrowseState => ({ status: 'idle', prompts: [] })

const mcpOverlayStyle: CSSProperties = {
  position: 'fixed',
  inset: 0,
  background: 'rgba(0,0,0,0.45)',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  zIndex: 1000
}
const mcpModalStyle: CSSProperties = {
  width: 'min(560px, 92vw)',
  maxHeight: '88vh',
  overflowY: 'auto',
  background: 'var(--color-background)',
  color: 'var(--color-text-1)',
  borderRadius: 10,
  border: '0.5px solid var(--color-border)',
  padding: 16
}
const mcpTextareaStyle: CSSProperties = { ...inputStyle, minHeight: 64, resize: 'vertical', fontFamily: 'monospace' }

const EurekaMcpSettings: FC = () => {
  const { t } = useTranslation()
  const [snapshot, setSnapshot] = useState<McpSnapshotView | null>(null)
  const [status, setStatus] = useState<string>('idle')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState<boolean>(false)
  const [editor, setEditor] = useState<{ mode: 'add' | 'edit'; form: McpServerForm } | null>(null)
  const [formError, setFormError] = useState<string | null>(null)
  const [testResult, setTestResult] = useState<{
    ok: boolean
    message: string
    attachments?: McpAttachmentView[]
  } | null>(null)
  const [expanded, setExpanded] = useState<Record<string, boolean>>({})
  // MCP v2 自检 / artifact 预览（2026-12-10）
  const [diagnostics, setDiagnostics] = useState<McpDiagnosticsView | null>(null)
  const [diagnosticsStatus, setDiagnosticsStatus] = useState<'idle' | 'loading' | 'loaded' | 'error'>('idle')
  const [diagnosticsError, setDiagnosticsError] = useState<string | null>(null)
  const [diagToolsExpanded, setDiagToolsExpanded] = useState<boolean>(false)
  const [artifactProbeId, setArtifactProbeId] = useState<string>('')
  const [artifactState, setArtifactState] = useState<Record<string, ArtifactLoadState>>({})
  // Wave B：resources / prompts 浏览与读取（2026-12-10）
  const [browseExpanded, setBrowseExpanded] = useState<Record<string, boolean>>({})
  const [resourcesState, setResourcesState] = useState<Record<string, McpResourcesBrowseState>>({})
  const [promptsState, setPromptsState] = useState<Record<string, McpPromptsBrowseState>>({})
  const [resourceRead, setResourceRead] = useState<Record<string, McpResourceReadState>>({})
  const [promptGet, setPromptGet] = useState<Record<string, McpPromptGetState>>({})
  const [promptArgValues, setPromptArgValues] = useState<Record<string, Record<string, string>>>({})
  const [promptFormOpen, setPromptFormOpen] = useState<Record<string, boolean>>({})

  const mcpApi = typeof window !== 'undefined' ? window.api?.eurekaMcp : undefined

  const formatError = useCallback(
    (err?: { code: string; message: string } | null): string =>
      err ? `${err.code}: ${err.message}` : t('settings.eureka.mcp.errorUnknown'),
    [t]
  )

  // 有界轮询的运行时句柄：timer / 世代号（取消陈旧循环）/ 卸载标志（防 setState after unmount）。
  const pollTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const pollGenRef = useRef<number>(0)
  const mountedRef = useRef<boolean>(true)

  useEffect(() => {
    mountedRef.current = true
    return () => {
      mountedRef.current = false
      pollGenRef.current += 1
      if (pollTimerRef.current !== null) {
        clearTimeout(pollTimerRef.current)
        pollTimerRef.current = null
      }
    }
  }, [])

  const stopPolling = useCallback((): void => {
    pollGenRef.current += 1
    if (pollTimerRef.current !== null) {
      clearTimeout(pollTimerRef.current)
      pollTimerRef.current = null
    }
  }, [])

  /** 启动有界轮询：以 seed 快照为起点；无 connecting / 达上限即不启动。 */
  const startPolling = useCallback(
    (seed: McpSnapshotView | null | undefined): void => {
      if (!mcpApi || !seed) return
      if (!shouldContinuePolling(seed.servers, 0)) return
      pollGenRef.current += 1
      const gen = pollGenRef.current
      if (pollTimerRef.current !== null) {
        clearTimeout(pollTimerRef.current)
        pollTimerRef.current = null
      }
      let attempt = 0
      const tick = async (): Promise<void> => {
        if (!mountedRef.current || gen !== pollGenRef.current || !mcpApi) return
        attempt += 1
        try {
          const res = await mcpApi.get()
          if (!mountedRef.current || gen !== pollGenRef.current) return
          if (res.success && res.data) {
            const next = res.data as unknown as McpSnapshotView
            setSnapshot(next)
            if (shouldContinuePolling(next.servers, attempt)) {
              pollTimerRef.current = setTimeout(() => void tick(), nextPollDelayMs(attempt))
            } else {
              pollTimerRef.current = null
            }
          } else {
            // 显式保留错误，停止轮询（不假绿）。
            setError(formatError(res.error))
            pollTimerRef.current = null
          }
        } catch (cause) {
          if (!mountedRef.current || gen !== pollGenRef.current) return
          setError((cause as Error)?.message ?? String(cause))
          pollTimerRef.current = null
        }
      }
      pollTimerRef.current = setTimeout(() => void tick(), nextPollDelayMs(0))
    },
    [mcpApi, formatError]
  )

  const refresh = useCallback(async (): Promise<void> => {
    if (!mcpApi) {
      setError(t('settings.eureka.mcp.errorBridgeUnavailable'))
      setStatus('error')
      return
    }
    setBusy(true)
    setError(null)
    setStatus('loading')
    stopPolling()
    try {
      const res = await mcpApi.get()
      if (res.success && res.data) {
        const data = res.data as unknown as McpSnapshotView
        setSnapshot(data)
        setStatus('loaded')
        startPolling(data)
      } else {
        setError(formatError(res.error))
        setStatus('error')
      }
    } catch (cause) {
      setError((cause as Error)?.message ?? String(cause))
      setStatus('error')
    } finally {
      setBusy(false)
    }
  }, [mcpApi, formatError, t, stopPolling, startPolling])

  useEffect(() => {
    void refresh()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const persist = useCallback(
    async (servers: McpServerEntryView[], successStatus: string): Promise<boolean> => {
      if (!mcpApi) {
        setError(t('settings.eureka.mcp.errorBridgeUnavailable'))
        setStatus('error')
        return false
      }
      setBusy(true)
      setError(null)
      stopPolling()
      try {
        const res = await mcpApi.put(toConfigServers(servers))
        if (res.success && res.data) {
          const data = res.data as unknown as McpSnapshotView
          setSnapshot(data)
          setStatus(successStatus)
          // 内核 PUT 返回异步 apply 早期快照（connecting）→ 有界轮询收敛。
          startPolling(data)
          return true
        }
        setError(formatError(res.error))
        setStatus('error')
        return false
      } catch (cause) {
        setError((cause as Error)?.message ?? String(cause))
        setStatus('error')
        return false
      } finally {
        setBusy(false)
      }
    },
    [mcpApi, formatError, t, stopPolling, startPolling]
  )

  const handleReload = useCallback(async (): Promise<void> => {
    if (!mcpApi) {
      setError(t('settings.eureka.mcp.errorBridgeUnavailable'))
      setStatus('error')
      return
    }
    setBusy(true)
    setError(null)
    stopPolling()
    try {
      const res = await mcpApi.reload()
      if (res.success && res.data) {
        const data = res.data as unknown as McpSnapshotView
        setSnapshot(data)
        setStatus('reloaded')
        startPolling(data)
      } else {
        setError(formatError(res.error))
        setStatus('error')
      }
    } catch (cause) {
      setError((cause as Error)?.message ?? String(cause))
      setStatus('error')
    } finally {
      setBusy(false)
    }
  }, [mcpApi, formatError, t, stopPolling, startPolling])

  const handleSaveAll = useCallback(async (): Promise<void> => {
    if (!snapshot) return
    const ok = await persist(snapshot.servers, 'saved')
    if (ok) setStatus('saved')
  }, [snapshot, persist])

  const handleToggle = useCallback(
    async (entry: McpServerEntryView, enabled: boolean): Promise<void> => {
      if (!snapshot) return
      const next = snapshot.servers.map((server) =>
        server.id === entry.id
          ? { ...server, enabled, config: { ...server.config, enabled } }
          : server
      )
      await persist(next, 'saved')
    },
    [snapshot, persist]
  )

  const handleDelete = useCallback(
    async (id: string): Promise<void> => {
      if (!snapshot) return
      const confirmed = typeof window !== 'undefined' && typeof window.confirm === 'function'
        ? window.confirm(t('settings.eureka.mcp.confirmDelete', { id }))
        : true
      if (!confirmed) return
      const next = snapshot.servers.filter((server) => server.id !== id)
      await persist(next, 'saved')
    },
    [snapshot, persist, t]
  )

  const openAdd = useCallback((): void => {
    setEditor({ mode: 'add', form: defaultMcpServerForm() })
    setFormError(null)
    setTestResult(null)
  }, [])

  const openEdit = useCallback((entry: McpServerEntryView): void => {
    setEditor({ mode: 'edit', form: formFromServerEntry(entry) })
    setFormError(null)
    setTestResult(null)
  }, [])

  const patchForm = useCallback((patch: Partial<McpServerForm>): void => {
    setEditor((prev) => (prev ? { ...prev, form: { ...prev.form, ...patch } } : prev))
  }, [])

  const handleTest = useCallback(async (): Promise<void> => {
    if (!editor || !mcpApi) return
    const invalid = validateServer(editor.form)
    if (invalid) {
      setFormError(invalid)
      return
    }
    setBusy(true)
    setFormError(null)
    setTestResult(null)
    try {
      const res = await mcpApi.test(buildServerFromForm(editor.form))
      if (res.success && res.data) {
        const ok = Boolean(res.data.ok)
        let message: string
        if (ok) {
          message = t('settings.eureka.mcp.testOk')
        } else {
          const err = res.data.error
          message =
            typeof err === 'string'
              ? err
              : err && typeof err === 'object'
                ? `${err.code ?? 'error'}: ${err.message ?? ''}`
                : t('settings.eureka.mcp.testFailed')
        }
        setTestResult({
          ok,
          message,
          attachments: normalizeAttachments((res.data as unknown as { attachments?: unknown }).attachments)
        })
      } else {
        setTestResult({ ok: false, message: formatError(res.error) })
      }
    } catch (cause) {
      setTestResult({ ok: false, message: (cause as Error)?.message ?? String(cause) })
    } finally {
      setBusy(false)
    }
  }, [editor, mcpApi, formatError, t])

  const submitEditor = useCallback(async (): Promise<void> => {
    if (!editor) return
    const invalid = validateServer(editor.form)
    if (invalid) {
      setFormError(invalid)
      return
    }
    const built = buildServerFromForm(editor.form)
    const existing = snapshot?.servers ?? []
    if (editor.mode === 'add' && existing.some((server) => server.id === editor.form.id)) {
      setFormError('mcp_duplicate_id')
      return
    }
    let next: McpServerEntryView[]
    if (editor.mode === 'add') {
      next = [
        ...existing,
        {
          id: editor.form.id,
          type: built.type,
          enabled: Boolean(built.enabled),
          config: built,
          status: { state: built.enabled ? 'connecting' : 'disabled', tools: [] }
        }
      ]
    } else {
      next = existing.map((server) =>
        server.id === editor.form.id
          ? { ...server, type: built.type, enabled: Boolean(built.enabled), config: built }
          : server
      )
    }
    const ok = await persist(next, 'saved')
    if (ok) {
      setEditor(null)
      setFormError(null)
      setTestResult(null)
    }
  }, [editor, snapshot, persist])

  const stateLabel = (state: McpServerStateView): string => {
    switch (state) {
      case 'connected':
        return t('settings.eureka.mcp.statusConnected')
      case 'connecting':
        return t('settings.eureka.mcp.statusConnecting')
      case 'error':
        return t('settings.eureka.mcp.statusError')
      default:
        return t('settings.eureka.mcp.statusDisabled')
    }
  }

  // ---- MCP v2：自检（diagnostics）与 artifact 预览（仅点击时拉取） ----
  const handleSelfCheck = useCallback(async (): Promise<void> => {
    if (!mcpApi) {
      setDiagnosticsError(t('settings.eureka.mcp.errorBridgeUnavailable'))
      setDiagnosticsStatus('error')
      return
    }
    setDiagnosticsStatus('loading')
    setDiagnosticsError(null)
    try {
      const res = await mcpApi.diagnostics()
      if (res.success && res.data) {
        setDiagnostics(formatDiagnostics(res.data))
        setDiagnosticsStatus('loaded')
      } else {
        setDiagnosticsError(formatError(res.error))
        setDiagnosticsStatus('error')
      }
    } catch (cause) {
      setDiagnosticsError((cause as Error)?.message ?? String(cause))
      setDiagnosticsStatus('error')
    }
  }, [mcpApi, formatError, t])

  const handleViewArtifact = useCallback(
    async (att: McpAttachmentView): Promise<void> => {
      const id = (att?.id ?? '').trim()
      if (!id) return
      if (!mcpApi) {
        setArtifactState((prev) => ({
          ...prev,
          [id]: { status: 'error', error: t('settings.eureka.mcp.errorBridgeUnavailable') }
        }))
        return
      }
      setArtifactState((prev) => ({ ...prev, [id]: { status: 'loading' } }))
      try {
        const res = await mcpApi.artifact(id)
        const data = res.data
        if (res.success && data?.dataUrl) {
          setArtifactState((prev) => ({
            ...prev,
            [id]: {
              status: 'loaded',
              mimeType: data.mimeType || att.mimeType || 'application/octet-stream',
              dataUrl: data.dataUrl
            }
          }))
        } else {
          setArtifactState((prev) => ({
            ...prev,
            [id]: { status: 'error', error: formatError(res.error) }
          }))
        }
      } catch (cause) {
        setArtifactState((prev) => ({
          ...prev,
          [id]: { status: 'error', error: (cause as Error)?.message ?? String(cause) }
        }))
      }
    },
    [mcpApi, formatError, t]
  )

  const handleProbeArtifact = useCallback((): void => {
    const id = artifactProbeId.trim()
    if (!id) return
    void handleViewArtifact({ id, kind: 'artifact' })
  }, [artifactProbeId, handleViewArtifact])

  // ---- Wave B：resources / prompts 列表加载、读取、获取 ----
  const loadResources = useCallback(
    async (serverId: string): Promise<void> => {
      if (!mcpApi) {
        setResourcesState((prev) => ({
          ...prev,
          [serverId]: { status: 'error', error: t('settings.eureka.mcp.errorBridgeUnavailable'), resources: [], templates: [] }
        }))
        return
      }
      setResourcesState((prev) => ({
        ...prev,
        [serverId]: { status: 'loading', resources: [], templates: [] }
      }))
      try {
        const res = await mcpApi.resources(serverId)
        if (res.success && res.data) {
          const bundle = formatResourcesResult(res.data)
          setResourcesState((prev) => ({
            ...prev,
            [serverId]: {
              status: bundle.supported ? 'loaded' : 'unsupported',
              resources: bundle.resources,
              templates: bundle.templates
            }
          }))
        } else {
          setResourcesState((prev) => ({
            ...prev,
            [serverId]: { status: 'error', error: formatError(res.error), resources: [], templates: [] }
          }))
        }
      } catch (cause) {
        setResourcesState((prev) => ({
          ...prev,
          [serverId]: {
            status: 'error',
            error: (cause as Error)?.message ?? String(cause),
            resources: [],
            templates: []
          }
        }))
      }
    },
    [mcpApi, formatError, t]
  )

  const loadPrompts = useCallback(
    async (serverId: string): Promise<void> => {
      if (!mcpApi) {
        setPromptsState((prev) => ({
          ...prev,
          [serverId]: { status: 'error', error: t('settings.eureka.mcp.errorBridgeUnavailable'), prompts: [] }
        }))
        return
      }
      setPromptsState((prev) => ({ ...prev, [serverId]: { status: 'loading', prompts: [] } }))
      try {
        const res = await mcpApi.prompts(serverId)
        if (res.success && res.data) {
          const bundle = formatPromptsResult(res.data)
          setPromptsState((prev) => ({
            ...prev,
            [serverId]: { status: bundle.supported ? 'loaded' : 'unsupported', prompts: bundle.prompts }
          }))
        } else {
          setPromptsState((prev) => ({
            ...prev,
            [serverId]: { status: 'error', error: formatError(res.error), prompts: [] }
          }))
        }
      } catch (cause) {
        setPromptsState((prev) => ({
          ...prev,
          [serverId]: {
            status: 'error',
            error: (cause as Error)?.message ?? String(cause),
            prompts: []
          }
        }))
      }
    },
    [mcpApi, formatError, t]
  )

  const toggleBrowse = useCallback(
    (serverId: string): void => {
      const opening = !browseExpanded[serverId]
      setBrowseExpanded((prev) => ({ ...prev, [serverId]: opening }))
      if (opening) {
        const rs = resourcesState[serverId]
        const ps = promptsState[serverId]
        if (!rs || rs.status === 'idle') void loadResources(serverId)
        if (!ps || ps.status === 'idle') void loadPrompts(serverId)
      }
    },
    [browseExpanded, resourcesState, promptsState, loadResources, loadPrompts]
  )

  const handleReadResource = useCallback(
    async (serverId: string, uri: string): Promise<void> => {
      const key = `${serverId}::${uri}`
      if (!mcpApi) {
        setResourceRead((prev) => ({
          ...prev,
          [key]: { status: 'error', error: t('settings.eureka.mcp.errorBridgeUnavailable') }
        }))
        return
      }
      setResourceRead((prev) => ({ ...prev, [key]: { status: 'loading' } }))
      try {
        const res = await mcpApi.readResource(serverId, uri)
        if (res.success && res.data) {
          const normalized = formatNormalizedResult(res.data)
          setResourceRead((prev) => ({
            ...prev,
            [key]: {
              status: 'loaded',
              content: normalized.content,
              attachments: normalized.attachments
            }
          }))
        } else {
          setResourceRead((prev) => ({ ...prev, [key]: { status: 'error', error: formatError(res.error) } }))
        }
      } catch (cause) {
        setResourceRead((prev) => ({
          ...prev,
          [key]: { status: 'error', error: (cause as Error)?.message ?? String(cause) }
        }))
      }
    },
    [mcpApi, formatError, t]
  )

  const setPromptArg = useCallback((key: string, argName: string, value: string): void => {
    setPromptArgValues((prev) => ({ ...prev, [key]: { ...(prev[key] ?? {}), [argName]: value } }))
  }, [])

  const executePrompt = useCallback(
    async (serverId: string, prompt: McpPromptView): Promise<void> => {
      const key = `${serverId}::${prompt.name}`
      const values = promptArgValues[key] ?? {}
      const invalid = validatePromptArgs(prompt, values)
      if (invalid) {
        setPromptGet((prev) => ({ ...prev, [key]: { status: 'error', error: invalid } }))
        return
      }
      if (!mcpApi) {
        setPromptGet((prev) => ({
          ...prev,
          [key]: { status: 'error', error: t('settings.eureka.mcp.errorBridgeUnavailable') }
        }))
        return
      }
      const args: Record<string, string> = {}
      for (const arg of prompt.arguments) {
        const value = values[arg.name]
        if (typeof value === 'string' && value.trim() !== '') args[arg.name] = value
      }
      setPromptGet((prev) => ({ ...prev, [key]: { status: 'loading' } }))
      try {
        const res = await mcpApi.getPrompt(serverId, prompt.name, args)
        if (res.success && res.data) {
          const normalized = formatNormalizedResult(res.data)
          setPromptGet((prev) => ({
            ...prev,
            [key]: { status: 'loaded', content: normalized.content, attachments: normalized.attachments }
          }))
        } else {
          setPromptGet((prev) => ({ ...prev, [key]: { status: 'error', error: formatError(res.error) } }))
        }
      } catch (cause) {
        setPromptGet((prev) => ({
          ...prev,
          [key]: { status: 'error', error: (cause as Error)?.message ?? String(cause) }
        }))
      }
    },
    [mcpApi, promptArgValues, formatError, t]
  )

  const handlePromptGetClick = useCallback(
    (serverId: string, prompt: McpPromptView): void => {
      const key = `${serverId}::${prompt.name}`
      if (prompt.arguments.length === 0) {
        void executePrompt(serverId, prompt)
        return
      }
      setPromptFormOpen((prev) => ({ ...prev, [key]: !prev[key] }))
    },
    [executePrompt]
  )

  const renderArtifact = (att: McpAttachmentView): ReactNode => {
    const id = att.id
    const state = artifactState[id]
    const loading = state?.status === 'loading'
    return (
      <div key={id} data-eureka-mcp-artifact={id} style={{ ...hintStyle, marginTop: 4 }}>
        <button
          type="button"
          data-eureka-mcp-artifact-view={id}
          style={{ ...buttonStyle, fontSize: 12 }}
          disabled={loading}
          onClick={() => void handleViewArtifact(att)}>
          {t('settings.eureka.mcp.artifactView')}
        </button>
        <span style={{ marginLeft: 8 }}>{artifactLabel(att)}</span>
        {loading ? <span style={{ marginLeft: 8 }}>{t('settings.eureka.mcp.loading')}</span> : null}
        {state?.status === 'error' ? (
          <span
            data-eureka-mcp-artifact-error={id}
            style={{ marginLeft: 8, color: 'var(--color-error, #d4380d)' }}>
            {t('settings.eureka.mcp.artifactLoadFailed')}: {state.error}
          </span>
        ) : null}
        {state?.status === 'loaded' ? (
          state.mimeType.startsWith('image/') ? (
            <div style={{ marginTop: 4 }}>
              <img
                data-eureka-mcp-artifact-image={id}
                src={state.dataUrl}
                alt={artifactLabel(att)}
                style={{
                  maxHeight: 120,
                  maxWidth: 240,
                  borderRadius: 4,
                  border: '0.5px solid var(--color-border)'
                }}
              />
            </div>
          ) : (
            <div style={{ marginTop: 4 }}>
              <a data-eureka-mcp-artifact-download={id} href={state.dataUrl} download={id} style={{ fontSize: 12 }}>
                {(att.path || id) + ` (${state.mimeType})`}
              </a>
            </div>
          )
        ) : null}
      </div>
    )
  }

  const renderBrowse = (server: McpServerEntryView): ReactNode => {
    const rs = resourcesState[server.id] ?? emptyResourcesBrowse()
    const ps = promptsState[server.id] ?? emptyPromptsBrowse()
    return (
      <div
        data-eureka-mcp-browse={server.id}
        style={{
          marginTop: 8,
          display: 'flex',
          flexDirection: 'column',
          gap: 10,
          borderTop: '0.5px solid var(--color-border)',
          paddingTop: 8
        }}>
        <div>
          <strong style={{ fontSize: 13 }}>{t('settings.eureka.mcp.resourcesTitle')}</strong>
          {rs.status === 'loading' ? <div style={hintStyle}>{t('settings.eureka.mcp.loading')}</div> : null}
          {rs.status === 'unsupported' ? (
            <div data-eureka-mcp-resources-unsupported={server.id} style={hintStyle}>
              {t('settings.eureka.mcp.resourcesUnsupported')}
            </div>
          ) : null}
          {rs.status === 'error' ? (
            <div
              data-eureka-mcp-resources-error={server.id}
              style={{ ...hintStyle, color: 'var(--color-error, #d4380d)' }}>
              {rs.error}
            </div>
          ) : null}
          {rs.status === 'loaded' ? (
            rs.resources.length === 0 && rs.templates.length === 0 ? (
              <div style={hintStyle}>{t('settings.eureka.mcp.resourcesEmpty')}</div>
            ) : (
              <div
                data-eureka-mcp-resources={server.id}
                style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                {rs.resources.map((resource) => {
                  const key = `${server.id}::${resource.uri}`
                  const read = resourceRead[key]
                  return (
                    <div
                      key={resource.uri}
                      data-eureka-mcp-resource={`${server.id}:${resource.uri}`}
                      style={{ ...hintStyle, paddingLeft: 8 }}>
                      <div>
                        <code>{resource.uri}</code>
                        {resource.name ? <span> — {resource.name}</span> : null}
                        {resource.mimeType ? <span style={{ marginLeft: 6 }}>({resource.mimeType})</span> : null}
                      </div>
                      <button
                        type="button"
                        style={{ ...buttonStyle, fontSize: 12, marginTop: 4 }}
                        data-eureka-mcp-resource-read={key}
                        disabled={read?.status === 'loading'}
                        onClick={() => void handleReadResource(server.id, resource.uri)}>
                        {t('settings.eureka.mcp.resourceRead')}
                      </button>
                      {read?.status === 'loading' ? (
                        <span style={{ marginLeft: 8 }}>{t('settings.eureka.mcp.loading')}</span>
                      ) : null}
                      {read?.status === 'error' ? (
                        <span
                          data-eureka-mcp-resource-read-error={key}
                          style={{ marginLeft: 8, color: 'var(--color-error, #d4380d)' }}>
                          {read.error}
                        </span>
                      ) : null}
                      {read?.status === 'loaded' ? (
                        <div style={{ marginTop: 4 }}>
                          <pre
                            data-eureka-mcp-resource-read-content={key}
                            style={{
                              whiteSpace: 'pre-wrap',
                              wordBreak: 'break-word',
                              maxHeight: 160,
                              overflow: 'auto',
                              background: 'var(--color-background-soft)',
                              padding: 6,
                              borderRadius: 4,
                              fontSize: 12,
                              margin: 0
                            }}>
                            {read.content || t('settings.eureka.mcp.resourceNoText')}
                          </pre>
                          {(read.attachments ?? []).map((att) => renderArtifact(att))}
                        </div>
                      ) : null}
                    </div>
                  )
                })}
                {rs.templates.length > 0 ? (
                  <div data-eureka-mcp-resource-templates={server.id} style={{ ...hintStyle, marginTop: 4 }}>
                    {t('settings.eureka.mcp.resourceTemplates')}:
                    {rs.templates.map((tpl) => (
                      <div key={tpl.uriTemplate} style={{ paddingLeft: 8 }}>
                        <code>{tpl.uriTemplate}</code>
                        {tpl.description ? <span> — {tpl.description}</span> : null}
                      </div>
                    ))}
                  </div>
                ) : null}
              </div>
            )
          ) : null}
        </div>
        <div>
          <strong style={{ fontSize: 13 }}>{t('settings.eureka.mcp.promptsTitle')}</strong>
          {ps.status === 'loading' ? <div style={hintStyle}>{t('settings.eureka.mcp.loading')}</div> : null}
          {ps.status === 'unsupported' ? (
            <div data-eureka-mcp-prompts-unsupported={server.id} style={hintStyle}>
              {t('settings.eureka.mcp.promptsUnsupported')}
            </div>
          ) : null}
          {ps.status === 'error' ? (
            <div
              data-eureka-mcp-prompts-error={server.id}
              style={{ ...hintStyle, color: 'var(--color-error, #d4380d)' }}>
              {ps.error}
            </div>
          ) : null}
          {ps.status === 'loaded' ? (
            ps.prompts.length === 0 ? (
              <div style={hintStyle}>{t('settings.eureka.mcp.promptsEmpty')}</div>
            ) : (
              <div
                data-eureka-mcp-prompts={server.id}
                style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                {ps.prompts.map((prompt) => {
                  const key = `${server.id}::${prompt.name}`
                  const formOpen = Boolean(promptFormOpen[key])
                  const values = promptArgValues[key] ?? {}
                  const got = promptGet[key]
                  return (
                    <div
                      key={prompt.name}
                      data-eureka-mcp-prompt={`${server.id}:${prompt.name}`}
                      style={{ ...hintStyle, paddingLeft: 8 }}>
                      <div>
                        <code>{prompt.name}</code>
                        {prompt.description ? <span> — {prompt.description}</span> : null}
                        {prompt.arguments.length > 0 ? (
                          <span style={{ marginLeft: 6 }}>
                            ({prompt.arguments.map((arg) => (arg.required ? `${arg.name}*` : arg.name)).join(', ')})
                          </span>
                        ) : null}
                      </div>
                      <button
                        type="button"
                        style={{ ...buttonStyle, fontSize: 12, marginTop: 4 }}
                        data-eureka-mcp-prompt-get={key}
                        disabled={got?.status === 'loading'}
                        onClick={() => handlePromptGetClick(server.id, prompt)}>
                        {t('settings.eureka.mcp.promptGet')}
                      </button>
                      {formOpen && prompt.arguments.length > 0 ? (
                        <div
                          data-eureka-mcp-prompt-form={key}
                          style={{ marginTop: 6, display: 'flex', flexDirection: 'column', gap: 6 }}>
                          {prompt.arguments.map((arg) => (
                            <label key={arg.name} style={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
                              <span>
                                {arg.name}
                                {arg.required ? ' *' : ''}
                                {arg.description ? ` — ${arg.description}` : ''}
                              </span>
                              <input
                                type="text"
                                data-eureka-mcp-prompt-arg={`${key}:${arg.name}`}
                                value={values[arg.name] ?? ''}
                                onChange={(event) => setPromptArg(key, arg.name, event.target.value)}
                                style={{ ...inputStyle, width: '100%' }}
                              />
                            </label>
                          ))}
                          <div>
                            <button
                              type="button"
                              style={{ ...buttonStyle, fontSize: 12 }}
                              data-eureka-mcp-prompt-get-submit={key}
                              disabled={got?.status === 'loading'}
                              onClick={() => void executePrompt(server.id, prompt)}>
                              {t('settings.eureka.mcp.promptGet')}
                            </button>
                          </div>
                        </div>
                      ) : null}
                      {got?.status === 'loading' ? (
                        <span style={{ marginLeft: 8 }}>{t('settings.eureka.mcp.loading')}</span>
                      ) : null}
                      {got?.status === 'error' ? (
                        <span
                          data-eureka-mcp-prompt-get-error={key}
                          style={{ marginLeft: 8, color: 'var(--color-error, #d4380d)' }}>
                          {got.error}
                        </span>
                      ) : null}
                      {got?.status === 'loaded' ? (
                        <div style={{ marginTop: 4 }}>
                          <pre
                            data-eureka-mcp-prompt-get-content={key}
                            style={{
                              whiteSpace: 'pre-wrap',
                              wordBreak: 'break-word',
                              maxHeight: 200,
                              overflow: 'auto',
                              background: 'var(--color-background-soft)',
                              padding: 6,
                              borderRadius: 4,
                              fontSize: 12,
                              margin: 0
                            }}>
                            {got.content || t('settings.eureka.mcp.resourceNoText')}
                          </pre>
                          {(got.attachments ?? []).map((att) => renderArtifact(att))}
                        </div>
                      ) : null}
                    </div>
                  )
                })}
              </div>
            )
          ) : null}
        </div>
      </div>
    )
  }

  const statusText = (() => {
    if (status === 'loaded') return t('settings.eureka.mcp.statusLoaded')
    if (status === 'saved') return t('settings.eureka.mcp.statusSaved')
    if (status === 'reloaded') return t('settings.eureka.mcp.statusReloaded')
    if (status === 'loading') return t('settings.eureka.mcp.loading')
    if (status === 'error') return t('settings.eureka.mcp.statusError')
    return ''
  })()

  const servers = snapshot?.servers ?? []

  return (
    <div data-eureka-mcp-root="true" data-eureka-mcp-status={status}>
      <SettingTitle>{t('settings.eureka.mcp.title')}</SettingTitle>
      <SettingDivider />
      <SettingDescription>{t('settings.eureka.mcp.description')}</SettingDescription>
      {snapshot ? (
        <div style={{ ...hintStyle, marginTop: 6 }}>
          <div data-eureka-mcp-config-path={snapshot.config_path}>
            {t('settings.eureka.mcp.configPath')}: {snapshot.config_path || '—'}
          </div>
          <div data-eureka-mcp-repo-root={snapshot.repo_root}>
            {t('settings.eureka.mcp.repoRoot')}: {snapshot.repo_root || '—'}
          </div>
        </div>
      ) : null}

      <div style={{ ...rowStyle, gap: 12, marginTop: 12 }}>
        <button type="button" data-eureka-mcp-add="true" style={buttonStyle} disabled={busy} onClick={openAdd}>
          {t('settings.eureka.mcp.addServer')}
        </button>
        <button type="button" data-eureka-mcp-refresh="true" style={buttonStyle} disabled={busy} onClick={() => void refresh()}>
          {t('settings.eureka.mcp.refresh')}
        </button>
        <button type="button" data-eureka-mcp-reload="true" style={buttonStyle} disabled={busy} onClick={() => void handleReload()}>
          {t('settings.eureka.mcp.reload')}
        </button>
        <button
          type="button"
          data-eureka-mcp-self-check="true"
          style={buttonStyle}
          disabled={busy || diagnosticsStatus === 'loading'}
          onClick={() => void handleSelfCheck()}>
          {diagnosticsStatus === 'loading'
            ? t('settings.eureka.mcp.loading')
            : t('settings.eureka.mcp.selfCheck')}
        </button>
        <button
          type="button"
          data-eureka-mcp-save="true"
          style={buttonStyle}
          disabled={busy || !snapshot}
          onClick={() => void handleSaveAll()}>
          {t('settings.eureka.mcp.save')}
        </button>
      </div>

      <div
        data-eureka-mcp-status-text={status}
        data-eureka-mcp-error={error ?? ''}
        style={{ ...hintStyle, marginTop: 8, color: error ? 'var(--color-error, #d4380d)' : undefined }}>
        {error ?? statusText}
      </div>

      {diagnosticsStatus !== 'idle' ? (
        <div
          data-eureka-mcp-diagnostics={diagnosticsStatus}
          style={{
            marginTop: 10,
            border: '0.5px solid var(--color-border)',
            borderRadius: 8,
            padding: 10
          }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <strong>{t('settings.eureka.mcp.selfCheckTitle')}</strong>
            <span style={{ ...hintStyle, fontStyle: 'italic' }}>
              {diagnosticsStatus === 'loading'
                ? t('settings.eureka.mcp.loading')
                : diagnosticsStatus === 'error'
                  ? t('settings.eureka.mcp.statusError')
                  : t('settings.eureka.mcp.diagLoaded')}
            </span>
          </div>
          {diagnosticsError ? (
            <div
              data-eureka-mcp-diagnostics-error={diagnosticsError}
              style={{ ...hintStyle, color: 'var(--color-error, #d4380d)' }}>
              {t('settings.eureka.mcp.selfCheckError')}: {diagnosticsError}
            </div>
          ) : null}
          {diagnostics ? (
            <div style={{ ...hintStyle, marginTop: 6, display: 'flex', flexDirection: 'column', gap: 4 }}>
              <div data-eureka-mcp-diagnostics-enabled={String(diagnostics.enabled)}>
                {t('settings.eureka.mcp.diagEnabled')}:{' '}
                {diagnostics.enabled ? t('settings.eureka.mcp.diagYes') : t('settings.eureka.mcp.diagNo')}
              </div>
              <div>{t('settings.eureka.mcp.configPath')}: {diagnostics.configPath || '—'}</div>
              <div>{t('settings.eureka.mcp.repoRoot')}: {diagnostics.repoRoot || '—'}</div>
              <div
                data-eureka-mcp-diagnostics-tool-counts={`${diagnostics.builtinTools.length}/${diagnostics.mcpTools.length}/${diagnostics.modelToolCount}`}>
                {t('settings.eureka.mcp.diagToolCounts', {
                  builtin: diagnostics.builtinTools.length,
                  mcp: diagnostics.mcpTools.length,
                  model: diagnostics.modelToolCount
                })}
              </div>
              <div data-eureka-mcp-diagnostics-counters="true">
                {t('settings.eureka.mcp.diagCounters', {
                  calls: diagnostics.counters.calls,
                  errors: diagnostics.counters.errors,
                  artifacts: diagnostics.counters.artifacts
                })}
              </div>
              {diagnostics.servers.map((server) => (
                <div
                  key={server.id}
                  data-eureka-mcp-diagnostics-server={server.id}
                  data-state={server.state}>
                  <strong>{server.id}</strong> — {stateLabel(server.state)} ·{' '}
                  {t('settings.eureka.mcp.toolCount', { count: server.tools })}
                  {server.lastError ? (
                    <span style={{ color: 'var(--color-error, #d4380d)' }}> · {server.lastError}</span>
                  ) : null}
                </div>
              ))}
              <div style={{ marginTop: 4 }}>
                <button
                  type="button"
                  data-eureka-mcp-diagnostics-toggle-tools="true"
                  style={{ ...buttonStyle, fontSize: 12 }}
                  onClick={() => setDiagToolsExpanded((value) => !value)}>
                  {diagToolsExpanded
                    ? t('settings.eureka.mcp.hideTools')
                    : t('settings.eureka.mcp.showTools')}{' '}
                  ({t('settings.eureka.mcp.modelTools')} {diagnostics.mcpTools.length})
                </button>
              </div>
              {diagToolsExpanded ? (
                diagnostics.mcpTools.length === 0 ? (
                  <div style={hintStyle}>{t('settings.eureka.mcp.toolsEmpty')}</div>
                ) : (
                  <div
                    data-eureka-mcp-diagnostics-tools="true"
                    style={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
                    {diagnostics.mcpTools.map((name) => (
                      <code key={name} data-eureka-mcp-diagnostics-tool={name}>
                        {name}
                      </code>
                    ))}
                  </div>
                )
              ) : null}
              <div
                data-eureka-mcp-diagnostics-logs={diagnostics.logs.length}
                style={{ marginTop: 4, display: 'flex', flexDirection: 'column', gap: 2 }}>
                <div>
                  {t('settings.eureka.mcp.logs')} ({diagnostics.logs.length})
                </div>
                {diagnostics.logs.length === 0 ? (
                  <div style={hintStyle}>{t('settings.eureka.mcp.logsEmpty')}</div>
                ) : (
                  diagnostics.logs.map((log, index) => (
                    <div key={index} style={{ fontFamily: 'monospace', fontSize: 11 }}>
                      {log.level ? `[${log.level}] ` : ''}
                      {log.server ? `${log.server}: ` : ''}
                      {log.message ?? ''}
                    </div>
                  ))
                )}
              </div>
              <div
                data-eureka-mcp-artifact-probe="true"
                style={{ marginTop: 6, display: 'flex', alignItems: 'center', flexWrap: 'wrap', gap: 6 }}>
                <label htmlFor="eureka-mcp-artifact-id">{t('settings.eureka.mcp.artifactProbe')}</label>
                <input
                  id="eureka-mcp-artifact-id"
                  type="text"
                  spellCheck={false}
                  autoComplete="off"
                  value={artifactProbeId}
                  placeholder={t('settings.eureka.mcp.artifactProbePlaceholder')}
                  onChange={(event) => setArtifactProbeId(event.target.value)}
                  style={{ ...inputStyle, width: 200, fontFamily: 'monospace' }}
                />
                <button
                  type="button"
                  data-eureka-mcp-artifact-probe-view="true"
                  style={{ ...buttonStyle, fontSize: 12 }}
                  disabled={!artifactProbeId.trim() || artifactState[artifactProbeId.trim()]?.status === 'loading'}
                  onClick={handleProbeArtifact}>
                  {t('settings.eureka.mcp.artifactView')}
                </button>
                {artifactProbeId.trim() ? renderArtifact({ id: artifactProbeId.trim(), kind: 'artifact' }) : null}
              </div>
              {diagnostics.attachments.length > 0 ? (
                <div
                  data-eureka-mcp-diagnostics-attachments={diagnostics.attachments.length}
                  style={{ marginTop: 6 }}>
                  {diagnostics.attachments.map((att) => renderArtifact(att))}
                </div>
              ) : null}
            </div>
          ) : null}
        </div>
      ) : null}

      <div style={{ marginTop: 10, display: 'flex', flexDirection: 'column', gap: 8 }}>
        {!snapshot && status !== 'loading' ? <div style={hintStyle}>{t('settings.eureka.mcp.empty')}</div> : null}
        {snapshot && servers.length === 0 ? <div style={hintStyle}>{t('settings.eureka.mcp.empty')}</div> : null}
        {servers.map((server) => {
          const tools = server.status?.tools ?? []
          return (
            <div
              key={server.id}
              data-eureka-mcp-server={server.id}
              data-type={server.type}
              data-state={server.status?.state ?? 'disabled'}
              style={{ border: '0.5px solid var(--color-border)', borderRadius: 8, padding: 10 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
                <strong data-eureka-mcp-server-id={server.id}>{server.id}</strong>
                <span data-eureka-mcp-server-type={server.type} style={hintStyle}>
                  {server.type}
                </span>
                <label style={{ display: 'inline-flex', alignItems: 'center', gap: 6, fontSize: 13 }}>
                  <input
                    type="checkbox"
                    role="switch"
                    data-eureka-mcp-enabled={server.id}
                    checked={Boolean(server.enabled)}
                    disabled={busy}
                    onChange={(event) => void handleToggle(server, event.target.checked)}
                  />
                  {t('settings.eureka.mcp.fieldEnabled')}
                </label>
                <span
                  data-eureka-mcp-status={server.status?.state ?? 'disabled'}
                  data-eureka-mcp-server-status={server.id}
                  style={{ ...hintStyle, fontStyle: 'italic' }}>
                  {stateLabel(server.status?.state ?? 'disabled')}
                </span>
                <span data-eureka-mcp-tool-count={server.id} style={hintStyle}>
                  {t('settings.eureka.mcp.toolCount', { count: tools.length })}
                </span>
                <span
                  data-eureka-mcp-allowed-agents={server.id}
                  data-allowed-agents={formatAllowedAgents(server.config?.allowedAgents) || '__all__'}
                  style={hintStyle}>
                  {t('settings.eureka.mcp.allowedAgentsLabel')}:{' '}
                  {formatAllowedAgents(server.config?.allowedAgents) || t('settings.eureka.mcp.allowedAgentsAll')}
                </span>
                <span style={{ marginLeft: 'auto', display: 'inline-flex', gap: 8 }}>
                  <button type="button" style={buttonStyle} disabled={busy} data-eureka-mcp-edit={server.id} onClick={() => openEdit(server)}>
                    {t('settings.eureka.mcp.edit')}
                  </button>
                  <button type="button" style={buttonStyle} disabled={busy} data-eureka-mcp-delete={server.id} onClick={() => void handleDelete(server.id)}>
                    {t('settings.eureka.mcp.delete')}
                  </button>
                </span>
              </div>
              {server.status?.error ? (
                <div data-eureka-mcp-server-error={server.id} style={{ ...hintStyle, color: 'var(--color-error, #d4380d)' }}>
                  {server.status.error}
                </div>
              ) : null}
              <div style={{ marginTop: 6, display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                <button
                  type="button"
                  style={{ ...buttonStyle, fontSize: 12 }}
                  data-eureka-mcp-toggle-tools={server.id}
                  onClick={() => setExpanded((prev) => ({ ...prev, [server.id]: !prev[server.id] }))}>
                  {expanded[server.id] ? t('settings.eureka.mcp.hideTools') : t('settings.eureka.mcp.showTools')}
                </button>
                <button
                  type="button"
                  style={{ ...buttonStyle, fontSize: 12 }}
                  data-eureka-mcp-toggle-browse={server.id}
                  disabled={(server.status?.state ?? 'disabled') !== 'connected'}
                  onClick={() => toggleBrowse(server.id)}>
                  {browseExpanded[server.id]
                    ? t('settings.eureka.mcp.hideBrowse')
                    : t('settings.eureka.mcp.showBrowse')}
                </button>
              </div>
              {expanded[server.id] ? (
                <div style={{ marginTop: 6, display: 'flex', flexDirection: 'column', gap: 4 }}>
                  {tools.length === 0 ? (
                    <div style={hintStyle}>{t('settings.eureka.mcp.toolsEmpty')}</div>
                  ) : (
                    tools.map((tool) => (
                      <div
                        key={tool.name}
                        data-eureka-mcp-tool={`${server.id}:${tool.name}`}
                        style={{ ...hintStyle, paddingLeft: 8 }}>
                        <code>{tool.name}</code>
                        {tool.description ? <span> — {tool.description}</span> : null}
                      </div>
                    ))
                  )}
                </div>
              ) : null}
              {browseExpanded[server.id] ? renderBrowse(server) : null}
            </div>
          )
        })}
      </div>

      {editor ? (
        <div style={mcpOverlayStyle} data-eureka-mcp-editor="true">
          <div style={mcpModalStyle}>
            <SettingTitle>
              {editor.mode === 'add' ? t('settings.eureka.mcp.editorTitleAdd') : t('settings.eureka.mcp.editorTitleEdit')}
            </SettingTitle>
            <SettingDivider />

            <div style={{ display: 'flex', flexDirection: 'column', gap: 10, marginTop: 8 }}>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
                <label htmlFor="eureka-mcp-id">{t('settings.eureka.mcp.fieldId')}</label>
                <input
                  id="eureka-mcp-id"
                  data-eureka-mcp-form-id="true"
                  type="text"
                  spellCheck={false}
                  autoComplete="off"
                  value={editor.form.id}
                  readOnly={editor.mode === 'edit'}
                  onChange={(event) => patchForm({ id: event.target.value })}
                  style={inputStyle}
                />
                <div style={hintStyle}>{t('settings.eureka.mcp.fieldIdHint')}</div>
              </div>

              <div style={{ display: 'flex', gap: 16 }}>
                <label style={{ display: 'inline-flex', gap: 6, alignItems: 'center' }}>
                  <input
                    type="radio"
                    name="eureka-mcp-type"
                    data-eureka-mcp-type-local="true"
                    checked={editor.form.type === 'local'}
                    onChange={() => patchForm({ type: 'local' })}
                  />
                  {t('settings.eureka.mcp.typeLocal')}
                </label>
                <label style={{ display: 'inline-flex', gap: 6, alignItems: 'center' }}>
                  <input
                    type="radio"
                    name="eureka-mcp-type"
                    data-eureka-mcp-type-remote="true"
                    checked={editor.form.type === 'remote'}
                    onChange={() => patchForm({ type: 'remote' })}
                  />
                  {t('settings.eureka.mcp.typeRemote')}
                </label>
              </div>

              {editor.form.type === 'local' ? (
                <>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
                    <label htmlFor="eureka-mcp-command">{t('settings.eureka.mcp.fieldCommand')}</label>
                    <textarea
                      id="eureka-mcp-command"
                      data-eureka-mcp-form-command="true"
                      value={editor.form.commandText}
                      onChange={(event) => patchForm({ commandText: event.target.value })}
                      style={mcpTextareaStyle}
                    />
                    <div style={hintStyle}>{t('settings.eureka.mcp.fieldCommandHint')}</div>
                  </div>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
                    <label htmlFor="eureka-mcp-environment">{t('settings.eureka.mcp.fieldEnvironment')}</label>
                    <textarea
                      id="eureka-mcp-environment"
                      data-eureka-mcp-form-environment="true"
                      value={editor.form.environmentText}
                      onChange={(event) => patchForm({ environmentText: event.target.value })}
                      style={mcpTextareaStyle}
                    />
                    <div style={hintStyle}>{t('settings.eureka.mcp.fieldEnvironmentHint')}</div>
                  </div>
                </>
              ) : (
                <>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
                    <label htmlFor="eureka-mcp-url">{t('settings.eureka.mcp.fieldUrl')}</label>
                    <input
                      id="eureka-mcp-url"
                      data-eureka-mcp-form-url="true"
                      type="text"
                      spellCheck={false}
                      autoComplete="off"
                      value={editor.form.url}
                      onChange={(event) => patchForm({ url: event.target.value })}
                      style={inputStyle}
                    />
                    <div style={hintStyle}>{t('settings.eureka.mcp.fieldUrlHint')}</div>
                  </div>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
                    <label htmlFor="eureka-mcp-headers">{t('settings.eureka.mcp.fieldHeaders')}</label>
                    <textarea
                      id="eureka-mcp-headers"
                      data-eureka-mcp-form-headers="true"
                      value={editor.form.headersText}
                      onChange={(event) => patchForm({ headersText: event.target.value })}
                      style={mcpTextareaStyle}
                    />
                    <div style={hintStyle}>{t('settings.eureka.mcp.fieldHeadersHint')}</div>
                  </div>
                </>
              )}

              <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                <label style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                  <input
                    type="checkbox"
                    role="switch"
                    data-eureka-mcp-form-enabled="true"
                    checked={editor.form.enabled}
                    onChange={(event) => patchForm({ enabled: event.target.checked })}
                  />
                  {t('settings.eureka.mcp.fieldEnabled')}
                </label>
              </div>

              <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                <label htmlFor="eureka-mcp-timeout">{t('settings.eureka.mcp.fieldTimeout')}</label>
                <input
                  id="eureka-mcp-timeout"
                  data-eureka-mcp-form-timeout="true"
                  type="number"
                  min={0}
                  value={editor.form.timeout}
                  onChange={(event) => patchForm({ timeout: Number(event.target.value) })}
                  style={{ ...inputStyle, width: 140 }}
                />
              </div>
              <div style={hintStyle}>{t('settings.eureka.mcp.fieldTimeoutHint')}</div>

              <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
                <label htmlFor="eureka-mcp-allowed-agents">{t('settings.eureka.mcp.fieldAllowedAgents')}</label>
                <input
                  id="eureka-mcp-allowed-agents"
                  data-eureka-mcp-form-allowed-agents="true"
                  type="text"
                  spellCheck={false}
                  autoComplete="off"
                  value={editor.form.allowedAgentsText}
                  placeholder={t('settings.eureka.mcp.fieldAllowedAgentsPlaceholder')}
                  onChange={(event) => patchForm({ allowedAgentsText: event.target.value })}
                  style={inputStyle}
                />
                <div style={hintStyle}>{t('settings.eureka.mcp.fieldAllowedAgentsHint')}</div>
              </div>

              {formError ? (
                <div data-eureka-mcp-form-error={formError} style={{ ...hintStyle, color: 'var(--color-error, #d4380d)' }}>
                  {formError}
                </div>
              ) : null}
              {testResult ? (
                <div
                  data-eureka-mcp-test-result={testResult.ok ? 'ok' : 'error'}
                  style={{ ...hintStyle, color: testResult.ok ? 'var(--color-success, #389e0d)' : 'var(--color-error, #d4380d)' }}>
                  {testResult.message}
                </div>
              ) : null}
              {testResult && hasAttachments(testResult) ? (
                <div data-eureka-mcp-test-attachments={testResult.attachments?.length ?? 0}>
                  {(testResult.attachments ?? []).map((att) => renderArtifact(att))}
                </div>
              ) : null}

              <div style={{ display: 'flex', gap: 12, marginTop: 4 }}>
                <button type="button" data-eureka-mcp-test="true" style={buttonStyle} disabled={busy} onClick={() => void handleTest()}>
                  {t('settings.eureka.mcp.testConnection')}
                </button>
                <button type="button" data-eureka-mcp-form-save="true" style={buttonStyle} disabled={busy} onClick={() => void submitEditor()}>
                  {t('settings.eureka.mcp.save')}
                </button>
                <button
                  type="button"
                  data-eureka-mcp-form-cancel="true"
                  style={buttonStyle}
                  disabled={busy}
                  onClick={() => {
                    setEditor(null)
                    setFormError(null)
                    setTestResult(null)
                  }}>
                  {t('settings.eureka.mcp.cancel')}
                </button>
              </div>
            </div>
          </div>
        </div>
      ) : null}
    </div>
  )
}

const EurekaSearchFocusAnchor: FC<{ targetId: string }> = ({ targetId }) => {
  const location = useLocation()
  const focusSection = (location.state as { focusSection?: string } | null)?.focusSection
  useEffect(() => {
    if (focusSection !== 'eureka-search') return
    if (typeof document === 'undefined') return
    const element = document.getElementById(targetId)
    if (!element) return
    const scrollIntoView = (element as { scrollIntoView?: (arg?: ScrollIntoViewOptions) => void }).scrollIntoView
    if (typeof scrollIntoView !== 'function') return
    try {
      scrollIntoView.call(element, { block: 'start', behavior: 'smooth' })
    } catch {
      // 滚动不可用时忽略，不影响设置页功能
    }
  }, [focusSection, targetId, location.key])
  return null
}

const EurekaConfigSettings: FC = () => {
  const { theme } = useTheme()
  const { t } = useTranslation()
  const inRouter = useInRouterContext()
  const [root, setRoot] = useState<string>(() => readStorage(EUREKA_PROBE_ROOT_STORAGE_KEY))
  const latestRootRef = useRef<string>(root)
  const initialRootLoadRef = useRef<boolean>(false)
  const [globalRoot, setGlobalRoot] = useState<string>(() => readStorage(EUREKA_GLOBAL_ROOT_STORAGE_KEY))
  const [scope, setScope] = useState<EurekaScope>('project')
  const [migration, setMigration] = useState<EurekaMigrationMode>('compat')
  const [mask, setMask] = useState<EurekaMaskMode>('compat')
  const [initialized] = useState<boolean>(true)
  const [governancePromptOpen, setGovernancePromptOpen] = useState<boolean>(false)
  const [error, setError] = useState<string | null>(null)
  const [status, setStatus] = useState<string>('idle')
  const [effective, setEffective] = useState<{
    source: string
    scope: string
    migration: string
    mask: string
    initialized: boolean
  } | null>(null)
  const [migrationOpen, setMigrationOpen] = useState(false)
  const [migrationWritten, setMigrationWritten] = useState<string | null>(null)
  const [searchFiles, setSearchFiles] = useState<SearchFilesInput>(() => ({ ...DEFAULT_SEARCH_FILES_INPUT }))
  const [searchFilesWarnings, setSearchFilesWarnings] = useState<string[]>([])
  const [searchFilesError, setSearchFilesError] = useState<string | null>(null)
  const [searchFilesStatus, setSearchFilesStatus] = useState<string>('idle')
  const [uploadStatus, setUploadStatus] = useState<'idle' | 'uploading' | 'success' | 'error'>('idle')
  const [uploadError, setUploadError] = useState<{ code: string; message: string } | null>(null)
  const [uploadFilePath, setUploadFilePath] = useState<string>('')
  const [uploadFileName, setUploadFileName] = useState<string>('')
  const [uploadPurposeOverride, setUploadPurposeOverride] = useState<AttachmentPurpose | null>(null)
  const [uploadedFileId, setUploadedFileId] = useState<string>('')
  const [uploadCopyState, setUploadCopyState] = useState<'idle' | 'copied' | 'failed'>('idle')

  const trimmedRoot = root.trim()
  const effectiveUploadPurpose: AttachmentPurpose = uploadPurposeOverride ?? searchFiles.filesDefaultPurpose
  const trimmedGlobalRoot = globalRoot.trim()
  const input: EurekaSettingsInput = useMemo(
    () => ({ scope, migration, mask, initialized }),
    [scope, migration, mask, initialized]
  )
  const handleRootChange = (value: string): void => {
    latestRootRef.current = value
    setRoot(value)
    persistStorage(EUREKA_PROBE_ROOT_STORAGE_KEY, value)
  }

  const handleGlobalRootChange = (value: string): void => {
    setGlobalRoot(value)
    persistStorage(EUREKA_GLOBAL_ROOT_STORAGE_KEY, value)
  }

  const refresh = useCallback(async (markStatus = true): Promise<void> => {
    if (!trimmedRoot) {
      setError('project root is required')
      setStatus('error')
      return
    }
    const projectPath = joinPath(trimmedRoot, '.eureka', 'config', 'settings.json')
    const globalPath = joinPath(trimmedGlobalRoot || joinPath(trimmedRoot, '_global'), '.eureka', 'config', 'settings.json')
    const projectDoc = await readJsonIfExists(projectPath)
    const globalDoc = await readJsonIfExists(globalPath)
    const resolved = resolveSettingsLayers(
      projectDoc as EurekaSettingsDraft | null,
      globalDoc as EurekaSettingsDraft | null,
      buildSettingsDraft({ scope: 'project', migration: 'compat', mask: 'compat', initialized: false })
    )
    const doc = resolved.settings
    setEffective({
      source: resolved.source,
      scope: String(doc.scope ?? ''),
      migration: String(doc.migration?.mode ?? ''),
      mask: String(doc.mask?.mode ?? ''),
      initialized: Boolean(doc.eureka?.initialized)
    })
    setError(null)
    if (markStatus) setStatus('refreshed')
  }, [trimmedRoot, trimmedGlobalRoot])

  const apply = useCallback(async (): Promise<void> => {
    const invalid = validateSettingsInput(input)
    if (invalid) {
      setError(invalid)
      setStatus('rejected')
      return
    }
    if (!trimmedRoot) {
      setError('project root is required')
      setStatus('error')
      return
    }
    if (scope === 'global' && !trimmedGlobalRoot) {
      setError('global root is required for scope=global')
      setStatus('error')
      return
    }
    const doc = buildSettingsDraft(input)
    const path = settingsPathFor(trimmedRoot, scope, trimmedGlobalRoot)
    try {
      await writeJson(path, doc)
      setError(null)
      setStatus('applied')
      await refresh(false)
    } catch (cause) {
      setError((cause as Error)?.message ?? 'apply failed')
      setStatus('error')
    }
  }, [input, trimmedRoot, trimmedGlobalRoot, scope, refresh])

  const handleMigrationConfirm = useCallback(
    async (selection: MigrationSelection): Promise<void> => {
      if (!trimmedRoot) {
        setError('project root is required')
        setStatus('error')
        return
      }
      const path = joinPath(trimmedRoot, '.eureka', 'config', 'migration.json')
      try {
        await writeJson(path, selection)
        setMigrationWritten(path)
        setError(null)
        setStatus('migration-written')
        setMigrationOpen(false)
      } catch (cause) {
        setError((cause as Error)?.message ?? 'migration selection write failed')
        setStatus('error')
      }
    },
    [trimmedRoot]
  )

  const patchSearchFiles = (patch: Partial<SearchFilesInput>): void => {
    setSearchFiles((prev) => ({ ...prev, ...patch }))
  }

  const loadSearchFilesForRoot = useCallback(
    async (rootValue: string): Promise<void> => {
      const normalizedRoot = (rootValue ?? '').trim()
      if (!normalizedRoot) {
        setSearchFilesError('project root is required')
        setSearchFilesStatus('error')
        return
      }
      const doc = await readJsonIfExists(searchFilesPathFor(normalizedRoot))
      const { input: parsed, warnings } = parseSearchFilesConfig(doc)
      setSearchFiles(parsed)
      if (doc === null) {
        // 首次安装尚未生成配置文件属正常状态，不当作加载失败；仅显示“尚未保存”提示。
        setSearchFilesWarnings([])
        setSearchFilesStatus('missing')
      } else {
        setSearchFilesWarnings(warnings)
        setSearchFilesStatus('loaded')
      }
      setSearchFilesError(null)
    },
    [t]
  )

  const reloadSearchFiles = useCallback(async (): Promise<void> => {
    await loadSearchFilesForRoot(trimmedRoot)
  }, [loadSearchFilesForRoot, trimmedRoot])

  const persistSearchFiles = useCallback(
    async (next: SearchFilesInput): Promise<void> => {
      if (!trimmedRoot) {
        setSearchFilesError('project root is required')
        setSearchFilesStatus('error')
        return
      }
      const invalid = validateSearchFilesInput(next)
      if (invalid) {
        setSearchFilesError(invalid)
        setSearchFilesStatus('rejected')
        return
      }
      try {
        await writeJson(searchFilesPathFor(trimmedRoot), buildSearchFilesDraft(next))
        setSearchFilesError(null)
        setSearchFilesWarnings([])
        setSearchFilesStatus('saved')
      } catch (cause) {
        setSearchFilesError((cause as Error)?.message ?? 'save failed')
        setSearchFilesStatus('error')
      }
    },
    [trimmedRoot]
  )

  const saveSearchFiles = useCallback(async (): Promise<void> => {
    await persistSearchFiles(searchFiles)
  }, [persistSearchFiles, searchFiles])

  const handleSearchProviderChange = useCallback(
    (provider: SearchProvider): void => {
      const next: SearchFilesInput = { ...searchFiles, searchProvider: provider }
      setSearchFiles(next)
      void persistSearchFiles(next)
    },
    [searchFiles, persistSearchFiles]
  )

  // 首次加载工程根 + 自动读取 search_and_files.json（只执行一次）：
  // localStorage 已有非空 root → 不覆盖；为空时回填 window.api.eurekaProject.defaultRoot() 并持久化。
  useEffect(() => {
    if (initialRootLoadRef.current) return
    initialRootLoadRef.current = true
    let getDefaultRoot: (() => Promise<string>) | undefined
    try {
      const projectApi = typeof window !== 'undefined' ? window.api?.eurekaProject : undefined
      if (typeof projectApi?.defaultRoot === 'function') {
        getDefaultRoot = () => window.api.eurekaProject.defaultRoot()
      }
    } catch {
      getDefaultRoot = undefined
    }
    void (async () => {
      const stored = readStorage(EUREKA_PROBE_ROOT_STORAGE_KEY)
      const resolved = await resolveInitialEurekaRoot(stored, getDefaultRoot)
      if (resolved.source === 'defaultRoot') {
        // 异步期间用户已输入 root → 不覆盖用户选择
        const current = latestRootRef.current.trim()
        if (current) {
          await loadSearchFilesForRoot(current)
          return
        }
        latestRootRef.current = resolved.root
        setRoot(resolved.root)
        persistStorage(EUREKA_PROBE_ROOT_STORAGE_KEY, resolved.root)
        await loadSearchFilesForRoot(resolved.root)
        return
      }
      if (resolved.source === 'stored') {
        await loadSearchFilesForRoot(latestRootRef.current.trim() || resolved.root)
        return
      }
      setSearchFilesError(resolved.reason ?? 'project root is required')
      setSearchFilesStatus('error')
    })()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const handlePickUploadFile = useCallback(async (): Promise<void> => {
    try {
      const selected = await window.api.file.select({ properties: ['openFile'] })
      const first = selected && selected.length > 0 ? selected[0] : null
      if (!first) return
      setUploadFilePath(first.path)
      setUploadFileName(first.name || first.origin_name || first.path)
      setUploadStatus('idle')
      setUploadError(null)
      setUploadedFileId('')
      setUploadCopyState('idle')
    } catch (cause) {
      setUploadError({ code: 'files_select_failed', message: (cause as Error)?.message ?? 'select failed' })
      setUploadStatus('error')
    }
  }, [])

  const handleUpload = useCallback(async (): Promise<void> => {
    if (!uploadFilePath) {
      setUploadError({ code: 'files_no_file', message: 'no file selected' })
      setUploadStatus('error')
      return
    }
    setUploadStatus('uploading')
    setUploadError(null)
    setUploadedFileId('')
    setUploadCopyState('idle')
    const outcome = await runEurekaFileUpload({
      filePath: uploadFilePath,
      purpose: effectiveUploadPurpose,
      upload: (opts) => window.api.eurekaFiles.upload(opts)
    })
    if (outcome.status === 'success') {
      setUploadedFileId(outcome.fileId)
      setUploadStatus('success')
    } else {
      setUploadError(outcome.error)
      setUploadStatus('error')
    }
  }, [uploadFilePath, effectiveUploadPurpose])

  const handleCopyFileId = useCallback(async (): Promise<void> => {
    if (!uploadedFileId) return
    try {
      await navigator.clipboard.writeText(uploadedFileId)
      setUploadCopyState('copied')
    } catch {
      setUploadCopyState('failed')
    }
  }, [uploadedFileId])

  const advancedSourceLabel = (() => {
    if (!effective) return ''
    if (effective.source === 'project') return t('settings.eureka.advanced.sourceProject')
    if (effective.source === 'global') return t('settings.eureka.advanced.sourceGlobal')
    return t('settings.eureka.advanced.sourceDefault')
  })()

  const advancedStatusText = (() => {
    if (error) {
      if (error === 'mask/dual_projection requires migration.mode=migrated') {
        return t('settings.eureka.advanced.errorInvalidCombo')
      }
      if (error === 'project root is required') {
        return t('settings.eureka.advanced.errorRootRequired')
      }
      if (error === 'global root is required for scope=global') {
        return t('settings.eureka.advanced.errorGlobalRequired')
      }
      return t('settings.eureka.advanced.statusError')
    }
    if (status === 'applied') return t('settings.eureka.advanced.statusApplied')
    if (status === 'rejected') return t('settings.eureka.advanced.statusRejected')
    if (status === 'refreshed') return t('settings.eureka.advanced.statusRefreshed')
    if (status === 'error') return t('settings.eureka.advanced.statusError')
    return ''
  })()

  const searchFilesStatusText = (() => {
    if (searchFilesStatus === 'saved') return t('settings.eureka.files.saved')
    if (searchFilesStatus === 'missing') return t('settings.eureka.files.notSaved')
    if (searchFilesStatus === 'error' || searchFilesStatus === 'rejected') {
      return t('settings.eureka.files.uploadFailed')
    }
    return ''
  })()

  return (
    <SettingContainer theme={theme}>
      {inRouter ? <EurekaSearchFocusAnchor targetId={EUREKA_SEARCH_SETTINGS_ID} /> : null}
      <SettingGroup theme={theme}>
        <SettingTitle>
          <span style={{ display: 'inline-flex', alignItems: 'center', gap: 8 }}>
            <Sparkles size={18} />
            {t('settings.eureka.title')}
          </span>
        </SettingTitle>
        <SettingDivider />
        <SettingDescription>{t('settings.eureka.description')}</SettingDescription>
        <div style={{ marginTop: 12, display: 'flex', flexDirection: 'column', gap: 6 }}>
          <label htmlFor="eureka-probe-root" style={{ fontSize: 13, color: 'var(--color-text-1)' }}>
            {t('settings.eureka.root.label')}
          </label>
          <input
            id="eureka-probe-root"
            data-eureka-config-root-input="true"
            type="text"
            spellCheck={false}
            autoComplete="off"
            placeholder={t('settings.eureka.root.placeholder')}
            value={root}
            onChange={(event) => handleRootChange(event.target.value)}
            style={inputStyle}
          />
          <div style={hintStyle}>{t('settings.eureka.root.hint')}</div>
        </div>
        <div style={{ marginTop: 12 }} data-eureka-config-probe-slot="true">
          {trimmedRoot ? <EurekaProbeButton root={trimmedRoot} /> : null}
        </div>
      </SettingGroup>

      <div id={EUREKA_SEARCH_SETTINGS_ID} data-eureka-search-settings="true">
        <SettingGroup theme={theme}>
          <SettingTitle>{t('settings.eureka.search.title')}</SettingTitle>
        <SettingDivider />
        <SettingDescription>{t('settings.eureka.search.hint')}</SettingDescription>

        <div style={rowStyle}>
          <label style={rowStyle}>
            <input
              type="checkbox"
              data-eureka-search-enabled="true"
              checked={searchFiles.searchEnabled}
              onChange={(event) => patchSearchFiles({ searchEnabled: event.target.checked })}
            />
            {t('settings.eureka.search.enableWebsearch')}
          </label>
        </div>
        <div style={rowStyle} data-eureka-search-provider={searchFiles.searchProvider}>
          <span>{t('settings.eureka.search.providerLabel')}</span>
        </div>
        <div
          role="radiogroup"
          aria-label={t('settings.eureka.search.providerLabel')}
          style={{ display: 'flex', flexDirection: 'column', gap: 6, marginTop: 6 }}>
          <label style={{ display: 'flex', alignItems: 'flex-start', gap: 8, fontSize: 13 }}>
            <input
              type="radio"
              name="eureka-search-provider"
              data-eureka-search-provider-option="free"
              checked={searchFiles.searchProvider === 'free'}
              onChange={() => handleSearchProviderChange('free')}
            />
            <span>{t('settings.eureka.search.providerFree')}</span>
          </label>
          <label style={{ display: 'flex', alignItems: 'flex-start', gap: 8, fontSize: 13 }}>
            <input
              type="radio"
              name="eureka-search-provider"
              data-eureka-search-provider-option="deepseek"
              checked={searchFiles.searchProvider === 'deepseek'}
              onChange={() => handleSearchProviderChange('deepseek')}
            />
            <span>{t('settings.eureka.search.providerDeepSeek')}</span>
          </label>
        </div>
        <div style={{ ...hintStyle, marginTop: 6 }}>{t('settings.eureka.search.providerHint')}</div>
        <div style={hintStyle}>{t('settings.eureka.search.freeHint')}</div>
        <div style={hintStyle}>{t('settings.eureka.search.deepseekHint')}</div>
        <div style={hintStyle}>{t('settings.eureka.search.keyHint')}</div>
        <div style={rowStyle}>
          <label htmlFor="eureka-search-max-results">{t('settings.eureka.search.maxResultsLabel')}</label>
          <input
            id="eureka-search-max-results"
            data-eureka-search-max-results="true"
            type="number"
            min={1}
            max={20}
            value={searchFiles.searchMaxResults}
            onChange={(event) => patchSearchFiles({ searchMaxResults: Number(event.target.value) })}
            style={{ ...inputStyle, width: 100 }}
          />
        </div>
        <div style={hintStyle}>{t('settings.eureka.search.maxResultsHint')}</div>
        <div style={rowStyle}>
          <label style={rowStyle}>
            <input
              type="checkbox"
              data-eureka-fetch-enabled="true"
              checked={searchFiles.fetchEnabled}
              onChange={(event) => patchSearchFiles({ fetchEnabled: event.target.checked })}
            />
            {t('settings.eureka.search.enableWebfetch')}
          </label>
        </div>
        <div style={rowStyle}>
          <label htmlFor="eureka-fetch-provider">{t('settings.eureka.search.fetchProviderLabel')}</label>
          <select
            id="eureka-fetch-provider"
            data-eureka-fetch-provider="true"
            value={searchFiles.fetchProvider}
            onChange={(event) => patchSearchFiles({ fetchProvider: event.target.value as FetchProvider })}>
            <option value="auto">{t('settings.eureka.search.fetchAuto')}</option>
            <option value="direct">{t('settings.eureka.search.fetchDirect')}</option>
            <option value="deepseek">{t('settings.eureka.search.fetchDeepSeek')}</option>
          </select>
        </div>
        <div style={hintStyle}>{t('settings.eureka.search.fetchProviderHint')}</div>

        <SettingDivider />
        <SettingTitle>{t('settings.eureka.files.title')}</SettingTitle>
        <div style={rowStyle}>
          <label style={rowStyle}>
            <input
              type="checkbox"
              data-eureka-files-enabled="true"
              checked={searchFiles.filesEnabled}
              onChange={(event) => patchSearchFiles({ filesEnabled: event.target.checked })}
            />
            {t('settings.eureka.files.enabled')}
          </label>
        </div>
        <div style={hintStyle}>{t('settings.eureka.files.hint')}</div>
        <div style={rowStyle}>
          <label htmlFor="eureka-files-purpose">{t('settings.eureka.files.defaultPurpose')}</label>
          <select
            id="eureka-files-purpose"
            data-eureka-files-purpose="true"
            value={searchFiles.filesDefaultPurpose}
            onChange={(event) =>
              patchSearchFiles({ filesDefaultPurpose: event.target.value as AttachmentPurpose })
            }>
            <option value="text_recognition">{t('settings.eureka.files.purposeTextRecognition')}</option>
            <option value="rich_layout_recognition">
              {t('settings.eureka.files.purposeRichLayoutRecognition')}
            </option>
            <option value="user_data">{t('settings.eureka.files.purposeUserData')}</option>
          </select>
        </div>
        <div style={hintStyle}>{t('settings.eureka.files.purposeHint')}</div>
        <div style={rowStyle}>
          <label htmlFor="eureka-files-max-attachments">{t('settings.eureka.files.maxAttachments')}</label>
          <input
            id="eureka-files-max-attachments"
            data-eureka-files-max-attachments="true"
            type="number"
            min={1}
            max={20}
            value={searchFiles.filesMaxAttachments}
            onChange={(event) => patchSearchFiles({ filesMaxAttachments: Number(event.target.value) })}
            style={{ ...inputStyle, width: 100 }}
          />
        </div>
        <div style={hintStyle}>{t('settings.eureka.files.maxAttachmentsHint')}</div>
        <div style={{ ...rowStyle, gap: 12 }}>
          <button
            type="button"
            data-eureka-search-files-save="true"
            style={buttonStyle}
            onClick={() => void saveSearchFiles()}>
            {t('settings.eureka.files.save')}
          </button>
          <button
            type="button"
            data-eureka-search-files-reload="true"
            style={buttonStyle}
            onClick={() => void reloadSearchFiles()}>
            {t('settings.eureka.files.refresh')}
          </button>
        </div>
        <div
          data-eureka-search-files-status={searchFilesStatus}
          data-eureka-search-files-error={searchFilesError ?? ''}
          style={{ ...hintStyle, marginTop: 8 }}>
          {searchFilesError ?? searchFilesStatusText}
        </div>
        {searchFilesWarnings.length > 0 ? (
          <div
            data-eureka-search-files-warnings={searchFilesWarnings.join(' | ')}
            style={{ ...hintStyle, marginTop: 6, color: 'var(--color-warning, var(--color-text-2))' }}>
            {t('settings.eureka.files.loadFailed')}: {searchFilesWarnings.join('; ')}
          </div>
        ) : null}

        <SettingDivider />
        <SettingTitle>{t('settings.eureka.files.uploadTitle')}</SettingTitle>
        <div style={rowStyle}>
          <button
            type="button"
            data-eureka-files-upload-pick="true"
            style={buttonStyle}
            onClick={() => void handlePickUploadFile()}>
            {t('settings.eureka.files.uploadPick')}
          </button>
          <span data-eureka-files-upload-selected={uploadFilePath} style={hintStyle}>
            {uploadFileName || uploadFilePath || '—'}
          </span>
        </div>
        <div style={rowStyle}>
          <label htmlFor="eureka-files-upload-purpose">{t('settings.eureka.files.uploadPurpose')}</label>
          <select
            id="eureka-files-upload-purpose"
            data-eureka-files-upload-purpose="true"
            value={effectiveUploadPurpose}
            onChange={(event) => setUploadPurposeOverride(event.target.value as AttachmentPurpose)}>
            <option value="text_recognition">{t('settings.eureka.files.purposeTextRecognition')}</option>
            <option value="rich_layout_recognition">{t('settings.eureka.files.purposeRichLayoutRecognition')}</option>
            <option value="user_data">{t('settings.eureka.files.purposeUserData')}</option>
          </select>
        </div>
        <div style={{ ...rowStyle, gap: 12 }}>
          <button
            type="button"
            data-eureka-files-upload-button="true"
            style={buttonStyle}
            disabled={uploadStatus === 'uploading' || !uploadFilePath}
            onClick={() => void handleUpload()}>
            {uploadStatus === 'uploading'
              ? t('settings.eureka.files.uploading')
              : t('settings.eureka.files.uploadButton')}
          </button>
        </div>
        <div style={rowStyle}>
          <label htmlFor="eureka-files-upload-file-id">{t('settings.eureka.files.uploadFileId')}</label>
          <input
            id="eureka-files-upload-file-id"
            data-eureka-files-upload-file-id="true"
            type="text"
            readOnly
            value={uploadedFileId}
            placeholder="—"
            style={{ ...inputStyle, width: 240, fontFamily: 'monospace' }}
          />
          <button
            type="button"
            data-eureka-files-upload-copy="true"
            style={buttonStyle}
            disabled={!uploadedFileId}
            onClick={() => void handleCopyFileId()}>
            {uploadCopyState === 'copied'
              ? t('settings.eureka.files.uploadCopied')
              : t('settings.eureka.files.uploadCopy')}
          </button>
        </div>
        <div
          data-eureka-files-upload-status={uploadStatus}
          data-eureka-files-upload-error={uploadError ? formatUploadError(uploadError) : ''}
          data-eureka-files-upload-copy-state={uploadCopyState}
          style={{ ...hintStyle, marginTop: 8 }}>
          {uploadStatus === 'success'
            ? `${t('settings.eureka.files.uploadFileId')}: ${uploadedFileId}`
            : uploadStatus === 'uploading'
              ? t('settings.eureka.files.uploading')
              : uploadError
                ? t('settings.eureka.files.uploadFailed')
                : ''}
        </div>
        <div style={{ ...hintStyle, marginTop: 6 }} data-eureka-files-upload-hint="true">
          {t('settings.eureka.files.uploadHint')}
        </div>
        </SettingGroup>
      </div>

      {/* 2026-12-10 模块0：MCP 服务器显式管理（新增区块；不动既有搜索/文件/迁移区段） */}
      <SettingGroup theme={theme}>
        <EurekaMcpSettings />
      </SettingGroup>

      <SettingGroup theme={theme}>
        <details data-eureka-settings-advanced="true">
          <summary
            style={{
              cursor: 'pointer',
              fontSize: 14,
              fontWeight: 'bold',
              color: 'var(--color-text-1)',
              userSelect: 'none'
            }}>
            {t('settings.eureka.advanced.title')}
          </summary>
          <SettingDescription style={{ marginTop: 8 }}>
            {t('settings.eureka.advanced.hint')}
          </SettingDescription>

          <div style={rowStyle}>
            <label htmlFor="eureka-settings-scope">{t('settings.eureka.advanced.scope')}</label>
            <select
              id="eureka-settings-scope"
              data-eureka-settings-scope="true"
              value={scope}
              onChange={(event) => setScope(event.target.value as EurekaScope)}>
              <option value="project">{t('settings.eureka.advanced.scopeProject')}</option>
              <option value="global">{t('settings.eureka.advanced.scopeGlobal')}</option>
            </select>
          </div>

          {scope === 'global' ? (
            <div style={{ marginTop: 8, display: 'flex', flexDirection: 'column', gap: 6 }}>
              <label htmlFor="eureka-settings-global-root" style={{ fontSize: 13, color: 'var(--color-text-1)' }}>
                {t('settings.eureka.advanced.globalRoot')}
              </label>
              <input
                id="eureka-settings-global-root"
                data-eureka-config-global-root-input="true"
                type="text"
                spellCheck={false}
                autoComplete="off"
                placeholder="D:\\eureka_agent\\test_reports\\instances\\f29-wp5\\global"
                value={globalRoot}
                onChange={(event) => handleGlobalRootChange(event.target.value)}
                style={inputStyle}
              />
              <div style={hintStyle}>{t('settings.eureka.advanced.globalRootHint')}</div>
            </div>
          ) : null}

          <div style={rowStyle}>
            <label htmlFor="eureka-settings-migration">{t('settings.eureka.advanced.migration')}</label>
            <select
              id="eureka-settings-migration"
              data-eureka-settings-migration="true"
              value={migration}
              onChange={(event) => setMigration(event.target.value as EurekaMigrationMode)}>
              <option value="compat">{t('settings.eureka.advanced.migrationCompat')}</option>
              <option value="migrated">{t('settings.eureka.advanced.migrationMigrated')}</option>
            </select>
          </div>
          <div style={hintStyle}>{t('settings.eureka.advanced.migrationHint')}</div>

          <div style={rowStyle}>
            <label htmlFor="eureka-settings-mask">{t('settings.eureka.advanced.mask')}</label>
            <select
              id="eureka-settings-mask"
              data-eureka-settings-mask="true"
              value={mask}
              onChange={(event) => setMask(event.target.value as EurekaMaskMode)}>
              <option value="compat">{t('settings.eureka.advanced.maskCompat')}</option>
              <option value="mask">{t('settings.eureka.advanced.maskMask')}</option>
              <option value="dual_projection">{t('settings.eureka.advanced.maskDual')}</option>
            </select>
          </div>
          <div style={hintStyle}>{t('settings.eureka.advanced.maskHint')}</div>

          <div style={rowStyle}>
            <span>{t('settings.eureka.advanced.initialized')}</span>
            <span data-eureka-settings-initialized={String(initialized)} style={{ color: 'var(--color-text-1)' }}>
              {initialized ? t('settings.eureka.advanced.initializedYes') : t('settings.eureka.advanced.initializedNo')}
            </span>
          </div>
          <div style={hintStyle}>{t('settings.eureka.advanced.initializedHint')}</div>

          <div style={{ ...rowStyle, gap: 12 }}>
            <button
              type="button"
              data-eureka-migration-open="true"
              style={buttonStyle}
              onClick={() => setMigrationOpen((value) => !value)}>
              {migrationOpen
                ? t('settings.eureka.advanced.migrationClose')
                : t('settings.eureka.advanced.migrationOpen')}
            </button>
            <span data-eureka-migration-written={migrationWritten ?? ''} style={hintStyle}>
              {migrationWritten
                ? t('settings.eureka.advanced.migrationWritten', { path: migrationWritten })
                : t('settings.eureka.advanced.migrationNotWritten')}
            </span>
          </div>
          {migrationOpen ? (
            <div style={{ marginTop: 12 }} data-eureka-migration-dialog-slot="true">
              <EurekaMigrationDialog
                root={trimmedRoot || undefined}
                onConfirm={(selection) => void handleMigrationConfirm(selection)}
                onCancel={() => setMigrationOpen(false)}
              />
            </div>
          ) : null}

          <div style={{ ...rowStyle, gap: 12 }}>
            <button
              type="button"
              data-eureka-settings-apply="true"
              style={buttonStyle}
              onClick={() => void apply()}>
              {t('settings.eureka.advanced.apply')}
            </button>
            <button
              type="button"
              data-eureka-settings-refresh="true"
              style={buttonStyle}
              onClick={() => void refresh()}>
              {t('settings.eureka.advanced.refresh')}
            </button>
          </div>
          <div
            data-eureka-settings-effective={effective ? effective.source : ''}
            data-source={effective?.source ?? ''}
            data-scope={effective?.scope ?? ''}
            data-migration={effective?.migration ?? ''}
            data-mask={effective?.mask ?? ''}
            data-initialized={effective ? String(effective.initialized) : ''}
            style={{ ...hintStyle, marginTop: 8 }}>
            {effective ? t('settings.eureka.advanced.effective', { source: advancedSourceLabel }) : ''}
          </div>
          <div
            data-eureka-settings-status={status}
            data-eureka-settings-error={error ?? ''}
            style={{ ...hintStyle, marginTop: 8 }}>
            {advancedStatusText}
          </div>
        </details>
      </SettingGroup>

      {/* 2026-12-08 模块7：指挥·议会档议会提示词编辑（AE-6；新增区段，不动既有探测/迁移/开关） */}
      <SettingGroup theme={theme}>
        <CouncilPromptSettings />
      </SettingGroup>

      {/* 2026-12-14 WP-D：三族治理提示词深度设置（靠下折叠入口 → 独立覆盖面板，不挂主菜单） */}
      <SettingGroup theme={theme}>
        <details data-eureka-governance-prompt-entry="true">
          <summary
            style={{
              cursor: 'pointer',
              fontSize: 14,
              fontWeight: 'bold',
              color: 'var(--color-text-1)',
              userSelect: 'none'
            }}>
            高级：三族治理提示词（Geass / Homura / GN-004）
          </summary>
          <SettingDescription style={{ marginTop: 8 }}>
            深藏设置：查看并编辑当前活动会话工程仓的
            `.eureka/agents/&#123;Geass,Homura,GN-004&#125;/prompt.md` 副本；仅影响该工程仓，
            不改默认模板源，也不影响其他工程仓。
          </SettingDescription>
          <div style={{ ...rowStyle, marginTop: 10 }}>
            <button
              type="button"
              data-eureka-governance-prompt-open="true"
              style={buttonStyle}
              onClick={() => setGovernancePromptOpen(true)}>
              打开三族治理提示词编辑器
            </button>
          </div>
        </details>
      </SettingGroup>
      {governancePromptOpen ? (
        <GovernancePromptSettings
          open={governancePromptOpen}
          onClose={() => setGovernancePromptOpen(false)}
        />
      ) : null}
    </SettingContainer>
  )
}

export default EurekaConfigSettings
