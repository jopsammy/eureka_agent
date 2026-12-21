/**
 * data_0005（sessions.agent_session_id UNIQUE + 存量脏行合并）专项测试
 *
 * 冻结条款（2026-08-31 人类评审修订版）断言钉死：
 * - 先重指后删除：非主行 messages/task_logs/channels/children 外键行重指主行后才删行
 * - 消息行数守恒：迁移前后 session_messages 总数不变（FK cascade 静默删除 = 违约）
 * - 幂等可重入：UNIQUE 已存在跳过、已合并对跳过
 * - 定主判据链：msg_count → ext_refs → parent_activity → self_updated → id_tiebreak
 */

import { createClient, type Client } from '@libsql/client'
import { drizzle, type LibSQLDatabase } from 'drizzle-orm/libsql'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { pickPrimaryRow, UNIQUE_INDEX_NAME } from '../migrateAgentSessionIdUnique'
import * as schema from '../schema'

// 前置形态：data_0002/data_0003 已加列（agent_session_id / parent_session_id 存在）
const SETUP_SQL = `
CREATE TABLE sessions (
  id TEXT PRIMARY KEY,
  agent_type TEXT NOT NULL,
  agent_id TEXT NOT NULL,
  name TEXT NOT NULL,
  accessible_paths TEXT,
  model TEXT NOT NULL,
  agent_session_id TEXT DEFAULT '',
  parent_session_id TEXT,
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
  delete process.env.AGENTS_DB_DATA_DIR
  client.close()
})

const seedSession = async (opts: {
  id: string
  agentSessionId?: string
  parentId?: string | null
  created?: string
  updated?: string
}) => {
  await client.execute({
    sql: `INSERT INTO sessions (id, agent_type, agent_id, name, accessible_paths, model, agent_session_id, parent_session_id, created_at, updated_at)
          VALUES (?, 'code-agent', 'agent-a', ?, '[]', 'm', ?, ?, ?, ?)`,
    args: [
      opts.id,
      opts.id,
      opts.agentSessionId ?? '',
      opts.parentId ?? null,
      opts.created ?? '2026-08-31T07:00:00.000Z',
      opts.updated ?? '2026-08-31T07:00:00.000Z'
    ]
  })
}

const seedMsg = async (sessionId: string, content = '{}') => {
  await client.execute({
    sql: `INSERT INTO session_messages (session_id, role, content, created_at, updated_at)
          VALUES (?, 'assistant', ?, '2026-08-31T07:00:00.000Z', '2026-08-31T07:00:00.000Z')`,
    args: [sessionId, content]
  })
}

const count = async (sqlText: string): Promise<number> => Number((await client.execute(sqlText)).rows[0]?.[0] ?? 0)

const dupGroupCount = async (): Promise<number> =>
  count(
    `SELECT COUNT(*) FROM (SELECT agent_session_id FROM sessions WHERE agent_session_id != ''
     GROUP BY agent_session_id HAVING COUNT(*) > 1)`
  )

const uniqueIndexExists = async (): Promise<boolean> =>
  (await client.execute(`SELECT name FROM sqlite_master WHERE type='index' AND name='${UNIQUE_INDEX_NAME}'`)).rows
    .length === 1

// 动态 import 避免模块级加载顺序问题（与 DataMigrationService 相同的动态路径）
const runMigration = async () => {
  const { runAgentSessionIdUniqueMigration } = await import('../migrateAgentSessionIdUnique')
  return runAgentSessionIdUniqueMigration(db)
}

describe('data_0005：第六轮 3 对脏行形态（msg 0:0、同毫秒、parent 活跃度定主）', () => {
  it('合并后每组恰留一行（parent 活跃者），行数减 3，UNIQUE 在库，空串多行不受影响', async () => {
    // 两个父会话：旧父 06:59 停更，新父 07:06 活跃（真实库第六轮形态）
    await seedSession({ id: 'parent-old', created: '2026-08-31T06:55:47.676Z', updated: '2026-08-31T06:59:19.728Z' })
    await seedSession({ id: 'parent-new', created: '2026-08-31T07:03:07.359Z', updated: '2026-08-31T07:06:36.921Z' })
    // 3 对脏行：每对同 created_at（同毫秒双插）、msg 0:0
    const pairs = [
      ['k1', 's1a', 's1b'],
      ['k2', 's2a', 's2b'],
      ['k3', 's3a', 's3b']
    ] as const
    for (const [k, a, b] of pairs) {
      await seedSession({ id: a, agentSessionId: k, parentId: 'parent-old', created: '2026-08-31T07:03:48.835Z' })
      await seedSession({ id: b, agentSessionId: k, parentId: 'parent-new', created: '2026-08-31T07:03:48.835Z' })
    }
    // 干扰数据：空串多行（普通会话）+ 干净内核会话行
    await seedSession({ id: 'plain-1' })
    await seedSession({ id: 'plain-2' })
    await seedSession({ id: 'clean-1', agentSessionId: 'k-clean' })

    const beforeSessions = await count('SELECT COUNT(*) FROM sessions')
    expect(beforeSessions).toBe(11) // 2 父 + 3对×2 + plain×2 + clean×1

    const result = await runMigration()

    expect(result.dupGroups).toBe(3)
    expect(result.merged).toHaveLength(3)
    // parent_activity 判据：全部选中新父的孩子（parent-new updated 更新）
    for (const m of result.merged) {
      expect(m.rule).toBe('parent_activity')
      expect(m.keptId.endsWith('b')).toBe(true)
      expect(m.removedId.endsWith('a')).toBe(true)
    }
    // 每组恰一行 + 行数守恒（sessions 减 3）
    expect(await dupGroupCount()).toBe(0)
    expect(await count('SELECT COUNT(*) FROM sessions')).toBe(8)
    for (const [k] of pairs) {
      expect(await count(`SELECT COUNT(*) FROM sessions WHERE agent_session_id = '${k}'`)).toBe(1)
    }
    // UNIQUE 部分索引在库
    expect(await uniqueIndexExists()).toBe(true)
    // 空串多行不被部分索引约束（plain×4 + 两个父会话默认 ''）
    await seedSession({ id: 'plain-3' })
    await seedSession({ id: 'plain-4' })
    expect(await count(`SELECT COUNT(*) FROM sessions WHERE agent_session_id = ''`)).toBe(6)
  })

  it('UNIQUE 约束真实生效：迁移后同 agent_session_id 二次 insert 被拒', async () => {
    await seedSession({ id: 'only-1', agentSessionId: 'k-x' })
    await runMigration()

    await expect(
      client.execute({
        sql: `INSERT INTO sessions (id, agent_type, agent_id, name, accessible_paths, model, agent_session_id, created_at, updated_at)
              VALUES ('dup-try', 'code-agent', 'agent-a', 'dup', '[]', 'm', 'k-x', '2026-08-31T08:00:00.000Z', '2026-08-31T08:00:00.000Z')`,
        args: []
      })
    ).rejects.toThrow(/UNIQUE constraint failed/i)
  })
})

describe('data_0005：先重指后删除 + 守恒 + 重指核验', () => {
  it('msg_count 判据：消息多者为主；非主行消息/task/channel 全部重指；消息行数守恒', async () => {
    await seedSession({ id: 'sA', agentSessionId: 'k-m', updated: '2026-08-31T07:00:00.000Z' })
    await seedSession({ id: 'sB', agentSessionId: 'k-m', updated: '2026-08-31T09:00:00.000Z' })
    await seedMsg('sA', '{"a":1}')
    await seedMsg('sA', '{"a":2}')
    await seedMsg('sA', '{"a":3}')
    await seedMsg('sB', '{"b":1}')
    await client.execute({
      sql: `INSERT INTO task_run_logs (task_id, session_id, run_at, duration_ms, status) VALUES ('t1', 'sB', '2026-08-31', 10, 'success')`,
      args: []
    })
    await client.execute({
      sql: `INSERT INTO channels (id, type, name, session_id, config) VALUES ('ch1', 'telegram', 'c', 'sB', '{}')`,
      args: []
    })

    const beforeMsgTotal = await count('SELECT COUNT(*) FROM session_messages')
    expect(beforeMsgTotal).toBe(4)

    const result = await runMigration()

    // sA 3 条消息 > sB 1 条 → sA 为主（不受 updated_at 影响）
    expect(result.merged[0]).toMatchObject({ kernelId: 'k-m', keptId: 'sA', removedId: 'sB', rule: 'msg_count' })
    // 守恒：前后总数一致（无 FK cascade 静默删除）
    expect(await count('SELECT COUNT(*) FROM session_messages')).toBe(4)
    // 重指核验：非主行消息行 session_id 全部指向主行，removed 无残留
    expect(await count(`SELECT COUNT(*) FROM session_messages WHERE session_id = 'sA'`)).toBe(4)
    expect(await count(`SELECT COUNT(*) FROM session_messages WHERE session_id = 'sB'`)).toBe(0)
    // task_run_logs / channels 重指
    expect(await count(`SELECT COUNT(*) FROM task_run_logs WHERE session_id = 'sA'`)).toBe(1)
    expect(await count(`SELECT COUNT(*) FROM channels WHERE session_id = 'sA'`)).toBe(1)
    expect(result.messagesRepointed).toBe(1)
    expect(result.taskLogsRepointed).toBe(1)
    expect(result.channelsRepointed).toBe(1)
  })

  it('sessions.parent_session_id 指向非主行的治理链也重指主行', async () => {
    await seedSession({ id: 'p1', updated: '2026-08-31T09:00:00.000Z' })
    // 两行挂同一父（parent 活跃度平局）→ self_updated 判据：victimA 更新 → victimA 为主
    await seedSession({ id: 'victimA', agentSessionId: 'k-p', parentId: 'p1', updated: '2026-08-31T09:30:00.000Z' })
    await seedSession({ id: 'victimB', agentSessionId: 'k-p', parentId: 'p1', updated: '2026-08-31T07:00:00.000Z' })
    // grandchild 挂在将被删除的 victimB
    await seedSession({ id: 'grandchild', parentId: 'victimB' })

    const result = await runMigration()

    expect(result.merged[0]).toMatchObject({ keptId: 'victimA', removedId: 'victimB', rule: 'self_updated' })
    expect(result.parentLinksRepointed).toBe(1)
    expect(await count(`SELECT COUNT(*) FROM sessions WHERE id = 'grandchild' AND parent_session_id = 'victimA'`)).toBe(1)
  })
})

describe('data_0005：幂等可重入', () => {
  it('二次执行：无 dup 组、索引已存在跳过、库内容不变', async () => {
    await seedSession({ id: 's1', agentSessionId: 'k-i', updated: '2026-08-31T09:00:00.000Z' })
    await seedSession({ id: 's2', agentSessionId: 'k-i' })
    await seedMsg('s2')

    const first = await runMigration()
    expect(first.merged).toHaveLength(1)
    expect(first.uniqueIndexCreated).toBe(true)

    const afterFirst = await client.execute('SELECT id, agent_session_id FROM sessions ORDER BY id')

    const second = await runMigration()
    expect(second.dupGroups).toBe(0)
    expect(second.merged).toHaveLength(0)
    expect(second.uniqueIndexCreated).toBe(false) // 已存在跳过

    const afterSecond = await client.execute('SELECT id, agent_session_id FROM sessions ORDER BY id')
    expect(afterSecond.rows).toEqual(afterFirst.rows)
  })

  it('防御：次要表缺失不阻断迁移（该引用面物理不存在则跳过重指）', async () => {
    await client.execute('DROP TABLE task_run_logs')
    await client.execute('DROP TABLE channels')
    await seedSession({ id: 'sA', agentSessionId: 'k-d', updated: '2026-08-31T09:00:00.000Z' })
    await seedSession({ id: 'sB', agentSessionId: 'k-d' })

    const result = await runMigration()
    expect(result.merged).toHaveLength(1)
    expect(await uniqueIndexExists()).toBe(true)
  })
})

describe('pickPrimaryRow 判据链（纯函数）', () => {
  const base = (over: Partial<Parameters<typeof pickPrimaryRow>[0]> = {}) => ({
    id: 'a',
    created_at: '2026-08-31T07:00:00.000Z',
    updated_at: '2026-08-31T07:00:00.000Z',
    parent_session_id: null,
    msgCount: 0,
    extRefCount: 0,
    parentUpdated: '',
    ...over
  })

  it('msg_count 优先于一切', () => {
    const a = base({ id: 'a', msgCount: 5, parentUpdated: '' })
    const b = base({ id: 'b', msgCount: 1, parentUpdated: '2099-01-01T00:00:00.000Z' })
    const [winner, rule] = pickPrimaryRow(a, b)
    expect(winner.id).toBe('a')
    expect(rule).toBe('msg_count')
  })

  it('msg 平局 → ext_refs（被订阅）', () => {
    const a = base({ id: 'a', extRefCount: 2 })
    const b = base({ id: 'b', extRefCount: 0, parentUpdated: '2099-01-01T00:00:00.000Z' })
    const [winner, rule] = pickPrimaryRow(a, b)
    expect(winner.id).toBe('a')
    expect(rule).toBe('ext_refs')
  })

  it('msg/ext 平局 → parent_activity', () => {
    const a = base({ id: 'a', parentUpdated: '2026-08-31T06:59:19.728Z' })
    const b = base({ id: 'b', parentUpdated: '2026-08-31T07:06:36.921Z' })
    const [winner, rule] = pickPrimaryRow(a, b)
    expect(winner.id).toBe('b')
    expect(rule).toBe('parent_activity')
  })

  it('parent 平局 → self_updated', () => {
    const a = base({ id: 'a', updated_at: '2026-08-31T05:00:00.000Z' })
    const b = base({ id: 'b', updated_at: '2026-08-31T06:00:00.000Z' })
    const [winner, rule] = pickPrimaryRow(a, b)
    expect(winner.id).toBe('b')
    expect(rule).toBe('self_updated')
  })

  it('全平局 → id_tiebreak（确定性）', () => {
    const a = base({ id: 'aaa' })
    const b = base({ id: 'zzz' })
    const [winner, rule] = pickPrimaryRow(a, b)
    expect(winner.id).toBe('zzz')
    expect(rule).toBe('id_tiebreak')
    // 交换参数顺序结果一致（可重入的确定性要求）
    const [winner2] = pickPrimaryRow(b, a)
    expect(winner2.id).toBe('zzz')
  })
})

// sessionMergeMapStore（渲染层缓存失效权威源）说明：main 测试项目全局 mock 了
// node:fs / node:os（tests/main.setup.ts），无法在此做真实文件 IO 断言；快照的
// 写入/幂等不重写/消费标记语义由 CLI 副本演练（真实文件系统，AGENTS_DB_DATA_DIR
// 注入临时目录 + python 断言快照内容）覆盖。
