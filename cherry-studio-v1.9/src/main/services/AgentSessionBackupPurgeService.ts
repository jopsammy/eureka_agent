/**
 * AgentSessionBackupPurgeService —— 会话物理硬删的「备份归档清理」叶（B1）。
 *
 * 语义（对齐 spec.md §三-H / tasks.md §四）：
 * - 备份归档是整份 zip（内含 `Data/agents.db` 整库）；凡是命中「该会话 id 或 agent_session_id」的
 *   备份，**整份删除**（人类 2026-12-14 裁决：接受波及其他会话的备份）。
 * - 命中判定：读出 zip 内 `Data/agents.db` 到临时目录 → 用 `@libsql/client` **只读**查询
 *   `sessions` 是否含目标 id / agent_session_id（deps 的 sessionIds/agentSessionIds 与两个标量参数
 *   合并去重为并集，支持父+子级联多 id 命中同一备份）。
 * - 多值查询用参数化 `id IN (...) OR agent_session_id IN (...)`；旧库缺 `agent_session_id` 列时
 *   自动降级为仅按 `id IN (...)`（不因缺列误判/抛断）。
 * - 解压前检查 zip 条目未压缩大小（上限 1GB），超限记 residual（`entry_too_large`）且**不 getData()**，
 *   避免同步解压越界 deadline。
 * - DB 连接默认只读（`PRAGMA query_only=ON`，等价 libsql readOnly；本版本 libsql 不支持 `?mode=ro`）；
 *   只读不可用时退回可读并登记 residual，避免静默写入（仅作用于临时副本）。
 * - WebDAV / S3：列远端备份 → 下载到临时 → 同一命中检查 → 命中 → deleteFile 删远端整份。
 * - 失败一律登记 residual（backend/path/error），**不抛出中断整批**；临时目录/文件 finally 清理。
 * - 内建 deadline：单批 ≤120s，超时停手并以 residual（error='deadline_exceeded'）上报，不无界。
 * - 疑似敏感信息（WebDAV/S3 凭据）**绝不写日志**，日志只带 backend/path/error。
 *
 * 冻结接口（W↔B）：
 *   purgeBackupsForSession(sessionId, agentSessionId, deps?) -> { deleted, failed }
 *   deps.sessionIds / deps.agentSessionIds 与标量参数合并为并集。
 *
 * 变更档：.trae/documents/20261214_模块0_会话删除桥接线.md
 */
import { createClient } from '@libsql/client'
import { loggerService } from '@logger'
import type { S3Config, WebDavConfig } from '@types'
import AdmZip from 'adm-zip'
import { app } from 'electron'
import fsPromises from 'node:fs/promises'
import os from 'node:os'
import path from 'node:path'

const logger = loggerService.withContext('AgentSessionBackupPurgeService')

const DEFAULT_DEADLINE_MS = 120_000

/** D6：单条 zip 条目未压缩大小上限（1 GiB）。超限不解压，记 residual。 */
export const MAX_BACKUP_ENTRY_BYTES = 1024 * 1024 * 1024

export type BackupPurgeBackend = 'local' | 'webdav' | 's3'

export interface BackupPurgeFailure {
  backend: BackupPurgeBackend
  path: string
  error: string
}

export interface BackupPurgeResult {
  deleted: number
  failed: BackupPurgeFailure[]
}

interface PurgeSessionIds {
  sessionIds: string[]
  agentSessionIds: string[]
}

// ==================== 可注入的底层能力（默认真实实现；测试可替换） ====================

export interface PurgeDirentLike {
  name: string
  isFile(): boolean
  isDirectory(): boolean
}

export interface PurgeFsLike {
  readdir(dir: string, options: { withFileTypes: true }): Promise<PurgeDirentLike[]>
  writeFile(file: string, data: Buffer): Promise<void>
  rm(target: string, options?: { recursive?: boolean; force?: boolean }): Promise<void>
}

export interface PurgePathLike {
  join(...segments: string[]): string
  basename(p: string): string
  extname(p: string): string
  dirname(p: string): string
}

export interface PurgeZipEntryLike {
  entryName: string
  /** adm-zip 条目头，含未压缩大小 `size`（D6 上限判定用）。 */
  header?: { size?: number }
  getData(): Buffer
}

export interface PurgeZipLike {
  getEntries(): PurgeZipEntryLike[]
}

export interface PurgeDbResultLike {
  rows: unknown[]
}

