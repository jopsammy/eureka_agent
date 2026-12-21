/**
 * U6QuestionCardList 会话过滤测试（2026-09-04 F1 修复，先红后绿）。
 *
 * 变更文档：.trae/documents/20260904_模块6_U6请示卡跨会话驻留.md。
 *
 * 缺陷锚：④-c r5 活测实证——会话 A 的请示卡以「已裁决」收口态永久驻留并显示在
 * 会话 B 的消息区下方（displayEntries 全局视图，无会话维度过滤）。修复：信号入
 * store 时打到达频道戳（channel_session_id），列表按 sessionId prop 过滤；
 * 缺 channel 戳的旧条目/旧测试兼容显示（不过滤）。裁决中心全局队列语义不变。
 */
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import i18n from 'i18next'
import { I18nextProvider, initReactI18next } from 'react-i18next'
import { combineReducers, configureStore } from '@reduxjs/toolkit'
import { beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import zhCn from '@renderer/i18n/locales/zh-cn.json'
import type { U6Signal } from '@shared/agents/types'
import u6AdjudicationReducer, { u6AdjudicationActions } from '@renderer/store/u6Adjudication'
import u6SignalReducer, { u6SignalActions } from '@renderer/store/u6Signal'
import { U6QuestionCardList } from '../U6QuestionCardList'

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
    withContext: () => ({ info: vi.fn(), warn: vi.fn(), error: vi.fn(), silly: vi.fn(), debug: vi.fn() })
  }
}))

// useU6DecisionSubmit 的 IPC 不在本测试范围（过滤逻辑不触达提交）
vi.mock('../useU6DecisionSubmit', () => ({
  useU6DecisionSubmit: () => vi.fn(async () => true)
}))

/** 频道戳注入形态（与 AgentSessionMessages 拦截点 dispatch 同构）。 */
type StampedSignal = U6Signal & { channel_session_id?: string }

const buildQuestionSignal = (signalId: string, questionId: string, channel?: string, summary?: string): StampedSignal => ({
  signal_id: signalId,
  signal_type: 'question_card',
  level: 'L3',
  session_id: 'ses_kernel_x',
  parent_session_id: null,
  created_at: '2026-09-04T15:41:09+08:00',
  ...(channel ? { channel_session_id: channel } : {}),
  payload: {
    source: 'governance_submission',
    question: {
      question_id: questionId,
      session_id: 'ses_kernel_x',
      submission_id: `sub_${questionId}`,
      context_summary: summary ?? `请示 ${questionId}`,
      deadline_if_any: null,
      options: [{ label: '批准', impact: 'i', risk: 'r' }]
    }
  }
})

const renderList = (sessionId: string) =>
  render(
    <I18nextProvider i18n={i18n}>
      <U6QuestionCardList sessionId={sessionId} />
    </I18nextProvider>
  )

describe('U6QuestionCardList — 会话过滤（F1）', () => {
  beforeAll(async () => {
    if (!i18n.isInitialized) {
      await i18n.use(initReactI18next).init({ resources: { 'zh-CN': { translation: zhCn } }, lng: 'zh-CN' })
    }
  })

  beforeEach(() => {
    mocks.store = buildStoreRef()
  })

  it('跨会话不渲染：B 会话频道的 pending 卡不出现在 A 会话视图', () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-b', 'q-b', 'sess-B')))
    renderList('sess-A')
    expect(screen.queryByTestId('u6-question-card-list')).toBeNull()
  })

  it('同会话渲染：A 会话频道的 pending 卡出现在 A 会话视图', () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-a', 'q-a', 'sess-A')))
    renderList('sess-A')
    expect(screen.getByTestId('u6-question-card-list')).toBeTruthy()
    expect(screen.getByTestId('u6-question-card').getAttribute('data-question-id')).toBe('q-a')
  })

  it('无戳孤儿不内嵌显示：缺 channel 戳条目不得当作本会话卡（Stage0 按会话隔离修复）', () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-old', 'q-old')))
    renderList('sess-A')
    // fail-closed：无会话戳无法归属到当前对话，不进对话流内嵌卡（其可观测面 = 裁决中心未归属桶）
    expect(screen.queryByTestId('u6-question-card-list')).toBeNull()
  })

  it('decided 终态卡同样按会话过滤（跨会话驻留缺陷的直接回归）', () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-b', 'q-b', 'sess-B')))
    mocks.store.dispatch(
      u6AdjudicationActions.markDecided({
        question_id: 'q-b',
        decision: { decision: '批准', selected_option: '批准', comment: null }
      })
    )
    renderList('sess-A')
    expect(screen.queryByTestId('u6-question-card-list')).toBeNull()
  })
})

