/**
 * EurekaFilesService —— 主进程侧 DeepSeek Files API 薄客户端。
 *
 * 桥已实现文件代理（`POST/GET /api/files`、`DELETE /api/files/:id`）：
 * 本服务只负责「读本地文件 → 组 multipart（`purpose` 在 `file` 之前）→ 打到桥 → 透传结果」。
 *
 * 关键约束：
 * - 桥端前置要求 `Content-Length` 且 multipart 字段顺序 `purpose` 先于 `file`；
 *   故此处手工构造 multipart（而非依赖 `FormData` 的隐式分块传输）。
 * - 桥地址复用 `portSpectrum.resolveBridgeBaseUrl()`；解析失败时退回
 *   `http://127.0.0.1:${EUREKA_BRIDGE_PORT || 8770}`。
 * - 不记录任何 API key（桥侧自持密钥，本客户端不接触）。
 *
 * 变更档：.trae/documents/20261129_模块0_g3a文件代理主进程客户端.md
 */
import fs from 'node:fs'
import path from 'node:path'

import { loggerService } from '@logger'
import { ipcMain } from 'electron'

import { resolveBridgeBaseUrl } from '../apiServer/portSpectrum'
import { eurekaLocalFetch } from './eurekaLocalFetch'

const logger = loggerService.withContext('EurekaFilesService')

const MIB = 1024 * 1024
const MAX_IMAGE_BYTES = 64 * MIB
const MAX_TEXT_BYTES = 32 * MIB
const MAX_DEFAULT_BYTES = 100 * MIB
const DEFAULT_UPLOAD_TIMEOUT_MS = 180_000
const DEFAULT_PROBE_TIMEOUT_MS = 2_000

/** 内部 IPC 通道（字面量常量，先例 f42 P1.9：不改 packages/shared/IpcChannel）。 */
export const EUREKA_FILES_CHANNELS = {
  upload: 'eureka-files-upload',
  list: 'eureka-files-list',
  delete: 'eureka-files-delete'
} as const

/** IPC 统一信封（与既有 IPC 风格一致）。 */
export interface EurekaFilesIpcEnvelope<T = unknown> {
  success: boolean
  data?: T
  error?: EurekaFilesError
}

const IMAGE_EXTS = new Set(['.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp', '.tif', '.tiff', '.svg', '.heic'])
const TEXT_EXTS = new Set([
  '.txt', '.md', '.markdown', '.json', '.jsonl', '.csv', '.tsv', '.log', '.xml', '.yaml', '.yml',
  '.html', '.htm', '.css', '.js', '.jsx', '.ts', '.tsx', '.py', '.java', '.c', '.cpp', '.h', '.hpp',
  '.go', '.rs', '.sh', '.ini', '.toml', '.conf', '.sql'
])

const MIME_BY_EXT: Record<string, string> = {
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.gif': 'image/gif',
  '.webp': 'image/webp',
  '.bmp': 'image/bmp',
  '.tif': 'image/tiff',
  '.tiff': 'image/tiff',
  '.svg': 'image/svg+xml',
  '.txt': 'text/plain',
  '.md': 'text/markdown',
  '.markdown': 'text/markdown',
  '.json': 'application/json',
  '.jsonl': 'application/x-ndjson',
  '.csv': 'text/csv',
  '.tsv': 'text/tab-separated-values',
  '.log': 'text/plain',
  '.xml': 'application/xml',
  '.yaml': 'application/yaml',
  '.yml': 'application/yaml',
  '.html': 'text/html',
  '.htm': 'text/html',
  '.css': 'text/css',
  '.js': 'text/javascript',
  '.pdf': 'application/pdf'
}

export type EurekaFilePurpose = 'user_data' | 'text_recognition' | 'rich_layout_recognition'

export interface EurekaFileObject {
  id: string
  filename: string
  bytes: number
  purpose: string
  created_at: number
}

export interface EurekaFilesError {
  code: string
  message: string
}

export interface EurekaFilesUploadOptions {
  filePath: string
  purpose?: EurekaFilePurpose
}

export interface EurekaFilesListQuery {
  after?: string
  limit?: number
  order?: 'asc' | 'desc'
  purpose?: string
}

