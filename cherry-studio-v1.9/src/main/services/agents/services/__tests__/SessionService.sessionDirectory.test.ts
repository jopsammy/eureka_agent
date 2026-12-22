/**
 * 2026-11-16 会话目录架构：SessionService 集成测试（目录单源分页 + hydration + 写面）。
 *
 * harness 口径沿用 SessionService.e62.test.ts：drizzle 链上捕获 SQL 条件 →
 * SQLiteSyncDialect 编译 → 真 node:SQLite 内存库求值；目录侧用真实临时 workspace +
 * 真实 libsql（<workspace>/.eureka/sessions.index.db）。撤销 main.setup.ts 对
 * node:fs / node:os / node:path 的全局 mock，断言对象 = 真实磁盘目录库。
 *
 * 断言（B 组）：
 * 9) 默认 workspace list 走目录分页 + 本地 hydration / 远端摘要；
 * 9b) 默认 workspace 视图 = workspace 级根列表（不按 agentId 过滤；其他/旧 agent 可见）；
 * 10) offset 分页（25 行 → 两页不重叠）；
 * 11) 目录失败回退本地 DB 分页（不抛）；
 * 12) createSession 写目录（source user / parent null）；mirror 配置不写目录；
 * 13) updateSession 改名刷新目录 / 搬仓旧 tombstone + 新 upsert；
 * 14) deleteSession 目录 tombstone；
 * 15) registerChildSession 不写目录；registerKernelMirrorSession 无 workspace 归属时不写（root fork 写目录见 15b）；
 * 16) 250k 行旧 JSONL 不参与 list 热路径（一页返回、total 由 3 行 backfill 构成、<10s）；
 * 17) 加分：DataMigrationService data_0009 索引存在。
 */
import { afterAll, afterEach, describe, expect, it, vi } from 'vitest'

vi.unmock('node:fs')
vi.unmock('node:os')
vi.unmock('node:path')

vi.mock('@main/apiServer/services/mcp', () => ({
  mcpApiService: {
    getServerInfo: vi.fn()
  }
}))

vi.mock('@main/apiServer/utils', () => ({
  validateModelId: vi.fn()
}))

vi.mock('d:/eureka_agent/cherry-studio-v1.9/src/main/apiServer/utils/index.ts', () => ({
  validateModelId: vi.fn()
}))

vi.mock('d:/eureka_agent/cherry-studio-v1.9/src/main/apiServer/utils/mcp.ts', () => ({
  createMcpServerForTransport: vi.fn(),
  getMCPServersFromRedux: vi.fn(() => [])
}))

vi.mock('d:/eureka_agent/cherry-studio-v1.9/src/main/apiServer/services/mcp.ts', () => ({
  mcpApiService: { getServerInfo: vi.fn() }
}))

vi.mock('@main/utils', () => ({
  getDataPath: vi.fn(() => '/mock/data')
}))

vi.mock('@main/utils/markdownParser', () => ({
  parsePluginMetadata: vi.fn()
}))

vi.mock('electron', () => ({
  app: {
    getPath: vi.fn(() => '/tmp'),
    getAppPath: vi.fn(() => '/app')
  },
  BrowserWindow: vi.fn(),
  dialog: {},
  ipcMain: { handle: vi.fn(), on: vi.fn(), removeHandler: vi.fn() },
  nativeTheme: {
    on: vi.fn(),
    themeSource: 'system',
    shouldUseDarkColors: false
  },
  screen: {},
  session: {},
  shell: {}
}))

vi.mock('@electron-toolkit/utils', () => ({
  is: {
    dev: true,
    macOS: false,
    windows: false,
    linux: true
  }
}))

vi.mock('d:/eureka_agent/cherry-studio-v1.9/src/main/services/LoggerService.ts', () => ({
  loggerService: {
    withContext: () => ({ info: vi.fn(), error: vi.fn(), warn: vi.fn(), debug: vi.fn(), silly: vi.fn() })
  }
}))

import * as fs from 'node:fs'
import * as os from 'node:os'
import * as path from 'node:path'
import { DatabaseSync } from 'node:sqlite'
import { createClient as createLibsqlClient } from '@libsql/client'
import { SQL } from 'drizzle-orm'
import { SQLiteSyncDialect } from 'drizzle-orm/sqlite-core'
import { drizzle } from 'drizzle-orm/libsql'

import { agentsTable, channelsTable, sessionMessagesTable, sessionsTable, taskRunLogsTable } from '../../database/schema'
import * as migrationSchema from '../../database/schema'
import { DataMigrationService } from '../../database/DataMigrationService'
import {
  closeWorkspaceDirectoryClientsForTests,
  ensureWorkspaceDirectory,
  kernelMirrorCherryId,
  listRootSessions,
  reorderRootSessions,
  tombstoneRootSession,
  upsertRootSession,
  upsertRootSessions,
  workspaceDirectoryPath,
  type RootSessionRow
} from '../workspaceSessionDirectory'
import { workspaceKeyOf } from '../workspaceKey'
import { SessionService } from '../SessionService'

const dialect = new SQLiteSyncDialect({})

type Row = Record<string, unknown>

/**
 * 真 SQLite 内存库 + drizzle 链契约 harness（e62 同款；增补 name/model/description
 * 承载能力，供目录 hydration 断言使用）。
 */
function makeRealSqliteHarness() {
  const db = new DatabaseSync(':memory:')
  db.exec(`CREATE TABLE sessions (
    id TEXT PRIMARY KEY,
    agent_type TEXT,
    agent_id TEXT,
    name TEXT,
    description TEXT,
    model TEXT,
    plan_model TEXT,
    small_model TEXT,
    instructions TEXT,
    mcps TEXT,
    allowed_tools TEXT,
    agent_session_id TEXT UNIQUE,
    parent_session_id TEXT,
    accessible_paths TEXT,
    source TEXT,
    workspace_key TEXT,
    configuration TEXT,
    sort_order INTEGER DEFAULT 0,
    created_at TEXT,
    updated_at TEXT
  )`)
  db.exec(`CREATE TABLE agents (
    id TEXT PRIMARY KEY,
    type TEXT,
    accessible_paths TEXT,
    deleted_at TEXT
  )`)
  db.exec(`CREATE TABLE channels (
    id TEXT PRIMARY KEY,
    session_id TEXT
  )`)
  db.exec(`CREATE TABLE task_run_logs (
    id INTEGER PRIMARY KEY,
    session_id TEXT
  )`)
  db.exec(`CREATE TABLE session_messages (
    id INTEGER PRIMARY KEY,
    session_id TEXT
  )`)

  const TABLE_NAMES: Map<object, string> = new Map<object, string>([
    [agentsTable as object, 'agents'],
    [channelsTable as object, 'channels'],
    [sessionMessagesTable as object, 'session_messages'],
    [sessionsTable as object, 'sessions'],
    [taskRunLogsTable as object, 'task_run_logs']
  ])
  const resolveTable = (table: unknown): string => TABLE_NAMES.get(table as object) ?? 'sessions'

  const rowsWhere = (table: unknown, cond: unknown): Row[] => {
    const tableName = resolveTable(table)
    if (cond === undefined) return db.prepare(`SELECT * FROM ${tableName}`).all() as Row[]
    const q = dialect.sqlToQuery(cond as never)
    return db.prepare(`SELECT * FROM ${tableName} WHERE ${q.sql}`).all(...(q.params as never[])) as Row[]
  }

  const makeThenable = (produce: () => unknown) => {
    const p = Promise.resolve(produce())
    const shell: Record<string, unknown> = {
      then: (onF: unknown, onR: unknown) => p.then(onF as never, onR as never),
      orderBy: () => shell,
      limit: () => shell,
      offset: () => shell
    }
    return shell
  }

  const database = {
    select:
      (fields?: Record<string, unknown>) =>
      ({
        from:
          (table: unknown) =>
          ({
            ...(() => {
              const thenable = makeThenable(() =>
                !!fields && 'count' in fields
                  ? [{ count: rowsWhere(table, undefined).length }]
                  : rowsWhere(table, undefined)
              )
              const obj: Record<string, unknown> = {}
              for (const key of ['then', 'orderBy', 'limit', 'offset'] as const) {
                obj[key] = thenable[key]
              }
              return obj
            })(),
            where: (cond?: unknown) => {
              const isCount = !!fields && 'count' in fields
              return makeThenable(() => (isCount ? [{ count: rowsWhere(table, cond).length }] : rowsWhere(table, cond)))
            }
          })
      }),
    insert:
      (table: unknown) =>
      ({ values: async (row: Row) => {
        const tableName = resolveTable(table)
        const cols = Object.keys(row)
        db.prepare(`INSERT INTO ${tableName} (${cols.join(', ')}) VALUES (${cols.map(() => '?').join(', ')})`).run(
          ...cols.map((c) => row[c] as never)
        )
      } }),
    update:
      (table: unknown) =>
      ({ set: (s: Row) => ({ where: async (cond: unknown) => {
        const tableName = resolveTable(table)
        const q = dialect.sqlToQuery(cond as never)
        const toSnake = (k: string): string => k.replace(/([a-z0-9])([A-Z])/g, '$1_$2').toLowerCase()
        const setFragments: string[] = []
        const setParams: unknown[] = []
        for (const [k, v] of Object.entries(s)) {
          if (v instanceof SQL) {
            const inner = dialect.sqlToQuery(v)
            setFragments.push(`${toSnake(k)} = (${inner.sql})`)
            setParams.push(...inner.params)
          } else {
            setFragments.push(`${toSnake(k)} = ?`)
            setParams.push(v)
          }
        }
        db.prepare(`UPDATE ${tableName} SET ${setFragments.join(', ')} WHERE ${q.sql}`).run(
          ...([...setParams, ...q.params] as never[])
        )
      } }) }),
    delete:
      (table: unknown) =>
      ({ where: async (cond: unknown) => {
        const tableName = resolveTable(table)
        const q = dialect.sqlToQuery(cond as never)
        const r = db.prepare(`DELETE FROM ${tableName} WHERE ${q.sql}`).run(...(q.params as never[]))
        return { rowsAffected: Number(r.changes) }
      } }),
    transaction: async (fn: (tx: unknown) => Promise<unknown>) => fn(database),
    run: async (query: unknown) => {
      const q = dialect.sqlToQuery(query as never)
      db.exec(q.sql)
    }
  }

  const insertSession = (row: Row) => {
    const accessiblePaths =
      typeof row.accessible_paths === 'string'
        ? row.accessible_paths
        : JSON.stringify(Array.isArray(row.accessible_paths) ? row.accessible_paths : [])
    db.prepare(
      `INSERT INTO sessions (id, agent_type, agent_id, name, description, model, instructions, agent_session_id, parent_session_id, accessible_paths, source, workspace_key, configuration, sort_order, created_at, updated_at)
       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)`
    ).run(
      row.id as never,
      (row.agent_type ?? 'eureka') as never,
      (row.agent_id ?? 'agent-a') as never,
      (row.name ?? row.id) as never,
      (row.description ?? null) as never,
      (row.model ?? '') as never,
      (row.instructions ?? null) as never,
      (row.agent_session_id ?? null) as never,
      (row.parent_session_id ?? null) as never,
      accessiblePaths as never,
      (row.source ?? null) as never,
      (row.workspace_key ?? null) as never,
      (row.configuration ?? null) as never,
      (row.created_at ?? '2026-10-02T00:00:00.000Z') as never,
      (row.updated_at ?? '2026-10-02T00:00:00.000Z') as never
    )
  }

  const getSession = (id: string): Row | undefined =>
    db.prepare('SELECT * FROM sessions WHERE id = ?').get(id) as Row | undefined

  const seedAgent = (agentId: string, accessiblePaths: string[]): void => {
    void (database as { insert: (t: unknown) => { values: (r: Row) => Promise<void> } })
      .insert(agentsTable)
      .values({
        id: agentId,
        type: 'eureka',
        accessible_paths: JSON.stringify(accessiblePaths),
        deleted_at: null
      })
  }

  return { database, insertSession, getSession, seedAgent, db }
}

const tempDirs: string[] = []

const makeWorkspace = (label: string): string => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), `ssd-${label}-`))
  tempDirs.push(dir)
  return dir
}

const dirRow = (id: string, overrides: Partial<RootSessionRow> = {}): RootSessionRow => ({
  id,
  agent_id: 'agent-a',
  agent_type: 'eureka',
  name: id,
  model: 'deepseek-flash',
  source: 'user',
  parent_session_id: null,
  accessible_paths: [],
  workspace_key: null,
  created_at: '2026-02-01T00:00:00.000Z',
  updated_at: '2026-02-01T00:00:00.000Z',
  ...overrides
})

const isoAt = (index: number): string =>
  new Date(Date.UTC(2026, 0, 1, 0, 0, 0) + index * 1000).toISOString()

