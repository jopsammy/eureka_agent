/**
 * f27 R5 重开（2026-10-25，功能组 A）：回合历史 = **纯派生重算**（不再依赖内存 Map）。
 *
 * 人类要求（FIX_SPEC3 R5-01 / R5-02）：
 * - 历史从「消息回合边界」+「`sessions.created_at`」重算（`planTurnTimeline`）；
 * - 启动 / 重载幂等：同输入同输出，不存在进程内累积状态；
 * - 当前树只含当前回合子节点（宿主按 plan 过滤，见 `ClusterTreeTrigger`）；
 * - 历史按 `created_at` 落回合；无 `created_at` 显式 unassigned，不伪造。
 *
 * 本 hook 只做「回合计划 → 只读快照记录」的派生：`buildSnapshot` 由宿主提供
 * （同一 VM 构建面），因此历史快照与实时树同源、可复算。
 */
import { useMemo } from 'react'

import type { ClusterTreeVM } from '@renderer/services/subagent/clusterTree'
import type { TurnHistoryPlan, TurnTimelinePlan } from '@renderer/services/subagent/turnTimeline'
import { createTurnSnapshot, type TurnArchiveRecord } from '@renderer/services/subagent/turnArchive'

/** 单会话历史展示上限（越旧越先被截断）。 */
export const MAX_CLUSTER_TURN_HISTORY = 20

const EMPTY_HISTORY: readonly TurnArchiveRecord[] = Object.freeze([])

export interface ClusterTurnHistoryInput {
  sessionId: string | null
  /** 回合时间线计划（`planTurnTimeline` 结果；与当前树过滤共用同一份）。 */
  plan: TurnTimelinePlan
  /** 为某个历史回合构建只读快照 VM；返回 null ⇒ 跳过（不伪造空快照）。 */
  buildSnapshot: (turn: TurnHistoryPlan) => ClusterTreeVM | null
}

/**
 * 回合历史 hook：从回合计划派生历史记录（最新在前，按 `createdAt` 降序、null 最后）。
 * 无副作用、无模块级存储；重启/重载后由同一数据源重算出相同结果（幂等）。
 */
export const useClusterTurnHistory = (input: ClusterTurnHistoryInput): readonly TurnArchiveRecord[] => {
  const { sessionId, plan, buildSnapshot } = input
  return useMemo(() => {
    if (sessionId === null) return EMPTY_HISTORY
    const records: TurnArchiveRecord[] = []
    for (const turn of plan.history) {
      const vm = buildSnapshot(turn)
      if (!vm) continue
      records.push(
        createTurnSnapshot({
          vm,
          originInputId: turn.originInputId,
          rootInputSummary: turn.summary ?? '',
          createdAt: turn.startedAt
        })
      )
    }
    // history 已按消息顺序（旧→新）；展示最新在前。null createdAt 最后。
    records.sort((a, b) => {
      const ta = a.createdAt === null ? null : Date.parse(a.createdAt)
      const tb = b.createdAt === null ? null : Date.parse(b.createdAt)
      if (ta === null && tb === null) return 0
      if (ta === null) return 1
      if (tb === null) return -1
      if (ta === tb) return 0
      return ta < tb ? 1 : -1
    })
    return Object.freeze(records.slice(0, MAX_CLUSTER_TURN_HISTORY))
  }, [sessionId, plan, buildSnapshot])
}
