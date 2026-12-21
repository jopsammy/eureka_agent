/**
 * B6 重喂 UX 显式标记测试（S4.5 T10，裁决点 2 已裁定 2026-08-31）。
 *
 * 变更文档：.trae/documents/20260902_模块0_重喂UX显式标记.md。
 *
 * 语义（spec §四 A 场② 案②-3，链路五段之「UI 标记渲染 → 原会话恢复后标记消散」）：
 * - 阻塞中会话另开会话 → 当前视图显示「前会话仍在阻塞」显式标记（允许另开，不禁止）；
 * - 标记文案/计数正确，且不把当前会话自身的阻塞标成「前会话」（自身由 T8 常驻条接管）；
 * - 原会话终态到达（awaiting clear / governance_status 终态兜底）→ 标记消散；
 *   非终态 governance_status 不误消散。
 *
 * 风格参照同目录 U6SignalPresenter.test.tsx（jsdom + 真 u6Signal reducer 组合测试
 * store，useAppSelector 经 useSyncExternalStore 打到测试 store）。
 */
import { render, screen } from '@testing-library/react'
import i18n from 'i18next'
import { I18nextProvider, initReactI18next } from 'react-i18next'
import { combineReducers, configureStore } from '@reduxjs/toolkit'
import { beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import zhCn from '@renderer/i18n/locales/zh-cn.json'
import type { U6Signal } from '@shared/agents/types'
import u6SignalReducer, { u6SignalActions } from '@renderer/store/u6Signal'
import {
  AwaitingElsewhereBanner,
  selectAwaitingElsewhereSessions
} from '../AwaitingElsewhereBanner'

const mocks = vi.hoisted(() => ({
  // 测试 store 引用（vi.mock 工厂运行时读取——避免拉入真实 @renderer/store 全链副作用）
  store: null as unknown as ReturnType<typeof buildStoreRef>
}))

function buildStoreRef() {
  return configureStore({
    reducer: combineReducers({ u6Signal: u6SignalReducer })
  })
}

// useAppSelector 用真 useSyncExternalStore 打到测试 store（同 U6SignalPresenter 惯例）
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

/** awaiting_human 信号构造（P2a-d 四时点载荷：state/submission_id/reason + 会话寻址）。 */
const awaitingSignal = (
  signalId: string,
  submissionId: string,
  state: 'enter' | 'clear',
  sessionId: string,
  reason = ''
): U6Signal => ({
  signal_id: signalId,
  signal_type: 'awaiting_human',
  level: 'L2',
  session_id: sessionId,
  parent_session_id: null,
  created_at: '2026-09-02T10:00:00+08:00',
  payload: { state, submission_id: submissionId, reason }
})

/** governance_status 信号构造（终态时点附发：status/detail）。 */
const governanceStatusSignal = (signalId: string, sessionId: string, status: string): U6Signal => ({
  signal_id: signalId,
  signal_type: 'governance_status',
  level: 'L2',
  session_id: sessionId,
  parent_session_id: null,
  created_at: '2026-09-02T10:00:01+08:00',
  payload: { status, detail: `治理上交事务终态：submission_id=sub_x` }
})

function snapshotByIds(): Record<string, U6Signal> {
  const byId: Record<string, U6Signal> = {}
  for (const [id, signal] of Object.entries(mocks.store.getState().u6Signal.bySignalId)) {
    byId[id] = signal as U6Signal
  }
  return byId
}

const i18nInstance = i18n.createInstance()
const zhCnResources = ((zhCn as { default?: unknown }).default ?? zhCn) as Record<string, unknown>

const renderBanner = (currentSessionId: string | null) =>
  render(
    <I18nextProvider i18n={i18nInstance}>
      <AwaitingElsewhereBanner currentSessionId={currentSessionId} />
    </I18nextProvider>
  )

describe('selectAwaitingElsewhereSessions — 阻塞中会话集合（纯函数）', () => {
  beforeEach(() => {
    mocks.store = buildStoreRef()
  })

  it('语义1：他 session enter 入集合；当前 session 自身过滤；多 session 多 submission 分组计数', () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-1', 'sub_1', 'enter', 'ses_A', '等待 A1')))
    mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-2', 'sub_2', 'enter', 'ses_A', '等待 A2')))
    mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-3', 'sub_3', 'enter', 'ses_C', '等待 C')))
    // 当前会话自身的阻塞：不入「前会话」集合（T8 常驻条接管呈现）
    mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-4', 'sub_4', 'enter', 'ses_B', '等待 B 自身')))

    const sessions = selectAwaitingElsewhereSessions(
      mocks.store.getState().u6Signal.awaitingHuman,
      snapshotByIds(),
      mocks.store.getState().u6Signal.governanceStatus,
      'ses_B'
    )

    expect(sessions).toEqual([
      { sessionId: 'ses_A', count: 2, reason: '等待 A1' },
      { sessionId: 'ses_C', count: 1, reason: '等待 C' }
    ])
  })

  it('语义3a：awaiting clear 后该 session 全部 submission 清空 → 从集合移除', () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-1', 'sub_1', 'enter', 'ses_A', '等待 A')))

    mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-2', 'sub_1', 'clear', 'ses_A', '等待结束')))

    const sessions = selectAwaitingElsewhereSessions(
      mocks.store.getState().u6Signal.awaitingHuman,
      snapshotByIds(),
      mocks.store.getState().u6Signal.governanceStatus,
      'ses_B'
    )
    expect(sessions).toEqual([])
  })

  it('语义3b：governance_status 终态兜底——awaiting 未 clear 仍移除该 session 整组', () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-1', 'sub_1', 'enter', 'ses_A', '等待 A')))
    mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-2', 'sub_2', 'enter', 'ses_C', '等待 C')))

    mocks.store.dispatch(u6SignalActions.signalReceived(governanceStatusSignal('sig-g1', 'ses_A', 'execution_succeeded')))

    const sessions = selectAwaitingElsewhereSessions(
      mocks.store.getState().u6Signal.awaitingHuman,
      snapshotByIds(),
      mocks.store.getState().u6Signal.governanceStatus,
      'ses_B'
    )
    expect(sessions).toEqual([{ sessionId: 'ses_C', count: 1, reason: '等待 C' }])
  })

  it('防御：非终态 governance_status（executing/awaiting_human）不误移除', () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-1', 'sub_1', 'enter', 'ses_A', '等待 A')))
    mocks.store.dispatch(u6SignalActions.signalReceived(governanceStatusSignal('sig-g1', 'ses_A', 'executing')))
    mocks.store.dispatch(u6SignalActions.signalReceived(governanceStatusSignal('sig-g2', 'ses_A', 'awaiting_human')))

    const sessions = selectAwaitingElsewhereSessions(
      mocks.store.getState().u6Signal.awaitingHuman,
      snapshotByIds(),
      mocks.store.getState().u6Signal.governanceStatus,
      'ses_B'
    )
    expect(sessions).toEqual([{ sessionId: 'ses_A', count: 1, reason: '等待 A' }])
  })
})

