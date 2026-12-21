/**
 * EurekaModeControlService —— F3-A（f26）UI 唯一模式通道主进程侧。
 *
 * 职责（委派契约 §2/§3）：
 * - 渲染层（`config/agent.ts` 的 `applyTierViaBridge`）经 IPC `eureka:apply-tier` 调用；
 * - 主进程**每次调用重读**机器令牌（桥重启换令牌可拾取），令牌**不落日志、不回传渲染层**；
 * - 令牌路径优先级：显式 deps.tokenPath > env `EUREKA_MODE_TOKEN_PATH` > sidecar
 *   `modeControlTokenPath`（`readBridgeSidecar`）> 工程根推导
 *   `<root>/modules/模块0_核适配层/data/logs/bridge_mode_token`；
 * - `resolveBridgeBaseUrl()` 解析桥地址 → `POST ${base}/api/governance/mode`，body `{mode: tier}`，
 *   header `X-Eureka-Mode-Token`；非 2xx / 网络错向上抛，由渲染层 `onCommit` 回滚前档。
 *
 * 无令牌 / 令牌缺失 → 失败关闭（抛错，不发请求）。
 */

import fs from 'node:fs'
import path from 'node:path'

import { IpcChannel } from '@shared/IpcChannel'
import { BrowserWindow, ipcMain } from 'electron'

import { getProjectRoot, readBridgeSidecar, resolveBridgeBaseUrl } from '../apiServer/portSpectrum'
import { eurekaLocalFetch } from './eurekaLocalFetch'
import { setMadokaEnabledOverride } from './madokaActivity'

/** 跨窗口档位同步通道（main → renderer；内部 IPC，preload 侧同字面量，不改 IpcChannel）。 */
export const EUREKA_TIER_CHANGED_CHANNEL = 'eureka:tier-changed'

/** 跨窗口档位变更事件载荷（不含任何令牌/密钥；isSource 由主进程按目标窗口逐个标注）。 */
export interface EurekaTierChangedPayload {
  tier: EurekaTierId
  mode?: string
  display?: string
  /** 档位挂在共享桥进程级（普通多开共享同一档位）。 */
  shared: true
  sourceWebContentsId: number | null
  sourceWindowId: number | null
  /** 接收窗口是否即发起窗口（发起窗口不重复提示/不重复同步）。 */
  isSource: boolean
  at: number
}

/** 四档 id（与渲染层 `EUREKA_TIERS` 同值；主进程侧独立校验，跨模块不 import 渲染层实现）。 */
const EUREKA_TIER_IDS = ['sage', 'command', 'council', 'madness'] as const
export type EurekaTierId = (typeof EUREKA_TIER_IDS)[number]

/** 档位应用返回面（与桥 `_send_success` 的 `data` 对齐；不含令牌/敏感字段）。 */
export interface EurekaTierApplyResult {
  mode?: string
  display?: string
  default_reply?: string
  ec7_enabled?: boolean
  auto_continue?: boolean
  review_court_active?: boolean
  self_compaction_exposed?: boolean
  prompt_segment_chars?: number
  prompt_segment_reloaded?: boolean
}

/** 桥 GET /api/governance/mode 回读面（公开只读；不含令牌）。 */
export interface EurekaTierSnapshot {
  /** 档位 id：sage | command | council | madness（桥侧由模块7 映射给出）。 */
  tier?: string
  /** 契约键：常规档 | 指挥档 | 指挥·议会档 | 狂奔档。 */
  mode?: string
  active?: boolean
  default_reply?: string | null
  ec7_enabled?: boolean | null
  /** f43 robustness3：桥未就绪时返回 pending（不 fetch、不抛错、不假绿）。 */
  pending?: boolean
}

/**
 * f43 robustness3：桥未就绪时的模式通道 pending 队列。
 * - 冷机首屏 `set-madoka-enabled` / `get-tier` 早于桥冷启完成时，不 fetch（避免 `fetch failed` 噪声）。
 * - 保留 per-instance Madoka override；桥就绪后由 `flushPendingModeControl()` 应用。
 * - 不缓存令牌、不落日志、不假绿（返回显式 pending）。
 */
let pendingMadokaEnabled: boolean | null = null

/** 桥就绪判据（生产路径）：sidecar ready + 数字桥口。显式 deps.baseUrl（测试/编排）一律视为可直连。 */
function isBridgeReadyForModeControl(deps: EurekaModeControlDeps): boolean {
  if (deps.baseUrl) return true
  try {
    const sidecar = (deps.readSidecar ?? readBridgeSidecar)() as
      | { ready?: unknown; bridgePort?: unknown }
      | null
    return !!sidecar && sidecar.ready === true && typeof sidecar.bridgePort === 'number'
  } catch {
    return false
  }
}

