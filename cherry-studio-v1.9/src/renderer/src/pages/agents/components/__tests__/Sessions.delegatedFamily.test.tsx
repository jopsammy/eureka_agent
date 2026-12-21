/**
 * 2026-11-16 左栏委派区治理族标签（变更档 §七，渲染层叶）。
 *
 * 变更档：.trae/documents/20261116_模块0_会话列表翻页修复.md §七
 * 背景（dev-58 实证）：委派区已有 GN-004 子会话，但只有盾牌图标、无族名标签；
 * 单 role 时分节标题也不渲染（`delegationSections.length > 1` 才渲染）。
 *
 * 修后契约：
 *   ① 族标签**只**由显式 `governance_type` 归一命中（geass/homura/gn004）；禁止 name/source/role 推断；
 *   ② 命中：根条目 `data-delegation-family=<slug>` + 名称前 `DelegatedFamilyBadge`
 *      （`data-delegation-family-badge=<slug>`，文本 = 族名）+ `title = "族名 · name"`；
 *   ③ 未命中：无族属性、无徽标（保持现状 title）。
 *
 * 方法论（popper-sword-coding ②-⑥）：观测面 = 委派条目 DOM（`data-delegation-key` 为器械自检锚）；
 * 每案先断言条目命中 > 0（观测动作发生），再做判据；反例以徽标选择器判定（名字本身可能是 'GN-004'，
 * 禁止只靠 textContent 负断言）。
 */
import { render, waitFor } from '@testing-library/react'
import i18n from 'i18next'
import type { PropsWithChildren } from 'react'
import { createElement } from 'react'
import { I18nextProvider, initReactI18next } from 'react-i18next'
import { beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import zhCn from '@renderer/i18n/locales/zh-cn.json'
import { governanceFamilyLabelOf } from '@renderer/services/subagent/subagentVisual'
import type { AgentSessionEntity, ChildSessionEntity } from '@renderer/types'

import Sessions from '../Sessions'

const mocks = vi.hoisted(() => ({
  createDefaultSession: vi.fn(),
  dispatch: vi.fn(),
  emit: vi.fn(),
  listChannels: vi.fn(),
  sessionsState: {
    sessions: [] as AgentSessionEntity[],
    total: 0,
    isLoading: false,
    error: undefined as unknown,
    deleteSession: vi.fn(),
    hasMore: false,
    loadMore: vi.fn(),
    isLoadingMore: false,
    isValidating: false,
    reload: undefined as unknown,
    reorderSessions: vi.fn()
  },
  childSessionsState: {
    childSessions: [] as ChildSessionEntity[],
    reload: vi.fn()
  },
  delegatedBlocksState: {
    delegatedBlocks: [] as Array<import('@renderer/types/newMessage').SubagentMessageBlock>
  },
  chatState: {
    activeSessionIdMap: {} as Record<string, string>
  }
}))

vi.mock('@renderer/hooks/agents/useSessions', () => ({ useSessions: () => mocks.sessionsState }))
vi.mock('@renderer/hooks/agents/useAgentClient', () => ({ useAgentClient: () => ({ listChannels: mocks.listChannels }) }))
vi.mock('@renderer/hooks/agents/useAgent', () => ({ useAgent: () => ({ agent: undefined, isLoading: false }) }))
vi.mock('@renderer/hooks/agents/useCreateDefaultSession', () => ({
  useCreateDefaultSession: () => ({ createDefaultSession: mocks.createDefaultSession, creatingSession: false })
}))
vi.mock('@renderer/hooks/agents/useChildSessions', () => ({ useChildSessions: () => mocks.childSessionsState }))
vi.mock('@renderer/hooks/agents/useDelegatedSubagentBlocks', () => ({
  useDelegatedSubagentBlocks: () => mocks.delegatedBlocksState.delegatedBlocks,
  getSubagentKindColor: () => '#d4a017'
}))
// 本文件关注呈现层族标签：运行态集合恒空（避免 window.api 依赖）。
vi.mock('@renderer/hooks/agents/useRunningDelegatedSessions', () => ({
  useRunningDelegatedSessions: () => new Set<string>()
}))
vi.mock('@renderer/hooks/useRuntime', () => ({ useRuntime: () => ({ chat: mocks.chatState }) }))
vi.mock('@renderer/store', () => ({ useAppDispatch: () => mocks.dispatch }))
vi.mock('@renderer/store/newMessage', () => ({ newMessagesActions: { setTopicFulfilled: vi.fn() } }))
vi.mock('@renderer/store/runtime', () => ({
  setActiveSessionIdAction: vi.fn((payload: unknown) => ({ type: 'runtime/setActiveSessionId', payload }))
}))
vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT' },
  EventEmitter: { on: vi.fn(() => vi.fn()), emit: mocks.emit }
}))
vi.mock('@renderer/utils/error', () => ({
  formatErrorMessage: (error: unknown) => (error instanceof Error ? error.message : String(error)),
  formatErrorMessageWithPrefix: (error: unknown, prefix: string) =>
    `${prefix}: ${error instanceof Error ? error.message : String(error)}`
}))
vi.mock('@renderer/utils/agentSession', () => ({
  buildAgentSessionTopicId: (sessionId: string) => `agent-session:${sessionId}`,
  isAgentSessionTopicId: () => false,
  extractAgentSessionIdFromTopicId: (topicId: string) => topicId,
  getChannelTypeIcon: () => undefined,
  getModelFilterByAgentType: () => ({}),
  getAgentTypeLabel: () => ''
}))
vi.mock('@renderer/components/DraggableList/virtual-list', () => ({
  default: ({
    list,
    header,
    children
  }: {
    list: AgentSessionEntity[]
    header?: React.ReactNode
    children: (item: AgentSessionEntity) => React.ReactNode
  }) =>
    createElement(
      'div',
      null,
      header,
      ...list.map((item, index) => createElement('div', { key: item.id ?? index }, children(item)))
    )
}))
vi.mock('@renderer/pages/agents/components/SessionItem', () => ({
  default: ({ session }: { session: AgentSessionEntity }) =>
    createElement('div', { 'data-testid': `session-item-${session.id}` }, session.name ?? session.id)
}))
vi.mock('@renderer/components/AddButton', () => ({
  default: ({ children, onClick, disabled }: PropsWithChildren<{ onClick?: () => void; disabled?: boolean }>) =>
    createElement('button', { type: 'button', onClick, disabled }, children)
}))
vi.mock('framer-motion', () => ({
  motion: { div: ({ children }: PropsWithChildren) => createElement('div', null, children) }
}))

