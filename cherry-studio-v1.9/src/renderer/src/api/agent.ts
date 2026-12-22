import { loggerService } from '@logger'
import { formatAgentServerError } from '@renderer/utils/error'
import type {
  AddAgentForm,
  ApiModelsFilter,
  ApiModelsResponse,
  CreateAgentRequest,
  CreateAgentResponse,
  CreateAgentSessionResponse,
  CreateSessionForm,
  CreateSessionRequest,
  GetAgentResponse,
  GetAgentSessionResponse,
  ListAgentSessionsResponse,
  ListChildSessionsResponse,
  ListOptions,
  S3Config,
  UpdateAgentForm,
  UpdateAgentRequest,
  UpdateAgentResponse,
  UpdateSessionForm,
  UpdateSessionRequest,
  WebDavConfig
} from '@types'
import type {
  CreateTaskRequest,
  ListTaskLogsResponse,
  ListTasksResponse,
  ScheduledTaskEntity,
  UpdateTaskRequest
} from '@types'
import {
  AgentServerErrorSchema,
  AgentSessionEntitySchema,
  ApiModelsResponseSchema,
  ChildSessionEntitySchema,
  CreateAgentResponseSchema,
  CreateAgentSessionResponseSchema,
  GetAgentResponseSchema,
  GetAgentSessionResponseSchema,
  ListAgentSessionsResponseSchema,
  ListChildSessionsResponseSchema,
  type ListAgentsResponse,
  ListAgentsResponseSchema,
  ListTaskLogsResponseSchema,
  ListTasksResponseSchema,
  objectEntries,
  objectKeys,
  ScheduledTaskEntitySchema,
  UpdateAgentResponseSchema
} from '@types'
import type { Axios, AxiosRequestConfig } from 'axios'
import axios, { isAxiosError } from 'axios'
import { z, ZodError } from 'zod'

type ApiVersion = 'v1'

const logger = loggerService.withContext('AgentApiClient')

// const logger = loggerService.withContext('AgentClient')
const processError = (error: unknown, fallbackMessage: string) => {
  logger.error(fallbackMessage, error as Error)
  if (isAxiosError(error)) {
    const result = AgentServerErrorSchema.safeParse(error.response?.data)
    if (result.success) {
      return new Error(formatAgentServerError(result.data))
    }
  } else if (error instanceof ZodError) {
    return error
  }
  return new Error(fallbackMessage, { cause: error })
}

export const DEFAULT_SESSION_PAGE_SIZE = 20

/** 会话硬删的可选备份清理配置（渲染层按 settings 构造；未配置项省略）。 */
export interface SessionDeleteBackupOptions {
  localBackupDir?: string
  webdav?: WebDavConfig
  s3?: S3Config
}

export interface SessionDeleteOptions {
  backup?: SessionDeleteBackupOptions
}

export class AgentApiClient {
  private axios: Axios
  private apiVersion: ApiVersion = 'v1'
  constructor(config: AxiosRequestConfig, apiVersion?: ApiVersion) {
    if (!config.baseURL || !config.headers?.Authorization) {
      throw new Error('Please pass in baseUrl and Authroization header.')
    }
    if (config.baseURL.endsWith('/')) {
      throw new Error('baseURL should not end with /')
    }
    this.axios = axios.create(config)
    if (apiVersion) {
      this.apiVersion = apiVersion
    }
  }

  public agentPaths = {
    base: `/${this.apiVersion}/agents`,
    withId: (id: string) => `/${this.apiVersion}/agents/${id}`
  }

  public getSessionPaths = (agentId: string) => ({
    base: `/${this.apiVersion}/agents/${agentId}/sessions`,
    withId: (id: string) => `/${this.apiVersion}/agents/${agentId}/sessions/${id}`
  })

  public getSessionMessagesPaths = (agentId: string, sessionId: string) => ({
    base: `/${this.apiVersion}/agents/${agentId}/sessions/${sessionId}/messages`,
    withId: (id: number) => `/${this.apiVersion}/agents/${agentId}/sessions/${sessionId}/messages/${id}`
  })

  public channelPaths = {
    base: `/${this.apiVersion}/channels`,
    withId: (id: string) => `/${this.apiVersion}/channels/${id}`
  }

  public taskPaths = {
    base: `/${this.apiVersion}/tasks`,
    withId: (taskId: string) => `/${this.apiVersion}/tasks/${taskId}`,
    run: (taskId: string) => `/${this.apiVersion}/tasks/${taskId}/run`,
    logs: (taskId: string) => `/${this.apiVersion}/tasks/${taskId}/logs`
  }

