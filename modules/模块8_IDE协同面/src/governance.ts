/**
 * 治理终态词表共享常量（S4.5 T14 · Batch 2，勘察 R-02 统一承载；
 * T14.5 从 cherry packages/shared/agents/governanceStatus.ts 整体迁出）。
 *
 * 背景（20260902_模块0_T14实施勘察.md R-02）：终态词表双处私有且不一致——
 * 渲染层 5 枚举（AwaitingElsewhereBanner.tsx，未导出）vs 主进程 6 枚举含
 * 'unknown'（EurekaAgentService.ts，F-I 修复兼容早期桥接应答形态）。E17 锁
 * 谓词若在主进程用 6 词表，'unknown'（桥接不可达）会被判终态→解锁，直接
 * 违反 E17.1 fail-closed「状态源不可达→按锁处理」。
 *
 * 统一口径（R-02 裁定）：
 * - 权威五枚举 = T10 GOVERNANCE_TERMINAL_STATUSES（设计书 E17.1 原文）；
 * - 'unknown' **不进**终态枚举——谓词内走 source_unavailable 独立分支（与
 *   fail-closed 同向）；
 * - 主进程 EurekaAgentService 的 F-I 兼容集（+unknown）是语义不同的既有
 *   busy 判定（'unknown' 应答按已收口处理），保留本地、注释指向本常量。
 *
 * 消费方（cherry 侧经 '@ide-panel/governance' 别名引入）：
 * - 主进程 src/main/services/idepanel/gateState.ts（E17 锁谓词）；
 * - 渲染层 u6/AwaitingElsewhereBanner.tsx（awaiting 折叠终态判别）。
 */
export const GOVERNANCE_TERMINAL_STATUSES: ReadonlySet<string> = new Set([
  'execution_succeeded',
  'execution_failed',
  'rejected',
  'succeeded',
  'failed'
])

/** 终态判定（E17 锁谓词 / awaiting 折叠共用的唯一口径）。 */
export function isGovernanceTerminalStatus(status: string): boolean {
  return GOVERNANCE_TERMINAL_STATUSES.has(status)
}

// ============ T15：统一治理视觉语言（governance visual identity）唯一真相源 ============
//
// 变更文档：.trae/documents/20260903_模块8_治理渲染视觉区隔.md。
//
// 约定（spec §三 T15 + §四 A 场③ 案③-3「治理渲染与工作区视觉区隔生效」）：
// - 每个治理块根元素携带语义标记：class="gov-block gov-block--<type>" +
//   data-gov-block="<type>"（GOV_BLOCK_TYPES 枚举值）——机械化断言以语义标记为准，
//   不以像素/肉眼观感为准；
// - 工作区内容区（编辑器/文件树/终端/普通消息）携带 data-workspace-zone 标记，
//   且不得携带 gov-block 标记或治理色系——区隔的负向断言面；
// - 视觉策略：治理域统一琥珀金系（GOV_VISUAL），与工作区中性背景形成色域区隔；
//   区隔关键属性（背景 tint/边框）以可断言形式落在治理组件本体（styled 规则或
//   内联样式均须取自本常量），tailwind 等可能被构建裁剪的类不作为区隔判据载体；
// - 真实数据密度纪律：长文本一律 ellipsis/nowrap 截断，多块并存各自带标记——
//   区隔不随内容密度回退（样式随块根挂载，与内容长度解耦）。
//
// 消费方：模块8 IdeStatusBar/IdePanel；cherry 渲染层经 '@ide-panel/governance'
// 别名引入（U6QuestionCard / U6AdjudicationCenter / AwaitingElsewhereBanner /
// U6SignalPresenter / SubagentBlock / AgentChat DelegatedRunningBar）。

/** 治理块语义 class 基类（所有治理块根元素携带）。 */
export const GOV_BLOCK_CLASS = 'gov-block'

/** 治理块语义属性名（值取 GOV_BLOCK_TYPES 之一）。 */
export const GOV_BLOCK_ATTR = 'data-gov-block'

/** 工作区内容区语义属性名（区隔负向断言面）。 */
export const WORKSPACE_ZONE_ATTR = 'data-workspace-zone'

/** 治理块类型枚举（data-gov-block 取值域）。 */
export const GOV_BLOCK_TYPES = [
  'question-card',
  'adjudication-center',
  'adjudication-queue',
  'awaiting-banner',
  'awaiting-human',
  'governance-status',
  'delegated-block',
  'delegated-running',
  'governance-push',
  'ide-status-bar'
] as const
export type GovBlockType = (typeof GOV_BLOCK_TYPES)[number]

/** 治理琥珀金色系（区隔色域——工作区中性背景的反命题）。 */
export const GOV_VISUAL = {
  /** 强调色（图标/文字/描边高光）。 */
  accent: '#d4a017',
  /** 底色 tint（治理块根背景）。 */
  bg: 'rgba(212, 160, 23, 0.08)',
  /** 强底色（hover/强调面）。 */
  bgStrong: 'rgba(212, 160, 23, 0.16)',
  /** 常规描边。 */
  border: 'rgba(212, 160, 23, 0.32)',
  /** 强描边（常驻条等一级治理面）。 */
  borderStrong: 'rgba(212, 160, 23, 0.36)'
} as const

// ide_panel 契约 1.0.0 类型投影（纯类型，零运行时）——cherry 主进程/preload
// 经本入口做 type-only 消费，避免拉入 index 入口的 React 组件图。
export * from './types'
