/**
 * f23 E5b-1（2026-10-17）：U6 决策 comment（填空/补充）穿透——三消费端组件级红先证 → 绿。
 *
 * 变更文档：.trae/documents/20261017_模块6_U6填空通道修复.md
 *
 * 断点（修前）：
 * ① U6QuestionCardList.onSubmit 丢弃 payload.decision.comment（只取 selected）；
 * ② useU6DecisionSubmit 签名无 comment、markDecided comment 硬编码 null；
 * ③ U6AdjudicationCenter.onSubmit + submitU6DecisionWithRetry thunk decision.comment
 *   硬编码 null。
 * （U6QuestionCard 默认路径 V7d 已带 comment；生产两挂载点均传 onSubmit 覆盖
 * → 实际链路 comment 断——本批即修。）
 *
 * 观测手法：全真链路（真组件 → 真 hook/thunk → 真 u6Decision → respondToPermission
 * IPC mock）双断言——① 达提交编排：updatedInput.u6.decision.comment = 输入值；
 * ② 达状态收口：store markDecided 的 decision.comment = 输入值。空输入 = null
 * （与旧行为等价的回归不变量）。
 */
import { act, fireEvent, render, renderHook, screen, waitFor } from '@testing-library/react'
import i18n from 'i18next'
import { I18nextProvider, initReactI18next } from 'react-i18next'
import { combineReducers, configureStore } from '@reduxjs/toolkit'
import { beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import zhCn from '@renderer/i18n/locales/zh-cn.json'
import type { U6Signal } from '@shared/agents/types'
import u6AdjudicationReducer from '@renderer/store/u6Adjudication'
import u6SignalReducer, { u6SignalActions } from '@renderer/store/u6Signal'
import { U6AdjudicationCenter } from '../U6AdjudicationCenter'
import { U6QuestionCardList } from '../U6QuestionCardList'
import { useU6DecisionSubmit } from '../useU6DecisionSubmit'
import type { U6QuestionData } from '../u6Decision'

const mocks = vi.hoisted(() => ({
  respondToPermission: vi.fn(),
  store: null as unknown as ReturnType<typeof buildStoreRef>
}))

function buildStoreRef() {
  return configureStore({
    reducer: combineReducers({ u6Signal: u6SignalReducer, u6Adjudication: u6AdjudicationReducer })
  })
}

// 真 useSyncExternalStore 打到测试 store——dispatch 后组件真实重渲染（同帧收口断言依赖）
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

const buildQuestionSignal = (signalId: string, questionId: string): U6Signal => ({
  signal_id: signalId,
  signal_type: 'question_card',
  level: 'L3',
  session_id: 'ses_e5b1',
  parent_session_id: null,
  created_at: '2026-10-17T16:00:00+08:00',
  payload: {
    source: 'governance_submission',
    question: {
      question_id: questionId,
      session_id: 'ses_e5b1',
      submission_id: `sub_${questionId}`,
      context_summary: `请示 ${questionId}：是否批准本次动作`,
      deadline_if_any: null,
      options: [
        { label: `批准 ${questionId}`, impact: '执行', risk: '低' },
        { label: `拒绝 ${questionId}`, impact: '维持现状', risk: '无' }
      ]
    }
  }
})

const dispatchSignal = (signal: U6Signal) => {
  mocks.store.dispatch(u6SignalActions.signalReceived(signal))
}

/** 最近一次 submitU6Decision → respondToPermission IPC 调用载荷（comment 观测面）。 */
type U6IpcCapture = {
  requestId?: string
  updatedInput?: { u6?: { decision?: { comment?: string | null } } }
}
const lastU6Call = (): U6IpcCapture => mocks.respondToPermission.mock.calls[0]?.[0] as U6IpcCapture

const i18nInstance = i18n.createInstance()
const zhCnResources = ((zhCn as { default?: unknown }).default ?? zhCn) as Record<string, unknown>

const renderList = () =>
  render(
    <I18nextProvider i18n={i18nInstance}>
      <U6QuestionCardList />
    </I18nextProvider>
  )

const renderCenter = () =>
  render(
    <I18nextProvider i18n={i18nInstance}>
      <U6AdjudicationCenter />
    </I18nextProvider>
  )

/** E9 三级收纳展开（dot → bar → panel，照抄 U6AdjudicationCenter.test.tsx 辅助）。 */
const openCenterQueue = () => {
  fireEvent.click(screen.getByTestId('u6-adjudication-dot'))
  fireEvent.click(screen.getByTestId('u6-adjudication-center').querySelector('[role="status"]')!)
}

const entryState = (questionId: string) => mocks.store.getState().u6Adjudication.byQuestionId[questionId]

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
  Object.defineProperty(window, 'api', {
    value: {
      ...(window as { api?: object }).api,
      agentTools: { respondToPermission: mocks.respondToPermission }
    },
    configurable: true,
    writable: true
  })
})

