/**
 * U6 人机信号接收 store（S4.5 T6，契约 U6_human_signal_gateway.pyi @version 2.0.0）。
 *
 * 变更文档：.trae/documents/20260901_模块6_U6投递链路.md §2.6。
 *
 * 职责（本任务只做接收侧，UI 呈现归 T7/T8）：
 * - 按 signal_id 去重（T1 观-3）：防 F-F 补投/断线重连（T12 E1）重复投递——
 *   主进程桥接侧待投队列补投与 SSE 重连重放都会产生同 signal_id 重复帧；
 * - 按 signal_type 分桶（question_card / awaiting_human / notification /
 *   governance_status 四桶，有序 signal_id 列表），供 T7（请示卡/等待态）与
 *   T8（治理状态面板/通知）消费。
 *
 * 数据流：PY U6 publish → SSE 信封 u6_signal.v2.published → 主进程 GlobalEventStream
 * 按 sessionID 分发 → processKernelEvent/SessionRelay → AgentSessionStream_Chunk
 * （part type 'eureka-u6-signal'）→ AgentSessionMessages onChunk 拦截 → 本 store。
 *
 * 持久化：会话级瞬态信号，注册于 persist blacklist（不持久化）。
 */
import type { U6Signal, U6SignalType } from '@shared/agents/types'
import type { PayloadAction } from '@reduxjs/toolkit'
import { createSlice } from '@reduxjs/toolkit'

export interface U6SignalState {
  /** signal_id → U6Signal 去重索引（幂等消费基础）。 */
  bySignalId: Record<string, U6Signal>
  /** 四桶：按到达顺序的 signal_id 列表（T7/T8 按桶消费）。 */
  questionCards: string[]
  awaitingHuman: string[]
  notifications: string[]
  governanceStatus: string[]
}

/**
 * 账本反查重建信号的 signal_id 前缀（D-B5-2，2026-09-24 人类裁决 D6 选项 B）：
 * reload 后 awaitingHuman 桶（瞬态不持久化）按治理账本 awaiting_human 状态反查重建
 * ——与 u6Adjudication 的 ledgerReconciled（D-B4-B）同型同源（有界轮询 + reducer）。
 * 前缀键 = 幂等去重 + 与真实 P2a 信号（U6 生成 uuid）天然区分：
 * 重建/移除只作用于前缀键，真实信号的消散仍由 P2a clear 信号承载。
 */
export const AWAITING_RECOVERED_SIGNAL_PREFIX = 'awaiting-recovered:'

/** 账本挂起态（question_asked 事件在 SubmissionStore 内映射的 status 值，submission_store.py L23）。 */
const LEDGER_AWAITING_HUMAN_STATUS = 'awaiting_human'

/** 账本投影项最小形状（list_submissions_by_session 返回项的消费方视角）。 */
interface LedgerRecoveryItem {
  submission_id?: unknown
  status?: unknown
}

const initialState: U6SignalState = {
  bySignalId: {},
  questionCards: [],
  awaitingHuman: [],
  notifications: [],
  governanceStatus: []
}

/** signal_type → 桶键映射（四类各归其桶，未知类型不具现——契约枚举外的帧防御）。 */
const BUCKET_OF: Record<U6SignalType, keyof Omit<U6SignalState, 'bySignalId'>> = {
  question_card: 'questionCards',
  awaiting_human: 'awaitingHuman',
  notification: 'notifications',
  governance_status: 'governanceStatus'
}

const u6SignalSlice = createSlice({
  name: 'u6Signal',
  initialState,
  reducers: {
    /** U6 信号到达（AgentSessionMessages onChunk 拦截分发）。signal_id 重复时幂等跳过。 */
    signalReceived: (state, action: PayloadAction<U6Signal>) => {
      const signal = action.payload
      if (!signal?.signal_id || signal.signal_id in state.bySignalId) return
      const bucket = BUCKET_OF[signal.signal_type]
      if (!bucket) return
      state.bySignalId[signal.signal_id] = signal
      state[bucket].push(signal.signal_id)
    },
    /**
     * 账本反查重建（D-B5-2，裁决 D6 选项 B）：恢复期（reload 后桶空）按治理账本
     * 投影重建 awaitingHuman 桶——由 useU6AwaitingRecovery 有界轮询驱动
     * （同型同源 D-B4-B ledgerReconciled）。
     * - status=awaiting_human → 构造合成信号入桶（P2a 同型 payload：state=enter
     *   + submission_id + reason，foldAwaitingEntries 直接折叠）；signal_id 前缀键
     *   已在 → 幂等跳过；
     * - status 离开挂起态（终态集或执行链中间态：人类已裁决/事务推进）→ 仅移除
     *   合成前缀信号（真实信号消散归 P2a clear，不扩 scope）；
     * - 失败关闭：缺 submission_id / status 非法的投影项跳过（账本空 ≠ 无挂起）。
     */
    awaitingRecovered: (
      state,
      action: PayloadAction<{ sessionId: string; submissions: LedgerRecoveryItem[] }>
    ) => {
      const { sessionId, submissions } = action.payload
      if (typeof sessionId !== 'string' || !sessionId || !Array.isArray(submissions)) return
      for (const item of submissions) {
        const submissionId = item?.submission_id
        const status = item?.status
        if (typeof submissionId !== 'string' || !submissionId || typeof status !== 'string') continue
        const recoveredId = `${AWAITING_RECOVERED_SIGNAL_PREFIX}${submissionId}`
        if (status === LEDGER_AWAITING_HUMAN_STATUS) {
          if (recoveredId in state.bySignalId) continue
          state.bySignalId[recoveredId] = {
            signal_id: recoveredId,
            signal_type: 'awaiting_human',
            level: 'L2',
            session_id: sessionId,
            parent_session_id: null,
            payload: {
              state: 'enter',
              submission_id: submissionId,
              reason: '账本反查重建（reload 恢复）'
            },
            created_at: new Date().toISOString()
          }
          state.awaitingHuman.push(recoveredId)
        } else {
          // 离开挂起态（终态集或 submitted/decision_approved/dispatching/executing
          // 执行链）都意味着「不再等待人类」→ 仅移除合成前缀信号（失败关闭：
          // 真实信号消散归 P2a clear 承载，不扩 scope）
          if (!(recoveredId in state.bySignalId)) continue
          delete state.bySignalId[recoveredId]
          state.awaitingHuman = state.awaitingHuman.filter((id) => id !== recoveredId)
        }
      }
    },
    /** 清空（会话关闭/测试用；T7/T8 若需按会话清理可演进）。 */
    clearAll: (state) => {
      state.bySignalId = {}
      state.questionCards = []
      state.awaitingHuman = []
      state.notifications = []
      state.governanceStatus = []
    }
  }
})

export const u6SignalActions = u6SignalSlice.actions

export default u6SignalSlice.reducer
