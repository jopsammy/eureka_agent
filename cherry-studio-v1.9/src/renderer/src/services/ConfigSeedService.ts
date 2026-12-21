/**
 * F21 R4-B（2026-10-06，人类裁决方案 B）：多开配置 JSON seed 单向播种——渲染层服务。
 *
 * 职责两段：
 * - 导出侧（父实例）：buildSeedPayload = 从 store 白名单**解构精确收集** llm 7 字段 +
 *   onboarding 标志（**禁止整 slice 盲拷**；backup 凭据〔webdav/s3〕与主题/其余 slice
 *   结构性排除在白名单外——人类裁决红线「备份凭据绝不迁」）。
 * - 导入侧（新实例首启）：applySeedToStore = 运行时守卫 + 白名单重拾（未受信 seed 的
 *   rogue 字段剥离）→ dispatch importLlmSeed 合并 + onboarding 置位 + 事件派发
 *  （SEED_IMPORTED_EVENT——onboarding 门闭合，见 useOnboardingState）。
 *
 * 安全边界：key 仅同机父→子单向（本模块零网络面）；seed 由主进程读后即删（单向一次性）；
 * 损坏/版本不符 = 忽略（守卫拒绝，fail-safe 全新引导）。
 *
 * 变更档：.trae/documents/20261006_模块0_多开配置seed迁移.md
 */
import type { Dispatch } from '@reduxjs/toolkit'

import { ONBOARDING_COMPLETED_KEY, SEED_IMPORTED_EVENT } from '@renderer/hooks/useOnboardingState'
import { setApiServerApiKey, setApiServerEnabled, setApiServerPort } from '@renderer/store/settings'
// 注意：llm.ts 仅 type-only 导入——其静态运行时图经 config/models/vision.ts →
// services/AssistantService 进入 store/assistants↔AssistantService 已知 TDZ 环（AGENTS §4.8），
// 本模块被 SpawnInstanceButton 静态引入（组件图必须零环边）；importLlmSeed 运行时依赖
// 改由 applySeedToStore 内**动态 import**（调用点在 init.ts/测试，届时 store 图不在求值中）。
import type { LlmState } from '@renderer/store/llm'
import type { ApiServerConfig } from '@renderer/types'

export const SEED_SCHEMA_VERSION = 1

/** seed 的 llm 白名单键集（单一真相源——build 与 apply 两端共用）。 */
const LLM_WHITELIST_KEYS = [
  'providers',
  'defaultModel',
  'quickModel',
  'translateModel',
  'topicNamingModel',
  'quickAssistantId',
  'settings'
] as const

type LlmSeedBody = Pick<LlmState, (typeof LLM_WHITELIST_KEYS)[number]>

export interface EurekaConfigSeedV1 {
  schemaVersion: 1
  llm: LlmSeedBody
  onboardingCompleted: boolean
}

/** 导出侧：白名单解构收集（勾选携带时由 SpawnInstanceButton 调用）。 */
export function buildSeedPayload(state: { llm: LlmState }): EurekaConfigSeedV1 {
  const { providers, defaultModel, quickModel, translateModel, topicNamingModel, quickAssistantId, settings } =
    state.llm
  return {
    schemaVersion: SEED_SCHEMA_VERSION,
    llm: { providers, defaultModel, quickModel, translateModel, topicNamingModel, quickAssistantId, settings },
    onboardingCompleted: true
  }
}

/** 运行时守卫（未受信输入——seed 文件内容可能被篡改/损坏；主进程已做最小校验，此处纵深防御）。 */
function isSeedV1(x: unknown): x is EurekaConfigSeedV1 {
  if (x === null || typeof x !== 'object') return false
  const s = x as Record<string, unknown>
  if (s.schemaVersion !== SEED_SCHEMA_VERSION) return false
  if (s.llm === null || typeof s.llm !== 'object' || Array.isArray(s.llm)) return false
  return Array.isArray((s.llm as Record<string, unknown>).providers)
}

/** 白名单重拾：从（未受信）seed.llm 只取白名单键——rogue 字段结构性剥离。 */
function pickWhitelist(llm: LlmSeedBody): LlmSeedBody {
  const { providers, defaultModel, quickModel, translateModel, topicNamingModel, quickAssistantId, settings } =
    llm as Record<(typeof LLM_WHITELIST_KEYS)[number], never>
  return { providers, defaultModel, quickModel, translateModel, topicNamingModel, quickAssistantId, settings }
}