export interface EurekaFilesUploadResult {
  ok: boolean
  status: number
  file?: EurekaFileObject
  error?: EurekaFilesError
}

export interface EurekaFilesEnvelope<T = unknown> {
  ok: boolean
  status: number
  data?: T
  error?: EurekaFilesError
}

/** best-effort 单附件删除结果（永不抛出；失败带 residual）。 */
export interface EurekaFileDeleteOutcome {
  fileId: string
  ok: boolean
  residual?: EurekaFilesError
}

export interface EurekaFileDeleteResidual {
  fileId: string
  error: EurekaFilesError
}

/** best-effort 批量删除附件结果。 */
export interface EurekaFilesBatchDeleteResult {
  deleted: string[]
  residual: EurekaFileDeleteResidual[]
}

/** 依赖注入（测试用；生产默认走真实 fs / 全局 fetch / portSpectrum 解析）。 */
export interface EurekaFilesServiceDeps {
  resolveBaseUrl?: () => string
  fetchImpl?: typeof fetch
  readFile?: (filePath: string) => Buffer
  statFile?: (filePath: string) => { isFile(): boolean; size: number }
  exists?: (filePath: string) => boolean
  uploadTimeoutMs?: number
  probeTimeoutMs?: number
}

function resolveBridgeBaseUrlSafe(deps: EurekaFilesServiceDeps): string {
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

function maxBytesFor(filePath: string): number {
  const ext = path.extname(filePath).toLowerCase()
  if (IMAGE_EXTS.has(ext)) return MAX_IMAGE_BYTES
  if (TEXT_EXTS.has(ext)) return MAX_TEXT_BYTES
  return MAX_DEFAULT_BYTES
}

function mimeFor(filePath: string): string {
  return MIME_BY_EXT[path.extname(filePath).toLowerCase()] ?? 'application/octet-stream'
}

function sanitizeFilename(name: string): string {
  return name.replace(/[\r\n"]/g, '_')
}

interface MultipartBody {
  boundary: string
  body: Buffer
}

/** 手工构造 multipart；`purpose` 字段严格置于 `file` 之前（桥端前置契约）。 */
function buildMultipartBody(filePath: string, purpose: EurekaFilePurpose, fileBytes: Buffer): MultipartBody {
  const boundary = `----eurekaFiles${Date.now().toString(16)}${Math.random().toString(16).slice(2, 10)}`
  const filename = sanitizeFilename(path.basename(filePath))
  const contentType = mimeFor(filePath)
  const head = Buffer.from(
    `--${boundary}\r\n` +
      'Content-Disposition: form-data; name="purpose"\r\n\r\n' +
      `${purpose}\r\n` +
      `--${boundary}\r\n` +
      `Content-Disposition: form-data; name="file"; filename="${filename}"\r\n` +
      `Content-Type: ${contentType}\r\n\r\n`,
    'utf8'
  )
  const tail = Buffer.from(`\r\n--${boundary}--\r\n`, 'utf8')
  return { boundary, body: Buffer.concat([head, fileBytes, tail]) }
}

function parseJson(text: string): unknown {
  if (!text) return null
  try {
    return JSON.parse(text)
  } catch {
    return null
  }
}

function pickError(body: unknown, status: number, fallbackMessage: string): EurekaFilesError {
  const errObj = (body as { error?: { code?: unknown; message?: unknown } } | null)?.error
  const bodyCode = typeof errObj?.code === 'string' ? errObj.code : undefined
  const bodyMsg = typeof errObj?.message === 'string' ? errObj.message : undefined
  if (bodyCode) return { code: bodyCode, message: bodyMsg ?? fallbackMessage }
  if (status === 503) return { code: 'files_provider_unavailable', message: bodyMsg ?? '文件服务不可用' }
  if (status === 413) return { code: 'files_file_too_large', message: bodyMsg ?? '文件超出大小上限' }
  return {
    code: status >= 500 ? 'files_upstream_error' : 'files_request_failed',
    message: bodyMsg ?? fallbackMessage
  }
}

function isAbortError(error: unknown): boolean {
  return (
    error instanceof Error &&
    (error.name === 'AbortError' || (error as { code?: string }).code === 'ABORT_ERR')
  )
}

export class EurekaFilesService {
  private readonly deps: EurekaFilesServiceDeps

  constructor(deps: EurekaFilesServiceDeps = {}) {
    this.deps = deps
  }

  private get fetchImpl(): typeof fetch {
    return this.deps.fetchImpl ?? eurekaLocalFetch
  }

  private get baseUrl(): string {
    return resolveBridgeBaseUrlSafe(this.deps)
  }

  async uploadFile(opts: EurekaFilesUploadOptions): Promise<EurekaFilesUploadResult> {
    const filePath = opts?.filePath
    if (!filePath || typeof filePath !== 'string') {
      return { ok: false, status: 0, error: { code: 'files_bad_request', message: '缺少文件路径' } }
    }
    const exists = (this.deps.exists ?? fs.existsSync)(filePath)
    if (!exists) {
      return { ok: false, status: 0, error: { code: 'files_file_not_found', message: `文件不存在：${filePath}` } }
    }
    const stat = (this.deps.statFile ?? fs.statSync)(filePath)
    if (!stat.isFile()) {
      return { ok: false, status: 0, error: { code: 'files_not_a_file', message: `不是普通文件：${filePath}` } }
    }
    const limit = maxBytesFor(filePath)
    if (stat.size > limit) {
      logger.warn('上传前本地大小校验拒绝', { filePath, size: stat.size, limit })
      return {
        ok: false,
        status: 413,
        error: { code: 'files_file_too_large', message: `文件 ${stat.size} 字节超过上限 ${limit} 字节` }
      }
    }

    const fileBytes = (this.deps.readFile ?? fs.readFileSync)(filePath)
    const purpose: EurekaFilePurpose = opts.purpose ?? 'user_data'
    const { boundary, body } = buildMultipartBody(filePath, purpose, fileBytes)

    const timeoutMs = this.deps.uploadTimeoutMs ?? DEFAULT_UPLOAD_TIMEOUT_MS
    const controller = new AbortController()
    const timer = setTimeout(() => controller.abort(), timeoutMs)
    try {
      const res = await this.fetchImpl(`${this.baseUrl}/api/files`, {
        method: 'POST',
        headers: {
          'Content-Type': `multipart/form-data; boundary=${boundary}`,
          'Content-Length': String(body.length)
        },
        body: body as unknown as RequestInit['body'],
        signal: controller.signal
      })
      const text = await res.text()
      const json = parseJson(text)
      if (res.ok) {
        const file = (json as EurekaFileObject | null) ?? undefined
        return { ok: true, status: res.status, file }
      }
      return { ok: false, status: res.status, error: pickError(json, res.status, '上传失败') }
    } catch (error) {
      if (isAbortError(error)) {
        logger.warn('上传超时', { filePath, timeoutMs })
        return { ok: false, status: 504, error: { code: 'files_timeout', message: `上传超时（${timeoutMs}ms）` } }
      }
      logger.warn('上传网络异常', { filePath, error: error instanceof Error ? error.message : String(error) })
      return {
        ok: false,
        status: 0,
        error: { code: 'files_upstream_unreachable', message: error instanceof Error ? error.message : String(error) }
      }
    } finally {
      clearTimeout(timer)
    }
  }

  async listFiles(query: EurekaFilesListQuery = {}): Promise<EurekaFilesEnvelope> {
    const params = new URLSearchParams()
    if (query.after) params.set('after', query.after)
    if (typeof query.limit === 'number') params.set('limit', String(query.limit))
    if (query.order) params.set('order', query.order)
    if (query.purpose) params.set('purpose', query.purpose)
    const suffix = params.toString() ? `?${params.toString()}` : ''
    return this.requestJson('GET', `${this.baseUrl}/api/files${suffix}`)
  }

  async deleteFile(fileId: string): Promise<EurekaFilesEnvelope> {
    if (!fileId || typeof fileId !== 'string') {
      return { ok: false, status: 0, error: { code: 'files_bad_request', message: '缺少文件 id' } }
    }
    return this.requestJson('DELETE', `${this.baseUrl}/api/files/${encodeURIComponent(fileId)}`)
  }

  /**
   * best-effort 删除单个附件：**永不抛出**，失败以 residual 形式返回（供会话物理硬删链路调用）。
   * 删除失败不得阻断真相 purge（spec.md §三-F / §三-H）。
   */
  async deleteFileBestEffort(fileId: string): Promise<EurekaFileDeleteOutcome> {
    try {
      const result = await this.deleteFile(fileId)
      if (result.ok) return { fileId, ok: true }
      return {
        fileId,
        ok: false,
        residual: result.error ?? { code: 'files_delete_failed', message: '附件删除失败' }
      }
    } catch (error) {
      return {
        fileId,
        ok: false,
        residual: {
          code: 'files_upstream_unreachable',
          message: error instanceof Error ? error.message : String(error)
        }
      }
    }
  }

  /**
   * best-effort 批量删除附件：逐条删，收集成功与 residual；**永不抛出、不中断**。
   */
  async deleteFilesBestEffort(fileIds: string[]): Promise<EurekaFilesBatchDeleteResult> {
    const deleted: string[] = []
    const residual: EurekaFileDeleteResidual[] = []
    for (const fileId of fileIds) {
      const outcome = await this.deleteFileBestEffort(fileId)
      if (outcome.ok) {
        deleted.push(fileId)
      } else if (outcome.residual) {
        residual.push({ fileId, error: outcome.residual })
      }
    }
    return { deleted, residual }
  }

  /** 注册内部 IPC（风格照 eurekaTuiLauncher.registerIpcHandlers；失败不静默）。 */
  registerIpcHandlers(): void {
    ipcMain.handle(
      EUREKA_FILES_CHANNELS.upload,
      async (_e, req?: EurekaFilesUploadOptions): Promise<EurekaFilesIpcEnvelope<EurekaFileObject>> => {
        const result = await this.uploadFile({ filePath: req?.filePath ?? '', purpose: req?.purpose })
        return result.ok
          ? { success: true, data: result.file }
          : { success: false, error: result.error }
      }
    )
    ipcMain.handle(
      EUREKA_FILES_CHANNELS.list,
      async (_e, query?: EurekaFilesListQuery): Promise<EurekaFilesIpcEnvelope> => {
        const result = await this.listFiles(query ?? {})
        return result.ok ? { success: true, data: result.data } : { success: false, error: result.error }
      }
    )
    ipcMain.handle(
      EUREKA_FILES_CHANNELS.delete,
      async (_e, req?: { fileId?: string }): Promise<EurekaFilesIpcEnvelope> => {
        const result = await this.deleteFile(req?.fileId ?? '')
        return result.ok ? { success: true, data: result.data } : { success: false, error: result.error }
      }
    )
  }

  /** 桥可达性探测（GET /healthz）；不抛错。 */
  async isAvailable(): Promise<boolean> {
    const controller = new AbortController()
    const timeoutMs = this.deps.probeTimeoutMs ?? DEFAULT_PROBE_TIMEOUT_MS
    const timer = setTimeout(() => controller.abort(), timeoutMs)
    try {
      const res = await this.fetchImpl(`${this.baseUrl}/healthz`, { method: 'GET', signal: controller.signal })
      return res.ok
    } catch {
      return false
    } finally {
      clearTimeout(timer)
    }
  }

  private async requestJson(method: string, url: string): Promise<EurekaFilesEnvelope> {
    try {
      const res = await this.fetchImpl(url, { method })
      const text = await res.text()
      const json = parseJson(text)
      if (res.ok) {
        return { ok: true, status: res.status, data: json ?? undefined }
      }
      return { ok: false, status: res.status, error: pickError(json, res.status, `${method} 请求失败`) }
    } catch (error) {
      if (isAbortError(error)) {
        return { ok: false, status: 504, error: { code: 'files_timeout', message: `${method} 请求超时` } }
      }
      logger.warn('文件请求网络异常', { method, url, error: error instanceof Error ? error.message : String(error) })
      return {
        ok: false,
        status: 0,
        error: { code: 'files_upstream_unreachable', message: error instanceof Error ? error.message : String(error) }
      }
    }
  }
}

export const eurekaFilesService = new EurekaFilesService()
