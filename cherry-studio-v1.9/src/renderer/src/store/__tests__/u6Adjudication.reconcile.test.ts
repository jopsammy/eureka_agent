/**
 * D-B4-B 外部裁决对账 slice 测试（f13-infra-sweep B4 批末，波普尔之剑 coding 域）。
 *
 * 变更文档：.trae/documents/20260923_模块0_U6裁决卡外部裁决同步修复.md。
 *
 * 缺陷红锚：经 reply 端点（HTTP 直连）裁决后账本终态，但 u6Adjudication 无外部同步
 * 路径——badge/卡永不消散（evidence/B4/case19_adjudication/closeout*.json）。
 *
 * 本文件钉「对账收口」消费方契约（不变量 c：账本终态 → pending 脱离）：
 * - 终态集与桥接 _TERMINAL_SUBMISSION_STATUSES（u0_governance_consumer.py L1269）
 *   对齐：{rejected, execution_succeeded, execution_failed}；
 * - ledgerReconciled：仅 governance 型 + submission_id 匹配 + 账本明确终态 → decided；
 * - 失败关闭三防线：非终态不动 / 键不匹配不动（账本空≠已裁决）/ permission_ask 不对账；
 * - 幂等：重复对账不翻转已 decided 条目；
 * - entry 固化键：submission_id（对账主键）+ signal_session_id（核会话寻址键）。
 */
import type { U6Signal } from '@shared/agents/types'
import { combineReducers, createStore } from '@reduxjs/toolkit'
import { describe, expect, it } from 'vitest'

import u6AdjudicationReducer, {
  LEDGER_TERMINAL_STATUSES,
  entryFromSignal,
  selectPendingCount,
  selectPendingEntries,
  u6AdjudicationActions,
  type U6AdjudicationState
} from '@renderer/store/u6Adjudication'
import u6SignalReducer, { u6SignalActions } from '@renderer/store/u6Signal'

/** 账本投影最小形状（list_submissions_by_session 返回项的消费方视角）。 */
const ledgerItem = (submissionId: string, status: string) => ({ submission_id: submissionId, status })

const buildQuestionSignal = (
  signalId: string,
  questionId: string,
  overrides: Partial<U6Signal> = {},
  questionOverrides: Record<string, unknown> = {}
): U6Signal => ({
  signal_id: signalId,
  signal_type: 'question_card',
  level: 'L3',
  session_id: 'ses_core_1',
  parent_session_id: null,
  created_at: '2026-09-23T20:00:00+08:00',
  payload: {
    source: 'governance_submission',
    question: {
      question_id: questionId,
      session_id: 'ses_core_1',
      submission_id: `sub_${questionId}`,
      context_summary: `请示上下文 ${questionId}`,
      deadline_if_any: null,
      options: [
        { label: '批准', impact: '执行', risk: '低' },
        { label: '拒绝', impact: '维持现状', risk: '无' }
      ],
      ...questionOverrides
    }
  },
  ...overrides
})

const buildPermissionAskSignal = (signalId: string, questionId: string): U6Signal => ({
  signal_id: signalId,
  signal_type: 'question_card',
  level: 'L3',
  session_id: 'ses_core_1',
  parent_session_id: null,
  created_at: '2026-09-23T20:00:00+08:00',
  payload: {
    source: 'permission_ask',
    request_id: `req_${questionId}`,
    question: {
      question_id: questionId,
      context_summary: `权限请示 ${questionId}`,
      deadline_if_any: null,
      options: [
        { label: '允许一次', impact: '执行', risk: '低' },
        { label: '拒绝', impact: '维持现状', risk: '无' }
      ]
    }
  }
})

const rootReducer = combineReducers({ u6Signal: u6SignalReducer, u6Adjudication: u6AdjudicationReducer })
type TestRootState = ReturnType<typeof rootReducer>

const emptyState = (): U6AdjudicationState => u6AdjudicationReducer(undefined, { type: '@@INIT' })

