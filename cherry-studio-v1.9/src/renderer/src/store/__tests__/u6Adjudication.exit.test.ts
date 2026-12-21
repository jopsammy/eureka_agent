/**
 * E10 裁决堆积出口拓宽——store 层判据（f13-infra-sweep T9-E.1 批，波普尔之剑 coding 域）。
 *
 * 变更文档：.trae/documents/20260927_模块0_E10裁决堆积出口拓宽.md。
 *
 * 缺陷红锚（机制已坐实，ledger/33 §二 E10 行）：
 * - permission_ask 型无任何自动收口（ledgerReconciled :214 明确跳过），不点就永久 pending；
 * - 决策回传失败仅 warn 保持 pending（useU6DecisionSubmit.ts:34），无重试无死信；
 * - 无批量清理通道。
 *
 * 本文件钉「出口拓宽」消费方契约：
 * - 不变量 (c) 对账收口：awaitingReconciled——lastSeen diff（前轮在场、本轮缺席 =
 *   主进程已核销）→ pending 消散，governance 与 permission_ask 同权；
 * - 失败关闭：仅 pending 可核销 / 首轮 seed 无 diff / 从未在场不猜键；
 * - 不变量 (b) 失败关闭：markSubmitDeadLetter 死信标记（可观测、可人工再武装/忽略）；
 * - ignoreAllPending 批量清理（呈现层忽略，账本不动，D6 语义不变）。
 */
import type { U6Signal } from '@shared/agents/types'
import { combineReducers, createStore } from '@reduxjs/toolkit'
import { describe, expect, it } from 'vitest'

import u6AdjudicationReducer, {
  selectDeadLetterEntries,
  selectPendingCount,
  selectPendingEntries,
  u6AdjudicationActions
} from '@renderer/store/u6Adjudication'
import u6SignalReducer, { u6SignalActions } from '@renderer/store/u6Signal'

const govSignal = (signalId: string, questionId: string): U6Signal =>
  ({
    signal_id: signalId,
    signal_type: 'question_card',
    level: 'L3',
    session_id: 'ses_core_1',
    parent_session_id: null,
    created_at: '2026-09-27T10:00:00+08:00',
    payload: {
      source: 'governance_submission',
      question: {
        question_id: questionId,
        session_id: 'ses_core_1',
        submission_id: `sub_${questionId}`,
        context_summary: `治理请示 ${questionId}`,
        deadline_if_any: null,
        options: [{ label: '批准', impact: '执行', risk: '低' }]
      }
    }
  }) as U6Signal

const permSignal = (signalId: string, questionId: string): U6Signal =>
  ({
    signal_id: signalId,
    signal_type: 'question_card',
    level: 'L3',
    session_id: 'ses_core_1',
    parent_session_id: null,
    created_at: '2026-09-27T10:00:00+08:00',
    payload: {
      source: 'permission_ask',
      request_id: `req_${questionId}`,
      question: {
        question_id: questionId,
        context_summary: `权限请示 ${questionId}`,
        deadline_if_any: null,
        options: [{ label: '允许一次', impact: '执行', risk: '低' }]
      }
    }
  }) as U6Signal

const rootReducer = combineReducers({ u6Signal: u6SignalReducer, u6Adjudication: u6AdjudicationReducer })
type TestRootState = ReturnType<typeof rootReducer>

