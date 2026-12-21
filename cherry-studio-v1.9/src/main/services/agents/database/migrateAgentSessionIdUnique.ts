/**
 * data_0005 核心逻辑：sessions.agent_session_id UNIQUE 约束 + 存量重复行合并
 *
 * 冻结条款（2026-08-31 人类评审修订版合并语义）：
 * 1. 引用勘察先行——cherryId 外部引用面：
 *    - session_messages.session_id（FK cascade：不重指直接删非主行 = 消息行被级联
 *      静默删除，与「消息行数守恒」直接冲突）
 *    - channels.session_id（FK set null）
 *    - task_run_logs.session_id（无 FK，逻辑引用）
 *    - sessions.parent_session_id（治理链，无 FK，防御性重指）
 *    - 渲染层 Dexie message_blocks.metadata.topicId 与 store 键 → 由映射快照文件
 *      （sessionMergeMapStore）驱动渲染层首轮启动失效重建；bus 频道键 / relay
 *      内存映射重启自清，迁移在启动期（DatabaseManager.initialize）跑天然满足。
 * 2. 逐对定主行：消息行多者为主；平局→外部引用载荷（被订阅）多者为主；平局→
 *    parent 会话 updated_at 较新者为主（治理子会话语境下 parent 活跃度即实际
 *    被订阅）；平局→自身 updated_at 较新；终局 id 字典序（确定性 tie-break）。
 *    判据逐对 logger.info 显式记录。
 * 3. 先重指后删除（顺序硬约束）：非主行的 messages/task_logs/channels/children
 *    外键行 UPDATE 重指主行后，才 DELETE 非主行；每步留日志证据。
 * 4. UNIQUE 部分索引（排除 NULL/空串——普通会话默认 ''，多行合法共存）。
 *
 * 幂等可重入：无 dup 组时合并 no-op；索引 IF NOT EXISTS；快照文件已存在不重写。
 */

import { loggerService } from '@logger'
import { eq, sql } from 'drizzle-orm'
import type { LibSQLDatabase } from 'drizzle-orm/libsql'

import { writeMergeSnapshot, type SessionMergeEntry } from './sessionMergeMapStore'
import { channelsTable } from './schema/channels.schema'
import { sessionMessagesTable } from './schema/messages.schema'
import { sessionsTable } from './schema/sessions.schema'
import { taskRunLogsTable } from './schema/tasks.schema'
import type * as schema from './schema'

const logger = loggerService.withContext('MigrateAgentSessionIdUnique')

export const UNIQUE_INDEX_NAME = 'idx_sessions_agent_session_id_uniq'

export interface AgentSessionIdMergeOutcome {
  dupGroups: number
  merged: SessionMergeEntry[]
  messagesRepointed: number
  taskLogsRepointed: number
  channelsRepointed: number
  parentLinksRepointed: number
  uniqueIndexCreated: boolean
}

interface SessionRowLite {
  id: string
  created_at: string | null
  updated_at: string | null
  parent_session_id: string | null
}

/** 最小结构接口：LibSQLDatabase 与事务对象（LibSQLTransaction）均满足。 */
interface SqlExecutor {
  all<T = Record<string, unknown>>(query: ReturnType<typeof sql>): Promise<T[]>
}

const countRows = async (db: SqlExecutor, query: ReturnType<typeof sql>): Promise<number> => {
  const rows = await db.all<{ c: number | bigint }>(query)
  return Number(rows[0]?.c ?? 0)
}

/** sqlite_master 表存在性检查（防御：极老库/内存测试库可能缺次要表）。 */
const existingTables = async (db: SqlExecutor): Promise<Set<string>> => {
  const rows = await db.all<{ name: string }>(
    sql`SELECT name FROM sqlite_master WHERE type='table' AND name IN ('session_messages', 'task_run_logs', 'channels')`
  )
  return new Set(rows.map((r) => String(r.name)))
}

/**
 * 定主判据链。返回 [胜者, 判据名]。
 * 判据顺序（冻结条款 + 确定性收尾）：
 *   msg_count → ext_refs（被订阅）→ parent_activity（parent updated_at）→
 *   self_updated → id_tiebreak
 */
