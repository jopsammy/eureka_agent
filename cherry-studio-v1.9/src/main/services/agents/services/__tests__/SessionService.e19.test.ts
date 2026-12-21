/**
 * E19（T9-J.3）通道A红侧——面①左栏镜像排除 + 面②镜像幂等补锚 / 自愈自指防御。
 *
 * 变更档：.trae/documents/20260928_模块0_E19会话来源归一与委派区.md（第三章 A1/A2/A3）。
 * 设计依据：evidence/T9J/j1_recon.md §四（判据①「左栏零 subagent」失败关闭分支）+
 *   §五.1/§五.2（谓词收紧 / 幂等补锚 / 自指排除）。
 *
 * harness 口径（与既有 SessionService.test.ts 的 mock DB 不同）：drizzle 链上捕获
 * SQL 条件 → 经 SQLiteSyncDialect 编译 → 在真 node:SQLite 内存库求值。谓词语义
 * （IS NULL / eq / ne / json_extract / IS NOT 的 NULL 安全性）由真 SQLite 契约承担，
 * 零 mock 镜像——红/绿均是对真实生成 SQL 的行为断言。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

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

import { DatabaseSync } from 'node:sqlite'
import { SQLiteSyncDialect } from 'drizzle-orm/sqlite-core'

import { agentsTable } from '../../database/schema'
import { SessionService } from '../SessionService'

const dialect = new SQLiteSyncDialect({})

type Row = Record<string, unknown>

/**
 * 真 SQLite 内存库 + drizzle 链契约 harness：
 * - select(fields?).from(table).where(cond?) → 链式 thenable（orderBy/limit/offset
 *   透传）；fields 含 count 键 = 聚合计数形态（listSessions total）。
 * - insert(table).values(row) → 真INSERT（UNIQUE 约束真实生效）。
 * - update(table).set(s).where(cond) → 真UPDATE（谓词真 SQLite 求值）。
 */
