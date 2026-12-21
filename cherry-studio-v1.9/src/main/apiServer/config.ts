import { API_SERVER_DEFAULTS } from '@shared/config/constant'
import type { ApiServerConfig } from '@types'
import { app } from 'electron'
import * as fs from 'fs'
import * as path from 'path'
import { v4 as uuidv4 } from 'uuid'

import { loggerService } from '@logger'
import { reduxService } from '../services/ReduxService'
import { instanceTag, resolvePort } from './portSpectrum'

const logger = loggerService.withContext('ApiServerConfig')

// E59（F14d/SB8·L1）：API 缺省口随端口谱（env EUREKA_API_PORT > offset + base 23333）。
// 不改 packages/shared 常量（不在 H5 白名单）；仅本文件覆盖默认值。
// 变更文档：.trae/documents/20261002_模块0_端口谱集中化与可偏移E59.md
const DEFAULT_API_PORT = resolvePort('api')

/**
 * F21 K5（2026-10-06）：谱内实例（多开 offset≠0 / 自迭代）apiServer enabled 缺省值。
 * 依据：api 为端口谱 per-instance 设计内成员（port_spectrum.json shared_boundary.per_instance），
 * spawn 等待器以 api 口就位为就绪判据——谱内首启缺省启用是既有设计意图的补缺（人类裁决覆盖）。
 * 判別子 = instanceTag() !== 'dev-default'（≠「env 在场」：start_dev.py 对基线也注入
 * EUREKA_SPECTRUM_OFFSET=0，在跑基线 runtime_ports.json 实证 spectrumOffset=0/dev-default）。
 * 基线（dev-default）缺省 false 逐字节不变。
 * 变更文档：.trae/documents/20261005_模块0_谱内实例apiServer首启默认修复.md
 */
function defaultEnabled(): boolean {
  return instanceTag() !== 'dev-default'
}

/**
 * F21 K5：谱内实例「首启未配置」见证——store apiServer 逐字节等于渲染层出厂缺省
 * （enabled===false 且 port===API_SERVER_DEFAULTS.PORT，出自 settings.ts initialState /
 * migrate.ts）。用户显式配置过（改 port、或开启后再关闭）均不命中 ⇒ 持久化语义不动。
 */
function isUnconfiguredSpectrumStore(serverSettings: ApiServerConfig | undefined): boolean {
  if (instanceTag() === 'dev-default') return false
  const enabled = serverSettings?.enabled ?? false
  const port = serverSettings?.port ?? API_SERVER_DEFAULTS.PORT
  return enabled === false && port === API_SERVER_DEFAULTS.PORT
}

/**
 * 2026-09-20 dev 启动提速（F1）：主进程侧磁盘缓存——上次成功从 Redux 读到的
 * 真实配置写穿落盘；store 未就绪时 fallback 优先读它（拿到真实 port/enabled/apiKey），
 * 消灭「10s 死等超时 + 退回默认 23333」双问题。自愈机制（_loadedFromFallback）不变。
 * 变更文档：.trae/documents/20260920_模块0_dev启动Redux竞态修复.md
 */
function diskCachePath(): string {
  return path.join(app.getPath('userData'), 'api-server-config-cache.json')
}

function readDiskCache(): ApiServerConfig | null {
  try {
    const raw = fs.readFileSync(diskCachePath(), 'utf-8')
    const parsed = JSON.parse(raw)
    if (parsed && typeof parsed.port === 'number' && typeof parsed.apiKey === 'string') {
      return {
        enabled: !!parsed.enabled,
        port: parsed.port,
        host: typeof parsed.host === 'string' ? parsed.host : API_SERVER_DEFAULTS.HOST,
        apiKey: parsed.apiKey
      }
    }
  } catch {
    // 缓存缺失/损坏均属正常（首启/被清），静默退回默认值
  }
  return null
}

function writeDiskCache(cfg: ApiServerConfig): void {
  try {
    fs.writeFileSync(diskCachePath(), JSON.stringify(cfg), 'utf-8')
  } catch (error) {
    logger.warn('Failed to persist api server config cache', { error })
  }
}

