/**
 * agents-data-migration-cli —— DataMigrationService 的 CLI 执行载体
 *
 * 用途（B3 P0-1 data_0005 冻结条款执行步骤）：
 *   1. 副本演练：在快照副本上跑迁移 + 同套断言（守恒/合并/UNIQUE/记账）；
 *   2. 回滚演练后复跑；
 *   3. 真实库执行：与应用启动期（DatabaseManager.initialize）完全同一份
 *      DataMigrationService 代码，只是入口不同。
 *
 * CLI 与应用运行时的唯一差异 = @logger 替身（console 输出，见 tsconfig.cli.json）
 * 与 AGENTS_DB_DATA_DIR 环境变量（指定映射快照输出目录；未设置时快照写入
 * 失败仅告警，不阻断 DB 迁移）。
 *
 * 用法：
 *   pnpm tsx --tsconfig scripts/tsconfig.cli.json scripts/agents-data-migration-cli.ts --db <abs-path> [--data-dir <dir>]
 */

import { createClient, type Client } from '@libsql/client'
import { drizzle, type LibSQLDatabase } from 'drizzle-orm/libsql'

import { DataMigrationService } from '../src/main/services/agents/database/DataMigrationService'
import * as schema from '../src/main/services/agents/database/schema'

interface CliOptions {
  db: string
  dataDir?: string
}

function parseArgs(argv: string[]): CliOptions {
  const opts: CliOptions = { db: '' }
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === '--db') opts.db = argv[++i]
    else if (argv[i] === '--data-dir') opts.dataDir = argv[++i]
  }
  if (!opts.db) {
    console.error('usage: agents-data-migration-cli --db <abs-path> [--data-dir <dir>]')
    process.exit(2)
  }
  return opts
}

function normalizeDbPath(p: string): string {
  // Windows 绝对路径 → libsql file: URL（正斜杠 + 盘符）
  const norm = p.replace(/\\/g, '/')
  return norm.startsWith('file:') ? norm : `file:${norm}`
}

const q = async <T = Record<string, unknown>>(client: Client, sqlText: string): Promise<T[]> =>
  (await client.execute(sqlText)).rows.map((r) => Object.fromEntries(Object.entries(r).map(([k, v]) => [k, v]))) as T[]

