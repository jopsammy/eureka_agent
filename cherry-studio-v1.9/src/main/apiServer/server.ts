import { createServer } from 'node:http'

import { loggerService } from '@logger'
import { IpcChannel } from '@shared/IpcChannel'

import { windowService } from '../services/WindowService'
import { app } from './app'
import { config } from './config'
import { writeRuntimePorts } from './portSpectrum'

const logger = loggerService.withContext('ApiServer')

const GLOBAL_REQUEST_TIMEOUT_MS = 5 * 60_000
const GLOBAL_HEADERS_TIMEOUT_MS = GLOBAL_REQUEST_TIMEOUT_MS + 5_000
const GLOBAL_KEEPALIVE_TIMEOUT_MS = 60_000

export class ApiServer {
  private server: ReturnType<typeof createServer> | null = null

  /**
   * Maximum number of ports to try when the configured port is already in use.
   * Starting from the configured port, the server will fall back to port + 1,
   * port + 2, ... until a free port is found (or this limit is reached).
   */
  private static readonly PORT_FALLBACK_LIMIT = 20

  async start(): Promise<void> {
    if (this.server && this.server.listening) {
      logger.warn('Server already running')
      return
    }

    // Clean up any failed server instance
    if (this.server && !this.server.listening) {
      logger.warn('Cleaning up failed server instance')
      this.server = null
    }

    // Load config
    const { port: configuredPort, host } = await config.load()

    // Try the configured port first; on EADDRINUSE fall back to port + N
    for (let attempt = 0; attempt <= ApiServer.PORT_FALLBACK_LIMIT; attempt++) {
      const candidatePort = configuredPort + attempt
      try {
        await this.listenOn(candidatePort, host)
        // If the actual port differs from the configured one, sync the runtime port
        // so ApiServer_GetStatus/GetConfig reflect the real bound port immediately.
        // E34（2026-09-30）：顺延不再 config.setPort 写穿 store/disk-cache——顺延是本实例
        // 运行时事实而非新配置；写穿会造成多开跨实例/跨代配置漂移（red2 实证），且
        // store 未就绪时 dispatch 10s 超时会炸掉已绑定的顺延 listener（T-15A 路径）。
        // 用户显式改端口的持久化路径仍归 setPort 独占。
        if (candidatePort !== configuredPort) {
          logger.warn('API server started on fallback port (configured port in use)', {
            configuredPort,
            actualPort: candidatePort
          })
          config.syncRuntimePort(candidatePort)
        }
        return
      } catch (error: any) {
        const isEaddrinuse = error?.code === 'EADDRINUSE'
        if (!isEaddrinuse || attempt === ApiServer.PORT_FALLBACK_LIMIT) {
          // T-15A 修复（2026-08-27）：listen 成功后的 post-listen 步骤（如 setPort
          // 持久化在 store 未就绪时抛错）失败时，this.server 已是正在监听的实例——
          // 直接置 null 丢弃引用会留下孤儿监听（端口仍被占用且无人可 stop）。
          // 先关闭已监听 server 再向上抛错，保证失败路径无监听残留。
          if (this.server?.listening) {
            logger.error('Post-listen step failed; closing listener before failing start', {
              port: candidatePort,
              error: error instanceof Error ? error.message : String(error)
            })
            await this.stop()
          }
          // Non-port-conflict error, or exhausted all fallback ports: fail cleanly
          this.server = null
          throw error
        }
        logger.warn('Port in use, trying next port', {
          port: candidatePort,
          attempt: attempt + 1,
          limit: ApiServer.PORT_FALLBACK_LIMIT
        })
      }
    }
  }

  private listenOn(port: number, host: string): Promise<void> {
    return new Promise((resolve, reject) => {
      const server = createServer(app)
      this.applyServerTimeouts(server)

      const onError = (error: NodeJS.ErrnoException) => {
        server.removeListener('listening', onListening)
        // Release the failed server instance so the next candidate port can bind
        try {
          server.close()
        } catch {
          // close() on a non-listening server may throw; ignore
        }
        reject(error)
      }
      const onListening = () => {
        server.removeListener('error', onError)
        this.server = server
        logger.info('API server started', { host, port })

        // E59（F14d/SB8·L1）：把本实例 API 实际监听口落盘 runtime_ports.json
        //（探针发现落点；与 index.ts 的 CDP 落盘合并——merge 写不互相覆盖）。
        try {
          writeRuntimePorts({ ports: { api: port } })
        } catch (error) {
          logger.warn('Failed to write runtime_ports.json', {
            error: error instanceof Error ? error.message : String(error)
          })
        }

        // Notify renderer that API server is ready
        const mainWindow = windowService.getMainWindow()
        if (mainWindow && !mainWindow.isDestroyed()) {
          mainWindow.webContents.send(IpcChannel.ApiServer_Ready)
        }
        resolve()
      }

      server.once('error', onError)
      server.once('listening', onListening)
      server.listen(port, host)
    })
  }

  private applyServerTimeouts(server: ReturnType<typeof createServer>): void {
    server.requestTimeout = GLOBAL_REQUEST_TIMEOUT_MS
    server.headersTimeout = Math.max(GLOBAL_HEADERS_TIMEOUT_MS, server.requestTimeout + 1_000)
    server.keepAliveTimeout = GLOBAL_KEEPALIVE_TIMEOUT_MS
    server.setTimeout(0)
  }

  async stop(): Promise<void> {
    if (!this.server) return

    return new Promise((resolve) => {
      this.server!.close(() => {
        logger.info('API server stopped')
        this.server = null
        resolve()
      })
    })
  }

  async restart(): Promise<void> {
    await this.stop()
    await config.reload()
    await this.start()
  }

  isRunning(): boolean {
    const hasServer = this.server !== null
    const isListening = this.server?.listening || false
    const result = hasServer && isListening

    logger.debug('isRunning check', { hasServer, isListening, result })

    return result
  }

  /**
   * E34（2026-09-30）：本实例 API server 实际监听端口（`server.address()` 真实绑定值）。
   * 黑盒 N5 的 apiPort 用它而非配置值——导出包必须如实反映本实例真实端口（含顺延态），
   * 与端口 owner（pid）对账时两者必须一致。未监听 = null（不伪造，与 1.4.0 语义一致）。
   */
  getActualPort(): number | null {
    const addr = this.server?.address()
    if (this.server?.listening && addr && typeof addr === 'object' && typeof addr.port === 'number') {
      return addr.port
    }
    return null
  }
}

export const apiServer = new ApiServer()
