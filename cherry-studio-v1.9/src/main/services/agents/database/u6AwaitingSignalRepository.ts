/**
 * DK-2（2026-09-26，变更档 20260926_模块0_OB9信号呈现链未随D1归零.md）：
 * u6 awaiting 持久化真相仓储——u6_awaiting_signals 表的唯一读写面。
 *
 * 写入方 = 主进程 u6_signal.v2.published tap（EurekaAgentService
 * startU6AwaitingPersistence 生产 deps）：
 * - question_card → upsertAwaiting（question_id 幂等键，重放/补投不产生重复行）；
 * - awaiting_human state=clear → markResolvedBySubmissionId；
 * - UI 决策回传成功（resolveU6QuestionDecision）→ markResolved。
 * 读取方 = AgentSession_GetU6AwaitingSignals IPC（渲染层 useU6AwaitingPull
 * 启动/激活对账拉取）——仅返回未核销行（resolved_at IS NULL）。
 *
 * D6 语义边界：「已忽略」是渲染层呈现态（账本不动、不触发 reply）——本表不因
 * ignore 核销；decided/ignored 终态不复活由渲染层键级防重承载（byQuestionId
 * 已存在即跳过），不在本层重复实现。
 */
import { loggerService } from '@logger'
import type { U6Signal } from '@shared/agents/types'
import { and, asc, eq, inArray, isNull } from 'drizzle-orm'

import { BaseService } from '../BaseService'
import { sessionsTable, u6AwaitingSignalsTable } from './schema'

const logger = loggerService.withContext('U6AwaitingSignalRepository')

/** question_card 信号的 question_id/submission_id 提取（payload.question 分形；缺键 fail-closed）。 */
function extractQuestionKeys(signal: U6Signal): { questionId: string; submissionId: string | null } {
  const payload = signal?.payload
  if (!payload || typeof payload !== 'object') return { questionId: '', submissionId: null }
  const question = (payload as Record<string, unknown>).question
  if (!question || typeof question !== 'object') return { questionId: '', submissionId: null }
  const q = question as Record<string, unknown>
  const questionId = typeof q.question_id === 'string' ? q.question_id : ''
  const submissionId = typeof q.submission_id === 'string' && q.submission_id ? q.submission_id : null
  return { questionId, submissionId }
}

class U6AwaitingSignalRepository extends BaseService {
  private static instance: U6AwaitingSignalRepository | null = null

  static getInstance(): U6AwaitingSignalRepository {
    if (!U6AwaitingSignalRepository.instance) {
      U6AwaitingSignalRepository.instance = new U6AwaitingSignalRepository()
    }
    return U6AwaitingSignalRepository.instance
  }

  /**
   * question_card 落账（幂等键 question_id——onConflictDoNothing：补投/重连重放/
   * 对账重跑不产生重复行；已核销行不被复活——同 question_id 的二次到达不重置
   * resolved_at）。
   */
  async upsertAwaiting(signal: U6Signal): Promise<void> {
    const { questionId, submissionId } = extractQuestionKeys(signal)
    if (!questionId || !signal?.signal_id || !signal?.session_id) {
      logger.warn('upsertAwaiting: missing question_id/signal_id/session_id, skipped (fail-closed)', {
        signalId: signal?.signal_id,
        questionId
      })
      return
    }
    const database = await this.getDatabase()
    await database
      .insert(u6AwaitingSignalsTable)
      .values({
        question_id: questionId,
        signal_id: signal.signal_id,
        kernel_session_id: signal.session_id,
        submission_id: submissionId,
        payload: JSON.stringify(signal),
        created_at: signal.created_at || new Date().toISOString(),
        resolved_at: null
      })
      .onConflictDoNothing()
  }

  /** 按 question_id 核销（UI 决策回传成功；submission_id 附带核销——双键同权）。 */
  async markResolved(questionId: string, submissionId: string | null): Promise<void> {
    const database = await this.getDatabase()
    const resolvedAt = new Date().toISOString()
    if (questionId) {
      await database
        .update(u6AwaitingSignalsTable)
        .set({ resolved_at: resolvedAt })
        .where(and(eq(u6AwaitingSignalsTable.question_id, questionId), isNull(u6AwaitingSignalsTable.resolved_at)))
    }
    if (submissionId) {
      await this.markResolvedBySubmissionId(submissionId)
    }
  }

  /** 按 submission_id 核销（awaiting_human state=clear——外部裁决/P2a 结算路径）。 */
  async markResolvedBySubmissionId(submissionId: string): Promise<void> {
    if (!submissionId) return
    const database = await this.getDatabase()
    await database
      .update(u6AwaitingSignalsTable)
      .set({ resolved_at: new Date().toISOString() })
      .where(and(eq(u6AwaitingSignalsTable.submission_id, submissionId), isNull(u6AwaitingSignalsTable.resolved_at)))
  }

  /**
   * 未核销信号全量（渲染层启动/激活对账拉取源）。按落账时间升序（与事件到达
   * 顺序同型）；payload 解析失败的脏行跳过 + warn（失败关闭：单行毒化不阻断
   * 其余——data_0004/zod 毒化教训同构）。
   */
  async listUnresolved(): Promise<U6Signal[]> {
    const database = await this.getDatabase()
    const rows = await database
      .select({ payload: u6AwaitingSignalsTable.payload, kernel_session_id: u6AwaitingSignalsTable.kernel_session_id })
      .from(u6AwaitingSignalsTable)
      .where(isNull(u6AwaitingSignalsTable.resolved_at))
      .orderBy(asc(u6AwaitingSignalsTable.created_at))

    // Stage0（2026-11-28 按会话隔离修复）：旧持久化行/主路径缺失时 payload 无
    // channel_session_id —— 读侧按 kernel_session_id 反查 Cherry 会话 id 补戳
    // （只读 heal，不改库）。查不到 → 保持无戳（渲染层归「未归属」桶，fail-closed）。
    const kernelIds = [
      ...new Set(rows.map((r) => r.kernel_session_id).filter((id): id is string => typeof id === 'string' && !!id))
    ]
    const kernelToCherry = new Map<string, string>()
    if (kernelIds.length > 0) {
      const mapped = await database
        .select({ id: sessionsTable.id, kernel: sessionsTable.agent_session_id })
        .from(sessionsTable)
        .where(inArray(sessionsTable.agent_session_id, kernelIds))
      for (const m of mapped) {
        if (typeof m.kernel === 'string' && m.kernel && m.id) kernelToCherry.set(m.kernel, m.id)
      }
    }

    const signals: U6Signal[] = []
    for (const row of rows) {
      try {
        const signal = JSON.parse(row.payload) as U6Signal
        if (!signal || typeof signal.signal_id !== 'string') continue
        const stamped = signal as U6Signal & { channel_session_id?: string }
        if (!stamped.channel_session_id) {
          const cherryId = kernelToCherry.get(row.kernel_session_id)
          if (cherryId) stamped.channel_session_id = cherryId
        }
        signals.push(signal)
      } catch (error) {
        logger.warn('listUnresolved: payload parse failed, row skipped (fail-closed)', {
          error: error instanceof Error ? error.message : String(error)
        })
      }
    }
    return signals
  }
}

export const u6AwaitingSignalRepository = U6AwaitingSignalRepository.getInstance()
