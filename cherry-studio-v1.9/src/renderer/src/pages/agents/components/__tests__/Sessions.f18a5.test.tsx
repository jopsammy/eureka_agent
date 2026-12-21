/**
 * F18 A5 / E4 —— 左栏委派列表按类型归类收纳接线（J4a/J4b/J4c DOM 级；变更档
 * .trae/documents/20261005_模块0_F18A5归类收纳UI接线.md）。
 *
 * 被测链（真实进测试，禁镜像）：useDelegatedSessions（上游双源 mock）→ merge →
 * collapseDelegationSections（A4 纯函数）→ 分节渲染（visible/omitted + 折叠提示行）。
 *
 * 判据（spec §三.E4，人类已裁 2026-10-05：默认轴 = role 单轴、windowLimit 默认 6）：
 * - J4a：全库 > 6 ⇒ 按 role 折叠分组容器（data-delegation-fold-key 可查）+ 前置 6 条可见
 *   （data-delegation-key）+ 点击提示行展开全部条目。
 * - J4b：omittedCount 显式呈现（「还有 X 条已收纳」文案在 DOM + data-delegation-omitted 计数）；
 *   展开后被省略条目可见。
 * - J4c：windowLimit 传参注入（delegationWindowLimit prop）⇒ 折叠触发点变化（omitted = total −
 *   min(limit, total)，计数可复算）；总数 ≤ 阈值不折叠。
 * - 回归：≤ 6 条平铺零变化（无折叠锚、全量可见）。
 *
 * 红先证（popper-sword-coding ⑤ / 手法 7 变因对照）：修前代码（平铺 sectionDelegations）跑
 * T1 ⇒ 红（无 data-delegation-fold-key 锚 = 观测发生而折叠缺席；反事实断言证明判据非恒真）。
 * 同步 DOM 断言，无窗口常量。
 */
import { fireEvent, render, screen } from '@testing-library/react'
import i18n from 'i18next'
import type { PropsWithChildren } from 'react'
import { createElement } from 'react'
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
  },
  delegatedBlocksState: {
    delegatedBlocks: [] as Array<import('@renderer/types/newMessage').SubagentMessageBlock>
  },
  chatState: {
    activeSessionIdMap: {} as Record<string, string>
  }
}))

vi.mock('@renderer/hooks/agents/useSessions', () => ({
  useSessions: () => mocks.sessionsState
}))

vi.mock('@renderer/hooks/agents/useAgentClient', () => ({
  useAgentClient: () => ({ listChannels: mocks.listChannels })
}))

vi.mock('@renderer/hooks/agents/useAgent', () => ({
  useAgent: () => ({ agent: undefined, isLoading: false })
}))

vi.mock('@renderer/hooks/agents/useCreateDefaultSession', () => ({
  useCreateDefaultSession: () => ({ createDefaultSession: mocks.createDefaultSession, creatingSession: false })
}))

vi.mock('@renderer/hooks/agents/useChildSessions', () => ({
  useChildSessions: () => mocks.childSessionsState
}))

vi.mock('@renderer/hooks/agents/useDelegatedSubagentBlocks', () => ({
  useDelegatedSubagentBlocks: () => mocks.delegatedBlocksState.delegatedBlocks,
  getSubagentKindColor: () => '#d4a017'
}))

// 不 mock useDelegatedSessions：真实统一视图链是被测对象（同 f18a3 口径）

