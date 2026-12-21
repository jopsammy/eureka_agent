// F34-E 主进程动作桥（C-2-B，2026-10-21）
// 变更档：.trae/documents/20261021_模块0_F34E主进程动作桥.md
//
// 定位：外部 Python guard 的终止 / 上级留言动作优先走 Cherry 主进程既有动作链
// （terminateClusterNode / sendClusterParentMessage），而不是直连核 / 桥。
// 本文件只做「loopback + token + body schema + 调用既有函数」的薄适配；不复制停止链，
// 不绕过 §5.5 gate（gate 保留在既有函数内部）。

import { randomBytes, timingSafeEqual } from 'node:crypto'
import { promises as fsp } from 'node:fs'
import { createServer, type IncomingMessage, type Server, type ServerResponse } from 'node:http'
import path from 'node:path'

import { loggerService } from '@logger'
import { getProjectRoot } from '@main/apiServer/portSpectrum'

import type {
  ClusterParentMessageResult,
  ClusterTerminateOptions,
  ClusterTerminateResult
} from './EurekaAgentService'

const logger = loggerService.withContext('F34EMainActionServer')

export const F34E_MAIN_ACTION_SIDECAR_SCHEMA_VERSION = '1.0.0'
export const F34E_MAIN_ACTION_SIDECAR_KIND = 'f34e_main_action'
const MAX_BODY_BYTES = 1024 * 1024
const TERMINATE_NOTE_MAX_LENGTH = 120

export type F34ETerminateScope = 'node' | 'subtree'

/** f34 T3-4：终止驱动源闭集（`guard` ⇒ record 归因 guard/failed/arbitrated）。 */
export type F34ETerminateDriver = 'human' | 'guard'
const F34E_TERMINATE_DRIVERS: readonly F34ETerminateDriver[] = ['human', 'guard']

/** M13 G-D4：reasonCode = 4 字面量 + null（`null` 由调用方显式表达）。 */
export type F34ETerminalReasonCode =
  | 'direction_drift'
  | 'insufficient_evidence'
  | 'human_withdrawal'
  | 'human_note'

const F34E_TERMINAL_REASON_CODES: readonly F34ETerminalReasonCode[] = [
  'direction_drift',
  'insufficient_evidence',
  'human_withdrawal',
  'human_note'
]

export type F34EArbitrationStatus = 'suspected' | 'arbitrating' | 'terminated'

export interface F34EMainActionArbitrationRequest {
  sessionId: string
  rootSessionId: string
  status: F34EArbitrationStatus
  revision: number
  atMs: number
  parentSessionId?: string | null
  silenceMs?: number
  lastActivityAt?: string
  termination?: unknown
  [key: string]: unknown
}

export interface F34EMainActionTerminateRequest {
  sessionId: string
  scope: F34ETerminateScope
  actorSessionId?: string
  /** M13 1.1.0 可选：跨层幂等键。 */
  idempotencyKey?: string
  /** M13 1.1.0 可选：人类终止留言（≤120），与终止同帧，不拆第二步父消息。 */
  note?: string | null
  /** M13 1.1.0 可选：结构化标签（同 record）。 */
  tags?: string[]
  /** M13 G-D4：4 字面量 + null。 */
  reasonCode?: F34ETerminalReasonCode | null
  /** f34 T3-4：驱动源（缺省 = human，保持既有归因）。 */
  driver?: F34ETerminateDriver
}

export interface F34EMainActionParentMessageRequest {
  parentSessionId: string
  text: string
  actorSessionId?: string
}

export interface F34EMainActionHandlers {
  terminate: (request: F34EMainActionTerminateRequest) => Promise<ClusterTerminateResult>
  sendParentMessage: (request: F34EMainActionParentMessageRequest) => Promise<ClusterParentMessageResult>
  arbitrate: (request: F34EMainActionArbitrationRequest) => Promise<void> | void
}

export interface F34EMainActionServerOptions {
  /** 测试可注入 handler；缺省 = 动态 import 既有 EurekaAgentService 函数。 */
  handlers?: Partial<F34EMainActionHandlers>
  /** sidecar 路径；`null` = 不写 sidecar（测试用）；缺省 = 工程默认路径。 */
  sidecarPath?: string | null
  /** 测试可固定 token；缺省 = 随机 32 字节。 */
  token?: string
}

export interface F34EMainActionServerInfo {
  baseUrl: string
  token: string
  port: number
  sidecarPath: string | null
}

class F34EMainActionHttpError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    message: string
  ) {
    super(message)
  }
}

