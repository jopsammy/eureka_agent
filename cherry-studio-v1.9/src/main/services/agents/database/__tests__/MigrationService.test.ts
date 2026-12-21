/**
 * T-16a 时序故障注入：MigrationService.executeMigration 记账裸 insert（先红后绿）
 *
 * 缺陷证据（立项 §二 P1 T-16）：2026-08-26 事故只修了 DataMigrationService
 * （onConflictDoNothing，见 DataMigrationService.ts:185-196），
 * MigrationService.ts:152 的 schema 迁移记账仍是裸 insert——并发初始化两条路径
 * 同时把同一迁移判为 pending 并先后 insert，后者撞 migrations.version 主键
 * （SQLITE_CONSTRAINT_PRIMARYKEY）→ DB 初始化失败。
 *
 * 注入方式：两个 MigrationService 实例共享同一内存 libsql 连接，Promise.all
 * 并发 runMigrations——双方在同一在飞窗口内都把迁移判为 pending（结构性交错，
 * 非 sleep 撞概率）；迁移 SQL 本体幂等（IF NOT EXISTS），隔离出纯记账竞态。
 *
 * 不变量：并发执行同一迁移不得撞主键，记账幂等（竞争方静默胜出一次），
 * 最终 migrations 表恰有一条记录。
 * 本用例无时间窗口断言（单连接序列化下微任务交错确定性重叠），无需标定 N。
 */

import { createClient, type Client } from '@libsql/client'
import { drizzle, type LibSQLDatabase } from 'drizzle-orm/libsql'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

// 迁移元数据（journal + SQL）以虚拟文件注入：journal 含单条迁移，SQL 本体幂等
// （IF NOT EXISTS）以隔离记账竞态——并发双方都能成功执行 SQL，双双到达 insert。
vi.mock('@main/utils', () => ({
  getResourcePath: vi.fn(() => '/mock/resources')
}))

vi.mock('fs', () => {
  const JOURNAL = JSON.stringify({
    version: '7',
    dialect: 'sqlite',
    entries: [{ idx: 1, version: '7', when: 0, tag: '0000_init', breakpoints: true }]
  })
  const SQL = `
    CREATE TABLE IF NOT EXISTS migrations (
      version INTEGER PRIMARY KEY,
      tag TEXT NOT NULL,
      executed_at INTEGER NOT NULL
    );
    CREATE TABLE IF NOT EXISTS widgets (id TEXT PRIMARY KEY);
  `
  const fsMock = {
    existsSync: vi.fn(() => true),
    readFileSync: vi.fn((p: unknown) => (String(p).includes('_journal.json') ? JOURNAL : SQL))
  }
  return { __esModule: true, ...fsMock, default: fsMock }
})

import { MigrationService } from '../MigrationService'
import * as schema from '../schema'

let client: Client
let db: LibSQLDatabase<typeof schema>

beforeEach(() => {
  client = createClient({ url: ':memory:' })
  db = drizzle(client, { schema })
})

afterEach(() => {
  client.close()
})

const appliedVersions = async (): Promise<number[]> => {
  const rows = await client.execute('SELECT version FROM migrations ORDER BY version')
  return rows.rows.map((r) => Number(r.version))
}

describe('MigrationService 并发记账幂等（真内存 libsql）', () => {
  it('并发：两条初始化路径同时执行同一迁移不撞主键（2026-08-26 事故另一半回归）', async () => {
    // 复现事故场景：两个服务实例共享同一连接，同时把同一迁移判为 pending
    const a = new MigrationService(db, client)
    const b = new MigrationService(db, client)

    // 红归因锚：当前 executeMigration 记账为裸 insert（MigrationService.ts:152）
    // → 并发第二方 insert 撞 migrations.version 主键，Promise.all 以
    // SQLITE_CONSTRAINT_PRIMARYKEY reject（证明红来自目标缺陷而非测试自身）。
    await expect(Promise.all([a.runMigrations(), b.runMigrations()])).resolves.toEqual([undefined, undefined])
    expect(await appliedVersions()).toEqual([1])
  })

  it('基线：单路执行迁移成功并记账，二次执行为 no-op', async () => {
    const service = new MigrationService(db, client)
    await service.runMigrations()
    expect(await appliedVersions()).toEqual([1])

    await service.runMigrations()
    expect(await appliedVersions()).toEqual([1])
  })
})
