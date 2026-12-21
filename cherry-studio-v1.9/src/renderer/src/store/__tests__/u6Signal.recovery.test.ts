/**
 * D-B5-2 awaitingHuman 桶账本反查重建 slice 测试（f13 T7.5 裁决 D6，波普尔之剑 coding 域）。
 *
 * 变更文档：.trae/documents/20260924_模块8_awaiting重建与裁决忽略态.md。
 *
 * 缺陷红锚（evidence/B5/case37_d_b5_4b_reload_recover/{r1_rescue,r2}.json）：reload 后
 * awaitingHuman 桶清空（u6Signal persist blacklist）而账本恒 awaiting_human、中心 pending
 * 经 persist 恢复——状态条不重建（分叉：账本有挂起事实，UI 无等待呈现）。
 *
 * 本文件钉「重建/消散」消费方契约（不变量 c 对账收口）：
 * - 账本 status='awaiting_human'（question_asked 事件在 SubmissionStore 内映射态，
 *   submission_store.py L23）→ 合成信号入桶（前缀幂等键 + P2a 同型 payload，
 *   foldAwaitingEntries 可折叠）；
 * - status 离开挂起态（终态集 / 执行链中间态）→ 仅移除合成前缀信号（真实信号消散
 *   归 P2a clear，不扩 scope）；
 * - 幂等：同投影二次 dispatch 不重复入桶；
 * - 失败关闭：缺 submission_id / status 非法 → 跳过（账本空 ≠ 无挂起）。
 */
import type { U6Signal } from '@shared/agents/types'
import { combineReducers, createStore } from '@reduxjs/toolkit'
import { describe, expect, it } from 'vitest'

import u6AdjudicationReducer from '@renderer/store/u6Adjudication'
import u6SignalReducer, {
  AWAITING_RECOVERED_SIGNAL_PREFIX,
  u6SignalActions
} from '@renderer/store/u6Signal'

/** 账本投影项（list_submissions_by_session 返回项消费方视角）。 */
const ledgerItem = (submissionId: string, status: string) => ({ submission_id: submissionId, status })

const rootReducer = combineReducers({ u6Signal: u6SignalReducer, u6Adjudication: u6AdjudicationReducer })
type TestRootState = ReturnType<typeof rootReducer>

const buildStore = () => createStore(rootReducer)

/** 真实 P2a awaiting_human 信号（对照面：消散归 clear 信号，不受重建移除影响）。 */
const realAwaitingSignal = (signalId: string, submissionId: string): U6Signal => ({
  signal_id: signalId,
  signal_type: 'awaiting_human',
  level: 'L2',
  session_id: 'ses_core_1',
  parent_session_id: null,
  created_at: '2026-09-24T20:00:00+08:00',
  payload: { state: 'enter', submission_id: submissionId, reason: '等待人类裁决' }
})

