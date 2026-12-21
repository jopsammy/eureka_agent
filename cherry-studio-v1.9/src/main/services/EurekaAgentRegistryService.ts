/**
 * EurekaAgentRegistryService —— f45 P12：自定义代理注册表主进程薄客户端。
 *
 * 桥已实现 f45 P3 代理（`GET/POST /api/agent`、`GET/PUT/DELETE /api/agent/:id`、
 * `GET /api/agent/tools`、`POST /api/session/:sid/agent`）——桥原样回传核状态码与 body。
 * 本服务只负责「组请求 → 打到桥 → 透传状态码/错误信封」，**不写任何文件**。
 *
 * 关键约束（FC15）：
 * - 8 个 IPC → HTTP 映射（method/path/body；含脱敏 provider catalog 只读透传）；
 * - **不写 `.eureka`**：本文件不 import `node:fs` / `node:path`，无任何文件写；
 * - **同会话 bind 串行队列**：同一 `sessionId` 的 bind 排队串行，不同 session 可并行；
 *   完成后清理队列项（异常也必须清理）；
 * - 桥地址复用 `portSpectrum.resolveBridgeBaseUrl()`；解析失败退回
 *   `http://127.0.0.1:${EUREKA_BRIDGE_PORT || 8770}`；
 * - 错误信封优先保留核/桥 `error.code/message/field/details`；无 code 时按状态映射。
 *
 * 通道以字面量表达（先例 EurekaFilesService / f42 P1.9：不改 packages/shared/IpcChannel）。
 */
import { loggerService } from '@logger'
import { ipcMain } from 'electron'

import { resolveBridgeBaseUrl } from '../apiServer/portSpectrum'
import { eurekaLocalFetch } from './eurekaLocalFetch'

const logger = loggerService.withContext('EurekaAgentRegistryService')

const DEFAULT_REQUEST_TIMEOUT_MS = 15_000

/** 内部 IPC 通道（字面量常量；与 preload `eurekaAgents` 同步）。 */
export const EUREKA_AGENT_CHANNELS = {
  list: 'eureka-agents:list',
  get: 'eureka-agents:get',
  create: 'eureka-agents:create',
  update: 'eureka-agents:update',
  remove: 'eureka-agents:remove',
  tools: 'eureka-agents:tools',
  bind: 'eureka-agents:bind',
  catalog: 'eureka-agents:catalog'
} as const

/** 核/桥错误信封 `{error:{code,message,field?,details?}}`。 */
export interface EurekaAgentError {
  code: string
  message: string
  field?: string
  details?: unknown
}

/** 统一返回信封（IPC handler 也原样返回该信封，不向 renderer reject）。 */
export interface EurekaAgentIpcEnvelope<T = unknown> {
  success: boolean
  status: number
  data?: T
  error?: EurekaAgentError
}

/** 自定义 agent 的 eureka 配置段。 */
export interface EurekaAgentEurekaConfig {
  lock_model: boolean
  lock_variant: boolean
  restrict_tools: boolean
  allowed_tools: string[]
}

/** `.eureka/agents/<id>.md` 记录投影（GET 单项含 prompt；列表摘要不含 prompt）。 */
export interface EurekaAgentRecord {
  id: string
  description: string
  mode: string
  model: string | null
  variant: string | null
  prompt?: string
  permission: Record<string, unknown>
  eureka: EurekaAgentEurekaConfig
  file: string
  extra: Record<string, unknown>
}

/** 非法 md 的 fail-loud 扫描错误项。 */
export interface EurekaAgentScanError {
  id: string
  file: string
  code: string
  message: string
  field: string
}

/** 可选工具项。 */
export interface EurekaAgentTool {
  name: string
  description: string
}

/** 列表响应体。 */
export interface EurekaAgentListResult {
  agents: EurekaAgentRecord[]
  errors: EurekaAgentScanError[]
}

/** 工具清单响应体。 */
export interface EurekaAgentToolsResult {
  tools: EurekaAgentTool[]
}

/**
 * 单个 provider 的脱敏目录项（桥 `GET /api/providers/catalog` 投影；不含 base_url / 密钥，
 * 核/桥为唯一真相源，GUI 只读消费）。
 */
