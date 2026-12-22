/**
 * 2026-11-16 会话目录架构修复：workspace 级 SQLite 会话目录。
 *
 * 变更档：.trae/documents/20261116_模块0_会话目录架构修复.md
 *
 * 定位：
 * - 落点 = `<workspaceKey>/.eureka/sessions.index.db`（用户工程仓内运行时数据）。
 * - 唯一列表源 = 「根用户会话」目录；本地 `agents.db` 仍是内容真相源。
 * - 目录只收 `parent_session_id IS NULL`、`source='user'`、非「非根镜像」的根会话
 *   （2026-11-28：根 kernel-mirror 行真实根会话镜像允许入目录）；子会话 / 治理 /
 *   委派 / 非根镜像（governance-child / delegation-child / 带父锚）绝不进目录。
 * - 查询一律带 LIMIT/OFFSET（clamp 1..200，默认 20），total 由 SQL COUNT 得出；
 *   进程内不缓存全表。
 *
 * 旧 `.eureka/sessions.index.jsonl` 只作迁移来源（流式），不再作为 list 热路径。
 */
import * as fs from 'node:fs'
import * as path from 'node:path'
import * as readline from 'node:readline'

import { createClient, type Client, type InStatement } from '@libsql/client'
import { loggerService } from '@logger'

import { workspaceKeyFromPaths, workspaceKeyOf } from './workspaceKey'

const logger = loggerService.withContext('WorkspaceSessionDirectory')

export interface RootSessionRow {
  id: string
  agent_id: string
  agent_type: string
  name: string
  model: string
  source: string | null
  parent_session_id: string | null
  accessible_paths: string[]
  workspace_key: string | null
  /** opencode 内核会话 id（点击打开内容所需的映射；空 = 内容不可恢复 → archived）。 */
  agent_session_id?: string | null
  /** 'available'（有 kernel id / 本地有行）| 'archived'（历史 DB 已丢失，无映射）。 */
  content_state?: string | null
  deleted?: boolean
  /**
   * 2026-12-10 修复：显式排序位（越小越靠前）。
   * 唯一写者 = `reorderRootSessions`（拖动排序 / 活跃上浮）；普通 upsert 不覆盖。
   * 缺省 0：同值由 `created_at DESC` 决胜，等价于历史「最新在上」。
   */
  sort_order?: number | null
  /** 可选：镜像行标记（根 kernel-mirror 行允许入目录；非根镜像由 isEligibleRootRow 排除）。 */
  configuration?: unknown
  created_at: string
  updated_at: string
}

export interface ListRootSessionsOptions {
  agentId?: string
  limit?: number
  /** 兼容 ListOptions：status 不参与目录查询（保留签名收窄） */
  offset?: number
}

export interface ListRootSessionsResult {
  rows: RootSessionRow[]
  total: number
}

export interface LegacyMigrationResult {
  scanned: number
  migrated: number
  archivedTo: string | null
  deadlineHit: boolean
}

export const DIRECTORY_DEFAULT_PAGE_SIZE = 20
export const DIRECTORY_MAX_PAGE_SIZE = 200
export const LEGACY_JSONL_ARCHIVE_SUFFIX = '.legacy-20261116'

const DIRECTORY_FILE = 'sessions.index.db'
const LEGACY_JSONL_FILE = 'sessions.index.jsonl'
const CREATE_TABLE_SQL = `CREATE TABLE IF NOT EXISTS root_sessions (
  id TEXT PRIMARY KEY,
  agent_id TEXT,
  agent_type TEXT,
  name TEXT,
  model TEXT,
  source TEXT,
  parent_session_id TEXT,
  accessible_paths TEXT,
  workspace_key TEXT,
  agent_session_id TEXT,
  content_state TEXT,
  deleted INTEGER DEFAULT 0,
  sort_order INTEGER DEFAULT 0,
  created_at TEXT,
  updated_at TEXT
)`
const CREATE_AGENT_INDEX_SQL = `CREATE INDEX IF NOT EXISTS idx_root_sessions_ws_agent
  ON root_sessions(workspace_key, agent_id, deleted, parent_session_id, created_at DESC)`
const CREATE_WS_INDEX_SQL = `CREATE INDEX IF NOT EXISTS idx_root_sessions_ws
  ON root_sessions(workspace_key, deleted, parent_session_id, created_at DESC)`
// 2026-12-10：显式排序索引（列表默认按 sort_order 优先）。
const CREATE_ORDER_INDEX_SQL = `CREATE INDEX IF NOT EXISTS idx_root_sessions_ws_order
  ON root_sessions(workspace_key, deleted, parent_session_id, sort_order, created_at DESC)`