/** 直接写入目录行（绕过写路径守卫，模拟历史污染/竞态产物）。 */
const rawInsertDirectoryRow = async (
  workspaceKey: string,
  row: Omit<RootSessionRow, 'deleted'> & { deleted?: number | boolean }
): Promise<void> => {
  await ensureWorkspaceDirectory(workspaceKey)
  const client = createLibsqlClient({ url: `file:${workspaceDirectoryPath(workspaceKey)}` })
  try {
    await client.execute({
      sql: `INSERT INTO root_sessions (
        id, agent_id, agent_type, name, model, source, parent_session_id,
        accessible_paths, workspace_key, agent_session_id, content_state, deleted, sort_order, created_at, updated_at
      ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
      args: [
        row.id,
        row.agent_id,
        row.agent_type,
        row.name,
        row.model,
        row.source ?? 'user',
        row.parent_session_id ?? null,
        JSON.stringify(Array.isArray(row.accessible_paths) ? row.accessible_paths : []),
        workspaceKey,
        row.agent_session_id ?? null,
        row.content_state ?? 'available',
        row.deleted === true ? 1 : Number(row.deleted ?? 0),
        row.sort_order ?? 0,
        row.created_at,
        row.updated_at
      ]
    })
  } finally {
    client.close()
  }
}

/**
 * libsql（@libsql/client local file）在 vitest 环境下 close() 后文件句柄仍锁到
 * worker 进程退出（实测：进程内异步重试 3s 仍 EPERM；独立 node 进程同代码可释放）。
 * 因此 afterEach 只做一次 best-effort 删除，未删掉的目录在文件结束时汇总告知；
 * 这是测试环境限制（D-T3 夹具），不作为产品断言。
 */
const leftoverDirs: string[] = []

const cleanupTempDirs = async (): Promise<void> => {
  closeWorkspaceDirectoryClientsForTests()
  for (const dir of tempDirs.splice(0, tempDirs.length)) {
    try {
      fs.rmSync(dir, { recursive: true, force: true, maxRetries: 0 })
    } catch {
      leftoverDirs.push(dir)
    }
  }
}

afterEach(async () => {
  vi.restoreAllMocks()
  await cleanupTempDirs()
})

afterAll(() => {
  if (leftoverDirs.length > 0) {
    console.info(
      `[SessionService.sessionDirectory.test cleanup] ${leftoverDirs.length} temp dir(s) retained ` +
        '(libsql file handles release only at worker exit): ' +
        leftoverDirs.join(', ')
    )
  }
})

const service = SessionService.getInstance()

describe('目录单源列表 / 分页 / 回退（9 / 10 / 11）', () => {
  it('9) 默认 workspace list：本地 2 行 hydration + 目录远端 1 行摘要，total=3', async () => {
    const ws = makeWorkspace('list')
    const key = workspaceKeyOf(ws)
    const { database, insertSession } = makeRealSqliteHarness()
    insertSession({
      id: 'session-local-1',
      workspace_key: key,
      source: 'user',
      name: 'local-one',
      description: 'local-desc-1',
      model: 'deepseek-flash',
      created_at: isoAt(1)
    })
    insertSession({
      id: 'session-local-2',
      workspace_key: key,
      source: 'user',
      name: 'local-two',
      description: 'local-desc-2',
      model: 'deepseek-flash',
      created_at: isoAt(2)
    })
    await upsertRootSession(
      key,
      dirRow('session-remote-1', { name: 'remote-one', workspace_key: key, created_at: isoAt(500) })
    )

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const { sessions, total } = await service.listSessions('agent-a', { workspaceKey: key, limit: 20, offset: 0 })

    expect(total).toBe(3)
    expect(sessions).toHaveLength(3)
    const byId = new Map(sessions.map((session) => [session.id, session]))
    expect([...byId.keys()].sort()).toEqual(['session-local-1', 'session-local-2', 'session-remote-1'])

    // 本地行：经本地 DB hydration（description/name/model 保留）
    expect(byId.get('session-local-1')?.name).toBe('local-one')
    expect(byId.get('session-local-1')?.description).toBe('local-desc-1')
    expect(byId.get('session-local-1')?.model).toBe('deepseek-flash')
    expect(byId.get('session-local-2')?.description).toBe('local-desc-2')

    // 远端行：本地无行 → 摘要（name/model 来自目录，description 不合成）
    expect(byId.get('session-remote-1')?.name).toBe('remote-one')
    expect(byId.get('session-remote-1')?.model).toBe('deepseek-flash')
    expect(byId.get('session-remote-1')?.description).toBeUndefined()

    // 目录排序 created_at DESC：远端（2026-02）在首位
    expect(sessions[0].id).toBe('session-remote-1')
  })

  it('9b) workspace 级列表：不按 agentId 过滤（其他/旧 agent 根可见，agent_id 不被重写）', async () => {
    const ws = makeWorkspace('workspace-level')
    const key = workspaceKeyOf(ws)
    const { database, insertSession } = makeRealSqliteHarness()
    insertSession({
      id: 'session-a-1',
      agent_id: 'agent-a',
      workspace_key: key,
      source: 'user',
      name: 'a-one',
      created_at: isoAt(1)
    })
    insertSession({
      id: 'session-b-1',
      agent_id: 'agent-b',
      workspace_key: key,
      source: 'user',
      name: 'b-one',
      created_at: isoAt(2)
    })
    insertSession({
      id: 'session-old-1',
      agent_id: 'agent-old',
      workspace_key: key,
      source: 'user',
      name: 'old-one',
      created_at: isoAt(3)
    })
    await upsertRootSession(
      key,
      dirRow('session-b-remote', {
        agent_id: 'agent-b',
        name: 'b-remote',
        workspace_key: key,
        created_at: isoAt(4)
      })
    )

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    // 红归因锚：旧实现把 agentId 传进 listRootSessions → agent-b/agent-old 行缺席、total=1。
    const { sessions, total } = await service.listSessions('agent-a', { workspaceKey: key, limit: 20, offset: 0 })

    expect(total).toBe(4)
    expect(sessions).toHaveLength(4)
    const byId = new Map(sessions.map((session) => [session.id, session]))
    expect(byId.has('session-a-1')).toBe(true)
    expect(byId.has('session-b-1')).toBe(true)
    expect(byId.has('session-old-1')).toBe(true)
    expect(byId.has('session-b-remote')).toBe(true)
    // 原始 agent_id 保留（不得伪造成当前 agent-a）
    expect(byId.get('session-b-1')?.agent_id).toBe('agent-b')
    expect(byId.get('session-old-1')?.agent_id).toBe('agent-old')
    expect(byId.get('session-b-remote')?.agent_id).toBe('agent-b')
    // 本地行仍 hydration；远端摘要仍可读
    expect(byId.get('session-b-1')?.name).toBe('b-one')
    expect(byId.get('session-b-remote')?.name).toBe('b-remote')
  })

  it('10) offset 分页：目录 25 行 → limit 10 两页不重叠，total=25', async () => {
    const ws = makeWorkspace('offset')
    const key = workspaceKeyOf(ws)
    const { database } = makeRealSqliteHarness()
    const rows: RootSessionRow[] = []
    for (let i = 1; i <= 25; i++) {
      rows.push(dirRow(`p-${String(i).padStart(2, '0')}`, { created_at: isoAt(i), updated_at: isoAt(i) }))
    }
    await upsertRootSessions(key, rows)

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const page1 = await service.listSessions('agent-a', { workspaceKey: key, limit: 10, offset: 0 })
    const page2 = await service.listSessions('agent-a', { workspaceKey: key, limit: 10, offset: 10 })

    expect(page1.total).toBe(25)
    expect(page2.total).toBe(25)
    expect(page1.sessions).toHaveLength(10)
    expect(page2.sessions).toHaveLength(10)
    const ids1 = new Set(page1.sessions.map((session) => session.id))
    expect(page2.sessions.every((session) => !ids1.has(session.id))).toBe(true)
  })

  it('11) 目录失败回退：workspaceKey 指向普通文件 → 不抛，返回本地 DB 分页', async () => {
    const ws = makeWorkspace('fallback')
    const plainFile = path.join(ws, 'plain-file.txt')
    fs.writeFileSync(plainFile, 'not a directory', 'utf-8')
    const key = workspaceKeyOf(plainFile)

    const { database, insertSession } = makeRealSqliteHarness()
    insertSession({ id: 'session-fb-1', workspace_key: key, source: 'user', name: 'fb-1', created_at: isoAt(1) })
    insertSession({ id: 'session-fb-2', workspace_key: key, source: 'user', name: 'fb-2', created_at: isoAt(2) })

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const { sessions, total } = await service.listSessions('agent-a', { workspaceKey: key, limit: 20, offset: 0 })
    expect(total).toBe(2)
    expect(sessions.map((session) => session.id).sort()).toEqual(['session-fb-1', 'session-fb-2'])
  })

  it('11b) backfill 仅纳入归属本仓的 NULL 行（按 accessible_paths 派生）；无归属 / 异仓 / 普通 NULL / 子镜像不放行', async () => {
    // 2026-12-17 人类裁决（左侧会话栏按当前工程仓严格过滤）：推翻旧口径「NULL 根 kernel-mirror
    // 一律放宽纳入本仓」（会把属于别的仓的 NULL 旧行灌进本仓目录）。现仅接受「显式本仓行」或
    // 「尚未回填但 accessible_paths 派生归属 === 当前 workspaceKey 的 NULL 根镜像」。
    const ws = makeWorkspace('backfill-null-mirror')
    const otherWs = makeWorkspace('backfill-null-mirror-other')
    const key = workspaceKeyOf(ws)
    const { database, insertSession } = makeRealSqliteHarness()
    // 归属本仓的 NULL 根镜像（真实根会话镜像，尚未回填 workspace_key）→ 应被 backfill 收进本 workspace
    insertSession({
      id: 'session-null-root-mirror-own',
      accessible_paths: [ws],
      agent_session_id: 'ses_null_root_mirror_own',
      source: 'user',
      parent_session_id: null,
      workspace_key: null,
      configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true }),
      created_at: isoAt(2)
    })
    // 属于别的仓的 NULL 根镜像 → 不得灌进本仓目录
    insertSession({
      id: 'session-null-root-mirror-other',
      accessible_paths: [otherWs],
      agent_session_id: 'ses_null_root_mirror_other',
      source: 'user',
      parent_session_id: null,
      workspace_key: null,
      configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true }),
      created_at: isoAt(4)
    })
    // 无 accessible_paths 的 NULL 根镜像 → 无归属，不得纳入
    insertSession({
      id: 'session-null-root-mirror-no-path',
      accessible_paths: [],
      agent_session_id: 'ses_null_root_mirror_no_path',
      source: 'user',
      parent_session_id: null,
      workspace_key: null,
      configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true }),
      created_at: isoAt(5)
    })
    // 普通非镜像 NULL 行（未归属任何 workspace）→ 不得被带上
    insertSession({
      id: 'session-null-plain-user',
      agent_session_id: null,
      source: 'user',
      parent_session_id: null,
      workspace_key: null,
      configuration: null,
      created_at: isoAt(1)
    })
    // 子镜像 NULL 行（kind=governance-child）→ 不得被带上
    insertSession({
      id: 'session-null-govchild',
      agent_session_id: 'ses_null_govchild',
      source: 'user',
      parent_session_id: null,
      workspace_key: null,
      configuration: JSON.stringify({ kind: 'governance-child', mirror: true }),
      created_at: isoAt(3)
    })
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const { sessions, total } = await service.listSessions('agent-a', { workspaceKey: key, limit: 20, offset: 0 })

    expect(total).toBe(1)
    expect(sessions.map((session) => session.id)).toEqual(['session-null-root-mirror-own'])
  })
})

describe('写面：create / update / delete / 子会话登记（12 / 13 / 14 / 15）', () => {
  it('12) createSession：目录出现该根行（source=user，parent=null）', async () => {
    const ws = makeWorkspace('create')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const created = await service.createSession('agent-a', {})
    expect(created?.id).toBeTruthy()

    const { rows, total } = await listRootSessions(key)
    expect(total).toBe(1)
    expect(rows[0].id).toBe(created!.id)
    expect(rows[0].source).toBe('user')
    expect(rows[0].parent_session_id).toBeNull()
  })

  it('12b) createSession + 非根镜像配置（governance-child）：生产 helper 拦截，目录不写行', async () => {
    const ws = makeWorkspace('create-mirror')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent } = makeRealSqliteHarness()
    seedAgent('agent-mirror', [ws])
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    // 2026-11-28 语义收窄：仅「根 kernel-mirror」（kind 缺省/kernel-mirror + 无父锚）
    // 放行入目录；非根镜像（governance-child / 带父锚）仍被 rootRowFromSession 拦截。
    const created = await service.createSession('agent-mirror', {
      configuration: { kind: 'governance-child', mirror: true }
    } as never)
    expect(created?.id).toBeTruthy()

    const { rows } = await listRootSessions(key)
    expect(rows.find((row) => row.id === created!.id)).toBeUndefined()
  })

  it('12c) createSession + 根 kernel-mirror 配置（mirror=true 无父锚）：目录写入该根行', async () => {
    const ws = makeWorkspace('create-root-mirror')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent } = makeRealSqliteHarness()
    seedAgent('agent-root-mirror', [ws])
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const created = await service.createSession('agent-root-mirror', {
      configuration: { kind: 'kernel-mirror', mirror: true }
    } as never)
    expect(created?.id).toBeTruthy()

    const { rows } = await listRootSessions(key)
    expect(rows.find((row) => row.id === created!.id)).toBeDefined()
  })

  it('13) updateSession：改名刷新目录；搬仓旧仓 tombstone + 新仓有行', async () => {
    const ws1 = makeWorkspace('move-old')
    const ws2 = makeWorkspace('move-new')
    const key1 = workspaceKeyOf(ws1)
    const key2 = workspaceKeyOf(ws2)
    const { database, seedAgent } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws1])
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const created = await service.createSession('agent-a', {})
    expect(created?.id).toBeTruthy()

    await service.updateSession('agent-a', created!.id, { name: 'renamed-in-place' } as never)
    const renamed = await listRootSessions(key1)
    expect(renamed.total).toBe(1)
    expect(renamed.rows[0].name).toBe('renamed-in-place')

    await service.updateSession('agent-a', created!.id, { accessible_paths: [ws2] } as never)

    const oldDir = await listRootSessions(key1)
    expect(oldDir.total).toBe(0)
    expect(oldDir.rows).toHaveLength(0)

    const newDir = await listRootSessions(key2)
    expect(newDir.total).toBe(1)
    expect(newDir.rows[0].id).toBe(created!.id)
  })

  it('14) deleteSession：目录行被 tombstone（不再出现在 list）', async () => {
    const ws = makeWorkspace('delete')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const created = await service.createSession('agent-a', {})
    await expect(service.deleteSession('agent-a', created!.id)).resolves.toBe(true)

    const { rows, total } = await listRootSessions(key)
    expect(total).toBe(0)
    expect(rows.find((row) => row.id === created!.id)).toBeUndefined()
  })

  it('15) registerChildSession 不写目录；registerKernelMirrorSession 无 workspace 归属时不写（fork root 写目录见 15b）', async () => {
    const ws = makeWorkspace('children')
    const key = workspaceKeyOf(ws)
    const { database, insertSession, seedAgent } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    insertSession({
      id: 'session-parent-1',
      workspace_key: key,
      source: 'user',
      name: 'parent',
      model: 'deepseek-flash',
      created_at: isoAt(1)
    })
    await upsertRootSession(key, dirRow('session-parent-1', { workspace_key: key, name: 'parent' }))
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const childId = await service.registerChildSession('session-parent-1', 'ses_child_1', 'Homura', {
      kind: 'governance',
      taskSummary: '写治理锚点: cp-1'
    })
    expect(childId).toBeTruthy()

    const mirror = await service.registerKernelMirrorSession({
      kernelSessionId: 'ses_mirror_1',
      title: 'mirror-root (fork #1)',
      sourceHint: 'user',
      sessionKind: 'fork'
    })
    expect(mirror?.created).toBe(true)

    const { rows, total } = await listRootSessions(key)
    expect(total).toBe(1)
    const ids = rows.map((row) => row.id)
    expect(ids).toEqual(['session-parent-1'])
    expect(ids).not.toContain(childId)
    expect(ids).not.toContain(mirror!.cherryId)
  })
})

describe('15b) 根 kernel-mirror 出生登记（fork child）写目录；带父锚子镜像不进目录（2026-12-16 修）', () => {
  it('root kernel-mirror fork 行（source=user, parent=null, kind=kernel-mirror, mirror=true）→ 目录含该行', async () => {
    const ws = makeWorkspace('fork-root-mirror')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const mirror = await service.registerKernelMirrorSession({
      kernelSessionId: 'ses_fork_root_mirror',
      title: 'fork-child (fork #1)',
      sourceHint: 'user',
      sessionKind: 'fork'
    })
    expect(mirror?.created).toBe(true)

    const { rows, total } = await listRootSessions(key)
    expect(total).toBe(1)
    expect(rows.map((row) => row.id)).toContain(mirror!.cherryId)
  })

  it('带 parentKernelSessionId 的子镜像判断为 delegation 子行 → 不进目录', async () => {
    const ws = makeWorkspace('fork-child-mirror-kernel')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const mirror = await service.registerKernelMirrorSession({
      kernelSessionId: 'ses_child_kernel_mirror',
      parentKernelSessionId: 'ses_parent_kernel',
      title: 'child-of-kernel',
      sourceHint: 'user'
    })
    expect(mirror?.created).toBe(true)

    const { rows } = await listRootSessions(key)
    expect(rows.map((row) => row.id)).not.toContain(mirror!.cherryId)
  })

  it('带 parentCherrySessionId 的子镜像（有父行 workspace）→ 不进目录', async () => {
    const ws = makeWorkspace('fork-child-mirror-cherry')
    const key = workspaceKeyOf(ws)
    const { database, insertSession, seedAgent, db } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    insertSession({ id: 'session-parent-cherry', workspace_key: key, source: 'user' })
    // 父行继承真实 workspace（insertSession 默认 accessible_paths='[]'，此处显式置为 [ws]）
    db.prepare('UPDATE sessions SET accessible_paths = ? WHERE id = ?').run(
      JSON.stringify([ws]) as never,
      'session-parent-cherry' as never
    )
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const mirror = await service.registerKernelMirrorSession({
      kernelSessionId: 'ses_child_cherry_mirror',
      parentCherrySessionId: 'session-parent-cherry',
      title: 'child-of-cherry',
      sourceHint: 'user'
    })
    expect(mirror?.created).toBe(true)

    const { rows } = await listRootSessions(key)
    expect(rows.map((row) => row.id)).not.toContain(mirror!.cherryId)
  })
})

describe('回归：250k 行旧 JSONL 不参与 list 热路径（16）', () => {
  it(
    '16) 250,000 行 .jsonl 在场：list 只返回一页（3 行 backfill），total=3，耗时 <10000ms',
    async () => {
      const ws = makeWorkspace('legacy-hotpath')
      const key = workspaceKeyOf(ws)
      const jsonlPath = path.join(ws, '.eureka', 'sessions.index.jsonl')
      fs.mkdirSync(path.dirname(jsonlPath), { recursive: true })

      const TOTAL_LINES = 250_000
      const line = (i: number): string =>
        JSON.stringify({
          id: `legacy-${String(i).padStart(7, '0')}`,
          agent_id: 'agent-a',
          agent_type: 'eureka',
          name: `legacy-${i}`,
          model: 'deepseek-flash',
          source: 'user',
          parent_session_id: null,
          accessible_paths: [],
          workspace_key: key,
          created_at: '2026-01-01T00:00:00.000Z',
          updated_at: '2026-01-01T00:00:00.000Z'
        })

      try {
        const fd = fs.openSync(jsonlPath, 'w')
        try {
          const CHUNK = 5000
          for (let start = 0; start < TOTAL_LINES; start += CHUNK) {
            const chunk: string[] = []
            const end = Math.min(start + CHUNK, TOTAL_LINES)
            for (let i = start; i < end; i++) chunk.push(line(i))
            fs.writeSync(fd, `${chunk.join('\n')}\n`)
          }
        } finally {
          fs.closeSync(fd)
        }

        const size = fs.statSync(jsonlPath).size
        expect(size).toBeGreaterThan(15 * 1024 * 1024)

        const { database, insertSession } = makeRealSqliteHarness()
        insertSession({ id: 'session-db-1', workspace_key: key, source: 'user', name: 'db-1', created_at: isoAt(3) })
        insertSession({ id: 'session-db-2', workspace_key: key, source: 'user', name: 'db-2', created_at: isoAt(2) })
        insertSession({ id: 'session-db-3', workspace_key: key, source: 'user', name: 'db-3', created_at: isoAt(1) })
        vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

        const startedAt = Date.now()
        const { sessions, total } = await service.listSessions('agent-a', { workspaceKey: key, limit: 20, offset: 0 })
        const elapsed = Date.now() - startedAt

        expect(sessions).toHaveLength(3)
        expect(total).toBe(3)
        expect(sessions.map((session) => session.id).sort()).toEqual(['session-db-1', 'session-db-2', 'session-db-3'])
        expect(elapsed).toBeLessThan(10_000)
      } finally {
        await cleanupTempDirs()
      }
    },
    60_000
  )
})

/**
 * 加分：data_0009 索引存在性（与 DataMigrationService.e62.test.ts 同 harness 口径）。
 * SETUP_SQL = 老库基线（sessions 尚无 parent_session_id / source / workspace_key 列）。
 */
const MIGRATION_SETUP_SQL = `
CREATE TABLE migrations (
  version INTEGER PRIMARY KEY,
  tag TEXT NOT NULL,
  executed_at INTEGER NOT NULL
);
CREATE TABLE sessions (
  id TEXT PRIMARY KEY,
  agent_type TEXT NOT NULL,
  agent_id TEXT NOT NULL,
  name TEXT NOT NULL,
  accessible_paths TEXT,
  model TEXT NOT NULL,
  configuration TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE TABLE session_messages (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  session_id TEXT NOT NULL,
  role TEXT NOT NULL,
  content TEXT NOT NULL,
  agent_session_id TEXT DEFAULT '',
  metadata TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE TABLE task_run_logs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  task_id TEXT NOT NULL,
  session_id TEXT,
  run_at TEXT NOT NULL,
  duration_ms INTEGER NOT NULL,
  status TEXT NOT NULL,
  result TEXT,
  error TEXT
);
CREATE TABLE channels (
  id TEXT PRIMARY KEY,
  type TEXT NOT NULL,
  name TEXT NOT NULL,
  session_id TEXT,
  config TEXT NOT NULL,
  is_active INTEGER NOT NULL DEFAULT 1,
  created_at INTEGER,
  updated_at INTEGER
);
`

describe('加分：data_0009 parent_session_id 索引（17）', () => {
  it('17) runDataMigrations 后 sqlite_master 存在 idx_sessions_parent_session_id', async () => {
    const client = createLibsqlClient({ url: ':memory:' })
    try {
      await client.executeMultiple(MIGRATION_SETUP_SQL)
      const db = drizzle(client, { schema: migrationSchema })
      const migrationService = new DataMigrationService(db, client)
      await migrationService.runDataMigrations()

      const indexRows = await client.execute({
        sql: "SELECT name FROM sqlite_master WHERE type = 'index' AND name = ?",
        args: ['idx_sessions_parent_session_id']
      })
      expect(indexRows.rows.map((row) => String(row.name))).toContain('idx_sessions_parent_session_id')
    } finally {
      client.close()
    }
  })
})

// ---------------------------------------------------------------------------
// 2026-11-16 内容面：getSession 目录回退 / list 透传（B 组用例 6-10）
// ---------------------------------------------------------------------------

type ContentFields = { agent_session_id?: string | null; content_state?: string | null }

const contentOf = (session: unknown): ContentFields => session as ContentFields

describe('内容面：getSession 本地命中 / 目录回退物化（6 / 7 / 8）', () => {
  it('6) 本地旧 agent 根：getSession(其它 agent) 仍能命中，保留原始 agent_id', async () => {
    const { database, insertSession } = makeRealSqliteHarness()
    insertSession({
      id: 'session-local-old',
      agent_id: 'agent-old',
      source: 'user',
      name: 'old-root',
      model: 'deepseek-flash',
      created_at: isoAt(1)
    })
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const got = await service.getSession('agent-a', 'session-local-old')
    expect(got).not.toBeNull()
    expect(got!.id).toBe('session-local-old')
    // 不按请求 agent 重写归属（本地命中保留原行）
    expect(got!.agent_id).toBe('agent-old')
  })

  it('7) 目录远端根（有 kernel id）：物化 shadow（归属请求 agent）+ 幂等不重复插入', async () => {
    const ws = makeWorkspace('dir-remote-kernel')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, getSession: getLocalRow, db } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    await upsertRootSession(
      key,
      dirRow('session-dir-k1', {
        agent_id: 'agent-b',
        agent_session_id: 'ses_K1',
        workspace_key: key,
        name: 'remote-kernel',
        created_at: isoAt(5)
      })
    )
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const countRows = (): number =>
      Number(
        (
          db.prepare('SELECT COUNT(*) AS c FROM sessions WHERE id = ?').get('session-dir-k1') as {
            c: number
          }
        ).c
      )

    const first = await service.getSession('agent-a', 'session-dir-k1')
    expect(first).not.toBeNull()
    expect(first!.id).toBe('session-dir-k1')
    // shadow 归属请求 agent（原归属保留在 configuration.originAgentId）
    expect(first!.agent_id).toBe('agent-a')
    expect(contentOf(first).agent_session_id).toBe('ses_K1')

    const raw = getLocalRow('session-dir-k1')
    expect(raw).toBeDefined()
    expect(JSON.parse(String(raw!.configuration))).toEqual({
      kind: 'directory-shadow',
      originAgentId: 'agent-b'
    })
    expect(countRows()).toBe(1)

    const second = await service.getSession('agent-a', 'session-dir-k1')
    expect(second).not.toBeNull()
    expect(second!.id).toBe('session-dir-k1')
    // 幂等：第二次命中本地 shadow，不重复插入
    expect(countRows()).toBe(1)

    // 7b) 物化后 list 仍呈现目录原始归属（originAgentId），不被请求 agent 伪造。
    const { sessions } = await service.listSessions('agent-a', { workspaceKey: key, limit: 20, offset: 0 })
    const listed = sessions.find((session) => session.id === 'session-dir-k1')
    expect(listed).toBeDefined()
    expect(listed!.agent_id).toBe('agent-b')
    expect(contentOf(listed).agent_session_id).toBe('ses_K1')
  })

  it('8) 目录远端根（无 kernel id）：getSession 返回 null（不抛），本地不新增该 id', async () => {
    const ws = makeWorkspace('dir-remote-archived')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, getSession: getLocalRow } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    await upsertRootSession(
      key,
      dirRow('session-dir-arch', {
        agent_id: 'agent-b',
        agent_session_id: null,
        workspace_key: key,
        name: 'remote-archived',
        created_at: isoAt(5)
      })
    )
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    await expect(service.getSession('agent-a', 'session-dir-arch')).resolves.toBeNull()
    expect(getLocalRow('session-dir-arch')).toBeUndefined()
  })
})

describe('内容面：list 透传 / 归档标记 / 回退（9 / 10）', () => {
  it('9) 目录远端摘要透传 agent_session_id + content_state（available / archived）', async () => {
    const ws = makeWorkspace('list-content-state')
    const key = workspaceKeyOf(ws)
    const { database } = makeRealSqliteHarness()
    await upsertRootSession(
      key,
      dirRow('session-dir-avail', {
        agent_id: 'agent-b',
        agent_session_id: 'ses_K',
        workspace_key: key,
        name: 'dir-available',
        created_at: isoAt(2)
      })
    )
    await upsertRootSession(
      key,
      dirRow('session-dir-arch', {
        agent_id: 'agent-b',
        agent_session_id: null,
        workspace_key: key,
        name: 'dir-archived',
        created_at: isoAt(1)
      })
    )
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const { sessions, total } = await service.listSessions('agent-a', {
      workspaceKey: key,
      limit: 20,
      offset: 0
    })

    expect(total).toBe(2)
    const byId = new Map(sessions.map((session) => [session.id, session]))
    expect(contentOf(byId.get('session-dir-avail')).agent_session_id).toBe('ses_K')
    expect(contentOf(byId.get('session-dir-avail')).content_state).toBe('available')
    expect(contentOf(byId.get('session-dir-arch')).agent_session_id).toBeNull()
    expect(contentOf(byId.get('session-dir-arch')).content_state).toBe('archived')
  })

  it('10) 目录失败回退本地分页不抛；includeAllSources=true 仍走本地分页（不查目录）', async () => {
    // 10a：workspaceKey 指向普通文件 → 目录不可用，安全回退本地 DB 分页
    const ws = makeWorkspace('fallback-content')
    const plainFile = path.join(ws, 'plain-file.txt')
    fs.writeFileSync(plainFile, 'not a directory', 'utf-8')
    const fallbackKey = workspaceKeyOf(plainFile)
    const fallback = makeRealSqliteHarness()
    fallback.insertSession({
      id: 'session-fb-1',
      workspace_key: fallbackKey,
      source: 'user',
      name: 'fb-1',
      created_at: isoAt(1)
    })
    fallback.insertSession({
      id: 'session-fb-2',
      workspace_key: fallbackKey,
      source: 'user',
      name: 'fb-2',
      created_at: isoAt(2)
    })
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(fallback.database as never)

    const fb = await service.listSessions('agent-a', {
      workspaceKey: fallbackKey,
      limit: 20,
      offset: 0
    })
    expect(fb.total).toBe(2)
    expect(fb.sessions.map((session) => session.id).sort()).toEqual(['session-fb-1', 'session-fb-2'])

    // 10b：includeAllSources=true → 本地逃生门（目录远端行不得进入）
    const ws2 = makeWorkspace('all-sources-content')
    const key2 = workspaceKeyOf(ws2)
    const harness2 = makeRealSqliteHarness()
    await upsertRootSession(
      key2,
      dirRow('session-dir-remote', {
        agent_id: 'agent-b',
        agent_session_id: 'ses_R',
        workspace_key: key2,
        name: 'dir-remote',
        created_at: isoAt(9)
      })
    )
    harness2.insertSession({
      id: 'session-local-gov',
      workspace_key: key2,
      source: 'governance',
      name: 'local-gov',
      created_at: isoAt(1)
    })
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(harness2.database as never)

    const all = await service.listSessions('agent-a', {
      workspaceKey: key2,
      limit: 20,
      offset: 0,
      includeAllSources: true
    })
    expect(all.total).toBe(1)
    expect(all.sessions.map((session) => session.id)).toEqual(['session-local-gov'])
    expect(all.sessions.some((session) => session.id === 'session-dir-remote')).toBe(false)
  })
})

describe('内容面：本地行也服从目录 archived / 目录 kernel 补全（11 / 12）', () => {
  it('11) 目录 archived + 本地同 id 行无 kernel id → list archived/null；getSession 返回 null', async () => {
    const ws = makeWorkspace('local-archived')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, insertSession, getSession: getLocalRow } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    await upsertRootSession(
      key,
      dirRow('session-local-arch', {
        agent_id: 'agent-b',
        agent_session_id: null,
        content_state: 'archived',
        workspace_key: key,
        created_at: isoAt(1)
      })
    )
    insertSession({
      id: 'session-local-arch',
      agent_id: 'agent-a',
      workspace_key: key,
      source: 'user',
      name: 'local-arch',
      created_at: isoAt(1)
    })
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const { sessions, total } = await service.listSessions('agent-a', {
      workspaceKey: key,
      limit: 20,
      offset: 0
    })

    // 红归因锚：旧实现「本地一律 available」→ content_state=available。
    expect(total).toBe(1)
    const row = sessions.find((session) => session.id === 'session-local-arch')
    expect(contentOf(row).content_state).toBe('archived')
    expect(contentOf(row).agent_session_id).toBeNull()

    await expect(service.getSession('agent-a', 'session-local-arch')).resolves.toBeNull()
    // 只读判定：不因 getSession 返回 null 而删除本地行。
    expect(getLocalRow('session-local-arch')).toBeDefined()
  })

  it('12) 目录 available + 本地行缺 kernel id → list 补 agent_session_id + available；getSession 落库修复', async () => {
    const ws = makeWorkspace('local-available-fill')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, insertSession } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    await upsertRootSession(
      key,
      dirRow('session-local-avail', {
        agent_id: 'agent-b',
        agent_session_id: 'ses_K_FILL',
        workspace_key: key,
        created_at: isoAt(2)
      })
    )
    insertSession({
      id: 'session-local-avail',
      agent_id: 'agent-a',
      workspace_key: key,
      source: 'user',
      name: 'local-avail',
      created_at: isoAt(2)
    })
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const { sessions } = await service.listSessions('agent-a', { workspaceKey: key, limit: 20, offset: 0 })
    const row = sessions.find((session) => session.id === 'session-local-avail')
    expect(contentOf(row).agent_session_id).toBe('ses_K_FILL')
    expect(contentOf(row).content_state).toBe('available')

    const got = await service.getSession('agent-a', 'session-local-avail')
    expect(got).not.toBeNull()
    expect(contentOf(got).agent_session_id).toBe('ses_K_FILL')
  })
})

// 2026-12-12 会话二重投影修复（变更档 20261212_模块0_会话二重投影修复.md）：
// bind 立即收敛 + 双序竞态 + 首次列表目录自愈。红先证：实现前 RED（新方法不存在/行为缺失）。
describe('会话二重投影：bind 立即收敛 + 双序竞态（A）', () => {
  it('A1) UI 行(ks 空)+镜像行(ks)+两条目录行 → bind 后本地仅 1 行、镜像目录行 tombstone、UI 目录行 ks=核 id', async () => {
    const ws = makeWorkspace('dup-bind')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, insertSession, getSession: getLocalRow } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    insertSession({
      id: 'session_ui',
      agent_id: 'agent-a',
      workspace_key: key,
      source: 'user',
      name: '真名',
      model: 'deepseek-flash',
      created_at: isoAt(1)
    })
    insertSession({
      id: 'session_mirror',
      agent_id: 'agent-a',
      workspace_key: key,
      source: 'user',
      name: 'eureka',
      model: '',
      agent_session_id: 'ses_K',
      configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true }),
      created_at: isoAt(2)
    })
    await upsertRootSession(key, dirRow('session_ui', { workspace_key: key, name: '真名', created_at: isoAt(1) }))
    await upsertRootSession(
      key,
      dirRow('session_mirror', { workspace_key: key, name: 'eureka', agent_session_id: 'ses_K', created_at: isoAt(2) })
    )
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const bound = await service.bindKernelSessionMapping('session_ui', 'ses_K')
    expect(bound).toBe(true)

    expect(getLocalRow('session_mirror')).toBeUndefined()
    expect(getLocalRow('session_ui')?.agent_session_id).toBe('ses_K')

    const { rows } = await listRootSessions(key, { limit: 200 })
    const ids = rows.map((row) => row.id)
    expect(ids).toContain('session_ui')
    expect(ids).not.toContain('session_mirror')
    expect(rows.find((row) => row.id === 'session_ui')?.agent_session_id).toBe('ses_K')
  })

  it('A2a) 出生先于 bind：镜像行 + 目录行建立 → bind 收敛（本地 1 行 / 目录仅 UI 行）', async () => {
    const ws = makeWorkspace('dup-birth-then-bind')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, insertSession, getSession: getLocalRow, db } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    insertSession({
      id: 'session_ui',
      agent_id: 'agent-a',
      workspace_key: key,
      source: 'user',
      name: '真名',
      model: 'deepseek-flash',
      created_at: isoAt(1)
    })
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    // 2026-12-22 root 根治：非 fork 的 root kernel session 不再造本地 mirror（created=false）
    const mirror = await service.registerKernelMirrorSession({ kernelSessionId: 'ses_K' })
    expect(mirror?.created).toBe(false)
    expect(mirror?.cherryId).toBe(kernelMirrorCherryId('ses_K'))
    expect(getLocalRow(mirror!.cherryId)).toBeUndefined()

    const bound = await service.bindKernelSessionMapping('session_ui', 'ses_K')
    expect(bound).toBe(true)

    const count = Number((db.prepare('SELECT COUNT(*) AS c FROM sessions').get() as { c: number }).c)
    expect(count).toBe(1)
    expect(getLocalRow('session_ui')?.agent_session_id).toBe('ses_K')

    const { rows } = await listRootSessions(key, { limit: 200 })
    expect(rows.map((row) => row.id)).toEqual(['session_ui'])
    expect(rows[0]?.agent_session_id).toBe('ses_K')
  })

  it('A2b) bind 先于出生：registerKernelMirrorSession 返回 created:false，不新增行 / 目录行', async () => {
    const ws = makeWorkspace('dup-bind-then-birth')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, insertSession, db } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    insertSession({
      id: 'session_ui',
      agent_id: 'agent-a',
      workspace_key: key,
      source: 'user',
      name: '真名',
      model: 'deepseek-flash',
      created_at: isoAt(1)
    })
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    expect(await service.bindKernelSessionMapping('session_ui', 'ses_K')).toBe(true)

    const mirror = await service.registerKernelMirrorSession({ kernelSessionId: 'ses_K' })
    expect(mirror?.created).toBe(false)
    expect(mirror?.cherryId).toBe('session_ui')

    const count = Number((db.prepare('SELECT COUNT(*) AS c FROM sessions').get() as { c: number }).c)
    expect(count).toBe(1)
    const { rows } = await listRootSessions(key, { limit: 200 })
    expect(rows.map((row) => row.id)).toEqual(['session_ui'])
  })
})

describe('会话二重投影：首次列表目录自愈（C）', () => {
  it('C1) 同 ks 重复组与陈旧 orphan tombstone；跨实例远端 / 空 ks / fork 历史镜像保留', async () => {
    const ws = makeWorkspace('dup-heal')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, insertSession } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])

    // 本地非镜像真实行 A（ks K1）+ 本地 fork 镜像行 M（ks K2，无 UI 行，须保留）
    insertSession({
      id: 'session_A',
      agent_id: 'agent-a',
      workspace_key: key,
      source: 'user',
      name: 'A',
      model: 'deepseek-flash',
      agent_session_id: 'ses_K1',
      created_at: isoAt(1)
    })
    insertSession({
      id: 'session_M',
      agent_id: 'agent-a',
      workspace_key: key,
      source: 'user',
      name: 'fork',
      model: '',
      agent_session_id: 'ses_K2',
      configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true }),
      created_at: isoAt(2)
    })

    await upsertRootSession(
      key,
      dirRow('session_A', { workspace_key: key, name: 'A', agent_session_id: 'ses_K1', created_at: isoAt(1) })
    )
    // 陈旧镜像目录行：本地镜像行已删，id 不在本地，ks 属于本地非镜像行 A
    await upsertRootSession(
      key,
      dirRow('session_B_orphan', {
        workspace_key: key,
        name: 'eureka',
        agent_session_id: 'ses_K1',
        created_at: isoAt(3)
      })
    )
    // fork 历史根镜像（本地有镜像行，无 UI 行）→ 保留
    await upsertRootSession(
      key,
      dirRow('session_M', { workspace_key: key, name: 'fork', agent_session_id: 'ses_K2', created_at: isoAt(2) })
    )
    // 跨实例远端（ks 不属于本地任何行）→ 保留
    await upsertRootSession(
      key,
      dirRow('session_remote', {
        workspace_key: key,
        name: 'remote',
        agent_session_id: 'ses_K_REMOTE',
        created_at: isoAt(4)
      })
    )
    // 空 ks 行 → 不处理
    await upsertRootSession(
      key,
      dirRow('session_empty_ks', { workspace_key: key, name: 'empty', agent_session_id: null, created_at: isoAt(5) })
    )
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    await service.listSessions('agent-a', { workspaceKey: key, limit: 50, offset: 0 })

    const { rows } = await listRootSessions(key, { limit: 200 })
    const ids = rows.map((row) => row.id)
    expect(ids).toContain('session_A')
    expect(ids).toContain('session_M')
    expect(ids).toContain('session_remote')
    expect(ids).toContain('session_empty_ks')
    expect(ids).not.toContain('session_B_orphan')
  })
})

// 2026-12-12 追加（主线程复核）：多开并行（§4.15）共享 workspace 目录时，重复组只在
// 「组内存在本地非镜像所有者」时收敛；远端行不得因本地镜像 owner 被误删（防两实例拉锯）。
describe('会话二重投影：跨实例安全（重复组仅在本地非镜像所有者时收敛）', () => {
  it('S1) 组=[本地镜像行, 远端目录行(同 ks)] → 跨实例确定性收敛：保留真实 UI 行、墓碑镜像行，本地镜像收敛到 UI id', async () => {
    const ws = makeWorkspace('dup-xinst-mirror-remote')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, insertSession, getSession: getLocalRow } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])

    // 本地仅有一个镜像行（确定性镜像 id），ks=ses_K
    const mirrorId = kernelMirrorCherryId('ses_K')
    insertSession({
      id: mirrorId,
      agent_id: 'agent-a',
      workspace_key: key,
      accessible_paths: [ws],
      source: 'user',
      name: 'fork',
      model: '',
      agent_session_id: 'ses_K',
      configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true }),
      created_at: isoAt(1)
    })
    await upsertRootSession(
      key,
      dirRow(mirrorId, {
        workspace_key: key,
        accessible_paths: [ws],
        name: 'fork',
        agent_session_id: 'ses_K',
        created_at: isoAt(1)
      })
    )
    // 另一实例的真实 UI 行（本地无对应行），同 ks
    await upsertRootSession(
      key,
      dirRow('session_remote_ui', {
        workspace_key: key,
        accessible_paths: [ws],
        name: 'other-instance',
        agent_session_id: 'ses_K',
        created_at: isoAt(2)
      })
    )
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    await service.listSessions('agent-a', { workspaceKey: key, limit: 50, offset: 0 })

    const { rows } = await listRootSessions(key, { limit: 200 })
    const ids = rows.map((row) => row.id)
    // 2026-12-22 新语义：同一 kernel 即同一会话，跨实例确定性收敛（keeper=非确定性镜像 id 的真实 UI 行）
    expect(ids).toEqual(['session_remote_ui'])
    // 本地镜像行收敛到 keeper id（保留本地数据），旧 id 消失
    expect(getLocalRow(mirrorId)).toBeUndefined()
    expect(getLocalRow('session_remote_ui')?.agent_session_id).toBe('ses_K')
  })

  it('S2) 组=[本地 UI 行(非镜像), 远端目录行(同 ks)] → 远端 tombstone（orphan 规则）、本地保留', async () => {
    const ws = makeWorkspace('dup-xinst-ui-remote')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, insertSession } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])

    insertSession({
      id: 'session_ui',
      agent_id: 'agent-a',
      workspace_key: key,
      source: 'user',
      name: '真名',
      model: 'deepseek-flash',
      agent_session_id: 'ses_K',
      created_at: isoAt(1)
    })
    await upsertRootSession(
      key,
      dirRow('session_ui', { workspace_key: key, name: '真名', agent_session_id: 'ses_K', created_at: isoAt(1) })
    )
    await upsertRootSession(
      key,
      dirRow('session_remote_stale', {
        workspace_key: key,
        name: 'stale-mirror',
        agent_session_id: 'ses_K',
        created_at: isoAt(2)
      })
    )
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    await service.listSessions('agent-a', { workspaceKey: key, limit: 50, offset: 0 })

    const { rows } = await listRootSessions(key, { limit: 200 })
    const ids = rows.map((row) => row.id)
    expect(ids).toContain('session_ui')
    expect(ids).not.toContain('session_remote_stale')
  })

  it('S3) 本地 UI + 本地镜像目录行：保留 UI、tombstone 本地镜像；二次 repair 幂等不复活', async () => {
    const ws = makeWorkspace('dup-xinst-ui-mirror')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, insertSession } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])

    insertSession({
      id: 'session_ui',
      agent_id: 'agent-a',
      workspace_key: key,
      source: 'user',
      name: '真名',
      model: 'deepseek-flash',
      agent_session_id: 'ses_K',
      created_at: isoAt(1)
    })
    // 本地镜像行（ks 为空）：目录侧镜像行仍携带 ses_K，用于验证 id→isMirror loser 判定
    insertSession({
      id: 'session_local_mirror',
      agent_id: 'agent-a',
      workspace_key: key,
      source: 'user',
      name: 'eureka',
      model: '',
      configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true }),
      created_at: isoAt(2)
    })
    await upsertRootSession(
      key,
      dirRow('session_ui', { workspace_key: key, name: '真名', agent_session_id: 'ses_K', created_at: isoAt(1) })
    )
    await upsertRootSession(
      key,
      dirRow('session_local_mirror', {
        workspace_key: key,
        name: 'eureka',
        agent_session_id: 'ses_K',
        created_at: isoAt(2)
      })
    )
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    await service.listSessions('agent-a', { workspaceKey: key, limit: 50, offset: 0 })
    let rows = (await listRootSessions(key, { limit: 200 })).rows
    expect(rows.map((row) => row.id)).toContain('session_ui')
    expect(rows.map((row) => row.id)).not.toContain('session_local_mirror')

    // 幂等：清掉「每 workspace 一次」守卫后重跑 repair，不得复活/误删 keeper
    ;(service as unknown as { directoryRepairedWorkspaces: Set<string> }).directoryRepairedWorkspaces.delete(key)
    await service.listSessions('agent-a', { workspaceKey: key, limit: 50, offset: 0 })
    rows = (await listRootSessions(key, { limit: 200 })).rows
    expect(rows.map((row) => row.id)).toContain('session_ui')
    expect(rows.map((row) => row.id)).not.toContain('session_local_mirror')
  })
})

// 2026-12-17 二次修复：reorder 目标 workspace 目录解析（显式 workspaceKey → 本地会话
// workspace_key/accessible_paths 派生 → agent 默认根），修复「写 agent 默认仓目录、
// 侧栏读当前活动会话仓目录导致重拉闪回 created_at DESC」。
describe('2026-12-17 二次修复：reorderSessions 目标 workspace 目录解析', () => {
  const seedDirs = async (key: string, ids: string[]): Promise<void> => {
    await upsertRootSessions(
      key,
      ids.map((id, index) => dirRow(id, { workspace_key: key, created_at: isoAt(index + 1), updated_at: isoAt(index + 1) }))
    )
  }

  it('R1) 显式 workspaceKey：写指定 workspace 目录而非 agent 默认目录（本地 sort_order 仍写）', async () => {
    const wsActive = makeWorkspace('reorder-explicit-active')
    const wsDefault = makeWorkspace('reorder-explicit-default')
    const keyActive = workspaceKeyOf(wsActive)
    const keyDefault = workspaceKeyOf(wsDefault)
    const { database, seedAgent, insertSession, getSession } = makeRealSqliteHarness()
    seedAgent('agent-a', [wsDefault])
    for (const [index, id] of ['s1', 's2', 's3'].entries()) {
      insertSession({
        id,
        agent_id: 'agent-a',
        workspace_key: keyActive,
        accessible_paths: [wsActive],
        source: 'user',
        name: id,
        created_at: isoAt(index + 1)
      })
    }
    await seedDirs(keyActive, ['s1', 's2', 's3'])
    await seedDirs(keyDefault, ['s1', 's2', 's3'])
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    await service.reorderSessions('agent-a', ['s1', 's3', 's2'], keyActive)

    expect((await listRootSessions(keyActive, { limit: 200 })).rows.map((row) => row.id)).toEqual([
      's1',
      's3',
      's2'
    ])
    // agent 默认仓目录未被写（保持 created_at DESC：s3,s2,s1）
    expect((await listRootSessions(keyDefault, { limit: 200 })).rows.map((row) => row.id)).toEqual([
      's3',
      's2',
      's1'
    ])
    expect(getSession('s1')?.sort_order).toBe(0)
    expect(getSession('s3')?.sort_order).toBe(1)
    expect(getSession('s2')?.sort_order).toBe(2)
  })

  it('R2) 未传 workspaceKey：按 orderedIds 本地会话 workspace_key 派生（活跃会话仓优先于 agent 默认仓）', async () => {
    const wsActive = makeWorkspace('reorder-derived-active')
    const wsDefault = makeWorkspace('reorder-derived-default')
    const keyActive = workspaceKeyOf(wsActive)
    const keyDefault = workspaceKeyOf(wsDefault)
    const { database, seedAgent, insertSession } = makeRealSqliteHarness()
    seedAgent('agent-a', [wsDefault])
    for (const [index, id] of ['s1', 's2', 's3'].entries()) {
      insertSession({
        id,
        agent_id: 'agent-a',
        workspace_key: keyActive,
        accessible_paths: [wsActive],
        source: 'user',
        name: id,
        created_at: isoAt(index + 1)
      })
    }
    await seedDirs(keyActive, ['s1', 's2', 's3'])
    await seedDirs(keyDefault, ['s1', 's2', 's3'])
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    await service.reorderSessions('agent-a', ['s1', 's3', 's2'])

    expect((await listRootSessions(keyActive, { limit: 200 })).rows.map((row) => row.id)).toEqual([
      's1',
      's3',
      's2'
    ])
    expect((await listRootSessions(keyDefault, { limit: 200 })).rows.map((row) => row.id)).toEqual([
      's3',
      's2',
      's1'
    ])
  })

  it('R2b) workspace_key 为 NULL 时由 accessible_paths 派生活跃会话仓', async () => {
    const wsActive = makeWorkspace('reorder-derived-paths-active')
    const wsDefault = makeWorkspace('reorder-derived-paths-default')
    const keyActive = workspaceKeyOf(wsActive)
    const keyDefault = workspaceKeyOf(wsDefault)
    const { database, seedAgent, insertSession } = makeRealSqliteHarness()
    seedAgent('agent-a', [wsDefault])
    for (const [index, id] of ['s1', 's2'].entries()) {
      insertSession({
        id,
        agent_id: 'agent-a',
        workspace_key: null,
        accessible_paths: [wsActive],
        source: 'user',
        name: id,
        created_at: isoAt(index + 1)
      })
    }
    await seedDirs(keyActive, ['s1', 's2'])
    await seedDirs(keyDefault, ['s1', 's2'])
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    await service.reorderSessions('agent-a', ['s1', 's2'])

    expect((await listRootSessions(keyActive, { limit: 200 })).rows.map((row) => row.id)).toEqual(['s1', 's2'])
    expect((await listRootSessions(keyDefault, { limit: 200 })).rows.map((row) => row.id)).toEqual(['s2', 's1'])
  })

  it('R3) 本地会话全部无 workspace_key/accessible_paths → 回退 agent 默认仓', async () => {
    const wsDefault = makeWorkspace('reorder-fallback-default')
    const keyDefault = workspaceKeyOf(wsDefault)
    const { database, seedAgent, insertSession } = makeRealSqliteHarness()
    seedAgent('agent-a', [wsDefault])
    for (const [index, id] of ['s1', 's2'].entries()) {
      insertSession({
        id,
        agent_id: 'agent-a',
        workspace_key: null,
        accessible_paths: [],
        source: 'user',
        name: id,
        created_at: isoAt(index + 1)
      })
    }
    await seedDirs(keyDefault, ['s1', 's2'])
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    await service.reorderSessions('agent-a', ['s1', 's2'])

    expect((await listRootSessions(keyDefault, { limit: 200 })).rows.map((row) => row.id)).toEqual(['s1', 's2'])
  })

  it('R4) 混合多仓：确定性取 orderedIds 顺序中首个非空 workspace_key', async () => {
    const wsA = makeWorkspace('reorder-mixed-a')
    const wsB = makeWorkspace('reorder-mixed-b')
    const keyA = workspaceKeyOf(wsA)
    const keyB = workspaceKeyOf(wsB)
    const { database, seedAgent, insertSession } = makeRealSqliteHarness()
    seedAgent('agent-a', [wsA])
    insertSession({
      id: 'sA',
      agent_id: 'agent-a',
      workspace_key: keyA,
      accessible_paths: [wsA],
      source: 'user',
      name: 'sA',
      created_at: isoAt(1)
    })
    insertSession({
      id: 'sB',
      agent_id: 'agent-a',
      workspace_key: keyB,
      accessible_paths: [wsB],
      source: 'user',
      name: 'sB',
      created_at: isoAt(2)
    })
    // 默认目录序 sA,sB（sA 更新）；首个非空为 sB → 写 keyB 为 sB,sA；keyA 保持 sA,sB
    await upsertRootSessions(keyA, [
      dirRow('sA', { workspace_key: keyA, created_at: isoAt(2), updated_at: isoAt(2) }),
      dirRow('sB', { workspace_key: keyA, created_at: isoAt(1), updated_at: isoAt(1) })
    ])
    await upsertRootSessions(keyB, [
      dirRow('sA', { workspace_key: keyB, created_at: isoAt(2), updated_at: isoAt(2) }),
      dirRow('sB', { workspace_key: keyB, created_at: isoAt(1), updated_at: isoAt(1) })
    ])
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    await service.reorderSessions('agent-a', ['sB', 'sA'])
    expect((await listRootSessions(keyB, { limit: 200 })).rows.map((row) => row.id)).toEqual(['sB', 'sA'])
    expect((await listRootSessions(keyA, { limit: 200 })).rows.map((row) => row.id)).toEqual(['sA', 'sB'])

    // 反向：先把 keyA 摆成 sB,sA；首个非空为 sA → 写 keyA 为 sA,sB；keyB 保持 sB,sA
    await reorderRootSessions(keyA, ['sB', 'sA'])
    await service.reorderSessions('agent-a', ['sA', 'sB'])
    expect((await listRootSessions(keyA, { limit: 200 })).rows.map((row) => row.id)).toEqual(['sA', 'sB'])
    expect((await listRootSessions(keyB, { limit: 200 })).rows.map((row) => row.id)).toEqual(['sB', 'sA'])
  })

  it('R5) 显式 workspaceKey 与本地有效归属不一致 → warn 并回退派生解析（不写错仓）', async () => {
    const wsActive = makeWorkspace('reorder-mismatch-active')
    const wsExplicit = makeWorkspace('reorder-mismatch-explicit')
    const keyActive = workspaceKeyOf(wsActive)
    const keyExplicit = workspaceKeyOf(wsExplicit)
    const { database, seedAgent, insertSession } = makeRealSqliteHarness()
    seedAgent('agent-a', [wsExplicit])
    for (const [index, id] of ['s1', 's2'].entries()) {
      insertSession({
        id,
        agent_id: 'agent-a',
        workspace_key: keyActive,
        accessible_paths: [wsActive],
        source: 'user',
        name: id,
        created_at: isoAt(index + 1)
      })
    }
    await seedDirs(keyActive, ['s1', 's2'])
    await seedDirs(keyExplicit, ['s1', 's2'])
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    // 显式 keyExplicit 不在本地 orderedIds 有效归属 [keyActive] 中 → 回退 keyActive
    await service.reorderSessions('agent-a', ['s1', 's2'], keyExplicit)

    expect((await listRootSessions(keyActive, { limit: 200 })).rows.map((row) => row.id)).toEqual(['s1', 's2'])
    // 错仓（显式传入）目录保持原序 s2,s1，未被写入
    expect((await listRootSessions(keyExplicit, { limit: 200 })).rows.map((row) => row.id)).toEqual(['s2', 's1'])
  })
})

describe('新会话搬仓误归档修复（2026-12-18）', () => {
  it('M1) 空 kernel id 新会话搬仓往返保持 available（目录 + 列表）', async () => {
    const ws1 = makeWorkspace('migrate-avail-a')
    const ws2 = makeWorkspace('migrate-avail-b')
    const key1 = workspaceKeyOf(ws1)
    const key2 = workspaceKeyOf(ws2)
    const { database, seedAgent } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws1])
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const created = await service.createSession('agent-a', {})
    expect(created?.id).toBeTruthy()
    expect((await listRootSessions(key1)).rows.find((row) => row.id === created!.id)?.content_state).toBe('available')

    await service.updateSession('agent-a', created!.id, { accessible_paths: [ws2] } as never)
    const movedDir = await listRootSessions(key2)
    const movedRow = movedDir.rows.find((row) => row.id === created!.id)
    expect(movedRow?.content_state).toBe('available')
    expect(movedRow?.agent_session_id).toBeNull()
    const movedList = await service.listSessions('agent-a', { workspaceKey: key2, limit: 20, offset: 0 })
    expect(movedList.total).toBe(1)
    expect(contentOf(movedList.sessions.find((session) => session.id === created!.id)).content_state).toBe('available')

    await service.updateSession('agent-a', created!.id, { accessible_paths: [ws1] } as never)
    const backRow = (await listRootSessions(key1)).rows.find((row) => row.id === created!.id)
    expect(backRow?.content_state).toBe('available')
    const backList = await service.listSessions('agent-a', { workspaceKey: key1, limit: 20, offset: 0 })
    expect(backList.total).toBe(1)
    expect(contentOf(backList.sessions.find((session) => session.id === created!.id)).content_state).toBe('available')
  })

  it('M2) 历史 archived 行搬仓保持 archived', async () => {
    const ws1 = makeWorkspace('migrate-arch-a')
    const ws2 = makeWorkspace('migrate-arch-b')
    const key1 = workspaceKeyOf(ws1)
    const key2 = workspaceKeyOf(ws2)
    const { database, seedAgent, insertSession } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws2])
    insertSession({
      id: 'session-arch-move',
      agent_id: 'agent-a',
      agent_session_id: null,
      workspace_key: key1,
      accessible_paths: [ws1],
      source: 'user',
      name: 'arch-move',
      created_at: isoAt(1)
    })
    await upsertRootSession(
      key1,
      dirRow('session-arch-move', {
        agent_session_id: null,
        content_state: 'archived',
        workspace_key: key1,
        accessible_paths: [ws1],
        created_at: isoAt(1)
      })
    )
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const moved = await service.updateSession('agent-a', 'session-arch-move', { accessible_paths: [ws2] } as never)
    expect(moved).not.toBeNull()
    const row = (await listRootSessions(key2)).rows.find((entry) => entry.id === 'session-arch-move')
    expect(row?.content_state).toBe('archived')
  })

  it('M3) 同仓 patch 不把 available 新会话降级', async () => {
    const ws1 = makeWorkspace('patch-avail')
    const key1 = workspaceKeyOf(ws1)
    const { database, seedAgent } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws1])
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const created = await service.createSession('agent-a', {})
    expect(created?.id).toBeTruthy()
    await service.updateSession('agent-a', created!.id, { name: 'patched' } as never)
    const row = (await listRootSessions(key1)).rows.find((entry) => entry.id === created!.id)
    expect(row?.name).toBe('patched')
    expect(row?.content_state).toBe('available')
  })
})

describe('2026-12-18 全量统一：目录显示权威 / workspaceRoot 归属 / canonical identity（a–d）', () => {
  it('a) 跨实例改名显示：本地旧名 + 目录新名 → list 返回目录新名（本地 DB 不改）', async () => {
    const ws = makeWorkspace('rename-display')
    const key = workspaceKeyOf(ws)
    const { database, insertSession, db } = makeRealSqliteHarness()
    insertSession({
      id: 'session-rename-1',
      workspace_key: key,
      accessible_paths: [ws],
      source: 'user',
      name: 'local-old-name',
      created_at: isoAt(1)
    })
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    // 首次列表触发一次性 backfill（本地行 → 目录）；随后模拟另一实例把目录名改为新名。
    await service.listSessions('agent-a', { workspaceKey: key, limit: 20, offset: 0 })
    await upsertRootSession(
      key,
      dirRow('session-rename-1', {
        workspace_key: key,
        accessible_paths: [ws],
        name: 'directory-new-name',
        created_at: isoAt(1)
      })
    )

    const { sessions, total } = await service.listSessions('agent-a', { workspaceKey: key, limit: 20, offset: 0 })
    expect(total).toBe(1)
    expect(sessions[0]?.id).toBe('session-rename-1')
    expect(sessions[0]?.name).toBe('directory-new-name')
    // 仅返回对象覆盖；本地 DB 事实不变
    const localRow = db.prepare('SELECT name FROM sessions WHERE id = ?').get('session-rename-1') as { name: string }
    expect(localRow.name).toBe('local-old-name')
  })

  it('b) registerKernelMirrorSession({ workspaceRoot: wsB }) 无父时归属 B 仓（即使 agent 默认/最近活动在 A）', async () => {
    const wsA = makeWorkspace('owner-mirror-a')
    const wsB = makeWorkspace('owner-mirror-b')
    const keyA = workspaceKeyOf(wsA)
    const keyB = workspaceKeyOf(wsB)
    const { database, seedAgent, insertSession, db } = makeRealSqliteHarness()
    seedAgent('agent-a', [wsA])
    // 最近活动会话在 A（旧实现会继承该仓 → 写错仓）
    insertSession({
      id: 'session-recent-a',
      agent_id: 'agent-a',
      workspace_key: keyA,
      accessible_paths: [wsA],
      source: 'user',
      name: 'recent-a',
      agent_session_id: 'ses_recent_a',
      created_at: isoAt(1),
      updated_at: '2026-12-18T00:00:00.000Z'
    })
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const mirror = await service.registerKernelMirrorSession({
      kernelSessionId: 'ses_owner_b',
      title: 'owner-b-session (fork #1)',
      sourceHint: 'user',
      sessionKind: 'fork',
      workspaceRoot: wsB
    })
    expect(mirror?.created).toBe(true)

    const localRow = db
      .prepare('SELECT workspace_key, accessible_paths FROM sessions WHERE id = ?')
      .get(mirror!.cherryId) as { workspace_key: string | null; accessible_paths: string | null }
    expect(localRow.workspace_key).toBe(keyB)
    expect(JSON.parse(localRow.accessible_paths ?? '[]')).toEqual([wsB])

    const dirB = await listRootSessions(keyB)
    expect(dirB.rows.map((row) => row.id)).toContain(mirror!.cherryId)
    const dirA = await listRootSessions(keyA)
    expect(dirA.rows.map((row) => row.id)).not.toContain(mirror!.cherryId)
  })

  it('c) 目录已有 live 行（自定义 id）→ register 复用该 id、不插本地 mirror、再次 register 幂等 created=false', async () => {
    const ws = makeWorkspace('reuse-live-dir-row')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, getSession: getLocalRow } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    await upsertRootSession(
      key,
      dirRow('session_custom_x', {
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: 'ses_K',
        name: 'custom-x',
        created_at: isoAt(1)
      })
    )
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const mirror = await service.registerKernelMirrorSession({
      kernelSessionId: 'ses_K',
      title: 'custom-title',
      sourceHint: 'user',
      workspaceRoot: ws
    })
    // 2026-12-22：共享目录已有同 kernel live root 行 → 不插本地 mirror 行，直接复用目录行
    expect(mirror).toEqual({ cherryId: 'session_custom_x', created: false })
    expect(getLocalRow('session_custom_x')).toBeUndefined()

    const mirrorAgain = await service.registerKernelMirrorSession({
      kernelSessionId: 'ses_K',
      workspaceRoot: ws
    })
    expect(mirrorAgain).toEqual({ cherryId: 'session_custom_x', created: false })

    const { rows, total } = await listRootSessions(key)
    expect(total).toBe(1)
    expect(rows.filter((row) => row.agent_session_id === 'ses_K').map((row) => row.id)).toEqual([
      'session_custom_x'
    ])
    // 目录已有非空 name 为显示权威：内核 title 不得覆盖目录已改名的新 name。
    expect(rows.find((row) => row.id === 'session_custom_x')?.name).toBe('custom-x')
  })

  it('i) 预置目录新名 + registerKernelMirrorSession（复用 id）→ 目录 name 保持新名', async () => {
    const ws = makeWorkspace('preset-dir-new-name')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    await upsertRootSession(
      key,
      dirRow('session_dir_renamed', {
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: 'ses_keep_x',
        name: 'dir-renamed-name',
        created_at: isoAt(1)
      })
    )
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const mirror = await service.registerKernelMirrorSession({
      kernelSessionId: 'ses_keep_x',
      title: 'kernel-title-overwrite-attempt',
      sourceHint: 'user',
      workspaceRoot: ws
    })
    expect(mirror).toEqual({ cherryId: 'session_dir_renamed', created: false })

    const { rows, total } = await listRootSessions(key)
    expect(total).toBe(1)
    expect(rows.find((row) => row.id === 'session_dir_renamed')?.name).toBe('dir-renamed-name')
  })

  it('d) 无目录行时 register 用确定性 id kernelMirrorCherryId(ses_K)；根出生写目录', async () => {
    const ws = makeWorkspace('deterministic-mirror-id')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const mirror = await service.registerKernelMirrorSession({
      kernelSessionId: 'ses_det_1',
      title: 'deterministic (fork #1)',
      sourceHint: 'user',
      sessionKind: 'fork',
      workspaceRoot: ws
    })
    expect(mirror?.created).toBe(true)
    expect(mirror?.cherryId).toBe(kernelMirrorCherryId('ses_det_1'))
    expect(mirror?.cherryId).toBe('session_ses_det_1')

    const { rows } = await listRootSessions(key)
    const row = rows.find((entry) => entry.id === 'session_ses_det_1')
    expect(row).toBeDefined()
    expect(row?.agent_session_id).toBe('ses_det_1')
  })
})

describe('2026-12-18 跨实例一致性（backfill 不覆盖/不复活 · patch/sync 不回滚改名）（e–h）', () => {
  it('e) backfill 不覆盖既有目录行：本地旧名 + 目录新名（同 id）→ list 后目录/返回仍新名、本地 DB 不变', async () => {
    const ws = makeWorkspace('backfill-no-overwrite')
    const key = workspaceKeyOf(ws)
    const { database, insertSession, seedAgent, db } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    insertSession({
      id: 'session-bf-keep',
      agent_id: 'agent-a',
      workspace_key: key,
      accessible_paths: [ws],
      source: 'user',
      agent_session_id: 'ses_bf_keep',
      name: 'local-old-name',
      created_at: isoAt(1)
    })
    await upsertRootSession(
      key,
      dirRow('session-bf-keep', {
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: 'ses_bf_keep',
        name: 'directory-new-name',
        created_at: isoAt(1)
      })
    )
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const listed = await service.listSessions('agent-a', { workspaceKey: key, limit: 20, offset: 0 })
    expect(listed.total).toBe(1)
    expect(listed.sessions[0]?.name).toBe('directory-new-name')

    const { rows, total } = await listRootSessions(key)
    expect(total).toBe(1)
    expect(rows[0]?.name).toBe('directory-new-name')

    const localRow = db.prepare('SELECT name FROM sessions WHERE id = ?').get('session-bf-keep') as {
      name: string
    }
    expect(localRow.name).toBe('local-old-name')
  })

  it('f) backfill 不复活已 tombstone 行：目录墓碑不被恢复为 live；本地 DB 行不被删除', async () => {
    const ws = makeWorkspace('backfill-no-revive')
    const key = workspaceKeyOf(ws)
    const { database, insertSession, seedAgent, db } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    insertSession({
      id: 'session-bf-tombstoned',
      agent_id: 'agent-a',
      workspace_key: key,
      accessible_paths: [ws],
      source: 'user',
      agent_session_id: 'ses_bf_tomb',
      name: 'tombstoned-local',
      created_at: isoAt(1)
    })
    await upsertRootSession(
      key,
      dirRow('session-bf-tombstoned', {
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: 'ses_bf_tomb',
        name: 'tombstoned-dir',
        created_at: isoAt(1)
      })
    )
    await tombstoneRootSession(key, 'session-bf-tombstoned')
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const listed = await service.listSessions('agent-a', { workspaceKey: key, limit: 20, offset: 0 })
    expect(listed.total).toBe(0)
    expect(listed.sessions.find((session) => session.id === 'session-bf-tombstoned')).toBeUndefined()

    const { rows, total } = await listRootSessions(key)
    expect(total).toBe(0)
    expect(rows.find((row) => row.id === 'session-bf-tombstoned')).toBeUndefined()

    const localRow = db
      .prepare('SELECT id FROM sessions WHERE id = ?')
      .get('session-bf-tombstoned') as { id: string } | undefined
    expect(localRow?.id).toBe('session-bf-tombstoned')
  })

  it('g) 另一实例普通 patch 不回滚改名；显式改名仍写入新值', async () => {
    const ws = makeWorkspace('patch-preserve-name')
    const key = workspaceKeyOf(ws)
    const { database, insertSession, seedAgent } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    insertSession({
      id: 'session-patch-name',
      agent_id: 'agent-a',
      workspace_key: key,
      accessible_paths: [ws],
      source: 'user',
      agent_session_id: 'ses_patch_name',
      name: 'local-old-name',
      model: 'deepseek-flash',
      created_at: isoAt(1)
    })
    await upsertRootSession(
      key,
      dirRow('session-patch-name', {
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: 'ses_patch_name',
        name: 'directory-new-name',
        created_at: isoAt(1)
      })
    )
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const patched = await service.updateSession('agent-a', 'session-patch-name', {
      accessible_paths: [ws]
    } as never)
    expect(patched).not.toBeNull()
    let dir = await listRootSessions(key)
    expect(dir.rows.find((row) => row.id === 'session-patch-name')?.name).toBe('directory-new-name')

    const renamed = await service.updateSession('agent-a', 'session-patch-name', {
      name: 'explicit-rename'
    } as never)
    expect(renamed).not.toBeNull()
    dir = await listRootSessions(key)
    expect(dir.rows.find((row) => row.id === 'session-patch-name')?.name).toBe('explicit-rename')
  })

  it('h2) 2026-12-22 root 根治: 非 fork root kernel session 不造 ghost；显式 fork 才创建', async () => {
    const ws = makeWorkspace('mirror-neutral-name')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, getSession: getLocalRow } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    // 非 fork root（即使带 title）→ skip：无本地 mirror / 无目录行
    const skipped = await service.registerKernelMirrorSession({
      kernelSessionId: 'ses_name_neutral',
      sourceHint: 'user',
      workspaceRoot: ws,
      agent: 'eureka',
      title: 'raw-kernel-title'
    })
    expect(skipped?.created).toBe(false)
    expect(skipped?.cherryId).toBe(kernelMirrorCherryId('ses_name_neutral'))
    expect(getLocalRow(skipped!.cherryId)).toBeUndefined()
    expect((await listRootSessions(key)).total).toBe(0)

    // 显式 fork → 允许创建本地 mirror + 写目录
    const fork = await service.registerKernelMirrorSession({
      kernelSessionId: 'ses_fork_root_1',
      sourceHint: 'user',
      workspaceRoot: ws,
      agent: 'eureka',
      title: '父标题 (fork #1)',
      sessionKind: 'fork',
      forkParentSessionId: 'ses_parent_1'
    })
    expect(fork?.created).toBe(true)
    expect(getLocalRow(fork!.cherryId)?.name).toBe('父标题 (fork #1)')
    const dir = await listRootSessions(key)
    expect(dir.rows.find((row) => row.id === fork!.cherryId)?.name).toBe('父标题 (fork #1)')
  })

  it('h3) 2026-12-22: 共享目录已有同 kernel live root 行 → 不插本地 mirror、不重复目录', async () => {
    const ws = makeWorkspace('mirror-skip-local-insert')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, getSession: getLocalRow, db } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    await upsertRootSession(
      key,
      dirRow('session_existing_ui', {
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: 'ses_K_EXISTS',
        name: '既有会话',
        created_at: isoAt(1)
      })
    )
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const mirror = await service.registerKernelMirrorSession({
      kernelSessionId: 'ses_K_EXISTS',
      title: 'incoming-title',
      sourceHint: 'user',
      workspaceRoot: ws
    })
    expect(mirror).toEqual({ cherryId: 'session_existing_ui', created: false })
    expect(getLocalRow('session_existing_ui')).toBeUndefined()
    expect(getLocalRow(kernelMirrorCherryId('ses_K_EXISTS'))).toBeUndefined()
    const count = Number((db.prepare('SELECT COUNT(*) AS c FROM sessions').get() as { c: number }).c)
    expect(count).toBe(0)
    const { rows, total } = await listRootSessions(key)
    expect(total).toBe(1)
    expect(rows.map((row) => row.id)).toEqual(['session_existing_ui'])
  })

  it('h4) 2026-12-22: 同 kernel 重复组跨实例确定性收敛（keeper=真实 UI 行）+ 本地 mirror 收敛并保全引用', async () => {
    const ws = makeWorkspace('dup-deterministic-converge')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, insertSession, getSession: getLocalRow, db } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])

    const mirrorId = kernelMirrorCherryId('ses_dup_conv')
    insertSession({
      id: mirrorId,
      agent_id: 'agent-a',
      workspace_key: key,
      accessible_paths: [ws],
      source: 'user',
      name: '未命名',
      model: '',
      agent_session_id: 'ses_dup_conv',
      configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true }),
      created_at: isoAt(2)
    })
    insertSession({
      id: 'session_child',
      agent_id: 'agent-a',
      workspace_key: key,
      accessible_paths: [ws],
      source: 'delegation',
      name: '子会话',
      parent_session_id: mirrorId,
      configuration: JSON.stringify({ kind: 'task-child', parentCherryId: mirrorId }),
      created_at: isoAt(3)
    })
    db.prepare('INSERT INTO session_messages (id, session_id) VALUES (?, ?)').run(1 as never, mirrorId as never)
    db.prepare('INSERT INTO task_run_logs (id, session_id) VALUES (?, ?)').run(1 as never, mirrorId as never)
    db.prepare('INSERT INTO channels (id, session_id) VALUES (?, ?)').run('ch1' as never, mirrorId as never)

    await upsertRootSession(
      key,
      dirRow(mirrorId, {
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: 'ses_dup_conv',
        name: 'old-eureka',
        created_at: isoAt(2)
      })
    )
    await upsertRootSession(
      key,
      dirRow('session_real_ui', {
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: 'ses_dup_conv',
        name: '真实会话',
        created_at: isoAt(5)
      })
    )
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const { sessions, total } = await service.listSessions('agent-a', { workspaceKey: key, limit: 50, offset: 0 })
    expect(total).toBe(1)
    expect(sessions.map((session) => session.id)).toEqual(['session_real_ui'])

    const dir = await listRootSessions(key, { limit: 200 })
    expect(dir.rows.map((row) => row.id)).toEqual(['session_real_ui'])

    expect(getLocalRow(mirrorId)).toBeUndefined()
    const keeperLocal = getLocalRow('session_real_ui')
    expect(keeperLocal).toBeDefined()
    expect(keeperLocal?.agent_session_id).toBe('ses_dup_conv')
    expect(keeperLocal?.name).toBe('真实会话')
    expect(JSON.parse(String(keeperLocal?.accessible_paths))).toEqual([ws])

    const count = (sql: string): number =>
      Number((db.prepare(sql).get() as { c: number }).c)
    expect(count("SELECT COUNT(*) AS c FROM sessions WHERE parent_session_id = 'session_real_ui'")).toBe(1)
    expect(count("SELECT COUNT(*) AS c FROM session_messages WHERE session_id = 'session_real_ui'")).toBe(1)
    expect(count("SELECT COUNT(*) AS c FROM task_run_logs WHERE session_id = 'session_real_ui'")).toBe(1)
    expect(count("SELECT COUNT(*) AS c FROM channels WHERE session_id = 'session_real_ui'")).toBe(1)
    const child = getLocalRow('session_child')
    expect(JSON.parse(String(child?.configuration)).parentCherryId).toBe('session_real_ui')

    const got = await service.getSession('agent-a', 'session_real_ui', { workspaceKey: key })
    expect(got?.id).toBe('session_real_ui')
    expect(got?.agent_session_id).toBe('ses_dup_conv')
  })

  it('h5) 2026-12-22: 目录错仓行按自身 accessible_paths 自证自愈（无本地行）+ upsert 拒绝不一致写入', async () => {
    const wsA = makeWorkspace('wrong-heal-a')
    const wsB = makeWorkspace('wrong-heal-b')
    const keyB = workspaceKeyOf(wsB)
    const { database, seedAgent, insertSession } = makeRealSqliteHarness()
    seedAgent('agent-a', [wsB])
    insertSession({ id: 'session-ok-b', workspace_key: keyB, accessible_paths: [wsB], source: 'user', name: 'ok' })
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    // 写路径守卫：accessible_paths 归属 A 仓的行不得写入 B 仓目录
    await upsertRootSession(
      keyB,
      dirRow('session_bad_write', {
        workspace_key: keyB,
        accessible_paths: [wsA],
        agent_session_id: 'ses_bad_write',
        name: 'bad-write'
      })
    )
    const afterReject = await listRootSessions(keyB)
    expect(afterReject.rows.map((row) => row.id)).not.toContain('session_bad_write')

    // 历史污染行（绕过 upsert 守卫直接落库）：无本地对应行，目录自身 paths 指 A 仓
    await ensureWorkspaceDirectory(keyB)
    const client = createLibsqlClient({ url: `file:${workspaceDirectoryPath(keyB)}` })
    try {
      await client.execute({
        sql: `INSERT INTO root_sessions (
          id, agent_id, agent_type, name, model, source, parent_session_id,
          accessible_paths, workspace_key, agent_session_id, content_state, deleted, sort_order, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
        args: [
          'session_wrong_remote',
          'agent-a',
          'eureka',
          'wrong-remote',
          'deepseek-flash',
          'user',
          null,
          JSON.stringify([wsA]),
          keyB,
          'ses_wrong_remote',
          'available',
          0,
          0,
          isoAt(9),
          isoAt(9)
        ]
      })
    } finally {
      client.close()
    }

    const { sessions, total } = await service.listSessions('agent-a', { workspaceKey: keyB, limit: 20, offset: 0 })
    expect(sessions.map((session) => session.id)).toEqual(['session-ok-b'])
    expect(total).toBe(1)
    const dirAfter = await listRootSessions(keyB)
    expect(dirAfter.rows.map((row) => row.id)).toEqual(['session-ok-b'])
  })

  it('h6) 2026-12-22: getSession 非默认仓目录行可打开（显式 workspaceKey / 本地 distinct 候选）', async () => {
    const wsA = makeWorkspace('getsession-default-a')
    const wsB = makeWorkspace('getsession-nondefault-b')
    const keyB = workspaceKeyOf(wsB)
    const { database, seedAgent, insertSession } = makeRealSqliteHarness()
    seedAgent('agent-a', [wsA])
    insertSession({
      id: 'session-local-b-other',
      workspace_key: keyB,
      accessible_paths: [wsB],
      source: 'user',
      name: 'local-b-other'
    })
    await upsertRootSession(
      keyB,
      dirRow('session_remote_b', {
        workspace_key: keyB,
        accessible_paths: [wsB],
        agent_session_id: 'ses_b_remote',
        name: 'remote-b'
      })
    )
    await upsertRootSession(
      keyB,
      dirRow('session_remote_b2', {
        workspace_key: keyB,
        accessible_paths: [wsB],
        agent_session_id: 'ses_b_remote2',
        name: 'remote-b2'
      })
    )
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const gotExplicit = await service.getSession('agent-a', 'session_remote_b', { workspaceKey: keyB })
    expect(gotExplicit).not.toBeNull()
    expect(gotExplicit!.id).toBe('session_remote_b')
    expect(gotExplicit!.agent_session_id).toBe('ses_b_remote')
    expect(gotExplicit!.accessible_paths).toEqual([wsB])

    // 不传显式 workspaceKey：本地 distinct workspace_key 候选应命中 B 仓目录
    const gotFallback = await service.getSession('agent-a', 'session_remote_b2')
    expect(gotFallback).not.toBeNull()
    expect(gotFallback!.id).toBe('session_remote_b2')
    expect(gotFallback!.accessible_paths).toEqual([wsB])
  })

  it('h7) 2026-12-22: materializeDirectoryShadow byKernel 命中不同本地 id → 收敛到目录 id，不点 A 返 B', async () => {
    const ws = makeWorkspace('shadow-id-converge')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, insertSession, getSession: getLocalRow, db } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    insertSession({
      id: 'session_old_mirror',
      workspace_key: key,
      accessible_paths: [ws],
      source: 'user',
      name: 'old',
      agent_session_id: 'ses_split',
      configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true }),
      created_at: isoAt(1)
    })
    db.prepare('INSERT INTO session_messages (id, session_id) VALUES (?, ?)').run(1 as never, 'session_old_mirror' as never)
    await upsertRootSession(
      key,
      dirRow('session_dir_ui', {
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: 'ses_split',
        name: '目录真名',
        created_at: isoAt(2)
      })
    )
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const got = await service.getSession('agent-a', 'session_dir_ui', { workspaceKey: key })
    expect(got?.id).toBe('session_dir_ui')
    expect(got?.agent_session_id).toBe('ses_split')
    expect(got?.name).toBe('目录真名')
    expect(getLocalRow('session_old_mirror')).toBeUndefined()
    expect(getLocalRow('session_dir_ui')?.agent_session_id).toBe('ses_split')
    const msgCount = Number(
      (db.prepare("SELECT COUNT(*) AS c FROM session_messages WHERE session_id = 'session_dir_ui'").get() as { c: number }).c
    )
    expect(msgCount).toBe(1)
  })

  it('h8) 2026-12-22: 目录行归属当前仓但本地 accessible_paths 残留旧仓 → list 以目录行自愈本地投影（点击 getSession 不跳仓）', async () => {
    const wsA = makeWorkspace('local-stale-a')
    const wsB = makeWorkspace('local-stale-b')
    const keyB = workspaceKeyOf(wsB)
    const { database, seedAgent, insertSession, getSession: getLocalRow } = makeRealSqliteHarness()
    seedAgent('agent-a', [wsA])
    insertSession({
      id: 'session-local-stale',
      agent_id: 'agent-a',
      workspace_key: keyB,
      accessible_paths: [wsA],
      source: 'user',
      agent_session_id: 'ses_local_stale',
      name: 'stale-local'
    })
    await upsertRootSession(
      keyB,
      dirRow('session-local-stale', {
        workspace_key: keyB,
        accessible_paths: [wsB],
        agent_session_id: 'ses_local_stale',
        name: 'stale-local'
      })
    )
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const { sessions, total } = await service.listSessions('agent-a', { workspaceKey: keyB, limit: 20, offset: 0 })
    expect(total).toBe(1)
    expect(sessions[0]?.id).toBe('session-local-stale')
    expect(sessions[0]?.accessible_paths).toEqual([wsB])
    expect(JSON.parse(String(getLocalRow('session-local-stale')?.accessible_paths))).toEqual([wsB])

    const got = await service.getSession('agent-a', 'session-local-stale', { workspaceKey: keyB })
    expect(got?.accessible_paths).toEqual([wsB])
    expect(got?.workspace_key).toBe(keyB)
  })

  it('h9) 2026-12-22 P1-1: 历史占位镜像名 eureka 随首轮 repair/heal 收敛为 未命名（本地+目录）；真实用户 eureka 不误改', async () => {
    const ws = makeWorkspace('ghost-name-heal')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, insertSession, getSession: getLocalRow } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    // 1) 本地 root mirror + 目录同 id 行，均为历史 eureka
    insertSession({
      id: 'session_mirror_ghost',
      agent_id: 'agent-a',
      workspace_key: key,
      accessible_paths: [ws],
      source: 'user',
      name: 'eureka',
      model: '',
      agent_session_id: 'ses_ghost_1',
      configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true }),
      created_at: isoAt(1)
    })
    await upsertRootSession(
      key,
      dirRow('session_mirror_ghost', {
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: 'ses_ghost_1',
        name: 'eureka',
        created_at: isoAt(1)
      })
    )
    // 2) 远端确定性镜像 id（无本地行）name eureka → 确定镜像身份可自愈
    const detMirrorId = kernelMirrorCherryId('ses_ghost_2')
    await upsertRootSession(
      key,
      dirRow(detMirrorId, {
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: 'ses_ghost_2',
        name: 'eureka',
        created_at: isoAt(2)
      })
    )
    // 3) 真实非镜像用户行 name eureka（本地+目录）→ 不得改
    insertSession({
      id: 'session_real_user',
      agent_id: 'agent-a',
      workspace_key: key,
      accessible_paths: [ws],
      source: 'user',
      name: 'eureka',
      model: 'deepseek-flash',
      agent_session_id: 'ses_real_user',
      created_at: isoAt(3)
    })
    await upsertRootSession(
      key,
      dirRow('session_real_user', {
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: 'ses_real_user',
        name: 'eureka',
        created_at: isoAt(3)
      })
    )
    // 4) 远端随机 id、无本地 mirror 映射 name eureka → 第五轮 P2-A：无 ghost 证据保守保留
    await upsertRootSession(
      key,
      dirRow('session_remote_random', {
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: 'ses_remote_random',
        name: 'eureka',
        created_at: isoAt(4)
      })
    )
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const { sessions: ghostList, total: ghostTotal } = await service.listSessions('agent-a', {
      workspaceKey: key,
      limit: 50,
      offset: 0
    })

    // root 根治：ghost 目录行 tombstone（不是改名）；本地 mirror 行保留 DB 但被默认列表/getSession 隐藏
    expect(getLocalRow('session_mirror_ghost')?.name).toBe('eureka')
    expect(getLocalRow('session_real_user')?.name).toBe('eureka')
    const dir = await listRootSessions(key, { limit: 200 })
    const dirIds = dir.rows.map((row) => row.id)
    expect(dirIds).not.toContain('session_mirror_ghost')
    expect(dirIds).not.toContain(detMirrorId)
    expect(dirIds).toContain('session_remote_random')
    expect(dirIds).toContain('session_real_user')
    expect(ghostTotal).toBe(2)
    expect(ghostList.map((row) => row.id).sort()).toEqual(['session_real_user', 'session_remote_random'])
    // ghost 本地行不可打开（directory tombstone/无 live 合法行 → null）
    await expect(service.getSession('agent-a', 'session_mirror_ghost', { workspaceKey: key })).resolves.toBeNull()
  })

  it('h10) 2026-12-22 P1-2: 目录泄漏 root 行与本地 child 同 kernel → tombstone 目录行，不把 child 收敛成 root keeper', async () => {
    const ws = makeWorkspace('leaked-root-child')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, insertSession, getSession: getLocalRow } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    insertSession({
      id: 'session_child_leak',
      agent_id: 'agent-a',
      workspace_key: key,
      accessible_paths: [ws],
      source: 'delegation',
      name: '真实子会话',
      model: 'deepseek-flash',
      agent_session_id: 'ses_child_leak',
      parent_session_id: 'session_parent_x',
      configuration: JSON.stringify({ kind: 'task-child', parentCherryId: 'session_parent_x' }),
      created_at: isoAt(1)
    })
    const leakRootId = kernelMirrorCherryId('ses_child_leak')
    await upsertRootSession(
      key,
      dirRow(leakRootId, {
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: 'ses_child_leak',
        name: 'eureka',
        created_at: isoAt(2)
      })
    )
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const { sessions, total } = await service.listSessions('agent-a', { workspaceKey: key, limit: 50, offset: 0 })
    expect(sessions).toHaveLength(0)
    expect(total).toBe(0)
    const dir = await listRootSessions(key, { limit: 200 })
    expect(dir.rows.map((row) => row.id)).not.toContain(leakRootId)

    expect(getLocalRow(leakRootId)).toBeUndefined()
    const child = getLocalRow('session_child_leak')
    expect(child).toBeDefined()
    expect(child?.name).toBe('真实子会话')
    expect(child?.parent_session_id).toBe('session_parent_x')
    expect(child?.source).toBe('delegation')
    expect(child?.agent_session_id).toBe('ses_child_leak')
  })

  it('h11) 2026-12-22 P2-1: heal 先于 repair（错仓行不被选 keeper 后又被 tombstone 导致本地会话消失）', async () => {
    const wsA = makeWorkspace('order-heal-a')
    const wsB = makeWorkspace('order-heal-b')
    const keyB = workspaceKeyOf(wsB)
    const { database, seedAgent, insertSession, getSession: getLocalRow } = makeRealSqliteHarness()
    seedAgent('agent-a', [wsB])
    insertSession({
      id: 'session_valid_b',
      agent_id: 'agent-a',
      workspace_key: keyB,
      accessible_paths: [wsB],
      source: 'user',
      name: 'valid-b',
      model: 'deepseek-flash',
      agent_session_id: 'ses_mix_order',
      created_at: isoAt(2)
    })
    // 错仓行更新（同类非确定性 id，created_at 更早；若 repair 先跑会选它做 keeper）
    await rawInsertDirectoryRow(keyB, {
      ...dirRow('session_wrong_a', {
        workspace_key: keyB,
        accessible_paths: [wsA],
        agent_session_id: 'ses_mix_order',
        name: 'wrong-a',
        created_at: isoAt(1)
      })
    })
    await upsertRootSession(
      keyB,
      dirRow('session_valid_b', {
        workspace_key: keyB,
        accessible_paths: [wsB],
        agent_session_id: 'ses_mix_order',
        name: 'valid-b',
        created_at: isoAt(2)
      })
    )
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const { sessions, total } = await service.listSessions('agent-a', { workspaceKey: keyB, limit: 50, offset: 0 })
    expect(total).toBe(1)
    expect(sessions.map((session) => session.id)).toEqual(['session_valid_b'])
    expect(getLocalRow('session_valid_b')).toBeDefined()
    expect(getLocalRow('session_wrong_a')).toBeUndefined()
    const dir = await listRootSessions(keyB, { limit: 200 })
    expect(dir.rows.map((row) => row.id)).toEqual(['session_valid_b'])
  })

  it('h12) 2026-12-22 P2-2: 本地收敛失败不保留 once 标记（后续列表重试成功）', async () => {
    const ws = makeWorkspace('repair-retry')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, insertSession, getSession: getLocalRow } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    const mirrorId = kernelMirrorCherryId('ses_retry_conv')
    insertSession({
      id: mirrorId,
      agent_id: 'agent-a',
      workspace_key: key,
      accessible_paths: [ws],
      source: 'user',
      name: 'fork',
      model: '',
      agent_session_id: 'ses_retry_conv',
      configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true }),
      created_at: isoAt(1)
    })
    await upsertRootSession(
      key,
      dirRow(mirrorId, {
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: 'ses_retry_conv',
        name: 'fork',
        created_at: isoAt(1)
      })
    )
    await upsertRootSession(
      key,
      dirRow('session_retry_ui', {
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: 'ses_retry_conv',
        name: 'ui',
        created_at: isoAt(2)
      })
    )
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)
    const convergeSpy = vi
      .spyOn(service as never, 'convergeLocalSessionIdToKeeper' as never)
      .mockRejectedValueOnce(new Error('boom') as never)

    await service.listSessions('agent-a', { workspaceKey: key, limit: 50, offset: 0 })
    // 失败：loser 未 tombstone（保留重试），本地旧行仍在
    expect((await listRootSessions(key, { limit: 200 })).rows.map((row) => row.id).sort()).toEqual([
      'session_retry_ui',
      mirrorId
    ].sort())
    expect(getLocalRow(mirrorId)).toBeDefined()
    convergeSpy.mockRestore()

    await service.listSessions('agent-a', { workspaceKey: key, limit: 50, offset: 0 })
    const after = await listRootSessions(key, { limit: 200 })
    expect(after.rows.map((row) => row.id)).toEqual(['session_retry_ui'])
    expect(getLocalRow(mirrorId)).toBeUndefined()
    expect(getLocalRow('session_retry_ui')?.agent_session_id).toBe('ses_retry_conv')
  })

  it('h13a) 2026-12-22 P1-2/P2-3: converge clone 不用目录占位名/空 paths 覆盖本地真实名/路径', async () => {
    const ws = makeWorkspace('converge-safe-meta')
    const key = workspaceKeyOf(ws)
    const { database, insertSession, getSession: getLocalRow } = makeRealSqliteHarness()
    insertSession({
      id: 'session_old_real',
      agent_id: 'agent-a',
      workspace_key: key,
      accessible_paths: [ws],
      source: 'user',
      name: '本地真名',
      model: 'm-old',
      agent_session_id: 'ses_safe_meta',
      configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true }),
      created_at: isoAt(1)
    })
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)
    const moved = await (
      service as unknown as {
        convergeLocalSessionIdToKeeper: (
          oldId: string,
          keeperId: string,
          kernelId: string,
          meta: RootSessionRow
        ) => Promise<boolean>
      }
    ).convergeLocalSessionIdToKeeper(
      'session_old_real',
      'session_new_keeper',
      'ses_safe_meta',
      dirRow('session_new_keeper', {
        workspace_key: key,
        accessible_paths: [],
        agent_session_id: 'ses_safe_meta',
        name: 'eureka',
        created_at: isoAt(2)
      })
    )
    expect(moved).toBe(true)
    expect(getLocalRow('session_old_real')).toBeUndefined()
    const keeper = getLocalRow('session_new_keeper')
    expect(keeper?.name).toBe('本地真名')
    expect(JSON.parse(String(keeper?.accessible_paths))).toEqual([ws])
    expect(keeper?.model).toBe('m-old')
    expect(keeper?.agent_session_id).toBe('ses_safe_meta')
  })

  it('h13b) 2026-12-22 P2-3: converge merge 合并缺失字段、reparent 排除 keeper 自指', async () => {
    const ws = makeWorkspace('converge-merge-fields')
    const key = workspaceKeyOf(ws)
    const { database, insertSession, getSession: getLocalRow, db } = makeRealSqliteHarness()
    insertSession({
      id: 'session_old_merge',
      agent_id: 'agent-a',
      workspace_key: key,
      accessible_paths: [ws],
      source: 'user',
      name: '旧真名',
      model: 'm-old',
      instructions: 'instr-old',
      agent_session_id: 'ses_merge_fields',
      configuration: JSON.stringify({ customKey: 'custom-value' }),
      created_at: isoAt(1)
    })
    insertSession({
      id: 'session_keeper_merge',
      agent_id: 'agent-a',
      workspace_key: key,
      accessible_paths: [],
      source: 'user',
      name: '',
      model: '',
      parent_session_id: 'session_old_merge',
      agent_session_id: null,
      created_at: isoAt(2)
    })
    insertSession({
      id: 'session_child_merge',
      agent_id: 'agent-a',
      workspace_key: key,
      accessible_paths: [ws],
      source: 'delegation',
      name: 'child',
      parent_session_id: 'session_old_merge',
      created_at: isoAt(3)
    })
    db.prepare('INSERT INTO session_messages (id, session_id) VALUES (?, ?)').run(1 as never, 'session_old_merge' as never)
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)
    const moved = await (
      service as unknown as {
        convergeLocalSessionIdToKeeper: (
          oldId: string,
          keeperId: string,
          kernelId: string,
          meta: RootSessionRow
        ) => Promise<boolean>
      }
    ).convergeLocalSessionIdToKeeper(
      'session_old_merge',
      'session_keeper_merge',
      'ses_merge_fields',
      dirRow('session_keeper_merge', {
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: 'ses_merge_fields',
        name: '目录真名',
        created_at: isoAt(2)
      })
    )
    expect(moved).toBe(true)
    expect(getLocalRow('session_old_merge')).toBeUndefined()
    const keeper = getLocalRow('session_keeper_merge')
    expect(keeper).toBeDefined()
    expect(keeper?.name).toBe('目录真名')
    expect(keeper?.model).toBe('m-old')
    expect(keeper?.instructions).toBe('instr-old')
    expect(JSON.parse(String(keeper?.configuration)).customKey).toBe('custom-value')
    expect(keeper?.parent_session_id).toBeNull()
    expect(keeper?.agent_session_id).toBe('ses_merge_fields')
    expect(getLocalRow('session_child_merge')?.parent_session_id).toBe('session_keeper_merge')
    const msgCount = Number(
      (db.prepare("SELECT COUNT(*) AS c FROM session_messages WHERE session_id = 'session_keeper_merge'").get() as { c: number }).c
    )
    expect(msgCount).toBe(1)
  })

  it('h13c) 2026-12-22 P2-3: keeper 本地 kernel id 冲突（非空且 ≠ 本次 kernel）→ 拒绝合并且不改动', async () => {
    const ws = makeWorkspace('converge-kernel-mismatch')
    const key = workspaceKeyOf(ws)
    const { database, insertSession, getSession: getLocalRow } = makeRealSqliteHarness()
    insertSession({
      id: 'session_old_k',
      agent_id: 'agent-a',
      workspace_key: key,
      accessible_paths: [ws],
      source: 'user',
      name: 'old',
      agent_session_id: 'ses_K1',
      created_at: isoAt(1)
    })
    insertSession({
      id: 'session_keeper_k',
      agent_id: 'agent-a',
      workspace_key: key,
      accessible_paths: [ws],
      source: 'user',
      name: 'keeper',
      agent_session_id: 'ses_K2',
      created_at: isoAt(2)
    })
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)
    const moved = await (
      service as unknown as {
        convergeLocalSessionIdToKeeper: (
          oldId: string,
          keeperId: string,
          kernelId: string,
          meta: RootSessionRow
        ) => Promise<boolean>
      }
    ).convergeLocalSessionIdToKeeper(
      'session_old_k',
      'session_keeper_k',
      'ses_K1',
      dirRow('session_keeper_k', {
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: 'ses_K1',
        name: 'dir',
        created_at: isoAt(2)
      })
    )
    expect(moved).toBe(false)
    expect(getLocalRow('session_old_k')).toBeDefined()
    expect(getLocalRow('session_keeper_k')?.agent_session_id).toBe('ses_K2')
    expect(getLocalRow('session_keeper_k')?.name).toBe('keeper')
  })

  it('h14) 2026-12-22 P2-5: mirror skip early return 重指旧确定性 mirror 子行 parent_session_id 与 parentCherryId', async () => {
    const ws = makeWorkspace('skip-anchor-heal')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, insertSession, getSession: getLocalRow } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    const oldMirrorId = kernelMirrorCherryId('ses_parent_skip')
    insertSession({
      id: 'session_child_anchor1',
      agent_id: 'agent-a',
      workspace_key: key,
      accessible_paths: [ws],
      source: 'delegation',
      name: 'child1',
      parent_session_id: oldMirrorId,
      configuration: JSON.stringify({
        kind: 'task-child',
        parentCherryId: oldMirrorId,
        parentKernelId: 'ses_parent_skip'
      }),
      created_at: isoAt(1)
    })
    insertSession({
      id: 'session_child_anchor2',
      agent_id: 'agent-a',
      workspace_key: key,
      accessible_paths: [ws],
      source: 'delegation',
      name: 'child2',
      parent_session_id: null,
      configuration: JSON.stringify({ kind: 'task-child', parentKernelId: 'ses_parent_skip' }),
      created_at: isoAt(2)
    })
    await upsertRootSession(
      key,
      dirRow('session_dir_root_ui', {
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: 'ses_parent_skip',
        name: 'root-ui',
        created_at: isoAt(3)
      })
    )
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const reg = await service.registerKernelMirrorSession({
      kernelSessionId: 'ses_parent_skip',
      title: 'root-ui',
      sourceHint: 'user',
      workspaceRoot: ws
    })
    expect(reg).toEqual({ cherryId: 'session_dir_root_ui', created: false })
    expect(getLocalRow('session_dir_root_ui')).toBeUndefined()
    expect(getLocalRow(oldMirrorId)).toBeUndefined()
    const child1 = getLocalRow('session_child_anchor1')
    expect(child1?.parent_session_id).toBe('session_dir_root_ui')
    expect(JSON.parse(String(child1?.configuration)).parentCherryId).toBe('session_dir_root_ui')
    expect(getLocalRow('session_child_anchor2')?.parent_session_id).toBe('session_dir_root_ui')
  })

  it('h15) 2026-12-22 P2-4: 页内错仓行 tombstone 后重查同页，保证短页不截断且 total 一致', async () => {
    const ws = makeWorkspace('page-clean-a')
    const wsGood = makeWorkspace('page-clean-b')
    const key = workspaceKeyOf(wsGood)
    const { database, seedAgent } = makeRealSqliteHarness()
    seedAgent('agent-a', [wsGood])
    const goodRows = Array.from({ length: 11 }, (_, index) =>
      dirRow(`session_good_${String(index).padStart(2, '0')}`, {
        workspace_key: key,
        accessible_paths: [wsGood],
        created_at: isoAt(index + 2),
        updated_at: isoAt(index + 2)
      })
    )
    await upsertRootSessions(key, goodRows)
    await rawInsertDirectoryRow(key, {
      ...dirRow('session_wrong_page', {
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: 'ses_wrong_page',
        name: 'wrong-page',
        created_at: isoAt(99),
        updated_at: isoAt(99)
      })
    })
    // 模拟本进程 heal 已跑过（once 标记已置），让第 1 页残留错仓行以触发列表防御清理
    ;(service as unknown as { directoryWrongWorkspaceHealedWorkspaces: Set<string> }).directoryWrongWorkspaceHealedWorkspaces.add(key)
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const page1 = await service.listSessions('agent-a', { workspaceKey: key, limit: 10, offset: 0 })
    expect(page1.total).toBe(11)
    expect(page1.sessions).toHaveLength(10)
    expect(page1.sessions.every((session) => session.id.startsWith('session_good_'))).toBe(true)
    const page2 = await service.listSessions('agent-a', { workspaceKey: key, limit: 10, offset: 10 })
    expect(page2.total).toBe(11)
    expect(page2.sessions).toHaveLength(1)
    expect(page2.sessions[0]?.id.startsWith('session_good_')).toBe(true)
    const dir = await listRootSessions(key, { limit: 200 })
    expect(dir.rows.map((row) => row.id)).not.toContain('session_wrong_page')
  })

  it('h16) 2026-12-22 收尾: legacy 无 kernel eureka 目录幽灵 tombstone；有 kernel 真实 eureka（本地非 mirror 证据）/ 非 eureka 保留', async () => {
    const ws = makeWorkspace('legacy-ghost-cleanup')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, insertSession } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    insertSession({
      id: 'session_real_eureka_kernel',
      agent_id: 'agent-a',
      workspace_key: key,
      accessible_paths: [ws],
      source: 'user',
      name: 'eureka',
      model: 'deepseek-flash',
      agent_session_id: 'ses_real_eureka_k',
      created_at: isoAt(2)
    })
    await upsertRootSession(
      key,
      dirRow('session_legacy_ghost', {
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: null,
        name: 'eureka',
        content_state: 'archived',
        created_at: isoAt(1)
      })
    )
    await upsertRootSession(
      key,
      dirRow('session_real_eureka_kernel', {
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: 'ses_real_eureka_k',
        name: 'eureka',
        created_at: isoAt(2)
      })
    )
    await upsertRootSession(
      key,
      dirRow('session_other_no_kernel', {
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: null,
        name: '其他会话',
        content_state: 'archived',
        created_at: isoAt(3)
      })
    )
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const { sessions, total } = await service.listSessions('agent-a', { workspaceKey: key, limit: 50, offset: 0 })
    expect(total).toBe(2)
    expect(sessions.map((session) => session.id).sort()).toEqual([
      'session_other_no_kernel',
      'session_real_eureka_kernel'
    ])
    const dir = await listRootSessions(key, { limit: 200 })
    const ids = dir.rows.map((row) => row.id)
    expect(ids).not.toContain('session_legacy_ghost')
    expect(ids).toContain('session_real_eureka_kernel')
    expect(ids).toContain('session_other_no_kernel')
  })

  it('h17) 2026-12-22 root 根治: 非 mirror 真实 UI eureka 保留；本地同 kernel mirror 证据下目录占位 ghost 仍 tombstone', async () => {
    const ws = makeWorkspace('cross-id-ui-eureka')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, insertSession, getSession: getLocalRow } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    // 1) 非 mirror 真实 UI 会话 name=eureka（随机 id）→ 保留
    insertSession({
      id: 'session_real_ui_eureka',
      agent_id: 'agent-a',
      workspace_key: key,
      accessible_paths: [ws],
      source: 'user',
      name: 'eureka',
      model: 'deepseek-flash',
      agent_session_id: 'ses_real_ui_eureka',
      created_at: isoAt(1)
    })
    await upsertRootSession(
      key,
      dirRow('session_real_ui_eureka', {
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: 'ses_real_ui_eureka',
        name: 'eureka',
        created_at: isoAt(1)
      })
    )
    // 2) 本地 root mirror（同 kernel）+ 目录随机 id 占位 eureka → ghost（条件 a）→ tombstone
    const mirrorId = kernelMirrorCherryId('ses_cross_ghost')
    insertSession({
      id: mirrorId,
      agent_id: 'agent-a',
      workspace_key: key,
      accessible_paths: [ws],
      source: 'user',
      name: '未命名',
      model: '',
      agent_session_id: 'ses_cross_ghost',
      configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true }),
      created_at: isoAt(2)
    })
    await upsertRootSession(
      key,
      dirRow('session_cross_ghost_ui', {
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: 'ses_cross_ghost',
        name: 'eureka',
        created_at: isoAt(3)
      })
    )
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const { sessions } = await service.listSessions('agent-a', { workspaceKey: key, limit: 50, offset: 0 })
    expect(sessions.map((session) => session.id)).toEqual(['session_real_ui_eureka'])
    const dir = await listRootSessions(key, { limit: 200 })
    expect(dir.rows.find((row) => row.id === 'session_real_ui_eureka')?.name).toBe('eureka')
    expect(dir.rows.find((row) => row.id === 'session_cross_ghost_ui')).toBeUndefined()
    // 本地 mirror ghost 保留 DB 但被隐藏；真实 UI 可打开
    expect(getLocalRow(mirrorId)?.name).toBe('未命名')
    expect((await service.getSession('agent-a', 'session_real_ui_eureka'))?.name).toBe('eureka')
    await expect(service.getSession('agent-a', mirrorId)).resolves.toBeNull()
  })

  it('h18) 2026-12-22 收尾: converge 保留本地额外 IDE roots（metaPaths 仅在本地为空时补齐）', async () => {
    const ws = makeWorkspace('converge-keep-roots')
    const wsExtra = makeWorkspace('converge-keep-roots-extra')
    const key = workspaceKeyOf(ws)
    const { database, insertSession, getSession: getLocalRow } = makeRealSqliteHarness()
    // clone 路径：本地 old row 有额外 root，目录 meta 仅首 root
    insertSession({
      id: 'session_old_extra',
      agent_id: 'agent-a',
      workspace_key: key,
      accessible_paths: [ws, wsExtra],
      source: 'user',
      name: 'extra',
      agent_session_id: 'ses_keep_roots',
      configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true }),
      created_at: isoAt(1)
    })
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)
    const moved = await (
      service as unknown as {
        convergeLocalSessionIdToKeeper: (
          oldId: string,
          keeperId: string,
          kernelId: string,
          meta: RootSessionRow
        ) => Promise<boolean>
      }
    ).convergeLocalSessionIdToKeeper(
      'session_old_extra',
      'session_keeper_extra',
      'ses_keep_roots',
      dirRow('session_keeper_extra', {
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: 'ses_keep_roots',
        name: 'dir',
        created_at: isoAt(2)
      })
    )
    expect(moved).toBe(true)
    expect(JSON.parse(String(getLocalRow('session_keeper_extra')?.accessible_paths))).toEqual([ws, wsExtra])

    // merge 路径：本地 keeper 有额外 root，同样保留
    insertSession({
      id: 'session_merge_old',
      agent_id: 'agent-a',
      workspace_key: key,
      accessible_paths: [ws],
      source: 'user',
      name: 'old',
      agent_session_id: 'ses_keep_roots_merge',
      configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true }),
      created_at: isoAt(3)
    })
    insertSession({
      id: 'session_merge_keeper',
      agent_id: 'agent-a',
      workspace_key: key,
      accessible_paths: [ws, wsExtra],
      source: 'user',
      name: 'keeper',
      agent_session_id: null,
      created_at: isoAt(4)
    })
    const merged = await (
      service as unknown as {
        convergeLocalSessionIdToKeeper: (
          oldId: string,
          keeperId: string,
          kernelId: string,
          meta: RootSessionRow
        ) => Promise<boolean>
      }
    ).convergeLocalSessionIdToKeeper(
      'session_merge_old',
      'session_merge_keeper',
      'ses_keep_roots_merge',
      dirRow('session_merge_keeper', {
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: 'ses_keep_roots_merge',
        name: 'dir',
        created_at: isoAt(4)
      })
    )
    expect(merged).toBe(true)
    expect(JSON.parse(String(getLocalRow('session_merge_keeper')?.accessible_paths))).toEqual([ws, wsExtra])
  })

  it('h19) 2026-12-22 P3#1: tombstone 失败不重置重试计数（有界 3 次后保留 once 标记）', async () => {
    const ws = makeWorkspace('repair-tombstone-fail')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    const mirrorId = kernelMirrorCherryId('ses_tomb_fail')
    await upsertRootSession(
      key,
      dirRow(mirrorId, {
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: 'ses_tomb_fail',
        name: 'mirror',
        created_at: isoAt(1)
      })
    )
    await upsertRootSession(
      key,
      dirRow('session_tomb_fail_ui', {
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: 'ses_tomb_fail',
        name: 'ui',
        created_at: isoAt(2)
      })
    )
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const client = createLibsqlClient({ url: `file:${workspaceDirectoryPath(key)}` })
    try {
      await client.execute(
        "CREATE TRIGGER block_tombstone BEFORE UPDATE ON root_sessions WHEN NEW.deleted = 1 BEGIN SELECT RAISE(ABORT, 'blocked'); END"
      )
      const retryCount = (): number =>
        (service as unknown as { directoryRepairRetryCounts: Map<string, number> })
          .directoryRepairRetryCounts.get(key) ?? 0
      const repaired = (): boolean =>
        (service as unknown as { directoryRepairedWorkspaces: Set<string> }).directoryRepairedWorkspaces.has(key)

      for (let attempt = 1; attempt <= 3; attempt++) {
        await service.listSessions('agent-a', { workspaceKey: key, limit: 50, offset: 0 })
        expect(retryCount()).toBe(attempt)
        expect(repaired(), `attempt ${attempt} 应允许重试（marker 移除）`).toBe(false)
      }
      // 第 4 次失败：达到上限，保留 once 标记不再重试
      await service.listSessions('agent-a', { workspaceKey: key, limit: 50, offset: 0 })
      expect(retryCount()).toBe(4)
      expect(repaired()).toBe(true)

      await client.execute('DROP TRIGGER block_tombstone')
      await service.listSessions('agent-a', { workspaceKey: key, limit: 50, offset: 0 })
      const dir = await listRootSessions(key, { limit: 200 })
      // marker 保留 → 未再 repair，两行仍在
      expect(dir.rows.map((row) => row.id).sort()).toEqual(['session_tomb_fail_ui', mirrorId].sort())
    } finally {
      client.close()
    }
  })

  it('n1) 2026-12-22 root 根治: 非 fork root 无目录 skip 不造本地/目录；已有 tombstone 永不复活', async () => {
    const ws = makeWorkspace('root-skip-tombstone')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, getSession: getLocalRow } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const skipped = await service.registerKernelMirrorSession({
      kernelSessionId: 'ses_root_plain',
      title: 'plain root',
      sourceHint: 'user',
      workspaceRoot: ws
    })
    expect(skipped?.created).toBe(false)
    expect(getLocalRow(kernelMirrorCherryId('ses_root_plain'))).toBeUndefined()
    expect((await listRootSessions(key)).total).toBe(0)

    await upsertRootSession(
      key,
      dirRow('session_tomb_ui', {
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: 'ses_tomb',
        name: '已删会话',
        created_at: isoAt(1)
      })
    )
    await tombstoneRootSession(key, 'session_tomb_ui')
    const afterTomb = await service.registerKernelMirrorSession({
      kernelSessionId: 'ses_tomb',
      title: 'fork #1',
      sessionKind: 'fork',
      sourceHint: 'user',
      workspaceRoot: ws
    })
    expect(afterTomb?.created).toBe(false)
    expect(getLocalRow(kernelMirrorCherryId('ses_tomb'))).toBeUndefined()
    expect(getLocalRow('session_tomb_ui')).toBeUndefined()
    expect((await listRootSessions(key)).total).toBe(0)
  })

  it('n2) 2026-12-22 root 根治: 仅 fork 标题模式（无 sessionKind）也允许创建且正常可见', async () => {
    const ws = makeWorkspace('root-fork-title-only')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, getSession: getLocalRow } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const fork = await service.registerKernelMirrorSession({
      kernelSessionId: 'ses_fork_title_only',
      title: '父标题 (fork #2)',
      sourceHint: 'user',
      workspaceRoot: ws
    })
    expect(fork?.created).toBe(true)
    expect(getLocalRow(fork!.cherryId)?.name).toBe('父标题 (fork #2)')
    const dir = await listRootSessions(key)
    expect(dir.rows.find((row) => row.id === fork!.cherryId)?.name).toBe('父标题 (fork #2)')

    const listed = await service.listSessions('agent-a', { workspaceKey: key, limit: 50, offset: 0 })
    expect(listed.total).toBe(1)
    expect(listed.sessions[0]?.id).toBe(fork!.cherryId)
    const got = await service.getSession('agent-a', fork!.cherryId, { workspaceKey: key })
    expect(got?.id).toBe(fork!.cherryId)
  })

  it('n3) 2026-12-22 root 根治: TUI/桥合法行（deterministic id, agent_id 空）复用不插本地；eureka→未命名保留', async () => {
    const ws = makeWorkspace('root-tui-legit')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, getSession: getLocalRow } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    await upsertRootSession(
      key,
      dirRow('session_ses_tui_legit', {
        agent_id: '',
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: 'ses_tui_legit',
        name: 'eureka',
        created_at: isoAt(1)
      })
    )
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const reg = await service.registerKernelMirrorSession({
      kernelSessionId: 'ses_tui_legit',
      title: 'incoming-title',
      sourceHint: 'user',
      workspaceRoot: ws
    })
    expect(reg).toEqual({ cherryId: 'session_ses_tui_legit', created: false })
    expect(getLocalRow('session_ses_tui_legit')).toBeUndefined()

    const listed = await service.listSessions('agent-a', { workspaceKey: key, limit: 50, offset: 0 })
    expect(listed.total).toBe(1)
    expect(listed.sessions[0]?.id).toBe('session_ses_tui_legit')
    const dir = await listRootSessions(key)
    expect(dir.rows.find((row) => row.id === 'session_ses_tui_legit')?.name).toBe('未命名')
  })

  it('n4) 2026-12-22 root 根治: live 目录 ghost 占位行也不新建本地 mirror；heal 后 tombstone', async () => {
    const ws = makeWorkspace('root-live-ghost')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, getSession: getLocalRow } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    const ghostId = kernelMirrorCherryId('ses_live_ghost')
    await upsertRootSession(
      key,
      dirRow(ghostId, {
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: 'ses_live_ghost',
        name: 'eureka',
        created_at: isoAt(1)
      })
    )
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const reg = await service.registerKernelMirrorSession({
      kernelSessionId: 'ses_live_ghost',
      sourceHint: 'user',
      workspaceRoot: ws,
      sessionKind: 'fork',
      title: 'fork #1'
    })
    expect(reg).toEqual({ cherryId: ghostId, created: false })
    expect(getLocalRow(ghostId)).toBeUndefined()

    const listed = await service.listSessions('agent-a', { workspaceKey: key, limit: 50, offset: 0 })
    expect(listed.total).toBe(0)
    expect((await listRootSessions(key)).rows.find((row) => row.id === ghostId)).toBeUndefined()
  })

  it('n5) 2026-12-22 root 根治: 本地逃生门默认列表排除 root mirror ghost（keep 谓词同源）', async () => {
    const ws = makeWorkspace('root-local-fallback-hide')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, insertSession } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    insertSession({
      id: 'session_ghost_local_fallback',
      agent_id: 'agent-a',
      workspace_key: key,
      accessible_paths: [ws],
      source: 'user',
      name: 'eureka',
      model: '',
      agent_session_id: 'ses_ghost_local_fallback',
      configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true }),
      created_at: isoAt(1)
    })
    insertSession({
      id: 'session_real_local_fallback',
      agent_id: 'agent-a',
      workspace_key: key,
      accessible_paths: [ws],
      source: 'user',
      name: '真实会话',
      model: 'deepseek-flash',
      agent_session_id: 'ses_real_local_fallback',
      created_at: isoAt(2)
    })
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const { sessions, total } = await service.listSessions('agent-a', {
      workspaceKey: key,
      includeAllSources: true,
      limit: 20,
      offset: 0
    })
    expect(total).toBe(1)
    expect(sessions.map((session) => session.id)).toEqual(['session_real_local_fallback'])
  })

  it('n6) 2026-12-22 root 根治: materializeDirectoryShadow 拒绝 ghost 目录行（不造 shadow）', async () => {
    const ws = makeWorkspace('root-materialize-ghost')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, getSession: getLocalRow } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    const ghostId = kernelMirrorCherryId('ses_ghost_materialize')
    await upsertRootSession(
      key,
      dirRow(ghostId, {
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: 'ses_ghost_materialize',
        name: 'eureka',
        created_at: isoAt(1)
      })
    )
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const got = await service.getSession('agent-a', ghostId, { workspaceKey: key })
    expect(got).toBeNull()
    expect(getLocalRow(ghostId)).toBeUndefined()
  })

  it('n7) 2026-12-22 第四轮 P1-A: 真实 UI 未命名随机 id 与本地同 kernel mirror 共存 → 保留真实 UI、repair 收敛、不 tombstone', async () => {
    const ws = makeWorkspace('p1a-real-ui-untitled')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, insertSession, getSession: getLocalRow } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    const realUiId = 'session_1797914551923_t2xadjkt1'
    const kernelId = 'ses_video_6k2'
    const mirrorId = kernelMirrorCherryId(kernelId)
    insertSession({
      id: mirrorId,
      agent_id: 'agent-a',
      workspace_key: key,
      accessible_paths: [ws],
      source: 'user',
      name: 'eureka',
      model: '',
      agent_session_id: kernelId,
      configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true }),
      created_at: isoAt(1)
    })
    await upsertRootSession(
      key,
      dirRow(realUiId, {
        agent_id: 'agent-a',
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: kernelId,
        name: '未命名',
        created_at: isoAt(2)
      })
    )
    await upsertRootSession(
      key,
      dirRow(mirrorId, {
        agent_id: 'agent-a',
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: kernelId,
        name: 'eureka',
        created_at: isoAt(3)
      })
    )
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const listed = await service.listSessions('agent-a', { workspaceKey: key, limit: 50, offset: 0 })
    expect(listed.total).toBe(1)
    expect(listed.sessions.map((session) => session.id)).toEqual([realUiId])
    expect(listed.sessions[0]?.name).toBe('未命名')
    const dir = await listRootSessions(key, { limit: 200 })
    expect(dir.rows.map((row) => row.id)).toEqual([realUiId])
    expect(dir.rows[0]?.name).toBe('未命名')
    // 本地 mirror 收敛到真实 UI id，且剥离 mirror 结构性配置
    expect(getLocalRow(mirrorId)).toBeUndefined()
    const converged = getLocalRow(realUiId)
    expect(converged).toBeDefined()
    expect(converged?.agent_session_id).toBe(kernelId)
    expect(String(converged?.configuration ?? '')).not.toContain('"mirror":true')
    const got = await service.getSession('agent-a', realUiId, { workspaceKey: key })
    expect(got?.id).toBe(realUiId)
    expect(got?.name).toBe('未命名')
    await expect(service.getSession('agent-a', mirrorId, { workspaceKey: key })).resolves.toBeNull()
  })

  it('n8) 2026-12-22 第四轮 P2-3: 本地 mirror 真实 title 而目录占位 → 同步 title、不得 tombstone', async () => {
    const ws = makeWorkspace('p2-3-mirror-real-title')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, insertSession, getSession: getLocalRow } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    const kernelId = 'ses_mirror_title'
    const mirrorId = kernelMirrorCherryId(kernelId)
    insertSession({
      id: mirrorId,
      agent_id: 'agent-a',
      workspace_key: key,
      accessible_paths: [ws],
      source: 'user',
      name: '真实标题',
      model: '',
      agent_session_id: kernelId,
      configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true }),
      created_at: isoAt(1)
    })
    await upsertRootSession(
      key,
      dirRow(mirrorId, {
        agent_id: 'agent-a',
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: kernelId,
        name: 'eureka',
        created_at: isoAt(2)
      })
    )
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const listed = await service.listSessions('agent-a', { workspaceKey: key, limit: 50, offset: 0 })
    expect(listed.total).toBe(1)
    expect(listed.sessions[0]?.id).toBe(mirrorId)
    expect(listed.sessions[0]?.name).toBe('真实标题')
    const dir = await listRootSessions(key, { limit: 200 })
    expect(dir.rows.find((row) => row.id === mirrorId)?.name).toBe('真实标题')
    expect(getLocalRow(mirrorId)).toBeDefined()
  })

  it('n9a) 2026-12-22 第四轮 P1-B: 旧随机 id 本地 ghost + 同 id 目录 eureka 行 → getSession null', async () => {
    const ws = makeWorkspace('p1b-old-ghost-dir')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, insertSession } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    const ghostId = 'session_old_ghost_rand_1'
    const kernelId = 'ses_old_ghost_rand_1'
    insertSession({
      id: ghostId,
      agent_id: 'agent-a',
      workspace_key: key,
      accessible_paths: [ws],
      source: 'user',
      name: 'eureka',
      model: '',
      agent_session_id: kernelId,
      configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true }),
      created_at: isoAt(1)
    })
    await upsertRootSession(
      key,
      dirRow(ghostId, {
        agent_id: 'agent-a',
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: kernelId,
        name: 'eureka',
        created_at: isoAt(2)
      })
    )
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    await expect(service.getSession('agent-a', ghostId, { workspaceKey: key })).resolves.toBeNull()
  })

  it('n9b) 2026-12-22 第四轮 P1-B: 本地 mirror 占位但目录同名行已真实改名 → 返回合法名并同步本地', async () => {
    const ws = makeWorkspace('p1b-old-ghost-renamed')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, insertSession, getSession: getLocalRow } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    const ghostId = 'session_old_ghost_rand_2'
    const kernelId = 'ses_old_ghost_rand_2'
    insertSession({
      id: ghostId,
      agent_id: 'agent-a',
      workspace_key: key,
      accessible_paths: [ws],
      source: 'user',
      name: 'eureka',
      model: '',
      agent_session_id: kernelId,
      configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true }),
      created_at: isoAt(1)
    })
    await upsertRootSession(
      key,
      dirRow(ghostId, {
        agent_id: 'agent-a',
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: kernelId,
        name: '真实改名',
        created_at: isoAt(2)
      })
    )
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const got = await service.getSession('agent-a', ghostId, { workspaceKey: key })
    expect(got?.id).toBe(ghostId)
    expect(got?.name).toBe('真实改名')
    expect(getLocalRow(ghostId)?.name).toBe('真实改名')
  })

  it('n9c) 2026-12-22 第四轮 P1-B/P2-4: 旧随机 id 目录 ghost（无合法非 mirror 证据）materialize 拒绝 + getSession null', async () => {
    const ws = makeWorkspace('p1b-materialize-ghost')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, insertSession, getSession: getLocalRow } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    const kernelId = 'ses_remote_ghost_rand'
    insertSession({
      id: kernelMirrorCherryId(kernelId),
      agent_id: 'agent-a',
      workspace_key: key,
      accessible_paths: [ws],
      source: 'user',
      name: 'eureka',
      model: '',
      agent_session_id: kernelId,
      configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true }),
      created_at: isoAt(1)
    })
    const remoteGhostId = 'session_remote_ghost_rand'
    await upsertRootSession(
      key,
      dirRow(remoteGhostId, {
        agent_id: 'agent-a',
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: kernelId,
        name: 'eureka',
        created_at: isoAt(2)
      })
    )
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    await expect(service.getSession('agent-a', remoteGhostId, { workspaceKey: key })).resolves.toBeNull()
    expect(getLocalRow(remoteGhostId)).toBeUndefined()
    expect(getLocalRow(kernelMirrorCherryId(kernelId))).toBeDefined()
  })

  it('n9d) 2026-12-22 第四轮 P2-5: TUI deterministic 未命名（agent_id 空）不可误拒、visible + getSession 可打开', async () => {
    const ws = makeWorkspace('p2-5-tui-untitled')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, getSession: getLocalRow } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    const kernelId = 'ses_tui_untitled'
    const tuiId = kernelMirrorCherryId(kernelId)
    await upsertRootSession(
      key,
      dirRow(tuiId, {
        agent_id: '',
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: kernelId,
        name: '未命名',
        created_at: isoAt(1)
      })
    )
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const listed = await service.listSessions('agent-a', { workspaceKey: key, limit: 50, offset: 0 })
    expect(listed.total).toBe(1)
    expect(listed.sessions[0]?.id).toBe(tuiId)
    const got = await service.getSession('agent-a', tuiId, { workspaceKey: key })
    expect(got?.id).toBe(tuiId)
    expect(got?.name).toBe('未命名')
    expect(getLocalRow(tuiId)).toBeDefined()
  })

  it('n10) 2026-12-22 第四轮 P2-1: fork 配置持久化 + 无标题 未命名 不删 + title 到达幂等补名同步目录', async () => {
    const ws = makeWorkspace('p2-1-fork-untitled-then-title')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, getSession: getLocalRow } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const first = await service.registerKernelMirrorSession({
      kernelSessionId: 'ses_fork_notitle',
      sessionKind: 'fork',
      forkParentSessionId: 'ses_parent_f',
      sourceHint: 'user',
      workspaceRoot: ws
    })
    expect(first?.created).toBe(true)
    const forkId = first!.cherryId
    expect(forkId).toBe(kernelMirrorCherryId('ses_fork_notitle'))
    const local = getLocalRow(forkId)
    expect(local?.name).toBe('未命名')
    const cfg = JSON.parse(String(local?.configuration)) as Record<string, unknown>
    expect(cfg.sessionKind).toBe('fork')
    expect(cfg.forkParentSessionId).toBe('ses_parent_f')

    const listed = await service.listSessions('agent-a', { workspaceKey: key, limit: 50, offset: 0 })
    expect(listed.total).toBe(1)
    expect(listed.sessions[0]?.id).toBe(forkId)

    const second = await service.registerKernelMirrorSession({
      kernelSessionId: 'ses_fork_notitle',
      sessionKind: 'fork',
      forkParentSessionId: 'ses_parent_f',
      title: '父标题 (fork #1)',
      sourceHint: 'user',
      workspaceRoot: ws
    })
    expect(second).toEqual({ cherryId: forkId, created: false })
    expect(getLocalRow(forkId)?.name).toBe('父标题 (fork #1)')
    const dir = await listRootSessions(key, { limit: 200 })
    expect(dir.rows.find((row) => row.id === forkId)?.name).toBe('父标题 (fork #1)')
  })

  it('n11) 2026-12-22 第四轮 P2-2: legacy 无 kernel eureka 仅在本地非 mirror 且有 messages 时保留；空 archived 仍清理', async () => {
    const ws = makeWorkspace('p2-2-legacy-eureka')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, insertSession, db } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    const realId = 'session_real_user_eureka_legacy'
    const emptyId = 'session_empty_user_eureka_legacy'
    insertSession({
      id: realId,
      agent_id: 'agent-a',
      workspace_key: key,
      accessible_paths: [ws],
      source: 'user',
      name: 'eureka',
      model: 'deepseek-flash',
      agent_session_id: null,
      created_at: isoAt(1)
    })
    insertSession({
      id: emptyId,
      agent_id: 'agent-a',
      workspace_key: key,
      accessible_paths: [ws],
      source: 'user',
      name: 'eureka',
      model: 'deepseek-flash',
      agent_session_id: null,
      created_at: isoAt(2)
    })
    db.prepare('INSERT INTO session_messages (id, session_id) VALUES (?, ?)').run(1 as never, realId as never)
    await upsertRootSession(key, dirRow(realId, { workspace_key: key, accessible_paths: [ws], agent_session_id: null, name: 'eureka', content_state: 'archived', created_at: isoAt(1) }))
    await upsertRootSession(key, dirRow(emptyId, { workspace_key: key, accessible_paths: [ws], agent_session_id: null, name: 'eureka', content_state: 'archived', created_at: isoAt(2) }))
    await upsertRootSession(key, dirRow('session_legacy_ghost_no_local', { workspace_key: key, accessible_paths: [ws], agent_session_id: null, name: 'eureka', content_state: 'archived', created_at: isoAt(3) }))
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const listed = await service.listSessions('agent-a', { workspaceKey: key, limit: 50, offset: 0 })
    expect(listed.total).toBe(1)
    expect(listed.sessions[0]?.id).toBe(realId)
    const dir = await listRootSessions(key, { limit: 200 })
    expect(dir.rows.map((row) => row.id)).toEqual([realId])
  })

  it('n12) 2026-12-22 第五轮 P2-A: 远端随机 id 真实用户 eureka（无本地 mirror 映射）保守保留 → 列表可见 + getSession/materialize 不拒', async () => {
    const ws = makeWorkspace('p2-4-remote-random-eureka')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, getSession: getLocalRow } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    const remoteId = 'session_remote_random_eureka_real'
    await upsertRootSession(
      key,
      dirRow(remoteId, {
        agent_id: 'agent-a',
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: 'ses_remote_random_eureka_real',
        name: 'eureka',
        created_at: isoAt(1)
      })
    )
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    // 目录回退 materialize 不得无证据拒绝合法远端 eureka
    const got = await service.getSession('agent-a', remoteId, { workspaceKey: key })
    expect(got?.id).toBe(remoteId)
    expect(got?.name).toBe('eureka')
    expect(getLocalRow(remoteId)).toBeDefined()

    const listed = await service.listSessions('agent-a', { workspaceKey: key, limit: 50, offset: 0 })
    expect(listed.total).toBe(1)
    expect(listed.sessions.map((session) => session.id)).toEqual([remoteId])
    expect(listed.sessions[0]?.name).toBe('eureka')
    const dir = await listRootSessions(key, { limit: 200 })
    expect(dir.rows.find((row) => row.id === remoteId)?.name).toBe('eureka')
  })

  it('n12b) 2026-12-22 第五轮 P2-A: 远端随机 id eureka ghost 有本地同 kernel mirror 映射证据 → tombstone（本地行不删）', async () => {
    const ws = makeWorkspace('p2-4-remote-random-eureka-ghost-evidence')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, insertSession, getSession: getLocalRow } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    const kernelId = 'ses_remote_random_eureka_ghost_ev'
    const mirrorId = kernelMirrorCherryId(kernelId)
    insertSession({
      id: mirrorId,
      agent_id: 'agent-a',
      workspace_key: key,
      accessible_paths: [ws],
      source: 'user',
      name: 'eureka',
      model: '',
      agent_session_id: kernelId,
      configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true }),
      created_at: isoAt(1)
    })
    const ghostId = 'session_remote_random_eureka_ghost_ev'
    await upsertRootSession(
      key,
      dirRow(ghostId, {
        agent_id: 'agent-a',
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: kernelId,
        name: 'eureka',
        created_at: isoAt(2)
      })
    )
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const listed = await service.listSessions('agent-a', { workspaceKey: key, limit: 50, offset: 0 })
    expect(listed.total).toBe(0)
    const dir = await listRootSessions(key, { limit: 200 })
    expect(dir.rows.find((row) => row.id === ghostId)).toBeUndefined()
    expect(getLocalRow(mirrorId)).toBeDefined()
  })

  it('n12c) 2026-12-22 第五轮 P3: 真实 UI 未命名 + 本地同 kernel mirror 有真实 title → 真实 UI 行保留 未命名、不被 realTitleAtKernel 改名/删除；同 id mirror 真实 title 仍同步（n8 保持）', async () => {
    const ws = makeWorkspace('p3-real-ui-untitled-mirror-title')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, insertSession, getSession: getLocalRow } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    const kernelId = 'ses_real_ui_untitled_with_mirror_title'
    const mirrorId = kernelMirrorCherryId(kernelId)
    insertSession({
      id: mirrorId,
      agent_id: 'agent-a',
      workspace_key: key,
      accessible_paths: [ws],
      source: 'user',
      name: '镜像真实标题',
      model: '',
      agent_session_id: kernelId,
      configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true }),
      created_at: isoAt(1)
    })
    const realUiId = 'session_1797914551999_real_ui_untitled'
    await upsertRootSession(
      key,
      dirRow(realUiId, {
        agent_id: 'agent-a',
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: kernelId,
        name: '未命名',
        created_at: isoAt(2)
      })
    )
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const listed = await service.listSessions('agent-a', { workspaceKey: key, limit: 50, offset: 0 })
    expect(listed.total).toBe(1)
    expect(listed.sessions.map((session) => session.id)).toEqual([realUiId])
    expect(listed.sessions[0]?.name).toBe('未命名')
    const dir = await listRootSessions(key, { limit: 200 })
    const realUiRow = dir.rows.find((row) => row.id === realUiId)
    expect(realUiRow).toBeDefined()
    expect(realUiRow?.name).toBe('未命名')
    // 本地 mirror 收敛到真实 UI id，但真实 UI 未命名不得被镜像真实 title 覆盖
    expect(getLocalRow(mirrorId)).toBeUndefined()
    expect(getLocalRow(realUiId)?.name).toBe('未命名')
    const got = await service.getSession('agent-a', realUiId, { workspaceKey: key })
    expect(got?.id).toBe(realUiId)
    expect(got?.name).toBe('未命名')
  })

  it('n12d) 2026-12-22 第五轮 P3: 同 id 本地 mirror 真实 title + 目录占位 → 仍同步 title（n8 语义保持）', async () => {
    const ws = makeWorkspace('p3-same-id-mirror-title-sync')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, insertSession } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    const kernelId = 'ses_same_id_mirror_title'
    const mirrorId = kernelMirrorCherryId(kernelId)
    insertSession({
      id: mirrorId,
      agent_id: 'agent-a',
      workspace_key: key,
      accessible_paths: [ws],
      source: 'user',
      name: '同 id 真实标题',
      model: '',
      agent_session_id: kernelId,
      configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true }),
      created_at: isoAt(1)
    })
    await upsertRootSession(
      key,
      dirRow(mirrorId, {
        agent_id: 'agent-a',
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: kernelId,
        name: 'eureka',
        created_at: isoAt(2)
      })
    )
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const listed = await service.listSessions('agent-a', { workspaceKey: key, limit: 50, offset: 0 })
    expect(listed.total).toBe(1)
    expect(listed.sessions[0]?.name).toBe('同 id 真实标题')
    const dir = await listRootSessions(key, { limit: 200 })
    expect(dir.rows.find((row) => row.id === mirrorId)?.name).toBe('同 id 真实标题')
  })

  it('n13) 2026-12-22 第四轮 P3: listGateSessions 过滤本地 ghost root mirror，保留真实行与 fork 占位行', async () => {
    const ws = makeWorkspace('p3-gate-filter')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, insertSession } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    insertSession({
      id: 'session_gate_ghost',
      agent_id: 'agent-a',
      workspace_key: key,
      accessible_paths: [ws],
      source: 'user',
      name: 'eureka',
      model: '',
      agent_session_id: 'ses_gate_ghost',
      configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true }),
      created_at: isoAt(1)
    })
    insertSession({
      id: 'session_gate_real',
      agent_id: 'agent-a',
      workspace_key: key,
      accessible_paths: [ws],
      source: 'user',
      name: '真实会话',
      model: 'deepseek-flash',
      agent_session_id: 'ses_gate_real',
      created_at: isoAt(2)
    })
    insertSession({
      id: 'session_gate_fork_untitled',
      agent_id: 'agent-a',
      workspace_key: key,
      accessible_paths: [ws],
      source: 'user',
      name: '未命名',
      model: '',
      agent_session_id: 'ses_gate_fork',
      configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true, sessionKind: 'fork' }),
      created_at: isoAt(3)
    })
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const rows = await service.listGateSessions()
    const ids = rows.map((row) => row.id)
    expect(ids).toContain('session_gate_real')
    expect(ids).toContain('session_gate_fork_untitled')
    expect(ids).not.toContain('session_gate_ghost')
  })

  it('h) syncRootSessionToDirectory 不回滚目录已存在新名；目录缺失行仍写入本地 name', async () => {
    const ws = makeWorkspace('sync-preserve-name')
    const key = workspaceKeyOf(ws)
    const ws2 = makeWorkspace('sync-missing-row')
    const key2 = workspaceKeyOf(ws2)
    const { database, insertSession, seedAgent } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws])
    insertSession({
      id: 'session-sync-name',
      agent_id: 'agent-a',
      workspace_key: key,
      accessible_paths: [ws],
      source: 'user',
      agent_session_id: 'ses_sync_name',
      name: 'local-old-name',
      created_at: isoAt(1)
    })
    await upsertRootSession(
      key,
      dirRow('session-sync-name', {
        workspace_key: key,
        accessible_paths: [ws],
        agent_session_id: 'ses_sync_name',
        name: 'directory-new-name',
        created_at: isoAt(1)
      })
    )
    insertSession({
      id: 'session-sync-missing',
      agent_id: 'agent-a',
      workspace_key: key2,
      accessible_paths: [ws2],
      source: 'user',
      agent_session_id: 'ses_sync_missing',
      name: 'local-only-name',
      created_at: isoAt(2)
    })
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    await service.syncRootSessionToDirectory('session-sync-name')
    const dir = await listRootSessions(key)
    expect(dir.rows.find((row) => row.id === 'session-sync-name')?.name).toBe('directory-new-name')

    await service.syncRootSessionToDirectory('session-sync-missing')
    const dir2 = await listRootSessions(key2)
    expect(dir2.rows.find((row) => row.id === 'session-sync-missing')?.name).toBe('local-only-name')
  })
})
