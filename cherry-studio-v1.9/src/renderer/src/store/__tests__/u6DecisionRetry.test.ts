/**
 * E10 出口②：决策回传有界重试 + 耗尽死信 thunk 判据（f13-infra-sweep T9-E.1 批）。
 * 变更文档：.trae/documents/20260927_模块0_E10裁决堆积出口拓宽.md。
 * 缺陷红锚：useU6DecisionSubmit.ts:34 提交失败仅 warn 保持 pending——瞬时失败
 * （桥接重启窗口）与永久失败（端点拒绝）不可区分，后者静默残留（悬挂形态）。
 * 本文件钉 thunk 消费方契约（不变量 (a) 自愈 + (b) 失败关闭）：
 * - 成功路径：transport 成功 → markDecided（单一收口 action，与既有语义同权）；
 * - 自愈：有界重试（MAX 3 次 = 首次 + 2 重试）内成功 → decided，无死信；
 * - 失败关闭：耗尽 → markSubmitDeadLetter（死信可观测、可人工处置，非静默吞没）；
 * - 窗口常量标定（可复算）：桥端往返实测 8–40ms（useU6GovernanceLedgerReconcile
 *   文件头，24 采样）；退避 500/1500ms——总窗 worst ≈ 2.1s < 4s 对账轮询拍，
 *   不与轮询竞争、不显著拖延人类交互。
 */
import { combineReducers, configureStore } from '@reduxjs/toolkit'
import { describe, expect, it, vi } from 'vitest'

import u6AdjudicationReducer, {
  selectPendingCount,
  submitU6DecisionWithRetry,
  u6AdjudicationActions,
  U6_SUBMIT_MAX_ATTEMPTS,
  U6_SUBMIT_RETRY_BACKOFF_MS
} from '@renderer/store/u6Adjudication'
import u6SignalReducer, { u6SignalActions } from '@renderer/store/u6Signal'
import type { U6Signal } from '@shared/agents/types'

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

const instantSleep = () => Promise.resolve()
const DECISION = { decision: '允许一次', selected_option: '允许一次', comment: null }

describe('submitU6DecisionWithRetry —— 有界重试 + 耗尽死信', () => {
  it('窗口常量标定：MAX=3（首次+2 重试），退避 [500, 1500]ms（依据见文件头）', () => {
    expect(U6_SUBMIT_MAX_ATTEMPTS).toBe(3)
    expect(U6_SUBMIT_RETRY_BACKOFF_MS).toEqual([500, 1500])
  })

  it('首次成功：transport 调用 1 次 → markDecided（不重试、不死信）', async () => {
    const store = configureStore({ reducer: rootReducer })
    store.dispatch(u6SignalActions.signalReceived(permSignal('sig-1', 'q-1')))
    const transport = vi.fn().mockResolvedValue({ success: true })

    const ok = await store.dispatch(
      submitU6DecisionWithRetry({ transport, question_id: 'q-1', decision: DECISION, sleep: instantSleep })
    )

    expect(ok).toBe(true)
    expect(transport).toHaveBeenCalledTimes(1)
    const state = store.getState() as TestRootState
    expect(state.u6Adjudication.byQuestionId['q-1'].status).toBe('decided')
    expect(state.u6Adjudication.byQuestionId['q-1'].decision?.decision).toBe('允许一次')
  })

  it('自愈：前 2 次失败、第 3 次成功 → decided，无死信（transport 恰好 3 次）', async () => {
    const store = configureStore({ reducer: rootReducer })
    store.dispatch(u6SignalActions.signalReceived(permSignal('sig-1', 'q-1')))
    const transport = vi
      .fn()
      .mockResolvedValueOnce({ success: false })
      .mockRejectedValueOnce(new Error('bridge 503'))
      .mockResolvedValueOnce({ success: true })

    const ok = await store.dispatch(
      submitU6DecisionWithRetry({ transport, question_id: 'q-1', decision: DECISION, sleep: instantSleep })
    )

    expect(ok).toBe(true)
    expect(transport).toHaveBeenCalledTimes(3)
    const state = store.getState() as TestRootState
    expect(state.u6Adjudication.byQuestionId['q-1'].status).toBe('decided')
    expect(state.u6Adjudication.byQuestionId['q-1'].submit_error).toBeUndefined()
  })

  it('失败关闭：3 次全失败（success=false 与 throw 混合）→ 死信标记（可观测、非静默）', async () => {
    const store = configureStore({ reducer: rootReducer })
    store.dispatch(u6SignalActions.signalReceived(permSignal('sig-1', 'q-1')))
    const transport = vi
      .fn()
      .mockResolvedValueOnce({ success: false })
      .mockResolvedValueOnce({ success: false })
      .mockRejectedValueOnce(new Error('bridge unreachable'))

    const ok = await store.dispatch(
      submitU6DecisionWithRetry({ transport, question_id: 'q-1', decision: DECISION, sleep: instantSleep })
    )

    expect(ok).toBe(false)
    expect(transport).toHaveBeenCalledTimes(U6_SUBMIT_MAX_ATTEMPTS)
    const state = store.getState() as TestRootState
    const entry = state.u6Adjudication.byQuestionId['q-1']
    expect(entry.status).toBe('dead_letter')
    expect(entry.dead_letter_at).toBeTruthy()
    expect(entry.submit_error).toContain('bridge unreachable')
    expect(selectPendingCount(state)).toBe(0)
  })

  it('死信后可人工再武装重提：rearm → 重走 thunk 成功 → decided', async () => {
    const store = configureStore({ reducer: rootReducer })
    store.dispatch(u6SignalActions.signalReceived(permSignal('sig-1', 'q-1')))
    const failing = vi.fn().mockResolvedValue({ success: false })
    await store.dispatch(
      submitU6DecisionWithRetry({ transport: failing, question_id: 'q-1', decision: DECISION, sleep: instantSleep })
    )
    expect((store.getState() as TestRootState).u6Adjudication.byQuestionId['q-1'].status).toBe('dead_letter')

    store.dispatch(u6AdjudicationActions.rearmDeadLetter({ question_id: 'q-1' }))
    const recovering = vi.fn().mockResolvedValue({ success: true })
    const ok = await store.dispatch(
      submitU6DecisionWithRetry({ transport: recovering, question_id: 'q-1', decision: DECISION, sleep: instantSleep })
    )
    expect(ok).toBe(true)
    expect((store.getState() as TestRootState).u6Adjudication.byQuestionId['q-1'].status).toBe('decided')
  })

  it('幂等守卫：条目已被对账核销（decided）时 thunk 不再回传（transport 0 次）', async () => {
    const store = configureStore({ reducer: rootReducer })
    store.dispatch(u6SignalActions.signalReceived(permSignal('sig-1', 'q-1')))
    store.dispatch(u6AdjudicationActions.markDecided({ question_id: 'q-1', decision: DECISION }))
    const transport = vi.fn().mockResolvedValue({ success: true })

    const ok = await store.dispatch(
      submitU6DecisionWithRetry({ transport, question_id: 'q-1', decision: DECISION, sleep: instantSleep })
    )

    expect(ok).toBe(false)
    expect(transport).not.toHaveBeenCalled()
    expect((store.getState() as TestRootState).u6Adjudication.byQuestionId['q-1'].status).toBe('decided')
  })
})
