/**
 * f45 · P11 —— 自定义代理（输入栏套皮）数据层。
 *
 * 消费 `window.api.eurekaAgents`（f45 P12 主进程薄客户端）：
 * - `list()` → 可绑定清单（仅 `primary` / `all`，V8；`subagent` / `hidden` 不显示）；
 * - `bind({sessionId, agent})` → 会话绑定（绑定已落核会话，P6 `bind_agent`）；
 *   解绑 = 绑定回 `{agent:'eureka'}`；回合进行中核侧返回 409（V3）。
 *
 * 会话绑定 store 为**模块级 Map**（sessionId → agentId），空/缺失 = `eureka`：
 * - 切会话/新建时从 store 读取，不把上一会话的选择带过去（J4）；
 * - 绑定成功才写入，失败/409 保留既有状态并回传 typed error（不假成功，J5）。
 *
 * 发送链说明：绑定已落核会话（P6），发送时核按会话绑定使用 agent；
 * 本叶不改 messageThunk / 主进程发送路径。
 */
import { useCallback, useEffect, useRef, useState } from 'react'

/** 默认（未套皮）agent id；解绑即绑定回该值。 */
export const EUREKA_DEFAULT_AGENT = 'eureka'

/** 可绑定清单项（列表摘要，不含 prompt）。 */
export interface EurekaAgentSummary {
  id: string
  description: string
  mode: string
}

/** 非法 md 扫描错误（透传展示，不改写）。 */
export interface EurekaAgentScanErrorLike {
  id?: string
  file?: string
  code?: string
  message?: string
  field?: string
}

export interface CustomAgentBindError {
  code: string
  message: string
}

export interface CustomAgentBindResult {
  ok: boolean
  error?: CustomAgentBindError
}

export interface UseEurekaAgentsResult {
  agents: EurekaAgentSummary[]
  errors: EurekaAgentScanErrorLike[]
  loading: boolean
  error: string | null
  reload: () => void
}

export interface SessionCustomAgentController {
  agents: EurekaAgentSummary[]
  boundAgentId: string
  loading: boolean
  error: string | null
  running: boolean
  canChange: boolean
  bindAgent: (agentId: string | null) => Promise<CustomAgentBindResult>
}

/** V8：会话绑定仅 primary / all；subagent 仅经 task；hidden 不显示。 */
const BINDABLE_MODES = new Set(['primary', 'all'])

/** 模块级会话绑定 store（sessionId → agentId；空/缺失 = eureka）。 */
const bindingStore = new Map<string, string>()

/** 读取会话绑定：无记录返回 `eureka`（不跨会话泄漏）。 */
export function getBoundAgent(sessionId: string | null): string {
  if (!sessionId) return EUREKA_DEFAULT_AGENT
  return bindingStore.get(sessionId) ?? EUREKA_DEFAULT_AGENT
}

/** 写入会话绑定；传 eureka / 空值等价于清除。 */
export function setBoundAgent(sessionId: string | null, agentId: string): void {
  if (!sessionId) return
  if (!agentId || agentId === EUREKA_DEFAULT_AGENT) {
    bindingStore.delete(sessionId)
    return
  }
  bindingStore.set(sessionId, agentId)
}

/** 清除会话绑定。 */
export function clearBoundAgent(sessionId: string | null): void {
  if (!sessionId) return
  bindingStore.delete(sessionId)
}

/** 测试用：重置整张会话绑定 store。 */
export function __resetCustomAgentBindingStore(): void {
  bindingStore.clear()
}

const errText = (error: unknown): string => (error instanceof Error ? error.message : String(error))

const toSummary = (record: unknown): EurekaAgentSummary | null => {
  if (!record || typeof record !== 'object') return null
  const candidate = record as { id?: unknown; description?: unknown; mode?: unknown }
  if (typeof candidate.id !== 'string' || candidate.id === '') return null
  if (typeof candidate.mode !== 'string' || !BINDABLE_MODES.has(candidate.mode)) return null
  return {
    id: candidate.id,
    description: typeof candidate.description === 'string' ? candidate.description : '',
    mode: candidate.mode
  }
}

