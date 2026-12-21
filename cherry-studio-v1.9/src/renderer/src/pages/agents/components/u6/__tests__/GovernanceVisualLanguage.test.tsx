/**
 * T15 治理渲染视觉区隔——cherry 对话流侧断言（S4.5 spec §三 T15 / 场③ 案③-3，
 * jsdom renderer 项目；真浏览器 computed-style 与同屏截图见同目录
 * GovernanceVisualSeparation.test.tsx，renderer-browser 项目）。
 *
 * 变更文档：.trae/documents/20260903_模块8_治理渲染视觉区隔.md。
 *
 * 判据（机械化）：
 * - 语义标记：每类治理块根元素携带 gov-block class + data-gov-block=<类型>
 *   （类型域 = 模块8 governance.ts GOV_BLOCK_TYPES，唯一真相源）；
 * - 样式断言：styled 系治理块的 CSSOM 规则含 GOV_VISUAL 琥珀金色值；
 *   U6QuestionCard（tailwind 系）的区隔关键属性为内联样式且取自 GOV_VISUAL——
 *   不依赖可被构建裁剪/测试环境剥除的 tailwind 类；
 * - 工作区负向：工作区内容代理（data-workspace-zone）不携带治理标记与治理色系；
 * - 真实数据密度：超长摘要/选项 + 多治理块并存时标记不回退、样式不失效。
 */
import { render, screen } from '@testing-library/react'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import i18n from 'i18next'
import { I18nextProvider, initReactI18next } from 'react-i18next'
import { combineReducers, configureStore } from '@reduxjs/toolkit'
import { beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import zhCn from '@renderer/i18n/locales/zh-cn.json'
import u6AdjudicationReducer from '@renderer/store/u6Adjudication'
import u6SignalReducer, { u6SignalActions } from '@renderer/store/u6Signal'
import type { U6Signal } from '@shared/agents/types'
import { MessageBlockStatus, MessageBlockType, type SubagentMessageBlock } from '@renderer/types/newMessage'
import { GOV_BLOCK_CLASS, GOV_BLOCK_TYPES, GOV_VISUAL } from '@ide-panel/governance'

import SubagentBlock from '@renderer/pages/home/Messages/Blocks/SubagentBlock'
import { AwaitingElsewhereBanner } from '../AwaitingElsewhereBanner'
import { U6AdjudicationCenter } from '../U6AdjudicationCenter'
import { U6QuestionCard } from '../U6QuestionCard'
import { U6QuestionCardList } from '../U6QuestionCardList'
import { U6SignalPresenter } from '../U6SignalPresenter'

const mocks = vi.hoisted(() => ({
  store: null as unknown as ReturnType<typeof buildStoreRef>
}))

function buildStoreRef() {
  return configureStore({
    reducer: combineReducers({ u6Signal: u6SignalReducer, u6Adjudication: u6AdjudicationReducer })
  })
}

// useAppSelector/useAppDispatch 打到测试 store（同 U6AdjudicationCenter.test.tsx 惯例）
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

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT' },
  EventEmitter: { on: vi.fn(() => vi.fn()), emit: vi.fn() }
}))

const i18nInstance = i18n.createInstance()
const zhCnResources = ((zhCn as { default?: unknown }).default ?? zhCn) as Record<string, unknown>

const questionSignal = (signalId: string, questionId: string, summary: string): U6Signal => ({
  signal_id: signalId,
  signal_type: 'question_card',
  level: 'L3',
  session_id: 'ses_t15',
  parent_session_id: null,
  created_at: '2026-09-03T10:00:00+08:00',
  payload: {
    source: 'governance_submission',
    question: {
      question_id: questionId,
      session_id: 'ses_t15',
      submission_id: `sub_${questionId}`,
      context_summary: summary,
      deadline_if_any: null,
      options: [
        { label: `批准 ${questionId}`, impact: '执行', risk: '低' },
        { label: `拒绝 ${questionId}`, impact: '维持现状', risk: '无' }
      ]
    }
  }
})

const awaitingSignal = (signalId: string, submissionId: string, sessionId: string, reason: string): U6Signal => ({
  signal_id: signalId,
  signal_type: 'awaiting_human',
  level: 'L2',
  session_id: sessionId,
  parent_session_id: null,
  created_at: '2026-09-03T10:00:01+08:00',
  payload: { state: 'enter', submission_id: submissionId, reason }
})

