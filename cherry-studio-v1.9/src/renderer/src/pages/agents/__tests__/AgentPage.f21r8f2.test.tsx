/**
 * F21 R8 收尾批 F2 —— InstanceBadge 空态/特殊态可见性（AgentPage 三空态分支）· 通道 A browser mode。
 *
 * 变更文档：.trae/documents/20261007_模块8_徽标空态可达修复.md。
 * 发端：R8 演示批实测（test_reports/f21/r8/demo/demo_report.md §2.3 + §六.3）——fresh 实例
 * agents.length===0 → AgentPage 空态分支（:89-98）无 InstanceBadge（结构性不可达）；
 * 且 fresh store navbarPosition 初值='top'（settings.ts:446）→ 空态 <Navbar> 静默 null
 * （Navbar.tsx:20-22），徽标更不可达（特殊态）。
 *
 * 口径：渲染**真实 AgentPage**（外围面替身；被测链 AgentPage→Navbar/NavbarHeader→InstanceBadge
 * 全真渲染）。覆盖：三空态分支（enabled=false / server stopped / agents=[]）+ top 模式特殊态。
 * R9-1 适配（2026-10-07 徽标精简）：常规 = 纯色点零文字——tag 断言由旧文本锚
 * （instance-badge-tag）改为根属性 data-eureka-tag（textContext === '' 反断旧文案）。
 *
 * 红先证（popper-sword-coding）：
 * - RED（实现前产品级反事实）：本套件对现盘 AgentPage 跑 → 徽标断言失败（分支无挂载点）；
 *   证据 red_ui.txt；
 * - 判别格（永久在档）：改前空态导航条 stub（仅居中标题、无徽标）→ 徽标选择器零命中；
 * - 数据反事实（永久在档）：同渲染面 + getInfo reject → 徽标零渲染（观测动作已发生：
 *   getInfo 已调用）——证明「徽标在场」判据数据驱动、非标记恒真。
 *
 * mock 纪律（AGENTS.md §4.8）：仅替身与本缺陷无关的外围面——hooks（alias 形）+ 重组件邻件
 * （AgentChat/AgentNavbar/AgentSidePanel/ErrorBoundary，default 单导出面／命名面）+ 裸包；
 * 徽标 DOM 锚语义与 R8-3 完全一致（[data-eureka="instance-badge"] 及 tone/mode/dot/label/tag）。
 */
import { cleanup, render, waitFor } from '@testing-library/react'
import i18n from 'i18next'
import type { PropsWithChildren } from 'react'
import { I18nextProvider, initReactI18next } from 'react-i18next'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import AgentPage from '../AgentPage'

const state = vi.hoisted(() => ({
  enabled: true,
  running: true,
  loading: false,
  agents: [] as unknown[],
  isTopNavbar: false
}))

const apiMock = vi.hoisted(() => ({ eurekaInstance: { getInfo: vi.fn() } }))

// 重组件邻件替身（空态分支不渲染它们；替身只为切断与缺陷无关的重依赖链）
vi.mock('../AgentChat', () => ({ default: () => null }))
vi.mock('../AgentSidePanel', () => ({ default: () => null }))
vi.mock('../AgentNavbar', () => ({ default: () => null }))
vi.mock('@renderer/components/ErrorBoundary', () => ({ ErrorBoundary: ({ children }: PropsWithChildren) => children }))
vi.mock('@renderer/components/Popups/agent/AgentModal', () => ({ default: { show: vi.fn() } }))
vi.mock('react-router-dom', () => ({ useNavigate: () => vi.fn() }))