const i18nInstance = i18n.createInstance()
const zhCnResources = ((zhCn as { default?: unknown }).default ?? zhCn) as Record<string, unknown>

const renderWithI18n = (ui: React.ReactElement) => render(<I18nextProvider i18n={i18nInstance}>{ui}</I18nextProvider>)

const PARENT = 'session-delegated-family-root'
const ITEM_SELECTOR = '[data-delegation-key]'
const FAMILY_SELECTOR = '[data-delegation-family]'
const BADGE_SELECTOR = '[data-delegation-family-badge]'
const CHILD_NAME = '只读检查README存在'

const buildChild = async (overrides: Partial<ChildSessionEntity>): Promise<ChildSessionEntity> => {
  const { buildChildSessionEntity } = await import('../../../../../../../tests/factories/agentEntities')
  return buildChildSessionEntity({
    id: 'child-delegated-family',
    name: CHILD_NAME,
    // factory 默认 governance_type='homura'，各案必须显式覆盖（含 undefined）。
    governance_type: undefined,
    source: 'delegation',
    parent_session_id: PARENT,
    ...overrides
  })
}

/** 渲染单条委派子会话；器械自检：`[data-delegation-key]` 命中 > 0 才允许继续判读。 */
const renderDelegated = async (child: ChildSessionEntity): Promise<HTMLElement> => {
  mocks.childSessionsState.childSessions = [child]
  const { container } = renderWithI18n(<Sessions agentId="agent-a" />)
  await waitFor(
    () => {
      expect(container.querySelectorAll(ITEM_SELECTOR).length, '器械自检：委派条目命中 > 0').toBeGreaterThan(0)
    },
    { timeout: 2000 }
  )
  return container
}