const governanceSignal = (signalId: string, status: string): U6Signal => ({
  signal_id: signalId,
  signal_type: 'governance_status',
  level: 'L1',
  session_id: 'ses_t15',
  parent_session_id: null,
  created_at: '2026-09-03T10:00:02+08:00',
  payload: { status, detail: 't15-visual' }
})

/** CSSOM 全文采集（styled-components insertRule 落点；jsdom 下走 cssRules）。 */
function collectCssText(): string {
  const chunks: string[] = []
  for (const style of Array.from(document.querySelectorAll('style'))) {
    chunks.push(style.textContent ?? '')
    const sheet = style.sheet
    if (!sheet) continue
    try {
      for (const rule of Array.from(sheet.cssRules)) chunks.push(rule.cssText)
    } catch {
      /* 尽力而为 */
    }
  }
  return chunks.join('\n')
}

/** 语义标记断言：元素携带 gov-block 基类 + 类型 class + data-gov-block 枚举值。 */
function expectGovBlock(el: Element, type: string) {
  expect(el.classList.contains(GOV_BLOCK_CLASS)).toBe(true)
  expect(el.classList.contains(`${GOV_BLOCK_CLASS}--${type}`)).toBe(true)
  expect(el.getAttribute('data-gov-block')).toBe(type)
  expect(GOV_BLOCK_TYPES).toContain(type)
}

/** GOV_VISUAL.accent（#rrggbb）→ DOM 归一化 rgb() 形态（jsdom 对 style 属性做归一化）。 */
const ACCENT_RGB = (() => {
  const hex = GOV_VISUAL.accent
  const r = parseInt(hex.slice(1, 3), 16)
  const g = parseInt(hex.slice(3, 5), 16)
  const b = parseInt(hex.slice(5, 7), 16)
  return `rgb(${r}, ${g}, ${b})`
})()

