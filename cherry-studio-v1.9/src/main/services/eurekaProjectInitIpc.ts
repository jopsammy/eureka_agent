/**
 * eurekaProjectInitIpc（f29 追加波 W6-B · 主进程 IPC 注册）
 *
 * 通道为字面量（`EUREKA_PROJECT_CHANNELS`），不改 IpcChannel.ts/.js 权威面。
 * handler 统一返回 `{success:true,data}` / `{success:false,error}` 信封（与既有主进程 IPC 风格一致）。
 * 在 `src/main/index.ts` 于 registerIpc 之后调用一次。
 */
import { ipcMain } from 'electron'

import {
  EUREKA_PROJECT_CHANNELS,
  eurekaProjectInitService,
  type EurekaProjectDecision,
  type EurekaProjectInitOptions,
  type EurekaProjectInitResult,
  type EurekaProjectInitService,
  type EurekaProjectIpcEnvelope,
  type EurekaProjectProbeResult
} from './EurekaProjectInitService'

const errorMessage = (error: unknown): string =>
  error instanceof Error && error.message ? error.message : String(error)

const requireRoot = (root: unknown): string => {
  if (typeof root !== 'string') throw new Error('eureka-project: root must be a string')
  return root
}

const ok = <T>(data: T): EurekaProjectIpcEnvelope<T> => ({ success: true, data })
const fail = (error: unknown): EurekaProjectIpcEnvelope<never> => ({
  success: false,
  error: { message: errorMessage(error) }
})

export function registerEurekaProjectInitIpc(
  service: EurekaProjectInitService = eurekaProjectInitService
): void {
  ipcMain.handle(
    EUREKA_PROJECT_CHANNELS.probe,
    async (_event, root: unknown): Promise<EurekaProjectIpcEnvelope<EurekaProjectProbeResult>> => {
      try {
        return ok(await service.probe(requireRoot(root)))
      } catch (error) {
        return fail(error)
      }
    }
  )

  ipcMain.handle(
    EUREKA_PROJECT_CHANNELS.init,
    async (
      event,
      root: unknown,
      options?: EurekaProjectInitOptions
    ): Promise<EurekaProjectIpcEnvelope<EurekaProjectInitResult>> => {
      try {
        const input = options && typeof options === 'object' ? options : {}
        const sender = event?.sender
        const forwarded: EurekaProjectInitOptions = {
          force: input.force === true,
          onProgress: (progressEvent) => {
            try {
              if (sender && !sender.isDestroyed()) {
                sender.send(EUREKA_PROJECT_CHANNELS.initProgress, progressEvent)
              }
            } catch {
              // 发送失败不影响 init 本身
            }
          }
        }
        return ok(await service.init(requireRoot(root), forwarded))
      } catch (error) {
        return fail(error)
      }
    }
  )

  ipcMain.handle(
    EUREKA_PROJECT_CHANNELS.getDecision,
    async (
      _event,
      root: unknown
    ): Promise<EurekaProjectIpcEnvelope<EurekaProjectDecision | null>> => {
      try {
        return ok(service.getDecision(requireRoot(root)))
      } catch (error) {
        return fail(error)
      }
    }
  )

  ipcMain.handle(
    EUREKA_PROJECT_CHANNELS.setDecision,
    async (
      _event,
      root: unknown,
      value: unknown
    ): Promise<EurekaProjectIpcEnvelope<null>> => {
      try {
        service.setDecision(requireRoot(root), value as EurekaProjectDecision)
        return ok(null)
      } catch (error) {
        return fail(error)
      }
    }
  )

  ipcMain.handle(
    EUREKA_PROJECT_CHANNELS.clearDecision,
    async (_event, root: unknown): Promise<EurekaProjectIpcEnvelope<null>> => {
      try {
        service.clearDecision(requireRoot(root))
        return ok(null)
      } catch (error) {
        return fail(error)
      }
    }
  )

  ipcMain.handle(
    EUREKA_PROJECT_CHANNELS.defaultRoot,
    async (): Promise<EurekaProjectIpcEnvelope<string>> => {
      try {
        return ok(service.defaultRoot())
      } catch (error) {
        return fail(error)
      }
    }
  )
}
