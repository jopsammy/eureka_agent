/**
 * f14 SB6（E45 / E46 / E47 呈现批）——呈现层判据用例（红先证 I8）。
 *
 * 依据：spec §二 A3（role × authority 两轴查表）/ §三 E45·E46·E47 / §四 I8 / §五 IV2 / §八；
 *       plans/01 §六（拓扑同构 + 格式塔分层）/ §2.3（unknown 不享治理视觉）。
 * 冻结契约（只读消费）：public/schema/subagent/subagent_spec.schema.json +
 *       public/config_template/subagent_role_registry.schema.json（role → visualMark 唯一真相源）。
 *
 * 本文件覆盖 E45（role 查表视觉 + 委派条文案）与 E47（五条琥珀件可分辨 + 控件 tooltip 语义）；
 * E46（左栏委派区数据面统一）的 DOM 断言落在 Sessions.test.tsx 的 SB6 describe（复用其 mock 骨架）。
 */
import { fireEvent, render, screen } from '@testing-library/react'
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
import { GOV_VISUAL } from '@ide-panel/governance'

import SubagentBlock from '@renderer/pages/home/Messages/Blocks/SubagentBlock'
import { U6QuestionCard } from '../components/u6/U6QuestionCard'
import { AwaitingElsewhereBanner } from '../components/u6/AwaitingElsewhereBanner'
import { U6AdjudicationCenter } from '../components/u6/U6AdjudicationCenter'
import { U6QuestionCardList } from '../components/u6/U6QuestionCardList'
import { U6SignalPresenter } from '../components/u6/U6SignalPresenter'
import {
  accentForRole,
  delegatedRunningTextKey,
  iconKeyForRole,
  roleOfSubagent
} from '@renderer/services/subagent/subagentVisual'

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

