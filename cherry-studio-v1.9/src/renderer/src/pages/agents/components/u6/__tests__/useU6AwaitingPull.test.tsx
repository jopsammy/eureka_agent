/**
 * DK-2 渲染层双源修复 hook 测试（2026-09-26，变更档 20260926_模块0_OB9信号呈现链未随D1归零.md）。
 *
 * 钉「启动/激活时对账拉取 + 主进程推送」双源契约（同型同源先例 =
 * useU6AwaitingRecovery / useU6GovernanceLedgerReconcile 测试族）：
 * - 启动/激活拉取：挂载 + activeSessionId 变化 → IPC 拉主进程持久化真相 →
 *   逐条 dispatch signalReceived（与事件到达同路径入 u6Signal/u6Adjudication 双 store）；
 * - 主进程推送（零触点事件源延伸）：onU6AwaitingPublished 订阅 → 到达即 dispatch；
 * - D6 语义保持（风险约束）：decided/ignored 终态不复活——键级防重由
 *   signalReceived → u6Adjudication extraReducer 承载（byQuestionId 已存在即跳过）；
 * - 失败关闭：IPC 异常 → 不 dispatch 不崩（下轮激活/挂载自然重试）。
 */
import { act, render } from '@testing-library/react'
import { combineReducers, configureStore } from '@reduxjs/toolkit'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { U6Signal } from '@shared/agents/types'
import u6AdjudicationReducer, { u6AdjudicationActions } from '@renderer/store/u6Adjudication'
import u6SignalReducer, { u6SignalActions } from '@renderer/store/u6Signal'

const mocks = vi.hoisted(() => ({
  store: null as unknown as ReturnType<typeof buildStoreRef>,
  dispatch: vi.fn(),
  getU6AwaitingSignals: vi.fn(),
  pushListener: null as ((signal: U6Signal) => void) | null
}))