export interface PurgeDbClientLike {
  execute(query: { sql: string; args?: unknown[] }): Promise<PurgeDbResultLike>
  close(): void
}

export interface PurgeWebdavOps {
  list(config: WebDavConfig): Promise<string[]>
  download(config: WebDavConfig, fileName: string, destPath: string): Promise<void>
  delete(config: WebDavConfig, fileName: string): Promise<void>
}

export interface PurgeS3Ops {
  list(config: S3Config): Promise<string[]>
  download(config: S3Config, key: string, destPath: string): Promise<void>
  delete(config: S3Config, key: string): Promise<void>
}

export interface AgentSessionBackupPurgeDeps {
  fs?: PurgeFsLike
  pathApi?: PurgePathLike
  /** 创建临时目录（默认 os.tmpdir() + mkdtemp）。 */
  makeTempDir?: () => Promise<string>
  /** 打开 zip（默认 new AdmZip(path)）。 */
  openZip?: (zipPath: string) => PurgeZipLike
  /** 打开解出的 agents.db（默认 @libsql/client file: URL 客户端；服务内再设 query_only 只读）。 */
  openDb?: (dbPath: string) => PurgeDbClientLike
  /** 本地备份目录（数组或工厂；默认 BackupManager 的 temp/cherry-studio/backup）。 */
  localBackupDirs?: string[] | (() => Promise<string[]> | string[])
  /** WebDAV/S3 配置来源（数组或工厂；缺省为空：默认零参调用不触远端，需调用方注入）。 */
  webdavConfigs?: WebDavConfig[] | (() => Promise<WebDavConfig[]> | WebDavConfig[])
  s3Configs?: S3Config[] | (() => Promise<S3Config[]> | S3Config[])
  webdavOps?: PurgeWebdavOps
  s3Ops?: PurgeS3Ops
  /** D4b：额外本地 session id 集合（与 purge 的 sessionId 标量合并为并集）。 */
  sessionIds?: string[]
  /** D4b：额外核 agent_session_id 集合（与 purge 的 agentSessionId 标量合并为并集）。 */
  agentSessionIds?: string[]
  /** D6：单条 zip 条目未压缩大小上限（默认 1GiB）。 */
  maxEntryBytes?: number
  now?: () => number
  deadlineMs?: number
  log?: {
    info(message: string, meta?: unknown): void
    warn(message: string, meta?: unknown): void
    error(message: string, meta?: unknown): void
  }
}

class BackupPurgeTimeoutError extends Error {
  constructor() {
    super('backup purge deadline exceeded')
    this.name = 'BackupPurgeTimeoutError'
  }
}

function errMessage(error: unknown): string {
  if (error instanceof Error) return error.message
  return String(error)
}

function isNotFound(error: unknown): boolean {
  const code = (error as { code?: string } | null)?.code
  return code === 'ENOENT'
}

function isMissingTable(error: unknown): boolean {
  return /no such table/i.test(errMessage(error))
}

function isMissingAgentSessionIdColumn(error: unknown): boolean {
  const message = errMessage(error)
  return /no such column/i.test(message) && /agent_session_id/i.test(message)
}

/** 兼容「数组或工厂」两种来源形态（W 传数组、测试传工厂均可）。 */
async function resolveValueOrFactory<T>(value: T[] | (() => T[] | Promise<T[]>)): Promise<T[]> {
  return Array.isArray(value) ? value : await value()
}

function mergeIdSet(scalar: string | null | undefined, extras: string[] | undefined): string[] {
  const set = new Set<string>()
  if (typeof scalar === 'string' && scalar.trim() !== '') set.add(scalar.trim())
  for (const value of extras ?? []) {
    if (typeof value === 'string' && value.trim() !== '') set.add(value.trim())
  }
  return [...set]
}

/**
 * 单批 deadline 守卫：每次动作前/中以剩余时间约束；超时抛 BackupPurgeTimeoutError，
 * 由调用方转成 residual（error='deadline_exceeded'）并停手，不无界。
 */
class DeadlineGuard {
  private readonly start: number

  constructor(
    private readonly now: () => number,
    private readonly deadlineMs: number
  ) {
    this.start = now()
  }

