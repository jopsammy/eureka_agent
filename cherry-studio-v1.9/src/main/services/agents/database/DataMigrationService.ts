/**
 * Data Migration Service
 *
 * Handles data migrations (not schema changes) that require code logic.
 * These migrations are tracked in the migrations table with a 'data_' prefix.
 */

import type { Client } from '@libsql/client'
import { loggerService } from '@logger'
import { sql } from 'drizzle-orm'
import type { LibSQLDatabase } from 'drizzle-orm/libsql'

import type * as schema from './schema'
import { migrations, type NewMigration } from './schema/migrations.schema'

const logger = loggerService.withContext('DataMigrationService')

export interface DataMigration {
  version: number
  tag: string
  description: string
  migrate: (db: LibSQLDatabase<typeof schema>) => Promise<void>
}

/**
 * Registry of all data migrations.
 * Add new migrations here with incrementing version numbers starting at 10000
 * to avoid conflicts with schema migrations.
 *
 * Note: Migrations receive the db instance to avoid circular dependency with DatabaseManager.
 */
const DATA_MIGRATIONS: DataMigration[] = [
  {
    version: 10001,
    tag: 'data_0001_fix_block_references',
    description: 'Fix missing block IDs in message.blocks array',
    migrate: async (db) => {
      // Dynamic import to avoid circular dependency
      const { runBlockReferencesMigration } = await import('./migrateBlockReferences')
      const result = await runBlockReferencesMigration(db)
      logger.info('Block references migration result', {
        totalMessages: result.totalMessages,
        messagesFixed: result.messagesFixed,
        blockReferencesAdded: result.blockReferencesAdded,
        errors: result.errors.length
      })
      if (result.errors.length > 0) {
        logger.warn('Some messages failed to migrate', { errors: result.errors })
      }
    }
  },
  {
    version: 10002,
    tag: 'data_0002_session_agent_session_id',
    description:
      'Add sessions.agent_session_id column (opencode session pointer) and backfill from legacy session_messages.agent_session_id',
    migrate: async (db) => {
      // 1. 加列（幂等：已存在时忽略）
      try {
        await db.run(sql`ALTER TABLE sessions ADD COLUMN agent_session_id text DEFAULT ''`)
        logger.info('Added sessions.agent_session_id column')
      } catch (error) {
        logger.warn('sessions.agent_session_id already exists (or ALTER failed)', { error })
      }

      // 2. 从旧 session_messages 回填映射（取每个会话最新的非空 agent_session_id）
      try {
        await db.run(sql`
          UPDATE sessions
          SET agent_session_id = (
            SELECT sm.agent_session_id
            FROM session_messages sm
            WHERE sm.session_id = sessions.id
              AND sm.agent_session_id IS NOT NULL
              AND sm.agent_session_id != ''
            ORDER BY sm.created_at DESC
            LIMIT 1
          )
          WHERE agent_session_id IS NULL OR agent_session_id = ''
        `)
        logger.info('Backfilled sessions.agent_session_id from session_messages')
      } catch (error) {
        logger.warn('Backfill sessions.agent_session_id failed (session_messages may not exist)', { error })
      }
    }
  },
  {
    version: 10003,
    tag: 'data_0003_sessions_parent_session_id',
    description: 'Add sessions.parent_session_id column (governance child session anchor to parent Cherry session id)',
    migrate: async (db) => {
      try {
        await db.run(sql`ALTER TABLE sessions ADD COLUMN parent_session_id text`)
        logger.info('Added sessions.parent_session_id column')
      } catch (error) {
        logger.warn('sessions.parent_session_id already exists (or ALTER failed)', { error })
      }
    }
  },
  {
    version: 10004,
    tag: 'data_0004_sessions_accessible_paths_backfill',
    description:
      'Backfill sessions.accessible_paths NULL rows to empty array (2026-08-26: governance child rows inserted by registerChildSession lacked this field, poisoning renderer listSessions zod validation)',
    migrate: async (db) => {
      try {
        await db.run(sql`UPDATE sessions SET accessible_paths = '[]' WHERE accessible_paths IS NULL`)
        logger.info('Backfilled sessions.accessible_paths NULL rows to empty array')
      } catch (error) {
        logger.warn('Backfill sessions.accessible_paths failed (sessions may not exist)', { error })
      }
    }
  },
  {
    version: 10005,
    tag: 'data_0005_sessions_agent_session_id_unique',
    description:
      'Merge duplicate sessions rows sharing the same agent_session_id (repoint-then-delete, frozen merge semantics) and add unique partial index on sessions.agent_session_id',
    migrate: async (db) => {
      const { runAgentSessionIdUniqueMigration } = await import('./migrateAgentSessionIdUnique')
      const result = await runAgentSessionIdUniqueMigration(db)
      logger.info('agent_session_id unique migration result', {
        dupGroups: result.dupGroups,
        mergedPairs: result.merged.length,
        messagesRepointed: result.messagesRepointed,
        taskLogsRepointed: result.taskLogsRepointed,
        channelsRepointed: result.channelsRepointed,
        parentLinksRepointed: result.parentLinksRepointed,
        uniqueIndexCreated: result.uniqueIndexCreated
      })
    }
  },
  {
    version: 10006,
    tag: 'data_0006_sessions_source',
    description:
      'Add sessions.source column (session origin marker, D1 核镜像+来源过滤) and backfill: governance-child configuration -> governance; parent_session_id non-null -> delegation; channels binding -> channel; else user',
    migrate: async (db) => {
      // 1. 加列（幂等：已存在时忽略；DEFAULT 'user' = data_0004 教训硬兜底——
      //    SQLite ALTER ADD COLUMN DEFAULT 语义下存量行读取即为 'user'，绝不落 NULL）
      try {
        await db.run(sql`ALTER TABLE sessions ADD COLUMN source text DEFAULT 'user'`)
        logger.info('Added sessions.source column')
      } catch (error) {
        logger.warn('sessions.source already exists (or ALTER failed)', { error })
      }

      // 2. 回填（顺序硬约束：governance 先于 delegation——governance-child 行
      //    parent_session_id 亦非空，必须先标 governance 再兜底 delegation；
      //    每步独立 try：极老库可能缺 configuration 列/channels 表，单步失败
      //    不阻断其余（缺省 'user' 已保底，保守回填原则：仅三种明确信号判非 user）。
      //    仅回填当前读作 'user' 的行：显式写入的来源（如 registerChildSession
      //    新写入的 'governance'）不被覆盖，迁移幂等可重入。
      try {
        await db.run(sql`
          UPDATE sessions SET source = 'governance'
          WHERE source = 'user'
            AND configuration IS NOT NULL
            AND json_extract(configuration, '$.kind') = 'governance-child'
        `)
        logger.info('Backfilled sessions.source=governance (governance-child configuration)')
      } catch (error) {
        logger.warn('Backfill sessions.source=governance failed (configuration column may not exist)', { error })
      }

      try {
        await db.run(sql`
          UPDATE sessions SET source = 'delegation'
          WHERE source = 'user'
            AND parent_session_id IS NOT NULL
        `)
        logger.info('Backfilled sessions.source=delegation (parent_session_id non-null)')
      } catch (error) {
        logger.warn('Backfill sessions.source=delegation failed (parent_session_id may not exist)', { error })
      }

      try {
        await db.run(sql`
          UPDATE sessions SET source = 'channel'
          WHERE source = 'user'
            AND id IN (SELECT session_id FROM channels WHERE session_id IS NOT NULL)
        `)
        logger.info('Backfilled sessions.source=channel (channels binding)')
      } catch (error) {
        logger.warn('Backfill sessions.source=channel failed (channels table may not exist)', { error })
      }
    }
  },
  {
    version: 10007,
    tag: 'data_0007_u6_awaiting_signals',
    description:
      'Create u6_awaiting_signals table (DK-2 awaiting 持久化真相：u6 question_card 主进程 tap 落账 + 核销，渲染层启动/激活对账拉取源)',
    migrate: async (db) => {
      // 建表 + 索引（CREATE IF NOT EXISTS 幂等——同 data_0002~0006 的「幂等可重入」
      // 设计：迁移中段失败不记账，下次启动重跑安全）。
      await db.run(sql`
        CREATE TABLE IF NOT EXISTS u6_awaiting_signals (
          question_id text PRIMARY KEY,
          signal_id text NOT NULL,
          kernel_session_id text NOT NULL,
          submission_id text,
          payload text NOT NULL,
          created_at text NOT NULL,
          resolved_at text
        )
      `)
      await db.run(
        sql`CREATE INDEX IF NOT EXISTS idx_u6_awaiting_signals_submission ON u6_awaiting_signals(submission_id)`
      )
      await db.run(
        sql`CREATE INDEX IF NOT EXISTS idx_u6_awaiting_signals_resolved ON u6_awaiting_signals(resolved_at)`
      )
      logger.info('Created u6_awaiting_signals table (DK-2 awaiting persistence truth)')
    }
  },
  {
    version: 10008,
    tag: 'data_0008_e62_workspace_key',
    description:
      'E62（F14d/SB8/L4）会话工程仓维度：Add sessions.workspace_key column (归一化 accessible_paths[0] 分组键) + idx_sessions_workspace 索引 + TS 回填（NULL/空保持 NULL = 默认仓零丢失）',
    migrate: async (db) => {
      // 1. 加列（幂等：已存在时忽略——与 drizzle 迁移 0008 双轨兜底，同
      //    data_0002/0003/0006 先例；老库由本迁移补列，新库由 drizzle 先加列）。
      try {
        await db.run(sql`ALTER TABLE sessions ADD COLUMN workspace_key text`)
        logger.info('Added sessions.workspace_key column (E62)')
      } catch (error) {
        logger.warn('sessions.workspace_key already exists (or ALTER failed)', { error })
      }

      // 2. 索引（幂等 IF NOT EXISTS；listSessions workspace 谓词 O(1)，M3）
      try {
        await db.run(sql`CREATE INDEX IF NOT EXISTS idx_sessions_workspace ON sessions (workspace_key)`)
      } catch (error) {
        logger.warn('idx_sessions_workspace already exists (or CREATE INDEX failed)', { error })
      }

      // 3. TS 回填：workspace_key = workspaceKeyOf(accessible_paths[0])（同源纯函数，
      //    win32 反斜杠/大小写/盘符归一在 SQL 内不可表达）；只补 IS NULL 行——
      //    显式已有值不被覆盖（幂等可重入）；NULL/'[]'/解析失败保持 NULL（默认仓）。
      //    变更档 §2.1-1「迁移零丢失」：全量 id 集合不变（只 UPDATE 不 DELETE）。
      try {
        const { workspaceKeyOf } = await import('../services/workspaceKey')
        const rows = await db.all<{ id: string; accessible_paths: string | null }>(
          sql`SELECT id, accessible_paths FROM sessions WHERE workspace_key IS NULL AND accessible_paths IS NOT NULL`
        )
        let backfilled = 0
        for (const row of rows) {
          let key: string | null = null
          try {
            const paths = JSON.parse(row.accessible_paths ?? '[]') as unknown
            if (Array.isArray(paths) && typeof paths[0] === 'string' && paths[0].trim() !== '') {
              key = workspaceKeyOf(paths[0])
            }
          } catch {
            key = null // 毒化行保持 NULL（默认仓兜底可见，不毒化迁移）
          }
          if (key !== null) {
            await db.run(sql`UPDATE sessions SET workspace_key = ${key} WHERE id = ${row.id}`)
            backfilled++
          }
        }
        logger.info('Backfilled sessions.workspace_key from accessible_paths[0] (E62)', {
          scanned: rows.length,
          backfilled
        })
      } catch (error) {
        logger.warn('Backfill sessions.workspace_key failed', { error })
      }
    }
  },
  {
    version: 10009,
    tag: 'data_0009_sessions_parent_session_id_index',
    description:
      '2026-11-16 会话目录架构：idx_sessions_parent_session_id（parent_session_id, created_at）幂等索引迁移——子会话 listChildSessions/BFS 走 parent 索引',
    migrate: async (db) => {
      try {
        await db.run(
          sql`CREATE INDEX IF NOT EXISTS idx_sessions_parent_session_id ON sessions (parent_session_id, created_at)`
        )
        logger.info('Created idx_sessions_parent_session_id')
      } catch (error) {
        logger.warn('idx_sessions_parent_session_id create failed (or table missing)', { error })
      }
    }
  },
  {
    version: 10010,
    tag: 'data_0010_backfill_sessions_workspace_key',
    description:
      '2026-12-17 左侧会话栏按工程仓严格过滤：全量回填 sessions.workspace_key IS NULL 且 accessible_paths 非空的行（同源 workspaceKeyFromPaths；幂等可重入、只 UPDATE 不 DELETE、毒化行保持 NULL、不覆盖已有 key）',
    migrate: async (db) => {
      // 2026-12-17 #6：关键回填失败必须向上抛出（executeMigration catch 决定不记账、下次重试），
      // 不得内部 try/catch 自吞后被记为已应用（否则存量 NULL 未回填 → 严格过滤下会话被永久隐藏）。
      // 仅逐行 JSON 解析失败（毒化行）按行跳过保持 NULL，不视为迁移失败。
      const { workspaceKeyFromPaths } = await import('../services/workspaceKey')
      const rows = await db.all<{ id: string; accessible_paths: string | null }>(
        sql`SELECT id, accessible_paths FROM sessions WHERE workspace_key IS NULL AND accessible_paths IS NOT NULL`
      )
      let backfilled = 0
      for (const row of rows) {
        let key: string | null = null
        try {
          const paths = JSON.parse(row.accessible_paths ?? '[]') as unknown
          if (Array.isArray(paths)) {
            key = workspaceKeyFromPaths(paths.filter((item): item is string => typeof item === 'string'))
          }
        } catch {
          key = null // 毒化行保持 NULL（不毒化迁移）
        }
        if (key !== null) {
          await db.run(
            sql`UPDATE sessions SET workspace_key = ${key} WHERE id = ${row.id} AND workspace_key IS NULL`
          )
          backfilled++
        }
      }
      logger.info('Backfilled sessions.workspace_key for NULL rows (data_0010)', {
        scanned: rows.length,
        backfilled
      })
    }
  }
]

