/**
 * U6 信号接收 store 测试（S4.5 T6）。
 *
 * 覆盖（变更文档 20260901_模块6_U6投递链路.md §2.6/§6.4）：
 * - 按 signal_id 去重（T1 观-3：防 F-F 补投/断线重连重复投递——同 signal_id
 *   二次到达幂等跳过，桶与索引均不重复）；
 * - 按 signal_type 分桶（question_card/awaiting_human/notification/governance_status
 *   四桶，到达顺序保持）；
 * - 契约外防御：未知 signal_type / 缺 signal_id 不具现；
 * - clearAll 清空。
 *
 * 链路测试的 TS 侧断言：PY publish → SSE 帧 u6_signal.v2.published → 主进程
 * buildU6SignalPart（part.signal 形态，见 EurekaAgentService.timing.test.ts
 * describe('buildU6SignalPart')）→ 本 store 接收（payload 形态一致）。
 */
import type { U6Signal, U6SignalType } from '@shared/agents/types'
import u6SignalReducer, { u6SignalActions, type U6SignalState } from '@renderer/store/u6Signal'
import { describe, expect, it } from 'vitest'

const buildSignal = (signalId: string, signalType: U6SignalType, overrides: Partial<U6Signal> = {}): U6Signal => ({
  signal_id: signalId,
  signal_type: signalType,
  level: 'L2',
  session_id: 'ses_t6_ts',
  parent_session_id: null,
  payload: { content: `内容-${signalId}` },
  created_at: '2026-09-01T23:00:00+08:00',
  ...overrides
})

const emptyState = (): U6SignalState => u6SignalReducer(undefined, { type: '@@INIT' })

describe('u6Signal slice — signalReceived', () => {
  it('分桶：四类信号各归其桶并保持到达顺序', () => {
    let state = emptyState()
    state = u6SignalReducer(state, u6SignalActions.signalReceived(buildSignal('sig-1', 'question_card')))
    state = u6SignalReducer(state, u6SignalActions.signalReceived(buildSignal('sig-2', 'awaiting_human')))
    state = u6SignalReducer(state, u6SignalActions.signalReceived(buildSignal('sig-3', 'notification')))
    state = u6SignalReducer(state, u6SignalActions.signalReceived(buildSignal('sig-4', 'governance_status')))

    expect(state.questionCards).toEqual(['sig-1'])
    expect(state.awaitingHuman).toEqual(['sig-2'])
    expect(state.notifications).toEqual(['sig-3'])
    expect(state.governanceStatus).toEqual(['sig-4'])
    expect(Object.keys(state.bySignalId)).toHaveLength(4)
    expect(state.bySignalId['sig-1'].signal_type).toBe('question_card')
  })

  it('去重：同 signal_id 二次到达（补投/重连重放）幂等跳过', () => {
    let state = emptyState()
    const signal = buildSignal('sig-dup', 'question_card')
    state = u6SignalReducer(state, u6SignalActions.signalReceived(signal))
    // 模拟补投：同 signal_id 再到达（载荷同形）
    state = u6SignalReducer(state, u6SignalActions.signalReceived(signal))
    // 模拟重连重放：同 signal_id 但载荷字段有差异（仍以首次到达为准）
    state = u6SignalReducer(
      state,
      u6SignalActions.signalReceived(buildSignal('sig-dup', 'question_card', { level: 'L3' }))
    )

    expect(state.questionCards).toEqual(['sig-dup'])
    expect(state.bySignalId['sig-dup'].level).toBe('L2')
  })

  it('契约外防御：未知 signal_type / 缺 signal_id 不具现', () => {
    let state = emptyState()
    state = u6SignalReducer(
      state,
      u6SignalActions.signalReceived(buildSignal('sig-x', 'toast' as U6SignalType))
    )
    state = u6SignalReducer(
      state,
      u6SignalActions.signalReceived(buildSignal('', 'notification'))
    )
    state = u6SignalReducer(state, u6SignalActions.signalReceived(undefined as unknown as U6Signal))

    expect(Object.keys(state.bySignalId)).toHaveLength(0)
    expect(state.notifications).toEqual([])
  })

  it('clearAll 清空全部桶与索引', () => {
    let state = emptyState()
    state = u6SignalReducer(state, u6SignalActions.signalReceived(buildSignal('sig-1', 'question_card')))
    state = u6SignalReducer(state, u6SignalActions.clearAll())

    expect(state.bySignalId).toEqual({})
    expect(state.questionCards).toEqual([])
  })
})
