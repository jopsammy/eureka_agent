import { useAppDispatch } from '@renderer/store'
import { setActiveAgentId, setActiveSessionIdAction } from '@renderer/store/runtime'
import type { AddAgentForm, CreateAgentResponse, GetAgentResponse } from '@renderer/types'
import { formatErrorMessageWithPrefix } from '@renderer/utils/error'
import { useCallback } from 'react'
import { useTranslation } from 'react-i18next'
import useSWR from 'swr'

import { useApiServer } from '../useApiServer'
import { useRuntime } from '../useRuntime'
import { useAgentClient } from './useAgentClient'

type Result<T> =
  | {
      success: true
      data: T
    }
  | {
      success: false
      error: Error
    }

/**
 * 第二批②A / 需求3：`#/agents` 默认 agent 确定性选择（纯函数，供单测与 AgentPage 复用）。
 *
 * 优先序（避免 `agents[0]` 盲取竞态）：
 * 1. `defaultAgent`（仅当命中现有 agent，防止跨域 preset id 误选）；
 * 2. 首个 `type==='eureka'` agent（其 `accessible_paths[0]` = 项目根，见
 *    `AgentService.initEurekaAgent`：`EUREKA_PROJECT_ROOT || getProjectRoot()`）；
 * 3. `agents[0]`（兜底）。
 */
export function pickDefaultAgentId(
  agents: ReadonlyArray<{ id: string; type?: string }> | undefined,
  defaultAgent?: string | null
): string | null {
  if (!agents || agents.length === 0) return null
  if (defaultAgent && agents.some((agent) => agent.id === defaultAgent)) return defaultAgent
  const eurekaAgent = agents.find((agent) => agent.type === 'eureka')
  if (eurekaAgent) return eurekaAgent.id
  return agents[0].id
}

export const useAgents = () => {
  const { t } = useTranslation()
  const client = useAgentClient()
  const key = client.agentPaths.base
  const { apiServerConfig, apiServerRunning } = useApiServer()

  // Disable SWR fetching when server is not running by setting key to null
  const swrKey = apiServerRunning ? key : null

  const fetcher = useCallback(async () => {
    // API server will start on startup if enabled OR there are agents
    if (!apiServerConfig.enabled && !apiServerRunning) {
      throw new Error(t('apiServer.messages.notEnabled'))
    }
    if (!apiServerRunning) {
      throw new Error(t('agent.server.error.not_running'))
    }
    // The /agents listing endpoint defaults to the schema max so a single fetch returns the full
    // list. NOTE: useUpdateAgent depends on a flat array result.
    const result = await client.listAgents({ sortBy: 'sort_order', orderBy: 'asc' })
    return result.data
  }, [apiServerConfig.enabled, apiServerRunning, client, t])

  // F11-B（2026-09-20）：本 hook 有 6 个挂载点（AgentPage/AgentChat/Agents/
  // EurekaQuickStartButton/AgentModal/ChannelDetail），SWR 默认 dedupingInterval=2s，
  // 启动期渐进挂载超出窗口 → 启动后 ~25s 内「Agents listed」×4。拉宽到 60s 收敛为 1 次；
  // 增删改/排序均走下方 bound mutate 乐观更新，不依赖 revalidate，行为无回退。
  const { data, error, isLoading, mutate } = useSWR(swrKey, fetcher, { dedupingInterval: 60_000 })
  const { chat } = useRuntime()
  const { activeAgentId } = chat
  const dispatch = useAppDispatch()

  const addAgent = useCallback(
    async (form: AddAgentForm): Promise<Result<CreateAgentResponse>> => {
      try {
        const result = await client.createAgent(form)
        void mutate((prev) => [result, ...(prev ?? [])])
        window.toast.success(t('common.add_success'))
        return { success: true, data: result }
      } catch (error) {
        const errorMessage = formatErrorMessageWithPrefix(error, t('agent.add.error.failed'))
        window.toast.error(errorMessage)
        if (error instanceof Error) {
          return { success: false, error }
        } else {
          return { success: false, error: new Error(formatErrorMessageWithPrefix(error, t('agent.add.error.failed'))) }
        }
      }
    },
    [client, mutate, t]
  )

  const deleteAgent = useCallback(
    async (id: string) => {
      try {
        await client.deleteAgent(id)
        dispatch(setActiveSessionIdAction({ agentId: id, sessionId: null }))
        if (activeAgentId === id) {
          const newId = data?.filter((a) => a.id !== id).find(() => true)?.id
          if (newId) {
            dispatch(setActiveAgentId(newId))
          } else {
            dispatch(setActiveAgentId(null))
          }
        }
        void mutate((prev) => prev?.filter((a) => a.id !== id) ?? [])
        window.toast.success(t('common.delete_success'))
      } catch (error) {
        window.toast.error(formatErrorMessageWithPrefix(error, t('agent.delete.error.failed')))
      }
    },
    [activeAgentId, client, data, dispatch, mutate, t]
  )

  const getAgent = useCallback(
    async (id: string) => {
      const result = await client.getAgent(id)
      void mutate((prev) => prev?.map((a) => (a.id === result.id ? result : a)) ?? [])
    },
    [client, mutate]
  )

  const reorderAgents = useCallback(
    async (reorderedList: GetAgentResponse[]) => {
      const orderedIds = reorderedList.map((a) => a.id)
      // Optimistic update
      void mutate(reorderedList, false)
      try {
        await client.reorderAgents(orderedIds)
      } catch (error) {
        void mutate()
        window.toast.error(formatErrorMessageWithPrefix(error, t('agent.reorder.error.failed')))
      }
    },
    [client, mutate, t]
  )

  return {
    agents: data,
    error,
    isLoading,
    addAgent,
    deleteAgent,
    getAgent,
    reorderAgents
  }
}
