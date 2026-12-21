/**
 * 第二批②工作区根 UX A+B（2026-12-08，人类授权）。
 *
 * A：`pickDefaultAgentId` —— `#/agents` 默认 agent 确定性选择（优先 eureka agent；
 *    其 accessible_paths[0] = 项目根，见 AgentService.initEurekaAgent），避免 agents[0] 竞态。
 * B：`SessionWorkspaceMeta` 显性化 —— 工作区根标签 / data-dir 兜底警示 / 空根入口 / 切换同步
 *    （点击回写 accessible_paths 前置为 [0]，workspacePathsSync 同步）。
 *
 * 纯逻辑 + 轻渲染（jsdom renderer project，§4.8 U-3=A）。
 */
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

// --- useAgents 依赖替身（仅加载纯函数 pickDefaultAgentId；禁止触发真实 store/网络） ---
vi.mock('@renderer/store', () => ({ useAppDispatch: () => () => {}, default: {} }))
vi.mock('@renderer/store/runtime', () => ({ setActiveAgentId: vi.fn(), setActiveSessionIdAction: vi.fn() }))
vi.mock('swr', () => ({ default: () => ({ data: undefined, error: undefined, isLoading: false, mutate: vi.fn() }) }))
vi.mock('@renderer/hooks/useApiServer', () => ({
  useApiServer: () => ({ apiServerConfig: { enabled: true }, apiServerRunning: true })
}))
vi.mock('@renderer/hooks/useRuntime', () => ({ useRuntime: () => ({ chat: { activeAgentId: null } }) }))
vi.mock('@renderer/hooks/agents/useAgentClient', () => ({
  useAgentClient: () => ({ agentPaths: { base: 'agents' }, listAgents: vi.fn() })
}))

const updateSession = vi.fn(async () => undefined)
vi.mock('@renderer/hooks/agents/useUpdateSession', () => ({ useUpdateSession: () => ({ updateSession }) }))

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string) => {
      const dict: Record<string, string> = {
        'agent.session.accessible_paths.label': '工作目录',
        'agent.session.accessible_paths.add': '添加目录',
        'agent.session.accessible_paths.default_hint': '未指定时将自动创建默认工作目录。',
        'agent.session.accessible_paths.select_failed': '选择目录失败'
      }
      return dict[key] ?? key
    }
  }),
  initReactI18next: { type: '3rdParty', init: vi.fn() }
}))

import { pickDefaultAgentId } from '@renderer/hooks/agents/useAgents'
import SessionWorkspaceMeta from '@renderer/pages/agents/components/AgentChatNavbar/SessionWorkspaceMeta'

const agent = { id: 'agent-1' } as never
const makeSession = (paths: string[]) => ({ id: 's-1', agentId: 'agent-1', accessible_paths: paths }) as never

const selectFolder = vi.fn()
beforeEach(() => {
  updateSession.mockClear()
  selectFolder.mockReset()
  ;(window.api.file as unknown as Record<string, unknown>).selectFolder = selectFolder
})

describe('A. pickDefaultAgentId —— 默认 agent 确定性选择（避免 agents[0] 竞态）', () => {
  const codeAgent = { id: 'code-1', type: 'code-agent' }
  const eureka = { id: 'eureka-1', type: 'eureka' }

  it('eureka agent 优先于 agents[0]', () => {
    expect(pickDefaultAgentId([codeAgent, eureka])).toBe('eureka-1')
  })

  it('defaultAgent 命中现有 agent → 优先采用', () => {
    expect(pickDefaultAgentId([codeAgent, eureka], 'code-1')).toBe('code-1')
  })

  it('defaultAgent 不命中（跨域 preset id）→ 回退 eureka', () => {
    expect(pickDefaultAgentId([codeAgent, eureka], 'assistant-preset-x')).toBe('eureka-1')
  })

  it('无 eureka → agents[0]', () => {
    expect(pickDefaultAgentId([codeAgent])).toBe('code-1')
  })

  it('空列表 / undefined → null', () => {
    expect(pickDefaultAgentId([])).toBeNull()
    expect(pickDefaultAgentId(undefined)).toBeNull()
  })
})

describe('B. SessionWorkspaceMeta —— 工作区根显性化', () => {
  it('项目路径：显示「工作目录」标签 + 文件夹名，kind=path，无兜底警示', () => {
    const { container } = render(
      <SessionWorkspaceMeta agent={agent} session={makeSession(['D:/repo/project'])} />
    )
    expect(screen.getByText('工作目录')).toBeTruthy()
    expect(screen.getByText('project')).toBeTruthy()
    const chip = container.querySelector('[data-workspace-kind]') as HTMLElement
    expect(chip.getAttribute('data-workspace-kind')).toBe('path')
    expect(chip.getAttribute('data-workspace-root')).toBe('D:/repo/project')
    expect(container.querySelector('[data-workspace-warn="1"]')).toBeNull()
  })

  it('data-dir 兜底路径：kind=data-fallback + 警示标记', () => {
    const { container } = render(
      <SessionWorkspaceMeta
        agent={agent}
        session={makeSession(['C:/Users/x/AppData/Roaming/cherry/Data/Agents/t-default'])}
      />
    )
    const chip = container.querySelector('[data-workspace-kind]') as HTMLElement
    expect(chip.getAttribute('data-workspace-kind')).toBe('data-fallback')
    expect(container.querySelector('[data-workspace-warn="1"]')).not.toBeNull()
  })

  it('空根：kind=empty + 「添加目录」入口 + 警示', () => {
    const { container } = render(<SessionWorkspaceMeta agent={agent} session={makeSession([])} />)
    expect(screen.getByText('添加目录')).toBeTruthy()
    const chip = container.querySelector('[data-workspace-kind]') as HTMLElement
    expect(chip.getAttribute('data-workspace-kind')).toBe('empty')
    expect(chip.getAttribute('data-workspace-root')).toBe('')
    expect(container.querySelector('[data-workspace-warn="1"]')).not.toBeNull()
  })

  it('切换根：点击 data-fallback 标签 → selectFolder → updateSession 替换为 [selected]（不保留旧根）', async () => {
    selectFolder.mockResolvedValue('D:/repo/project')
    render(
      <SessionWorkspaceMeta
        agent={agent}
        session={makeSession(['C:/Users/x/AppData/Roaming/cherry/Data/Agents/t-default'])}
      />
    )
    fireEvent.click(screen.getByText('t-default'))
    await waitFor(() => {
      expect(selectFolder).toHaveBeenCalledTimes(1)
    })
    await waitFor(() => {
      expect(updateSession).toHaveBeenCalledWith({
        id: 's-1',
        accessible_paths: ['D:/repo/project']
      })
    })
  })
})
