/**
 * U6 F-H 裁决中心组件测试（S4.5 T7，renderer-browser——真 store Provider 驱动，
 * 先例 AgentChat.test.tsx / GovernanceQuestionCard.test.tsx）。
 *
 * 变更文档：.trae/documents/20260901_模块6_U6真升级与裁决中心.md §7.3。
 *
 * 五条原则组件层逐条验证（slice 层见 u6Adjudication.test.ts）：
 * - ②不漏：多信号到达 → 常驻条角标计数 + 队列全量条目（含 deadline 挂起态）；
 * - ④简洁：队列条目只显示摘要 + 选项 label 序号（不展开 impact/risk）；
 * - ①双向同步：对话流内嵌卡（U6QuestionCardList）与中心面板卡同屏——一侧提交
 *   → dispatch markDecided → 两侧同帧收口；
 * - ③不留：裁决后中心条目消失（脱离 pending）；
 * - ⑤状态预判前置：deadline 已过条目被惰性 markExpired（脱离队列）；
 * - 回传路由：中心内提交经 respondToPermission（gq_ 前缀 reply 端点路径渲染层侧，
 *   updatedInput.u6 携带 question_id——§2.5 渲染卡与回传同键）。
 */
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import i18n from 'i18next'
import { I18nextProvider, initReactI18next } from 'react-i18next'
import { combineReducers, configureStore } from '@reduxjs/toolkit'
import { beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import zhCn from '@renderer/i18n/locales/zh-cn.json'
import type { U6Signal } from '@shared/agents/types'
import u6AdjudicationReducer, {
  selectPendingEntries,
  u6AdjudicationActions
} from '@renderer/store/u6Adjudication'
import u6SignalReducer, { u6SignalActions } from '@renderer/store/u6Signal'
import { U6AdjudicationCenter } from '../U6AdjudicationCenter'
import { U6QuestionCardList } from '../U6QuestionCardList'

const mocks = vi.hoisted(() => ({
  respondToPermission: vi.fn(),
  // 测试 store 引用（vi.mock 工厂运行时读取——避免拉入真实 @renderer/store 全链
  // persist/i18n/Dexie 副作用；selector 直接打到真切片 reducer 组合的根上）
  store: null as unknown as ReturnType<typeof buildStoreRef>
}))

function buildStoreRef() {
  return configureStore({
    reducer: combineReducers({ u6Signal: u6SignalReducer, u6Adjudication: u6AdjudicationReducer })
  })
}

// useAppSelector 用真 useSyncExternalStore 打到测试 store——dispatch 后组件真实
// 重渲染（①双向同步「同帧收口」断言依赖订阅机制，而非仅初始快照）
vi.mock('@renderer/store', async () => {
  const { useSyncExternalStore } = await import('react')
  return {
    useAppDispatch: () => mocks.store.dispatch,
    useAppSelector: (selector: (state: never) => unknown) =>
      selector(
        useSyncExternalStore(
          // subscribe 必须把 React 提供的 onStoreChange 传给 store——丢弃它则
          // dispatch 后组件永不重渲染（初次渲染仍正常，状态更新丢失）
          (onStoreChange: () => void) => mocks.store.subscribe(onStoreChange),
          () => mocks.store.getState()
        ) as never
      ),
    // Browser Mode 链接期兜底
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

/** E26：带到达频道戳的信号（照抄 U6QuestionCardList.test.tsx StampedSignal 先例——
 * channel_session_id 是渲染层内部元数据，非 U6Signal 契约字段）。 */
type StampedSignal = U6Signal & { channel_session_id?: string }

const stampChannel = (signal: U6Signal, channel?: string): StampedSignal => ({
  ...signal,
  ...(channel ? { channel_session_id: channel } : {})
})

const buildQuestionSignal = (
  signalId: string,
  questionId: string,
  questionOverrides: Record<string, unknown> = {}
): U6Signal => ({
  signal_id: signalId,
  signal_type: 'question_card',
  level: 'L3',
  session_id: 'ses_t7',
  parent_session_id: null,
  created_at: '2026-09-01T23:00:00+08:00',
  payload: {
    source: 'governance_submission',
    question: {
      question_id: questionId,
      session_id: 'ses_t7',
      submission_id: `sub_${questionId}`,
      context_summary: `请示 ${questionId}：是否批准本次治理动作`,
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

const renderBoth = () =>
  render(
    <I18nextProvider i18n={i18nInstance}>
      {/* 对话流内嵌列表 + 裁决中心同屏——①双向同步验证载体（store 经
          mocked useAppSelector/useAppDispatch 打到同一测试 store） */}
      <U6QuestionCardList />
      <U6AdjudicationCenter />
    </I18nextProvider>
  )

const dispatchSignal = (signal: U6Signal) => {
  mocks.store.dispatch(u6SignalActions.signalReceived(signal))
}

/**
 * 展开队列面板（E9 三级收纳后 = 两级点击 dot → bar → panel）。
 * Guardrail ⑥ 连带论证（变更档 §二风险评估）：旧「单击容器首 button 即展开」钉的是
 * 两态默认 bar 行为；三级收纳默认 dot 是 ledger/33 §二 E9 预批的任务本体，
 * 此处仅改展开动作、断言语义一律不放宽。
 */
const openQueue = () => {
  const center = screen.getByTestId('u6-adjudication-center')
  const dot = screen.queryByTestId('u6-adjudication-dot')
  if (dot) fireEvent.click(dot)
  fireEvent.click(center.querySelector('[role="status"]')!)
}

describe('U6AdjudicationCenter — F-H 五条原则（组件层）', () => {
  beforeAll(async () => {
    await i18nInstance.use(initReactI18next).init({
      lng: 'zh-CN',
      fallbackLng: 'zh-CN',
      resources: { 'zh-CN': { translation: zhCnResources } },
      interpolation: { escapeValue: false }
    })
    expect(i18nInstance.t('agent.u6.cardTitle')).toBe('治理请示')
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

  it('②不漏：多条 question_card 信号到达 → 常驻条计数 + 展开队列全量在场（含挂起态）', () => {
    dispatchSignal(buildQuestionSignal('sig-1', 'q-1'))
    dispatchSignal(buildQuestionSignal('sig-2', 'q-2', { deadline_if_any: '2099-01-01T00:00:00+08:00' }))
    dispatchSignal(buildQuestionSignal('sig-3', 'q-3'))

    renderBoth()

    // 常驻条计数（②不漏）——E9 后需先展开到 bar 态方见通栏计数文本
    openQueue()
    expect(screen.getByText(/3 项待裁决/)).toBeInTheDocument()

    // 队列全量条目在场（含 deadline 挂起态 q-2；摘要文本同时出现在队列条目与
    // 面板内嵌卡——getAllByText 计数 ≥1 即在场）
    const items = screen.getAllByTestId('u6-item-options')
    expect(items).toHaveLength(3)
    expect(screen.getAllByText(/请示 q-1/).length).toBeGreaterThanOrEqual(1)
    expect(screen.getAllByText(/请示 q-2/).length).toBeGreaterThanOrEqual(1)
    expect(screen.getAllByText(/请示 q-3/).length).toBeGreaterThanOrEqual(1)
  })

  it('④简洁：队列条目只显示摘要 + 选项 label 序号，不展开 impact/risk 详情', () => {
    dispatchSignal(buildQuestionSignal('sig-1', 'q-1'))

    renderBoth()
    openQueue()

    const options = screen.getAllByTestId('u6-item-options')[0]
    expect(options.textContent).toContain('1. 批准 q-1')
    expect(options.textContent).toContain('2. 拒绝 q-1')
    // ④红线：队列条目不出现 impact/risk 详情（详情在内嵌卡与 u6Signal 召回）
    expect(options.textContent).not.toContain('执行')
    expect(options.textContent).not.toContain('影响')
  })

  it('①双向同步 + ③不留 + 回传路由：中心面板提交 → dispatch markDecided → 对话流内嵌卡同帧收口、队列条目消失', async () => {
    dispatchSignal(buildQuestionSignal('sig-1', 'q-1'))

    renderBoth()

    // 对话流内嵌卡在场（pending）
    expect(screen.getAllByTestId('u6-question-card').length).toBeGreaterThanOrEqual(1)

    // 展开中心，面板内选中提交（选项文本在内嵌列表卡与面板卡重复——取最后一个
    // 命中即面板卡内选项；面板在 DOM 后部）
    openQueue()
    const optionLabels = screen.getAllByText('批准 q-1')
    fireEvent.click(optionLabels[optionLabels.length - 1])
    const submitButtons = screen.getAllByTestId('u6-question-submit')
    fireEvent.click(submitButtons[submitButtons.length - 1])

    // 回传路由（S4.5 T8 定稿契约）：requestId=question_id（自描述寻址键，O-3——
    // gq_ 前缀分流已废除），主进程 ipc.ts 以 updatedInput.u6 载荷分流；
    // 渲染卡与回传永远同键（question_id 与信号一致）
    await waitFor(() => {
      expect(mocks.respondToPermission).toHaveBeenCalledTimes(1)
    })
    expect(mocks.respondToPermission).toHaveBeenCalledWith(
      expect.objectContaining({
        requestId: 'q-1',
        behavior: 'allow',
        updatedInput: expect.objectContaining({
          u6: expect.objectContaining({
            question_id: 'q-1',
            source: 'governance_submission',
            submission_id: 'sub_q-1',
            decision: expect.objectContaining({ selected_option: '批准 q-1' })
          })
        })
      })
    )

    // ①双向同步 + ③不留（F4 修复后判据迁移，2026-09-05）：markDecided 后两侧
    // 同帧收敛——对话流内嵌卡脱离渲染（F4 终态不消散的逆断言）+ 中心队列/常驻条
    // 消失。旧判据「内嵌卡显示已裁决文本」钉的是 F4 缺陷行为（终态保留展示），
    // 已随 U6QuestionCardList 终态分支移除而废除；新判据更严格（两侧均不占位）。
    await waitFor(() => {
      expect(screen.queryByTestId('u6-question-card')).not.toBeInTheDocument()
      expect(screen.queryByTestId('u6-question-card-list')).not.toBeInTheDocument()
    })
    // ③不留：队列/常驻条消失（全部条目已裁决）
    await waitFor(() => {
      expect(screen.queryByText(/1 项待裁决/)).not.toBeInTheDocument()
      expect(screen.queryByTestId('u6-adjudication-center')).not.toBeInTheDocument()
    })
  })

  it('⑤状态预判前置：deadline 已过的 pending 条目被惰性收口为过期（脱离队列）', async () => {
    dispatchSignal(buildQuestionSignal('sig-expired', 'q-expired', { deadline_if_any: '2000-01-01T00:00:00+08:00' }))

    renderBoth()

    // deadline 已过 → 惰性 markExpired → 常驻条（中心）消失；内嵌卡同帧脱离渲染
    // （F4 修复后判据迁移：终态卡不再保留展示——旧「已过期」文本断言钉的是缺陷行为）
    await waitFor(() => {
      expect(screen.queryByTestId('u6-adjudication-center')).not.toBeInTheDocument()
      expect(screen.queryByTestId('u6-question-card')).not.toBeInTheDocument()
      expect(screen.queryByTestId('u6-question-card-list')).not.toBeInTheDocument()
    })
  })

  it('空队列：中心不渲染（无可裁决项时零占位）', () => {
    renderBoth()
    expect(screen.queryByTestId('u6-adjudication-center')).not.toBeInTheDocument()
    expect(screen.queryByTestId('u6-question-card-list')).not.toBeInTheDocument()
  })
})

/**
 * E9 三级收纳（T9-E.2，2026-09-28）：点（dot 小圆点带计数角标，默认收纳态不占通栏）
 * → 条（bar）→ 面板（panel），逐级可逆；退场条件随 E10 出口（pending 消散且死信桶空
 * 即整体退场）。需求源 = f13-infra-sweep/ledger/33 §二 E9 / §五 E9 判据；
 * 变更档 = .trae/documents/20260928_模块0_E9裁决中心三级收纳.md。
 * 判据：J1 默认 dot 态+角标=store 独立反查 / J2 逐级展开 dot→bar→panel /
 * J3 逐级可逆 panel→bar→dot / J4 三态互斥 / J5 死信独占态 dot 在场 /
 * J6 退场语义不变。选择器一律 scope u6-adjudication-center 容器（E.1 双渲染面陷阱）。
 */
describe('U6AdjudicationCenter — E9 三级收纳（点→条→面板，逐级可逆）', () => {
  const renderCenter = () =>
    render(
      <I18nextProvider i18n={i18nInstance}>
        <U6AdjudicationCenter />
      </I18nextProvider>
    )

  /** 三态互斥探针：返回当前在场态（结构性互斥断言的观测面）。 */
  const currentLevel = (): 'none' | 'dot' | 'bar' | 'panel' => {
    const dot = screen.queryByTestId('u6-adjudication-dot')
    const bar = screen.queryByTestId('u6-adjudication-center')?.querySelector('[role="status"]')
    const queue = screen.queryByTestId('u6-adjudication-queue')
    if (!dot && !bar && !queue) return 'none'
    if (queue) return 'panel'
    if (bar) return 'bar'
    return 'dot'
  }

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

  it('J1 默认 dot 态：小圆点 + 计数角标 = store pending 数独立反查，不占通栏', () => {
    dispatchSignal(buildQuestionSignal('sig-1', 'q-e9-1'))
    dispatchSignal(buildQuestionSignal('sig-2', 'q-e9-2'))
    dispatchSignal(buildQuestionSignal('sig-3', 'q-e9-3'))

    renderCenter()

    const dot = screen.getByTestId('u6-adjudication-dot')
    expect(dot).toBeInTheDocument()
    // 计数角标 = store pending 数（独立反查源：selectPendingEntries 直查测试 store）
    const storePendingCount = selectPendingEntries(mocks.store.getState()).length
    expect(storePendingCount).toBe(3)
    expect(dot.textContent).toContain(String(storePendingCount))
    // 不占通栏：bar（role=status 通栏条）与 queue 均不在场
    expect(screen.getByTestId('u6-adjudication-center').querySelector('[role="status"]')).toBeNull()
    expect(screen.queryByTestId('u6-adjudication-queue')).not.toBeInTheDocument()
    expect(currentLevel()).toBe('dot')
  })

  it('J1b 计数角标随 store 变更同步（dot 态新增请示 → 角标 1→2 独立反查）', async () => {
    dispatchSignal(buildQuestionSignal('sig-1', 'q-e9-1'))
    renderCenter()
    expect(screen.getByTestId('u6-adjudication-dot').textContent).toContain('1')

    dispatchSignal(buildQuestionSignal('sig-2', 'q-e9-2'))
    const storePendingCount = selectPendingEntries(mocks.store.getState()).length
    expect(storePendingCount).toBe(2)
    // dispatch 后重渲染经 useSyncExternalStore 异步刷出——waitFor 钉终态（不拍脑袋等固定时长）
    await waitFor(() => {
      expect(screen.getByTestId('u6-adjudication-dot').textContent).toContain(String(storePendingCount))
    })
  })

  it('J2/J3/J4 逐级迁移链：dot→bar→panel→bar→dot，每一环三态互斥', () => {
    dispatchSignal(buildQuestionSignal('sig-1', 'q-e9-1'))
    dispatchSignal(buildQuestionSignal('sig-2', 'q-e9-2'))

    renderCenter()
    expect(currentLevel()).toBe('dot')

    // dot → bar（点 dot 展开为通栏条；queue 尚未展开）
    fireEvent.click(screen.getByTestId('u6-adjudication-dot'))
    expect(currentLevel()).toBe('bar')
    expect(screen.queryByTestId('u6-adjudication-dot')).not.toBeInTheDocument()
    expect(screen.getByText(/2 项待裁决/)).toBeInTheDocument()

    // bar → panel（点 bar 展开队列面板）
    fireEvent.click(screen.getByTestId('u6-adjudication-center').querySelector('[role="status"]')!)
    expect(currentLevel()).toBe('panel')
    expect(screen.getByTestId('u6-adjudication-queue')).toBeInTheDocument()
    expect(screen.getAllByTestId('u6-item-options')).toHaveLength(2)

    // panel → bar（再点 bar 收回面板；逐级可逆第一级）
    fireEvent.click(screen.getByTestId('u6-adjudication-center').querySelector('[role="status"]')!)
    expect(currentLevel()).toBe('bar')
    expect(screen.queryByTestId('u6-adjudication-queue')).not.toBeInTheDocument()

    // bar → dot（收起控件回收纳态；逐级可逆第二级）
    fireEvent.click(screen.getByTestId('u6-adjudication-collapse'))
    expect(currentLevel()).toBe('dot')
    expect(screen.getByTestId('u6-adjudication-dot')).toBeInTheDocument()
    expect(screen.getByTestId('u6-adjudication-center').querySelector('[role="status"]')).toBeNull()
  })

  it('J4b panel 态 collapse 控件直接回 dot（可逆链完备：panel→dot 一步可达不破坏逐级语义）', () => {
    dispatchSignal(buildQuestionSignal('sig-1', 'q-e9-1'))

    renderCenter()
    fireEvent.click(screen.getByTestId('u6-adjudication-dot'))
    fireEvent.click(screen.getByTestId('u6-adjudication-center').querySelector('[role="status"]')!)
    expect(currentLevel()).toBe('panel')

    fireEvent.click(screen.getByTestId('u6-adjudication-collapse'))
    expect(currentLevel()).toBe('dot')
  })

  it('J5 死信独占态：pending=0 且死信>0 时 dot 在场，展开 panel 可见死信桶（E10 语义不回归）', () => {
    dispatchSignal(buildQuestionSignal('sig-1', 'q-e9-dl'))
    mocks.store.dispatch(
      u6AdjudicationActions.markSubmitDeadLetter({ question_id: 'q-e9-dl', error: 'submit returned success=false' })
    )

    renderCenter()

    // Center 以 dot 态在场（死信保持 Center 在场——E10 出口②语义）
    expect(currentLevel()).toBe('dot')
    const dot = screen.getByTestId('u6-adjudication-dot')
    expect(dot).toBeInTheDocument()

    // 逐级展开到 panel → 死信桶可见
    fireEvent.click(dot)
    expect(currentLevel()).toBe('bar')
    fireEvent.click(screen.getByTestId('u6-adjudication-center').querySelector('[role="status"]')!)
    expect(currentLevel()).toBe('panel')
    expect(screen.getByTestId('u6-deadletter-bucket')).toBeInTheDocument()
    expect(screen.getAllByTestId('u6-deadletter-item')).toHaveLength(1)
  })

  it('J6 退场：dot 态下最后一条 pending 被裁决消散 → Center 整体消失（E10 出口语义不变）', async () => {
    dispatchSignal(buildQuestionSignal('sig-1', 'q-e9-1'))

    renderCenter()
    expect(currentLevel()).toBe('dot')

    // 裁决消散（store 层 markDecided 模拟对账/内嵌卡收口——退场条件与 UI 态无关）
    mocks.store.dispatch(
      u6AdjudicationActions.markDecided({
        question_id: 'q-e9-1',
        decision: { decision: '批准 q-e9-1', selected_option: '批准 q-e9-1', comment: null }
      })
    )

    await waitFor(() => {
      expect(screen.queryByTestId('u6-adjudication-center')).not.toBeInTheDocument()
      expect(screen.queryByTestId('u6-adjudication-dot')).not.toBeInTheDocument()
    })
  })
})

/**
 * E26 会话盯守 + hidden 最小化（T9-N2 批，2026-09-29，
 * 变更档 .trae/documents/20260929_模块0_E26裁决卡盯会话与最小化.md）。
 * 三缺陷修复的组件层验证（红先证用例 = E26-1/E26-3/E26-4，改前红：全局显示/无 hide 控件）：
 * - 盯会话：传非归属 sessionId → 该会话裁决卡不渲染（退场零占位）；切回归属会话恢复在场；
 * - 无戳孤儿：channel_session_id 缺省不得当作全会话可见——进显式「未归属」桶（可见、不进会话队列；
 *   2026-11-28 Stage0 按会话隔离修复，原「无戳兼容显示」是把 bug 断言成 expected）；
 * - hidden 第四态：bar「最小化」→ 整体收起（仅恢复把手在场，不漏可达）→ 恢复回 dot；
 * - level 按 sessionId 键控：a 收起 hidden → b 初见 dot（不串扰）→ 切回 a 恢复 hidden。
 * 选择器一律 scope u6-adjudication-center 容器（E.1 run3 教训：防同 qid 双渲染面）。
 */
describe('U6AdjudicationCenter — E26 会话盯守与最小化', () => {
  const renderCenterAt = (sessionId?: string) =>
    render(
      <I18nextProvider i18n={i18nInstance}>
        <U6AdjudicationCenter sessionId={sessionId} />
      </I18nextProvider>
    )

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

  it('E26-1 盯会话：非归属 sessionId → 裁决卡不渲染（退场）；切回归属会话恢复在场', async () => {
    dispatchSignal(stampChannel(buildQuestionSignal('sig-e26-1', 'q-e26-1'), 'sess-a'))

    const { rerender } = renderCenterAt('sess-b')
    // 会话 B：A 的裁决卡不出现——当前会话无可裁决项零占位（现状缺陷①：全局钉显）
    await waitFor(() => {
      expect(screen.queryByTestId('u6-adjudication-center')).not.toBeInTheDocument()
    })

    // 切回会话 A：恢复在场（store 不漏，呈现按会话盯守）
    rerender(
      <I18nextProvider i18n={i18nInstance}>
        <U6AdjudicationCenter sessionId="sess-a" />
      </I18nextProvider>
    )
    expect(screen.getByTestId('u6-adjudication-center')).toBeInTheDocument()
    expect(screen.getByTestId('u6-adjudication-dot')).toBeInTheDocument()
  })

  it('E26-2 无戳孤儿：channel_session_id 缺省条目进未归属桶，不进入任何会话队列（不再全会话可见）', () => {
    // 无戳信号（旧持久化行 / 主路径映射缺失）——修复前被当作全体会话可见（缺陷）
    dispatchSignal(stampChannel(buildQuestionSignal('sig-e26-2', 'q-e26-2')))

    renderCenterAt('sess-b')
    // 中心仍在场：孤儿可观测（不静默吞）
    expect(screen.getByTestId('u6-adjudication-center')).toBeInTheDocument()

    // dot → bar → panel（未归属桶在队列面板内）
    fireEvent.click(screen.getByTestId('u6-adjudication-dot'))
    fireEvent.click(screen.getByTestId('u6-adjudication-center').querySelector('[role="status"]')!)

    // 未归属桶显式呈现（孤儿可见、可找回）
    expect(screen.getByTestId('u6-adjudication-orphan-bucket')).toBeInTheDocument()
    expect(screen.getByTestId('u6-adjudication-orphan-item').textContent).toContain('q-e26-2')

    // fail-closed：无戳条目不得归入当前会话队列
    expect(screen.queryAllByTestId('u6-adjudication-item')).toHaveLength(0)
  })

  it('E26-3 hidden 第四态：bar 最小化 → 整体收起仅恢复把手 → 恢复回 dot', () => {
    dispatchSignal(stampChannel(buildQuestionSignal('sig-e26-3', 'q-e26-3'), 'sess-a'))
    renderCenterAt('sess-a')

    // dot → bar
    fireEvent.click(screen.getByTestId('u6-adjudication-dot'))
    expect(screen.getByTestId('u6-adjudication-center').querySelector('[role="status"]')).toBeTruthy()

    // bar → hidden（「最小化」控件；现状缺陷②：无此能力——改前红锚点）
    fireEvent.click(screen.getByTestId('u6-adjudication-hide'))
    const center = screen.getByTestId('u6-adjudication-center')
    // 整体收起：dot/bar/queue 三态面均不在场
    expect(center.querySelector('[role="status"]')).toBeNull()
    expect(screen.queryByTestId('u6-adjudication-dot')).not.toBeInTheDocument()
    expect(screen.queryByTestId('u6-adjudication-queue')).not.toBeInTheDocument()
    // 恢复把手在场（不漏可达——hidden 不制造死路）
    expect(screen.getByTestId('u6-adjudication-restore')).toBeInTheDocument()

    // hidden → dot（恢复）
    fireEvent.click(screen.getByTestId('u6-adjudication-restore'))
    expect(screen.getByTestId('u6-adjudication-dot')).toBeInTheDocument()
  })

  it('E26-4 level 按会话键控：a 收起 hidden → b 初见 dot（不串扰）→ 切回 a 恢复 hidden', () => {
    dispatchSignal(stampChannel(buildQuestionSignal('sig-e26-4a', 'q-e26-4a'), 'sess-a'))
    dispatchSignal(stampChannel(buildQuestionSignal('sig-e26-4b', 'q-e26-4b'), 'sess-b'))

    const wrap = (sid: string) => (
      <I18nextProvider i18n={i18nInstance}>
        <U6AdjudicationCenter sessionId={sid} />
      </I18nextProvider>
    )
    const { rerender } = render(wrap('sess-a'))
    // a：dot → bar → hidden（现状缺陷③：本地 state 不按会话记忆——改前红锚点）
    fireEvent.click(screen.getByTestId('u6-adjudication-dot'))
    fireEvent.click(screen.getByTestId('u6-adjudication-hide'))
    expect(screen.getByTestId('u6-adjudication-restore')).toBeInTheDocument()

    // 切 b：初见 dot（a 的 hidden 不串扰到 b）
    rerender(wrap('sess-b'))
    expect(screen.getByTestId('u6-adjudication-dot')).toBeInTheDocument()
    expect(screen.queryByTestId('u6-adjudication-restore')).not.toBeInTheDocument()

    // 切回 a：恢复 hidden（store 键控记忆）
    rerender(wrap('sess-a'))
    expect(screen.getByTestId('u6-adjudication-restore')).toBeInTheDocument()
    expect(screen.queryByTestId('u6-adjudication-dot')).not.toBeInTheDocument()
  })
})

/**
 * F21 R11 #4（G-B1，2026-10-10）：队列面板高度口径对齐「不超过三分之一视口」——
 * QueuePanel 由固定 360px 改 min(360px, 33vh)（小窗/低分屏下 360px 可超 1/3 视口，
 * r11_u6_report.md §1.4a）。红锚：修前 computed maxHeight = 360px，在默认 720px
 * 视口（1/3 = 240px）下 >1/3 → 断言红。
 *
 * browser-only（GovernanceVisualSeparation.test.tsx jsdomSkip 同款先例）：min()
 * 计算值与 getComputedStyle 布局换算需真浏览器；jsdom 无布局（NaN）不具判据力。
 */
const jsdomSkip = typeof navigator !== 'undefined' && navigator.userAgent.includes('jsdom')

describe.skipIf(jsdomSkip)('U6AdjudicationCenter — R11 #4 队列面板口径（≤1/3 视口）', () => {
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

  it('R11-5 QueuePanel max-height = min(360px, 33vh)：computed 像素 ≤360 且 ≤1/3 视口 + 内滚', () => {
    dispatchSignal(buildQuestionSignal('sig-r11', 'q-r11'))
    renderBoth()
    openQueue()

    // 器械自检：面板 DOM 锚点命中
    const queue = screen.getByTestId('u6-adjudication-queue')
    expect(queue).toBeInTheDocument()

    const cs = getComputedStyle(queue)
    expect(cs.maxHeight).not.toBe('none')
    const px = parseFloat(cs.maxHeight)
    expect(px).toBeLessThanOrEqual(360)
    expect(px).toBeLessThanOrEqual(window.innerHeight / 3 + 1)
    expect(cs.overflowY).toBe('auto')
  })
})
