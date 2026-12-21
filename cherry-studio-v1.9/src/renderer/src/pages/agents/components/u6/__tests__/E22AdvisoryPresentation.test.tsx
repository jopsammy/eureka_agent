/**
 * E22 裁决路由字段（D12）呈现面红先证：裁决中心三类呈现区分（判据⑥）。
 *
 * 变更文档：.trae/documents/20260929_模块0_E22裁决路由字段.md。
 *
 * D12（ledger/33 §九.2）：advisory 型上交（悬空/绑定）与普通治理上交在裁决中心
 * 队列中必须三类可区分——人类看到「这是咨询（批了也不拉起）」vs「这是咨询→绑定
 * 某治理族（批准即直拉）」vs「普通治理上交」，防止悬空 advisory 被误当作
 * 「批准=实质写入」类请示。
 *
 * DOM 契约：QueueItem 携带 data-submission-kind ∈ {advisory-unbound, advisory-bound,
 * standard}；advisory 条目含徽标（data-testid=u6-item-kind）文本「咨询·无绑定」/
 * 「咨询→{族名}」；standard 条目无徽标。
 *
 * 红形态（对旧实现 FAIL 预期，先红后绿——本文件写于实现前）：
 * - 旧 QueueItem 无 data-submission-kind 属性、无徽标 → 断言红。
 */
import { fireEvent, render, screen } from '@testing-library/react'
import i18n from 'i18next'
import { I18nextProvider, initReactI18next } from 'react-i18next'
import { combineReducers, configureStore } from '@reduxjs/toolkit'
import { beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import zhCn from '@renderer/i18n/locales/zh-cn.json'
import type { U6Signal } from '@shared/agents/types'
import u6AdjudicationReducer, { u6AdjudicationActions } from '@renderer/store/u6Adjudication'
import u6SignalReducer, { u6SignalActions } from '@renderer/store/u6Signal'
import { U6AdjudicationCenter } from '../U6AdjudicationCenter'

const mocks = vi.hoisted(() => ({
  store: null as unknown as ReturnType<typeof buildStoreRef>
}))

function buildStoreRef() {
  return configureStore({
    reducer: combineReducers({ u6Signal: u6SignalReducer, u6Adjudication: u6AdjudicationReducer })
  })
}

vi.mock('@renderer/store', async () => {
  const { useSyncExternalStore } = await import('react')
  return {
    useAppDispatch: () => mocks.store.dispatch,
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

vi.mock('@renderer/utils', () => ({
  cn: (...args: unknown[]) => args.filter(Boolean).join(' ')
}))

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

const buildQuestionSignal = (
  signalId: string,
  questionId: string,
  questionOverrides: Record<string, unknown> = {}
): U6Signal => ({
  signal_id: signalId,
  signal_type: 'question_card',
  level: 'L3',
  session_id: 'ses_e22',
  parent_session_id: null,
  created_at: '2026-09-29T07:00:00+08:00',
  payload: {
    source: 'governance_submission',
    question: {
      question_id: questionId,
      session_id: 'ses_e22',
      submission_id: `sub_${questionId}`,
      context_summary: `E22 请示 ${questionId}`,
      deadline_if_any: null,
      options: [
        { label: `批准 ${questionId}`, impact: '执行', risk: '低' },
        { label: `拒绝 ${questionId}`, impact: '维持现状', risk: '无' }
      ],
      ...questionOverrides
    }
  }
})

const i18nInstance = i18n.createInstance()
const zhCnResources = ((zhCn as { default?: unknown }).default ?? zhCn) as Record<string, unknown>

const renderCenter = () =>
  render(
    <I18nextProvider i18n={i18nInstance}>
      <U6AdjudicationCenter />
    </I18nextProvider>
  )

const openQueue = () => {
  const center = screen.getByTestId('u6-adjudication-center')
  const dot = screen.queryByTestId('u6-adjudication-dot')
  if (dot) fireEvent.click(dot)
  fireEvent.click(center.querySelector('[role="status"]')!)
}

describe('U6AdjudicationCenter — E22 三类呈现区分（D12 判据⑥）', () => {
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
    Object.defineProperty(window, 'api', {
      value: {
        ...(window as { api?: object }).api,
        agentTools: {}
      },
      configurable: true,
      writable: true
    })
  })

  it('三类同屏：advisory 悬空/绑定/普通 → data-submission-kind 三值区分 + 徽标在场', () => {
    // 信号到达（悬空 advisory / 绑定 advisory / 普通治理上交）
    mocks.store.dispatch(
      u6SignalActions.signalReceived(
        buildQuestionSignal('sig-adv-u', 'q-adv-u', { submission_type: 'advisory', bind_agent: '' })
      )
    )
    mocks.store.dispatch(
      u6SignalActions.signalReceived(
        buildQuestionSignal('sig-adv-b', 'q-adv-b', { submission_type: 'advisory', bind_agent: 'GN-004' })
      )
    )
    mocks.store.dispatch(
      u6SignalActions.signalReceived(
        buildQuestionSignal('sig-std', 'q-std', { submission_type: 'contract' })
      )
    )

    renderCenter()
    openQueue()

    const items = screen.getAllByTestId('u6-item-options')
    expect(items).toHaveLength(3)

    // DOM 契约：QueueItem 携带 data-submission-kind 三值（旧实现无该属性 → 红）
    const panel = screen.getByTestId('u6-adjudication-queue')
    const queueItems = Array.from(panel.querySelectorAll('[data-submission-kind]'))
    expect(queueItems).toHaveLength(3)
    const kinds = queueItems.map((el) => el.getAttribute('data-submission-kind')).sort()
    expect(kinds).toEqual(['advisory-bound', 'advisory-unbound', 'standard'])

    // 徽标文本：advisory 两形态言明留痕/直拉语义；standard 无徽标（旧实现无徽标 → 红）
    expect(screen.getByText('咨询·无绑定')).toBeInTheDocument()
    expect(screen.getByText('咨询→GN-004')).toBeInTheDocument()
    const badges = screen.queryAllByTestId('u6-item-kind')
    expect(badges).toHaveLength(2)
  })

  it('旧信号（无 advisory 字段）呈现不回退：kind=standard 且无徽标（兼容锚）', () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-old', 'q-old')))
    renderCenter()
    openQueue()
    const panel = screen.getByTestId('u6-adjudication-queue')
    const queueItems = Array.from(panel.querySelectorAll('[data-submission-kind]'))
    expect(queueItems).toHaveLength(1)
    expect(queueItems[0].getAttribute('data-submission-kind')).toBe('standard')
    expect(screen.queryByTestId('u6-item-kind')).not.toBeInTheDocument()
  })

  it('裁决动作不受 kind 影响：悬空 advisory 条目仍可 markIgnored（既有行为零劣化）', () => {
    mocks.store.dispatch(
      u6SignalActions.signalReceived(
        buildQuestionSignal('sig-adv-i', 'q-adv-i', { submission_type: 'advisory', bind_agent: '' })
      )
    )
    renderCenter()
    openQueue()
    fireEvent.click(screen.getByTestId('u6-ignore-btn'))
    // slice 断言：ignored 后脱离 pending（③不留原则，与既有 U6AdjudicationIgnore 同构）
    const state = mocks.store.getState() as { u6Adjudication: { byQuestionId: Record<string, { status: string }> } }
    expect(state.u6Adjudication.byQuestionId['q-adv-i'].status).toBe('ignored')
    // u6AdjudicationActions 引用防 tree-shake 误报（忽略动作走组件 dispatch 链）
    expect(u6AdjudicationActions.markIgnored).toBeDefined()
  })
})