describe('E5b-1 —— 对话流内嵌卡（U6QuestionCardList 消费端）', () => {
  it('A 补充说明随提交穿透全链（修前红：comment 丢弃 → null）', async () => {
    dispatchSignal(buildQuestionSignal('sig-e5b1-list', 'q-e5b1-list'))
    renderList()

    // 器械自检（§4.13）：卡与补充说明输入位锚点命中数 > 0
    expect(screen.getByTestId('u6-question-card')).toBeInTheDocument()
    expect(screen.getByTestId('u6-question-comment')).toBeInTheDocument()

    fireEvent.click(screen.getByText('批准 q-e5b1-list'))
    fireEvent.change(screen.getByTestId('u6-question-comment'), {
      target: { value: '清单补充：先回滚再重试' }
    })
    fireEvent.click(screen.getByTestId('u6-question-submit'))

    await waitFor(() => {
      expect(mocks.respondToPermission).toHaveBeenCalledTimes(1)
    })
    // ① 达提交编排（修前红：硬编码/丢弃 → null）
    expect(lastU6Call().updatedInput?.u6?.decision?.comment).toBe('清单补充：先回滚再重试')
    // ② 达状态收口（markDecided decision.comment）
    await waitFor(() => {
      expect(entryState('q-e5b1-list')?.status).toBe('decided')
    })
    expect(entryState('q-e5b1-list')?.decision?.comment).toBe('清单补充：先回滚再重试')
  })

  it('A2 无补充说明 → comment = null（行为不变量，与旧行为等价）', async () => {
    dispatchSignal(buildQuestionSignal('sig-e5b1-list2', 'q-e5b1-list2'))
    renderList()

    fireEvent.click(screen.getByText('批准 q-e5b1-list2'))
    fireEvent.click(screen.getByTestId('u6-question-submit'))

    await waitFor(() => {
      expect(mocks.respondToPermission).toHaveBeenCalledTimes(1)
    })
    expect(lastU6Call().updatedInput?.u6?.decision?.comment).toBeNull()
  })
})

describe('E5b-1 —— 裁决中心面板卡（U6AdjudicationCenter 消费端）', () => {
  it('B 补充说明随提交穿透全链（修前红：thunk decision.comment 硬编码 null）', async () => {
    dispatchSignal(buildQuestionSignal('sig-e5b1-center', 'q-e5b1-center'))
    renderCenter()

    openCenterQueue()
    // 器械自检：面板内嵌卡 + 输入位锚点命中
    expect(screen.getByTestId('u6-question-card')).toBeInTheDocument()
    expect(screen.getByTestId('u6-question-comment')).toBeInTheDocument()

    fireEvent.click(screen.getByText('批准 q-e5b1-center'))
    fireEvent.change(screen.getByTestId('u6-question-comment'), {
      target: { value: '中心补充：缓一步再批' }
    })
    fireEvent.click(screen.getByTestId('u6-question-submit'))

    await waitFor(() => {
      expect(mocks.respondToPermission).toHaveBeenCalledTimes(1)
    })
    // ① 达提交编排（transport → submitU6Decision payload）
    expect(lastU6Call().updatedInput?.u6?.decision?.comment).toBe('中心补充：缓一步再批')
    // ② 达状态收口（thunk markDecided decision.comment）
    await waitFor(() => {
      expect(entryState('q-e5b1-center')?.status).toBe('decided')
    })
    expect(entryState('q-e5b1-center')?.decision?.comment).toBe('中心补充：缓一步再批')
  })
})

describe('E5b-1 —— 提交编排 hook（useU6DecisionSubmit 消费端）', () => {
  const hookQuestion: U6QuestionData = {
    questionId: 'q-e5b1-hook',
    source: 'governance_submission',
    sessionId: 'ses_e5b1',
    submissionId: 'sub_q-e5b1-hook',
    requestId: null,
    contextSummary: 'hook 直调请示',
    deadlineIfAny: null,
    options: []
  }

  it('C 第四参 comment 全链带值（修前红：签名无 comment → null）', async () => {
    dispatchSignal(buildQuestionSignal('sig-e5b1-hook', 'q-e5b1-hook'))
    const entry = entryState('q-e5b1-hook')
    expect(entry).toBeTruthy()

    const { result } = renderHook(() => useU6DecisionSubmit())
    let ok = false
    await act(async () => {
      ok = await result.current(hookQuestion, entry, '批准', 'hook 补充：理由')
    })

    expect(ok).toBe(true)
    expect(lastU6Call().updatedInput?.u6?.decision?.comment).toBe('hook 补充：理由')
    expect(entryState('q-e5b1-hook')?.status).toBe('decided')
    expect(entryState('q-e5b1-hook')?.decision?.comment).toBe('hook 补充：理由')
  })

  it('C2 纯空白 comment → 归一 null（行为不变量）', async () => {
    dispatchSignal(buildQuestionSignal('sig-e5b1-hook2', 'q-e5b1-hook2'))
    const entry = entryState('q-e5b1-hook2')

    const { result } = renderHook(() => useU6DecisionSubmit())
    await act(async () => {
      await result.current(
        { ...hookQuestion, questionId: 'q-e5b1-hook2', submissionId: 'sub_q-e5b1-hook2' },
        entry,
        '批准',
        '   '
      )
    })

    expect(lastU6Call().updatedInput?.u6?.decision?.comment).toBeNull()
    expect(entryState('q-e5b1-hook2')?.decision?.comment).toBeNull()
  })
})