  public getModelsPath = (props?: ApiModelsFilter) => {
    const base = `/${this.apiVersion}/models`
    if (!props) return base
    if (objectKeys(props).length > 0) {
      const params = objectEntries(props)
        .map(([key, value]) => `${key}=${value}`)
        .join('&')
      return `${base}?${params}`
    } else {
      return base
    }
  }

  public async reorderAgents(orderedIds: string[]): Promise<void> {
    const url = `${this.agentPaths.base}/reorder`
    try {
      await this.axios.put(url, { ordered_ids: orderedIds })
    } catch (error) {
      throw processError(error, 'Failed to reorder agents.')
    }
  }

  public async listAgents(options?: ListOptions): Promise<ListAgentsResponse> {
    const url = this.agentPaths.base
    try {
      const params = new URLSearchParams()
      if (options?.limit !== undefined) params.append('limit', String(options.limit))
      if (options?.offset !== undefined) params.append('offset', String(options.offset))
      if (options?.sortBy) params.append('sortBy', options.sortBy)
      if (options?.orderBy) params.append('orderBy', options.orderBy)

      const queryString = params.toString()
      const fullUrl = queryString ? `${url}?${queryString}` : url

      const response = await this.axios.get(fullUrl)
      const result = ListAgentsResponseSchema.safeParse(response.data)
      if (!result.success) {
        throw new Error('Not a valid Agents array.')
      }
      return result.data
    } catch (error) {
      throw processError(error, 'Failed to list agents.')
    }
  }

  public async createAgent(form: AddAgentForm): Promise<CreateAgentResponse> {
    const url = this.agentPaths.base
    try {
      const payload = form satisfies CreateAgentRequest
      const response = await this.axios.post(url, payload)
      const data = CreateAgentResponseSchema.parse(response.data)
      return data
    } catch (error) {
      throw processError(error, 'Failed to create agent.')
    }
  }

  public async getAgent(id: string): Promise<GetAgentResponse> {
    const url = this.agentPaths.withId(id)
    try {
      const response = await this.axios.get(url)
      const data = GetAgentResponseSchema.parse(response.data)
      if (data.id !== id) {
        throw new Error('Agent ID mismatch in response')
      }
      return data
    } catch (error) {
      throw processError(error, 'Failed to get agent.')
    }
  }

  public async deleteAgent(id: string): Promise<void> {
    const url = this.agentPaths.withId(id)
    try {
      await this.axios.delete(url)
    } catch (error) {
      throw processError(error, 'Failed to delete agent.')
    }
  }

  public async updateAgent(form: UpdateAgentForm): Promise<UpdateAgentResponse> {
    const url = this.agentPaths.withId(form.id)
    try {
      const payload = form satisfies UpdateAgentRequest
      const response = await this.axios.patch(url, payload)
      const data = UpdateAgentResponseSchema.parse(response.data)
      if (data.id !== form.id) {
        throw new Error('Agent ID mismatch in response')
      }
      return data
    } catch (error) {
      throw processError(error, 'Failed to updateAgent.')
    }
  }

  public async reorderSessions(agentId: string, orderedIds: string[], workspaceKey?: string): Promise<void> {
    const url = `${this.getSessionPaths(agentId).base}/reorder`
    try {
      const payload: { ordered_ids: string[]; workspace_key?: string } = { ordered_ids: orderedIds }
      if (typeof workspaceKey === 'string' && workspaceKey.trim() !== '') {
        payload.workspace_key = workspaceKey
      }
      await this.axios.put(url, payload)
    } catch (error) {
      throw processError(error, 'Failed to reorder sessions.')
    }
  }

  public async listSessions(agentId: string, options?: ListOptions): Promise<ListAgentSessionsResponse> {
    const url = this.getSessionPaths(agentId).base
    try {
      const response = await this.axios.get(url, { params: options })
      // 2026-09-27 逐行容错防毒化（变更档 20260927_模块0_zod逐行容错防毒化.md；
      // ledger/33 §二 E4 方向④ + §五 E4 判据，人类预批）：
      // 包络（data 数组 + 分页字段）维持 fail-closed 严格校验；
      // 行级改逐行 safeParse——毒化行隔离剔除 + warn 留痕（可观测，非静默吞没），
      // 健康行照常返回。背景：data_0004 前一条缺 accessible_paths 的治理子会话行
      // 曾毒化整个 listSessions（DataMigrationService.ts:104）。getSession 单行严格
      // 校验维持不变（2026-08-26 裁决面）。
      const envelope = ListAgentSessionsResponseSchema.extend({ data: z.array(z.unknown()) }).safeParse(response.data)
      if (!envelope.success) {
        throw new Error('Not a valid Sessions array.')
      }
      const data: ListAgentSessionsResponse['data'] = []
      envelope.data.data.forEach((row, index) => {
        const parsed = AgentSessionEntitySchema.safeParse(row)
        if (parsed.success) {
          data.push(parsed.data)
        } else {
          const rowId = (row as { id?: unknown } | null)?.id
          logger.warn('listSessions: 隔离剔除毒化会话行（健康行照常返回）', {
            index,
            id: typeof rowId === 'string' ? rowId : undefined,
            issues: parsed.error.issues.map((issue) => `${issue.path.join('.')}: ${issue.message}`)
          })
        }
      })
      return { ...envelope.data, data }
    } catch (error) {
      throw processError(error, 'Failed to list sessions.')
    }
  }