function sendJson(response: ServerResponse, status: number, payload: unknown): void {
  const body = JSON.stringify(payload)
  response.statusCode = status
  response.setHeader('Content-Type', 'application/json; charset=utf-8')
  response.setHeader('Cache-Control', 'no-store')
  response.setHeader('Content-Length', Buffer.byteLength(body))
  response.end(body)
}

async function readJsonBody(request: IncomingMessage): Promise<unknown> {
  const chunks: Buffer[] = []
  let total = 0
  for await (const chunk of request) {
    const buffer = Buffer.isBuffer(chunk) ? chunk : Buffer.from(chunk)
    total += buffer.length
    if (total > MAX_BODY_BYTES) {
      throw new F34EMainActionHttpError(413, 'body_too_large', `request body exceeds ${MAX_BODY_BYTES} bytes`)
    }
    chunks.push(buffer)
  }
  if (total === 0) return null
  try {
    return JSON.parse(Buffer.concat(chunks).toString('utf8'))
  } catch {
    throw new F34EMainActionHttpError(400, 'invalid_json', 'request body is not valid JSON')
  }
}

function requireBodyObject(body: unknown): Record<string, unknown> {
  if (typeof body !== 'object' || body === null || Array.isArray(body)) {
    throw new F34EMainActionHttpError(400, 'invalid_body', 'request body must be a JSON object')
  }
  return body as Record<string, unknown>
}

function requireNonEmptyString(body: Record<string, unknown>, key: string): string {
  const value = body[key]
  if (typeof value !== 'string' || value.trim() === '') {
    throw new F34EMainActionHttpError(400, 'invalid_body', `${key} must be a non-empty string`)
  }
  return value
}

function optionalString(body: Record<string, unknown>, key: string): string | undefined {
  const value = body[key]
  if (value === undefined || value === null) return undefined
  if (typeof value !== 'string') {
    throw new F34EMainActionHttpError(400, 'invalid_body', `${key} must be a string when present`)
  }
  return value
}

/** M13 1.1.0：`idempotencyKey` 可选，但出现时必须非空（schema minLength:1）。 */
function optionalNonEmptyString(body: Record<string, unknown>, key: string): string | undefined {
  const value = optionalString(body, key)
  if (value === undefined) return undefined
  if (value.trim() === '') {
    throw new F34EMainActionHttpError(400, 'invalid_body', `${key} must be a non-empty string when present`)
  }
  return value
}

/** M13 1.1.0：`note` 可选、可为 null、≤120。 */
function optionalTerminateNote(body: Record<string, unknown>, key: string): string | null | undefined {
  const value = body[key]
  if (value === undefined) return undefined
  if (value === null) return null
  if (typeof value !== 'string') {
    throw new F34EMainActionHttpError(400, 'invalid_body', `${key} must be a string or null when present`)
  }
  if (value.length > TERMINATE_NOTE_MAX_LENGTH) {
    throw new F34EMainActionHttpError(
      400,
      'invalid_body',
      `${key} must be at most ${TERMINATE_NOTE_MAX_LENGTH} characters`
    )
  }
  return value
}

/** M13 1.1.0：`tags` 可选、string[]（非空项、去重）。 */
function optionalStringArray(body: Record<string, unknown>, key: string): string[] | undefined {
  const value = body[key]
  if (value === undefined) return undefined
  if (!Array.isArray(value)) {
    throw new F34EMainActionHttpError(400, 'invalid_body', `${key} must be an array of strings when present`)
  }
  const tags: string[] = []
  for (const item of value) {
    if (typeof item !== 'string' || item.trim() === '') {
      throw new F34EMainActionHttpError(400, 'invalid_body', `${key} items must be non-empty strings`)
    }
    tags.push(item)
  }
  if (new Set(tags).size !== tags.length) {
    throw new F34EMainActionHttpError(400, 'invalid_body', `${key} items must be unique`)
  }
  return tags
}

/** M13 G-D4：`reasonCode` 可选、4 字面量 + null。 */
function optionalTerminalReasonCode(
  body: Record<string, unknown>,
  key: string
): F34ETerminalReasonCode | null | undefined {
  const value = body[key]
  if (value === undefined) return undefined
  if (value === null) return null
  if (typeof value !== 'string' || !F34E_TERMINAL_REASON_CODES.includes(value as F34ETerminalReasonCode)) {
    throw new F34EMainActionHttpError(
      400,
      'invalid_body',
      `${key} must be one of ${F34E_TERMINAL_REASON_CODES.join(', ')} or null`
    )
  }
  return value as F34ETerminalReasonCode
}

