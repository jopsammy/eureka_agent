/**
 * D-B5-2 awaiting 状态条 reload 重建组件红锚（f13 T7.5 裁决 D6，renderer-browser 真渲染）。
 *
 * 变更文档：.trae/documents/20260924_模块8_awaiting重建与裁决忽略态.md。
 *
 * 红锚形态（任务口径）：模拟 reload 后 awaitingHuman 桶为空而账本含 awaiting 条
 * → 断言状态条重建失败 = 红（改前实测红 = evidence/B5/case37_d_b5_4b_reload_recover/
 * r2.json：recovery plus10s/plus30s bar=false ×2 采样而 ledger_status=awaiting_human、
 * 中心 badge 恢复恰 +1）。
 *
 * 窗口标定（标定纪律：底噪来源 × 安全系数，可复算）：
 * - 重建窗口 N=2000ms——底噪：首拍立即 fetch（hook mount effect 同步触发）+ 微任务
 *   + React 一帧 ≈ <100ms 实测级，×20 安全余量（T=4s 周期拍不参与首拍断言）；
 * - 消散窗口 N=9000ms——底噪：轮询周期 T=4s（S3b x6 实证节奏，D-B4-B 同式），
 *   最坏相位（状态翻转恰在拍后）需完整一拍，2T=8s 覆盖单拍 fetch 失败重试一次，
 *   +1s 渲染余量。
 */