describe('U6QuestionCardList — 终态消散（F4：大框不消失）', () => {
  /**
   * 缺陷锚：④-c r5 活测——人类批准后请示大卡以 decided 收口态永久驻留（bridge.log
   * r5 窗口唯一 U6 信号 = question_card；F1 勘察实证 markDecided 成功、状态机无恙，
   * 断链在呈现面）。F-H 原则③「不留」：终态条目应与裁决中心同帧脱离呈现。
   *
   * 注入手法（popper-sword-coding 手法 5 变体）：dispatch 合法 markDecided/markExpired
   * 构造终态（schema 合法状态机迁移），断言呈现面同步收敛——状态-呈现分叉类缺陷，
   * 同步 React 渲染无需时间窗口。
   */
  beforeAll(async () => {
    if (!i18n.isInitialized) {
      await i18n.use(initReactI18next).init({ resources: { 'zh-CN': { translation: zhCn } }, lng: 'zh-CN' })
    }
  })

  beforeEach(() => {
    mocks.store = buildStoreRef()
  })

  it('同会话 decided 卡脱离渲染：markDecided 后 u6-question-card 不在 DOM（F4 先红锚 1）', () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-a', 'q-a', 'sess-A')))
    mocks.store.dispatch(
      u6AdjudicationActions.markDecided({
        question_id: 'q-a',
        decision: { decision: '批准', selected_option: '批准', comment: null }
      })
    )
    renderList('sess-A')
    // 状态快照锚：状态机已终态（decided），呈现面必须同帧收敛
    const entry = mocks.store.getState().u6Adjudication.byQuestionId['q-a']
    expect(entry?.status).toBe('decided')
    expect(screen.queryByTestId('u6-question-card')).toBeNull()
  })

  it('同会话 expired 卡脱离渲染：markExpired 后 u6-question-card 不在 DOM（F4 先红锚 2）', () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-a2', 'q-a2', 'sess-A')))
    mocks.store.dispatch(u6AdjudicationActions.markExpired({ question_id: 'q-a2' }))
    renderList('sess-A')
    const entry = mocks.store.getState().u6Adjudication.byQuestionId['q-a2']
    expect(entry?.status).toBe('expired')
    expect(screen.queryByTestId('u6-question-card')).toBeNull()
  })

  it('pending 与 decided 并存：只渲染 pending 卡（列表不空、恰一张，排除误伤判别）', () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-p', 'q-p', 'sess-A')))
    mocks.store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-d', 'q-d', 'sess-A')))
    mocks.store.dispatch(
      u6AdjudicationActions.markDecided({
        question_id: 'q-d',
        decision: { decision: '批准', selected_option: '批准', comment: null }
      })
    )
    renderList('sess-A')
    const cards = screen.queryAllByTestId('u6-question-card')
    expect(cards.length).toBe(1)
    expect(cards[0].getAttribute('data-question-id')).toBe('q-p')
  })
})

/**
 * F21 R11 #4（G-B1，2026-10-10 人类裁决「整卡保留 + tab 页签」）：多裁决 tab 单卡
 * 呈现 + 内容区 ≤1/3 视口内滚 + 列表级最小化。
 *
 * 红锚（r11_u6_report.md §1.2/§1.5）：修前 CardListWrapper 无 max-height/overflow +
 * contextSummary 无 clamp → 超长裁决文案直接吃掉整页布局（消息区塌缩、输入框/中心
 * 被推出视口）；N 条 pending = N 张全量卡纵向堆叠（「一股脑无限堆叠」人类反馈原文）。
 *
 * 器械自检（§4.13）：每案断言前先 getByTestId 命中 DOM 锚点（命中数 > 0 方有效）；
 * 判据红先证 = 修前跑（ maxHeight='none' / 多卡全渲染 / 无 tab 结构 → AssertionError）。
 */