describe('u6Adjudication — E10 出口①：awaiting 对账核销（permission_ask 纳入）', () => {
  it('对账收口：前轮在场、本轮缺席的 permission_ask pending 条目核销消散', () => {
    const store = createStore(rootReducer)
    store.dispatch(u6SignalActions.signalReceived(permSignal('sig-1', 'q-1')))
    store.dispatch(u6SignalActions.signalReceived(govSignal('sig-2', 'q-2')))
    expect(selectPendingCount(store.getState() as TestRootState)).toBe(2)

    // 首轮拉取：seed lastSeen（两者皆未核销，无 diff 不核销）
    store.dispatch(u6AdjudicationActions.awaitingReconciled({ unresolvedQuestionIds: ['q-1', 'q-2'] }))
    expect(selectPendingCount(store.getState() as TestRootState)).toBe(2)

    // 本轮拉取：q-1 缺席 = 主进程已核销（决策回传落账/已失效）→ 消散
    store.dispatch(u6AdjudicationActions.awaitingReconciled({ unresolvedQuestionIds: ['q-2'] }))
    const state = store.getState() as TestRootState
    expect(selectPendingEntries(state).map((e) => e.question_id)).toEqual(['q-2'])
    expect(state.u6Adjudication.byQuestionId['q-1'].status).toBe('decided')
    expect(state.u6Adjudication.byQuestionId['q-1'].decision?.decision).toBe('external')
    expect(state.u6Adjudication.byQuestionId['q-1'].decision?.comment).toContain('awaiting')
  })

  it('governance 型同权核销（awaiting 表对两型同键落账）', () => {
    const store = createStore(rootReducer)
    store.dispatch(u6SignalActions.signalReceived(govSignal('sig-1', 'q-1')))
    store.dispatch(u6AdjudicationActions.awaitingReconciled({ unresolvedQuestionIds: ['q-1'] }))
    store.dispatch(u6AdjudicationActions.awaitingReconciled({ unresolvedQuestionIds: [] }))
    const state = store.getState() as TestRootState
    expect(selectPendingCount(state)).toBe(0)
    expect(state.u6Adjudication.byQuestionId['q-1'].status).toBe('decided')
  })

  it('失败关闭①：首轮 seed 不核销（首轮缺席 ≠ 已核销，可能从未落账）', () => {
    const store = createStore(rootReducer)
    store.dispatch(u6SignalActions.signalReceived(permSignal('sig-1', 'q-legacy')))
    // 旧残留条目：从未进入 lastSeen，首轮拉取缺席 → 不猜键不核销
    store.dispatch(u6AdjudicationActions.awaitingReconciled({ unresolvedQuestionIds: [] }))
    expect(selectPendingCount(store.getState() as TestRootState)).toBe(1)
  })

  it('失败关闭②：decided/ignored 终态不被对账翻转（核销只作用 pending）', () => {
    const store = createStore(rootReducer)
    store.dispatch(u6SignalActions.signalReceived(permSignal('sig-1', 'q-1')))
    store.dispatch(u6SignalActions.signalReceived(permSignal('sig-2', 'q-2')))
    store.dispatch(
      u6AdjudicationActions.markDecided({
        question_id: 'q-1',
        decision: { decision: '允许一次', selected_option: '允许一次', comment: null }
      })
    )
    store.dispatch(u6AdjudicationActions.markIgnored({ question_id: 'q-2' }))
    store.dispatch(u6AdjudicationActions.awaitingReconciled({ unresolvedQuestionIds: ['q-1', 'q-2'] }))
    store.dispatch(u6AdjudicationActions.awaitingReconciled({ unresolvedQuestionIds: [] }))
    const state = store.getState() as TestRootState
    expect(state.u6Adjudication.byQuestionId['q-1'].status).toBe('decided')
    expect(state.u6Adjudication.byQuestionId['q-1'].decision?.decision).toBe('允许一次')
    expect(state.u6Adjudication.byQuestionId['q-2'].status).toBe('ignored')
  })
})

