import { IpcChannel } from '@shared/IpcChannel'
import type {
  ApiServerConfig,
  GetApiServerStatusResult,
  RestartApiServerStatusResult,
  StartApiServerStatusResult,
  StopApiServerStatusResult
} from '@types'
import { ipcMain } from 'electron'

import { apiServer } from '../apiServer'
import { config } from '../apiServer/config'
import { resolveBridgeBaseUrl } from '../apiServer/portSpectrum'
import { registerEurekaModeControlHandler } from './EurekaModeControlService'
import { loggerService } from '@logger'
const logger = loggerService.withContext('ApiServerService')

export class ApiServerService {
  constructor() {
    // Use the new clean implementation
  }

  async start(): Promise<void> {
    try {
      await apiServer.start()
      logger.info('API Server started successfully')
    } catch (error: any) {
      logger.error('Failed to start API Server:', error)
      throw error
    }
  }

  async stop(): Promise<void> {
    try {
      await apiServer.stop()
      logger.info('API Server stopped successfully')
    } catch (error: any) {
      logger.error('Failed to stop API Server:', error)
      throw error
    }
  }

  async restart(): Promise<void> {
    try {
      await apiServer.restart()
      logger.info('API Server restarted successfully')
    } catch (error: any) {
      logger.error('Failed to restart API Server:', error)
      throw error
    }
  }

  isRunning(): boolean {
    return apiServer.isRunning()
  }

  /**
   * E34（2026-09-30）：本实例 API server 实际监听端口（转发 server.address() 真实绑定值）。
   * 供黑盒 N5 apiPort 等观测面取「真实端口」——经本服务面转发而非直连 apiServer 单例，
   * 保持消费方（如 blackbox 测试）对装配链的替身化边界（server→app 是 fastify 重链）。
   */
  getActualPort(): number | null {
    return apiServer.getActualPort()
  }

  /**
   * T-15B 修复（2026-08-27）：store 迟就绪场景下的启动重评估。
   * 启动链（index.ts）在 store 未就绪时经 config.get() 拿到 fallback
   * enabled=false → 不启动；store 就绪后 config 自愈出 enabled=true，
   * 但启动链只跑一次、无人重新评估 → 用户开了 API server 却永不启动。
   * 本方法挂在 ReduxService.whenReady() 信号上：仅当 config 仍处于 fallback 态
   * 且服务未运行时重评估一次，自愈出 enabled=true 则补启动。
   * 返回是否触发了补启动。
   */
  async reevaluateStartupIfFallback(): Promise<boolean> {
    if (!config.wasLoadedFromFallback()) return false
    // 2026-09-20 F1 补：先快照「实际用于启动的 fallback 配置」，再自愈——
    // 覆盖「已按 fallback 配置启动（端口/host 可能漂移）」场景，不再被 isRunning 短路。
    const startedConfig = config.peek()
    const running = this.isRunning()
    // fallback 置位时 get() 自愈重载真实配置（2026-08-27 自愈机制）
    const fresh = await config.get()
    if (running) {
      // E34（2026-09-30）：端口漂移判定用「load 配置期望口」而非 startedConfig.port——
      // 顺延后 syncRuntimePort 会把 _config.port 更新为实际口（内存），若用 peek 值比对
      // store 真值，多开顺延场景（期望 23333、实际 23334、store 23333）必误判漂移 →
      // 假漂移 restart（red2 实证：顺延成功 2.5s 后被无谓 stop/start）。期望口比对
      // 只在用户真实改配置时触发 restart，顺延态不触发。
      const configuredPort = config.getConfiguredPort() ?? startedConfig?.port
      if (
        startedConfig &&
        (configuredPort !== fresh.port || startedConfig.host !== fresh.host || startedConfig.apiKey !== fresh.apiKey)
      ) {
        logger.info('API server running on fallback config, restarting with healed config', {
          from: { port: configuredPort, host: startedConfig.host },
          to: { port: fresh.port, host: fresh.host }
        })
        await this.restart()
        return true
      }
      return false
    }
    if (!fresh.enabled) return false
    logger.info('Redux store ready with API server enabled (initial config was fallback), starting now')
    await this.start()
    return true
  }

  async getCurrentConfig(): Promise<ApiServerConfig> {
    return config.get()
  }

  registerIpcHandlers(): void {
    // F3-A（f26）：UI 唯一模式通道——渲染层 → 主进程读机器令牌 → POST 桥（失败关闭）
    registerEurekaModeControlHandler()

    // API Server
    ipcMain.handle(IpcChannel.ApiServer_Start, async (): Promise<StartApiServerStatusResult> => {
      try {
        await this.start()
        return { success: true }
      } catch (error: any) {
        return { success: false, error: error instanceof Error ? error.message : 'Unknown error' }
      }
    })

    ipcMain.handle(IpcChannel.ApiServer_Stop, async (): Promise<StopApiServerStatusResult> => {
      try {
        await this.stop()
        return { success: true }
      } catch (error: any) {
        return { success: false, error: error instanceof Error ? error.message : 'Unknown error' }
      }
    })

    ipcMain.handle(IpcChannel.ApiServer_Restart, async (): Promise<RestartApiServerStatusResult> => {
      try {
        await this.restart()
        return { success: true }
      } catch (error: any) {
        return { success: false, error: error instanceof Error ? error.message : 'Unknown error' }
      }
    })

    ipcMain.handle(IpcChannel.ApiServer_GetStatus, async (): Promise<GetApiServerStatusResult> => {
      // F14d/SB8·F-1（D3）：回填桥实际 base URL（供渲染层 U6 hook 寻址，替代渲染层硬编码 8770）。
      const bridgeBaseURL = this.resolveBridgeBaseURLOrNull()
      try {
        const config = await this.getCurrentConfig()
        return {
          running: this.isRunning(),
          config,
          bridgeBaseURL
        }
      } catch (error: any) {
        return {
          running: this.isRunning(),
          config: null,
          bridgeBaseURL
        }
      }
    })

    ipcMain.handle(IpcChannel.ApiServer_GetConfig, async () => {
      try {
        return this.getCurrentConfig()
      } catch (error: any) {
        return null
      }
    })
  }

  /**
   * F14d/SB8·F-1（D3）：桥实际 base URL（供渲染层寻址）。运行时解析（env → sidecar 实际口 →
   * 谱期望口（仅单实例基线，WARN））；不可解析（非基线且 sidecar 缺席）→ **null**（渲染层失败关闭）。
   * 不让异常穿透 IPC handler（typed error 归零为 null，语义 = 当前不可解析）。
   */
  private resolveBridgeBaseURLOrNull(): string | null {
    try {
      return resolveBridgeBaseUrl()
    } catch (error: any) {
      logger.warn('bridge base URL 不可解析（渲染层将失败关闭）', {
        error: error instanceof Error ? error.message : String(error)
      })
      return null
    }
  }
}

// Export singleton instance
export const apiServerService = new ApiServerService()