/** f34 T3-4：`driver` 可选、闭集 human|guard（缺省 = human）。 */
function optionalTerminateDriver(
  body: Record<string, unknown>,
  key: string
): F34ETerminateDriver | undefined {
  const value = body[key]
  if (value === undefined) return undefined
  if (typeof value !== 'string' || !F34E_TERMINATE_DRIVERS.includes(value as F34ETerminateDriver)) {
    throw new F34EMainActionHttpError(400, 'invalid_body', `${key} must be one of ${F34E_TERMINATE_DRIVERS.join(', ')}`)
  }
  return value as F34ETerminateDriver
}

function parseTerminateRequest(body: unknown): F34EMainActionTerminateRequest {
  const record = requireBodyObject(body)
  const sessionId = requireNonEmptyString(record, 'sessionId')
  const scope = record.scope
  if (scope !== 'node' && scope !== 'subtree') {
    throw new F34EMainActionHttpError(400, 'invalid_body', 'scope must be node or subtree')
  }
  const parsed: F34EMainActionTerminateRequest = {
    sessionId,
    scope,
    actorSessionId: optionalString(record, 'actorSessionId')
  }
  // M13 1.1.0 可选字段：仅出现时展开（旧 3 字段载荷保持 3 键，向后兼容）。
  const idempotencyKey = optionalNonEmptyString(record, 'idempotencyKey')
  const note = optionalTerminateNote(record, 'note')
  const tags = optionalStringArray(record, 'tags')
  const reasonCode = optionalTerminalReasonCode(record, 'reasonCode')
  const driver = optionalTerminateDriver(record, 'driver')
  if (idempotencyKey !== undefined) parsed.idempotencyKey = idempotencyKey
  if (note !== undefined) parsed.note = note
  if (tags !== undefined) parsed.tags = tags
  if (reasonCode !== undefined) parsed.reasonCode = reasonCode
  if (driver !== undefined) parsed.driver = driver
  return parsed
}

function parseParentMessageRequest(body: unknown): F34EMainActionParentMessageRequest {
  const record = requireBodyObject(body)
  const parentSessionId = requireNonEmptyString(record, 'parentSessionId')
  const text = record.text
  if (typeof text !== 'string') {
    throw new F34EMainActionHttpError(400, 'invalid_body', 'text must be a string')
  }
  return {
    parentSessionId,
    text,
    actorSessionId: optionalString(record, 'actorSessionId')
  }
}

function requireFiniteNumber(body: Record<string, unknown>, key: string): number {
  const value = body[key]
  if (typeof value !== 'number' || !Number.isFinite(value)) {
    throw new F34EMainActionHttpError(400, 'invalid_body', `${key} must be a finite number`)
  }
  return value
}

function optionalFiniteNumber(body: Record<string, unknown>, key: string): number | undefined {
  const value = body[key]
  if (value === undefined || value === null) return undefined
  if (typeof value !== 'number' || !Number.isFinite(value)) {
    throw new F34EMainActionHttpError(400, 'invalid_body', `${key} must be a finite number when present`)
  }
  return value
}

function optionalNullableNonEmptyString(body: Record<string, unknown>, key: string): string | null | undefined {
  const value = body[key]
  if (value === undefined) return undefined
  if (value === null) return null
  if (typeof value !== 'string' || value.trim() === '') {
    throw new F34EMainActionHttpError(400, 'invalid_body', `${key} must be a non-empty string or null`)
  }
  return value
}

function parseArbitrationRequest(body: unknown): F34EMainActionArbitrationRequest {
  const record = requireBodyObject(body)
  const sessionId = requireNonEmptyString(record, 'sessionId')
  const rootSessionId = requireNonEmptyString(record, 'rootSessionId')
  const status = record.status
  if (status !== 'suspected' && status !== 'arbitrating' && status !== 'terminated') {
    throw new F34EMainActionHttpError(400, 'invalid_body', 'status must be suspected, arbitrating or terminated')
  }
  const revision = requireFiniteNumber(record, 'revision')
  if (!Number.isInteger(revision) || revision < 0) {
    throw new F34EMainActionHttpError(400, 'invalid_body', 'revision must be a non-negative integer')
  }
  const atMs = requireFiniteNumber(record, 'atMs')
  const parentSessionId = optionalNullableNonEmptyString(record, 'parentSessionId')
  const silenceMs = optionalFiniteNumber(record, 'silenceMs')
  const lastActivityAt = optionalString(record, 'lastActivityAt')

  const parsed: F34EMainActionArbitrationRequest = {
    ...record,
    sessionId,
    rootSessionId,
    status,
    revision,
    atMs
  }
  if (parentSessionId !== undefined) parsed.parentSessionId = parentSessionId
  if (silenceMs !== undefined) parsed.silenceMs = silenceMs
  if (lastActivityAt !== undefined) parsed.lastActivityAt = lastActivityAt
  return parsed
}