describe('AwaitingElsewhereBanner — 前会话阻塞横幅（组件层）', () => {
  beforeAll(async () => {
    await i18nInstance.use(initReactI18next).init({
      lng: 'zh-CN',
      fallbackLng: 'zh-CN',
      resources: { 'zh-CN': { translation: zhCnResources } },
      interpolation: { escapeValue: false }
    })
    expect(i18nInstance.t('agent.u6.awaitingElsewhere', { count: 1 })).toContain('前会话仍在阻塞')
  })

  beforeEach(() => {
    mocks.store = buildStoreRef()
  })

  it('语义1：阻塞中会话另开会话 → 横幅渲染（testid + 「前会话仍在阻塞」文案 + 计数）', () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-1', 'sub_1', 'enter', 'ses_A', '治理上交等待裁决')))

    renderBanner('ses_B')

    expect(screen.getByTestId('u6-awaiting-elsewhere')).toBeInTheDocument()
    expect(screen.getByText(/前会话仍在阻塞/)).toBeInTheDocument()
    expect(screen.getByText(/治理上交等待裁决/)).toBeInTheDocument()
  })

  it('语义2：文案计数正确（跨会话聚合）；当前会话即阻塞会话时不显示（自身归 T8 常驻条）', () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-1', 'sub_1', 'enter', 'ses_A', '等待 A1')))
    mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-2', 'sub_2', 'enter', 'ses_A', '等待 A2')))
    mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-3', 'sub_3', 'enter', 'ses_C', '等待 C')))

    const { unmount } = renderBanner('ses_B')
    expect(screen.getByTestId('u6-awaiting-elsewhere')).toBeInTheDocument()
    expect(screen.getByText(/3 项/)).toBeInTheDocument()

    // 切回阻塞会话自身：该会话的阻塞立即不再计入「前会话」（自身归 T8 常驻条），
    // 他 session（ses_C）阻塞仍如实标记 → 计数 3 → 1
    unmount()
    renderBanner('ses_A')
    expect(screen.getByTestId('u6-awaiting-elsewhere')).toBeInTheDocument()
    expect(screen.getByText(/等待 C/)).toBeInTheDocument()
    expect(screen.queryByText(/3 项/)).not.toBeInTheDocument()
  })

  it('语义3：原会话终态后标记消散（clear 路径）', () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-1', 'sub_1', 'enter', 'ses_A', '等待 A')))
    mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-2', 'sub_1', 'clear', 'ses_A', '等待结束')))

    renderBanner('ses_B')

    expect(screen.queryByTestId('u6-awaiting-elsewhere')).not.toBeInTheDocument()
    expect(screen.queryByText(/前会话仍在阻塞/)).not.toBeInTheDocument()
  })

  it('语义3：原会话终态后标记消散（governance_status 终态兜底，awaiting 未 clear）', () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-1', 'sub_1', 'enter', 'ses_A', '等待 A')))
    mocks.store.dispatch(u6SignalActions.signalReceived(governanceStatusSignal('sig-g1', 'ses_A', 'execution_failed')))

    renderBanner('ses_B')

    expect(screen.queryByTestId('u6-awaiting-elsewhere')).not.toBeInTheDocument()
  })
})
