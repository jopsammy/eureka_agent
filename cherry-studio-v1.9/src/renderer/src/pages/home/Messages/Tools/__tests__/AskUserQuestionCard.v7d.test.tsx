/**
 * f23 V7d：question 渲染对齐（核 multiple 字段兼容 + 多选控件）——先红后绿。
 *
 * 变更文档：.trae/documents/20261017_模块6_question渲染对齐.md
 *
 * 缺陷锚（活测实锤，会话 ses_eba4ecf9dffeZ2JebcY2wwZoPD）：核 v2 question 工具输入
 * 携带 `multiple: true`（核 schema：opencode/packages/schema/src/question.ts ——
 * Prompt.multiple 可选布尔），而渲染层 AskUserQuestionItemSchema 必填
 * `multiSelect: z.boolean()` → safeParse 失败 → parse 返回 undefined → 提问卡退化
 * 为「等待」态（选项/多选控件全部不渲染）。修复 = schema 兼容（multiple 可选接受）
 * + parse 归一（multiSelect = multiple ?? multiSelect ?? false，显式 boolean）。
 *
 * 覆盖：
 * - parse 归一化：核 multiple / 旧 multiSelect / 皆缺省 → multiSelect 显式 boolean；
 * - 卡渲染：核格式 input → 选项渲染 + Checkbox 多选控件在场（非 Radio）；
 * - 单选择：未携带 multiple → Radio 控件（归一默认 false 不误升多选）。
 */
import { render, screen } from '@testing-library/react'
import i18n from 'i18next'
import { I18nextProvider, initReactI18next } from 'react-i18next'
import { beforeAll, describe, expect, it, vi } from 'vitest'

import zhCn from '@renderer/i18n/locales/zh-cn.json'
import type { NormalToolResponse } from '@renderer/types'
import { AskUserQuestionCard } from '../AskUserQuestionCard'
import { parseAskUserQuestionToolInput } from '../MessageAgentTools/types'

// 组件消费面 store mock（ToolDispatch.test.tsx 同构：request 缺失 → 以
// toolResponse.arguments 为解析源，status 'pending' 走 PendingContent 渲染路径）。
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
  cn: (...args: unknown[]) => args.filter(Boolean).join(' ')
}))

/** 核 v2 格式（活测实锤载荷形态）：multiple:true = 多选。 */
const CORE_MULTI_INPUT = {
  questions: [
    {
      question: '选哪个方案（可多选）',
      header: '多选测试',
      multiple: true,
      options: [
        { label: 'A', description: '选项甲' },
        { label: 'B', description: '选项乙' }
      ]
    }
  ]
}

const toolResponse = (args: Record<string, unknown>): NormalToolResponse =>
  ({
    tool: { name: 'AskUserQuestion' },
    arguments: args,
    response: undefined,
    status: 'pending',
    toolCallId: 'tc_v7d'
  }) as unknown as NormalToolResponse

const i18nInstance = i18n.createInstance()
const zhCnResources = ((zhCn as { default?: unknown }).default ?? zhCn) as Record<string, unknown>

const renderCard = (args: Record<string, unknown>) =>
  render(
    <I18nextProvider i18n={i18nInstance}>
      <AskUserQuestionCard toolResponse={toolResponse(args)} />
    </I18nextProvider>
  )

describe('parseAskUserQuestionToolInput — 核 multiple 兼容归一（V7d）', () => {
  beforeAll(async () => {
    await i18nInstance.use(initReactI18next).init({
      lng: 'zh-CN',
      fallbackLng: 'zh-CN',
      resources: { 'zh-CN': { translation: zhCnResources } },
      interpolation: { escapeValue: false }
    })
  })

  it('核格式 multiple:true → parse 成功且 multiSelect 归一为 true（修前红：返回 undefined）', () => {
    const parsed = parseAskUserQuestionToolInput(CORE_MULTI_INPUT)

    expect(parsed).toBeDefined()
    expect(parsed!.questions).toHaveLength(1)
    expect(parsed!.questions[0].multiSelect).toBe(true)
    expect(parsed!.questions[0].multiple).toBe(true)
    expect(parsed!.questions[0].options).toHaveLength(2)
  })

  it('核格式未携带 multiple → multiSelect 归一为 false（显式 boolean，非 undefined）', () => {
    const parsed = parseAskUserQuestionToolInput({
      questions: [{ question: '单选问题', header: '单选', options: [{ label: 'A' }, { label: 'B' }] }]
    })

    expect(parsed).toBeDefined()
    expect(parsed!.questions[0].multiSelect).toBe(false)
  })

  it('旧形态 multiSelect:true 仍兼容（归一保持 true）', () => {
    const parsed = parseAskUserQuestionToolInput({
      questions: [{ question: '旧形态', header: '旧', multiSelect: true, options: [{ label: 'A' }] }]
    })

    expect(parsed).toBeDefined()
    expect(parsed!.questions[0].multiSelect).toBe(true)
  })
})

describe('AskUserQuestionCard — 核格式渲染路径（V7d）', () => {
  it('核 multiple:true → 选项渲染 + Checkbox 多选控件在场（修前红：等待态无选项）', () => {
    renderCard(CORE_MULTI_INPUT)

    // 器械自检：问题与选项锚点命中（修前红锚——等待态时以下 getByText 直接抛）
    expect(screen.getByText('选哪个方案（可多选）')).toBeInTheDocument()
    expect(screen.getByText('A')).toBeInTheDocument()
    expect(screen.getByText('B')).toBeInTheDocument()
    expect(screen.getByText('多选')).toBeInTheDocument()

    // 多选控件：A/B + 「其他」= 3 个 Checkbox；单选 Radio 控件不得出现
    expect(screen.getAllByRole('checkbox')).toHaveLength(3)
    expect(screen.queryAllByRole('radio')).toHaveLength(0)
  })

  it('未携带 multiple（单选）→ Radio 控件（归一 false 不误升多选）', () => {
    renderCard({
      questions: [{ question: '单选问题', header: '单选', options: [{ label: 'A' }, { label: 'B' }] }]
    })

    expect(screen.getByText('单选问题')).toBeInTheDocument()
    expect(screen.queryAllByRole('checkbox')).toHaveLength(0)
    expect(screen.getAllByRole('radio')).toHaveLength(3)
  })
})
