/**
 * useEurekaEngage —— 「进入 eureka」IPC 适配层（f43 P4）。
 *
 * 主路径（P4 起）：click → `window.api.eurekaRuntime.ensure({trigger:'click'})`，
 * 由主进程 `EurekaRuntimeManager` 单飞/合并预热与点击（EXECUTION_GUIDE §5 / §3）。
 * 本 hook **不再自己** Git Bash / `kernel.ensureReady` / 拉起核桥；只把 `RuntimeHandle`
 * 适配为已激活的 eureka agent。
 *
 * 回退安全（§12 `EUREKA_LAZY_RUNTIME=0`）：当协调器显式未启用（`blocked:lazy_runtime_disabled`），
 * 才走 **legacy rollback** 一步全栈分支（保留旧行为，不算主路径）。协调器启用后永不进入。
 *
 * 不假绿：`blocked/failed/degraded/cancelled` 一律抛错，绝不 resolve 为 ready。
 */
import { loggerService } from '@logger'
import { useActiveAgent } from '@renderer/hooks/agents/useActiveAgent'
import { useAgentClient } from '@renderer/hooks/agents/useAgentClient'
import { useAgents } from '@renderer/hooks/agents/useAgents'
import { useApiServer } from '@renderer/hooks/useApiServer'
import { useAllProviders } from '@renderer/hooks/useProvider'
import { fetchModels } from '@renderer/services/ApiService'
import { useAppDispatch } from '@renderer/store'
import { updateProvider } from '@renderer/store/llm'
import type { AgentEntity, ApiModel } from '@renderer/types'
import { AgentConfigurationSchema } from '@renderer/types'
import { useCallback } from 'react'
import { useTranslation } from 'react-i18next'

const logger = loggerService.withContext('EurekaEngage')

const EUREKA_AGENT_NAME = 'Eureka Agent'
const APP_INSTANCE_KEY = 'eureka.runtime.appInstanceId'

/** 稳定 per-profile 应用实例 id（单飞 key 的一半；与 main 协调器共享）。 */
export function getEurekaAppInstanceId(): string {
  try {
    const existing = window.localStorage.getItem(APP_INSTANCE_KEY)
    if (existing) return existing
    const id =
      globalThis.crypto?.randomUUID?.() ??
      `eureka-app-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 10)}`
    window.localStorage.setItem(APP_INSTANCE_KEY, id)
    return id
  } catch {
    return 'eureka-renderer'
  }
}

/** 配置指纹（backend/provider+model/agentId 的稳定投影；变化即失效 owned 资源，不 kill shared）。 */
export function buildConfigFingerprint(input: {
  agentId?: string | null
  providers?: Array<{ id?: string; enabled?: boolean; models?: unknown[] }> | null
}): string {
  const providers = (input.providers ?? [])
    .filter((p) => p?.enabled !== false && typeof p?.id === 'string')
    .map((p) => `${p.id}:${Array.isArray(p.models) ? p.models.length : 0}`)
    .sort()
  return ['prokaryon', input.agentId ?? '', ...providers].join('|')
}

export type EngageTrigger = 'click' | 'retry'

/**
 * 资源门分级警告的用户可见提示（2026-12-19）：ready 且存在 warning 时显式 toast，
 * 不阻断 ready；若 `window.toast.warning` 不可用则安全降级（不抛错）。
 */
export function notifyRuntimeResourceWarning(
  warning: { code?: string; message?: string } | undefined | null,
  message: string,
  toast?: { warning?: (msg: string) => void } | null
): boolean {
  if (!warning) return false
  const target =
    toast !== undefined
      ? toast
      : typeof window !== 'undefined'
        ? (window as unknown as { toast?: { warning?: (msg: string) => void } }).toast
        : undefined
  try {
    if (typeof target?.warning !== 'function') return false
    target.warning(message)
    return true
  } catch {
    return false
  }
}

