import path from 'node:path'

import { loggerService } from '@logger'
import { resolveBridgeBaseUrl } from '@main/apiServer/portSpectrum'
import { purgeBackupsForSession } from '@main/services/AgentSessionBackupPurgeService'
import { AgentModelValidationError, sessionService } from '@main/services/agents'
import { broadcastSessionsListChanged } from '@main/services/agents/services/channels/sessionStreamIpc'
import { sessionRelay } from '@main/services/agents/services/EurekaAgentService'
import { workspaceKeyOf } from '@main/services/agents/services/workspaceKey'
import { eurekaLocalFetch } from '@main/services/eurekaLocalFetch'
import type { ListAgentSessionsResponse, S3Config, UpdateSessionResponse, WebDavConfig } from '@types'
import { type ReplaceSessionRequest } from '@types'
import type { Request, Response } from 'express'

import type { ValidationRequest } from '../validators/zodValidator'

const logger = loggerService.withContext('ApiServerSessionsHandlers')

const modelValidationErrorBody = (error: AgentModelValidationError) => ({
  error: {
    message: `Invalid ${error.context.field}: ${error.detail.message}`,
    type: 'invalid_request_error',
    code: error.detail.code
  }
})

export const createSession = async (req: Request, res: Response): Promise<Response> => {
  const { agentId } = req.params
  try {
    const sessionData = req.body

    logger.debug('Creating new session', { agentId })
    logger.debug('Session payload', { sessionData })

    // D1 子件④（2026-09-25）：API server 建行 = 用户面入口，标 source='user'
    const session = await sessionService.createSession(agentId, sessionData, 'user')

    // F21 R17 D5（2026-10-11）：建行成功 → 列表变更广播（列表事件驱动刷新，定向 agentId）。
    // 失败路径（catch 500）不触达本行 = 失败关闭，不误报可刷新。
    broadcastSessionsListChanged(agentId)

    logger.info('Session created', { agentId, sessionId: session?.id })
    return res.status(201).json(session)
  } catch (error: any) {
    if (error instanceof AgentModelValidationError) {
      logger.warn('Session model validation error during create', {
        agentId,
        agentType: error.context.agentType,
        field: error.context.field,
        model: error.context.model,
        detail: error.detail
      })
      return res.status(400).json(modelValidationErrorBody(error))
    }

    logger.error('Error creating session', { error, agentId })
    return res.status(500).json({
      error: {
        message: `Failed to create session: ${error.message}`,
        type: 'internal_error',
        code: 'session_creation_failed'
      }
    })
  }
}

export const listSessions = async (req: Request, res: Response): Promise<Response> => {
  const { agentId } = req.params
  try {
    const limit = req.query.limit ? parseInt(req.query.limit as string) : 20
    const offset = req.query.offset ? parseInt(req.query.offset as string) : 0
    const status = req.query.status as any
    // D1 子件④（2026-09-25）：「显示全部」开关——query 透传 includeAllSources
    // （truthy 即开；'false'/'0' 显式关闭防字符串真值陷阱）
    const includeAllSourcesRaw = String(req.query.includeAllSources ?? '').toLowerCase()
    const includeAllSources = includeAllSourcesRaw !== '' && includeAllSourcesRaw !== 'false' && includeAllSourcesRaw !== '0'
    // E62（F14d/SB8/L4）：工程仓视图键透传——渲染层传原始路径，服务端经
    // workspaceKeyOf 归一（单一真相源在主进程，win32 大小写/分隔符/盘符统一）；
    // 归一后空串 = 缺省（不加谓词，既有行为不变）。
    const workspaceKeyRaw = typeof req.query.workspaceKey === 'string' ? req.query.workspaceKey : ''
    const workspaceKey = workspaceKeyRaw.trim() !== '' ? workspaceKeyOf(workspaceKeyRaw) : undefined

    logger.debug('Listing agent sessions', { agentId, limit, offset, status, includeAllSources })

    const result = await sessionService.listSessions(agentId, { limit, offset, includeAllSources, workspaceKey })

    logger.info('Agent sessions listed', {
      agentId,
      returned: result.sessions.length,
      total: result.total,
      limit,
      offset
    })
    return res.json({
      data: result.sessions,
      total: result.total,
      limit,
      offset
    })
  } catch (error: any) {
    logger.error('Error listing sessions', {
      agentId,
      message: error?.message ?? String(error),
      stack: error?.stack,
      code: error?.code
    })
    return res.status(500).json({
      error: {
        message: 'Failed to list sessions',
        type: 'internal_error',
        code: 'session_list_failed'
      }
    })
  }
}

