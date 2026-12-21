import { useUpdateSession } from '@renderer/hooks/agents/useUpdateSession'
import type { AgentEntity, AgentSessionEntity } from '@renderer/types'
import { cn } from '@renderer/utils'
import { formatErrorMessageWithPrefix } from '@renderer/utils/error'
import { Folder, TriangleAlert } from 'lucide-react'
import { useTranslation } from 'react-i18next'

import { normalizeWorkspacePath, replaceAccessiblePath } from './workspacePathsSync'

type SessionWorkspaceMetaProps = {
  agent: AgentEntity
  session: AgentSessionEntity
}

const SessionWorkspaceMeta = ({ agent, session }: SessionWorkspaceMetaProps) => {
  const { t } = useTranslation()
  const { updateSession } = useUpdateSession(agent?.id ?? null)

  if (!session || !agent) {
    return null
  }

  const accessiblePaths = session.accessible_paths ?? []
  const firstAccessiblePath = accessiblePaths[0]

  const getLastFolderName = (path: string): string => {
    const trimmedPath = path.replace(/[/\\]+$/, '')
    const parts = trimmedPath.split(/[/\\]/)
    return parts[parts.length - 1] || path
  }

  /**
   * E11（f13 T9-F.1）+ WP-A（2026-12-14 人类裁决）：点击 = 切换当前会话工程仓——
   * 目录选择器选定后回写 session.accessible_paths = [selected]（**替换当前会话主根**，
   * 不再保留旧 root / 既有权限目录）。旧行为（openPath 开资源管理器）由
   * AgentContent 的 OpenExternalAppButton 承载。
   */
  const handleSelectWorkspace = async () => {
    try {
      const selected = await window.api.file.selectFolder(
        firstAccessiblePath ? { defaultPath: firstAccessiblePath } : undefined
      )
      if (!selected) return
      if (
        accessiblePaths.length === 1 &&
        firstAccessiblePath &&
        normalizeWorkspacePath(firstAccessiblePath) === normalizeWorkspacePath(selected)
      ) {
        return
      }
      await updateSession({ id: session.id, accessible_paths: replaceAccessiblePath(selected) })
    } catch (e) {
      window.toast.error(formatErrorMessageWithPrefix(e, t('agent.session.accessible_paths.select_failed')))
    }
  }

  // 第二批②B：显性化「工作区根」——显示当前根、可切换（整块可点）、空根/data-dir 兜底提示。
  // 复头工具根 = session.accessible_paths[0]；切换回写由 handleSelectWorkspace →
  // updateSession({accessible_paths: [selected]}) 完成（workspacePathsSync 同步）。
  const isDataFallback = !!firstAccessiblePath && /[\\/]Data[\\/]Agents[\\/]/i.test(firstAccessiblePath)
  const workspaceKind: 'empty' | 'data-fallback' | 'path' = !firstAccessiblePath
    ? 'empty'
    : isDataFallback
      ? 'data-fallback'
      : 'path'
  const folderLabel = firstAccessiblePath
    ? getLastFolderName(firstAccessiblePath)
    : t('agent.session.accessible_paths.add')
  const defaultHint = t('agent.session.accessible_paths.default_hint')
  const emptyHint = t('agent.session.accessible_paths.empty')
  const rootTooltip = firstAccessiblePath
    ? isDataFallback
      ? `${firstAccessiblePath}\n${defaultHint}`
      : firstAccessiblePath
    : emptyHint
  const showFallbackHint = workspaceKind !== 'path'

  return (
    <div className="ml-2 flex items-center gap-2">
      <div
        className={cn(
          'flex max-w-72 cursor-pointer items-center gap-1.5 text-foreground-500 text-xs transition-colors hover:border-primary hover:text-primary dark:text-foreground-400'
        )}
        title={rootTooltip}
        role="button"
        tabIndex={0}
        data-workspace-root={firstAccessiblePath ?? ''}
        data-workspace-kind={workspaceKind}
        onClick={() => {
          void handleSelectWorkspace()
        }}
        onKeyDown={(e) => {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault()
            void handleSelectWorkspace()
          }
        }}>
        <Folder className="h-3.5 w-3.5 shrink-0" />
        <span className="shrink-0 font-medium text-foreground-400">{t('agent.session.accessible_paths.label')}</span>
        <span className="block truncate">{folderLabel}</span>
        {showFallbackHint && (
          <span
            className="inline-flex shrink-0 items-center text-[var(--color-status-warning,#faad14)]"
            data-workspace-warn="1"
            title={defaultHint}>
            <TriangleAlert className="h-3.5 w-3.5" />
          </span>
        )}
      </div>
    </div>
  )
}

export default SessionWorkspaceMeta