import { render, screen, waitFor } from '@testing-library/react'
import i18n from 'i18next'
import { I18nextProvider, initReactI18next } from 'react-i18next'
import { combineReducers, configureStore } from '@reduxjs/toolkit'
import { beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import zhCn from '@renderer/i18n/locales/zh-cn.json'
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

import { useU6AwaitingRecovery } from '../useU6AwaitingRecovery'
import { U6SignalPresenter } from '../U6SignalPresenter'

/** reload 前到达的 governance 请示信号（channel_session_id = cherry 会话戳）。 */
const govSignal = (
  signalId: string,
  questionId: string,
  submissionId: string,
  channelSessionId = 'sess_ui_1'
): U6Signal =>
  ({
    signal_id: signalId,
    signal_type: 'question_card',
    level: 'L3',
    session_id: 'ses_core_1',
    parent_session_id: null,
    created_at: '2026-09-24T20:00:00+08:00',
    channel_session_id: channelSessionId,
    payload: {
      source: 'governance_submission',
      question: {
        question_id: questionId,
        session_id: 'ses_core_1',
        submission_id: submissionId,
        context_summary: `请示 ${questionId}：是否批准`,
        deadline_if_any: null,
        options: [
          { label: '批准', impact: '执行', risk: '低' },
          { label: '拒绝', impact: '维持现状', risk: '无' }
        ]
      }
    }
  }) as U6Signal

const bridgeOk = (submissions: unknown[]) => ({
  ok: true,
  json: async () => ({ data: { ok: true, submissions } })
})

const i18nInstance = i18n.createInstance()
const zhCnResources = ((zhCn as { default?: unknown }).default ?? zhCn) as Record<string, unknown>

/** 挂载组合（AgentChat 同型：hook（会话键）+ 状态条呈现器）。 */
const Harness = ({ sessionId }: { sessionId?: string | null }) => {
  useU6AwaitingRecovery(sessionId)
  return <U6SignalPresenter />
}

const renderHarness = (sessionId?: string | null) =>
  render(
    <I18nextProvider i18n={i18nInstance}>
      <Harness sessionId={sessionId} />
    </I18nextProvider>
  )

/** 构造 reload 后世界线：请示曾到达（中心入列固化键）→ u6Signal 瞬态清空（persist blacklist）。 */
const setupReloadedState = () => {
  mocks.store.dispatch(u6SignalActions.signalReceived(govSignal('sig-1', 'q-1', 'sub_1')))
  mocks.store.dispatch(u6SignalActions.clearAll())
}

describe('D-B5-2 awaiting 状态条 reload 重建（组件层，renderer-browser）', () => {
  beforeAll(async () => {
    await i18nInstance.use(initReactI18next).init({
      lng: 'zh-CN',
      fallbackLng: 'zh-CN',
      resources: { 'zh-CN': { translation: zhCnResources } },
      interpolation: { escapeValue: false }
    })
  })

  beforeEach(() => {
    mocks.store = buildStoreRef()
    // F14d/SB8·F-1（D3）：回填桥实际 base URL（hook 据此寻址）
    mocks.store.dispatch(setBridgeBaseURLAction('http://127.0.0.1:8770'))
    mocks.dispatch.mockImplementation((action: unknown) => mocks.store.dispatch(action as never))
    mocks.fetch.mockReset()
    vi.stubGlobal('fetch', mocks.fetch)
  })

  it('红锚·重建：reload 后桶空而账本 awaiting → 状态条在场（账本反查重建）', async () => {
    setupReloadedState()
    const state0 = mocks.store.getState() as { u6Signal: { awaitingHuman: string[] } }
    expect(state0.u6Signal.awaitingHuman).toHaveLength(0)
    mocks.fetch.mockResolvedValue(bridgeOk([{ submission_id: 'sub_1', status: 'awaiting_human' }]))

    renderHarness('sess_ui_1')

    // 窗口标定：N=2000ms（首拍立即 + 微任务 + 渲染帧 ×20 余量，算式见文件头）
    await waitFor(
      () => {
        expect(screen.getByTestId('u6-awaiting-human')).toBeInTheDocument()
      },
      { timeout: 2_000 }
    )
    expect(screen.getByText(/等待人类裁决（1 项）/)).toBeInTheDocument()
  })

  it('消散：重建在场 → 账本终态（reply deny）→ 状态条在 2T 窗口内脱离', async () => {
    setupReloadedState()
    mocks.fetch.mockResolvedValue(bridgeOk([{ submission_id: 'sub_1', status: 'awaiting_human' }]))
    renderHarness('sess_ui_1')
    await waitFor(
      () => {
        expect(screen.getByTestId('u6-awaiting-human')).toBeInTheDocument()
      },
      { timeout: 2_000 }
    )

    // reply deny：账本翻终态（stub 切换）
    mocks.fetch.mockResolvedValue(bridgeOk([{ submission_id: 'sub_1', status: 'rejected' }]))
    // 窗口标定：N=9000ms（2T=8s 最坏相位 + 1s 渲染余量，算式见文件头）
    await waitFor(
      () => {
        expect(screen.queryByTestId('u6-awaiting-human')).not.toBeInTheDocument()
      },
      { timeout: 9_000 }
    )
    const state = mocks.store.getState() as { u6Signal: { awaitingHuman: string[] } }
    expect(state.u6Signal.awaitingHuman).toHaveLength(0)
  })

  it('OB-9 会话口径：挂起条目属其他会话（channel 不匹配）→ 不重建', async () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(govSignal('sig-1', 'q-1', 'sub_1', 'sess_other')))
    mocks.store.dispatch(u6SignalActions.clearAll())
    mocks.fetch.mockResolvedValue(bridgeOk([{ submission_id: 'sub_1', status: 'awaiting_human' }]))

    renderHarness('sess_ui_1')

    // 等待 >T 一拍（4.6s = T + 余量）证明首拍与周期拍均零轮询
    await new Promise((resolve) => setTimeout(resolve, 4_600))
    expect(mocks.fetch).not.toHaveBeenCalled()
    expect(screen.queryByTestId('u6-awaiting-human')).not.toBeInTheDocument()
  })

  it('remount 幂等：重建后重挂载（再 reload）→ 桶内仍恰 1 条（前缀键去重）', async () => {
    setupReloadedState()
    mocks.fetch.mockResolvedValue(bridgeOk([{ submission_id: 'sub_1', status: 'awaiting_human' }]))

    const first = renderHarness('sess_ui_1')
    await waitFor(
      () => {
        expect(screen.getByTestId('u6-awaiting-human')).toBeInTheDocument()
      },
      { timeout: 2_000 }
    )
    first.unmount()

    // 再 reload：u6Signal 瞬态清空 + 中心条目仍恢复 → 再挂载再重建
    mocks.store.dispatch(u6SignalActions.clearAll())
    const second = renderHarness('sess_ui_1')
    await waitFor(
      () => {
        expect(screen.getByTestId('u6-awaiting-human')).toBeInTheDocument()
      },
      { timeout: 2_000 }
    )
    const state = mocks.store.getState() as { u6Signal: { awaitingHuman: string[] } }
    expect(state.u6Signal.awaitingHuman).toHaveLength(1)
    second.unmount()
  })
})
