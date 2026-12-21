/**
 * F21 R10 / W6 —— 委派区两案组件级红绿锚（#6 展开内联 / #7 导航链 payload）。
 *
 * 变更档：.trae/documents/20261008_模块8_委派区展开内联与导航修复.md
 * 立案：R10 策略档 §W6（人类五轮不通过 #6/#7 原文）。
 *
 * 被测链（真实进测试，禁镜像）：useDelegatedSessions（上游双源 mock）→ merge →
 * collapseDelegationSections → 渲染层树内联 DFS（#6）与 handleOpenDelegated 链构造（#7）。
 *
 * 红先证（改前现状）：
 * - T1 展开 L1-A 后按键序列断言 = [L1-A, L2-A1, L2-G1, L1-B]；现状 = BFS 平铺
 *   [L1-A, L1-B, L2-A1, L2-G1]（子项坠底）⇒ AssertionError（RED）。
 * - T2 payload 断言含 navChain；现状 emit 无该字段 ⇒ AssertionError（RED）。
 * 器械自检：每案先断言 [data-delegation-key] 锚点命中数 > 0（观测动作发生性）。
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

vi.mock('framer-motion', () => ({
  motion: { div: ({ children }: PropsWithChildren) => createElement('div', null, children) }
}))

const i18nInstance = i18n.createInstance()
const zhCnResources = ((zhCn as { default?: unknown }).default ?? zhCn) as Record<string, unknown>

const renderWithI18n = (ui: React.ReactElement) => render(<I18nextProvider i18n={i18nInstance}>{ui}</I18nextProvider>)

const PARENT = 'session-parent-test'

const delegationChild = async (
  id: string,
  name: string,
  parent: string | null
): Promise<ChildSessionEntity> => {
  const { buildChildSessionEntity } = await import('../../../../../../../tests/factories/agentEntities')
  return buildChildSessionEntity({
    id,
    name,
    governance_type: name,
    source: 'delegation',
    parent_session_id: parent
  })
}

const govChild = async (id: string, name: string, parent: string): Promise<ChildSessionEntity> => {
  const { buildChildSessionEntity } = await import('../../../../../../../tests/factories/agentEntities')
  return buildChildSessionEntity({
    id,
    name,
    governance_type: 'gn004',
    source: 'governance',
    parent_session_id: parent
  })
}

const keysOf = (container: HTMLElement): string[] =>
  Array.from(container.querySelectorAll('[data-delegation-key]')).map((el) => el.getAttribute('data-delegation-key') ?? '')

describe('F21 R10 / W6 委派区（#6 展开内联 / #7 导航链）', () => {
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

  it('T1（RED 主锚，#6）：展开父条目 ⇒ 子链紧邻父条目之后内联（修前坠底）', async () => {
    mocks.childSessionsState.childSessions = [
      await delegationChild('L1-A', 'A中继任务', PARENT),
      await delegationChild('L1-B', 'B中继任务', PARENT),
      await delegationChild('L2-A1', 'A1叶子', 'L1-A'),
      await govChild('L2-G1', 'GN004内联', 'L1-A')
    ]
    const { container } = renderWithI18n(<Sessions agentId="agent-a" />)

    // 器械自检：观察目标锚点命中（命中 0 = 观测未发生 ⇒ 当前不可判定语义）
    expect(container.querySelector('[data-delegation-key="L1-A"]'), '器械自检：L1-A 锚点在场').toBeTruthy()
    expect(container.querySelector('[data-delegation-expand="L1-A"]'), '器械自检：展开开关在场').toBeTruthy()

    // 默认态：仅 depth-1（F19 R4b 语义不回归）
    expect(keysOf(container)).toEqual(['L1-A', 'L1-B'])

    fireEvent.click(container.querySelector('[data-delegation-expand="L1-A"]') as Element)

    const keys = keysOf(container)
    // #6 主判据：子链（含跨 role 的治理子）内联于父条目正后；修前 = [L1-A, L1-B, L2-A1, L2-G1]
    expect(keys, 'W6#6：子链内联于父条目之后（弃坠底）').toEqual(['L1-A', 'L2-A1', 'L2-G1', 'L1-B'])
    // 相邻性（DOM 序）：L2-A1 紧随 L1-A
    expect(keys.indexOf('L2-A1')).toBe(keys.indexOf('L1-A') + 1)
    // 缩进层级 + 自源 role 锚（跨节内联不改变条目的 role 视觉锚）
    expect(container.querySelector('[data-delegation-key="L2-A1"]')?.getAttribute('data-delegation-depth')).toBe('2')
    expect(container.querySelector('[data-delegation-key="L2-G1"]')?.getAttribute('data-delegation-role')).toBe('reviewer')
  })

  it('T2（RED 主锚，#7）：点击条目 emit 完整 navChain（根→…→目标）；旁系链 = [根, 目标]', async () => {
    mocks.childSessionsState.childSessions = [
      await delegationChild('L1-A', 'A中继任务', PARENT),
      await delegationChild('L1-B', 'B中继任务', PARENT),
      await delegationChild('L2-A1', 'A1叶子', 'L1-A')
    ]
    const { container } = renderWithI18n(<Sessions agentId="agent-a" />)
    expect(keysOf(container).length, '器械自检：委派条目锚点命中数 > 0').toBeGreaterThan(0)

    fireEvent.click(container.querySelector('[data-delegation-expand="L1-A"]') as Element)

    // 深层条目（当前子视图在别链时旧通路 fail-soft 拒绝 → 需完整链重定位）
    fireEvent.click(container.querySelector('[data-delegation-key="L2-A1"]') as Element)
    expect(mocks.emit).toHaveBeenCalledWith('NAVIGATE_SUBAGENT', {
      childSessionId: 'L2-A1',
      ref: 'A1叶子',
      navChain: [PARENT, 'L1-A', 'L2-A1']
    })

    // 同根旁系（人类 #7 主路径）
    fireEvent.click(container.querySelector('[data-delegation-key="L1-B"]') as Element)
    expect(mocks.emit).toHaveBeenCalledWith('NAVIGATE_SUBAGENT', {
      childSessionId: 'L1-B',
      ref: 'B中继任务',
      navChain: [PARENT, 'L1-B']
    })
  })

  it('T3 兼容钉：未归属条目（父链不可构造）⇒ payload 逐位与旧形态一致（不带 navChain）', async () => {
    mocks.childSessionsState.childSessions = [await delegationChild('orphan-1', '孤叶任务', null)]
    const { container } = renderWithI18n(<Sessions agentId="agent-a" />)
    expect(keysOf(container), '器械自检：未归属条目锚点在场').toEqual(['orphan-1'])

    fireEvent.click(container.querySelector('[data-delegation-key="orphan-1"]') as Element)
    expect(mocks.emit).toHaveBeenCalledWith('NAVIGATE_SUBAGENT', {
      childSessionId: 'orphan-1',
      ref: '孤叶任务'
    })
  })

  it('T4 回归钉：扁平（全 depth-1）序列零变化且默认仅 depth-1', async () => {
    mocks.childSessionsState.childSessions = [
      await delegationChild('w-0', '叶子0', PARENT),
      await delegationChild('w-1', '叶子1', PARENT),
      await delegationChild('w-2', '叶子2', PARENT)
    ]
    const { container } = renderWithI18n(<Sessions agentId="agent-a" />)
    expect(keysOf(container)).toEqual(['w-0', 'w-1', 'w-2'])
    expect(screen.getByText('叶子0')).toBeInTheDocument()
  })
})