export interface EurekaProviderCatalogEntry {
  /** 该 provider 下的模型 ref 列表。 */
  models: string[]
  /** 该 provider 支持的思考档位名列表（空 = 仅 provider 默认）。 */
  variants: string[]
  /** provider 默认档位；null = 无默认（用空串档位）。 */
  default_variant: string | null
  /** 未知 variant 的核侧策略（如 fallback）。 */
  unknown_variant_policy: string
}

/** provider 目录响应体（`{providers: {<providerId>: <entry>}}`）。 */
export interface EurekaProviderCatalog {
  providers: Record<string, EurekaProviderCatalogEntry>
}

/** create 请求（md 全量内容由核侧解析落盘）。 */
export interface EurekaAgentCreateRequest {
  id: string
  content: string
}

/** update 请求（id 走路径，content 为全量 md）。 */
export interface EurekaAgentUpdateRequest {
  id: string
  content: string
}

/** 会话绑定请求（`agent` 必填；`model`/`variant` 可选）。 */
export interface EurekaAgentBindRequest {
  sessionId: string
  agent: string
  model?: Record<string, unknown> | null
  variant?: string
}

/** 依赖注入（测试用；生产默认走真实 fetch / portSpectrum 解析）。 */
export interface EurekaAgentRegistryServiceDeps {
  resolveBaseUrl?: () => string
  fetchImpl?: typeof fetch
  requestTimeoutMs?: number
}

function resolveBridgeBaseUrlSafe(deps: EurekaAgentRegistryServiceDeps): string {
  const custom = deps.resolveBaseUrl
  if (custom) return String(custom()).replace(/\/+$/, '')
  try {
    const resolved = resolveBridgeBaseUrl()
    if (resolved && resolved.trim() !== '') return resolved.trim().replace(/\/+$/, '')
  } catch (error) {
    logger.warn('resolveBridgeBaseUrl 失败，退回环境变量默认值', {
      error: error instanceof Error ? error.message : String(error)
    })
  }
  const port = process.env.EUREKA_BRIDGE_PORT || '8770'
  return `http://127.0.0.1:${port}`
}

function parseJson(text: string): unknown {
  if (!text) return null
  try {
    return JSON.parse(text)
  } catch {
    return null
  }
}

function defaultMessage(status: number): string {
  if (status === 403) return '操作被拒绝'
  if (status === 404) return '资源不存在'
  if (status === 409) return '状态冲突'
  if (status === 503) return 'agent 上游服务不可用'
  return `agent 请求失败（HTTP ${status}）`
}

/** 保留桥/核错误信封；无 code 时按状态映射（503→agent_upstream_unavailable）。 */
function pickError(body: unknown, status: number): EurekaAgentError {
  const err = (body as { error?: { code?: unknown; message?: unknown; field?: unknown; details?: unknown } } | null)
    ?.error
  const bodyCode = typeof err?.code === 'string' && err.code ? err.code : undefined
  const bodyMsg = typeof err?.message === 'string' ? err.message : undefined
  const bodyField = typeof err?.field === 'string' && err.field ? err.field : undefined
  const details = err?.details
  const code = bodyCode ?? (status === 503 ? 'agent_upstream_unavailable' : 'agent_request_failed')
  const error: EurekaAgentError = { code, message: bodyMsg ?? defaultMessage(status) }
  if (bodyField) error.field = bodyField
  if (details !== undefined) error.details = details
  return error
}

function isAbortError(error: unknown): boolean {
  return (
    error instanceof Error &&
    (error.name === 'AbortError' || (error as { code?: string }).code === 'ABORT_ERR')
  )
}

function errText(error: unknown): string {
  return error instanceof Error ? error.message : String(error)
}

export class EurekaAgentRegistryService {
  private readonly deps: EurekaAgentRegistryServiceDeps
  /** 同会话 bind 串行链（键 = sessionId，值 = 不 reject 的尾 promise）。 */
  private readonly bindQueues = new Map<string, Promise<unknown>>()

  constructor(deps: EurekaAgentRegistryServiceDeps = {}) {
    this.deps = deps
  }

  private get fetchImpl(): typeof fetch {
    return this.deps.fetchImpl ?? eurekaLocalFetch
  }