/** 是否有待应用的 Madoka 启闭（桥未就绪时挂起）。 */
export function hasPendingModeControl(): boolean {
  return pendingMadokaEnabled !== null
}

/** 桥就绪后应用挂起的 Madoka 启闭（幂等；失败重新挂起，不抛给调用方）。 */
export async function flushPendingModeControl(): Promise<void> {
  if (pendingMadokaEnabled === null) return
  const target = pendingMadokaEnabled
  pendingMadokaEnabled = null
  try {
    const result = await applyMadokaEnabledThroughBridge(target, {})
    if (result.pending) pendingMadokaEnabled = target
  } catch {
    pendingMadokaEnabled = target
  }
}

/** 失败关闭错误（缺令牌 / 非法档位 / 非 2xx / 网络错）。 */
export class EurekaModeControlError extends Error {
  readonly code = 'EUREKA_MODE_CONTROL_FAILED'
  constructor(message: string) {
    super(message)
    this.name = 'EurekaModeControlError'
  }
}

/** 可注入依赖（单测用；生产默认走真实 fs / sidecar / fetch）。 */
export interface EurekaModeControlDeps {
  /** 显式令牌文件路径（覆盖 sidecar / 工程根推导）。 */
  tokenPath?: string
  /** 显式桥 base URL（覆盖 `resolveBridgeBaseUrl()`）。 */
  baseUrl?: string
  /** fetch 替身。 */
  fetchImpl?: typeof fetch
  /** 文件读取替身（默认 `fs.readFileSync`）。 */
  readFile?: (file: string) => string
  /** sidecar 读取替身（默认 `readBridgeSidecar`）。 */
  readSidecar?: () => { modeControlTokenPath?: unknown } | null
  /** 工程根替身（默认 `getProjectRoot`）。 */
  projectRoot?: string
}

/** 非法档位守卫。 */
export function isEurekaTierId(value: unknown): value is EurekaTierId {
  return typeof value === 'string' && (EUREKA_TIER_IDS as readonly string[]).includes(value)
}

/**
 * 解析令牌文件路径：显式依赖 > env `EUREKA_MODE_TOKEN_PATH` > sidecar `modeControlTokenPath` > 工程根推导。
 * `readBridgeSidecar()` 每次调用重读 sidecar（桥重启后路径可拾取）。
 * 打包态 regular 子实例由 spawn env 恢复父共享 `EUREKA_MODE_TOKEN_PATH`（与共享桥实际令牌同路径）；
 * 即使 env 缺失，共享 sidecar 的 `modeControlTokenPath` 仍指向共享桥实际令牌。
 */
export function resolveModeTokenPath(deps: EurekaModeControlDeps = {}): string {
  if (deps.tokenPath && deps.tokenPath.trim() !== '') return deps.tokenPath
  const fromEnv = (process.env.EUREKA_MODE_TOKEN_PATH ?? '').trim()
  if (fromEnv !== '') return fromEnv
  const sidecar = (deps.readSidecar ?? readBridgeSidecar)()
  const fromSidecar = sidecar && typeof sidecar.modeControlTokenPath === 'string' ? sidecar.modeControlTokenPath : ''
  if (fromSidecar.trim() !== '') return fromSidecar.trim()
  const projectRoot = deps.projectRoot ?? getProjectRoot()
  return path.join(projectRoot, 'modules', '模块0_核适配层', 'data', 'logs', 'bridge_mode_token')
}

/**
 * 读取机器令牌（**每次调用重读**，不缓存）。
 * 令牌为空 / 文件不可读 → 抛错（失败关闭，不发请求）。错误信息只含路径，不含令牌。
 */
export function readModeToken(deps: EurekaModeControlDeps = {}): string {
  const tokenPath = resolveModeTokenPath(deps)
  const readFile = deps.readFile ?? ((file: string) => fs.readFileSync(file, 'utf-8'))
  let raw = ''
  try {
    raw = readFile(tokenPath)
  } catch {
    raw = ''
  }
  const token = String(raw ?? '').trim()
  if (token === '') {
    throw new EurekaModeControlError(`机器令牌缺失或不可读（失败关闭）：${tokenPath}`)
  }
  return token
}

/**
 * 经主进程应用档位：读令牌 → 解析桥地址 → 带令牌 POST。
 * 令牌只进入请求 header，**绝不**进入返回值 / 日志。
 */
