/**
 * E62（F14d/SB8/L4）data_0008 迁移求值——老库升格零丢失 + workspace_key 同源回填。
 *
 * 变更档：.trae/documents/20261002_模块0_会话工程仓维度E62.md（第三章 3.4 / §4.1 迁移零丢失）。
 * harness 口径（与 DataMigrationService.test.ts 同源）：真内存 libsql + 老库形态
 * SETUP_SQL（sessions 尚无 workspace_key 列）→ runDataMigrations → 断言列存在 +
 * 回填值 + 幂等重入。workspace_key 期望值与 workspaceKey.ts 同源计算（单一真相源）。
 *
 * 断言（A9，对账收口：升格前后全量 id 集合不变 = 迁移零丢失）：
 * - 全量 id 集合（含各形态 accessible_paths + NULL）升格前后逐 id 相等；
 * - workspace_key = workspaceKeyOf(accessible_paths[0])（win32 归一：反斜杠/大小写/盘符）；
 * - NULL / '[]' / 缺失形态保持 NULL（默认仓零丢失语义）；
 * - 二次 runDataMigrations 幂等（无重复回填、无行数变化）。
 */
import { createClient, type Client } from '@libsql/client'
import { drizzle, type LibSQLDatabase } from 'drizzle-orm/libsql'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { workspaceKeyOf } from '../../services/workspaceKey'
import { DataMigrationService } from '../DataMigrationService'
import * as schema from '../schema'

// 老库形态：sessions 表尚无 workspace_key / agent_session_id / parent_session_id /
// source 列（由 data_0002/0003/0006/0008 依次补齐）——与 DataMigrationService.test.ts
// 同款基线（该 SETUP 已验证 data_0001~0007 全量可跑）。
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

const seedSession = async (id: string, accessiblePaths: string | null) => {
  await client.execute({
    sql: `INSERT INTO sessions (id, agent_type, agent_id, name, accessible_paths, model, created_at, updated_at)
          VALUES (?, 'eureka', 'agent-a', ?, ?, '', '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')`,
    args: [id, id, accessiblePaths]
  })
}

const allSessionIds = async (): Promise<string[]> => {
  const rows = await client.execute('SELECT id FROM sessions ORDER BY id')
  return rows.rows.map((r) => String(r.id))
}

const workspaceKeyOfRow = async (id: string): Promise<string | null> => {
  const rows = await client.execute({ sql: 'SELECT workspace_key FROM sessions WHERE id = ?', args: [id] })
  const v = rows.rows[0]?.workspace_key
  return v === null || v === undefined ? null : String(v)
}

