/**
 * U6 请示卡组件测试（S4.5 T7，renderer-browser——antd/styled-components 真渲染，
 * 先例 GovernanceQuestionCard.test.tsx）。
 *
 * 变更文档：.trae/documents/20260901_模块6_U6真升级与裁决中心.md §7.2b。
 *
 * 覆盖（E2/E3 承接 + §2.5 回传载荷合同）：
 * - 渲染选择题界面：context_summary + 2-4 选项（label/impact/risk）+ 来源 Tag；
 * - 未选禁用提交；选中提交 → onSubmit 收到 question_id 回传载荷
 *   （question_id 与信号同键 + UserDecision 结构——渲染卡与回传永远同键）；
 * - decided 收口态：显示所选裁决、无提交按钮（entry 状态驱动）；
 * - expired 态：标记过期、不可交互。
 * 组件 props 驱动（不依赖 store hooks）——数据源合同即测试对象。
 */
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import i18n from 'i18next'
import { I18nextProvider, initReactI18next } from 'react-i18next'
import { beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import zhCn from '@renderer/i18n/locales/zh-cn.json'
import type { U6AdjudicationEntry } from '@renderer/store/u6Adjudication'
import { U6QuestionCard } from '../U6QuestionCard'
import type { U6QuestionData } from '../u6Decision'

const mocks = vi.hoisted(() => ({
  onSubmit: vi.fn(),
  toastError: vi.fn(),
  requestJump: vi.fn()
}))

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

// F21 R11 #5：contextSummary 路径段复用 ClickableFilePath（点击走 IDE 打开主链
// requestJump）。mock 面 = ClickableFilePath 真实链的具名导出消费集：
// '@ide-panel'（idePanelStore——isHostActive 命中即不走 window.api 降级）、
// useExternalApps（外部编辑器列表，空 = 无下拉附加项）、@iconify/react（文件图标，
// 离线环境不加载图标集）。
vi.mock('@ide-panel', () => ({
  idePanelStore: {
    isHostActive: () => true,
    requestJump: (payload: unknown) => mocks.requestJump(payload)
  }
}))

vi.mock('@renderer/hooks/useExternalApps', () => ({
  useExternalApps: () => ({ data: [] })
}))

vi.mock('@iconify/react', () => ({
  Icon: () => null
}))

const QUESTION_ID = 'q-t7-card-001'

const buildQuestion = (): U6QuestionData => ({
  questionId: QUESTION_ID,
  source: 'governance_submission',
  sessionId: 'ses_t7',
  submissionId: 'sub_t7_001',
  requestId: null,
  contextSummary: '治理上交请示：是否批准直调治理代理处理本次越权写入',
  deadlineIfAny: null,
  options: [
    { label: '批准（交由 Homura 处理）', impact: '直调治理代理执行', risk: '低' },
    { label: '拒绝并告知理由', impact: '软拒绝并回传理由', risk: '无' }
  ]
})

const buildEntry = (status: U6AdjudicationEntry['status'] = 'pending'): U6AdjudicationEntry => ({
  question_id: QUESTION_ID,
  signal_id: 'sig-t7-001',
  status,
  source: 'governance_submission',
  context_summary: '治理上交请示',
  optionLabels: ['批准（交由 Homura 处理）', '拒绝并告知理由'],
  deadline_if_any: null,
  created_at: '2026-09-01T23:00:00+08:00',
  ...(status === 'decided'
    ? {
        decided_at: '2026-09-01T23:01:00+08:00',
        decision: { decision: '批准', selected_option: '批准（交由 Homura 处理）', comment: null }
      }
    : {})
})

const i18nInstance = i18n.createInstance()
const zhCnResources = ((zhCn as { default?: unknown }).default ?? zhCn) as Record<string, unknown>

const renderCard = (question: U6QuestionData, entry?: U6AdjudicationEntry) =>
  render(
    <I18nextProvider i18n={i18nInstance}>
      <U6QuestionCard question={question} entry={entry} onSubmit={mocks.onSubmit} />
    </I18nextProvider>
  )

describe('U6QuestionCard（S4.5 T7 请示卡）', () => {
  beforeAll(async () => {
    await i18nInstance.use(initReactI18next).init({
      lng: 'zh-CN',
      fallbackLng: 'zh-CN',
      resources: { 'zh-CN': { translation: zhCnResources } },
      interpolation: { escapeValue: false }
    })
    expect(i18nInstance.t('agent.u6.submit')).toBe('提交')
  })

  beforeEach(() => {
    mocks.onSubmit.mockReset().mockResolvedValue(undefined)
    mocks.toastError.mockClear()
    Object.defineProperty(window, 'toast', {
      value: { error: mocks.toastError },
      configurable: true,
      writable: true
    })
  })

  it('渲染选择题界面：标题 + 来源 Tag + context_summary + 选项（label/impact/risk）', () => {
    renderCard(buildQuestion(), buildEntry())

    expect(screen.getByText('治理请示')).toBeInTheDocument()
    expect(screen.getByText('治理上交')).toBeInTheDocument()
    expect(screen.getByText('治理上交请示：是否批准直调治理代理处理本次越权写入')).toBeInTheDocument()
    expect(screen.getByText('批准（交由 Homura 处理）')).toBeInTheDocument()
    expect(screen.getByText('拒绝并告知理由')).toBeInTheDocument()
    // E2/E3：选项详情（影响/风险）在场
    expect(screen.getByText(/直调治理代理执行/)).toBeInTheDocument()
    expect(screen.getByText(/软拒绝并回传理由/)).toBeInTheDocument()
    expect(screen.getByTestId('u6-question-card')).toHaveAttribute('data-question-id', QUESTION_ID)
  })

  it('未选禁用提交；选中后提交 → onSubmit 收到 question_id 回传载荷（§2.5 同键）', async () => {
    renderCard(buildQuestion(), buildEntry())

    const submit = screen.getByTestId('u6-question-submit')
    expect(submit).toBeDisabled()

    fireEvent.click(screen.getByText('批准（交由 Homura 处理）'))
    expect(submit).toBeEnabled()
    fireEvent.click(submit)

    await waitFor(() => {
      expect(mocks.onSubmit).toHaveBeenCalledTimes(1)
    })
    // 渲染卡与回传永远同键：载荷 question_id 与信号 question_id 一致 + UserDecision 结构
    expect(mocks.onSubmit).toHaveBeenCalledWith({
      question_id: QUESTION_ID,
      source: 'governance_submission',
      submission_id: 'sub_t7_001',
      request_id: null,
      session_id: 'ses_t7',
      decision: {
        decision: '批准（交由 Homura 处理）',
        selected_option: '批准（交由 Homura 处理）',
        comment: null
      }
    })
  })

  it('decided 收口态：显示所选裁决，无提交按钮', () => {
    renderCard(buildQuestion(), buildEntry('decided'))

    expect(screen.getByText('已裁决')).toBeInTheDocument()
    expect(screen.getByText('批准（交由 Homura 处理）')).toBeInTheDocument()
    expect(screen.queryByTestId('u6-question-submit')).not.toBeInTheDocument()
  })

  it('expired 态：标记过期且不可交互', () => {
    renderCard(buildQuestion(), buildEntry('expired'))

    expect(screen.getByText('已过期')).toBeInTheDocument()
    expect(screen.queryByTestId('u6-question-submit')).not.toBeInTheDocument()
  })

  it('提交失败：toast 报错且条目不翻转（onSubmit 抛错不上浮崩溃）', async () => {
    mocks.onSubmit.mockRejectedValue(new Error('rejected'))
    renderCard(buildQuestion(), buildEntry())

    fireEvent.click(screen.getByText('批准（交由 Homura 处理）'))
    fireEvent.click(screen.getByTestId('u6-question-submit'))

    await waitFor(() => {
      expect(mocks.toastError).toHaveBeenCalled()
    })
  })
})

/**
 * F21 R11 #5（G-B1，2026-10-10 人类裁决）：裁决文案中明确指向文件的路径可点 →
 * 复用主链（IDE 打开）。识别口径 = 仅绝对路径（盘符 X:\ / X:/ 或 / 开头）；
 * 反引号/引号包裹优先（剥壳取内文）；相对路径不识别（requestJump 会 reveal
 * missing——[V]-5 后续项，见 r11_u6_report.md §2.3）。
 * 红锚：修前 contextSummary 为纯文本节点（U6QuestionCard.tsx:119-120）→
 * getByRole('link') 抛「找不到」→ 红。
 */
describe('U6QuestionCard — R11 #5 裁决文案路径可点（复用 ClickableFilePath 主链）', () => {
  const WIN_PATH = 'D:\\eureka_agent\\modules\\模块0_核适配层\\README.md'

  beforeEach(() => {
    mocks.requestJump.mockClear()
  })

  /** link 查询 scope 到 summary 容器（防卡外 role=link 元素混入计数）。 */
  const linksInSummary = () => within(screen.getByTestId('u6-question-summary')).queryAllByRole('link')

  it('反引号包裹的绝对路径 → 可点元素 + 点击走 requestJump（IDE 打开主链）', () => {
    const q = { ...buildQuestion(), contextSummary: `请审阅 \`${WIN_PATH}\` 后裁决` }
    renderCard(q, buildEntry())

    // 修前红锚：纯文本无 role=link 元素
    const links = linksInSummary()
    expect(links).toHaveLength(1)
    expect(links[0].textContent).toContain('README.md')
    fireEvent.click(links[0])
    expect(mocks.requestJump).toHaveBeenCalledWith({ path: WIN_PATH, source: 'chat_ref' })
  })

  it('裸绝对路径（无包裹）同样可点', () => {
    const q = { ...buildQuestion(), contextSummary: `对照 ${WIN_PATH} 与账本记录` }
    renderCard(q, buildEntry())

    const links = linksInSummary()
    expect(links).toHaveLength(1)
    fireEvent.click(links[0])
    expect(mocks.requestJump).toHaveBeenCalledWith({ path: WIN_PATH, source: 'chat_ref' })
  })

  it('Unix 绝对路径可点；相对路径不误报（summary 内唯一 link = Unix 路径）', () => {
    const q = {
      ...buildQuestion(),
      contextSummary: '见 /d/eureka_agent/sandbox/y.md 与 public/schema/a.json（相对不识别）'
    }
    renderCard(q, buildEntry())

    const links = linksInSummary()
    expect(links).toHaveLength(1)
    fireEvent.click(links[0])
    expect(mocks.requestJump).toHaveBeenCalledWith({ path: '/d/eureka_agent/sandbox/y.md', source: 'chat_ref' })
  })

  it('无路径文本整体保留（分割渲染不拆坏既有纯文本呈现）', () => {
    renderCard(buildQuestion(), buildEntry())

    expect(linksInSummary()).toHaveLength(0)
    expect(
      screen.getByText('治理上交请示：是否批准直调治理代理处理本次越权写入')
    ).toBeInTheDocument()
  })
})

/**
 * f23 V7d（2026-10-17）：补充说明输入位（comment 接线）——先红后绿。
 *
 * 变更文档：.trae/documents/20261017_模块6_question渲染对齐.md
 *
 * 链路已支持：buildU6DecisionPayload(question, selected, comment) /
 * submitU6Decision(question, selected, comment) → U6UserDecisionPayload.comment；
 * 本批仅补 UI 输入位 + 提交接线（修前红：无 u6-question-comment 锚点，且载荷
 * comment 恒 null）。空串/纯空白 → 归一为 null。
 */
describe('U6QuestionCard — V7d 补充说明输入位（comment 接线）', () => {
  beforeEach(() => {
    mocks.onSubmit.mockReset().mockResolvedValue(undefined)
  })

  it('渲染补充说明输入位（选项列表与提交钮之间；修前红：锚点不存在）', () => {
    renderCard(buildQuestion(), buildEntry())

    expect(screen.getByTestId('u6-question-comment')).toBeInTheDocument()
  })

  it('输入补充后提交 → payload decision.comment = 输入值', async () => {
    renderCard(buildQuestion(), buildEntry())

    fireEvent.click(screen.getByText('批准（交由 Homura 处理）'))
    fireEvent.change(screen.getByTestId('u6-question-comment'), { target: { value: '注意回滚路径' } })
    fireEvent.click(screen.getByTestId('u6-question-submit'))

    await waitFor(() => {
      expect(mocks.onSubmit).toHaveBeenCalledTimes(1)
    })
    expect(mocks.onSubmit).toHaveBeenCalledWith({
      question_id: QUESTION_ID,
      source: 'governance_submission',
      submission_id: 'sub_t7_001',
      request_id: null,
      session_id: 'ses_t7',
      decision: {
        decision: '批准（交由 Homura 处理）',
        selected_option: '批准（交由 Homura 处理）',
        comment: '注意回滚路径'
      }
    })
  })

  it('空白补充（仅空格）→ comment 归一为 null（空串语义）', async () => {
    renderCard(buildQuestion(), buildEntry())

    fireEvent.click(screen.getByText('批准（交由 Homura 处理）'))
    fireEvent.change(screen.getByTestId('u6-question-comment'), { target: { value: '   ' } })
    fireEvent.click(screen.getByTestId('u6-question-submit'))

    await waitFor(() => {
      expect(mocks.onSubmit).toHaveBeenCalledTimes(1)
    })
    expect(mocks.onSubmit).toHaveBeenCalledWith(
      expect.objectContaining({ decision: expect.objectContaining({ comment: null }) })
    )
  })
})
