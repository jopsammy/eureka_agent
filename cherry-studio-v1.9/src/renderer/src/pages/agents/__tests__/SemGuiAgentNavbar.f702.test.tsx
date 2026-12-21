/**
 * S1-GUI 补测叶 · AgentNavbar 隔离渲染（renderer-browser 真 Chromium）。
 *
 * 覆盖 S1 中因 app-shell 耦合 BLOCKED 的按钮语义：
 * - GUI-039 AgentNavbar 搜索 `SearchPopup.show()`（点击图标 + search_message 快捷键）
 * - GUI-040 自适应宽度 narrowMode 切换（先 modelGenerating 守卫，再 dispatch）
 * - GUI-041 话题侧栏显隐（topicPosition=right 时显/隐话题栏；left 不渲染）
 * - GUI-051 BlackboxCornerMount 黑盒生命链挂载（位于 .agent-navbar-right、搜索图标之前）
 * - GUI-074 顶栏搜索图标（窄屏隐藏契约 max-[1000px]:hidden + 仍可打开搜索）
 *
 * 装置：不整壳起 dev；用最小依赖桩（Navbar 容器 / NavbarIcon / HStack / Tooltip /
 * search popup / store / settings / runtime）隔离渲染 AgentNavbar，重子件
 * （ClusterTreeTrigger / BlackboxCornerMount / InstanceBadge / HsgEntry / Spawn /
 * LaunchTui / AgentSidePanelDrawer）一律桩化，只保留被测按钮的真实接线。
 *
 * 红先证：每个用例内嵌 `expectRed` 反事实断言（把期望翻到不成立必须抛 AssertionError，
 * 证明判据非恒真），正向断言在真组件上绿。
 */
import { act, cleanup, fireEvent, render, waitFor } from '@testing-library/react'
import i18n from 'i18next'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

const mocks = vi.hoisted(() => ({
  searchShow: vi.fn(),
  dispatch: vi.fn(),
  toggleAssistants: vi.fn(),
  toggleTopics: vi.fn(),
  drawerShow: vi.fn(),
  shortcuts: {} as Record<string, () => void>,
  modelGenerating: vi.fn(() => Promise.resolve()),
  state: {
    narrowMode: false,
    topicPosition: 'left' as 'left' | 'right',
    showAssistants: true,
    showTopics: false
  }
}))

// ---- 容器/图标/布局/Tooltip：最小桩（保留 onClick / className 语义） ----
vi.mock('@renderer/components/app/Navbar', () => {
  const Pass = ({ children, className, ...rest }: any) => (
    <div className={className} {...rest}>
      {children}
    </div>
  )
  return {
    Navbar: Pass,
    NavbarHeader: Pass,
    NavbarLeft: Pass,
    NavbarCenter: Pass,
    NavbarRight: Pass,
    NavbarMain: Pass
  }
})

vi.mock('@renderer/components/NavbarIcon', () => ({
  default: ({ children, ...rest }: any) => (
    <button type="button" {...rest}>
      {children}
    </button>
  )
}))

vi.mock('@renderer/components/Layout', () => ({
  // 丢弃布局专用非 DOM 属性（alignItems/gap），避免 React 未知属性告警
  HStack: ({ children, alignItems, gap, ...rest }: any) => (
    <div data-testid="hstack" {...rest}>
      {children}
    </div>
  )
}))

vi.mock('antd', () => ({
  Tooltip: ({ title, children }: any) => (
    <span data-tooltip={typeof title === 'string' ? title : ''}>{children}</span>
  )
}))

vi.mock('@renderer/components/Popups/SearchPopup', () => ({
  default: { show: mocks.searchShow }
}))

// ---- 行为面 hooks ----
vi.mock('@renderer/hooks/useSettings', () => ({
  useSettings: () => ({ narrowMode: mocks.state.narrowMode, topicPosition: mocks.state.topicPosition }),
  useNavbarPosition: () => ({ isTopNavbar: false }),
  // Browser Mode 链接期兜底
  getStoreSetting: vi.fn(),
  useMessageStyle: () => ({ messageStyle: '' }),
  useEnableDeveloperMode: () => ({ enableDeveloperMode: false }),
  getEnableDeveloperMode: () => false
}))

vi.mock('@renderer/hooks/useRuntime', () => ({
  modelGenerating: mocks.modelGenerating,
  useRuntime: () => ({ chat: {} })
}))

vi.mock('@renderer/hooks/useShortcuts', () => ({
  useShortcut: (name: string, handler: () => void) => {
    mocks.shortcuts[name] = handler
  },
  // Browser Mode 链接期兜底
  useShortcuts: vi.fn(),
  useShortcutDisplay: vi.fn(() => '')
}))

vi.mock('@renderer/hooks/useStore', () => ({
  useShowAssistants: () => ({ showAssistants: mocks.state.showAssistants, toggleShowAssistants: mocks.toggleAssistants }),
  useShowTopics: () => ({ showTopics: mocks.state.showTopics, toggleShowTopics: mocks.toggleTopics }),
  // Browser Mode 链接期兜底
  getStoreProviders: () => [],
  useAssistantsTabSortType: () => ({ sortType: 'list', setSortType: vi.fn() })
}))

