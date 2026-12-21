/**
 * D6 附加指令「裁决忽略态」slice 测试（f13 T7.5 裁决 D6，波普尔之剑 coding 域）。
 *
 * 变更文档：.trae/documents/20260924_模块8_awaiting重建与裁决忽略态.md。
 *
 * 裁决原文（人类，2026-09-24）：「裁决这种东西，要存在忽略这种状态。不能只存在
 * 已决策和未决策」。
 *
 * 本文件钉「已忽略第三态」消费方契约：
 * - markIgnored：pending → ignored（记 ignored_at）；
 * - badge 口径：已忽略不计入待裁决计数（selectPendingEntries/Count 只含 pending）；
 * - 找回口径：selectIgnoredEntries 返回 ignored 条目（裁决中心折叠桶数据源）；
 * - 幂等保护：decided / expired / ignored 条目不可再忽略（意志行为不可覆盖裁决事实）；
 * - 账本边界：ledgerReconciled 不作用于 ignored 条目（忽略是呈现层状态，不是治理
 *   裁决——人类已声明不再跟踪，账本终态不回写 decided）；
 * - 防膨胀：ignored 属非 pending 最旧可淘汰（MAX_ENTRIES 既有语义自动覆盖）。
 */
import type { U6Signal } from '@shared/agents/types'
import { combineReducers, createStore } from '@reduxjs/toolkit'
import { describe, expect, it } from 'vitest'

import u6AdjudicationReducer, {
  selectIgnoredEntries,
  selectPendingCount,
  selectPendingEntries,
  u6AdjudicationActions
} from '@renderer/store/u6Adjudication'
import u6SignalReducer, { u6SignalActions } from '@renderer/store/u6Signal'

const buildQuestionSignal = (signalId: string, questionId: string, submissionId: string): U6Signal => ({
  signal_id: signalId,
  signal_type: 'question_card',
  level: 'L3',
  session_id: 'ses_core_1',
  parent_session_id: null,
  created_at: '2026-09-24T20:00:00+08:00',
  payload: {
    source: 'governance_submission',
    question: {
      question_id: questionId,
      session_id: 'ses_core_1',
      submission_id: submissionId,
      context_summary: `请示 ${questionId}`,
      deadline_if_any: null,
      options: [
        { label: '批准', impact: '执行', risk: '低' },
        { label: '拒绝', impact: '维持现状', risk: '无' }
      ]
    }
  }
})

const rootReducer = combineReducers({ u6Signal: u6SignalReducer, u6Adjudication: u6AdjudicationReducer })
type TestRootState = ReturnType<typeof rootReducer>

const buildStore = () => createStore(rootReducer)