  async run<T>(fn: () => Promise<T>): Promise<T> {
    const remaining = this.deadlineMs - (this.now() - this.start)
    if (remaining <= 0) {
      throw new BackupPurgeTimeoutError()
    }
    return await new Promise<T>((resolve, reject) => {
      let settled = false
      const timer = setTimeout(() => {
        if (settled) return
        settled = true
        reject(new BackupPurgeTimeoutError())
      }, remaining)
      Promise.resolve()
        .then(fn)
        .then(
          (value) => {
            if (settled) return
            settled = true
            clearTimeout(timer)
            resolve(value)
          },
          (error) => {
            if (settled) return
            settled = true
            clearTimeout(timer)
            reject(error)
          }
        )
    })
  }
}

// ==================== 默认真实实现 ====================

function defaultLocalBackupDirs(): string[] {
  // 与 BackupManager 私有 backupDir 同源：<temp>/cherry-studio/backup
  return [path.join(app.getPath('temp'), 'cherry-studio', 'backup')]
}

const defaultWebdavOps: PurgeWebdavOps = {
  async list(config) {
    const { default: WebDav } = await import('./WebDav')
    const client = new WebDav(config)
    const files = (await client.getDirectoryContents()) as Array<{ type?: string; basename?: string }>
    return files
      .filter((file) => file.type === 'file' && String(file.basename ?? '').toLowerCase().endsWith('.zip'))
      .map((file) => String(file.basename ?? ''))
  },
  async download(config, fileName, destPath) {
    const { default: WebDav } = await import('./WebDav')
    const client = new WebDav(config)
    const content = (await client.getFileContents(fileName)) as Buffer
    await fsPromises.writeFile(destPath, Buffer.isBuffer(content) ? content : Buffer.from(content as any))
  },
  async delete(config, fileName) {
    const { default: WebDav } = await import('./WebDav')
    const client = new WebDav(config)
    await client.deleteFile(fileName)
  }
}

const defaultS3Ops: PurgeS3Ops = {
  async list(config) {
    const { default: S3Storage } = await import('./S3Storage')
    const client = new S3Storage(config)
    const objects = await client.listFiles()
    return objects.map((obj) => obj.key).filter((key) => key.toLowerCase().endsWith('.zip'))
  },
  async download(config, key, destPath) {
    const { default: S3Storage } = await import('./S3Storage')
    const client = new S3Storage(config)
    const content = await client.getFileContents(key)
    await fsPromises.writeFile(destPath, content)
  },
  async delete(config, key) {
    const { default: S3Storage } = await import('./S3Storage')
    const client = new S3Storage(config)
    await client.deleteFile(key)
  }
}

// ==================== 服务 ====================

export class AgentSessionBackupPurgeService {
  private readonly fs: PurgeFsLike
  private readonly pathApi: PurgePathLike
  private readonly makeTempDir: () => Promise<string>
  private readonly openZip: (zipPath: string) => PurgeZipLike
  private readonly openDb: (dbPath: string) => PurgeDbClientLike
  private readonly getLocalDirs: string[] | (() => Promise<string[]> | string[])
  private readonly getWebdavConfigs: WebDavConfig[] | (() => Promise<WebDavConfig[]> | WebDavConfig[])
  private readonly getS3Configs: S3Config[] | (() => Promise<S3Config[]> | S3Config[])
  private readonly webdavOps: PurgeWebdavOps
  private readonly s3Ops: PurgeS3Ops
  private readonly extraSessionIds: string[]
  private readonly extraAgentSessionIds: string[]
  private readonly maxEntryBytes: number
  private readonly now: () => number
  private readonly deadlineMs: number
  private readonly log: NonNullable<AgentSessionBackupPurgeDeps['log']>

  constructor(deps: AgentSessionBackupPurgeDeps = {}) {
    this.fs = deps.fs ?? (fsPromises as unknown as PurgeFsLike)
    this.pathApi = deps.pathApi ?? (path as unknown as PurgePathLike)
    this.makeTempDir =
      deps.makeTempDir ?? (() => fsPromises.mkdtemp(path.join(os.tmpdir(), 'eureka-backup-purge-')))
    this.openZip = deps.openZip ?? ((zipPath) => new AdmZip(zipPath))
    this.openDb = deps.openDb ?? ((dbPath) => createClient({ url: `file:${dbPath}` }) as unknown as PurgeDbClientLike)
    this.getLocalDirs = deps.localBackupDirs ?? defaultLocalBackupDirs
    this.getWebdavConfigs = deps.webdavConfigs ?? (() => [])
    this.getS3Configs = deps.s3Configs ?? (() => [])
    this.webdavOps = deps.webdavOps ?? defaultWebdavOps
    this.s3Ops = deps.s3Ops ?? defaultS3Ops
    this.extraSessionIds = Array.isArray(deps.sessionIds) ? deps.sessionIds : []
    this.extraAgentSessionIds = Array.isArray(deps.agentSessionIds) ? deps.agentSessionIds : []
    this.maxEntryBytes =
      typeof deps.maxEntryBytes === 'number' && deps.maxEntryBytes > 0 ? deps.maxEntryBytes : MAX_BACKUP_ENTRY_BYTES
    this.now = deps.now ?? (() => Date.now())
    this.deadlineMs = deps.deadlineMs ?? DEFAULT_DEADLINE_MS
    this.log = deps.log ?? {
      info: (message, meta) => logger.info(message, meta as any),
      warn: (message, meta) => logger.warn(message, meta as any),
      error: (message, meta) => logger.error(message, meta as any)
    }
  }

