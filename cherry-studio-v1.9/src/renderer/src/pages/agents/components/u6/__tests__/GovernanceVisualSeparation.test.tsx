/**
 * T15 治理渲染视觉区隔——cherry 对话流侧真浏览器同屏断言（renderer-browser 项目；
 * jsdom 下整体 skip——computed style 须真级联）。
 *
 * 变更文档：.trae/documents/20260903_模块8_治理渲染视觉区隔.md。
 *
 * 判据（场③ 案③-3「治理渲染与工作区视觉区隔生效」机械化等价）：
 * - 治理族（请示卡/裁决中心+角标/委派块/awaiting 双条/重喂横幅）与工作区内容
 *   代理同屏渲染，computed style 断色域：治理块 = GOV_VISUAL 琥珀金系
 *   （rgba(212, 160, 23, …)），工作区 = 中性色，两者严格不等；
 * - 真实数据密度（超长摘要 + 多治理块并存）下 computed 色域不回退；
 * - 截图证据落盘 test_reports/frontend_gate_T15_20260903/（同屏可区分帧）。
 */
import { render, screen, waitFor } from '@testing-library/react'
import i18n from 'i18next'
import { I18nextProvider, initReactI18next } from 'react-i18next'
import { combineReducers, configureStore } from '@reduxjs/toolkit'
import { beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import zhCn from '@renderer/i18n/locales/zh-cn.json'
import u6AdjudicationReducer from '@renderer/store/u6Adjudication'
import u6SignalReducer, { u6SignalActions } from '@renderer/store/u6Signal'
import type { U6Signal } from '@shared/agents/types'
import { MessageBlockStatus, MessageBlockType, type SubagentMessageBlock } from '@renderer/types/newMessage'
import { GOV_BLOCK_CLASS } from '@ide-panel/governance'

import SubagentBlock from '@renderer/pages/home/Messages/Blocks/SubagentBlock'
import { AwaitingElsewhereBanner } from '../AwaitingElsewhereBanner'
import { U6AdjudicationCenter } from '../U6AdjudicationCenter'
import { U6QuestionCardList } from '../U6QuestionCardList'
import { U6SignalPresenter } from '../U6SignalPresenter'

// jsdom（renderer 项目全 glob 纳入本文件）无真级联——仅 renderer-browser 真执行
const jsdomSkip = typeof navigator !== 'undefined' && navigator.userAgent.includes('jsdom')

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

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT' },
  EventEmitter: { on: vi.fn(() => vi.fn()), emit: vi.fn() }
}))

const i18nInstance = i18n.createInstance()
const zhCnResources = ((zhCn as { default?: unknown }).default ?? zhCn) as Record<string, unknown>

const longSummary = '超长请示摘要——真实数据密度场景'.repeat(20)

