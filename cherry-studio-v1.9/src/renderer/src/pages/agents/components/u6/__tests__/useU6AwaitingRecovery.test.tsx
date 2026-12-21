/**
 * D-B5-2 awaiting 状态条账本反查重建 hook 测试（f13 T7.5 裁决 D6，波普尔之剑 coding 域）。
 *
 * 变更文档：.trae/documents/20260924_模块8_awaiting重建与裁决忽略态.md。
 *
 * 钉「恢复轮询触发链」契约（reducer 语义见 u6Signal.recovery.test.ts；同型同源
 * 先例 = useU6GovernanceLedgerReconcile.test.tsx——D-B4-B 外部裁决对账）：
 * - reload 后态（中心 pending 恢复 + awaitingHuman 桶空）→ 首拍立即拉账本 +
 *   dispatch awaitingRecovered（与真 reducer 联测：桶重建）；
 * - OB-9 会话口径：仅重建 channel_session_id === 当前 UI 会话的条目（无戳旧条目
 *   跳过——不猜键）；sessionId 空 → 零轮询；
 * - 失败关闭：fetch 异常 / ok!=true → 不 dispatch，下轮重试；
 * - 悬挂自愈：桶内合成前缀信号在场（即使中心 pending 已收口）→ 轮询不停 →
 *   账本离开挂起态即移除 → 收敛停摆。
 */
import { act, render } from '@testing-library/react'
import { combineReducers, configureStore } from '@reduxjs/toolkit'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { U6Signal } from '@shared/agents/types'
import runtimeReducer, { setBridgeBaseURLAction } from '@renderer/store/runtime'
import u6AdjudicationReducer from '@renderer/store/u6Adjudication'
import u6SignalReducer, { AWAITING_RECOVERED_SIGNAL_PREFIX, u6SignalActions } from '@renderer/store/u6Signal'

const mocks = vi.hoisted(() => ({
  fetch: vi.fn(),
  store: null as unknown as ReturnType<typeof buildStoreRef>,
  dispatch: vi.fn()
}))

function buildStoreRef() {
  return configureStore({
    // F14d/SB8·F-1（D3）：hook 桥实际 base URL 源 = runtime store（经主进程 IPC 回填）——
    // 测试纳入 runtime reducer 并按实际口回填（机械适配，非放宽：URL 断言不变）。
    reducer: combineReducers({ u6Signal: u6SignalReducer, u6Adjudication: u6AdjudicationReducer, runtime: runtimeReducer })
  })
}

vi.mock('@renderer/store', async () => {
  const { useSyncExternalStore } = await import('react')
  return {
    useAppDispatch: () => mocks.dispatch,
    useAppSelector: (selector: (state: never) => unknown) =>
      selector(
        useSyncExternalStore(
          (onStoreChange: () => void) => mocks.store.subscribe(onStoreChange),
          () => mocks.store.getState()
        ) as never
      ),
    useAppStore: () => mocks.store,
    persistor: {},
    handleSaveData: vi.fn(),
    default: {}
  }
})

vi.mock('@logger', () => ({
  loggerService: {
    withContext: () => ({
      info: vi.fn(),
      warn: vi.fn(),
      error: vi.fn(),
      silly: vi.fn(),
      debug: vi.fn()
    })
  }
}))

import { useU6AwaitingRecovery } from '../useU6AwaitingRecovery'

/**
 * reload 前到达的 question_card 信号（governance 型，带 channel_session_id——
 * AgentSessionMessages 拦截点并入的 cherry 会话戳；reload 后经 persist 恢复为
 * 中心 pending 条目，entry 固化三键：submission_id/signal_session_id/channel_session_id）。
 */
const govSignal = (
  signalId: string,
  questionId: string,
  submissionId: string,
  sessionId = 'ses_core_1',
  channelSessionId = 'sess_ui_1'
): U6Signal =>
  ({
    signal_id: signalId,
    signal_type: 'question_card',
    level: 'L3',
    session_id: sessionId,
    parent_session_id: null,
    created_at: '2026-09-24T20:00:00+08:00',
    channel_session_id: channelSessionId,
    payload: {
      source: 'governance_submission',
      question: {
        question_id: questionId,
        session_id: sessionId,
        submission_id: submissionId,
        context_summary: `请示 ${questionId}`,
        deadline_if_any: null,
        options: [
          { label: '批准', impact: '执行', risk: '低' },
          { label: '拒绝', impact: '维持现状', risk: '无' }
        ]
      }
    }
  }) as U6Signal