const UPSERT_SQL = `INSERT INTO root_sessions (
  id, agent_id, agent_type, name, model, source, parent_session_id,
  accessible_paths, workspace_key, agent_session_id, content_state, deleted, sort_order, created_at, updated_at
) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
ON CONFLICT(id) DO UPDATE SET
  -- 原始归属优先：目录行已记录发起 agent（含 shadow 回写场景），不被请求 agentId 伪造。
  agent_id = COALESCE(NULLIF(root_sessions.agent_id, ''), excluded.agent_id),
  agent_type = excluded.agent_type,
  name = excluded.name,
  model = excluded.model,
  source = excluded.source,
  parent_session_id = excluded.parent_session_id,
  accessible_paths = excluded.accessible_paths,
  workspace_key = excluded.workspace_key,
  agent_session_id = COALESCE(NULLIF(excluded.agent_session_id, ''), root_sessions.agent_session_id),
  content_state = CASE
    WHEN COALESCE(NULLIF(excluded.agent_session_id, ''), root_sessions.agent_session_id) IS NOT NULL
     AND COALESCE(NULLIF(excluded.agent_session_id, ''), root_sessions.agent_session_id) <> ''
    THEN 'available'
    -- 活会话（createSession 标记 available）在 kernel 尚未落地时不被 backfill/update 降级；
    -- archived 历史行不含该标记，迁移动 UPDATE 已显式归档。
    WHEN root_sessions.content_state = 'available' THEN 'available'
    ELSE excluded.content_state
  END,
  deleted = excluded.deleted,
  -- 2026-12-10：sort_order 不随普通 upsert 覆盖——手动排序/活跃上浮只经 reorderRootSessions 写。
  created_at = excluded.created_at,
  updated_at = excluded.updated_at`

const INSTANCES_DIR = 'instances'

const SCOPE_SANITIZE_PATTERN = /[^A-Za-z0-9._-]/g

function sanitizeScopeSegment(value: string): string {
  return value.replace(SCOPE_SANITIZE_PATTERN, '_')
}

/**
 * 实例作用域（2026-12-18 全量统一；仅 SI 深隔离）：
 * - SI 判定 = `EUREKA_SELF_ITERATION === '1'` 或 `EUREKA_INSTANCE_TAG`（trim 后）以
 *   `self-iteration-` 开头 → 返回 SI scope 目录名（tag 非空用 tag，否则
 *   `self-iteration-<EUREKA_SPECTRUM_OFFSET || '20000'>`），非法字符替换为 `_`。
 * - 非 SI（default、浅多开 dev-<N>、非 SI full、非 0 offset 但非 SI）一律返回 ''
 *   （共享 `<workspaceKey>/.eureka/sessions.index.db`，默认路径逐字不变）。
 */
export function instanceDirectoryScope(): string {
  const tag = (process.env.EUREKA_INSTANCE_TAG ?? '').trim()
  const selfIteration =
    (process.env.EUREKA_SELF_ITERATION ?? '').trim() === '1' || tag.startsWith('self-iteration-')
  if (!selfIteration) return ''
  const raw = tag || `self-iteration-${process.env.EUREKA_SPECTRUM_OFFSET || '20000'}`
  return sanitizeScopeSegment(raw)
}

/** 确定性镜像 Cherry id：`session_<sanitize(kernelSessionId)>`（跨实例 canonical identity）。 */
export function kernelMirrorCherryId(kernelSessionId: string): string {
  return `session_${sanitizeScopeSegment(kernelSessionId)}`
}

