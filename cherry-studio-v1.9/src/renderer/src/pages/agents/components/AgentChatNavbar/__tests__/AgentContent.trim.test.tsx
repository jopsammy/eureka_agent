/**
 * GUI 修复批 L-Shell（人类 2026-12-02 条目 5 / 9 / 12）· 红先证
 *
 * 覆盖：
 *  - [5] HorizontalScrollContainer 滚动按钮不可见时 pointer-events 必须为 none（不得吞最右 tab 的 x 点击）。
 *  - [12] AgentContent 顶栏信息行：删 eureka（agent 名）与 session 名两段，保留星/avatar、模型按钮、工程仓名。
 *
 * 断言口径：
 *  - AgentLabel mock 仅在未收到 `name: 'hidden'` 时渲染 agent 名 —— 改前 RED（名可见）/ 改后 GREEN（名隐藏）。
 *  - SessionLabel mock 渲染 session 名 —— 改前 RED（SessionLabel 仍挂载）/ 改后 GREEN（整段删除）。
 *
 * jsdom 残余：无法用 elementFromPoint 断言真实层级命中；hover 态（pointer-events: auto）无 jsdom 语义，
 * 见交付残余说明。
 */
import HorizontalScrollContainer from '@renderer/components/HorizontalScrollContainer'
import type { AgentEntity, AgentSessionEntity } from '@renderer/types'
import { act, cleanup, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import AgentContent from '../AgentContent'

const AGENT_NAME = 'EUREKA-AGENT-NAME-X'
const SESSION_NAME = 'SESSION-NAME-Y'
const REPO_FOLDER = 'eureka_agent_repo'

const activeAgent = {
  id: 'agent-eureka',
  name: AGENT_NAME,
  type: 'eureka',
  configuration: {}
} as unknown as AgentEntity

const activeSession = {
  id: 'session-1',
  name: SESSION_NAME,
  agentId: 'agent-eureka',
  accessible_paths: [`D:/repo/${REPO_FOLDER}`]
} as unknown as AgentSessionEntity

vi.mock('@renderer/hooks/agents/useActiveSession', () => ({
  useActiveSession: () => ({ session: activeSession })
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

// 编码契约：AgentLabel 只在 name 类未含 hidden 时暴露 agent 名；SessionLabel 暴露 session 名。
vi.mock('@renderer/pages/settings/AgentSettings/shared', () => ({
  AgentLabel: ({
    agent,
    classNames
  }: {
    agent?: { name?: string }
    classNames?: { name?: string; avatar?: string }
  }) => {
    const nameHidden = classNames?.name?.includes('hidden') ?? false
    return (
      <div data-testid="agent-avatar" data-name-hidden={String(nameHidden)}>
        {nameHidden ? null : agent?.name}
      </div>
    )
  },
  SessionLabel: ({ session }: { session?: { name?: string; id?: string } }) => (
    <span data-testid="session-label">{session?.name ?? session?.id}</span>
  )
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
  default: ({ session }: { session?: { accessible_paths?: string[] } }) => (
    <span data-testid="workspace-meta">{session?.accessible_paths?.[0]?.split(/[/\\]/).pop()}</span>
  )
}))

vi.mock('@renderer/pages/agents/components/AgentChatNavbar/Tools', () => ({
  default: () => <div data-testid="tools" />
}))

vi.mock('@renderer/pages/agents/components/AgentChatNavbar/useAccessiblePathsIdeSync', () => ({
  useAccessiblePathsIdeSync: vi.fn()
}))

afterEach(() => {
  cleanup()
})

describe('[5] HorizontalScrollContainer：不可见滚动按钮不得吞点击（pointer-events: none）', () => {
  it('按钮出现后 computed pointer-events 为 none（红先证：改前为 auto/空）', async () => {
    const { container } = render(
      <HorizontalScrollContainer classNames={{ content: 'trim-scroll-content' }}>
        <span>tag-a</span>
        <span>tag-b</span>
      </HorizontalScrollContainer>
    )

    // 初始不可滚动 → 无按钮
    expect(container.querySelector('.scroll-right-button')).toBeNull()

    const scrollEl = container.querySelector('.trim-scroll-content') as HTMLElement
    expect(scrollEl).not.toBeNull()

    // 伪造可滚动几何：scrollWidth > min(parent.clientWidth, clientWidth)
    Object.defineProperty(scrollEl, 'scrollWidth', { configurable: true, value: 500 })
    Object.defineProperty(scrollEl, 'clientWidth', { configurable: true, value: 100 })

    act(() => {
      window.dispatchEvent(new Event('resize'))
    })

    await waitFor(() => {
      expect(container.querySelector('.scroll-right-button')).not.toBeNull()
    })

    const btn = container.querySelector('.scroll-right-button') as HTMLElement
    // 核心判据：不可见（未 hover）时 pointer-events 必须为 none
    expect(getComputedStyle(btn).pointerEvents).toBe('none')

    // 反向证明非恒真（auto 时必须抛错）
    expect(() => expect(getComputedStyle(btn).pointerEvents).toBe('auto')).toThrow()
  })
})

describe('[12] AgentContent 顶栏信息行精简', () => {
  it('不出现 session 名，且不出现 eureka（agent）名', () => {
    const { container } = render(<AgentContent activeAgent={activeAgent} />)

    // session 名整段删除
    expect(screen.queryByText(SESSION_NAME)).toBeNull()
    expect(screen.queryByTestId('session-label')).toBeNull()
    expect(container.textContent ?? '').not.toContain(SESSION_NAME)

    // agent 名仅以 avatar 形式存在（name 隐藏）
    expect(screen.queryByText(AGENT_NAME)).toBeNull()
    expect(container.textContent ?? '').not.toContain(AGENT_NAME)
  })

  it('保留星/avatar、模型按钮与工程仓名', () => {
    render(<AgentContent activeAgent={activeAgent} />)

    const avatar = screen.getByTestId('agent-avatar')
    expect(avatar).toBeInTheDocument()
    expect(avatar.getAttribute('data-name-hidden')).toBe('true')

    expect(screen.getByTestId('model-button')).toBeInTheDocument()
    expect(screen.getByTestId('workspace-meta')).toBeInTheDocument()
    expect(screen.getByText(REPO_FOLDER)).toBeInTheDocument()
  })
})