  async purge(sessionId: string, agentSessionId: string | null | undefined): Promise<BackupPurgeResult> {
    const ids: PurgeSessionIds = {
      sessionIds: mergeIdSet(sessionId, this.extraSessionIds),
      agentSessionIds: mergeIdSet(agentSessionId ?? '', this.extraAgentSessionIds)
    }
    const result: BackupPurgeResult = { deleted: 0, failed: [] }
    if (ids.sessionIds.length === 0 && ids.agentSessionIds.length === 0) {
      // 无目标 id：绝不删任何备份。
      return result
    }

    const guard = new DeadlineGuard(this.now, this.deadlineMs)

    const recordFailure = (backend: BackupPurgeBackend, pathLabel: string, error: unknown): void => {
      const message = error === 'deadline_exceeded' ? 'deadline_exceeded' : errMessage(error)
      result.failed.push({ backend, path: pathLabel, error: message })
      this.log.warn('备份清理失败（residual）', { backend, path: pathLabel, error: message })
    }

    // 处理单个备份（本地/远端共用）：命中 → 执行删除；失败 → residual；超时 → residual + 停手。
    const attempt = async (
      backend: BackupPurgeBackend,
      label: string,
      zipPath: string,
      doDelete: () => Promise<void>
    ): Promise<'ok' | 'timeout'> => {
      try {
        const hit = await guard.run(() =>
          this.zipContainsSession(zipPath, ids, (error) =>
            recordFailure(backend, label, `readonly_fallback: ${errMessage(error)}`)
          )
        )
        if (hit) {
          await guard.run(doDelete)
          result.deleted += 1
          this.log.info('备份命中并整份删除', { backend, path: label })
        }
        return 'ok'
      } catch (error) {
        if (error instanceof BackupPurgeTimeoutError) {
          recordFailure(backend, label, 'deadline_exceeded')
          return 'timeout'
        }
        recordFailure(backend, label, error)
        return 'ok'
      }
    }

    // ---- 本地 backupDir ----
    let stopped = false
    let localDirs: string[] = []
    try {
      localDirs = await resolveValueOrFactory(this.getLocalDirs)
    } catch (error) {
      recordFailure('local', '<localBackupDirs>', error)
    }
    for (const dir of localDirs) {
      if (stopped) break
      let entries: PurgeDirentLike[]
      try {
        entries = await this.fs.readdir(dir, { withFileTypes: true })
      } catch (error) {
        if (isNotFound(error)) continue
        recordFailure('local', dir, error)
        continue
      }
      for (const entry of entries) {
        if (stopped) break
        if (typeof entry.isDirectory === 'function' && entry.isDirectory()) continue
        const name = String(entry.name)
        if (this.pathApi.extname(name).toLowerCase() !== '.zip') continue
        const zipPath = this.pathApi.join(dir, name)
        const outcome = await attempt('local', zipPath, zipPath, () => this.fs.rm(zipPath, { force: true }))
        if (outcome === 'timeout') stopped = true
      }
    }

    // ---- WebDAV ----
    if (!stopped) {
      stopped = await this.purgeRemote({
        backend: 'webdav',
        guard,
        attempt,
        recordFailure,
        getConfigs: this.getWebdavConfigs,
        list: (config) => this.webdavOps.list(config),
        download: (config, id, dest) => this.webdavOps.download(config, id, dest),
        remove: (config, id) => this.webdavOps.delete(config, id)
      })
    }

    // ---- S3 ----
    if (!stopped) {
      stopped = await this.purgeRemote({
        backend: 's3',
        guard,
        attempt,
        recordFailure,
        getConfigs: this.getS3Configs,
        list: (config) => this.s3Ops.list(config),
        download: (config, id, dest) => this.s3Ops.download(config, id, dest),
        remove: (config, id) => this.s3Ops.delete(config, id)
      })
    }

    return result
  }

