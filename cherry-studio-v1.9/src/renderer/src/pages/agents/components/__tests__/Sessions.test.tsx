/**
 * 2026-08-26 过饱和策略 Batch 3 D —— Sessions 渲染层错误态缺口补全
 *
 * 背景：一条缺 accessible_paths 的治理子会话行毒化整个 listSessions 响应 →
 * 左侧会话列表报「获取会话失败」13 连发。此前渲染层错误态零覆盖。
 *
 * 本文件按 AGENTS.md §4.8 方法论执行：
 * - mock 导出面按 Sessions.tsx 真实导入面补齐（alias 形式 vi.mock）
 * - agent/session 载荷一律经 tests/factories/agentEntities.ts zod 工厂生成，禁止手写
 * - i18n 真实化：不用恒等桩，加载真实 zh-cn locale，断言真实中文文案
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
  // useSessions hook 返回值的可变态：测试用例间切换 error / 成功两态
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
  // F5：委派区数据源（sessions 表子会话）可变态
  childSessionsState: {
    childSessions: [] as ChildSessionEntity[],
    reload: vi.fn()
  },
  // F18 A3：统一视图 block 面上游可变态（真实 useDelegatedSessions 消费；默认空 = 行为等价接线前）
  delegatedBlocksState: {
    delegatedBlocks: [] as Array<import('@renderer/types/newMessage').SubagentMessageBlock>
  },
  // F18 A1/E2：useRuntime 的 chat 可变态（J2a 需注入 activeSessionIdMap 以证同值写入 no-op）
  chatState: {
    activeSessionIdMap: {} as Record<string, string>
  }
}))

// 数据层 mock：error 态注入（毒化行场景映射）与恢复态切换都经由这里
vi.mock('@renderer/hooks/agents/useSessions', () => ({
  useSessions: () => mocks.sessionsState
}))

vi.mock('@renderer/hooks/agents/useAgentClient', () => ({
  useAgentClient: () => ({ listChannels: mocks.listChannels })
}))

// E62：Sessions 经 useAgent 取 accessible_paths[0] 作 workspaceKey。
// 测试隔离 useAgent（agent=undefined → workspaceKey=undefined → 不加谓词，
// 行为等价接线前），不引入 useApiServer/SWR 真实链。
vi.mock('@renderer/hooks/agents/useAgent', () => ({
  useAgent: () => ({ agent: undefined, isLoading: false })
}))

vi.mock('@renderer/hooks/agents/useCreateDefaultSession', () => ({
  useCreateDefaultSession: () => ({ createDefaultSession: mocks.createDefaultSession, creatingSession: false })
}))

// F18 A3：Sessions 数据源切 useDelegatedSessions（真实 hook）→ 其 import 面含
// useDelegatedSubagentBlocks ⇒ mock 导出面必须补该命名导出（§4.8 行为差异 1），否则链接期炸。
vi.mock('@renderer/hooks/agents/useDelegatedSubagentBlocks', () => ({
  useDelegatedSubagentBlocks: () => mocks.delegatedBlocksState.delegatedBlocks,
  getSubagentKindColor: () => '#d4a017'
}))

vi.mock('@renderer/hooks/agents/useChildSessions', () => ({
  useChildSessions: () => mocks.childSessionsState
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

// utils/error 真实模块直接 `import { t } from 'i18next'`（非 react-i18next 钩子），
// 与本文件的真实 i18n 实例不互通——mock 为纯格式化替身
vi.mock('@renderer/utils/error', () => ({
  formatErrorMessage: (error: unknown) => (error instanceof Error ? error.message : String(error)),
  formatErrorMessageWithPrefix: (error: unknown, prefix: string) =>
    `${prefix}: ${error instanceof Error ? error.message : String(error)}`
}))

// utils/agentSession 真实模块拉 SVG/PNG 资产链，mock 切断（仅 buildAgentSessionTopicId 被消费）
vi.mock('@renderer/utils/agentSession', () => ({
  buildAgentSessionTopicId: (sessionId: string) => `agent-session:${sessionId}`,
  isAgentSessionTopicId: () => false,
  extractAgentSessionIdFromTopicId: (topicId: string) => topicId,
  getChannelTypeIcon: () => undefined,
  getModelFilterByAgentType: () => ({}),
  getAgentTypeLabel: () => ''
}))

// 虚拟列表降级为平铺渲染：本测试关注 Sessions 的 error/列表分支，不关注滚动与拖拽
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

// SessionItem 真实组件携带编辑/删除弹层链，mock 为名称落点——断言「列表渲染含工厂生成的会话」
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

// i18n 真实化（Batch 3 D 缺口 3）：加载真实 zh-cn locale，断言真实中文文案，
// 证明「获取会话失败」等文案键没有与 locale 文件脱钩
const i18nInstance = i18n.createInstance()

// rolldown-vite JSON 导入可能包一层 default，归一化后再注入 resources
const zhCnResources = ((zhCn as { default?: unknown }).default ?? zhCn) as Record<string, unknown>

const renderWithI18n = (ui: React.ReactElement) =>
  render(<I18nextProvider i18n={i18nInstance}>{ui}</I18nextProvider>)

describe('Sessions 错误态与恢复（2026-08-26 Batch 3 D）', () => {
  beforeAll(async () => {
    // i18next v23 实证：lng 'zh-cn' 会被脚本码归一化到 'zh-CN' 导致查表失败（返回原 key），
    // 测试实例统一用 'zh-CN' 语言码 + 'zh-CN' 资源键（locale 文件本身仍是 zh-cn.json）
    await i18nInstance.use(initReactI18next).init({
      lng: 'zh-CN',
      fallbackLng: 'zh-CN',
      resources: { 'zh-CN': { translation: zhCnResources } },
      interpolation: { escapeValue: false }
    })
    // 实例自检：词条翻译必须在渲染前已经可用，否则后续断言无意义
    expect(i18nInstance.t('agent.session.get.error.failed')).toBe('获取会话失败')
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
    mocks.chatState.activeSessionIdMap = {}
  })

  it('listSessions 拒绝（毒化行场景）：呈现错误态真实中文文案「获取会话失败」', () => {
    // 今晚实锤场景映射：一条缺 accessible_paths 的行毒化 listSessions 响应，
    // 数据层 400 拒绝 → 组件应呈现错误态而非静默空白
    mocks.sessionsState.error = new Error(
      'Request failed with status 400: data.3.accessible_paths is required'
    )

    renderWithI18n(<Sessions agentId="agent-a" />)

    // 真实 zh-cn 词条断言（agent.session.get.error.failed），非 i18n 键
    expect(screen.getByText('获取会话失败')).toBeInTheDocument()
    // 错误详情透传到 Alert description（formatErrorMessage）
    expect(screen.getByText(/accessible_paths is required/)).toBeInTheDocument()
    // 错误态下不渲染会话列表（列表组件整体被错误分支替代）
    expect(screen.queryByText('添加会话')).not.toBeInTheDocument()
  })

  it('错误态「重试」按钮触发数据层 reload', () => {
    mocks.sessionsState.error = new Error('Request failed with status 400')

    renderWithI18n(<Sessions agentId="agent-a" />)

    // antd Button 对两个汉字自动插空格（渲染为「重 试」），用宽松匹配
    fireEvent.click(screen.getByRole('button', { name: /重\s*试/ }))
    expect(mocks.reload).toHaveBeenCalledTimes(1)
  })

  it('恢复正常后列表渲染含工厂生成的会话（含治理子会话形态）', async () => {
    const { buildAgentSessionEntity, buildGovernanceChildSession } = await import(
      '../../../../../../../tests/factories/agentEntities'
    )

    // 先错误态
    mocks.sessionsState.error = new Error('Request failed with status 400')
    const { rerender } = renderWithI18n(<Sessions agentId="agent-a" />)
    expect(screen.getByText('获取会话失败')).toBeInTheDocument()

    // 恢复：一条普通会话 + 一条治理子会话形态行（zod 工厂生成，缺 accessible_paths
    // 会在工厂 parse 阶段直接失败，不可能静默脱钩）
    mocks.sessionsState.error = undefined
    mocks.sessionsState.sessions = [
      buildAgentSessionEntity({ id: 'session-main', agent_id: 'agent-a', name: '主会话' }),
      buildGovernanceChildSession({ id: 'session-gov-child', agent_id: 'agent-a' })
    ]
    // Sessions 以 memo 包裹且 props 不变时跳过重渲染——换 key 强制重挂载以模拟恢复后渲染
    rerender(
      <I18nextProvider i18n={i18nInstance}>
        <Sessions key="recovered" agentId="agent-a" />
      </I18nextProvider>
    )

    expect(screen.queryByText('获取会话失败')).not.toBeInTheDocument()
    expect(screen.getByTestId('session-item-session-main')).toHaveTextContent('主会话')
    // 治理子会话形态（eureka 类型、GN-004 独立核验）正常渲染，不再毒化整列表
    expect(screen.getByTestId('session-item-session-gov-child')).toHaveTextContent('GN-004 独立核验')
    // 真实 zh-cn 词条断言（agent.session.add.title）
    expect(screen.getByText('添加会话')).toBeInTheDocument()
  })

  it('F5：sessions 表有子会话时委派区显示可点击条目并发出 NAVIGATE_SUBAGENT', async () => {
    const { buildChildSessionEntity } = await import('../../../../../../../tests/factories/agentEntities')

    mocks.childSessionsState.childSessions = [
      buildChildSessionEntity({ id: 'session-child-1', name: 'Homura', governance_type: 'homura' })
    ]

    renderWithI18n(<Sessions agentId="agent-a" />)

    // 委派区标题（agent.session.delegated.title）+ 子会话名称
    // 2026-11-16（变更档 §七）：族徽标与名称同为「Homura」⇒ 文本查询改 getAllByText（存在性断言等价）。
    expect(screen.getByText('Delegated · 委派')).toBeInTheDocument()
    expect(screen.getAllByText('Homura').length).toBeGreaterThan(0)

    fireEvent.click(screen.getAllByText('Homura')[0])
    expect(mocks.emit).toHaveBeenCalledWith('NAVIGATE_SUBAGENT', {
      childSessionId: 'session-child-1',
      ref: 'Homura'
    })
  })

  // f14 SB6 / E46：委派区（左栏）数据面统一——task 与治理两路径均出现且分色 +
  // role 分节（消费 SB4 sectionDelegations）+ depth 分层（消费 SB3 buildLayeredDelegation）+
  // 归属键缺失显式呈现（fail-loud 语义，不静默丢）。
  describe('SB6 / E46 左栏委派区数据面统一', () => {
    it('E46-1 task 与治理两路径登记后，委派区均出现且按 role 分节分色', async () => {
      const { buildChildSessionEntity } = await import('../../../../../../../tests/factories/agentEntities')

      mocks.childSessionsState.childSessions = [
        buildChildSessionEntity({ id: 'child-gov', name: 'GN-004', governance_type: 'gn004', source: 'governance' }),
        buildChildSessionEntity({
          id: 'child-task',
          name: '探查任务摘要',
          governance_type: '探查任务摘要',
          source: 'delegation'
        })
      ]

      renderWithI18n(<Sessions agentId="agent-a" />)

      // 两路径条目均出现（task 路径 + 治理路径）
      // 2026-11-16（变更档 §七）：治理族徽标与名称同为「GN-004」⇒ getAllByText（存在性断言等价）。
      expect(screen.getAllByText('GN-004').length).toBeGreaterThan(0)
      expect(screen.getByText('探查任务摘要')).toBeInTheDocument()
      // role 分节（SB4 sectionDelegations 接入真实 UI）：治理节 + worker 节
      const sections = document.querySelectorAll('[data-delegation-section]')
      expect(sections.length).toBe(2)
      const roles = Array.from(sections).map((s) => s.getAttribute('data-delegation-section'))
      expect(roles).toEqual(expect.arrayContaining(['reviewer', 'worker']))
    })

    it('E46-2 归属键缺失 → 显式「未归属」标记（fail-loud，不静默丢）', async () => {
      const { buildChildSessionEntity } = await import('../../../../../../../tests/factories/agentEntities')

      mocks.childSessionsState.childSessions = [
        buildChildSessionEntity({ id: 'child-orphan', name: '孤儿子会话', parent_session_id: null, source: 'delegation' })
      ]

      renderWithI18n(<Sessions agentId="agent-a" />)

      expect(screen.getByText('孤儿子会话')).toBeInTheDocument()
      expect(screen.getByTestId('delegated-unattributed')).toBeInTheDocument()
    })
  })

  // F18 支线 A1 / E2：左栏委派列表「返回主会话」死按钮已删除（变更档 20261005_模块0_F18A1）。
  // 死因链（修前 J2a 已实证）：委派列表恒为 activeSessionId 直接子 ⇒ child.parent_session_id ===
  // activeSessionId ⇒ setActiveSessionId 同值写入 ⇒ Immer 无变更 ⇒ no-op。J2a 随按钮删除一并移除，
  // J2b 保留为永久回归资产。
  describe('F18 A1 / E2 返回主会话死按钮', () => {
    const backTitle = () => i18nInstance.t('agent.session.delegated.back')

    it('J2b（闭环判据）：委派条目渲染但 DOM 中不存在「返回主会话」按钮', async () => {
      const { buildChildSessionEntity } = await import('../../../../../../../tests/factories/agentEntities')

      mocks.chatState.activeSessionIdMap = { 'agent-a': 'session-parent-test' }
      mocks.childSessionsState.childSessions = [
        buildChildSessionEntity({ id: 'session-child-1', name: 'Homura', parent_session_id: 'session-parent-test' }),
        buildChildSessionEntity({ id: 'session-child-2', name: 'Geass', governance_type: 'geass' })
      ]

      renderWithI18n(<Sessions agentId="agent-a" />)

      // 委派条目正常渲染不回归
      // 2026-11-16（变更档 §七）：族徽标与名称同名 ⇒ getAllByText（存在性断言等价）。
      expect(screen.getAllByText('Homura').length).toBeGreaterThan(0)
      expect(screen.getAllByText('Geass').length).toBeGreaterThan(0)
      // 死按钮已删除：DOM 中不存在任何 title = 「返回主会话」的元素
      expect(screen.queryAllByTitle(backTitle())).toHaveLength(0)
    })
  })

  // F19 R4b（2026-10-06）：委派区树激活——孙辈默认折叠在父条目下、逐层展开；防臃肿基准 =
  // 默认视口只见 depth-1（与现状视觉一致）。变更档 20261006_模块0_F19R4嵌套呈现三缺口.md。
  // 红先证（旧实现）：孙辈无折叠 ⇒ 默认即渲染 depth≥2（本 describe 第一断言红）。
  describe('F19 R4b：委派区树默认折叠（防臃肿）', () => {
    const PARENT = 'session-parent-test'
    const L1 = 'session-L1'
    const L2 = 'session-L2'

    const seedTree = async (): Promise<void> => {
      const { buildChildSessionEntity } = await import('../../../../../../../tests/factories/agentEntities')
      mocks.chatState.activeSessionIdMap = { 'agent-a': PARENT }
      mocks.childSessionsState.childSessions = [
        buildChildSessionEntity({
          id: L1,
          name: 'L1中继任务',
          governance_type: 'L1中继任务',
          source: 'delegation',
          parent_session_id: PARENT
        }),
        buildChildSessionEntity({
          id: L2,
          name: 'L2叶子任务',
          governance_type: 'L2叶子任务',
          source: 'delegation',
          parent_session_id: L1
        })
      ]
    }

    it('T1 红→绿：默认只见 depth-1（孙辈不渲染）+ 父条目有展开 chevron', async () => {
      await seedTree()
      const { container } = renderWithI18n(<Sessions agentId="agent-a" />)

      // 器械自检：depth-1 条目锚点命中
      const l1El = container.querySelector(`[data-delegation-key="${L1}"]`)
      expect(l1El, '器械自检：depth-1 条目在场').toBeTruthy()
      expect(l1El?.getAttribute('data-delegation-depth')).toBe('1')

      // 防臃肿基准：孙辈（depth≥2）默认不渲染（旧实现 → 立即渲染 ⇒ RED）
      expect(container.querySelector(`[data-delegation-key="${L2}"]`), 'R4b：孙辈默认折叠').toBeNull()
      expect(screen.queryByText('L2叶子任务')).not.toBeInTheDocument()

      // 父条目挂展开 chevron（可展开 = 有子条目）
      const expand = container.querySelector(`[data-delegation-expand="${L1}"]`)
      expect(expand, 'R4b：父条目展开锚命中').toBeTruthy()
      expect(expand?.getAttribute('data-delegation-expanded')).toBe('false')
    })

    it('T2 点击逐层展开：L2 出现且 depth=2（缩进机制激活）', async () => {
      await seedTree()
      const { container } = renderWithI18n(<Sessions agentId="agent-a" />)

      fireEvent.click(container.querySelector(`[data-delegation-expand="${L1}"]`) as Element)

      const l2El = container.querySelector(`[data-delegation-key="${L2}"]`)
      expect(l2El, 'R4b：展开后孙辈可见').toBeTruthy()
      expect(l2El?.getAttribute('data-delegation-depth')).toBe('2')
      expect(
        container.querySelector(`[data-delegation-expand="${L1}"]`)?.getAttribute('data-delegation-expanded')
      ).toBe('true')
    })
  })
})
