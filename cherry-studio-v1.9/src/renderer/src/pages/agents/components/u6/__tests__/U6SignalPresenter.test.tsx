/**
 * U6SignalPresenter awaiting_human 呈现测试（S4.5 T8 §2.5/§8.4）。
 *
 * 变更文档：.trae/documents/20260901_模块0_请示卡迁入U6与awaiting.md §2.5 + 主线程裁决 3。
 *
 * 覆盖两层：
 * - 纯函数 foldAwaitingEntries：按 submission_id 折叠（同 id 后到覆盖 / 多 submission
 *   并发各占条目 / clear 后消散 / 防御分支跳过）；
 * - 组件层：常驻「等待人类裁决」条渲染（琥珀金条 data-testid=u6-awaiting-human，
 *   count 计数 + 首条 reason）与全部消散后零占位。
 *
 * 风格参照同目录 U6AdjudicationCenter.test.tsx（jsdom + 真 u6Signal reducer 组合
 * 测试 store，useAppSelector 经 useSyncExternalStore 打到测试 store）。
 */
import { render, screen } from '@testing-library/react'
import i18n from 'i18next'
import { I18nextProvider, initReactI18next } from 'react-i18next'
import { combineReducers, configureStore } from '@reduxjs/toolkit'
import { beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import zhCn from '@renderer/i18n/locales/zh-cn.json'
import type { U6Signal } from '@shared/agents/types'
import u6SignalReducer, { u6SignalActions } from '@renderer/store/u6Signal'
import { foldAwaitingEntries, U6SignalPresenter } from '../U6SignalPresenter'

const mocks = vi.hoisted(() => ({
  // 测试 store 引用（vi.mock 工厂运行时读取——避免拉入真实 @renderer/store 全链副作用）
  store: null as unknown as ReturnType<typeof buildStoreRef>
}))

function buildStoreRef() {
  return configureStore({
    reducer: combineReducers({ u6Signal: u6SignalReducer })
  })
}

// useAppSelector 用真 useSyncExternalStore 打到测试 store（同 U6AdjudicationCenter 惯例）
vi.mock('@renderer/store', async () => {
  const { useSyncExternalStore } = await import('react')
  return {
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

/** awaiting_human 信号构造（P2a-d 四时点结构化载荷：state/submission_id/reason）。 */
const awaitingSignal = (
  signalId: string,
  submissionId: string,
  state: 'enter' | 'clear',
  reason = ''
): U6Signal => ({
  signal_id: signalId,
  signal_type: 'awaiting_human',
  level: 'L2',
  session_id: 'ses_t8',
  parent_session_id: null,
  created_at: '2026-09-01T23:00:00+08:00',
  payload: { state, submission_id: submissionId, reason }
})

/** 从测试 store 现态构建 bySignalId 快照（纯函数断言输入）。 */
function snapshotByIds(): Record<string, U6Signal> {
  const byId: Record<string, U6Signal> = {}
  for (const [id, signal] of Object.entries(mocks.store.getState().u6Signal.bySignalId)) {
    byId[id] = signal as U6Signal
  }
  return byId
}

const i18nInstance = i18n.createInstance()
const zhCnResources = ((zhCn as { default?: unknown }).default ?? zhCn) as Record<string, unknown>

const renderPresenter = () =>
  render(
    <I18nextProvider i18n={i18nInstance}>
      <U6SignalPresenter />
    </I18nextProvider>
  )

describe('foldAwaitingEntries — awaiting_human 折叠逻辑（纯函数）', () => {
  beforeEach(() => {
    mocks.store = buildStoreRef()
  })

  it('同 submission_id 后到覆盖：enter(reasonA) → enter(reasonB) 仅留 reasonB', () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-1', 'sub_1', 'enter', '等待 A')))
    mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-2', 'sub_1', 'enter', '等待 A-更新')))
    const entries = foldAwaitingEntries(mocks.store.getState().u6Signal.awaitingHuman, snapshotByIds())
    // S4.5 T10：条目附 sessionId（B6 阻塞中会话集合数据基础），折叠语义不变
    expect(entries).toEqual([{ submissionId: 'sub_1', sessionId: 'ses_t8', reason: '等待 A-更新' }])
  })

  it('多 submission 并发各占条目互不覆盖', () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-1', 'sub_1', 'enter', '等待 A')))
    mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-2', 'sub_2', 'enter', '等待 B')))
    const entries = foldAwaitingEntries(mocks.store.getState().u6Signal.awaitingHuman, snapshotByIds())
    expect(entries).toEqual([
      { submissionId: 'sub_1', sessionId: 'ses_t8', reason: '等待 A' },
      { submissionId: 'sub_2', sessionId: 'ses_t8', reason: '等待 B' }
    ])
  })

  it('clear 后消散：仅清对应 submission，其余条目保留', () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-1', 'sub_1', 'enter', '等待 A')))
    mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-2', 'sub_2', 'enter', '等待 B')))
    mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-3', 'sub_1', 'clear', '等待结束')))
    const entries = foldAwaitingEntries(mocks.store.getState().u6Signal.awaitingHuman, snapshotByIds())
    expect(entries).toEqual([{ submissionId: 'sub_2', sessionId: 'ses_t8', reason: '等待 B' }])
  })

  it('防御分支：缺 submission_id 或未知 state 的信号不进入折叠结果', () => {
    mocks.store.dispatch(
      u6SignalActions.signalReceived({
        ...awaitingSignal('sig-bad-1', '', 'enter'),
        payload: { state: 'enter', submission_id: '', reason: '缺寻址键' }
      })
    )
    mocks.store.dispatch(
      u6SignalActions.signalReceived({
        ...awaitingSignal('sig-bad-2', 'sub_x', 'enter'),
        payload: { state: 'unknown', submission_id: 'sub_x', reason: '非法 state' }
      })
    )
    const entries = foldAwaitingEntries(mocks.store.getState().u6Signal.awaitingHuman, snapshotByIds())
    expect(entries).toEqual([])
  })
})

describe('U6SignalPresenter — 常驻「等待人类裁决」条渲染（组件层）', () => {
  beforeAll(async () => {
    await i18nInstance.use(initReactI18next).init({
      lng: 'zh-CN',
      fallbackLng: 'zh-CN',
      resources: { 'zh-CN': { translation: zhCnResources } },
      interpolation: { escapeValue: false }
    })
    expect(i18nInstance.t('agent.u6.awaitingHuman', { count: 1 })).toContain('等待人类裁决')
  })

  beforeEach(() => {
    mocks.store = buildStoreRef()
  })

  it('enter ×2（多请示并发）→ 常驻条渲染：计数 2 项 + 首条 reason + 溢出计数', () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-1', 'sub_1', 'enter', '治理上交进入人类裁决等待')))
    mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-2', 'sub_2', 'enter', '治理上交进入人类裁决等待 B')))

    renderPresenter()

    // 常驻条在场（data-testid 锚点）+ 计数 + 首条 reason
    expect(screen.getByTestId('u6-awaiting-human')).toBeInTheDocument()
    expect(screen.getByText(/等待人类裁决（2 项）/)).toBeInTheDocument()
    expect(screen.getByText(/治理上交进入人类裁决等待/)).toBeInTheDocument()
    expect(screen.getByText(/\+1 项…/)).toBeInTheDocument()
  })

  it('部分 clear：消散对应条目后计数回落为 1（其余请示仍在等待）', () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-1', 'sub_1', 'enter', '等待 A')))
    mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-2', 'sub_2', 'enter', '等待 B')))
    mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-3', 'sub_1', 'clear', '等待结束')))

    renderPresenter()

    expect(screen.getByTestId('u6-awaiting-human')).toBeInTheDocument()
    expect(screen.getByText(/等待人类裁决（1 项）/)).toBeInTheDocument()
    expect(screen.getByText(/等待 B/)).toBeInTheDocument()
  })

  it('全部 clear → 常驻条消散（零占位）', () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-1', 'sub_1', 'enter', '等待 A')))
    mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-2', 'sub_2', 'enter', '等待 B')))
    mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-3', 'sub_1', 'clear', '等待结束')))
    mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-4', 'sub_2', 'clear', '等待结束')))

    renderPresenter()

    expect(screen.queryByTestId('u6-awaiting-human')).not.toBeInTheDocument()
    expect(screen.queryByText(/等待人类裁决/)).not.toBeInTheDocument()
  })
})
