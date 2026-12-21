/**
 * EurekaMcpService —— 主进程侧 MCP 管理薄客户端（内核原生 MCP 客户端，经 U0 桥）。
 *
 * 桥端点（与 spec §4.3/4.4 一致；本服务只消费契约，不直写配置文件）：
 * - `GET  /api/mcp`            → {schema_version,config_path,repo_root,config,servers:[...]}
 * - `PUT  /api/mcp`            body `{schema_version,servers}` → 同 GET 结构
 * - `POST /api/mcp/reload`     → 同 GET 结构
 * - `POST /api/mcp/test`       body 单个 server 配置 → {ok,tools,error}
 * - `GET  /api/mcp/diagnostics` → {schema_version,enabled,config_path,...,servers,builtin_tools,mcp_tools,model_tool_count,logs,counters}（v2 自检）
 * - `GET  /api/mcp/artifact/<id>` → bytes + Content-Type（主进程转 data URL；v2 预览）
 *
 * 约束：
 * - 桥基址复用 `portSpectrum.resolveBridgeBaseUrl()`；解析失败回退
 *   `http://127.0.0.1:${EUREKA_BRIDGE_PORT || 8770}`（与 EurekaFilesService 同法）。
 * - 回环 fetch 走 `eurekaLocalFetch`（绕过被污染的系统代理 dispatcher）。
 * - IPC 通道为字面量常量（仿 EurekaFiles/f42 先例，不改 `packages/shared/IpcChannel.ts/.js`）。
 * - IPC 返回统一信封 `{ success, data?, error?{code,message} }`；桥/核 4xx/5xx 原样转 error；
 *   fetch 超时/不可达返回显式错误，不静默。
 * - 不记录 secrets（config 中的 environment/headers 不入日志）。
 *
 * 变更档：.trae/documents/20261210_模块0_MCP桥接与设置页.md（执行中）
 */
import { ipcMain } from 'electron'

import { resolveBridgeBaseUrl } from '../apiServer/portSpectrum'
import { eurekaLocalFetch } from './eurekaLocalFetch'

/** 内部 IPC 通道（字面量常量；不改 IpcChannel）。 */
export const EUREKA_MCP_CHANNELS = {
  get: 'eureka-mcp-get',
  put: 'eureka-mcp-put',
  reload: 'eureka-mcp-reload',
  test: 'eureka-mcp-test',
  diagnostics: 'eureka-mcp-diagnostics',
  artifact: 'eureka-mcp-artifact',
  // Wave B（2026-12-10）：resources/prompts 浏览与读取（spec-v2 §2.5）。
  resources: 'eureka-mcp-resources',
  readResource: 'eureka-mcp-resource-read',
  prompts: 'eureka-mcp-prompts',
  getPrompt: 'eureka-mcp-prompt-get'
} as const

const DEFAULT_REQUEST_TIMEOUT_MS = 60_000

/** 单 artifact 大小上限（与 spec §2.2 一致：默认 16MB/个）。 */
export const MCP_ARTIFACT_MAX_BYTES = 16 * 1024 * 1024

export type McpServerType = 'local' | 'remote'

/** 单服务器配置（与 opencode/内核 `mcp.json` 兼容键名；未知字段保留）。 */
export interface McpServerConfig {
  type: McpServerType
  command?: string[]
  environment?: Record<string, string>
  url?: string
  headers?: Record<string, string>
  enabled?: boolean
  timeout?: number
  connectTimeout?: number
  /** Wave B：按 agent 过滤该服务器工具（缺省 [] = 全部 agent 可用；显式列表仅放行列表内）。 */
  allowedAgents?: string[]
  [key: string]: unknown
}

export interface McpToolInfo {
  name: string
  description?: string
  inputSchema?: unknown
}

export type McpServerState = 'disabled' | 'connecting' | 'connected' | 'error'

export interface McpServerStatus {
  state: McpServerState
  error?: string | null
  tools?: McpToolInfo[]
}

export interface McpServerEntry {
  id: string
  type: McpServerType
  enabled: boolean
  config: McpServerConfig
  status: McpServerStatus
}

export interface McpConfigDoc {
  schema_version?: string
  servers: Record<string, McpServerConfig>
}

