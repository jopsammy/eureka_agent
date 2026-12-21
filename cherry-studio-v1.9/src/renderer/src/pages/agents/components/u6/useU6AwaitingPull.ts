/**
 * DK-2 渲染层双源修复（2026-09-26，变更档 20260926_模块0_OB9信号呈现链未随D1归零.md）。
 *
 * 缺陷：u6 裁决条目入 store 的唯一路径 = AgentSessionMessages 订阅拦截
 * （entryFromSignal），GES dispatch 对无订阅者频道丢帧——提交时无 UI 订阅的
 * 会话其 question_card 永不入 store（OB-9 呈现链缺失，面3 r1/r2 三档全红）。
 *
 * 修复 = 方案甲渲染层侧（双源，与主进程 tap + u6_awaiting_signals 持久化真相配套）：
 * - 源① 启动/激活时对账拉取：挂载 + activeSessionId 变化 → IPC
 *   （AgentSession_GetU6AwaitingSignals）读主进程持久化真相未核销行 → 逐条
 *   dispatch u6SignalActions.signalReceived（与事件到达同路径入双 store——
 *   u6Signal 分桶 + u6Adjudication extraReducer 入列，单一重建路径不另造）；
 * - 源② 主进程推送（零触点事件源延伸）：onU6AwaitingPublished 订阅——主进程
 *   tap 落账成功即 send，提交后零 UI 触点也可见（非激活档判据）；
 *   推送丢失由源①对账拉取兜底。
 *
 * D6 语义保持（风险约束）：decided/ignored 终态不复活——键级防重由
 * signalReceived → u6Adjudication extraReducer 承载（question_id 已在
 * byQuestionId 即跳过，任何状态不翻转），本 hook 不另设状态机。
 * 失败关闭：IPC 异常 → 不 dispatch 不崩（下轮激活/挂载自然重试）；
 * 非 question_card 帧防御性跳过（持久化真相只收 question_card，契约外帧不具现）。
 *
 * 同型同源先例：useU6AwaitingRecovery（D-B5-2 账本反查重建）/
 * useU6GovernanceLedgerReconcile（D-B4-B 外部裁决对账）。
 *
 * E10 出口①（2026-09-27，变更档 20260927_模块0_E10裁决堆积出口拓宽.md）：
 * 补消费「消散方向」——每轮成功拉取后 dispatch awaitingReconciled（本轮未核销
 * question_id 集），store 以 lastSeen diff 核销主进程侧已核销的 pending 条目
 * （governance 与 permission_ask 同权）。失败关闭：IPC 失败轮不 dispatch
 * （失败 ≠ 空集），与既有失败关闭同路径。
 *
 * 2026-12-10（变更档 20261210_模块0_u6拉取失败误核销修复）：主进程 IPC 已改
 * fail-closed——`listUnresolved()` 异常时 **reject**（不再返回 []）。本 hook 依赖
 * 「成功 = resolve（可能为空集）/ 失败 = reject」这一区分：只有 resolve 才 dispatch
 * awaitingReconciled 做 lastSeen diff 核销；reject 走 catch 不核销。如此一次瞬时的
 * IPC/DB 错误不会再被当作「全部已核销」而把待答卡永久判死（切回仍可见可答）。
 */
import { loggerService } from '@logger'
import { useEffect } from 'react'

import { useAppDispatch } from '@renderer/store'
import { u6AdjudicationActions } from '@renderer/store/u6Adjudication'
import { u6SignalActions } from '@renderer/store/u6Signal'
import type { U6Signal } from '@shared/agents/types'

const logger = loggerService.withContext('useU6AwaitingPull')

/** 仅 question_card 参与重建（持久化真相只收此类；契约外帧防御）。 */
function isQuestionCard(signal: U6Signal | undefined | null): signal is U6Signal {
  return !!signal && signal.signal_type === 'question_card' && typeof signal.signal_id === 'string'
}

/** question_card 信号的 question_id 提取（payload.question 分形；缺键 fail-closed 返回 null）。 */
export function extractAwaitingQuestionId(signal: U6Signal): string | null {
  const payload = signal?.payload
  if (!payload || typeof payload !== 'object') return null
  const question = (payload as Record<string, unknown>).question
  if (!question || typeof question !== 'object') return null
  const questionId = (question as Record<string, unknown>).question_id
  return typeof questionId === 'string' && questionId ? questionId : null
}

/**
 * awaiting 持久化真相对账拉取 + 主进程推送订阅。
 *
 * @param channelSessionId 当前 UI active 的 cherry 会话 id——仅作「激活时重拉」
 *   的触发键（对账真相是全局跨会话的，不按会话过滤；裁决中心全量 pending 语义）。
 */
export function useU6AwaitingPull(channelSessionId?: string | null): void {
  const dispatch = useAppDispatch()

  useEffect(() => {
    let cancelled = false
    const api = window.api?.agentSessionStream

    // 源②：主进程推送订阅（落账即达，零触点呈现）
    const unsubscribe = api?.onU6AwaitingPublished?.((signal: U6Signal) => {
      if (!isQuestionCard(signal)) return
      dispatch(u6SignalActions.signalReceived(signal))
    })

    // 源①：启动/激活对账拉取（推送丢失/历史挂起的兜底重建）
    void (async () => {
      try {
        const signals = await api?.getU6AwaitingSignals?.()
        if (cancelled || !Array.isArray(signals)) return
        for (const signal of signals) {
          if (!isQuestionCard(signal)) continue
          dispatch(u6SignalActions.signalReceived(signal))
        }
        // E10 出口①：消散方向——本轮未核销 question_id 集交 store 做 lastSeen diff
        // 核销（前轮在场、本轮缺席 = 主进程已核销）。仅成功拉取才 dispatch：
        // 失败轮走 catch（失败 ≠ 空集，不误核销）。
        const unresolvedQuestionIds = signals
          .filter(isQuestionCard)
          .map(extractAwaitingQuestionId)
          .filter((id): id is string => typeof id === 'string')
        dispatch(u6AdjudicationActions.awaitingReconciled({ unresolvedQuestionIds }))
      } catch (error) {
        // 失败关闭：主进程不可达/IPC 异常（fail-closed → invoke reject）不伪造挂起
        // 也不清空、不核销，下轮自然重试。
        logger.warn('awaiting 对账拉取失败（下轮重试）', { error: String(error) })
      }
    })()

    return () => {
      cancelled = true
      unsubscribe?.()
    }
  }, [channelSessionId, dispatch])
}

export default useU6AwaitingPull