export class DataMigrationService {
  private db: LibSQLDatabase<typeof schema>
  private client: Client

  constructor(db: LibSQLDatabase<typeof schema>, client: Client) {
    this.db = db
    this.client = client
  }

  async runDataMigrations(): Promise<void> {
    try {
      logger.info('Starting data migration check...')

      // Ensure migrations table exists
      const hasMigrationsTable = await this.migrationsTableExists()
      if (!hasMigrationsTable) {
        logger.info('Migrations table not found, skipping data migrations')
        return
      }

      // Get applied migrations
      const appliedMigrations = await this.db.select().from(migrations)
      const appliedVersions = new Set(appliedMigrations.map((m) => Number(m.version)))

      // Find pending data migrations
      const pendingMigrations = DATA_MIGRATIONS.filter((m) => !appliedVersions.has(m.version)).sort(
        (a, b) => a.version - b.version
      )

      if (pendingMigrations.length === 0) {
        logger.info('No pending data migrations')
        return
      }

      logger.info(`Found ${pendingMigrations.length} pending data migrations`)

      // Execute pending migrations
      for (const migration of pendingMigrations) {
        await this.executeMigration(migration)
      }

      logger.info('All data migrations completed successfully')
    } catch (error) {
      logger.error('Data migration failed:', { error })
      throw error
    }
  }

