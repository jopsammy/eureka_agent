/**
 * D6 附加指令「裁决忽略态」裁决中心 UI 红锚（f13 T7.5 裁决 D6，renderer-browser 真渲染）。
 *
 * 变更文档：.trae/documents/20260924_模块8_awaiting重建与裁决忽略态.md。
 *
 * 裁决原文（人类，2026-09-24）：「裁决这种东西，要存在忽略这种状态。不能只存在
 * 已决策和未决策」。
 *
 * 红锚形态（任务口径）：忽略态无该状态枚举 → 红（改前：u6AdjudicationActions.markIgnored
 * 不存在、队列条目无忽略操作）。
 *
 * 落面口径（变更档 §2 修复②）：
 * - 队列条目「忽略」操作：pending → ignored，条目脱离待裁决队列；
 * - badge/待裁决计数只含 pending（已忽略不计入待裁决计数）；
 * - 「已忽略」折叠桶（默认收起，展开只读找回查看）。
 */
import { fireEvent, render, screen, within } from '@testing-library/react'
import i18n from 'i18next'
import { I18nextProvider, initReactI18next } from 'react-i18next'
import { combineReducers, configureStore } from '@reduxjs/toolkit'
import { beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import zhCn from '@renderer/i18n/locales/zh-cn.json'
import type { U6Signal } from '@shared/agents/types'
import u6AdjudicationReducer, { selectPendingCount } from '@renderer/store/u6Adjudication'
import u6SignalReducer, { u6SignalActions } from '@renderer/store/u6Signal'

const mocks = vi.hoisted(() => ({
  respondToPermission: vi.fn(),
  store: null as unknown as ReturnType<typeof buildStoreRef>,
  dispatch: vi.fn()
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

import { U6AdjudicationCenter } from '../U6AdjudicationCenter'

// channel_session_id = 渲染层内部元数据（非 U6Signal 契约字段）：产品码以
// `U6Signal & { channel_session_id?: string }` 断言读取（u6Adjudication.ts:140），
// 测试同口径（2026-09-25 类型对齐）
const buildQuestionSignal = (signalId: string, questionId: string): U6Signal & { channel_session_id?: string } => ({
  signal_id: signalId,
  signal_type: 'question_card',
  level: 'L3',
  session_id: 'ses_t75',
  parent_session_id: null,
  created_at: '2026-09-24T20:00:00+08:00',
  channel_session_id: 'sess_ui_1',
  payload: {
    source: 'governance_submission',
    question: {
      question_id: questionId,
      session_id: 'ses_t75',
      submission_id: `sub_${questionId}`,
      context_summary: `请示 ${questionId}：是否批准本次治理动作`,
      deadline_if_any: null,
      options: [
        { label: `批准 ${questionId}`, impact: '执行', risk: '低' },
        { label: `拒绝 ${questionId}`, impact: '维持现状', risk: '无' }
      ]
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

/**
 * 展开队列面板（E9 三级收纳后 = 两级点击 dot → bar → panel）。
 * Guardrail ⑥ 连带论证（变更档 20260928_模块0_E9裁决中心三级收纳.md §二）：旧「单击
 * 容器首 button 即展开」钉的是两态默认 bar 行为；三级收纳默认 dot 是 ledger/33 §二
 * E9 预批的任务本体，此处仅改展开动作、断言语义一律不放宽。
 */
const openQueue = () => {
  const center = screen.getByTestId('u6-adjudication-center')
  const dot = screen.queryByTestId('u6-adjudication-dot')
  if (dot) fireEvent.click(dot)
  fireEvent.click(center.querySelector('[role="status"]')!)
}

describe('D6 裁决忽略态 — 裁决中心 UI（renderer-browser）', () => {
  beforeAll(async () => {
    await i18nInstance.use(initReactI18next).init({
      lng: 'zh-CN',
      fallbackLng: 'zh-CN',
      resources: { 'zh-CN': { translation: zhCnResources } },
      interpolation: { escapeValue: false }
    })
  })

  beforeEach(() => {
    mocks.respondToPermission.mockReset().mockResolvedValue({ success: true })
    mocks.store = buildStoreRef()
    mocks.dispatch.mockImplementation((action: unknown) => mocks.store.dispatch(action as never))
    Object.defineProperty(window, 'api', {
      value: {
        ...(window as { api?: object }).api,
        agentTools: { respondToPermission: mocks.respondToPermission }
      },
      configurable: true,
      writable: true
    })
  })

  it('红锚·忽略操作：点队列条目「忽略」→ 脱离待裁决队列 + 计数回落 + 折叠桶在场', () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-1', 'q-1')))
    mocks.store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-2', 'q-2')))

    renderCenter()
    // E9 后默认 dot 态（不占通栏，仅角标计数）；通栏计数文本随 openQueue 展开到 bar/panel 方见
    openQueue()
    expect(screen.getByText(/2 项待裁决/)).toBeInTheDocument()
    expect(screen.getAllByTestId('u6-item-options')).toHaveLength(2)

    // 点第一条的忽略操作（span role=button——不与 QueueItem button 嵌套冲突）
    fireEvent.click(screen.getAllByTestId('u6-ignore-btn')[0])

    // 脱离待裁决队列 + 计数回落（badge 口径：已忽略不计入待裁决计数）
    expect(screen.getByText(/1 项待裁决/)).toBeInTheDocument()
    expect(screen.getAllByTestId('u6-item-options')).toHaveLength(1)
    // 折叠桶在场（找回入口）
    expect(screen.getByTestId('u6-ignored-bucket')).toBeInTheDocument()
    expect(screen.getByText(/已忽略 1 项/)).toBeInTheDocument()

    // store 侧：pending → ignored
    const state = mocks.store.getState() as { u6Adjudication: { byQuestionId: Record<string, { status: string }> } }
    expect(state.u6Adjudication.byQuestionId['q-1'].status).toBe('ignored')
    expect(selectPendingCount(mocks.store.getState() as never)).toBe(1)
  })

  it('找回查看：展开折叠桶 → 被忽略条目摘要只读在场（桶内无操作面）', () => {
    // 投 2 条：忽略 q-1 后 q-2 保持 pending 令中心在场——变更档 §2 修复②边界：
    // pending=0 时中心按现行逻辑退场，ignored 找回窗口为「下一次中心在场时」
    mocks.store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-1', 'q-1')))
    mocks.store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-2', 'q-2')))
    renderCenter()
    openQueue()
    fireEvent.click(screen.getAllByTestId('u6-ignore-btn')[0])

    // 展开折叠桶 → 被忽略条目只读找回在场（无操作按钮）
    fireEvent.click(screen.getByTestId('u6-ignored-toggle'))
    const bucket = screen.getByTestId('u6-ignored-bucket')
    expect(within(bucket).getAllByTestId('u6-ignored-item')).toHaveLength(1)
    expect(within(bucket).getByText(/请示 q-1/)).toBeInTheDocument()
    // 找回视图只读——桶内无忽略操作（队列中 q-2 条目的忽略操作合法在场，不断言全文档）
    expect(within(bucket).queryByTestId('u6-ignore-btn')).not.toBeInTheDocument()
  })

  it('忽略后仍可裁决其余条目（忽略不污染裁决路径）：第二条保持 pending 可提交', async () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-1', 'q-1')))
    mocks.store.dispatch(u6SignalActions.signalReceived(buildQuestionSignal('sig-2', 'q-2')))
    renderCenter()
    openQueue()
    fireEvent.click(screen.getAllByTestId('u6-ignore-btn')[0])

    // 选中 q-2（点击队列条目）→ 内嵌卡在场（可裁决）
    fireEvent.click(screen.getAllByTestId('u6-item-options')[0])
    await vi.waitFor(() => {
      expect(screen.getByTestId('u6-question-card')).toBeInTheDocument()
    })
    // 作用域收窄（器械判据修正 2026-09-25）：context_summary 在常驻条/队列条目/内嵌卡
    // 三处渲染，screen.getByText 全文档命中多元素——断言收窄到内嵌卡作用域
    expect(within(screen.getByTestId('u6-question-card')).getByText(/请示 q-2/)).toBeInTheDocument()
  })
})