describe('data_0008 · E62 workspace_key 老库升格（真内存 libsql）', () => {
  it('A9：升格零丢失 + 同源回填 + NULL 形态保持 NULL + 幂等重入', async () => {
    // 种子：accessible_paths 各形态（win32 反斜杠 / 大小写混写 / 多路径取 [0]）+ NULL + 空数组
    await seedSession('session-legacy-null', null)
    await seedSession('session-legacy-empty-arr', '[]')
    await seedSession('session-win-backslash', JSON.stringify(['D:\\Legacy\\ProjectA']))
    await seedSession('session-mixed-case', JSON.stringify(['d:/legacy/projecta']))
    await seedSession('session-multi-paths', JSON.stringify(['D:/Primary/WS', 'E:/Secondary']))

    const idsBefore = await allSessionIds()
    // 升格前快照 = id 集合（老库定义即无 workspace_key 列，不拍该列）

    const service = new DataMigrationService(db, client)
    await service.runDataMigrations()

    // 红归因锚（未修复时）：DATA_MIGRATIONS 无 data_0008 → workspace_key 列不存在
    // → workspaceKeyOfRow 的 SELECT 直接抛「no such column」→ FAIL（列缺席即红）
    const idsAfter = await allSessionIds()

    // ① 迁移零丢失：全量 id 集合升格前后不变
    expect(idsAfter).toEqual(idsBefore)
    // ② 同源回填：workspace_key = workspaceKeyOf(accessible_paths[0])
    //（win32 反斜杠与大小写混写两形态必须归并为同一键——同仓一致的地基）
    expect(await workspaceKeyOfRow('session-win-backslash')).toBe(workspaceKeyOf('D:\\Legacy\\ProjectA'))
    expect(await workspaceKeyOfRow('session-mixed-case')).toBe(workspaceKeyOf('d:/legacy/projecta'))
    expect(await workspaceKeyOfRow('session-win-backslash')).toBe(await workspaceKeyOfRow('session-mixed-case'))
    // 多路径取 [0]
    expect(await workspaceKeyOfRow('session-multi-paths')).toBe(workspaceKeyOf('D:/Primary/WS'))
    // ③ NULL / 空数组保持 NULL（默认仓零丢失语义）
    expect(await workspaceKeyOfRow('session-legacy-null')).toBeNull()
    expect(await workspaceKeyOfRow('session-legacy-empty-arr')).toBeNull()

    // ④ 幂等重入：二次全量迁移不重复回填、id 集合不变
    const service2 = new DataMigrationService(db, client)
    await service2.runDataMigrations()
    expect(await allSessionIds()).toEqual(idsBefore)
    expect(await workspaceKeyOfRow('session-win-backslash')).toBe(workspaceKeyOf('D:\\Legacy\\ProjectA'))
  })

  it('data_0008 记账：migrations 表含 version=10008 且 tag 正确', async () => {
    await seedSession('session-solo', JSON.stringify(['D:/Solo']))

    const service = new DataMigrationService(db, client)
    await service.runDataMigrations()

    const rows = await client.execute('SELECT version, tag FROM migrations WHERE version = 10008')
    // 红归因锚（未修复时）：data_0008 未注册 → 该行缺席 → FAIL
    expect(rows.rows.length).toBe(1)
    expect(String(rows.rows[0].tag)).toBe('data_0008_e62_workspace_key')
  })

  it('已有 workspace_key 列的新库形态：迁移不炸、既有值不被覆盖', async () => {
    // 新库形态（drizzle 迁移 0008 已加列）——data_0008 的 ALTER 幂等分支 + 回填
    // 只补 NULL 行，不覆盖显式已有值。
    await client.executeMultiple(`ALTER TABLE sessions ADD COLUMN workspace_key text`)
    await seedSession('session-manual-key', JSON.stringify(['D:/Manual']))
    await client.execute({
      sql: `UPDATE sessions SET workspace_key = 'custom-manual-key' WHERE id = 'session-manual-key'`,
      args: []
    })

    const service = new DataMigrationService(db, client)
    await service.runDataMigrations()

    expect(await workspaceKeyOfRow('session-manual-key')).toBe('custom-manual-key')
  })
})

