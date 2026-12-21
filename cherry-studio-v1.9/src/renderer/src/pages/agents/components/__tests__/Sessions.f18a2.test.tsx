/**
 * F18 A2 / E1 —— 委派区「吞行」修复（DOM 级，J1-DOM；变更档 20261005_模块0_F18A2委派区吞行修复.md）。
 *
 * 与 Sessions.test.tsx 的关键差异（独立成档的理由）：
 * - DraggableVirtualList 用「有界滚动容器」保真 mock（真实组件布局契约 = virtual-list.tsx:128-130
 *   根 height:100%/flex column + :159-169 滚动器 overflowY:auto/height:100%），Sessions.test.tsx 的
 *   平铺 div mock 无界，无法做布局级断言；
 * - SessionItem mock 为定高行（模拟真实行高占用）。
 * - Tailwind 布局工具类在测试环境被剥除（vitest.config.ts filter tailwindcss 插件；既有
 *   GovernanceVisualLanguage.test.tsx 头注同口径），本文件以等值 CSS 复注（仅布局链用类：
 *   flex/flex-col/h-full/min-h-0/flex-1/overflow-hidden，定义照抄 Tailwind 语义），
 *   否则 `Sessions.tsx:266-267` 的 className 布局链在测试中不存在、几何测量失真。
 *
 * 判据（spec §三.E1 J1-DOM，不依赖 F16）：
 *   N=1/4/8 注入，取 DelegatedList 元素 L——
 *   ① L.scrollHeight === L.clientHeight（全可见）或 ② L.scrollTop 置底后末条
 *   [data-delegation-role] bottom <= L.rect.bottom + ε；
 *   加固③：末条 bottom <= 裁剪壳 rect.bottom + ε（祖先裁剪不得假绿）；
 *   加固④：条目高 >= 30px（防压缩态假绿，批4 SB-B 双侧判据）。
 *
 * 窗口常量标定：EPS = 2px（亚像素渲染底噪 ×2 安全系数）；条目高下限 30px = min-height 34px 设计值 − 4px 容差。
 */