const questionSignal = (signalId: string, questionId: string): U6Signal => ({
  signal_id: signalId,
  signal_type: 'question_card',
  level: 'L3',
  session_id: 'ses_sb6',
  parent_session_id: null,
  created_at: '2026-10-01T10:00:00+08:00',
  payload: {
    source: 'governance_submission',
    question: {
      question_id: questionId,
      session_id: 'ses_sb6',
      submission_id: `sub_${questionId}`,
      context_summary: `请示摘要-${questionId}`,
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
  created_at: '2026-10-01T10:00:01+08:00',
  payload: { state: 'enter', submission_id: submissionId, reason }
})

const governanceSignal = (signalId: string, status: string): U6Signal => ({
  signal_id: signalId,
  signal_type: 'governance_status',
  level: 'L1',
  session_id: 'ses_sb6',
  parent_session_id: null,
  created_at: '2026-10-01T10:00:02+08:00',
  payload: { status, detail: 'sb6-distinct' }
})

const makeBlock = (subagent: { name: string; kind: string }, overrides: Partial<SubagentMessageBlock> = {}): SubagentMessageBlock => ({
  id: `blk-${subagent.kind}-${subagent.name}`,
  messageId: 'msg-sb6',
  type: MessageBlockType.SUBAGENT,
  createdAt: '2026-10-01T00:00:00.000Z',
  status: MessageBlockStatus.DONE,
  subagent,
  ref: 'SB6:步1',
  childSessionId: `child-${subagent.name}`,
  task: 'SB6 任务',
  ...overrides
})

function lucideMark(root: Element): string {
  const svg = root.querySelector('svg')
  const cls = svg?.getAttribute('class') ?? ''
  const m = cls.match(/lucide-[a-z0-9-]+/g) ?? []
  return m.find((c) => c !== 'lucide') ?? ''
}

function pieceTitle(root: Element): string {
  const own = root.getAttribute('title')
  if (own && own.trim()) return own.trim()
  const descendant = root.querySelector('[title]')?.getAttribute('title')
  if (descendant && descendant.trim()) return descendant.trim()
  return (root.textContent ?? '').replace(/\s+/g, ' ').trim()
}

function pieceColor(el: Element): string {
  try {
    const bg = getComputedStyle(el).backgroundColor
    if (bg && bg !== 'rgba(0, 0, 0, 0)' && bg !== 'transparent') return bg
  } catch {
    /* jsdom 尽力而为 */
  }
  const inline = el.getAttribute('style') ?? ''
  const svgColor = el.querySelector('svg')?.getAttribute('color') ?? ''
  return `${inline}|${svgColor}`
}

describe('E45 role × authority 查表视觉与委派条文案', () => {
  beforeAll(async () => {
    await i18nInstance.use(initReactI18next).init({
      lng: 'zh-CN',
      fallbackLng: 'zh-CN',
      resources: { 'zh-CN': { translation: zhCnResources } },
      interpolation: { escapeValue: false }
    })
  })

  it('E45-1 role=worker 的委派条文案不含治理措辞（逐字断言）', () => {
    // 查表：worker（普通 subagent）→ 非治理文案键；治理族 → 治理文案键
    expect(delegatedRunningTextKey('worker')).toBe('agent.session.delegated.executing')
    expect(delegatedRunningTextKey('explorer')).toBe('agent.session.delegated.executing')
    expect(delegatedRunningTextKey('unknown')).toBe('agent.session.delegated.executing')
    expect(delegatedRunningTextKey('governor')).toBe('agent.session.delegated.running')
    expect(delegatedRunningTextKey('reviewer')).toBe('agent.session.delegated.running')
    expect(delegatedRunningTextKey('authorizer')).toBe('agent.session.delegated.running')

    const workerText = i18nInstance.t(delegatedRunningTextKey('worker'), { name: 'sub-1', count: 1 })
    // 逐字：worker 文案不得含治理措辞（核验 / 治理 / 回传）
    expect(workerText).not.toMatch(/核验|治理|回传/)
    expect(workerText).toContain('正在执行')

    const govText = i18nInstance.t(delegatedRunningTextKey('reviewer'), { name: 'GN-004', count: 1 })
    expect(govText).toMatch(/核验|治理/)
  })

  it('E45-2 role 由四轴注册表派生（kind/name 不再就地判类；缺载荷 → unknown 语义真空）', () => {
    expect(roleOfSubagent({ name: 'sub', kind: 'task' })).toBe('worker')
    expect(roleOfSubagent({ name: 'Homura', kind: 'governance' })).toBe('governor')
    expect(roleOfSubagent({ name: 'GN-004', kind: 'governance' })).toBe('governor')
    // 缺载荷：不得冒充 Homura/governance → unknown（不享治理视觉）
    expect(roleOfSubagent(undefined)).toBe('unknown')
    expect(roleOfSubagent({} as { name?: string; kind?: string })).toBe('unknown')
  })

  it('E45-3 SubagentBlock：worker 图标/配色由注册表查表（非治理盾/非琥珀）；治理族为盾+琥珀', () => {
    const worker = render(<SubagentBlock block={makeBlock({ name: 'sub-1', kind: 'task' })} />)
    const workerRoot = worker.container.querySelector('[data-gov-block="delegated-block"]')!
    expect(lucideMark(workerRoot)).toBe('lucide-bot')
    expect(lucideMark(workerRoot)).not.toContain('shield')
    worker.unmount()

    const gov = render(<SubagentBlock block={makeBlock({ name: 'GN-004', kind: 'governance' })} />)
    const govRoot = gov.container.querySelector('[data-gov-block="delegated-block"]')!
    expect(lucideMark(govRoot)).toMatch(/shield/)

    // 取色由注册表 visualMark 派生（禁止就地硬编码）：worker 绿 / 治理琥珀
    expect(accentForRole('worker')).toBe('#3aa675')
    expect(accentForRole('governor')).toBe(GOV_VISUAL.accent)
    expect(iconKeyForRole('worker')).toBe('mark:worker')
    expect(iconKeyForRole('unknown')).toBe('mark:neutral')
  })

  it('E45-4 AgentChat 源码钉：委派条文案按 role 查表（废除硬编码治理键）', () => {
    const src = readFileSync(resolve(__dirname, '../AgentChat.tsx'), 'utf-8')
    expect(src).toContain('delegatedRunningTextKey')
    // 不得再对运行条硬编码治理文案键
    expect(src).not.toMatch(/delegated-running[\s\S]{0,400}'agent\.session\.delegated\.running'/)
  })
})

describe('E47 裁决中心交互语义（五条琥珀件可分辨 + 控件 tooltip 语义一致）', () => {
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

  it('E47-1 五条琥珀件同屏：两两「颜色/标记/标题」至少两项不同', () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-a1', 'sub_1', 'ses_sb6', '等待裁决原因')))
    mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-a2', 'sub_2', 'ses_other', '他会话阻塞')))
    mocks.store.dispatch(u6SignalActions.signalReceived(governanceSignal('sig-g1', 'awaiting_human')))
    mocks.store.dispatch(u6SignalActions.signalReceived(questionSignal('sig-q1', 'q-1')))

    render(
      <I18nextProvider i18n={i18nInstance}>
        <U6QuestionCard
          question={{
            questionId: 'q-direct',
            source: 'governance_submission',
            sessionId: 'ses_sb6',
            submissionId: 'sub-direct',
            requestId: null,
            contextSummary: '直接请示卡标题',
            deadlineIfAny: null,
            options: [{ label: '批准', impact: '执行', risk: '低' }]
          }}
        />
        <U6SignalPresenter />
        <U6QuestionCardList />
        <AwaitingElsewhereBanner currentSessionId="ses_sb6" />
        <U6AdjudicationCenter sessionId="ses_sb6" />
      </I18nextProvider>
    )

    // 五条琥珀件根元素（data-gov-block 唯一类型域 = 模块8 GOV_BLOCK_TYPES）
    const pieces: Array<{ type: string; root: Element }> = [
      { type: 'question-card', root: document.querySelector('[data-gov-block="question-card"]')! },
      { type: 'adjudication-center', root: document.querySelector('[data-gov-block="adjudication-center"]')! },
      { type: 'awaiting-banner', root: document.querySelector('[data-gov-block="awaiting-banner"]')! },
      { type: 'awaiting-human', root: document.querySelector('[data-gov-block="awaiting-human"]')! },
      { type: 'governance-status', root: document.querySelector('[data-gov-block="governance-status"]')! }
    ]
    for (const p of pieces) expect(p.root, `${p.type} 根元素应存在`).not.toBeNull()

    const rows = pieces.map((p) => ({
      type: p.type,
      color: pieceColor(p.root),
      mark: lucideMark(p.root),
      title: pieceTitle(p.root)
    }))

    // 标记与标题必须两两唯一（颜色统一琥珀 = 格式塔，见变更档 §2.1；标记+标题承担区分）
    expect(new Set(rows.map((r) => r.mark)).size).toBe(rows.length)
    expect(new Set(rows.map((r) => r.title)).size).toBe(rows.length)

    // 判据等价式：任意两条，颜色/标记/标题三者至少两项不同
    for (let i = 0; i < rows.length; i++) {
      for (let j = i + 1; j < rows.length; j++) {
        const a = rows[i]
        const b = rows[j]
        const diff =
          (a.color !== b.color ? 1 : 0) + (a.mark !== b.mark ? 1 : 0) + (a.title !== b.title ? 1 : 0)
        expect(
          diff,
          `「${a.type}」vs「${b.type}」需至少两项不同（color/mark/title）: ${JSON.stringify({ a, b })}`
        ).toBeGreaterThanOrEqual(2)
      }
    }
  })

  it('E47-2 裁决中心「最小化」控件 tooltip 语义与实际行为一致（最小化可恢复，非「关闭」）', () => {
    mocks.store.dispatch(u6SignalActions.signalReceived(awaitingSignal('sig-a1', 'sub_1', 'ses_sb6', '等待裁决原因')))
    mocks.store.dispatch(u6SignalActions.signalReceived(questionSignal('sig-q1', 'q-1')))

    render(
      <I18nextProvider i18n={i18nInstance}>
        <U6AdjudicationCenter sessionId="ses_sb6" />
      </I18nextProvider>
    )

    // dot → bar 展开（点圆点）
    fireEvent.click(screen.getByTestId('u6-adjudication-dot'))

    const hide = screen.getByTestId('u6-adjudication-hide')
    const collapse = screen.getByTestId('u6-adjudication-collapse')
    // 最小化 ≠ 关闭：tooltip 必须是「最小化」（行为 = 收起为恢复把手，可恢复）
    expect(hide.getAttribute('title')).toContain('最小化')
    expect(hide.getAttribute('title')).not.toContain('关闭')
    // 收起为点：tooltip 为本名
    expect(collapse.getAttribute('title')).toContain('收起')
  })
})
