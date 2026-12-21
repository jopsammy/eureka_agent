/**
 * D-B4-B 外部裁决对账轮询 hook 测试（f13-infra-sweep B4 批末）。
 *
 * 变更文档：.trae/documents/20260923_模块0_U6裁决卡外部裁决同步修复.md。
 *
 * 钉「轮询触发链」契约（store reducer 语义见 u6Adjudication.reconcile.test.ts）：
 * - 有 governance 型 pending 条目 → 首拍立即拉账本 + 4s 周期（窗口标定见 hook 头注释）；
 * - 账本 ok:true → dispatch ledgerReconciled（与真 reducer 联测：pending 消散）；
 * - 失败关闭：fetch 异常 / ok!=true → 不 dispatch，下轮重试；
 * - 有界性：无 governance 型 pending（空集/仅 permission_ask）→ 零轮询。
 */
import { act, render } from '@testing-library/react'
import { combineReducers, configureStore } from '@reduxjs/toolkit'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { U6Signal } from '@shared/agents/types'
import runtimeReducer, { setBridgeBaseURLAction } from '@renderer/store/runtime'
import u6AdjudicationReducer from '@renderer/store/u6Adjudication'
import u6SignalReducer, { u6SignalActions } from '@renderer/store/u6Signal'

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

import { useU6GovernanceLedgerReconcile } from '../useU6GovernanceLedgerReconcile'

const govSignal = (signalId: string, questionId: string, submissionId: string, sessionId = 'ses_core_1'): U6Signal => ({
  signal_id: signalId,
  signal_type: 'question_card',
  level: 'L3',
  session_id: sessionId,
  parent_session_id: null,
  created_at: '2026-09-23T20:00:00+08:00',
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
})

const permSignal = (signalId: string, questionId: string): U6Signal => ({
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

/** 桥接成功信封（_send_success：{data:{ok,submissions}}）。 */
const bridgeOk = (submissions: unknown[]) => ({
  ok: true,
  json: async () => ({ data: { ok: true, submissions } })
})

const Probe = () => {
  useU6GovernanceLedgerReconcile()
  return null
}

describe('useU6GovernanceLedgerReconcile — 外部裁决对账轮询', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    mocks.store = buildStoreRef()
    // F14d/SB8·F-1（D3）：回填桥实际 base URL（hook 据此寻址）
    mocks.store.dispatch(setBridgeBaseURLAction('http://127.0.0.1:8770'))
    // dispatch 转发到真 store（reducer 联测），同时保留调用观测
    mocks.dispatch.mockImplementation((action: unknown) => mocks.store.dispatch(action as never))
    mocks.fetch.mockReset()
    // hook 消费全局 fetch——stub 到 mock（否则真实网络调用/未定义，永不进断言）
    vi.stubGlobal('fetch', mocks.fetch)
  })

  afterEach(() => {
    vi.useRealTimers()
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
  })

  it('首拍立即对账：governance pending 在场 → 立即 fetch 且 dispatch ledgerReconciled（联测消散）', async () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(govSignal('sig-1', 'q-1', 'sub_q-1')))
    mocks.fetch.mockResolvedValue(bridgeOk([{ submission_id: 'sub_q-1', status: 'rejected' }]))

    render(<Probe />)
    await act(async () => {
      await vi.advanceTimersByTimeAsync(0)
    })

    expect(mocks.fetch).toHaveBeenCalledTimes(1)
    expect(mocks.fetch.mock.calls[0][0]).toContain('/api/governance/session/ses_core_1/submissions')
    const state = mocks.store.getState() as { u6Adjudication: { byQuestionId: Record<string, { status: string }> } }
    expect(state.u6Adjudication.byQuestionId['q-1'].status).toBe('decided')
  })

  it('4s 周期轮询（窗口标定 T=4s——S3b x6 实证节奏）：第二拍再次 fetch', async () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(govSignal('sig-1', 'q-1', 'sub_q-1')))
    // 账本仍非终态 → 条目保持 pending，轮询继续
    mocks.fetch.mockResolvedValue(bridgeOk([{ submission_id: 'sub_q-1', status: 'awaiting_human' }]))

    render(<Probe />)
    await act(async () => {
      await vi.advanceTimersByTimeAsync(0)
    })
    await act(async () => {
      await vi.advanceTimersByTimeAsync(4_000)
    })
    expect(mocks.fetch).toHaveBeenCalledTimes(2)
  })

  it('失败关闭：fetch 异常 → 不 dispatch（账本不可达不清 pending），下轮恢复重试', async () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(govSignal('sig-1', 'q-1', 'sub_q-1')))
    mocks.fetch.mockRejectedValueOnce(new Error('bridge down'))
    mocks.fetch.mockResolvedValueOnce(bridgeOk([{ submission_id: 'sub_q-1', status: 'rejected' }]))

    render(<Probe />)
    await act(async () => {
      await vi.advanceTimersByTimeAsync(0)
    })
    // 首拍失败：无 dispatch，条目保持 pending
    expect(mocks.dispatch).not.toHaveBeenCalled()
    let state = mocks.store.getState() as { u6Adjudication: { byQuestionId: Record<string, { status: string }> } }
    expect(state.u6Adjudication.byQuestionId['q-1'].status).toBe('pending')

    await act(async () => {
      await vi.advanceTimersByTimeAsync(4_000)
    })
    // 第二拍恢复：dispatch 且消散
    expect(mocks.dispatch).toHaveBeenCalled()
    state = mocks.store.getState() as { u6Adjudication: { byQuestionId: Record<string, { status: string }> } }
    expect(state.u6Adjudication.byQuestionId['q-1'].status).toBe('decided')
  })

  it('失败关闭：账本 ok!=true → 不 dispatch', async () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(govSignal('sig-1', 'q-1', 'sub_q-1')))
    mocks.fetch.mockResolvedValue({ ok: true, json: async () => ({ data: { ok: false, submissions: [] } }) })

    render(<Probe />)
    await act(async () => {
      await vi.advanceTimersByTimeAsync(0)
    })
    expect(mocks.fetch).toHaveBeenCalledTimes(1)
    expect(mocks.dispatch).not.toHaveBeenCalled()
  })

  it('有界性：无 pending（空集）或仅 permission_ask 型 → 零轮询', async () => {
    render(<Probe />)
    await act(async () => {
      await vi.advanceTimersByTimeAsync(8_000)
    })
    expect(mocks.fetch).not.toHaveBeenCalled()

    mocks.store.dispatch(u6SignalActions.signalReceived(permSignal('sig-2', 'q-2')))
    await act(async () => {
      await vi.advanceTimersByTimeAsync(8_000)
    })
    expect(mocks.fetch).not.toHaveBeenCalled()
  })

  it('多会话去重：distinct 核会话 id 各拉一次', async () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(govSignal('sig-1', 'q-1', 'sub_a', 'ses_A')))
    mocks.store.dispatch(u6SignalActions.signalReceived(govSignal('sig-2', 'q-2', 'sub_b', 'ses_A')))
    mocks.store.dispatch(u6SignalActions.signalReceived(govSignal('sig-3', 'q-3', 'sub_c', 'ses_B')))
    mocks.fetch.mockResolvedValue(bridgeOk([]))

    render(<Probe />)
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
