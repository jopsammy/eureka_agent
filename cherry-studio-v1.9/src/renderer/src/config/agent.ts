import type { AgentBase, AgentConfiguration } from '@renderer/types'
import type { PermissionModeCard } from '@renderer/types/agent'

// base agent config. no default config for now.
const DEFAULT_AGENT_CONFIG: Omit<AgentBase, 'model'> = {
  accessible_paths: []
} as const

// no default config for now.
export const DEFAULT_CLAUDE_CODE_CONFIG: Omit<AgentBase, 'model'> = {
  ...DEFAULT_AGENT_CONFIG
} as const

export const DEFAULT_CHERRY_CLAW_CONFIG: Omit<AgentBase, 'model'> & { configuration: AgentConfiguration } = {
  ...DEFAULT_AGENT_CONFIG,
  configuration: {
    permission_mode: 'bypassPermissions',
    max_turns: 100,
    env_vars: {},
    soul_enabled: true,
    scheduler_enabled: false,
    scheduler_type: 'interval',
    heartbeat_enabled: true,
    heartbeat_interval: 30
  }
} as const

// ---------------------------------------------------------------------------
// f26 WP5 · Eureka 四档（贤者 | 指挥 | 指挥·议会 | 疯狂）
//
// 分工边界（硬约束，见 f26 spec I7 / topology §八 WP5）：
// - 渲染层**只持有 tier 枚举与显示文案**（i18n key → 本地化显示名）。
// - 渲染层**禁止**定义「显示名 → 契约键（常规档/指挥档/狂奔档）」映射；
//   该映射的唯一落点 = `modules/模块7_档位配置器/` 的 `DISPLAY_TO_PRESET`。
// - 「应用档位」调用**只传 tier id**（'sage' | 'command' | 'council' | 'madness'），
//   由模块7 负责 tier/显示名 → U7 契约键（常规档/指挥档/狂奔档）的映射。
//   本文件不做该映射，也不 import 模块7（跨模块实现依赖禁止，见 AGENTS §3.2）。
// ---------------------------------------------------------------------------

/** 四档固定顺序：贤者 | 指挥 | 指挥·议会 | 疯狂。 */
export const EUREKA_TIERS = ['sage', 'command', 'council', 'madness'] as const

export type EurekaTier = (typeof EUREKA_TIERS)[number]

/** 三档顺序显式导出别名（消费方按序渲染）。 */
export const EUREKA_TIER_ORDER: readonly EurekaTier[] = EUREKA_TIERS

/** localStorage key（显示态 = 持久态）。 */
export const EUREKA_TIER_STORAGE_KEY = 'eureka.mode.tier'

/** 缺省档 = 贤者（读取非法/缺失值一律回退）。 */
export const DEFAULT_EUREKA_TIER: EurekaTier = 'sage'

/** 仅显示文案的 i18n key 映射（不含任何契约键语义）。 */
export const TIER_LABEL_KEY: Record<EurekaTier, string> = {
  sage: 'eureka.mode.tier.sage',
  command: 'eureka.mode.tier.command',
  council: 'eureka.mode.tier.council',
  madness: 'eureka.mode.tier.madness'
}

/**
 * 人类手动压缩入口是否可见（f26 WP3 C4=A 旧口径已被 2026-12-10 用户语义纠正覆盖）。
 *
 * 「人类手动压缩入口」（GUI/TUI 的“压缩对话”）与「agent 自压缩工具暴露」解耦：
 * 这是**人类主动入口**，必须在**所有档位**可见/可用；档位只门控 agent 自压缩工具
 * 暴露（见 `u0_capability_exposure` / `is_compaction_exposed`），不再决定本项是否渲染。
 * 仅对合法 tier 恒真（非法值防御性返回 false）。纯函数，供 MessageMenubar 与单测共用。
 */
export function isCompactionMenuVisible(tier: EurekaTier): boolean {
  return EUREKA_TIERS.includes(tier)
}

