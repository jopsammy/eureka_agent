/**
 * E62（F14d/SB8/L4）会话工程仓维度——同仓一致 / 异仓隔离求值（红侧先行）。
 *
 * 变更档：.trae/documents/20261002_模块0_会话工程仓维度E62.md（第三章 3.6/3.9，B 案）。
 * 2026-11-16 会话目录架构重写：原 JSONL 共享索引的「远端合并 / append 索引」断言已不成立，
 * 本文件保留仍成立的 workspace 谓词 / 搬仓 / 删除用例，并把索引断言改写为目录语义
 * （<workspace>/.eureka/sessions.index.db 单源分页 + tombstone）。
 *
 * harness 口径（与 SessionService.e19.test.ts 同源）：drizzle 链上捕获 SQL 条件 →
 * SQLiteSyncDialect 编译 → 真 node:SQLite 内存库求值；目录侧走真实临时 workspace +
 * 真实 libsql。
 *
 * 断言句式（目录语义）：
 * - A1 本地逃生门 workspace 谓词（includeAllSources）/ A3 缺省不变（回归锚）
 * - A4 目录远端行进列表（摘要）/ A5 目录不串仓 / A4-dedup 本地行权威
 * - A6 创建写目录 / A7 搬仓自愈 / A8 删除墓碑
 * - F-04 改名刷新目录 / 子会话与核镜像不写目录
 */
import { afterAll, afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

// E62 观测面需要真实文件系统（<workspace>/.eureka 目录库）：撤销 tests/main.setup.ts 的
// 全局空壳 mock（fs/os/path）——索引读写/tmpdir/路径连接全部走真实现。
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

// rolldown-vite 下别名形式 vi.mock 拦截不稳定（与 SessionService.test.ts 同源），
// 绝对路径 mock 双保险钉死。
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
import { SQL } from 'drizzle-orm'
import { SQLiteSyncDialect } from 'drizzle-orm/sqlite-core'

import { agentsTable, channelsTable, sessionMessagesTable, sessionsTable, taskRunLogsTable } from '../../database/schema'
import {
  closeWorkspaceDirectoryClientsForTests,
  listRootSessions,
  tombstoneRootSession,
  upsertRootSession,
  type RootSessionRow
} from '../workspaceSessionDirectory'
import { workspaceKeyOf } from '../workspaceKey'
import { SessionService } from '../SessionService'

const dialect = new SQLiteSyncDialect({})

type Row = Record<string, unknown>

/**
 * 真 SQLite 内存库 + drizzle 链契约 harness（e19 同款 + E62 增量）：
 * - sessions 表含 workspace_key 列（E62 分组键）。
 * - insert/update/delete/transaction 全落真 SQL：delete 返回 rowsAffected
 *   （deleteSession 消费）；transaction 直通回调（harness 单线程语义等价）；
 *   update set 值支持 drizzle SQL 模板（createSession 的 sort_order +1）。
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

  // drizzle 表对象按引用比较（e19 同款）；deleteSession 链触及的表逐一登记，
  // 未登记的缺省路由 sessions（select/list 主链）。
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
        // drizzle set 的 key 是 schema 属性名（如 sessionId），SQLite 列名是
        // snake_case（session_id）——统一转换后再编译 SET 片段。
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
      `INSERT INTO sessions (id, agent_type, agent_id, name, model, agent_session_id, parent_session_id, accessible_paths, source, workspace_key, configuration, sort_order, created_at, updated_at)
       VALUES (?, ?, ?, ?, '', ?, ?, ?, ?, ?, ?, 0, ?, ?)`
    ).run(
      row.id as never,
      (row.agent_type ?? 'eureka') as never,
      (row.agent_id ?? 'agent-a') as never,
      (row.name ?? row.id) as never,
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

  const seedAgent = (agentId: string, accessiblePaths: string[]) => {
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

/** 每用例独立临时仓目录（目录库的落点真相）。 */
const makeWorkspace = (label: string): string => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), `e62-${label}-`))
  tempDirs.push(dir)
  return dir
}

/** 目录行载荷（schema 合法；source 恒 user / parent null 才准入）。 */
const directoryRow = (id: string, overrides: Partial<RootSessionRow> = {}): RootSessionRow => ({
  id,
  agent_id: 'agent-a',
  agent_type: 'eureka',
  name: id,
  model: 'deepseek-flash',
  source: 'user',
  parent_session_id: null,
  accessible_paths: [],
  workspace_key: null,
  created_at: '2026-10-01T00:00:00.000Z',
  updated_at: '2026-10-01T00:00:00.000Z',
  ...overrides
})