describe('u6Signal.awaitingRecovered — D-B5-2 账本反查重建（reducer）', () => {
  it('重建：账本 awaiting_human 投影 → 合成信号入 awaitingHuman 桶（P2a 同型，可折叠出状态条条目）', () => {
    const store = buildStore()
    store.dispatch(
      u6SignalActions.awaitingRecovered({
        sessionId: 'ses_core_1',
        submissions: [ledgerItem('sub_1', 'awaiting_human'), ledgerItem('sub_2', 'rejected')]
      })
    )
    const state = store.getState() as TestRootState
    // 仅挂起态入桶；终态不入
    expect(state.u6Signal.awaitingHuman).toEqual([`${AWAITING_RECOVERED_SIGNAL_PREFIX}sub_1`])
    const recovered = state.u6Signal.bySignalId[`${AWAITING_RECOVERED_SIGNAL_PREFIX}sub_1`]
    expect(recovered).toMatchObject({
      signal_type: 'awaiting_human',
      level: 'L2',
      session_id: 'ses_core_1',
      payload: { state: 'enter', submission_id: 'sub_1' }
    })
  })

  it('重建后与 foldAwaitingEntries 联通：折叠结果含账本反查条目（状态条数据源闭合）', async () => {
    const store = buildStore()
    store.dispatch(
      u6SignalActions.awaitingRecovered({
        sessionId: 'ses_core_1',
        submissions: [ledgerItem('sub_1', 'awaiting_human')]
      })
    )
    const state = store.getState() as TestRootState
    const { foldAwaitingEntries } = await import(
      '@renderer/pages/agents/components/u6/U6SignalPresenter'
    )
    const entries = foldAwaitingEntries(state.u6Signal.awaitingHuman, state.u6Signal.bySignalId)
    expect(entries).toEqual([
      { submissionId: 'sub_1', sessionId: 'ses_core_1', reason: expect.any(String) }
    ])
  })

  it('幂等：同投影二次 dispatch → 桶内仍恰 1 条（signal_id 前缀键去重）', () => {
    const store = buildStore()
    const payload = { sessionId: 'ses_core_1', submissions: [ledgerItem('sub_1', 'awaiting_human')] }
    store.dispatch(u6SignalActions.awaitingRecovered(payload))
    store.dispatch(u6SignalActions.awaitingRecovered(payload))
    const state = store.getState() as TestRootState
    expect(state.u6Signal.awaitingHuman).toHaveLength(1)
  })

  it('消散：status 离开挂起态（rejected / dispatching）→ 合成信号脱离桶', () => {
    const store = buildStore()
    store.dispatch(
      u6SignalActions.awaitingRecovered({ sessionId: 'ses_core_1', submissions: [ledgerItem('sub_1', 'awaiting_human')] })
    )
    store.dispatch(
      u6SignalActions.awaitingRecovered({ sessionId: 'ses_core_1', submissions: [ledgerItem('sub_1', 'rejected')] })
    )
    let state = store.getState() as TestRootState
    expect(state.u6Signal.awaitingHuman).toHaveLength(0)

    // 执行链中间态（人类已批）同样离开「等待人类」语义 → 移除
    store.dispatch(
      u6SignalActions.awaitingRecovered({ sessionId: 'ses_core_1', submissions: [ledgerItem('sub_1', 'awaiting_human')] })
    )
    store.dispatch(
      u6SignalActions.awaitingRecovered({ sessionId: 'ses_core_1', submissions: [ledgerItem('sub_1', 'dispatching')] })
    )
    state = store.getState() as TestRootState
    expect(state.u6Signal.awaitingHuman).toHaveLength(0)
  })

  it('边界：移除只作用于合成前缀信号——真实 P2a 信号不受账本投影驱动的影响（消散归 clear）', () => {
    const store = buildStore()
    store.dispatch(u6SignalActions.signalReceived(realAwaitingSignal('sig-real-1', 'sub_1')))
    store.dispatch(
      u6SignalActions.awaitingRecovered({ sessionId: 'ses_core_1', submissions: [ledgerItem('sub_1', 'rejected')] })
    )
    const state = store.getState() as TestRootState
    expect(state.u6Signal.awaitingHuman).toEqual(['sig-real-1'])
    expect(state.u6Signal.bySignalId['sig-real-1']).toBeDefined()
  })

  it('失败关闭：缺 submission_id / status 非法的投影项跳过（账本空 ≠ 无挂起，不动桶）', () => {
    const store = buildStore()
    store.dispatch(
      u6SignalActions.awaitingRecovered({
        sessionId: 'ses_core_1',
        submissions: [
          { submission_id: '', status: 'awaiting_human' },
          { status: 'awaiting_human' },
          { submission_id: 'sub_x' },
          // null 项防御（reducer 以 !item 守卫）——payload 类型声明为投影项数组，
          // 故此处显式断言为非法项形态（TS 层诚实表达「非法载荷」语义）
          null as unknown as { submission_id?: unknown; status?: unknown }
        ]
      })
    )
    const state = store.getState() as TestRootState
    expect(state.u6Signal.awaitingHuman).toHaveLength(0)
  })
})
