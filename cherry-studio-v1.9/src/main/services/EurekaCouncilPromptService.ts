/**
 * EurekaCouncilPromptService —— 「指挥·议会」档议会提示词主进程薄客户端。
 *
 * 桥端点（由后端叶实现，本服务按契约消费）：
 * - `GET  /api/governance/council-prompt`          公开只读 → {effective, default, override, is_default}
 * - `PUT  /api/governance/council-prompt`          body `{text}`（需 `X-Eureka-Mode-Token`）
 * - `POST /api/governance/council-prompt/reset`    （需 `X-Eureka-Mode-Token`）
 *
 * 约束：
 * - 令牌复用既有模式通道（`EurekaModeControlService.readModeToken`，每次调用重读、不落日志/不回传渲染层）；
 * - GET 公开只读不带令牌；PUT/reset 令牌缺失 → 失败关闭（不发请求）；
 * - 网络错 / 非 2xx → 抛 `EurekaCouncilPromptError`（向上抛，由渲染层 UI 显式呈现，不假绿）。
 *
 * 内部 IPC 通道为字面量常量（仿 EurekaFiles/f42 先例，不改 `packages/shared/IpcChannel.ts/.js`）。
 * 变更档：.trae/documents/20261208_模块7_指挥议会档与议会提示词.md §3.4 / 附录 B（AE-4）。
 */
import { ipcMain } from 'electron'

import { resolveBridgeBaseUrl } from '../apiServer/portSpectrum'
import { eurekaLocalFetch } from './eurekaLocalFetch'
import { readModeToken, type EurekaModeControlDeps } from './EurekaModeControlService'

/** 内部 IPC 通道（字面量常量；不改 IpcChannel）。 */
export const EUREKA_COUNCIL_PROMPT_CHANNELS = {
  get: 'eureka-council-prompt:get',
  put: 'eureka-council-prompt:put',
  reset: 'eureka-council-prompt:reset'
} as const

/** 议会提示词快照（与桥 `data` 对齐；不含令牌/敏感字段）。 */
export interface EurekaCouncilPromptSnapshot {
  effective: string
  default: string
  override: string
  is_default: boolean
}

/** 失败关闭错误（缺令牌 / 非法文本 / 非 2xx / 网络错 / 桥地址不可解析）。 */
export class EurekaCouncilPromptError extends Error {
  readonly code = 'EUREKA_COUNCIL_PROMPT_FAILED'
  constructor(message: string) {
    super(message)
    this.name = 'EurekaCouncilPromptError'
  }
}

/** 可注入依赖（单测用；生产默认走真实 fs / sidecar / fetch，与模式通道同源）。 */
export type EurekaCouncilPromptDeps = EurekaModeControlDeps

function resolveBase(deps: EurekaCouncilPromptDeps): string {
  const base = String(deps.baseUrl ?? resolveBridgeBaseUrl() ?? '').replace(/\/+$/, '')
  if (base === '') {
    throw new EurekaCouncilPromptError('[eureka] bridgeBaseURL 不可解析，无法访问议会提示词端点（失败关闭）')
  }
  return base
}

/** 读取机器令牌；缺失 → 统一转 EurekaCouncilPromptError（失败关闭，不发请求）。 */
function resolveToken(deps: EurekaCouncilPromptDeps): string {
  try {
    return readModeToken(deps)
  } catch (error) {
    throw new EurekaCouncilPromptError(
      `[eureka] 议会提示词写入需机器令牌（失败关闭）：${
        error instanceof Error ? error.message : String(error)
      }`
    )
  }
}

/** 兼容 `{success,data}` 包装与裸对象两种形态（桥 `_send_success` 一般包一层 data）。 */
function normalizeSnapshot(payload: unknown): EurekaCouncilPromptSnapshot {
  const root = payload !== null && typeof payload === 'object' ? (payload as Record<string, unknown>) : {}
  const data =
    root.data !== null && typeof root.data === 'object'
      ? (root.data as Record<string, unknown>)
      : root
  const pick = (key: string): string => (typeof data[key] === 'string' ? (data[key] as string) : '')
  return {
    effective: pick('effective'),
    default: pick('default'),
    override: pick('override'),
    is_default: data.is_default === true
  }
}