  public async listChildSessions(agentId: string, parentSessionId: string): Promise<ListChildSessionsResponse> {
    const url = `${this.getSessionPaths(agentId).withId(parentSessionId)}/children`
    try {
      const response = await this.axios.get(url)
      // 2026-09-27 逐行容错防毒化（与 listSessions 同一口径，委派区数据源）：
      // 包络 fail-closed；行级逐行 safeParse，毒化行隔离剔除 + warn 留痕。
      const envelope = ListChildSessionsResponseSchema.extend({ data: z.array(z.unknown()) }).safeParse(response.data)
      if (!envelope.success) {
        throw new Error('Not a valid child sessions array.')
      }
      const data: ListChildSessionsResponse['data'] = []
      envelope.data.data.forEach((row, index) => {
        // R3-1（H3=D）：ChildSessionEntitySchema 已收录可选 `created_at`（排序辅助），
        // safeParse 不再将其剥离；origin 分组只依赖 originInputId，不依赖 created_at。
        const parsed = ChildSessionEntitySchema.safeParse(row)
        if (parsed.success) {
          data.push(parsed.data)
        } else {
          const rowId = (row as { id?: unknown } | null)?.id
          logger.warn('listChildSessions: 隔离剔除毒化子会话行（健康行照常返回）', {
            index,
            id: typeof rowId === 'string' ? rowId : undefined,
            issues: parsed.error.issues.map((issue) => `${issue.path.join('.')}: ${issue.message}`)
          })
        }
      })
      return { ...envelope.data, data }
    } catch (error) {
      throw processError(error, 'Failed to list child sessions.')
    }
  }

  public async createSession(agentId: string, session: CreateSessionForm): Promise<CreateAgentSessionResponse> {
    const url = this.getSessionPaths(agentId).base
    try {
      const payload = session satisfies CreateSessionRequest
      const response = await this.axios.post(url, payload)
      const data = CreateAgentSessionResponseSchema.parse(response.data)
      return data
    } catch (error) {
      throw processError(error, 'Failed to add session.')
    }
  }

  public async getSession(
    agentId: string,
    sessionId: string,
    workspaceKey?: string
  ): Promise<GetAgentSessionResponse> {
    const url = this.getSessionPaths(agentId).withId(sessionId)
    try {
      const response = await this.axios.get(
        url,
        typeof workspaceKey === 'string' && workspaceKey.trim() !== '' ? { params: { workspaceKey } } : undefined
      )
      // 2026-08-26 裁决（策略文档 Batch 1 A2）：启用校验。listSessions 已对同一实体
      // schema 全量校验，且 data_0004 迁移已回填历史 accessible_paths NULL 脏行，
      // getSession 不存在额外逃逸面；开着校验可把"单行毒化"挡在边界而非流进 UI。
      const data = GetAgentSessionResponseSchema.parse(response.data)
      if (sessionId !== data.id) {
        throw new Error('Session ID mismatch in response')
      }
      return data
    } catch (error) {
      throw processError(error, 'Failed to get session.')
    }
  }

  public async deleteSession(agentId: string, sessionId: string, options?: SessionDeleteOptions): Promise<void> {
    const url = this.getSessionPaths(agentId).withId(sessionId)
    try {
      // options 可选：备份清理配置经 DELETE body 传给主进程（旧调用不传 = 保持兼容）。
      await this.axios.delete(url, options ? { data: options } : undefined)
    } catch (error) {
      throw processError(error, 'Failed to delete session.')
    }
  }

  public async deleteSessionMessage(agentId: string, sessionId: string, messageId: number): Promise<void> {
    const url = this.getSessionMessagesPaths(agentId, sessionId).withId(messageId)
    try {
      await this.axios.delete(url)
    } catch (error) {
      throw processError(error, 'Failed to delete session message.')
    }
  }