  private get baseUrl(): string {
    return resolveBridgeBaseUrlSafe(this.deps)
  }

  private get timeoutMs(): number {
    return this.deps.requestTimeoutMs ?? DEFAULT_REQUEST_TIMEOUT_MS
  }

  /** POST /api/agent —— 新建（201/400/409 原样透传）。 */
  async createAgent(req: EurekaAgentCreateRequest): Promise<EurekaAgentIpcEnvelope<EurekaAgentRecord>> {
    const body = { id: req?.id, content: req?.content }
    return this.request<EurekaAgentRecord>('POST', '/api/agent', body)
  }

  /** PUT /api/agent/:id —— 更新（body 仅含 content；200/400/404 原样）。 */
  async updateAgent(req: EurekaAgentUpdateRequest): Promise<EurekaAgentIpcEnvelope<EurekaAgentRecord>> {
    const id = req?.id
    if (!id || typeof id !== 'string') {
      return { success: false, status: 0, error: { code: 'agent_bad_request', message: '缺少 agent id' } }
    }
    return this.request<EurekaAgentRecord>('PUT', `/api/agent/${encodeURIComponent(id)}`, {
      content: req?.content
    })
  }

  /** DELETE /api/agent/:id —— 删除（204 空体；404/403 原样）。 */
  async removeAgent(id: string): Promise<EurekaAgentIpcEnvelope<null>> {
    if (!id || typeof id !== 'string') {
      return { success: false, status: 0, error: { code: 'agent_bad_request', message: '缺少 agent id' } }
    }
    return this.request<null>('DELETE', `/api/agent/${encodeURIComponent(id)}`)
  }

  /** GET /api/agent/:id —— 单项（含 prompt；404 原样）。 */
  async getAgent(id: string): Promise<EurekaAgentIpcEnvelope<EurekaAgentRecord>> {
    if (!id || typeof id !== 'string') {
      return { success: false, status: 0, error: { code: 'agent_bad_request', message: '缺少 agent id' } }
    }
    return this.request<EurekaAgentRecord>('GET', `/api/agent/${encodeURIComponent(id)}`)
  }

  /** GET /api/agent —— 清单（`{agents, errors}`）。 */
  async listAgents(): Promise<EurekaAgentIpcEnvelope<EurekaAgentListResult>> {
    return this.request<EurekaAgentListResult>('GET', '/api/agent')
  }

  /** GET /api/agent/tools —— 可选工具清单（`{tools}`）。 */
  async listTools(): Promise<EurekaAgentIpcEnvelope<EurekaAgentToolsResult>> {
    return this.request<EurekaAgentToolsResult>('GET', '/api/agent/tools')
  }

  /**
   * GET /api/providers/catalog —— 脱敏只读 provider 目录（`{providers}`）。
   * 桥端点路径为复数 `/api/providers/catalog`（桥在 `u0_http_bridge.py` 暴露该路由，
   * 代理核的 `/api/provider/catalog` 单数端点；GUI 只允许请求桥的复数路径）。
   * 由桥/核侧新增端点提供；本服务原样透传信封，不缓存、不落盘。
   */
  async listProviderCatalog(): Promise<EurekaAgentIpcEnvelope<EurekaProviderCatalog>> {
    return this.request<EurekaProviderCatalog>('GET', '/api/providers/catalog')
  }

  /**
   * POST /api/session/:id/agent —— 会话绑定。
   * body 仅含给定字段（agent 必填；model/variant 可选）；同会话串行，busy 409 透传。
   */
  async bindSessionAgent(req: EurekaAgentBindRequest): Promise<EurekaAgentIpcEnvelope<Record<string, unknown>>> {
    const sessionId = req?.sessionId
    if (!sessionId || typeof sessionId !== 'string') {
      return { success: false, status: 0, error: { code: 'agent_bad_request', message: '缺少 sessionId' } }
    }
    if (!req?.agent || typeof req.agent !== 'string') {
      return { success: false, status: 0, error: { code: 'agent_bad_request', message: '缺少 agent' } }
    }
    const body: Record<string, unknown> = { agent: req.agent }
    if (req.model !== undefined) body.model = req.model
    if (req.variant !== undefined) body.variant = req.variant
    return this.enqueueBind(sessionId, () =>
      this.request<Record<string, unknown>>(
        'POST',
        `/api/session/${encodeURIComponent(sessionId)}/agent`,
        body
      )
    )
  }