export const listChildSessions = async (req: Request, res: Response): Promise<Response> => {
  const { agentId, sessionId } = req.params
  try {
    logger.debug('Listing child sessions', { agentId, sessionId })

    const children = await sessionService.listChildSessions(sessionId)

    logger.info('Child sessions listed', { agentId, sessionId, returned: children.length })
    return res.json({ data: children, total: children.length })
  } catch (error: any) {
    logger.error('Error listing child sessions', { error, agentId, sessionId })
    return res.status(500).json({
      error: {
        message: 'Failed to list child sessions',
        type: 'internal_error',
        code: 'session_child_list_failed'
      }
    })
  }
}

export const getSession = async (req: Request, res: Response): Promise<Response> => {
  try {
    const { agentId, sessionId } = req.params
    const workspaceKeyRaw = typeof req.query.workspaceKey === 'string' ? req.query.workspaceKey : ''
    const workspaceKey = workspaceKeyRaw.trim() !== '' ? workspaceKeyOf(workspaceKeyRaw) : undefined
    logger.debug('Getting session', { agentId, sessionId, workspaceKey })

    const session = await sessionService.getSession(agentId, sessionId, { workspaceKey })

    if (!session) {
      logger.warn('Session not found', { agentId, sessionId })
      return res.status(404).json({
        error: {
          message: 'Session not found',
          type: 'not_found',
          code: 'session_not_found'
        }
      })
    }

    // // Verify session belongs to the agent
    //   logger.warn(`Session ${sessionId} does not belong to agent ${agentId}`)
    //   return res.status(404).json({
    //     error: {
    //       message: 'Session not found for this agent',
    //       type: 'not_found',
    //       code: 'session_not_found'
    //     }
    //   })
    // }
    return res.json(session)
  } catch (error: any) {
    logger.error('Error getting session', { error, agentId: req.params.agentId, sessionId: req.params.sessionId })
    return res.status(500).json({
      error: {
        message: 'Failed to get session',
        type: 'internal_error',
        code: 'session_get_failed'
      }
    })
  }
}

export const updateSession = async (req: Request, res: Response): Promise<Response> => {
  const { agentId, sessionId } = req.params
  try {
    logger.debug('Updating session', { agentId, sessionId })
    logger.debug('Replace payload', { body: req.body })

    // First check if session exists and belongs to agent
    const existingSession = await sessionService.getSession(agentId, sessionId)
    if (!existingSession || existingSession.agent_id !== agentId) {
      logger.warn('Session not found for update', { agentId, sessionId })
      return res.status(404).json({
        error: {
          message: 'Session not found for this agent',
          type: 'not_found',
          code: 'session_not_found'
        }
      })
    }

    const { validatedBody } = req as ValidationRequest
    const replacePayload = (validatedBody ?? {}) as ReplaceSessionRequest

    const session = await sessionService.updateSession(agentId, sessionId, replacePayload)

    if (!session) {
      logger.warn('Session missing during update', { agentId, sessionId })
      return res.status(404).json({
        error: {
          message: 'Session not found',
          type: 'not_found',
          code: 'session_not_found'
        }
      })
    }

    logger.info('Session updated', { agentId, sessionId })
    return res.json(session satisfies UpdateSessionResponse)
  } catch (error: any) {
    if (error instanceof AgentModelValidationError) {
      logger.warn('Session model validation error during update', {
        agentId,
        sessionId,
        agentType: error.context.agentType,
        field: error.context.field,
        model: error.context.model,
        detail: error.detail
      })
      return res.status(400).json(modelValidationErrorBody(error))
    }

    logger.error('Error updating session', { error, agentId, sessionId })
    return res.status(500).json({
      error: {
        message: `Failed to update session: ${error.message}`,
        type: 'internal_error',
        code: 'session_update_failed'
      }
    })
  }
}