function buildStoreRef() {
  return configureStore({
    reducer: combineReducers({ u6Signal: u6SignalReducer, u6Adjudication: u6AdjudicationReducer })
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

import { useU6AwaitingPull } from '../useU6AwaitingPull'

/** governance 型 question_card 信号（主进程持久化真相行的 payload 形态 = 完整 U6Signal）。 */
const govSignal = (signalId: string, questionId: string, submissionId: string, sessionId = 'ses_ob9'): U6Signal =>
  ({
    signal_id: signalId,
    signal_type: 'question_card',
    level: 'L3',
    session_id: sessionId,
    parent_session_id: null,
    created_at: '2026-09-26T03:00:00+08:00',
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

const Probe = ({ sessionId }: { sessionId?: string | null }) => {
  useU6AwaitingPull(sessionId)
  return null
}

type AdjState = {
  u6Adjudication: {
    byQuestionId: Record<string, { status: string }>
    order: string[]
  }
  u6Signal: { bySignalId: Record<string, U6Signal>; questionCards: string[] }
}

describe('useU6AwaitingPull — 启动/激活对账拉取 + 主进程推送双源', () => {
  beforeEach(() => {
    mocks.store = buildStoreRef()
    mocks.dispatch.mockReset()
    mocks.dispatch.mockImplementation((action: unknown) => mocks.store.dispatch(action as never))
    mocks.getU6AwaitingSignals.mockReset()
    mocks.pushListener = null
    Object.defineProperty(window, 'api', {
      value: {
        ...((window as { api?: object }).api ?? {}),
        agentSessionStream: {
          getU6AwaitingSignals: mocks.getU6AwaitingSignals,
          onU6AwaitingPublished: (cb: (signal: U6Signal) => void) => {
            mocks.pushListener = cb
            return () => {
              mocks.pushListener = null
            }
          }
        }
      },
      configurable: true,
      writable: true
    })
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('启动拉取：挂载即拉持久化真相 → question_card 入双 store（中心 pending + 信号详情可召回）', async () => {
    mocks.getU6AwaitingSignals.mockResolvedValue([govSignal('sig-9', 'q-9', 'sub_9')])

    render(<Probe sessionId="sess_ui_1" />)
    await act(async () => {
      await Promise.resolve()
    })

    expect(mocks.getU6AwaitingSignals).toHaveBeenCalledTimes(1)
    const state = mocks.store.getState() as AdjState
    expect(state.u6Adjudication.byQuestionId['q-9']?.status).toBe('pending')
    expect(state.u6Signal.bySignalId['sig-9']).toBeTruthy()
    expect(state.u6Signal.questionCards).toContain('sig-9')
  })

  it('D6 语义保持①：decided 终态不复活（对账拉取到同 question_id 信号 → 维持 decided）', async () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(govSignal('sig-1', 'q-1', 'sub_1')))
    mocks.store.dispatch(
      u6AdjudicationActions.markDecided({
        question_id: 'q-1',
        decision: { decision: 'allow', selected_option: '批准', comment: null }
      })
    )
    mocks.getU6AwaitingSignals.mockResolvedValue([govSignal('sig-1', 'q-1', 'sub_1')])

    render(<Probe sessionId="sess_ui_1" />)
    await act(async () => {
      await Promise.resolve()
    })

    const state = mocks.store.getState() as AdjState
    expect(state.u6Adjudication.byQuestionId['q-1']?.status).toBe('decided')
  })

  it('D6 语义保持②：ignored 终态不复活（已忽略条目不因对账拉取回到 pending）', async () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(govSignal('sig-2', 'q-2', 'sub_2')))
    mocks.store.dispatch(u6AdjudicationActions.markIgnored({ question_id: 'q-2' }))
    mocks.getU6AwaitingSignals.mockResolvedValue([govSignal('sig-2', 'q-2', 'sub_2')])

    render(<Probe sessionId="sess_ui_1" />)
    await act(async () => {
      await Promise.resolve()
    })

    const state = mocks.store.getState() as AdjState
    expect(state.u6Adjudication.byQuestionId['q-2']?.status).toBe('ignored')
  })

  it('激活时重拉：activeSessionId 变化 → 再次拉取（换会话对账）', async () => {
    mocks.getU6AwaitingSignals.mockResolvedValue([])

    const { rerender } = render(<Probe sessionId="sess_ui_1" />)
    await act(async () => {
      await Promise.resolve()
    })
    expect(mocks.getU6AwaitingSignals).toHaveBeenCalledTimes(1)

    rerender(<Probe sessionId="sess_ui_2" />)
    await act(async () => {
      await Promise.resolve()
    })
    expect(mocks.getU6AwaitingSignals).toHaveBeenCalledTimes(2)
  })

  it('主进程推送（零触点事件源）：onU6AwaitingPublished 到达即入双 store', async () => {
    mocks.getU6AwaitingSignals.mockResolvedValue([])

    render(<Probe sessionId="sess_ui_1" />)
    await act(async () => {
      await Promise.resolve()
    })
    expect(mocks.pushListener).not.toBeNull()

    act(() => {
      mocks.pushListener!(govSignal('sig-7', 'q-7', 'sub_7'))
    })

    const state = mocks.store.getState() as AdjState
    expect(state.u6Adjudication.byQuestionId['q-7']?.status).toBe('pending')
    expect(state.u6Signal.bySignalId['sig-7']).toBeTruthy()
  })

  it('失败关闭：IPC 异常 → 不 dispatch 不崩（存量 store 不动）', async () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(govSignal('sig-1', 'q-1', 'sub_1')))
    const before = (mocks.store.getState() as AdjState).u6Adjudication.order.length
    mocks.getU6AwaitingSignals.mockRejectedValue(new Error('ipc down'))

    render(<Probe sessionId="sess_ui_1" />)
    await act(async () => {
      await Promise.resolve()
    })

    const state = mocks.store.getState() as AdjState
    expect(state.u6Adjudication.order.length).toBe(before)
  })
})
