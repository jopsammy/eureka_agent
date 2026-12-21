/**
 * 渲染侧子会话「视觉标记」查表（f14 SB6 / E45~E47）。
 *
 * 变更文档：.trae/documents/20261001_模块8_子会话呈现层role与委派区与裁决中心.md
 * 依据：spec §二 A3（视觉流统一，以 `role × authority` 区分；标记/配色由注册表查表得出）；
 *       plans/01 §六（拓扑同构 + 格式塔分层）/ §2.3（unknown 语义真空，不享治理视觉）。
 * 冻结契约（只读消费）：public/config_template/subagent_role_registry.schema.json
 *   —— `role → visualMark` 是呈现查表的**唯一真相源**（subagentSpec.visualMarkOf / colorForRole）。
 *
 * 纪律（M2）：本模块**不新增身份判定点**——角色一律经 `subagentSpec.safeResolve` 查表派生；
 * 图标/配色经注册表 `visualMark` token 查得。**禁止 name 集合判类、禁止就地硬编码 role 视觉**。
 * 复杂度（M3）：纯静态小表 + O(1) 查表，运行期零 I/O。
 */
import { Bot, FileText, HelpCircle, Search, Shield, ShieldAlert, ShieldCheck, type LucideIcon } from 'lucide-react'

import { colorForRole, isGovernanceRole, normalizeAgentKey, safeResolve, visualMarkOf } from './subagentSpec'

export type SubagentIcon = LucideIcon

/** 注册表 visualMark token → 图标（查表，禁止 name/kind 字面量判类）。 */
const MARK_ICONS: Record<string, SubagentIcon> = {
  'mark:worker': Bot,
  'mark:explorer': Search,
  'mark:recorder': FileText,
  'mark:governor': Shield,
  'mark:reviewer': ShieldCheck,
  'mark:authorizer': ShieldAlert,
  'mark:neutral': HelpCircle
}

/** 由委派块 `subagent` 载荷派生 role（经四轴注册表；缺载荷 → unknown，不冒充）。 */
export const roleOfSubagent = (subagent?: { name?: string; kind?: string } | null): string =>
  safeResolve({ name: subagent?.name, kind: subagent?.kind }).role

/** role → 注册表 visualMark token（查表；未知/非法 = mark:neutral）。 */
export const iconKeyForRole = (role: string): string => visualMarkOf(role)

/** role → 图标组件（经注册表 visualMark token 查表；未知 = 中性图标）。 */
export const iconForRole = (role: string): SubagentIcon =>
  MARK_ICONS[visualMarkOf(role)] ?? MARK_ICONS['mark:neutral']

/** role → 强调色（经注册表 visualMark 派生；非法/未知一律中性，不得冒充治理琥珀）。 */
export const accentForRole = (role: string): string => colorForRole(role)

/** role 是否治理族（数据驱动：注册表 allowedOrigins 含 governance；unknown 恒为非治理）。 */
export const isGovernanceVisual = (role: string): boolean => isGovernanceRole(role)

/**
 * 治理族显示名（2026-11-16，左栏委派区族标签）。
 *
 * 纪律：**只按显式 `governance_type` 归一查表**；未知/缺失 → null。
 * **禁止**用子会话 name / source / role 推断族（E53 已废除 name 三族集合判类）。
 */
export type GovernanceFamilyLabel = 'Geass' | 'Homura' | 'GN-004'

const GOVERNANCE_FAMILY_LABELS: Record<string, GovernanceFamilyLabel> = {
  geass: 'Geass',
  homura: 'Homura',
  gn004: 'GN-004'
}

/** 仅按显式 governance_type 归一（geass/homura/gn004 等）；未知/缺失 → null（禁止用 name/source/role 推断族）。 */
export const governanceFamilyLabelOf = (governanceType: unknown): GovernanceFamilyLabel | null => {
  const key = normalizeAgentKey(governanceType)
  // hasOwnProperty 守卫：避免 'constructor' / 'toString' 等归一后命中原型链得到非标签值。
  return Object.prototype.hasOwnProperty.call(GOVERNANCE_FAMILY_LABELS, key)
    ? GOVERNANCE_FAMILY_LABELS[key]
    : null
}

/**
 * 委派运行条文案键（E45 判据：`role=worker` 不得出现治理措辞）。
 * 治理族 → 治理文案键；worker/explorer/unknown 等非治理 → 执行文案键。
 */
export const delegatedRunningTextKey = (role: string): string =>
  isGovernanceRole(role) ? 'agent.session.delegated.running' : 'agent.session.delegated.executing'
