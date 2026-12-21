/**
 * Drizzle ORM schema for u6_awaiting_signals table
 *
 * DK-2（2026-09-26，变更档 20260926_模块0_OB9信号呈现链未随D1归零.md）：
 * u6 question_card 信号的 awaiting 持久化真相——主进程 u6_signal.v2.published tap
 * 落账（与订阅解耦，GES dispatch 丢帧不影响本表），渲染层启动/激活时对账拉取
 * （AgentSession_GetU6AwaitingSignals IPC）merge 进裁决中心。
 *
 * 物理建表归 data_0007（DataMigrationService 同构先例 data_0002~0006——
 * CREATE TABLE IF NOT EXISTS 幂等，不入 drizzle journal）。
 */
import { index, sqliteTable, text } from 'drizzle-orm/sqlite-core'

export const u6AwaitingSignalsTable = sqliteTable('u6_awaiting_signals', {
  /** 裁决主键（渲染卡与回传永远同键，T1 §2.5；幂等去重键）。 */
  question_id: text('question_id').primaryKey(),
  /** 原信号 id（详情按 id 召回的锚点键）。 */
  signal_id: text('signal_id').notNull(),
  /** 核会话 id（signal.session_id ses_…——账本 find_by_session_id 的键）。 */
  kernel_session_id: text('kernel_session_id').notNull(),
  /** 治理上交对账主键（governance_submission 型固化；permission_ask 型 null）。 */
  submission_id: text('submission_id'),
  /** 完整 U6Signal JSON（渲染层 merge 时经 entryFromSignal 重建条目——单一重建路径）。 */
  payload: text('payload').notNull(),
  /** 信号到达（落账）时间戳（ISO 字符串，与 U6Signal.created_at 同型）。 */
  created_at: text('created_at').notNull(),
  /** 核销时间戳（null = 挂起中；awaiting clear / UI 决策回传成功时置位）。 */
  resolved_at: text('resolved_at')
})

export const u6AwaitingSignalsSubmissionIdx = index('idx_u6_awaiting_signals_submission').on(
  u6AwaitingSignalsTable.submission_id
)
export const u6AwaitingSignalsResolvedIdx = index('idx_u6_awaiting_signals_resolved').on(
  u6AwaitingSignalsTable.resolved_at
)

export type U6AwaitingSignalRow = typeof u6AwaitingSignalsTable.$inferSelect
export type InsertU6AwaitingSignalRow = typeof u6AwaitingSignalsTable.$inferInsert
