/**
 * E19（T9-J.3）通道A红侧 A4——面②委派区「同生共死」解耦。
 *
 * 变更档：.trae/documents/20260928_模块0_E19会话来源归一与委派区.md（第三章 A4）。
 * 红锚（J.1 DOM 直证 probe7 证 B）：Sessions.tsx:255 `childSessions.length > 0 &&`
 * 使 DelegatedSection 标题与列表同生共死——零子行会话激活时委派区整组消失
 * （sectionFound=false），「白栏」感知来源之一。
 *
 * mock 面与 Sessions.test.tsx 同法（真实 zh-cn locale + 工厂实体）；空态文案为
 * 主线程裁决②内联兜底（不动 locales 文件）。
 */
import { fireEvent, render, screen } from '@testing-library/react'
import i18n from 'i18next'
import type { PropsWithChildren } from 'react'
import { I18nextProvider, initReactI18next } from 'react-i18next'
import { beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import type { AgentSessionEntity, ChildSessionEntity } from '@renderer/types'
import zhCn from '@renderer/i18n/locales/zh-cn.json'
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
  }
}))

vi.mock('@renderer/hooks/agents/useSessions', () => ({
  useSessions: () => mocks.sessionsState
}))

vi.mock('@renderer/hooks/agents/useAgentClient', () => ({
  useAgentClient: () => ({ listChannels: mocks.listChannels })
}))

// E62：Sessions 经 useAgent 取 accessible_paths[0] 作 workspaceKey。
// 测试隔离 useAgent（agent=undefined → workspaceKey=undefined → 不加谓词）。
vi.mock('@renderer/hooks/agents/useAgent', () => ({
  useAgent: () => ({ agent: undefined, isLoading: false })
}))

vi.mock('@renderer/hooks/agents/useCreateDefaultSession', () => ({
  useCreateDefaultSession: () => ({ createDefaultSession: mocks.createDefaultSession, creatingSession: false })
}))

// F18 A3：Sessions 数据源切 useDelegatedSessions（真实 hook）→ 其 import 面含
// useDelegatedSubagentBlocks ⇒ mock 导出面必须补该命名导出（§4.8 行为差异 1）。
vi.mock('@renderer/hooks/agents/useDelegatedSubagentBlocks', () => ({
  useDelegatedSubagentBlocks: () => [],
  getSubagentKindColor: () => '#d4a017'
}))

vi.mock('@renderer/hooks/agents/useChildSessions', () => ({
  useChildSessions: () => mocks.childSessionsState
}))

vi.mock('@renderer/hooks/useRuntime', () => ({
  useRuntime: () => ({ chat: { activeSessionIdMap: {} } })
}))

vi.mock('@renderer/store', () => ({
  useAppDispatch: () => mocks.dispatch
}))

vi.mock('@renderer/store/newMessage', () => ({
  newMessagesActions: { setTopicFulfilled: vi.fn() }
}))

vi.mock('@renderer/store/runtime', () => ({
  setActiveSessionIdAction: vi.fn((payload: unknown) => ({ type: 'runtime/setActiveSessionId', payload }))
}))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT' },
  EventEmitter: { on: vi.fn(() => vi.fn()), emit: mocks.emit }
}))

vi.mock('@renderer/utils/error', () => ({
  formatErrorMessage: (error: unknown) => (error instanceof Error ? error.message : String(error))
}))

vi.mock('@renderer/utils/agentSession', () => ({
  buildAgentSessionTopicId: (sessionId: string) => `agent-session:${sessionId}`,
  isAgentSessionTopicId: () => false,
  extractAgentSessionIdFromTopicId: (topicId: string) => topicId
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
  }) => (
    <div>
      {header}
      {list.map((item, index) => (
        <div key={item.id ?? index}>{children(item)}</div>
      ))}
    </div>
  )
}))

vi.mock('@renderer/pages/agents/components/SessionItem', () => ({
  default: ({ session }: { session: AgentSessionEntity }) => (
    <div data-testid={`session-item-${session.id}`}>{session.name ?? session.id}</div>
  )
}))

vi.mock('@renderer/components/AddButton', () => ({
  default: ({ children, onClick, disabled }: PropsWithChildren<{ onClick?: () => void; disabled?: boolean }>) => (
    <button type="button" onClick={onClick} disabled={disabled}>
      {children}
    </button>
  )
}))

vi.mock('framer-motion', () => ({
  motion: { div: ({ children }: PropsWithChildren) => <div>{children}</div> }
}))

const i18nInstance = i18n.createInstance()
const zhCnResources = ((zhCn as { default?: unknown }).default ?? zhCn) as Record<string, unknown>

const renderWithI18n = (ui: React.ReactElement) =>
  render(<I18nextProvider i18n={i18nInstance}>{ui}</I18nextProvider>)

describe('Sessions E19 委派区同生共死解耦（A4）', () => {
  beforeAll(async () => {
    await i18nInstance.use(initReactI18next).init({
      lng: 'zh-CN',
      fallbackLng: 'zh-CN',
      resources: { 'zh-CN': { translation: zhCnResources } },
      interpolation: { escapeValue: false }
    })
    expect(i18nInstance.t('agent.session.delegated.title')).toBe('Delegated · 委派')
  })

  beforeEach(() => {
    mocks.emit.mockClear()
    mocks.listChannels.mockReset().mockResolvedValue({ data: [] })
    mocks.sessionsState.error = undefined
    mocks.childSessionsState.childSessions = []
  })

  it('零子行：DelegatedSection 标题常驻 + 空态文案在场（整组不再消失）', () => {
    // 红归因锚（未修复时）：Sessions.tsx:255 `childSessions.length > 0 &&` ——
    // 空列表时 DelegatedSection 整组不渲染，getByText('Delegated · 委派') 找不到
    mocks.childSessionsState.childSessions = []

    renderWithI18n(<Sessions agentId="agent-a" />)

    expect(screen.getByText('Delegated · 委派')).toBeInTheDocument()
    expect(screen.getByText('暂无委派')).toBeInTheDocument()
  })

  it('有子行：条目在场且空态文案退场（解耦不误伤既有条目呈现）', async () => {
    const { buildChildSessionEntity } = await import('../../../../../../../tests/factories/agentEntities')
    mocks.childSessionsState.childSessions = [
      buildChildSessionEntity({ id: 'session-child-1', name: 'Homura', governance_type: 'homura' })
    ]

    renderWithI18n(<Sessions agentId="agent-a" />)

    expect(screen.getByText('Delegated · 委派')).toBeInTheDocument()
    // 2026-11-16（变更档 §七）：族徽标与名称同为「Homura」⇒ getAllByText（存在性断言等价）。
    expect(screen.getAllByText('Homura').length).toBeGreaterThan(0)
    expect(screen.queryByText('暂无委派')).not.toBeInTheDocument()

    fireEvent.click(screen.getAllByText('Homura')[0])
    expect(mocks.emit).toHaveBeenCalledWith('NAVIGATE_SUBAGENT', {
      childSessionId: 'session-child-1',
      ref: 'Homura'
    })
  })
})
