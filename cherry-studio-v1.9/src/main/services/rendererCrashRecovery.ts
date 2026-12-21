// rendererCrashRecovery —— `render-process-gone` 崩溃恢复纯决策模块。
//
// 事故背景（2026-12-17 23:52 OOM；证据 test_reports/incident_20261217_oom/verify_report.md §3.2.4/§6.3）：
//   renderer 因系统 commit 耗尽 PartitionAlloc OOM（reason='oom'，exitCode 0xe0000008）后，
//   WindowService 旧 handler 只看 60s 窗口（lastCrashTime 初值 0）→ 立即 webContents.reload()
//   → 低内存下重建 renderer 触发 main 二次崩溃（0x80000003 @ electron.exe+0x2221a12）。
//
// 决策语义（纯函数、确定性、零 electron/IO 依赖，可独立单测）：
//   1. reason（trim + lowercase）== 'oom' → 'notify_oom'：
//      不 reload（不调用 webContents.reload()/loadURL()，避免低内存再分配 renderer）、
//      不 exit；记录崩溃时间并保留窗口失败态，由调用方显式提示用户。
//   2. 非 OOM（crashed / killed / abnormal / 未知 / 缺省等，保持既有兼容语义）：
//      - 距上次崩溃 > 60s：允许自动 reload（并要求滚动窗口内 reload 次数未超上限）；
//      - 距上次崩溃 ≤ 60s：exit（连续崩溃退出语义）；
//      - 自动 reload 频率上限：滚动窗口 [now - reloadWindowMs, now] 内最多 maxReloadsPerWindow 次
//        （默认 3 次 / 10 分钟），超出 → exit（'reload-rate-limit'），停止自动 reload。
//
// 输入数组不被修改；输出携带 nextLastCrashMs / nextReloadTimestampsMs 供调用方写回状态。

export type RendererCrashRecoveryAction = 'notify_oom' | 'reload' | 'exit'

export type RendererCrashRecoveryDecisionReason =
  | 'oom-auto-reload-suppressed'
  | 'auto-reload'
  | 'rapid-crash-exit'
  | 'reload-rate-limit'

export const RAPID_CRASH_WINDOW_MS = 60 * 1000
export const DEFAULT_MAX_RELOADS_PER_WINDOW = 3
export const DEFAULT_RELOAD_WINDOW_MS = 10 * 60 * 1000

export interface RendererCrashRecoveryInput {
  /** Electron RenderProcessGoneDetails.reason（可为缺省/未知值，按非 OOM 兼容处理）。 */
  reason?: string | null
  /** Electron RenderProcessGoneDetails.exitCode（仅用于日志/提示，不参与 OOM 判定）。 */
  exitCode?: number | null
  /** 当前时间（毫秒时间戳）。 */
  nowMs: number
  /** 上次 renderer 崩溃时间（毫秒时间戳；0 = 无历史）。 */
  lastCrashMs: number
  /** 滚动窗口内历史自动 reload 时间戳（毫秒时间戳）。 */
  recentReloadTimestampsMs?: number[]
  /** 滚动窗口内允许的最大自动 reload 次数（缺省 DEFAULT_MAX_RELOADS_PER_WINDOW）。 */
  maxReloadsPerWindow?: number
  /** 自动 reload 频控滚动窗口长度（毫秒，缺省 DEFAULT_RELOAD_WINDOW_MS）。 */
  reloadWindowMs?: number
}

export interface RendererCrashRecoveryDecision {
  action: RendererCrashRecoveryAction
  decisionReason: RendererCrashRecoveryDecisionReason
  shouldReload: boolean
  shouldExit: boolean
  shouldNotify: boolean
  nextLastCrashMs: number
  nextReloadTimestampsMs: number[]
}

function normalizeCrashReason(reason: string | null | undefined): string {
  return typeof reason === 'string' ? reason.trim().toLowerCase() : ''
}

function pruneReloadTimestamps(
  timestamps: number[] | undefined,
  nowMs: number,
  reloadWindowMs: number
): number[] {
  if (!Array.isArray(timestamps) || timestamps.length === 0) return []
  const windowStart = nowMs - reloadWindowMs
  return timestamps.filter(
    (ts) => typeof ts === 'number' && Number.isFinite(ts) && ts > windowStart && ts <= nowMs
  )
}

function normalizeMaxReloads(value: number | undefined): number {
  return typeof value === 'number' && Number.isFinite(value) && value >= 1
    ? Math.floor(value)
    : DEFAULT_MAX_RELOADS_PER_WINDOW
}

function normalizeReloadWindowMs(value: number | undefined): number {
  return typeof value === 'number' && Number.isFinite(value) && value > 0
    ? value
    : DEFAULT_RELOAD_WINDOW_MS
}

export function decideRendererCrashRecovery(
  input: RendererCrashRecoveryInput
): RendererCrashRecoveryDecision {
  const { nowMs, lastCrashMs } = input
  const reloadWindowMs = normalizeReloadWindowMs(input.reloadWindowMs)
  const maxReloadsPerWindow = normalizeMaxReloads(input.maxReloadsPerWindow)
  const recentReloads = pruneReloadTimestamps(input.recentReloadTimestampsMs, nowMs, reloadWindowMs)

  // OOM：绝不在低内存下自动 reload / 不 exit（保留失败窗 + 提示用户）。
  if (normalizeCrashReason(input.reason) === 'oom') {
    return {
      action: 'notify_oom',
      decisionReason: 'oom-auto-reload-suppressed',
      shouldReload: false,
      shouldExit: false,
      shouldNotify: true,
      nextLastCrashMs: nowMs,
      nextReloadTimestampsMs: recentReloads
    }
  }

  // 非 OOM：连续崩溃（距上次 ≤60s）→ exit。
  if (nowMs - lastCrashMs <= RAPID_CRASH_WINDOW_MS) {
    return {
      action: 'exit',
      decisionReason: 'rapid-crash-exit',
      shouldReload: false,
      shouldExit: true,
      shouldNotify: false,
      nextLastCrashMs: nowMs,
      nextReloadTimestampsMs: recentReloads
    }
  }

  // 非 OOM：滚动窗口内自动 reload 频率超限 → exit。
  if (recentReloads.length >= maxReloadsPerWindow) {
    return {
      action: 'exit',
      decisionReason: 'reload-rate-limit',
      shouldReload: false,
      shouldExit: true,
      shouldNotify: false,
      nextLastCrashMs: nowMs,
      nextReloadTimestampsMs: recentReloads
    }
  }

  // 非 OOM：>60s 且未超频 → 自动 reload。
  return {
    action: 'reload',
    decisionReason: 'auto-reload',
    shouldReload: true,
    shouldExit: false,
    shouldNotify: false,
    nextLastCrashMs: nowMs,
    nextReloadTimestampsMs: [...recentReloads, nowMs]
  }
}