vi.mock('@renderer/store', () => ({
  useAppDispatch: () => mocks.dispatch,
  useAppSelector: (selector: (s: unknown) => unknown) => selector({}),
  useAppStore: () => ({ getState: () => ({}) }),
  persistor: {},
  handleSaveData: vi.fn(),
  default: { dispatch: vi.fn(), getState: vi.fn(() => ({})), subscribe: vi.fn(() => vi.fn()) }
}))

vi.mock('@renderer/store/settings', () => ({
  setNarrowMode: (payload: boolean) => ({ type: 'settings/setNarrowMode', payload })
}))

// ---- 重子件桩：只保留挂载点，切断 app-shell 依赖链 ----
vi.mock('../blackboxHost', () => ({
  BlackboxCornerMount: () => <span data-testid="blackbox-corner-mount" />
}))
vi.mock('../components/AgentSidePanelDrawer', () => ({
  default: { show: mocks.drawerShow }
}))
vi.mock('../components/InstanceBadge', () => ({ default: () => <span data-testid="instance-badge" /> }))
vi.mock('../components/ClusterTreeTrigger', () => ({ default: () => <span data-testid="cluster-tree-entry" /> }))
vi.mock('../components/HsgEntry', () => ({ default: () => <span data-testid="hsg-entry" /> }))
vi.mock('../components/SpawnInstanceButton', () => ({ default: () => <span data-testid="spawn-instance" /> }))
vi.mock('../components/LaunchTuiButton', () => ({ default: () => <span data-testid="launch-tui" /> }))

vi.mock('motion/react', () => ({
  AnimatePresence: ({ children }: any) => children,
  motion: {
    div: ({ children, initial, animate, exit, transition, ...rest }: any) => <div {...rest}>{children}</div>
  }
}))

import AgentNavbar from '../AgentNavbar'

/** 红先证：反事实断言必须抛（判据非恒真）。命中即落日志，留可审计的红证据。 */
function expectRed(fn: () => void) {
  let threw = false
  let msg = ''
  try {
    fn()
  } catch (e) {
    threw = true
    msg = e instanceof Error ? e.message : String(e)
  }
  expect(threw, '反事实断言必须失败（判据非恒真）').toBe(true)
  console.log('[红先证] 反事实断言已抛:', msg.split('\n')[0])
}

function rightRegion(container: HTMLElement): HTMLElement {
  const el = container.querySelector('.agent-navbar-right') as HTMLElement | null
  expect(el, 'AgentNavbar 必须渲染右区 .agent-navbar-right').not.toBeNull()
  return el!
}

function searchButton(container: HTMLElement): HTMLButtonElement | null {
  return container.querySelector('[data-tooltip="chat.assistant.search.placeholder"] button')
}

beforeAll(async () => {
  await i18n.init({
    lng: 'zh-CN',
    fallbackLng: 'zh-CN',
    resources: { 'zh-CN': { translation: {} } },
    interpolation: { escapeValue: false }
  })
})

beforeEach(() => {
  mocks.searchShow.mockReset()
  mocks.dispatch.mockReset()
  mocks.toggleAssistants.mockReset()
  mocks.toggleTopics.mockReset()
  mocks.drawerShow.mockReset()
  mocks.shortcuts = {}
  mocks.modelGenerating.mockReset().mockImplementation(() => Promise.resolve())
  mocks.state.narrowMode = false
  mocks.state.topicPosition = 'left'
  mocks.state.showAssistants = true
  mocks.state.showTopics = false
})

afterEach(() => cleanup())

describe('GUI-039 AgentNavbar 搜索 SearchPopup.show()', () => {
  it('点击搜索图标 -> SearchPopup.show 恰调用一次', () => {
    const { container } = render(<AgentNavbar />)
    const btn = searchButton(container)
    expect(btn, '搜索图标必须渲染').not.toBeNull()

    fireEvent.click(btn!)
    expect(mocks.searchShow).toHaveBeenCalledTimes(1)
    expectRed(() => expect(mocks.searchShow).toHaveBeenCalledTimes(2))
  })

  it('search_message 快捷键注册并触发全局搜索', () => {
    render(<AgentNavbar />)
    expect(mocks.shortcuts['search_message'], 'search_message 快捷键必须注册').toBeTypeOf('function')

    mocks.shortcuts['search_message']()
    expect(mocks.searchShow).toHaveBeenCalledTimes(1)
    expectRed(() => expect(mocks.searchShow).not.toHaveBeenCalled())
  })
})

