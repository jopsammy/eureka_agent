/**
 * S1-GUI 补测叶 · GUI-031..034 Sidebar（renderer-browser 真 Chromium）。
 *
 * 断言钉消费方语义：
 * - GUI-031 用户头像点击 -> UserPopup.show()
 * - GUI-032 主题切换图标点击 -> useTheme().toggleTheme()
 * - GUI-033 迷你应用弹层隐藏：点击导航区 -> useMinappPopup().hideMinappPopup()
 * - GUI-034 导航图标点击 -> hideMinappPopup + modelGenerating + navigate(path)
 *
 * mock 纪律：Sidebar 依赖的 @renderer 别名 hooks 全量 mock（完整导出面）；真实 redux store
 * Provider 承载子件（MadokaSwitch/PinnedMinapps）；UserPopup 为真实类，spy 其静态 show。
 */
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import i18n from 'i18next'
import { Provider } from 'react-redux'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

const h = vi.hoisted(() => ({
  hideMinappPopup: vi.fn(),
  modelGenerating: vi.fn(async () => {}),
  toggleTheme: vi.fn()
}))

vi.mock('@renderer/hooks/useMinappPopup', () => ({ useMinappPopup: () => ({ hideMinappPopup: h.hideMinappPopup }) }))
vi.mock('@renderer/hooks/useRuntime', () => ({
  useRuntime: () => ({ minappShow: false, openedKeepAliveMinapps: [], currentMinappId: null, chat: { activeAgentId: null, activeSessionIdMap: {}, isMultiSelectMode: false } }),
  modelGenerating: h.modelGenerating
}))
vi.mock('@renderer/hooks/useSettings', () => ({
  useSettings: () => ({
    sidebarIcons: { visible: ['translate'], disabled: [] },
    defaultPaintingProvider: 'p',
    apiServer: { apiKey: '', port: 0, enabled: false },
    showOpenedMinappsInSidebar: false
  }),
  useNavbarPosition: () => ({ isTopNavbar: false, position: 'left', isLeft: true, isRight: false }),
  getStoreSetting: () => ({}),
  getEnableDeveloperMode: () => false,
  useEnableDeveloperMode: () => ({ enableDeveloperMode: false }),
  useMessageStyle: () => ({ isBubbleStyle: false })
}))
vi.mock('@renderer/hooks/useMinapps', () => ({ useMinapps: () => ({ pinned: [] }) }))
vi.mock('@renderer/hooks/useAvatar', () => ({ default: () => 'avatar.png' }))
vi.mock('@renderer/hooks/useFullscreen', () => ({ useFullscreen: () => false }))
vi.mock('@renderer/hooks/useNavBackgroundColor', () => ({ default: () => '#fff' }))
vi.mock('@renderer/context/ThemeProvider', () => ({
  useTheme: () => ({ theme: 'light', settedTheme: 'light', toggleTheme: h.toggleTheme })
}))
vi.mock('@renderer/hooks/useMadokaMode', () => ({
  useMadokaMode: () => ({ enabled: false, phase: 'idle', toggle: vi.fn() })
}))

import UserPopup from '@renderer/components/Popups/UserPopup'
import store from '@renderer/store'
import Sidebar from '../Sidebar'

beforeAll(async () => {
  await i18n.init({
    lng: 'zh-CN',
    fallbackLng: 'zh-CN',
    resources: { 'zh-CN': { translation: {} } },
    interpolation: { escapeValue: false }
  })
})

beforeEach(() => {
  h.hideMinappPopup.mockReset()
  h.modelGenerating.mockClear()
  h.toggleTheme.mockReset()
})

afterEach(() => cleanup())

function renderSidebar(route = '/') {
  return render(
    <Provider store={store}>
      <MemoryRouter initialEntries={[route]}>
        <Routes>
          <Route path="*" element={<Sidebar />} />
          <Route path="/translate" element={<div data-testid="translate-page" />} />
        </Routes>
      </MemoryRouter>
    </Provider>
  )
}

describe('GUI-031 Sidebar 用户头像', () => {
  it('点击头像 -> UserPopup.show()', () => {
    const spy = vi.spyOn(UserPopup, 'show').mockImplementation(() => {})
    const { container } = renderSidebar()
    const avatar = container.querySelector('.ant-avatar') as HTMLElement
    expect(avatar).not.toBeNull()
    fireEvent.click(avatar)
    expect(spy).toHaveBeenCalledTimes(1)
    spy.mockRestore()
  })
})

describe('GUI-032 Sidebar 主题切换', () => {
  it('点击主题图标 -> toggleTheme()', () => {
    const { container } = renderSidebar()
    const sun = container.querySelector('.lucide-sun') as HTMLElement
    expect(sun).not.toBeNull()
    fireEvent.click(sun.closest('div')!)
    expect(h.toggleTheme).toHaveBeenCalledTimes(1)
  })
})

describe('GUI-033/034 Sidebar 导航（隐藏迷你应用弹层 + 切主导航）', () => {
  it('点击导航图标 -> hideMinappPopup + modelGenerating + 路由跳转', async () => {
    const { container } = renderSidebar('/')
    const navIcon = container.querySelector('[data-sidebar-icon="translate"]') as HTMLElement
    expect(navIcon).not.toBeNull()
    fireEvent.click(navIcon)
    expect(h.hideMinappPopup).toHaveBeenCalled()
    await waitFor(() => expect(h.modelGenerating).toHaveBeenCalled())
    await waitFor(() => expect(screen.getByTestId('translate-page')).toBeTruthy())
  })
})