export const patchSession = async (req: Request, res: Response): Promise<Response> => {
  const { agentId, sessionId } = req.params
  try {
    logger.debug('Patching session', { agentId, sessionId })
    logger.debug('Patch payload', { body: req.body })

    // First check if session exists and belongs to agent
    const existingSession = await sessionService.getSession(agentId, sessionId)
    if (!existingSession || existingSession.agent_id !== agentId) {
      logger.warn('Session not found for patch', { agentId, sessionId })
      return res.status(404).json({
        error: {
          message: 'Session not found for this agent',
          type: 'not_found',
          code: 'session_not_found'
        }
      })
    }

    const updateSession = { ...existingSession, ...req.body }
    const session = await sessionService.updateSession(agentId, sessionId, updateSession)

    if (!session) {
      logger.warn('Session missing while patching', { agentId, sessionId })
      return res.status(404).json({
        error: {
          message: 'Session not found',
          type: 'not_found',
          code: 'session_not_found'
        }
      })
    }

    logger.info('Session patched', { agentId, sessionId })
    return res.json(session)
  } catch (error: any) {
    if (error instanceof AgentModelValidationError) {
      logger.warn('Session model validation error during patch', {
        agentId,
        sessionId,
        agentType: error.context.agentType,
        field: error.context.field,
        model: error.context.model,
        detail: error.detail
      })
      return res.status(400).json(modelValidationErrorBody(error))
    }

    logger.error('Error patching session', { error, agentId, sessionId })
    return res.status(500).json({
      error: {
        message: `Failed to patch session, ${error.message}`,
        type: 'internal_error',
        code: 'session_patch_failed'
      }
    })
  }
}

const SESSION_DELETE_KERNEL_TIMEOUT_MS = 30_000
// 与 BackupManager 私有 backupDir 同源（<temp>/cherry-studio/backup；win32 下 env TEMP===app.getPath('temp')）。
const DEFAULT_LOCAL_BACKUP_DIR = path.join(
  process.env.TEMP || process.env.TMP || process.env.TMPDIR || '/tmp',
  'cherry-studio',
  'backup'
)

interface SessionDeleteBackupConfig {
  localBackupDir?: string
  webdav?: WebDavConfig
  s3?: S3Config
}

interface BackupPurgeDeps {
  sessionIds?: string[]
  agentSessionIds?: string[]
  localBackupDirs?: string[] | (() => Promise<string[]> | string[])
  webdavConfigs?: WebDavConfig[] | (() => Promise<WebDavConfig[]> | WebDavConfig[])
  s3Configs?: S3Config[] | (() => Promise<S3Config[]> | S3Config[])
}

interface BackupPurgeFailure {
  backend: string
  path: string
  error: string
}

type BackupPurgeResult = { deleted: number; failed: BackupPurgeFailure[] }

type BackupPurgeFn = (
  sessionId: string,
  agentSessionId: string | null,
  deps?: BackupPurgeDeps
) => Promise<BackupPurgeResult>

let injectedBackupPurge: BackupPurgeFn | null = null

/** 测试注入 B 叶冻结接口桩。 */
export function __setBackupPurgeForTest(fn: BackupPurgeFn | null): void {
  injectedBackupPurge = fn
}

interface FilesServiceLike {
  deleteFilesBestEffort(fileIds: string[]): Promise<{
    deleted: string[]
    residual: Array<{ fileId: string; error: { code?: string; message?: string } }>
  }>
}

let injectedFilesServiceFactory: (() => FilesServiceLike) | null = null

/** 测试注入 EurekaFilesService 桩（生产走 new EurekaFilesService()）。 */
export function __setFilesServiceForTest(factory: (() => FilesServiceLike) | null): void {
  injectedFilesServiceFactory = factory
}

async function resolveFilesService(): Promise<FilesServiceLike> {
  if (injectedFilesServiceFactory) return injectedFilesServiceFactory()
  const { EurekaFilesService } = await import('@main/services/EurekaFilesService')
  return new EurekaFilesService()
}

