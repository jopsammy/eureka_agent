/**
 * f23 E5b-3（2026-10-17）：核原生 question 卡接通 4c——渲染层（先红后绿）。
 *
 * 变更文档：.trae/documents/20261017_模块0_U0契约回传载荷扩展.md
 * 设计正本：.trae/specs/f23-ac-paradigm-migration/ledger/e5b_4c_design.md §3.2 Step 4。
 *
 * 覆盖（设计 §3.3 通道 A 红先证点 5/6）：
 * 5. `question` 工具名 → 核原生卡分派（非 UnknownToolRenderer）；提交载荷含 string[][]；
 * 6. 多选选中集合 + 自定义文本 → 答案数组逐题正确（按题序）。
 * 附加（人类 2026-10-17 裁决「拒绝与稍后双出口」）：
 * - 「拒绝回答」→ kernelQuestion.reject 载荷（无 answers 也可提交）；
 * - 「稍后处理」→ 不发回传、本地折叠待答态、点击可再展开；
 * - 双出口按钮仅核原生卡语境（旧 AskUserQuestion 路径零变化——回归不变量）。
 */
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import i18n from 'i18next'
import type { ReactElement } from 'react'
import { I18nextProvider, initReactI18next } from 'react-i18next'
import { beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import zhCn from '@renderer/i18n/locales/zh-cn.json'
import type { NormalToolResponse } from '@renderer/types'
import { AskUserQuestionCard } from '../AskUserQuestionCard'
import { MessageAgentTools } from '../MessageAgentTools'

const mocks = vi.hoisted(() => ({
  respondToPermission: vi.fn()
}))

// 组件消费面 store mock（V7d / ToolDispatch 同构：无 request → 解析源 = toolResponse.arguments）
vi.mock('@renderer/store', async () => {
  const { useSyncExternalStore } = await import('react')
  const state = { toolPermissions: { requests: {}, resolvedInputs: {} } }
  const listeners = new Set<() => void>()
  return {
    useAppDispatch: () => () => {},
    useAppSelector: (selector: (s: never) => unknown) =>
      selector(useSyncExternalStore(() => () => {}, () => state) as never),
    useAppStore: () => ({
      getState: () => state,
      subscribe: (l: () => void) => {
        listeners.add(l)
        return () => listeners.delete(l)
      }
    }),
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

vi.mock('@renderer/utils', () => ({
  cn: (...args: unknown[]) => args.filter(Boolean).join(' '),
  // §4.8 mock 导出面完整：下游真实链导入 uuid（utils/index.ts L58），缺失即 ESM 链接期炸
  uuid: () => 'test-uuid-e5b3'
}))

const i18nInstance = i18n.createInstance()
const zhCnResources = ((zhCn as { default?: unknown }).default ?? zhCn) as Record<string, unknown>

const renderEl = (el: ReactElement) => render(<I18nextProvider i18n={i18nInstance}>{el}</I18nextProvider>)

const toolResponse = (name: string, args: Record<string, unknown>, status = 'pending'): NormalToolResponse =>
  ({
    tool: { name },
    arguments: args,
    response: undefined,
    status,
    toolCallId: 'tc_e5b3'
  }) as unknown as NormalToolResponse

/** 核原生 question 工具参数（核 v2 格式：multiple 字段；V7d 归一已就绪）。 */
const Q_MULTI = {
  question: '选哪个方案（可多选）',
  header: '多选测试',
  multiple: true,
  options: [
    { label: 'A', description: '选项甲' },
    { label: 'B', description: '选项乙' }
  ]
}
const Q_SINGLE = {
  question: '选哪个方案',
  header: '单选',
  options: [{ label: 'A' }, { label: 'B' }]
}
const Q_SECOND = {
  question: '补充说明',
  header: '填空',
  options: [{ label: 'X' }, { label: 'Y' }]
}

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
  Object.defineProperty(window, 'api', {
    value: {
      ...(window as { api?: object }).api,
      agentTools: { respondToPermission: mocks.respondToPermission }
    },
    configurable: true,
    writable: true
  })
})

describe('E5b-3 渲染层分派（设计红点 5）', () => {
  it('question 工具名 → 核原生卡分派（非 UnknownToolRenderer；修前红：落通用 JSON 块）', () => {
    renderEl(<MessageAgentTools toolResponse={toolResponse('question', { questions: [Q_SINGLE] })} />)

    // 卡在场：问题文本 + 单选控件
    expect(screen.getByText('选哪个方案')).toBeInTheDocument()
    expect(screen.getAllByRole('radio').length).toBeGreaterThanOrEqual(2)
    // 非 UnknownToolRenderer：未知工具头会渲染工具名文本 'question'（精确匹配）
    expect(screen.queryByText('question')).toBeNull()
  })
})

describe('E5b-3 提交载荷（设计红点 5/6）', () => {
  it('多选集合 + 自定义文本 + 两题 → answers 逐题数组 string[][]（修前红：载荷为记录对象无 kernelQuestion）', async () => {
    renderEl(<AskUserQuestionCard toolResponse={toolResponse('question', { questions: [Q_MULTI, Q_SECOND] })} />)

    // 器械自检：卡与选项锚点命中
    expect(screen.getByText('选哪个方案（可多选）')).toBeInTheDocument()

    // Q1：多选 A + B + 自定义文本
    fireEvent.click(screen.getByText('A'))
    fireEvent.click(screen.getByText('B'))
    fireEvent.click(screen.getByText('其他'))
    fireEvent.change(screen.getByPlaceholderText('输入您的回答...'), { target: { value: '自定义C' } })
    fireEvent.click(screen.getByText('下一个'))

    // Q2：单选 X
    fireEvent.click(screen.getByText('X'))
    fireEvent.click(screen.getByText('提交'))

    await waitFor(() => {
      expect(mocks.respondToPermission).toHaveBeenCalledTimes(1)
    })
    const payload = mocks.respondToPermission.mock.calls[0][0] as {
      requestId?: string
      updatedInput?: { kernelQuestion?: unknown }
    }
    expect(payload.requestId).toBe('tc_e5b3')
    expect(payload.updatedInput?.kernelQuestion).toEqual({ answers: [['A', 'B', '自定义C'], ['X']] })
  })
})

describe('E5b-3 双出口（拒绝 / 稍后；人类 2026-10-17 裁决）', () => {
  it('双出口按钮仅核原生卡语境（旧 AskUserQuestion 路径零变化——回归不变量）', () => {
    const first = renderEl(
      <AskUserQuestionCard toolResponse={toolResponse('question', { questions: [Q_SINGLE] })} />
    )
    expect(screen.getByTestId('ask-question-reject')).toBeInTheDocument()
    expect(screen.getByTestId('ask-question-defer')).toBeInTheDocument()
    first.unmount()

    renderEl(<AskUserQuestionCard toolResponse={toolResponse('AskUserQuestion', { questions: [Q_SINGLE] })} />)
    expect(screen.queryByTestId('ask-question-reject')).toBeNull()
    expect(screen.queryByTestId('ask-question-defer')).toBeNull()
  })

  it('拒绝回答 → kernelQuestion.reject 载荷（无 answers 也可提交；成功后面呈已拒绝态）', async () => {
    renderEl(<AskUserQuestionCard toolResponse={toolResponse('question', { questions: [Q_SINGLE] })} />)

    fireEvent.click(screen.getByTestId('ask-question-reject'))

    await waitFor(() => {
      expect(mocks.respondToPermission).toHaveBeenCalledTimes(1)
    })
    const payload = mocks.respondToPermission.mock.calls[0][0] as {
      requestId?: string
      behavior?: string
      updatedInput?: { kernelQuestion?: unknown }
    }
    expect(payload.requestId).toBe('tc_e5b3')
    expect(payload.behavior).toBe('deny')
    expect(payload.updatedInput?.kernelQuestion).toEqual({ reject: true })
    await waitFor(() => {
      expect(screen.getByTestId('ask-question-rejected')).toBeInTheDocument()
    })
  })

  it('稍后处理 → 不发回传、本地折叠待答态、点击可再展开', () => {
    renderEl(<AskUserQuestionCard toolResponse={toolResponse('question', { questions: [Q_SINGLE] })} />)

    fireEvent.click(screen.getByTestId('ask-question-defer'))

    // 不发回传
    expect(mocks.respondToPermission).not.toHaveBeenCalled()
    // 折叠待答态：问题表单隐藏、deferred 条在场
    expect(screen.queryByText('选哪个方案')).toBeNull()
    const bar = screen.getByTestId('ask-question-deferred')
    expect(bar).toBeInTheDocument()
    // 可再展开
    fireEvent.click(bar)
    expect(screen.getByText('选哪个方案')).toBeInTheDocument()
  })
})

// 2026-12-10：question 历史回填待答态修复 —— 渲染层待答判定容错。
// 缺陷：切回/刷新走核快照回填后卡进入完成态（无选项、无提交钮）。修复后 kernel
// question 在 status ∈ {'pending','running'} 且无已提交答案时按待答渲染。
// 变更档：.trae/documents/20261210_模块0_question历史回填待答态修复.md
describe('2026-12-10 question 待答态容错（running）', () => {
  it('kernel question + status=running + 无已答 ⇒ 渲染选项与提交按钮（先红：修前判完成态）', () => {
    renderEl(<AskUserQuestionCard toolResponse={toolResponse('question', { questions: [Q_SINGLE] }, 'running')} />)

    // 器械自检：问题文本与选项锚点命中（非完成态）
    expect(screen.getByText('选哪个方案')).toBeInTheDocument()
    expect(screen.getAllByRole('radio').length).toBeGreaterThanOrEqual(2)
    // 单选单题：提交按钮在场（isPending && isLastQuestion）
    expect(screen.getByText('提交')).toBeInTheDocument()
  })

  it('kernel question + status=running ⇒ 双出口（拒绝/稍后）在场（待答态）', () => {
    renderEl(<AskUserQuestionCard toolResponse={toolResponse('question', { questions: [Q_SINGLE] }, 'running')} />)
    expect(screen.getByTestId('ask-question-reject')).toBeInTheDocument()
    expect(screen.getByTestId('ask-question-defer')).toBeInTheDocument()
  })

  it('回归：已答 question（status=completed + answers）⇒ 完成态无提交按钮', () => {
    const answered = { questions: [Q_SINGLE], answers: { '选哪个方案': 'A' } }
    renderEl(<AskUserQuestionCard toolResponse={toolResponse('question', answered, 'completed')} />)
    expect(screen.queryByText('提交')).toBeNull()
  })
})
