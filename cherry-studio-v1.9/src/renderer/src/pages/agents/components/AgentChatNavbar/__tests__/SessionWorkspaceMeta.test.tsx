/**
 * SessionWorkspaceMeta E11 判据（f13 T9-F.1 通道 A · 红先证→绿）。
 *
 * 核心红判据（对旧实现 FAIL）：点击顶部路径标签 = 目录选择器（selectFolder）
 * 并回写 session.accessible_paths——旧实现 = window.api.file.openPath 开资源管理器。
 */
import type { AgentEntity, AgentSessionEntity } from '@renderer/types'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import SessionWorkspaceMeta from '../SessionWorkspaceMeta'

const updateSession = vi.fn(async () => undefined)

vi.mock('@renderer/hooks/agents/useUpdateSession', () => ({
  useUpdateSession: () => ({ updateSession })
}))

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string) => {
      const dict: Record<string, string> = {
        'agent.session.accessible_paths.add': '添加目录',
        'agent.session.accessible_paths.select_failed': '选择目录失败'
      }
      return dict[key] ?? key
    }
  }),
  initReactI18next: { type: '3rdParty', init: vi.fn() }
}))

const agent = { id: 'agent-1' } as unknown as AgentEntity
const makeSession = (accessible_paths: string[]): AgentSessionEntity =>
  ({ id: 's-1', agentId: 'agent-1', accessible_paths }) as unknown as AgentSessionEntity

const selectFolder = vi.fn()
const openPath = vi.fn(async () => '')

describe('SessionWorkspaceMeta（E11：点击 = 选工作根目录 + 回写 accessible_paths）', () => {
  beforeEach(() => {
    updateSession.mockClear()
    selectFolder.mockReset()
    openPath.mockClear()
    ;(window.api.file as unknown as Record<string, unknown>).selectFolder = selectFolder
    ;(window.api.file as unknown as Record<string, unknown>).openPath = openPath
  })

  it('点击路径标签 → 目录选择器 → 替换当前会话主根（accessible_paths=[selected]，不保留旧 root）', async () => {
    selectFolder.mockResolvedValue('D:\\ws\\picked')
    render(<SessionWorkspaceMeta agent={agent} session={makeSession(['D:/ws/a'])} />)

    fireEvent.click(screen.getByText('a'))

    await waitFor(() => {
      expect(selectFolder).toHaveBeenCalledTimes(1)
    })
    // 旧行为（openPath 开资源管理器）必须不再发生
    expect(openPath).not.toHaveBeenCalled()
    await waitFor(() => {
      expect(updateSession).toHaveBeenCalledWith({ id: 's-1', accessible_paths: ['D:\\ws\\picked'] })
    })
  })

  it('多根会话切换：旧根（含 eureka_agent）不保留', async () => {
    selectFolder.mockResolvedValue('D:/repo/new')
    render(<SessionWorkspaceMeta agent={agent} session={makeSession(['D:/eureka_agent', 'D:/ws/extra'])} />)

    fireEvent.click(screen.getByText('eureka_agent'))

    await waitFor(() => {
      expect(updateSession).toHaveBeenCalledWith({ id: 's-1', accessible_paths: ['D:/repo/new'] })
    })
  })

  it('选择器取消（null）→ 不写回', async () => {
    selectFolder.mockResolvedValue(null)
    render(<SessionWorkspaceMeta agent={agent} session={makeSession(['D:/ws/a'])} />)

    fireEvent.click(screen.getByText('a'))

    await waitFor(() => {
      expect(selectFolder).toHaveBeenCalledTimes(1)
    })
    expect(updateSession).not.toHaveBeenCalled()
  })

  it('空 accessible_paths 也渲染选择入口（「添加目录」占位）并可回写', async () => {
    selectFolder.mockResolvedValue('D:/ws/first')
    render(<SessionWorkspaceMeta agent={agent} session={makeSession([])} />)

    fireEvent.click(screen.getByText('添加目录'))

    await waitFor(() => {
      expect(updateSession).toHaveBeenCalledWith({ id: 's-1', accessible_paths: ['D:/ws/first'] })
    })
  })

  it('所选已居首位（归一化相同）→ 不写回', async () => {
    selectFolder.mockResolvedValue('D:\\ws\\a\\')
    render(<SessionWorkspaceMeta agent={agent} session={makeSession(['D:/ws/a'])} />)

    fireEvent.click(screen.getByText('a'))

    await waitFor(() => {
      expect(selectFolder).toHaveBeenCalledTimes(1)
    })
    expect(updateSession).not.toHaveBeenCalled()
  })
})