/** 读取可绑定自定义代理清单（list 成功过滤 mode；失败 fail-loud 记录 error）。 */
export function useEurekaAgents(): UseEurekaAgentsResult {
  const [agents, setAgents] = useState<EurekaAgentSummary[]>([])
  const [errors, setErrors] = useState<EurekaAgentScanErrorLike[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [reloadTick, setReloadTick] = useState(0)
  const mountedRef = useRef(true)

  const reload = useCallback((): void => {
    setReloadTick((tick) => tick + 1)
  }, [])

  useEffect(() => {
    mountedRef.current = true
    setLoading(true)
    setError(null)

    const api = window.api?.eurekaAgents
    if (!api?.list) {
      setAgents([])
      setErrors([])
      setLoading(false)
      setError('eurekaAgents API unavailable')
      return () => {
        mountedRef.current = false
      }
    }

    api
      .list()
      .then((res) => {
        if (!mountedRef.current) return
        if (res?.success) {
          const data = res.data as { agents?: unknown[]; errors?: EurekaAgentScanErrorLike[] } | null | undefined
          const rawAgents = Array.isArray(data?.agents) ? data.agents : []
          setAgents(rawAgents.map(toSummary).filter((item): item is EurekaAgentSummary => item !== null))
          setErrors(Array.isArray(data?.errors) ? data.errors : [])
        } else {
          setAgents([])
          setErrors([])
          setError(res?.error?.message ?? 'failed to load custom agents')
        }
      })
      .catch((e: unknown) => {
        if (!mountedRef.current) return
        setAgents([])
        setErrors([])
        setError(errText(e))
      })
      .finally(() => {
        if (mountedRef.current) setLoading(false)
      })

    return () => {
      mountedRef.current = false
    }
  }, [reloadTick])

  return { agents, errors, loading, error, reload }
}

/**
 * 会话级自定义代理状态 / 动作。
 *
 * @param sessionId 当前会话（null = 无会话，绑定动作直接拒绝）
 * @param running   回合是否进行中；true 时 `canChange=false` 且 `bindAgent` 不触发 IPC（V3）
 */
export function useSessionCustomAgent(
  sessionId: string | null,
  running: boolean
): SessionCustomAgentController {
  const { agents, loading, error } = useEurekaAgents()
  const [boundAgentId, setBoundAgentId] = useState<string>(() => getBoundAgent(sessionId))

  // 切会话/新建重置：sessionId 变化即从 store 读取（无记录 = eureka，不泄漏上一会话）。
  useEffect(() => {
    setBoundAgentId(getBoundAgent(sessionId))
  }, [sessionId])

  const canChange = !running

  const bindAgent = useCallback(
    async (agentId: string | null): Promise<CustomAgentBindResult> => {
      if (!sessionId) {
        return { ok: false, error: { code: 'no_active_session', message: 'no active session' } }
      }
      // V3：回合进行中冻结——不调用 IPC，直接拒绝。
      if (running) {
        return { ok: false, error: { code: 'session_busy', message: 'session is running' } }
      }

      const target = agentId && agentId !== EUREKA_DEFAULT_AGENT ? agentId : EUREKA_DEFAULT_AGENT
      const api = window.api?.eurekaAgents
      if (!api?.bind) {
        return { ok: false, error: { code: 'agent_api_unavailable', message: 'eurekaAgents API unavailable' } }
      }

      try {
        const res = await api.bind({ sessionId, agent: target })
        if (res?.success) {
          if (target === EUREKA_DEFAULT_AGENT) clearBoundAgent(sessionId)
          else setBoundAgent(sessionId, target)
          setBoundAgentId(target)
          return { ok: true }
        }
        // f45 B7e：首发前核会话尚不存在（bind → EUREKA_SESSION_NOT_FOUND / 404）。
        // 选择仍应生效：记录本会话所选 agent，实际绑定由首发 prompt 携带 agent 完成。
        const rawCode = res?.error?.code ?? 'agent_bind_failed'
        if (res?.status === 404 || rawCode === 'EUREKA_SESSION_NOT_FOUND') {
          if (target === EUREKA_DEFAULT_AGENT) clearBoundAgent(sessionId)
          else setBoundAgent(sessionId, target)
          setBoundAgentId(target)
          return { ok: true }
        }
        // busy 409 → 归一到 EUREKA_SESSION_CONFLICT（透传，不吞）；其它保留核/桥 code。
        const code = res?.status === 409 ? 'EUREKA_SESSION_CONFLICT' : rawCode
        return {
          ok: false,
          error: { code, message: res?.error?.message ?? 'failed to bind custom agent' }
        }
      } catch (e) {
        return { ok: false, error: { code: 'agent_bind_failed', message: errText(e) } }
      }
    },
    [sessionId, running]
  )

  return { agents, boundAgentId, loading, error, running, canChange, bindAgent }
}
