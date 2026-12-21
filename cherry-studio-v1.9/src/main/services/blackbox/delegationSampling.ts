/**
 * services/blackbox/delegationSampling.ts——委派观测面采样（1.7.0 E50-a / OB-55 缺口①）。
 *
 * 根因（SA0 实证）：旧口径只采 `listActiveKernelSessionIds()`（= SessionRelay.activeTurns
 * 瞬时集，cherry .../agents/services/EurekaAgentService.ts:2431 返回 `[...this.activeTurns]`）；
 * 而导出由人手触发、天然发生在空闲窗口（turn 已结束）⇒ delegation.children 恒空 +
 * reason=no_active_parent——委派观测面结构性不可用（时序错配，非数据缺失）。
 *
 * 本模块在 blackbox 服务自身范围内实现「active 优先 + 最近活跃主会话回退」双口径，
 * 采样口径经 snapshot.delegation.sampledFrom 显式标注（recent_main_fallback 不冒充
 * active_turns——I3 未知即未知）。**零触碰 agents/**：只消费既有只读方法
 * （sessionService.listGateSessions / listChildSessions / childSessionCoordinator.getStatus）。
 *
 * 纯依赖注入（本文件零服务单例 import，vitest node 环境可测——同 handlers.ts 先例）。
 */
import type { DelegationChild, DelegationSourceResult } from '@eureka/blackbox'

/** 回退采样：有子会话的主会话按 updated_at 倒序最多取多少个（口径常量——防止历史委派刷满 64 上界）。 */
export const RECENT_PARENT_FALLBACK_MAX = 4

/** 委派明细总上界（契约 delegation.children maxItems = 64）。 */
export const DELEGATION_SAMPLE_MAX = 64

/** gate 会话行最小面（生产 = sessionService.listGateSessions 投影；结构化类型注入）。 */
export interface GateSessionRow {
  id: string
  agentSessionId: string | null
  parentSessionId: string | null
  updatedAtMs: number | null
}

/** 子会话行最小面（生产 = sessionService.listChildSessions 投影）。 */
export interface ChildSessionRow {
  id: string | null
  agentSessionId: string | null
  parentSessionId: string | null
  source: string | null
  governanceType: string | null
}

/** 采样依赖注入面（全部只读；childStatus 生产 = childSessionCoordinator.getStatus(id).state）。 */
export interface DelegationSamplingDeps {
  /** 活跃 turn 主会话核 id 集（瞬时——SessionRelay.listActiveKernelSessionIds）。 */
  activeKernelSessionIds(): string[]
  /** sessions 表全量行（含父子——listGateSessions）。 */
  gateRows(): Promise<GateSessionRow[]>
  /** 指定父（cherry 行 id）的直接子会话（listChildSessions）。 */
  fetchChildren(parentRowId: string): Promise<ChildSessionRow[]>
  /** 子会话七态（协调器视野外 = 'unknown'）。 */
  childStatusOf(childKey: string): string
}

/**
 * 双口径采样：
 * 1. active 非空 → 现行口径（active 并集，E29-α/E29-β 钉死），sampledFrom='active_turns'；
 * 2. active 为空 → 回退：全量行中 parent_session_id 非空的子行按父分组，父按 updatedAtMs
 *    倒序取最近 RECENT_PARENT_FALLBACK_MAX 个（null 时间戳沉底），sampledFrom='recent_main_fallback'；
 * 3. 回退后仍无任何子会话 → null（编排层落 no_active_parent——「真空」与「回退不可用」三值互证）。
 * 返回 children 截断于 DELEGATION_SAMPLE_MAX（截断标注由编排层 reason 承载）。
 */
export async function buildDelegationSample(deps: DelegationSamplingDeps): Promise<DelegationSourceResult | null> {
  const gateRows = await deps.gateRows()
  const rowByAgent = new Map(gateRows.filter((r) => r.agentSessionId).map((r) => [r.agentSessionId as string, r]))

  const childrenOf = async (parentRowIds: string[]): Promise<DelegationChild[]> => {
    const out: DelegationChild[] = []
    for (const pid of parentRowIds) {
      const kids = await deps.fetchChildren(pid)
      for (const k of kids) {
        const childKey = k.agentSessionId ?? (k.id ?? '')
        out.push({
          sessionId: k.agentSessionId && k.agentSessionId !== '' ? k.agentSessionId : null,
          rowSessionId: k.id ?? null,
          parentSessionId: k.parentSessionId ?? null,
          kind: 'child',
          governanceType: k.governanceType ?? null,
          source: k.source ?? null,
          status: deps.childStatusOf(childKey),
          registeredAtMs: null
        })
      }
    }
    return out
  }

  // 口径 1：active turn 主会话并集（1.3.0 原口径，保持不变）
  const activeIds = deps.activeKernelSessionIds()
  if (activeIds.length > 0) {
    const activeParentRowIds: string[] = []
    for (const activeId of activeIds) {
      const parentRow = rowByAgent.get(activeId)
      if (parentRow) activeParentRowIds.push(parentRow.id) // 无 cherry 行映射的核会话由 sessionRing 承载（既有语义）
    }
    if (activeParentRowIds.length > 0) {
      return { children: (await childrenOf(activeParentRowIds)).slice(0, DELEGATION_SAMPLE_MAX), sampledFrom: 'active_turns' }
    }
    // active 核 id 均无行映射（罕见：relay 残留）→ 落入回退口径（宁采不空）
  }

  // 口径 2：回退——最近活跃且有子会话的主会话
  const kidsByParent = new Map<string, number>()
  for (const r of gateRows) {
    if (r.parentSessionId) kidsByParent.set(r.parentSessionId, (kidsByParent.get(r.parentSessionId) ?? 0) + 1)
  }
  const recentParents = gateRows
    .filter((r) => kidsByParent.has(r.id))
    .sort((a, b) => (b.updatedAtMs ?? -1) - (a.updatedAtMs ?? -1))
    .slice(0, RECENT_PARENT_FALLBACK_MAX)
  if (recentParents.length === 0) return null
  return {
    children: (await childrenOf(recentParents.map((p) => p.id))).slice(0, DELEGATION_SAMPLE_MAX),
    sampledFrom: 'recent_main_fallback'
  }
}