/** `GET/PUT/reload` 的统一快照。 */
export interface McpSnapshot {
  schema_version: string
  config_path: string
  repo_root: string
  config: McpConfigDoc
  servers: McpServerEntry[]
}

/** `POST /api/mcp/test` 结果（桥 200 内嵌 ok/error；不持久化）。 */
export interface McpTestResult {
  ok: boolean
  tools?: McpToolInfo[]
  error?: string | { code?: string; message?: string } | null
  /** 可选：上游若返回附件（artifact 预览用），原样透传；当前契约未强制。 */
  attachments?: McpArtifactAttachment[]
}

/** artifact 附件引用（spec §2.1 attachments；UI 预览用，不含 base64）。 */
export interface McpArtifactAttachment {
  kind?: string
  id: string
  path?: string
  mimeType?: string
  bytes?: number
  sha256?: string
  [key: string]: unknown
}

/** `GET /api/mcp/diagnostics` 的服务器状态行（spec §2.3）。 */
export interface McpDiagnosticsServer {
  id: string
  state: McpServerState
  tools: number
  last_error?: string | null
}

export interface McpDiagnosticsLog {
  ts?: number | string
  level?: string
  server?: string
  message?: string
  [key: string]: unknown
}

export interface McpDiagnosticsCounters {
  calls: number
  errors: number
  artifacts: number
}

/** `GET /api/mcp/diagnostics` 只读快照（spec §2.3）。 */
export interface McpDiagnostics {
  schema_version: string
  enabled: boolean
  config_path: string
  repo_root: string
  servers: McpDiagnosticsServer[]
  builtin_tools: string[]
  mcp_tools: string[]
  model_tool_count: number
  logs: McpDiagnosticsLog[]
  counters: McpDiagnosticsCounters
  /** 可选：上游若返回附件，原样透传供 UI 预览。 */
  attachments?: McpArtifactAttachment[]
}

/** `GET /api/mcp/artifact/<id>` 的主进程投影：bytes → base64 data URL。 */
export interface McpArtifactResult {
  mimeType: string
  dataUrl: string
}

// ---- Wave B（2026-12-10）：resources / prompts（spec-v2 §2.5）。 ----

/** 单条 resource 列表项（MCP SDK `resources/list`）。 */
export interface McpResourceInfo {
  uri: string
  name?: string
  mimeType?: string
  description?: string
  [key: string]: unknown
}

/** 单条 resource template（MCP SDK `resources/templates/list`）。 */
export interface McpResourceTemplateInfo {
  uriTemplate: string
  name?: string
  mimeType?: string
  description?: string
  [key: string]: unknown
}

/** `GET /api/mcp/servers/<id>/resources` 返回结构。 */
export interface McpResourcesResult {
  resources: McpResourceInfo[]
  templates: McpResourceTemplateInfo[]
  capabilities?: unknown
}

/** prompt 参数声明（MCP SDK `prompts/list`）。 */
export interface McpPromptArgumentInfo {
  name: string
  description?: string
  required?: boolean
  [key: string]: unknown
}

/** 单条 prompt 列表项。 */
export interface McpPromptInfo {
  name: string
  description?: string
  arguments?: McpPromptArgumentInfo[]
  [key: string]: unknown
}

/** `GET /api/mcp/servers/<id>/prompts` 返回结构。 */
export interface McpPromptsResult {
  prompts: McpPromptInfo[]
  capabilities?: unknown
}

/**
 * resources/read 与 prompts/get 的归一化结果（与 spec §2.1 tool result 同形）：
 * `content` 为模型可见文本；`attachments` 供 UI 预览（不含 base64）；`mcp` 为原始归一化载荷。
 */
export interface McpNormalizedResult {
  ok?: boolean
  name?: string
  content?: string
  structuredContent?: unknown
  attachments?: McpArtifactAttachment[]
  mcp?: Record<string, unknown>
  [key: string]: unknown
}

export interface EurekaMcpError {
  code: string
  message: string
}

/** IPC 统一信封。 */
export interface EurekaMcpIpcEnvelope<T = unknown> {
  success: boolean
  data?: T
  error?: EurekaMcpError
}