describe('U6QuestionCardList — R11 #4 收纳与标签化（tab 单卡 + 33vh 内滚 + 最小化）', () => {
  beforeAll(async () => {
    if (!i18n.isInitialized) {
      await i18n.use(initReactI18next).init({ resources: { 'zh-CN': { translation: zhCn } }, lng: 'zh-CN' })
    }
  })

  beforeEach(() => {
    mocks.store = buildStoreRef()
  })

  /** ~5600 字 context_summary（madoka_orchestrator.py:198 全量拼入形态，§1.2 数据侧源头）。 */
  const HUGE = '治理上交契约变更说明：本次变更涉及全仓锚点对齐与幂等收口，'.repeat(180)

  it('R11-1 单卡超长：列表与卡正文均 ≤1/3 视口且有界内滚（修前红：无界增长）', () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-h1', 'q-h1', 'sess-A', HUGE)))
    renderList('sess-A')

    // 器械自检：DOM 锚点命中
    const list = screen.getByTestId('u6-question-card-list')
    expect(list).toBeInTheDocument()

    const third = window.innerHeight / 3
    // 容器级：Wrapper max-height 有界（修前 'none' → 红）且 ≤1/3 视口；内部滚动
    const listCS = getComputedStyle(list)
    expect(listCS.maxHeight).not.toBe('none')
    expect(parseFloat(listCS.maxHeight)).toBeLessThanOrEqual(third + 1)
    expect(listCS.overflowY).toBe('auto')
    expect(list.getBoundingClientRect().height).toBeLessThanOrEqual(third + 1)

    // 区块级：contextSummary 正文自身内滚（全文可达；不连选项/提交钮一起滚走）
    const summary = screen.getByTestId('u6-question-summary')
    expect(summary).toBeInTheDocument()
    const sumCS = getComputedStyle(summary)
    expect(sumCS.maxHeight).not.toBe('none')
    expect(parseFloat(sumCS.maxHeight)).toBeLessThanOrEqual(third + 1)
    expect(sumCS.overflowY).toBe('auto')
  })

  it('R11-3 多卡堆叠有界：3 条超长 pending → 列表整体仍 ≤1/3 视口（修前红：N 卡全量堆叠无界）', () => {
    for (let i = 1; i <= 3; i++) {
      mocks.store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal(`sig-h${i}`, `q-h${i}`, 'sess-A', HUGE)))
    }
    renderList('sess-A')

    const list = screen.getByTestId('u6-question-card-list')
    expect(list).toBeInTheDocument()
    expect(list.getBoundingClientRect().height).toBeLessThanOrEqual(window.innerHeight / 3 + 1)
  })

  it('R11-4 tab 单卡：多 pending 默认单卡（最新）+ tab 条换卡 + 最小化收起/展开（修前红：N 卡全渲染无 tab）', () => {
    for (let i = 1; i <= 3; i++) {
      mocks.store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal(`sig-r${i}`, `q-r${i}`, 'sess-A')))
    }
    renderList('sess-A')

    // 修前红锚①：全量卡只渲染一张（现状 = 3 张全量堆叠）
    const cards = screen.queryAllByTestId('u6-question-card')
    expect(cards).toHaveLength(1)
    // 修前红锚②：tab 条在场且计数 = pending 数
    const tabs = screen.queryAllByTestId('u6-question-list-tab')
    expect(tabs).toHaveLength(3)
    // 默认激活 = 最新一条（q-r3——尾部即最新，与裁决中心 latest 同口径）
    expect(cards[0].getAttribute('data-question-id')).toBe('q-r3')

    // 换卡：点 q-r1 tab → 完整卡切到 q-r1（「标签可以换着看」）
    fireEvent.click(tabs[0])
    expect(screen.getByTestId('u6-question-card').getAttribute('data-question-id')).toBe('q-r1')

    // 最小化：收起 → 卡与 tab 消失，剩一行摘要条（N 项待裁决；整条即展开控件）
    fireEvent.click(screen.getByTestId('u6-question-list-collapse'))
    expect(screen.queryAllByTestId('u6-question-card')).toHaveLength(0)
    expect(screen.queryAllByTestId('u6-question-list-tab')).toHaveLength(0)
    const bar = screen.getByTestId('u6-question-list-collapsed-bar')
    expect(bar.textContent).toContain('3')

    // 展开：恢复单卡呈现
    fireEvent.click(bar)
    expect(screen.queryAllByTestId('u6-question-card')).toHaveLength(1)
  })

  it('R11-4b 单条 pending：无 tab 条（现状形态），卡直接呈现且可最小化', () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-s1', 'q-s1', 'sess-A')))
    renderList('sess-A')

    expect(screen.queryAllByTestId('u6-question-list-tab')).toHaveLength(0)
    expect(screen.queryAllByTestId('u6-question-card')).toHaveLength(1)
    fireEvent.click(screen.getByTestId('u6-question-list-collapse'))
    expect(screen.queryAllByTestId('u6-question-card')).toHaveLength(0)
    fireEvent.click(screen.getByTestId('u6-question-list-collapsed-bar'))
    expect(screen.queryAllByTestId('u6-question-card')).toHaveLength(1)
  })

  it('R11-4c 激活条裁决收口 → 自动切到下一条 pending（免寻位；修前红：全量渲染无切换语义）', async () => {
    for (let i = 1; i <= 3; i++) {
      mocks.store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal(`sig-a${i}`, `q-a${i}`, 'sess-A')))
    }
    renderList('sess-A')
    expect(screen.getByTestId('u6-question-card').getAttribute('data-question-id')).toBe('q-a3')

    // 模拟「提交完成」终态（提交回传链已由 U6AdjudicationCenter ①双向同步用例覆盖——
    // 此处直推 markDecided 断言 tab 自动切换语义）
    mocks.store.dispatch(
      u6AdjudicationActions.markDecided({
        question_id: 'q-a3',
        decision: { decision: '批准', selected_option: '批准', comment: null }
      })
    )

    // 激活条脱离 pending → 自动切到下一条（剩余队列最新 q-a2），tab 条同步收敛为 2
    await waitFor(() => {
      expect(screen.getByTestId('u6-question-card').getAttribute('data-question-id')).toBe('q-a2')
    })
    expect(screen.queryAllByTestId('u6-question-list-tab')).toHaveLength(2)
  })
})