describe('data_0010 · 左侧会话栏严格工程仓过滤：全量回填 NULL workspace_key（真内存 libsql）', () => {
  it('回填 NULL 行（含存量旧行）；幂等重入；空数组/毒化保持 NULL；不覆盖已有 key；只 UPDATE 不 DELETE', async () => {
    // 先跑完整迁移把 schema 升到最新（含 workspace_key 列），并把 10010 标为已应用。
    const seedService = new DataMigrationService(db, client)
    await seedService.runDataMigrations()
    // 模拟 data_0008 之后（12-02..12-10 旧写路径）新增的未回填行 + 已有 key 行 + 毒化/空形态。
    await seedSession('session-null-backslash', JSON.stringify(['D:\\Legacy\\ProjectA']))
    await seedSession('session-null-mixed-case', JSON.stringify(['d:/legacy/projecta']))
    await seedSession('session-null-empty-arr', '[]')
    await seedSession('session-null-poison', 'not-json')
    await seedSession('session-null-paths-null', null)
    await seedSession('session-explicit-key', JSON.stringify(['D:/Manual']))
    await client.execute({
      sql: `UPDATE sessions SET workspace_key = 'custom-manual-key' WHERE id = 'session-explicit-key'`,
      args: []
    })
    // 让 10010 处于待执行（其他迁移保持已应用）。
    await client.execute(`DELETE FROM migrations WHERE version = 10010`)
    const idsBefore = await allSessionIds()

    const service = new DataMigrationService(db, client)
    await service.runDataMigrations()

    // ① 只 UPDATE 不 DELETE：全量 id 集合不变
    expect(await allSessionIds()).toEqual(idsBefore)
    // ② 回填 = workspaceKeyOf(accessible_paths[0])（同源纯函数）
    expect(await workspaceKeyOfRow('session-null-backslash')).toBe(workspaceKeyOf('D:\\Legacy\\ProjectA'))
    expect(await workspaceKeyOfRow('session-null-mixed-case')).toBe(workspaceKeyOf('d:/legacy/projecta'))
    expect(await workspaceKeyOfRow('session-null-backslash')).toBe(
      await workspaceKeyOfRow('session-null-mixed-case')
    )
    // ③ 空数组 / 毒化 / null 保持 NULL
    expect(await workspaceKeyOfRow('session-null-empty-arr')).toBeNull()
    expect(await workspaceKeyOfRow('session-null-poison')).toBeNull()
    expect(await workspaceKeyOfRow('session-null-paths-null')).toBeNull()
    // ④ 已有 key 不被覆盖
    expect(await workspaceKeyOfRow('session-explicit-key')).toBe('custom-manual-key')

    // ⑤ 记账
    const recorded = await client.execute('SELECT version, tag FROM migrations WHERE version = 10010')
    expect(recorded.rows.length).toBe(1)
    expect(String(recorded.rows[0].tag)).toBe('data_0010_backfill_sessions_workspace_key')

    // ⑥ 幂等重入：强制重跑 10010，结果不变、行数/id 不变
    await client.execute(`DELETE FROM migrations WHERE version = 10010`)
    // 再插入一条已回填值，验证不会被第二次迁移改写
    await client.execute({
      sql: `UPDATE sessions SET workspace_key = 'kept-after-first-run' WHERE id = 'session-null-backslash'`,
      args: []
    })
    const service2 = new DataMigrationService(db, client)
    await service2.runDataMigrations()
    expect(await allSessionIds()).toEqual(idsBefore)
    expect(await workspaceKeyOfRow('session-null-backslash')).toBe('kept-after-first-run')
    expect(await workspaceKeyOfRow('session-explicit-key')).toBe('custom-manual-key')
    expect(await workspaceKeyOfRow('session-null-poison')).toBeNull()
  })

  it('2026-12-17 #6：data_0010 关键回填失败向上抛出且不记账；修复后重试可回填', async () => {
    const seedService = new DataMigrationService(db, client)
    await seedService.runDataMigrations()
    await seedSession('session-fail-retry', JSON.stringify(['D:\\Retry\\Repo']))
    // 让 10010 待执行（其余保持已应用）
    await client.execute(`DELETE FROM migrations WHERE version = 10010`)
    // 强制 UPDATE 失败（模拟锁/IO/触发器级 DB 错误）
    await client.execute(
      `CREATE TRIGGER fail_workspace_key_update BEFORE UPDATE OF workspace_key ON sessions
       WHEN NEW.workspace_key IS NOT NULL AND OLD.workspace_key IS NULL
       BEGIN SELECT RAISE(ABORT, 'forced workspace_key update failure'); END`
    )

    const failingService = new DataMigrationService(db, client)
    await expect(failingService.runDataMigrations()).rejects.toThrow()

    // 失败不得被记为已应用（否则存量 NULL 被永久跳过/隐藏）
    const recordedAfterFailure = await client.execute('SELECT version FROM migrations WHERE version = 10010')
    expect(recordedAfterFailure.rows.length).toBe(0)
    expect(await workspaceKeyOfRow('session-fail-retry')).toBeNull()

    // 故障解除后重试：迁移重新执行并成功回填 + 记账
    await client.execute('DROP TRIGGER fail_workspace_key_update')
    const retryService = new DataMigrationService(db, client)
    await retryService.runDataMigrations()
    expect(await workspaceKeyOfRow('session-fail-retry')).toBe(workspaceKeyOf('D:\\Retry\\Repo'))
    const recordedAfterRetry = await client.execute('SELECT version, tag FROM migrations WHERE version = 10010')
    expect(recordedAfterRetry.rows.length).toBe(1)
    expect(String(recordedAfterRetry.rows[0].tag)).toBe('data_0010_backfill_sessions_workspace_key')
  })
})