  private async purgeRemote(args: {
    backend: 'webdav' | 's3'
    guard: DeadlineGuard
    attempt: (
      backend: BackupPurgeBackend,
      label: string,
      zipPath: string,
      doDelete: () => Promise<void>
    ) => Promise<'ok' | 'timeout'>
    recordFailure: (backend: BackupPurgeBackend, pathLabel: string, error: unknown) => void
    getConfigs: any[] | (() => Promise<any[]> | any[])
    list: (config: any) => Promise<string[]>
    download: (config: any, id: string, dest: string) => Promise<void>
    remove: (config: any, id: string) => Promise<void>
  }): Promise<boolean> {
    let stopped = false
    let configs: any[] = []
    try {
      configs = await resolveValueOrFactory<any>(args.getConfigs)
    } catch (error) {
      args.recordFailure(args.backend, `<${args.backend}Configs>`, error)
      return false
    }
    for (const cfg of configs) {
      if (stopped) break
      let items: string[]
      try {
        items = await args.guard.run(() => args.list(cfg))
      } catch (error) {
        if (error instanceof BackupPurgeTimeoutError) {
          args.recordFailure(args.backend, `<${args.backend}List>`, 'deadline_exceeded')
          stopped = true
          break
        }
        args.recordFailure(args.backend, `<${args.backend}List>`, error)
        continue
      }
      for (const item of items) {
        if (stopped) break
        if (this.pathApi.extname(item).toLowerCase() !== '.zip') continue
        let tempDir: string
        try {
          tempDir = await args.guard.run(this.makeTempDir)
        } catch (error) {
          args.recordFailure(args.backend, item, error instanceof BackupPurgeTimeoutError ? 'deadline_exceeded' : error)
          if (error instanceof BackupPurgeTimeoutError) stopped = true
          break
        }
        try {
          const dest = this.pathApi.join(tempDir, this.pathApi.basename(item))
          await args.guard.run(() => args.download(cfg, item, dest))
          const outcome = await args.attempt(args.backend, item, dest, () => args.remove(cfg, item))
          if (outcome === 'timeout') stopped = true
        } catch (error) {
          if (error instanceof BackupPurgeTimeoutError) {
            args.recordFailure(args.backend, item, 'deadline_exceeded')
            stopped = true
          } else {
            args.recordFailure(args.backend, item, error)
          }
        } finally {
          await this.fs.rm(tempDir, { recursive: true, force: true }).catch(() => {})
        }
      }
    }
    return stopped
  }

  /**
   * D6：解压前检查条目未压缩大小；超限抛 `entry_too_large`，绝不 getData()。
   */
  private assertEntryWithinSizeLimit(entry: PurgeZipEntryLike, norm: string): void {
    const size = entry.header?.size
    if (typeof size === 'number' && size > this.maxEntryBytes) {
      throw new Error(`entry_too_large:${norm}:${size}>${this.maxEntryBytes}`)
    }
  }

  /**
   * D8：构造命中查询。`includeAgent` 为 false 时只按 id 匹配（旧库缺 agent_session_id 列降级）。
   */
  private buildHitQuery(
    ids: PurgeSessionIds,
    includeAgent: boolean
  ): { sql: string; args: unknown[]; empty: boolean } {
    const clauses: string[] = []
    const args: unknown[] = []
    if (ids.sessionIds.length > 0) {
      clauses.push(`id IN (${ids.sessionIds.map(() => '?').join(',')})`)
      args.push(...ids.sessionIds)
    }
    if (includeAgent && ids.agentSessionIds.length > 0) {
      clauses.push(
        `(agent_session_id IS NOT NULL AND agent_session_id IN (${ids.agentSessionIds.map(() => '?').join(',')}))`
      )
      args.push(...ids.agentSessionIds)
    }
    return {
      sql: `SELECT 1 FROM sessions WHERE ${clauses.join(' OR ')} LIMIT 1`,
      args,
      empty: clauses.length === 0
    }
  }

