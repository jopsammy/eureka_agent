/**
 * eurekaGovernancePromptIpc（2026-12-14 · WP-D · 主进程 IPC 注册）
 *
 * 通道为字面量（`EUREKA_GOVERNANCE_PROMPT_CHANNELS`），不改 IpcChannel 权威面。
 * handler 统一返回 `{success:true,data}` / `{success:false,error}` 信封（与既有主进程 IPC 风格一致）。
 * 在 `src/main/index.ts` 于既有 eureka IPC 注册之后调用一次。
 */
import { ipcMain } from 'electron'

import {
  EUREKA_GOVERNANCE_PROMPT_CHANNELS,
  eurekaGovernancePromptService,
  type EurekaGovernancePromptDefault,
  type EurekaGovernancePromptEntry,
  type EurekaGovernancePromptResetResult,
  type EurekaGovernancePromptResetTarget,
  type EurekaGovernancePromptService,
  type EurekaGovernancePromptSnapshot
} from './EurekaGovernancePromptService'
import type { EurekaProjectIpcEnvelope } from './EurekaProjectInitService'

const errorMessage = (error: unknown): string =>
  error instanceof Error && error.message ? error.message : String(error)

const ok = <T>(data: T): EurekaProjectIpcEnvelope<T> => ({ success: true, data })
const fail = (error: unknown): EurekaProjectIpcEnvelope<never> => ({
  success: false,
  error: { message: errorMessage(error) }
})

export function registerEurekaGovernancePromptIpc(
  service: EurekaGovernancePromptService = eurekaGovernancePromptService
): void {
  ipcMain.handle(
    EUREKA_GOVERNANCE_PROMPT_CHANNELS.resolveDefault,
    async (_event, family: unknown): Promise<EurekaProjectIpcEnvelope<EurekaGovernancePromptDefault>> => {
      try {
        return ok(service.resolveDefault(family))
      } catch (error) {
        return fail(error)
      }
    }
  )

  ipcMain.handle(
    EUREKA_GOVERNANCE_PROMPT_CHANNELS.read,
    async (_event, root: unknown): Promise<EurekaProjectIpcEnvelope<EurekaGovernancePromptSnapshot>> => {
      try {
        if (typeof root !== 'string') throw new Error('eureka-governance-prompt: root must be a string')
        return ok(service.read(root))
      } catch (error) {
        return fail(error)
      }
    }
  )

  ipcMain.handle(
    EUREKA_GOVERNANCE_PROMPT_CHANNELS.write,
    async (
      _event,
      root: unknown,
      family: unknown,
      content: unknown
    ): Promise<EurekaProjectIpcEnvelope<EurekaGovernancePromptEntry>> => {
      try {
        if (typeof root !== 'string') throw new Error('eureka-governance-prompt: root must be a string')
        const result = service.write(root, family, content)
        return ok(result.entry)
      } catch (error) {
        return fail(error)
      }
    }
  )

  ipcMain.handle(
    EUREKA_GOVERNANCE_PROMPT_CHANNELS.reset,
    async (
      _event,
      root: unknown,
      target: unknown
    ): Promise<EurekaProjectIpcEnvelope<EurekaGovernancePromptResetResult>> => {
      try {
        if (typeof root !== 'string') throw new Error('eureka-governance-prompt: root must be a string')
        const resetTarget = (target === undefined ? 'all' : target) as EurekaGovernancePromptResetTarget
        return ok(service.reset(root, resetTarget))
      } catch (error) {
        return fail(error)
      }
    }
  )
}