/** 依赖注入（测试用；生产默认走真实 portSpectrum / eurekaLocalFetch / fetch）。 */
export interface EurekaMcpServiceDeps {
  resolveBaseUrl?: () => string
  fetchImpl?: typeof fetch
  requestTimeoutMs?: number
}

function resolveBridgeBaseUrlSafe(deps: EurekaMcpServiceDeps): string {
  const custom = deps.resolveBaseUrl
  if (custom) return String(custom()).replace(/\/+$/, '')
  try {
    const resolved = resolveBridgeBaseUrl()
    if (resolved && resolved.trim() !== '') return resolved.trim().replace(/\/+$/, '')
  } catch {
    // resolveBridgeBaseUrl 失败 → 退回环境变量默认口（不记录任何配置内容）
  }
  const port = process.env.EUREKA_BRIDGE_PORT || '8770'
  return `http://127.0.0.1:${port}`
}

function isAbortError(error: unknown): boolean {
  return (
    error instanceof Error &&
    (error.name === 'AbortError' || (error as { code?: string }).code === 'ABORT_ERR')
  )
}

function pickError(body: unknown, status: number): EurekaMcpError {
  const errObj = (body as { error?: { code?: unknown; message?: unknown } } | null)?.error
  const bodyCode = typeof errObj?.code === 'string' ? errObj.code : undefined
  const bodyMsg = typeof errObj?.message === 'string' ? errObj.message : undefined
  if (bodyCode) return { code: bodyCode, message: bodyMsg ?? `HTTP ${status}` }
  if (status === 503) return { code: 'mcp_hub_unavailable', message: bodyMsg ?? 'MCP hub 不可用' }
  return {
    code: status >= 500 ? 'mcp_upstream_error' : 'mcp_request_failed',
    message: bodyMsg ?? `HTTP ${status}`
  }
}

/** 服务器 id 安全字符（拒绝路径穿越 / 查询注入；与设置页 MCP_SERVER_ID_RE 同域）。 */
const MCP_SERVER_ID_RE = /^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$/

/** 校验并归一化服务器 id；非法返回 null（调用方转 mcp_bad_request）。 */
function sanitizeServerId(id: unknown): string | null {
  if (typeof id !== 'string') return null
  const trimmed = id.trim()
  return MCP_SERVER_ID_RE.test(trimmed) ? trimmed : null
}

export class EurekaMcpService {
  private readonly deps: EurekaMcpServiceDeps

  constructor(deps: EurekaMcpServiceDeps = {}) {
    this.deps = deps
  }

  private get fetchImpl(): typeof fetch {
    return this.deps.fetchImpl ?? eurekaLocalFetch
  }

  private get baseUrl(): string {
    return resolveBridgeBaseUrlSafe(this.deps)
  }

  private async request(
    method: 'GET' | 'PUT' | 'POST',
    path: string,
    body?: unknown
  ): Promise<EurekaMcpIpcEnvelope<unknown>> {
    const timeoutMs = this.deps.requestTimeoutMs ?? DEFAULT_REQUEST_TIMEOUT_MS
    const controller = new AbortController()
    const timer = setTimeout(() => controller.abort(), timeoutMs)
    try {
      const init: RequestInit = { method, signal: controller.signal }
      if (body !== undefined) {
        init.headers = { 'Content-Type': 'application/json' }
        init.body = JSON.stringify(body)
      }
      const res = await this.fetchImpl(`${this.baseUrl}${path}`, init)
      const text = await res.text()
      let json: unknown = null
      if (text) {
        try {
          json = JSON.parse(text)
        } catch {
          json = null
        }
      }
      if (res.ok) {
        return { success: true, data: json ?? undefined }
      }
      return { success: false, error: pickError(json, res.status) }
    } catch (error) {
      if (isAbortError(error)) {
        return { success: false, error: { code: 'mcp_timeout', message: `${method} ${path} 请求超时（${timeoutMs}ms）` } }
      }
      return {
        success: false,
        error: {
          code: 'mcp_upstream_unreachable',
          message: error instanceof Error ? error.message : String(error)
        }
      }
    } finally {
      clearTimeout(timer)
    }
  }

