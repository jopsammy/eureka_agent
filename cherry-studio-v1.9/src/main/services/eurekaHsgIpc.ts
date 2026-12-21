/**
 * eurekaHsg:info · 主进程只读 IPC（2026-12-14）
 *
 * 把本实例的 HSG baseUrl/port 暴露给 renderer（多实例 offset 下避免硬编码 8779）。
 * 通道为字面量（`EUREKA_HSG_INFO_CHANNEL`），不改 IpcChannel 权威面。
 * 在 src/main/index.ts 的 registerEurekaProjectInitIpc() 之后注册一次。
 */
import { ipcMain } from 'electron'

import {
  EUREKA_HSG_INFO_CHANNEL,
  resolveHsgInfo,
  type HsgInfo
} from './EurekaAuxServices'

export { EUREKA_HSG_INFO_CHANNEL }

export function registerEurekaHsgIpc(
  envFn: () => Record<string, string | undefined> = () => process.env
): void {
  ipcMain.handle(EUREKA_HSG_INFO_CHANNEL, async (): Promise<HsgInfo> => resolveHsgInfo(envFn()))
}
