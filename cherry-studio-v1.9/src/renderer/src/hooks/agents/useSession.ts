import { useEffect, useRef } from 'react'
import { useTranslation } from 'react-i18next'
import useSWR from 'swr'

import { useAgentClient } from './useAgentClient'
import { useUpdateSession } from './useUpdateSession'

/** 2026-12-22：模块级 workspaceKey hint（Sessions 写入，AgentContent/Initializer 可复用）。 */
const sessionWorkspaceHintByAgent = new Map<string, string>()

export function setSessionWorkspaceKeyHint(
  agentId: string | null | undefined,
  workspaceKey: string | null | undefined
): void {
  if (!agentId) return
  const trimmed = typeof workspaceKey === 'string' ? workspaceKey.trim() : ''
  if (trimmed === '') {
    sessionWorkspaceHintByAgent.delete(agentId)
  } else {
    sessionWorkspaceHintByAgent.set(agentId, trimmed)
  }
}

export function getSessionWorkspaceKeyHint(agentId: string | null | undefined): string | undefined {
  if (!agentId) return undefined
  return sessionWorkspaceHintByAgent.get(agentId)
}

export const useSession = (agentId: string | null, sessionId: string | null, workspaceKey?: string) => {
  const { t } = useTranslation()
  const client = useAgentClient()
  const getSessionPaths = client?.getSessionPaths
  const key =
    agentId && sessionId && typeof getSessionPaths === 'function'
      ? getSessionPaths(agentId).withId(sessionId)
      : null
  const { updateSession } = useUpdateSession(agentId)
  const resolvedWorkspaceKey =
    typeof workspaceKey === 'string' && workspaceKey.trim() !== ''
      ? workspaceKey.trim()
      : getSessionWorkspaceKeyHint(agentId)
  const hintRef = useRef<string | undefined>(resolvedWorkspaceKey)
  hintRef.current = resolvedWorkspaceKey
  const prevHintRef = useRef<string | undefined>(resolvedWorkspaceKey)

  const fetcher = async () => {
    if (!agentId) throw new Error(t('agent.get.error.null_id'))
    if (!sessionId) throw new Error(t('agent.session.get.error.null_id'))
    if (typeof client.getSession !== 'function') throw new Error('agent client getSession unavailable')
    const data = await client.getSession(agentId, sessionId, hintRef.current)
    return data
  }
  const { data, error, isLoading, mutate } = useSWR(key, fetcher)

  // key 维持 session 路径（与 useUpdateSession cache 对齐）；hint 变化时 mutate 触发带新
  // workspaceKey 重新拉取（如首次无 hint 404 后获得当前仓 hint）。
  useEffect(() => {
    if (prevHintRef.current === resolvedWorkspaceKey) return
    prevHintRef.current = resolvedWorkspaceKey
    if (sessionId) void mutate()
  }, [resolvedWorkspaceKey, sessionId, mutate])

  return {
    session: data,
    error,
    isLoading,
    updateSession,
    mutate
  }
}