/** 非法值守卫（未知值不得静默透传）。 */
export function isEurekaTier(value: unknown): value is EurekaTier {
  return typeof value === 'string' && (EUREKA_TIERS as readonly string[]).includes(value)
}

// ---------------------------------------------------------------------------
// f26 W4-M1b WP7 · Agent 表单的 madoka 门控（empty-model-exemption）
//
// 语义（关 eureka = 关 Madoka = 纯 chatbox）：
// - chat 态（madokaEnabled=false）**不提供** `eureka` agent 类型（eureka 特有面不可达）；
// - `eureka` 的「空 model 豁免」只在 eureka 态生效；chat 态一律要求 model。
// - 纯函数，供 AgentModal 与单测共用（不 import 主进程/模块7）。
// ---------------------------------------------------------------------------

export interface AgentTypeOption {
  value: string
  label: string
}

/**
 * 可用 agent 类型（chat 态隐藏 eureka）。
 *
 * @param madokaEnabled 外层启闭（settings.madokaEnabled）
 * @param currentType   当前表单值；若已在编辑 eureka agent（切换前残值），仍保留其
 *                     选项以便显示（不新造 eureka 入口）。
 */
export function resolveAgentTypeOptions(
  madokaEnabled: boolean,
  currentType?: string
): AgentTypeOption[] {
  const options: AgentTypeOption[] = [{ value: 'code-agent', label: 'Code Agent' }]
  if (madokaEnabled || currentType === 'eureka') {
    options.push({ value: 'eureka', label: 'Eureka Agent' })
  }
  return options
}

/**
 * 是否允许该 agent 类型在「空 model」下提交（empty-model-exemption 门控）。
 *
 * - `eureka` 且 madoka 开启 → 允许（核驱动，模型可选绑定）；
 * - 其余（含 chat 态的 eureka 残值）→ 不允许。
 */
export function isAgentModelOptional(type: string, madokaEnabled: boolean): boolean {
  return type === 'eureka' && madokaEnabled
}

/** 存储不可用（SSR / 受限环境）时的内存回退，保证 save→load 往返闭合。 */
let memoryTier: EurekaTier = DEFAULT_EUREKA_TIER

function getStorage(): Storage | null {
  try {
    if (typeof window === 'undefined') return null
    return window.localStorage ?? null
  } catch {
    return null
  }
}

/** 读取持久档位；缺失或非法值一律回退 `sage`。 */
export function loadEurekaTier(): EurekaTier {
  const storage = getStorage()
  if (!storage) return memoryTier
  try {
    const raw = storage.getItem(EUREKA_TIER_STORAGE_KEY)
    return isEurekaTier(raw) ? raw : DEFAULT_EUREKA_TIER
  } catch {
    return DEFAULT_EUREKA_TIER
  }
}

/** 写入持久档位（非法值拒绝写入）。 */
export function saveEurekaTier(tier: EurekaTier): void {
  if (!isEurekaTier(tier)) {
    throw new Error(`[eureka] 非法档位: ${String(tier)}`)
  }
  memoryTier = tier
  const storage = getStorage()
  if (!storage) return
  try {
    storage.setItem(EUREKA_TIER_STORAGE_KEY, tier)
  } catch {
    // 存储配额/权限异常不影响内存态（显示态仍与内存一致）
  }
}

/**
 * 「应用档位」applier（接口层占位）。
 * **当前未接线**：cherry 主进程 / 模块3 运行时的应用入口未授权写入（见 SUMMARY 未闭合项）。
 * 接线方式 = 由后续持有主进程写面的支线调用 `setTierApplier(fn)` 注入。
 */
export type TierApplier = (tier: EurekaTier) => void | Promise<void>

let tierApplier: TierApplier | null = null

/** 注入「应用档位」实现（传 null 解除）。 */
export function setTierApplier(fn: TierApplier | null): void {
  tierApplier = fn
}

/** IPC 应用档位函数形状（preload 暴露的 `window.api.eurekaApplyTier`）。 */
type TierApplyIpcFn = (tier: EurekaTier) => Promise<{ default_reply?: string; ec7_enabled?: boolean }>

