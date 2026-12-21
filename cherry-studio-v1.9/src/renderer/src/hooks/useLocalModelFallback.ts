/**
 * useLocalModelFallback —— 本地降级模型接线（f44 F44-A3）。
 *
 * 职责（无标准 provider 时）：
 * - 读主进程 A1 暴露的 `window.api.eurekaLocalModel.status()`（防御式可选链，A1 未落地时不崩）；
 * - 本地未运行 → 触发 `ensure()`（非阻塞、失败不崩）；
 * - 本地运行 → 确保 Redux 里存在 `eureka-local` provider（不存在 addProvider，存在按最新 port updateProvider），
 *   并仅在当前默认模型为空 / 已指向本地时把默认模型切到本地。
 * - 有标准 provider 时：不 ensure、不注入、不抢占。
 *
 * 状态来源（首启自动激活修复）：`status` 不再由组件内 `useState` 持有，而是订阅
 * `localModelFallbackStore`（进程内单一真相源）。`ensure()` 后无条件刷新 + 有界轮询兜底，
 * 使本地模型后启动完成即翻 `degraded=on`，无需 reload；所有消费者（banner / MadokaSwitch /
 * MadokaRuntime）读到同一 `running/port`，不再各自漂移。
 *
 * `visible` 为横幅显隐判据（无标准 provider → true）。配置标准 provider 后自动消失。
 */
import {
  EUREKA_LOCAL_MODEL_ID,
  EUREKA_LOCAL_MODEL_REF,
  EUREKA_LOCAL_PROVIDER_ID,
  buildEurekaLocalBaseUrl,
  buildEurekaLocalProvider,
  isDegradedLocalModel,
  isStandardProviderConfigured,
  mapBackendToMode,
  pickLocalDefaultModel,
  type EurekaLocalBackend
} from '@renderer/config/localModelProvider'
import {
  getLocalModelBridge,
  getLocalModelStatusSnapshot,
  readStatus,
  refreshLocalModelStatus,
  startStatusPolling,
  stopStatusPolling,
  subscribeLocalModelStatus
} from '@renderer/hooks/localModelFallbackStore'
import { SEED_IMPORTED_EVENT } from '@renderer/hooks/useOnboardingState'
import NavigationService from '@renderer/services/NavigationService'
import { useAppDispatch, useAppSelector } from '@renderer/store'
import { addProvider, setDefaultModel, updateProvider } from '@renderer/store/llm'
import type { Provider } from '@renderer/types'
import { useCallback, useEffect, useRef, useSyncExternalStore } from 'react'

/**
 * provider-settled gate 宽限（f44 F44-A2 / R5）。
 *
 * 背景（R5 竞态）：首帧 / 配置 seed 完成前，`state.llm.providers` 可能仍为空。
 * 旧逻辑会当场判定「无标准 provider」并立即 `ensure()` 启动本地 llama；随后 seed
 * 注入标准 provider，本地服务已白启动（浪费 GPU/CPU + 抢占默认模型窗口）。
 *
 * 策略：首次挂载 / `providers` 变化后先等待 `PROVIDER_SETTLE_GRACE_MS`，宽限结束后
 * 用 `providersRef` 的最新值重新判定；期间标准 provider 出现则 effect cleanup 取消计时器。
 * 若捕获到 seed 导入事件，则用 `SEED_SETTLE_MS` 缩短等待（事件后再留一小段给 Redux
 * 状态落定）——seed 是「provider 即将就绪」的明确信号，固定宽限只作为拿不到信号时的
 * 保守回退。
 */
export const PROVIDER_SETTLE_GRACE_MS = 1000
export const SEED_SETTLE_MS = 150

/** 主进程本地模型状态（对齐 spec §四 planned；A1 未落地时字段可缺）。 */
export interface EurekaLocalModelStatus {
  running?: boolean
  backend?: string
  port?: number
  model?: string
  pid?: number
  degraded?: boolean
}

export interface LocalModelFallbackState {
  visible: boolean
  /** 本地纯对话降级态 = 无标准 provider 且本地 running（eureka 入口冻结判据）。 */
  degraded: boolean
  mode: EurekaLocalBackend
  backend: string
  status: EurekaLocalModelStatus | null
  openSettings: () => void
}

/** provider 是否需要按最新端口/模型刷新（避免无变化时反复 dispatch 造成循环）。 */
export function needsLocalProviderUpdate(
  existing: Provider | undefined,
  desired: Provider
): boolean {
  if (!existing) return true
  if (existing.apiHost !== desired.apiHost) return true
  if (existing.enabled !== true) return true
  const hasModel = Array.isArray(existing.models) && existing.models.some((m) => m.id === EUREKA_LOCAL_MODEL_ID)
  return !hasModel
}

const OPEN_SETTINGS_PATH = '/settings/provider'