  /** GET /api/mcp → 快照。 */
  async getSnapshot(): Promise<EurekaMcpIpcEnvelope<McpSnapshot>> {
    return this.request('GET', '/api/mcp') as Promise<EurekaMcpIpcEnvelope<McpSnapshot>>
  }

  /** PUT /api/mcp（整份 servers 替换）→ 应用后快照。 */
  async putConfig(
    servers: Record<string, McpServerConfig>,
    schemaVersion = '1.0.0'
  ): Promise<EurekaMcpIpcEnvelope<McpSnapshot>> {
    if (servers === null || typeof servers !== 'object' || Array.isArray(servers)) {
      return { success: false, error: { code: 'mcp_bad_request', message: 'servers 必须为对象' } }
    }
    return this.request('PUT', '/api/mcp', {
      schema_version: schemaVersion,
      servers
    }) as Promise<EurekaMcpIpcEnvelope<McpSnapshot>>
  }

  /** POST /api/mcp/reload → 重读文件并应用后的快照。 */
  async reload(): Promise<EurekaMcpIpcEnvelope<McpSnapshot>> {
    return this.request('POST', '/api/mcp/reload') as Promise<EurekaMcpIpcEnvelope<McpSnapshot>>
  }

  /** POST /api/mcp/test（临时连接、不持久化）→ {ok,tools,error}。 */
  async testServer(config: McpServerConfig): Promise<EurekaMcpIpcEnvelope<McpTestResult>> {
    if (config === null || typeof config !== 'object' || Array.isArray(config)) {
      return { success: false, error: { code: 'mcp_bad_request', message: 'server 配置必须为对象' } }
    }
    return this.request('POST', '/api/mcp/test', config) as Promise<EurekaMcpIpcEnvelope<McpTestResult>>
  }

  /** GET /api/mcp/diagnostics → 只读自检快照（不触发新连接；hub 不可用 503）。 */
  async diagnostics(): Promise<EurekaMcpIpcEnvelope<McpDiagnostics>> {
    return this.request('GET', '/api/mcp/diagnostics') as Promise<EurekaMcpIpcEnvelope<McpDiagnostics>>
  }

  /**
   * GET /api/mcp/artifact/<id> → 主进程拉取字节并按 data URL 投影。
   * 未知/404/过大 → 显式错误；不记录 base64（不落日志）。
   */
  async artifact(id: string): Promise<EurekaMcpIpcEnvelope<McpArtifactResult>> {
    const trimmed = (id ?? '').trim()
    // 仅允许 artifact id 安全字符（sha256[:16] / 冲突时 server 前缀或后缀；拒绝路径穿越）。
    if (!trimmed || !/^[A-Za-z0-9._:-]{1,128}$/.test(trimmed) || trimmed.includes('..')) {
      return { success: false, error: { code: 'mcp_bad_request', message: 'artifact id 非法' } }
    }
    const timeoutMs = this.deps.requestTimeoutMs ?? DEFAULT_REQUEST_TIMEOUT_MS
    const controller = new AbortController()
    const timer = setTimeout(() => controller.abort(), timeoutMs)
    try {
      const res = await this.fetchImpl(
        `${this.baseUrl}/api/mcp/artifact/${encodeURIComponent(trimmed)}`,
        { method: 'GET', signal: controller.signal }
      )
      if (!res.ok) {
        const text = await res.text().catch(() => '')
        let json: unknown = null
        if (text) {
          try {
            json = JSON.parse(text)
          } catch {
            json = null
          }
        }
        return { success: false, error: pickError(json, res.status) }
      }
      const headerLength = Number(res.headers?.get?.('content-length') ?? Number.NaN)
      if (Number.isFinite(headerLength) && headerLength > MCP_ARTIFACT_MAX_BYTES) {
        return {
          success: false,
          error: {
            code: 'mcp_artifact_too_large',
            message: `artifact 超过上限（${headerLength} > ${MCP_ARTIFACT_MAX_BYTES} bytes）`
          }
        }
      }
      const buffer = Buffer.from(await res.arrayBuffer())
      if (buffer.byteLength > MCP_ARTIFACT_MAX_BYTES) {
        return {
          success: false,
          error: {
            code: 'mcp_artifact_too_large',
            message: `artifact 超过上限（${buffer.byteLength} > ${MCP_ARTIFACT_MAX_BYTES} bytes）`
          }
        }
      }
      const contentType = (res.headers?.get?.('content-type') ?? '').split(';')[0].trim()
      const mimeType = contentType || 'application/octet-stream'
      const base64 = buffer.toString('base64')
      return { success: true, data: { mimeType, dataUrl: `data:${mimeType};base64,${base64}` } }
    } catch (error) {
      if (isAbortError(error)) {
        return {
          success: false,
          error: { code: 'mcp_timeout', message: `GET artifact 请求超时（${timeoutMs}ms）` }
        }
      }
      return {
        success: false,
        error: {
          code: 'mcp_upstream_unreachable',
          message: error instanceof Error ? error.message : String(error)
        }
      }
    } finally {
      clearTimeout(timer)
    }
  }