describe('u6Adjudication — D6 已忽略第三态（markIgnored）', () => {
  it('pending → ignored：markIgnored 置状态 + 记 ignored_at', () => {
    const store = buildStore()
    store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-1', 'q-1', 'sub_1')))
    store.dispatch(u6AdjudicationActions.markIgnored({ question_id: 'q-1' }))
    const entry = (store.getState() as TestRootState).u6Adjudication.byQuestionId['q-1']
    expect(entry.status).toBe('ignored')
    expect(typeof entry.ignored_at).toBe('string')
    expect(entry.decision).toBeUndefined()
  })

  it('badge 口径：已忽略不计入待裁决计数（3 pending → 忽略 1 → 计数 2）', () => {
    const store = buildStore()
    store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-1', 'q-1', 'sub_1')))
    store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-2', 'q-2', 'sub_2')))
    store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-3', 'q-3', 'sub_3')))
    expect(selectPendingCount(store.getState() as TestRootState)).toBe(3)

    store.dispatch(u6AdjudicationActions.markIgnored({ question_id: 'q-1' }))
    expect(selectPendingCount(store.getState() as TestRootState)).toBe(2)
    expect(selectPendingEntries(store.getState() as TestRootState).map((e) => e.question_id)).toEqual(['q-2', 'q-3'])
  })

  it('找回口径：selectIgnoredEntries 返回 ignored 条目（折叠桶数据源）', () => {
    const store = buildStore()
    store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-1', 'q-1', 'sub_1')))
    store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-2', 'q-2', 'sub_2')))
    store.dispatch(u6AdjudicationActions.markIgnored({ question_id: 'q-1' }))

    const ignored = selectIgnoredEntries(store.getState() as TestRootState)
    expect(ignored.map((e) => e.question_id)).toEqual(['q-1'])
    expect(ignored[0].context_summary).toContain('q-1')
  })

  it('幂等保护：decided / expired / ignored 条目 markIgnored 不变（意志行为不覆盖裁决事实）', () => {
    const store = buildStore()
    store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-1', 'q-1', 'sub_1')))
    store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-2', 'q-2', 'sub_2')))
    store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-3', 'q-3', 'sub_3')))

    store.dispatch(
      u6AdjudicationActions.markDecided({
        question_id: 'q-1',
        decision: { decision: 'approve', selected_option: '批准', comment: null }
      })
    )
    store.dispatch(u6AdjudicationActions.markExpired({ question_id: 'q-2' }))
    store.dispatch(u6AdjudicationActions.markIgnored({ question_id: 'q-3' }))
    const decidedAt = (store.getState() as TestRootState).u6Adjudication.byQuestionId['q-3'].ignored_at

    store.dispatch(u6AdjudicationActions.markIgnored({ question_id: 'q-1' }))
    store.dispatch(u6AdjudicationActions.markIgnored({ question_id: 'q-2' }))
    store.dispatch(u6AdjudicationActions.markIgnored({ question_id: 'q-3' }))

    const state = (store.getState() as TestRootState).u6Adjudication
    expect(state.byQuestionId['q-1'].status).toBe('decided')
    expect(state.byQuestionId['q-2'].status).toBe('expired')
    expect(state.byQuestionId['q-3'].status).toBe('ignored')
    expect(state.byQuestionId['q-3'].ignored_at).toBe(decidedAt)
  })

  it('账本边界：ledgerReconciled 不作用于 ignored 条目（忽略是呈现层状态，非治理裁决）', () => {
    const store = buildStore()
    store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-1', 'q-1', 'sub_1')))
    store.dispatch(u6AdjudicationActions.markIgnored({ question_id: 'q-1' }))

    // 外部 reply 后账本终态投影到达——ignored 条目不回写 decided
    store.dispatch(
      u6AdjudicationActions.ledgerReconciled({ submissions: [{ submission_id: 'sub_1', status: 'rejected' }] })
    )
    const entry = (store.getState() as TestRootState).u6Adjudication.byQuestionId['q-1']
    expect(entry.status).toBe('ignored')
    expect(entry.decision).toBeUndefined()
  })

  it('防膨胀：MAX_ENTRIES 淘汰最旧非 pending 条目——ignored 可被淘汰（pending 永不淘汰）', () => {
    const store = buildStore()
    // 128 条（恰上限）：q-1 置 ignored（最旧非 pending）；再补一条触发既有淘汰
    // （MAX_ENTRIES 逻辑锚在 signalReceived——变更档 §2 修复②「既有逻辑自动覆盖」：
    //  ignored 以 status!=='pending' 身份被既有淘汰循环选中，无需新淘汰触发点）
    for (let i = 1; i <= 128; i += 1) {
      store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal(`sig-${i}`, `q-${i}`, `sub_${i}`)))
    }
    store.dispatch(u6AdjudicationActions.markIgnored({ question_id: 'q-1' }))
    store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-129', 'q-129', 'sub_129')))

    const state = (store.getState() as TestRootState).u6Adjudication
    expect(state.order).toHaveLength(128)
    expect(state.byQuestionId['q-1']).toBeUndefined()
    expect(state.byQuestionId['q-2'].status).toBe('pending')
  })
})
