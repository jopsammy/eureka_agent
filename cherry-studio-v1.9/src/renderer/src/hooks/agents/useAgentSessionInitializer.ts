import { loggerService } from '@logger'
import { useRuntime } from '@renderer/hooks/useRuntime'
import { useAppDispatch } from '@renderer/store'
import { setActiveSessionIdAction } from '@renderer/store/runtime'
import { useCallback, useEffect, useRef } from 'react'

import { useAgentClient } from './useAgentClient'
import {
  clearLastActiveSessionId,
  getLastActiveSessionId,
  isSessionNotFoundError,
  rememberLastActiveSessionId
} from './lastActiveSession'
import { getSessionWorkspaceKeyHint, setSessionWorkspaceKeyHint } from './useSession'

const logger = loggerService.withContext('useAgentSessionInitializer')

const RESTORE_MAX_RETRIES = 3
const RESTORE_RETRY_DELAY_MS = 1000

/**
 * Hook to automatically initialize and load the latest session for an agent
 * when the agent is activated. This ensures that when switching to an agent,
 * its most recent session is automatically selected.
 */
export const useAgentSessionInitializer = () => {
  const dispatch = useAppDispatch()
  const client = useAgentClient()
  const { chat } = useRuntime()
  const { activeAgentId, activeSessionIdMap } = chat

  // Use a ref to keep the callback stable across activeSessionIdMap changes
  const activeSessionIdMapRef = useRef(activeSessionIdMap)
  activeSessionIdMapRef.current = activeSessionIdMap

  const retryTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const retryAttemptRef = useRef(0)
  const initializeRef = useRef<(agentId: string) => Promise<void>>(async () => {})

  /**
   * Initialize session for the given agent by loading its sessions
   * and setting the latest one as active
   */
  const initializeAgentSession = useCallback(
    async (agentId: string) => {
      if (!agentId) return

      const current = activeSessionIdMapRef.current[agentId]
      if (typeof current === 'string' && current.trim() !== '') return

      // 2026-12-17 R-3：不再用无 workspaceKey 的全局列表（默认 limit 20 跨仓混排）恢复/挑选会话。
      // 持久化 id 存在 → 直接 getSession 校验恢复（不依赖前 20 名）；无持久化 → 保守置 null，
      // 由侧栏在已解析的当前 workspace 列表内选择首项（不跨仓乱挑）。
      const persisted = getLastActiveSessionId(agentId)
      if (persisted) {
        try {
          const workspaceHint = getSessionWorkspaceKeyHint(agentId)
          const restored = workspaceHint
            ? await client.getSession(agentId, persisted, workspaceHint)
            : await client.getSession(agentId, persisted)
          if (restored?.id) {
            retryAttemptRef.current = 0
            const restoredRoot = Array.isArray(restored.accessible_paths)
              ? restored.accessible_paths[0]?.trim()
              : ''
            if (restoredRoot) setSessionWorkspaceKeyHint(agentId, restoredRoot)
            if (current !== restored.id) {
              dispatch(setActiveSessionIdAction({ agentId, sessionId: restored.id }))
            }
            return
          }
          // 明确 none（会话不存在 / archived 不可打开）→ 清持久化走默认流程（下方）
        } catch (error) {
          if (!isSessionNotFoundError(error)) {
            // 2026-12-17 #2：瞬时错误（网络/5xx/超时）不得清持久化、不得置 null 触发默认仓跨仓跳转；
            // 保留 persisted → gating 维持恢复挂起（不拉全仓列表），并有界自动重试。
            logger.error('Transient failure restoring persisted session; keeping persisted id for retry:', error as Error)
            if (retryAttemptRef.current < RESTORE_MAX_RETRIES) {
              retryAttemptRef.current += 1
              if (retryTimerRef.current) clearTimeout(retryTimerRef.current)
              retryTimerRef.current = setTimeout(() => {
                retryTimerRef.current = null
                void initializeRef.current(agentId)
              }, RESTORE_RETRY_DELAY_MS)
            }
            return
          }
          // 明确 404/不存在 → 清持久化后走默认流程
        }
        retryAttemptRef.current = 0
        clearLastActiveSessionId(agentId)
      }

      if (current !== null) {
        dispatch(setActiveSessionIdAction({ agentId, sessionId: null }))
      }
    },
    [client, dispatch]
  )
  initializeRef.current = initializeAgentSession

  /**
   * Auto-initialize when activeAgentId changes
   */
  useEffect(() => {
    if (activeAgentId) {
      // Check if we need to initialize this agent's session (key not yet in map)
      if (!(activeAgentId in activeSessionIdMapRef.current)) {
        void initializeAgentSession(activeAgentId)
      }
    }
  }, [activeAgentId, initializeAgentSession])

  // 清理挂起的重试定时器（卸载安全）
  useEffect(() => {
    return () => {
      if (retryTimerRef.current) {
        clearTimeout(retryTimerRef.current)
        retryTimerRef.current = null
      }
    }
  }, [])

  // WP-A：记录上次活动会话（跨重启恢复工程仓）。
  useEffect(() => {
    if (!activeAgentId) return
    const sessionId = activeSessionIdMap[activeAgentId]
    if (typeof sessionId === 'string' && sessionId.trim() !== '') {
      rememberLastActiveSessionId(activeAgentId, sessionId)
    }
  }, [activeAgentId, activeSessionIdMap])

  return {
    initializeAgentSession
  }
}