  // ---- Wave B（2026-12-10）：resources / prompts。桥端点未就绪时经 503 → 显式错误。 ----

  /** GET /api/mcp/servers/<id>/resources → {resources,templates,capabilities}。 */
  async resources(id: string): Promise<EurekaMcpIpcEnvelope<McpResourcesResult>> {
    const serverId = sanitizeServerId(id)
    if (!serverId) {
      return { success: false, error: { code: 'mcp_bad_request', message: '服务器 id 非法' } }
    }
    return this.request(
      'GET',
      `/api/mcp/servers/${encodeURIComponent(serverId)}/resources`
    ) as Promise<EurekaMcpIpcEnvelope<McpResourcesResult>>
  }

  /** POST /api/mcp/servers/<id>/resources/read body {uri} → 归一化结果。 */
  async readResource(id: string, uri: string): Promise<EurekaMcpIpcEnvelope<McpNormalizedResult>> {
    const serverId = sanitizeServerId(id)
    if (!serverId) {
      return { success: false, error: { code: 'mcp_bad_request', message: '服务器 id 非法' } }
    }
    const trimmedUri = typeof uri === 'string' ? uri.trim() : ''
    if (!trimmedUri) {
      return { success: false, error: { code: 'mcp_bad_request', message: '缺少 resource uri' } }
    }
    return this.request('POST', `/api/mcp/servers/${encodeURIComponent(serverId)}/resources/read`, {
      uri: trimmedUri
    }) as Promise<EurekaMcpIpcEnvelope<McpNormalizedResult>>
  }

  /** GET /api/mcp/servers/<id>/prompts → {prompts,capabilities}。 */
  async prompts(id: string): Promise<EurekaMcpIpcEnvelope<McpPromptsResult>> {
    const serverId = sanitizeServerId(id)
    if (!serverId) {
      return { success: false, error: { code: 'mcp_bad_request', message: '服务器 id 非法' } }
    }
    return this.request(
      'GET',
      `/api/mcp/servers/${encodeURIComponent(serverId)}/prompts`
    ) as Promise<EurekaMcpIpcEnvelope<McpPromptsResult>>
  }

  /** POST /api/mcp/servers/<id>/prompts/get body {name,arguments} → 归一化结果。 */
  async getPrompt(
    id: string,
    name: string,
    args?: Record<string, string>
  ): Promise<EurekaMcpIpcEnvelope<McpNormalizedResult>> {
    const serverId = sanitizeServerId(id)
    if (!serverId) {
      return { success: false, error: { code: 'mcp_bad_request', message: '服务器 id 非法' } }
    }
    const trimmedName = typeof name === 'string' ? name.trim() : ''
    if (!trimmedName) {
      return { success: false, error: { code: 'mcp_bad_request', message: '缺少 prompt name' } }
    }
    if (args !== undefined && (args === null || typeof args !== 'object' || Array.isArray(args))) {
      return { success: false, error: { code: 'mcp_bad_request', message: 'prompt arguments 必须为对象' } }
    }
    const payload: { name: string; arguments?: Record<string, string> } = { name: trimmedName }
    if (args && Object.keys(args).length > 0) payload.arguments = args
    return this.request(
      'POST',
      `/api/mcp/servers/${encodeURIComponent(serverId)}/prompts/get`,
      payload
    ) as Promise<EurekaMcpIpcEnvelope<McpNormalizedResult>>
  }