  /**
   * 读 zip 内 `Data/agents.db`（兼容大小写 / 任意路径前缀 / 无 Data 前缀）到临时目录，
   * 用只读查询判定 `sessions` 是否含任一目标 id 或 agent_session_id。
   * - 条目超上限（D6）→ 抛 `entry_too_large`（调用方记 residual，不 getData）。
   * - 不含 agents.db（非备份 / legacy zip）→ false（不删）。
   * - `sessions` 表不存在（旧库）→ false（不删、不报错）。
   * - `agent_session_id` 列缺失（D8）→ 降级为仅 `id IN (...)`。
   * - 只读（query_only）不可用（D7）→ 回调 onReadOnlyFallback 记 residual，退回可读（仅临时副本）。
   */
  private async zipContainsSession(
    zipPath: string,
    ids: PurgeSessionIds,
    onReadOnlyFallback?: (error: unknown) => void
  ): Promise<boolean> {
    const zip = this.openZip(zipPath)
    const entries = zip.getEntries().map((entry) => ({
      entry,
      norm: String(entry.entryName).replace(/\\/g, '/')
    }))
    const main =
      entries.find((item) => /(^|\/)data\/agents\.db$/i.test(item.norm)) ??
      entries.find((item) => /(^|\/)agents\.db$/i.test(item.norm))
    if (!main) return false

    const mainName = this.pathApi.basename(main.norm)
    const tempDir = await this.makeTempDir()
    try {
      const siblings: Array<{ entry: PurgeZipEntryLike; norm: string; name: string }> = []
      for (const suffix of ['-wal', '-shm'] as const) {
        const target = `${mainName}${suffix}`.toLowerCase()
        const sibling = entries.find((item) => this.pathApi.basename(item.norm).toLowerCase() === target)
        if (sibling) siblings.push({ entry: sibling.entry, norm: sibling.norm, name: `${mainName}${suffix}` })
      }

      // D6：主条目与 -wal/-shm 兄弟都要先过大小上限，再 getData。
      this.assertEntryWithinSizeLimit(main.entry, main.norm)
      for (const sibling of siblings) this.assertEntryWithinSizeLimit(sibling.entry, sibling.norm)

      await this.fs.writeFile(this.pathApi.join(tempDir, mainName), main.entry.getData())
      for (const sibling of siblings) {
        await this.fs.writeFile(this.pathApi.join(tempDir, sibling.name), sibling.entry.getData())
      }

      const db = this.openDb(this.pathApi.join(tempDir, mainName))
      try {
        // D7：只读连接（query_only 等价 libsql readOnly；本版本 libsql 不支持 ?mode=ro）。
        try {
          await db.execute({ sql: 'PRAGMA query_only=ON' })
        } catch (error) {
          onReadOnlyFallback?.(error)
        }
        return await this.executeHitQuery(db, ids)
      } finally {
        try {
          db.close()
        } catch {
          /* best effort */
        }
      }
    } finally {
      await this.fs.rm(tempDir, { recursive: true, force: true }).catch(() => {})
    }
  }

  private async executeHitQuery(db: PurgeDbClientLike, ids: PurgeSessionIds): Promise<boolean> {
    const query = this.buildHitQuery(ids, true)
    if (query.empty) return false
    try {
      const result = await db.execute({ sql: query.sql, args: query.args })
      return Array.isArray(result.rows) && result.rows.length > 0
    } catch (error) {
      if (isMissingTable(error)) return false
      if (ids.agentSessionIds.length > 0 && isMissingAgentSessionIdColumn(error)) {
        // D8：旧库缺列 → 仅按 id 匹配。
        const idOnly = this.buildHitQuery(ids, false)
        if (idOnly.empty) return false
        try {
          const fallback = await db.execute({ sql: idOnly.sql, args: idOnly.args })
          return Array.isArray(fallback.rows) && fallback.rows.length > 0
        } catch (fallbackError) {
          if (isMissingTable(fallbackError)) return false
          throw fallbackError
        }
      }
      throw error
    }
  }
}

/**
 * 冻结接口（W↔B）：按会话命中整份删除本地/WebDAV/S3 备份归档。
 *
 * @param sessionId 本地 sessions.id（Cherry 会话 id）
 * @param agentSessionId 核会话 id（sessions.agent_session_id，可能缺失）
 * @param deps 可选注入（测试 / 调用方供给远端配置、目录、级联 id 集合）
 */
export async function purgeBackupsForSession(
  sessionId: string,
  agentSessionId: string | null | undefined,
  deps: AgentSessionBackupPurgeDeps = {}
): Promise<BackupPurgeResult> {
  const service = new AgentSessionBackupPurgeService(deps)
  return service.purge(sessionId, agentSessionId)
}
