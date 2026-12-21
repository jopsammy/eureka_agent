/**
 * 生命链几何、色值与链线判定（融合稿 §4.3 / §4.4 冻结值的可执行形态）。
 *
 * 链线语义（§4.3）：链线承载「通路畅通度」，是 PULSE AGE 的形态化；
 * 真相依据 = 渲染层本地计时（§2.4），不依赖被观测者自报（I5 通路不可伪造）。
 * 两态穷尽：PULSE AGE ≤ T_path_ok → 连续实线；> T_path_ok → 断续虚线；
 * 不存在第三种链线形态（第三态登记为 §十二 #13 未来精化项）。
 */
import { THRESHOLDS } from './probesRegistry'
import type { ChainLineState } from './types'

// ---------- 几何（§4.4 冻结值） ----------
export const NODE_SIZE_PX = 4 as const
export const NODE_GAP_PX = 6 as const
export const CHAIN_LINE_WIDTH_PX = 1 as const
/** 链总宽 = 5×4 + 4×6 = 44px（§4.4） */
export const CHAIN_TOTAL_WIDTH_PX = 5 * NODE_SIZE_PX + 4 * NODE_GAP_PX
/** 交互热区 = 链包围盒 + 6px padding（≈56×16px），无可见外框（链线本身即结构） */
export const HIT_PADDING_PX = 6 as const

// ---------- 色值（§4.4 冻结值；观测域独立色域，见 visualDomain.ts） ----------
export const COLOR_BG = '#0A0A0A' as const
export const COLOR_BORDER = 'rgba(200,194,165,.28)' as const
/** 在位 = 米白实心 */
export const COLOR_PRESENT = '#C8C2A5' as const
/** 不明 = 暗格 */
export const COLOR_UNKNOWN = 'rgba(200,194,165,.10)' as const
/** 不在 = 赤色实心（全局唯一告警色，仅 FAILED） */
export const COLOR_FAILED = '#B0362F' as const
/** 活动余温（事件驱动的一次性衰减，非时钟循环；无真实活动即无余温） */
export const COLOR_WARM = '#E8E4D0' as const
/** 链线断续形态（§4.4 冻结值） */
export const CHAIN_LINE_BROKEN_GRADIENT =
  'repeating-linear-gradient(90deg,#C8C2A5 0 2px,transparent 2px 4px)' as const

/** 字体 / 圆角（§4.4：等宽 11px / 0） */
export const FONT_STACK = 'ui-monospace, Menlo, Consolas, monospace' as const
export const FONT_SIZE_PX = 11 as const
export const BORDER_RADIUS_PX = 0 as const

/** 余温时长（§4.4：亮度提升一档并保持 ≈400ms 回落；T_idle 标定依据同源） */
export const WARM_DECAY_MS = 400 as const

// ---------- 链线判定（§4.3 两态阈值，纯函数） ----------

/** PULSE AGE(t) = t − lastPulseAt（§2.4：完全在渲染层本地可测，不依赖主进程上报） */
export function pulseAge(nowMs: number, lastPulseAtMs: number): number {
  return nowMs - lastPulseAtMs
}

/**
 * 链线两态判定。默认阈值 = THRESHOLDS.T_PATH_OK_MS（registry 投影）；
 * 边界值归连续（≤ 判畅通，§4.3 冻结口径）。两态穷尽，无第三态。
 */
export function chainLineState(
  pulseAgeMs: number,
  tPathOkMs: number = THRESHOLDS.T_PATH_OK_MS
): ChainLineState {
  return pulseAgeMs <= tPathOkMs ? 'continuous' : 'broken'
}
