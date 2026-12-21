/**
 * R9 T1 · P-1（2026-10-27）：角色视觉映射（host-neutral，无 cherry import）。
 *
 * E 项收口：`visualMarkOf` / `colorForRole` 的唯一实现在 `../domain/identity`；
 * 本文件只做 **re-export + 图标补充**，删除重复的颜色/标记表（防双源漂移）。
 */
import {
  Bot,
  CircleHelp,
  FileText,
  Search,
  Shield,
  ShieldAlert,
  ShieldCheck,
  type LucideIcon
} from 'lucide-react'

import { colorForRole, visualMarkOf, type RoleEntry } from '../domain/identity'

export { colorForRole, visualMarkOf }
export type { RoleEntry }

export type SubagentIcon = LucideIcon

const MARK_ICONS: Record<string, LucideIcon> = {
  'mark:governor': Shield,
  'mark:authorizer': ShieldAlert,
  'mark:reviewer': ShieldCheck,
  'mark:worker': Bot,
  'mark:explorer': Search,
  'mark:recorder': FileText,
  'mark:neutral': CircleHelp
}

export const iconForRole = (role: string): SubagentIcon => MARK_ICONS[visualMarkOf(role)] ?? Bot

/** 兼容别名：既有调用点仍可用 `accentForRole`（与 `colorForRole` 同源）。 */
export const accentForRole = (role: string): string => colorForRole(role)
