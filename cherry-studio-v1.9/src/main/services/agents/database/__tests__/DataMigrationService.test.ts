/**
 * DataMigrationService 幂等/并发测试（2026-08-26 策略文档 Batch 1 E）
 *
 * 背景：2026-08-26 22:28:01 启动期 DB init 炸——两条并发初始化路径同时执行
 * data_0003，migrate 本体幂等但记账 insert 撞 migrations.version 主键
 * （SQLITE_CONSTRAINT_PRIMARYKEY）→ Database initialization failed。
 * 修复 = 记账 onConflictDoNothing + 各迁移幂等。本测试用真实内存 libsql
 * （非 mock）把这两条性质钉死，并顺带验证 data_0004 脏行回填的真实 SQL 效果。
 */

import { createClient, type Client } from '@libsql/client'
import { drizzle, type LibSQLDatabase } from 'drizzle-orm/libsql'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { DataMigrationService } from '../DataMigrationService'
import * as schema from '../schema'

// 模拟"旧版本库"状态：sessions 表尚无 agent_session_id / parent_session_id 列
// （由 data_0002 / data_0003 负责添加），且 accessible_paths 存在 NULL 脏行。
const SETUP_SQL = `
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

let client: Client
let db: LibSQLDatabase<typeof schema>

beforeEach(async () => {
  client = createClient({ url: ':memory:' })
  db = drizzle(client, { schema })
  await client.executeMultiple(SETUP_SQL)
})

afterEach(() => {
  client.close()
})

const appliedVersions = async (): Promise<number[]> => {
  const rows = await client.execute('SELECT version FROM migrations ORDER BY version')
  return rows.rows.map((r) => Number(r.version))
}

const sessionColumns = async (): Promise<string[]> => {
  const rows = await client.execute(`PRAGMA table_info(sessions)`)
  return rows.rows.map((r) => String(r.name))
}

const seedSession = async (id: string, accessiblePaths: string | null) => {
  await client.execute({
    sql: `INSERT INTO sessions (id, agent_type, agent_id, name, accessible_paths, model, created_at, updated_at)
          VALUES (?, 'code-agent', 'agent-a', ?, ?, 'test-model', '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')`,
    args: [id, id, accessiblePaths]
  })
}

describe('DataMigrationService（真内存 libsql）', () => {
  it('新库全量执行 10 条数据迁移并记账', async () => {
    await new DataMigrationService(db, client).runDataMigrations()

    // 2026-12-17：追加 data_0010（10010）全量回填 sessions.workspace_key
    expect(await appliedVersions()).toEqual([
      10001, 10002, 10003, 10004, 10005, 10006, 10007, 10008, 10009, 10010
    ])
    // data_0002 / data_0003 / data_0006 的 ALTER 真实生效
    const cols = await sessionColumns()
    expect(cols).toContain('agent_session_id')
    expect(cols).toContain('parent_session_id')
    expect(cols).toContain('source')
  })

  it('幂等：二次执行为 no-op，记账不重复', async () => {
    const service = new DataMigrationService(db, client)
    await service.runDataMigrations()
    await service.runDataMigrations()

    expect(await appliedVersions()).toEqual([
      10001, 10002, 10003, 10004, 10005, 10006, 10007, 10008, 10009, 10010
    ])
  })

  it('并发：两条初始化路径同时跑不再撞主键（2026-08-26 启动崩溃回归）', async () => {
    // 复现事故场景：两个服务实例共享同一连接，同时把同一批迁移判为 pending
    const a = new DataMigrationService(db, client)
    const b = new DataMigrationService(db, client)

    await expect(Promise.all([a.runDataMigrations(), b.runDataMigrations()])).resolves.toEqual([undefined, undefined])
    expect(await appliedVersions()).toEqual([
      10001, 10002, 10003, 10004, 10005, 10006, 10007, 10008, 10009, 10010
    ])
  })

  it('data_0007：建 u6_awaiting_signals 表（DK-2 awaiting 持久化真相；列齐备 + 可写读 + 幂等重跑）', async () => {
    await new DataMigrationService(db, client).runDataMigrations()

    const cols = (await client.execute(`PRAGMA table_info(u6_awaiting_signals)`)).rows.map((r) => String(r.name))
    expect(cols).toEqual(
      expect.arrayContaining(['question_id', 'signal_id', 'kernel_session_id', 'submission_id', 'payload', 'created_at', 'resolved_at'])
    )

    // 真实写读：落账一行未核销 → 可读出；核销后 resolved_at 置位
    await client.execute({
      sql: `INSERT INTO u6_awaiting_signals (question_id, signal_id, kernel_session_id, submission_id, payload, created_at, resolved_at)
            VALUES ('q-1', 'sig-1', 'ses_1', 'sub_1', '{}', '2026-09-26T00:00:00Z', NULL)`,
      args: []
    })
    const unresolved = await client.execute(`SELECT question_id FROM u6_awaiting_signals WHERE resolved_at IS NULL`)
    expect(unresolved.rows.map((r) => String(r.question_id))).toEqual(['q-1'])

    // 幂等重跑（CREATE IF NOT EXISTS）：表与数据不受二次执行影响
    await client.execute(`DELETE FROM migrations WHERE version = 10007`)
    await new DataMigrationService(db, client).runDataMigrations()
    const after = await client.execute(`SELECT question_id FROM u6_awaiting_signals`)
    expect(after.rows).toHaveLength(1)
  })

  it('data_0004：回填 accessible_paths NULL 脏行，不动合法行', async () => {
    await seedSession('s-poison', null)
    await seedSession('s-ok', '["/work/dir"]')

    await new DataMigrationService(db, client).runDataMigrations()

    const rows = await client.execute('SELECT id, accessible_paths FROM sessions ORDER BY id')
    const byId = Object.fromEntries(rows.rows.map((r) => [String(r.id), r.accessible_paths]))
    expect(byId['s-poison']).toBe('[]')
    expect(byId['s-ok']).toBe('["/work/dir"]')
  })

  it('data_0002：从 session_messages 回填 agent_session_id 映射（真实 SQL 效果）', async () => {
    await seedSession('s-legacy', '[]')
    // 先种一条带内核会话指针的消息，再跑迁移：data_0002 应先加列、再取最新非空值回填
    await client.execute({
      sql: `INSERT INTO session_messages (session_id, role, content, agent_session_id, created_at, updated_at)
            VALUES ('s-legacy', 'assistant', '{}', 'oc-session-1', '2026-01-02T00:00:00Z', '2026-01-02T00:00:00Z')`,
      args: []
    })

    await new DataMigrationService(db, client).runDataMigrations()

    const row = await client.execute(`SELECT agent_session_id FROM sessions WHERE id = 's-legacy'`)
    expect(row.rows[0].agent_session_id).toBe('oc-session-1')
  })

  it('data_0006：加 source 列并按规则回填（governance/delegation/channel/缺省 user）', async () => {
    // 先全量跑一轮（source 列就位、10006 记账），再模拟「迁移前存量行」：
    // 四种来源信号各一行 + 一行渠道绑定，重置记账后重跑验证回填规则。
    await new DataMigrationService(db, client).runDataMigrations()
    expect(await sessionColumns()).toContain('source')

    const seed = async (id: string, configuration: string | null, parentSessionId: string | null) => {
      await client.execute({
        sql: `INSERT INTO sessions (id, agent_type, agent_id, name, accessible_paths, model, configuration, parent_session_id, created_at, updated_at)
              VALUES (?, 'eureka', 'agent-a', ?, '[]', 'test-model', ?, ?, '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')`,
        args: [id, id, configuration, parentSessionId]
      })
    }
    await seed('s-gov', '{"kind":"governance-child","governanceType":"gn004"}', 's-parent')
    await seed('s-deleg', null, 's-parent')
    await seed('s-chan', null, null)
    await seed('s-user', null, null)
    await client.execute({
      sql: `INSERT INTO channels (id, type, name, session_id, config, is_active) VALUES ('ch-1', 'telegram', 'ch', 's-chan', '{}', 1)`,
      args: []
    })
    // 模拟回填前状态：全部读作缺省 'user'（SQLite ALTER ADD COLUMN DEFAULT 语义），
    // 撤销 10006 记账后重跑触发回填。
    await client.execute(`DELETE FROM migrations WHERE version = 10006`)

    await new DataMigrationService(db, client).runDataMigrations()

    const rows = await client.execute(`SELECT id, source FROM sessions ORDER BY id`)
    const byId = Object.fromEntries(rows.rows.map((r) => [String(r.id), r.source]))
    expect(byId['s-gov']).toBe('governance')
    expect(byId['s-deleg']).toBe('delegation')
    expect(byId['s-chan']).toBe('channel')
    expect(byId['s-user']).toBe('user')
  })

  it('迁移中段失败不记账：migrate 抛错后 version 不出现在 migrations 表', async () => {
    // 删掉 session_messages 表让 data_0001 的 select 抛错（migrate 内部 catch 会重抛）
    await client.execute('DROP TABLE session_messages')

    await expect(new DataMigrationService(db, client).runDataMigrations()).rejects.toThrow()
    // data_0001 是第一条，失败后任何迁移都不应被记账
    expect(await appliedVersions()).toEqual([])
  })
})
