/**
 * AgentContent 旧星座入口移除守卫（f37 H-13b，2026-10-31）。
 *
 * 背景：旧入口 `[data-eureka="hsg-constellation-trigger"]`（Aperture + `window.open(8779)`）已由
 * H-13b 移除，星座视图统一由顶栏全局 `HsgEntry`（`@eureka/hsg-ui` 应用内 overlay）承载。
 *
 * 判据（移除后）：
 *   ① eureka 会话 → 旧锚点不存在（不再是局部入口）；
 *   ② 非 eureka 会话 → 旧锚点不存在；
 *   ③ 渲染不触发 `window.open`（应用内 overlay 语义）。
 *
 * 红先证前置记录：改前本文件 2 条用例在 renderer 项目实跑为 RED
 * （`expected null not to be null`，见 test_reports/f37/hsg/h13/b/red_first_old_entry.txt）。
 */
import { render } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { MockInstance } from 'vitest'

import type { AgentEntity } from '@renderer/types'

import AgentContent from '../AgentContent'

vi.mock('@renderer/components/HorizontalScrollContainer', () => ({
  default: ({ children }: { children?: React.ReactNode }) => <div>{children}</div>
}))

vi.mock('antd', () => ({
  Tooltip: ({ children }: { children?: React.ReactNode }) => <>{children}</>
}))

vi.mock('@renderer/hooks/agents/useActiveSession', () => ({
  useActiveSession: () => ({ session: null })
}))

vi.mock('@renderer/hooks/agents/useUpdateAgent', () => ({
  useUpdateAgent: () => ({ updateAgent: vi.fn() })
}))

vi.mock('@renderer/hooks/agents/useUpdateSession', () => ({
  useUpdateSession: () => ({ updateModel: vi.fn() })
}))

vi.mock('@renderer/hooks/useSettings', () => ({
  useNavbarPosition: () => ({ isTopNavbar: false })
}))

vi.mock('@renderer/hooks/useStore', () => ({
  useShowAssistants: () => ({ showAssistants: true, toggleShowAssistants: vi.fn() })
}))

vi.mock('@renderer/pages/settings/AgentSettings', () => ({
  AgentSettingsPopup: { show: vi.fn() },
  SessionSettingsPopup: { show: vi.fn() }
}))

vi.mock('@renderer/pages/settings/AgentSettings/shared', () => ({
  AgentLabel: () => <span>agent</span>,
  SessionLabel: () => <span>session</span>
}))

vi.mock('@renderer/pages/agents/components/AgentSidePanelDrawer', () => ({
  default: { show: vi.fn() }
}))

vi.mock('@renderer/pages/agents/components/SelectAgentBaseModelButton', () => ({
  default: () => <div data-testid="model-button" />
}))

vi.mock('@renderer/pages/agents/components/AgentChatNavbar/OpenExternalAppButton', () => ({
  default: () => <div data-testid="open-external" />
}))

vi.mock('@renderer/pages/agents/components/AgentChatNavbar/SessionWorkspaceMeta', () => ({
  default: () => <div data-testid="workspace-meta" />
}))

vi.mock('@renderer/pages/agents/components/AgentChatNavbar/Tools', () => ({
  default: () => <div data-testid="tools" />
}))

vi.mock('@renderer/pages/agents/components/AgentChatNavbar/useAccessiblePathsIdeSync', () => ({
  useAccessiblePathsIdeSync: vi.fn()
}))

const SELECTOR = '[data-eureka="hsg-constellation-trigger"]'

const eurekaAgent = { id: 'agent-eureka', type: 'eureka' } as unknown as AgentEntity
const nonEurekaAgent = { id: 'agent-plain', type: 'claude' } as unknown as AgentEntity

describe('AgentContent 旧星座入口已移除（H-13b）', () => {
  let openSpy: MockInstance<typeof window.open>

  beforeEach(() => {
    openSpy = vi.spyOn(window, 'open').mockImplementation(() => null)
  })

  afterEach(() => {
    openSpy.mockRestore()
  })

  it('eureka 会话不再渲染旧入口锚点', () => {
    const { container } = render(<AgentContent activeAgent={eurekaAgent} />)
    expect(container.querySelector(SELECTOR)).toBeNull()

    // 红先证：反向期望必须抛错（判据非恒真）
    expect(() => expect(container.querySelector(SELECTOR)).not.toBeNull()).toThrow()
  })

  it('非 eureka 会话同样不渲染旧入口锚点', () => {
    const { container } = render(<AgentContent activeAgent={nonEurekaAgent} />)
    expect(container.querySelector(SELECTOR)).toBeNull()
  })

  it('渲染后不触发 window.open（入口改为应用内 overlay）', () => {
    render(<AgentContent activeAgent={eurekaAgent} />)
    expect(openSpy).not.toHaveBeenCalled()
  })
})