  private async migrationsTableExists(): Promise<boolean> {
    try {
      const table = await this.client.execute(`SELECT name FROM sqlite_master WHERE type='table' AND name='migrations'`)
      return table.rows.length > 0
    } catch (error) {
      logger.error('Failed to check migrations table status:', { error })
      throw error
    }
  }

  private async executeMigration(migration: DataMigration): Promise<void> {
    try {
      logger.info(`Executing data migration ${migration.tag}: ${migration.description}`)
      const startTime = Date.now()

      // Note: If migrate() partially completes and then throws, the migration
      // is NOT recorded as applied. On next startup it will re-run, which is
      // safe because individual migrations are designed to be idempotent.
      await migration.migrate(this.db)

      // Record migration as applied
      // 2026-08-26 实锤修复：启动期存在两条并发初始化路径（initCherryAssistant 的
      // Promise.all 内多个调用方同时 getInstance → runDataMigrations），双方都把同一
      // 迁移判为 pending 并先后 insert 记账，后者命中 migrations.version 主键冲突
      // （SQLITE_CONSTRAINT_PRIMARYKEY）→ 整个 DB 初始化被拖炸。onConflictDoNothing
      // 与 migrate() 的幂等设计对齐：并发/重复记账静默胜出一次即可。
      const newMigration: NewMigration = {
        version: migration.version,
        tag: migration.tag,
        executedAt: Date.now()
      }

      await this.db.insert(migrations).values(newMigration).onConflictDoNothing()

      const executionTime = Date.now() - startTime
      logger.info(`Data migration ${migration.tag} completed in ${executionTime}ms`)
    } catch (error) {
      logger.error(`Data migration ${migration.tag} failed:`, { error })
      throw error
    }
  }
}