async function resolveBackupPurge(): Promise<BackupPurgeFn> {
  // B 已就绪：静态 import（避免打包期动态解析失败）；测试可注入桩。
  return injectedBackupPurge ?? (purgeBackupsForSession as unknown as BackupPurgeFn)
}

function toStringArray(value: unknown): string[] {
  return Array.isArray(value)
    ? value.filter((item): item is string => typeof item === 'string' && item.trim() !== '')
    : []
}

/**
 * 由请求体 `backup`（渲染层按 settings 构造）构造备份清理 deps：
 * - 本地：默认 temp backupDir（+ 自选目录）；
 * - WebDAV：host 非空才纳入；
 * - S3：endpoint + bucket 均非空才纳入。
 * 凭据只透传，不写日志。
 */
function buildBackupDeps(raw: unknown): { deps: BackupPurgeDeps; remoteConfigured: boolean } {
  const deps: BackupPurgeDeps = {}
  let remoteConfigured = false
  const backup = raw && typeof raw === 'object' ? (raw as SessionDeleteBackupConfig) : null
  const localDir = typeof backup?.localBackupDir === 'string' ? backup.localBackupDir.trim() : ''
  deps.localBackupDirs = localDir ? [DEFAULT_LOCAL_BACKUP_DIR, localDir] : [DEFAULT_LOCAL_BACKUP_DIR]
  const webdav = backup?.webdav
  if (webdav && typeof webdav === 'object') {
    const host = typeof webdav.webdavHost === 'string' ? webdav.webdavHost.trim() : ''
    if (host) {
      deps.webdavConfigs = [webdav]
      remoteConfigured = true
    }
  }
  const s3 = backup?.s3
  if (s3 && typeof s3 === 'object') {
    const endpoint = typeof s3.endpoint === 'string' ? s3.endpoint.trim() : ''
    const bucket = typeof s3.bucket === 'string' ? s3.bucket.trim() : ''
    if (endpoint && bucket) {
      deps.s3Configs = [s3]
      remoteConfigured = true
    }
  }
  return { deps, remoteConfigured }
}

async function purgeBackupsBestEffort(
  sessionId: string,
  agentSessionId: string | null,
  deps: BackupPurgeDeps
): Promise<void> {
  try {
    const fn = await resolveBackupPurge()
    const result = await fn(sessionId, agentSessionId, deps)
    if (result?.failed?.length) {
      // 只记失败条数/后端，不回显路径中的敏感配置。
      logger.warn('backup purge residual failures', { sessionId, count: result.failed.length })
    }
  } catch (error) {
    logger.warn('backup purge failed (residual; not blocking delete)', {
      sessionId,
      error: error instanceof Error ? error.message : String(error)
    })
  }
}

async function purgeAttachmentsBestEffort(sessionId: string, attachments: string[]): Promise<void> {
  if (attachments.length === 0) return
  try {
    const service = await resolveFilesService()
    const result = await service.deleteFilesBestEffort(attachments)
    if (result?.residual?.length) {
      // 不得记录附件内容 / fileId，只记残差条数。
      logger.warn('attachment purge residual', { sessionId, count: result.residual.length })
    }
  } catch (error) {
    logger.warn('attachment purge failed (residual; not blocking delete)', {
      sessionId,
      error: error instanceof Error ? error.message : String(error)
    })
  }
}

type KernelDeleteFailure = {
  ok: false
  status: number
  message: string
  partial?: boolean
  purged?: string[]
  failedSessionId?: string | null
  removedEvents?: number
}

type KernelDeleteOutcome =
  | { ok: true; absent: boolean; attachments: string[]; purged: string[]; parseFailed: boolean }
  | KernelDeleteFailure

interface ParsedKernelDeleteBody {
  absent: boolean
  attachments: string[]
  purged: string[]
  parseFailed: boolean
}

function unwrapKernelDeletePayload(payload: unknown): Record<string, unknown> {
  // 桥成功响应包 `{data: <核结果>}`；兼容未包裹形态。
  const container =
    payload && typeof payload === 'object' && typeof (payload as { data?: unknown }).data === 'object'
      ? (payload as { data: unknown }).data
      : payload
  return (container && typeof container === 'object' ? container : {}) as Record<string, unknown>
}

