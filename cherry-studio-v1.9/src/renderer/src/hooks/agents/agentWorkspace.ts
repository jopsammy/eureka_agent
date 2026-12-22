/**
 * WP-A（2026-12-14）：会话级工程仓派生纯函数。
 * 工程仓是会话级，跟随当前活动会话；仅当没有 activeSession 或其 accessible_paths 不是数组
 * （字段未定义）时才允许回退既有 agent 默认。活动会话显式空数组（删除最后一个 root）
 * 视为「未选工程仓」——不得回退 agent 默认（D:\eureka_agent）。
 */
import type { AgentEntity, AgentSessionEntity } from '@renderer/types'

type WithAccessiblePaths = { accessible_paths?: string[] | null }

/** 当前活动会话是否显式持有 accessible_paths 数组（含空数组）。 */
function hasExplicitPathArray(
  activeSession: WithAccessiblePaths | null | undefined
): activeSession is { accessible_paths: string[] } {
  return !!activeSession && Array.isArray(activeSession.accessible_paths)
}

/** 侧栏 workspace 分组键 / 新会话列表 key：活动会话数组 → 只取首根（空→undefined）；否则回退 agent 默认根。 */
export function resolveEffectiveWorkspaceRoot(
  activeSession: WithAccessiblePaths | null | undefined,
  agent: Pick<AgentEntity, 'accessible_paths'> | null | undefined
): string | undefined {
  if (hasExplicitPathArray(activeSession)) {
    const activeRoot = activeSession.accessible_paths[0]?.trim()
    return activeRoot || undefined
  }
  const agentRoot = agent?.accessible_paths?.[0]?.trim()
  return agentRoot || undefined
}

/** 新会话继承的 accessible_paths：活动会话数组原样继承（含空数组→[]）；否则回退 agent 默认。 */
export function resolveInheritedAccessiblePaths(
  activeSession: Pick<AgentSessionEntity, 'accessible_paths'> | WithAccessiblePaths | null | undefined,
  agent: Pick<AgentEntity, 'accessible_paths'> | null | undefined
): string[] {
  if (hasExplicitPathArray(activeSession)) {
    return [...activeSession.accessible_paths]
  }
  return Array.isArray(agent?.accessible_paths) ? [...agent.accessible_paths] : []
}

/** 当前活动会话是否为显式空工程仓（accessible_paths 为数组且首根为空/缺失）——未选工程仓引导态。 */
export function hasExplicitEmptyWorkspaceRoot(
  activeSession: WithAccessiblePaths | null | undefined
): boolean {
  return hasExplicitPathArray(activeSession) && (activeSession.accessible_paths[0]?.trim() ?? '') === ''
}

export interface WorkspaceListGating {
  workspaceKey: string | undefined
  /** 活动会话显式空根（未选工程仓）：不得拉取旧仓会话 / 不得创建继承 [] 的会话。 */
  explicitEmpty: boolean
  /** 活动会话加载中（已指定 id 但会话尚未到达）：不请求无过滤列表、不回退 agent 默认根。 */
  pending: boolean
  /** 是否可发起 workspace 级列表请求（workspaceKey 非空且非 pending / 非空根）。 */
  listReady: boolean
}

/**
 * 2026-12-17 R-2/R-4：会话列表 / 新建默认会话的共享 gating（单一语义源）。
 *
 * 规则（推翻旧口径「activeSession 未加载时回退 agent 默认根」）：
 * - 已指定 activeSessionId 但 activeSession 尚未就绪（加载中/失败）→ 不回退 agent 默认根，
 *   listReady=false（不得发无 workspaceKey 的全量请求）；
 * - 2026-12-17 #1：activeSessionId 尚未设置但存在持久化 lastActiveSession（initializer 异步恢复
 *   挂起中）→ 同样 pending=true、listReady=false（冷启动窗口不得回退默认仓/不得在默认仓建会话）；
 * - activeSession 显式空数组 → explicitEmpty=true、listReady=false（保持既有空根引导语义）；
 * - 无 activeSession 且 agent 已给出默认根 → 回退 agent 默认根（既有无活动会话默认行为）；
 * - activeSession 与 agent 均无可用根 → workspaceKey=undefined、listReady=false（绝不发无过滤请求）。
 */
export function resolveWorkspaceListGating(input: {
  activeSession: WithAccessiblePaths | null | undefined
  activeSessionId?: string | null
  agent: Pick<AgentEntity, 'accessible_paths'> | null | undefined
  sessionError?: unknown
  persistedActiveSessionId?: string | null
  /** 2026-12-22：无 activeSession 时的当前仓兜底（404 清空后保留当前仓，不立刻回退 agent 默认仓）。 */
  fallbackWorkspaceKey?: string | null
}): WorkspaceListGating {
  const hasActiveSessionId =
    typeof input.activeSessionId === 'string' && input.activeSessionId.trim() !== ''
  if (hasActiveSessionId && !input.activeSession) {
    return {
      workspaceKey: undefined,
      explicitEmpty: false,
      pending: !input.sessionError,
      listReady: false
    }
  }
  const hasPersistedActiveSession =
    typeof input.persistedActiveSessionId === 'string' && input.persistedActiveSessionId.trim() !== ''
  if (!hasActiveSessionId && hasPersistedActiveSession) {
    return { workspaceKey: undefined, explicitEmpty: false, pending: true, listReady: false }
  }
  if (hasExplicitEmptyWorkspaceRoot(input.activeSession)) {
    return { workspaceKey: undefined, explicitEmpty: true, pending: false, listReady: false }
  }
  if (!input.activeSession) {
    const fallbackWorkspaceKey =
      typeof input.fallbackWorkspaceKey === 'string' ? input.fallbackWorkspaceKey.trim() : ''
    if (fallbackWorkspaceKey !== '') {
      return { workspaceKey: fallbackWorkspaceKey, explicitEmpty: false, pending: false, listReady: true }
    }
  }
  const workspaceKey = resolveEffectiveWorkspaceRoot(input.activeSession, input.agent)
  if (!workspaceKey) {
    return { workspaceKey: undefined, explicitEmpty: false, pending: false, listReady: false }
  }
  return { workspaceKey, explicitEmpty: false, pending: false, listReady: true }
}