// 判定输入面（三空态分支的全部输入）
vi.mock('@renderer/hooks/agents/useActiveAgent', () => ({ useActiveAgent: () => ({ setActiveAgentId: vi.fn() }) }))
vi.mock('@renderer/hooks/agents/useAgents', () => ({
  useAgents: () => ({ agents: state.agents }),
  // 第二批②A：AgentPage 现另引 pickDefaultAgentId（纯函数）；替身补齐导出面（tests agents=[]，不调用）
  pickDefaultAgentId: () => null
}))
vi.mock('@renderer/hooks/useApiServer', () => ({
  useApiServer: () => ({
    apiServerConfig: { enabled: state.enabled },
    apiServerRunning: state.running,
    apiServerLoading: state.loading,
    startApiServer: vi.fn()
  })
}))
vi.mock('@renderer/hooks/useRuntime', () => ({
  useRuntime: () => ({ chat: { activeAgentId: null }, minappShow: false }),
  modelGenerating: vi.fn()
}))
vi.mock('@renderer/hooks/useSettings', () => ({
  useSettings: () => ({ topicPosition: 'left' }),
  useNavbarPosition: () => ({
    navbarPosition: state.isTopNavbar ? 'top' : 'left',
    isLeftNavbar: !state.isTopNavbar,
    isTopNavbar: state.isTopNavbar
  })
}))
vi.mock('@renderer/hooks/useFullscreen', () => ({ useFullscreen: () => false }))
vi.mock('@renderer/hooks/useNavBackgroundColor', () => ({ default: () => 'var(--navbar-background)' }))
vi.mock('@renderer/hooks/useShortcuts', () => ({ useShortcut: vi.fn() }))
vi.mock('@renderer/hooks/useStore', () => ({
  useShowAssistants: () => ({ showAssistants: false, toggleShowAssistants: vi.fn() }),
  useShowTopics: () => ({ showTopics: false, toggleShowTopics: vi.fn() })
}))
vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { SHOW_ASSISTANTS: 'show-assistants', SHOW_TOPIC_SIDEBAR: 'show-topic-sidebar' },
  EventEmitter: { emit: vi.fn(), on: vi.fn(() => () => {}) }
}))
vi.mock('@renderer/utils', () => ({ cn: (...args: unknown[]) => args.filter(Boolean).join(' ') }))
vi.mock('motion/react', () => ({
  AnimatePresence: ({ children }: PropsWithChildren) => children,
  motion: { div: ({ children }: PropsWithChildren) => children }
}))

/** 常规实例基线（经既有 IPC 面注入；徽标数据源与 R8-3 同链）。 */
const REGULAR_INFO = {
  instanceTag: 'dev-default',
  mode: 'dev' as const,
  spectrumOffset: 0,
  pid: 1234,
  ports: { vite: 5173, kernel: 4096, bridge: 8770 }
}

beforeAll(async () => {
  // 空态文案锚 + 徽标 label 走现网等价路径（key 缺席 → 默认文案；i18n:sync 另账）
  await i18n.use(initReactI18next).init({
    lng: 'zh-CN',
    fallbackLng: 'zh-CN',
    resources: {
      'zh-CN': {
        translation: {
          'common.agent_one': '智能体',
          'agent.empty.title': '还没有 Agent',
          'agent.warning.enable_server': '请先启用 API 服务器',
          'agent.warning.server_not_running': 'API 服务器未运行'
        }
      }
    },
    interpolation: { escapeValue: false }
  })
})

beforeEach(() => {
  state.enabled = true
  state.running = true
  state.loading = false
  state.agents = []
  state.isTopNavbar = false
  apiMock.eurekaInstance.getInfo.mockReset().mockResolvedValue(REGULAR_INFO)
  vi.stubGlobal('api', {
    eurekaInstance: apiMock.eurekaInstance,
    window: { setMinimumSize: vi.fn(), resetMinimumSize: vi.fn() },
    windowControls: { isMaximized: vi.fn().mockResolvedValue(false), onMaximizedChange: vi.fn(() => () => {}) }
  })
})

afterEach(() => {
  cleanup()
})

/** 渲染真实 AgentPage（i18n provider 包裹）+ 器械自检：页面壳在场。 */
const renderPage = async () => {
  const utils = render(
    <I18nextProvider i18n={i18n}>
      <AgentPage />
    </I18nextProvider>
  )
  await waitFor(() => {
    expect(utils.container.querySelector('#agent-page'), 'AgentPage 壳应挂载（观测动作发生）').not.toBeNull()
  })
  return utils
}

/** 目标锚：空态导航条右区（.agent-navbar-right，与 AgentNavbar 同名约定）内的徽标。 */
const badgeInNavbarRight = (root: HTMLElement): HTMLElement | null =>
  root.querySelector('.agent-navbar-right [data-eureka="instance-badge"]')

