/**
 * S1-GUI 补测叶 · GUI-045 SessionWorkspaceMeta / GUI-046 OpenExternalAppButton（renderer-browser）。
 *
 * 断言钉消费方语义：
 * - SessionWorkspaceMeta：展示工作根末段目录名；点击 = 切换工程仓 -> selectFolder 回写
 *   session.accessible_paths（WP-A：替换为 [selected]，不保留旧 root）；无路径也渲染选择入口。
 * - OpenExternalAppButton：仅有 code-editor 标签的外部应用时渲染；点击以协议 URL 打开目标目录；
 *   无可用编辑器时不渲染。
 */
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import i18n from 'i18next'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

const updateSession = vi.fn()
vi.mock('@renderer/hooks/agents/useUpdateSession', () => ({
  useUpdateSession: () => ({ updateSession })
}))

const externalAppsData: { current: any[] | undefined } = { current: [] }
vi.mock('@renderer/hooks/useExternalApps', () => ({
  useExternalApps: () => ({ data: externalAppsData.current })
}))

import OpenExternalAppButton from '../AgentChatNavbar/OpenExternalAppButton'
import SessionWorkspaceMeta from '../AgentChatNavbar/SessionWorkspaceMeta'

const selectFolder = vi.fn()
const openSpy = vi.fn()
const toast = { error: vi.fn(), success: vi.fn(), info: vi.fn() }

beforeAll(async () => {
  await i18n.init({
    lng: 'zh-CN',
    fallbackLng: 'zh-CN',
    resources: { 'zh-CN': { translation: {} } },
    interpolation: { escapeValue: false }
  })
})

beforeEach(() => {
  updateSession.mockReset()
  selectFolder.mockReset()
  toast.error.mockReset()
  openSpy.mockReset()
  externalAppsData.current = []
  vi.stubGlobal('api', { file: { selectFolder, read: vi.fn(), writeWithId: vi.fn() } })
  vi.stubGlobal('toast', toast)
  vi.stubGlobal('open', openSpy)
})

afterEach(() => cleanup())

describe('GUI-045 SessionWorkspaceMeta 工作区元信息', () => {
  it('展示工作根末段目录名', () => {
    render(
      <SessionWorkspaceMeta
        agent={{ id: 'a1' } as any}
        session={{ id: 's1', accessible_paths: ['D:\\work\\proj'] } as any}
      />
    )
    expect(screen.getByText('proj')).toBeTruthy()
  })

  it('点击 -> 选目录并回写 accessible_paths（WP-A：替换为 [selected]，不保留旧 root）', async () => {
    selectFolder.mockResolvedValueOnce('D:\\work\\other')
    const { container } = render(
      <SessionWorkspaceMeta
        agent={{ id: 'a1' } as any}
        session={{ id: 's1', accessible_paths: ['D:\\work\\proj'] } as any}
      />
    )
    fireEvent.click(container.querySelector('[title="D:\\\\work\\\\proj"]') as HTMLElement)
    await waitFor(() => expect(selectFolder).toHaveBeenCalledWith({ defaultPath: 'D:\\work\\proj' }))
    await waitFor(() => expect(updateSession).toHaveBeenCalledTimes(1))
    expect(updateSession.mock.calls[0][0]).toMatchObject({
      id: 's1',
      accessible_paths: ['D:\\work\\other']
    })
  })

  it('无 accessible_paths 时仍渲染选择入口；取消选择不写回', async () => {
    selectFolder.mockResolvedValueOnce(undefined)
    const { container } = render(
      <SessionWorkspaceMeta agent={{ id: 'a1' } as any} session={{ id: 's1' } as any} />
    )
    const entry = container.querySelector('[title="agent.session.accessible_paths.empty"]') as HTMLElement
    expect(entry).not.toBeNull()
    fireEvent.click(entry)
    await waitFor(() => expect(selectFolder).toHaveBeenCalledWith(undefined))
    expect(updateSession).not.toHaveBeenCalled()
  })
})

describe('GUI-046 OpenExternalAppButton 外部编辑器打开', () => {
  it('有 code-editor 应用 -> 渲染按钮；点击以协议 URL 打开工作目录', async () => {
    externalAppsData.current = [{ id: 'vscode', name: 'VS Code', protocol: 'vscode://', tags: ['code-editor'] }]
    const { container } = render(<OpenExternalAppButton workdir="D:\\work\\proj" />)
    const btns = container.querySelectorAll('button')
    expect(btns.length).toBeGreaterThan(0)
    fireEvent.click(btns[0])
    expect(openSpy).toHaveBeenCalledTimes(1)
    expect(String(openSpy.mock.calls[0][0])).toContain('vscode://file/')
    expect(String(openSpy.mock.calls[0][0])).toContain('proj')
  })

  it('无可用编辑器 -> 不渲染', () => {
    externalAppsData.current = [{ id: 'x', name: 'X', protocol: 'x://', tags: ['other'] }]
    const { container } = render(<OpenExternalAppButton workdir="D:\\work\\proj" />)
    expect(container.firstChild).toBeNull()
  })
})
