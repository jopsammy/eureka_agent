/**
 * 2026-11-16 内容面 —— SessionItem 对 archived 会话的显式标记。
 *
 * 变更档：.trae/documents/20261116_模块0_会话列表翻页修复.md（§六 内容面小节）
 * 背景（dev-58 实证）：1397 条历史会话 content_state='archived'（无 kernel id、原始内容丢失），
 * 点击会 404。渲染层必须显式标记「仅摘要」，不得伪装成可打开。
 *
 * 方法论（AGENTS §4.8）：vi.mock 一律 @renderer/ alias 形式；导出面按 SessionItem 真实导入面补齐；
 * 无 importOriginal。本文件只判标记面（打开语义在 Sessions.archived.test.tsx）。
 */
import { render, screen } from '@testing-library/react'
import type { PropsWithChildren } from 'react'
import { describe, expect, it, vi } from 'vitest'

import type { AgentSessionEntity } from '@renderer/types'
import SessionItem from '../SessionItem'

const mocks = vi.hoisted(() => ({
  dispatch: vi.fn(),
  updateSession: vi.fn(),
  showSettings: vi.fn(),
  state: {
    messages: { loadingByTopic: {} as Record<string, boolean>, fulfilledByTopic: {} as Record<string, boolean> },
    runtime: { chat: { renamingTopics: [] as string[], newlyRenamedTopics: [] as string[] } }
  }
}))

vi.mock('@renderer/components/Icons', () => ({
  DeleteIcon: () => null,
  EditIcon: () => null
}))

vi.mock('@renderer/components/MarqueeText', () => ({
  default: ({ children }: PropsWithChildren) => <div>{children}</div>
}))

vi.mock('@renderer/config/constant', () => ({ isMac: false }))

vi.mock('@renderer/hooks/agents/useUpdateSession', () => ({
  useUpdateSession: () => ({ updateSession: mocks.updateSession })
}))

vi.mock('@renderer/hooks/useInPlaceEdit', () => ({
  useInPlaceEdit: () => ({ isEditing: false, isSaving: false, startEdit: vi.fn(), inputProps: {} })
}))

vi.mock('@renderer/hooks/useRuntime', () => ({
  useRuntime: () => ({ chat: { activeSessionIdMap: {} } })
}))

vi.mock('@renderer/hooks/useSettings', () => ({
  useSettings: () => ({ topicPosition: 'right', setTopicPosition: vi.fn() })
}))

vi.mock('@renderer/hooks/useTimer', () => ({
  useTimer: () => ({ setTimeoutTimer: vi.fn() })
}))

vi.mock('@renderer/hooks/useTopic', () => ({
  finishTopicRenaming: vi.fn(),
  startTopicRenaming: vi.fn()
}))

vi.mock('@renderer/hooks/useTopicState', () => ({
  useTopicState: () => () => undefined
}))

vi.mock('@renderer/pages/settings/AgentSettings', () => ({
  SessionSettingsPopup: { show: mocks.showSettings }
}))

vi.mock('@renderer/pages/settings/AgentSettings/shared', () => ({
  SessionLabel: ({ session }: { session: AgentSessionEntity }) => <span>{session.name ?? session.id}</span>
}))

vi.mock('@renderer/store', () => ({
  default: { getState: () => mocks.state },
  useAppDispatch: () => mocks.dispatch,
  useAppSelector: (selector: (state: unknown) => unknown) => selector(mocks.state)
}))

vi.mock('@renderer/store/newMessage', () => ({
  newMessagesActions: { setTopicFulfilled: vi.fn(() => ({ type: 'test/setTopicFulfilled' })) }
}))

vi.mock('@renderer/store/thunk/messageThunk', () => ({
  loadTopicMessagesThunk: (topicId: string) => async () => topicId,
  renameAgentSessionIfNeeded: vi.fn(async () => undefined)
}))

vi.mock('@renderer/utils', () => ({
  classNames: (...args: unknown[]) => args.filter(Boolean).join(' ')
}))

vi.mock('@renderer/utils/agentSession', () => ({
  getChannelTypeIcon: () => undefined,
  buildAgentSessionTopicId: (sessionId: string) => `agent-session:${sessionId}`
}))

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key }),
  initReactI18next: { type: '3rdParty', init: vi.fn() }
}))

const makeSession = (overrides: Partial<AgentSessionEntity> = {}): AgentSessionEntity =>
  ({
    id: 'session-arch',
    agent_id: 'agent-a',
    agent_type: 'eureka',
    name: '历史会话',
    accessible_paths: ['d:\\eureka_agent'],
    model: 'deepseek-flash',
    created_at: '2026-11-16T00:00:00.000Z',
    updated_at: '2026-11-16T00:00:00.000Z',
    ...overrides
  }) as AgentSessionEntity

const HINT = '该历史会话仅保留摘要，原始内容与内核映射已丢失'

describe('SessionItem · archived 显式标记（2026-11-16 内容面）', () => {
  it('content_state=archived：渲染「仅摘要」徽标 + title/aria-label 说明（不伪装可打开）', () => {
    render(
      <SessionItem
        session={makeSession({ content_state: 'archived' })}
        agentId="agent-a"
        onDelete={vi.fn()}
        onPress={vi.fn()}
      />
    )

    const badge = screen.getByTestId('session-item-archived-badge')
    expect(badge).toBeInTheDocument()
    expect(badge).toHaveTextContent('仅摘要')
    expect(badge).toHaveAttribute('title', HINT)
    expect(badge).toHaveAttribute('aria-label', HINT)

    // 行级提示：标题追加「仅摘要」说明 + data-content-state 机判锚
    const row = screen.getByTestId('session-item-session-arch')
    expect(row).toHaveAttribute('data-content-state', 'archived')
    expect(row.getAttribute('title')).toContain('仅摘要')
  })

  it('content_state=available：不渲染 archived 徽标（反事实，判据非恒真）', () => {
    render(
      <SessionItem
        session={makeSession({ id: 'session-avail', content_state: 'available' })}
        agentId="agent-a"
        onDelete={vi.fn()}
        onPress={vi.fn()}
      />
    )

    expect(screen.queryByTestId('session-item-archived-badge')).not.toBeInTheDocument()
    const row = screen.getByTestId('session-item-session-avail')
    expect(row).toHaveAttribute('data-content-state', 'available')
  })

  it('缺 content_state（旧行）：不渲染徽标、不毒化渲染', () => {
    render(
      <SessionItem
        session={makeSession({ id: 'session-legacy' })}
        agentId="agent-a"
        onDelete={vi.fn()}
        onPress={vi.fn()}
      />
    )

    expect(screen.queryByTestId('session-item-archived-badge')).not.toBeInTheDocument()
    expect(screen.getByText('历史会话')).toBeInTheDocument()
  })
})