export class ConfigManager {
  private _config: ApiServerConfig | null = null
  // E34（2026-09-30）：load 时记录的「配置期望口」——与运行时顺延口（syncRuntimePort
  // 写入 _config.port）分离，供 reevaluateStartupIfFallback 的漂移判定用「期望口 vs
  // store 真值」而非「顺延口 vs store 真值」（后者在多开顺延场景必误判漂移 → 假漂移
  // restart，red2 实证）。null = 尚未完成任何一次 load。
  private _configuredPort: number | null = null
  // 兜底加载标记：Redux store 未就绪时 load() 走 catch 生成临时 key，
  // 置位后由 get() 在下一次调用时重试真实加载，实现自愈（2026-08-27 时序竞态修复）
  private _loadedFromFallback = false
  // WP1a（2026-12-02）：本次 fallback 是否无磁盘缓存（= 用生成的 defaults key）。
  // 仅此情形下，store 就绪的谱内首启播种优先采纳 store 已持久化的 apiKey，
  // 避免主进程临时 key 覆盖渲染层 key 造成首启分叉。有磁盘缓存时缓存仍是主进程权威。
  private _fallbackFromDefaults = false
  // T-15C 修复（2026-08-27）：load 单飞化——_loadedFromFallback 置位期间多个并发
  // get() 各自触发 load()，fallback 路径各生成不同 uuid key，并发请求窗口内鉴权
  // key 短暂分叉。在飞期间并发调用共享同一加载 promise，完成后清除。
  private _inFlightLoad: Promise<ApiServerConfig> | null = null

  private generateApiKey(): string {
    return `cs-sk-${uuidv4()}`
  }

  async load(): Promise<ApiServerConfig> {
    if (this._inFlightLoad) return this._inFlightLoad
    this._inFlightLoad = this.loadInternal().finally(() => {
      this._inFlightLoad = null
    })
    return this._inFlightLoad
  }

  /** T-15B：当前配置是否来自 store 未就绪时的兜底加载（供启动重评估挂点判定）。 */
  wasLoadedFromFallback(): boolean {
    return this._loadedFromFallback
  }

  /**
   * 2026-09-20 F1 补：同步读取当前内存配置（不触发 load/自愈）。
   * 供重评估在自愈前快照「实际用于启动的配置」，与自愈后真实配置比对端口漂移。
   */
  peek(): ApiServerConfig | null {
    return this._config
  }

