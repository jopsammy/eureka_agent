/**
 * 会话恢复回归（2026-12-10，变更档
 * .trae/documents/20261210_模块0_u6拉取失败误核销修复.md）。
 *
 * 人类语义（权威）：pending 待答卡严格按会话归属——切到别的会话/子会话视图看不见
 * （正确）；**切回原会话后必须还是那张可答的卡**。本文件钉住数据层不变量：A→B→A
 * 切换、每轮成功拉取都仍含 qA（主进程未核销）→ qA 始终 pending，其 channel_session_id
 * 保持为原会话（= U6QuestionCardList 的 sessionId 过滤键）。因此切走不显示、切回可显示
 * 可答（呈现层过滤 replicate 于下方 selector 断言，免挂 antd 真渲染）。
 *
 * 另含失败关闭侧写：拉取失败轮（IPC reject，主进程已改 fail-closed）→ 不核销，qA
 * 保持 pending（渲染层 catch 生效）。此为防御纵深对照（主进程红锚见
 * src/main/__tests__/u6AwaitingSignals.failClosed.test.ts）。
 */
import { act, render } from '@testing-library/react'
import { combineReducers, configureStore } from '@reduxjs/toolkit'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { U6Signal } from '@shared/agents/types'
import u6AdjudicationReducer, { selectPendingEntries } from '@renderer/store/u6Adjudication'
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

const permSignal = (signalId: string, questionId: string, channelSessionId: string): U6Signal =>
  ({
    signal_id: signalId,
    signal_type: 'question_card',
    level: 'L3',
    session_id: `ses_kernel_${channelSessionId}`,
    parent_session_id: null,
    created_at: '2026-12-10T10:00:00+08:00',
    channel_session_id: channelSessionId,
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
    byQuestionId: Record<string, { status: string; channel_session_id?: string }>
    order: string[]
  }
}

const pendingFor = (sessionId: string) =>
  selectPendingEntries(mocks.store.getState() as never).filter((e) => e.channel_session_id === sessionId)

describe('useU6AwaitingPull — 会话恢复（A→B→A）待答卡切回仍可答', () => {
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

  it('A→B→A：每轮成功拉取均含 qA（未核销）→ qA 始终 pending，切回可显示可答', async () => {
    // 挂载 A：主进程未核销真相含 qA（归属 A）
    mocks.getU6AwaitingSignals.mockResolvedValueOnce([permSignal('sig-a', 'q-a', 'A')])
    const { rerender } = render(<Probe sessionId="A" />)
    await act(async () => {
      await Promise.resolve()
    })
    let s = mocks.store.getState() as AdjState
    expect(s.u6Adjudication.byQuestionId['q-a']?.status).toBe('pending')
    expect(s.u6Adjudication.byQuestionId['q-a']?.channel_session_id).toBe('A')
    // A 会话可见、B 会话不可见（呈现层过滤 replicate）
    expect(pendingFor('A').map((e) => e.question_id)).toContain('q-a')
    expect(pendingFor('B').map((e) => e.question_id)).not.toContain('q-a')

    // 切到 B：主进程仍未核销 qA（仍归属 A）→ 对账拉取仍含 qA → 不得误核销
    mocks.getU6AwaitingSignals.mockResolvedValueOnce([permSignal('sig-a', 'q-a', 'A')])
    rerender(<Probe sessionId="B" />)
    await act(async () => {
      await Promise.resolve()
    })
    s = mocks.store.getState() as AdjState
    expect(s.u6Adjudication.byQuestionId['q-a']?.status).toBe('pending')
    expect(s.u6Adjudication.byQuestionId['q-a']?.channel_session_id).toBe('A')
    expect(pendingFor('B').map((e) => e.question_id)).not.toContain('q-a')

    // 切回 A：仍 pending → 那张卡还在、可答（核心人类语义）
    mocks.getU6AwaitingSignals.mockResolvedValueOnce([permSignal('sig-a', 'q-a', 'A')])
    rerender(<Probe sessionId="A" />)
    await act(async () => {
      await Promise.resolve()
    })
    s = mocks.store.getState() as AdjState
    expect(s.u6Adjudication.byQuestionId['q-a']?.status).toBe('pending')
    expect(pendingFor('A').map((e) => e.question_id)).toContain('q-a')
  })

  it('A→B（B 轮拉取失败 reject）→A：失败轮不核销，切回仍 pending', async () => {
    mocks.getU6AwaitingSignals.mockResolvedValueOnce([permSignal('sig-a', 'q-a', 'A')])
    const { rerender } = render(<Probe sessionId="A" />)
    await act(async () => {
      await Promise.resolve()
    })
    expect((mocks.store.getState() as AdjState).u6Adjudication.byQuestionId['q-a']?.status).toBe('pending')

    // 切到 B 时主进程拉取失败（fail-closed → invoke reject）→ 不核销
    mocks.getU6AwaitingSignals.mockRejectedValueOnce(new Error('ipc transient down'))
    rerender(<Probe sessionId="B" />)
    await act(async () => {
      await Promise.resolve()
    })
    expect((mocks.store.getState() as AdjState).u6Adjudication.byQuestionId['q-a']?.status).toBe('pending')

    // 切回 A 成功拉取仍含 qA → 始终 pending 可答
    mocks.getU6AwaitingSignals.mockResolvedValueOnce([permSignal('sig-a', 'q-a', 'A')])
    rerender(<Probe sessionId="A" />)
    await act(async () => {
      await Promise.resolve()
    })
    expect((mocks.store.getState() as AdjState).u6Adjudication.byQuestionId['q-a']?.status).toBe('pending')
  })
})