function tokenMatches(header: string | undefined, token: string): boolean {
  if (typeof header !== 'string') return false
  const prefix = 'Bearer '
  if (!header.startsWith(prefix)) return false
  const provided = Buffer.from(header.slice(prefix.length), 'utf8')
  const expected = Buffer.from(token, 'utf8')
  return provided.length === expected.length && timingSafeEqual(provided, expected)
}

function mapHandlerError(error: unknown): { status: number; code: string; message: string } {
  const message = error instanceof Error ? error.message : String(error)
  if (error && typeof error === 'object' && 'code' in error) {
    const code = String((error as { code?: unknown }).code ?? '')
    if (code === 'FORBIDDEN') return { status: 403, code: 'forbidden', message }
    if (code === 'MISSING_ACTOR') return { status: 403, code: 'missing_actor', message }
  }
  return { status: 500, code: 'handler_error', message }
}

const defaultHandlers: F34EMainActionHandlers = {
  terminate: async (request) => {
    const { terminateClusterNode } = await import('./EurekaAgentService')
    // M13 CORE-C2：note/tags/reasonCode/idempotencyKey 与终止同帧（第 4 实参对象），
    // 不拆第二步 sendParentMessage。旧 3 字段请求 ⇒ 空 options，行为不变。
    const options: ClusterTerminateOptions = {}
    if (request.idempotencyKey !== undefined) options.idempotencyKey = request.idempotencyKey
    if (request.note !== undefined) options.note = request.note
    if (request.tags !== undefined) options.tags = request.tags
    if (request.reasonCode !== undefined) options.reasonCode = request.reasonCode
    // f34 T3-4：驱动源透传（缺省不写键，旧载荷行为不变）。
    if (request.driver !== undefined) options.driver = request.driver
    return terminateClusterNode(request.sessionId, request.scope, request.actorSessionId, options)
  },
  sendParentMessage: async (request) => {
    const { sendClusterParentMessage } = await import('./EurekaAgentService')
    return sendClusterParentMessage(request.parentSessionId, request.text, request.actorSessionId)
  },
  arbitrate: async (request) => {
    const { broadcastArbitrationEvent } = await import('./channels/sessionStreamIpc')
    broadcastArbitrationEvent(request)
  }
}

export function resolveDefaultF34EMainActionSidecarPath(): string {
  const fromEnv = (process.env.EUREKA_F34_ACTION_PATH ?? '').trim()
  if (fromEnv !== '') return fromEnv
  return path.join(getProjectRoot(), 'modules', '模块0_核适配层', 'data', 'logs', 'f34e_main_action.json')
}

async function writeSidecar(sidecarPath: string, payload: Record<string, unknown>): Promise<void> {
  await fsp.mkdir(path.dirname(sidecarPath), { recursive: true })
  await fsp.writeFile(sidecarPath, JSON.stringify(payload, null, 2), 'utf8')
}

async function removeOwnSidecar(sidecarPath: string, token: string): Promise<void> {
  try {
    const raw = await fsp.readFile(sidecarPath, 'utf8')
    const parsed = JSON.parse(raw) as { token?: unknown }
    if (parsed?.token === token) {
      await fsp.unlink(sidecarPath)
    }
  } catch {
    // sidecar 已缺失 / 不可解析：无需清理，也不影响关闭。
  }
}

export class F34EMainActionServer {
  private readonly token: string
  private readonly sidecarPath: string | null
  private readonly handlers: F34EMainActionHandlers
  private server: Server | null = null
  private started: Promise<F34EMainActionServerInfo> | null = null
  private lastInfo: F34EMainActionServerInfo | null = null

  constructor(options: F34EMainActionServerOptions = {}) {
    this.token = options.token ?? randomBytes(32).toString('hex')
    this.sidecarPath =
      options.sidecarPath === undefined ? resolveDefaultF34EMainActionSidecarPath() : options.sidecarPath
    this.handlers = {
      terminate: options.handlers?.terminate ?? defaultHandlers.terminate,
      sendParentMessage: options.handlers?.sendParentMessage ?? defaultHandlers.sendParentMessage,
      arbitrate: options.handlers?.arbitrate ?? defaultHandlers.arbitrate
    }
  }

  async start(): Promise<F34EMainActionServerInfo> {
    if (this.started) return this.started
    this.started = this.startInternal()
    try {
      return await this.started
    } catch (error) {
      this.started = null
      throw error
    }
  }

