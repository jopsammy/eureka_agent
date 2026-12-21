/**
 * firstScreenGate.ts — 主进程 prewarm 首屏门（纯函数）
 *
 * 背景：packaged 默认 full target 下 renderer 的既有首屏门 reason 是
 * `home-shell-interactive` / `agent-shell-interactive`；strict（chatbox /
 * EUREKA_FIRST_SCREEN_STRICT=1）才是 `first-screen-interactive`。
 * 主进程 prewarm 门必须与 renderer 实际信号对齐，同时保持 dev/f43 严格语义。
 */

export interface FirstScreenSnapshotLike {
  ready?: boolean
  reason?: string
  hasInput?: boolean
}

export interface PrewarmFirstScreenGateOptions {
  isPackaged: boolean
}

/** strict / chatbox 首屏信号（dev 既有门）。 */
export const FIRST_SCREEN_STRICT_REASON = 'first-screen-interactive'

/** packaged 默认 full target 的 shell 信号（仅 packaged 接受）。 */
export const PACKAGED_FIRST_SCREEN_REASONS = ['home-shell-interactive', 'agent-shell-interactive'] as const

/**
 * prewarm 首屏门：
 * - 必须 `ready === true` 且 `hasInput === true`（不削弱输入检查）；
 * - 始终接受 `first-screen-interactive`；
 * - **仅 packaged** 额外接受 `home-shell-interactive` / `agent-shell-interactive`；
 * - dev 仍只接受 `first-screen-interactive`。
 */
export function isPrewarmFirstScreenReady(
  snap: FirstScreenSnapshotLike | null | undefined,
  options: PrewarmFirstScreenGateOptions
): boolean {
  if (!snap || snap.ready !== true || snap.hasInput !== true) return false
  const reason = typeof snap.reason === 'string' ? snap.reason.trim() : ''
  if (reason === FIRST_SCREEN_STRICT_REASON) return true
  if (options.isPackaged && (PACKAGED_FIRST_SCREEN_REASONS as readonly string[]).includes(reason)) return true
  return false
}