export async function applyTierThroughBridge(
  tier: unknown,
  deps: EurekaModeControlDeps = {}
): Promise<EurekaTierApplyResult> {
  if (!isEurekaTierId(tier)) {
    throw new EurekaModeControlError(`[eureka] 非法档位: ${String(tier)}`)
  }
  const token = readModeToken(deps)
  const base = String(deps.baseUrl ?? resolveBridgeBaseUrl() ?? '').replace(/\/+$/, '')
  if (base === '') {
    throw new EurekaModeControlError('[eureka] bridgeBaseURL 不可解析，无法应用档位（失败关闭）')
  }
  const fetchImpl = deps.fetchImpl ?? eurekaLocalFetch
  let res: Awaited<ReturnType<typeof fetch>>
  try {
    res = await fetchImpl(`${base}/api/governance/mode`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-Eureka-Mode-Token': token
      },
      body: JSON.stringify({ mode: tier })
    })
  } catch (error) {
    throw new EurekaModeControlError(
      `[eureka] 应用档位网络错误：${error instanceof Error ? error.message : String(error)}`
    )
  }
  if (!res.ok) {
    throw new EurekaModeControlError(`[eureka] 应用档位失败: HTTP ${res.status}`)
  }
  const payload = (await res.json().catch(() => ({}))) as { data?: EurekaTierApplyResult }
  return payload?.data ?? {}
}

/**
 * 经主进程回读当前档位（启动 UI 同步用）：GET `${base}/api/governance/mode`。
 * GET 是公开只读端点，**不带令牌**；渲染层只拿到 `tier`（映射已在桥侧模块7）。
 */
export async function getTierThroughBridge(deps: EurekaModeControlDeps = {}): Promise<EurekaTierSnapshot> {
  // f43 robustness3：桥未就绪 → 返回显式 pending 空快照（不 fetch、不抛 fetch failed）。
  if (!isBridgeReadyForModeControl(deps)) {
    return { active: false, pending: true }
  }
  const base = String(deps.baseUrl ?? resolveBridgeBaseUrl() ?? '').replace(/\/+$/, '')
  if (base === '') {
    throw new EurekaModeControlError('[eureka] bridgeBaseURL 不可解析，无法回读档位（失败关闭）')
  }
  const fetchImpl = deps.fetchImpl ?? eurekaLocalFetch
  let res: Awaited<ReturnType<typeof fetch>>
  try {
    res = await fetchImpl(`${base}/api/governance/mode`, { method: 'GET' })
  } catch (error) {
    throw new EurekaModeControlError(
      `[eureka] 回读档位网络错误：${error instanceof Error ? error.message : String(error)}`
    )
  }
  if (!res.ok) {
    throw new EurekaModeControlError(`[eureka] 回读档位失败: HTTP ${res.status}`)
  }
  const payload = (await res.json().catch(() => ({}))) as { data?: EurekaTierSnapshot }
  return payload?.data ?? {}
}

/**
 * 经主进程应用 madoka 层启闭（f26 W4-M1c/C5）：读令牌 → 解析桥地址 → 带令牌 POST
 * `/api/madoka/state`。启闭是 madoka 层单一状态源（模块3）；渲染层 toggle 只经本 IPC 同步，
 * 不直接 fetch。令牌只进入请求 header，绝不进入返回值 / 日志。
 */
export async function applyMadokaEnabledThroughBridge(
  enabled: unknown,
  deps: EurekaModeControlDeps = {}
): Promise<{ enabled?: boolean; mode?: string; pending?: boolean }> {
  if (typeof enabled !== 'boolean') {
    throw new EurekaModeControlError(`[eureka] 非法 madoka enabled: ${String(enabled)}`)
  }
  // 先写本进程 per-instance 覆盖（主进程门控立即跟随 UI；跨实例隔离，不依赖共享文件）。
  // 桥侧同步失败时覆盖仍保留（UI 仍是主门控），桥门可能滞后（登记残余）。
  setMadokaEnabledOverride(enabled)
  // f43 robustness3：桥未就绪（冷机首屏）→ 不 fetch、不抛 fetch failed；挂起待桥就绪后应用。
  if (!isBridgeReadyForModeControl(deps)) {
    pendingMadokaEnabled = enabled
    return { enabled, pending: true }
  }
  const token = readModeToken(deps)
  const base = String(deps.baseUrl ?? resolveBridgeBaseUrl() ?? '').replace(/\/+$/, '')
  if (base === '') {
    throw new EurekaModeControlError('[eureka] bridgeBaseURL 不可解析，无法应用启闭（失败关闭）')
  }
  const fetchImpl = deps.fetchImpl ?? eurekaLocalFetch
  let res: Awaited<ReturnType<typeof fetch>>
  try {
    res = await fetchImpl(`${base}/api/madoka/state`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-Eureka-Mode-Token': token
      },
      body: JSON.stringify({ enabled })
    })
  } catch {
    // 2026-12-04：sidecar 已就绪但实际 fetch 失败（桥被并行测试重启 / 尚未监听）时，
    // 不丢 target：记 pending，由 flushPendingModeControl 在桥真正可用后重放。
    pendingMadokaEnabled = enabled
    return { enabled, pending: true }
  }
  if (!res.ok) {
    throw new EurekaModeControlError(`[eureka] 应用启闭失败: HTTP ${res.status}`)
  }
  const payload = (await res.json().catch(() => ({}))) as { data?: { enabled?: boolean; mode?: string } }
  return payload?.data ?? {}
}

