/**
 * F18 A7 —— 侧栏 50px 恒裁修复（AgentSidePanel 高度链；变更档 20261005_模块0_F18A7侧栏50px恒裁修复.md）。
 *
 * 缺陷（B2 活测 J1 红）：AgentSidePanel 根盒 height: calc(100vh - var(--navbar-height))（=558px）
 * 假设面板只挂主 Navbar(44px) 之下；但 AgentPage 中它嵌于 content-container（主 Navbar 44 +
 * AgentNavbar 44 + 底隙 6 ⇒ 可用 508px）内的 motion.div（overflow:hidden，AgentPage.tsx:109-116）
 * ⇒ 558-508 = 50px 恒溢出，overflowY:hidden ⇒ wheel 不可达 ⇒ 侧栏底部 50px 恒裁
 * （wheel 至底末条裁 8px + fold 行不可见）。
 *
 * 判据（J1 根因层，DOM 布局级，不依赖 F16 活测）：
 *   面板根盒必须**填满父盒**且不给父盒留不可达溢出——
 *   ① 壳（模拟 motion.div：display:block 定高 + overflow:hidden）不可达溢出
 *      shell.scrollHeight - shell.clientHeight <= EPS；
 *   ② 面板根 computed height == 壳 clientHeight（填满；防 auto 收缩与公式定高两种假绿）；
 *   ③ 面板根 rect.bottom <= 壳 rect.bottom + EPS（祖先裁剪加固）。
 *
 * 红先证：改前（calc 公式）壳1 = vh-194 ⇒ ①溢出 = 150-44 = 106px 红；壳2 = vh+30（高于公式值）
 *   ⇒ ②面板 676 ≠ 壳高 红。改后（height:100%）双壳全绿。
 *
 * 窗口常量标定：EPS = 2px（亚像素渲染底噪 ×2 安全系数，同 f18a2 口径）；
 *   壳1 溢出 106px / 壳2 差 30px 均 >> EPS，红绿可区分（非恒真判据）。
 * Tailwind 布局类等值复注（测试环境剥除 tailwindcss 插件，同 f18a2 头注口径）。
 *
 * f30 B6 D5b（2026-10-18）等价加严改编：会话栏由「智能体|会话」双 tab 改写为 AgentRow + Sessions——
 * 几何断言（①壳溢出 ②填满 ③底界）原样保留，仅补齐 AgentRow 依赖面替身（useAgents/useActiveAgent/
 * useApiServer/AgentModal/AgentSettingsPopup/AgentLabel）；原 Agents 列表 mock 随组件退役。
 */
import { render } from '@testing-library/react'
import i18n from 'i18next'
import type { PropsWithChildren } from 'react'
import { I18nextProvider, initReactI18next } from 'react-i18next'
import { beforeAll, describe, expect, it, vi } from 'vitest'

import zhCn from '@renderer/i18n/locales/zh-cn.json'
import AgentSidePanel from '../AgentSidePanel'

const EPS = 2

const mocks = vi.hoisted(() => ({
  chatState: { activeAgentId: 'agent-a' } as { activeAgentId: string }
}))

vi.mock('@renderer/hooks/useRuntime', () => ({
  useRuntime: () => ({ chat: mocks.chatState })
}))

vi.mock('@renderer/hooks/useSettings', () => ({
  useNavbarPosition: () => ({ isLeftNavbar: false, isTopNavbar: false }),
  useSettings: () => ({ topicPosition: 'left' })
}))

vi.mock('@renderer/utils', () => ({
  cn: (...classes: Array<string | false | null | undefined>) => classes.filter(Boolean).join(' ')
}))

vi.mock('@renderer/hooks/agents/useAgents', () => ({
  useAgents: () => ({
    agents: [{ id: 'agent-a', name: 'Eureka Agent', type: 'eureka' }],
    deleteAgent: vi.fn(),
    isLoading: false,
    error: null,
    reorderAgents: vi.fn(),
    addAgent: vi.fn(),
    getAgent: vi.fn()
  })
}))

vi.mock('@renderer/hooks/agents/useActiveAgent', () => ({
  useActiveAgent: () => ({ setActiveAgentId: vi.fn() })
}))

vi.mock('@renderer/hooks/useApiServer', () => ({
  useApiServer: () => ({ apiServerRunning: true, startApiServer: vi.fn() })
}))

vi.mock('@renderer/components/Popups/agent/AgentModal', () => ({ default: { show: vi.fn() } }))

vi.mock('@renderer/pages/settings/AgentSettings/AgentSettingsPopup', () => ({ default: { show: vi.fn() } }))

vi.mock('@renderer/pages/settings/AgentSettings/shared', () => ({
  AgentLabel: ({ agent }: { agent?: { name?: string } }) => <span>{agent?.name}</span>,
  isSoulModeEnabled: () => false
}))

vi.mock('@renderer/pages/agents/components/Sessions', () => ({
  default: () => <div data-testid="sessions-filler" style={{ height: 400 }}>sessions</div>
}))

// Tailwind 布局工具类等值复注 + CSS 变量（--navbar-height=44px 照抄实测值，A7 归因锚）
const STYLE_REPLICATE = `
  :root { --navbar-height: 44px; --assistants-width: 210px; }
  .flex { display: flex; }
  .flex-col { flex-direction: column; }
  .h-full { height: 100%; }
  .flex-1 { flex: 1 1 0%; }
  .overflow-hidden { overflow: hidden; }
`

const i18nInstance = i18n.createInstance()
const zhCnResources = ((zhCn as { default?: unknown }).default ?? zhCn) as Record<string, unknown>