async function readSnapshot(res: Response, action: string): Promise<EurekaCouncilPromptSnapshot> {
  if (!res.ok) {
    throw new EurekaCouncilPromptError(`[eureka] ${action}失败: HTTP ${res.status}`)
  }
  const payload = (await res.json().catch(() => ({}))) as unknown
  return normalizeSnapshot(payload)
}

/** 读取议会提示词（GET 公开只读，不带令牌）。 */
export async function getCouncilPrompt(
  deps: EurekaCouncilPromptDeps = {}
): Promise<EurekaCouncilPromptSnapshot> {
  const base = resolveBase(deps)
  const fetchImpl = deps.fetchImpl ?? eurekaLocalFetch
  let res: Awaited<ReturnType<typeof fetch>>
  try {
    res = await fetchImpl(`${base}/api/governance/council-prompt`, { method: 'GET' })
  } catch (error) {
    throw new EurekaCouncilPromptError(
      `[eureka] 读取议会提示词网络错误：${error instanceof Error ? error.message : String(error)}`
    )
  }
  return readSnapshot(res, '读取议会提示词')
}

/** 保存议会提示词覆盖（PUT，需令牌）。 */
export async function putCouncilPrompt(
  text: unknown,
  deps: EurekaCouncilPromptDeps = {}
): Promise<EurekaCouncilPromptSnapshot> {
  if (typeof text !== 'string') {
    throw new EurekaCouncilPromptError('[eureka] 非法议会提示词文本（必须为字符串）')
  }
  const token = resolveToken(deps)
  const base = resolveBase(deps)
  const fetchImpl = deps.fetchImpl ?? eurekaLocalFetch
  let res: Awaited<ReturnType<typeof fetch>>
  try {
    res = await fetchImpl(`${base}/api/governance/council-prompt`, {
      method: 'PUT',
      headers: {
        'Content-Type': 'application/json',
        'X-Eureka-Mode-Token': token
      },
      body: JSON.stringify({ text })
    })
  } catch (error) {
    throw new EurekaCouncilPromptError(
      `[eureka] 保存议会提示词网络错误：${error instanceof Error ? error.message : String(error)}`
    )
  }
  return readSnapshot(res, '保存议会提示词')
}

/** 还原议会提示词（POST reset，删覆盖，需令牌）。 */
export async function resetCouncilPrompt(
  deps: EurekaCouncilPromptDeps = {}
): Promise<EurekaCouncilPromptSnapshot> {
  const token = resolveToken(deps)
  const base = resolveBase(deps)
  const fetchImpl = deps.fetchImpl ?? eurekaLocalFetch
  let res: Awaited<ReturnType<typeof fetch>>
  try {
    res = await fetchImpl(`${base}/api/governance/council-prompt/reset`, {
      method: 'POST',
      headers: {
        'X-Eureka-Mode-Token': token
      }
    })
  } catch (error) {
    throw new EurekaCouncilPromptError(
      `[eureka] 还原议会提示词网络错误：${error instanceof Error ? error.message : String(error)}`
    )
  }
  return readSnapshot(res, '还原议会提示词')
}

/** 注册内部 IPC handler（ipc.ts 仅 import + 一行调用）。 */
export function registerEurekaCouncilPromptHandlers(): void {
  ipcMain.handle(
    EUREKA_COUNCIL_PROMPT_CHANNELS.get,
    async (): Promise<EurekaCouncilPromptSnapshot> => getCouncilPrompt()
  )
  ipcMain.handle(
    EUREKA_COUNCIL_PROMPT_CHANNELS.put,
    async (_event, req?: { text?: unknown }): Promise<EurekaCouncilPromptSnapshot> =>
      putCouncilPrompt(req?.text)
  )
  ipcMain.handle(
    EUREKA_COUNCIL_PROMPT_CHANNELS.reset,
    async (): Promise<EurekaCouncilPromptSnapshot> => resetCouncilPrompt()
  )
}

/** 单例（供 ipc.ts 一行注册）。 */
export const eurekaCouncilPromptService = {
  registerIpcHandlers: registerEurekaCouncilPromptHandlers
}
