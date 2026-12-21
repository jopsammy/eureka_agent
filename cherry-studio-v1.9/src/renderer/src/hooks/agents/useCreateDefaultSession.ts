import { loggerService } from '@logger'
import { resolveInheritedAccessiblePaths, resolveWorkspaceListGating } from '@renderer/hooks/agents/agentWorkspace'
import { getLastActiveSessionId } from '@renderer/hooks/agents/lastActiveSession'
import { useAgent } from '@renderer/hooks/agents/useAgent'
import { useSession } from '@renderer/hooks/agents/useSession'
import { useSessions } from '@renderer/hooks/agents/useSessions'
import { useRuntime } from '@renderer/hooks/useRuntime'
import { useAppDispatch } from '@renderer/store'
import { setActiveSessionIdAction } from '@renderer/store/runtime'
import type { CreateSessionForm } from '@renderer/types'
import { useCallback, useState } from 'react'
import { useTranslation } from 'react-i18next'

const logger = loggerService.withContext('useCreateDefaultSession')

/**
 * Returns a stable callback that creates a default agent session and updates UI state.
 */
export const useCreateDefaultSession = (agentId: string | null) => {
  const { agent } = useAgent(agentId)
  // WP-A（2026-12-14）：新会话优先继承当前活动会话的工程仓（无则回退 agent 默认）；
  // 列表 key 同样走 effective workspace root，与 Sessions 可见列表对齐（D5 键对齐保持）。
  const { chat } = useRuntime()
  const activeSessionId = agentId ? chat.activeSessionIdMap?.[agentId] : undefined
  const { session: activeSession, error: sessionError } = useSession(agentId, activeSessionId ?? null)
  // 2026-12-17 R-4 + #1：与 Sessions 同源 gating——未就绪 / 恢复挂起 / 显式空根时不发无过滤请求。
  const gating = resolveWorkspaceListGating({
    activeSession,
    activeSessionId,
    agent,
    sessionError,
    persistedActiveSessionId: getLastActiveSessionId(agentId)
  })
  const { createSession } = useSessions(gating.listReady ? agentId : null, undefined, gating.workspaceKey)
  const dispatch = useAppDispatch()
  const { t } = useTranslation()
  const [creatingSession, setCreatingSession] = useState(false)

  const createDefaultSession = useCallback(async () => {
    if (!agentId || !agent || creatingSession) {
      return null
    }
    // 2026-12-17 R-4：活动会话尚未就绪 / 显式空根 / 无明确工程仓 → 不创建
    //（避免加载窗口继承 agent 默认根建到错误仓，或建出 [] 后侧栏不可见的会话）。
    // 2026-12-17 #3：被 gating 拦截时显式提示（"+" 不静默失效）。
    if (!gating.listReady) {
      try {
        window.toast?.info?.(
          t('agent.session.create.gated', '请等待当前工程仓会话就绪或先选择工程仓后再新建会话')
        )
      } catch {
        // toast 不可用不阻断返回 null
      }
      return null
    }

    setCreatingSession(true)
    try {
      const session = {
        ...agent,
        id: undefined,
        name: t('common.unnamed'),
        accessible_paths: resolveInheritedAccessiblePaths(activeSession, agent)
      } satisfies CreateSessionForm

      const created = await createSession(session)

      if (created) {
        dispatch(setActiveSessionIdAction({ agentId, sessionId: created.id }))
      }

      return created
    } catch (error) {
      logger.error('Error creating default session:', error as Error)
      return null
    } finally {
      setCreatingSession(false)
    }
  }, [agentId, agent, activeSession, createSession, creatingSession, dispatch, gating.listReady, t])

  return {
    createDefaultSession,
    creatingSession
  }
}