  /** 注册内部 IPC；handler 全量 catch，绝不向 renderer reject。 */
  registerIpcHandlers(): void {
    ipcMain.handle(EUREKA_AGENT_CHANNELS.list, () => this.guard(() => this.listAgents()))
    ipcMain.handle(EUREKA_AGENT_CHANNELS.get, (_e, id?: string) =>
      this.guard(() => this.getAgent(id ?? ''))
    )
    ipcMain.handle(EUREKA_AGENT_CHANNELS.create, (_e, req?: EurekaAgentCreateRequest) =>
      this.guard(() => this.createAgent(req ?? { id: '', content: '' }))
    )
    ipcMain.handle(EUREKA_AGENT_CHANNELS.update, (_e, req?: EurekaAgentUpdateRequest) =>
      this.guard(() => this.updateAgent(req ?? { id: '', content: '' }))
    )
    ipcMain.handle(EUREKA_AGENT_CHANNELS.remove, (_e, id?: string) =>
      this.guard(() => this.removeAgent(id ?? ''))
    )
    ipcMain.handle(EUREKA_AGENT_CHANNELS.tools, () => this.guard(() => this.listTools()))
    ipcMain.handle(EUREKA_AGENT_CHANNELS.bind, (_e, req?: EurekaAgentBindRequest) =>
      this.guard(() => this.bindSessionAgent(req ?? { sessionId: '', agent: '' }))
    )
    ipcMain.handle(EUREKA_AGENT_CHANNELS.catalog, () => this.guard(() => this.listProviderCatalog()))
  }

  /** 同会话串行队列：返回本任务真实结果；尾链吞掉异常以便后续项继续排队。 */
  private enqueueBind<T>(sessionId: string, task: () => Promise<T>): Promise<T> {
    const previous = this.bindQueues.get(sessionId) ?? Promise.resolve()
    const result = previous.then(task, task)
    const tail = result.then(
      () => undefined,
      () => undefined
    )
    this.bindQueues.set(sessionId, tail)
    void tail.finally(() => {
      if (this.bindQueues.get(sessionId) === tail) this.bindQueues.delete(sessionId)
    })
    return result
  }

  private async guard<T>(fn: () => Promise<EurekaAgentIpcEnvelope<T>>): Promise<EurekaAgentIpcEnvelope<T>> {
    try {
      return await fn()
    } catch (error) {
      logger.warn('eureka agent IPC handler 异常', { error: errText(error) })
      return {
        success: false,
        status: 0,
        error: { code: 'agent_ipc_failed', message: errText(error) }
      }
    }
  }

  private async request<T>(
    method: string,
    path: string,
    body?: unknown
  ): Promise<EurekaAgentIpcEnvelope<T>> {
    const controller = new AbortController()
    const timer = setTimeout(() => controller.abort(), this.timeoutMs)
    try {
      const init: RequestInit = { method, signal: controller.signal }
      if (body !== undefined) {
        init.headers = { 'Content-Type': 'application/json' }
        init.body = JSON.stringify(body)
      }
      const res = await this.fetchImpl(`${this.baseUrl}${path}`, init)
      const text = await res.text()
      const json = parseJson(text)
      if (res.ok) {
        return { success: true, status: res.status, data: (json ?? null) as T }
      }
      return { success: false, status: res.status, error: pickError(json, res.status) }
    } catch (error) {
      if (isAbortError(error)) {
        logger.warn('eureka agent 请求超时', { method, path, timeoutMs: this.timeoutMs })
        return {
          success: false,
          status: 504,
          error: { code: 'agent_bridge_timeout', message: `请求超时（${this.timeoutMs}ms）` }
        }
      }
      logger.warn('eureka agent 请求网络异常', { method, path, error: errText(error) })
      return {
        success: false,
        status: 0,
        error: { code: 'agent_bridge_unreachable', message: errText(error) }
      }
    } finally {
      clearTimeout(timer)
    }
  }
}

export const eurekaAgentRegistryService = new EurekaAgentRegistryService()
