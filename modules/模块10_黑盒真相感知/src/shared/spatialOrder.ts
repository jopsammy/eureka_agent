/**
 * 三处空间序（融合稿 §4.2 权威链序 / §5.3 演出空间序 / §6.3 面板区1 行序）。
 *
 * 空间序 vs 时间序（§5.3 两条次序必须分开）：
 * - 空间序（摆在哪）：固定，三处同序；本文件是唯一数据源，全部由
 *   registry.chainSegments 投影派生，不另起序列；
 * - 时间序（先亮谁）：每项在自身探针就绪的那一刻点亮——不预设、不承诺，
 *   本文件与对应断言均**不涉及**点亮时间序。
 *
 * 序列相等断言由 src/shared/__tests__/spatialOrder.test.ts 机械化钉死。
 */
import { CHAIN_SEGMENTS, PROBES } from './probesRegistry'
import type { BringupExtraItem, ChainMember } from './types'

/** 链序（§4.2 权威）：chainSegments 按 position 排序的成员码序列 */
export const CHAIN_ORDER: readonly ChainMember[] = [...CHAIN_SEGMENTS]
  .sort((a, b) => a.position - b.position)
  .map((s) => s.member as ChainMember)

/**
 * 演出面空间序（2026-09-20 人类指令修订，经 debug-blackbox-bringup-flash 运行时实证）：
 * **启动演出不含 watcher**——WCH 宿主惰性启动属计划内设计（冷启动期永不可就绪，
 * 入演出只会贡献「不明」噪声并曾阻塞收束）；故 = 链序去 WCH + DEV 追加末尾。
 * 链面与面板区 1 不受影响（CHAIN_ORDER / PANEL_AREA1_ORDER 仍含 WCH——
 * 在持续真相面上 watcher 是在位成员，仅一次性启动仪式不含它）。
 */
export const BRINGUP_ORDER: readonly (ChainMember | BringupExtraItem)[] = [
  ...CHAIN_ORDER.filter((m) => m !== 'WCH'),
  'DEV'
]

/** 演出项去 DEV（收束语义 ① 项选择：5 项 → 4 项，DEV 下沉面板） */
export const BRINGUP_ORDER_EXCLUDING_DEV: readonly ChainMember[] = BRINGUP_ORDER.filter(
  (m): m is ChainMember => m !== 'DEV'
)

/** 面板区 1（PROCESS BUS）行序（§6.3：6 行，前 5 行 = 链成员同序，第 6 行 = DEV） */
export const PANEL_AREA1_ORDER: readonly (ChainMember | BringupExtraItem)[] = [
  ...CHAIN_ORDER,
  'DEV'
]

/** 面板区 1 前 5 行（链成员部分；空间序断言的消费面） */
export const PANEL_AREA1_FIRST5: readonly ChainMember[] = PANEL_AREA1_ORDER.filter(
  (m): m is ChainMember => m !== 'DEV'
)

/** 链成员 → 链段条目（位置 = 身份，契约钉死） */
export function chainSegmentOf(member: ChainMember) {
  const seg = CHAIN_SEGMENTS.find((s) => s.member === member)
  if (!seg) throw new Error(`spatialOrder: 非链成员 ${member}`)
  return seg
}

/** 成员 → 启动演出阶段名（§5.2：阶段名 = 契约静态声明的 phase 字段；DEV ← N7） */
export function phaseOf(member: ChainMember | BringupExtraItem): string {
  const probeId = member === 'DEV' ? 'N7' : chainSegmentOf(member).probeId
  const probe = PROBES.find((p) => p.id === probeId)
  if (!probe || probe.phase === null) {
    throw new Error(`spatialOrder: ${member}（${probeId}）无 phase 静态阶段名`)
  }
  return probe.phase
}