/** 改前空态导航条 stub（仅居中标题、无右区徽标）——判别格的「缺席」变体。 */
const PreChangeStatusNavbarStub = () => (
  <div id="agent-page">
    <div data-eureka="prechange-status-navbar">
      <span>智能体</span>
    </div>
  </div>
)

describe('F21-R8-F2 空态/特殊态徽标可见性（browser mode）', () => {
  it('GREEN 空态① agents=[]（左模式）→ AgentEmpty 主体保留 + 导航条右区徽标在场（R9-1 纯色点形态）', async () => {
    const { container } = await renderPage()
    // 分支判别 + 既有空态主体保留（文案零改动）
    expect(container.textContent).toContain('还没有 Agent')
    expect(container.textContent).toContain('智能体')
    // 目标断言：徽标在场（getInfo 就绪后；waitFor 兼作器械自检——命中后才做形态断言）
    const badge = await waitFor(() => {
      const el = badgeInNavbarRight(container)
      expect(el, '空态导航条右区应有徽标').not.toBeNull()
      return el as HTMLElement
    })
    // R9-1：常规 = 纯色点零文字；tag 经根属性承载（旧「· dev-default」连写形反断）
    expect(badge.textContent).toBe('')
    expect(badge.textContent).not.toContain('· dev-default')
    expect(badge.dataset.eurekaTone).toBe('regular')
    expect(badge.dataset.eurekaTag).toBe('dev-default')
  })

  it('GREEN 空态② enabled=false → AgentServerDisabled + 徽标在场（同款覆盖）', async () => {
    state.enabled = false
    const { container } = await renderPage()
    expect(container.textContent).toContain('请先启用 API 服务器')
    await waitFor(() => {
      expect(badgeInNavbarRight(container), 'disabled 态导航条右区应有徽标').not.toBeNull()
    })
  })

  it('GREEN 空态③ !loading && !running → AgentServerStopped + 徽标在场（同款覆盖）', async () => {
    state.running = false
    const { container } = await renderPage()
    expect(container.textContent).toContain('API 服务器未运行')
    await waitFor(() => {
      expect(badgeInNavbarRight(container), 'stopped 态导航条右区应有徽标').not.toBeNull()
    })
  })

  it('GREEN 特殊态 top 模式（fresh store 初值）× agents=[] → NavbarHeader 承载，徽标仍可达', async () => {
    state.isTopNavbar = true
    const { container } = await renderPage()
    expect(container.textContent).toContain('还没有 Agent')
    await waitFor(() => {
      expect(badgeInNavbarRight(container), 'top 模式空态应有徽标（NavbarHeader 承载）').not.toBeNull()
    })
  })

  it('判别格：改前空态导航条 stub（仅居中标题）→ 徽标选择器零命中（「徽标在场」判据区分力）', () => {
    const { container } = render(<PreChangeStatusNavbarStub />)
    // 器械自检：stub 自身锚点在场（否则零命中无意义）
    expect(container.querySelector('[data-eureka="prechange-status-navbar"]'), 'stub 锚应在场').not.toBeNull()
    expect(container.querySelector('[data-eureka="instance-badge"]')).toBeNull()
    expect(badgeInNavbarRight(container)).toBeNull()
  })

  it('数据反事实：getInfo reject → 同渲染面徽标零渲染（观测动作已发生：getInfo 已调用）', async () => {
    apiMock.eurekaInstance.getInfo.mockRejectedValue(new Error('ipc down'))
    const { container } = await renderPage()
    expect(container.textContent).toContain('还没有 Agent')
    // 器械自检：观测动作确实发生（IPC 被调用）后才判零渲染
    await waitFor(() => expect(apiMock.eurekaInstance.getInfo).toHaveBeenCalled())
    // 有界 settle 窗（30ms）后复查：无延期渲染泄漏（缺省即失败关闭）
    await new Promise((r) => setTimeout(r, 30))
    expect(badgeInNavbarRight(container)).toBeNull()
    expect(container.querySelector('[data-eureka="instance-badge"]')).toBeNull()
  })
})