export function pickPrimaryRow(
  a: SessionRowLite & { msgCount: number; extRefCount: number; parentUpdated: string },
  b: SessionRowLite & { msgCount: number; extRefCount: number; parentUpdated: string }
): [SessionRowLite, 'msg_count' | 'ext_refs' | 'parent_activity' | 'self_updated' | 'id_tiebreak'] {
  if (a.msgCount !== b.msgCount) return [a.msgCount > b.msgCount ? a : b, 'msg_count']
  if (a.extRefCount !== b.extRefCount) return [a.extRefCount > b.extRefCount ? a : b, 'ext_refs']
  if (a.parentUpdated !== b.parentUpdated) return [a.parentUpdated > b.parentUpdated ? a : b, 'parent_activity']
  const aUpdated = a.updated_at ?? ''
  const bUpdated = b.updated_at ?? ''
  if (aUpdated !== bUpdated) return [aUpdated > bUpdated ? a : b, 'self_updated']
  return [a.id > b.id ? a : b, 'id_tiebreak']
}

/**
 * Run the agent_session_id unique migration with an externally provided database
 * instance (DataMigrationService 注入，避免与 DatabaseManager 循环依赖)。
 */
export async function runAgentSessionIdUniqueMigration(
  db: LibSQLDatabase<typeof schema>
): Promise<AgentSessionIdMergeOutcome> {
  const outcome: AgentSessionIdMergeOutcome = {
    dupGroups: 0,
    merged: [],
    messagesRepointed: 0,
    taskLogsRepointed: 0,
    channelsRepointed: 0,
    parentLinksRepointed: 0,
    uniqueIndexCreated: false
  }

  // ---- 1. dup 组查询（幂等入口：无组即 no-op）----
  const dupKernelIds = (
    await db.all<{ kernel_id: string }>(sql`
      SELECT agent_session_id AS kernel_id FROM sessions
      WHERE agent_session_id IS NOT NULL AND agent_session_id != ''
      GROUP BY agent_session_id HAVING COUNT(*) > 1
      ORDER BY agent_session_id
    `)
  ).map((r) => String(r.kernel_id))

  outcome.dupGroups = dupKernelIds.length
  if (dupKernelIds.length === 0) {
    logger.info('No duplicate agent_session_id groups found, merge phase skipped')
  }

  const tables = await existingTables(db)

  for (let i = 0; i < dupKernelIds.length; i++) {
    const kernelId = dupKernelIds[i]

    const rows = (
      await db.all<{ id: string; created_at: string | null; updated_at: string | null; parent_session_id: string | null }>(sql`
        SELECT id, created_at, updated_at, parent_session_id FROM sessions
        WHERE agent_session_id = ${kernelId}
        ORDER BY created_at ASC, id ASC
      `)
    ).map((r) => ({ ...r, id: String(r.id) }))

    if (rows.length < 2) continue // 并发窗口内已收敛，跳过

    // ---- 2. 逐对定主行：装配判据载荷 ----
    const withPayload = await Promise.all(
      rows.map(async (r) => {
        const msgCount = tables.has('session_messages')
          ? await countRows(db, sql`SELECT COUNT(*) AS c FROM session_messages WHERE session_id = ${r.id}`)
          : 0
        const taskRefCount = tables.has('task_run_logs')
          ? await countRows(db, sql`SELECT COUNT(*) AS c FROM task_run_logs WHERE session_id = ${r.id}`)
          : 0
        const channelRefCount = tables.has('channels')
          ? await countRows(db, sql`SELECT COUNT(*) AS c FROM channels WHERE session_id = ${r.id}`)
          : 0
        let parentUpdated = ''
        if (r.parent_session_id) {
          const parent = await db.all<{ updated_at: string | null }>(sql`
            SELECT updated_at FROM sessions WHERE id = ${r.parent_session_id}
          `)
          parentUpdated = parent[0]?.updated_at ?? ''
        }
        return { ...r, msgCount, extRefCount: taskRefCount + channelRefCount, parentUpdated }
      })
    )

    const [primary, rule] = pickPrimaryRow(withPayload[0], withPayload[1])
    const removed = withPayload.find((r) => r.id !== primary.id)!
    const evidence = withPayload
      .map((r) => `${r.id === primary.id ? '*' : ' '}${r.id}(msgs=${r.msgCount},extRefs=${r.extRefCount},parentUpdated=${r.parentUpdated || 'none'})`)
      .join(' | ')

    logger.info(`[data_0005] pair#${i + 1} kernel=${kernelId} rule=${rule} primary=${primary.id} removed=${removed.id} [${evidence}]`)

    // ---- 3. 先重指后删除（顺序硬约束；drizzle batch = 原生 BEGIN...COMMIT 原子批，
    // 同一连接顺序执行，任一语句失败整体回滚。不使用 db.transaction()：libsql 本地
    // client 的 transaction() 会交接连接句柄（Sqlite3Client#db 置 null 后懒新建），
    // :memory: 库上该机制产生全新空库连接，文件库亦有连接交接语义）----
    type BatchItem = Parameters<LibSQLDatabase<typeof schema>['batch']>[0][number]
    const repointLabels: string[] = []
    const batchItems: BatchItem[] = []

    if (tables.has('session_messages')) {
      batchItems.push(
        db.update(sessionMessagesTable).set({ session_id: primary.id }).where(eq(sessionMessagesTable.session_id, removed.id))
      )
      repointLabels.push('session_messages')
    }
    if (tables.has('task_run_logs')) {
      batchItems.push(
        db.update(taskRunLogsTable).set({ session_id: primary.id }).where(eq(taskRunLogsTable.session_id, removed.id))
      )
      repointLabels.push('task_run_logs')
    }
    if (tables.has('channels')) {
      batchItems.push(
        db.update(channelsTable).set({ sessionId: primary.id }).where(eq(channelsTable.sessionId, removed.id))
      )
      repointLabels.push('channels')
    }
    batchItems.push(
      db.update(sessionsTable).set({ parent_session_id: primary.id }).where(eq(sessionsTable.parent_session_id, removed.id))
    )
    repointLabels.push('sessions.parent_session_id')

    // DELETE 永远最后：全部重指完成后才删除非主行（顺序硬约束）
    batchItems.push(db.delete(sessionsTable).where(eq(sessionsTable.id, removed.id)))

    // batchItems 至少含 parent 重指 + DELETE 两条（恒非空）；drizzle batch 参数
    // 类型要求非空元组，此处展开满足
    const [headItem, ...tailItems] = batchItems
    const batchResults = (await db.batch([headItem!, ...tailItems])) as Array<{ rowsAffected?: number | bigint }>

    // batch 结果按序对应：逐条留「先重指后删除」日志证据
    repointLabels.forEach((label, idx) => {
      const n = Number(batchResults[idx]?.rowsAffected ?? 0)
      if (label === 'session_messages') outcome.messagesRepointed += n
      else if (label === 'task_run_logs') outcome.taskLogsRepointed += n
      else if (label === 'channels') outcome.channelsRepointed += n
      else outcome.parentLinksRepointed += n
      logger.info(`[data_0005] repoint ${idx + 1}/${repointLabels.length} ${label} ${removed.id} -> ${primary.id} (rows=${n}) [repoint-before-delete]`)
    })
    logger.info(`[data_0005] DELETE removed row ${removed.id} (rows=${Number(batchResults[batchResults.length - 1]?.rowsAffected ?? 0)}, all repoints completed first)`)

    outcome.merged.push({ kernelId, keptId: primary.id, removedId: removed.id, rule })
  }

  // ---- 4. 映射快照（渲染层缓存失效的权威源；失败不阻断 DB 迁移）----
  if (outcome.merged.length > 0) {
    try {
      const written = await writeMergeSnapshot(outcome.merged)
      logger.info(written ? '[data_0005] merge snapshot written for renderer reconciliation' : '[data_0005] merge snapshot already exists, kept original')
    } catch (error) {
      logger.warn('[data_0005] merge snapshot write failed (renderer reconciliation will skip; DB merge already committed)', {
        error: error instanceof Error ? error.message : String(error)
      })
    }
  }

  // ---- 5. UNIQUE 部分索引（幂等：已存在跳过）----
  const indexExists = (
    await db.all<{ name: string }>(sql`SELECT name FROM sqlite_master WHERE type='index' AND name = ${UNIQUE_INDEX_NAME}`)
  ).length
  if (indexExists === 0) {
    await db.run(sql`
      CREATE UNIQUE INDEX IF NOT EXISTS ${sql.raw(UNIQUE_INDEX_NAME)} ON sessions(agent_session_id)
      WHERE agent_session_id IS NOT NULL AND agent_session_id != ''
    `)
    outcome.uniqueIndexCreated = true
    logger.info(`[data_0005] unique partial index ${UNIQUE_INDEX_NAME} created`)
  } else {
    logger.info(`[data_0005] unique partial index ${UNIQUE_INDEX_NAME} already exists, skipped`)
  }

  logger.info('[data_0005] migration summary', { ...outcome })
  return outcome
}