describe('左栏委派区治理族标签（仅 governance_type 归一）', () => {
  beforeAll(async () => {
    await i18nInstance.use(initReactI18next).init({
      lng: 'zh-CN',
      fallbackLng: 'zh-CN',
      resources: { 'zh-CN': { translation: zhCnResources } },
      interpolation: { escapeValue: false }
    })
  })

  beforeEach(() => {
    mocks.listChannels.mockReset().mockResolvedValue({ data: [] })
    mocks.sessionsState.sessions = []
    mocks.sessionsState.error = undefined
    mocks.sessionsState.isLoading = false
    mocks.sessionsState.isValidating = false
    mocks.childSessionsState.childSessions = []
    mocks.delegatedBlocksState.delegatedBlocks = []
    mocks.chatState.activeSessionIdMap = { 'agent-a': PARENT }
  })

  it.each([
    ['GN-004', 'gn004'],
    ['Geass', 'geass'],
    ['Homura', 'homura']
  ])('正例：governance_type=%s ⇒ 族属性/徽标/title 命中 %s', async (govType, slug) => {
    const child = await buildChild({ id: `child-${slug}`, governance_type: govType })
    const container = await renderDelegated(child)

    const item = container.querySelector(ITEM_SELECTOR)
    expect(item, '器械自检：目标条目在场').not.toBeNull()
    expect(item?.getAttribute('data-delegation-family')).toBe(slug)

    const badge = item?.querySelector(BADGE_SELECTOR)
    expect(badge, '族徽标在场').not.toBeNull()
    expect(badge?.getAttribute('data-delegation-family-badge')).toBe(slug)
    expect(badge?.textContent).toBe(govType)

    expect(item?.textContent).toContain(govType)
    expect(item?.getAttribute('title')).toBe(`${govType} · ${CHILD_NAME}`)
  })

  it('反例 A：governance_type 缺失 + name 像族名（GN-004）⇒ 无族属性/徽标（禁止 name 推断）', async () => {
    const child = await buildChild({ id: 'child-neg-name', name: 'GN-004', governance_type: undefined })
    const container = await renderDelegated(child)

    expect(container.querySelector(ITEM_SELECTOR), '器械自检：目标条目在场').not.toBeNull()
    expect(container.querySelector(FAMILY_SELECTOR)).toBeNull()
    expect(container.querySelector(BADGE_SELECTOR)).toBeNull()
  })

  it("反例 B：governance_type='unknown' + name 'gn004' ⇒ 无族属性/徽标", async () => {
    const child = await buildChild({ id: 'child-neg-unknown', name: 'gn004', governance_type: 'unknown' })
    const container = await renderDelegated(child)

    expect(container.querySelector(ITEM_SELECTOR), '器械自检：目标条目在场').not.toBeNull()
    expect(container.querySelector(FAMILY_SELECTOR)).toBeNull()
    expect(container.querySelector(BADGE_SELECTOR)).toBeNull()
  })
})

describe('governanceFamilyLabelOf（纯 helper）', () => {
  it('归一命中：GN-004 / gn_004 / Geass（含空白）/ homura', () => {
    expect(governanceFamilyLabelOf('GN-004')).toBe('GN-004')
    expect(governanceFamilyLabelOf('gn_004')).toBe('GN-004')
    expect(governanceFamilyLabelOf(' Geass ')).toBe('Geass')
    expect(governanceFamilyLabelOf('homura')).toBe('Homura')
  })

  it('未命中兜底 null：null / undefined / unknown / worker / 非字符串', () => {
    expect(governanceFamilyLabelOf(null)).toBeNull()
    expect(governanceFamilyLabelOf(undefined)).toBeNull()
    expect(governanceFamilyLabelOf('unknown')).toBeNull()
    expect(governanceFamilyLabelOf('worker')).toBeNull()
    expect(governanceFamilyLabelOf(123)).toBeNull()
    // 原型链键不得冒充标签（hasOwnProperty 守卫）
    expect(governanceFamilyLabelOf('constructor')).toBeNull()
    expect(governanceFamilyLabelOf('toString')).toBeNull()
  })
})