describe('T15 统一治理视觉语言——cherry 对话流侧', () => {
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
    Object.defineProperty(window, 'toast', {
      value: { info: vi.fn(), warning: vi.fn(), error: vi.fn() },
      configurable: true,
      writable: true
    })
  })

  it('U6QuestionCard：语义标记 + 内联治理描边/tint（tailwind 无关的区隔判据面）', () => {
    render(
      <I18nextProvider i18n={i18nInstance}>
        <U6QuestionCard
          question={{
            questionId: 'q-t15',
            source: 'governance_submission',
            sessionId: 'ses_t15',
            submissionId: 'sub_q-t15',
            requestId: null,
            contextSummary: '是否批准本次治理动作',
            deadlineIfAny: null,
            options: [{ label: '批准', impact: '执行', risk: '低' }]
          }}
        />
      </I18nextProvider>
    )

    const card = screen.getByTestId('u6-question-card')
    expectGovBlock(card, 'question-card')
    // 区隔关键属性为内联样式且取自唯一源 GOV_VISUAL（jsdom 将 hex 归一化为 rgb()）
    const styleAttr = card.getAttribute('style') ?? ''
    expect(styleAttr).toContain(ACCENT_RGB)
    expect(styleAttr).toContain(GOV_VISUAL.bg)
  })

  it('SubagentBlock（GN-004 委派块）：语义标记 + styled 规则含治理色系', () => {
    const block: SubagentMessageBlock = {
      id: 'blk-t15',
      messageId: 'msg-t15',
      type: MessageBlockType.SUBAGENT,
      createdAt: '2026-09-03T00:00:00.000Z',
      status: MessageBlockStatus.DONE,
      subagent: { name: 'GN-004', kind: 'governance' },
      ref: 'T15:审查',
      childSessionId: 'child-t15',
      task: 'GN-004 独立审查'
    }
    const { container } = render(
      <I18nextProvider i18n={i18nInstance}>
        <SubagentBlock block={block} />
      </I18nextProvider>
    )

    const root = container.querySelector('[data-gov-block="delegated-block"]')!
    expectGovBlock(root, 'delegated-block')
    expect(collectCssText()).toContain(GOV_VISUAL.border)
  })

  it('U6SignalPresenter 双条 + AwaitingElsewhereBanner + 裁决中心：治理族标记全量在场', () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-a1', 'sub_1', 'ses_t15', '等待裁决')))
    mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-a2', 'sub_2', 'ses_other', '他会话阻塞')))
    mocks.store.dispatch(u6SignalActions.signalReceived(governanceSignal('sig-g1', 'awaiting_human')))
    mocks.store.dispatch(u6SignalActions.signalReceived(questionSignal('sig-q1', 'q-1', '请示一')))

    render(
      <I18nextProvider i18n={i18nInstance}>
        <U6SignalPresenter />
        <AwaitingElsewhereBanner currentSessionId="ses_t15" />
        <U6QuestionCardList />
        <U6AdjudicationCenter />
      </I18nextProvider>
    )

    expectGovBlock(screen.getByTestId('u6-awaiting-human'), 'awaiting-human')
    expectGovBlock(screen.getByTestId('u6-governance-status'), 'governance-status')
    expectGovBlock(screen.getByTestId('u6-awaiting-elsewhere'), 'awaiting-banner')
    expectGovBlock(screen.getByTestId('u6-adjudication-center'), 'adjudication-center')
    expectGovBlock(screen.getByTestId('u6-question-card'), 'question-card')
    // styled 系治理块的 CSSOM 规则含唯一源色值
    const css = collectCssText()
    expect(css).toContain(GOV_VISUAL.bg)
    expect(css).toContain(GOV_VISUAL.border)
  })

  it('真实数据密度：超长摘要/选项 + 多治理块并存——标记不回退、截断样式在位', () => {
    const longSummary = '超长请示摘要'.repeat(60)
    const longLabel = '超长选项标签'.repeat(30)
    for (let i = 1; i <= 3; i++) {
      const signal = questionSignal(`sig-q${i}`, `q-${i}`, longSummary)
      ;(signal.payload as { question: { options: Array<{ label: string; impact: string; risk: string }> } }).question.options = [
        { label: `${longLabel}-${i}-A`, impact: '执行', risk: '低' },
        { label: `${longLabel}-${i}-B`, impact: '维持', risk: '无' }
      ]
      mocks.store.dispatch(u6SignalActions.signalReceived(signal))
    }
    mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-a1', 'sub_1', 'ses_t15', '超长等待原因'.repeat(40))))
    mocks.store.dispatch(u6SignalActions.signalReceived(governanceSignal('sig-g1', 'awaiting_human')))

    render(
      <I18nextProvider i18n={i18nInstance}>
        <U6SignalPresenter />
        <U6QuestionCardList />
        <U6AdjudicationCenter />
        {/* 工作区内容代理（普通消息）：负向断言面 */}
        <div data-workspace-zone="message" data-testid="workspace-proxy">
          普通工作区消息内容，非治理块。
        </div>
      </I18nextProvider>
    )

    // F21 R11 #4（2026-10-10 tab 单卡）：3 条 pending → 单张完整卡 + tab 条 3 枚
    // （多卡全量堆叠已被人类裁决否决；本测试契约 = 治理标记密度不回退——单卡与
    // tab 条均为治理呈现面，卡级标记断言不变）
    const cards = screen.getAllByTestId('u6-question-card')
    expect(cards).toHaveLength(1)
    expect(screen.queryAllByTestId('u6-question-list-tab')).toHaveLength(3)
    for (const card of cards) {
      expectGovBlock(card, 'question-card')
      expect(card.getAttribute('style') ?? '').toContain(ACCENT_RGB)
    }
    // 常驻条/中心标记仍在位
    expectGovBlock(screen.getByTestId('u6-awaiting-human'), 'awaiting-human')
    expectGovBlock(screen.getByTestId('u6-adjudication-center'), 'adjudication-center')
    // 长文本截断样式（ellipsis）挂载于治理块文本规则
    expect(collectCssText()).toMatch(/text-overflow:\s*ellipsis/)

    // 工作区负向：代理元素不携带治理标记、无治理内联色系
    const workspace = screen.getByTestId('workspace-proxy')
    expect(workspace.getAttribute('data-gov-block')).toBeNull()
    expect(workspace.classList.contains(GOV_BLOCK_CLASS)).toBe(false)
    expect(workspace.getAttribute('style') ?? '').not.toContain('212, 160, 23')
  })

  it('源码钉：AgentChat DelegatedRunningBar / GovPushCard 标记在位，蓝系双源清零', () => {
    const agentChatSrc = readFileSync(
      resolve(__dirname, '../../../AgentChat.tsx'),
      'utf-8'
    )
    expect(agentChatSrc).toContain('data-gov-block="delegated-running"')
    // 统一后蓝系（O-3 旧色）在 AgentChat 清零——治理运行条已收敛进琥珀金系
    expect(agentChatSrc).not.toContain('24, 144, 255')

    const messagesSrc = readFileSync(
      resolve(__dirname, '../../AgentSessionMessages.tsx'),
      'utf-8'
    )
    expect(messagesSrc).toContain('data-gov-block="governance-push"')
    expect(messagesSrc).toContain('GOV_VISUAL')
  })
})
