/**
 * Drizzle ORM schema for sessions and session_logs tables
 */

import { foreignKey, index, integer, sqliteTable, text } from 'drizzle-orm/sqlite-core'

import { agentsTable } from './agents.schema'

export const sessionsTable = sqliteTable('sessions', {
  id: text('id').primaryKey(),
  agent_type: text('agent_type').notNull(),
  agent_id: text('agent_id').notNull(), // Primary agent ID for the session
  name: text('name').notNull(),
  description: text('description'),
  accessible_paths: text('accessible_paths'), // JSON array of directory paths the agent can access

  instructions: text('instructions'),

  model: text('model').notNull(), // Main model ID (required)
  plan_model: text('plan_model'), // Optional plan/thinking model ID
  small_model: text('small_model'), // Optional small/fast model ID

  mcps: text('mcps'), // JSON array of MCP tool IDs
  allowed_tools: text('allowed_tools'), // JSON array of allowed tool IDs (whitelist)
  slash_commands: text('slash_commands'), // JSON array of slash command objects from SDK init

  // opencode 内核会话 id 指针（cherry session ↔ opencode session 映射）。
  // 注意：这只是桥接指针，不是消息副本——对话内容一律由 opencode 持久化。
  agent_session_id: text('agent_session_id').default(''),

  // 父子会话锚点（opencode 原生 parentID 的 Cherry 侧映射）：治理子会话指向其
  // 发起主会话的 Cherry session id（非内核 id）。主会话为 null。
  parent_session_id: text('parent_session_id'),

  // D1（2026-09-25 核镜像+来源过滤）：会话来源标记。
  // 取值：'user'（UI 面/缺省）|'delegation'（task 委派子会话）|'governance'（治理
  // 子会话）|'channel'（IM 渠道）|'test-bridge'（测试/脚本驱动，仅显式标记）。
  // default 'user' 是 data_0004 教训的硬兜底——历史行/缺省写入永不落 NULL。
  source: text('source').default('user'),

  // E62（2026-10-02 会话工程仓维度，F14d/SB8/L4）：工程仓分组键 =
  // 归一化后的 accessible_paths[0]（workspaceKey.ts workspaceKeyOf）。
  // NULL = 默认仓（历史行 / 无工程目录会话）——查询侧「显式仓视图下 NULL 兜底
  // 可见」（零丢失）；跨实例同仓一致由 <workspace>/.eureka/sessions.index.jsonl
  // 共享索引承载（列表面一致 / 内容面隔离）。
  workspace_key: text('workspace_key'),

  configuration: text('configuration'), // JSON, extensible settings

  sort_order: integer('sort_order').notNull().default(0), // Manual sort order (lower = first)

  created_at: text('created_at').notNull(),
  updated_at: text('updated_at').notNull()
})

// Foreign keys for sessions table
export const sessionsFkAgent = foreignKey({
  columns: [sessionsTable.agent_id],
  foreignColumns: [agentsTable.id],
  name: 'fk_session_agent_id'
}).onDelete('cascade')

// Indexes for sessions table
export const sessionsCreatedAtIdx = index('idx_sessions_created_at').on(sessionsTable.created_at)
export const sessionsMainAgentIdIdx = index('idx_sessions_agent_id').on(sessionsTable.agent_id)
export const sessionsModelIdx = index('idx_sessions_model').on(sessionsTable.model)
export const sessionsSortOrderIdx = index('idx_sessions_sort_order').on(sessionsTable.sort_order)
// E62：工程仓分组键索引（listSessions workspace 谓词 O(1)）
export const sessionsWorkspaceKeyIdx = index('idx_sessions_workspace').on(sessionsTable.workspace_key)
// 2026-11-16 会话目录架构：子会话按 parent_session_id 查询（listChildSessions / BFS）复合索引
export const sessionsParentSessionIdIdx = index('idx_sessions_parent_session_id').on(
  sessionsTable.parent_session_id,
  sessionsTable.created_at
)

export type SessionRow = typeof sessionsTable.$inferSelect
export type InsertSessionRow = typeof sessionsTable.$inferInsert