describe('u6Adjudication — D-B4-B 外部裁决对账（ledgerReconciled）', () => {
  it('对账收口：账本终态的 governance pending 条目脱离 pending（badge 计数收敛）', () => {
    const store = createStore(rootReducer)
    store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-1', 'q-1')))
    store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-2', 'q-2')))
    store.dispatch(u6SignalActions.signalReceived(buildPermissionAskSignal('sig-3', 'q-3')))
    expect(selectPendingCount(store.getState() as TestRootState)).toBe(3)

    // 外部 reply 裁决后，轮询一轮拿到的账本投影：sub_q-1 已拒、sub_q-2 执行成功
    store.dispatch(
      u6AdjudicationActions.ledgerReconciled({
        submissions: [ledgerItem('sub_q-1', 'rejected'), ledgerItem('sub_q-2', 'execution_succeeded')]
      })
    )

    const state = store.getState() as TestRootState
    // 终态治理条目消散（F-H ③不留——外部裁决与本地点击同权）
    expect(selectPendingEntries(state).map((e) => e.question_id)).toEqual(['q-3'])
    expect(selectPendingCount(state)).toBe(1)
    // 收口留痕：decided + external 决策 + 账本终态 comment
    expect(state.u6Adjudication.byQuestionId['q-1'].status).toBe('decided')
    expect(state.u6Adjudication.byQuestionId['q-1'].decision?.decision).toBe('external')
    expect(state.u6Adjudication.byQuestionId['q-1'].decision?.comment).toContain('rejected')
    expect(state.u6Adjudication.byQuestionId['q-1'].decided_at).toBeTruthy()
    expect(state.u6Adjudication.byQuestionId['q-2'].status).toBe('decided')
  })

  it('失败关闭①：账本非终态（awaiting_human/executing）不消散', () => {
    const store = createStore(rootReducer)
    store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-1', 'q-1')))
    store.dispatch(
      u6AdjudicationActions.ledgerReconciled({
        submissions: [ledgerItem('sub_q-1', 'awaiting_human'), ledgerItem('sub_q-1', 'executing')]
      })
    )
    expect(selectPendingCount(store.getState() as TestRootState)).toBe(1)
  })

  it('失败关闭②：账本不含该 submission_id（键不匹配/空投影）不消散——账本空≠已裁决', () => {
    const store = createStore(rootReducer)
    store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-1', 'q-1')))
    store.dispatch(u6AdjudicationActions.ledgerReconciled({ submissions: [] }))
    store.dispatch(
      u6AdjudicationActions.ledgerReconciled({ submissions: [ledgerItem('sub_other', 'rejected')] })
    )
    expect(selectPendingCount(store.getState() as TestRootState)).toBe(1)
  })

  it('失败关闭③：permission_ask 型不对账（不在治理账本端点范围）', () => {
    const store = createStore(rootReducer)
    store.dispatch(u6SignalActions.signalReceived(buildPermissionAskSignal('sig-1', 'q-1')))
    store.dispatch(
      u6AdjudicationActions.ledgerReconciled({
        submissions: [ledgerItem('req_q-1', 'rejected')]
      })
    )
    expect(selectPendingCount(store.getState() as TestRootState)).toBe(1)
  })

  it('失败关闭④：旧持久化条目无 submission_id 固化键 → 对账跳过（不猜键）', () => {
    let state = emptyState()
    state = u6AdjudicationReducer(state, u6SignalActions.signalReceived(buildQuestionSignal('sig-1', 'q-1')))
    // 模拟 v1 旧持久化条目：剥离固化键（entryFromSignal 修复前/旧 persist 恢复形态）
    const legacy = { ...state.byQuestionId['q-1'] }
    delete (legacy as Record<string, unknown>).submission_id
    state = { ...state, byQuestionId: { ...state.byQuestionId, 'q-1': legacy } }
    state = u6AdjudicationReducer(
      state,
      u6AdjudicationActions.ledgerReconciled({ submissions: [ledgerItem('sub_q-1', 'rejected')] })
    )
    // 无键条目不动（hook 侧也不会为其发起轮询）
    expect(state.byQuestionId['q-1'].status).toBe('pending')
  })

  it('幂等：重复对账不翻转已 decided 条目（decided_at/decision 首次为准）', () => {
    const store = createStore(rootReducer)
    store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-1', 'q-1')))
    store.dispatch(
      u6AdjudicationActions.ledgerReconciled({ submissions: [ledgerItem('sub_q-1', 'rejected')] })
    )
    const first = (store.getState() as TestRootState).u6Adjudication.byQuestionId['q-1']
    store.dispatch(
      u6AdjudicationActions.ledgerReconciled({ submissions: [ledgerItem('sub_q-1', 'execution_failed')] })
    )
    const second = (store.getState() as TestRootState).u6Adjudication.byQuestionId['q-1']
    expect(second.status).toBe('decided')
    expect(second.decided_at).toBe(first.decided_at)
    expect(second.decision?.comment).toBe(first.decision?.comment)
  })

  it('契约钉定：终态集与桥接 _TERMINAL_SUBMISSION_STATUSES 对齐（三值）', () => {
    expect([...LEDGER_TERMINAL_STATUSES].sort()).toEqual(['execution_failed', 'execution_succeeded', 'rejected'])
  })

  it('entry 固化键：governance 型抄录 submission_id + signal_session_id（核会话寻址键）', () => {
    const entry = entryFromSignal(buildQuestionSignal('sig-1', 'q-1'))
    expect(entry?.submission_id).toBe('sub_q-1')
    expect(entry?.signal_session_id).toBe('ses_core_1')
    // permission_ask 型无 submission_id（null），signal_session_id 仍抄录
    const permEntry = entryFromSignal(buildPermissionAskSignal('sig-2', 'q-2'))
    expect(permEntry?.submission_id).toBeNull()
    expect(permEntry?.signal_session_id).toBe('ses_core_1')
  })
})