/**
 * libsql（@libsql/client local file）在 vitest 环境下 close() 后文件句柄仍锁到
 * worker 进程退出。afterEach 只做一次 best-effort 删除，未删掉的目录在文件结束时汇总告知
 *（测试环境限制 D-T3，不作为产品断言）。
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
  await cleanupTempDirs()
})

afterAll(() => {
  if (leftoverDirs.length > 0) {
    console.info(
      `[SessionService.e62.test cleanup] ${leftoverDirs.length} temp dir(s) retained ` +
        '(libsql file handles release only at worker exit): ' +
        leftoverDirs.join(', ')
    )
  }
})

const directoryRowById = async (workspaceDir: string, id: string): Promise<RootSessionRow | undefined> => {
  const { rows } = await listRootSessions(workspaceKeyOf(workspaceDir), { limit: 200, offset: 0 })
  return rows.find((row) => row.id === id)
}

describe('E62 · listSessions workspace 谓词（A1 本地逃生门 / A3 缺省不变）', () => {
  const service = SessionService.getInstance()

  beforeEach(() => {
    vi.clearAllMocks()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('A1：本地逃生门（includeAllSources）显式仓视图严格 = 本仓行；NULL 行与异仓行均被隔离', async () => {
    // 2026-12-17 人类裁决（左侧会话栏按当前工程仓严格过滤）：推翻旧口径「workspace_key = key
    // OR workspace_key IS NULL」（该口径把存量 NULL 旧行泄漏到所有工程仓）。严格谓词只命中本仓行。
    const ws = makeWorkspace('a1')
    const key = workspaceKeyOf(ws)
    const { database, insertSession } = makeRealSqliteHarness()
    insertSession({ id: 'session-wa', workspace_key: key, source: 'user' })
    insertSession({ id: 'session-wb', workspace_key: 'w-b', source: 'user' })
    insertSession({ id: 'session-null', workspace_key: null, source: 'user' })

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const { sessions, total } = await service.listSessions('agent-a', {
      workspaceKey: key,
      includeAllSources: true
    })

    const ids = sessions.map((s) => s.id).sort()
    expect(ids).toEqual(['session-wa'])
    expect(total).toBe(1)
  })

  it('A3：缺省不加谓词——既有调用方行为不变（回归锚，恒绿）', async () => {
    const { database, insertSession } = makeRealSqliteHarness()
    insertSession({ id: 'session-wa', workspace_key: 'w-a', source: 'user' })
    insertSession({ id: 'session-wb', workspace_key: 'w-b', source: 'user' })
    insertSession({ id: 'session-null', workspace_key: null, source: 'user' })

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const { sessions, total } = await service.listSessions('agent-a')

    expect(sessions.map((s) => s.id).sort()).toEqual(['session-null', 'session-wa', 'session-wb'])
    expect(total).toBe(3)
  })
})

describe('E62 · createSession 写入 workspace_key + 目录投影（A6）', () => {
  const service = SessionService.getInstance()

  beforeEach(() => {
    vi.clearAllMocks()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('A6：accessible_paths[0] 创建 → DB 行 workspace_key = 归一化键；目录出现该根行', async () => {
    const ws1 = makeWorkspace('ws1')
    const { database, seedAgent, getSession } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws1])

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const created = await service.createSession('agent-a', {})

    const row = getSession(created!.id)
    expect(row?.workspace_key).toBe(workspaceKeyOf(ws1))
    const dirRow = await directoryRowById(ws1, created!.id)
    expect(dirRow).toBeDefined()
    expect(dirRow?.source).toBe('user')
    expect(dirRow?.parent_session_id).toBeNull()
  })

  it('A6-null：无 accessible_paths → workspace_key 保持 NULL（默认仓语义）', async () => {
    const { database, seedAgent, getSession } = makeRealSqliteHarness()
    seedAgent('agent-a', [])

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const created = await service.createSession('agent-a', {})

    expect(getSession(created!.id)?.workspace_key).toBeNull()
  })

  it('WP-A 新会话优先继承当前/最近活动会话的工程仓（不继承 agent 旧默认 D:\\eureka_agent）', async () => {
    const defaultRoot = makeWorkspace('wp-a-default')
    const activeRoot = makeWorkspace('wp-a-active')
    const { database, seedAgent, getSession, insertSession } = makeRealSqliteHarness()
    seedAgent('agent-a', [defaultRoot])
    insertSession({
      id: 'session-active',
      accessible_paths: [activeRoot],
      workspace_key: workspaceKeyOf(activeRoot),
      source: 'user',
      updated_at: '2026-12-14T10:00:00.000Z'
    })

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const created = await service.createSession('agent-a', {})
    const row = getSession(created!.id)
    expect(row?.workspace_key).toBe(workspaceKeyOf(activeRoot))
    expect(JSON.parse(String(row?.accessible_paths))).toEqual([activeRoot])
  })

  it('WP-A 收口：活动会话显式空根 → 新会话继承 []（不继承 agent 默认 eureka_agent）', async () => {
    const defaultRoot = makeWorkspace('wp-a-default-empty')
    const { database, seedAgent, getSession, insertSession } = makeRealSqliteHarness()
    seedAgent('agent-a', [defaultRoot])
    insertSession({
      id: 'session-emptyroot',
      accessible_paths: [],
      workspace_key: null,
      source: 'user',
      updated_at: '2026-12-14T12:00:00.000Z'
    })

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const created = await service.createSession('agent-a', {})
    const row = getSession(created!.id)
    expect(row?.workspace_key).toBeNull()
    expect(JSON.parse(String(row?.accessible_paths))).toEqual([])
  })
})

describe('WP-A · updateSession 允许删除最后一个 root（空数组持久化不回滚）', () => {
  const service = SessionService.getInstance()

  beforeEach(() => {
    vi.clearAllMocks()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('accessible_paths=[] → 成功持久化 [] + workspace_key=null（不再 500），旧仓目录 tombstone', async () => {
    const ws1 = makeWorkspace('wp-a-empty')
    const { database, seedAgent, getSession } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws1])
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const created = await service.createSession('agent-a', {})
    expect(getSession(created!.id)?.workspace_key).toBe(workspaceKeyOf(ws1))

    const updated = await service.updateSession('agent-a', created!.id, {
      accessible_paths: []
    } as never)
    expect(updated).not.toBeNull()
    const row = getSession(created!.id)
    expect(row?.workspace_key).toBeNull()
    expect(JSON.parse(String(row?.accessible_paths))).toEqual([])
    const oldDir = await listRootSessions(workspaceKeyOf(ws1), { limit: 200, offset: 0 })
    expect(oldDir.rows.find((entry) => entry.id === created!.id)).toBeUndefined()
  })
})

describe('WP-A · registerKernelMirrorSession 无父行时优先所属会话根而非 agent 默认', () => {
  const service = SessionService.getInstance()

  beforeEach(() => {
    vi.clearAllMocks()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('所属/最近活动会话根存在 → 镜像行继承其 accessible_paths', async () => {
    const agentDefaultRoot = makeWorkspace('wp-a-mirror-default')
    const ownerRoot = makeWorkspace('wp-a-mirror-owner')
    const { database, seedAgent, getSession, insertSession } = makeRealSqliteHarness()
    seedAgent('agent-a', [agentDefaultRoot])
    insertSession({
      id: 'session-owner',
      accessible_paths: [ownerRoot],
      workspace_key: workspaceKeyOf(ownerRoot),
      source: 'user',
      updated_at: '2026-12-14T11:00:00.000Z'
    })
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const mirror = await service.registerKernelMirrorSession({
      kernelSessionId: 'ses_wp_a_mirror',
      title: 'mirror-owner-root (fork #1)',
      sessionKind: 'fork'
    })
    expect(mirror?.created).toBe(true)
    const row = getSession(mirror!.cherryId)
    expect(JSON.parse(String(row?.accessible_paths))).toEqual([ownerRoot])
  })

  it('WP-A 收口：所属会话显式空根 → 镜像行保留 []（不回退 agent 默认 eureka_agent）', async () => {
    const agentDefaultRoot = makeWorkspace('wp-a-mirror-default-empty')
    const { database, seedAgent, getSession, insertSession } = makeRealSqliteHarness()
    seedAgent('agent-a', [agentDefaultRoot])
    insertSession({
      id: 'session-owner-empty',
      accessible_paths: [],
      workspace_key: null,
      source: 'user',
      updated_at: '2026-12-14T12:30:00.000Z'
    })
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const mirror = await service.registerKernelMirrorSession({
      kernelSessionId: 'ses_wp_a_mirror_empty',
      title: 'mirror-empty-owner-root (fork #1)',
      sessionKind: 'fork'
    })
    expect(mirror?.created).toBe(true)
    const row = getSession(mirror!.cherryId)
    expect(JSON.parse(String(row?.accessible_paths))).toEqual([])
    expect(row?.workspace_key).toBeNull()
  })
})

describe('E62 · deleteSession tombstone（A8）', () => {
  const service = SessionService.getInstance()

  beforeEach(() => {
    vi.clearAllMocks()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('A8：仓内会话删除 → 目录行不再出现在 list（tombstone）', async () => {
    const ws1 = makeWorkspace('ws1')
    const { database, seedAgent } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws1])

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const created = await service.createSession('agent-a', {})
    const deleted = await service.deleteSession('agent-a', created!.id)

    expect(deleted).toBe(true)
    const dirRow = await directoryRowById(ws1, created!.id)
    expect(dirRow).toBeUndefined()
  })
})

describe('E62 · updateSession 搬仓闭环（A7）', () => {
  const service = SessionService.getInstance()

  beforeEach(() => {
    vi.clearAllMocks()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('A7：accessible_paths 换仓 → 旧仓目录 tombstone + 新仓目录有行 + DB workspace_key 更新', async () => {
    const ws1 = makeWorkspace('ws1')
    const ws2 = makeWorkspace('ws2')
    const { database, seedAgent, getSession } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws1])

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const created = await service.createSession('agent-a', {})
    await service.updateSession('agent-a', created!.id, {
      name: 'moved',
      accessible_paths: [ws2]
    } as never)

    expect(getSession(created!.id)?.workspace_key).toBe(workspaceKeyOf(ws2))

    const oldDir = await listRootSessions(workspaceKeyOf(ws1), { limit: 200, offset: 0 })
    expect(oldDir.rows.find((row) => row.id === created!.id)).toBeUndefined()

    const newDirRow = await directoryRowById(ws2, created!.id)
    expect(newDirRow).toBeDefined()
    expect(newDirRow?.name).toBe('moved')
  })
})

describe('E62 · 目录可见性 / 不串仓 / 本地行权威 / 墓碑（A4 / A5 / A4-dedup）', () => {
  const service = SessionService.getInstance()

  beforeEach(() => {
    vi.clearAllMocks()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('A4：目录中的远端根行 → 本地列表可见（摘要）；total 计入', async () => {
    const ws1 = makeWorkspace('ws1')
    const key1 = workspaceKeyOf(ws1)
    const { database, insertSession } = makeRealSqliteHarness()
    insertSession({ id: 'session-local-wa', workspace_key: key1, source: 'user' })
    await upsertRootSession(workspaceKeyOf(ws1), directoryRow('session_remote_1', { workspace_key: key1 }))

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const { sessions, total } = await service.listSessions('agent-a', { workspaceKey: key1 })

    const ids = sessions.map((s) => s.id).sort()
    expect(ids).toEqual(['session-local-wa', 'session_remote_1'])
    expect(total).toBe(2)
    const remote = sessions.find((s) => s.id === 'session_remote_1')
    expect(remote?.description).toBeUndefined()
  })

  it('A5：异仓视图不合并 ws1 的目录远端行（目录不串仓）', async () => {
    const ws1 = makeWorkspace('ws1')
    const ws2 = makeWorkspace('ws2')
    const key2 = workspaceKeyOf(ws2)
    const { database, insertSession } = makeRealSqliteHarness()
    insertSession({ id: 'session-local-wb', workspace_key: key2, source: 'user' })
    await upsertRootSession(workspaceKeyOf(ws1), directoryRow('session_remote_1', { workspace_key: workspaceKeyOf(ws1) }))

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const { sessions, total } = await service.listSessions('agent-a', { workspaceKey: key2 })

    expect(sessions.map((s) => s.id)).toEqual(['session-local-wb'])
    expect(total).toBe(1)
  })

  it('A4-dedup：本地已有同 id 行不重复叠加；目录 name 为显示权威（跨实例改名最终一致）', async () => {
    const ws1 = makeWorkspace('ws1')
    const key1 = workspaceKeyOf(ws1)
    const { database, insertSession, db } = makeRealSqliteHarness()
    insertSession({ id: 'session_remote_1', name: 'local-old-name', workspace_key: key1, source: 'user' })
    await upsertRootSession(
      workspaceKeyOf(ws1),
      directoryRow('session_remote_1', { name: 'directory-new-name', workspace_key: key1 })
    )

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    // 2026-12-18 全量统一：去重不叠加；显示字段以目录行为权威（仅返回对象覆盖，不改本地 DB）。
    const { sessions, total } = await service.listSessions('agent-a', { workspaceKey: key1 })

    expect(sessions.length).toBe(1)
    expect(sessions[0].name).toBe('directory-new-name')
    expect(total).toBe(1)
    const localRow = db.prepare('SELECT name FROM sessions WHERE id = ?').get('session_remote_1') as {
      name: string
    }
    expect(localRow.name).toBe('local-old-name')
  })

  it('目录墓碑：tombstone 行从列表视图剔除', async () => {
    const ws1 = makeWorkspace('ws1')
    const key1 = workspaceKeyOf(ws1)
    const { database } = makeRealSqliteHarness()
    await upsertRootSession(workspaceKeyOf(ws1), directoryRow('session_remote_1', { workspace_key: key1 }))
    await tombstoneRootSession(workspaceKeyOf(ws1), 'session_remote_1')

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const { sessions, total } = await service.listSessions('agent-a', { workspaceKey: key1 })

    expect(sessions.filter((s) => s.id === 'session_remote_1').length).toBe(0)
    expect(total).toBe(0)
  })
})

describe('F-04 · 目录投影（改名 / 子会话 / 核镜像）', () => {
  const service = SessionService.getInstance()

  beforeEach(() => {
    vi.clearAllMocks()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('改名（不搬仓）→ 目录行 name 更新', async () => {
    const ws1 = makeWorkspace('f04-rename')
    const { database, seedAgent, getSession } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws1])

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const created = await service.createSession('agent-a', {})
    await service.updateSession('agent-a', created!.id, { name: 'f29: 校核 load-list' } as never)

    expect(getSession(created!.id)?.name).toBe('f29: 校核 load-list')
    const dirRow = await directoryRowById(ws1, created!.id)
    expect(dirRow?.name).toBe('f29: 校核 load-list')
  })

  it('registerChildSession（治理）→ 子会话不写目录；重复登记幂等', async () => {
    const ws1 = makeWorkspace('f04-child')
    const key1 = workspaceKeyOf(ws1)
    const { database, insertSession } = makeRealSqliteHarness()
    insertSession({ id: 'session_parent', workspace_key: key1, source: 'user' })

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const childId = await service.registerChildSession('session_parent', 'ses_child_kernel', 'Homura', {
      kind: 'governance',
      taskSummary: '写治理锚点: cp-1'
    })
    expect(childId).toBeTruthy()

    const dir = await listRootSessions(key1, { limit: 200, offset: 0 })
    expect(dir.rows.find((row) => row.id === childId)).toBeUndefined()

    const second = await service.registerChildSession('session_parent', 'ses_child_kernel', 'Homura', {
      kind: 'governance',
      taskSummary: '写治理锚点: cp-1'
    })
    expect(second).toBe(childId)
    const after = await listRootSessions(key1, { limit: 200, offset: 0 })
    expect(after.rows.filter((row) => row.id === childId).length).toBe(0)
  })

  it('registerKernelMirrorSession（出生登记）→ root kernel-mirror 行写目录（2026-12-16 修）', async () => {
    const ws1 = makeWorkspace('f04-mirror')
    const key1 = workspaceKeyOf(ws1)
    const { database, seedAgent } = makeRealSqliteHarness()
    seedAgent('agent-a', [ws1])

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const res = await service.registerKernelMirrorSession({
      kernelSessionId: 'ses_mirror_1',
      title: '子任务标题 (fork #1)',
      sessionKind: 'fork'
    })
    expect(res?.created).toBe(true)

    // 2026-12-16：fork child 即 root kernel-mirror（无父锚、source=user）→ 必须写目录，左侧才可见。
    const dir = await listRootSessions(key1, { limit: 200, offset: 0 })
    expect(dir.rows.find((row) => row.id === res!.cherryId)).toBeDefined()
    expect(dir.total).toBe(1)
  })
})

describe('2026-12-17 · 左侧会话栏按当前工程仓严格过滤（A 仓 NULL 旧行不泄漏 / backfill 不灌错仓 / 目录自愈）', () => {
  const service = SessionService.getInstance()

  beforeEach(() => {
    vi.clearAllMocks()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('严格过滤：查询 B 仓时，A 仓 NULL workspace_key 旧行不返回；B 仓自己的行正常返回', async () => {
    const wsA = makeWorkspace('strict-a')
    const wsB = makeWorkspace('strict-b')
    const keyA = workspaceKeyOf(wsA)
    const keyB = workspaceKeyOf(wsB)
    const { database, insertSession } = makeRealSqliteHarness()
    insertSession({
      id: 'session-legacy-a-null',
      accessible_paths: [wsA],
      workspace_key: null,
      source: 'user',
      configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true })
    })
    insertSession({ id: 'session-a', accessible_paths: [wsA], workspace_key: keyA, source: 'user' })
    insertSession({ id: 'session-b', accessible_paths: [wsB], workspace_key: keyB, source: 'user' })

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const { sessions, total } = await service.listSessions('agent-a', {
      workspaceKey: keyB,
      includeAllSources: true
    })
    expect(sessions.map((s) => s.id)).toEqual(['session-b'])
    expect(total).toBe(1)
    expect(sessions.find((s) => s.id === 'session-legacy-a-null')).toBeUndefined()
  })

  it('backfill 不灌错仓 NULL 行：仅本仓行 + 按 accessible_paths 派生归属本仓的 NULL 根镜像入目录', async () => {
    const wsA = makeWorkspace('backfill-own-a')
    const wsB = makeWorkspace('backfill-own-b')
    const keyB = workspaceKeyOf(wsB)
    const { database, insertSession } = makeRealSqliteHarness()
    // 存量旧行：NULL workspace_key 但属于 A 仓 → 不得灌进 B 仓目录
    insertSession({
      id: 'session-a-legacy-null',
      accessible_paths: [wsA],
      workspace_key: null,
      source: 'user',
      configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true }),
      agent_session_id: 'ses_a_legacy'
    })
    // 尚未迁移但按 accessible_paths 属于 B 仓的 NULL 根镜像 → 兼容纳入
    insertSession({
      id: 'session-b-legacy-null',
      accessible_paths: [wsB],
      workspace_key: null,
      source: 'user',
      configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true }),
      agent_session_id: 'ses_b_legacy'
    })
    insertSession({
      id: 'session-b-own',
      accessible_paths: [wsB],
      workspace_key: keyB,
      source: 'user',
      agent_session_id: 'ses_b_own'
    })

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const { sessions, total } = await service.listSessions('agent-a', { workspaceKey: keyB, limit: 20, offset: 0 })
    expect(sessions.map((s) => s.id).sort()).toEqual(['session-b-legacy-null', 'session-b-own'])
    expect(total).toBe(2)

    const dir = await listRootSessions(keyB, { limit: 200, offset: 0 })
    expect(dir.rows.map((row) => row.id).sort()).toEqual(['session-b-legacy-null', 'session-b-own'])
  })

  it('目录错仓行 self-heal：本地有行且有效归属 ≠ 当前仓 → tombstone；无本地行的远端行不误删', async () => {
    const wsA = makeWorkspace('heal-a')
    const wsB = makeWorkspace('heal-b')
    const keyA = workspaceKeyOf(wsA)
    const keyB = workspaceKeyOf(wsB)
    const { database, insertSession } = makeRealSqliteHarness()
    insertSession({ id: 'session-a-local', accessible_paths: [wsA], workspace_key: keyA, source: 'user' })
    insertSession({ id: 'session-b-local', accessible_paths: [wsB], workspace_key: keyB, source: 'user' })
    // 尚未回填的 NULL 本地行（accessible_paths 属 A 仓）——有效归属由派生得到 keyA
    insertSession({ id: 'session-a-legacy-null', accessible_paths: [wsA], workspace_key: null, source: 'user' })

    // 模拟被污染的 B 仓目录：两条错仓行（本地有据可查）+ 一条无本地行的远端行
    await upsertRootSession(keyB, directoryRow('session-a-local', { workspace_key: keyB, name: 'wrong-a' }))
    await upsertRootSession(
      keyB,
      directoryRow('session-a-legacy-null', { workspace_key: keyB, name: 'wrong-a-null', agent_session_id: null })
    )
    await upsertRootSession(
      keyB,
      directoryRow('session-remote-only', { workspace_key: keyB, name: 'remote-only', agent_session_id: null })
    )

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const { sessions, total } = await service.listSessions('agent-a', { workspaceKey: keyB, limit: 50, offset: 0 })
    expect(sessions.map((s) => s.id).sort()).toEqual(['session-b-local', 'session-remote-only'])
    expect(total).toBe(2)

    const dir = await listRootSessions(keyB, { limit: 200, offset: 0 })
    const dirIds = dir.rows.map((row) => row.id).sort()
    expect(dirIds).toEqual(['session-b-local', 'session-remote-only'])
  })
})