async function parseKernelDeleteBody(response: Response): Promise<ParsedKernelDeleteBody> {
  if (response.status === 204) {
    return { absent: false, attachments: [], purged: [], parseFailed: false }
  }
  let text = ''
  try {
    text = await response.text()
  } catch {
    return { absent: false, attachments: [], purged: [], parseFailed: true }
  }
  if (text.trim() === '') {
    return { absent: false, attachments: [], purged: [], parseFailed: false }
  }
  let payload: unknown
  try {
    payload = JSON.parse(text)
  } catch {
    return { absent: false, attachments: [], purged: [], parseFailed: true }
  }
  const record = unwrapKernelDeletePayload(payload)
  return {
    absent: record.already_absent === true,
    attachments: toStringArray(record.attachments),
    purged: toStringArray(record.purged),
    parseFailed: false
  }
}

/** 解析 409/503 拒绝体（含 error.details）：partial/purged/failed_session_id/removed_events。 */
async function parseKernelDeleteFailure(response: Response, fallback: string): Promise<KernelDeleteFailure> {
  let text = ''
  try {
    text = await response.text()
  } catch {
    return { ok: false, status: response.status, message: fallback }
  }
  if (text.trim() === '') {
    return { ok: false, status: response.status, message: fallback }
  }
  let payload: unknown
  try {
    payload = JSON.parse(text)
  } catch {
    return { ok: false, status: response.status, message: fallback }
  }
  const body = (payload && typeof payload === 'object' ? payload : {}) as Record<string, unknown>
  const errorBlock =
    body.error && typeof body.error === 'object' ? (body.error as Record<string, unknown>) : {}
  const details =
    errorBlock.details && typeof errorBlock.details === 'object'
      ? (errorBlock.details as Record<string, unknown>)
      : {}
  const message =
    typeof errorBlock.message === 'string' && errorBlock.message !== '' ? errorBlock.message : fallback
  const partialRaw = body.partial ?? details.partial
  const partial = typeof partialRaw === 'boolean' ? partialRaw : undefined
  const purged = toStringArray(details.purged ?? body.purged)
  const failedRaw = details.failed_session_id ?? body.failed_session_id
  const failedSessionId =
    typeof failedRaw === 'string' ? failedRaw : failedRaw == null ? undefined : String(failedRaw)
  const removedRaw = details.removed_events ?? body.removed_events
  const removedEvents =
    typeof removedRaw === 'number' && Number.isFinite(removedRaw) ? removedRaw : undefined
  return {
    ok: false,
    status: response.status,
    message,
    ...(partial !== undefined ? { partial } : {}),
    ...(purged.length > 0 ? { purged } : {}),
    ...(failedSessionId !== undefined ? { failedSessionId } : {}),
    ...(removedEvents !== undefined ? { removedEvents } : {})
  }
}

async function tryKernelDeleteSession(kernelId: string): Promise<KernelDeleteOutcome> {
  let base = ''
  try {
    base = String(resolveBridgeBaseUrl() ?? '').replace(/\/+$/, '')
  } catch (error) {
    return { ok: false, status: 503, message: error instanceof Error ? error.message : String(error) }
  }
  if (!base) return { ok: false, status: 503, message: 'bridge base url unavailable' }
  try {
    const response = await eurekaLocalFetch(`${base}/api/session/${encodeURIComponent(kernelId)}`, {
      method: 'DELETE',
      signal: AbortSignal.timeout(SESSION_DELETE_KERNEL_TIMEOUT_MS)
    })
    if (response.status === 404) {
      // ND5：桥 404 = 路由/上游异常；仅当 body 明确 already_absent:true 才视为 absent。
      const parsed = await parseKernelDeleteBody(response)
      if (parsed.absent) {
        return {
          ok: true,
          absent: true,
          attachments: parsed.attachments,
          purged: parsed.purged,
          parseFailed: parsed.parseFailed
        }
      }
      return { ok: false, status: 404, message: 'kernel delete 404 without already_absent confirmation' }
    }
    if (!response.ok) {
      return await parseKernelDeleteFailure(response, `kernel delete failed: HTTP ${response.status}`)
    }
    const parsed = await parseKernelDeleteBody(response)
    return {
      ok: true,
      absent: parsed.absent,
      attachments: parsed.attachments,
      purged: parsed.purged,
      parseFailed: parsed.parseFailed
    }
  } catch (error) {
    return { ok: false, status: 502, message: error instanceof Error ? error.message : String(error) }
  }
}

