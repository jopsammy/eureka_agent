/**
 * S1-GUI 补测叶 · GUI-068 AgentServerStopped / AgentServerDisabled 启动 API 服务（renderer-browser）。
 *
 * 断言钉消费方语义：
 * - 主行动按钮点击 -> useApiServer().startApiServer 被调用（真实启动核 API server 的入口）。
 * - 次行动按钮点击 -> 路由跳转 /settings/api-server。
 */
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import i18n from 'i18next'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { MemoryRouter, Route, Routes } from 'react-router-dom'

const startApiServer = vi.fn()
vi.mock('@renderer/hooks/useApiServer', () => ({
  useApiServer: () => ({ startApiServer })
}))

import AgentServerDisabled from '../status/AgentServerDisabled'
import AgentServerStopped from '../status/AgentServerStopped'

beforeAll(async () => {
  await i18n.init({
    lng: 'zh-CN',
    fallbackLng: 'zh-CN',
    resources: { 'zh-CN': { translation: {} } },
    interpolation: { escapeValue: false }
  })
})

beforeEach(() => startApiServer.mockReset())
afterEach(() => cleanup())

function Workbench({ node }: { node: React.ReactNode }) {
  return (
    <MemoryRouter initialEntries={['/']}>
      <Routes>
        <Route path="/" element={node} />
        <Route path="/settings/api-server" element={<div data-testid="api-settings-page" />} />
      </Routes>
    </MemoryRouter>
  )
}

describe.each([
  ['AgentServerStopped (server_not_running)', AgentServerStopped, 'apiServer.actions.start'],
  ['AgentServerDisabled (enable_server)', AgentServerDisabled, 'agent.warning.enable_and_start']
])('GUI-068 %s', (_name, Node, startLabel) => {
  it('主按钮 -> startApiServer 被调用', () => {
    render(<Workbench node={<Node />} />)
    fireEvent.click(screen.getByText(startLabel))
    expect(startApiServer).toHaveBeenCalledTimes(1)
  })

  it('设置按钮 -> 跳转 /settings/api-server', () => {
    render(<Workbench node={<Node />} />)
    fireEvent.click(screen.getByText('common.go_to_settings'))
    expect(screen.getByTestId('api-settings-page')).toBeTruthy()
  })
})