export function useLocalModelFallback(): LocalModelFallbackState {
  const dispatch = useAppDispatch()
  const providers = useAppSelector((state) => state.llm.providers)
  const defaultModel = useAppSelector((state) => state.llm.defaultModel)
  // 单一真相源：所有消费者订阅同一 store，running/port 不再各持一份。
  const status = useSyncExternalStore(
    subscribeLocalModelStatus,
    getLocalModelStatusSnapshot,
    getLocalModelStatusSnapshot
  )
  const ensureAttemptedRef = useRef(false)

  // 每次渲染同步最新 providers：宽限计时器回调里用它重新判定，避免 stale closure。
  const providersRef = useRef(providers)
  providersRef.current = providers
  // seed 导入事件一旦观察到，后续 effect 重跑都沿用短宽限（事件不会重复派发）。
  const seedImportedRef = useRef(false)

  const standardConfigured = isStandardProviderConfigured(providers)
  const visible = !standardConfigured
  const degraded = isDegradedLocalModel(providers, status?.running)

  // 状态读取 + provider-settled gate 后的 non-blocking ensure。
  useEffect(() => {
    let cancelled = false
    const bridge = getLocalModelBridge()
    let settleTimer: ReturnType<typeof setTimeout> | undefined

    // 宽限结束后再判定：标准 provider 仍缺席、本地未运行、且从未尝试过 → 才 ensure。
    const runEnsureIfNeeded = async () => {
      if (cancelled) return
      if (isStandardProviderConfigured(providersRef.current)) return
      if (ensureAttemptedRef.current) return

      const current = await refreshLocalModelStatus()
      if (current?.running) return
      if (ensureAttemptedRef.current) return

      // ensureAttemptedRef 只在真正调用 ensure 前一刻置位；cleanup 取消的计时器不置位。
      ensureAttemptedRef.current = true
      // 先起有界轮询：即便本 effect 随后被 cleanup、ensure 慢返回或续体被取消，
      // 共享 store 仍会持续重读，本地后启动完成即翻 degraded=on（修复首启缺陷）。
      startStatusPolling()
      try {
        await bridge?.ensure?.()
      } catch {
        // 失败不崩：保持未运行；轮询继续在超期内兜底（崩溃重启/慢启动）。
      }
      // 无条件刷新共享真相源——不看 cancelled（旧实例也要更新单一真相源）。
      await refreshLocalModelStatus()
    }

    const scheduleSettle = (delay: number) => {
      if (settleTimer !== undefined) clearTimeout(settleTimer)
      settleTimer = setTimeout(() => {
        settleTimer = undefined
        void runEnsureIfNeeded()
      }, delay)
    }

    // 首帧/变化后若已有标准 provider，本就不该 ensure；否则先等宽限再判。
    if (!isStandardProviderConfigured(providers) && !ensureAttemptedRef.current) {
      scheduleSettle(seedImportedRef.current ? SEED_SETTLE_MS : PROVIDER_SETTLE_GRACE_MS)
    }

    // seed 信号优先：导入完成意味着 provider 已注入，给一小段让 Redux 状态落定；
    // 若标准 provider 已就位则直接取消计时器。
    const onSeedImported = () => {
      seedImportedRef.current = true
      if (isStandardProviderConfigured(providersRef.current) || ensureAttemptedRef.current) {
        if (settleTimer !== undefined) {
          clearTimeout(settleTimer)
          settleTimer = undefined
        }
        return
      }
      scheduleSettle(SEED_SETTLE_MS)
    }
    window.addEventListener(SEED_IMPORTED_EVENT, onSeedImported)

    // 立即读一次状态（仅供横幅/注入用；ensure 仍受 gate 约束）。
    void refreshLocalModelStatus()

    return () => {
      cancelled = true
      if (settleTimer !== undefined) {
        clearTimeout(settleTimer)
        settleTimer = undefined
      }
      window.removeEventListener(SEED_IMPORTED_EVENT, onSeedImported)
    }
  }, [providers])

  // 标准 provider 一旦配置，本地降级无需再轮询（status 仍保留供消费者读取）。
  useEffect(() => {
    if (standardConfigured) stopStatusPolling()
  }, [standardConfigured])

  // 本地运行 + 无标准 provider → 注入/刷新 provider，并在允许时切换默认模型。
  useEffect(() => {
    if (standardConfigured) return
    if (!status?.running || typeof status.port !== 'number') return

    const baseUrl = buildEurekaLocalBaseUrl(status.port)
    const desired = buildEurekaLocalProvider(baseUrl)
    const existing = providers.find((provider) => provider.id === EUREKA_LOCAL_PROVIDER_ID)

    if (!existing) {
      dispatch(addProvider(desired))
    } else if (needsLocalProviderUpdate(existing, desired)) {
      dispatch(
        updateProvider({
          id: EUREKA_LOCAL_PROVIDER_ID,
          name: desired.name,
          type: desired.type,
          apiKey: desired.apiKey,
          apiHost: desired.apiHost,
          models: desired.models,
          enabled: true
        })
      )
    }

    const nextRef = pickLocalDefaultModel(providers, defaultModel)
    if (!nextRef) return
    const currentRef = defaultModel?.id ? `${defaultModel.provider}:${defaultModel.id}` : ''
    if (currentRef !== nextRef && desired.models[0]) {
      dispatch(setDefaultModel({ model: { ...desired.models[0] } }))
    }
  }, [standardConfigured, status, providers, defaultModel, dispatch])

  const openSettings = useCallback(() => {
    // 横幅挂在 Router 之外（PersistGate 内、U6Gate 附近），不能用 useNavigate。
    // 三级稳健导航（2026-12-04）：① NavigationService 单例（useMCPServers 同先例，
    // 提供路由器真实 navigate）→ ② 全局 window.navigate（HomePage 注入）→ ③ hash 兜底。
    // 注意：横幅覆盖在顶部 drag 区之上，Banner 必须自带 -webkit-app-region: no-drag，
    // 否则点击被窗口拖拽吞掉（本次「去配置」失效的直接原因）。
    if (NavigationService.navigate) {
      NavigationService.navigate(OPEN_SETTINGS_PATH)
      return
    }
    if (typeof window !== 'undefined' && typeof window.navigate === 'function') {
      window.navigate(OPEN_SETTINGS_PATH)
      return
    }
    if (typeof window !== 'undefined') {
      window.location.hash = `#${OPEN_SETTINGS_PATH}`
    }
  }, [])

  return {
    visible,
    degraded,
    mode: mapBackendToMode(status?.backend),
    backend: status?.backend ?? 'unknown',
    status,
    openSettings
  }
}

export { EUREKA_LOCAL_MODEL_REF, getLocalModelBridge, readStatus }