/** 取 preload 暴露的 IPC 应用函数；环境缺失 / 未暴露 → undefined（调用方失败关闭）。 */
function getTierApplyIpcFn(): TierApplyIpcFn | undefined {
  if (typeof window === 'undefined') return undefined
  const api = (window as unknown as { api?: { eurekaApplyTier?: TierApplyIpcFn } }).api
  return api && typeof api.eurekaApplyTier === 'function' ? api.eurekaApplyTier.bind(api) : undefined
}

/** IPC 回读档位函数形状（preload 暴露的 `window.api.eurekaGetTier`）。 */
type TierSnapshotIpcFn = () => Promise<{ tier?: string; mode?: string; active?: boolean }>

/**
 * 启动时从桥回读真实档位并同步本地显示态（不只依赖 localStorage）。
 * - 桥 GET 返回 `tier`（sage|command|council|madness，映射已在桥侧模块7）；
 * - 不可用 / 非法值 / 失败 → 返回 null（保留本地值，不抛）。
 */
export async function loadEurekaTierFromBridge(): Promise<EurekaTier | null> {
  if (typeof window === 'undefined') return null
  const api = (window as unknown as { api?: { eurekaGetTier?: TierSnapshotIpcFn } }).api
  if (!api || typeof api.eurekaGetTier !== 'function') return null
  try {
    const snapshot = await api.eurekaGetTier()
    const tier = snapshot?.tier
    if (isEurekaTier(tier)) {
      saveEurekaTier(tier)
      return tier
    }
  } catch {
    return null
  }
  return null
}

/** 跨窗口档位变更事件载荷（主进程 `eureka:tier-changed` 的渲染层投影；不含令牌）。 */
export interface EurekaTierChangedEvent {
  tier?: unknown
  mode?: unknown
  display?: unknown
  shared?: unknown
  sourceWebContentsId?: number | null
  sourceWindowId?: number | null
  isSource?: boolean
  at?: number
}

export interface EurekaTierChangedInterpretation {
  tier: EurekaTier
  /** false = 本窗口发起（发起窗口不重复提示/不重复 request）。 */
  remote: boolean
}

/** 校验/解释跨窗口档位事件：非法载荷或非法 tier → null（静默忽略，不污染本地显示态）。 */
export function interpretEurekaTierChangedEvent(payload: unknown): EurekaTierChangedInterpretation | null {
  if (payload === null || typeof payload !== 'object') return null
  const event = payload as EurekaTierChangedEvent
  const tier = event.tier
  if (!isEurekaTier(tier)) return null
  return { tier, remote: event.isSource !== true }
}

type TierChangedSubscribeIpcFn = (callback: (payload: EurekaTierChangedEvent) => void) => (() => void) | void

/**
 * 订阅跨窗口档位变更（preload `window.api.eurekaOnTierChanged`）；返回幂等退订函数。
 * window/api 缺失或订阅抛错 → 退化为空订阅（不抛，单实例/旧 preload 不受影响）。
 */
export function subscribeEurekaTierChanged(listener: (payload: EurekaTierChangedEvent) => void): () => void {
  if (typeof window === 'undefined') return () => {}
  const api = (window as unknown as { api?: { eurekaOnTierChanged?: TierChangedSubscribeIpcFn } }).api
  const subscribe =
    api && typeof api.eurekaOnTierChanged === 'function' ? api.eurekaOnTierChanged.bind(api) : undefined
  if (!subscribe) return () => {}
  let active = true
  let unsubscribe: (() => void) | void = undefined
  try {
    unsubscribe = subscribe((payload) => {
      if (!active) return
      try {
        listener(payload)
      } catch {
        // 渲染层回调异常不得影响后续档位同步/其它监听
      }
    })
  } catch {
    return () => {}
  }
  return () => {
    if (!active) return
    active = false
    try {
      if (typeof unsubscribe === 'function') unsubscribe()
    } catch {
      /* 退订失败不抛 */
    }
  }
}