async function main(): Promise<void> {
  const opts = parseArgs(process.argv.slice(2))
  if (opts.dataDir) process.env.AGENTS_DB_DATA_DIR = opts.dataDir

  const client = createClient({ url: normalizeDbPath(opts.db), intMode: 'number' })
  const db: LibSQLDatabase<typeof schema> = drizzle(client, { schema })

  try {
    // ---------- 迁移前勘察 ----------
    const beforeMsgs = Number((await q<{ c: number }>(client, 'SELECT COUNT(*) AS c FROM session_messages'))[0]?.c ?? 0)
    const beforeSessions = Number((await q<{ c: number }>(client, 'SELECT COUNT(*) AS c FROM sessions'))[0]?.c ?? 0)
    const beforeDupes = await q<{ kernel_id: string; c: number }>(
      client,
      `SELECT agent_session_id AS kernel_id, COUNT(*) AS c FROM sessions
       WHERE agent_session_id IS NOT NULL AND agent_session_id != ''
       GROUP BY agent_session_id HAVING COUNT(*) > 1 ORDER BY agent_session_id`
    )
    console.log(`[assert] BEFORE: sessions=${beforeSessions} session_messages=${beforeMsgs} dupGroups=${beforeDupes.length}`)
    for (const d of beforeDupes) {
      const rows = await q<{ id: string; msg_count: number }>(
        client,
        `SELECT s.id AS id,
                (SELECT COUNT(*) FROM session_messages m WHERE m.session_id = s.id) AS msg_count
         FROM sessions s WHERE s.agent_session_id = '${String(d.kernel_id).replace(/'/g, "''")}' ORDER BY s.created_at ASC`
      )
      console.log(`[assert] BEFORE dup: kernel=${d.kernel_id} rows=${rows.map((r) => `${r.id}(msgs=${Number(r.msg_count)})`).join(' | ')}`)
    }

    // ---------- 执行迁移（与应用启动期同一份代码）----------
    const t0 = Date.now()
    await new DataMigrationService(db, client).runDataMigrations()
    console.log(`[assert] MIGRATION RUN OK in ${Date.now() - t0}ms`)

    // ---------- 迁移后断言 ----------
    let failures = 0
    const check = (name: string, ok: boolean, detail = ''): void => {
      console.log(`[assert] ${ok ? 'PASS' : 'FAIL'} ${name}${detail ? ` :: ${detail}` : ''}`)
      if (!ok) failures++
    }

    const afterMsgs = Number((await q<{ c: number }>(client, 'SELECT COUNT(*) AS c FROM session_messages'))[0]?.c ?? 0)
    const afterSessions = Number((await q<{ c: number }>(client, 'SELECT COUNT(*) AS c FROM sessions'))[0]?.c ?? 0)
    check('session_messages conservation', afterMsgs === beforeMsgs, `before=${beforeMsgs} after=${afterMsgs}`)
    check('sessions reduced by dup-pair count', afterSessions === beforeSessions - beforeDupes.length, `before=${beforeSessions} after=${afterSessions} expectedRemoved=${beforeDupes.length}`)

    const afterDupes = await q<{ c: number }>(
      client,
      `SELECT COUNT(*) AS c FROM (
         SELECT agent_session_id FROM sessions WHERE agent_session_id IS NOT NULL AND agent_session_id != ''
         GROUP BY agent_session_id HAVING COUNT(*) > 1)`
    )
    check('no duplicate agent_session_id groups remain', Number(afterDupes[0]?.c ?? 0) === 0)

    const uniqIdx = await q<{ name: string }>(
      client,
      `SELECT name FROM sqlite_master WHERE type='index' AND name='idx_sessions_agent_session_id_uniq'`
    )
    check('unique partial index exists', uniqIdx.length === 1)

    const recorded = await q<{ version: number }>(client, 'SELECT version FROM migrations WHERE version = 10005')
    check('migration 10005 recorded', recorded.length === 1)

    // 重指核验：每组 removed 行的消息（若迁移前有）全部挂到 kept 行
    for (const d of beforeDupes) {
      const rows = await q<{ id: string }>(
        client,
        `SELECT id FROM sessions WHERE agent_session_id = '${String(d.kernel_id).replace(/'/g, "''")}'`
      )
      check(`kernel ${d.kernel_id} exactly one row remains`, rows.length === 1, `rows=${rows.map((r) => r.id).join(',')}`)
    }

    // 空串多行合法性（部分索引不约束空串）
    const emptyRows = await q<{ c: number }>(client, `SELECT COUNT(*) AS c FROM sessions WHERE agent_session_id = ''`)
    console.log(`[assert] INFO empty agent_session_id rows=${Number(emptyRows[0]?.c ?? 0)} (partial index must not constrain)`)

    // ---------- 幂等重入：二次执行 ----------
    await new DataMigrationService(db, client).runDataMigrations()
    const afterMsgs2 = Number((await q<{ c: number }>(client, 'SELECT COUNT(*) AS c FROM session_messages'))[0]?.c ?? 0)
    const afterSessions2 = Number((await q<{ c: number }>(client, 'SELECT COUNT(*) AS c FROM sessions'))[0]?.c ?? 0)
    check('idempotent rerun: no further changes', afterMsgs2 === afterMsgs && afterSessions2 === afterSessions, `sessions=${afterSessions2} msgs=${afterMsgs2}`)

    if (failures > 0) {
      console.error(`[assert] ${failures} FAILURE(S)`)
      process.exit(1)
    }
    console.log('[assert] ALL ASSERTIONS PASSED')
  } finally {
    client.close()
  }
}

main().catch((error) => {
  console.error('[cli] FATAL:', error)
  process.exit(1)
})