export const deleteSession = async (req: Request, res: Response): Promise<Response> => {
  const { agentId, sessionId } = req.params
  try {
    logger.debug('Deleting session', { agentId, sessionId })

    const target = await sessionService.resolveSessionDeleteTarget(agentId, sessionId)
    if (!target.localExists && !target.agentSessionId) {
      logger.warn('Session not found for deletion', { agentId, sessionId })
      return res.status(404).json({
        error: {
          message: 'Session not found for this agent',
          type: 'not_found',
          code: 'session_not_found'
        }
      })
    }

    // kernel-first：先删核真相；失败（含 409/503）阻断，绝不动本地（禁「核有/本地无」分叉）。
    let kernelAttachments: string[] = []
    if (target.agentSessionId) {
      const outcome = await tryKernelDeleteSession(target.agentSessionId)
      if (!outcome.ok) {
        // ND1：透传核拒绝细节（partial/purged/failed_session_id/removed_events），不误报成功、不动本地。
        logger.warn('Session delete blocked by kernel', {
          agentId,
          sessionId,
          kernelSessionId: target.agentSessionId,
          status: outcome.status,
          message: outcome.message,
          partial: outcome.partial,
          purged: outcome.purged,
          failed_session_id: outcome.failedSessionId,
          removed_events: outcome.removedEvents
        })
        const status = outcome.status === 409 || outcome.status === 503 ? outcome.status : 502
        return res.status(status).json({
          error: {
            message: `Kernel session delete blocked: ${outcome.message}`,
            type: outcome.status === 409 ? 'conflict' : 'upstream_error',
            code: outcome.status === 409 ? 'session_delete_conflict' : 'session_delete_blocked'
          }
        })
      }
      if (outcome.absent) {
        logger.info('Kernel session already absent (idempotent success)', {
          agentId,
          sessionId,
          kernelSessionId: target.agentSessionId
        })
      }
      kernelAttachments = outcome.attachments
      if (outcome.parseFailed) {
        logger.warn('session delete residual', { code: 'attachments_parse_failed', sessionId })
      }
    } else {
      // 归档会话：核 id 缺失 → 跳核、删本地；附件未知登记残差。
      logger.warn('session delete residual', { code: 'attachments_unknown_no_kernel_id', sessionId })
    }

    // 核成功后本地物理删（物理删 sessions/session_messages + 目录墓碑 + 子链）；返回级联明细。
    let localIds: string[] = [sessionId]
    let kernelIds: string[] = target.agentSessionId ? [target.agentSessionId] : []
    if (target.localExists) {
      const details = await sessionService.deleteSessionWithDetails(agentId, sessionId)
      if (details.deleted) {
        if (details.localIds.length > 0) localIds = details.localIds
        if (details.kernelIds.length > 0) kernelIds = details.kernelIds
      } else {
        // D9：本地行已被并发删除 → 幂等成功（不返回 404；仅「本地不存在且无核 id」才 404）。
        logger.info('Session already deleted concurrently (idempotent success)', { agentId, sessionId })
      }
    }

    // 附件 best-effort（核成功且本地删除后；失败只 residual，不阻断；不记录附件内容）。
    await purgeAttachmentsBestEffort(sessionId, kernelAttachments)

    // 备份归档整份清理（best-effort；含级联 id；远端/自选目录按请求体 deps）。
    const { deps: backupDeps, remoteConfigured } = buildBackupDeps(
      (req.body as { backup?: unknown } | undefined)?.backup
    )
    if (!remoteConfigured) {
      logger.info('session delete residual', { code: 'remote_backup_config_absent', sessionId })
    }
    await purgeBackupsBestEffort(sessionId, target.agentSessionId, {
      ...backupDeps,
      sessionIds: localIds,
      agentSessionIds: kernelIds
    })

    // P4-1（S4.5 T10.5，2026-09-02）：DB 删除成功后注销 relay 条目——消除幽灵父
    // 消费广播（已删会话 listener 不得继续消费广播/具现/置脏，H1/F-Q 双父土壤）。
    sessionRelay.unregisterByCherryId(sessionId)

    // 列表变更广播（删除成功 → 列表事件驱动刷新，定向 agentId）。
    broadcastSessionsListChanged(agentId)

    logger.info('Session deleted', { agentId, sessionId })

    const { total } = await sessionService.listSessions(agentId, { limit: 1 })

    if (total === 0) {
      logger.info('No remaining sessions, creating default', { agentId })
      try {
        const fallbackSession = await sessionService.createSession(agentId, {})
        logger.info('Default session created after delete', {
          agentId,
          sessionId: fallbackSession?.id
        })
      } catch (recoveryError: any) {
        logger.error('Failed to recreate session after deleting last session', {
          agentId,
          error: recoveryError
        })
        return res.status(500).json({
          error: {
            message: `Failed to recreate session after deletion: ${recoveryError.message}`,
            type: 'internal_error',
            code: 'session_recovery_failed'
          }
        })
      }
    }

    return res.status(204).send()
  } catch (error: any) {
    logger.error('Error deleting session', { error, agentId: req.params.agentId, sessionId: req.params.sessionId })
    return res.status(500).json({
      error: {
        message: 'Failed to delete session',
        type: 'internal_error',
        code: 'session_delete_failed'
      }
    })
  }
}

