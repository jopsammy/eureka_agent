import KeyvStorage from '@kangfenmao/keyv-storage'
import { loggerService } from '@logger'

import { setAuthoritativeApiServerApiKey } from './hooks/agents/useAgentClient'
import { startAutoSync } from './services/BackupService'
import { applySeedToStore, isSeedReflectedInLlm, reconcileApiServerConfig } from './services/ConfigSeedService'
import { startNutstoreAutoSync } from './services/NutstoreService'
import storeSyncService from './services/StoreSyncService'
import { webTraceService } from './services/WebTraceService'
import store, { persistor } from './store'

loggerService.initWindowSource('mainWindow')

function initKeyv() {
  window.keyv = new KeyvStorage()
  void window.keyv.init()
}

function initAutoSync() {
  setTimeout(() => {
    const { webdavAutoSync, localBackupAutoSync, s3 } = store.getState().settings
    const { nutstoreAutoSync } = store.getState().nutstore
    if (webdavAutoSync || (s3 && s3.autoSync) || localBackupAutoSync) {
      startAutoSync()
    }
    if (nutstoreAutoSync) {
      void startNutstoreAutoSync()
    }
  }, 8000)
}

function initStoreSync() {
  storeSyncService.subscribe()
}

function initWebTrace() {
  webTraceService.init()
}

/** 等待 redux-persist rehydrate 完成（已 bootstrapped 即时返回）。 */
function waitForPersistBootstrapped(): Promise<void> {
  return new Promise((resolve) => {
    if (persistor.getState().bootstrapped) return resolve()
    const unsubscribe = persistor.subscribe(() => {
      if (persistor.getState().bootstrapped) {
        unsubscribe()
        resolve()
      }
    })
  })
}

/** seed 观测元信息（仅计数/布尔——绝不打印 key 明文）。 */
function describeSeedForLog(seed: unknown): {
  provider_count: number
  default_model_present: boolean
  credential_present: boolean
} {
  const seedLlm = (seed as { llm?: { providers?: unknown[]; defaultModel?: { id?: unknown } } } | null)?.llm
  const providers = Array.isArray(seedLlm?.providers) ? (seedLlm!.providers as Array<Record<string, unknown>>) : []
  return {
    provider_count: providers.length,
    default_model_present: typeof seedLlm?.defaultModel?.id === 'string' && seedLlm!.defaultModel!.id !== '',
    credential_present: providers.length > 0 && providers.every((p) => typeof p?.apiKey === 'string' && p.apiKey !== '')
  }
}

/**
 * F21 R4-B（2026-10-06）：多开配置 seed 一次性导入（新实例首启；无 seed = no-op）。
 *
 * 时序设计（登记，变更档 §二）：
 * - 读 seed（IPC 一次性——主进程读后即删）与 redux-persist rehydrate **并行**发起；
 * - 应用须 await rehydrate 完成（persistor.getState().bootstrapped——否则 REHYDRATE 覆盖
 *   dispatch）；PersistGate（App.tsx）保证 Router 首帧不早于 rehydrate；
 * - onboarding 门（useOnboardingState useState 先于 IPC 回包）经 SEED_IMPORTED_EVENT 闭合。
 * - fail-safe：IPC 缺席/失败/守卫拒绝 = 回落全新引导（seed 已被主进程即删，无残留）。
 *
 * WP1a（2026-12-02）：seed 曾「已消费但未落 store」——补两处加固：
 * ① 应用后回读（isSeedReflectedInLlm），未生效则幂等再应用一次（防 REHYDRATE 后到覆盖）；
 * ② 应用成功后立即 persistor.flush()，缩小「reload 早于 persist flush 导致 seed 丢失」窗口。
 */
