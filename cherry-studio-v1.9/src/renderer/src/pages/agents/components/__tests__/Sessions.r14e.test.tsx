/**
 * F21 R14 E（案6①）——左栏委派区条目运行标识红绿锚（最大缺口：DOM 实证曾零标识）。
 *
 * 变更档：.trae/documents/20261011_模块8_R14E_工作态演出与运行标识.md
 * 依据：test_reports/f21/r14/l4/DESIGN_DETAIL.md §2.2（判定唯一源 = 状态机投影，fail-closed）。
 *
 * 红先证：① 修前红跑（无使用点 ⇒ 锚断言失败，red_prefix 留痕）；
 * ② 案内嵌反事实红锚（未 ingest 缺席态翻转为在场断言 ⇒ AssertionError）。
 * 器械自检：先断言 [data-delegation-key] 锚命中 > 0（观测动作发生性）。
 *
 * harness 与 Sessions.f21w6.test.tsx 同法（上游双源 mock → 真 merge → 真渲染）。
 */
import { act, render } from '@testing-library/react'
import i18n from 'i18next'
import type { PropsWithChildren } from 'react'
import { createElement } from 'react'
import { I18nextProvider, initReactI18next } from 'react-i18next'
import { beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import zhCn from '@renderer/i18n/locales/zh-cn.json'
import { subagentStateRegistry } from '@renderer/services/subagent/subagentState'
import type { AgentSessionEntity, ChildSessionEntity } from '@renderer/types'

import Sessions from '../Sessions'

const mocks = vi.hoisted(() => ({
  createDefaultSession: vi.fn(),
  dispatch: vi.fn(),
  emit: vi.fn(),
  listChannels: vi.fn(),
  reload: vi.fn(),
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

const PARENT = 'session-r14e-parent'

const delegationChild = async (id: string, name: string, parent: string | null): Promise<ChildSessionEntity> => {
  const { buildChildSessionEntity } = await import('../../../../../../../tests/factories/agentEntities')
  return buildChildSessionEntity({
    id,
    name,
    governance_type: name,
    source: 'delegation',
    parent_session_id: parent
  })
}

const RUNNING_SELECTOR = '[data-subagent-running="true"]'

const captureCounterfactualError = (assertWrong: () => void): unknown => {
  try {
    assertWrong()
    return undefined
  } catch (error) {
    return error
  }
}

describe('R14E 案6① 左栏委派条目运行标识（状态机投影 · fail-closed）', () => {
  beforeAll(async () => {
    await i18nInstance.use(initReactI18next).init({
      lng: 'zh-CN',
      fallbackLng: 'zh-CN',
      resources: { 'zh-CN': { translation: zhCnResources } },
      interpolation: { escapeValue: false }
    })
  })

  beforeEach(() => {
    subagentStateRegistry.clear()
    mocks.dispatch.mockClear()
    mocks.createDefaultSession.mockClear()
    mocks.emit.mockClear()
    mocks.reload.mockReset().mockResolvedValue(undefined)
    mocks.listChannels.mockReset().mockResolvedValue({ data: [] })
    mocks.sessionsState.sessions = []
    mocks.sessionsState.error = undefined
    mocks.sessionsState.isLoading = false
    mocks.sessionsState.isValidating = false
    mocks.sessionsState.reload = mocks.reload
    mocks.childSessionsState.childSessions = []
    mocks.childSessionsState.reload.mockReset().mockResolvedValue(undefined)
    mocks.delegatedBlocksState.delegatedBlocks = []
    mocks.chatState.activeSessionIdMap = { 'agent-a': PARENT }
  })

  it('S1 未 ingest（注册表无记录）⇒ fail-closed 无锚；ingest=writing ⇒ 锚在场；done ⇒ 锚缺席', async () => {
    mocks.childSessionsState.childSessions = [await delegationChild('child-run', '运行映证子', PARENT)]
    const { container } = renderWithI18n(<Sessions agentId="agent-a" />)

    const item = container.querySelector('[data-delegation-key="child-run"]')
    expect(item, '器械自检：委派条目锚命中 > 0').not.toBeNull()
    expect(item?.querySelector(RUNNING_SELECTOR), 'fail-closed：未 ingest 不得报运行').toBeNull()

    // 反事实红锚：fail-closed 缺席态翻转为「断言在场」必须炸
    const red = captureCounterfactualError(() => {
      expect(item?.querySelector(RUNNING_SELECTOR)).not.toBeNull()
    })
    expect(red, '反事实断言必须抛 AssertionError').toBeInstanceOf(Error)
    console.log('[R14E 红锚] S1 反事实:', red instanceof Error ? red.message : String(red))

    // 状态机 ingest（模拟 AgentChat 写面）⇒ 订阅触发重算
    act(() => {
      subagentStateRegistry.ingestBlockStatus('child-run', 'writing')
    })
    expect(
      container.querySelector('[data-delegation-key="child-run"]')?.querySelector(RUNNING_SELECTOR),
      'writing（经状态机）⇒ 锚在场'
    ).not.toBeNull()

    act(() => {
      subagentStateRegistry.ingestBlockStatus('child-run', 'done')
    })
    expect(
      container.querySelector('[data-delegation-key="child-run"]')?.querySelector(RUNNING_SELECTOR),
      'done（终态不可逆）⇒ 锚缺席'
    ).toBeNull()
  })

  it('S2 未归属 block-only 条目（无 childSessionId）⇒ 回退块状态判据', async () => {
    mocks.delegatedBlocksState.delegatedBlocks = [
      {
        id: 'blk-unattr',
        messageId: 'msg-unattr',
        type: 'subagent',
        createdAt: '2026-10-11T00:00:00.000Z',
        status: 'writing',
        subagent: { name: '游离子', kind: 'worker' },
        ref: 'r14e-unattr'
      } as unknown as import('@renderer/types/newMessage').SubagentMessageBlock
    ]
    const { container } = renderWithI18n(<Sessions agentId="agent-a" />)

    expect(container.querySelectorAll('[data-delegation-key]').length, '器械自检：条目锚命中 > 0').toBeGreaterThan(0)
    expect(container.querySelector(`[data-delegation-key] ${RUNNING_SELECTOR}`), '块面 writing ⇒ 锚在场').not.toBeNull()
  })
})