/** 桥接成功信封（_send_success：{data:{ok,submissions}}）。 */
const bridgeOk = (submissions: unknown[]) => ({
  ok: true,
  json: async () => ({ data: { ok: true, submissions } })
})

const Probe = ({ sessionId }: { sessionId?: string | null }) => {
  useU6AwaitingRecovery(sessionId)
  return null
}

describe('useU6AwaitingRecovery — awaitingHuman 桶账本反查重建轮询', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    mocks.store = buildStoreRef()
    // F14d/SB8·F-1（D3）：回填桥实际 base URL（hook 据此寻址）
    mocks.store.dispatch(setBridgeBaseURLAction('http://127.0.0.1:8770'))
    mocks.dispatch.mockImplementation((action: unknown) => mocks.store.dispatch(action as never))
    mocks.fetch.mockReset()
    vi.stubGlobal('fetch', mocks.fetch)
  })

  afterEach(() => {
    vi.useRealTimers()
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
  })

  it('reload 后重建：中心 pending 恢复 + 桶空 → 首拍拉账本 → awaitingRecovered 入桶（联测）', async () => {
    // reload 前信号到达（中心入列固化键）→ reload（u6Signal 桶瞬态清空，中心 persist 恢复）
    mocks.store.dispatch(u6SignalActions.signalReceived(govSignal('sig-1', 'q-1', 'sub_1')))
    mocks.store.dispatch(u6SignalActions.clearAll())
    expect((mocks.store.getState() as { u6Signal: { awaitingHuman: string[] } }).u6Signal.awaitingHuman).toHaveLength(0)

    mocks.fetch.mockResolvedValue(bridgeOk([{ submission_id: 'sub_1', status: 'awaiting_human' }]))

    render(<Probe sessionId="sess_ui_1" />)
    await act(async () => {
      await vi.advanceTimersByTimeAsync(0)
    })

    expect(mocks.fetch).toHaveBeenCalledTimes(1)
    expect(mocks.fetch.mock.calls[0][0]).toContain('/api/governance/session/ses_core_1/submissions')
    const state = mocks.store.getState() as { u6Signal: { awaitingHuman: string[] } }
    expect(state.u6Signal.awaitingHuman).toEqual([`${AWAITING_RECOVERED_SIGNAL_PREFIX}sub_1`])
  })

  it('OB-9 会话口径：channel 不匹配或无 channel 戳 → 零轮询（重建仅对 UI active 会话）', async () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(govSignal('sig-1', 'q-1', 'sub_1', 'ses_core_1', 'sess_ui_1')))
    mocks.store.dispatch(u6SignalActions.signalReceived(govSignal('sig-2', 'q-2', 'sub_2', 'ses_core_1', 'sess_other')))
    // 无 channel 戳旧条目（channel_session_id undefined）
    mocks.store.dispatch(u6SignalActions.signalReceived(govSignal('sig-3', 'q-3', 'sub_3', 'ses_core_1', undefined)))
    mocks.store.dispatch(u6SignalActions.clearAll())

    render(<Probe sessionId="sess_ui_2" />)
    await act(async () => {
      await vi.advanceTimersByTimeAsync(8_000)
    })
    expect(mocks.fetch).not.toHaveBeenCalled()
  })

  it('有界性：sessionId 为空（null/undefined）→ 零轮询', async () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(govSignal('sig-1', 'q-1', 'sub_1')))
    mocks.store.dispatch(u6SignalActions.clearAll())

    const { unmount } = render(<Probe sessionId={null} />)
    await act(async () => {
      await vi.advanceTimersByTimeAsync(8_000)
    })
    expect(mocks.fetch).not.toHaveBeenCalled()
    unmount()

    render(<Probe />)
    await act(async () => {
      await vi.advanceTimersByTimeAsync(8_000)
    })
    expect(mocks.fetch).not.toHaveBeenCalled()
  })

  it('失败关闭：fetch 异常 → 不入桶（账本不可达不伪造挂起），下轮恢复重建', async () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(govSignal('sig-1', 'q-1', 'sub_1')))
    mocks.store.dispatch(u6SignalActions.clearAll())
    mocks.fetch.mockRejectedValueOnce(new Error('bridge down'))
    mocks.fetch.mockResolvedValueOnce(bridgeOk([{ submission_id: 'sub_1', status: 'awaiting_human' }]))

    render(<Probe sessionId="sess_ui_1" />)
    await act(async () => {
      await vi.advanceTimersByTimeAsync(0)
    })
    expect((mocks.store.getState() as { u6Signal: { awaitingHuman: string[] } }).u6Signal.awaitingHuman).toHaveLength(0)

    await act(async () => {
      await vi.advanceTimersByTimeAsync(4_000)
    })
    expect((mocks.store.getState() as { u6Signal: { awaitingHuman: string[] } }).u6Signal.awaitingHuman).toEqual([
      `${AWAITING_RECOVERED_SIGNAL_PREFIX}sub_1`
    ])
  })

  it('悬挂自愈：桶内合成信号在场（中心 pending 已收口）→ 轮询不停 → 账本终态移除 → 收敛停摆', async () => {
    // 重建已发生（模拟前一世界线），随后外部 reply 裁决：中心收口 + 账本终态
    mocks.store.dispatch(u6SignalActions.signalReceived(govSignal('sig-1', 'q-1', 'sub_1')))
    mocks.store.dispatch(
      u6SignalActions.awaitingRecovered({ sessionId: 'ses_core_1', submissions: [{ submission_id: 'sub_1', status: 'awaiting_human' }] })
    )
    mocks.store.dispatch(
      (await import('@renderer/store/u6Adjudication')).u6AdjudicationActions.ledgerReconciled({
        submissions: [{ submission_id: 'sub_1', status: 'rejected' }]
      })
    )
    const afterClose = mocks.store.getState() as { u6Signal: { awaitingHuman: string[] } }
    expect(afterClose.u6Signal.awaitingHuman).toHaveLength(1)

    mocks.fetch.mockResolvedValue(bridgeOk([{ submission_id: 'sub_1', status: 'rejected' }]))
    render(<Probe sessionId="sess_ui_1" />)
    await act(async () => {
      await vi.advanceTimersByTimeAsync(0)
    })
    // 悬挂合成信号已被账本终态移除
    expect((mocks.store.getState() as { u6Signal: { awaitingHuman: string[] } }).u6Signal.awaitingHuman).toHaveLength(0)

    // 收敛停摆：桶空 + 中心无 pending → 不再轮询
    const calls = mocks.fetch.mock.calls.length
    await act(async () => {
      await vi.advanceTimersByTimeAsync(9_000)
    })
    expect(mocks.fetch.mock.calls.length).toBe(calls)
  })

  it('多会话去重：distinct 核会话 id 各拉一次', async () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(govSignal('sig-1', 'q-1', 'sub_a', 'ses_A', 'sess_ui_1')))
    mocks.store.dispatch(u6SignalActions.signalReceived(govSignal('sig-2', 'q-2', 'sub_b', 'ses_A', 'sess_ui_1')))
    mocks.store.dispatch(u6SignalActions.signalReceived(govSignal('sig-3', 'q-3', 'sub_c', 'ses_B', 'sess_ui_1')))
    mocks.store.dispatch(u6SignalActions.clearAll())
    mocks.fetch.mockResolvedValue(bridgeOk([]))

    render(<Probe sessionId="sess_ui_1" />)
    await act(async () => {
      await vi.advanceTimersByTimeAsync(0)
    })
    const urls = mocks.fetch.mock.calls.map((c: unknown[]) => String(c[0]))
    expect(urls).toEqual([
      'http://127.0.0.1:8770/api/governance/session/ses_A/submissions',
      'http://127.0.0.1:8770/api/governance/session/ses_B/submissions'
    ])
  })
})