  async stop(): Promise<void> {
    const server = this.server
    this.server = null
    this.started = null
    this.lastInfo = null
    if (server) {
      await new Promise<void>((resolve) => {
        server.close(() => resolve())
      })
    }
    if (this.sidecarPath) {
      await removeOwnSidecar(this.sidecarPath, this.token)
    }
  }

  getInfo(): F34EMainActionServerInfo | null {
    return this.lastInfo
  }

  private async startInternal(): Promise<F34EMainActionServerInfo> {
    const server = createServer((request, response) => {
      void this.handle(request, response)
    })
    this.server = server
    await new Promise<void>((resolve, reject) => {
      const onError = (error: Error) => {
        server.off('listening', onListening)
        reject(error)
      }
      const onListening = () => {
        server.off('error', onError)
        resolve()
      }
      server.once('error', onError)
      server.once('listening', onListening)
      server.listen(0, '127.0.0.1')
    })
    const address = server.address()
    if (!address || typeof address === 'string') {
      server.close()
      this.server = null
      throw new Error('F34-E main action server did not report a TCP address')
    }
    const info: F34EMainActionServerInfo = {
      baseUrl: `http://127.0.0.1:${address.port}`,
      token: this.token,
      port: address.port,
      sidecarPath: this.sidecarPath
    }
    this.lastInfo = info
    if (this.sidecarPath) {
      const payload = {
        schemaVersion: F34E_MAIN_ACTION_SIDECAR_SCHEMA_VERSION,
        kind: F34E_MAIN_ACTION_SIDECAR_KIND,
        baseUrl: info.baseUrl,
        token: info.token,
        pid: process.pid,
        startedAt: new Date().toISOString(),
        startedAtMs: Date.now()
      }
      try {
        await writeSidecar(this.sidecarPath, payload)
      } catch (error) {
        logger.warn('F34-E main action sidecar write failed', {
          sidecarPath: this.sidecarPath,
          error: error instanceof Error ? error.message : String(error)
        })
      }
    }
    logger.info('F34-E main action server listening', {
      baseUrl: info.baseUrl,
      pid: process.pid,
      sidecarPath: this.sidecarPath
    })
    return info
  }

  private async handle(request: IncomingMessage, response: ServerResponse): Promise<void> {
    try {
      if (!tokenMatches(request.headers.authorization, this.token)) {
        sendJson(response, 401, { ok: false, error: { code: 'unauthorized', message: 'invalid main action token' } })
        return
      }
      if (request.method !== 'POST') {
        response.setHeader('Allow', 'POST')
        sendJson(response, 405, { ok: false, error: { code: 'method_not_allowed', message: 'POST required' } })
        return
      }
      const pathname = new URL(request.url ?? '/', 'http://127.0.0.1').pathname
      if (pathname === '/terminate') {
        const body = await readJsonBody(request)
        const terminateRequest = parseTerminateRequest(body)
        const result = await this.handlers.terminate(terminateRequest)
        sendJson(response, 200, { ok: true, result })
        return
      }
      if (pathname === '/parent-message') {
        const body = await readJsonBody(request)
        const parentMessageRequest = parseParentMessageRequest(body)
        const result = await this.handlers.sendParentMessage(parentMessageRequest)
        sendJson(response, 200, { ok: true, result })
        return
      }
      if (pathname === '/arbitration') {
        const body = await readJsonBody(request)
        const arbitrationRequest = parseArbitrationRequest(body)
        await this.handlers.arbitrate(arbitrationRequest)
        sendJson(response, 200, { ok: true })
        return
      }
      sendJson(response, 404, { ok: false, error: { code: 'not_found', message: `unknown path ${pathname}` } })
    } catch (error) {
      if (error instanceof F34EMainActionHttpError) {
        sendJson(response, error.status, {
          ok: false,
          error: { code: error.code, message: error.message }
        })
        return
      }
      const mapped = mapHandlerError(error)
      logger.warn('F34-E main action handler error', {
        path: request.url,
        code: mapped.code,
        error: mapped.message
      })
      sendJson(response, mapped.status, {
        ok: false,
        error: { code: mapped.code, message: mapped.message }
      })
    }
  }
}

let singleton: F34EMainActionServer | null = null

export async function startF34EMainActionServer(
  options: F34EMainActionServerOptions = {}
): Promise<F34EMainActionServerInfo> {
  if (!singleton) {
    singleton = new F34EMainActionServer(options)
  }
  return singleton.start()
}

export async function stopF34EMainActionServer(): Promise<void> {
  const current = singleton
  singleton = null
  if (current) {
    await current.stop()
  }
}