/**
 * 应用档位（f26 WP5 收口 · F3-A UI 唯一通道）：**只经主进程 IPC**。
 *
 * - 渲染层只传 tier id（`sage|command|council|madness`）；tier → 契约键映射唯一落点 =
 *   `modules/模块7` 的 `TIER_TO_PRESET`（桥侧解析），渲染层不复制映射。
 * - 机器令牌由**主进程**读取并放入 `X-Eureka-Mode-Token`；渲染层**不持有令牌**、
 *   **禁止直接 fetch 模式端点**。
 * - 函数名 / 签名保持不变（`bridgeBaseURL` / `fetchImpl` 仅为向后兼容占位，**已不使用**）；
 *   失败（`window.api` 缺失 / IPC reject / 非 2xx）一律向上抛，由
 *   `useToggleTransition.onCommit` 回滚前档。
 */
export async function applyTierViaBridge(
  _bridgeBaseURL: string,
  tier: EurekaTier,
  _fetchImpl?: typeof fetch
): Promise<{ default_reply?: string; ec7_enabled?: boolean }> {
  if (!isEurekaTier(tier)) {
    throw new Error(`[eureka] 非法档位: ${String(tier)}`)
  }
  const applyFn = getTierApplyIpcFn()
  if (!applyFn) {
    throw new Error('[eureka] window.api.eurekaApplyTier 不可用——模式通道必须经主进程 IPC（失败关闭）')
  }
  return await applyFn(tier)
}

/**
 * 请求应用档位：先走 applier（若已注入），成功后落盘。
 * - 未注入 applier → 仅落盘，不抛错（当前占位态）。
 * - applier 抛错 / reject → **向上抛出**（调用方 = `useToggleTransition.onCommit`
 *   据此回滚到前档 + 进入 error 相位），且**不落盘**（显示态不与真实态分叉）。
 */
export async function requestApplyTier(tier: EurekaTier): Promise<void> {
  if (!isEurekaTier(tier)) {
    throw new Error(`[eureka] 非法档位: ${String(tier)}`)
  }
  if (tierApplier) {
    await tierApplier(tier)
  }
  saveEurekaTier(tier)
}

export const permissionModeCards: PermissionModeCard[] = [
  {
    mode: 'default',
    // t('agent.settings.tooling.permissionMode.default.title')
    titleKey: 'agent.settings.tooling.permissionMode.default.title',
    titleFallback: 'Normal Mode',
    descriptionKey: 'agent.settings.tooling.permissionMode.default.description',
    descriptionFallback: 'Can read files freely. Asks before editing or running commands.'
  },
  {
    mode: 'plan',
    // t('agent.settings.tooling.permissionMode.plan.title')
    titleKey: 'agent.settings.tooling.permissionMode.plan.title',
    titleFallback: 'Plan Mode',
    descriptionKey: 'agent.settings.tooling.permissionMode.plan.description',
    descriptionFallback: 'Can only read files and make plans. Cannot edit files or run commands.'
  },
  {
    mode: 'acceptEdits',
    // t('agent.settings.tooling.permissionMode.acceptEdits.title')
    titleKey: 'agent.settings.tooling.permissionMode.acceptEdits.title',
    titleFallback: 'Auto-edit Mode',
    descriptionKey: 'agent.settings.tooling.permissionMode.acceptEdits.description',
    descriptionFallback: 'Can read and edit files freely. Asks before running commands.'
  },
  {
    mode: 'bypassPermissions',
    // t('agent.settings.tooling.permissionMode.bypassPermissions.title')
    titleKey: 'agent.settings.tooling.permissionMode.bypassPermissions.title',
    titleFallback: 'Full Auto Mode',
    descriptionKey: 'agent.settings.tooling.permissionMode.bypassPermissions.description',
    descriptionFallback: 'Can do everything without asking. Use with caution.',
    caution: true
  }
]