const renderWithI18n = (ui: React.ReactElement) => render(<I18nextProvider i18n={i18nInstance}>{ui}</I18nextProvider>)

/** 壳 = motion.div 保真模拟（display:block 定高 + overflow:hidden + 定宽） */
const MotionDivShell = ({ height, children }: PropsWithChildren<{ height: number }>) => (
  <div data-testid="motion-shell" style={{ height, width: 300, overflow: 'hidden' }}>
    {children}
  </div>
)

interface PanelGeometry {
  vh: number
  shellH: number
  shellOverflow: number
  panelH: number
  panelBottom: number
  shellBottom: number
}

const probePanel = (container: HTMLElement): PanelGeometry => {
  const shell = container.querySelector('[data-testid="motion-shell"]') as HTMLElement
  const panel = shell.firstElementChild as HTMLElement
  const sr = shell.getBoundingClientRect()
  const pr = panel.getBoundingClientRect()
  return {
    vh: window.innerHeight,
    shellH: shell.clientHeight,
    shellOverflow: shell.scrollHeight - shell.clientHeight,
    panelH: pr.height,
    panelBottom: pr.bottom,
    shellBottom: sr.bottom
  }
}

const assertPanelFits = (container: HTMLElement, label: string): PanelGeometry => {
  const g = probePanel(container)
  console.log(`[F18A7-PROBE] ${label} ${JSON.stringify(g)}`)
  // 器械自检：面板根在场（壳首子 = AgentSidePanel 根盒）
  const shell = container.querySelector('[data-testid="motion-shell"]') as HTMLElement
  expect(shell.firstElementChild, `${label} 器械自检：面板根在场`).toBeTruthy()
  expect(g.shellOverflow, `${label} ①壳不可达溢出 <= ${EPS}px`).toBeLessThanOrEqual(EPS)
  expect(Math.abs(g.panelH - g.shellH), `${label} ②面板高 == 壳高（填满）`).toBeLessThanOrEqual(EPS)
  expect(g.panelBottom, `${label} ③面板 bottom <= 壳 bottom`).toBeLessThanOrEqual(g.shellBottom + EPS)
  return g
}

describe('F18 A7 侧栏 50px 恒裁（AgentSidePanel 高度链）', () => {
  beforeAll(async () => {
    const style = document.createElement('style')
    style.dataset.f18a7 = 'layout-replicate'
    style.textContent = STYLE_REPLICATE
    document.head.appendChild(style)

    await i18nInstance.use(initReactI18next).init({
      lng: 'zh-CN',
      fallbackLng: 'zh-CN',
      resources: { 'zh-CN': { translation: zhCnResources } },
      interpolation: { escapeValue: false }
    })
  })

  it('壳1（vh-194 < vh-44，模拟 AgentPage 双导航栏窄壳）：面板填满壳且零不可达溢出', () => {
    const shellH = window.innerHeight - 194
    const { container } = renderWithI18n(
      <MotionDivShell height={shellH}>
        <AgentSidePanel />
      </MotionDivShell>
    )
    assertPanelFits(container, '壳1')
  })

  it('壳2（vh+30 高壳，高于 calc 公式值）：面板仍精确填满壳（不按公式收缩）', () => {
    const shellH = window.innerHeight + 30
    const { container } = renderWithI18n(
      <MotionDivShell height={shellH}>
        <AgentSidePanel />
      </MotionDivShell>
    )
    assertPanelFits(container, '壳2')
  })
})

/**
 * 2026-12-02 f30 item4 收尾：删除 cherry 原生「多 Agent 管理」语义（切换/新建/设置/删除 + ＋），
 * 保留 f30 的身份行展示（AgentLabel：星 + agent 名）。
 *
 * 行为判据（DOM 级，不依赖菜单文案 i18n）：
 *   ① `data-agent-row` 身份行仍在，且展示 agent 名；
 *   ② 身份行内无 button / 无 Dropdown 触发（aria-haspopup / ant-dropdown-trigger）；
 *   ③ 整个面板不再出现任何 button（管理入口「＋」等随之消失）。
 * 反事实对照：改前 AgentRow 的 Dropdown 内 1 个按钮 + 「＋」1 个按钮 ⇒ ②/③ 必红。
 */
describe('多 agent 管理面已移除 · AgentRow 仅身份展示', () => {
  const renderPanel = (height: number) =>
    renderWithI18n(
      <MotionDivShell height={height}>
        <AgentSidePanel />
      </MotionDivShell>
    )

  it('身份行仍在且展示 agent 名', () => {
    const { container } = renderPanel(window.innerHeight - 194)
    const row = container.querySelector('[data-agent-row]') as HTMLElement
    expect(row, 'data-agent-row 身份行在场').toBeTruthy()
    expect(row.textContent ?? '', '身份行展示 agent 名').toContain('Eureka Agent')
  })

  it('不再渲染 Dropdown 触发与任何管理按钮', () => {
    const { container } = renderPanel(window.innerHeight - 194)
    const row = container.querySelector('[data-agent-row]') as HTMLElement
    expect(row, '身份行在场（器械自检）').toBeTruthy()
    expect(row.querySelector('button'), '身份行内无 button').toBeNull()
    expect(row.querySelector('[aria-haspopup]'), '无 Dropdown 触发（aria-haspopup）').toBeNull()
    expect(row.querySelector('.ant-dropdown-trigger'), '无 antd Dropdown 触发类').toBeNull()
    expect(container.querySelectorAll('button'), '面板内不再出现任何 button').toHaveLength(0)
  })
})