  /** 注册内部 IPC（ipc.ts 仅 import + 一行调用）。 */
  registerIpcHandlers(): void {
    ipcMain.handle(EUREKA_MCP_CHANNELS.get, async (): Promise<EurekaMcpIpcEnvelope<McpSnapshot>> =>
      this.getSnapshot()
    )
    ipcMain.handle(
      EUREKA_MCP_CHANNELS.put,
      async (
        _event,
        req?: { servers?: Record<string, McpServerConfig>; schema_version?: string }
      ): Promise<EurekaMcpIpcEnvelope<McpSnapshot>> => {
        if (!req || req.servers === null || typeof req.servers !== 'object') {
          return { success: false, error: { code: 'mcp_bad_request', message: '缺少 servers' } }
        }
        return this.putConfig(req.servers, req.schema_version)
      }
    )
    ipcMain.handle(EUREKA_MCP_CHANNELS.reload, async (): Promise<EurekaMcpIpcEnvelope<McpSnapshot>> =>
      this.reload()
    )
    ipcMain.handle(
      EUREKA_MCP_CHANNELS.test,
      async (_event, config?: McpServerConfig): Promise<EurekaMcpIpcEnvelope<McpTestResult>> => {
        if (!config || typeof config !== 'object') {
          return { success: false, error: { code: 'mcp_bad_request', message: '缺少 server 配置' } }
        }
        return this.testServer(config)
      }
    )
    ipcMain.handle(
      EUREKA_MCP_CHANNELS.diagnostics,
      async (): Promise<EurekaMcpIpcEnvelope<McpDiagnostics>> => this.diagnostics()
    )
    ipcMain.handle(
      EUREKA_MCP_CHANNELS.artifact,
      async (_event, id?: string): Promise<EurekaMcpIpcEnvelope<McpArtifactResult>> => {
        if (typeof id !== 'string' || id.trim() === '') {
          return { success: false, error: { code: 'mcp_bad_request', message: '缺少 artifact id' } }
        }
        return this.artifact(id)
      }
    )
    // Wave B（2026-12-10）：resources / prompts。
    ipcMain.handle(
      EUREKA_MCP_CHANNELS.resources,
      async (_event, id?: string): Promise<EurekaMcpIpcEnvelope<McpResourcesResult>> => {
        if (typeof id !== 'string' || id.trim() === '') {
          return { success: false, error: { code: 'mcp_bad_request', message: '缺少服务器 id' } }
        }
        return this.resources(id)
      }
    )
    ipcMain.handle(
      EUREKA_MCP_CHANNELS.readResource,
      async (
        _event,
        req?: { id?: string; uri?: string }
      ): Promise<EurekaMcpIpcEnvelope<McpNormalizedResult>> => {
        if (!req || typeof req.id !== 'string' || req.id.trim() === '') {
          return { success: false, error: { code: 'mcp_bad_request', message: '缺少服务器 id' } }
        }
        return this.readResource(req.id, req.uri ?? '')
      }
    )
    ipcMain.handle(
      EUREKA_MCP_CHANNELS.prompts,
      async (_event, id?: string): Promise<EurekaMcpIpcEnvelope<McpPromptsResult>> => {
        if (typeof id !== 'string' || id.trim() === '') {
          return { success: false, error: { code: 'mcp_bad_request', message: '缺少服务器 id' } }
        }
        return this.prompts(id)
      }
    )
    ipcMain.handle(
      EUREKA_MCP_CHANNELS.getPrompt,
      async (
        _event,
        req?: { id?: string; name?: string; arguments?: Record<string, string> }
      ): Promise<EurekaMcpIpcEnvelope<McpNormalizedResult>> => {
        if (!req || typeof req.id !== 'string' || req.id.trim() === '') {
          return { success: false, error: { code: 'mcp_bad_request', message: '缺少服务器 id' } }
        }
        return this.getPrompt(req.id, req.name ?? '', req.arguments)
      }
    )
  }
}

export const eurekaMcpService = new EurekaMcpService()