describe('GUI-040 自适应宽度 narrowMode 切换（先 modelGenerating 守卫）', () => {
  it('点击 -> 先 modelGenerating 完成，再 dispatch(setNarrowMode(true))', async () => {
    let release: () => void = () => {}
    const gate = new Promise<void>((resolve) => {
      release = resolve
    })
    mocks.modelGenerating.mockReturnValueOnce(gate)

    const { container } = render(<AgentNavbar />)
    const adaptive = container.querySelector('[data-tooltip="navbar.expand"] button') as HTMLButtonElement
    expect(adaptive, '自适应宽度按钮必须渲染').not.toBeNull()

    fireEvent.click(adaptive)
    // 守卫：modelGenerating 未完成前不得 dispatch
    expect(mocks.dispatch, 'modelGenerating 未完成前不得切换 narrowMode').not.toHaveBeenCalled()

    await act(async () => {
      release()
      await Promise.resolve()
    })
    await waitFor(() => expect(mocks.dispatch).toHaveBeenCalledTimes(1))
    expect(mocks.dispatch.mock.calls[0][0]).toEqual({ type: 'settings/setNarrowMode', payload: true })
    expect(mocks.modelGenerating.mock.invocationCallOrder[0]).toBeLessThan(
      mocks.dispatch.mock.invocationCallOrder[0]
    )
    expectRed(() => expect(mocks.dispatch.mock.calls[0][0]).toEqual({ type: 'settings/setNarrowMode', payload: false }))
  })

  it('narrowMode=true 时点击 -> dispatch(setNarrowMode(false))（切回宽）', async () => {
    mocks.state.narrowMode = true
    const { container } = render(<AgentNavbar />)
    fireEvent.click(container.querySelector('[data-tooltip="navbar.expand"] button') as HTMLButtonElement)

    await waitFor(() => expect(mocks.dispatch).toHaveBeenCalledTimes(1))
    expect(mocks.dispatch.mock.calls[0][0]).toEqual({ type: 'settings/setNarrowMode', payload: false })
  })
})

describe('GUI-041 话题侧栏显隐（topicPosition=right）', () => {
  it('topicPosition=right 且话题栏隐藏 -> 显示「显示话题栏」并点击切换', () => {
    mocks.state.topicPosition = 'right'
    mocks.state.showTopics = false
    const { container } = render(<AgentNavbar />)

    const right = rightRegion(container)
    const showTopic = right.querySelector('[data-tooltip="navbar.show_sidebar"] button') as HTMLButtonElement
    expect(showTopic, 'topicPosition=right 且隐藏话题栏时须渲染显示开关').not.toBeNull()

    fireEvent.click(showTopic)
    expect(mocks.toggleTopics).toHaveBeenCalledTimes(1)
    expectRed(() => expect(mocks.toggleTopics).toHaveBeenCalledTimes(2))
  })

  it('topicPosition=right 且话题栏显示 -> 显示「隐藏话题栏」并点击切换', () => {
    mocks.state.topicPosition = 'right'
    mocks.state.showTopics = true
    const { container } = render(<AgentNavbar />)

    const right = rightRegion(container)
    const hideTopic = right.querySelector('[data-tooltip="navbar.hide_sidebar"] button') as HTMLButtonElement
    expect(hideTopic, 'topicPosition=right 且显示话题栏时须渲染隐藏开关').not.toBeNull()

    fireEvent.click(hideTopic)
    expect(mocks.toggleTopics).toHaveBeenCalledTimes(1)
  })

  it('topicPosition=left -> 不渲染话题栏开关（right-only 契约）', () => {
    mocks.state.topicPosition = 'left'
    mocks.state.showTopics = false
    const { container } = render(<AgentNavbar />)

    const right = rightRegion(container)
    expect(right.querySelector('[data-tooltip="navbar.show_sidebar"]')).toBeNull()
    expect(right.querySelector('[data-tooltip="navbar.hide_sidebar"]')).toBeNull()
    expectRed(() => expect(right.querySelector('[data-tooltip="navbar.show_sidebar"]')).not.toBeNull())
  })
})

describe('GUI-051 BlackboxCornerMount 黑盒生命链挂载点', () => {
  it('在 .agent-navbar-right 内挂载，且位于搜索图标之前', () => {
    const { container } = render(<AgentNavbar />)
    const mount = container.querySelector('[data-testid="blackbox-corner-mount"]')
    expect(mount, '顶栏必须挂载 BlackboxCornerMount').not.toBeNull()
    expect(mount!.closest('.agent-navbar-right'), '挂载点须在右区（融合稿 §3.1）').not.toBeNull()

    const btn = searchButton(container)
    expect(btn).not.toBeNull()
    expect(
      mount!.compareDocumentPosition(btn!) & Node.DOCUMENT_POSITION_FOLLOWING,
      '黑盒挂载点须位于搜索图标之前（DOM 顺序）'
    ).toBeTruthy()
    expectRed(() => expect(container.querySelector('[data-testid="blackbox-corner-mount"]')).toBeNull())
  })
})

describe('GUI-074 顶栏搜索图标（窄屏隐藏契约）', () => {
  it('搜索图标带 max-[1000px]:hidden（<=1000px 隐藏）且点击仍打开搜索', () => {
    const { container } = render(<AgentNavbar />)
    const btn = searchButton(container)
    expect(btn, '搜索图标必须渲染').not.toBeNull()
    expect(btn!.className, '搜索图标须带窄屏隐藏契约').toContain('max-[1000px]:hidden')

    fireEvent.click(btn!)
    expect(mocks.searchShow).toHaveBeenCalledTimes(1)
    expectRed(() => expect(btn!.className).not.toContain('max-[1000px]:hidden'))
  })
})
