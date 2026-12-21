/**
 * Madoka 开关 · 纯逻辑核心（f30 B6 D5b；2026-10-18 人类批准方案）。
 *
 * 零 React / 零 store 运行时依赖（仅 type-only 引用）——组件与单测共用。
 * - deriveVisual：视觉推导（静息由 value 决定；过渡由 phase 决定）
 * - decideToggle：单击决策（idle 才可翻转；过渡相位锁定）
 * - resolveGuardRedirect：OFF 态路由守卫（/agents 不可达）
 * - shouldBootLand：持久 ON 首启一次性落位
 *
 * 规格：D5a_r2_plan §1.3（单击翻转+落位）；D5b_animation_spec §1.4/§5。
 */
import type { MadokaPhase } from '@renderer/store/runtime'

export type { MadokaPhase }

export type MadokaVisual =
  | 'chatbox'
  | 'eureka'
  | 'engaging'
  | 'arriving'
  | 'leaving'
  | 'searching'
  | 'to-chatbox'
  | 'error'

/** 过渡相位清单（idle 之外的六项；锁定与视觉均由 phase 驱动）。 */
export const MADOKA_TRANSITION_PHASES: readonly MadokaPhase[] = [
  'engaging',
  'arriving',
  'leaving',
  'searching',
  'to-chatbox',
  'error'
]

/** 由（启闭态, 瞬态相位）推导视觉形态。相位非 idle 时不遮蔽（状态与过渡形分离）。 */
export function deriveVisual(value: boolean, phase: MadokaPhase): MadokaVisual {
  if (phase === 'idle') return value ? 'eureka' : 'chatbox'
  return phase
}

/** 单击决策：过渡期锁定，防双击/防翻转竞态。 */
export function decideToggle(enabled: boolean, phase: MadokaPhase): 'locked' | 'engage' | 'disengage' {
  if (phase !== 'idle') return 'locked'
  return enabled ? 'disengage' : 'engage'
}

/**
 * 进入冻结判据（2026-12-04 人类指令：未配置 provider 不得禁止启动 eureka）。
 *
 * 过渡相位（engaging/arriving/…）期间锁定防双击；**降级态不再冻结进入**。
 * `degraded` / `enabled` 保留入参以承载调用语境，但本判据不据其冻结——
 * 进入后主进程仍会降级为 local-chat 纯对话，受限由顶部警示条提示。
 */
export function isEnterLocked(phase: MadokaPhase, _degraded: boolean, _enabled: boolean): boolean {
  return phase !== 'idle'
}

/**
 * 工作区可达判据（路由守卫 + 首启落位共用）。
 *
 * 仅由持久启闭态 `enabled` 决定；降级态不再阻止进入 `/agents`（2026-12-04）。
 */
export function canAccessWorkspace(enabled: boolean, _degraded: boolean): boolean {
  return enabled
}

/** 路由守卫（OFF 态工作区不可达）：返回应重定向到的路径；null = 放行。 */
export function resolveGuardRedirect(enabled: boolean, pathname: string): string | null {
  if (!enabled && (pathname === '/agents' || pathname.startsWith('/agents/'))) return '/'
  return null
}

/** 启动落位（持久 ON 首启、停在首页、尚未处理过 → 一次性导至工作区）。 */
export function shouldBootLand(enabled: boolean, pathname: string, bootHandled: boolean): boolean {
  return enabled && !bootHandled && pathname === '/'
}