function workspaceEurekaDir(workspaceKey: string): string {
  const native = workspaceKey.replace(/\//g, path.sep)
  const scope = instanceDirectoryScope()
  return scope
    ? path.join(native, '.eureka', INSTANCES_DIR, scope)
    : path.join(native, '.eureka')
}

/** 目录 DB 路径（workspaceKey 归一化正斜杠形态 → 原生路径；仅 SI 深隔离按作用域隔离）。 */
export function workspaceDirectoryPath(workspaceKey: string): string {
  return path.join(workspaceEurekaDir(workspaceKey), DIRECTORY_FILE)
}

/** 旧 JSONL 索引路径（仅迁移用；与目录同一实例作用域）。 */
export function workspaceLegacyJsonlPath(workspaceKey: string): string {
  return path.join(workspaceEurekaDir(workspaceKey), LEGACY_JSONL_FILE)
}

/**
 * 每 workspace 复用连接（非全表缓存）；client 数设小上限（LRU 近似）防止
 * 长时间跨多仓切换时连接无界累积。淘汰的是最久未插入的 key（当前 key 刚插入，
 * 不会被自身淘汰）。
 */
const MAX_DIRECTORY_CLIENTS = 8
const clients = new Map<string, Client>()
const readyPromises = new Map<string, Promise<boolean>>()

function getClient(workspaceKey: string): Client {
  const existing = clients.get(workspaceKey)
  if (existing) return existing
  const dbPath = workspaceDirectoryPath(workspaceKey)
  fs.mkdirSync(path.dirname(dbPath), { recursive: true })
  const client = createClient({ url: `file:${dbPath}` })
  clients.set(workspaceKey, client)
  if (clients.size > MAX_DIRECTORY_CLIENTS) {
    const oldest = clients.keys().next().value
    if (oldest !== undefined && oldest !== workspaceKey) {
      try {
        clients.get(oldest)?.close()
      } catch {
        // ignore close failure on eviction
      }
      clients.delete(oldest)
      readyPromises.delete(oldest)
    }
  }
  return client
}

function closeClient(workspaceKey: string): void {
  const client = clients.get(workspaceKey)
  if (!client) return
  try {
    client.close()
  } catch {
    // ignore close failures (Windows 部分初始化 client 关闭可能抛)
  }
  clients.delete(workspaceKey)
}

/**
 * 建目录（表 + 索引 + WAL + busy_timeout）。幂等；失败返回 false（降级信号），
 * 不向调用方抛出——list 热路径据此安全回退本地分页。
 */
export async function ensureWorkspaceDirectory(workspaceKey: string): Promise<boolean> {
  if (!workspaceKey) return false
  const existing = readyPromises.get(workspaceKey)
  if (existing) return existing

  const promise = (async (): Promise<boolean> => {
    try {
      const client = getClient(workspaceKey)
      await client.execute('PRAGMA journal_mode=WAL')
      await client.execute('PRAGMA busy_timeout=5000')
      await client.batch([CREATE_TABLE_SQL, CREATE_AGENT_INDEX_SQL, CREATE_WS_INDEX_SQL], 'write')
      // 2026-11-16 内容面：幂等 ALTER（旧目录库补 agent_session_id / content_state）
      const info = await client.execute('PRAGMA table_info(root_sessions)')
      const columns = new Set(info.rows.map((row) => String((row as unknown as { name: unknown }).name ?? '')))
      if (!columns.has('agent_session_id')) {
        await client.execute('ALTER TABLE root_sessions ADD COLUMN agent_session_id TEXT')
      }
      if (!columns.has('content_state')) {
        await client.execute('ALTER TABLE root_sessions ADD COLUMN content_state TEXT')
      }
      // 2026-12-10：显式排序位列（additive 幂等迁移；历史行默认 0 → created_at DESC 决胜）。
      if (!columns.has('sort_order')) {
        await client.execute('ALTER TABLE root_sessions ADD COLUMN sort_order INTEGER DEFAULT 0')
      }
      // 排序索引须在 sort_order 列存在后再建（旧库先 ALTER）。
      await client.execute(CREATE_ORDER_INDEX_SQL)
      return true
    } catch (error) {
      logger.warn('workspace session directory unavailable (degraded)', {
        workspaceKey,
        error: error instanceof Error ? error.message : String(error)
      })
      closeClient(workspaceKey)
      return false
    }
  })()

  readyPromises.set(workspaceKey, promise)
  const ready = await promise
  if (!ready) {
    // 允许后续调用重试（瞬时锁/权限恢复后自愈）；失败本身仍返回 false 触发降级。
    readyPromises.delete(workspaceKey)
  }
  return ready
}

/** 目录就绪信号（未尝试过则触发一次 ensure）。 */
export async function isDirectoryReady(workspaceKey: string): Promise<boolean> {
  return ensureWorkspaceDirectory(workspaceKey)
}

function isMirrorRow(configuration: unknown): boolean {
  if (configuration === null || configuration === undefined) return false
  let parsed: unknown = configuration
  if (typeof parsed === 'string') {
    try {
      parsed = JSON.parse(parsed)
    } catch {
      return false
    }
  }
  return (
    parsed !== null &&
    typeof parsed === 'object' &&
    (parsed as { mirror?: unknown }).mirror === true
  )
}

/**
 * 根 kernel-mirror 行判定（2026-11-28 语义收窄，与 SessionService 侧同语义）：
 * `mirror===true` +（kind 缺省 或 'kernel-mirror'）+ 无 parentKernelId / parentCherryId。
 * 为 true = 真实根会话镜像，允许入目录；为 false 且 `isMirrorRow` 为 true = 治理/委派子镜像，排除。
 * 安全解析 string/object；解析异常返回 false。
 */
function isRootKernelMirrorConfiguration(configuration: unknown): boolean {
  if (configuration === null || configuration === undefined) return false
  let parsed: unknown = configuration
  if (typeof parsed === 'string') {
    try {
      parsed = JSON.parse(parsed)
    } catch {
      return false
    }
  }
  if (parsed === null || typeof parsed !== 'object') return false
  const config = parsed as {
    mirror?: unknown
    kind?: unknown
    parentKernelId?: unknown
    parentCherryId?: unknown
  }
  if (config.mirror !== true) return false
  const kind = config.kind
  if (!(kind === undefined || kind === null || kind === 'kernel-mirror')) return false
  const present = (value: unknown): boolean =>
    value !== undefined && value !== null && !(typeof value === 'string' && value.trim() === '')
  return !present(config.parentKernelId) && !present(config.parentCherryId)
}

function isEligibleRootRow(row: RootSessionRow): boolean {
  // 2026-11-28：仅「非根镜像」排除——根 kernel-mirror 行（真实根会话镜像）允许入目录。
  const isNonRootMirror = isMirrorRow(row.configuration) && !isRootKernelMirrorConfiguration(row.configuration)
  return (
    row.deleted !== true &&
    (row.parent_session_id ?? null) === null &&
    (row.source ?? null) === 'user' &&
    !isNonRootMirror &&
    typeof row.id === 'string' &&
    row.id !== ''
  )
}

function toStatement(row: RootSessionRow, workspaceKey: string): InStatement {
  const kernelId = typeof row.agent_session_id === 'string' ? row.agent_session_id.trim() : ''
  const contentState = row.content_state ?? (kernelId !== '' ? 'available' : 'archived')
  return {
    sql: UPSERT_SQL,
    args: [
      row.id,
      row.agent_id ?? null,
      row.agent_type ?? null,
      row.name ?? null,
      row.model ?? '',
      'user',
      null,
      JSON.stringify(Array.isArray(row.accessible_paths) ? row.accessible_paths : []),
      // 目录是 workspace 级：归属键恒等于目录键（同时保证复合索引首列可命中）。
      workspaceKey,
      kernelId === '' ? null : kernelId,
      contentState,
      0,
      // 2026-12-10：仅新插入行采用给定位（缺省 0）；冲突时不覆盖（见 UPSERT_SQL）。
      row.sort_order ?? 0,
      row.created_at ?? null,
      row.updated_at ?? null
    ]
  }
}

/** upsert 单行（仅根 user 非 mirror）。失败 warn 返回 false（投影非真相源）。 */
export async function upsertRootSession(workspaceKey: string, row: RootSessionRow): Promise<boolean> {
  return upsertRootSessions(workspaceKey, [row])
}

/** 事务批量 upsert（libsql batch write）；过滤非根 user 行。 */
export async function upsertRootSessions(workspaceKey: string, rows: RootSessionRow[]): Promise<boolean> {
  if (!workspaceKey || !Array.isArray(rows) || rows.length === 0) return true
  const eligible = rows.filter(isEligibleRootRow)
  if (eligible.length === 0) return true
  // 2026-12-22：防止目录行 workspace_key 与 accessible_paths[0] 派生 key 不一致。
  // 目标目录键为 workspaceKey；行自身可派生归属且不一致 → warn 拒绝写入（不伪装/不污染目录）。
  const targetKey = workspaceKeyOf(workspaceKey)
  const consistent: RootSessionRow[] = []
  for (const row of eligible) {
    const derived = workspaceKeyFromPaths(row.accessible_paths)
    if (derived !== null && derived !== targetKey) {
      logger.warn('workspace session directory upsert rejected: accessible_paths workspace mismatch', {
        workspaceKey,
        rowId: row.id,
        derivedWorkspaceKey: derived
      })
      continue
    }
    consistent.push(row)
  }
  if (consistent.length === 0) return true
  const ready = await ensureWorkspaceDirectory(workspaceKey)
  if (!ready) return false
  try {
    await getClient(workspaceKey).batch(
      consistent.map((row) => toStatement(row, targetKey || workspaceKey)),
      'write'
    )
    return true
  } catch (error) {
    logger.warn('workspace session directory upsert failed (DB is truth, projection drift tolerated)', {
      workspaceKey,
      rows: consistent.length,
      error: error instanceof Error ? error.message : String(error)
    })
    return false
  }
}

/** 2026-12-22：目录行定向改名（幂等自愈/幂等命中补名用；不触碰其它列/墓碑状态）。 */
export async function renameRootSession(workspaceKey: string, id: string, name: string): Promise<boolean> {
  const wsKey = typeof workspaceKey === 'string' ? workspaceKey.trim() : ''
  const targetId = typeof id === 'string' ? id.trim() : ''
  if (!wsKey || !targetId) return false
  const ready = await ensureWorkspaceDirectory(wsKey)
  if (!ready) return false
  try {
    await getClient(wsKey).execute({
      sql: `UPDATE root_sessions
            SET name = ?, updated_at = ?
            WHERE workspace_key = ? AND id = ? AND deleted = 0`,
      args: [name, new Date().toISOString(), wsKey, targetId]
    })
    return true
  } catch (error) {
    logger.warn('workspace session directory rename failed', {
      workspaceKey: wsKey,
      id: targetId,
      error: error instanceof Error ? error.message : String(error)
    })
    return false
  }
}

/** 墓碑（删除）根会话。
 *
 * `eraseName`（物理硬删）：同时擦除 name（置空）以满足「彻底不可逆」；
 * `agentSessionId`：保留核 id（COALESCE 补齐），供幂等复删解析。
 */
export async function tombstoneRootSession(
  workspaceKey: string,
  id: string,
  options?: { eraseName?: boolean; agentSessionId?: string | null }
): Promise<boolean> {
  if (!workspaceKey || !id) return false
  const ready = await ensureWorkspaceDirectory(workspaceKey)
  if (!ready) return false
  const now = new Date().toISOString()
  const eraseName = options?.eraseName === true
  const agentSessionId =
    typeof options?.agentSessionId === 'string' && options.agentSessionId.trim() !== ''
      ? options.agentSessionId.trim()
      : null
  try {
    if (eraseName) {
      await getClient(workspaceKey).execute({
        sql: `UPDATE root_sessions
              SET deleted = 1,
                  name = '',
                  agent_session_id = COALESCE(NULLIF(agent_session_id, ''), ?),
                  updated_at = ?
              WHERE id = ?`,
        args: [agentSessionId, now, id]
      })
    } else {
      await getClient(workspaceKey).execute({
        sql: 'UPDATE root_sessions SET deleted = 1, updated_at = ? WHERE id = ?',
        args: [now, id]
      })
    }
    return true
  } catch (error) {
    logger.warn('workspace session directory tombstone failed', {
      workspaceKey,
      id,
      error: error instanceof Error ? error.message : String(error)
    })
    return false
  }
}

/**
 * 2026-12-18 跨实例一致性：列出目录内已知 id（含 deleted 墓碑行）。
 * backfill 据此跳过目录已存在行（不覆盖 name/sort_order，不复活墓碑）。
 * 空参 / 目录不可用 / 异常 → warn 返回 null（调用方不得当作空集覆盖）。
 */
export async function listKnownRootSessionIds(workspaceKey: string): Promise<Set<string> | null> {
  const wsKey = typeof workspaceKey === 'string' ? workspaceKey.trim() : ''
  if (!wsKey) return null
  try {
    const ready = await ensureWorkspaceDirectory(wsKey)
    if (!ready) {
      logger.warn('workspace session directory unavailable for known-id lookup', { workspaceKey: wsKey })
      return null
    }
    const result = await getClient(wsKey).execute({
      sql: 'SELECT id FROM root_sessions WHERE workspace_key = ?',
      args: [wsKey]
    })
    const ids = new Set<string>()
    for (const row of result.rows) {
      const id = String((row as unknown as { id?: unknown }).id ?? '')
      if (id !== '') ids.add(id)
    }
    return ids
  } catch (error) {
    logger.warn('workspace session directory known-id lookup failed', {
      workspaceKey: wsKey,
      error: error instanceof Error ? error.message : String(error)
    })
    return null
  }
}

/**
 * 2026-12-12 会话二重投影修复：只读列出目录内全部未删除行（自愈扫描用）。
 * 不分页、不缓存；目录不可用返回 []（调用方按降级处理）。
 */
export async function listAllLiveRootSessions(workspaceKey: string): Promise<RootSessionRow[]> {
  if (!workspaceKey) return []
  const ready = await ensureWorkspaceDirectory(workspaceKey)
  if (!ready) return []
  const result = await getClient(workspaceKey).execute({
    sql: `SELECT id, agent_id, agent_type, name, model, source, parent_session_id,
                 accessible_paths, workspace_key, agent_session_id, content_state,
                 deleted, sort_order, created_at, updated_at
          FROM root_sessions
          WHERE workspace_key = ? AND deleted = 0`,
    args: [workspaceKey]
  })
  return result.rows.map((row) => mapRow(row as unknown as Record<string, unknown>))
}

/**
 * 2026-12-12 会话二重投影修复：批量墓碑（自愈/收敛用，幂等）。
 * 空集返回 true；目录不可用返回 false（调用方 warn 不阻断）。
 */
export async function tombstoneRootSessions(workspaceKey: string, ids: string[]): Promise<boolean> {
  const unique = Array.from(
    new Set(ids.filter((id): id is string => typeof id === 'string' && id.trim() !== ''))
  )
  if (!workspaceKey || unique.length === 0) return true
  const ready = await ensureWorkspaceDirectory(workspaceKey)
  if (!ready) return false
  try {
    const now = new Date().toISOString()
    await getClient(workspaceKey).batch(
      unique.map((id) => ({
        sql: 'UPDATE root_sessions SET deleted = 1, updated_at = ? WHERE workspace_key = ? AND id = ?',
        args: [now, workspaceKey, id]
      })),
      'write'
    )
    return true
  } catch (error) {
    logger.warn('workspace session directory batch tombstone failed', {
      workspaceKey,
      ids: unique.length,
      error: error instanceof Error ? error.message : String(error)
    })
    return false
  }
}

/**
 * 2026-12-10 排序持久化：显式排序写者（拖动排序 / 活跃上浮）。
 * 把 orderedIds 依次写为 0..n-1；其余未列出会话整体后移 n（保持相对次序），
 * 保证分页边界处不在已指定块之前穿插。目录不可用 → false（调用方降级，不 500）。
 */
export async function reorderRootSessions(workspaceKey: string, orderedIds: string[]): Promise<boolean> {
  if (!workspaceKey || !Array.isArray(orderedIds)) return false
  const ids = orderedIds.filter((id): id is string => typeof id === 'string' && id.length > 0)
  if (ids.length === 0) return false
  const ready = await ensureWorkspaceDirectory(workspaceKey)
  if (!ready) return false
  try {
    const client = getClient(workspaceKey)
    const statements: InStatement[] = ids.map((id, index) => ({
      sql: 'UPDATE root_sessions SET sort_order = ? WHERE workspace_key = ? AND id = ? AND deleted = 0',
      args: [index, workspaceKey, id]
    }))
    const placeholders = ids.map(() => '?').join(', ')
    statements.push({
      sql: `UPDATE root_sessions SET sort_order = COALESCE(sort_order, 0) + ?
            WHERE workspace_key = ? AND deleted = 0 AND id NOT IN (${placeholders})`,
      args: [ids.length, workspaceKey, ...ids]
    })
    await client.batch(statements, 'write')
    return true
  } catch (error) {
    logger.warn('workspace session directory reorder failed (order may not persist)', {
      workspaceKey,
      count: ids.length,
      error: error instanceof Error ? error.message : String(error)
    })
    return false
  }
}

function clampLimit(limit?: number): number {
  if (typeof limit !== 'number' || !Number.isFinite(limit)) return DIRECTORY_DEFAULT_PAGE_SIZE
  const truncated = Math.floor(limit)
  if (truncated < 1) return 1
  if (truncated > DIRECTORY_MAX_PAGE_SIZE) return DIRECTORY_MAX_PAGE_SIZE
  return truncated
}

function normalizeOffset(offset?: number): number {
  if (typeof offset !== 'number' || !Number.isFinite(offset)) return 0
  return Math.max(0, Math.floor(offset))
}

function parsePaths(value: unknown): string[] {
  if (Array.isArray(value)) return value.filter((item): item is string => typeof item === 'string')
  if (typeof value === 'string' && value !== '') {
    try {
      const parsed = JSON.parse(value) as unknown
      if (Array.isArray(parsed)) return parsed.filter((item): item is string => typeof item === 'string')
    } catch {
      return []
    }
  }
  return []
}

function mapRow(row: Record<string, unknown>): RootSessionRow {
  return {
    id: String(row.id ?? ''),
    agent_id: String(row.agent_id ?? ''),
    agent_type: String(row.agent_type ?? ''),
    name: String(row.name ?? ''),
    model: String(row.model ?? ''),
    source: row.source == null ? null : String(row.source),
    parent_session_id: row.parent_session_id == null ? null : String(row.parent_session_id),
    accessible_paths: parsePaths(row.accessible_paths),
    workspace_key: row.workspace_key == null ? null : String(row.workspace_key),
    agent_session_id:
      row.agent_session_id == null || String(row.agent_session_id).trim() === ''
        ? null
        : String(row.agent_session_id),
    content_state: row.content_state == null ? null : String(row.content_state),
    deleted: Number(row.deleted ?? 0) === 1,
    sort_order: row.sort_order == null ? 0 : Number(row.sort_order),
    created_at: String(row.created_at ?? ''),
    updated_at: String(row.updated_at ?? '')
  }
}

/**
 * 目录分页查询：只返回根 user 未删除会话；total 由同 WHERE 的 COUNT 得出。
 * 目录不可用 → 抛错（调用方负责安全回退）。
 */
export async function listRootSessions(
  workspaceKey: string,
  options: ListRootSessionsOptions = {}
): Promise<ListRootSessionsResult> {
  const ready = await ensureWorkspaceDirectory(workspaceKey)
  if (!ready) throw new Error('workspace session directory unavailable')

  const limit = clampLimit(options.limit)
  const offset = normalizeOffset(options.offset)
  const where: string[] = ['workspace_key = ?', 'deleted = 0', 'parent_session_id IS NULL', "source = 'user'"]
  const args: Array<string | number> = [workspaceKey]
  if (options.agentId) {
    where.push('agent_id = ?')
    args.push(options.agentId)
  }
  const whereSql = where.join(' AND ')
  const client = getClient(workspaceKey)

  const countResult = await client.execute({
    sql: `SELECT COUNT(*) AS total FROM root_sessions WHERE ${whereSql}`,
    args
  })
  const total = Number(countResult.rows[0]?.total ?? 0)

  const pageResult = await client.execute({
    sql: `SELECT id, agent_id, agent_type, name, model, source, parent_session_id,
                 accessible_paths, workspace_key, agent_session_id, content_state,
                 deleted, sort_order, created_at, updated_at
          FROM root_sessions
          WHERE ${whereSql}
          ORDER BY COALESCE(sort_order, 0) ASC, created_at DESC, id DESC
          LIMIT ? OFFSET ?`,
    args: [...args, limit, offset]
  })

  const rows = pageResult.rows.map((row) => mapRow(row as unknown as Record<string, unknown>))
  return { rows, total }
}

/**
 * 2026-12-18 全量统一：按 (workspace_key, agent_session_id) 查目录 live 根 user 行。
 * 命中 → 返回目录行（调用方复用其 Cherry id 作为本地镜像行 id，保证跨实例 canonical identity）。
 * 目录不可用 / 异常 / 空参 → warn 并返回 null（调用方回退确定性镜像 id `kernelMirrorCherryId`）。
 */
export async function findLiveRootSessionByKernelId(
  workspaceKey: string,
  kernelSessionId: string
): Promise<RootSessionRow | null> {
  const wsKey = typeof workspaceKey === 'string' ? workspaceKey.trim() : ''
  const kernelId = typeof kernelSessionId === 'string' ? kernelSessionId.trim() : ''
  if (!wsKey || !kernelId) return null
  try {
    const ready = await ensureWorkspaceDirectory(wsKey)
    if (!ready) {
      logger.warn('workspace session directory unavailable for live root lookup', {
        workspaceKey: wsKey,
        kernelSessionId: kernelId
      })
      return null
    }
    const mirrorId = kernelMirrorCherryId(kernelId)
    const result = await getClient(wsKey).execute({
      sql: `SELECT id, agent_id, agent_type, name, model, source, parent_session_id,
                   accessible_paths, workspace_key, agent_session_id, content_state,
                   deleted, sort_order, created_at, updated_at
            FROM root_sessions
            WHERE workspace_key = ? AND deleted = 0 AND agent_session_id = ?
              AND parent_session_id IS NULL AND source = 'user'
            ORDER BY CASE WHEN id = ? THEN 1 ELSE 0 END ASC, created_at ASC, id ASC
            LIMIT 1`,
      args: [wsKey, kernelId, mirrorId]
    })
    const row = result.rows[0]
    return row ? mapRow(row as unknown as Record<string, unknown>) : null
  } catch (error) {
    logger.warn('workspace session directory live root lookup failed', {
      workspaceKey: wsKey,
      kernelSessionId: kernelId,
      error: error instanceof Error ? error.message : String(error)
    })
    return null
  }
}

/**
 * 2026-12-22 root 根治：按 (workspace_key, agent_session_id) 查含 deleted 的 root user 行。
 * 优先 live（deleted=0）行，其次墓碑行；调用方据此实现「tombstone 永不复活」。
 * 目录不可用/异常 → warn 返回 null（调用方按降级处理）。
 */
export async function findRootSessionByKernelIdIncludingDeleted(
  workspaceKey: string,
  kernelSessionId: string
): Promise<{ row: RootSessionRow; deleted: boolean } | null> {
  const wsKey = typeof workspaceKey === 'string' ? workspaceKey.trim() : ''
  const kernelId = typeof kernelSessionId === 'string' ? kernelSessionId.trim() : ''
  if (!wsKey || !kernelId) return null
  try {
    const ready = await ensureWorkspaceDirectory(wsKey)
    if (!ready) {
      logger.warn('workspace session directory unavailable for including-deleted root lookup', {
        workspaceKey: wsKey,
        kernelSessionId: kernelId
      })
      return null
    }
    const result = await getClient(wsKey).execute({
      sql: `SELECT id, agent_id, agent_type, name, model, source, parent_session_id,
                   accessible_paths, workspace_key, agent_session_id, content_state,
                   deleted, sort_order, created_at, updated_at
            FROM root_sessions
            WHERE workspace_key = ? AND agent_session_id = ?
              AND parent_session_id IS NULL AND source = 'user'
            ORDER BY CASE WHEN deleted = 0 THEN 0 ELSE 1 END ASC, created_at ASC, id ASC
            LIMIT 1`,
      args: [wsKey, kernelId]
    })
    const row = result.rows[0]
    if (!row) return null
    const parsed = mapRow(row as unknown as Record<string, unknown>)
    return { row: parsed, deleted: parsed.deleted === true }
  } catch (error) {
    logger.warn('workspace session directory including-deleted root lookup failed', {
      workspaceKey: wsKey,
      kernelSessionId: kernelId,
      error: error instanceof Error ? error.message : String(error)
    })
    return null
  }
}

/**
 * 单行目录查询（含已删除墓碑行）：物理硬删幂等复删用——本地 sessions 行已删后，
 * 仍可从墓碑行（保留 agent_session_id）解析核 id。目录不可用返回 null（调用方降级）。
 */
export async function getRootSessionByIdIncludingDeleted(
  workspaceKey: string,
  id: string
): Promise<RootSessionRow | null> {
  if (!workspaceKey || !id) return null
  const ready = await ensureWorkspaceDirectory(workspaceKey)
  if (!ready) return null
  try {
    const result = await getClient(workspaceKey).execute({
      sql: `SELECT id, agent_id, agent_type, name, model, source, parent_session_id,
                   accessible_paths, workspace_key, agent_session_id, content_state,
                   deleted, sort_order, created_at, updated_at
            FROM root_sessions
            WHERE workspace_key = ? AND id = ?
            LIMIT 1`,
      args: [workspaceKey, id]
    })
    const row = result.rows[0]
    return row ? mapRow(row as unknown as Record<string, unknown>) : null
  } catch (error) {
    logger.warn('workspace session directory read (including deleted) failed', {
      workspaceKey,
      id,
      error: error instanceof Error ? error.message : String(error)
    })
    return null
  }
}

/**
 * 单行目录查询（内容面 getSession 回退用）：按 workspace + id 取一行（含 archived 行；
 * 由调用方判断 agent_session_id 是否可打开）。目录不可用抛错。
 */
export async function getRootSessionById(workspaceKey: string, id: string): Promise<RootSessionRow | null> {
  if (!workspaceKey || !id) return null
  const ready = await ensureWorkspaceDirectory(workspaceKey)
  if (!ready) throw new Error('workspace session directory unavailable')
  const result = await getClient(workspaceKey).execute({
    sql: `SELECT id, agent_id, agent_type, name, model, source, parent_session_id,
                 accessible_paths, workspace_key, agent_session_id, content_state,
                 deleted, sort_order, created_at, updated_at
          FROM root_sessions
          WHERE workspace_key = ? AND id = ? AND deleted = 0
          LIMIT 1`,
    args: [workspaceKey, id]
  })
  const row = result.rows[0]
  return row ? mapRow(row as unknown as Record<string, unknown>) : null
}

/**
 * 流式迁移旧 `.jsonl`（不 readFile 全量）。只迁根 user 且 model 非空、非 deleted 行；
 * 完成后把旧文件重命名为 `.jsonl.legacy-20261116`（保留不删）。
 *
 * 迁移期间遇到 deadline → 立即停止且**不归档**（避免把半迁移文件当完成）。
 */
export async function migrateLegacyJsonl(
  workspaceKey: string,
  options: { deadlineMs?: number; batchSize?: number } = {}
): Promise<LegacyMigrationResult> {
  const jsonlPath = workspaceLegacyJsonlPath(workspaceKey)
  const empty: LegacyMigrationResult = { scanned: 0, migrated: 0, archivedTo: null, deadlineHit: false }
  if (!fs.existsSync(jsonlPath)) return empty

  const ready = await ensureWorkspaceDirectory(workspaceKey)
  if (!ready) throw new Error('workspace session directory unavailable')

  const deadlineMs = options.deadlineMs ?? 120_000
  const batchSize = Math.max(1, Math.min(2000, options.batchSize ?? 500))
  const startedAt = Date.now()

  let scanned = 0
  let migrated = 0
  let deadlineHit = false
  let batch: RootSessionRow[] = []

  const stream = fs.createReadStream(jsonlPath, { encoding: 'utf-8' })
  const reader = readline.createInterface({ input: stream, crlfDelay: Infinity })
  try {
    for await (const rawLine of reader) {
      scanned++
      if (Date.now() - startedAt > deadlineMs) {
        deadlineHit = true
        break
      }
      const line = rawLine.trim()
      if (line === '') continue
      let parsed: Record<string, unknown>
      try {
        parsed = JSON.parse(line) as Record<string, unknown>
      } catch {
        continue // 半行容错（并发写截断）
      }
      if (parsed.deleted === true) continue
      if (parsed.parent_session_id != null) continue
      if (parsed.source !== 'user') continue
      if (typeof parsed.model !== 'string' || parsed.model === '') continue
      if (typeof parsed.id !== 'string' || parsed.id === '') continue
      if (isMirrorRow(parsed.configuration)) continue
      batch.push({
        id: parsed.id,
        agent_id: String(parsed.agent_id ?? ''),
        agent_type: String(parsed.agent_type ?? ''),
        name: String(parsed.name ?? ''),
        model: parsed.model,
        source: 'user',
        parent_session_id: null,
        accessible_paths: parsePaths(parsed.accessible_paths),
        workspace_key: workspaceKey,
        agent_session_id:
          typeof parsed.agent_session_id === 'string' && parsed.agent_session_id.trim() !== ''
            ? parsed.agent_session_id
            : null,
        content_state:
          typeof parsed.agent_session_id === 'string' && parsed.agent_session_id.trim() !== ''
            ? 'available'
            : 'archived',
        created_at: String(parsed.created_at ?? ''),
        updated_at: String(parsed.updated_at ?? '')
      })
      if (batch.length >= batchSize) {
        if (await upsertRootSessions(workspaceKey, batch)) migrated += batch.length
        batch = []
      }
    }
    if (!deadlineHit && batch.length > 0) {
      if (await upsertRootSessions(workspaceKey, batch)) migrated += batch.length
      batch = []
    }
  } finally {
    reader.close()
    stream.destroy()
  }

  let archivedTo: string | null = null
  if (!deadlineHit) {
    archivedTo = archiveLegacyJsonl(jsonlPath)
  } else {
    logger.warn('workspace session directory legacy migration hit deadline; jsonl not archived', {
      workspaceKey,
      scanned,
      migrated,
      deadlineMs
    })
  }

  return { scanned, migrated, archivedTo, deadlineHit }
}

function archiveLegacyJsonl(jsonlPath: string): string | null {
  const baseTarget = `${jsonlPath}${LEGACY_JSONL_ARCHIVE_SUFFIX}`
  try {
    let target = baseTarget
    let suffix = 1
    while (fs.existsSync(target)) {
      target = `${baseTarget}.${suffix}`
      suffix++
    }
    fs.renameSync(jsonlPath, target)
    return target
  } catch (error) {
    logger.warn('workspace session directory legacy jsonl archive failed', {
      jsonlPath,
      error: error instanceof Error ? error.message : String(error)
    })
    return null
  }
}

/** 测试隔离：关闭并清空所有 client / readiness 标记。 */
export function closeWorkspaceDirectoryClientsForTests(): void {
  for (const key of Array.from(clients.keys())) closeClient(key)
  readyPromises.clear()
}

export const resetWorkspaceDirectoryForTests = closeWorkspaceDirectoryClientsForTests