const questionSignal = (signalId: string, questionId: string): U6Signal => ({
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
      context_summary: `${longSummary}（${questionId}）`,
      deadline_if_any: null,
      options: [
        { label: `批准 ${questionId}（超长选项标签 `.padEnd(80, '长') + '）', impact: '执行', risk: '低' },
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
  payload: { status, detail: 't15-separation' }
})

const delegatedBlock: SubagentMessageBlock = {
  id: 'blk-t15',
  messageId: 'msg-t15',
  type: MessageBlockType.SUBAGENT,
  createdAt: '2026-09-03T00:00:00.000Z',
  status: MessageBlockStatus.DONE,
  subagent: { name: 'GN-004', kind: 'governance' },
  ref: 'T15:审查',
  childSessionId: 'child-t15',
  task: 'GN-004 独立审查结论',
  decision: '审查通过：治理渲染视觉区隔生效'
}

function dispatchDensitySignals() {
  mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-a1', 'sub_1', 'ses_t15', '等待人类裁决——超长原因'.repeat(10))))
  mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-a2', 'sub_2', 'ses_other', '他会话仍在阻塞')))
  mocks.store.dispatch(u6SignalActions.signalReceived(governanceSignal('sig-g1', 'awaiting_human')))
  for (let i = 1; i <= 2; i++) {
    mocks.store.dispatch(u6SignalActions.signalReceived(questionSignal(`sig-q${i}`, `q-${i}`)))
  }
}

describe.skipIf(jsdomSkip)('T15 治理视觉区隔——真浏览器同屏 computed style 断言', () => {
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

  it('治理块与工作区同屏：色域严格可分 + 密度不回退 + 截图证据落盘', async () => {
    dispatchDensitySignals()

    render(
      <I18nextProvider i18n={i18nInstance}>
        <div style={{ width: 720, padding: 12, background: 'var(--color-background, #1f1f1f)' }}>
          {/* 治理族同屏（真实数据密度：长文本 + 多块并存） */}
          <AwaitingElsewhereBanner currentSessionId="ses_t15" />
          <SubagentBlock block={delegatedBlock} />
          <U6SignalPresenter />
          <U6QuestionCardList />
          <U6AdjudicationCenter />
          {/* 工作区内容代理（普通消息流条目——中性色，零治理标记） */}
          <div data-workspace-zone="message" data-testid="workspace-proxy" style={{ padding: 12, color: '#cccccc' }}>
            普通工作区消息：这是一条普通的助手回复，包含代码说明与常规文本，不属于治理块。
          </div>
        </div>
      </I18nextProvider>
    )

    // 治理族标记全量在场
    const govRoots: Array<[string, string]> = [
      ['u6-awaiting-elsewhere', 'awaiting-banner'],
      ['u6-awaiting-human', 'awaiting-human'],
      ['u6-governance-status', 'governance-status'],
      ['u6-adjudication-center', 'adjudication-center']
    ]
    for (const [testid, type] of govRoots) {
      const el = screen.getByTestId(testid)
      expect(el.getAttribute('data-gov-block')).toBe(type)
      expect(el.classList.contains(GOV_BLOCK_CLASS)).toBe(true)
    }
    // F21 R11 #4（2026-10-10 tab 单卡）：2 条 pending → 单张完整卡（默认最新）+
    // tab 条 2 枚（多卡全量堆叠已被人类裁决否决；本测试契约 = 色域区隔，密度
    // 断言随形态对齐——改前 toHaveLength(2) 钉的是被否决的堆叠行为）
    expect(screen.getAllByTestId('u6-question-card')).toHaveLength(1)
    expect(screen.queryAllByTestId('u6-question-list-tab')).toHaveLength(2)
    expect(document.querySelector('[data-gov-block="delegated-block"]')).not.toBeNull()

    // computed 色域断言：治理块 = 琥珀金系；工作区代理 = 非治理色；两者严格不等
    const workspace = screen.getByTestId('workspace-proxy')
    const workspaceBg = getComputedStyle(workspace).backgroundColor
    expect(workspaceBg).not.toContain('212, 160, 23')

    for (const [testid] of govRoots) {
      const el = screen.getByTestId(testid)
      // 治理块自身或其首个 styled 子条承担色域——取元素树上首个 computed 含治理色者
      const probe = el.querySelector('[class]') ?? el
      const bg = getComputedStyle(el).backgroundColor
      const probeBg = getComputedStyle(probe).backgroundColor
      const effectiveBg = bg.includes('212, 160, 23') ? bg : probeBg
      expect(effectiveBg, `${testid} 应挂载治理琥珀金底色`).toContain('212, 160, 23')
      expect(effectiveBg).not.toBe(workspaceBg)
    }
    // 请示卡（内联样式判据面）：双卡密度下色域不回退
    for (const card of screen.getAllByTestId('u6-question-card')) {
      const cs = getComputedStyle(card)
      expect(cs.backgroundColor).toBe('rgba(212, 160, 23, 0.08)')
      expect(cs.borderLeftColor).toBe('rgb(212, 160, 23)')
      expect(cs.backgroundColor).not.toBe(workspaceBg)
    }
    // 委派块：styled 规则色域
    const delegated = document.querySelector('[data-gov-block="delegated-block"]')!
    await waitFor(() => {
      const headerBg = getComputedStyle(delegated.querySelector('.ant-collapse-header')!).backgroundColor
      expect(headerBg).toContain('212, 160, 23')
    })

    // 截图证据：治理块与工作区同屏可区分帧
    const { page } = await import('@vitest/browser/context')
    await page.screenshot({
      path: 'd:/eureka_agent/test_reports/frontend_gate_T15_20260903/governance_blocks_vs_workspace.png'
    })
  }, 30000)
})