/**
 * 导入侧：守卫 → 白名单合并进 store → onboarding 置位 + 事件派发。
 * 调用时机（登记）：须在 redux-persist rehydrate 完成后（否则 REHYDRATE 覆盖 dispatch）
 * ——由 init.ts 的 initConfigSeedImport 保证。
 * async 原因：importLlmSeed 经动态 import 取（TDZ 环切断，见文件头注释）。
 * @returns true = 已应用；false = 守卫拒绝（fail-safe，调用方无需动作）
 */
export async function applySeedToStore(store: { dispatch: Dispatch }, seed: unknown): Promise<boolean> {
  if (!isSeedV1(seed)) return false
  const { importLlmSeed } = await import('@renderer/store/llm')
  store.dispatch(importLlmSeed(pickWhitelist(seed.llm)))
  if (seed.onboardingCompleted === true) {
    localStorage.setItem(ONBOARDING_COMPLETED_KEY, 'true')
    window.dispatchEvent(new CustomEvent(SEED_IMPORTED_EVENT))
  }
  return true
}

/**
 * WP1a（2026-12-02）：验证 seed 是否已真实落到 llm store（用于「应用后回读」，
 * 供 init.ts 判定是否需要再应用一次 / 是否 flush 成功；不打印任何 key）。
 */
export function isSeedReflectedInLlm(llm: LlmState, seed: unknown): boolean {
  if (!isSeedV1(seed)) return false
  for (const seedProvider of seed.llm.providers) {
    const current = llm.providers.find((p) => p.id === seedProvider.id)
    if (!current || current.apiKey !== seedProvider.apiKey || current.enabled !== true) return false
  }
  const target = seed.llm.defaultModel
  if (target && llm.defaultModel?.id !== target.id) return false
  return true
}

// ---------------------------------------------------------------------------
// WP1a（2026-12-02）：apiServer 权威配置对账（单一真相源 = 主进程 apiServer config）
//
// 背景：首启时主进程 config 与 renderer 持久化 store 的 apiKey 可能分叉（见
// test_reports/ui_trial_20261202/DIAGNOSIS.md §1）→ AgentApiClient 全 403。
// 主进程 config（服务端鉴权所读）是唯一权威；renderer 在 redux-persist rehydrate
// 完成后拉取主进程 config，对不一致字段回写 store（不一致才 dispatch）。
// ---------------------------------------------------------------------------

export interface ApiServerAuthorityConfig {
  apiKey: string
  port: number
  enabled: boolean
}

export type ApiServerReconciledField = 'apiKey' | 'port' | 'enabled'

export interface ApiServerReconcileResult {
  changed: boolean
  applied: ApiServerReconciledField[]
}

/**
 * 将主进程权威 apiServer 配置对账进 renderer store。
 * - apiKey / enabled：不一致即回写（鉴权/启停关键字段）。
 * - port：仅在 key/enabled 同时分叉（首启分叉特征）时一并收敛；稳态下「只差端口」
 *   多为运行时顺延（E34：顺延是运行时事实、非用户配置），不得写穿持久化期望口。
 */
export function reconcileApiServerConfig(
  store: { dispatch: Dispatch; getState: () => { settings: { apiServer: ApiServerConfig } } },
  authority: ApiServerAuthorityConfig | null | undefined
): ApiServerReconcileResult {
  const applied: ApiServerReconciledField[] = []
  // 权威 key 缺失 = 主进程尚未载入可用配置；不写空 key
  if (!authority || typeof authority.apiKey !== 'string' || authority.apiKey.trim() === '') {
    return { changed: false, applied }
  }
  const current = store.getState().settings.apiServer
  const keyDiff = current.apiKey !== authority.apiKey
  const enabledDiff = current.enabled !== !!authority.enabled
  const portDiff = typeof authority.port === 'number' && current.port !== authority.port

  if (keyDiff) {
    store.dispatch(setApiServerApiKey(authority.apiKey))
    applied.push('apiKey')
  }
  if (enabledDiff) {
    store.dispatch(setApiServerEnabled(!!authority.enabled))
    applied.push('enabled')
  }
  if (portDiff && (keyDiff || enabledDiff)) {
    store.dispatch(setApiServerPort(authority.port))
    applied.push('port')
  }
  return { changed: applied.length > 0, applied }
}
