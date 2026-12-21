import { DEFAULT_SESSION_PAGE_SIZE } from '@renderer/api/agent'
import { subagentStateRegistry } from '@renderer/services/subagent/subagentState'
import store from '@renderer/store'
import type {
  AgentSessionEntity,
  CreateAgentSessionResponse,
  CreateSessionForm,
  GetAgentSessionResponse,
  ListAgentSessionsResponse
} from '@renderer/types'
import { formatErrorMessageWithPrefix } from '@renderer/utils/error'
import { useCallback, useEffect, useMemo, useRef } from 'react'
import { useTranslation } from 'react-i18next'
import useSWRInfinite from 'swr/infinite'

import { buildSessionDeleteOptions } from './sessionDeleteBackup'
import {
  buildSessionsInfinitePageKey,
  type SessionsInfinitePageKey
} from './sessionsListCache'
import { useAgentClient } from './useAgentClient'
import { useSessionChanged } from './useSessionChanged'

export const useSessions = (
  agentId: string | null,
  pageSize = DEFAULT_SESSION_PAGE_SIZE,
  // E62 工程仓视图键（2026-10-02 变更档 §2.1-4）：渲染层传原始路径
  //（agent.accessible_paths[0]），服务端 workspaceKeyOf 归一后作谓词 +
  // 共享索引远端行合并。缺省不加谓词（既有行为不变）。
  workspaceKey?: string
) => {
  const { t } = useTranslation()
  const client = useAgentClient()

  const getKey = (pageIndex: number, previousPageData: ListAgentSessionsResponse | null) => {
    if (!agentId) return null
    if (previousPageData && previousPageData.data.length < pageSize) return null
    // workspaceKey 入 key：切仓（accessible_paths[0] 变化）→ 键变 → SWR 重新拉取。
    // 2026-12-17：统一经 buildSessionsInfinitePageKey 构造（与 useUpdateSession 缓存对齐同源）。
    return buildSessionsInfinitePageKey(client.getSessionPaths(agentId).base, pageIndex, pageSize, workspaceKey)
  }

  const fetcher = async ([, pageIndex, pageLimit, keyWorkspaceKey]: SessionsInfinitePageKey) => {
    if (!agentId) throw new Error('No active agent.')
    return await client.listSessions(agentId, {
      limit: pageLimit,
      offset: pageIndex * pageLimit,
      workspaceKey: keyWorkspaceKey ?? undefined
    })
  }

  const { data, error, isLoading, isValidating, mutate, size, setSize } = useSWRInfinite(getKey, fetcher)

  const sessions = useMemo(() => {
    if (!data) return []
    return data.flatMap((page) => page.data)
  }, [data])

  // 2026-12-10：会话活动回调需要读取最新列表顺序（事件回调闭包可能滞后）。
  const sessionsRef = useRef<AgentSessionEntity[]>([])
  sessionsRef.current = sessions

  const total = useMemo(() => {
    if (!data || data.length === 0) return 0
    return data[data.length - 1].total
  }, [data])
  const hasMore = sessions.length < total
  const isLoadingMore = isLoading || (size > 0 && data && typeof data[size - 1] === 'undefined')

  const loadMore = useCallback(() => {
    if (!isLoadingMore && hasMore) {
      void setSize((currentSize) => currentSize + 1)
    }
  }, [isLoadingMore, hasMore, setSize])

  const reload = useCallback(async () => {
    await mutate()
  }, [mutate])

  // F21 R17 D5（2026-10-11）：列表变更广播订阅（主进程 push——GUI 建行 / 核镜像登记面
  // 新增（K3 口）/ 自愈收口）→ 重拉列表（跨工作区键实例各自订阅；payload.agentId
  // 缺席/null = 全量刷新）。可选链兼容：旧 preload/mock 无此方法时静默降级
  //（键对齐与 AgentSession_Changed 通路仍在）。
  useEffect(() => {
    if (!agentId) return
    const cleanup = window.api?.agentSessionStream?.onSessionsListChanged?.((data) => {
      if (data?.agentId && data.agentId !== agentId) return
      void mutate()
    })
    return cleanup
  }, [agentId, mutate])

  const createSession = useCallback(
    async (form: CreateSessionForm): Promise<CreateAgentSessionResponse | null> => {
      if (!agentId) return null
      try {
        const result = await client.createSession(agentId, form)
        void mutate(
          (prev) => {
            if (!prev || prev.length === 0) {
              return [{ data: [result], total: 1, limit: pageSize, offset: 0 }]
            }
            const newTotal = prev[0].total + 1
            return prev.map((page, i) => ({
              ...page,
              data: i === 0 ? [result, ...page.data] : page.data,
              total: newTotal
            }))
          },
          { revalidate: false }
        )
        return result
      } catch (error) {
        window.toast.error(formatErrorMessageWithPrefix(error, t('agent.session.create.error.failed')))
        return null
      }
    },
    [agentId, client, mutate, pageSize, t]
  )

  const getSession = useCallback(
    async (id: string): Promise<GetAgentSessionResponse | null> => {
      if (!agentId) return null
      try {
        const result = await client.getSession(agentId, id)
        void mutate(
          (prev) =>
            prev?.map((page) => ({
              ...page,
              data: page.data.map((session) => (session.id === result.id ? result : session))
            })),
          { revalidate: false }
        )
        return result
      } catch (error) {
        window.toast.error(formatErrorMessageWithPrefix(error, t('agent.session.get.error.failed')))
        return null
      }
    },
    [agentId, client, mutate, t]
  )

  const deleteSession = useCallback(
    async (id: string): Promise<boolean> => {
      if (!agentId) return false
      try {
        // 备份清理配置：按 settings 构造可选 backup（无配置则 undefined，handler 仍扫默认目录）。
        const settings = store.getState().settings
        const options = await buildSessionDeleteOptions(settings, (target) => window.api.resolvePath(target))
        await client.deleteSession(agentId, id, options)
        // f14 SB2b / E54 补强（O-2 残留卫生接线）：会话删除 → 唯一状态机显式清理（消除残留记录）
        subagentStateRegistry.remove(id)
        void mutate(
          (prev) => {
            if (!prev || prev.length === 0) return prev
            const newTotal = prev[0].total - 1
            return prev.map((page) => ({
              ...page,
              data: page.data.filter((session) => session.id !== id),
              total: newTotal
            }))
          },
          { revalidate: false }
        )
        return true
      } catch (error) {
        window.toast.error(formatErrorMessageWithPrefix(error, t('agent.session.delete.error.failed')))
        return false
      }
    },
    [agentId, client, mutate, t]
  )

  // 2026-12-17 二次修复 + 复核：统一 reorder 持久化通路。
  // - optimisticList 存在（列表内拖动/已加载页内上浮）→ 先乐观替换缓存；
  // - 无 optimisticList（active 不在已加载分页，无本地实体可乐观插入）→ 持久化成功后
  //   mutate() 重拉，让侧栏从目录读回新顺序；
  // - 失败统一 mutate() 回滚 + toast（不静默吞错）。
  const persistReorder = useCallback(
    async (orderedIds: string[], optimisticList?: AgentSessionEntity[]) => {
      if (!agentId) return
      if (optimisticList) {
        // Optimistic update: replace all pages with single page containing reordered list
        void mutate(
          (prev) => {
            const realTotal = prev && prev.length > 0 ? prev[prev.length - 1].total : optimisticList.length
            return [{ data: optimisticList, total: realTotal, limit: pageSize, offset: 0 }]
          },
          { revalidate: false }
        )
      }
      try {
        // 2026-12-17 二次修复：拖动/上浮必须写当前侧栏展示的 workspace 目录，
        // 透传当前列表的 workspaceKey，避免服务端回退 agent 默认仓。
        await client.reorderSessions(agentId, orderedIds, workspaceKey ?? undefined)
        if (!optimisticList) {
          await mutate()
        }
      } catch (error) {
        void mutate()
        window.toast.error(formatErrorMessageWithPrefix(error, t('agent.session.reorder.error.failed')))
      }
    },
    [agentId, client, mutate, pageSize, t, workspaceKey]
  )

  const reorderSessions = useCallback(
    async (reorderedList: AgentSessionEntity[]) => {
      if (!agentId) return
      await persistReorder(
        reorderedList.map((s) => s.id),
        reorderedList
      )
    },
    [agentId, persistReorder]
  )

  // 2026-12-10：活跃会话上浮——会话运行/更新事件到达时，把它提到列表首位并持久化。
  // 先持久化（reorderSessions 内部 await 目录写入）再由 useSessionChanged 重拉，
  // 重拉读取的是新顺序 → 不再闪回拖动前的旧顺序。
  // 2026-12-17 复核：active 不在当前已加载分页（如 21st 会话）时，仍把
  // [sessionId, ...已加载 ids] 写为目录顺序并重拉；已在首位/空列表 no-op。
  // 2026-12-17 第二轮复核：`allowMissing` 区分 active 上浮（true，受 gating/active 归属
  // 当前 workspace 保护）与事件上浮（默认 false，严格模式：index===-1 不调用 reorder，
  // 防跨仓会话变化经当前 workspaceKey 写目录/本地 sort_order）。
  const promoteSessionToTop = useCallback(
    async (sessionId: string, options?: { allowMissing?: boolean }) => {
      if (!sessionId) return
      const list = sessionsRef.current
      const index = list.findIndex((session) => session.id === sessionId)
      if (index === 0) return
      if (index > 0) {
        const next = [list[index], ...list.slice(0, index), ...list.slice(index + 1)]
        await persistReorder(
          next.map((s) => s.id),
          next
        )
        return
      }
      if (!options?.allowMissing) return
      if (list.length === 0) return
      await persistReorder([sessionId, ...list.map((s) => s.id)])
    },
    [persistReorder]
  )

  // 事件路径严格模式（不跨仓）：仅当会话已在当前已加载列表（index>0）才上浮。
  const promoteSessionFromEvent = useCallback(
    (sessionId: string) => promoteSessionToTop(sessionId, { allowMissing: false }),
    [promoteSessionToTop]
  )

  // Auto-refresh when IM channel creates/updates sessions (+ active session promotion)
  useSessionChanged(agentId ?? undefined, reload, promoteSessionFromEvent)

  return {
    sessions,
    total,
    hasMore,
    error,
    isLoading,
    isLoadingMore,
    isValidating,
    reload,
    loadMore,
    createSession,
    getSession,
    deleteSession,
    reorderSessions,
    // 2026-12-17 二次修复：导出活跃会话上浮入口（GUI 运行态信号在 Sessions.tsx 订阅，
    // 与既有 AgentSession_Changed 路径共用同一 reorder 持久化通路）。
    promoteSessionToTop
  }
}
