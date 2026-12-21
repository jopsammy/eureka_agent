/**
 * prewarmLamp —— 预热呼吸灯的纯状态机与展示助手（f43 A+）。
 *
 * 纯函数、无副作用、无 DOM/时间依赖 ⇒ 可在 jsdom 单测里逐条钉住迁移守卫：
 * G1 绿只认亲眼过渡 / G2 operation 换代会重置 / G3 engaging 让位 /
 * G5 stale 不改判 / G6 不适用即隐藏。
 *
 * `failed` 不新增第六值：它是 `degraded` 的 tone（`tone='failed'`）。
 * 1.0.0-c：`degraded` 与 `failed` 均映射 `tone='failed'`（橙红 + copyKey='failed'），
 * 不再伪装正常黄色呼吸灯——预热未完成/受限就应一眼可见需查看，并可导出诊断。
 */
import type { RuntimeStatusHandle, RuntimeStepResult } from '@renderer/hooks/useRuntimeStatus'

export type LampPhase = 'idle' | 'prewarming' | 'prewarmed' | 'degraded' | 'blocked'
export type LampTone = 'normal' | 'failed'

export interface LampState {
  phase: LampPhase
  tone: LampTone
  operationId: string | null
  sawPrewarming: boolean
}

export interface LampInput {
  state?: string | null
  operationId?: string | null
  errorCode?: string | null
  /** `EUREKA_PREWARM=0` / 显式声明「该模式没有预热」时为真。 */
  lazyDisabled?: boolean
  /** 连续轮询失败（G5）：保持原色，不做任何改判。 */
  stale?: boolean
}

export const INITIAL_LAMP_STATE: LampState = {
  phase: 'idle',
  tone: 'normal',
  operationId: null,
  sawPrewarming: false
}

/** 动画/停留常量（导出给组件与测试共用）。 */
export const LAMP_TIMING = Object.freeze({
  BREATH_MS: 2400,
  GREEN_HOLD_MS: 800,
  GREEN_SWITCH_MS: 160,
  FADE_OUT_MS: 420,
  YIELD_FADE_MS: 120
})

const INAPPLICABLE_EXACT = new Set(['lazy_runtime_disabled', 'prewarm_disabled', 'eureka_prewarm_disabled'])

export function isPrewarmInapplicable(code?: string | null): boolean {
  if (!code) return false
  const normalized = code.toLowerCase()
  if (INAPPLICABLE_EXACT.has(normalized)) return true
  return normalized.includes('lazy_runtime') || normalized.includes('prewarm_disabled')
}

export function deriveLampState(prev: LampState, input: LampInput): LampState {
  const operationChanged =
    input.operationId != null && input.operationId !== prev.operationId
  const operationId = input.operationId ?? prev.operationId
  let sawPrewarming = operationChanged ? false : prev.sawPrewarming

  // G5：断流 / 状态读不到 —— 保留上一相位与颜色，绝不被「补绿」或「补红」。
  if (input.stale) {
    // If the operation changed while status was unreadable, do NOT carry the
    // previous operation's "saw prewarming" across (that would let the *next*
    // prewarmed read of a fresh op turn green without an observed transition).
    return {
      ...prev,
      operationId,
      sawPrewarming: operationChanged ? false : prev.sawPrewarming
    }
  }

  const state = input.state ?? null
  // warming = 暖机中（非失败）：与 prewarming 同视为"见过预热"，保持呼吸相位。
  if (state === 'prewarming' || state === 'warming') sawPrewarming = true

  // G6：lazy 关闭 / EUREKA_PREWARM=0 = 该模式没有预热，不是错误。
  if (state === 'blocked' && (input.lazyDisabled || isPrewarmInapplicable(input.errorCode))) {
    return { ...INITIAL_LAMP_STATE, operationId }
  }

  switch (state) {
    case 'prewarming':
    case 'warming':
      return { phase: 'prewarming', tone: 'normal', operationId, sawPrewarming: true }
    case 'prewarmed':
    case 'ready':
      // G1：只有本次挂载内「先见 prewarming 再见终态」才变绿；挂载即终态 → idle。
      return sawPrewarming
        ? { phase: 'prewarmed', tone: 'normal', operationId, sawPrewarming: true }
        : { ...INITIAL_LAMP_STATE, operationId }
    case 'degraded':
      return { phase: 'degraded', tone: 'failed', operationId, sawPrewarming }
    case 'failed':
      return { phase: 'degraded', tone: 'failed', operationId, sawPrewarming }
    case 'blocked':
      return { phase: 'blocked', tone: 'normal', operationId, sawPrewarming }
    case 'engaging':
      // G3：进入 eureka 演出，灯让位（组件据此淡出，不出现预热步骤）。
      return { ...INITIAL_LAMP_STATE, operationId }
    case 'cancelled':
    case 'idle':
    default:
      return { ...INITIAL_LAMP_STATE, operationId }
  }
}

/** 五步固定顺序（不按耗时排序，位置稳定）。 */
export const PREWARM_STEP_ORDER = ['kernel', 'bridge', 'api', 'models', 'agent'] as const
export type PrewarmStepName = (typeof PREWARM_STEP_ORDER)[number]

/** 动作耗时：0ms 显示「瞬间」；未知返回 null（不画耗时条）。 */
export function formatStepDuration(durationMs?: number | null): string | null {
  if (durationMs == null) return null
  if (durationMs <= 0) return '瞬间'
  return `${(durationMs / 1000).toFixed(1)} 秒`
}

const STEP_ICON: Record<string, string> = {
  pending: '·',
  running: '◐',
  warming: '◐',
  started: '◐',
  ok: '✓',
  skipped: '⤼',
  skip: '⤼',
  degraded: '!',
  failed: '×',
  fail: '×'
}

export function stepIcon(status?: string | null): string {
  if (!status) return STEP_ICON.pending
  return STEP_ICON[status] ?? STEP_ICON.pending
}

export interface LampStepView {
  name: PrewarmStepName
  status: string
  duration: string | null
  icon: string
}

/** 把真实 `steps` 投影成固定五步（缺省为未开始）。 */
export function buildLampSteps(
  handle: RuntimeStatusHandle | null
): LampStepView[] {
  const steps = handle?.steps ?? {}
  return PREWARM_STEP_ORDER.map((name) => {
    const step: RuntimeStepResult | undefined = steps[name]
    const status = step?.status ?? 'pending'
    return {
      name,
      status,
      duration: formatStepDuration(step?.durationMs),
      icon: stepIcon(status)
    }
  })
}