export const useEurekaEngage = () => {
  const { t } = useTranslation()
  const dispatch = useAppDispatch()
  const client = useAgentClient()
  const { apiServerRunning, startApiServer } = useApiServer()
  const { agents, addAgent } = useAgents()
  const { setActiveAgentId } = useActiveAgent()
  const allProviders = useAllProviders()

  // ---- legacy rollback 专用（仅 EUREKA_LAZY_RUNTIME=0 / 协调器未启用时使用） ----
  const ensureApiServer = useCallback(async () => {
    if (apiServerRunning) return
    await startApiServer()
    for (let i = 0; i < 20; i++) {
      const status = await window.api.apiServer.getStatus()
      if (status.running) return
      await new Promise((resolve) => setTimeout(resolve, 250))
    }
    throw new Error('API server failed to start')
  }, [apiServerRunning, startApiServer])

  const ensureModels = useCallback(async (): Promise<ApiModel[]> => {
    let models = (await client.getModels({ limit: 100 })).data || []
    if (models.length > 0) return models
    const candidates = allProviders.filter((p) => p.enabled && p.apiKey && p.type !== 'gemini' && p.type !== 'vertexai')
    for (const provider of candidates) {
      try {
        const fetched = await fetchModels(provider)
        if (!fetched || fetched.length === 0) continue
        dispatch(updateProvider({ id: provider.id, models: fetched, enabled: true }))
        logger.info('Injected provider models', { providerId: provider.id, count: fetched.length })
        break
      } catch (error) {
        logger.warn('Failed to fetch models from provider', { providerId: provider.id, error })
      }
    }
    models = (await client.getModels({ limit: 100 })).data || []
    return models
  }, [allProviders, client, dispatch])

  const ensureEurekaAgent = useCallback(
    async (models: ApiModel[]): Promise<AgentEntity> => {
      const existing = agents?.find((a) => a.type === 'eureka')
      if (existing) return existing
      const model = models[0]
      const result = await addAgent({
        type: 'eureka',
        name: EUREKA_AGENT_NAME,
        description: 'Eureka Agent (Eukaryon-governed)',
        instructions: 'Eureka Agent',
        model: model?.id ?? '',
        accessible_paths: [],
        allowed_tools: [],
        configuration: AgentConfigurationSchema.parse({ permission_mode: 'default' })
      })
      if (!result.success) throw result.error ?? new Error('Failed to create Eureka agent')
      if (!result.data) throw new Error('Failed to create Eureka agent')
      return result.data
    },
    [addAgent, agents]
  )

  /** §12 rollback only：EUREKA_LAZY_RUNTIME=0 时回到一步全栈（协调器未启用）。 */
  const legacyRollbackEngage = useCallback(async (): Promise<AgentEntity> => {
    await window.api.system.getGitBashPathInfo()
    await window.api.kernel.ensureReady()
    await ensureApiServer()
    const models = await ensureModels()
    const agent = await ensureEurekaAgent(models)
    await setActiveAgentId(agent.id)
    return agent
  }, [ensureApiServer, ensureEurekaAgent, ensureModels, setActiveAgentId])

  /**
   * 唯一的唤起入口：把 `ensureEurekaRuntime` 适配为已激活的 eureka agent。
   * click 与预热共用同一主进程 operation（单飞）；此处只发一次请求，不新建第二份。
   */
  const engage = useCallback(
    async (trigger: EngageTrigger = 'click'): Promise<AgentEntity> => {
      try {
        const runtime = window.api?.eurekaRuntime
        if (!runtime?.ensure) {
          // 旧 preload（无协调器）→ 受控回退，保持产品可用。
          return await legacyRollbackEngage()
        }
        const eurekaAgent = agents?.find((a) => a.type === 'eureka')
        const handle = await runtime.ensure({
          trigger,
          requestId: `${trigger}-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`,
          appInstanceId: getEurekaAppInstanceId(),
          configFingerprint: buildConfigFingerprint({ agentId: eurekaAgent?.id, providers: allProviders }),
          priority: 'foreground',
          allowColdStart: true
        })

        if (handle.state === 'ready') {
          const agentId = handle.handles?.agentId ?? eurekaAgent?.id
          if (!agentId) {
            // ready 但无 agentId = 契约缺口，fail-closed（不假绿）。
            throw new Error('eureka runtime ready but agentId is missing')
          }
          if (handle.warning) {
            const warningMessage = t('eureka.runtime.resource_tight', {
              defaultValue:
                '系统内存偏紧，已继续启动；规模化推进可能受限。建议总内存 8GB 及以上，或关闭占用内存的程序。'
            })
            notifyRuntimeResourceWarning(handle.warning, warningMessage)
          }
          await setActiveAgentId(agentId)
          const found = agents?.find((a) => a.id === agentId)
          if (found) return found
          return { id: agentId, type: 'eureka', name: EUREKA_AGENT_NAME } as unknown as AgentEntity
        }

        if (handle.state === 'blocked' && handle.error?.code === 'lazy_runtime_disabled') {
          // §12 rollback only：协调器被显式关闭 → 回到一步全栈。
          logger.warn('EurekaRuntimeManager disabled (lazy_runtime_disabled); legacy rollback engage')
          return await legacyRollbackEngage()
        }

        // blocked / failed / degraded / cancelled / engaging：不得冒充 ready。
        const reason = handle.error?.message ?? `eureka runtime state=${handle.state}`
        throw new Error(reason)
      } catch (error: unknown) {
        const message = error instanceof Error ? error.message : String(error)
        logger.error('Eureka engage failed', { error: message })
        window.toast.error(t('eureka.quickStart.error', 'Eureka Agent 启动失败') + ': ' + message)
        throw error
      }
    },
    [agents, allProviders, legacyRollbackEngage, setActiveAgentId, t]
  )

  return { engage }
}