function initConfigSeedImport() {
  void (async () => {
    try {
      const res = await window.api?.eurekaInstance?.readSeed?.()
      if (!res?.success || !res.data || res.data.seed === null) return
      const seed: unknown = res.data.seed
      await waitForPersistBootstrapped()

      if (!(await applySeedToStore(store, seed))) return

      // 回读校验：若应用后被 REHYDRATE 覆盖，再应用一次（importLlmSeed 按 id 合并且幂等）
      await new Promise((resolve) => setTimeout(resolve, 0))
      if (!isSeedReflectedInLlm(store.getState().llm, seed)) {
        await applySeedToStore(store, seed)
      }

      // 立即落盘：seed 由主进程一次性读取，若不持久化，任何早于 flush 的 reload 都会丢失
      try {
        await persistor.flush()
      } catch {
        // flush 失败不致命：store 内存已生效，下一轮写盘仍会带上
      }

      if (isSeedReflectedInLlm(store.getState().llm, seed)) {
        loggerService.info('配置 seed 已导入并持久化', describeSeedForLog(seed))
      } else {
        loggerService.warn('配置 seed 已应用但 store 回读未生效（需排查 rehydrate 竞态）', describeSeedForLog(seed))
      }
    } catch (error) {
      loggerService.error('配置 seed 导入失败（fail-safe：全新引导）', error as Error)
    }
  })()
}

/**
 * WP1a（2026-12-02）：apiServer 权威配置对账。
 *
 * 单一真相源 = 主进程 apiServer config（服务端鉴权读它）。redux-persist rehydrate 完成后，
 * 拉取主进程当前配置，对不一致字段回写 store（不一致才 dispatch）。修正首启
 * 「renderer store key ≠ 主进程 config key → AgentApiClient 全 403」分叉。
 */
function initApiServerConfigReconcile() {
  void (async () => {
    try {
      await waitForPersistBootstrapped()
      const status = await window.api?.apiServer?.getStatus?.()
      const cfg = status?.config
      if (!cfg) return
      // 先写模块级权威缓存（useAgentClient 立即消费），再对账回写 store
      setAuthoritativeApiServerApiKey(cfg.apiKey)
      const result = reconcileApiServerConfig(store, { apiKey: cfg.apiKey, port: cfg.port, enabled: cfg.enabled })
      if (result.changed) {
        loggerService.info('apiServer 配置已与主进程权威对账回写', { fields: result.applied })
        try {
          await persistor.flush()
        } catch {
          // flush 失败不致命：store 内存已生效
        }
      }
    } catch (error) {
      loggerService.warn('apiServer 权威配置对账失败（保留 store 现值）', error as Error)
    }
  })()
}

/**
 * f43 P0b（2026-12-03）：非首屏必需的后台服务延后到首屏 ready / 空闲再启动。
 * 这些模块已在文件顶部静态 import（模块求值成本已付），此处仅延后「启动副作用」，
 * 避免与首屏渲染争 CPU。`EUREKA_LAZY_RUNTIME=0` 回退为即时启动。
 */
function runAfterFirstScreenOrIdle(fn: () => void): void {
  const env =
    (window as unknown as { electron?: { process?: { env?: Record<string, string> } } }).electron?.process?.env || {}
  // 默认只在 chatbox 目标延后；显式 EUREKA_LAZY_RUNTIME=1 可全局启用；=0 回退。full 默认行为不变。
  const lazy = env.EUREKA_LAZY_RUNTIME !== '0' && (env.EUREKA_TARGET === 'chatbox' || env.EUREKA_LAZY_RUNTIME === '1')
  if (!lazy) {
    fn()
    return
  }
  const win = window as unknown as {
    __EUREKA_FIRST_SCREEN__?: { ready?: boolean }
    requestIdleCallback?: (cb: () => void, opts?: { timeout?: number }) => number
  }
  const start = () => {
    if (typeof win.requestIdleCallback === 'function') {
      win.requestIdleCallback(() => fn(), { timeout: 8000 })
    } else {
      setTimeout(fn, 1500)
    }
  }
  if (win.__EUREKA_FIRST_SCREEN__?.ready) {
    start()
    return
  }
  const poll = setInterval(() => {
    if (win.__EUREKA_FIRST_SCREEN__?.ready) {
      clearInterval(poll)
      start()
    }
  }, 250)
  // 兜底：首屏探针异常时 12s 后仍启动，避免功能永久不接线
  setTimeout(() => {
    clearInterval(poll)
    start()
  }, 12000)
}

initKeyv()
initAutoSync()
initConfigSeedImport()
initApiServerConfigReconcile()
runAfterFirstScreenOrIdle(initStoreSync)
runAfterFirstScreenOrIdle(initWebTrace)