  public async updateSession(agentId: string, session: UpdateSessionForm): Promise<GetAgentSessionResponse> {
    const url = this.getSessionPaths(agentId).withId(session.id)
    try {
      const payload = session satisfies UpdateSessionRequest
      const response = await this.axios.patch(url, payload)
      const data = GetAgentSessionResponseSchema.parse(response.data)
      if (session.id !== data.id) {
        throw new Error('Session ID mismatch in response')
      }
      return data
    } catch (error) {
      throw processError(error, 'Failed to update session.')
    }
  }

  public async getModels(props?: ApiModelsFilter): Promise<ApiModelsResponse> {
    const url = this.getModelsPath(props)
    try {
      const response = await this.axios.get(url)
      const data = ApiModelsResponseSchema.parse(response.data)
      return data
    } catch (error) {
      throw processError(error, 'Failed to get models.')
    }
  }

  // --- Task CRUD ---

  public async listTasks(options?: ListOptions): Promise<ListTasksResponse> {
    const url = this.taskPaths.base
    try {
      const response = await this.axios.get(url, { params: options })
      const result = ListTasksResponseSchema.safeParse(response.data)
      if (!result.success) {
        throw new Error('Not a valid Tasks response.')
      }
      return result.data
    } catch (error) {
      throw processError(error, 'Failed to list tasks.')
    }
  }

  public async createTask(agentId: string, task: CreateTaskRequest): Promise<ScheduledTaskEntity> {
    const url = this.taskPaths.base
    try {
      const response = await this.axios.post(url, { agent_id: agentId, ...task })
      const data = ScheduledTaskEntitySchema.parse(response.data)
      return data
    } catch (error) {
      throw processError(error, 'Failed to create task.')
    }
  }

  public async getTask(taskId: string): Promise<ScheduledTaskEntity> {
    const url = this.taskPaths.withId(taskId)
    try {
      const response = await this.axios.get(url)
      const data = ScheduledTaskEntitySchema.parse(response.data)
      return data
    } catch (error) {
      throw processError(error, 'Failed to get task.')
    }
  }

  public async updateTask(taskId: string, updates: UpdateTaskRequest): Promise<ScheduledTaskEntity> {
    const url = this.taskPaths.withId(taskId)
    try {
      const response = await this.axios.patch(url, updates)
      const data = ScheduledTaskEntitySchema.parse(response.data)
      return data
    } catch (error) {
      throw processError(error, 'Failed to update task.')
    }
  }

  public async deleteTask(taskId: string): Promise<void> {
    const url = this.taskPaths.withId(taskId)
    try {
      await this.axios.delete(url)
    } catch (error) {
      throw processError(error, 'Failed to delete task.')
    }
  }

  public async runTask(taskId: string): Promise<void> {
    const url = this.taskPaths.run(taskId)
    try {
      await this.axios.post(url)
    } catch (error) {
      throw processError(error, 'Failed to run task.')
    }
  }

  // --- Channel CRUD ---

  public async listChannels(filters?: { agent_id?: string; type?: string }): Promise<{ data: any[]; total: number }> {
    const url = this.channelPaths.base
    try {
      const response = await this.axios.get(url, { params: filters })
      return response.data
    } catch (error) {
      throw processError(error, 'Failed to list channels.')
    }
  }

  public async createChannel(data: Record<string, unknown>): Promise<any> {
    const url = this.channelPaths.base
    try {
      const response = await this.axios.post(url, data)
      return response.data
    } catch (error) {
      throw processError(error, 'Failed to create channel.')
    }
  }

  public async updateChannel(id: string, data: Record<string, unknown>): Promise<any> {
    const url = this.channelPaths.withId(id)
    try {
      const response = await this.axios.patch(url, data)
      return response.data
    } catch (error) {
      throw processError(error, 'Failed to update channel.')
    }
  }

  public async deleteChannel(id: string): Promise<void> {
    const url = this.channelPaths.withId(id)
    try {
      await this.axios.delete(url)
    } catch (error) {
      throw processError(error, 'Failed to delete channel.')
    }
  }

  public async getTaskLogs(taskId: string, options?: ListOptions): Promise<ListTaskLogsResponse> {
    const url = this.taskPaths.logs(taskId)
    try {
      const response = await this.axios.get(url, { params: options })
      const result = ListTaskLogsResponseSchema.safeParse(response.data)
      if (!result.success) {
        throw new Error('Not a valid TaskLogs response.')
      }
      return result.data
    } catch (error) {
      throw processError(error, 'Failed to get task logs.')
    }
  }
}