export const reorderSessions = async (req: Request, res: Response): Promise<Response> => {
  const { agentId } = req.params
  try {
    const { ordered_ids, workspace_key } = req.body ?? {}

    if (
      !Array.isArray(ordered_ids) ||
      ordered_ids.length === 0 ||
      !ordered_ids.every((id: unknown) => typeof id === 'string' && id.length > 0)
    ) {
      return res.status(400).json({
        error: {
          message: 'ordered_ids must be a non-empty array of session IDs',
          type: 'invalid_request_error',
          code: 'invalid_ordered_ids'
        }
      })
    }

    // 2026-12-17 二次修复：可选 workspace_key 透传（非 string/空串忽略，缺省由
    // SessionService 按 orderedIds 本地会话 workspace_key 派生，保持向后兼容）。
    const workspaceKey =
      typeof workspace_key === 'string' && workspace_key.trim() !== '' ? workspace_key : undefined

    logger.debug('Reordering sessions', { agentId, count: ordered_ids.length, workspaceKey })
    await sessionService.reorderSessions(agentId, ordered_ids, workspaceKey)

    logger.info('Sessions reordered', { agentId, count: ordered_ids.length })
    return res.json({ success: true })
  } catch (error: any) {
    logger.error('Error reordering sessions', { error, agentId })
    return res.status(500).json({
      error: {
        message: 'Failed to reorder sessions',
        type: 'internal_error',
        code: 'session_reorder_failed'
      }
    })
  }
}

// Convenience endpoints for sessions without agent context
export const listAllSessions = async (req: Request, res: Response): Promise<Response> => {
  try {
    const limit = req.query.limit ? parseInt(req.query.limit as string) : 20
    const offset = req.query.offset ? parseInt(req.query.offset as string) : 0
    const status = req.query.status as any

    logger.debug('Listing all sessions', { limit, offset, status })

    const result = await sessionService.listSessions(undefined, { limit, offset })

    logger.info('Sessions listed', {
      returned: result.sessions.length,
      total: result.total,
      limit,
      offset
    })
    return res.json({
      data: result.sessions,
      total: result.total,
      limit,
      offset
    } satisfies ListAgentSessionsResponse)
  } catch (error: any) {
    logger.error('Error listing all sessions', { error })
    return res.status(500).json({
      error: {
        message: 'Failed to list sessions',
        type: 'internal_error',
        code: 'session_list_failed'
      }
    })
  }
}