/**
 * 将成功的档位变更广播到所有 BrowserWindow（含发起窗口；发起窗口以 isSource=true 标注）。
 * 载荷仅含档位元信息，**绝不携带令牌/密钥**；单个窗口发送失败不影响其它窗口，也不回滚已生效档位。
 * 返回实际发出的载荷列表（便于单测/诊断）。
 */
export function broadcastEurekaTierChanged(
  update: { tier: EurekaTierId; mode?: string; display?: string },
  source: { sourceWebContentsId?: number | null; sourceWindowId?: number | null } = {}
): EurekaTierChangedPayload[] {
  const sent: EurekaTierChangedPayload[] = []
  const sourceWebContentsId =
    typeof source.sourceWebContentsId === 'number' ? source.sourceWebContentsId : null
  const sourceWindowId = typeof source.sourceWindowId === 'number' ? source.sourceWindowId : null
  try {
    const getAllWindows = (BrowserWindow as unknown as { getAllWindows?: () => unknown[] }).getAllWindows
    if (typeof getAllWindows !== 'function') return sent
    const windows = getAllWindows.call(BrowserWindow)
    for (const candidate of Array.isArray(windows) ? windows : []) {
      try {
        const win = candidate as {
          id?: unknown
          isDestroyed?: () => boolean
          webContents?: {
            id?: unknown
            isDestroyed?: () => boolean
            send?: (channel: string, payload: unknown) => void
          }
        } | null
        if (!win) continue
        if (typeof win.isDestroyed === 'function' && win.isDestroyed()) continue
        const wc = win.webContents
        if (!wc || typeof wc.send !== 'function') continue
        if (typeof wc.isDestroyed === 'function' && wc.isDestroyed()) continue
        const wcId = typeof wc.id === 'number' ? wc.id : null
        const winId = typeof win.id === 'number' ? win.id : null
        const isSource =
          sourceWebContentsId !== null
            ? wcId === sourceWebContentsId
            : sourceWindowId !== null
              ? winId === sourceWindowId
              : false
        const payload: EurekaTierChangedPayload = {
          tier: update.tier,
          ...(update.mode !== undefined ? { mode: update.mode } : {}),
          ...(update.display !== undefined ? { display: update.display } : {}),
          shared: true,
          sourceWebContentsId,
          sourceWindowId,
          isSource,
          at: Date.now()
        }
        wc.send(EUREKA_TIER_CHANGED_CHANNEL, payload)
        sent.push(payload)
      } catch {
        /* 单个窗口已销毁/发送失败：不影响其它窗口 */
      }
    }
  } catch {
    /* 窗口遍历失败：广播是旁路，不得影响档位应用结果 */
  }
  return sent
}

/** 注册 IPC handler（在 `ApiServerService.registerIpcHandlers()` 内一次性调用）。 */
export function registerEurekaModeControlHandler(deps: EurekaModeControlDeps = {}): void {
  ipcMain.handle(IpcChannel.EurekaApplyTier, async (event, tier: unknown): Promise<EurekaTierApplyResult> => {
    const result = await applyTierThroughBridge(tier, deps)
    if (isEurekaTierId(tier)) {
      const sender = (event as unknown as { sender?: { id?: unknown } } | undefined)?.sender
      const sourceWebContentsId = sender && typeof sender.id === 'number' ? sender.id : null
      let sourceWindowId: number | null = null
      try {
        const fromWebContents = (
          BrowserWindow as unknown as { fromWebContents?: (wc: unknown) => { id?: unknown } | null }
        ).fromWebContents
        if (typeof fromWebContents === 'function') {
          const win = fromWebContents.call(BrowserWindow, sender)
          sourceWindowId = win && typeof win.id === 'number' ? win.id : null
        }
      } catch {
        /* 来源窗口仅作提示元数据，解析失败不阻断 */
      }
      broadcastEurekaTierChanged(
        {
          tier,
          ...(result.mode !== undefined ? { mode: result.mode } : {}),
          ...(result.display !== undefined ? { display: result.display } : {})
        },
        { sourceWebContentsId, sourceWindowId }
      )
    }
    return result
  })
  ipcMain.handle(IpcChannel.EurekaGetTier, async (): Promise<EurekaTierSnapshot> => {
    return getTierThroughBridge(deps)
  })
  ipcMain.handle(
    IpcChannel.EurekaSetMadokaEnabled,
    async (_event, enabled: unknown): Promise<{ enabled?: boolean; mode?: string; pending?: boolean }> => {
      return applyMadokaEnabledThroughBridge(enabled, deps)
    }
  )
}
