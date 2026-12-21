/**
 * F20 批3 Track R（2026-10-12）——D-4 委派区 registry 写面覆盖可见子树 DB-only 行 + D-6 委派区锚。
 *
 * 变更档：.trae/documents/20261012_模块8_F20子会话委派态修复批.md
 * 主档（根因）：.trae/documents/20261012_模块0_F20子会话委派态同构缺陷刺探.md §六 H4。
 *
 * 红先证（popper-sword-coding ⑤）：
 *   RED-2：孙辈 DB-only 子树行（无块）+ 权威反查 {ok:true,status:'running"} ⇒ 委派区运行计数
 *          须含该行（现状：useRunningDelegatedSessions fail-closed 漏报 ⇒ 计数恒 0 ⇒ 红）。
 *   反事实锚 A：权威 {ok:false}（无证据）⇒ 计数 0（fail-closed 保持，不误报运行）。
 *   反事实锚 B：权威 succeeded（终态）⇒ 计数 0（终态行不进运行桶）。
 *   D-6：DelegatedSection 常驻 data-delegation-area-running 属性（计数枚举稳定，0 也在场）。
 *
 * harness 与 Sessions.r14e.test.tsx 同法（上游双源 mock → 真 merge → 真渲染）+
 * window.api.agentSessionStream.getGovernanceChildStatus 桩（D-4 反查写面的注入点）。
 */
import { render, waitFor } from '@testing-library/react'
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
  getGovernanceChildStatus: vi.fn(),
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

const PARENT = 'session-f20b3-root'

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

const AREA_SELECTOR = '[data-testid="delegated-section"]'
const RUNNING_SELECTOR = '[data-subagent-running="true"]'

describe('F20 批3 D-4/D-6：委派区权威反查写面 + 区域运行计数锚', () => {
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
    mocks.emit.mockClear()
    mocks.listChannels.mockReset().mockResolvedValue({ data: [] })
    mocks.sessionsState.sessions = []
    mocks.sessionsState.error = undefined
    mocks.sessionsState.isLoading = false
    mocks.sessionsState.isValidating = false
    mocks.childSessionsState.childSessions = []
    mocks.delegatedBlocksState.delegatedBlocks = []
    mocks.chatState.activeSessionIdMap = { 'agent-a': PARENT }
    mocks.getGovernanceChildStatus.mockReset().mockResolvedValue({ ok: false })
    // D-4 反查写面注入点（browser setup 的 api 桩只含 file——补 agentSessionStream 腿）
    Object.defineProperty(window, 'api', {
      value: {
        file: { read: vi.fn().mockResolvedValue('[]'), writeWithId: vi.fn().mockResolvedValue(undefined) },
        agentSessionStream: { getGovernanceChildStatus: mocks.getGovernanceChildStatus }
      },
      configurable: true,
      writable: true
    })
  })

  it('D-6：DelegatedSection 常驻 data-delegation-area-running（0 也在场——观测动作发生性）', () => {
    const { container } = renderWithI18n(<Sessions agentId="agent-a" />)
    const area = container.querySelector(AREA_SELECTOR)
    expect(area, '器械自检：委派区在场').not.toBeNull()
    expect(area?.getAttribute('data-delegation-area-running'), '零运行时属性值为 "0"（枚举稳定）').toBe('0')
  })

  it('RED-2：3 条 DB-only 孙辈行 + 权威 running ⇒ 委派区运行计数 = 3（现状 fail-closed ⇒ 红）', async () => {
    mocks.childSessionsState.childSessions = [
      await delegationChild('grand-f20b3-1', '写第一章', PARENT),
      await delegationChild('grand-f20b3-2', '写第二章', PARENT),
      await delegationChild('grand-f20b3-3', '写第三章', PARENT)
    ]
    mocks.getGovernanceChildStatus.mockResolvedValue({ ok: true, status: 'running' })

    const { container } = renderWithI18n(<Sessions agentId="agent-a" />)

    // 修前红锚：无权威反查写面 ⇒ 投影恒 requested ⇒ 计数 0（fail-closed 漏报实证）
    await waitFor(
      () => {
        expect(container.querySelector(AREA_SELECTOR)?.getAttribute('data-delegation-area-running')).toBe('3')
      },
      { timeout: 2000 }
    )

    // 每条 DB-only 行的呼吸点在场（条目级运行标识同源）
    expect(container.querySelectorAll(`[data-delegation-key] ${RUNNING_SELECTOR}`)).toHaveLength(3)
    // 反查携带 actor（= 当前根会话，「谁在发起」）
    expect(mocks.getGovernanceChildStatus).toHaveBeenCalledWith('grand-f20b3-1', PARENT)
  })

  it('反事实锚 A：权威 {ok:false}（无证据）⇒ 计数 0（fail-closed 保持，不误报运行）', async () => {
    mocks.childSessionsState.childSessions = [await delegationChild('grand-f20b3-nc', '无证据', PARENT)]
    mocks.getGovernanceChildStatus.mockResolvedValue({ ok: false })

    const { container } = renderWithI18n(<Sessions agentId="agent-a" />)
    // 确定性等待：反查已发起（{ok:false} 无证据结果不可能置 running——断言无假绿面）
    await waitFor(() => expect(mocks.getGovernanceChildStatus).toHaveBeenCalledWith('grand-f20b3-nc', PARENT))

    expect(container.querySelector(AREA_SELECTOR)?.getAttribute('data-delegation-area-running')).toBe('0')
    expect(container.querySelector(`[data-delegation-key] ${RUNNING_SELECTOR}`)).toBeNull()
  })

  it('反事实锚 B：权威 succeeded（终态）⇒ 计数 0（终态行不进运行桶）', async () => {
    mocks.childSessionsState.childSessions = [await delegationChild('grand-f20b3-done', '已完成', PARENT)]
    mocks.getGovernanceChildStatus.mockResolvedValue({ ok: true, status: 'succeeded' })

    const { container } = renderWithI18n(<Sessions agentId="agent-a" />)
    await waitFor(() => expect(mocks.getGovernanceChildStatus).toHaveBeenCalledWith('grand-f20b3-done', PARENT))
    // 终态 ingest 落地后计数仍为 0（终态行不进运行桶；ingest ⇒ 订阅触发重算）
    await waitFor(
      () => {
        expect(container.querySelector(AREA_SELECTOR)?.getAttribute('data-delegation-area-running')).toBe('0')
      },
      { timeout: 1000 }
    )
    expect(container.querySelector(`[data-delegation-key] ${RUNNING_SELECTOR}`)).toBeNull()
  })
})
