/**
 * E10 出口①：useU6AwaitingPull 对账核销集成判据（f13-infra-sweep T9-E.1 批）。
 *
 * 变更文档：.trae/documents/20260927_模块0_E10裁决堆积出口拓宽.md。
 *
 * 缺陷红锚：DK-2 对账拉取只消费「未核销重投」方向——主进程已核销的行从
 * listUnresolved 消失后，渲染层 pending 条目无任何消散路径（permission_ask 型
 * 永久 pending 的叠加机制之一，ledger/33 §二 E10 行）。
 *
 * 本文件钉 hook 级对账收口契约（不变量 (c)，第二证据源 = 主进程 awaiting 表）：
 * - 前轮拉取在场、本轮缺席 → dispatch awaitingReconciled → pending 消散；
 * - permission_ask 型同权（主进程表对两型同键落账）；
 * - 失败关闭：IPC 失败轮不核销（不把失败当空集）；首轮 seed 不核销。
 *
 * 红先证（I8）：改前本文件「两轮拉取后 pending 消散」断言对当前实现 FAIL
 * （AssertionError——hook 不 dispatch awaitingReconciled，pending 残留）。
 */
import { act, render } from '@testing-library/react'
import { combineReducers, configureStore } from '@reduxjs/toolkit'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { U6Signal } from '@shared/agents/types'
import u6AdjudicationReducer from '@renderer/store/u6Adjudication'
import u6SignalReducer from '@renderer/store/u6Signal'

const mocks = vi.hoisted(() => ({
  store: null as unknown as ReturnType<typeof buildStoreRef>,
  dispatch: vi.fn(),
  getU6AwaitingSignals: vi.fn()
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

const permSignal = (signalId: string, questionId: string): U6Signal =>
  ({
    signal_id: signalId,
    signal_type: 'question_card',
    level: 'L3',
    session_id: 'ses_e10',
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

const Probe = ({ sessionId }: { sessionId?: string | null }) => {
  useU6AwaitingPull(sessionId)
  return null
}

type AdjState = {
  u6Adjudication: {
    byQuestionId: Record<string, { status: string; decision?: { comment?: string | null } | null }>
    order: string[]
  }
}

describe('useU6AwaitingPull — E10 awaiting 对账核销（消散方向）', () => {
  beforeEach(() => {
    mocks.store = buildStoreRef()
    mocks.dispatch.mockReset()
    mocks.dispatch.mockImplementation((action: unknown) => mocks.store.dispatch(action as never))
    mocks.getU6AwaitingSignals.mockReset()
    Object.defineProperty(window, 'api', {
      value: {
        ...((window as { api?: object }).api ?? {}),
        agentSessionStream: {
          getU6AwaitingSignals: mocks.getU6AwaitingSignals,
          onU6AwaitingPublished: () => () => {}
        }
      },
      configurable: true,
      writable: true
    })
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('对账收口：前轮在场、本轮缺席（主进程已核销）→ permission_ask pending 消散', async () => {
    // 拉取#1（挂载）：q-1 未核销 → 入 pending + seed lastSeen
    mocks.getU6AwaitingSignals.mockResolvedValueOnce([permSignal('sig-1', 'q-1')])
    const { rerender } = render(<Probe sessionId="sess_ui_1" />)
    await act(async () => {
      await Promise.resolve()
    })
    expect((mocks.store.getState() as AdjState).u6Adjudication.byQuestionId['q-1']?.status).toBe('pending')

    // 拉取#2（激活变化重拉）：q-1 缺席 = 主进程已核销 → 对账核销消散
    mocks.getU6AwaitingSignals.mockResolvedValueOnce([])
    rerender(<Probe sessionId="sess_ui_2" />)
    await act(async () => {
      await Promise.resolve()
    })

    const state = mocks.store.getState() as AdjState
    expect(state.u6Adjudication.byQuestionId['q-1']?.status).toBe('decided')
    expect(state.u6Adjudication.byQuestionId['q-1']?.decision?.comment).toContain('awaiting')
  })

  it('失败关闭：IPC 失败轮不核销（失败 ≠ 空集），下轮成功拉取再收口', async () => {
    mocks.getU6AwaitingSignals.mockResolvedValueOnce([permSignal('sig-1', 'q-1')])
    const { rerender } = render(<Probe sessionId="sess_ui_1" />)
    await act(async () => {
      await Promise.resolve()
    })

    // 拉取#2：IPC 异常 → 不核销（q-1 保持 pending）
    mocks.getU6AwaitingSignals.mockRejectedValueOnce(new Error('ipc down'))
    rerender(<Probe sessionId="sess_ui_2" />)
    await act(async () => {
      await Promise.resolve()
    })
    expect((mocks.store.getState() as AdjState).u6Adjudication.byQuestionId['q-1']?.status).toBe('pending')

    // 拉取#3：成功且 q-1 缺席 → 核销
    mocks.getU6AwaitingSignals.mockResolvedValueOnce([])
    rerender(<Probe sessionId="sess_ui_3" />)
    await act(async () => {
      await Promise.resolve()
    })
    expect((mocks.store.getState() as AdjState).u6Adjudication.byQuestionId['q-1']?.status).toBe('decided')
  })

  it('首轮 seed 不核销：存量 pending 首轮拉取缺席 → 保持 pending（不猜键）', async () => {
    // 旧残留条目：persist 恢复或 DK-2 前入列，从未进入 lastSeen
    mocks.store.dispatch({
      type: 'u6Signal/signalReceived',
      payload: permSignal('sig-legacy', 'q-legacy')
    })
    expect((mocks.store.getState() as AdjState).u6Adjudication.byQuestionId['q-legacy']?.status).toBe('pending')

    mocks.getU6AwaitingSignals.mockResolvedValueOnce([])
    render(<Probe sessionId="sess_ui_1" />)
    await act(async () => {
      await Promise.resolve()
    })

    expect((mocks.store.getState() as AdjState).u6Adjudication.byQuestionId['q-legacy']?.status).toBe('pending')
  })
})
