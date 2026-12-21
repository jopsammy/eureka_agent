/**
 * S1-GUI 补测叶 · GUI-047 AgentNavbar Tools 设置按钮（renderer-browser 真 Chromium）。
 *
 * 断言钉消费方语义：点击设置图标 -> 右侧设置抽屉打开（Drawer open），承载 AgentSettingsTab。
 *
 * 说明：SettingsButton 的相对子件 AgentSettingsTab 依赖应用级 Provider；本叶用真实 redux store
 * Provider 承载。若抽屉内容挂载受 app-shell 限制，仅断言抽屉开合这一消费方可见行为。
 */
import { cleanup, fireEvent, render, waitFor } from '@testing-library/react'
import i18n from 'i18next'
import { Provider } from 'react-redux'
import { afterEach, beforeAll, describe, expect, it } from 'vitest'

import store from '@renderer/store'
import SettingsButton from '../AgentChatNavbar/Tools/SettingsButton'

beforeAll(async () => {
  await i18n.init({
    lng: 'zh-CN',
    fallbackLng: 'zh-CN',
    resources: { 'zh-CN': { translation: {} } },
    interpolation: { escapeValue: false }
  })
})

afterEach(() => cleanup())

describe('GUI-047 AgentNavbar Tools 设置按钮', () => {
  it('点击设置图标 -> 打开设置抽屉', async () => {
    const { container } = render(
      <Provider store={store}>
        <SettingsButton />
      </Provider>
    )
    const icon = container.querySelector('.lucide-settings2') ?? container.querySelector('svg')
    expect(icon).not.toBeNull()
    fireEvent.click(icon!.closest('div')!)
    await waitFor(() => expect(document.querySelector('.ant-drawer')).not.toBeNull())
    await waitFor(() => expect(document.querySelector('.ant-drawer-open')).not.toBeNull())
  })
})
