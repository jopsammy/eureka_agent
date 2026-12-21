/**
 * 2026-12-17 R-1：useUpdateSession 按真实 sessions infinite key 对齐缓存（原 3 元素 key 失配）。
 *
 * - key 构造/扫描单一源 = `sessionsListCache`（与 useSessions getKey 同源）；
 * - 乐观更新 / 成功写回 / 错误回滚写入真实存在（或目标 workspace 已缓存）的 infinite key；
 * - 搬仓（accessible_paths 变化）时从旧仓缓存移除、向新仓缓存 upsert（若已缓存）；
 * - 错误回滚 revalidate 该 base 下全部已缓存 workspace 列表（恢复旧数据）。
 */
import type { AgentSessionEntity, ListAgentSessionsResponse, UpdateSessionForm } from '@renderer/types'
import type { UpdateAgentBaseOptions, UpdateAgentSessionFunction } from '@renderer/types/agent'
import { getErrorMessage } from '@renderer/utils/error'
import { useCallback } from 'react'
import { useTranslation } from 'react-i18next'
import { mutate, useSWRConfig } from 'swr'

import {
  findCachedSessionsInfiniteLists,
  type SessionsListCacheLike,
  workspaceRootOfPaths,
  workspaceRootsEqual
} from './sessionsListCache'
import { useAgentClient } from './useAgentClient'

type InfiniteData = ListAgentSessionsResponse[]

const mutateInfiniteList = (
  infKey: string,
  sessionId: string,
  updater: (session: AgentSessionEntity) => AgentSessionEntity,
  options?: { insertIfMissing?: { entity: AgentSessionEntity; pageSize: number } }
) => {
  void mutate<InfiniteData>(
    infKey,
    (prev) => {
      if (!prev) {
        if (!options?.insertIfMissing) return prev
        const { entity, pageSize } = options.insertIfMissing
        return [{ data: [entity], total: 1, limit: pageSize, offset: 0 } as ListAgentSessionsResponse]
      }
      let found = false
      const next = prev.map((page) => ({
        ...page,
        data: page.data.map((session) => {
          if (session.id !== sessionId) return session
          found = true
          return updater(session)
        })
      }))
      if (found || !options?.insertIfMissing) return next
      const { entity, pageSize } = options.insertIfMissing
      if (next.length === 0) {
        return [{ data: [entity], total: 1, limit: pageSize, offset: 0 } as ListAgentSessionsResponse]
      }
      return next.map((page, index) => ({
        ...page,
        data: index === 0 ? [entity, ...page.data] : page.data,
        total: page.total + 1
      }))
    },
    { revalidate: false }
  )
}

const removeSessionFromInfiniteList = (infKey: string, sessionId: string) => {
  void mutate<InfiniteData>(
    infKey,
    (prev) => {
      if (!prev) return prev
      let removed = false
      const filtered = prev.map((page) => {
        const data = page.data.filter((session) => {
          if (session.id === sessionId) {
            removed = true
            return false
          }
          return true
        })
        return data.length === page.data.length ? page : { ...page, data }
      })
      if (!removed) return prev
      return filtered.map((page) => ({ ...page, total: Math.max(0, page.total - 1) }))
    },
    { revalidate: false }
  )
}

export const useUpdateSession = (agentId: string | null) => {
  const { t } = useTranslation()
  const client = useAgentClient()
  const { cache } = useSWRConfig()

  const updateSession: UpdateAgentSessionFunction = useCallback(
    async (form: UpdateSessionForm, options?: UpdateAgentBaseOptions): Promise<AgentSessionEntity | undefined> => {
      if (!agentId) return
      const paths = client.getSessionPaths(agentId)
      const listKey = paths.base
      const sessionId = form.id
      const itemKey = paths.withId(sessionId)
      const cacheLike = cache as unknown as SessionsListCacheLike
      const formWorkspace = workspaceRootOfPaths((form as { accessible_paths?: unknown }).accessible_paths)

      // Optimistic update：写入真实 infinite key；若 form 显式搬仓则先从非目标仓缓存移除。
      // 2026-12-17 #6：跨仓比较用同源归一化 key（服务端可能返回大小写/斜杠/尾分隔符归一形态）。
      for (const target of findCachedSessionsInfiniteLists(cacheLike, listKey)) {
        if (formWorkspace !== undefined && !workspaceRootsEqual(target.workspaceKey, formWorkspace)) {
          removeSessionFromInfiniteList(target.key, sessionId)
        } else {
          mutateInfiniteList(target.key, sessionId, (session) => ({ ...session, ...form }))
        }
      }
      void mutate<AgentSessionEntity>(itemKey, (prev) => (prev ? { ...prev, ...form } : prev), { revalidate: false })

      try {
        const result = await client.updateSession(agentId, form)
        const resultWorkspace = workspaceRootOfPaths((result as { accessible_paths?: unknown }).accessible_paths)
        const targetWorkspace = resultWorkspace !== undefined ? resultWorkspace : formWorkspace
        const targets = findCachedSessionsInfiniteLists(cacheLike, listKey)
        if (targetWorkspace === undefined) {
          // 无法判定目标仓（旧响应无 accessible_paths）→ 仅原位更新已含该会话的缓存。
          for (const target of targets) {
            mutateInfiniteList(target.key, sessionId, () => result)
          }
        } else {
          for (const target of targets) {
            if (workspaceRootsEqual(target.workspaceKey, targetWorkspace)) {
              mutateInfiniteList(target.key, sessionId, () => result, {
                insertIfMissing: { entity: result, pageSize: target.pageSize }
              })
            } else {
              removeSessionFromInfiniteList(target.key, sessionId)
            }
          }
        }
        void mutate(itemKey, result, { revalidate: false })
        if (options?.showSuccessToast ?? true) {
          window.toast.success(t('common.update_success'))
        }
        return result
      } catch (error) {
        // Rollback: revalidate 真实存在（含新旧仓）的列表缓存，恢复服务端真相。
        for (const target of findCachedSessionsInfiniteLists(cacheLike, listKey)) {
          void mutate(target.key)
        }
        void mutate(itemKey)
        window.toast.error({ title: t('agent.session.update.error.failed'), description: getErrorMessage(error) })
        return undefined
      }
    },
    [agentId, cache, client, t]
  )

  const updateModel = useCallback(
    async (sessionId: string, modelId: string, options?: UpdateAgentBaseOptions) => {
      if (!agentId) return
      return updateSession(
        {
          id: sessionId,
          model: modelId
        },
        options
      )
    },
    [agentId, updateSession]
  )

  return { updateSession, updateModel }
}