function makeRealSqliteHarness() {
  const db = new DatabaseSync(':memory:')
  db.exec(`CREATE TABLE sessions (
    id TEXT PRIMARY KEY,
    agent_type TEXT,
    agent_id TEXT,
    name TEXT,
    model TEXT,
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

  const rowsWhere = (table: unknown, cond: unknown): Row[] => {
    const tableName = table === agentsTable ? 'agents' : 'sessions'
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
        const tableName = table === agentsTable ? 'agents' : 'sessions'
        const cols = Object.keys(row)
        db.prepare(`INSERT INTO ${tableName} (${cols.join(', ')}) VALUES (${cols.map(() => '?').join(', ')})`).run(
          ...cols.map((c) => row[c] as never)
        )
      } }),
    update:
      (table: unknown) =>
      ({ set: (s: Row) => ({ where: async (cond: unknown) => {
        const tableName = table === agentsTable ? 'agents' : 'sessions'
        const q = dialect.sqlToQuery(cond as never)
        const setSql = Object.keys(s).map((k) => `${k} = ?`).join(', ')
        db.prepare(`UPDATE ${tableName} SET ${setSql} WHERE ${q.sql}`).run(
          ...([...Object.values(s), ...(q.params as unknown[])] as never[])
        )
      } }) })
  }

  const insertSession = (row: Row) => {
    db.prepare(
      `INSERT INTO sessions (id, agent_type, agent_id, name, model, agent_session_id, parent_session_id, accessible_paths, source, configuration, sort_order, created_at, updated_at)
       VALUES (?, ?, ?, ?, '', ?, ?, '[]', ?, ?, 0, ?, ?)`
    ).run(
      row.id as never,
      (row.agent_type ?? 'eureka') as never,
      (row.agent_id ?? 'agent-a') as never,
      (row.name ?? row.id) as never,
      (row.agent_session_id ?? null) as never,
      (row.parent_session_id ?? null) as never,
      (row.source ?? null) as never,
      (row.configuration ?? null) as never,
      (row.created_at ?? '2026-09-29T00:00:00.000Z') as never,
      (row.updated_at ?? '2026-09-29T00:00:00.000Z') as never
    )
  }

  const getSession = (id: string): Row | undefined =>
    db.prepare('SELECT * FROM sessions WHERE id = ?').get(id) as Row | undefined

  return { database, insertSession, getSession, db }
}

describe('E19 A1 · listSessions 默认口径：根 kernel-mirror 行可见 / 子镜像排除（面①语义收窄）', () => {
  const service = SessionService.getInstance()

  beforeEach(() => {
    vi.clearAllMocks()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  /**
   * 2026-11-28 语义收窄（人类裁决：E19 原意排除 governance/delegation 子镜像噪音，
   * 不是排除真实根 kernel-mirror 会话）。根 kernel-mirror 行（mirror=true, kind
   * 缺省或 'kernel-mirror', 无父锚）真实含核数据（如 11-25 会话），必须对用户可见；
   * 子镜像（kind='governance-child'/'delegation-child' 或带 parentKernelId/
   * parentCherryId）继续排除。
   */
  it('根 kernel-mirror 行进入左栏；真用户行（NULL / {} / source NULL）保留；子镜像与 row-source 子行排除', async () => {
    const { database, insertSession } = makeRealSqliteHarness()
    // 根 kernel-mirror（真实根会话镜像：kind 缺省/kernel-mirror + 无父锚）→ 可见
    insertSession({
      id: 'session-root-mirror',
      agent_session_id: 'ses_root_mirror_1',
      source: 'user',
      parent_session_id: null,
      configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true })
    })
    // kind 缺省的根镜像（backfill 老行形态）→ 可见
    insertSession({
      id: 'session-root-mirror-nokind',
      agent_session_id: 'ses_root_mirror_2',
      source: 'user',
      parent_session_id: null,
      configuration: JSON.stringify({ mirror: true })
    })
    insertSession({ id: 'session-user-nullcfg', agent_session_id: null, source: 'user', parent_session_id: null, configuration: null })
    insertSession({ id: 'session-user-emptyobj', agent_session_id: null, source: 'user', parent_session_id: null, configuration: '{}' })
    insertSession({ id: 'session-user-legacy', agent_session_id: null, source: null, parent_session_id: null, configuration: null })
    // 子镜像：source 仍 user / parent NULL（未愈合的孤儿治理子镜像）——仅由镜像谓词排除
    insertSession({ id: 'session-govchild-orphan', agent_session_id: 'ses_gov_orphan', source: 'user', parent_session_id: null, configuration: JSON.stringify({ kind: 'governance-child', mirror: true }) })
    // 子镜像：带 parentKernelId（未愈合委派子镜像）——镜像谓词排除
    insertSession({ id: 'session-delegchild-orphan', agent_session_id: 'ses_deleg_orphan', source: 'user', parent_session_id: null, configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true, parentKernelId: 'ses_parent' }) })
    // 已锚子行（row-source delegation + parent）——F-E 父过滤排除
    insertSession({ id: 'session-child', agent_session_id: 'ses_child_1', source: 'delegation', parent_session_id: 'session-user-nullcfg', configuration: JSON.stringify({ kind: 'delegation-child', mirror: true }) })
    insertSession({ id: 'session-other-agent', agent_id: 'agent-b', agent_session_id: null, source: 'user', parent_session_id: null, configuration: null })

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const { sessions, total } = await service.listSessions('agent-a')

    // 红归因锚（未修复时）：根镜像行被旧 `mirror is not 1` 谓词一并排除 →
    // 返回集缺 session-root-mirror / session-root-mirror-nokind。
    const ids = sessions.map((s) => s.id).sort()
    expect(ids).toEqual([
      'session-root-mirror',
      'session-root-mirror-nokind',
      'session-user-emptyobj',
      'session-user-legacy',
      'session-user-nullcfg'
    ])
    expect(total).toBe(5)
  })

  it('includeAllSources=true 逃生门：镜像行放行（全谱消费面不受谓词收紧影响）', async () => {
    const { database, insertSession } = makeRealSqliteHarness()
    insertSession({ id: 'session-mirror', agent_session_id: 'ses_mirror_1', source: 'user', parent_session_id: null, configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true }) })
    insertSession({ id: 'session-user', agent_session_id: null, source: 'user', parent_session_id: null, configuration: null })

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const { sessions } = await service.listSessions('agent-a', { includeAllSources: true })

    expect(sessions.map((s) => s.id).sort()).toEqual(['session-mirror', 'session-user'])
  })
})

describe('E19 A2 · registerKernelMirrorSession 幂等命中缺锚镜像行补锚（面②自愈缺口①）', () => {
  const service = SessionService.getInstance()

  beforeEach(() => {
    vi.clearAllMocks()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('命中缺锚镜像行（parent NULL + mirror=1）且父可解析 → UPDATE 补锚 + source 正名（对账自愈，分支c）', async () => {
    const { database, insertSession, getSession } = makeRealSqliteHarness()
    // 场景映射：reconcile 冷启动回填乱序——子镜像行先到（父未登记落 NULL），父行后到；
    // 再次回填子（带 parentKernelSessionId）时旧实现 :723-725 纯短路不补锚。
    insertSession({
      id: 'session-parent',
      agent_session_id: 'ses_parent_kernel',
      source: 'user',
      parent_session_id: null,
      configuration: null
    })
    insertSession({
      id: 'session_orphan',
      agent_session_id: 'ses_orphan_child',
      source: 'user',
      parent_session_id: null,
      configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true })
    })

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const result = await service.registerKernelMirrorSession({
      kernelSessionId: 'ses_orphan_child',
      parentKernelSessionId: 'ses_parent_kernel',
      agent: 'general_purpose_task'
    })

    expect(result).toEqual({ cherryId: 'session_orphan', created: false })
    const row = getSession('session_orphan')
    // 红归因锚（未修复时）：row.parent_session_id 仍为 null、source 仍 'user'——
    // 查重命中短路（SessionService.ts :723-725）不补锚
    expect(row?.parent_session_id).toBe('session-parent')
    expect(row?.source).toBe('delegation')
  })

  it('命中已锚行 / 非 mirror 行不触发补锚（幂等短路语义保留，不误伤）', async () => {
    const { database, insertSession, getSession } = makeRealSqliteHarness()
    insertSession({
      id: 'session-anchored',
      agent_session_id: 'ses_anchored',
      source: 'delegation',
      parent_session_id: 'session-parent',
      configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true })
    })
    insertSession({
      id: 'session-plain',
      agent_session_id: 'ses_plain',
      source: 'user',
      parent_session_id: null,
      configuration: null
    })

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    await service.registerKernelMirrorSession({ kernelSessionId: 'ses_anchored', parentKernelSessionId: 'ses_any' })
    await service.registerKernelMirrorSession({ kernelSessionId: 'ses_plain', parentKernelSessionId: 'ses_any' })

    // 已锚行原样；非 mirror 行（真用户行）不被正名——source 仍 'user'、parent 仍 NULL
    expect(getSession('session-anchored')?.parent_session_id).toBe('session-parent')
    expect(getSession('session-plain')?.parent_session_id).toBeNull()
    expect(getSession('session-plain')?.source).toBe('user')
  })
})

describe('E19 A3 · 孤儿自愈 UPDATE 自指防御（面②防御性，当前 DB 无实例）', () => {
  const service = SessionService.getInstance()

  beforeEach(() => {
    vi.clearAllMocks()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('核发 parentID==自身id 的登记：新行不得自愈成自己的父；无关孤儿行仍被正常自愈', async () => {
    const { database, insertSession, getSession } = makeRealSqliteHarness()
    db_plant_fallback_agent(database)
    // 无关孤儿行：parentKernelId 指向本次登记的核会话 → 合法自愈对象（对照组，
    // 防自身排除谓词过宽误杀正常自愈）
    insertSession({
      id: 'session_real_orphan',
      agent_session_id: 'ses_real_orphan_child',
      source: 'delegation',
      parent_session_id: null,
      configuration: JSON.stringify({ kind: 'delegation-child', mirror: true, parentKernelId: 'ses_self' })
    })

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const result = await service.registerKernelMirrorSession({
      kernelSessionId: 'ses_self',
      parentKernelSessionId: 'ses_self'
    })

    expect(result?.created).toBe(true)
    const selfRow = getSession(result!.cherryId)
    // 红归因锚（未修复时）：自愈 UPDATE WHERE（:823-833）未排除行自身——新行
    // configuration.parentKernelId='ses_self' 命中自身 → parent_session_id = 自身 id
    expect(selfRow?.parent_session_id).toBeNull()
    // 对照组：真孤儿照常自愈（parent_kernel == 新行 id 的行被愈合）
    const orphan = getSession('session_real_orphan')
    expect(orphan?.parent_session_id).toBe(result!.cherryId)
  })
})

/** A3 辅助：agents 表种一颗 eureka 兜底归属行（父解析落空时的 fail-closed 前置）。 */
function db_plant_fallback_agent(database: unknown): void {
  // 经 database.insert 走真 SQL（与 harness 同链）
  void (database as { insert: (t: unknown) => { values: (r: Row) => Promise<void> } })
    .insert(agentsTable)
    .values({ id: 'agent-a', type: 'eureka', accessible_paths: '[]', deleted_at: null })
}