  private async loadInternal(): Promise<ApiServerConfig> {
    // 2026-09-20 F1：store 未就绪时不进 waitForStoreReady 死等 10s——
    // 直接走 fallback（磁盘缓存优先），store 就绪后由 whenReady 钩子重评估自愈。
    if (!reduxService.isStoreReady()) {
      const cached = readDiskCache()
      this._config = cached ?? {
        enabled: defaultEnabled(),
        port: DEFAULT_API_PORT,
        host: API_SERVER_DEFAULTS.HOST,
        apiKey: this.generateApiKey()
      }
      this._configuredPort = this._config.port
      this._loadedFromFallback = true
      this._fallbackFromDefaults = cached === null
      logger.info('Redux store not ready, using cached/default config', {
        source: cached ? 'disk-cache' : 'defaults',
        port: this._config.port
      })
      return this._config
    }
    try {
      const settings = await reduxService.select('state.settings')
      const serverSettings = settings?.apiServer
      // F21 K5：谱内实例首启播种——store 恰为渲染层出厂缺省（未配置见证）时，
      // 以谱缺省播种并回写 store 收敛（渲染层 apiClient / disk-cache / 下次启动全链一致）。
      // apiKey 沿用运行中 fallback 值，避免 reevaluateStartupIfFallback 运行分支判
      // apiKey 漂移触发无谓 restart；port 取谱期望口 DEFAULT_API_PORT（顺延口不写穿，
      // E34 语义）。基线 dev-default 在 isUnconfiguredSpectrumStore 内短路，零行为变化。
      if (isUnconfiguredSpectrumStore(serverSettings)) {
        // WP1a：单一路径决定权威 key，消除首启「主进程临时 key vs 渲染层持久化 key」分叉。
        // - fallback 无磁盘缓存（true first boot）：store 已持久化的 key 是用户可见侧真值，
        //   采纳它（主进程此前生成的临时 key 从未落盘，无权威性）；
        // - 否则（有磁盘缓存）：缓存是主进程权威，保持原行为。
        const persistedKey = serverSettings?.apiKey?.trim() ? serverSettings.apiKey : ''
        const seededApiKey =
          this._fallbackFromDefaults && persistedKey
            ? persistedKey
            : (this._config?.apiKey ?? (persistedKey || this.generateApiKey()))
        this._config = {
          enabled: true,
          port: DEFAULT_API_PORT,
          host: serverSettings?.host ?? API_SERVER_DEFAULTS.HOST,
          apiKey: seededApiKey
        }
        this._configuredPort = this._config.port
        this._loadedFromFallback = false
        this._fallbackFromDefaults = false
        await reduxService.dispatch({ type: 'settings/setApiServerApiKey', payload: seededApiKey })
        await reduxService.dispatch({ type: 'settings/setApiServerPort', payload: this._config.port })
        await reduxService.dispatch({ type: 'settings/setApiServerEnabled', payload: true })
        writeDiskCache(this._config)
        logger.info('Spectrum instance first boot: seeded apiServer defaults (enabled=true, spectrum port)', {
          port: this._config.port
        })
        return this._config
      }
      let apiKey = serverSettings?.apiKey
      if (!apiKey || apiKey.trim() === '') {
        apiKey = this.generateApiKey()
        await reduxService.dispatch({
          type: 'settings/setApiServerApiKey',
          payload: apiKey
        })
      }
      this._config = {
        enabled: serverSettings?.enabled ?? defaultEnabled(),
        port: serverSettings?.port ?? DEFAULT_API_PORT,
        host: serverSettings?.host ?? API_SERVER_DEFAULTS.HOST,
        apiKey: apiKey
      }
      this._configuredPort = this._config.port
      this._loadedFromFallback = false
      this._fallbackFromDefaults = false
      writeDiskCache(this._config)
      return this._config
    } catch (error: any) {
      logger.warn('Failed to load config from Redux, using defaults', { error })
      const cached = readDiskCache()
      this._config = cached ?? {
        enabled: defaultEnabled(),
        port: DEFAULT_API_PORT,
        host: API_SERVER_DEFAULTS.HOST,
        apiKey: this.generateApiKey()
      }
      this._configuredPort = this._config.port
      this._loadedFromFallback = true
      this._fallbackFromDefaults = cached === null
      return this._config
    }
  }

  async get(): Promise<ApiServerConfig> {
    if (!this._config || this._loadedFromFallback) {
      await this.load()
    }
    if (!this._config) {
      throw new Error('Failed to load API server configuration')
    }
    return this._config
  }

  async reload(): Promise<ApiServerConfig> {
    return await this.load()
  }

  /**
   * E34（2026-09-30）：同步「本实例运行时实际端口」——仅更新内存 `_config.port`，
   * 使 ApiServer_GetStatus/GetConfig 立即如实反映运行时端口；**不 dispatch、不写
   * disk-cache**。端口顺延是本实例的运行时事实而非新的用户配置：多开下第二实例
   * 顺延（如 23333→23334）若经 setPort 写穿 store/disk-cache，会造成跨实例/跨代
   * 配置漂移（red2 实证：preset {enabled:true,port:23333} → 写穿 {enabled:false,
   * port:23334}）。持久化期望端口仍由用户显式改配置（setPort）路径独占。
   */
  syncRuntimePort(port: number): void {
    if (this._config) {
      this._config.port = port
    }
  }

  /**
   * E34：最近一次 load 得到的「配置期望口」（与运行时顺延口分离）。
   * reevaluateStartupIfFallback 的端口漂移判定用它比对 store 真值——用户真改了
   * 配置才会触发 restart；多开顺延（期望口不变）不触发假漂移 restart。
   */
  getConfiguredPort(): number | null {
    return this._configuredPort
  }

  /**
   * Persist the actual port the API server is listening on.
   * Called when port auto-fallback kicks in (EADDRINUSE), so the renderer's
   * `apiServerConfig.port` stays in sync with the real bound port.
   */
  async setPort(port: number): Promise<void> {
    if (!this._config) {
      await this.load()
    }
    if (!this._config) {
      throw new Error('API server config not loaded')
    }
    this._config.port = port
    await reduxService.dispatch({
      type: 'settings/setApiServerPort',
      payload: port
    })
  }
}

export const config = new ConfigManager()