vi.mock('@renderer/hooks/useRuntime', () => ({
  useRuntime: () => ({ chat: mocks.chatState })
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

// 工厂体内禁 JSX（createElement 替代；f18a3 实证的 dep scanner PARSE_ERROR ⇒ react 双实例路径）
vi.mock('framer-motion', () => ({
  motion: { div: ({ children }: PropsWithChildren) => createElement('div', null, children) }
}))

const i18nInstance = i18n.createInstance()
const zhCnResources = ((zhCn as { default?: unknown }).default ?? zhCn) as Record<string, unknown>

const renderWithI18n = (ui: React.ReactElement) => render(<I18nextProvider i18n={i18nInstance}>{ui}</I18nextProvider>)

// ---- 夹具：DB 面 worker 子会话（governance_type 任意非治理名 + source delegation ⇒ role worker）----

const workerChild = async (id: string): Promise<ChildSessionEntity> => {
  const { buildChildSessionEntity } = await import('../../../../../../../tests/factories/agentEntities')
  return buildChildSessionEntity({
    id,
    name: `探查任务${id}`,
    governance_type: '探查任务摘要',
    source: 'delegation',
    parent_session_id: 'session-parent-test'
  })
}

const PARENT = 'session-parent-test'

const keysOf = (container: HTMLElement): string[] =>
  Array.from(container.querySelectorAll('[data-delegation-key]')).map((el) => el.getAttribute('data-delegation-key') ?? '')

const foldTogglesOf = (container: HTMLElement): Element[] =>
  Array.from(container.querySelectorAll('[data-delegation-fold-key]'))

describe('F18 A5 / E4 左栏按类型归类收纳（J4a/J4b/J4c）', () => {
  beforeAll(async () => {
    await i18nInstance.use(initReactI18next).init({
      lng: 'zh-CN',
      fallbackLng: 'zh-CN',
      resources: { 'zh-CN': { translation: zhCnResources } },
      interpolation: { escapeValue: false }
    })
  })

  beforeEach(() => {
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

  it('T1 J4a（RED 主锚）：8 条 worker 默认阈值 6 ⇒ 折叠分组容器可查 + 前 6 可见 + 点击提示展开全部', async () => {
    mocks.childSessionsState.childSessions = await Promise.all(
      Array.from({ length: 8 }, (_, i) => workerChild(`w-${i}`))
    )
    const { container } = renderWithI18n(<Sessions agentId="agent-a" />)

    // 器械自检：条目锚点命中（观测动作发生）——修前 8 条平铺命中 8；接线后折叠态命中 6
    const keys = keysOf(container)
    console.log(`[F18A5-PROBE] T1 keys=${JSON.stringify(keys)}`)
    expect(keys.length, '器械自检：委派条目锚点命中数 > 0').toBeGreaterThan(0)

    // J4a：按 role 折叠分组容器（data-delegation-fold-key 可查；修前无此锚 ⇒ RED）
    const toggles = foldTogglesOf(container)
    expect(toggles.length, 'J4a：折叠提示行在场（data-delegation-fold-key）').toBe(1)
    expect(toggles[0].getAttribute('data-delegation-fold-key')).toBe('worker')
    expect(toggles[0].getAttribute('data-delegation-omitted')).toBe('2')

    // 前 6 可见（全库 8 > 6 ⇒ worker 节 visible = 6）
    expect(keys).toHaveLength(6)

    // 点击提示行 ⇒ 展开全部 8 条
    fireEvent.click(toggles[0])
    expect(keysOf(container), 'J4a：点击展开全部条目').toHaveLength(8)
  })

  it('T2 J4b：omittedCount 显式呈现（「还有 2 条已收纳」在 DOM）；展开后被省略条目可见', async () => {
    mocks.childSessionsState.childSessions = await Promise.all(
      Array.from({ length: 8 }, (_, i) => workerChild(`w-${i}`))
    )
    const { container } = renderWithI18n(<Sessions agentId="agent-a" />)

    // omitted 显式（真实 zh-cn 文案 + 计数插值；修前无此文案 ⇒ RED 面之一）
    expect(screen.getByText(/还有 2 条已收纳/)).toBeInTheDocument()
    expect(screen.getByText(/展开全部/)).toBeInTheDocument()
    // 被省略条目折叠态不可见（w-6/w-7 不在 DOM）
    expect(keysOf(container)).not.toContain('w-6')

    fireEvent.click(foldTogglesOf(container)[0])
    const expanded = keysOf(container)
    expect(expanded, 'J4b：展开后被省略条目可见').toEqual(expect.arrayContaining(['w-6', 'w-7']))
    expect(expanded).toHaveLength(8)
  })

  it('T3 J4c：windowLimit 传参注入 ⇒ 折叠触发点变化（limit=3 ⇒ visible 3 + omitted 5）', async () => {
    mocks.childSessionsState.childSessions = await Promise.all(
      Array.from({ length: 8 }, (_, i) => workerChild(`w-${i}`))
    )
    // 配置通路（delegationWindowLimit prop）：同数据 limit=3 ⇒ visible=3 / omitted=8-3=5（可复算）
    const { container } = renderWithI18n(<Sessions agentId="agent-a" delegationWindowLimit={3} />)

    expect(keysOf(container), 'J4c：limit=3 ⇒ visible = 3').toHaveLength(3)
    const toggle = foldTogglesOf(container)[0]
    expect(toggle.getAttribute('data-delegation-omitted'), 'J4c：limit=3 ⇒ omitted = 5').toBe('5')
    expect(screen.getByText(/还有 5 条已收纳/)).toBeInTheDocument()
  })

  it('T4 J4c 下界：总数 6（≤ 阈值）⇒ 不折叠（平铺零变化：无折叠锚、全量可见、无提示文案）', async () => {
    mocks.childSessionsState.childSessions = await Promise.all(
      Array.from({ length: 6 }, (_, i) => workerChild(`w-${i}`))
    )
    const { container } = renderWithI18n(<Sessions agentId="agent-a" />)

    expect(keysOf(container), '≤ 阈值全量平铺').toHaveLength(6)
    expect(foldTogglesOf(container), '≤ 阈值无折叠提示行（回归零变化）').toHaveLength(0)
    expect(screen.queryByText(/已收纳/)).not.toBeInTheDocument()
  })

  it('T5 多节各自折叠：7 worker + 1 reviewer（全库 8 > 6）⇒ 仅超窗口的 worker 节折叠提示', async () => {
    const { buildChildSessionEntity } = await import('../../../../../../../tests/factories/agentEntities')
    mocks.childSessionsState.childSessions = [
      ...(await Promise.all(Array.from({ length: 7 }, (_, i) => workerChild(`w-${i}`)))),
      buildChildSessionEntity({
        id: 'gov-0',
        name: 'GN-004',
        governance_type: 'gn004',
        source: 'governance',
        parent_session_id: PARENT
      })
    ]
    const { container } = renderWithI18n(<Sessions agentId="agent-a" />)

    // worker 节 7 条 ⇒ visible 6 + omitted 1；reviewer 节 1 条 ⇒ 无折叠（无 omitted）
    const toggles = foldTogglesOf(container)
    expect(toggles).toHaveLength(1)
    expect(toggles[0].getAttribute('data-delegation-fold-key')).toBe('worker')
    expect(toggles[0].getAttribute('data-delegation-omitted')).toBe('1')
    // reviewer 条目直接可见（gov-0）
    expect(keysOf(container)).toContain('gov-0')

    fireEvent.click(toggles[0])
    expect(keysOf(container), '展开 worker 节后 8 条全可见').toHaveLength(8)
  })
})