import { render } from '@testing-library/react'
import i18n from 'i18next'
import type { PropsWithChildren } from 'react'
import { I18nextProvider, initReactI18next } from 'react-i18next'
import { beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import type { AgentSessionEntity, ChildSessionEntity } from '@renderer/types'
import zhCn from '@renderer/i18n/locales/zh-cn.json'
import Sessions from '../Sessions'

const EPS = 2
const MIN_ITEM_HEIGHT = 30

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

// F18 A3：Sessions 数据源切 useDelegatedSessions（真实 hook）→ 其 import 面含
// useDelegatedSubagentBlocks ⇒ 须补 mock（默认空 block 面 = merge 输出与 childSessions 等价，
// A2 布局判据语义零漂移；导出面完整规则见 AGENTS.md §4.8）。
vi.mock('@renderer/hooks/agents/useDelegatedSubagentBlocks', () => ({
  useDelegatedSubagentBlocks: () => []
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

// 保真有界滚动 mock：布局契约照抄 virtual-list.tsx:128-130 / :159-169（根 height:100% flex 列 +
// 滚动器 overflowY:auto height:100%）；条目静态渲染（虚拟化行为不在本判据面内）。
vi.mock('@renderer/components/DraggableList/virtual-list', () => ({
  default: ({
    list,
    header,
    children,
    className,
    scrollerStyle
  }: {
    list: AgentSessionEntity[]
    header?: React.ReactNode
    children: (item: AgentSessionEntity) => React.ReactNode
    className?: string
    scrollerStyle?: React.CSSProperties
  }) => (
    <div
      className={`${className ?? ''} draggable-virtual-list`}
      style={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      <div
        className="virtual-scroller"
        style={{ ...scrollerStyle, height: '100%', width: '100%', overflowY: 'auto', position: 'relative' }}>
        {header}
        {list.map((item, index) => (
          <div key={item.id ?? index} style={{ marginBottom: 8 }}>
            {children(item)}
          </div>
        ))}
      </div>
    </div>
  )
}))

// 定高行 mock（真实 SessionItem 行高占用 ~44px；编辑/删除弹层链不在本判据面内）
vi.mock('@renderer/pages/agents/components/SessionItem', () => ({
  default: ({ session }: { session: AgentSessionEntity }) => (
    <div data-testid={`session-item-${session.id}`} style={{ height: 44 }}>
      {session.name ?? session.id}
    </div>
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

// Tailwind 布局工具类等值复注（测试环境剥除 tailwindcss 插件 ⇒ className 布局链须显式补给；
// 仅复注本链用类，定义照抄 Tailwind 语义，见文件头注）
const TAILWIND_LAYOUT_REPLICATE = `
  .flex { display: flex; }
  .flex-col { flex-direction: column; }
  .h-full { height: 100%; }
  .min-h-0 { min-height: 0px; }
  .flex-1 { flex: 1 1 0%; }
  .overflow-hidden { overflow: hidden; }
`

const i18nInstance = i18n.createInstance()
const zhCnResources = ((zhCn as { default?: unknown }).default ?? zhCn) as Record<string, unknown>

const renderWithI18n = (ui: React.ReactElement) =>
  render(<I18nextProvider i18n={i18nInstance}>{ui}</I18nextProvider>)

/** 固定高裁剪壳（模拟 AgentSidePanel 定高 + overflow-hidden 的侧栏盒子） */
const SidebarShell = ({ height, children }: PropsWithChildren<{ height: number }>) => (
  <div
    data-testid="sidebar-shell"
    style={{ height, width: 300, overflow: 'hidden', display: 'flex', flexDirection: 'column' }}>
    {children}
  </div>
)

interface Geometry {
  innerHeight: number
  shellBottom: number
  rootHeight: number
  sectionRect: { top: number; bottom: number; height: number }
  listRect: { top: number; bottom: number; height: number }
  scrollHeight: number
  clientHeight: number
  scrollable: boolean
  itemCount: number
  itemHeights: number[]
  lastItemBottomAfterMaxScroll: number
  lastItemHeight: number
  maxScrollTop: number
  scrollTopEffective: number
  listComputed: { maxHeight: string; overflowY: string; flexShrink: string; minHeight: string }
  sectionComputed: { flexShrink: string; minHeight: string }
}

/** 几何探针：测量 + 置底滚动 + 复测（观测动作发生性自检内嵌） */
const probeGeometry = (container: HTMLElement): Geometry => {
  const shell = container.querySelector('[data-testid="sidebar-shell"]') as HTMLElement
  const section = container.querySelector('[data-testid="delegated-section"]') as HTMLElement
  const list = section.querySelector(':scope > div:last-child') as HTMLElement
  const items = Array.from(list.querySelectorAll('[data-delegation-role]')) as HTMLElement[]

  const scrollable = list.scrollHeight - list.clientHeight > 1
  const maxScrollTop = list.scrollHeight - list.clientHeight
  if (scrollable) {
    list.scrollTop = maxScrollTop
  }
  const last = items[items.length - 1]
  const lastRect = last?.getBoundingClientRect()
  const listRect = list.getBoundingClientRect()
  const sectionRect = section.getBoundingClientRect()
  const shellRect = shell.getBoundingClientRect()
  const listCs = getComputedStyle(list)
  const sectionCs = getComputedStyle(section)

  return {
    innerHeight: window.innerHeight,
    shellBottom: shellRect.bottom,
    rootHeight: (shell.firstElementChild as HTMLElement)?.getBoundingClientRect().height ?? -1,
    sectionRect: { top: sectionRect.top, bottom: sectionRect.bottom, height: sectionRect.height },
    listRect: { top: listRect.top, bottom: listRect.bottom, height: listRect.height },
    scrollHeight: list.scrollHeight,
    clientHeight: list.clientHeight,
    scrollable,
    itemCount: items.length,
    itemHeights: items.map((el) => Math.round(el.getBoundingClientRect().height * 10) / 10),
    lastItemBottomAfterMaxScroll: lastRect ? lastRect.bottom : -1,
    lastItemHeight: lastRect ? lastRect.height : -1,
    maxScrollTop,
    scrollTopEffective: list.scrollTop,
    listComputed: {
      maxHeight: listCs.maxHeight,
      overflowY: listCs.overflowY,
      flexShrink: listCs.flexShrink,
      minHeight: listCs.minHeight
    },
    sectionComputed: { flexShrink: sectionCs.flexShrink, minHeight: sectionCs.minHeight }
  }
}

const buildChildren = async (n: number, opts: { twoRoles?: boolean } = {}): Promise<ChildSessionEntity[]> => {
  const { buildChildSessionEntity } = await import('../../../../../../../tests/factories/agentEntities')
  return Array.from({ length: n }, (_, i) =>
    opts.twoRoles && i % 2 === 1
      ? buildChildSessionEntity({
          id: `child-gov-${i}`,
          name: 'GN-004',
          governance_type: 'gn004',
          source: 'governance',
          parent_session_id: 'session-parent-test'
        })
      : buildChildSessionEntity({
          id: `child-task-${i}`,
          name: '探查任务摘要',
          governance_type: '探查任务摘要',
          source: 'delegation',
          parent_session_id: 'session-parent-test'
        })
  )
}

const buildMains = async (n: number): Promise<AgentSessionEntity[]> => {
  const { buildAgentSessionEntity } = await import('../../../../../../../tests/factories/agentEntities')
  return Array.from({ length: n }, (_, i) => buildAgentSessionEntity({ id: `main-${i}`, name: `主会话${i}` }))
}

/**
 * J1-DOM 强化断言（spec §三.E1 + 祖先裁剪/压缩双侧加固）。
 * 器械自检：锚点命中数 == N（命中 0 时报「当前不可判定」语义——断言即红，归因器械而非产品）。
 */
const assertJ1Dom = (container: HTMLElement, n: number): Geometry => {
  const g = probeGeometry(container)
  console.log(`[F18A2-PROBE] N=${n} ${JSON.stringify(g)}`)

  // 器械自检①：委派条目锚点命中
  expect(g.itemCount, `器械自检：N=${n} 委派条目锚点命中数`).toBe(n)
  const list = container.querySelector('[data-testid="delegated-section"] > div:last-child') as HTMLElement

  if (!g.scrollable) {
    // 全可见分支：末条必须在列表盒内且在裁剪壳内
    expect(g.lastItemBottomAfterMaxScroll, `N=${n} 全可见：末条 bottom <= 列表 bottom`).toBeLessThanOrEqual(
      g.listRect.bottom + EPS
    )
  } else {
    // 可滚动分支：器械自检②（滚动动作确实发生）+ 末条经滚动可达
    expect(g.scrollTopEffective, `器械自检：N=${n} 置底滚动确实发生`).toBeGreaterThan(0)
    expect(g.lastItemBottomAfterMaxScroll, `N=${n} 置底后末条 bottom <= 列表 bottom`).toBeLessThanOrEqual(
      list.getBoundingClientRect().bottom + EPS
    )
  }
  // 加固③：祖先裁剪（列表自身滚得到但被壳裁掉 = 假绿，必须单列）
  expect(g.lastItemBottomAfterMaxScroll, `N=${n} 末条 bottom <= 裁剪壳 bottom（祖先裁剪加固）`).toBeLessThanOrEqual(
    g.shellBottom + EPS
  )
  expect(g.listRect.bottom, `N=${n} 列表盒 bottom <= 裁剪壳 bottom`).toBeLessThanOrEqual(g.shellBottom + EPS)
  // 加固④：条目高不被压缩（批4 SB-B 双侧判据）
  for (const [i, h] of g.itemHeights.entries()) {
    expect(h, `N=${n} 条目#${i} 高 >= ${MIN_ITEM_HEIGHT}px（防压缩）`).toBeGreaterThanOrEqual(MIN_ITEM_HEIGHT)
  }
  return g
}

describe('F18 A2 / E1 委派区吞行（J1-DOM 布局级）', () => {
  beforeAll(async () => {
    const style = document.createElement('style')
    style.dataset.f18a2 = 'tailwind-layout-replicate'
    style.textContent = TAILWIND_LAYOUT_REPLICATE
    document.head.appendChild(style)

    await i18nInstance.use(initReactI18next).init({
      lng: 'zh-CN',
      fallbackLng: 'zh-CN',
      resources: { 'zh-CN': { translation: zhCnResources } },
      interpolation: { escapeValue: false }
    })
    expect(i18nInstance.t('agent.session.delegated.title')).toBe('Delegated · 委派')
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
    mocks.chatState.activeSessionIdMap = { 'agent-a': 'session-parent-test' }
  })

  it('N=1（壳600/主会话0）：单条全可见，无滚动不误报', async () => {
    mocks.childSessionsState.childSessions = await buildChildren(1)
    const { container } = renderWithI18n(
      <SidebarShell height={600}>
        <Sessions agentId="agent-a" />
      </SidebarShell>
    )
    assertJ1Dom(container, 1)
  })

  it('N=4（壳600/主会话0）：每条可见或可滚动到达', async () => {
    mocks.childSessionsState.childSessions = await buildChildren(4)
    const { container } = renderWithI18n(
      <SidebarShell height={600}>
        <Sessions agentId="agent-a" />
      </SidebarShell>
    )
    assertJ1Dom(container, 4)
  })

  it('N=8（壳600/主会话0）：每条可见或可滚动到达', async () => {
    mocks.childSessionsState.childSessions = await buildChildren(8)
    // F18 A5 连带（§2.3 变更档论证）：阈值=8 ⇒ 不折叠——本档判据语义「每条可见/可达」在不折叠配置下
    // 原样保留；默认 6 折叠态行为由 Sessions.f18a5.test.tsx 正面钉住（含展开后 8 条全可见）。
    const { container } = renderWithI18n(
      <SidebarShell height={600}>
        <Sessions agentId="agent-a" delegationWindowLimit={8} />
      </SidebarShell>
    )
    assertJ1Dom(container, 8)
  })

  it('N=8（壳600/主会话30）：主列表有界滚动下委派区每条可达', async () => {
    mocks.sessionsState.sessions = await buildMains(30)
    mocks.childSessionsState.childSessions = await buildChildren(8)
    const { container } = renderWithI18n(
      <SidebarShell height={600}>
        <Sessions agentId="agent-a" delegationWindowLimit={8} />
      </SidebarShell>
    )
    assertJ1Dom(container, 8)
  })

  it('N=8 双节（worker+reviewer 混合，含分节标题）：每条可达', async () => {
    mocks.childSessionsState.childSessions = await buildChildren(8, { twoRoles: true })
    const { container } = renderWithI18n(
      <SidebarShell height={600}>
        <Sessions agentId="agent-a" />
      </SidebarShell>
    )
    assertJ1Dom(container, 8)
  })

  it('N=8（壳200 构造性短壳）：分节自然高 > 根高时末条仍须可达（H1 机制区间）', async () => {
    mocks.childSessionsState.childSessions = await buildChildren(8)
    const { container } = renderWithI18n(
      <SidebarShell height={200}>
        <Sessions agentId="agent-a" delegationWindowLimit={8} />
      </SidebarShell>
    )
    assertJ1Dom(container, 8)
  })
})