describe('u6Adjudication — E10 出口②：回传失败死信标记', () => {
  it('markSubmitDeadLetter：pending → dead_letter（记 dead_letter_at + submit_error，可观测）', () => {
    const store = createStore(rootReducer)
    store.dispatch(u6SignalActions.signalReceived(permSignal('sig-1', 'q-1')))
    store.dispatch(u6AdjudicationActions.markSubmitDeadLetter({ question_id: 'q-1', error: 'bridge 503' }))
    const state = store.getState() as TestRootState
    const entry = state.u6Adjudication.byQuestionId['q-1']
    expect(entry.status).toBe('dead_letter')
    expect(entry.dead_letter_at).toBeTruthy()
    expect(entry.submit_error).toBe('bridge 503')
    // 死信不计入 pending（不打扰），但可经 selector 召回（可观测、非静默吞没）
    expect(selectPendingCount(state)).toBe(0)
    expect(selectDeadLetterEntries(state).map((e) => e.question_id)).toEqual(['q-1'])
  })

  it('markSubmitDeadLetter 失败关闭：非 pending（decided/ignored）不死信化', () => {
    const store = createStore(rootReducer)
    store.dispatch(u6SignalActions.signalReceived(permSignal('sig-1', 'q-1')))
    store.dispatch(
      u6AdjudicationActions.markDecided({
        question_id: 'q-1',
        decision: { decision: '允许一次', selected_option: '允许一次', comment: null }
      })
    )
    store.dispatch(u6AdjudicationActions.markSubmitDeadLetter({ question_id: 'q-1', error: 'late failure' }))
    expect((store.getState() as TestRootState).u6Adjudication.byQuestionId['q-1'].status).toBe('decided')
  })

  it('rearmDeadLetter：人类显式再武装 dead_letter → pending（清错误留痕）；非死信跳过', () => {
    const store = createStore(rootReducer)
    store.dispatch(u6SignalActions.signalReceived(permSignal('sig-1', 'q-1')))
    store.dispatch(u6SignalActions.signalReceived(permSignal('sig-2', 'q-2')))
    store.dispatch(u6AdjudicationActions.markSubmitDeadLetter({ question_id: 'q-1', error: 'bridge down' }))
    store.dispatch(u6AdjudicationActions.rearmDeadLetter({ question_id: 'q-1' }))
    store.dispatch(u6AdjudicationActions.rearmDeadLetter({ question_id: 'q-2' }))
    const state = store.getState() as TestRootState
    expect(state.u6Adjudication.byQuestionId['q-1'].status).toBe('pending')
    expect(state.u6Adjudication.byQuestionId['q-1'].submit_error).toBeUndefined()
    expect(state.u6Adjudication.byQuestionId['q-2'].status).toBe('pending')
    expect(selectDeadLetterEntries(state)).toEqual([])
  })

  it('markIgnored 接受 dead_letter（人类主动搁置死信）；decided 仍跳过', () => {
    const store = createStore(rootReducer)
    store.dispatch(u6SignalActions.signalReceived(permSignal('sig-1', 'q-1')))
    store.dispatch(u6AdjudicationActions.markSubmitDeadLetter({ question_id: 'q-1', error: 'x' }))
    store.dispatch(u6AdjudicationActions.markIgnored({ question_id: 'q-1' }))
    const state = store.getState() as TestRootState
    expect(state.u6Adjudication.byQuestionId['q-1'].status).toBe('ignored')
    expect(state.u6Adjudication.byQuestionId['q-1'].ignored_at).toBeTruthy()
  })
})

describe('u6Adjudication — E10 出口③：批量清理通道', () => {
  it('ignoreAllPending：全部 pending → ignored（记 ignored_at）；非 pending 不动', () => {
    const store = createStore(rootReducer)
    store.dispatch(u6SignalActions.signalReceived(permSignal('sig-1', 'q-1')))
    store.dispatch(u6SignalActions.signalReceived(govSignal('sig-2', 'q-2')))
    store.dispatch(u6SignalActions.signalReceived(permSignal('sig-3', 'q-3')))
    store.dispatch(
      u6AdjudicationActions.markDecided({
        question_id: 'q-3',
        decision: { decision: '批准', selected_option: '批准', comment: null }
      })
    )
    store.dispatch(u6AdjudicationActions.ignoreAllPending())
    const state = store.getState() as TestRootState
    expect(selectPendingCount(state)).toBe(0)
    expect(state.u6Adjudication.byQuestionId['q-1'].status).toBe('ignored')
    expect(state.u6Adjudication.byQuestionId['q-1'].ignored_at).toBeTruthy()
    expect(state.u6Adjudication.byQuestionId['q-2'].status).toBe('ignored')
    // 已裁决条目不被批量操作翻转
    expect(state.u6Adjudication.byQuestionId['q-3'].status).toBe('decided')
  })
})
